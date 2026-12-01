---
name: lga3647-load-test
description: Run an as-printed load test of the LGA-3647 box base (or a new base variant) end to end - slice, check the G-code, mesh twice, run the load cases on the GPU, verify every result, compare against the pass rules and publish. Use when asked to load-test the base, rerun load cases after a shape or print-setting change, test design variants against each other, or check a new GPU machine. Not for the lid (never load-tested) and not for the solver benchmarks.
---

# Load test of the base, as printed

```mermaid
flowchart TD
  A[Plan: variants, cases, meshes, pass rules, fallback<br/>HTML in docs/html] --> B{Owner says<br/>execute the plan?}
  B -- no --> A
  B -- yes --> C[Generator: 15 checks pass]
  C --> D[Slice + G-code hole check]
  D --> E[Mesh twice: standard + finer]
  E --> F[Check case on any new machine]
  F --> G[Job queue, one worker per GPU]
  G --> H{Every result passes<br/>the run checks?}
  H -- no --> X[Fix mesh / shape mismatch, rerun that job]
  X --> G
  H -- yes --> I[Compare: agreed SF, both meshes]
  I --> J{Pass rules?}
  J --> K[Publish: data, logs, pictures, charts, docs, README, changelog]
  K --> L[Commit + push to main]
```

| | |
|---|---|
| Method and reasoning | [../../load-testing-method.md](../../load-testing-method.md) (read once; this file is the procedure) |
| Current results | [../../safety-factor-3-to-5.md](../../safety-factor-3-to-5.md), chart `docs/images/load_tests.png` |
| Timing of one run | [../../gpu-assembly.md](../../gpu-assembly.md#one-load-case-end-to-end-rtx-4090): 6 min 45 s for the longest case on one RTX 4090 |

## 1. Rules before any run

| Rule | Detail |
|---|---|
| Plan first, run on approval | write the plan as an HTML page in `docs/html/` (options, pros, cons, recommendation); start nothing that runs jobs or spends money until the owner writes **"execute the plan"** |
| Pass rules and fallback in the plan | carrying: lowest agreed SF ≥ 15× (both meshes); levering: limit force ≥ 5 N; print: no G-code hole the STL lacks, no slicer errors, no supports; winner = lightest that passes; fallback named in advance |
| Base only | the lid is never load-tested (owner's decision, 2026-11-28); a lid change rests on the generator's checks and the G-code checks |
| A base shape change makes every base result stale | re-slice, re-mesh and rerun all cases; delete old `runs/LABEL/material_base.npz` caches |
| Work outside the repository | meshes, G-code, runs and logs go in a work folder (`WORK/`); only finished data, logs, pictures and documents enter the repository |
| No machine details in files | no host names, IP addresses, user names, machine paths; name machines by their hardware |

## 2. Steps

| # | Step | Command (from the repository root, venv Python) | Gate before the next step |
|---|---|---|---|
| 1 | Shape | `venv/bin/python src/make_lga3647_box.py` | all 15 checks pass, exit 0; never loosen a check |
| 2 | Slice (Mac with Bambu Studio) | `venv/bin/python src/slice_print_variants.py WORK/gcode baseline` | `slicer_summary.json` written: filament mass and print time per part |
| 3 | G-code hole check | `venv/bin/python src/gcode_holes.py WORK/gcode/baseline/base.gcode models/lga3647_cpu_box_base.stl WORK/holes/base` | no window the STL does not have; look at the worst-layer pictures |
| 4 | Mesh, two sizes (where gmsh loads) | `cd WORK && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl 1.5 0.6` and `… base stl_fine 1.2 0.45` | both meshes written; no tetrahedron below 1e-10 mm³ (else mesh again with another `SUBDIV`, 2.0–3.5) |
| 5 | Copy to the GPU machine | `rsync` of `WORK/` (or `tar czf - … \| ssh … tar xzf -` where rsync is missing) | MD5 of meshes and G-code equal on both sides |
| 6 | Check case on a new machine or driver | one published case, e.g. `LC3_base_held_one_end` on `stl` | same peaks, deflection and mass as the published run, to the printed digits |
| 7 | Job lists, one per GPU | see section 3 | heaviest cases (finer mesh) on the fastest card |
| 8 | Run the queue | `PY=venv/bin/python GPUS="0" nohup src/run_printed_queue.sh WORK jobs_gpu0.txt &` (one per GPU; or the Docker image) | every job has `runs/LABEL/res_CASE.json` |
| 9 | Check every result | section 4 | a result that fails a check does not count; rerun that job |
| 10 | Compare | `venv/bin/python src/compare_printed_variants.py WORK/compare.json NAME=WORK/runs …` | agreed SF and limit forces per variant and mesh |
| 11 | Publish | section 5 | every number in a data file; numbers agree between README, docs and report |

A single run without the queue:
`GCODE=WORK/gcode/baseline/base.gcode OUT=WORK/runs/x venv/bin/python src/fea_solve.py LC3_base_held_one_end WORK/stl`
(without `GCODE` the material is solid plastic: screening only).

The default solver is NVIDIA cuDSS, with the standard mesh (`stl`) as the default mesh: same results as CG within 1e-5, 6.5× faster per case on the standard mesh. `SOLVER=cg` (on a job line or the command) gives the Jacobi CG. List `LC1_base_on_table,LC7_base_divider_lever_10N,LC8_base_rail_segment_10N` as one case: same supports, one factorization (18.8× faster than three CG runs). Source: `docs/data/faster_solver_experiment.json`.

## 3. Job list

One line per run: `LABEL VARIANT CASE [NAME=value ...] [MESH=folder]`. Labels `baseline` / `baseline_fine` keep the two meshes apart.

| Case | Kind | Standard mesh | Finer mesh |
|---|---|---|---|
| `LC1_base_on_table` | carrying, far from any limit | yes | only if close to a rule |
| `LC2_base_carried_by_ends` | carrying, far from any limit | yes | only if close to a rule |
| `LC3_base_held_one_end` | carrying | yes | yes |
| `LC4_base_on_end_cpus_on_rails` | carrying | yes | yes |
| `LC4b_base_on_long_side` | carrying | yes | yes |
| `LC7_base_divider_lever_10N` | levering (10 N → limit force = 10 N × SF) | yes | yes |
| `LC8_base_rail_segment_10N` | levering | yes | yes |

```
baseline      baseline LC3_base_held_one_end
baseline_fine baseline LC3_base_held_one_end MESH=stl_fine
```

## 4. Checks on every result (`res_CASE.json`)

| Key | Must be | If not |
|---|---|---|
| `model_mass_g` vs `slicer_mass_g` | within 5% (the solver stops otherwise); 0.2–0.5% seen | STL, mesh and G-code are not the same shape |
| `unlabelled_point_share` | below 0.01 | same |
| `reaction_N` vs `applied_N` | equal and opposite, to about 8 digits | the load or support selection is wrong |
| `true_rel_res` | about 1e-8 (0.6–2e-8 seen); `nan` = bad mesh | not converged: mesh again or rerun |
| `cg_iters` | below 200,000 | stopped without converging |

```sh
venv/bin/python - WORK/runs/*/res_*.json <<'EOF'
import json, sys
for p in sys.argv[1:]:
    r = json.load(open(p)); m = r.get("model_mass_g"), r.get("slicer_mass_g")
    ok = r["true_rel_res"] < 3e-8 and abs(sum(a + b for a, b in zip(r["applied_N"], r["reaction_N"]))) < 1e-6 * max(1, max(map(abs, r["applied_N"])))
    print(("OK  " if ok else "FAIL"), p, f"res {r['true_rel_res']:.1e}", f"mass {m[0]:.1f}/{m[1]} g" if m[0] else "")
EOF
```

## 5. Publish (same change, then commit and push)

| What | Where | Tool |
|---|---|---|
| Comparison data | `docs/data/<study>_comparison.json` | `compare_printed_variants.py` output |
| Solver logs (timestamped lines) | `docs/data/solver_logs/<study>/` + folder README | copy from `WORK/logs/` |
| Stress pictures | `docs/images/stress_printed_<study>/` | `venv/bin/python src/stress_images.py printed WORK/runs/baseline docs/images/stress_printed_<study>` |
| Load-test chart | `docs/images/load_tests.png` | `venv/bin/python src/load_tests_chart.py` |
| Result document | `docs/<study>.md`, generated from the data file | e.g. `venv/bin/python src/build_safety_factor_15_doc.py` |
| Tip-over angle (footprint changed) | `docs/data/tip_over.json` | `venv/bin/python src/tip_over_angle.py BASE_G LID_G` |
| README | numbers, short bullets, the chart, links only | by hand, numbers copied from the data file |
| Folder READMEs, changelog | one row per new file; bullet in `changelog/YYYY-MM-DD.md`, hash once it exists | by hand |

Then: look at every new picture, check every relative link, commit (message describes the change only) and push to `main`.

## 6. Machines

SSH logins are in `.env` (git-ignored): `SSH_KEY` and one `SSH_<NAME>` per machine; load it with `set -a; . ./.env; set +a`.

| Key | Hardware | Use |
|---|---|---|
| `SSH_RTX4090` | RTX 4090 + 2 × RTX A3000, Threadripper PRO 5965WX | the queue: finer meshes on the 4090, standard ones on the A3000s |
| `SSH_GB10` | NVIDIA GB10, 128 GB unified memory, Arm | the queue (aarch64 wheels exist for every package); pin CPU work to X925 cores 5–9, 15–19 |
| (this Mac) | Apple M4 | slicing, meshing, documents |

Python environment on a new machine (same versions everywhere):

```sh
uv venv --python 3.12 venv && VIRTUAL_ENV=$PWD/venv uv pip install numpy==2.5.5 scipy==1.18.1 scikit-fem==12.0.2 \
  meshio==5.3.5 manifold3d==3.5.5 trimesh==5.2.2 shapely==2.2.0 matplotlib==3.11.2 pillow==13.0.0 "cupy-cuda13x[ctk]==14.2.0"
```

## 7. Pitfalls seen

| Pitfall | Do this |
|---|---|
| gmsh "Wrong topology", "HXT 3D mesh failed", flat tetrahedra (NaN residual) | mesh again with another `SUBDIV` (2.0–3.5); the same setting can fail once and work the next time |
| Material cache from an older shape (`runs/LABEL/material_base.npz`) | delete it after any shape or G-code change; the mass check stops a mismatched run |
| A job ran twice | the queue claims jobs with a `noclobber` lock file; do not go back to `mkdir` |
| Dropped ssh stops the queue | run it under `nohup` or pm2; restarting skips finished jobs |
| zsh does not split `$VAR` into words; `$H:l` lowercases `$H` | write `"${H}:path"`, pass arguments explicitly, or run the command through `bash -c` |
| No `rsync` on the remote | `tar czf - … \| ssh HOST 'tar xzf - -C DIR'` |
| First solve on a new environment waits about 3 s | CuPy compiles its kernels once; later runs reuse the cache |
| GPU memory | finer mesh: 11.6 GiB peak at assembly; a 12 GB card runs one finer job at a time |
| Docker image | holds the generator of its commit; mount another shape's `src/` and `models/` over `/app/src` and `/app/models` |
| `ASM=gpu` without a GPU | must abort; never let a run fall back to CPU assembly silently |

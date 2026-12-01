# How the load tests are done (a method to reuse in other 3D-print projects)

| | |
|---|---|
| What this page is | the method, not the results; written so another 3D-print project can follow the same steps |
| What it reuses | the scripts in [`src/`](../src/); the pipeline table says which ones are specific to this box |
| Results of this box | [safety-factor-3-to-5.md](safety-factor-3-to-5.md) (current), [safety-factor-15.md](safety-factor-15.md), [as-printed-simulation.md](as-printed-simulation.md), [simulation.md](simulation.md) |
| Step-by-step procedure for agents | [skills/load-test/SKILL.md](skills/load-test/SKILL.md): commands, gates, checks and the publishing checklist for this box |

What the method produces, for the current base:

| One case: support (magenta), load (black), stress in the printed part | Every case and variant against the pass rules |
|---|---|
| ![LC4, base standing on its end, as printed](images/stress_printed_sf3to5/LC4_base_on_end_cpus_on_rails.png) | ![Safety factor and limit force of every load test](images/load_tests.png) |

Where the time of one run goes (RTX 4090, one case end to end):

![One load case end to end on one RTX 4090](images/step_timing_rtx4090.png)

## The idea

| A printed part has… | So the model… |
|---|---|
| walls and skins of beads with a direction | gives each point the bead's direction-dependent stiffness |
| sparse infill inside | gives infill zones the pattern's effective stiffness |
| small unfilled gaps | makes gaps nearly empty (1% of solid) |
| weak bonds between layers and beads | checks tension across layers and beads against a lower strength |

```mermaid
flowchart LR
  G[Generator .py] --> S[STL]
  S --> SL[Slicer<br/>real print settings] --> GC[G-code]
  S --> M[gmsh tet mesh<br/>standard + finer]
  GC --> MAT[Material per point<br/>beads / infill / gaps]
  M --> MAT
  MAT --> CHK{Mass vs slicer<br/>points outside part}
  CHK -- ok --> SOL[GPU assembly<br/>+ CG solve]
  CHK -- mismatch --> STOP[run stops]
  SOL --> R[res_*.json<br/>field_*.npz]
  R --> SF[Agreed safety factor<br/>lower of 2 meshes]
  SF --> P{Pass rules<br/>set before running}
```

- Every case runs on a model of the part **as the printer builds it**, on two meshes.
- The safety factor is read where both meshes agree, not at the sharp-corner peak.
- A design passes when it meets rules written down before any run.

## Pipeline

| Step | What happens | Script | Reusable as is? |
|---|---|---|---|
| 1. Shape | The part is generated from named constants and checked (watertight, single body, minimum printable wall, interferences) | `make_lga3647_box.py` | No: your own generator. Keep the idea: constants + checks on every build |
| 2. Slice | The STL is sliced by Bambu Studio's command line with fixed settings; filament mass and print time are recorded | `slice_print_variants.py`, `bambu_flatten_presets.py` | Yes (macOS app path, X2D presets: change for your printer) |
| 3. Read the toolpaths | Every layer is drawn on a 0.1 mm grid from extrusion moves and line widths, compared with the STL cross-section; each point becomes *solid* (with bead direction), *infill zone* or *gap* | `gcode_regions.py` | Yes, for Bambu/Orca-style G-code (`; FEATURE:`, `; LINE_WIDTH:`, `; Z_HEIGHT:` comments) |
| 4. Print check | G-code against the STL, layer by layer: holes the STL does not have, extrusion outside it | `gcode_holes.py` | Yes |
| 5. Mesh | The STL itself is meshed with quadratic tetrahedra by gmsh; refinement boxes on the expected stress spots | `fea_mesh_stl.py` | Mostly: refinement boxes and STL path are part-specific |
| 6. Material | Orthotropic bead stiffness rotated to the local bead direction; the infill pattern's effective stiffness; 1% of solid in gaps | `printed_material.py`, `docs/data/printed_petg_material.json` | Yes; change the data file for another filament |
| 7. Load cases | Supports and loads picked by coordinates on the mesh | `fea_solve.py` (the `if CASE == ...` block) | No: write your own cases (see below) |
| 8. Assemble + solve | Stiffness matrix with per-point material on the GPU, Jacobi-preconditioned conjugate gradients on the GPU (CuPy) to a true relative residual below 1e-8; CPU fallback with pyamg | `gpu_assembly.py`, `fea_solve.py` | Yes |
| 9. Run many cases | One worker per GPU, restartable job list, each job runs once | `run_printed_queue.sh` | Yes |
| 10. Compare | Safety factor at the peak ("corner") and 1–2 mm from it ("agreed"), lower of both meshes | `compare_printed_variants.py` | Yes, after editing the case list and strength values |
| 11. Report | Stress pictures, charts, a markdown page written from the data file | `stress_images.py`, `load_tests_chart.py`, `build_safety_factor_15_doc.py` | Pattern reusable |
| Extra | Tip-over angle from footprint and centre of gravity; fit and removal sweeps | `tip_over_angle.py`, `removal_sweep.py` | Pattern reusable |

## Material

From filament data sheets, not measured. The values for PETG are in [`data/printed_petg_material.json`](data/printed_petg_material.json):

| | Value | Source / reasoning |
|---|---|---|
| Along the bead, E_L | 1600 MPa | data sheets (Prusament, Ultimaker) |
| Across the bead in the layer, E_T, and across layers, E_Z | 1420 MPa | 0.89 × E_L: mean upright/flat modulus ratio of three PETG data sheets; across-bead set equal (published range 0.5–0.94) |
| Poisson's ratio | 0.38 | data sheets |
| Density | 1.27 g/cm³ | data sheets |
| Strength along the bead | 39 MPa (yield) | data sheets |
| Strength across layers and across beads | 16.4 MPa | layer-bond value from data sheets, used for both |
| Sparse infill | orthotropic 6×6 stiffness of the pattern at its density, from a unit-cell simulation | stored in the same file |

For another filament (PLA, ASA, PA-CF…), replace this file; nothing else changes.

## Load cases: how to choose them

Write down every way the part is held or pushed in real use, then turn each into one support + one load. The cases of this box, as an example:

| Kind | Case | Support | Load |
|---|---|---|---|
| Carrying | LC1 | whole bottom | contents (12 × 1.1 N) on the slot floors + self-weight |
| Carrying | LC2 | 10 mm strips at both short ends (bridged) | same |
| Carrying | LC3 | held by one end only (a hand grip, 25 mm) | same |
| Carrying | LC4 | standing on one short end | contents sideways on the rails + self-weight |
| Carrying | LC4b | lying on one long side | contents on the lower side wall + self-weight |
| Misuse | LC7 | whole bottom | 10 N levering on 20 mm of a divider's top edge |
| Misuse | LC8 | whole bottom | 10 N on one small rail segment |

| Rule that worked | Detail |
|---|---|
| Carrying cases use real weights | result: a safety factor |
| Misuse cases use a round load (10 N) | the solve is linear, so result = **limit force** = 10 N × SF; linear thin-wall results rank shapes, they are not failure loads |
| Supports are clamped node sets | clamps cause false peaks, so elements touching a clamped node are left out of the stress reading |
| Self-weight from the as-printed density | infill counts as partly empty |
| Name what the model leaves out | e.g. the next CPU stops a levered divider in real life |

## Safety factor

```
SF = min( 39 / von Mises in solid plastic,
          16.4 / tension across layers (σzz),
          16.4 / tension across beads within the layer )
```

| Term | Meaning | Used for |
|---|---|---|
| Where it is read | solid regions (walls, skins), away from supports; infill-zone stress is recorded but does not decide | every case |
| Corner | largest value anywhere; at a sharp inside corner a linear model has no finite answer, so it rises with a finer mesh (LC4 here: 48× standard, 21× finer) | stored, not decisive |
| Agreed | largest value 1–2 mm from that peak, where both meshes agree | decisions |
| Two meshes | standard 1.5 mm elements (0.6 mm in refinement boxes), finer 1.2 / 0.45 mm; the lower agreed value counts | every case near a limit |
| One mesh only | cases far from any limit (here LC1, LC2) | screening |

## Pass rules: write them before running

Example from the 2026-11-29 study (the plan HTML lists them before any job starts):

| Rule | Threshold |
|---|---|
| Carrying | lowest agreed SF of the carrying cases, both meshes, ≥ 15× |
| Misuse | limit force of every levering case, agreed, both meshes, ≥ 5 N (one CPU weighs 1.1 N) |
| Print | no hole in the G-code that the STL does not have, no slicer errors, no supports |
| Winner | the lightest variant (slicer filament mass) that passes everything |
| Fallback | named in advance (here: B2 with 1.4 mm dividers if B2 fails only on levering) |

Choosing the thresholds before seeing results keeps the study honest; naming the fallback in advance avoids a second planning round.

## Checks on every run (a run whose checks fail does not count)

| Check | Limit used here | Why |
|---|---|---|
| Model mass vs the slicer's filament mass | within 5% (the solver stops otherwise); seen 0.18–0.5% | STL, mesh and G-code must be the same shape |
| Mesh points outside the sliced part | below 1% | same |
| Share of the part labelled as gap | reported (0.02% typical) | a large value means the slicer left the part hollow |
| Support reactions vs applied load | to 8 digits | the load really went in |
| True relative residual of the solve | CG stops at a running residual of 1e-8, then the true residual is computed and CG restarts from it if it is higher; seen 0.57–2.0e-8 in the 2026-11-29 study | the running CG residual can drift from the true one |
| One check case on every new machine | same peaks, deflection and mass as a published run, to the printed digits | a new GPU, driver or library must not change results |
| Second solver, once per method change | GPU CG vs pyamg multigrid on CPU: identical to 4e-8 | catches solver bugs |

## Print checks around the load test

| Check | How | What it catches |
|---|---|---|
| Hole check | `gcode_holes.py GCODE STL OUT_PREFIX`: missing area per layer, pictures of the worst layers | holes the STL does not have; closed infill pockets inside thick sections (not windows; the model already treats them as gaps) |
| Thin edges | read the last layers of rims, chamfers and edges in the G-code | features thinner than one line width (0.42 mm, 0.4 nozzle) that the slicer drops; a part can come out shorter than its STL |
| Parts not load-tested | generator geometry checks + G-code checks only (here the lid, owner's choice) | say so in every result |

## Running it

| Tool | For |
|---|---|
| Python venv: numpy, scipy, trimesh, manifold3d, shapely | geometry, G-code reading |
| gmsh | meshing |
| scikit-fem, CuPy (cupy-cuda12x or 13x for the driver), pyamg | assembly and solve |
| Bambu Studio | slicing |

```sh
# 1. slice (Mac with Bambu Studio)
venv/bin/python src/slice_print_variants.py WORK/gcode baseline
# 2. mesh, two sizes (where gmsh loads; SUBDIV 2.0-3.5, change it if a flat tetrahedron is reported)
(cd WORK && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl 1.5 0.6 && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl_fine 1.2 0.45)
# 3. job list, one line per run:  LABEL VARIANT CASE [NAME=value ...] [MESH=folder]
#    baseline      baseline LC3_base_held_one_end
#    baseline_fine baseline LC3_base_held_one_end MESH=stl_fine
# 4. queue, one worker per GPU; run under pm2 or nohup so a dropped ssh does not stop it
PY=venv/bin/python GPUS="0" src/run_printed_queue.sh WORK jobs_gpu0.txt
# 5. compare and report
venv/bin/python src/compare_printed_variants.py out.json NAME=WORK/runs
venv/bin/python src/stress_images.py printed WORK/runs/baseline docs/images/stress_printed
```

A single run directly: `GCODE=WORK/gcode/baseline/base.gcode OUT=WORK/runs/x venv/bin/python src/fea_solve.py LC3_base_held_one_end WORK/stl`. Without `GCODE` the material is solid isotropic plastic (quick screening only).

| Hardware and time (this box) | |
|---|---|
| Mesh size | about 0.55 million quadratic tetrahedra (standard), 1.04 million (finer) |
| One case end to end, RTX 4090 | 5 min 10 s with the default cuDSS solver (6 min 45 s with conjugate gradients); 14.2 GiB GPU and 62.5 GiB host memory at peak, fine mesh (chart at the top) |
| 96 GB card | two jobs at a time |
| No GPU | `ASM=cpu` and pyamg, much slower |
| Details | [gpu-assembly.md](gpu-assembly.md) |

## Lessons that apply to any project

| # | Lesson | Why |
|---|---|---|
| 1 | Mass agreement first | model mass off the slicer's by more than a fraction of a percent = STL, mesh and G-code are not the same shape; fix that before anything else |
| 2 | Never decide on a corner peak | run two meshes, use the value 1–2 mm away, report both |
| 3 | Misuse as a limit force | newtons compare directly with what a hand can apply |
| 4 | Rules and fallback before running | one change per variant (walls, then dividers, then lid) shows what each change costs |
| 5 | Same check case on every new machine | before its results count |
| 6 | Claim queue jobs atomically | uutils `mkdir` (Ubuntu 26.04) told two processes they both created the same folder (57 of 300 tries) and a job ran twice; `run_printed_queue.sh` now uses a lock file with bash `noclobber` (O_EXCL, enforced by the kernel) |
| 7 | Long queues under pm2/nohup | one job list per GPU sized to its speed; finished jobs are skipped on restart |
| 8 | Mesh where gmsh loads | here on the Mac; copy meshes to the GPU machine (`tar \| ssh` where `rsync` is missing) |
| 9 | Every number in a data file | markdown and charts are written from it, so a rerun needs no hand edits |
| 10 | Thin features in the G-code, not the STL | the slicer silently drops anything thinner than one line |

## What this method does not cover

| Not covered | Status |
|---|---|
| Measured material | data-sheet values; across-bead stiffness assumed; real bond quality varies |
| Print defects | only what the G-code shows (no under-extrusion, warping, stringing) |
| Non-linear behaviour | no large deflection, buckling or failure progression; one lid case with simple penalty contact |
| Drops | energy-based screening only (`DROP_*` cases) |
| Heat and creep | stiffness scale only (`SCALE=`) |
| Other print settings | results hold for the sliced settings |

## Adapting it to a new part: checklist

1. Write a generator with named constants and geometry checks; export STLs.
2. Change the printer/filament presets in `slice_print_variants.py`, and the material file if the filament changes.
3. In `fea_mesh_stl.py`: the STL path and the refinement boxes around your expected stress spots (inside corners, thin walls, clips).
4. In `fea_solve.py`: replace the `if CASE == ...` block with your supports and loads (keep `solve()`, the self-weight and the checks).
5. In `compare_printed_variants.py`: the case list and the strength values.
6. Write the plan with load cases, pass rules and fallback; run one check case on each machine; then the queue.
7. Publish the data file, solver logs, stress pictures and a page written from the data.

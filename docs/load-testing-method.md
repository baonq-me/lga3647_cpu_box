# How the load tests are done (a method to reuse in other 3D-print projects)

This page describes the method, not the results. It is written so that another project with a 3D-printed part can follow the same steps, reuse the scripts in [`src/`](../src/) and know which parts are specific to this box. Results of this box: [safety-factor-15.md](safety-factor-15.md) (current), [as-printed-simulation.md](as-printed-simulation.md), [simulation.md](simulation.md).

What the method produces, for the current base:

| One case: support (magenta), load (black), stress in the printed part | Every case and variant against the pass rules |
|---|---|
| ![LC4, base standing on its end, as printed](images/stress_printed_sf15/LC4_base_on_end_cpus_on_rails.png) | ![Safety factor and limit force of every load test](images/load_tests.png) |

Where the time of one run goes (RTX 4090, one case end to end):

![One load case end to end on one RTX 4090](images/step_timing_rtx4090.png)

## The idea in one paragraph

A printed part is not solid plastic. It has walls and skins made of beads with a direction, sparse infill inside, small unfilled gaps, and weak bonds between layers. So every load test here runs on a model of the part **as the printer builds it**: the part is sliced with the real print settings, the G-code is read back and turned into a material at every point of a tetrahedral mesh of the STL, and a linear-elastic finite-element solve runs on a GPU. Each case is run on two meshes. The safety factor is taken where both meshes agree, not at the sharp-corner peak. A design passes when it meets rules that are written down before any run.

```
generator (.py) -> STL -> slicer (G-code) ----------------------------+
                     \-> gmsh tet mesh (standard + finer) ------------+-> per-point material -> GPU assembly -> CG solve
                                                                       |      (beads, infill, gaps)                |
                                                                       +-- checks: mass vs slicer, points outside -+
                                                         results (res_*.json, field_*.npz) -> agreed safety factor -> pass/fail
```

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

Rules that worked:

- **Carrying** cases use the real weights. Their result is a safety factor.
- **Misuse** cases (levering, prying, pressing with a finger) use a round load (10 N). The solve is linear, so the result is given as a **limit force** = 10 N × safety factor, which is easy to compare with what a hand does. Linear small-deflection results for thin walls rank shapes; they are not failure loads.
- Supports are fully clamped node sets. Clamps cause false stress peaks, so stresses are read **away from the supports** (elements touching a clamped node are left out).
- Self-weight comes from the as-printed density (infill counts as partly empty).
- If a load in real life is shared by a neighbouring part (here: the next CPU stops a divider), say in the results that the model leaves it out.

## Safety factor

```
SF = min( 39 / von Mises in solid plastic,
          16.4 / tension across layers (σzz),
          16.4 / tension across beads within the layer )
```

- Read only in **solid** regions (walls, skins), away from supports. Infill-zone stress is recorded but does not decide.
- **Corner**: the largest value anywhere. At a sharp inside corner a linear model has no finite answer, so this value keeps rising as the mesh gets finer (here LC4: 48× on the standard mesh, 21× on the finer one).
- **Agreed**: the largest value in the ring 1–2 mm from that peak. The two meshes agree there, so this is the number used for decisions. Both are stored for every run.
- Each case is run on **two meshes**: standard (1.5 mm elements, 0.6 mm in refinement boxes) and finer (1.2 / 0.45 mm). The lower of the two agreed values counts. Cases far from any limit (here LC1, LC2) can be run on the standard mesh only.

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

- **Hole check** (`gcode_holes.py GCODE STL OUT_PREFIX`): reports missing area per layer and writes pictures of the worst layers. Closed infill pockets inside thick sections show up here; they are not windows, and the as-printed model already treats them as gaps.
- **Thin edges**: a feature thinner than one line width (0.42 mm with a 0.4 nozzle) may be dropped by the slicer. Check the last layers of rims, chamfers and edges in the G-code, not just the STL: a part can come out shorter than its STL, which changes how mating parts sit.
- **Parts that are not load-tested** (here the lid, by the owner's choice) rest on the generator's geometry checks and the G-code checks only. Say so in every result.

## Running it

Tools: Python venv with numpy, scipy, trimesh, manifold3d, shapely, gmsh, scikit-fem, CuPy (cupy-cuda12x or 13x for the driver) and pyamg; Bambu Studio for slicing.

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

Hardware and time (this box: about 0.55 million quadratic tetrahedra on the standard mesh, 1.04 million on the finer one): one case end to end in 6 min 45 s on an RTX 4090, with 11.6 GiB GPU memory at peak during assembly (chart above). A 96 GB card can run two jobs at a time. Machines without a GPU fall back to `ASM=cpu` and pyamg (much slower). Details: [gpu-assembly.md](gpu-assembly.md).

## Lessons that apply to any project

1. **Mass agreement first.** If the model mass is not within a fraction of a percent of the slicer's, the STL, mesh and G-code are not the same shape. Nothing else matters until that is fixed.
2. **Never decide on a corner peak.** Run two meshes and use the value 1–2 mm away; report both.
3. **Express misuse as a limit force** in newtons, against a load a person can apply.
4. **Rules and fallback before running.** Variants that change one thing at a time (walls, then dividers, then lid) show what each change costs.
5. **Same check case on every new machine** before its results count.
6. **The job queue must claim jobs atomically.** `mkdir` as a lock is not safe everywhere: the uutils `mkdir` of Ubuntu 26.04 told two processes they had both created the same folder (57 of 300 tries), and a job ran twice. `run_printed_queue.sh` now claims a job by creating a lock file with bash `noclobber` (O_EXCL, enforced by the kernel).
7. **Run long queues under pm2/nohup**, give each GPU its own job list sized to its speed, and make the queue skip finished jobs so it can be restarted.
8. **Mesh where gmsh loads** (here on the Mac) and copy the meshes to the GPU machine; `rsync` may be missing there (use `tar | ssh`).
9. **Keep every number in a data file** and write the markdown and charts from it, so a rerun updates the documents without hand edits.
10. **Check thin features in the G-code**, not in the STL: the slicer silently drops anything thinner than one line.

## What this method does not cover

- Measured material: values are from data sheets; across-bead stiffness is an assumption; bond quality of a real print varies.
- Print defects beyond what the G-code shows (under-extrusion, warping, stringing).
- Non-linear behaviour: large deflections, contact (except one lid case with a simple penalty contact), buckling, failure progression.
- Drops (only an energy-based screening exists: `DROP_*` cases), heat and creep (only a stiffness scale, `SCALE=`).
- Other print settings: results hold for the settings that were sliced.

## Adapting it to a new part: checklist

1. Write a generator with named constants and geometry checks; export STLs.
2. Change the printer/filament presets in `slice_print_variants.py`, and the material file if the filament changes.
3. In `fea_mesh_stl.py`: the STL path and the refinement boxes around your expected stress spots (inside corners, thin walls, clips).
4. In `fea_solve.py`: replace the `if CASE == ...` block with your supports and loads (keep `solve()`, the self-weight and the checks).
5. In `compare_printed_variants.py`: the case list and the strength values.
6. Write the plan with load cases, pass rules and fallback; run one check case on each machine; then the queue.
7. Publish the data file, solver logs, stress pictures and a page written from the data.

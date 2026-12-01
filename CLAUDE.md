# CLAUDE.md

Guidance for AI coding agents working in this repository.

## What this is

A 3D-printable storage box for 12 bare LGA-3647 CPUs: a Python generator that
writes the STLs, a finite-element check of the shape in PETG (stiffness matrix
assembled on the GPU), and the documents and pictures that record the results.
The box has been printed; the strength numbers come from simulation.

The layout changed on 2026-11-27 from CPUs lying on a long edge to CPUs upright
on a short edge. Geometry, models and renders are upright; the base was
load-tested as printed on 2026-11-27 (`docs/as-printed-simulation.md`, 3.0 mm
floor and walls). On 2026-11-28 the floor became 2.0 mm and the side walls 1.8 mm
(`docs/data/thinner_walls_comparison.json`, report by
`src/build_thinner_walls_report.py`). On 2026-11-29 the side walls became 1.2 mm,
the end walls 2.4 mm, the dividers 1.4 mm and the lid walls 1.8 mm, the lightest
of four variants that passed the rules carrying ≥ 15× and levering ≥ 5 N
(`docs/data/safety_factor_15_comparison.json`, `docs/safety-factor-15.md` by
`src/build_safety_factor_15_doc.py`; G-code check `src/gcode_holes.py`).
On 2026-12-01 the floor became 1.0 mm, the end walls 2.25 mm and the dividers
1.0 mm (variant d10), the only one of seven that passed levering ≥ 3.2 N and the
G-code check; the 3–5× carrying target was not reached (23.8×)
(`docs/data/safety_factor_3_to_5_comparison.json`, `docs/safety-factor-3-to-5.md`
by `src/build_safety_factor_3_to_5_doc.py`).
`docs/as-printed-simulation.md` stays the record of the 3.0 mm base. The solid-plastic results in `docs/simulation.md`, `docs/images/stress/`
and the visual HTML report are for the earlier layout; the upright lid was
simulated in solid plastic on 2026-11-28 (`docs/data/upright_lid_solid.json`,
`docs/images/stress_lid_upright/`), not as printed. The README shows the
upright box only; the earlier layout is described in `docs/`.

Layout: generator, simulation and figure scripts → `src/` (flat, scripts import
their siblings) · STLs, slicer project, GLB → `models/` · markdown documents
with figures → `docs/`, one topic per file · every HTML page (reports, plans,
3D page) → `docs/html/` · result data → `docs/data/` · images →
`docs/images/` · one file per day of changes → `changelog/YYYY-MM-DD.md` ·
`Dockerfile` (with `.dockerignore`): container for the as-printed GPU load test.

## Commands

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python src/make_lga3647_box.py                    # 15 checks + STLs in models/
venv/bin/python src/make_lga3647_cpu.py                    # simplified CPU model, models/lga3647_cpu_model.stl
venv/bin/pip install -r requirements-gpu.txt               # NVIDIA GPU, CUDA 13
PY=venv/bin/python GPU=0 src/run_all_cases.sh work         # mesh + 12 load cases
venv/bin/python src/test_gpu_assembly.py work/final/lid.msh compare   # GPU vs CPU matrix, small meshes only
venv/bin/python src/stress_images.py work docs/images/stress
venv/bin/python src/reinforcement_sections_figure.py
venv/bin/python src/render_box.py                          # renders + GLB
venv/bin/python src/build_visual_report.py                 # docs/html/ report from docs/data and docs/images
venv/bin/python src/load_tests_chart.py                    # docs/images/load_tests.png (README load-test chart)
venv/bin/python src/as_printed_mesh_chart.py               # docs/images/as_printed_mesh_comparison.png (before build_as_printed_doc.py)
venv/bin/python src/solid_before_after_chart.py            # docs/images/solid_safety_factor_before_after.png
venv/bin/python src/copy_back_chart.py                     # docs/images/copy_back_time.png
venv/bin/python src/design_dimensions_figure.py            # docs/images/design_dimensions.png
venv/bin/python src/print_filament_chart.py                # docs/images/print_filament.png
# as-printed study (docs/as-printed-simulation.md lists the full sequence)
venv/bin/python src/slice_print_variants.py WORK/gcode     # macOS + Bambu Studio: G-code per print setting
venv/bin/python src/printed_material.py                    # self-test of the direction-dependent stiffness
PY=venv/bin/python GPUS="0" src/run_printed_queue.sh WORK jobs.txt   # resumable job queue, one worker per GPU
docker build --platform linux/amd64 -t lga3647-fea .      # same queue in a CUDA 13 container (usage in Dockerfile header)
docker run --rm --gpus all -e GPUS="0 1 2 3" -v "$PWD/work:/work" lga3647-fea /work /work/jobs.txt
venv/bin/python src/build_as_printed_doc.py                # docs/as-printed-simulation.md from docs/data
```

Always run Python through the venv. There is no test suite; verify a change as
described below. Meshes, matrices and solver output go in a work directory
outside the repository, never in it.

## How it fits together

- `src/make_lga3647_box.py`: all dimensions as module constants, the geometry
  (manifold3d booleans), the checks, the STL export. The CPUs stand upright on a short edge: x = CPU short edge,
  y = stacking direction, z = up = CPU long edge; millimetres. The lid is modelled closed and
  exported flipped, top face on the bed.
- `src/fea_mesh.py`: rebuilds the geometry in gmsh from the generator's
  constants and writes `VARIANT/PART.msh` + `params_PART.json`. A variant whose
  name starts with `baseline` leaves the reinforcement features out.
- `src/fea_solve.py`: the six load cases (`LC1`–`LC6`), loads and supports,
  solve on the GPU, stress recovery, `res_*.json` and `field_*.npz`. The
  default solver is NVIDIA cuDSS (direct; hybrid host/device memory when the
  factors do not fit); `SOLVER=cg` gives the Jacobi conjugate gradients.
  Cases of one part given as `LC1,LC7,LC8` run in one process and reuse the
  factorization.
- `src/gpu_assembly.py`: stiffness matrix for quadratic tetrahedra with CuPy,
  in scikit-fem's degree-of-freedom numbering.
- `src/cpu_assembly.py`: multi-process scikit-fem assembly, used for timing
  comparisons and as the CPU fallback.
- `src/mlx_assembly.py`: the same assembly on an Apple GPU with MLX (float32,
  sort-and-scatter merging since MLX has no sparse matrices); benchmark only,
  `fea_solve.py` does not use it.
- As-printed model: `src/gcode_regions.py` reads sliced G-code and labels any
  point as solid (with bead direction), infill zone or gap;
  `src/printed_material.py` turns that into a 6×6 stiffness;
  `src/fea_mesh_stl.py` meshes the STL itself; `fea_solve.py` uses all three
  when `GCODE=` is set. The labelled material is cached per run folder
  (`runs/LABEL/material_PART.npz`, written atomically) and shared by later
  jobs on that folder. `src/voxel_fea.py` resolves single printed lines
  (infill unit cells, lid-strip check). `src/removal_sweep.py`,
  `heat_creep_estimates.py`, `collect_printed_results.py`,
  `printed_study_figures.py` and `build_as_printed_doc.py` produce the data,
  figures and document (`heat_creep_estimates.py` and `printed_study_figures.py`
  were written for the earlier layout's lid and have not been run since). `src/drop_transient.py` and the `DROP_` cases were
  written but never run at full size.
- `src/build_interactive_3d.py` writes the self-contained 3D page (three.js
  r147 embedded; pass the folder holding `three.min.js` and
  `OrbitControls.js`); `src/test_interactive_3d.py` drives it with real mouse
  events through Playwright and Chrome. Rebuild and rerun the tests after any
  change to the generator or the page.
- `src/stress_images.py`, `reinforcement_sections_figure.py`,
  `memory_bandwidth_plot.py`, `render_box.py`: pictures in `docs/images/`.
- `src/build_visual_report.py`: the static HTML report.
- `src/bambu_flatten_presets.py`, `bambu_make_x2d_project.py`: Bambu Studio
  project for the X2D (macOS application paths).

## Rules that are easy to break

- **The generator's checks are the acceptance test for geometry.** After any
  change to a dimension or feature, run it; all 15 checks must pass and it
  must exit 0. Do not loosen a check to make it pass.
- **The mesh geometry is a second copy of the shape.** `fea_mesh.py` reads the
  generator's constants but builds its own solids. A new or changed feature
  must be added there too, or the simulation no longer matches the STL.
- **Loads and supports live in three places**: `fea_solve.py` (the model),
  `stress_images.py` (arrows and cones in the pictures) and
  `docs/simulation.md` (the table). Change them together.
- **Every number in `README.md` and `docs/` must trace to a file**:
  `docs/data/fea_results_before_after.json`, `docs/data/solver_logs/`, the PCM
  recording, or slicer output. After a new simulation run, update the JSON,
  the logs, the pictures, the tables and the HTML report in the same change.
- **State facts only.** No claims of strength or quality beyond the numbers.
- **Compare like with like.** Before/after comparisons use the same mesh sizes
  (base 1.5 / 0.6 mm, lid 1.2 / 0.5 mm). Corner peak stresses move by about 5%
  between two meshes of the same shape; do not report smaller differences as
  real.
- **`docs/as-printed-simulation.md` is generated** by
  `src/build_as_printed_doc.py` from the data files; it does not exist until
  the as-printed runs have been made for the current layout.
- **No load tests on the lid.** The owner decided on 2026-11-28 that the lid is
  never load-tested; plans and job lists cover the base only, and a lid change
  rests on the generator's checks. `docs/data/upright_lid_solid.json` stays as
  the record of the earlier lid runs.
- **A base shape change makes every base result stale**, solid and as printed:
  re-slice, re-mesh (the STL mesh on a machine where gmsh loads) and rerun.
- **gmsh on an STL is fragile.** `fea_mesh_stl.py` can fail ("Wrong topology",
  "HXT 3D mesh failed") or, rarely, give flat tetrahedra that turn the
  matrix into NaN; it now rejects a mesh with a tetrahedron below 1e-10 mm³.
  Mesh again with another `SUBDIV` (2.0–3.5 worked for the upright bases);
  gmsh is multithreaded, so the same setting can fail once and work the
  next time. A solve whose residual is `nan` points to the mesh.
- **The Docker image holds the generator of its commit.** Runs of another
  shape need that shape's `src/` and `models/` mounted over `/app/src` and
  `/app/models`; the mass check in `fea_solve.py` stops a run whose STL,
  mesh and G-code do not belong together.
- **Check the true residual, not the running one.** The conjugate-gradient
  loop restarts when they differ; a result with a true residual far above
  1e-8 is not converged, whatever the iteration log says.
- **`ASM=gpu` must abort when no GPU is present.** A run must never fall back
  to CPU assembly silently.
- **`gpu_assembly.py` must keep matching scikit-fem.** After changing it, run
  `test_gpu_assembly.py ... compare` on a small mesh; the relative difference
  should stay near 1e-15 and the matrix symmetric.
- **The HTML report contains no JavaScript** and must render fully without it.
  Images are embedded; rebuild it with `build_visual_report.py`, do not edit
  it by hand.
- **Paths in scripts are relative to the repository** (derived from
  `__file__`). No absolute paths.

## Verifying a change

1. Geometry: run the generator; check the printed sizes and volumes; open or
   render the STL when the shape changed (`render_box.py`).
2. Simulation code: mesh a coarse lid (`fea_mesh.py lid final 4 2`), solve one
   case on it, and check that the reactions equal the applied load and the
   true residual is below about 1e-8. `ASM=cpu` works without a GPU only where
   CuPy is not installed; with CuPy present the solver always uses the GPU.
3. Pictures and figures: regenerate, then look at the images.
4. Documents: check that every relative link and image path exists, and that
   changed numbers agree between `README.md`, `docs/*.md` and the report.

## Conventions

- Scratch and throwaway code, meshes and run output stay outside this
  repository.
- File names say what the file holds; no version suffixes.
- Every folder has a `README.md` with one row per file or subfolder. Add,
  rename or remove a file → update that README in the same change. The top
  `README.md` holds numbers, short bullets, pictures and links only, and its
  repository layout lists folders only; explanations go to `docs/`.
- No host names, IP addresses, user names, machine paths or access tokens in
  files or commit messages. Hardware model names are fine.
- Local secrets (Telegram, GitHub and other services) live in `.env` at the repository
  root, which is git-ignored and outside the Docker build context. Read them
  from there; never copy them into a tracked file, a command line that is
  logged, or a commit message.
- `docs/` holds markdown files led by figures and tables (charts, pictures);
  a text-only document does not belong there. No walls of text: no paragraph
  over about three lines; prose goes into tables, short bullets, figures or
  mermaid diagrams, long raw output into `<details>` blocks. HTML pages go in `docs/html/`.
- Every change gets a bullet in `changelog/YYYY-MM-DD.md` for the day it is
  made (create the file if it is the first change that day, and add its row
  to `changelog/README.md`); name the commit hash once it exists.
- Git: commit message describes the change only, no co-author or tool
  attribution lines. Commit and push to `main` when a task is done.

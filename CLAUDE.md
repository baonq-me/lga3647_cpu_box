# CLAUDE.md

Guidance for AI coding agents working in this repository.

## What this is

A 3D-printable storage box for 12 bare LGA-3647 CPUs: a Python generator that
writes the STLs, a finite-element check of the shape in PETG (stiffness matrix
assembled on the GPU), and the documents and pictures that record the results.
Nothing here has been printed or load-tested.

Layout: generator, simulation and figure scripts → `src/` (flat, scripts import
their siblings) · STLs, slicer project, GLB → `models/` · documents, report,
result data, images → `docs/`, one topic per file.

## Commands

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python src/make_lga3647_box.py                    # 14 checks + STLs in models/
venv/bin/python src/make_lga3647_cpu.py                    # simplified CPU model, models/lga3647_cpu_model.stl
venv/bin/pip install -r requirements-gpu.txt               # NVIDIA GPU, CUDA 13
PY=venv/bin/python GPU=0 src/run_all_cases.sh work         # mesh + 12 load cases
venv/bin/python src/test_gpu_assembly.py work/final/lid.msh compare   # GPU vs CPU matrix, small meshes only
venv/bin/python src/stress_images.py work docs/images/stress
venv/bin/python src/reinforcement_sections_figure.py
venv/bin/python src/render_box.py                          # renders + GLB
venv/bin/python src/build_visual_report.py                 # docs/*.html from docs/data and docs/images
```

Always run Python through the venv. There is no test suite; verify a change as
described below. Meshes, matrices and solver output go in a work directory
outside the repository, never in it.

## How it fits together

- `src/make_lga3647_box.py`: all dimensions as module constants, the geometry
  (manifold3d booleans), the checks, the STL export. Axes: x = CPU long edge,
  y = stacking direction, z = up; millimetres. The lid is modelled closed and
  exported flipped, top face on the bed.
- `src/fea_mesh.py`: rebuilds the geometry in gmsh from the generator's
  constants and writes `VARIANT/PART.msh` + `params_PART.json`. A variant whose
  name starts with `baseline` leaves the reinforcement features out.
- `src/fea_solve.py`: the six load cases (`LC1`–`LC6`), loads and supports,
  conjugate-gradient solve on the GPU, stress recovery, `res_*.json` and
  `field_*.npz`.
- `src/gpu_assembly.py`: stiffness matrix for quadratic tetrahedra with CuPy,
  in scikit-fem's degree-of-freedom numbering.
- `src/cpu_assembly.py`: multi-process scikit-fem assembly, used for timing
  comparisons and as the CPU fallback.
- `src/stress_images.py`, `reinforcement_sections_figure.py`,
  `memory_bandwidth_plot.py`, `render_box.py`: pictures in `docs/images/`.
- `src/build_visual_report.py`: the static HTML report.
- `src/bambu_flatten_presets.py`, `bambu_make_x2d_project.py`: Bambu Studio
  project for the X2D (macOS application paths).

## Rules that are easy to break

- **The generator's checks are the acceptance test for geometry.** After any
  change to a dimension or feature, run it; all 14 checks must pass and it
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
  Keep the statement that nothing was printed or physically tested until
  someone has done so.
- **Compare like with like.** Before/after comparisons use the same mesh sizes
  (base 1.5 / 0.6 mm, lid 1.2 / 0.5 mm). Corner peak stresses move by about 5%
  between two meshes of the same shape; do not report smaller differences as
  real.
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
   true residual is below about 1e-8. `ASM=cpu` works without a GPU.
3. Pictures and figures: regenerate, then look at the images.
4. Documents: check that every relative link and image path exists, and that
   changed numbers agree between `README.md`, `docs/*.md` and the report.

## Conventions

- Scratch and throwaway code, meshes and run output stay outside this
  repository.
- File names say what the file holds; no version suffixes.
- No host names, IP addresses, user names, machine paths or access tokens in
  files or commit messages. Hardware model names are fine.
- Git: commit message describes the change only, no co-author or tool
  attribution lines. Commit and push only when the owner asks.

# lga3647_cpu_box

3D-printable storage box for 12 bare LGA-3647 CPUs (Intel Xeon Scalable, non-fabric package): base and lid from a Python generator, checked by finite-element simulation in PETG.

- Not printed or physically tested; strength numbers are from simulation, print numbers from slicer output.

## Two versions

| | Upright (current) | Earlier layout |
|---|---|---|
| | ![Upright version](docs/images/renders/lga3647_cpu_box_01_front_right.png) | ![Earlier layout](docs/images/renders/earlier_layout/lga3647_cpu_box_01_front_right.png) |
| CPU orientation | standing on a short edge (76 mm tall) | standing on a long edge (56.5 mm tall) |
| Closed size | 66.4 × 129.8 × 82.1 mm (0.71 L) | 88.3 × 129.8 × 63.6 mm (0.73 L) |
| Base / lid volume | 148.7 / 80.4 cm³ | 172.3 / 78.0 cm³ |
| Floor / walls | floor 2.0, side walls 1.8, end walls 3.0 mm | 3.0 / 3.0 mm |
| Filament, X2D (base + lid) | 167 + 86 g | 179 g + lid not sliced on the X2D |
| Simulation | base load-tested as printed (G-code material) | solid plastic, base and lid, before/after reinforcement |
| Files | [`models/`](models/): base STL, lid STL, X2D project | [`models/earlier_layout/`](models/earlier_layout/): base STL, lid STL, X2D project (base only) |

- The upright version is the one the generator builds now. Earlier layout: generator of commit `81d0be7`. Details: [docs/design.md](docs/design.md#versions).

## The box (upright version)

| | |
|---|---|
| Capacity | 12 CPUs, standing upright on a short edge (76 mm tall), 10.0 mm pitch |
| Closed size | 66.4 × 129.8 × 82.1 mm (0.71 L) |
| Base | 66.4 × 129.8 × 78.3 mm, 148.7 cm³ |
| Lid | 66.4 × 129.8 × 60.1 mm, 80.4 cm³ |
| Floor and walls | floor 2.0 mm, side walls 1.8 mm, end walls 3.0 mm; dividers 1.6 mm; lid top 3.6 mm |
| Bottom | flat |
| Supports needed | none (sliced with supports off) |

- CPU: substrate 76.0 × 56.5 mm, 5.525 ± 0.269 mm thick, land-side components up to 1.219 mm (Intel TMSDG 616776).
- 15 geometric checks on every build, all passing (including: every wall at least two printed lines thick). Details: [docs/design.md](docs/design.md).

![Nine views of the box](docs/images/renders/lga3647_cpu_box_all_angles.png)

## Load test of the printed base

- Since 2026-11-28: floor 2.0 mm, side walls 1.8 mm, end walls 3.0 mm (were all 3.0 mm): **254 g filament for base and lid instead of 276 g (−22 g, −8%)**.
- Model: material read from the sliced G-code (X2D, 4 walls, 5 + 5 solid layers, 15% gyroid, 0.20 mm) on a mesh of the STL. Lid not tested.

| Case | Peak stress (MPa) | Tension across layers (MPa) | Deflection (mm) | Safety factor at the peak | Same, finer mesh | Safety factor 1–2 mm from the peak (both meshes) |
|---|---|---|---|---|---|---|
| Base on a table, 12 CPUs | 0.002 | 0.001 | 0.000 | 21,859× | not run | 41,000× |
| Bridged at both short ends | 0.286 | 0.050 | 0.003 | 136× | not run | 915× |
| Held by one short end | 0.911 | 0.330 | 0.033 | 42.8× | 37.2× | 51.6× |
| Standing on its end | 2.831 | 1.091 | 0.081 | 11.1× | 5.56× | 69.9× |
| Lying on its long side | 0.249 | 0.123 | 0.007 | 134× | 123× | 153× |

- Lowest carrying safety factor: **51.6×** 1–2 mm from the peak (both meshes); 3.0 mm walls: 50.0×. The lowest peak value, 5.56×, sits at the sharp corner where a divider meets the top of the side wall and changes with the mesh.
- Levering a CPU against a divider, limit force: 10.8 N (one rail segment 8.4 N); 3.0 mm walls: 10.1 N (8.1 N). A CPU weighs 1.1 N.
- Tip-over of the loaded, closed box: 39.7° over a long edge.
- Variant comparison, method, checks: [thinner-walls report](docs/lga3647_cpu_box_thinner_walls_report.html), [data](docs/data/thinner_walls_comparison.json). Load test with 3.0 mm walls: [docs/as-printed-simulation.md](docs/as-printed-simulation.md).
- [Interactive 3D model](docs/lga3647_cpu_box_interactive_3d.html): take a CPU out and put it back with the mouse (download and open).

| Divider levered, 10 N | Base held by one end |
|---|---|
| ![Divider levered sideways](docs/images/stress_printed_thin_walls/LC7_base_divider_lever_10N.png) | ![Base held by one end](docs/images/stress_printed_thin_walls/LC3_base_held_one_end.png) |

## Earlier layout: solid-plastic results

- CPUs on a long edge, closed size 88.3 × 129.8 × 63.6 mm; not rerun for the upright layout. Method and definitions: [docs/simulation.md](docs/simulation.md).

| Load case | Peak stress, MPa (before → after) | Largest deflection, mm (before → after) | Safety factor (before → after) |
|---|---|---|---|
| Base flat on a table, 12 CPUs | 0.001 → 0.001 | 0.000 → 0.000 | 28,183× → 27,545× |
| Base supported only at both short ends | 0.082 → 0.078 | 0.003 → 0.003 | 388× → 391× |
| Base gripped at one short end | 0.557 → 0.561 | 0.026 → 0.025 | 32× → 33× |
| Box standing on its end | 0.310 → 0.326 | 0.046 → 0.044 | 111× → 108× |
| Lid with 100 N spread on top | 4.126 → 2.885 | 0.557 → 0.335 | 5.9× → 8.0× |
| Box upside-down, 12 CPUs on the lid | 0.522 → 0.395 | 0.071 → 0.047 | 25× → 35× |

| Lid under 100 N, before: peak 4.13 MPa, sag 0.56 mm | After: peak 2.88 MPa, sag 0.33 mm |
|---|---|
| ![Lid stress before reinforcement](docs/images/stress/LC5_before.png) | ![Lid stress after reinforcement](docs/images/stress/LC5_lid_stack_100N.png) |

- Reinforced: lid ceiling corner (1.5 mm chamfer, gusset along the long sides, lid top 3.0 → 3.6 mm), plinth step (1 mm fillet), divider-to-side-wall joints (1.2 mm fillet). Details: [docs/design.md](docs/design.md).

![Before and after cross-sections](docs/images/reinforcement_before_after_sections.png)

## Solver benchmark

| Matrix assembly | Lid, 3.4 million unknowns | Base, 2.7 million unknowns | Peak GPU memory (lid / base) | Peak system RAM (lid / base) |
|---|---|---|---|---|
| 40 CPU cores (2 × Xeon Gold 6230) | 351 s | 324 s | – | not measured |
| 24 CPU cores (Threadripper PRO 5965WX) | 243 s | 161 s | – | 31 / 19 GiB |
| 56 CPU cores (Arm Neoverse-N1, 64-core machine) | 134 s | 99 s | – | 44 GB (whole run) |
| Apple M4 (10-core GPU, MLX, float32) | 25.4–26.2 s | 16.0–16.5 s | 23.5 / 19.7 GiB | 12.6–19.8 / 14.5 GiB |
| 1 × RTX A3000 (12 GB laptop GPU) | 9.4 s | 6.4 s | 10.2 / 7.3 GiB | 11.2 / 8.4 GiB |
| 1 × Tesla T4 | 8.8 s | 6.1 s | 13.8 / 6.9 GiB | 11.3 / 8.5 GiB |
| RTX 3090 | 3.8 s | 2.6–2.7 s | 9.7–11.1 / 6.8–7.1 GiB | 11.3–11.6 / 8.5 GiB |
| RTX 4090 | 2.1–2.3 s | 1.6–1.7 s | 9.0–9.9 / 6.9–9.1 GiB | 11.2 / 8.4 GiB |
| RTX 5090 | 1.5–2.2 s | 1.1–1.4 s | 7.7–14.1 / 6.4–7.1 GiB | 10.9–11.7 / 8.5–8.6 GiB |

- Stiffness-matrix assembly of the same two meshes on each machine; CuPy on NVIDIA cards, MLX on the Apple M4, scikit-fem on CPUs.
- The Apple M4 computes in float32 (Metal has no float64); its memory columns share one 24 GB unified memory.
- How each row was measured, raw output, first-run and copy-back times: [docs/gpu-assembly.md](docs/gpu-assembly.md).

## Printing

| Printer and slicer | Part | Time | Filament | Layers |
|---|---|---|---|---|
| Bambu Lab X2D, Bambu Studio 2.9.1 | Base | 5 h 3 m | 167 g | 392 |
| Bambu Lab X2D, Bambu Studio 2.9.1 | Lid | 2 h 6 m | 86 g | 300 |
| Creality Ender-3 V3 SE, Creality Print (earlier layout, not re-sliced) | Base | 10 h 51 m | 174 g | 299 |
| Creality Ender-3 V3 SE, Creality Print (earlier layout, not re-sliced) | Lid | 3 h 34 m | 75 g | 208 |

- [`models/lga3647_cpu_box.3mf`](models/lga3647_cpu_box.3mf): X2D project with the base, the settings of the load test. Details: [docs/printing.md](docs/printing.md).

## Repository layout

| Folder | Content |
|---|---|
| [`models/`](models/README.md) | current box: base and lid STLs, X2D project, GLB, CPU model |
| [`models/earlier_layout/`](models/earlier_layout/README.md) | earlier version: base and lid STLs, X2D project |
| [`src/`](src/README.md) | generator, meshing, solver, GPU assembly, figures, report builders |
| [`docs/`](docs/README.md) | documents, reports, plans, interactive 3D page |
| [`docs/data/`](docs/data/README.md) | result data |
| [`docs/data/solver_logs/`](docs/data/solver_logs/README.md) | solver logs |
| [`docs/images/`](docs/images/README.md) | renders, stress pictures, figures |

## Reproduce

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python src/make_lga3647_box.py              # checks + STLs in models/
venv/bin/pip install -r requirements-gpu.txt         # NVIDIA GPU, CUDA 13
PY=venv/bin/python src/run_all_cases.sh work         # 12 load cases
```

## Limits

- No physical test: fit, the lid's detent and single-CPU removal are untested.
- Corner stresses depend on mesh size; the same mesh sizes were used before and after.
- Upright layout: only the base was simulated, as printed, for one set of print settings; the upright lid was not, and its corner gussets shrank with the walls (about 4.5 g of the filament saving is in the lid). The solid-plastic tables are for the earlier layout.
- The model is solid material; a print has 15% infill inside the lid top and the floor.
- The lid model ignores the 11 dividers, which the lid touches after 0.2 mm of sag.
- Material values are from Prusament and Ultimaker PETG data sheets. Drops, heat and creep were not simulated.
- Plain PETG is an electrical insulator, not an ESD-safe material.

## Documents

- [Design](docs/design.md)
- [Thinner walls: comparison and load test of the current base](docs/lga3647_cpu_box_thinner_walls_report.html) (static HTML)
- [Load test of the printed base with 3.0 mm walls](docs/as-printed-simulation.md)
- [Load-test plan](docs/load-test-plan.md)
- [Interactive 3D model](docs/lga3647_cpu_box_interactive_3d.html) (static page with JavaScript, download to view)
- [Simulation](docs/simulation.md) (earlier layout, solid plastic)
- [GPU assembly](docs/gpu-assembly.md)
- [Printing](docs/printing.md)
- [Memory bandwidth during CPU assembly](docs/memory-bandwidth.md)
- [HTML report](docs/lga3647_cpu_box_visual_report_reinforcement_petg_strength.html) (static page, download to view)

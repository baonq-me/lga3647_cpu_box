# lga3647_cpu_box

3D-printable storage box for 12 bare LGA-3647 CPUs (Intel Xeon Scalable, non-fabric package): base and lid from a Python generator, checked by finite-element simulation in PETG.

![Box loaded with 12 CPUs](docs/images/renders/lga3647_cpu_box_01_front_right.png)

## The box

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
- Variant comparison, method, checks: [thinner-walls report](docs/html/lga3647_cpu_box_thinner_walls_report.html), [data](docs/data/thinner_walls_comparison.json). Load test with 3.0 mm walls: [docs/as-printed-simulation.md](docs/as-printed-simulation.md).
- [Interactive 3D model](docs/html/lga3647_cpu_box_interactive_3d.html): take a CPU out and put it back with the mouse (download and open).

![Safety factor and limit force of every load test](docs/images/load_tests.png)

| On a table, 12 CPUs | Bridged at both short ends |
|---|---|
| ![LC1](docs/images/stress_printed_thin_walls/LC1_base_on_table.png) | ![LC2](docs/images/stress_printed_thin_walls/LC2_base_carried_by_ends.png) |

| Held by one short end | Standing on its end |
|---|---|
| ![LC3](docs/images/stress_printed_thin_walls/LC3_base_held_one_end.png) | ![LC4](docs/images/stress_printed_thin_walls/LC4_base_on_end_cpus_on_rails.png) |

| Lying on its long side | Divider levered, 10 N |
|---|---|
| ![LC4b](docs/images/stress_printed_thin_walls/LC4b_base_on_long_side.png) | ![LC7](docs/images/stress_printed_thin_walls/LC7_base_divider_lever_10N.png) |

| One rail segment, 10 N | |
|---|---|
| ![LC8](docs/images/stress_printed_thin_walls/LC8_base_rail_segment_10N.png) | |

- Chart data: [`docs/data/thinner_walls_comparison.json`](docs/data/thinner_walls_comparison.json), drawn by `src/load_tests_chart.py`.

## Solver benchmark

![Stiffness-matrix assembly time per machine](docs/images/solver_benchmark.png)

| Matrix assembly | Lid, 3.4 million unknowns | Base, 2.7 million unknowns | Peak GPU memory (lid / base) | Peak system RAM (lid / base) | $/h | Lid assemblies per $1 |
|---|---|---|---|---|---|---|
| 40 CPU cores (2 × Xeon Gold 6230) | 351 s | 324 s | – | not measured | – | – |
| 24 CPU cores (Threadripper PRO 5965WX) | 243 s | 161 s | – | 31 / 19 GiB | – | – |
| 56 CPU cores (Arm Neoverse-N1, 64-core machine) | 134 s | 99 s | – | 44 GB (whole run) | – | – |
| Apple M4 (10-core GPU, MLX, float32) | 25.4–26.2 s | 16.0–16.5 s | 23.5 / 19.7 GiB | 12.6–19.8 / 14.5 GiB | – | – |
| 1 × RTX A3000 (12 GB laptop GPU) | 9.4 s | 6.4 s | 10.2 / 7.3 GiB | 11.2 / 8.4 GiB | – | – |
| 1 × Tesla T4 | 8.8 s | 6.1 s | 13.8 / 6.9 GiB | 11.3 / 8.5 GiB | 0.098 (list) | 4,174 |
| GB10 (Arm, 128 GB unified memory) | 7.6–8.0 s | 5.7–5.9 s | n/a (unified); CuPy pool 6.8–7.2 / 5.7 GiB | 11.3–11.6 / 8.5 GiB | 0.404 | 1,142 |
| RTX 3080 20 GB (memory-modified) | 5.1–5.3 s | 3.5–3.6 s | 11.0–11.6 / 6.9–7.5 GiB | 11.3–11.6 / 8.5 GiB | 0.088 | 7,867 |
| A40 | 5.1–5.2 s | 3.7–4.2 s | 9.9–12.5 / 7.0–7.1 GiB | 11.2–11.5 / 8.4 GiB | 0.469 | 1,490 |
| RTX 5060 Ti 16 GB | 3.8–3.9 s | 2.8 s | 9.8–13.5 / 7.0–7.4 GiB | 11.4–11.7 / 8.6 GiB | 0.104 | 8,991 |
| RTX 3090 | 3.8 s | 2.6–2.7 s | 9.7–11.1 / 6.8–7.1 GiB | 11.3–11.6 / 8.5 GiB | 0.177 | 5,352 |
| RTX 4070 Ti SUPER | 2.8–2.9 s | 2.0–2.1 s | 11.0–13.1 / 7.0–7.1 GiB | 11.2–11.5 / 8.4 GiB | 0.188 | 6,719 |
| RTX PRO 4000 Blackwell | 2.8 s | 2.1 s | 9.7–13.9 / 7.1–8.1 GiB | 11.4–11.7 / 8.6 GiB | 0.257 | 5,003 |
| RTX 4080 | 2.7 s | 2.0 s | 8.6–9.9 / 6.9–7.1 GiB | 11.2–11.5 / 8.4 GiB | 0.244 | 5,464 |
| CMP 170HX (40 GB reported) | 2.5 s | 1.9–2.0 s | 8.1–9.9 / 6.9–7.9 GiB | 11.3–11.6 / 8.5 GiB | 0.215 | 6,698 |
| RTX 4090 | 2.1–2.3 s | 1.6–1.7 s | 9.0–9.9 / 6.9–9.1 GiB | 11.2 / 8.4 GiB | 0.402 (list) | 4,071 |
| A100 PCIe 40 GB | 1.9 s | 1.5 s | 8.0–10.2 / 7.1–9.1 GiB | 11.2–11.5 / 8.4 GiB | 0.601 | 3,153 |
| RTX 5090 | 1.5–2.2 s | 1.1–1.4 s | 7.7–14.1 / 6.4–7.1 GiB | 10.9–11.7 / 8.5–8.6 GiB | 0.495 | 3,931 |
| RTX 5080 | 1.8–1.9 s | 1.3 s | 8.4–13.1 / 6.9–7.5 GiB | 11.4–11.7 / 8.6 GiB | 0.224 | 8,687 |
| H100 PCIe 80 GB | 1.5 s | 1.1–1.3 s | 7.4–10.0 / 7.2–7.8 GiB | 11.3–11.6 / 8.5–8.6 GiB | 2.430 | 988 |
| RTX PRO 6000 Blackwell Workstation | 1.2 s | 0.9 s | 7.7–8.8 / 7.4 GiB | 11.3–11.6 / 8.5 GiB | 1.404 | 2,137 |
| GB300 (Arm) | 0.9 s | 0.7 s | 9.7–13.1 / 6.6–6.7 GiB | 11.4–11.8 / 8.6–8.7 GiB | 9.377 | 427 |

- Stiffness-matrix assembly of the same two meshes on each machine; CuPy on NVIDIA cards, MLX on the Apple M4, scikit-fem on CPUs.
- The Apple M4 computes in float32 (Metal has no float64); its memory columns share one 24 GB unified memory.
- The GB10 and GB300 are Arm machines; the GB10's GPU shares 128 GB with its CPU, so nvidia-smi reports no GPU memory use (the column shows CuPy's pool).
- 13 GPUs were added on 2026-11-28 in rented a cloud provider containers; on all of them the mesh files, element counts and non-zero counts match the other rows.
- How each row was measured, raw output, first-run and copy-back times: [docs/gpu-assembly.md](docs/gpu-assembly.md).
- Chart data: [`docs/data/solver_benchmark.json`](docs/data/solver_benchmark.json), drawn by `src/solver_benchmark_chart.py`.

![Lid-matrix assemblies per dollar of GPU rental](docs/images/price_performance.png)

- $/h: what the rented a cloud provider container cost on 2026-11-28; "list" = measured on an own machine, priced at the cheapest verified a cloud provider offer of that GPU the same day. The RTX 5090 price is that of the first of its two containers.
- Lid assemblies per $1 = 3600 / (middle of the lid time range × $/h); the assembly step only, without boot, setup or copy-back.
- Highest: RTX 5060 Ti 16 GB (8,991), RTX 5080 (8,687), RTX 3080 20 GB (7,867). Fastest: GB300 (lid 0.9 s, 427 per $1), RTX PRO 6000 (1.2 s, 2,137 per $1).
- Chart: `src/price_performance_chart.py`.

## Printing

| Printer and slicer | Part | Time | Filament | Layers |
|---|---|---|---|---|
| Bambu Lab X2D, Bambu Studio 2.9.1 | Base | 5 h 3 m | 167 g | 392 |
| Bambu Lab X2D, Bambu Studio 2.9.1 | Lid | 2 h 6 m | 86 g | 300 |

- Material: PETG (Generic PETG preset), 0.4 mm nozzle.
- Layer height: 0.20 mm.
- Walls: 4 loops; top / bottom shells: 5 / 5 layers.
- Infill: 15% gyroid.
- Temperatures: nozzle 255 °C, bed 70 °C, textured PEI plate.
- Maximum volumetric speed: 12 mm³/s.
- Supports: off; brim: off.
- Orientation: base upright, bottom on the bed; lid upside down, top face on the bed (as exported).

## Repository layout

| Folder | Content |
|---|---|
| [`models/`](models/README.md) | current box: base and lid STLs, X2D project, GLB, CPU model |
| [`src/`](src/README.md) | generator, meshing, solver, GPU assembly, figures, report builders |
| [`docs/`](docs/README.md) | documents (markdown with figures) |
| [`docs/html/`](docs/html/README.md) | HTML reports, plans, interactive 3D page |
| [`docs/data/`](docs/data/README.md) | result data |
| [`docs/data/solver_logs/`](docs/data/solver_logs/README.md) | solver logs |
| [`docs/images/`](docs/images/README.md) | renders, stress pictures, figures |
| [`changelog/`](changelog/README.md) | one file per day of changes |

## Reproduce

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python src/make_lga3647_box.py              # checks + STLs in models/
venv/bin/pip install -r requirements-gpu.txt         # NVIDIA GPU, CUDA 13
PY=venv/bin/python src/run_all_cases.sh work         # 12 load cases
```

## Limits

- Corner stresses depend on mesh size; the same mesh sizes were used before and after.
- Only the base was simulated as printed, for one set of print settings; the lid was simulated in solid plastic only.
- The lid model is solid material; a print has 15% infill inside the lid top.
- The lid model ignores the 11 dividers, which the lid touches after 0.2 mm of sag.
- Material values are from Prusament and Ultimaker PETG data sheets. Drops, heat and creep were not simulated.
- Plain PETG is an electrical insulator, not an ESD-safe material.

## Documents

- [Design](docs/design.md)
- [Thinner walls: comparison and load test of the current base](docs/html/lga3647_cpu_box_thinner_walls_report.html) (static HTML)
- [Load test of the printed base with 3.0 mm walls](docs/as-printed-simulation.md)
- [Load-test plan](docs/html/lga3647_cpu_box_upright_load_test_plan.html) (static HTML)
- [Interactive 3D model](docs/html/lga3647_cpu_box_interactive_3d.html) (static page with JavaScript, download to view)
- [GPU assembly](docs/gpu-assembly.md)
- [Printing](docs/printing.md)
- [Memory bandwidth during CPU assembly](docs/memory-bandwidth.md)
- [All documents](docs/README.md)

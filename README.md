# lga3647_cpu_box

3D-printable storage box for 12 bare LGA-3647 CPUs (Intel Xeon Scalable, non-fabric package): base and lid from a Python generator, checked by finite-element simulation in PETG.

![Box loaded with 12 CPUs](docs/images/renders/lga3647_cpu_box_01_front_right.png)

## The box

| | |
|---|---|
| Capacity | 12 CPUs, standing upright on a short edge (76 mm tall), 9.4 mm pitch |
| Closed size | 64.0 × 120.5 × 81.1 mm (0.63 L) |
| Base | 64.0 × 120.5 × 77.3 mm, 96.7 cm³ |
| Lid | 64.0 × 120.5 × 59.1 mm, 61.3 cm³ |
| Floor and walls | floor 1.0 mm, side walls 1.2 mm, end walls 2.25 mm; dividers 1.0 mm; lid walls 1.8 mm, lid top 3.6 mm |
| Bottom | flat |
| Supports needed | none (sliced with supports off) |

- CPU: substrate 76.0 × 56.5 mm, 5.525 ± 0.269 mm thick, land-side components up to 1.219 mm (Intel TMSDG 616776).
- 15 geometric checks on every build, all passing (including: every wall at least two printed lines thick). Details: [docs/design.md](docs/design.md).

![Nine views of the box](docs/images/renders/lga3647_cpu_box_all_angles.png)

## Load test of the printed base

- Since 2026-12-01: floor 1.0 mm, end walls 2.25 mm, dividers 1.0 mm (were 2.0 / 2.4 / 1.4 mm): **175 g filament for base and lid instead of 206 g (−31 g, −15%)**; 254 g on 2026-11-28, 276 g with the all-3.0 mm walls of 2026-11-27.
- Pass rules: carrying safety factor 3–5× aimed for, at least 3.2 N to lever a divider or rail, no hole or pocket in the G-code; of seven variants one passed, d10. The 3–5× band was not reached: levering limits first.
- Base print 4 h 2 m instead of 4 h 38 m (Bambu Studio total time).
- Model: material read from the sliced G-code (X2D, 4 walls, 5 + 5 solid layers, 15% gyroid, 0.20 mm) on a mesh of the STL. Lid not tested.

| Case | Peak stress (MPa) | Tension across layers (MPa) | Deflection (mm) | Safety factor at the peak | Same, finer mesh | Safety factor 1–2 mm from the peak (both meshes) |
|---|---|---|---|---|---|---|
| Base on a table, 12 CPUs | 0.002 | 0.000 | 0.000 | 16,119× | not run | 78,000× |
| Bridged at both short ends | 0.230 | 0.150 | 0.004 | 103× | not run | 816× |
| Held by one short end | 0.857 | 0.338 | 0.036 | 45.5× | 39.6× | 45.5× |
| Standing on its end | 6.575 | 1.668 | 0.272 | 5.93× | 12.1× | 23.8× |
| Lying on its long side | 0.333 | 0.188 | 0.010 | 87.1× | 78.6× | 119× |

- Lowest carrying safety factor: **23.8×** 1–2 mm from the peak (both meshes; before 2026-12-01: 21.2×). The lowest peak value, 5.93×, sits at the sharp corner where a divider meets the top of the side wall and changes with the mesh.
- Levering a CPU against a divider, limit force: 3.4 N (one rail segment 3.2 N); before 2026-12-01: 9.2 N (7.5 N). A CPU weighs 1.1 N.
- Tip-over of the loaded, closed box: 39.2° over a long edge (before: 38.7°).
- How the load tests are done (reusable for other printed parts): [docs/load-testing-method.md](docs/load-testing-method.md).
- Variant comparison of 2026-12-01: [docs/safety-factor-3-to-5.md](docs/safety-factor-3-to-5.md), [data](docs/data/safety_factor_3_to_5_comparison.json). Earlier: [docs/safety-factor-15.md](docs/safety-factor-15.md) (2026-11-29), [thinner-walls report](docs/html/lga3647_cpu_box_thinner_walls_report.html) (2026-11-28), load test with 3.0 mm walls: [docs/as-printed-simulation.md](docs/as-printed-simulation.md).
- [Interactive 3D model](docs/html/lga3647_cpu_box_interactive_3d.html): take a CPU out and put it back with the mouse (download and open).

![Safety factor and limit force of every load test](docs/images/load_tests.png)

| On a table, 12 CPUs | Bridged at both short ends |
|---|---|
| ![LC1](docs/images/stress_printed_sf3to5/LC1_base_on_table.png) | ![LC2](docs/images/stress_printed_sf3to5/LC2_base_carried_by_ends.png) |

| Held by one short end | Standing on its end |
|---|---|
| ![LC3](docs/images/stress_printed_sf3to5/LC3_base_held_one_end.png) | ![LC4](docs/images/stress_printed_sf3to5/LC4_base_on_end_cpus_on_rails.png) |

| Lying on its long side | Divider levered, 10 N |
|---|---|
| ![LC4b](docs/images/stress_printed_sf3to5/LC4b_base_on_long_side.png) | ![LC7](docs/images/stress_printed_sf3to5/LC7_base_divider_lever_10N.png) |

| One rail segment, 10 N | |
|---|---|
| ![LC8](docs/images/stress_printed_sf3to5/LC8_base_rail_segment_10N.png) | |

- Chart data: [`docs/data/safety_factor_3_to_5_comparison.json`](docs/data/safety_factor_3_to_5_comparison.json), drawn by `src/load_tests_chart.py`.

## Solver benchmark

![Stiffness-matrix assembly time per machine](docs/images/solver_benchmark.png)

- Stiffness-matrix assembly of the same two meshes on each machine; CuPy on NVIDIA cards, MLX on the Apple M4, scikit-fem on CPUs.
- The Apple M4 computes in float32 (Metal has no float64); its GPU memory is part of the 24 GB it shares with the CPU.
- The GB10 and GB300 are Arm machines; the GB10's GPU shares 128 GB with its CPU, so nvidia-smi reports no GPU memory use for it.
- 13 GPUs added on 2026-11-28; on all of them the mesh files, element counts and non-zero counts match the other machines.
- Table of times and peak GPU memory per machine, how each was measured, raw output, first-run and copy-back times: [docs/gpu-assembly.md](docs/gpu-assembly.md#measurements).
- Chart data: [`docs/data/solver_benchmark.json`](docs/data/solver_benchmark.json), drawn by `src/solver_benchmark_chart.py`.

### One load case end to end (RTX 4090)

![One load case end to end on one RTX 4090: 5 min 10 s](docs/images/step_timing_rtx4090.png)

- LC2 (base bridged at both short ends), as printed, fine mesh: 946,929 elements, 4.81 million unknowns; 5 min 10 s on one RTX 4090 with the default cuDSS solver (6 min 45 s with conjugate gradients).
- cuDSS factorization: 158.8 s (52%); the 36.3 GiB of factors do not fit in the card's 24 GB, so 35.2 GiB stay in host memory. Two analyses: 51.7 s (17%) on the CPU.
- Labelling 30.3 million points from the G-code: 49.5 s (16%) on one CPU core; later cases on the same mesh read it from a cache.
- Peak memory: 14.2 GiB on the GPU, 62.5 GiB on the host. Steps, timings and the raw log: [docs/gpu-assembly.md](docs/gpu-assembly.md#one-load-case-end-to-end-rtx-4090).

### Labelling points from the G-code, one CPU core

![Label points from the G-code on one CPU core per machine](docs/images/label_points_benchmark.png)

- The step that labels the 30.3 million points from the G-code (12% of the run above), alone, on one CPU core (medians): Apple M4 35.9 s, GB10 (Cortex-X925 core) 38.6 s, AMD EPYC 9B45 43.1 s, Threadripper PRO 5965WX 49.2 s, Google Axion 53.6 s, AWS Graviton4 54.9 s.
- Drawing the 392 layers takes about three quarters of it; the labels are identical on all six machines.
- GB10: its first round took 107 s and is left out (the machine's memory was largely in use by another job). Details: [docs/gpu-assembly.md](docs/gpu-assembly.md#labelling-points-from-the-g-code-one-cpu-core).
- CPU counters on one AWS Graviton4 core: drawing the layers runs at 3.73 instructions per cycle, looking the points up at 2.85 with 55% back-end stalls (waiting on memory): [docs/label-points-perf-counters.md](docs/label-points-perf-counters.md).

## Printing

| Printer and slicer | Part | Time | Filament | Layers |
|---|---|---|---|---|
| Bambu Lab X2D, Bambu Studio 2.9.2 | Base | 4 h 2 m | 111 g | 387 |
| Bambu Lab X2D, Bambu Studio 2.9.2 | Lid | 1 h 48 m | 64 g | 295 |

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
- [Lighter again, safety factor 3–5× asked: seven variants and the load test of the current base](docs/safety-factor-3-to-5.md) (2026-12-01)
- [Thinner again, safety factor about 15×: four variants and the load test of the base of 2026-11-29](docs/safety-factor-15.md) (2026-11-29)
- [Thinner walls: comparison and load test of the base of 2026-11-28](docs/html/lga3647_cpu_box_thinner_walls_report.html) (static HTML)
- [Load test of the printed base with 3.0 mm walls](docs/as-printed-simulation.md)
- [Load-test plan](docs/html/lga3647_cpu_box_upright_load_test_plan.html) (static HTML)
- [Interactive 3D model](docs/html/lga3647_cpu_box_interactive_3d.html) (static page with JavaScript, download to view)
- [GPU assembly](docs/gpu-assembly.md)
- [Printing](docs/printing.md)
- [Memory bandwidth during CPU assembly](docs/memory-bandwidth.md)
- [All documents](docs/README.md)

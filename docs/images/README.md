# docs/images

Figures used by the README and the documents.

| File | Content |
|---|---|
| `reinforcement_before_after_sections.png` | cross-sections of the three reinforced spots, before and after |
| `removal_sweep.png` | single-CPU removal sweep of the upright layout |
| `lab_machine_memory_bandwidth_intel_pcm.png` | memory bandwidth during multi-process CPU assembly |
| `solver_benchmark.png` | assembly time per machine, lid and base, log scale |
| `label_points_benchmark.png` | 'Label points from the G-code' on one CPU core: Apple M4, GB10, Threadripper PRO 5965WX, Google Axion, AWS Graviton4, AMD EPYC 9B45 |
| `label_points_perf_graviton4.png` | CPU counters of the G-code labelling step per phase on one AWS Graviton4 core |
| `step_timing_rtx4090.png` | one load case (LC2, fine mesh) step by step on the RTX 4090 with the default cuDSS solver, with GPU use |
| `as_printed_mesh_comparison.png` | 3.0 mm as-printed base: standard against finer mesh, safety factor per case and LC7/LC8 stress near the corner |
| `solid_safety_factor_before_after.png` | solid PETG safety factor before and after the reinforcement, earlier layout and upright lid, log scale |
| `copy_back_time.png` | time to copy the assembled matrix back to host memory, 13 GPUs, lid and base |
| `design_dimensions.png` | dimensions of a divider (side walls, window, rails, CPU outline) and of one slot pitch |
| `load_tests.png` | as-printed load tests of the current base (safety factors, levering limits) and the designs of 2026-12-01 |
| `load_tests_sf15.png` | the same chart for the box of 2026-11-29 and the designs of that day, as drawn by `src/load_tests_chart.py` before 2026-12-01 (shown in `docs/safety-factor-15.md`) |
| `print_filament.png` | filament per design, base and lid |
| `renders/` | renders of the box ([README](renders/README.md)) |
| `stress/` | stress pictures, solid plastic, earlier layout ([README](stress/README.md)) |
| `stress_lid_upright/` | stress pictures, solid plastic, current upright lid ([README](stress_lid_upright/README.md)) |
| `stress_printed/` | stress pictures, as printed, upright base with 3.0 mm walls ([README](stress_printed/README.md)) |
| `stress_printed_b3d14/` | stress pictures, as printed, variant B3d14 (1.2 mm lid walls and plinth, 1.4 mm dividers), not adopted ([README](stress_printed_b3d14/README.md)) |
| `stress_printed_sf3to5/` | stress pictures, as printed, the current box (1.0 mm floor, 2.25 mm end walls, 1.0 mm dividers) ([README](stress_printed_sf3to5/README.md)) |
| `stress_printed_sf15/` | stress pictures, as printed, the box of 2026-11-29 (1.2 mm side walls, 2.4 mm end walls, 1.4 mm dividers) ([README](stress_printed_sf15/README.md)) |
| `stress_printed_thin_walls/` | stress pictures, as printed, the box of 2026-11-28 (1.8 mm side walls, 3.0 mm end walls) ([README](stress_printed_thin_walls/README.md)) |

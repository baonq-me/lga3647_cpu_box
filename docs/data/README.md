# docs/data

Result data. Every number in the README and the documents traces to a file here.

| File | Content |
|---|---|
| `safety_factor_3_to_5_comparison.json` | comparison of 2026-12-01 and the current box: per variant the dimensions, generator checks, filament, sizes, G-code check with the end-wall strip count, safety factors per case and mesh, levering limits, pass verdict; generator attempts, deviations from the plan, tip-over |
| `safety_factor_15_comparison.json` | comparison of 2026-11-29 and the box of that day: per variant the dimensions, filament, sizes, safety factors per case and mesh, levering limits, pass verdict, G-code check, tip-over, run checks |
| `thinner_walls_comparison.json` | thinner-wall comparison and the box of 2026-11-28: per design the filament, sizes, safety factors per case and mesh, levering limits, tip-over, run checks |
| `as_printed_results.json` | as-printed load test of the upright base with 3.0 mm walls: every case on both meshes, plus a second-solver check |
| `as_printed_checks.json` | checks of the as-printed model code, stress near the corners, run times |
| `printed_petg_material.json` | printed-PETG material: bead stiffness, bond strengths, infill stiffness by density, with sources |
| `removal_sweep.json` | single-CPU removal sweep of the upright layout |
| `tip_over.json` | tip-over angles of the upright box with 3.0 mm walls (for the current box see `safety_factor_3_to_5_comparison.json`) |
| `gpu_perf_upright_base.json` | per-iteration solver speed of RTX 4090, RTX A3000 and Tesla T4 on the upright base |
| `fea_results_before_after.json` | solid-plastic results of the earlier layout, before and after reinforcement |
| `upright_lid_solid.json` | solid-plastic results of the current upright lid (100 N on top, upside down with 12 CPUs), before and after reinforcement |
| `lab_machine_memory_bandwidth_intel_pcm.csv` | Intel PCM memory-bandwidth recording during CPU assembly |
| `solver_benchmark.json` | solver benchmark: assembly time, peak GPU memory, peak system RAM and copy-back time per machine (the README table and chart) |
| `label_points_perf_graviton4.json` | CPU counters (IPC, stalls, cache and branch misses) of the G-code labelling step per phase, AWS Graviton4 |
| `label_points_benchmark.json` | 'Label points from the G-code' on one CPU core per machine: medians, ranges, rounds used |
| `faster_solver_experiment.json` | faster-solve experiment on one RTX 4090: every case per solver (Jacobi CG, float32, warm start, SA-AMG CPU/GPU, cuDSS), timings, memory, results |
| `step_timing_lc2_fine_rtx4090.json` | time of every step of one load case (LC2, fine mesh) on the RTX 4090 with conjugate gradients, with the GPU use trace |
| `step_timing_lc2_fine_rtx4090_cudss.json` | the same case with the default cuDSS solver (README chart), with the GPU use trace |
| `solver_logs/` | solver logs ([README](solver_logs/README.md)) |

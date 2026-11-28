# docs/data

Result data. Every number in the README and the documents traces to a file here.

| File | Content |
|---|---|
| `thinner_walls_comparison.json` | thinner-wall comparison and the final box: per design the filament, sizes, safety factors per case and mesh, levering limits, tip-over, run checks |
| `as_printed_results.json` | as-printed load test of the upright base with 3.0 mm walls: every case on both meshes, plus a second-solver check |
| `as_printed_checks.json` | checks of the as-printed model code, stress near the corners, run times |
| `printed_petg_material.json` | printed-PETG material: bead stiffness, bond strengths, infill stiffness by density, with sources |
| `removal_sweep.json` | single-CPU removal sweep of the upright layout |
| `tip_over.json` | tip-over angles of the upright box with 3.0 mm walls (for the current box see `thinner_walls_comparison.json`) |
| `gpu_perf_upright_base.json` | per-iteration solver speed of RTX 4090, RTX A3000 and Tesla T4 on the upright base |
| `fea_results_before_after.json` | solid-plastic results of the earlier layout, before and after reinforcement |
| `upright_lid_solid.json` | solid-plastic results of the current upright lid (100 N on top, upside down with 12 CPUs), before and after reinforcement |
| `lab_machine_memory_bandwidth_intel_pcm.csv` | Intel PCM memory-bandwidth recording during CPU assembly |
| `solver_benchmark.json` | solver benchmark: assembly time, peak GPU memory, peak system RAM, rental price ($/h) and copy-back time per machine (the README tables and charts) |
| `solver_logs/` | solver logs ([README](solver_logs/README.md)) |

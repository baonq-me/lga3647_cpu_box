# docs/data/solver_logs/faster_solver

Logs of the faster-solve experiment, 2026-11-29, one RTX 4090 ([report](../../../html/lga3647_cpu_box_faster_solver_experiment_report.html), [data](../../faster_solver_experiment.json)). Each job log holds the solver's timestamped lines and the `/usr/bin/time -v` summary; machine paths are replaced by `~/`.

| File | Content |
|---|---|
| `E0_jacobi_std.txt` | today's Jacobi CG, standard mesh, LC2 + LC4 (systems saved for E2) |
| `E0_jacobi_std_3cases.txt` | Jacobi CG, standard mesh, LC1 + LC7 + LC8 |
| `E0_jacobi_fine_3cases.txt` | Jacobi CG, fine mesh, LC1 + LC7 + LC8 |
| `E1_f32_std.txt` | Jacobi CG with a float32 matrix product, standard mesh, LC2 |
| `E1_warm_std_3cases.txt` | Jacobi CG warm-started from the last solution with the same supports, standard mesh, LC1 + LC7 + LC8 |
| `E2_e2_std_LC2_base_carried_by_ends.txt` | pyamg smoothed aggregation + CG on the CPU, standard mesh, LC2 |
| `E2_e2_std_LC4_base_on_end_cpus_on_rails.txt` | the same, LC4 |
| `E3_cudss_std.txt` | cuDSS direct solve, standard mesh, LC2 |
| `E3_cudss_std_3cases.txt` | cuDSS, standard mesh, LC1 + LC7 + LC8 from one factorization |
| `E3_cudss_fine.txt` | cuDSS, fine mesh, LC2, hybrid mode with an automatic GPU cap |
| `E3_cudss_fine_3cases.txt` | cuDSS, fine mesh, LC1 + LC7 + LC8, automatic cap |
| `E3t_cudss_fine.txt` | cuDSS, fine mesh, LC2, hybrid from the start, GPU cap 15 GiB |
| `E3t_cudss_fine_3cases.txt` | cuDSS, fine mesh, LC1 + LC7 + LC8, hybrid from the start, cap 15 GiB |
| `E4_amggpu_std.txt` | pyamg hierarchy with a V-cycle on the GPU as CG preconditioner, standard mesh, LC2 |

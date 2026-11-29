# docs/data/solver_logs/step_timing

Logs of one load case timed step by step on the RTX 4090: `STEP` lines are seconds from the start of the script, followed by the solver's own log and the `/usr/bin/time -v` summary.

| File | Content |
|---|---|
| `LC2_base_carried_by_ends_fine_rtx4090.txt` | LC2 (base bridged at both short ends), as printed, finer mesh, one RTX 4090, conjugate gradients, 2026-11-28 |
| `LC2_base_carried_by_ends_fine_rtx4090_cudss.txt` | the same case with the default cuDSS solver, 2026-11-30 |

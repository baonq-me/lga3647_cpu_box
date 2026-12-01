# docs/data/solver_logs

Solver logs of the solid-plastic runs of the earlier layout (timestamped lines only). `baseline_` = shape before reinforcement, `final_` = shape after reinforcement.

| File | Content |
|---|---|
| `baseline_LC1_base_on_table.txt` | before reinforcement: base on a table, 12 CPUs |
| `baseline_LC2_base_carried_by_ends.txt` | before reinforcement: base carried on 10 mm strips at both short ends |
| `baseline_LC3_base_held_one_end.txt` | before reinforcement: base held by one short end |
| `baseline_LC4_base_on_end_cpus_on_rails.txt` | before reinforcement: base standing on one short end, CPU weight on the rails |
| `baseline_LC5_lid_stack_100N.txt` | before reinforcement: lid with 100 N spread on top |
| `baseline_LC6_lid_inverted_cpus.txt` | before reinforcement: box upside-down, 12 CPUs resting on the lid |
| `final_LC1_base_on_table.txt` | after reinforcement: base on a table, 12 CPUs |
| `final_LC2_base_carried_by_ends.txt` | after reinforcement: base carried on 10 mm strips at both short ends |
| `final_LC3_base_held_one_end.txt` | after reinforcement: base held by one short end |
| `final_LC4_base_on_end_cpus_on_rails.txt` | after reinforcement: base standing on one short end, CPU weight on the rails |
| `final_LC5_lid_stack_100N.txt` | after reinforcement: lid with 100 N spread on top |
| `final_LC6_lid_inverted_cpus.txt` | after reinforcement: box upside-down, 12 CPUs resting on the lid |
| `faster_solver/` | logs of the faster-solve experiment, one per job ([README](faster_solver/README.md)) |
| `label_points/` | raw output of the G-code labelling benchmark, one file per machine ([README](label_points/README.md)) |
| `step_timing/` | log of the step-timed run of one load case on the RTX 4090 ([README](step_timing/README.md)) |
| `safety_factor_15/` | logs of the as-printed runs of the 2026-11-29 comparison ([README](safety_factor_15/README.md)) |
| `safety_factor_3_to_5/` | logs of the as-printed runs of the 2026-12-01 comparison ([README](safety_factor_3_to_5/README.md)) |
| `thinner_walls/` | logs of the as-printed runs of the thinner-wall comparison ([README](thinner_walls/README.md)) |
| `upright_lid/` | logs of the solid-plastic runs of the current upright lid ([README](upright_lid/README.md)) |

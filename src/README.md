# src

Scripts, flat; they import their siblings. Run them through the venv from the repository root (commands in [CLAUDE.md](../CLAUDE.md) and the docstring of each script).

| File | Content |
|---|---|
| `make_lga3647_box.py` | generator: all dimensions, the geometry (manifold3d), 15 checks, STLs in `models/` |
| `make_lga3647_cpu.py` | simplified CPU model, `models/lga3647_cpu_model.stl` |
| `fea_mesh.py` | gmsh meshes rebuilt from the generator's constants (solid-plastic study) |
| `fea_mesh_stl.py` | tetrahedral mesh of a part taken from its STL (as-printed study); rejects flat tetrahedra |
| `fea_solve.py` | load cases, supports, GPU solve: cuDSS direct by default (several cases per run share one factorization), `SOLVER=cg` for Jacobi conjugate gradients, stresses; `GCODE=` switches to the as-printed material |
| `gpu_assembly.py` | stiffness-matrix assembly on NVIDIA GPUs with CuPy, same numbering as scikit-fem |
| `mlx_assembly.py` | the same assembly on an Apple GPU with MLX (float32), benchmark only |
| `cpu_assembly.py` | multi-process scikit-fem assembly (timing comparison, CPU fallback) |
| `test_gpu_assembly.py` | GPU assembly against scikit-fem on a small mesh |
| `gcode_regions.py` | reads sliced G-code: solid (with bead direction), infill or gap at any point |
| `gcode_holes.py` | G-code against the STL, layer by layer: area the STL has but no line covers (holes), extrusion outside the STL; pictures of the worst layers |
| `printed_material.py` | stiffness of printed PETG at a point from what the G-code puts there |
| `voxel_fea.py` | line-resolved voxel simulations of printed plastic (infill unit cells, lid strip) |
| `slice_print_variants.py` | slices the parts for each print-setting variant with Bambu Studio's command line |
| `bambu_flatten_presets.py` | resolves Bambu Studio preset inheritance so the command line can load presets |
| `bambu_make_x2d_project.py` | builds the X2D project `models/lga3647_cpu_box.3mf` |
| `run_all_cases.sh` | meshes both solid-plastic shapes and runs the six load cases on one GPU |
| `run_printed_queue.sh` | resumable job queue for the as-printed runs, one worker per GPU |
| `collect_printed_results.py` | gathers as-printed run results into `docs/data/as_printed_results.json` |
| `compare_printed_variants.py` | safety factors of several shapes from their as-printed runs (at the peak and 1–2 mm from it) |
| `drop_transient.py` | drop impact in time (written, never run at full size) |
| `heat_creep_estimates.py` | heat, creep and thermal-fit estimates (written for the earlier layout's lid) |
| `removal_sweep.py` | single-CPU removal check: lift and tilt one CPU while the other 11 stay seated |
| `tip_over_angle.py` | tilt at which the box tips over, from footprint and centre of gravity |
| `stress_images.py` | stress pictures from the solver's field files |
| `reinforcement_sections_figure.py` | before/after cross-sections of the reinforced spots |
| `memory_bandwidth_plot.py` | plot of the memory-bandwidth recording during CPU assembly |
| `solver_benchmark_chart.py` | bar chart of the solver benchmark, `docs/images/solver_benchmark.png` |
| `build_faster_solver_report.py` | static HTML report of the faster-solve experiment from `docs/data/faster_solver_experiment.json` |
| `label_points_benchmark.py` | times the 'Label points from the G-code' step alone on one CPU core (rounds, split into drawing layers and looking up points) |
| `label_points_perf.py` | the labelling step in one of three modes (setup / draw layers / full) for `perf stat` |
| `label_points_perf.sh` | runs the three modes with six event pairs under `perf stat`, pinned to one core |
| `label_points_perf_chart.py` | CPU counters per phase from the raw perf output: `docs/data/label_points_perf_graviton4.json` and its figure |
| `label_points_chart.py` | bar chart of that benchmark per machine, `docs/images/label_points_benchmark.png` |
| `step_timing_chart.py` | timeline of one load case step by step on the RTX 4090, `docs/images/step_timing_rtx4090.png` |
| `load_tests_chart.py` | chart of the as-printed load tests of the current base and the designs of 2026-12-01, `docs/images/load_tests.png` |
| `as_printed_mesh_chart.py` | standard against finer mesh for the 3.0 mm as-printed base (safety factor per case, LC7/LC8 stress near the corner), `docs/images/as_printed_mesh_comparison.png`; run before `build_as_printed_doc.py` |
| `solid_before_after_chart.py` | solid-plastic safety factor before and after the reinforcement (earlier layout LC1–LC6, upright lid LC5/LC6), `docs/images/solid_safety_factor_before_after.png` |
| `copy_back_chart.py` | time to copy the assembled matrix back to host memory per GPU, `docs/images/copy_back_time.png` |
| `design_dimensions_figure.py` | labelled dimension drawing of a divider and one slot pitch from the generator's constants, `docs/images/design_dimensions.png` |
| `print_filament_chart.py` | filament per design, base and lid, `docs/images/print_filament.png` |
| `printed_study_figures.py` | figures of the as-printed print-settings study (earlier layout) |
| `render_box.py` | renders in `docs/images/renders/` and the GLB in `models/` |
| `build_as_printed_doc.py` | writes `docs/as-printed-simulation.md` from `docs/data` |
| `build_safety_factor_15_doc.py` | writes `docs/safety-factor-15.md` from `docs/data/safety_factor_15_comparison.json` |
| `build_safety_factor_3_to_5_doc.py` | writes `docs/safety-factor-3-to-5.md` from `docs/data/safety_factor_3_to_5_comparison.json` |
| `build_thinner_walls_report.py` | writes `docs/html/lga3647_cpu_box_thinner_walls_report.html` from `docs/data/thinner_walls_comparison.json` |
| `build_visual_report.py` | writes the static HTML report of the solid-plastic study, `docs/html/` |
| `build_interactive_3d.py` | writes the interactive 3D page `docs/html/lga3647_cpu_box_interactive_3d.html` |
| `test_interactive_3d.py` | mouse-interaction tests of the 3D page through a real browser |

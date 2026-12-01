# docs

Documents in markdown, each led by figures and tables; no walls of text (tables, short bullets, figures, mermaid diagrams; raw output folded in `<details>`). HTML reports, plans and the 3D page are in [`html/`](html/README.md).

| File | Content |
|---|---|
| `design.md` | versions, CPU dimensions, box geometry, how a CPU is held, generator checks, reinforcement |
| `printing.md` | filament chart, slicer settings and results, the X2D project |
| `load-testing-method.md` | how the load tests are done, written for reuse in other 3D-print projects: pipeline, material, load cases, safety factor on two meshes, pass rules, checks, commands, lessons |
| `safety-factor-3-to-5.md` | lighter again (2026-12-01): seven variants against carrying 3–5× and levering ≥ 3.2 N, four load-tested as printed, the G-code check, the current box case by case |
| `safety-factor-15.md` | thinner again (2026-11-29): four variants load-tested as printed against carrying ≥ 15× and levering ≥ 5 N, the box of that day case by case |
| `as-printed-simulation.md` | load test of the printed upright base with 3.0 mm walls: method, material, all cases, checks |
| `simulation.md` | solid-plastic simulation of the earlier layout and of the upright lid, before and after reinforcement |
| `label-points-perf-counters.md` | CPU counters (instructions per cycle, stalls, cache misses) of the G-code labelling step on one AWS Graviton4 core |
| `gpu-assembly.md` | GPU assembly method and the solver benchmark: every row, how it was measured, raw output |
| `memory-bandwidth.md` | memory bandwidth during multi-process CPU assembly |
| `skills/` | agent skills in `SKILL.md` format, e.g. the load-test procedure ([README](skills/README.md)) |
| `html/` | HTML reports, plans and the interactive 3D page ([README](html/README.md)) |
| `data/` | result data and solver logs ([README](data/README.md)) |
| `images/` | renders, stress pictures and figures ([README](images/README.md)) |

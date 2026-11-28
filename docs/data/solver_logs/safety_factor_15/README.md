# docs/data/solver_logs/safety_factor_15

Logs of the as-printed runs of the comparison of 2026-11-29 ([safety-factor-15.md](../../../safety-factor-15.md)), one folder per variant (all with a 2.0 mm floor). File names: `baseline_CASE.txt` = standard mesh (1.5 / 0.6 mm), `baseline_fine_CASE.txt` = finer mesh (1.2 / 0.45 mm). Machines: RTX 4090 and RTX PRO 6000.

| Folder | Content |
|---|---|
| `B1/` | side walls 1.2 mm, end walls 2.4 mm, dividers 1.6 mm, lid walls 1.8 mm (passes) ([README](B1/README.md)) |
| `B2/` | B1 with 1.2 mm dividers (fails rail levering, 4.8 N) ([README](B2/README.md)) |
| `B3/` | B2 with 1.2 mm lid walls (fails rail levering, 4.7 N) ([README](B3/README.md)) |
| `B3d14/` | B3 with 1.4 mm dividers and a 1.0 mm lid lead-in, all seven cases; tested afterwards, passes, not adopted ([README](B3d14/README.md)) |
| `B2d14/` | B2 with 1.4 mm dividers: the box in `models/`, all seven cases ([README](B2d14/README.md)) |

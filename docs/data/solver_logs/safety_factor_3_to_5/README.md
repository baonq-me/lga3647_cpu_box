# docs/data/solver_logs/safety_factor_3_to_5

Logs of the as-printed runs of the comparison of 2026-12-01 ([safety-factor-3-to-5.md](../../../safety-factor-3-to-5.md)), one folder per load-tested variant (floor 1.0 mm, side walls 1.2 mm in all). One RTX 4090, cuDSS direct solve; each job log holds the solver's timestamped lines for several load cases sharing one factorization and the `/usr/bin/time -v` summary; machine paths are replaced by `~/`.

| Folder | Content |
|---|---|
| `d10/` | dividers 1.0 mm, end walls 2.25 mm: the box in `models/`, all seven cases, both meshes for the five comparison cases ([README](d10/README.md)) |
| `d11/` | dividers 1.1 mm, end walls 2.25 mm (fails levering, 2.4 N) ([README](d11/README.md)) |
| `d12/` | dividers 1.2 mm, end walls 2.25 mm (closed pockets in the G-code) ([README](d12/README.md)) |
| `d13/` | dividers 1.3 mm, end walls 2.4 mm (closed pockets in the G-code) ([README](d13/README.md)) |

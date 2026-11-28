# docs/data/solver_logs/label_points

Raw output of `src/label_points_benchmark.py`, 2026-11-28 and 2026-11-29: one JSON line with the machine's CPU and package versions, then one line per round (seconds per part, label checksum, peak RAM).

| File | Content |
|---|---|
| `aws_graviton4.txt` | AWS Graviton4 (Neoverse-V2, 4 cores), 3 rounds, 2026-11-29 |
| `amd_epyc_9b45.txt` | AMD EPYC 9B45 (Zen 5), pinned to one CPU, 3 rounds, 2026-11-29 |
| `apple_m4_mac_mini.txt` | Apple M4 (Mac mini), 3 rounds |
| `gb10_cortex_x925.txt` | GB10 pinned to one Cortex-X925 core, 3 + 3 rounds (two runs) |
| `neoverse_v2.txt` | Google Axion (Neoverse-V2, 4 cores), 3 rounds, 2026-11-29 |
| `perf_graviton4.txt` | `perf stat` output of the step on one AWS Graviton4 core: 3 modes x 6 event pairs ([document](../../../label-points-perf-counters.md)) |
| `threadripper_pro_5965wx.txt` | Threadripper PRO 5965WX (the RTX 4090 machine), 3 rounds |

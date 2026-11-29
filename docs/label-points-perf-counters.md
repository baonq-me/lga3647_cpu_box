# CPU counters of the G-code labelling step

![G-code labelling on one AWS Graviton4 core: CPU counters per phase](images/label_points_perf_graviton4.png)

| Run | |
|---|---|
| Step | "Label points from the G-code" of the as-printed model |
| Input | 30.3 million sample points, 392 G-code layers, the base on the finer mesh |
| Machine | one core of an AWS Graviton4 (Neoverse-V2, 2.79 GHz) |
| Tool, date | `perf stat`, 2026-11-29 |
| Step time | 55.0 s ([labelling benchmark](gpu-assembly.md#labelling-points-from-the-g-code-one-cpu-core): 54.9 s) |
| Split | drawing the layers 44.1 s, looking the points up 10.9 s |

| | Setup | Draw layers | Look up points | Labelling step |
|---|---|---|---|---|
| Time | 5.7 s | 44.1 s | 10.9 s | 55.0 s |
| Instructions (billions) | 69.1 | 458.1 | 87.2 | 545.3 |
| Cycles (billions) | 15.8 | 122.8 | 30.6 | 153.4 |
| **Instructions per cycle** | **4.37** | **3.73** | **2.85** | **3.55** |
| Clock | 2.79 GHz | 2.79 GHz | 2.80 GHz | 2.79 GHz |
| Front-end stall, % of cycles | 4.6% | 1.5% | 1.7% | 1.5% |
| **Back-end stall, % of cycles** | **18.7%** | **38.0%** | **54.6%** | **41.3%** |
| Branch mispredictions, % of branches | 0.17% | 0.10% | 0.34% | 0.14% |
| Branch mispredictions per 1000 instructions | 0.31 | 0.18 | 0.55 | 0.24 |
| L1 data misses, % of accesses | 0.57% | 7.85% | 2.90% | 6.87% |
| L1 data misses per 1000 instructions | 1.9 | 21.6 | 10.3 | 19.8 |
| L2 misses, % of accesses | 3.79% | 1.96% | 11.16% | 2.87% |
| L2 misses per 1000 instructions | 0.51 | 1.43 | 4.73 | 1.96 |
| Data TLB walks per 1000 instructions | 0.065 | 0.184 | 0.115 | 0.173 |
| Page faults | 126,640 | 134,433 | 55,006 | 195,666 |

## What the counters show

| Phase | Instructions per cycle | Limited by |
|---|---|---|
| Draw layers | 3.73 | amount of work: 458 billion instructions |
| Look up points | 2.85 | memory: back end stalled 55% of cycles |
| Setup (not part of the step) | 4.37 | – |

**Drawing the layers**

- 1.5% front-end stalls; 0.10% of branches mispredicted.
- L1 data misses are frequent (21.6 per 1000 instructions), but nearly all are served by L2 (2.0% L2 miss rate).
- The time comes from the amount of work, 458 billion instructions, not from waiting.
- A faster core shortens it in proportion.
- Fewer instructions (a cheaper way to draw the layers) or several cores in parallel would shorten it further.

**Looking the points up**

- Back end stalled 55% of the cycles.
- 11% of the L2 accesses miss: 4.7 per 1000 instructions, 3.3 times the drawing's rate.
- It gathers values from the layer pictures for points sorted by layer but scattered within it, so it waits on memory.
- This is the part where the Apple M4 is fastest in the labelling benchmark.

**Both phases**

- Branch prediction and the front end are not a limit: under 0.4% mispredicted branches, under 2% front-end stalls.
- Data TLB walks are rare: under 0.2 per 1000 instructions.
- Setup (loading the mesh, placing the points, reading the G-code) runs at 4.37 instructions per cycle and is not part of the labelling step.

## Method

```mermaid
flowchart LR
    S["setup<br/>load mesh, place points, read G-code"]
    D["draw<br/>setup + draw all 392 layers"]
    F["full<br/>setup + whole labelling step"]
    S --> DL["Draw layers<br/>= draw minus setup"]
    D --> DL
    D --> LU["Look up points<br/>= full minus draw"]
    F --> LU
```

| Item | Detail |
|---|---|
| Script | [`src/label_points_perf.py`](../src/label_points_perf.py): one round in one of three modes, `setup`, `draw` or `full` (above) |
| Runner | [`src/label_points_perf.sh`](../src/label_points_perf.sh): each mode six times under `perf stat`, pinned to one core (`taskset -c 1`), a different pair of events each time |
| Counters per run | the core has two general counters besides the cycle counter: cycles plus two events |
| Multiplexing | none: every event counted 100% of the time, no scaling |
| Ratios | use the cycles of the run that counted the event |
| Spread over six runs | drawing 44.07–44.11 s, full step 54.97–55.10 s |

- The two parts alternate layer by layer, so they cannot be told apart in time; their counters come from the differences above.
- Last-level cache, L3 and bus events read 0 on this instance, also under a deliberately cache-missing test, so they are not counted.
- L2 is the deepest level measured.
- The counters include the Python interpreter running the step; the step is single-threaded.

| Output | File |
|---|---|
| Data | [`data/label_points_perf_graviton4.json`](data/label_points_perf_graviton4.json) |
| Raw perf output | [`data/solver_logs/label_points/perf_graviton4.txt`](data/solver_logs/label_points/perf_graviton4.txt) |
| Figure | `src/label_points_perf_chart.py` |

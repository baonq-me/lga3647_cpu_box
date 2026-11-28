# CPU counters of the G-code labelling step

![G-code labelling on one AWS Graviton4 core: CPU counters per phase](images/label_points_perf_graviton4.png)

The step "Label points from the G-code" of the as-printed model (30.3 million sample points, 392 G-code layers, the base on the finer mesh), run on one core of an AWS Graviton4 (Neoverse-V2, 2.79 GHz) under `perf stat`, 2026-11-29. It takes 55.0 s there ([labelling benchmark](gpu-assembly.md#labelling-points-from-the-g-code-one-cpu-core): 54.9 s); drawing the layers is 44.1 s of it, looking the points up 10.9 s.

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

- **Drawing the layers runs at 3.73 instructions per cycle**, with 1.5% front-end stalls and 0.10% of branches mispredicted. L1 data misses are frequent (21.6 per 1000 instructions) but nearly all are served by L2 (2.0% L2 miss rate). The time comes from the amount of work, 458 billion instructions, not from waiting: a faster core shortens it in proportion, and fewer instructions (a cheaper way to draw the layers) or several cores in parallel would shorten it further.
- **Looking the points up runs at 2.85 instructions per cycle**, with the back end stalled 55% of the cycles and 11% of the L2 accesses missing (4.7 per 1000 instructions, 3.3 times the drawing's rate). It gathers values from the layer pictures for points that are sorted by layer but scattered within it, so it waits on memory. This is the part where the Apple M4 is fastest in the labelling benchmark.
- **Branch prediction and the front end are not a limit** in either phase (under 0.4% mispredicted branches, under 2% front-end stalls); data TLB walks are rare (under 0.2 per 1000 instructions).
- Setup (loading the mesh, placing the points, reading the G-code) runs at 4.37 instructions per cycle and is not part of the labelling step.

## Method

- Script: [`src/label_points_perf.py`](../src/label_points_perf.py) runs one round in one of three modes: `setup` (load the mesh, place the points, read the G-code), `draw` (setup + draw all 392 layers) and `full` (setup + the whole labelling step). [`src/label_points_perf.sh`](../src/label_points_perf.sh) runs each mode six times under `perf stat`, pinned to one core (`taskset -c 1`), with a different pair of events each time.
- The core has two general counters besides the cycle counter, so each run counts cycles and two events. Every event was counted 100% of the time (no multiplexing, no scaling).
- The two parts of the step alternate layer by layer, so they cannot be told apart in time; their counters come from differences: draw layers = draw − setup, look up points = full − draw. Ratios use the cycles of the run that counted the event. Over the six runs per mode, drawing took 44.07–44.11 s and the full step 54.97–55.10 s.
- Last-level cache, L3 and bus events read 0 on this instance, also under a deliberately cache-missing test, so they are not counted; L2 is the deepest level measured.
- The counters include the Python interpreter running the step; the step is single-threaded.
- Data: [`data/label_points_perf_graviton4.json`](data/label_points_perf_graviton4.json), raw perf output: [`data/solver_logs/label_points/perf_graviton4.txt`](data/solver_logs/label_points/perf_graviton4.txt), figure: `src/label_points_perf_chart.py`.

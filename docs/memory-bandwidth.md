# Memory bandwidth during CPU assembly

Before assembly moved to the GPU ([gpu-assembly.md](gpu-assembly.md)), the stiffness matrices were assembled with scikit-fem in parallel processes ([`src/cpu_assembly.py`](../src/cpu_assembly.py)) on a CPU-only machine. Memory traffic was recorded once a second with Intel PCM (`pcm-memory`) during those runs.

Machine: 2 × Intel Xeon Gold 6230 (40 cores), 4 × 32 GB DDR4-2666, two modules per socket, so 2 of 6 memory channels per socket are populated.

![Memory bandwidth over time](images/lab_machine_memory_bandwidth_intel_pcm.png)

## Findings

| Processes | System memory traffic | Instructions per cycle |
|---|---|---|
| 4 | 37 GB/s | 0.43 |
| 20 | 68.5 GB/s | 0.16 |
| 40 | 69.4 GB/s | 0.11 |

- Traffic levels off at about 69 GB/s (34.5 GB/s per socket) from 20 processes on. The theoretical ceiling for 4 DDR4-2666 modules is 85 GB/s.
- Instructions per cycle fall as processes are added, which is the signature of cores waiting on memory.
- In the full-length assembly runs, socket 0 stayed at about 34 GB/s while socket 1 was mostly idle.
- The three short windows (4, 20, 40 processes) each include about 30 s of single-threaded mesh loading, so their averages are indicative.

Assembly time on this machine was 351 s for the lid matrix and 324 s for the base matrix with 40 processes.

## Data

- Raw recording: [`data/lab_machine_memory_bandwidth_intel_pcm.csv`](data/lab_machine_memory_bandwidth_intel_pcm.csv) (pcm-memory CSV, 1 s samples).
- Plot script: [`src/memory_bandwidth_plot.py`](../src/memory_bandwidth_plot.py).

Memory bandwidth was not recorded on the GPU machine: its CPU is an AMD Threadripper PRO 5965WX, which Intel PCM does not support, and the kernel's memory-bandwidth counters need root access.

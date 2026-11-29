# Memory bandwidth during CPU assembly

![Memory bandwidth over time](images/lab_machine_memory_bandwidth_intel_pcm.png)

| | |
|---|---|
| When | before assembly moved to the GPU ([gpu-assembly.md](gpu-assembly.md)) |
| What ran | scikit-fem assembly of the stiffness matrices in parallel processes ([`src/cpu_assembly.py`](../src/cpu_assembly.py)) |
| Machine | CPU-only: 2 × Intel Xeon Gold 6230 (40 cores) |
| Memory | 4 × 32 GB DDR4-2666, two modules per socket: 2 of 6 memory channels per socket populated |
| Recorder | Intel PCM (`pcm-memory`), once a second |

```mermaid
flowchart LR
    A["cpu_assembly.py<br/>4, 20 or 40 processes"] --> B["memory traffic"]
    B --> C["pcm-memory<br/>1 s samples"]
    C --> D["CSV in docs/data"]
    D --> E["memory_bandwidth_plot.py"]
    E --> F["figure above"]
```

## Findings

| Processes | System memory traffic | Instructions per cycle |
|---|---|---|
| 4 | 37 GB/s | 0.43 |
| 20 | 68.5 GB/s | 0.16 |
| 40 | 69.4 GB/s | 0.11 |

- Traffic levels off at about 69 GB/s (34.5 GB/s per socket) from 20 processes on.
- The theoretical ceiling for 4 DDR4-2666 modules is 85 GB/s.
- Instructions per cycle fall as processes are added, which is the signature of cores waiting on memory.
- In the full-length assembly runs, socket 0 stayed at about 34 GB/s while socket 1 was mostly idle.
- Caveat: the three short windows (4, 20, 40 processes) each include about 30 s of single-threaded mesh loading, so their averages are indicative.

| Assembly time, 40 processes | |
|---|---|
| Lid matrix | 351 s |
| Base matrix | 324 s |

## Data

| Item | File |
|---|---|
| Raw recording (pcm-memory CSV, 1 s samples) | [`data/lab_machine_memory_bandwidth_intel_pcm.csv`](data/lab_machine_memory_bandwidth_intel_pcm.csv) |
| Plot script | [`src/memory_bandwidth_plot.py`](../src/memory_bandwidth_plot.py) |

Not recorded on the GPU machine:

- Its CPU is an AMD Threadripper PRO 5965WX, which Intel PCM does not support.
- The kernel's memory-bandwidth counters need root access.

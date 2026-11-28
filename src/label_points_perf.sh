#!/bin/bash
# label_points_perf.sh : 3 modes x 6 event pairs under perf stat, pinned to CPU 1; CSV per run in perf/
cd "$(dirname "$0")/.." && mkdir -p perf   # run from a copy of the repository with venv/, base.msh, base.gcode and the STL beside src/
PAIRS=("inst_retired,br_mis_pred_retired" "stall_frontend,stall_backend" "l1d_cache,l1d_cache_refill" "l2d_cache,l2d_cache_refill" "ll_cache_rd,ll_cache_miss_rd" "br_retired,dtlb_walk")
for mode in setup draw full; do
  for i in "${!PAIRS[@]}"; do
    perf stat -x, -o perf/${mode}_$i.csv -e cpu-cycles,${PAIRS[$i]},task-clock,page-faults,context-switches,cpu-migrations -- \
      taskset -c 1 venv/bin/python -u src/label_points_perf.py $mode src base.msh base.gcode lga3647_cpu_box_base.stl > perf/${mode}_$i.out 2>&1
    echo "$mode pair $i: $(cat perf/${mode}_$i.out)"
  done
done
echo PERF_DONE

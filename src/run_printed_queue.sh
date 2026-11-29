#!/bin/bash
# Job queue for the as-printed simulations.  One worker per GPU; a job that has finished is never run again, so the
# queue can be stopped and restarted (run it under pm2 or nohup so that it survives a dropped connection).
# usage: PY=venv/bin/python GPUS="1 2" [GPU_WHEN_FREE=0] src/run_printed_queue.sh WORKDIR JOBS.txt
# WORKDIR holds stl/{base,lid}.msh (fea_mesh_stl.py) and gcode/VARIANT/{base,lid}.gcode (slice_print_variants.py).
# Give each GPU its own job list (GPUS="0" ... jobs_4090.txt, GPUS="1" ... jobs_a3000.txt) to allocate cases by card speed.
# JOBS.txt lines:  LABEL VARIANT CASE [NAME=value ...] [MESH=folder]     VARIANT "-" = solid material; "strip" as CASE runs the lid-strip check.
# CASE may list several cases of one part (LC1_base_on_table,LC7_base_divider_lever_10N); the default cuDSS solver factorizes once for cases with the same supports (SOLVER=cg on a job line: CG).
SRC=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}; GPUS=${GPUS:-0}
case "$PY" in */*) PY="$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY")";; esac
JOBS=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); cd "$1" || exit 1
ST=state/$(basename "$JOBS" .txt)        # one state folder per job list, so that several lists (one per GPU) can share a work folder
mkdir -p runs logs $ST/lock $ST/done $ST/failed
for l in $ST/lock/*; do [ -e "$l" ] && [ ! -e "$ST/done/$(basename "$l")" ] && rm -rf "$l"; done     # locks left by an interrupted run (files; directories in older work folders)
# A job is claimed by creating its lock file with bash's noclobber (O_EXCL: only one process can create it).  Not with mkdir: the uutils
# mkdir of Ubuntu 26.04 (0.10.0) can report success to two processes creating the same directory at once, which ran a job twice.
run_job() {   # gpu, job number, line
  set -- $1 $2 $3; local gpu=$1 n=$2; shift 2; local label=$1 variant=$2 case=$3; shift 3
  local part=lid; [[ $case == *base* ]] && part=base
  local mesh=stl kv; for kv in "$@"; do [[ $kv == MESH=* ]] && mesh=${kv#MESH=}; done      # MESH=dir on a job line picks another mesh folder
  local log=logs/${n}_${label}_${case}.txt
  if [ "$case" = strip ]; then
    env CUDA_VISIBLE_DEVICES=$gpu OMP_NUM_THREADS=6 "$@" $PY -u $SRC/voxel_fea.py strip gcode/$variant/lid.gcode $SRC/../models/lga3647_cpu_box_lid.stl runs/$label > $log 2>&1
  elif [ "$variant" = - ]; then
    env CUDA_VISIBLE_DEVICES=$gpu OMP_NUM_THREADS=6 ASM=gpu OUT=runs/$label "$@" $PY -u $SRC/fea_solve.py $case $mesh > $log 2>&1
  else
    env CUDA_VISIBLE_DEVICES=$gpu OMP_NUM_THREADS=6 ASM=gpu OUT=runs/$label GCODE=gcode/$variant/$part.gcode "$@" $PY -u $SRC/fea_solve.py $case $mesh > $log 2>&1
  fi
}
worker() {    # gpu, "wait" = only take a job while that GPU has 14 GB free
  local gpu=$1 n=0 line
  while IFS= read -r line; do
    n=$((n + 1)); [ -z "$line" ] && continue; [[ $line == \#* ]] && continue
    [ -e $ST/done/$n ] && continue
    if [ "$2" = wait ]; then
      free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i $gpu 2>/dev/null); [ "${free:-0}" -lt 14000 ] && { sleep 20; continue; }
    fi
    ( set -C; : > $ST/lock/$n ) 2>/dev/null || continue
    if run_job $gpu $n "$line"; then touch $ST/done/$n; else touch $ST/failed/$n; fi
    echo "$(date +%H:%M:%S) gpu $gpu job $n ($line): $([ -e $ST/done/$n ] && echo done || echo FAILED)" >> logs/queue.txt
  done < "$JOBS"
}
for g in $GPUS; do worker $g & done
[ -n "$GPU_WHEN_FREE" ] && for pass in 1 2 3 4 5 6 7 8; do worker $GPU_WHEN_FREE wait; done &
wait
echo "queue finished $(date)" >> logs/queue.txt

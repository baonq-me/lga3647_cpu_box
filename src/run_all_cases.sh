#!/bin/bash
# Mesh both shapes and run the six load cases on each, on one GPU.
# ASM=gpu makes the solver abort instead of falling back to CPU assembly.
# usage: GPU=0 PY=venv/bin/python src/run_all_cases.sh WORKDIR
set -e
SRC=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}; GPU=${GPU:-0}
case "$PY" in */*) PY="$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY")";; esac   # keep a relative interpreter path valid after cd
mkdir -p "$1" && cd "$1"
$PY $SRC/fea_mesh.py base final 1.5 0.6;      $PY $SRC/fea_mesh.py lid final 1.2 0.5
$PY $SRC/fea_mesh.py base baseline 1.5 0.6;   $PY $SRC/fea_mesh.py lid baseline 1.2 0.5 3.0
CASES="LC5_lid_stack_100N LC6_lid_inverted_cpus LC1_base_on_table LC2_base_carried_by_ends LC3_base_held_one_end LC4_base_on_end_cpus_on_rails"
q() { for c in $CASES; do CUDA_VISIBLE_DEVICES=$GPU ASM=gpu OMP_NUM_THREADS=4 $PY -u $SRC/fea_solve.py $c $1 > $1/log_$c.txt 2>&1; done; }
T0=$(date +%s)
q final & q baseline & wait
echo "ALL DONE in $(( $(date +%s) - T0 )) s" | tee done.txt

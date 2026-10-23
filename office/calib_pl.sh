#!/bin/bash
# prompt-limits arm (2026-10-22). FREE model only; own lane script so background calib_easy.sh W-count is untouched.
# usage: calib_pl.sh <free-model-short> <W> <N> tasks...
M=$1; W=${2:-6}; N=${3:-5}; shift 3
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
mkdir -p ../logs
for r in $(seq 1 $N); do for t in "$@"; do
  [ -d runs_x/$M/$t/$r ] && continue
  while [ $(pgrep -fc "^python3 run_office_pl_lane.py") -ge $W ]; do sleep 5; done
  echo "$(TZ=Asia/Shanghai date +%H:%M:%S) start $t $r" >> ../logs/pl_$M.log
  (OFFICE_LANE=pl_${M}_${t}_${r} timeout 900 python3 run_office_pl_lane.py $t --model opencode-go/$M --run $r >> ../logs/pl_$M.out 2>&1 &)
  sleep 15
done; done
while [ $(pgrep -fc "^python3 run_office_pl_lane.py") -gt 0 ]; do sleep 10; done
echo "$(TZ=Asia/Shanghai date +%H:%M:%S) DONE" >> ../logs/pl_$M.log

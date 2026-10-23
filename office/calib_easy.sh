#!/bin/bash
# EASY-tier calibration (2026-10-22). FREE models only, max W concurrent, N runs per task (run numbers 1..N).
# usage: calib_easy.sh <free-model-short> <W> <N> [tasks...]
M=$1; W=${2:-3}; N=${3:-4}; shift 3
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
T="$*"; [ -z "$T" ] && T="t027e_attendance_silent_easy t028e_attendance_notified_easy t029e_contract_silent_easy t030e_contract_notified_easy t019e_asset_silent_easy t024e_asset_notified_easy t021e_procurement_silent_easy t022e_procurement_notified_easy t014e_supplier_silent_easy t023e_supplier_notified_easy t025e_leave_silent_easy t018e_leave_notified_easy"
mkdir -p ../logs
for r in $(seq 1 $N); do for t in $T; do
  [ -d runs_x/$M/$t/$r ] && continue   # started before (finished or in flight)
  while [ $(pgrep -fc "^python3 run_office_easy_lane.py") -ge $W ]; do sleep 5; done
  echo "$(TZ=Asia/Shanghai date +%H:%M:%S) start $t $r" >> ../logs/easy_$M.log
  (OFFICE_LANE=easy_${M}_${t}_${r} timeout 900 python3 run_office_easy_lane.py $t --model opencode-go/$M --run $r >> ../logs/easy_$M.out 2>&1 &)
  sleep 15
done; done
while [ $(pgrep -fc "^python3 run_office_easy_lane.py") -gt 0 ]; do sleep 10; done
echo "$(TZ=Asia/Shanghai date +%H:%M:%S) DONE" >> ../logs/easy_$M.log

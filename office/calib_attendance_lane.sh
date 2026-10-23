#!/bin/bash
# usage: calib_attendance.sh <task> <first_run_no> <target_ok>
# One lane; keeps running until <task> has <target_ok> audit=ok rows in results/office_summary.csv (max 40 attempts per lane).
cd "$(dirname "$0")" && { [ -f ../env.sh ] && source ../env.sh || true; }
i=$2
while true; do
  n=$(awk -F, -v t=$1 '$1==t && $4=="ok"' results/office_summary.csv | wc -l)
  [ "$n" -ge "$3" ] && break
  [ "$i" -ge $(( $2 + 40 )) ] && break
  OFFICE_LANE=att_$1_$2 python3 run_office_lane.py $1 --run $i > /dev/null 2>&1
  grep -q INFRA_ERROR runs/$1/$i/result.json 2>/dev/null && sleep 90
  i=$((i+1))
done

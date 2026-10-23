#!/bin/bash
# usage: calib_queue.sh TASK... — launches calib_extra.sh TASK 1 for each, keeping my own concurrent runs (t018_v3/t023/t024/t025) <= 3.
cd "$(dirname "$0")"; i=10
for T in "$@"; do
  while [ $(ps -eo args | grep -c "[r]un_office_lane.py t0\(18_leave_delegation_sheet_v3\|23_\|24_\|25_\)") -ge 3 ]; do sleep 20; done
  i=$((i+1)); setsid nohup bash calib_extra.sh $T 1 $i > /dev/null 2>&1 < /dev/null & sleep 15
done

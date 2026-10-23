#!/bin/bash
# usage: calib_extra.sh TASK N LANE — N sequential runs of TASK on private opencode lane, reserving run numbers via mkdir under flock.
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
T=$1; N=$2; L=$3
for i in $(seq $N); do
  R=$(flock /tmp/calib_controls.lock python3 -c "
import glob,os;t='$T'
mx=max([int(os.path.basename(d)) for d in glob.glob(f'runs/{t}/*') if os.path.basename(d).isdigit()]+[0]);os.makedirs(f'runs/{t}/{mx+1}');print(mx+1)")
  echo "$(date +%T) extra$L start $T $R" >> logs_calib_controls.txt
  OFFICE_LANE=ctl$L python3 run_office_lane.py $T --run $R > runs/$T/$R.calib.log 2>&1
  echo "$(date +%T) extra$L done $T $R" >> logs_calib_controls.txt
done

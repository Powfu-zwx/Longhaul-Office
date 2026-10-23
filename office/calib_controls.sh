#!/bin/bash
# 3-lane calibration driver for control twins (2026-10-20). Each lane picks the not-busy task with fewest valid (audit=ok)
# runs until all have >=TARGET. Regenerates twins via gen_controls.py if their files vanish; a lane stops after 3 consecutive instant failures.
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
TASKS="t023_supplier_review_notified t024_asset_onboarding_notified t025_leave_delegation_v3_silent t018_leave_delegation_sheet_v3"
TARGET=${TARGET:-12}
lane() { L=$1; quick=0; while true; do
  for t in $TASKS; do [ -f tasks/$t.py ] || flock /tmp/calib_controls.gen python3 gen_controls.py >> logs_calib_controls.txt 2>&1; done
  pick=$(flock /tmp/calib_controls.lock python3 - "$TARGET" $TASKS <<'Q'
import csv,sys,glob,os,subprocess,collections
tgt=int(sys.argv[1]); tasks=sys.argv[2:]
v=collections.Counter()
for x in csv.DictReader(open('results/office_summary.csv')):
    if x['audit']=='ok': v[x['task']]+=1
import re; busy=set(m.group(1) for a in subprocess.run(['pgrep','-af','run_office_'],capture_output=True,text=True).stdout.splitlines() for m in [re.search(r'run_office_(?:task|lane)\.py (\S+)',a)] if m)
c=[(v[t],t) for t in tasks if v[t]<tgt and t not in busy]
if not c: print(""); sys.exit()
n,t=min(c)
mx=max([int(os.path.basename(d)) for d in glob.glob(f'runs/{t}/*') if os.path.basename(d).isdigit()]+[0])
os.makedirs(f'runs/{t}/{mx+1}',exist_ok=True)
print(t,mx+1)
Q
)
  if [ -z "$pick" ]; then
    python3 -c "
import csv,collections,sys
v=collections.Counter(x['task'] for x in csv.DictReader(open('results/office_summary.csv')) if x['audit']=='ok')
sys.exit(0 if all(v[t]>=$TARGET for t in '$TASKS'.split()) else 1)" && break
    sleep 60; continue
  fi
  set -- $pick; T0=$(date +%s); echo "$(date +%T) lane$L start $pick" >> logs_calib_controls.txt
  OFFICE_LANE=ctl$L python3 run_office_lane.py $1 --run $2 > runs/$1/$2.calib.log 2>&1
  DT=$(( $(date +%s) - T0 )); echo "$(date +%T) lane$L done $pick (${DT}s)" >> logs_calib_controls.txt
  if [ $DT -lt 30 ]; then quick=$((quick+1)); [ $quick -ge 3 ] && { echo "lane$L: 3 instant failures, stopping" >> logs_calib_controls.txt; break; }; sleep 20; else quick=0; fi
done; }
for i in 1 2 3; do lane $i & sleep 10; done; wait
echo "$(date +%T) calib_controls finished" >> logs_calib_controls.txt

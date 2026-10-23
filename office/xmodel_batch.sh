#!/bin/bash
# usage: [TASKS="t1 t2"] xmodel_batch.sh <model> <workers> <valid_runs_per_task>
# 14:15 改：(1) 用 run_office_lane.py（每个会话独立 opencode 库，避免共享库 "Failed to execute statement" 造成的 INFRA_ERROR）
#           (2) 目标是 audit=ok 的有效条数 >= N（INFRA 行不算完成），新 run 号 = 已有最大号+1
M=$1; W=${2:-3}; N=${3:-8}
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
T="t021_procurement_silent t022_procurement_notified t031_procurement_silent_harness t027_attendance_silent_v2 t028_attendance_notified_v2 t035_harness_t027_attendance_v2 t029_contract_silent_v9 t030_contract_notified_v9 t036_harness_t029_contract_v9 t025_leave_delegation_v3_silent t018_leave_delegation_sheet_v3 t034_harness_t025_leave_v3 t014_supplier_review_silent t023_supplier_review_notified t020_supplier_review_silent_harness"
[ -n "$TASKS" ] && T="$TASKS"
cat > /tmp/xm_next_$$.py <<'P'
import csv,glob,os,sys,subprocess
m,n,tasks=sys.argv[1],int(sys.argv[2]),sys.argv[3:]
ok={}
for x in csv.DictReader(open('results/office_summary_xmodel.csv')):
    if x['model'].strip()!='opencode-go/'+m: continue
    if x['audit']=='ok': ok[x['task']]=ok.get(x['task'],0)+1
live=subprocess.run(['pgrep','-af','run_office_(task|lane).py'],capture_output=True,text=True).stdout.splitlines()
best=None
for t in tasks:
    runs=[int(os.path.basename(d)) for d in glob.glob(f'runs_x/{m}/{t}/*') if os.path.basename(d).isdigit()]
    inflight=sum(1 for l in live if (' '+t+' ') in l+' ' and ('--model '+m) in l and 'timeout' not in l)
    if n-ok.get(t,0)-inflight<=0: continue
    k=(ok.get(t,0)+inflight,t)
    if best is None or k<best[0]: best=(k,t,(max(runs) if runs else 0)+1)
print(f"{best[1]} {best[2]}" if best else "")
P
while true; do
  while [ $(pgrep -fc "run_office_lane.py .* --model $M") -ge $((W*2)) ]; do sleep 5; done
  read t r <<< "$(python3 /tmp/xm_next_$$.py $M $N $T)"
  [ -z "$t" ] && break
  (OFFICE_LANE=xm_${M}_${t}_${r} timeout 900 python3 run_office_lane.py $t --model $M --run $r >> ../logs/xm_$M.log 2>&1 &)
  sleep 4
done

#!/bin/bash
# Keep LANES (default 8, was 4 until 14:08) opencode sessions busy for ~DUR seconds (default 1020). Picks tasks by priority from results/office_summary.csv.
# usage: bash fill.sh [DUR]
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
DUR=${1:-1020}; END=$(( $(date +%s) + DUR ))
pick() { python3 - <<'P'
import csv,collections,os,glob
runs=collections.defaultdict(list)
if os.path.exists('results/office_summary.csv'):
  for x in csv.DictReader(open('results/office_summary.csv')):
    if x.get('audit','ok')=='ok': runs[x['task']].append(str(x['resolved']).lower() in('1','true'))
mx=collections.defaultdict(int)
for x in csv.DictReader(open('results/office_summary.csv')): mx[x['task']]=max(mx[x['task']],int(x['run']))
for d in glob.glob('runs/t*/*'):
  t0,r0=d.split('/')[1:3]
  if r0.isdigit(): mx[t0]=max(mx[t0],int(r0))
import subprocess
busy=set(a.split('run_office_lane.py ')[1].split()[0] for a in subprocess.run(['pgrep','-af','run_office_lane.py'],capture_output=True,text=True).stdout.splitlines() if 'run_office_lane.py ' in a)  # live processes only; .fill_busy went stale when turns killed children
frozen=set()
best=None
for f in sorted(glob.glob('tasks/t*.py')):
  t=os.path.basename(f)[:-3]
  if t in frozen or t in busy: continue
  r=runs[t]; n=len(r); p=sum(r)/n if n else 0
  if 'harness' in t and n<16: pr=-1   # harness experiments jump the queue until 16 runs
  elif t.startswith('t019p_') and n>=4:   # 300+ seed runs already; seeds only fill idle lanes, cap 8
    if n<8: pr=6
    else: continue
  elif n<4: pr=0
  elif 0.03<=p<=0.70 and n<16: pr=1
  elif n<8: pr=2
  elif 0.03<=p<=0.70 and n<32: pr=3
  elif p<0.03 and n<16: pr=2   # zero-pass: get to 16 runs to confirm, then stop
  elif p>0.70 and n<16: pr=4   # easy: positives/efficiency ranking, capped at 16 (09:50 decision)
  elif 0.03<=p<=0.70 and n<64: pr=5   # fallback so lanes never idle: more calibration on qualified tasks
  else: continue
  k=(pr,n)
  if best is None or k<best[0]: best=(k,t,mx[t]+1)
print(f"{best[1]} {best[2]}" if best else "")
P
}
while [ $(date +%s) -lt $END ]; do
  n=$(pgrep -f "^opencode run" | wc -l)
  if [ "$n" -lt ${LANES:-8} ]; then
    read t r <<< "$(pick)"
    if [ -n "$t" ]; then
      echo "$t" >> "$PWD/.fill_busy"
      ( OFFICE_LANE=fl_${t}_$r timeout 600 python3 run_office_lane.py $t --run $r >> ../logs/office_$t.log 2>&1; sed -i "0,/^$t\$/{//d}" "$PWD/.fill_busy" ) &
      echo "$(date +%H:%M:%S) start $t run$r"; sleep 12; continue
    fi
  fi
  sleep 10
done
wait; echo done

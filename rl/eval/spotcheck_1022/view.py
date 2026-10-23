import json,os,sys
R=[json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshot_recovery.jsonl'))]
A=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'auto.json')))
W=int(sys.argv[2]) if len(sys.argv)>2 else 260
for i in map(int,sys.argv[1].split(',')):
    r=R[i];a=A[i];S=r['trajectory'];m=r['recovery_marks']
    lo=min(m['commit'],a['arm'] or 999)-1; hi=m['fix']+2
    print(f"\n#### [{i}] {r['task_id']} {r['model']} run{r['run']} marks={m} arm={a['arm']} seen={a['seen']} n={len(S)}")
    print("INSTR tail:",r['instruction'][-120:].replace('\n',' '))
    for j in range(max(0,lo),min(len(S),hi+1)):
        s=S[j]
        if s['type']=='tool': print(f" {j} T[{s['status']}] {(s['command'] or '<NOCMD>')[:W]!r} => {(s['output'] or '')[:W]!r}")
        else: print(f" {j} A: {(s['text'] or '')[:W]!r}")
    print(" LAST:", (S[-1].get('text') or S[-1].get('command') or '')[:150].replace('\n',' '))

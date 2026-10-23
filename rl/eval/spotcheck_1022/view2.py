import json,os,sys,re
R=[json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshot_recovery.jsonl'))]
A=json.load(open('auto.json'))
W=int(sys.argv[2]) if len(sys.argv)>2 else 200
WR=re.compile(r"office (appr_submit|appr_act|appr_withdraw|im_send|mail_send|cal_create|cal_update|cal_delete|sheet_write|sheet_update|finish)")
for i in map(int,sys.argv[1].split(',')):
    r=R[i];a=A[i];S=r['trajectory'];m=r['recovery_marks']
    lo=min(m['commit'],a['arm'] if a['arm'] is not None else 999); hi=m['fix']+1
    print(f"\n#### [{i}] {r['task_id']} {r['model'].split('/')[-1]} run{r['run']} marks={m} arm={a['arm']} seen={a['seen']} n={len(S)} nocmd={a['nocmd']} err={a['err']}")
    for j in range(max(0,lo),min(len(S),hi+1)):
        s=S[j]; c=s.get('command') or ''
        if s['type']=='assistant_text': print(f" {j} A: {(s['text'] or '')[:W]!r}")
        elif WR.search(c) or j in (a['seen'],m['reread']) or s['status']!='completed' or not c:
            tag='*SEEN*' if j==a['seen'] else ('*RR*' if j==m['reread'] else '')
            o=s.get('output') or ''
            if j==a['seen']:
                # show around key
                o=o[:60]+' ... '+o[-W:]
            print(f" {j}{tag} T[{s['status']}] {(c or '<NOCMD>')[:W]!r} => {o[:W+80]!r}")
    print(" LAST:", (S[-1].get('text') or S[-1].get('command') or '')[:120].replace('\n',' '))

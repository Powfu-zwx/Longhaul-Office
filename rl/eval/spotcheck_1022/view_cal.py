import json,os,sys,re
R=[json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshot_recovery_cal.v3.jsonl'))]
idx={(r['model'],r['task_id'],r['run']):i for i,r in enumerate(R)}
W=int(sys.argv[2]) if len(sys.argv)>2 else 160
WR=re.compile(r"office (appr_submit|appr_act|appr_withdraw|im_send|mail_send|cal_create|cal_update|cal_cancel|sheet_write|sheet_update)")
for key in sys.argv[1].split(';'):
    m_,t_,r_=key.split('|'); i=idx[(m_,t_,r_)]; r=R[i]; S=r['trajectory']; m=r['recovery_marks']
    print(f"\n#### {t_} {m_.split('/')[-1]} run{r_} marks={m} n={len(S)} echo={r['hint_echo']}")
    for j,s in enumerate(S):
        c=s.get('command') or ''
        tag={m['commit']:'<COMMIT>',m['reread']:'<REREAD>',m['fix']:'<FIX>'}.get(j,'')
        if s['type']=='assistant_text':
            if j>=m['commit']-2: print(f" {j} A: {(s['text'] or '')[:W]!r}")
        elif s.get('tool')!='bash': print(f" {j}{tag} [{s.get('tool')}] {json.dumps(s.get('input'),ensure_ascii=False)[:100]}")
        elif WR.search(c) or tag or s['status']!='completed':
            o=re.sub(r'\s+',' ',s.get('output') or '')
            print(f" {j}{tag} [{s['status']}] {c[6:W+6]} => {o[:W]}")
        elif j>=m['commit']:
            print(f" {j} r {c[6:90]}")

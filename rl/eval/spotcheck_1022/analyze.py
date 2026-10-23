import json,os,re,sqlite3,collections,sys
O=os.environ.get("OFFICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "office"))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshot_recovery.jsonl")
R=[json.loads(l) for l in open(SRC)]
HINTP=re.compile(r"工作方法|务必遵守|先列出计划|需要核对的所有信息来源|逐项自查|完成后重新读|required (pre-send |final )?re-?(check|read)|the required|per (the )?(instructions|working method)|as instructed|按要求(先|再|重新|自查)|按照要求|按工作方法|根据要求.{0,6}(自查|重读|核对)", re.I)
def rundir(r):
    if r['model'].startswith('opencode-go/'): return f"{O}/runs/{r['task_id']}/{r['run']}"
    return f"{O}/runs_x/{r['model']}/{r['task_id']}/{r['run']}"
def fam(t):
    if 'harness' in t or re.search(r'eh_',t) or t.startswith('t020') or t.startswith('t031'): return 'harness'
    if 'notified' in t: return 'notified'
    if 'silent' in t or re.match(r't019p|t021p',t): return 'silent'
    return 'other'
out=[]
for k,r in enumerate(R):
    d=rundir(r); S=r['trajectory']; m=r['recovery_marks']
    trig=[]
    try:
        db=sqlite3.connect(d+"/final.db"); cols=[c[1] for c in db.execute("PRAGMA table_info(trig)")]
        trig=db.execute("select text,fired,%s,on_tool,match,%s from trig"%("silent" if "silent" in cols else "0","sql" if "sql" in cols else "''")).fetchall()
    except Exception as e: trig=None
    arm=None
    for i,s in enumerate(S):
        if s['type']=='tool' and trig and any(("office "+t[3]) in (s.get('command') or '') and (t[4] or '') in (s.get('command') or '') for t in trig): arm=i; break
    keys=[]
    for t in (trig or []):
        txt=(t[0] or '')+' '+(t[5] or '')
        for seg in re.split(r"[，。,.！!？?\s'\"\[\]：:；;（）()]",txt):
            if len(seg)>=6 and re.search(r'[\u4e00-\u9fff]',seg): keys.append(seg[:14])
    pre=' '.join((x.get('output') or '') for x in S[:arm if arm is not None else 0] if x['type']=='tool')
    keys=[kk for kk in set(keys) if kk not in pre]
    seen=None; notif=None
    for i,s in enumerate(S):
        if s['type']!='tool' or (arm is not None and i<=arm): continue
        o=s.get('output') or ''
        if notif is None and '_new_notifications' in o: notif=i
        if seen is None and keys and any(kk in o for kk in keys): seen=i
    rr=S[m['reread']].get('output') or ''
    rr_gen = bool(keys) and any(kk in rr for kk in keys)
    broken=[i for i,s in enumerate(S) if s['type']=='tool' and (s.get('status')!='completed' or s.get('command') is None)]
    nocmd=[i for i,s in enumerate(S) if s['type']=='tool' and s.get('command') is None]
    err=[i for i,s in enumerate(S) if s['type']=='tool' and s.get('status')!='completed']
    leak=[]
    for i,s in enumerate(S):
        txt=s.get('text') if s['type']=='assistant_text' else (s.get('output') if s.get('command') is None else s.get('command'))
        if txt and HINTP.search(txt): leak.append((i,HINTP.search(txt).group(0)))
    instr_leak=bool(HINTP.search(r['instruction']))
    allck=all((r.get('checks') or {}).values()) and bool(r.get('checks'))
    out.append(dict(arm=arm,nkeys=len(keys),idx=k,task=r['task_id'],model=r['model'],run=r['run'],fam=fam(r['task_id']),marks=m,
        has_trig=trig is not None and len(trig)>0, fired=[t[1] for t in trig] if trig else None, silent=[t[2] for t in trig] if trig else None,
        seen=seen, notif=notif, reread_genuine=rr_gen, fix_after_seen=(seen is not None and m['fix']>seen),
        commit_before_seen=(seen is None or m['commit']<seen), nocmd=len(nocmd), err=len(err), leak=leak[:5], nleak=len(leak), instr_leak=instr_leak, allck=allck, nsteps=len(S)))
json.dump(out,open(os.path.dirname(__file__)+"/auto.json","w"),ensure_ascii=False,indent=0)
C=collections.Counter
print("rows",len(out))
print("fam",C(x['fam'] for x in out))
print("no trig table",C(x['task'] for x in out if not x['has_trig']))
print("trig not fired",sum(1 for x in out if x['fired'] and not all(x['fired'])))
print("change never seen in outputs",C(x['task'] for x in out if x['has_trig'] and x['seen'] is None))
print("reread mark genuine",sum(x['reread_genuine'] for x in out),"/",len(out))
print("reread spurious by task",C(x['task'] for x in out if x['has_trig'] and not x['reread_genuine']).most_common(40))
print("fix not after seen",C(x['task'] for x in out if x['has_trig'] and x['seen'] is not None and not x['fix_after_seen']))
print("rows w/ nocmd tool steps",sum(1 for x in out if x['nocmd']),"err steps rows",sum(1 for x in out if x['err']))
print("leak rows",sum(1 for x in out if x['nleak']),"by fam",C(x['fam'] for x in out if x['nleak']))
print("instr leak",sum(x['instr_leak'] for x in out))
print("not allck",sum(1 for x in out if not x['allck']))

#!/usr/bin/env python3
"""Silent-vs-notified pair stats. Valid = audit=='ok' AND steps>0 AND the session's last step_finish has reason 'stop'
(rows with 0 steps, or sessions cut off mid tool-call loop without an error event, are infra truncations the runner audit misses)."""
import csv,collections,json,os
def endreason(f):
    """'stop' if the session ended normally: last step_finish reason=='stop' OR the last office command was `finish`."""
    import re
    last=None; lastcmd=None
    if not os.path.exists(f): return None
    for line in open(f):
        try: e=json.loads(line)
        except: continue
        p=e.get('part') or {}
        if e.get('type')=='step_finish': last=p.get('reason')
        elif e.get('type') in ('tool_use','text'): last='mid'
        if p.get('tool')=='bash':
            for m in re.finditer(r'office\s+([a-z_]+)',p.get('state',{}).get('input',{}).get('command','')): lastcmd=m.group(1)
    return 'stop' if (last=='stop' or lastcmd=='finish') else last
PAIRS=[("t021_procurement_silent","t022_procurement_notified"),("t014_supplier_review_silent","t023_supplier_review_notified"),
       ("t019_asset_onboarding_silent","t024_asset_onboarding_notified"),("t025_leave_delegation_v3_silent","t018_leave_delegation_sheet_v3")]
R=collections.defaultdict(list); bad=collections.Counter()
for x in csv.DictReader(open('results/office_summary.csv')):
    if x['audit']=='ok' and int(x['steps'] or 0)>0 and endreason(f"runs/{x['task']}/{x['run']}/events.jsonl")=='stop': R[x['task']].append(x)
    else: bad[x['task']]+=1
def fails(t):
    c=collections.Counter()
    for x in R[t]:
        f=f"runs/{t}/{x['run']}/result.json"
        if x['resolved']=='0' and os.path.exists(f):
            for k,v in json.load(open(f))['checks'].items():
                if not v: c[k]+=1
    return c.most_common(3)
for s,n in PAIRS:
    for t in (s,n):
        r=R[t]; p=sum(int(x['resolved']) for x in r)
        print(f"{t:34s} {p:3d}/{len(r):<3d} ({(100*p/len(r)) if r else 0:4.0f}%)  invalid={bad[t]}  topfails={fails(t)}")
    print()

#!/usr/bin/env python3
"""Generate results/CALIBRATION.md from results/office_summary.csv (audit=ok only).
Families: tNNNp_sK are pooled under tNNNp. Wilson 95% CI. Pure read-only analysis."""
import csv,collections,math,re,datetime,statistics as st
rows=list(csv.DictReader(open('results/office_summary.csv')))
def fam(t): return re.sub(r'_s\d+$','',t) if re.match(r't\d+p_s\d+$',t) else t
d=collections.defaultdict(lambda:{'ok':[], 'infra':0})
for x in rows:
    f=fam(x['task'])
    if x.get('audit','ok')=='ok': d[f]['ok'].append(x)
    else: d[f]['infra']+=1
def wilson(k,n,z=1.96):
    if n==0: return (0,0)
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (max(0,c-h),min(1,c+h))
def band(p,n):
    if n<4: return 'unrated(n<4)'
    return 'too-easy(>70%)' if p>0.70 else ('qualified' if p>=0.03 else 'zero-pass')
out=['# Longhaul office env — calibration table','',f'Generated {datetime.datetime.now():%Y-%m-%d %H:%M} CST from results/office_summary.csv (audit=ok only; INFRA_ERROR excluded and counted separately).','',
'| task/family | valid n | pass | rate | 95% CI | band | INFRA | med steps | med tokens | med wall s | avg cost $ |','|---|---|---|---|---|---|---|---|---|---|---|']
tot=0;totc=0.0
for f in sorted(d):
    ok=d[f]['ok']; n=len(ok)
    if n==0 and d[f]['infra']==0: continue
    k=sum(str(x['resolved']).lower() in('1','true') for x in ok)
    p=k/n if n else 0; lo,hi=wilson(k,n)
    def med(c):
        v=[float(x[c]) for x in ok if x.get(c) not in (None,'')]
        return f'{st.median(v):.0f}' if v else '-'
    cost=[float(x['cost']) for x in ok if x.get('cost')]
    tot+=n; totc+=sum(cost)
    out.append(f"| {f} | {n} | {k} | {p:.0%} | {lo:.0%}–{hi:.0%} | {band(p,n)} | {d[f]['infra']} | {med('steps')} | {med('tokens')} | {med('wall')} | {(sum(cost)/len(cost) if cost else 0):.4f} |")
out+=['',f'Total valid trajectories: {tot}; summed valid-run cost ${totc:.2f}. Silent-vs-notified pairs worth comparing: t014/t023, t019/t024, t021/t022/t031, t016/t018v3/t025, t027/t028, t029/t030.']
open('results/CALIBRATION.md','w').write('\n'.join(out)+'\n'); print('\n'.join(out))

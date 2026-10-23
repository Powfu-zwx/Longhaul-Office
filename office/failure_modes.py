#!/usr/bin/env python3
"""Per-task failure-mode breakdown from runs/*/*/result.json (audit==ok only).
For each task family: for failed runs, which verifier checks fail most; plus 'single-check-miss' share and
early-stop share (steps below pass median). Output: results/FAILURE_MODES.md"""
import json, glob, os, re, collections, statistics, time
os.chdir(os.path.dirname(os.path.abspath(__file__)))
fam = lambda t: re.sub(r'_s\d+$|(?<=\d)p_s\d+$', '', t) if False else re.sub(r'(t0\d\dp)_s\d+$', r'\1', t)
R = collections.defaultdict(list)
for f in glob.glob("runs/t*/*/result.json"):
    try: r = json.load(open(f))
    except Exception: continue
    if r.get("audit") != "ok" or not r.get("checks"): continue
    R[fam(r["task"])].append(r)
out = ["# Longhaul office env — failure-mode breakdown", "",
       f"Generated {time.strftime('%Y-%m-%d %H:%M')} CST from runs/*/*/result.json (audit=ok only). 'fail share' = share of FAILED runs in which that verifier check was false.", ""]
rows = []
for t, rs in sorted(R.items()):
    fails = [r for r in rs if not r["resolved"]]
    n, k = len(rs), len(rs) - len(fails)
    if n < 8 or not fails: continue
    cnt = collections.Counter()
    for r in fails:
        for c, v in r["checks"].items():
            if not v: cnt[c] += 1
    nf = collections.Counter(sum(1 for v in r["checks"].values() if not v) for r in fails)
    one = nf.get(1, 0) / len(fails)
    ps = [r["steps"] for r in rs if r["resolved"]]; fs = [r["steps"] for r in fails]
    rows.append((t, n, k, len(fails), one, cnt, statistics.median(fs), statistics.median(ps) if ps else None))
for t, n, k, nfail, one, cnt, mf, mp in rows:
    out.append(f"## {t}  (valid n={n}, pass {k}, fail {nfail}; failures missing exactly 1 check: {one:.0%}; median steps fail {mf:.0f} vs pass {('%.0f' % mp) if mp else 'n/a'})")
    out.append("")
    out.append("| verifier check | fail share |"); out.append("|---|---|")
    for c, v in cnt.most_common(6): out.append(f"| {c} | {v/nfail:.0%} ({v}/{nfail}) |")
    out.append("")
open("results/FAILURE_MODES.md", "w").write("\n".join(out))
print(len(rows), "families")

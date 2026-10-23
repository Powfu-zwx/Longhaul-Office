#!/usr/bin/env python3
"""Summarize calibration runs for t029/t030(+_v2) and t021p seeds from runs/*/result.json.
Valid = audit=='ok' and no OpenCode auto-compaction stop ("<analysis>" summary in events)."""
import glob, json, os, re, sys, collections
O = os.path.dirname(os.path.abspath(__file__))
pat = sys.argv[1] if len(sys.argv) > 1 else r"t029|t030|t021p"
rows = collections.defaultdict(list); excl = collections.Counter()
for f in glob.glob(f"{O}/runs/*/*/result.json"):
    t = f.split("/")[-3]
    if not re.search(pat, t): continue
    r = json.load(open(f))
    ev = open(f.replace("result.json", "events.jsonl"), errors="ignore").read()
    if r["audit"] != "ok": excl[(t, r["audit"][:12])] += 1; continue
    if r["tool_calls"] == 0: excl[(t, "ZERO_CALLS")] += 1; continue
    if "<analysis>" in ev: excl[(t, "COMPACT")] += 1; continue
    rows[t].append(r)
def key(t):
    m = re.search(r"_s(\d+)", t); return (t.split("_")[0], int(m.group(1)) if m else 0, t)
agg = collections.defaultdict(lambda: [0, 0])
for t in sorted(rows, key=key):
    rs = rows[t]; p = sum(r["resolved"] for r in rs)
    fails = collections.Counter(k for r in rs for k, v in r["checks"].items() if not v)
    print(f"{t:28s} {p:2d}/{len(rs):2d} = {100*p/len(rs):5.1f}%  calls~{sum(r['tool_calls'] for r in rs)/len(rs):.0f}  fails: " +
          "; ".join(f"{k}x{v}" for k, v in fails.most_common(4)))
    g = "t021p" if t.startswith("t021p") else t
    agg[g][0] += p; agg[g][1] += len(rs)
print("aggregate:", {k: f"{v[0]}/{v[1]}" for k, v in agg.items()})
print("excluded:", dict(excl))

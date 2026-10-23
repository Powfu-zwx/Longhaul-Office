#!/usr/bin/env python3
"""Pass-rate table on results/office_summary_clean.csv (run reaudit_runs.py first). 2026-10-20.
valid = column valid==1 (audit ok after re-audit, tool_calls>0, not a pre-fix excluded row).
Prints silent / notified / harness pairs with Wilson 95% CI and two-sided Fisher exact p. Writes results/stats_clean.md."""
import csv, math, os, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(f"{HERE}/results/office_summary_clean.csv")))
V = collections.defaultdict(lambda: [0, 0]); ALL = collections.Counter(); EXC = collections.defaultdict(collections.Counter)
for r in rows:
    t = r["task"]; ALL[t] += 1
    if r["valid"] == "1":
        V[t][1] += 1; V[t][0] += int(r["resolved"])
    else:
        EXC[t][r["excluded"] or r["audit"].split(":")[0] + (":" + r["audit"].split(":")[1] if r["audit"].startswith("TRUNC") else "")] += 1


def group(prefix):
    p = n = 0
    for t, (a, b) in V.items():
        if t.startswith(prefix): p += a; n += b
    return [p, n]


def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    ph = k / n; d = 1 + z * z / n; c = ph + z * z / (2 * n); m = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n))
    return ((c - m) / d, (c + m) / d)


def fisher(a, b, c, d):
    """two-sided Fisher exact for [[a,b],[c,d]] (a=pass1, b=fail1, c=pass2, d=fail2)"""
    n1, n2, k = a + b, c + d, a + c; N = n1 + n2
    lc = lambda n, r: math.lgamma(n + 1) - math.lgamma(r + 1) - math.lgamma(n - r + 1)
    pr = lambda x: math.exp(lc(n1, x) + lc(n2, k - x) - lc(N, k))
    p0 = pr(a); lo, hi = max(0, k - n2), min(k, n1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-7)))


def fmt(pn):
    k, n = pn
    if n == 0: return "—"
    lo, hi = wilson(k, n); return f"{k}/{n} ({100*k/n:.0f}%, CI {100*lo:.0f}–{100*hi:.0f}%)"


def pv(x, y):
    if x[1] == 0 or y[1] == 0: return "—"
    p = fisher(x[0], x[1] - x[0], y[0], y[1] - y[0]); return f"{p:.2g}"


PAIRS = [  # (scenario, silent, notified, harness)
    ("供应商评审 supplier review", "t014_supplier_review_silent", "t023_supplier_review_notified", "t020_supplier_review_silent_harness"),
    ("资产入职 asset onboarding", "t019_asset_onboarding_silent", "t024_asset_onboarding_notified", None),
    ("采购比价 procurement", "t021_procurement_silent", "t022_procurement_notified", "t031_procurement_silent_harness"),
    ("请假授权 leave delegation (v3)", "t025_leave_delegation_v3_silent", "t018_leave_delegation_sheet_v3", None),
    ("考勤异常 attendance v1", "t027_attendance_silent", "t028_attendance_notified", None),
    ("考勤异常 attendance v2", "t027_attendance_silent_v2", "t028_attendance_notified_v2", None),
    ("合同签审 contract v5", "t029_contract_silent_v5", "t030_contract_notified_v5", None),
    ("合同签审 contract v6 (iteration)", "t029_contract_silent_v6", "t030_contract_notified_v6", None),
    ("合同签审 contract v7 (iteration)", "t029_contract_silent_v7", "t030_contract_notified_v7", None),
    ("合同签审 contract v8 (iteration)", "t029_contract_silent_v8", "t030_contract_notified_v8", None),
    ("合同签审 contract v9", "t029_contract_silent_v9", "t030_contract_notified_v9", None),
]
EXTRA_H = [l.strip().split(",") for l in sys.argv[1:]]  # optional "silent_task,harness_task" pairs
out = ["| 场景 scenario | 静默 silent | 通知 notified | p (silent vs notified) | 静默+harness | p (silent vs harness) |", "|---|---|---|---|---|---|"]
for name, s, n, h in PAIRS:
    S, N = V.get(s, [0, 0]), V.get(n, [0, 0]); H = V.get(h, [0, 0]) if h else [0, 0]
    out.append(f"| {name} | {fmt(S)} | {fmt(N)} | {pv(S, N)} | {fmt(H) if h else '—'} | {pv(S, H) if h else '—'} |")
G = group("t021p_s")
out.append(f"| 采购参数化 t021p_s1..12 (silent only) | {fmt(G)} | — | — | — | — |")
out.append("")
out.append("Per-task valid/total and exclusions:")
for t in sorted(set(x for p in PAIRS for x in p[1:] if x) | {k for k in V if k.startswith("t015p") or k.startswith("t021p")} | {x for pr in EXTRA_H for x in pr}):
    if ALL[t]: out.append(f"- {t}: valid {V[t][1]} of {ALL[t]} rows; pass {V[t][0]}; excluded {dict(EXC[t])}")
if EXTRA_H:
    out.append(""); out.append("| silent task | silent | harness task | harness | p |"); out.append("|---|---|---|---|---|")
    for s, h in EXTRA_H:
        out.append(f"| {s} | {fmt(V.get(s, [0, 0]))} | {h} | {fmt(V.get(h, [0, 0]))} | {pv(V.get(s, [0, 0]), V.get(h, [0, 0]))} |")
txt = "\n".join(out)
open(f"{HERE}/results/stats_clean.md", "w").write("# stats on office_summary_clean.csv\n\n" + txt + "\n")
print(txt)

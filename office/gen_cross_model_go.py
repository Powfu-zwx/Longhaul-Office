#!/usr/bin/env python3
"""results/CROSS_MODEL_GO.md from results/office_summary_xmodel.csv (other OpenCode Go models) + office_summary.csv (deepseek baseline). audit=ok only."""
import csv, collections, os
H = os.path.dirname(os.path.abspath(__file__))
GROUPS = [("采购 procurement", ["t021_procurement_silent", "t022_procurement_notified", "t031_procurement_silent_harness"]),
 ("考勤 attendance v2", ["t027_attendance_silent_v2", "t028_attendance_notified_v2", "t035_harness_t027_attendance_v2"]),
 ("合同 contract v9", ["t029_contract_silent_v9", "t030_contract_notified_v9", "t036_harness_t029_contract_v9"]),
 ("请假委托 leave v3", ["t025_leave_delegation_v3_silent", "t018_leave_delegation_sheet_v3", "t034_harness_t025_leave_v3"]),
 ("供应商评审 supplier", ["t014_supplier_review_silent", "t023_supplier_review_notified", "t020_supplier_review_silent_harness"])]
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / d
    return max(0, c - h), min(1, c + h)
S = collections.defaultdict(lambda: [0, 0, 0.0]); bad = collections.Counter()
for f, dflt in (("office_summary.csv", "deepseek-v4.1-flash"), ("office_summary_xmodel.csv", None)):
    for x in csv.DictReader(open(f"{H}/results/{f}")):
        m = (x.get("model") or dflt or "deepseek-v4.1-flash").replace("opencode-go/", "")
        if x["audit"] != "ok": bad[m] += 1; continue
        s = S[(m, x["task"])]; s[1] += 1; s[0] += str(x["resolved"]).lower() in ("1", "true"); s[2] += float(x.get("cost") or 0)
models = ["deepseek-v4.1-flash"] + sorted({m for m, _ in S if m != "deepseek-v4.1-flash"})
def cell(m, t):
    k, n, _ = S.get((m, t), [0, 0, 0]); 
    if n == 0: return "—"
    lo, hi = wilson(k, n); return f"{k}/{n} ({100*k/n:.0f}%)"
out = ["# 跨模型校准（OpenCode Go）\n", "同一批合成办公任务（Mira）、同一隔离配置，只换模型。单元格 = 通过/有效条数（通过率）；只统计 audit=ok。条数少的单元格置信区间很宽，勿过度解读。\n"]
out.append("| 任务组 | 条件 | 任务 | " + " | ".join(models) + " |"); out.append("|" + "---|" * (3 + len(models)))
for g, ts in GROUPS:
    for lab, t in zip(["静默", "显式通知", "静默+harness"], ts):
        out.append(f"| {g} | {lab} | {t} | " + " | ".join(cell(m, t) for m in models) + " |")
out.append("\n## 各模型合计与无效轨迹\n"); out.append("| 模型 | 有效条数 | 通过 | 通过率 | 无效(INFRA_ERROR) | 累计 cost($) |"); out.append("|---|---|---|---|---|---|")
for m in models:
    ks = [v for (mm, t), v in S.items() if mm == m and any(t in ts for _, ts in GROUPS)]
    k = sum(v[0] for v in ks); n = sum(v[1] for v in ks); c = sum(v[2] for v in ks)
    out.append(f"| {m} | {n} | {k} | {100*k/n:.0f}% |" .replace("% |", "% |") if n else f"| {m} | 0 | 0 | — |") if False else out.append(f"| {m} | {n} | {k} | {(str(round(100*k/n))+'%') if n else '—'} | {bad[m]} | {c:.4f} |")
open(f"{H}/results/CROSS_MODEL_GO.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))

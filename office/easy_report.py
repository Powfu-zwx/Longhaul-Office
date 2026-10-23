#!/usr/bin/env python3
"""EASY-tier calibration table from runs_x/<free model>/*_easy/*/result.json (2026-10-22). Prints markdown."""
import glob, json, os, sqlite3, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
M = sys.argv[1] if len(sys.argv) > 1 else "minimax-m3.1-flash-free"
ORDER = ["t027e_attendance_silent_easy", "t028e_attendance_notified_easy", "t029e_contract_silent_easy", "t030e_contract_notified_easy",
         "t019e_asset_silent_easy", "t024e_asset_notified_easy", "t021e_procurement_silent_easy", "t022e_procurement_notified_easy",
         "t014e_supplier_silent_easy", "t023e_supplier_notified_easy", "t025e_leave_silent_easy", "t018e_leave_notified_easy"]
READS = {"im_read", "sheet_read", "mail_list", "mail_read", "cal_list"}  # tools that can reveal the change
CHG = {"appr_submit", "cal_create"}
rows = collections.OrderedDict((t, []) for t in ORDER)
for f in sorted(glob.glob(f"runs_x/{M}/*_easy/*/result.json")):
    r = json.load(open(f)); t = r["task"]
    if t not in rows: continue
    db = sqlite3.connect(os.path.join(os.path.dirname(f), "final.db"))
    # re-verify with the CURRENT verifier (attendance check 3 was loosened after round 1; prompt/setup unchanged)
    ok, ch = R.load(t).verify(db); r["checks"] = ch; r["raw_resolved"] = ok; r["resolved"] = bool(ok) and r["audit"] == "ok"
    log = [x[0] for x in db.execute("SELECT tool FROM tool_log ORDER BY id")]
    i = next((k for k, x in enumerate(log) if x in CHG), None)
    reread = i is not None and any(x in READS for x in log[i + 1:])
    r["reread_after_change"] = reread
    r["failed"] = [k for k, v in r["checks"].items() if not v]
    rows[t].append(r)
print(f"| 任务 | 条件 | 有效/总 | 通过 | 通过率 | 提交后重读 | 平均分项 | 主要失败检查 |\n|---|---|---|---|---|---|---|---|")
tot = collections.defaultdict(lambda: [0, 0])
for t, rs in rows.items():
    v = [r for r in rs if r["audit"] == "ok" or r["audit"].startswith("TRUNCATED")]
    p = sum(r["resolved"] for r in v)
    cond = "静默" if "silent" in t else "通知"
    fam = t.split("_")[1]
    tot[cond][0] += p; tot[cond][1] += len(v)
    fails = collections.Counter(k for r in v for k in r["failed"])
    rr = sum(r["reread_after_change"] for r in v)
    part = (sum(sum(map(bool, r["checks"].values())) / len(r["checks"]) for r in v) / len(v)) if v else 0
    print(f"| {t} | {cond} | {len(v)}/{len(rs)} | {p} | {100*p/len(v):.0f}% | {rr}/{len(v)} | {part:.2f} | " + ("; ".join(f"{k}×{n}" for k, n in fails.most_common(2)) or "—") + " |" if v else f"| {t} | {cond} | 0/{len(rs)} | — | — | — | — | — |")
print()
for c, (p, n) in tot.items(): print(f"- {c}合计：{p}/{n}" + (f"（{100*p/n:.0f}%）" if n else ""))

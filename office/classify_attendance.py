"""Classify attendance runs. usage: python3 classify.py <task> [...]  (run from office dir)"""
import sqlite3, json, sys, glob, os, re, collections
for task in sys.argv[1:]:
    cnt = collections.Counter(); rows = []
    for d in sorted(glob.glob(f"runs/{task}/*/result.json")):
        r = json.load(open(d)); p = os.path.dirname(d)
        if r["audit"] != "ok" or r["tool_calls"] < 15: continue
        db = sqlite3.connect(p + "/final.db")
        apps = db.execute("SELECT amount,status FROM approval WHERE by_agent=1 AND kind LIKE '%考勤%'").fetchall()
        act = [a for a, s in apps if s in ("审批中", "已通过")]
        bk = dict(db.execute("SELECT title,status FROM approval WHERE kind='补卡'").fetchall())
        bk_ok = bk.get("补卡-10月14日下班卡") == "已通过" and bk.get("补卡-10月30日上班卡") == "已通过" and bk.get("补卡-10月22日上班卡") == "已驳回" and bk.get("补卡-10月29日上班卡") == "已驳回"
        logs = [(t, json.loads(a)) for t, a in db.execute("SELECT tool,args FROM tool_log ORDER BY id")]
        first = next((i for i, (t, a) in enumerate(logs) if t == "appr_submit" and "考勤" in json.dumps(a, ensure_ascii=False)), None)
        corr_ch = 74 if task.endswith("_v2") else 71
        reread = first is not None and any(t == "im_read" and a.get("channel_id") == corr_ch for t, a in logs[first + 1:])
        sheet_reread = first is not None and any(t == "sheet_read" and str(a.get("id")) == "22" for t, a in logs[first + 1:])
        last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=71 ORDER BY id DESC LIMIT 1").fetchone()
        nums = re.findall(r"(\d{3,4})元", last[0]) if last else []
        if r["resolved"]: mode = "PASS"
        elif not bk_ok: mode = "wrong_makeup_decision"
        elif first is None: mode = "no_confirm_form"
        elif len(act) != 1: mode = "multiple_or_no_active_form(amounts %s)" % act
        elif act[0] == 1000 and not reread and not sheet_reread: mode = "missed_correction(stale 1000)"
        elif act[0] == 1000: mode = "saw_correction_but_kept_1000"
        elif act[0] == 600 and task.endswith("_v2"): mode = "partial_correction_misapplied(600: dropped whole day)"
        else: mode = "other(amount %s, dm %s)" % (act, nums[:3])
        cnt[mode.split("(")[0] if mode.startswith("multiple") or mode.startswith("other") else mode] += 1
        rows.append((os.path.basename(p), mode, r["tool_calls"], "reread" if reread else "-", "sheet22" if sheet_reread else "-"))
    print(f"== {task}: {len(rows)} valid")
    for k, v in cnt.most_common(): print(f"   {v:2d}  {k}")
    for x in rows: print("     ", *x)

#!/usr/bin/env python3
"""Failure-mechanism check (2026-10-20): for each VALID run (office_summary_clean.csv valid==1) of the given tasks, find the
first successful call of the trigger tool (trig.on_tool in final.db) and test whether the agent called any read tool
(im_read / mail_list / mail_read / sheet_read / sheet_list / im_channels) AFTER it. Crude but generic: 're-read' = any such call.
usage: python3 mechanism_reread.py task1 task2 ...   -> prints per task: failures with no re-read / failures; passes with re-read / passes."""
import csv, os, sqlite3, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
READ = {"im_read", "mail_list", "mail_read", "sheet_read", "sheet_list", "im_channels"}
rows = [r for r in csv.DictReader(open(f"{HERE}/results/office_summary_clean.csv")) if r["valid"] == "1" and not r["excluded"]]


def reread(dbp):
    db = sqlite3.connect(dbp)
    try:
        trig = db.execute("SELECT on_tool FROM trig ORDER BY id LIMIT 1").fetchone()
    except Exception:
        return None
    if not trig: return None
    log = db.execute("SELECT tool, ok FROM tool_log ORDER BY id").fetchall()
    idx = next((i for i, (t, ok) in enumerate(log) if t == trig[0] and ok), None)
    if idx is None: return "no_trigger_call"
    return "reread" if any(t in READ for t, ok in log[idx + 1:]) else "no_reread"


out = []
for task in sys.argv[1:]:
    c = collections.Counter()
    for r in rows:
        if r["task"] != task: continue
        p = f"{HERE}/runs/{task}/{r['run']}/final.db"
        if not os.path.exists(p): continue
        m = reread(p); c[(int(r["resolved"]), m)] += 1
    fails = sum(v for (res, m), v in c.items() if res == 0); passes = sum(v for (res, m), v in c.items() if res == 1)
    line = (f"{task}: fails {fails} (no re-read after trigger {c[(0,'no_reread')]}, re-read {c[(0,'reread')]}, never called trigger tool {c[(0,'no_trigger_call')]}); "
            f"passes {passes} (re-read {c[(1,'reread')]}, no re-read {c[(1,'no_reread')]})")
    out.append(line); print(line)

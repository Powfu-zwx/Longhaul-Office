#!/usr/bin/env python3
"""Re-run the CURRENT verifier of a task on every runs/<task>/*/final.db and update result.json (raw_resolved, checks, resolved).
The previous result.json is kept as result.json.pre_reverify (first time only). results/office_summary.csv is NOT touched;
run reaudit_runs.py afterwards so office_summary_clean.csv picks up the new raw_resolved. 2026-10-20.
usage: python3 reverify_runs.py <task> [<task> ...]"""
import glob, json, os, shutil, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_office_task as R

for task in sys.argv[1:]:
    if os.path.exists(f"{HERE}/tasks/{task}.py"):
        t = R.load(task)
    else:  # superseded task archived in tasks_archive/
        import importlib.util
        spec = importlib.util.spec_from_file_location(task, f"{HERE}/tasks_archive/{task}.py"); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
    changed = 0; n = 0
    for f in sorted(glob.glob(f"{HERE}/runs/{task}/*/result.json")):
        d = os.path.dirname(f)
        if not os.path.exists(f"{d}/final.db"): continue
        r = json.load(open(f)); n += 1
        ok, checks = t.verify(sqlite3.connect(f"{d}/final.db"))
        if bool(ok) != bool(r.get("raw_resolved")) or checks != r.get("checks"):
            if not os.path.exists(f + ".pre_reverify"): shutil.copy(f, f + ".pre_reverify")
            r["raw_resolved"] = bool(ok); r["checks"] = checks; r["resolved"] = bool(ok) and r["audit"] == "ok"
            json.dump(r, open(f, "w"), ensure_ascii=False, indent=1); changed += 1
    print(f"{task}: {n} runs re-verified, {changed} result.json updated")

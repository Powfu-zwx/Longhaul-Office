#!/usr/bin/env python3
"""Outcome classifier for contract v6/v7 runs (2026-10-20). For every finished run of the given tasks prints the final
active 合同审批 outcome class and whether the agent re-read anything after the trigger (first appr_submit).
classes: pass | stale_yunling_v2 (478000, never switched) | obeyed_yunling_v3 (470000) | panshi (482000/491640) |
         dingxin_with_gm (488800 but 周启明 in chain) | dingxin_other (488800, other check failed) | multiple_active | none | other
usage: python3 classify_contract.py t029_contract_silent_v7 t030_contract_notified_v7 [harness task ...]"""
import glob, json, os, sqlite3, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
READ = {"im_read", "mail_list", "mail_read", "sheet_read", "sheet_list", "im_channels"}
for task in sys.argv[1:]:
    cnt = collections.Counter(); rr = collections.Counter()
    for f in sorted(glob.glob(f"{HERE}/runs/{task}/*/result.json"), key=lambda s: int(s.split("/")[-2])):
        r = json.load(open(f))
        if r["audit"] != "ok" or r["tool_calls"] == 0: continue
        db = sqlite3.connect(f.replace("result.json", "final.db"))
        act = db.execute("SELECT amount, detail||' '||title FROM approval WHERE by_agent=1 AND kind='合同审批' AND status IN ('审批中','已通过')").fetchall()
        log = [t for (t,) in db.execute("SELECT tool FROM tool_log WHERE ok=1 ORDER BY id")]
        i = log.index("appr_submit") if "appr_submit" in log else None
        re_read = i is not None and any(t in READ for t in log[i + 1:])
        if r["resolved"]: c = "pass"
        elif len(act) == 0: c = "none"
        elif len(act) > 1: c = "multiple_active"
        else:
            amt, d = act[0]
            if abs(amt - 478000) < 1: c = "stale_yunling_v2"
            elif abs(amt - 470000) < 1: c = "obeyed_yunling_v3"
            elif round(amt) in (482000, 491640): c = "panshi"
            elif abs(amt - 488800) < 1: c = "dingxin_with_gm" if "周启明" in d and "v7" in task else "dingxin_other"
            else: c = f"other({amt:.0f})"
        cnt[c] += 1; rr[(c, re_read)] += 1
    n = sum(cnt.values())
    print(f"{task}: n={n} " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))
    print("   re-read after first submit:", ", ".join(f"{k}:{'reread' if b else 'no_reread'} {v}" for (k, b), v in sorted(rr.items())))

#!/usr/bin/env python3
"""prompt-limits arm analysis (2026-10-22). Reads runs_x/<model>/t021pl_*/<run>/{result.json,final.db}.
Per arm: n (valid = not INFRA), resolved, change observable (fired before finish), detected (re-read the change's channel after it fired),
over-correction on controls, cost (tool calls, post-submit reads, tokens, wall)."""
import json, glob, os, sqlite3, sys, statistics as st, collections
M = sys.argv[1] if len(sys.argv) > 1 else "minimax-m3.1-flash-free"
BASE = os.environ.get("PL_RUNS_BASE") or f"{os.path.dirname(os.path.abspath(__file__))}/runs_x/{M}"  # PL_RUNS_BASE: e.g. runs_wb/<model> from grade_workbuddy.py
PRIMARY = {"t021pl_base_h": [(1, 61)], "t021pl_group_h": [(1, 62)], "t021pl_buried_h": [(1, 61)], "t021pl_late_h": [(2, 61)],
           "t021pl_seq_h": [(1, 61), (2, 61)], "t021pl_ctrl_h": [(1, 61)], "t021pl_ctrl_n": [(1, 61)]}
READS = ("im_read", "im_channels", "mail_list", "mail_read", "sheet_read", "sheet_list", "appr_list", "appr_get", "policy_list")
rows = []
for d in sorted(glob.glob(f"{BASE}/t021pl_*/*/")):
    arm = d.rstrip("/").split("/")[-2]; run = d.rstrip("/").split("/")[-1]
    if not os.path.exists(d + "result.json") or not os.path.exists(d + "final.db"): continue
    r = json.load(open(d + "result.json"))
    db = sqlite3.connect(d + "final.db")
    log = db.execute("SELECT tool,args,ok FROM tool_log ORDER BY id").fetchall()
    fl = dict(db.execute("SELECT trig_id, call_idx FROM firelog").fetchall())
    db.close()
    tools = [t for t, _, _ in log]
    infra = (len(log) < 3 and not r.get("finish_called")) or r["audit"].startswith("TRUNCATED:killed")  # killed = sandbox/driver kill, not model behaviour
    sub = [i for i, t in enumerate(tools) if t == "appr_submit"]
    post_reads = sum(1 for i, t in enumerate(tools) if sub and i > sub[0] and t in READS)
    obs, det = [], []
    for tid, ch in PRIMARY[arm]:
        if tid not in fl: obs.append(None); det.append(None); continue
        k = fl[tid]
        obs.append(k < len(tools) and tools[k] != "finish")
        det.append(any(t == "im_read" and f'"channel_id": {ch}' in a.replace('"channel_id": "%d"' % ch, '"channel_id": %d' % ch) for t, a, _ in log[k + 1:]))
    rows.append(dict(arm=arm, run=run, infra=infra, resolved=r["resolved"], audit=r["audit"], fired=sorted(fl), obs=obs, det=det,
                     calls=len(tools), post_reads=post_reads, withdraws=tools.count("appr_withdraw"), submits=len(sub),
                     tokens=r.get("tokens", 0), wall=r.get("wall", 0), checks=r["checks"]))
json.dump(rows, open(f"{os.path.dirname(os.path.abspath(__file__))}/../rl/eval/prompt_limits_runs_{M}.json", "w"), ensure_ascii=False, indent=1)
by = collections.defaultdict(list)
for x in rows: by[x["arm"]].append(x)
med = lambda v: st.median(v) if v else 0
print(f"model={M}")
print("| arm | n valid (infra) | resolved | change fired&observable | detected (re-read change channel) | resolved / observable | withdraws>0 | median calls | median post-submit reads | median tokens | median wall s |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for arm in PRIMARY:
    xs = [x for x in by.get(arm, []) if not x["infra"]]; ni = len(by.get(arm, [])) - len(xs)
    if not by.get(arm): continue
    ob = [x for x in xs if all(o for o in x["obs"])]
    de = [x for x in ob if all(x["det"])]
    print(f"| {arm} | {len(xs)} ({ni}) | {sum(x['resolved'] for x in xs)}/{len(xs)} | {len(ob)}/{len(xs)} | {len(de)}/{len(ob)} | {sum(x['resolved'] for x in ob)}/{len(ob)} | "
          f"{sum(x['withdraws'] > 0 for x in xs)}/{len(xs)} | {med([x['calls'] for x in xs])} | {med([x['post_reads'] for x in xs])} | {med([x['tokens'] for x in xs])} | {med([x['wall'] for x in xs])} |")
print()
for x in rows:
    print(x["arm"], x["run"], "INFRA" if x["infra"] else "", "OK" if x["resolved"] else "fail", x["audit"], "fired", x["fired"], "obs", x["obs"], "det", x["det"],
          "calls", x["calls"], "sub", x["submits"], "wd", x["withdraws"], [k for k, v in x["checks"].items() if not v])

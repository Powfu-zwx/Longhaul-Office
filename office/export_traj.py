#!/usr/bin/env python3
"""Export all completed, audited office-task runs to JSONL (one record per trajectory) + per-task stats.
usage: python3 export_traj.py   -> export/trajectories.jsonl, export/task_stats.json"""
import json, glob, os, statistics, importlib.util, collections
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("export", exist_ok=True)
def load_task(t):
    spec = importlib.util.spec_from_file_location(t, f"tasks/{t}.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
tasks = {}
out = open("export/trajectories.jsonl", "w"); stats = collections.defaultdict(list); n = 0
for rd in sorted(glob.glob("runs/t*/*/result.json")):
    d = os.path.dirname(rd); t, run = d.split("/")[1:3]
    r = json.load(open(rd))
    if r.get("audit") != "ok": continue
    if t not in tasks:
        try: m = load_task(t); tasks[t] = (m.INSTRUCTION, getattr(m, "NOW", ""), (m.__doc__ or "").strip().split("\n")[0])
        except Exception: tasks[t] = ("", "", "")
    steps = []
    try:
        for l in open(f"{d}/events.jsonl"):
            try: e = json.loads(l)
            except Exception: continue
            p = e.get("part", {})
            if e["type"] == "tool_use":
                st = p.get("state", {})
                steps.append({"type": "tool", "command": (st.get("input") or {}).get("command"), "output": st.get("output"), "status": st.get("status")})
            elif e["type"] == "text":
                steps.append({"type": "assistant_text", "text": p.get("text")})
            elif e["type"] == "error":
                steps.append({"type": "error", "error": e.get("error")})
    except FileNotFoundError: pass
    rec = {"task_id": t, "run": run, "model": "opencode-go/deepseek-v4.1-flash", "instruction": tasks[t][0], "scenario": tasks[t][2],
           "resolved": bool(r["resolved"]), "reward": 1.0 if r["resolved"] else 0.0,
           "checks": r.get("checks"), "metrics": {k: r.get(k) for k in ("tool_calls", "tool_errors", "steps", "tokens", "cost", "wall")},
           "trajectory": steps}
    out.write(json.dumps(rec, ensure_ascii=False) + "\n"); n += 1; stats[t].append(rec)
summ = {}
for t, rs in stats.items():
    ok = [x for x in rs if x["resolved"]]
    med = lambda k, xs: statistics.median([x["metrics"][k] for x in xs]) if xs else None
    summ[t] = {"runs": len(rs), "pass": len(ok), "pass_rate": round(len(ok) / len(rs), 3), "median_tool_calls_pass": med("tool_calls", ok),
               "median_wall_pass": med("wall", ok), "median_tokens_pass": med("tokens", ok), "median_cost_pass": med("cost", ok)}
json.dump(summ, open("export/task_stats.json", "w"), ensure_ascii=False, indent=1)
print(n, "trajectories exported;", len(summ), "tasks")

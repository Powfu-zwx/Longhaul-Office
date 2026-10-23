#!/usr/bin/env python3
"""CPU self-test: replay recorded SFT trajectories through eval/agent_loop.py via the mock server and check that
(1) the live tool outputs equal the recorded training tool outputs, (2) the recorded passing run still passes verify.
Harness records are replayed against their silent sibling task (no hint) — the exact eval condition.
usage: python3 eval/selftest_replay.py [--n 6]   -> prints a table, writes eval/selftest_replay.json"""
import argparse, json, os, random, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(RL, "data"))
from validate_dataset import SIBLING  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=6); ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
rows = []
for split in ("train", "val", "heldout"):
    for l in open(f"{RL}/data/out/{split}.openai.jsonl"):
        r = json.loads(l)
        if r["id"].startswith("deepseek"):
            rows.append((split, r["id"]))
rng = random.Random(a.seed)
harn = [x for x in rows if "harness" in x[1]]; other = [x for x in rows if "harness" not in x[1]]
pick = rng.sample(harn, min(len(harn), a.n // 2)) + rng.sample(other, a.n - a.n // 2)
out = []
for split, rid in pick:
    task = rid.split("|")[1]; eval_task = SIBLING.get(task, task)
    srv = subprocess.Popen([sys.executable, f"{HERE}/mock_replay_server.py", f"{RL}/data/out/{split}.openai.jsonl", rid], stdout=subprocess.PIPE, text=True)
    port = int(srv.stdout.readline())
    try:
        p = subprocess.run([sys.executable, f"{HERE}/agent_loop.py", eval_task, "--model", "replay", "--tag", "selftest_replay", "--run", rid.split("|")[2],
                            "--base-url", f"http://127.0.0.1:{port}/v1", "--out", "/tmp/eval_selftest", "--max-turns", "200"],
                           capture_output=True, text=True, timeout=600)
        res = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:
        res = {"resolved": None, "audit": f"selftest error {e}"}
    finally:
        srv.terminate()
    rep = json.load(open(f"/tmp/replay_{port}.json")) if os.path.exists(f"/tmp/replay_{port}.json") else {}
    row = {"id": rid, "replayed_on": eval_task, "resolved": res.get("resolved"), "audit": res.get("audit"), "end": res.get("end"),
           "tool_outputs_equal": f"{rep.get('equal')}/{rep.get('compared')}", "user_prompt_equal": rep.get("user_prompt_equal"),
           "first_diffs": rep.get("diffs", [])[:2]}
    out.append(row); print(json.dumps(row, ensure_ascii=False)[:600], flush=True)
prev = json.load(open(f"{HERE}/selftest_replay.json")) if os.path.exists(f"{HERE}/selftest_replay.json") else []
json.dump(prev + out, open(f"{HERE}/selftest_replay.json", "w"), ensure_ascii=False, indent=1)  # accumulate across calls

#!/usr/bin/env python3
"""Run one Longhaul office task with ANY agent, then verify the final state.

    python3 scripts/run_any_agent.py <task_id> --agent-cmd '<shell command>' [--out DIR] [--timeout 1800]
    python3 scripts/run_any_agent.py <task_id> --print-prompt          # just seed + show the prompt
    python3 scripts/run_any_agent.py --list                             # list task ids

What it does
  1. seeds a fresh SQLite company DB (office/seed.py) and applies the task's setup();
  2. starts the tool server (office/server.py) on a free localhost port;
  3. runs your agent command with:
        OFFICE_PORT   = the server port (the `office` CLI reads it)
        PATH          = cli/ prepended, so `office help` works
        LONGHAUL_PROMPT      = the full task prompt (Chinese, same text as the calibration runs)
        LONGHAUL_PROMPT_FILE = path to the same prompt as a file
     the command string may also contain {prompt_file} and {port}, which are substituted;
  4. stops the server and calls the task's verify() on the final DB; prints per-check results as JSON.

No isolation: this lightweight runner does NOT hide office/tasks/*.py, the DB, or the verifier from the
agent. The calibration numbers in the README were produced with a mount-namespace sandbox
(see office/run_office_task.py + office/audit_lib.py); use one of your own for anything you report.
"""
import argparse, json, os, shlex, shutil, sqlite3, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFFICE = os.path.join(ROOT, "office")
sys.path.insert(0, OFFICE)
import run_office_task as R  # noqa: E402  (prepare / start_server / PROMPT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", nargs="?")
    ap.add_argument("--agent-cmd")
    ap.add_argument("--out")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for f in sorted(os.listdir(os.path.join(OFFICE, "tasks"))):
            if f.endswith(".py"): print(f[:-3])
        return
    if not a.task: ap.error("task id required (see --list)")
    out = a.out or tempfile.mkdtemp(prefix=f"longhaul_{a.task}_")
    os.makedirs(out, exist_ok=True)
    db = os.path.join(out, "office.db")
    t = R.prepare(a.task, db)
    prompt = R.PROMPT.replace("{instruction}", t.INSTRUCTION)
    pf = os.path.join(out, "prompt.md"); open(pf, "w").write(prompt)
    if a.print_prompt or not a.agent_cmd:
        print(prompt); print(f"[seeded DB: {db}]", file=sys.stderr); return
    srv, port = R.start_server(db, t)
    env = dict(os.environ, OFFICE_PORT=str(port), LONGHAUL_PROMPT=prompt, LONGHAUL_PROMPT_FILE=pf,
               PATH=os.path.join(ROOT, "cli") + os.pathsep + os.environ.get("PATH", ""), NO_PROXY="127.0.0.1,localhost")
    cmd = a.agent_cmd.replace("{prompt_file}", shlex.quote(pf)).replace("{port}", str(port))
    t0 = time.time(); rc = None
    try:
        rc = subprocess.run(cmd, shell=True, env=env, cwd=out, timeout=a.timeout).returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    finally:
        srv.terminate(); srv.wait()
    resolved, checks = t.verify(sqlite3.connect(db))  # every task verifier returns (bool, {check: bool})
    con = sqlite3.connect(db)
    calls = con.execute("SELECT count(*) FROM tool_log").fetchone()[0]
    res = {"task": a.task, "resolved": bool(resolved), "checks": checks, "tool_calls": calls,
           "agent_rc": rc, "wall_s": round(time.time() - t0, 1), "out": out}
    json.dump(res, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

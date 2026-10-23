#!/usr/bin/env python3
"""OPTIONAL lane B: run an office task through OpenCode (the benchmark's own harness) against the notebook's vLLM.
Copy-adapted from office/run_office_task.py (original untouched). Differences:
  * model = "vllm/<served name>" from opencode-vllm.json (custom @ai-sdk/openai-compatible provider -> http://127.0.0.1:8000/v1)
    instead of the built-in "opencode-go/deepseek-v4.1-flash"; no "--variant max" (that is a DeepSeek reasoning knob).
  * paths point at rl/office_env (bundle) instead of the main office/ dir + the agent tools dir.
  * isolate.sh (unshare mount namespace) is used only if --isolate is given and unshare works in the container.
How the original selects an endpoint: run_office_task.py runs `opencode run -m <MODEL>` with env OPENCODE_CONFIG=
$LONGHAUL_TOOLS/traj-opencode.json and XDG_DATA_HOME=$LONGHAUL_TOOLS/opencode-data (holds the opencode-go auth key);
MODEL defaults to opencode-go/deepseek-v4.1-flash, `--model X` becomes opencode-go/X (runs_x/), `--agent pi` goes through
the magpie gateway instead. There is no base-URL flag: the endpoint comes from the provider in OPENCODE_CONFIG, which is
why this lane ships its own config.
NOTE: lane A (eval/agent_loop.py) is the primary eval because it matches the SFT format exactly; OpenCode adds its own
~5k-token system prompt and tool schema the LoRA never saw. Use lane B only as a secondary "same harness as the benchmark" check.
usage: python3 eval/opencode_lane/run_office_task_vllm.py <task> --model vllm/office-lora [--run 1] [--timeout 2400]
requires: node + `npm i -g opencode-ai` (or OPENCODE_BIN) on the notebook."""
import importlib.util, json, os, shutil, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(os.path.dirname(HERE))
ENVD = os.environ.get("OFFICE_ENV", os.path.join(RL, "office_env"))
sys.path.insert(0, os.path.dirname(HERE))
import agent_loop as AL  # reuse prepare/start_server/PROMPT/strip_hint  # noqa: E402


def main():
    task = sys.argv[1]
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "vllm/qwen3-8b"
    run = sys.argv[sys.argv.index("--run") + 1] if "--run" in sys.argv else "1"
    timeout = int(sys.argv[sys.argv.index("--timeout") + 1]) if "--timeout" in sys.argv else 2400
    out = f"{os.environ.get('EVAL_OUT', '/mnt/workspace/eval_runs')}/opencode__{model.replace('/', '__')}/{task}/{run}"
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    dbpath = f"{out}/office.db"; t = AL.prepare(task, dbpath); srv, port = AL.start_server(dbpath, t)
    work = f"/tmp/oc-work-{task}-{run}"; shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    prompt = AL.PROMPT.replace("{instruction}", AL.strip_hint(t.INSTRUCTION)); open(f"{out}/prompt.md", "w").write(prompt)
    env = dict(os.environ, PATH=f"{ENVD}/bin:" + os.environ.get("PATH", ""), OFFICE_PORT=str(port),
               OPENCODE_CONFIG=os.path.join(HERE, "opencode-vllm.json"), XDG_DATA_HOME=f"/tmp/opencode-data-{task}-{run}",
               NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    cmd = [os.environ.get("OPENCODE_BIN", "opencode"), "run", "-m", model, "--auto", "--format", "json", "--title", f"office-{task}-{run}", prompt]
    if "--isolate" in sys.argv:
        cmd = ["unshare", "-r", "-m", "--"] + cmd
    t0 = time.time()
    try:
        with open(f"{out}/events.jsonl", "w") as fo, open(f"{out}/stderr.log", "w") as fe:
            subprocess.run(["timeout", str(timeout)] + cmd, cwd=work, env=env, stdout=fo, stderr=fe)
    finally:
        srv.terminate()
    shutil.copy(dbpath, f"{out}/final.db"); db = sqlite3.connect(f"{out}/final.db")
    resolved, checks = t.verify(db)
    fin = db.execute("SELECT count(*) FROM tool_log WHERE tool='finish' AND ok=1").fetchone()[0] > 0; db.close()
    ev = open(f"{out}/events.jsonl", errors="ignore").read()
    leak = [f for f in AL.FORBID_OUT if f in ev] + [f for f in ("office_env", "server.py", "sqlite3", "/tasks/t0") if f in ev]
    audit = ("LEAK:" + ",".join(leak)) if leak else ("ok" if fin else "TRUNCATED:no_finish")
    res = {"task": task, "run": run, "model": model, "lane": "opencode", "resolved": bool(resolved) and audit == "ok", "raw_resolved": bool(resolved),
           "audit": audit, "checks": checks, "wall": round(time.time() - t0, 1)}
    json.dump(res, open(f"{out}/result.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()

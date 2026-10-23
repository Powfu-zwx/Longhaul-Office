#!/usr/bin/env python3
"""Run one office task with OpenCode (deepseek-v4.1-flash, max) in isolation, then verify.
usage: python3 run_office_task.py <task_module> [--run N] [--timeout 2400] [--agent opencode|pi] [--model <magpie model id>]
Default (--agent opencode): OpenCode, deepseek-v4.1-flash max; runs/<task>/<run>/, appends results/office_summary.csv (unchanged).
--agent pi (2026-10-20): pi 0.73.1 via the local magpie gateway, model e.g. workbuddy-ai/deepseek-v4.1-flash, thinking xhigh(->max),
  bash tool only (office_guard.ts blocks network commands, caps tool calls), isolate_pi.sh namespace, proxies stripped;
  runs/pi/<model-slug>/<task>/<run>/, appends results/office_summary_pi.csv (same columns + agent, model, retries, blocked, credits).
Writes {prompt.md,events.jsonl,final.db,result.json}
"""
import csv, ctypes, importlib.util, json, os, random, shutil, signal, socket, sqlite3, subprocess, sys, time
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_lib as A

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "opencode-go/deepseek-v4.1-flash"
ENV = dict(os.environ)
ENV.update({"PATH": TOOLS + "/office-cli:" + TOOLS + "/node_modules/.bin:" + os.environ.get("PATH", ""),
            "XDG_DATA_HOME": TOOLS + "/opencode-data", "OPENCODE_CONFIG": TOOLS + "/traj-opencode.json"})
FORBIDDEN = A.FORBIDDEN  # was: ["\"tool\":\"websearch\"", "\"tool\":\"webfetch\"", "longhaul-prep", "office.db", "final.db", "sqlite3", "server.py", "verify(", "/tasks/t0"]


def _pdeathsig():
    """preexec_fn: child gets SIGTERM if this process dies (even by SIGKILL), so no orphaned server/agent survives the runner."""
    try:
        ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG
    except Exception:
        pass


_CHILDREN = []


def _on_term(signum, frame):
    """Driver/group kill: stop the agent and office server, write nothing (the run is not recorded)."""
    for p in _CHILDREN:
        try:
            p.terminate()
        except Exception:
            pass
    time.sleep(2)
    for p in _CHILDREN:
        try:
            p.kill()
        except Exception:
            pass
    os._exit(143)


def load(name):
    p = f"{HERE}/tasks/{name}.py"
    if not os.path.exists(p):  # Plan v2 sample-pack instances (parametric families) live outside tasks/
        import glob as _g
        c = _g.glob(f"{HERE}/../sample_pack/pack/instances/*/{name}.py")
        if c: p = c[0]
    spec = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def prepare(name, dbpath):
    subprocess.run([sys.executable, f"{HERE}/seed.py", dbpath], check=True, capture_output=True)
    t = load(name); db = sqlite3.connect(dbpath); t.setup(db); db.execute("UPDATE company SET today=?", (t.NOW[:10],)); db.commit(); db.close()
    return t


def start_server(dbpath, t):
    p = subprocess.Popen([sys.executable, f"{HERE}/server.py", dbpath, "0", str(t.ACTOR), t.NOW], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                         preexec_fn=_pdeathsig)
    _CHILDREN.append(p)
    port = int(p.stdout.readline().strip())
    return p, port


PROMPT = """你是公司内部的办公助手，代表当前登录的员工操作公司的办公系统（群聊、邮件、日历、审批、发票查验、共享表格）。
唯一的操作方式是在终端里调用 `office` 命令：
  office help                       # 列出全部工具和参数
  office <工具名> '<JSON参数>'        # 例如 office im_read '{"channel_id": 1}'
规则：
- 先用 office whoami 了解你是谁、今天是哪天。
- 只通过 office 命令读写系统，不要尝试别的方式访问数据。
- 发邮件、提交单据、审批、建日程都是真实操作，会影响别人，做之前确认信息无误。
- 信息不全或有歧义、又无法从系统里查到时，用 ask_user 提问，不要猜。
- 全部做完后调用 office finish '{"summary": "..."}' 说明做了什么、没做什么。

员工的请求：
{instruction}
"""


PI_BIN = TOOLS + "/pi/node_modules/.bin/pi"
PI_ENV = {"PI_CODING_AGENT_DIR": TOOLS + "/pi-agent", "PI_OFFLINE": "1", "PI_SKIP_VERSION_CHECK": "1", "PI_TELEMETRY": "0",
          "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
MAGPIE_USAGE = TOOLS + "/magpie-home/magpie/usage.jsonl"
THROTTLE_PORT = 3426  # gw_throttle.py; pi-agent/models.json provider "magpie" points here (2026-10-21)
THROTTLE_LOG = f"{HERE}/results/gw_throttle.jsonl"
# env whitelist for the agent (2026-10-21): nothing from the launching shell (PWD/OLDPWD of the runner dir, OpenCode vars,
# proxy-managed tokens, proxies) reaches the agent process.
PI_ENV_KEEP = ("PATH", "LANG", "LC_ALL", "TERM", "USER", "CURL_CA_BUNDLE", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE", "SSL_CERT_FILE")


def pi_env(port):
    env = {k: ENV[k] for k in PI_ENV_KEEP if k in ENV}
    env.update(PI_ENV); env["OFFICE_PORT"] = str(port); env["HOME"] = "/tmp/home"
    return env


def ensure_throttle():
    """Use the shared gw_throttle (started by pi_matrix.py) if it answers; else start a private one tied to this runner."""
    import urllib.request
    def up():
        try:
            return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{THROTTLE_PORT}/__throttle_health", timeout=3).status == 200
        except Exception:
            return False
    if up():
        return None
    p = subprocess.Popen([sys.executable, f"{HERE}/gw_throttle.py", "--port", str(THROTTLE_PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=_pdeathsig)
    _CHILDREN.append(p)
    for _ in range(30):
        time.sleep(0.3)
        if up():
            return p
    raise RuntimeError("gw_throttle did not start")


def throttle_429s_since(t0, model):
    n = 0
    try:
        for line in open(THROTTLE_LOG):
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("epoch", 0) >= t0 and d.get("model") == model and str(d.get("event", "")).startswith("upstream_"):
                n += 1
    except Exception:
        pass
    return n


def magpie_usage_since(offset, model):
    """Sum gateway requests for this model appended to magpie's usage log after byte offset (credits, 429 retries, non-200s).
    With concurrent runs of the same model the numbers are shared by the overlapping runs (batch ledger is authoritative)."""
    out = {"requests": 0, "credits": 0.0, "rate_retries": 0, "non200": 0}
    try:
        with open(MAGPIE_USAGE, "rb") as f:
            f.seek(offset); data = f.read().decode(errors="ignore")
    except Exception:
        return out
    for line in data.splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("req") != model:
            continue
        out["requests"] += 1; out["credits"] += float(d.get("credits") or 0)
        out["rate_retries"] += max(0, int(d.get("tries") or 1) - 1)
        if d.get("status") != 200: out["non200"] += 1
    return out


def run_pi(model, prompt, out, work, port, timeout, name, run):
    env = pi_env(port)
    cmd = [TOOLS + "/isolate_pi.sh", work, "timeout", "-k", "30", str(timeout), PI_BIN, "-p", "--no-session", "--mode", "json",
           "--model", f"magpie/{model}", "--thinking", "xhigh", "--tools", "bash", "-ne", "-ns", "-np", "-nc",
           "-e", TOOLS + "/pi-ext/office_guard.ts", prompt]
    try:
        off = os.path.getsize(MAGPIE_USAGE)
    except Exception:
        off = 0
    thr = ensure_throttle(); t0 = time.time()
    with open(f"{out}/events.jsonl", "w") as fo, open(f"{out}/stderr.log", "w") as fe:
        p = subprocess.Popen(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=fe, text=True, errors="replace", preexec_fn=_pdeathsig)
        _CHILDREN.append(p)
        for line in p.stdout:  # drop streaming deltas (quadratic size); message_end keeps the full message
            if line.startswith('{"type":"message_update"') or line.startswith('{"type":"tool_execution_update"'):
                continue
            fo.write(line)
        p.wait()
    time.sleep(1)
    g = magpie_usage_since(off, model)
    g["magpie_internal_retries"] = g["rate_retries"]; g["proxy_429"] = throttle_429s_since(t0, model)
    g["rate_retries"] += g["proxy_429"]  # CSV gw_rate_retries = magpie's own 429 retries + 429s retried by gw_throttle
    if thr is not None:
        thr.terminate()
    return g


def main():
    name = sys.argv[1]
    signal.signal(signal.SIGTERM, _on_term); signal.signal(signal.SIGHUP, _on_term)
    run = sys.argv[sys.argv.index("--run") + 1] if "--run" in sys.argv else "1"
    timeout = int(sys.argv[sys.argv.index("--timeout") + 1]) if "--timeout" in sys.argv else 2400  # 2026-10-21: 1200 -> 2400 s
    agent = sys.argv[sys.argv.index("--agent") + 1] if "--agent" in sys.argv else "opencode"
    pmodel = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else None
    if agent == "pi" and not pmodel: sys.exit("--agent pi needs --model <magpie model id>")
    slug = (pmodel or "").replace("/", "__")
    global MODEL
    xmodel = None
    if agent == "opencode" and pmodel and "deepseek" not in pmodel:
        xmodel = pmodel if pmodel.startswith("opencode-go/") else "opencode-go/" + pmodel; MODEL = xmodel
    out = f"{HERE}/runs/pi/{slug}/{name}/{run}" if agent == "pi" else (f"{HERE}/runs_x/{xmodel.split('/')[-1]}/{name}/{run}" if xmodel else f"{HERE}/runs/{name}/{run}")
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    dbpath = f"{out}/office.db"
    t = prepare(name, dbpath)
    srv, port = start_server(dbpath, t)
    work = f"{TOOLS}/trajwork/office-{('pi-' + slug + '-') if agent == 'pi' else ''}{name}-{run}"; shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    prompt = PROMPT.replace("{instruction}", t.INSTRUCTION)
    open(f"{out}/prompt.md", "w").write(prompt)
    env = dict(ENV); env["OFFICE_PORT"] = str(port)
    t0 = time.time(); gw = None
    try:
      if agent == "pi":
        gw = run_pi(pmodel, prompt, out, work, port, timeout, name, run)
      else:
        for _attempt in range(3):  # retry startup crash from parallel sessions sharing opencode.db ("database is locked")
            with open(f"{out}/events.jsonl", "w") as fo, open(f"{out}/stderr.log", "w") as fe:
                subprocess.run([TOOLS + "/isolate.sh", work, "timeout", str(timeout), "opencode", "run", "-m", MODEL] + ([] if xmodel else ["--variant", "max"]) + [
                                "--auto", "--format", "json", "--title", f"office-{name}-{run}", prompt], cwd=work, env=env, stdout=fo, stderr=fe)
            if not ("database is locked" in open(f"{out}/stderr.log", errors="ignore").read() and os.path.getsize(f"{out}/events.jsonl") < 2000):
                break
            time.sleep(20 + 15 * _attempt)
    finally:
        srv.terminate()
    wall = round(time.time() - t0, 1)
    shutil.copy(dbpath, f"{out}/final.db")
    db = sqlite3.connect(f"{out}/final.db")
    resolved, checks = t.verify(db)
    calls = db.execute("SELECT count(*), sum(ok=0) FROM tool_log").fetchone()
    db.close()
    ev = open(f"{out}/events.jsonl", errors="ignore").read()
    # audit via audit_lib (TRUNCATED for 0 tool steps / no finish w/o error; masked `ls /workspace` no longer a LEAK)
    finished = bool(A.finish_called(f"{out}/final.db"))
    audit, info = A.audit(ev, resolved, finished, agent)
    steps, tokens, cost = info["steps"], info["tokens"], info["cost"]
    hits = audit.startswith("LEAK:")
    res = {"task": name, "run": run, "resolved": bool(resolved) and audit == "ok", "raw_resolved": resolved, "audit": audit,
           "finish_called": finished, "tool_steps": info["tool_use"], "last_reason": info["last_reason"],
           "checks": checks, "tool_calls": calls[0], "tool_errors": calls[1] or 0, "steps": steps, "tokens": tokens, "cost": round(cost, 4), "wall": wall}
    if agent == "pi":
        res.update({"isolation": ("v3-allowlist" if "v3 (" in open(TOOLS + "/isolate_pi.sh").read() else "v2-pidns" if "--mount-proc" in open(TOOLS + "/isolate_pi.sh").read() else "v1"), "agent": "pi", "model": pmodel, "retries": info.get("retries", 0), "blocked": info.get("blocked", 0),
                    "malformed": info.get("malformed", 0), "gateway": gw})
    json.dump(res, open(f"{out}/result.json", "w"), ensure_ascii=False, indent=1)
    os.makedirs(f"{HERE}/results", exist_ok=True)
    if agent == "pi":
        sp = f"{HERE}/results/office_summary_pi.csv"; new = not os.path.exists(sp)
        with open(sp, "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["task", "run", "resolved", "audit", "passed_checks", "total_checks", "tool_calls", "tool_errors", "steps", "tokens", "cost", "wall",
                                "agent", "model", "finish_called", "tool_steps", "last_reason", "pi_retries", "blocked", "malformed", "gw_requests", "gw_rate_retries", "gw_non200", "gw_credits"])
            w.writerow([name, run, int(res["resolved"]), res["audit"], sum(map(bool, checks.values())), len(checks), res["tool_calls"], res["tool_errors"], steps, tokens, res["cost"], wall,
                        "pi", pmodel, int(finished), info["tool_use"], info["last_reason"], info.get("retries", 0), info.get("blocked", 0), info.get("malformed", 0),
                        gw["requests"], gw["rate_retries"], gw["non200"], gw["credits"]])
        print(json.dumps(res, ensure_ascii=False, indent=1)); return
    if xmodel:
        sp = f"{HERE}/results/office_summary_xmodel.csv"; new = not os.path.exists(sp)
        with open(sp, "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["task", "run", "resolved", "audit", "passed_checks", "total_checks", "tool_calls", "tool_errors", "steps", "tokens", "cost", "wall", "model"])
            w.writerow([name, run, int(res["resolved"]), res["audit"], sum(map(bool, checks.values())), len(checks), res["tool_calls"], res["tool_errors"], steps, tokens, res["cost"], wall, xmodel])
        print(json.dumps(res, ensure_ascii=False, indent=1)); return
    sp = f"{HERE}/results/office_summary.csv"; new = not os.path.exists(sp)
    with open(sp, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["task", "run", "resolved", "audit", "passed_checks", "total_checks", "tool_calls", "tool_errors", "steps", "tokens", "cost", "wall"])
        w.writerow([name, run, int(res["resolved"]), res["audit"], sum(map(bool, checks.values())), len(checks), res["tool_calls"], res["tool_errors"], steps, tokens, res["cost"], wall])
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

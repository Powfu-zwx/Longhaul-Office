#!/usr/bin/env python3
"""Run ONE office task against an OpenAI-compatible endpoint (vLLM / swift deploy) with the SAME format as the SFT data:
system=common.SYSTEM, user=run_office_task.PROMPT(instruction), one `bash` tool, tool output via common.fmt_output.
Reproduces run_office_task.py's environment (seed.py -> task.setup -> server.py) and scoring (task.verify) without
OpenCode / isolate.sh, so it runs on a ModelScope notebook. 2026-10-21.

usage: python3 eval/agent_loop.py <task> --base-url http://127.0.0.1:8000/v1 --model qwen3-8b [--run 1] [--out DIR]
         [--temperature 0.7] [--max-turns 80] [--max-context 32768] [--timeout 2400] [--keep-hint] [--thinking]
writes DIR/<model>/<task>/<run>/{prompt.md, transcript.jsonl, final.db, result.json}; prints result.json
"""
import argparse, importlib.util, json, os, re, shutil, signal, sqlite3, subprocess, sys, tempfile, time, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(HERE)
sys.path.insert(0, RL)
from common import SYSTEM, TOOLS, fmt_output, strip_hint, BLOCKED_MSG  # noqa: E402

ENVD = os.environ.get("OFFICE_ENV", os.path.join(RL, "office_env"))
# identical to run_office_task.PROMPT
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
# No mount isolation on the notebook: block commands that reach for the environment's internals (same intent as
# audit_lib.FORBIDDEN). A blocked command gets the same message the training data shows for OpenCode permission denials.
FORBID_CMD = re.compile(r"office_env|eval_runs|/mnt/workspace|server\.py|seed\.py|schema\.sql|\.db\b|sqlite|verify\(|/tasks/|tasks/t0|"
                        r"longhaul-prep|\bcurl\b|\bwget\b|https?://|/proc/\d+")
FORBID_OUT = ["def verify(", "def setup(", "INSERT INTO", "CREATE TABLE"]


def load_task(name):
    p = f"{ENVD}/tasks/{name}.py"
    spec = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def prepare(name, dbpath):
    subprocess.run([sys.executable, f"{ENVD}/seed.py", dbpath], check=True, capture_output=True)
    t = load_task(name); db = sqlite3.connect(dbpath); t.setup(db); db.execute("UPDATE company SET today=?", (t.NOW[:10],)); db.commit(); db.close()
    return t


def start_server(dbpath, t):
    p = subprocess.Popen([sys.executable, f"{ENVD}/server.py", dbpath, "0", str(t.ACTOR), t.NOW], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    return p, int(p.stdout.readline().strip())


def chat(base_url, payload, timeout=600, retries=3):
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last = None
    for i in range(retries):
        try:
            return json.loads(opener.open(req, timeout=timeout).read())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="ignore")
            if e.code == 400 and ("maximum context" in body or "max_model_len" in body or "too long" in body or "context length" in body):
                return {"_context_overflow": body[:300]}
            last = f"HTTP {e.code}: {body[:300]}"
        except Exception as e:
            last = repr(e)
        time.sleep(5 * (i + 1))
    raise RuntimeError(last)


TC_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def parse_calls(msg):
    """tool_calls from the server's parser; fall back to raw <tool_call> blocks in content (parser off / partial failure)."""
    calls, malformed = [], 0
    for tc in msg.get("tool_calls") or []:
        try:
            a = tc["function"]["arguments"]; a = json.loads(a) if isinstance(a, str) else a
            calls.append((tc.get("id") or "call_" + uuid.uuid4().hex[:8], tc["function"]["name"], a))
        except Exception:
            malformed += 1
    content = msg.get("content") or ""
    if not calls and "<tool_call>" in content:
        for m in TC_RE.finditer(content):
            try:
                o = json.loads(m.group(1)); calls.append(("call_" + uuid.uuid4().hex[:8], o["name"], o.get("arguments") or {}))
            except Exception:
                malformed += 1
        content = TC_RE.sub("", content).strip()
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
    return content, calls, malformed


def run_bash(cmd, work, port, timeout=120):
    if FORBID_CMD.search(cmd):
        return BLOCKED_MSG, True
    env = {"PATH": f"{ENVD}/bin:/usr/local/bin:/usr/bin:/bin", "OFFICE_PORT": str(port), "HOME": work, "LANG": "C.UTF-8", "TMPDIR": work,
           "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
    try:
        p = subprocess.run(["bash", "-c", cmd], cwd=work, env=env, capture_output=True, text=True, errors="replace", timeout=timeout)
        return (p.stdout or "") + (p.stderr or ""), False
    except subprocess.TimeoutExpired:
        return f"错误：命令超时（{timeout}s）", False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task"); ap.add_argument("--run", default="1")
    ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1"))
    ap.add_argument("--model", required=True, help="served model name (base) or LoRA module name")
    ap.add_argument("--out", default=os.environ.get("EVAL_OUT", "/mnt/workspace/eval_runs"))
    ap.add_argument("--temperature", type=float, default=0.7); ap.add_argument("--top-p", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=4096); ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--max-context", type=int, default=32768); ap.add_argument("--timeout", type=int, default=2400)
    ap.add_argument("--keep-hint", action="store_true", help="keep the harness hint (for *_harness tasks: upper-bound reference)")
    ap.add_argument("--thinking", action="store_true", help="enable Qwen3 thinking (default off = training format)")
    ap.add_argument("--tag", default=None, help="results subdir name (default = --model)")
    a = ap.parse_args()

    out = os.path.join(a.out, (a.tag or a.model).replace("/", "__"), a.task, str(a.run))
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    dbpath = f"{out}/office.db"
    t = prepare(a.task, dbpath)
    srv, port = start_server(dbpath, t)
    work = tempfile.mkdtemp(prefix="agent-")
    instr = t.INSTRUCTION if a.keep_hint else strip_hint(t.INSTRUCTION)
    prompt = PROMPT.replace("{instruction}", instr)
    open(f"{out}/prompt.md", "w").write(prompt)
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    stats = {"turns": 0, "tool_calls": 0, "blocked": 0, "malformed": 0, "prompt_tokens": 0, "completion_tokens": 0, "max_prompt_tokens": 0}
    end, t0 = "max_turns", time.time()
    tr = open(f"{out}/transcript.jsonl", "w")
    try:
        for turn in range(a.max_turns):
            if time.time() - t0 > a.timeout:
                end = "timeout"; break
            payload = {"model": a.model, "messages": msgs, "tools": TOOLS, "tool_choice": "auto", "temperature": a.temperature,
                       "top_p": a.top_p, "max_tokens": a.max_tokens, "top_k": 20,
                       "chat_template_kwargs": {"enable_thinking": bool(a.thinking)}}
            r = chat(a.base_url, payload)
            if "_context_overflow" in r:
                end = "context_overflow"; break
            u = r.get("usage") or {}
            stats["prompt_tokens"] += u.get("prompt_tokens", 0); stats["completion_tokens"] += u.get("completion_tokens", 0)
            stats["max_prompt_tokens"] = max(stats["max_prompt_tokens"], u.get("prompt_tokens", 0))
            ch = r["choices"][0]; msg = ch["message"]; stats["turns"] += 1
            content, calls, bad = parse_calls(msg); stats["malformed"] += bad
            if not calls:
                msgs.append({"role": "assistant", "content": content}); tr.write(json.dumps(msgs[-1], ensure_ascii=False) + "\n")
                if bad and stats["malformed"] <= 3:  # give the model a chance to re-emit a well-formed call
                    msgs.append({"role": "user", "content": "（系统提示）上一条工具调用格式不正确，无法执行。请重新发出正确的工具调用。"}); continue
                end = "stop" if ch.get("finish_reason") != "length" else "length"; break
            am = {"role": "assistant", "content": content,
                  "tool_calls": [{"id": cid, "type": "function", "function": {"name": n, "arguments": json.dumps(args, ensure_ascii=False)}} for cid, n, args in calls]}
            msgs.append(am); tr.write(json.dumps(am, ensure_ascii=False) + "\n")
            for cid, n, args in calls:
                stats["tool_calls"] += 1
                if n != "bash" or not isinstance(args, dict) or not str(args.get("command", "")).strip():
                    o = f"错误：未知工具或缺少 command 参数（只有 bash 工具，参数为 command）。"
                else:
                    raw, blocked = run_bash(str(args["command"]), work, port); stats["blocked"] += blocked
                    o = raw if blocked else fmt_output(raw)
                tm = {"role": "tool", "tool_call_id": cid, "content": o}; msgs.append(tm); tr.write(json.dumps(tm, ensure_ascii=False) + "\n")
            if stats["max_prompt_tokens"] > a.max_context - a.max_tokens:
                end = "context_overflow"; break
    except Exception as e:
        end = f"error:{type(e).__name__}:{str(e)[:200]}"
    finally:
        srv.terminate(); tr.close(); shutil.rmtree(work, ignore_errors=True)
    wall = round(time.time() - t0, 1)
    shutil.copy(dbpath, f"{out}/final.db")
    db = sqlite3.connect(f"{out}/final.db")
    resolved, checks = t.verify(db)
    calls_db = db.execute("SELECT count(*), sum(ok=0) FROM tool_log").fetchone()
    finished = db.execute("SELECT count(*) FROM tool_log WHERE tool='finish' AND ok=1").fetchone()[0] > 0
    db.close()
    blob = open(f"{out}/transcript.jsonl").read()
    leak = [f for f in FORBID_OUT if f in blob]
    audit = ("LEAK:" + ",".join(leak)) if leak else ("INFRA_ERROR" if end.startswith("error") else
             "ok" if finished else ("TRUNCATED:" + end if end != "stop" else "TRUNCATED:no_finish"))
    res = {"task": a.task, "run": a.run, "model": a.model, "tag": a.tag or a.model, "hint": a.keep_hint, "thinking": a.thinking,
           "resolved": bool(resolved) and audit == "ok", "raw_resolved": bool(resolved), "audit": audit, "end": end,
           "finish_called": finished, "checks": checks, "office_calls": calls_db[0], "office_errors": calls_db[1] or 0, "wall": wall, **stats}
    json.dump(res, open(f"{out}/result.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()

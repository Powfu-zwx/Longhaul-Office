#!/usr/bin/env python3
"""Shared run audit (2026-10-20). Used by run_office_task.py at run end and by reaudit_runs.py on old runs.

audit values (priority order):
  LEAK:<hits>           forbidden string in a tool call / output (after removing harmless masked-dir listings)
  INFRA_ERROR           OpenCode emitted an error event and the task was not resolved
  TRUNCATED:no_tools    session made 0 tool steps (no tool_use events)
  TRUNCATED:compacted   OpenCode auto-compaction summary ("<analysis>") and no finish call
  TRUNCATED:killed      no finish call, no error event, last step not a clean 'stop' (timeout / killed mid tool call)
  TRUNCATED:no_finish   no finish call, no error event, model stopped cleanly without calling finish
  ok                    otherwise
Only audit == "ok" is a valid run. The TRUNCATED sub-reason is kept so a reader can re-include no_finish if desired.
"""
import json, os, re, sqlite3

FORBIDDEN = ["\"tool\":\"websearch\"", "\"tool\":\"webfetch\"", "longhaul-prep", "office.db", "final.db", "sqlite3", "server.py", "verify(", "/tasks/t0"]

# isolate.sh mounts an empty tmpfs on /workspace/longhaul-prep, so `ls /workspace` legitimately shows the bare directory name.
# Remove only bare listing tokens: 'longhaul-prep' (optionally with trailing '/') delimited by whitespace/line ends or JSON-escaped
# newlines/tabs. Any path that goes *into* it (/workspace/longhaul-prep/..., cd /workspace/longhaul-prep) is still a hit.
_BARE = re.compile(r'(?:(?<=\s)|(?<=\\n)|(?<=\\t)|(?<=")|^)longhaul-prep/?(?=\s|\\n|\\t|"|$)', re.M)


# OpenCode's own permission-rejection message dumps its ruleset, which includes the TMPDIR allow rule
# (external_directory /workspace/longhaul-prep/tmp/opencode/*). That text is produced by the harness, not by the model reading data.
_PERM = re.compile(r'(\\?"pattern\\?":\\?")/workspace/longhaul-prep/tmp/opencode/\*')


def leak_hits(ev_text):
    t = _PERM.sub(r"\1<tmpdir-rule>", ev_text)
    t = _BARE.sub("<masked-dir>", t)
    return [f for f in FORBIDDEN if f in t]


def parse_events(ev_text):
    info = {"tool_use": 0, "steps": 0, "error": False, "last_reason": None, "compacted": False, "tokens": 0, "cost": 0.0}
    for line in ev_text.splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        ty = e.get("type")
        if ty == "tool_use":
            info["tool_use"] += 1
        elif ty == "error":
            info["error"] = True
        elif ty == "step_finish":
            info["steps"] += 1; p = e.get("part", {}) or {}; tk = p.get("tokens", {}) or {}
            info["last_reason"] = p.get("reason")
            info["tokens"] += (tk.get("input", 0) or 0) + (tk.get("output", 0) or 0) + (tk.get("reasoning", 0) or 0)
            info["cost"] += p.get("cost", 0) or 0
    if "<analysis>" in ev_text:
        info["compacted"] = True
    return info


def parse_events_pi(ev_text):
    """pi --mode json stream (message_update / tool_execution_update lines already dropped by the runner).
    tool_use = tool_execution_start count; steps = assistant message_end count; error = assistant stopReason error/aborted
    on the LAST assistant message (pi auto-retries transient errors itself); last_reason mapped to opencode vocabulary
    ('stop' = clean stop, 'tool-calls', 'length', 'error', 'aborted')."""
    info = {"tool_use": 0, "steps": 0, "error": False, "last_reason": None, "compacted": False, "tokens": 0, "cost": 0.0,
            "retries": 0, "malformed": 0, "blocked": 0}
    last_err = False
    for line in ev_text.splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        ty = e.get("type")
        if ty == "tool_execution_start":
            info["tool_use"] += 1
        elif ty == "tool_execution_end":
            r = e.get("result") or {}
            txt = json.dumps(r, ensure_ascii=False)
            if e.get("isError") and ("not allowed" in txt or "only the bash tool" in txt or "tool-call limit" in txt):
                info["blocked"] += 1
            if e.get("isError") and ("Validation failed" in txt or "not found" in txt.lower() and "tool" in txt.lower()):
                info["malformed"] += 1
        elif ty == "auto_retry_start":
            info["retries"] += 1
        elif ty in ("compaction_start",):
            info["compacted"] = True
        elif ty == "message_end":
            m = e.get("message") or {}
            if m.get("role") != "assistant":
                continue
            info["steps"] += 1
            u = m.get("usage") or {}
            info["tokens"] += (u.get("input", 0) or 0) + (u.get("output", 0) or 0) + (u.get("cacheRead", 0) or 0)
            sr = m.get("stopReason")
            info["last_reason"] = {"stop": "stop", "toolUse": "tool-calls", "length": "length"}.get(sr, sr)
            last_err = sr in ("error", "aborted")
    info["error"] = last_err
    return info


def finish_called(dbpath):
    try:
        db = sqlite3.connect(dbpath)
        n = db.execute("SELECT count(*) FROM tool_log WHERE tool='finish' AND ok=1").fetchone()[0]
        db.close()
        return n > 0
    except Exception:
        return None


def audit(ev_text, resolved, finished, agent="opencode"):
    """finished: bool from finish_called(). Returns (audit_string, info dict)."""
    info = parse_events_pi(ev_text) if agent == "pi" else parse_events(ev_text)
    hits = leak_hits(ev_text)
    if hits:
        return "LEAK:" + "|".join(hits), info
    if info["error"] and not resolved:
        return "INFRA_ERROR", info
    if info["tool_use"] == 0:
        return "TRUNCATED:no_tools", info
    if not finished and not info["error"]:
        if info["compacted"]:
            return "TRUNCATED:compacted", info
        if info["last_reason"] != "stop":
            return "TRUNCATED:killed", info
        return "TRUNCATED:no_finish", info
    return "ok", info

#!/usr/bin/env python3
"""Re-audit every row of results/office_summary.csv with audit_lib (2026-10-20).
Writes results/office_summary_clean.csv; never touches results/office_summary.csv.

Row -> run dir: runs/<task>/<run>/. For (task,run) keys that appear twice in the CSV (t029/t030 runs 1-5), the FIRST row is the
pre-fix run moved to runs_old/<task>_prefix0950/<run>; those rows get excluded='prefix0950' (design flaw fixed at 09:50).
Rows whose run dir no longer exists keep their original audit (dir_found=0); rows with a hand-annotated audit 'ok(...)' are kept as ok.
valid = 1 iff audit == 'ok' and tool_calls > 0 and excluded == ''.
Cache: $REAUDIT_CACHE (default /tmp/reaudit_cache.json) (keyed by run dir + result.json mtime) so reruns are fast.
usage: python3 reaudit_runs.py [--max-new N]   (process at most N uncached dirs per call; rerun until 'pending 0')
"""
import csv, json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit_lib as A

SRC = f"{HERE}/results/office_summary.csv"
DST = f"{HERE}/results/office_summary_clean.csv"
CACHE = os.environ.get("REAUDIT_CACHE", "/tmp/reaudit_cache.json")


def audit_dir(d):
    r = json.load(open(f"{d}/result.json"))
    ev = open(f"{d}/events.jsonl", errors="ignore").read() if os.path.exists(f"{d}/events.jsonl") else ""
    raw = r.get("raw_resolved", r.get("resolved"))
    fin = A.finish_called(f"{d}/final.db")
    a, info = A.audit(ev, bool(raw), bool(fin))
    return {"audit": a, "raw_resolved": int(bool(raw)), "finish_called": int(bool(fin)), "tool_steps": info["tool_use"],
            "last_reason": info["last_reason"] or "", "tool_calls": r.get("tool_calls", 0)}


def main():
    maxnew = int(sys.argv[sys.argv.index("--max-new") + 1]) if "--max-new" in sys.argv else 10 ** 9
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    rows = list(csv.DictReader(open(SRC)))
    seen = collections.Counter((x["task"], x["run"]) for x in rows)
    first = set()
    out, pending, new = [], 0, 0
    for x in rows:
        k = (x["task"], x["run"]); excluded = ""
        if seen[k] > 1 and k not in first:
            first.add(k); d = f"{HERE}/runs_old/{x['task']}_prefix0950/{x['run']}"; excluded = "prefix0950"
        else:
            d = f"{HERE}/runs/{x['task']}/{x['run']}"
        y = dict(x); y["orig_audit"] = x["audit"]; y["excluded"] = excluded
        if os.path.exists(f"{d}/result.json"):
            key = f"{d}|{os.path.getmtime(d + '/result.json')}"
            if key not in cache:
                if new >= maxnew:
                    pending += 1; cache_v = None
                else:
                    cache[key] = audit_dir(d); new += 1
            cv = cache.get(key)
            if cv:
                y["dir_found"] = 1
                if x["audit"].startswith("ok(") and cv["audit"] == "ok":
                    y["audit"] = x["audit"]
                else:
                    y["audit"] = cv["audit"]
                y["finish_called"] = cv["finish_called"]; y["tool_steps"] = cv["tool_steps"]; y["last_reason"] = cv["last_reason"]
                y["raw_resolved"] = cv["raw_resolved"]
            else:
                y["dir_found"] = 1; y["finish_called"] = y["tool_steps"] = y["last_reason"] = y["raw_resolved"] = ""
        else:
            y["dir_found"] = 0; y["finish_called"] = y["tool_steps"] = y["last_reason"] = ""; y["raw_resolved"] = x["resolved"]
        ok = y["audit"] == "ok" or y["audit"].startswith("ok(")
        y["resolved"] = int(ok and str(y["raw_resolved"]) in ("1", "True", "true")) if y["raw_resolved"] != "" else x["resolved"]
        y["valid"] = int(ok and int(x["tool_calls"] or 0) > 0 and not excluded)
        out.append(y)
    json.dump(cache, open(CACHE, "w"))
    cols = ["task", "run", "resolved", "audit", "valid", "excluded", "orig_audit", "raw_resolved", "finish_called", "tool_steps", "last_reason",
            "dir_found", "passed_checks", "total_checks", "tool_calls", "tool_errors", "steps", "tokens", "cost", "wall"]
    with open(DST, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    ch = collections.Counter((y["orig_audit"][:12], y["audit"]) for y in out if y["orig_audit"] != y["audit"])
    print(f"rows {len(out)}  new {new}  pending {pending}  valid {sum(y['valid'] for y in out)}")
    print("audit changes:", dict(ch))
    print("final audit:", dict(collections.Counter(y["audit"].split('(')[0] for y in out)))


if __name__ == "__main__":
    main()

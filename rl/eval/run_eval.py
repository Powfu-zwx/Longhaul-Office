#!/usr/bin/env python3
"""Run eval suites (eval/suites.json) against an OpenAI-compatible endpoint, resumable, then report. 2026-10-21.
  python3 eval/run_eval.py --suite baseline_normal --model qwen3-8b --tag base --n 1 --concurrency 3
  python3 eval/run_eval.py --suite main --model office-lora --tag lora --n 3
  python3 eval/run_eval.py --suite heldout_harness_hint --model qwen3-8b --tag base_hint --n 3 --keep-hint
  python3 eval/run_eval.py --report base,lora            # side-by-side table only (no runs)
Existing result.json files are skipped, so a run interrupted by the 10h session limit just continues.
Results: $EVAL_OUT (default /mnt/workspace/eval_runs)/<tag>/<task>/<run>/result.json ; report -> $EVAL_OUT/report_<tags>.md"""
import argparse, collections, concurrent.futures as cf, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(HERE)
OUT = os.environ.get("EVAL_OUT", "/mnt/workspace/eval_runs")
SUITES = json.load(open(f"{HERE}/suites.json"))
REF = os.path.join(RL, "office_env", "reference_pass_rates.json")


def expand(names):
    tasks, groups = [], collections.OrderedDict()
    for n in names.split(","):
        sub = SUITES[n]
        if sub and sub[0] in SUITES:  # meta-suite
            for s in sub:
                groups[s] = SUITES[s]
        else:
            groups[n] = sub
    for g, ts in groups.items():
        for t in ts:
            if t not in tasks: tasks.append(t)
    return tasks, groups


def one(task, run, a):
    res = f"{OUT}/{a.tag}/{task}/{run}/result.json"
    if os.path.exists(res):
        return json.load(open(res))
    cmd = [sys.executable, f"{HERE}/agent_loop.py", task, "--run", str(run), "--model", a.model, "--tag", a.tag, "--base-url", a.base_url,
           "--out", OUT, "--max-context", str(a.max_context), "--temperature", str(a.temperature)]
    if a.keep_hint: cmd.append("--keep-hint")
    if a.thinking: cmd.append("--thinking")
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {"task": task, "run": run, "resolved": False, "audit": "RUNNER_ERROR", "err": p.stderr[-500:]}


def load_tag(tag):
    d = collections.defaultdict(list)
    base = f"{OUT}/{tag}"
    if not os.path.isdir(base): return d
    for t in sorted(os.listdir(base)):
        for r in sorted(os.listdir(f"{base}/{t}")):
            p = f"{base}/{t}/{r}/result.json"
            if os.path.exists(p): d[t].append(json.load(open(p)))
    return d


def report(tags, groups=None):
    ref = json.load(open(REF)) if os.path.exists(REF) else {}
    data = {t: load_tag(t) for t in tags}
    if groups is None:
        groups = collections.OrderedDict((g, SUITES[g]) for g in SUITES["main"] + ["baseline_normal", "heldout_harness_hint"])
    lines = [f"# Office eval: {' vs '.join(tags)}", "", "pass = resolved & audit ok; ref = deepseek-v4.1-flash/OpenCode benchmark rate (different harness, context only)", ""]
    for g, ts in groups.items():
        if not any(data[tag].get(t) for tag in tags for t in ts): continue
        lines += [f"## {g}", "", "| task | ref | " + " | ".join(tags) + " |", "|---|---|" + "---|" * len(tags)]
        tot = {tag: [0, 0] for tag in tags}
        for t in ts:
            cells = []
            for tag in tags:
                rs = data[tag].get(t, []); p = sum(bool(r.get("resolved")) for r in rs)
                tot[tag][0] += p; tot[tag][1] += len(rs)
                fails = collections.Counter(("wrong" if r.get("audit") == "ok" else r.get("audit")) for r in rs if not r.get("resolved"))
                cells.append(f"{p}/{len(rs)}" + (f" ({', '.join(f'{k}×{v}' for k, v in fails.items())})" if fails else ""))
            rf = ref.get(t); rs_ref = f"{rf['pass']}/{rf['n']}" if rf else "-"
            lines.append(f"| {t} | {rs_ref} | " + " | ".join(cells) + " |")
        lines.append("| **total** | | " + " | ".join(f"**{p}/{n}**" + (f" ({100 * p / n:.0f}%)" if n else "") for p, n in tot.values()) + " |")
        lines.append("")
    md = "\n".join(lines)
    path = f"{OUT}/report_{'_vs_'.join(tags)}.md"; open(path, "w").write(md); print(md); print("->", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite"); ap.add_argument("--model"); ap.add_argument("--tag")
    ap.add_argument("--n", type=int, default=3); ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1"))
    ap.add_argument("--max-context", type=int, default=32768); ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--keep-hint", action="store_true"); ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--report", help="comma-separated tags; only print the comparison report")
    a = ap.parse_args()
    if a.report:
        report(a.report.split(",")); return
    tasks, groups = expand(a.suite)
    jobs = [(t, r) for r in range(1, a.n + 1) for t in tasks]
    print(f"{len(jobs)} runs ({len(tasks)} tasks x {a.n}) -> {OUT}/{a.tag}", flush=True)
    with cf.ThreadPoolExecutor(a.concurrency) as ex:
        futs = {ex.submit(one, t, r, a): (t, r) for t, r in jobs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            r = f.result(); t, run = futs[f]
            print(f"[{i}/{len(jobs)}] {t}#{run}: resolved={r.get('resolved')} audit={r.get('audit')} turns={r.get('turns')} "
                  f"max_ctx={r.get('max_prompt_tokens')} wall={r.get('wall')}", flush=True)
    report([a.tag], groups)


if __name__ == "__main__":
    main()

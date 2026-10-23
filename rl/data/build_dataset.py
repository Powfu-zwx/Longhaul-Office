#!/usr/bin/env python3
"""Build multi-turn tool-calling SFT data for Qwen3-8B LoRA from the office benchmark runs (2026-10-21).

Reads (read-only) <repo>/office/{runs,runs_x}/.../{prompt.md,events.jsonl,result.json}
and results/office_summary.csv. Writes everything under rl/data/out/.

Selection
  * a run is usable only if result.json says resolved=true and audit=="ok" (for runs/ also cross-checked with
    the LAST matching row in office_summary.csv) and it used only bash/todowrite tools.
  * harness runs: the "工作方法（务必遵守）…" hint is removed from the user prompt and the few assistant
    references to it are scrubbed, so only the behaviour (re-reading before finishing) remains.
  * plus passing notified / normal runs (and, by default, a few passing *silent* runs, where the model re-read
    on its own) so the model does not learn "always re-read" from one kind of task. Caps per task, seeded.
  * split by FAMILY (base scenario): held-out families never appear in train/val.

Outputs (rl/data/out/)
  train.swift.jsonl / val.swift.jsonl / heldout.swift.jsonl   ms-swift agent format (tools + tool_call/tool_response)
  train.openai.jsonl / val.openai.jsonl / heldout.openai.jsonl OpenAI messages (assistant.tool_calls + role tool) for TRL/HF
  manifest.csv     one row per trajectory: split, family, kind, task, run, model, n_turns, n_tokens, over_* flags
  split.json       family split + per-split/kind/family counts + length stats
  stats.md         human-readable summary
usage: python3 data/build_dataset.py [--heldout attendance,contract,asset_onboarding,manager_approvals]
          [--normal-cap 6] [--notified-cap 12] [--silent-cap 3] [--other-ratio 1.5] [--no-silent] [--no-xmodel]
          [--val-frac 0.1] [--seed 0] [--tokenizer rl/tokenizer/Qwen3-8B]
"""
import argparse, collections, csv, glob, json, os, random, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
RL = os.path.dirname(HERE)
sys.path.insert(0, RL)
from common import SYSTEM, TOOLS, fmt_output, strip_hint, scrub, family, kind, dumps  # noqa: E402

OFFICE = os.environ.get("OFFICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "office"))
OUT = os.path.join(HERE, "out")
DEFAULT_HELDOUT = "attendance,contract,asset_onboarding,manager_approvals"


def csv_ok():
    """(task, run) -> passed per the LAST row in office_summary.csv (runs/ only; reruns overwrite the dir)."""
    d = {}
    for r in csv.DictReader(open(f"{OFFICE}/results/office_summary.csv")):
        d[(r["task"], r["run"])] = r["resolved"] == "1" and r["audit"] == "ok"
    return d


def render_todos(inp):
    todos = (inp or {}).get("todos") or []
    mark = {"completed": "✓", "in_progress": "→", "pending": " ", "cancelled": "✗"}
    lines = [f"[{mark.get(t.get('status'), ' ')}] {t.get('content', '')}" for t in todos]
    return ("计划：\n" + "\n".join(lines)) if lines else ""


def parse_run(d, is_harness):
    """events.jsonl -> OpenAI-style messages (without system/user). Returns (messages, problem or None)."""
    order, msgs = [], {}
    for line in open(f"{d}/events.jsonl", errors="ignore"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        p = e.get("part") or {}
        mid = p.get("messageID")
        if e.get("type") not in ("tool_use", "text") or not mid:
            continue
        if mid not in msgs:
            msgs[mid] = {"text": [], "calls": []}; order.append(mid)
        if e["type"] == "text":
            if (p.get("text") or "").strip():
                msgs[mid]["text"].append(p["text"].strip())
        else:
            tool = p.get("tool"); st = p.get("state") or {}
            if tool == "todowrite":
                t = render_todos(st.get("input"))
                if t: msgs[mid]["text"].append(t)
            elif tool == "bash":
                cmd = (st.get("input") or {}).get("command")
                if not cmd:
                    return None, "bash_without_command"
                err = st.get("error") if st.get("status") != "completed" else None
                if err and "prevents you from using this specific tool call" in str(err):
                    out = "错误：该命令被禁止（只能通过 office 命令访问公司系统）。"
                else:
                    out = fmt_output(st.get("output"), err)
                msgs[mid]["calls"].append((cmd, out))
            else:
                return None, f"tool:{tool}"
    out, carry = [], []
    for i, mid in enumerate(order):
        m = msgs[mid]
        text = "\n\n".join(carry + m["text"]); carry = []
        if is_harness:
            text = scrub(text)
        if not m["calls"]:
            if i == len(order) - 1:
                if text: out.append({"role": "assistant", "content": text})
            else:
                carry = [text] if text else []  # plan-only step: fold into the next assistant turn
            continue
        tcs = []
        for k, (cmd, _) in enumerate(m["calls"]):
            c = scrub(cmd) if is_harness else cmd
            tcs.append({"id": f"call_{len(out)}_{k}", "type": "function",
                        "function": {"name": "bash", "arguments": dumps({"command": c})}})
        out.append({"role": "assistant", "content": text, "tool_calls": tcs})
        for k, (_, o) in enumerate(m["calls"]):
            out.append({"role": "tool", "tool_call_id": tcs[k]["id"], "content": o})
    if not out:
        return None, "empty"
    if out[-1]["role"] != "assistant" or out[-1].get("tool_calls"):
        out.append({"role": "assistant", "content": "任务已完成，详见上面的 finish 总结。"})  # loop end marker
    return out, None


def to_swift(rec):
    """OpenAI messages -> ms-swift agent format (works on ms-swift 3.x and 4.x)."""
    ms = []
    for m in rec["messages"]:
        if m["role"] == "assistant" and m.get("tool_calls"):
            if m.get("content"):
                ms.append({"role": "assistant", "content": m["content"]})
            for tc in m["tool_calls"]:
                ms.append({"role": "tool_call", "content": dumps({"name": tc["function"]["name"],
                                                                   "arguments": json.loads(tc["function"]["arguments"])})})
        elif m["role"] == "tool":
            ms.append({"role": "tool_response", "content": m["content"]})
        else:
            ms.append({"role": m["role"], "content": m["content"]})
    return {"tools": dumps(TOOLS), "messages": ms}


def collect(args):
    okmap = csv_ok()
    recs, skipped = [], collections.Counter()
    # parsed-run cache (run dirs are immutable once result.json exists): lets a slow JuiceFS scan finish over several calls
    cache_p = os.path.join(HERE, "cache", "parsed.jsonl"); os.makedirs(os.path.dirname(cache_p), exist_ok=True)
    cache = {}
    if os.path.exists(cache_p) and not args.no_cache:
        for l in open(cache_p):
            try:
                c = json.loads(l); cache[c["path"]] = c
            except Exception:
                pass
    cf = open(cache_p, "a"); t_start = time.time(); complete = True
    # candidates from the summary CSVs (last row per run wins), then confirmed against each run's result.json.
    # (listing every run dir on JuiceFS is slow while the pipeline is writing)
    dirs = [("opencode-go/deepseek-v4.1-flash", f"{OFFICE}/runs/{t}/{r}") for (t, r), ok in sorted(okmap.items()) if ok]
    if not args.no_xmodel and os.path.exists(f"{OFFICE}/results/office_summary_xmodel.csv"):
        xm = {}
        for row in csv.DictReader(open(f"{OFFICE}/results/office_summary_xmodel.csv")):
            xm[(row["model"], row["task"], row["run"])] = row["resolved"] == "1" and row["audit"] == "ok"
        dirs += [(m, f"{OFFICE}/runs_x/{m.split('/')[-1]}/{t}/{r}") for (m, t, r), ok in sorted(xm.items()) if ok]
    for model, d in dirs:
        d = d.rstrip("/"); task, run = d.split("/")[-2:]
        if d in cache:
            c = cache[d]
            if c.get("rec"): recs.append(c["rec"])
            else: skipped[c["skip"]] += 1
            continue
        if time.time() - t_start > args.budget:
            complete = False; continue
        rec, why = _one(model, d, task, run)
        if why != "no_result":  # an unfinished run may still get its result.json: do not cache that verdict
            cf.write(dumps({"path": d, "rec": rec, "skip": why}) + "\n"); cf.flush()
        if rec: recs.append(rec)
        else: skipped[why] += 1
    cf.close()
    return recs, skipped, complete


def _one(model, d, task, run):
    if True:
        try:
            r = json.load(open(f"{d}/result.json"))
        except Exception:
            return None, "no_result"
        if not (r.get("resolved") and r.get("audit") == "ok"):
            return None, "result_json_not_pass"
        try:
            prompt = open(f"{d}/prompt.md").read()
        except Exception:
            return None, "no_prompt"
        k = kind(task)
        user = strip_hint(prompt) if k == "harness" else prompt
        if k == "harness" and user == prompt:
            return None, "hint_not_found"
        if "工作方法（务必遵守）" in user:
            return None, "hint_left"
        body, prob = parse_run(d, k == "harness")
        if prob:
            return None, prob
        return {"id": f"{model.split('/')[-1]}|{task}|{run}", "task": task, "run": run, "model": model,
                "family": family(task), "kind": k,
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user.rstrip() + "\n"}] + body,
                "tools": TOOLS}, None


def select(recs, args):
    rng = random.Random(args.seed)
    held = set(args.heldout.split(","))
    by = collections.defaultdict(list)
    for r in recs:
        by[r["task"]].append(r)
    train_pool, heldout = [], []
    for t, rs in sorted(by.items()):
        rs.sort(key=lambda r: (r["model"] != "opencode-go/deepseek-v4.1-flash", int(r["run"]) if r["run"].isdigit() else 0))
        if rs[0]["family"] in held:
            heldout += rs; continue
        k = rs[0]["kind"]
        if k == "harness":
            train_pool += rs
        else:
            cap = {"notified": args.notified_cap, "normal": args.normal_cap, "silent": 0 if args.no_silent else args.silent_cap}[k]
            rng.shuffle(rs); train_pool += rs[:cap]
    # keep the non-harness share at <= other_ratio * harness (drop randomly from the biggest kinds first)
    nh = sum(r["kind"] == "harness" for r in train_pool)
    other = [r for r in train_pool if r["kind"] != "harness"]
    limit = int(args.other_ratio * nh)
    if len(other) > limit:
        rng.shuffle(other)
        other.sort(key=lambda r: {"notified": 0, "silent": 1, "normal": 2}[r["kind"]])  # keep notified first, trim normal
        drop = {id(r) for r in other[limit:]}
        train_pool = [r for r in train_pool if id(r) not in drop]
    # val: ~val_frac of train-family runs, stratified by kind, never a task's only run
    val, train = [], []
    groups = collections.defaultdict(list)
    for r in train_pool:
        groups[r["kind"]].append(r)
    for k, rs in groups.items():
        rng.shuffle(rs); nv = max(1, round(len(rs) * args.val_frac)) if len(rs) >= 5 else 0
        val += rs[:nv]; train += rs[nv:]
    for r in train: r["split"] = "train"
    for r in val: r["split"] = "val"
    for r in heldout: r["split"] = "heldout"
    return train, val, heldout


def count_tokens(recs, tok_dir):
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(tok_dir)
    except Exception as e:  # estimate: ~1.25 tokens per CJK char + 0.3 per other char
        print("tokenizer unavailable, estimating:", e, file=sys.stderr)
        for r in recs:
            s = json.dumps(r["messages"], ensure_ascii=False)
            cjk = sum('\u4e00' <= ch <= '\u9fff' for ch in s)
            r["n_tokens"] = int(cjk * 1.25 + (len(s) - cjk) * 0.3); r["tok_exact"] = False
        return "estimate"
    for r in recs:
        msgs = []
        for m in r["messages"]:  # Qwen3 template accepts dict arguments; give it dicts like vLLM does
            m = dict(m)
            if m.get("tool_calls"):
                m["tool_calls"] = [{"type": "function", "function": {"name": t["function"]["name"], "arguments": json.loads(t["function"]["arguments"])}} for t in m["tool_calls"]]
            msgs.append(m)
        r["_text"] = tok.apply_chat_template(msgs, tools=r["tools"], tokenize=False, enable_thinking=False)
    B = 32
    for i in range(0, len(recs), B):  # batched fast-tokenizer call (Rust, parallel)
        chunk = recs[i:i + B]
        enc = tok([r["_text"] for r in chunk], add_special_tokens=False)["input_ids"]
        for r, ids in zip(chunk, enc):
            r["n_tokens"] = len(ids); r["tok_exact"] = True; del r["_text"]
    return "Qwen3-8B tokenizer (exact, chat template with tools)"


def pct(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))] if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heldout", default=DEFAULT_HELDOUT)
    ap.add_argument("--normal-cap", type=int, default=6)
    ap.add_argument("--notified-cap", type=int, default=12)
    ap.add_argument("--silent-cap", type=int, default=3)
    ap.add_argument("--other-ratio", type=float, default=1.5)
    ap.add_argument("--no-silent", action="store_true")
    ap.add_argument("--no-xmodel", action="store_true")
    ap.add_argument("--val-frac", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--budget", type=float, default=80, help="seconds of slow JuiceFS scanning per call (cache resumes)")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--tokenizer", default=os.path.join(RL, "tokenizer/Qwen3-8B"))
    ap.add_argument("--max-len", type=int, default=24576, help="recommended training max_length (for flags)")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    recs, skipped, complete = collect(args)
    if not complete:
        print(f"scan incomplete (time budget {args.budget}s); {len(recs)} usable so far, cached - run again to continue"); return
    train, val, held = select(recs, args)
    how = count_tokens(train + val + held, args.tokenizer)
    for name, rs in (("train", train), ("val", val), ("heldout", held)):
        with open(f"{OUT}/{name}.openai.jsonl", "w") as fo, open(f"{OUT}/{name}.swift.jsonl", "w") as fs:
            for r in rs:
                fo.write(dumps({"id": r["id"], "messages": r["messages"], "tools": r["tools"]}) + "\n")
                fs.write(dumps(to_swift(r)) + "\n")
    # memory probe: the 4 longest training samples (run 2 steps on them before the real job to prove max_length fits)
    longest = sorted(train, key=lambda r: -r["n_tokens"])[:4]
    with open(f"{OUT}/probe_longest.swift.jsonl", "w") as fs, open(f"{OUT}/probe_longest.openai.jsonl", "w") as fo:
        for r in longest:
            fs.write(dumps(to_swift(r)) + "\n"); fo.write(dumps({"id": r["id"], "messages": r["messages"], "tools": r["tools"]}) + "\n")
    with open(f"{OUT}/manifest.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["split", "family", "kind", "task", "run", "model", "n_assistant_turns", "n_tool_calls", "n_tokens", "over_8k", "over_12k", "over_16k", "over_24k", "over_32k"])
        for r in train + val + held:
            na = sum(m["role"] == "assistant" for m in r["messages"]); nt = sum(m["role"] == "tool" for m in r["messages"]); n = r["n_tokens"]
            w.writerow([r["split"], r["family"], r["kind"], r["task"], r["run"], r["model"], na, nt, n] + [int(n > x) for x in (8192, 12288, 16384, 24576, 32768)])
    # stats
    def cnt(rs, key): return dict(sorted(collections.Counter(r[key] for r in rs).items()))
    def lens(rs):
        xs = [r["n_tokens"] for r in rs]
        if not xs: return {}
        return {"n": len(xs), "mean": round(statistics.mean(xs)), "p50": pct(xs, 50), "p90": pct(xs, 90), "p95": pct(xs, 95), "max": max(xs),
                **{f"over_{k // 1024}k": sum(x > k for x in xs) for k in (8192, 12288, 16384, 24576, 32768)}}
    fams_all = sorted({r["family"] for r in recs})
    held_f = set(args.heldout.split(","))
    summary = {"args": vars(args), "token_count": how,
               "families": {"train_val": [f for f in fams_all if f not in held_f], "heldout": sorted(held_f)},
               "usable_runs_total": len(recs), "usable_by_kind": cnt(recs, "kind"), "skipped": dict(skipped),
               "counts": {s: {"total": len(rs), "by_kind": cnt(rs, "kind"), "by_family": cnt(rs, "family"), "by_model": cnt(rs, "model")}
                          for s, rs in (("train", train), ("val", val), ("heldout", held))},
               "train_tasks": cnt(train, "task"), "heldout_tasks": cnt(held, "task"),
               "lengths": {s: lens(rs) for s, rs in (("train", train), ("val", val), ("heldout", held))},
               "lengths_train_by_kind": {k: lens([r for r in train if r["kind"] == k]) for k in sorted({r["kind"] for r in train})}}
    json.dump(summary, open(f"{OUT}/split.json", "w"), ensure_ascii=False, indent=1)
    L = summary["lengths"]["train"]
    md = [f"# SFT 数据统计（{how}）", "",
          f"- 可用通过轨迹（全部家族）：{len(recs)}  {summary['usable_by_kind']}", f"- 跳过：{dict(skipped)}",
          f"- 训练/验证家族：{', '.join(summary['families']['train_val'])}", f"- 留出家族（不参与训练）：{', '.join(sorted(held_f))}", ""]
    for s in ("train", "val", "heldout"):
        c = summary["counts"][s]
        md += [f"## {s}: {c['total']} 条", f"- 按类型：{c['by_kind']}", f"- 按家族：{c['by_family']}", f"- 按模型：{c['by_model']}",
               f"- token 长度：{summary['lengths'][s]}", ""]
    md += ["## 训练集按类型的长度", *[f"- {k}: {v}" for k, v in summary["lengths_train_by_kind"].items()], "",
           f"训练集 max_length={args.max_len} 时会被丢弃(truncation_strategy=delete)的条数：{sum(r['n_tokens'] > args.max_len for r in train)}", ""]
    open(f"{OUT}/stats.md", "w").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()

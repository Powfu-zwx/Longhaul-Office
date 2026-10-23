#!/usr/bin/env python3
"""Format/leak checks for rl/data/out (2026-10-21). CPU only.
  python3 data/validate_dataset.py                  # structural checks + Qwen3 chat-template render (transformers)
  python3 data/validate_dataset.py --swift          # + encode every train/val sample with ms-swift's qwen3 template
                                                    #   (labels must cover the tool calls; prints label-token stats)
Exit code 1 on any failure."""
import argparse, collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(HERE)
sys.path.insert(0, RL)
from common import family, TOOLS  # noqa: E402

OUT = os.path.join(HERE, "out"); OFFICE = os.environ.get("OFFICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "office"))
# harness task -> silent sibling whose prompt the stripped harness prompt must equal
SIBLING = {"t020_supplier_review_silent_harness": "t014_supplier_review_silent", "t031_procurement_silent_harness": "t021_procurement_silent",
           "t032_harness_t015p_s1": "t015p_s1", "t033_harness_t015p_s2": "t015p_s2", "t034_harness_t025_leave_v3": "t025_leave_delegation_v3_silent",
           "t035_harness_t027_attendance_v2": "t027_attendance_silent_v2", "t036_harness_t029_contract_v9": "t029_contract_silent_v9"}
FAIL = []


def bad(msg):
    FAIL.append(msg); print("FAIL:", msg)


def load(name, fmt):
    p = f"{OUT}/{name}.{fmt}.jsonl"
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def check_openai(name, rows):
    for r in rows:
        ms = r["messages"]; rid = r["id"]
        if [m["role"] for m in ms[:2]] != ["system", "user"]: bad(f"{rid}: must start system,user")
        if ms[-1]["role"] != "assistant" or ms[-1].get("tool_calls"): bad(f"{rid}: must end with plain assistant")
        i = 2
        while i < len(ms):
            m = ms[i]
            if m["role"] == "assistant" and m.get("tool_calls"):
                ids = [t["id"] for t in m["tool_calls"]]
                for t in m["tool_calls"]:
                    a = json.loads(t["function"]["arguments"])
                    if t["function"]["name"] != "bash" or not isinstance(a.get("command"), str) or not a["command"].strip():
                        bad(f"{rid}: bad tool call {t}")
                got = [x.get("tool_call_id") for x in ms[i + 1:i + 1 + len(ids)]]
                if got != ids: bad(f"{rid}: tool responses {got} != calls {ids}")
                i += 1 + len(ids)
            elif m["role"] == "assistant":
                if i != len(ms) - 1: bad(f"{rid}: plain assistant turn in the middle (would end the agent loop)")
                i += 1
            else:
                bad(f"{rid}: unexpected role {m['role']} at {i}"); i += 1
        blob = json.dumps(ms, ensure_ascii=False)
        if "工作方法" in blob or "务必遵守" in blob: bad(f"{rid}: harness hint text left")
        for f in ("/tasks/t0", "server.py", "office.db", "final.db", "verify("):
            if f in blob: bad(f"{rid}: forbidden string {f!r}")


def check_swift(name, rows):
    for k, r in enumerate(rows):
        if json.loads(r["tools"]) != TOOLS: bad(f"{name}#{k}: tools mismatch")
        for m in r["messages"]:
            if m["role"] not in {"system", "user", "assistant", "tool_call", "tool_response"}: bad(f"{name}#{k}: role {m['role']}")
            if m["role"] == "tool_call":
                c = json.loads(m["content"])
                if set(c) != {"name", "arguments"}: bad(f"{name}#{k}: tool_call keys {set(c)}")
        if r["messages"][-1]["role"] != "assistant": bad(f"{name}#{k}: last role")


def check_split(tr, va, ho):
    fam = lambda rows: {family(r["id"].split("|")[1]) for r in rows}
    tasks = lambda rows: {r["id"].split("|")[1] for r in rows}
    if fam(ho) & (fam(tr) | fam(va)): bad(f"held-out family leaked into train/val: {fam(ho) & (fam(tr) | fam(va))}")
    if tasks(ho) & (tasks(tr) | tasks(va)): bad("held-out task in train/val")
    ids = [r["id"] for r in tr + va + ho]
    if len(ids) != len(set(ids)): bad("duplicate trajectory ids across splits")
    print(f"split ok: train fam={sorted(fam(tr))} | val fam={sorted(fam(va))} | heldout fam={sorted(fam(ho))}")


def check_sibling(rows):
    """Stripped harness user prompt == the silent sibling's prompt.md (so eval prompts are exactly the trained distribution)."""
    seen = set()
    for r in rows:
        t = r["id"].split("|")[1]
        if t not in SIBLING or t in seen: continue
        seen.add(t); sib = SIBLING[t]; d = f"{OFFICE}/runs/{sib}"
        runs = sorted(os.listdir(d)) if os.path.isdir(d) else []
        p = next((f"{d}/{x}/prompt.md" for x in runs if os.path.exists(f"{d}/{x}/prompt.md")), None)
        if not p: print(f"  (no prompt.md for sibling {sib})"); continue
        u = r["messages"][1]["content"].rstrip(); s = open(p).read().rstrip()
        print(f"  harness {t} stripped prompt == {sib} prompt: {u == s}")
        if u != s: bad(f"{t}: stripped prompt differs from {sib}")


def render_qwen(rows, tok_dir):
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(tok_dir)
    except Exception as e:
        print("skip Qwen render:", e); return
    r = rows[0]; ms = []
    for m in r["messages"]:
        m = dict(m)
        if m.get("tool_calls"):
            m["tool_calls"] = [{"type": "function", "function": {"name": t["function"]["name"], "arguments": json.loads(t["function"]["arguments"])}} for t in m["tool_calls"]]
        ms.append(m)
    s = tok.apply_chat_template(ms, tools=r["tools"], tokenize=False)
    print(f"Qwen3 template render ok ({len(s)} chars); <tool_call> blocks: {s.count('<tool_call>') - 1}, <tool_response> blocks: {s.count('<tool_response>')}")
    open(f"{OUT}/sample_render.txt", "w").write(s[:6000] + "\n...\n" + s[-3000:])


def swift_encode(tok_dir, max_len):
    from swift.model import get_model_processor
    from swift.template import get_template
    _, proc = get_model_processor(tok_dir, load_model=False, download_model=False)
    tpl = get_template(proc, template_type="qwen3", max_length=max_len, truncation_strategy="raise", loss_scale="ignore_empty_think")
    tpl.set_mode("train")
    for name in ("train", "val"):
        rows = load(name, "swift"); n_lab = []; over = 0; n_calls_ok = 0
        for k, r in enumerate(rows):
            try:
                enc = tpl.encode({"messages": r["messages"], "tools": r["tools"]})
            except Exception as e:
                if "max_length" in str(e) or "exceed" in str(e).lower():
                    over += 1; continue
                bad(f"swift encode {name}#{k}: {type(e).__name__}: {str(e)[:200]}"); continue
            ids, lab = enc["input_ids"], enc["labels"]
            lab_ids = [t for t in lab if t != -100]; n_lab.append(len(lab_ids))
            txt = proc.decode(lab_ids)
            n_tc = sum(m["role"] == "tool_call" for m in r["messages"])
            if txt.count("<tool_call>") == n_tc and "<tool_response>" not in txt and "<think>" not in txt:
                n_calls_ok += 1
            elif k < 3:
                print(f"  label check {name}#{k}: tool_call in labels={txt.count('<tool_call>')} expected={n_tc}; tool_response leaked={'<tool_response>' in txt}; think in labels={'<think>' in txt}")
            if k == 0:
                open(f"{OUT}/sample_swift_labels.txt", "w").write(txt[:4000])
                print(f"  {name}#0: {len(ids)} tokens, {len(lab_ids)} label tokens")
        print(f"ms-swift encode {name}: {len(rows)} rows, over max_len={over}, label tokens mean={sum(n_lab) // max(1, len(n_lab))}, "
              f"labels exactly cover tool calls (no tool_response / empty think in loss): {n_calls_ok}/{len(n_lab)}")
        if n_calls_ok != len(n_lab): bad(f"{name}: label coverage mismatch in {len(n_lab) - n_calls_ok} rows")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--swift", action="store_true")
    ap.add_argument("--tokenizer", default=os.path.join(RL, "tokenizer/Qwen3-8B")); ap.add_argument("--max-len", type=int, default=24576)
    a = ap.parse_args()
    tr, va, ho = load("train", "openai"), load("val", "openai"), load("heldout", "openai")
    print(f"rows: train={len(tr)} val={len(va)} heldout={len(ho)}")
    for n, rows in (("train", tr), ("val", va), ("heldout", ho)):
        check_openai(n, rows); check_swift(n, load(n, "swift"))
        if len(load(n, "swift")) != len(rows): bad(f"{n}: swift/openai row count differ")
    check_split(tr, va, ho)
    check_sibling(tr + va + ho)
    render_qwen(tr, a.tokenizer)
    if a.swift:
        swift_encode(a.tokenizer, a.max_len)
    print("RESULT:", "OK" if not FAIL else f"{len(FAIL)} failures")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

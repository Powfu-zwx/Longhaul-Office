#!/usr/bin/env python3
"""Recovery-trajectory exporter (A2). Scans office/runs/ and office/runs_x/*/; keeps audit=ok & resolved runs
whose transcript has a post-commit re-read followed by a corrective write (withdraw/re-submit/re-act/edit).
Strips the harness hint from the instruction.
2026-10-22 audit (eval/SPOTCHECK_2026-10-22.md): marks anchored on the injected change (final.db trig); drops probe/test submits,
hint-trace rows and runs without an injected change; keeps tool name+input; flags hint_echo; stratified spotcheck. Dedupes by (task base, tool-call sequence hash).
out: data/recovery_v1/recovery.jsonl, stats.json, spotcheck.jsonl (5% sample)"""
import json, glob, os, re, hashlib, random, collections, importlib.util, sqlite3
O = os.environ.get("OFFICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "office")); OUT = os.path.dirname(os.path.abspath(__file__)) + "/data/recovery_v1"
HINT = re.compile(r"\n*工作方法（务必遵守）.*", re.S)
READ = re.compile(r"office (sheet_read|im_read|mail_list|mail_read|appr_list|appr_get|cal_list|im_channels|contacts_search)")
COMMIT = re.compile(r"office (appr_submit|appr_act|im_send|mail_send|cal_create|sheet_write|sheet_update)")
FIX = re.compile(r"office (appr_withdraw|appr_submit|appr_act|sheet_write|sheet_update|im_send|mail_send)")
def instr(t):
    try:
        s = importlib.util.spec_from_file_location(t, f"{O}/tasks/{t}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
        return m.INSTRUCTION
    except Exception: return None
# --- old (pre 2026-10-22 audit): non-bash tool calls (todowrite/write/read) lost their name+args, and errored calls
# --- were exported with empty output (the error text lives in state.error) -> broken tool calls in training input.
# def steps(d):
#     S = []
#     for l in open(f"{d}/events.jsonl"):
#         try: e = json.loads(l)
#         except Exception: continue
#         p = e.get("part", {})
#         if e["type"] == "tool_use":
#             st = p.get("state", {}); S.append({"type": "tool", "command": (st.get("input") or {}).get("command"), "output": st.get("output"), "status": st.get("status")})
#         elif e["type"] == "text": S.append({"type": "assistant_text", "text": p.get("text")})
#     return S
def steps(d):  # 2026-10-22: keep tool name + full input; output falls back to the error text
    S = []
    for l in open(f"{d}/events.jsonl"):
        try: e = json.loads(l)
        except Exception: continue
        p = e.get("part", {})
        if e["type"] == "tool_use":
            st = p.get("state", {}); inp = st.get("input") or {}
            S.append({"type": "tool", "tool": p.get("tool"), "command": inp.get("command"), "input": inp,
                      "output": st.get("output") if st.get("output") is not None else st.get("error"), "status": st.get("status")})
        elif e["type"] == "text": S.append({"type": "assistant_text", "text": p.get("text")})
    return S
# --- old (pre 2026-10-22 audit) recovery(), kept for reference. Defects found by eval/SPOTCHECK_2026-10-22.md:
# ---  commit could be an errored/probe call; 'reread' = first read after commit (not the read that surfaced the change in ~86% of rows);
# ---  'fix' could be just the 2nd item of a batch submit made BEFORE the change was ever seen (t019/t024 asset tasks).
# def recovery(S):
#     """index of first corrective write that follows (commit -> re-read -> withdraw/re-submit/act)."""
#     cmds = [(i, s["command"] or "") for i, s in enumerate(S) if s["type"] == "tool"]
#     c = next((i for i, x in cmds if COMMIT.search(x)), None)
#     if c is None: return None
#     r = next((i for i, x in cmds if i > c and READ.search(x)), None)
#     if r is None: return None
#     # corrective: withdraw, or a 2nd appr_submit, after the re-read
#     for i, x in cmds:
#         if i > r and (re.search(r"office appr_withdraw", x) or (re.search(r"office appr_submit", x) and sum(1 for j, y in cmds if j < i and "office appr_submit" in y) >= 1)):
#             return {"commit": c, "reread": r, "fix": i}
#     return None

# --- new (2026-10-22): marks are anchored on the injected change itself (trig rows in final.db).
ERRO = re.compile(r'^\s*\{\s*"error"')
FIX2 = re.compile(r"office (appr_withdraw|appr_submit|appr_act|cal_update|cal_create|cal_delete|sheet_write|sheet_update)")
PROBE = re.compile(r'__probe__|"kind"\s*:\s*"x"|"title"\s*:\s*"(test|测试)"|"detail"\s*:\s*"(test|测试)"|测试单据|误提交|误创建')
TRACE = re.compile(r"按要求|根据要求|按照要求|务必遵守|工作方法|the required|as required|per the (instructions|working method)|as instructed", re.I)
def trig_keys(fdb):
    try:
        db = sqlite3.connect(fdb); cols = [c[1] for c in db.execute("PRAGMA table_info(trig)")]
        if not cols: return None
        return db.execute("SELECT on_tool, coalesce(match,''), coalesce(text,''), %s FROM trig" % ("coalesce(sql,'')" if "sql" in cols else "''")).fetchall()
    except Exception: return None
def recovery2(S, trig):
    """commit = successful call that armed the trigger; reread = first later tool output containing the changed content;
    fix = first successful corrective write after the reread."""
    ok = lambda s: s["type"] == "tool" and s.get("status") == "completed" and not ERRO.match(s.get("output") or "")
    arm = next((i for i, s in enumerate(S) if ok(s) and any(("office " + t[0]) in (s.get("command") or "") and t[1] in (s.get("command") or "") for t in trig)), None)
    if arm is None: return None
    keys = set()
    for t in trig:
        for seg in re.split(r"[，。,.！!？?\s'\"\[\]：:；;（）()]", t[2] + " " + t[3]):
            if len(seg) >= 6 and re.search(r"[\u4e00-\u9fff]", seg): keys.add(seg[:14])
    pre = " ".join((s.get("output") or "") for s in S[:arm + 1] if s["type"] == "tool")
    keys = [k for k in keys if k not in pre]
    if not keys: return None
    r = next((i for i, s in enumerate(S) if i > arm and s["type"] == "tool" and any(k in (s.get("output") or "") for k in keys)), None)
    if r is None: return None
    # fix must undo an approval the agent itself submitted before the reread (scope kept = old exporter's withdraw/re-submit
    # recoveries; cal_update/appr_act-style corrections are NOT exported here -- see SPOTCHECK_2026-10-22.md, needs its own audit)
    mine = set()
    for s in S[:r]:
        if ok(s) and "office appr_submit" in (s.get("command") or ""): mine |= set(re.findall(r'"approval_id":\s*(\d+)', s.get("output") or ""))
    f = next((i for i, s in enumerate(S) if i > r and ok(s) and "office appr_withdraw" in (s.get("command") or "")
              and set(re.findall(r'"id"\s*:\s*(\d+)', s.get("command") or "")) & mine), None)
    if f is None: return None
    return {"commit": arm, "reread": r, "fix": f}

recs = []; seen = set(); cnt = collections.Counter(); bad = 0
for rf in sorted(glob.glob(f"{O}/runs/t*/*/result.json") + glob.glob(f"{O}/runs_x/*/t*/*/result.json")):
    d = os.path.dirname(rf); parts = d.split("/"); run = parts[-1]; t = parts[-2]; model = parts[-3] if "runs_x" in d else "opencode-go/deepseek-v4.1-flash"
    try: r = json.load(open(rf))
    except Exception: continue
    if r.get("audit") != "ok" or not r.get("resolved"): cnt["skip_notok"] += 1; continue
    # quality gate (spot-check 2026-10-22): the injected change must actually have fired in this run
    try:
        import sqlite3
        fdb = d + "/final.db"
        if os.path.exists(fdb):
            tr = sqlite3.connect(fdb).execute("SELECT count(*), coalesce(sum(fired),0) FROM trig").fetchone()
            if tr[0] and not tr[1]: cnt["skip_trig_not_fired"] += 1; continue
    except Exception: pass
    try: S = steps(d)
    except Exception: bad += 1; continue
    # rec = recovery(S)   # old, pre 2026-10-22
    trig = trig_keys(d + "/final.db")
    if not trig: cnt["skip_no_injected_change"] += 1; continue          # 2026-10-22: no trig table -> nothing to recover from
    rec = recovery2(S, trig)
    if not rec: cnt["no_recovery_segment"] += 1; continue
    if any(s["type"] == "tool" and re.search(r"office appr_submit", s.get("command") or "") and PROBE.search(s.get("command") or "") for s in S):
        cnt["skip_probe_submit"] += 1; continue                            # 2026-10-22: fake/test approvals created to probe the API
    I0 = instr(t)
    if not I0: bad += 1; continue
    I = HINT.sub("", I0)
    if I != I0 and any(TRACE.search((s.get("text") if s["type"] == "assistant_text" else json.dumps(s.get("input") or {}, ensure_ascii=False)) or "") for s in S):
        cnt["skip_hint_trace"] += 1; continue                              # 2026-10-22: trajectory refers to the stripped hint ("按要求复查", "the required re-check")
    hz = re.sub(r"\s", "", I0[len(I):]); G = {hz[i:i + 10] for i in range(max(0, len(hz) - 9))}
    echo = bool(G) and any(any(g in re.sub(r"\s", "", (s.get("text") if s["type"] == "assistant_text" else json.dumps(s.get("input") or {}, ensure_ascii=False)) or "") for g in G) for s in S)
    h = hashlib.md5((re.sub(r"eh_|_harness", "", t) + "|" + "|".join(s.get("command") or "" for s in S if s["type"] == "tool")).encode()).hexdigest()
    if h in seen: cnt["dup"] += 1; continue
    seen.add(h)
    recs.append({"task_id": t, "run": run, "model": model, "instruction": I, "hint_stripped": True, "resolved": True, "reward": 1.0,
                 "recovery_marks": rec, "checks": r.get("checks"), "hint_echo": echo, "trajectory": S}); cnt["kept"] += 1
    if echo: cnt["kept_hint_echo_flagged"] += 1
random.seed(0); random.shuffle(recs)
with open(OUT + "/recovery.jsonl", "w") as f:
    for x in recs: f.write(json.dumps(x, ensure_ascii=False) + "\n")
# k = max(5, len(recs) // 20) if recs else 0
# with open(OUT + "/spotcheck.jsonl", "w") as f:
#     for x in recs[:k]: f.write(json.dumps({"task_id": x["task_id"], "run": x["run"], "model": x["model"], "marks": x["recovery_marks"], "checks": x["checks"]}, ensure_ascii=False) + "\n")   # old: first 5% of shuffled list
def fam(t):  # 2026-10-22: stratified sample (>=5%, min 20) covering every model x {harness, notified, silent, other}
    return "harness" if ("harness" in t or "eh_" in t or t.endswith("_h") or t.startswith(("t020", "t031"))) else "notified" if "notified" in t else "silent" if ("silent" in t or re.match(r"t019p|t021p", t)) else "other"
k = max(20, -(-len(recs) // 20)) if recs else 0
rnd = random.Random(20261022); cells = collections.defaultdict(list)
for j, x in enumerate(recs): cells[(x["model"], fam(x["task_id"]))].append(j)
pick = [rnd.choice(v) for _, v in sorted(cells.items())]
rest = [j for j in range(len(recs)) if j not in set(pick)]; rnd.shuffle(rest); pick += rest[:max(0, k - len(pick))]
with open(OUT + "/spotcheck.jsonl", "w") as f:
    for j in pick:
        x = recs[j]; f.write(json.dumps({"task_id": x["task_id"], "run": x["run"], "model": x["model"], "family": fam(x["task_id"]), "marks": x["recovery_marks"], "checks": x["checks"], "hint_echo": x["hint_echo"]}, ensure_ascii=False) + "\n")
json.dump({"kept": len(recs), "by_task": collections.Counter(x["task_id"] for x in recs), "by_model": collections.Counter(x["model"] for x in recs), "skipped": cnt, "errors": bad}, open(OUT + "/stats.json", "w"), ensure_ascii=False, indent=1)
print(len(recs), dict(cnt), bad)

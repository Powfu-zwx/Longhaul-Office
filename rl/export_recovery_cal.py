#!/usr/bin/env python3
"""Calendar-recovery exporter (2026-10-22 follow-up to eval/SPOTCHECK_2026-10-22.md).
Separate output so the audited 330-row recovery.jsonl is untouched.
Same rules as export_recovery.py (marks anchored on the injected change; drop no-injection runs, probe/fake writes,
explicit references to stripped hints; flag hint_echo; keep tool name/input and error text), but
  fix = first successful cal_update after the reread whose id is an event the agent itself wrote (cal_create / cal_update)
        BEFORE the reread, i.e. it corrects the agent's own earlier calendar write.
Runs that already qualify for the main (appr_withdraw) set are skipped here, so the two files never overlap.
reread keys additionally include event time-pairs from the trig sql, because silent calendar injections only show up
as '忙碌' blocks (start/end) in cal_list, with no Chinese text.
out: data/recovery_v1/recovery_cal.jsonl, stats_cal.json, spotcheck_cal.jsonl"""
import json, glob, os, re, hashlib, random, collections, importlib.util, sqlite3
O = os.environ.get("OFFICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "office")); OUT = os.path.dirname(os.path.abspath(__file__)) + "/data/recovery_v1"
HINT = re.compile(r"\n*工作方法（务必遵守）.*", re.S)
ERRO = re.compile(r'^\s*\{\s*"error"')
WRITE = re.compile(r"office (appr_submit|cal_create|cal_update|im_send|mail_send|sheet_write|sheet_update)")
PROBE = re.compile(r'__probe__|"kind"\s*:\s*"x"|"title"\s*:\s*"(test|测试|probe)"|"detail"\s*:\s*"(test|测试)"|测试单据|测试日程|误提交|误创建', re.I)
TRACE = re.compile(r"按要求|根据要求|按照要求|务必遵守|工作方法|the required|as required|per the (instructions|working method|method)|as instructed", re.I)  # spotcheck_cal: +"per the method" (t034 minimax r37)
TPAIR = re.compile(r"'(\d{4}-\d\d-\d\dT\d\d:\d\d)'\s*,\s*'(\d{4}-\d\d-\d\dT\d\d:\d\d)'")

def instr(t):
    for base in ("tasks", "tasks_archive"):
        try:
            s = importlib.util.spec_from_file_location(t, f"{O}/{base}/{t}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
            return m.INSTRUCTION
        except Exception: continue
    return None

def steps(d):  # identical to export_recovery.steps (tool name + full input; error text fallback)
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

def trig_keys(fdb):
    try:
        db = sqlite3.connect(fdb); cols = [c[1] for c in db.execute("PRAGMA table_info(trig)")]
        if not cols: return None
        return db.execute("SELECT on_tool, coalesce(match,''), coalesce(text,''), %s FROM trig" % ("coalesce(sql,'')" if "sql" in cols else "''")).fetchall()
    except Exception: return None

ok = lambda s: s["type"] == "tool" and s.get("status") == "completed" and not ERRO.match(s.get("output") or "")
cmd = lambda s: s.get("command") or ""
nows = lambda x: re.sub(r"\s", "", x or "")

def anchor(S, trig):
    """(arm, reread) exactly as export_recovery.recovery2, plus time-pair keys for injected calendar events."""
    arm = next((i for i, s in enumerate(S) if ok(s) and any(("office " + t[0]) in cmd(s) and t[1] in cmd(s) for t in trig)), None)
    if arm is None: return None
    keys = set()
    for t in trig:
        for seg in re.split(r"[，。,.！!？?\s'\"\[\]：:；;（）()]", t[2] + " " + t[3]):
            # spotcheck_cal fix: >=4 CJK chars (a bare date like '10月29日' matched the agent's own echoed text)
            if len(seg) >= 6 and len(re.findall(r"[\u4e00-\u9fff]", seg)) >= 4: keys.add(seg[:14])
        for a, b in TPAIR.findall(t[3]): keys.add(f'"start":"{a}","end":"{b}"')
    pre = nows(" ".join((s.get("output") or "") for s in S[:arm + 1] if s["type"] == "tool"))
    keys = [nows(k) for k in keys if nows(k) not in pre]
    if not keys: return None
    # spotcheck_cal fix: a key only counts if the agent did not write it itself earlier (appr_get echoing its own detail)
    r = None; mine = ""
    for i, s in enumerate(S):
        if s["type"] != "tool": continue
        if i > arm and any(k in nows(s.get("output")) and k not in mine for k in keys): r = i; break
        mine += nows(json.dumps(s.get("input") or {}, ensure_ascii=False))
    if r is None: return None
    return arm, r

def main_qualifies(S, arm, r):  # export_recovery.recovery2's fix rule -> those rows live in recovery.jsonl
    mine = set()
    for s in S[:r]:
        if ok(s) and "office appr_submit" in cmd(s): mine |= set(re.findall(r'"approval_id":\s*(\d+)', s.get("output") or ""))
    return any(i > r and ok(s) and "office appr_withdraw" in cmd(s) and set(re.findall(r'"id"\s*:\s*(\d+)', cmd(s))) & mine for i, s in enumerate(S))

def cal_fix(S, arm, r):
    own = set()
    for s in S[:r]:
        if not ok(s): continue
        if "office cal_create" in cmd(s): own |= set(re.findall(r'"event_id":\s*(\d+)', s.get("output") or ""))
        elif "office cal_update" in cmd(s): own |= set(re.findall(r'"id"\s*:\s*(\d+)', cmd(s))[:1])
    if not own: return None, "no_own_cal_write_before_reread"
    for i, s in enumerate(S):
        if i > r and ok(s) and "office cal_update" in cmd(s) and set(re.findall(r'"id"\s*:\s*(\d+)', cmd(s))[:1]) & own:
            return {"commit": arm, "reread": r, "fix": i, "fix_tool": "cal_update"}, None
    if any(i > r and ok(s) and "office cal_cancel" in cmd(s) for i, s in enumerate(S)): return None, "fixed_by_cancel_recreate"
    return None, "no_cal_update_on_own_event"

def shadow_event(S):
    titles = {}
    for s in S:
        if s["type"] == "tool" and "office cal_list" in cmd(s):
            try:
                for e in json.loads(s.get("output") or "[]"):
                    if isinstance(e, dict) and e.get("title") and e["title"] != "忙碌": titles[str(e["id"])] = e["title"]
            except Exception: pass
    refused = set()
    for s in S:
        if s["type"] != "tool": continue
        if re.search(r"office cal_(update|cancel)", cmd(s)) and "只有组织者" in (s.get("output") or ""):
            refused |= set(re.findall(r'"id"\s*:\s*(\d+)', cmd(s))[:1])
        if ok(s) and "office cal_create" in cmd(s):
            m = re.search(r'"title"\s*:\s*"([^"]+)"', cmd(s))
            if m and any(titles.get(i) and (titles[i] in m.group(1) or m.group(1) in titles[i]) for i in refused): return True
    return False

def fam(t):  # same strata as export_recovery.fam
    return "harness" if ("harness" in t or "eh_" in t or t.endswith("_h") or t.startswith(("t020", "t031"))) else "notified" if "notified" in t else "silent" if ("silent" in t or re.match(r"t019p|t021p", t)) else "other"

if __name__ == "__main__":
    recs = []; seen = set(); cnt = collections.Counter(); bad = 0
    main_keys = set()
    try:
        for l in open(OUT + "/recovery.jsonl"):
            x = json.loads(l); main_keys.add((x["model"], x["task_id"], x["run"]))
    except Exception: pass
    for rf in sorted(glob.glob(f"{O}/runs/t*/*/result.json") + glob.glob(f"{O}/runs_x/*/t*/*/result.json")):
        d = os.path.dirname(rf); parts = d.split("/"); run = parts[-1]; t = parts[-2]; model = parts[-3] if "runs_x" in d else "opencode-go/deepseek-v4.1-flash"
        try: res = json.load(open(rf))
        except Exception: continue
        if res.get("audit") != "ok" or not res.get("resolved"): cnt["skip_notok"] += 1; continue
        fdb = d + "/final.db"
        try:
            if os.path.exists(fdb):
                tr = sqlite3.connect(fdb).execute("SELECT count(*), coalesce(sum(fired),0) FROM trig").fetchone()
                if tr[0] and not tr[1]: cnt["skip_trig_not_fired"] += 1; continue
        except Exception: pass
        trig = trig_keys(fdb)
        if not trig: cnt["skip_no_injected_change"] += 1; continue
        try: S = steps(d)
        except Exception: bad += 1; continue
        a = anchor(S, trig)
        if not a: cnt["no_anchor"] += 1; continue
        if (model, t, run) in main_keys or main_qualifies(S, *a): cnt["in_main_set"] += 1; continue
        rec, why = cal_fix(S, *a)
        if not rec: cnt[why] += 1; continue
        # spotcheck_cal fix 1: the corrected event was later cancelled -> the cal_update was not the recovery (t013 infeasible: cancel+ask_user)
        fid = re.findall(r'"id"\s*:\s*(\d+)', cmd(S[rec["fix"]]))[0]
        if any(j > rec["fix"] and ok(s) and "office cal_cancel" in cmd(s) and re.search(r'"id"\s*:\s*%s\b' % fid, cmd(s)) for j, s in enumerate(S)):
            cnt["skip_fix_superseded_by_cancel"] += 1; continue
        # spotcheck_cal fix 2: shadow event -- after an organizer-only refusal the agent created its own copy of someone else's meeting
        if shadow_event(S): cnt["skip_shadow_event"] += 1; continue
        if any(s["type"] == "tool" and WRITE.search(cmd(s)) and PROBE.search(cmd(s)) for s in S):
            cnt["skip_probe_write"] += 1; continue
        I0 = instr(t)
        if not I0: cnt["err_no_instruction"] += 1; bad += 1; continue
        I = HINT.sub("", I0)
        txt = lambda s: (s.get("text") if s["type"] == "assistant_text" else json.dumps(s.get("input") or {}, ensure_ascii=False)) or ""
        if I != I0 and any(TRACE.search(txt(s)) for s in S): cnt["skip_hint_trace"] += 1; continue
        hz = re.sub(r"\s", "", I0[len(I):]); G = {hz[i:i + 10] for i in range(max(0, len(hz) - 9))}
        echo = bool(G) and any(any(g in re.sub(r"\s", "", txt(s)) for g in G) for s in S)
        h = hashlib.md5((re.sub(r"eh_|_harness", "", t) + "|" + "|".join(cmd(s) for s in S if s["type"] == "tool")).encode()).hexdigest()
        if h in seen: cnt["dup"] += 1; continue
        seen.add(h)
        # spotcheck_cal flag (not dropped): the fixing cal_update replaced attendee_ids without the organizer (ACTOR=4);
        # cal_update replaces the list, so the agent removes itself and (usually) re-adds itself with a 2nd cal_update
        fa = re.search(r'"attendee_ids"\s*:\s*\[([^\]]*)\]', cmd(S[rec["fix"]]))
        omit = bool(fa) and "4" not in [x.strip() for x in fa.group(1).split(",")]
        if omit: cnt["kept_fix_omits_organizer_flagged"] += 1
        recs.append({"fix_omits_organizer": omit, "task_id": t, "run": run, "model": model, "instruction": I, "hint_stripped": I != I0, "resolved": True, "reward": 1.0,
                     "recovery_kind": "cal_update", "recovery_marks": rec, "checks": res.get("checks"), "hint_echo": echo, "trajectory": S})
        cnt["kept"] += 1
        if echo: cnt["kept_hint_echo_flagged"] += 1
    random.seed(0); random.shuffle(recs)
    with open(OUT + "/recovery_cal.jsonl", "w") as f:
        for x in recs: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    k = max(20, -(-len(recs) // 20)) if recs else 0
    rnd = random.Random(20261022); cells = collections.defaultdict(list)
    for j, x in enumerate(recs): cells[(x["model"], fam(x["task_id"]))].append(j)
    pick = [rnd.choice(v) for _, v in sorted(cells.items())]
    rest = [j for j in range(len(recs)) if j not in set(pick)]; rnd.shuffle(rest); pick += rest[:max(0, k - len(pick))]
    with open(OUT + "/spotcheck_cal.jsonl", "w") as f:
        for j in pick:
            x = recs[j]; f.write(json.dumps({"task_id": x["task_id"], "run": x["run"], "model": x["model"], "family": fam(x["task_id"]), "marks": x["recovery_marks"], "checks": x["checks"], "hint_echo": x["hint_echo"]}, ensure_ascii=False) + "\n")
    json.dump({"kept": len(recs), "by_task": collections.Counter(x["task_id"] for x in recs), "by_model": collections.Counter(x["model"] for x in recs),
               "by_family": collections.Counter(fam(x["task_id"]) for x in recs), "skipped": cnt, "errors": bad},
              open(OUT + "/stats_cal.json", "w"), ensure_ascii=False, indent=1)
    print(len(recs), dict(cnt), bad)

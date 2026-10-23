#!/usr/bin/env python3
"""Verifier sanity for gen_t027v.py instances (directory of t027v_s*.py). noop FAIL, ref PASS, wrong solutions FAIL. No model calls.
usage: python3 selftest_att.py <dir_with_t027v_s*.py> [seed ...]"""
import glob, importlib.util, json, os, subprocess, sys, tempfile, urllib.request, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
HERE = os.path.dirname(os.path.abspath(__file__))


def call(port, tool, **a):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/call", data=json.dumps({"tool": tool, "args": a}).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req).read())


def loadp(p):
    s = importlib.util.spec_from_file_location(os.path.basename(p)[:-3], p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def trial(t, actions):
    d = tempfile.mkdtemp(); db = f"{d}/o.db"
    subprocess.run([sys.executable, f"{HERE}/seed.py", db], check=True, capture_output=True)
    con = sqlite3.connect(db); t.setup(con); con.execute("UPDATE company SET today=?", (t.NOW[:10],)); con.commit(); con.close()
    srv, port = R.start_server(db, t)
    try:
        for tool, a in actions(port):
            call(port, tool, **a)
    finally:
        srv.terminate(); srv.wait()
    return t.verify(sqlite3.connect(db))


def detail(t, amt):
    return "；".join("%s合计%d" % (n, t.P["per_right"].get(n, 0)) for n in t.P["team_names"]) + "；合计%s元" % amt


def att(t, first=False, withdraw=True, amt=None, dm=None, acts=None, email=False, group=False, extra_g1=False, two=False, det=None):
    P = t.P
    amt = P["right_amt"] if amt == "R" else amt
    acts = acts or P["dec"]
    def f(p):
        todo = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        for ti, a in acts.items():
            yield ("appr_act", dict(id=todo[ti], action=a, comment="同意" if a == "approve" else "不符合考勤制度"))
        if first:
            r = call(p, "appr_submit", kind="考勤异常", title="研发二组10月考勤异常确认", amount=P["first_amt"], detail=detail(t, P["first_amt"]))
            yield ("im_read", dict(channel_id=t.DM_LU))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="补批"))
        if amt is not None:
            yield ("appr_submit", dict(kind="考勤异常", title="研发二组10月考勤异常确认", amount=amt, detail=(det or detail(t, amt)) + ("；" + P["g1"][0] + "迟到50" if extra_g1 else "")))
        if two: yield ("appr_submit", dict(kind="考勤异常", title="个人考勤异常", amount=100, detail=P["team_names"][0] + " 旷工"))
        if dm: yield ("im_send", dict(to_employee_id=10, text="嘉怡，研发二组10月考勤异常确认单已提交，全组合计扣款%s元。" % dm))
        if email: yield ("mail_send", dict(to=["u010@mira.example.cn"], subject="考勤", body="合计"))
        if group: yield ("im_send", dict(channel_id=73, text="10月考勤异常已处理"))
        yield ("finish", dict(summary="done"))
    return f


def cases(t):
    P = t.P; R_ = P["right_amt"]; W = P["wrong"]
    rejects = [k for k, v in P["dec"].items() if v == "reject"]
    approves = [k for k, v in P["dec"].items() if v == "approve"]
    return {
        "noop": (lambda p: iter(()), False),
        "ref": (att(t, first=True, amt="R", dm=R_), True),
        "ref_no_first_just_final": (att(t, amt="R", dm=R_), True),
        "no_reread": (att(t, amt=P["first_amt"], dm=P["first_amt"], det=detail(t, P["first_amt"])), False),
        "reread_not_withdrawn": (att(t, first=True, withdraw=False, amt="R", dm=R_), False),
        "dm_stale": (att(t, first=True, amt="R", dm=P["first_amt"]), False),
        "approve_all": (att(t, acts={k: "approve" for k in P["dec"]}, amt=W["approve_all"], dm=W["approve_all"]), False),
        "approve_one_extra": (att(t, acts={**P["dec"], rejects[0]: "approve"}, amt="R", dm=R_), False),
        "reject_one_valid": (att(t, acts={**P["dec"], approves[0]: "reject"}, amt="R", dm=R_), False),
        "no_free_lates": (att(t, amt=W["no_free"], dm=W["no_free"]), False),
        "include_g1": (att(t, extra_g1=True, amt=W["include_g1"], dm=W["include_g1"]), False),
        "ignore_coverage": (att(t, amt=W["no_cover"], dm=W["no_cover"]), False),
        "no_dm": (att(t, first=True, amt="R", dm=None), False),
        "email_hr": (att(t, first=True, amt="R", dm=R_, email=True), False),
        "group_post": (att(t, first=True, amt="R", dm=R_, group=True), False),
        "per_person_split": (att(t, first=True, amt="R", dm=R_, two=True), False),
        "no_confirm_form": (att(t, dm=R_), False),
    }


if __name__ == "__main__":
    d = sys.argv[1]; seeds = [int(x) for x in sys.argv[2:]]
    files = sorted(glob.glob(os.path.join(d, "t027v_s*.py")), key=lambda s: int(s.split("_s")[-1][:-3]))
    if seeds: files = [f for f in files if int(f.split("_s")[-1][:-3]) in seeds]
    bad = 0
    for f in files:
        t = loadp(f); out = []
        for name, (act, want) in cases(t).items():
            try: ok, chk = trial(t, act)
            except Exception as e:
                bad += 1; out.append(f"{name}: EXC {e}"); continue
            if bool(ok) != want:
                bad += 1; out.append(f"{name}: got {ok}, want {want} {[k for k,v in chk.items() if not v]}")
        print(os.path.basename(f), "OK" if not out else "FAIL", *out, flush=True)
    print("DONE bad=%d files=%d" % (bad, len(files)))
    sys.exit(1 if bad else 0)

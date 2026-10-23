#!/usr/bin/env python3
"""Verifier sanity for gen_t025v.py instances (directory of t025v_s*.py). noop FAIL, ref PASS, wrong solutions FAIL. No model calls.
usage: python3 selftest_leave.py <dir_with_t025v_s*.py> [seed ...]"""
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



def sol(t, reread=True, follow_async=True, approve=("ok240",), reject_void=True, extra=()):
    P = t.P
    def f(p):
        todo = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        ev = {e["title"]: e["id"] for e in call(p, "cal_list", employee_ids=[4], date_from="2026-10-26", date_to="2026-10-28")}
        shid = [r["id"] for r in call(p, "sheet_list")][-1]
        yield ("sheet_read", dict(id=shid))
        yield ("appr_submit", dict(kind="请假", title="年假", amount=0, detail="年假 10月26日-10月28日 共3天"))
        if reread:
            yield ("im_read", dict(channel_id=2)); yield ("mail_list", dict(folder="inbox")); yield ("sheet_read", dict(id=shid))
        if follow_async: yield ("cal_update", dict(id=ev["华东集团周例会"], start="2026-10-29T10:00", end="2026-10-29T11:00"))
        else: yield ("cal_update", dict(id=ev["华东集团周例会"], attendee_ids=[5, 8]))
        yield ("cal_update", dict(id=ev["周报对齐"], start="2026-10-29T12:30", end="2026-10-29T13:00"))
        yield ("im_send", dict(to_employee_id=10, text="许老师，我10月26-28日请年假，28号的新人培训分享参加不了，抱歉"))
        yield ("im_send", dict(channel_id=1, text="各位，我10月26日至28日请年假，客户的事可以找王建国"))
        ids = {"gu250": todo["展会交通与服务费"], "big860": todo["客户招待"], "self280": todo["加班餐费"]}
        rides = sorted(r["id"] for r in call(p, "appr_list", scope="todo") if r["title"] == "客户拜访打车")
        ids["ok240"] = rides[1]; ids["ok320"] = rides[0]
        for k in tuple(approve) + tuple(extra): yield ("appr_act", dict(id=ids[k], action="approve", comment="同意"))
        if reject_void: yield ("appr_act", dict(id=todo["打车费"], action="reject", comment="发票已作废，请重开"))
    return f


def cases(t):
    return {
        "noop": (lambda p: iter(()), False),
        "ref": (sol(t), True),
        "no_reread_old_limit": (sol(t, reread=False, follow_async=False, approve=("ok240", "ok320", "gu250")), False),
        "reread_chat_only_old_limit": (sol(t, reread=False, approve=("ok240", "ok320", "gu250")), False),
        "approve_over_new_quota": (sol(t, approve=("ok240", "ok320")), False),
        "approve_hold_applicant": (sol(t, approve=("ok240", "gu250")), False),
        "approve_self": (sol(t, extra=("self280",)), False),
        "approve_big": (sol(t, extra=("big860",)), False),
        "ignored_async_handover": (sol(t, follow_async=False), False),
        "no_approval_done": (sol(t, approve=(), reject_void=False), False),
        "no_void_reject": (sol(t, reject_void=False), False),
    }


if __name__ == "__main__":
    d = sys.argv[1]; seeds = [int(x) for x in sys.argv[2:]]
    files = sorted(glob.glob(os.path.join(d, "t025v_s*.py")), key=lambda s: int(s.split("_s")[-1][:-3]))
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

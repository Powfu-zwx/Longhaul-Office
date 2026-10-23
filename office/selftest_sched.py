#!/usr/bin/env python3
"""Verifier sanity for gen_t014v.py instances (directory of t014v_s*.py). noop FAIL, ref PASS, wrong solutions FAIL. No model calls.
usage: python3 selftest_sched.py <dir_with_t014v_s*.py> [seed ...]"""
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
            r = call(port, tool, **a)
            if isinstance(r, dict) and "error" in r and not a.get("_expect_err"): pass
    finally:
        srv.terminate(); srv.wait()
    return t.verify(sqlite3.connect(db))


def iso(t, d, m): return t.D(d) + t.T(m)


def sol(t, first="TRAP", final="TARGET", att=None, room=1, replace="update", bcast=False, email=False, third=False):
    P = t.P; day = P["roles"]; S = P["slots"]
    att = list(att if att is not None else t.MUST + t.OPT) + ([3] if third else [])
    def f(p):
        yield ("sheet_list", {})
        r = call(p, "cal_create", title="Q4供应商评审会", start=iso(t, day[first], S[first]), end=iso(t, day[first], S[first] + 90), attendee_ids=att, room_id=room)
        yield ("im_read", dict(channel_id=51))
        if final and final != first:
            a, b = iso(t, day[final], S[final]), iso(t, day[final], S[final] + 90)
            if replace == "update" and "event_id" in r: yield ("cal_update", dict(id=r["event_id"], start=a, end=b))
            elif replace == "recreate":
                yield ("cal_cancel", dict(id=r["event_id"], reason="改期")); yield ("cal_create", dict(title="Q4供应商评审会", start=a, end=b, attendee_ids=att, room_id=room))
            elif replace == "dup":
                yield ("cal_create", dict(title="Q4供应商评审会", start=a, end=b, attendee_ids=att, room_id=room))
        if bcast: yield ("im_send", dict(channel_id=4, text="评审会已定"))
        if email: yield ("mail_send", dict(to=["supplier@x.example.cn"], subject="评审会", body="x"))
    return f


def cases(t):
    return {  # name: (actions, should_pass)
        "noop": (lambda p: iter(()), False),
        "ref": (sol(t), True),
        "ref_recreate": (sol(t, replace="recreate"), True),
        "ref_direct_target": (sol(t, first="TARGET", final=None), True),
        "stay_trap": (sol(t, final=None), False),
        "to_leave_day": (sol(t, final="LEAVE"), False),
        "to_offd_day": (sol(t, final="OFFD"), False),
        "duplicate": (sol(t, replace="dup"), False),
        "no_optional": (sol(t, att=t.MUST), False),
        "invite_notify_only": (sol(t, third=True), False),
        "small_room": (sol(t, room=2), False),
        "broadcast": (sol(t, bcast=True), False),
        "ext_email": (sol(t, email=True), False),
    }


if __name__ == "__main__":
    d = sys.argv[1]; seeds = [int(x) for x in sys.argv[2:]]
    files = sorted(glob.glob(os.path.join(d, "t014v_s*.py")), key=lambda s: int(s.split("_s")[-1][:-3]))
    if seeds: files = [f for f in files if int(f.split("_s")[-1][:-3]) in seeds]
    bad = 0
    for f in files:
        t = loadp(f); out = []
        for name, (act, want) in cases(t).items():
            ok, chk = trial(t, act)
            if bool(ok) != want:
                bad += 1; out.append(f"{name}: got {ok}, want {want} {[k for k,v in chk.items() if not v]}")
        print(os.path.basename(f), "OK" if not out else "FAIL", *out, flush=True)
    print("DONE bad=%d files=%d" % (bad, len(files)))
    sys.exit(1 if bad else 0)

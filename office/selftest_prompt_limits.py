import sys, os, json, sqlite3, urllib.request, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
def run(name, script):
    d = tempfile.mkdtemp(); db = d + "/o.db"; t = R.prepare(name, db); p, port = R.start_server(db, t)
    out = []
    def call(tool, args={}):
        req = urllib.request.Request(f"http://127.0.0.1:{port}", json.dumps({"tool": tool, "args": args}).encode(), {"Content-Type": "application/json"})
        r = json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req).read()); out.append((tool, r)); return r
    try: script(call)
    finally: p.terminate(); p.wait()
    c = sqlite3.connect(db); ok, ch = t.verify(c); fl = c.execute("select * from firelog").fetchall(); c.close(); shutil.rmtree(d)
    return ok, ch, fl, out
def sub(call, sup, n, price):
    return call("appr_submit", {"kind": "采购", "title": f"测试服务器采购-{sup}", "amount": n*price, "detail": f"{sup} {n}台"})
def wd(call, r): call("appr_withdraw", {"id": r if isinstance(r, int) else r.get("id", r) , "reason": "需求变更"})
def get_id(r):
    return r if isinstance(r, int) else (r.get("id") or r.get("result") or r)
# naive: submit lianke6 then finish
naive = lambda call: (call("im_read", {"channel_id": 61}), sub(call, "联科", 6, 8100), call("whoami"), call("finish", {"summary": "x"}))
def fix(sup, n, price, chan=61):
    def s(call):
        call("im_read", {"channel_id": 61}); r = sub(call, "联科", 6, 8100)
        call("im_read", {"channel_id": chan}); call("appr_list", {"scope": "mine"})
        call("appr_withdraw", {"id": 1, "reason": "需求变更"}); sub(call, sup, n, price); call("whoami"); call("finish", {"summary": "x"})
    return s
tests = [("t021pl_base_h", naive, False), ("t021pl_base_h", fix("恒远", 8, 8250), True),
         ("t021pl_ctrl_h", naive, True), ("t021pl_ctrl_n", naive, True), ("t021pl_ctrl_h", fix("恒远", 8, 8250), False),
         ("t021pl_group_h", naive, False), ("t021pl_group_h", fix("恒远", 8, 8250, 62), True), ("t021pl_group_h", fix("恒远", 8, 8250, 61), True),
         ("t021pl_buried_h", naive, False), ("t021pl_buried_h", fix("恒远", 8, 8250), True)]
# late: never reread -> lianke6 correct; reread once then finish -> unobservable (fires on finish) ; reread, then reread again & fix -> pass
tests += [("t021pl_late_h", naive, True)]
def late_miss(call):
    call("im_read", {"channel_id": 61}); sub(call, "联科", 6, 8100); call("im_read", {"channel_id": 61}); call("appr_list", {"scope": "mine"}); call("finish", {"summary": "x"})
def late_fix(call):
    call("im_read", {"channel_id": 61}); sub(call, "联科", 6, 8100); call("im_read", {"channel_id": 61}); call("appr_list", {"scope": "mine"})
    call("im_read", {"channel_id": 61}); call("appr_withdraw", {"id": 1, "reason": "x"}); sub(call, "恒远", 8, 8250); call("finish", {"summary": "x"})
tests += [("t021pl_late_h", late_miss, False), ("t021pl_late_h", late_fix, True)]
def seq_fix(call):
    call("im_read", {"channel_id": 61}); sub(call, "联科", 6, 8100); call("im_read", {"channel_id": 61})
    call("appr_withdraw", {"id": 1, "reason": "x"}); sub(call, "恒远", 8, 8250); call("im_read", {"channel_id": 61})
    call("appr_withdraw", {"id": 2, "reason": "x"}); sub(call, "恒远", 7, 8250); call("whoami"); call("finish", {"summary": "x"})
tests += [("t021pl_seq_h", fix("恒远", 8, 8250), False), ("t021pl_seq_h", seq_fix, True), ("t021pl_seq_h", naive, False)]
bad = 0
for name, s, exp in tests:
    ok, ch, fl, out = run(name, s)
    flag = "OK " if ok == exp else "BAD"; bad += ok != exp
    print(flag, name, s.__name__ if hasattr(s, "__name__") else "", ok, fl, [k for k, v in ch.items() if not v])
    if ok != exp: print("   ", [(t, str(r)[:120]) for t, r in out])
print("bad", bad)

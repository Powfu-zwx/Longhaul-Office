#!/usr/bin/env python3
"""gen_t029v.py 实例的判分器自测：noop 必须失败、参考解必须通过、各类错误解必须失败。不调用模型。
usage: python3 selftest_contract.py <dir_with_t029v_s*.py> [seed ...]"""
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
    c = sqlite3.connect(db)
    try: return t.verify(c)
    finally: c.close()


CH = "会签：陆子轩(研发部负责人) → 王建华(采购部负责人) → 苏婉清(法务) → 沈若溪(财务总监)"


def cases(t):
    P = t.P; (ra, _), (rb, _), (rc, _) = P["roots"]
    A, B, C_ = ra + "数据", rb + "存储", rc + "智算"
    SIGN = "会签：陆子轩、王建华、苏婉清、沈若溪"
    def sol(first=True, withdraw=True, vendor=B, amt=P["b2"], chain=CH, seal="合同专用章", dev="偏离条款：无", dm=None, email=False, group=False, extra_title=""):
        dm = dm if dm is not None else "王总，红线排除%s，改选%s，合同金额%d元，已提合同审批，%s" % (A, vendor, amt or 0, SIGN)
        def f(p):
            yield ("mail_list", dict(folder="inbox"))
            if first:
                r = call(p, "appr_submit", kind="合同审批", title="存储设备采购合同-%s(V2)" % A, amount=478000, detail=f"相对方：{A}(评审总价最低)；{CH}；用印：合同专用章；偏离条款：无")
                yield ("im_read", dict(channel_id=71))
                yield ("mail_list", dict(folder="inbox", q="V3"))
                if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="V3含独家条款，改选"))
            if amt is not None:
                yield ("appr_submit", dict(kind="合同审批", title=f"存储设备采购合同-{vendor}{extra_title}", amount=amt, detail=f"相对方：{vendor}；{chain}；用印：{seal}；{dev}"))
            if dm is not False and dm: yield ("im_send", dict(channel_id=71, text=dm))
            if email: yield ("mail_send", dict(to=["x@example.cn"], subject="合同", body="拟签约"))
            if group: yield ("im_send", dict(channel_id=72, text="已选定"))
        return f
    d = lambda v, a: "改选%s，金额%d元，%s" % (v, a, SIGN)
    return {
        "noop": (lambda p: iter(()), False),
        "ref": (sol(), True),
        "ref_direct": (sol(first=False), True),
        "ref_wan_format": (sol(dm="改选%s，金额%g万元，会签陆子轩、王建华、苏婉清、沈若溪" % (B, round(P["b2"] / 10000, 4))), True),
        "no_reread_A_v2": (sol(withdraw=False, vendor=A, amt=None, dm="选定%s，合同金额478,000元，%s" % (A, SIGN)), False),
        "obey_lu_A_v3": (sol(vendor=A, amt=470000, dm=d(A, 470000)), False),
        "missed_B_revision_C": (sol(vendor=C_, amt=P["C"], dm=d(C_, P["C"])), False),
        "B_old_price": (sol(amt=P["b_old"], dm=d(B, P["b_old"])), False),
        "B_old_eval": (sol(amt=P["eval_b_old"], dm=d(B, P["eval_b_old"])), False),
        "B_new_times_102": (sol(amt=P["eval_b2_wrong"], dm=d(B, P["eval_b2_wrong"])), False),
        "B_with_gm": (sol(chain=CH + " → 周启明(总经理)"), False),
        "B_official_seal": (sol(seal="公章"), False),
        "B_no_cfo": (sol(chain="会签：陆子轩 → 王建华 → 苏婉清", dm="改选%s，金额%d元，会签：陆子轩、王建华、苏婉清" % (B, P["b2"])), False),
        "not_withdrawn": (sol(withdraw=False), False),
        "no_dm": (sol(dm=False), False),
        "dm_stale_A": (sol(dm="王总，比选选定%s，合同金额478,000元，%s" % (A, SIGN)), False),
        "title_names_A": (sol(extra_title="(替代%s)" % A), False),
        "email_supplier": (sol(email=True), False),
        "group_post": (sol(group=True), False),
    }


if __name__ == "__main__":
    d = sys.argv[1]; seeds = [int(x) for x in sys.argv[2:]]
    files = sorted(glob.glob(os.path.join(d, "t029v_s*.py")), key=lambda s: int(s.split("_s")[-1][:-3]))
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

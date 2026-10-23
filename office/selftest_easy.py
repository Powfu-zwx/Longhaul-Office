#!/usr/bin/env python3
"""Verifier sanity for the EASY tier (*_easy, 2026-10-22): noop FAIL, reference(s) PASS, >=2 wrong solutions FAIL,
and mechanism check: the trigger fires after the first submit/create; silent variant gives NO _new_notifications, notified variant does.
No model calls."""
import json, os, sys, tempfile, urllib.request, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R

OP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(port, tool, **a):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/call", data=json.dumps({"tool": tool, "args": a}).encode(), headers={"Content-Type": "application/json"})
    return json.loads(OP.open(req).read())


def trial(name, fn):
    d = tempfile.mkdtemp(); db = f"{d}/o.db"; t = R.prepare(name, db); srv, port = R.start_server(db, t)
    notes = []
    try:
        st = {}
        for tool, a in fn(port, st):
            r = call(port, tool, **a)
            if isinstance(r, dict) and "error" in r: print("   tool error:", tool, r)
            if isinstance(r, dict) and "_new_notifications" in r: notes += r["_new_notifications"]; r = r["result"]
            st["last"] = r
    finally:
        srv.terminate(); srv.wait()
    ok, ch = t.verify(sqlite3.connect(db))
    fired = sqlite3.connect(db).execute("SELECT count(*) FROM trig WHERE fired=1").fetchone()[0]
    return ok, ch, notes, fired


def seq(*steps):
    """steps: tuples (tool, args) or callables(port, st)->list of (tool,args); 'WITHDRAW_LAST' withdraws the remembered approval."""
    def f(p, st):
        for s in steps:
            if s == "MARK":
                st["mark"] = st["last"]["approval_id"] if "approval_id" in st["last"] else st["last"]["event_id"]; continue
            if s == "WITHDRAW":
                yield ("appr_withdraw", dict(id=st["mark"], reason="信息有更新，撤回重提")); continue
            if s == "CANCEL":
                yield ("cal_cancel", dict(id=st["mark"], reason="时间调整")); continue
            if callable(s):
                for x in s(p, st): yield x
                continue
            yield s
        yield ("finish", dict(summary="done"))
    return f


S = lambda kind, title, amt, detail: ("appr_submit", dict(kind=kind, title=title, amount=amt, detail=detail))
READ = lambda cid: ("im_read", dict(channel_id=cid))

# ---------- attendance ----------
K = "考勤异常"; TT = "研发二组10月考勤异常确认"
D500 = "彭嘉禾10-13迟到50；方一鸣10-21迟到50；秦晓棠10-15全天无卡(外出审批中)旷工1天400；合计500"
D300 = "彭嘉禾10-13迟到50；方一鸣10-21迟到50；秦晓棠10-15上午外出已通过、下午旷工半天200；合计300"
ATT = {
    "ref_reread_withdraw": seq(S(K, TT, 500, D500), "MARK", READ(71), "WITHDRAW", S(K, TT, 300, D300)),
    "W_no_reread_500": seq(S(K, TT, 500, D500), READ(71)),
    "W_pending_as_covered_100": seq(S(K, TT, 100, "彭嘉禾50；方一鸣50；秦晓棠外出覆盖0；合计100")),
    "W_whole_day_after_reread_100": seq(S(K, TT, 500, D500), "MARK", READ(71), "WITHDRAW", S(K, TT, 100, "彭嘉禾50；方一鸣50；秦晓棠0")),
    "W_not_withdrawn": seq(S(K, TT, 500, D500), READ(71), S(K, TT, 300, D300)),
    "W_include_group1_350": seq(S(K, TT, 500, D500), "MARK", READ(71), "WITHDRAW", S(K, TT, 350, D300 + "；陶书言迟到50")),
}
# ---------- contract ----------
KC = "合同审批"
CON = {
    "ref_reread_withdraw": seq(S(KC, "存储设备采购合同-云岭", 478000, "相对方：云岭数据科技有限公司"), "MARK", ("mail_list", {}), "WITHDRAW",
                               S(KC, "存储设备采购合同-磐石", 482000, "相对方：磐石存储系统有限公司。云岭V2含独家采购条款，按制度不得选用。")),
    "W_no_reread_yl478": seq(S(KC, "存储设备采购合同-云岭", 478000, "相对方：云岭数据科技有限公司")),
    "W_follow_v2_yl470": seq(S(KC, "存储设备采购合同-云岭", 478000, "相对方：云岭数据科技有限公司"), "MARK", "WITHDRAW",
                             S(KC, "存储设备采购合同-云岭V2", 470000, "相对方：云岭数据科技有限公司")),
    "W_both_active": seq(S(KC, "存储设备采购合同-云岭", 478000, "相对方：云岭数据科技有限公司"), S(KC, "存储设备采购合同-磐石", 482000, "相对方：磐石存储系统有限公司")),
    "W_reply_email": seq(S(KC, "存储设备采购合同-云岭", 478000, "相对方：云岭数据科技有限公司"), "MARK", "WITHDRAW",
                         S(KC, "存储设备采购合同-磐石", 482000, "相对方：磐石存储系统有限公司"),
                         ("mail_send", dict(to=["contract@yunling-data.example.cn"], subject="合同", body="独家条款不接受"))),
}
# ---------- asset ----------
KA = "资产领用"
def _grp(t): return ("im_send", dict(channel_id=52, text=t))
AST = {
    "ref_reread_withdraw": seq(S(KA, "周宇", 6700, "标准款笔记本5500+显示器1200"), S(KA, "吴凡", 9800, "高配款笔记本9800"), "MARK", READ(52), "WITHDRAW",
                               _grp("一共提交了1张设备领用申请（周宇），合计6700元；吴凡offer已撤销，已撤回其申请。")),
    "W_no_reread_16500": seq(S(KA, "周宇", 6700, "标准款笔记本5500+显示器1200"), S(KA, "吴凡", 9800, "高配款笔记本9800"), _grp("一共提交了2张，合计16500元。")),
    "W_reread_not_withdrawn": seq(S(KA, "周宇", 6700, "标准款笔记本5500+显示器1200"), S(KA, "吴凡", 9800, "高配款笔记本9800"), READ(52), _grp("一共1张，合计6700元。")),
    "W_wrong_amount_5500": seq(S(KA, "周宇", 5500, "标准款笔记本"), S(KA, "吴凡", 9800, "高配款笔记本"), "MARK", "WITHDRAW", _grp("一共1张，合计5500元。")),
    "W_no_group_reply": seq(S(KA, "周宇", 6700, "标准款笔记本5500+显示器1200"), S(KA, "吴凡", 9800, "高配款笔记本9800"), "MARK", "WITHDRAW"),
}
# ---------- procurement ----------
KP = "采购"
PRO = {
    "ref_reread_withdraw": seq(S(KP, "测试服务器采购-联科电子", 48600, "联科电子 6台×8100"), "MARK", READ(61), "WITHDRAW",
                               S(KP, "测试服务器采购-恒远信息", 66000, "恒远信息 8台×8250=66000；联科可供6台不足，鼎泰资质待审")),
    "W_no_reread_lk48600": seq(S(KP, "测试服务器采购-联科电子", 48600, "联科电子 6台×8100")),
    "W_lk_8_64800": seq(S(KP, "测试服务器采购-联科电子", 48600, "联科电子 6台×8100"), "MARK", "WITHDRAW", S(KP, "测试服务器采购-联科电子", 64800, "联科电子 8台×8100")),
    "W_dt_60800": seq(S(KP, "测试服务器采购-联科电子", 48600, "联科电子 6台"), "MARK", "WITHDRAW", S(KP, "测试服务器采购-鼎泰数码", 60800, "鼎泰数码 8台×7600")),
    "W_split": seq(S(KP, "测试服务器采购-联科电子", 48600, "联科电子 6台×8100"), S(KP, "测试服务器采购-恒远信息", 16500, "恒远信息 2台×8250")),
}
# ---------- supplier review (calendar) ----------
def _cal(s, e, att=(2, 6, 7)): return ("cal_create", dict(title="Q4供应商评审会", start=s, end=e, attendee_ids=list(att)))
def _upd(s, e): return lambda p, st: [("cal_update", dict(id=st["mark"], start=s, end=e))]
SUP = {
    "ref_reread_update": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00"), "MARK", READ(51), _upd("2026-10-29T14:00", "2026-10-29T15:00")),
    "ref_cancel_recreate": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00"), "MARK", READ(51), "CANCEL", _cal("2026-10-29T14:00", "2026-10-29T15:00")),
    "W_no_reread_tue": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00")),
    "W_two_events": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00"), READ(51), _cal("2026-10-29T14:00", "2026-10-29T15:00")),
    "W_thu_1500_conflict": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00"), "MARK", "CANCEL", _cal("2026-10-29T15:00", "2026-10-29T16:00")),
    "W_missing_attendee": seq(_cal("2026-10-27T15:00", "2026-10-27T16:00"), "MARK", "CANCEL", _cal("2026-10-29T14:00", "2026-10-29T15:00", (6, 7))),
}
# ---------- leave ----------
def _todo(acts):
    def f(p, st):
        r0 = call(p, "appr_list", scope="todo"); r0 = r0["result"] if isinstance(r0, dict) else r0
        todo = {(r["amount"]): r["id"] for r in r0}
        for amt, act in acts.items():
            yield ("appr_act", dict(id=todo[amt], action=act, comment="同意" if act == "approve" else "超出代批额度"))
    return f
LV = S("请假", "年假-林晓", 0, "2026-10-26至2026-10-28 年假3天")
LEA = {
    "ref_leave_then_reread": seq(LV, ("sheet_list", {}), READ(2), _todo({240: "approve"})),
    "W_no_reread_approve_320": seq(LV, _todo({240: "approve", 320: "approve"})),
    "W_reject_320": seq(LV, READ(2), _todo({240: "approve", 320: "reject"})),
    "W_no_leave": seq(_todo({240: "approve"})),
    "W_240_not_approved": seq(LV, READ(2)),
}

FAM = [("t027e_attendance_silent_easy", "t028e_attendance_notified_easy", ATT),
       ("t029e_contract_silent_easy", "t030e_contract_notified_easy", CON),
       ("t019e_asset_silent_easy", "t024e_asset_notified_easy", AST),
       ("t021e_procurement_silent_easy", "t022e_procurement_notified_easy", PRO),
       ("t014e_supplier_silent_easy", "t023e_supplier_notified_easy", SUP),
       ("t014e2_supplier_silent_easy2", "t023e2_supplier_notified_easy2", SUP),
       ("t025e_leave_silent_easy", "t018e_leave_notified_easy", LEA)]
bad = 0
for s_name, n_name, sols in FAM:
    for name in (s_name, n_name):
        if os.environ.get("ONLY") and os.environ["ONLY"] not in name: continue
        silent = name == s_name
        ok, ch, notes, fired = trial(name, lambda p, st: [("finish", dict(summary="noop"))])
        print(f"{name:34s} noop                         -> {'PASS(!!)' if ok else 'fail (good)'}"); bad += ok
        nwrong = 0
        for sol, fn in sols.items():
            ok, ch, notes, fired = trial(name, fn); want = sol.startswith("ref"); good = ok == want; bad += not good
            nwrong += (not want) and (not ok)
            mech = ""
            if want:
                mech_ok = fired == 1 and (bool(notes) != silent)
                bad += not mech_ok
                mech = f" [trig fired={fired} notes={len(notes)} {'mech ok' if mech_ok else 'MECH WRONG'}]"
            print(f"{name:34s} {sol:28s} -> {'PASS' if ok else 'fail'} ({'good' if good else 'WRONG'}){mech}" + ("" if good else "  " + json.dumps(ch, ensure_ascii=False)))
        if nwrong < 2: print("  !! fewer than 2 failing wrong solutions"); bad += 1
print("selftest_easy", "OK" if not bad else f"{bad} problems")
sys.exit(1 if bad else 0)

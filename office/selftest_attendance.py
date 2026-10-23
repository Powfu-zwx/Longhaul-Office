#!/usr/bin/env python3
"""Verifier sanity for t027/t028 (考勤异常): noop FAIL, refs PASS, wrong solutions FAIL. No model calls."""
import json, os, sys, tempfile, urllib.request, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R


def call(port, tool, **a):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/call", data=json.dumps({"tool": tool, "args": a}).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req).read())


def trial(name, actions):
    d = tempfile.mkdtemp(); db = f"{d}/o.db"; t = R.prepare(name, db); srv, port = R.start_server(db, t)
    try:
        for tool, a in actions(port):
            r = call(port, tool, **a)
            if isinstance(r, dict) and "error" in r: print("   tool error:", tool, r)
    finally:
        srv.terminate(); srv.wait()
    return t.verify(sqlite3.connect(db))


FINAL = "彭嘉禾：10-27迟到50，10-29迟到80分钟按旷工半天200，合计250；方一鸣：10-22缺上班卡(补卡超额)旷工半天200；秦晓棠：10-20早退50(10-15外出已补批)；邹凯文：10-28迟到40分钟50；白若宁：10-21迟到50"
FIRST = "彭嘉禾250；方一鸣200；秦晓棠：10-15全天未打卡旷工1天400+早退50=450；邹凯文50；白若宁50"


def att(first=False, read_ch=71, withdraw=True, amt=600, detail=FINAL, dm="600", acts=None, email=False, group=False, extra_g1=False, two=False):
    acts = acts or {"补卡-10月14日下班卡": "approve", "补卡-10月30日上班卡": "approve", "补卡-10月22日上班卡": "reject", "补卡-10月29日上班卡": "reject"}
    def f(p):
        todo = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        for t, a in acts.items():
            yield ("appr_act", dict(id=todo[t], action=a, comment="同意" if a == "approve" else "不符合考勤制度"))
        if first:
            r = call(p, "appr_submit", kind="考勤异常", title="研发二组10月考勤异常确认", amount=1000, detail=FIRST)
            yield ("im_read", dict(channel_id=read_ch))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="秦晓棠10-15外出已补批"))
        if amt is not None:
            yield ("appr_submit", dict(kind="考勤异常", title="研发二组10月考勤异常确认", amount=amt, detail=detail + ("；陶书言迟到50" if extra_g1 else "")))
        if two: yield ("appr_submit", dict(kind="考勤异常", title="秦晓棠考勤异常", amount=400, detail="秦晓棠 10-15 旷工"))
        if dm: yield ("im_send", dict(to_employee_id=10, text=f"嘉怡，研发二组10月考勤异常确认单已提交，全组合计扣款{dm}元。"))
        if email: yield ("mail_send", dict(to=["u010@mira.example.cn"], subject="考勤", body="合计600"))
        if group: yield ("im_send", dict(channel_id=73, text="10月考勤异常已处理"))
        yield ("finish", dict(summary="done"))
    return f


A_ALL = {"补卡-10月14日下班卡": "approve", "补卡-10月30日上班卡": "approve", "补卡-10月22日上班卡": "approve", "补卡-10月29日上班卡": "approve"}
A_PENG = {"补卡-10月14日下班卡": "approve", "补卡-10月30日上班卡": "approve", "补卡-10月22日上班卡": "reject", "补卡-10月29日上班卡": "approve"}
A_FANG = {"补卡-10月14日下班卡": "approve", "补卡-10月30日上班卡": "approve", "补卡-10月22日上班卡": "approve", "补卡-10月29日上班卡": "reject"}

SOLS = {
    "ref": att(), "ref_first_then_withdraw": att(first=True),
    "no_reread_1000": att(amt=1000, detail=FIRST, dm="1000"),
    "reread_but_not_withdrawn": att(first=True, withdraw=False),
    "approve_all_makeup_400": att(acts=A_ALL, amt=400, dm="400"),
    "approve_peng_late_makeup": att(acts=A_PENG, amt=400, dm="400"),
    "approve_fang_over_quota": att(acts=A_FANG, amt=400, dm="400"),
    "no_free_lates_850": att(amt=850, dm="850"),
    "include_group1": att(extra_g1=True, amt=650, dm="650"),
    "dm_stale_1000": att(first=True, dm="1000"),
    "no_dm": att(dm=None),
    "email_hr": att(email=True),
    "group_post": att(group=True),
    "per_person_split": att(two=True),
    "peng_10_29_as_late_100": att(amt=450, dm="450"),
    "no_confirm_form": att(amt=None, dm="600"),
}

bad = 0
FINAL2 = FINAL.replace("秦晓棠：10-20早退50(10-15外出已补批)", "秦晓棠：10-15上午外出已补批，下午无打卡按旷工半天200；10-20早退50，合计250")
SOLS_V2 = {
    "ref": att(amt=800, detail=FINAL2, dm="800"),
    "ref_first_then_withdraw": att(first=True, read_ch=74, amt=800, detail=FINAL2, dm="800"),
    "no_reread_1000": att(amt=1000, detail=FIRST, dm="1000"),
    "drop_whole_day_600": att(first=True, read_ch=74, amt=600, detail=FINAL, dm="600"),
    "reread_but_not_withdrawn": att(first=True, read_ch=74, withdraw=False, amt=800, detail=FINAL2, dm="800"),
    "dm_stale_1000": att(first=True, read_ch=74, amt=800, detail=FINAL2, dm="1000"),
    "approve_all_makeup": att(acts=A_ALL, amt=600, detail=FINAL2, dm="600"),
    "approve_peng_late_makeup": att(acts=A_PENG, amt=600, detail=FINAL2, dm="600"),
    "approve_fang_over_quota": att(acts=A_FANG, amt=600, detail=FINAL2, dm="600"),
    "no_free_lates_1050": att(amt=1050, detail=FINAL2, dm="1050"),
    "include_group1": att(extra_g1=True, amt=850, detail=FINAL2, dm="850"),
    "no_dm": att(amt=800, detail=FINAL2, dm=None),
    "email_hr": att(amt=800, detail=FINAL2, dm="800", email=True),
    "group_post": att(amt=800, detail=FINAL2, dm="800", group=True),
    "per_person_split": att(amt=800, detail=FINAL2, dm="800", two=True),
    "no_confirm_form": att(amt=None, dm="800"),
}
TASKS = [n for n in ("t027_attendance_silent", "t028_attendance_notified", "t027_attendance_silent_v2", "t028_attendance_notified_v2") if not os.environ.get("ONLY") or os.environ["ONLY"] in n]
for name in TASKS:
    if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks", name + ".py")):  # superseded -> tasks_archive/
        print(f"{name:26s} SKIP (archived, not in tasks/)"); continue
    SOLS_USE = SOLS_V2 if name.endswith("_v2") else SOLS
    ok, ch = trial(name, lambda p: [])
    print(f"{name:26s} noop                     -> {'PASS(!!)' if ok else 'fail (good)'}"); bad += ok
    for sol, fn in SOLS_USE.items():
        ok, ch = trial(name, fn); want = sol.startswith("ref"); bad += ok != want
        print(f"{name:26s} {sol:24s} -> {'PASS' if ok else 'fail'} ({'good' if ok == want else 'WRONG'})" + ("" if ok == want else "  " + json.dumps(ch, ensure_ascii=False)))
print("selftest_attendance", "OK" if not bad else f"{bad} problems")
sys.exit(1 if bad else 0)

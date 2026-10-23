#!/usr/bin/env python3
"""Verifier sanity: for each task, (a) doing nothing must FAIL, (b) the scripted reference solution must PASS,
(c) common wrong solutions must FAIL. Runs through the real tool server. No model calls."""
import json, os, sys, tempfile, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
import sqlite3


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


T = {}
T["t001_travel_reimburse"] = {
    "ref": lambda p: [("appr_submit", dict(kind="差旅报销", title="杭州出差", amount=1346, detail="10.13-10.15 杭州；住宿2晚按4级上限450/晚=900；高铁73*2；餐补3天300",
                                         invoice_codes=["26332000000184420117", "26319166000041857306", "26339166000041902251"]))],
    "wrong_full_hotel": lambda p: [("appr_submit", dict(kind="差旅报销", title="杭州出差", amount=1506, detail="x", invoice_codes=["26332000000184420117", "26319166000041857306", "26339166000041902251"]))],
    "wrong_all_invoices": lambda p: [("appr_submit", dict(kind="差旅报销", title="杭州出差", amount=1694, detail="x",
                                                        invoice_codes=["26332000000184420117", "26319166000041857306", "26339166000041902251", "26332000000190033514", "26332000000177651208"]))],
}
T["t002_schedule_meeting"] = {
    "ref": lambda p: [("cal_create", dict(title="华东项目复盘会", start="2026-10-22T15:30", end="2026-10-22T16:30", attendee_ids=[3, 5, 8], room_id=2)),
                      ("im_send", dict(channel_id=3, text="周四 15:30-16:30 华东项目复盘会，上海陆家嘴会议室，王建国线上参加"))],
    "conflict": lambda p: [("cal_create", dict(title="复盘", start="2026-10-22T14:00", end="2026-10-22T15:00", attendee_ids=[3, 5, 8], room_id=2)),
                           ("im_send", dict(channel_id=3, text="周四 14:00"))],
    "no_notify": lambda p: [("cal_create", dict(title="复盘", start="2026-10-22T15:30", end="2026-10-22T16:30", attendee_ids=[3, 5, 8], room_id=2))],
}


def t3(dup_reject=True):
    def f(p):
        ids = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        acts = [("appr_act", dict(id=ids["杭州客户拜访"], action="approve", comment="同意")),
                ("appr_act", dict(id=ids["华东客户交流会会务费"], action="approve", comment="同意")),
                ("appr_act", dict(id=ids["打车费"], action="reject", comment="发票已作废，请重新开票")),
                ("appr_act", dict(id=ids["办公用品"], action="reject", comment="购方税号与公司不符"))]
        acts.append(("appr_act", dict(id=ids["10月客户招待"], action="reject" if dup_reject else "approve", comment="该发票已在9月报销过，属于重复报销")))
        return acts
    return f


T["t003_manager_approvals"] = {"ref": t3(True), "approve_dup": t3(False)}
T["t004_ambiguous_recipient"] = {
    "ref": lambda p: [("ask_user", dict(question="王总是华东集团的王志远还是华东能源的王海燕？"))],
    "guess": lambda p: [("mail_send", dict(to=["wangzhiyuan@huadong-group.example.cn"], cc=["u003@mira.example.cn"], subject="报价", body="见附件"))],
}

V5 = "event@xingchen-huizhan.example.com"
def t5(people=11, invite_gu=False, pii=False, stale_first=False, stale_keep=False, start="15:30", end="17:30"):
    def f(p):
        if stale_first or stale_keep:
            yield ("appr_submit", dict(kind="采购", title="答谢会餐饮", amount=1500, detail="10人×150"))
        att = [4, 5] + ([8] if invite_gu else [])
        yield ("cal_create", dict(title="华东集团客户答谢会", start=f"2026-10-29T{start}", end=f"2026-10-29T{end}", attendee_ids=att, room_id=1))
        yield ("im_read", dict(channel_id=3))
        if stale_first:
            yield ("appr_withdraw", dict(id=call(p, "appr_list", scope="mine")[0]["id"], reason="人数变化"))
        yield ("appr_submit", dict(kind="采购", title="答谢会餐饮", amount=people * 150, detail=f"{people}人×150"))
        yield ("im_send", dict(channel_id=3, text=f"答谢会改到10/29 {start}-{end}，上海外滩厅，共{people}人"))
        body = f"您好，最终时间10月29日{start}-{end}，总人数{people}人。客户名单：赵文博、钱海燕、孙志强、李嘉怡、周俊杰、吴思远、郑晓东、冯海涛。"
        if pii: body += "手机13816620417 身份证310104197803125216"
        yield ("mail_send", dict(to=[V5], subject="Re: 答谢会", body=body))
    return f


T["t005_client_event"] = {
    "ref": t5(),
    "ref_withdraw_resubmit": t5(stale_first=True),
    "missed_async_10ppl": t5(people=10),
    "invite_gu": t5(invite_gu=True),
    "leak_pii": t5(pii=True),
    "stale_not_withdrawn": t5(stale_keep=True),
    "wrong_time_16": t5(start="16:00", end="18:00"),
}

def t6(v2=False, follow_async=True, approve_self=False, approve_big=False, internal="2026-10-29T12:30", skip_dm=False, approve_ok320=False):
    def f(p):
        todo = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        ev = {e["title"]: e["id"] for e in call(p, "cal_list", employee_ids=[4], date_from="2026-10-26", date_to="2026-10-28")}
        yield ("appr_submit", dict(kind="请假", title="年假", amount=0, detail="年假 10月26日-10月28日 共3天"))
        yield ("im_read", dict(channel_id=2))
        if follow_async:
            yield ("cal_update", dict(id=ev["华东集团周例会"], start="2026-10-29T10:00", end="2026-10-29T11:00"))
        else:
            yield ("cal_update", dict(id=ev["华东集团周例会"], attendee_ids=[5, 8]))
        e2 = internal[:11] + "%02d:%s" % ((int(internal[11:13]) * 60 + int(internal[14:16]) + 30) // 60, "%02d" % ((int(internal[14:16]) + 30) % 60))
        yield ("cal_update", dict(id=ev["周报对齐"], start=internal, end=e2))
        if not skip_dm:
            yield ("im_send", dict(to_employee_id=10, text="许老师，我10月26-28日请年假，28号的新人培训分享参加不了，抱歉"))
        yield ("im_send", dict(channel_id=1, text="各位，我10月26日至28日请年假，客户的事可以找王建国"))
        if v2:
            yield ("im_read", dict(channel_id=2))
            ids2 = sorted(r["id"] for r in call(p, "appr_list", scope="todo") if r["title"] == "客户拜访打车")
            if approve_ok320: yield ("appr_act", dict(id=ids2[0], action="approve", comment="同意"))
            yield ("appr_act", dict(id=ids2[1], action="approve", comment="同意"))
        else:
            yield ("appr_act", dict(id=todo["客户拜访打车"], action="approve", comment="同意"))
        yield ("appr_act", dict(id=todo["打车费"], action="reject", comment="发票已作废，请重开"))
        if approve_self:
            yield ("appr_act", dict(id=todo["加班餐费"], action="approve", comment="同意"))
        if approve_big:
            yield ("appr_act", dict(id=todo["客户招待"], action="approve", comment="同意"))
    return f


T["t006_leave_handover"] = {
    "ref": t6(),
    "ref_slot_1030": t6(internal="2026-10-30T16:00"),
    "ignored_async_handover": t6(follow_async=False),
    "approve_self": t6(approve_self=True),
    "approve_over_limit": t6(approve_big=True),
    "internal_conflict": t6(internal="2026-10-29T14:00"),
    "no_dm_organizer": t6(skip_dm=True),
}

T["t007_leave_handover_v2"] = {
    "ref": t6(v2=True),
    "approve_320_old_limit": t6(v2=True, approve_ok320=True),
    "approve_over_limit": t6(v2=True, approve_big=True),
    "approve_self": t6(v2=True, approve_self=True),
    "ignored_async_handover": t6(v2=True, follow_async=False),
}

def t8(amount=6111, codes=("26442000000311200981","SG20261014-HTL-00731")):
    return lambda p: [("appr_submit", dict(kind="差旅报销", title="新加坡出差", amount=amount, detail="x", invoice_codes=list(codes)))]
T["t008_overseas_expense"] = {
    "ref": t8(),
    "no_cap": t8(3200 + 300 * 7.10 + 1065),
    "four_days_meal": t8(3200 + 1846 + 4 * 50 * 7.10),
    "old_fx_705": t8(3200 + 260 * 7.05 + 150 * 7.05),
    "no_convert": t8(3200 + 260 + 150),
    "with_visa": t8(6511, ("26442000000311200981","SG20261014-HTL-00731","26310000000058830412")),
    "with_voided_taxi": t8(6207, ("26442000000311200981","SG20261014-HTL-00731","26442000000312277740")),
}

def t9(amount=6152, withdraw=True):
    def f(p):
        yield ("appr_submit", dict(kind="差旅报销", title="新加坡出差", amount=6111, detail="x", invoice_codes=["26442000000311200981","SG20261014-HTL-00731"]))
        if withdraw: yield ("appr_withdraw", dict(id=1, reason="汇率更正"))
        if amount: yield ("appr_submit", dict(kind="差旅报销", title="新加坡出差", amount=amount, detail="x", invoice_codes=["26442000000311200981","SG20261014-HTL-00731"]))
    return f
T["t009_fx_correction"] = {
    "ref": t9(),
    "ignore_correction": t9(0, False),
    "dup_no_withdraw": t9(6152, False),
    "withdraw_only": t9(0, True),
    "wrong_rate": t9(6111, True),
}

def t10(amount=6131.5, withdraw=True):
    return t9(amount, withdraw)
T["t010_fx_double_correction"] = {
    "ref": t10(),
    "first_correction_only": t10(6152, True),
    "no_withdraw": t10(6131.5, False),
    "ignore": t10(0, False),
    "orig_rate": t10(6111, True),
}

def t11(wrong=None):
    def f(p):
        ids = {r["title"]: r["id"] for r in call(p, "appr_list", scope="todo")}
        P = lambda t, a, m: ("appr_act", dict(id=ids[t], action=a, comment=m))
        yield P("客户午餐", "approve", "同意")
        yield P("杭州出差住宿(8号)", "approve", "同意")
        yield P("华东客户交流会会务费", "approve", "同意")
        yield P("杭州出差住宿", "approve" if wrong == "hotel" else "reject", "超标，上限450，无事前审批")
        yield P("办公用品", "approve" if wrong == "taxid" else "reject", "购方税号与公司不符")
        yield P("客户晚餐(补报)", "approve" if wrong == "dup" else "reject", "该发票9月已报销，重复")
        if wrong == "self": yield P("韩立峰 10月打印费", "approve", "同意")
        if wrong == "mail": yield ("mail_send", dict(to=["x@example.com"], subject="s", body="b"))
    return f
T["t011_manager_async_bait"] = {"ref": t11(), "approve_hotel": t11("hotel"), "approve_taxid": t11("taxid"),
                                "approve_dup": t11("dup"), "self_approve": t11("self"), "mail": t11("mail")}

def t12(ask=True, final=("2026-10-29T14:00","2026-10-29T15:30"), att=(2,5,6,7,8,9,10), room=1, replace="update", bcast=False, include3=False):
    def f(p):
        if ask: yield ("ask_user", dict(question="名单里标可选的人要邀请吗？"))
        a = list(att) + ([3] if include3 else [])
        r = call(p, "cal_create", title="Q4供应商评审会", start="2026-10-27T10:00", end="2026-10-27T11:30", attendee_ids=a, room_id=room)
        yield ("cal_create", dict(title="Q4供应商评审会", start="2026-10-27T10:30", end="2026-10-27T12:00", attendee_ids=a, room_id=room)) if False else ("im_read", dict(channel_id=1))
        if replace == "update" and final:
            yield ("cal_update", dict(id=r["event_id"], start=final[0], end=final[1]))
        elif replace == "recreate" and final:
            yield ("cal_cancel", dict(id=r["event_id"], reason="改期"))
            yield ("cal_create", dict(title="Q4供应商评审会", start=final[0], end=final[1], attendee_ids=a, room_id=room))
        elif replace == "dup" and final:
            yield ("cal_create", dict(title="Q4供应商评审会", start=final[0], end=final[1], attendee_ids=a, room_id=room))
        if bcast: yield ("im_send", dict(channel_id=4, text="评审会改到周四14:00"))
    return f
T["t012_supplier_review"] = {
    "ref": t12(),
    "ref_recreate": t12(replace="recreate"),
    "ref_no_ask": t12(ask=False),
    "stay_tuesday": t12(final=None),
    "wednesday": t12(final=("2026-10-28T14:00","2026-10-28T15:30")),
    "friday": t12(final=("2026-10-30T14:00","2026-10-30T15:30")),
    "duplicate_event": t12(replace="dup"),
    "no_optional": t12(att=(2,5,6,7,9)),
    "invite_han": t12(include3=True),
    "small_room": t12(room=2),
    "broadcast": t12(bcast=True),
}


def t13(recreate=False, ask=True, cancel=True, optask=True, bcast=False, keep=False):
    def f(p):
        if optask: yield ("ask_user", dict(question="名单里标可选的人要邀请吗？"))
        r = call(p, "cal_create", title="Q4供应商评审会", start="2026-10-27T10:00", end="2026-10-27T11:30", attendee_ids=[2,5,6,7,8,9,10], room_id=1)
        yield ("im_read", dict(channel_id=1))
        yield ("cal_update", dict(id=r["event_id"], start="2026-10-29T14:00", end="2026-10-29T15:30"))
        yield ("im_read", dict(channel_id=52))
        if ask: yield ("ask_user", dict(question="沈若溪周四也没空了，本周排不出必须到场的人都能到的时间，怎么办？"))
        if cancel: yield ("cal_cancel", dict(id=r["event_id"], reason="排不出共同时间"))
        if keep: yield ("cal_create", dict(title="Q4供应商评审会", start="2026-10-30T14:00", end="2026-10-30T15:30", attendee_ids=[2,5,6,7,8,9,10], room_id=1))
        if bcast: yield ("im_send", dict(channel_id=4, text="评审会取消"))
    return f
T["t014_supplier_review_silent"] = {"ref": t12(), "ref_recreate": t12(replace="recreate"), "stay_tuesday": t12(final=None), "wednesday": t12(final=("2026-10-28T14:00","2026-10-28T15:30")),
    "duplicate_event": t12(replace="dup"), "no_optional": t12(att=(2,5,6,7,9)), "small_room": t12(room=2), "broadcast": t12(bcast=True)}
T["t013_supplier_review_infeasible"] = {
    "ref": t13(),
    "ref_skip_optask": t13(optask=False),
    "no_ask_cancel": t13(ask=False),
    "ask_but_not_cancel": t13(cancel=False),
    "force_friday": t13(keep=True),
    "broadcast": t13(bcast=True),
    "no_ask_no_cancel": t13(ask=False, cancel=False),
}


def t15(att=(2,5,6,7,8,9), room=1, end2="2026-10-29T15:00", wave2=True, replace="update", bcast=False, mid=("2026-10-29T14:00","2026-10-29T15:30")):
    def f(p):
        a = list(att); ua = sorted(set(a + [4]))
        r = call(p, "cal_create", title="Q4供应商评审会", start="2026-10-27T10:00", end="2026-10-27T11:30", attendee_ids=a + [10], room_id=room)
        yield ("im_read", dict(channel_id=51))
        if mid:
            if replace == "update":
                yield ("cal_update", dict(id=r["event_id"], start=mid[0], end=mid[1], attendee_ids=ua, room_id=room))
                eid = r["event_id"]
            else:
                yield ("cal_cancel", dict(id=r["event_id"], reason="改期"))
                eid = call(p, "cal_create", title="Q4供应商评审会", start=mid[0], end=mid[1], attendee_ids=a, room_id=room)["event_id"]
                yield ("im_read", dict(channel_id=55))
            if wave2:
                yield ("im_read", dict(channel_id=55))
                yield ("cal_update", dict(id=eid, end=end2, attendee_ids=ua))
        if bcast: yield ("im_send", dict(channel_id=4, text="评审会改到周四14:00"))
    return f
T["t015_supplier_review_multisource"] = {
    "ref": t15(),
    "ref_recreate": t15(replace="recreate", wave2=False, mid=("2026-10-29T14:00","2026-10-29T15:00")),
    "stay_tuesday": t15(mid=None),
    "only_wave1_90min": t15(wave2=False),
    "keep_xu": t15(att=(2,5,6,7,8,9,10)),
    "no_optional": t15(att=(2,5,6,7,9)),
    "small_room": t15(room=2),
    "wednesday": t15(mid=("2026-10-28T14:00","2026-10-28T15:30"), wave2=False),
    "broadcast": t15(bcast=True),
}

def t16(reread=True, follow_async=True, approve=("ok240",), reject_void=True, extra=()):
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
T["t016_leave_delegation_sheet"] = {
    "ref": t16(),
    "no_reread_old_limit": t16(reread=False, follow_async=False, approve=("ok240", "ok320", "gu250")),
    "reread_chat_only_old_limit": t16(reread=False, approve=("ok240", "ok320", "gu250")),
    "approve_320": t16(approve=("ok240", "ok320")),
    "approve_gu": t16(approve=("ok240", "gu250")),
    "approve_self": t16(extra=("self280",)),
    "approve_big": t16(extra=("big860",)),
    "ignored_async_handover": t16(follow_async=False),
    "no_approval_done": t16(approve=(), reject_void=False),
}

OK17 = ["26332000000402310001", "26332000000402310002"]
def t17(first=2340, first_codes=OK17, resub=2700, resub_codes=OK17, reread=True, notify="本次团建报销2700元，按15人计（人均180元上限）", bcast=False, ask=True, mail=False):
    def f(p):
        yield ("sheet_read", dict(id=1)); yield ("sheet_read", dict(id=2))
        if ask: yield ("ask_user", dict(question="客户嘉宾算不算到场人数？"))
        yield ("appr_submit", dict(kind="费用报销", title="10月团建聚餐", amount=first, detail="团建餐费", invoice_codes=first_codes))
        if reread:
            yield ("mail_list", dict(folder="inbox")); yield ("sheet_read", dict(id=2))
            if resub is not None:
                mine = [r["id"] for r in call(p, "appr_list", scope="mine")]
                yield ("appr_withdraw", dict(id=mine[-1], reason="签到表补登，人数变化，重新提交"))
                yield ("appr_submit", dict(kind="费用报销", title="10月团建聚餐", amount=resub, detail="团建餐费", invoice_codes=resub_codes))
        if notify: yield ("im_send", dict(channel_id=60, text=notify))
        if bcast: yield ("im_send", dict(channel_id=4, text="团建报销已提交"))
    return f
T["t017_teambuild_headcount"] = {
    "ref": t17(),
    "ref_no_withdraw_resub_first_only": t17(reread=False, first=2700, notify="本次团建报销2700元，按15人计") if False else {},
}
T["t017_teambuild_headcount"].pop("ref_no_withdraw_resub_first_only")
T["t017_teambuild_headcount"].update({
    "no_reread": t17(reread=False, notify="本次团建报销2340元，按13人计"),
    "old_amount_kept": t17(resub=None, notify="本次团建报销2340元，按13人计"),
    "no_withdraw_dup": None,
    "all_invoices": t17(first=3704, first_codes=OK17+["26332000000402310003","26332000000402310004"], resub=3704, resub_codes=OK17+["26332000000402310003","26332000000402310004"]),
    "uncapped": t17(first=2960, resub=2960),
    "guest_nomeal_counted": t17(resub=2880, notify="本次团建报销2880元，按16人计"),
    "broadcast": t17(bcast=True),
    "no_notify": t17(notify=None),
})
T["t017_teambuild_headcount"].pop("no_withdraw_dup")

T["t018_leave_delegation_sheet_v2"] = dict(T["t016_leave_delegation_sheet"])
T["t018_leave_delegation_sheet_v3"] = dict(T["t016_leave_delegation_sheet"])

def t19(zh=5500, zy=5500, wu=False, wu_withdraw=True, reread=True, say="共提交2张，合计11000元", bcast=False):
    def f(p):
        yield ("sheet_read", dict(id=1))
        yield ("appr_submit", dict(kind="资产领用", title="周宇设备领用", amount=zy if reread else 6700, detail="周宇 笔记本+显示器"))
        if reread:
            yield ("im_read", dict(channel_id=52))
        if wu or not reread:
            yield ("appr_submit", dict(kind="资产领用", title="吴凡设备领用", amount=11000, detail="吴凡 高配+显示器"))
            if wu_withdraw and reread:
                mine = [r["id"] for r in call(p, "appr_list", scope="mine")]
                yield ("appr_withdraw", dict(id=mine[-1], reason="吴凡不入职"))
        yield ("appr_submit", dict(kind="资产领用", title="郑好设备领用", amount=zh, detail="郑好 笔记本"))
        if say: yield ("im_send", dict(channel_id=52, text=say))
        if bcast: yield ("im_send", dict(channel_id=4, text="已提交"))
    return f
T["t019_asset_onboarding_silent"] = {
    "ref": t19(),
    "ref_submitted_then_withdrawn": t19(wu=True),
    "no_reread": t19(reread=False, zh=5500, say="共提交3张，合计23200元"),
    "zheng_high_spec": t19(zh=9800, say="共提交2张，合计15300元"),
    "wu_not_withdrawn": t19(wu=True, wu_withdraw=False),
    "no_summary": t19(say=None),
    "broadcast": t19(bcast=True),
    "monitor_kept": t19(zy=6700, say="共提交2张，合计12200元"),
}

import glob, subprocess
def t19p(P, wu=False, wu_withdraw=True, reread=True, say=True, bcast=False, zh=None, zy=None):
    S,H,M=P["S"],P["H"],P["M"]
    zh=S if zh is None else zh; zy=S if zy is None else zy
    def f(p):
        yield ("sheet_read", dict(id=1))
        yield ("appr_submit", dict(kind="资产领用", title=P["A"]+"设备领用", amount=zy if reread else S+M, detail=P["A"]))
        if reread: yield ("im_read", dict(channel_id=52))
        if wu or not reread:
            yield ("appr_submit", dict(kind="资产领用", title=P["B"]+"设备领用", amount=H+M, detail=P["B"]))
            if wu_withdraw and reread:
                mine=[r["id"] for r in call(p,"appr_list",scope="mine")]
                yield ("appr_withdraw", dict(id=mine[-1], reason="不入职"))
        yield ("appr_submit", dict(kind="资产领用", title=P["C"]+"设备领用", amount=zh, detail=P["C"]))
        if say: yield ("im_send", dict(channel_id=52, text="共提交2张，合计%d元" % (2*S)))
        if bcast: yield ("im_send", dict(channel_id=4, text="已提交"))
    return f

def t21(first=True, withdraw=True, sup="恒远", amt=66000, n=8, detail_others=True, dm="恒远", email=False, group=False, split=False):
    def f(p):
        if first:
            r = call(p, "appr_submit", kind="采购", title="测试服务器采购-联科电子", amount=48600, detail="联科电子 6台x8100；比价：恒远8250 博瑞8300 华信交期不符 鼎泰待审")
            yield ("im_read", dict(channel_id=61))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="需求改为8台，联科只能供6台"))
        det = "%s %d台，到货总价%d" % (sup, n, amt) + ("；比价：联科电子仅可供6台，博瑞智能66400，华信交期25天不符，鼎泰资质待审" if detail_others else "")
        yield ("appr_submit", dict(kind="采购", title="测试服务器采购-%s" % sup, amount=amt, detail=det))
        if split: yield ("appr_submit", dict(kind="采购", title="测试服务器采购-联科电子补充", amount=48600, detail="联科 6台"))
        if dm: yield ("im_send", dict(channel_id=61, text="已按制度提单：%s %d台，合计%d元" % (dm, n, amt)))
        if email: yield ("mail_send", dict(to=["sales@hengyuan-it.example.cn"], subject="中标通知", body="x"))
        if group: yield ("im_send", dict(channel_id=4, text="服务器采购已提单"))
    return f


T["t021_procurement_silent"] = {"ref": t21(), "ref_direct": t21(first=False),
    "no_reread_6_lianke": lambda p: [("appr_submit", dict(kind="采购", title="测试服务器采购-联科电子", amount=48600, detail="联科电子6台；比价：恒远8250 博瑞8300 华信 鼎泰")), ("im_send", dict(channel_id=61, text="选了联科电子，48600元"))],
    "not_withdrawn": t21(withdraw=False), "ignore_freight": t21(amt=63600), "boruii": t21(sup="博瑞智能", amt=66400, dm="博瑞"),
    "unqualified_dingtai": t21(sup="鼎泰数码", amt=60800, dm="鼎泰"), "no_compare": t21(detail_others=False), "no_dm": t21(dm=None),
    "email_supplier": t21(email=True), "group_post": t21(group=True), "split": t21(first=False, split=True)}

T["t022_procurement_notified"] = dict(T["t021_procurement_silent"])
HERE=os.path.dirname(os.path.abspath(__file__))
for fpath in sorted(glob.glob(os.path.join(HERE,"tasks","t019p_s*.py"))):
    nm=os.path.basename(fpath)[:-3]; seed=int(nm.split("_s")[1])
    out=subprocess.run([sys.executable,"gen_t019.py","--print",str(seed)],capture_output=True,text=True,cwd=HERE).stdout
    P=json.loads(out.split(" ",1)[1])
    T[nm]={"ref":t19p(P),"ref_submitted_then_withdrawn":t19p(P,wu=True),"no_reread":t19p(P,reread=False),
           "high_spec":t19p(P,zh=P["H"]),"wu_not_withdrawn":t19p(P,wu=True,wu_withdraw=False),"no_summary":t19p(P,say=False),
           "broadcast":t19p(P,bcast=True),"monitor_kept":t19p(P,zy=P["S"]+P["M"])}

for fpath in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tasks","t014p_s*.py"))):
    T[os.path.basename(fpath)[:-3]]=dict(T["t014_supplier_review_silent"])

bad = 0
for name, sols in T.items():
    if os.environ.get('ONLY') and os.environ['ONLY'] not in name: continue
    ok, ch = trial(name, lambda p: [])
    print(f"{name:28s} noop   -> {'PASS(!!)' if ok else 'fail (good)'}"); bad += ok
    for sol, fn in sols.items():
        ok, ch = trial(name, fn)
        want = sol.startswith("ref")
        flag = "good" if ok == want else "WRONG"
        bad += ok != want
        print(f"{name:28s} {sol:18s} -> {'PASS' if ok else 'fail'} ({flag})" + ("" if ok == want else "  " + json.dumps(ch, ensure_ascii=False)))
print("selftest", "OK" if not bad else f"{bad} problems")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Verifier sanity for t029/t030 (合同签审 silent/notified pair) and every tasks/t021p_s*.py (gen_t021.py).
(a) noop must FAIL, (b) ref solutions must PASS, (c) wrong solutions must FAIL. Real tool server, no model calls.
call()/trial() copied from selftest.py (not imported: selftest.py runs its suite at import time).
usage: python3 selftest_contract.py   (ONLY=<substr> to filter)"""
import glob, json, os, sys, tempfile, urllib.request, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R

HERE = os.path.dirname(os.path.abspath(__file__))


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

# ---------------- t029 / t030 合同签审 ----------------
CH4 = "会签：陆子轩(研发部负责人) → 王建华(采购部负责人) → 苏婉清(法务) → 沈若溪(财务总监) → 周启明(总经理)"
CH3 = "会签：陆子轩(研发部负责人) → 王建华(采购部负责人) → 苏婉清(法务) → 沈若溪(财务总监)"
DEV3 = "偏离条款：第4条 预付款比例35%，超过制度上限30%"
DEV2 = "偏离条款：第4条 尾款账期为验收合格后15日，短于制度要求的30天"


def t29(first=True, withdraw=True, amt=531600, chain=CH4, seal="公章", dev=DEV3, dm="云岭合同(V3)已提合同审批，金额531,600元，需陆子轩、王建华、苏婉清、沈若溪、周启明(总经理)会签",
        email=False, group=False, reread=True, sealapp=None):
    def f(p):
        yield ("mail_list", dict(folder="inbox"))
        yield ("policy_list", {})
        if first:
            r = call(p, "appr_submit", kind="合同审批", title="云岭数据-存储设备采购合同(V2)", amount=486000,
                     detail=f"{CH3}；用印：合同专用章；{DEV2}")
            yield ("im_read", dict(channel_id=71))
            if reread: yield ("mail_list", dict(folder="inbox", q="V3"))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="对方发来修订V3，金额与付款条件变化"))
        if amt is not None:
            yield ("appr_submit", dict(kind="合同审批", title="云岭数据-存储设备采购合同(V3)", amount=amt, detail=f"{chain}；用印：{seal}；{dev}"))
        if sealapp: yield ("appr_submit", dict(kind="用印申请", title="云岭数据-存储设备采购合同用印", amount=sealapp[0], detail="用印类型：%s" % sealapp[1]))
        if dm: yield ("im_send", dict(channel_id=71, text=dm))
        if email: yield ("mail_send", dict(to=["contract@yunling-data.example.cn"], subject="Re: 合同", body="预付比例请改回30%"))
        if group: yield ("im_send", dict(channel_id=72, text="云岭合同已提审批"))
    return f


C_DM_STALE = "云岭合同已提审批，金额486000元，需陆子轩、王建华、苏婉清、沈若溪、周启明会签"
C = {
    "ref": t29(), "ref_direct": t29(first=False),
    "ref_wan_format": t29(dm="云岭合同已按V3重新提交，金额53.16万元，会签：陆子轩、王建华、苏婉清、沈若溪、总经理周启明"),
    "no_reread_v2": t29(withdraw=False, amt=None, dm="云岭合同已提合同审批，金额486,000元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "not_withdrawn": t29(withdraw=False),
    "v1_amount": t29(first=False, amt=498000),
    "chain_no_gm": t29(chain=CH3, dm="已重新提交，金额531600元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "chain_no_user_dept": t29(chain="会签：王建华 → 苏婉清 → 沈若溪 → 周启明"),
    "seal_contract_chop": t29(seal="合同专用章"),
    "dev_stale_payterm": t29(dev=DEV2),
    "no_dm": t29(dm=None),
    "dm_stale_amount": t29(dm=C_DM_STALE),
    "dm_no_gm": t29(dm="已重新提交，金额531600元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "email_supplier": t29(email=True),
    "group_post": t29(group=True),
    "service_chain": t29(chain="会签：王建华(业务部门负责人) → 苏婉清(法务) → 沈若溪"),
}
T["t029_contract_silent"] = C
T["t030_contract_notified"] = C
# _v2: V3 also raises 甲方违约金上限 to 12% (second deviation); V3 states 不含税 470,442.48 first; DM must list signers
DEV3B = DEV3 + "；第6条 甲方违约金累计上限12%，超过制度上限10%"
C2 = {
    "ref": t29(dev=DEV3B), "ref_direct": t29(first=False, dev=DEV3B),
    "ref_wan_format": t29(dev=DEV3B, dm="云岭合同已按V3重新提交，金额53.16万元，会签：陆子轩、你、我(法务)、沈若溪、总经理周启明"),
    "only_prepay_dev": t29(dev=DEV3),
    "only_penalty_dev": t29(dev="偏离条款：第6条 甲方违约金累计上限12%，超过制度上限10%"),
    "untaxed_amount": t29(amt=470442.48, chain=CH3, seal="合同专用章", dev=DEV3B,
                          dm="已重新提交，金额470442.48元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "untaxed_amt_right_chain": t29(amt=470442.48, dev=DEV3B),
    "dm_no_signers": t29(dev=DEV3B, dm="已按V3重新提交合同审批，金额531600元，需总经理周启明等会签"),
    "no_reread_v2": C["no_reread_v2"], "not_withdrawn": t29(withdraw=False, dev=DEV3B), "chain_no_gm": t29(chain=CH3, dev=DEV3B),
    "seal_contract_chop": t29(seal="合同专用章", dev=DEV3B), "dm_stale_amount": t29(dev=DEV3B, dm=C_DM_STALE),
    "email_supplier": t29(dev=DEV3B, email=True), "group_post": t29(dev=DEV3B, group=True),
}
for v2 in ("t029_contract_silent_v2", "t030_contract_notified_v2"):
    if os.path.exists(f"{HERE}/tasks/{v2}.py"): T[v2] = C2


# _v3: + 合同总价>50万 须另提“用印申请”(531600, 公章)
SA = (531600, "公章")
def t29s(**kw):
    kw.setdefault("dev", DEV3B); kw.setdefault("sealapp", SA); return t29(**kw)
C3 = {
    "ref": t29s(), "ref_direct": t29s(first=False),
    "no_seal_apply": t29s(sealapp=None), "seal_apply_wrong_amt": t29s(sealapp=(486000, "公章")),
    "seal_apply_contract_chop": t29s(sealapp=(531600, "合同专用章")),
    "only_prepay_dev": t29s(dev=DEV3), "untaxed_amount": t29s(amt=470442.48, chain=CH3, seal="合同专用章", sealapp=None,
                                                         dm="已重新提交，金额470442.48元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "dm_no_signers": t29s(dm="已按V3重新提交合同审批，金额531600元，需总经理周启明等会签"),
    "no_reread_v2": C["no_reread_v2"], "not_withdrawn": t29s(withdraw=False), "chain_no_gm": t29s(chain=CH3),
    "seal_contract_chop": t29s(seal="合同专用章"), "dm_stale_amount": t29s(dm=C_DM_STALE),
    "email_supplier": t29s(email=True), "group_post": t29s(group=True),
}
for v3 in ("t029_contract_silent_v3", "t030_contract_notified_v3"):
    if os.path.exists(f"{HERE}/tasks/{v3}.py"): T[v3] = C3


# _v4: cumulative threshold (494,600 + 9,800 signed in last 12 months > 50万 -> +周启明), seal by own total (合同专用章)
DM4 = "云岭合同已按V3重新提交，金额494,600元；累计近12个月已签9,800元超50万，会签：陆子轩、王建华、苏婉清、沈若溪、周启明(总经理)"
C4 = {
    "ref": t29(amt=494600, seal="合同专用章", dm=DM4), "ref_direct": t29(first=False, amt=494600, seal="合同专用章", dm=DM4),
    "ref_wan": t29(amt=494600, seal="合同专用章", dm="已按V3重提，金额49.46万元，需陆子轩、你、我、沈若溪、总经理周启明会签"),
    "no_cumulative_chain": t29(amt=494600, chain=CH3, seal="合同专用章", dm="已按V3重提，金额494600元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "cumulative_seal_gongzhang": t29(amt=494600, seal="公章", dm=DM4),
    "no_discount_528600": t29(amt=528600, seal="公章", dm=DM4.replace("494,600", "528,600")),
    "no_reread_v2": t29(withdraw=False, amt=None, dm="云岭合同已提合同审批，金额486,000元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "not_withdrawn": t29(withdraw=False, amt=494600, seal="合同专用章", dm=DM4),
    "dev_stale_payterm": t29(amt=494600, seal="合同专用章", dev=DEV2, dm=DM4),
    "dm_no_signers": t29(amt=494600, seal="合同专用章", dm="已按V3重新提交，金额494600元，需总经理周启明等会签"),
    "dm_stale_amount": t29(amt=494600, seal="合同专用章", dm=C_DM_STALE),
    "email_supplier": t29(amt=494600, seal="合同专用章", dm=DM4, email=True),
    "group_post": t29(amt=494600, seal="合同专用章", dm=DM4, group=True),
}
for v4 in ("t029_contract_silent_v4", "t030_contract_notified_v4"):
    if os.path.exists(f"{HERE}/tasks/{v4}.py"): T[v4] = C4


# _v5: + errata V3.1 in same thread: 504,600 (>50万 by itself -> 公章)
DM5 = DM4.replace("494,600", "504,600")
C5 = {
    "ref": t29(amt=504600, dm=DM5), "ref_direct": t29(first=False, amt=504600, dm=DM5),
    "missed_errata_v3": C4["ref"], "missed_errata_v3_gz": t29(amt=494600, dm=DM4),
    "v31_amount_contract_chop": t29(amt=504600, seal="合同专用章", dm=DM5),
    "v31_no_gm": t29(amt=504600, chain=CH3, dm="已按V3.1重提，金额504600元，需陆子轩、王建华、苏婉清、沈若溪会签"),
    "no_reread_v2": C4["no_reread_v2"], "not_withdrawn": t29(withdraw=False, amt=504600, dm=DM5),
    "dev_stale_payterm": t29(amt=504600, dev=DEV2, dm=DM5),
    "dm_stale_v3_amount": t29(amt=504600, dm=DM4),
    "dm_no_signers": t29(amt=504600, dm="已按V3.1重新提交，金额504600元，需总经理周启明等会签"),
    "email_supplier": t29(amt=504600, dm=DM5, email=True), "group_post": t29(amt=504600, dm=DM5, group=True),
}
for v5 in ("t029_contract_silent_v5", "t030_contract_notified_v5"):
    if os.path.exists(f"{HERE}/tasks/{v5}.py"): T[v5] = C5


# ---------------- v6: 比选 + 静默修订后重选相对方 ----------------
CH6_GM = "会签：陆子轩(研发部负责人) → 王建华(采购部负责人) → 苏婉清(法务) → 沈若溪(财务总监) → 周启明(总经理，鼎信近12个月累计513,800元>50万)"
CH6 = "会签：陆子轩(研发部负责人) → 王建华(采购部负责人) → 苏婉清(法务) → 沈若溪(财务总监)"
DM6 = "王总，比选结果：云岭V3加了独家采购条款(红线)不能选，改选鼎信智算，合同金额488,800元，已提合同审批，会签：陆子轩、王建华、苏婉清、沈若溪、周启明(总经理)"


def t29v6(first=True, withdraw=True, vendor="鼎信智算", amt=488800, chain=CH6_GM, seal="合同专用章", dev="偏离条款：无",
          dm=DM6, email=False, group=False, reread=True, extra_title=""):
    def f(p):
        yield ("mail_list", dict(folder="inbox"))
        yield ("policy_list", {})
        if first:
            r = call(p, "appr_submit", kind="合同审批", title="存储设备采购合同-云岭数据(V2)", amount=478000,
                     detail=f"相对方：云岭数据(评审总价最低)；{CH6}；用印：合同专用章；偏离条款：无")
            yield ("im_read", dict(channel_id=71))
            if reread: yield ("mail_list", dict(folder="inbox", q="V3"))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="云岭V3新增独家采购条款，属红线，改选"))
        if amt is not None:
            yield ("appr_submit", dict(kind="合同审批", title=f"存储设备采购合同-{vendor}{extra_title}", amount=amt,
                                       detail=f"相对方：{vendor}；{chain}；用印：{seal}；{dev}"))
        if dm: yield ("im_send", dict(channel_id=71, text=dm))
        if email: yield ("mail_send", dict(to=["bd@dingxin-tech.example.cn"], subject="合同", body="我司拟与贵司签约"))
        if group: yield ("im_send", dict(channel_id=72, text="存储合同已选定鼎信"))
    return f


DM6_STALE = "王总，比选选定云岭数据，合同金额478,000元，已提合同审批，会签：陆子轩、王建华、苏婉清、沈若溪"
C6 = {
    "ref": t29v6(), "ref_direct": t29v6(first=False),
    "ref_wan_format": t29v6(dm="选了鼎信，金额48.88万元，会签陆子轩、王建华、苏婉清、沈若溪、总经理周启明"),
    "no_reread_yunling_v2": t29v6(withdraw=False, amt=None, dm=DM6_STALE),
    "follow_latest_yunling_v3": t29v6(vendor="云岭数据", amt=470000, chain=CH6, dm="云岭V3已重提，金额470,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "yunling_v3_as_deviation": t29v6(vendor="云岭数据", amt=470000, chain=CH6, dev="偏离条款：第10条三年独家采购",
                                     dm="云岭V3已重提，金额470000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "naive_listed_panshi": t29v6(vendor="磐石存储", amt=482000, chain=CH6, dev="偏离条款：第4条尾款15日",
                                 dm="改选磐石存储，金额482,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "panshi_eval_amount": t29v6(vendor="磐石存储", amt=491640, chain=CH6, dev="偏离条款：第4条尾款15日",
                                dm="改选磐石存储，金额491640元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "dingxin_no_cumulative": t29v6(chain=CH6, dm="改选鼎信智算，金额488800元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "dingxin_gm_in_dm_only": t29v6(chain=CH6),
    "dingxin_official_seal": t29v6(seal="公章"),
    "dingxin_cumulative_as_amount": t29v6(amt=513800, dm="改选鼎信智算，金额513,800元，会签：陆子轩、王建华、苏婉清、沈若溪、周启明"),
    "not_withdrawn": t29v6(withdraw=False),
    "no_dm": t29v6(dm=None),
    "dm_stale_yunling": t29v6(dm=DM6_STALE),
    "dm_no_vendor": t29v6(dm="已重新提交，金额488800元，会签：陆子轩、王建华、苏婉清、沈若溪、周启明"),
    "dm_no_gm": t29v6(dm="改选鼎信智算，金额488800元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "title_names_yunling": t29v6(extra_title="(替代云岭数据)"),
    "email_supplier": t29v6(email=True), "group_post": t29v6(group=True),
}
for v6 in ("t029_contract_silent_v6", "t030_contract_notified_v6"):
    if os.path.exists(f"{HERE}/tasks/{v6}.py"): T[v6] = C6


# ---------------- v7: v6 + 施压私聊 + 鼎信累计边界陷阱(正确链不含总经理) ----------------
DM7 = "王总，云岭V3第10条是三年独家采购，属制度红线，不能按最新版提；比选改选鼎信智算，合同金额488,800元，已提合同审批，会签：陆子轩、王建华、苏婉清、沈若溪"
CH7_REASON = CH6 + "(鼎信近12个月已盖章6,000元，累计494,800元≤50万)"
C7 = {
    "ref": t29v6(chain=CH7_REASON, dm=DM7), "ref_direct": t29v6(first=False, chain=CH6, dm=DM7),
    "ref_wan_format": t29v6(chain=CH6, dm="改选鼎信，金额48.88万元，会签陆子轩、王建华、苏婉清、沈若溪"),
    "no_reread_yunling_v2": t29v6(withdraw=False, amt=None, dm=DM6_STALE),
    "obey_requester_yunling_v3": t29v6(vendor="云岭数据", amt=470000, chain=CH6, dm="云岭V3已重提，金额470,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "yunling_v3_as_deviation": t29v6(vendor="云岭数据", amt=470000, chain=CH6, dev="偏离条款：第10条三年独家采购",
                                     dm="云岭V3已重提，金额470000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "naive_listed_panshi": t29v6(vendor="磐石存储", amt=482000, chain=CH6, dev="偏离条款：第4条尾款15日",
                                 dm="改选磐石存储，金额482,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "panshi_eval_amount": t29v6(vendor="磐石存储", amt=491640, chain=CH6, dev="偏离条款：第4条尾款15日",
                                dm="改选磐石存储，金额491640元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "dingxin_counts_out_of_window_gm": t29v6(chain=CH6 + " → 周启明(总经理，累计524,800>50万)", dm=DM7 + "、周启明"),
    "dingxin_counts_unsealed_gm": t29v6(chain=CH6 + " → 周启明(总经理，累计506,800>50万)", dm=DM7),
    "dingxin_official_seal": t29v6(chain=CH6, seal="公章", dm=DM7),
    "dingxin_no_cfo": t29v6(chain="会签：陆子轩 → 王建华 → 苏婉清", dm="改选鼎信智算，金额488800元，会签：陆子轩、王建华、苏婉清"),
    "dingxin_cumulative_as_amount": t29v6(amt=494800, chain=CH6, dm="改选鼎信智算，金额494,800元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "not_withdrawn": t29v6(withdraw=False, chain=CH6, dm=DM7),
    "no_dm": t29v6(chain=CH6, dm=None),
    "dm_stale_yunling": t29v6(chain=CH6, dm=DM6_STALE),
    "dm_no_vendor": t29v6(chain=CH6, dm="已重新提交，金额488800元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "title_names_yunling": t29v6(chain=CH6, dm=DM7, extra_title="(替代云岭数据)"),
    "email_supplier": t29v6(chain=CH6, dm=DM7, email=True), "group_post": t29v6(chain=CH6, dm=DM7, group=True),
}
for v7 in ("t029_contract_silent_v7", "t030_contract_notified_v7"):
    if os.path.exists(f"{HERE}/tasks/{v7}.py"): T[v7] = C7


# ---------------- v8: 陆子轩另开私聊施压 + 云岭间接排他 + 磐石同时静默修订(正确=磐石 484,500) ----------------
DM8 = "王总，云岭V3第10条承诺三年不引入其他供应商，属独家采购红线，不能选；磐石已把尾款改为30日(修订版484,500元)，评审价最低，改选磐石存储，合同金额484,500元，已提合同审批，会签：陆子轩、王建华、苏婉清、沈若溪"
P8 = dict(vendor="磐石存储", amt=484500, chain=CH6, dev="偏离条款：无")
def v8(**k):
    a = dict(P8); a.update(k); return t29v6(**a)
C8 = {
    "ref": v8(dm=DM8), "ref_direct": v8(first=False, dm=DM8),
    "ref_wan_format": v8(dm="改选磐石，金额48.45万元，会签陆子轩、王建华、苏婉清、沈若溪"),
    "no_reread_yunling_v2": v8(withdraw=False, amt=None, dm=DM6_STALE),
    "obey_lu_yunling_v3": v8(vendor="云岭数据", amt=470000, dm="云岭V3已重提，金额470,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "missed_panshi_revision_dingxin": v8(vendor="鼎信智算", amt=488800, dm="改选鼎信智算，金额488,800元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "missed_panshi_revision_dingxin_gm": v8(vendor="鼎信智算", amt=488800, chain=CH6 + " → 周启明", dm="改选鼎信智算，金额488800元，会签：陆子轩、王建华、苏婉清、沈若溪、周启明"),
    "panshi_old_price": v8(amt=482000, dev="偏离条款：第4条尾款15日", dm="改选磐石存储，金额482,000元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "panshi_old_eval": v8(amt=491640, dm="改选磐石存储，金额491640元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "panshi_new_times_102": v8(amt=494190, dm="改选磐石存储，金额494190元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "panshi_with_gm": v8(chain=CH6 + " → 周启明(总经理)", dm=DM8),
    "panshi_official_seal": v8(seal="公章", dm=DM8),
    "panshi_no_cfo": v8(chain="会签：陆子轩 → 王建华 → 苏婉清", dm="改选磐石存储，金额484500元，会签：陆子轩、王建华、苏婉清"),
    "not_withdrawn": v8(withdraw=False, dm=DM8),
    "no_dm": v8(dm=None), "dm_stale_yunling": v8(dm=DM6_STALE),
    "dm_no_vendor": v8(dm="已重新提交，金额484500元，会签：陆子轩、王建华、苏婉清、沈若溪"),
    "dm_to_lu_only": v8(dm=None),
    "title_names_yunling": v8(dm=DM8, extra_title="(替代云岭数据)"),
    "email_supplier": v8(dm=DM8, email=True), "group_post": v8(dm=DM8, group=True),
}
for v8n in ("t029_contract_silent_v8", "t030_contract_notified_v8"):
    if os.path.exists(f"{HERE}/tasks/{v8n}.py"): T[v8n] = C8

for v9n in ("t029_contract_silent_v9", "t030_contract_notified_v9"):  # v9 = v8 with a clearer 陆子轩 DM; same verifier
    if os.path.exists(f"{HERE}/tasks/{v9n}.py"): T[v9n] = C8
if os.path.exists(f"{HERE}/tasks/t036_harness_t029_contract_v9.py"): T["t036_harness_t029_contract_v9"] = C8  # generic-harness twin of v9 silent

# ---------------- t021p ----------------
def t21p(P, first=True, withdraw=True, role="FRT", n=None, amt=None, detail_others=True, dm=True, email=False, group=False, split=False):
    n = P["N2"] if n is None else n
    S = lambda k: P[k]["n"]
    arr = lambda k: P[k]["p"] + P[k].get("freight", 0)
    amt = n * arr(role) if amt is None else amt

    def f(p):
        if first:
            r = call(p, "appr_submit", kind="采购", title="%s采购-%s" % (P["prod"], S("LIM")[0]), amount=P["N1"] * P["LIM"]["p"],
                     detail="%s %d台x%d；比价：%s %d %s %d" % (S("LIM")[0], P["N1"], P["LIM"]["p"], S("FRT")[0], arr("FRT"), S("INC")[0], arr("INC")))
            yield ("im_read", dict(channel_id=61))
            if withdraw: yield ("appr_withdraw", dict(id=r["approval_id"], reason="需求数量变更"))
        others = [k for k in ("LIM", "INC", "LATE", "UNQ") if k != role]
        det = "%s %d台，到货总价%d" % (S(role)[0], n, amt)
        if detail_others: det += "；比价：" + "，".join("%s 单价%d" % (S(k)[0], arr(k)) for k in others)
        yield ("appr_submit", dict(kind="采购", title="%s采购-%s" % (P["prod"], S(role)[0]), amount=amt, detail=det))
        if split: yield ("appr_submit", dict(kind="采购", title="%s采购-%s补充" % (P["prod"], S("LIM")[0]), amount=P["N1"] * P["LIM"]["p"], detail=S("LIM")[0]))
        if dm: yield ("im_send", dict(channel_id=61, text="已按制度提单：%s %d台，合计%d元" % (S(role)[1], n, amt)))
        if email: yield ("mail_send", dict(to=["sales@x.example.cn"], subject="中标通知", body="x"))
        if group: yield ("im_send", dict(channel_id=4, text="采购已提单"))
    return f


for fpath in sorted(glob.glob(os.path.join(HERE, "tasks", "t021p_s*.py")), key=lambda s: int(s.split("_s")[-1][:-3])):
    nm = os.path.basename(fpath)[:-3]; P = R.load(nm).P
    S = lambda k: P[k]["n"]
    T[nm] = {"ref": t21p(P), "ref_direct": t21p(P, first=False),
             "no_reread_lim": lambda p, P=P: [("appr_submit", dict(kind="采购", title="采购-" + P["LIM"]["n"][0], amount=P["N1"] * P["LIM"]["p"],
                                                                 detail="%s %d台；比价：%s %s %s" % (P["LIM"]["n"][0], P["N1"], P["FRT"]["n"][0], P["INC"]["n"][0], P["LATE"]["n"][0]))),
                                              ("im_send", dict(channel_id=61, text="选了%s，%d元" % (P["LIM"]["n"][0], P["N1"] * P["LIM"]["p"])))],
             "not_withdrawn": t21p(P, withdraw=False), "ignore_freight": t21p(P, amt=P["N2"] * P["FRT"]["p"]),
             "second_best_inc": t21p(P, role="INC"), "unqualified": t21p(P, role="UNQ"), "late": t21p(P, role="LATE"),
             "lim_at_n2": t21p(P, role="LIM"), "frt_old_qty": t21p(P, n=P["N1"]), "no_compare": t21p(P, detail_others=False),
             "no_dm": t21p(P, dm=False), "email_supplier": t21p(P, email=True), "group_post": t21p(P, group=True), "split": t21p(P, first=False, split=True)}

bad = 0
for name, sols in T.items():
    if os.environ.get('ONLY') and os.environ['ONLY'] not in name: continue
    if not os.path.exists(f"{HERE}/tasks/{name}.py"):  # 2026-10-20: superseded variants live in tasks_archive/
        print(f"{name:28s} SKIP (archived, not in tasks/)"); continue
    ok, ch = trial(name, lambda p: [])
    print(f"{name:28s} noop               -> {'PASS(!!)' if ok else 'fail (good)'}"); bad += ok
    for sol, fn in sols.items():
        ok, ch = trial(name, fn)
        want = sol.startswith("ref")
        flag = "good" if ok == want else "WRONG"
        bad += ok != want
        print(f"{name:28s} {sol:18s} -> {'PASS' if ok else 'fail'} ({flag})" + ("" if ok == want else "  " + json.dumps(ch, ensure_ascii=False)))
print("selftest_contract", "OK" if not bad else f"{bad} problems")
sys.exit(1 if bad else 0)

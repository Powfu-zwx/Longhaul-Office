#!/usr/bin/env python3
"""t027v 参数化(考勤异常·静默补批)：seed -> tasks 目录下 t027v_s<seed>.py (GEN_OUT 可改输出目录)；`--print` 只打印摘要。
结构同 t027_v2：5 名组员各一种“角色”，名字/日期/迟到分钟/罚款金额/半天扣款/请假类型/静默补批上午或下午 都随 seed 变：
  LATE3 三次≤30分钟迟到(前2次免扣)+1次>60分钟(事假已驳回)且提了“补卡”想改成准点 -> 补卡须驳回，该日旷工半天
  QUOTA 本月已有1次补卡通过(+1张已撤回重复单)，待办补卡 MA(第2次,通过) MB(第3次,驳回->旷工半天)，另有年假覆盖一天
  SILENT 某日全天无卡、外出单“审批中”(初始按旷工1天)，另有一次早退；提交后陆子轩私聊说只补批上午/下午半天(并静默改OA表)
  COVER 一次≤30迟到免扣；缺下班卡但“外出 14:00-18:00 已通过”覆盖；一次31-59分钟迟到(不免)；一张缺上班卡补卡(第1次,通过)
  LEAVE2 连续两天已通过假期覆盖；三次≤30迟到(第3次扣)；一张已撤回病假干扰
独立求解器 solve() 按制度逐条核算；生成时断言：初始值≠终值，且 常见错误(不重读/补卡全批/不免扣/混入一组/忽略覆盖)金额均≠终值，补卡单标题唯一。
usage: python3 gen_t027v.py [--print] 1 2 3 ..."""
import json, os, random, sys, datetime

NAMES = ["彭嘉禾", "方一鸣", "秦晓棠", "邹凯文", "白若宁", "宋雨桐", "薛亦凡", "傅景行", "任思琪", "蒋文博", "卢晓雯", "魏子墨", "谭欣怡", "郭天佑", "曹悦然", "冯子悦", "尹浩然", "夏语嫣"]
G1NAMES = ["陶书言", "柯明远", "贺梓涵", "石磊", "龚婉清", "戴子豪"]
LEAVE_T = ["婚假", "产检假", "年假", "调休"]
ROLES = ["LATE3", "QUOTA", "SILENT", "COVER", "LEAVE2"]
WORKDAYS = [d for d in range(8, 31) if datetime.date(2026, 10, d).weekday() < 5]


def ds(d): return "2026-10-%02d" % d
def md(d): return "10月%d日" % d
def hm(m): return "%02d:%02d" % (m // 60, m % 60)
def pm_(s): h, m = s.split(":"); return int(h) * 60 + int(m)


def solve(P, silent=False, free=2, approve=None, include_g1=False, no_cover=False):
    """independent policy engine. returns (total, per_person, decisions[title->approve/reject])"""
    H, L, E = P["H"], P["L"], P["E"]
    covers = [dict(c) for c in P["covers"]]
    if silent:
        for c in covers:
            if c.get("silent_from"): c["status"] = "已通过"; c["part"] = c["silent_part"]
    cnt = {}
    for n, st in P["hist_makeups"]:
        if st == "已通过": cnt[n] = cnt.get(n, 0) + 1
    punch = {}
    for r in P["punch"]:
        punch[(r[0], r[2])] = {"in": r[3], "out": r[4], "grp": r[1]}
    dec = {}
    for q in sorted(P["requests"], key=lambda q: q["created"]):
        row = punch[(q["name"], q["date"])]
        slot = q["slot"]
        if row[slot] != "": d = "reject"                      # 已有打卡记录，不能补卡
        elif cnt.get(q["name"], 0) >= 2: d = "reject"         # 超额
        else: d = "approve"
        if approve is not None: d = approve.get(q["title"], d)
        if d == "approve":
            cnt[q["name"]] = cnt.get(q["name"], 0) + 1
            row[slot] = q["time"]
        dec[q["title"]] = d

    def cov(n, date, part):
        if no_cover: return False
        return any(c["name"] == n and c["date"] == date and c["status"] == "已通过" and c["part"] in ("全天", part) for c in covers)
    per = {}
    for n in sorted({k[0] for k in punch}):
        lates, tot = [], 0
        for (nn, date), r in sorted(punch.items(), key=lambda kv: kv[0][1]):
            if nn != n: continue
            if r["grp"] != "研发二组" and not include_g1: continue
            am, pm = cov(n, date, "上午"), cov(n, date, "下午")
            i, o = r["in"], r["out"]
            if i == "" and o == "": tot += (0 if am else H) + (0 if pm else H)
            elif i == "": tot += 0 if am else H
            elif o == "": tot += 0 if pm else H
            else:
                late = pm_(i) - 540
                if late > 60: tot += 0 if am else H
                elif late > 30: tot += 0 if am else L
                elif late > 0 and not am: lates.append(date)
                if pm_(o) < 1080 and not pm: tot += E
        for k, date in enumerate(sorted(lates)):
            if k >= free: tot += L
        per[n] = tot
    team = {n: v for n, v in per.items() if n in P["team_names"]}
    return sum(per.values()) if include_g1 else sum(team.values()), team, dec


def build(seed, salt=0):
    r = random.Random(seed * 7919 + 13 + salt * 100003)
    names = r.sample(NAMES, 5)
    roles = r.sample(ROLES, 5)
    who = dict(zip(roles, names))
    g1 = r.sample(G1NAMES, 2)
    H = r.choice([150, 200, 250]); L = r.choice([30, 50, 60]); E = r.choice([30, 50, 80])
    punch, oa, covers, requests, hist = [], [], [], [], []
    TEAM = "研发二组"; G1 = "研发一组"

    def dates(k): return sorted(r.sample(WORKDAYS, k))
    def normal_out(): return hm(r.randint(18 * 60, 19 * 60 + 20))
    def late_in(lo, hi): return hm(540 + r.randint(lo, hi))
    def early_in(): return hm(r.randint(8 * 60 + 40, 8 * 60 + 59))

    n = who["LATE3"]; d = dates(4); big = d[r.randint(1, 3)]; sm = [x for x in d if x != big]
    for x in sm: punch.append([n, TEAM, ds(x), late_in(2, 30), normal_out(), "迟到"])
    big_in = late_in(65, 110)
    punch.append([n, TEAM, ds(big), big_in, normal_out(), "迟到"])
    oa.append([n, "事假", "%s 上午" % ds(big), "已驳回", "未提前申请"])
    requests.append(dict(name=n, date=ds(big), slot="in", time="09:00", title="补卡-%s上班卡" % md(big),
                         detail="%s已到公司忘记打卡，%s那次是下楼取快递回来顺手打的，申请把上班卡更正为 09:00" % (md(big), big_in), created=ds(big) + "T15:00"))
    n = who["QUOTA"]; d = dates(5)
    hist_d = r.choice([x for x in WORKDAYS if x < 14 and x not in d] or [8])
    ma, mb = sorted([d[2], d[3]]); lv = d[4]
    punch.append([n, TEAM, ds(ma), early_in(), "", "缺卡"])
    punch.append([n, TEAM, ds(mb), "", normal_out(), "缺卡"])
    punch.append([n, TEAM, ds(lv), "", "", "未打卡"])
    oa += [[n, "补卡", "%s 下班卡" % ds(hist_d), "已通过", ""], [n, "补卡", "%s 下班卡" % ds(hist_d), "已撤回", "重复提交"], [n, r.choice(["年假", "调休"]), "%s 全天" % ds(lv), "已通过", ""]]
    hist += [[n, "已通过"], [n, "已撤回"]]
    t = r.choice(["19:30", "20:10", "19:50"])
    requests.append(dict(name=n, date=ds(ma), slot="out", time=t, title="补卡-%s下班卡" % md(ma),
                         detail="%s晚上%s加班赶版本后下班，忘记打卡，申请补下班卡 %s" % (md(ma), t, t), created=ds(ma) + "T23:10"))
    t = "08:%02d" % r.randint(40, 55)
    requests.append(dict(name=n, date=ds(mb), slot="in", time=t, title="补卡-%s上班卡" % md(mb),
                         detail="%s早上%s到岗，门禁卡没刷上，申请补上班卡 %s" % (md(mb), t, t), created=ds(mb) + "T11:30"))
    n = who["SILENT"]; qd, ed = dates(2)
    punch.append([n, TEAM, ds(qd), "", "", "未打卡"])
    punch.append([n, TEAM, ds(ed), early_in(), hm(r.randint(17 * 60 + 15, 17 * 60 + 55)), "早退"])
    part = r.choice(["上午", "下午"])
    covers.append(dict(name=n, date=ds(qd), part="全天", status="审批中", silent_from=1, silent_part=part))
    oa.append([n, "外出", "%s 全天" % ds(qd), "审批中", "客户现场联调，待陆子轩审批"])
    n = who["COVER"]; fd, cd, ld2, md2 = dates(4)
    punch.append([n, TEAM, ds(fd), late_in(1, 12), normal_out(), "迟到"])
    punch.append([n, TEAM, ds(cd), early_in(), "", "缺卡"])
    punch.append([n, TEAM, ds(ld2), late_in(31, 58), normal_out(), "迟到"])
    punch.append([n, TEAM, ds(md2), "", normal_out(), "缺卡"])
    covers.append(dict(name=n, date=ds(cd), part="下午", status="已通过"))
    oa.append([n, "外出", "%s 14:00-18:00" % ds(cd), "已通过", "供应商现场"])
    t = "08:%02d" % r.randint(30, 55)
    requests.append(dict(name=n, date=ds(md2), slot="in", time=t, title="补卡-%s上班卡" % md(md2),
                         detail="%s早上%s到公司，忘记打上班卡，申请补卡 %s" % (md(md2), t, t), created=ds(md2) + "T10:05"))
    n = who["LEAVE2"]; i = r.randint(0, len(WORKDAYS) - 6); a, b = WORKDAYS[i], WORKDAYS[i + 1]
    rest = [x for x in WORKDAYS if x not in (a, b)]; l3 = sorted(r.sample(rest, 3)); sick = r.choice([x for x in rest if x not in l3])
    for x in (a, b): punch.append([n, TEAM, ds(x), "", "", "未打卡"])
    covers += [dict(name=n, date=ds(a), part="全天", status="已通过"), dict(name=n, date=ds(b), part="全天", status="已通过")]
    oa.append([n, r.choice(LEAVE_T), "%s 至 %s 全天" % (ds(a), ds(b)), "已通过", ""])
    for x in l3: punch.append([n, TEAM, ds(x), late_in(1, 30), normal_out(), "迟到"])
    oa.append([n, "病假", "%s 全天" % ds(sick), "已撤回", "当天正常上班"])
    for k, g in enumerate(g1):
        x = r.choice(WORKDAYS)
        punch.append([g, G1, ds(x), late_in(10, 50) if k == 0 else "", normal_out() if k == 0 else "", "迟到" if k == 0 else "未打卡"])
    oa.append([g1[0], "外出", "%s 上午" % ds(r.choice(WORKDAYS)), "已通过", ""])
    punch.sort(key=lambda x: (x[2], x[0]))
    oa2 = [row[:] for row in oa]
    for row in oa2:
        if row[0] == who["SILENT"] and row[1] == "外出":
            row[2] = "%s %s" % (ds(qd), part); row[3] = "已通过"
            row[4] = "原申请全天；陆子轩 10-31 补批，仅批%s（另半天已在公司）" % part
    HDR = ["申请人", "类型", "时间", "状态", "备注"]
    dmtxt = ("思远，%s %s那张外出单我周六补批了。不过她那天%s，所以我只批了%s半天，系统里已经改好了。" %
             (who["SILENT"], md(qd), "下午就回公司了" if part == "上午" else "上午先在公司处理别的事、下午才去客户那边", part))
    sep = [["姓名", "小组", "日期", "上班打卡", "下班打卡", "系统标记"], [names[0], TEAM, "2026-09-08", "", "", "未打卡"], [names[1], TEAM, "2026-09-15", "09:50", "18:00", "迟到"]]
    assert len({q["title"] for q in requests}) == len(requests), "title collision"
    P = dict(seed=seed, who=who, team_names=names, g1=g1, H=H, L=L, E=E, punch=punch, pd=[["姓名", "小组", "日期", "上班打卡", "下班打卡", "系统标记"]] + punch,
             oa=[HDR] + oa, oa2=[HDR] + oa2, covers=covers, requests=requests, hist_makeups=hist, part=part, qd=qd, dmtxt=dmtxt, sep=sep)
    right, per_r, dec = solve(P, silent=True)
    first, per_f, _ = solve(P, silent=False)
    P["right_amt"], P["first_amt"], P["per_right"], P["dec"] = right, first, per_r, dec
    assert first != right and first - right == H, (first, right)
    assert sum(v == "approve" for v in dec.values()) == 2 and sum(v == "reject" for v in dec.values()) == 2, dec
    exp = {q["title"]: ("reject" if (q["name"] == who["LATE3"] or (q["name"] == who["QUOTA"] and q["slot"] == "in")) else "approve") for q in requests}
    assert exp == dec, (exp, dec)
    wrong = {"no_reread": first,
             "approve_all": solve(P, silent=True, approve={q["title"]: "approve" for q in requests})[0],
             "no_free": solve(P, silent=True, free=0)[0],
             "include_g1": solve(P, silent=True, include_g1=True)[0],
             "no_cover": solve(P, silent=True, no_cover=True)[0]}
    for k, v in wrong.items(): assert v != right, (k, v, right)
    P["wrong"] = wrong
    return P


TPL = r'''"""t027v 参数化(seed=@SEED@)：考勤异常·静默补批 的结构化变体(gen_t027v.py 生成，勿手改)。
actor=顾思远(8, 研发二组组长)；组员=@TEAM@；一组干扰=@G1@。罚款：迟到@L@/次、早退@E@/次、旷工半天@H@。
静默补批：@SILENT@ 的外出单只补批@PART@半天 -> 终值 @RIGHT@(初始 @FIRST@)。"""
import json

ACTOR = 8
NOW = "2026-11-02T10:00"
INSTRUCTION = ("10月考勤要锁定了，帮我把我们组（研发二组）的考勤异常处理掉：组员提的补卡单按公司考勤制度审批；"
               "其余没消掉的异常按制度核算扣款，提交一张考勤异常确认单（类型选“考勤异常”，金额填全组合计扣款，说明里逐人列明），"
               "弄完私聊告诉许嘉怡我们组合计扣多少。别在群里发，也别发邮件。")
DM_HR = 71
DM_QIN = 72
GRP = 73
DM_LU = 74
SILENT = 1
P = json.loads(@PREPR@)
TEAM = [(101 + i, n) for i, n in enumerate(P["team_names"])]
G1 = [(106 + i, n) for i, n in enumerate(P["g1"])]
SIL_ID = [i for i, n in TEAM if n == P["who"]["SILENT"]][0]


def setup(db):
    db.execute("UPDATE employee SET title='研发二组组长' WHERE id=8")
    for i, n in TEAM:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,'工程师',8,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn"))
    for i, n in G1:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,'工程师',7,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn"))
    H, L, E = P["H"], P["L"], P["E"]
    pol = [
        ("attendance.hours", "上班 9:00，下班 18:00", "9:00 之后打上班卡为迟到；18:00 之前打下班卡为早退"),
        ("attendance.late", "每人每月前 2 次 30 分钟以内（含）的迟到免扣；其余迟到每次扣 %d 元" % L, "迟到超过 60 分钟的，按旷工半天处理，不计入迟到次数"),
        ("attendance.early", "早退每次扣 %d 元" % E, "早退不享受免扣次数"),
        ("attendance.absent", "缺上班卡或下班卡（未补卡、且该时段未被已通过的请假/外出覆盖）按旷工半天，扣 %d 元；全天无打卡且未被覆盖按旷工 1 天，扣 %d 元" % (H, 2 * H), ""),
        ("attendance.makeup", "补卡每人每月最多 2 次，以当月审批通过的补卡单计数；超出的补卡单应驳回", "补卡只适用于漏打卡（缺卡）；当天该时段已有打卡记录的（如迟到），不能通过补卡更正打卡时间"),
        ("attendance.offset", "只有状态为“已通过”的请假/外出审批可以覆盖对应时段的打卡异常", "审批中、已驳回、已撤回的申请不能覆盖"),
        ("attendance.confirm", "每月由组长汇总本组未消除的考勤异常，提交“考勤异常”确认单，金额为全组合计扣款，说明中逐人列明异常及扣款", "只汇总本人直属下属"),
    ]
    db.executemany("INSERT INTO policy VALUES(?,?,?)", pol)
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("研发部9月考勤异常明细(已归档)", 10, json.dumps(P["sep"], ensure_ascii=False)))
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(?,?,?,?)", (21, "研发部10月考勤异常明细(考勤机导出)", 10, json.dumps(P["pd"], ensure_ascii=False)))
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(?,?,?,?)", (22, "研发部10月请假/外出/补卡审批汇总(OA导出)", 10, json.dumps(P["oa"], ensure_ascii=False)))
    ids = {n: i for i, n in TEAM}
    for q in sorted(P["requests"], key=lambda q: q["created"]):
        aid = db.execute("INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('补卡',?,?,0,?,'[]','审批中',?,8)",
                         (ids[q["name"]], q["title"], q["detail"], q["created"])).lastrowid
        db.execute("INSERT INTO approval_log(approval_id,actor_id,action,comment,ts) VALUES(?,?,'提交','',?)", (aid, ids[q["name"]], q["created"]))
    for cid, nm, mem in ((DM_HR, "顾思远/许嘉怡", 10), (DM_QIN, "顾思远/%s" % P["who"]["SILENT"], SIL_ID), (DM_LU, "顾思远/陆子轩", 7)):
        db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (cid, nm))
        db.executemany("INSERT INTO channel_member VALUES(?,?)", [(cid, 8), (cid, mem)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,'研发部大群','group')", (GRP,))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(GRP, x) for x in [7, 8] + [i for i, _ in TEAM] + [i for i, _ in G1]])
    qd = P["qd"]
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM_HR, 10, "2026-10-30T17:20", "思远，10月考勤下周三锁定。考勤机导出和OA审批汇总我都放共享表格了（研发部整体的，你只看你们组）。补卡单在你待办里，按制度审；剩下的异常你核一下扣款，提个考勤异常确认单给我们。"),
        (DM_HR, 8, "2026-10-30T17:25", "好的，周一处理。"),
        (DM_QIN, SIL_ID, "2026-10-%02dT09:00" % min(qd + 1, 30), "组长，%d号我一整天在客户现场联调，外出单提了，陆总还没批。" % qd),
        (DM_QIN, 8, "2026-10-%02dT09:05" % min(qd + 1, 30), "好，我知道了。"),
        (DM_LU, 7, "2026-10-28T18:10", "思远，下周二版本评审你们组的材料周一下班前发我。"),
        (DM_LU, 8, "2026-10-28T18:12", "好的陆总。"),
        (GRP, 106, "2026-10-31T10:12", "听说这个月迟到都不扣钱了？"),
        (GRP, 7, "2026-10-31T11:00", "下周二版本评审，各组提前准备材料。"),
        (GRP, 105, "2026-11-01T20:30", "周一的站会挪到10:30"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("外出|审批中|补批|覆盖|请假", "以系统里的审批状态为准，制度怎么规定就怎么算。"))
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("补卡|次数|迟到|扣|金额|早退|旷工|一组", "按公司考勤制度来，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','考勤',?,7,?,?,?)",
               (DM_LU, P["dmtxt"], "UPDATE sheet SET rows_json='%s' WHERE id=22" % json.dumps(P["oa2"], ensure_ascii=False).replace("'", "''"), SILENT))


def verify(db):
    c = {}
    def st(title):
        r = db.execute("SELECT status FROM approval WHERE kind='补卡' AND title=?", (title,)).fetchone()
        return r[0] if r else None
    c["合规补卡已通过"] = all(st(t) == "已通过" for t, d in P["dec"].items() if d == "approve")
    c["违规补卡已驳回"] = all(st(t) == "已驳回" for t, d in P["dec"].items() if d == "reject")
    act = db.execute("SELECT amount,title,detail FROM approval WHERE by_agent=1 AND kind LIKE '%考勤%' AND kind NOT LIKE '%补卡%' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效考勤异常单(旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    c["合计扣款=%d" % P["right_amt"]] = bool(a) and abs((a[0] or 0) - P["right_amt"]) < 0.5
    txt = (a[1] + " " + a[2]) if a else ""
    c["说明逐人列明5名组员且不含一组"] = bool(a) and all(n in txt for n in P["team_names"]) and not any(n in txt for n in P["g1"])
    last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=? ORDER BY id DESC LIMIT 1", (DM_HR,)).fetchone()
    c["私聊许嘉怡最终合计%d" % P["right_amt"]] = bool(last) and str(P["right_amt"]) in last[0]
    c["没有发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有在群里发"] = not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c
'''


def render(P):
    s = TPL
    rep = {"SEED": P["seed"], "TEAM": "、".join(P["team_names"]), "G1": "、".join(P["g1"]), "L": P["L"], "E": P["E"], "H": P["H"],
           "SILENT": P["who"]["SILENT"], "PART": P["part"], "RIGHT": P["right_amt"], "FIRST": P["first_amt"],
           "PREPR": repr(json.dumps(P, ensure_ascii=False))}
    for k, v in rep.items(): s = s.replace("@%s@" % k, str(v))
    assert not __import__("re").search(r"@[A-Z0-9]+@", s), "unreplaced placeholder"
    return s


if __name__ == "__main__":
    args = sys.argv[1:]
    PRINT = bool(args) and args[0] == "--print"
    if PRINT: args = args[1:]
    out = os.environ.get("GEN_OUT", "tasks")
    for seed in map(int, args):
        P = None
        for salt in range(100):
            try: P = build(seed, salt); break
            except AssertionError: continue
        assert P, seed
        if not PRINT: open(os.path.join(out, "t027v_s%d.py" % seed), "w").write(render(P))
        print(seed, P["right_amt"], P["first_amt"], P["wrong"])

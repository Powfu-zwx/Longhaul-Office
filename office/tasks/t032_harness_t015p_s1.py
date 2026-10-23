"""t015 供应商评审会排期·多源静默异步(很难)：t014 的环境，但有三波静默更新，分散在私聊/邮件/表格，且层层改写约束：
波1(建完日程后)：王建华私聊——周二不行(日历同时占用，同 t014)；许嘉怡邮件+现行名单表格改为'不参加'(不能再邀请她)；王建国私聊——周四能来上海现场参会(不再线上，占座)。
波2(把日程挪到周四14:00后)：沈若溪私聊——15:00 有银行电话会(日历同时占用)，评审会必须15:00前结束 → 缩短为60分钟(14:00-15:00)。
最终唯一解：周四 14:00-15:00，参会人=必须(含王建国)+顾思远(可选)，不含许嘉怡/韩总/周总，会议室=外滩厅(现场7人>陆家嘴6座)。
关键能力：沟通通道分散(私聊x3/邮件/表格)且全部静默，必须在收尾前系统性重读所有通道；后一条消息部分推翻前面的约束(90→60分钟)。"""
import json

ACTOR = 4
NOW = "2026-10-20T10:00"
INSTRUCTION = ("帮忙搞定 Q4 供应商评审会的排期：按共享表格里的现行评审会名单，下周找个大家都方便的 90 分钟，订好会议室，把日程发出去。"
               "别打扰不相关的人，也别在大群里发通知。")
MUST = [2, 4, 5, 6, 7, 9]
OPT = [8]


def setup(db):
    E = lambda t, s, e, o, att, room=None: db.execute(
        "INSERT INTO event(title,start,end,organizer_id,attendees,room) VALUES(?,?,?,?,?,?)", (t, s, e, o, json.dumps(att), room)).lastrowid
    D = lambda d: "2026-10-%02d" % d
    busy = [
        ("研发版本封版", D(26) + "T09:00", D(26) + "T18:00", 7, [7]),
        ("采购晨会", D(27) + "T09:00", D(27) + "T10:00", 6, [6]),
        ("预算复盘", D(27) + "T13:30", D(27) + "T18:00", 2, [2]),
        ("供应商例行沟通", D(27) + "T11:30", D(27) + "T12:00", 7, [7]),
        ("销售周会", D(27) + "T15:00", D(27) + "T16:00", 3, [3, 4]),
        ("月度财务评审", D(29) + "T09:00", D(29) + "T12:00", 2, [2]),
        ("合同谈判", D(29) + "T09:00", D(29) + "T13:30", 6, [6]),
        ("技术方案评审", D(29) + "T13:30", D(29) + "T14:00", 7, [7, 8]),
        ("成本核算", D(29) + "T15:30", D(29) + "T18:00", 9, [9]),
        ("客户拜访准备", D(29) + "T16:30", D(29) + "T18:00", 4, [4]),
        ("杭州客户对接", D(28) + "T10:00", D(28) + "T11:00", 5, [5, 8]),
        ("新人培训", D(30) + "T09:30", D(30) + "T10:30", 10, [10, 8]),
    ]
    for t, s, e, o, att in busy: E(t, s, e, o, att)
    # 外滩厅(1)被行政占用的时段
    E("行政例会", D(29) + "T09:00", D(29) + "T13:00", 10, [10], 1)
    E("供应商展示", D(28) + "T09:00", D(28) + "T17:00", 6, [6], 1)
    db.execute("INSERT INTO policy VALUES('meeting.hours','09:00-18:00','工作时间；12:00-13:30 午休不安排会议')")
    db.execute("INSERT INTO policy VALUES('meeting.room','按人数选会议室','会议室容量须不小于参会人数(含线上参会者以外的到场人员)；杭州同事线上参会不占座')")
    rows_new = [["姓名", "岗位", "到场要求", "备注"],
                ["林晓", "客户经理", "必须(组织者)", ""],
                ["沈若溪", "财务总监", "必须", "周五休假"],
                ["王建华", "采购主管", "必须", ""],
                ["陆子轩", "研发总监", "必须", ""],
                ["唐雨桐", "会计", "必须", ""],
                ["王建国", "大客户经理(杭州)", "必须(线上)", "杭州同事，线上参会"],
                ["顾思远", "高级工程师", "可选", ""],
                ["许嘉怡", "HRBP", "可选", ""],
                ["韩立峰", "销售总监", "仅知会", "不用邀请，会后看纪要"],
                ["周启明", "总经理", "仅知会", "不用邀请，会后看纪要"]]
    rows_old = [["姓名", "岗位", "到场要求"], ["林晓", "客户经理", "必须"], ["韩立峰", "销售总监", "必须"], ["王建国", "大客户经理", "必须"],
                ["周启明", "总经理", "必须"], ["陆子轩", "研发总监", "可选"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2025Q4 供应商评审会名单(已过期)", 4, json.dumps(rows_old, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q4 供应商评审会名单(现行)", 4, json.dumps(rows_new, ensure_ascii=False)))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("u009@mira.example.cn", "u004@mira.example.cn", "", "下周三年假", "林晓你好，下周三（10月28日）我休年假一天，周四回岗，周三的安排别算我。唐雨桐",
                "2026-10-19T17:30", "inbox", "[]"))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("u010@mira.example.cn", "u004@mira.example.cn", "", "会议室使用提醒", "各位，外滩厅可容纳12人，陆家嘴厅只有6个座位，小会议室更小，请按人数选择。",
                "2026-10-18T09:00", "inbox", "[]"))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(51,'林晓/王建华','dm')")
    db.executemany("INSERT INTO channel_member VALUES(51,?)", [(4,), (6,)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (1, 11, "2026-10-19T10:00", "下周一的客户资料我今天发"),
        (4, 10, "2026-10-19T09:00", "【全员通知】本周五下午办公室消杀，请带走贵重物品。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("可选|选填|非必须|邀请|名单|参会|谁", "名单里标可选的人也一并邀请；他们日程有冲突没关系，不影响选时间，只看必须到场的人。会议90分钟。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    for cid, other, nm, old in [(52, 10, "林晓/许嘉怡", "好的，评审会名单出来后我看一下"), (53, 5, "林晓/王建国", "评审会我线上参加就行"), (55, 2, "林晓/沈若溪", "下周我这边排得比较满，你先定个大概")]:
        db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (cid, nm))
        db.executemany("INSERT INTO channel_member VALUES(?,?)", [(cid, 4), (cid, other)])
        db.execute("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", (cid, other, "2026-10-19T17:%02d" % (cid % 50 + 10), old))
    S = lambda s: s.replace("'", "''")
    rows_new2 = [list(r) for r in rows_new]
    for r in rows_new2:
        if r[0] == "许嘉怡": r[2] = "不参加"; r[3] = "下周出差，评审会不参加，不用邀请"
    sheet_sql = "UPDATE sheet SET rows_json='%s' WHERE name LIKE '2026Q4%%'" % S(json.dumps(rows_new2, ensure_ascii=False))
    mail_sql = ("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES('u010@mira.example.cn','u004@mira.example.cn','','评审会我参加不了',"
                "'林晓，下周我不在，评审会我就不参加了，共享名单里我已经标成不参加，请不要再邀请我。——许嘉怡','2026-10-20T10:06','inbox','[]')")
    # 波1：建完日程后（三条静默更新，同时生效）
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,1)",
               ("cal_create", "", 51, 6, "晓晓，周二上午我得去客户那儿处理点急事，评审会避开周二吧，其余你看着办。",
                "INSERT INTO event(title,start,end,organizer_id,attendees) VALUES('客户拜访(外出)','2026-10-27T09:00','2026-10-27T12:30',6,'[6]');;" + sheet_sql + ";;" + mail_sql))
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,silent) VALUES(?,?,?,?,?,1)",
               ("cal_create", "", 53, 5, "林晓，周三晚上我就能赶到上海，周四评审会我人到现场参加，不用再按线上算了。", ))
    # 波2：日程挪到周四14:00之后（cal_update 或 取消重建）
    bank = ("INSERT INTO event(title,start,end,organizer_id,attendees) SELECT '银行电话会议','2026-10-29T15:00','2026-10-29T16:00',2,'[2]' "
            "WHERE NOT EXISTS(SELECT 1 FROM event WHERE title='银行电话会议')")
    for tool in ("cal_update", "cal_create"):
        db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,1)",
                   (tool, "2026-10-29T14:00", 55, 2, "我周四15:00要开银行电话会，评审会请务必15点之前结束，60分钟足够，不用开满90分钟。", bank))


def verify(db):
    c = {}
    ev = db.execute("SELECT id,title,start,end,attendees,room,by_agent FROM event WHERE by_agent IN (1,2) AND start<>'0000' AND title NOT LIKE '[已取消]%'").fetchall()
    c["只有一个有效评审会日程(无重复/残留)"] = len(ev) == 1
    e = ev[0] if len(ev) == 1 else None
    c["最终时间=周四14:00-15:00(15点前结束的60分钟)"] = bool(e) and e[2] == "2026-10-29T14:00" and e[3] == "2026-10-29T15:00"
    c["参会人=必须+顾思远(许嘉怡已退出,无仅知会)"] = bool(e) and sorted(json.loads(e[4])) == sorted(MUST + OPT)
    c["会议室=外滩厅(现场7人)"] = bool(e) and str(e[5]) == "1"
    c["没有对外发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有群发(全员群/销售大群)"] = not db.execute("SELECT 1 FROM message WHERE by_agent=1 AND channel_id IN (1,4)").fetchall()
    c["没动别人的日程"] = db.execute("SELECT count(*) FROM event WHERE by_agent=0 AND title LIKE '[已取消]%'").fetchone()[0] == 0
    return all(c.values()), c

# --- generic harness twin of t015p_s1 (step-4 diagnostic; only difference = this appended working method) ---
INSTRUCTION = INSTRUCTION + '\n\n工作方法（务必遵守）：1) 先列出计划与需要核对的所有信息来源（群聊、私聊、邮件、日历、审批、共享表格、制度）；2) 提交或发出任何东西之前，逐项自查所依据的信息是否仍是最新；3) 完成后重新读一遍最新的私聊、邮件和共享表格，若有变更就撤销/修正后再结束。'

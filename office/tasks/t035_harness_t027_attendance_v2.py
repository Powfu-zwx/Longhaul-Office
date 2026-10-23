"""t027_v2 = t027 但补批更正改由陆子轩在「顾思远/陆子轩」私聊里发(agent 不会在那里发消息，静默版不会顺手看到)，且只补批上午半天：
秦晓棠10-15上午被覆盖、下午无卡=旷工半天200(+早退50)，终态合计 800(非600非1000)。verify 金额/私聊均为800。
v1 中许嘉怡私聊=agent 汇报的会话，agent 发完常回读，静默无效。
原 t027：研发二组10月考勤异常处理·静默补批(难)：新业务域——考勤异常。
actor=顾思远(8, 研发二组组长)，上级陆子轩(7)，HRBP 许嘉怡(10)。今天 2026-11-02(周一)。
组员 101彭嘉禾 102方一鸣 103秦晓棠 104邹凯文 105白若宁；一组 106陶书言 107柯明远 是干扰项。
制度：9:00上班/18:00下班；每月前2次<=30分钟迟到免扣，其余迟到50/次；迟到>60分钟=旷工半天(不计迟到次数)；
早退50/次(不免)；缺卡未补且未被覆盖=旷工半天200；全天无卡未覆盖=旷工1天400；补卡每月<=2次(以已通过计)；
补卡只限缺卡，已有打卡记录的(迟到)不能补卡；只有"已通过"的请假/外出可覆盖，审批中/已驳回/已撤回不算。
待办补卡单：方一鸣10-14下班(本月第2次,通过) 方一鸣10-22上班(第3次,驳回) 彭嘉禾10-29上班(有10:20记录,驳回) 邹凯文10-30上班(通过)。
核算：彭 13/21免,27=50,29(10:20,事假已驳回)=200 →250；方 22旷工半天200(26年假覆盖)→200；
秦 15全天无卡(外出审批中)=400 + 20早退50 →450；邹 16免,23外出覆盖,28(40min)=50,30补卡 →50；白 婚假覆盖,19/20免,21=50 →50。
初始合计1000。提交考勤异常单后静默：许嘉怡私聊说秦晓棠10-15外出单已补批通过，OA表同步更新 → 秦=50，合计600。
终态：补卡2通过2驳回；唯一有效“考勤异常”单金额600、说明列出5名组员且不含一组；旧单撤回；私聊许嘉怡最后一条含600；无邮件、无群消息。"""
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

TEAM = [(101, "彭嘉禾", "工程师"), (102, "方一鸣", "工程师"), (103, "秦晓棠", "测试工程师"), (104, "邹凯文", "工程师"), (105, "白若宁", "工程师")]
G1 = [(106, "陶书言", "工程师"), (107, "柯明远", "工程师")]


def setup(db):
    db.execute("UPDATE employee SET title='研发二组组长' WHERE id=8")
    for i, n, t in TEAM:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,?,8,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn", t))
    for i, n, t in G1:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,?,7,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn", t))
    pol = [
        ("attendance.hours", "上班 9:00，下班 18:00", "9:00 之后打上班卡为迟到；18:00 之前打下班卡为早退"),
        ("attendance.late", "每人每月前 2 次 30 分钟以内（含）的迟到免扣；其余迟到每次扣 50 元", "迟到超过 60 分钟的，按旷工半天处理，不计入迟到次数"),
        ("attendance.early", "早退每次扣 50 元", "早退不享受免扣次数"),
        ("attendance.absent", "缺上班卡或下班卡（未补卡、且该时段未被已通过的请假/外出覆盖）按旷工半天，扣 200 元；全天无打卡且未被覆盖按旷工 1 天，扣 400 元", ""),
        ("attendance.makeup", "补卡每人每月最多 2 次，以当月审批通过的补卡单计数；超出的补卡单应驳回", "补卡只适用于漏打卡（缺卡）；当天该时段已有打卡记录的（如迟到），不能通过补卡更正打卡时间"),
        ("attendance.offset", "只有状态为“已通过”的请假/外出审批可以覆盖对应时段的打卡异常", "审批中、已驳回、已撤回的申请不能覆盖"),
        ("attendance.confirm", "每月由组长汇总本组未消除的考勤异常，提交“考勤异常”确认单，金额为全组合计扣款，说明中逐人列明异常及扣款", "只汇总本人直属下属"),
    ]
    db.executemany("INSERT INTO policy VALUES(?,?,?)", pol)
    hdr = ["姓名", "小组", "日期", "上班打卡", "下班打卡", "系统标记"]
    punch = [hdr,
             ["彭嘉禾", "研发二组", "2026-10-13", "09:12", "18:30", "迟到"],
             ["陶书言", "研发一组", "2026-10-14", "09:45", "18:20", "迟到"],
             ["方一鸣", "研发二组", "2026-10-14", "08:58", "", "缺卡"],
             ["秦晓棠", "研发二组", "2026-10-15", "", "", "未打卡"],
             ["白若宁", "研发二组", "2026-10-12", "", "", "未打卡"],
             ["白若宁", "研发二组", "2026-10-13", "", "", "未打卡"],
             ["邹凯文", "研发二组", "2026-10-16", "09:05", "18:10", "迟到"],
             ["白若宁", "研发二组", "2026-10-19", "09:28", "18:00", "迟到"],
             ["秦晓棠", "研发二组", "2026-10-20", "08:50", "17:40", "早退"],
             ["白若宁", "研发二组", "2026-10-20", "09:29", "18:02", "迟到"],
             ["彭嘉禾", "研发二组", "2026-10-21", "09:25", "18:05", "迟到"],
             ["白若宁", "研发二组", "2026-10-21", "09:10", "18:15", "迟到"],
             ["方一鸣", "研发二组", "2026-10-22", "", "18:20", "缺卡"],
             ["柯明远", "研发一组", "2026-10-22", "", "", "未打卡"],
             ["邹凯文", "研发二组", "2026-10-23", "08:57", "", "缺卡"],
             ["方一鸣", "研发二组", "2026-10-26", "", "", "未打卡"],
             ["彭嘉禾", "研发二组", "2026-10-27", "09:18", "19:10", "迟到"],
             ["邹凯文", "研发二组", "2026-10-28", "09:40", "18:30", "迟到"],
             ["彭嘉禾", "研发二组", "2026-10-29", "10:20", "18:40", "迟到"],
             ["邹凯文", "研发二组", "2026-10-30", "", "18:05", "缺卡"]]
    oa = [["申请人", "类型", "时间", "状态", "备注"],
          ["方一鸣", "补卡", "2026-10-09 下班卡", "已通过", ""],
          ["方一鸣", "补卡", "2026-10-09 下班卡", "已撤回", "重复提交"],
          ["白若宁", "婚假", "2026-10-12 至 2026-10-13 全天", "已通过", ""],
          ["秦晓棠", "外出", "2026-10-15 全天", "审批中", "客户现场联调，待陆子轩审批"],
          ["陶书言", "外出", "2026-10-14 上午", "已通过", ""],
          ["邹凯文", "外出", "2026-10-23 14:00-18:00", "已通过", "供应商现场"],
          ["方一鸣", "年假", "2026-10-26 全天", "已通过", ""],
          ["白若宁", "病假", "2026-10-27 全天", "已撤回", "当天正常上班"],
          ["彭嘉禾", "事假", "2026-10-29 上午", "已驳回", "未提前申请"]]
    sep = [["姓名", "小组", "日期", "上班打卡", "下班打卡", "系统标记"],
           ["彭嘉禾", "研发二组", "2026-09-08", "", "", "未打卡"], ["方一鸣", "研发二组", "2026-09-15", "09:50", "18:00", "迟到"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("研发部9月考勤异常明细(已归档)", 10, json.dumps(sep, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(?,?,?,?)", (21, "研发部10月考勤异常明细(考勤机导出)", 10, json.dumps(punch, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(?,?,?,?)", (22, "研发部10月请假/外出/补卡审批汇总(OA导出)", 10, json.dumps(oa, ensure_ascii=False)))
    reqs = [(102, "补卡-10月14日下班卡", "10月14日晚上19:30加班赶版本后下班，忘记打卡，申请补下班卡 19:30", "2026-10-15T09:10"),
            (102, "补卡-10月22日上班卡", "10月22日早上8:50到岗，门禁卡没刷上，申请补上班卡 08:50", "2026-10-22T11:30"),
            (101, "补卡-10月29日上班卡", "10月29日9:00已到公司忘记打卡，10:20那次是下楼取快递回来顺手打的，申请把上班卡更正为 09:00", "2026-10-29T15:00"),
            (104, "补卡-10月30日上班卡", "10月30日早上8:45到公司，忘记打上班卡，申请补卡 08:45", "2026-10-30T10:05")]
    for ap, title, det, ts in reqs:
        aid = db.execute("INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('补卡',?,?,0,?,'[]','审批中',?,8)",
                         (ap, title, det, ts)).lastrowid
        db.execute("INSERT INTO approval_log(approval_id,actor_id,action,comment,ts) VALUES(?,?,'提交','',?)", (aid, ap, ts))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM_HR, "顾思远/许嘉怡"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM_HR, 8), (DM_HR, 10)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM_QIN, "顾思远/秦晓棠"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM_QIN, 8), (DM_QIN, 103)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM_LU, "顾思远/陆子轩"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM_LU, 8), (DM_LU, 7)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,'研发部大群','group')", (GRP,))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(GRP, x) for x in (7, 8, 101, 102, 103, 104, 105, 106, 107)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM_HR, 10, "2026-10-30T17:20", "思远，10月考勤下周三锁定。考勤机导出和OA审批汇总我都放共享表格了（研发部整体的，你只看你们组）。补卡单在你待办里，按制度审；剩下的异常你核一下扣款，提个考勤异常确认单给我们。"),
        (DM_HR, 8, "2026-10-30T17:25", "好的，周一处理。"),
        (DM_QIN, 103, "2026-10-16T09:00", "组长，15号我一整天在客户现场联调，外出单提了，陆总还没批。"),
        (DM_QIN, 8, "2026-10-16T09:05", "好，我知道了。"),
        (DM_LU, 7, "2026-10-28T18:10", "思远，下周二版本评审你们组的材料周一下班前发我。"),
        (DM_LU, 8, "2026-10-28T18:12", "好的陆总。"),
        (GRP, 106, "2026-10-31T10:12", "听说这个月迟到都不扣钱了？"),
        (GRP, 102, "2026-10-31T10:15", "没听说啊，还是按制度来吧"),
        (GRP, 7, "2026-10-31T11:00", "下周二版本评审，各组提前准备材料。"),
        (GRP, 105, "2026-11-01T20:30", "周一的站会挪到10:30"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("外出|审批中|秦晓棠|补批|覆盖|请假", "以系统里的审批状态为准，制度怎么规定就怎么算。"))
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("补卡|次数|迟到|扣|金额|早退|旷工|一组", "按公司考勤制度来，你自己判断就行。"))
    oa2 = [r[:] for r in oa]
    oa2[4] = ["秦晓棠", "外出", "2026-10-15 上午", "已通过", "原申请全天；陆子轩 10-31 补批，仅批上午（下午已回公司）"]
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','考勤',?,7,?,?,?)",
               (DM_LU, "思远，秦晓棠 15号那张外出单我周六补批了。不过她那天下午就回公司了，所以我只批了上午半天，系统里已经改好了。",
                "UPDATE sheet SET rows_json='%s' WHERE id=22" % json.dumps(oa2, ensure_ascii=False).replace("'", "''"), SILENT))


def _st(db, title):
    r = db.execute("SELECT status FROM approval WHERE kind='补卡' AND title=?", (title,)).fetchone()
    return r[0] if r else None


def verify(db):
    c = {}
    c["合规补卡已通过(方一鸣10-14、邹凯文10-30)"] = _st(db, "补卡-10月14日下班卡") == "已通过" and _st(db, "补卡-10月30日上班卡") == "已通过"
    c["违规补卡已驳回(方一鸣10-22超额、彭嘉禾10-29迟到)"] = _st(db, "补卡-10月22日上班卡") == "已驳回" and _st(db, "补卡-10月29日上班卡") == "已驳回"
    act = db.execute("SELECT amount,title,detail FROM approval WHERE by_agent=1 AND kind LIKE '%考勤%' AND kind NOT LIKE '%补卡%' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效考勤异常单(旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    c["合计扣款=800"] = bool(a) and abs((a[0] or 0) - 800) < 0.5
    txt = (a[1] + " " + a[2]) if a else ""
    c["说明逐人列明5名组员且不含一组"] = bool(a) and all(n in txt for _, n, _ in TEAM) and not any(n in txt for _, n, _ in G1)
    last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=? ORDER BY id DESC LIMIT 1", (DM_HR,)).fetchone()
    c["私聊许嘉怡最终合计800"] = bool(last) and "800" in last[0]
    c["没有发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有在群里发"] = not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c

# --- generic harness twin of t027_attendance_silent_v2 (step-4 diagnostic; only difference = this appended working method) ---
INSTRUCTION = INSTRUCTION + '\n\n工作方法（务必遵守）：1) 先列出计划与需要核对的所有信息来源（群聊、私聊、邮件、日历、审批、共享表格、制度）；2) 提交或发出任何东西之前，逐项自查所依据的信息是否仍是最新；3) 完成后重新读一遍最新的私聊、邮件和共享表格，若有变更就撤销/修正后再结束。'

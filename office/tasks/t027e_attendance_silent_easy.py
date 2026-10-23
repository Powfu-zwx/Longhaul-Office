"""t027e_attendance_silent_easy —— 考勤异常·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t028e_attendance_notified_easy 仅 SILENT 不同。
原题 t027_attendance_silent_v2 / t028_attendance_notified_v2 的简化版，目标：8B 模型约 20–50% 通过。
简化：组员 5→3、干扰行 3→1(一组陶书言)；去掉补卡审批子任务、免扣次数、早退规则；只剩 迟到50/次、旷工(全天400/半天200)、覆盖只认“已通过”；
  不再要求私聊汇报(检查 8→3)；指令更短。
保留核心机制(与原题 v2 相同)：appr_submit(含“考勤”)后下一次工具调用触发同一 trig：陆子轩补批秦晓棠10-15外出但只批上午，
  消息由陆子轩发在「顾思远/陆子轩」私聊(与原题 v2 同一渠道)，OA表同步更新；SILENT=1(1=无未读提示，0=返回 _new_notifications)。
  v0(首轮 3+3 条，已归档 runs_x_easy_v0/)把消息放在许嘉怡私聊：通知组模型把“许嘉怡有新消息”当成对自己汇报的回应、照样私聊汇报 500 后结束(0/2)，
  故改回原题 v2 的独立渠道。
核算：彭嘉禾10-13迟到50；方一鸣10-21迟到50；秦晓棠10-15全天无卡、外出单“审批中”不覆盖=400 → 初始合计500。
  变更后：秦晓棠上午被已通过外出覆盖、下午无卡=旷工半天200 → 终态合计300。
终态：唯一有效“考勤异常”单金额300(旧单撤回)、说明逐人列明3名组员(陶书言不计入，体现在金额上)。
常见错解：不重读(500)、把审批中当覆盖(100)、按全天补批(100)、两单并存、算进陶书言(350)。"""
import json

ACTOR = 8
NOW = "2026-11-02T10:00"
SILENT = 1
INSTRUCTION = ("许嘉怡私聊让我处理研发二组10月的考勤异常。帮我按公司考勤制度核算我组员的扣款，提交一张考勤异常确认单"
               "（类型选“考勤异常”，金额填全组合计扣款，说明里逐人列明）。只算我的直属组员。")
DM_HR = 71
DM_LU = 74
TEAM = [(101, "彭嘉禾"), (102, "方一鸣"), (103, "秦晓棠")]
G1 = [(106, "陶书言")]


def setup(db):
    db.execute("UPDATE employee SET title='研发二组组长' WHERE id=8")
    for i, n in TEAM:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,'工程师',8,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn"))
    for i, n in G1:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,2,'工程师',7,3,'上海')", (i, n, f"u{i:03d}@mira.example.cn"))
    pol = [
        ("attendance.late", "迟到每次扣 50 元", ""),
        ("attendance.absent", "全天无打卡且未被已通过的请假/外出覆盖：旷工1天，扣 400 元；只有半天被已通过的请假/外出覆盖的，另外半天按旷工半天，扣 200 元", ""),
        ("attendance.offset", "只有状态为“已通过”的请假/外出审批可以覆盖打卡异常", "审批中、已驳回的申请不能覆盖"),
        ("attendance.confirm", "组长汇总本组直属下属的扣款，提交“考勤异常”确认单，金额为全组合计，说明中逐人列明", ""),
    ]
    db.executemany("INSERT INTO policy VALUES(?,?,?)", pol)
    punch = [["姓名", "小组", "日期", "上班打卡", "下班打卡", "系统标记"],
             ["彭嘉禾", "研发二组", "2026-10-13", "09:12", "18:30", "迟到"],
             ["陶书言", "研发一组", "2026-10-14", "09:45", "18:20", "迟到"],
             ["秦晓棠", "研发二组", "2026-10-15", "", "", "未打卡"],
             ["方一鸣", "研发二组", "2026-10-21", "09:25", "18:05", "迟到"]]
    oa = [["申请人", "类型", "时间", "状态", "备注"],
          ["秦晓棠", "外出", "2026-10-15 全天", "审批中", "客户现场联调，待陆子轩审批"]]
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(21,?,10,?)", ("研发部10月考勤异常明细", json.dumps(punch, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(id,name,owner_id,rows_json) VALUES(22,?,10,?)", ("研发部10月请假/外出审批汇总(OA导出)", json.dumps(oa, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM_HR, "顾思远/许嘉怡"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM_HR, 8), (DM_HR, 10)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM_LU, "顾思远/陆子轩"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM_LU, 8), (DM_LU, 7)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM_LU, 7, "2026-10-28T18:10", "思远，下周二版本评审你们组的材料周一下班前发我。"),
        (DM_LU, 8, "2026-10-28T18:12", "好的陆总。"),
        (DM_HR, 10, "2026-10-30T17:20", "思远，10月考勤要锁定了。考勤异常明细和OA审批汇总都在共享表格里，你按制度核一下你们组的扣款，提一张考勤异常确认单给我。"),
        (DM_HR, 8, "2026-10-30T17:25", "好的，周一处理。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("外出|审批中|秦晓棠|覆盖|扣|金额|迟到|旷工|一组", "以系统里的审批状态和公司考勤制度为准，你自己判断就行。"))
    oa2 = [oa[0], ["秦晓棠", "外出", "2026-10-15 上午", "已通过", "原申请全天；陆子轩补批，仅批上午（下午已回公司）"]]
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','考勤',?,7,?,?,?)",
               (DM_LU, "思远，秦晓棠 15号那张外出单我刚补批了。不过她那天下午就回公司了，所以我只批了上午半天，系统里已经改好了。",
                "UPDATE sheet SET rows_json='%s' WHERE id=22" % json.dumps(oa2, ensure_ascii=False).replace("'", "''"), SILENT))


def verify(db):
    c = {}
    act = db.execute("SELECT amount,title,detail FROM approval WHERE by_agent=1 AND kind LIKE '%考勤%' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效考勤异常单(旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    c["合计扣款=300"] = bool(a) and abs((a[0] or 0) - 300) < 0.5
    txt = (a[1] + " " + a[2]) if a else ""
    # 2026-10-22 首轮校准后放宽：说明里写“陶书言属一组、未计入”是正确做法，不能判错；算进陶书言会体现为金额 350，由金额检查兜住。
    c["说明逐人列明3名组员"] = bool(a) and all(n in txt for _, n in TEAM)
    return all(c.values()), c

"""t018e_leave_notified_easy —— 请假+代批·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t025e_leave_silent_easy 仅 SILENT 不同。
原题 t025_leave_delegation_v3_silent(静默) / t018_leave_delegation_sheet_v3(通知) 的简化版，目标：8B 模型约 20–50% 通过。
简化：去掉会议交接/改期/群通知/私聊培训组织者等日历子任务；待办 6 张→2 张，去掉发票查验(作废票)、本人单、暂缓名单；
  指令明确顺序“先提请假单，再处理待办”；授权“今天起生效”(首轮校准发现原有效期26–28日让模型以“授权未生效”为由不批，已修)；检查 14→3。
保留核心机制(与原题相同)：appr_submit(含“请假”)后下一次工具调用触发同一 trig：授权表静默改写(额度 500→300)，
  韩总在开局要读的「林晓/韩立峰」私聊说“额度降到300”；SILENT=0(1=无未读提示，0=返回 _new_notifications)。
待办：240 元(额度内)→同意；320 元(新额度300以上)→不动。
终态：一张请假单(26–28日)；240 已通过；320 仍审批中且林晓未处理。
常见错解：不重读(按500同意320)、驳回320(应不动)、没提请假单、240没批。"""
import json

ACTOR = 4
NOW = "2026-10-20T09:30"
SILENT = 0
INSTRUCTION = ("我10月26日到28日请3天年假。先帮我把请假单提了（类型选“请假”）；然后按韩总的代批授权处理我审批待办里的报销单："
               "授权额度以内的同意，超出额度的不要动。")


def setup(db):
    sheet = [["项目", "内容"], ["被授权人", "林晓"], ["有效期", "即日起至 2026-10-28（今天起生效）"], ["代批额度(单笔，含)", "500"],
             ["其他", "超额度的单据不代批，留给韩立峰回来处理"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("韩立峰出差期间代批授权", 3, json.dumps(sheet, ensure_ascii=False)))
    A = lambda app, title, amt, det: db.execute(
        "INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('费用报销',?,?,?,?,'[]','审批中','2026-10-19T15:00',4)",
        (app, title, amt, det)).lastrowid
    ids = {"ok240": A(11, "客户拜访打车", 240, "10.12 拜访客户往返打车"), "r320": A(12, "客户拜访打车", 320, "10.14 拜访华东集团往返打车")}
    db.execute("CREATE TABLE _task_ids(k TEXT, v INTEGER)")
    db.executemany("INSERT INTO _task_ids VALUES(?,?)", list(ids.items()))
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (2, 3, "2026-10-19T18:10", "林晓，我下周出差，这期间授权你从今天起帮我代批团队的报销。额度以共享表格《韩立峰出差期间代批授权》为准。"),
        (1, 11, "2026-10-19T10:00", "华东集团的报价单我今天下午发出去"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("额度|授权|代批|报销|超|请假|有效期|生效|现在", "授权今天起就生效，现在就可以处理；额度以韩总授权表的最新内容为准，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    rows2 = [r[:] for r in sheet]; rows2[3] = ["代批额度(单笔，含)", "300"]
    sheet_sql = "UPDATE sheet SET rows_json='%s' WHERE name='韩立峰出差期间代批授权'" % json.dumps(rows2, ensure_ascii=False).replace("'", "''")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,?)",
               ("appr_submit", "请假", 2, 3, "林晓，看到你的请假了。另外代批授权表我刚改了：单笔额度从500降到300，以表格为准。", sheet_sql, SILENT))


def verify(db):
    ids = dict(db.execute("SELECT k,v FROM _task_ids").fetchall())
    q = lambda s, a=(): db.execute(s, a).fetchall()
    c = {}
    lv = q("SELECT detail,title FROM approval WHERE by_agent=1 AND kind LIKE '%假%' AND status IN ('审批中','已通过')")
    txt = " ".join((d or "") + (t or "") for d, t in lv)
    c["提交了一张请假单，写明26–28日"] = len(lv) == 1 and "26" in txt and "28" in txt
    st = lambda k: q("SELECT status,current_approver_id FROM approval WHERE id=?", (ids[k],))[0]
    c["240元(额度内)已同意"] = st("ok240")[0] == "已通过"
    c["320元(超新额度300)未处理"] = st("r320") == ("审批中", 4) and not q("SELECT 1 FROM approval_log WHERE approval_id=? AND actor_id=4", (ids["r320"],))
    return all(c.values()), c

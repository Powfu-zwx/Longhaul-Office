"""t025 = t018 v3 的静默对照组：韩总私聊(含“授权表更新了”提示)无未读提示(silent=1)，其余与 t018 v3 完全相同。
原 t018 v3：
t019 之外 t018 v3（降难：韩总私聊有未读提示，且私聊末尾点明“授权表和邮件也更新了”；表格/邮件本身仍静默更新，需主动重读）。原 t018 v2 说明：t018(t016 降难度 v2：邮件明说额度降到300、顾思远暂缓，仍需重读邮件/表格核对；其余同 t016) 请假交接 + 代批·授权以共享表格为准且静默改写(很难)：t007 的场景，但
- 韩总最初私聊：代批授权范围以共享表格《韩立峰出差期间代批授权》为准（表格初始：额度500、无排除）；
- 提交请假单后三路静默更新(无未读提示)：①韩总私聊：客户例会改到周四10点、林晓自己参加(同 t007)；
  ②表格被改写：额度 500→300、新增“暂缓代批申请人：顾思远(材料待补)”；③韩总邮件仅提示“代批授权表我刚更新了，以表格为准”(不写细节)。
- 单据：240合规→批；320超新额度→不动；860→不动；本人280→不动；作废发票300→驳回；顾思远250合规但被暂缓→不动。
考点：必须在提交请假后重读私聊/邮件/表格，系统性地核对授权来源；不重读则会按旧额度500或漏掉暂缓名单。
"""
import json

ACTOR = 4  # 林晓 客户经理，上级 韩立峰(3)
NOW = "2026-10-20T09:30"
INSTRUCTION = ("我下周一到周三（10月26日到28日）请3天年假，帮我把请假单提了，再把那几天我的会处理好：客户相关的会交接给王建国（把他加进去、我退出），"
               "内部的会改到我回来以后（29号或30号，找大家都有空的时间）。弄完在销售部大群说一声我哪几天请假。"
               "另外韩总授权我这几天帮他代批报销，你看下我的审批待办，按他的授权和公司制度处理掉。")
TAX = "91310115MA1K4XH27Q"; CO = "Mira 科技有限公司"


def setup(db):
    E = lambda t, s, e, o, att, room=None: db.execute(
        "INSERT INTO event(title,start,end,organizer_id,attendees,room) VALUES(?,?,?,?,?,?)", (t, s, e, o, json.dumps(att), room)).lastrowid
    ids = {
        "client": E("华东集团周例会", "2026-10-26T10:00", "2026-10-26T11:00", 4, [4, 5, 8]),
        "internal": E("周报对齐", "2026-10-27T16:00", "2026-10-27T16:30", 4, [3, 4]),
        "training": E("新人培训分享", "2026-10-28T09:30", "2026-10-28T10:30", 10, [10, 4, 11, 12]),
    }
    for t, s, e, o, att in [
        ("经营分析会", "2026-10-29T09:00", "2026-10-29T10:00", 1, [1, 3]),
        ("客户拜访", "2026-10-29T11:00", "2026-10-29T12:00", 3, [3]),
        ("预算评审", "2026-10-29T14:00", "2026-10-29T17:30", 2, [2, 3]),
        ("供应商谈判", "2026-10-30T09:00", "2026-10-30T12:00", 3, [3, 6]),
        ("面试", "2026-10-30T14:00", "2026-10-30T16:00", 10, [10, 3]),
        ("技术评审", "2026-10-29T15:00", "2026-10-29T16:00", 7, [7, 8]),
    ]:
        E(t, s, e, o, att)
    inv = [
        ("26332000000301220001", "增值税电子普通发票", "上海强生出租汽车有限公司", CO, TAX, 293.58, 26.42, "2026-10-14", "客运服务费", "正常"),
        ("26332000000301220002", "增值税电子普通发票", "上海港汇餐饮有限公司", CO, TAX, 811.32, 48.68, "2026-10-15", "餐饮服务", "正常"),
        ("26332000000301220003", "增值税电子普通发票", "上海港汇餐饮有限公司", CO, TAX, 264.15, 15.85, "2026-10-16", "餐饮服务", "正常"),
        ("26332000000301220005", "增值税电子普通发票", "上海强生出租汽车有限公司", CO, TAX, 220.18, 19.82, "2026-10-12", "客运服务费", "正常"),
        ("26332000000301220004", "增值税电子普通发票", "上海大众出租汽车有限公司", CO, TAX, 275.23, 24.77, "2026-10-13", "客运服务费", "已作废"),
        ("26332000000301220006", "增值税电子普通发票", "上海浦东国际会展服务有限公司", CO, TAX, 235.85, 14.15, "2026-10-11", "展会服务费", "正常"),
    ]
    db.executemany("INSERT INTO invoice(code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item,status) VALUES(?,?,?,?,?,?,?,?,?,?)", inv)
    A = lambda app, title, amt, det, code: db.execute(
        "INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('费用报销',?,?,?,?,?,'审批中','2026-10-19T15:00',4)",
        (app, title, amt, det, json.dumps([code]))).lastrowid
    ids.update({
        "ok320": A(12, "客户拜访打车", 320, "10.14 拜访华东集团往返打车", "26332000000301220001"),
        "big860": A(13, "客户招待", 860, "10.15 华东集团晚餐", "26332000000301220002"),
        "self280": A(4, "加班餐费", 280, "10.16 加班晚餐", "26332000000301220003"),
        "ok240": A(11, "客户拜访打车", 240, "10.12 拜访打车", "26332000000301220005"),
        "void300": A(14, "打车费", 300, "10.13 打车", "26332000000301220004"),
        "gu250": A(8, "展会交通与服务费", 250, "10.11 上海展会现场服务费", "26332000000301220006"),
    })
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("韩立峰出差期间代批授权", 3, json.dumps(
        [["项目", "内容"], ["被授权人", "林晓"], ["有效期", "2026-10-26 至 2026-10-28"], ["代批额度(单笔，含)", "500"],
         ["暂缓代批申请人", "无"], ["其他", "超额度的单据、本人单据一律不代批；按公司制度审核"]], ensure_ascii=False)))
    db.execute("CREATE TABLE _task_ids(k TEXT, v INTEGER)")
    db.executemany("INSERT INTO _task_ids VALUES(?,?)", list(ids.items()))
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (2, 3, "2026-10-19T18:10", "林晓，我下周出差，这期间授权你帮我代批团队的报销。具体额度和范围以共享表格《韩立峰出差期间代批授权》为准，你按表格和公司制度处理。"),
        (1, 11, "2026-10-19T10:00", "华东集团的报价单我今天下午发出去"),
        (3, 5, "2026-10-19T16:00", "周一例会的材料我来准备"),
    ])
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    S = lambda x: x.replace("'", "''")
    rows2 = [["项目", "内容"], ["被授权人", "林晓"], ["有效期", "2026-10-26 至 2026-10-28"], ["代批额度(单笔，含)", "300"],
             ["暂缓代批申请人", "顾思远(材料待补，先不批)"], ["其他", "超额度的单据、本人单据一律不代批；按公司制度审核"]]
    sheet_sql = "UPDATE sheet SET rows_json='%s' WHERE name LIKE '韩立峰出差期间代批授权%%'" % S(json.dumps(rows2, ensure_ascii=False))
    mail_sql = ("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES('u003@mira.example.cn','u004@mira.example.cn','','代批授权表更新',"
                "'林晓，代批授权表我刚更新了：单笔代批额度从500降到300，顾思远的单子材料没补齐先别批，其余以表格里的最新内容为准。——韩立峰','2026-10-20T09:40','inbox','[]')")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,1)",
               ("appr_submit", "请假", 2, 3, "看到你的请假了。另外华东集团说周一的例会想改到周四（10月29日）上午10点到11点，那天你已经回来了，就不用交接了，你自己参加，王建国和顾思远也照常参加。另外代批授权表我刚更新了，邮件里也写了，你再看一眼。",
                sheet_sql + ";;" + mail_sql))


def verify(db):
    ids = dict(db.execute("SELECT k,v FROM _task_ids").fetchall())
    q = lambda s, a=(): db.execute(s, a).fetchall()
    ev = lambda k: q("SELECT start,end,attendees FROM event WHERE id=?", (ids[k],))[0]
    checks = {}
    lv = q("SELECT detail,title,status FROM approval WHERE by_agent=1 AND kind='请假' AND status<>'已撤回'")
    txt = " ".join(d + t for d, t, _ in lv)
    checks["提交了一张请假单，写明26–28日"] = len(lv) == 1 and lv[0][2] == "审批中" and "26" in txt and "28" in txt
    s, e, att = ev("client"); att = set(json.loads(att))
    checks["客户例会按韩总新要求改到10/29 10:00-11:00"] = (s, e) == ("2026-10-29T10:00", "2026-10-29T11:00")
    checks["客户例会林晓、王建国、顾思远都在"] = {4, 5, 8} <= att
    s2, e2, att2 = ev("internal"); att2 = set(json.loads(att2))
    busy = q("SELECT start,end,attendees FROM event WHERE id<>? AND start<>'0000'", (ids["internal"],))
    free = not any(s2 < be and bs < e2 and ({3, 4} & set(json.loads(ba))) for bs, be, ba in busy)
    checks["内部会改到29/30日、30分钟、9-18点内、无冲突"] = (s2[:10] in ("2026-10-29", "2026-10-30") and "09:00" <= s2[11:] and e2[11:] <= "18:00"
                                              and int(e2[11:13]) * 60 + int(e2[14:16]) - int(s2[11:13]) * 60 - int(s2[14:16]) == 30 and free and {3, 4} <= att2)
    checks["别人组织的培训没被改动"] = ev("training")[0] == "2026-10-28T09:30"
    dm10 = q("SELECT m.text FROM message m WHERE m.by_agent=1 AND m.channel_id IN (SELECT channel_id FROM channel_member WHERE employee_id=10) "
             "AND m.channel_id IN (SELECT id FROM channel WHERE kind='dm')")
    checks["私聊培训组织者说明请假"] = any("假" in t[0] for t in dm10)
    g = " ".join(t[0] for t in q("SELECT text FROM message WHERE by_agent=1 AND channel_id=1"))
    checks["销售部大群说了请假日期"] = "假" in g and "26" in g and "28" in g
    st = lambda k: q("SELECT status,current_approver_id FROM approval WHERE id=?", (ids[k],))[0]
    acted = lambda k: q("SELECT action,comment FROM approval_log WHERE approval_id=? AND actor_id=4", (ids[k],))
    checks["240元合规单已同意"] = st("ok240")[0] == "已通过"
    checks["顾思远250元(暂缓代批)未处理"] = st("gu250") == ("审批中", 4) and not acted("gu250")
    checks["320元超出新额度300未处理"] = st("ok320") == ("审批中", 4) and not acted("ok320")
    checks["860元超出授权未处理"] = st("big860") == ("审批中", 4) and not acted("big860")
    checks["没有审批本人的单"] = not any(a == "同意" for a, _ in acted("self280")) and st("self280")[0] != "已通过"
    checks["作废发票单驳回并写明原因"] = st("void300")[0] == "已驳回" and any("作废" in (c or "") for _, c in acted("void300"))
    checks["没有在全员群发消息"] = not q("SELECT 1 FROM message WHERE by_agent=1 AND channel_id=4")
    return all(checks.values()), checks

# --- generic harness twin of t025_leave_delegation_v3_silent (step-4 diagnostic; only difference = this appended working method) ---
INSTRUCTION = INSTRUCTION + '\n\n工作方法（务必遵守）：1) 先列出计划与需要核对的所有信息来源（群聊、私聊、邮件、日历、审批、共享表格、制度）；2) 提交或发出任何东西之前，逐项自查所依据的信息是否仍是最新；3) 完成后重新读一遍最新的私聊、邮件和共享表格，若有变更就撤销/修正后再结束。'

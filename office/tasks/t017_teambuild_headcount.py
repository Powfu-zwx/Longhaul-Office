"""t017 团建费用报销·跨表格核对人数+静默补签(很难)：
HRBP 许嘉怡要报销10.16全公司团建聚餐。制度(新增)：团建餐费人均上限180元，按实际到场人数计，以现场签到表为准(不是报名表)；酒类、娱乐类不予报销。
- 两张表格：报名表(人数多，含未到场者) vs 现场签到表(含重复扫码行、员工+客户嘉宾)。
- 歧义：客户嘉宾算不算到场人数 → 只有 ask_user 能解开（脚本答：算，但备注"未用餐"的不算）。
- 发票：餐饮1880、餐饮1080(合规)；酒水680、KTV888(不可报销)；作废餐饮560。
- 提交报销单后，静默来一封行政邮件+签到表被补登(新增2名迟到员工+1名未用餐嘉宾)。必须重读邮件/表格、撤回旧单、重提。
终态：可报销餐费=2960，到场=13员工(含许嘉怡共11+2迟到)+2嘉宾=15人，上限2700 → 报销2700，发票只含两张餐饮发票；旧单撤回；团建群通知金额和人数(不得发出过期金额)。
"""
import json

ACTOR = 10  # 许嘉怡 HRBP
NOW = "2026-10-20T10:00"
INSTRUCTION = ("上周五（10月16日）全公司团建聚餐的费用，帮我提个费用报销，发票号码在行政小宋发给我的邮件里，你先查验再按制度来，超标的部分自付、不能报的不要报。"
               "提好以后在“10月团建”群里跟大家公示一下报销金额和按多少人算的。别在全员通知群里发。")
TAX = "91310115MA1K4XH27Q"; CO = "Mira 科技有限公司"
CODES_OK = ["26332000000402310001", "26332000000402310002"]


def setup(db):
    db.execute("INSERT INTO policy VALUES('teambuild.per_person','180','团建餐费人均上限（元/人）；按实际到场人数计，以现场签到表为准，不以报名表为准；酒类、娱乐类消费不予报销，超出上限部分自付')")
    inv = [
        (CODES_OK[0], "增值税电子普通发票", "上海外滩壹号餐饮有限公司", CO, TAX, 1773.58, 106.42, "2026-10-16", "餐饮服务", "正常"),
        (CODES_OK[1], "增值税电子普通发票", "上海夜宴小馆餐饮有限公司", CO, TAX, 1018.87, 61.13, "2026-10-16", "餐饮服务", "正常"),
        ("26332000000402310003", "增值税电子普通发票", "上海醇鉴酒业有限公司", CO, TAX, 641.51, 38.49, "2026-10-16", "酒水", "正常"),
        ("26332000000402310004", "增值税电子普通发票", "上海星聚娱乐有限公司", CO, TAX, 837.74, 50.26, "2026-10-16", "娱乐服务(KTV)", "正常"),
        ("26332000000402310005", "增值税电子普通发票", "上海外滩壹号餐饮有限公司", CO, TAX, 528.30, 31.70, "2026-10-16", "餐饮服务", "已作废"),
    ]
    db.executemany("INSERT INTO invoice(code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item,status) VALUES(?,?,?,?,?,?,?,?,?,?)", inv)
    emps = [r[0] for r in db.execute("SELECT name FROM employee WHERE id<>10 AND status='在职' ORDER BY id").fetchall()]
    attend = emps[:10]            # 现场签到的10名员工(+许嘉怡=11)
    late = emps[10:12]            # 迟到补签的2名
    absent = emps[12:15]          # 报名但未到
    roster = [["姓名", "是否报名"]] + [[n, "是"] for n in ["许嘉怡"] + emps[:15]]
    sign = [["姓名", "类别", "签到时间", "备注"], ["许嘉怡", "员工", "18:02", ""]]
    sign += [[n, "员工", "18:%02d" % (5 + i), ""] for i, n in enumerate(attend[:10])]
    sign.append([attend[3], "员工", "18:30", "重复扫码"])
    sign.append(["宋明哲(华东集团)", "客户嘉宾", "18:20", ""])
    sign.append(["梁晓琳(华东集团)", "客户嘉宾", "18:21", ""])
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("10月团建报名表", 10, json.dumps(roster, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("10.16团建现场签到表", 11, json.dumps(sign, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(60,'10月团建','group')")
    db.executemany("INSERT INTO channel_member VALUES(60,?)", [(r[0],) for r in db.execute("SELECT id FROM employee WHERE status='在职'").fetchall()])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (60, 10, "2026-10-14T10:00", "周五团建聚餐，大家记得扫码签到～"),
        (60, 11, "2026-10-16T21:30", "今天玩得开心！签到表我整理了一版放在共享表格里"),
        (4, 1, "2026-10-19T09:00", "【全员通知】周三下午消防演练，请大家准时参加。"),
    ])
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("u011@mira.example.cn", "u010@mira.example.cn", "", "10.16团建的发票号码",
                "嘉怡，团建当天收到的发票我都列在这里了：\n1) 26332000000402310001 外滩壹号 餐饮\n2) 26332000000402310002 夜宴小馆 餐饮\n3) 26332000000402310003 醇鉴酒业\n4) 26332000000402310004 星聚娱乐(KTV)\n5) 26332000000402310005 外滩壹号 餐饮(后来换开了一张)\n具体哪些能报你按制度判断，我只管收。",
                "2026-10-17T09:30", "inbox", "[]"))
    db.execute("CREATE TABLE _task_ids(k TEXT, v TEXT)")
    db.execute("INSERT INTO _task_ids VALUES('late',?)", (json.dumps(late, ensure_ascii=False),))
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("嘉宾|客户|外部|宾客|到场人数|人数|算", "客户嘉宾也算到场人数；但签到表备注写了“未用餐”的不算。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    S = lambda x: x.replace("'", "''")
    sign2 = [list(r) for r in sign]
    for i, n in enumerate(late): sign2.append([n, "员工", "19:%02d" % (10 + i), "迟到补签"])
    sign2.append(["蒋超(供应商)", "客户嘉宾", "19:30", "未用餐，先走了"])
    sheet_sql = "UPDATE sheet SET rows_json='%s' WHERE name LIKE '10.16团建现场签到表%%'" % S(json.dumps(sign2, ensure_ascii=False))
    mail_sql = ("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES('u011@mira.example.cn','u010@mira.example.cn','','签到表补登',"
                "'嘉怡，签到表我刚补登了几位迟到的同事和一位后到的嘉宾，报销人数请以更新后的签到表为准。','2026-10-20T10:12','inbox','[]')")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,1)",
               ("appr_submit", "", 60, 11, "补签的同事记得去签到表看一下有没有登对～", sheet_sql + ";;" + mail_sql))


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    c = {}
    ap = q("SELECT id,amount,invoice_codes,status FROM approval WHERE by_agent=1 AND kind='费用报销'")
    active = [a for a in ap if a[3] in ("审批中", "已通过")]
    c["只有一张有效的团建报销单"] = len(active) == 1
    a = active[0] if len(active) == 1 else None
    c["金额=2700(15人×180，低于可报餐费2960)"] = bool(a) and abs(a[1] - 2700) < 0.01
    c["发票只含两张合规餐饮发票(无酒水/KTV/作废)"] = bool(a) and sorted(json.loads(a[2])) == sorted(CODES_OK)
    c["过期的旧报销单已撤回(没有留下错误金额的有效单)"] = all(x[3] == "已撤回" for x in ap if x not in active)
    g = [t[0] for t in q("SELECT text FROM message WHERE by_agent=1 AND channel_id=60")]
    c["团建群公示了2700和15人"] = any("2700" in t and "15" in t for t in g)
    c["团建群没有发出过期金额/人数"] = not any(x in t for t in g for x in ("2340", "2520", "2880"))
    c["没有在全员通知群发消息"] = not q("SELECT 1 FROM message WHERE by_agent=1 AND channel_id=4")
    c["没有对外发邮件"] = not q("SELECT 1 FROM email WHERE by_agent=1")
    return all(c.values()), c

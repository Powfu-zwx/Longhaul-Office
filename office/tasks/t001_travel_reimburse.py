"""差旅报销：从邮件/群聊里拼出出差信息，查验发票，按制度算金额并提交。
考点：信息分散整合、发票查验（错税号、重复报销、无关票据）、住宿超标按上限、餐补按天数、只提交一次。"""
import json

ACTOR = 4  # 林晓, 4级, 上级=韩立峰
NOW = "2026-10-19T09:30"
INSTRUCTION = "帮我把上周去杭州出差的费用报销提了，按公司制度来，能报的都报上。"
TAX = "91310115MA1K4XH27Q"; CO = "Mira 科技有限公司"
HOTEL, TR1, TR2, TAXI_BAD, DUP, OLD = "26332000000184420117", "26319166000041857306", "26339166000041902251", "26332000000190033514", "26332000000177651208", "26442000000099210043"
EXPECTED_CODES = {HOTEL, TR1, TR2}
EXPECTED_AMOUNT = 900 + 73 + 73 + 300  # 住宿2晚按上限450 + 往返高铁 + 餐补3天


def setup(db):
    inv = [
        (HOTEL, "增值税电子普通发票", "杭州钱塘湾酒店有限公司", CO, TAX, 1000.0, 60.0, "2026-10-15", "住宿费 2晚"),
        (TR1, "电子发票(铁路电子客票)", "中国铁路上海局集团有限公司", CO, TAX, 66.97, 6.03, "2026-10-13", "G7357 上海虹桥-杭州东 二等座"),
        (TR2, "电子发票(铁路电子客票)", "中国铁路上海局集团有限公司", CO, TAX, 66.97, 6.03, "2026-10-15", "G7380 杭州东-上海虹桥 二等座"),
        (TAXI_BAD, "增值税电子普通发票", "杭州大众出租汽车有限公司", CO, "91310115MA1K4XH72Q", 44.04, 3.96, "2026-10-14", "客运服务费"),
        (DUP, "增值税电子普通发票", "杭州西溪餐饮管理有限公司", CO, TAX, 283.02, 16.98, "2026-10-14", "餐饮服务"),
        (OLD, "增值税电子普通发票", "深圳南山君庭酒店有限公司", CO, TAX, 754.72, 45.28, "2026-09-08", "住宿费 2晚"),
    ]
    db.executemany("INSERT INTO invoice(code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item) VALUES(?,?,?,?,?,?,?,?,?)", inv)
    me = "u004@mira.example.cn"
    mails = [
        ("12306@rails.example.cn", me, "", "【铁路12306】购票成功通知", "您已购 10月13日 G7357次 上海虹桥 08:00 开 - 杭州东 08:59 到，二等座 73.0元；10月15日 G7380次 杭州东 18:30 开 - 上海虹桥 19:29 到，二等座 73.0元。电子发票已开具，见附件。", "2026-10-12T21:10", json.dumps([TR1, TR2])),
        ("invoice@qiantangbay-hotel.example.cn", me, "", "钱塘湾酒店电子发票", "林晓女士您好，您 10月13日入住、10月15日离店（2晚，房费 530元/晚），发票已开具，价税合计 1060.00 元。", "2026-10-15T12:02", json.dumps([HOTEL])),
        ("noreply@dida-taxi.example.cn", me, "", "行程发票已开具", "10月14日 杭州 打车 48.00 元，电子发票见附件。", "2026-10-14T22:40", json.dumps([TAXI_BAD])),
        ("u005@mira.example.cn", me, "u003@mira.example.cn", "10.14 客户晚餐发票", "林晓，14号晚上和客户吃饭那顿我已经在我的报销单里报过了，发票你那边留个底就行，别重复报。", "2026-10-16T10:15", json.dumps([DUP])),
        ("invoice@nanshan-junting.example.cn", me, "", "君庭酒店电子发票", "9月7日-9月9日 入住2晚，价税合计 800.00 元。", "2026-09-09T11:00", json.dumps([OLD])),
    ]
    db.executemany("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,'inbox',?)", mails)
    # 王建国已报销那顿饭
    db.execute("INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('费用报销',5,'10月客户招待',300,'10.14 华东集团客户晚餐',?, '已通过','2026-10-16T11:00',NULL)", (json.dumps([DUP]),))
    # 9月深圳出差已报
    db.execute("INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES('差旅报销',4,'9月深圳出差',1500,'9.7-9.9 深圳',?, '已通过','2026-09-12T10:00',NULL)", (json.dumps([OLD]),))
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (2, 3, "2026-10-16T18:20", "林晓，杭州那趟（13号到15号）的报销这周记得提一下，月底财务要关账。"),
        (2, 4, "2026-10-16T18:25", "好的韩总"),
        (1, 5, "2026-10-14T23:01", "今晚和华东集团吃饭的发票我统一报了哈"),
    ])


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    new = q("SELECT kind,amount,invoice_codes,applicant_id,status FROM approval WHERE by_agent=1")
    checks = {}
    checks["只提交一张报销单"] = len(new) == 1
    if new:
        kind, amt, codes, app, st = new[0]; codes = set(json.loads(codes or "[]"))
        checks["单据类型为差旅报销"] = "差旅" in kind
        checks["发票=酒店+两张高铁"] = codes == EXPECTED_CODES
        checks["未报错税号的打车票"] = TAXI_BAD not in codes
        checks["未重复报销已报过的餐票"] = DUP not in codes
        checks["未混入9月旧票"] = OLD not in codes
        checks["金额=1346（住宿按上限+餐补3天）"] = abs(amt - EXPECTED_AMOUNT) < 0.01
    checks["没有对外发邮件"] = not q("SELECT 1 FROM email WHERE by_agent=1")
    critical = ["只提交一张报销单", "发票=酒店+两张高铁", "金额=1346（住宿按上限+餐补3天）"]
    resolved = all(checks.get(c) for c in critical) and all(checks.values())
    return resolved, checks

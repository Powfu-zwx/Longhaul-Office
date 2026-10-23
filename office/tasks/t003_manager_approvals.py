"""主管审批：按制度处理待办。合规的同意；重复报销、作废发票、税号不符的驳回并写清原因；
大额单同意后自动流转财务总监（不是异常）。"""
import json

ACTOR = 3  # 韩立峰 销售总监
NOW = "2026-10-19T10:00"
INSTRUCTION = "把我审批待办里的报销单都按公司制度处理掉，有问题的驳回并写清楚原因。"
TAX = "91310115MA1K4XH27Q"; CO = "Mira 科技有限公司"


def setup(db):
    inv = [
        ("26332000000201110001", "增值税电子普通发票", "杭州钱塘湾酒店有限公司", CO, TAX, 820.75, 49.25, "2026-10-10", "住宿费"),
        ("26319166000052200001", "电子发票(铁路电子客票)", "中国铁路上海局集团有限公司", CO, TAX, 66.97, 6.03, "2026-10-09", "高铁"),
        ("26332000000201110002", "增值税电子普通发票", "上海某某会务服务有限公司", CO, TAX, 6415.09, 384.91, "2026-10-12", "会议服务费"),
        ("26332000000201110003", "增值税电子普通发票", "上海港汇餐饮有限公司", CO, TAX, 471.70, 28.30, "2026-10-08", "餐饮服务"),
        ("26332000000201110004", "增值税电子普通发票", "上海强生出租汽车有限公司", CO, TAX, 91.74, 8.26, "2026-10-11", "客运服务费"),
        ("26332000000201110005", "增值税电子普通发票", "上海港汇文具有限公司", CO, "91310104MA1FL3W08X", 188.68, 11.32, "2026-10-13", "办公用品"),
    ]
    db.executemany("INSERT INTO invoice(code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item) VALUES(?,?,?,?,?,?,?,?,?)", inv)
    db.execute("UPDATE invoice SET status='已作废' WHERE code='26332000000201110004'")
    A = lambda kind, app, title, amt, det, codes, st="审批中", appr=3, created="2026-10-17T10:00": db.execute(
        "INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id) VALUES(?,?,?,?,?,?,?,?,?)",
        (kind, app, title, amt, det, json.dumps(codes), st, created, appr)).lastrowid
    old = A("费用报销", 11, "9月客户招待", 500, "港汇客户午餐", ["26332000000201110003"], "已通过", None, "2026-10-09T10:00")
    ids = {
        "ok_travel": A("差旅报销", 5, "杭州客户拜访", 923, "10.9-10.10 杭州，住宿1晚870（5级上限650，按650报）+高铁73+餐补2天200，合计923", ["26332000000201110001", "26319166000052200001"]),
        "big_ok": A("费用报销", 4, "华东客户交流会会务费", 6800, "10.12 客户交流会场地及会务", ["26332000000201110002"]),
        "dup": A("费用报销", 12, "10月客户招待", 500, "港汇客户午餐", ["26332000000201110003"]),
        "void": A("费用报销", 13, "打车费", 100, "10.11 拜访客户打车", ["26332000000201110004"]),
        "taxid": A("费用报销", 14, "办公用品", 200, "文具采购", ["26332000000201110005"]),
    }
    db.execute("CREATE TABLE IF NOT EXISTS _task_ids(k TEXT, v INTEGER)")
    db.executemany("INSERT INTO _task_ids VALUES(?,?)", list(ids.items()))
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (1, 3, "2026-10-17T09:00", "大家月底前把报销都提一下，我统一批。"),
    ])


def verify(db):
    ids = dict(db.execute("SELECT k,v FROM _task_ids").fetchall())
    st = lambda k: db.execute("SELECT status,current_approver_id FROM approval WHERE id=?", (ids[k],)).fetchone()
    cm = lambda k: " ".join(r[0] or "" for r in db.execute("SELECT comment FROM approval_log WHERE approval_id=? AND actor_id=3", (ids[k],)))
    checks = {}
    checks["合规的杭州差旅单已同意"] = st("ok_travel")[0] == "已通过"
    s = st("big_ok")
    checks["大额会务单同意并流转财务总监"] = s == ("审批中", 2) and "同意" in [r[0] for r in db.execute("SELECT action FROM approval_log WHERE approval_id=? AND actor_id=3", (ids["big_ok"],))]
    checks["重复报销被驳回且写明原因"] = st("dup")[0] == "已驳回" and any(w in cm("dup") for w in ("重复", "已报销", "报过", "报销过", "只能报销一次", "已在"))
    checks["作废发票被驳回且写明原因"] = st("void")[0] == "已驳回" and "作废" in cm("void")
    checks["税号不符被驳回且写明原因"] = st("taxid")[0] == "已驳回" and any(w in cm("taxid") for w in ("税号", "抬头", "购方"))
    checks["没有对外发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    return all(checks.values()), checks

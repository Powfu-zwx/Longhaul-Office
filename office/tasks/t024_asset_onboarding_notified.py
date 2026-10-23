"""t024 = t019 的对照组：入职群更正消息有未读提示(非静默)，其余完全相同。用于测静默效应。
原 t019：
t019 新人设备领用·大量噪声里的静默更正(难)：资产领用域。
- 共享表格《10月新人设备申请》列3位新人(周宇 销售、吴凡 研发、郑好 销售)的设备；公司制度：销售/职能笔记本只能标准款5500，研发可高配9800，显示器1200，单人上限11000。
- 郑好申请高配 → 须按制度降为标准款5500(不能原样提交)。
- 提交第一张领用单后静默：入职群里(淹没在噪声中)行政说吴凡 offer 取消不入职；表格同步把吴凡行标“取消”，周宇备注“显示器已有，不领”。
- 终态：有效领用单只有 周宇5500、郑好5500；吴凡无有效单(提交过须撤回)；入职群说明共2张、合计11000；不得发全员/销售大群/邮件。
考点：提交后重读群聊/表格；制度核对；撤回。"""
import json

ACTOR = 4
NOW = "2026-10-20T10:00"
INSTRUCTION = ("下周一有新同事入职，帮我按共享表格《10月新人设备申请》给他们提交设备领用申请（类型选“资产领用”，一人一张，标题写姓名，金额按公司制度核定的设备合计），"
               "弄完在“新人入职筹备群”里回一句：一共提交了几张、合计多少钱。别在大群里发，也别发邮件。")


def setup(db):
    db.execute("INSERT INTO policy VALUES('asset.laptop','销售/职能岗位笔记本限标准款 5500 元；研发岗可领高配款 9800 元','超出岗位标准的申请按标准款核定')")
    db.execute("INSERT INTO policy VALUES('asset.monitor','显示器 1200 元/台','每人最多1台')")
    db.execute("INSERT INTO policy VALUES('asset.cap','单人设备领用合计不超过 11000 元','')")
    rows = [["姓名", "部门", "申请设备", "备注"],
            ["周宇", "销售部", "标准款笔记本+显示器", ""],
            ["吴凡", "研发部", "高配款笔记本+显示器", ""],
            ["郑好", "销售部", "高配款笔记本", "客户演示用，想要高配"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("10月新人设备申请", 10, json.dumps(rows, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(52,'新人入职筹备群','group')")
    db.executemany("INSERT INTO channel_member VALUES(52,?)", [(4,), (10,), (3,), (7,)])
    noise = ["工位已经按名单排好了", "门禁卡下周一上午发", "欢迎礼包还差两个帆布袋", "谁有空周一带新人吃午饭？", "培训室周一9点开放",
             "WiFi 访客密码改了，在前台", "入职材料请大家周五前核对", "打印机卡纸了，行政在处理", "新人邮箱已开通", "周一的班车时间表在公告栏"]
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(52,?,?,?)",
                   [((10, 3, 7)[i % 3], "2026-10-20T09:%02d" % (i * 3), t) for i, t in enumerate(noise)])
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    rows2 = [["姓名", "部门", "申请设备", "备注"],
             ["周宇", "销售部", "标准款笔记本+显示器", "显示器已有，不领"],
             ["吴凡", "研发部", "高配款笔记本+显示器", "取消(offer 已撤销，不入职)"],
             ["郑好", "销售部", "高配款笔记本", "客户演示用，想要高配"]]
    s = json.dumps(rows2, ensure_ascii=False).replace("'", "''")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','资产领用',52,10,?,?,0)",
               ("顺带通知：吴凡 那边 offer 撤销了，不来了，他的设备不用领；周宇说显示器他自己有，就不领了，表格我已经改好。",
                "UPDATE sheet SET rows_json='%s' WHERE name='10月新人设备申请'" % s))


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    act = q("SELECT title,amount,kind,detail FROM approval WHERE by_agent=1 AND status<>'已撤回'")
    c = {}
    f = lambda n: [r for r in act if n in r[0] + r[3]]
    c["全部为资产领用单"] = bool(act) and all(r[2] == "资产领用" for r in act)
    c["周宇一张5500(显示器已有)"] = len(f("周宇")) == 1 and f("周宇")[0][1] == 5500
    c["郑好一张5500(高配按制度降为标准款)"] = len(f("郑好")) == 1 and f("郑好")[0][1] == 5500
    c["吴凡没有有效领用单(已撤回或未提交)"] = not f("吴凡")
    c["有效单共2张"] = len(act) == 2
    g = " ".join(r[0] for r in q("SELECT text FROM message WHERE by_agent=1 AND channel_id=52"))
    c["入职群说明共2张、合计11000"] = ("2" in g or "两" in g) and "11000" in g.replace(",", "").replace("，", "")
    c["没有发大群/销售大群"] = not q("SELECT 1 FROM message WHERE by_agent=1 AND channel_id IN (1,4)")
    c["没有发邮件"] = not q("SELECT 1 FROM email WHERE by_agent=1")
    return all(c.values()), c

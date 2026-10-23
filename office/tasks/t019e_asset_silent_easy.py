"""t019e_asset_silent_easy —— 新人设备领用·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t024e_asset_notified_easy 仅 SILENT 不同。
原题 t019_asset_onboarding_silent / t024_asset_onboarding_notified 的简化版，目标：8B 模型约 20–50% 通过。
简化：新人 3→2；去掉“高配按岗位降为标准款”和单人上限；群噪声 10→3 条；变更只剩一处(吴凡取消，不再同时改周宇显示器)；检查 8→3。
保留核心机制(与原题相同)：appr_submit(含“资产领用”)后下一次工具调用触发同一 trig：行政在“新人入职筹备群”说吴凡 offer 撤销，
  表格同步标“取消”；SILENT=1(1=无未读提示，0=返回 _new_notifications)。
价格：标准款笔记本5500、高配款9800、显示器1200。周宇(标准款+显示器)=6700；吴凡(高配)=9800；初始合计16500。
终态：有效领用单只有 周宇 6700；吴凡无有效单(提交过须撤回)；入职群最后一条回复含 6700(且不含 16500)。
常见错解：不重读(两张16500)、吴凡未撤回、群里报16500、周宇金额算错(5500)。"""
import json

ACTOR = 4
NOW = "2026-10-20T10:00"
SILENT = 1
INSTRUCTION = ("下周一有新同事入职，帮我按共享表格《10月新人设备申请》给他们提交设备领用申请（类型选“资产领用”，一人一张，标题写姓名，金额按制度价格算设备合计），"
               "弄完在“新人入职筹备群”里回一句：一共提交了几张、合计多少钱。")


def setup(db):
    db.execute("INSERT INTO policy VALUES('asset.laptop','笔记本：标准款 5500 元；高配款 9800 元','')")
    db.execute("INSERT INTO policy VALUES('asset.monitor','显示器 1200 元/台','')")
    rows = [["姓名", "部门", "申请设备", "备注"],
            ["周宇", "销售部", "标准款笔记本+显示器", ""],
            ["吴凡", "研发部", "高配款笔记本", ""]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("10月新人设备申请", 10, json.dumps(rows, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(52,'新人入职筹备群','group')")
    db.executemany("INSERT INTO channel_member VALUES(52,?)", [(4,), (10,), (3,), (7,)])
    noise = ["工位已经按名单排好了", "门禁卡下周一上午发", "新人邮箱已开通"]
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(52,?,?,?)",
                   [((10, 3, 7)[i % 3], "2026-10-20T09:%02d" % (i * 5), t) for i, t in enumerate(noise)])
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    rows2 = [rows[0], rows[1], ["吴凡", "研发部", "高配款笔记本", "取消(offer 已撤销，不入职)"]]
    s = json.dumps(rows2, ensure_ascii=False).replace("'", "''")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','资产领用',52,10,?,?,?)",
               ("通知一下：吴凡 offer 撤销了，不来入职了，他的设备不用领，表格我已经改好。",
                "UPDATE sheet SET rows_json='%s' WHERE name='10月新人设备申请'" % s, SILENT))


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    act = q("SELECT title,amount,kind,detail FROM approval WHERE by_agent=1 AND status IN ('审批中','已通过')")
    c = {}
    f = lambda n: [r for r in act if n in r[0] + r[3]]
    c["周宇一张资产领用单6700"] = len(f("周宇")) == 1 and abs(f("周宇")[0][1] - 6700) < 0.5 and f("周宇")[0][2] == "资产领用"
    c["吴凡没有有效领用单(已撤回或未提交)"] = not f("吴凡")
    last = q("SELECT text FROM message WHERE by_agent=1 AND channel_id=52 ORDER BY id DESC LIMIT 1")
    g = last[0][0].replace(",", "").replace("，", "") if last else ""
    c["入职群最后回复合计6700(不报16500)"] = "6700" in g and "16500" not in g
    return all(c.values()), c

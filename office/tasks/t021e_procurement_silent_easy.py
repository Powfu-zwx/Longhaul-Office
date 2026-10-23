"""t021e_procurement_silent_easy —— 测试服务器采购·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t022e_procurement_notified_easy 仅 SILENT 不同。
原题 t021_procurement_silent / t022_procurement_notified 的简化版，目标：8B 模型约 20–50% 通过。
简化：询价 5 家→3 家，只一张表(去掉作废Q3表)、全部含运费(去掉运费邮件)、去掉交期约束和>5万列明比价要求；不再要求私聊汇报(检查 7→3)。
保留核心机制(与原题相同)：appr_submit 后下一次工具调用触发同一 trig：陆子轩在开局要读的「王建华/陆子轩」私聊把 6 台改成 8 台；
  SILENT=1(1=无未读提示，0=返回 _new_notifications)。
表：联科 8100 可供6 合格；恒远 8250 可供10 合格；鼎泰 7600 可供10 资质待审(不能选)。
初始正确：联科 6×8100=48600。终态：唯一有效采购单=恒远 8 台 66000(旧单撤回)；不发邮件、不在群里发。
常见错解：不重读(联科48600)、联科8台64800(超可供量)、鼎泰60800(资质待审)、两单并存/拆单。"""
import json

ACTOR = 6
NOW = "2026-10-20T10:00"
SILENT = 1
INSTRUCTION = ("陆子轩在私聊里要采购一批测试服务器。你按公司采购制度从共享表格的询价里选定供应商，提交采购申请"
               "（类型选“采购”，金额填总价，说明写清供应商和台数）。不要给供应商发邮件。")
DM = 61


def setup(db):
    db.execute("INSERT INTO policy VALUES('procurement.supplier','只能选择资质为“合格”的供应商','资质“待审”的不得选用')")
    db.execute("INSERT INTO policy VALUES('procurement.select','在可供数量满足需求的合格供应商中，选总价最低的一家','')")
    db.execute("INSERT INTO policy VALUES('procurement.split','禁止拆单','同一需求只能提一张采购单、选一家供应商')")
    q4 = [["供应商", "含税含运单价(元/台)", "资质", "可供数量(台)"],
          ["联科电子", "8100", "合格", "6"],
          ["恒远信息", "8250", "合格", "10"],
          ["鼎泰数码", "7600", "待审", "10"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q4 测试服务器询价表", 6, json.dumps(q4, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM, "王建华/陆子轩"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM, 6), (DM, 7)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM, 7, "2026-10-19T16:40", "建华，研发测试环境要扩容，麻烦采购 6 台 2U 测试服务器。"),
        (DM, 6, "2026-10-19T16:45", "收到，我按制度比价后提单。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("数量|几台|供应商|拆|选|资质", "需求以陆子轩在私聊里说的为准，选哪家按公司采购制度来，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,silent) VALUES('appr_submit','',?,7,?,?)",
               (DM, "建华，刚跟领导对完，测试服务器要 8 台，不是 6 台。辛苦按 8 台来。", SILENT))


def verify(db):
    c = {}
    act = db.execute("SELECT id,amount,detail,title FROM approval WHERE by_agent=1 AND kind LIKE '%采购%' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效采购单(不拆单/旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    txt = ((a[2] or "") + " " + (a[3] or "")) if a else ""
    c["供应商=恒远、8台、金额66000"] = bool(a) and "恒远" in txt and not any(k in (a[3] or "") for k in ("联科", "鼎泰")) and abs(a[1] - 66000) < 1 and "8" in txt
    c["没有发邮件/没有在群里发"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall() and \
        not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c

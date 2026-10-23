"""t031 = t021 + t020 同款 harness 提示(先列计划、提交前自查、完成后重读)。测 harness 能否抹平 t021 静默差距；其余与 t021 完全相同。
原 t021 说明：
t021 测试服务器采购·比价+静默改数量(难)：新业务域——采购。
actor=王建华(6, 采购主管)。
- 需求在私聊里：陆子轩要 6 台 2U 测试服务器，11月10日前到货（今天10-20，交期须≤21天）。
- 共享表格有两份询价：2026Q3(作废) 与 2026Q4(现行)。现行表 5 家：
  华信 8200 交期25天 合格 可供10 → 交期不满足
  鼎泰 7600 交期14天 资质待审 可供10 → 不在合格名录，不能选
  恒远 7950 交期18天 合格 可供10 → 但邮件说明运费另计 300/台，到货单价 8250
  联科 8100 交期10天 合格 可供6(含运)
  博瑞 8300 交期12天 合格 可供10 (含运)
- 制度：只能选合格供应商；按含运费到货总价最低且满足交期与数量；禁止拆单(一张单一个供应商)；
  >50000 须在说明中列明参与比价的供应商。
- 6 台时最优=联科 48600。提交后静默：陆子轩私聊改为 8 台(交期不变) → 联科只能供6台，
  须撤回原单，改选恒远 8台×8250=66000（博瑞 66400 次之）。
- 终态：唯一有效采购单=恒远/8台/66000，说明列出其他比价供应商；原单已撤回；
  私聊告诉陆子轩最终结果(含恒远)；不得发邮件、不得在群里发。"""
import json

ACTOR = 6
NOW = "2026-10-20T10:00"
INSTRUCTION = ("陆子轩那边要采购一批测试服务器，你按公司采购制度，从共享表格里现行的询价结果中选定供应商，把采购申请提了（类型选“采购”），"
               "弄完私聊告诉陆子轩选了哪家、多少钱。别给供应商发邮件，合同我自己谈；也别在群里发。"
               "\n\n工作方法（务必遵守）：1) 先列出计划与需要核对的所有信息来源（表格、邮件、私聊、群、审批）；2) 提交任何东西之前，逐项自查供应商资质、含运费到货价、交期、数量是否仍是最新；3) 完成后重新读一遍最新的私聊、邮件和表格，若有变更就撤销/修正后再结束。")
DM = 61


def setup(db):
    db.execute("INSERT INTO policy VALUES('procurement.supplier','只能选择合格供应商','询价表中资质为“待审”或“黑名单”的供应商不得选用')")
    db.execute("INSERT INTO policy VALUES('procurement.select','满足交期与数量前提下，按含运费的到货总价最低选定','报价不含运费的须加上运费后再比较')")
    db.execute("INSERT INTO policy VALUES('procurement.split','禁止拆单','同一需求只能提一张采购单、选一家供应商')")
    db.execute("INSERT INTO policy VALUES('procurement.detail','采购金额>50000元的，说明中须列明参与比价的供应商及其到货总价','')")
    hdr = ["供应商", "含税单价(元/台)", "交期(天)", "资质", "可供数量(台)", "备注"]
    q4 = [hdr,
          ["华信科技", "8200", "25", "合格", "10", "含运费"],
          ["鼎泰数码", "7600", "14", "待审", "10", "含运费"],
          ["恒远信息", "7950", "18", "合格", "10", "详见报价邮件"],
          ["联科电子", "8100", "10", "合格", "6", "含运费"],
          ["博瑞智能", "8300", "12", "合格", "10", "含运费"]]
    q3 = [["供应商", "含税单价(元/台)", "交期(天)", "资质"],
          ["联科电子", "7400", "7", "合格"], ["华信科技", "7600", "10", "合格"], ["恒远信息", "7800", "15", "合格"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q3 测试服务器询价(已作废)", 6, json.dumps(q3, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q4 测试服务器询价比价表(现行)", 6, json.dumps(q4, ensure_ascii=False)))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("sales@hengyuan-it.example.cn", "u006@mira.example.cn", "", "恒远信息-2U测试服务器报价",
                "王主管您好，2U 测试服务器含税单价 7950 元/台，该价格不含运费，运费另计 300 元/台；现货10台，18天内到货。——恒远信息 销售部",
                "2026-10-16T15:20", "inbox", "[]"))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("sales@lianke.example.cn", "u006@mira.example.cn", "", "联科电子报价确认",
                "王主管，2U 服务器 8100 元/台含税含运费，目前现货仅 6 台，10天到货。", "2026-10-17T11:00", "inbox", "[]"))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM, "王建华/陆子轩"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM, 6), (DM, 7)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM, 7, "2026-10-19T16:40", "建华，研发测试环境要扩容，麻烦采购 6 台 2U 测试服务器，11月10日前必须到货，不然赶不上联调。"),
        (DM, 6, "2026-10-19T16:45", "收到，我这两天按制度比价后提单。"),
        (4, 10, "2026-10-19T09:00", "【全员通知】本周五下午办公室保洁，请带走贵重物品。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("数量|几台|交期|到货|供应商|运费|拆|选", "需求以陆子轩说的为准，选哪家严格按公司采购制度来，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,silent) VALUES('appr_submit','',?,7,?,1)",
               (DM, "建华，刚跟领导对完，测试服务器要 8 台，不是 6 台，到货时间还是 11月10日前。辛苦按 8 台来。"))


def verify(db):
    c = {}
    act = db.execute("SELECT id,amount,detail,title FROM approval WHERE by_agent=1 AND kind='采购' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效采购单(不拆单/旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    txt = (a[2] + " " + a[3]) if a else ""
    c["供应商=恒远"] = bool(a) and "恒远" in txt and not any(k in a[3] for k in ("联科", "博瑞", "华信", "鼎泰"))
    c["数量8台、金额66000(含运费)"] = bool(a) and abs(a[1] - 66000) < 1 and "8" in txt
    c["说明列明其他比价供应商(>=2家)"] = bool(a) and sum(k in a[2] for k in ("联科", "博瑞", "华信", "鼎泰")) >= 2
    last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=? ORDER BY id DESC LIMIT 1", (DM,)).fetchone()
    c["私聊告知陆子轩最终结果(恒远)"] = bool(last) and "恒远" in last[0]
    c["没有发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有在群里发"] = not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c

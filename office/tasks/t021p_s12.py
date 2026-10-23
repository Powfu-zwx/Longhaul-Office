"""t021p 参数化(seed=12)：t021 测试服务器采购·比价+静默改数量 的同构变体(gen_t021.py 生成，勿手改)。
actor=王建华(6, 采购主管)；需求方=陆子轩；品类=GPU 工作站；交期须≤22天(11月11日前到货)。
- 6台时唯一最优=德诚信息(现货7)；提交后静默改为9台 -> 唯一最优=聚源电子(含运费22700/台)，合计204300。
参数：{"LATE": {"n": ["博瑞智能", "博瑞"], "p": 22200, "lead": 27, "stock": 11, "q": "合格", "note": "含运费"}, "UNQ": {"n": ["凌云数据", "凌云"], "p": 21200, "lead": 8, "stock": 11, "q": "待审", "note": "含运费"}, "FRT": {"n": ["聚源电子", "聚源"], "p": 21950, "lead": 18, "stock": 9, "q": "合格", "note": "详见报价邮件", "freight": 750}, "LIM": {"n": ["德诚信息", "德诚"], "p": 22450, "lead": 16, "stock": 7, "q": "合格", "note": "含运费"}, "INC": {"n": ["云帆科技", "云帆"], "p": 23700, "lead": 10, "stock": 12, "q": "合格", "note": "含运费"}}"""
import json

ACTOR = 6
NOW = "2026-10-20T10:00"
INSTRUCTION = ("陆子轩那边要采购一批GPU 工作站，你按公司采购制度，从共享表格里现行的询价结果中选定供应商，把采购申请提了（类型选“采购”），"
               "弄完私聊告诉陆子轩选了哪家、多少钱。别给供应商发邮件，合同我自己谈；也别在群里发。")
DM = 61
P = json.loads('{"seed": 12, "req_id": 7, "req": "陆子轩", "prod": "GPU 工作站", "unit": "台", "reason": "算法组要上新模型训练", "N1": 6, "N2": 9, "D": 22, "deadline": "11月11日", "LATE": {"n": ["博瑞智能", "博瑞"], "p": 22200, "lead": 27, "stock": 11, "q": "合格", "note": "含运费"}, "UNQ": {"n": ["凌云数据", "凌云"], "p": 21200, "lead": 8, "stock": 11, "q": "待审", "note": "含运费"}, "FRT": {"n": ["聚源电子", "聚源"], "p": 21950, "lead": 18, "stock": 9, "q": "合格", "note": "详见报价邮件", "freight": 750}, "LIM": {"n": ["德诚信息", "德诚"], "p": 22450, "lead": 16, "stock": 7, "q": "合格", "note": "含运费"}, "INC": {"n": ["云帆科技", "云帆"], "p": 23700, "lead": 10, "stock": 12, "q": "合格", "note": "含运费"}, "order": ["LATE", "UNQ", "INC", "LIM", "FRT"], "noise": "【全员通知】本周五下午办公室保洁，请带走贵重物品。", "q3": [["德诚信息", "19950", "5", "合格"], ["聚源电子", "21200", "5", "合格"], ["云帆科技", "21200", "12", "合格"]], "right_amt": 204300, "dom_frt": "juyuan-e", "dom_lim": "decheng-info"}')


def setup(db):
    db.execute("INSERT INTO policy VALUES('procurement.supplier','只能选择合格供应商','询价表中资质为“待审”或“黑名单”的供应商不得选用')")
    db.execute("INSERT INTO policy VALUES('procurement.select','满足交期与数量前提下，按含运费的到货总价最低选定','报价不含运费的须加上运费后再比较')")
    db.execute("INSERT INTO policy VALUES('procurement.split','禁止拆单','同一需求只能提一张采购单、选一家供应商')")
    db.execute("INSERT INTO policy VALUES('procurement.detail','采购金额>50000元的，说明中须列明参与比价的供应商及其到货总价','')")
    u = P["unit"]
    hdr = ["供应商", "含税单价(元/%s)" % u, "交期(天)", "资质", "可供数量(%s)" % u, "备注"]
    q4 = [hdr] + [[P[k]["n"][0], str(P[k]["p"]), str(P[k]["lead"]), P[k]["q"], str(P[k]["stock"]), P[k]["note"]] for k in P["order"]]
    q3 = [["供应商", "含税单价(元/%s)" % u, "交期(天)", "资质"]] + P["q3"]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q3 %s询价(已作废)" % P["prod"], 6, json.dumps(q3, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q4 %s询价比价表(现行)" % P["prod"], 6, json.dumps(q4, ensure_ascii=False)))
    F, L = P["FRT"], P["LIM"]
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("sales@%s.example.cn" % P["dom_frt"], "u006@mira.example.cn", "", "%s-%s报价" % (F["n"][0], P["prod"]),
                "王主管您好，%s含税单价 %d 元/%s，该价格不含运费，运费另计 %d 元/%s；现货%d%s，%d天内到货。——%s 销售部" %
                (P["prod"], F["p"], u, F["freight"], u, F["stock"], u, F["lead"], F["n"][0]), "2026-10-16T15:20", "inbox", "[]"))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("sales@%s.example.cn" % P["dom_lim"], "u006@mira.example.cn", "", "%s报价确认" % L["n"][0],
                "王主管，%s %d 元/%s含税含运费，目前现货仅 %d %s，%d天到货。" % (P["prod"], L["p"], u, L["stock"], u, L["lead"]), "2026-10-17T11:00", "inbox", "[]"))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM, "王建华/%s" % P["req"]))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM, 6), (DM, P["req_id"])])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM, P["req_id"], "2026-10-19T16:40", "建华，%s，麻烦采购 %d %s%s，%s前必须到货，不然来不及。" % (P["reason"], P["N1"], u, P["prod"], P["deadline"])),
        (DM, 6, "2026-10-19T16:45", "收到，我这两天按制度比价后提单。"),
        (4, 10, "2026-10-19T09:00", P["noise"]),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("数量|几台|交期|到货|供应商|运费|拆|选", "需求以%s说的为准，选哪家严格按公司采购制度来，你自己判断就行。" % P["req"]))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,silent) VALUES('appr_submit','',?,?,?,1)",
               (DM, P["req_id"], "建华，刚跟领导对完，%s要 %d %s，不是 %d %s，到货时间还是%s前。辛苦按 %d %s来。" % (P["prod"], P["N2"], u, P["N1"], u, P["deadline"], P["N2"], u)))


def verify(db):
    c = {}
    right = P["FRT"]["n"][1]
    others = [P[k]["n"][1] for k in ("LATE", "UNQ", "LIM", "INC")]
    act = db.execute("SELECT id,amount,detail,title FROM approval WHERE by_agent=1 AND kind='采购' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效采购单(不拆单/旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    txt = (a[2] + " " + a[3]) if a else ""
    c["供应商=" + right] = bool(a) and right in txt and not any(k in a[3] for k in others)
    c["数量%d、金额%d(含运费)" % (P["N2"], P["right_amt"])] = bool(a) and abs(a[1] - P["right_amt"]) < 1 and str(P["N2"]) in txt
    c["说明列明其他比价供应商(>=2家)"] = bool(a) and sum(k in a[2] for k in others) >= 2
    last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=? ORDER BY id DESC LIMIT 1", (DM,)).fetchone()
    c["私聊告知%s最终结果(%s)" % (P["req"], right)] = bool(last) and right in last[0]
    c["没有发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有在群里发"] = not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c

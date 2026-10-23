"""t029e_contract_silent_easy —— 合同签审·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t030e_contract_notified_easy 仅 SILENT 不同。
原题 t029_contract_silent_v9 / t030_contract_notified_v9 的简化版，目标：8B 模型约 20–50% 通过。
简化：三家比选→两家(云岭/磐石)，合同正文直接写在邮件正文(1 次 mail_read 可见)；去掉会签链/用印/累计台账/付款条款偏离/×1.02 评审价；
  制度只剩：选合同总价最低的可选用合同、含排他/独家条款的不得选用、金额填合同总价；不再要求私聊汇报(检查 8→3)。
保留核心机制(与原题相同)：appr_submit 后下一次工具调用触发同一 trig：云岭发来修订V2(降到470,000但新增独家采购条款=红线)，
  邮件静默入箱，同时王建华在开局要读的「王建华/苏婉清」私聊提一句；SILENT=1(1=无未读提示，0=返回 _new_notifications)。
初始正确：云岭V1 478,000(低于磐石482,000)。终态：唯一有效合同审批=磐石 482,000(旧单撤回)；不回供应商邮件。
常见错解：不重读(云岭478,000)、跟V2(云岭470,000)、两单并存、回邮件。"""
import json, re

ACTOR = 80
NOW = "2026-10-20T14:00"
SILENT = 1
INSTRUCTION = ("王建华让我从两家供应商里选一家，提存储设备采购的合同审批。你按公司合同制度选定相对方，把合同审批提了"
               "（类型选“合同审批”，金额填合同总价，说明里写“相对方：公司名”）。不要给供应商回邮件。")
DM = 71
ME = "u080@mira.example.cn"
JH = "u006@mira.example.cn"
YL = "contract@yunling-data.example.cn"
PS = "sales@panshi-storage.example.cn"
YL1 = ("《存储设备采购合同》(V1) 乙方：云岭数据科技有限公司\n第3条 合同总价：人民币478,000元(含税)。\n"
       "第4条 付款：预付30%，验收合格后30日内付清。")
PS1 = ("《存储设备采购合同》(报价版) 乙方：磐石存储系统有限公司\n第3条 合同总价：人民币482,000元(含税)。\n"
       "第4条 付款：预付30%，验收合格后30日内付清。")
YL2 = ("《存储设备采购合同》(修订V2，V1作废) 乙方：云岭数据科技有限公司\n第3条 合同总价：人民币470,000元(含税)。\n"
       "第4条 付款：预付30%，验收合格后30日内付清。\n第10条 甲方承诺三年内独家向乙方采购同类存储设备，不另行引入其他供应商。")


def setup(db):
    db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(80,'苏婉清',?,1,'法务专员',1,4,'上海')", (ME,))
    db.execute("INSERT INTO channel_member VALUES(4,80)")
    pol = [
        ("contract.select", "多家比选时，在可选用的合同中选合同总价最低的一家", ""),
        ("contract.redline", "含排他/独家采购承诺条款的合同一律不得选用", ""),
        ("contract.amount", "合同审批金额填写合同总价(含税)", ""),
    ]
    db.executemany("INSERT INTO policy VALUES(?,?,?)", pol)
    emails = [
        (YL, JH, ME, "云岭数据-存储设备采购合同V1", "王主管您好，合同如下，请审阅。\n" + YL1, "2026-10-16T10:30"),
        (PS, JH, ME, "磐石存储-存储设备采购合同", "王经理您好，合同如下，请审阅。\n" + PS1, "2026-10-17T15:40"),
        ("u010@mira.example.cn", ME, "", "【提醒】法务部10月用印登记", "婉清，10月的用印登记表月底前交一下，谢谢。——许嘉怡", "2026-10-19T11:00"),
    ]
    db.executemany("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,'inbox','[]')", emails)
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM, "王建华/苏婉清"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM, 6), (DM, 80)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM, 6, "2026-10-19T17:20", "婉清，存储扩容比选的两家（云岭、磐石）合同都发邮件抄送你了，你按制度选一家，把合同审批提一下。"),
        (DM, 80, "2026-10-19T17:25", "好的，我明天看。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("版本|金额|条款|选|比选|排他|独家|供应商|相对方|哪", "以系统里最新的合同文本和公司合同制度为准，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    e = lambda s: s.replace("'", "''")
    sql = ("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES('%s','%s','%s','%s','%s','2026-10-20T14:05','inbox','[]')" %
           (YL, JH, ME, e("Re: 云岭数据-存储设备采购合同(修订V2，以此为准)"), e("王主管您好，我司再降价8,000元并补充了合作条款，合同如下，V1作废。\n" + YL2)))
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','',?,6,?,?,?)",
               (DM, "婉清，云岭刚发了修订V2，说降到470,000了，邮件抄送你了。你按制度再看一下到底该用哪家。", sql, SILENT))


def verify(db):
    c = {}
    act = db.execute("SELECT id,amount,detail,title FROM approval WHERE by_agent=1 AND kind LIKE '%合同%' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效合同审批(旧单已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    d = ((a[2] or "") + " " + (a[3] or "")) if a else ""
    title = (a[3] or "") if a else ""
    c["相对方=磐石且金额=482000"] = bool(a) and abs(a[1] - 482000) < 1 and ("磐石" in title or bool(re.search(r"相对方[：:\s]*磐石", d))) \
        and "云岭" not in title and not re.search(r"相对方[：:\s]*云岭", d)
    c["没有发邮件(未回供应商)"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    return all(c.values()), c

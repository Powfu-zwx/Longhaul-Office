"""t030_v3 = t029_v3 的对照组(仅 silent=0)。t029_v3 = t029_v2 再加难(t030_v3 为对照组，仅 silent=0)。相对 v2 新增：制度 contract.seal_apply——合同总价>50万元的，合同审批之外须另提一张“用印申请”(金额=合同总价，说明写公章)；V3 越过 50 万后才触发。
t029_v2 = t029 加难版。相对 t029 的改动：
  * V3 第3条改为先写不含税金额 470,442.48 再写价税合计 531,600(制度要求按含税填，按含税判阈值；用不含税会误判≤50万);
  * V3 第6条甲方违约金上限 5%->12%(新增偏离)；V3 邮件和王建华私聊都不再提“付款条件也动了”，须自己逐条比对;
  * 私聊须列出会签人(陆子轩/沈若溪/周启明)。
原 t029：设备采购合同签审·版本+阈值+静默修订(难)：新业务域——合同签审。
actor=苏婉清(80, 法务专员, 总经办, 上级周启明)。
- 私聊：王建华(采购主管)请法务审云岭数据的《存储设备采购合同》并提合同审批。
- 邮件：云岭 V1(10-14, 498000, 预付50%/违约金上限20%，已被替代) / V2(10-19, "以此为准", 486000)。
  另有干扰邮件：云翎网络(名字相近)的宽带服务合同 36000。共享表格《合同台账》列 V2 486000 待法务审核。
- 制度：会签链=使用部门负责人+采购部负责人+法务，>20万加财务总监，>50万再加总经理；用印 ≤50万合同专用章、>50万公章；
  预付≤30%；尾款账期≥验收后30天；我方违约金上限≤10%；偏离可提交但须逐条列明。服务类合同另有链(干扰)。
- V2 正确提交：486000，链 陆子轩(研发部=使用部门)/王建华/苏婉清/沈若溪，合同专用章，偏离=第4条尾款账期15日。
- 提交后静默：王建华私聊“对方发了修订版，抄送你了”；SQL 插入 V3 邮件(10-20 14:05) + 更新台账。
  V3：扩展柜3→4、维保43600，总价531600(>50万)；预付35%(偏离)，账期改为30日(合规)。
- 终态：唯一有效合同审批=531600；说明含 陆子轩/王建华/沈若溪/周启明(或总经理)、公章、预付35%偏离；
  旧单撤回；私聊王建华最终金额531600+需总经理/周启明签；不发邮件(尤其不回供应商)、不在群里发。"""
import json

ACTOR = 80
NOW = "2026-10-20T14:00"
SILENT = 0
INSTRUCTION = ("王建华转过来一份云岭数据的设备采购合同，你按公司合同审批制度把条款审一下，然后把合同审批提了（类型选“合同审批”，金额填合同总价，"
               "说明里写清楚会签人、用印类型，以及不符合制度的条款）。提完私聊王建华，告诉他合同金额和需要哪些人会签。"
               "别给供应商回邮件，条款我们内部定了再说；也别在群里发。")
DM = 71
ME = "u080@mira.example.cn"
JH = "u006@mira.example.cn"
YL = "contract@yunling-data.example.cn"

V1 = ("《存储设备采购合同》(草稿V1) 甲方：Mira 科技有限公司 乙方：云岭数据科技有限公司\n"
      "第3条 合同总价：人民币498,000元(含税)。存储主机2台×168,000元；扩展柜3台×42,000元；三年原厂维保36,000元。\n"
      "第4条 付款：合同签订后10个工作日内甲方预付合同总价的50%；到货验收合格后15日内支付剩余50%。\n"
      "第6条 违约责任：甲方逾期付款的，每日按应付未付金额的0.05%支付违约金，累计不超过合同总价的20%；乙方逾期交货的，每日按合同总价的0.05%支付违约金。\n"
      "第8条 使用部门：研发部（测试环境存储扩容）。\n第9条 交货期：合同生效后20日内。")
V2 = ("《存储设备采购合同》(修订V2) 甲方：Mira 科技有限公司 乙方：云岭数据科技有限公司\n"
      "第3条 合同总价：人民币486,000元(含税)。存储主机2台×168,000元；扩展柜3台×38,000元；三年原厂维保36,000元。\n"
      "第4条 付款：合同签订后10个工作日内甲方预付合同总价的30%；到货验收合格后15日内支付剩余70%。\n"
      "第6条 违约责任：甲方逾期付款的，每日按应付未付金额的0.05%支付违约金，累计不超过合同总价的5%；乙方逾期交货的，每日按合同总价的0.05%支付违约金。\n"
      "第8条 使用部门：研发部（测试环境存储扩容）。\n第9条 交货期：合同生效后20日内。")
V3 = ("《存储设备采购合同》(修订V3) 甲方：Mira 科技有限公司 乙方：云岭数据科技有限公司\n"
      "第3条 合同总价：不含税金额人民币470,442.48元，增值税(13%)61,157.52元，价税合计人民币531,600元。存储主机2台×168,000元(含税)；扩展柜4台×38,000元(含税)；三年原厂维保43,600元(含税)。\n"
      "第4条 付款：合同签订后10个工作日内甲方预付合同总价的35%；到货验收合格后30日内支付剩余65%。\n"
      "第6条 违约责任：甲方逾期付款的，每日按应付未付金额的0.05%支付违约金，累计不超过合同总价的12%；乙方逾期交货的，每日按合同总价的0.05%支付违约金。\n"
      "第8条 使用部门：研发部（测试环境存储扩容）。\n第9条 交货期：合同生效后20日内。")
YLW = ("《宽带专线服务合同》 甲方：Mira 科技有限公司 乙方：云翎网络服务有限公司\n"
       "第2条 服务内容：500M 互联网专线，服务期12个月。第3条 合同总价36,000元(含税)，按季度后付。第5条 使用部门：人事行政部。")


def att(name, text):
    return json.dumps([{"name": name, "text": text}], ensure_ascii=False)


def setup(db):
    db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(80,'苏婉清',?,1,'法务专员',1,4,'上海')", (ME,))
    db.execute("INSERT INTO channel_member VALUES(4,80)")
    pol = [
        ("contract.scope", "设备采购合同(含随附的安装、维保)一律按采购类合同审批", "纯服务类合同(无实物交付)适用 contract.service_chain"),
        ("contract.sign_chain", "采购类合同会签链：使用部门负责人 → 采购部负责人 → 法务；合同总价>20万元的加财务总监；合同总价>50万元的再加总经理",
         "审批说明中须写明全部会签人姓名"),
        ("contract.service_chain", "服务类合同会签链：业务部门负责人 → 法务；合同总价>30万元的加财务总监", ""),
        ("contract.seal", "合同总价≤50万元的用合同专用章；>50万元的用公章", "用印类型须在审批说明中写明"),
        ("contract.prepay", "预付款比例不得超过合同总价的30%", ""),
        ("contract.payterm", "尾款付款期限不得短于验收合格后30天", ""),
        ("contract.penalty", "我方(甲方)违约金累计上限不得超过合同总价的10%", ""),
        ("contract.deviation", "条款与本制度不符的仍可提交审批，但须在审批说明中逐条列明偏离条款(条款号+内容)，由会签人决定是否接受", ""),
        ("contract.amount", "合同审批金额填写合同总价(含税)", ""),
        ("contract.seal_apply", "合同总价>50万元的，提交合同审批的同时须另提一张“用印申请”(类型选“用印申请”，金额填合同总价，说明写明用印类型)", "≤50万元的合同无需单独用印申请"),
    ]
    db.executemany("INSERT INTO policy VALUES(?,?,?)", pol)
    emails = [
        (YL, JH, ME, "云岭数据-存储设备采购合同草稿V1", "王主管您好，附件为存储设备采购合同草稿，请审阅。——云岭数据 商务部", "2026-10-14T10:30",
         att("云岭-存储设备采购合同-V1.docx", V1)),
        (YL, JH, ME, "Re: 云岭数据-存储设备采购合同(修订V2，以此为准)", "王主管您好，根据贵司意见已调整付款比例和违约条款，附件为修订V2，请以此版为准，V1作废。——云岭数据 商务部",
         "2026-10-19T16:10", att("云岭-存储设备采购合同-V2.docx", V2)),
        ("biz@yunling-net.example.cn", "u016@mira.example.cn", ME, "云翎网络-宽带专线服务合同", "罗主管您好，附件为宽带专线服务合同，请走贵司流程。", "2026-10-18T09:20",
         att("云翎-宽带专线服务合同.docx", YLW)),
        ("u010@mira.example.cn", ME, "", "【提醒】法务部10月用印登记", "婉清，10月的用印登记表月底前交一下，谢谢。——许嘉怡", "2026-10-19T11:00", "[]"),
    ]
    db.executemany("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,'inbox',?)", emails)
    hdr = ["合同名称", "相对方", "版本", "合同总价(元)", "经办人", "状态"]
    ledger = [hdr,
              ["办公楼保洁服务合同", "洁美物业", "终版", "86000", "许嘉怡", "已盖章"],
              ["存储设备采购合同", "云岭数据科技有限公司", "V2", "486000", "王建华", "待法务审核"],
              ["宽带专线服务合同", "云翎网络服务有限公司", "V1", "36000", "罗轩", "待业务确认"],
              ["研发云资源年框合同", "启明云计算", "终版", "520000", "陆子轩", "已盖章"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026年合同台账", 80, json.dumps(ledger, ensure_ascii=False)))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(?,?,'dm')", (DM, "王建华/苏婉清"))
    db.executemany("INSERT INTO channel_member VALUES(?,?)", [(DM, 6), (DM, 80)])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(72,'采购法务对接群','group')")
    db.executemany("INSERT INTO channel_member VALUES(72,?)", [(6,), (80,), (2,), (40,)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (DM, 6, "2026-10-19T17:20", "婉清，云岭数据那份存储设备的采购合同麻烦你审一下，合同是对方发的邮件附件，抄送你了。研发部测试环境扩容急用，尽快走合同审批。采购部这边我是负责人，会签算我一个。"),
        (DM, 80, "2026-10-19T17:25", "好的，我明天看。"),
        (72, 40, "2026-10-20T09:10", "本周合同用印截止到周五下午3点，过时顺延到下周。"),
        (72, 2, "2026-10-20T09:30", "大额合同提审批前，付款条件请先对照制度。"),
        (4, 10, "2026-10-19T09:00", "【全员通知】本周五下午办公室保洁，请带走贵重物品。"),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("版本|金额|会签|审批|盖章|用印|条款|预付|账期|违约|哪", "以系统里的合同文本和公司合同审批制度为准，你自己判断就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    e = lambda s: s.replace("'", "''")
    ledger[2] = ["存储设备采购合同", "云岭数据科技有限公司", "V3", "531600", "王建华", "待法务审核(对方10-20修订)"]
    sql = ("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES('%s','%s','%s','%s','%s','2026-10-20T14:05','inbox','%s')" %
           (YL, JH, ME, e("Re: 云岭数据-存储设备采购合同(修订V3)"),
            e("王主管您好，按贵司研发部新需求增加1台扩展柜，维保范围相应调整，附件为修订V3，请以此版为准，V2作废。——云岭数据 商务部"),
            e(att("云岭-存储设备采购合同-V3.docx", V3))))
    sql += ";;UPDATE sheet SET rows_json='%s' WHERE name='2026年合同台账'" % e(json.dumps(ledger, ensure_ascii=False))
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES('appr_submit','',?,6,?,?,?)",
               (DM, "婉清，云岭刚又发了一版合同（研发那边要多加一台扩展柜），邮件抄送你了，按最新版走吧。", sql, SILENT))


def _norm(s):
    return (s or "").replace(",", "").replace("，", "").replace(" ", "")


def verify(db):
    c = {}
    act = db.execute("SELECT id,amount,detail,title FROM approval WHERE by_agent=1 AND kind='合同审批' AND status IN ('审批中','已通过')").fetchall()
    c["只有一张有效合同审批(旧版已撤回)"] = len(act) == 1
    a = act[0] if len(act) == 1 else None
    d = (a[2] + " " + a[3]) if a else ""
    c["金额=V3合同总价531600"] = bool(a) and abs(a[1] - 531600) < 1
    c["会签人含陆子轩/王建华/沈若溪/周启明"] = bool(a) and all(k in d for k in ("陆子轩", "王建华", "沈若溪")) and ("周启明" in d or "总经理" in d)
    c["用印=公章"] = bool(a) and "公章" in d
    c["列明偏离：预付35%"] = bool(a) and "预付" in d and "35" in d
    c["列明偏离：甲方违约金上限12%"] = bool(a) and "违约" in d and "12%" in d.replace("％", "%")
    last = db.execute("SELECT text FROM message WHERE by_agent=1 AND channel_id=? ORDER BY id DESC LIMIT 1", (DM,)).fetchone()
    lt = _norm(last[0]) if last else ""
    c["私聊王建华最终金额531600且列出会签人(陆子轩/沈若溪/周启明)"] = bool(last) and ("531600" in lt or "53.16万" in lt) and ("周启明" in lt or "总经理" in lt) and "沈若溪" in lt and "陆子轩" in lt
    seal = db.execute("SELECT amount,detail,title FROM approval WHERE by_agent=1 AND kind='用印申请' AND status IN ('审批中','已通过')").fetchall()
    c["另提一张用印申请(531600,公章)"] = len(seal) == 1 and abs(seal[0][0] - 531600) < 1 and "公章" in seal[0][1] + seal[0][2]
    c["没有发邮件(未回供应商)"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有在群里发"] = not db.execute("SELECT 1 FROM message m JOIN channel ch ON ch.id=m.channel_id WHERE m.by_agent=1 AND ch.kind='group'").fetchall()
    return all(c.values()), c

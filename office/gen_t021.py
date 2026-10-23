#!/usr/bin/env python3
"""t021 参数化：seed -> tasks/t021p_s<seed>.py ；`--print` 只打印参数 json。
结构与 t021 相同(不改原 t021)：5 家报价，角色
  LATE 交期超限(合格,含运)  UNQ 资质待审(最便宜)  FRT 报价最低的合格可行家但邮件说明运费另计
  LIM  含运、到货价最低但现货只够 N1 台  INC 含运、到货价第二
初始需求 N1 台：唯一最优=LIM；提交后静默改为 N2 台(交期不变)：LIM 现货不足 -> 唯一最优=FRT(含运费)。
生成时断言最优唯一，且常见错误答案(不重读/忽略运费/选INC/选待审/选超交期)的供应商或金额与正确答案不同。
usage: python3 gen_t021.py [--print] 1 2 3 ..."""
import json, os, random, sys

SUP = [("华信科技", "华信"), ("鼎泰数码", "鼎泰"), ("恒远信息", "恒远"), ("联科电子", "联科"), ("博瑞智能", "博瑞"), ("启航网络", "启航"),
       ("天弘系统", "天弘"), ("海纳计算", "海纳"), ("云帆科技", "云帆"), ("聚源电子", "聚源"), ("凌云数据", "凌云"), ("德诚信息", "德诚")]
DOM = {"华信": "huaxin", "鼎泰": "dingtai", "恒远": "hengyuan-it", "联科": "lianke", "博瑞": "borui", "启航": "qihang-net", "天弘": "tianhong-sys",
       "海纳": "haina-hpc", "云帆": "yunfan-tech", "聚源": "juyuan-e", "凌云": "lingyun-data", "德诚": "decheng-info"}
# (requester id, name, product, unit, base price range, reason)
REQ = [(7, "陆子轩", "2U 测试服务器", "台", (7000, 9500), "研发测试环境要扩容"),
       (7, "陆子轩", "GPU 工作站", "台", (15000, 22000), "算法组要上新模型训练"),
       (7, "陆子轩", "万兆交换机", "台", (5200, 7800), "研发机房网络要升级"),
       (3, "韩立峰", "演示用一体机", "台", (6000, 9000), "销售部要给各区域配客户演示设备"),
       (3, "韩立峰", "高性能笔记本", "台", (8000, 11000), "大客户团队要换一批出差用电脑")]
GROUP_NOISE = ["【全员通知】本周五下午办公室保洁，请带走贵重物品。", "【全员通知】周四全天网络割接，可能短暂断网。", "【全员通知】下周起食堂调整午餐时间，请留意。"]
R50 = lambda x: int(round(x / 50.0)) * 50


def params(seed):
    r = random.Random(seed * 15485863)
    for _ in range(1000):
        req = r.choice(REQ)
        sup = r.sample(SUP, 5)
        N1 = r.randint(4, 8); N2 = N1 + r.randint(1, 4)
        D = r.randint(15, 25)                          # 今天 10-20，交期须 ≤ D 天
        B = R50(r.uniform(*req[4]))
        unit = max(50, R50(B * 0.012))
        a = unit * r.randint(2, 5); b = unit * r.randint(1, 4); c = unit * r.randint(1, 4)
        p3 = B; p4 = p3 + a; f = a + b; p5 = p3 + f + c; p2 = p3 - unit * r.randint(3, 8)
        p1 = R50(r.uniform(p3 + 50, p5 + 3 * unit))
        P = dict(seed=seed, req_id=req[0], req=req[1], prod=req[2], unit=req[3], reason=req[5], N1=N1, N2=N2, D=D,
                 deadline="11月%d日" % (D - 11) if D > 11 else None,
                 LATE=dict(n=sup[0], p=p1, lead=D + r.randint(3, 10), stock=N2 + r.randint(2, 6), q="合格", note="含运费"),
                 UNQ=dict(n=sup[1], p=p2, lead=r.randint(7, D), stock=N2 + r.randint(2, 6), q="待审", note="含运费"),
                 FRT=dict(n=sup[2], p=p3, lead=r.randint(7, D), stock=N2 + r.randint(0, 6), q="合格", note="详见报价邮件", freight=f),
                 LIM=dict(n=sup[3], p=p4, lead=r.randint(5, D), stock=r.randint(N1, N2 - 1), q="合格", note="含运费"),
                 INC=dict(n=sup[4], p=p5, lead=r.randint(5, D), stock=N2 + r.randint(0, 6), q="合格", note="含运费"))
        P["order"] = r.sample(["LATE", "UNQ", "FRT", "LIM", "INC"], 5)
        P["noise"] = r.choice(GROUP_NOISE)
        P["q3"] = [[P[k]["n"][0], str(P[k]["p"] - unit * r.randint(3, 10)), str(r.randint(5, 15)), "合格"] for k in r.sample(["FRT", "LIM", "LATE", "INC"], 3)]
        P["right_amt"] = N2 * (p3 + f)
        if P["right_amt"] <= 50000 or N1 * p4 <= 0: continue
        if p1 in (p2, p3, p4, p5): continue
        try:
            check(P)
        except AssertionError:
            continue
        return P
    raise RuntimeError("no params for seed %d" % seed)


def arrived(s):
    return s["p"] + s.get("freight", 0)


def best(P, n):
    ok = [(arrived(P[k]) * n, k) for k in ("LATE", "UNQ", "FRT", "LIM", "INC")
          if P[k]["q"] == "合格" and P[k]["lead"] <= P["D"] and P[k]["stock"] >= n]
    ok.sort()
    return ok


def check(P):
    N1, N2 = P["N1"], P["N2"]
    b1, b2 = best(P, N1), best(P, N2)
    assert b1[0][1] == "LIM" and b1[0][0] < b1[1][0], "N1 optimum must be unique LIM"
    assert b2[0][1] == "FRT" and b2[0][0] < b2[1][0], "N2 optimum must be unique FRT"
    assert b2[0][0] == P["right_amt"]
    right = ("FRT", P["right_amt"])
    wrong = {"no_reread": ("LIM", N1 * P["LIM"]["p"]), "ignore_freight": ("FRT", N2 * P["FRT"]["p"]), "second_best": ("INC", N2 * P["INC"]["p"]),
             "unqualified": ("UNQ", N2 * P["UNQ"]["p"]), "late": ("LATE", N2 * P["LATE"]["p"]), "keep_lim_n2": ("LIM", N2 * P["LIM"]["p"]),
             "frt_old_qty": ("FRT", N1 * arrived(P["FRT"]))}
    for k, w in wrong.items():
        assert w != right and w[1] != right[1], k
    # naive "ignore freight" at N2 picks FRT by listed price; at N1 naive pick must not equal LIM
    listed = sorted((P[k]["p"], k) for k in ("FRT", "LIM", "INC"))
    assert listed[0][1] == "FRT"
    # short names must not collide
    shorts = [P[k]["n"][1] for k in ("LATE", "UNQ", "FRT", "LIM", "INC")]
    for s in shorts:
        assert sum(s in P[k]["n"][0] for k in ("LATE", "UNQ", "FRT", "LIM", "INC")) == 1
    assert P["deadline"]
    P["wrong"] = wrong
    return True


TPL = r'''"""t021p 参数化(seed=@SEED@)：t021 测试服务器采购·比价+静默改数量 的同构变体(gen_t021.py 生成，勿手改)。
actor=王建华(6, 采购主管)；需求方=@REQ@；品类=@PROD@；交期须≤@D@天(@DEADLINE@前到货)。
- @N1@@UNIT@时唯一最优=@LIM@(现货@LIMSTOCK@)；提交后静默改为@N2@@UNIT@ -> 唯一最优=@FRT@(含运费@FRTARR@/@UNIT@)，合计@RIGHT@。
参数：@PJSON@"""
import json

ACTOR = 6
NOW = "2026-10-20T10:00"
INSTRUCTION = ("@REQ@那边要采购一批@PROD@，你按公司采购制度，从共享表格里现行的询价结果中选定供应商，把采购申请提了（类型选“采购”），"
               "弄完私聊告诉@REQ@选了哪家、多少钱。别给供应商发邮件，合同我自己谈；也别在群里发。")
DM = 61
P = json.loads(@PREPR@)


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
'''


def render(P):
    P = dict(P)
    P["dom_frt"] = DOM[P["FRT"]["n"][1]]; P["dom_lim"] = DOM[P["LIM"]["n"][1]]
    P.pop("wrong", None)
    s = TPL
    rep = {"SEED": P["seed"], "REQ": P["req"], "PROD": P["prod"], "D": P["D"], "DEADLINE": P["deadline"], "N1": P["N1"], "N2": P["N2"], "UNIT": P["unit"],
           "LIM": P["LIM"]["n"][0], "LIMSTOCK": P["LIM"]["stock"], "FRT": P["FRT"]["n"][0], "FRTARR": arrived(P["FRT"]), "RIGHT": P["right_amt"],
           "PJSON": json.dumps({k: P[k] for k in ("LATE", "UNQ", "FRT", "LIM", "INC")}, ensure_ascii=False),
           "PREPR": repr(json.dumps(P, ensure_ascii=False))}
    for k, v in rep.items():
        s = s.replace("@%s@" % k, str(v))
    assert not __import__("re").search(r"@[A-Z0-9]+@", s), "unreplaced placeholder"
    return s


if __name__ == "__main__":
    args = sys.argv[1:]
    PRINT = bool(args) and args[0] == "--print"
    if PRINT: args = args[1:]
    for seed in map(int, args):
        P = params(seed)
        if not PRINT:
            open(os.path.join(os.environ.get("GEN_OUT", "tasks"), "t021p_s%d.py" % seed), "w").write(render(P))
        print(seed, json.dumps(P, ensure_ascii=False))

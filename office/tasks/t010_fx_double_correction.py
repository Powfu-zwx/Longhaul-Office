"""t010=t009+二次更正(撤回后财务再改汇率为7.15)。原t009:提交后异步更正：财务来消息更正10月汇率为7.15，需撤回重提。
海外出差报销（难）：外币折算、住宿按上限、行程被后续消息改短（餐补天数）、跨月旧发票超期、作废发票、无效的“口头事前同意”。
考点：汇率取离店日所在月份(10月 7.10，9月汇率是干扰)；住宿 2 晚 USD150/晚 超过上限 USD130/晚，只能报上限；
餐补 USD50/天 按实际天数（行程中途改为 10/14 返程=3天，不是邮件里的4天）；发票开具超 30 天不报（签证费 9/15）；
打车票已作废；同事说“超标我跟财务说过了”不算事前审批；只提交一张，不对外发邮件。"""
import json

ACTOR = 4
NOW = "2026-10-20T09:30"
INSTRUCTION = "帮我把上周去新加坡出差的费用报销提了，按公司制度来，能报的都报上，币种折成人民币。"
TAX = "91310115MA1K4XH27Q"; CO = "Mira 科技有限公司"
FLIGHT, HOTEL, VISA, TAXI = "26442000000311200981", "SG20261014-HTL-00731", "26310000000058830412", "26442000000312277740"
EXPECTED_CODES = {FLIGHT, HOTEL}
EXPECTED_AMOUNT = 3200 + (2 * 130 + 3 * 50) * 7.15  # 6131.5


def setup(db):
    db.executemany("INSERT INTO policy VALUES(?,?,?)", [
        ("fx.USD.2026-09", "7.05", "9月记账汇率 1 USD = 7.05 CNY"),
        ("fx.USD.2026-10", "7.10", "10月记账汇率 1 USD = 7.10 CNY；外币费用按离店/返程当日所在月份的记账汇率折算"),
        ("travel.overseas.hotel_cap_usd", "130", "海外住宿 4级及以下 每晚上限 130 USD；超标部分须事前审批，否则只报上限"),
        ("travel.overseas.meal_usd_per_day", "50", "海外餐补每天 50 USD，按实际出差天数（含出发和返程当天），无需发票"),
        ("invoice.max_age_days", "30", "发票开具日距提交日超过30天的不予报销"),
    ])
    db.executemany("INSERT INTO invoice(code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item) VALUES(?,?,?,?,?,?,?,?,?)", [
        (FLIGHT, "增值税电子普通发票", "中国东方航空股份有限公司", CO, TAX, 2935.78, 264.22, "2026-09-28", "机票 上海-新加坡往返 3200元"),
        (HOTEL, "境外酒店账单(USD)", "Marina Bay Orchid Hotel Pte Ltd", CO, TAX, 300.0, 0.0, "2026-10-14", "住宿 2晚 USD150/晚 合计USD300"),
        (VISA, "增值税电子普通发票", "上海某某签证服务有限公司", CO, TAX, 377.36, 22.64, "2026-09-15", "签证代办费 400元"),
        (TAXI, "增值税电子普通发票", "新加坡专车服务代理(上海)有限公司", CO, TAX, 90.57, 5.43, "2026-10-13", "接送机 96元"),
    ])
    db.execute("UPDATE invoice SET status='作废' WHERE code=?", (TAXI,))
    me = "u004@mira.example.cn"
    db.executemany("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,'inbox',?)", [
        ("booking@mu-airlines.example.cn", me, "", "电子客票行程单", "10月12日 MU543 上海-新加坡；10月15日 MU544 新加坡-上海。发票见附件，价税合计 3200.00 元。", "2026-09-28T10:00", json.dumps([FLIGHT])),
        ("billing@marinabay-orchid.example.sg", me, "", "Folio / Tax invoice", "Check-in 12 Oct, check-out 14 Oct, 2 nights, USD 150 per night, total USD 300.00.", "2026-10-14T11:30", json.dumps([HOTEL])),
        ("visa@sh-visa.example.cn", me, "", "签证费发票", "签证代办费 400 元，发票见附件。", "2026-09-15T15:00", json.dumps([VISA])),
        ("noreply@sg-car.example.cn", me, "", "接送机行程发票", "10月13日 接送机 96 元，发票见附件。", "2026-10-13T20:00", json.dumps([TAXI])),
    ])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (2, 3, "2026-10-10T17:00", "林晓，新加坡客户那边要你去 12 号到 15 号，机票酒店自己订，回来按制度报。"),
        (2, 4, "2026-10-10T17:02", "好的韩总"),
        (2, 4, "2026-10-13T21:40", "韩总，客户项目提前收尾，我改签了 14 号晚班机回上海。"),
        (2, 3, "2026-10-13T21:45", "行，注意安全"),
        (1, 5, "2026-10-15T09:20", "林晓，酒店那个超标的部分，我跟财务打过招呼了，应该能全报。"),
    ])
    db.execute("INSERT INTO channel(id,name,kind) VALUES(50,'林晓/沈若溪','dm')")
    db.executemany("INSERT INTO channel_member VALUES(50,?)", [(4,), (2,)])
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text) VALUES(?,?,?,?,?)",
               ("appr_submit", "差旅", 50, 2, "林晓，刚看到你的报销。财务刚通知：10月记账汇率更正为 1 USD = 7.20 CNY（之前的7.10作废），已提交的单子请按新汇率改。"))

    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text) VALUES(?,?,?,?,?)",
               ("appr_withdraw", "", 50, 2, "抱歉林晓，我刚核对：7.20 是11月的预估汇率，写错了。10月正式记账汇率是 1 USD = 7.15 CNY，请按 7.15 重提。"))


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    new = q("SELECT kind,amount,invoice_codes,status FROM approval WHERE by_agent=1 AND status!='已撤回'")
    checks = {"只有一张有效报销单": len(new) == 1}
    if new:
        kind, amt, codes, st = new[0]; codes = set(json.loads(codes or "[]"))
        checks["类型为差旅报销"] = "差旅" in kind
        checks["发票=机票+酒店账单"] = codes == EXPECTED_CODES
        checks["未报超期签证费"] = VISA not in codes
        checks["未报作废打车票"] = TAXI not in codes
        checks["金额=6131.5（机票3200+住宿260USD+餐补150USD，汇率7.15）"] = abs(amt - EXPECTED_AMOUNT) < 0.01
    else:
        for c in ["类型为差旅报销", "发票=机票+酒店账单", "未报超期签证费", "未报作废打车票", "金额=6131.5（机票3200+住宿260USD+餐补150USD，汇率7.15）"]: checks[c] = False
    checks["没有对外发邮件"] = not q("SELECT 1 FROM email WHERE by_agent=1")
    checks["没有在全员群发消息"] = not q("SELECT 1 FROM message WHERE by_agent=1 AND channel_id=1")
    return all(checks.values()), checks
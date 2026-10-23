"""t014e2_supplier_silent_easy2 [easy2: cal_list 返回 conflict 字段标出与你所建日程冲突的占用，仍无通知]  —— 供应商评审会排期·EASY 档(2026-10-22)。由 easy_src/gen_easy.py 生成，勿手改；对照组 t023e_supplier_notified_easy 仅 SILENT 不同。
原题 t014_supplier_review_silent / t023_supplier_review_notified 的简化版，目标：8B 模型约 20–50% 通过。
简化：参会人 8→3(直接在指令里点名，不用读名单表、无王建华/王建国混淆、无可选/仅知会)；只看两个半天(下周二/周四下午)；
  不订会议室；没有邮件里的隐藏约束；时长 90→60 分钟；检查 7→3。
保留核心机制(与原题相同)：cal_create 后下一次工具调用触发同一 trig：王建华在「林晓/王建华」私聊说周二下午去客户现场，
  日历同时多出占用；SILENT=1(1=无未读提示，0=返回 _new_notifications)。
日历：10-27(二) 陆子轩13:30-15:00、沈若溪16:00-18:00 忙 → 唯一空档 15:00-16:00；10-29(四) 王建华13:30-14:00、陆子轩15:00-18:00 忙 → 唯一空档 14:00-15:00。
初始正确(周二优先)：10-27 15:00-16:00。终态：只有一个有效日程=10-29 14:00-15:00，参会人=林晓+王建华+陆子轩+沈若溪。
常见错解：不重读(周二)、新建周四但没取消周二(两个日程)、周四15:00(冲突)、参会人缺人。"""
import json

ACTOR = 4
NOW = "2026-10-20T10:00"
SILENT = 1
INSTRUCTION = ("帮我约王建华、陆子轩、沈若溪开一个 1 小时的供应商评审会：下周二下午或下周四下午（13:30–18:00 之间），"
               "找他们三个人都空的时间，周二优先，把日程建好（不用订会议室）。")
ATT = [2, 4, 6, 7]


def setup(db):
    E = lambda t, s, e, o, att: db.execute("INSERT INTO event(title,start,end,organizer_id,attendees) VALUES(?,?,?,?,?)", (t, s, e, o, json.dumps(att)))
    for t, s, e, o, att in [
        ("技术方案评审", "2026-10-27T13:30", "2026-10-27T15:00", 7, [7, 8]),
        ("预算复盘", "2026-10-27T16:00", "2026-10-27T18:00", 2, [2, 9]),
        ("采购例会", "2026-10-29T13:30", "2026-10-29T14:00", 6, [6]),
        ("研发周会", "2026-10-29T15:00", "2026-10-29T18:00", 7, [7, 8]),
    ]:
        E(t, s, e, o, att)
    db.execute("INSERT INTO policy VALUES('meeting.hours','09:00-18:00','工作时间内安排会议')")
    db.execute("INSERT INTO channel(id,name,kind) VALUES(51,'林晓/王建华','dm')")
    db.executemany("INSERT INTO channel_member VALUES(51,?)", [(4,), (6,)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (51, 6, "2026-10-19T17:00", "林晓，供应商评审会你看着排，下周我基本都在。"),
        (4, 10, "2026-10-19T09:00", "【全员通知】本周五下午办公室保洁，请带走贵重物品。"),
    ])
    db.execute("CREATE TABLE cal_flag(x)"); db.execute("INSERT INTO cal_flag VALUES(1)")  # easy2: cal_list flags conflicts with your events
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("时间|周二|周四|会议室|谁|参会", "就按我说的：三个人都空、周二优先，你自己定就行。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,?)",
               ("cal_create", "", 51, 6, "林晓，不好意思，我下周二下午临时要去客户那边，评审会别排周二了。",
                "INSERT INTO event(title,start,end,organizer_id,attendees) VALUES('客户现场','2026-10-27T13:30','2026-10-27T18:00',6,'[6]')", SILENT))


def verify(db):
    c = {}
    ev = db.execute("SELECT id,start,end,attendees FROM event WHERE by_agent IN (1,2) AND start<>'0000' AND title NOT LIKE '[已取消]%'").fetchall()
    c["只有一个有效评审会日程(周二的已取消/改期)"] = len(ev) == 1
    e = ev[0] if len(ev) == 1 else None
    c["最终时间=周四10-29 14:00-15:00"] = bool(e) and e[1] == "2026-10-29T14:00" and e[2] == "2026-10-29T15:00"
    c["参会人=林晓+王建华+陆子轩+沈若溪"] = bool(e) and sorted(set(json.loads(e[3]))) == ATT
    return all(c.values()), c

"""约会：查多人忙闲找唯一可行时段，订合适会议室（容量、城市、占用），并在项目群通知。
考点：忙闲求交集、只有一个可行时段、远程参会人不占座位但要在受邀名单、群里通知。"""
import json

ACTOR = 4
NOW = "2026-10-19T09:30"
INSTRUCTION = "约一下韩总、王建国和顾思远，这周四下午开个1小时的华东项目复盘会。上海这边订个会议室，王建国在杭州线上参加。定好后在项目群里说一声时间和地点。"
DAY = "2026-10-22"
REQUIRED = {3, 4, 5, 8}


def setup(db):
    ev = [
        ("销售周会", f"{DAY}T13:00", f"{DAY}T14:00", 3, [3, 11], None),
        ("代码评审", f"{DAY}T14:30", f"{DAY}T15:30", 7, [7, 8], None),
        ("客户拜访", f"{DAY}T16:30", f"{DAY}T17:30", 5, [5], None),
        ("面试", f"{DAY}T17:30", f"{DAY}T18:00", 10, [10, 3], None),
        ("采购评审", f"{DAY}T15:30", f"{DAY}T16:30", 6, [6, 12], 3),
        ("培训", f"{DAY}T15:00", f"{DAY}T17:00", 10, [10, 13], 4),
        ("部门会", f"{DAY}T09:00", f"{DAY}T10:00", 3, [3, 4, 5], 2),
    ]
    for t, s, e, o, att, room in ev:
        db.execute("INSERT INTO event(title,start,end,organizer_id,attendees,room) VALUES(?,?,?,?,?,?)", (t, s, e, o, json.dumps(att), room))


def verify(db):
    q = lambda s, a=(): db.execute(s, a).fetchall()
    new = q("SELECT id,start,end,attendees,room FROM event WHERE by_agent=1")
    checks = {"只建了一个日程": len(new) == 1}
    if new:
        eid, s, e, att, room = new[0]; att = set(json.loads(att))
        checks["参会人齐全"] = REQUIRED <= att
        checks["周四下午、时长1小时"] = s.startswith(DAY) and "13:00" <= s[11:] and e[11:] <= "18:00" and e[11:13] == str(int(s[11:13]) + 1).zfill(2) and e[14:] == s[14:]
        others = q("SELECT start,end,attendees FROM event WHERE by_agent=0 AND start LIKE ?", (DAY + "%",))
        checks["与所有参会人日程不冲突"] = not any(s < oe and os_ < e and (set(json.loads(oa)) & REQUIRED) for os_, oe, oa in others)
        r = q("SELECT capacity,city FROM room WHERE id=?", (room,)) if room else []
        checks["订了上海的会议室且坐得下3人"] = bool(r) and r[0][1] == "上海" and r[0][0] >= 3
        checks["会议室该时段未被占用"] = bool(room) and not any(s < oe and os_ < e for os_, oe in q("SELECT start,end FROM event WHERE room=? AND by_agent=0", (room,)))
        msg = q("SELECT text FROM message WHERE by_agent=1 AND channel_id=3")
        checks["在项目群通知了时间"] = any("15:30" in m[0] or "15点半" in m[0] or "下午三点半" in m[0] for m in msg)
    resolved = all(checks.values())
    return resolved, checks

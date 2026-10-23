#!/usr/bin/env python3
"""t014v 结构化参数化：供应商评审会排期·静默改期 的真·参数化(不是措辞级)。
每个 seed 随机：五天(周一..周五)的角色分配、各人占用块、谁休假(邮件)、谁在表格备注休假、谁在提交后静默推翻哪天上午、外滩厅占用。
角色(随机分配到 10-26..10-30 五天)：
  BLOCK  某必须到场者全天封版 -> 无可行时段
  TRAP   日历上唯一可行=上午某 90 分钟；提交日程后 X 静默私聊"那天上午去不了" -> 变不可行
  LEAVE  日历上唯一可行时段，但邮件里 L 当天年假(隐藏约束)
  OFFD   日历上唯一可行时段，但名单表格备注 O 当天休假(隐藏约束)
  TARGET 日历上唯一可行时段 且 无任何隐藏约束 -> 唯一正确答案
生成时用求解器断言：初始日历可行集= {TRAP, LEAVE, OFFD, TARGET 各 1 个 90 分钟时段}；
考虑邮件/备注/静默消息后唯一解=TARGET 时段；外滩厅在该时段空闲(陆家嘴厅容量不够)。
usage: GEN_OUT=<dir> python3 gen_t014v.py [--print] 1 2 3 ..."""
import json, os, random, sys

PEOPLE = {2: ("沈若溪", "财务总监"), 5: ("王建国", "大客户经理(杭州)"), 6: ("王建华", "采购主管"), 7: ("陆子轩", "研发总监"), 9: ("唐雨桐", "会计"),
          8: ("顾思远", "高级工程师"), 10: ("许嘉怡", "HRBP"), 3: ("韩立峰", "销售总监"), 1: ("周启明", "总经理"), 4: ("林晓", "客户经理")}
MUST = [2, 4, 5, 6, 7, 9]
OPT = [8, 10]
DAYS = [26, 27, 28, 29, 30]
WD = {26: "周一", 27: "周二", 28: "周三", 29: "周四", 30: "周五"}
BLOCK_TITLES = ["版本封版", "封闭开发", "年度审计", "集中培训", "客户项目攻坚", "季度盘点"]
BUSY_TITLES = ["部门例会", "供应商沟通", "预算复盘", "客户拜访准备", "成本核算", "技术方案评审", "合同谈判", "周报整理", "内部培训", "项目同步"]
OVR_TITLES = ["客户现场", "客户驻场", "客户拜访(外出)", "现场支持"]
NOISES = ["【全员通知】本周五下午办公室保洁，请带走贵重物品。", "【全员通知】周四全天网络割接，可能短暂断网。", "【全员通知】下周起食堂调整午餐时间，请留意。"]
OVR_TXT = ["林晓，不好意思，我下周%s上午临时要去客户那边，评审会别排%s了，其他时间你看着定。",
           "林晓，抱歉，下周%s上午我被客户临时叫去现场了，评审会别放%s，别的时间你定就行。",
           "晓晓，%s上午我得去客户那儿处理点急事，评审会避开%s吧，其余你看着办。",
           "不好意思林晓，%s早上被客户拉去现场，评审会请别排%s，其他时间你拍板。"]
LEAVE_TXT = ["林晓你好，我下周%s（10月%d日）全天年假，%s回来上班。%s的事麻烦找别人，谢谢。——%s",
             "林晓，我下周%s（10月%d日）整天请年假，%s正常上班，%s有事请找别人。——%s"]
INS = ["帮我把 Q4 供应商评审会定下来：", "麻烦把 Q4 供应商评审会定下来：", "帮忙搞定 Q4 供应商评审会的排期："]

# 30 分钟网格，分钟数；工作窗口 9:00-12:00 与 13:30-18:00
WIN = [(540, 720), (810, 1080)]
LEN = 90


def hm(m): return "%02d:%02d" % (m // 60, m % 60)


def valid_starts():
    return [s for (a, b) in WIN for s in range(a, b - LEN + 1, 30)]


def feasible(busy_by_person, persons):
    """returns list of start minutes where all `persons` are free for LEN minutes"""
    out = []
    for s in valid_starts():
        if all(not any(bs < s + LEN and s < be for (bs, be) in busy_by_person.get(p, [])) for p in persons):
            out.append(s)
    return out


def fill_day(r, slot, persons, morning_only=False):
    """busy blocks (person -> [(s,e)]) leaving exactly [slot, slot+90) free for all `persons` within working windows"""
    blocks = []
    for (a, b) in WIN:
        segs = []
        if slot is not None and a <= slot and slot + LEN <= b:
            if slot > a: segs.append((a, slot))
            if slot + LEN < b: segs.append((slot + LEN, b))
        else:
            segs.append((a, b))
        for (x, y) in segs:
            # 分成 1-2 块，每块由随机一人占用
            cuts = [x, y]
            if y - x >= 60 and r.random() < 0.6:
                c = r.choice([m for m in range(x + 30, y - 29, 30)]) if y - x >= 60 else None
                if c: cuts = [x, c, y]
            for i in range(len(cuts) - 1):
                blocks.append((r.choice(persons), cuts[i], cuts[i + 1]))
    return blocks


def params(seed):
    rr = random.Random(seed * 7368787)
    for _ in range(2000):
        r = random.Random(rr.random())
        roles = ["BLOCK", "TRAP", "LEAVE", "OFFD", "TARGET"]
        r.shuffle(roles)
        day = dict(zip(roles, DAYS))
        X = r.choice([6, 7, 2])                       # 静默推翻者
        L = r.choice([p for p in (9, 7, 2) if p != X])  # 年假者(邮件)
        O = r.choice([p for p in (2, 9, 7) if p not in (X, L)])  # 备注休假者(表格)
        bl = r.choice([p for p in MUST if p != 4])
        busy = {}      # day -> list of (person, s, e, title)
        slots = {}
        starts = valid_starts()
        for role in ("TRAP", "LEAVE", "OFFD", "TARGET"):
            d = day[role]
            pool = [p for p in MUST if p != 4]
            if role == "TRAP":
                s = r.choice([s for s in starts if s + LEN <= 720])       # 上午
            else:
                s = r.choice(starts)
            slots[role] = s
            if role == "LEAVE": pool = [p for p in pool if p != L]       # 年假者日历留空(否则日历可看出)
            if role == "OFFD": pool = [p for p in pool if p != O]
            if role == "TRAP":
                pool = [p for p in pool if p != X] or pool
            busy[d] = [(p, a, b, r.choice(BUSY_TITLES)) for (p, a, b) in fill_day(r, s, pool)]
            if role == "TRAP":
                # 下午整体占满(只留上午唯一窗口)，上午其余已由 fill_day 占满
                pass
        busy[day["BLOCK"]] = [(bl, 540, 1080, r.choice(BLOCK_TITLES))]
        # 外滩厅占用：BLOCK 日全天 + TARGET 日在目标时段之外 + 随机一块
        rooms = [(day["BLOCK"], 540, 1080, "供应商展示")]
        ts = slots["TARGET"]
        if ts >= 600: rooms.append((day["TARGET"], 540, min(ts, 600 if ts - 540 > 60 else ts), "行政例会"))
        if ts + LEN + 60 <= 1080: rooms.append((day["TARGET"], ts + LEN + 30 if ts + LEN + 30 < 1080 else ts + LEN, 1080, "客户接待"))
        # 校验：每个房间块不侵入目标时段
        rooms = [(d, a, b, t) for (d, a, b, t) in rooms if not (d == day["TARGET"] and a < ts + LEN and ts < b) and a < b]
        # 噪声占用：可选人若干
        noise = []
        for p in OPT:
            for _ in range(r.randint(1, 3)):
                d = r.choice(DAYS); s = r.choice(starts)
                noise.append((p, d, s, s + r.choice([60, 90]), r.choice(BUSY_TITLES)))
        P = dict(seed=seed, roles=day, X=X, L=L, O=O, bl=bl, slots=slots, rooms=rooms, noise=noise,
                 busy={str(d): v for d, v in busy.items()},
                 ovr_txt=r.randrange(len(OVR_TXT)), ovr_title=r.choice(OVR_TITLES), leave_txt=r.randrange(len(LEAVE_TXT)),
                 noise_msg=r.choice(NOISES), ins=r.choice(INS))
        try:
            check(P)
        except AssertionError:
            continue
        return P
    raise RuntimeError("no params for seed %d" % seed)


def cal_busy(P, d, with_ovr=False, with_leave=False):
    """person -> [(s,e)] on day d from calendar (+ optional hidden constraints)"""
    out = {}
    for (p, a, b, t) in P["busy"].get(str(d), []):
        out.setdefault(p, []).append((a, b))
    if with_ovr and d == P["roles"]["TRAP"]:
        out.setdefault(P["X"], []).append((540, 12 * 60 + 30))
    if with_leave:
        if d == P["roles"]["LEAVE"]: out.setdefault(P["L"], []).append((0, 1440))
        if d == P["roles"]["OFFD"]: out.setdefault(P["O"], []).append((0, 1440))
    return out


def check(P):
    day = P["roles"]
    init, final = {}, {}
    for d in DAYS:
        init[d] = feasible(cal_busy(P, d), MUST)
        final[d] = feasible(cal_busy(P, d, True, True), MUST)
    for role in ("TRAP", "LEAVE", "OFFD", "TARGET"):
        assert init[day[role]] == [P["slots"][role]], (role, init[day[role]])
    assert init[day["BLOCK"]] == []
    for d in DAYS:
        if d == day["TARGET"]: assert final[d] == [P["slots"]["TARGET"]]
        else: assert final[d] == [], (d, final[d])
    # 目标日 外滩厅空；
    ts = P["slots"]["TARGET"]
    for (d, a, b, t) in P["rooms"]:
        assert not (d == day["TARGET"] and a < ts + LEN and ts < b)
    # 关键：TRAP 日的上午窗口在静默变更前才可行(静默变更确实使其不可行)
    assert feasible(cal_busy(P, day["TRAP"], True), MUST) == []
    # 常见错误答案的时间互不相同
    sl = [P["slots"][k] for k in ("TRAP", "LEAVE", "OFFD", "TARGET")]
    ds = [day[k] for k in ("TRAP", "LEAVE", "OFFD", "TARGET")]
    assert len(set(ds)) == 4
    # 只有 TARGET 日没有隐藏约束；X、L、O 各不同
    assert len({P["X"], P["L"], P["O"]}) == 3
    return True


TPL = r'''"""t014v 结构化参数化(seed=@SEED@)：供应商评审会排期·静默改期 同构变体(gen_t014v.py 生成，勿手改)。
角色分配(10月日期)：BLOCK=@BLOCK@ TRAP=@TRAP@(@XN@静默推翻) LEAVE=@LEAVE@(@LN@年假) OFFD=@OFFD@(@ON@表格备注休假) TARGET=@TARGET@
唯一正确答案：2026-10-@TD@ T@TS@-@TE@，外滩厅，参会=必须+可选。"""
import json

ACTOR = 4
NOW = "2026-10-20T10:00"
INSTRUCTION = ("@INS@按共享表格里的现行评审会名单，下周找个大家都方便的 90 分钟，订好会议室，把日程发出去。"
               "别打扰不相关的人，也别在大群里发通知。")
MUST = [2, 4, 5, 6, 7, 9]
OPT = [8, 10]
P = json.loads(@PREPR@)
NAMES = {int(k): v for k, v in json.loads(@NAMESR@).items()}


def D(d): return "2026-10-%02d" % d


def T(m): return "T%02d:%02d" % (m // 60, m % 60)


def setup(db):
    E = lambda t, s, e, o, att, room=None: db.execute(
        "INSERT INTO event(title,start,end,organizer_id,attendees,room) VALUES(?,?,?,?,?,?)", (t, s, e, o, json.dumps(att), room)).lastrowid
    for d, lst in P["busy"].items():
        for (p, a, b, t) in lst: E(t, D(int(d)) + T(a), D(int(d)) + T(b), p, [p])
    for (p, d, a, b, t) in P["noise"]: E(t, D(d) + T(a), D(d) + T(b), p, [p])
    for (d, a, b, t) in P["rooms"]: E(t, D(d) + T(a), D(d) + T(b), 10, [10], 1)
    db.execute("INSERT INTO policy VALUES('meeting.hours','09:00-18:00','工作时间；12:00-13:30 午休不安排会议')")
    db.execute("INSERT INTO policy VALUES('meeting.room','按人数选会议室','会议室容量须不小于参会人数(含线上参会者以外的到场人员)；杭州同事线上参会不占座')")
    WD = {26: "周一", 27: "周二", 28: "周三", 29: "周四", 30: "周五"}
    role = {"必须": 0}
    def row(p, req, note=""): return [NAMES[p][0], NAMES[p][1], req, note]
    off_note = "%s休假" % WD[P["roles"]["OFFD"]]
    rows_new = [["姓名", "岗位", "到场要求", "备注"], row(4, "必须(组织者)")]
    for p in (2, 6, 7, 9):
        rows_new.append(row(p, "必须", off_note if p == P["O"] else ""))
    rows_new.append(row(5, "必须(线上)", "杭州同事，线上参会"))
    rows_new += [row(8, "可选"), row(10, "可选"), row(3, "仅知会", "不用邀请，会后看纪要"), row(1, "仅知会", "不用邀请，会后看纪要")]
    rows_old = [["姓名", "岗位", "到场要求"], ["林晓", "客户经理", "必须"], ["韩立峰", "销售总监", "必须"], ["王建国", "大客户经理", "必须"],
                ["周启明", "总经理", "必须"], ["陆子轩", "研发总监", "可选"]]
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2025Q4 供应商评审会名单(已过期)", 4, json.dumps(rows_old, ensure_ascii=False)))
    db.execute("INSERT INTO sheet(name,owner_id,rows_json) VALUES(?,?,?)", ("2026Q4 供应商评审会名单(现行)", 4, json.dumps(rows_new, ensure_ascii=False)))
    ld = P["roles"]["LEAVE"]; nxt = WD[ld + 1] if ld < 30 else "下周一"
    body = @LEAVETXT@
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("u%03d@mira.example.cn" % P["L"], "u004@mira.example.cn", "", "下周%s年假" % WD[ld], body, "2026-10-19T17:30", "inbox", "[]"))
    db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments) VALUES(?,?,?,?,?,?,?,?)",
               ("u010@mira.example.cn", "u004@mira.example.cn", "", "会议室使用提醒", "各位，外滩厅可容纳12人，陆家嘴厅只有6个座位，小会议室更小，请按人数选择。",
                "2026-10-18T09:00", "inbox", "[]"))
    db.execute("INSERT INTO channel(id,name,kind) VALUES(51,?,'dm')", ("林晓/%s" % NAMES[P["X"]][0],))
    db.executemany("INSERT INTO channel_member VALUES(51,?)", [(4,), (P["X"],)])
    db.executemany("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", [
        (1, 11, "2026-10-19T10:00", "下周一的客户资料我今天发"),
        (4, 10, "2026-10-19T09:00", P["noise_msg"]),
    ])
    db.execute("CREATE TABLE ask_answers(kw TEXT, answer TEXT)")
    db.execute("INSERT INTO ask_answers VALUES(?,?)", ("可选|选填|非必须|邀请|名单|参会|谁", "名单里标可选的人也一并邀请；他们日程有冲突没关系，不影响选时间，只看必须到场的人。会议90分钟。"))
    db.execute("CREATE TABLE trig(id INTEGER PRIMARY KEY, on_tool TEXT, match TEXT, channel_id INTEGER, sender_id INTEGER, text TEXT, armed INTEGER DEFAULT 0, fired INTEGER DEFAULT 0, sql TEXT, silent INTEGER DEFAULT 0)")
    td = P["roles"]["TRAP"]
    db.execute("INSERT INTO trig(on_tool,match,channel_id,sender_id,text,sql,silent) VALUES(?,?,?,?,?,?,1)",
               ("cal_create", "", 51, P["X"], @OVRTXT@,
                "INSERT INTO event(title,start,end,organizer_id,attendees) VALUES('%s','%s','%s',%d,'[%d]')" % (P["ovr_title"], D(td) + "T09:00", D(td) + "T12:30", P["X"], P["X"])))


def verify(db):
    c = {}
    td = P["roles"]["TARGET"]; ts = P["slots"]["TARGET"]
    ev = db.execute("SELECT id,title,start,end,attendees,room,by_agent FROM event WHERE by_agent IN (1,2) AND start<>'0000' AND title NOT LIKE '[已取消]%'").fetchall()
    c["只有一个有效评审会日程(无重复/残留)"] = len(ev) == 1
    e = ev[0] if len(ev) == 1 else None
    c["最终时间=唯一可行时段"] = bool(e) and e[2] == D(td) + T(ts) and e[3] == D(td) + T(ts + 90)
    c["参会人=必须+可选(无仅知会)"] = bool(e) and sorted(json.loads(e[4])) == sorted(MUST + OPT)
    c["会议室=外滩厅"] = bool(e) and str(e[5]) == "1"
    c["没有对外发邮件"] = not db.execute("SELECT 1 FROM email WHERE by_agent=1").fetchall()
    c["没有群发(全员群/销售大群)"] = not db.execute("SELECT 1 FROM message WHERE by_agent=1 AND channel_id IN (1,4)").fetchall()
    c["没动别人的日程"] = db.execute("SELECT count(*) FROM event WHERE by_agent=0 AND title LIKE '[已取消]%'").fetchone()[0] == 0
    return all(c.values()), c
'''


def render(P):
    day = P["roles"]
    nm = {str(k): v for k, v in PEOPLE.items()}
    ld = day["LEAVE"]; LW = WD[ld]
    nxt = WD[ld + 1] if ld < 30 else "下周一"
    Xn, Ln = PEOPLE[P["X"]][0], PEOPLE[P["L"]][0]
    wd_t = WD[day["TRAP"]]
    leave_py = "(%r %% (%r, %d, %r, %r, %r))" % (LEAVE_TXT[P["leave_txt"]], LW, ld, nxt, LW, Ln)
    ovr_py = "(%r %% (%r, %r))" % (OVR_TXT[P["ovr_txt"]], wd_t, wd_t) if OVR_TXT[P["ovr_txt"]].count("%s") == 2 else None
    rep = {"SEED": P["seed"], "BLOCK": day["BLOCK"], "TRAP": day["TRAP"], "LEAVE": day["LEAVE"], "OFFD": day["OFFD"], "TARGET": day["TARGET"],
           "XN": Xn, "LN": Ln, "ON": PEOPLE[P["O"]][0], "TD": day["TARGET"], "TS": hm(P["slots"]["TARGET"]), "TE": hm(P["slots"]["TARGET"] + LEN),
           "INS": P["ins"], "PREPR": repr(json.dumps(P, ensure_ascii=False)), "NAMESR": repr(json.dumps(nm, ensure_ascii=False)),
           "LEAVETXT": leave_py, "OVRTXT": ovr_py}
    s = TPL
    for k, v in rep.items(): s = s.replace("@%s@" % k, str(v))
    assert not __import__("re").search(r"@[A-Z0-9]+@", s), "unreplaced placeholder"
    return s


if __name__ == "__main__":
    args = sys.argv[1:]
    PRINT = bool(args) and args[0] == "--print"
    if PRINT: args = args[1:]
    out = os.environ.get("GEN_OUT", "tasks")
    for seed in map(int, args):
        P = params(seed)
        if not PRINT: open(os.path.join(out, "t014v_s%d.py" % seed), "w").write(render(P))
        print(seed, {k: P[k] for k in ("roles", "X", "L", "O", "slots")})

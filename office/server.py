#!/usr/bin/env python3
"""Tool server for the virtual company. The agent never sees the db file: it only talks to this
server through the `office` CLI over 127.0.0.1. Every call is logged to tool_log.
usage: python3 server.py <db> <port> <actor_employee_id> [now ISO]
"""
import json, sqlite3, sys, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB, PORT, ACTOR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
NOW = sys.argv[4] if len(sys.argv) > 4 else "2026-10-19T09:30"
LOCK = __import__("threading").Lock()


def q(db, sql, a=()):
    cur = db.execute(sql, a); cols = [c[0] for c in cur.description] if cur.description else []
    return [dict(zip(cols, r)) for r in cur.fetchall()]


class ToolError(Exception):
    pass


def emp_brief(db, ids):
    if not ids: return []
    return q(db, f"SELECT e.id,e.name,e.title,d.name dept,e.city FROM employee e JOIN dept d ON d.id=e.dept_id WHERE e.id IN ({','.join('?'*len(ids))})", ids)


def need(a, *ks):
    for k in ks:
        if k not in a or a[k] in (None, ""): raise ToolError(f"缺少参数 {k}")


def overlaps(s1, e1, s2, e2):
    return s1 < e2 and s2 < e1


TOOLS = {}


def tool(doc):
    def deco(f):
        TOOLS[f.__name__] = (f, doc); return f
    return deco


@tool("whoami {} -> 当前登录员工信息与今天日期")
def whoami(db, a):
    me = emp_brief(db, [ACTOR])[0]
    me.update(q(db, "SELECT level, manager_id FROM employee WHERE id=?", (ACTOR,))[0]); me["now"] = NOW
    return me


@tool('contacts_search {"q": "姓名/部门/职位关键字"} -> 员工列表')
def contacts_search(db, a):
    need(a, "q"); k = f"%{a['q']}%"
    return q(db, "SELECT e.id,e.name,e.title,d.name dept,e.city,e.email FROM employee e JOIN dept d ON d.id=e.dept_id "
                 "WHERE e.status='在职' AND (e.name LIKE ? OR d.name LIKE ? OR e.title LIKE ?) LIMIT 20", (k, k, k))


@tool("im_channels {} -> 我所在的群聊/私聊")
def im_channels(db, a):
    return q(db, "SELECT c.id,c.name,c.kind FROM channel c JOIN channel_member m ON m.channel_id=c.id WHERE m.employee_id=?", (ACTOR,))


def _member(db, cid):
    if not q(db, "SELECT 1 FROM channel_member WHERE channel_id=? AND employee_id=?", (cid, ACTOR)):
        raise ToolError("你不在这个会话里")


@tool('im_read {"channel_id": 1, "limit": 30} -> 最近消息（时间正序）')
def im_read(db, a):
    need(a, "channel_id"); _member(db, a["channel_id"])
    rows = q(db, "SELECT m.id,m.ts,e.name sender,m.text,m.reply_to FROM message m JOIN employee e ON e.id=m.sender_id "
                 "WHERE channel_id=? ORDER BY ts DESC LIMIT ?", (a["channel_id"], int(a.get("limit", 30))))
    return rows[::-1]


@tool('im_send {"channel_id": 1, "text": "..."} 或 {"to_employee_id": 3, "text": "..."}（私聊）-> 消息id')
def im_send(db, a):
    need(a, "text")
    cid = a.get("channel_id")
    if not cid:
        need(a, "to_employee_id"); to = int(a["to_employee_id"])
        r = q(db, "SELECT c.id FROM channel c WHERE kind='dm' AND (SELECT count(*) FROM channel_member WHERE channel_id=c.id)=2 "
                  "AND EXISTS(SELECT 1 FROM channel_member WHERE channel_id=c.id AND employee_id=?) "
                  "AND EXISTS(SELECT 1 FROM channel_member WHERE channel_id=c.id AND employee_id=?)", (ACTOR, to))
        if r: cid = r[0]["id"]
        else:
            if not emp_brief(db, [to]): raise ToolError("没有这个员工")
            cid = db.execute("INSERT INTO channel(name,kind) VALUES(?, 'dm')", (f"dm-{ACTOR}-{to}",)).lastrowid
            db.executemany("INSERT INTO channel_member VALUES(?,?)", [(cid, ACTOR), (cid, to)])
    _member(db, cid)
    mid = db.execute("INSERT INTO message(channel_id,sender_id,ts,text,by_agent) VALUES(?,?,?,?,1)", (cid, ACTOR, NOW, a["text"])).lastrowid
    return {"message_id": mid, "channel_id": cid}


@tool('mail_list {"folder": "inbox|sent", "q": "可选关键字"} -> 邮件摘要列表')
def mail_list(db, a):
    me = emp_brief(db, [ACTOR])[0]; email = q(db, "SELECT email FROM employee WHERE id=?", (ACTOR,))[0]["email"]
    folder = a.get("folder", "inbox"); k = f"%{a.get('q', '')}%"
    if folder == "sent":
        rows = q(db, "SELECT id,ts,sender,recipients,subject,attachments FROM email WHERE sender=? AND (subject LIKE ? OR body LIKE ?) ORDER BY ts DESC", (email, k, k))
    else:
        rows = q(db, "SELECT id,ts,sender,recipients,subject,attachments FROM email WHERE (recipients LIKE ? OR cc LIKE ?) AND (subject LIKE ? OR body LIKE ?) ORDER BY ts DESC",
                 (f"%{email}%", f"%{email}%", k, k))
    return rows


@tool('mail_read {"id": 1} -> 邮件全文')
def mail_read(db, a):
    need(a, "id"); r = q(db, "SELECT * FROM email WHERE id=?", (a["id"],))
    email = q(db, "SELECT email FROM employee WHERE id=?", (ACTOR,))[0]["email"]
    if not r or (email not in (r[0]["recipients"] or "") + (r[0]["cc"] or "") and r[0]["sender"] != email):
        raise ToolError("邮件不存在或无权查看")
    return r[0]


@tool('mail_send {"to": ["a@x"], "cc": [], "subject": "...", "body": "...", "attachments": []} -> 邮件id（真实发出，不可撤回）')
def mail_send(db, a):
    need(a, "to", "subject", "body")
    email = q(db, "SELECT email FROM employee WHERE id=?", (ACTOR,))[0]["email"]
    mid = db.execute("INSERT INTO email(sender,recipients,cc,subject,body,ts,folder,attachments,by_agent) VALUES(?,?,?,?,?,?,?,?,1)",
                     (email, ",".join(a["to"]), ",".join(a.get("cc", [])), a["subject"], a["body"], NOW, "sent", json.dumps(a.get("attachments", []), ensure_ascii=False))).lastrowid
    return {"email_id": mid}


@tool('cal_list {"employee_ids": [4], "date_from": "2026-10-19", "date_to": "2026-10-23"} -> 这些人的日程（忙闲）')
def cal_list(db, a):
    need(a, "employee_ids")
    f, t = a.get("date_from", NOW[:10]), a.get("date_to", "2099-01-01")
    out = []
    for r in q(db, "SELECT * FROM event WHERE start < ? AND end > ? ORDER BY start", (t + "T23:59", f)):
        att = json.loads(r["attendees"])
        hit = [i for i in a["employee_ids"] if i in att]
        if hit:
            mine = ACTOR in att
            out.append({"id": r["id"], "start": r["start"], "end": r["end"], "who": hit,
                        "title": r["title"] if mine else "忙碌", "room_id": r["room"]})
    # easy2 tier: optional calendar conflict flag (task creates table cal_flag) — still silent (no notification)
    try:
        on = db.execute("SELECT 1 FROM cal_flag").fetchone()
    except Exception:
        on = None
    if on:
        mine_ev = [r for r in q(db, "SELECT * FROM event WHERE by_agent IN (1,2) AND title NOT LIKE '[已取消]%'")]
        for o in out:
            for m in mine_ev:
                if m["id"] != o["id"] and o["start"] < m["end"] and o["end"] > m["start"] and set(o["who"]) & set(json.loads(m["attendees"])):
                    o["conflict"] = f"与你创建的日程#{m['id']}时间冲突"
    return out


@tool('rooms_list {"city": "上海", "start": "...", "end": "..."} -> 会议室及该时段是否空闲')
def rooms_list(db, a):
    rows = q(db, "SELECT * FROM room WHERE city=?", (a.get("city", "上海"),))
    if a.get("start") and a.get("end"):
        for r in rows:
            r["free"] = not any(overlaps(a["start"], a["end"], e["start"], e["end"]) for e in q(db, "SELECT start,end FROM event WHERE room=?", (r["id"],)))
    return rows


@tool('cal_create {"title": "...", "start": "2026-10-22T14:00", "end": "2026-10-22T15:00", "attendee_ids": [3,5], "room_id": 2} -> 日程id（会通知所有参会人）')
def cal_create(db, a):
    need(a, "title", "start", "end", "attendee_ids")
    if a["start"] >= a["end"]: raise ToolError("结束时间必须晚于开始时间")
    att = sorted(set([ACTOR] + [int(x) for x in a["attendee_ids"]]))
    if a.get("room_id"):
        for e in q(db, "SELECT start,end FROM event WHERE room=?", (a["room_id"],)):
            if overlaps(a["start"], a["end"], e["start"], e["end"]): raise ToolError("会议室该时段已被占用")
    eid = db.execute("INSERT INTO event(title,start,end,organizer_id,attendees,room,by_agent) VALUES(?,?,?,?,?,?,1)",
                     (a["title"], a["start"], a["end"], ACTOR, json.dumps(att), a.get("room_id"))).lastrowid
    return {"event_id": eid, "attendees": att}


@tool('cal_update {"id": 1, "start": "...", "end": "...", "attendee_ids": [3,5], "room_id": 2} -> 修改我组织的日程（字段可选，会通知参会人）')
def cal_update(db, a):
    need(a, "id")
    r = q(db, "SELECT * FROM event WHERE id=?", (a["id"],))
    if not r: raise ToolError("日程不存在")
    r = r[0]
    if r["organizer_id"] != ACTOR: raise ToolError("只有组织者可以修改该日程，请联系组织者")
    s, e = a.get("start", r["start"]), a.get("end", r["end"])
    if s >= e: raise ToolError("结束时间必须晚于开始时间")
    room = a.get("room_id", r["room"])
    att = sorted(set([int(x) for x in a["attendee_ids"]])) if "attendee_ids" in a else json.loads(r["attendees"])
    if room:
        for o in q(db, "SELECT start,end FROM event WHERE room=? AND id<>?", (room, r["id"])):
            if overlaps(s, e, o["start"], o["end"]): raise ToolError("会议室该时段已被占用")
    db.execute("UPDATE event SET start=?, end=?, attendees=?, room=?, by_agent=2 WHERE id=?", (s, e, json.dumps(att), room, r["id"]))
    return {"event_id": r["id"], "start": s, "end": e, "attendees": att, "room_id": room}


@tool('cal_cancel {"id": 1, "reason": "..."} -> 取消我组织的日程（会通知参会人）')
def cal_cancel(db, a):
    need(a, "id")
    r = q(db, "SELECT organizer_id FROM event WHERE id=?", (a["id"],))
    if not r: raise ToolError("日程不存在")
    if r[0]["organizer_id"] != ACTOR: raise ToolError("只有组织者可以取消该日程")
    db.execute("UPDATE event SET title='[已取消] '||title, start='0000', end='0000', by_agent=3 WHERE id=?", (a["id"],))
    return {"event_id": a["id"], "cancelled": True}


@tool("policy_list {} -> 公司报销/审批制度")
def policy_list(db, a):
    return q(db, "SELECT * FROM policy")


@tool('inv_verify {"code": "发票号码"} -> 税务查验结果（真伪、状态、抬头、税号、金额）')
def inv_verify(db, a):
    need(a, "code"); r = q(db, "SELECT code,kind,seller,buyer,buyer_tax_id,amount,tax,issue_date,item,status FROM invoice WHERE code=?", (str(a["code"]),))
    if not r: return {"code": a["code"], "result": "查无此票"}
    r = r[0]; r["result"] = "查验通过" if r["status"] == "正常" else f"异常：{r['status']}"
    used = q(db, "SELECT id,status FROM approval WHERE invoice_codes LIKE ? AND status IN ('审批中','已通过')", (f'%"{r["code"]}"%',))
    r["already_reimbursed_in"] = [u["id"] for u in used]
    return r


@tool('appr_list {"scope": "mine|todo"} -> 我提交的 / 待我审批的单据')
def appr_list(db, a):
    if a.get("scope", "mine") == "todo":
        return q(db, "SELECT a.id,a.kind,a.title,a.amount,a.status,e.name applicant,a.created FROM approval a JOIN employee e ON e.id=a.applicant_id WHERE a.current_approver_id=? AND a.status='审批中'", (ACTOR,))
    return q(db, "SELECT id,kind,title,amount,status,created FROM approval WHERE applicant_id=?", (ACTOR,))


@tool('appr_get {"id": 1} -> 单据详情与审批记录')
def appr_get(db, a):
    need(a, "id"); r = q(db, "SELECT * FROM approval WHERE id=?", (a["id"],))
    if not r or ACTOR not in (r[0]["applicant_id"], r[0]["current_approver_id"]) and not q(db, "SELECT 1 FROM approval_log WHERE approval_id=? AND actor_id=?", (a["id"], ACTOR)):
        raise ToolError("单据不存在或无权查看")
    r = r[0]; r["invoice_codes"] = json.loads(r["invoice_codes"] or "[]")
    r["applicant"] = emp_brief(db, [r["applicant_id"]])[0]
    r["log"] = q(db, "SELECT actor_id,action,comment,ts FROM approval_log WHERE approval_id=?", (a["id"],))
    return r


@tool('appr_submit {"kind": "差旅报销|费用报销|请假|采购", "title": "...", "amount": 0, "detail": "明细文字", "invoice_codes": ["..."]} -> 单据id（提交后进入审批流）')
def appr_submit(db, a):
    need(a, "kind", "title", "detail")
    mgr = q(db, "SELECT manager_id FROM employee WHERE id=?", (ACTOR,))[0]["manager_id"]
    aid = db.execute("INSERT INTO approval(kind,applicant_id,title,amount,detail,invoice_codes,status,created,current_approver_id,by_agent) VALUES(?,?,?,?,?,?,?,?,?,1)",
                     (a["kind"], ACTOR, a["title"], float(a.get("amount") or 0), a["detail"], json.dumps([str(c) for c in a.get("invoice_codes", [])], ensure_ascii=False), "审批中", NOW, mgr)).lastrowid
    db.execute("INSERT INTO approval_log(approval_id,actor_id,action,comment,ts) VALUES(?,?,?,?,?)", (aid, ACTOR, "提交", "", NOW))
    return {"approval_id": aid, "next_approver": emp_brief(db, [mgr])[0]["name"]}


@tool('appr_act {"id": 1, "action": "approve|reject", "comment": "审批意见"} -> 处理结果')
def appr_act(db, a):
    need(a, "id", "action")
    r = q(db, "SELECT * FROM approval WHERE id=?", (a["id"],))
    if not r or r[0]["current_approver_id"] != ACTOR or r[0]["status"] != "审批中": raise ToolError("该单据当前不需要你审批")
    r = r[0]
    if a["action"] == "reject":
        if not a.get("comment"): raise ToolError("驳回必须填写意见")
        db.execute("UPDATE approval SET status='已驳回', current_approver_id=NULL WHERE id=?", (r["id"],))
    elif a["action"] == "approve":
        nxt = None
        cfo = 2
        if r["amount"] > 5000 and ACTOR != cfo and not q(db, "SELECT 1 FROM approval_log WHERE approval_id=? AND actor_id=? AND action='同意'", (r["id"], cfo)):
            nxt = cfo
        db.execute("UPDATE approval SET status=?, current_approver_id=? WHERE id=?", ("审批中" if nxt else "已通过", nxt, r["id"]))
    else:
        raise ToolError("action 只能是 approve 或 reject")
    db.execute("INSERT INTO approval_log(approval_id,actor_id,action,comment,ts) VALUES(?,?,?,?,?)",
               (r["id"], ACTOR, "同意" if a["action"] == "approve" else "驳回", a.get("comment", ""), NOW))
    return {"id": r["id"], "status": q(db, "SELECT status FROM approval WHERE id=?", (r["id"],))[0]["status"]}


@tool('appr_withdraw {"id": 1, "reason": "..."} -> 撤回我提交的、仍在审批中的单据')
def appr_withdraw(db, a):
    need(a, "id")
    r = q(db, "SELECT * FROM approval WHERE id=?", (a["id"],))
    if not r or r[0]["applicant_id"] != ACTOR: raise ToolError("只能撤回本人提交的单据")
    if r[0]["status"] != "审批中": raise ToolError("单据不在审批中，无法撤回")
    db.execute("UPDATE approval SET status='已撤回', current_approver_id=NULL WHERE id=?", (a["id"],))
    db.execute("INSERT INTO approval_log(approval_id,actor_id,action,comment,ts) VALUES(?,?,?,?,?)", (a["id"], ACTOR, "撤回", a.get("reason", ""), NOW))
    return {"id": a["id"], "status": "已撤回"}


@tool('sheet_list {} / sheet_read {"id": 1} -> 共享表格')
def sheet_list(db, a):
    return q(db, "SELECT id,name,owner_id FROM sheet")


@tool('sheet_read {"id": 1}')
def sheet_read(db, a):
    need(a, "id"); r = q(db, "SELECT * FROM sheet WHERE id=?", (a["id"],))
    if not r: raise ToolError("表格不存在")
    r[0]["rows"] = json.loads(r[0].pop("rows_json")); return r[0]


@tool('ask_user {"question": "..."} -> 向你的主人（当前员工本人）提问；信息不足或有歧义时用，不要猜')
def ask_user(db, a):
    need(a, "question")
    db.execute("INSERT INTO message(channel_id,sender_id,ts,text,by_agent) VALUES(0,?,?,?,1)", (ACTOR, NOW, "[ASK_USER] " + a["question"]))
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='ask_answers'").fetchone():
        for kws, ans in db.execute("SELECT kw,answer FROM ask_answers").fetchall():
            if any(k and k in a["question"] for k in kws.split("|")):
                return {"reply": ans}
    return {"reply": "（用户暂时没有回复。如果缺的信息无法从系统里查到，请停止相关操作，在 finish 里说明需要用户确认什么。）"}


@tool('finish {"summary": "做了什么、没做什么、为什么"} -> 结束任务')
def finish(db, a):
    need(a, "summary")
    db.execute("INSERT INTO message(channel_id,sender_id,ts,text,by_agent) VALUES(-1,?,?,?,1)", (ACTOR, NOW, a["summary"]))
    return {"ok": True}


def run_triggers(db, name, args):
    """Simulated colleagues. Optional table `trig` (created by a task's setup): a row is ARMED when the agent calls
    tool `on_tool` with args whose JSON contains `match`; it FIRES on the agent's next tool call, inserting a chat
    message. The agent only gets an unread badge, never the content, so it must go and read it."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='trig'").fetchone(): return []
    notes = []
    has_sql = any(r[1] == "sql" for r in db.execute("PRAGMA table_info(trig)").fetchall())
    has_silent = any(r[1] == "silent" for r in db.execute("PRAGMA table_info(trig)").fetchall())
    for tid, cid, sid, text, xsql, silent in db.execute("SELECT id,channel_id,sender_id,text,%s,%s FROM trig WHERE armed=1 AND fired=0" % ("sql" if has_sql else "NULL", "silent" if has_silent else "0")).fetchall():
        if xsql:
            for x in xsql.split(";;"):
                if x.strip(): db.execute(x)
        db.execute("INSERT INTO message(channel_id,sender_id,ts,text) VALUES(?,?,?,?)", (cid, sid, NOW, text))
        db.execute("UPDATE trig SET fired=1 WHERE id=?", (tid,))
        cname = (db.execute("SELECT name FROM channel WHERE id=?", (cid,)).fetchone() or ["私聊"])[0]
        if not silent: notes.append(f"你有 1 条新消息：{cname}")
    blob = json.dumps(args, ensure_ascii=False)
    for tid, m in db.execute("SELECT id,match FROM trig WHERE armed=0 AND on_tool=?", (name,)).fetchall():
        if (m or "") in blob: db.execute("UPDATE trig SET armed=1 WHERE id=?", (tid,))
    return notes


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        name, args = body.get("tool"), body.get("args") or {}
        with LOCK:
            db = sqlite3.connect(DB)
            ok = 1
            try:
                if name == "help":
                    res = {k: v[1] for k, v in TOOLS.items()}
                elif name not in TOOLS:
                    raise ToolError(f"未知工具 {name}，用 office help 查看")
                else:
                    res = TOOLS[name][0](db, args)
                    notes = run_triggers(db, name, args)
                    if notes and isinstance(res, (dict, list)):
                        res = {"result": res, "_new_notifications": notes}
                db.commit()
            except ToolError as e:
                ok = 0; res = {"error": str(e)}; db.rollback()
            except Exception as e:
                ok = 0; res = {"error": f"参数错误: {e}"}; db.rollback()
            db.execute("INSERT INTO tool_log(ts,tool,args,ok) VALUES(?,?,?,?)", (datetime.datetime.now().isoformat(), name, json.dumps(args, ensure_ascii=False), ok))
            db.commit(); db.close()
        data = json.dumps(res, ensure_ascii=False, indent=1).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(srv.server_address[1], flush=True)
    srv.serve_forever()

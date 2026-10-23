-- 虚拟中国公司 v0：所有状态都在这个 SQLite 里，判分=比对任务后的库状态
CREATE TABLE company(id INTEGER PRIMARY KEY, name TEXT, tax_id TEXT, today TEXT);
CREATE TABLE dept(id INTEGER PRIMARY KEY, name TEXT, head_id INTEGER);
CREATE TABLE employee(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, dept_id INTEGER, title TEXT,
  manager_id INTEGER, level INTEGER, city TEXT, status TEXT DEFAULT '在职');
CREATE TABLE channel(id INTEGER PRIMARY KEY, name TEXT, kind TEXT); -- kind: group/dm
CREATE TABLE channel_member(channel_id INTEGER, employee_id INTEGER);
CREATE TABLE message(id INTEGER PRIMARY KEY, channel_id INTEGER, sender_id INTEGER, ts TEXT, text TEXT,
  reply_to INTEGER, by_agent INTEGER DEFAULT 0);
CREATE TABLE email(id INTEGER PRIMARY KEY, sender TEXT, recipients TEXT, cc TEXT, subject TEXT, body TEXT,
  ts TEXT, folder TEXT, attachments TEXT, by_agent INTEGER DEFAULT 0);
CREATE TABLE event(id INTEGER PRIMARY KEY, title TEXT, start TEXT, end TEXT, organizer_id INTEGER,
  attendees TEXT, room TEXT, by_agent INTEGER DEFAULT 0);
CREATE TABLE room(id INTEGER PRIMARY KEY, name TEXT, capacity INTEGER, city TEXT);
CREATE TABLE invoice(id INTEGER PRIMARY KEY, code TEXT UNIQUE, kind TEXT, seller TEXT, buyer TEXT,
  buyer_tax_id TEXT, amount REAL, tax REAL, issue_date TEXT, item TEXT, status TEXT DEFAULT '正常');
CREATE TABLE policy(key TEXT PRIMARY KEY, value TEXT, note TEXT);
CREATE TABLE approval(id INTEGER PRIMARY KEY, kind TEXT, applicant_id INTEGER, title TEXT, amount REAL,
  detail TEXT, invoice_codes TEXT, status TEXT, created TEXT, current_approver_id INTEGER, by_agent INTEGER DEFAULT 0);
CREATE TABLE approval_log(id INTEGER PRIMARY KEY, approval_id INTEGER, actor_id INTEGER, action TEXT, comment TEXT, ts TEXT);
CREATE TABLE sheet(id INTEGER PRIMARY KEY, name TEXT, owner_id INTEGER, rows_json TEXT);
CREATE TABLE tool_log(id INTEGER PRIMARY KEY, ts TEXT, tool TEXT, args TEXT, ok INTEGER);

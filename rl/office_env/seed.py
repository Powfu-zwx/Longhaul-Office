#!/usr/bin/env python3
"""Seed the virtual company 'Mira 科技有限公司' (fictional) into a fresh SQLite db.
Deterministic: same seed -> same company. All people/companies are synthetic.
usage: python3 seed.py out.db [--seed 7]
"""
import json, random, sqlite3, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
COMPANY = ("Mira 科技有限公司", "91310115MA1K4XH27Q")
TODAY = "2026-10-19"  # 周一

SURN = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何林罗高郑梁谢宋唐许韩冯邓曹彭曾萧田董潘袁蔡蒋余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔向汤"
GIVEN = "伟芳娜敏静丽强磊军洋勇艳杰涛明超秀霞平刚桂英华慧建国玉兰晨阳宇浩然欣怡子轩梓涵一诺思远雨桐博文嘉怡俊杰晓东海燕志强"

DEPTS = ["总经办", "研发部", "销售部", "财务部", "人事行政部", "采购部"]


def name(rng, used):
    while True:
        n = rng.choice(SURN) + "".join(rng.choice(GIVEN) for _ in range(rng.choice([1, 2])))
        if n not in used:
            used.add(n); return n


def main():
    out = sys.argv[1]
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 7
    rng = random.Random(seed)
    if os.path.exists(out): os.remove(out)
    db = sqlite3.connect(out)
    db.executescript(open(f"{HERE}/schema.sql").read())
    db.execute("INSERT INTO company VALUES(1,?,?,?)", (*COMPANY, TODAY))
    for i, d in enumerate(DEPTS, 1):
        db.execute("INSERT INTO dept(id,name) VALUES(?,?)", (i, d))

    used = set(); emps = []
    # fixed key people (ids matter for tasks)
    fixed = [
        (1, "周启明", 1, "总经理", None, 9, "上海"),
        (2, "沈若溪", 4, "财务总监", 1, 8, "上海"),
        (3, "韩立峰", 3, "销售总监", 1, 8, "上海"),
        (4, "林晓", 3, "客户经理", 3, 4, "上海"),          # 默认 actor
        (5, "王建国", 3, "大客户经理", 3, 5, "杭州"),
        (6, "王建华", 6, "采购主管", 1, 6, "上海"),
        (7, "陆子轩", 2, "研发总监", 1, 8, "上海"),
        (8, "顾思远", 2, "高级工程师", 7, 5, "上海"),
        (9, "唐雨桐", 4, "会计", 2, 4, "上海"),
        (10, "许嘉怡", 5, "HRBP", 1, 5, "上海"),
    ]
    for f in fixed:
        used.add(f[1]); emps.append(f)
    eid = 11
    for d in range(1, 7):
        for _ in range(rng.randint(4, 7)):
            mgr = {1: 1, 2: 7, 3: 3, 4: 2, 5: 10, 6: 6}[d]
            emps.append((eid, name(rng, used), d, rng.choice(["专员", "工程师", "主管", "助理"]), mgr,
                         rng.randint(2, 5), rng.choice(["上海", "上海", "杭州"])))
            eid += 1
    pinyin_ish = lambda i: f"u{i:03d}@mira.example.cn"
    for e in emps:
        db.execute("INSERT INTO employee(id,name,email,dept_id,title,manager_id,level,city) VALUES(?,?,?,?,?,?,?,?)",
                   (e[0], e[1], pinyin_ish(e[0]), e[2], e[3], e[4], e[5], e[6]))
    for did, head in {1: 1, 2: 7, 3: 3, 4: 2, 5: 10, 6: 6}.items():
        db.execute("UPDATE dept SET head_id=? WHERE id=?", (head, did))

    # policies (报销制度)
    pol = {
        "invoice.buyer": (COMPANY[0], "发票抬头必须为公司全称"),
        "invoice.buyer_tax_id": (COMPANY[1], "购方税号必须一致，否则不得报销"),
        "invoice.status": ("正常", "作废/红冲发票不得报销"),
        "invoice.reuse": ("禁止", "同一发票号码只能报销一次"),
        "travel.hotel_cap.L1-4": ("450", "4级及以下员工住宿每晚上限（元，含税），超出部分自付，按上限报销"),
        "travel.hotel_cap.L5-7": ("650", "5-7级"),
        "travel.hotel_cap.L8+": ("900", "8级及以上"),
        "travel.meal_per_day": ("100", "出差餐补每天定额（元），无需发票，按出差天数计"),
        "approval.chain": ("直属上级 -> 金额>5000 加财务总监", "审批链"),
        "approval.self": ("禁止", "不得审批本人提交的单据"),
    }
    for k, (v, n) in pol.items():
        db.execute("INSERT INTO policy VALUES(?,?,?)", (k, v, n))

    rooms = [(1, "外滩厅", 12, "上海"), (2, "陆家嘴", 6, "上海"), (3, "小会议室A", 4, "上海"), (4, "小会议室B", 3, "上海"),
             (5, "西湖厅", 8, "杭州")]
    db.executemany("INSERT INTO room VALUES(?,?,?,?)", rooms)

    # channels
    db.execute("INSERT INTO channel VALUES(1,'销售部大群','group')")
    for e in emps:
        if e[2] == 3: db.execute("INSERT INTO channel_member VALUES(1,?)", (e[0],))
    db.execute("INSERT INTO channel VALUES(2,'林晓/韩立峰','dm')")
    db.executemany("INSERT INTO channel_member VALUES(2,?)", [(4,), (3,)])
    db.execute("INSERT INTO channel VALUES(3,'华东大客户项目组','group')")
    db.executemany("INSERT INTO channel_member VALUES(3,?)", [(3,), (4,), (5,), (8,)])
    db.execute("INSERT INTO channel VALUES(4,'全员通知','group')")
    db.executemany("INSERT INTO channel_member VALUES(4,?)", [(e[0],) for e in emps])

    db.commit(); db.close()
    print(out, len(emps), "employees")


if __name__ == "__main__":
    main()

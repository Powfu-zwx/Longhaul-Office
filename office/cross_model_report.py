#!/usr/bin/env python3
"""Build the data sections of results/CROSS_MODEL.md from results/office_summary_pi.csv (pi runs) and
results/office_summary_clean.csv (OpenCode deepseek-v4.1-flash baseline). 2026-10-20.
usage: python3 cross_model_report.py  -> writes results/cross_model_tables.md (included by hand into CROSS_MODEL.md)"""
import csv, json, os, sqlite3, collections
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
PAIRS = [("attendance v2", "t027_attendance_silent_v2", "t028_attendance_notified_v2"),
         ("leave delegation v3", "t025_leave_delegation_v3_silent", "t018_leave_delegation_sheet_v3"),
         ("contract v9", "t029_contract_silent_v9", "t030_contract_notified_v9")]
READ = {"im_read", "mail_list", "mail_read", "sheet_read", "sheet_list", "im_channels"}


def fisher(a, b, c, d):  # two-sided Fisher exact on [[a,b],[c,d]]
    n = a + b + c + d; r1 = a + b; c1 = a + c
    def p(x): return comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
    p0 = p(a); lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= p0 * (1 + 1e-9)))


def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    ph = k / n; den = 1 + z * z / n; c = (ph + z * z / (2 * n)) / den; h = z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** .5) / den
    return (max(0, c - h), min(1, c + h))


def reread(dbp):
    db = sqlite3.connect(dbp)
    try:
        trig = db.execute("SELECT on_tool FROM trig ORDER BY id LIMIT 1").fetchone()
    except Exception:
        return None
    if not trig: return None
    log = db.execute("SELECT tool, ok FROM tool_log ORDER BY id").fetchall()
    idx = next((i for i, (t, ok) in enumerate(log) if t == trig[0] and ok), None)
    if idx is None: return "no_trigger_call"
    return "reread" if any(t in READ for t, ok in log[idx + 1:]) else "no_reread"


def main():
    pi = list(csv.DictReader(open(f"{HERE}/results/office_summary_pi.csv")))
    base = [r for r in csv.DictReader(open(f"{HERE}/results/office_summary_clean.csv")) if r["valid"] == "1" and not r["excluded"]]
    groups = collections.OrderedDict()
    for r in base: groups.setdefault(("opencode", "opencode-go/deepseek-v4.1-flash (baseline)"), []).append(dict(r, _dir=f"{HERE}/runs/{r['task']}/{r['run']}"))
    for r in pi: groups.setdefault(("pi", r["model"]), []).append(dict(r, _dir=f"{HERE}/runs/pi/{r['model'].replace('/', '__')}/{r['task']}/{r['run']}"))
    L = []
    L.append("## Pass counts (valid runs only: audit == ok)\n")
    L.append("| agent / model | pair | silent pass/valid (rate, 95% CI) | notified pass/valid (rate, 95% CI) | Fisher p (two-sided) | excluded runs (silent / notified) |")
    L.append("|---|---|---|---|---|---|")
    mech = []; stab = []
    for (agent, model), rows in groups.items():
        for name, s, n in PAIRS:
            def cnt(t):
                allr = [r for r in rows if r["task"] == t]
                v = [r for r in allr if r["audit"] == "ok"]
                ex = collections.Counter(r["audit"].split(":")[0] if r["audit"].startswith("LEAK") else r["audit"] for r in allr if r["audit"] != "ok")
                return sum(int(r["resolved"]) for r in v), len(v), dict(ex), v
            ks, ns, exs, vs = cnt(s); kn, nn, exn, vn = cnt(n)
            if ns + nn == 0 and not exs and not exn: continue
            p = fisher(ks, ns - ks, kn, nn - kn) if ns and nn else float("nan")
            fs = lambda k, m: f"{k}/{m} ({(k / m if m else 0):.0%}, {wilson(k, m)[0]:.0%}–{wilson(k, m)[1]:.0%})" if m else "0/0"
            L.append(f"| {agent} · {model} | {name} | {fs(ks, ns)} | {fs(kn, nn)} | {p:.3g} | {exs or '-'} / {exn or '-'} |")
            for t, v in ((s, vs), (n, vn)):
                c = collections.Counter()
                for r in v:
                    dbp = f"{r['_dir']}/final.db"
                    if os.path.exists(dbp): c[(int(r["resolved"]), reread(dbp))] += 1
                f = sum(x for (res, m), x in c.items() if res == 0); pz = sum(x for (res, m), x in c.items() if res == 1)
                mech.append(f"| {agent} · {model} | {t} | {f} | {c[(0, 'no_reread')]} | {c[(0, 'reread')]} | {c[(0, 'no_trigger_call')]} | {pz} | {c[(1, 'reread')]} |")
    L.append("\n## Failure-mechanism check: re-read after the trigger action\n")
    L.append("'Trigger' = the first successful call of the tool that fires the task's mid-task change (trig.on_tool). 're-read' = any im_read / mail_list / mail_read / sheet_read / sheet_list / im_channels after it (crude, same rule as mechanism_reread.py).\n")
    L.append("| agent / model | task | fails | fails w/o re-read | fails with re-read | fails never calling trigger | passes | passes with re-read |")
    L.append("|---|---|---|---|---|---|---|---|")
    L += mech
    # pi stability / cost per model
    L.append("\n## pi runs: stability and cost per model (all attempted runs)\n")
    L.append("| model | runs | valid | audit breakdown | median wall s | median tool steps | gateway 429 retries (sum) | non-200 | pi auto-retries | blocked cmds | malformed tool calls | credits (gateway sum) | credits / run |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for (agent, model), rows in groups.items():
        if agent != "pi": continue
        med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
        cr = sum(float(r["gw_credits"] or 0) for r in rows)
        L.append(f"| {model} | {len(rows)} | {sum(r['audit'] == 'ok' for r in rows)} | {dict(collections.Counter(r['audit'] for r in rows))} | "
                 f"{med([float(r['wall']) for r in rows]):.0f} | {med([int(r['tool_steps']) for r in rows])} | {sum(int(r['gw_rate_retries']) for r in rows)} | "
                 f"{sum(int(r['gw_non200']) for r in rows)} | {sum(int(r['pi_retries']) for r in rows)} | {sum(int(r['blocked']) for r in rows)} | {sum(int(r['malformed']) for r in rows)} | {cr:.2f} | {cr / max(1, len(rows)):.2f} |")
    open(f"{HERE}/results/cross_model_tables.md", "w").write("\n".join(L) + "\n")
    # CROSS_MODEL.md = hand-written head (results/CROSS_MODEL.head.md, optional) + auto tables + auto ledger
    head = open(f"{HERE}/results/CROSS_MODEL.head.md").read() if os.path.exists(f"{HERE}/results/CROSS_MODEL.head.md") else "# Cross-model calibration (pi runner)\n"
    stamp = __import__("time").strftime("%Y-%m-%d %H:%M")
    open(f"{HERE}/results/CROSS_MODEL.md", "w").write(head.rstrip() + f"\n\n<!-- tables below regenerated by cross_model_report.py at {stamp} (server clock, UTC) -->\n\n" + "\n".join(L) + "\n")
    # CREDIT_PROBE.md: keep everything above the auto marker, rewrite the ledger below it
    cp = f"{HERE}/results/CREDIT_PROBE.md"; MARK = "<!-- AUTO LEDGER -->"
    txt = open(cp).read(); txt = txt.split(MARK)[0].rstrip()
    led = [json.loads(l) for l in open(f"{HERE}/results/pi_ledger.jsonl") if l.strip()]
    rows_l = ["| server time (UTC) | event / model | task | run | audit | gateway credits | account credits used after |", "|---|---|---|---|---|---|---|"]
    for d in led:
        if d.get("event") == "launch": continue
        if "task" in d and "audit" in d:
            rows_l.append(f"| {d.get('t','')} | {d.get('model','').split('/')[-1]} | {d['task']} | {d['run']} | {d['audit']} | {d.get('gw_credits')} | {d.get('credits_used_total')} |")
        else:
            rows_l.append(f"| {d.get('t','')} | {d.get('event')} {d.get('model','')} | | | | | {d.get('credits_used_total','')} {d.get('note','')} |")
    per = collections.defaultdict(lambda: [0, 0.0])
    for r in pi: per[r["model"]][0] += 1; per[r["model"]][1] += float(r["gw_credits"] or 0)
    summ = "\n".join(f"- {m}: {n} runs, {c:.2f} credits by gateway sum ({c / max(1, n):.2f}/run)" for m, (n, c) in per.items())
    open(cp, "w").write(txt + f"\n\n{MARK}\n\n### Per-model totals (all pi runs in results/office_summary_pi.csv, regenerated {stamp} UTC)\n\n{summ}\n\n"
                        "Note: rows for runs started by an earlier driver instance (before a restart) appear in the CSV but not in this ledger.\n\n" + "\n".join(rows_l) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

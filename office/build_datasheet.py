#!/usr/bin/env python3
"""Generate results/DATASHEET.md from export/trajectories.jsonl + export/task_stats.json (run export_traj.py first)."""
import json, os, re, collections, time, statistics
os.chdir(os.path.dirname(os.path.abspath(__file__)))
fam = lambda t: re.sub(r'(t0\d\dp)_s\d+$', r'\1', t)
n = 0; by = collections.defaultdict(lambda: [0, 0]); steps = []; toks = []; cost = 0.0; sizes = []
for l in open("export/trajectories.jsonl"):
    r = json.loads(l); n += 1
    f = by[fam(r["task_id"])]; f[0] += 1; f[1] += r["resolved"]
    m = r["metrics"]; steps.append(m.get("steps") or 0); toks.append(m.get("tokens") or 0); cost += m.get("cost") or 0
    sizes.append(len(r["trajectory"]))
tot_pass = sum(v[1] for v in by.values())
band = collections.Counter()
for t, (k, p) in by.items():
    if k < 8: band["n<8 (uncalibrated)"] += 1; continue
    r = p / k
    band["zero-pass (0%)" if p == 0 else "qualified (3%–70%)" if 0.03 <= r <= 0.70 else "too-easy (>70%)" if r > 0.70 else "very-hard (<3%, >0)"] += 1
o = [f"# Longhaul Mira 办公 RL 环境 — Datasheet", "",
     f"生成于 {time.strftime('%Y-%m-%d %H:%M')} CST。全部数据为合成（虚拟公司『Mira 科技有限公司』），无真实个人/公司信息。", "",
     "## 内容", f"- 轨迹数（audit=ok，已排除 INFRA_ERROR）：{n}；任务/参数化家族数：{len(by)}；通过 {tot_pass}（{tot_pass/n:.0%}）",
     f"- 模型：opencode-go/deepseek-v4.1-flash（variant max），单一模型，联网已禁用",
     f"- 每条轨迹中位步数 {statistics.median(steps):.0f}，中位 token {statistics.median(toks):.0f}，累计 API 成本 ${cost:.2f}（该导出内）",
     f"- 难度分布（家族数）：" + "；".join(f"{k} {v}" for k, v in band.most_common()), "",
     "## 记录格式（export/trajectories.jsonl，每行一条）",
     "`task_id, run, model, instruction, scenario, resolved, reward(0/1), checks{校验项:bool}, metrics{tool_calls,tool_errors,steps,tokens,cost,wall}, trajectory[{type: tool|assistant_text|error, command/output/status|text|error}]`", "",
     "## 环境与判分",
     "- agent 只能通过 `office` CLI 调用邮件/日历/IM/审批/报销/表格/资产等工具，后端为 SQLite；判分=比对任务结束后的数据库状态（目标状态 + 副作用：错发邮件、群发、动别人日程、危险操作）。",
     "- 每个任务入库前：参考解 + ≥2 个错误解 + 空操作 通过 selftest；信息均可由工具发现。",
     "- 失败轨迹逐条给出 `checks`（多项校验的布尔结果），可直接作为过程/结果奖励的细粒度信号。",
     "- INFRA_ERROR（本地 DB 争用等基础设施错误）已从数据集剔除并单独计数。", "",
     "## 已知局限",
     "- 单模型采样；通过率为该模型的校准值，其他模型需重新校准。",
     "- 部分家族 n 仍小（见 CALIBRATION.md 的 CI）；简单题(>70%)只保留≤16–20 条。",
     "- 静默变更类任务（提交后需重读才能发现变更）是难度来源，已用 通知版/静默版/harness 版对照（见 CONTROL_EXPERIMENTS.md），失败模式分解见 FAILURE_MODES.md。", "",
     "## 各家族轨迹数与通过率", "", "| 家族 | n | 通过 | 通过率 |", "|---|---|---|---|"]
for t, (k, p) in sorted(by.items()): o.append(f"| {t} | {k} | {p} | {p/k:.0%} |")
open("results/DATASHEET.md", "w").write("\n".join(o) + "\n"); print(n, len(by))

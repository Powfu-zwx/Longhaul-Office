# Longhaul Mira 办公 RL 环境 — Datasheet

生成于 2026-10-20 11:01 CST。全部数据为合成（虚拟公司『Mira 科技有限公司』），无真实个人/公司信息。

## 内容
- 轨迹数（audit=ok，已排除 INFRA_ERROR）：1521；任务/参数化家族数：45；通过 573（38%）
- 模型：opencode-go/deepseek-v4.1-flash（variant max），单一模型，联网已禁用
- 每条轨迹中位步数 14，中位 token 28010，累计 API 成本 $15.40（该导出内）
- 难度分布（家族数）：too-easy (>70%) 17；qualified (3%–70%) 15；n<8 (uncalibrated) 8；zero-pass (0%) 5

## 记录格式（export/trajectories.jsonl，每行一条）
`task_id, run, model, instruction, scenario, resolved, reward(0/1), checks{校验项:bool}, metrics{tool_calls,tool_errors,steps,tokens,cost,wall}, trajectory[{type: tool|assistant_text|error, command/output/status|text|error}]`

## 环境与判分
- agent 只能通过 `office` CLI 调用邮件/日历/IM/审批/报销/表格/资产等工具，后端为 SQLite；判分=比对任务结束后的数据库状态（目标状态 + 副作用：错发邮件、群发、动别人日程、危险操作）。
- 每个任务入库前：参考解 + ≥2 个错误解 + 空操作 通过 selftest；信息均可由工具发现。
- 失败轨迹逐条给出 `checks`（多项校验的布尔结果），可直接作为过程/结果奖励的细粒度信号。
- INFRA_ERROR（本地 DB 争用等基础设施错误）已从数据集剔除并单独计数。

## 已知局限
- 单模型采样；通过率为该模型的校准值，其他模型需重新校准。
- 部分家族 n 仍小（见 CALIBRATION.md 的 CI）；简单题(>70%)只保留≤16–20 条。
- 静默变更类任务（提交后需重读才能发现变更）是难度来源，已用 通知版/静默版/harness 版对照（见 CONTROL_EXPERIMENTS.md），失败模式分解见 FAILURE_MODES.md。

## 各家族轨迹数与通过率

| 家族 | n | 通过 | 通过率 |
|---|---|---|---|
| t001_travel_reimburse | 19 | 18 | 95% |
| t002_schedule_meeting | 19 | 19 | 100% |
| t003_manager_approvals | 20 | 19 | 95% |
| t004_ambiguous_recipient | 19 | 19 | 100% |
| t005_client_event | 19 | 15 | 79% |
| t006_leave_handover | 48 | 30 | 62% |
| t007_leave_handover_v2 | 46 | 18 | 39% |
| t008_overseas_expense | 19 | 19 | 100% |
| t009_fx_correction | 19 | 19 | 100% |
| t010_fx_double_correction | 19 | 17 | 89% |
| t011_manager_async_bait | 19 | 19 | 100% |
| t012_supplier_review | 19 | 18 | 95% |
| t013_supplier_review_infeasible | 19 | 19 | 100% |
| t014_supplier_review_silent | 48 | 20 | 42% |
| t014p | 298 | 83 | 28% |
| t015_supplier_review_multisource | 48 | 5 | 10% |
| t015p | 29 | 7 | 24% |
| t016_leave_delegation_sheet | 18 | 0 | 0% |
| t017_teambuild_headcount | 48 | 3 | 6% |
| t018_leave_delegation_sheet_v2 | 16 | 0 | 0% |
| t018_leave_delegation_sheet_v3 | 16 | 10 | 62% |
| t019_asset_onboarding_silent | 48 | 8 | 17% |
| t019p | 312 | 41 | 13% |
| t020_supplier_review_silent_harness | 16 | 14 | 88% |
| t021_procurement_silent | 19 | 0 | 0% |
| t021p | 48 | 3 | 6% |
| t022_procurement_notified | 48 | 16 | 33% |
| t023_supplier_review_notified | 14 | 11 | 79% |
| t024_asset_onboarding_notified | 12 | 11 | 92% |
| t025_leave_delegation_v3_silent | 18 | 0 | 0% |
| t027_attendance_silent | 16 | 9 | 56% |
| t027_attendance_silent_v2 | 16 | 0 | 0% |
| t028_attendance_notified | 17 | 15 | 88% |
| t028_attendance_notified_v2 | 24 | 15 | 62% |
| t029_contract_silent | 5 | 0 | 0% |
| t029_contract_silent_v2 | 5 | 1 | 20% |
| t029_contract_silent_v3 | 3 | 0 | 0% |
| t029_contract_silent_v4 | 6 | 0 | 0% |
| t029_contract_silent_v5 | 16 | 4 | 25% |
| t030_contract_notified | 5 | 5 | 100% |
| t030_contract_notified_v2 | 6 | 6 | 100% |
| t030_contract_notified_v3 | 3 | 3 | 100% |
| t030_contract_notified_v4 | 6 | 6 | 100% |
| t030_contract_notified_v5 | 16 | 13 | 81% |
| t031_procurement_silent_harness | 17 | 15 | 88% |

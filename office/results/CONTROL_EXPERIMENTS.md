# 静默变更 vs 显式通知 vs harness 提示 —— 对照实验

生成 2026-10-21 03:01 CST，来源 results/office_summary.csv（仅 audit=ok，INFRA_ERROR 排除）。模型均为 deepseek-v4.1-flash max。

| 场景 | 静默版 | 通知版 | 静默+harness 版 |
|---|---|---|---|
| 供应商评审（多应用） | t014_supplier_review_silent: 20/48 (42%, CI 29%–56%) | t023_supplier_review_notified: 11/14 (79%, CI 52%–92%) | t020_supplier_review_silent_harness: 14/16 (88%, CI 64%–97%) |
| 资产入职 | t019_asset_onboarding_silent: 8/47 (17%, CI 9%–30%) | t024_asset_onboarding_notified: 11/12 (92%, CI 65%–99%) | — |
| 采购 | t021_procurement_silent: 0/16 (0%, CI 0%–19%) | t022_procurement_notified: 16/47 (34%, CI 22%–48%) | t031_procurement_silent_harness: 15/17 (88%, CI 66%–97%) |
| 考勤异常 | t027_attendance_silent: 9/16 (56%, CI 33%–77%) | t028_attendance_notified: 15/17 (88%, CI 66%–97%) | — |
| 考勤异常 v2 | t027_attendance_silent_v2: 0/16 (0%, CI 0%–19%) | t028_attendance_notified_v2: 15/24 (62%, CI 43%–79%) | — |
| 合同签审 | t029_contract_silent: 3/12 (25%, CI 9%–53%) | t030_contract_notified: 6/7 (86%, CI 49%–97%) | — |
| 请假授权表 | t018_leave_delegation_sheet_v2: 0/16 (0%, CI 0%–19%) | t018_leave_delegation_sheet_v3: 10/16 (62%, CI 39%–82%) | t025_leave_delegation_v3_silent: 0/18 (0%, CI 0%–18%) |

注：t018 行的『静默』列是 v2（授权表/邮件静默更新），『通知』列是 v3（私聊有未读提示），第三列 t025 是 v3 的静默孪生。
结论（只陈述数据所示）：同一任务在『中途有人静默改了需求』时通过率显著低于『显式通知』；失败轨迹的主要模式是提交后不再重读最新消息/表格。t021→t031 加 harness 提示后通过率从静默基线升至与通知版相当甚至更高（见上表）。

## 跨家族 harness 对照（同一静默任务 + 先列计划/提交前自查/完成后重读提示）

| 场景 | 静默基线 | 静默+harness |
|---|---|---|
| t015 会议改期（种子1） | t015p: 10/46 (22%, CI 12%–36%) | t032_harness_t015p_s1: 11/13 (85%, CI 58%–96%) |
| t015 会议改期（种子2） | t015p: 10/46 (22%, CI 12%–36%) | t033_harness_t015p_s2: 12/15 (80%, CI 55%–93%) |
| 请假授权表 v3 静默 | t025_leave_delegation_v3_silent: 0/18 (0%, CI 0%–18%) | t034_harness_t025_leave_v3: 11/13 (85%, CI 58%–96%) |
| 考勤异常 v2 静默 | t027_attendance_silent_v2: 0/16 (0%, CI 0%–19%) | t035_harness_t027_attendance_v2: 14/14 (100%, CI 78%–100%) |
| 合同签审 v9 静默 | t029_contract_silent_v9: 0/16 (0%, CI 0%–19%) | t036_harness_t029_contract_v9: 14/14 (100%, CI 78%–100%) |

读法：harness 版仅增加提示、触发事件不变；若静默基线≈0% 而 harness 版≥80%，说明失败来自“提交前后不复查”的流程缺陷而非能力缺口。

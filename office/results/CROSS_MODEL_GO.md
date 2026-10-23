# 跨模型校准（OpenCode Go）

同一批合成办公任务（Mira）、同一隔离配置，只换模型。单元格 = 通过/有效条数（通过率）；只统计 audit=ok。条数少的单元格置信区间很宽，勿过度解读。

| 任务组 | 条件 | 任务 | deepseek-v4.1-flash | glm-5.3-flash | longcat-2.5-preview-free | minimax-m3.1-flash-free | qwen3.8-flash |
|---|---|---|---|---|---|---|---|
| 采购 procurement | 静默 | t021_procurement_silent | 0/16 (0%) | 0/4 (0%) | 0/5 (0%) | 3/16 (19%) | 0/4 (0%) |
| 采购 procurement | 显式通知 | t022_procurement_notified | 16/47 (34%) | 3/4 (75%) | 1/5 (20%) | 10/16 (62%) | 0/4 (0%) |
| 采购 procurement | 静默+harness | t031_procurement_silent_harness | 15/17 (88%) | 4/4 (100%) | 5/5 (100%) | 16/16 (100%) | 3/3 (100%) |
| 考勤 attendance v2 | 静默 | t027_attendance_silent_v2 | 0/16 (0%) | 0/4 (0%) | 0/4 (0%) | 0/16 (0%) | 0/3 (0%) |
| 考勤 attendance v2 | 显式通知 | t028_attendance_notified_v2 | 15/24 (62%) | 3/4 (75%) | 1/2 (50%) | 9/16 (56%) | 1/1 (100%) |
| 考勤 attendance v2 | 静默+harness | t035_harness_t027_attendance_v2 | 16/16 (100%) | 2/4 (50%) | 1/1 (100%) | 11/16 (69%) | 1/1 (100%) |
| 合同 contract v9 | 静默 | t029_contract_silent_v9 | 0/16 (0%) | 0/4 (0%) | 0/1 (0%) | 0/16 (0%) | 0/1 (0%) |
| 合同 contract v9 | 显式通知 | t030_contract_notified_v9 | 10/17 (59%) | 0/4 (0%) | 0/1 (0%) | 5/16 (31%) | 0/1 (0%) |
| 合同 contract v9 | 静默+harness | t036_harness_t029_contract_v9 | 16/16 (100%) | 4/4 (100%) | 1/1 (100%) | 12/16 (75%) | 1/1 (100%) |
| 请假委托 leave v3 | 静默 | t025_leave_delegation_v3_silent | 0/18 (0%) | 0/4 (0%) | — | 0/16 (0%) | 0/1 (0%) |
| 请假委托 leave v3 | 显式通知 | t018_leave_delegation_sheet_v3 | 10/16 (62%) | 1/4 (25%) | 0/1 (0%) | 7/16 (44%) | 2/2 (100%) |
| 请假委托 leave v3 | 静默+harness | t034_harness_t025_leave_v3 | 13/16 (81%) | 0/3 (0%) | — | 10/16 (62%) | 0/1 (0%) |
| 供应商评审 supplier | 静默 | t014_supplier_review_silent | 20/48 (42%) | 0/5 (0%) | 0/2 (0%) | 2/16 (12%) | 2/2 (100%) |
| 供应商评审 supplier | 显式通知 | t023_supplier_review_notified | 11/14 (79%) | 1/4 (25%) | 1/1 (100%) | 10/16 (62%) | 0/2 (0%) |
| 供应商评审 supplier | 静默+harness | t020_supplier_review_silent_harness | 14/16 (88%) | 1/4 (25%) | 1/1 (100%) | 9/16 (56%) | 1/2 (50%) |

## 各模型合计与无效轨迹

| 模型 | 有效条数 | 通过 | 通过率 | 无效(INFRA_ERROR) | 累计 cost($) |
|---|---|---|---|---|---|
| deepseek-v4.1-flash | 313 | 156 | 50% | 220 | 4.4522 |
| glm-5.3-flash | 60 | 19 | 32% | 190 | 0.9703 |
| longcat-2.5-preview-free | 30 | 11 | 37% | 358 | 0.0000 |
| minimax-m3.1-flash-free | 240 | 104 | 43% | 283 | 0.0000 |
| qwen3.8-flash | 29 | 11 | 38% | 177 | 0.3697 |

# stats on office_summary_clean.csv

| 场景 scenario | 静默 silent | 通知 notified | p (silent vs notified) | 静默+harness | p (silent vs harness) |
|---|---|---|---|---|---|
| 供应商评审 supplier review | 20/48 (42%, CI 29–56%) | 11/13 (85%, CI 58–96%) | 0.011 | 14/16 (88%, CI 64–97%) | 0.0015 |
| 资产入职 asset onboarding | 8/46 (17%, CI 9–31%) | 11/12 (92%, CI 65–99%) | 3.4e-06 | — | — |
| 采购比价 procurement | 0/16 (0%, CI 0–19%) | 16/47 (34%, CI 22–48%) | 0.0063 | 15/15 (100%, CI 80–100%) | 3.3e-09 |
| 请假授权 leave delegation (v3) | 0/13 (0%, CI 0–23%) | 10/13 (77%, CI 50–92%) | 0.00011 | — | — |
| 考勤异常 attendance v1 | 9/14 (64%, CI 39–84%) | 15/17 (88%, CI 66–97%) | 0.2 | — | — |
| 考勤异常 attendance v2 | 0/13 (0%, CI 0–23%) | 15/19 (79%, CI 57–91%) | 7.2e-06 | — | — |
| 合同签审 contract v5 | 4/16 (25%, CI 10–49%) | 12/15 (80%, CI 55–93%) | 0.0038 | — | — |
| 合同签审 contract v6 (iteration) | 3/9 (33%, CI 12–65%) | 8/8 (100%, CI 68–100%) | 0.009 | — | — |
| 合同签审 contract v7 (iteration) | 7/13 (54%, CI 29–77%) | 11/12 (92%, CI 65–99%) | 0.073 | — | — |
| 合同签审 contract v8 (iteration) | 0/9 (0%, CI 0–30%) | 2/9 (22%, CI 6–55%) | 0.47 | — | — |
| 合同签审 contract v9 | 0/16 (0%, CI 0–19%) | 10/17 (59%, CI 36–78%) | 0.0003 | — | — |
| 采购参数化 t021p_s1..12 (silent only) | 4/79 (5%, CI 2–12%) | — | — | — | — |

Per-task valid/total and exclusions:
- t014_supplier_review_silent: valid 48 of 54 rows; pass 20; excluded {'INFRA_ERROR': 6}
- t015p_s1: valid 15 of 15 rows; pass 3; excluded {}
- t015p_s2: valid 15 of 15 rows; pass 4; excluded {}
- t015p_s3: valid 15 of 15 rows; pass 3; excluded {}
- t018_leave_delegation_sheet_v3: valid 13 of 20 rows; pass 10; excluded {'INFRA_ERROR': 4, 'TRUNCATED:killed': 3}
- t019_asset_onboarding_silent: valid 46 of 51 rows; pass 8; excluded {'INFRA_ERROR': 4, 'TRUNCATED:no_tools': 1}
- t020_supplier_review_silent_harness: valid 16 of 16 rows; pass 14; excluded {}
- t021_procurement_silent: valid 16 of 19 rows; pass 0; excluded {'INFRA_ERROR': 3}
- t021p_s1: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s10: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s11: valid 15 of 15 rows; pass 2; excluded {}
- t021p_s12: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s2: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s3: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s4: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s5: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s6: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s7: valid 4 of 4 rows; pass 0; excluded {}
- t021p_s8: valid 14 of 14 rows; pass 1; excluded {}
- t021p_s9: valid 14 of 14 rows; pass 1; excluded {}
- t022_procurement_notified: valid 47 of 53 rows; pass 16; excluded {'INFRA_ERROR': 6}
- t023_supplier_review_notified: valid 13 of 16 rows; pass 11; excluded {'INFRA_ERROR': 1, 'TRUNCATED:killed': 2}
- t024_asset_onboarding_notified: valid 12 of 15 rows; pass 11; excluded {'INFRA_ERROR': 3}
- t025_leave_delegation_v3_silent: valid 13 of 20 rows; pass 0; excluded {'TRUNCATED:no_tools': 1, 'INFRA_ERROR': 2, 'TRUNCATED:killed': 4}
- t027_attendance_silent: valid 14 of 19 rows; pass 9; excluded {'INFRA_ERROR': 3, 'TRUNCATED:killed': 2}
- t027_attendance_silent_v2: valid 13 of 16 rows; pass 0; excluded {'TRUNCATED:killed': 3}
- t028_attendance_notified: valid 17 of 20 rows; pass 15; excluded {'INFRA_ERROR': 3}
- t028_attendance_notified_v2: valid 19 of 24 rows; pass 15; excluded {'TRUNCATED:killed': 4, 'TRUNCATED:no_tools': 1}
- t029_contract_silent_v5: valid 16 of 16 rows; pass 4; excluded {}
- t029_contract_silent_v6: valid 9 of 9 rows; pass 3; excluded {}
- t029_contract_silent_v7: valid 13 of 13 rows; pass 7; excluded {}
- t029_contract_silent_v8: valid 9 of 9 rows; pass 0; excluded {}
- t029_contract_silent_v9: valid 16 of 16 rows; pass 0; excluded {}
- t030_contract_notified_v5: valid 15 of 16 rows; pass 12; excluded {'TRUNCATED:killed': 1}
- t030_contract_notified_v6: valid 8 of 8 rows; pass 8; excluded {}
- t030_contract_notified_v7: valid 12 of 12 rows; pass 11; excluded {}
- t030_contract_notified_v8: valid 9 of 9 rows; pass 2; excluded {}
- t030_contract_notified_v9: valid 17 of 17 rows; pass 10; excluded {}
- t031_procurement_silent_harness: valid 15 of 19 rows; pass 15; excluded {'INFRA_ERROR': 2, 'TRUNCATED:killed': 2}
- t032_harness_t015p_s1: valid 12 of 12 rows; pass 10; excluded {}
- t033_harness_t015p_s2: valid 12 of 12 rows; pass 10; excluded {}
- t034_harness_t025_leave_v3: valid 12 of 12 rows; pass 10; excluded {}
- t035_harness_t027_attendance_v2: valid 12 of 12 rows; pass 12; excluded {}
- t036_harness_t029_contract_v9: valid 12 of 12 rows; pass 12; excluded {}

| silent task | silent | harness task | harness | p |
|---|---|---|---|---|
| t015p_s1 | 3/15 (20%, CI 7–45%) | t032_harness_t015p_s1 | 10/12 (83%, CI 55–95%) | 0.0018 |
| t015p_s2 | 4/15 (27%, CI 11–52%) | t033_harness_t015p_s2 | 10/12 (83%, CI 55–95%) | 0.0063 |
| t025_leave_delegation_v3_silent | 0/13 (0%, CI 0–23%) | t034_harness_t025_leave_v3 | 10/12 (83%, CI 55–95%) | 2e-05 |
| t027_attendance_silent_v2 | 0/13 (0%, CI 0–23%) | t035_harness_t027_attendance_v2 | 12/12 (100%, CI 76–100%) | 1.9e-07 |
| t029_contract_silent_v9 | 0/16 (0%, CI 0–19%) | t036_harness_t029_contract_v9 | 12/12 (100%, CI 76–100%) | 3.3e-08 |

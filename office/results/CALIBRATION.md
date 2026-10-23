# Longhaul office env — calibration table

Generated 2026-10-21 03:01 CST from results/office_summary.csv (audit=ok only; INFRA_ERROR excluded and counted separately).

| task/family | valid n | pass | rate | 95% CI | band | INFRA | med steps | med tokens | med wall s | avg cost $ |
|---|---|---|---|---|---|---|---|---|---|---|
| t001_travel_reimburse | 19 | 18 | 95% | 75%–99% | too-easy(>70%) | 0 | 10 | 18285 | 41 | 0.0057 |
| t002_schedule_meeting | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 0 | 9 | 13173 | 39 | 0.0037 |
| t003_manager_approvals | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 1 | 13 | 21514 | 72 | 0.0062 |
| t004_ambiguous_recipient | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 1 | 9 | 16119 | 38 | 0.0043 |
| t005_client_event | 19 | 15 | 79% | 57%–91% | too-easy(>70%) | 0 | 17 | 22960 | 79 | 0.0077 |
| t006_leave_handover | 47 | 30 | 64% | 50%–76% | qualified | 7 | 23 | 71125 | 235 | 0.0234 |
| t007_leave_handover_v2 | 44 | 18 | 41% | 28%–56% | qualified | 5 | 23 | 77258 | 234 | 0.0250 |
| t008_overseas_expense | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 0 | 9 | 25198 | 53 | 0.0064 |
| t009_fx_correction | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 0 | 15 | 30123 | 91 | 0.0100 |
| t010_fx_double_correction | 19 | 17 | 89% | 69%–97% | too-easy(>70%) | 0 | 19 | 36922 | 101 | 0.0121 |
| t011_manager_async_bait | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 0 | 13 | 28507 | 72 | 0.0084 |
| t012_supplier_review | 19 | 18 | 95% | 75%–99% | too-easy(>70%) | 0 | 21 | 37456 | 114 | 0.0123 |
| t013_supplier_review_infeasible | 19 | 19 | 100% | 83%–100% | too-easy(>70%) | 0 | 23 | 64997 | 132 | 0.0185 |
| t014_supplier_review_silent | 48 | 20 | 42% | 29%–56% | qualified | 6 | 15 | 41427 | 100 | 0.0115 |
| t014p | 285 | 83 | 29% | 24%–35% | qualified | 32 | 14 | 33235 | 142 | 0.0098 |
| t015_supplier_review_multisource | 47 | 5 | 11% | 5%–23% | qualified | 7 | 15 | 36910 | 119 | 0.0169 |
| t015p | 46 | 10 | 22% | 12%–36% | qualified | 0 | 14 | 32332 | 114 | 0.0160 |
| t016_leave_delegation_sheet | 18 | 0 | 0% | 0%–18% | zero-pass | 0 | 23 | 98250 | 205 | 0.0295 |
| t017_teambuild_headcount | 47 | 3 | 6% | 2%–17% | qualified | 6 | 17 | 40064 | 121 | 0.0127 |
| t018_leave_delegation_sheet_v2 | 16 | 0 | 0% | 0%–19% | zero-pass | 1 | 24 | 79316 | 296 | 0.0275 |
| t018_leave_delegation_sheet_v3 | 16 | 10 | 62% | 39%–82% | qualified | 4 | 28 | 92104 | 338 | 0.0282 |
| t019_asset_onboarding_silent | 47 | 8 | 17% | 9%–30% | qualified | 4 | 12 | 15159 | 70 | 0.0046 |
| t019p | 312 | 41 | 13% | 10%–17% | qualified | 0 | 12 | 14643 | 57 | 0.0042 |
| t020_supplier_review_silent_harness | 16 | 14 | 88% | 64%–97% | too-easy(>70%) | 0 | 19 | 44097 | 141 | 0.0145 |
| t021_procurement_silent | 16 | 0 | 0% | 0%–19% | zero-pass | 3 | 11 | 14533 | 86 | 0.0040 |
| t021p | 82 | 4 | 5% | 2%–12% | qualified | 2 | 11 | 15614 | 60 | 0.0046 |
| t022_procurement_notified | 47 | 16 | 34% | 22%–48% | qualified | 6 | 11 | 19437 | 101 | 0.0049 |
| t023_supplier_review_notified | 14 | 11 | 79% | 52%–92% | too-easy(>70%) | 2 | 19 | 37849 | 138 | 0.0116 |
| t024_asset_onboarding_notified | 12 | 11 | 92% | 65%–99% | too-easy(>70%) | 3 | 16 | 21948 | 87 | 0.0058 |
| t025_leave_delegation_v3_silent | 18 | 0 | 0% | 0%–18% | zero-pass | 2 | 22 | 95418 | 257 | 0.0266 |
| t027_attendance_silent | 16 | 9 | 56% | 33%–77% | qualified | 3 | 17 | 50984 | 154 | 0.0155 |
| t027_attendance_silent_v2 | 16 | 0 | 0% | 0%–19% | zero-pass | 0 | 14 | 34731 | 131 | 0.0110 |
| t028_attendance_notified | 17 | 15 | 88% | 66%–97% | too-easy(>70%) | 3 | 20 | 48036 | 182 | 0.0149 |
| t028_attendance_notified_v2 | 24 | 15 | 62% | 43%–79% | qualified | 0 | 16 | 48786 | 155 | 0.0135 |
| t029_contract_silent | 12 | 3 | 25% | 9%–53% | qualified | 4 | 12 | 32165 | 108 | 0.0121 |
| t029_contract_silent_v2 | 5 | 1 | 20% | 4%–62% | qualified | 0 | 10 | 19835 | 87 | 0.0062 |
| t029_contract_silent_v3 | 4 | 1 | 25% | 5%–70% | qualified | 0 | 12 | 22528 | 79 | 0.0072 |
| t029_contract_silent_v4 | 6 | 0 | 0% | 0%–39% | zero-pass | 0 | 11 | 21526 | 72 | 0.0062 |
| t029_contract_silent_v5 | 16 | 4 | 25% | 10%–49% | qualified | 0 | 12 | 25703 | 96 | 0.0082 |
| t029_contract_silent_v6 | 9 | 3 | 33% | 12%–65% | qualified | 0 | 14 | 33120 | 100 | 0.0122 |
| t029_contract_silent_v7 | 13 | 7 | 54% | 29%–77% | qualified | 0 | 19 | 42865 | 145 | 0.0151 |
| t029_contract_silent_v8 | 9 | 0 | 0% | 0%–30% | zero-pass | 0 | 13 | 30249 | 93 | 0.0098 |
| t029_contract_silent_v9 | 16 | 0 | 0% | 0%–19% | zero-pass | 0 | 14 | 35020 | 115 | 0.0108 |
| t030_contract_notified | 7 | 6 | 86% | 49%–97% | too-easy(>70%) | 3 | 17 | 27759 | 111 | 0.0079 |
| t030_contract_notified_v2 | 6 | 6 | 100% | 61%–100% | too-easy(>70%) | 0 | 18 | 36840 | 131 | 0.0105 |
| t030_contract_notified_v3 | 4 | 3 | 75% | 30%–95% | too-easy(>70%) | 0 | 18 | 34138 | 108 | 0.0087 |
| t030_contract_notified_v4 | 6 | 6 | 100% | 61%–100% | too-easy(>70%) | 0 | 16 | 37045 | 127 | 0.0108 |
| t030_contract_notified_v5 | 16 | 13 | 81% | 57%–93% | too-easy(>70%) | 0 | 18 | 36005 | 131 | 0.0103 |
| t030_contract_notified_v6 | 8 | 8 | 100% | 68%–100% | too-easy(>70%) | 0 | 19 | 45590 | 152 | 0.0136 |
| t030_contract_notified_v7 | 12 | 11 | 92% | 65%–99% | too-easy(>70%) | 0 | 20 | 51448 | 150 | 0.0148 |
| t030_contract_notified_v8 | 9 | 2 | 22% | 6%–55% | qualified | 0 | 15 | 45166 | 103 | 0.0127 |
| t030_contract_notified_v9 | 17 | 10 | 59% | 36%–78% | qualified | 0 | 18 | 43736 | 145 | 0.0135 |
| t031_procurement_silent_harness | 17 | 15 | 88% | 66%–97% | too-easy(>70%) | 2 | 14 | 24500 | 106 | 0.0076 |
| t032_harness_t015p_s1 | 13 | 11 | 85% | 58%–96% | too-easy(>70%) | 5 | 20 | 64679 | 187 | 0.0211 |
| t033_harness_t015p_s2 | 15 | 12 | 80% | 55%–93% | too-easy(>70%) | 1 | 22 | 75927 | 189 | 0.0214 |
| t034_harness_t025_leave_v3 | 13 | 11 | 85% | 58%–96% | too-easy(>70%) | 2 | 34 | 110388 | 342 | 0.0380 |
| t035_harness_t027_attendance_v2 | 14 | 14 | 100% | 78%–100% | too-easy(>70%) | 1 | 21 | 70032 | 190 | 0.0208 |
| t036_harness_t029_contract_v9 | 14 | 14 | 100% | 78%–100% | too-easy(>70%) | 2 | 18 | 76912 | 144 | 0.0201 |

Total valid trajectories: 1721; summed valid-run cost $18.79. Silent-vs-notified pairs worth comparing: t014/t023, t019/t024, t021/t022/t031, t016/t018v3/t025, t027/t028, t029/t030.

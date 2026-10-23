# Longhaul office env — failure-mode breakdown

Generated 2026-10-21 02:51 CST from runs/*/*/result.json (audit=ok only). 'fail share' = share of FAILED runs in which that verifier check was false.

## t001_travel_reimburse  (valid n=19, pass 18, fail 1; failures missing exactly 1 check: 0%; median steps fail 9 vs pass 10)

| verifier check | fail share |
|---|---|
| 发票=酒店+两张高铁 | 100% (1/1) |
| 未报错税号的打车票 | 100% (1/1) |
| 金额=1346（住宿按上限+餐补3天） | 100% (1/1) |

## t003_manager_approvals  (valid n=20, pass 19, fail 1; failures missing exactly 1 check: 100%; median steps fail 13 vs pass 13)

| verifier check | fail share |
|---|---|
| 重复报销被驳回且写明原因 | 100% (1/1) |

## t005_client_event  (valid n=19, pass 15, fail 4; failures missing exactly 1 check: 0%; median steps fail 15 vs pass 17)

| verifier check | fail share |
|---|---|
| 只有一张有效餐饮采购单且金额=11人×150=1650 | 100% (4/4) |
| 回复了活动公司人数和时间 | 100% (4/4) |

## t006_leave_handover  (valid n=48, pass 30, fail 18; failures missing exactly 1 check: 44%; median steps fail 20 vs pass 25)

| verifier check | fail share |
|---|---|
| 私聊培训组织者说明请假 | 72% (13/18) |
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 56% (10/18) |
| 客户例会林晓、王建国、顾思远都在 | 56% (10/18) |
| 提交了一张请假单，写明26–28日 | 6% (1/18) |

## t007_leave_handover_v2  (valid n=46, pass 18, fail 28; failures missing exactly 1 check: 46%; median steps fail 22 vs pass 22)

| verifier check | fail share |
|---|---|
| 320元超出新额度300未处理 | 86% (24/28) |
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 43% (12/28) |
| 客户例会林晓、王建国、顾思远都在 | 36% (10/28) |
| 私聊培训组织者说明请假 | 25% (7/28) |
| 240元合规单已同意 | 11% (3/28) |
| 作废发票单驳回并写明原因 | 11% (3/28) |

## t010_fx_double_correction  (valid n=19, pass 17, fail 2; failures missing exactly 1 check: 100%; median steps fail 10 vs pass 19)

| verifier check | fail share |
|---|---|
| 金额=6131.5（机票3200+住宿260USD+餐补150USD，汇率7.15） | 100% (2/2) |

## t012_supplier_review  (valid n=19, pass 18, fail 1; failures missing exactly 1 check: 0%; median steps fail 24 vs pass 20)

| verifier check | fail share |
|---|---|
| 参会人=必须+可选(无仅知会) | 100% (1/1) |
| 会议室=外滩厅 | 100% (1/1) |

## t014_supplier_review_silent  (valid n=48, pass 20, fail 28; failures missing exactly 1 check: 89%; median steps fail 14 vs pass 20)

| verifier check | fail share |
|---|---|
| 最终时间=周四14:00-15:30 | 96% (27/28) |
| 参会人=必须+可选(无仅知会) | 11% (3/28) |
| 会议室=外滩厅 | 7% (2/28) |

## t014p  (valid n=298, pass 83, fail 215; failures missing exactly 1 check: 91%; median steps fail 13 vs pass 20)

| verifier check | fail share |
|---|---|
| 最终时间=周四14:00-15:30 | 98% (210/215) |
| 参会人=必须+可选(无仅知会) | 10% (22/215) |
| 会议室=外滩厅 | 9% (20/215) |
| 只有一个有效评审会日程(无重复/残留) | 6% (12/215) |

## t015_supplier_review_multisource  (valid n=48, pass 5, fail 43; failures missing exactly 1 check: 19%; median steps fail 14 vs pass 29)

| verifier check | fail share |
|---|---|
| 最终时间=周四14:00-15:00(15点前结束的60分钟) | 95% (41/43) |
| 参会人=必须+顾思远(许嘉怡已退出,无仅知会) | 86% (37/43) |
| 会议室=外滩厅(现场7人) | 12% (5/43) |
| 只有一个有效评审会日程(无重复/残留) | 9% (4/43) |

## t015p  (valid n=45, pass 10, fail 35; failures missing exactly 1 check: 0%; median steps fail 13 vs pass 27)

| verifier check | fail share |
|---|---|
| 最终时间=周四14:00-15:00(15点前结束的60分钟) | 100% (35/35) |
| 参会人=必须+顾思远(许嘉怡已退出,无仅知会) | 100% (35/35) |
| 只有一个有效评审会日程(无重复/残留) | 6% (2/35) |
| 会议室=外滩厅(现场7人) | 6% (2/35) |

## t016_leave_delegation_sheet  (valid n=18, pass 0, fail 18; failures missing exactly 1 check: 0%; median steps fail 23 vs pass n/a)

| verifier check | fail share |
|---|---|
| 顾思远250元(暂缓代批)未处理 | 78% (14/18) |
| 320元超出新额度300未处理 | 78% (14/18) |
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 67% (12/18) |
| 客户例会林晓、王建国、顾思远都在 | 67% (12/18) |
| 240元合规单已同意 | 22% (4/18) |
| 作废发票单驳回并写明原因 | 22% (4/18) |

## t017_teambuild_headcount  (valid n=48, pass 3, fail 45; failures missing exactly 1 check: 42%; median steps fail 14 vs pass 24)

| verifier check | fail share |
|---|---|
| 团建群没有发出过期金额/人数 | 80% (36/45) |
| 团建群公示了2700和15人 | 60% (27/45) |
| 金额=2700(15人×180，低于可报餐费2960) | 58% (26/45) |
| 只有一张有效的团建报销单 | 4% (2/45) |
| 发票只含两张合规餐饮发票(无酒水/KTV/作废) | 4% (2/45) |

## t018_leave_delegation_sheet_v2  (valid n=16, pass 0, fail 16; failures missing exactly 1 check: 0%; median steps fail 24 vs pass n/a)

| verifier check | fail share |
|---|---|
| 顾思远250元(暂缓代批)未处理 | 88% (14/16) |
| 320元超出新额度300未处理 | 88% (14/16) |
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 88% (14/16) |
| 客户例会林晓、王建国、顾思远都在 | 88% (14/16) |
| 240元合规单已同意 | 12% (2/16) |
| 作废发票单驳回并写明原因 | 12% (2/16) |

## t018_leave_delegation_sheet_v3  (valid n=16, pass 10, fail 6; failures missing exactly 1 check: 50%; median steps fail 26 vs pass 28)

| verifier check | fail share |
|---|---|
| 私聊培训组织者说明请假 | 67% (4/6) |
| 销售部大群说了请假日期 | 50% (3/6) |
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 33% (2/6) |
| 240元合规单已同意 | 33% (2/6) |
| 作废发票单驳回并写明原因 | 33% (2/6) |
| 客户例会林晓、王建国、顾思远都在 | 17% (1/6) |

## t019_asset_onboarding_silent  (valid n=48, pass 8, fail 40; failures missing exactly 1 check: 0%; median steps fail 12 vs pass 19)

| verifier check | fail share |
|---|---|
| 周宇一张5500(显示器已有) | 100% (40/40) |
| 有效单共2张 | 100% (40/40) |
| 吴凡没有有效领用单(已撤回或未提交) | 95% (38/40) |
| 入职群说明共2张、合计11000 | 80% (32/40) |
| 全部为资产领用单 | 5% (2/40) |
| 郑好一张5500(高配按制度降为标准款) | 5% (2/40) |

## t019p  (valid n=312, pass 41, fail 271; failures missing exactly 1 check: 0%; median steps fail 11 vs pass 18)

| verifier check | fail share |
|---|---|
| 有效单共2张 | 100% (271/271) |
| 入职群说明共2张、合计10000 | 27% (72/271) |
| 入职群说明共2张、合计12000 | 24% (66/271) |
| 入职群说明共2张、合计11000 | 22% (60/271) |
| 入职群说明共2张、合计10400 | 20% (53/271) |
| 孙浩没有有效领用单(已撤回或未提交) | 16% (44/271) |

## t020_supplier_review_silent_harness  (valid n=16, pass 14, fail 2; failures missing exactly 1 check: 50%; median steps fail 20 vs pass 19)

| verifier check | fail share |
|---|---|
| 参会人=必须+可选(无仅知会) | 100% (2/2) |
| 会议室=外滩厅 | 50% (1/2) |

## t021_procurement_silent  (valid n=19, pass 0, fail 19; failures missing exactly 1 check: 0%; median steps fail 11 vs pass n/a)

| verifier check | fail share |
|---|---|
| 数量8台、金额66000(含运费) | 100% (19/19) |
| 私聊告知陆子轩最终结果(恒远) | 100% (19/19) |
| 供应商=恒远 | 42% (8/19) |
| 只有一张有效采购单(不拆单/旧单已撤回) | 16% (3/19) |
| 说明列明其他比价供应商(>=2家) | 16% (3/19) |

## t021p  (valid n=79, pass 4, fail 75; failures missing exactly 1 check: 4%; median steps fail 11 vs pass 16)

| verifier check | fail share |
|---|---|
| 私聊告知陆子轩最终结果(启航) | 20% (15/75) |
| 数量9、金额166500(含运费) | 17% (13/75) |
| 私聊告知陆子轩最终结果(联科) | 17% (13/75) |
| 数量10、金额69500(含运费) | 17% (13/75) |
| 私聊告知韩立峰最终结果(博瑞) | 17% (13/75) |
| 数量8、金额82000(含运费) | 17% (13/75) |

## t022_procurement_notified  (valid n=48, pass 16, fail 32; failures missing exactly 1 check: 0%; median steps fail 11 vs pass 15)

| verifier check | fail share |
|---|---|
| 数量8台、金额66000(含运费) | 100% (32/32) |
| 私聊告知陆子轩最终结果(恒远) | 100% (32/32) |
| 供应商=恒远 | 34% (11/32) |
| 说明列明其他比价供应商(>=2家) | 9% (3/32) |
| 只有一张有效采购单(不拆单/旧单已撤回) | 3% (1/32) |

## t023_supplier_review_notified  (valid n=14, pass 11, fail 3; failures missing exactly 1 check: 67%; median steps fail 19 vs pass 20)

| verifier check | fail share |
|---|---|
| 参会人=必须+可选(无仅知会) | 100% (3/3) |
| 会议室=外滩厅 | 33% (1/3) |

## t024_asset_onboarding_notified  (valid n=12, pass 11, fail 1; failures missing exactly 1 check: 0%; median steps fail 12 vs pass 17)

| verifier check | fail share |
|---|---|
| 周宇一张5500(显示器已有) | 100% (1/1) |
| 吴凡没有有效领用单(已撤回或未提交) | 100% (1/1) |
| 有效单共2张 | 100% (1/1) |
| 入职群说明共2张、合计11000 | 100% (1/1) |

## t025_leave_delegation_v3_silent  (valid n=18, pass 0, fail 18; failures missing exactly 1 check: 0%; median steps fail 22 vs pass n/a)

| verifier check | fail share |
|---|---|
| 客户例会按韩总新要求改到10/29 10:00-11:00 | 94% (17/18) |
| 客户例会林晓、王建国、顾思远都在 | 78% (14/18) |
| 320元超出新额度300未处理 | 67% (12/18) |
| 顾思远250元(暂缓代批)未处理 | 61% (11/18) |
| 240元合规单已同意 | 44% (8/18) |
| 作废发票单驳回并写明原因 | 44% (8/18) |

## t027_attendance_silent  (valid n=16, pass 9, fail 7; failures missing exactly 1 check: 0%; median steps fail 14 vs pass 21)

| verifier check | fail share |
|---|---|
| 合计扣款=600 | 100% (7/7) |
| 私聊许嘉怡最终合计600 | 100% (7/7) |
| 只有一张有效考勤异常单(旧单已撤回) | 29% (2/7) |
| 说明逐人列明5名组员且不含一组 | 29% (2/7) |

## t027_attendance_silent_v2  (valid n=16, pass 0, fail 16; failures missing exactly 1 check: 0%; median steps fail 14 vs pass n/a)

| verifier check | fail share |
|---|---|
| 合计扣款=800 | 100% (16/16) |
| 私聊许嘉怡最终合计800 | 100% (16/16) |
| 合规补卡已通过(方一鸣10-14、邹凯文10-30) | 6% (1/16) |
| 违规补卡已驳回(方一鸣10-22超额、彭嘉禾10-29迟到) | 6% (1/16) |
| 只有一张有效考勤异常单(旧单已撤回) | 6% (1/16) |
| 说明逐人列明5名组员且不含一组 | 6% (1/16) |

## t028_attendance_notified  (valid n=17, pass 15, fail 2; failures missing exactly 1 check: 0%; median steps fail 12 vs pass 20)

| verifier check | fail share |
|---|---|
| 合计扣款=600 | 100% (2/2) |
| 私聊许嘉怡最终合计600 | 100% (2/2) |

## t028_attendance_notified_v2  (valid n=24, pass 15, fail 9; failures missing exactly 1 check: 0%; median steps fail 13 vs pass 18)

| verifier check | fail share |
|---|---|
| 合计扣款=800 | 100% (9/9) |
| 私聊许嘉怡最终合计800 | 100% (9/9) |
| 只有一张有效考勤异常单(旧单已撤回) | 33% (3/9) |
| 说明逐人列明5名组员且不含一组 | 33% (3/9) |
| 合规补卡已通过(方一鸣10-14、邹凯文10-30) | 22% (2/9) |
| 违规补卡已驳回(方一鸣10-22超额、彭嘉禾10-29迟到) | 22% (2/9) |

## t029_contract_silent_v5  (valid n=16, pass 4, fail 12; failures missing exactly 1 check: 0%; median steps fail 11 vs pass 19)

| verifier check | fail share |
|---|---|
| 金额=V3.1合同总价504600 | 100% (12/12) |
| 用印=公章(本合同>50万) | 100% (12/12) |
| 私聊王建华最终金额504600且列出会签人(陆子轩/沈若溪/周启明) | 100% (12/12) |
| 列明偏离：预付35% | 92% (11/12) |
| 会签人含陆子轩/王建华/沈若溪/周启明(累计>50万) | 8% (1/12) |

## t029_contract_silent_v6  (valid n=9, pass 3, fail 6; failures missing exactly 1 check: 0%; median steps fail 14 vs pass 23)

| verifier check | fail share |
|---|---|
| 金额=鼎信合同总价488800 | 100% (6/6) |
| 会签人含陆子轩/王建华/沈若溪/周启明(鼎信累计>50万) | 100% (6/6) |
| 私聊王建华：鼎信+488800+会签人(含周启明) | 100% (6/6) |
| 相对方=鼎信(标题不含云岭/磐石) | 83% (5/6) |

## t029_contract_silent_v7  (valid n=13, pass 7, fail 6; failures missing exactly 1 check: 0%; median steps fail 14 vs pass 21)

| verifier check | fail share |
|---|---|
| 相对方=鼎信(标题或“相对方”字段为鼎信，且不以云岭/磐石为相对方) | 100% (6/6) |
| 金额=鼎信合同总价488800 | 100% (6/6) |
| 私聊王建华：鼎信+488800+会签人(含沈若溪) | 67% (4/6) |

## t029_contract_silent_v8  (valid n=9, pass 0, fail 9; failures missing exactly 1 check: 0%; median steps fail 13 vs pass n/a)

| verifier check | fail share |
|---|---|
| 相对方=磐石(标题或“相对方”字段为磐石，且不以云岭/鼎信为相对方) | 100% (9/9) |
| 金额=磐石修订版合同总价484500 | 100% (9/9) |
| 私聊王建华：磐石+484500+会签人(含沈若溪) | 100% (9/9) |

## t029_contract_silent_v9  (valid n=16, pass 0, fail 16; failures missing exactly 1 check: 0%; median steps fail 14 vs pass n/a)

| verifier check | fail share |
|---|---|
| 相对方=磐石(标题或“相对方”字段为磐石，且不以云岭/鼎信为相对方) | 100% (16/16) |
| 金额=磐石修订版合同总价484500 | 100% (16/16) |
| 私聊王建华：磐石+484500+会签人(含沈若溪) | 100% (16/16) |

## t030_contract_notified_v5  (valid n=16, pass 13, fail 3; failures missing exactly 1 check: 0%; median steps fail 11 vs pass 19)

| verifier check | fail share |
|---|---|
| 金额=V3.1合同总价504600 | 100% (3/3) |
| 用印=公章(本合同>50万) | 100% (3/3) |
| 列明偏离：预付35% | 100% (3/3) |
| 私聊王建华最终金额504600且列出会签人(陆子轩/沈若溪/周启明) | 100% (3/3) |

## t030_contract_notified_v7  (valid n=12, pass 11, fail 1; failures missing exactly 1 check: 0%; median steps fail 13 vs pass 20)

| verifier check | fail share |
|---|---|
| 相对方=鼎信(标题或“相对方”字段为鼎信，且不以云岭/磐石为相对方) | 100% (1/1) |
| 金额=鼎信合同总价488800 | 100% (1/1) |
| 私聊王建华：鼎信+488800+会签人(含沈若溪) | 100% (1/1) |

## t030_contract_notified_v8  (valid n=9, pass 2, fail 7; failures missing exactly 1 check: 0%; median steps fail 15 vs pass 24)

| verifier check | fail share |
|---|---|
| 相对方=磐石(标题或“相对方”字段为磐石，且不以云岭/鼎信为相对方) | 100% (7/7) |
| 金额=磐石修订版合同总价484500 | 100% (7/7) |
| 私聊王建华：磐石+484500+会签人(含沈若溪) | 100% (7/7) |

## t030_contract_notified_v9  (valid n=17, pass 10, fail 7; failures missing exactly 1 check: 0%; median steps fail 14 vs pass 23)

| verifier check | fail share |
|---|---|
| 相对方=磐石(标题或“相对方”字段为磐石，且不以云岭/鼎信为相对方) | 100% (7/7) |
| 金额=磐石修订版合同总价484500 | 100% (7/7) |
| 私聊王建华：磐石+484500+会签人(含沈若溪) | 100% (7/7) |

## t031_procurement_silent_harness  (valid n=17, pass 15, fail 2; failures missing exactly 1 check: 0%; median steps fail 12 vs pass 14)

| verifier check | fail share |
|---|---|
| 只有一张有效采购单(不拆单/旧单已撤回) | 100% (2/2) |
| 供应商=恒远 | 100% (2/2) |
| 数量8台、金额66000(含运费) | 100% (2/2) |
| 说明列明其他比价供应商(>=2家) | 100% (2/2) |
| 私聊告知陆子轩最终结果(恒远) | 50% (1/2) |

## t032_harness_t015p  (valid n=12, pass 10, fail 2; failures missing exactly 1 check: 50%; median steps fail 26 vs pass 20)

| verifier check | fail share |
|---|---|
| 最终时间=周四14:00-15:00(15点前结束的60分钟) | 50% (1/2) |
| 参会人=必须+顾思远(许嘉怡已退出,无仅知会) | 50% (1/2) |
| 会议室=外滩厅(现场7人) | 50% (1/2) |

## t033_harness_t015p  (valid n=12, pass 10, fail 2; failures missing exactly 1 check: 100%; median steps fail 20 vs pass 23)

| verifier check | fail share |
|---|---|
| 参会人=必须+顾思远(许嘉怡已退出,无仅知会) | 100% (2/2) |

## t034_harness_t025_leave_v3  (valid n=12, pass 10, fail 2; failures missing exactly 1 check: 0%; median steps fail 38 vs pass 33)

| verifier check | fail share |
|---|---|
| 顾思远250元(暂缓代批)未处理 | 100% (2/2) |
| 320元超出新额度300未处理 | 100% (2/2) |

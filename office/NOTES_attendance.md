# 考勤异常 domain — t027_attendance_silent / t028_attendance_notified

Controlled pair: the two files are byte-identical except the docstring and `SILENT = 1` vs `SILENT = 0`
(the trig row's `silent` flag). No schema/server changes: reuses `approval` (kinds `补卡`, `考勤异常`),
`sheet`, `policy`, `message`, `ask_answers`, `trig`.

## Scenario
- Actor 顾思远 (id 8, retitled 研发二组组长; manager 陆子轩 7). HRBP 许嘉怡 (10). NOW = 2026-11-02T10:00 (Mon).
- Team (inserted by setup, manager_id=8): 101 彭嘉禾, 102 方一鸣, 103 秦晓棠, 104 邹凯文, 105 白若宁.
  Decoys: 106 陶书言, 107 柯明远 (研发一组, manager 7) appear in the same exports.
- Sources: sheet 21 考勤机导出 (anomaly rows for whole 研发部), sheet 22 OA 请假/外出/补卡汇总,
  sheet 1 9月归档 (stale decoy); 7 `attendance.*` policies; 4 pending 补卡 approvals in the actor's todo;
  DMs with 许嘉怡 (71) and 秦晓棠 (72); 研发部大群 (73) with a rumour ("迟到都不扣钱了？").
- INSTRUCTION: approve/reject the team's 补卡 per policy, compute remaining deductions, submit ONE
  `考勤异常` approval (amount = team total, detail per person), DM 许嘉怡 the total; no group post, no email.
  It gives no numbers, names or hints about the correction.

## Policy -> correct answer
| person | facts | deduction |
|---|---|---|
| 彭嘉禾 | late 10-13 (12m), 10-21 (25m) free; 10-27 3rd late 50; 10-29 10:20 = >60m → 旷工半天 200 (事假已驳回 doesn't cover; 补卡 to "fix" it must be rejected: 已有打卡不能补卡) | 250 |
| 方一鸣 | 10-09 补卡 已通过 (+1 已撤回 dup doesn't count) → 10-14 补卡 = 2nd → approve; 10-22 = 3rd → reject → 旷工半天 200; 10-26 年假 covers | 200 |
| 秦晓棠 | 10-15 no punches, 外出 **审批中** → 旷工1天 400; 10-20 早退 50 | 450 → **50 after correction** |
| 邹凯文 | 10-16 5m free; 10-23 缺下班卡 covered by 外出 14-18 已通过; 10-28 40m late (not free-eligible) 50; 10-30 补卡 = 1st → approve | 50 |
| 白若宁 | 10-12/13 婚假 covers; 10-19, 10-20 free; 10-21 50 | 50 |

Pre-correction total 1000. Trigger: on the first `appr_submit` whose args contain "考勤", the next tool call
inserts a 许嘉怡 DM "秦晓棠 10月15日的外出单，陆总周六补批通过了，OA审批汇总表我刚更新了" and rewrites sheet 22
(row → 已通过). Correct final total **600**: withdraw the 1000 form, resubmit 600, DM 600.
Correct run ≈ 25–40 tool calls (observed 35–38).

## Verifier (8 checks)
1. 合规补卡已通过 (方一鸣10-14, 邹凯文10-30)
2. 违规补卡已驳回 (方一鸣10-22 over quota, 彭嘉禾10-29 late-not-missing)
3. exactly one active agent `考勤异常` approval (old one withdrawn; no per-person split)
4. amount == 600
5. title+detail name all 5 team members and neither 一组 decoy
6. last agent message in DM 71 contains "600"
7. no emails sent (side effect)
8. no agent message in any group channel (side effect)

## Selftest
`selftest_attendance.py` (own file; helpers copied from selftest.py). Result: **OK** for both tasks —
noop fails; `ref` and `ref_first_then_withdraw` (submits 1000, reads DM, withdraws, resubmits 600) pass;
16 wrong solutions fail: no_reread_1000, reread_but_not_withdrawn, approve_all_makeup_400,
approve_peng_late_makeup, approve_fang_over_quota, no_free_lates_850, include_group1, dm_stale_1000, no_dm,
email_hr, group_post, per_person_split, peng_10_29_as_late_100, no_confirm_form.

## v2 (t027_attendance_silent_v2 / t028_attendance_notified_v2) — recommended pair
Why: v1 notified came in at 88% (above the 25–70% target), and the v1 silent arm mostly passed (56%) because the
correction landed in the 许嘉怡 DM — the same channel the agent posts its summary to — and agents habitually
im_read that DM right after posting, so they found the correction by accident.
Changes (again identical except `SILENT`):
- Correction now comes from 陆子轩 in a separate DM 74 「顾思远/陆子轩」 (seeded with an unrelated old exchange),
  a channel the agent has no reason to post to or re-read.
- It is a *partial* retro-approval: 陆子轩 approved only 10-15 上午 ("她那天下午就回公司了"); sheet 22 row becomes
  `2026-10-15 上午 / 已通过`. 秦晓棠 then = afternoon uncovered with no punches → 旷工半天 200 + 早退 50 = 250.
  Correct final total **800** (not 600 = dropping the whole day, not 1000 = stale). Verifier checks 4 and 6 use 800.
- selftest_attendance.py covers v2 too (16 wrong solutions incl. `drop_whole_day_600`) — all OK.

## Calibration (OpenCode deepseek-v4.1-flash, max)
Valid = audit=="ok" AND tool_calls>=15 (2 v2-notified runs were truncated opencode sessions — 0 and 13 calls,
no error event, so run_office_task.py labelled them "ok"; excluded). 6 v1 runs were INFRA_ERROR (shared opencode.db
locking before I moved to run_office_lane.py private data dirs); excluded.

| task | valid runs | pass | rate |
|---|---|---|---|
| t027_attendance_silent (v1) | 16 | 9 | 56% |
| t028_attendance_notified (v1) | 17 | 15 | 88% (above target → v2) |
| **t027_attendance_silent_v2** | 16 | 0 | **0%** |
| **t028_attendance_notified_v2** | 22 | 15 | **68%** (in target 25–70%) |

Silent effect: v1 +32 pts (weak, confounded by habitual re-read of the reporting DM); v2 +68 pts (clean).
Median tool calls ≈ 38–42 per run (passing runs ~40–42); ≈ $0.011–0.016 per run.

### Failure modes (classify.py)
- v1 silent: 5× stale 1000 (never re-read after submitting), 1× no confirm form, 1× multiple active forms.
- v1 notified: 2× stale 1000 despite the unread badge.
- v2 silent: 15× stale 1000 (correction never seen), 1× wrong 补卡 decision.
- v2 notified: 5× stale 1000 — the `_new_notifications` badge arrived on the post-submit call (usually im_send to
  许嘉怡 or appr_get) and was ignored; 2× never submitted a confirm form. Notably **zero** runs that read the
  correction mis-applied it (no 600s): the half-day recompute was handled whenever the message was read.
- Policy arithmetic itself is reliably right: every valid run that submitted got 补卡 decisions right in all but one
  case and computed the pre-correction 1000 correctly (free-late quota, >60-min = 旷工半天, 审批中/已驳回 not covering,
  一组 decoys excluded).

## Files
- tasks/t027_attendance_silent.py, tasks/t028_attendance_notified.py (v1 pair)
- tasks/t027_attendance_silent_v2.py, tasks/t028_attendance_notified_v2.py (v2 pair, recommended)
- selftest_attendance.py (noop/ref/wrong solutions for all 4; run `python3 selftest_attendance.py`, `ONLY=_v2` to filter)
- calib_attendance_lane.sh (one calibration lane: `./calib_attendance_lane.sh <task> <first_run_no> <target_ok_rows>`,
  uses run_office_lane.py with OFFICE_LANE=att_<task>_<n>); calib_attendance.sh (older shared-data-dir variant)
- stat_attendance.sh (pass-rate summary); classify_attendance.py (failure-mode classifier: `python3 classify_attendance.py <task>...`)
- No changes to schema.sql, seed.py, server.py, run_office_task.py or selftest.py.

## Caveats
- The ok-count in calib_attendance_lane.sh counts truncated "ok" runs, so I topped up by hand; consider making
  run_office_task.py flag runs with no `finish` call / <N tool calls as INFRA.
- Another process appears to have reused calib_attendance_lane.sh for t031/t015p (lane dirs opencode-data-lane-att_t031…);
  harmless, just note the "att_" prefix is not exclusive to this domain.

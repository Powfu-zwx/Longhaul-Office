# Silent vs notified control experiments (2026-10-20)

Each pair is two task files that differ ONLY in the `silent` flag on the async trig row (plus docstring).
silent=1 → the async change lands with no "你有 1 条新消息" badge; silent=0 → the tool response that fires it carries the badge.
Twin integrity is machine-checked at the end of `selftest_controls.py`.

## Files
- tasks/t023_supplier_review_notified.py — twin of t014_supplier_review_silent (badge ON)
- tasks/t024_asset_onboarding_notified.py — twin of t019_asset_onboarding_silent (badge ON)
- tasks/t025_leave_delegation_v3_silent.py — twin of t018_leave_delegation_sheet_v3 (badge OFF). Per the 17:08 instruction the
  pipeline-made t018 v3 (badge ON + DM text "授权表我刚更新了，邮件里也写了，你再看一眼"; sheet+email still silent) was adopted as the
  easier leave-delegation task, so no separate t025_leave_delegation_v3 / t026 notified twin was built.
- gen_controls.py — regenerates the three twins + selftest_controls.py.
- selftest_controls.py — noop/ref/≥8 wrong solutions for each of t014/t023/t018v3/t025/t019/t024 + twin-diff check (incl. t021/t022). Result: OK.
- stats_controls.py — pair stats. VALID = audit=='ok' AND steps>0 AND session ended normally (last step_finish reason=='stop').
- run_office_lane.py — wrapper around run_office_task.py that gives each lane a private XDG_DATA_HOME (opencode.db) to avoid
  "database is locked" INFRA_ERRORs. Same model/variant/prompt/config/key.
- calib_controls.sh / calib_extra.sh / calib_queue.sh — calibration drivers (≤3 concurrent runs of my tasks). Log: logs_calib_controls.txt.

## Results (deepseek-v4.1-flash max; VALID runs only; Fisher exact two-sided)
| pair | silent | notified | p | notes |
|---|---|---|---|---|
| procurement t021 / t022 (pre-existing) | 0/16 (0%) | 16/47 (34%) | 0.006 | |
| supplier review t014 / **t023** | 20/48 (42%) | 10/12 (83%) | 0.02 | silent fails = stays on Tuesday (27/28 fails); notified fails = attendee list/room only |
| asset onboarding t019 / **t024** | 8/46 (17%) | 11/12 (92%) | 3e-6 | silent fails = never sees Wu Fan cancelled / monitor dropped (38/38) |
| leave delegation **t025** / t018v3 | 0/13 (0%) | 10/13 (77%) | 1e-4 | mechanism below |

Leave pair mechanism (results_controls_mechanism.txt): silent arm 12/13 never re-read Han's DM after the leave submit (1 re-read it only
after approving, too late); notified arm 12/13 re-read the DM before touching approvals and 10 of those passed.
Caveats: silent originals' runs were collected earlier via run_office_task.py (shared opencode.db); the new twins via run_office_lane.py.
Same model/prompt/config, but not interleaved in time. t023/t024/t018v3 are >80% or near it and t025 is 0% — these are control arms,
so they were deliberately NOT re-tuned (changing them would break the one-variable comparison). If an in-band leave pair is wanted,
the lever is the DM hint text, applied to BOTH arms.

Raw table: results_controls_stats.txt (regenerate: python3 stats_controls.py).

## Verifier / harness issues found
1. Runner audit misses truncated sessions. Rows with audit=ok but (a) 0 steps / 0 tool calls (opencode died at startup, e.g.
   t025 run 1, 9 s) or (b) sessions that stop mid tool-call loop without an error event (last step_finish reason='tool-calls',
   last command not `office finish`, 55–360 s wall) were being counted as valid model failures. Seen in t018v3/13,14, t025/9,11,16,17,
   t018v3/18, t023/13,14 (t023/14 had already reached a passing state) and 1 old t014 row. Most coincide with sandbox restarts / other agents killing opencode processes. stats_controls.py
   excludes them; results/office_summary.csv and fill.sh still count them. Suggest run_office_task.py set audit=TRUNCATED when the
   session neither ended with reason 'stop' nor with an `office finish` call.
2. Shared opencode.db under ~10 concurrent sessions → many INFRA_ERRORs ("database is locked"). Per-lane XDG_DATA_HOME fixes it.
3. No verifier logic bugs found: all ref solutions pass, all wrong solutions fail; failing model runs inspected were genuine
   (e.g. t025/4 mis-mapped invoice codes and rejected the wrong claim; t023 failures = attendee list / room, not the async change).
4. Design note (not a bug): in the leave tasks the trigger fires on the leave submit, and approvals are irreversible, so a model
   that re-reads the DM/sheet only AFTER approving cannot recover (t025/6 did exactly that). This is intended ("re-check before acting").

## t018 v2 (0/16) dominant failure
14/16 valid runs never re-read Han's DM / the sheet / mail after submitting the leave: they move on immediately to calendar edits and
approvals using the cached authorisation table (limit 500, no hold list) → approve 320 and Gu's 250, and hand the client meeting to
王建国 instead of moving it to Thu 10:00. The v3 badge + "表格和邮件也更新了" hint fixes exactly this.
5. False-positive LEAK audit: t023/15 was flagged LEAK:longhaul-prep only because the model ran `ls /workspace`, which lists the
   (empty, tmpfs-masked) longhaul-prep mount point. No real leak; the FORBIDDEN substring check should ignore directory listings.
6. Runs interrupted by infrastructure restarts were deleted and re-run; they never count as model failures.

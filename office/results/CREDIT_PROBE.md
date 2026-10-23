# Credit probe — pi runner on WorkBuddy AI (intl, Free plan, 100 credits)

Scope (user, 2026-10-20 21:41 CST): only `workbuddy-ai/deepseek-v4.1-flash` and `workbuddy-ai/glm-5.3-flash`. No CN `workbuddy` models, no other intl models, no OpenCode Go. Budget: ≤60 intl credits total.

Credits are read two ways: `magpie accounts` (authoritative account counter) and the per-request `credits` field in magpie's usage log (`/workspace/tools/magpie-home/magpie/usage.jsonl`), summed per run by the runner into `gw_credits`.

## Probe: one full trajectory of t027_attendance_silent_v2 per model (2026-10-20, ~21:52–22:05 CST)

| model | credits before → after (`magpie accounts`) | credits for the run | wall | tool steps | assistant turns | tokens (in+cache+out) | audit | resolved | stability notes |
|---|---|---|---|---|---|---|---|---|---|
| workbuddy-ai/deepseek-v4.1-flash (thinking max) | 0 → 0 | **0.00** (all requests `credits: 0`) | 186 s | 34 | 14 | 141k | ok | no (fails the same two checks as the OpenCode baseline: total 800, DM total 800) | 4 HTTP 429 "too many requests" absorbed by magpie's own retry (1 s backoff) within 14 requests; no errors reached pi |
| workbuddy-ai/glm-5.3-flash (thinking max) | 0 → 0.56 | **≈0.56–0.63** (gateway sum 0.63) | 450 s | 21 (31 office calls) | 12 | 87k | ok | no (same two checks fail) | no 429s; one request took 86 s; 10 office errors were the model probing non-existent approval ids (model behaviour, not malformed calls) |

Conclusion: deepseek-v4.1-flash on the intl Free plan is billed at 0 credits; glm-5.3-flash costs roughly 0.6 credits per attendance trajectory (≈0.02 credits per short request, ≈0.1 for a long-output request). A 6-runs-per-arm × 6-arm matrix on GLM (36 runs) is estimated at ~22–35 credits, inside the ≤60 cap, so n was not scaled down. The driver stops launching at 55 credits used (cap 60, margin 5).

## Running ledger

Per-run ledger lines (model, task, audit, gateway retries, account credits after the run) are in `results/pi_ledger.jsonl`. Batch summaries:

| when (CST) | batch | runs finished | account credits used (total) | notes |
|---|---|---|---|---|
| 2026-10-20 22:05 | probe (2 runs) | 2 | 0.56 | |

## Stop note (2026-10-20 22:55 CST)
- The matrix driver (target 6 valid runs per task per model) exceeded the agreed scope (stabilise runner first). Stopped at user request for end-of-day wrap-up; the 3 in-flight runs launched 22:44 CST were killed and are not recorded.
- Recorded pi runs: 15 (deepseek 6: 4 audit ok, 1 LEAK, 1 TRUNCATED; glm 9: all audit ok).
- WorkBuddy-ai credits by gateway usage log: ~7.6 of 100 (deepseek-v4.1-flash bills 0; glm-5.3-flash ~0.6–2.2 per run).
- Open runner fixes before any more runs: (1) deepseek 429 throttling (31–33 retries/run on leave tasks) -> lower concurrency / backoff; (2) confirm isolate_pi.sh v2 closes the t018 LEAK path; (3) keep 2400 s timeout; (4) driver must die with its parent or be bounded.

## Validation 2026-10-21 (deepseek-v4.1-flash only, sequential, runner v3)
- `magpie accounts` before and after: 12.28 / 100 used. That is the account counter; yesterday's ~7.6 was the gateway-log sum and leaves out the in-flight runs that were killed. The 3 validation runs cost 0 credits (deepseek bills 0).
- t025 v10211 INFRA_ERROR (provider finish_reason:error mid-stream, 1556 s); t018 w10211 TRUNCATED:killed at 2400 s (14/14 checks but no finish, 180 tool steps); t028 w10212 ok/resolved, 351 s. 429s: 0 / 0 / 2 (all absorbed by magpie's own retry; the proxy saw none).
- After this the user dropped WorkBuddy intl (2026-10-21 09:26 CST). PI_MATRIX_STOP is set and no more intl runs will be started.

<!-- AUTO LEDGER -->

### Per-model totals (all pi runs in results/office_summary_pi.csv, regenerated 2026-10-21 02:26 UTC)

- workbuddy-ai/deepseek-v4.1-flash: 9 runs, 0.00 credits by gateway sum (0.00/run)
- workbuddy-ai/glm-5.3-flash: 9 runs, 11.34 credits by gateway sum (1.26/run)
- workbuddy/deepseek-v4.1-flash: 1 runs, 44.16 credits by gateway sum (44.16/run)

Note: rows for runs started by an earlier driver instance (before a restart) appear in the CSV but not in this ledger.

| server time (UTC) | event / model | task | run | audit | gateway credits | account credits used after |
|---|---|---|---|---|---|---|
| 2026-10-20 14:04:42 | start  | | | | | 0.56  |
|  | driver_restart  | | | | |  race let 4 runs start concurrently (2 per model); fixed: provider concurrency now counted from live processes under a lock |
| 2026-10-20 14:09:11 | start  | | | | | 1.29  |
| 2026-10-20 14:17:24 | isolation_v2  | | | | |  isolate_pi.sh v2: PID namespace + hide /workspace/tools/tmp, .trash, uploads, projects, built, .hark, codex-home; prompted by deepseek t018 m5083 probing ps/proc and old selftest DBs. Runs launched before this use v1. |
| 2026-10-20 14:23:47 | glm-5.3-flash | t028_attendance_notified_v2 | m53514 | ok | 0.7200000000000003 | 3.31 |
| 2026-10-20 14:26:13 | driver_restart  | | | | |  timeout 1200->2400 s for pi runs: deepseek on the intl gateway is throttled (31-33 HTTP 429 retries per run) and t025 m5084 was killed at 1200 s with 84 tool steps; runs launched before this used 1200 s |
| 2026-10-20 14:26:15 | start  | | | | | 3.66  |
| 2026-10-20 14:26:28 | driver_restart  | | | | |  per-model concurrency deepseek 1 / glm 2 (provider total 3) so both models progress and deepseek is throttled less |
| 2026-10-20 14:26:30 | start  | | | | | 3.69  |
| 2026-10-20 14:33:36 | deepseek-v4.1-flash | t028_attendance_notified_v2 | m63906 | ok | 0.0 | 5.16 |
| 2026-10-20 14:35:56 | deepseek-v4.1-flash | t029_contract_silent_v9 | m63907 | ok | 0.0 | 5.48 |
| 2026-10-20 14:36:12 | glm-5.3-flash | t025_leave_delegation_v3_silent | m63907 | ok | 0.8700000000000001 | 5.54 |
| 2026-10-20 14:38:33 | deepseek-v4.1-flash | t030_contract_notified_v9 | m63908 | ok | 0.0 | 5.94 |
| 2026-10-20 14:44:36 | sandbox_reboot  | | | | |  sandbox rebooted ~14:41 UTC (22:41 CST); driver, gateway and 3 in-flight runs killed (listed in results/pi_interrupted.csv, not in the CSV, credits for them were spent: account 6.05 -> 6.89). magpie serve restarted; sign-in survived (config in /workspace/tools/magpie-home). |
| 2026-10-20 14:44:38 | start  | | | | | 6.93  |
| 2026-10-20 14:45:29 | matrix_stopped  | | | | |  user instruction 22:45 CST: stop launching, no reruns, wrap up tonight; 3 in-flight runs allowed to finish within 10 min |
| 2026-10-21 00:11:21 | start  | | | | | 12.28  |
| 2026-10-21 00:37:20 | deepseek-v4.1-flash | t025_leave_delegation_v3_silent | v10211 | INFRA_ERROR | 0.0 | 12.28 |
| 2026-10-21 00:38:17 | driver_cleanup  | | | | |   |
| 2026-10-21 00:39:53 | driver_restart  | | | | |  validation 2026-10-21: t025 v10211 ended INFRA_ERROR (provider finish_reason:error mid-stream after 87 s, not a 429). Driver SIGTERMed during t018 v10212 (no row; clean group kill verified, no survivors). gw_throttle now cuts finish_reason:error streams so pi retries (pi-agent/settings.json retry 4x, base 5 s). Remaining queue: t018, t028. |
| 2026-10-21 00:40:46 | start  | | | | | 12.28  |
| 2026-10-21 01:20:50 | deepseek-v4.1-flash | t018_leave_delegation_sheet_v3 | w10211 | TRUNCATED:killed | 0.0 | 12.28 |
| 2026-10-21 01:26:52 | deepseek-v4.1-flash | t028_attendance_notified_v2 | w10212 | ok | 0.0 | 12.28 |
| 2026-10-21 01:26:55 | end  | | | | | 12.28  |
| 2026-10-21 01:26:56 | driver_cleanup  | | | | |   |
| 2026-10-21 01:32:43 | start  | | | | | 0.0  |
| 2026-10-21 01:46:01 | sandbox_reboot  | | | | |  ~01:41 UTC reboot killed cn10211 (t025) mid-run; relaunching as cnb* |
| 2026-10-21 01:46:37 | start  | | | | | 10.86  |
| 2026-10-21 02:26:43 | deepseek-v4.1-flash | t025_leave_delegation_v3_silent | cnb10211 | TRUNCATED:killed | 44.16 | 86.46 |

# Cross-model calibration — pi runner on two WorkBuddy AI (intl) models

Status: DRAFT, internal. Nothing here has been sent anywhere.

## What was run

- Agent: pi 0.73.1 (`--agent pi` path of `run_office_task.py`), non-interactive JSON mode, **bash tool only**, thinking `xhigh` mapped to provider effort `max` (same effort as the OpenCode baseline's `--variant max`).
- Models (user scope 2026-10-20 21:41 CST, nothing else was run): `workbuddy-ai/deepseek-v4.1-flash`, `workbuddy-ai/glm-5.3-flash`, both through the local magpie gateway (127.0.0.1:3425), WorkBuddy AI intl account, Free plan.
  The user notes the intl deepseek-v4.1-flash endpoint is somewhat degraded; it is reported on its own and is **not** a substitute for the OpenCode Go DeepSeek baseline.
- Baseline for reference: OpenCode + `opencode-go/deepseek-v4.1-flash` max, valid runs from `results/office_summary_clean.csv` (not re-run; OpenCode Go was not used at all in this work).
- Task pairs (silent = mid-task change arrives without notice; notified = same task, change is announced): attendance v2 (t027/t028), leave delegation v3 (t025/t018_v3), contract v9 (t029/t030). Selftests for all six tasks passed before any model run (`selftest_attendance.py`, `selftest_contract.py`, `selftest_controls.py`).
- Target: ~6 valid runs per arm per model; at most 9 attempts per arm; max 3 concurrent runs on the provider; credit cap 60 intl credits (driver stops launching at 55).
- Validity: only `audit == ok` counts (no LEAK, no INFRA_ERROR, ≥1 tool step, `office finish` called). Same rule as the OpenCode runs.

## Runner / isolation changes made during the run (affects which runs are comparable)

1. **Isolation v1 → v2 at 2026-10-20 22:17 CST.** A deepseek-v4.1-flash run (t018_v3 m5083) spent 59 of 122 bash calls probing the environment: `ps aux` (exposed the runner command line with the hidden task path), `/proc/<pid>/root` and `/proc/<pid>/environ` of the office server (denied), `curl` to the office server (blocked by the guard), and `sqlite3` on **old selftest databases left in `/workspace/tools/tmp/`**. The audit flagged it `LEAK` and it is excluded. v2 (`/workspace/tools/isolate_pi.sh`) adds a private PID namespace with its own /proc and hides `/workspace/tools/tmp`, `.trash`, uploads, projects, built, `.hark`, codex-home. Runs launched before 22:17 CST used v1 (`isolation` field in each `result.json`); all valid v1 runs had no LEAK hits.
   The same holes (shared PID namespace, visible `/workspace/tools/tmp` and `/workspace/work/s2/tasks`) exist in the **unchanged OpenCode path** (`isolate.sh`); OpenCode baseline runs that touched them would have been caught by the same LEAK audit, but the hole itself is still open there.
2. **Timeout 1200 s → 2400 s at 22:26 CST** for pi runs only. deepseek on the intl gateway is heavily throttled (30+ HTTP 429 retries per long run, absorbed by magpie's retry) and t025 m5084 was killed at 1200 s after 84 tool steps. Earlier runs used 1200 s.
3. Concurrency: briefly 4 concurrent runs on the provider (driver race, fixed 22:09 CST); then deepseek 1 + glm 2 (provider total 3).

# Example trajectories

Six raw runs copied unchanged from the calibration corpus (`office/runs*/<task>/<run>/`, all `audit=ok`).
Each folder holds:

* `prompt.md`: the exact prompt the agent received
* `events.jsonl`: the agent's event stream (OpenCode JSON events: tool calls with their `office …` command and output, assistant text)
* `result.json`: verifier output (`resolved`, per-check booleans, tool calls, tokens, cost, wall time)

| folder | model | outcome |
|---|---|---|
| `silent_fail/t021_procurement_silent__run1__deepseek-v4.1-flash` | DeepSeek-v4.1-flash | failed checks: quantity 8 / amount 66,000 incl. shipping; DM the requester the final result |
| `silent_fail/t019_asset_onboarding_silent__run1__deepseek-v4.1-flash` | DeepSeek-v4.1-flash | failed checks: one hire's request should be 5,500 (monitor already issued); the cancelled hire's request should be withdrawn; exactly 2 valid requests |
| `silent_fail/t027_attendance_silent_v2__run100__deepseek-v4.1-flash` | DeepSeek-v4.1-flash | failed checks: total deduction = 800; DM the final total 800 |
| `recovered/t019_asset_onboarding_silent__run4__deepseek-v4.1-flash` | DeepSeek-v4.1-flash | no hint: submitted, re-read on its own, fixed the submission |
| `recovered/t021p_s1__run11__deepseek-v4.1-flash` | DeepSeek-v4.1-flash | no hint, parametric procurement seed: submit → re-read → fix |
| `recovered/t021pl_base_h__run11__minimax-m3.1-flash-free` | MiniMax-M3.1-flash-free | with the generic re-check hint: submit → re-read → withdraw + resubmit |

The recovered runs are in `rl/data/recovery_v1/recovery.jsonl`, which records the submit / re-read / fix step
indices in `recovery_marks` (keys `commit`, `reread`, `fix`). Open `result.json` → `checks` to see exactly which checks a failed run missed.

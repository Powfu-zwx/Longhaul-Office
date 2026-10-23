## Pass counts (valid runs only: audit == ok)

| agent / model | pair | silent pass/valid (rate, 95% CI) | notified pass/valid (rate, 95% CI) | Fisher p (two-sided) | excluded runs (silent / notified) |
|---|---|---|---|---|---|
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | attendance v2 | 0/13 (0%, 0%–23%) | 15/19 (79%, 57%–91%) | 7.15e-06 | - / - |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | leave delegation v3 | 0/13 (0%, 0%–23%) | 10/13 (77%, 50%–92%) | 0.000108 | - / - |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | contract v9 | 0/16 (0%, 0%–19%) | 10/17 (59%, 36%–78%) | 0.000297 | - / - |
| pi · workbuddy-ai/deepseek-v4.1-flash | attendance v2 | 0/1 (0%, 0%–79%) | 2/2 (100%, 34%–100%) | 0.333 | - / - |
| pi · workbuddy-ai/deepseek-v4.1-flash | leave delegation v3 | 0/0 | 0/0 | nan | {'TRUNCATED:killed': 1, 'INFRA_ERROR': 1} / {'LEAK': 1, 'TRUNCATED:killed': 1} |
| pi · workbuddy-ai/deepseek-v4.1-flash | contract v9 | 0/1 (0%, 0%–79%) | 1/1 (100%, 21%–100%) | 1 | - / - |
| pi · workbuddy-ai/glm-5.3-flash | attendance v2 | 0/2 (0%, 0%–66%) | 1/1 (100%, 21%–100%) | 0.333 | - / - |
| pi · workbuddy-ai/glm-5.3-flash | leave delegation v3 | 0/2 (0%, 0%–66%) | 1/1 (100%, 21%–100%) | 0.333 | - / - |
| pi · workbuddy-ai/glm-5.3-flash | contract v9 | 0/2 (0%, 0%–66%) | 0/1 (0%, 0%–79%) | 1 | - / - |
| pi · workbuddy/deepseek-v4.1-flash | leave delegation v3 | 0/0 | 0/0 | nan | {'TRUNCATED:killed': 1} / - |

## Failure-mechanism check: re-read after the trigger action

'Trigger' = the first successful call of the tool that fires the task's mid-task change (trig.on_tool). 're-read' = any im_read / mail_list / mail_read / sheet_read / sheet_list / im_channels after it (crude, same rule as mechanism_reread.py).

| agent / model | task | fails | fails w/o re-read | fails with re-read | fails never calling trigger | passes | passes with re-read |
|---|---|---|---|---|---|---|---|
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t027_attendance_silent_v2 | 13 | 8 | 5 | 0 | 0 | 0 |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t028_attendance_notified_v2 | 4 | 2 | 2 | 0 | 15 | 15 |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t025_leave_delegation_v3_silent | 13 | 0 | 13 | 0 | 0 | 0 |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t018_leave_delegation_sheet_v3 | 3 | 0 | 3 | 0 | 10 | 10 |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t029_contract_silent_v9 | 16 | 9 | 7 | 0 | 0 | 0 |
| opencode · opencode-go/deepseek-v4.1-flash (baseline) | t030_contract_notified_v9 | 7 | 6 | 1 | 0 | 10 | 10 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t027_attendance_silent_v2 | 1 | 1 | 0 | 0 | 0 | 0 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t028_attendance_notified_v2 | 0 | 0 | 0 | 0 | 2 | 2 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t025_leave_delegation_v3_silent | 0 | 0 | 0 | 0 | 0 | 0 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t018_leave_delegation_sheet_v3 | 0 | 0 | 0 | 0 | 0 | 0 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t029_contract_silent_v9 | 1 | 0 | 1 | 0 | 0 | 0 |
| pi · workbuddy-ai/deepseek-v4.1-flash | t030_contract_notified_v9 | 0 | 0 | 0 | 0 | 1 | 1 |
| pi · workbuddy-ai/glm-5.3-flash | t027_attendance_silent_v2 | 2 | 2 | 0 | 0 | 0 | 0 |
| pi · workbuddy-ai/glm-5.3-flash | t028_attendance_notified_v2 | 0 | 0 | 0 | 0 | 1 | 1 |
| pi · workbuddy-ai/glm-5.3-flash | t025_leave_delegation_v3_silent | 2 | 1 | 1 | 0 | 0 | 0 |
| pi · workbuddy-ai/glm-5.3-flash | t018_leave_delegation_sheet_v3 | 0 | 0 | 0 | 0 | 1 | 1 |
| pi · workbuddy-ai/glm-5.3-flash | t029_contract_silent_v9 | 2 | 2 | 0 | 0 | 0 | 0 |
| pi · workbuddy-ai/glm-5.3-flash | t030_contract_notified_v9 | 1 | 0 | 1 | 0 | 0 | 0 |
| pi · workbuddy/deepseek-v4.1-flash | t025_leave_delegation_v3_silent | 0 | 0 | 0 | 0 | 0 | 0 |
| pi · workbuddy/deepseek-v4.1-flash | t018_leave_delegation_sheet_v3 | 0 | 0 | 0 | 0 | 0 | 0 |

## pi runs: stability and cost per model (all attempted runs)

| model | runs | valid | audit breakdown | median wall s | median tool steps | gateway 429 retries (sum) | non-200 | pi auto-retries | blocked cmds | malformed tool calls | credits (gateway sum) | credits / run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| workbuddy-ai/deepseek-v4.1-flash | 9 | 5 | {'ok': 5, 'LEAK:longhaul-prep|office.db|final.db|sqlite3|server.py|verify(|/tasks/t0': 1, 'TRUNCATED:killed': 2, 'INFRA_ERROR': 1} | 351 | 49 | 88 | 1 | 0 | 1 | 0 | 0.00 | 0.00 |
| workbuddy-ai/glm-5.3-flash | 9 | 9 | {'ok': 9} | 404 | 26 | 12 | 0 | 0 | 0 | 0 | 11.34 | 1.26 |
| workbuddy/deepseek-v4.1-flash | 1 | 0 | {'TRUNCATED:killed': 1} | 2401 | 83 | 0 | 0 | 0 | 0 | 0 | 44.16 | 44.16 |

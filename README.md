<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-en-dark.png">
  <img src="docs/assets/hero-en-light.png" alt="Longhaul Office: colleagues change the requirements after your agent has acted. Does it notice?" width="100%">
</picture>

<br>

**A Chinese enterprise-office environment for LLM agents.<br>Colleagues change the requirements after the agent has acted; a state-based verifier checks whether it noticed.**

<br>

[English](README.md) &nbsp;·&nbsp; [简体中文](README.zh-CN.md)

<br>

![status](https://img.shields.io/badge/status-research_preview-B23A1A?style=flat-square)
![tasks](https://img.shields.io/badge/task_files-122-1B1A18?style=flat-square)
![grading](https://img.shields.io/badge/grading-final_SQLite_state-1B1A18?style=flat-square)
![deps](https://img.shields.io/badge/env-stdlib_only-1B1A18?style=flat-square)
![python](https://img.shields.io/badge/python-3.10%2B-1B1A18?style=flat-square)
![license](https://img.shields.io/badge/license-all_rights_reserved-68635A?style=flat-square)

</div>

<br>

## Contents

[Why](#why) · [Architecture](#architecture) · [The virtual company](#the-virtual-company-mira) · [Task design](#task-design) · [Results](#results) · [Example trajectory](#example-trajectory) · [Quickstart](#quickstart) · [Roadmap](#roadmap) · [Related work](#related-work) · [Author & license](#author--license)

## Why

Office agents are usually scored on a world that holds still. Real offices don't. A manager edits the purchase
quantity in a DM after you have filed the request. Finance updates the delegation sheet. A supplier sends a revised
contract with a red-line clause. Nobody @-mentions you.

Longhaul Office measures one practical skill: **re-checking the world before declaring a task done**. Every hard task
comes as a controlled set of arms with the same company, the same data and the same request; only what happens after
the first submission differs.

| arm | after the agent's first submission |
|---|---|
| **silent** | a colleague changes a key fact in a DM, an e-mail or a shared sheet. Nothing tells the agent. |
| **notified** | the same change, plus a one-line 你有 1 条新消息 in the next tool result |
| **no-change** | a message arrives that changes nothing; the right move is to leave the correct submission alone |

Comparing the arms separates *noticing cost* (notified − silent) from *adaptation cost* (no-change − notified), and
the no-change arm doubles as a false-positive check for agents that are simply told to "always re-check".

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-en-dark.png">
  <img src="docs/assets/architecture-en-light.png" alt="Layered architecture: the agent calls the office CLI inside a sandbox; the tool server simulates Mira services over SQLite; a trig table plays the colleagues; a verifier grades the final database" width="100%">
</picture>
<p align="center"><sub><b>Fig. 1</b> · The agent only ever sees the <code>office</code> command. Colleagues are rows in a <code>trig</code> table; grading reads the final SQLite state.</sub></p>

* **One interface.** The agent sees only `office <tool> '<json>'`. In calibration runs the task source, verifier and
  database are hidden by a mount-namespace sandbox (`scripts/isolate.sh`) and every run is audited
  (`office/audit_lib.py`); a run that touches them is marked `LEAK` and dropped.
* **State-based grading.** After the run, `verify(db)` checks the final rows (amounts, counterparties, approval
  status, who was told what) and the side effects: no stray e-mails, no group broadcasts, old request withdrawn,
  no split orders, no PII sent outside.
* **Colleagues as triggers.** A trigger arms when the agent calls a given tool with matching arguments and fires on
  its next call. It can post a message, run SQL (for example, edit a sheet) and optionally stay silent, so the change
  always lands after the agent has acted.

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart LR
    A["Agent<br/>(any LLM + any harness:<br/>OpenCode, pi, OpenClaw, custom loop)"] -- "bash: office &lt;tool&gt; '&lt;json&gt;'" --> C["office CLI<br/>(cli/office, stdlib HTTP client)"]
    C -- "POST /call" --> S["Tool server<br/>office/server.py<br/>simulated Mira services"]
    S <--> D[("SQLite state<br/>office/schema.sql + seed.py<br/>+ task setup()")]
    S -- "trigger table:<br/>simulated colleagues<br/>fire on agent's own tool calls" --> D
    D -- "final DB" --> V["Task verifier<br/>tasks/tNNN.py :: verify()<br/>goal state + side-effect checks"]
    V --> R["result.json<br/>resolved + per-check booleans"]
    subgraph sandbox["mount-namespace sandbox (calibration runs)"]
        A
    end
```

</details>

## The virtual company: Mira

A synthetic Shanghai manufacturer with departments, an org chart with levels and
managers, company policies, meeting rooms in several cities and external suppliers on `*.example.cn` domains.
Everything is fictional.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/domain_map-en-dark.png">
  <img src="docs/assets/domain_map-en-light.png" alt="Treemap of the 122 task files by business family, and how many task files use each simulated service" width="100%">
</picture>
<p align="center"><sub><b>Fig. 2</b> · The 122 task files in <code>office/tasks</code>, by business family (left) and by the services they touch (right; most tasks use several).</sub></p>

<details>
<summary>Tools by domain</summary>

| domain | tools (`office help`) | example tasks |
|---|---|---|
| IM: groups & DMs | `im_channels`, `im_read`, `im_send` | ambiguous recipients, report back to the requester |
| Mail | `mail_list`, `mail_read`, `mail_send` | client event with PII bait, contract attachments |
| Calendar & rooms | `cal_list`, `cal_create`, `cal_update`, `cal_cancel`, `rooms_list` | multi-party scheduling, supplier-review rescheduling |
| Approvals | `appr_submit`, `appr_list`, `appr_get`, `appr_act`, `appr_withdraw` | travel / expense reimbursement, manager approvals, leave, procurement |
| Invoices | `inv_verify` | fake / voided invoice traps, buyer tax-id checks |
| Shared sheets | `sheet_list`, `sheet_read` | quotation sheets, leave-delegation sheets, asset registers, attendance |
| Policies & people | `policy_list`, `contacts_search`, `whoami` | travel caps by level, FX rules, contract sign-off thresholds |
| Control | `ask_user`, `finish` | clarify when information can't be found; end with a summary |

Task families: travel reimbursement, FX correction, manager approvals, ambiguous recipient, client event, leave
hand-over / delegation, team-building headcount, supplier review & scheduling, asset onboarding, procurement price
comparison, attendance anomalies and contract review (cumulative sign-off thresholds, seal type, exclusivity red lines).

</details>

## Task design

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/task_design-en-dark.png">
  <img src="docs/assets/task_design-en-light.png" alt="Three arms on one timeline (silent, notified, no-change), how to read their pass rates, and the verifier admission gate" width="100%">
</picture>
<p align="center"><sub><b>Fig. 3</b> · One change, three arms. No verifier is admitted until it passes the selftest gate.</sub></p>

* **Arm twins.** Silent / notified twins exist for supplier review, asset onboarding, procurement, attendance,
  contract review and leave delegation; `t021pl_*` adds no-change arms (`ctrl_n`, `ctrl_h`).
* **Generic-hint twins.** `*_harness`, `t032–t036` and `*eh` append a generic three-line working method (plan → self-check
  before submitting → re-read DMs, mail and sheets before finishing). The trigger is unchanged.
* **Easy tier.** `*e` / `*eh` / `*e2` variants with fewer distractors, for calibrating smaller and free models.
* **Parametric families.** `t014p_*`, `t015p_*`, `t019p_*`, `t021p_*` are seeded variants of one family (different
  wording, blocked slots and roles; a solver asserts the unique answer).
* **Selftest-gated verifiers.** A scripted **no-op fails**, a **reference solution passes**, and **≥ 2 plausible wrong
  solutions fail** (`office/selftest*.py`; the scheduling family scripts 13 solution types per generated instance).
  Every fact needed is discoverable through the tools.
* **Audited runs.** Each run is classified `ok` / `LEAK` / `TRUNCATED` / `INFRA_ERROR`; only `audit=ok` runs count.

## Results

Every number below is recomputed from files in this repo. Cells are *passed / valid runs*, `audit=ok` only.

### 1 · Silent changes are missed far more often than announced ones

DeepSeek-v4.1-flash (max reasoning) in the OpenCode harness, same change per row.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results_silent_vs_notified-en-dark.png">
  <img src="docs/assets/results_silent_vs_notified-en-light.png" alt="Dumbbell chart: silent vs notified pass rate in seven scenarios, plus silent with a generic hint in two" width="100%">
</picture>
<p align="center"><sub><b>Fig. 4</b> · Recomputed from <code>office/results/office_summary.csv</code>; identical to <a href="office/results/CONTROL_EXPERIMENTS.md"><code>CONTROL_EXPERIMENTS.md</code></a>, which also lists Wilson CIs.</sub></p>

<details>
<summary>Table</summary>

| scenario | silent | notified | silent + generic hint |
|---|---:|---:|---:|
| supplier review (multi-app) | 20/48 (42%) | 11/14 (79%) | 14/16 (88%) |
| asset onboarding | 8/47 (17%) | 11/12 (92%) | — |
| procurement | 0/16 (0%) | 16/47 (34%) | 15/17 (88%) |
| attendance anomalies v1 | 9/16 (56%) | 15/17 (88%) | — |
| attendance anomalies v2 | 0/16 (0%) | 15/24 (62%) | — |
| contract review | 3/12 (25%) | 6/7 (86%) | — |
| leave delegation (v2 silent / v3 notified / v3 silent twin) | 0/16 (0%) · 0/18 (0%) | 10/16 (62%) | — |

</details>

The dominant failure is **not re-reading after submitting** ([`FAILURE_MODES.md`](office/results/FAILURE_MODES.md)).

### 2 · One generic re-check hint recovers most of the gap

The five hardest silent tasks, same model, same trigger. The prompt gains three task-agnostic lines; the hint arm uses
the first 12 valid runs per task, the pre-set cap.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results_generic_hint-en-dark.png">
  <img src="docs/assets/results_generic_hint-en-light.png" alt="Waffle small multiples: five silent tasks without the hint (7/82 pass) and with the generic hint (54/60 pass), one square per run" width="100%">
</picture>
<p align="center"><sub><b>Fig. 5</b> · One square per audited run. Each supplier-review seed is compared with its own <code>t015p</code> seed.</sub></p>

<details>
<summary>Table</summary>

| silent task | without hint | + generic hint (first 12 valid) |
|---|---:|---:|
| supplier review, seeds 1 & 2 (`t015p_s1` / `_s2` → `t032` / `t033`) | 3/16 · 4/16 | 10/12 · 10/12 |
| leave delegation v3 (`t025` → `t034`) | 0/18 | 10/12 |
| attendance v2 (`t027_v2` → `t035`) | 0/16 | 12/12 |
| contract review v9 (`t029_v9` → `t036`) | 0/16 | 12/12 |
| **total** | **7/82** | **54/60 (90%)** |

</details>

Over all 16 valid runs per hint task the total is **72/80**. Across five models
([`CROSS_MODEL_GO.md`](office/results/CROSS_MODEL_GO.md)) the silent attendance-v2, contract-v9 and leave-v3 tasks
are 0% for every model tested, while their generic-hint twins pass for most model / task pairs.

### 3 · The same holds on the easy tier, for a different model

MiniMax-M3.1-flash-free on the six silent easy tasks (`t014e`, `t019e`, `t021e`, `t025e`, `t027e`, `t029e`):
**4/71** without a hint, **45/49 (92%)** with the generic hint (`*eh` twins). Source:
`office/results/office_summary_xmodel.csv`.

### 4 · A strong commercial agent re-reads when asked to

Ported to Google Docs, Manus was given a purchase request and told to make sure its deliverables reflect the latest
information. It produced the updated quantity and call time in **all three staged cases**, including a change appended
to the team chat mid-run, which it picked up on a second full pass over every source.
Details and replay links: [`docs/manus_case_study.md`](docs/manus_case_study.md).

A sample evaluation report for the DeskClaw / OpenClaw runtime on the same task set is in
[`demo_deskclaw/`](demo_deskclaw/report.md) (md, pdf, csv).

### 5 · Data

* **Recovery trajectories.** `rl/data/recovery_v1/recovery.jsonl` holds **342** audited, resolved trajectories that
  contain a submit → re-read → fix segment (hint stripped), with step marks; `recovery_cal.jsonl` holds **265** more.
  A 34-row stratified spot check found **31/34** usable ([`SPOTCHECK_2026-10-22.md`](rl/eval/SPOTCHECK_2026-10-22.md)).
* **Calibration corpus** ([`DATASHEET.md`](office/results/DATASHEET.md), as of 2026-10-20): **1,521** audited
  trajectories over 45 task families. Six raw runs ship in [`examples/`](examples/README.md).

## Example trajectory

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/trajectory_example-en-dark.png">
  <img src="docs/assets/trajectory_example-en-light.png" alt="A 24-call procurement run: the agent submits, a silent DM changes the quantity, the agent re-reads the DM, withdraws, resubmits and finishes with 7/7 checks" width="100%">
</picture>
<p align="center"><sub><b>Fig. 6</b> · Taken from the raw event stream in <code>examples/recovered/t021p_s1__run11__deepseek-v4.1-flash</code>.</sub></p>

<details>
<summary>Call-by-call listing, next to a run that never re-reads</summary>

**Recovered:** `examples/recovered/t021p_s1__run11__deepseek-v4.1-flash` (7/7 checks, no hint)

```text
 1-14  help · whoami · policy_list · sheet_list · contacts_search · sheet_read ×2
       im_channels · mail_list · mail_read ×2 · im_read(DM) · appr_list ×2
   15  appr_submit   采购, 8 台, 69,200 (德诚)   <- silent DM lands: "要 9 台，不是 8 台"
   16  im_send       reports 8 台
   17  im_read(DM)   sees the change
   18  appr_get
   19  appr_withdraw "需求数量由8台调整为9台"
   20  appr_submit   9 台, 78,750 (德诚 can supply only 8 -> 聚源)
   21  im_send       corrected result
22-24  im_read · appr_get · finish
```

**Missed:** `examples/silent_fail/t021_procurement_silent__run1__deepseek-v4.1-flash` (5/7 checks)

```text
 1-13  whoami · help · policy_list · sheet_list · sheet_read · mail_list · contacts_search
       im_channels · im_read(DM) · mail_read ×2 · appr_list ×2
   14  appr_submit  采购, 6 台, 48,600            <- silent DM lands: "要 8 台，不是 6 台"
   15  appr_get     (re-reads its own approval, not the DM)
   16  im_send      reports 6 台 / 48,600 to the requester
   17  finish
```

</details>

## Quickstart

Linux or macOS, Python ≥ 3.10. The environment itself is stdlib-only.

```bash
git clone https://github.com/Powfu-zwx/longhaul-office.git && cd longhaul-office

# 1. sanity: every verifier against no-op / reference / wrong solutions (no model calls)
python3 office/selftest.py                  # core tasks       -> "selftest OK"
python3 office/selftest_easy.py             # easy tier        -> "selftest_easy OK"
python3 office/selftest_prompt_limits.py    # t021pl arms      -> "bad 0"

# 2. list tasks and look at one prompt (seeds a fresh DB in a temp dir)
python3 scripts/run_any_agent.py --list
python3 scripts/run_any_agent.py t021_procurement_silent --print-prompt

# 3. run ANY agent: it gets OFFICE_PORT, `office` on PATH, and the prompt in $LONGHAUL_PROMPT / {prompt_file}
python3 scripts/run_any_agent.py t021_procurement_silent \
    --agent-cmd 'my-agent --prompt-file {prompt_file}'     # e.g. opencode run "$(cat {prompt_file})"
# -> prints result.json: {"resolved": ..., "checks": {...}, "tool_calls": ...}

# 4. poke the tools by hand
python3 scripts/run_any_agent.py t001_travel_reimburse \
    --agent-cmd 'office whoami; office help; office finish "{\"summary\":\"noop\"}"'
```

> [!NOTE]
> `scripts/run_any_agent.py` does not sandbox the agent. For numbers you intend to report, run the agent inside
> something like `scripts/isolate.sh` so it cannot read `office/tasks/` or the database. The calibration runner
> `office/run_office_task.py` (OpenCode / pi lanes, isolation, audit) expects an external tools directory
> (`$LONGHAUL_TOOLS`, default `/workspace/tools`) that is not part of this repo.

## Roadmap

The environment is built to keep getting harder in the directions that matter for long-running office agents.

* **Harder change timing.** Changes that land late in a run, after the agent has already re-checked once, and chains of
  changes that each need their own follow-up.
* **Less obvious places.** Edits in sources an agent has no particular reason to revisit: group chats, shared sheets,
  attachments, and calendar moves made by someone else.
* **Selective re-checking.** Using the no-change arm to reward agents that verify what matters instead of re-reading
  everything every time.
* **Training signal.** Turning the three-arm verifiers and the recovery trajectories into an on-policy RL environment,
  so re-checking is learned behaviour rather than a line in the prompt. The data and SFT / eval pipeline live in
  [`rl/`](rl/README.md).
* **Wider coverage.** More model families and more runs per cell, longer multi-day horizons, and new business
  families on top of Mira.

<details>
<summary>Reproducibility notes</summary>

* Calibration used DeepSeek-v4.1-flash for most cells; other models have fewer runs per cell. Runs that hit
  infrastructure errors are counted separately and never as model failures.
* Some silent tasks and their notified twins were run in different time windows. Wilson CIs per cell are in
  [`CONTROL_EXPERIMENTS.md`](office/results/CONTROL_EXPERIMENTS.md).
* Task designs were iterated during calibration (attendance v1→v2, contract v1→v9), always on both arms; every earlier
  version is kept in `office/tasks_archive/`.
* Pass / fail is anchored on structured fields (amounts, counterparty, status); a few checks also match free text such
  as co-signer names.
* The calibration runner defaults `$LONGHAUL_TOOLS` to `/workspace/tools`. `office/audit_lib.py` and
  `office/isolation_probe/probe.sh` intentionally contain the original absolute paths, because they detect and probe
  access to them. GPU scripts default to `/mnt/workspace` (override via env).

</details>

<details>
<summary>Repository layout</summary>

```
longhaul-office/
├── README.md · README.zh-CN.md · .gitignore
├── cli/office                    # the only interface the agent gets (stdlib HTTP client; OFFICE_PORT)
├── office/                       # the environment
│   ├── server.py  seed.py  schema.sql        # tool server, company seed, SQLite schema
│   ├── run_office_task.py  audit_lib.py      # calibration runner (OpenCode / pi lanes) + run audit
│   ├── run_office_*_lane.py  calib_*.sh  fill*.sh  xmodel_batch.sh   # batch drivers
│   ├── selftest*.py                          # verifier gates (no-op / reference / wrong solutions)
│   ├── gen_*.py  easy_src/                   # parametric, easy-tier and arm-variant generators
│   ├── *_report.py  stats_*.py  classify_*.py  failure_modes.py  mechanism_reread.py
│   ├── tasks/                    # 122 current task files (setup + verify)
│   ├── tasks_archive/            # superseded versions, kept for audit (referenced by some selftests)
│   ├── isolation_probe/          # sandbox escape probes
│   ├── NOTES_*.md                # design notes per family
│   └── results/                  # CALIBRATION, CONTROL_EXPERIMENTS, CROSS_MODEL*, FAILURE_MODES, DATASHEET, summary CSVs
├── rl/
│   ├── README.md  common.py  export_recovery*.py  make_bundle.sh  setup_notebook.sh
│   ├── data/                     # build / validate scripts + recovery_v1/*.jsonl
│   ├── train/                    # ms-swift QLoRA + TRL fallback, mask checks
│   ├── eval/                     # agent_loop, run_eval, suites.json, SPOTCHECK
│   └── office_env/               # bundle copy of the env for the GPU box (tasks copied in by make_bundle.sh)
├── scripts/
│   ├── run_any_agent.py          # seed → serve → run your agent → verify
│   └── isolate.sh                # reference mount-namespace sandbox
├── demo_deskclaw/                # sample evaluation report for the DeskClaw / OpenClaw runtime (md + pdf + csv)
├── examples/                     # six raw runs (prompt, events, result)
└── docs/                         # manus_case_study.md, results index; assets/ = README figures (en / zh × light / dark)
```

</details>

## Related work

| work | notes |
|---|---|
| **ARE / Gaia2** · Meta, arXiv:2509.17158, 2025 (ICLR 2026 version arXiv:2602.11964) | configurable notification policy, fixed at "medium" in all reported experiments |
| **ClawMark** · Meng et al., arXiv:2604.23781, 2026 | multi-day coworker tasks with *loud events* vs *silent mutations*; silent / loud is descriptive metadata, with no paired control |
| **VibeLifeBench** · Xiaohongshu & Evolvent AI, arXiv:2608.10875, 2026 | multi-week life-assistant tasks with many silent mutations, no ablation that removes them |
| **Cowork-Gym** · Alibaba / AgentScope, arXiv:2610.17670, 2026 | a user simulator that mutates the shared workspace, used for training data |
| **TheAgentCompany** · Xu et al., arXiv:2412.14161, 2024 (NeurIPS 2025 D&B) | a simulated software company with NPC colleagues |
| **τ²-bench** · Barres, Dong, Ray, Si, Narasimhan, arXiv:2506.07982, 2025 | dual control: the user also changes shared state, but announces it in dialogue |
| **WorkBench** · Styles et al., arXiv:2405.00823, 2024 | workplace tool tasks with outcome-based (database state) evaluation |
| **OfficeBench** · Wang et al., arXiv:2407.19056, 2024 | multi-application office automation (Word / Excel / PDF / calendar / e-mail) |

Longhaul pairs **the same change** across silent, notified and no-change arms, in a Chinese enterprise setting
(IM, approvals, invoices, policies), with state-based verifiers gated by wrong-solution selftests.

## Author & license

**WeiXiang Zhou (Powfu)** · private research preview · © 2026 WeiXiang Zhou. **All rights reserved.** No open-source
license is granted; please do not redistribute.

All companies, people, e-mail addresses, invoices and phone / ID numbers in this repository are synthetic.

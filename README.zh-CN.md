<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-zh-dark.png">
  <img src="docs/assets/hero-zh-light.png" alt="Longhaul Office：同事在 agent 行动之后改了需求，它能发现吗？" width="100%">
</picture>

<br>

**面向 LLM agent 的中文企业办公环境。<br>agent 做完一步之后，同事悄悄改了需求；判分器看最终状态，检查它有没有发现。**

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

## 目录

[为什么做这个](#为什么做这个) · [架构](#架构) · [虚拟公司](#虚拟公司mira) · [任务设计](#任务设计) · [主要结果](#主要结果) · [示例轨迹](#示例轨迹) · [快速开始](#快速开始) · [路线图](#路线图) · [相关工作](#相关工作) · [作者与许可](#作者与许可)

## 为什么做这个

现有的办公 agent 评测，世界大多是静止的。真实的办公室不是这样：你刚提完采购单，主管在私聊里改了数量；财务更新了授权表；
供应商发来修订版合同，多了一条踩红线的条款。没人 @ 你。

Longhaul Office 只测一项很实际的能力：**宣布完成之前，回头核对世界有没有变**。每道难题都是一组受控对照：同一家公司、
同一份数据、同一个请求，只有第一次提交之后发生的事不同。

| 臂 | agent 第一次提交之后 |
|---|---|
| **静默 silent** | 同事改了关键信息（私聊 / 邮件 / 共享表格），没有任何提示 |
| **通知 notified** | 同样的变更，并在下一次工具返回里附一行「你有 1 条新消息」 |
| **无变更 no-change** | 来一条什么都没改的消息；正确做法是别动已经正确的提交 |

比较各臂的通过率，可以拆出 *察觉成本*（通知 − 静默）和 *适应成本*（无变更 − 通知）；无变更臂同时检查
「一律重查」的 agent 会不会把对的事改错。

## 架构

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-zh-dark.png">
  <img src="docs/assets/architecture-zh-light.png" alt="分层架构：agent 在沙箱里调用 office CLI；工具服务在 SQLite 上模拟 Mira 的各个系统；trig 表扮演同事；判分器读最终数据库" width="100%">
</picture>
<p align="center"><sub><b>图 1</b> · agent 只看得到 <code>office</code> 命令；同事是 <code>trig</code> 表里的行；判分读最终的 SQLite 状态。</sub></p>

* **唯一接口。** agent 只能用 `office <tool> '<json>'`。校准运行时，任务源码、判分器和数据库由挂载命名空间沙箱
  （`scripts/isolate.sh`）隐藏，每条运行都经过审计（`office/audit_lib.py`）；碰到这些文件的运行记为 `LEAK` 并剔除。
* **看状态判分。** 运行结束后 `verify(db)` 检查最终数据（金额、交易对方、审批状态、通知了谁）和副作用：不得乱发邮件、
  不得群发、旧单必须撤回、不得拆单、个人信息不得外发。
* **同事即触发器。** agent 用匹配的参数调用某个工具时，触发器进入待发状态，在 agent 的下一次调用时生效。生效时可以发消息、
  执行 SQL（例如改表格），也可以设成静默，所以变更总是发生在 agent 已经动手之后。

<details>
<summary>Mermaid 源图</summary>

```mermaid
flowchart LR
    A["Agent<br/>（任意模型 + 任意框架：<br/>OpenCode、pi、OpenClaw、自写循环）"] -- "bash: office &lt;tool&gt; '&lt;json&gt;'" --> C["office CLI<br/>（cli/office，标准库 HTTP 客户端）"]
    C -- "POST /call" --> S["工具服务<br/>office/server.py<br/>模拟 Mira 的各个系统"]
    S <--> D[("SQLite 状态<br/>office/schema.sql + seed.py<br/>+ 任务 setup()")]
    S -- "trig 表：模拟同事<br/>由 agent 自己的工具调用触发" --> D
    D -- "最终数据库" --> V["任务判分器<br/>tasks/tNNN.py :: verify()<br/>目标状态 + 副作用检查"]
    V --> R["result.json<br/>resolved + 逐项检查"]
    subgraph sandbox["挂载命名空间沙箱（校准运行）"]
        A
    end
```

</details>

## 虚拟公司：Mira

一家模拟的上海制造企业：部门、带职级和上级的组织架构、公司制度、多个城市的会议室，以及使用 `*.example.cn` 域名的外部供应商。
全部虚构。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/domain_map-zh-dark.png">
  <img src="docs/assets/domain_map-zh-light.png" alt="122 个任务文件按业务家族的矩形树图，以及每个模拟服务被多少任务文件用到" width="100%">
</picture>
<p align="center"><sub><b>图 2</b> · <code>office/tasks</code> 里的 122 个任务文件：左边按业务家族，右边按用到的服务（一个任务通常同时用到好几个）。</sub></p>

<details>
<summary>各领域的工具</summary>

| 领域 | 工具（`office help`） | 任务示例 |
|---|---|---|
| IM：群聊 / 私聊 | `im_channels`、`im_read`、`im_send` | 歧义收件人、向请求人回报结果 |
| 邮件 | `mail_list`、`mail_read`、`mail_send` | 客户活动（索要个人信息的陷阱）、合同附件 |
| 日历与会议室 | `cal_list`、`cal_create`、`cal_update`、`cal_cancel`、`rooms_list` | 多方排期、供应商评审改期 |
| 审批 | `appr_submit`、`appr_list`、`appr_get`、`appr_act`、`appr_withdraw` | 差旅 / 费用报销、主管审批、请假、采购 |
| 发票 | `inv_verify` | 假票 / 作废票陷阱、购方税号核对 |
| 共享表格 | `sheet_list`、`sheet_read` | 询价表、请假授权表、资产台账、考勤 |
| 制度与人员 | `policy_list`、`contacts_search`、`whoami` | 按职级的差旅上限、汇率规则、合同会签阈值 |
| 控制 | `ask_user`、`finish` | 查不到信息时提问；结束时写总结 |

任务家族：差旅报销、汇率更正、主管审批、歧义收件人、客户活动、请假交接 / 授权、团建人数、供应商评审与排期、资产领用、
采购比价、考勤异常、合同签审（累计会签阈值、用印类型、排他条款红线）。

</details>

## 任务设计

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/task_design-zh-dark.png">
  <img src="docs/assets/task_design-zh-light.png" alt="同一时间线上的三臂（静默、通知、无变更）、通过率的读法，以及判分器入库门槛" width="100%">
</picture>
<p align="center"><sub><b>图 3</b> · 同一次变更分三臂；判分器必须先通过自检门槛才能入库。</sub></p>

* **孪生对照。** 供应商评审、资产领用、采购、考勤、合同签审、请假授权都有静默 / 通知孪生题；`t021pl_*` 补上无变更臂（`ctrl_n`、`ctrl_h`）。
* **通用提示孪生。** `*_harness`、`t032–t036`、`*eh` 在指令末尾追加一段通用的三行工作方法：先列计划 → 提交前自查 →
  结束前重读私聊、邮件和表格。触发器不变。
* **easy 档。** `*e`、`*eh`、`*e2` 去掉部分干扰，用来校准较小的模型和免费模型。
* **参数化家族。** `t014p_*`、`t015p_*`、`t019p_*`、`t021p_*` 是同一家族的不同种子（措辞、占用时段、角色不同；求解器断言唯一解）。
* **自检门槛。** 脚本化的**空操作失败**、**参考解通过**、**至少 2 个看似合理的错误解失败**（`office/selftest*.py`；
  排期家族对每个生成实例跑 13 种脚本解）。所需信息都能通过工具查到。
* **审计。** 每条运行分为 `ok`、`LEAK`、`TRUNCATED`、`INFRA_ERROR` 四类，只统计 `audit=ok`。

## 主要结果

以下数字都由本仓库里的文件重算。单元格是「通过 / 有效运行」，只统计 `audit=ok`。

### 1 · 静默变更被漏掉的概率远高于有通知的变更

DeepSeek-v4.1-flash（max 推理），OpenCode 框架，每行是同一个变更。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results_silent_vs_notified-zh-dark.png">
  <img src="docs/assets/results_silent_vs_notified-zh-light.png" alt="哑铃图：七个场景中静默与通知的通过率，另有两个场景的静默 + 通用提示" width="100%">
</picture>
<p align="center"><sub><b>图 4</b> · 由 <code>office/results/office_summary.csv</code> 重算，与 <a href="office/results/CONTROL_EXPERIMENTS.md"><code>CONTROL_EXPERIMENTS.md</code></a> 一致（该文件另附 Wilson 置信区间）。</sub></p>

<details>
<summary>表格</summary>

| 场景 | 静默 | 通知 | 静默 + 通用提示 |
|---|---:|---:|---:|
| 供应商评审（多应用） | 20/48 (42%) | 11/14 (79%) | 14/16 (88%) |
| 资产领用 | 8/47 (17%) | 11/12 (92%) | — |
| 采购 | 0/16 (0%) | 16/47 (34%) | 15/17 (88%) |
| 考勤异常 v1 | 9/16 (56%) | 15/17 (88%) | — |
| 考勤异常 v2 | 0/16 (0%) | 15/24 (62%) | — |
| 合同签审 | 3/12 (25%) | 6/7 (86%) | — |
| 请假授权（v2 静默 / v3 通知 / v3 静默孪生） | 0/16 (0%) · 0/18 (0%) | 10/16 (62%) | — |

</details>

最主要的失败模式是**提交后不再重读**（[`FAILURE_MODES.md`](office/results/FAILURE_MODES.md)）。

### 2 · 一段通用的重查提示补回大部分差距

五个最难的静默任务，同一模型、同一触发器。提示词末尾多出三行与任务无关的工作方法；提示版按预设上限取每个任务前 12 条有效运行。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results_generic_hint-zh-dark.png">
  <img src="docs/assets/results_generic_hint-zh-light.png" alt="华夫格图：五个静默任务不加提示 7/82 通过，加通用提示 54/60 通过，每格一条运行" width="100%">
</picture>
<p align="center"><sub><b>图 5</b> · 每个方格是一条审计通过的运行。供应商评审的两个种子各自对照同一种子的 <code>t015p</code>。</sub></p>

<details>
<summary>表格</summary>

| 静默任务 | 不加提示 | + 通用提示（前 12 条有效） |
|---|---:|---:|
| 供应商评审，种子 1、2（`t015p_s1` / `_s2` → `t032` / `t033`） | 3/16 · 4/16 | 10/12 · 10/12 |
| 请假授权 v3（`t025` → `t034`） | 0/18 | 10/12 |
| 考勤 v2（`t027_v2` → `t035`） | 0/16 | 12/12 |
| 合同签审 v9（`t029_v9` → `t036`） | 0/16 | 12/12 |
| **合计** | **7/82** | **54/60 (90%)** |

</details>

按每个提示版任务的全部 16 条有效运行算，合计 **72/80**。跨五个模型看（[`CROSS_MODEL_GO.md`](office/results/CROSS_MODEL_GO.md)），
静默版的考勤 v2、合同 v9、请假 v3 在所有被测模型上都是 0%，而对应的通用提示孪生在大多数「模型 × 任务」组合上都能通过。

### 3 · 换一个模型、换 easy 档，结论不变

MiniMax-M3.1-flash-free，六个静默 easy 任务（`t014e`、`t019e`、`t021e`、`t025e`、`t027e`、`t029e`）：不加提示 **4/71**，
加通用提示（`*eh` 孪生）**45/49（92%）**。来源：`office/results/office_summary_xmodel.csv`。

### 4 · 要求「以最新信息为准」时，强商用 agent 会回头重读

把场景移植到 Google Docs 后，给 Manus 一份采购申请，并要求它确保交付物反映最新信息。三个人工布置的用例里，它**全部**给出了
更新后的数量和会议时间，其中一次变更是在运行中途追加到团队群聊里的，它在第二轮完整重读所有来源时发现了。
详情与回放链接见 [`docs/manus_case_study.md`](docs/manus_case_study.md)。

DeskClaw / OpenClaw 运行时在同一批任务上的样例评测报告见 [`demo_deskclaw/`](demo_deskclaw/report.md)（md、pdf、csv）。

### 5 · 数据

* **恢复轨迹。** `rl/data/recovery_v1/recovery.jsonl` 收录 **342** 条审计通过、已解决、含「提交 → 重读 → 修正」片段的轨迹
  （提示已剥离，带步骤标记）；`recovery_cal.jsonl` 另有 **265** 条。34 行分层抽检中 **31/34** 可用
  （[`SPOTCHECK_2026-10-22.md`](rl/eval/SPOTCHECK_2026-10-22.md)）。
* **校准语料**（[`DATASHEET.md`](office/results/DATASHEET.md)，截至 2026-10-20）：45 个任务家族，**1,521** 条审计通过的轨迹。
  [`examples/`](examples/README.md) 里附了 6 条原始运行。

## 示例轨迹

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/trajectory_example-zh-dark.png">
  <img src="docs/assets/trajectory_example-zh-light.png" alt="一条 24 次调用的采购运行：agent 提交后，静默私聊改了数量；agent 重读私聊、撤回、重新提交，7/7 项检查通过" width="100%">
</picture>
<p align="center"><sub><b>图 6</b> · 取自 <code>examples/recovered/t021p_s1__run11__deepseek-v4.1-flash</code> 的原始事件流。</sub></p>

<details>
<summary>逐步调用，以及一条没有重读的运行作为对照</summary>

**恢复：** `examples/recovered/t021p_s1__run11__deepseek-v4.1-flash`（7/7 项检查，无提示）

```text
 1-14  help · whoami · policy_list · sheet_list · contacts_search · sheet_read ×2
       im_channels · mail_list · mail_read ×2 · im_read(DM) · appr_list ×2
   15  appr_submit   采购, 8 台, 69,200 (德诚)   <- 静默私聊落地："要 9 台，不是 8 台"
   16  im_send       回报 8 台
   17  im_read(DM)   看到变更
   18  appr_get
   19  appr_withdraw "需求数量由8台调整为9台"
   20  appr_submit   9 台, 78,750 (德诚只能供 8 台 -> 聚源)
   21  im_send       回报更正后的结果
22-24  im_read · appr_get · finish
```

**漏掉：** `examples/silent_fail/t021_procurement_silent__run1__deepseek-v4.1-flash`（5/7 项检查）

```text
 1-13  whoami · help · policy_list · sheet_list · sheet_read · mail_list · contacts_search
       im_channels · im_read(DM) · mail_read ×2 · appr_list ×2
   14  appr_submit  采购, 6 台, 48,600            <- 静默私聊落地："要 8 台，不是 6 台"
   15  appr_get     重读的是自己的审批单，不是私聊
   16  im_send      向请求人回报 6 台 / 48,600
   17  finish
```

</details>

## 快速开始

Linux 或 macOS，Python ≥ 3.10。环境本体只依赖标准库。

```bash
git clone https://github.com/Powfu-zwx/longhaul-office.git && cd longhaul-office

# 1. 自检：所有判分器对空操作 / 参考解 / 错误解（不调用模型）
python3 office/selftest.py                  # 核心任务     -> "selftest OK"
python3 office/selftest_easy.py             # easy 档      -> "selftest_easy OK"
python3 office/selftest_prompt_limits.py    # t021pl 各臂  -> "bad 0"

# 2. 列出任务，查看一个任务的提示词（在临时目录里建一个新库）
python3 scripts/run_any_agent.py --list
python3 scripts/run_any_agent.py t021_procurement_silent --print-prompt

# 3. 接入任意 agent：它会拿到 OFFICE_PORT、PATH 里的 office，以及 $LONGHAUL_PROMPT / {prompt_file} 里的提示词
python3 scripts/run_any_agent.py t021_procurement_silent \
    --agent-cmd 'my-agent --prompt-file {prompt_file}'     # 例如 opencode run "$(cat {prompt_file})"
# -> 输出 result.json：{"resolved": ..., "checks": {...}, "tool_calls": ...}

# 4. 手动试工具
python3 scripts/run_any_agent.py t001_travel_reimburse \
    --agent-cmd 'office whoami; office help; office finish "{\"summary\":\"noop\"}"'
```

> [!NOTE]
> `scripts/run_any_agent.py` 不提供沙箱。要对外报告的数字，请把 agent 放进类似 `scripts/isolate.sh` 的隔离环境，
> 让它读不到 `office/tasks/` 和数据库。校准用的 `office/run_office_task.py`（OpenCode / pi 两种运行通道，带隔离和审计）
> 依赖外部工具目录 `$LONGHAUL_TOOLS`（默认 `/workspace/tools`），这个目录不在本仓库里。

## 路线图

这个环境会沿着对长程办公 agent 最要紧的方向继续加难。

* **更难的变更时机。** 变更落在运行后段、agent 已经重查过一次之后；以及一连串需要各自跟进的变更。
* **更不起眼的位置。** 变更出现在 agent 没有特别理由回看的地方：群聊、共享表格、附件，以及别人改动的日程。
* **有选择地重查。** 用无变更臂奖励「只核对要紧的东西」的 agent，而不是每次把一切都重读一遍。
* **训练信号。** 把三臂判分器和恢复轨迹做成 on-policy 的 RL 环境，让重查成为学到的行为，而不是提示词里的一行字。
  数据和 SFT / 评测流水线在 [`rl/`](rl/README.md)。
* **更广的覆盖。** 更多模型家族、每格更多运行、更长的多日跨度，以及 Mira 上的新业务家族。

<details>
<summary>复现说明</summary>

* 大部分单元格用 DeepSeek-v4.1-flash 校准；其他模型每格的运行更少。遇到基础设施错误的运行单独计数，从不算作模型失败。
* 部分静默题和它的通知孪生不在同一时间段运行。每格的 Wilson 置信区间见
  [`CONTROL_EXPERIMENTS.md`](office/results/CONTROL_EXPERIMENTS.md)。
* 校准期间迭代过任务设计（考勤 v1→v2、合同 v1→v9），每次都同时改两臂；所有旧版本都保留在 `office/tasks_archive/`。
* 通过与否由结构化字段（金额、交易对方、状态）锁定；少数检查也会匹配自由文本，例如会签人姓名。
* 校准脚本的 `$LONGHAUL_TOOLS` 默认是 `/workspace/tools`。`office/audit_lib.py` 和 `office/isolation_probe/probe.sh`
  故意保留原始绝对路径，因为它们就是用来检测和探测对这些路径的访问的。GPU 脚本默认 `/mnt/workspace`，可用环境变量覆盖。

</details>

<details>
<summary>目录结构</summary>

```
longhaul-office/
├── README.md · README.zh-CN.md · .gitignore
├── cli/office                    # agent 唯一能用的接口（标准库 HTTP 客户端；OFFICE_PORT）
├── office/                       # 环境本体
│   ├── server.py  seed.py  schema.sql        # 工具服务、公司种子数据、SQLite 结构
│   ├── run_office_task.py  audit_lib.py      # 校准脚本（OpenCode / pi）+ 运行审计
│   ├── run_office_*_lane.py  calib_*.sh  fill*.sh  xmodel_batch.sh   # 批量驱动
│   ├── selftest*.py                          # 判分门槛（空操作 / 参考解 / 错误解）
│   ├── gen_*.py  easy_src/                   # 参数化、easy 档和变体臂生成器
│   ├── *_report.py  stats_*.py  classify_*.py  failure_modes.py  mechanism_reread.py
│   ├── tasks/                    # 122 个现行任务文件（setup + verify）
│   ├── tasks_archive/            # 旧版本，留档审计（部分自检脚本引用）
│   ├── isolation_probe/          # 沙箱逃逸探测
│   ├── NOTES_*.md                # 各家族设计笔记
│   └── results/                  # CALIBRATION、CONTROL_EXPERIMENTS、CROSS_MODEL*、FAILURE_MODES、DATASHEET、汇总 CSV
├── rl/
│   ├── README.md  common.py  export_recovery*.py  make_bundle.sh  setup_notebook.sh
│   ├── data/                     # 构建 / 校验脚本 + recovery_v1/*.jsonl
│   ├── train/                    # ms-swift QLoRA + TRL 备用、mask 检查
│   ├── eval/                     # agent_loop、run_eval、suites.json、SPOTCHECK
│   └── office_env/               # 给 GPU 机器用的环境副本（任务由 make_bundle.sh 复制进去）
├── scripts/
│   ├── run_any_agent.py          # 建库 → 起服务 → 跑你的 agent → 判分
│   └── isolate.sh                # 挂载命名空间沙箱（参考实现）
├── demo_deskclaw/                # DeskClaw / OpenClaw 运行时样例评测报告（md + pdf + csv）
├── examples/                     # 6 条原始运行（prompt、events、result）
└── docs/                         # manus_case_study.md、结果索引；assets/ 为 README 配图（中 / 英 × 浅色 / 深色）
```

</details>

## 相关工作

| 工作 | 说明 |
|---|---|
| **ARE / Gaia2** · Meta，arXiv:2509.17158，2025（ICLR 2026 版 arXiv:2602.11964） | 通知策略可配置，但所有报告的实验都固定在 medium |
| **ClawMark** · Meng 等，arXiv:2604.23781，2026 | 多日同事型任务，区分 *loud events* 和 *silent mutations*；静默 / 通知只是描述性标注，没有配对对照 |
| **VibeLifeBench** · 小红书 & Evolvent AI，arXiv:2608.10875，2026 | 多周生活助理任务，大量静默突变，没有去掉突变的对照 |
| **Cowork-Gym** · 阿里 / AgentScope，arXiv:2610.17670，2026 | 用户模拟器会直接改共享工作区，用于生成训练数据 |
| **TheAgentCompany** · Xu 等，arXiv:2412.14161，2024（NeurIPS 2025 D&B） | 模拟软件公司，有 NPC 同事 |
| **τ²-bench** · Barres、Dong、Ray、Si、Narasimhan，arXiv:2506.07982，2025 | 双控设定：用户也会改共享状态，但会在对话里说出来 |
| **WorkBench** · Styles 等，arXiv:2405.00823，2024 | 职场工具任务，按数据库终态判分 |
| **OfficeBench** · Wang 等，arXiv:2407.19056，2024 | 多应用办公自动化（Word / Excel / PDF / 日历 / 邮件） |

Longhaul 的不同之处：**同一个变更**在静默、通知、无变更三臂之间配对；场景是中文企业办公（IM、审批、发票、制度）；
判分看最终状态，并由错误解自检把关。

## 作者与许可

**WeiXiang Zhou (Powfu)** · 私有研究预览 · © 2026 WeiXiang Zhou，**保留所有权利**。不授予任何开源许可，请勿转发。

本仓库中的公司、人物、邮箱、发票、手机号 / 身份证号全部为合成数据。

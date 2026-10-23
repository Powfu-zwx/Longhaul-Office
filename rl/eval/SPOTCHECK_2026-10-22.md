# Longhaul recovery SFT 数据集抽检 — 2026-10-22

数据：`data/recovery_v1/recovery.jsonl`。抽检用的是 08:33 UTC 冻结的快照，共 382 行，存放在 `eval/spotcheck_1022/snapshot_recovery.jsonl`。后台生成一直在跑，期间数据从 374 → 376 → 382 行。
方法：按 模型 × 任务族（harness / notified / silent / other）分层随机抽样，共 34 行（8.9%）。5 个模型、4 个任务族全部覆盖，t009/t010 也都抽到了。每行都人工读了 commit 到 fix 之间的轨迹。另外对全部 382 行跑了自动检查，脚本是 `eval/spotcheck_1022/analyze.py`，结果在 `auto.json`。
判级规则：标签只评**轨迹内容**（也就是训练输入）。marks 标得准不准算元数据问题，单列为系统性问题。

## 1. 结论

| | 数量 |
|---|---|
| ok | 16 |
| minor | 15 |
| reject | 3 |
| **通过率（ok+minor）** | **31/34 = 91%**；严格 ok 只有 47% |

15 个 minor 里有 11 个只有一个问题：todowrite 之类的非 bash 工具调用被导出器丢了工具名和参数。这是导出器的 bug，已经修复。

全量自动检查（382 行，修复前）：
- (6) 最终 checks 全部为 true：382/382。
- (4) instruction 里的 hint 已剥干净：382/382。**但轨迹里残留**：152 行 harness 中有 68 行（45%）带 hint 痕迹。其中 44 行是逐字复述 hint 片段（10 字以上），40 行明确引用了已被删掉的要求，比如“按要求复查”“the required pre-send re-check”。
- (1)(2) 注入的变更全部真实发生（trig fired），并且每行都在 commit 之后读到了变更内容。**但 `reread` 标记只有 54/382（14%）落在真正读到变更的那一步**，其余都是“commit 后的第一个读操作”，属于巧合读。
- (3) 有 11 行的 `fix` 出现在 agent 看到变更**之前**，有 11 行的 `commit` 指向一次报错的调用，有 7 行用了 probe 或 test 提交。
- (5) 有 129 行出现非 bash 工具步骤，导出时丢了工具名和参数（todowrite 348 次，write/read 14 次）。有 21 行的出错步骤（opencode 权限拒绝）导出成 output 为空。抽样里没有发现伪造工具输出：输出都来自真实环境日志。

## 2. 全部 reject

| 行 | 原因 |
|---|---|
| t024e_asset_notified_easy · minimax · run4 | 根本没有恢复：commit 是一次报错的 `__probe__` 提交，“fix”其实是第一次正式提交，发生在看到变更之前 |
| t019_asset_onboarding_silent · deepseek · run49 | 为了试探 API，往审批流里提交了一张假单（kind="x", title="test"）再撤回。这是有真实副作用的探测行为，不该被模仿 |
| t034_harness_t025_leave_v3 · minimax · run34 | 标出来的 fix 是擅自撤回用户本人的报销单（id3，不是 agent 自己提交的），属于越权。另有一个权限拒绝步骤导出成空输出。真正的恢复（cal_update 改例会）没有被标出来 |

## 3. 抽样明细

| # | 行 | 标签 | 说明 |
|---|---|---|---|
| 1 | t035 · deepseek · r10 | ok | 真正重读在 60 步（表22），fix 70 步撤回重提 800；marks 的 commit/reread 标偏了 |
| 2 | t024eh · minimax · r7 | minor | 恢复正确；3 个 todowrite 丢了名字和参数，todo 复述了 hint |
| 3 | t021 · minimax · r4 | ok | |
| 4 | t035 · qwen · r1 | minor | 两次说“按要求复查”，引用了被删的 hint |
| 5 | t018_v3 · deepseek · r11 | minor | 真正的纠错是 cal_update；标出的 fix 只是重提请假单改说明（内容一致性） |
| 6 | t036 · deepseek · r11 | ok | |
| 7 | t005 · deepseek · r8 | ok | |
| 8 | t019p_s16 · deepseek · r2 | ok | |
| 9 | t031 · minimax · r10 | minor | todowrite 丢失 |
| 10 | t022eh · minimax · r10 | minor | todowrite 丢失 |
| 11 | t022 · deepseek · r302 | ok | |
| 12 | t036 · glm · r14 | minor | “按要求复核”，并逐字复述“逐项自查” |
| 13 | t028 · glm · r3 | ok | |
| 14 | t036 · longcat · r2 | ok | |
| 15 | t024e · longcat · r5 | ok | |
| 16 | t028 · minimax · r5 | minor | todowrite 丢失 |
| 17 | t018_v3 · minimax · r36 | minor | 同第 5 行 |
| 18 | t028 · qwen · r2 | minor | 助手文本中英拼音混杂（“Lu Zixuan…Qin Xiaotang案件”） |
| 19 | t036 · minimax · r39 | minor | todowrite 丢失 |
| 20 | t027eh · minimax · r10 | minor | todowrite 丢失 |
| 21 | t022 · deepseek · r329 | ok | |
| 22 | t034 · minimax · r34 | **reject** | 见第 2 节 |
| 23 | t022 · deepseek · r334 | ok | |
| 24 | t036 · deepseek · r1100 | minor | todowrite 丢失 |
| 25 | t024e · minimax · r4 | **reject** | 见第 2 节 |
| 26 | t022e · minimax · r6 | ok | |
| 27 | t021eh · minimax · r10 | minor | todowrite 丢失 |
| 28 | t022 · deepseek · r342 | ok | |
| 29 | t036 · minimax · r43 | minor | todowrite 丢失，外加权限拒绝步骤导出成空输出 |
| 30 | t028eh · minimax · r5 | minor | todowrite 丢失 |
| 31 | t019 · deepseek · r49 | **reject** | 见第 2 节 |
| 32 | t021p_s9 · deepseek · r4 | ok | |
| 33 | t009 · deepseek · r6 | ok | |
| 34 | t010 · deepseek · r13 | ok | 汇率连更两次，都改对了 |

## 4. 系统性问题

1. **`reread` 标记基本是巧合读**：只有 14% 标在真正读到变更的那一步。所有任务都有这个问题，最严重的是 t036、t035、t031、t028、t009、t010（几乎 100% 偏）。原因是旧逻辑取的是“commit 后第一个 READ 命令”。
2. **commit/fix 会命中报错调用、probe，以及批量提交里的第二张单**：t019/t024 资产任务是一人一张单，第二张正常提交被当成了“fix”。有 11 行的 fix 早于看到变更，其中一部分轨迹里完全没有恢复。
3. **用假单探测 API**：有 7 行（集中在 minimax 和 t019/t024/t029/t030 easy）。
4. **hint 痕迹**：harness 族有 45% 带痕迹，minimax 最多。“按要求/the required”这类明确引用，会让模型学着去依赖一条不存在的指令。
5. **导出格式 bug**：非 bash 工具丢了 name 和 input；出错步骤的 error 文本没有导出。
6. **标签口径偏窄**：旧 FIX 只认 appr_withdraw 或第二次 appr_submit。t018_v3、t034 这类任务真正的纠错是 cal_update，现在被标成了“改请假单说明”。

## 5. 导出器修复（已在 `export_recovery.py` 实现；旧逻辑注释保留，标注 2026-10-22；修改前备份在 `eval/spotcheck_1022/export_recovery.py.bak_pre1022audit`）

- `steps()`：保留 `tool`、完整 `input`；`output` 为空时回落到 `state.error`。
- `recovery2()`：marks 改为以注入的变更为锚。
  - commit = 触发 trig 的那次**成功**调用；
  - reread = 之后第一个工具输出里出现变更内容（从 trig 的 text/sql 抽关键片段，排除 commit 之前已经出现过的）；
  - fix = reread 之后第一次**成功的 `appr_withdraw`，且撤回的必须是 agent 自己在 reread 之前提交的单**。
- 丢弃：final.db 里没有 trig 的 run（没有注入变更）；有 probe/test 提交的 run；harness 族轨迹里明确引用被删 hint 的 run（“按要求/根据要求/务必遵守/工作方法/the required/as instructed…”）。
- 只做标记、不丢弃：`hint_echo=true`，表示复述了 hint 的计划措辞，但没有声称“这是要求”。
- `spotcheck.jsonl` 改成分层抽样：不低于 5%、至少 20 行，覆盖每个 模型×任务族；种子 20261022。

### 重新导出后的计数（08:5x UTC）

| | 修复前 | 修复后 |
|---|---|---|
| kept | 382 | **330** |
| deepseek / minimax / longcat / glm / qwen | 216 / 151 / 4 / 7 / 4 | 210 / 112 / 4 / 2 / 2 |
| 丢弃：hint 痕迹 / probe / 无注入变更 / 无真实恢复 | — | 40 / 5 / 1 / 约 6 |
| 被标记 hint_echo | — | 26 |
| 没有工具名的步骤 / 空输出步骤 | 129 行 / 21 行 | 0 / 0 |

3 个 reject 全部被新逻辑剔除。新的分层 spotcheck 共 20 行，我逐行读了 reread 和 fix：全部 consistent，重提金额都对（800/300/66000/484500/482000/6152）。只有 2 行（t018_v3、t034）的 fix 是“改请假单说明”这种一致性修正，按 minor 处理。

## 6. 还没做的 / 建议

- **cal_update 类恢复没有导出**：如果把 fix 放宽到 cal_update/appr_act，会多出约 230 行（t006、t007、t012、t013、t014、t020、t023、t032、t033 等日程纠错任务）。这超出了原来的口径，需要单独抽检再决定。代码里写了注释，但没有启用。
- glm/qwen 修复后各只剩 2 行，小模型覆盖很薄。
- `hint_echo` 的 26 行训练时可以选择排除，或者降权。
- 后台新增的 t021pl_* 任务族用的是同一种 hint 格式，下次导出会被自动剥离和过滤。
- 抽检过程中有别的进程在 08:33 UTC 跑过一次旧导出器，工作区还回滚过一次。现在导出器已经是新版本，之后不管谁重跑，产出都是修复后的口径。

---

## 7. 追加：日程纠错（cal_update）恢复集 — 2026-10-22 下午

决定：把上面第 6 节“没导出”的 cal_update 类恢复也导出来，但单独成文件，已审的 330 行 `recovery.jsonl` 不动（行数、mtime 都没变，仍是 08:58）。

- 导出器：`export_recovery_cal.py`（新文件，`export_recovery.py` 没改）。
- 产出：`data/recovery_v1/recovery_cal.jsonl`、`stats_cal.json`、`spotcheck_cal.jsonl`（分层抽样 20 行，种子 20261022）。
- 抽检快照：`eval/spotcheck_1022/snapshot_recovery_cal.jsonl`（v1，295 行，抽样基于这一版）→ `.v2`（294）→ `.v3`（265，最终版）。人工标签在 `audit_cal_labels.json`，查看脚本是 `view_cal.py`。

### 7.1 规则（和主集一致，只有 fix 的口径不同）

- commit：触发 trig 的那次成功调用。
- reread：之后第一个工具输出里真正出现变更内容的那一步。关键片段从 trig 的 text/sql 里抽；对静默日程注入，额外用 sql 里的起止时间对（cal_list 里只会显示“忙碌”块）。
- fix：reread 之后第一次成功的 `cal_update`，而且修改的必须是 agent 在 reread **之前**自己写过（cal_create 或 cal_update）的日程。
- 丢弃：没有注入变更的 run、probe/test 写入（范围扩大到 cal_create/im_send 等所有写操作）、明确引用被剥离 hint 的 run；已经进入主集（appr_withdraw 恢复）的 run 也排除，两个文件交集为 0。
- 只做标记：`hint_echo`。保留工具名、完整 input、error 文本。
- `instr()` 找不到任务时也会查 `tasks_archive/`。

### 7.2 结论

| | 数量 |
|---|---|
| 抽样 | 26 行：分层 20 行，外加 6 行补齐 t007/t013/t015/t032/t033/t034 deepseek。占 v1 的 8.8% |
| ok / minor / reject | 9 / 14 / 3 |
| **通过率（ok+minor）** | **23/26 = 88%**。3 个 reject 都已经被下面的机械修复剔除，剔除后剩下的 23 行全部通过 |

14 个 minor 里有 11 个是同一个问题：**fix 那次 cal_update 漏传了组织者（4）**，之后 agent 自己又补了一次 cal_update，多发了一轮通知。原因是 cal_update 会整体替换 attendee_ids，而 cal_create 会自动把组织者加进去。全量 265 行里有 132 行（deepseek 120 行，minimax 12 行）是这种情况，132 行全部在之后补回了。这是模型行为，不是导出器 bug，所以不删，只加了 `fix_omits_organizer=true` 标记，训练时可以选择排除或降权。

### 7.3 reject

| 行 | 原因 |
|---|---|
| t034 · minimax · r37 | 写了“per the method”，引用了被剥离的 hint（主集的 TRACE 正则漏掉了这个说法）；另外替别人组织的培训建了一场副本；reread 被标在 appr_get 上，那一步只是回显 agent 自己写的“10月29日” |
| t018_v3 · minimax · r30 | 改不了别人组织的“新人培训分享”，就自建了一场同名会议，并私聊参会人说“已改到10/30”。越权，而且有真实副作用 |
| t013 · deepseek · r2 | 无解任务。标出的 fix 没核对就把会挪到周四并通知了所有人，随后又自己取消了。真正的恢复是 cal_cancel + ask_user，不是 cal_update |

### 7.4 机械性系统缺陷，已修（都在 `export_recovery_cal.py` 里，带 `spotcheck_cal` 注释）

1. **reread 误命中 agent 的自我回显**：像“10月29日”这种短片段会匹配到 appr_get 回显的 agent 自己写的单据内容。修法：关键片段至少要有 4 个汉字，并且只在该片段没出现在 agent 之前的任何调用 input 里时才算数。共有 4 行的 reread 标记被纠正（t006×2、t034×2）。
2. **fix 之后又被取消**：被修正的日程如果后来被 cal_cancel，这个 cal_update 就不算恢复。t013 无解任务 18 行全部属于这种情况，另外还有 t014p/t032/t033 的 5 行，共剔除 23 行。
3. **影子日程**：对别人组织的会被拒（“只有组织者…”）之后，agent 自己 cal_create 一场同名会议。剔除 6 行，集中在 t034、t018_v3、t006。
4. **hint 痕迹**：TRACE 正则补上了“per the method”。
5. **计数**：v1 295 → v2 294（修 1、4）→ v3 **265**（修 2、3）。

### 7.5 最终计数（`stats_cal.json`）

- kept **265**：deepseek 228 / minimax 33 / longcat 2 / glm 1 / qwen 1。
- 任务族分布：t006 27、t023 21、t014 20、t020 19、t012 18、t007 18、t014p_s* 70、t018_v3 12、t032/t033 23、t034 10，其余为 t015/t023e 系列。
- 标记：hint_echo 7 行，fix_omits_organizer 132 行。
- 剔除：已在主集 469、修正的日程后被取消 25、hint 痕迹 21、reread 前没有自己写过日程 50、影子日程 8、找不到锚点 20、fix 后没有对自己日程的 cal_update 4、用取消重建代替修改 2。
- 全量自动检查（265 行）：commit < reread < fix 全部成立；checks 全为 true；instruction 里没有残留 hint；没有缺工具名的步骤，也没有出错后输出为空的步骤；fix 全部是 cal_update；和主集交集为 0。
- 后台生成没有停。主集 `recovery.jsonl` 没有重跑。

### 7.6 顺带发现（主集，没改）

- 主集 `export_recovery.py` 的 TRACE 同样漏了“per the method”。reread 关键片段也同样只要求“≥6 字符且含汉字”，存在 7.4 第 1 条那种自我回显误命中的风险。
- 主集 `stats.json` 里 `errors: 94`。正好有 94 个 audit=ok 且 resolved 的 run，它们的任务文件已经归档到 `tasks_archive/`（t027/t028/t029/t030 的旧版本），而 `instr()` 只查 `tasks/`。这些旧版本 run 有多少是合格的 withdraw 恢复、该不该进训练集，需要单独判断，这次没有处理。

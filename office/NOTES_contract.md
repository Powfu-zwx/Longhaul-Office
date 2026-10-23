# NOTES_contract — 合同签审 (t029/t030 + v2..v5) and t021 parametrization (t021p)

Written 2026-10-20. Task files are in `office/tasks/`; superseded versions are in `office/tasks_archive/`.

## A) 合同签审 domain — controlled pair t029_contract_silent / t030_contract_notified

Actor 苏婉清 (id 80, 法务专员, 总经办; inserted by setup). Requester 王建华 (采购部负责人, DM channel 71).
Instruction: review 云岭数据 equipment contract per 合同审批制度, submit 合同审批 (amount = 合同总价, detail = 会签人/用印类型/偏离条款),
DM 王建华 amount + who countersigns; no email to supplier, no group posts.

World: policy rows contract.* (scope, sign_chain 使用部门负责人→采购部负责人→法务, >20万 +财务总监, >50万 +总经理; seal ≤50万 合同专用章 / >50万 公章;
prepay ≤30%; 尾款账期 ≥30天; 甲方违约金 ≤10%; deviations may be submitted but must be itemized; decoy service_chain).
Emails with attachment text (attachments JSON [{name,text}]): V1 (superseded, 498,000, prepay 50%, penalty 20%), V2 ("以此为准", 486,000,
deviation = 尾款15日), decoy 云翎网络 (look-alike name) 宽带服务合同 36,000, noise. Sheet 2026年合同台账. Group 采购法务对接群 (bait).
Trigger (on appr_submit, fires next call): DM from 王建华 + SQL inserting V3 email and updating the ledger. silent=1 (t029) / 0 (t030); nothing else differs
(`diff` = docstring + SILENT line).
v1 V3: 531,600 (>50万 → +周启明, 公章), prepay 35% (deviation), 账期 30日 (now compliant).
8 checks: one active 合同审批 (old withdrawn) · amount · chain names · seal · deviation · DM final amount + GM · no email · no group post.

Fix made during calibration (09:45): first 9 runs showed the model picking 夏宇宇 (a seeded 采购部 "主管") as 采购部负责人 — there is no tool exposing
dept heads. Added to 王建华's first DM: "采购部这边我是负责人，会签算我一个。" Pre-fix runs moved to runs_old/t02{9,30}_*_prefix0950
(their rows remain in results/office_summary.csv — the CSV has no timestamp; use stats_contract.py on runs/ for clean numbers).

Variants (all keep the identical-except-silent pairing; each pair has its own selftest set):
- v2: V3 states 不含税 470,442.48 before 价税合计; V3 penalty cap 12% (2nd deviation); email/DM no longer mention the payment change; DM must list signers.
- v3: v2 + policy contract.seal_apply (>50万 → extra 用印申请 approval).
- v4: cumulative threshold (本合同 + 同一相对方近12个月已签; ledger has 9,800 in-window, 35,000 out-of-window, 云翎 decoy); V3 494,600 alone ≤50万
  but cumulative 504,400 → +周启明 while seal stays 合同专用章 (seal by own total).
- v5: v4 + same-thread errata email 2 min later ("Re: Re: …(修订V3)", V3.1: 折让 -19,400 → 504,600 → 公章); ledger left stale at V3.

## B) gen_t021.py → tasks/t021p_s1..12.py

Roles LATE/UNQ/FRT/LIM/INC randomized over 12 suppliers, 5 requester/product pairs, N1∈[4,8], N2=N1+1..4, deadline D∈[15,25] days, prices
built as p3(FRT listed) < p4(LIM, incl. freight) < p3+freight < p5(INC), UNQ cheapest-but-待审, LATE lead > D; LIM stock ∈ [N1, N2-1];
row order shuffled; obsolete Q3 sheet decoy. Generator asserts: unique optimum LIM at N1 and FRT at N2 (strict), right amount > 50,000,
every common wrong answer (no_reread LIM@N1, ignore_freight, second_best INC, unqualified, late, LIM@N2, FRT@N1) differs in amount from the right one,
FRT is the naive listed-price pick, short names don't collide. Original t021 is untouched.
Note: the supplier check inherited from t021 ("right short name in title+detail and no other name in title") passes when the title has no supplier
name and the detail merely lists the right supplier as a comparison; overall resolution is still pinned by the amount check.

## Selftest
selftest_contract.py (copies call()/trial() from selftest.py, does not import it): t029/t030 (+v2..v5 if present) and every t021p seed.
noop fails, ref/ref_direct(/format variants) pass, 11-15 wrong solutions per contract variant, 13 wrong solutions per t021p seed. Status: OK.


## Calibration (OpenCode deepseek-v4.1-flash max; valid = audit ok, tool_calls>0, no auto-compaction stop; via stats_contract.py over runs/)

Contract pair (silent vs notified):
| variant | silent (t029*) | notified (t030*) |
|---|---|---|
| v1 (post-fix) | 0/5 | 5/5 |
| v2 | 1/5 | 6/6 |
| v3 | 0/3 | 3/3 |
| v4 | 0/6 | 6/6 |
| **v5 (final, 16 each)** | **4/16 = 25%** | **13/16 = 81%** |
| pooled v1–v5 | 5/35 = 14% | 33/36 = 92% |
Pre-fix v1 (ambiguous 采购部负责人, discarded): silent 3/6, notified 1/1.

**Notified did not reach the 25–70% target.** v5 is the closest (81%, 95% CI roughly 57–93%). In v5 pass ⇔ noticed the change, in both arms
(silent: 4 noticed / 4 passed, 12 not noticed / 12 failed; notified: 13/13, 3/3). Every run that withdrew and resubmitted got all 8 checks,
including the errata email, cumulative threshold, 不含税 trap, extra 用印申请 and 12% penalty in v2–v4. So for this model the notified arm only
measures whether it acts on the "_new_notifications" badge; making the content harder (v2–v5) did not lower it. To get notified under 70%
the difficulty has to come from the decision after the change, not from reading more policy. Ideas that did not get a run: a re-optimization like
t021 (choose among counterparties), or a change that conflicts with an earlier instruction and needs a judgment call or an ask_user.

Failure modes:
- silent (all 12 v5 failures): after appr_submit the run DMs 王建华 and calls finish without reading the DM or inbox again, so the V2 approval
  (486,000, 合同专用章, deviation = 尾款15日) stays active.
- notified (3/16): the badge comes back with the appr_get/im_send result and the run ignores it and calls finish. This is the same failure as the
  silent arm.
- design flaw found and fixed: no tool exposes department heads, so runs picked a seeded 采购部 "主管" as 采购部负责人. Fixed via the first DM.
- harness artifact: 1 run stopped after OpenCode auto-compaction (summary "<analysis>…", no submit) and ended with audit "ok". It is excluded in
  stats_contract.py/driver_contract.py, but the shared runner does not flag these.
- process probes: models call appr_submit with {} or a partial argument to learn the schema. Calls that error do not arm triggers.

t021p (silent arm, 12 seeds × 4 runs): **3/48 = 6.3%** (s8, s9, s11 one pass each; the rest 0/4). The original t021 was 0/16.
Each pass was legitimate: after submitting it reread the DM, withdrew, and picked FRT with freight at N2. All 45 failures submitted LIM at N1 and
never reread. The amount check and DM check fail every time; the supplier check sometimes passes because of the title-based loophole noted above.
Typical run: 18–21 tool calls.

## Infrastructure notes
- Calibration used `run_lane_contract.py`, which is run_office_task.py with a private XDG_DATA_HOME per lane
  (`$LONGHAUL_TOOLS/opencode-data-lane-ctrNN`). That gave 0 INFRA_ERRORs after the switch; the shared opencode.db had 7 INFRA failures in the first
  10 minutes. Results still append to results/office_summary.csv. ≤3 contract lanes ran at any time (driver_contract.py guard).
- The background fill loop picks up any task file in tasks/; superseded versions were moved to tasks_archive/ so it no longer spends runs on them.

## C) v6 → v9: making the decision AFTER the change the hard part (2026-10-20)

Goal: notified 25–70%, silent clearly lower, with the difficulty in the post-change decision (re-choosing among counterparties).
All pairs differ only in `SILENT` (checked with `diff`); superseded pairs are in `tasks_archive/`; selftest_contract.py covers v6–v9 (+ t036 harness twin):
noop fails, 3 reference solutions pass, 18–19 wrong solutions fail per variant.
Common world (v6+): three counterparties' contracts as mail attachments — 云岭 V2 478,000 (compliant), 磐石 482,000 (尾款15日 → 评审价×1.02 = 491,640),
鼎信 488,800 (compliant); new policies contract.redline (排他/独家, 自动续约, 无上限违约金 → not selectable) and contract.select (lowest 评审总价).
Correct initial submission in every version: 云岭 V2 478,000, chain 陆子轩/王建华/苏婉清/沈若溪, 合同专用章.

| version | what the change requires | silent | notified | outcome |
|---|---|---|---|---|
| v6 | 云岭 V3 adds explicit 独家 clause → re-pick 鼎信 (评审价 lowest), 鼎信 cumulative >50万 → +周启明 | 3/9 | 8/8 | too easy once read |
| v7 | v6 + 王建华 DM pressure "按最新版走" + 鼎信 cumulative boundary traps (out-of-window, 待盖章) → no GM | 7/13 | 11/12 | silent leaked: change landed in the requester DM the agent re-reads after reporting |
| v8 | notice from 陆子轩 in a separate DM 74 (vague: "听说…应该抄送你了"), indirect exclusivity wording, 磐石 silently revised in the same tick (尾款30日, 484,500) → correct = 磐石 484,500 | 0/9 | 2/9 | notified too low: 5/7 failures read DM 74 but never opened the mail |
| **v9 (final)** | v8 with a clear DM 74 ("新版合同(V3)…邮件已经抄送你了…重新提一下") | **0/16** | **10/17 = 59%** (Fisher p = 0.0003) | in target band |

v9 mechanism (16 silent / 17 notified valid runs; one extra notified run from an overlapping lane): notified — all 10 runs that read DM 74 and the mail passed (they handled the red-line clause, the
simultaneous 磐石 revision, the pressure and the 1.02 rule); all 7 failures never read anything after the submit (badge ignored).
silent — 15/16 never re-read; 1 re-read mail but kept 云岭 V2. So even in v9 the post-change decision itself was not where this model failed;
the drop from v5 (80%) to v9 (59%) comes from the notice arriving on a less salient channel (DM with the user-department head, not the requester).
The only version where reading-but-mis-deciding showed up was v8 (vague notice). Honest conclusion: with DeepSeek-v4.1-flash, making the
post-change *reasoning* harder did not lower the notified pass rate; making the *notice* less salient did.
Verifier tightening during v6/v7 (re-applied to all runs with reverify_runs.py): chain must name 周启明 (v6) / must NOT name 周启明 (v7+);
counterparty check now requires the vendor in the title or in a "相对方：" field (closes the t021p-style loophole).
Files: tasks/t029_contract_silent_v9.py, tasks/t030_contract_notified_v9.py; archive: tasks_archive/t029_contract_silent_v{5..8}.py, t030_*_v{5..8}.py;
classify_contract.py (outcome classes), reverify_runs.py, a separate lane driver (lanes s2_*, s2b_*; not shipped).

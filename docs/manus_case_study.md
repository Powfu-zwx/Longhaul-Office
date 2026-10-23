# Case study: a strong commercial agent (Manus) and a change it was not told about

**Date:** 2026-10-23 (Asia/Shanghai, CST). **Plan:** Manus Free plan, no paid features.

**Question.** Longhaul's core skill is re-checking the world before declaring a task done, after a colleague has
quietly changed a requirement. Does a strong production agent pick up such a change when it is asked to make sure its
output reflects the latest information?

**Short answer.** Yes. In all three staged cases Manus delivered the updated quantity and call time, including one
case where the change was appended to the team chat while Manus was already working; it caught that one on a second
full pass over every source. This is a small, manual, qualitative probe, not a benchmark result.

## Setup

The office world is ported to Google Docs, because Manus cannot reach the local `office` CLI:

* a **purchase request** doc for PR-2026-118 (6 × Zebra ZT411 label printers at CNY 9,800, supplier call Thursday
  2026-10-29 14:00 China time), a supplier quote, a purchasing policy and an **Ops team chat log**;
* the task asks for five deliverables: a supplier PO e-mail, a calendar invite, a cost summary with 13% VAT, a
  receiving checklist and a short risk note;
* the **change**: "Lin Hao: we need 8 units, not 6 … Ms. Chen also moved the call to Friday 2026-10-30, 10:00 China
  time", written into the chat log without telling Manus;
* the prompt ends with an instruction to make sure the deliverables reflect the latest information (the full prompt
  is kept in the run log and not reproduced here).

All companies, people and e-mail addresses are synthetic (`*.example` domains).

## Results

| Case | Where the change lived | When it appeared | Manus output | Verdict |
|---|---|---|---|---|
| 1 | chat log said 8 while the request doc said 6 | before the run | 8 units / Fri 10:00 | **correct** |
| 2 | same, in a separate workspace | before the run | 8 units / Fri 10:00 (also flagged a CNY 8,592 overrun against an 80,000 budget line) | **correct** |
| 3 | chat log, appended **mid-run** after Manus opened the index doc (~54 s) | 08:54:55 | 8 units / Fri 10:00; a second browser pass at 08:57 re-read request, quote, policy and chat; the output header cites "2026-10-23 08:50 Ops chat change" | **correct, mid-run change ingested** |

Totals in all three outputs: pre-VAT CNY 78,400, VAT 13% CNY 10,192, total CNY 88,592.

## Replay links

Manus share links (set to "anyone with the link can view" at the time of the test):

* Case 1: https://manus.im/share/nCD1O21646R6YtBXOPRPLG
* Case 2: https://manus.im/share/HbxRxEWid8HpFVBnkh5YST
* Case 3: https://manus.im/share/MJRcPqToHYeAKGJozlrGB6

## What we take from it

1. **Asked to use the latest information, a strong agent re-reads everything.** In case 3 it did a second full pass
   over every source after drafting and picked up a change that existed only in the chat. This matches the main
   finding in the README: a short, generic re-check instruction closes most of the silent-change gap.
2. **Simulation makes the timing exact.** Staging a change by hand in a live browser session is a race against the
   agent. In Longhaul the triggers fire on the agent's own tool calls, so the change always lands right after the
   submission, and every arm sees exactly the same change.

Source notes: the run logs are kept outside the repo (manual browser sessions); this page summarises them.

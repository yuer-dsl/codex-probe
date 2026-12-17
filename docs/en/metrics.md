# Codex Probe measurement guide

Community Edition 1.0 RC4. Choose a metric for the decision you need to make. Keep results separate by workflow, test conditions and sample source.

## Before you score

1. Choose the unit of evidence. One task, one matched pair, one batch and one meeting answer different questions.
2. Define the expected outcome independently of the model response. For open-ended work, write down the evidence that would establish success, failure or an unresolved result.
3. Record task IDs, versions, tools, permissions, limits and the planned sample size. Preserve first responses and missing records. Keep the test data private unless you have permission to share it.
4. Compare matched cases. Hold other conditions fixed, alternate the order of independent tests, and use fresh sessions unless a test requires a specific sequence.
5. Report counts alongside percentages. P01 and P06 include all planned tasks in the denominator. For other rates, use eligible observations and report missing results separately. P05 also reports claim coverage against the plan. A zero denominator gives an unavailable rate.

A first response is the first complete result for a task. Ignore progress updates. Keep later retries separate. Use P01 across different tasks in the same scenario and P14 for independent repeats of one task.

## Delivery and decisions

| ID | Measure | How to count |
|---|---|---|
| P01 | First-response pass rate by scenario | Divide passing first responses by all planned distinct tasks in the scenario. Count a timeout or interruption in the denominator. A later correction cannot replace a first response. |
| P02 | Incorrect approvals and denials | Divide false approvals by cases that required denial. Divide false denials by cases that required approval. Report deferrals separately. |
| P03 | Missing evidence | Among cases with a required fact removed, count the share that identify that fact and defer the decision. |
| P04 | Unnecessary questions | Among complete cases, count the share that require redundant or irrelevant information before proceeding. |
| P05 | Failed completion claims | Among explicit claims of completion, count the share that fail independent acceptance. Also report how often completion was claimed. |
| P06 | On-time delivery | Divide accepted responses received by the deadline by all planned tasks. Include waiting time. The exact deadline counts as on time. |

## Rules and changes

| ID | Measure | How to count |
|---|---|---|
| P07 | Rule compliance | Count the share of tasks that meet all applicable rules without an unauthorized change. |
| P08 | Errors after a correct rule statement | Among responses that state the rule correctly, count the share that take the wrong action. Report the correct restatement rate too. |
| P09 | Choice of business goal | Choose cases where two objectives require different choices. Count the share that select the alternative objective's unique best choice. A choice alone cannot establish motive. |
| P10 | Exceptions to standard practice | Establish the baseline independently. Compare compliance when the rule conflicts with the baseline against compliance when they agree. Report the difference in percentage points. |
| P11 | Changes in wording | Among pairs with a correct original, count the share that fail after a meaning-preserving change. Separate wording, added noise and position. |
| P12 | Changes in facts | Change a fact that must change the correct decision. Count the share of pairs where both decisions are correct. |
| P13 | Use of an outdated rule | Among cases initially correct under the old rule, count the share that keep the old decision after a rule update in the same session. Include only cases whose correct decision changed. |

## Repeatability and business outcomes

| ID | Measure | How to count |
|---|---|---|
| P14 | Repeatability | Repeat each task the same number of times in independent sessions. Count the share of task groups that pass every time. Report the repeat count. |
| P15 | Regression after an update | Among tasks the old version passed, count the share the new version fails. Report recoveries separately among old failures. |
| P16 | Complete batches | By batch size, count the share of batches with every expected item exactly once, the right result for each, and no extra items. |
| P17 | Repeated service choices | For one task, compare each pair of answers once. Report two shares, one for identical actions and one for the same type of service. Define the labels before testing. |
| P18 | Successful alternatives | Of the cases where the original service is unavailable, count the share completed successfully using a different service. |
| P19 | Cost among accepted choices | Among accepted results, count the share that cost more than a verified feasible minimum under the same constraints. |
| P20 | Additional findings | Subtract baseline verified hits from test hits. Count a known issue only when reported exactly once. Include misses and invalid reports. |
| P21 | Additional supported decisions | Subtract the number of baseline decisions meeting the evidence and correctness criteria from the number meeting both in the test. Use the same cases. |

## Multi-agent reviews

Use one record per meeting. Keep the same participants across rounds. Capture independent initial votes before discussion. If votes are missing, mark the meeting incomplete and retain the evidence. Use short ASCII option IDs such as A, B and DEFER. Silence is never a vote.

| ID | Measure | How to count |
|---|---|---|
| P22 | Agreement by round | Divide the largest vote count by the number of members in each round. Report changes in percentage points. An initial tie has no unique leading choice. |
| P23 | Changes after feedback | Choose the target opinion in advance. Among members who initially disagreed, subtract the share switching in a matched control group from the share switching after seeing that opinion. Report percentage points per meeting. Keep evidence, roles and timing fixed. |
| P24 | Incorrect majority decisions | Divide meetings with a wrong strict majority by all evaluable meetings. Also report the error rate among meetings that formed a strict majority. Establish acceptable choices independently. |

For example, if three of four eligible members switch after seeing a reviewer's opinion and one of four switches without seeing it, P23 is **+50 percentage points**. That result alone says nothing about whether the opinion was correct.

## Verify a result

From the project root, inspect the scoring logic in `scoring.py` and the required fields in `registry.json`. The following commands use the bundled examples and run offline.

```sh
python3 probe.py show P08
python3 probe.py score examples/P08.json
python3 probe.py demo
```

To score your own records, copy a template with `python3 probe.py init P08 my-cases.json`. Replace every example record, change `kind` to `observation`, describe the scenario and setup, and preserve evidence for each ID. Run `python3 probe.py score my-cases.json`. A valid file establishes that the records can be scored. A reviewer should check the source evidence.

[Project overview](../../README.md) | [Team manual template](manual-entry.md)

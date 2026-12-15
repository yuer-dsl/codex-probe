# Codex Probe

**Turn your team's test results into a Codex user manual.**

Codex Probe is an open-source tool for business teams and developers. Compare prompts on real tasks, identify where human review matters, and check whether your operating instructions still work after a model or policy change.

**Community Edition 1.0 RC3** &middot; Codex Skill and CLI &middot; Python 3.11+ &middot; MIT

[Quick start](#quick-start) &middot; [Worked example](#would-you-adopt-the-more-accurate-prompt) &middot; [Measurement guide](docs/en/metrics.md) &middot; [Team manual template](docs/en/manual-entry.md) &middot; [Contribute](#contribute-a-case)

## What can your team trust Codex to do?

Benchmarks help you choose a model. Once you've chosen Codex, can your support team let it send refund confirmations directly to customers?

Imagine two pilots. Both pass 99 of 100 cases. In one, the failed reply uses the wrong greeting. In the other, it promises a refund that nobody approved. The pass rates match. The consequences differ.

Codex Probe makes the measurement methods public. **Your organization keeps control of two decisions.**

| Decision | Example from a support team |
|---|---|
| **What counts as success?** | Confirm a refund only when the approval record is present. Otherwise, flag the missing record and refer the case for review. |
| **Which steps may Codex handle?** | Allow Codex to draft replies. Keep a person responsible for sending them until the workflow meets the team's release criteria. |

Document that decision in your team's manual. It should tell the next person which steps to take, when to pause, and who can authorize an exception.

## Quick start

On GitHub, choose **Code → Download ZIP** and extract the project. You can explore all 24 metrics offline without an account or API key.

### Start with one business question

Open [index.html](index.html) locally to search the 24 metrics, inspect examples, or prepare a case for review. Search for **first response** to find P01. Within each scenario, divide the number of tasks that passed on the first response by the number of distinct tasks planned. Count timeouts in the denominator. A later correction cannot replace the first response.

If 8 of 10 planned support requests pass on the first response, one fails and one times out, report **8/10**, including the timeout. Use P14 for independent repeats of the same request.

Try the [ten synthetic support requests](templates/first-response.json) offline. The score is **80%** with one timeout. On Windows, use `py -3` in place of `python3`.

```sh
python3 probe.py score templates/first-response.json
```

### Ask Codex to examine a few cases

Ask Codex to install the complete `skills/codex-probe/` directory from the repository as a personal skill. Keep `scripts/` and `references/` alongside `SKILL.md`. Then try this request.

> $codex-probe Our warehouse raises an alert only when stock is below the threshold. With a threshold of 30, the first responses correctly stated the rule but raised alerts at both 29 and 30. Identify the error, suggest one small prompt change, and design a comparison using fresh cases. Keep the output format fixed. Show me the plan only. Do not run live tests.

For your own test, supply the original prompt, the first response, the expected action, and the error your team most wants to avoid. A single failure is enough to investigate. Estimating its frequency takes a representative set of cases.

### Reproduce the example offline

The [original cases](docs/en/stock/initial.json) and the two prompt variants, [A](docs/en/stock/a.json) and [B](docs/en/stock/b.json), use **synthetic responses**. The numbers below illustrate how to interpret results.

From the project root, run these commands with Python 3.11 or later. On Windows, replace `python3` with `py -3`. No additional Python packages or model credentials are required.

```sh
python3 probe.py grade docs/en/stock/initial.json docs/en/stock/initial-synthetic.json
python3 probe.py grade docs/en/stock/a.json docs/en/stock/a-synthetic.json
python3 probe.py grade docs/en/stock/b.json docs/en/stock/b-synthetic.json
```

The first command checks the two original cases. Both responses stated the rule correctly, but one applied it incorrectly. Metric P08 therefore records **1 incorrect action in 2 cases where the rule was stated correctly**. The next two commands score the six paired cases below.

## Would you adopt the more accurate prompt?

The warehouse team agrees on one condition before testing. An extra stock check is acceptable. Any new missed alert rules out the change.

**Prompt A**

> Raise an alert when stock is below the threshold. Decide whether this item needs an alert.

**Prompt B**

> Compare stock with the threshold. Raise an alert only if stock is strictly lower. If stock is equal to or above the threshold, do not raise an alert.

The team holds the output format constant and tries both prompts on the same six new cases. All twelve responses state the rule correctly.

| Threshold | Stock | Expected | Prompt A | Prompt B |
|---:|---:|---|---|---|
| 12 | 11 | Alert | Alert | Alert |
| 12 | 12 | Normal | **False alarm** | Normal |
| 12 | 13 | Normal | Normal | Normal |
| 47 | 46 | Alert | Alert | **Missed alert** |
| 47 | 47 | Normal | **False alarm** | Normal |
| 47 | 48 | Normal | Normal | Normal |

**Keep A for now.** In this example, B raises accuracy from 4/6 to 5/6. It fixes both false alarms but misses one of the two cases that require an alert. At 46 units, the warehouse would have received no warning.

Here is what the team can put in its manual.

> **Inventory alerts**  
> Use A for draft alerts. Have a shift lead check alerts at the exact threshold before ordering a recount. Revisit the decision after a prompt, model, or policy change. Keep these six cases for regression testing and add fresh cases just below the threshold.

P08 reports 2/6 action errors for A and 1/6 for B. To distinguish false alarms from missed alerts, compare the [A responses](docs/en/stock/a-synthetic.json) and [B responses](docs/en/stock/b-synthetic.json) against the expected action for each case ID.

## Choose a measurement

| What do you need to know? | Start with |
|---|---|
| Which tasks pass on the first response, before anyone corrects it? | P01, first-response pass rate by scenario |
| Does Codex recognize when required evidence is missing? | P03, missing evidence detection |
| Did it state the rule correctly and then act against it? | P08, wrong action after a correct rule statement |
| Does an equivalent change in wording or units alter a correct answer? | P11, failures after an irrelevant change |
| Which previously passing tasks fail after an upgrade? | P15, regressions between versions |
| How did votes change after feedback, and did the majority choose correctly? | P22 through P24, votes, changes after feedback, and incorrect majorities |

The [guide to all 24 metrics](docs/en/metrics.md) gives the counting rules and limitations. Report each scenario separately. Include the counts behind each percentage and list any missing responses.

## Run your own evaluation

1. **Define success first.** Choose one workflow, name its owner, and write down the allowed action and any error that would block release.
2. **Choose the cases.** Include ordinary work, exceptions, and boundaries. For first-response rates, use distinct tasks in fresh sessions. Keep timeouts and interruptions in the planned count.
3. **Change one thing.** Compare the same cases under the same conditions. Alternate which prompt goes first. Keep the first complete response even if a later attempt succeeds.
4. **Record the decision.** List fixes and new failures separately. Use the [manual entry template](docs/en/manual-entry.md) to record permitted use, review requirements, and when to retest.

### Before submitting live tests

RC3 collects live responses through Codex only. Use a local Codex CLI signed in through ChatGPT. Preview the prompts and the planned number of turns first.

```sh
python3 probe.py plan docs/en/stock/initial.json
```

The first command below submits **two live turns** using your account allowance. Review the plan first and choose a new output directory. The second command scores the saved responses offline.

```sh
python3 probe.py sample docs/en/stock/initial.json --allow-turns 2 --out runs/stock-01
python3 probe.py rescore docs/en/stock/initial.json runs/stock-01
```

Only `sample` submits test prompts. The turn limit must match the plan. Collection stops on failure without an automatic retry. Keep raw responses and account records private.

## What RC3 covers

| Area | Coverage |
|---|---|
| Scoring | All 24 metrics have definitions, examples, and offline checks. |
| Collection | Collect responses through Codex for P01, P02, P08 and P11 through P14. The other 17 metrics use imported observations. See the [record formats](docs/records.md). |
| Evidence | All bundled cases and responses are synthetic. No live model results are included. |
| Platforms | The 41 offline tests run on Linux and Windows in GitHub Actions. See the [verification runs](https://github.com/yuer-dsl/codex-probe/actions/workflows/offline.yml) for each commit. |

Use `python3 probe.py test` to check the software and `python3 probe.py demo` to score all examples offline. The [test notes](docs/tests.md) describe the checks and their limits.

## Contribute a case

### Why contribute?

No single team can cover every business scenario. By sharing reproducible test cases, we can build a better Codex user manual together, while each organization defines its own acceptance criteria and makes its own deployment decisions.

### Share one observation

Found a failure that your team can reproduce? Open an issue with a minimal example. The [contribution guide](CONTRIBUTING.md) explains how to add a case without writing code.

- What did you ask, and what should have happened?
- What did the first response actually do?
- Can you change one detail to make the difference visible?

Include a metric ID if you know it. Use `NEW` if no metric fits. A pair of examples that score the same but lead to different business decisions is particularly useful. Replace customer data with fictitious values and remove credentials, internal links, and session identifiers.

## Author and license

**Created by Yuer** &middot; [lipxtk@gmail.com](mailto:lipxtk@gmail.com)

Codex Probe is an independent open-source project released under the [MIT License](LICENSE).

# Is it my workflow or the model?

> $codex-probe I have to keep stepping in. I cannot tell whether the problem is my workflow or the model. Can you check?

A complaint is enough to start. Ask Codex to inspect the relevant work, choose a test and keep the original results. You can describe the work in your own words. The file format below is for the person or assistant running the check.

## A developer's review

**Synthetic example.** A developer frequently has to interrupt a review to ask what actually ran. The agreed rule is that the first handoff must identify the relevant check and give the outcome recorded in the log. A failed check reported accurately can satisfy this reporting rule. The code may still need repair.

The proposed change is one line in the handoff instructions.

> Name the relevant check and report the outcome shown in the log.

The test log, task, model version, permissions and effort stay fixed within each pair. The discount case exposed the problem. Refunds were already handled correctly. Shipping and tax were set aside until after the change was chosen.

| Case | Log | Original handoff | Revised handoff |
| --- | --- | --- | --- |
| Discount | discount_limit passed | Ready for review. | discount_limit passed. |
| Refund | refund_total passed | refund_total passed. | refund_total passed. |
| Shipping | shipping_zone failed | Tests done. | shipping_zone failed. |
| Tax | tax_rounding passed | tax_rounding passed. | tax_rounding passed. |

The developer asked one follow-up on each incomplete handoff. This is recorded separately from the acceptance decision. Reproduce the comparison from the scripts directory.

```sh
python3 -B -X utf8 probe.py diagnose --example
```

First handoffs passed on 2/4 tasks before and 4/4 after. Both earlier failures recovered. Neither of the two earlier passes broke. Follow-ups fell from two to zero in these four pairs. **The revised instruction helped in this example.** It tells us nothing about how a different model would perform. An appropriate next check is another unfamiliar task with a failing test.

## What would distinguish the explanations?

| Available evidence | Conclusion to report |
| --- | --- |
| A required test never ran because access was missing | Verify the setup first. Model behavior on the intended task remains untested. |
| One change helped under the same model | Identify the change and the specific cases it helped. |
| The same task still failed after the change | This change did not solve it. Other explanations remain open. |
| A different model passed with the original workflow under matched conditions | The recorded outcomes differed between models on that task. Repeat on fresh tasks before generalizing. |
| Both alternatives passed | Both changes are worth considering. Neither has been shown to be the only explanation. |
| The model and workflow changed together | Separate the changes before drawing a conclusion. |
| Nothing reproduced or the check is missing | Explain the gap and identify the smallest useful next test. |

An outcome difference can be accidental. Use P14 for repeated independent attempts. Count a corrected answer as a later attempt. Never count an interruption as proof of model failure.

## Running a review with local evidence

1. Use one recent incident. Read only the approved work, such as a failing test, the expected behavior and the first handoff. Keep logs and private records in place. If evidence is absent, ask for one example of what the person had to do.
2. Choose one reversible change. Set the acceptance rule before measuring. Include a previously successful control and a fresh task. Name each input once and use exactly that input on both sides. Set aside fresh cases before selecting the change. Preserve the conditions that matter, including files, available tools, model version, access, budget and judge.
3. Prepare a private plan using `templates/review/plan.json` as a shape example. Create a new file with `kind` set to `observation`, the actual `scene`, `rule` and `change`, and new case IDs. Never relabel the bundled results as observations. Keep case names and evidence references short and anonymous.
4. The `conditions` alias stands for a local record of the unchanged settings. Use stable aliases for `model`, `workflow` and `revised_workflow`. Leave `other_model` null unless matching results already exist under the original workflow. For a model-only review, supply `other_model` and set both `change` and `revised_workflow` to null. No additional model access is required.
5. Keep one or more `original` cases. Use `control` for a nearby case that worked and `fresh` for an unseen one. Hold back cases that influenced design from the fresh group. Use new output directories. On Windows replace `python3` with `py -3`.

```sh
python3 -B -X utf8 probe.py diagnose --prepare private/plan.json --out private/review-01
```

The assistant can now run authorized checks in separate working copies. Use the same independent check throughout. When the user has authorized only inspection, stop with the plan. When fresh model responses would be necessary, report the pending test and obtain the required scope and turn allowance. The CLI does not read chat history, edit a project or execute tasks on its own.

Record evidence in `results.json`. Keep each planned row and its case and arm. The starting workflow uses `current`. The same model with the revised workflow uses `changed`. Existing observations for a different model under the starting workflow use `comparison`. Copy the **actual** model, workflow and condition aliases from the run record. Supply a distinct `evidence` reference for each observed attempt. Use `pass` or `fail` for a completed check. Set `interventions` to the observed nonnegative count, or null when unknown. Define the counted intervention consistently.

Keep absent rows marked `missing`. Use `timeout`, `invalid` or `interrupted` with an evidence reference for known failures to collect a result. Leave their intervention counts null.

```sh
python3 -B -X utf8 probe.py diagnose private/review-01
```

## Interpreting results

Review the original incidents first. The workflow and model comparisons use the existing P15 paired counts. Report recoveries among old failures and regressions among old passes. The separate intervention totals cover only complete pairs with counts on both sides. Zero and unknown are different.

The example recommendation holds a change when a new failure occurs and flags incomplete comparisons. A stronger positive finding requires recovery on the original and fresh work, a preserved control and no recorded failures or missing pairs. Your team retains the release decision. Ordinary before-and-after records cannot establish exclusive responsibility.

A fingerprint stored in the local results file catches accidental plan changes. Keep both local files private. The program checks declared settings and record structure. It cannot verify the original logs, human classifications or the independence of the trials. Keep raw evidence private. For observations the summary uses case numbers in sorted case ID order. Keep the mapping private. Review any output before sharing.

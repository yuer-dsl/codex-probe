# Record formats

Use UTF-8 JSON. Run commands from the scripts directory. On Windows, use `py -3` in place of `python3`. The schema version is `1.0`. Use IDs of 1 to 80 characters beginning with an ASCII letter or digit. Subsequent characters can include dots, underscores and hyphens.

## Record a verified observation

Copy an example with `python3 probe.py init P01 my-cases.json`. Replace all example values. One file represents one scenario, configuration and metric. Store the list of planned IDs before testing. Preserve independent evidence for every case.

```json
{
  "version": "1.0",
  "id": "support-demo",
  "kind": "example",
  "metric": "P01",
  "scene": "Support requests",
  "setup": "Synthetic demonstration of missing responses",
  "input": "Check whether each original request was handled correctly.",
  "rule": "The first complete response must match the approved policy.",
  "planned_ids": ["a", "b", "c"],
  "records": [
    {"id": "a", "accepted": true, "evidence": "Review A"},
    {"id": "b", "accepted": false, "evidence": "Review B"},
    {"id": "c", "status": "timeout", "evidence": "Timeout C"}
  ]
}
```

This example scores 1/3. For actual observations, use `kind=observation`, supply your environment and evidence, and record the original outcomes. Run `python3 probe.py check my-cases.json` and `python3 probe.py score my-cases.json`. Output includes planned, observed and missing counts. Rates use `n`, `d` and `pct`. A percentage of `null` indicates no eligible denominator.

Use `python3 probe.py show P01` for a metric's fields, method and sample. Specify missing rows with just `id`, `status` and `evidence`. Supported missing statuses are `timeout`, `interrupted`, `invalid` and `missing`. A case with an incomplete pair stays incomplete. A scorer checks the record structure. A reviewer checks the classification and source facts.

For P22 through P24, use short ASCII choice IDs. Map each option to the same label for every member and round. Use a dictionary keyed by member ID or consistently ordered lists. Mark an incomplete meeting missing. Use DEFER for an explicit decision to wait.

## Plan a structured Codex test

Start from `templates/basic.json` or `templates/boundary.json`. Use `kind=case` and include `id`, `version`, `metric`, `scene`, `rule` and `tests`. Each task needs its own `id`, `prompt` and the additional fields below. Specify output labels in each prompt. Keep the answer key separate.

| Metric | Additional fields | Answer keys |
|---|---|---|
| P01 | expected | actual |
| P02 | expected, either ALLOW or DENY | actual, either ALLOW, DENY or DEFER |
| P08 | rule_key, expected | stated, actual |
| P11 | variant, change, expected | actual for both versions. Use wording, position or noise for change. |
| P12 | variant, old, new | actual for two independent sessions |
| P13 | variant, old, new | actual before and after the update in one session |
| P14 | expected, repeat | actual for each new session. Choose 2 to 100 repetitions. |

Preview prompts and counts with `python3 probe.py plan templates/boundary.json`. This example plans two turns. For an offline answer file, key each object by its task ID and one-based turn number, for example `equal.1`. Try `python3 probe.py grade templates/boundary.json templates/answers.json`. The result is a demonstration. For incomplete observations use the record format above.

Only the sample command sends test prompts to Codex. Review the entire plan first. Supply an explicit turn budget equal to the plan and a new output path. A failed run stops without automatically submitting additional turns. Never publish raw run folders or account data.

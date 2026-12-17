"""Offline comparisons of reviewed work. Case descriptions are never commands."""
from collections import Counter
import json

from common import ROOT, need, read, sha, write
from scoring import FAILURES, NAME, V, label, score


def start():
    return {
        "state": "need_one_case",
        "cause": "undetermined",
        "first_step": "Look for one recent task with a clear acceptance check and a correction or failed review.",
        "if_unavailable": "Which recent task made you step in, and what did you have to do?",
        "test_prompts_sent": 0,
    }


def alias(value):
    return (type(value) is str and NAME.fullmatch(value) is not None
            and value.casefold() not in {"unknown", "none", "missing", "tbd", "na", "n.a."})


def fingerprint(plan):
    return sha(json.dumps(plan, sort_keys=True, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode("utf-8"))


def settings(plan):
    """A run changes one declared condition relative to the current setup."""
    fields = {"version", "kind", "scene", "rule", "conditions", "model", "workflow",
              "change", "revised_workflow", "other_model", "cases"}
    need(type(plan) is dict and set(plan) == fields, "Check the plan fields in the guide.")
    need(plan["version"] == V and plan["kind"] in ("example", "observation"), "Invalid plan format.")
    need(all(label(plan[k]) for k in ("scene", "rule")), "Record the task and acceptance rule.")
    need(all(alias(plan[k]) for k in ("conditions", "workflow", "model")),
         "Specify stable local aliases for the original setup.")
    cases = plan["cases"]
    need(type(cases) is dict and cases and all(alias(k) for k in cases)
         and len({k.casefold() for k in cases}) == len(cases)
         and all(v in ("original", "control", "fresh") for v in cases.values())
         and "original" in cases.values(), "Identify the original task and each additional case.")
    model, workflow = plan["model"], plan["workflow"]
    variants = {"current": (model, workflow)}
    updated, other = plan["revised_workflow"], plan["other_model"]
    if updated is not None:
        need(alias(updated) and updated.casefold() != workflow.casefold() and label(plan["change"]),
             "Describe one workflow change with a distinct revision.")
        variants["changed"] = (model, updated)
    else:
        need(plan["change"] is None, "Name the revised workflow or omit the change.")
    if other is not None:
        need(alias(other) and other.casefold() != model.casefold(), "Use a distinct model or leave it null.")
        variants["comparison"] = (other, workflow)
    need(len(variants) > 1, "Plan one change or supply a matched model comparison.")
    return variants


def sheet(plan):
    variants = settings(plan)
    rows = []
    for i, case in enumerate(plan["cases"]):
        order = list(variants)
        if i % 2:
            order.reverse()
        for arm in order:
            rows.append(dict(case=case, arm=arm, model=None, workflow=None, conditions=None,
                             status="missing", evidence=None, interventions=None))
    return dict(plan_sha256=fingerprint(plan), records=rows)


def prepare(plan, folder):
    blank = sheet(plan)
    folder.mkdir(parents=True, exist_ok=False)
    write(folder / "plan.json", plan, "x")
    write(folder / "results.json", blank, "x")
    return dict(state="planned", kind=plan["kind"], cause="undetermined",
                cases=len(plan["cases"]), planned_records=len(blank["records"]),
                test_prompts_sent=0,
                next_step="Record the first outcome of each task under its actual conditions. Keep missing rows.")


def validate(plan, results):
    variants = settings(plan)
    need(type(results) is dict and set(results) == {"plan_sha256", "records"}
         and results["plan_sha256"] == fingerprint(plan), "The results belong to a different plan.")
    expected = {(key, arm) for key in plan["cases"] for arm in variants}
    fields = {"case", "arm", "model", "workflow", "conditions", "status", "evidence", "interventions"}
    need(type(results["records"]) is list, "Use an array of observations.")
    table, evidence = {}, set()
    for row in results["records"]:
        need(type(row) is dict and set(row) == fields, "Unexpected observation fields.")
        need(alias(row["case"]) and type(row["arm"]) is str, "Invalid case or comparison name.")
        key = row["case"], row["arm"]
        need(key in expected and key not in table, "Duplicate or unplanned observation.")
        status = row["status"]
        need(type(status) is str and status in FAILURES | {"pass", "fail"}, "Unknown outcome.")
        actual = row["model"], row["workflow"], row["conditions"]
        required = (*variants[row["arm"]], plan["conditions"])
        need(actual == required or (status == "missing" and actual == (None, None, None)),
             "The recorded setup differs from the plan. Separate unrelated changes before comparing.")
        ref, count = row["evidence"], row["interventions"]
        if status != "missing" or ref is not None:
            need(alias(ref) and ref.casefold() not in evidence,
                 "Each result needs a distinct local evidence reference.")
            evidence.add(ref.casefold())
        need(count is None or (status in ("pass", "fail") and type(count) is int and count >= 0),
             "Enter a nonnegative intervention count for a completed task or leave it null.")
        table[key] = row
    need(set(table) == expected, "Keep every planned row, including missing observations.")
    return table


def comparison(plan, table, arm):
    """Report changes for the same tasks under the same acceptance check."""
    groups = {k: [] for k in ("recovered", "regressed", "still_failed", "still_passed", "incomplete")}
    changes = {(False, True): "recovered", (True, False): "regressed",
               (False, False): "still_failed", (True, True): "still_passed"}
    pairs = []
    counts = []
    for case in plan["cases"]:
        a, b = table[case, "current"], table[case, arm]
        if a["status"] in FAILURES or b["status"] in FAILURES:
            groups["incomplete"].append(case)
            pairs.append(dict(id=case, evidence="Incomplete comparison", status="missing"))
            continue
        before, after = a["status"] == "pass", b["status"] == "pass"
        groups[changes[before, after]].append(case)
        pairs.append(dict(id=case, evidence=a["evidence"] + " / " + b["evidence"],
                          old_version="current", new_version=arm, before=before, after=after))
        if a["interventions"] is not None and b["interventions"] is not None:
            counts.append((a["interventions"], b["interventions"]))
    measured = score(dict(version=V, metric="P15", kind=plan["kind"], id="comparison",
                          scene=plan["scene"], rule=plan["rule"], setup=arm,
                          input="Same tasks and acceptance checks", records=pairs,
                          planned_ids=list(plan["cases"])))
    # A local count covers only pairs with explicit counts on both sides.
    effort = dict(pairs=len(counts), current=sum(a for a, _ in counts) if counts else None,
                  alternative=sum(b for _, b in counts) if counts else None)
    return dict(**groups, paired_interventions=effort, complete_pairs=measured["observed"],
                planned_pairs=measured["planned"], P15=measured["results"])


def workflow_finding(plan, result):
    def has(group, role):
        return any(plan["cases"][key] == role for key in result[group])

    if result["regressed"]:
        return "hold_new_failures", "Investigate each new failure before adopting this change."
    if result["incomplete"]:
        return "incomplete", "Resolve the missing comparisons. Keep the original outcomes."
    if not has("recovered", "original") and not has("still_failed", "original"):
        return "not_reproduced", "The original problem did not recur. Check the starting conditions."
    if not has("recovered", "original"):
        return "original_still_failed", "Check tools, access and the acceptance rule. The cause remains open."
    if result["still_failed"]:
        return "partial_recovery", "Review the remaining failures separately."
    if not has("still_passed", "control"):
        return "needs_control", "Check a nearby task that previously worked."
    if not has("recovered", "fresh"):
        return "needs_fresh_evidence", "Check an unseen task where the original workflow also struggles."
    return "improved_on_tested_cases", "Consider the change for this scope. Monitor the next comparable task."


def original_findings(plan, table, variants):
    """Keep evidence about the reported task separate from other tasks."""
    findings = {}
    for key, role in plan["cases"].items():
        if role != "original":
            continue
        base = table[key, "current"]["status"]
        if base != "fail":
            findings[key] = "not_reproduced" if base == "pass" else "missing_baseline"
            continue
        observed = [arm for arm in ("changed", "comparison")
                    if arm in variants and table[key, arm]["status"] == "pass"]
        if len(observed) == 2:
            findings[key] = "both_alternatives_passed"
        elif observed == ["changed"]:
            findings[key] = "revised_workflow_passed"
        elif observed == ["comparison"]:
            findings[key] = "other_model_passed_under_original_workflow"
        else:
            findings[key] = "unresolved"
    return findings


def report(plan, results):
    table = validate(plan, results)
    variants = settings(plan)
    out = dict(kind=plan["kind"], test_prompts_sent=0,
               original_cases=original_findings(plan, table, variants),
               evidence="synthetic" if plan["kind"] == "example" else "reviewer_recorded",
               current=dict(Counter(table[case, "current"]["status"] for case in plan["cases"])),
               workflow={"finding": "not_tested"}, model={"finding": "no_matched_comparison"},
               limits="Results describe the recorded cases. A remaining failure cannot establish a model limit.")
    if "changed" in variants:
        result = comparison(plan, table, "changed")
        finding, action = workflow_finding(plan, result)
        out["workflow"] = dict(finding=finding, next_step=action, **result)
    if "comparison" in variants:
        result = comparison(plan, table, "comparison")
        if result["incomplete"]:
            finding = "incomplete"
        elif result["recovered"] or result["regressed"]:
            finding = "different_results_under_same_workflow"
        else:
            finding = "no_difference_observed"
        out["model"] = dict(finding=finding, **result)
    if plan["kind"] == "observation":
        # Keep project aliases in the private plan. IDs stay stable when JSON keys are reordered.
        names = {key: f"case-{n:02d}" for n, key in enumerate(sorted(plan["cases"]), 1)}
        out["original_cases"] = {names[key]: value for key, value in out["original_cases"].items()}
        for section in ("workflow", "model"):
            for group, cases in out[section].items():
                if isinstance(cases, list):
                    out[section][group] = sorted(names[key] for key in cases)
    return out


def diagnose(folder=None, example=False):
    if example:
        folder = ROOT / "templates" / "review"
        plan = read(folder / "plan.json")
        need(plan["kind"] == "example", "The demonstration must remain synthetic.")
    elif folder is not None:
        plan = read(folder / "plan.json")
    else:
        return start()
    return report(plan, read(folder / "results.json"))

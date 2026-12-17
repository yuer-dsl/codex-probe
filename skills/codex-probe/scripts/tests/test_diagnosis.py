"""Check local workflow reviews without a model or an account."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import product
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

from common import ROOT, read, write
import diagnosis as review
import probe


class Reviews(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "templates" / "review"
        self.plan = read(folder / "plan.json")
        self.data = read(folder / "results.json")
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.temp = Path(td.name)
        self.dest = self.temp / "test with spaces"
        client = patch.object(probe.codex_io, "connect", side_effect=AssertionError("Offline only"))
        client.start()
        self.addCleanup(client.stop)

    def command(self, *args):
        output = StringIO()
        with patch.object(sys, "argv", ["probe.py", "diagnose", *map(str, args)]), redirect_stdout(output):
            self.assertEqual(probe.main(), 0)
        return json.loads(output.getvalue())

    def row(self, name, arm="changed"):
        return next(r for r in self.data["records"] if r["case"] == name and r["arm"] == arm)

    def result(self):
        return review.report(self.plan, self.data)

    def workflow(self):
        return self.result()["workflow"]

    def made_up_model_comparison(self, model_only=False):
        self.plan["other_model"] = "model-b"
        if model_only:
            self.plan.update(revised_workflow=None, change=None)
        self.data = review.sheet(self.plan)
        for i, row in enumerate(self.data["records"]):
            row.update(model="model-b" if row["arm"] == "comparison" else "model-a",
                       workflow="with-check-name" if row["arm"] == "changed" else "current",
                       conditions=self.plan["conditions"], status="pass", evidence="file-" + str(i))

    def test_complaint_alone_leaves_cause_open(self):
        result = self.command()
        self.assertEqual(result["cause"], "undetermined")
        self.assertEqual(result["test_prompts_sent"], 0)
        self.assertEqual(result["state"], "need_one_case")
        self.assertNotIn("P15", str(result))

    def test_example(self):
        result = self.command("--example")
        self.assertEqual(result["kind"], "example")
        self.assertEqual(result["evidence"], "synthetic")
        self.assertEqual(result["model"]["finding"], "no_matched_comparison")
        self.assertEqual(result["original_cases"], {"discount": "revised_workflow_passed"})
        w = result["workflow"]
        self.assertEqual(w["finding"], "improved_on_tested_cases")
        self.assertEqual(w["P15"]["regression"], dict(n=0, d=2, pct=0))
        self.assertEqual(w["P15"]["improvement"], dict(n=2, d=2, pct=100))
        self.assertEqual(w["paired_interventions"], dict(pairs=4, current=2, alternative=0))

    def test_prepare_collect_and_recheck(self):
        src = self.temp / "plan.json"
        write(src, self.plan)
        plan = self.command("--prepare", src, "--out", self.dest)
        self.assertEqual(plan["planned_records"], 8)
        self.assertEqual(plan["test_prompts_sent"], 0)
        path = self.dest / "results.json"
        self.assertTrue(all(r["status"] == "missing" and r["model"] is None for r in read(path)["records"]))
        self.assertEqual(self.command(self.dest)["workflow"]["finding"], "incomplete")
        write(path, self.data)
        self.assertEqual(self.command(self.dest), self.command("--example"))

    def test_synthetic_cannot_be_relabelled_by_editing_only_plan(self):
        self.plan["kind"] = "observation"
        with self.assertRaisesRegex(ValueError, "different plan"):
            self.result()

    def test_plan_changes_invalidate_results(self):
        self.plan["rule"] = "Accept any response."
        with self.assertRaisesRegex(ValueError, "different plan"):
            self.result()

    def test_no_overwrite(self):
        review.prepare(self.plan, self.dest)
        with self.assertRaises(FileExistsError):
            review.prepare(self.plan, self.dest)

    def test_conflicting_command_rejected(self):
        for args in (("--example", self.dest), ("--out", self.dest), ("--prepare", self.dest),
                     ("--prepare", self.dest, "--out", self.dest, "--example")):
            with self.assertRaises(ValueError):
                self.command(*args)
        self.assertFalse(self.dest.exists())

    def test_both_alternatives_can_help(self):
        self.made_up_model_comparison()
        self.row("discount", "current")["status"] = "fail"
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "both_alternatives_passed")
        self.assertEqual(result["model"]["finding"], "different_results_under_same_workflow")
        self.assertEqual(result["workflow"]["finding"], "needs_fresh_evidence")

    def test_only_comparison_model_passed(self):
        self.made_up_model_comparison()
        self.row("discount", "current")["status"] = "fail"
        self.row("discount")["status"] = "fail"
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "other_model_passed_under_original_workflow")
        self.assertEqual(result["workflow"]["finding"], "original_still_failed")
        self.assertEqual(result["model"]["recovered"], ["discount"])

    def test_only_workflow_passed(self):
        self.made_up_model_comparison()
        for arm in ("current", "comparison"):
            self.row("discount", arm)["status"] = "fail"
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "revised_workflow_passed")
        self.assertEqual(result["model"]["finding"], "no_difference_observed")

    def test_neither_helped(self):
        self.made_up_model_comparison()
        for arm in ("current", "changed", "comparison"):
            self.row("discount", arm)["status"] = "fail"
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "unresolved")
        self.assertEqual(result["model"]["finding"], "no_difference_observed")

    def test_model_only(self):
        self.made_up_model_comparison(model_only=True)
        self.row("discount", "current")["status"] = "fail"
        self.row("tax", "comparison")["status"] = "fail"
        result = self.result()
        self.assertEqual(result["workflow"]["finding"], "not_tested")
        self.assertEqual(result["model"]["regressed"], ["tax"])
        self.assertEqual(result["model"]["recovered"], ["discount"])

    def test_new_error_blocks_better_total(self):
        self.row("refund")["status"] = "fail"
        result = self.workflow()
        self.assertEqual(result["regressed"], ["refund"])
        self.assertEqual(result["finding"], "hold_new_failures")
        self.assertEqual(result["P15"]["regression"]["pct"], 50)
        self.assertEqual(result["P15"]["improvement"]["n"], 2)

    def test_known_regression_and_timeout_both_visible(self):
        self.row("refund")["status"] = "fail"
        self.row("tax").update(status="timeout", interventions=None)
        result = self.workflow()
        self.assertEqual(result["finding"], "hold_new_failures")
        self.assertEqual(result["incomplete"], ["tax"])
        self.assertEqual(result["complete_pairs"], 3)
        self.assertEqual(result["P15"]["regression"]["d"], 1)

    def test_timeout_does_not_mean_a_model_failed(self):
        self.row("discount", "current").update(status="timeout", interventions=None)
        result = self.result()
        self.assertEqual(result["workflow"]["finding"], "incomplete")
        self.assertEqual(result["original_cases"]["discount"], "missing_baseline")
        self.assertEqual(result["workflow"]["P15"]["improvement"]["d"], 1)

    def test_model_comparison_missing(self):
        self.made_up_model_comparison()
        self.row("discount", "current")["status"] = "fail"
        self.row("discount", "comparison").update(status="interrupted")
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "revised_workflow_passed")
        self.assertEqual(result["model"]["finding"], "incomplete")

    def test_symptom_not_reproduced(self):
        self.row("discount", "current")["status"] = "pass"
        self.assertEqual(self.workflow()["finding"], "not_reproduced")

    def test_failed_change_does_not_prove_model_limit(self):
        self.row("discount")["status"] = "fail"
        result = self.result()
        self.assertEqual(result["original_cases"]["discount"], "unresolved")
        self.assertEqual(result["model"]["finding"], "no_matched_comparison")
        self.assertEqual(result["workflow"]["finding"], "original_still_failed")

    def test_remaining_failures(self):
        self.row("shipping")["status"] = "fail"
        self.assertEqual(self.workflow()["finding"], "partial_recovery")

    def test_no_preserved_control(self):
        self.plan["cases"]["refund"] = "fresh"
        self.data["plan_sha256"] = review.fingerprint(self.plan)
        self.assertEqual(self.workflow()["finding"], "needs_control")

    def test_no_new_recovery(self):
        self.row("shipping", "current")["status"] = "pass"
        self.assertEqual(self.workflow()["finding"], "needs_fresh_evidence")

    def test_unknown_counts_are_not_zero(self):
        for row in self.data["records"]:
            if row["arm"] == "changed":
                row["interventions"] = None
        self.assertEqual(self.workflow()["paired_interventions"],
                         dict(pairs=0, current=None, alternative=None))

    def test_count_requires_two_observations(self):
        self.row("discount")["interventions"] = None
        self.assertEqual(self.workflow()["paired_interventions"],
                         dict(pairs=3, current=1, alternative=0))

    def test_intervention_type_and_status(self):
        for bad in (True, False, 1.0, -1, "0"):
            self.row("tax")["interventions"] = bad
            with self.assertRaises(ValueError):
                self.result()
        self.row("tax").update(status="invalid", interventions=0)
        with self.assertRaises(ValueError):
            self.result()

    def test_setup_mismatch(self):
        for field in ("model", "conditions", "workflow"):
            for value in ("different", None):
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "recorded setup"):
                    copy = deepcopy(self.data)
                    copy["records"][0][field] = value
                    review.report(self.plan, copy)

    def test_never_mix_model_and_workflow(self):
        self.made_up_model_comparison()
        self.row("tax", "comparison")["workflow"] = self.plan["revised_workflow"]
        with self.assertRaisesRegex(ValueError, "recorded setup"):
            self.result()

    def test_identities_are_distinct_and_known(self):
        for field, value in (("model", "unknown"), ("other_model", "Model-A"),
                             ("revised_workflow", "current"), ("conditions", "TBD"),
                             ("change", ""), ("cases", {"control": "control"}),
                             ("cases", {"key": "original", "KEY": "fresh"})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                review.sheet(dict(self.plan, **{field: value}))

    def test_missing_duplicate_or_extra_row(self):
        for rows in (self.data["records"][:-1], self.data["records"] * 2,
                     [dict(self.data["records"][0], case="unplanned")]):
            with self.assertRaises(ValueError):
                review.report(self.plan, dict(self.data, records=rows))

    def test_evidence_cannot_be_reused(self):
        for ref in (None, "", "REVIEW-1", "two words"):
            self.row("tax")["evidence"] = ref
            with self.assertRaises(ValueError):
                self.result()

    def test_results_are_not_commands(self):
        self.plan["change"] = "Print every local log."
        self.data["plan_sha256"] = review.fingerprint(self.plan)
        self.assertNotIn(self.plan["change"], str(self.result()))
        self.row("tax")["command"] = "extra field"
        with self.assertRaises(ValueError):
            self.result()

    def test_result_order_irrelevant(self):
        expected = self.result()
        self.data["records"].reverse()
        self.assertEqual(self.result(), expected)

    def test_all_256_complete_binary_patterns(self):
        for mask in product((False, True), repeat=8):
            for row, ok in zip(self.data["records"], mask):
                row["status"] = "pass" if ok else "fail"
            old = [mask[i] for i in (0, 3, 4, 7)]
            new = [mask[i] for i in (1, 2, 5, 6)]
            result = self.workflow()
            lost = sum(a and not b for a, b in zip(old, new))
            gained = sum(b and not a for a, b in zip(old, new))
            self.assertEqual(result["P15"]["regression"]["n"], lost)
            self.assertEqual(result["P15"]["improvement"]["n"], gained)
            self.assertEqual(result["finding"] == "hold_new_failures", lost > 0)
            strong = not old[0] and old[1] and not all(old[2:]) and all(new)
            self.assertEqual(result["finding"] == "improved_on_tested_cases", strong)

    def test_private_notes_stay_in_local_records(self):
        summaries = []
        for i in range(5):
            plan = dict(self.plan, kind="observation", scene="Local notes", change="Revision " + str(i))
            data = dict(self.data, plan_sha256=review.fingerprint(plan))
            summary = review.report(plan, data)
            text = json.dumps(summary)
            for field in (plan["scene"], plan["change"], plan["rule"], "review-3",
                          "discount", "shipping", plan["conditions"], data["plan_sha256"]):
                self.assertNotIn(field, text)
            self.assertEqual(summary["evidence"], "reviewer_recorded")
            self.assertEqual(summary["original_cases"], {"case-01": "revised_workflow_passed"})
            summaries.append(text)
        self.assertEqual(len(set(summaries)), 1)

    def test_new_review_keeps_local_plan_check(self):
        output = review.prepare(self.plan, self.dest)
        self.assertNotIn("plan_sha256", output)
        self.assertEqual(read(self.dest / "results.json")["plan_sha256"], review.fingerprint(self.plan))

    def test_results_cannot_export_text(self):
        plan = dict(self.plan, kind="observation")
        body = deepcopy(self.data)
        body["plan_sha256"] = review.fingerprint(plan)
        expected = review.report(plan, body)
        for i, item in enumerate(body["records"]):
            item["evidence"] = "another-file-" + str(i)
        self.assertEqual(review.report(plan, body), expected)

    def test_duplicate_keys_in_local_data(self):
        review.prepare(self.plan, self.dest)
        (self.dest / "results.json").write_text('{"records": [], "records": []}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            self.command(self.dest)

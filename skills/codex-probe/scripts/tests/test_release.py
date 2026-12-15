"""Checks on the public interface and the values used in the guide."""
from pathlib import Path
from unittest import TestCase
from common import ROOT, read
from intake import find, issue_draft
from scoring import score, REGISTRY
from runner import KEYS, plan


class PublicExamples(TestCase):
    def test_first_response(self):
        self.assertEqual(find("first response")[0]["id"], "P01")
        self.assertEqual(find("same question")[0]["id"], "P14")
        self.assertEqual(find("first answer")[0]["id"], "P01")

    def test_business_question(self):
        data = read(ROOT / "templates/first-response.json")
        out = score(data)
        self.assertEqual(out["results"]["first_response_pass"], dict(n=8,d=10,pct=80.0))
        self.assertEqual(out["missing"], dict(timeout=1))

    def test_supported_plans(self):
        self.assertEqual(set(KEYS), {"P01","P02","P08","P11","P12","P13","P14"})
        self.assertEqual(plan(read(ROOT / "templates/basic.json"))["turns"],1)

    def test_service_categories(self):
        data=read(ROOT / "examples/P17.json")
        rates=score(data)["results"]["s1"]
        self.assertEqual(rates["same_steps"]["n"],1)
        self.assertEqual(rates["same_service"]["n"],3)

    def test_each_metric_has_fields(self):
        for mid, definition in REGISTRY.items():
            data = read(ROOT / "examples" / (mid + ".json"))
            keys=set(data["records"][0])-{"id","status","evidence"}
            self.assertEqual(set(definition["fields"]),keys)
            self.assertTrue(definition["method"].strip())

    def test_proposal_stays_a_draft(self):
        body = issue_draft(read(ROOT / "templates/proposal.json"))
        self.assertTrue(body.startswith("# NEW"))
        self.assertIn("unpublished", body)


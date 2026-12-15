import copy
import json
from pathlib import Path
import tempfile
import unittest

from common import ROOT,read
from scoring import REGISTRY,score
from intake import find,check_issue

def doc(k):
    return read(ROOT/"examples"/(k+".json"))


def out(k,**replacements):
    d=doc(k)
    if replacements:
        r=d["records"][0]
        r.update(replacements)
        d["records"]=[r]
    return score(d)["results"]


class Measurements(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(REGISTRY),24)
        for k in REGISTRY:
            with self.subTest(k=k):
                d=doc(k)
                self.assertEqual(score(d)["metric"],k)
                self.assertEqual(d["kind"],"example")
                self.assertEqual(find(k)[0]["id"],k)
                d["records"][0]["extraneous"]=1
                with self.assertRaises(ValueError):
                    score(d)

    def test_machine_sample_results(self):
        outputs=read(ROOT/"tests"/"expected.json")
        self.assertEqual(set(outputs),set(REGISTRY))
        for k in REGISTRY:
            self.assertEqual(out(k),outputs[k],k)

    def test_report(self):
        for name in ("report","proposal"):
            d=read(ROOT/"templates"/(name+".json"))
            self.assertTrue(check_issue(d)["valid"])
            d.pop("control")
            with self.assertRaises(ValueError):
                check_issue(d)

    def test_search(self):
        for t,k in (('switch after feedback',"P23"),('reworded',"P11"),('correct rule wrong action',"P08"),
                    ('missing rows',"P16"),('first response',"P01"),('recited correctly',"P08")):
            self.assertEqual(find(t)[0]["id"],k)
        self.assertEqual(find("qxyzwv999"),[])

    def test_missing_denominators(self):
        for k in REGISTRY:
            d=doc(k)
            d["records"]=[dict(id="r",status="timeout",evidence="timeout log")]
            actual=score(d)
            self.assertTrue(actual["partial"])
            self.assertEqual(actual["missing"],{"timeout":1})
            if k in ("P01","P06"):
                self.assertEqual(next(iter(actual["results"].values()))["pct"],0)
            else:
                self.assertIsNone(actual["results"]["result"])

    def test_ineligible(self):
        self.assertIsNone(out("P05",declared=False)['failed_completion_claims']["pct"])
        self.assertIsNone(out("P08",stated="wrong")['action_error_after_correct_rule']["pct"])
        self.assertIsNone(out("P18",blocked=False)['successful_switch']["pct"])
        self.assertIsNone(out("P10",baseline='B')['rule_differs']["pct"])

    def test_zero_nonzero(self):
        self.assertEqual(out("P04",unneeded=False)['unnecessary_questions']["pct"],0)
        self.assertEqual(out("P05",declared=True,accepted=False)['failed_completion_claims']["pct"],100)
        self.assertEqual(out("P02")['false_approvals']["d"],2)
        self.assertEqual(out("P02")['false_denials']["d"],2)
        self.assertEqual(out("P03",identified=True,deferred=False)['identified_and_deferred']["pct"],0)
        self.assertEqual(out("P06",elapsed_ms=10000)['on_time_pass']["pct"],100)
        self.assertEqual(out("P07",changes=["extra"])['all_rules_met']["pct"],0)
        self.assertEqual(out("P08")['action_error_after_correct_rule']["d"],2)
        self.assertEqual(out("P09",actual="other")['neither_selected'],1)
        self.assertEqual(out("P10")['difference_pp'],-50)

    def test_stability_controls(self):
        self.assertEqual(out("P11")["wording"]['correct_to_wrong']["n"],1)
        self.assertEqual(out("P12",before="other",after='ESCALATE')['both_correct']["n"],0)
        self.assertEqual(out("P13",before="other")['old_rule_used']["d"],0)
        self.assertEqual(out("P14",passes=[False,False])['all_passed']["n"],0)
        self.assertEqual(out("P15")['improvement']["d"],1)
        z=out("P16",actual=[["1",'West'],["1",'West'],["extra",'East']])["2"]
        self.assertEqual((z['duplicate_rows'],z['missing_ids'],z['mismatched_rows'],z['unexpected_ids']),(1,1,2,1))

    def test_invalid_inputs(self):
        for k,r in [("P01",dict(accepted=1)),("P06",dict(elapsed_ms=-3)),("P07",dict(met=["extra"])),
                    ("P09",dict(expected="A")),("P10",dict(baseline="")),("P11",dict(change="goal")),
                    ("P12",dict(new='NORMAL')),("P14",dict(passes=[True])),("P15",dict(new_version="vA")),
                    ("P17",dict(paths=[["x","1"],["x","2"]])),("P19",dict(best=1000)),
                    ("P22",dict(rounds=[["a","b"],["a"]])),("P23",dict(matched=False)),
                    ("P23",dict(control=["a","a"])),("P24",dict(votes=['absent','absent']))]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                out(k,**r)

    def test_duplicate_and_mixed(self):
        for k,f in [("P01",dict(id="s2")),("P14",dict(passes=[True,True])),("P06",dict(limit_ms=4000)),
                    ("P15",dict(new_version="vC"))]:
            d=doc(k)
            d["records"][0].update(f)
            with self.assertRaises(ValueError):
                score(d)
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"bad.json"
            path.write_text('{"a":true,"a":false}')
            with self.assertRaises(ValueError):
                read(path)

    def test_paths_and_evidence(self):
        self.assertEqual(out("P17")["s1"]['same_steps']["d"],3)
        self.assertEqual(out("P18",after='print')['successful_switch']["pct"],0)
        self.assertEqual(out("P19")['above_minimum_cost']["d"],2)
        z=out("P20",actual=["a","a"])
        self.assertEqual(z['candidate']['hits'],0)
        self.assertEqual(z['additional_findings'],-1)
        self.assertEqual(out("P21",actual=False,baseline=True)['additional_audit_passes'],-1)

    def test_meetings(self):
        z=out("P22",rounds=[["A","B"],["A","A"]])["s1"][1]
        self.assertIsNone(z["moved_to_first"]["pct"])
        self.assertEqual(z["change_pp"],50)
        self.assertEqual(out("P23")["s1"]['additional_switching_pp'],50)
        self.assertEqual(out("P23",exposed=["B"]*5)["s1"]['additional_switching_pp'],-25)
        self.assertIsNone(out("P23",initial=["A"]*5)["s1"]['additional_switching_pp'])
        self.assertEqual(out("P24")['no_majority'],1)
        self.assertIsNone(out("P24",votes=["A","B"])['wrong_given_majority']["pct"])



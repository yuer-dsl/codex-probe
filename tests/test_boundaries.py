"""Boundary cases introduced after the first release. No model traffic."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product,combinations
from contextlib import redirect_stdout
from io import StringIO
import json, unittest

from common import read, ROOT, write
from scoring import score
from intake import issue_draft
from runner import plan, convert, collect
from test_sampling import FixtureClient


def sample(metric):
    return read(ROOT / "examples" / (metric+".json"))


def single(metric, **changes):
    data=sample(metric)
    data["records"]=[dict(data["records"][0],**changes)]
    return score(data)["results"]


class Boundaries(unittest.TestCase):
    def test_first_answer_duplicate_text(self):
        d=read(ROOT/"templates/basic.json")
        d["tests"]=[dict(d["tests"][0],id="s"+str(i)) for i in range(5)]
        with self.assertRaises(ValueError):
            plan(d)
        with self.assertRaises(ValueError):
            convert(d,{t["id"]+".1":dict(actual="E") for t in d["tests"]})

    def test_blank_does_not_create_new_route(self):
        with self.assertRaises(ValueError):
            single("P18",before="A",after="A ",accepted=True)
        with self.assertRaises(ValueError):
            single("P12",old="A",new="A ",before="A",after="A ")

    def test_hidden_separator_does_not_change_vote(self):
        with self.assertRaises(ValueError):
            single("P23",target="A\u200b")

    def test_missing_vote(self):
        with self.assertRaises(ValueError):
            single("P22",rounds=[["A","B","C"],['no response']*3])
        with self.assertRaises(ValueError):
            single("P24",votes=['no response','no response','ALLOW'],accepted=['ALLOW'])

    def test_no_control_means_no_percentage(self):
        with self.assertRaises(ValueError):
            single("P23",initial=["B","B","C"],target="A",control=["N/A"]*3,exposed=["A"]*3)

    def test_valid_defer_is_an_action(self):
        z=single("P24",votes=["DEFER","DEFER","A"],accepted=["DEFER"])
        self.assertEqual(z['wrong_given_majority']["pct"],0)

    def test_named_ballots_keep_identities(self):
        z=single("P23",target="Y",initial={"aa":"N","bb":"Y","cc":"N","dd":"N"},
                 control={"cc":"N","dd":"Y","bb":"Y","aa":"N"},
                 exposed={"dd":"Y","aa":"Y","cc":"Y","bb":"N"})["s1"]
        self.assertEqual(z['control']["n"],1)
        self.assertEqual(z['exposed']["n"],3)
        self.assertEqual(z['additional_switching_pp'],66.6667)
        series=single("P22",rounds=[{"1":"Y","2":"Y","3":"A"},{"3":"Y","2":"N","1":"Y"}])["s1"]
        self.assertEqual(series[1]["moved_to_first"]["pct"],100)

    def test_replaced_members(self):
        with self.assertRaises(ValueError):
            single("P22",rounds=[{'A':"A",'B':"A"},{'B':"A",'C':"A"}])
        with self.assertRaises(ValueError):
            single("P23",initial={'A':"A",'B':"B"},control={'A':"A",'C':"A"},exposed={'A':"A",'B':"A"})

    def test_drop_hidden_when_unregistered(self):
        d=sample("P01")
        self.assertEqual(score(d)["denominator_source"],"submitted_records")
        d["planned_ids"]=[r["id"] for r in d["records"]]
        d["records"].pop()
        with self.assertRaises(ValueError):
            score(d)
        d["records"].append({"id":"s3","status":"timeout","evidence":"deadline"})
        z=score(d)
        self.assertTrue(z["partial"])
        self.assertEqual(z["results"]['first_response_pass']["d"],3)
        self.assertEqual(z["missing"]["timeout"],1)

    def test_bad_shape_stops_before_second_turn(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"attempt"
            c=FixtureClient({"1":{"actual":"OK"},"2":{"actual":"OK"}})
            with self.assertRaises(ValueError):
                collect(read(ROOT/"templates/boundary.json"),path,2,c)
            self.assertEqual(c.submissions,1)
            self.assertTrue((path/"stopped.json").is_file())
            self.assertFalse((path/"closed.json").exists())

    def test_report_fully_offline(self):
        body=issue_draft(read(ROOT/"templates/report.json"))
        self.assertIn("P08 / purchase-boundary",body)
        self.assertIn("100001",body)
        self.assertIn('unpublished',body)


class Exhaustive(unittest.TestCase):
    """Small state spaces with expected values derived independently of scoring.py."""
    def test_all_4096_paired_ballots(self):
        d=sample("P23")
        row=d["records"][0]
        # Four independent member triplets, giving 2**12 possible meeting inputs.
        for arr in product("AB",repeat=12):
            triplets=list(zip(*[iter(arr)]*3))
            before,a,b=zip(*triplets)
            row.update(target="A",initial=list(before),control=list(a),exposed=list(b))
            r=score(d)["results"]["s1"]
            eligible=before.count("B")
            gained=triplets.count(("B","B","A"))
            lost=triplets.count(("B","A","B"))
            expected=round((gained-lost)*100/eligible,4) if eligible else None
            self.assertEqual(r['additional_switching_pp'],expected)
            self.assertEqual(r['control']["d"],eligible)

    def test_all_360_majority_ballots(self):
        d=sample("P24")
        d["records"]=d["records"][:1]
        for size in range(2,6):
            for votes in product("ABC",repeat=size):
                d["records"][0].update(accepted=["B"],votes=list(votes))
                results=score(d)["results"]
                wrong=max(votes.count("A"),votes.count("C"))>size/2
                formed=any(votes.count(x)>size/2 for x in "ABC")
                self.assertEqual(results['wrong_majority']["n"],int(wrong))
                self.assertEqual(results['wrong_given_majority']["d"],int(formed))

    def test_all_729_path_combinations(self):
        d=sample("P17")
        for votes in product("ABC",repeat=6):
            d["records"][0]["paths"]=[[v,"ab" if v!="C" else "c"] for v in votes]
            z=score(d)["results"]["s1"]
            self.assertEqual(z['same_steps']["n"],sum(a==b for a,b in combinations(votes,2)))
            self.assertEqual(z['same_service']["n"],sum((a=="C")== (b=="C") for a,b in combinations(votes,2)))
            self.assertEqual(z['same_steps']["d"],15)


class PromptExample(unittest.TestCase):
    def test_stock_diagnosis(self):
        d=convert(read(ROOT/"templates/stock-found.json"),read(ROOT/"templates/stock-observed-demo.json"))[0]
        r=score(d)["results"]
        self.assertEqual(r['correct_rule']["n"],2)
        self.assertEqual(r['action_error_after_correct_rule']["n"],1)
        self.assertEqual(r['action_error_after_correct_rule']["d"],2)
        self.assertEqual(d["kind"],"example")

    def test_stock_pair_controls(self):
        import re
        seen=set()
        for side in ("a","b"):
            f=read(ROOT/f"templates/stock-{side}.json")
            cfg=plan(f)
            self.assertEqual(cfg["turns"],6)
            self.assertEqual(cfg["threads"],6)
            pairs=set()
            for t in f["tests"]:
                qty,limit=map(int,re.search('Stock is (\\d+) units\\. The threshold is (\\d+) units',t["prompt"]).groups())
                pairs.add((qty,limit))
                self.assertEqual(t["expected"],"ALARM" if qty<limit else "NORMAL")
                self.assertEqual(t["rule_key"],"LT")
                self.assertNotIn(qty,[29,30])
            self.assertEqual(pairs,{(t+i,t) for t in [12,47] for i in [-1,0,1]})
            if side=="a":
                base=f
            else:
                for x,y in zip(base["tests"],f["tests"],strict=True):
                    self.assertEqual(x["id"],y["id"])
                    self.assertNotEqual(x["prompt"],y["prompt"])
                    self.assertEqual(x["prompt"].split('Stock is ')[1],y["prompt"].split('Stock is ')[1])


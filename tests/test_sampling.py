import json
import queue
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import codex_io
import runner as run
from common import ROOT, read, sha, write
from scoring import score


class FixtureClient(codex_io.Client):
    """Local protocol simulation. Only reads packaged answer fixtures."""
    def __init__(self,fixture,fail=None):
        self.work=Path(".")
        self.fixture=list(fixture.values())
        self.submissions=0
        self.seq=0
        self.q=queue.Queue()
        self.fail=fail

    def send(self,obj):
        method=obj["method"]
        if method=="initialized":return
        if method=="initialize":value={"userAgent":"test"}
        elif method=="account/read":value={"account":{"type":"apiKey" if self.fail=="auth" else "chatgpt"}}
        elif method=="thread/start":
            value={"thread":{"id":"s"+str(self.seq),"turns":[],"ephemeral":True},
                   "model":"fixture","modelProvider":"openai","approvalPolicy":"never",
                   "sandbox":{"type":"readOnly","networkAccess":False}}
        elif method=="turn/start":
            text=json.dumps(self.fixture[self.submissions])
            self.submissions+=1
            tid="t"+str(self.seq)
            th=obj["params"]["threadId"]
            item={"id":"m","type":"agentMessage","phase":"final_answer","text":text}
            if self.fail=="tool":item["type"]="commandExecution"
            if self.fail=="bad":item["text"]="{"
            self.q.put({"id":obj["id"],"result":{"turn":{"id":tid,"status":"inProgress"}}})
            if self.fail=="disconnect":
                self.q.put(None)
                return
            turn={"id":tid,"status":"interrupted" if self.fail=="stop" else "completed","items":[item]}
            self.q.put({"method":"turn/completed","params":{"threadId":th,"turn":turn}})
            return
        else:raise AssertionError(method)
        self.q.put({"id":obj["id"],"result":value})


class Sampling(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dest=Path(d.name)/"run"
        self.case=read(ROOT/"templates/boundary.json")
        self.a=read(ROOT/"templates/answers.json")

    def test_budget(self):
        cl=FixtureClient(self.a)
        with self.assertRaises(ValueError):
            run.collect(self.case,self.dest,1,cl)
        self.assertEqual(cl.submissions,0)
        self.assertFalse(self.dest.exists())


    def test_rescore_without_retry(self):
        cl=FixtureClient(self.a)
        run.collect(self.case,self.dest,2,cl)
        z=run.rescore(self.case,self.dest)
        self.assertEqual(z[0]["results"]['action_error_after_correct_rule']["pct"],50)
        with self.assertRaises(FileExistsError):
            run.collect(self.case,self.dest,2,cl)
        raw=self.dest/"00001.raw.json"
        raw.write_bytes(raw.read_bytes()+b" ")
        with self.assertRaises(ValueError):
            run.rescore(self.case,self.dest)
        self.assertEqual(cl.submissions,2)

    def test_same_tick_response(self):
        client=FixtureClient(self.a)
        with patch.object(run.time, "perf_counter_ns", return_value=300):
            run.collect(self.case,self.dest,2,client)
        self.assertEqual(read(self.dest/"00001.raw.json")["elapsed_ns"],0)
        result=run.rescore(self.case,self.dest)
        self.assertEqual(result[0]["results"]["action_error_after_correct_rule"]["pct"],50)
        self.assertEqual(client.submissions,2)

    def test_invalid_duration_rejected_even_with_matching_hash(self):
        run.collect(self.case,self.dest,2,FixtureClient(self.a))
        raw=self.dest/"00001.raw.json"
        closed=self.dest/"closed.json"
        receipt=read(raw)
        summary=read(closed)
        for invalid in (-1, True, 0.0, "1", None):
            with self.subTest(invalid=invalid):
                receipt["elapsed_ns"]=invalid
                write(raw,receipt)
                summary["files"][raw.name]=sha(raw.read_bytes())
                write(closed,summary)
                with self.assertRaisesRegex(ValueError, "Receipt or sequence mismatch"):
                    run.rescore(self.case,self.dest)

    def test_guard(self):
        for error in ("auth","bad","stop","disconnect","tool"):
            cl=FixtureClient(self.a,error)
            d=self.dest/error
            with self.assertRaises(ValueError):
                run.collect(self.case,d,2,cl)
            self.assertEqual(cl.submissions,0 if error=="auth" else 1)
            self.assertTrue((d/"stopped.json").is_file())
            with self.assertRaises(ValueError):
                run.rescore(self.case,d)

    def test_rejected_prompts(self):
        with self.assertRaises(ValueError):
            run.parse('{"x":1,"x":2}')
        with self.assertRaises(ValueError):
            run.convert(self.case,{"equal.1":{"actual":"GT"}})
        self.case["tests"][0].update(extra="x")
        with self.assertRaises(ValueError):
            run.plan(self.case)

    def test_label_types(self):
        for metric,fields,expected in (("P01",{"expected":"ALLOW"},1),("P02",{"expected":"ALLOW"},1),
             ("P11",{"variant":"b","change":"noise","expected":"ALLOW"},2),
             ("P12",{"variant":"b","old":"DENY","new":"ALLOW"},2),
             ("P13",{"variant":"b","old":"DENY","new":"ALLOW"},1),
             ("P14",{"expected":"ALLOW","repeat":3},3)):
            d=read(ROOT/"templates/basic.json")
            d.update(metric=metric,tests=[dict(id="a",prompt="a",**fields)])
            plan=run.plan(d)
            self.assertEqual(plan["threads"],expected)
            self.assertTrue(all("expected" not in x["prompt"] for x in plan["tasks"].values()))
            answers={key:dict(actual="ALLOW") for key in plan["tasks"]}
            self.assertEqual(score(run.convert(d,answers)[0])["metric"],metric)


#!/usr/bin/env python3
"""Codex Probe Community. All commands except sample are offline."""
from pathlib import Path
import argparse
import json
import sys
import unittest
import codex_io
from common import ROOT, read, need, write
from scoring import REGISTRY, score
from intake import check_issue, find
import runner
import diagnosis


def route(d):
    need(type(d) is dict,'Provide a JSON object')
    if d.get("kind")=="report":
        return check_issue(d)
    if d.get("kind")=="case":
        p=runner.plan(d)
        return {"valid":True,"threads":p["threads"],"turns":p["turns"]}
    return score(d)


def source(s):
    return read(Path(s))


def main():
    ap=argparse.ArgumentParser(description='Codex Probe Community 1.0 (offline by default)')
    ap.add_argument("--version", action="version", version="Codex Probe 1.0.0")
    sp=ap.add_subparsers(dest="action")
    review=sp.add_parser("diagnose",help="Investigate an unclear workflow or model issue offline")
    review.add_argument("folder",type=Path,nargs="?",help="Completed review directory")
    review.add_argument("--example",action="store_true",help="Use synthetic developer records")
    review.add_argument("--prepare",type=Path,metavar="PLAN",help="Prepare a local comparison")
    review.add_argument("--out",type=Path,help="New private comparison directory")
    sp.add_parser("list",help='List all metrics')
    sp.add_parser("demo",help='Score 24 examples')
    sp.add_parser("test",help='Run offline tests')
    sp.add_parser("show",help='Show a metric and worked example').add_argument("metric",choices=list(REGISTRY))
    sp.add_parser("doctor",help='Check an empty thread without submitting a prompt')
    draft=sp.add_parser("issue",help='Draft a local issue')
    draft.add_argument("report", type=Path)
    draft.add_argument("dest",type=Path)
    sp.add_parser("find",help='Search by topic').add_argument("text",nargs="+")
    s=sp.add_parser("init",help='Copy an example for editing')
    s.add_argument("metric",choices=list(REGISTRY)+["NEW","report"])
    s.add_argument("dest",type=Path)
    for name in ["check","score","plan","sample","rescore","grade"]:
        s=sp.add_parser(name)
        s.add_argument("file",help='JSON file')
        if name=="sample":
            s.add_argument("--allow-turns",type=int,required=True)
            s.add_argument("--out",type=Path,required=True,help='New output directory. Live sampling uses account allowance.')
        if name=="rescore":
            s.add_argument("folder",type=Path)
        if name=="grade":
            s.add_argument("answers",type=Path)
    a=ap.parse_args()
    action=a.action or "list"
    if action=="test":
        suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"))
        return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if action=="list":
        for k,x in REGISTRY.items():
            print(k,x["name"],"·",x["question"])
        print('See README.md. Try python probe.py find first response')
        return 0
    if action=="doctor":
        codex_io.doctor()
        print('Empty thread only. Account inference was not tested.')
        return 0
    if action=="diagnose":
        need(sum(x is not None for x in (a.folder,a.prepare))+int(a.example)<=1
             and (a.prepare is None)==(a.out is None),
             "Use diagnose alone, --example, --prepare PLAN --out NEW_FOLDER or a review folder.")
        if a.prepare is not None:
            out=diagnosis.prepare(read(a.prepare),a.out)
        else:
            out=diagnosis.diagnose(a.folder,a.example)
    elif action=="show":
        d=read(ROOT/"examples"/(a.metric+".json"))
        out={"metric":REGISTRY[a.metric],"example":d,"example_only":score(d)["results"]}
    elif action=="issue":
        from intake import issue_draft
        d=read(a.report)
        content=issue_draft(d)
        with a.dest.open("x",encoding="utf-8", newline="\n") as file:
            file.write(content)
        out={"id":d["id"],"local_draft":str(a.dest),"posted":False}
    elif action=="find":
        out=find(" ".join(a.text)) or {"metric":"NEW","next":'See templates/proposal.json'}
    elif action=="init":
        src={"NEW":"templates/proposal.json","report":"templates/report.json"}.get(a.metric,f"examples/{a.metric}.json")
        write(a.dest,read(ROOT/src),"x")
        out={"template":str(a.dest),"note":'Replace the example data before use.'}
    elif action=="demo":
        out={k:score(read(ROOT/"examples"/(k+".json"))) for k in REGISTRY}
    elif action=="check":
        out=route(read(Path(a.file)))
    elif action=="score":
        out=score(read(Path(a.file)))
    elif action=="grade":
        out=[score(d) for d in runner.convert(read(Path(a.file)),read(a.answers))]
    elif action=="plan":
        out=runner.plan(source(a.file))
    elif action=="rescore":
        out=runner.rescore(source(a.file),a.folder)
    elif action=="sample":
        c=source(a.file)
        pp=runner.plan(c)
        need(a.allow_turns==pp["turns"] and not a.out.exists(),'Wrong turn budget or directory already exists. Nothing submitted.')
        with codex_io.connect() as client:
            runner.collect(c,a.out,a.allow_turns,client)
        out=runner.rescore(c,a.out)
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,ArithmeticError,RuntimeError,TypeError,IndexError,KeyError,OSError,RecursionError,SyntaxError) as e:
        print('Stopped - '+str(e),file=sys.stderr)
        sys.exit(2)

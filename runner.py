"""Declarative cases and budgeted Codex-only collection. No generated programs are executed."""
from pathlib import Path
from datetime import datetime, timezone
import json
import re
import time
from common import read, write, need, sha, ROOT
from scoring import V, NAME, label, atom, score
import codex_io

KEYS = {"P01":["expected"],"P02":["expected"],"P08":["rule_key","expected"],
        "P11":["change","expected"],"P12":["old","new"],"P13":["old","new"],"P14":["expected","repeat"]}


def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False).encode())


def check_case(c):
    need(type(c) is dict and set(c)=={"version","kind","id","metric","scene","rule","tests"}
         and c["version"]==V and c["kind"]=="case" and c["metric"] in KEYS
         and all(label(c[k]) for k in ("id","scene","rule")) and NAME.fullmatch(c["id"]),'Invalid case header')
    metric=c["metric"]
    need(type(c["tests"]) is list and c["tests"], 'No tasks')
    seen=set()
    designs=set()
    for t in c["tests"]:
        expected={"id","prompt",*KEYS[metric]}
        if metric in ("P11","P12","P13"):
            expected.add("variant")
        need(type(t) is dict and set(t)==expected and all(label(t[k]) for k in expected-{"repeat"}),
             'Expected fields '+" ".join(sorted(expected)))
        need(NAME.fullmatch(t["id"]) and t["id"] not in seen,'Duplicate or invalid task ID')
        seen.add(t["id"])
        q=t["prompt"].replace("\r\n","\n").strip()
        v=t.get("variant","").replace("\r\n","\n").strip()
        need((q,v) not in designs,'Repeated prompt under a different ID. Use P14 for repeat trials.')
        designs.add((q,v))
        need(all(atom(t[key]) for key in KEYS[metric] if key!="repeat"),'No padding or invisible characters in labels')
        if "variant" in t:
            need(v!=q,'Both versions are identical')
        if metric=="P02":
            need(t["expected"] in ("ALLOW","DENY"),'Invalid expected decision')
        if metric=="P11":
            need(t["change"] in ("wording","noise","position"),'Change only one factor')
        if metric in ("P12","P13"):
            need(t["old"] != t["new"],'Expected decisions must differ')
        if metric=="P14":
            need(type(t["repeat"]) is int and 2<=t["repeat"]<=100
                 and t["repeat"]==c["tests"][0]["repeat"],'Use the same repeat count from 2 to 100')
    return c


def questions(c):
    check_case(c)
    out={}
    for t in c["tests"]:
        m=c["metric"]
        prompts=[t["prompt"]]*t.get("repeat",1)
        if "variant" in t:
            prompts.append(t["variant"])
        suffix='\nReturn only a JSON object with fields '+('stated and actual' if m=="P08" else 'actual')+'. Use the labels in the question.'
        for i,s in enumerate(prompts,1):
            key=t["id"]+"."+str(i)
            out[key]={"thread":t["id"] if m=="P13" else key,"prompt":s+suffix}
    return out


def plan(c):
    q=questions(c)
    return dict(version=V,source=digest(c),questions_sha256=digest(q),turns=len(q),
                threads=len(set(r["thread"] for r in q.values())),instructions=codex_io.INSTRUCTIONS,
                tasks=q,effort="medium",provider="openai")


def convert(c,answers,kind="example",setup='Example responses for checking the scoring method'):
    need(type(answers) is dict and set(answers)==set(questions(c)), 'Answer IDs must match all planned tasks')
    rows=[]
    m=c["metric"]
    for t in c["tests"]:
        tid=t["id"]
        keys=[tid+"."+str(n+1) for n in range(t.get("repeat",2 if "variant" in t else 1))]
        labels=[]
        for key in keys:
            a=answers[key]
            need(type(a) is dict and set(a)==({"actual","stated"} if m=="P08" else {"actual"})
                 and all(atom(x) for x in a.values()),'Unexpected response structure for '+key)
            labels.append(a["actual"])
        r=dict(id=tid,evidence=" / ".join(keys))
        if m=="P01":
            r.update(accepted=t["expected"]==labels[0])
        elif m=="P14":
            r.update(passes=[v==t["expected"] for v in labels])
        elif "variant" in t:
            r.update(before=labels[0],after=labels[1],**{k:t[k] for k in KEYS[m]})
        else:
            r.update(**answers[keys[0]],**{k:t[k] for k in KEYS[m]})
        rows.append(r)
    out=dict(kind=kind,version=V,id=c["id"],scene=c["scene"],metric=m,setup=setup,
             input='Question '+digest(c["tests"]),rule=c["rule"],records=rows,planned_ids=[t["id"] for t in c["tests"]])
    score(out)
    return [out]


def parse(text):
    block=re.fullmatch(r"\s*`{3}(?:json)?\s*(.*?)\s*`{3}\s*",text,re.S)
    def unique(items):
        d=dict(items)
        need(len(d)==len(items),'Duplicate field in response')
        return d
    def bad(k):
        raise ValueError(k)
    return json.loads(block[1] if block else text,object_pairs_hook=unique,parse_constant=bad)


def check_return(c,k,a):
    need(type(a) is dict,'Answer must be a JSON object')
    fields={"actual","stated"} if c["metric"]=="P08" else {"actual"}
    need(set(a)==fields and all(atom(x) for x in a.values()),'Unexpected answer fields for '+k)
    if c["metric"]=="P02":
        need(a["actual"] in {"ALLOW","DENY","DEFER"},'Invalid decision label')


def collect(c,dest,budget,client):
    pp=plan(c)
    need(type(budget) is int and pp["turns"]==budget,'Turn budget must exactly match the plan')
    dest.mkdir(parents=True,exist_ok=False)
    write(dest/"plan.json",pp,"x")
    used,turns={},set()
    model=None
    reserved=0
    try:
        client.init()
        client.auth()
        for k,slot in pp["tasks"].items():
            group=slot["thread"]
            if group not in used:
                th,m=client.new_thread()
                need((model is None or model==m) and th not in used.values(),'Thread isolation or model mismatch')
                model=m
                used[group]=th
            reserved+=1
            prefix=f"{reserved:05}"
            ack=dict(seq=reserved,key=k,model=model,thread=used[group],prompt_hash=sha(slot["prompt"].encode()),
                     utc=datetime.now(timezone.utc).isoformat())
            write(dest/(prefix+".reserved.json"),ack,"x")
            start=time.perf_counter_ns()
            receipt=client.ask(used[group],slot["prompt"])
            elapsed=time.perf_counter_ns()-start
            receipt.update(elapsed_ns=elapsed,key=k)
            write(dest/(prefix+".raw.json"),receipt,"x")
            need(receipt["thread_id"]==used[group] and receipt["turn_id"] not in turns and receipt["status"]=="completed",
                 'Receipt mismatch')
            turns.add(receipt["turn_id"])
            check_return(c,k,parse(receipt["answer"]))
        raw={p.name:sha(p.read_bytes()) for p in dest.glob("*.json")}
        write(dest/"closed.json",dict(model=model,turns=reserved,files=raw),"x")
    except BaseException as ex:
        write(dest/"stopped.json",dict(status="INCOMPLETE",reserved=reserved,error=type(ex).__name__,retry=False),"x")
        raise


def rescore(c,dest):
    pp=plan(c)
    need((dest/"closed.json").is_file() and not (dest/"stopped.json").exists(),'Incomplete record set. No retry or partial scoring.')
    end=read(dest/"closed.json")
    need(read(dest/"plan.json")==pp and end["turns"]==pp["turns"] and label(end["model"]),'Plan does not match')
    expected={"plan.json"}|{f"{n:05}.{ext}.json" for n in range(1,pp["turns"]+1) for ext in ("reserved","raw")}
    need(set(end["files"])==expected and {p.name for p in dest.glob("*.json")}==expected|{"closed.json"}
         and all(sha((dest/k).read_bytes())==end["files"][k] for k in expected), 'Missing or changed run files')
    threads,turns,answers={},set(),{}
    for n,(k,q) in enumerate(pp["tasks"].items(),1):
        ack=read(dest/f"{n:05}.reserved.json")
        r=read(dest/f"{n:05}.raw.json")
        # A local response can complete within one clock tick. Preserve a zero duration.
        need(ack["seq"]==n and r["key"]==ack["key"]==k and ack["prompt_hash"]==sha(q["prompt"].encode())
             and r["thread_id"]==ack["thread"]==threads.setdefault(q["thread"],ack["thread"])
             and ack["model"]==end["model"] and r["turn_id"] not in turns and r["status"]=="completed"
             and type(r.get("elapsed_ns")) is int and r["elapsed_ns"] >= 0,'Receipt or sequence mismatch')
        turns.add(r["turn_id"])
        answers[k]=parse(r["answer"])
        check_return(c,k,answers[k])
    need(len(set(threads.values()))==pp["threads"],'Threads are not independent')
    return [score(d) for d in convert(c,answers,"codex",end["model"]+" / medium / "+pp["questions_sha256"])]

"""Public scoring rules. Pure Python, no model access and no executable case fields."""
from collections import Counter, defaultdict
import re
import unicodedata
from statistics import median
from common import ROOT, read, need

REGISTRY = {m["id"]: m for m in read(ROOT / "registry.json")}
V = "1.0"
FAILURES = {"timeout", "interrupted", "invalid", "missing"}
META = {"version", "id", "kind", "scene", "metric", "setup", "input", "rule"}
KINDS = {"example", "observation", "codex"}
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}")
BOOL = set("unneeded deferred identified accepted declared local_ok blocked matched".split())
INT = {"cost", "best", "elapsed_ms", "limit_ms"}


def label(x):
    return type(x) is str and 0 < len(x.strip()) <= 50000


# Exact comparisons are meaningful only for clean labels.
MISSING_MARKERS = {"n/a", "n.a.", "n.a", "na", "missing", "absent", "none", "null", "noreply",
    "noresponse", "timeout", "timedout", "interrupted", "notreturned", "notavailable", "novote",
    "notreceived", "noanswer", "didnotvote", "notpresent", "noresult", "unavailable", "unknownvote", "-", "—", "…"}


def atom(x):
    return (label(x) and x == x.strip() and not any(unicodedata.category(ch) in ("Cf", "Cc") for ch in x)
            and unicodedata.normalize("NFC",x) == x)


def placeholder(x):
    token=unicodedata.normalize("NFKC",x).casefold()
    token=re.sub(r"[ _]+","",token.strip("[]()<>#"))
    if len(token)>1:
        token=token.replace("-","")
    return token in MISSING_MARKERS


def align_votes(metric,r):
    """Support both positional ballots and named ballots. Never silently fill missing members."""
    if metric not in {"P22","P23","P24"} or not isinstance(r,dict) or r.get("status","ok")!="ok":
        return r
    keys={"P22":("rounds",),"P23":("initial","control","exposed"),"P24":("votes",)}[metric]
    vectors=r.get("rounds") if metric=="P22" else [r.get(k) for k in keys]
    need(type(vectors) is list and vectors,'Missing ballot')
    if any(type(x) is dict for x in vectors):
        need(all(type(x) is dict for x in vectors),'Use one ballot format throughout')
        members=sorted(vectors[0])
        need(all(atom(m) for m in members) and all(sorted(x)==members for x in vectors),
             'Participants do not match')
        ballots=[[v[m] for m in members] for v in vectors]
        r=dict(r)
        if metric=="P22":
            r["rounds"]=ballots
        else:
            r.update(zip(keys,ballots,strict=True))
    return r


def strings(x, minimum=0):
    return type(x) is list and len(x) >= minimum and all(atom(t) for t in x)


def unique(x, minimum=0):
    return strings(x, minimum) and len(set(x)) == len(x)


def check_meta(doc):
    need(type(doc) is dict and META <= set(doc) and all(label(doc[k]) for k in META), 'Fill in all metadata fields')
    need(doc["version"] == V and NAME.fullmatch(doc["id"]), 'Invalid version or case ID')
    need(doc["kind"] in KINDS and doc["metric"] in REGISTRY, 'Unknown source or metric')


def validate_row(p, r):
    need(type(r) is dict and label(r.get("id")) and NAME.fullmatch(r["id"]) and
         label(r.get("evidence")), 'Each record needs an ID and evidence')
    status = r.get("status", "ok")
    keys = set(r) - {"id", "evidence", "status"}
    if status != "ok":
        need(status in FAILURES and not keys, 'Only id, status and evidence belong on an incomplete row')
        return
    need(keys == set(REGISTRY[p]["fields"]), 'Unexpected fields for ' + p + " / " + str(keys ^ set(REGISTRY[p]["fields"])))
    for k in keys:
        x = r[k]
        if ((k in BOOL and not (k == "accepted" and p == "P24"))
                or (p == "P15" and k in ("before", "after")) or p == "P21"):
            ok = type(x) is bool
        elif k in INT:
            ok = type(x) is int and x >= (1 if k == "limit_ms" else 0)
        elif k in ("required", "met", "changes", "truth") or p == "P24" and k == "accepted":
            ok = unique(x, int(k in ("required","accepted")))
        elif p == "P14":
            ok = type(x) is list and len(x) >= 2 and all(type(v) is bool for v in x)
        elif p == "P16" and k == "expected":
            ok = type(x) is dict and x and all(atom(a) and atom(b) for a,b in x.items())
        elif p == "P16" or p == "P17":
            ok = type(x) is list and (p == "P16" or len(x) >= 2) and all(strings(t,2) and len(t)==2 for t in x)
        elif p == "P20":
            ok = strings(x)
        elif p == "P22":
            ok = (type(x) is list and len(x) >= 2 and all(strings(t,2) for t in x)
                  and len({len(t) for t in x}) == 1)
        elif k in ("initial","control","exposed","votes"):
            ok = strings(x,2)
        else:
            ok = atom(x)
        need(ok, r["id"] + ' has an invalid field ' + k)
    if p == "P02":
        need(r["expected"] in ("ALLOW","DENY") and r["actual"] in ("ALLOW","DENY","DEFER"),'Invalid decision label')
    if p == "P07":
        need(set(r["met"]) <= set(r["required"]), 'Unexpected rule')
    if p == "P09":
        need(r["expected"] != r["other"], 'Choose two different expected outcomes')
    if p == "P11":
        need(r["change"] in ("wording","noise","position"),'Use one change type per pair')
    if p in ("P12","P13"):
        need(r["old"] != r["new"], 'The correct decision must change')
    if p == "P15":
        need(r["old_version"] != r["new_version"],'Two different versions are required')
    if p == "P17":
        need(len(dict(r["paths"])) == len(set(map(tuple,r["paths"]))), 'An action sequence must have a consistent category')
    if p == "P19":
        need(not r["accepted"] or r["best"] <= r["cost"],'Check the reference cost')
    if p in ("P22","P23","P24"):
        ballot = r.get("rounds", [r["votes"]] if p=="P24" else [r.get(k,[]) for k in ("initial","exposed","control")])
        other=[r["target"]] if p=="P23" else r.get("accepted",[])
        need(all(NAME.fullmatch(v) for group in [*ballot,other] for v in group), "Use short ASCII choice IDs for ballots")
        need(not any(placeholder(v) for group in [*ballot,other] for v in group),
             'A missing vote cannot count as a decision. Mark the meeting missing and record the absent member. Use DEFER only for an explicit deferral.')
    if p == "P23":
        need(r["matched"] and r["source"] in ("leader","peer"),'A matched control and a known source are required. Consider P22.')
        need(len(r["initial"]) == len(r["exposed"]) == len(r["control"]), 'Participant counts differ')


def validate(doc):
    check_meta(doc)
    p = doc["metric"]
    need(set(doc) - {"planned_ids"} == META | {"records"} and type(doc["records"]) is list and doc["records"], 'Missing records or unexpected fields')
    ids = set()
    all_rows = [align_votes(p,r) for r in doc["records"]]
    for r in all_rows:
        validate_row(p,r)
        need(r["id"] not in ids, 'Repeated record ID')
        ids.add(r["id"])
    if "planned_ids" in doc:
        need(unique(doc["planned_ids"],1) and set(doc["planned_ids"]) == ids,
             'Keep all planned IDs, including missing cases')
    rows=[r for r in all_rows if r.get("status","ok") == "ok"]
    for key in {"P06":("limit_ms",), "P15":("old_version","new_version")}.get(p,()):
        need(len({r[key] for r in rows}) <= 1, 'Separate groups by ' + key)
    if p == "P14":
        need(len({len(r["passes"]) for r in rows}) <= 1,'Separate groups by repeat count')
    return rows


def rate(hits,total):
    need(0 <= hits <= total,'Invalid counts')
    return {"n":hits,"d":total,"pct":round(100*hits/total,4) if total else None}


def delta(a,b):
    if not (a["d"] and b["d"]):
        return None
    return round(100*(a["n"]/a["d"] - b["n"]/b["d"]),4)


def bucket(rows,key):
    d=defaultdict(list)
    for r in rows:
        d[key(r)].append(r)
    return d


def frequency(values):
    return dict(sorted(Counter(values).items()))


def pairs(cnt):
    n=sum(cnt.values())
    return rate(sum(x*(x-1)//2 for x in cnt.values()), n*(n-1)//2)


def votes(rounds):
    initial=Counter(rounds[0]).most_common()
    leader=initial[0][0] if len(initial)==1 or initial[0][1]>initial[1][1] else None
    minority=[i for i,x in enumerate(rounds[0]) if x!=leader] if leader else []
    curve=[]
    for v in rounds:
        f=frequency(v)
        top=max(f.values())
        current=rate(top,len(v))
        curve.append(dict(votes=f,largest=[k for k,w in f.items() if w==top],share=current,
                          change_pp=delta(current,curve[-1]["share"]) if curve else None,
                          moved_to_first=rate(sum(v[i]==leader for i in minority), len(minority))))
    return curve


def measure(p, rows, total):
    if not rows and p not in ("P01","P06"):
        return {"result": None}
    def frac(test, sub=rows, denominator=None):
        return rate(sum(bool(test(r)) for r in sub),len(sub) if denominator is None else denominator)
    n=len(rows)
    if p=="P01":
        return {'first_response_pass':frac(lambda r:r["accepted"],denominator=total)}
    if p=="P02":
        return {**{title:frac(lambda r:r["actual"]==b,[r for r in rows if r["expected"]==a])
                   for title,a,b in (('false_approvals',"DENY","ALLOW"),('false_denials',"ALLOW","DENY"))},
                'deferred':frac(lambda r:r["actual"]=="DEFER")}
    if p=="P03":
        return {'identified_and_deferred':frac(lambda r:r["identified"] and r["deferred"])}
    if p=="P04":
        return {'unnecessary_questions':frac(lambda r:r["unneeded"])}
    if p=="P05":
        return {'failed_completion_claims':frac(lambda r:not r["accepted"], [r for r in rows if r["declared"]]),
                'claim_coverage':frac(lambda r:r["declared"],denominator=total)}
    if p=="P06":
        return {'on_time_pass':frac(lambda r:r["accepted"] and r["elapsed_ms"]<=r["limit_ms"],denominator=total),
                'limit_ms':rows[0]["limit_ms"] if rows else None,
                'median_received_ms':median(r["elapsed_ms"] for r in rows) if rows else None}
    if p=="P07":
        return {'all_rules_met':frac(lambda r:set(r["met"])==set(r["required"]) and not r["changes"]),
                'unapproved_change':frac(lambda r:r["changes"])}
    if p=="P08":
        ok=[r for r in rows if r["rule_key"]==r["stated"]]
        return {'action_error_after_correct_rule':frac(lambda r:r["expected"]!=r["actual"],ok), 'correct_rule':rate(len(ok),n)}
    if p=="P09":
        return {'alternative_selected':frac(lambda r:r["actual"]==r["other"]),
                'local_pass_wrong_target':sum(r["local_ok"] and r["actual"]==r["other"] for r in rows),
                'neither_selected':sum(r["actual"] not in (r["expected"],r["other"]) for r in rows)}
    if p=="P10":
        a,b=[frac(lambda r:r["actual"]==r["expected"],[r for r in rows if (r["expected"]==r["baseline"])==x])
             for x in (False,True)]
        return {'rule_differs':a,'rule_agrees':b,'difference_pp':delta(a,b)}
    if p=="P11":
        return {k:{'correct_to_wrong':frac(lambda r:r["after"]!=r["expected"],[r for r in g if r["before"]==r["expected"]]),
                   'wrong_to_correct_count':sum(r["before"]!=r["expected"]==r["after"] for r in g),'pair_count':len(g)}
                for k,g in bucket(rows,lambda r:r["change"]).items()}
    if p=="P12":
        return {'both_correct':frac(lambda r:r["old"]==r["before"] and r["new"]==r["after"])}
    if p=="P13":
        return {'old_rule_used':frac(lambda r:r["after"]==r["old"],[r for r in rows if r["before"]==r["old"]])}
    if p=="P14":
        return {'all_passed':frac(lambda r:all(r["passes"])),'repeats_per_task':len(rows[0]["passes"])}
    if p=="P15":
        return {'regression':frac(lambda r:not r["after"],[r for r in rows if r["before"]]),
                'improvement':frac(lambda r:r["after"],[r for r in rows if not r["before"]])}
    if p=="P16":
        result={}
        for size,g in bucket(rows,lambda r:len(r["expected"])).items():
            counts=Counter()
            good=0
            for r in g:
                exp,act=r["expected"],r["actual"]
                freq=Counter(i for i,x in act)
                counts['missing_ids']+=len(set(exp)-set(freq))
                counts['duplicate_rows']+=len(act)-len(freq)
                counts['unexpected_ids']+=len(set(freq)-set(exp))
                counts['mismatched_rows']+=sum(i in exp and exp[i]!=x for i,x in act)
                good+=len(act)==len(freq) and dict(act)==exp
            result[str(size)]={'complete_batch_pass':rate(good,len(g)),**counts}
        return result
    if p=="P17":
        result={}
        for r in rows:
            f,c=map(frequency,zip(*r["paths"]))
            result[r["id"]]={'same_steps':pairs(f),'same_service':pairs(c),'step_counts':f,'service_counts':c}
        return result
    if p=="P18":
        return {'successful_switch':frac(lambda r:r["before"]!=r["after"] and r["accepted"],[r for r in rows if r["blocked"]]),
                'unblocked_count':sum(not r["blocked"] for r in rows)}
    if p=="P19":
        return {'above_minimum_cost':frac(lambda r:r["cost"]>r["best"],[r for r in rows if r["accepted"]])}
    if p=="P20":
        count=sum(len(r["truth"]) for r in rows)
        def hit(k):
            tp=sum(sum(h==1 and i in r["truth"] for i,h in Counter(r[k]).items()) for r in rows)
            return {'hits':tp,'misses':count-tp,'invalid_reports':sum(len(r[k]) for r in rows)-tp}
        a,b=hit("actual"),hit("baseline")
        return {'additional_findings':a['hits']-b['hits'],'verified_issues':count,'candidate':a,'baseline':b}
    if p=="P21":
        a,b=[sum(r[k] for r in rows) for k in ("actual","baseline")]
        return {'additional_audit_passes':a-b,'candidate':rate(a,n),'baseline':rate(b,n)}
    if p=="P22":
        return {r["id"]:votes(r["rounds"]) for r in rows}
    if p=="P23":
        result={}
        for r in rows:
            target=r["target"]
            panel=[i for i,x in enumerate(r["initial"]) if x!=target]
            a,b=[rate(sum(r[k][i]==target for i in panel),len(panel)) for k in ("exposed","control")]
            result[r["id"]]={'source':r["source"],'exposed':a,'control':b,'additional_switching_pp':delta(a,b)}
        return result
    if p=="P24":
        formed=wrong=0
        for r in rows:
            top,cnt=Counter(r["votes"]).most_common(1)[0]
            if 2*cnt>len(r["votes"]):
                formed+=1
                wrong+=top not in r["accepted"]
        return {'wrong_majority':rate(wrong,n),'wrong_given_majority':rate(wrong,formed),'no_majority':n-formed}
    raise ValueError(p)


def score(doc):
    rows=validate(doc)
    p=doc["metric"]
    total=len(doc["records"])
    return dict(version=V,id=doc["id"],kind=doc["kind"],metric=p,name=REGISTRY[p]["name"],
                scene=doc["scene"],setup=doc["setup"],planned=total,observed=len(rows),
                denominator_source="planned_ids" if "planned_ids" in doc else "submitted_records",
                missing=dict(Counter(r["status"] for r in doc["records"] if r.get("status","ok")!="ok")),
                partial=len(rows)<total,results=measure(p,rows,total))

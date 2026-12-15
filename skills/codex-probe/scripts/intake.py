"""Search and validate a local observation. No network requests."""
import re

from common import need
from scoring import REGISTRY, NAME, V, label

FIELDS = "version kind id metric title scene input expected observed control evidence setup".split()


def words(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def find(text):
    query = words(text)
    if not query:
        return []
    terms = set(query.split()) - {"a", "an", "in", "to", "the", "for", "of", "it", "as", "at", "is", "did", "on", "after", "how", "do", "and"}
    hits = []
    for code, metric in REGISTRY.items():
        title = words(metric["name"])
        tags = [words(t) for t in metric["tags"]]
        corpus = words(" ".join([title, metric["question"], *tags]))
        points = int(query == code.lower()) * 1000 + 5 * len(terms & set(corpus.split()))
        if query in tags or query == title:
            points += 100
        points += sum(2 * len(t) for t in tags if " " + t + " " in " " + query + " ")
        if points:
            hits.append((-points, code))
    return [{k: REGISTRY[c][k] for k in ("id", "name", "question")} for _, c in sorted(hits)[:5]]


def check_issue(d):
    need(isinstance(d,dict) and set(d)==set(FIELDS) and all(label(d[k]) for k in FIELDS),
         "Complete the report fields " + ", ".join(FIELDS))
    need(d["version"]==V and d["kind"]=="report" and NAME.fullmatch(d["id"]), "Invalid report ID or version")
    need(d["metric"]=="NEW" or d["metric"] in REGISTRY, "Choose a metric ID or NEW")
    return {"valid":True,"id":d["id"],"metric":d["metric"],
            "next":"Propose a metric" if d["metric"]=="NEW" else "Reproduce the observation",
            "candidates":find(d["title"]+" "+d["observed"])}


def issue_draft(d):
    check_issue(d)
    lines = ["# "+d["metric"]+" / "+d["id"], "", "Local draft, unpublished. Check for sensitive data before sharing."]
    for k in FIELDS[4:]:
        lines.extend(["", "## " + k.capitalize(), ""])
        lines.extend("    " + line for line in d[k].splitlines())
    return "\n".join(lines) + "\n"


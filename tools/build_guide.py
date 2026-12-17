"""Build the standalone guide from the public metrics and synthetic examples."""
import json
import sys
from pathlib import Path
tools = Path(__file__).resolve().parent
root = tools.parent
sys.path.insert(0, str(root))
from common import read
from scoring import score
from tools.bundle import verify_examples

def encode(item):
    return json.dumps(item, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")

verify_examples()
metrics = read(root / "registry.json")
for metric in metrics:
    example = read(root / "examples" / (metric["id"] + ".json"))
    metric.update(example=example, result=score(example)["results"])
page = (tools / "guide.tpl").read_text(encoding="utf-8")
page = page.replace("@@METRICS@@", encode(metrics))
page = page.replace("@@REPORT@@", encode(read(root / "templates/report.json")))
assert "@@" not in page
(root / "index.html").write_text(page,encoding="utf-8",newline="\n")


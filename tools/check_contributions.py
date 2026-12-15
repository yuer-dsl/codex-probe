"""Validate community submissions locally. Never import submitted Python."""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from common import read, need
from probe import route

folder=root/"community"
def check(folder):
    keys=set()
    for path in sorted(folder.rglob("*")):
        need(not path.is_symlink(),'Symlinks are not accepted')
        if path.is_dir():
            continue
        need(path.suffix in {".json",".md"},'Only JSON and Markdown are accepted')
        if path.suffix==".md":
            continue
        rel=path.relative_to(folder)
        need(len(rel.parts)==3 and path.stat().st_size<=2_000_000,'Use metric/case-id/file and keep each submission under 2 MB')
        d=read(path)
        route(d)
        need(d["metric"]==rel.parts[0] and d["id"]==rel.parts[1],'Submission ID must match its directory')
        k=(d["metric"],d["id"],d["kind"])
        need(k not in keys,'Duplicate submission type')
        keys.add(k)
        print("OK",rel)
    return len(keys)

if __name__=="__main__":
    print("Validated",check(folder),"JSON submissions")

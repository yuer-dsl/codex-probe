"""Keep the public runtime mirror byte-identical. Never read host configuration."""
import argparse
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
bundle = root / "skills" / "codex-probe"
sources = ["probe.py","registry.json","runner.py","common.py","scoring.py","intake.py","codex_io.py"]
sources += [p.relative_to(root).as_posix() for folder in ["examples","templates","tests"]
            for p in sorted((root / folder).rglob("*")) if p.is_file() and p.suffix in {".py",".json"}]


def mirror(check):
    changed=[]
    for name in ["LICENSE"]+sources:
        src = root / name
        dst = (bundle if name=="LICENSE" else bundle/"scripts") / name
        if src.is_symlink() or dst.is_symlink() or bundle.resolve() not in dst.resolve().parents:
            raise SystemExit("Path not allowed")
        if not dst.is_file() or dst.read_bytes()!=src.read_bytes():
            if check:
                changed.append(name)
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,dst)
    extra=[x for x in (bundle/"scripts").rglob("*") if x.is_file() and x.suffix!=".pyc"
           and x.relative_to(bundle/"scripts").as_posix() not in sources]
    for source, local in [("docs/en/metrics.md","metrics.md"),("docs/records.md","records.md")]:
        data = (root/source).read_text(encoding="utf-8")
        data = data.replace("[Project overview](../../README.md) | [Team manual template](manual-entry.md)", "Use the script paths specified in SKILL.md.")
        data = data.replace("From the project root", "From the scripts directory").replace("From the RC3 repository root", "From the scripts directory")
        path = bundle / "references" / local
        if not check:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(data, encoding="utf-8", newline="\n")
        elif not path.exists() or path.read_bytes() != data.encode("utf-8"):
            changed.append(source)
    if changed or extra:
        raise SystemExit("Runtime drift: "+str(changed+extra))
    print("Matching runtime files", len(sources)+1)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    mirror(parser.parse_args().check)

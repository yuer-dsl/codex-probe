"""Copy the reviewed runtime list only. Verify the complete public skill directory."""
import argparse
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parents[1]
bundle = root / "skills" / "codex-probe"
sources = ["probe.py", "diagnosis.py", "registry.json", "runner.py", "common.py",
           "scoring.py", "intake.py", "codex_io.py"]
sources += [f"examples/P{n:02}.json" for n in range(1, 25)]
sources += [f"templates/{case}.json" for case in (
    "answers", "basic", "boundary", "first-response", "proposal", "report",
    "stock-a", "stock-b", "stock-found", "stock-observed-demo", "review/plan", "review/results")]
sources += [f"tests/{f}" for f in ("expected.json", "test_boundaries.py", "test_diagnosis.py",
                                  "test_metrics.py", "test_release.py", "test_sampling.py")]
guides = {"docs/en/metrics.md": "metrics.md", "docs/records.md": "records.md",
          "docs/en/diagnosis.md": "diagnosis.md"}


def safe_path(parent, name):
    path = parent / name
    if path.resolve() != path or parent not in path.parents:
        raise SystemExit("Unexpected path in public files.")
    return path


def inventory(parent):
    found = set()
    for p in parent.rglob("*"):
        if p.is_symlink():
            raise SystemExit("Links are not permitted in a release.")
        if p.is_file() and not (p.suffix == ".pyc" and p.parent.name == "__pycache__"):
            found.add(p.relative_to(parent).as_posix())
    return found


def verify_examples():
    # Replacing an example with a real review requires explicit inspection before bundling.
    fixtures = b"\0".join(safe_path(root, name).read_bytes() for name in sorted(sources)
                          if name.startswith(("examples/", "templates/")))
    if sha256(fixtures).hexdigest() != "b45f732472e4be860d51f5adbd66e67558be8e71b97d06f375879028f61bcc64":
        raise SystemExit("Examples changed. Check for private records and review the fixture digest.")


def mirror(check):
    verify_examples()
    safe_path(root, "skills/codex-probe")
    for folder in ("tests", "examples", "templates"):
        paths = inventory(safe_path(root, folder))
        if any(folder + "/" + item not in sources for item in paths):
            raise SystemExit("Unlisted input. Keep working records outside the release folders.")
    allowed = {"LICENSE", "SKILL.md", "agents/openai.yaml"}
    allowed.update("scripts/" + name for name in sources)
    allowed.update("references/" + name for name in guides.values())
    if inventory(bundle) - allowed:
        raise SystemExit("Unlisted skill files. Inspect the folder before distribution.")
    wanted = {"LICENSE": safe_path(root, "LICENSE").read_bytes()}
    for name in sources:
        wanted["scripts/" + name] = safe_path(root, name).read_bytes()
    for source, local in guides.items():
        data = safe_path(root, source).read_text(encoding="utf-8")
        data = data.replace("[Project overview](../../README.md) | [Team manual template](manual-entry.md)",
                            "Use the script paths specified in SKILL.md.")
        data = data.replace("From the project root", "From the scripts directory")
        data = data.replace("from the project root", "from the scripts directory")
        wanted["references/" + local] = data.encode("utf-8")
    for name, content in wanted.items():
        dst = safe_path(bundle, name)
        if dst.is_file() and dst.read_bytes() == content:
            continue
        if check:
            raise SystemExit("Runtime drift in " + name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(content)
    if inventory(bundle) != allowed:
        raise SystemExit("Missing skill files.")
    print("Matching runtime files", len(sources) + 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    mirror(parser.parse_args().check)

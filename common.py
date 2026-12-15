"""Shared file and validation utilities. No external packages."""
from pathlib import Path
import json
import hashlib

ROOT = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    def unique(pairs):
        data = dict(pairs)
        need(len(data) == len(pairs), "Duplicate JSON key")
        return data
    def nonfinite(value):
        raise ValueError('Invalid number ' + value)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique, parse_constant=nonfinite)


def write(path, value, mode="w"):
    with path.open(mode, encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")



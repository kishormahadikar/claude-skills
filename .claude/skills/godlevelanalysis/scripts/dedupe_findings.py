#!/usr/bin/env python3
"""Merge findings from multiple agent outputs + scripted checks + static tools into a deduped list.

bug_hash = sha256(file + normalized_line_range + bug_class)
  - normalized_line_range = round start down to nearest 10 (so 122 and 125 collapse)
  - bug_class = category + first 40 chars of title (normalized to lowercase alphanum)

Keeps the highest severity, concatenates `found_by` as a comma-separated list, preserves reproduction/evidence from the most detailed finding.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SEV_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}


def normalize_class(category: str, title: str) -> str:
    key = re.sub(r"[^a-z0-9]+", "-", (category + " " + title).lower())
    return key[:60]


def bug_hash(f: dict) -> str:
    line = f.get("line_range", [0, 0])[0] or 0
    bucket = (line // 10) * 10
    key = f"{f.get('file','')}|{bucket}|{normalize_class(f.get('category',''), f.get('title',''))}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def merge(existing: dict, new: dict) -> dict:
    out = dict(existing)
    if SEV_RANK.get(new.get("severity"), 0) > SEV_RANK.get(out.get("severity"), 0):
        out["severity"] = new["severity"]
    a = set(filter(None, (out.get("found_by") or "").split(",")))
    a.add(new.get("found_by", ""))
    out["found_by"] = ",".join(sorted(x for x in a if x))
    # Prefer more detailed description
    if len(new.get("description", "")) > len(out.get("description", "")):
        out["description"] = new["description"]
    if len(new.get("evidence", "")) > len(out.get("evidence", "")):
        out["evidence"] = new["evidence"]
    if not out.get("reproduction") and new.get("reproduction"):
        out["reproduction"] = new["reproduction"]
    # Track dedupe count
    out["dedupe_count"] = out.get("dedupe_count", 1) + 1
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", nargs="+", required=True, help="One or more JSON files containing finding arrays")
    parser.add_argument("--round", type=int, default=1)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    seen: dict[str, dict] = {}
    for path in args.input:
        p = Path(path)
        if not p.exists():
            print(f"[dedupe] missing: {path}", file=sys.stderr)
            continue
        try:
            data = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            print(f"[dedupe] invalid JSON in {path}: {e}", file=sys.stderr)
            continue
        if not isinstance(data, list):
            print(f"[dedupe] not a list: {path}", file=sys.stderr)
            continue
        for f in data:
            if not isinstance(f, dict) or "file" not in f:
                continue
            f.setdefault("found_by", f.get("check", "unknown"))
            f["found_in_round"] = args.round
            h = bug_hash(f)
            f["bug_hash"] = h
            if h in seen:
                seen[h] = merge(seen[h], f)
            else:
                f["dedupe_count"] = 1
                seen[h] = f

    merged = sorted(seen.values(), key=lambda x: (-SEV_RANK.get(x.get("severity"), 0), x.get("file", "")))
    Path(args.output).write_text(json.dumps(merged, indent=2))
    print(json.dumps({"input_count": sum(1 for _ in args.input), "merged_count": len(merged)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

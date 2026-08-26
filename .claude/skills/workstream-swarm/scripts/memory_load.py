#!/usr/bin/env python3
"""
Swarm cross-run memory loader.

Reads constraints.json / consensus.json from the swarm memory directory,
filters by expiry and project path, and prints a compact summary intended
for direct injection into SKILL.md via `$()` command substitution.

Usage:
  python3 scripts/memory_load.py --type constraints [--max N]
  python3 scripts/memory_load.py --type consensus [--max N]

Prints "none" (not an error, not an empty string) when there is nothing
relevant to inject.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

MEMORY_DIR = Path(__file__).resolve().parent.parent / "memory"


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        print(f"[MEMORY_ERROR] {path} is corrupted, ignoring")
        return {}


def _is_expired(expires) -> bool:
    if not expires:
        return False
    try:
        return datetime.fromisoformat(expires) < datetime.now(timezone.utc)
    except (ValueError, TypeError):
        return False


def _matches_project(entry: dict, project_path: str) -> bool:
    entry_path = entry.get("project_path")
    if not entry_path:
        return True
    return Path(entry_path).resolve() == Path(project_path).resolve()


def load_constraints(project_path: str, max_n: int) -> list:
    data = _load(MEMORY_DIR / "constraints.json")
    entries = data.get("entries", [])
    entries = [
        e for e in entries
        if e.get("content")
        and not _is_expired(e.get("expires"))
        and _matches_project(e, project_path)
    ]
    entries.sort(key=lambda e: e.get("confirmed_by_runs", 0), reverse=True)
    return [f"[CONSTRAINT] {e['content']}" for e in entries[:max_n]]


def load_consensus(project_path: str, max_n: int) -> list:
    data = _load(MEMORY_DIR / "consensus.json")
    decisions = data.get("decisions", [])
    decisions = [
        d for d in decisions
        if d.get("question") and d.get("outcome")
        and not d.get("superseded")
        and not _is_expired(d.get("expires"))
        and _matches_project(d, project_path)
    ]
    decisions.sort(key=lambda d: d.get("confidence", 0), reverse=True)
    lines = []
    for d in decisions[:max_n]:
        confidence_pct = int(d.get("confidence", 0) * 100)
        algorithm = d.get("algorithm", "n/a")
        lines.append(f"[DECISION] {d['question']} -> {d['outcome']} ({algorithm}, {confidence_pct}% confidence)")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Swarm cross-run memory loader")
    parser.add_argument("--type", choices=["constraints", "consensus"], required=True)
    parser.add_argument("--max", type=int, default=8)
    parser.add_argument("--project", default=None, help="Project path override (default: cwd)")
    args = parser.parse_args()

    project_path = args.project or str(Path.cwd())

    if args.type == "constraints":
        lines = load_constraints(project_path, args.max)
    else:
        lines = load_consensus(project_path, args.max)

    print("\n".join(lines) if lines else "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())

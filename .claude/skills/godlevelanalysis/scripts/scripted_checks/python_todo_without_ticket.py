#!/usr/bin/env python3
"""Detect TODO/FIXME/XXX comments with no ticket reference (ABC-123 / #123 / gh-123)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

MARKER = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b([^\n]*)", re.IGNORECASE)
TICKET = re.compile(r"(\b[A-Z]{2,}-\d+\b|#\d+\b|gh-\d+\b|issue\s*\d+\b)", re.IGNORECASE)


def scan(text: str, rel_path: str) -> list[dict]:
    out: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = MARKER.search(line)
        if not m:
            continue
        if TICKET.search(m.group(0)):
            continue
        out.append({
            "check": "python_todo_without_ticket",
            "severity": "low",
            "category": "incomplete_stub",
            "file": rel_path,
            "line_range": [lineno, lineno],
            "title": f"{m.group(1).upper()} without ticket reference",
            "description": f"`{m.group(1).upper()}` found without a ticket (e.g. ABC-123 / #123). Orphaned TODOs drift.",
            "evidence": line.strip()[:200],
        })
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--scope", default="")
    args = parser.parse_args()

    root = Path(args.repo_root).resolve()
    target = (root / args.scope) if args.scope else root
    findings: list[dict] = []
    for py in target.rglob("*.py"):
        if any(part.startswith(".") or part in {"__pycache__", "node_modules", ".venv", ".venvnew", "venv", "dist", "build"} for part in py.parts):
            continue
        try:
            text = py.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = str(py.relative_to(root))
        findings.extend(scan(text, rel))

    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

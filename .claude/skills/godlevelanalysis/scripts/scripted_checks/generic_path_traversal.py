#!/usr/bin/env python3
"""Flag open()/Path()/os.path.join that concatenate user-controlled strings without realpath containment checks."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# Patterns that are strongly associated with traversal risk if variable-constructed
RISKY = [
    re.compile(r"""open\s*\(\s*[a-zA-Z_][a-zA-Z0-9_]*\s*\+"""),
    re.compile(r"""open\s*\(\s*["'][^"']*["']\s*\+"""),
    re.compile(r"""open\s*\(\s*f['"]"""),
    re.compile(r"""os\.path\.join\s*\([^)]*request\.[a-zA-Z_]+"""),
    re.compile(r"""os\.path\.join\s*\([^)]*args\.[a-zA-Z_]+"""),
    re.compile(r"""os\.path\.join\s*\(\s*["'][^"']*["']\s*,\s*[a-zA-Z_]"""),
    re.compile(r"""Path\s*\(\s*f['"]"""),
    re.compile(r"""Path\s*\(\s*["'][^"']*["']\s*\+"""),
]
SAFE = [
    re.compile(r"""realpath"""),
    re.compile(r"""resolve\(\)\s*\."""),
    re.compile(r"""commonpath"""),
]


def scan(text: str, rel_path: str) -> list[dict]:
    out: list[dict] = []
    lines = text.splitlines()
    for lineno, line in enumerate(lines, start=1):
        for pat in RISKY:
            if pat.search(line):
                context = "\n".join(lines[max(0, lineno - 3):lineno + 2])
                if any(s.search(context) for s in SAFE):
                    continue
                out.append({
                    "check": "generic_path_traversal",
                    "severity": "high",
                    "category": "security",
                    "file": rel_path,
                    "line_range": [lineno, lineno],
                    "title": "Possible path traversal",
                    "description": "Path built from variable string without realpath/commonpath containment check. Review whether input is untrusted.",
                    "evidence": line.strip()[:200],
                })
                break  # one finding per line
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

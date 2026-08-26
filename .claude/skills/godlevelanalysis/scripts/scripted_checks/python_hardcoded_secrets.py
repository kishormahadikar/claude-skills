#!/usr/bin/env python3
"""Detect hardcoded secrets (high-confidence patterns only)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PATTERNS = [
    # (name, regex, severity)
    ("openai_key",     re.compile(r"\bsk-(proj-)?[A-Za-z0-9_-]{30,}\b"),                 "critical"),
    ("github_pat",     re.compile(r"\bghp_[A-Za-z0-9]{36,}\b"),                          "critical"),
    ("aws_access_key", re.compile(r"\bAKIA[A-Z0-9]{16}\b"),                              "critical"),
    ("anthropic_key",  re.compile(r"\bsk-ant-api03-[A-Za-z0-9_-]{50,}\b"),               "critical"),
    ("generic_bearer", re.compile(r"""(?i)(bearer\s+|authorization\s*=\s*["'])[A-Za-z0-9._-]{32,}"""), "high"),
    ("password_kw",    re.compile(r"""(?i)\bpassword\s*=\s*["'][^"']{6,}["']"""),        "high"),
]


def scan(text: str, rel_path: str) -> list[dict]:
    out: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        # Skip obvious examples
        if stripped.startswith("#") and ("example" in stripped.lower() or "placeholder" in stripped.lower()):
            continue
        for name, pat, sev in PATTERNS:
            if pat.search(line):
                out.append({
                    "check": "python_hardcoded_secrets",
                    "severity": sev,
                    "category": "security",
                    "file": rel_path,
                    "line_range": [lineno, lineno],
                    "title": f"Possible hardcoded secret: {name}",
                    "description": f"Pattern `{name}` matched. Verify this is not a real credential.",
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

#!/usr/bin/env python3
"""Detect unused imports in .py files using stdlib ast."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


def find_unused(source: str, rel_path: str) -> list[dict]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    imports: dict[str, tuple[int, str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                imports[name] = (node.lineno, alias.name)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                name = alias.asname or alias.name
                imports[name] = (node.lineno, f"{node.module}.{alias.name}" if node.module else alias.name)

    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            root = node
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name):
                used.add(root.id)

    findings = []
    for name, (lineno, full) in imports.items():
        if name.startswith("_"):
            continue  # conventionally private, often re-exported
        if name in used:
            continue
        # Skip re-exports from __init__.py
        if rel_path.endswith("__init__.py") and (f"__all__" in source):
            continue
        findings.append({
            "check": "python_unused_imports",
            "severity": "low",
            "category": "dead_code_path",
            "file": rel_path,
            "line_range": [lineno, lineno],
            "title": f"Unused import: {name}",
            "description": f"`{full}` is imported but never referenced in this file.",
            "evidence": f"line {lineno}: import of `{full}`",
        })
    return findings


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
        findings.extend(find_unused(text, rel))

    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

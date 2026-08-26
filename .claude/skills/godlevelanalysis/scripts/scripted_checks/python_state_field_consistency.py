#!/usr/bin/env python3
"""AAB-specific: verify GraphState field names are consistent across nodes that read/write them.

Auto-skips if target doesn't look like AAB (no backend/workflow/state.py with GraphState).
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


def is_aab(root: Path) -> bool:
    state_file = root / "backend" / "workflow" / "state.py"
    if not state_file.exists():
        return False
    try:
        tree = ast.parse(state_file.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "GraphState":
            return True
    return False


def extract_state_fields(state_file: Path) -> set[str]:
    try:
        tree = ast.parse(state_file.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return set()
    fields: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "GraphState":
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    fields.add(stmt.target.id)
    return fields


def scan_nodes(nodes_dir: Path, known_fields: set[str], repo_root: Path) -> list[dict]:
    out: list[dict] = []
    if not nodes_dir.exists():
        return out
    for py in nodes_dir.rglob("*.py"):
        try:
            tree = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        # Look for `state["some_key"]` or `state.get("some_key")` with literal string keys
        for node in ast.walk(tree):
            key = None
            lineno = None
            if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "state":
                sl = node.slice
                if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
                    key = sl.value
                    lineno = node.lineno
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get":
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "state":
                    if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        key = node.args[0].value
                        lineno = node.lineno
            if key and key not in known_fields and not key.startswith("_"):
                rel = str(py.relative_to(repo_root))
                out.append({
                    "check": "python_state_field_consistency",
                    "severity": "high",
                    "category": "contract_violation",
                    "file": rel,
                    "line_range": [lineno, lineno],
                    "title": f"Unknown GraphState field: `{key}`",
                    "description": f"Node accesses `state[\"{key}\"]` but `{key}` is not declared in GraphState.",
                    "evidence": f"line {lineno}: state access for `{key}`",
                })
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--scope", default="")
    args = parser.parse_args()

    root = Path(args.repo_root).resolve()
    if not is_aab(root):
        print("[]")
        return 0

    state_file = root / "backend" / "workflow" / "state.py"
    fields = extract_state_fields(state_file)
    nodes_dir = root / "backend" / "nodes"
    findings = scan_nodes(nodes_dir, fields, root)
    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

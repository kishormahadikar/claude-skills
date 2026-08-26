#!/usr/bin/env python3
"""Detect function bodies that are suspicious stubs (pass-only / ... / NotImplementedError)."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


def is_stub_body(body: list[ast.stmt]) -> tuple[bool, str]:
    # Strip leading docstring
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    if not body:
        return True, "empty"
    if len(body) == 1:
        stmt = body[0]
        if isinstance(stmt, ast.Pass):
            return True, "pass-only"
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
            return True, "ellipsis-only"
        if isinstance(stmt, ast.Raise):
            exc = stmt.exc
            if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) and exc.func.id == "NotImplementedError":
                return True, "NotImplementedError"
            if isinstance(exc, ast.Name) and exc.id == "NotImplementedError":
                return True, "NotImplementedError"
    return False, ""


def scan(source: str, rel_path: str) -> list[dict]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out: list[dict] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            stub, kind = is_stub_body(node.body)
            if not stub:
                continue
            # Allow abstract methods (protocols / ABCs often use `...` intentionally)
            is_abstract = any(
                (isinstance(d, ast.Name) and d.id == "abstractmethod") or
                (isinstance(d, ast.Attribute) and d.attr == "abstractmethod")
                for d in node.decorator_list
            )
            severity = "low" if is_abstract else "medium"
            category = "incomplete_stub"
            out.append({
                "check": "python_empty_functions",
                "severity": severity,
                "category": category,
                "file": rel_path,
                "line_range": [node.lineno, getattr(node, "end_lineno", node.lineno)],
                "title": f"Stub function body ({kind}): {node.name}",
                "description": (
                    f"`{node.name}` has a {kind} body. "
                    + ("Abstract context — likely intentional." if is_abstract else "Possible incomplete implementation or forgotten TODO.")
                ),
                "evidence": f"def {node.name}(...)  # body: {kind}",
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

#!/usr/bin/env python3
"""Cross-check sludge candidates for dynamic references and stub markers.

Drops any candidate whose symbol name appears as a string literal anywhere in the repo,
or whose definition body is a stub (pass/./.../NotImplementedError). Updates each candidate's
`dynamic_ref_checked`, `is_stub_check`, and potentially downgrades `recommendation`.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def find_string_refs(symbol: str, repo_root: Path) -> int:
    """Count occurrences of symbol as a string literal across repo (excluding .git / node_modules / .venv)."""
    if not symbol or len(symbol) < 3:
        return 0
    try:
        out = subprocess.check_output(
            [
                "grep", "-rn",
                "--include=*.py", "--include=*.ts", "--include=*.tsx",
                "--include=*.js", "--include=*.jsx", "--include=*.json", "--include=*.yaml", "--include=*.yml",
                "--exclude-dir=.git", "--exclude-dir=node_modules",
                "--exclude-dir=.venv", "--exclude-dir=.venvnew", "--exclude-dir=venv",
                "--exclude-dir=dist", "--exclude-dir=build", "--exclude-dir=__pycache__",
                f'"{symbol}"', str(repo_root),
            ],
            stderr=subprocess.DEVNULL,
        ).decode()
    except subprocess.CalledProcessError:
        return 0
    # Count distinct lines
    return len([l for l in out.splitlines() if l.strip()])


def check_stub_in_py(file_path: Path, symbol: str) -> tuple[bool, list[str]]:
    try:
        tree = ast.parse(file_path.read_text(encoding="utf-8", errors="ignore"))
    except (SyntaxError, OSError):
        return False, []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == symbol:
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                body = body[1:]
            if not body:
                return True, ["empty"]
            if len(body) == 1:
                stmt = body[0]
                if isinstance(stmt, ast.Pass):
                    return True, ["pass-only"]
                if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
                    return True, ["ellipsis-only"]
                if isinstance(stmt, ast.Raise):
                    exc = stmt.exc
                    if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) and exc.func.id == "NotImplementedError":
                        return True, ["NotImplementedError"]
                    if isinstance(exc, ast.Name) and exc.id == "NotImplementedError":
                        return True, ["NotImplementedError"]
    return False, []


def validate(candidates: list[dict], repo_root: Path) -> list[dict]:
    out: list[dict] = []
    for c in candidates:
        if not isinstance(c, dict):
            continue
        file = repo_root / c.get("file", "")
        symbol = c.get("symbol", "")
        # Assign hash if missing
        if not c.get("sludge_hash"):
            key = f"{c.get('file','')}|{symbol}|{c.get('kind','')}"
            c["sludge_hash"] = hashlib.sha256(key.encode()).hexdigest()[:16]

        # Dynamic-ref check via string-literal grep
        string_refs = find_string_refs(symbol, repo_root)
        c["references_found"] = max(c.get("references_found", 0), string_refs)
        c["dynamic_ref_checked"] = True

        # Stub check (Python only)
        if file.suffix == ".py" and file.exists():
            is_stub, markers = check_stub_in_py(file, symbol)
            c["is_stub_check"] = {"is_stub": is_stub, "stub_markers": markers}
            if is_stub:
                # Exclude from deletion — this is a possible incomplete stub, not sludge
                continue
        else:
            c["is_stub_check"] = {"is_stub": False, "stub_markers": []}

        # If string refs found, downgrade recommendation
        if string_refs > 0:
            c["recommendation"] = "review_first"
            c["confidence"] = "medium"

        out.append(c)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--candidates-json", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    repo = Path(args.repo_root).resolve()
    candidates = json.loads(Path(args.candidates_json).read_text())
    if not isinstance(candidates, list):
        print("candidates-json must be a list", file=sys.stderr)
        return 2

    validated = validate(candidates, repo)
    Path(args.output).write_text(json.dumps(validated, indent=2))
    print(json.dumps({
        "input_count": len(candidates),
        "validated_count": len(validated),
        "excluded_stub_count": len(candidates) - len(validated),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

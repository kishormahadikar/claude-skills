#!/usr/bin/env python3
"""AAB-specific: ensure node_to_run / node_to_rerun overrides in router.py are gated by frozenset membership checks.

Flags any place where `state["node_to_run"]` is returned without a prior frozenset check in the same function.
Auto-skips if not an AAB repo.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


def is_aab(root: Path) -> bool:
    return (root / "backend" / "workflow" / "router.py").exists() and (root / "backend" / "workflow" / "state.py").exists()


def scan_router(router_file: Path, repo_root: Path) -> list[dict]:
    out: list[dict] = []
    try:
        source = router_file.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source)
    except (SyntaxError, OSError):
        return out

    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body_src = ast.unparse(fn) if hasattr(ast, "unparse") else source

        reads_override = "node_to_run" in body_src or "node_to_rerun" in body_src
        has_frozenset = "frozenset" in body_src or "_ALLOWED" in body_src.upper()
        returns_override = False
        for node in ast.walk(fn):
            if isinstance(node, ast.Return) and isinstance(node.value, ast.Subscript):
                if isinstance(node.value.value, ast.Name) and node.value.value.id == "state":
                    sl = node.value.slice
                    if isinstance(sl, ast.Constant) and sl.value in ("node_to_run", "node_to_rerun"):
                        returns_override = True
                        ln = node.lineno
                        break

        if reads_override and returns_override and not has_frozenset:
            out.append({
                "check": "python_router_frozenset",
                "severity": "critical",
                "category": "security",
                "file": str(router_file.relative_to(repo_root)),
                "line_range": [fn.lineno, fn.lineno],
                "title": f"Router `{fn.name}` returns node override without frozenset gate",
                "description": f"`{fn.name}` reads `node_to_run`/`node_to_rerun` from state and returns it without checking membership in an `_ALLOWED_*` frozenset. Security rule violation.",
                "evidence": f"def {fn.name}(...) at line {fn.lineno}",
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

    router_file = root / "backend" / "workflow" / "router.py"
    findings = scan_router(router_file, root)
    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

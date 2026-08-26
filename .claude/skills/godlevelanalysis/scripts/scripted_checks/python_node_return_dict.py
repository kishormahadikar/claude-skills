#!/usr/bin/env python3
"""AAB-specific: every node in backend/nodes/ must return a dict (never full state, never None).

Flags:
- Top-level `return state` (full state duplication — M7 bug pattern)
- Top-level `return None` or bare `return`
- Top-level `return state.copy()` (same as full-state duplication)

Auto-skips if not an AAB repo.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path


def is_aab(root: Path) -> bool:
    return (root / "backend" / "nodes").is_dir() and (root / "backend" / "workflow" / "state.py").exists()


def scan_nodes(nodes_dir: Path, repo_root: Path) -> list[dict]:
    out: list[dict] = []
    for py in nodes_dir.rglob("*.py"):
        if py.name in ("__init__.py", "common.py"):
            continue
        try:
            source = py.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source)
        except (SyntaxError, OSError):
            continue

        for fn in ast.walk(tree):
            if not isinstance(fn, ast.FunctionDef):
                continue
            # Only scan `*_node` functions
            if not fn.name.endswith("_node"):
                continue
            for ret in ast.walk(fn):
                if not isinstance(ret, ast.Return):
                    continue
                # return None or bare return
                if ret.value is None or (isinstance(ret.value, ast.Constant) and ret.value.value is None):
                    out.append({
                        "check": "python_node_return_dict",
                        "severity": "high",
                        "category": "contract_violation",
                        "file": str(py.relative_to(repo_root)),
                        "line_range": [ret.lineno, ret.lineno],
                        "title": f"Node `{fn.name}` returns None",
                        "description": "Node contract: must return dict (never None). LangGraph merge fails on None return.",
                        "evidence": f"line {ret.lineno}: return None",
                    })
                # return state (bare name)
                if isinstance(ret.value, ast.Name) and ret.value.id == "state":
                    out.append({
                        "check": "python_node_return_dict",
                        "severity": "high",
                        "category": "contract_violation",
                        "file": str(py.relative_to(repo_root)),
                        "line_range": [ret.lineno, ret.lineno],
                        "title": f"Node `{fn.name}` returns full state",
                        "description": "Node contract: return only changed fields as dict, never full state (causes event_log duplication — M7 bug class).",
                        "evidence": f"line {ret.lineno}: return state",
                    })
                # return state.copy() etc
                if isinstance(ret.value, ast.Call) and isinstance(ret.value.func, ast.Attribute):
                    if isinstance(ret.value.func.value, ast.Name) and ret.value.func.value.id == "state":
                        out.append({
                            "check": "python_node_return_dict",
                            "severity": "high",
                            "category": "contract_violation",
                            "file": str(py.relative_to(repo_root)),
                            "line_range": [ret.lineno, ret.lineno],
                            "title": f"Node `{fn.name}` returns state.{ret.value.func.attr}()",
                            "description": "Node contract: return only changed fields. state.copy()/state.items() duplicates state.",
                            "evidence": f"line {ret.lineno}: return state.{ret.value.func.attr}(...)",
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

    nodes_dir = root / "backend" / "nodes"
    findings = scan_nodes(nodes_dir, root)
    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

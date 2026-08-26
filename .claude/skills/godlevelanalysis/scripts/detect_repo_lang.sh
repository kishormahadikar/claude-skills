#!/usr/bin/env bash
# Usage: detect_repo_lang.sh <repo-path>
# Output: JSON with { "languages": [...], "static_tools_available": [...], "loc_estimate": N, "file_count": N }
# Implementation note: delegates to python3 so it runs on macOS default bash 3.2 (no assoc arrays).
set -euo pipefail

REPO="${1:-.}"

python3 - "$REPO" <<'PY'
import json
import os
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
SKIP_DIRS = {".git", "node_modules", ".venv", ".venvnew", "venv", "dist", "build", "__pycache__", ".next", ".nuxt", "target"}

EXT_MAP = {
    ".py": "python",
    ".ts": "typescript", ".tsx": "typescript",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".swift": "swift",
    ".kt": "kotlin", ".kts": "kotlin",
    ".go": "go",
    ".rs": "rust",
    ".dart": "dart",
    ".java": "java",
    ".cpp": "cpp", ".hpp": "cpp", ".cc": "cpp", ".hh": "cpp", ".cxx": "cpp",
    ".rb": "ruby",
    ".php": "php",
}

try:
    git_files = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files"], stderr=subprocess.DEVNULL
    ).decode().splitlines()
except (subprocess.CalledProcessError, FileNotFoundError):
    git_files = None

hits = {}
loc = 0
file_count = 0
if git_files is not None:
    for rel in git_files:
        if not rel:
            continue
        parts = rel.split("/")
        if any(p in SKIP_DIRS for p in parts):
            continue
        p = repo / rel
        if not p.is_file():
            continue
        file_count += 1
        lang = EXT_MAP.get(p.suffix.lower())
        if lang:
            hits[lang] = hits.get(lang, 0) + 1
        try:
            with open(p, "rb") as f:
                loc += sum(1 for _ in f)
        except OSError:
            pass
else:
    for dp, dns, fns in os.walk(repo):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in fns:
            file_count += 1
            lang = EXT_MAP.get(os.path.splitext(fn)[1].lower())
            if lang:
                hits[lang] = hits.get(lang, 0) + 1
            try:
                with open(os.path.join(dp, fn), "rb") as f:
                    loc += sum(1 for _ in f)
            except OSError:
                pass

languages = sorted([l for l, c in hits.items() if c >= 1])

tools_available = []
for tool in ("ruff", "mypy", "pylint", "bandit", "semgrep", "eslint", "tsc", "knip", "ts-prune", "depcheck", "clippy", "gofmt", "swiftlint", "ktlint"):
    try:
        subprocess.check_output(["which", tool], stderr=subprocess.DEVNULL)
        tools_available.append(tool)
    except subprocess.CalledProcessError:
        pass

print(json.dumps({
    "languages": languages,
    "static_tools_available": tools_available,
    "loc_estimate": loc,
    "file_count": file_count,
}, indent=2))
PY

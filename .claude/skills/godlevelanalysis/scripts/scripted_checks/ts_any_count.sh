#!/usr/bin/env bash
# Counts explicit `: any` annotations — reports >=3 per file as finding.
set -euo pipefail
REPO="${1:?--repo-root required}"
SCOPE="${2:-}"
TARGET="$REPO"
[ -n "$SCOPE" ] && TARGET="$REPO/$SCOPE"

python3 - "$REPO" "$TARGET" <<'PY'
import json, os, re, sys
repo_root, target = sys.argv[1], sys.argv[2]
findings = []
pat = re.compile(r":\s*any\b(?!\s*\[\])")
for dp, _, files in os.walk(target):
    skip = any(part in dp for part in ("/node_modules", "/.git", "/dist", "/build", "/.venv"))
    if skip:
        continue
    for fn in files:
        if not fn.endswith((".ts", ".tsx")):
            continue
        fp = os.path.join(dp, fn)
        try:
            with open(fp, encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        count = 0
        first_line = 0
        for i, line in enumerate(text.splitlines(), start=1):
            if "eslint-disable" in line or line.strip().startswith("//"):
                continue
            if pat.search(line):
                count += 1
                if first_line == 0:
                    first_line = i
        if count >= 3:
            rel = os.path.relpath(fp, repo_root)
            findings.append({
                "check": "ts_any_count",
                "severity": "low",
                "category": "contract_violation",
                "file": rel,
                "line_range": [first_line, first_line],
                "title": f"{count} explicit `any` annotations",
                "description": "High density of `any` suggests type safety gaps. Consider narrowing.",
                "evidence": f"{count} matches in {rel}",
            })
print(json.dumps(findings, indent=2))
PY

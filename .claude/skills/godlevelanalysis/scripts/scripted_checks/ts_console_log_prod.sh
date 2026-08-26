#!/usr/bin/env bash
# Flags console.log/.error/.warn in source (not test) files — often left behind.
set -euo pipefail
REPO="${1:?--repo-root required}"
SCOPE="${2:-}"
TARGET="$REPO"
[ -n "$SCOPE" ] && TARGET="$REPO/$SCOPE"

python3 - "$REPO" "$TARGET" <<'PY'
import json, os, re, sys
repo_root, target = sys.argv[1], sys.argv[2]
findings = []
pat = re.compile(r"\bconsole\.(log|error|warn|debug)\s*\(")
for dp, _, files in os.walk(target):
    if any(part in dp for part in ("/node_modules", "/.git", "/dist", "/build", "/.venv", "/test", "/tests", "/__tests__")):
        continue
    for fn in files:
        if not fn.endswith((".ts", ".tsx", ".js", ".jsx")):
            continue
        if fn.endswith((".test.ts", ".test.tsx", ".test.js", ".spec.ts", ".spec.tsx", ".spec.js")):
            continue
        fp = os.path.join(dp, fn)
        try:
            with open(fp, encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), start=1):
            if pat.search(line) and "eslint-disable" not in line:
                rel = os.path.relpath(fp, repo_root)
                findings.append({
                    "check": "ts_console_log_prod",
                    "severity": "low",
                    "category": "runtime",
                    "file": rel,
                    "line_range": [i, i],
                    "title": "console.* in production source",
                    "description": "console.log/error/warn left in non-test code. Often stale debugging. Replace with proper logger or remove.",
                    "evidence": line.strip()[:200],
                })
print(json.dumps(findings, indent=2))
PY

#!/usr/bin/env bash
# Use ts-prune if installed; else emit [] gracefully.
set -euo pipefail
REPO="${1:?--repo-root required}"
SCOPE="${2:-}"

if ! command -v ts-prune >/dev/null 2>&1; then
    echo "[]"
    exit 0
fi

TARGET="$REPO"
[ -n "$SCOPE" ] && TARGET="$REPO/$SCOPE"

# Find nearest package.json up from TARGET
PKG_DIR="$TARGET"
while [ "$PKG_DIR" != "/" ] && [ ! -f "$PKG_DIR/package.json" ]; do
    PKG_DIR=$(dirname "$PKG_DIR")
done
if [ ! -f "$PKG_DIR/package.json" ]; then
    echo "[]"
    exit 0
fi

RAW=$(cd "$PKG_DIR" && ts-prune 2>/dev/null || true)
if [ -z "$RAW" ]; then
    echo "[]"
    exit 0
fi

python3 - "$PKG_DIR" "$REPO" <<'PY'
import json, os, sys
pkg_dir, repo_root = sys.argv[1], sys.argv[2]
findings = []
for line in sys.stdin.read().splitlines():
    # ts-prune output format: "src/foo.ts:12 - FooBar"
    line = line.strip()
    if not line or " - " not in line:
        continue
    loc, sym = line.split(" - ", 1)
    if ":" in loc:
        file_part, lineno = loc.rsplit(":", 1)
        try:
            lineno = int(lineno)
        except ValueError:
            continue
    else:
        file_part, lineno = loc, 1
    abs_file = os.path.join(pkg_dir, file_part)
    try:
        rel = os.path.relpath(abs_file, repo_root)
    except ValueError:
        rel = file_part
    findings.append({
        "check": "ts_unused_exports",
        "severity": "low",
        "category": "dead_code_path",
        "file": rel,
        "line_range": [lineno, lineno],
        "title": f"Unused export: {sym}",
        "description": "ts-prune found this export is never imported elsewhere in the project.",
        "evidence": line,
    })
print(json.dumps(findings, indent=2))
PY <<< "$RAW"

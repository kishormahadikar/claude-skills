#!/usr/bin/env bash
# Runs every scripted check against python_planted_bugs fixture.
# Asserts: >= 6 findings produced, no file modifications on the fixture copy.
set -euo pipefail

SKILL_DIR=~/.claude/skills/godlevelanalysis
FIX="$SKILL_DIR/tests/toy_repos/python_planted_bugs"
if [ ! -d "$FIX" ]; then
    echo "FAIL: fixture dir not found at $FIX" >&2
    exit 1
fi

FIX_COPY=$(mktemp -d)
cp -R "$FIX/." "$FIX_COPY/"
BEFORE_HASH=$(find "$FIX_COPY" -type f -name '*.py' -exec shasum {} \; | sort | shasum)

OUT=$(mktemp)
trap "rm -rf $FIX_COPY $OUT" EXIT

for check in \
    python_unused_imports \
    python_hardcoded_secrets \
    python_empty_functions \
    python_todo_without_ticket \
    generic_path_traversal; do
    "$SKILL_DIR/scripts/scripted_checks/$check.py" --repo-root="$FIX_COPY" >> "$OUT"
done

COUNT=$(python3 - "$OUT" <<'PY'
import json, re, sys
buf = open(sys.argv[1]).read()
total = 0
# Parse each top-level JSON array (checks emit one array each, concatenated).
depth = 0
start = None
arrays = []
for i, ch in enumerate(buf):
    if ch == "[":
        if depth == 0:
            start = i
        depth += 1
    elif ch == "]":
        depth -= 1
        if depth == 0 and start is not None:
            arrays.append(buf[start:i+1])
            start = None
for a in arrays:
    try:
        data = json.loads(a)
        if isinstance(data, list):
            total += len(data)
    except json.JSONDecodeError:
        pass
print(total)
PY
)

echo "[test_dry_run] findings count: $COUNT"
if [ "$COUNT" -lt 6 ]; then
    echo "FAIL: expected >= 6 findings, got $COUNT" >&2
    exit 1
fi

AFTER_HASH=$(find "$FIX_COPY" -type f -name '*.py' -exec shasum {} \; | sort | shasum)
if [ "$BEFORE_HASH" != "$AFTER_HASH" ]; then
    echo "FAIL: fixture files were modified during dry run" >&2
    exit 1
fi

echo "[test_dry_run] PASS"

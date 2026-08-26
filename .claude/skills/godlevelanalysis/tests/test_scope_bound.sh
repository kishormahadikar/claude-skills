#!/usr/bin/env bash
# Verifies that python_unused_imports.py respects --scope filter.
# Feeds two identical files: one in_scope, one out_of_scope.
# Asserts only in_scope findings reported.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
TMP=$(mktemp -d)
mkdir -p "$TMP/in_scope" "$TMP/out_of_scope"

cat > "$TMP/in_scope/a.py" <<'EOF'
import os
EOF

cat > "$TMP/out_of_scope/b.py" <<'EOF'
import sys
EOF

OUT=$("$SKILL_DIR/scripts/scripted_checks/python_unused_imports.py" --repo-root="$TMP" --scope=in_scope)
# Should only report in_scope/a.py, not out_of_scope/b.py
if echo "$OUT" | grep -q "out_of_scope"; then
    echo "FAIL: out-of-scope finding leaked: $OUT" >&2
    exit 1
fi
if ! echo "$OUT" | grep -q "in_scope/a.py"; then
    echo "FAIL: in-scope finding missing: $OUT" >&2
    exit 1
fi
rm -rf "$TMP"
echo "[test_scope_bound] PASS"

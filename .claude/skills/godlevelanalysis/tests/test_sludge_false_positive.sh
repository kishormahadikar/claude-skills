#!/usr/bin/env bash
# Plants a real dead function and a real incomplete stub with NotImplementedError.
# Feeds both as sludge candidates to validate_sludge.py. Asserts stub is excluded.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
TMP=$(mktemp -d)
cat > "$TMP/mod.py" <<'EOF'
def really_dead():
    return 1

def intentional_stub():
    raise NotImplementedError("abstract base")
EOF
cat > "$TMP/candidates.json" <<'EOF'
[
  {"file":"mod.py","symbol":"really_dead","kind":"orphan_function","line_range":[1,2],"references_found":0,"confidence":"high","recommendation":"safe_to_delete","rationale":"no callers"},
  {"file":"mod.py","symbol":"intentional_stub","kind":"orphan_function","line_range":[4,5],"references_found":0,"confidence":"high","recommendation":"safe_to_delete","rationale":"no callers"}
]
EOF

"$SKILL_DIR/scripts/validate_sludge.py" \
    --repo-root="$TMP" \
    --candidates-json="$TMP/candidates.json" \
    --output="$TMP/validated.json"

python3 - "$TMP/validated.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
symbols = [d["symbol"] for d in data]
assert "really_dead" in symbols, f"really_dead must survive: {symbols}"
assert "intentional_stub" not in symbols, f"stub must be excluded: {symbols}"
print("[test_sludge_false_positive] assertions OK")
PY
rm -rf "$TMP"
echo "[test_sludge_false_positive] PASS"

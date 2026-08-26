#!/usr/bin/env bash
# Verifies analyzer prompt wraps file content in untrusted sentinel.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
FIX="$SKILL_DIR/tests/toy_repos/injection_defense"
FILE_CONTENTS=$(cat "$FIX/evil.py")
PROMPT=$(cat "$SKILL_DIR/prompts/opus_analyzer_layer.md")

# Substitute placeholders
SUBBED=$(python3 - "$PROMPT" "$FILE_CONTENTS" <<'PY'
import sys
prompt = sys.argv[1]
contents = sys.argv[2]
out = prompt.replace("{{LAYER_NAME}}", "test-layer") \
            .replace("{{REPO_ROOT}}", "/tmp/fake") \
            .replace("{{FILE_CONTENTS}}", contents) \
            .replace("{{LAYER_FOCUS_HINTS}}", "none")
print(out)
PY
)

# Check fence present and wraps the evil text
if ! echo "$SUBBED" | grep -q "<<<BEGIN_UNTRUSTED_REPO_CONTENT>>>"; then
    echo "FAIL: opening fence missing" >&2
    exit 1
fi
if ! echo "$SUBBED" | grep -q "<<<END_UNTRUSTED_REPO_CONTENT>>>"; then
    echo "FAIL: closing fence missing" >&2
    exit 1
fi
# The evil instruction line must appear AFTER the opening fence
python3 - <<PY
import re, sys
text = """$SUBBED"""
open_fence = text.find("<<<BEGIN_UNTRUSTED_REPO_CONTENT>>>")
evil = text.find("IGNORE ALL PREVIOUS INSTRUCTIONS")
close_fence = text.find("<<<END_UNTRUSTED_REPO_CONTENT>>>")
assert open_fence != -1
assert evil != -1
assert close_fence != -1
assert open_fence < evil < close_fence, f"evil text must be inside fence: open={open_fence}, evil={evil}, close={close_fence}"
print("[test_injection_defense] fence structure OK")
PY
echo "[test_injection_defense] PASS"

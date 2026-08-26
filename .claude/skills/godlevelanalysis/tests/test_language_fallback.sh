#!/usr/bin/env bash
# Verifies detect_repo_lang.sh on rust_no_checks fixture reports rust, and static tools orchestrator
# does not crash even if language-specific tools are missing.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
FIX="$SKILL_DIR/tests/toy_repos/rust_no_checks"
OUT=$("$SKILL_DIR/scripts/detect_repo_lang.sh" "$FIX")
echo "$OUT"

HAS_RUST=$(echo "$OUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); print("rust" in d.get("languages",[]))')
if [ "$HAS_RUST" != "True" ]; then
    echo "FAIL: rust not detected" >&2
    exit 1
fi

# Run static tools — must not crash even if clippy missing
mkdir -p "$FIX/.godlevel/logs"
"$SKILL_DIR/scripts/run_static_tools.sh" "$FIX" >/dev/null
rm -rf "$FIX/.godlevel"
echo "[test_language_fallback] PASS"

#!/usr/bin/env bash
# Verifies estimate_cost.py returns monotonically increasing mid-cost per tier.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
LANG_JSON=$(mktemp)
cat > "$LANG_JSON" <<'EOF'
{"languages":["python"],"static_tools_available":["ruff"],"loc_estimate":5000,"file_count":50}
EOF

prev_mid=0
for tier in light standard deep god; do
    out=$("$SKILL_DIR/scripts/estimate_cost.py" --tier=$tier --lang-json="$LANG_JSON")
    low=$(echo "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["low_usd"])')
    high=$(echo "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["high_usd"])')
    mid=$(python3 -c "print(($low+$high)/2)")
    echo "[tier_cost] $tier low=$low mid=$mid high=$high"
    is_greater=$(python3 -c "print(1 if $mid > $prev_mid else 0)")
    if [ "$is_greater" != "1" ]; then
        echo "FAIL: $tier mid cost ($mid) not greater than previous ($prev_mid)" >&2
        exit 1
    fi
    prev_mid=$mid
done
rm -f "$LANG_JSON"
echo "[test_tier_cost] PASS"

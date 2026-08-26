#!/usr/bin/env bash
# test_prescan_structure.sh — Phase 1.1 tests for prescan_structure.sh
#
# Asserts correct layer detection across 5 fixture repos.
# Requires: bash, jq
# Exit: 0 all pass, 1 any fail

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PRESCAN="$SKILL_DIR/scripts/prescan_structure.sh"
FIXTURES="$SCRIPT_DIR/fixtures"

PASS=0
FAIL=0

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

pass() {
    echo "  [PASS] $1"
    PASS=$((PASS + 1))
}

fail() {
    echo "  [FAIL] $1"
    echo "         $2"
    FAIL=$((FAIL + 1))
}

run_prescan() {
    local fixture="$1"
    local outfile
    outfile="$(mktemp /tmp/prescan_test_XXXXXX.json)"
    bash "$PRESCAN" \
        --repo-root="$FIXTURES/$fixture" \
        --scope="$FIXTURES/$fixture" \
        --output="$outfile" \
        2>/dev/null
    echo "$outfile"
}

assert_eq() {
    local label="$1"
    local expected="$2"
    local actual="$3"
    if [ "$actual" = "$expected" ]; then
        pass "$label"
    else
        fail "$label" "expected=$expected  actual=$actual"
    fi
}

assert_ge() {
    local label="$1"
    local min="$2"
    local actual="$3"
    if [ "$actual" -ge "$min" ] 2>/dev/null; then
        pass "$label"
    else
        fail "$label" "expected>=$min  actual=$actual"
    fi
}

assert_true() {
    local label="$1"
    local val="$2"
    if [ "$val" = "true" ]; then
        pass "$label"
    else
        fail "$label" "expected=true  actual=$val"
    fi
}

assert_false() {
    local label="$1"
    local val="$2"
    if [ "$val" = "false" ]; then
        pass "$label"
    else
        fail "$label" "expected=false  actual=$val"
    fi
}

# ---------------------------------------------------------------------------
# Case 1: tiny_repo — 1 layer, no split_candidate
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 1: tiny_repo ==="

OUT=$(run_prescan "tiny_repo")

layer_count=$(jq '.layers | length' "$OUT")
assert_eq "layer count == 1" "1" "$layer_count"

split=$(jq '.layers[0].split_candidate' "$OUT")
assert_false "split_candidate == false" "$split"

files=$(jq '.layers[0].files' "$OUT")
assert_ge "files >= 1" "1" "$files"

rm -f "$OUT"

# ---------------------------------------------------------------------------
# Case 2: aab_snapshot — ≥5 layers, tests layer has role_hint "test"
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 2: aab_snapshot ==="

OUT=$(run_prescan "aab_snapshot")

layer_count=$(jq '.layers | length' "$OUT")
assert_ge "layer count >= 5" "5" "$layer_count"

# Find any layer whose name ends in "tests" or whose role_hint is "test"
test_role=$(jq '[.layers[] | select(.role_hint == "test")] | length' "$OUT")
assert_ge "at least 1 layer has role_hint=test" "1" "$test_role"

# Verify the test layer is specifically the backend/tests layer
test_layer_name=$(jq -r '[.layers[] | select(.role_hint == "test")] | .[0].name // ""' "$OUT")
if [[ "$test_layer_name" == *test* ]]; then
    pass "test layer name contains 'test' ($test_layer_name)"
else
    fail "test layer name should contain 'test'" "actual=$test_layer_name"
fi

rm -f "$OUT"

# ---------------------------------------------------------------------------
# Case 3: monorepo_huge — 1 layer with split_candidate = true
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 3: monorepo_huge ==="

OUT=$(run_prescan "monorepo_huge")

layer_count=$(jq '.layers | length' "$OUT")
assert_eq "layer count == 1" "1" "$layer_count"

split=$(jq '.layers[0].split_candidate' "$OUT")
assert_true "split_candidate == true" "$split"

files=$(jq '.layers[0].files' "$OUT")
assert_ge "files >= 100" "100" "$files"

rm -f "$OUT"

# ---------------------------------------------------------------------------
# Case 4: generated_code_heavy — 1 layer with role_hint "generated"
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 4: generated_code_heavy ==="

OUT=$(run_prescan "generated_code_heavy")

layer_count=$(jq '.layers | length' "$OUT")
assert_eq "layer count == 1" "1" "$layer_count"

role=$(jq -r '.layers[0].role_hint' "$OUT")
assert_eq "role_hint == generated" "generated" "$role"

rm -f "$OUT"

# ---------------------------------------------------------------------------
# Case 5: django_archetype — ≥3 layers (models, views, urls)
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 5: django_archetype ==="

OUT=$(run_prescan "django_archetype")

layer_count=$(jq '.layers | length' "$OUT")
assert_ge "layer count >= 3" "3" "$layer_count"

models_count=$(jq '[.layers[] | select(.name == "models" or (.name | startswith("models")))] | length' "$OUT")
assert_ge "models layer present" "1" "$models_count"

views_count=$(jq '[.layers[] | select(.name == "views" or (.name | startswith("views")))] | length' "$OUT")
assert_ge "views layer present" "1" "$views_count"

urls_count=$(jq '[.layers[] | select(.name == "urls" or (.name | startswith("urls")))] | length' "$OUT")
assert_ge "urls layer present" "1" "$urls_count"

rm -f "$OUT"

# ---------------------------------------------------------------------------
# Exit code validation (smoke-test)
# ---------------------------------------------------------------------------

echo ""
echo "=== Case 6: exit codes ==="

# Bad args → exit 2
bash "$PRESCAN" --repo-root=/ --output=/tmp/x.json 2>/dev/null && code=$? || code=$?
assert_eq "missing --scope exits 2" "2" "$code"

# Scope not found → exit 3
bash "$PRESCAN" --repo-root=/ --scope=/nonexistent_path_xyz --output=/tmp/x.json 2>/dev/null && code=$? || code=$?
assert_eq "missing scope exits 3" "3" "$code"

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

echo ""
TOTAL=$((PASS + FAIL))
echo "Results: $PASS/$TOTAL passed"
echo ""

if [ "$FAIL" -gt 0 ]; then
    echo "FAILED ($FAIL failures)"
    exit 1
else
    echo "ALL PASS"
    exit 0
fi

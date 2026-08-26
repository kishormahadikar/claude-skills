#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
FAIL=0
for t in test_dry_run.sh test_tier_cost.sh test_checkpoint_resume.sh test_injection_defense.sh test_scope_bound.sh test_language_fallback.sh test_sludge_false_positive.sh; do
    echo "=== $t ==="
    if ! ./"$t"; then
        FAIL=$((FAIL + 1))
        echo "FAIL: $t"
    fi
done
if [ $FAIL -gt 0 ]; then
    echo "$FAIL test(s) failed"
    exit 1
fi
echo "All tests PASSED"

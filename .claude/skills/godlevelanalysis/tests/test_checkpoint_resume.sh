#!/usr/bin/env bash
# Creates a .godlevel/checkpoint.json with phase "round1-fix" and applied.json with one fixed bug,
# runs apply_checkpoint.py, asserts correct resume phase + already-fixed list.
set -euo pipefail
SKILL_DIR=~/.claude/skills/godlevelanalysis
TMP=$(mktemp -d)
mkdir -p "$TMP/.godlevel"
cat > "$TMP/.godlevel/checkpoint.json" <<'EOF'
{
  "run_id": "godlevel-ckpt-test",
  "tier": "standard",
  "scope": "/tmp",
  "config": {"opus_parallel":4},
  "checkpoint_commit_sha": "cafebabe",
  "phase": "round1-fix",
  "phase_started_at": "2026-04-18T10:00:00+00:00",
  "phase_completed_at": null,
  "repo_lang": ["python"],
  "static_tools_detected": ["ruff"],
  "running_cost_usd": 3.2
}
EOF
cat > "$TMP/.godlevel/applied.json" <<'EOF'
{"hashA":{"status":"fixed","sha":"abc"},"hashB":{"status":"fix_failed","sha":"def"}}
EOF

OUT=$("$SKILL_DIR/scripts/apply_checkpoint.py" --repo-root="$TMP")
echo "$OUT"

python3 - "$OUT" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
assert d["checkpoint_exists"] is True
assert d["resume"] is True
assert d["current_phase"] == "round1-fix"
assert d["next_phase"] == "round1-review"
assert "hashA" in d["already_fixed_bug_hashes"]
assert "hashB" not in d["already_fixed_bug_hashes"]  # only status=fixed counts
print("[test_checkpoint_resume] assertions OK")
PY

rm -rf "$TMP"
echo "[test_checkpoint_resume] PASS"

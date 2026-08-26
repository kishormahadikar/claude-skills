#!/usr/bin/env bash
# Usage: run_static_tools.sh <repo-root> <scope-rel-or-empty>
# Writes raw outputs to <repo-root>/.godlevel/logs/static-<tool>.log
# Emits normalized JSON summary on stdout.
set -euo pipefail

REPO="${1:?repo-root required}"
SCOPE="${2:-}"
TARGET="$REPO"
[ -n "$SCOPE" ] && TARGET="$REPO/$SCOPE"

LOG_DIR="$REPO/.godlevel/logs"
mkdir -p "$LOG_DIR"

SUMMARY_OUT=$(mktemp)
trap "rm -f $SUMMARY_OUT" EXIT
echo "[]" > "$SUMMARY_OUT"

append_finding() {
    python3 - "$SUMMARY_OUT" <<PY
import json, sys
p = sys.argv[1]
cur = json.load(open(p))
cur.append($1)
json.dump(cur, open(p, "w"), indent=2)
PY
}

run_tool() {
    local tool="$1"; shift
    local log="$LOG_DIR/static-$tool.log"
    if "$@" > "$log" 2>&1; then
        echo "[godlevel] $tool: ran, see $log" >&2
    else
        echo "[godlevel] $tool: exited non-zero (findings likely), see $log" >&2
    fi
}

# ---- Python tools ----
if command -v ruff >/dev/null 2>&1 && find "$TARGET" -name "*.py" -print -quit 2>/dev/null | grep -q .; then
    run_tool ruff ruff check --output-format=json "$TARGET" || true
fi

if command -v mypy >/dev/null 2>&1 && find "$TARGET" -name "*.py" -print -quit 2>/dev/null | grep -q .; then
    (cd "$REPO" && run_tool mypy mypy --no-error-summary --show-column-numbers "$TARGET" || true)
fi

if command -v bandit >/dev/null 2>&1 && find "$TARGET" -name "*.py" -print -quit 2>/dev/null | grep -q .; then
    run_tool bandit bandit -q -r "$TARGET" -f json || true
fi

if command -v semgrep >/dev/null 2>&1; then
    run_tool semgrep semgrep --error --json --config=auto "$TARGET" || true
fi

# ---- TS/JS tools ----
# eslint / tsc / knip / ts-prune — require a package.json; find nearest
PKG_DIR="$TARGET"
while [ "$PKG_DIR" != "/" ] && [ ! -f "$PKG_DIR/package.json" ]; do
    PKG_DIR=$(dirname "$PKG_DIR")
done

if [ -f "$PKG_DIR/package.json" ]; then
    if command -v npx >/dev/null 2>&1; then
        (cd "$PKG_DIR" && command -v eslint >/dev/null 2>&1 || npx --no-install eslint --version >/dev/null 2>&1) \
            && run_tool eslint bash -c "cd '$PKG_DIR' && npx --no-install eslint --format=json ." || true
        (cd "$PKG_DIR" && npx --no-install tsc --version >/dev/null 2>&1) \
            && run_tool tsc bash -c "cd '$PKG_DIR' && npx --no-install tsc --noEmit --pretty false" || true
        command -v knip >/dev/null 2>&1 \
            && run_tool knip bash -c "cd '$PKG_DIR' && knip --reporter json" || true
    fi
fi

# ---- Rust ----
if command -v cargo >/dev/null 2>&1 && [ -f "$TARGET/Cargo.toml" ]; then
    run_tool clippy bash -c "cd '$TARGET' && cargo clippy --message-format=json -- -W clippy::all" || true
fi

# ---- Go ----
if command -v go >/dev/null 2>&1 && [ -f "$TARGET/go.mod" ]; then
    run_tool "govet" bash -c "cd '$TARGET' && go vet ./..." || true
fi

# Emit summary with log file paths
python3 - "$LOG_DIR" <<'PY'
import json, os, sys
log_dir = sys.argv[1]
summary = {"tools_run": [], "log_dir": log_dir}
for fn in sorted(os.listdir(log_dir)):
    if fn.startswith("static-") and fn.endswith(".log"):
        tool = fn[len("static-"):-len(".log")]
        path = os.path.join(log_dir, fn)
        try:
            size = os.path.getsize(path)
        except OSError:
            size = 0
        summary["tools_run"].append({"tool": tool, "log": path, "bytes": size})
print(json.dumps(summary, indent=2))
PY

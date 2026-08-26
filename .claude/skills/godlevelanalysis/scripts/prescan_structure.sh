#!/usr/bin/env bash
# prescan_structure.sh — Phase 0.5 structural pre-scan for godlevelanalysis.
#
# Detects "layers" in any codebase by:
#   1. Finding source files within scope (extension allowlist)
#   2. Aggregating per directory: file count + LOC
#   3. Detecting primary language (extension histogram)
#   4. Applying merge rules (small dirs → parent, huge dirs → split_candidate)
#   5. Detecting role hints (test / generated / config / core)
#
# Usage:
#   prescan_structure.sh --repo-root=<path> --scope=<path> --output=<json>
#
# Exit codes:
#   0  success
#   2  invalid arguments
#   3  scope not found
#
# Requires: find, wc, python3
# Note: uses Python for all aggregation to work on macOS bash 3.2 (no assoc arrays)
#
# Spec: docs/superpowers/specs/2026-04-19-godlevelanalysis-dynamic.md §3 Phase 0.5

set -euo pipefail

# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

REPO_ROOT=""
SCOPE=""
OUTPUT_PATH=""

for arg in "$@"; do
  case "$arg" in
    --repo-root=*) REPO_ROOT="${arg#--repo-root=}" ;;
    --scope=*)     SCOPE="${arg#--scope=}" ;;
    --output=*)    OUTPUT_PATH="${arg#--output=}" ;;
    *)
      echo "error: unknown argument: $arg" >&2
      echo "usage: prescan_structure.sh --repo-root=<path> --scope=<path> --output=<json>" >&2
      exit 2
      ;;
  esac
done

if [ -z "$REPO_ROOT" ] || [ -z "$SCOPE" ] || [ -z "$OUTPUT_PATH" ]; then
  echo "error: --repo-root, --scope, and --output are all required" >&2
  echo "usage: prescan_structure.sh --repo-root=<path> --scope=<path> --output=<json>" >&2
  exit 2
fi

# Resolve to absolute paths
REPO_ROOT="$(cd "$REPO_ROOT" && pwd)"

if [ ! -d "$SCOPE" ] && [ ! -f "$SCOPE" ]; then
  echo "error: scope not found: $SCOPE" >&2
  exit 3
fi
SCOPE="$(cd "$SCOPE" && pwd)"

echo "[prescan] repo_root=$REPO_ROOT" >&2
echo "[prescan] scope=$SCOPE" >&2
echo "[prescan] output=$OUTPUT_PATH" >&2

# ---------------------------------------------------------------------------
# Delegate all logic to Python (runs on macOS bash 3.2)
# ---------------------------------------------------------------------------

python3 - "$REPO_ROOT" "$SCOPE" "$OUTPUT_PATH" <<'PYEOF'
"""
prescan_structure.py (embedded in bash via heredoc)

Detects "layers" in a codebase:
- Walks the directory tree collecting source files by extension allowlist
- Aggregates files + LOC per directory at an appropriate depth
- Applies merge heuristics to produce meaningful layers
- Detects language, role hint, split_candidate per layer
- Outputs layer_candidates.json per spec §3 Phase 0.5

Design notes on depth selection:
  We scan directories up to depth=2 (e.g. backend/nodes, frontend/src).
  For each depth-2 candidate we check if it meets the "large enough" threshold.
  Small candidates get merged upward into their depth-1 parent.
  If even depth-1 dirs are all small, we treat them as a single layer.
  This handles: tiny repos (no subdirs), monorepos (many files in one dir),
  and structured repos (aab-like, with backend/nodes, backend/tests, etc.).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from collections import defaultdict

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SOURCE_EXTENSIONS = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx",
    ".go", ".rs", ".kt", ".swift", ".dart",
    ".java", ".cpp", ".c", ".h",
    ".rb", ".php", ".scala", ".ex", ".exs",
})

EXT_TO_LANGUAGE: dict[str, str] = {
    ".py":    "python",
    ".ts":    "typescript",  ".tsx": "typescript",
    ".js":    "javascript",  ".jsx": "javascript",
    ".go":    "go",
    ".rs":    "rust",
    ".kt":    "kotlin",
    ".swift": "swift",
    ".dart":  "dart",
    ".java":  "java",
    ".cpp":   "cpp",         ".c": "cpp",  ".h": "cpp",
    ".rb":    "ruby",
    ".php":   "php",
    ".scala": "scala",
    ".ex":    "elixir",      ".exs": "elixir",
}

SKIP_DIRS = frozenset({
    ".git", ".hg", ".svn",
    "node_modules", "__pycache__",
    ".venv", ".venvnew", "venv", "env",
    "dist", "build", "target", ".next", ".nuxt",
})

# Merge thresholds (spec §3 Phase 0.5)
MERGE_MIN_FILES = 5
MERGE_MIN_LOC   = 200
SPLIT_MAX_FILES = 100
SPLIT_MAX_LOC   = 5000

# Role-hint keyword sets (match on path components, lowercase)
_TEST_COMPS   = frozenset({"test", "tests", "spec", "__tests__"})
_GEN_COMPS    = frozenset({"migrations", "generated"})
_CONFIG_COMPS = frozenset({"config", "settings"})

# Auto-generated header regex (first line of file)
_AUTOGEN_RE = re.compile(
    r'^(#|//|/\*)\s*(AUTO-GENERATED|generated\b)',
    re.IGNORECASE,
)


def log(msg: str) -> None:
    print(f"[prescan] {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# File discovery
# ---------------------------------------------------------------------------

def find_source_files(scope: str) -> list[str]:
    """Walk scope, return sorted absolute paths of source files."""
    result: list[str] = []
    for dirpath, dirnames, filenames in os.walk(scope):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
        )
        for fname in sorted(filenames):
            if Path(fname).suffix.lower() in SOURCE_EXTENSIONS:
                result.append(os.path.join(dirpath, fname))
    return result


def count_loc(filepath: str) -> int:
    try:
        with open(filepath, "rb") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


# ---------------------------------------------------------------------------
# Directory bucketing at variable depth
# ---------------------------------------------------------------------------

def bucket_key(filepath: str, scope: str, max_depth: int) -> str:
    """
    Return the directory bucket key for a file.
    Bucket = first max_depth path components relative to scope.
    e.g. scope/backend/nodes/foo.py with max_depth=2 → "backend/nodes"
         scope/backend/foo.py with max_depth=2 → "backend"  (only 1 level)
         scope/foo.py with max_depth=2 → "."  (at root)
    """
    rel = os.path.relpath(filepath, scope)
    parts = rel.split(os.sep)
    # parts[-1] is the filename; parts[:-1] are dir components
    dir_parts = parts[:-1]
    if not dir_parts:
        return "."
    return os.path.join(*dir_parts[:max_depth])


class DirStats:
    def __init__(self):
        self.files: int = 0
        self.loc:   int = 0
        self.ext_hist: dict[str, int] = {}

    def add_file(self, filepath: str) -> None:
        self.files += 1
        self.loc   += count_loc(filepath)
        ext = Path(filepath).suffix.lower()
        if ext in SOURCE_EXTENSIONS:
            self.ext_hist[ext] = self.ext_hist.get(ext, 0) + 1

    def merge(self, other: "DirStats") -> None:
        self.files += other.files
        self.loc   += other.loc
        for ext, cnt in other.ext_hist.items():
            self.ext_hist[ext] = self.ext_hist.get(ext, 0) + cnt


def aggregate(scope: str, files: list[str], depth: int) -> dict[str, DirStats]:
    buckets: dict[str, DirStats] = {}
    for fpath in files:
        key = bucket_key(fpath, scope, depth)
        if key not in buckets:
            buckets[key] = DirStats()
        buckets[key].add_file(fpath)
    return buckets


# ---------------------------------------------------------------------------
# Role hint detection
# ---------------------------------------------------------------------------

def detect_role_hint(dir_rel: str) -> str:
    """
    Detect role from path components (relative dir string).
    Checks ONLY the components of dir_rel itself, NOT containing path.
    """
    if dir_rel == ".":
        return "core"

    comps = [c.lower() for c in dir_rel.replace("\\", "/").split("/")]

    # Check the leaf component first (most specific)
    leaf = comps[-1]

    if leaf in _TEST_COMPS:
        return "test"
    if leaf in _GEN_COMPS:
        return "generated"
    if leaf in _CONFIG_COMPS:
        return "config"

    # Check any component
    for c in comps:
        if c in _TEST_COMPS:
            return "test"
    for c in comps:
        if c in _GEN_COMPS:
            return "generated"
    for c in comps:
        if c in _CONFIG_COMPS:
            return "config"

    return "core"


def is_generated_by_headers(abs_dir: str) -> bool:
    """Return True if >50% of direct source files have auto-generated header."""
    if not os.path.isdir(abs_dir):
        return False
    total = 0
    autogen = 0
    try:
        for fname in sorted(os.listdir(abs_dir)):
            if Path(fname).suffix.lower() not in SOURCE_EXTENSIONS:
                continue
            fpath = os.path.join(abs_dir, fname)
            if not os.path.isfile(fpath):
                continue
            total += 1
            try:
                with open(fpath, encoding="utf-8", errors="replace") as fh:
                    first_line = fh.readline()
                if _AUTOGEN_RE.match(first_line):
                    autogen += 1
            except OSError:
                pass
            if total >= 100:
                break
    except OSError:
        pass
    return total > 0 and autogen > total / 2


# ---------------------------------------------------------------------------
# Primary language
# ---------------------------------------------------------------------------

def primary_language(ext_hist: dict[str, int]) -> str:
    if not ext_hist:
        return "unknown"
    best = max(ext_hist, key=lambda e: ext_hist[e])
    return EXT_TO_LANGUAGE.get(best, "unknown")


# ---------------------------------------------------------------------------
# Layer building
# ---------------------------------------------------------------------------

def build_layers(
    scope: str,
    repo_root: str,
    files: list[str],
) -> list[dict]:
    """
    Build layers by:
    1. Bucket at depth=2 (e.g. backend/nodes)
    2. Find which depth-2 buckets are "large enough" (≥ thresholds)
    3. Merge small depth-2 buckets into their depth-1 parent
    4. Merge small depth-1 buckets among themselves
    5. If everything is small → single layer (tiny repo)
    """
    if not files:
        return []

    # --- Depth 2 buckets ---
    d2_buckets = aggregate(scope, files, depth=2)
    log(f"depth-2 buckets: {sorted(d2_buckets.keys())}")

    # --- Depth 1 buckets (parent aggregation) ---
    d1_buckets = aggregate(scope, files, depth=1)
    log(f"depth-1 buckets: {sorted(d1_buckets.keys())}")

    # Decide which depth-2 buckets are "large enough" to be standalone layers
    large_d2: list[str] = []
    small_d2: list[str] = []
    for key, stats in sorted(d2_buckets.items()):
        if stats.files >= MERGE_MIN_FILES and stats.loc >= MERGE_MIN_LOC:
            large_d2.append(key)
        else:
            small_d2.append(key)

    log(f"large depth-2: {large_d2}")
    log(f"small depth-2: {small_d2}")

    # For small depth-2, group by their depth-1 parent
    # Then decide if the parent is large enough as a combined unit
    parent_of_small: dict[str, list[str]] = defaultdict(list)
    for key in small_d2:
        parts = key.split(os.sep)
        parent = parts[0] if len(parts) > 1 else "."
        parent_of_small[parent].append(key)

    # Build final layer candidates
    layers: list[dict] = []
    already_grouped_parents: set[str] = set()
    # Track d1 keys whose files were already merged in the parent_of_small loop
    parents_merged_to_global: set[str] = set()
    parents_added_as_layer: set[str] = set()

    # Each large depth-2 bucket → standalone layer
    for key in large_d2:
        stats = d2_buckets[key]
        abs_dir = os.path.join(scope, key) if key != "." else scope
        rel_dir = os.path.relpath(abs_dir, repo_root)

        role = detect_role_hint(key)
        if role == "core" and is_generated_by_headers(abs_dir):
            role = "generated"

        split = stats.files > SPLIT_MAX_FILES or stats.loc > SPLIT_MAX_LOC

        # Build layer name: use rel_dir simplified
        name = key.replace(os.sep, "/")

        layers.append({
            "name":             name,
            "paths":            [rel_dir.replace("\\", "/")],
            "files":            stats.files,
            "loc":              stats.loc,
            "primary_language": primary_language(stats.ext_hist),
            "role_hint":        role,
            "split_candidate":  split,
        })

        # Mark which depth-1 parents have been handled
        top = key.split(os.sep)[0]
        already_grouped_parents.add(top)

    # For each depth-1 parent that has small depth-2 children:
    # Check if that parent itself is large enough.
    # If parent is large → add as merged layer "parent/child1+child2"
    # If parent is also small → defer to global small merge
    global_small_stats = DirStats()
    global_small_paths: list[str] = []
    global_small_role = "core"

    for parent, children in sorted(parent_of_small.items()):
        parent_stats = d1_buckets.get(parent)
        if parent_stats is None:
            parent_stats = DirStats()

        # Only include children that aren't already covered by large_d2
        uncovered_children = [c for c in children if c not in large_d2]
        if not uncovered_children:
            continue

        # Check if parent's portion from small children is large enough
        # (i.e., the combined small children under this parent form a decent layer)
        combined = DirStats()
        combined_rel_paths: list[str] = []
        for child in uncovered_children:
            child_stats = d2_buckets[child]
            combined.merge(child_stats)
            abs_child = os.path.join(scope, child) if child != "." else scope
            rel_child = os.path.relpath(abs_child, repo_root)
            combined_rel_paths.append(rel_child.replace("\\", "/"))

        if combined.files >= MERGE_MIN_FILES and combined.loc >= MERGE_MIN_LOC:
            # Merge into "parent/child1+child2" style name
            child_names = [c.split(os.sep)[-1] for c in uncovered_children]
            if len(child_names) == 1:
                name = uncovered_children[0].replace(os.sep, "/")
            else:
                name = parent + "/" + "+".join(child_names)

            role = "core"
            for child in uncovered_children:
                r = detect_role_hint(child)
                if r != "core":
                    role = r
                    break
                abs_child = os.path.join(scope, child) if child != "." else scope
                if is_generated_by_headers(abs_child):
                    role = "generated"
                    break

            split = combined.files > SPLIT_MAX_FILES or combined.loc > SPLIT_MAX_LOC

            layers.append({
                "name":             name,
                "paths":            combined_rel_paths,
                "files":            combined.files,
                "loc":              combined.loc,
                "primary_language": primary_language(combined.ext_hist),
                "role_hint":        role,
                "split_candidate":  split,
            })
            parents_added_as_layer.add(parent)
        else:
            # Parent group is also small — aggregate into global small pool
            global_small_stats.merge(combined)
            global_small_paths.extend(combined_rel_paths)
            for child in uncovered_children:
                r = detect_role_hint(child)
                if r != "core" and global_small_role == "core":
                    global_small_role = r
            parents_merged_to_global.add(parent)

    # Also check depth-1 buckets that have NO depth-2 children listed
    # (i.e., "." bucket or depth-1 dirs where all files sit directly without subdir)
    for key, stats in sorted(d1_buckets.items()):
        # Skip keys already handled in the parent_of_small loop
        if key in parents_merged_to_global or key in parents_added_as_layer:
            continue

        # Skip if a large depth-2 layer already covers this depth-1 key
        parent_handled = any(
            key == layer["name"].split("/")[0]
            for layer in layers
        )
        if parent_handled:
            continue

        # This dir's files sit directly at depth-1 (no depth-2 bucketing happened)
        abs_dir = os.path.join(scope, key) if key != "." else scope
        rel_dir = os.path.relpath(abs_dir, repo_root).replace("\\", "/")

        if stats.files >= MERGE_MIN_FILES and stats.loc >= MERGE_MIN_LOC:
            role = detect_role_hint(key)
            if role == "core" and is_generated_by_headers(abs_dir):
                role = "generated"
            split = stats.files > SPLIT_MAX_FILES or stats.loc > SPLIT_MAX_LOC
            name = rel_dir if key != "." else os.path.basename(scope)
            layers.append({
                "name":             name,
                "paths":            [rel_dir],
                "files":            stats.files,
                "loc":              stats.loc,
                "primary_language": primary_language(stats.ext_hist),
                "role_hint":        role,
                "split_candidate":  split,
            })
        else:
            global_small_stats.merge(stats)
            global_small_paths.append(rel_dir)

    # Final fallback: if ALL files ended up in global small pool → one layer
    # (covers tiny repos and monorepos with single flat dir)
    if not layers and global_small_stats.files == 0:
        # Everything ended up in d1/d2 but none met threshold →
        # create single layer with everything
        global_small_stats = DirStats()
        for fpath in files:
            global_small_stats.add_file(fpath)
        scope_rel = os.path.relpath(scope, repo_root).replace("\\", "/")
        global_small_paths = [scope_rel]

    if global_small_stats.files > 0:
        scope_name = os.path.basename(scope)
        role = global_small_role
        if role == "core":
            # Check scope root for generated headers
            if is_generated_by_headers(scope):
                role = "generated"
        split = (
            global_small_stats.files > SPLIT_MAX_FILES
            or global_small_stats.loc > SPLIT_MAX_LOC
        )
        # De-dupe paths
        seen: set[str] = set()
        deduped: list[str] = []
        for p in global_small_paths:
            if p not in seen:
                seen.add(p)
                deduped.append(p)

        if not layers:
            # Pure tiny repo — use scope basename as name
            name = scope_name
        else:
            # Mixed — combine path parts into name
            parts = [p.split("/")[-1] for p in deduped]
            name = "+".join(parts) if parts else scope_name

        layers.append({
            "name":             name,
            "paths":            deduped,
            "files":            global_small_stats.files,
            "loc":              global_small_stats.loc,
            "primary_language": primary_language(global_small_stats.ext_hist),
            "role_hint":        role,
            "split_candidate":  split,
        })

    return layers


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> int:
    repo_root   = sys.argv[1]
    scope       = sys.argv[2]
    output_path = sys.argv[3]

    log(f"finding source files in {scope}...")
    files = find_source_files(scope)
    log(f"found {len(files)} source files")

    layers = build_layers(scope, repo_root, files)
    log(f"layers: {[l['name'] for l in layers]}")

    total_files = sum(l["files"] for l in layers)
    total_loc   = sum(l["loc"]   for l in layers)

    output = {
        "repo_root":   repo_root,
        "scope":       scope,
        "total_loc":   total_loc,
        "total_files": total_files,
        "layers":      layers,
    }

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(output, fh, indent=2)
        fh.write("\n")

    log(f"wrote {output_path} ({len(layers)} layers, {total_files} files, {total_loc} LOC)")
    return 0


sys.exit(main())
PYEOF

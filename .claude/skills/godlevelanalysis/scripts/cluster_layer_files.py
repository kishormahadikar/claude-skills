#!/usr/bin/env python3
"""
cluster_layer_files.py — Dependency-graph clustering for layer file splits.

Phase 1.3 of godlevelanalysis v2 (dynamic allocator).

Splits a layer's file list into N groups so that files which import each other
stay together (minimises cross-cluster edges via greedy modularity merging).

Usage:
    python scripts/cluster_layer_files.py \
        --layer-files '{"layer_name":"...","repo_root":"/abs","files":["a.py","b.py"]}' \
        --n-clusters 2 \
        --output /tmp/clusters.json

Exit codes:
    0  success
    2  invalid args / bad input shape
    3  file I/O error
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Import extraction helpers
# ---------------------------------------------------------------------------

def _extract_imports_python(source: str, file_path: str) -> list[str]:
    """Extract imported module names from Python source using ast, with regex fallback."""
    try:
        tree = ast.parse(source)
        names: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    names.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    # Reconstruct relative imports as dotted strings relative to file
                    if node.level and node.level > 0:
                        # Relative import: convert to a path-relative form
                        # e.g. "from . import foo" in pkg/bar.py -> resolve vs file dir
                        parts = Path(file_path).parts
                        # Go up `level` directories from the file
                        base_parts = list(parts[:-node.level]) if node.level <= len(parts) else []
                        if node.module:
                            base_parts.extend(node.module.split("."))
                        names.append(".".join(base_parts))
                    else:
                        names.append(node.module)
        return names
    except SyntaxError:
        # Regex fallback
        return _extract_imports_python_regex(source)


def _extract_imports_python_regex(source: str) -> list[str]:
    """Regex fallback for Python import extraction."""
    pattern = re.compile(r"^(?:from|import)\s+([\w.]+)", re.MULTILINE)
    return pattern.findall(source)


def _extract_imports_ts_js(source: str) -> list[str]:
    """Extract imported paths from TypeScript/JavaScript source."""
    names: list[str] = []
    # ES6 import ... from '...'
    es6_pattern = re.compile(
        r"""import\s+.*?from\s+['"]([^'"]+)['"]""",
        re.DOTALL,
    )
    names.extend(es6_pattern.findall(source))
    # CommonJS require('...')
    cjs_pattern = re.compile(r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)""")
    names.extend(cjs_pattern.findall(source))
    return names


def _extract_imports_go(source: str) -> list[str]:
    """Extract imported paths from Go source."""
    names: list[str] = []
    # Multi-import block: import ( "pkg1" "pkg2" )
    block_pattern = re.compile(r'import\s*\(([^)]+)\)', re.DOTALL)
    for block in block_pattern.findall(source):
        names.extend(re.findall(r'"([^"]+)"', block))
    # Single import: import "pkg"
    single_pattern = re.compile(r'import\s+"([^"]+)"')
    names.extend(single_pattern.findall(source))
    return names


def _extract_imports_rust(source: str) -> list[str]:
    """Extract use paths from Rust source."""
    pattern = re.compile(r"use\s+([\w:]+)")
    return pattern.findall(source)


def _extract_imports(file_path: str, repo_root: str) -> list[str]:
    """
    Read file and extract import references. Returns list of raw import strings.
    Returns empty list on I/O error (logs to stderr, does not crash).
    """
    abs_path = os.path.join(repo_root, file_path) if not os.path.isabs(file_path) else file_path
    try:
        with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
            source = fh.read()
    except OSError as exc:
        print(f"[cluster] warning: cannot read {abs_path}: {exc}", file=sys.stderr)
        return []

    ext = Path(file_path).suffix.lower()
    if ext == ".py":
        return _extract_imports_python(source, file_path)
    elif ext in (".ts", ".tsx", ".js", ".jsx"):
        return _extract_imports_ts_js(source)
    elif ext == ".go":
        return _extract_imports_go(source)
    elif ext == ".rs":
        return _extract_imports_rust(source)
    else:
        return []


# ---------------------------------------------------------------------------
# Resolve relative imports to layer files
# ---------------------------------------------------------------------------

def _resolve_imports_to_layer(
    importer: str,
    raw_imports: list[str],
    layer_files: list[str],
    repo_root: str,
) -> list[str]:
    """
    Given raw import strings from `importer`, return the subset of `layer_files`
    that are likely imported.

    Strategy:
    1. For each raw import, derive candidate file paths (dotted → slash, add ext).
    2. Check against layer_files set.
    """
    layer_set = set(layer_files)
    importer_dir = str(Path(importer).parent)
    ext = Path(importer).suffix.lower()

    # Build a quick lookup: normalised basename (no ext) -> full relative path
    # Multiple files may share basename in different dirs, so we keep all.
    basename_map: dict[str, list[str]] = defaultdict(list)
    for lf in layer_files:
        base_no_ext = Path(lf).stem
        basename_map[base_no_ext].append(lf)

    resolved: list[str] = []

    for raw in raw_imports:
        candidates = _import_to_paths(raw, importer, importer_dir, ext, layer_set, basename_map, repo_root)
        resolved.extend(candidates)

    # Remove self-references
    return [r for r in resolved if r != importer]


def _import_to_paths(
    raw: str,
    importer: str,
    importer_dir: str,
    importer_ext: str,
    layer_set: set,
    basename_map: dict,
    repo_root: str,
) -> list[str]:
    """Convert a raw import string to matching layer file paths."""
    candidates: list[str] = []

    if importer_ext in (".ts", ".tsx", ".js", ".jsx"):
        # TS/JS: raw is already a path fragment like './foo', '../bar/baz', or 'pkg'
        if raw.startswith("."):
            # Relative path
            rel = os.path.normpath(os.path.join(importer_dir, raw))
            for ext_try in (".ts", ".tsx", ".js", ".jsx", ".mts", ".cts"):
                candidate = rel + ext_try
                candidate_norm = candidate.replace("\\", "/")
                if candidate_norm in layer_set:
                    candidates.append(candidate_norm)
            # Also try index file
            for ext_try in (".ts", ".tsx", ".js", ".jsx"):
                candidate = os.path.join(rel, "index" + ext_try).replace("\\", "/")
                if candidate in layer_set:
                    candidates.append(candidate)
        else:
            # Bare module: match by basename
            last_seg = raw.split("/")[-1].split("\\")[-1]
            for match in basename_map.get(last_seg, []):
                candidates.append(match)

    elif importer_ext in (".go",):
        # Go: raw is a full import path; match by last segment against file dirs
        last_seg = raw.rstrip("/").split("/")[-1]
        for lf in layer_set:
            if Path(lf).parent.name == last_seg or Path(lf).stem == last_seg:
                candidates.append(lf)

    elif importer_ext in (".rs",):
        # Rust: raw is module path like crate::foo::bar; last segment is module
        parts = raw.split("::")
        last_seg = parts[-1] if parts else ""
        for match in basename_map.get(last_seg, []):
            candidates.append(match)

    else:
        # Python: raw is dotted module name, possibly relative (already resolved in extractor)
        # Try: convert dotted name to path relative to repo_root
        dot_to_slash = raw.replace(".", "/")

        # Direct match as path
        for ext_try in (".py",):
            candidate = dot_to_slash + ext_try
            if candidate in layer_set:
                candidates.append(candidate)
            # Also try with importer_dir prefix stripped
            # e.g., "backend.nodes.architect" in file "backend/nodes/architect.py"
            # Check if raw begins with a prefix that is the layer dir
            parts = raw.split(".")
            for depth in range(len(parts), 0, -1):
                sub = "/".join(parts[-depth:]) + ext_try
                if sub in layer_set:
                    candidates.append(sub)

        # Match by basename (last segment of dotted name)
        last_seg = raw.split(".")[-1]
        for match in basename_map.get(last_seg, []):
            if match not in candidates:
                candidates.append(match)

    return candidates


# ---------------------------------------------------------------------------
# Edge-list builder
# ---------------------------------------------------------------------------

def build_edge_list(
    layer_files: list[str],
    repo_root: str,
) -> dict[tuple[str, str], int]:
    """
    Build undirected weighted edge list: (file_a, file_b) -> ref_count.
    Both orderings collapse into a single canonical (min, max) key.
    """
    edges: dict[tuple[str, str], int] = defaultdict(int)

    for fpath in layer_files:
        raw_imports = _extract_imports(fpath, repo_root)
        targets = _resolve_imports_to_layer(fpath, raw_imports, layer_files, repo_root)
        for target in targets:
            if target == fpath:
                continue
            key = (min(fpath, target), max(fpath, target))
            edges[key] += 1

    return dict(edges)


# ---------------------------------------------------------------------------
# Modularity-maximising greedy clustering (Louvain-lite)
# ---------------------------------------------------------------------------

def _compute_modularity(
    clusters: list[frozenset],
    edges: dict[tuple[str, str], int],
    total_weight: float,
) -> float:
    """
    Compute modularity Q for current cluster partition.

    Q = sum_c [ L_c/m - (d_c/(2m))^2 ]
    where:
      L_c = sum of edge weights within cluster c
      d_c = sum of degrees (total edge weight touching) cluster c
      m   = total edge weight (each edge counted once)
    """
    if total_weight == 0:
        return 0.0

    # Degree of each file node
    degree: dict[str, float] = defaultdict(float)
    for (a, b), w in edges.items():
        degree[a] += w
        degree[b] += w

    q = 0.0
    for cluster in clusters:
        # Intra-cluster edge weight
        L_c = sum(
            w for (a, b), w in edges.items()
            if a in cluster and b in cluster
        )
        # Sum of degrees in cluster
        d_c = sum(degree[f] for f in cluster)
        q += (L_c / total_weight) - (d_c / (2 * total_weight)) ** 2

    return q


def _cluster_modularity(
    layer_files: list[str],
    edges: dict[tuple[str, str], int],
    n_clusters: int,
) -> list[list[str]]:
    """
    Greedy modularity merging until n_clusters remain.

    Returns list of file lists (clusters).
    Tie-break: prefer merge whose smallest alphabetical file name comes first.
    """
    total_weight = float(sum(edges.values()))

    # Initial state: each file in its own cluster
    clusters: list[frozenset] = [frozenset([f]) for f in layer_files]

    if len(clusters) <= n_clusters:
        # Nothing to merge; already at or below target
        return [sorted(c) for c in clusters]

    while len(clusters) > n_clusters:
        best_delta = None
        best_pair: Optional[tuple[int, int]] = None

        current_q = _compute_modularity(clusters, edges, total_weight)

        # Try all pairs
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                merged = clusters[i] | clusters[j]
                trial = [
                    merged if k in (i, j) else clusters[k]
                    for k in range(len(clusters))
                    if k != j
                ]
                new_q = _compute_modularity(trial, edges, total_weight)
                delta = new_q - current_q

                # Tie-break: use min alphabetical file name across both clusters
                # min(frozenset_of_strings) returns the lexicographically smallest string
                tiebreak_new = min(min(clusters[i]), min(clusters[j]))

                if (
                    best_delta is None
                    or delta > best_delta
                    or (
                        delta == best_delta
                        and best_pair is not None
                        and tiebreak_new
                        < min(
                            min(clusters[best_pair[0]]),
                            min(clusters[best_pair[1]]),
                        )
                    )
                ):
                    best_delta = delta
                    best_pair = (i, j)

        if best_pair is None:
            break

        i, j = best_pair
        merged = clusters[i] | clusters[j]
        # Remove j first (higher index), then replace i
        new_clusters = []
        for k, c in enumerate(clusters):
            if k == j:
                continue
            if k == i:
                new_clusters.append(merged)
            else:
                new_clusters.append(c)
        clusters = new_clusters

    # Sort files within each cluster; sort clusters by first file
    result = [sorted(c) for c in clusters]
    result.sort(key=lambda cl: cl[0] if cl else "")
    return result


# ---------------------------------------------------------------------------
# Count-balanced fallback
# ---------------------------------------------------------------------------

def _cluster_count_balanced(layer_files: list[str], n_clusters: int) -> list[list[str]]:
    """
    Fallback: round-robin alphabetical assignment into N buckets.
    """
    sorted_files = sorted(layer_files)
    buckets: list[list[str]] = [[] for _ in range(n_clusters)]
    for idx, fpath in enumerate(sorted_files):
        buckets[idx % n_clusters].append(fpath)
    # Sort within each bucket (already sorted by round-robin, but be explicit)
    result = [sorted(b) for b in buckets if b]
    result.sort(key=lambda cl: cl[0] if cl else "")
    return result


# ---------------------------------------------------------------------------
# Main clustering entry point
# ---------------------------------------------------------------------------

def cluster_layer_files(
    layer_name: str,
    repo_root: str,
    files: list[str],
    n_clusters: int,
) -> dict:
    """
    Cluster `files` into `n_clusters` groups, keeping interdependent files together.

    Returns dict with keys: layer_name, n_clusters, method, clusters.
    """
    if not files:
        return {
            "layer_name": layer_name,
            "n_clusters": n_clusters,
            "method": "count_balanced_fallback",
            "clusters": [],
        }

    # Handle edge case: more clusters requested than files
    effective_n = min(n_clusters, len(files))

    if effective_n == 1:
        return {
            "layer_name": layer_name,
            "n_clusters": 1,
            "method": "modularity",
            "clusters": [sorted(files)],
        }

    # Build edge list
    edges = build_edge_list(files, repo_root)

    if not edges:
        # No imports found between layer files — use count-balanced fallback
        clusters = _cluster_count_balanced(files, effective_n)
        return {
            "layer_name": layer_name,
            "n_clusters": effective_n,
            "method": "count_balanced_fallback",
            "clusters": clusters,
        }

    # Modularity clustering
    clusters = _cluster_modularity(files, edges, effective_n)
    return {
        "layer_name": layer_name,
        "n_clusters": effective_n,
        "method": "modularity",
        "clusters": clusters,
    }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Cluster layer files by import dependency graph.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--layer-files",
        required=True,
        metavar="JSON",
        help=(
            'JSON string with shape: '
            '{"layer_name":"...","repo_root":"/abs","files":["a.py","b.py",...]}'
        ),
    )
    parser.add_argument(
        "--n-clusters",
        required=True,
        type=int,
        metavar="N",
        help="Number of clusters to produce.",
    )
    parser.add_argument(
        "--output",
        required=True,
        metavar="PATH",
        help="Output JSON file path.",
    )

    args = parser.parse_args(argv)

    # Validate n_clusters
    if args.n_clusters < 1:
        print(
            f"error: --n-clusters must be >= 1, got {args.n_clusters}",
            file=sys.stderr,
        )
        return 2

    # Parse input JSON
    try:
        data = json.loads(args.layer_files)
    except json.JSONDecodeError as exc:
        print(f"error: --layer-files is not valid JSON: {exc}", file=sys.stderr)
        return 2

    # Validate required keys
    required_keys = {"layer_name", "repo_root", "files"}
    missing = required_keys - set(data.keys())
    if missing:
        print(
            f"error: --layer-files JSON missing required keys: {sorted(missing)}",
            file=sys.stderr,
        )
        return 2

    layer_name = data["layer_name"]
    repo_root = data["repo_root"]
    files = data["files"]

    if not isinstance(files, list):
        print("error: 'files' must be a list", file=sys.stderr)
        return 2

    if not isinstance(repo_root, str):
        print("error: 'repo_root' must be a string", file=sys.stderr)
        return 2

    # Run clustering
    result = cluster_layer_files(layer_name, repo_root, files, args.n_clusters)

    # Write output
    try:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")
    except OSError as exc:
        print(f"error: cannot write output file {args.output}: {exc}", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    sys.exit(main())

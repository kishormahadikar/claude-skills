"""
tests/test_cluster_layer_files.py

Phase 1.3 tests for scripts/cluster_layer_files.py

Tests:
  1 — Two-community: 10 Python files split into two clear communities.
  2 — Empty graph: 10 files with no imports → count_balanced_fallback.
  3 — Determinism: same input twice → byte-identical JSON output.
  4 — TS malformed imports → no crash, returns valid result.
  5 — n_clusters > file count → graceful handling.
  6 — Python circular imports → no infinite loop, terminates.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

# Allow running from repo root or skill root
_SKILL_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_SKILL_ROOT))

from scripts.cluster_layer_files import (
    build_edge_list,
    cluster_layer_files,
    _cluster_count_balanced,
    _cluster_modularity,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def write_py(tmp_path: Path, name: str, imports: list[str]) -> str:
    """
    Write a Python file that imports the given module basenames.
    Returns its path relative to tmp_path (as a string).
    """
    lines = [f"# {name}"]
    for imp in imports:
        lines.append(f"from {imp} import something")
    content = "\n".join(lines) + "\n"
    fpath = tmp_path / name
    fpath.write_text(content, encoding="utf-8")
    return name  # relative path


def write_ts(tmp_path: Path, name: str, imports: list[str]) -> str:
    """Write a TypeScript file with relative imports."""
    lines = [f"// {name}"]
    for imp in imports:
        # Use relative import form
        lines.append(f"import {{ something }} from './{imp}';")
    content = "\n".join(lines) + "\n"
    fpath = tmp_path / name
    fpath.write_text(content, encoding="utf-8")
    return name


# ---------------------------------------------------------------------------
# Test 1 — Two-community graph
# ---------------------------------------------------------------------------

def test_two_community_clustering(tmp_path: Path) -> None:
    """
    10 Python files: files a1-a5 import each other heavily; b1-b5 import each other.
    A single cross-edge between a1 and b1.
    Clustering into 2 should separate the two communities.
    """
    # Community A: a1..a5 each import all others in the same community
    community_a = [f"a{i}.py" for i in range(1, 6)]
    community_b = [f"b{i}.py" for i in range(1, 6)]

    # Write community A files (each imports the other 4 in community A)
    for fname in community_a:
        others = [Path(f).stem for f in community_a if f != fname]
        write_py(tmp_path, fname, others)

    # Write community B files (each imports the other 4 in community B)
    for fname in community_b:
        others = [Path(f).stem for f in community_b if f != fname]
        write_py(tmp_path, fname, others)

    # Add one cross-edge: a1 also imports b1
    a1_content = (tmp_path / "a1.py").read_text()
    a1_content += "from b1 import something\n"
    (tmp_path / "a1.py").write_text(a1_content)

    all_files = community_a + community_b
    repo_root = str(tmp_path)

    result = cluster_layer_files(
        layer_name="test_layer",
        repo_root=repo_root,
        files=all_files,
        n_clusters=2,
    )

    assert result["method"] == "modularity", (
        f"Expected modularity method, got: {result['method']}"
    )
    assert result["n_clusters"] == 2
    assert len(result["clusters"]) == 2, f"Expected 2 clusters, got: {result['clusters']}"

    # Flatten to sets
    cluster_sets = [set(c) for c in result["clusters"]]

    # Each community should be in its own cluster
    set_a = set(community_a)
    set_b = set(community_b)

    # One cluster should be majority A, the other majority B
    # (The single cross-edge means a1 or b1 might migrate, but most should stay.)
    # We allow the cross-edge node to be in either community but the majority must match.
    def majority_match(cluster: set, expected: set) -> bool:
        overlap = len(cluster & expected)
        return overlap >= 4  # at least 4 of 5

    matched_a = any(majority_match(cs, set_a) for cs in cluster_sets)
    matched_b = any(majority_match(cs, set_b) for cs in cluster_sets)

    assert matched_a, (
        f"No cluster contains majority of community A. Clusters: {result['clusters']}"
    )
    assert matched_b, (
        f"No cluster contains majority of community B. Clusters: {result['clusters']}"
    )

    # Verify all files are present (no files lost)
    all_in_result = set()
    for c in result["clusters"]:
        all_in_result.update(c)
    assert all_in_result == set(all_files), (
        f"Files lost in clustering. Expected {set(all_files)}, got {all_in_result}"
    )


# ---------------------------------------------------------------------------
# Test 2 — Empty graph (no imports)
# ---------------------------------------------------------------------------

def test_empty_graph_count_balanced_fallback(tmp_path: Path) -> None:
    """10 files with no import statements → count_balanced_fallback, 5 each."""
    files = []
    for i in range(10):
        name = f"module_{i:02d}.py"
        (tmp_path / name).write_text(f"# empty module {i}\nx = {i}\n", encoding="utf-8")
        files.append(name)

    result = cluster_layer_files(
        layer_name="empty_layer",
        repo_root=str(tmp_path),
        files=files,
        n_clusters=2,
    )

    assert result["method"] == "count_balanced_fallback", (
        f"Expected count_balanced_fallback, got: {result['method']}"
    )
    assert result["n_clusters"] == 2
    assert len(result["clusters"]) == 2

    sizes = sorted(len(c) for c in result["clusters"])
    assert sizes == [5, 5], f"Expected two clusters of 5, got sizes: {sizes}"

    # All files present
    all_in_result = set()
    for c in result["clusters"]:
        all_in_result.update(c)
    assert all_in_result == set(files)


# ---------------------------------------------------------------------------
# Test 3 — Determinism
# ---------------------------------------------------------------------------

def test_determinism(tmp_path: Path) -> None:
    """Same input twice → identical JSON output (byte-compare)."""
    # Create a modest graph: 6 files in two communities with some cross edges
    files = [f"mod_{i}.py" for i in range(6)]
    import_map = {
        "mod_0.py": ["mod_1", "mod_2"],
        "mod_1.py": ["mod_0", "mod_2"],
        "mod_2.py": ["mod_0"],
        "mod_3.py": ["mod_4", "mod_5"],
        "mod_4.py": ["mod_3", "mod_5"],
        "mod_5.py": ["mod_3"],
    }
    for fname, imps in import_map.items():
        write_py(tmp_path, fname, imps)

    kwargs = dict(
        layer_name="det_layer",
        repo_root=str(tmp_path),
        files=files,
        n_clusters=2,
    )

    result1 = cluster_layer_files(**kwargs)
    result2 = cluster_layer_files(**kwargs)

    json1 = json.dumps(result1, sort_keys=True)
    json2 = json.dumps(result2, sort_keys=True)

    assert json1 == json2, (
        f"Non-deterministic output.\nRun 1: {json1}\nRun 2: {json2}"
    )


# ---------------------------------------------------------------------------
# Test 4 — TS malformed imports → no crash
# ---------------------------------------------------------------------------

def test_ts_malformed_imports_no_crash(tmp_path: Path) -> None:
    """TypeScript files with malformed/unusual import syntax → no crash, valid result."""
    malformed_content = """\
// This file has unusual/malformed import syntax
import // broken
import { something from 'missing-close
import * as  from '';
const x = require();
import { } from ''
"""
    normal_content = """\
import { foo } from './bar';
import baz from './qux';
"""
    files = []
    for i in range(5):
        if i < 2:
            name = f"malformed_{i}.ts"
            (tmp_path / name).write_text(malformed_content, encoding="utf-8")
        else:
            name = f"normal_{i}.ts"
            (tmp_path / name).write_text(normal_content, encoding="utf-8")
        files.append(name)

    # Must not raise any exception
    result = cluster_layer_files(
        layer_name="ts_layer",
        repo_root=str(tmp_path),
        files=files,
        n_clusters=2,
    )

    # Should return a valid result dict
    assert "clusters" in result
    assert "method" in result
    assert result["method"] in ("modularity", "count_balanced_fallback")

    # All files accounted for
    all_in_result = set()
    for c in result["clusters"]:
        all_in_result.update(c)
    assert all_in_result == set(files), (
        f"Files missing from result. Expected {set(files)}, got {all_in_result}"
    )


# ---------------------------------------------------------------------------
# Test 5 — n_clusters > file count
# ---------------------------------------------------------------------------

def test_n_clusters_greater_than_file_count(tmp_path: Path) -> None:
    """
    n_clusters > len(files): should handle gracefully.
    Acceptable outcomes: return len(files) clusters (one file each) or raise
    a clear error. We accept either but require no silent data loss.
    """
    files = [f"tiny_{i}.py" for i in range(3)]
    for f in files:
        (tmp_path / f).write_text(f"# {f}\n", encoding="utf-8")

    n_clusters_requested = 10  # more than the 3 files

    # Should not raise
    try:
        result = cluster_layer_files(
            layer_name="tiny_layer",
            repo_root=str(tmp_path),
            files=files,
            n_clusters=n_clusters_requested,
        )
        # If it returns, verify no files were lost
        all_in_result = set()
        for c in result["clusters"]:
            all_in_result.update(c)
        assert all_in_result == set(files), (
            f"Files lost when n_clusters > len(files). "
            f"Expected {set(files)}, got {all_in_result}"
        )
        # Number of clusters must be <= number of files
        assert len(result["clusters"]) <= len(files), (
            f"More clusters than files: {len(result['clusters'])} clusters for {len(files)} files"
        )
    except (ValueError, SystemExit) as exc:
        # Also acceptable: a clear error
        error_msg = str(exc)
        assert len(error_msg) > 0, "Error raised but message is empty"


# ---------------------------------------------------------------------------
# Test 6 — Python circular imports → no infinite loop
# ---------------------------------------------------------------------------

def test_circular_imports_terminates(tmp_path: Path) -> None:
    """
    Python files that import each other in a cycle → algorithm terminates,
    returns valid output.
    """
    # Create a cycle: a→b→c→d→e→a (5-file ring)
    ring = [f"ring_{i}.py" for i in range(5)]
    for idx, fname in enumerate(ring):
        next_mod = Path(ring[(idx + 1) % len(ring)]).stem
        write_py(tmp_path, fname, [next_mod])

    # Add a disconnected file
    (tmp_path / "standalone.py").write_text("x = 1\n", encoding="utf-8")
    all_files = ring + ["standalone.py"]

    # Use a timeout guard (subprocess would be safer but we verify termination
    # by the test framework's own timeout; here we just run it)
    result = cluster_layer_files(
        layer_name="circular_layer",
        repo_root=str(tmp_path),
        files=all_files,
        n_clusters=2,
    )

    assert "clusters" in result
    assert len(result["clusters"]) > 0

    # All files present
    all_in_result = set()
    for c in result["clusters"]:
        all_in_result.update(c)
    assert all_in_result == set(all_files), (
        f"Files lost in circular-import scenario. "
        f"Expected {set(all_files)}, got {all_in_result}"
    )


# ---------------------------------------------------------------------------
# Additional: CLI integration smoke test
# ---------------------------------------------------------------------------

def test_cli_smoke(tmp_path: Path) -> None:
    """Run the CLI entry point directly and verify output JSON shape."""
    import subprocess

    script = str(_SKILL_ROOT / "scripts" / "cluster_layer_files.py")

    # Create two tiny Python files with a mutual import
    (tmp_path / "alpha.py").write_text("from beta import x\n", encoding="utf-8")
    (tmp_path / "beta.py").write_text("from alpha import y\n", encoding="utf-8")
    (tmp_path / "gamma.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "delta.py").write_text("y = 2\n", encoding="utf-8")

    input_json = json.dumps({
        "layer_name": "smoke_layer",
        "repo_root": str(tmp_path),
        "files": ["alpha.py", "beta.py", "gamma.py", "delta.py"],
    })
    output_path = str(tmp_path / "out.json")

    proc = subprocess.run(
        [sys.executable, script, "--layer-files", input_json,
         "--n-clusters", "2", "--output", output_path],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert proc.returncode == 0, (
        f"CLI exited with {proc.returncode}\nstdout: {proc.stdout}\nstderr: {proc.stderr}"
    )

    with open(output_path) as fh:
        out = json.load(fh)

    assert out["layer_name"] == "smoke_layer"
    assert out["n_clusters"] == 2
    assert out["method"] in ("modularity", "count_balanced_fallback")
    assert isinstance(out["clusters"], list)
    assert len(out["clusters"]) == 2

    # All 4 files present in output
    all_out = {f for c in out["clusters"] for f in c}
    assert all_out == {"alpha.py", "beta.py", "gamma.py", "delta.py"}


def test_cli_invalid_n_clusters(tmp_path: Path) -> None:
    """CLI should exit with code 2 if --n-clusters < 1."""
    import subprocess

    script = str(_SKILL_ROOT / "scripts" / "cluster_layer_files.py")
    input_json = json.dumps({
        "layer_name": "l",
        "repo_root": str(tmp_path),
        "files": [],
    })
    output_path = str(tmp_path / "out.json")

    proc = subprocess.run(
        [sys.executable, script, "--layer-files", input_json,
         "--n-clusters", "0", "--output", output_path],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert proc.returncode == 2, (
        f"Expected exit code 2, got {proc.returncode}\nstderr: {proc.stderr}"
    )


def test_cli_missing_key(tmp_path: Path) -> None:
    """CLI should exit with code 2 if required JSON key missing."""
    import subprocess

    script = str(_SKILL_ROOT / "scripts" / "cluster_layer_files.py")
    # Missing 'repo_root'
    input_json = json.dumps({
        "layer_name": "l",
        "files": [],
    })
    output_path = str(tmp_path / "out.json")

    proc = subprocess.run(
        [sys.executable, script, "--layer-files", input_json,
         "--n-clusters", "2", "--output", output_path],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert proc.returncode == 2, (
        f"Expected exit code 2 for missing key, got {proc.returncode}"
    )

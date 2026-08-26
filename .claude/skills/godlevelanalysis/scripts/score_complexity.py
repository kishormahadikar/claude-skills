#!/usr/bin/env python3
"""
score_complexity.py — Phase 0.6 heuristic complexity scorer.

Reads layer_candidates.json (from prescan_structure.sh) and emits
layer_scores.json with 0-100 complexity scores per layer.

Spec: docs/superpowers/specs/2026-04-19-godlevelanalysis-dynamic.md §3 Phase 0.6

Exit codes:
  0 — success
  2 — invalid arguments
  3 — file I/O error
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Signal weights (spec §3 Phase 0.6 table)
# ---------------------------------------------------------------------------
SIGNAL_WEIGHTS: dict[str, float] = {
    "loc":           0.15,
    "cyclomatic":    0.25,
    "async_conc":    0.15,
    "io":            0.15,
    "security":      0.20,
    "orchestration": 0.10,
}
assert abs(sum(SIGNAL_WEIGHTS.values()) - 1.0) < 1e-9, "Weights must sum to 1.0"

# ---------------------------------------------------------------------------
# Role-hint multipliers (spec §3 Phase 0.6)
# ---------------------------------------------------------------------------
ROLE_ADJUSTMENTS: dict[str, float] = {
    "test":      0.4,
    "generated": 0.3,
    "config":    0.5,
    "core":      1.0,
}
DEFAULT_ROLE_ADJUSTMENT = 1.0

# ---------------------------------------------------------------------------
# Band thresholds (spec §3 Phase 0.6)
# ---------------------------------------------------------------------------
BANDS = [
    (85.0, "critical"),
    (60.0, "complex"),
    (30.0, "standard"),
    (0.0,  "trivial"),
]

# ---------------------------------------------------------------------------
# Regex patterns per signal
# The spec says "language-aware variant" is optional initially; we use a
# single generic pattern set that works across Python/TS/JS/Go/Rust.
# ---------------------------------------------------------------------------

# Cyclomatic proxy: branch/loop keywords
_RE_CYCLOMATIC = re.compile(
    r'\b(if|try|for|while|match|switch|catch)\b'
)

# Async / concurrency keywords
_RE_ASYNC = re.compile(
    r'\b(async|await|Thread|Lock|asyncio|Mutex|goroutine|channel)\b'
)

# External I/O patterns
_RE_IO = re.compile(
    r'(open\(|requests\.|fetch\(|\.sql|sqlite|subprocess|http\.|client\.)'
)

# Security surface keywords
_RE_SECURITY = re.compile(
    r'\b(eval|exec|os\.system|shell=True|auth|token|secret|crypto|input\(|raw_input)\b'
)

# Orchestration patterns
_RE_ORCHESTRATION = re.compile(
    r'\b(state|graph|router|dispatcher|workflow|pipeline|FSM)\b'
)

# ---------------------------------------------------------------------------
# Source file extensions (same allowlist as prescan_structure.sh)
# ---------------------------------------------------------------------------
SOURCE_EXTENSIONS = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx",
    ".go", ".rs", ".kt", ".swift", ".dart",
    ".java", ".cpp", ".c", ".h",
    ".rb", ".php", ".scala", ".ex", ".exs",
})


# ---------------------------------------------------------------------------
# Signal extraction
# ---------------------------------------------------------------------------

def _read_file_safely(path: str) -> str:
    """Return file text, empty string on any read error."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _count_regex(pattern: re.Pattern[str], text: str) -> int:
    return len(pattern.findall(text))


def _collect_source_files(repo_root: str, layer_paths: list[str]) -> list[str]:
    """
    Walk all paths in the layer and return source file paths that exist.
    Paths are relative to repo_root and will be resolved absolutely.
    """
    result: list[str] = []
    for rel_path in layer_paths:
        abs_path = os.path.join(repo_root, rel_path)
        if os.path.isfile(abs_path):
            if Path(abs_path).suffix in SOURCE_EXTENSIONS:
                result.append(abs_path)
        elif os.path.isdir(abs_path):
            for dirpath, _dirnames, filenames in os.walk(abs_path):
                for fname in sorted(filenames):  # sorted for determinism
                    if Path(fname).suffix in SOURCE_EXTENSIONS:
                        result.append(os.path.join(dirpath, fname))
    return result


def compute_raw_signals(
    repo_root: str,
    layer: dict[str, Any],
) -> dict[str, int]:
    """
    Compute raw (un-normalised) signal values for one layer.

    LOC is taken directly from the input (already measured by prescan).
    All regex signals are computed by scanning source file content.
    """
    loc: int = layer.get("loc", 0)

    files = _collect_source_files(repo_root, layer.get("paths", []))

    cyclomatic = 0
    async_conc = 0
    io = 0
    security = 0
    orchestration = 0

    for fpath in files:
        text = _read_file_safely(fpath)
        cyclomatic   += _count_regex(_RE_CYCLOMATIC,    text)
        async_conc   += _count_regex(_RE_ASYNC,         text)
        io           += _count_regex(_RE_IO,             text)
        security     += _count_regex(_RE_SECURITY,       text)
        orchestration += _count_regex(_RE_ORCHESTRATION, text)

    return {
        "loc":           loc,
        "cyclomatic":    cyclomatic,
        "async_conc":    async_conc,
        "io":            io,
        "security":      security,
        "orchestration": orchestration,
    }


# ---------------------------------------------------------------------------
# Single-layer raw-to-100 scaling caps (used when only 1 layer exists).
# Each cap is the raw signal count at which a layer is considered "maximally
# complex" for that signal — values above the cap are clamped to 100.
# ---------------------------------------------------------------------------
_SINGLE_LAYER_CAPS: dict[str, float] = {
    # Calibrated so that a "maximally complex" single layer scores ~100.
    # Based on injection test values: 5K LOC, 400 cyclomatic, 200 async,
    # 200 I/O, 300 security, 420 orchestration → should exceed 85.
    "loc":           5_000.0,    # 5K LOC saturates the LOC signal
    "cyclomatic":    400.0,      # 400 branch keywords
    "async_conc":    200.0,      # 200 async/concurrency keywords
    "io":            200.0,      # 200 I/O call sites
    "security":      300.0,      # 300 security-surface hits
    "orchestration": 420.0,      # 420 orchestration keywords
}


# ---------------------------------------------------------------------------
# Percentile normalisation
# ---------------------------------------------------------------------------

def percentile_normalize(values: list[float], signal_key: str = "") -> list[float]:
    """
    Percentile-rank each value across the list, mapping to [0, 100].

    For N layers, the layer with rank r (0-indexed ascending) gets score
    (r / (N-1)) * 100.  Ties share their rank position (not averaged).

    When N == 1: use raw-to-100 linear scaling capped at _SINGLE_LAYER_CAPS
    for the given signal_key.  If signal_key is unknown, cap at 100.
    """
    n = len(values)
    if n == 0:
        return []
    if n == 1:
        # Raw-to-100 scaling: scale raw value relative to per-signal cap
        cap = _SINGLE_LAYER_CAPS.get(signal_key, 100.0)
        raw = values[0]
        scaled = min(100.0, (raw / cap) * 100.0) if cap > 0 else 0.0
        return [round(scaled, 4)]

    sorted_vals = sorted(set(values))
    # Map each unique value to its 0-based rank among unique values
    val_to_rank: dict[float, int] = {v: i for i, v in enumerate(sorted_vals)}
    max_rank = len(sorted_vals) - 1

    if max_rank == 0:
        # All values are identical — every layer ties; use raw-to-cap scaling
        # to give a meaningful score rather than an arbitrary 0 or 100.
        cap = _SINGLE_LAYER_CAPS.get(signal_key, 100.0)
        common_raw = values[0]
        scaled = min(100.0, (common_raw / cap) * 100.0) if cap > 0 else 0.0
        return [round(scaled, 4)] * n

    result: list[float] = []
    for v in values:
        r = val_to_rank[v]
        score = (r / max_rank) * 100.0
        result.append(round(score, 4))
    return result


def normalize_signals_across_layers(
    raw_signals_per_layer: list[dict[str, int]],
) -> list[dict[str, float]]:
    """
    For each signal key, percentile-normalise its values across all layers.
    Returns a parallel list of dicts with normalised values.
    """
    signal_keys = list(SIGNAL_WEIGHTS.keys())
    # Gather raw values per signal
    raw_by_signal: dict[str, list[float]] = {
        k: [float(s[k]) for s in raw_signals_per_layer]
        for k in signal_keys
    }
    # Normalise each signal independently (pass signal_key for single-layer cap)
    norm_by_signal: dict[str, list[float]] = {
        k: percentile_normalize(raw_by_signal[k], signal_key=k)
        for k in signal_keys
    }
    # Transpose back to per-layer
    n = len(raw_signals_per_layer)
    return [
        {k: norm_by_signal[k][i] for k in signal_keys}
        for i in range(n)
    ]


# ---------------------------------------------------------------------------
# Band classification
# ---------------------------------------------------------------------------

def classify_band(score: float) -> str:
    for threshold, band in BANDS:
        if score >= threshold:
            return band
    return "trivial"


# ---------------------------------------------------------------------------
# Main scoring pipeline
# ---------------------------------------------------------------------------

def score_layers(candidates: dict[str, Any]) -> dict[str, Any]:
    """
    Given a layer_candidates dict, return a layer_scores dict (same shape
    with complexity_score, band, score_breakdown, role_adjustment added).
    """
    repo_root: str = candidates.get("repo_root", "")
    layers: list[dict[str, Any]] = candidates.get("layers", [])

    # 1. Compute raw signals for every layer
    raw_signals: list[dict[str, int]] = [
        compute_raw_signals(repo_root, layer) for layer in layers
    ]

    # 2. Percentile-normalise across all layers
    norm_signals: list[dict[str, float]] = normalize_signals_across_layers(raw_signals)

    # 3. Compute weighted sum + apply role-hint adjustment
    scored_layers: list[dict[str, Any]] = []
    for i, layer in enumerate(layers):
        raw = raw_signals[i]
        norm = norm_signals[i]

        weighted_sum = sum(
            norm[k] * SIGNAL_WEIGHTS[k]
            for k in SIGNAL_WEIGHTS
        )

        role_hint: str = layer.get("role_hint", "")
        role_adjustment = ROLE_ADJUSTMENTS.get(role_hint, DEFAULT_ROLE_ADJUSTMENT)

        raw_score = weighted_sum * role_adjustment

        # Clamp to [0, 100]
        complexity_score = round(max(0.0, min(100.0, raw_score)), 4)
        band = classify_band(complexity_score)

        score_breakdown = {
            "loc_raw":               raw["loc"],
            "loc_normalized":        round(norm["loc"], 4),
            "cyclomatic_raw":        raw["cyclomatic"],
            "cyclomatic_normalized": round(norm["cyclomatic"], 4),
            "async_raw":             raw["async_conc"],
            "async_normalized":      round(norm["async_conc"], 4),
            "io_raw":                raw["io"],
            "io_normalized":         round(norm["io"], 4),
            "security_raw":          raw["security"],
            "security_normalized":   round(norm["security"], 4),
            "orchestration_raw":     raw["orchestration"],
            "orchestration_normalized": round(norm["orchestration"], 4),
        }

        # Build scored layer — copy original fields + add new ones
        scored_layer: dict[str, Any] = dict(layer)
        scored_layer["complexity_score"] = complexity_score
        scored_layer["band"] = band
        scored_layer["score_breakdown"] = score_breakdown
        scored_layer["role_adjustment"] = role_adjustment

        scored_layers.append(scored_layer)

    # Build output — same top-level structure as input + scored layers
    output: dict[str, Any] = {
        "repo_root":   candidates.get("repo_root", ""),
        "scope":       candidates.get("scope", ""),
        "total_loc":   candidates.get("total_loc", 0),
        "total_files": candidates.get("total_files", 0),
        "layers":      scored_layers,
    }
    return output


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="score_complexity.py",
        description="Phase 0.6 heuristic complexity scorer for godlevelanalysis.",
    )
    parser.add_argument(
        "--layer-candidates",
        required=True,
        metavar="PATH",
        help="Path to layer_candidates.json produced by prescan_structure.sh",
    )
    parser.add_argument(
        "--output",
        required=True,
        metavar="PATH",
        help="Destination path for layer_scores.json",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    # Read input
    try:
        with open(args.layer_candidates, encoding="utf-8") as fh:
            candidates = json.load(fh)
    except FileNotFoundError:
        print(
            f"error: layer-candidates file not found: {args.layer_candidates}",
            file=sys.stderr,
        )
        return 3
    except json.JSONDecodeError as exc:
        print(
            f"error: invalid JSON in {args.layer_candidates}: {exc}",
            file=sys.stderr,
        )
        return 3

    # Score
    result = score_layers(candidates)

    # Write output (deterministic: sort_keys=False to preserve insertion order,
    # but ensure identical input → identical output via consistent field ordering)
    output_path = args.output
    try:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")  # trailing newline for POSIX compliance
    except OSError as exc:
        print(f"error: could not write output: {exc}", file=sys.stderr)
        return 3

    print(f"Wrote {output_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

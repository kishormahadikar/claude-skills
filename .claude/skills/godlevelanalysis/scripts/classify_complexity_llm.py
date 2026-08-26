#!/usr/bin/env python3
"""
classify_complexity_llm.py — Phase 0.6 Haiku complexity-refinement dispatcher.

Two modes:

  prepare  — identify ambiguity-band layers, read top-5 file headers, render
             per-task prompts, write refinement_tasks.json ready for Haiku
             dispatch by the orchestrator.

  apply    — read Haiku responses (refinement_results.json), validate and clamp
             adjustments, apply to complexity scores, write refined
             layer_scores.json.

Spec: docs/superpowers/specs/2026-04-19-godlevelanalysis-dynamic.md §3 Phase 0.6

Exit codes:
  0 — success (partial refinement skips are not fatal)
  2 — invalid arguments
  3 — file I/O error
  4 — budget exhausted AND zero layers could be refined (prepare mode only)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_AMBIGUITY_BAND_LO = 55
DEFAULT_AMBIGUITY_BAND_HI = 70
DEFAULT_BUDGET_CAP_USD = 0.10
COST_PER_REFINEMENT_USD = 0.01  # estimated cost per Haiku call

# Number of files to inspect per layer
TOP_N_FILES = 5
# Number of header lines to read per file
HEADER_LINES = 30

# Default prompt template path relative to skill root
_SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROMPT_TEMPLATE = _SKILL_ROOT / "prompts" / "haiku_complexity_refine.md"

# Band thresholds — must stay in sync with score_complexity.py
_BANDS = [
    (85.0, "critical"),
    (60.0, "complex"),
    (30.0, "standard"),
    (0.0,  "trivial"),
]


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _classify_band(score: float) -> str:
    """Map a score to its band name."""
    for threshold, band in _BANDS:
        if score >= threshold:
            return band
    return "trivial"


def _warn(msg: str) -> None:
    print(f"[classify_complexity_llm] WARNING: {msg}", file=sys.stderr)


def _info(msg: str) -> None:
    print(f"[classify_complexity_llm] {msg}", file=sys.stderr)


def _error(msg: str) -> None:
    print(f"[classify_complexity_llm] ERROR: {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def _read_json(path: str) -> dict[str, Any]:
    """Read and parse a JSON file. Raises SystemExit(3) on error."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        _error(f"Cannot read {path}: {exc}")
        sys.exit(3)


def _write_json(path: str, data: Any) -> None:
    """Write data as pretty-printed JSON. Raises SystemExit(3) on error."""
    try:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")
    except OSError as exc:
        _error(f"Cannot write {path}: {exc}")
        sys.exit(3)


def _read_file_lines(path: str, n: int) -> list[str]:
    """Return up to *n* lines from a file. Returns [] on read error."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = []
            for i, line in enumerate(fh):
                if i >= n:
                    break
                lines.append(line.rstrip("\n"))
            return lines
    except OSError:
        return []


# ---------------------------------------------------------------------------
# Top-5 file selection
# ---------------------------------------------------------------------------

SOURCE_EXTENSIONS = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx",
    ".go", ".rs", ".kt", ".swift", ".dart",
    ".java", ".cpp", ".c", ".h",
    ".rb", ".php", ".scala", ".ex", ".exs",
})


def _collect_source_files(repo_root: str, layer_paths: list[str]) -> list[str]:
    """
    Walk all paths in the layer and return absolute paths of source files.
    """
    result: list[str] = []
    for rel_path in layer_paths:
        abs_path = os.path.join(repo_root, rel_path)
        if os.path.isfile(abs_path):
            if Path(abs_path).suffix in SOURCE_EXTENSIONS:
                result.append(abs_path)
        elif os.path.isdir(abs_path):
            for dirpath, _dirnames, filenames in os.walk(abs_path):
                for fname in sorted(filenames):
                    if Path(fname).suffix in SOURCE_EXTENSIONS:
                        result.append(os.path.join(dirpath, fname))
    return result


def _file_line_count(path: str) -> int:
    """Count lines in a file. Returns 0 on error."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def _select_top_n_files(
    repo_root: str,
    layer: dict[str, Any],
    n: int = TOP_N_FILES,
) -> list[str]:
    """
    Return up to *n* source files with the most lines (largest by LOC).
    Paths are absolute.
    """
    files = _collect_source_files(repo_root, layer.get("paths", []))
    if not files:
        return []
    # Sort by line count descending; secondary sort by path for determinism
    sized = sorted(
        ((f, _file_line_count(f)) for f in files),
        key=lambda t: (-t[1], t[0]),
    )
    return [f for f, _ in sized[:n]]


# ---------------------------------------------------------------------------
# Prompt rendering
# ---------------------------------------------------------------------------

def _format_score_breakdown(score_breakdown: dict[str, Any]) -> str:
    """
    Format the score_breakdown dict into a bullet list suitable for the prompt.

    Only emit normalized values (the metrics the Haiku agent can reason about).
    """
    lines = []
    # Emit in a deterministic order matching the signal names
    signal_keys = [
        ("loc_normalized",           "loc_normalized"),
        ("cyclomatic_normalized",    "cyclomatic_normalized"),
        ("async_normalized",         "async_normalized"),
        ("io_normalized",            "io_normalized"),
        ("security_normalized",      "security_normalized"),
        ("orchestration_normalized", "orchestration_normalized"),
    ]
    for raw_key, display_key in signal_keys:
        if raw_key in score_breakdown:
            val = score_breakdown[raw_key]
            lines.append(f"- {display_key}: {val}")
    # Emit any remaining keys not covered above
    covered = {k for k, _ in signal_keys}
    for k, v in score_breakdown.items():
        if k not in covered:
            lines.append(f"- {k}: {v}")
    return "\n".join(lines) if lines else "(no breakdown available)"


def _format_file_headers(
    repo_root: str,
    layer: dict[str, Any],
    top_files: list[str],
) -> str:
    """
    Read first HEADER_LINES lines from each top file and format as markdown
    code blocks.  Paths shown relative to repo_root.
    """
    sections: list[str] = []
    for abs_path in top_files:
        try:
            rel_path = os.path.relpath(abs_path, repo_root)
        except ValueError:
            rel_path = abs_path  # Windows edge-case: different drives
        lines = _read_file_lines(abs_path, HEADER_LINES)
        header_text = "\n".join(lines) if lines else "(unreadable)"
        sections.append(f"### {rel_path}\n```\n{header_text}\n```\n")
    return "\n".join(sections) if sections else "(no files found)"


def _render_prompt(
    template: str,
    layer: dict[str, Any],
    repo_root: str,
) -> str:
    """
    Substitute template variables for one layer.

    Variables:
      {{LAYER_NAME}}       — layer["name"]
      {{HEURISTIC_SCORE}}  — layer["complexity_score"] rounded to 1 decimal
      {{SCORE_BREAKDOWN}}  — formatted signal breakdown
      {{FILE_HEADERS}}     — top-5 file first-30-line blocks
    """
    top_files = _select_top_n_files(repo_root, layer, n=TOP_N_FILES)

    layer_name = layer.get("name", "(unknown)")
    heuristic_score = round(float(layer.get("complexity_score", 0)), 1)
    score_breakdown_text = _format_score_breakdown(
        layer.get("score_breakdown", {})
    )
    file_headers_text = _format_file_headers(repo_root, layer, top_files)

    rendered = template
    rendered = rendered.replace("{{LAYER_NAME}}", str(layer_name))
    rendered = rendered.replace("{{HEURISTIC_SCORE}}", str(heuristic_score))
    rendered = rendered.replace("{{SCORE_BREAKDOWN}}", score_breakdown_text)
    rendered = rendered.replace("{{FILE_HEADERS}}", file_headers_text)
    return rendered


# ---------------------------------------------------------------------------
# Mode: prepare
# ---------------------------------------------------------------------------

def run_prepare(
    layer_scores_path: str,
    output_tasks_path: str,
    ambiguity_lo: int,
    ambiguity_hi: int,
    budget_cap_usd: float,
    prompt_template_path: str,
) -> int:
    """
    Identify ambiguity-band layers, render prompts, write refinement_tasks.json.

    Returns exit code (0, 3, or 4).
    """
    # Read inputs
    layer_scores = _read_json(layer_scores_path)
    try:
        with open(prompt_template_path, encoding="utf-8") as fh:
            template = fh.read()
    except OSError as exc:
        _error(f"Cannot read prompt template {prompt_template_path}: {exc}")
        return 3

    repo_root: str = layer_scores.get("repo_root", "")
    layers: list[dict[str, Any]] = layer_scores.get("layers", [])

    # Filter to ambiguity band
    ambiguous = [
        layer for layer in layers
        if ambiguity_lo <= float(layer.get("complexity_score", 0)) <= ambiguity_hi
    ]
    _info(
        f"Found {len(ambiguous)} ambiguity-band layer(s) "
        f"({ambiguity_lo}–{ambiguity_hi}) out of {len(layers)} total."
    )

    if not ambiguous:
        _info("No ambiguous layers — writing empty tasks file.")
        _write_json(output_tasks_path, {
            "budget_cap_usd": budget_cap_usd,
            "estimated_cost_usd": 0.0,
            "num_tasks": 0,
            "tasks": [],
        })
        return 0

    # Budget check: estimate total cost
    estimated_total = len(ambiguous) * COST_PER_REFINEMENT_USD
    if estimated_total > budget_cap_usd:
        # Keep highest-complexity subset that fits budget
        max_tasks = int(budget_cap_usd / COST_PER_REFINEMENT_USD)
        if max_tasks == 0:
            _error(
                f"Budget ${budget_cap_usd:.2f} too small for even one refinement "
                f"(${COST_PER_REFINEMENT_USD:.2f} each). "
                f"Zero tasks written."
            )
            _write_json(output_tasks_path, {
                "budget_cap_usd": budget_cap_usd,
                "estimated_cost_usd": 0.0,
                "num_tasks": 0,
                "tasks": [],
            })
            return 4
        _warn(
            f"Estimated cost ${estimated_total:.2f} exceeds budget cap "
            f"${budget_cap_usd:.2f}. Keeping {max_tasks} highest-complexity "
            f"layers (dropping {len(ambiguous) - max_tasks})."
        )
        # Sort descending by complexity_score, keep top max_tasks
        ambiguous = sorted(
            ambiguous,
            key=lambda l: float(l.get("complexity_score", 0)),
            reverse=True,
        )[:max_tasks]
        estimated_total = len(ambiguous) * COST_PER_REFINEMENT_USD

    # Render prompts for each selected layer
    tasks: list[dict[str, Any]] = []
    for layer in ambiguous:
        layer_name = layer.get("name", "(unknown)")
        _info(f"Rendering prompt for layer: {layer_name}")
        rendered = _render_prompt(template, layer, repo_root)
        tasks.append({
            "layer_name": layer_name,
            "heuristic_score": round(float(layer.get("complexity_score", 0)), 4),
            "prompt": rendered,
        })

    output = {
        "budget_cap_usd": budget_cap_usd,
        "estimated_cost_usd": round(estimated_total, 4),
        "num_tasks": len(tasks),
        "tasks": tasks,
    }
    _write_json(output_tasks_path, output)
    _info(
        f"Wrote {len(tasks)} task(s) to {output_tasks_path} "
        f"(estimated ${estimated_total:.4f})."
    )
    return 0


# ---------------------------------------------------------------------------
# Mode: apply
# ---------------------------------------------------------------------------

def _parse_haiku_result(raw: Any) -> tuple[int, str] | None:
    """
    Parse and validate one Haiku result object.

    Returns (adjustment, reason) or None if malformed.
    """
    if not isinstance(raw, dict):
        return None
    if "adjustment" not in raw:
        return None
    try:
        adjustment = int(raw["adjustment"])
    except (TypeError, ValueError):
        return None
    reason = str(raw.get("reason", ""))
    return adjustment, reason


def _clamp_adjustment(adjustment: int, lo: int = -10, hi: int = 10) -> tuple[int, bool]:
    """Clamp adjustment to [lo, hi]. Returns (clamped, was_clamped)."""
    clamped = max(lo, min(hi, adjustment))
    return clamped, clamped != adjustment


def run_apply(
    layer_scores_path: str,
    refinement_results_path: str,
    output_path: str,
    ambiguity_lo: int,
    ambiguity_hi: int,
) -> int:
    """
    Apply Haiku adjustments to layer scores and write refined layer_scores.json.

    Returns exit code (0 or 3).
    """
    layer_scores = _read_json(layer_scores_path)
    refinement_results = _read_json(refinement_results_path)

    # Build lookup: layer_name → result object
    results_list: list[dict[str, Any]] = refinement_results.get("results", [])
    results_by_name: dict[str, dict[str, Any]] = {}
    for item in results_list:
        if isinstance(item, dict) and "layer_name" in item:
            results_by_name[str(item["layer_name"])] = item

    layers: list[dict[str, Any]] = layer_scores.get("layers", [])
    refined_layers: list[dict[str, Any]] = []

    for layer in layers:
        layer_name = layer.get("name", "")
        layer_out = dict(layer)  # shallow copy

        if layer_name not in results_by_name:
            # Not in results — mark unrefined
            layer_out["llm_refined"] = False
            refined_layers.append(layer_out)
            continue

        raw_result = results_by_name[layer_name]
        parsed = _parse_haiku_result(raw_result)

        if parsed is None:
            # Malformed result
            skip_reason = (
                f"malformed Haiku result: missing or non-integer 'adjustment' "
                f"(got {json.dumps(raw_result)[:120]})"
            )
            _warn(f"Layer '{layer_name}': {skip_reason}")
            layer_out["llm_refined"] = False
            layer_out["refinement_skipped_reason"] = skip_reason
            refined_layers.append(layer_out)
            continue

        adjustment, reason = parsed
        clamped, was_clamped = _clamp_adjustment(adjustment)
        if was_clamped:
            _warn(
                f"Layer '{layer_name}': adjustment {adjustment} out of [-10, 10] "
                f"range — clamped to {clamped}."
            )

        old_score = float(layer.get("complexity_score", 0))
        new_score = max(0.0, min(100.0, old_score + clamped))

        layer_out["complexity_score"] = round(new_score, 4)
        layer_out["band"] = _classify_band(new_score)
        layer_out["llm_refined"] = True
        layer_out["refinement_adjustment"] = clamped
        layer_out["refinement_reason"] = reason

        _info(
            f"Layer '{layer_name}': {old_score:.1f} → {new_score:.1f} "
            f"(adjustment={clamped:+d}, reason='{reason}')"
        )
        refined_layers.append(layer_out)

    # Build output — same top-level structure as input
    output: dict[str, Any] = dict(layer_scores)
    output["layers"] = refined_layers

    _write_json(output_path, output)
    refined_count = sum(1 for l in refined_layers if l.get("llm_refined"))
    _info(
        f"Wrote refined scores to {output_path} "
        f"({refined_count}/{len(refined_layers)} layers refined)."
    )
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="classify_complexity_llm.py",
        description=(
            "Phase 0.6 Haiku complexity-refinement dispatcher. "
            "Mode 'prepare': identify ambiguity-band layers and render prompts. "
            "Mode 'apply': apply Haiku adjustments to layer scores."
        ),
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=["prepare", "apply"],
        help="Operating mode.",
    )
    parser.add_argument(
        "--layer-scores",
        required=True,
        metavar="PATH",
        help="Path to layer_scores.json (input in both modes).",
    )
    # prepare-mode args
    parser.add_argument(
        "--output-tasks",
        metavar="PATH",
        help="[prepare] Destination path for refinement_tasks.json.",
    )
    # apply-mode args
    parser.add_argument(
        "--refinement-results",
        metavar="PATH",
        help="[apply] Path to refinement_results.json with Haiku responses.",
    )
    parser.add_argument(
        "--output",
        metavar="PATH",
        help="[apply] Destination path for refined layer_scores.json.",
    )
    # shared optional args
    parser.add_argument(
        "--ambiguity-band-lo",
        type=int,
        default=DEFAULT_AMBIGUITY_BAND_LO,
        metavar="INT",
        help=f"Lower bound of ambiguity band (default: {DEFAULT_AMBIGUITY_BAND_LO}).",
    )
    parser.add_argument(
        "--ambiguity-band-hi",
        type=int,
        default=DEFAULT_AMBIGUITY_BAND_HI,
        metavar="INT",
        help=f"Upper bound of ambiguity band (default: {DEFAULT_AMBIGUITY_BAND_HI}).",
    )
    parser.add_argument(
        "--budget-cap-usd",
        type=float,
        default=DEFAULT_BUDGET_CAP_USD,
        metavar="FLOAT",
        help=f"Max USD spend on Haiku refinement (default: {DEFAULT_BUDGET_CAP_USD}).",
    )
    parser.add_argument(
        "--prompt-template",
        metavar="PATH",
        default=str(DEFAULT_PROMPT_TEMPLATE),
        help=f"Path to Haiku prompt template (default: {DEFAULT_PROMPT_TEMPLATE}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    mode: str = args.mode

    if mode == "prepare":
        if not args.output_tasks:
            print(
                "error: --output-tasks is required for prepare mode.",
                file=sys.stderr,
            )
            return 2
        return run_prepare(
            layer_scores_path=args.layer_scores,
            output_tasks_path=args.output_tasks,
            ambiguity_lo=args.ambiguity_band_lo,
            ambiguity_hi=args.ambiguity_band_hi,
            budget_cap_usd=args.budget_cap_usd,
            prompt_template_path=args.prompt_template,
        )

    elif mode == "apply":
        if not args.refinement_results:
            print(
                "error: --refinement-results is required for apply mode.",
                file=sys.stderr,
            )
            return 2
        if not args.output:
            print(
                "error: --output is required for apply mode.",
                file=sys.stderr,
            )
            return 2
        return run_apply(
            layer_scores_path=args.layer_scores,
            refinement_results_path=args.refinement_results,
            output_path=args.output,
            ambiguity_lo=args.ambiguity_band_lo,
            ambiguity_hi=args.ambiguity_band_hi,
        )

    else:
        # argparse already enforces choices; this is dead code
        _error(f"Unknown mode: {mode}")
        return 2


if __name__ == "__main__":
    sys.exit(main())

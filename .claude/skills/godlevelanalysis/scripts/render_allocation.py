"""
scripts/render_allocation.py — Phase 1.5 allocation plan renderer.

Reads allocation.json and prints a human-readable confirmation table to stdout.

Exit codes:
  0  success
  2  invalid args / bad JSON
  3  file I/O error
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# ─── column widths ────────────────────────────────────────────────────────────
_W_LAYER  = 30   # layer name (left-aligned)
_W_SCORE  = 5    # score (right-aligned, includes leading space)
_W_MODEL  = 8    # model (left-aligned)
_W_AGENTS = 7    # agent count (right-aligned)
_W_COST   = 9    # estimated cost (right-aligned, "$X.XX")

# separator line length  (30 + 5 + 1 + 8 + 7 + 9 + extra spaces between cols = ~64)
_SEP_LEN  = 62
_SEP      = "─" * _SEP_LEN


def _truncate(name: str, width: int) -> str:
    """Left-pad or truncate a string to exactly `width` chars."""
    if len(name) > width:
        return name[: width - 1] + "…"
    return name


def _fmt_cost(val: float) -> str:
    return f"${val:.2f}"


def _render_layers(layers: list[dict[str, Any]]) -> list[str]:
    """Return formatted layer lines (name, score, model, agents, cost + slices)."""
    lines: list[str] = []
    for layer in layers:
        name    = _truncate(str(layer.get("name", "")), _W_LAYER)
        score   = int(layer.get("complexity", layer.get("score", 0)))
        model   = str(layer.get("model", ""))
        agents  = int(layer.get("agents", 1))
        cost    = float(layer.get("est_cost", 0.0))

        # main row
        lines.append(
            f"{name:<{_W_LAYER}}"
            f"{score:{_W_SCORE}d}"
            f"  {model:<{_W_MODEL}}"
            f"{agents:{_W_AGENTS}d}"
            f"  {_fmt_cost(cost):>{_W_COST}}"
        )

        # slice lines (only when agents > 1 and file_slices present)
        file_slices: list[list[str]] = layer.get("file_slices", [])
        if file_slices and agents > 1:
            for i, slice_files in enumerate(file_slices, 1):
                # build file list string, truncate at 80 chars
                joined = ", ".join(slice_files)
                max_len = 75  # leave room for prefix "  └─ slice N: "
                if len(joined) > max_len:
                    # find how many files fit, then add (+M more)
                    truncated = joined[:max_len]
                    # clip at last ", " boundary so we don't cut a filename midway
                    cutoff = truncated.rfind(", ")
                    if cutoff > 0:
                        truncated = truncated[:cutoff]
                    # count how many files we actually showed
                    shown_names = truncated.split(", ")
                    remaining   = len(slice_files) - len(shown_names)
                    file_str    = f"{truncated} (+{remaining} more)"
                else:
                    file_str = joined
                lines.append(f"  └─ slice {i}: {file_str}")

    return lines


def _render_cross_cutting(cross_cutting: list[dict[str, Any]]) -> list[str]:
    """Return cross-cutting section lines."""
    if not cross_cutting:
        return []
    lines = ["", "Cross-cutting axes:"]
    for axis in cross_cutting:
        name  = str(axis.get("name", axis.get("axis", "")))
        model = str(axis.get("model", ""))
        cost  = float(axis.get("est_cost", 0.0))
        lines.append(f"  {name:<12}{model:<8}  {_fmt_cost(cost):>7}")
    return lines


def render_text(alloc: dict[str, Any]) -> str:
    """Build the full text render of an allocation plan."""
    tier          = alloc.get("tier", "?")
    budget_cap    = float(alloc.get("budget_cap", 0.0))
    quality_floor = alloc.get("quality_floor", "?")
    rounds        = alloc.get("rounds", 1)
    revisit_mode  = alloc.get("revisit_mode", "?")
    cross_enabled = alloc.get("cross_cutting_enabled", False)
    layers        = alloc.get("layers", [])
    cross_cutting = alloc.get("cross_cutting", [])

    analysis_cost    = float(alloc.get("analysis_cost", 0.0))
    fix_reservation  = float(alloc.get("fix_reservation", 0.0))
    revisit_cost     = float(alloc.get("revisit_cost", 0.0))
    report_cost      = float(alloc.get("report_cost", 0.0))
    total_est_cost   = float(alloc.get("total_est_cost", 0.0))
    headroom         = float(alloc.get("headroom", budget_cap - total_est_cost))

    out: list[str] = []

    # ── header ────────────────────────────────────────────────────────────────
    out.append("Godlevel Allocation Plan")
    out.append("")
    out.append(f"Tier:        {tier:<15}Budget: {_fmt_cost(budget_cap)}")
    out.append(f"Quality:     {quality_floor:<15}Rounds: {rounds}")
    out.append(f"Revisit:     {revisit_mode:<15}Cross-cutting: {'yes' if cross_enabled else 'no'}")
    out.append("")

    # ── column header ─────────────────────────────────────────────────────────
    header = (
        f"{'Layer':<{_W_LAYER}}"
        f"{'Score':>{_W_SCORE}}"
        f"  {'Model':<{_W_MODEL}}"
        f"{'Agents':>{_W_AGENTS}}"
        f"  {'Est. Cost':>{_W_COST}}"
    )
    out.append(header)
    out.append(_SEP)

    # ── layers ────────────────────────────────────────────────────────────────
    out.extend(_render_layers(layers))

    # ── cross-cutting (after layers) ──────────────────────────────────────────
    out.extend(_render_cross_cutting(cross_cutting))

    # ── cost summary ──────────────────────────────────────────────────────────
    out.append(_SEP)
    out.append(f"{'Analysis:':<17}{_fmt_cost(analysis_cost):>10}")
    out.append(f"{'Fix reservation:':<17}{_fmt_cost(fix_reservation):>10}")
    out.append(f"{'Revisit:':<17}{_fmt_cost(revisit_cost):>10}")
    out.append(f"{'Report:':<17}{_fmt_cost(report_cost):>10}")
    out.append(_SEP)
    out.append(f"{'Total est:':<17}{_fmt_cost(total_est_cost):>10}")
    out.append(f"{'Headroom:':<17}{_fmt_cost(headroom):>10}")
    out.append("")

    # ── confirm prompt ────────────────────────────────────────────────────────
    out.append("Confirm? [y/n/edit/details <layer>]")

    return "\n".join(out)


def render_details(alloc: dict[str, Any], layer_name: str) -> str:
    """Print score_breakdown for a single layer, if available."""
    layers = alloc.get("layers", [])
    for layer in layers:
        if layer.get("name", "") == layer_name:
            breakdown = layer.get("score_breakdown")
            if breakdown is None:
                return (
                    f"details unavailable — re-run prescan for breakdown "
                    f"(layer '{layer_name}' has no score_breakdown field)"
                )
            lines = [f"Score breakdown for '{layer_name}':"]
            if isinstance(breakdown, dict):
                for k, v in breakdown.items():
                    lines.append(f"  {k}: {v}")
            else:
                lines.append(f"  {breakdown}")
            return "\n".join(lines)

    # layer not found
    available = [str(la.get("name", "")) for la in layers]
    avail_str = ", ".join(available) if available else "(no layers)"
    return (
        f"Layer '{layer_name}' not found in allocation.\n"
        f"Available layers: {avail_str}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render allocation.json as a human-readable plan.",
        prog="render_allocation.py",
    )
    parser.add_argument(
        "--allocation",
        required=True,
        metavar="PATH",
        help="Path to allocation.json",
    )
    parser.add_argument(
        "--details",
        metavar="LAYER_NAME",
        default=None,
        help="Print score_breakdown for one layer and exit",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format: 'text' (default) or 'json' (pass-through)",
    )

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    # ── load allocation file ──────────────────────────────────────────────────
    alloc_path = Path(args.allocation)
    try:
        alloc_text = alloc_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"error: file not found: {alloc_path}", file=sys.stderr)
        return 3
    except PermissionError as exc:
        print(f"error: cannot read file: {exc}", file=sys.stderr)
        return 3
    except OSError as exc:
        print(f"error: I/O error reading {alloc_path}: {exc}", file=sys.stderr)
        return 3

    try:
        alloc = json.loads(alloc_text)
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON in {alloc_path}: {exc}", file=sys.stderr)
        return 2

    if not isinstance(alloc, dict):
        print("error: allocation.json must be a JSON object", file=sys.stderr)
        return 2

    # ── dispatch ──────────────────────────────────────────────────────────────
    if args.format == "json":
        print(json.dumps(alloc, indent=2))
        return 0

    if args.details is not None:
        print(render_details(alloc, args.details))
        return 0

    print(render_text(alloc))
    return 0


if __name__ == "__main__":
    sys.exit(main())

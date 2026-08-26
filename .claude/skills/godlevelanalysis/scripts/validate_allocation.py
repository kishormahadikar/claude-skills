#!/usr/bin/env python3
"""validate_allocation.py — Phase 1.5 allocation.json schema + invariant checker.

Stdlib only, Python 3.11+.

Usage:
    python3 validate_allocation.py --allocation <path>

Exit codes:
    0 — allocation is valid (prints "allocation valid" to stdout)
    1 — allocation is invalid (prints all errors to stderr)
    2 — bad CLI args / file not found / JSON parse error
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Allowed enum values
# ---------------------------------------------------------------------------

VALID_TIERS = {"nano", "light", "standard", "deep", "god", "custom"}

VALID_QUALITY_FLOORS = {
    "sonnet_only",
    "sonnet_preferred",
    "mixed",
    "opus_preferred",
    "opus_only",
}

VALID_REVISIT_MODES = {"batched_sonnet", "sonnet_per_bug", "opus_per_bug"}

VALID_MODELS = {"sonnet", "opus"}

# Tiers that allow non-empty cross_cutting
CROSS_CUTTING_ALLOWED_TIERS = {"god", "custom"}

# Required top-level fields
REQUIRED_TOP_LEVEL = [
    "tier",
    "budget_cap",
    "quality_floor",
    "rounds",
    "revisit_mode",
    "cross_cutting_enabled",
    "layers",
    "cross_cutting",
    "analysis_cost",
    "fix_reservation",
    "revisit_cost",
    "report_cost",
    "total_est_cost",
    "headroom",
]

# Float tolerance constants
TOTAL_COST_BUDGET_TOL = 0.01
HEADROOM_TOL = 0.02
COMPONENT_SUM_TOL = 0.05


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _is_float_like(val: Any) -> bool:
    """Accept int or float (not bool)."""
    return _is_number(val)


# ---------------------------------------------------------------------------
# Main validation function
# ---------------------------------------------------------------------------

def validate(data: dict) -> list[str]:
    """Validate allocation dict. Returns list of error strings (empty = valid)."""
    errors: list[str] = []

    # -----------------------------------------------------------------------
    # 1. Required top-level fields
    # -----------------------------------------------------------------------
    for field in REQUIRED_TOP_LEVEL:
        if field not in data:
            errors.append(f"Missing required field: '{field}'")

    # Note: we do NOT bail early after missing-field errors — we continue to check
    # all fields that ARE present, so multiple independent errors are all reported.
    # Fields that are absent simply produce the "missing" error above; enum/type
    # checks below use `.get()` with a sentinel to skip absent fields gracefully.

    # -----------------------------------------------------------------------
    # 2. tier ∈ {nano, light, standard, deep, god, custom}
    # -----------------------------------------------------------------------
    tier = data.get("tier")
    if tier is not None:
        if not isinstance(tier, str) or tier not in VALID_TIERS:
            errors.append(
                f"Invalid tier: {tier!r}. Must be one of {sorted(VALID_TIERS)}"
            )
    elif "tier" in data:
        # tier is present but None
        errors.append(
            f"Invalid tier: {tier!r}. Must be one of {sorted(VALID_TIERS)}"
        )

    # -----------------------------------------------------------------------
    # 3. quality_floor ∈ allowed set
    # -----------------------------------------------------------------------
    qf = data.get("quality_floor")
    if "quality_floor" in data:
        if not isinstance(qf, str) or qf not in VALID_QUALITY_FLOORS:
            errors.append(
                f"Invalid quality_floor: {qf!r}. Must be one of {sorted(VALID_QUALITY_FLOORS)}"
            )

    # -----------------------------------------------------------------------
    # 4. rounds is int >= 1
    # -----------------------------------------------------------------------
    rounds = data.get("rounds")
    if "rounds" in data:
        if not isinstance(rounds, int) or isinstance(rounds, bool) or rounds < 1:
            errors.append(
                f"'rounds' must be an integer >= 1, got: {rounds!r}"
            )

    # -----------------------------------------------------------------------
    # 5. revisit_mode ∈ allowed set
    # -----------------------------------------------------------------------
    rm = data.get("revisit_mode")
    if "revisit_mode" in data:
        if not isinstance(rm, str) or rm not in VALID_REVISIT_MODES:
            errors.append(
                f"Invalid revisit_mode: {rm!r}. Must be one of {sorted(VALID_REVISIT_MODES)}"
            )

    # -----------------------------------------------------------------------
    # 6. cross_cutting_enabled is bool
    # -----------------------------------------------------------------------
    cce = data.get("cross_cutting_enabled")
    if "cross_cutting_enabled" in data:
        if not isinstance(cce, bool):
            errors.append(
                f"'cross_cutting_enabled' must be a bool, got: {type(cce).__name__}"
            )

    # -----------------------------------------------------------------------
    # 7. Float fields
    # -----------------------------------------------------------------------
    float_fields = [
        "budget_cap",
        "analysis_cost",
        "fix_reservation",
        "revisit_cost",
        "report_cost",
        "total_est_cost",
        "headroom",
    ]
    for field in float_fields:
        if field in data:
            val = data[field]
            if not _is_float_like(val):
                errors.append(
                    f"'{field}' must be a float/number, got: {type(val).__name__}"
                )

    # -----------------------------------------------------------------------
    # 8. layers is list (warn if empty, but allow it)
    # -----------------------------------------------------------------------
    layers_raw = data.get("layers")
    if "layers" in data:
        if not isinstance(layers_raw, list):
            errors.append(f"'layers' must be a list, got: {type(layers_raw).__name__}")
            layers = []
        else:
            layers = layers_raw
            if len(layers) == 0:
                # Allowed per spec — emit warning to stderr but NOT an error
                print(
                    "WARNING: 'layers' is empty — all layers may have been excluded.",
                    file=sys.stderr,
                )
    else:
        layers = []

    # -----------------------------------------------------------------------
    # 9. cross_cutting is list
    # -----------------------------------------------------------------------
    cross_cutting_raw = data.get("cross_cutting")
    if "cross_cutting" in data:
        if not isinstance(cross_cutting_raw, list):
            errors.append(
                f"'cross_cutting' must be a list, got: {type(cross_cutting_raw).__name__}"
            )
            cross_cutting = []
        else:
            cross_cutting = cross_cutting_raw
    else:
        cross_cutting = []

    # -----------------------------------------------------------------------
    # 10. Layer entry validation
    # -----------------------------------------------------------------------
    for idx, layer in enumerate(layers):
        prefix = f"layers[{idx}]"
        if not isinstance(layer, dict):
            errors.append(f"{prefix}: must be an object, got {type(layer).__name__}")
            continue

        # name
        if "name" not in layer:
            errors.append(f"{prefix}: missing field 'name'")
        elif not isinstance(layer["name"], str):
            errors.append(f"{prefix}.name: must be a string")

        # complexity
        if "complexity" not in layer:
            errors.append(f"{prefix}: missing field 'complexity'")
        elif not _is_number(layer["complexity"]):
            errors.append(f"{prefix}.complexity: must be a number, got {type(layer['complexity']).__name__}")
        elif not (0 <= layer["complexity"] <= 100):
            errors.append(f"{prefix}.complexity: must be in range 0-100, got {layer['complexity']}")

        # model
        if "model" not in layer:
            errors.append(f"{prefix}: missing field 'model'")
        elif layer["model"] not in VALID_MODELS:
            errors.append(
                f"{prefix}.model: invalid value {layer['model']!r}. Must be one of {sorted(VALID_MODELS)}"
            )

        # agents
        if "agents" not in layer:
            errors.append(f"{prefix}: missing field 'agents'")
        else:
            agents_val = layer["agents"]
            if not isinstance(agents_val, int) or isinstance(agents_val, bool) or agents_val < 1:
                errors.append(f"{prefix}.agents: must be an int >= 1, got {agents_val!r}")

        # est_cost
        if "est_cost" not in layer:
            errors.append(f"{prefix}: missing field 'est_cost'")
        elif not _is_float_like(layer["est_cost"]):
            errors.append(f"{prefix}.est_cost: must be a float >= 0, got {type(layer['est_cost']).__name__}")
        elif layer["est_cost"] < 0:
            errors.append(f"{prefix}.est_cost: must be >= 0, got {layer['est_cost']}")

        # file_slices
        if "file_slices" not in layer:
            errors.append(f"{prefix}: missing field 'file_slices'")
        else:
            fs = layer["file_slices"]
            agents_ok = (
                isinstance(layer.get("agents"), int)
                and not isinstance(layer.get("agents"), bool)
                and layer.get("agents", 0) >= 1
            )
            if agents_ok:
                agents_count = layer["agents"]
                if agents_count > 1:
                    # file_slices must be non-null list with len == agents
                    if fs is None:
                        errors.append(
                            f"{prefix}.file_slices: agents={agents_count} requires "
                            f"file_slices to be a list (not null)"
                        )
                    elif not isinstance(fs, list):
                        errors.append(
                            f"{prefix}.file_slices: must be a list, got {type(fs).__name__}"
                        )
                    elif len(fs) != agents_count:
                        errors.append(
                            f"{prefix}.file_slices: length must equal agents ({agents_count}), "
                            f"got {len(fs)}"
                        )
                    else:
                        # Validate each slice is a list of strings
                        for si, sl in enumerate(fs):
                            if not isinstance(sl, list):
                                errors.append(
                                    f"{prefix}.file_slices[{si}]: must be a list of strings, "
                                    f"got {type(sl).__name__}"
                                )
                            else:
                                for sj, item in enumerate(sl):
                                    if not isinstance(item, str):
                                        errors.append(
                                            f"{prefix}.file_slices[{si}][{sj}]: "
                                            f"must be a string, got {type(item).__name__}"
                                        )
                else:
                    # agents == 1: file_slices must be null OR list with 1 inner list
                    if fs is not None:
                        if not isinstance(fs, list):
                            errors.append(
                                f"{prefix}.file_slices: must be null or a list, "
                                f"got {type(fs).__name__}"
                            )
                        elif len(fs) != 1:
                            errors.append(
                                f"{prefix}.file_slices: agents=1 allows null or a 1-element list, "
                                f"got list of length {len(fs)}"
                            )

    # -----------------------------------------------------------------------
    # 11. cross_cutting entry validation
    # -----------------------------------------------------------------------
    for idx, entry in enumerate(cross_cutting):
        prefix = f"cross_cutting[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: must be an object, got {type(entry).__name__}")
            continue

        if "axis" not in entry:
            errors.append(f"{prefix}: missing field 'axis'")
        elif not isinstance(entry["axis"], str):
            errors.append(f"{prefix}.axis: must be a string")

        if "model" not in entry:
            errors.append(f"{prefix}: missing field 'model'")
        elif entry["model"] not in VALID_MODELS:
            errors.append(
                f"{prefix}.model: invalid value {entry['model']!r}. "
                f"Must be one of {sorted(VALID_MODELS)}"
            )

        if "est_cost" not in entry:
            errors.append(f"{prefix}: missing field 'est_cost'")
        elif not _is_float_like(entry["est_cost"]):
            errors.append(
                f"{prefix}.est_cost: must be a float >= 0, "
                f"got {type(entry['est_cost']).__name__}"
            )
        elif entry["est_cost"] < 0:
            errors.append(f"{prefix}.est_cost: must be >= 0, got {entry['est_cost']}")

    # -----------------------------------------------------------------------
    # Invariants (only check if basic type validations passed for the involved fields)
    # -----------------------------------------------------------------------

    # Pull validated floats (skip invariants involving fields that already errored)
    def _get_float(field: str) -> float | None:
        val = data.get(field)
        if _is_float_like(val):
            return float(val)
        return None

    budget_cap = _get_float("budget_cap")
    total_est_cost = _get_float("total_est_cost")
    headroom = _get_float("headroom")
    analysis_cost = _get_float("analysis_cost")
    fix_reservation = _get_float("fix_reservation")
    revisit_cost = _get_float("revisit_cost")
    report_cost = _get_float("report_cost")

    # Invariant 1 is already covered per-layer (agents >= 1 check above).

    # Invariant 2: total_est_cost <= budget_cap + 0.01
    if budget_cap is not None and total_est_cost is not None:
        if total_est_cost > budget_cap + TOTAL_COST_BUDGET_TOL:
            errors.append(
                f"Invariant 2 violated: total_est_cost ({total_est_cost}) > "
                f"budget_cap ({budget_cap}) + {TOTAL_COST_BUDGET_TOL} "
                f"(max allowed: {budget_cap + TOTAL_COST_BUDGET_TOL})"
            )

    # Invariant 3: headroom == round(budget_cap - total_est_cost, 2)
    if budget_cap is not None and total_est_cost is not None and headroom is not None:
        expected_headroom = round(budget_cap - total_est_cost, 2)
        if abs(headroom - expected_headroom) > HEADROOM_TOL:
            errors.append(
                f"Invariant 3 violated: headroom ({headroom}) != "
                f"round(budget_cap - total_est_cost, 2) = {expected_headroom} "
                f"(tolerance: {HEADROOM_TOL})"
            )

    # Invariant 4: if cross_cutting non-empty, cross_cutting_enabled must be True
    #              AND tier must be 'god' or 'custom'
    if isinstance(cross_cutting, list) and len(cross_cutting) > 0:
        if isinstance(cce, bool) and not cce:
            errors.append(
                "Invariant 4 violated: cross_cutting is non-empty but "
                "'cross_cutting_enabled' is false"
            )
        tier_val = data.get("tier")
        if isinstance(tier_val, str) and tier_val not in CROSS_CUTTING_ALLOWED_TIERS:
            errors.append(
                f"Invariant 4 violated: cross_cutting is non-empty but tier is "
                f"{tier_val!r}. Non-empty cross_cutting requires tier in "
                f"{sorted(CROSS_CUTTING_ALLOWED_TIERS)}"
            )

    # Invariant 5: total_est_cost == round(analysis_cost + fix_reservation + revisit_cost + report_cost, 2)
    if (
        total_est_cost is not None
        and analysis_cost is not None
        and fix_reservation is not None
        and revisit_cost is not None
        and report_cost is not None
    ):
        component_sum = round(analysis_cost + fix_reservation + revisit_cost + report_cost, 2)
        if abs(total_est_cost - component_sum) > COMPONENT_SUM_TOL:
            errors.append(
                f"Invariant 5 violated: total_est_cost ({total_est_cost}) != "
                f"round(analysis_cost + fix_reservation + revisit_cost + report_cost, 2) "
                f"= {component_sum} (tolerance: {COMPONENT_SUM_TOL})"
            )

    return errors


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate an allocation.json file for schema correctness and invariants."
    )
    parser.add_argument(
        "--allocation",
        required=True,
        help="Path to the allocation.json file to validate",
    )
    args = parser.parse_args()

    allocation_path = Path(args.allocation)
    if not allocation_path.exists():
        print(f"ERROR: File not found: {allocation_path}", file=sys.stderr)
        return 2

    try:
        text = allocation_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: Cannot read file: {exc}", file=sys.stderr)
        return 2

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON: {exc}", file=sys.stderr)
        return 2

    if not isinstance(data, dict):
        print("ERROR: allocation.json must be a JSON object at top level", file=sys.stderr)
        return 1

    errors = validate(data)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("allocation valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
allocate_agents.py — Phase 0.7 budget-aware greedy agent allocator.

Reads layer_scores.json (produced by score_complexity.py) and outputs
allocation.json — the plan for how many analyzer agents at which model
go to each layer.

Spec: docs/superpowers/specs/2026-04-19-godlevelanalysis-dynamic.md §3 Phase 0.7
Plan: docs/superpowers/plans/2026-04-19-godlevelanalysis-dynamic.md Phase 1.4

Exit codes:
  0  success
  2  invalid args
  3  file I/O error
  4  budget too small for coverage floor
  5  fix reservation overflow even at minimum allocation
  6  invalid tier name or custom-tier fields missing
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Cost constants (env-overridable)
# ---------------------------------------------------------------------------

def _env_float(name: str, default: float) -> float:
    val = os.environ.get(name)
    if val is None:
        return default
    try:
        return float(val)
    except ValueError:
        return default


SONNET_COST_PER_AGENT: float  = _env_float("SONNET_COST_PER_AGENT", 0.80)
OPUS_COST_PER_AGENT: float    = _env_float("OPUS_COST_PER_AGENT",   4.00)
SONNET_FIX_COST: float        = _env_float("SONNET_FIX_COST",       0.40)
OPUS_REVISIT_PER_BUG: float   = _env_float("OPUS_REVISIT_PER_BUG",  1.50)
SONNET_REVISIT_BATCH: float   = _env_float("SONNET_REVISIT_BATCH",  2.00)
SONNET_REVISIT_PER_BUG: float = _env_float("SONNET_REVISIT_PER_BUG", 0.60)
REPORT_COST: float            = _env_float("REPORT_COST",           0.25)
CROSS_CUTTING_COST: float     = _env_float("CROSS_CUTTING_COST",    4.00)

# ---------------------------------------------------------------------------
# Tier preset table
# ---------------------------------------------------------------------------

TIER_PRESETS: dict[str, dict] = {
    "nano": {
        "budget_cap":   5.0,
        "quality_floor": "sonnet_only",
        "rounds":        1,
        "revisit_mode":  "batched_sonnet",
        "cross_cutting": False,
        "avg_bugs":      5,
    },
    "light": {
        "budget_cap":   10.0,
        "quality_floor": "sonnet_preferred",
        "rounds":        1,
        "revisit_mode":  "batched_sonnet",
        "cross_cutting": False,
        "avg_bugs":      10,
    },
    "standard": {
        "budget_cap":   20.0,
        "quality_floor": "mixed",
        "rounds":        1,
        "revisit_mode":  "batched_sonnet",
        "cross_cutting": False,
        "avg_bugs":      20,
    },
    "deep": {
        "budget_cap":   40.0,
        "quality_floor": "opus_preferred",
        "rounds":        2,
        "revisit_mode":  "sonnet_per_bug",
        "cross_cutting": False,
        "avg_bugs":      40,
    },
    "god": {
        "budget_cap":   100.0,
        "quality_floor": "opus_only",
        "rounds":        2,
        "revisit_mode":  "opus_per_bug",
        "cross_cutting": True,
        "avg_bugs":      80,
    },
}

VALID_QUALITY_FLOORS = {
    "sonnet_only",
    "sonnet_preferred",
    "mixed",
    "opus_preferred",
    "opus_only",
}

VALID_REVISIT_MODES = {
    "batched_sonnet",
    "sonnet_per_bug",
    "opus_per_bug",
}

CROSS_CUTTING_AXES = ["security", "wiring", "errors+races"]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _model_cost(model: str) -> float:
    return OPUS_COST_PER_AGENT if model == "opus" else SONNET_COST_PER_AGENT


def _compute_revisit_cost(revisit_mode: str, avg_bugs: int) -> float:
    if revisit_mode == "batched_sonnet":
        return SONNET_REVISIT_BATCH
    elif revisit_mode == "sonnet_per_bug":
        return avg_bugs * SONNET_REVISIT_PER_BUG
    elif revisit_mode == "opus_per_bug":
        return avg_bugs * OPUS_REVISIT_PER_BUG
    return SONNET_REVISIT_BATCH


def _floor_model(quality_floor: str) -> str:
    """Return the minimum model for the coverage floor pass."""
    if quality_floor == "opus_only":
        return "opus"
    return "sonnet"


def _can_upgrade_to_opus(quality_floor: str, complexity: float) -> bool:
    """Return True if quality_floor policy allows upgrading this layer to Opus."""
    if quality_floor == "sonnet_only":
        return False
    if quality_floor == "sonnet_preferred":
        return complexity > 75
    if quality_floor == "mixed":
        return complexity > 60
    if quality_floor == "opus_preferred":
        return complexity >= 50
    if quality_floor == "opus_only":
        return True  # already opus from floor
    return False


def _call_cluster_script(
    layer_name: str,
    repo_root: str,
    files: list[str],
    n_clusters: int,
    script_dir: str,
) -> list[list[str]]:
    """
    Call cluster_layer_files.py subprocess to split files into n_clusters.
    Returns list of file lists. Falls back to balanced split on any error.
    """
    payload = json.dumps({
        "layer_name": layer_name,
        "repo_root": repo_root,
        "files": files,
    })
    script = os.path.join(script_dir, "cluster_layer_files.py")
    if not os.path.exists(script):
        # Fallback: balanced split
        return _balanced_split(files, n_clusters)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as tmp:
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            [sys.executable, script,
             "--layer-files", payload,
             "--n-clusters", str(n_clusters),
             "--output", tmp_path],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return _balanced_split(files, n_clusters)

        with open(tmp_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        clusters = data.get("clusters", [])
        if len(clusters) < 1:
            return _balanced_split(files, n_clusters)
        return clusters
    except Exception:
        return _balanced_split(files, n_clusters)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _balanced_split(files: list[str], n: int) -> list[list[str]]:
    """Round-robin split of sorted files into n buckets."""
    sorted_files = sorted(files)
    buckets: list[list[str]] = [[] for _ in range(n)]
    for i, f in enumerate(sorted_files):
        buckets[i % n].append(f)
    return [sorted(b) for b in buckets if b]


# ---------------------------------------------------------------------------
# Core allocator
# ---------------------------------------------------------------------------

def allocate(
    layers_raw: list[dict],
    tier_name: str,
    budget_cap: float,
    quality_floor: str,
    rounds: int,
    revisit_mode: str,
    cross_cutting: bool,
    avg_bugs: int,
    force_models: dict[str, str],    # layer_name -> "sonnet"|"opus"
    exclude_layers: set[str],
    script_dir: str,
) -> dict:
    """
    Run the greedy allocation algorithm.
    Returns the full allocation dict or raises SystemExit with appropriate code.
    """

    # Determine repo_root for cluster calls (use first layer's repo_root if present,
    # else empty string so cluster script falls back to balanced split)
    repo_root = ""
    for layer in layers_raw:
        if "repo_root" in layer:
            repo_root = layer["repo_root"]
            break

    # Filter excluded layers
    active_layers = [
        l for l in layers_raw
        if l["name"] not in exclude_layers
    ]

    if not active_layers:
        print("error: no layers remain after applying --exclude-layer", file=sys.stderr)
        sys.exit(2)

    # -----------------------------------------------------------------------
    # Step 1 — Coverage floor
    # -----------------------------------------------------------------------
    floor_model = _floor_model(quality_floor)
    floor_cost_per = _model_cost(floor_model)
    floor_total = len(active_layers) * floor_cost_per

    # -----------------------------------------------------------------------
    # Step 2 — Abort check
    # -----------------------------------------------------------------------
    if floor_total > budget_cap:
        print(
            f"error: minimum ${floor_total:.2f} required for coverage floor at "
            f"{quality_floor}, got ${budget_cap:.2f}",
            file=sys.stderr,
        )
        sys.exit(4)

    # Build mutable state per layer
    # Each entry: {name, complexity, model, agents, files, file_slices, est_cost}
    state: list[dict] = []
    for layer in active_layers:
        score = float(layer.get("complexity_score", layer.get("complexity", 0)))
        files = layer.get("files_list", layer.get("files", []))
        if isinstance(files, int):
            files = []  # files field may be a count; convert to empty list
        state.append({
            "name": layer["name"],
            "complexity": score,
            "model": floor_model,
            "agents": 1,
            "files": files,
            "file_slices": None,
            "est_cost": floor_cost_per,
        })

    remaining = budget_cap - floor_total

    # -----------------------------------------------------------------------
    # Upgrade history for rollback  (list of ("upgrade"|"split"|"cross", index/info, cost_delta))
    # -----------------------------------------------------------------------
    history: list[tuple] = []

    # -----------------------------------------------------------------------
    # Step 3 — Model upgrade pass
    # -----------------------------------------------------------------------
    if quality_floor != "sonnet_only" and quality_floor != "opus_only":
        # Sort candidates: layers that are Sonnet and eligible for upgrade
        # We want to process highest complexity first
        while remaining > 0:
            # Find best candidate: Sonnet, complexity > threshold, policy allows
            best_idx = None
            best_complexity = -1.0
            for i, s in enumerate(state):
                if s["model"] == "sonnet" and _can_upgrade_to_opus(quality_floor, s["complexity"]):
                    if s["complexity"] > best_complexity:
                        best_complexity = s["complexity"]
                        best_idx = i
            if best_idx is None:
                break

            delta = OPUS_COST_PER_AGENT - SONNET_COST_PER_AGENT
            if delta > remaining:
                break  # can't afford upgrade

            state[best_idx]["model"] = "opus"
            state[best_idx]["est_cost"] = OPUS_COST_PER_AGENT * state[best_idx]["agents"]
            remaining -= delta
            history.append(("upgrade", best_idx, delta))

    # -----------------------------------------------------------------------
    # Step 4 — Split pass
    # -----------------------------------------------------------------------
    while remaining > 0:
        # Find Opus layer with score > 85 and only 1 agent
        best_idx = None
        best_complexity = -1.0
        for i, s in enumerate(state):
            if s["model"] == "opus" and s["agents"] == 1 and s["complexity"] > 85:
                if s["complexity"] > best_complexity:
                    best_complexity = s["complexity"]
                    best_idx = i
        if best_idx is None:
            break

        cost_add = OPUS_COST_PER_AGENT  # cost of 2nd agent
        if cost_add > remaining:
            break

        s = state[best_idx]
        s["agents"] = 2
        s["est_cost"] = OPUS_COST_PER_AGENT * 2
        # Compute file slices
        layer_files = s["files"] if isinstance(s["files"], list) else []
        if layer_files:
            s["file_slices"] = _call_cluster_script(
                s["name"], repo_root, layer_files, 2, script_dir
            )
        else:
            s["file_slices"] = [[], []]  # empty fallback

        remaining -= cost_add
        history.append(("split", best_idx, cost_add))

    # -----------------------------------------------------------------------
    # Step 5 — Cross-cutting pass
    # -----------------------------------------------------------------------
    cross_cutting_entries: list[dict] = []
    if cross_cutting:
        for axis in CROSS_CUTTING_AXES:
            if CROSS_CUTTING_COST > remaining:
                break
            cross_cutting_entries.append({
                "axis": axis,
                "model": "opus",
                "est_cost": CROSS_CUTTING_COST,
            })
            remaining -= CROSS_CUTTING_COST
            history.append(("cross", axis, CROSS_CUTTING_COST))

    # -----------------------------------------------------------------------
    # Step 6 — Fix reservation + rollback if needed
    # -----------------------------------------------------------------------
    # The rollback criterion: analysis_cost * rounds + fix_reservation must
    # fit within budget_cap.  revisit_cost and report_cost are additive on top
    # and may cause total_est_cost to exceed budget_cap (headroom can be < 0).
    fix_reservation = avg_bugs * SONNET_FIX_COST

    def _analysis_cost_now() -> float:
        """Sum of per-layer per-agent costs × rounds, plus cross-cutting costs."""
        layer_sum = sum(s["est_cost"] for s in state)  # est_cost already = unit_cost × agents
        cross_sum = sum(e["est_cost"] for e in cross_cutting_entries)
        return layer_sum * rounds + cross_sum

    def _rollback_check() -> float:
        """Cost that must fit within budget_cap for rollback decisions."""
        return _analysis_cost_now() + fix_reservation

    def _revisit_cost_now() -> float:
        return _compute_revisit_cost(revisit_mode, avg_bugs)

    # Check if analysis + fix_reservation fits; if not, roll back most recent items
    while history:
        if _rollback_check() <= budget_cap + 1e-9:
            break

        # Roll back most recent action
        action, target, cost_delta = history.pop()

        if action == "upgrade":
            # Revert opus → sonnet
            s = state[target]
            s["model"] = "sonnet"
            s["agents"] = 1
            s["file_slices"] = None
            s["est_cost"] = SONNET_COST_PER_AGENT
            remaining += cost_delta

        elif action == "split":
            # Revert 2-agent → 1-agent
            s = state[target]
            s["agents"] = 1
            s["file_slices"] = None
            s["est_cost"] = OPUS_COST_PER_AGENT
            remaining += cost_delta

        elif action == "cross":
            # Remove last cross-cutting entry
            if cross_cutting_entries:
                cross_cutting_entries.pop()
            remaining += cost_delta

    # Final check: even minimum allocation (coverage floor × rounds + fix) may not fit
    min_analysis = floor_total * rounds
    if min_analysis + fix_reservation > budget_cap + 1e-9:
        revisit_cost_val = _revisit_cost_now()
        print(
            f"error: fix reservation overflow — minimum "
            f"${min_analysis + fix_reservation:.2f} required "
            f"(coverage ${floor_total:.2f}×{rounds} + fixes ${fix_reservation:.2f}), "
            f"got budget ${budget_cap:.2f}",
            file=sys.stderr,
        )
        sys.exit(5)

    # -----------------------------------------------------------------------
    # Apply force-model overrides LAST (after algorithm, may break budget)
    # -----------------------------------------------------------------------
    for layer_name_override, model_override in force_models.items():
        for s in state:
            if s["name"] == layer_name_override:
                old_model = s["model"]
                s["model"] = model_override
                s["est_cost"] = _model_cost(model_override) * s["agents"]
                # If downgrading to sonnet, clear file_slices if 1 agent
                if model_override == "sonnet" and s["agents"] == 1:
                    s["file_slices"] = None

    # -----------------------------------------------------------------------
    # Step 7 — Compute final cost breakdown
    # -----------------------------------------------------------------------
    analysis_cost = sum(s["est_cost"] for s in state) * rounds + sum(
        e["est_cost"] for e in cross_cutting_entries
    )
    revisit_cost = _compute_revisit_cost(revisit_mode, avg_bugs)
    total_est_cost = analysis_cost + fix_reservation + revisit_cost + REPORT_COST
    headroom = budget_cap - total_est_cost

    # -----------------------------------------------------------------------
    # Build output layers list
    # -----------------------------------------------------------------------
    out_layers = []
    for s in state:
        entry: dict = {
            "name": s["name"],
            "complexity": s["complexity"],
            "model": s["model"],
            "agents": s["agents"],
            "file_slices": s["file_slices"],
            "est_cost": round(s["est_cost"], 10),  # base per-layer cost (not × rounds)
        }
        out_layers.append(entry)

    return {
        "tier": tier_name,
        "budget_cap": budget_cap,
        "quality_floor": quality_floor,
        "rounds": rounds,
        "revisit_mode": revisit_mode,
        "cross_cutting_enabled": cross_cutting,
        "layers": out_layers,
        "cross_cutting": cross_cutting_entries,
        "analysis_cost": round(analysis_cost, 10),
        "fix_reservation": round(fix_reservation, 10),
        "revisit_cost": round(revisit_cost, 10),
        "report_cost": round(REPORT_COST, 10),
        "total_est_cost": round(total_est_cost, 10),
        "headroom": round(headroom, 10),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Budget-aware greedy agent allocator for godlevelanalysis.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--layer-scores", required=True, metavar="PATH",
        help="Path to layer_scores.json (output of score_complexity.py).",
    )
    parser.add_argument(
        "--tier", required=True,
        choices=["nano", "light", "standard", "deep", "god", "custom"],
        metavar="TIER",
        help="Tier preset: nano|light|standard|deep|god|custom.",
    )
    parser.add_argument(
        "--budget", type=float, default=None, metavar="FLOAT",
        help="Override tier budget cap (USD).",
    )
    parser.add_argument(
        "--output", required=True, metavar="PATH",
        help="Output path for allocation.json.",
    )
    parser.add_argument(
        "--force-model", action="append", default=[], metavar="LAYER:MODEL",
        dest="force_model",
        help="Override model for a layer. Format: 'layer_name:sonnet' or 'layer_name:opus'. Repeatable.",
    )
    parser.add_argument(
        "--exclude-layer", action="append", default=[], metavar="NAME",
        dest="exclude_layer",
        help="Drop layer from allocation. Repeatable.",
    )
    # Custom tier options
    parser.add_argument(
        "--custom-quality-floor",
        choices=list(VALID_QUALITY_FLOORS),
        default=None,
        dest="custom_quality_floor",
        metavar="FLOOR",
        help="Quality floor for custom tier.",
    )
    parser.add_argument(
        "--custom-rounds", type=int, default=None, dest="custom_rounds",
        metavar="INT",
        help="Number of rounds for custom tier.",
    )
    parser.add_argument(
        "--custom-revisit",
        choices=list(VALID_REVISIT_MODES),
        default=None,
        dest="custom_revisit",
        metavar="MODE",
        help="Revisit mode for custom tier.",
    )
    parser.add_argument(
        "--custom-cross-cutting",
        choices=["true", "false"],
        default=None,
        dest="custom_cross_cutting",
        metavar="BOOL",
        help="Enable cross-cutting agents for custom tier.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    # -----------------------------------------------------------------------
    # Resolve tier configuration
    # -----------------------------------------------------------------------
    tier_name = args.tier

    if tier_name == "custom":
        # All custom fields required
        missing_custom = []
        if args.budget is None:
            missing_custom.append("--budget")
        if args.custom_quality_floor is None:
            missing_custom.append("--custom-quality-floor")
        if args.custom_rounds is None:
            missing_custom.append("--custom-rounds")
        if args.custom_revisit is None:
            missing_custom.append("--custom-revisit")
        if args.custom_cross_cutting is None:
            missing_custom.append("--custom-cross-cutting")
        if missing_custom:
            print(
                f"error: tier=custom requires: {', '.join(missing_custom)}",
                file=sys.stderr,
            )
            return 6

        budget_cap = args.budget
        quality_floor = args.custom_quality_floor
        rounds = args.custom_rounds
        revisit_mode = args.custom_revisit
        cross_cutting = args.custom_cross_cutting == "true"
        avg_bugs = 20  # custom tier historical default
    else:
        preset = TIER_PRESETS[tier_name]
        budget_cap = args.budget if args.budget is not None else preset["budget_cap"]
        quality_floor = preset["quality_floor"]
        rounds = preset["rounds"]
        revisit_mode = preset["revisit_mode"]
        cross_cutting = preset["cross_cutting"]
        avg_bugs = preset["avg_bugs"]

    # Validate rounds
    if rounds < 1:
        print(f"error: rounds must be >= 1, got {rounds}", file=sys.stderr)
        return 2

    # -----------------------------------------------------------------------
    # Parse force-model overrides
    # -----------------------------------------------------------------------
    force_models: dict[str, str] = {}
    for fm in args.force_model:
        if ":" not in fm:
            print(
                f"error: --force-model '{fm}' must have format 'layer_name:model'",
                file=sys.stderr,
            )
            return 2
        # Split only on LAST colon to handle layer names with colons
        colon_idx = fm.rfind(":")
        layer_nm = fm[:colon_idx]
        model_nm = fm[colon_idx + 1:]
        if model_nm not in ("sonnet", "opus"):
            print(
                f"error: --force-model model must be 'sonnet' or 'opus', got '{model_nm}'",
                file=sys.stderr,
            )
            return 2
        force_models[layer_nm] = model_nm

    exclude_layers = set(args.exclude_layer)

    # -----------------------------------------------------------------------
    # Load layer_scores.json
    # -----------------------------------------------------------------------
    try:
        with open(args.layer_scores, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except FileNotFoundError:
        print(f"error: layer_scores file not found: {args.layer_scores}", file=sys.stderr)
        return 3
    except OSError as exc:
        print(f"error: cannot read layer_scores: {exc}", file=sys.stderr)
        return 3
    except json.JSONDecodeError as exc:
        print(f"error: layer_scores is not valid JSON: {exc}", file=sys.stderr)
        return 3

    # Support both top-level list and {"layers": [...]} wrapper
    if isinstance(raw, list):
        layers_raw = raw
    elif isinstance(raw, dict) and "layers" in raw:
        layers_raw = raw["layers"]
    else:
        print(
            "error: layer_scores must be a JSON array or object with 'layers' key",
            file=sys.stderr,
        )
        return 3

    if not isinstance(layers_raw, list):
        print("error: 'layers' in layer_scores must be a JSON array", file=sys.stderr)
        return 3

    # -----------------------------------------------------------------------
    # Script directory (for subprocess calls)
    # -----------------------------------------------------------------------
    script_dir = str(Path(__file__).parent)

    # -----------------------------------------------------------------------
    # Run allocator
    # -----------------------------------------------------------------------
    result = allocate(
        layers_raw=layers_raw,
        tier_name=tier_name,
        budget_cap=budget_cap,
        quality_floor=quality_floor,
        rounds=rounds,
        revisit_mode=revisit_mode,
        cross_cutting=cross_cutting,
        avg_bugs=avg_bugs,
        force_models=force_models,
        exclude_layers=exclude_layers,
        script_dir=script_dir,
    )

    # -----------------------------------------------------------------------
    # Write output
    # -----------------------------------------------------------------------
    output_path = Path(args.output)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, sort_keys=False)
            fh.write("\n")
    except OSError as exc:
        print(f"error: cannot write output: {exc}", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Pre-run cost estimator for godlevelanalysis v2 (dynamic allocator).

Delegates to the allocator pipeline: prescan → score → allocate. Reports the
allocator's total_est_cost as the cost estimate, plus a wall-time band derived
from agent count + rounds. Falls back to a coarse tier-default estimate only
if allocator cannot produce a plan (e.g., pre-flight context with no repo tree).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

# Tier defaults used only when allocator can't run (fallback estimate).
TIER_DEFAULT_BUDGET = {
    "nano":     5.0,
    "light":    10.0,
    "standard": 20.0,
    "deep":     40.0,
    "god":      100.0,
}


@dataclass
class EstimateResult:
    low_usd: float
    high_usd: float
    wall_time_min_low: int
    wall_time_min_high: int
    source: str  # "allocator" or "tier_default"
    allocation_summary: dict | None = None

    def as_json(self) -> str:
        return json.dumps({
            "low_usd": round(self.low_usd, 2),
            "high_usd": round(self.high_usd, 2),
            "wall_time_min_low": self.wall_time_min_low,
            "wall_time_min_high": self.wall_time_min_high,
            "source": self.source,
            "allocation_summary": self.allocation_summary,
        }, indent=2)


def estimate_via_allocator(repo_root: str, scope: str, tier: str, budget_override: float | None) -> EstimateResult:
    """Run prescan → score → allocate on the repo and return the allocator's estimate."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        lc_path = tmp / "layer_candidates.json"
        ls_h_path = tmp / "layer_scores_heuristic.json"
        ls_path = tmp / "layer_scores.json"
        alloc_path = tmp / "allocation.json"

        # Phase 0.5
        subprocess.run([
            "bash", str(SCRIPT_DIR / "prescan_structure.sh"),
            f"--repo-root={repo_root}",
            f"--scope={scope}",
            f"--output={lc_path}",
        ], check=True, capture_output=True)

        # Phase 0.6 heuristic (skip Haiku refinement in estimator — it runs in real invocation)
        subprocess.run([
            sys.executable, str(SCRIPT_DIR / "score_complexity.py"),
            "--layer-candidates", str(lc_path),
            "--output", str(ls_h_path),
        ], check=True, capture_output=True)

        # For estimator purposes, use heuristic scores directly (avoid Haiku cost for estimate).
        ls_h_path.replace(ls_path)

        # Phase 0.7
        alloc_args = [
            sys.executable, str(SCRIPT_DIR / "allocate_agents.py"),
            "--layer-scores", str(ls_path),
            "--tier", tier,
            "--output", str(alloc_path),
        ]
        if budget_override is not None:
            alloc_args.extend(["--budget", str(budget_override)])

        result = subprocess.run(alloc_args, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"allocator failed (exit {result.returncode}): {result.stderr}")

        with open(alloc_path) as f:
            alloc = json.load(f)

    total = alloc["total_est_cost"]
    # ±30% band around allocator estimate (allocator constants are approximations).
    low = total * 0.7
    high = total * 1.3

    # Wall-time: sum of agent counts × 1.5 min per wave × rounds + overhead.
    total_agents = sum(layer["agents"] for layer in alloc["layers"])
    total_agents += len(alloc.get("cross_cutting", []))
    rounds = alloc["rounds"]
    wall_low = int(5 + total_agents * 1.0 * rounds)
    wall_high = int(wall_low * 1.8)

    summary = {
        "tier": alloc["tier"],
        "budget_cap": alloc["budget_cap"],
        "layers": len(alloc["layers"]),
        "total_agents": total_agents,
        "rounds": rounds,
        "total_est_cost": total,
    }

    return EstimateResult(low, high, wall_low, wall_high, "allocator", summary)


def estimate_tier_default(tier: str) -> EstimateResult:
    """Fallback estimate when allocator cannot run — use tier budget cap as point estimate."""
    budget = TIER_DEFAULT_BUDGET.get(tier)
    if budget is None:
        raise SystemExit(f"Unknown tier: {tier}")
    low = budget * 0.5
    high = budget * 1.1
    wall_low = {"nano": 5, "light": 8, "standard": 15, "deep": 25, "god": 45}[tier]
    wall_high = wall_low * 2
    return EstimateResult(low, high, wall_low, wall_high, "tier_default", None)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", required=True, choices=["nano", "light", "standard", "deep", "god", "custom"])
    parser.add_argument("--repo-root", default=None, help="repo root for allocator-based estimate")
    parser.add_argument("--scope", default=None, help="scope path for allocator-based estimate (defaults to --repo-root)")
    parser.add_argument("--budget", type=float, default=None, help="override tier budget cap")
    parser.add_argument("--lang-json", default=None, help="legacy — unused in v2, kept for backwards compat")
    args = parser.parse_args()

    # If repo-root given, use allocator. Otherwise fall back to tier default.
    if args.repo_root:
        scope = args.scope or args.repo_root
        try:
            result = estimate_via_allocator(args.repo_root, scope, args.tier, args.budget)
        except Exception as e:
            print(f"[warn] allocator-based estimate failed: {e}", file=sys.stderr)
            print("[warn] falling back to tier default", file=sys.stderr)
            if args.tier == "custom":
                raise SystemExit("custom tier requires allocator-based estimate (--repo-root needed)")
            result = estimate_tier_default(args.tier)
    else:
        if args.tier == "custom":
            raise SystemExit("custom tier requires --repo-root for allocator-based estimate")
        result = estimate_tier_default(args.tier)

    print(result.as_json())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

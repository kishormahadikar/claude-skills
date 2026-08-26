#!/usr/bin/env python3
"""Read .godlevel/checkpoint.json and determine resume action.

Given a repo root, outputs JSON telling the orchestrator:
- whether a checkpoint exists
- what phase it's in
- what the last successful phase was
- whether applied.json has bugs already fixed (so orchestrator can skip them)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PHASE_ORDER = [
    "initialized",
    "round1-analysis",
    "round1-revisit",
    "round1-fix",
    "round1-review",
    "round1-complete",
    "round2-analysis",
    "round2-revisit",
    "round2-fix",
    "round2-review",
    "round2-complete",
    "adversarial",
    "sludge-detect",
    "test-run",
    "report",
    "awaiting-approval",
    "complete",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    args = parser.parse_args()

    state_dir = Path(args.repo_root) / ".godlevel"
    ckpt = state_dir / "checkpoint.json"

    if not ckpt.exists():
        print(json.dumps({"checkpoint_exists": False, "resume": False}, indent=2))
        return 0

    data = json.loads(ckpt.read_text())
    phase = data.get("phase", "initialized")

    try:
        idx = PHASE_ORDER.index(phase)
        next_phase = PHASE_ORDER[idx + 1] if idx + 1 < len(PHASE_ORDER) else "complete"
    except ValueError:
        next_phase = "initialized"

    applied_path = state_dir / "applied.json"
    applied: dict = {}
    if applied_path.exists():
        try:
            applied = json.loads(applied_path.read_text())
        except json.JSONDecodeError:
            applied = {}
    already_fixed = [h for h, v in applied.items() if v.get("status") == "fixed"]

    print(json.dumps({
        "checkpoint_exists": True,
        "resume": True,
        "current_phase": phase,
        "next_phase": next_phase,
        "run_id": data.get("run_id"),
        "tier": data.get("tier"),
        "scope": data.get("scope"),
        "config": data.get("config"),
        "checkpoint_commit_sha": data.get("checkpoint_commit_sha"),
        "running_cost_usd": data.get("running_cost_usd", 0.0),
        "already_fixed_bug_hashes": already_fixed,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

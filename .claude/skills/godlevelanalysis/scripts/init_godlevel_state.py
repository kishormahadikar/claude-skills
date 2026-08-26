#!/usr/bin/env python3
"""Initialise .godlevel/ state skeleton and append .gitignore rules.

Called once at skill run start, after checkpoint commit has been recorded.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


GITIGNORE_MARKER = "# godlevelanalysis — run state"


def ensure_gitignore(repo_root: Path, template_path: Path) -> bool:
    """Append gitignore rules if not already present. Returns True if appended."""
    gi = repo_root / ".gitignore"
    if gi.exists():
        existing = gi.read_text()
        if GITIGNORE_MARKER in existing:
            return False
        suffix = "\n" if not existing.endswith("\n") else ""
        addition = suffix + template_path.read_text()
        with gi.open("a") as f:
            f.write(addition)
        return True
    # No .gitignore at all — create one with just our template
    gi.write_text(template_path.read_text())
    return True


def init_state_dir(repo_root: Path, run_id: str, tier: str, scope: str,
                   config: dict, checkpoint_sha: str, lang_info: dict) -> Path:
    state = repo_root / ".godlevel"
    for sub in ("findings", "sludge", "pending-approval", "simulation", "logs"):
        (state / sub).mkdir(parents=True, exist_ok=True)

    checkpoint = {
        "run_id": run_id,
        "tier": tier,
        "scope": scope,
        "config": config,
        "checkpoint_commit_sha": checkpoint_sha,
        "phase": "initialized",
        "phase_started_at": datetime.now(timezone.utc).isoformat(),
        "phase_completed_at": None,
        "repo_lang": lang_info.get("languages", []),
        "static_tools_detected": lang_info.get("static_tools_available", []),
        "running_cost_usd": 0.0,
    }
    (state / "checkpoint.json").write_text(json.dumps(checkpoint, indent=2))
    (state / "applied.json").write_text("{}")
    return state


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--tier", required=True)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--config-json", required=True, help="JSON string of tier config dict")
    parser.add_argument("--checkpoint-sha", required=True)
    parser.add_argument("--lang-json-path", required=True)
    parser.add_argument("--template-dir", required=True, help="skill templates/ dir")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    template_dir = Path(args.template_dir).resolve()
    gi_template = template_dir / "gitignore_append.txt"
    if not gi_template.exists():
        print(f"ERROR: template missing: {gi_template}", file=sys.stderr)
        return 2

    lang_info = json.loads(Path(args.lang_json_path).read_text())
    config = json.loads(args.config_json)

    appended = ensure_gitignore(repo_root, gi_template)
    state_dir = init_state_dir(repo_root, args.run_id, args.tier, args.scope, config,
                               args.checkpoint_sha, lang_info)

    print(json.dumps({
        "state_dir": str(state_dir),
        "gitignore_appended": appended,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

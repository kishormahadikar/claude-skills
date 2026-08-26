#!/usr/bin/env python3
"""
Cross-Run Memory Loader

Loads failure patterns, strategy weights, and correlation hints from memory.
Scoped by project path.

Usage:
  python load_memory.py --type failure-patterns --project-root . --max 20
  python load_memory.py --type success-strategies --project-root .
  python load_memory.py --type correlation-matrix --project-root .
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


MEMORY_DIR = Path(__file__).parent.parent / "memory"


def normalize_project_path(path: str) -> str:
    """Normalize project path for comparison."""
    return str(Path(path).resolve())


def load_failure_patterns(project_root: str, max_count: int = 20) -> List[Dict[str, Any]]:
    """
    Load failure patterns scoped to this project.

    Returns:
        List of failure patterns, sorted by occurrence_count
    """
    patterns_file = MEMORY_DIR / "failure-patterns.json"

    if not patterns_file.exists():
        return []

    with open(patterns_file) as f:
        data = json.load(f)

    normalized_root = normalize_project_path(project_root)

    # Filter by project path
    project_patterns = [
        p for p in data.get('patterns', [])
        if normalize_project_path(p.get('project_path', '')) == normalized_root
    ]

    # Sort by occurrence count (most common first)
    project_patterns.sort(key=lambda p: p.get('occurrence_count', 0), reverse=True)

    # Return top N
    return project_patterns[:max_count]


def load_success_strategies(project_root: str) -> Dict[str, Any]:
    """
    Load strategy success weights scoped to this project.

    Returns:
        Dict mapping strategy names to weights
    """
    strategies_file = MEMORY_DIR / "success-strategies.json"

    if not strategies_file.exists():
        # Return default weights
        return {
            "split_by_file": 0.5,
            "split_by_function": 0.5,
            "split_by_data_flow": 0.5,
            "split_by_component": 0.5
        }

    with open(strategies_file) as f:
        data = json.load(f)

    normalized_root = normalize_project_path(project_root)

    # Find project-specific strategies
    for project_entry in data.get('projects', []):
        if normalize_project_path(project_entry.get('project_path', '')) == normalized_root:
            return project_entry.get('strategies', {})

    # Return default weights if no project-specific data
    return {
        "split_by_file": 0.5,
        "split_by_function": 0.5,
        "split_by_data_flow": 0.5,
        "split_by_component": 0.5
    }


def load_correlation_matrix(project_root: str) -> List[Dict[str, Any]]:
    """
    Load correlation-based granularity hints.

    Returns:
        List of recommendations (merge or keep_separate)
    """
    matrix_file = MEMORY_DIR / "correlation-matrix.json"

    if not matrix_file.exists():
        return []

    with open(matrix_file) as f:
        data = json.load(f)

    normalized_root = normalize_project_path(project_root)

    # Filter by project
    hints = [
        h for h in data.get('hints', [])
        if normalize_project_path(h.get('project_path', '')) == normalized_root
    ]

    return hints


def main():
    parser = argparse.ArgumentParser(description="Load cross-run memory")
    parser.add_argument("--type", required=True,
                        choices=["failure-patterns", "success-strategies", "correlation-matrix"])
    parser.add_argument("--project-root", default=".",
                        help="Project root directory")
    parser.add_argument("--max", type=int, default=20,
                        help="Max patterns to load (for failure-patterns)")

    args = parser.parse_args()

    try:
        if args.type == "failure-patterns":
            patterns = load_failure_patterns(args.project_root, args.max)
            output = {"patterns": patterns, "count": len(patterns)}

        elif args.type == "success-strategies":
            strategies = load_success_strategies(args.project_root)
            output = {"strategies": strategies}

        elif args.type == "correlation-matrix":
            hints = load_correlation_matrix(args.project_root)
            output = {"hints": hints, "count": len(hints)}

        # Print JSON to stdout
        print(json.dumps(output, indent=2))

        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

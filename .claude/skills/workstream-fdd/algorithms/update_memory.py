#!/usr/bin/env python3
"""
Cross-Run Memory Updater

Updates failure patterns, strategy weights, and correlation hints.
Scoped by project path with 90-day expiry for patterns.

Usage:
  python update_memory.py \\
    --type failure-patterns \\
    --new-patterns .fdd/failure-patterns-this-run/*.json \\
    --existing memory/failure-patterns.json \\
    --project-root . \\
    --output memory/failure-patterns.json

  python update_memory.py \\
    --type success-strategies \\
    --translation-results .fdd/translation-results.json \\
    --test-results .fdd/test-results.json \\
    --existing memory/success-strategies.json \\
    --project-root . \\
    --output memory/success-strategies.json
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Any
import glob


def normalize_project_path(path: str) -> str:
    """Normalize project path for comparison."""
    return str(Path(path).resolve())


def update_failure_patterns(
    new_patterns_glob: str,
    existing_file: str,
    project_root: str,
    output_file: str
) -> int:
    """Update failure patterns memory."""
    # Load existing
    if Path(existing_file).exists():
        with open(existing_file) as f:
            data = json.load(f)
        patterns = data.get('patterns', [])
    else:
        patterns = []

    # Load new patterns
    new_pattern_files = glob.glob(new_patterns_glob)
    for pattern_file in new_pattern_files:
        with open(pattern_file) as f:
            new_pattern = json.load(f)

        # Add project path and timestamp
        new_pattern['project_path'] = normalize_project_path(project_root)
        new_pattern['last_seen'] = datetime.now(timezone.utc).isoformat()

        # Check if pattern already exists (by AST pattern similarity)
        existing_match = None
        for existing in patterns:
            if (existing.get('ast_pattern') == new_pattern.get('ast_pattern') and
                existing.get('project_path') == new_pattern.get('project_path')):
                existing_match = existing
                break

        if existing_match:
            # Increment occurrence count
            existing_match['occurrence_count'] = existing_match.get('occurrence_count', 1) + 1
            existing_match['last_seen'] = new_pattern['last_seen']
        else:
            # Add new pattern
            new_pattern['occurrence_count'] = 1
            new_pattern['id'] = f"fp-{len(patterns)+1:03d}"
            patterns.append(new_pattern)

    # Prune old patterns (>90 days)
    cutoff_date = datetime.now(timezone.utc).timestamp() - (90 * 24 * 60 * 60)
    patterns = [
        p for p in patterns
        if datetime.fromisoformat(p.get('last_seen', '2020-01-01T00:00:00+00:00')).timestamp() > cutoff_date
    ]

    # Sort by occurrence count
    patterns.sort(key=lambda p: p.get('occurrence_count', 0), reverse=True)

    # Cap at 100 patterns total
    patterns = patterns[:100]

    # Write output
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_data = {
        "version": 1,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "patterns": patterns
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"Updated failure patterns: {len(patterns)} total")
    return len(patterns)


def update_success_strategies(
    translation_results_file: str,
    test_results_file: str,
    existing_file: str,
    project_root: str,
    output_file: str
) -> int:
    """Update strategy weights using ACO pheromone update."""
    # Load results
    with open(translation_results_file) as f:
        translation = json.load(f)

    with open(test_results_file) as f:
        test_data = json.load(f)

    # Load existing weights
    if Path(existing_file).exists():
        with open(existing_file) as f:
            data = json.load(f)
        projects = data.get('projects', [])
    else:
        projects = []

    normalized_root = normalize_project_path(project_root)

    # Find or create project entry
    project_entry = None
    for entry in projects:
        if normalize_project_path(entry.get('project_path', '')) == normalized_root:
            project_entry = entry
            break

    if not project_entry:
        project_entry = {
            "project_path": normalized_root,
            "strategies": {}
        }
        projects.append(project_entry)

    # Get strategies used and their success rates
    strategies_used = translation.get('strategies_used', {})
    test_results = {r['unit_id']: r['passed'] for r in test_data.get('results', [])}

    # Update weights
    for strategy_name, unit_count in strategies_used.items():
        # Calculate success rate for this strategy
        # (simplified - would need to track which units used which strategy)
        success_rate = test_data.get('pass_rate', 0.5)

        # Get current weight
        current_weight = project_entry['strategies'].get(strategy_name, 0.5)

        # ACO pheromone update
        if success_rate > 0.8:
            new_weight = min(1.0, current_weight + 0.1)  # Reinforce
        elif success_rate < 0.5:
            new_weight = max(0.1, current_weight * 0.85)  # Evaporate
        else:
            new_weight = current_weight  # Maintain

        project_entry['strategies'][strategy_name] = round(new_weight, 3)

    # Normalize weights
    total_weight = sum(project_entry['strategies'].values())
    if total_weight > 0:
        project_entry['strategies'] = {
            k: round(v / total_weight, 3)
            for k, v in project_entry['strategies'].items()
        }

    # Write output
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_data = {
        "version": 1,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "projects": projects
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"Updated strategy weights for {len(project_entry['strategies'])} strategies")
    return len(project_entry['strategies'])


def update_correlation_matrix(
    correlation_analysis_file: str,
    existing_file: str,
    project_root: str,
    output_file: str
) -> int:
    """Update correlation hints from Hebbian learning."""
    # Load analysis
    with open(correlation_analysis_file) as f:
        analysis = json.load(f)

    # Load existing hints
    if Path(existing_file).exists():
        with open(existing_file) as f:
            data = json.load(f)
        hints = data.get('hints', [])
    else:
        hints = []

    normalized_root = normalize_project_path(project_root)

    # Add new recommendations
    for rec in analysis.get('recommendations', []):
        # Add project path
        rec['project_path'] = normalized_root
        rec['last_updated'] = datetime.now(timezone.utc).isoformat()

        # Check if hint already exists
        existing = None
        for hint in hints:
            if (set(hint.get('units', [])) == set(rec.get('units', [])) and
                hint.get('project_path') == rec.get('project_path')):
                existing = hint
                break

        if existing:
            # Update existing
            existing.update(rec)
        else:
            # Add new
            hints.append(rec)

    # Write output
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_data = {
        "version": 1,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "hints": hints
    }

    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"Updated correlation hints: {len(hints)} total")
    return len(hints)


def main():
    parser = argparse.ArgumentParser(description="Update cross-run memory")
    parser.add_argument("--type", required=True,
                        choices=["failure-patterns", "success-strategies", "correlation-matrix"])
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--existing", required=True, help="Existing memory file")
    parser.add_argument("--output", required=True, help="Output memory file")

    # Type-specific args
    parser.add_argument("--new-patterns", help="Glob for new pattern files (failure-patterns)")
    parser.add_argument("--translation-results", help="Translation results JSON (success-strategies)")
    parser.add_argument("--test-results", help="Test results JSON (success-strategies)")
    parser.add_argument("--analysis", help="Correlation analysis JSON (correlation-matrix)")

    args = parser.parse_args()

    try:
        if args.type == "failure-patterns":
            if not args.new_patterns:
                print("ERROR: --new-patterns required for failure-patterns", file=sys.stderr)
                return 1
            count = update_failure_patterns(
                args.new_patterns,
                args.existing,
                args.project_root,
                args.output
            )

        elif args.type == "success-strategies":
            if not args.translation_results or not args.test_results:
                print("ERROR: --translation-results and --test-results required", file=sys.stderr)
                return 1
            count = update_success_strategies(
                args.translation_results,
                args.test_results,
                args.existing,
                args.project_root,
                args.output
            )

        elif args.type == "correlation-matrix":
            if not args.analysis:
                print("ERROR: --analysis required for correlation-matrix", file=sys.stderr)
                return 1
            count = update_correlation_matrix(
                args.analysis,
                args.existing,
                args.project_root,
                args.output
            )

        print(f"Memory updated successfully: {count} entries")
        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Genetic Decomposition Strategy Evaluator

Evaluates fitness of decomposition strategies using multi-objective scoring.

Fitness = coverage * 0.4 + parallelism * 0.3 + complexity_score * 0.3

Usage:
  python genetic-decomposer.py \\
    --strategy strategy.json \\
    --dependency-graph graph.json \\
    --output fitness.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


def estimate_test_coverage(strategy: Dict) -> float:
    """
    Estimate how testable units are.

    Higher score when:
    - Units are independent
    - Units have clear inputs/outputs
    - Units are not too large
    """
    units = strategy.get('units', [])
    if not units:
        return 0.0

    testable_count = 0
    for unit in units:
        # Independent units are easier to test
        dep_count = len(unit.get('dependencies', []))
        if dep_count == 0:
            testable_score = 1.0
        elif dep_count <= 2:
            testable_score = 0.8
        elif dep_count <= 5:
            testable_score = 0.5
        else:
            testable_score = 0.3

        # Moderate complexity is ideal (not too small, not too large)
        complexity = unit.get('estimated_complexity', 10)
        if 10 <= complexity <= 50:
            complexity_score = 1.0
        elif complexity < 10:
            complexity_score = 0.6  # Too small, might be over-split
        elif complexity <= 100:
            complexity_score = 0.7
        else:
            complexity_score = 0.4  # Too large, hard to test

        testable_count += (testable_score + complexity_score) / 2

    return testable_count / len(units)


def count_independent_units(strategy: Dict, dependency_graph: Dict) -> float:
    """
    Count how many units can be built in parallel.

    Returns: Ratio of independent units to total units
    """
    units = strategy.get('units', [])
    if not units:
        return 0.0

    # Build dependency matrix
    unit_ids = [u['id'] for u in units]
    dependencies = {u['id']: set(u.get('dependencies', [])) for u in units}

    # Count units at each depth level
    depth_levels = defaultdict(list)

    def get_depth(unit_id: str, visited: set = None) -> int:
        if visited is None:
            visited = set()

        if unit_id in visited:
            return 0  # Cycle detected, treat as depth 0

        visited.add(unit_id)

        deps = dependencies.get(unit_id, set())
        if not deps:
            return 0

        return 1 + max((get_depth(dep, visited.copy()) for dep in deps if dep in unit_ids), default=0)

    for unit in units:
        depth = get_depth(unit['id'])
        depth_levels[depth].append(unit['id'])

    # Parallelism = average units per depth level
    if not depth_levels:
        return 0.0

    avg_parallel = sum(len(units_at_depth) for units_at_depth in depth_levels.values()) / len(depth_levels)
    max_parallel = len(units)

    return avg_parallel / max_parallel


def compute_complexity_score(strategy: Dict) -> float:
    """
    Score complexity distribution.

    Ideal: Units are moderate complexity (10-50)
    Penalty: Units too small (<5) or too large (>100)
    """
    units = strategy.get('units', [])
    if not units:
        return 0.0

    ideal_count = 0
    for unit in units:
        complexity = unit.get('estimated_complexity', 10)

        if 10 <= complexity <= 50:
            ideal_count += 1.0
        elif 5 <= complexity < 10:
            ideal_count += 0.7
        elif 50 < complexity <= 100:
            ideal_count += 0.6
        elif complexity < 5:
            ideal_count += 0.3  # Too granular
        else:
            ideal_count += 0.2  # Too large

    return ideal_count / len(units)


def evaluate_fitness(strategy: Dict, dependency_graph: Dict) -> Dict[str, Any]:
    """
    Compute multi-objective fitness score.

    Returns:
        Dict with fitness score and breakdown
    """
    coverage = estimate_test_coverage(strategy)
    parallelism = count_independent_units(strategy, dependency_graph)
    complexity = compute_complexity_score(strategy)

    # Weighted fitness
    fitness = (
        coverage * 0.4 +
        parallelism * 0.3 +
        complexity * 0.3
    )

    return {
        "strategy_id": strategy.get('strategy_id', 'unknown'),
        "fitness": round(fitness, 3),
        "breakdown": {
            "test_coverage": round(coverage, 3),
            "parallelism": round(parallelism, 3),
            "complexity_score": round(complexity, 3)
        },
        "units_count": len(strategy.get('units', [])),
        "recommendation": get_recommendation(fitness)
    }


def get_recommendation(fitness: float) -> str:
    """Get human-readable recommendation based on fitness."""
    if fitness >= 0.8:
        return "Excellent - high fitness across all dimensions"
    elif fitness >= 0.6:
        return "Good - solid balance of coverage, parallelism, and complexity"
    elif fitness >= 0.4:
        return "Fair - some tradeoffs present"
    else:
        return "Poor - significant issues with decomposition"


def main():
    parser = argparse.ArgumentParser(description="Evaluate decomposition strategy fitness")
    parser.add_argument("--strategy", required=True, help="Strategy JSON file")
    parser.add_argument("--dependency-graph", required=True, help="Dependency graph JSON")
    parser.add_argument("--output", required=True, help="Output fitness JSON")

    args = parser.parse_args()

    try:
        # Load inputs
        with open(args.strategy) as f:
            strategy = json.load(f)

        with open(args.dependency_graph) as f:
            graph = json.load(f)

        # Evaluate fitness
        fitness_result = evaluate_fitness(strategy, graph)

        # Write output
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(fitness_result, f, indent=2)

        print(f"Strategy: {fitness_result['strategy_id']}")
        print(f"Fitness: {fitness_result['fitness']:.3f}")
        print(f"  Coverage: {fitness_result['breakdown']['test_coverage']:.3f}")
        print(f"  Parallelism: {fitness_result['breakdown']['parallelism']:.3f}")
        print(f"  Complexity: {fitness_result['breakdown']['complexity_score']:.3f}")

        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

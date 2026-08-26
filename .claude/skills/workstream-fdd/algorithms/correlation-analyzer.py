#!/usr/bin/env python3
"""
Correlation Analyzer (Hebbian Learning)

Analyzes test result correlations to recommend unit granularity adjustments.

"Units that test together, stay together" - Hebbian learning principle

High positive correlation (>0.9): Units always pass/fail together → merge
High negative correlation (<-0.7): Units anti-correlated → keep separate

Usage:
  python correlation-analyzer.py \\
    --test-results test-results.json \\
    --units units.json \\
    --output correlation-analysis.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Any
from collections import defaultdict
import math


def compute_correlation(results_a: List[bool], results_b: List[bool]) -> float:
    """
    Compute Pearson correlation between two test result sequences.

    Args:
        results_a: List of test outcomes (True = pass, False = fail)
        results_b: List of test outcomes (True = pass, False = fail)

    Returns:
        Correlation coefficient in [-1, 1]
    """
    if len(results_a) != len(results_b) or len(results_a) == 0:
        return 0.0

    n = len(results_a)

    # Convert bool to int
    a = [1 if x else 0 for x in results_a]
    b = [1 if x else 0 for x in results_b]

    # Mean
    mean_a = sum(a) / n
    mean_b = sum(b) / n

    # If all same value, correlation undefined
    if all(x == a[0] for x in a) or all(x == b[0] for x in b):
        if a == b:
            return 1.0  # Perfect match
        else:
            return 0.0

    # Covariance
    cov = sum((a[i] - mean_a) * (b[i] - mean_b) for i in range(n)) / n

    # Standard deviations
    std_a = math.sqrt(sum((x - mean_a) ** 2 for x in a) / n)
    std_b = math.sqrt(sum((x - mean_b) ** 2 for x in b) / n)

    if std_a == 0 or std_b == 0:
        return 0.0

    # Pearson correlation
    correlation = cov / (std_a * std_b)

    return correlation


def build_correlation_matrix(test_results: List[Dict]) -> Dict[Tuple[str, str], float]:
    """
    Build pairwise correlation matrix for all units.

    Returns:
        Dict mapping (unit_a, unit_b) -> correlation
    """
    # Group results by unit
    unit_outcomes = defaultdict(list)

    for result in test_results:
        unit_id = result.get('unit_id')
        passed = result.get('passed', False)
        unit_outcomes[unit_id].append(passed)

    # Compute pairwise correlations
    matrix = {}
    unit_ids = list(unit_outcomes.keys())

    for i, unit_a in enumerate(unit_ids):
        for unit_b in unit_ids[i+1:]:
            if len(unit_outcomes[unit_a]) > 0 and len(unit_outcomes[unit_b]) > 0:
                corr = compute_correlation(
                    unit_outcomes[unit_a],
                    unit_outcomes[unit_b]
                )
                matrix[(unit_a, unit_b)] = corr
                matrix[(unit_b, unit_a)] = corr  # Symmetric

    return matrix


def extract_recommendations(
    correlation_matrix: Dict[Tuple[str, str], float],
    merge_threshold: float = 0.9,
    separate_threshold: float = -0.7
) -> List[Dict[str, Any]]:
    """
    Extract granularity recommendations from correlation matrix.

    Returns:
        List of recommendations (merge or keep_separate)
    """
    recommendations = []
    processed_pairs = set()

    for (unit_a, unit_b), corr in correlation_matrix.items():
        # Skip if already processed (symmetric)
        pair = tuple(sorted([unit_a, unit_b]))
        if pair in processed_pairs:
            continue
        processed_pairs.add(pair)

        if corr > merge_threshold:
            recommendations.append({
                "action": "merge",
                "units": [unit_a, unit_b],
                "correlation": round(corr, 3),
                "reason": f"High positive correlation ({corr:.3f}) - units always pass/fail together"
            })

        elif corr < separate_threshold:
            recommendations.append({
                "action": "keep_separate",
                "units": [unit_a, unit_b],
                "correlation": round(corr, 3),
                "reason": f"High negative correlation ({corr:.3f}) - anti-correlated, genuine complexity boundary"
            })

    return recommendations


def main():
    parser = argparse.ArgumentParser(description="Analyze test correlations for granularity")
    parser.add_argument("--test-results", required=True, help="Test results JSON")
    parser.add_argument("--units", required=True, help="Units JSON")
    parser.add_argument("--output", required=True, help="Output analysis JSON")
    parser.add_argument("--merge-threshold", type=float, default=0.9)
    parser.add_argument("--separate-threshold", type=float, default=-0.7)

    args = parser.parse_args()

    try:
        # Load test results
        with open(args.test_results) as f:
            test_data = json.load(f)
            test_results = test_data.get('results', [])

        # Load units
        with open(args.units) as f:
            units_data = json.load(f)

        # Build correlation matrix
        matrix = build_correlation_matrix(test_results)

        # Extract recommendations
        recommendations = extract_recommendations(
            matrix,
            args.merge_threshold,
            args.separate_threshold
        )

        # Build output
        output = {
            "analysis_type": "hebbian_learning",
            "test_results_analyzed": len(test_results),
            "unit_pairs_analyzed": len(matrix) // 2,  # Symmetric
            "recommendations": recommendations,
            "merge_count": sum(1 for r in recommendations if r['action'] == 'merge'),
            "separate_count": sum(1 for r in recommendations if r['action'] == 'keep_separate')
        }

        # Write output
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)

        print(f"Correlation analysis complete:")
        print(f"  Pairs analyzed: {len(matrix) // 2}")
        print(f"  Merge recommendations: {output['merge_count']}")
        print(f"  Keep separate: {output['separate_count']}")

        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

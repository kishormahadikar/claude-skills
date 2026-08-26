#!/usr/bin/env python3
"""
Immune System Pattern Matcher

Matches units against failure pattern memory using AST similarity.

Similarity metric:
- AST structure similarity (tree edit distance)
- Error type matching
- Context matching

Threshold: 0.8 (high confidence match)

Usage:
  python immune-matcher.py \\
    --unit units.json \\
    --unit-id unit_1 \\
    --patterns failure-patterns.json \\
    --threshold 0.8 \\
    --output immune-flags/unit_1.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional


def compute_ast_similarity(unit_ast_hash: str, pattern_ast: List[str]) -> float:
    """
    Compute AST structure similarity.

    Simplified version: checks if unit AST hash contains pattern keywords.
    Real version would use tree edit distance on actual AST trees.
    """
    if not unit_ast_hash or not pattern_ast:
        return 0.0

    # Convert to lowercase for comparison
    unit_lower = unit_ast_hash.lower()

    # Count matching pattern elements
    matches = 0
    for pattern_elem in pattern_ast:
        if pattern_elem.lower() in unit_lower:
            matches += 1

    # Similarity = ratio of matched elements
    similarity = matches / len(pattern_ast) if pattern_ast else 0.0
    return similarity


def compute_error_match(unit_context: str, pattern_error: str) -> float:
    """
    Check if unit involves similar error-prone code patterns.

    Returns 1.0 if error keywords present, 0.0 otherwise.
    """
    if not unit_context or not pattern_error:
        return 0.0

    unit_lower = unit_context.lower()
    error_lower = pattern_error.lower()

    # Extract keywords from error
    error_keywords = [w for w in error_lower.split() if len(w) > 3]

    # Check if any keyword present
    for keyword in error_keywords:
        if keyword in unit_lower:
            return 1.0

    return 0.0


def match_unit_against_patterns(
    unit: Dict,
    patterns: List[Dict],
    threshold: float
) -> Optional[Dict[str, Any]]:
    """
    Match unit against all failure patterns.

    Returns match result if similarity > threshold, None otherwise.
    """
    for pattern in patterns:
        # AST similarity (70% weight)
        ast_sim = compute_ast_similarity(
            unit.get('ast_hash', ''),
            pattern.get('ast_pattern', [])
        )

        # Error context match (30% weight)
        error_match = compute_error_match(
            unit.get('description', ''),
            pattern.get('error_type', '')
        )

        # Combined similarity
        similarity = 0.7 * ast_sim + 0.3 * error_match

        if similarity >= threshold:
            return {
                "matched": True,
                "pattern_id": pattern.get('id', 'unknown'),
                "similarity": round(similarity, 3),
                "pattern_error_type": pattern.get('error_type', ''),
                "pattern_severity": pattern.get('severity', 'medium'),
                "recommendations": {
                    "split_finer": True,
                    "extra_tests": pattern.get('recommended_tests', []),
                    "risk_level": "high",
                    "reason": pattern.get('context', 'Pattern match detected')
                }
            }

    return {
        "matched": False,
        "similarity": 0.0
    }


def main():
    parser = argparse.ArgumentParser(description="Match unit against failure patterns")
    parser.add_argument("--unit", required=True, help="Units JSON file")
    parser.add_argument("--unit-id", required=True, help="Unit ID to check")
    parser.add_argument("--patterns", required=True, help="Failure patterns JSON")
    parser.add_argument("--threshold", type=float, default=0.8)
    parser.add_argument("--output", required=True, help="Output JSON file")

    args = parser.parse_args()

    try:
        # Load units
        with open(args.unit) as f:
            units_data = json.load(f)
            units = units_data.get('units', units_data)
            if isinstance(units, dict):
                units = [units]

        # Find target unit
        target_unit = None
        for unit in units:
            if unit.get('id') == args.unit_id:
                target_unit = unit
                break

        if not target_unit:
            print(f"WARNING: Unit {args.unit_id} not found", file=sys.stderr)
            # Write empty result
            result = {"matched": False, "reason": "unit not found"}
        else:
            # Load patterns
            with open(args.patterns) as f:
                patterns_data = json.load(f)
                patterns = patterns_data.get('patterns', [])

            if not patterns:
                # No patterns yet, return no match
                result = {"matched": False, "reason": "no patterns in memory"}
            else:
                # Match unit against patterns
                result = match_unit_against_patterns(target_unit, patterns, args.threshold)

        # Write output
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)

        if result.get('matched'):
            print(f"MATCH: Unit {args.unit_id} similar to pattern {result['pattern_id']}")
            print(f"  Similarity: {result['similarity']:.3f}")
            print(f"  Recommendations: {result['recommendations']}")
        else:
            print(f"No pattern match for unit {args.unit_id}")

        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

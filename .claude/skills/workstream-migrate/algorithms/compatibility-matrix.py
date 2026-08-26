#!/usr/bin/env python3
"""
Feature compatibility matrix for language-agnostic migration difficulty scoring.

Scores difficulty (0-1) for translating features from source to target language:
- Type system (dynamic/static/gradual)
- Async model (sync/callbacks/promises/async-await/coroutines)
- Memory model (GC/manual/hybrid)
- Error handling (exceptions/Result types/error codes)
- Null safety, reflection, metaprogramming

Works for ANY language pair.
"""

import argparse
import json
import sys
from typing import Dict, Any

# Feature compatibility rules
# (source_value, target_value) -> difficulty score (0-1)
# 0 = trivial, 1 = nearly impossible

COMPATIBILITY_RULES = {
    # Type system transitions
    'type_system': {
        ('dynamic', 'dynamic'): 0.0,
        ('dynamic', 'static_gradual'): 0.4,
        ('dynamic', 'static_strict'): 0.7,
        ('static_gradual', 'static_strict'): 0.2,
        ('static_strict', 'static_strict'): 0.0,
        ('static_strict', 'dynamic'): 0.2,  # Lose type info
        ('static_gradual', 'dynamic'): 0.1,
    },

    # Async model transitions
    'async_model': {
        ('sync', 'sync'): 0.0,
        ('sync', 'async_await'): 0.5,  # Wrap in async
        ('callbacks', 'promises'): 0.3,
        ('callbacks', 'async_await'): 0.6,  # Promisify then async
        ('promises', 'async_await'): 0.2,
        ('async_await', 'async_await'): 0.0,
        ('coroutines', 'async_await'): 0.3,
        ('async_await', 'sync'): 0.4,  # Blocking calls
    },

    # Null safety
    'null_safety': {
        ('no_checks', 'no_checks'): 0.0,
        ('no_checks', 'partial'): 0.4,
        ('no_checks', 'strict_optional'): 0.6,
        ('partial', 'strict_optional'): 0.3,
        ('strict_optional', 'strict_optional'): 0.0,
        ('strict_optional', 'no_checks'): 0.2,  # Lose safety
    },

    # Error handling
    'error_handling': {
        ('exceptions', 'exceptions'): 0.0,
        ('exceptions', 'result_types'): 0.7,  # Paradigm shift
        ('result_types', 'result_types'): 0.0,
        ('result_types', 'exceptions'): 0.3,  # Unwrap or throw
        ('error_codes', 'exceptions'): 0.5,
        ('error_codes', 'result_types'): 0.4,
    },

    # Memory model
    'memory_model': {
        ('gc', 'gc'): 0.0,
        ('gc', 'manual'): 0.9,  # Very hard
        ('manual', 'gc'): 0.2,  # Easier
        ('manual', 'manual'): 0.0,
        ('hybrid', 'gc'): 0.3,
        ('hybrid', 'manual'): 0.5,
    },
}

# Reflection usage scoring
def reflection_difficulty(source_usage: float, target_support: str) -> float:
    """
    Score difficulty based on reflection usage.

    Args:
        source_usage: 0-1, fraction of code using reflection
        target_support: 'none', 'limited', 'full'

    Returns:
        Difficulty score 0-1
    """
    if target_support == 'full':
        return 0.1
    elif target_support == 'limited':
        return 0.4 + (source_usage * 0.3)  # Harder if heavily used
    else:  # none
        return 0.95 if source_usage > 0.1 else 0.5

# Metaprogramming difficulty
def metaprogramming_difficulty(source_usage: float, target_support: str) -> float:
    """Score difficulty for metaprogramming translation."""
    if target_support == 'full':
        return 0.1
    elif target_support == 'decorators_only':
        return 0.3 + (source_usage * 0.5)
    elif target_support == 'macros':
        return 0.4 + (source_usage * 0.4)
    else:  # none
        return 0.9 if source_usage > 0.05 else 0.4

def classify_feature(feature_name: str, value: Any) -> str:
    """Classify raw feature value into category."""
    if feature_name == 'type_system':
        static_ratio = value.get('static_annotations', 0.0)
        if static_ratio > 0.8:
            return 'static_strict'
        elif static_ratio > 0.3:
            return 'static_gradual'
        else:
            return 'dynamic'

    elif feature_name == 'async_model':
        classification = value.get('classification', 'sync')
        return classification

    elif feature_name == 'null_safety':
        classification = value.get('classification', 'no_checks')
        return classification

    elif feature_name == 'error_handling':
        classification = value.get('classification', 'exceptions')
        return classification

    elif feature_name == 'memory_model':
        return value  # Already classified

    return str(value)

def compute_compatibility(
    source_features: Dict[str, Any],
    target_features: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compute feature compatibility matrix.

    Args:
        source_features: Extracted features from source code
        target_features: Target language feature profile

    Returns:
        Compatibility matrix with difficulty scores
    """
    compatibility = {}

    # Type system
    source_type = classify_feature('type_system', source_features.get('type_system', {}))
    target_type = target_features.get('type_system', 'dynamic')
    type_key = (source_type, target_type)
    type_difficulty = COMPATIBILITY_RULES['type_system'].get(type_key, 0.5)

    compatibility['type_system'] = {
        'source': source_type,
        'target': target_type,
        'difficulty': type_difficulty,
        'notes': f"Translating {source_type} to {target_type}"
    }

    # Async model
    source_async = classify_feature('async_model', source_features.get('async_model', {}))
    target_async = target_features.get('async_model', 'sync')
    async_key = (source_async, target_async)
    async_difficulty = COMPATIBILITY_RULES['async_model'].get(async_key, 0.5)

    compatibility['async_model'] = {
        'source': source_async,
        'target': target_async,
        'difficulty': async_difficulty,
        'notes': f"Translating {source_async} to {target_async}"
    }

    # Null safety
    source_null = classify_feature('null_safety', source_features.get('null_safety', {}))
    target_null = target_features.get('null_safety', 'no_checks')
    null_key = (source_null, target_null)
    null_difficulty = COMPATIBILITY_RULES['null_safety'].get(null_key, 0.5)

    compatibility['null_safety'] = {
        'source': source_null,
        'target': target_null,
        'difficulty': null_difficulty,
        'notes': f"Translating {source_null} to {target_null}"
    }

    # Error handling
    source_error = classify_feature('error_handling', source_features.get('error_handling', {}))
    target_error = target_features.get('error_handling', 'exceptions')
    error_key = (source_error, target_error)
    error_difficulty = COMPATIBILITY_RULES['error_handling'].get(error_key, 0.5)

    compatibility['error_handling'] = {
        'source': source_error,
        'target': target_error,
        'difficulty': error_difficulty,
        'notes': f"Translating {source_error} to {target_error}"
    }

    # Reflection
    source_reflection = source_features.get('reflection_usage', 0.0)
    target_reflection = target_features.get('reflection', 'limited')
    reflection_diff = reflection_difficulty(source_reflection, target_reflection)

    compatibility['reflection'] = {
        'source': source_reflection,
        'target': target_reflection,
        'difficulty': reflection_diff,
        'notes': f"Source uses reflection {source_reflection:.1%}, target support: {target_reflection}"
    }

    # Metaprogramming
    source_meta = source_features.get('metaprogramming_usage', 0.0)
    target_meta = target_features.get('metaprogramming', 'none')
    meta_diff = metaprogramming_difficulty(source_meta, target_meta)

    compatibility['metaprogramming'] = {
        'source': source_meta,
        'target': target_meta,
        'difficulty': meta_diff,
        'notes': f"Source uses metaprogramming {source_meta:.1%}, target support: {target_meta}"
    }

    # Overall feasibility (weighted average)
    weights = {
        'type_system': 0.25,
        'async_model': 0.20,
        'null_safety': 0.15,
        'error_handling': 0.15,
        'reflection': 0.15,
        'metaprogramming': 0.10,
    }

    overall = sum(
        compatibility[feature]['difficulty'] * weight
        for feature, weight in weights.items()
    )

    # Risk level
    if overall < 0.3:
        risk = 'low'
    elif overall < 0.6:
        risk = 'moderate'
    else:
        risk = 'high'

    return {
        'features': compatibility,
        'overall_feasibility': 1.0 - overall,  # Invert to feasibility
        'overall_difficulty': overall,
        'risk_level': risk,
        'estimated_effort_multiplier': 1.0 + (overall * 2.0)  # 1x to 3x
    }

def main():
    parser = argparse.ArgumentParser(description='Compute feature compatibility matrix')
    parser.add_argument('--source', required=True, help='Source features JSON')
    parser.add_argument('--target', required=True, help='Target features JSON')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    # Load features
    with open(args.source, 'r') as f:
        source_features = json.load(f)

    with open(args.target, 'r') as f:
        target_features = json.load(f)

    # Compute compatibility
    compatibility = compute_compatibility(source_features, target_features)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(compatibility, f, indent=2)

    print(f"Overall feasibility: {compatibility['overall_feasibility']:.1%}")
    print(f"Risk level: {compatibility['risk_level']}")
    print(f"Effort multiplier: {compatibility['estimated_effort_multiplier']:.1f}x")

if __name__ == '__main__':
    main()

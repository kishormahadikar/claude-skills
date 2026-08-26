#!/usr/bin/env python3
"""
Feature extraction from source codebase.

Analyzes language feature usage patterns:
- Type annotations (static vs dynamic)
- Async/await usage
- Null handling patterns
- Error handling (exceptions vs Result types)
- Reflection usage
- Metaprogramming usage
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List
import re

def analyze_python_features(code: str) -> Dict:
    """Analyze Python-specific features."""
    lines = code.split('\n')
    total_functions = len(re.findall(r'^\s*def\s+\w+', code, re.MULTILINE))
    total_statements = len([l for l in lines if l.strip() and not l.strip().startswith('#')])

    # Type annotations
    type_hints = len(re.findall(r':\s*[A-Z]\w+', code))
    type_ratio = type_hints / max(total_functions, 1)

    # Async usage
    async_functions = len(re.findall(r'^\s*async\s+def', code, re.MULTILINE))
    async_ratio = async_functions / max(total_functions, 1)

    # Null handling
    none_checks = len(re.findall(r'if\s+\w+\s+is\s+None|if\s+\w+\s+is\s+not\s+None', code))
    none_ratio = none_checks / max(total_statements, 1)

    # Exception handling
    try_blocks = len(re.findall(r'^\s*try:', code, re.MULTILINE))
    exception_ratio = try_blocks / max(total_functions, 1)

    # Reflection (getattr, setattr, hasattr, __dict__)
    reflection_calls = len(re.findall(r'\b(getattr|setattr|hasattr|__dict__|__class__|type)\(', code))
    reflection_ratio = reflection_calls / max(total_statements, 1)

    # Metaprogramming (decorators, metaclasses)
    decorators = len(re.findall(r'^\s*@\w+', code, re.MULTILINE))
    metaclasses = len(re.findall(r'metaclass=', code))
    meta_ratio = (decorators + metaclasses) / max(total_statements, 1)

    return {
        'type_annotations': type_ratio,
        'dynamic_typing': 1.0 - type_ratio,
        'async_usage': async_ratio,
        'reflection_usage': reflection_ratio,
        'metaprogramming_usage': meta_ratio,
        'null_checks': none_ratio,
        'exception_handling': exception_ratio
    }

def analyze_javascript_features(code: str) -> Dict:
    """Analyze JavaScript/TypeScript features."""
    lines = code.split('\n')
    total_functions = len(re.findall(r'\bfunction\s+\w+|\b\w+\s*=\s*\(', code))
    total_statements = len([l for l in lines if l.strip() and not l.strip().startswith('//')])

    # Type annotations (TypeScript)
    type_annotations = len(re.findall(r':\s*[A-Z]\w+|<[A-Z]\w+>', code))
    type_ratio = type_annotations / max(total_functions, 1)

    # Async usage
    async_functions = len(re.findall(r'\basync\s+function|\basync\s+\(', code))
    promises = len(re.findall(r'new\s+Promise|\.then\(|\.catch\(', code))
    async_ratio = (async_functions + promises) / max(total_functions, 1)

    # Null handling
    null_checks = len(re.findall(r'===\s*null|!==\s*null|==\s*null|!=\s*null|\?\?', code))
    null_ratio = null_checks / max(total_statements, 1)

    # Error handling
    try_blocks = len(re.findall(r'\btry\s*\{', code))
    exception_ratio = try_blocks / max(total_functions, 1)

    # Reflection (limited in JS)
    reflection_calls = len(re.findall(r'Reflect\.|Object\.keys|Object\.getPrototypeOf', code))
    reflection_ratio = reflection_calls / max(total_statements, 1)

    # Metaprogramming (decorators in TS)
    decorators = len(re.findall(r'^\s*@\w+', code, re.MULTILINE))
    meta_ratio = decorators / max(total_statements, 1)

    return {
        'type_annotations': type_ratio,
        'dynamic_typing': 1.0 - type_ratio,
        'async_usage': async_ratio,
        'reflection_usage': reflection_ratio,
        'metaprogramming_usage': meta_ratio,
        'null_checks': null_ratio,
        'exception_handling': exception_ratio
    }

def aggregate_features(ast_files: List[str], language: str) -> Dict:
    """Aggregate feature analysis across all files."""
    all_features = []

    for ast_file in ast_files:
        try:
            with open(ast_file, 'r') as f:
                ast_data = json.load(f)

            file_path = ast_data.get('file', '')

            # Read source file
            if not Path(file_path).exists():
                continue

            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()

            # Analyze based on language
            if language == 'python':
                features = analyze_python_features(code)
            elif language in ['javascript', 'typescript']:
                features = analyze_javascript_features(code)
            else:
                continue

            all_features.append(features)

        except Exception as e:
            print(f"Warning: Failed to analyze {ast_file}: {e}", file=sys.stderr)
            continue

    if not all_features:
        return {}

    # Aggregate
    aggregated = {}
    for key in all_features[0].keys():
        values = [f[key] for f in all_features]
        aggregated[key] = sum(values) / len(values)

    # Classify
    result = {
        'type_system': {
            'static_annotations': aggregated.get('type_annotations', 0.0),
            'dynamic_typing': aggregated.get('dynamic_typing', 1.0),
            'classification': classify_type_system(aggregated.get('type_annotations', 0.0))
        },
        'async_model': {
            'async_usage': aggregated.get('async_usage', 0.0),
            'classification': classify_async_model(aggregated.get('async_usage', 0.0))
        },
        'null_safety': {
            'explicit_checks': aggregated.get('null_checks', 0.0),
            'classification': classify_null_safety(aggregated.get('null_checks', 0.0))
        },
        'error_handling': {
            'exceptions': aggregated.get('exception_handling', 0.0),
            'classification': 'exception_based'
        },
        'reflection_usage': aggregated.get('reflection_usage', 0.0),
        'metaprogramming_usage': aggregated.get('metaprogramming_usage', 0.0)
    }

    return result

def classify_type_system(type_annotation_ratio: float) -> str:
    """Classify type system based on annotation ratio."""
    if type_annotation_ratio > 0.8:
        return 'static_strict'
    elif type_annotation_ratio > 0.3:
        return 'static_gradual'
    else:
        return 'dynamic'

def classify_async_model(async_ratio: float) -> str:
    """Classify async model based on usage."""
    if async_ratio > 0.5:
        return 'async_await'
    elif async_ratio > 0.1:
        return 'mixed'
    else:
        return 'mostly_sync'

def classify_null_safety(null_check_ratio: float) -> str:
    """Classify null safety based on explicit checks."""
    if null_check_ratio > 0.5:
        return 'strict'
    elif null_check_ratio > 0.2:
        return 'partial'
    else:
        return 'no_checks'

def main():
    parser = argparse.ArgumentParser(description='Extract language features from codebase')
    parser.add_argument('--ast-files', required=True, help='Directory with AST JSON files')
    parser.add_argument('--language', required=True, help='Source language')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    # Load AST files
    ast_dir = Path(args.ast_files)
    ast_files = list(ast_dir.glob('*.json'))

    if not ast_files:
        print("No AST files found", file=sys.stderr)
        sys.exit(1)

    print(f"Analyzing {len(ast_files)} files...")

    # Extract features
    features = aggregate_features([str(f) for f in ast_files], args.language)

    if not features:
        print("Failed to extract features", file=sys.stderr)
        sys.exit(1)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(features, f, indent=2)

    print(f"Features extracted:")
    print(f"  Type system: {features['type_system']['classification']}")
    print(f"  Async model: {features['async_model']['classification']}")
    print(f"  Null safety: {features['null_safety']['classification']}")
    print(f"  Reflection usage: {features['reflection_usage']:.1%}")

if __name__ == '__main__':
    main()

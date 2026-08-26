#!/usr/bin/env python3
"""
Target language feature profiles.

Defines feature capabilities for supported target languages.
Expandable - add new languages as needed.
"""

import argparse
import json
import sys

# Target language feature profiles
TARGET_PROFILES = {
    'typescript': {
        'type_system': 'static_strict',
        'async_model': 'async_await',
        'null_safety': 'strict_optional',
        'error_handling': 'exceptions',
        'reflection': 'limited',
        'metaprogramming': 'decorators_only',
        'memory_model': 'gc'
    },

    'python': {
        'type_system': 'dynamic',  # Can be gradual with type hints
        'async_model': 'async_await',
        'null_safety': 'no_checks',  # Can be partial with Optional
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'full',
        'memory_model': 'gc'
    },

    'java': {
        'type_system': 'static_strict',
        'async_model': 'sync',  # CompletableFuture for async
        'null_safety': 'no_checks',  # Can be partial with @Nullable
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'limited',
        'memory_model': 'gc'
    },

    'kotlin': {
        'type_system': 'static_strict',
        'async_model': 'coroutines',
        'null_safety': 'strict_optional',
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'decorators_only',
        'memory_model': 'gc'
    },

    'go': {
        'type_system': 'static_strict',
        'async_model': 'coroutines',  # goroutines
        'null_safety': 'no_checks',
        'error_handling': 'error_codes',  # error values
        'reflection': 'limited',
        'metaprogramming': 'none',
        'memory_model': 'gc'
    },

    'rust': {
        'type_system': 'static_strict',
        'async_model': 'async_await',
        'null_safety': 'strict_optional',  # Option<T>
        'error_handling': 'result_types',  # Result<T, E>
        'reflection': 'none',
        'metaprogramming': 'macros',
        'memory_model': 'manual'
    },

    'javascript': {
        'type_system': 'dynamic',
        'async_model': 'async_await',
        'null_safety': 'no_checks',
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'full',
        'memory_model': 'gc'
    },

    'csharp': {
        'type_system': 'static_strict',
        'async_model': 'async_await',
        'null_safety': 'strict_optional',  # C# 8.0+
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'decorators_only',
        'memory_model': 'gc'
    },

    'ruby': {
        'type_system': 'dynamic',
        'async_model': 'sync',
        'null_safety': 'no_checks',
        'error_handling': 'exceptions',
        'reflection': 'full',
        'metaprogramming': 'full',
        'memory_model': 'gc'
    },

    'scala': {
        'type_system': 'static_strict',
        'async_model': 'async_await',  # Future
        'null_safety': 'strict_optional',  # Option
        'error_handling': 'result_types',  # Try/Either
        'reflection': 'full',
        'metaprogramming': 'macros',
        'memory_model': 'gc'
    },
}

def get_target_features(language: str, framework: str = None) -> dict:
    """
    Get feature profile for target language/framework.

    Args:
        language: Target language (lowercase)
        framework: Optional framework (may modify base profile)

    Returns:
        Feature profile dict
    """
    lang_lower = language.lower()

    if lang_lower not in TARGET_PROFILES:
        # Return conservative default
        return {
            'type_system': 'static_strict',
            'async_model': 'sync',
            'null_safety': 'no_checks',
            'error_handling': 'exceptions',
            'reflection': 'limited',
            'metaprogramming': 'none',
            'memory_model': 'gc'
        }

    profile = TARGET_PROFILES[lang_lower].copy()

    # Framework-specific modifications
    if framework:
        framework_lower = framework.lower()

        # TypeScript + NestJS
        if lang_lower == 'typescript' and 'nest' in framework_lower:
            profile['metaprogramming'] = 'decorators_only'  # Heavy decorator use

        # Python + Django/FastAPI
        if lang_lower == 'python' and ('django' in framework_lower or 'fastapi' in framework_lower):
            profile['type_system'] = 'static_gradual'  # Heavy type hint use

        # Java + Spring
        if lang_lower == 'java' and 'spring' in framework_lower:
            profile['metaprogramming'] = 'decorators_only'  # Annotations

    return profile

def main():
    parser = argparse.ArgumentParser(description='Get target language features')
    parser.add_argument('--language', required=True, help='Target language')
    parser.add_argument('--framework', help='Target framework (optional)')
    parser.add_argument('--output', required=True, help='Output JSON file')
    parser.add_argument('--list', action='store_true', help='List supported languages')

    args = parser.parse_args()

    if args.list:
        print("Supported target languages:")
        for lang in sorted(TARGET_PROFILES.keys()):
            print(f"  - {lang}")
        sys.exit(0)

    # Get features
    features = get_target_features(args.language, args.framework)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(features, f, indent=2)

    print(f"Target: {args.language}" + (f" ({args.framework})" if args.framework else ""))
    print(f"Type system: {features['type_system']}")
    print(f"Async model: {features['async_model']}")
    print(f"Null safety: {features['null_safety']}")

if __name__ == '__main__':
    main()

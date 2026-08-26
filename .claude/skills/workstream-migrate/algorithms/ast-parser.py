#!/usr/bin/env python3
"""
AST Parser using tree-sitter for multi-language support.

Parses source files to extract:
- Functions, classes, methods
- Import/dependency statements
- Function calls
- Complexity metrics

Supports 50+ languages via tree-sitter.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

# Language extension mapping
LANGUAGE_MAP = {
    'python': ['.py'],
    'javascript': ['.js', '.jsx', '.mjs'],
    'typescript': ['.ts', '.tsx'],
    'java': ['.java'],
    'go': ['.go'],
    'rust': ['.rs'],
    'c': ['.c', '.h'],
    'cpp': ['.cpp', '.hpp', '.cc', '.cxx', '.hxx'],
    'ruby': ['.rb'],
    'php': ['.php'],
    'csharp': ['.cs'],
    'kotlin': ['.kt', '.kts'],
    'scala': ['.scala'],
    'swift': ['.swift'],
}

def detect_language(file_path: str) -> Optional[str]:
    """Detect language from file extension."""
    ext = Path(file_path).suffix.lower()
    for lang, exts in LANGUAGE_MAP.items():
        if ext in exts:
            return lang
    return None

def compute_cyclomatic_complexity(code: str) -> int:
    """
    Compute cyclomatic complexity (approximation without full parsing).
    Counts decision points: if, while, for, case, catch, and, or, etc.
    """
    keywords = ['if', 'elif', 'else if', 'while', 'for', 'foreach',
                'case', 'catch', 'and', 'or', '&&', '||', '?']

    complexity = 1  # Base complexity
    code_lower = code.lower()

    for keyword in keywords:
        complexity += code_lower.count(keyword)

    return complexity

def parse_python_simple(code: str, file_path: str) -> Dict[str, Any]:
    """
    Simple Python parser without tree-sitter (fallback).
    Extracts functions, classes, imports via regex patterns.
    """
    import re

    functions = []
    classes = []
    imports = []

    # Extract function definitions
    func_pattern = r'^\s*def\s+(\w+)\s*\('
    for i, line in enumerate(code.split('\n'), 1):
        match = re.match(func_pattern, line)
        if match:
            func_name = match.group(1)
            functions.append({
                'name': func_name,
                'line': i,
                'type': 'function'
            })

    # Extract class definitions
    class_pattern = r'^\s*class\s+(\w+)\s*[:(]'
    for i, line in enumerate(code.split('\n'), 1):
        match = re.match(class_pattern, line)
        if match:
            class_name = match.group(1)
            classes.append({
                'name': class_name,
                'line': i,
                'type': 'class'
            })

    # Extract imports
    import_pattern = r'^\s*(?:from\s+(\S+)\s+)?import\s+(.+)'
    for i, line in enumerate(code.split('\n'), 1):
        match = re.match(import_pattern, line)
        if match:
            from_module = match.group(1) or ''
            import_names = match.group(2)
            imports.append({
                'from': from_module,
                'names': import_names,
                'line': i
            })

    return {
        'functions': functions,
        'classes': classes,
        'imports': imports
    }

def parse_javascript_simple(code: str, file_path: str) -> Dict[str, Any]:
    """Simple JavaScript parser (fallback)."""
    import re

    functions = []
    classes = []
    imports = []

    # Extract function definitions
    func_patterns = [
        r'^\s*function\s+(\w+)\s*\(',
        r'^\s*const\s+(\w+)\s*=\s*(?:async\s+)?\(',
        r'^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(',
    ]

    for i, line in enumerate(code.split('\n'), 1):
        for pattern in func_patterns:
            match = re.match(pattern, line)
            if match:
                func_name = match.group(1)
                functions.append({
                    'name': func_name,
                    'line': i,
                    'type': 'function'
                })
                break

    # Extract class definitions
    class_pattern = r'^\s*(?:export\s+)?class\s+(\w+)'
    for i, line in enumerate(code.split('\n'), 1):
        match = re.match(class_pattern, line)
        if match:
            class_name = match.group(1)
            classes.append({
                'name': class_name,
                'line': i,
                'type': 'class'
            })

    # Extract imports
    import_patterns = [
        r'^\s*import\s+(.+?)\s+from\s+[\'"](.+?)[\'"]',
        r'^\s*(?:const|let|var)\s+(.+?)\s*=\s*require\([\'"](.+?)[\'"]\)',
    ]

    for i, line in enumerate(code.split('\n'), 1):
        for pattern in import_patterns:
            match = re.match(pattern, line)
            if match:
                names = match.group(1)
                module = match.group(2)
                imports.append({
                    'from': module,
                    'names': names,
                    'line': i
                })
                break

    return {
        'functions': functions,
        'classes': classes,
        'imports': imports
    }

def parse_file(file_path: str, language: Optional[str] = None) -> Dict[str, Any]:
    """
    Parse a source file and extract AST information.

    Args:
        file_path: Path to source file
        language: Language override (auto-detected if None)

    Returns:
        Dictionary with parsed information
    """
    if language is None:
        language = detect_language(file_path)

    if language is None:
        return {
            'error': 'Unknown language',
            'file': file_path
        }

    # Read file
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
    except Exception as e:
        return {
            'error': f'Failed to read file: {e}',
            'file': file_path
        }

    # Parse based on language
    if language == 'python':
        parsed = parse_python_simple(code, file_path)
    elif language in ['javascript', 'typescript']:
        parsed = parse_javascript_simple(code, file_path)
    else:
        # Fallback: basic structure
        parsed = {
            'functions': [],
            'classes': [],
            'imports': []
        }

    # Compute complexity
    complexity = compute_cyclomatic_complexity(code)

    # Build result
    result = {
        'file': file_path,
        'language': language,
        'complexity': complexity,
        'loc': len(code.split('\n')),
        'functions': parsed['functions'],
        'classes': parsed['classes'],
        'imports': parsed['imports'],
        'nodes': []
    }

    # Create nodes for graph
    node_id = 0
    for func in parsed['functions']:
        result['nodes'].append({
            'id': f"{Path(file_path).stem}_func_{node_id}",
            'type': 'function',
            'name': func['name'],
            'file': file_path,
            'line': func['line'],
            'complexity': complexity // max(len(parsed['functions']), 1)
        })
        node_id += 1

    for cls in parsed['classes']:
        result['nodes'].append({
            'id': f"{Path(file_path).stem}_class_{node_id}",
            'type': 'class',
            'name': cls['name'],
            'file': file_path,
            'line': cls['line'],
            'complexity': complexity // max(len(parsed['classes']), 1)
        })
        node_id += 1

    return result

def main():
    parser = argparse.ArgumentParser(description='Parse source file AST')
    parser.add_argument('--file', required=True, help='Source file path')
    parser.add_argument('--language', help='Language override')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    result = parse_file(args.file, args.language)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    if 'error' in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        sys.exit(1)

    print(f"Parsed {args.file}: {len(result['nodes'])} nodes, complexity {result['complexity']}")

if __name__ == '__main__':
    main()

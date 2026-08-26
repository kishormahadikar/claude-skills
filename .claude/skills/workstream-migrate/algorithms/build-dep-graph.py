#!/usr/bin/env python3
"""
Build dependency graph from AST outputs.

Aggregates individual AST files into a unified dependency graph with:
- Nodes (functions, classes, modules)
- Edges (calls, imports, uses)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

def load_ast_files(ast_dir: str) -> List[Dict]:
    """Load all AST JSON files from directory."""
    ast_path = Path(ast_dir)
    ast_files = []

    for json_file in ast_path.glob("*.json"):
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
                if 'error' not in data:
                    ast_files.append(data)
        except Exception as e:
            print(f"Warning: Failed to load {json_file}: {e}", file=sys.stderr)
            continue

    return ast_files

def build_graph(ast_files: List[Dict]) -> Dict:
    """
    Build dependency graph from AST files.

    Returns:
        {nodes: [...], edges: [...]}
    """
    nodes = []
    edges = []
    node_map = {}  # name -> node_id mapping

    # First pass: Create nodes
    for ast_data in ast_files:
        file_path = ast_data.get('file', '')

        for node_data in ast_data.get('nodes', []):
            node_id = node_data['id']
            node = {
                'id': node_id,
                'type': node_data['type'],
                'name': node_data['name'],
                'file': file_path,
                'line': node_data.get('line', 0),
                'complexity': node_data.get('complexity', 1)
            }
            nodes.append(node)

            # Map name to ID for edge creation
            node_map[node_data['name']] = node_id

    # Second pass: Create edges from imports and inferred calls
    for ast_data in ast_files:
        file_nodes = {n['name']: n['id'] for n in ast_data.get('nodes', [])}

        # Create edges from imports
        for imp in ast_data.get('imports', []):
            from_module = imp.get('from', '')
            names = imp.get('names', '')

            # Try to find target nodes
            for name in names.split(','):
                name = name.strip().split(' as ')[0].strip()
                if name in node_map:
                    # Import edge
                    # Note: We don't know which specific node imports this,
                    # so we skip import edges for now (would need more context)
                    pass

        # Infer call edges from function/class references
        # This is simplified - real implementation would parse function bodies
        for node in ast_data.get('nodes', []):
            node_id = node['id']
            # For now, just create edges between nodes in same file
            # (real implementation would track actual calls)

    # Third pass: Infer edges from naming patterns
    # Functions in same file likely call each other
    files_to_nodes = defaultdict(list)
    for node in nodes:
        files_to_nodes[node['file']].append(node['id'])

    for file_path, file_node_ids in files_to_nodes.items():
        # Create edges between nodes in same file (conservative estimate)
        for i, node_id in enumerate(file_node_ids):
            for j, other_id in enumerate(file_node_ids):
                if i != j and i < j:  # Avoid duplicates
                    edges.append({
                        'from': node_id,
                        'to': other_id,
                        'type': 'potential_call'
                    })

    # Stats
    stats = {
        'total_nodes': len(nodes),
        'total_edges': len(edges),
        'files_analyzed': len(ast_files),
        'avg_complexity': sum(n['complexity'] for n in nodes) / len(nodes) if nodes else 0
    }

    return {
        'nodes': nodes,
        'edges': edges,
        'metadata': stats
    }

def main():
    parser = argparse.ArgumentParser(description='Build dependency graph from AST files')
    parser.add_argument('--ast-files', required=True, help='Directory with AST JSON files')
    parser.add_argument('--output', required=True, help='Output graph JSON file')

    args = parser.parse_args()

    # Load AST files
    print(f"Loading AST files from {args.ast_files}...")
    ast_files = load_ast_files(args.ast_files)

    if not ast_files:
        print("No AST files loaded", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded {len(ast_files)} AST files")

    # Build graph
    print("Building dependency graph...")
    graph = build_graph(ast_files)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(graph, f, indent=2)

    print(f"Graph built: {graph['metadata']['total_nodes']} nodes, {graph['metadata']['total_edges']} edges")
    print(f"Average complexity: {graph['metadata']['avg_complexity']:.1f}")

if __name__ == '__main__':
    main()

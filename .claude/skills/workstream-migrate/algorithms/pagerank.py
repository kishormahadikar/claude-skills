#!/usr/bin/env python3
"""
PageRank algorithm for identifying critical components.

Computes eigenvector centrality - components with high PageRank have many dependents
and are therefore critical to the migration (high risk if they fail).
"""

import argparse
import json
import sys
from typing import Dict, List

def pagerank(graph: Dict[str, List[str]], damping: float = 0.85, iterations: int = 100) -> Dict[str, float]:
    """
    Compute PageRank for dependency graph.

    Args:
        graph: Adjacency list {node_id: [neighbor_ids]}
        damping: Damping factor (typically 0.85)
        iterations: Number of iterations

    Returns:
        {node_id: rank} dictionary
    """
    nodes = list(graph.keys())
    N = len(nodes)

    if N == 0:
        return {}

    # Initialize ranks uniformly
    rank = {node: 1.0 / N for node in nodes}

    # Build reverse graph (incoming edges)
    reverse_graph = {node: [] for node in nodes}
    out_degree = {node: len(neighbors) for node, neighbors in graph.items()}

    for node, neighbors in graph.items():
        for neighbor in neighbors:
            if neighbor in reverse_graph:
                reverse_graph[neighbor].append(node)

    # Iterate
    for _ in range(iterations):
        new_rank = {}

        for node in nodes:
            # Base rank (random jump)
            base = (1 - damping) / N

            # Sum from incoming edges
            incoming_sum = 0.0
            for predecessor in reverse_graph[node]:
                pred_out_degree = out_degree[predecessor]
                if pred_out_degree > 0:
                    incoming_sum += rank[predecessor] / pred_out_degree

            new_rank[node] = base + damping * incoming_sum

        rank = new_rank

    return rank

def build_graph_from_dependency_graph(dep_graph: Dict) -> Dict[str, List[str]]:
    """Convert dependency graph to adjacency list."""
    graph = {}

    # Initialize all nodes
    for node in dep_graph.get('nodes', []):
        node_id = node['id']
        graph[node_id] = []

    # Add edges (directed)
    for edge in dep_graph.get('edges', []):
        from_node = edge['from']
        to_node = edge['to']

        if from_node in graph:
            graph[from_node].append(to_node)

    return graph

def main():
    parser = argparse.ArgumentParser(description='Compute PageRank for critical components')
    parser.add_argument('--graph', required=True, help='Dependency graph JSON file')
    parser.add_argument('--output', required=True, help='Output JSON file')
    parser.add_argument('--damping', type=float, default=0.85, help='Damping factor')
    parser.add_argument('--iterations', type=int, default=100, help='Number of iterations')
    parser.add_argument('--top-k', type=int, default=20, help='Return top K components')

    args = parser.parse_args()

    # Load dependency graph
    with open(args.graph, 'r') as f:
        dep_graph = json.load(f)

    # Build adjacency list
    graph = build_graph_from_dependency_graph(dep_graph)

    if not graph:
        print("Empty graph", file=sys.stderr)
        sys.exit(1)

    print(f"Graph: {len(graph)} nodes")

    # Compute PageRank
    ranks = pagerank(graph, damping=args.damping, iterations=args.iterations)

    # Sort by rank (descending)
    sorted_ranks = sorted(ranks.items(), key=lambda x: x[1], reverse=True)

    # Get top K
    top_k = sorted_ranks[:args.top_k]

    # Build output
    critical_components = []
    for node_id, rank in top_k:
        # Find node details
        node_info = next((n for n in dep_graph['nodes'] if n['id'] == node_id), None)

        critical_components.append({
            'id': node_id,
            'name': node_info['name'] if node_info else node_id,
            'file': node_info['file'] if node_info else '',
            'rank': rank,
            'dependents': len([e for e in dep_graph.get('edges', []) if e['to'] == node_id])
        })

    result = {
        'critical_components': critical_components,
        'algorithm': 'pagerank',
        'damping': args.damping,
        'iterations': args.iterations
    }

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    print(f"Top {len(top_k)} critical components identified")
    if top_k:
        print(f"Most critical: {critical_components[0]['name']} (rank: {critical_components[0]['rank']:.4f})")

if __name__ == '__main__':
    main()

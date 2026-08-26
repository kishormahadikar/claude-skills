#!/usr/bin/env python3
"""
Topological sort using Kahn's algorithm.

Returns dependency-respecting order for migration.
Must migrate A before B if B depends on A.
"""

import argparse
import json
import sys
from typing import Dict, List, Set
from collections import defaultdict, deque

def topological_sort(graph: Dict[str, List[str]]) -> List[str]:
    """
    Kahn's algorithm for topological sorting.

    Args:
        graph: Adjacency list {node_id: [dependent_ids]}

    Returns:
        List of nodes in topological order

    Raises:
        ValueError: If graph has cycles
    """
    # Calculate in-degrees
    in_degree = {node: 0 for node in graph.keys()}

    for node, neighbors in graph.items():
        for neighbor in neighbors:
            if neighbor in in_degree:
                in_degree[neighbor] += 1

    # Find nodes with no incoming edges
    queue = deque([node for node, degree in in_degree.items() if degree == 0])
    result = []

    while queue:
        node = queue.popleft()
        result.append(node)

        # Reduce in-degree for neighbors
        for neighbor in graph.get(node, []):
            if neighbor in in_degree:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

    # Check for cycles
    if len(result) != len(graph):
        # Find nodes not included (part of cycle)
        remaining = set(graph.keys()) - set(result)
        raise ValueError(f"Graph has cycles. Nodes in cycle: {remaining}")

    return result

def build_graph_from_communities(communities: List[Dict], dep_graph: Dict) -> Dict[str, List[str]]:
    """
    Build community-level dependency graph.

    Args:
        communities: List of community objects
        dep_graph: Full dependency graph

    Returns:
        Community adjacency list {community_id: [dependent_community_ids]}
    """
    # Map nodes to communities
    node_to_community = {}
    for community in communities:
        for node_id in community['nodes']:
            node_to_community[node_id] = community['id']

    # Build community graph
    community_graph = {c['id']: set() for c in communities}

    for edge in dep_graph.get('edges', []):
        from_node = edge['from']
        to_node = edge['to']

        from_community = node_to_community.get(from_node)
        to_community = node_to_community.get(to_node)

        if from_community and to_community and from_community != to_community:
            community_graph[from_community].add(to_community)

    # Convert sets to lists
    return {k: list(v) for k, v in community_graph.items()}

def assign_depth(order: List[str], graph: Dict[str, List[str]]) -> Dict[str, int]:
    """
    Assign depth level to each node based on longest path from roots.

    Depth 0 = no dependencies
    Depth 1 = depends on depth 0
    etc.
    """
    depth = {}

    for node in order:
        # Find max depth of dependencies
        deps = graph.get(node, [])
        if not deps:
            depth[node] = 0
        else:
            dep_depths = [depth.get(d, 0) for d in deps if d in depth]
            depth[node] = max(dep_depths, default=-1) + 1

    return depth

def main():
    parser = argparse.ArgumentParser(description='Topological sort for migration order')
    parser.add_argument('--graph', required=True, help='Dependency graph JSON')
    parser.add_argument('--communities', required=True, help='Communities JSON')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    # Load inputs
    with open(args.graph, 'r') as f:
        dep_graph = json.load(f)

    with open(args.communities, 'r') as f:
        communities_data = json.load(f)
        communities = communities_data['communities']

    # Build community graph
    community_graph = build_graph_from_communities(communities, dep_graph)

    print(f"Community graph: {len(community_graph)} communities")

    # Topological sort
    try:
        order = topological_sort(community_graph)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Assign depth levels
    depths = assign_depth(order, community_graph)

    # Build output
    migration_order = []
    for i, community_id in enumerate(order):
        # Find community details
        community = next((c for c in communities if c['id'] == community_id), None)

        migration_order.append({
            'module_id': community_id,
            'name': community['name'] if community else community_id,
            'size': community['size'] if community else 0,
            'depth': depths[community_id],
            'position': i
        })

    result = {
        'order': migration_order,
        'total_modules': len(migration_order),
        'max_depth': max(depths.values()) if depths else 0
    }

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    print(f"Migration order computed: {len(order)} modules")
    print(f"Max depth: {result['max_depth']}")

if __name__ == '__main__':
    main()

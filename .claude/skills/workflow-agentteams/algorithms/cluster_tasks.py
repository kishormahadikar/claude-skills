#!/usr/bin/env python3
"""
Task Decomposition & Role Discovery via Graph Clustering

Uses Louvain community detection to identify natural role clusters
from task dependency graphs.
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Any

try:
    import networkx as nx
    from networkx.algorithms import community
except ImportError:
    print("ERROR: networkx not installed. Run: pip install networkx", file=sys.stderr)
    sys.exit(1)


def cluster_tasks(graph_path: str, output_path: str, method: str = 'louvain') -> Dict[str, Any]:
    """
    Cluster task graph into role groups using community detection.

    Args:
        graph_path: Path to task-graph.json
        output_path: Path to write clusters.json
        method: 'louvain' or 'label_propagation'

    Returns:
        Dictionary with clusters and modularity score
    """
    # Load task graph
    with open(graph_path) as f:
        graph_data = json.load(f)

    # Build directed graph
    G = nx.DiGraph()
    for node in graph_data['nodes']:
        G.add_node(node['id'], **node)

    for edge in graph_data['edges']:
        # Convert strength to weight
        weight = 0.8 if edge['strength'] == 'strong' else 0.2
        G.add_edge(edge['from'], edge['to'], weight=weight)

    # Convert to undirected for community detection
    G_undirected = G.to_undirected()

    # Apply community detection algorithm
    if method == 'louvain':
        communities = community.louvain_communities(G_undirected, seed=42)
    elif method == 'label_propagation':
        communities = community.label_propagation_communities(G_undirected)
    else:
        raise ValueError(f"Unknown method: {method}")

    # Build cluster output
    clusters = []
    for i, comm in enumerate(communities):
        node_ids = list(comm)

        # Get node details
        nodes_detail = []
        for node_id in node_ids:
            node_data = G.nodes[node_id]
            nodes_detail.append({
                "id": node_id,
                "description": node_data.get('description', ''),
                "complexity": node_data.get('estimated_complexity', 0)
            })

        cluster = {
            "cluster_id": f"cluster_{i}",
            "node_count": len(comm),
            "nodes": nodes_detail,
            "coupling_to_others": {}
        }

        # Calculate coupling to other clusters
        for j, other_comm in enumerate(communities):
            if i != j:
                # Count edges between clusters
                edges_between = 0
                total_weight = 0.0

                for n1 in comm:
                    for n2 in other_comm:
                        if G.has_edge(n1, n2):
                            edges_between += 1
                            total_weight += G[n1][n2].get('weight', 0.5)
                        elif G.has_edge(n2, n1):
                            edges_between += 1
                            total_weight += G[n2][n1].get('weight', 0.5)

                if edges_between > 0:
                    # Average coupling strength
                    avg_coupling = total_weight / edges_between
                    cluster["coupling_to_others"][f"cluster_{j}"] = round(avg_coupling, 2)

        clusters.append(cluster)

    # Calculate modularity (quality metric)
    modularity_score = community.modularity(G_undirected, communities)

    # Calculate overall coupling statistics
    all_couplings = []
    for cluster in clusters:
        all_couplings.extend(cluster["coupling_to_others"].values())

    avg_coupling = sum(all_couplings) / len(all_couplings) if all_couplings else 0.0
    max_coupling = max(all_couplings) if all_couplings else 0.0

    # Topology recommendation
    if avg_coupling > 0.6:
        topology_hint = "hub_and_spoke"
        reason = "High average coupling (>0.6) suggests need for central coordination"
    elif avg_coupling < 0.3:
        topology_hint = "peer_to_peer"
        reason = "Low average coupling (<0.3) indicates independent work"
    else:
        topology_hint = "adaptive"
        reason = "Medium coupling - start flat, adapt at runtime"

    output = {
        "clusters": clusters,
        "modularity": round(modularity_score, 3),
        "method": method,
        "statistics": {
            "num_clusters": len(clusters),
            "avg_coupling": round(avg_coupling, 2),
            "max_coupling": round(max_coupling, 2)
        },
        "topology_recommendation": {
            "initial_structure": topology_hint,
            "reason": reason
        }
    }

    # Write output
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    return output


def generate_role_names(clusters: List[Dict[str, Any]], task_objective: str) -> List[Dict[str, Any]]:
    """
    Generate human-readable role names for clusters.

    For now, uses simple heuristics. In real implementation,
    would use LLM to generate semantic role names.
    """
    roles = []

    for cluster in clusters:
        # Simple naming: take first node's description keywords
        if cluster['nodes']:
            first_node = cluster['nodes'][0]['description']
            # Extract key action words
            role_name = f"Specialist {cluster['cluster_id']}"
        else:
            role_name = f"Agent {cluster['cluster_id']}"

        roles.append({
            "cluster_id": cluster['cluster_id'],
            "role_name": role_name,
            "subtasks": [node['id'] for node in cluster['nodes']],
            "coupling_to_others": cluster['coupling_to_others']
        })

    return roles


def main():
    parser = argparse.ArgumentParser(
        description="Cluster task graph into role groups"
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Path to task-graph.json'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Path to write clusters.json'
    )
    parser.add_argument(
        '--method',
        default='louvain',
        choices=['louvain', 'label_propagation'],
        help='Community detection algorithm'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Print detailed output'
    )

    args = parser.parse_args()

    # Run clustering
    result = cluster_tasks(args.input, args.output, args.method)

    if args.verbose:
        print(f"✓ Clustered {len(result['clusters'])} role groups")
        print(f"  Modularity: {result['modularity']}")
        print(f"  Avg coupling: {result['statistics']['avg_coupling']}")
        print(f"  Topology hint: {result['topology_recommendation']['initial_structure']}")
        print(f"  Reason: {result['topology_recommendation']['reason']}")

    return 0


if __name__ == '__main__':
    sys.exit(main())

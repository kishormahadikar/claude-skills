#!/usr/bin/env python3
"""
Louvain community detection algorithm.

Finds natural module boundaries by maximizing graph modularity:
Q = Σ[Aᵢⱼ - (kᵢkⱼ/2m)] for nodes in same community

Where:
- Aᵢⱼ = adjacency matrix (1 if edge exists, 0 otherwise)
- kᵢ = degree of node i
- m = total edges

Two-phase iterative algorithm:
1. Greedy local moves (maximize modularity gain)
2. Aggregate communities into super-nodes
"""

import argparse
import json
import sys
from typing import Dict, List, Set, Tuple
from collections import defaultdict

class LouvainCommunity:
    def __init__(self, graph: Dict[str, List[str]]):
        """
        Initialize Louvain algorithm.

        Args:
            graph: Adjacency list {node_id: [neighbor_ids]}
        """
        self.graph = graph
        self.nodes = list(graph.keys())
        self.n_nodes = len(self.nodes)

        # Calculate total edges
        self.total_edges = sum(len(neighbors) for neighbors in graph.values()) / 2
        self.m = self.total_edges

        # Node degrees
        self.degrees = {node: len(neighbors) for node, neighbors in graph.items()}

        # Community assignments (initially each node is its own community)
        self.communities = {node: node for node in self.nodes}

    def modularity_gain(self, node: str, target_community: str) -> float:
        """
        Calculate modularity gain if node moves to target_community.

        ΔQ = [Σᵢₙ + kᵢ,ᵢₙ / 2m] - [(Σₜₒₜ + kᵢ) / 2m]² - [Σᵢₙ / 2m - (Σₜₒₜ / 2m)² - (kᵢ / 2m)²]

        Simplified:
        ΔQ = (edges_to_community - expected_edges) / m
        """
        if self.m == 0:
            return 0.0

        # Edges from node to target community
        edges_to_community = sum(
            1 for neighbor in self.graph.get(node, [])
            if self.communities.get(neighbor) == target_community
        )

        # Degree of node
        k_i = self.degrees.get(node, 0)

        # Total degree of target community
        k_tot = sum(
            self.degrees.get(n, 0)
            for n in self.nodes
            if self.communities.get(n) == target_community
        )

        # Modularity gain
        gain = (edges_to_community / self.m) - (k_i * k_tot / (2 * self.m * self.m))

        return gain

    def get_neighbor_communities(self, node: str) -> Set[str]:
        """Get communities of neighboring nodes."""
        communities = set()
        for neighbor in self.graph.get(node, []):
            communities.add(self.communities[neighbor])
        return communities

    def phase1_local_moves(self) -> bool:
        """
        Phase 1: Greedy local moves to maximize modularity.

        Returns:
            True if any node moved, False otherwise
        """
        improved = False

        for node in self.nodes:
            current_community = self.communities[node]
            best_community = current_community
            best_gain = 0.0

            # Try moving to each neighbor's community
            neighbor_communities = self.get_neighbor_communities(node)

            for target_community in neighbor_communities:
                if target_community == current_community:
                    continue

                gain = self.modularity_gain(node, target_community)

                if gain > best_gain:
                    best_gain = gain
                    best_community = target_community

            # Move if gain is positive
            if best_gain > 0:
                self.communities[node] = best_community
                improved = True

        return improved

    def phase2_aggregate(self) -> Dict[str, List[str]]:
        """
        Phase 2: Aggregate communities into super-nodes.

        Returns:
            New graph with communities as nodes
        """
        # Group nodes by community
        community_nodes = defaultdict(list)
        for node, community in self.communities.items():
            community_nodes[community].append(node)

        # Build super-graph
        super_graph = {}

        for community, nodes in community_nodes.items():
            # Find all edges from this community to other communities
            neighbor_communities = set()

            for node in nodes:
                for neighbor in self.graph.get(node, []):
                    neighbor_community = self.communities[neighbor]
                    if neighbor_community != community:
                        neighbor_communities.add(neighbor_community)

            super_graph[community] = list(neighbor_communities)

        return super_graph

    def calculate_modularity(self) -> float:
        """
        Calculate current modularity Q.

        Q = Σ[Aᵢⱼ - (kᵢkⱼ/2m)] / 2m for nodes i,j in same community
        """
        if self.m == 0:
            return 0.0

        Q = 0.0

        for node_i in self.nodes:
            community_i = self.communities[node_i]
            k_i = self.degrees[node_i]

            for node_j in self.nodes:
                community_j = self.communities[node_j]

                if community_i != community_j:
                    continue

                # Check if edge exists
                A_ij = 1 if node_j in self.graph.get(node_i, []) else 0

                k_j = self.degrees[node_j]

                Q += A_ij - (k_i * k_j) / (2 * self.m)

        Q = Q / (2 * self.m)

        return Q

    def detect_communities(self, max_iterations: int = 10) -> Tuple[Dict[str, str], float]:
        """
        Run Louvain algorithm until convergence.

        Args:
            max_iterations: Maximum iterations

        Returns:
            (community_assignments, final_modularity)
        """
        for iteration in range(max_iterations):
            # Phase 1: Local moves
            improved = self.phase1_local_moves()

            if not improved:
                break

            # Phase 2: Aggregate (build super-graph)
            super_graph = self.phase2_aggregate()

            # Update graph to super-graph for next iteration
            self.graph = super_graph
            self.nodes = list(super_graph.keys())
            self.n_nodes = len(self.nodes)

            # Recalculate degrees
            self.degrees = {node: len(neighbors) for node, neighbors in super_graph.items()}

            # Reset communities for super-graph
            old_communities = self.communities
            self.communities = {node: node for node in self.nodes}

        # Calculate final modularity
        modularity = self.calculate_modularity()

        return self.communities, modularity

def build_graph_from_dependency_graph(dep_graph: Dict) -> Dict[str, List[str]]:
    """
    Convert dependency graph to adjacency list.

    Args:
        dep_graph: {nodes: [...], edges: [...]}

    Returns:
        Adjacency list {node_id: [neighbor_ids]}
    """
    graph = defaultdict(list)

    # Initialize all nodes
    for node in dep_graph.get('nodes', []):
        node_id = node['id']
        graph[node_id] = []

    # Add edges
    for edge in dep_graph.get('edges', []):
        from_node = edge['from']
        to_node = edge['to']

        # Undirected graph (for community detection)
        if to_node not in graph[from_node]:
            graph[from_node].append(to_node)
        if from_node not in graph[to_node]:
            graph[to_node].append(from_node)

    return dict(graph)

def main():
    parser = argparse.ArgumentParser(description='Louvain community detection')
    parser.add_argument('--graph', required=True, help='Dependency graph JSON file')
    parser.add_argument('--output', required=True, help='Output JSON file')
    parser.add_argument('--max-iterations', type=int, default=10, help='Max iterations')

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

    # Run Louvain
    louvain = LouvainCommunity(graph)
    communities, modularity = louvain.detect_communities(max_iterations=args.max_iterations)

    # Group by community
    community_groups = defaultdict(list)
    for node, community in communities.items():
        community_groups[community].append(node)

    # Build output
    community_list = []
    for i, (community_id, nodes) in enumerate(community_groups.items()):
        community_list.append({
            'id': f'community_{i}',
            'name': f'module_{i}',
            'nodes': nodes,
            'size': len(nodes),
            'modularity': modularity
        })

    result = {
        'communities': community_list,
        'modularity_score': modularity,
        'num_communities': len(community_list)
    }

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    print(f"Detected {len(community_list)} communities, modularity: {modularity:.3f}")

if __name__ == '__main__':
    main()

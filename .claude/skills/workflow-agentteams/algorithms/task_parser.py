#!/usr/bin/env python3
"""
Task Parser - Decompose user task into dependency graph

Uses LLM to break task into subtasks and identify dependencies.
"""

import json
import sys
import argparse
from typing import Dict, List, Any


def parse_task_to_graph(task_description: str, output_path: str) -> Dict[str, Any]:
    """
    Parse task description into dependency graph structure.

    This is a placeholder that generates the expected JSON schema.
    The actual implementation would call an LLM to decompose the task.

    Args:
        task_description: User's task description
        output_path: Path to write task-graph.json

    Returns:
        Task graph structure
    """
    # TODO: In real implementation, this would:
    # 1. Call LLM (Opus) with task decomposition prompt
    # 2. Parse LLM response into subtasks
    # 3. For each pair of subtasks, determine dependency
    # 4. Classify dependency strength (strong/weak)

    # For now, create template structure
    graph = {
        "task_objective": task_description,
        "nodes": [
            {
                "id": "task_0",
                "description": "Example subtask - replace with actual decomposition",
                "estimated_complexity": 50
            }
        ],
        "edges": [
            # {
            #     "from": "task_0",
            #     "to": "task_1",
            #     "strength": "strong"  # or "weak"
            # }
        ],
        "metadata": {
            "decomposition_method": "llm_opus",
            "total_subtasks": 1
        }
    }

    # Write output
    with open(output_path, 'w') as f:
        json.dump(graph, f, indent=2)

    return graph


def calculate_task_features(graph: Dict[str, Any], output_path: str) -> Dict[str, Any]:
    """
    Calculate features from task graph for pattern learning.

    Args:
        graph: Task dependency graph
        output_path: Path to write task-features.json

    Returns:
        Task features
    """
    nodes = graph.get('nodes', [])
    edges = graph.get('edges', [])

    num_subtasks = len(nodes)

    # Calculate coupling metrics
    if edges:
        strong_edges = sum(1 for e in edges if e.get('strength') == 'strong')
        weak_edges = len(edges) - strong_edges

        # Average coupling: weighted by strength
        total_possible_edges = num_subtasks * (num_subtasks - 1)
        if total_possible_edges > 0:
            avg_coupling = (strong_edges * 0.8 + weak_edges * 0.2) / total_possible_edges
            max_coupling = 0.8 if strong_edges > 0 else (0.2 if weak_edges > 0 else 0.0)
        else:
            avg_coupling = 0.0
            max_coupling = 0.0
    else:
        avg_coupling = 0.0
        max_coupling = 0.0

    # Complexity score (average of node complexities)
    complexities = [node.get('estimated_complexity', 50) for node in nodes]
    complexity_score = sum(complexities) / len(complexities) if complexities else 50

    # Parallelizability: ratio of nodes with no incoming edges
    nodes_with_deps = set(edge['to'] for edge in edges)
    independent_nodes = num_subtasks - len(nodes_with_deps)
    parallelizability = independent_nodes / num_subtasks if num_subtasks > 0 else 1.0

    features = {
        "num_subtasks": num_subtasks,
        "avg_coupling": round(avg_coupling, 2),
        "max_coupling": round(max_coupling, 2),
        "complexity_score": round(complexity_score, 1),
        "parallelizability": round(parallelizability, 2),
        "domain": "general"  # Could be inferred from task description
    }

    # Write output
    with open(output_path, 'w') as f:
        json.dump(features, f, indent=2)

    return features


def main():
    parser = argparse.ArgumentParser(
        description="Parse task into dependency graph"
    )
    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Parse command
    parse_parser = subparsers.add_parser('parse', help='Parse task description')
    parse_parser.add_argument('--task', required=True, help='Task description')
    parse_parser.add_argument('--output', required=True, help='Path to save task-graph.json')

    # Features command
    features_parser = subparsers.add_parser('features', help='Calculate task features')
    features_parser.add_argument('--graph', required=True, help='Path to task-graph.json')
    features_parser.add_argument('--output', required=True, help='Path to save task-features.json')

    parser.add_argument('--verbose', action='store_true', help='Print detailed output')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Execute command
    if args.command == 'parse':
        graph = parse_task_to_graph(args.task, args.output)

        if args.verbose:
            print(f"✓ Task parsed: {args.output}")
            print(f"  Subtasks: {len(graph['nodes'])}")
            print(f"  Dependencies: {len(graph['edges'])}")

    elif args.command == 'features':
        with open(args.graph) as f:
            graph = json.load(f)

        features = calculate_task_features(graph, args.output)

        if args.verbose:
            print(f"✓ Features calculated: {args.output}")
            print(f"  Subtasks: {features['num_subtasks']}")
            print(f"  Avg coupling: {features['avg_coupling']}")
            print(f"  Complexity: {features['complexity_score']}")
            print(f"  Parallelizability: {features['parallelizability']:.0%}")

    return 0


if __name__ == '__main__':
    sys.exit(main())

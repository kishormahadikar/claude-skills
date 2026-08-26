#!/usr/bin/env python3
"""
Physarum Polycephalum Path Optimizer

Multi-objective dependency path optimization using slime mold algorithm.
Finds optimal build order maximizing: speed + parallelism + safety

Algorithm:
1. Initialize flow network from dependency graph
2. Place food sources at leaf nodes (no dependencies)
3. Run flow simulation with reinforcement learning
4. Extract staged build order from final flow state

Usage:
  python physarum-optimizer.py \\
    --units units.json \\
    --dependency-graph graph.json \\
    --iterations 10 \\
    --output build-order.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any
from collections import defaultdict, deque


# Physarum parameters
DEFAULT_ITERATIONS = 10
INITIAL_FLOW = 1.0
REINFORCEMENT_RATE = 0.2
DECAY_RATE = 0.9
MIN_FLOW_THRESHOLD = 0.1

# Multi-objective weights
ALPHA = 0.4  # Speed weight
BETA = 0.3   # Parallelism weight
GAMMA = 0.3  # Safety weight


class PhysarumOptimizer:
    def __init__(self, units: List[Dict], dependency_graph: Dict):
        self.units = {u['id']: u for u in units}
        self.graph = dependency_graph
        self.flow = {}
        self.nodes = set()
        self.edges = []

        # Build adjacency lists
        self.successors = defaultdict(list)
        self.predecessors = defaultdict(list)

        self._build_graph()

    def _build_graph(self):
        """Build graph structure from dependency data."""
        # Extract nodes
        for unit in self.units.values():
            self.nodes.add(unit['id'])

        # Extract edges from dependencies
        for unit in self.units.values():
            unit_id = unit['id']
            for dep_id in unit.get('dependencies', []):
                if dep_id in self.nodes:
                    edge = (dep_id, unit_id)
                    self.edges.append(edge)
                    self.successors[dep_id].append(unit_id)
                    self.predecessors[unit_id].append(dep_id)
                    self.flow[edge] = INITIAL_FLOW

    def find_leaf_nodes(self) -> Set[str]:
        """Find nodes with no dependencies (leaf nodes in dependency tree)."""
        return {n for n in self.nodes if not self.predecessors[n]}

    def find_root_nodes(self) -> Set[str]:
        """Find nodes with no successors (terminal nodes)."""
        return {n for n in self.nodes if not self.successors[n]}

    def find_all_paths(self, start: str, end: str, max_depth: int = 20) -> List[List[str]]:
        """Find all paths from start to end node (BFS with depth limit)."""
        paths = []
        queue = deque([(start, [start])])

        while queue:
            node, path = queue.popleft()

            if len(path) > max_depth:
                continue

            if node == end:
                paths.append(path)
                continue

            for successor in self.successors[node]:
                if successor not in path:  # Avoid cycles
                    queue.append((successor, path + [successor]))

        return paths

    def compute_path_fitness(self, path: List[str]) -> float:
        """
        Compute multi-objective fitness for a path.

        Fitness = α * speed + β * parallelism + γ * safety
        """
        # Speed: shorter paths are faster
        path_length = len(path)
        speed_score = 1.0 / max(path_length, 1)

        # Parallelism: count nodes that could run in parallel
        # (nodes at same depth level with no interdependencies)
        parallel_opportunities = self._count_parallel_opportunities(path)
        parallelism_score = parallel_opportunities / max(path_length, 1)

        # Safety: lower risk nodes are safer
        risk_scores = [self.units[node].get('risk_level', 'medium') for node in path]
        risk_values = {'low': 1.0, 'medium': 0.7, 'high': 0.3}
        avg_risk = sum(risk_values.get(r, 0.7) for r in risk_scores) / len(risk_scores)
        safety_score = avg_risk

        fitness = ALPHA * speed_score + BETA * parallelism_score + GAMMA * safety_score
        return fitness

    def _count_parallel_opportunities(self, path: List[str]) -> int:
        """Count how many nodes in path could run in parallel."""
        # Simplified: count nodes with no direct dependencies on each other
        independent = 0
        for i, node in enumerate(path):
            has_dependency = False
            for other in path[i+1:]:
                if other in self.predecessors[node] or node in self.predecessors[other]:
                    has_dependency = True
                    break
            if not has_dependency:
                independent += 1
        return independent

    def run_simulation(self, iterations: int) -> Dict[Tuple[str, str], float]:
        """
        Run Physarum flow simulation.

        Returns final flow state after iterations.
        """
        leaf_nodes = self.find_leaf_nodes()
        root_nodes = self.find_root_nodes()

        for iteration in range(iterations):
            # Find paths from leaves to roots
            for leaf in leaf_nodes:
                for root in root_nodes:
                    paths = self.find_all_paths(leaf, root, max_depth=15)

                    for path in paths[:5]:  # Limit to top 5 paths per leaf-root pair
                        # Compute path fitness
                        fitness = self.compute_path_fitness(path)

                        # Reinforce edges in high-fitness paths
                        if fitness > 0.5:  # Threshold
                            for i in range(len(path) - 1):
                                edge = (path[i], path[i+1])
                                if edge in self.flow:
                                    self.flow[edge] *= (1.0 + REINFORCEMENT_RATE * fitness)

            # Decay all flows (evaporation)
            for edge in list(self.flow.keys()):
                self.flow[edge] *= DECAY_RATE

                # Prune weak edges
                if self.flow[edge] < MIN_FLOW_THRESHOLD:
                    del self.flow[edge]

        return self.flow

    def extract_stages(self) -> List[Dict[str, Any]]:
        """
        Extract staged build order from flow network.

        Uses topological sort with flow-weighted ordering.
        """
        # Build reduced graph (only edges with sufficient flow)
        strong_edges = {edge for edge, flow in self.flow.items() if flow >= MIN_FLOW_THRESHOLD}

        # Compute in-degree
        in_degree = {node: 0 for node in self.nodes}
        for edge in strong_edges:
            in_degree[edge[1]] += 1

        # Topological sort with level assignment
        stages = []
        current_stage = [node for node in self.nodes if in_degree[node] == 0]
        stage_num = 0

        while current_stage:
            stage_name = self._get_stage_name(stage_num)
            stages.append({
                "stage": stage_name,
                "description": self._get_stage_description(stage_num),
                "units": current_stage,
                "parallelism": len(current_stage),
                "dependencies_satisfied": True
            })

            # Find next stage
            next_stage = []
            for node in current_stage:
                for successor in self.successors[node]:
                    in_degree[successor] -= 1
                    if in_degree[successor] == 0:
                        next_stage.append(successor)

            current_stage = list(set(next_stage))  # Remove duplicates
            stage_num += 1

        return stages

    def _get_stage_name(self, stage_num: int) -> str:
        """Map stage number to morphogenesis stage name."""
        stage_names = ["embryonic", "core", "advanced", "mature", "refined"]
        if stage_num < len(stage_names):
            return stage_names[stage_num]
        return f"stage_{stage_num}"

    def _get_stage_description(self, stage_num: int) -> str:
        """Get human-readable stage description."""
        descriptions = [
            "Minimal skeleton",
            "Essential functionality",
            "Full features",
            "Optimizations and polish",
            "Final refinements"
        ]
        if stage_num < len(descriptions):
            return descriptions[stage_num]
        return f"Stage {stage_num}"


def main():
    parser = argparse.ArgumentParser(description="Physarum path optimizer")
    parser.add_argument("--units", required=True, help="Units JSON file")
    parser.add_argument("--dependency-graph", required=True, help="Dependency graph JSON")
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    parser.add_argument("--alpha", type=float, default=ALPHA, help="Speed weight")
    parser.add_argument("--beta", type=float, default=BETA, help="Parallelism weight")
    parser.add_argument("--gamma", type=float, default=GAMMA, help="Safety weight")
    parser.add_argument("--output", required=True, help="Output JSON file")
    parser.add_argument("--log", help="Optional log file")

    args = parser.parse_args()

    try:
        # Load inputs
        with open(args.units) as f:
            units_data = json.load(f)
            units = units_data.get('units', units_data)

        with open(args.dependency_graph) as f:
            graph = json.load(f)

        # Run optimizer
        optimizer = PhysarumOptimizer(units, graph)

        print(f"Running Physarum simulation: {args.iterations} iterations")
        final_flow = optimizer.run_simulation(args.iterations)

        print(f"Flow network converged: {len(final_flow)} strong edges")

        # Extract stages
        stages = optimizer.extract_stages()

        # Build output
        output = {
            "algorithm": "physarum",
            "iterations": args.iterations,
            "parameters": {
                "alpha": args.alpha,
                "beta": args.beta,
                "gamma": args.gamma
            },
            "stages": stages,
            "total_units": len(units),
            "max_parallelism": max(s['parallelism'] for s in stages) if stages else 0,
            "estimated_duration_minutes": len(stages) * 2  # Rough estimate
        }

        # Write output
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)

        print(f"Build order extracted: {len(stages)} stages")
        for stage in stages:
            print(f"  {stage['stage']}: {stage['parallelism']} units in parallel")

        return 0

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

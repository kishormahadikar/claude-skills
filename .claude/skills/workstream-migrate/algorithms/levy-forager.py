#!/usr/bin/env python3
"""
Lévy Flight random walk for efficient codebase coverage.

Uses heavy-tailed distribution P(l) ∝ l^(-μ) where μ ≈ 2.0
Proven optimal for sparse search spaces (Nature 2008).

Short jumps (same directory): 60% probability
Long jumps (distant directory): 40% probability
"""

import argparse
import json
import random
import sys
from pathlib import Path
from typing import List, Set, Tuple
import math

def levy_flight_step(current_pos: int, max_pos: int, mu: float = 2.0) -> int:
    """
    Generate next position using Lévy flight distribution.

    Args:
        current_pos: Current position in file list
        max_pos: Maximum position (len(files) - 1)
        mu: Power law exponent (default 2.0)

    Returns:
        Next position
    """
    # Generate random jump distance from power law distribution
    # P(l) ∝ l^(-μ)

    # Use inverse transform sampling
    u = random.random()

    # Avoid u=0 which causes issues
    u = max(u, 1e-10)

    # Jump distance: l = (1 - u)^(-1/(μ-1))
    if mu > 1:
        jump = int((1 - u) ** (-1.0 / (mu - 1)))
    else:
        jump = 1

    # Cap jump distance to file list size
    jump = min(jump, max_pos)

    # Random direction
    direction = 1 if random.random() < 0.5 else -1

    # Calculate next position
    next_pos = current_pos + (direction * jump)

    # Wrap around
    next_pos = next_pos % (max_pos + 1)

    return next_pos

def calculate_coverage(visited: Set[int], total: int) -> float:
    """Calculate coverage percentage."""
    return len(visited) / total if total > 0 else 0.0

def levy_flight_walk(
    files: List[str],
    max_samples: int = 200,
    target_coverage: float = 0.85,
    mu: float = 2.0
) -> List[str]:
    """
    Perform Lévy flight random walk over file list.

    Args:
        files: List of file paths
        max_samples: Maximum files to sample
        target_coverage: Stop when this coverage reached
        mu: Power law exponent

    Returns:
        List of sampled files
    """
    if not files:
        return []

    n_files = len(files)
    visited = set()
    sampled = []

    # Start at random position
    pos = random.randint(0, n_files - 1)

    for step in range(max_samples):
        # Visit current position
        if pos not in visited:
            visited.add(pos)
            sampled.append(files[pos])

        # Check coverage
        coverage = calculate_coverage(visited, n_files)
        if coverage >= target_coverage:
            break

        # Generate next position via Lévy flight
        pos = levy_flight_step(pos, n_files - 1, mu)

    return sampled

def partition_files_by_region(
    files: List[str],
    num_regions: int
) -> List[List[str]]:
    """
    Partition files into regions for parallel foraging.

    Strategy: Group by directory first, then distribute evenly.
    """
    if num_regions <= 1:
        return [files]

    # Group by directory
    dir_groups = {}
    for f in files:
        dir_name = str(Path(f).parent)
        if dir_name not in dir_groups:
            dir_groups[dir_name] = []
        dir_groups[dir_name].append(f)

    # Sort directories by file count (descending)
    sorted_dirs = sorted(dir_groups.items(), key=lambda x: len(x[1]), reverse=True)

    # Distribute into regions using round-robin
    regions = [[] for _ in range(num_regions)]
    region_idx = 0

    for dir_name, dir_files in sorted_dirs:
        regions[region_idx].extend(dir_files)
        region_idx = (region_idx + 1) % num_regions

    return regions

def main():
    parser = argparse.ArgumentParser(description='Lévy flight foraging')
    parser.add_argument('--files', required=True, help='JSON file with file list')
    parser.add_argument('--region-id', type=int, default=0, help='Region ID (for parallel foraging)')
    parser.add_argument('--num-regions', type=int, default=1, help='Total number of regions')
    parser.add_argument('--max-samples', type=int, default=200, help='Max files to sample')
    parser.add_argument('--target-coverage', type=float, default=0.85, help='Target coverage (0-1)')
    parser.add_argument('--mu', type=float, default=2.0, help='Power law exponent')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    # Load file list
    with open(args.files, 'r') as f:
        data = json.load(f)
        all_files = data.get('files', [])

    if not all_files:
        print("No files to sample", file=sys.stderr)
        sys.exit(1)

    # Partition into regions
    regions = partition_files_by_region(all_files, args.num_regions)

    if args.region_id >= len(regions):
        print(f"Region ID {args.region_id} out of range", file=sys.stderr)
        sys.exit(1)

    region_files = regions[args.region_id]

    print(f"Region {args.region_id}: {len(region_files)} files")

    # Perform Lévy flight walk
    sampled = levy_flight_walk(
        region_files,
        max_samples=args.max_samples,
        target_coverage=args.target_coverage,
        mu=args.mu
    )

    coverage = len(sampled) / len(region_files) if region_files else 0.0

    # Output
    result = {
        'region_id': args.region_id,
        'total_files': len(region_files),
        'sampled_files': len(sampled),
        'coverage': coverage,
        'files': sampled
    }

    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    print(f"Sampled {len(sampled)} files, coverage: {coverage:.1%}")

if __name__ == '__main__':
    main()

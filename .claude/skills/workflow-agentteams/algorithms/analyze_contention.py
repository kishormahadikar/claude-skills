#!/usr/bin/env python3
"""
Contention Analysis - Detect when coordinator spawning is needed

Analyzes message patterns to calculate contention score and
recommend topology evolution.
"""

import json
import sys
import argparse
from datetime import datetime
from typing import Dict, List, Any
from collections import defaultdict


def parse_iso_timestamp(ts: str) -> datetime:
    """Parse ISO 8601 timestamp."""
    # Handle both with and without microseconds
    for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S%z']:
        try:
            return datetime.strptime(ts.replace('+00:00', 'Z'), fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse timestamp: {ts}")


def calculate_contention(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate contention score from message patterns.

    High contention indicators:
    - Many BLOCKED messages
    - Many REQUEST messages between same agent pairs (bottleneck)
    - Circular request patterns
    - Long wait times

    Returns:
        Dictionary with contention score and breakdown
    """
    if not messages:
        return {
            "contention_score": 0.0,
            "blocked_count": 0,
            "request_pairs": {},
            "circular_patterns": [],
            "recommendation": "none"
        }

    # Count message types
    blocked_count = 0
    request_count = 0
    request_pairs = defaultdict(int)
    agent_requests = defaultdict(list)  # Track who requests from whom

    for msg in messages:
        msg_type = msg.get('type', '')
        from_agent = msg.get('from', '')
        to_agent = msg.get('to', '')

        if msg_type == 'BLOCKED':
            blocked_count += 1
        elif msg_type == 'REQUEST':
            request_count += 1
            # Create sorted pair key (order independent)
            pair = tuple(sorted([from_agent, to_agent]))
            request_pairs[pair] += 1
            # Track directed requests for circular detection
            agent_requests[from_agent].append(to_agent)

    # Detect circular request patterns
    circular_patterns = detect_circular_requests(agent_requests)

    # Calculate contention components
    total_messages = len(messages)

    # 1. Blocked ratio (weight: 0.4)
    blocked_ratio = blocked_count / total_messages if total_messages > 0 else 0

    # 2. Repeated request pairs (weight: 0.3)
    # High repetition = agents repeatedly asking same pair = bottleneck
    repeat_requests = sum(1 for count in request_pairs.values() if count > 3)
    repeat_ratio = repeat_requests / max(len(request_pairs), 1)

    # 3. Circular patterns (weight: 0.3)
    circular_ratio = len(circular_patterns) / max(len(set(msg.get('from') for msg in messages)), 1)

    # Combined contention score
    contention_score = (
        blocked_ratio * 0.4 +
        repeat_ratio * 0.3 +
        circular_ratio * 0.3
    )
    contention_score = min(contention_score, 1.0)

    # Determine recommendation
    if contention_score > 0.4:
        recommendation = "spawn_coordinator"
        reason = f"High contention (score: {contention_score:.2f})"
    elif contention_score > 0.25:
        recommendation = "monitor"
        reason = f"Medium contention (score: {contention_score:.2f}) - watch closely"
    else:
        recommendation = "none"
        reason = f"Low contention (score: {contention_score:.2f}) - peer structure working"

    # Find most contentious agent pairs
    hotspots = sorted(
        request_pairs.items(),
        key=lambda x: x[1],
        reverse=True
    )[:3]

    return {
        "contention_score": round(contention_score, 2),
        "blocked_count": blocked_count,
        "request_count": request_count,
        "repeat_request_pairs": repeat_requests,
        "circular_patterns": circular_patterns,
        "hotspots": [
            {"agents": list(pair), "request_count": count}
            for pair, count in hotspots
        ],
        "recommendation": recommendation,
        "reason": reason,
        "breakdown": {
            "blocked_contribution": round(blocked_ratio * 0.4, 2),
            "repeat_contribution": round(repeat_ratio * 0.3, 2),
            "circular_contribution": round(circular_ratio * 0.3, 2)
        }
    }


def detect_circular_requests(agent_requests: Dict[str, List[str]]) -> List[List[str]]:
    """
    Detect circular request patterns.

    Example: A requests B, B requests C, C requests A = circular

    Returns:
        List of circular paths found
    """
    circular_patterns = []

    # Build graph of requests
    def find_cycles_from(start, current, path, visited):
        if current == start and len(path) > 1:
            circular_patterns.append(path[:])
            return

        if current in visited:
            return

        visited.add(current)

        for next_agent in agent_requests.get(current, []):
            find_cycles_from(start, next_agent, path + [next_agent], visited)

        visited.remove(current)

    # Try finding cycles from each agent
    checked = set()
    for agent in agent_requests.keys():
        if agent not in checked:
            find_cycles_from(agent, agent, [agent], set())
            checked.add(agent)

    # Deduplicate (A->B->A same as B->A->B)
    unique_patterns = []
    seen_sets = set()
    for pattern in circular_patterns:
        pattern_set = frozenset(pattern)
        if pattern_set not in seen_sets and len(pattern) >= 3:
            unique_patterns.append(pattern)
            seen_sets.add(pattern_set)

    return unique_patterns[:5]  # Return top 5


def analyze_coordinator_load(messages: List[Dict[str, Any]], coordinator_id: str) -> Dict[str, Any]:
    """
    Analyze coordinator message load to detect if split needed.

    Returns:
        Recommendation for coordinator split
    """
    coordinator_messages = [
        msg for msg in messages
        if msg.get('from') == coordinator_id or msg.get('to') == coordinator_id
    ]

    if not coordinator_messages:
        return {"recommendation": "none", "reason": "No coordinator messages"}

    message_rate = len(coordinator_messages) / max(len(messages), 1)

    if message_rate > 0.7:
        return {
            "recommendation": "split_coordinator",
            "reason": f"Coordinator handling {message_rate:.0%} of all messages - bottleneck detected",
            "coordinator_message_count": len(coordinator_messages)
        }
    elif message_rate > 0.5:
        return {
            "recommendation": "monitor",
            "reason": f"Coordinator load at {message_rate:.0%} - approaching bottleneck",
            "coordinator_message_count": len(coordinator_messages)
        }
    else:
        return {
            "recommendation": "none",
            "reason": f"Coordinator load at {message_rate:.0%} - healthy",
            "coordinator_message_count": len(coordinator_messages)
        }


def main():
    parser = argparse.ArgumentParser(
        description="Analyze message contention and recommend topology changes"
    )
    parser.add_argument(
        '--messages',
        required=True,
        help='Path to team-messages.json (Task state)'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Path to write contention-analysis.json'
    )
    parser.add_argument(
        '--coordinator-id',
        help='Optional: Check if coordinator overloaded'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Print detailed output'
    )

    args = parser.parse_args()

    # Load messages
    with open(args.messages) as f:
        data = json.load(f)
        messages = data.get('messages', [])

    # Calculate contention
    analysis = calculate_contention(messages)

    # Check coordinator if specified
    if args.coordinator_id:
        coord_analysis = analyze_coordinator_load(messages, args.coordinator_id)
        analysis['coordinator_analysis'] = coord_analysis

    # Write output
    with open(args.output, 'w') as f:
        json.dump(analysis, f, indent=2)

    if args.verbose:
        print(f"✓ Contention Analysis Complete")
        print(f"  Score: {analysis['contention_score']}")
        print(f"  Recommendation: {analysis['recommendation']}")
        print(f"  Reason: {analysis['reason']}")
        if analysis.get('circular_patterns'):
            print(f"  ⚠ Circular patterns detected: {len(analysis['circular_patterns'])}")

    return 0


if __name__ == '__main__':
    sys.exit(main())

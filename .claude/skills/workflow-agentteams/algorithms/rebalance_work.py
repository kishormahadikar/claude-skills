#!/usr/bin/env python3
"""
Work Rebalancing - Load balancing via work-stealing

Monitors agent queue depths and triggers rebalancing actions:
- Spawn new agent if all overloaded
- Retire agent if idle too long
- Work-stealing recommendations
"""

import json
import sys
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any


def parse_iso_timestamp(ts: str) -> datetime:
    """Parse ISO 8601 timestamp."""
    for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S%z']:
        try:
            return datetime.strptime(ts.replace('+00:00', 'Z'), fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse timestamp: {ts}")


def check_rebalance_needed(workqueue_data: Dict[str, Any], now: datetime = None) -> Dict[str, Any]:
    """
    Analyze work distribution and recommend rebalancing actions.

    Args:
        workqueue_data: Team workqueue Task data
        now: Current timestamp (for testing)

    Returns:
        Rebalancing recommendations
    """
    if now is None:
        now = datetime.utcnow()

    queues = workqueue_data.get('queues', {})

    if not queues:
        return {"actions": [], "reason": "No agents found"}

    actions = []

    # Calculate statistics
    queue_depths = [q['queue_depth'] for q in queues.values()]
    avg_depth = sum(queue_depths) / len(queue_depths)
    max_depth = max(queue_depths)
    min_depth = min(queue_depths)

    # Check 1: All agents overloaded?
    overloaded_threshold = 5
    all_overloaded = all(depth > overloaded_threshold for depth in queue_depths)

    if all_overloaded:
        # Find most overloaded agent to clone
        max_agent = max(queues.items(), key=lambda x: x[1]['queue_depth'])
        actions.append({
            "action": "spawn_new_agent",
            "reason": f"All agents overloaded (min depth: {min_depth})",
            "clone_from": max_agent[0],
            "priority": "high"
        })

    # Check 2: Any agents idle too long?
    idle_threshold = timedelta(minutes=10)

    for agent_id, queue in queues.items():
        if queue['queue_depth'] == 0:
            last_heartbeat = parse_iso_timestamp(queue['last_heartbeat'])
            idle_time = now - last_heartbeat

            if idle_time > idle_threshold:
                actions.append({
                    "action": "retire_agent",
                    "agent_id": agent_id,
                    "reason": f"Idle for {idle_time.seconds // 60} minutes",
                    "priority": "medium"
                })

    # Check 3: Severe imbalance (work-stealing opportunities)
    imbalance_threshold = 3

    overloaded_agents = [
        (agent_id, queue)
        for agent_id, queue in queues.items()
        if queue['queue_depth'] > avg_depth + imbalance_threshold
    ]

    underloaded_agents = [
        (agent_id, queue)
        for agent_id, queue in queues.items()
        if queue['queue_depth'] < avg_depth - 1
    ]

    if overloaded_agents and underloaded_agents:
        # Recommend work-stealing
        for victim_id, victim_queue in overloaded_agents[:3]:  # Top 3
            for thief_id, thief_queue in underloaded_agents[:2]:  # Top 2
                tasks_to_steal = min(
                    victim_queue['queue_depth'] - int(avg_depth),
                    int(avg_depth) - thief_queue['queue_depth']
                )
                tasks_to_steal = max(1, tasks_to_steal)

                actions.append({
                    "action": "work_steal",
                    "from_agent": victim_id,
                    "to_agent": thief_id,
                    "task_count": tasks_to_steal,
                    "reason": f"Balance {victim_id} ({victim_queue['queue_depth']}) -> {thief_id} ({thief_queue['queue_depth']})",
                    "priority": "low"
                })

    # Check 4: Starvation detection
    # Agent with work but no progress in 5+ minutes
    starvation_threshold = timedelta(minutes=5)

    for agent_id, queue in queues.items():
        if queue['queue_depth'] > 0:
            last_heartbeat = parse_iso_timestamp(queue['last_heartbeat'])
            time_since_beat = now - last_heartbeat

            if time_since_beat > starvation_threshold:
                # Check if in_progress task stuck
                if queue.get('in_progress'):
                    actions.append({
                        "action": "check_stuck",
                        "agent_id": agent_id,
                        "reason": f"No heartbeat in {time_since_beat.seconds // 60} min with task in progress",
                        "priority": "high"
                    })

    # Summary statistics
    summary = {
        "timestamp": now.isoformat() + 'Z',
        "statistics": {
            "total_agents": len(queues),
            "avg_queue_depth": round(avg_depth, 1),
            "max_queue_depth": max_depth,
            "min_queue_depth": min_depth,
            "imbalance_score": round((max_depth - min_depth) / max(avg_depth, 1), 2)
        },
        "actions": actions,
        "action_count": {
            "spawn": sum(1 for a in actions if a['action'] == 'spawn_new_agent'),
            "retire": sum(1 for a in actions if a['action'] == 'retire_agent'),
            "work_steal": sum(1 for a in actions if a['action'] == 'work_steal'),
            "check_stuck": sum(1 for a in actions if a['action'] == 'check_stuck')
        }
    }

    return summary


def generate_work_steal_plan(workqueue_data: Dict[str, Any], victim_id: str, thief_id: str, task_count: int) -> Dict[str, Any]:
    """
    Generate specific work-stealing plan.

    Returns:
        Plan with task IDs to transfer
    """
    queues = workqueue_data.get('queues', {})

    if victim_id not in queues or thief_id not in queues:
        return {"error": "Agent not found"}

    victim_queue = queues[victim_id]
    thief_queue = queues[thief_id]

    # Get tasks to steal (from end of queue - least urgent)
    pending_tasks = victim_queue.get('pending', [])
    tasks_to_steal = pending_tasks[-task_count:] if len(pending_tasks) >= task_count else pending_tasks

    return {
        "from_agent": victim_id,
        "to_agent": thief_id,
        "tasks": tasks_to_steal,
        "before": {
            "victim_depth": len(pending_tasks),
            "thief_depth": len(thief_queue.get('pending', []))
        },
        "after": {
            "victim_depth": len(pending_tasks) - len(tasks_to_steal),
            "thief_depth": len(thief_queue.get('pending', [])) + len(tasks_to_steal)
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Analyze work distribution and recommend rebalancing"
    )
    parser.add_argument(
        '--workqueue',
        required=True,
        help='Path to team-workqueue.json (Task state)'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Path to write rebalance-actions.json'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Print detailed output'
    )

    args = parser.parse_args()

    # Load workqueue
    with open(args.workqueue) as f:
        workqueue_data = json.load(f)

    # Analyze rebalancing needs
    result = check_rebalance_needed(workqueue_data)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    if args.verbose:
        print(f"✓ Rebalance Analysis Complete")
        print(f"  Agents: {result['statistics']['total_agents']}")
        print(f"  Avg queue depth: {result['statistics']['avg_queue_depth']}")
        print(f"  Imbalance score: {result['statistics']['imbalance_score']}")
        print(f"  Actions recommended: {len(result['actions'])}")

        if result['actions']:
            print("\n  Recommended actions:")
            for action in result['actions'][:5]:  # Show top 5
                print(f"    - {action['action']}: {action['reason']}")

    return 0


if __name__ == '__main__':
    sys.exit(main())

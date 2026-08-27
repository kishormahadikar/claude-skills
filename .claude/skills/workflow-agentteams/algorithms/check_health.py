#!/usr/bin/env python3
"""
Health Monitoring - Heartbeat tracking and failure detection

Monitors agent health via heartbeat protocol and detects:
- Dead agents (no heartbeat)
- Stuck agents (no progress)
- Circular dependencies
"""

import json
import sys
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any, Set
from collections import defaultdict


def parse_iso_timestamp(ts: str) -> datetime:
    """Parse ISO 8601 timestamp."""
    for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S%z']:
        try:
            return datetime.strptime(ts.replace('+00:00', 'Z'), fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse timestamp: {ts}")


def check_agent_health(
    agent_id: str,
    health_data: Dict[str, Any],
    workqueue_data: Dict[str, Any],
    messages: List[Dict[str, Any]],
    now: datetime = None
) -> Dict[str, Any]:
    """
    Check individual agent health status.

    Args:
        agent_id: Agent identifier
        health_data: Team health Task data
        workqueue_data: Team workqueue Task data
        messages: Recent messages for circular detection
        now: Current timestamp (for testing)

    Returns:
        Health assessment with status and recommended action
    """
    if now is None:
        now = datetime.utcnow()

    agents_health = health_data.get('agents', {})
    queues = workqueue_data.get('queues', {})

    if agent_id not in agents_health or agent_id not in queues:
        return {
            "status": "unknown",
            "reason": "Agent not found in health or workqueue data"
        }

    agent_health = agents_health[agent_id]
    agent_queue = queues[agent_id]

    # Check 1: Heartbeat (CRITICAL)
    last_heartbeat = parse_iso_timestamp(agent_health['last_heartbeat'])
    heartbeat_age = now - last_heartbeat

    if heartbeat_age > timedelta(minutes=5):
        return {
            "status": "dead",
            "reason": f"No heartbeat in {heartbeat_age.seconds // 60} minutes",
            "recovery_action": "spawn_replacement",
            "priority": "critical",
            "details": {
                "last_heartbeat": agent_health['last_heartbeat'],
                "seconds_since": heartbeat_age.seconds
            }
        }

    # Check 2: Progress (if working on task)
    if agent_queue.get('in_progress') or agent_queue['queue_depth'] > 0:
        last_progress = parse_iso_timestamp(agent_health['last_progress'])
        progress_age = now - last_progress

        if progress_age > timedelta(minutes=10):
            return {
                "status": "stuck",
                "reason": f"No progress in {progress_age.seconds // 60} minutes",
                "recovery_action": "send_unstuck_prompt",
                "priority": "high",
                "details": {
                    "last_progress": agent_health['last_progress'],
                    "in_progress_task": agent_queue.get('in_progress'),
                    "queue_depth": agent_queue['queue_depth'],
                    "seconds_since_progress": progress_age.seconds
                }
            }

    # Check 3: Circular request patterns
    circular_patterns = detect_agent_circular_requests(agent_id, messages)

    if circular_patterns:
        return {
            "status": "confused",
            "reason": f"Circular request pattern detected",
            "recovery_action": "break_circular_dependency",
            "priority": "high",
            "details": {
                "circular_patterns": circular_patterns
            }
        }

    # Check 4: Warning state (approaching thresholds)
    warnings = []

    if heartbeat_age > timedelta(minutes=3):
        warnings.append(f"Heartbeat aging ({heartbeat_age.seconds // 60} min)")

    if agent_queue.get('in_progress') or agent_queue['queue_depth'] > 0:
        last_progress = parse_iso_timestamp(agent_health['last_progress'])
        progress_age = now - last_progress
        if progress_age > timedelta(minutes=7):
            warnings.append(f"Progress slowing ({progress_age.seconds // 60} min)")

    if warnings:
        return {
            "status": "warning",
            "reason": "; ".join(warnings),
            "recovery_action": "monitor_closely",
            "priority": "medium",
            "details": {
                "warnings": warnings
            }
        }

    # Healthy
    return {
        "status": "healthy",
        "reason": "All health checks passed",
        "recovery_action": "none",
        "priority": "none"
    }


def detect_agent_circular_requests(agent_id: str, messages: List[Dict[str, Any]]) -> List[List[str]]:
    """
    Detect if agent is in circular request pattern.

    Example: Agent A requests B, B requests C, C requests A
    """
    # Build request graph
    request_graph = defaultdict(set)

    for msg in messages:
        if msg.get('type') == 'REQUEST' or msg.get('type') == 'BLOCKED':
            from_agent = msg.get('from')
            to_agent = msg.get('to')
            if from_agent and to_agent:
                request_graph[from_agent].add(to_agent)

    # Find cycles involving this agent
    def find_cycle_from_agent(start: str, current: str, path: List[str], visited: Set[str]) -> List[str]:
        if current == start and len(path) > 1:
            return path

        if current in visited:
            return []

        visited.add(current)

        for next_agent in request_graph.get(current, []):
            result = find_cycle_from_agent(start, next_agent, path + [next_agent], visited.copy())
            if result:
                return result

        return []

    cycle = find_cycle_from_agent(agent_id, agent_id, [agent_id], set())

    if cycle and len(cycle) >= 3:
        return [cycle]

    return []


def check_all_agents_health(
    health_data: Dict[str, Any],
    workqueue_data: Dict[str, Any],
    messages: List[Dict[str, Any]],
    now: datetime = None
) -> Dict[str, Any]:
    """
    Check health of all agents in the team.

    Returns:
        Summary with per-agent health and recommended actions
    """
    if now is None:
        now = datetime.utcnow()

    agents = health_data.get('agents', {}).keys()
    agent_health_reports = {}
    recovery_actions = []

    # Check each agent
    for agent_id in agents:
        report = check_agent_health(agent_id, health_data, workqueue_data, messages, now)
        agent_health_reports[agent_id] = report

        if report['recovery_action'] != 'none':
            recovery_actions.append({
                "agent_id": agent_id,
                "action": report['recovery_action'],
                "reason": report['reason'],
                "priority": report['priority'],
                "details": report.get('details', {})
            })

    # Calculate system health
    status_counts = defaultdict(int)
    for report in agent_health_reports.values():
        status_counts[report['status']] += 1

    total_agents = len(agents)
    healthy_count = status_counts.get('healthy', 0)

    if status_counts.get('dead', 0) > 0:
        system_health = "critical"
        system_reason = f"{status_counts['dead']} agent(s) dead"
    elif status_counts.get('stuck', 0) + status_counts.get('confused', 0) > total_agents * 0.3:
        system_health = "degraded"
        system_reason = f"{status_counts.get('stuck', 0) + status_counts.get('confused', 0)} agents stuck/confused"
    elif status_counts.get('warning', 0) > total_agents * 0.5:
        system_health = "warning"
        system_reason = f"{status_counts['warning']} agents in warning state"
    elif healthy_count == total_agents:
        system_health = "healthy"
        system_reason = "All agents healthy"
    else:
        system_health = "monitoring"
        system_reason = "Mixed health states"

    return {
        "timestamp": now.isoformat() + 'Z',
        "system_health": system_health,
        "system_reason": system_reason,
        "agent_health": agent_health_reports,
        "recovery_actions": sorted(recovery_actions, key=lambda x: {
            'critical': 0, 'high': 1, 'medium': 2, 'low': 3
        }.get(x['priority'], 4)),
        "statistics": {
            "total_agents": total_agents,
            "healthy": status_counts.get('healthy', 0),
            "warning": status_counts.get('warning', 0),
            "stuck": status_counts.get('stuck', 0),
            "confused": status_counts.get('confused', 0),
            "dead": status_counts.get('dead', 0)
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Monitor agent health and recommend recovery actions"
    )
    parser.add_argument(
        '--health',
        required=True,
        help='Path to team-health.json (Task state)'
    )
    parser.add_argument(
        '--workqueue',
        required=True,
        help='Path to team-workqueue.json (Task state)'
    )
    parser.add_argument(
        '--messages',
        required=True,
        help='Path to team-messages.json (Task state)'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Path to write recovery-actions.json'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Print detailed output'
    )

    args = parser.parse_args()

    # Load data
    with open(args.health) as f:
        health_data = json.load(f)

    with open(args.workqueue) as f:
        workqueue_data = json.load(f)

    with open(args.messages) as f:
        messages_data = json.load(f)
        messages = messages_data.get('messages', [])

    # Check health
    result = check_all_agents_health(health_data, workqueue_data, messages)

    # Write output
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)

    if args.verbose:
        print(f"✓ Health Check Complete")
        print(f"  System health: {result['system_health']}")
        print(f"  Reason: {result['system_reason']}")
        print(f"  Agents: {result['statistics']['total_agents']}")
        print(f"    Healthy: {result['statistics']['healthy']}")
        print(f"    Warning: {result['statistics']['warning']}")
        print(f"    Stuck: {result['statistics']['stuck']}")
        print(f"    Dead: {result['statistics']['dead']}")
        print(f"  Recovery actions: {len(result['recovery_actions'])}")

        if result['recovery_actions']:
            print("\n  Critical actions:")
            for action in result['recovery_actions'][:3]:
                print(f"    - {action['agent_id']}: {action['action']} ({action['reason']})")

    return 0


if __name__ == '__main__':
    sys.exit(main())

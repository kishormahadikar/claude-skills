#!/usr/bin/env python3
"""
Test suite for workflow-agentteams algorithms

Run all tests:
    python test_algorithms.py

Run specific test:
    python test_algorithms.py --test cluster
"""

import json
import sys
import tempfile
import os
from pathlib import Path

# Test data
SAMPLE_TASK_GRAPH = {
    "task_objective": "Optimize API performance",
    "nodes": [
        {"id": "task_0", "description": "Analyze database queries", "estimated_complexity": 60},
        {"id": "task_1", "description": "Profile API code", "estimated_complexity": 50},
        {"id": "task_2", "description": "Check caching layer", "estimated_complexity": 40},
        {"id": "task_3", "description": "Propose optimizations", "estimated_complexity": 70},
        {"id": "task_4", "description": "Implement changes", "estimated_complexity": 80},
        {"id": "task_5", "description": "Validate improvements", "estimated_complexity": 50}
    ],
    "edges": [
        {"from": "task_3", "to": "task_0", "strength": "strong"},
        {"from": "task_3", "to": "task_1", "strength": "strong"},
        {"from": "task_3", "to": "task_2", "strength": "weak"},
        {"from": "task_4", "to": "task_3", "strength": "strong"},
        {"from": "task_5", "to": "task_4", "strength": "strong"}
    ],
    "metadata": {
        "decomposition_method": "test",
        "total_subtasks": 6
    }
}

SAMPLE_MESSAGES = [
    {"type": "HEARTBEAT", "from": "agent-1", "to": "orchestrator", "timestamp": "2026-02-20T15:30:00Z"},
    {"type": "REQUEST", "from": "agent-1", "to": "agent-2", "content": "Need query data", "timestamp": "2026-02-20T15:31:00Z"},
    {"type": "REQUEST", "from": "agent-1", "to": "agent-2", "content": "Still waiting", "timestamp": "2026-02-20T15:33:00Z"},
    {"type": "REQUEST", "from": "agent-1", "to": "agent-2", "content": "Urgent", "timestamp": "2026-02-20T15:35:00Z"},
    {"type": "BLOCKED", "from": "agent-1", "to": "agent-2", "content": "Can't proceed", "timestamp": "2026-02-20T15:37:00Z"},
    {"type": "FINDING", "from": "agent-2", "to": "agent-1", "content": "Here's data", "timestamp": "2026-02-20T15:38:00Z"}
]

SAMPLE_WORKQUEUE = {
    "queues": {
        "agent-1": {
            "pending": ["task-1", "task-2", "task-3"],
            "in_progress": "task-0",
            "completed": [],
            "queue_depth": 3,
            "last_heartbeat": "2026-02-20T15:30:00Z"
        },
        "agent-2": {
            "pending": [],
            "in_progress": None,
            "completed": ["task-4", "task-5"],
            "queue_depth": 0,
            "last_heartbeat": "2026-02-20T15:30:00Z"
        },
        "agent-3": {
            "pending": ["task-6", "task-7", "task-8", "task-9", "task-10"],
            "in_progress": "task-11",
            "completed": [],
            "queue_depth": 5,
            "last_heartbeat": "2026-02-20T15:30:00Z"
        }
    }
}

SAMPLE_HEALTH = {
    "agents": {
        "agent-1": {
            "status": "healthy",
            "last_heartbeat": "2026-02-20T15:30:00Z",
            "last_progress": "2026-02-20T15:29:00Z",
            "stuck_warnings": 0
        },
        "agent-2": {
            "status": "healthy",
            "last_heartbeat": "2026-02-20T15:25:00Z",
            "last_progress": "2026-02-20T15:20:00Z",
            "stuck_warnings": 0
        }
    }
}


def test_cluster_tasks():
    """Test graph clustering algorithm."""
    print("\n[TEST] cluster_tasks.py")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write test graph
        graph_path = os.path.join(tmpdir, "task-graph.json")
        output_path = os.path.join(tmpdir, "clusters.json")

        with open(graph_path, 'w') as f:
            json.dump(SAMPLE_TASK_GRAPH, f)

        # Run clustering
        from cluster_tasks import cluster_tasks
        result = cluster_tasks(graph_path, output_path, method='louvain')

        # Validate output
        assert result['method'] == 'louvain', "Wrong method"
        assert len(result['clusters']) > 0, "No clusters found"
        assert 'modularity' in result, "Missing modularity"
        assert 'statistics' in result, "Missing statistics"
        assert 'topology_recommendation' in result, "Missing recommendation"

        print(f"  ✓ Found {len(result['clusters'])} clusters")
        print(f"  ✓ Modularity: {result['modularity']}")
        print(f"  ✓ Avg coupling: {result['statistics']['avg_coupling']}")
        print(f"  ✓ Topology hint: {result['topology_recommendation']['initial_structure']}")

    return True


def test_analyze_contention():
    """Test contention analysis."""
    print("\n[TEST] analyze_contention.py")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write test messages
        messages_path = os.path.join(tmpdir, "team-messages.json")
        output_path = os.path.join(tmpdir, "contention-analysis.json")

        with open(messages_path, 'w') as f:
            json.dump({"messages": SAMPLE_MESSAGES}, f)

        # Run analysis
        from analyze_contention import calculate_contention
        result = calculate_contention(SAMPLE_MESSAGES)

        # Validate output
        assert 'contention_score' in result, "Missing score"
        assert 'recommendation' in result, "Missing recommendation"
        assert 0 <= result['contention_score'] <= 1, "Score out of range"

        print(f"  ✓ Contention score: {result['contention_score']}")
        print(f"  ✓ Blocked count: {result['blocked_count']}")
        print(f"  ✓ Recommendation: {result['recommendation']}")
        print(f"  ✓ Reason: {result['reason']}")

    return True


def test_rebalance_work():
    """Test work rebalancing."""
    print("\n[TEST] rebalance_work.py")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write test workqueue
        workqueue_path = os.path.join(tmpdir, "team-workqueue.json")
        output_path = os.path.join(tmpdir, "rebalance-actions.json")

        with open(workqueue_path, 'w') as f:
            json.dump(SAMPLE_WORKQUEUE, f)

        # Run rebalancing
        from rebalance_work import check_rebalance_needed
        from datetime import datetime
        result = check_rebalance_needed(SAMPLE_WORKQUEUE, now=datetime(2026, 2, 20, 15, 40, 0))

        # Validate output
        assert 'statistics' in result, "Missing statistics"
        assert 'actions' in result, "Missing actions"

        print(f"  ✓ Agents: {result['statistics']['total_agents']}")
        print(f"  ✓ Avg queue depth: {result['statistics']['avg_queue_depth']}")
        print(f"  ✓ Imbalance score: {result['statistics']['imbalance_score']}")
        print(f"  ✓ Actions recommended: {len(result['actions'])}")

        if result['actions']:
            print(f"  ✓ First action: {result['actions'][0]['action']}")

    return True


def test_check_health():
    """Test health monitoring."""
    print("\n[TEST] check_health.py")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write test data
        health_path = os.path.join(tmpdir, "team-health.json")
        workqueue_path = os.path.join(tmpdir, "team-workqueue.json")
        messages_path = os.path.join(tmpdir, "team-messages.json")
        output_path = os.path.join(tmpdir, "recovery-actions.json")

        with open(health_path, 'w') as f:
            json.dump(SAMPLE_HEALTH, f)
        with open(workqueue_path, 'w') as f:
            json.dump(SAMPLE_WORKQUEUE, f)
        with open(messages_path, 'w') as f:
            json.dump({"messages": SAMPLE_MESSAGES}, f)

        # Run health check
        from check_health import check_all_agents_health
        from datetime import datetime
        result = check_all_agents_health(
            SAMPLE_HEALTH,
            SAMPLE_WORKQUEUE,
            SAMPLE_MESSAGES,
            now=datetime(2026, 2, 20, 15, 35, 0)
        )

        # Validate output
        assert 'system_health' in result, "Missing system health"
        assert 'agent_health' in result, "Missing agent health"
        assert 'statistics' in result, "Missing statistics"

        print(f"  ✓ System health: {result['system_health']}")
        print(f"  ✓ Healthy agents: {result['statistics']['healthy']}")
        print(f"  ✓ Warning agents: {result['statistics']['warning']}")
        print(f"  ✓ Recovery actions: {len(result['recovery_actions'])}")

    return True


def test_task_parser():
    """Test task parser utilities."""
    print("\n[TEST] task_parser.py")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write test graph
        graph_path = os.path.join(tmpdir, "task-graph.json")
        features_path = os.path.join(tmpdir, "task-features.json")

        with open(graph_path, 'w') as f:
            json.dump(SAMPLE_TASK_GRAPH, f)

        # Calculate features
        from task_parser import calculate_task_features
        result = calculate_task_features(SAMPLE_TASK_GRAPH, features_path)

        # Validate output
        assert 'num_subtasks' in result, "Missing num_subtasks"
        assert 'avg_coupling' in result, "Missing avg_coupling"
        assert 'complexity_score' in result, "Missing complexity_score"
        assert 'parallelizability' in result, "Missing parallelizability"

        print(f"  ✓ Subtasks: {result['num_subtasks']}")
        print(f"  ✓ Avg coupling: {result['avg_coupling']}")
        print(f"  ✓ Complexity: {result['complexity_score']}")
        print(f"  ✓ Parallelizability: {result['parallelizability']:.0%}")

    return True


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Test workflow-agentteams algorithms")
    parser.add_argument('--test', help='Run specific test (cluster, contention, rebalance, health, parser)')

    args = parser.parse_args()

    tests = {
        'cluster': test_cluster_tasks,
        'contention': test_analyze_contention,
        'rebalance': test_rebalance_work,
        'health': test_check_health,
        'parser': test_task_parser
    }

    print("=" * 60)
    print("workflow-agentteams Algorithm Test Suite")
    print("=" * 60)

    if args.test:
        if args.test in tests:
            try:
                tests[args.test]()
                print(f"\n✓ Test '{args.test}' PASSED")
                return 0
            except Exception as e:
                print(f"\n✗ Test '{args.test}' FAILED: {e}")
                import traceback
                traceback.print_exc()
                return 1
        else:
            print(f"Unknown test: {args.test}")
            print(f"Available: {', '.join(tests.keys())}")
            return 1
    else:
        # Run all tests
        passed = 0
        failed = 0

        for name, test_func in tests.items():
            try:
                test_func()
                passed += 1
            except Exception as e:
                print(f"\n✗ Test '{name}' FAILED: {e}")
                import traceback
                traceback.print_exc()
                failed += 1

        print("\n" + "=" * 60)
        print(f"Results: {passed} passed, {failed} failed")
        print("=" * 60)

        return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

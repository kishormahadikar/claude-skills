#!/usr/bin/env python3
"""
Comprehensive Tests for Hierarchy Emergence System

Tests cover:
1. Small team (5 agents) → no hierarchy needed
2. Medium team (10 agents, 2 clusters) → team lead promoted
3. Large team (18 agents, 4 clusters) → manager promoted
4. Coordination overhead trigger
5. Candidate scoring
6. Promotion process
7. Hierarchy visualization
8. Audit trail logging
9. Edge cases and error handling
"""

import json
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

# Import module under test
import sys
sys.path.insert(0, str(Path(__file__).parent))

from evolve_hierarchy import (
    analyze_hierarchy_needs,
    promote_to_team_lead,
    promote_to_manager,
    calculate_candidate_score,
    identify_team_lead_candidates,
    identify_manager_candidates,
    get_hierarchy_visualization,
    build_hierarchy_tree,
    render_ascii_tree,
    detect_clusters,
    calculate_specialization,
    infer_domain,
    find_agent,
    log_hierarchy_change
)


# Test fixtures
@pytest.fixture
def temp_team_dir():
    """Create temporary team directory for testing."""
    temp_dir = tempfile.mkdtemp()
    team_id = "team-test-12345"
    team_path = Path(temp_dir) / ".wf-agentteams" / "teams" / team_id
    team_path.mkdir(parents=True, exist_ok=True)

    yield team_id, team_path

    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def small_team_manifest():
    """Manifest for small team (5 agents, flat structure)."""
    return {
        "team_id": "team-test-12345",
        "project_name": "Small Project",
        "created_at": "2026-08-26T10:00:00Z",
        "status": "active",
        "hierarchy": {
            "delivery_head": {"role": "orchestrator"},
            "managers": [],
            "team_leads": [],
            "team_members": [
                {
                    "agent_id": "agent-1",
                    "role": "Backend Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-2",
                    "role": "Frontend Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-3",
                    "role": "Database Specialist",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-4",
                    "role": "QA Engineer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-5",
                    "role": "DevOps Engineer",
                    "status": "active",
                    "reports_to": "delivery_head"
                }
            ]
        }
    }


@pytest.fixture
def medium_team_manifest():
    """Manifest for medium team (10 agents, needs team leads)."""
    return {
        "team_id": "team-test-12345",
        "project_name": "Medium Project",
        "created_at": "2026-08-26T10:00:00Z",
        "status": "active",
        "hierarchy": {
            "delivery_head": {"role": "orchestrator"},
            "managers": [],
            "team_leads": [],
            "team_members": [
                # Backend cluster (5 agents)
                {
                    "agent_id": "agent-backend-1",
                    "role": "Backend Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-backend-2",
                    "role": "API Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-backend-3",
                    "role": "Database Specialist",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-backend-4",
                    "role": "Auth Service Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-backend-5",
                    "role": "Backend Architect",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                # Frontend cluster (5 agents)
                {
                    "agent_id": "agent-frontend-1",
                    "role": "Frontend Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-frontend-2",
                    "role": "React Developer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-frontend-3",
                    "role": "UI Designer",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-frontend-4",
                    "role": "CSS Specialist",
                    "status": "active",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-frontend-5",
                    "role": "Frontend Architect",
                    "status": "active",
                    "reports_to": "delivery_head"
                }
            ]
        }
    }


@pytest.fixture
def large_team_manifest():
    """Manifest for large team (18 agents, needs managers)."""
    manifest = {
        "team_id": "team-test-12345",
        "project_name": "Large Project",
        "created_at": "2026-08-26T10:00:00Z",
        "status": "active",
        "hierarchy": {
            "delivery_head": {"role": "orchestrator"},
            "managers": [],
            "team_leads": [
                {
                    "agent_id": "lead-backend",
                    "role": "team_lead",
                    "status": "active",
                    "reports_to": "delivery_head",
                    "manages": ["agent-backend-1", "agent-backend-2", "agent-backend-3"]
                },
                {
                    "agent_id": "lead-frontend",
                    "role": "team_lead",
                    "status": "active",
                    "reports_to": "delivery_head",
                    "manages": ["agent-frontend-1", "agent-frontend-2", "agent-frontend-3"]
                },
                {
                    "agent_id": "lead-mobile",
                    "role": "team_lead",
                    "status": "active",
                    "reports_to": "delivery_head",
                    "manages": ["agent-mobile-1", "agent-mobile-2", "agent-mobile-3"]
                }
            ],
            "team_members": []
        }
    }

    # Add team members
    for i in range(1, 4):
        for cluster in ['backend', 'frontend', 'mobile']:
            manifest['hierarchy']['team_members'].append({
                "agent_id": f"agent-{cluster}-{i}",
                "role": f"{cluster.capitalize()} Developer",
                "status": "active",
                "reports_to": f"lead-{cluster}"
            })

    # Add business team (6 agents, 2 leads)
    manifest['hierarchy']['team_leads'].extend([
        {
            "agent_id": "lead-strategy",
            "role": "team_lead",
            "status": "active",
            "reports_to": "delivery_head",
            "manages": ["agent-business-1", "agent-business-2", "agent-business-3"]
        },
        {
            "agent_id": "lead-finance",
            "role": "team_lead",
            "status": "active",
            "reports_to": "delivery_head",
            "manages": ["agent-business-4", "agent-business-5", "agent-business-6"]
        }
    ])

    for i in range(1, 7):
        manifest['hierarchy']['team_members'].append({
            "agent_id": f"agent-business-{i}",
            "role": "Business Analyst",
            "status": "active",
            "reports_to": "lead-strategy" if i <= 3 else "lead-finance"
        })

    return manifest


# Test 1: Small team → no hierarchy needed
def test_small_team_no_hierarchy(temp_team_dir, small_team_manifest):
    """Test that small teams (< 8 agents) don't trigger hierarchy."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(small_team_manifest, f)

    # Analyze
    result = analyze_hierarchy_needs(team_id)

    # Assertions
    assert result['action'] == 'none'
    assert 'too small' in result['reason'].lower()
    assert result['metrics']['team_size'] == 5
    assert result['metrics']['team_size'] < 8


# Test 2: Medium team with clusters → team lead promotion
@patch('evolve_hierarchy.detect_clusters')
@patch('evolve_hierarchy.load_learning_state')
def test_medium_team_promotes_team_lead(mock_learning, mock_clusters, temp_team_dir, medium_team_manifest):
    """Test that medium teams (8-14 agents) with clusters promote team leads."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(medium_team_manifest, f)

    # Mock clusters
    mock_clusters.return_value = [
        {
            "id": "cluster-backend",
            "members": ["agent-backend-1", "agent-backend-2", "agent-backend-3",
                       "agent-backend-4", "agent-backend-5"],
            "domain": "backend"
        },
        {
            "id": "cluster-frontend",
            "members": ["agent-frontend-1", "agent-frontend-2", "agent-frontend-3",
                       "agent-frontend-4", "agent-frontend-5"],
            "domain": "frontend"
        }
    ]

    # Mock learning state (high scores for backend-5 and frontend-5)
    mock_learning.return_value = {
        "agent-backend-5": {
            "completion_rate": 0.9,
            "quality_score": 0.85,
            "contention_score": 0.2,
            "message_quality": 0.8,
            "experience_days": 3
        },
        "agent-frontend-5": {
            "completion_rate": 0.85,
            "quality_score": 0.8,
            "contention_score": 0.15,
            "message_quality": 0.85,
            "experience_days": 2
        }
    }

    # Analyze
    result = analyze_hierarchy_needs(team_id)

    # Assertions
    assert result['action'] == 'promote_team_lead'
    assert result['metrics']['team_size'] == 10
    assert result['metrics']['clusters_detected'] == 2
    assert len(result['candidates']) >= 1
    assert result['candidates'][0]['score'] > 0.5


# Test 3: Large team → manager promotion
@patch('evolve_hierarchy.detect_clusters')
@patch('evolve_hierarchy.load_learning_state')
def test_large_team_promotes_manager(mock_learning, mock_clusters, temp_team_dir, large_team_manifest):
    """Test that large teams (15+ agents) with multiple domains promote managers."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(large_team_manifest, f)

    # Mock clusters (4 distinct clusters)
    mock_clusters.return_value = [
        {"id": "cluster-backend", "members": ["agent-backend-1", "agent-backend-2", "agent-backend-3"], "domain": "backend"},
        {"id": "cluster-frontend", "members": ["agent-frontend-1", "agent-frontend-2", "agent-frontend-3"], "domain": "frontend"},
        {"id": "cluster-mobile", "members": ["agent-mobile-1", "agent-mobile-2", "agent-mobile-3"], "domain": "frontend"},
        {"id": "cluster-business", "members": ["agent-business-1", "agent-business-2", "agent-business-3"], "domain": "business"}
    ]

    # Mock learning state (high score for lead-backend)
    mock_learning.return_value = {
        "lead-backend": {
            "completion_rate": 0.92,
            "quality_score": 0.9,
            "contention_score": 0.1,
            "message_quality": 0.88,
            "experience_days": 5
        }
    }

    # Count total agents (team_members only, excludes leads)
    total_agents = len(large_team_manifest['hierarchy']['team_members'])
    assert total_agents == 15  # Should be 15+ for manager promotion

    # Analyze
    result = analyze_hierarchy_needs(team_id)

    # Assertions
    assert result['action'] == 'promote_manager'
    assert result['metrics']['clusters_detected'] >= 3
    assert len(result['candidates']) >= 1


# Test 4: High coordination overhead trigger
@patch('evolve_hierarchy.analyze_contention')
@patch('evolve_hierarchy.detect_clusters')
@patch('evolve_hierarchy.load_learning_state')
def test_coordination_overhead_trigger(mock_learning, mock_clusters, mock_contention, temp_team_dir, medium_team_manifest):
    """Test that high coordination overhead triggers team lead promotion."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(medium_team_manifest, f)

    # Mock high coordination overhead
    mock_contention.return_value = {
        "coordination_overhead": 0.8  # High overhead
    }

    mock_clusters.return_value = [
        {"id": "cluster-1", "members": ["agent-backend-1", "agent-backend-2", "agent-backend-3"], "domain": "backend"}
    ]

    mock_learning.return_value = {
        "agent-backend-1": {
            "completion_rate": 0.7,
            "quality_score": 0.75,
            "contention_score": 0.3,
            "message_quality": 0.7,
            "experience_days": 2
        }
    }

    # Analyze
    result = analyze_hierarchy_needs(team_id)

    # Assertions
    assert result['action'] == 'promote_team_lead'
    assert 'coordination overhead' in result['reason'].lower()
    assert result['metrics']['coordination_overhead'] > 0.7


# Test 5: Candidate scoring
def test_candidate_scoring():
    """Test candidate score calculation."""

    # High-quality candidate (team lead material)
    metrics_high = {
        "completion_rate": 0.9,
        "quality_score": 0.85,
        "contention_score": 0.1,
        "message_quality": 0.8,
        "experience_days": 3
    }

    score_high = calculate_candidate_score(metrics_high, 'team_lead')
    assert score_high > 0.7  # Should be high score

    # Low-quality candidate
    metrics_low = {
        "completion_rate": 0.4,
        "quality_score": 0.3,
        "contention_score": 0.7,
        "message_quality": 0.4,
        "experience_days": 0.5
    }

    score_low = calculate_candidate_score(metrics_low, 'team_lead')
    assert score_low < 0.5  # Should be low score

    # Manager scoring (higher threshold)
    score_manager = calculate_candidate_score(metrics_high, 'manager')
    assert score_manager > 0.7  # High quality should score well for manager too


# Test 6: Team lead promotion process
def test_promote_to_team_lead_success(temp_team_dir, medium_team_manifest):
    """Test successful team lead promotion."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(medium_team_manifest, f)

    # Promote agent-backend-5
    cluster_agents = ["agent-backend-1", "agent-backend-2", "agent-backend-3", "agent-backend-4"]

    result = promote_to_team_lead(team_id, "agent-backend-5", cluster_agents)

    # Assertions
    assert result['promoted'] == True
    assert result['agent_id'] == "agent-backend-5"
    assert result['new_role'] == "team_lead"
    assert result['cluster_size'] == 4
    assert 'cluster_id' in result

    # Verify manifest updated
    with open(manifest_path) as f:
        updated_manifest = json.load(f)

    # Check agent moved to team_leads
    team_leads = updated_manifest['hierarchy']['team_leads']
    assert len(team_leads) == 1
    assert team_leads[0]['agent_id'] == "agent-backend-5"
    assert team_leads[0]['role'] == "team_lead"

    # Check agent removed from team_members
    team_members = updated_manifest['hierarchy']['team_members']
    backend_5_in_members = any(a['agent_id'] == "agent-backend-5" for a in team_members)
    assert not backend_5_in_members


# Test 7: Manager promotion process
def test_promote_to_manager_success(temp_team_dir, large_team_manifest):
    """Test successful manager promotion."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(large_team_manifest, f)

    # Promote lead-backend to manager
    team_leads = ["lead-frontend", "lead-mobile"]

    result = promote_to_manager(team_id, "lead-backend", team_leads, domain="Technology")

    # Assertions
    assert result['promoted'] == True
    assert result['agent_id'] == "lead-backend"
    assert result['new_role'] == "manager"
    assert result['domain'] == "Technology"
    assert result['team_leads_count'] == 2

    # Verify manifest updated
    with open(manifest_path) as f:
        updated_manifest = json.load(f)

    # Check agent moved to managers
    managers = updated_manifest['hierarchy']['managers']
    assert len(managers) == 1
    assert managers[0]['agent_id'] == "lead-backend"
    assert managers[0]['role'] == "manager"
    assert managers[0]['domain'] == "Technology"

    # Check team leads now report to manager
    team_leads_list = updated_manifest['hierarchy']['team_leads']
    frontend_lead = next(l for l in team_leads_list if l['agent_id'] == "lead-frontend")
    assert frontend_lead['reports_to'] == "lead-backend"


# Test 8: Hierarchy visualization
def test_hierarchy_visualization(temp_team_dir, large_team_manifest):
    """Test ASCII hierarchy visualization generation."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(large_team_manifest, f)

    # Get visualization
    visualization = get_hierarchy_visualization(team_id)

    # Assertions
    assert "Delivery Head" in visualization
    assert "Team Lead" in visualization
    assert "├──" in visualization or "└──" in visualization

    # Check tree building
    tree = build_hierarchy_tree(large_team_manifest)
    assert tree['node'] == "Delivery Head"
    assert len(tree['children']) > 0


# Test 9: Audit trail logging
def test_hierarchy_change_logging(temp_team_dir):
    """Test that hierarchy changes are logged correctly."""
    team_id, team_path = temp_team_dir

    # Log a change
    log_hierarchy_change(
        team_id=team_id,
        change_type="promotion",
        agent_id="agent-test",
        old_role="team_member",
        new_role="team_lead",
        reason="test",
        details={"cluster_size": 5}
    )

    # Verify log file exists
    log_path = team_path / "hierarchy-log.jsonl"
    assert log_path.exists()

    # Read log
    with open(log_path) as f:
        log_entry = json.loads(f.readline())

    # Assertions
    assert log_entry['change_type'] == "promotion"
    assert log_entry['agent_id'] == "agent-test"
    assert log_entry['old_role'] == "team_member"
    assert log_entry['new_role'] == "team_lead"
    assert log_entry['reason'] == "test"
    assert log_entry['details']['cluster_size'] == 5


# Test 10: Domain inference
def test_domain_inference():
    """Test domain inference from agent IDs."""

    # Backend
    backend_agents = ["agent-backend-1", "agent-api-dev", "agent-database-optimizer"]
    assert infer_domain(backend_agents) == "backend"

    # Frontend
    frontend_agents = ["agent-frontend-1", "agent-react-dev", "agent-ui-designer"]
    assert infer_domain(frontend_agents) == "frontend"

    # Business
    business_agents = ["agent-market-research", "agent-financial-model", "agent-strategy"]
    assert infer_domain(business_agents) == "business"

    # Operations
    ops_agents = ["agent-devops", "agent-deploy-engineer", "agent-operations-planning"]
    assert infer_domain(ops_agents) == "operations"

    # Unknown
    unknown_agents = ["agent-1", "agent-2", "agent-3"]
    assert infer_domain(unknown_agents) == "general"


# Test 11: Specialization calculation
def test_specialization_calculation():
    """Test cluster specialization scoring."""

    # High specialization (distinct cluster sizes)
    clusters_high = [
        {"id": "c1", "members": ["a1", "a2", "a3", "a4", "a5"]},
        {"id": "c2", "members": ["b1", "b2"]},
        {"id": "c3", "members": ["c1"]}
    ]
    spec_high = calculate_specialization(clusters_high)
    assert spec_high > 20

    # Low specialization (similar cluster sizes)
    clusters_low = [
        {"id": "c1", "members": ["a1", "a2", "a3"]},
        {"id": "c2", "members": ["b1", "b2", "b3"]},
        {"id": "c3", "members": ["c1", "c2", "c3"]}
    ]
    spec_low = calculate_specialization(clusters_low)
    assert spec_low < 10

    # No clusters
    spec_none = calculate_specialization([])
    assert spec_none == 0


# Test 12: Edge case - cluster too small
def test_promote_team_lead_cluster_too_small(temp_team_dir, small_team_manifest):
    """Test that promotion fails if cluster < 3 agents."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(small_team_manifest, f)

    # Try to promote with only 2 agents in cluster
    result = promote_to_team_lead(team_id, "agent-1", ["agent-2"])

    # Assertions
    assert result['promoted'] == False
    assert 'too small' in result['error'].lower()


# Test 13: Edge case - agent not found
def test_promote_nonexistent_agent(temp_team_dir, small_team_manifest):
    """Test that promotion fails if agent doesn't exist."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(small_team_manifest, f)

    # Try to promote non-existent agent
    result = promote_to_team_lead(team_id, "agent-nonexistent", ["agent-1", "agent-2", "agent-3"])

    # Assertions
    assert result['promoted'] == False
    assert 'not found' in result['error'].lower()


# Test 14: Edge case - insufficient team leads for manager
def test_promote_manager_insufficient_leads(temp_team_dir, medium_team_manifest):
    """Test that manager promotion fails if < 2 team leads."""
    team_id, team_path = temp_team_dir

    # Save manifest
    manifest_path = team_path / "team-manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(medium_team_manifest, f)

    # Try to promote manager with only 1 team lead
    result = promote_to_manager(team_id, "agent-backend-1", ["agent-backend-2"])

    # Assertions
    assert result['promoted'] == False
    assert '2+' in result['error']


# Test 15: Find agent utility
def test_find_agent(medium_team_manifest):
    """Test find_agent utility function."""

    # Find in team_members
    agent = find_agent(medium_team_manifest, "agent-backend-1")
    assert agent is not None
    assert agent['agent_id'] == "agent-backend-1"

    # Find non-existent
    agent_none = find_agent(medium_team_manifest, "agent-nonexistent")
    assert agent_none is None


# Run tests
if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])

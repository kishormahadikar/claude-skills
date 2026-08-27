"""
Test Suite for Delivery Head Dashboard & Awareness System

Tests comprehensive dashboard functionality including:
- Health score calculation
- Risk detection
- Agent status feed
- Blocker reports
- Progress dashboards
- Daily standup reports
"""

import json
import os
import pytest
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Import dashboard functions
import sys
sys.path.insert(0, str(Path(__file__).parent))

from algorithms.delivery_head_dashboard import (
    calculate_health_score,
    get_team_health,
    detect_risks,
    is_old_blocker,
    detect_circular_dependencies,
    count_stale_scratchpads,
    is_velocity_stalled,
    get_agent_status_feed,
    determine_agent_status,
    get_blocker_report,
    calculate_blocked_duration,
    trace_dependency_chain,
    suggest_unblock_action,
    get_progress_dashboard,
    render_progress_bar,
    calculate_velocity,
    generate_daily_standup_report,
    dashboard_command,
    health_command,
    blockers_command,
    agents_command,
    standup_command,
    risks_command
)

from ticket_system import (
    create_ticket,
    update_ticket_status,
    TicketStatus,
    TicketPriority
)


@pytest.fixture
def temp_team_dir():
    """Create temporary team directory for testing."""
    temp_dir = tempfile.mkdtemp()
    team_id = "test-team-001"
    team_path = Path(temp_dir) / ".wf-agentteams" / "teams" / team_id
    team_path.mkdir(parents=True, exist_ok=True)

    # Create subdirectories
    (team_path / "tickets").mkdir(exist_ok=True)
    (team_path / "scratchpads").mkdir(exist_ok=True)
    (team_path / "meeting-logs").mkdir(exist_ok=True)
    (team_path / "mom-inbox").mkdir(exist_ok=True)

    # Change to temp directory
    original_cwd = os.getcwd()
    os.chdir(temp_dir)

    yield team_id, temp_dir

    # Cleanup
    os.chdir(original_cwd)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_manifest(temp_team_dir):
    """Create sample team manifest."""
    team_id, temp_dir = temp_team_dir

    manifest = {
        "team_id": team_id,
        "project_name": "Test Project",
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "hierarchy": {
            "delivery_head": {
                "role": "orchestrator"
            },
            "team_members": [
                {
                    "agent_id": "agent-001",
                    "role": "Developer",
                    "status": "active"
                },
                {
                    "agent_id": "agent-002",
                    "role": "Designer",
                    "status": "active"
                },
                {
                    "agent_id": "agent-003",
                    "role": "Tester",
                    "status": "suspended"
                }
            ]
        }
    }

    manifest_path = Path(f".wf-agentteams/teams/{team_id}/team-manifest.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)

    return manifest


@pytest.fixture
def sample_work_state(temp_team_dir):
    """Create sample work state."""
    team_id, temp_dir = temp_team_dir

    work_state = {
        "phase": "Phase 1: Development",
        "overall_progress": 0.45,
        "last_checkpoint": datetime.now(timezone.utc).isoformat()
    }

    work_state_path = Path(f".wf-agentteams/teams/{team_id}/work-state.json")
    with open(work_state_path, 'w') as f:
        json.dump(work_state, f, indent=2)

    return work_state


# ====================
# HEALTH SCORING TESTS
# ====================

def test_health_score_perfect_conditions():
    """Test health score with perfect conditions."""
    score = calculate_health_score(
        progress=0.8,
        blocked_count=0,
        active_agents=5,
        total_agents=5,
        stale_scratchpads=0,
        in_progress_count=5
    )

    assert score == 110.0  # 100 base + 10 bonus for >70% progress


def test_health_score_with_blockers():
    """Test health score with blockers."""
    score = calculate_health_score(
        progress=0.5,
        blocked_count=3,
        active_agents=5,
        total_agents=5,
        stale_scratchpads=0,
        in_progress_count=5
    )

    # 100 base - 30 (3 blockers) + 5 (50% progress) = 75
    assert score == 75.0


def test_health_score_with_stale_scratchpads():
    """Test health score with stale scratchpads."""
    score = calculate_health_score(
        progress=0.6,
        blocked_count=0,
        active_agents=5,
        total_agents=5,
        stale_scratchpads=3,
        in_progress_count=5
    )

    # 100 base - 15 (3 stale) + 5 (50%+ progress) = 90
    assert score == 90.0


def test_health_score_under_resourced():
    """Test health score with too few agents."""
    score = calculate_health_score(
        progress=0.3,
        blocked_count=0,
        active_agents=2,
        total_agents=2,
        stale_scratchpads=0,
        in_progress_count=2
    )

    # 100 base - 15 (under-resourced) = 85
    assert score == 85.0


def test_health_score_idle_agents():
    """Test health score with idle agents."""
    score = calculate_health_score(
        progress=0.1,
        blocked_count=0,
        active_agents=5,
        total_agents=5,
        stale_scratchpads=0,
        in_progress_count=0
    )

    # 100 base - 20 (idle) = 80
    assert score == 80.0


def test_health_score_overload():
    """Test health score with too many concurrent tasks."""
    score = calculate_health_score(
        progress=0.4,
        blocked_count=0,
        active_agents=3,
        total_agents=3,
        stale_scratchpads=0,
        in_progress_count=10
    )

    # 100 base - 10 (overload) = 90
    assert score == 90.0


def test_health_score_caps_at_100():
    """Test that health score doesn't exceed 100."""
    score = calculate_health_score(
        progress=1.0,
        blocked_count=0,
        active_agents=10,
        total_agents=10,
        stale_scratchpads=0,
        in_progress_count=10
    )

    assert score == 100.0  # Capped at 100


def test_health_score_minimum_zero():
    """Test that health score doesn't go below 0."""
    score = calculate_health_score(
        progress=0.0,
        blocked_count=10,
        active_agents=1,
        total_agents=5,
        stale_scratchpads=10,
        in_progress_count=0
    )

    assert score == 0.0  # Floored at 0


# ====================
# RISK DETECTION TESTS
# ====================

def test_detect_old_blocker_risk(temp_team_dir, sample_manifest, sample_work_state):
    """Test detection of old blocker risk."""
    team_id, _ = temp_team_dir

    # Create blocked ticket from 25 hours ago
    ticket = create_ticket(
        team_id=team_id,
        title="Blocked Task",
        description="Test",
        assigned_to="agent-001",
        priority=TicketPriority.HIGH
    )

    update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)
    update_ticket_status(team_id, ticket['id'], TicketStatus.BLOCKED, note="Waiting on dependency")

    # Manually set blocked_since to 25 hours ago
    from ticket_system import load_ticket, save_ticket
    ticket = load_ticket(team_id, ticket['id'])
    blocked_time = datetime.now(timezone.utc) - timedelta(hours=25)
    ticket['blocked_since'] = blocked_time.isoformat()
    save_ticket(team_id, ticket['id'], ticket)

    # Detect risks
    tickets = [ticket]
    blocked = [ticket]
    risks = detect_risks(team_id, tickets, blocked, sample_manifest)

    # Should detect old blocker risk
    blocker_risks = [r for r in risks if r['type'] == 'blocker' and r['severity'] == 'high']
    assert len(blocker_risks) == 1
    assert "24+ hours" in blocker_risks[0]['message']


def test_detect_circular_dependency_risk(temp_team_dir, sample_manifest, sample_work_state):
    """Test detection of circular dependencies."""
    team_id, _ = temp_team_dir

    # Create tickets with circular dependency
    ticket_a = create_ticket(team_id, "Task A", "Test", "agent-001", TicketPriority.MEDIUM)
    ticket_b = create_ticket(team_id, "Task B", "Test", "agent-002", TicketPriority.MEDIUM)

    # Manually create circular dependency
    from ticket_system import load_ticket, save_ticket
    ticket_a = load_ticket(team_id, ticket_a['id'])
    ticket_b = load_ticket(team_id, ticket_b['id'])

    ticket_a['depends_on'] = [ticket_b['id']]
    ticket_b['depends_on'] = [ticket_a['id']]

    save_ticket(team_id, ticket_a['id'], ticket_a)
    save_ticket(team_id, ticket_b['id'], ticket_b)

    # Detect circular dependencies
    tickets = [ticket_a, ticket_b]
    circular = detect_circular_dependencies(team_id, tickets)

    assert len(circular) > 0
    assert ticket_a['id'] in circular[0]
    assert ticket_b['id'] in circular[0]


def test_detect_stale_scratchpad_risk(temp_team_dir, sample_manifest, sample_work_state):
    """Test detection of stale scratchpad risk."""
    team_id, _ = temp_team_dir

    # Create stale scratchpads (modified 30 minutes ago)
    scratchpads_dir = Path(f".wf-agentteams/teams/{team_id}/scratchpads")

    for i in range(3):
        scratchpad_path = scratchpads_dir / f"agent-00{i}.md"
        scratchpad_path.write_text(f"# Agent 00{i} Scratchpad\n\nOld content")

        # Set modification time to 30 minutes ago
        old_time = datetime.now(timezone.utc) - timedelta(minutes=30)
        os.utime(scratchpad_path, (old_time.timestamp(), old_time.timestamp()))

    # Count stale scratchpads
    stale_count = count_stale_scratchpads(team_id, stale_threshold_minutes=20)

    assert stale_count == 3


def test_detect_resource_risk(temp_team_dir, sample_manifest, sample_work_state):
    """Test detection of resource allocation risk."""
    team_id, _ = temp_team_dir

    # Create many in-progress tickets
    for i in range(10):
        ticket = create_ticket(team_id, f"Task {i}", "Test", "agent-001", TicketPriority.MEDIUM)
        update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)

    tickets = [ticket for ticket in range(10)]
    blocked = []

    # Mock tickets list
    from ticket_system import list_tickets
    all_tickets = list_tickets(team_id)

    risks = detect_risks(team_id, all_tickets, blocked, sample_manifest)

    # Should detect resource risk (10 in-progress vs 2 active agents)
    resource_risks = [r for r in risks if r['type'] == 'resource']
    assert len(resource_risks) > 0


# ====================
# AGENT STATUS TESTS
# ====================

def test_determine_agent_status_active(temp_team_dir):
    """Test agent status determination - active."""
    team_id, _ = temp_team_dir

    agent = {"agent_id": "agent-001", "status": "active"}
    current_ticket = {
        "id": "TICKET-001",
        "status": TicketStatus.IN_PROGRESS.label
    }

    # Recent scratchpad update (5 minutes ago)
    recent_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    last_scratchpad = recent_time.isoformat()

    status = determine_agent_status(agent, current_ticket, last_scratchpad)

    assert status == "active"


def test_determine_agent_status_idle(temp_team_dir):
    """Test agent status determination - idle."""
    agent = {"agent_id": "agent-001", "status": "active"}
    current_ticket = None
    last_scratchpad = None

    status = determine_agent_status(agent, current_ticket, last_scratchpad)

    assert status == "idle"


def test_determine_agent_status_stale(temp_team_dir):
    """Test agent status determination - stale."""
    agent = {"agent_id": "agent-001", "status": "active"}
    current_ticket = {
        "id": "TICKET-001",
        "status": TicketStatus.IN_PROGRESS.label
    }

    # Stale scratchpad (30 minutes ago)
    stale_time = datetime.now(timezone.utc) - timedelta(minutes=30)
    last_scratchpad = stale_time.isoformat()

    status = determine_agent_status(agent, current_ticket, last_scratchpad)

    assert status == "stale"


def test_determine_agent_status_blocked(temp_team_dir):
    """Test agent status determination - blocked."""
    agent = {"agent_id": "agent-001", "status": "active"}
    current_ticket = {
        "id": "TICKET-001",
        "status": TicketStatus.BLOCKED.label
    }
    last_scratchpad = datetime.now(timezone.utc).isoformat()

    status = determine_agent_status(agent, current_ticket, last_scratchpad)

    assert status == "blocked"


def test_determine_agent_status_suspended(temp_team_dir):
    """Test agent status determination - suspended."""
    agent = {"agent_id": "agent-001", "status": "suspended"}
    current_ticket = {"id": "TICKET-001", "status": TicketStatus.IN_PROGRESS.label}
    last_scratchpad = datetime.now(timezone.utc).isoformat()

    status = determine_agent_status(agent, current_ticket, last_scratchpad)

    assert status == "suspended"


# ====================
# BLOCKER REPORT TESTS
# ====================

def test_blocker_report_generation(temp_team_dir, sample_manifest, sample_work_state):
    """Test blocker report generation."""
    team_id, _ = temp_team_dir

    # Create blocked ticket
    ticket = create_ticket(team_id, "Blocked Task", "Test", "agent-001", TicketPriority.HIGH)
    update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)
    update_ticket_status(team_id, ticket['id'], TicketStatus.BLOCKED, note="Waiting on API")

    # Get blocker report
    report = get_blocker_report(team_id)

    assert len(report) == 1
    assert report[0]['ticket_id'] == ticket['id']
    assert 'suggested_action' in report[0]
    assert 'duration_hours' in report[0]


def test_calculate_blocked_duration(temp_team_dir):
    """Test blocked duration calculation."""
    # Ticket blocked 5 hours ago
    blocked_time = datetime.now(timezone.utc) - timedelta(hours=5)
    ticket = {
        "blocked_since": blocked_time.isoformat()
    }

    duration = calculate_blocked_duration(ticket)

    assert 4.9 <= duration <= 5.1  # Allow small margin


def test_trace_dependency_chain(temp_team_dir, sample_manifest, sample_work_state):
    """Test dependency chain tracing."""
    team_id, _ = temp_team_dir

    # Create dependency chain: A depends on B depends on C
    ticket_c = create_ticket(team_id, "Task C", "Test", "agent-001", TicketPriority.MEDIUM)
    ticket_b = create_ticket(team_id, "Task B", "Test", "agent-001", TicketPriority.MEDIUM)
    ticket_a = create_ticket(team_id, "Task A", "Test", "agent-001", TicketPriority.MEDIUM)

    # Set dependencies
    from ticket_system import load_ticket, save_ticket
    ticket_b_data = load_ticket(team_id, ticket_b['id'])
    ticket_b_data['depends_on'] = [ticket_c['id']]
    save_ticket(team_id, ticket_b['id'], ticket_b_data)

    ticket_a_data = load_ticket(team_id, ticket_a['id'])
    ticket_a_data['depends_on'] = [ticket_b['id']]
    save_ticket(team_id, ticket_a['id'], ticket_a_data)

    # Trace chain
    chain = trace_dependency_chain(team_id, [ticket_b['id']])

    assert len(chain) == 1
    assert chain[0]['ticket_id'] == ticket_b['id']
    assert len(chain[0]['dependencies']) == 1
    assert chain[0]['dependencies'][0]['ticket_id'] == ticket_c['id']


def test_suggest_unblock_action_no_dependencies():
    """Test unblock action suggestion with no dependencies."""
    ticket = {"id": "TICKET-001"}
    dependency_chain = []

    action = suggest_unblock_action(ticket, dependency_chain)

    assert "reassign" in action.lower() or "break down" in action.lower()


def test_suggest_unblock_action_circular():
    """Test unblock action suggestion with circular dependency."""
    ticket = {"id": "TICKET-001"}
    dependency_chain = [{"status": "CIRCULAR"}]

    action = suggest_unblock_action(ticket, dependency_chain)

    assert "circular" in action.lower()


# ====================
# PROGRESS DASHBOARD TESTS
# ====================

def test_render_progress_bar():
    """Test progress bar rendering."""
    bar = render_progress_bar(0.45, width=20)

    assert "[" in bar
    assert "]" in bar
    assert "45%" in bar
    assert "█" in bar
    assert "░" in bar


def test_progress_dashboard(temp_team_dir, sample_manifest, sample_work_state):
    """Test progress dashboard generation."""
    team_id, _ = temp_team_dir

    # Create some tickets
    for i in range(5):
        ticket = create_ticket(team_id, f"Task {i}", "Test", "agent-001", TicketPriority.MEDIUM)
        if i < 2:
            update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)
        elif i == 2:
            update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)
            update_ticket_status(team_id, ticket['id'], TicketStatus.DONE)

    dashboard = get_progress_dashboard(team_id)

    assert 'overall_progress' in dashboard
    assert 'progress_bar' in dashboard
    assert 'ticket_funnel' in dashboard
    assert 'velocity' in dashboard
    assert dashboard['ticket_funnel']['TODO'] == 2
    assert dashboard['ticket_funnel']['IN_PROGRESS'] == 2
    assert dashboard['ticket_funnel']['DONE'] == 1


def test_calculate_velocity(temp_team_dir, sample_manifest, sample_work_state):
    """Test velocity calculation."""
    team_id, _ = temp_team_dir

    # Create and complete tickets
    for i in range(3):
        ticket = create_ticket(team_id, f"Task {i}", "Test", "agent-001", TicketPriority.MEDIUM)
        update_ticket_status(team_id, ticket['id'], TicketStatus.IN_PROGRESS)
        update_ticket_status(team_id, ticket['id'], TicketStatus.DONE)

    velocity = calculate_velocity(team_id, lookback_days=1)

    # Should be ~3 tickets per day (allowing margin for timing)
    assert velocity >= 2.5


# ====================
# DAILY STANDUP TESTS
# ====================

def test_daily_standup_report(temp_team_dir, sample_manifest, sample_work_state):
    """Test daily standup report generation."""
    team_id, _ = temp_team_dir

    # Create tickets in various states
    completed = create_ticket(team_id, "Completed", "Test", "agent-001", TicketPriority.MEDIUM)
    update_ticket_status(team_id, completed['id'], TicketStatus.IN_PROGRESS)
    update_ticket_status(team_id, completed['id'], TicketStatus.DONE)

    in_progress = create_ticket(team_id, "In Progress", "Test", "agent-002", TicketPriority.HIGH)
    update_ticket_status(team_id, in_progress['id'], TicketStatus.IN_PROGRESS)

    report = generate_daily_standup_report(team_id)

    assert "Daily Standup Report" in report
    assert "Completed" in report
    assert "In Progress" in report
    assert "Blockers" in report
    assert "Risks" in report
    assert "Metrics" in report


# ====================
# COMMAND INTERFACE TESTS
# ====================

def test_dashboard_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test full dashboard command."""
    team_id, _ = temp_team_dir

    output = dashboard_command(team_id)

    assert "Team Dashboard" in output
    assert "Health Score" in output
    assert "Metrics" in output
    assert "Agent Status" in output
    assert "Blockers" in output


def test_health_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test health command."""
    team_id, _ = temp_team_dir

    output = health_command(team_id)

    assert "Team Health" in output
    assert "Score:" in output
    assert "Risks:" in output


def test_blockers_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test blockers command."""
    team_id, _ = temp_team_dir

    output = blockers_command(team_id)

    assert "Blocker Report" in output
    assert "Total Blockers:" in output


def test_agents_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test agents command."""
    team_id, _ = temp_team_dir

    output = agents_command(team_id)

    assert "Agent Status" in output


def test_standup_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test standup command."""
    team_id, _ = temp_team_dir

    output = standup_command(team_id)

    assert "Daily Standup Report" in output


def test_risks_command(temp_team_dir, sample_manifest, sample_work_state):
    """Test risks command."""
    team_id, _ = temp_team_dir

    output = risks_command(team_id)

    assert "Risk Report" in output


# ====================
# INTEGRATION TESTS
# ====================

def test_full_dashboard_integration(temp_team_dir, sample_manifest, sample_work_state):
    """Test full dashboard integration with real scenario."""
    team_id, _ = temp_team_dir

    # Scenario: Team with mixed ticket states and one blocker

    # Create tickets
    tickets = []
    for i in range(10):
        ticket = create_ticket(
            team_id,
            f"Feature {i}",
            f"Implement feature {i}",
            f"agent-00{i % 2 + 1}",
            TicketPriority.MEDIUM
        )
        tickets.append(ticket)

    # Complete some tickets
    for i in range(3):
        update_ticket_status(team_id, tickets[i]['id'], TicketStatus.IN_PROGRESS)
        update_ticket_status(team_id, tickets[i]['id'], TicketStatus.DONE)

    # Put some in progress
    for i in range(3, 6):
        update_ticket_status(team_id, tickets[i]['id'], TicketStatus.IN_PROGRESS)

    # Block one ticket
    update_ticket_status(team_id, tickets[6]['id'], TicketStatus.IN_PROGRESS)
    update_ticket_status(team_id, tickets[6]['id'], TicketStatus.BLOCKED, note="API dependency")

    # Get comprehensive health
    health = get_team_health(team_id)

    assert health['health_score'] > 0
    assert health['tickets']['done'] == 3
    assert health['tickets']['in_progress'] == 3
    assert health['tickets']['blocked'] == 1
    assert health['tickets']['todo'] == 4

    # Get agent status
    agent_feed = get_agent_status_feed(team_id)
    assert len(agent_feed) == 3  # 3 team members

    # Get blocker report
    blockers = get_blocker_report(team_id)
    assert len(blockers) == 1
    assert blockers[0]['ticket_id'] == tickets[6]['id']

    # Get progress dashboard
    dashboard = get_progress_dashboard(team_id)
    assert dashboard['ticket_funnel']['DONE'] == 3
    assert dashboard['ticket_funnel']['IN_PROGRESS'] == 3
    assert dashboard['ticket_funnel']['BLOCKED'] == 1

    # Generate standup report
    standup = generate_daily_standup_report(team_id)
    assert "3" in standup or "three" in standup.lower()  # 3 completed


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

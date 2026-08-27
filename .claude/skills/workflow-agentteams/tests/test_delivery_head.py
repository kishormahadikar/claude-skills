"""
Tests for Delivery Head meeting protocol and MoM system.

Tests cover:
- Meeting request flow
- MoM creation and distribution
- Agent inbox reading
- Team status reporting
- Direct agent messaging
- Deliverables tracking
- Command parsing
- Integration with ticket system
"""

import json
import os
import shutil
from pathlib import Path
from datetime import datetime

import pytest

from delivery_head import (
    handle_meeting_request,
    create_mom,
    distribute_mom,
    agent_read_mom_inbox,
    handle_team_status,
    handle_tell_agent,
    handle_deliverables,
    parse_client_command,
    format_inbox_entry,
    parse_unread_entries,
    mark_entries_read,
    extract_action_items,
    find_agent,
    load_manifest,
    save_manifest,
)

from ticket_system import (
    create_ticket,
    update_ticket_status,
    add_work_log_entry,
)


# Test fixtures
@pytest.fixture
def test_team_id():
    """Create test team ID."""
    return "test-team-20260826"


@pytest.fixture
def test_team_dir(test_team_id):
    """Create test team directory structure."""
    base_dir = Path(f".wf-agentteams/teams/{test_team_id}")

    # Clean up if exists
    if base_dir.exists():
        shutil.rmtree(base_dir)

    # Create structure
    base_dir.mkdir(parents=True)
    (base_dir / "tickets").mkdir()
    (base_dir / "scratchpads").mkdir()
    (base_dir / "meeting-logs").mkdir()
    (base_dir / "mom-inbox").mkdir()
    (base_dir / "deliverables").mkdir()
    (base_dir / "a2a-messages").mkdir()

    yield base_dir

    # Cleanup after tests
    if base_dir.exists():
        shutil.rmtree(base_dir)


@pytest.fixture
def test_manifest(test_team_id, test_team_dir):
    """Create test team manifest."""
    manifest = {
        "team_id": test_team_id,
        "project_name": "Test Project",
        "created_at": "2026-08-26T14:00:00Z",
        "status": "active",
        "hierarchy": {
            "delivery_head": {
                "role": "orchestrator"
            },
            "team_leads": [],
            "team_members": [
                {
                    "agent_id": "agent-researcher",
                    "role": "Research Analyst",
                    "status": "active",
                    "current_task": "TICKET-001",
                    "reports_to": "delivery_head"
                },
                {
                    "agent_id": "agent-developer",
                    "role": "Software Developer",
                    "status": "active",
                    "current_task": "TICKET-002",
                    "reports_to": "delivery_head"
                }
            ]
        },
        "client_context": {
            "budget": 5000,
            "timeline": "2 weeks"
        }
    }

    save_manifest(test_team_id, manifest)

    return manifest


@pytest.fixture
def test_work_state(test_team_id, test_team_dir):
    """Create test work state."""
    work_state = {
        "phase": "Phase 1: Execution",
        "overall_progress": 0.45,
        "tasks": {},
        "last_checkpoint": "2026-08-26T15:00:00Z"
    }

    work_state_path = test_team_dir / "work-state.json"
    with open(work_state_path, 'w') as f:
        json.dump(work_state, f, indent=2)

    return work_state


@pytest.fixture
def test_tickets(test_team_id):
    """Create test tickets."""
    tickets = []

    # Create 3 test tickets
    ticket1 = create_ticket(
        test_team_id,
        "Market Research",
        "Analyze market demographics",
        assigned_to="agent-researcher",
        priority="high"
    )
    update_ticket_status(test_team_id, ticket1['ticket_id'], "IN_PROGRESS")
    tickets.append(ticket1)

    ticket2 = create_ticket(
        test_team_id,
        "Backend API",
        "Build REST API endpoints",
        assigned_to="agent-developer",
        priority="high"
    )
    update_ticket_status(test_team_id, ticket2['ticket_id'], "IN_PROGRESS")
    tickets.append(ticket2)

    ticket3 = create_ticket(
        test_team_id,
        "Documentation",
        "Write API documentation",
        assigned_to="agent-developer",
        priority="medium",
        depends_on=[ticket2['ticket_id']]
    )
    tickets.append(ticket3)

    return tickets


# ====================
# TEST: Meeting Request
# ====================

def test_handle_meeting_request(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test meeting request creates MoM and distributes to agents."""

    client_message = "I want to change the pricing strategy from $10 to $8.50"
    topic = "Pricing Strategy"

    result = handle_meeting_request(test_team_id, client_message, topic)

    # Check result structure
    assert "delivery_head_response" in result
    assert "mom_id" in result
    assert "action_items" in result
    assert "context" in result

    # Check MoM was created
    mom_id = result['mom_id']
    assert mom_id.startswith("MOM-")

    mom_path = test_team_dir / "meeting-logs" / f"{mom_id}.md"
    assert mom_path.exists()

    # Check MoM content
    mom_content = mom_path.read_text()
    assert topic in mom_content
    assert client_message in mom_content
    assert "Test Project" in mom_content

    # Check meeting index updated
    index_path = test_team_dir / "meeting-logs" / "INDEX.md"
    assert index_path.exists()
    index_content = index_path.read_text()
    assert mom_id in index_content


def test_mom_creation(test_team_id, test_team_dir, test_manifest, test_work_state):
    """Test MoM creation with proper format."""

    client_message = "Please add dark mode to the app"
    dh_response = "Acknowledged. Will assign to UI team."
    context = {
        "project": "Test Project",
        "progress": 0.45,
        "active_agents": 2,
        "blockers": []
    }
    topic = "Feature Request"

    mom_id = create_mom(test_team_id, client_message, dh_response, context, topic)

    # Check MoM file exists
    mom_path = test_team_dir / "meeting-logs" / f"{mom_id}.md"
    assert mom_path.exists()

    # Parse MoM content
    content = mom_path.read_text()

    # Check frontmatter
    assert f"mom_id: {mom_id}" in content
    assert "project: Test Project" in content
    assert f"topic: {topic}" in content

    # Check sections
    assert "## Client Query" in content
    assert client_message in content
    assert "## Delivery Head Response" in content
    assert dh_response in content
    assert "## Current Status Summary" in content
    assert "45.0%" in content


# ====================
# TEST: MoM Distribution
# ====================

def test_mom_distribution(test_team_id, test_team_dir, test_manifest, test_work_state):
    """Test MoM distribution to agents."""

    # Create MoM
    client_message = "Update pricing model"
    dh_response = "Will assign to financial analyst"
    context = {"project": "Test", "progress": 0.5, "active_agents": 2, "blockers": []}

    mom_id = create_mom(test_team_id, client_message, dh_response, context, "Pricing")

    # Create action items
    action_items = [
        {
            "description": "Update financial model with new pricing",
            "assigned_to": "agent-researcher",
            "priority": "high",
            "deadline": "EOD"
        }
    ]

    # Distribute
    distribute_mom(test_team_id, mom_id, action_items)

    # Check inbox file created
    inbox_path = test_team_dir / "mom-inbox" / "agent-researcher-inbox.md"
    assert inbox_path.exists()

    # Check inbox content
    inbox_content = inbox_path.read_text()
    assert "[UNREAD]" in inbox_content
    assert mom_id in inbox_content
    assert "Update financial model with new pricing" in inbox_content
    assert "Priority: high" in inbox_content


def test_agent_read_mom_inbox(test_team_id, test_team_dir, test_manifest):
    """Test agent reading MoM inbox."""

    # Create inbox entry
    inbox_path = test_team_dir / "mom-inbox" / "agent-researcher-inbox.md"
    inbox_content = """
============================================================
[UNREAD] MOM-20260826-143022
============================================================

# MoM Notification: MOM-20260826-143022

**To:** agent-researcher
**From:** Delivery Head
**Priority:** High
**Action Required:** Yes

---

## Your Action Items

1. **Update financial model with new pricing**
   - Priority: high
   - Deadline: EOD

---
"""
    inbox_path.write_text(inbox_content)

    # Agent reads inbox
    unread = agent_read_mom_inbox(test_team_id, "agent-researcher")

    # Check unread entries
    assert len(unread) == 1
    assert unread[0]['mom_id'] == "MOM-20260826-143022"
    assert "Update financial model with new pricing" in unread[0]['action_items'][0]

    # Check marked as read
    updated_content = inbox_path.read_text()
    assert "[READ]" in updated_content
    assert "[UNREAD]" not in updated_content


def test_parse_unread_entries(test_team_id):
    """Test parsing unread entries from inbox."""

    inbox_content = """
============================================================
[UNREAD] MOM-001
============================================================

Content for MOM-001

1. **Action item 1**
2. **Action item 2**

============================================================
[UNREAD] MOM-002
============================================================

Content for MOM-002

1. **Action item 3**

============================================================
[READ] MOM-003
============================================================

Already read content
"""

    entries = parse_unread_entries(inbox_content)

    assert len(entries) == 2
    assert entries[0]['mom_id'] == "MOM-001"
    assert len(entries[0]['action_items']) == 2
    assert entries[1]['mom_id'] == "MOM-002"
    assert len(entries[1]['action_items']) == 1


# ====================
# TEST: Team Status
# ====================

def test_handle_team_status(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test team status reporting."""

    status = handle_team_status(test_team_id)

    # Check it's a formatted string
    assert isinstance(status, str)

    # Check key information present
    assert "Test Project" in status
    assert test_team_id in status
    assert "active" in status.lower()
    assert "45.0%" in status  # Progress
    assert "Active: 2" in status  # 2 active agents

    # Check ticket counts
    assert "Total: 3" in status  # 3 tickets created
    assert "In Progress: 2" in status


def test_handle_team_status_with_blockers(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test team status with blocked tickets."""

    # Block one ticket
    update_ticket_status(test_team_id, "TICKET-003", "BLOCKED", "Waiting on TICKET-002")

    status = handle_team_status(test_team_id)

    assert "Blocked: 1" in status


# ====================
# TEST: Tell Agent
# ====================

def test_handle_tell_agent(test_team_id, test_team_dir, test_manifest):
    """Test direct message to agent."""

    message = "Please add error handling to the API endpoints"

    result = handle_tell_agent(test_team_id, "agent-developer", message)

    # Check result
    assert result['delivered'] is True
    assert result['agent_id'] == "agent-developer"
    assert "msg_id" in result

    # Check message file created
    msg_path = test_team_dir / "a2a-messages" / "agent-developer-from-client.md"
    assert msg_path.exists()

    # Check message content
    msg_content = msg_path.read_text()
    assert message in msg_content
    assert "from: Client" in msg_content.lower()
    assert "agent-developer" in msg_content


def test_handle_tell_agent_not_found(test_team_id, test_team_dir, test_manifest):
    """Test telling non-existent agent."""

    result = handle_tell_agent(test_team_id, "agent-nonexistent", "Test message")

    assert "error" in result
    assert "not found" in result['error']


# ====================
# TEST: Deliverables
# ====================

def test_handle_deliverables_empty(test_team_id, test_team_dir, test_manifest):
    """Test deliverables with no files."""

    result = handle_deliverables(test_team_id)

    assert "deliverables" in result
    assert "report" in result
    assert len(result['deliverables']) == 0


def test_handle_deliverables_with_files(test_team_id, test_team_dir, test_manifest, test_tickets):
    """Test deliverables with files and ticket deliverables."""

    # Create deliverable file
    deliv_path = test_team_dir / "deliverables" / "report.md"
    deliv_path.write_text("# Test Report\n\nContent here")

    # Add deliverable to ticket
    from ticket_system import add_deliverable
    add_deliverable(test_team_id, "TICKET-001", "Market research analysis completed")

    result = handle_deliverables(test_team_id)

    assert len(result['deliverables']) == 2

    # Check file deliverable
    file_delivs = [d for d in result['deliverables'] if 'filename' in d]
    assert len(file_delivs) == 1
    assert file_delivs[0]['filename'] == "report.md"

    # Check ticket deliverable
    ticket_delivs = [d for d in result['deliverables'] if 'ticket_id' in d]
    assert len(ticket_delivs) == 1
    assert ticket_delivs[0]['ticket_id'] == "TICKET-001"


# ====================
# TEST: Command Parsing
# ====================

def test_parse_meeting_command(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test parsing meeting command."""

    command = "/meeting Pricing Strategy: Change base rate to $8.50"

    result = parse_client_command(command, test_team_id)

    assert "mom_id" in result
    assert "delivery_head_response" in result


def test_parse_team_status_command(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test parsing team-status command."""

    command = "/team-status"

    result = parse_client_command(command, test_team_id)

    assert result['success'] is True
    assert "report" in result
    assert "Test Project" in result['report']


def test_parse_tell_command(test_team_id, test_team_dir, test_manifest):
    """Test parsing tell command."""

    command = "/tell agent-researcher Please add more data sources"

    result = parse_client_command(command, test_team_id)

    assert result['delivered'] is True
    assert result['agent_id'] == "agent-researcher"


def test_parse_deliverables_command(test_team_id, test_team_dir, test_manifest):
    """Test parsing deliverables command."""

    command = "/deliverables"

    result = parse_client_command(command, test_team_id)

    assert "deliverables" in result
    assert "report" in result


def test_parse_unknown_command(test_team_id):
    """Test parsing unknown command."""

    command = "/unknown-command"

    result = parse_client_command(command, test_team_id)

    assert "error" in result
    assert "Unknown command" in result['error']


# ====================
# TEST: Helper Functions
# ====================

def test_find_agent(test_manifest):
    """Test finding agent in manifest."""

    agent = find_agent(test_manifest, "agent-researcher")

    assert agent is not None
    assert agent['agent_id'] == "agent-researcher"
    assert agent['role'] == "Research Analyst"


def test_find_agent_not_found(test_manifest):
    """Test finding non-existent agent."""

    agent = find_agent(test_manifest, "agent-nonexistent")

    assert agent is None


def test_extract_action_items(test_manifest):
    """Test extracting action items from response."""

    response = "We need to change the pricing model and update the financial projections."

    action_items = extract_action_items(response, test_manifest)

    # Should create action items for active agents
    assert isinstance(action_items, list)
    # Action items only created when keywords present
    assert len(action_items) > 0


def test_format_inbox_entry():
    """Test formatting inbox entry for agent."""

    mom_id = "MOM-20260826-143022"
    mom_content = "Full meeting minutes content here"
    agent_actions = [
        {
            "description": "Update pricing model",
            "priority": "high",
            "deadline": "EOD"
        }
    ]
    agent_id = "agent-researcher"

    entry = format_inbox_entry(mom_id, mom_content, agent_actions, agent_id)

    # Check structure
    assert mom_id in entry
    assert agent_id in entry
    assert "Action Required: Yes" in entry
    assert "Update pricing model" in entry
    assert "Priority: high" in entry


# ====================
# TEST: Integration Scenarios
# ====================

def test_full_meeting_flow(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test complete meeting flow from request to agent reading inbox."""

    # Step 1: Client calls meeting
    client_message = "I need the API to support pagination. Please add limit/offset params."
    topic = "API Enhancement"

    result = handle_meeting_request(test_team_id, client_message, topic)

    assert "mom_id" in result
    mom_id = result['mom_id']

    # Step 2: Check MoM was created
    mom_path = test_team_dir / "meeting-logs" / f"{mom_id}.md"
    assert mom_path.exists()

    # Step 3: Agent reads inbox
    unread_researcher = agent_read_mom_inbox(test_team_id, "agent-researcher")
    unread_developer = agent_read_mom_inbox(test_team_id, "agent-developer")

    # At least one agent should have received MoM
    total_unread = len(unread_researcher) + len(unread_developer)
    assert total_unread > 0


def test_multiple_meetings(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test multiple meetings create separate MoMs."""

    # Meeting 1
    result1 = handle_meeting_request(test_team_id, "First meeting topic", "Topic 1")
    mom_id1 = result1['mom_id']

    # Meeting 2
    result2 = handle_meeting_request(test_team_id, "Second meeting topic", "Topic 2")
    mom_id2 = result2['mom_id']

    # Check both MoMs exist
    assert mom_id1 != mom_id2
    assert (test_team_dir / "meeting-logs" / f"{mom_id1}.md").exists()
    assert (test_team_dir / "meeting-logs" / f"{mom_id2}.md").exists()

    # Check index has both
    index_path = test_team_dir / "meeting-logs" / "INDEX.md"
    index_content = index_path.read_text()
    assert mom_id1 in index_content
    assert mom_id2 in index_content


def test_meeting_with_blocked_tickets(test_team_id, test_team_dir, test_manifest, test_work_state, test_tickets):
    """Test meeting shows blocked tickets in context."""

    # Block a ticket
    update_ticket_status(test_team_id, "TICKET-003", "BLOCKED", "Waiting on API completion")

    # Call meeting
    result = handle_meeting_request(test_team_id, "Status check", "Progress Review")

    # Check context includes blockers
    assert len(result['context']['blockers']) == 1
    assert result['context']['blockers'][0]['ticket_id'] == "TICKET-003"


# ====================
# RUN TESTS
# ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

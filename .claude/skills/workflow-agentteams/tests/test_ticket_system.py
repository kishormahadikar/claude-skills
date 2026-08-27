"""
Comprehensive tests for ticket_system.py

Tests ticket creation, status updates, work logs, dependencies,
scratchpads, and all core functionality.
"""

import os
import shutil
import tempfile
from pathlib import Path

import pytest

from ticket_system import (
    TicketStatus,
    TicketPriority,
    create_ticket,
    load_ticket,
    save_ticket,
    update_ticket_status,
    add_work_log_entry,
    add_finding,
    add_deliverable,
    get_agent_current_ticket,
    get_blocked_tickets,
    list_tickets,
    detect_circular_dependencies,
    calculate_critical_path,
    create_scratchpad,
    append_to_scratchpad,
    read_scratchpad,
    get_last_scratchpad_update,
    VALID_TRANSITIONS,
)


@pytest.fixture
def temp_team():
    """Create temporary team directory for testing."""
    # Create temp directory
    temp_dir = tempfile.mkdtemp()
    original_cwd = os.getcwd()
    os.chdir(temp_dir)

    team_id = "test-team-001"

    yield team_id

    # Cleanup
    os.chdir(original_cwd)
    shutil.rmtree(temp_dir)


class TestTicketCreation:
    """Test ticket creation and basic operations."""

    def test_create_basic_ticket(self, temp_team):
        """Test creating a basic ticket."""
        ticket = create_ticket(
            temp_team,
            title="Test Ticket",
            description="This is a test ticket",
            assigned_to="agent-1",
            priority="high"
        )

        assert ticket["ticket_id"] == "TICKET-001"
        assert ticket["title"] == "Test Ticket"
        assert ticket["status"] == "TODO"
        assert ticket["assigned_to"] == "agent-1"
        assert ticket["priority"] == "high"
        assert ticket["depends_on"] == []
        assert ticket["blocks"] == []
        assert ticket["work_log"] == []

    def test_create_ticket_with_dependencies(self, temp_team):
        """Test creating ticket with dependencies."""
        # Create dependency ticket first
        dep_ticket = create_ticket(
            temp_team,
            title="Dependency Ticket",
            description="Must complete first"
        )

        # Create ticket that depends on it
        ticket = create_ticket(
            temp_team,
            title="Dependent Ticket",
            description="Depends on other ticket",
            depends_on=[dep_ticket["ticket_id"]]
        )

        assert ticket["depends_on"] == ["TICKET-001"]

        # Check that dependency ticket has blocks field updated
        dep_ticket_loaded = load_ticket(temp_team, dep_ticket["ticket_id"])
        assert "TICKET-002" in dep_ticket_loaded["blocks"]

    def test_auto_increment_ticket_ids(self, temp_team):
        """Test that ticket IDs auto-increment."""
        ticket1 = create_ticket(temp_team, "Ticket 1", "Description 1")
        ticket2 = create_ticket(temp_team, "Ticket 2", "Description 2")
        ticket3 = create_ticket(temp_team, "Ticket 3", "Description 3")

        assert ticket1["ticket_id"] == "TICKET-001"
        assert ticket2["ticket_id"] == "TICKET-002"
        assert ticket3["ticket_id"] == "TICKET-003"

    def test_load_nonexistent_ticket(self, temp_team):
        """Test loading a ticket that doesn't exist."""
        ticket = load_ticket(temp_team, "TICKET-999")
        assert ticket is None


class TestTicketStatusTransitions:
    """Test status transitions and validation."""

    def test_valid_status_transition(self, temp_team):
        """Test valid status transition."""
        ticket = create_ticket(temp_team, "Test", "Description")

        # TODO -> IN_PROGRESS is valid
        updated = update_ticket_status(
            temp_team,
            ticket["ticket_id"],
            "IN_PROGRESS",
            "Started work"
        )

        assert updated["status"] == "IN_PROGRESS"
        assert len(updated["work_log"]) == 1
        assert "TODO → IN_PROGRESS" in updated["work_log"][0]["entry"]

    def test_invalid_status_transition(self, temp_team):
        """Test invalid status transition raises error."""
        ticket = create_ticket(temp_team, "Test", "Description")

        # TODO -> REVIEW is invalid
        with pytest.raises(ValueError, match="Invalid transition"):
            update_ticket_status(temp_team, ticket["ticket_id"], "REVIEW")

    def test_status_transition_sequence(self, temp_team):
        """Test full status transition sequence."""
        ticket = create_ticket(temp_team, "Test", "Description")

        # TODO -> IN_PROGRESS
        update_ticket_status(temp_team, ticket["ticket_id"], "IN_PROGRESS")

        # IN_PROGRESS -> REVIEW
        update_ticket_status(temp_team, ticket["ticket_id"], "REVIEW")

        # REVIEW -> DONE
        updated = update_ticket_status(temp_team, ticket["ticket_id"], "DONE")

        assert updated["status"] == "DONE"
        assert len(updated["work_log"]) == 3

    def test_terminal_state_no_transitions(self, temp_team):
        """Test that DONE and CANCELLED are terminal states."""
        ticket = create_ticket(temp_team, "Test", "Description")

        # Move to DONE
        update_ticket_status(temp_team, ticket["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, ticket["ticket_id"], "DONE")

        # Try to transition from DONE (should fail)
        with pytest.raises(ValueError, match="Invalid transition"):
            update_ticket_status(temp_team, ticket["ticket_id"], "IN_PROGRESS")


class TestWorkLogs:
    """Test work log functionality."""

    def test_add_work_log_entry(self, temp_team):
        """Test adding work log entries."""
        ticket = create_ticket(temp_team, "Test", "Description")

        add_work_log_entry(temp_team, ticket["ticket_id"], "Started analysis")
        add_work_log_entry(temp_team, ticket["ticket_id"], "Found issue in module X")

        updated = load_ticket(temp_team, ticket["ticket_id"])
        assert len(updated["work_log"]) == 2
        assert "Started analysis" in updated["work_log"][0]["entry"]
        assert "Found issue" in updated["work_log"][1]["entry"]

    def test_work_log_timestamps(self, temp_team):
        """Test that work log entries have timestamps."""
        ticket = create_ticket(temp_team, "Test", "Description")
        add_work_log_entry(temp_team, ticket["ticket_id"], "Test entry")

        updated = load_ticket(temp_team, ticket["ticket_id"])
        assert "timestamp" in updated["work_log"][0]
        assert updated["work_log"][0]["timestamp"]  # Not empty


class TestFindingsAndDeliverables:
    """Test findings and deliverables tracking."""

    def test_add_findings(self, temp_team):
        """Test adding findings to ticket."""
        ticket = create_ticket(temp_team, "Test", "Description")

        add_finding(temp_team, ticket["ticket_id"], "Missing index on user_id")
        add_finding(temp_team, ticket["ticket_id"], "N+1 query in posts endpoint")

        updated = load_ticket(temp_team, ticket["ticket_id"])
        assert len(updated["findings"]) == 2
        assert "Missing index" in updated["findings"][0]

    def test_add_deliverables(self, temp_team):
        """Test adding deliverables to ticket."""
        ticket = create_ticket(temp_team, "Test", "Description")

        add_deliverable(temp_team, ticket["ticket_id"], "deliverables/analysis.md")
        add_deliverable(temp_team, ticket["ticket_id"], "deliverables/migration.sql")

        updated = load_ticket(temp_team, ticket["ticket_id"])
        assert len(updated["deliverables"]) == 2
        assert "analysis.md" in updated["deliverables"][0]


class TestTicketQueries:
    """Test ticket querying and filtering."""

    def test_get_agent_current_ticket(self, temp_team):
        """Test getting agent's current ticket."""
        # Create tickets for different agents
        ticket1 = create_ticket(temp_team, "Task 1", "Desc 1", assigned_to="agent-1")
        ticket2 = create_ticket(temp_team, "Task 2", "Desc 2", assigned_to="agent-2")
        ticket3 = create_ticket(temp_team, "Task 3", "Desc 3", assigned_to="agent-1")

        # Move ticket1 to DONE
        update_ticket_status(temp_team, ticket1["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, ticket1["ticket_id"], "DONE")

        # Get agent-1's current ticket (should be ticket3, not ticket1)
        current = get_agent_current_ticket(temp_team, "agent-1")
        assert current["ticket_id"] == "TICKET-003"

    def test_get_blocked_tickets(self, temp_team):
        """Test getting all blocked tickets."""
        ticket1 = create_ticket(temp_team, "Task 1", "Desc 1")
        ticket2 = create_ticket(temp_team, "Task 2", "Desc 2")
        ticket3 = create_ticket(temp_team, "Task 3", "Desc 3")

        # Move tickets to BLOCKED
        update_ticket_status(temp_team, ticket1["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, ticket1["ticket_id"], "BLOCKED")

        update_ticket_status(temp_team, ticket3["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, ticket3["ticket_id"], "BLOCKED")

        blocked = get_blocked_tickets(temp_team)
        assert len(blocked) == 2
        assert blocked[0]["ticket_id"] == "TICKET-001"
        assert blocked[1]["ticket_id"] == "TICKET-003"

    def test_list_tickets_with_filters(self, temp_team):
        """Test listing tickets with filters."""
        create_ticket(temp_team, "Task 1", "Desc", assigned_to="agent-1", priority="high")
        create_ticket(temp_team, "Task 2", "Desc", assigned_to="agent-2", priority="low")
        create_ticket(temp_team, "Task 3", "Desc", assigned_to="agent-1", priority="medium")

        # Filter by assigned_to
        agent1_tickets = list_tickets(temp_team, filters={"assigned_to": "agent-1"})
        assert len(agent1_tickets) == 2

        # Filter by priority
        high_priority = list_tickets(temp_team, filters={"priority": "high"})
        assert len(high_priority) == 1
        assert high_priority[0]["title"] == "Task 1"

    def test_list_all_tickets(self, temp_team):
        """Test listing all tickets without filters."""
        create_ticket(temp_team, "Task 1", "Desc")
        create_ticket(temp_team, "Task 2", "Desc")
        create_ticket(temp_team, "Task 3", "Desc")

        all_tickets = list_tickets(temp_team)
        assert len(all_tickets) == 3


class TestDependencyNotifications:
    """Test dependency resolution and notifications."""

    def test_dependency_completion_notifies_blocked(self, temp_team):
        """Test that completing dependency notifies blocked tickets."""
        # Create dependency chain
        dep = create_ticket(temp_team, "Dependency", "Must complete first")
        blocked = create_ticket(
            temp_team,
            "Blocked Task",
            "Waiting on dependency",
            depends_on=[dep["ticket_id"]]
        )

        # Mark blocked ticket as BLOCKED
        update_ticket_status(temp_team, blocked["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, blocked["ticket_id"], "BLOCKED")

        # Complete dependency
        update_ticket_status(temp_team, dep["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, dep["ticket_id"], "DONE")

        # Check that blocked ticket received notification
        blocked_ticket = load_ticket(temp_team, blocked["ticket_id"])
        work_log_text = str(blocked_ticket["work_log"])
        assert "blocker removed" in work_log_text or "completed" in work_log_text

    def test_multiple_dependencies_all_must_complete(self, temp_team):
        """Test that ticket waits for all dependencies."""
        dep1 = create_ticket(temp_team, "Dep 1", "First dependency")
        dep2 = create_ticket(temp_team, "Dep 2", "Second dependency")
        blocked = create_ticket(
            temp_team,
            "Blocked Task",
            "Needs both",
            depends_on=[dep1["ticket_id"], dep2["ticket_id"]]
        )

        update_ticket_status(temp_team, blocked["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, blocked["ticket_id"], "BLOCKED")

        # Complete only first dependency
        update_ticket_status(temp_team, dep1["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, dep1["ticket_id"], "DONE")

        # Should NOT get notification yet (dep2 still incomplete)
        blocked_ticket = load_ticket(temp_team, blocked["ticket_id"])
        initial_log_count = len(blocked_ticket["work_log"])

        # Complete second dependency
        update_ticket_status(temp_team, dep2["ticket_id"], "IN_PROGRESS")
        update_ticket_status(temp_team, dep2["ticket_id"], "DONE")

        # NOW should get notification
        blocked_ticket = load_ticket(temp_team, blocked["ticket_id"])
        assert len(blocked_ticket["work_log"]) > initial_log_count


class TestCircularDependencies:
    """Test circular dependency detection."""

    def test_detect_simple_circular_dependency(self, temp_team):
        """Test detecting A -> B -> A cycle."""
        ticket_a = create_ticket(temp_team, "A", "Task A")
        ticket_b = create_ticket(
            temp_team,
            "B",
            "Task B",
            depends_on=[ticket_a["ticket_id"]]
        )

        # Manually create circular dependency (A depends on B)
        ticket_a_data = load_ticket(temp_team, ticket_a["ticket_id"])
        ticket_a_data["depends_on"] = [ticket_b["ticket_id"]]
        save_ticket(temp_team, ticket_a["ticket_id"], ticket_a_data)

        cycles = detect_circular_dependencies(temp_team)
        assert len(cycles) > 0
        assert ticket_a["ticket_id"] in cycles[0]
        assert ticket_b["ticket_id"] in cycles[0]

    def test_no_circular_dependencies(self, temp_team):
        """Test that valid dependency graph has no cycles."""
        ticket_a = create_ticket(temp_team, "A", "Task A")
        ticket_b = create_ticket(
            temp_team,
            "B",
            "Task B",
            depends_on=[ticket_a["ticket_id"]]
        )
        ticket_c = create_ticket(
            temp_team,
            "C",
            "Task C",
            depends_on=[ticket_b["ticket_id"]]
        )

        cycles = detect_circular_dependencies(temp_team)
        assert len(cycles) == 0


class TestCriticalPath:
    """Test critical path calculation."""

    def test_calculate_simple_critical_path(self, temp_team):
        """Test critical path for simple linear dependency."""
        ticket_a = create_ticket(temp_team, "A", "Task A")
        ticket_b = create_ticket(
            temp_team,
            "B",
            "Task B",
            depends_on=[ticket_a["ticket_id"]]
        )
        ticket_c = create_ticket(
            temp_team,
            "C",
            "Task C",
            depends_on=[ticket_b["ticket_id"]]
        )

        path, depth = calculate_critical_path(temp_team)

        assert depth == 3
        assert path == ["TICKET-001", "TICKET-002", "TICKET-003"]

    def test_calculate_branching_critical_path(self, temp_team):
        """Test critical path with branching dependencies."""
        # Create diamond pattern:
        #     A
        #    / \
        #   B   C
        #    \ /
        #     D
        ticket_a = create_ticket(temp_team, "A", "Task A")
        ticket_b = create_ticket(
            temp_team,
            "B",
            "Task B",
            depends_on=[ticket_a["ticket_id"]]
        )
        ticket_c = create_ticket(
            temp_team,
            "C",
            "Task C",
            depends_on=[ticket_a["ticket_id"]]
        )
        ticket_d = create_ticket(
            temp_team,
            "D",
            "Task D",
            depends_on=[ticket_b["ticket_id"], ticket_c["ticket_id"]]
        )

        path, depth = calculate_critical_path(temp_team)

        assert depth == 3
        assert path[0] == "TICKET-001"  # A
        assert path[-1] == "TICKET-004"  # D


class TestScratchpads:
    """Test scratchpad functionality."""

    def test_create_scratchpad(self, temp_team):
        """Test creating scratchpad for agent."""
        create_scratchpad(temp_team, "agent-1")

        content = read_scratchpad(temp_team, "agent-1")
        assert "Scratchpad: agent-1" in content
        assert "Current Task" in content

    def test_append_to_scratchpad(self, temp_team):
        """Test appending content to scratchpad."""
        create_scratchpad(temp_team, "agent-1")

        append_to_scratchpad(temp_team, "agent-1", "Started work on task A")
        append_to_scratchpad(temp_team, "agent-1", "Found bug in module X")

        content = read_scratchpad(temp_team, "agent-1")
        assert "Started work on task A" in content
        assert "Found bug in module X" in content

    def test_read_scratchpad_last_n_lines(self, temp_team):
        """Test reading last N lines of scratchpad."""
        create_scratchpad(temp_team, "agent-1")

        # Add multiple entries
        for i in range(10):
            append_to_scratchpad(temp_team, "agent-1", f"Entry {i}")

        # Read last 5 lines
        last_lines = read_scratchpad(temp_team, "agent-1", last_n_lines=5)
        lines = last_lines.split('\n')
        assert len(lines) <= 5

    def test_get_last_scratchpad_update(self, temp_team):
        """Test getting timestamp of last scratchpad update."""
        create_scratchpad(temp_team, "agent-1")

        timestamp = get_last_scratchpad_update(temp_team, "agent-1")
        assert timestamp is not None
        assert "T" in timestamp  # ISO format

    def test_scratchpad_nonexistent_agent(self, temp_team):
        """Test reading scratchpad for agent without one."""
        content = read_scratchpad(temp_team, "nonexistent-agent")
        assert content == ""

        timestamp = get_last_scratchpad_update(temp_team, "nonexistent-agent")
        assert timestamp is None


class TestMarkdownPersistence:
    """Test markdown save/load persistence."""

    def test_save_and_load_ticket(self, temp_team):
        """Test that tickets persist correctly to markdown."""
        original = create_ticket(
            temp_team,
            title="Test Ticket",
            description="Test description",
            assigned_to="agent-1",
            priority="high"
        )

        add_work_log_entry(temp_team, original["ticket_id"], "Test log entry")
        add_finding(temp_team, original["ticket_id"], "Test finding")
        add_deliverable(temp_team, original["ticket_id"], "test.md")

        # Reload from disk
        loaded = load_ticket(temp_team, original["ticket_id"])

        assert loaded["title"] == original["title"]
        assert loaded["description"] == original["description"]
        assert loaded["assigned_to"] == original["assigned_to"]
        assert loaded["priority"] == original["priority"]
        assert len(loaded["work_log"]) == 1
        assert len(loaded["findings"]) == 1
        assert len(loaded["deliverables"]) == 1

    def test_markdown_format_readable(self, temp_team):
        """Test that markdown files are human-readable."""
        ticket = create_ticket(
            temp_team,
            title="Readable Ticket",
            description="This should be readable",
            assigned_to="agent-1"
        )

        # Read raw markdown file
        ticket_path = Path(f".wf-agentteams/teams/{temp_team}/tickets/{ticket['ticket_id']}.md")
        markdown = ticket_path.read_text()

        # Check for key readable elements
        assert "# TICKET-001: Readable Ticket" in markdown
        assert "## Description" in markdown
        assert "## Work Log" in markdown
        assert "## Findings" in markdown
        assert "## Deliverables" in markdown


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

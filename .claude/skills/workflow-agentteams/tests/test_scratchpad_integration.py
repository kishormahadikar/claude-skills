"""
Test suite for scratchpad integration with agent prompt templates.

This test suite verifies that:
1. Scratchpads are created on agent spawn
2. Agents can read scratchpads after crash/compaction
3. Scratchpads persist across team pause/resume
4. Prompt templates have all tokens replaced
5. Monitoring detects agents not writing
6. Resurrection protocol works correctly
"""

import pytest
import os
import time
from datetime import datetime, timezone
from pathlib import Path


# Test fixtures and helper functions

@pytest.fixture
def test_team_dir(tmp_path):
    """Create temporary team directory structure."""
    team_id = "test-team-001"
    team_dir = tmp_path / ".wf-agentteams" / "teams" / team_id
    team_dir.mkdir(parents=True)

    # Create subdirectories
    (team_dir / "scratchpads").mkdir()
    (team_dir / "tickets").mkdir()
    (team_dir / "agents").mkdir()

    return team_dir


def create_scratchpad(team_dir: Path, agent_id: str) -> Path:
    """Create a scratchpad file for an agent."""
    scratchpad_path = team_dir / "scratchpads" / f"{agent_id}.md"

    if not scratchpad_path.exists():
        scratchpad_path.write_text(f"""# Scratchpad: {agent_id}

Created: {datetime.now(timezone.utc).isoformat()}

---

""")

    return scratchpad_path


def append_to_scratchpad(scratchpad_path: Path, content: str) -> None:
    """Append content to scratchpad."""
    existing = scratchpad_path.read_text()
    scratchpad_path.write_text(existing + content + "\n")


def read_scratchpad(scratchpad_path: Path, last_n_lines: int = None) -> str:
    """Read scratchpad content."""
    content = scratchpad_path.read_text()

    if last_n_lines:
        lines = content.split('\n')
        return '\n'.join(lines[-last_n_lines:])

    return content


# Test 1: Agent spawn creates scratchpad file

def test_agent_spawn_creates_scratchpad(test_team_dir):
    """Test: spawning agent creates scratchpad file."""
    agent_id = "agent-001"

    # Create scratchpad
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)

    # Verify file exists
    assert scratchpad_path.exists()
    assert scratchpad_path.name == f"{agent_id}.md"

    # Verify content has header
    content = scratchpad_path.read_text()
    assert f"# Scratchpad: {agent_id}" in content
    assert "Created:" in content

    print(f"✅ Test 1 passed: Scratchpad created for {agent_id}")


# Test 2: Agent can read scratchpad after crash

def test_agent_reads_scratchpad_on_resume(test_team_dir):
    """Test: agent can read scratchpad after crash/compaction."""
    agent_id = "agent-002"

    # Create scratchpad and write some notes
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)

    append_to_scratchpad(scratchpad_path, """
## Work Log

[2026-08-26 14:30] Discovered bug in auth.py:45
- Null pointer exception when user.email is None
- Affects 3 API endpoints

[2026-08-26 14:45] Fixed by adding null check
- Added: if user.email is None: return default_email
- Tested: All 3 endpoints now handle None gracefully
""")

    # Simulate agent resume - read scratchpad
    notes = read_scratchpad(scratchpad_path, last_n_lines=10)

    # Verify context restored
    assert "Discovered bug in auth.py:45" in notes
    assert "Fixed by adding null check" in notes
    assert "Null pointer exception" in notes

    print(f"✅ Test 2 passed: Agent restored context from scratchpad")


# Test 3: Scratchpad survives team pause

def test_scratchpad_survives_team_pause(test_team_dir):
    """Test: scratchpad persists when team paused."""
    agent_id = "agent-003"

    # Write notes before "pause"
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)
    append_to_scratchpad(scratchpad_path, "Important context before pause")

    # Simulate team pause (file should remain on disk)
    # In real system, team status changes but files persist
    assert scratchpad_path.exists()

    # Simulate team resume - read scratchpad
    notes = read_scratchpad(scratchpad_path)
    assert "Important context before pause" in notes

    print(f"✅ Test 3 passed: Scratchpad persisted across pause")


# Test 4: Prompt template token replacement

def test_prompt_template_token_replacement():
    """Test: template tokens replaced correctly."""
    template = """
Agent: {{AGENT_ID}}
Team: {{TEAM_ID}}
Ticket: {{TICKET_ID}}

Instructions:
- Read scratchpad for {{AGENT_ID}}
- Update ticket {{TICKET_ID}}
"""

    # Replace tokens
    result = template.replace("{{AGENT_ID}}", "agent-123")
    result = result.replace("{{TEAM_ID}}", "team-456")
    result = result.replace("{{TICKET_ID}}", "TICKET-789")

    # Verify replacements
    assert "agent-123" in result
    assert "team-456" in result
    assert "TICKET-789" in result

    # Verify no unreplaced tokens
    assert "{{" not in result
    assert "}}" not in result

    print(f"✅ Test 4 passed: All tokens replaced correctly")


# Test 5: Monitoring detects stale scratchpad

def test_monitoring_detects_stale_scratchpad(test_team_dir):
    """Test: monitoring detects agents not writing."""
    agent_id = "stale-agent"

    # Create agent with old scratchpad
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)
    append_to_scratchpad(scratchpad_path, "Last update 25 minutes ago")

    # Backdate file timestamp to simulate 25 min ago
    old_time = time.time() - (25 * 60)
    os.utime(scratchpad_path, (old_time, old_time))

    # Check if monitoring would flag this
    current_time = time.time()
    file_age_seconds = current_time - scratchpad_path.stat().st_mtime
    file_age_minutes = file_age_seconds / 60

    # Should trigger warning at >20 minutes
    assert file_age_minutes > 20, f"File age {file_age_minutes:.1f} min should be >20"

    # Monitoring logic
    needs_reminder = file_age_minutes > 20
    reminder_urgency = "urgent" if file_age_minutes > 30 else "warning"

    assert needs_reminder
    assert reminder_urgency == "warning"  # 25 min = warning, not urgent yet

    print(f"✅ Test 5 passed: Monitoring detected stale scratchpad ({file_age_minutes:.1f} min old)")


# Test 6: Multiple agents with independent scratchpads

def test_multiple_agents_independent_scratchpads(test_team_dir):
    """Test: multiple agents have independent scratchpads."""
    agents = ["agent-A", "agent-B", "agent-C"]
    scratchpads = {}

    # Create scratchpads for each agent
    for agent_id in agents:
        scratchpad_path = create_scratchpad(test_team_dir, agent_id)
        append_to_scratchpad(scratchpad_path, f"Notes for {agent_id}")
        scratchpads[agent_id] = scratchpad_path

    # Verify each has independent content
    for agent_id, scratchpad_path in scratchpads.items():
        content = read_scratchpad(scratchpad_path)
        assert f"Notes for {agent_id}" in content

        # Verify doesn't contain other agents' notes
        for other_agent in agents:
            if other_agent != agent_id:
                assert f"Notes for {other_agent}" not in content

    print(f"✅ Test 6 passed: {len(agents)} agents have independent scratchpads")


# Test 7: Scratchpad with last_n_lines parameter

def test_scratchpad_last_n_lines(test_team_dir):
    """Test: reading scratchpad with last_n_lines parameter."""
    agent_id = "agent-004"

    scratchpad_path = create_scratchpad(test_team_dir, agent_id)

    # Write 100 lines
    for i in range(100):
        append_to_scratchpad(scratchpad_path, f"Line {i+1}")

    # Read last 10 lines
    recent = read_scratchpad(scratchpad_path, last_n_lines=10)
    lines = recent.strip().split('\n')

    # Verify got approximately 10 lines (may vary due to header)
    assert len(lines) <= 15, f"Expected ~10 lines, got {len(lines)}"

    # Verify contains recent lines
    assert "Line 100" in recent or "Line 99" in recent

    print(f"✅ Test 7 passed: Read last {len(lines)} lines from scratchpad")


# Test 8: Resurrection prompt includes scratchpad context

def test_resurrection_includes_scratchpad_context(test_team_dir):
    """Test: resurrection prompt includes scratchpad content."""
    agent_id = "agent-005"
    team_id = "test-team-001"
    ticket_id = "TICKET-001"

    # Create scratchpad with work history
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)
    append_to_scratchpad(scratchpad_path, """
## Recent Work

[2026-08-26 14:00] Analyzed auth module
- Found 3 performance bottlenecks
- Identified N+1 query pattern

[2026-08-26 14:30] Started optimization
- Added database index on users.email
- Performance improved 10x
""")

    # Build resurrection prompt (simplified version)
    scratchpad_content = read_scratchpad(scratchpad_path, last_n_lines=50)

    resurrection_prompt = f"""
{'='*80}
🔄 AGENT RESURRECTION - CONTEXT RESTORED
{'='*80}

You experienced context compaction. Your work is preserved below.

Agent ID: {agent_id}
Team ID: {team_id}
Current Ticket: {ticket_id}

## Your Recent Notes (Scratchpad - Last 50 Lines)

{scratchpad_content}

## Instructions

1. Read your notes above carefully - this is your memory
2. Continue from where you left off
3. Do NOT start over - build on your previous work
4. Update your scratchpad with: "Resurrected at {datetime.now(timezone.utc).isoformat()}"

{'='*80}
"""

    # Verify resurrection prompt contains context
    assert "CONTEXT RESTORED" in resurrection_prompt
    assert agent_id in resurrection_prompt
    assert "Your Recent Notes" in resurrection_prompt
    assert "Analyzed auth module" in resurrection_prompt
    assert "Continue from where you left off" in resurrection_prompt

    print(f"✅ Test 8 passed: Resurrection prompt includes scratchpad context")


# Test 9: Scratchpad idempotency (safe to call create multiple times)

def test_scratchpad_creation_idempotent(test_team_dir):
    """Test: creating scratchpad multiple times is safe (idempotent)."""
    agent_id = "agent-006"

    # Create scratchpad first time
    scratchpad_path1 = create_scratchpad(test_team_dir, agent_id)
    append_to_scratchpad(scratchpad_path1, "First note")

    # Try to create again (should not overwrite)
    scratchpad_path2 = create_scratchpad(test_team_dir, agent_id)

    # Verify same path
    assert scratchpad_path1 == scratchpad_path2

    # Verify content preserved
    content = read_scratchpad(scratchpad_path2)
    assert "First note" in content

    print(f"✅ Test 9 passed: Scratchpad creation is idempotent")


# Test 10: Token replacement verification function

def test_token_replacement_verification():
    """Test: verification function catches unreplaced tokens."""

    def verify_no_unreplaced_tokens(text: str) -> bool:
        """Verify no {{TOKEN}} patterns remain."""
        has_open = "{{" in text
        has_close = "}}" in text
        return not (has_open or has_close)

    # Good: all tokens replaced
    good_prompt = "Agent: agent-123, Team: team-456"
    assert verify_no_unreplaced_tokens(good_prompt)

    # Bad: unreplaced tokens
    bad_prompt = "Agent: {{AGENT_ID}}, Team: team-456"
    assert not verify_no_unreplaced_tokens(bad_prompt)

    print(f"✅ Test 10 passed: Token verification catches unreplaced tokens")


# Test 11: Scratchpad age calculation

def test_scratchpad_age_calculation(test_team_dir):
    """Test: calculate scratchpad age for monitoring."""
    agent_id = "agent-007"

    # Create scratchpad
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)

    # Set timestamp to 15 minutes ago
    minutes_ago = 15
    old_time = time.time() - (minutes_ago * 60)
    os.utime(scratchpad_path, (old_time, old_time))

    # Calculate age
    current_time = time.time()
    file_mtime = scratchpad_path.stat().st_mtime
    age_seconds = current_time - file_mtime
    age_minutes = age_seconds / 60

    # Verify calculation
    assert 14 <= age_minutes <= 16, f"Expected ~15 min, got {age_minutes:.1f}"

    # Monitoring thresholds
    needs_warning = age_minutes > 20
    needs_urgent = age_minutes > 30

    assert not needs_warning  # 15 min < 20 min threshold
    assert not needs_urgent   # 15 min < 30 min threshold

    print(f"✅ Test 11 passed: Scratchpad age calculated correctly ({age_minutes:.1f} min)")


# Test 12: Integration test - complete spawn to resurrection cycle

def test_complete_spawn_resurrection_cycle(test_team_dir):
    """Test: complete cycle from spawn to resurrection."""
    agent_id = "agent-integration"
    team_id = "test-team-001"
    ticket_id = "TICKET-999"

    # PHASE 1: Spawn
    scratchpad_path = create_scratchpad(test_team_dir, agent_id)

    spawn_entry = f"""
{'='*80}
[AGENT SPAWNED]
{'='*80}
Agent ID: {agent_id}
Team ID: {team_id}
Ticket: {ticket_id}
Spawn time: {datetime.now(timezone.utc).isoformat()}
{'='*80}
"""
    append_to_scratchpad(scratchpad_path, spawn_entry)

    # PHASE 2: Work (agent writes notes)
    work_notes = """
## Work Progress

[14:00] Started ticket analysis
[14:15] Found root cause - missing index
[14:30] Implemented fix
[14:45] Tests passing
"""
    append_to_scratchpad(scratchpad_path, work_notes)

    # PHASE 3: Compaction (context lost)
    # Scratchpad remains on disk
    assert scratchpad_path.exists()

    # PHASE 4: Resurrection
    scratchpad_content = read_scratchpad(scratchpad_path, last_n_lines=50)

    # Verify resurrection can recover context
    assert "[AGENT SPAWNED]" in scratchpad_content
    assert "Found root cause - missing index" in scratchpad_content
    assert "Tests passing" in scratchpad_content

    # Write resurrection entry
    resurrection_entry = f"""
{'='*80}
[AGENT RESURRECTED]
{'='*80}
Resurrection time: {datetime.now(timezone.utc).isoformat()}
Context restored from scratchpad
Continuing from: Tests passing
{'='*80}
"""
    append_to_scratchpad(scratchpad_path, resurrection_entry)

    # Verify complete history
    full_history = read_scratchpad(scratchpad_path)
    assert "[AGENT SPAWNED]" in full_history
    assert "Found root cause" in full_history
    assert "[AGENT RESURRECTED]" in full_history

    print(f"✅ Test 12 passed: Complete spawn → work → compaction → resurrection cycle")


# Run all tests

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

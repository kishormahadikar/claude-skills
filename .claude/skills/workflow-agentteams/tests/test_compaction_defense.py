#!/usr/bin/env python3
"""
Test Scenarios for Multi-Layer Compaction Defense

Tests the 4-layer defense system:
- Layer 1: Agent prompts (manual - tested via agent behavior)
- Layer 2: Heartbeat auto-checkpoint (tested here)
- Layer 3: Orchestrator monitoring (tested here)
- Layer 4: Agent resurrection (tested here)
"""

import json
import os
import tempfile
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from ticket_system import (
    create_ticket,
    add_work_log_entry,
    append_to_scratchpad,
    resurrect_agent,
    heartbeat_auto_checkpoint,
    get_agent_current_ticket,
)

from check_agent_documentation import (
    monitor_agent_writing,
    get_last_scratchpad_update,
    get_last_work_log_entry,
)


class TestEnvironment:
    """Setup test environment with temp directory."""

    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.team_id = "test-team-001"
        self.team_path = Path(self.temp_dir) / ".wf-agentteams" / "teams" / self.team_id

        # Monkey-patch the team path functions
        import ticket_system
        import check_agent_documentation

        original_get_team_dir = ticket_system._get_team_dir
        def patched_get_team_dir(team_id):
            return Path(self.temp_dir) / ".wf-agentteams" / "teams" / team_id

        ticket_system._get_team_dir = patched_get_team_dir
        check_agent_documentation.get_team_path = patched_get_team_dir

        self._original_get_team_dir = original_get_team_dir

    def setup(self):
        """Create test team structure."""
        # Create directories
        (self.team_path / "tickets").mkdir(parents=True, exist_ok=True)
        (self.team_path / "scratchpads").mkdir(parents=True, exist_ok=True)
        (self.team_path / "a2a-messages").mkdir(parents=True, exist_ok=True)

        # Create team manifest
        manifest = {
            "team_id": self.team_id,
            "project_name": "Test Project",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "active",
            "hierarchy": {
                "delivery_head": {"role": "orchestrator"},
                "managers": [],
                "team_leads": [],
                "team_members": []
            }
        }

        manifest_path = self.team_path / "team-manifest.json"
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)

        # Create team-health
        health = {
            "last_update": datetime.now(timezone.utc).isoformat(),
            "agents": {}
        }

        health_path = self.team_path / "team-health.json"
        with open(health_path, 'w') as f:
            json.dump(health, f, indent=2)

    def add_agent(self, agent_id: str, message_count: int = 0):
        """Add an agent to the team."""
        manifest_path = self.team_path / "team-manifest.json"
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        manifest['hierarchy']['team_members'].append({
            "agent_id": agent_id,
            "role": "developer",
            "status": "active"
        })

        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)

        # Add to health
        health_path = self.team_path / "team-health.json"
        with open(health_path, 'r') as f:
            health = json.load(f)

        health['agents'][agent_id] = {
            "status": "active",
            "message_count": message_count,
            "last_heartbeat": datetime.now(timezone.utc).isoformat()
        }

        with open(health_path, 'w') as f:
            json.dump(health, f, indent=2)

    def cleanup(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir)

        # Restore original function
        import ticket_system
        import check_agent_documentation
        ticket_system._get_team_dir = self._original_get_team_dir
        check_agent_documentation.get_team_path = self._original_get_team_dir


def test_scenario_1_agent_gets_reminder_at_20_min():
    """
    Scenario 1: Agent gets reminder after 20 minutes without scratchpad update

    Setup:
    - Agent has been working for 20+ minutes
    - Last scratchpad update was 25 minutes ago
    - Should receive warning reminder
    """
    print("\n" + "="*80)
    print("TEST SCENARIO 1: Agent gets reminder at 20 min")
    print("="*80)

    env = TestEnvironment()
    env.setup()

    try:
        agent_id = "agent-slow-writer"
        env.add_agent(agent_id, message_count=50)

        # Create a ticket for this agent
        ticket = create_ticket(
            env.team_id,
            "Test Task",
            "Test description",
            assigned_to=agent_id
        )
        ticket_id = ticket['ticket_id']

        # Create scratchpad with old timestamp (25 minutes ago)
        scratchpad_path = env.team_path / "scratchpads" / f"{agent_id}-notes.md"
        scratchpad_path.write_text(f"# Scratchpad: {agent_id}\n\nSome old notes\n")

        # Set file modification time to 25 minutes ago
        old_time = (datetime.now(timezone.utc) - timedelta(minutes=25)).timestamp()
        os.utime(scratchpad_path, (old_time, old_time))

        # Add work log entry (recent, so not urgent)
        add_work_log_entry(env.team_id, ticket_id, "Recent progress")

        # Run monitoring
        print(f"\n📊 Running monitoring for team {env.team_id}...")
        monitor_agent_writing(env.team_id)

        # Check that reminder was sent
        messages_dir = env.team_path / "a2a-messages"
        reminders = list(messages_dir.glob(f"reminder-{agent_id}-*.json"))

        assert len(reminders) >= 1, "Expected at least one reminder message"

        with open(reminders[0], 'r') as f:
            reminder = json.load(f)

        assert reminder['to'] == agent_id
        assert reminder['urgency'] == 'normal'
        assert 'Write progress checkpoint' in reminder['content']

        print("\n✅ TEST PASSED: Agent received warning reminder")
        print(f"   Reminder: {reminder['content'][:100]}...")

    finally:
        env.cleanup()


def test_scenario_2_agent_gets_urgent_at_30_min():
    """
    Scenario 2: Agent gets urgent reminder after 30 minutes without work log + large context

    Setup:
    - Agent has large context (200+ messages = 100K+ tokens)
    - Last work log entry was 35 minutes ago
    - Should receive urgent reminder
    """
    print("\n" + "="*80)
    print("TEST SCENARIO 2: Agent gets urgent reminder at 30 min with large context")
    print("="*80)

    env = TestEnvironment()
    env.setup()

    try:
        agent_id = "agent-large-context"
        env.add_agent(agent_id, message_count=250)  # 250 * 500 = 125K tokens

        # Create a ticket for this agent
        ticket = create_ticket(
            env.team_id,
            "Complex Task",
            "Complex description",
            assigned_to=agent_id
        )
        ticket_id = ticket['ticket_id']

        # Update ticket to IN_PROGRESS
        ticket_path = env.team_path / "tickets" / f"{ticket_id}.md"
        content = ticket_path.read_text()
        content = content.replace("📋 TODO", "🔄 IN_PROGRESS")
        ticket_path.write_text(content)

        # Add old work log entry (35 minutes ago)
        # We'll manually edit the timestamp
        add_work_log_entry(env.team_id, ticket_id, "Old progress update")

        # Modify the ticket to have old timestamp
        content = ticket_path.read_text()
        old_timestamp = (datetime.now(timezone.utc) - timedelta(minutes=35)).strftime("%Y-%m-%d %H:%M")
        content = content.replace(
            datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
            old_timestamp
        )
        ticket_path.write_text(content)

        # Create recent scratchpad (so only work log is stale)
        scratchpad_path = env.team_path / "scratchpads" / f"{agent_id}-notes.md"
        scratchpad_path.write_text(f"# Scratchpad: {agent_id}\n\nRecent notes\n")

        # Run monitoring
        print(f"\n📊 Running monitoring for team {env.team_id}...")
        monitor_agent_writing(env.team_id)

        # Check that urgent reminder was sent
        messages_dir = env.team_path / "a2a-messages"
        reminders = list(messages_dir.glob(f"reminder-{agent_id}-*.json"))

        assert len(reminders) >= 1, "Expected at least one reminder message"

        with open(reminders[0], 'r') as f:
            reminder = json.load(f)

        assert reminder['to'] == agent_id
        assert reminder['urgency'] == 'critical'
        assert 'URGENT' in reminder['content']
        assert 'UPDATE TICKET' in reminder['content']

        print("\n✅ TEST PASSED: Agent received urgent reminder")
        print(f"   Context size: 250 messages (125K tokens)")
        print(f"   Reminder urgency: {reminder['urgency']}")

    finally:
        env.cleanup()


def test_scenario_3_agent_resurrection_works():
    """
    Scenario 3: Agent resurrection after compaction works

    Setup:
    - Agent has ticket with work history
    - Agent has scratchpad with notes
    - Agent context compacts
    - Resurrection should restore context from artifacts
    """
    print("\n" + "="*80)
    print("TEST SCENARIO 3: Agent resurrection after compaction")
    print("="*80)

    env = TestEnvironment()
    env.setup()

    try:
        agent_id = "agent-to-resurrect"
        env.add_agent(agent_id)

        # Create a ticket with rich history
        ticket = create_ticket(
            env.team_id,
            "Database Optimization",
            "Optimize slow queries in /users endpoint",
            assigned_to=agent_id,
            priority="high"
        )
        ticket_id = ticket['ticket_id']

        # Update ticket to IN_PROGRESS
        ticket_path = env.team_path / "tickets" / f"{ticket_id}.md"
        content = ticket_path.read_text()
        content = content.replace("📋 TODO", "🔄 IN_PROGRESS")
        ticket_path.write_text(content)

        # Add multiple work log entries
        add_work_log_entry(env.team_id, ticket_id, """
Started analysis of /users endpoint.

Plan:
1. Profile slow queries
2. Identify missing indexes
3. Propose optimizations
""")

        add_work_log_entry(env.team_id, ticket_id, """
Found N+1 query problem.

Issue: posts.user_id has no index
Impact: 850ms query time
Solution: Add database index

Files: app/models/post.rb, db/schema.rb
""")

        add_work_log_entry(env.team_id, ticket_id, """
Created migration script.

File: db/migrate/20260826_add_posts_user_id_index.rb
Testing on staging next.
""")

        # Add scratchpad notes
        append_to_scratchpad(env.team_id, agent_id, """
## Analysis Complete
Found the bottleneck - missing index on posts.user_id

## Next Steps
- Test migration on staging
- Verify performance improvement
- Document results
""")

        append_to_scratchpad(env.team_id, agent_id, """
## Testing Notes
Running migration on staging now...
Query time: 850ms → 80ms (91% faster!)
Migration looks good.
""")

        # Simulate compaction - agent loses context
        print(f"\n💥 Simulating context compaction for {agent_id}...")

        # Resurrect agent
        print(f"\n🔄 Resurrecting {agent_id}...")
        resurrection_prompt = resurrect_agent(env.team_id, agent_id)

        # Verify resurrection prompt contains context
        assert "CONTEXT RESTORED" in resurrection_prompt
        assert agent_id in resurrection_prompt
        assert ticket_id in resurrection_prompt
        assert "Database Optimization" in resurrection_prompt
        assert "Your Current Ticket" in resurrection_prompt
        assert "Your Recent Notes" in resurrection_prompt
        assert "Continue from where you left off" in resurrection_prompt

        # Verify work history is included
        assert "Found N+1 query problem" in resurrection_prompt or "posts.user_id" in resurrection_prompt

        print("\n✅ TEST PASSED: Agent successfully resurrected")
        print(f"   Resurrection prompt length: {len(resurrection_prompt)} chars")
        print(f"   Contains ticket history: YES")
        print(f"   Contains scratchpad notes: YES")
        print(f"   Contains instructions: YES")

        # Print sample of resurrection prompt
        print(f"\n📄 Resurrection prompt preview:")
        print("   " + "-"*76)
        preview_lines = resurrection_prompt.split('\n')[:15]
        for line in preview_lines:
            print(f"   {line}")
        print("   " + "-"*76)

    finally:
        env.cleanup()


def test_scenario_4_heartbeat_auto_checkpoint():
    """
    Scenario 4: Heartbeat auto-checkpoint creates breadcrumb trail

    Setup:
    - Agent sends heartbeats every 2 minutes
    - Each heartbeat auto-writes to scratchpad
    - Should create automatic breadcrumb trail
    """
    print("\n" + "="*80)
    print("TEST SCENARIO 4: Heartbeat auto-checkpoint")
    print("="*80)

    env = TestEnvironment()
    env.setup()

    try:
        agent_id = "agent-heartbeat-test"
        env.add_agent(agent_id)

        # Create ticket
        ticket = create_ticket(
            env.team_id,
            "Test Task",
            "Test description",
            assigned_to=agent_id
        )
        ticket_id = ticket['ticket_id']

        # Update to IN_PROGRESS
        ticket_path = env.team_path / "tickets" / f"{ticket_id}.md"
        content = ticket_path.read_text()
        content = content.replace("📋 TODO", "🔄 IN_PROGRESS")
        ticket_path.write_text(content)

        # Simulate 3 heartbeats (6 minutes of work)
        print(f"\n💓 Simulating heartbeats for {agent_id}...")

        statuses = [
            "Analyzing codebase",
            "Found performance bottleneck",
            "Writing optimization code"
        ]

        for i, status in enumerate(statuses):
            print(f"   Heartbeat {i+1}: {status}")
            heartbeat_auto_checkpoint(env.team_id, agent_id, status)

            # Small delay to ensure different timestamps
            import time
            time.sleep(0.1)

        # Read scratchpad to verify checkpoints
        scratchpad_path = env.team_path / "scratchpads" / f"{agent_id}-scratchpad.md"
        scratchpad_content = scratchpad_path.read_text()

        # Verify all checkpoints are present
        assert "[HEARTBEAT]" in scratchpad_content
        assert "Analyzing codebase" in scratchpad_content
        assert "Found performance bottleneck" in scratchpad_content
        assert "Writing optimization code" in scratchpad_content

        # Count number of checkpoints
        checkpoint_count = scratchpad_content.count("[HEARTBEAT]")
        assert checkpoint_count == 3, f"Expected 3 checkpoints, found {checkpoint_count}"

        print("\n✅ TEST PASSED: Heartbeat auto-checkpoint working")
        print(f"   Checkpoints created: {checkpoint_count}")
        print(f"   Scratchpad length: {len(scratchpad_content)} chars")

        print(f"\n📄 Scratchpad content:")
        print("   " + "-"*76)
        for line in scratchpad_content.split('\n'):
            print(f"   {line}")
        print("   " + "-"*76)

    finally:
        env.cleanup()


def run_all_tests():
    """Run all test scenarios."""
    print("\n" + "="*80)
    print("MULTI-LAYER COMPACTION DEFENSE TEST SUITE")
    print("="*80)

    tests = [
        ("Scenario 1: Agent gets reminder at 20 min", test_scenario_1_agent_gets_reminder_at_20_min),
        ("Scenario 2: Agent gets urgent at 30 min", test_scenario_2_agent_gets_urgent_at_30_min),
        ("Scenario 3: Agent resurrection works", test_scenario_3_agent_resurrection_works),
        ("Scenario 4: Heartbeat auto-checkpoint", test_scenario_4_heartbeat_auto_checkpoint),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n❌ TEST FAILED: {name}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"✅ Passed: {passed}/{len(tests)}")
    print(f"❌ Failed: {failed}/{len(tests)}")
    print("="*80)

    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)

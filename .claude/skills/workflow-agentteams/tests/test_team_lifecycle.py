"""
Comprehensive tests for Team Lifecycle Management

Tests creation, resumption, pausing, and dissolution of persistent teams.
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import modules to test
import team_lifecycle
import persist_state


class TestTeamLifecycle(unittest.TestCase):
    """Test team lifecycle operations."""

    def setUp(self):
        """Set up test environment with temporary directory."""
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def tearDown(self):
        """Clean up test environment."""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    def test_create_team_structure(self):
        """Test that create_team creates proper directory structure."""
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build a test application",
            client_context={"budget": 1000, "timeline": "2 weeks"}
        )

        # Check team directory exists
        team_dir = Path(".wf-agentteams/teams") / team_id
        self.assertTrue(team_dir.exists())

        # Check subdirectories
        expected_dirs = [
            "tickets",
            "scratchpads",
            "knowledge-base/patterns",
            "knowledge-base/decisions",
            "meeting-logs",
            "mom-inbox",
            "a2a-messages",
            "deliverables",
        ]

        for subdir in expected_dirs:
            self.assertTrue((team_dir / subdir).exists(),
                          f"Directory {subdir} should exist")

        # Check manifest file
        manifest_file = team_dir / "team-manifest.json"
        self.assertTrue(manifest_file.exists())

        with open(manifest_file) as f:
            manifest = json.load(f)

        self.assertEqual(manifest['project_name'], "Test Project")
        self.assertEqual(manifest['status'], "active")
        self.assertEqual(manifest['client_context']['budget'], 1000)

        # Check work state file
        work_state_file = team_dir / "work-state.json"
        self.assertTrue(work_state_file.exists())

        with open(work_state_file) as f:
            work_state = json.load(f)

        self.assertEqual(work_state['phase'], "initialization")
        self.assertEqual(work_state['overall_progress'], 0.0)

        # Check checkpoint file
        checkpoint_file = team_dir / "checkpoint.json"
        self.assertTrue(checkpoint_file.exists())

    def test_team_registered_in_active_teams(self):
        """Test that new team is registered in active-teams.json."""
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

        active_teams_file = Path(".wf-agentteams/active-teams.json")
        self.assertTrue(active_teams_file.exists())

        with open(active_teams_file) as f:
            active_data = json.load(f)

        team_ids = [t['team_id'] for t in active_data['teams']]
        self.assertIn(team_id, team_ids)

    def test_pause_team(self):
        """Test pausing a team suspends all agents."""
        # Create team with mock agents
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

        # Add mock agents to manifest
        manifest = team_lifecycle.load_manifest(team_id)
        manifest['hierarchy']['team_members'] = [
            {
                "agent_id": "agent-1",
                "role": "Developer",
                "status": "active",
                "current_task": "task-1"
            },
            {
                "agent_id": "agent-2",
                "role": "Tester",
                "status": "active",
                "current_task": "task-2"
            }
        ]
        team_lifecycle.save_manifest(team_id, manifest)

        # Pause team
        team_lifecycle.pause_team(team_id, reason="testing")

        # Check manifest updated
        manifest = team_lifecycle.load_manifest(team_id)
        self.assertEqual(manifest['status'], "paused")

        # Check all agents suspended
        for agent in manifest['hierarchy']['team_members']:
            self.assertEqual(agent['status'], "suspended")

        # Check checkpoint saved
        team_dir = Path(".wf-agentteams/teams") / team_id
        checkpoint_file = team_dir / "checkpoint.json"
        self.assertTrue(checkpoint_file.exists())

        with open(checkpoint_file) as f:
            checkpoint = json.load(f)

        self.assertIn("team_paused", checkpoint['reason'])

    def test_resume_team(self):
        """Test resuming a paused team restores agents."""
        # Create and pause team
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

        manifest = team_lifecycle.load_manifest(team_id)
        manifest['hierarchy']['team_members'] = [
            {
                "agent_id": "agent-1",
                "role": "Developer",
                "status": "active",
                "current_task": "task-1"
            }
        ]
        team_lifecycle.save_manifest(team_id, manifest)

        team_lifecycle.pause_team(team_id)

        # Resume team
        result = team_lifecycle.resume_team(team_id)

        # Check result structure
        self.assertIn('team_id', result)
        self.assertIn('manifest', result)
        self.assertIn('work_state', result)

        # Check manifest updated
        manifest = team_lifecycle.load_manifest(team_id)
        self.assertEqual(manifest['status'], "active")

        # Check agents list to resurrect
        self.assertTrue(len(result['agents_to_resurrect']) > 0)

    def test_dissolve_team_requires_confirmation(self):
        """Test that dissolve_team requires user confirmation."""
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

        # Try dissolve without confirmation
        result = team_lifecycle.dissolve_team(team_id, user_confirmed=False)

        # Should return confirmation prompt
        self.assertTrue(result['requires_confirmation'])
        self.assertIn('message', result)
        self.assertIn('team_id', result)

        # Team should still exist
        team_dir = Path(".wf-agentteams/teams") / team_id
        self.assertTrue(team_dir.exists())

    def test_dissolve_team_with_confirmation(self):
        """Test that dissolve_team with confirmation moves team to archive."""
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

        # Create some mock deliverables
        deliverables_dir = Path(".wf-agentteams/teams") / team_id / "deliverables"
        (deliverables_dir / "test-file.txt").write_text("test content")

        # Dissolve with confirmation
        result = team_lifecycle.dissolve_team(team_id, user_confirmed=True)

        # Check result
        self.assertTrue(result['dissolved'])
        self.assertEqual(result['team_id'], team_id)

        # Team should no longer exist in teams/
        team_dir = Path(".wf-agentteams/teams") / team_id
        self.assertFalse(team_dir.exists())

        # Team should exist in dissolved-teams/
        dissolved_dir = Path(".wf-agentteams/dissolved-teams") / team_id
        self.assertTrue(dissolved_dir.exists())

        # Final report should exist
        final_report = dissolved_dir / "FINAL_REPORT.md"
        self.assertTrue(final_report.exists())

        # Deliverables should be preserved
        deliverable = dissolved_dir / "deliverables" / "test-file.txt"
        self.assertTrue(deliverable.exists())
        self.assertEqual(deliverable.read_text(), "test content")

    def test_list_active_teams(self):
        """Test listing all active teams."""
        # Create multiple teams
        team1_id = team_lifecycle.create_team(
            project_name="Project 1",
            user_task="Task 1",
            client_context={}
        )

        team2_id = team_lifecycle.create_team(
            project_name="Project 2",
            user_task="Task 2",
            client_context={}
        )

        # List teams
        teams = team_lifecycle.list_active_teams()

        # Should have 2 teams
        self.assertEqual(len(teams), 2)

        # Check team IDs present
        team_ids = [t['team_id'] for t in teams]
        self.assertIn(team1_id, team_ids)
        self.assertIn(team2_id, team_ids)

    def test_get_team_status(self):
        """Test getting team status."""
        team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={"budget": 1000}
        )

        # Add mock agents
        manifest = team_lifecycle.load_manifest(team_id)
        manifest['hierarchy']['team_members'] = [
            {
                "agent_id": "agent-1",
                "role": "Developer",
                "status": "active",
                "current_task": "task-1"
            },
            {
                "agent_id": "agent-2",
                "role": "Tester",
                "status": "suspended",
                "current_task": "task-2"
            }
        ]
        team_lifecycle.save_manifest(team_id, manifest)

        # Get status
        status = team_lifecycle.get_team_status(team_id)

        # Check status fields
        self.assertEqual(status['team_id'], team_id)
        self.assertEqual(status['project_name'], "Test Project")
        self.assertEqual(status['status'], "active")
        self.assertEqual(status['progress'], 0.0)
        self.assertEqual(status['active_agents'], 1)  # Only agent-1 is active
        self.assertEqual(status['total_agents'], 2)


class TestPersistState(unittest.TestCase):
    """Test state persistence and checkpoint management."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

        # Create a test team
        self.team_id = team_lifecycle.create_team(
            project_name="Test Project",
            user_task="Build test app",
            client_context={}
        )

    def tearDown(self):
        """Clean up test environment."""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    def test_save_checkpoint(self):
        """Test saving checkpoints."""
        # Save checkpoint
        persist_state.save_checkpoint(self.team_id, reason="test_checkpoint")

        # Check checkpoint file exists
        team_dir = Path(".wf-agentteams/teams") / self.team_id
        checkpoint_file = team_dir / "checkpoint.json"
        self.assertTrue(checkpoint_file.exists())

        # Check checkpoint content
        with open(checkpoint_file) as f:
            checkpoint = json.load(f)

        self.assertEqual(checkpoint['reason'], "test_checkpoint")
        self.assertTrue(checkpoint['resumable'])
        self.assertIn('team_manifest', checkpoint)
        self.assertIn('work_state', checkpoint)

        # Check numbered backup created
        checkpoint_dir = team_dir / "checkpoints"
        self.assertTrue(checkpoint_dir.exists())

        backup_files = list(checkpoint_dir.glob("checkpoint-*.json"))
        # persist_state.save_checkpoint creates numbered backup (not team_lifecycle)
        self.assertEqual(len(backup_files), 1)  # Test checkpoint only

    def test_multiple_checkpoints(self):
        """Test multiple checkpoints are numbered sequentially."""
        # Save multiple checkpoints
        persist_state.save_checkpoint(self.team_id, reason="checkpoint_1")
        persist_state.save_checkpoint(self.team_id, reason="checkpoint_2")
        persist_state.save_checkpoint(self.team_id, reason="checkpoint_3")

        # Check numbered backups
        team_dir = Path(".wf-agentteams/teams") / self.team_id
        checkpoint_dir = team_dir / "checkpoints"

        backup_files = sorted(checkpoint_dir.glob("checkpoint-*.json"))
        # Should have 3 total (no initial checkpoint from team_lifecycle, only persist_state)
        self.assertEqual(len(backup_files), 3)

        # Check sequential numbering
        expected = ["checkpoint-0001.json", "checkpoint-0002.json",
                   "checkpoint-0003.json"]
        actual = [f.name for f in backup_files]
        self.assertEqual(actual, expected)

    def test_update_agent_scratchpad(self):
        """Test updating agent scratchpad."""
        agent_id = "agent-test-1"

        # Write to scratchpad
        persist_state.update_agent_scratchpad(
            self.team_id,
            agent_id,
            "This is a test note",
            entry_type="note"
        )

        # Check scratchpad file created
        scratchpad_file = (Path(".wf-agentteams/teams") / self.team_id /
                          "scratchpads" / f"{agent_id}-scratchpad.md")
        self.assertTrue(scratchpad_file.exists())

        # Check content
        content = scratchpad_file.read_text()
        self.assertIn("This is a test note", content)
        self.assertIn("📝", content)
        self.assertIn("NOTE:", content)

    def test_read_agent_scratchpad(self):
        """Test reading agent scratchpad."""
        agent_id = "agent-test-1"

        # Write multiple entries
        persist_state.update_agent_scratchpad(
            self.team_id, agent_id, "Entry 1", "note"
        )
        persist_state.update_agent_scratchpad(
            self.team_id, agent_id, "Entry 2", "finding"
        )
        persist_state.update_agent_scratchpad(
            self.team_id, agent_id, "Entry 3", "checkpoint"
        )

        # Read full scratchpad
        content = persist_state.read_agent_scratchpad(self.team_id, agent_id)
        self.assertIn("Entry 1", content)
        self.assertIn("Entry 2", content)
        self.assertIn("Entry 3", content)

    def test_create_and_read_mom(self):
        """Test creating and reading Minutes of Meeting."""
        agent_id = "agent-test-1"
        meeting_id = "meeting-001"

        # Create MoM
        mom = persist_state.create_mom(
            self.team_id,
            meeting_id,
            from_who="delivery_head",
            to_who=agent_id,
            content={
                "summary": "Pricing change",
                "decisions": ["Change price to $10"],
                "action_required": True,
                "priority": "high"
            }
        )

        # Check MoM structure
        self.assertEqual(mom['meeting_id'], meeting_id)
        self.assertEqual(mom['to'], agent_id)
        self.assertTrue(mom['action_required'])

        # Read MoM back
        read_mom = persist_state.read_mom(self.team_id, agent_id)
        self.assertIsNotNone(read_mom)
        self.assertEqual(read_mom['meeting_id'], meeting_id)
        self.assertIn("Pricing change", read_mom['content']['summary'])

    def test_delete_mom(self):
        """Test deleting MoM after processing."""
        agent_id = "agent-test-1"

        # Create MoM
        persist_state.create_mom(
            self.team_id,
            "meeting-001",
            "delivery_head",
            agent_id,
            {"summary": "Test"}
        )

        # Verify exists
        mom = persist_state.read_mom(self.team_id, agent_id)
        self.assertIsNotNone(mom)

        # Delete MoM
        persist_state.delete_mom(self.team_id, agent_id)

        # Verify deleted
        mom = persist_state.read_mom(self.team_id, agent_id)
        self.assertIsNone(mom)

    def test_update_task_status(self):
        """Test updating task status in work state."""
        task_id = "task-001"

        # Update task status
        persist_state.update_task_status(
            self.team_id,
            task_id,
            status="in_progress",
            progress=0.5,
            blockers=["waiting on API"]
        )

        # Check work state updated
        work_state = team_lifecycle.load_work_state(self.team_id)
        self.assertIn(task_id, work_state['tasks'])

        task = work_state['tasks'][task_id]
        self.assertEqual(task['status'], "in_progress")
        self.assertEqual(task['progress'], 0.5)
        self.assertEqual(task['blockers'], ["waiting on API"])
        self.assertIn('started_at', task)

    def test_calculate_overall_progress(self):
        """Test calculating overall progress from tasks."""
        # Add multiple tasks with different progress
        persist_state.update_task_status(
            self.team_id, "task-001", "completed", progress=1.0
        )
        persist_state.update_task_status(
            self.team_id, "task-002", "in_progress", progress=0.5
        )
        persist_state.update_task_status(
            self.team_id, "task-003", "pending", progress=0.0
        )

        # Calculate overall progress
        progress = persist_state.calculate_overall_progress(self.team_id)

        # Should be average: (1.0 + 0.5 + 0.0) / 3 = 0.5
        self.assertEqual(progress, 0.5)

    def test_auto_checkpoint_on_heartbeat(self):
        """Test automatic checkpoint on heartbeat."""
        agent_id = "agent-test-1"

        # Simulate heartbeat checkpoint
        persist_state.auto_checkpoint_on_heartbeat(
            self.team_id,
            agent_id,
            current_task="task-001",
            status="analyzing database queries"
        )

        # Check scratchpad updated
        content = persist_state.read_agent_scratchpad(self.team_id, agent_id)
        self.assertIn("analyzing database queries", content)
        self.assertIn("task-001", content)
        self.assertIn("💓", content)  # Heartbeat icon


class TestIntegration(unittest.TestCase):
    """Integration tests for complete workflows."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def tearDown(self):
        """Clean up test environment."""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    def test_complete_team_lifecycle(self):
        """Test complete lifecycle: create -> work -> pause -> resume -> dissolve."""
        # 1. Create team
        team_id = team_lifecycle.create_team(
            project_name="Integration Test",
            user_task="Full lifecycle test",
            client_context={"budget": 5000}
        )

        # 2. Simulate work: add agents, tasks, scratchpads
        manifest = team_lifecycle.load_manifest(team_id)
        manifest['hierarchy']['team_members'] = [
            {
                "agent_id": "agent-dev",
                "role": "Developer",
                "status": "active",
                "current_task": "task-001"
            }
        ]
        team_lifecycle.save_manifest(team_id, manifest)

        persist_state.update_agent_scratchpad(
            team_id, "agent-dev", "Started working on feature", "note"
        )

        persist_state.update_task_status(
            team_id, "task-001", "in_progress", progress=0.3
        )

        # 3. Pause team
        team_lifecycle.pause_team(team_id, reason="lunch break")

        status = team_lifecycle.get_team_status(team_id)
        self.assertEqual(status['status'], "paused")

        # 4. Resume team
        result = team_lifecycle.resume_team(team_id)
        self.assertEqual(result['manifest']['status'], "active")

        # 5. Complete work
        persist_state.update_task_status(
            team_id, "task-001", "completed", progress=1.0
        )

        # 6. Dissolve team
        result = team_lifecycle.dissolve_team(team_id, user_confirmed=True)
        self.assertTrue(result['dissolved'])

        # Verify archived
        dissolved_dir = Path(".wf-agentteams/dissolved-teams") / team_id
        self.assertTrue(dissolved_dir.exists())


def run_tests():
    """Run all tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestTeamLifecycle))
    suite.addTests(loader.loadTestsFromTestCase(TestPersistState))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Return exit code
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    exit_code = run_tests()
    sys.exit(exit_code)

"""
Team Lifecycle Management for Workflow-AgentTeams

Handles creation, resumption, pausing, and dissolution of persistent teams.
Teams persist across sessions and only dissolve when user explicitly requests.
"""

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any
import re


def utc_now() -> str:
    """Get current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def slugify(text: str) -> str:
    """Convert text to slug format."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s]+', '-', text)
    return text[:50]  # Max 50 chars


def get_base_dir() -> Path:
    """Get base directory for agent teams."""
    return Path(".wf-agentteams")


def ensure_base_structure():
    """Ensure base directory structure exists."""
    base = get_base_dir()
    base.mkdir(exist_ok=True)
    (base / "teams").mkdir(exist_ok=True)
    (base / "dissolved-teams").mkdir(exist_ok=True)

    # Create active teams index if doesn't exist
    active_teams_file = base / "active-teams.json"
    if not active_teams_file.exists():
        save_json(active_teams_file, {"teams": [], "last_updated": utc_now()})


def save_json(path: Path, data: Dict) -> None:
    """Save JSON data to file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)


def load_json(path: Path) -> Dict:
    """Load JSON data from file."""
    with open(path, 'r') as f:
        return json.load(f)


def create_team(project_name: str, user_task: str, client_context: Dict) -> str:
    """
    Create persistent team with directory structure.

    Args:
        project_name: Name of the project
        user_task: User's task description
        client_context: Context from discovery phase (constraints, timeline, etc.)

    Returns:
        team_id: Unique identifier for the team
    """
    ensure_base_structure()

    # Generate team ID
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    team_id = f"team-{slugify(project_name)}-{timestamp}"

    base = get_base_dir()
    team_dir = base / "teams" / team_id

    # Create directory structure
    directories = [
        team_dir / "tickets",
        team_dir / "scratchpads",
        team_dir / "knowledge-base" / "patterns",
        team_dir / "knowledge-base" / "decisions",
        team_dir / "meeting-logs",
        team_dir / "mom-inbox",
        team_dir / "a2a-messages",
        team_dir / "deliverables",
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    # Create team manifest
    manifest = {
        "team_id": team_id,
        "project_name": project_name,
        "user_task": user_task,
        "created_at": utc_now(),
        "status": "active",
        "client_context": client_context,
        "hierarchy": {
            "delivery_head": {
                "role": "orchestrator",
                "status": "active"
            },
            "managers": [],
            "team_leads": [],
            "team_members": []
        }
    }

    save_json(team_dir / "team-manifest.json", manifest)

    # Create initial work state
    work_state = {
        "phase": "initialization",
        "overall_progress": 0.0,
        "tasks": {},
        "last_checkpoint": utc_now(),
        "midpoint_review_completed": False
    }

    save_json(team_dir / "work-state.json", work_state)

    # Create initial checkpoint
    save_checkpoint(team_id, "team_created")

    # Register in active teams
    register_active_team(team_id, project_name)

    print(f"✅ Team created: {team_id}")
    print(f"   Project: {project_name}")
    print(f"   Location: {team_dir}")

    return team_id


def resume_team(team_id: str) -> Dict[str, Any]:
    """
    Resume team after interruption (logout, crash, API error).

    Args:
        team_id: Team identifier

    Returns:
        Dictionary with restored team state
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    # Validate team exists
    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found in {team_dir}")

    # Load checkpoint
    checkpoint_file = team_dir / "checkpoint.json"
    if not checkpoint_file.exists():
        raise ValueError(f"No checkpoint found for team {team_id}")

    checkpoint = load_json(checkpoint_file)
    manifest = checkpoint['team_manifest']
    work_state = checkpoint['work_state']

    print(f"\n{'='*60}")
    print(f"🔄 RESUMING TEAM")
    print(f"{'='*60}")
    print(f"Team ID: {team_id}")
    print(f"Project: {manifest['project_name']}")
    print(f"Last checkpoint: {work_state['last_checkpoint']}")
    print(f"Progress: {work_state['overall_progress']*100:.1f}%")
    print(f"Phase: {work_state['phase']}")
    print(f"{'='*60}\n")

    # Count agents to restore
    suspended_agents = [
        agent for agent in manifest['hierarchy']['team_members']
        if agent.get('status') == 'suspended'
    ]

    if suspended_agents:
        print(f"📋 Restoring {len(suspended_agents)} suspended agents:")
        for agent in suspended_agents:
            print(f"   - {agent['agent_id']} ({agent['role']})")
            agent['status'] = 'active'
        print()

    # Update manifest status
    manifest['status'] = 'active'
    save_json(team_dir / "team-manifest.json", manifest)

    # Save new checkpoint with resumed status
    save_checkpoint(team_id, "team_resumed")

    return {
        "team_id": team_id,
        "manifest": manifest,
        "work_state": work_state,
        "agents_to_resurrect": suspended_agents
    }


def pause_team(team_id: str, reason: str = "user_request") -> None:
    """
    Pause team (suspend all agents, save checkpoint).

    Args:
        team_id: Team identifier
        reason: Reason for pausing
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    manifest = load_json(team_dir / "team-manifest.json")

    # Mark all agents as suspended
    suspended_count = 0
    for agent in manifest['hierarchy']['team_members']:
        if agent.get('status') == 'active':
            agent['status'] = 'suspended'
            suspended_count += 1

    # Update manifest status
    manifest['status'] = 'paused'
    save_json(team_dir / "team-manifest.json", manifest)

    # Save checkpoint
    save_checkpoint(team_id, f"team_paused: {reason}")

    print(f"⏸️  Team {team_id} paused")
    print(f"   Reason: {reason}")
    print(f"   Agents suspended: {suspended_count}")
    print(f"   Use /resume-team {team_id} to continue")


def dissolve_team(team_id: str, user_confirmed: bool = False) -> Dict[str, Any]:
    """
    Permanently delete team (requires user confirmation).

    Args:
        team_id: Team identifier
        user_confirmed: Whether user has confirmed dissolution

    Returns:
        Dictionary with confirmation prompt or dissolution result
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    manifest = load_json(team_dir / "team-manifest.json")
    project_name = manifest['project_name']

    if not user_confirmed:
        # Return confirmation prompt
        return {
            "requires_confirmation": True,
            "message": f"""
⚠️  TEAM DISSOLUTION CONFIRMATION

Team: {team_id}
Project: {project_name}
Created: {manifest['created_at']}

This will permanently delete:
- All agent memory and scratchpads
- All work logs and tickets
- All meeting logs and MoMs
- All deliverables in the team directory

Deliverables will be moved to: .wf-agentteams/dissolved-teams/{team_id}/

Are you sure you want to dissolve this team? [y/n]
""",
            "team_id": team_id,
            "project_name": project_name
        }

    # User confirmed - proceed with dissolution
    print(f"\n🗑️  Dissolving team {team_id}...")

    # Generate final report
    final_report_path = generate_final_report(team_id)

    # Move to dissolved-teams
    dissolved_dir = base / "dissolved-teams" / team_id
    if dissolved_dir.exists():
        # Handle conflict - add timestamp
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        dissolved_dir = base / "dissolved-teams" / f"{team_id}-{timestamp}"

    shutil.move(str(team_dir), str(dissolved_dir))

    # Unregister from active teams
    unregister_active_team(team_id)

    print(f"✅ Team dissolved")
    print(f"   Final report: {dissolved_dir / 'FINAL_REPORT.md'}")
    print(f"   Archive location: {dissolved_dir}")

    return {
        "dissolved": True,
        "team_id": team_id,
        "project_name": project_name,
        "report_path": str(dissolved_dir / "FINAL_REPORT.md"),
        "archive_path": str(dissolved_dir)
    }


def list_active_teams() -> List[Dict[str, Any]]:
    """
    List all active teams.

    Returns:
        List of active team summaries
    """
    ensure_base_structure()
    base = get_base_dir()
    active_teams_file = base / "active-teams.json"

    active_data = load_json(active_teams_file)
    teams_list = []

    for team_entry in active_data.get('teams', []):
        team_id = team_entry['team_id']
        team_dir = base / "teams" / team_id

        # Check if team still exists
        if not team_dir.exists():
            continue

        try:
            status = get_team_status(team_id)
            teams_list.append(status)
        except Exception as e:
            print(f"Warning: Could not load team {team_id}: {e}")
            continue

    return teams_list


def get_team_status(team_id: str) -> Dict[str, Any]:
    """
    Get current team status.

    Args:
        team_id: Team identifier

    Returns:
        Dictionary with team status information
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    manifest = load_json(team_dir / "team-manifest.json")
    work_state = load_json(team_dir / "work-state.json")

    # Count active agents
    active_agents = [
        agent for agent in manifest['hierarchy']['team_members']
        if agent.get('status') == 'active'
    ]

    return {
        "team_id": team_id,
        "project_name": manifest['project_name'],
        "status": manifest['status'],
        "progress": work_state['overall_progress'],
        "phase": work_state['phase'],
        "created": manifest['created_at'],
        "last_activity": work_state['last_checkpoint'],
        "active_agents": len(active_agents),
        "total_agents": len(manifest['hierarchy']['team_members'])
    }


# Helper functions

def register_active_team(team_id: str, project_name: str) -> None:
    """Register team in active teams list."""
    base = get_base_dir()
    active_teams_file = base / "active-teams.json"

    active_data = load_json(active_teams_file)

    # Check if already registered
    existing = [t for t in active_data['teams'] if t['team_id'] == team_id]
    if not existing:
        active_data['teams'].append({
            "team_id": team_id,
            "project_name": project_name,
            "registered_at": utc_now()
        })
        active_data['last_updated'] = utc_now()
        save_json(active_teams_file, active_data)


def unregister_active_team(team_id: str) -> None:
    """Remove team from active teams list."""
    base = get_base_dir()
    active_teams_file = base / "active-teams.json"

    active_data = load_json(active_teams_file)
    active_data['teams'] = [
        t for t in active_data['teams'] if t['team_id'] != team_id
    ]
    active_data['last_updated'] = utc_now()
    save_json(active_teams_file, active_data)


def team_exists(team_id: str) -> bool:
    """Check if team exists."""
    base = get_base_dir()
    team_dir = base / "teams" / team_id
    return team_dir.exists() and (team_dir / "team-manifest.json").exists()


def load_manifest(team_id: str) -> Dict:
    """Load team manifest."""
    base = get_base_dir()
    return load_json(base / "teams" / team_id / "team-manifest.json")


def save_manifest(team_id: str, manifest: Dict) -> None:
    """Save team manifest."""
    base = get_base_dir()
    save_json(base / "teams" / team_id / "team-manifest.json", manifest)


def load_work_state(team_id: str) -> Dict:
    """Load work state."""
    base = get_base_dir()
    return load_json(base / "teams" / team_id / "work-state.json")


def save_work_state(team_id: str, work_state: Dict) -> None:
    """Save work state."""
    base = get_base_dir()
    save_json(base / "teams" / team_id / "work-state.json", work_state)


def save_checkpoint(team_id: str, reason: str = "periodic") -> None:
    """
    Save current state for resumability.

    Args:
        team_id: Team identifier
        reason: Reason for checkpoint
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    manifest = load_json(team_dir / "team-manifest.json")
    work_state = load_json(team_dir / "work-state.json")

    checkpoint = {
        "checkpoint_time": utc_now(),
        "reason": reason,
        "team_manifest": manifest,
        "work_state": work_state,
        "resumable": True
    }

    save_json(team_dir / "checkpoint.json", checkpoint)

    # Also update work state checkpoint time
    work_state['last_checkpoint'] = checkpoint['checkpoint_time']
    save_json(team_dir / "work-state.json", work_state)


def generate_final_report(team_id: str) -> Path:
    """
    Generate final report on team dissolution.

    Args:
        team_id: Team identifier

    Returns:
        Path to final report
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    manifest = load_json(team_dir / "team-manifest.json")
    work_state = load_json(team_dir / "work-state.json")

    # Count deliverables
    deliverables_dir = team_dir / "deliverables"
    deliverable_files = list(deliverables_dir.glob("*")) if deliverables_dir.exists() else []

    # Count tickets
    tickets_dir = team_dir / "tickets"
    ticket_files = list(tickets_dir.glob("TICKET-*.md")) if tickets_dir.exists() else []

    # Count meetings
    meetings_dir = team_dir / "meeting-logs"
    meeting_files = list(meetings_dir.glob("meeting-*.md")) if meetings_dir.exists() else []

    report = f"""# Final Report: {manifest['project_name']}

**Team ID:** {team_id}
**Created:** {manifest['created_at']}
**Dissolved:** {utc_now()}
**Final Progress:** {work_state['overall_progress']*100:.1f}%
**Final Phase:** {work_state['phase']}

---

## Summary

This team was created to: {manifest.get('user_task', 'N/A')}

## Team Composition

**Total Agents:** {len(manifest['hierarchy']['team_members'])}
**Team Leads:** {len(manifest['hierarchy']['team_leads'])}
**Managers:** {len(manifest['hierarchy']['managers'])}

### Team Members:
{chr(10).join(f"- {agent['agent_id']} ({agent['role']})" for agent in manifest['hierarchy']['team_members'])}

---

## Work Summary

**Total Tickets:** {len(ticket_files)}
**Deliverables:** {len(deliverable_files)}
**Client Meetings:** {len(meeting_files)}

### Deliverables:
{chr(10).join(f"- {f.name}" for f in deliverable_files) if deliverable_files else "No deliverables"}

---

## Client Context

{json.dumps(manifest.get('client_context', {}), indent=2)}

---

## Final Status

The team has been dissolved and all artifacts archived at:
`.wf-agentteams/dissolved-teams/{team_id}/`

All deliverables, tickets, meeting logs, and agent scratchpads are preserved.

---

*Generated: {utc_now()}*
"""

    report_path = team_dir / "FINAL_REPORT.md"
    report_path.write_text(report)

    return report_path


# CLI-style interface for testing
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python team_lifecycle.py create <project_name> <task>")
        print("  python team_lifecycle.py resume <team_id>")
        print("  python team_lifecycle.py pause <team_id>")
        print("  python team_lifecycle.py dissolve <team_id>")
        print("  python team_lifecycle.py list")
        print("  python team_lifecycle.py status <team_id>")
        sys.exit(1)

    command = sys.argv[1]

    if command == "create":
        project_name = sys.argv[2] if len(sys.argv) > 2 else "Test Project"
        task = sys.argv[3] if len(sys.argv) > 3 else "Test task"
        team_id = create_team(project_name, task, {})
        print(f"Created: {team_id}")

    elif command == "resume":
        team_id = sys.argv[2]
        result = resume_team(team_id)
        print(f"Resumed: {result['team_id']}")

    elif command == "pause":
        team_id = sys.argv[2]
        pause_team(team_id)

    elif command == "dissolve":
        team_id = sys.argv[2]
        result = dissolve_team(team_id, user_confirmed=False)
        if result.get('requires_confirmation'):
            print(result['message'])
            confirm = input()
            if confirm.lower() == 'y':
                result = dissolve_team(team_id, user_confirmed=True)
                print(f"Dissolved: {result['team_id']}")

    elif command == "list":
        teams = list_active_teams()
        print(f"\nActive Teams ({len(teams)}):\n")
        for team in teams:
            print(f"  {team['team_id']}")
            print(f"    Project: {team['project_name']}")
            print(f"    Status: {team['status']}")
            print(f"    Progress: {team['progress']*100:.1f}%")
            print()

    elif command == "status":
        team_id = sys.argv[2]
        status = get_team_status(team_id)
        print(json.dumps(status, indent=2))

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

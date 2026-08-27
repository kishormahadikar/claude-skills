"""
State Persistence & Checkpoint Management for Workflow-AgentTeams

Handles checkpointing, scratchpad management, and work state updates.
Ensures teams can resume after interruptions (API errors, crashes, user logout).
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any


def utc_now() -> str:
    """Get current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def get_base_dir() -> Path:
    """Get base directory for agent teams."""
    return Path(".wf-agentteams")


def save_json(path: Path, data: Dict) -> None:
    """Save JSON data to file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)


def load_json(path: Path) -> Dict:
    """Load JSON data from file."""
    with open(path, 'r') as f:
        return json.load(f)


def save_checkpoint(team_id: str, reason: str = "periodic") -> None:
    """
    Save current state for resumability.

    Args:
        team_id: Team identifier
        reason: Reason for checkpoint (e.g., "phase_complete", "periodic", "user_pause")
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found at {team_dir}")

    # Load current state
    manifest = load_json(team_dir / "team-manifest.json")
    work_state = load_json(team_dir / "work-state.json")

    # Create checkpoint
    checkpoint = {
        "checkpoint_time": utc_now(),
        "reason": reason,
        "team_manifest": manifest,
        "work_state": work_state,
        "resumable": True,
        "checkpoint_number": _get_next_checkpoint_number(team_dir)
    }

    # Save checkpoint
    save_json(team_dir / "checkpoint.json", checkpoint)

    # Also save numbered backup
    checkpoint_backup_dir = team_dir / "checkpoints"
    checkpoint_backup_dir.mkdir(exist_ok=True)
    checkpoint_file = checkpoint_backup_dir / f"checkpoint-{checkpoint['checkpoint_number']:04d}.json"
    save_json(checkpoint_file, checkpoint)

    # Update work state with checkpoint time
    work_state['last_checkpoint'] = checkpoint['checkpoint_time']
    save_json(team_dir / "work-state.json", work_state)

    print(f"💾 Checkpoint saved: #{checkpoint['checkpoint_number']:04d} ({reason})")


def load_checkpoint(team_id: str, checkpoint_number: Optional[int] = None) -> Dict:
    """
    Load checkpoint for team.

    Args:
        team_id: Team identifier
        checkpoint_number: Specific checkpoint number, or None for latest

    Returns:
        Checkpoint data
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    if checkpoint_number is None:
        # Load latest checkpoint
        checkpoint_file = team_dir / "checkpoint.json"
        if not checkpoint_file.exists():
            raise ValueError(f"No checkpoint found for team {team_id}")
        return load_json(checkpoint_file)
    else:
        # Load specific checkpoint
        checkpoint_file = team_dir / "checkpoints" / f"checkpoint-{checkpoint_number:04d}.json"
        if not checkpoint_file.exists():
            raise ValueError(f"Checkpoint #{checkpoint_number} not found for team {team_id}")
        return load_json(checkpoint_file)


def update_work_state(team_id: str, updates: Dict[str, Any]) -> None:
    """
    Update work state with new progress/status.

    Args:
        team_id: Team identifier
        updates: Dictionary of updates to apply
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    if not team_dir.exists():
        raise ValueError(f"Team {team_id} not found")

    work_state = load_json(team_dir / "work-state.json")

    # Apply updates
    work_state.update(updates)
    work_state['last_updated'] = utc_now()

    # Save updated state
    save_json(team_dir / "work-state.json", work_state)


def update_agent_scratchpad(team_id: str, agent_id: str, content: str,
                            entry_type: str = "note") -> None:
    """
    Append to agent's scratchpad (working notes).

    Args:
        team_id: Team identifier
        agent_id: Agent identifier
        content: Content to append
        entry_type: Type of entry (note, checkpoint, finding, question)
    """
    base = get_base_dir()
    scratchpad_dir = base / "teams" / team_id / "scratchpads"
    scratchpad_dir.mkdir(exist_ok=True)

    scratchpad_file = scratchpad_dir / f"{agent_id}-scratchpad.md"
    timestamp = utc_now()

    entry_icons = {
        "note": "📝",
        "checkpoint": "💾",
        "finding": "🔍",
        "question": "❓",
        "heartbeat": "💓"
    }
    icon = entry_icons.get(entry_type, "📝")

    entry = f"\n\n---\n## {icon} {entry_type.upper()}: {timestamp}\n{content}\n"

    # Append to scratchpad
    with open(scratchpad_file, 'a') as f:
        f.write(entry)


def read_agent_scratchpad(team_id: str, agent_id: str,
                          last_n_lines: Optional[int] = None) -> str:
    """
    Read agent's scratchpad.

    Args:
        team_id: Team identifier
        agent_id: Agent identifier
        last_n_lines: Number of lines to read from end, or None for all

    Returns:
        Scratchpad content
    """
    base = get_base_dir()
    scratchpad_file = base / "teams" / team_id / "scratchpads" / f"{agent_id}-scratchpad.md"

    if not scratchpad_file.exists():
        return f"# Scratchpad: {agent_id}\n\n*No entries yet*\n"

    content = scratchpad_file.read_text()

    if last_n_lines:
        lines = content.split('\n')
        content = '\n'.join(lines[-last_n_lines:])

    return content


def create_mom(team_id: str, meeting_id: str, from_who: str,
               to_who: str, content: Dict) -> Dict:
    """
    Create Minutes of Meeting (MoM) for agent.

    Args:
        team_id: Team identifier
        meeting_id: Meeting identifier
        from_who: Sender (usually "delivery_head" or "client")
        to_who: Recipient agent ID
        content: MoM content with summary, decisions, actions

    Returns:
        MoM dictionary
    """
    base = get_base_dir()
    mom_dir = base / "teams" / team_id / "mom-inbox"
    mom_dir.mkdir(exist_ok=True)

    mom = {
        "meeting_id": meeting_id,
        "timestamp": utc_now(),
        "from": from_who,
        "to": to_who,
        "priority": content.get('priority', 'normal'),
        "action_required": content.get('action_required', False),
        "content": content
    }

    # Save MoM to agent's inbox
    mom_file = mom_dir / f"{to_who}-mom.json"
    save_json(mom_file, mom)

    print(f"📧 MoM created: {meeting_id} → {to_who}")

    return mom


def read_mom(team_id: str, agent_id: str) -> Optional[Dict]:
    """
    Read MoM for agent (if exists).

    Args:
        team_id: Team identifier
        agent_id: Agent identifier

    Returns:
        MoM dictionary or None if no MoM exists
    """
    base = get_base_dir()
    mom_file = base / "teams" / team_id / "mom-inbox" / f"{agent_id}-mom.json"

    if not mom_file.exists():
        return None

    return load_json(mom_file)


def delete_mom(team_id: str, agent_id: str) -> None:
    """
    Delete MoM after agent has processed it.

    Args:
        team_id: Team identifier
        agent_id: Agent identifier
    """
    base = get_base_dir()
    mom_file = base / "teams" / team_id / "mom-inbox" / f"{agent_id}-mom.json"

    if mom_file.exists():
        mom_file.unlink()


def log_a2a_message(team_id: str, from_agent: str, to_agent: str,
                    message_type: str, content: str) -> None:
    """
    Log agent-to-agent communication.

    Args:
        team_id: Team identifier
        from_agent: Sender agent ID
        to_agent: Recipient agent ID
        message_type: Message type (REQUEST, RESPONSE, ACK, ESCALATION)
        content: Message content
    """
    base = get_base_dir()
    a2a_dir = base / "teams" / team_id / "a2a-messages"
    a2a_dir.mkdir(exist_ok=True)

    message = {
        "timestamp": utc_now(),
        "from": from_agent,
        "to": to_agent,
        "type": message_type,
        "content": content
    }

    # Append to JSONL file
    a2a_file = a2a_dir / "messages.jsonl"
    with open(a2a_file, 'a') as f:
        f.write(json.dumps(message) + '\n')


def log_meeting(team_id: str, meeting_id: str, topic: str,
                attendees: List[str], discussion: str,
                decisions: List[str], action_items: List[Dict]) -> None:
    """
    Log client-delivery head meeting.

    Args:
        team_id: Team identifier
        meeting_id: Meeting identifier
        topic: Meeting topic
        attendees: List of attendees
        discussion: Discussion summary
        decisions: List of decisions made
        action_items: List of action items with agent assignments
    """
    base = get_base_dir()
    meeting_dir = base / "teams" / team_id / "meeting-logs"
    meeting_dir.mkdir(exist_ok=True)

    meeting_content = f"""# {meeting_id}: {topic}

**Date:** {utc_now()}
**Attendees:** {', '.join(attendees)}

---

## Discussion

{discussion}

---

## Decisions

{chr(10).join(f'{i+1}. {d}' for i, d in enumerate(decisions))}

---

## Action Items

{chr(10).join(f"- [ ] **{item['agent_id']}**: {item['action']}" for item in action_items)}

---

*Meeting logged: {utc_now()}*
"""

    meeting_file = meeting_dir / f"{meeting_id}.md"
    meeting_file.write_text(meeting_content)

    print(f"📋 Meeting logged: {meeting_id}")


def update_task_status(team_id: str, task_id: str, status: str,
                       progress: Optional[float] = None,
                       blockers: Optional[List[str]] = None) -> None:
    """
    Update task status in work state.

    Args:
        team_id: Team identifier
        task_id: Task identifier
        status: New status (pending, in_progress, blocked, completed)
        progress: Progress percentage (0.0-1.0)
        blockers: List of blocker descriptions
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    work_state = load_json(team_dir / "work-state.json")

    if task_id not in work_state['tasks']:
        work_state['tasks'][task_id] = {}

    task = work_state['tasks'][task_id]
    task['status'] = status
    task['last_updated'] = utc_now()

    if progress is not None:
        task['progress'] = progress

    if blockers is not None:
        task['blockers'] = blockers

    if status == 'completed':
        task['completed_at'] = utc_now()
    elif status == 'in_progress' and 'started_at' not in task:
        task['started_at'] = utc_now()

    save_json(team_dir / "work-state.json", work_state)


def calculate_overall_progress(team_id: str) -> float:
    """
    Calculate overall progress based on task completion.

    Args:
        team_id: Team identifier

    Returns:
        Overall progress (0.0-1.0)
    """
    base = get_base_dir()
    team_dir = base / "teams" / team_id

    work_state = load_json(team_dir / "work-state.json")

    if not work_state['tasks']:
        return 0.0

    total_tasks = len(work_state['tasks'])
    completed_tasks = sum(
        1 for task in work_state['tasks'].values()
        if task.get('status') == 'completed'
    )

    # Weighted by individual task progress
    total_progress = sum(
        task.get('progress', 1.0 if task.get('status') == 'completed' else 0.0)
        for task in work_state['tasks'].values()
    )

    overall = total_progress / total_tasks if total_tasks > 0 else 0.0
    return round(overall, 3)


def auto_checkpoint_on_heartbeat(team_id: str, agent_id: str,
                                 current_task: str, status: str) -> None:
    """
    Automatic checkpoint on agent heartbeat (Layer 2 compaction defense).

    Args:
        team_id: Team identifier
        agent_id: Agent identifier
        current_task: Current task ID
        status: What agent is currently doing
    """
    timestamp = utc_now()

    # Write automatic checkpoint to scratchpad
    content = f"""**Status:** {status}
**Task:** {current_task}
**Time:** {timestamp}
"""

    update_agent_scratchpad(team_id, agent_id, content, entry_type="heartbeat")


# Helper functions

def _get_next_checkpoint_number(team_dir: Path) -> int:
    """Get next checkpoint number for team."""
    checkpoint_dir = team_dir / "checkpoints"

    if not checkpoint_dir.exists():
        return 1

    checkpoints = list(checkpoint_dir.glob("checkpoint-*.json"))
    if not checkpoints:
        return 1

    # Extract numbers from filenames
    numbers = []
    for cp in checkpoints:
        try:
            num = int(cp.stem.split('-')[1])
            numbers.append(num)
        except (IndexError, ValueError):
            continue

    return max(numbers, default=0) + 1


def list_checkpoints(team_id: str) -> List[Dict[str, Any]]:
    """
    List all checkpoints for a team.

    Args:
        team_id: Team identifier

    Returns:
        List of checkpoint summaries
    """
    base = get_base_dir()
    checkpoint_dir = base / "teams" / team_id / "checkpoints"

    if not checkpoint_dir.exists():
        return []

    checkpoints = []
    for cp_file in sorted(checkpoint_dir.glob("checkpoint-*.json")):
        try:
            cp_data = load_json(cp_file)
            checkpoints.append({
                "number": cp_data['checkpoint_number'],
                "time": cp_data['checkpoint_time'],
                "reason": cp_data['reason'],
                "progress": cp_data['work_state']['overall_progress']
            })
        except Exception as e:
            print(f"Warning: Could not load {cp_file}: {e}")
            continue

    return checkpoints


# CLI-style interface for testing
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python persist_state.py checkpoint <team_id> [reason]")
        print("  python persist_state.py scratchpad <team_id> <agent_id> <content>")
        print("  python persist_state.py read-scratchpad <team_id> <agent_id>")
        print("  python persist_state.py list-checkpoints <team_id>")
        sys.exit(1)

    command = sys.argv[1]

    if command == "checkpoint":
        team_id = sys.argv[2]
        reason = sys.argv[3] if len(sys.argv) > 3 else "manual"
        save_checkpoint(team_id, reason)

    elif command == "scratchpad":
        team_id = sys.argv[2]
        agent_id = sys.argv[3]
        content = sys.argv[4] if len(sys.argv) > 4 else "Test note"
        update_agent_scratchpad(team_id, agent_id, content)

    elif command == "read-scratchpad":
        team_id = sys.argv[2]
        agent_id = sys.argv[3]
        content = read_agent_scratchpad(team_id, agent_id)
        print(content)

    elif command == "list-checkpoints":
        team_id = sys.argv[2]
        checkpoints = list_checkpoints(team_id)
        print(f"\nCheckpoints for {team_id}:\n")
        for cp in checkpoints:
            print(f"  #{cp['number']:04d} - {cp['time']} ({cp['reason']}) - Progress: {cp['progress']*100:.1f}%")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

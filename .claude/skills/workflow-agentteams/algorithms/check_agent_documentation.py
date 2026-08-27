#!/usr/bin/env python3
"""
Layer 3: Orchestrator Monitoring (Enforcement)

Monitors agent writing behavior and sends reminders when agents
aren't documenting their work frequently enough.

Run every 5 minutes in the orchestrator monitoring loop.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


def get_team_path(team_id: str) -> Path:
    """Get the base path for a team."""
    return Path(f".wf-agentteams/teams/{team_id}")


def get_active_agents(team_id: str) -> List[Dict]:
    """Get list of active agents from team manifest."""
    manifest_path = get_team_path(team_id) / "team-manifest.json"

    if not manifest_path.exists():
        return []

    with open(manifest_path, 'r') as f:
        manifest = json.load(f)

    # Collect all agents from hierarchy
    agents = []
    hierarchy = manifest.get('hierarchy', {})

    # Add team members
    for member in hierarchy.get('team_members', []):
        if member.get('status') == 'active':
            agents.append(member)

    # Add team leads
    for lead in hierarchy.get('team_leads', []):
        if lead.get('status') == 'active':
            agents.append(lead)

    # Add managers
    for manager in hierarchy.get('managers', []):
        if manager.get('status') == 'active':
            agents.append(manager)

    return agents


def get_last_scratchpad_update(team_id: str, agent_id: str) -> Optional[datetime]:
    """Get timestamp of last scratchpad update."""
    scratchpad_path = get_team_path(team_id) / "scratchpads" / f"{agent_id}-notes.md"

    if not scratchpad_path.exists():
        return None

    # Get file modification time
    mtime = scratchpad_path.stat().st_mtime
    return datetime.fromtimestamp(mtime, tz=timezone.utc)


def get_last_work_log_entry(team_id: str, agent_id: str) -> Optional[datetime]:
    """Get timestamp of last work log entry in agent's current ticket."""
    ticket = get_agent_current_ticket(team_id, agent_id)

    if not ticket or not ticket.get('work_log'):
        return None

    # Parse last work log timestamp
    last_entry = ticket['work_log'][-1]
    timestamp_str = last_entry.get('timestamp')

    if not timestamp_str:
        return None

    try:
        return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except ValueError:
        return None


def get_agent_current_ticket(team_id: str, agent_id: str) -> Optional[Dict]:
    """Get the ticket currently assigned to an agent."""
    tickets_dir = get_team_path(team_id) / "tickets"

    if not tickets_dir.exists():
        return None

    # Find tickets assigned to this agent
    for ticket_file in tickets_dir.glob("TICKET-*.md"):
        try:
            content = ticket_file.read_text()

            # Parse ticket metadata (simple parsing)
            if f"**Assigned:** {agent_id}" in content and "**Status:** 🔄 IN_PROGRESS" in content:
                # Extract work log entries
                work_log = parse_work_log_from_ticket(content)

                return {
                    'id': ticket_file.stem,
                    'assigned_to': agent_id,
                    'status': 'IN_PROGRESS',
                    'work_log': work_log
                }
        except Exception:
            continue

    return None


def parse_work_log_from_ticket(ticket_content: str) -> List[Dict]:
    """Parse work log entries from ticket markdown."""
    work_log = []
    lines = ticket_content.split('\n')

    in_work_log = False
    current_entry = None

    for line in lines:
        if line.strip() == "## Work Log":
            in_work_log = True
            continue

        if in_work_log and line.startswith('###'):
            # New work log entry
            # Format: ### 2026-08-26 14:15 - Started analysis
            if current_entry:
                work_log.append(current_entry)

            parts = line[4:].split(' - ', 1)
            if len(parts) == 2:
                timestamp_str, title = parts
                current_entry = {
                    'timestamp': timestamp_str.strip() + 'T00:00:00Z',
                    'title': title.strip()
                }

        if in_work_log and line.startswith('##') and not line.startswith('###'):
            # Exited work log section
            if current_entry:
                work_log.append(current_entry)
            break

    return work_log


def estimate_agent_context_size(team_id: str, agent_id: str) -> int:
    """Estimate agent's current context size in tokens."""
    # Read agent's message history from team-health or team-messages
    health_path = get_team_path(team_id) / "team-health.json"

    if not health_path.exists():
        return 0

    with open(health_path, 'r') as f:
        health = json.load(f)

    agent_health = health.get('agents', {}).get(agent_id, {})
    message_count = agent_health.get('message_count', 0)

    # Rough estimate: 500 tokens per message exchange
    return message_count * 500


def send_reminder(team_id: str, agent_id: str, message: str, urgency: str = "normal"):
    """Send reminder message to agent via a2a-messages."""
    messages_dir = get_team_path(team_id) / "a2a-messages"
    messages_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc)
    message_id = f"reminder-{agent_id}-{int(timestamp.timestamp())}"

    reminder = {
        'message_id': message_id,
        'timestamp': timestamp.isoformat(),
        'from': 'orchestrator',
        'to': agent_id,
        'type': 'reminder',
        'urgency': urgency,
        'content': message
    }

    message_file = messages_dir / f"{message_id}.json"
    with open(message_file, 'w') as f:
        json.dump(reminder, f, indent=2)

    print(f"📨 Reminder sent to {agent_id}: {message}")


def send_urgent_reminder(team_id: str, agent_id: str, message: str):
    """Send urgent reminder with escalation."""
    urgent_message = f"""
🚨 URGENT: Context Compaction Warning

{message}

Your context is approaching compaction threshold.
You MUST update your ticket work log NOW with all findings and progress.

If you don't write your work down, it will be LOST when context compacts.

Take 2 minutes RIGHT NOW to:
1. Update ticket work log with current findings
2. Write checkpoint to scratchpad
3. List any blockers or questions

This is NOT optional.
"""

    send_reminder(team_id, agent_id, urgent_message, urgency="critical")


def monitor_agent_writing(team_id: str):
    """
    Check if agents are writing enough to their tickets and scratchpads.

    Layer 3 of the multi-layer compaction defense system.
    This runs every 5 minutes in the orchestrator monitoring loop.
    """
    print(f"\n📊 Monitoring agent documentation for team {team_id}...")

    agents = get_active_agents(team_id)

    if not agents:
        print("  No active agents found.")
        return

    now = datetime.now(timezone.utc)
    warnings_sent = 0
    urgent_sent = 0

    for agent in agents:
        agent_id = agent.get('agent_id') or agent.get('id')

        if not agent_id:
            continue

        # Check last scratchpad update
        last_scratchpad = get_last_scratchpad_update(team_id, agent_id)
        minutes_since_scratchpad = None

        if last_scratchpad:
            minutes_since_scratchpad = (now - last_scratchpad).total_seconds() / 60

        # Check last ticket work log
        last_work_log = get_last_work_log_entry(team_id, agent_id)
        minutes_since_work_log = None

        if last_work_log:
            minutes_since_work_log = (now - last_work_log).total_seconds() / 60

        # Estimate context size
        estimated_context = estimate_agent_context_size(team_id, agent_id)

        # Decision logic
        needs_warning = False
        needs_urgent = False

        # Level 1: No scratchpad update in 20 minutes
        if last_scratchpad is None or minutes_since_scratchpad > 20:
            needs_warning = True

        # Level 2: No work log in 30 minutes AND context is large
        if (last_work_log is None or minutes_since_work_log > 30) and estimated_context > 100000:
            needs_urgent = True

        # Send appropriate reminder
        if needs_urgent:
            send_urgent_reminder(
                team_id,
                agent_id,
                "UPDATE TICKET WORK LOG NOW - context may compact soon"
            )
            urgent_sent += 1
            print(f"  🚨 URGENT reminder sent to {agent_id}")
        elif needs_warning:
            send_reminder(
                team_id,
                agent_id,
                "⚠️ Write progress checkpoint to scratchpad. It's been >20 minutes since last update."
            )
            warnings_sent += 1
            print(f"  ⚠️ Warning sent to {agent_id}")
        else:
            print(f"  ✅ {agent_id}: Writing regularly (scratchpad: {minutes_since_scratchpad:.1f}m ago)")

    print(f"\n📊 Monitoring complete: {warnings_sent} warnings, {urgent_sent} urgent reminders")


def main():
    """Main entry point for testing."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python check_agent_documentation.py <team_id>")
        sys.exit(1)

    team_id = sys.argv[1]
    monitor_agent_writing(team_id)


if __name__ == '__main__':
    main()

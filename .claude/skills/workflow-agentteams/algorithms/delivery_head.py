"""
Delivery Head - Client Meeting System for workflow-agentteams

Provides:
- Client-Delivery Head meeting protocol
- Minutes of Meeting (MoM) creation and distribution
- Team status reporting
- Direct messaging to agents
- Deliverables tracking

Simulates real service company client interaction where user acts as client
and can call meetings anytime during execution.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ticket_system import (
    load_ticket,
    list_tickets,
    get_blocked_tickets,
    get_agent_current_ticket,
    TicketStatus
)


def _utc_now() -> str:
    """Get current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def _get_team_dir(team_id: str) -> Path:
    """Get team directory path."""
    return Path(f".wf-agentteams/teams/{team_id}")


def _ensure_team_dirs(team_id: str):
    """Ensure all team subdirectories exist."""
    team_dir = _get_team_dir(team_id)

    dirs = [
        "meeting-logs",
        "mom-inbox",
        "deliverables",
        "a2a-messages"
    ]

    for d in dirs:
        (team_dir / d).mkdir(parents=True, exist_ok=True)


def load_manifest(team_id: str) -> Dict:
    """Load team manifest."""
    manifest_path = _get_team_dir(team_id) / "team-manifest.json"

    if not manifest_path.exists():
        raise FileNotFoundError(f"Team manifest not found for {team_id}")

    with open(manifest_path) as f:
        return json.load(f)


def save_manifest(team_id: str, manifest: Dict):
    """Save team manifest."""
    manifest_path = _get_team_dir(team_id) / "team-manifest.json"
    manifest["updated_at"] = _utc_now()

    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)


def load_work_state(team_id: str) -> Dict:
    """Load work state."""
    work_state_path = _get_team_dir(team_id) / "work-state.json"

    if not work_state_path.exists():
        return {
            "phase": "Phase 0: Initialization",
            "overall_progress": 0.0,
            "tasks": {},
            "last_checkpoint": _utc_now()
        }

    with open(work_state_path) as f:
        return json.load(f)


def get_recent_tickets(team_id: str, limit: int = 10) -> List[Dict]:
    """Get most recent tickets."""
    tickets = list_tickets(team_id)
    # Sort by updated_at descending
    tickets.sort(key=lambda t: t.get("updated_at", ""), reverse=True)
    return tickets[:limit]


# ====================
# MEETING PROTOCOL
# ====================

def handle_meeting_request(team_id: str, client_message: str, topic: str = "General Discussion") -> Dict:
    """
    Process /meeting command from client.

    Client can call meeting anytime with Delivery Head to discuss progress,
    make decisions, or provide corrections.

    Args:
        team_id: Team identifier
        client_message: What the client wants to discuss
        topic: Meeting topic/subject

    Returns:
        Dictionary with:
        - delivery_head_response: Response from Delivery Head
        - mom_id: Meeting ID
        - action_items: List of action items with assignees
    """
    _ensure_team_dirs(team_id)

    print(f"\n{'='*60}")
    print(f"📊 MEETING REQUESTED: {topic}")
    print(f"{'='*60}\n")

    # Load team context
    manifest = load_manifest(team_id)
    work_state = load_work_state(team_id)
    recent_tickets = get_recent_tickets(team_id, limit=10)

    # Prepare Delivery Head context
    context = {
        "project": manifest.get('project_name', 'Unknown Project'),
        "progress": work_state.get('overall_progress', 0.0),
        "active_agents": len([
            a for a in manifest.get('hierarchy', {}).get('team_members', [])
            if a.get('status') == 'active'
        ]),
        "recent_work": recent_tickets,
        "blockers": get_blocked_tickets(team_id)
    }

    # Generate Delivery Head response (simplified - in real impl would use LLM)
    response = generate_delivery_head_response(client_message, context)

    # Create MoM
    mom_id = create_mom(team_id, client_message, response, context, topic)

    # Extract action items from response
    action_items = extract_action_items(response, manifest)

    # Distribute to relevant agents
    if action_items:
        distribute_mom(team_id, mom_id, action_items)

    print(f"\n✅ Meeting concluded. MoM: {mom_id}")

    return {
        "delivery_head_response": response,
        "mom_id": mom_id,
        "action_items": action_items,
        "context": context
    }


def generate_delivery_head_response(client_message: str, context: Dict) -> str:
    """
    Generate contextual response from Delivery Head perspective.

    In production, this would use an LLM with Delivery Head role.
    For now, provides templated response with context.
    """
    response = f"""Thank you for the meeting request.

## Current Status

Project: {context['project']}
Progress: {context['progress'] * 100:.1f}%
Active Team Members: {context['active_agents']}
Blocked Tickets: {len(context['blockers'])}

## Recent Work

"""

    for ticket in context['recent_work'][:5]:
        status = TicketStatus[ticket['status']].display
        response += f"- {ticket['ticket_id']}: {ticket['title']} ({status})\n"

    response += f"\n## Your Input\n\n{client_message}\n\n"
    response += "## Response\n\n"
    response += "Acknowledged. I will coordinate with the team to address your input.\n\n"

    if context['blockers']:
        response += "## Current Blockers\n\n"
        for blocker in context['blockers']:
            response += f"- {blocker['ticket_id']}: {blocker['title']}\n"

    return response


def create_mom(
    team_id: str,
    client_message: str,
    dh_response: str,
    context: Dict,
    topic: str
) -> str:
    """
    Create formal Minutes of Meeting document.

    Format follows enterprise MoM standard with attendees, discussion,
    decisions, and action items.
    """
    _ensure_team_dirs(team_id)

    mom_id = f"MOM-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    # Extract action items and decisions
    action_items_text = _extract_action_items_from_response(dh_response)
    decisions_text = _extract_decisions_from_messages(client_message, dh_response)

    mom_content = f"""---
mom_id: {mom_id}
date: {_utc_now()}
attendees: [Client, Delivery Head]
project: {context['project']}
topic: {topic}
---

# Meeting: {topic}

**Date:** {_utc_now()}
**Attendees:** Client, Delivery Head
**Project:** {context['project']}

---

## Client Query

{client_message}

---

## Delivery Head Response

{dh_response}

---

## Decisions Made

{decisions_text}

---

## Action Items

{action_items_text}

---

## Current Status Summary

- **Progress:** {context['progress'] * 100:.1f}%
- **Active Agents:** {context['active_agents']}
- **Blocked Tickets:** {len(context.get('blockers', []))}

---

## Next Steps

Team will continue work incorporating client feedback.
Delivery Head will monitor progress and escalate any blockers.

---

*End of Meeting Minutes*
"""

    # Save MoM
    mom_path = _get_team_dir(team_id) / "meeting-logs" / f"{mom_id}.md"
    mom_path.write_text(mom_content)

    # Update meeting index
    update_meeting_index(team_id, mom_id, topic)

    print(f"📝 MoM created: {mom_id}")

    return mom_id


def _extract_action_items_from_response(response: str) -> str:
    """Extract action items from response text."""
    # Simple extraction - in production would use NLP/LLM
    if "action" in response.lower() or "should" in response.lower() or "will" in response.lower():
        return "- Team will incorporate client feedback into ongoing work\n- Delivery Head will monitor progress"
    return "- No specific action items identified"


def _extract_decisions_from_messages(client_message: str, dh_response: str) -> str:
    """Extract decisions from meeting messages."""
    # Simple extraction - in production would use NLP/LLM
    decisions = []

    # Look for decision keywords
    if any(word in client_message.lower() for word in ["change", "update", "modify", "adjust"]):
        decisions.append("- Client requested changes to implementation")

    if any(word in client_message.lower() for word in ["approve", "yes", "proceed", "continue"]):
        decisions.append("- Client approved current approach")

    if not decisions:
        decisions.append("- No formal decisions made; discussion for alignment")

    return '\n'.join(decisions)


def extract_action_items(response: str, manifest: Dict) -> List[Dict]:
    """
    Extract structured action items from response.

    Returns list of action items with assigned agents.
    """
    # Simplified - in production would use NLP/LLM to extract from response
    action_items = []

    # Get active agents
    active_agents = [
        a for a in manifest.get('hierarchy', {}).get('team_members', [])
        if a.get('status') == 'active'
    ]

    # For now, create generic action item for all active agents
    if active_agents and ("change" in response.lower() or "update" in response.lower()):
        for agent in active_agents[:3]:  # Top 3 active agents
            action_items.append({
                "description": "Review and incorporate client feedback from meeting",
                "assigned_to": agent['agent_id'],
                "priority": "high",
                "deadline": "Next deliverable review"
            })

    return action_items


def distribute_mom(team_id: str, mom_id: str, action_items: List[Dict]):
    """
    Distribute MoM to relevant agents via inbox files.

    Each agent gets personalized inbox file with:
    - Full MoM reference
    - Highlighted action items for them
    - Priority level
    """
    _ensure_team_dirs(team_id)

    manifest = load_manifest(team_id)
    mom_path = _get_team_dir(team_id) / "meeting-logs" / f"{mom_id}.md"
    mom_content = mom_path.read_text()

    # Group action items by agent
    agent_actions = {}
    for action in action_items:
        agent_id = action['assigned_to']
        if agent_id not in agent_actions:
            agent_actions[agent_id] = []
        agent_actions[agent_id].append(action)

    # Distribute to each agent with actions
    for agent_id, actions in agent_actions.items():
        inbox_entry = format_inbox_entry(mom_id, mom_content, actions, agent_id)

        inbox_path = _get_team_dir(team_id) / "mom-inbox" / f"{agent_id}-inbox.md"

        # Append to inbox (mark as UNREAD)
        with open(inbox_path, 'a') as f:
            f.write(f"\n\n{'='*60}\n")
            f.write(f"[UNREAD] {mom_id}\n")
            f.write(f"{'='*60}\n\n")
            f.write(inbox_entry)

        print(f"📧 MoM distributed to {agent_id}")

    # Also notify team leads if present
    team_leads = manifest.get('hierarchy', {}).get('team_leads', [])
    for lead in team_leads:
        lead_id = lead['id']
        inbox_entry = format_inbox_entry(mom_id, mom_content, action_items, lead_id, is_lead=True)

        inbox_path = _get_team_dir(team_id) / "mom-inbox" / f"{lead_id}-inbox.md"

        with open(inbox_path, 'a') as f:
            f.write(f"\n\n{'='*60}\n")
            f.write(f"[UNREAD] {mom_id}\n")
            f.write(f"{'='*60}\n\n")
            f.write(inbox_entry)

        print(f"📧 MoM distributed to {lead_id} (Team Lead)")


def format_inbox_entry(
    mom_id: str,
    mom_content: str,
    agent_actions: List[Dict],
    agent_id: str,
    is_lead: bool = False
) -> str:
    """Format inbox entry for agent."""
    entry = f"# MoM Notification: {mom_id}\n\n"
    entry += f"**To:** {agent_id}\n"
    entry += f"**From:** Delivery Head\n"
    entry += f"**Priority:** {'High' if agent_actions else 'Normal'}\n"
    entry += f"**Action Required:** {'Yes' if agent_actions else 'No (FYI only)'}\n\n"

    entry += "---\n\n"

    if is_lead:
        entry += "## Team Lead Notice\n\n"
        entry += "As Team Lead, you are receiving this MoM for awareness.\n"
        entry += "Please ensure your team members complete their assigned actions.\n\n"

    if agent_actions:
        entry += "## Your Action Items\n\n"
        for i, action in enumerate(agent_actions, 1):
            entry += f"{i}. **{action['description']}**\n"
            entry += f"   - Priority: {action.get('priority', 'medium')}\n"
            entry += f"   - Deadline: {action.get('deadline', 'TBD')}\n\n"

        entry += "---\n\n"

    entry += "## Full Meeting Minutes\n\n"
    entry += f"See complete MoM: `meeting-logs/{mom_id}.md`\n\n"
    entry += "### Summary\n\n"

    # Extract first 500 chars of MoM content as summary
    summary = mom_content[:500] + "..." if len(mom_content) > 500 else mom_content
    entry += f"```\n{summary}\n```\n\n"

    entry += "---\n\n"
    entry += "**Instructions:**\n"
    entry += "1. Read the full MoM in meeting-logs/\n"
    entry += "2. Update your work based on client feedback\n"
    entry += "3. Record changes in your ticket work log\n"
    entry += "4. Update your scratchpad with meeting insights\n"

    return entry


def agent_read_mom_inbox(team_id: str, agent_id: str) -> List[Dict]:
    """
    Agent reads their MoM inbox on spawn/resume.

    Returns unread MoM entries. Marks them as read after loading.
    """
    inbox_path = _get_team_dir(team_id) / "mom-inbox" / f"{agent_id}-inbox.md"

    if not inbox_path.exists():
        return []

    inbox_content = inbox_path.read_text()

    # Parse unread entries (marked with [UNREAD])
    unread_entries = parse_unread_entries(inbox_content)

    # Mark as read
    if unread_entries:
        mark_entries_read(inbox_path)

    return unread_entries


def parse_unread_entries(inbox_content: str) -> List[Dict]:
    """Parse unread MoM entries from inbox."""
    entries = []

    lines = inbox_content.split('\n')
    current_entry = None

    for line in lines:
        if '[UNREAD]' in line:
            if current_entry:
                entries.append(current_entry)

            mom_id = line.split('[UNREAD]')[1].strip()
            current_entry = {
                'mom_id': mom_id,
                'content': '',
                'action_items': []
            }
        elif current_entry:
            current_entry['content'] += line + '\n'

            # Extract action items
            if line.strip().startswith(('1.', '2.', '3.', '4.', '5.')):
                action = line.strip()[2:].strip().lstrip('**').rstrip('**')
                if action:
                    current_entry['action_items'].append(action)

    if current_entry:
        entries.append(current_entry)

    return entries


def mark_entries_read(inbox_path: Path):
    """Mark inbox entries as read by replacing [UNREAD] with [READ]."""
    content = inbox_path.read_text()
    updated = content.replace('[UNREAD]', '[READ]')
    inbox_path.write_text(updated)


def update_meeting_index(team_id: str, mom_id: str, topic: str):
    """Update meeting index with new meeting."""
    index_path = _get_team_dir(team_id) / "meeting-logs" / "INDEX.md"

    entry = f"- [{mom_id}]({mom_id}.md) - {topic} - {_utc_now()}\n"

    if not index_path.exists():
        index_path.write_text(f"# Meeting Logs Index\n\n{entry}")
    else:
        with open(index_path, 'a') as f:
            f.write(entry)


# ====================
# CLIENT COMMANDS
# ====================

def handle_team_status(team_id: str) -> Dict:
    """
    Handle /team-status command.

    Returns comprehensive team status with progress, agents, tickets, blockers.
    """
    manifest = load_manifest(team_id)
    work_state = load_work_state(team_id)

    all_tickets = list_tickets(team_id)
    blocked = get_blocked_tickets(team_id)

    team_members = manifest.get('hierarchy', {}).get('team_members', [])

    status = {
        "project": manifest.get('project_name', 'Unknown'),
        "team_id": team_id,
        "status": manifest.get('status', 'unknown'),
        "created": manifest.get('created_at', 'unknown'),
        "progress": work_state.get('overall_progress', 0.0),
        "agents": {
            "active": len([a for a in team_members if a.get('status') == 'active']),
            "suspended": len([a for a in team_members if a.get('status') == 'suspended']),
            "total": len(team_members)
        },
        "tickets": {
            "total": len(all_tickets),
            "in_progress": len([t for t in all_tickets if t['status'] == TicketStatus.IN_PROGRESS.label]),
            "done": len([t for t in all_tickets if t['status'] == TicketStatus.DONE.label]),
            "blocked": len(blocked)
        },
        "recent_activity": get_recent_activity(team_id, limit=5)
    }

    return format_status_report(status)


def get_recent_activity(team_id: str, limit: int = 5) -> List[str]:
    """Get recent team activity from tickets."""
    tickets = get_recent_tickets(team_id, limit=limit)

    activity = []
    for ticket in tickets:
        status = TicketStatus[ticket['status']].display
        activity.append(f"{ticket['ticket_id']}: {ticket['title']} - {status}")

    return activity


def format_status_report(status: Dict) -> str:
    """Format team status report."""
    report = f"""
{'='*60}
TEAM STATUS REPORT
{'='*60}

Project: {status['project']}
Team ID: {status['team_id']}
Status: {status['status']}
Created: {status['created']}

{'='*60}
PROGRESS
{'='*60}

Overall: {status['progress'] * 100:.1f}%

{'='*60}
AGENTS
{'='*60}

Active: {status['agents']['active']}
Suspended: {status['agents']['suspended']}
Total: {status['agents']['total']}

{'='*60}
TICKETS
{'='*60}

Total: {status['tickets']['total']}
In Progress: {status['tickets']['in_progress']}
Done: {status['tickets']['done']}
Blocked: {status['tickets']['blocked']}

{'='*60}
RECENT ACTIVITY
{'='*60}

"""

    for activity in status['recent_activity']:
        report += f"- {activity}\n"

    report += f"\n{'='*60}\n"

    return report


def handle_tell_agent(team_id: str, agent_id: str, message: str) -> Dict:
    """
    Handle /tell <agent-id> <message> command.

    Delivers direct message from client to specific agent via Delivery Head.
    """
    _ensure_team_dirs(team_id)

    # Validate agent exists
    manifest = load_manifest(team_id)
    agent = find_agent(manifest, agent_id)

    if not agent:
        return {"error": f"Agent {agent_id} not found in team {team_id}"}

    # Create message file
    msg_id = f"MSG-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    msg_path = _get_team_dir(team_id) / "a2a-messages" / f"{agent_id}-from-client.md"

    msg_content = f"""---
msg_id: {msg_id}
from: Client
to: {agent_id}
via: Delivery Head
timestamp: {_utc_now()}
priority: high
---

# Direct Message from Client

{message}

---

**Instructions:**
- This message is from the client, forwarded by Delivery Head
- Respond or adjust your work as needed
- Log any changes in your ticket work log
- If you need clarification, ask via Delivery Head
"""

    # Append to agent's message file
    with open(msg_path, 'a') as f:
        f.write(f"\n\n{'='*60}\n")
        f.write(msg_content)

    return {
        "delivered": True,
        "agent_id": agent_id,
        "message": f"Message delivered to {agent_id}",
        "msg_id": msg_id
    }


def find_agent(manifest: Dict, agent_id: str) -> Optional[Dict]:
    """Find agent in manifest hierarchy."""
    team_members = manifest.get('hierarchy', {}).get('team_members', [])

    for agent in team_members:
        if agent.get('agent_id') == agent_id:
            return agent

    return None


def handle_deliverables(team_id: str) -> Dict:
    """
    Handle /deliverables command.

    Returns list of all completed deliverables from tickets.
    """
    deliverables_dir = _get_team_dir(team_id) / "deliverables"

    if not deliverables_dir.exists():
        return {
            "deliverables": [],
            "report": "No deliverables directory found."
        }

    deliverables = []

    # Get deliverables from files
    for filepath in deliverables_dir.iterdir():
        if filepath.is_file():
            deliverables.append({
                "filename": filepath.name,
                "path": str(filepath),
                "size": filepath.stat().st_size,
                "modified": datetime.fromtimestamp(filepath.stat().st_mtime, tz=timezone.utc).isoformat()
            })

    # Also get deliverables from tickets
    all_tickets = list_tickets(team_id)
    for ticket in all_tickets:
        if ticket.get('deliverables'):
            for deliv in ticket['deliverables']:
                deliverables.append({
                    "ticket_id": ticket['ticket_id'],
                    "description": deliv,
                    "status": ticket['status']
                })

    report = format_deliverables_report(deliverables)

    return {
        "deliverables": deliverables,
        "report": report
    }


def format_deliverables_report(deliverables: List[Dict]) -> str:
    """Format deliverables report."""
    if not deliverables:
        return "No deliverables found."

    report = f"""
{'='*60}
DELIVERABLES REPORT
{'='*60}

Total Deliverables: {len(deliverables)}

{'='*60}
FILES
{'='*60}

"""

    file_delivs = [d for d in deliverables if 'filename' in d]
    for deliv in file_delivs:
        report += f"- {deliv['filename']} ({deliv['size']} bytes)\n"
        report += f"  Path: {deliv['path']}\n"
        report += f"  Modified: {deliv['modified']}\n\n"

    report += f"""{'='*60}
TICKET DELIVERABLES
{'='*60}

"""

    ticket_delivs = [d for d in deliverables if 'ticket_id' in d]
    for deliv in ticket_delivs:
        report += f"- {deliv['ticket_id']}: {deliv['description']}\n"
        report += f"  Status: {deliv['status']}\n\n"

    report += f"{'='*60}\n"

    return report


# ====================
# COMMAND PARSER
# ====================

CLIENT_COMMANDS = {
    "meeting": handle_meeting_request,
    "team-status": handle_team_status,
    "tell": handle_tell_agent,
    "deliverables": handle_deliverables,
}


def parse_client_command(command_string: str, team_id: str) -> Dict:
    """
    Parse and route client command.

    Supported commands:
    - /meeting <topic>: <message>
    - /team-status
    - /tell <agent-id> <message>
    - /deliverables
    """
    parts = command_string.strip().split(maxsplit=1)

    if not parts:
        return {"error": "Empty command"}

    command = parts[0].lstrip('/').lower()
    args = parts[1] if len(parts) > 1 else ""

    if command == "meeting":
        # Parse: /meeting <topic>: <message>
        if ':' in args:
            topic, message = args.split(':', 1)
            return handle_meeting_request(team_id, message.strip(), topic.strip())
        else:
            return handle_meeting_request(team_id, args, "General Discussion")

    elif command == "team-status":
        status = handle_team_status(team_id)
        return {"success": True, "report": status}

    elif command == "tell":
        # Parse: /tell <agent-id> <message>
        agent_parts = args.split(maxsplit=1)
        if len(agent_parts) < 2:
            return {"error": "Usage: /tell <agent-id> <message>"}

        agent_id, message = agent_parts
        return handle_tell_agent(team_id, agent_id, message)

    elif command == "deliverables":
        return handle_deliverables(team_id)

    else:
        return {"error": f"Unknown command: /{command}"}

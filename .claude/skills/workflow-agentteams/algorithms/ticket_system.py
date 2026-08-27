"""
Jira-Style Ticket System for workflow-agentteams

Provides work tracking with status management, work logs, dependencies,
and scratchpads for context preservation across compaction/crashes.

Like real engineers using Jira - agents write work to tickets continuously
so context survives compaction/crashes.
"""

import json
import os
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


class TicketStatus(Enum):
    """Ticket status states with display emojis."""
    TODO = ("📋", "TODO")
    IN_PROGRESS = ("🔄", "IN_PROGRESS")
    BLOCKED = ("🚧", "BLOCKED")
    REVIEW = ("👀", "REVIEW")
    DONE = ("✅", "DONE")
    CANCELLED = ("❌", "CANCELLED")

    def __init__(self, emoji: str, label: str):
        self.emoji = emoji
        self.label = label

    @property
    def display(self) -> str:
        """Returns emoji + label for display."""
        return f"{self.emoji} {self.label}"


class TicketPriority(Enum):
    """Ticket priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# Valid status transitions
VALID_TRANSITIONS = {
    TicketStatus.TODO: {TicketStatus.IN_PROGRESS, TicketStatus.CANCELLED},
    TicketStatus.IN_PROGRESS: {TicketStatus.BLOCKED, TicketStatus.REVIEW, TicketStatus.DONE, TicketStatus.CANCELLED},
    TicketStatus.BLOCKED: {TicketStatus.IN_PROGRESS, TicketStatus.CANCELLED},
    TicketStatus.REVIEW: {TicketStatus.IN_PROGRESS, TicketStatus.DONE, TicketStatus.CANCELLED},
    TicketStatus.DONE: set(),  # Terminal state
    TicketStatus.CANCELLED: set(),  # Terminal state
}


def _get_team_dir(team_id: str) -> Path:
    """Get team directory path."""
    return Path(f".wf-agentteams/teams/{team_id}")


def _get_tickets_dir(team_id: str) -> Path:
    """Get tickets directory for team."""
    return _get_team_dir(team_id) / "tickets"


def _get_scratchpads_dir(team_id: str) -> Path:
    """Get scratchpads directory for team."""
    return _get_team_dir(team_id) / "scratchpads"


def _ensure_dirs(team_id: str):
    """Ensure team directories exist."""
    _get_tickets_dir(team_id).mkdir(parents=True, exist_ok=True)
    _get_scratchpads_dir(team_id).mkdir(parents=True, exist_ok=True)


def _utc_now() -> str:
    """Get current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def _generate_ticket_id(team_id: str) -> str:
    """Generate next ticket ID for team."""
    tickets_dir = _get_tickets_dir(team_id)
    if not tickets_dir.exists():
        return "TICKET-001"

    # Find highest ticket number
    max_num = 0
    for ticket_file in tickets_dir.glob("TICKET-*.md"):
        try:
            num = int(ticket_file.stem.split("-")[1])
            max_num = max(max_num, num)
        except (IndexError, ValueError):
            continue

    return f"TICKET-{max_num + 1:03d}"


def create_ticket(
    team_id: str,
    title: str,
    description: str,
    assigned_to: Optional[str] = None,
    depends_on: Optional[List[str]] = None,
    priority: str = "medium",
    ticket_id: Optional[str] = None
) -> Dict:
    """
    Create a new ticket.

    Args:
        team_id: Team identifier
        title: Ticket title
        description: What needs to be done
        assigned_to: Agent ID assigned to ticket
        depends_on: List of ticket IDs this depends on
        priority: Priority level (low/medium/high/urgent)
        ticket_id: Optional specific ticket ID (auto-generated if None)

    Returns:
        Ticket data dictionary
    """
    _ensure_dirs(team_id)

    if ticket_id is None:
        ticket_id = _generate_ticket_id(team_id)

    ticket_data = {
        "ticket_id": ticket_id,
        "title": title,
        "status": TicketStatus.TODO.label,
        "assigned_to": assigned_to,
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "priority": priority,
        "depends_on": depends_on or [],
        "blocks": [],  # Will be computed
        "description": description,
        "work_log": [],
        "findings": [],
        "deliverables": []
    }

    # Update dependency graph
    _update_dependency_graph(team_id, ticket_id, depends_on or [])

    # Save ticket
    save_ticket(team_id, ticket_id, ticket_data)

    return ticket_data


def load_ticket(team_id: str, ticket_id: str) -> Optional[Dict]:
    """Load ticket data from file."""
    ticket_path = _get_tickets_dir(team_id) / f"{ticket_id}.md"

    if not ticket_path.exists():
        return None

    content = ticket_path.read_text()
    ticket_data = _parse_ticket_markdown(content)
    ticket_data["ticket_id"] = ticket_id

    return ticket_data


def save_ticket(team_id: str, ticket_id: str, ticket_data: Dict):
    """Save ticket data to markdown file."""
    _ensure_dirs(team_id)
    ticket_path = _get_tickets_dir(team_id) / f"{ticket_id}.md"
    ticket_data["updated_at"] = _utc_now()
    markdown = _ticket_to_markdown(ticket_data)
    ticket_path.write_text(markdown)


def update_ticket_status(
    team_id: str,
    ticket_id: str,
    new_status: str,
    note: Optional[str] = None
) -> Dict:
    """Update ticket status with validation."""
    ticket = load_ticket(team_id, ticket_id)
    if not ticket:
        raise ValueError(f"Ticket {ticket_id} not found")

    # Validate transition
    old_status = TicketStatus[ticket["status"]]
    new_status_enum = TicketStatus[new_status]

    if new_status_enum not in VALID_TRANSITIONS[old_status]:
        raise ValueError(
            f"Invalid transition: {old_status.label} -> {new_status_enum.label}"
        )

    # Update status and save
    ticket["status"] = new_status
    save_ticket(team_id, ticket_id, ticket)

    # Add work log entry
    log_entry = f"Status changed: {old_status.label} → {new_status_enum.label}"
    if note:
        log_entry += f"\n{note}"

    ticket = add_work_log_entry(team_id, ticket_id, log_entry)

    # If moved to DONE, notify blocked tickets
    if new_status_enum == TicketStatus.DONE:
        _notify_blocked_tickets(team_id, ticket_id)

    return ticket


def add_work_log_entry(team_id: str, ticket_id: str, entry: str) -> Dict:
    """Add work log entry to ticket."""
    ticket = load_ticket(team_id, ticket_id)
    if not ticket:
        raise ValueError(f"Ticket {ticket_id} not found")

    timestamp = _utc_now()
    ticket["work_log"].append({"timestamp": timestamp, "entry": entry})
    save_ticket(team_id, ticket_id, ticket)

    return ticket


def add_finding(team_id: str, ticket_id: str, finding: str) -> Dict:
    """Add finding/discovery to ticket."""
    ticket = load_ticket(team_id, ticket_id)
    if not ticket:
        raise ValueError(f"Ticket {ticket_id} not found")

    ticket["findings"].append(finding)
    save_ticket(team_id, ticket_id, ticket)
    return ticket


def add_deliverable(team_id: str, ticket_id: str, deliverable: str) -> Dict:
    """Add deliverable to ticket."""
    ticket = load_ticket(team_id, ticket_id)
    if not ticket:
        raise ValueError(f"Ticket {ticket_id} not found")

    ticket["deliverables"].append(deliverable)
    save_ticket(team_id, ticket_id, ticket)
    return ticket


def get_agent_current_ticket(team_id: str, agent_id: str) -> Optional[Dict]:
    """Get the current ticket assigned to an agent."""
    tickets = list_tickets(team_id, filters={"assigned_to": agent_id})

    for ticket in tickets:
        status = TicketStatus[ticket["status"]]
        if status not in {TicketStatus.DONE, TicketStatus.CANCELLED}:
            return ticket

    return None


def get_blocked_tickets(team_id: str) -> List[Dict]:
    """Get all tickets with BLOCKED status."""
    return list_tickets(team_id, filters={"status": TicketStatus.BLOCKED.label})


def list_tickets(team_id: str, filters: Optional[Dict] = None) -> List[Dict]:
    """List all tickets with optional filtering."""
    tickets_dir = _get_tickets_dir(team_id)

    if not tickets_dir.exists():
        return []

    tickets = []
    for ticket_file in sorted(tickets_dir.glob("TICKET-*.md")):
        ticket_id = ticket_file.stem
        ticket = load_ticket(team_id, ticket_id)

        if ticket:
            if filters:
                match = True
                for key, value in filters.items():
                    if ticket.get(key) != value:
                        match = False
                        break
                if not match:
                    continue

            tickets.append(ticket)

    return tickets


def _update_dependency_graph(team_id: str, ticket_id: str, depends_on: List[str]):
    """Update blocks fields for dependency tickets."""
    for dep_id in depends_on:
        dep_ticket = load_ticket(team_id, dep_id)
        if dep_ticket and ticket_id not in dep_ticket["blocks"]:
            dep_ticket["blocks"].append(ticket_id)
            save_ticket(team_id, dep_id, dep_ticket)


def _notify_blocked_tickets(team_id: str, completed_ticket_id: str):
    """Check if any blocked tickets can now proceed."""
    all_tickets = list_tickets(team_id)

    for ticket in all_tickets:
        if completed_ticket_id in ticket["depends_on"]:
            # Check if all dependencies are satisfied
            all_done = True
            for dep_id in ticket["depends_on"]:
                dep_ticket = load_ticket(team_id, dep_id)
                if dep_ticket and dep_ticket["status"] != TicketStatus.DONE.label:
                    all_done = False
                    break

            if ticket["status"] == TicketStatus.BLOCKED.label and all_done:
                add_work_log_entry(
                    team_id,
                    ticket["ticket_id"],
                    f"Dependency {completed_ticket_id} completed - blocker removed"
                )


def detect_circular_dependencies(team_id: str) -> List[List[str]]:
    """Detect circular dependencies in ticket graph."""
    tickets = {t["ticket_id"]: t for t in list_tickets(team_id)}

    def dfs(ticket_id: str, visited: Set[str], path: List[str]) -> Optional[List[str]]:
        if ticket_id in path:
            cycle_start = path.index(ticket_id)
            return path[cycle_start:]

        if ticket_id in visited:
            return None

        visited.add(ticket_id)
        path.append(ticket_id)

        ticket = tickets.get(ticket_id)
        if ticket:
            for dep_id in ticket["depends_on"]:
                cycle = dfs(dep_id, visited, path[:])
                if cycle:
                    return cycle

        return None

    cycles = []
    visited = set()

    for ticket_id in tickets:
        if ticket_id not in visited:
            cycle = dfs(ticket_id, visited, [])
            if cycle:
                cycles.append(cycle)

    return cycles


def calculate_critical_path(team_id: str) -> Tuple[List[str], int]:
    """Calculate critical path through ticket dependencies."""
    tickets = {t["ticket_id"]: t for t in list_tickets(team_id)}
    depths = {}

    def get_depth(ticket_id: str) -> int:
        if ticket_id in depths:
            return depths[ticket_id]

        ticket = tickets.get(ticket_id)
        if not ticket or not ticket["depends_on"]:
            depths[ticket_id] = 1
            return 1

        max_dep_depth = max(get_depth(dep_id) for dep_id in ticket["depends_on"])
        depths[ticket_id] = max_dep_depth + 1
        return depths[ticket_id]

    for ticket_id in tickets:
        get_depth(ticket_id)

    if not depths:
        return [], 0

    max_depth = max(depths.values())
    critical_ticket = max(depths.items(), key=lambda x: x[1])[0]

    path = []
    current = critical_ticket

    while current:
        path.append(current)
        ticket = tickets.get(current)

        if not ticket or not ticket["depends_on"]:
            break

        max_dep = max(ticket["depends_on"], key=lambda d: depths.get(d, 0))
        current = max_dep

    path.reverse()
    return path, max_depth


# SCRATCHPAD FUNCTIONS

def create_scratchpad(team_id: str, agent_id: str):
    """Create scratchpad file for agent."""
    _ensure_dirs(team_id)
    scratchpad_path = _get_scratchpads_dir(team_id) / f"{agent_id}-scratchpad.md"

    if not scratchpad_path.exists():
        content = f"# Scratchpad: {agent_id}\n\n"
        content += f"**Created:** {_utc_now()}\n\n"
        content += "## Current Task\n\n"
        content += "## Progress\n\n"
        content += "## Key Findings\n\n"
        content += "## Questions for Client\n\n"
        content += "## Notes\n\n"
        scratchpad_path.write_text(content)


def append_to_scratchpad(team_id: str, agent_id: str, content: str):
    """Append content to agent scratchpad."""
    _ensure_dirs(team_id)
    scratchpad_path = _get_scratchpads_dir(team_id) / f"{agent_id}-scratchpad.md"

    if not scratchpad_path.exists():
        create_scratchpad(team_id, agent_id)

    timestamp = _utc_now()
    entry = f"\n\n---\n## Update: {timestamp}\n{content}\n"

    with open(scratchpad_path, 'a') as f:
        f.write(entry)


def read_scratchpad(team_id: str, agent_id: str, last_n_lines: Optional[int] = None) -> str:
    """Read agent scratchpad."""
    scratchpad_path = _get_scratchpads_dir(team_id) / f"{agent_id}-scratchpad.md"

    if not scratchpad_path.exists():
        return ""

    content = scratchpad_path.read_text()

    if last_n_lines:
        lines = content.split('\n')
        return '\n'.join(lines[-last_n_lines:])

    return content


def get_last_scratchpad_update(team_id: str, agent_id: str) -> Optional[str]:
    """Get timestamp of last scratchpad update."""
    scratchpad_path = _get_scratchpads_dir(team_id) / f"{agent_id}-scratchpad.md"

    if not scratchpad_path.exists():
        return None

    stat = scratchpad_path.stat()
    return datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()


# MARKDOWN CONVERSION

def _ticket_to_markdown(ticket: Dict) -> str:
    """Convert ticket data to markdown format."""
    status = TicketStatus[ticket["status"]]

    md = f"# {ticket['ticket_id']}: {ticket['title']}\n\n"
    md += f"**Status:** {status.display}\n"
    md += f"**Assigned:** {ticket['assigned_to'] or 'Unassigned'}\n"
    md += f"**Created:** {ticket['created_at']}\n"
    md += f"**Updated:** {ticket['updated_at']}\n"
    md += f"**Priority:** {ticket['priority']}\n"

    if ticket['depends_on']:
        md += f"**Depends On:** {', '.join(ticket['depends_on'])}\n"
    else:
        md += "**Depends On:** None\n"

    if ticket['blocks']:
        md += f"**Blocks:** {', '.join(ticket['blocks'])}\n"
    else:
        md += "**Blocks:** None\n"

    md += "\n---\n\n"
    md += "## Description\n"
    md += f"{ticket['description']}\n\n"

    md += "---\n\n"
    md += "## Work Log\n\n"
    if ticket['work_log']:
        for log in ticket['work_log']:
            md += f"### {log['timestamp']}\n"
            md += f"{log['entry']}\n\n"
    else:
        md += "*No work log entries yet*\n\n"

    md += "---\n\n"
    md += "## Findings\n\n"
    if ticket['findings']:
        for finding in ticket['findings']:
            md += f"- {finding}\n"
        md += "\n"
    else:
        md += "*No findings yet*\n\n"

    md += "---\n\n"
    md += "## Deliverables\n\n"
    if ticket['deliverables']:
        for deliverable in ticket['deliverables']:
            md += f"- {deliverable}\n"
        md += "\n"
    else:
        md += "*No deliverables yet*\n\n"

    return md


def _parse_ticket_markdown(content: str) -> Dict:
    """Parse ticket markdown into data dictionary."""
    lines = content.split('\n')

    ticket = {
        "title": "",
        "status": "TODO",
        "assigned_to": None,
        "created_at": "",
        "updated_at": "",
        "priority": "medium",
        "depends_on": [],
        "blocks": [],
        "description": "",
        "work_log": [],
        "findings": [],
        "deliverables": []
    }

    current_section = None
    current_log_entry = None

    for line in lines:
        if line.startswith("# "):
            parts = line[2:].split(":", 1)
            if len(parts) == 2:
                ticket["title"] = parts[1].strip()

        elif line.startswith("**Status:**"):
            status_text = line.split("**Status:**")[1].strip()
            for status in TicketStatus:
                if status.label in status_text:
                    ticket["status"] = status.label
                    break

        elif line.startswith("**Assigned:**"):
            assigned = line.split("**Assigned:**")[1].strip()
            ticket["assigned_to"] = assigned if assigned != "Unassigned" else None

        elif line.startswith("**Created:**"):
            ticket["created_at"] = line.split("**Created:**")[1].strip()

        elif line.startswith("**Updated:**"):
            ticket["updated_at"] = line.split("**Updated:**")[1].strip()

        elif line.startswith("**Priority:**"):
            ticket["priority"] = line.split("**Priority:**")[1].strip()

        elif line.startswith("**Depends On:**"):
            deps = line.split("**Depends On:**")[1].strip()
            if deps and deps != "None":
                ticket["depends_on"] = [d.strip() for d in deps.split(",")]

        elif line.startswith("**Blocks:**"):
            blocks = line.split("**Blocks:**")[1].strip()
            if blocks and blocks != "None":
                ticket["blocks"] = [b.strip() for b in blocks.split(",")]

        elif line.startswith("## Description"):
            current_section = "description"

        elif line.startswith("## Work Log"):
            current_section = "work_log"

        elif line.startswith("## Findings"):
            current_section = "findings"

        elif line.startswith("## Deliverables"):
            current_section = "deliverables"

        elif line.startswith("---"):
            continue

        elif current_section == "description" and line.strip() and not line.startswith("#"):
            ticket["description"] += line + "\n"

        elif current_section == "work_log":
            if line.startswith("### "):
                if current_log_entry:
                    ticket["work_log"].append(current_log_entry)
                timestamp = line[4:].strip()
                current_log_entry = {"timestamp": timestamp, "entry": ""}
            elif current_log_entry and line.strip() and not line.startswith("*"):
                current_log_entry["entry"] += line + "\n"

        elif current_section == "findings" and line.startswith("- "):
            ticket["findings"].append(line[2:].strip())

        elif current_section == "deliverables" and line.startswith("- "):
            ticket["deliverables"].append(line[2:].strip())

    if current_log_entry:
        ticket["work_log"].append(current_log_entry)

    ticket["description"] = ticket["description"].strip()
    if current_log_entry:
        current_log_entry["entry"] = current_log_entry["entry"].strip()

    return ticket


# COMPACTION DEFENSE: LAYER 2 & 4

def heartbeat_auto_checkpoint(team_id: str, agent_id: str, current_status: str):
    """
    Layer 2: Heartbeat Auto-Checkpoint (Automatic Safety Net)

    Automatically write checkpoint to scratchpad during heartbeat.
    This happens every 2 minutes and provides automatic safety net.

    Args:
        team_id: Team identifier
        agent_id: Agent ID
        current_status: What the agent is currently doing
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    ticket = get_agent_current_ticket(team_id, agent_id)
    ticket_id = ticket['ticket_id'] if ticket else "No active ticket"

    checkpoint = f"""
[HEARTBEAT] {ticket_id}
Status: {current_status}
"""

    append_to_scratchpad(team_id, agent_id, checkpoint)


def resurrect_agent(team_id: str, agent_id: str) -> str:
    """
    Layer 4: Agent Resurrection Protocol (Recovery)

    Resurrect an agent after context compaction or crash.
    Loads current state from tickets and scratchpads to rebuild context.

    Args:
        team_id: Team identifier
        agent_id: Agent ID to resurrect

    Returns:
        resurrection_prompt: Prompt to spawn agent with recovered context
    """
    print(f"🔄 Resurrecting agent {agent_id}...")

    # Load current ticket
    ticket = get_agent_current_ticket(team_id, agent_id)

    if not ticket:
        return f"""
# CONTEXT RESTORED

You are {agent_id}, continuing work after context reset.

⚠️ **No active ticket found.**

You may have completed your work, or your ticket was reassigned.

Check the team workqueue to see if there are new tasks for you.
If you completed your previous work, report to the orchestrator.
"""

    ticket_id = ticket['ticket_id']

    # Load recent scratchpad (last 50 lines only)
    scratchpad = read_scratchpad(team_id, agent_id, last_n_lines=50)

    # Extract dependencies from ticket
    depends_on = ticket.get('depends_on', [])

    # Load related tickets (dependencies)
    related = []
    for dep_id in depends_on:
        dep_ticket = load_ticket(team_id, dep_id)
        if dep_ticket:
            related.append(dep_ticket)

    # Get ticket markdown
    ticket_md = _ticket_to_markdown(ticket)

    # Format related tickets
    related_text = _format_related_tickets(related)

    # Construct resurrection prompt
    prompt = f"""
# CONTEXT RESTORED

You are {agent_id}, continuing work after context reset.

## Your Current Ticket

{ticket_md}

---

## Your Recent Notes (last 50 lines from scratchpad)

{scratchpad if scratchpad else '_No scratchpad notes yet._'}

---

## Related Work (Dependencies)

{related_text}

---

## Instructions

You don't need to remember everything from before.

**What to do now:**

1. **Read your ticket's work log** to see what you already did
2. **Read your scratchpad** for your latest thoughts
3. **Check related tickets** if you need context on dependencies
4. **Continue from where you left off**

If you need more context:
- Read the full ticket file
- Ask other agents for information
- Check team knowledge base

**Important:** Continue work on {ticket_id} now. Don't start over - build on what you already did.

Resume work.
"""

    print(f"✅ Context restored for {agent_id}")
    return prompt


def _format_related_tickets(tickets: List[Dict]) -> str:
    """Format related tickets for display in resurrection prompt."""
    if not tickets:
        return "_No related tickets._"

    formatted = []
    for ticket in tickets:
        status = TicketStatus[ticket['status']]
        formatted.append(
            f"- **{ticket['ticket_id']}**: {ticket['title']} - Status: {status.display}"
        )

    return '\n'.join(formatted)

"""
Delivery Head Dashboard & Awareness System for workflow-agentteams

Provides comprehensive real-time visibility into team health, agent activity,
blockers, and progress. This is the command center for managing persistent teams.

The Delivery Head (orchestrator) uses this dashboard to answer client questions
accurately: "what's blocking us?", "why is X delayed?", "who's working on Y?"

Features:
- Team health scoring (0-100) with risk detection
- Real-time agent status feed
- Detailed blocker analysis with suggested actions
- Progress visualization (ASCII art)
- Daily standup reports
- Velocity tracking and completion estimates
"""

import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from collections import defaultdict

# Import from parent directory
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from ticket_system import (
    load_ticket,
    list_tickets,
    get_blocked_tickets,
    get_agent_current_ticket,
    TicketStatus
)
from delivery_head import load_manifest, load_work_state


def _utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def _parse_timestamp(ts: str) -> datetime:
    """Parse ISO timestamp string to datetime."""
    return datetime.fromisoformat(ts.replace('Z', '+00:00'))


def _get_team_dir(team_id: str) -> Path:
    """Get team directory path."""
    return Path(f".wf-agentteams/teams/{team_id}")


def _get_scratchpads_dir(team_id: str) -> Path:
    """Get scratchpads directory for team."""
    return _get_team_dir(team_id) / "scratchpads"


# ====================
# HEALTH SCORING
# ====================

def calculate_health_score(
    progress: float,
    blocked_count: int,
    active_agents: int,
    total_agents: int,
    stale_scratchpads: int,
    in_progress_count: int
) -> float:
    """
    Calculate overall team health score (0-100).

    Factors:
    - Progress velocity (expected vs actual)
    - Blocker severity (count and age)
    - Agent productivity (active vs idle)
    - Context health (stale scratchpads indicate compaction risk)
    - Resource utilization

    Args:
        progress: Overall progress (0.0-1.0)
        blocked_count: Number of blocked tickets
        active_agents: Number of active agents
        total_agents: Total number of agents
        stale_scratchpads: Number of agents with stale scratchpads (20+ min)
        in_progress_count: Number of tickets in progress

    Returns:
        Health score (0-100)
    """
    score = 100.0

    # Penalty for blockers (each blocker -10 points, max -40)
    score -= min(blocked_count * 10, 40)

    # Penalty for stale scratchpads (context loss risk, -5 each, max -20)
    score -= min(stale_scratchpads * 5, 20)

    # Penalty for low agent count (under-resourced)
    if active_agents < 3:
        score -= 15

    # Penalty for idle agents (agents exist but no work)
    if total_agents > 0 and in_progress_count == 0:
        score -= 20

    # Penalty for too many concurrent tasks (overload)
    if active_agents > 0 and in_progress_count > active_agents * 2:
        score -= 10

    # Bonus for good progress
    if progress > 0.7:
        score += 10
    elif progress > 0.5:
        score += 5

    return max(0, min(100, score))


def get_team_health(team_id: str) -> Dict:
    """
    Aggregate team health metrics.

    Returns comprehensive health report:
    - Overall health score (0-100)
    - Active agents count
    - Progress percentage
    - Blockers count
    - Risk signals
    - Recent activity

    Args:
        team_id: Team identifier

    Returns:
        Health report dictionary
    """
    manifest = load_manifest(team_id)
    work_state = load_work_state(team_id)
    tickets = list_tickets(team_id)
    blocked = get_blocked_tickets(team_id)

    # Count active agents
    team_members = manifest.get('hierarchy', {}).get('team_members', [])
    active_agents = len([a for a in team_members if a.get('status') == 'active'])
    total_agents = len(team_members)

    # Count ticket statuses
    in_progress_count = len([t for t in tickets if t['status'] == TicketStatus.IN_PROGRESS.label])
    done_count = len([t for t in tickets if t['status'] == TicketStatus.DONE.label])

    # Check stale scratchpads
    stale_count = count_stale_scratchpads(team_id)

    # Calculate health score
    health_score = calculate_health_score(
        progress=work_state.get('overall_progress', 0.0),
        blocked_count=len(blocked),
        active_agents=active_agents,
        total_agents=total_agents,
        stale_scratchpads=stale_count,
        in_progress_count=in_progress_count
    )

    # Detect risk signals
    risks = detect_risks(team_id, tickets, blocked, manifest)

    # Recent activity
    activity = get_recent_activity_summary(team_id, last_n_hours=2)

    return {
        "health_score": round(health_score, 1),
        "status": manifest.get('status', 'unknown'),
        "progress": work_state.get('overall_progress', 0.0),
        "agents": {
            "active": active_agents,
            "total": total_agents,
            "idle": total_agents - active_agents
        },
        "tickets": {
            "total": len(tickets),
            "in_progress": in_progress_count,
            "blocked": len(blocked),
            "done": done_count,
            "todo": len([t for t in tickets if t['status'] == TicketStatus.TODO.label])
        },
        "risks": risks,
        "recent_activity": activity,
        "last_updated": _utc_now().isoformat()
    }


# ====================
# RISK DETECTION
# ====================

def detect_risks(team_id: str, tickets: List[Dict], blocked: List[Dict], manifest: Dict) -> List[Dict]:
    """
    Detect risk signals.

    Risk categories:
    - Blocker risks: tickets blocked for 24+ hours
    - Velocity risks: progress stalled
    - Context risks: multiple agents with stale scratchpads
    - Dependency risks: circular dependencies detected
    - Resource risks: too few agents for workload

    Args:
        team_id: Team identifier
        tickets: List of all tickets
        blocked: List of blocked tickets
        manifest: Team manifest

    Returns:
        List of risk dictionaries
    """
    risks = []

    # Blocker risks (old blockers)
    old_blockers = [b for b in blocked if is_old_blocker(b, hours=24)]
    if old_blockers:
        risks.append({
            "type": "blocker",
            "severity": "high",
            "message": f"{len(old_blockers)} ticket(s) blocked for 24+ hours",
            "tickets": [b['id'] for b in old_blockers],
            "action": "Investigate dependencies and consider reassignment"
        })

    # Medium-term blockers (12-24 hours)
    medium_blockers = [b for b in blocked if is_old_blocker(b, hours=12) and not is_old_blocker(b, hours=24)]
    if medium_blockers:
        risks.append({
            "type": "blocker",
            "severity": "medium",
            "message": f"{len(medium_blockers)} ticket(s) blocked for 12-24 hours",
            "tickets": [b['id'] for b in medium_blockers],
            "action": "Monitor closely, prepare contingency"
        })

    # Circular dependency risks
    circular = detect_circular_dependencies(team_id, tickets)
    if circular:
        risks.append({
            "type": "dependency",
            "severity": "high",
            "message": f"Circular dependencies detected in {len(circular)} cycle(s)",
            "cycles": circular,
            "action": "Break cycle by reassigning or reordering tasks"
        })

    # Context risks (stale scratchpads)
    stale_count = count_stale_scratchpads(team_id)
    if stale_count >= 3:
        risks.append({
            "type": "context",
            "severity": "high",
            "message": f"{stale_count} agents with stale scratchpads (compaction risk)",
            "action": "Check agents for crashes or hangs, consider restart"
        })
    elif stale_count >= 2:
        risks.append({
            "type": "context",
            "severity": "medium",
            "message": f"{stale_count} agents with stale scratchpads (compaction risk)",
            "action": "Monitor agent activity closely"
        })

    # Velocity risks
    work_state = load_work_state(team_id)
    if is_velocity_stalled(team_id, work_state):
        risks.append({
            "type": "velocity",
            "severity": "medium",
            "message": "Progress velocity below expected",
            "action": "Review work breakdown, consider adding resources"
        })

    # Resource risks
    team_members = manifest.get('hierarchy', {}).get('team_members', [])
    active_count = len([a for a in team_members if a.get('status') == 'active'])
    in_progress_count = len([t for t in tickets if t['status'] == TicketStatus.IN_PROGRESS.label])

    if in_progress_count > active_count * 2:
        risks.append({
            "type": "resource",
            "severity": "medium",
            "message": f"Too many in-progress tickets ({in_progress_count}) for active agents ({active_count})",
            "action": "Rebalance workload or spawn additional agents"
        })

    # Idle agent risk
    if active_count > 0 and in_progress_count == 0:
        risks.append({
            "type": "resource",
            "severity": "high",
            "message": f"{active_count} active agents but no work in progress",
            "action": "Assign tasks or suspend idle agents"
        })

    return risks


def is_old_blocker(ticket: Dict, hours: int = 24) -> bool:
    """Check if ticket has been blocked for N+ hours."""
    blocked_since = ticket.get('blocked_since')
    if not blocked_since:
        return False

    blocked_time = _parse_timestamp(blocked_since)
    duration = (_utc_now() - blocked_time).total_seconds() / 3600

    return duration >= hours


def detect_circular_dependencies(team_id: str, tickets: List[Dict]) -> List[List[str]]:
    """
    Detect circular dependencies in ticket dependency graph.

    Returns list of cycles, where each cycle is a list of ticket IDs.
    """
    # Build dependency graph
    graph = {}
    for ticket in tickets:
        ticket_id = ticket['id']
        depends_on = ticket.get('depends_on', [])
        graph[ticket_id] = depends_on

    # Find cycles using DFS
    cycles = []
    visited = set()
    rec_stack = set()

    def dfs(node: str, path: List[str]):
        visited.add(node)
        rec_stack.add(node)
        path.append(node)

        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                if dfs(neighbor, path.copy()):
                    return True
            elif neighbor in rec_stack:
                # Found cycle
                cycle_start = path.index(neighbor)
                cycle = path[cycle_start:] + [neighbor]
                cycles.append(cycle)
                return True

        rec_stack.remove(node)
        return False

    for ticket_id in graph:
        if ticket_id not in visited:
            dfs(ticket_id, [])

    return cycles


def count_stale_scratchpads(team_id: str, stale_threshold_minutes: int = 20) -> int:
    """
    Count agents with stale scratchpads (no updates for 20+ minutes).

    Args:
        team_id: Team identifier
        stale_threshold_minutes: Minutes without update to consider stale

    Returns:
        Count of stale scratchpads
    """
    scratchpads_dir = _get_scratchpads_dir(team_id)

    if not scratchpads_dir.exists():
        return 0

    stale_count = 0
    threshold = _utc_now() - timedelta(minutes=stale_threshold_minutes)

    for scratchpad_file in scratchpads_dir.glob("*.md"):
        try:
            mtime = datetime.fromtimestamp(scratchpad_file.stat().st_mtime, tz=timezone.utc)
            if mtime < threshold:
                stale_count += 1
        except (OSError, ValueError):
            continue

    return stale_count


def is_velocity_stalled(team_id: str, work_state: Dict) -> bool:
    """
    Check if velocity is below expected.

    Simple heuristic: If progress hasn't changed in last checkpoint update
    and there are active tickets, velocity is stalled.
    """
    # Check if we have historical progress data
    team_dir = _get_team_dir(team_id)
    history_file = team_dir / "progress-history.json"

    if not history_file.exists():
        return False

    try:
        with open(history_file) as f:
            history = json.load(f)

        if len(history) < 2:
            return False

        # Check last two progress points
        recent = history[-2:]
        progress_delta = recent[1]['progress'] - recent[0]['progress']
        time_delta = (_parse_timestamp(recent[1]['timestamp']) -
                     _parse_timestamp(recent[0]['timestamp'])).total_seconds() / 3600

        # Stalled if < 5% progress in 2+ hours
        if time_delta >= 2 and progress_delta < 0.05:
            return True

    except (json.JSONDecodeError, KeyError, IndexError):
        pass

    return False


# ====================
# AGENT STATUS FEED
# ====================

def get_agent_status_feed(team_id: str) -> List[Dict]:
    """
    Get real-time agent status feed.

    For each agent:
    - Current ticket
    - Last scratchpad update
    - Last heartbeat checkpoint
    - Status (active, idle, stale, blocked)

    Args:
        team_id: Team identifier

    Returns:
        List of agent status dictionaries
    """
    manifest = load_manifest(team_id)
    team_members = manifest.get('hierarchy', {}).get('team_members', [])

    agent_feed = []

    for agent in team_members:
        agent_id = agent.get('agent_id', '')

        # Get current work
        current_ticket = get_agent_current_ticket(team_id, agent_id)

        # Get last scratchpad update time
        last_scratchpad = get_last_scratchpad_update(team_id, agent_id)

        # Determine status
        status = determine_agent_status(
            agent=agent,
            current_ticket=current_ticket,
            last_scratchpad=last_scratchpad
        )

        agent_feed.append({
            "agent_id": agent_id,
            "role": agent.get('role', 'Unknown'),
            "status": status,
            "current_ticket": current_ticket['id'] if current_ticket else None,
            "ticket_status": current_ticket['status'] if current_ticket else None,
            "last_activity": last_scratchpad,
            "health": "healthy" if status == "active" else "warning" if status in ["stale", "idle"] else "critical"
        })

    return agent_feed


def get_last_scratchpad_update(team_id: str, agent_id: str) -> Optional[str]:
    """Get timestamp of last scratchpad update for agent."""
    scratchpad_path = _get_scratchpads_dir(team_id) / f"{agent_id}.md"

    if not scratchpad_path.exists():
        return None

    try:
        mtime = datetime.fromtimestamp(scratchpad_path.stat().st_mtime, tz=timezone.utc)
        return mtime.isoformat()
    except OSError:
        return None


def determine_agent_status(
    agent: Dict,
    current_ticket: Optional[Dict],
    last_scratchpad: Optional[str]
) -> str:
    """
    Determine agent status.

    Statuses:
    - active: working, recent updates
    - idle: no current ticket
    - stale: no updates for 20+ min
    - blocked: current ticket is blocked
    - suspended: manually suspended

    Args:
        agent: Agent manifest entry
        current_ticket: Current ticket assigned to agent
        last_scratchpad: ISO timestamp of last scratchpad update

    Returns:
        Status string
    """
    if agent.get('status') != 'active':
        return 'suspended'

    if not current_ticket:
        return 'idle'

    if current_ticket['status'] == TicketStatus.BLOCKED.label:
        return 'blocked'

    # Check staleness
    if last_scratchpad:
        last_update = _parse_timestamp(last_scratchpad)
        minutes_since_update = (_utc_now() - last_update).total_seconds() / 60

        if minutes_since_update > 20:
            return 'stale'

    return 'active'


def get_recent_activity_summary(team_id: str, last_n_hours: int = 2) -> Dict:
    """
    Get recent activity summary for last N hours.

    Returns:
        Dictionary with completed tickets, status changes, and key events
    """
    tickets = list_tickets(team_id)
    cutoff = _utc_now() - timedelta(hours=last_n_hours)

    recent_completed = []
    recent_started = []
    recent_blocked = []

    for ticket in tickets:
        updated_at = ticket.get('updated_at')
        if not updated_at:
            continue

        update_time = _parse_timestamp(updated_at)
        if update_time < cutoff:
            continue

        if ticket['status'] == TicketStatus.DONE.label:
            recent_completed.append(ticket['id'])
        elif ticket['status'] == TicketStatus.IN_PROGRESS.label:
            # Check if recently started
            created_at = ticket.get('created_at')
            if created_at:
                create_time = _parse_timestamp(created_at)
                if create_time >= cutoff:
                    recent_started.append(ticket['id'])
        elif ticket['status'] == TicketStatus.BLOCKED.label:
            blocked_since = ticket.get('blocked_since')
            if blocked_since:
                blocked_time = _parse_timestamp(blocked_since)
                if blocked_time >= cutoff:
                    recent_blocked.append(ticket['id'])

    return {
        "period_hours": last_n_hours,
        "completed": recent_completed,
        "started": recent_started,
        "blocked": recent_blocked,
        "completion_rate": len(recent_completed) / last_n_hours if last_n_hours > 0 else 0
    }


# ====================
# BLOCKER REPORT
# ====================

def get_blocker_report(team_id: str) -> List[Dict]:
    """
    Detailed blocker report.

    For each blocker:
    - Ticket ID and title
    - Blocked since (duration)
    - Blocking reason
    - Dependency chain
    - Assigned agent
    - Suggested action

    Args:
        team_id: Team identifier

    Returns:
        List of blocker report entries, sorted by duration (oldest first)
    """
    blocked = get_blocked_tickets(team_id)

    report = []

    for ticket in blocked:
        blocked_duration = calculate_blocked_duration(ticket)

        # Analyze dependency chain
        dependency_chain = trace_dependency_chain(team_id, ticket.get('depends_on', []))

        # Suggest action
        suggested_action = suggest_unblock_action(ticket, dependency_chain)

        report.append({
            "ticket_id": ticket['id'],
            "title": ticket.get('title', 'Untitled'),
            "blocked_since": ticket.get('blocked_since'),
            "duration_hours": round(blocked_duration, 1),
            "depends_on": ticket.get('depends_on', []),
            "dependency_chain": dependency_chain,
            "assigned_to": ticket.get('assigned_to'),
            "suggested_action": suggested_action,
            "severity": "critical" if blocked_duration > 48 else "high" if blocked_duration > 24 else "medium"
        })

    # Sort by duration (oldest first)
    report.sort(key=lambda x: x['duration_hours'], reverse=True)

    return report


def calculate_blocked_duration(ticket: Dict) -> float:
    """Calculate how long ticket has been blocked (in hours)."""
    blocked_since = ticket.get('blocked_since')
    if not blocked_since:
        return 0.0

    blocked_time = _parse_timestamp(blocked_since)
    duration = (_utc_now() - blocked_time).total_seconds() / 3600

    return duration


def trace_dependency_chain(team_id: str, depends_on: List[str], visited: Optional[Set[str]] = None) -> List[Dict]:
    """
    Trace full dependency chain for blocked ticket.

    Returns list of dependency info with status.
    """
    if visited is None:
        visited = set()

    chain = []

    for dep_id in depends_on:
        if dep_id in visited:
            # Circular dependency
            chain.append({
                "ticket_id": dep_id,
                "status": "CIRCULAR",
                "dependencies": []
            })
            continue

        visited.add(dep_id)
        dep_ticket = load_ticket(team_id, dep_id)

        if not dep_ticket:
            chain.append({
                "ticket_id": dep_id,
                "status": "NOT_FOUND",
                "dependencies": []
            })
            continue

        # Recursively trace
        sub_chain = trace_dependency_chain(team_id, dep_ticket.get('depends_on', []), visited.copy())

        chain.append({
            "ticket_id": dep_id,
            "status": dep_ticket['status'],
            "title": dep_ticket.get('title', 'Untitled'),
            "assigned_to": dep_ticket.get('assigned_to'),
            "dependencies": sub_chain
        })

    return chain


def suggest_unblock_action(ticket: Dict, dependency_chain: List[Dict]) -> str:
    """
    Suggest action to unblock ticket.

    Analyzes dependency chain and suggests concrete action.
    """
    if not dependency_chain:
        return "No dependencies - reassign or break down ticket"

    # Check for circular dependencies
    circular = any(dep['status'] == 'CIRCULAR' for dep in dependency_chain)
    if circular:
        return "Break circular dependency by reordering or splitting tasks"

    # Check for missing dependencies
    not_found = [dep for dep in dependency_chain if dep['status'] == 'NOT_FOUND']
    if not_found:
        return f"Fix missing dependencies: {', '.join(d['ticket_id'] for d in not_found)}"

    # Check for blocked dependencies
    blocked_deps = [dep for dep in dependency_chain if dep['status'] == TicketStatus.BLOCKED.label]
    if blocked_deps:
        return f"Resolve blocked dependencies first: {', '.join(d['ticket_id'] for d in blocked_deps)}"

    # Check for in-progress dependencies
    in_progress = [dep for dep in dependency_chain if dep['status'] == TicketStatus.IN_PROGRESS.label]
    if in_progress:
        agents = ', '.join(set(d.get('assigned_to', 'unassigned') for d in in_progress))
        return f"Wait for in-progress dependencies or assist agents: {agents}"

    # Check for TODO dependencies
    todo = [dep for dep in dependency_chain if dep['status'] == TicketStatus.TODO.label]
    if todo:
        return f"Start TODO dependencies first: {', '.join(d['ticket_id'] for d in todo)}"

    return "All dependencies completed - unblock ticket manually"


# ====================
# PROGRESS DASHBOARD
# ====================

def get_progress_dashboard(team_id: str) -> Dict:
    """
    Visual progress dashboard.

    Returns:
    - Overall progress bar
    - Per-phase progress
    - Ticket completion funnel
    - Velocity trend
    - Estimated completion

    Args:
        team_id: Team identifier

    Returns:
        Dashboard data dictionary
    """
    work_state = load_work_state(team_id)
    tickets = list_tickets(team_id)

    # Overall progress bar
    progress = work_state.get('overall_progress', 0.0)
    progress_bar = render_progress_bar(progress)

    # Ticket funnel
    funnel = {
        "TODO": len([t for t in tickets if t['status'] == TicketStatus.TODO.label]),
        "IN_PROGRESS": len([t for t in tickets if t['status'] == TicketStatus.IN_PROGRESS.label]),
        "REVIEW": len([t for t in tickets if t['status'] == TicketStatus.REVIEW.label]),
        "BLOCKED": len([t for t in tickets if t['status'] == TicketStatus.BLOCKED.label]),
        "DONE": len([t for t in tickets if t['status'] == TicketStatus.DONE.label])
    }

    # Velocity (tickets completed per day)
    velocity = calculate_velocity(team_id)

    # Estimated completion
    remaining_tickets = funnel['TODO'] + funnel['IN_PROGRESS'] + funnel['REVIEW']
    estimated_days = remaining_tickets / velocity if velocity > 0 else None

    return {
        "overall_progress": progress,
        "progress_bar": progress_bar,
        "phase": work_state.get('phase', 'Unknown'),
        "ticket_funnel": funnel,
        "velocity": round(velocity, 2),
        "estimated_completion_days": round(estimated_days, 1) if estimated_days else None
    }


def render_progress_bar(progress: float, width: int = 40) -> str:
    """
    Render ASCII progress bar.

    Example: [████████████░░░░░░░░░░░░░░░░] 35%
    """
    filled = int(progress * width)
    empty = width - filled

    bar = '█' * filled + '░' * empty
    percentage = int(progress * 100)

    return f"[{bar}] {percentage}%"


def calculate_velocity(team_id: str, lookback_days: int = 7) -> float:
    """
    Calculate tickets completed per day over lookback period.

    Args:
        team_id: Team identifier
        lookback_days: Number of days to look back

    Returns:
        Tickets per day velocity
    """
    tickets = list_tickets(team_id)
    cutoff = _utc_now() - timedelta(days=lookback_days)

    completed_in_period = 0

    for ticket in tickets:
        if ticket['status'] != TicketStatus.DONE.label:
            continue

        # Check when it was completed (use updated_at as proxy)
        updated_at = ticket.get('updated_at')
        if not updated_at:
            continue

        update_time = _parse_timestamp(updated_at)
        if update_time >= cutoff:
            completed_in_period += 1

    return completed_in_period / lookback_days if lookback_days > 0 else 0


def get_completed_tickets_since(team_id: str, hours: int = 24) -> List[Dict]:
    """Get tickets completed in last N hours."""
    tickets = list_tickets(team_id)
    cutoff = _utc_now() - timedelta(hours=hours)

    completed = []

    for ticket in tickets:
        if ticket['status'] != TicketStatus.DONE.label:
            continue

        updated_at = ticket.get('updated_at')
        if not updated_at:
            continue

        update_time = _parse_timestamp(updated_at)
        if update_time >= cutoff:
            completed.append(ticket)

    return completed


# ====================
# DAILY STANDUP REPORT
# ====================

def generate_daily_standup_report(team_id: str) -> str:
    """
    Generate daily standup-style report.

    Sections:
    - Yesterday: What was completed
    - Today: What's in progress
    - Blockers: Current blockers
    - Risks: Emerging risks

    Args:
        team_id: Team identifier

    Returns:
        Formatted markdown report
    """
    manifest = load_manifest(team_id)
    health = get_team_health(team_id)

    # Get completed tickets in last 24 hours
    yesterday = get_completed_tickets_since(team_id, hours=24)

    # Get in-progress tickets
    today = list_tickets(team_id, filters={"status": TicketStatus.IN_PROGRESS.label})

    # Get blockers
    blockers = get_blocker_report(team_id)

    # Get risks
    risks = health['risks']

    # Get velocity and progress
    dashboard = get_progress_dashboard(team_id)

    report = f"""# Daily Standup Report - {_utc_now().strftime('%Y-%m-%d')}

**Team:** {manifest.get('project_name', 'Unknown')}
**Health Score:** {health['health_score']}/100
**Progress:** {dashboard['progress_bar']}

## ✅ Completed (Last 24h)
{format_ticket_list(yesterday) if yesterday else "_No tickets completed_"}

## 🔨 In Progress
{format_ticket_list(today) if today else "_No tickets in progress_"}

## 🚫 Blockers ({len(blockers)})
{format_blocker_list(blockers) if blockers else "_No blockers_"}

## ⚠️ Risks ({len(risks)})
{format_risk_list(risks) if risks else "_No risks detected_"}

## 📊 Metrics
- **Velocity:** {dashboard['velocity']:.1f} tickets/day
- **Health:** {health['health_score']}/100
- **Active Agents:** {health['agents']['active']}/{health['agents']['total']}
- **Est. Completion:** {dashboard['estimated_completion_days']:.1f} days ({f"{dashboard['estimated_completion_days']:.1f}" if dashboard['estimated_completion_days'] else "N/A"})

## 🎯 Focus Areas
{generate_focus_areas(health, blockers, risks)}
"""

    return report


def format_ticket_list(tickets: List[Dict]) -> str:
    """Format ticket list for report."""
    lines = []
    for ticket in tickets[:10]:  # Limit to 10
        assigned = ticket.get('assigned_to', 'unassigned')
        title = ticket.get('title', 'Untitled')
        lines.append(f"- **{ticket['id']}**: {title} (_@{assigned}_)")

    if len(tickets) > 10:
        lines.append(f"- _... and {len(tickets) - 10} more_")

    return '\n'.join(lines) if lines else "_None_"


def format_blocker_list(blockers: List[Dict]) -> str:
    """Format blocker list for report."""
    lines = []
    for blocker in blockers:
        duration = blocker['duration_hours']
        severity_emoji = "🔴" if blocker['severity'] == 'critical' else "🟠" if blocker['severity'] == 'high' else "🟡"
        lines.append(
            f"{severity_emoji} **{blocker['ticket_id']}**: {blocker['title']} "
            f"(_blocked {duration:.1f}h, assigned to @{blocker['assigned_to']}_)\n"
            f"  → Action: {blocker['suggested_action']}"
        )

    return '\n\n'.join(lines) if lines else "_No blockers_"


def format_risk_list(risks: List[Dict]) -> str:
    """Format risk list for report."""
    lines = []
    for risk in risks:
        severity_emoji = "🔴" if risk['severity'] == 'high' else "🟠" if risk['severity'] == 'medium' else "🟡"
        lines.append(
            f"{severity_emoji} **{risk['type'].upper()}**: {risk['message']}\n"
            f"  → Action: {risk.get('action', 'None')}"
        )

    return '\n\n'.join(lines) if lines else "_No risks detected_"


def generate_focus_areas(health: Dict, blockers: List[Dict], risks: List[Dict]) -> str:
    """Generate focus areas based on health, blockers, and risks."""
    focus = []

    # Critical blockers
    critical_blockers = [b for b in blockers if b['severity'] == 'critical']
    if critical_blockers:
        focus.append(f"1. **Resolve critical blockers**: {len(critical_blockers)} tickets blocked 48+ hours")

    # High-severity risks
    high_risks = [r for r in risks if r['severity'] == 'high']
    if high_risks:
        for risk in high_risks[:2]:  # Top 2
            focus.append(f"1. **{risk['type'].title()}**: {risk['message']}")

    # Low health score
    if health['health_score'] < 60:
        focus.append("1. **Improve team health**: Score below 60, investigate root causes")

    # Idle agents
    if health['agents']['idle'] > 0:
        focus.append(f"1. **Utilize idle agents**: {health['agents']['idle']} agent(s) not assigned work")

    return '\n'.join(focus) if focus else "_Team is on track_"


# ====================
# COMMAND INTERFACE
# ====================

def dashboard_command(team_id: str) -> str:
    """
    Full dashboard view.

    Combines all dashboard components into comprehensive view.
    """
    health = get_team_health(team_id)
    progress = get_progress_dashboard(team_id)
    agents = get_agent_status_feed(team_id)
    blockers = get_blocker_report(team_id)

    output = f"""# Team Dashboard: {team_id}

## 🏥 Health Score: {health['health_score']}/100

**Status:** {health['status'].upper()}
**Progress:** {progress['progress_bar']}
**Phase:** {progress['phase']}

## 📊 Metrics

**Tickets:**
- Total: {health['tickets']['total']}
- In Progress: {health['tickets']['in_progress']}
- Blocked: {health['tickets']['blocked']}
- Done: {health['tickets']['done']}
- TODO: {health['tickets']['todo']}

**Agents:**
- Active: {health['agents']['active']}
- Idle: {health['agents']['idle']}
- Total: {health['agents']['total']}

**Velocity:**
- Current: {progress['velocity']:.2f} tickets/day
- Est. Completion: {progress['estimated_completion_days']:.1f} days ({f"{progress['estimated_completion_days']:.1f}" if progress['estimated_completion_days'] else "N/A"})

## 👥 Agent Status

{format_agent_feed(agents)}

## 🚫 Blockers ({len(blockers)})

{format_blocker_list(blockers) if blockers else "_No blockers_"}

## ⚠️ Risks ({len(health['risks'])})

{format_risk_list(health['risks']) if health['risks'] else "_No risks detected_"}

## 📈 Recent Activity (Last 2h)

- Completed: {len(health['recent_activity']['completed'])} tickets
- Started: {len(health['recent_activity']['started'])} tickets
- Blocked: {len(health['recent_activity']['blocked'])} tickets
- Completion Rate: {health['recent_activity']['completion_rate']:.2f} tickets/hour

---
_Last updated: {health['last_updated']}_
"""

    return output


def format_agent_feed(agents: List[Dict]) -> str:
    """Format agent status feed."""
    lines = []

    for agent in agents:
        status_emoji = {
            "active": "🟢",
            "idle": "⚪",
            "stale": "🟡",
            "blocked": "🔴",
            "suspended": "⚫"
        }.get(agent['status'], "❓")

        ticket_info = f"on {agent['current_ticket']}" if agent['current_ticket'] else "no ticket"

        lines.append(
            f"{status_emoji} **{agent['agent_id']}** ({agent['role']}): "
            f"{agent['status'].upper()} - {ticket_info}"
        )

    return '\n'.join(lines) if lines else "_No agents_"


def health_command(team_id: str) -> str:
    """Team health summary."""
    health = get_team_health(team_id)

    return f"""# Team Health: {team_id}

**Score:** {health['health_score']}/100
**Status:** {health['status'].upper()}
**Progress:** {int(health['progress'] * 100)}%

**Agents:** {health['agents']['active']} active / {health['agents']['total']} total
**Tickets:** {health['tickets']['in_progress']} in progress, {health['tickets']['blocked']} blocked, {health['tickets']['done']} done

**Risks:** {len(health['risks'])}
{format_risk_list(health['risks']) if health['risks'] else "_No risks detected_"}
"""


def blockers_command(team_id: str) -> str:
    """Detailed blocker report."""
    blockers = get_blocker_report(team_id)

    return f"""# Blocker Report: {team_id}

**Total Blockers:** {len(blockers)}

{format_blocker_list(blockers) if blockers else "_No blockers - all clear!_"}
"""


def agents_command(team_id: str) -> str:
    """Agent status feed."""
    agents = get_agent_status_feed(team_id)

    return f"""# Agent Status: {team_id}

{format_agent_feed(agents)}
"""


def standup_command(team_id: str) -> str:
    """Daily standup report."""
    return generate_daily_standup_report(team_id)


def risks_command(team_id: str) -> str:
    """Risk signals."""
    health = get_team_health(team_id)

    return f"""# Risk Report: {team_id}

**Detected Risks:** {len(health['risks'])}

{format_risk_list(health['risks']) if health['risks'] else "_No risks detected - all clear!_"}
"""

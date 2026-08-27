"""
Knowledge Base System for workflow-agentteams

Persistent repository where teams record architectural decisions, learned patterns,
gotchas, and best practices. Knowledge survives team dissolution and seeds future
teams working in the same codebase.

Wikipedia-style knowledge graph for codebase insights.
"""

import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from enum import Enum


class EntryType(Enum):
    """Knowledge base entry types."""
    ARCHITECTURAL_DECISION = "architectural_decision"
    PATTERN = "pattern"
    GOTCHA = "gotcha"
    BEST_PRACTICE = "best_practice"
    REFACTORING = "refactoring"


# Base directory for knowledge base
KB_BASE_DIR = ".wf-agentteams/knowledge-base"
KB_INDEX_FILE = f"{KB_BASE_DIR}/index.json"
KB_LOG_FILE = f"{KB_BASE_DIR}/activity.log"


def utc_now() -> str:
    """Return current UTC timestamp in ISO 8601 format with timezone."""
    return datetime.now(timezone.utc).isoformat()


def generate_entry_id(entry_type: str) -> str:
    """Generate unique entry ID based on type and timestamp with microseconds."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    type_prefix = entry_type.upper().replace("_", "-")
    # Use full timestamp including microseconds for uniqueness
    return f"KB-{type_prefix}-{timestamp}"


def ensure_kb_directory():
    """Ensure knowledge base directory structure exists."""
    os.makedirs(KB_BASE_DIR, exist_ok=True)

    # Initialize index if doesn't exist
    if not os.path.exists(KB_INDEX_FILE):
        save_json(KB_INDEX_FILE, {})

    # Initialize activity log
    if not os.path.exists(KB_LOG_FILE):
        Path(KB_LOG_FILE).touch()


def save_json(filepath: str, data: dict):
    """Save JSON data to file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def load_json(filepath: str) -> dict:
    """Load JSON data from file."""
    if not os.path.exists(filepath):
        return {}
    with open(filepath, 'r') as f:
        return json.load(f)


def log_activity(message: str):
    """Log activity to activity log."""
    ensure_kb_directory()
    timestamp = utc_now()
    with open(KB_LOG_FILE, 'a') as f:
        f.write(f"[{timestamp}] {message}\n")


def format_entry_as_markdown(entry: dict) -> str:
    """
    Format entry as markdown with frontmatter.

    Format:
    ---
    entry_id: KB-PATTERN-001
    type: pattern
    tags: [redis, connection-pooling]
    related_files: [src/db/redis.py]
    created: 2026-08-27T10:30:00Z
    validated: true
    upvotes: 5
    ---

    # Title

    ## Content
    [the content]
    """
    frontmatter = f"""---
entry_id: {entry['entry_id']}
type: {entry['type']}
tags: {json.dumps(entry['tags'])}
related_files: {json.dumps(entry['related_files'])}
created: {entry['created_at']}
created_by: {entry['created_by']}
validated: {str(entry['validated']).lower()}
upvotes: {entry['upvotes']}
version: {entry['version']}
---

# {entry['title']}

{entry['content']}
"""

    # Add upvote history if available
    if 'upvoted_by' in entry and entry['upvoted_by']:
        frontmatter += f"\n\n## Validation History\n"
        frontmatter += f"Upvoted by: {', '.join(entry['upvoted_by'])}\n"

    return frontmatter


def create_knowledge_entry(
    team_id: str,
    entry_type: str,
    title: str,
    content: str,
    tags: Optional[List[str]] = None,
    related_files: Optional[List[str]] = None
) -> str:
    """
    Create knowledge base entry.

    Entry types:
    - architectural_decision: Major design choices and rationale
    - pattern: Reusable solution patterns
    - gotcha: Traps, pitfalls, sharp edges
    - best_practice: Team standards and conventions
    - refactoring: Technical debt and improvement opportunities

    Returns: entry_id
    """
    ensure_kb_directory()

    # Validate entry type
    try:
        EntryType(entry_type)
    except ValueError:
        raise ValueError(f"Invalid entry type: {entry_type}. Must be one of: {[e.value for e in EntryType]}")

    # Generate unique ID
    entry_id = generate_entry_id(entry_type)

    # Create entry
    entry = {
        "entry_id": entry_id,
        "type": entry_type,
        "title": title,
        "content": content,
        "tags": tags or [],
        "related_files": related_files or [],
        "created_at": utc_now(),
        "created_by": team_id,
        "version": 1,
        "upvotes": 0,
        "validated": False,
        "upvoted_by": []
    }

    # Save to knowledge base
    kb_path = f"{KB_BASE_DIR}/{entry_id}.json"
    save_json(kb_path, entry)

    # Update index
    update_knowledge_index(entry)

    # Create markdown version for readability
    md_path = f"{KB_BASE_DIR}/{entry_id}.md"
    with open(md_path, 'w') as f:
        f.write(format_entry_as_markdown(entry))

    # Log creation
    log_activity(f"Created {entry_id}: {title} by {team_id}")

    return entry_id


def update_knowledge_index(entry: dict):
    """Update searchable index with entry metadata."""
    index = load_json(KB_INDEX_FILE)

    # Extract summary (first 200 chars of content)
    summary = entry['content'][:200].strip()
    if len(entry['content']) > 200:
        summary += "..."

    index[entry['entry_id']] = {
        "type": entry['type'],
        "title": entry['title'],
        "summary": summary,
        "tags": entry['tags'],
        "related_files": entry['related_files'],
        "created_at": entry['created_at'],
        "created_by": entry['created_by'],
        "upvotes": entry['upvotes'],
        "validated": entry['validated']
    }

    save_json(KB_INDEX_FILE, index)


def load_knowledge_index() -> dict:
    """Load knowledge base index."""
    ensure_kb_directory()
    return load_json(KB_INDEX_FILE)


def load_knowledge_entry(entry_id: str) -> dict:
    """Load full knowledge entry."""
    kb_path = f"{KB_BASE_DIR}/{entry_id}.json"
    if not os.path.exists(kb_path):
        raise FileNotFoundError(f"Knowledge entry not found: {entry_id}")
    return load_json(kb_path)


def save_knowledge_entry(entry_id: str, entry: dict):
    """Save updated knowledge entry."""
    kb_path = f"{KB_BASE_DIR}/{entry_id}.json"
    save_json(kb_path, entry)

    # Update markdown version
    md_path = f"{KB_BASE_DIR}/{entry_id}.md"
    with open(md_path, 'w') as f:
        f.write(format_entry_as_markdown(entry))

    # Update index
    update_knowledge_index(entry)


def calculate_relevance(entry: dict, query: Optional[str], tags: Optional[List[str]]) -> float:
    """
    Calculate relevance score for search results.

    Scoring:
    - Text match in title: 10 points
    - Text match in content: 5 points
    - Tag match: 3 points per tag
    - Upvotes: 1 point per upvote
    - Validated: 5 bonus points
    """
    score = 0.0

    # Text matching
    if query:
        query_lower = query.lower()
        if query_lower in entry['title'].lower():
            score += 10
        if query_lower in entry['content'].lower():
            score += 5

    # Tag matching
    if tags:
        for tag in tags:
            if tag.lower() in [t.lower() for t in entry['tags']]:
                score += 3

    # Quality signals
    score += entry['upvotes']
    if entry['validated']:
        score += 5

    return score


def search_knowledge_base(
    query: Optional[str] = None,
    entry_type: Optional[str] = None,
    tags: Optional[List[str]] = None,
    min_upvotes: int = 0
) -> List[dict]:
    """
    Search knowledge base.

    Search by:
    - Text query (title + content)
    - Entry type filter
    - Tags
    - Minimum upvotes (quality filter)

    Returns: ranked results
    """
    index = load_knowledge_index()
    results = []

    for entry_id, entry_meta in index.items():
        # Apply filters
        if entry_type and entry_meta['type'] != entry_type:
            continue

        if tags and not any(tag.lower() in [t.lower() for t in entry_meta['tags']] for tag in tags):
            continue

        if entry_meta['upvotes'] < min_upvotes:
            continue

        # Text search (simple substring for now)
        if query:
            query_lower = query.lower()
            text = entry_meta['title'] + " " + entry_meta.get('summary', '')
            if query_lower not in text.lower():
                continue

        # Load full entry for relevance calculation
        try:
            entry = load_knowledge_entry(entry_id)
            relevance = calculate_relevance(entry, query, tags)

            results.append({
                "entry_id": entry_id,
                "entry": entry,
                "relevance": relevance
            })
        except FileNotFoundError:
            # Entry in index but file missing - skip
            continue

    # Sort by relevance (upvotes + text match)
    results.sort(key=lambda x: x['relevance'], reverse=True)

    return [r['entry'] for r in results]


def search_by_related_file(filepath: str) -> List[dict]:
    """Search entries related to specific file."""
    index = load_knowledge_index()
    results = []

    for entry_id, entry_meta in index.items():
        # Check if filepath matches any related files
        for related_file in entry_meta['related_files']:
            if filepath in related_file or related_file in filepath:
                try:
                    entry = load_knowledge_entry(entry_id)
                    results.append(entry)
                    break
                except FileNotFoundError:
                    continue

    return results


def deduplicate_entries(entries: List[dict]) -> List[dict]:
    """Remove duplicate entries from list."""
    seen = set()
    unique = []

    for entry in entries:
        entry_id = entry['entry_id']
        if entry_id not in seen:
            seen.add(entry_id)
            unique.append(entry)

    return unique


def rank_by_relevance(entries: List[dict], project_context: dict) -> List[dict]:
    """
    Rank entries by relevance to project context.

    Considers:
    - File path overlap
    - Tag relevance
    - Upvotes
    - Validation status
    """
    scored = []

    project_files = project_context.get('scope', {}).get('files', [])
    project_type = project_context.get('project_type', '').lower()

    for entry in entries:
        score = entry['upvotes']

        if entry['validated']:
            score += 5

        # File overlap
        for related_file in entry['related_files']:
            if any(related_file in pf or pf in related_file for pf in project_files):
                score += 3

        # Type relevance
        if project_type and project_type in entry['title'].lower():
            score += 2

        scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)

    return [entry for score, entry in scored]


def format_entries_by_type(entries: List[dict], entry_type: str) -> str:
    """Format entries of specific type for display."""
    filtered = [e for e in entries if e['type'] == entry_type]

    if not filtered:
        return "_No entries of this type_\n"

    output = ""
    for entry in filtered:
        upvote_indicator = "✓" if entry['validated'] else f"({entry['upvotes']} upvotes)"
        output += f"- **[{entry['entry_id']}]({entry['entry_id']}.md)**: {entry['title']} {upvote_indicator}\n"
        # Add brief summary
        summary = entry['content'][:100].strip()
        if len(entry['content']) > 100:
            summary += "..."
        output += f"  _{summary}_\n\n"

    return output


def seed_new_team_with_knowledge(team_id: str, project_context: dict) -> str:
    """
    Seed new team with relevant knowledge.

    When creating new team, search knowledge base for:
    - Related files (same directory/module)
    - Similar project type
    - Common tags

    Write KB-SEED.md in team directory with curated knowledge.
    """
    ensure_kb_directory()

    # Extract project characteristics
    project_files = project_context.get('scope', {}).get('files', [])
    project_type = project_context.get('project_type', '')
    project_tags = project_context.get('tags', [])

    # Search for relevant knowledge
    relevant_entries = []

    # Search by related files
    for filepath in project_files[:10]:  # Limit to first 10 files
        entries = search_by_related_file(filepath)
        relevant_entries.extend(entries)

    # Search by project type
    if project_type:
        entries = search_knowledge_base(query=project_type)
        relevant_entries.extend(entries)

    # Search by tags
    if project_tags:
        entries = search_knowledge_base(tags=project_tags)
        relevant_entries.extend(entries)

    # Deduplicate and rank
    relevant_entries = deduplicate_entries(relevant_entries)
    relevant_entries = rank_by_relevance(relevant_entries, project_context)

    # Limit to top 20 most relevant
    relevant_entries = relevant_entries[:20]

    # Generate seed document
    seed_content = f"""# Knowledge Base Seed
**Team**: {team_id}
**Generated**: {utc_now()}
**Total Relevant Entries**: {len(relevant_entries)}

This document contains relevant knowledge from previous teams working in this codebase.

## Architectural Decisions
{format_entries_by_type(relevant_entries, 'architectural_decision')}

## Patterns
{format_entries_by_type(relevant_entries, 'pattern')}

## Gotchas (Watch Out!)
{format_entries_by_type(relevant_entries, 'gotcha')}

## Best Practices
{format_entries_by_type(relevant_entries, 'best_practice')}

## Refactoring Opportunities
{format_entries_by_type(relevant_entries, 'refactoring')}

---
*Full knowledge base: {KB_BASE_DIR}/*
*Search: `kb search "<query>"`*
*Contribute: `kb add --type=<type> --title="<title>"`*
"""

    # Save seed document
    team_dir = f".wf-agentteams/teams/{team_id}"
    os.makedirs(team_dir, exist_ok=True)
    seed_path = f"{team_dir}/KB-SEED.md"
    with open(seed_path, 'w') as f:
        f.write(seed_content)

    log_activity(f"Seeded team {team_id} with {len(relevant_entries)} knowledge entries")

    return seed_path


def agent_contribute_knowledge(
    team_id: str,
    agent_id: str,
    contribution: dict
) -> str:
    """
    Agent contributes knowledge during work.

    Agents call this when they discover:
    - Why something had to be done a certain way
    - A trap they fell into
    - A pattern that worked well
    - A decision with non-obvious rationale

    contribution format:
    {
        "type": "gotcha",
        "title": "Clear title",
        "content": "Detailed explanation",
        "tags": ["tag1", "tag2"],
        "related_files": ["path/to/file.py"]
    }
    """
    # Parse contribution
    entry_type = contribution['type']
    title = contribution['title']
    content = contribution['content']
    tags = contribution.get('tags', [])
    related_files = contribution.get('related_files', [])

    # Create entry
    entry_id = create_knowledge_entry(
        team_id=team_id,
        entry_type=entry_type,
        title=title,
        content=content,
        tags=tags,
        related_files=related_files
    )

    # Log contribution
    log_knowledge_contribution(team_id, agent_id, entry_id)

    # Add to agent's scratchpad if ticket system available
    try:
        from ticket_system import append_to_scratchpad
        append_to_scratchpad(
            team_id=team_id,
            agent_id=agent_id,
            content=f"Contributed knowledge: {entry_id} - {title}"
        )
    except ImportError:
        # Ticket system not available, skip scratchpad update
        pass

    return entry_id


def log_knowledge_contribution(team_id: str, agent_id: str, entry_id: str):
    """Log contribution event."""
    log_activity(f"Agent {agent_id} (team {team_id}) contributed {entry_id}")


def upvote_knowledge(entry_id: str, team_id: str, reason: Optional[str] = None) -> dict:
    """
    Upvote knowledge entry (validation).

    Teams upvote entries when they:
    - Use the knowledge successfully
    - Verify the pattern works
    - Confirm the gotcha is real

    High upvotes = trusted knowledge
    Auto-validates at 3+ upvotes
    """
    entry = load_knowledge_entry(entry_id)

    # Check if team already upvoted
    upvoted_by = entry.get('upvoted_by', [])
    if team_id in upvoted_by:
        return {
            "success": False,
            "message": f"Team {team_id} already upvoted {entry_id}",
            "entry": entry
        }

    # Add upvote
    entry['upvotes'] += 1
    entry['last_upvoted'] = utc_now()
    entry['upvoted_by'] = upvoted_by + [team_id]

    # Auto-validate at 3+ upvotes
    if entry['upvotes'] >= 3 and not entry['validated']:
        entry['validated'] = True
        log_activity(f"Auto-validated {entry_id} (3+ upvotes)")

    # Save updated entry
    save_knowledge_entry(entry_id, entry)

    # Log upvote with reason
    log_upvote(entry_id, team_id, reason)

    return {
        "success": True,
        "message": f"Upvoted {entry_id} (now {entry['upvotes']} upvotes)",
        "validated": entry['validated'],
        "entry": entry
    }


def log_upvote(entry_id: str, team_id: str, reason: Optional[str]):
    """Log upvote with reason."""
    reason_text = f" - {reason}" if reason else ""
    log_activity(f"Team {team_id} upvoted {entry_id}{reason_text}")


def get_knowledge_stats() -> dict:
    """
    Get knowledge base statistics.

    Returns:
    - Total entries by type
    - Most upvoted entries
    - Recent contributions
    - Validation rate
    """
    index = load_knowledge_index()

    if not index:
        return {
            "total_entries": 0,
            "by_type": {},
            "validated": 0,
            "validation_rate": 0.0,
            "avg_upvotes": 0.0,
            "most_upvoted": [],
            "recent": []
        }

    stats = {
        "total_entries": len(index),
        "by_type": {},
        "validated": 0,
        "avg_upvotes": 0,
        "most_upvoted": [],
        "recent": []
    }

    # Count by type
    for entry_id, entry_meta in index.items():
        entry_type = entry_meta['type']
        stats["by_type"][entry_type] = stats["by_type"].get(entry_type, 0) + 1

        if entry_meta['validated']:
            stats["validated"] += 1

        stats["avg_upvotes"] += entry_meta['upvotes']

    stats["avg_upvotes"] = stats["avg_upvotes"] / len(index) if index else 0.0
    stats["validation_rate"] = (stats["validated"] / len(index) * 100) if index else 0.0

    # Most upvoted (top 10)
    sorted_entries = sorted(
        index.items(),
        key=lambda x: (x[1]['upvotes'], x[1]['validated']),
        reverse=True
    )
    stats["most_upvoted"] = [entry_id for entry_id, _ in sorted_entries[:10]]

    # Recent (last 20)
    sorted_by_date = sorted(
        index.items(),
        key=lambda x: x[1]['created_at'],
        reverse=True
    )
    stats["recent"] = [entry_id for entry_id, _ in sorted_by_date[:20]]

    return stats


def format_type_breakdown(by_type: dict) -> str:
    """Format type breakdown for display."""
    if not by_type:
        return "_No entries yet_\n"

    output = ""
    for entry_type, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
        output += f"- **{entry_type}**: {count}\n"
    return output


def format_top_entries(entry_ids: List[str]) -> str:
    """Format top entries for display."""
    if not entry_ids:
        return "_No entries yet_\n"

    output = ""
    for entry_id in entry_ids:
        try:
            entry = load_knowledge_entry(entry_id)
            validated = "✓ VALIDATED" if entry['validated'] else f"{entry['upvotes']} upvotes"
            output += f"{entry['upvotes']}. **[{entry_id}]({entry_id}.md)**: {entry['title']} ({validated})\n"
        except FileNotFoundError:
            continue

    return output


def format_recent_entries(entry_ids: List[str]) -> str:
    """Format recent entries for display."""
    if not entry_ids:
        return "_No entries yet_\n"

    output = ""
    for entry_id in entry_ids:
        try:
            entry = load_knowledge_entry(entry_id)
            output += f"- **[{entry_id}]({entry_id}.md)**: {entry['title']} (by {entry['created_by']})\n"
        except FileNotFoundError:
            continue

    return output


def generate_tag_cloud() -> str:
    """Generate ASCII tag cloud from all tags."""
    index = load_knowledge_index()

    tag_counts = {}
    for entry_id, entry_meta in index.items():
        for tag in entry_meta['tags']:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    if not tag_counts:
        return "_No tags yet_\n"

    # Sort by frequency
    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)

    # Create cloud with size indicators
    cloud = ""
    for tag, count in sorted_tags[:20]:  # Top 20 tags
        if count >= 5:
            cloud += f"**{tag.upper()}** ({count}) "
        elif count >= 3:
            cloud += f"**{tag}** ({count}) "
        else:
            cloud += f"{tag} ({count}) "

    return cloud + "\n"


def generate_knowledge_report() -> str:
    """
    Generate knowledge base report.

    Useful for:
    - Delivery Head reviewing team learnings
    - Client understanding codebase insights
    - Future teams seeing what's known
    """
    stats = get_knowledge_stats()

    report = f"""# Knowledge Base Report
**Generated**: {utc_now()}
**Total Entries**: {stats['total_entries']}
**Validated**: {stats['validated']} ({stats['validation_rate']:.1f}%)
**Avg Upvotes**: {stats['avg_upvotes']:.1f}

## Entries by Type
{format_type_breakdown(stats['by_type'])}

## Most Valuable (Top 10 Upvoted)
{format_top_entries(stats['most_upvoted'])}

## Recent Contributions (Last 20)
{format_recent_entries(stats['recent'])}

## Tag Cloud
{generate_tag_cloud()}

---
*Search: `kb search "<query>"`*
*Contribute: `kb add --type=<type> --title="<title>"`*
*View entry: `kb show <entry-id>`*
"""

    return report


def export_knowledge_for_team(team_id: str) -> dict:
    """
    Export all knowledge contributed by a specific team.

    Useful for team retrospectives and delivery reporting.
    """
    index = load_knowledge_index()

    team_entries = []
    for entry_id, entry_meta in index.items():
        if entry_meta['created_by'] == team_id:
            try:
                entry = load_knowledge_entry(entry_id)
                team_entries.append(entry)
            except FileNotFoundError:
                continue

    return {
        "team_id": team_id,
        "total_contributions": len(team_entries),
        "entries": team_entries,
        "exported_at": utc_now()
    }

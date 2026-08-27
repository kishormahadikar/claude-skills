#!/usr/bin/env python3
"""
Knowledge Base CLI - Command-line interface for workflow-agentteams knowledge base

Usage:
    kb search "query"                    - Search knowledge base
    kb add --type=TYPE --title="TITLE"  - Add new entry interactively
    kb show ENTRY_ID                     - View specific entry
    kb upvote ENTRY_ID                   - Upvote an entry
    kb stats                             - View statistics
    kb report                            - Generate full report
    kb seed TEAM_ID                      - Seed new team with knowledge
    kb list [--type=TYPE] [--validated]  - List entries
    kb export TEAM_ID                    - Export team's contributions
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from algorithms.knowledge_base import (
    create_knowledge_entry,
    search_knowledge_base,
    load_knowledge_entry,
    upvote_knowledge,
    get_knowledge_stats,
    generate_knowledge_report,
    seed_new_team_with_knowledge,
    agent_contribute_knowledge,
    load_knowledge_index,
    export_knowledge_for_team,
    EntryType
)


def cmd_search(args):
    """Search knowledge base."""
    results = search_knowledge_base(
        query=args.query,
        entry_type=args.type,
        tags=args.tags.split(',') if args.tags else None,
        min_upvotes=args.min_upvotes
    )

    if not results:
        print("No results found.")
        return

    print(f"\nFound {len(results)} entries:\n")
    for i, entry in enumerate(results[:args.limit], 1):
        validated = "✓ VALIDATED" if entry['validated'] else f"{entry['upvotes']} upvotes"
        print(f"{i}. [{entry['entry_id']}] {entry['title']}")
        print(f"   Type: {entry['type']} | {validated}")
        print(f"   Tags: {', '.join(entry['tags']) if entry['tags'] else 'none'}")

        # Show snippet
        snippet = entry['content'][:150].strip()
        if len(entry['content']) > 150:
            snippet += "..."
        print(f"   {snippet}\n")


def cmd_add(args):
    """Add new knowledge entry interactively."""
    # Validate type
    try:
        EntryType(args.type)
    except ValueError:
        print(f"Error: Invalid type '{args.type}'")
        print(f"Valid types: {', '.join([e.value for e in EntryType])}")
        return

    # Get title
    title = args.title
    if not title:
        title = input("Enter title: ").strip()
        if not title:
            print("Error: Title is required")
            return

    # Get content
    if args.content:
        content = args.content
    else:
        print("\nEnter content (press Ctrl+D or Ctrl+Z when done):")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            content = '\n'.join(lines)

    if not content.strip():
        print("Error: Content is required")
        return

    # Get tags
    tags = []
    if args.tags:
        tags = [t.strip() for t in args.tags.split(',')]
    else:
        tags_input = input("Enter tags (comma-separated, optional): ").strip()
        if tags_input:
            tags = [t.strip() for t in tags_input.split(',')]

    # Get related files
    related_files = []
    if args.related_files:
        related_files = [f.strip() for f in args.related_files.split(',')]
    else:
        files_input = input("Enter related files (comma-separated, optional): ").strip()
        if files_input:
            related_files = [f.strip() for f in files_input.split(',')]

    # Get team ID
    team_id = args.team_id or input("Enter team ID: ").strip()
    if not team_id:
        print("Error: Team ID is required")
        return

    # Create entry
    try:
        entry_id = create_knowledge_entry(
            team_id=team_id,
            entry_type=args.type,
            title=title,
            content=content,
            tags=tags,
            related_files=related_files
        )
        print(f"\n✓ Created knowledge entry: {entry_id}")
        print(f"  View: kb show {entry_id}")
    except Exception as e:
        print(f"Error creating entry: {e}")


def cmd_show(args):
    """Show specific knowledge entry."""
    try:
        entry = load_knowledge_entry(args.entry_id)

        print(f"\n{'=' * 70}")
        print(f"Entry ID: {entry['entry_id']}")
        print(f"Type: {entry['type']}")
        print(f"{'=' * 70}\n")

        print(f"# {entry['title']}\n")
        print(entry['content'])
        print()

        print(f"Tags: {', '.join(entry['tags']) if entry['tags'] else 'none'}")
        print(f"Related files: {', '.join(entry['related_files']) if entry['related_files'] else 'none'}")
        print(f"Created by: {entry['created_by']} at {entry['created_at']}")
        print(f"Upvotes: {entry['upvotes']}")

        validated_status = "✓ VALIDATED" if entry['validated'] else "Not validated"
        print(f"Status: {validated_status}")

        if entry.get('upvoted_by'):
            print(f"Upvoted by: {', '.join(entry['upvoted_by'])}")

        print()

    except FileNotFoundError:
        print(f"Error: Entry '{args.entry_id}' not found")
    except Exception as e:
        print(f"Error: {e}")


def cmd_upvote(args):
    """Upvote knowledge entry."""
    team_id = args.team_id or input("Enter your team ID: ").strip()
    if not team_id:
        print("Error: Team ID is required")
        return

    reason = args.reason
    if not reason and args.interactive:
        reason = input("Enter upvote reason (optional): ").strip()

    try:
        result = upvote_knowledge(args.entry_id, team_id, reason)

        if result['success']:
            print(f"✓ {result['message']}")
            if result['validated']:
                print("  🎉 Entry is now VALIDATED!")
        else:
            print(f"✗ {result['message']}")

    except FileNotFoundError:
        print(f"Error: Entry '{args.entry_id}' not found")
    except Exception as e:
        print(f"Error: {e}")


def cmd_stats(args):
    """Display knowledge base statistics."""
    stats = get_knowledge_stats()

    print("\n" + "=" * 70)
    print("KNOWLEDGE BASE STATISTICS")
    print("=" * 70 + "\n")

    print(f"Total Entries: {stats['total_entries']}")
    print(f"Validated: {stats['validated']} ({stats['validation_rate']:.1f}%)")
    print(f"Average Upvotes: {stats['avg_upvotes']:.1f}\n")

    if stats['by_type']:
        print("Entries by Type:")
        for entry_type, count in sorted(stats['by_type'].items(), key=lambda x: x[1], reverse=True):
            print(f"  - {entry_type}: {count}")
        print()

    if args.verbose:
        print("Most Upvoted (Top 10):")
        for entry_id in stats['most_upvoted'][:10]:
            try:
                entry = load_knowledge_entry(entry_id)
                print(f"  {entry['upvotes']} upvotes - [{entry_id}] {entry['title']}")
            except:
                pass
        print()


def cmd_report(args):
    """Generate full knowledge base report."""
    report = generate_knowledge_report()

    if args.output:
        # Save to file
        with open(args.output, 'w') as f:
            f.write(report)
        print(f"✓ Report saved to: {args.output}")
    else:
        print(report)


def cmd_seed(args):
    """Seed new team with relevant knowledge."""
    # Build project context
    project_context = {
        "scope": {
            "files": args.files.split(',') if args.files else []
        },
        "project_type": args.project_type or "",
        "tags": args.tags.split(',') if args.tags else []
    }

    try:
        seed_path = seed_new_team_with_knowledge(args.team_id, project_context)
        print(f"✓ Seeded team {args.team_id}")
        print(f"  Knowledge seed: {seed_path}")
    except Exception as e:
        print(f"Error seeding team: {e}")


def cmd_list(args):
    """List knowledge entries."""
    index = load_knowledge_index()

    if not index:
        print("No entries in knowledge base.")
        return

    # Filter by type
    if args.type:
        index = {k: v for k, v in index.items() if v['type'] == args.type}

    # Filter by validation status
    if args.validated:
        index = {k: v for k, v in index.items() if v['validated']}

    # Sort
    if args.sort == 'upvotes':
        sorted_items = sorted(index.items(), key=lambda x: x[1]['upvotes'], reverse=True)
    elif args.sort == 'date':
        sorted_items = sorted(index.items(), key=lambda x: x[1]['created_at'], reverse=True)
    else:
        sorted_items = list(index.items())

    print(f"\nFound {len(sorted_items)} entries:\n")

    for entry_id, entry_meta in sorted_items[:args.limit]:
        validated = "✓" if entry_meta['validated'] else f"({entry_meta['upvotes']})"
        print(f"[{entry_id}] {entry_meta['title']}")
        print(f"  Type: {entry_meta['type']} | Upvotes: {entry_meta['upvotes']} {validated}")
        if entry_meta['tags']:
            print(f"  Tags: {', '.join(entry_meta['tags'])}")
        print()


def cmd_export(args):
    """Export team's contributions."""
    try:
        export_data = export_knowledge_for_team(args.team_id)

        if args.output:
            # Save to JSON file
            with open(args.output, 'w') as f:
                json.dump(export_data, f, indent=2)
            print(f"✓ Exported {export_data['total_contributions']} entries to: {args.output}")
        else:
            # Display summary
            print(f"\nTeam: {export_data['team_id']}")
            print(f"Total Contributions: {export_data['total_contributions']}\n")

            for entry in export_data['entries']:
                validated = "✓ VALIDATED" if entry['validated'] else f"{entry['upvotes']} upvotes"
                print(f"[{entry['entry_id']}] {entry['title']}")
                print(f"  Type: {entry['type']} | {validated}\n")

    except Exception as e:
        print(f"Error exporting: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='Knowledge Base CLI for workflow-agentteams',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search knowledge base')
    search_parser.add_argument('query', help='Search query')
    search_parser.add_argument('--type', help='Filter by entry type')
    search_parser.add_argument('--tags', help='Filter by tags (comma-separated)')
    search_parser.add_argument('--min-upvotes', type=int, default=0, help='Minimum upvotes')
    search_parser.add_argument('--limit', type=int, default=20, help='Max results')

    # Add command
    add_parser = subparsers.add_parser('add', help='Add new knowledge entry')
    add_parser.add_argument('--type', required=True, help='Entry type')
    add_parser.add_argument('--title', help='Entry title')
    add_parser.add_argument('--content', help='Entry content')
    add_parser.add_argument('--tags', help='Tags (comma-separated)')
    add_parser.add_argument('--related-files', help='Related files (comma-separated)')
    add_parser.add_argument('--team-id', help='Team ID')

    # Show command
    show_parser = subparsers.add_parser('show', help='Show specific entry')
    show_parser.add_argument('entry_id', help='Entry ID to show')

    # Upvote command
    upvote_parser = subparsers.add_parser('upvote', help='Upvote an entry')
    upvote_parser.add_argument('entry_id', help='Entry ID to upvote')
    upvote_parser.add_argument('--team-id', help='Your team ID')
    upvote_parser.add_argument('--reason', help='Reason for upvote')
    upvote_parser.add_argument('--interactive', action='store_true', help='Prompt for details')

    # Stats command
    stats_parser = subparsers.add_parser('stats', help='View statistics')
    stats_parser.add_argument('--verbose', action='store_true', help='Show detailed stats')

    # Report command
    report_parser = subparsers.add_parser('report', help='Generate full report')
    report_parser.add_argument('--output', help='Save report to file')

    # Seed command
    seed_parser = subparsers.add_parser('seed', help='Seed new team with knowledge')
    seed_parser.add_argument('team_id', help='Team ID to seed')
    seed_parser.add_argument('--files', help='Project files (comma-separated)')
    seed_parser.add_argument('--project-type', help='Project type')
    seed_parser.add_argument('--tags', help='Project tags (comma-separated)')

    # List command
    list_parser = subparsers.add_parser('list', help='List entries')
    list_parser.add_argument('--type', help='Filter by entry type')
    list_parser.add_argument('--validated', action='store_true', help='Show only validated')
    list_parser.add_argument('--sort', choices=['upvotes', 'date'], default='date', help='Sort by')
    list_parser.add_argument('--limit', type=int, default=50, help='Max results')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export team contributions')
    export_parser.add_argument('team_id', help='Team ID to export')
    export_parser.add_argument('--output', help='Save to JSON file')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Route to appropriate command
    commands = {
        'search': cmd_search,
        'add': cmd_add,
        'show': cmd_show,
        'upvote': cmd_upvote,
        'stats': cmd_stats,
        'report': cmd_report,
        'seed': cmd_seed,
        'list': cmd_list,
        'export': cmd_export
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        print(f"Unknown command: {args.command}")
        parser.print_help()


if __name__ == '__main__':
    main()

"""
Test suite for Knowledge Base system

Tests cover:
- Creating knowledge entries (all 5 types)
- Searching by query, type, tags
- Seeding new teams with relevant knowledge
- Agent contribution workflow
- Upvoting and validation (3+ upvotes → validated)
- Knowledge stats calculation
- Report generation
- Cross-team knowledge reuse
- Export functionality
- Edge cases and error handling
"""

import json
import os
import shutil
import tempfile
from pathlib import Path
import sys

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
    search_by_related_file,
    KB_BASE_DIR,
    EntryType
)


class TestKnowledgeBase:
    """Test knowledge base operations."""

    def setup_method(self):
        """Set up test environment with temporary directory."""
        self.test_dir = tempfile.mkdtemp()
        self.original_kb_dir = KB_BASE_DIR

        # Override KB_BASE_DIR for testing
        import algorithms.knowledge_base as kb_module
        kb_module.KB_BASE_DIR = f"{self.test_dir}/.wf-agentteams/knowledge-base"
        kb_module.KB_INDEX_FILE = f"{kb_module.KB_BASE_DIR}/index.json"
        kb_module.KB_LOG_FILE = f"{kb_module.KB_BASE_DIR}/activity.log"

        # Change to test directory
        self.original_dir = os.getcwd()
        os.chdir(self.test_dir)

    def teardown_method(self):
        """Clean up test environment."""
        os.chdir(self.original_dir)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_create_architectural_decision(self):
        """Test creating architectural decision entry."""
        entry_id = create_knowledge_entry(
            team_id="team-arch-001",
            entry_type="architectural_decision",
            title="Use PostgreSQL JSONB for dynamic attributes",
            content="Chose JSONB over separate tables for flexible schema with queryability.",
            tags=["postgres", "jsonb", "architecture"],
            related_files=["src/models/user.py"]
        )

        assert entry_id.startswith("KB-ARCHITECTURAL-DECISION-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "architectural_decision"
        assert entry['title'] == "Use PostgreSQL JSONB for dynamic attributes"
        assert entry['created_by'] == "team-arch-001"
        assert entry['upvotes'] == 0
        assert entry['validated'] is False
        assert "postgres" in entry['tags']

    def test_create_pattern_entry(self):
        """Test creating pattern entry."""
        entry_id = create_knowledge_entry(
            team_id="team-backend-alpha",
            entry_type="pattern",
            title="Redis connection pooling with manual cleanup",
            content="Redis connections MUST be explicitly closed. Use try/finally pattern.",
            tags=["redis", "connection-pool", "pattern"],
            related_files=["src/cache/redis_client.py"]
        )

        assert entry_id.startswith("KB-PATTERN-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "pattern"
        assert "redis" in entry['tags']

    def test_create_gotcha_entry(self):
        """Test creating gotcha entry."""
        entry_id = create_knowledge_entry(
            team_id="team-security-001",
            entry_type="gotcha",
            title="Auth middleware runs BEFORE rate limiter",
            content="Critical order issue: unauthenticated requests bypass rate limiting.",
            tags=["auth", "rate-limiting", "security"],
            related_files=["src/middleware/index.ts"]
        )

        assert entry_id.startswith("KB-GOTCHA-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "gotcha"
        assert "security" in entry['tags']

    def test_create_best_practice_entry(self):
        """Test creating best practice entry."""
        entry_id = create_knowledge_entry(
            team_id="team-backend-beta",
            entry_type="best_practice",
            title="Always use UTC for database timestamps",
            content="Store all timestamps in UTC, convert to local timezone in presentation layer.",
            tags=["timestamps", "timezones", "best-practice"],
            related_files=["src/utils/time.py"]
        )

        assert entry_id.startswith("KB-BEST-PRACTICE-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "best_practice"

    def test_create_refactoring_entry(self):
        """Test creating refactoring opportunity entry."""
        entry_id = create_knowledge_entry(
            team_id="team-payments-gamma",
            entry_type="refactoring",
            title="Payment module needs circuit breaker",
            content="No circuit breaker causes cascade failures when Stripe is down.",
            tags=["refactoring", "circuit-breaker", "payments"],
            related_files=["src/payment/stripe_client.py"]
        )

        assert entry_id.startswith("KB-REFACTORING-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "refactoring"

    def test_invalid_entry_type(self):
        """Test that invalid entry type raises error."""
        try:
            create_knowledge_entry(
                team_id="team-test",
                entry_type="invalid_type",
                title="Test",
                content="Test content"
            )
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid entry type" in str(e)

    def test_search_by_query(self):
        """Test searching by text query."""
        # Create test entries
        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Redis caching pattern",
            content="Use Redis for session caching with TTL.",
            tags=["redis", "caching"]
        )

        create_knowledge_entry(
            team_id="team-test",
            entry_type="gotcha",
            title="MySQL connection timeout",
            content="MySQL connections timeout after 8 hours of inactivity.",
            tags=["mysql", "database"]
        )

        # Search for redis
        results = search_knowledge_base(query="redis")
        assert len(results) == 1
        assert "Redis" in results[0]['title']

        # Search for connection
        results = search_knowledge_base(query="connection")
        assert len(results) == 1
        assert "MySQL" in results[0]['title']

    def test_search_by_type(self):
        """Test filtering search by entry type."""
        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Pattern 1",
            content="Content 1",
            tags=["test"]
        )

        create_knowledge_entry(
            team_id="team-test",
            entry_type="gotcha",
            title="Gotcha 1",
            content="Content 2",
            tags=["test"]
        )

        # Search only patterns
        results = search_knowledge_base(entry_type="pattern")
        assert len(results) == 1
        assert results[0]['type'] == "pattern"

        # Search only gotchas
        results = search_knowledge_base(entry_type="gotcha")
        assert len(results) == 1
        assert results[0]['type'] == "gotcha"

    def test_search_by_tags(self):
        """Test searching by tags."""
        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Entry 1",
            content="Content 1",
            tags=["redis", "performance"]
        )

        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Entry 2",
            content="Content 2",
            tags=["postgres", "performance"]
        )

        # Search by single tag
        results = search_knowledge_base(tags=["redis"])
        assert len(results) == 1
        assert "redis" in results[0]['tags']

        # Search by common tag
        results = search_knowledge_base(tags=["performance"])
        assert len(results) == 2

    def test_search_by_min_upvotes(self):
        """Test filtering by minimum upvotes."""
        # Create entries
        entry1 = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Popular Entry",
            content="Content 1"
        )

        entry2 = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Unpopular Entry",
            content="Content 2"
        )

        # Upvote entry1 multiple times
        upvote_knowledge(entry1, "team-a")
        upvote_knowledge(entry1, "team-b")
        upvote_knowledge(entry1, "team-c")

        # Search with min upvotes filter
        results = search_knowledge_base(min_upvotes=2)
        assert len(results) == 1
        assert results[0]['entry_id'] == entry1

    def test_upvote_and_validation(self):
        """Test upvoting and automatic validation at 3+ upvotes."""
        entry_id = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Test Pattern",
            content="Test content"
        )

        # Initially not validated
        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 0
        assert entry['validated'] is False

        # First upvote
        result = upvote_knowledge(entry_id, "team-a", "Works great!")
        assert result['success'] is True
        assert result['validated'] is False

        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 1
        assert entry['validated'] is False

        # Second upvote
        upvote_knowledge(entry_id, "team-b")
        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 2
        assert entry['validated'] is False

        # Third upvote - should auto-validate
        result = upvote_knowledge(entry_id, "team-c")
        assert result['validated'] is True

        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 3
        assert entry['validated'] is True

    def test_duplicate_upvote_prevention(self):
        """Test that same team cannot upvote twice."""
        entry_id = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Test Pattern",
            content="Test content"
        )

        # First upvote succeeds
        result = upvote_knowledge(entry_id, "team-a")
        assert result['success'] is True

        # Second upvote from same team fails
        result = upvote_knowledge(entry_id, "team-a")
        assert result['success'] is False
        assert "already upvoted" in result['message']

        # Upvote count should still be 1
        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 1

    def test_agent_contribute_knowledge(self):
        """Test agent contribution workflow."""
        entry_id = agent_contribute_knowledge(
            team_id="team-backend-alpha",
            agent_id="agent-worker-001",
            contribution={
                "type": "gotcha",
                "title": "JWT tokens expire during long operations",
                "content": "Batch jobs fail when JWT expires mid-operation.",
                "tags": ["auth", "jwt", "batch"],
                "related_files": ["src/batch/job_runner.py"]
            }
        )

        assert entry_id.startswith("KB-GOTCHA-")

        entry = load_knowledge_entry(entry_id)
        assert entry['type'] == "gotcha"
        assert entry['created_by'] == "team-backend-alpha"
        assert "jwt" in entry['tags']

    def test_seed_new_team_with_knowledge(self):
        """Test seeding new team with relevant knowledge."""
        # Create some knowledge entries
        create_knowledge_entry(
            team_id="team-old",
            entry_type="pattern",
            title="Redis Pattern",
            content="Redis best practices",
            tags=["redis", "caching"],
            related_files=["src/cache/redis.py"]
        )

        create_knowledge_entry(
            team_id="team-old",
            entry_type="gotcha",
            title="Payment Gotcha",
            content="Stripe webhook issues",
            tags=["stripe", "payments"],
            related_files=["src/payment/stripe.py"]
        )

        # Seed new team with payment context
        project_context = {
            "scope": {
                "files": ["src/payment/stripe.py", "src/payment/webhook.py"]
            },
            "project_type": "payment-processing",
            "tags": ["stripe", "payments"]
        }

        seed_path = seed_new_team_with_knowledge("team-new", project_context)

        assert os.path.exists(seed_path)

        with open(seed_path, 'r') as f:
            seed_content = f.read()

        # Should contain payment-related knowledge
        assert "team-new" in seed_content
        assert "Knowledge Base Seed" in seed_content

    def test_search_by_related_file(self):
        """Test searching by related file."""
        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Redis Pattern",
            content="Content",
            related_files=["src/cache/redis_client.py"]
        )

        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="DB Pattern",
            content="Content",
            related_files=["src/db/postgres.py"]
        )

        # Search by exact file
        results = search_by_related_file("src/cache/redis_client.py")
        assert len(results) == 1
        assert "Redis Pattern" in results[0]['title']

        # Search by partial path
        results = search_by_related_file("redis_client")
        assert len(results) == 1

    def test_knowledge_stats(self):
        """Test knowledge base statistics."""
        # Create diverse entries
        create_knowledge_entry(
            team_id="team-a",
            entry_type="pattern",
            title="Pattern 1",
            content="Content"
        )

        entry2 = create_knowledge_entry(
            team_id="team-a",
            entry_type="gotcha",
            title="Gotcha 1",
            content="Content"
        )

        entry3 = create_knowledge_entry(
            team_id="team-b",
            entry_type="pattern",
            title="Pattern 2",
            content="Content"
        )

        # Validate one entry
        upvote_knowledge(entry2, "team-x")
        upvote_knowledge(entry2, "team-y")
        upvote_knowledge(entry2, "team-z")

        stats = get_knowledge_stats()

        assert stats['total_entries'] == 3
        assert stats['validated'] == 1
        assert abs(stats['validation_rate'] - 100/3) < 0.01  # Float comparison
        assert stats['by_type']['pattern'] == 2
        assert stats['by_type']['gotcha'] == 1
        assert len(stats['most_upvoted']) <= 10
        assert len(stats['recent']) <= 20

    def test_generate_knowledge_report(self):
        """Test report generation."""
        # Create some entries
        create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Test Pattern",
            content="Content",
            tags=["test", "demo"]
        )

        report = generate_knowledge_report()

        assert "Knowledge Base Report" in report
        assert "Total Entries" in report
        assert "Entries by Type" in report
        assert "Most Valuable" in report
        assert "Tag Cloud" in report

    def test_export_team_contributions(self):
        """Test exporting team's contributions."""
        # Create entries from multiple teams
        entry1 = create_knowledge_entry(
            team_id="team-alpha",
            entry_type="pattern",
            title="Alpha Pattern",
            content="Content"
        )

        entry2 = create_knowledge_entry(
            team_id="team-alpha",
            entry_type="gotcha",
            title="Alpha Gotcha",
            content="Content"
        )

        create_knowledge_entry(
            team_id="team-beta",
            entry_type="pattern",
            title="Beta Pattern",
            content="Content"
        )

        # Export team-alpha contributions
        export_data = export_knowledge_for_team("team-alpha")

        assert export_data['team_id'] == "team-alpha"
        assert export_data['total_contributions'] == 2
        assert len(export_data['entries']) == 2

        entry_ids = [e['entry_id'] for e in export_data['entries']]
        assert entry1 in entry_ids
        assert entry2 in entry_ids

    def test_cross_team_knowledge_reuse(self):
        """Test knowledge persists and is reused across teams."""
        # Team A creates knowledge
        entry_id = create_knowledge_entry(
            team_id="team-a",
            entry_type="pattern",
            title="Shared Pattern",
            content="Useful pattern for all teams",
            tags=["common", "pattern"]
        )

        # Team B discovers and upvotes it
        upvote_knowledge(entry_id, "team-b", "Used successfully!")

        # Team C also upvotes
        upvote_knowledge(entry_id, "team-c", "Works great!")

        # Now validated after 2 upvotes? No, need 3
        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 2
        assert entry['validated'] is False

        # Team D upvotes - now validated
        upvote_knowledge(entry_id, "team-d")
        entry = load_knowledge_entry(entry_id)
        assert entry['upvotes'] == 3
        assert entry['validated'] is True

        # Team E can discover validated knowledge
        results = search_knowledge_base(min_upvotes=3)
        assert len(results) == 1
        assert results[0]['entry_id'] == entry_id

    def test_relevance_scoring(self):
        """Test search relevance scoring."""
        # Create entries with different qualities
        low_quality = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Low Quality",
            content="Minimal content",
            tags=["test"]
        )

        high_quality = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="High Quality Redis Pattern",
            content="Detailed Redis caching strategy with examples",
            tags=["redis", "caching", "performance"]
        )

        # Upvote high quality entry
        upvote_knowledge(high_quality, "team-a")
        upvote_knowledge(high_quality, "team-b")
        upvote_knowledge(high_quality, "team-c")

        # Search for "redis" - high quality should rank first
        results = search_knowledge_base(query="redis")
        assert len(results) >= 1
        assert results[0]['entry_id'] == high_quality

    def test_empty_knowledge_base(self):
        """Test operations on empty knowledge base."""
        stats = get_knowledge_stats()
        assert stats['total_entries'] == 0
        assert stats['validated'] == 0

        results = search_knowledge_base(query="anything")
        assert len(results) == 0

        report = generate_knowledge_report()
        assert "Knowledge Base Report" in report

    def test_markdown_format(self):
        """Test markdown file generation."""
        entry_id = create_knowledge_entry(
            team_id="team-test",
            entry_type="pattern",
            title="Test Pattern",
            content="Test content with details",
            tags=["test", "markdown"],
            related_files=["src/test.py"]
        )

        # Check markdown file exists
        import algorithms.knowledge_base as kb_module
        md_path = f"{kb_module.KB_BASE_DIR}/{entry_id}.md"
        assert os.path.exists(md_path)

        # Check markdown content
        with open(md_path, 'r') as f:
            md_content = f.read()

        assert "---" in md_content  # Frontmatter
        assert entry_id in md_content
        assert "Test Pattern" in md_content
        assert "test" in md_content


def run_tests():
    """Run all tests."""
    import pytest

    # Run pytest on this file
    result = pytest.main([__file__, '-v', '--tb=short'])
    return result


if __name__ == '__main__':
    run_tests()

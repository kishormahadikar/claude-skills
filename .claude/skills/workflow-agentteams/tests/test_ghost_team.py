"""
Test Suite for Ghost Team Adversarial Review System

Tests the independent QA/security audit team that catches issues
the main team missed.
"""

import json
import os
import pytest
import shutil
from pathlib import Path
from datetime import datetime, timezone

# Import Ghost Team functions
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from algorithms.ghost_team import (
    should_spawn_ghost_team,
    spawn_ghost_team,
    collect_deliverables,
    load_discovery_context,
    aggregate_ghost_findings,
    calculate_pass_rate,
    generate_ghost_report,
    generate_verdict,
    is_high_risk_project,
    format_deliverables,
    format_requirements
)

from ticket_system import (
    create_ticket,
    list_tickets,
    _get_team_dir
)


# Test fixtures

@pytest.fixture
def test_team_id():
    """Create test team ID."""
    return "test-team-001"


@pytest.fixture
def test_ghost_team_id():
    """Create ghost team ID."""
    return "ghost-test-team-001"


@pytest.fixture
def setup_test_team(test_team_id):
    """Set up test team with deliverables and context."""
    team_dir = Path(f".wf-agentteams/teams/{test_team_id}")
    team_dir.mkdir(parents=True, exist_ok=True)

    # Create work state
    work_state = {
        "overall_progress": 0.92,
        "phase": "synthesis"
    }
    with open(team_dir / "work-state.json", 'w') as f:
        json.dump(work_state, f)

    # Create manifest
    manifest = {
        "team_id": test_team_id,
        "project_name": "E-Commerce API",
        "client_context": {
            "type": "payment_processing",
            "contains": "customer financial data"
        }
    }
    with open(team_dir / "team-manifest.json", 'w') as f:
        json.dump(manifest, f)

    # Create deliverables directory
    deliverables_dir = team_dir / "deliverables"
    deliverables_dir.mkdir(exist_ok=True)

    # Add sample code file with SQL injection vulnerability
    (deliverables_dir / "api.py").write_text("""
def search_users(query):
    sql = f"SELECT * FROM users WHERE name LIKE '%{query}%'"
    return db.execute(sql)
""")

    # Add test file
    (deliverables_dir / "test_api.py").write_text("""
def test_search_users():
    result = search_users("john")
    assert len(result) > 0
""")

    # Add config
    (deliverables_dir / "config.yaml").write_text("""
database:
  host: localhost
  port: 5432
""")

    # Add documentation
    (deliverables_dir / "README.md").write_text("""
# E-Commerce API

User search endpoint at /api/users/search
""")

    # Create discovery context
    discovery = {
        "scope": "Build user search API with security best practices",
        "deliverables": ["API endpoints", "Tests", "Documentation"],
        "constraints": ["Must be secure", "Must handle 1000 req/s"]
    }
    with open(team_dir / "discovery.json", 'w') as f:
        json.dump(discovery, f)

    yield test_team_id

    # Cleanup
    if team_dir.exists():
        shutil.rmtree(team_dir)


@pytest.fixture
def setup_ghost_team(test_ghost_team_id):
    """Set up ghost team with findings."""
    team_dir = Path(f".wf-agentteams/teams/{test_ghost_team_id}")
    team_dir.mkdir(parents=True, exist_ok=True)

    # Create tickets directory
    (team_dir / "tickets").mkdir(exist_ok=True)

    # Create security finding (CRITICAL)
    create_ticket(
        team_id=test_ghost_team_id,
        ticket_id="GHOST-SEC-001",
        title="SQL Injection in User Search",
        description="CRITICAL: String concatenation in SQL query allows injection attacks",
        priority="critical"
    )

    # Create bug finding (HIGH)
    create_ticket(
        team_id=test_ghost_team_id,
        ticket_id="GHOST-BUG-001",
        title="Application Crash on Empty Input",
        description="HIGH: Empty array causes uncaught exception",
        priority="high"
    )

    # Create quality finding (MEDIUM)
    create_ticket(
        team_id=test_ghost_team_id,
        ticket_id="GHOST-QUAL-001",
        title="Missing Pagination on User List",
        description="MEDIUM: No pagination could cause performance issues",
        priority="medium"
    )

    # Create low priority finding
    create_ticket(
        team_id=test_ghost_team_id,
        ticket_id="GHOST-QUAL-002",
        title="Inconsistent Naming Convention",
        description="LOW: Some functions use camelCase, others use snake_case",
        priority="low"
    )

    yield test_ghost_team_id

    # Cleanup
    if team_dir.exists():
        shutil.rmtree(team_dir)


# Tests

class TestShouldSpawnGhostTeam:
    """Test Ghost Team spawn trigger logic."""

    def test_spawn_at_90_percent_progress(self, setup_test_team):
        """Ghost Team should spawn when main team reaches 90% progress."""
        should_spawn, reason = should_spawn_ghost_team(setup_test_team)

        assert should_spawn is True
        assert "90%" in reason
        assert "quality gate" in reason

    def test_no_spawn_below_90_percent(self, test_team_id):
        """Ghost Team should not spawn below 90% progress."""
        team_dir = _get_team_dir(test_team_id)
        team_dir.mkdir(parents=True, exist_ok=True)

        # Create work state at 85%
        work_state = {"overall_progress": 0.85}
        with open(team_dir / "work-state.json", 'w') as f:
            json.dump(work_state, f)

        # Create manifest
        manifest = {"client_context": {}}
        with open(team_dir / "team-manifest.json", 'w') as f:
            json.dump(manifest, f)

        should_spawn, reason = should_spawn_ghost_team(test_team_id)

        assert should_spawn is False
        assert "not yet needed" in reason

        # Cleanup
        shutil.rmtree(team_dir)

    def test_spawn_for_high_risk_project(self, test_team_id):
        """Ghost Team should spawn for high-risk projects even before 90%."""
        team_dir = _get_team_dir(test_team_id)
        team_dir.mkdir(parents=True, exist_ok=True)

        # Create work state at 80%
        work_state = {"overall_progress": 0.80}
        with open(team_dir / "work-state.json", 'w') as f:
            json.dump(work_state, f)

        # Create manifest with security-sensitive context
        manifest = {
            "client_context": {
                "keywords": "payment processing, financial data, authentication"
            }
        }
        with open(team_dir / "team-manifest.json", 'w') as f:
            json.dump(manifest, f)

        should_spawn, reason = should_spawn_ghost_team(test_team_id)

        assert should_spawn is True
        assert "high-risk" in reason.lower()

        # Cleanup
        shutil.rmtree(team_dir)


class TestIsHighRiskProject:
    """Test high-risk project detection."""

    def test_detects_security_keywords(self):
        """Should detect security-sensitive keywords."""
        contexts = [
            {"type": "authentication system"},
            {"description": "payment processing API"},
            {"notes": "healthcare HIPAA compliant"},
            {"tags": ["financial", "customer-facing"]}
        ]

        for context in contexts:
            assert is_high_risk_project(context) is True

    def test_non_high_risk_project(self):
        """Should not flag normal projects as high-risk."""
        context = {"type": "internal reporting tool", "tags": ["admin", "read-only"]}
        assert is_high_risk_project(context) is False


class TestCollectDeliverables:
    """Test deliverable collection from main team."""

    def test_collects_all_deliverable_types(self, setup_test_team):
        """Should categorize all deliverable types correctly."""
        deliverables = collect_deliverables(setup_test_team)

        assert "code_files" in deliverables
        assert "tests" in deliverables
        assert "config" in deliverables
        assert "documentation" in deliverables

        assert "api.py" in deliverables["code_files"]
        assert "test_api.py" in deliverables["tests"]
        assert "config.yaml" in deliverables["config"]
        assert "README.md" in deliverables["documentation"]

    def test_empty_deliverables_when_none_exist(self, test_team_id):
        """Should return empty dict when no deliverables exist."""
        team_dir = _get_team_dir(test_team_id)
        team_dir.mkdir(parents=True, exist_ok=True)

        deliverables = collect_deliverables(test_team_id)

        assert deliverables["code_files"] == []
        assert deliverables["tests"] == []
        assert deliverables["config"] == []
        assert deliverables["documentation"] == []

        # Cleanup
        shutil.rmtree(team_dir)


class TestLoadDiscoveryContext:
    """Test loading original requirements."""

    def test_loads_discovery_context(self, setup_test_team):
        """Should load discovery context from Phase -1."""
        context = load_discovery_context(setup_test_team)

        assert "scope" in context
        assert "deliverables" in context
        assert "constraints" in context
        assert "secure" in context["constraints"][0].lower()

    def test_returns_default_when_missing(self, test_team_id):
        """Should return default when discovery context doesn't exist."""
        team_dir = _get_team_dir(test_team_id)
        team_dir.mkdir(parents=True, exist_ok=True)

        context = load_discovery_context(test_team_id)

        assert "Requirements not available" in context["scope"]

        # Cleanup
        shutil.rmtree(team_dir)


class TestAggregateGhostFindings:
    """Test aggregation of Ghost Team findings."""

    def test_aggregates_findings_by_category(self, setup_ghost_team):
        """Should categorize findings by ticket prefix."""
        findings = aggregate_ghost_findings(setup_ghost_team)

        assert len(findings["security"]) == 1
        assert len(findings["bugs"]) == 1
        assert len(findings["quality"]) == 2

    def test_calculates_summary_statistics(self, setup_ghost_team):
        """Should calculate correct summary stats."""
        findings = aggregate_ghost_findings(setup_ghost_team)
        summary = findings["summary"]

        assert summary["total_issues"] == 4
        assert summary["critical"] == 1
        assert summary["high"] == 1
        assert summary["medium"] == 1
        assert summary["low"] == 1
        assert summary["security_count"] == 1
        assert summary["bug_count"] == 1
        assert summary["quality_count"] == 2

    def test_excludes_work_tickets(self, setup_ghost_team):
        """Should not count agent work assignment tickets."""
        # Add work ticket
        create_ticket(
            team_id=setup_ghost_team,
            ticket_id="GHOST-SECURITY-AUDITOR-WORK",
            title="Security Audit Work",
            description="Agent work assignment",
            priority="urgent"
        )

        findings = aggregate_ghost_findings(setup_ghost_team)

        # Should still be 4, not 5
        assert findings["summary"]["total_issues"] == 4


class TestCalculatePassRate:
    """Test quality pass rate calculation."""

    def test_fail_on_critical_issue(self):
        """Should return 0% if any critical issue exists."""
        findings = {
            "summary": {
                "critical": 1,
                "high": 0,
                "medium": 0,
                "low": 0
            }
        }

        pass_rate = calculate_pass_rate(findings)
        assert pass_rate == 0.0

    def test_deduct_for_high_issues(self):
        """Should deduct 20% per high issue."""
        findings = {
            "summary": {
                "critical": 0,
                "high": 2,
                "medium": 0,
                "low": 0
            }
        }

        pass_rate = calculate_pass_rate(findings)
        assert pass_rate == 60.0  # 100 - (2 * 20)

    def test_deduct_for_medium_and_low(self):
        """Should deduct correctly for medium and low issues."""
        findings = {
            "summary": {
                "critical": 0,
                "high": 0,
                "medium": 3,
                "low": 5
            }
        }

        pass_rate = calculate_pass_rate(findings)
        assert pass_rate == 80.0  # 100 - (3*5) - (5*1)

    def test_never_goes_below_zero(self):
        """Pass rate should never be negative."""
        findings = {
            "summary": {
                "critical": 0,
                "high": 10,
                "medium": 0,
                "low": 0
            }
        }

        pass_rate = calculate_pass_rate(findings)
        assert pass_rate == 0.0  # Not negative


class TestGenerateVerdict:
    """Test verdict generation."""

    def test_fail_verdict_on_critical(self):
        """Should fail if critical issues found."""
        findings = {
            "summary": {
                "critical": 1,
                "high": 0,
                "medium": 0,
                "low": 0,
                "pass_rate": 0.0
            }
        }

        verdict = generate_verdict(findings)
        assert "❌" in verdict
        assert "FAIL" in verdict
        assert "critical" in verdict.lower()

    def test_conditional_pass_on_many_high(self):
        """Should give conditional pass if many high issues."""
        findings = {
            "summary": {
                "critical": 0,
                "high": 6,
                "medium": 0,
                "low": 0,
                "pass_rate": 0.0
            }
        }

        verdict = generate_verdict(findings)
        assert "⚠️" in verdict
        assert "CONDITIONAL PASS" in verdict

    def test_pass_verdict_on_good_quality(self):
        """Should pass if quality is good."""
        findings = {
            "summary": {
                "critical": 0,
                "high": 0,
                "medium": 2,
                "low": 3,
                "pass_rate": 87.0
            }
        }

        verdict = generate_verdict(findings)
        assert "✅" in verdict
        assert "PASS" in verdict


class TestGenerateGhostReport:
    """Test Ghost Team report generation."""

    def test_generates_complete_report(self, setup_test_team, setup_ghost_team):
        """Should generate complete Ghost Team report."""
        report_path = generate_ghost_report(setup_test_team, setup_ghost_team)

        assert os.path.exists(report_path)

        with open(report_path) as f:
            report = f.read()

        # Check report sections
        assert "Ghost Team Review Report" in report
        assert "Executive Summary" in report
        assert "Verdict" in report
        assert "Critical Issues" in report
        assert "High Priority Issues" in report
        assert "Recommendations" in report

        # Check statistics
        assert "Total Issues Found: 4" in report
        assert "Critical: 1" in report
        assert "High: 1" in report

        # Check methodology section
        assert "Security Auditor" in report
        assert "Bug Hunter" in report
        assert "Quality Reviewer" in report


class TestFormatHelpers:
    """Test formatting helper functions."""

    def test_format_deliverables(self):
        """Should format deliverables nicely for prompts."""
        deliverables = {
            "code_files": ["api.py", "models.py"],
            "tests": ["test_api.py"],
            "config": ["config.yaml"],
            "documentation": ["README.md"]
        }

        formatted = format_deliverables(deliverables)

        assert "Code Files:" in formatted
        assert "api.py" in formatted
        assert "Tests:" in formatted
        assert "Config:" in formatted

    def test_format_empty_deliverables(self):
        """Should handle empty deliverables gracefully."""
        deliverables = {
            "code_files": [],
            "tests": [],
            "config": [],
            "documentation": []
        }

        formatted = format_deliverables(deliverables)
        assert "No deliverables found" in formatted

    def test_format_requirements(self):
        """Should format requirements for prompts."""
        requirements = {
            "scope": "Build secure API",
            "deliverables": ["API endpoints", "Tests"],
            "constraints": ["Must be secure", "Must be fast"]
        }

        formatted = format_requirements(requirements)

        assert "Scope:" in formatted
        assert "Build secure API" in formatted
        assert "Expected Deliverables:" in formatted
        assert "Constraints:" in formatted


class TestGhostTeamIntegration:
    """Integration tests for complete Ghost Team flow."""

    def test_complete_review_flow(self, setup_test_team):
        """Test complete Ghost Team review flow."""
        # 1. Check if should spawn
        should_spawn, reason = should_spawn_ghost_team(setup_test_team)
        assert should_spawn is True

        # 2. Collect deliverables
        deliverables = collect_deliverables(setup_test_team)
        assert len(deliverables["code_files"]) > 0

        # 3. Load requirements
        requirements = load_discovery_context(setup_test_team)
        assert "secure" in str(requirements).lower()

        # 4. Spawn ghost team (would spawn agents in real implementation)
        ghost_team_id = f"ghost-{setup_test_team}"
        team_dir = Path(f".wf-agentteams/teams/{ghost_team_id}")
        team_dir.mkdir(parents=True, exist_ok=True)
        (team_dir / "tickets").mkdir(exist_ok=True)

        # Simulate agents creating findings
        create_ticket(
            team_id=ghost_team_id,
            ticket_id="GHOST-SEC-001",
            title="SQL Injection Found",
            description="CRITICAL: SQL injection in api.py",
            priority="critical"
        )

        # 5. Aggregate findings
        findings = aggregate_ghost_findings(ghost_team_id)
        assert findings["summary"]["total_issues"] == 1
        assert findings["summary"]["critical"] == 1

        # 6. Calculate pass rate
        pass_rate = findings["summary"]["pass_rate"]
        assert pass_rate == 0.0  # Critical issue = fail

        # 7. Generate report
        report_path = generate_ghost_report(setup_test_team, ghost_team_id)
        assert os.path.exists(report_path)

        # Cleanup
        shutil.rmtree(team_dir)

    def test_ghost_team_catches_main_team_miss(self, setup_test_team):
        """Test that Ghost Team catches issues main team missed."""
        # Main team completed work (simulated by setup_test_team)
        # Code has SQL injection but main team didn't catch it

        # Ghost Team review
        deliverables = collect_deliverables(setup_test_team)
        code_content = Path(f".wf-agentteams/teams/{setup_test_team}/deliverables/api.py").read_text()

        # Ghost Team's security auditor would detect this
        assert "f\"SELECT" in code_content  # Vulnerable string formatting
        assert "db.execute(sql)" in code_content

        # This represents the value of fresh-eyes review


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_nonexistent_team(self):
        """Should handle nonexistent team gracefully."""
        should_spawn, reason = should_spawn_ghost_team("nonexistent-team")

        # Should not crash, may return False or handle gracefully
        assert isinstance(should_spawn, bool)

    def test_empty_findings(self, test_ghost_team_id):
        """Should handle ghost team with no findings."""
        team_dir = Path(f".wf-agentteams/teams/{test_ghost_team_id}")
        team_dir.mkdir(parents=True, exist_ok=True)
        (team_dir / "tickets").mkdir(exist_ok=True)

        findings = aggregate_ghost_findings(test_ghost_team_id)

        assert findings["summary"]["total_issues"] == 0
        assert findings["summary"]["pass_rate"] == 100.0

        # Cleanup
        shutil.rmtree(team_dir)


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

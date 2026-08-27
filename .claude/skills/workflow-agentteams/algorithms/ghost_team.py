"""
Ghost Team Adversarial Review System

Independent QA/security audit team that spawns before final delivery
to catch bugs, security issues, and quality problems the main team missed.

Ghost Team has NO visibility into main team's process - only sees deliverables.
This provides fresh-eyes review that familiar eyes miss.

Spawns at 90% progress or on explicit /ghost-review command.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from ticket_system import (
    create_ticket,
    list_tickets,
    load_ticket,
    _get_team_dir,
    _utc_now
)


class GhostSeverity:
    """Ghost Team finding severity levels."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


def should_spawn_ghost_team(team_id: str) -> Tuple[bool, str]:
    """
    Determine if Ghost Team should spawn.

    Triggers:
    - Main team progress >= 90%
    - User explicit command: /ghost-review
    - High-risk project (security-sensitive, production deployment)

    Args:
        team_id: Main team identifier

    Returns:
        (should_spawn, reason)
    """
    work_state = load_work_state(team_id)
    manifest = load_manifest(team_id)

    # Check progress trigger
    overall_progress = work_state.get('overall_progress', 0.0)
    if overall_progress >= 0.90:
        return (True, "Main team 90%+ complete - final quality gate")

    # Check risk level from manifest
    project_context = manifest.get('client_context', {})
    if is_high_risk_project(project_context):
        return (True, "High-risk project requires independent review")

    return (False, "Ghost Team not yet needed")


def spawn_ghost_team(main_team_id: str, review_scope: str = "full") -> str:
    """
    Spawn independent Ghost Team.

    Ghost Team composition:
    - 1 Security Auditor (Opus) - looks for vulns, auth issues, injection attacks
    - 1 Bug Hunter (Sonnet) - adversarial testing, edge cases, error paths
    - 1 Quality Reviewer (Sonnet) - code quality, performance, maintainability

    Ghost Team gets:
    - Deliverables only (no tickets, scratchpads, or process artifacts)
    - Original requirements (from discovery phase)
    - No context on HOW things were built

    Args:
        main_team_id: Main team identifier
        review_scope: Scope of review (full/security/quality)

    Returns:
        ghost_team_id
    """
    print(f"👻 Spawning Ghost Team for {main_team_id}...")

    # Create ghost team ID
    ghost_team_id = f"ghost-{main_team_id}"

    # Load main team deliverables
    deliverables = collect_deliverables(main_team_id)

    # Load original requirements (from Phase -1 discovery)
    requirements = load_discovery_context(main_team_id)

    # Create Ghost Team directory structure
    _create_ghost_team_dirs(ghost_team_id)

    # Prepare Ghost Team context (NO main team process info)
    ghost_context = {
        "review_type": "adversarial_audit",
        "main_team_id": main_team_id,
        "deliverables": deliverables,
        "requirements": requirements,
        "review_scope": review_scope,
        "isolation": True,  # No access to main team internals
        "spawned_at": _utc_now()
    }

    # Save ghost team manifest
    _save_ghost_manifest(ghost_team_id, ghost_context)

    # Spawn 3 specialized reviewers
    print("  Spawning Security Auditor (Opus)...")
    spawn_security_auditor(ghost_team_id, deliverables, requirements)

    print("  Spawning Bug Hunter (Sonnet)...")
    spawn_bug_hunter(ghost_team_id, deliverables, requirements)

    print("  Spawning Quality Reviewer (Sonnet)...")
    spawn_quality_reviewer(ghost_team_id, deliverables, requirements)

    # Log Ghost Team spawn
    log_ghost_team_spawn(main_team_id, ghost_team_id)

    print(f"✅ Ghost Team {ghost_team_id} spawned")

    return ghost_team_id


def spawn_security_auditor(
    ghost_team_id: str,
    deliverables: Dict,
    requirements: Dict
) -> str:
    """
    Spawn Security Auditor (Opus).

    Focus areas:
    - Authentication/authorization flaws
    - Injection vulnerabilities (SQL, XSS, command)
    - Secrets exposure (hardcoded keys, tokens in code)
    - OWASP Top 10
    - Sensitive data handling

    Args:
        ghost_team_id: Ghost team identifier
        deliverables: Collected deliverables
        requirements: Original requirements

    Returns:
        agent_id
    """
    agent_id = f"ghost-security-auditor"

    prompt = f"""
# Role: Security Auditor (Ghost Team - Adversarial Review)

You are conducting an independent security audit of deliverables.
Your job is to find security vulnerabilities that could be exploited.

## Deliverables to Review

{format_deliverables(deliverables)}

## Original Requirements

{format_requirements(requirements)}

## Your Mission

Find security vulnerabilities in these deliverables.

## Focus Areas

1. **Authentication/Authorization**
   - Any bypasses? Weak checks?
   - Session management issues?
   - Role-based access control flaws?

2. **Injection Attacks**
   - SQL injection vulnerabilities?
   - Cross-site scripting (XSS)?
   - Command injection?
   - LDAP/XML/NoSQL injection?

3. **Secrets Management**
   - Hardcoded keys, tokens, credentials in code?
   - API keys in version control?
   - Sensitive data in logs?

4. **OWASP Top 10**
   - Check all categories systematically
   - Broken access control
   - Cryptographic failures
   - Insecure design
   - Security misconfiguration

5. **Data Validation**
   - Untrusted input handled safely?
   - Boundary checks?
   - Type validation?

## Your Approach

- **Assume adversarial mindset** (attacker POV)
- Look for edge cases and error paths
- Check what happens with malicious input
- No access to how it was built - only what was delivered
- Think like a penetration tester

## Output Format

Create tickets in Ghost Team system using this format:

**Ticket ID:** GHOST-SEC-001, GHOST-SEC-002, etc.

For each finding:

```
Title: [Brief issue description]
Severity: CRITICAL | HIGH | MEDIUM | LOW
Category: [Auth/Injection/Secrets/etc.]

Description:
[What's wrong - be specific]

Exploit Scenario:
[How an attacker could trigger this]

Impact:
[What could happen - data breach, privilege escalation, etc.]

Recommended Fix:
[How to fix it]

Affected Files:
- file1.py
- file2.js
```

## Severity Guidelines

- **CRITICAL**: Remote code execution, authentication bypass, data breach
- **HIGH**: Privilege escalation, SQL injection, stored XSS
- **MEDIUM**: Reflected XSS, CSRF, information disclosure
- **LOW**: Security headers missing, verbose error messages

## Instructions

1. Review all code files systematically
2. Create a ticket for EACH distinct vulnerability
3. Be thorough but fair
4. Focus on exploitable issues, not theoretical concerns
5. Provide actionable recommendations

Start your security audit now. You're protecting the client from real threats.
"""

    # In real implementation, this would spawn an agent via orchestrator
    # For now, we'll create a placeholder ticket for the agent's work
    create_ticket(
        team_id=ghost_team_id,
        title="Security Audit",
        description=prompt,
        assigned_to=agent_id,
        priority="urgent",
        ticket_id=f"{agent_id.upper()}-WORK"
    )

    return agent_id


def spawn_bug_hunter(
    ghost_team_id: str,
    deliverables: Dict,
    requirements: Dict
) -> str:
    """
    Spawn Bug Hunter (Sonnet).

    Focus areas:
    - Edge cases and boundary conditions
    - Error handling gaps
    - Race conditions
    - Resource leaks
    - Unexpected state combinations

    Args:
        ghost_team_id: Ghost team identifier
        deliverables: Collected deliverables
        requirements: Original requirements

    Returns:
        agent_id
    """
    agent_id = f"ghost-bug-hunter"

    prompt = f"""
# Role: Bug Hunter (Ghost Team - Adversarial Review)

You are hunting for bugs that the main team missed.
Your job is to break this code and find edge cases.

## Deliverables to Review

{format_deliverables(deliverables)}

## Original Requirements

{format_requirements(requirements)}

## Your Mission

Break this code. Find bugs through adversarial testing.

## Testing Strategies

1. **Weird Inputs**
   - Empty strings, null, undefined
   - Negative numbers, zero, MAX_INT
   - Very large inputs (1GB string, 10M array)
   - Special characters (@#$%^&*(){{}}[]|\\/<>?)
   - Unicode, emojis, RTL characters

2. **Error Paths**
   - What if API call fails?
   - What if disk is full?
   - What if network times out?
   - What if database connection drops?
   - What if user cancels mid-operation?

3. **Race Conditions**
   - Concurrent access to shared resources
   - Multiple users editing same data
   - Async operations completing in wrong order

4. **Resource Leaks**
   - File handles not closed
   - Database connections not released
   - Memory not freed
   - Event listeners not removed

5. **Boundary Conditions**
   - Off-by-one errors
   - Array index out of bounds
   - Integer overflow/underflow
   - Max limits (pagination, file size, etc.)

6. **State Combinations**
   - What if user is logged out mid-session?
   - What if config file is missing?
   - What if dependency service is down?

## Output Format

Create tickets using this format:

**Ticket ID:** GHOST-BUG-001, GHOST-BUG-002, etc.

For each bug:

```
Title: [Brief bug description]
Severity: CRITICAL | HIGH | MEDIUM | LOW

Steps to Reproduce:
1. Do X
2. Then Y
3. Observe Z

Expected Behavior:
[What should happen]

Actual Behavior:
[What actually happens]

Impact:
[Crash, data loss, poor UX, etc.]

Suggested Fix:
[How to fix it]

Affected Files:
- file1.py:123
- file2.js:456
```

## Severity Guidelines

- **CRITICAL**: Data loss, system crash, security impact
- **HIGH**: Feature unusable, frequent occurrence
- **MEDIUM**: Workaround exists, edge case
- **LOW**: Rare occurrence, cosmetic issue

## Instructions

1. Test each component systematically
2. Try to make things fail
3. Document reproduction steps clearly
4. Create separate ticket for each distinct bug
5. Be creative - think like a user who does everything wrong

Start your bug hunt now. Break this code!
"""

    create_ticket(
        team_id=ghost_team_id,
        title="Bug Hunting",
        description=prompt,
        assigned_to=agent_id,
        priority="urgent",
        ticket_id=f"{agent_id.upper()}-WORK"
    )

    return agent_id


def spawn_quality_reviewer(
    ghost_team_id: str,
    deliverables: Dict,
    requirements: Dict
) -> str:
    """
    Spawn Quality Reviewer (Sonnet).

    Focus areas:
    - Code quality and maintainability
    - Performance bottlenecks
    - Technical debt
    - Documentation gaps
    - Test coverage

    Args:
        ghost_team_id: Ghost team identifier
        deliverables: Collected deliverables
        requirements: Original requirements

    Returns:
        agent_id
    """
    agent_id = f"ghost-quality-reviewer"

    prompt = f"""
# Role: Quality Reviewer (Ghost Team)

You are assessing code quality and maintainability.
Your job is to identify issues that will cause pain in production or maintenance.

## Deliverables to Review

{format_deliverables(deliverables)}

## Original Requirements

{format_requirements(requirements)}

## Your Mission

Assess production-readiness from quality perspective.

## Review Checklist

### 1. Code Quality

- **Readability**
  - Clear naming conventions?
  - Consistent style?
  - Comments where needed?

- **Complexity**
  - Any functions >50 lines?
  - Nested loops/conditionals >3 levels?
  - Cyclomatic complexity >10?

- **Duplication**
  - Copy-pasted code blocks?
  - Similar logic repeated?

- **Magic Values**
  - Hardcoded numbers/strings?
  - Should be constants/config?

### 2. Performance

- **Algorithms**
  - O(n²) where O(n) possible?
  - Unnecessary loops?
  - Inefficient data structures?

- **Database**
  - N+1 query problems?
  - Missing indexes?
  - Unoptimized queries?

- **Memory**
  - Large objects in memory?
  - Memory leaks?
  - Caching opportunities?

- **Network**
  - Too many API calls?
  - Missing batching?
  - No request caching?

### 3. Maintainability

- **Documentation**
  - README clear?
  - API docs exist?
  - Complex logic explained?

- **Error Messages**
  - Helpful for debugging?
  - Include context?
  - User-friendly?

- **Logging**
  - Sufficient for production debugging?
  - Appropriate log levels?
  - No sensitive data logged?

- **Configuration**
  - Externalized from code?
  - Environment-specific?
  - Documented?

### 4. Testing

- **Coverage**
  - Critical paths tested?
  - Edge cases covered?
  - Error paths tested?

- **Test Quality**
  - Tests meaningful?
  - Tests maintainable?
  - Integration tests exist?

- **Missing Tests**
  - What should be tested but isn't?

### 5. Architecture

- **Separation of Concerns**
  - Layers properly separated?
  - Dependencies managed?

- **Scalability**
  - Will this scale to 10x load?
  - Bottlenecks?

- **Resilience**
  - Graceful degradation?
  - Circuit breakers?
  - Retry logic?

## Output Format

Create tickets using this format:

**Ticket ID:** GHOST-QUAL-001, GHOST-QUAL-002, etc.

For each issue:

```
Title: [Brief issue description]
Severity: HIGH | MEDIUM | LOW
Category: [Performance/Maintainability/Testing/etc.]

Description:
[What's the issue - be specific]

Impact:
[Why this matters - production pain, tech debt, etc.]

Recommended Improvement:
[How to address it]

Affected Files:
- file1.py:100-150
- file2.js
```

## Severity Guidelines

- **HIGH**: Performance bottleneck, missing critical tests, major maintainability issue
- **MEDIUM**: Code smells, minor performance issue, documentation gaps
- **LOW**: Style inconsistency, minor refactoring opportunity

## Instructions

1. Review code systematically
2. Focus on issues that matter in production
3. Be constructive - not just criticism
4. Provide actionable recommendations
5. Consider team velocity vs. perfection trade-off

Start your quality review now. Help make this production-ready.
"""

    create_ticket(
        team_id=ghost_team_id,
        title="Quality Review",
        description=prompt,
        assigned_to=agent_id,
        priority="urgent",
        ticket_id=f"{agent_id.upper()}-WORK"
    )

    return agent_id


def collect_deliverables(main_team_id: str) -> Dict:
    """
    Collect all deliverables from main team.

    Ghost Team only sees final deliverables - no tickets, scratchpads,
    or process artifacts. This ensures fresh-eyes review.

    Args:
        main_team_id: Main team identifier

    Returns:
        Dictionary with categorized deliverables:
        {
            "code_files": [...],
            "documentation": [...],
            "tests": [...],
            "config": [...],
            "database": [...]
        }
    """
    team_dir = _get_team_dir(main_team_id)
    deliverables_dir = team_dir / "deliverables"

    deliverables = {
        "code_files": [],
        "documentation": [],
        "tests": [],
        "config": [],
        "database": []
    }

    if not deliverables_dir.exists():
        return deliverables

    # Scan deliverables directory recursively
    for root, dirs, files in os.walk(deliverables_dir):
        for filename in files:
            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, deliverables_dir)

            # Categorize by file type
            if filename.endswith(('.py', '.js', '.ts', '.java', '.go', '.rb', '.php', '.cs', '.cpp', '.c', '.h')):
                if 'test' in filename.lower() or 'spec' in filename.lower():
                    deliverables["tests"].append(rel_path)
                else:
                    deliverables["code_files"].append(rel_path)

            elif filename.endswith(('.md', '.txt', '.pdf', '.rst', '.adoc')):
                deliverables["documentation"].append(rel_path)

            elif filename.endswith(('.json', '.yaml', '.yml', '.toml', '.ini', '.env.example', '.xml')):
                deliverables["config"].append(rel_path)

            elif filename.endswith(('.sql', '.migration', '.ddl')):
                deliverables["database"].append(rel_path)

    return deliverables


def load_discovery_context(main_team_id: str) -> Dict:
    """
    Load original requirements from Phase -1 discovery.

    Args:
        main_team_id: Main team identifier

    Returns:
        Discovery context dictionary
    """
    team_dir = _get_team_dir(main_team_id)
    discovery_path = team_dir / "discovery.json"

    if discovery_path.exists():
        with open(discovery_path) as f:
            return json.load(f)

    return {
        "scope": "Requirements not available",
        "deliverables": [],
        "constraints": []
    }


def aggregate_ghost_findings(ghost_team_id: str) -> Dict:
    """
    Aggregate all Ghost Team findings.

    Args:
        ghost_team_id: Ghost team identifier

    Returns:
        Dictionary with categorized findings:
        {
            "security": [...],
            "bugs": [...],
            "quality": [...],
            "summary": {...}
        }
    """
    ghost_tickets = list_tickets(ghost_team_id)

    findings = {
        "security": [],
        "bugs": [],
        "quality": []
    }

    # Categorize tickets by prefix
    for ticket in ghost_tickets:
        ticket_id = ticket['ticket_id']

        # Skip the work assignment tickets
        if ticket_id.endswith('-WORK'):
            continue

        if ticket_id.startswith('GHOST-SEC'):
            findings["security"].append(ticket)
        elif ticket_id.startswith('GHOST-BUG'):
            findings["bugs"].append(ticket)
        elif ticket_id.startswith('GHOST-QUAL'):
            findings["quality"].append(ticket)

    # Calculate summary statistics
    all_findings = findings["security"] + findings["bugs"] + findings["quality"]

    findings["summary"] = {
        "total_issues": len(all_findings),
        "critical": len([t for t in all_findings if t.get('priority') == 'critical' or 'CRITICAL' in str(t.get('description', ''))]),
        "high": len([t for t in all_findings if t.get('priority') == 'high' or 'HIGH' in str(t.get('description', ''))]),
        "medium": len([t for t in all_findings if t.get('priority') == 'medium' or 'MEDIUM' in str(t.get('description', ''))]),
        "low": len([t for t in all_findings if t.get('priority') == 'low' or 'LOW' in str(t.get('description', ''))]),
        "security_count": len(findings["security"]),
        "bug_count": len(findings["bugs"]),
        "quality_count": len(findings["quality"]),
        "pass_rate": calculate_pass_rate(findings)
    }

    return findings


def calculate_pass_rate(findings: Dict) -> float:
    """
    Calculate quality pass rate (0-100).

    Scoring:
    - Any critical issue = 0% (fail)
    - Each high issue = -20%
    - Each medium issue = -5%
    - Each low issue = -1%

    Args:
        findings: Findings dictionary

    Returns:
        Pass rate percentage (0-100)
    """
    summary = findings.get("summary", {})

    critical = summary.get("critical", 0)
    high = summary.get("high", 0)
    medium = summary.get("medium", 0)
    low = summary.get("low", 0)

    # Fail if any critical issues
    if critical > 0:
        return 0.0

    # Start at 100% and deduct
    score = 100.0
    score -= high * 20
    score -= medium * 5
    score -= low * 1

    return max(0.0, score)


def generate_ghost_report(main_team_id: str, ghost_team_id: str) -> str:
    """
    Generate final Ghost Team report.

    Format:
    - Executive summary
    - Critical issues (must fix)
    - High priority issues
    - Recommendations
    - Pass/fail verdict

    Args:
        main_team_id: Main team identifier
        ghost_team_id: Ghost team identifier

    Returns:
        Path to generated report
    """
    findings = aggregate_ghost_findings(ghost_team_id)
    manifest = load_manifest(main_team_id)

    report = f"""# Ghost Team Review Report

**Main Team**: {main_team_id}
**Project**: {manifest.get('project_name', 'Unknown')}
**Review Date**: {_utc_now()}
**Reviewers**: Security Auditor, Bug Hunter, Quality Reviewer

---

## Executive Summary

The Ghost Team conducted an independent adversarial review of deliverables with no visibility into the development process. This report presents findings from fresh-eyes review focused on security, bugs, and quality.

### Findings Overview

- **Total Issues Found**: {findings['summary']['total_issues']}
- **Critical**: {findings['summary']['critical']} 🔴
- **High**: {findings['summary']['high']} 🟠
- **Medium**: {findings['summary']['medium']} 🟡
- **Low**: {findings['summary']['low']} 🟢

### Category Breakdown

- **Security Issues**: {findings['summary']['security_count']}
- **Bugs**: {findings['summary']['bug_count']}
- **Quality Issues**: {findings['summary']['quality_count']}

### Quality Pass Rate

**{findings['summary']['pass_rate']:.1f}%**

---

## Verdict

{generate_verdict(findings)}

---

## Critical Issues (Must Fix Before Delivery)

{format_critical_issues(findings)}

---

## High Priority Issues

{format_high_issues(findings)}

---

## Medium & Low Priority Issues

{format_medium_low_issues(findings)}

---

## Recommendations

{generate_recommendations(findings)}

---

## Next Steps

1. **Address all CRITICAL issues immediately** - these are blockers
2. **Plan fixes for HIGH issues** - should be addressed before production
3. **Triage MEDIUM/LOW issues** - prioritize based on business impact
4. **Re-review after fixes** - optional second Ghost Team pass

---

## Review Methodology

This independent review was conducted by:

- **Security Auditor (Opus)**: Penetration testing mindset, OWASP Top 10 focus
- **Bug Hunter (Sonnet)**: Adversarial testing, edge cases, error paths
- **Quality Reviewer (Sonnet)**: Code quality, performance, maintainability

Ghost Team had access to:
- ✅ Final deliverables (code, docs, config)
- ✅ Original requirements
- ❌ Development process, tickets, or team discussions

This isolation ensures fresh-eyes review catches what familiar eyes miss.

---

*This report was generated by an independent adversarial review team.*
"""

    # Save report
    team_dir = _get_team_dir(main_team_id)
    report_path = team_dir / "GHOST_REVIEW_REPORT.md"
    report_path.write_text(report)

    print(f"📄 Ghost Team report saved: {report_path}")

    return str(report_path)


def generate_verdict(findings: Dict) -> str:
    """
    Generate pass/fail verdict based on findings.

    Args:
        findings: Findings dictionary

    Returns:
        Verdict string with emoji and explanation
    """
    summary = findings['summary']

    if summary['critical'] > 0:
        return f"""❌ **FAIL** - Critical Issues Found

**{summary['critical']} critical issue(s)** must be resolved before delivery.

These represent serious security vulnerabilities, data loss risks, or system-breaking bugs that could severely impact users or the business.

**Action Required**: Fix all critical issues and request re-review."""

    elif summary['high'] > 5:
        return f"""⚠️ **CONDITIONAL PASS** - Multiple High-Priority Issues

**{summary['high']} high-priority issues** should be addressed before production deployment.

While not immediately critical, these issues could cause significant problems in production and should be fixed or explicitly accepted as known risks.

**Recommendation**: Fix high-priority issues or create mitigation plan."""

    elif summary['high'] > 0:
        return f"""⚠️ **PASS WITH WARNINGS** - Some High-Priority Issues

**{summary['high']} high-priority issue(s)** identified.

Deliverables are acceptable for delivery, but these issues should be tracked and addressed in near-term.

**Recommendation**: Create backlog items for high-priority issues."""

    elif summary['pass_rate'] >= 90:
        return f"""✅ **PASS** - Excellent Quality

Deliverables meet quality standards with minimal issues found.

**Pass Rate**: {summary['pass_rate']:.1f}%

Great work! Address remaining medium/low issues as time permits."""

    elif summary['pass_rate'] >= 70:
        return f"""✅ **PASS** - Good Quality

Deliverables meet acceptable quality standards.

**Pass Rate**: {summary['pass_rate']:.1f}%

Consider addressing identified medium-priority issues to improve production readiness."""

    else:
        return f"""⚠️ **PASS WITH WARNINGS** - Quality Concerns

Multiple medium/low priority issues identified.

**Pass Rate**: {summary['pass_rate']:.1f}%

While not blocking delivery, the volume of issues suggests increased maintenance burden."""


def format_critical_issues(findings: Dict) -> str:
    """
    Format critical issues for report.

    Args:
        findings: Findings dictionary

    Returns:
        Formatted markdown string
    """
    all_findings = findings["security"] + findings["bugs"] + findings["quality"]
    critical = [t for t in all_findings if 'CRITICAL' in str(t.get('description', ''))]

    if not critical:
        return "*No critical issues found.* ✅"

    output = []
    for i, ticket in enumerate(critical, 1):
        output.append(f"### {i}. {ticket['title']} ({ticket['ticket_id']})")
        output.append(f"\n**Priority**: 🔴 CRITICAL")
        output.append(f"\n**Category**: {_extract_category(ticket)}")
        output.append(f"\n{_extract_description(ticket)}")
        output.append("\n---\n")

    return '\n'.join(output)


def format_high_issues(findings: Dict) -> str:
    """
    Format high priority issues for report.

    Args:
        findings: Findings dictionary

    Returns:
        Formatted markdown string
    """
    all_findings = findings["security"] + findings["bugs"] + findings["quality"]
    high = [t for t in all_findings if 'HIGH' in str(t.get('description', '')) and 'CRITICAL' not in str(t.get('description', ''))]

    if not high:
        return "*No high priority issues found.* ✅"

    output = []
    for i, ticket in enumerate(high, 1):
        output.append(f"### {i}. {ticket['title']} ({ticket['ticket_id']})")
        output.append(f"\n**Priority**: 🟠 HIGH")
        output.append(f"\n**Category**: {_extract_category(ticket)}")
        output.append(f"\n{_extract_description(ticket)[:500]}...")  # Truncate for brevity
        output.append("\n---\n")

    return '\n'.join(output)


def format_medium_low_issues(findings: Dict) -> str:
    """
    Format medium and low priority issues for report.

    Args:
        findings: Findings dictionary

    Returns:
        Formatted markdown string
    """
    all_findings = findings["security"] + findings["bugs"] + findings["quality"]
    medium_low = [
        t for t in all_findings
        if ('MEDIUM' in str(t.get('description', '')) or 'LOW' in str(t.get('description', '')))
        and 'HIGH' not in str(t.get('description', ''))
        and 'CRITICAL' not in str(t.get('description', ''))
    ]

    if not medium_low:
        return "*No medium or low priority issues found.* ✅"

    output = [f"Found {len(medium_low)} medium/low priority issues:\n"]

    for ticket in medium_low:
        priority_emoji = "🟡" if "MEDIUM" in str(ticket.get('description', '')) else "🟢"
        output.append(f"- {priority_emoji} **{ticket['title']}** ({ticket['ticket_id']})")

    output.append("\n*See individual tickets for details.*")

    return '\n'.join(output)


def generate_recommendations(findings: Dict) -> str:
    """
    Generate recommendations based on findings.

    Args:
        findings: Findings dictionary

    Returns:
        Formatted markdown string with recommendations
    """
    summary = findings['summary']
    recommendations = []

    # Security recommendations
    if summary['security_count'] > 0:
        recommendations.append("""
### Security

- Conduct security training for development team
- Implement automated security scanning (SAST/DAST) in CI/CD
- Establish security review process for all code changes
- Consider penetration testing before production deployment
""")

    # Bug recommendations
    if summary['bug_count'] > 3:
        recommendations.append("""
### Quality Assurance

- Increase test coverage, especially for edge cases
- Add error path testing to test suite
- Implement property-based testing for complex logic
- Add stress testing for performance-critical paths
""")

    # Code quality recommendations
    if summary['quality_count'] > 5:
        recommendations.append("""
### Code Quality

- Establish code review checklist
- Configure linting and static analysis tools
- Set up automated code quality gates in CI/CD
- Consider refactoring high-complexity areas
- Improve documentation for complex components
""")

    # General recommendations
    recommendations.append("""
### General

- Fix critical and high-priority issues before production
- Track medium/low issues in backlog for future sprints
- Consider implementing Ghost Team review for all major releases
- Share findings with team as learning opportunity
""")

    return '\n'.join(recommendations)


# Helper functions

def _create_ghost_team_dirs(ghost_team_id: str):
    """Create directory structure for ghost team."""
    ghost_dir = Path(f".wf-agentteams/teams/{ghost_team_id}")
    (ghost_dir / "tickets").mkdir(parents=True, exist_ok=True)
    (ghost_dir / "scratchpads").mkdir(parents=True, exist_ok=True)
    (ghost_dir / "findings").mkdir(parents=True, exist_ok=True)


def _save_ghost_manifest(ghost_team_id: str, context: Dict):
    """Save ghost team manifest."""
    ghost_dir = Path(f".wf-agentteams/teams/{ghost_team_id}")
    manifest_path = ghost_dir / "ghost-manifest.json"

    with open(manifest_path, 'w') as f:
        json.dump(context, f, indent=2)


def log_ghost_team_spawn(main_team_id: str, ghost_team_id: str):
    """Log ghost team spawn event."""
    team_dir = _get_team_dir(main_team_id)
    log_path = team_dir / "ghost-team-log.json"

    log_entry = {
        "ghost_team_id": ghost_team_id,
        "spawned_at": _utc_now(),
        "status": "active"
    }

    with open(log_path, 'w') as f:
        json.dump(log_entry, f, indent=2)


def load_work_state(team_id: str) -> Dict:
    """Load team work state."""
    team_dir = _get_team_dir(team_id)
    work_state_path = team_dir / "work-state.json"

    if work_state_path.exists():
        with open(work_state_path) as f:
            return json.load(f)

    return {"overall_progress": 0.0}


def load_manifest(team_id: str) -> Dict:
    """Load team manifest."""
    team_dir = _get_team_dir(team_id)
    manifest_path = team_dir / "team-manifest.json"

    if manifest_path.exists():
        with open(manifest_path) as f:
            return json.load(f)

    return {"project_name": "Unknown", "client_context": {}}


def is_high_risk_project(project_context: Dict) -> bool:
    """
    Check if project is high-risk (security-sensitive, production).

    Args:
        project_context: Project context from manifest

    Returns:
        True if high-risk
    """
    keywords = [
        'security', 'authentication', 'payment', 'financial',
        'healthcare', 'hipaa', 'pci', 'production', 'customer-facing',
        'sensitive', 'confidential', 'encryption'
    ]

    context_str = json.dumps(project_context).lower()

    return any(keyword in context_str for keyword in keywords)


def format_deliverables(deliverables: Dict) -> str:
    """Format deliverables for agent prompt."""
    output = []

    for category, files in deliverables.items():
        if files:
            output.append(f"**{category.replace('_', ' ').title()}**:")
            for filepath in files[:10]:  # Limit to 10 per category
                output.append(f"  - {filepath}")
            if len(files) > 10:
                output.append(f"  - ... and {len(files) - 10} more files")
            output.append("")

    if not any(deliverables.values()):
        return "_No deliverables found_"

    return '\n'.join(output)


def format_requirements(requirements: Dict) -> str:
    """Format requirements for agent prompt."""
    if not requirements or requirements.get("scope") == "Requirements not available":
        return "_Original requirements not available - review deliverables independently_"

    output = []

    if "scope" in requirements:
        output.append(f"**Scope**: {requirements['scope']}")

    if "deliverables" in requirements:
        output.append("\n**Expected Deliverables**:")
        for item in requirements['deliverables']:
            output.append(f"  - {item}")

    if "constraints" in requirements:
        output.append("\n**Constraints**:")
        for item in requirements['constraints']:
            output.append(f"  - {item}")

    return '\n'.join(output)


def _extract_category(ticket: Dict) -> str:
    """Extract category from ticket."""
    ticket_id = ticket['ticket_id']
    if 'SEC' in ticket_id:
        return "Security"
    elif 'BUG' in ticket_id:
        return "Bug"
    elif 'QUAL' in ticket_id:
        return "Quality"
    return "Other"


def _extract_description(ticket: Dict) -> str:
    """Extract description from ticket, truncating if needed."""
    desc = ticket.get('description', '')

    # Try to extract just the description section, not the whole prompt
    if '## Your Mission' in desc:
        desc = desc.split('## Your Mission')[0]

    return desc.strip()[:1000]  # Max 1000 chars

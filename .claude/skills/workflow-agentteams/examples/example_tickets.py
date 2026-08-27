"""
Example script demonstrating ticket system usage.

Creates 3 example tickets in different states to show the system in action.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ticket_system import (
    create_ticket,
    update_ticket_status,
    add_work_log_entry,
    add_finding,
    add_deliverable,
    create_scratchpad,
    append_to_scratchpad,
)


def create_example_tickets():
    """Create example tickets demonstrating different states."""

    team_id = "team-example-001"

    # Example 1: IN_PROGRESS ticket with work logs and findings
    print("Creating Example 1: Database Optimization (IN_PROGRESS)...")
    ticket1 = create_ticket(
        team_id,
        title="Database Query Optimization",
        description="Analyze database queries for /users endpoint. Find slow queries, missing indexes.",
        assigned_to="agent-database-optimizer",
        priority="high"
    )

    # Update to IN_PROGRESS
    update_ticket_status(team_id, ticket1["ticket_id"], "IN_PROGRESS", "Started analysis")

    # Add work log entries
    add_work_log_entry(team_id, ticket1["ticket_id"],
                       "Reviewed codebase, found 12 queries hitting endpoint")
    add_work_log_entry(team_id, ticket1["ticket_id"],
                       "Identified 3 potential bottlenecks")
    add_work_log_entry(team_id, ticket1["ticket_id"],
                       "Found N+1 problem in User.posts loading")

    # Add findings
    add_finding(team_id, ticket1["ticket_id"],
                "Missing index on posts.user_id causes 850ms query time")
    add_finding(team_id, ticket1["ticket_id"],
                "Expected improvement: 850ms → 80ms (91% faster)")

    # Add deliverables
    add_deliverable(team_id, ticket1["ticket_id"],
                    "✅ Analysis report: deliverables/db-optimization.md")
    add_deliverable(team_id, ticket1["ticket_id"],
                    "✅ Migration scripts: deliverables/add_indexes.sql")

    # Create scratchpad for agent
    create_scratchpad(team_id, "agent-database-optimizer")
    append_to_scratchpad(team_id, "agent-database-optimizer",
                         "Looking at /users endpoint performance")
    append_to_scratchpad(team_id, "agent-database-optimizer",
                         "Found slow query in users_controller.rb:42 takes 850ms")
    append_to_scratchpad(team_id, "agent-database-optimizer",
                         "AHA! Missing index on posts.user_id, that's the problem")

    print(f"✅ Created {ticket1['ticket_id']}")

    # Example 2: BLOCKED ticket with dependencies
    print("\nCreating Example 2: API Integration (BLOCKED)...")

    # First create dependency
    dep_ticket = create_ticket(
        team_id,
        title="Authentication Module",
        description="Build OAuth2 authentication system",
        assigned_to="agent-security",
        priority="high"
    )
    update_ticket_status(team_id, dep_ticket["ticket_id"], "IN_PROGRESS",
                         "Building auth system")

    # Then create blocked ticket
    ticket2 = create_ticket(
        team_id,
        title="Payment API Integration",
        description="Integrate Stripe payment API. Requires authentication to be ready.",
        assigned_to="agent-payments",
        depends_on=[dep_ticket["ticket_id"]],
        priority="high"
    )

    update_ticket_status(team_id, ticket2["ticket_id"], "IN_PROGRESS",
                         "Started integration work")
    update_ticket_status(team_id, ticket2["ticket_id"], "BLOCKED",
                         f"Waiting on {dep_ticket['ticket_id']} - need auth tokens")

    add_work_log_entry(team_id, ticket2["ticket_id"],
                       "Reviewed Stripe API documentation")
    add_work_log_entry(team_id, ticket2["ticket_id"],
                       "Prepared test environment with Stripe sandbox")

    print(f"✅ Created {ticket2['ticket_id']} (blocked by {dep_ticket['ticket_id']})")

    # Example 3: DONE ticket with complete work trail
    print("\nCreating Example 3: User Registration (DONE)...")
    ticket3 = create_ticket(
        team_id,
        title="User Registration Flow",
        description="Implement user registration with email verification",
        assigned_to="agent-backend-dev",
        priority="medium"
    )

    # Full workflow
    update_ticket_status(team_id, ticket3["ticket_id"], "IN_PROGRESS",
                         "Starting implementation")

    add_work_log_entry(team_id, ticket3["ticket_id"],
                       "Created User model with validations")
    add_work_log_entry(team_id, ticket3["ticket_id"],
                       "Added email verification token generation")
    add_work_log_entry(team_id, ticket3["ticket_id"],
                       "Implemented verification email sending")

    update_ticket_status(team_id, ticket3["ticket_id"], "REVIEW",
                         "Ready for code review")

    add_work_log_entry(team_id, ticket3["ticket_id"],
                       "Code review feedback: add rate limiting")

    update_ticket_status(team_id, ticket3["ticket_id"], "IN_PROGRESS",
                         "Addressing review feedback")

    add_work_log_entry(team_id, ticket3["ticket_id"],
                       "Added rate limiting: 5 registration attempts per hour")

    update_ticket_status(team_id, ticket3["ticket_id"], "REVIEW",
                         "Re-submitted for review")

    update_ticket_status(team_id, ticket3["ticket_id"], "DONE",
                         "Approved and merged")

    add_finding(team_id, ticket3["ticket_id"],
                "Rate limiting prevents spam registration attacks")
    add_finding(team_id, ticket3["ticket_id"],
                "Email verification reduces fake accounts by ~80%")

    add_deliverable(team_id, ticket3["ticket_id"],
                    "✅ User registration endpoint: POST /api/users/register")
    add_deliverable(team_id, ticket3["ticket_id"],
                    "✅ Email verification endpoint: POST /api/users/verify")
    add_deliverable(team_id, ticket3["ticket_id"],
                    "✅ Tests: tests/user_registration_test.py (12 tests, all passing)")

    print(f"✅ Created {ticket3['ticket_id']}")

    print(f"\n{'='*60}")
    print(f"Example tickets created in: .wf-agentteams/teams/{team_id}/tickets/")
    print(f"{'='*60}")
    print(f"\nView tickets:")
    print(f"  • {ticket1['ticket_id']}: IN_PROGRESS (database optimization)")
    print(f"  • {dep_ticket['ticket_id']}: IN_PROGRESS (authentication)")
    print(f"  • {ticket2['ticket_id']}: BLOCKED (payment API)")
    print(f"  • {ticket3['ticket_id']}: DONE (user registration)")


if __name__ == "__main__":
    create_example_tickets()

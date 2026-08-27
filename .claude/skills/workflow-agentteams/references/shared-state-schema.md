# Shared State Schema

**Task description formats for coordination in workflow-agentteams.**

All spawned agents share state through Task descriptions. This document defines the exact JSON schemas for each shared state Task.

---

## Overview

Every team has these 5 Tasks for coordination:

1. **team-state** — Overall progress and status
2. **team-findings** — Discoveries from all agents
3. **team-decisions** — Key decisions made
4. **team-deliverables** — Outputs from each agent
5. **team-messages** — Inter-agent communication log

All agents MUST:
- Read these Tasks before each action
- Update relevant Tasks after discoveries or decisions
- Keep schemas consistent

---

## 1. team-state

**Purpose:** Track overall team progress and current phase

**Schema:**

```json
{
  "objective": "string - the task the team is working on",
  "phase": "string - current phase: executing|synthesizing|complete",
  "started_at": "string - ISO 8601 timestamp with timezone",
  "team_size": "number - count of spawned agents",
  "coordinator": "string - agent ID of coordinator, or null if peer-to-peer",
  "status": "string - active|blocked|complete",
  "last_updated": "string - ISO 8601 timestamp",
  "last_updated_by": "string - role name of last updater"
}
```

**Example:**

```json
{
  "objective": "Optimize API performance for /users endpoint",
  "phase": "executing",
  "started_at": "2026-02-20T15:30:00-08:00",
  "team_size": 5,
  "coordinator": "agent-abc123",
  "status": "active",
  "last_updated": "2026-02-20T15:45:00-08:00",
  "last_updated_by": "Coordinator"
}
```

**When to update:**
- Phase transitions (executing → synthesizing → complete)
- Status changes (active → blocked → active)
- Coordinator spawns additional agents (increment team_size)

**Who updates:**
- Coordinator (if hub-and-spoke)
- Meta-Architect (if peer-to-peer or other structures)
- Any agent that detects status change (e.g., team blocked)

---

## 2. team-findings

**Purpose:** Collect all discoveries and analysis results from agents

**Schema:**

```json
{
  "findings": [
    {
      "agent": "string - role name",
      "timestamp": "string - ISO 8601 timestamp",
      "type": "string - finding category",
      "content": "string - discovery description",
      "confidence": "string - high|medium|low",
      "evidence": ["string - file path, line number, or reference"],
      "related_to": "string - optional, links to other finding IDs"
    }
  ]
}
```

**Finding types (examples):**
- `performance_issue`
- `security_concern`
- `bug`
- `optimization_opportunity`
- `root_cause`
- `risk`
- `insight`
- `data_point`

**Example:**

```json
{
  "findings": [
    {
      "agent": "Database Analyst",
      "timestamp": "2026-02-20T15:35:00-08:00",
      "type": "performance_issue",
      "content": "N+1 query pattern in /users endpoint. Each user fetch triggers 10-15 additional queries for related data.",
      "confidence": "high",
      "evidence": [
        "logs/query.log:234",
        "profiler: 500ms spent on related queries",
        "code/api/users.ts:45-60"
      ]
    },
    {
      "agent": "Code Reviewer",
      "timestamp": "2026-02-20T15:38:00-08:00",
      "type": "root_cause",
      "content": "v2.5.0 deployment introduced connection management change that opens 10x more connections per request",
      "confidence": "high",
      "evidence": [
        "git diff v2.4.1..v2.5.0 src/db/connection.ts",
        "commit abc123: 'optimize connection pooling'"
      ],
      "related_to": "finding by Database Analyst"
    }
  ]
}
```

**When to update:**
- After completing analysis
- When discovering something significant
- When answering a QUESTION from another agent

**Best practices:**
- Append to array, don't overwrite
- Include timestamp for every entry
- Link related findings with `related_to`
- Provide specific evidence (not just "see logs")

---

## 3. team-decisions

**Purpose:** Record key decisions with rationale and approval

**Schema:**

```json
{
  "decisions": [
    {
      "decision_id": "string - unique ID like dec-001",
      "made_by": "string - role name",
      "timestamp": "string - ISO 8601 timestamp",
      "decision": "string - what was decided",
      "rationale": "string - why this decision",
      "approved_by": ["string - role names who approved"],
      "status": "string - approved|pending|rejected",
      "context": "string - optional, references findings or proposals"
    }
  ]
}
```

**Example:**

```json
{
  "decisions": [
    {
      "decision_id": "dec-001",
      "made_by": "Coordinator",
      "timestamp": "2026-02-20T15:40:00-08:00",
      "decision": "Add composite index on users table (email, created_at)",
      "rationale": "70% of queries filter by email, currently full table scan. Index will reduce query time from 500ms to ~50ms. Low risk, read-only optimization.",
      "approved_by": ["Database Analyst", "Code Reviewer"],
      "status": "approved",
      "context": "Based on finding by Database Analyst and proposal by Database Analyst"
    },
    {
      "decision_id": "dec-002",
      "made_by": "Coordinator",
      "timestamp": "2026-02-20T15:42:00-08:00",
      "decision": "Rejected rollback to v2.4.1",
      "rationale": "v2.4.1 had memory leak issue. Will use hotfix on v2.5.0 instead.",
      "approved_by": ["Coordinator"],
      "status": "approved",
      "context": "Alternative to Code Reviewer's rollback proposal"
    }
  ]
}
```

**When to update:**
- After Coordinator makes DECISION
- When proposal approved or rejected
- When direction changes

**Best practices:**
- Unique decision_id (dec-001, dec-002, ...)
- Include both approved and rejected decisions
- Reference context (which findings or proposals led to this)
- List who approved (for consensus tracking)

---

## 4. team-deliverables

**Purpose:** Track outputs from each agent

**Schema:**

```json
{
  "deliverables": [
    {
      "agent": "string - role name",
      "deliverable_type": "string - type of output",
      "content": "string - summary or file path",
      "location": "string - where to find full deliverable",
      "timestamp": "string - ISO 8601 timestamp",
      "status": "string - complete|in_progress",
      "size_estimate": "string - optional, e.g., '5 pages', '200 LOC'"
    }
  ]
}
```

**Deliverable types (examples):**
- `analysis_report`
- `code_change`
- `migration_script`
- `test_results`
- `documentation`
- `research_summary`
- `design_document`
- `configuration`

**Example:**

```json
{
  "deliverables": [
    {
      "agent": "Database Analyst",
      "deliverable_type": "analysis_report",
      "content": "Performance analysis report: identified 3 high-impact optimizations, estimated 60% latency reduction",
      "location": "docs/performance-analysis-2026-02-20.md",
      "timestamp": "2026-02-20T15:45:00-08:00",
      "status": "complete",
      "size_estimate": "3 pages"
    },
    {
      "agent": "Implementation Engineer",
      "deliverable_type": "migration_script",
      "content": "Database migration to add composite index on users(email, created_at)",
      "location": "migrations/20260220_add_user_email_index.sql",
      "timestamp": "2026-02-20T15:50:00-08:00",
      "status": "complete",
      "size_estimate": "15 LOC"
    },
    {
      "agent": "Validator",
      "deliverable_type": "test_results",
      "content": "Performance validation: query time reduced from 500ms to 45ms (91% improvement)",
      "location": "test-results/performance-validation-2026-02-20.txt",
      "timestamp": "2026-02-20T15:55:00-08:00",
      "status": "complete",
      "size_estimate": "benchmark data"
    }
  ]
}
```

**When to update:**
- When deliverable is ready (send COMPLETE message at same time)
- Can mark `in_progress` for long-running work
- Update status to `complete` when finished

**Best practices:**
- Include file path in `location` (write file first, then log here)
- Brief summary in `content` (not full output)
- Timestamp when deliverable completed
- Link deliverable to relevant findings or decisions in content

---

## 5. team-messages

**Purpose:** Log all inter-agent communication

**Schema:**

```json
{
  "messages": [
    {
      "from": "string - role name",
      "to": "string - role name or 'team'",
      "type": "string - message type",
      "content": "string - message content",
      "timestamp": "string - ISO 8601 timestamp"
    }
  ]
}
```

**Message types:**
- `FINDING`
- `PROPOSAL`
- `QUESTION`
- `DECISION`
- `UPDATE`
- `BLOCKED`
- `COMPLETE`

See [communication-protocol.md](communication-protocol.md) for details.

**Example:**

```json
{
  "messages": [
    {
      "from": "Database Analyst",
      "to": "Coordinator",
      "type": "FINDING",
      "content": "Database analysis shows N+1 query pattern in /users endpoint. Evidence: logs/query.log:234",
      "timestamp": "2026-02-20T15:35:00-08:00"
    },
    {
      "from": "Coordinator",
      "to": "Code Reviewer",
      "type": "QUESTION",
      "content": "What changed in v2.5.0 that could cause increased database queries?",
      "timestamp": "2026-02-20T15:36:00-08:00"
    },
    {
      "from": "Code Reviewer",
      "to": "Coordinator",
      "type": "FINDING",
      "content": "v2.5.0 changed connection management, opens 10x more connections. Evidence: git diff v2.4.1..v2.5.0",
      "timestamp": "2026-02-20T15:38:00-08:00"
    },
    {
      "from": "Database Analyst",
      "to": "Coordinator",
      "type": "PROPOSAL",
      "content": "Add composite index on (email, created_at). Rationale: 70% queries filter by email, currently full scan.",
      "timestamp": "2026-02-20T15:39:00-08:00"
    },
    {
      "from": "Coordinator",
      "to": "team",
      "type": "DECISION",
      "content": "Approved database index addition. Implementation Engineer to create migration script.",
      "timestamp": "2026-02-20T15:40:00-08:00"
    }
  ]
}
```

**When to update:**
- Automatically logged when agents use SendMessage
- Meta-Architect may log important coordination events

**Best practices:**
- This is primarily auto-generated
- Agents don't need to manually write here (SendMessage handles it)
- Used for timeline generation and communication analysis

---

## Reading Shared State

**Agent workflow:**

```python
# At start of each action cycle:

1. Read team-state
   - Check current phase
   - Check if team blocked
   - See who's coordinator

2. Read team-findings
   - See what teammates discovered
   - Understand current knowledge

3. Read team-decisions
   - See what's been decided
   - Know what's approved/rejected

4. Read team-deliverables
   - See what's been completed
   - Avoid duplicate work

5. Proceed with your work

6. Update relevant Tasks:
   - team-findings if you discovered something
   - team-deliverables when your output ready
   - team-state if status changed
```

---

## Writing Shared State

**Best practices:**

1. **Read before write:**
   - Always read current state first
   - Append to arrays, don't overwrite
   - Preserve existing entries

2. **Use timestamps:**
   - Every entry needs ISO 8601 timestamp
   - Include timezone offset (e.g., `-08:00`)

3. **Be specific:**
   - Content should be actionable
   - Include evidence and references
   - Link related entries

4. **Update atomically:**
   - Write complete updated Task description
   - Don't partial update

5. **Timestamp format:**
   ```
   YYYY-MM-DDTHH:MM:SS±HH:MM
   Example: 2026-02-20T15:30:00-08:00
   ```

---

## Example: Complete Team State at Mid-Execution

```json
// team-state
{
  "objective": "Optimize API performance for /users endpoint",
  "phase": "executing",
  "started_at": "2026-02-20T15:30:00-08:00",
  "team_size": 5,
  "coordinator": "agent-abc123",
  "status": "active",
  "last_updated": "2026-02-20T15:45:00-08:00",
  "last_updated_by": "Coordinator"
}

// team-findings (2 entries)
{
  "findings": [
    {
      "agent": "Database Analyst",
      "timestamp": "2026-02-20T15:35:00-08:00",
      "type": "performance_issue",
      "content": "N+1 query pattern in /users endpoint",
      "confidence": "high",
      "evidence": ["logs/query.log:234"]
    },
    {
      "agent": "Code Reviewer",
      "timestamp": "2026-02-20T15:38:00-08:00",
      "type": "root_cause",
      "content": "v2.5.0 changed connection management",
      "confidence": "high",
      "evidence": ["git diff v2.4.1..v2.5.0"]
    }
  ]
}

// team-decisions (1 entry)
{
  "decisions": [
    {
      "decision_id": "dec-001",
      "made_by": "Coordinator",
      "timestamp": "2026-02-20T15:40:00-08:00",
      "decision": "Add composite index on users(email, created_at)",
      "rationale": "70% queries filter by email, currently full scan",
      "approved_by": ["Database Analyst", "Code Reviewer"],
      "status": "approved"
    }
  ]
}

// team-deliverables (1 entry, 1 in progress)
{
  "deliverables": [
    {
      "agent": "Database Analyst",
      "deliverable_type": "analysis_report",
      "content": "Performance analysis with 3 optimization recommendations",
      "location": "docs/performance-analysis.md",
      "timestamp": "2026-02-20T15:45:00-08:00",
      "status": "complete"
    },
    {
      "agent": "Implementation Engineer",
      "deliverable_type": "migration_script",
      "content": "Writing database migration for index addition",
      "location": "migrations/add_user_email_index.sql",
      "timestamp": "2026-02-20T15:46:00-08:00",
      "status": "in_progress"
    }
  ]
}

// team-messages (auto-generated, 5 entries)
{
  "messages": [
    // ... 5 message entries from communication log ...
  ]
}
```

---

## Schema Validation

**Meta-Architect checks:**
- All required fields present
- Timestamp format correct
- Status values valid
- No duplicate IDs

**If schema violation detected:**
- Log warning
- Attempt to fix (e.g., add missing timestamp)
- Continue execution (don't block on schema issues)

---

**All agents must follow these schemas for shared state consistency.**

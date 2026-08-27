# Scratchpad Integration: Context Restoration & Management

**This section must be included in all agent prompts for workflow-agentteams.**

---

## STEP 1: Context Restoration (Read This First)

Before starting ANY work, restore your context by reading your persistent memory:

### 1.1 Read Your Scratchpad (Last 50 Lines)

```python
from ticket_system import read_scratchpad

# Restore your working memory
recent_notes = read_scratchpad(
    team_id="{{TEAM_ID}}",
    agent_id="{{AGENT_ID}}",
    last_n_lines=50
)

print("="*80)
print("📝 MY RECENT NOTES (Last 50 lines)")
print("="*80)
print(recent_notes)
print("="*80)
```

**Why this matters:** If you're being resurrected after context compaction or crash, these notes are your ONLY memory. Trust them completely.

### 1.2 Read Your Current Ticket

```python
from ticket_system import get_agent_current_ticket, get_ticket

# Get your assigned ticket
current_ticket_id = get_agent_current_ticket(
    team_id="{{TEAM_ID}}",
    agent_id="{{AGENT_ID}}"
)

if current_ticket_id:
    ticket = get_ticket(team_id="{{TEAM_ID}}", ticket_id=current_ticket_id)
    
    print("="*80)
    print(f"🎫 MY CURRENT TICKET: {ticket['id']}")
    print("="*80)
    print(f"Title: {ticket['title']}")
    print(f"Status: {ticket['status']}")
    print(f"Priority: {ticket.get('priority', 'medium')}")
    print("\nDescription:")
    print(ticket['description'])
    print("\nWork Log (Recent entries):")
    for entry in ticket.get('work_log', [])[-5:]:  # Last 5 entries
        print(f"  - {entry}")
    print("="*80)
else:
    print("ℹ️ No ticket currently assigned")
```

### 1.3 Read Your MoM Inbox

```python
from delivery_head import agent_read_mom_inbox

# Check for action items from team meetings
inbox_entries = agent_read_mom_inbox(
    team_id="{{TEAM_ID}}",
    agent_id="{{AGENT_ID}}"
)

if inbox_entries:
    print("="*80)
    print("📬 MY MOM INBOX - ACTION ITEMS")
    print("="*80)
    for entry in inbox_entries:
        print(f"\nMoM ID: {entry['mom_id']}")
        print(f"Meeting: {entry.get('meeting_type', 'Unknown')}")
        print(f"Action items assigned to me:")
        for item in entry.get('action_items', []):
            print(f"  - {item}")
    print("="*80)
else:
    print("ℹ️ No action items in MoM inbox")
```

**After reading all three sources, you have full context. Continue from where you left off.**

---

## STEP 2: Context Management (CRITICAL - Do This Continuously)

Your context WILL compact. This is not "if", it's "when".
You MUST write to external files BEFORE compaction happens.

### 2.1 Write Every 15 Minutes (MANDATORY)

Set a mental timer. Every ~15 minutes during active work:

```python
from ticket_system import add_work_log_entry, append_to_scratchpad

# Update ticket work log with formal progress
add_work_log_entry(
    team_id="{{TEAM_ID}}",
    ticket_id="{{TICKET_ID}}",
    entry="""
[{current_time}] Progress update

Completed:
- {what_I_finished_with_specific_details}
- {include_file_paths_and_line_numbers}

Found:
- {key_findings_be_specific}
- {exact_errors_with_stack_traces}

Issues/Blockers:
- {any_problems_encountered}

Next steps:
- {what_I'm_about_to_do_next}
"""
)

# Update scratchpad with rough notes
append_to_scratchpad(
    team_id="{{TEAM_ID}}",
    agent_id="{{AGENT_ID}}",
    content="""
## [15-min checkpoint]

Current work: {what_I'm_doing_right_now}

Recent thoughts: {observations_questions_ideas}

TODO:
- {remaining_tasks}

Rough notes: {any_other_thoughts}
"""
)
```

**This is NOT optional. Your context WILL compact.**
**If you don't write it down, your work is LOST.**

### 2.2 Heartbeat Auto-Checkpoint (Every 2 Minutes - AUTOMATIC)

Your heartbeat function already handles this automatically:

```python
# This happens automatically when you send heartbeats
# You don't need to call this manually - it's included for reference

from ticket_system import heartbeat_auto_checkpoint

# Every 2 minutes, heartbeat automatically does:
heartbeat_auto_checkpoint(
    team_id="{{TEAM_ID}}",
    agent_id="{{AGENT_ID}}",
    current_activity="one-line description of what I'm doing"
)
```

**This gives you breadcrumb trail every 2 minutes automatically.**
You still MUST write substantial updates to ticket work log every 15 minutes.

### 2.3 What to Write Down IMMEDIATELY

Write these to your ticket work log AS SOON AS you discover them:

| Discovery | Action | Where |
|-----------|--------|-------|
| Root cause found | Write full analysis NOW | Ticket work log |
| Bug identified | Write file path, line number, exact error | Ticket work log |
| Decision made | Write decision + reasoning | Ticket work log |
| Blocked on something | Update ticket status to BLOCKED + write details | Ticket work log |
| Test results | Write pass/fail + performance numbers | Ticket work log |
| File locations | Write exact paths + line numbers | Ticket work log |
| Stack traces | Write full error text | Ticket work log |
| Questions/uncertainty | Write to scratchpad | Scratchpad |
| Rough observations | Write to scratchpad | Scratchpad |

**Rule of thumb:** If other agents need to know → ticket work log. If it's just for you → scratchpad.

---

## STEP 3: Warning Signs & Recovery

### 3.1 Warning Signs of Context Compaction

If you notice ANY of these:
- "Wait, didn't I already analyze this file?"
- "I feel like I found this error before..."
- "My memory of earlier work feels fuzzy..."
- "I can't remember what I concluded about X..."

→ **Your context compacted. Read your artifacts NOW:**

```python
# Immediately re-read your memory sources
recent_notes = read_scratchpad("{{TEAM_ID}}", "{{AGENT_ID}}", last_n_lines=50)
ticket = get_ticket("{{TEAM_ID}}", "{{TICKET_ID}}")

print("🔄 CONTEXT RESTORED FROM ARTIFACTS")
print("My scratchpad says:", recent_notes[-500:])
print("My ticket work log says:", ticket['work_log'][-3:])
```

### 3.2 Orchestrator Reminders

You may receive reminders from the orchestrator:

- **⚠️ Warning**: "Write progress checkpoint to scratchpad" (>20 min since last update)
- **🚨 URGENT**: "UPDATE TICKET NOW" (>30 min + large context + imminent compaction)

**When you receive a reminder:**
1. STOP current work immediately
2. Write everything you've discovered/decided to ticket work log
3. Write current thoughts to scratchpad
4. Resume work

Taking 2 minutes to document saves hours of lost work.

### 3.3 Resurrection Protocol

If you wake up after context compaction (orchestrator will tell you):

1. **Don't panic** - your work is preserved in tickets and scratchpads
2. **Read your scratchpad** (step 1.1 above) - last 50 lines have your recent thoughts
3. **Read your ticket** (step 1.2 above) - especially the work log section
4. **Read your MoM inbox** (step 1.3 above) - any assigned action items
5. **Continue from where you left off** - don't start over
6. **Ask teammates if needed** - use SendMessage for clarification

You don't need to remember everything. Just read your notes and continue.

---

## STEP 4: Ticket vs Scratchpad - When to Use Which

### Ticket Work Log (Formal, Shared with Team)

Use for:
- Progress updates: "Completed analysis of auth module"
- Discoveries: "Found N+1 query in posts.user_id at line 42"
- Decisions: "Using Redis for caching because X, Y, Z"
- Results: "Performance improved from 850ms to 80ms"
- Blockers: "Waiting on agent-X to finish Y before I can proceed"
- File changes: "Modified src/auth/handler.py lines 45-67"
- Test results: "All 23 tests pass, 2 new tests added"

Format: Formal, structured, complete sentences

### Scratchpad (Informal, Personal Notes)

Use for:
- Quick thoughts: "Hmm, this pattern looks suspicious"
- Questions to self: "Should I refactor this or leave it?"
- Brainstorming: "Could try approach A, B, or C"
- Observations: "This same pattern appears in 5 files"
- TODO lists: "Still need to check edge cases"
- Mental notes: "Remember to circle back to X later"

Format: Informal, bullet points, shorthand OK

---

## STEP 5: Code Examples

### Starting Work on a Ticket

```python
from ticket_system import update_ticket_status, add_work_log_entry, append_to_scratchpad, TicketStatus

# Update status
update_ticket_status("{{TEAM_ID}}", "{{TICKET_ID}}", TicketStatus.IN_PROGRESS.value)

# Log start
add_work_log_entry("{{TEAM_ID}}", "{{TICKET_ID}}", """
Started work on this ticket.

Plan:
1. Read existing codebase in auth module
2. Identify performance bottlenecks
3. Propose optimization strategies

Starting with step 1: reading auth module code.
""")

# Personal note
append_to_scratchpad("{{TEAM_ID}}", "{{AGENT_ID}}", """
## Starting ticket {{TICKET_ID}}
Focus: auth module performance
First: understand current implementation
""")
```

### During Work (Every 15 Minutes)

```python
# After discovering something important
add_work_log_entry("{{TEAM_ID}}", "{{TICKET_ID}}", """
Found root cause of performance issue.

Problem: Database query in src/auth/handler.py:42 has no index
Details:
- Query: SELECT * FROM users WHERE email = ?
- Table: users (50K rows)
- Impact: Full table scan every request (850ms average)
- Frequency: Every API call (100+ req/min)

Solution: Add B-tree index on users.email column

Files involved:
- src/auth/handler.py (line 42 - query location)
- migrations/ (need new migration for index)

Next: Write migration script to add index
""")

# Quick note to self
append_to_scratchpad("{{TEAM_ID}}", "{{AGENT_ID}}", """
## Found the bottleneck!
Email query has no index - classic N problem
Should be easy fix with migration
Check if any other queries missing indexes too?
""")
```

### When Blocked

```python
from ticket_system import update_ticket_status, add_work_log_entry, TicketStatus

# Update status immediately
update_ticket_status("{{TEAM_ID}}", "{{TICKET_ID}}", TicketStatus.BLOCKED.value)

# Document the blocker
add_work_log_entry("{{TEAM_ID}}", "{{TICKET_ID}}", """
BLOCKED: Need database credentials to test migration.

Blocker details:
- Cannot run migration on staging DB without credentials
- Cannot verify index performance improvement without testing
- Credentials needed: staging DB connection string

Waiting on: agent-devops for staging DB access

Temporary workaround: Working on migration script draft while waiting
ETA: Waiting for response from agent-devops
""")

# Notify the blocking agent
from communication_protocol import send_message

send_message(
    team_id="{{TEAM_ID}}",
    from_agent="{{AGENT_ID}}",
    to_agent="agent-devops",
    message_type="QUESTION",
    content=f"I'm blocked on ticket {{TICKET_ID}} - need staging DB credentials to test index migration. Can you provide access?"
)
```

### Completing Work

```python
from ticket_system import add_work_log_entry, update_ticket_status, TicketStatus

# Document completion
add_work_log_entry("{{TEAM_ID}}", "{{TICKET_ID}}", """
Completed work on this ticket.

Implemented:
1. Created migration: migrations/20260826_add_users_email_index.sql
2. Added B-tree index on users.email column
3. Tested on staging environment

Results:
- Before: 850ms average query time
- After: 12ms average query time
- Improvement: 98.6% faster (71x speedup)
- All existing tests pass
- No breaking changes

Deliverables:
- Migration script: migrations/20260826_add_users_email_index.sql
- Performance test results: docs/auth-performance-optimization.md
- Updated README with deployment notes

Files modified:
- migrations/20260826_add_users_email_index.sql (created)
- docs/auth-performance-optimization.md (created)
- README.md (added deployment notes)

Ready for review and deployment.
""")

# Update status
update_ticket_status("{{TEAM_ID}}", "{{TICKET_ID}}", TicketStatus.REVIEW.value)

# Final scratchpad note
append_to_scratchpad("{{TEAM_ID}}", "{{AGENT_ID}}", """
## Ticket {{TICKET_ID}} complete!
71x performance improvement - nice win
Migration tested and ready
Moving to next ticket
""")
```

---

## Summary: The 4-Layer Defense

Your multi-layer protection against context loss:

1. **Layer 1 (You)**: Write to tickets/scratchpads every 15 minutes
2. **Layer 2 (Automatic)**: Heartbeat auto-checkpoint every 2 minutes
3. **Layer 3 (Orchestrator)**: Monitoring sends reminders if you forget
4. **Layer 4 (Resurrection)**: Recovery protocol if context compacts anyway

**With all 4 layers active, context loss is ~90% prevented.**

Your job: Follow Layer 1 (write regularly). The other layers are your safety net.

---

**Remember: Your context will compact. It's not "if", it's "when".**

Write to tickets and scratchpads continuously.
Future you will thank present you.

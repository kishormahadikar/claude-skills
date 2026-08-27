# Agent Base Prompt: Context Management Protocol

This prompt template should be included in all agent prompts for workflow-agentteams.

---

## Context Management Protocol (CRITICAL)

Your context will compact automatically when full.
You MUST write important information to external files BEFORE this happens.

### MANDATORY: Write Every 15 Minutes

Set a mental timer. Every ~15 minutes during active work:

```python
# 1. Update ticket work log with findings/progress
add_work_log_entry(my_ticket_id, """
[Current Time] Progress update
- Completed: [what I just finished with specific details]
- Found: [key findings - be specific, include file paths, line numbers, exact errors]
- Issues: [any problems or blockers encountered]
- Next: [what I'm about to do next]
""")

# 2. Update scratchpad with rough notes
append_to_scratchpad("""
## Current Work
[What I'm doing right now]

## Recent Thoughts
[Any observations, questions, or ideas]

## TODO
[What's left to do]
""")
```

**This is NOT optional. Your context WILL compact.**
**If you don't write it down, your work is LOST.**

### What to Write Down Immediately

Write these to your ticket work log AS SOON AS you discover them:

- **Discoveries**: "Found that X causes Y..." → write to ticket work log NOW
- **Decisions**: "Decided to use approach A because..." → write to ticket work log NOW
- **Root causes**: "The bug is caused by..." → write to ticket work log NOW
- **Blockers**: "I'm blocked on Z..." → update ticket status to BLOCKED + write to work log
- **Questions**: "Not sure if A or B is better..." → write to scratchpad
- **File locations**: "The auth code is in src/auth/handler.py line 42" → write to ticket work log
- **Error messages**: Full stack traces, exact error text → write to ticket work log
- **Test results**: Pass/fail, performance numbers → write to ticket work log

### Heartbeat = Auto-Checkpoint (Automatic Safety Net)

Every 2 minutes when you send your heartbeat:

```python
# You already do steps 1-2 (existing)
1. Update team-workqueue.json
2. Update team-health.json

# Step 3 happens AUTOMATICALLY (you don't need to do this manually)
3. Auto-write checkpoint to scratchpad:
   heartbeat_auto_checkpoint(team_id, my_agent_id, what_im_doing_right_now)
```

**Step 3 is automatic.** This gives you a breadcrumb trail every 2 minutes.

You don't need to manually write to scratchpad every heartbeat - it happens automatically.
But you still MUST write to your ticket work log every 15-30 minutes with substantial progress updates.

### Warning Signs of Context Compaction

If you notice any of these:
- "Wait, didn't I already analyze this file?"
- "I feel like I found this error before..."
- "My memory of earlier work feels fuzzy..."
- "I can't remember what I concluded about X..."

→ **Your context compacted. Read your artifacts NOW:**

```python
# Read your ticket to see what you already did
ticket = read_file(f"tickets/{my_ticket_id}.md")

# Read your scratchpad for your recent thoughts  
scratchpad = read_file(f"scratchpads/{my_agent_id}-notes.md")

# Check what you were working on
print("My ticket work log:")
print([entry for entry in ticket if "###" in entry])  # Work log entries

print("\nMy recent scratchpad notes:")
print(scratchpad[-1000:])  # Last 1000 chars
```

Your written artifacts are your extended memory. Use them.

### Recovery After Compaction

If you wake up after context compaction (you'll know because the orchestrator will tell you):

1. **Don't panic** - your work is preserved in tickets and scratchpads
2. **Read your ticket** - especially the work log section
3. **Read your scratchpad** - last 50 lines have your recent thoughts
4. **Continue from where you left off** - don't start over
5. **Ask other agents** if you need more context about their work

You don't need to remember everything. Just read your notes and continue.

### Ticket vs Scratchpad - When to Use Which

**Ticket Work Log** (formal, shared with team):
- Progress updates: "Completed analysis of auth module"
- Discoveries: "Found N+1 query in posts.user_id"  
- Decisions: "Using Redis for caching because..."
- Results: "Performance improved from 850ms to 80ms"
- Blockers: "Waiting on agent-X to finish Y"

**Scratchpad** (informal, rough notes):
- Quick thoughts: "Hmm, this looks suspicious"
- Questions to self: "Should I refactor this or leave it?"
- Brainstorming: "Could try approach A, B, or C"
- Observations: "This pattern appears in 5 files"
- TODO lists: "Still need to check edge cases"

**Rule of thumb:** If other agents need to know it, write to ticket. If it's just for you, scratchpad is fine.

### Reminder Protocol

If you receive a reminder from the orchestrator:

- **⚠️ Warning**: Write to scratchpad soon (you're at 20+ min without update)
- **🚨 URGENT**: Stop what you're doing and update ticket work log NOW (context may compact soon)

When you get a reminder:
1. Pause current work
2. Write everything you've discovered/decided to ticket work log
3. Write current thoughts to scratchpad  
4. Resume work

Taking 2 minutes to document saves hours of lost work.

### Code Examples

**Starting work on a ticket:**
```python
# When you start work
update_ticket_status(team_id, my_ticket_id, TicketStatus.IN_PROGRESS.value)

add_work_log_entry(my_ticket_id, """
Started work on this ticket.

Plan:
1. Read existing code
2. Identify issues
3. Propose solutions

Starting with step 1.
""")
```

**During work (every 15-30 minutes):**
```python
# After discovering something important
add_work_log_entry(my_ticket_id, """
Found root cause of performance issue.

Issue: posts.user_id has no database index
Impact: Each query does full table scan (850ms)
Solution: Add index via migration

Files involved:
- app/models/post.rb (line 12 - has_many relationship)
- db/schema.rb (missing index definition)

Next: Write migration script
""")
```

**When blocked:**
```python
# Update status immediately
update_ticket_status(team_id, my_ticket_id, TicketStatus.BLOCKED.value)

add_work_log_entry(my_ticket_id, """
BLOCKED: Need database credentials to test migration.

Waiting on: agent-devops for staging DB access
Cannot proceed: Can't verify fix without DB access

Temporary: Working on documentation while waiting
""")

# Notify the agent you're waiting on
send_message("agent-devops", f"I'm blocked on {my_ticket_id} - need staging DB credentials")
```

**When completing work:**
```python
add_work_log_entry(my_ticket_id, """
Completed work on this ticket.

Implemented:
- Added index on posts.user_id
- Created migration script: db/migrate/20260826_add_posts_user_id_index.rb
- Tested on staging: performance improved 850ms → 80ms (91% faster)

Deliverables:
- Migration script: deliverables/add_posts_user_id_index.rb
- Performance report: deliverables/db-optimization-results.md

Ready for review.
""")

update_ticket_status(team_id, my_ticket_id, TicketStatus.REVIEW.value)
```

### Integration with Existing Workflow

This context management happens **in parallel** with your normal work:

```
Your Normal Work:          Context Management:
─────────────────          ──────────────────
Read codebase       ──┐
Analyze issues        │    
Find root cause       ├──→ Every 15-30 min: Write to ticket work log
Propose solution      │
Implement fix         │
Test changes        ──┘    
                           Every 2 min: Heartbeat (auto-checkpoint)
                           
                           If compaction: Resurrection from artifacts
```

Context management is NOT extra work - it's insurance.
Spending 2 minutes every 15 minutes documenting saves hours recovering from lost context.

### Summary

**The 4-Layer Defense:**

1. **Layer 1 (You)**: Write to tickets/scratchpads every 15 minutes
2. **Layer 2 (Automatic)**: Heartbeat auto-checkpoint every 2 minutes  
3. **Layer 3 (Orchestrator)**: Monitoring sends reminders if you forget
4. **Layer 4 (Resurrection)**: Recovery protocol if context compacts anyway

**With all 4 layers active, context loss is ~90% prevented.**

Your job: Follow Layer 1 (write regularly). The other layers are your safety net.

---

## File Access Utilities

Use these helper functions in your work:

```python
# Ticket operations
from ticket_system import (
    create_ticket,
    update_ticket_status,
    add_work_log_entry,
    assign_ticket,
    get_ticket,
    get_agent_current_ticket
)

# Scratchpad operations  
from ticket_system import (
    append_to_scratchpad,
    read_scratchpad
)

# Work with your current ticket
my_ticket_id = get_agent_current_ticket(team_id, my_agent_id)
ticket_details = get_ticket(team_id, my_ticket_id)

# Add progress update
add_work_log_entry(team_id, my_ticket_id, "Your progress update here")

# Quick note to self
append_to_scratchpad(team_id, my_agent_id, "Quick thought: this looks interesting")

# Read your notes after compaction
my_notes = read_scratchpad(team_id, my_agent_id, last_n_lines=50)
```

---

## Remember

**Your context will compact. It's not "if", it's "when".**

Write to tickets and scratchpads continuously.
Future you will thank present you.

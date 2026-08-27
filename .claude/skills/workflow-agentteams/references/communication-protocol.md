# Communication Protocol

**Universal structured message types for all workflow-agentteams teams.**

All spawned agents must use these structured message types for inter-agent communication. This reduces coordination overhead, eliminates ambiguity, and enables automatic timeline generation.

---

## Message Types

### FINDING

**Purpose:** Report discoveries, analysis results, or observations

**When to use:**
- Discovered root cause of an issue
- Found relevant data or information
- Completed analysis with results
- Identified a problem or opportunity

**Format:**
```
FINDING to [RECIPIENT]: [Discovery with evidence]
```

**Example:**
```
FINDING to Coordinator: Database analysis shows N+1 query pattern in /users endpoint. 
Each user fetch triggers 10-15 additional queries for related data. 
Evidence: logs/query.log:234, profiler shows 500ms spent on related queries.
```

**Best practices:**
- Include confidence level if uncertain (high/medium/low)
- Provide evidence (file paths, line numbers, metrics)
- Be specific and actionable

---

### PROPOSAL

**Purpose:** Suggest an approach, solution, or decision

**When to use:**
- Proposing a fix or optimization
- Recommending an approach
- Suggesting next steps
- Offering alternative solutions

**Format:**
```
PROPOSAL to [RECIPIENT]: [Suggestion with rationale]
```

**Example:**
```
PROPOSAL to Coordinator: Add composite index on (email, created_at) columns.
Rationale: 70% of queries filter by email, currently full table scan. 
Index will reduce query time from 500ms to ~50ms.
Risk: Low, read-only optimization. Migration takes ~30 seconds.
```

**Best practices:**
- Include rationale (why this approach)
- Mention risks or tradeoffs
- Estimate impact or effort
- Provide alternatives if relevant

---

### QUESTION

**Purpose:** Request information from another agent

**When to use:**
- Need data from another agent's domain
- Unclear about something
- Need clarification before proceeding
- Want another agent's opinion

**Format:**
```
QUESTION to [RECIPIENT]: [Specific question]
```

**Example:**
```
QUESTION to Database Analyst: What's the current average query time for /users endpoint?
Need baseline metrics to estimate impact of proposed optimization.
```

**Best practices:**
- Be specific (not "tell me about X", but "what is X's value?")
- Explain why you need the information
- Set urgency if time-sensitive

---

### DECISION

**Purpose:** Announce a decision made (decision_makers only)

**When to use:**
- You have decision_maker authority
- You've made a choice that affects the team
- You're approving/rejecting a proposal
- You're setting direction

**Format:**
```
DECISION to [RECIPIENTS]: [Decision with rationale]
```

**Example:**
```
DECISION to team: Approved database index addition.
Decision: Proceed with composite index on (email, created_at).
Rationale: Low-risk, high-impact optimization. All advisors concur.
Next step: Implementation Engineer to create migration script.
```

**Best practices:**
- State decision clearly
- Provide rationale
- Indicate next steps or who's responsible
- Reference supporting FINDINGs or PROPOSALs

**Authority note:**
- Only agents with `authority_level: decision_maker` should send DECISION messages
- Advisors and executors use PROPOSAL instead

---

### UPDATE

**Purpose:** Report progress status

**When to use:**
- Making progress but not done
- Checkpoint updates for long-running work
- Inform team of current state
- Confirm you're working (if silent for a while)

**Format:**
```
UPDATE to [RECIPIENT]: [Progress description]
```

**Example:**
```
UPDATE to Coordinator: Migration script written, running tests on staging database.
ETA: 10 minutes for test completion, then ready for review.
```

**Best practices:**
- Include ETA if possible
- Mention blockers if any
- Keep brief (just status, not detailed findings)

---

### BLOCKED

**Purpose:** Signal you need help or are waiting on something

**When to use:**
- Stuck and can't proceed
- Waiting on another agent
- Missing information or access
- Technical blocker encountered

**Format:**
```
BLOCKED to [RECIPIENT]: [What's blocking you and what you need]
```

**Example:**
```
BLOCKED to Coordinator: Need production database credentials to analyze query performance.
Current blocker: Can't access production logs without auth.
Alternative: Could analyze staging DB, but traffic patterns differ significantly.
```

**Best practices:**
- Clearly state what you need
- Explain impact of being blocked
- Suggest alternatives if possible
- Be explicit about urgency

---

### COMPLETE

**Purpose:** Signal deliverable is ready

**When to use:**
- You've finished your assigned work
- Deliverable written to team-deliverables
- Ready for review or next stage
- No more work needed from you

**Format:**
```
COMPLETE to [RECIPIENT]: [Deliverable location and summary]
```

**Example:**
```
COMPLETE to Coordinator: Performance analysis report written to team-deliverables.
Summary: Identified 3 high-impact optimizations, estimated 60% latency reduction.
Deliverable location: team-deliverables Task, entry by Database Analyst.
Ready for review and implementation decision.
```

**Best practices:**
- Reference where deliverable was written
- Provide brief summary
- Indicate if review needed
- Signal availability for follow-up questions

---

## Message Format Standard

### Structure

```
[TYPE] to [RECIPIENT]: [Content]
```

**Components:**

1. **Type:** One of: FINDING, PROPOSAL, QUESTION, DECISION, UPDATE, BLOCKED, COMPLETE
2. **Recipient:** Role name (e.g., "Coordinator", "Database Analyst") or "team" for broadcast
3. **Content:** The actual message

### Examples

**Good:**
```
FINDING to Coordinator: API response time increased 300% after v2.5.0 deployment.
Evidence: monitoring/api-latency.png shows spike at 14:25 UTC, correlates with deploy time.
```

**Bad:**
```
Hey, I found something about the API being slow after we deployed.
```

**Good:**
```
QUESTION to Security Auditor: Does the proposed JWT implementation use secure token storage?
Need to verify before approving the proposal.
```

**Bad:**
```
Question for security person - is this safe?
```

### Multi-line Messages

For longer content, use structured sections:

```
FINDING to Coordinator: Identified three performance bottlenecks in API layer.

1. N+1 query pattern in /users endpoint
   - Impact: 500ms additional latency per request
   - Evidence: logs/api.log:1234-1250

2. Inefficient JSON serialization
   - Impact: 200ms per large response
   - Evidence: profiler shows 40% time in JSON.stringify

3. Missing cache headers
   - Impact: Repeated fetches of static data
   - Evidence: No Cache-Control headers in response

Confidence: High
Next step: Prioritization by Coordinator
```

---

## Communication Patterns by Team Structure

### Hub-and-Spoke

```
Specialist → FINDING → Coordinator
Coordinator → REQUEST → Specialist
Specialist → PROPOSAL → Coordinator
Coordinator → DECISION → team
Executor → UPDATE → Coordinator
Executor → COMPLETE → Coordinator
```

**Flow:**
1. Specialists investigate → send FINDINGs to Coordinator
2. Coordinator requests clarification if needed
3. Specialists propose solutions
4. Coordinator makes DECISION
5. Executors implement → send UPDATEs
6. Executors finish → send COMPLETE

### Peer-to-Peer

```
Agent1 → FINDING → Agent2
Agent2 → QUESTION → Agent1
Agent1 → PROPOSAL → Agent3
Agent3 → UPDATE → team
```

**Flow:**
- Direct communication between any agents
- No central coordinator
- Broadcast important updates to "team"

### Pipeline

```
Stage1 → COMPLETE → (Meta-Architect spawns Stage2)
Stage2 → QUESTION → Stage1 (if needed)
Stage2 → COMPLETE → (Meta-Architect spawns Stage3)
```

**Flow:**
- Each stage sends COMPLETE when done
- Can QUESTION previous stage if needed
- Meta-Architect manages stage transitions

### Matrix

```
Specialist1 → FINDING → team
Specialist2 → FINDING → team
Specialist3 → FINDING → team
(All complete)
Synthesizer → QUESTION → Specialist1 (if clarification needed)
Synthesizer → COMPLETE → team
```

**Flow:**
- All specialists work independently
- Broadcast FINDINGs to team
- Synthesizer collects all FINDINGs
- Synthesizer produces consolidated output

---

## Implementation via SendMessage

Agents use the SendMessage tool:

```javascript
SendMessage({
  to: "Coordinator",
  summary: "FINDING: N+1 query pattern identified",
  message: "FINDING to Coordinator: Database analysis shows N+1 query pattern in /users endpoint. Each user fetch triggers 10-15 additional queries for related data. Evidence: logs/query.log:234, profiler shows 500ms spent on related queries."
})
```

**Summary field:**
- Keep short (one line)
- Include message type
- Briefly describe content

**Message field:**
- Full structured message
- Include all details and evidence

---

## Anti-Patterns (What NOT to Do)

❌ **Unstructured messages:**
```
"Hey I found something you should look at"
```

❌ **Missing recipient:**
```
FINDING: The database is slow
(Who is this for?)
```

❌ **Wrong authority level:**
```
DECISION by Advisor: We're going with approach A
(Advisors can't make decisions, use PROPOSAL)
```

❌ **No evidence:**
```
FINDING to Coordinator: There's a performance problem
(Where? What kind? What evidence?)
```

❌ **Vague BLOCKED:**
```
BLOCKED to Coordinator: Stuck
(On what? What do you need?)
```

❌ **Combining message types:**
```
FINDING/PROPOSAL to Coordinator: Found issue and here's my fix
(Use FINDING first, then separate PROPOSAL)
```

---

## Benefits of Structured Communication

1. **Clarity:** Everyone knows what kind of information they're receiving
2. **Traceability:** Easy to track decisions and findings
3. **Automation:** Meta-Architect can parse structured messages
4. **Reduced ambiguity:** No confusion about intent
5. **Better coordination:** Clear patterns for different team structures
6. **Timeline generation:** Automatic incident timeline from message log
7. **Pattern learning:** Analyze communication patterns for optimization

---

## Quick Reference

| Type | Who | When | Example |
|------|-----|------|---------|
| **FINDING** | Anyone | Discovery | "Found N+1 query pattern" |
| **PROPOSAL** | Anyone | Suggest solution | "Add database index" |
| **QUESTION** | Anyone | Need info | "What's current query time?" |
| **DECISION** | decision_maker only | Make decision | "Approved index addition" |
| **UPDATE** | Anyone | Progress report | "Migration script written" |
| **BLOCKED** | Anyone | Need help | "Need DB credentials" |
| **COMPLETE** | Anyone | Work finished | "Report written" |

---

**All agents receive this communication protocol in their prompts and must follow it.**

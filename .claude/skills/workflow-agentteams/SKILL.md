---
name: workflow-agentteams
description: "Adaptive agent team orchestration with emergent topology. Decomposes tasks into dependency graphs, spawns roles from graph clusters, starts flat and evolves structure based on runtime patterns. Work-stealing load balancing, heartbeat monitoring, auto-recovery, and pattern learning. Teams self-organize, adapt topology, and learn optimal structures."
triggers:
  - "workflow-agentteams"
  - "spawn agent team"
  - "create team for"
  - "build agent team"
version: 2.0.0
date: 2026-02-20
---

# Workflow-AgentTeams — Adaptive Swarm Orchestration

An **emergent, adaptive multi-agent orchestration system** that discovers team structure from task structure and evolves during execution.

## Core Innovation

**Team structure is not designed—it emerges.**

1. **Task decomposition** → dependency graph → role clusters (Louvain algorithm)
2. **Initial spawn** → flat peer-to-peer, all agents autonomous
3. **Runtime adaptation** → topology evolves based on contention, load, health
4. **Work-stealing** → dynamic load balancing prevents idle/overload imbalance
5. **Auto-recovery** → heartbeat monitoring, stuck detection, replacement spawning
6. **Pattern learning** → decision tree learns optimal topologies from outcomes

## When to Use

Invoke for complex tasks requiring:
- **Multiple specialized roles** discovered from task dependencies
- **Parallel work** with dynamic load balancing
- **Adaptive coordination** that responds to runtime patterns
- **Long-running autonomous execution** with health monitoring

**Example invocations:**
```bash
/workflow-agentteams "optimize our API performance"
/workflow-agentteams "migrate authentication from sessions to JWT"
/workflow-agentteams "research top 5 competitors and create comparison matrix"
/workflow-agentteams --budget=medium "fix production database slowdown"
```

---

## Architecture Overview

```
Phase -1: Discovery & Clarification (scope, constraints, priorities)
    ↓
Phase 0: Task Decomposition (graph clustering)
    ↓
Phase 1: Initial Spawn (flat, peer-to-peer)
    ↓
Phase 2: Topology Evolution (spawn coordinator if contention >0.4)
    ↓
Phase 3: Work Redistribution (work-stealing, spawn/retire)
    ↓
Phase 4: Health Monitoring (heartbeat, stuck detection, auto-recovery)
    ↓
Phase 5: Synthesis & Learning (consolidate, train predictor)
```

**Key Files:**
- **[REVAMP-PLAN.md](REVAMP-PLAN.md)** — Complete redesign documentation with algorithms
- **Python scripts** — All algorithms implemented (cluster_tasks.py, analyze_contention.py, etc.)

---

## Execution Entry Point

### Arguments

```
$ARGUMENTS
```

If arguments empty, ask: "What task should I build a team for?" and wait for response.

### Parse Flags

Extract optional flags:
- `--budget=<low|medium|high>` — Cost tier (default: medium)
- `--tier=<nano|light|standard|deep>` — Alias for budget

---

## Phase -1: Discovery & Clarification

**Goal:** Understand user's scope, constraints, and priorities BEFORE decomposing into tasks.

**Why:** Prevents scope creep and over-decomposition (e.g., 54 tasks for a startup when user only needed 10).

### Step -1.1: Parse Initial Request

Extract from `$ARGUMENTS`:
- Core objective (what user wants to accomplish)
- Explicit constraints mentioned
- Timeline hints
- Budget hints

### Step -1.2: Discovery Questions (7 Categories)

Ask user **5-10 focused questions** across these categories:

**1. Scope Boundary**
- "What's in scope for this project?"
- "What's explicitly out of scope?"
- "Are you looking for [A] or [B]?" (clarify ambiguities)

**2. Success Criteria**
- "How will we know this is complete?"
- "What does 'done' look like?"
- "What's the expected deliverable format?"

**3. Timeline & Urgency**
- "What's your timeline?"
- "Is this exploratory or ready-to-ship?"
- "Any hard deadlines?"

**4. Constraints**
- "Any technical constraints? (languages, frameworks, platforms)"
- "Any regulatory/compliance requirements?"
- "Any existing systems/code to integrate with?"

**5. Audience & Context**
- "Who's the audience?" (technical team, investors, end-users)
- "What's the business context?"
- "Any existing work to build on?"

**6. Priorities**
- "What's most important: speed, quality, cost, or innovation?"
- "What should we prioritize if trade-offs arise?"

**7. Budget**
- "Budget preference? low ($5-10), medium ($20-50), high ($50-100+)"
- If not specified, default to medium

**Wait for user responses.** Do NOT proceed until all critical questions answered.

### Step -1.3: Scope Synthesis

Based on user responses, synthesize:

**In-Scope:**
- Clear list of what the team WILL deliver
- Specific deliverables with formats
- Acceptance criteria

**Out-of-Scope:**
- What will NOT be included
- Future work deferred
- Explicit boundaries

**Constraints:**
- Technical (languages, platforms, tools)
- Timeline (deadlines, milestones)
- Budget (cost tier, model preferences)
- Quality (production-ready vs prototype)

**Success Criteria:**
- Measurable outcomes
- Quality gates
- User approval checkpoints

### Step -1.4: User Confirmation Gate

Present synthesized scope to user:

```markdown
## Scope Confirmation

### What We'll Deliver
- [Deliverable 1 with format]
- [Deliverable 2 with format]
- ...

### What's Out of Scope
- [Deferred item 1]
- [Deferred item 2]
- ...

### Constraints
- Timeline: [X]
- Budget: [Tier]
- Technical: [Languages, frameworks, etc.]
- Quality: [Production-ready / Prototype / Research]

### Success Criteria
- [Criterion 1]
- [Criterion 2]
- ...

Does this match your expectations? (y/n)
If no, what should change?
```

**Handle response:**
- **User says `y`:** Save to `.wf-agentteams/discovery.json`, proceed to Phase 0
- **User says `n` or provides feedback:** Refine scope, re-present
- Iterate until user confirms with `y`

### Step -1.5: Save Discovery State

Write `.wf-agentteams/discovery.json`:

```json
{
  "user_request": "Original user task description",
  "discovery_timestamp": "2026-08-26T14:00:00Z",
  "scope_confirmed": true,
  "in_scope": [
    "Deliverable 1: Business plan document (investor-ready)",
    "Deliverable 2: Financial model spreadsheet",
    "Deliverable 3: Pilot launch plan"
  ],
  "out_of_scope": [
    "Full product development",
    "Legal incorporation",
    "Fundraising execution"
  ],
  "constraints": {
    "timeline": "6 months to pilot",
    "budget_tier": "medium",
    "technical": ["India regulations", "non-technical founder friendly"],
    "quality": "investor-ready"
  },
  "success_criteria": [
    "Business plan convinces investors",
    "Financial model shows path to profitability",
    "Pilot launch plan is executable"
  ],
  "priorities": {
    "primary": "quality",
    "secondary": "completeness",
    "acceptable_tradeoffs": "Can take more time if quality requires"
  }
}
```

**Exit Criteria:**
- Scope confirmed by user (`scope_confirmed: true`)
- Discovery state saved
- Ready to proceed to Phase 0 with scoped task

---

## Phase 0: Task Decomposition

**Goal:** Parse task into dependency graph, identify natural role clusters.

**Input:** Confirmed scope from Phase -1 (`.wf-agentteams/discovery.json`)

### Step 0.1: LLM Decomposition

Use **Opus** to decompose task into subtasks and dependencies.

Load discovery state to inform decomposition:
```python
discovery = read_json('.wf-agentteams/discovery.json')
in_scope = discovery['in_scope']
constraints = discovery['constraints']
success_criteria = discovery['success_criteria']
```

**Prompt template:**
```markdown
Break this task into atomic subtasks and identify dependencies:

TASK: {{USER_TASK}}

CONFIRMED SCOPE (in-scope only):
{{IN_SCOPE_DELIVERABLES}}

CONSTRAINTS:
{{CONSTRAINTS}}

SUCCESS CRITERIA:
{{SUCCESS_CRITERIA}}

For each subtask, provide:
1. Subtask ID (task_0, task_1, ...)
2. Description (what needs to be done)
3. Estimated complexity (0-100)

For each dependency, specify:
1. From subtask → To subtask
2. Strength: "strong" (To MUST complete before From starts) or "weak" (From benefits from To but can start without)

Output JSON format:
{
  "nodes": [
    {"id": "task_0", "description": "...", "estimated_complexity": 50}
  ],
  "edges": [
    {"from": "task_0", "to": "task_1", "strength": "strong"}
  ]
}
```

Save response to `.wf-agentteams/task-graph.json`.

### Step 0.2: Graph Clustering

Run Louvain community detection to identify role clusters:

```bash
python cluster_tasks.py \
  --input .wf-agentteams/task-graph.json \
  --output .wf-agentteams/clusters.json \
  --method louvain \
  --verbose
```

**Output:** clusters.json with:
- Role clusters (groups of related subtasks)
- Coupling analysis (strong/weak connections between clusters)
- Topology recommendation (initial guess: peer_to_peer / hub_and_spoke / adaptive)

### Step 0.3: Calculate Task Features

Extract features for pattern learning:

```bash
python task_parser.py features \
  --graph .wf-agentteams/task-graph.json \
  --output .wf-agentteams/task-features.json
```

**Features:**
- num_subtasks
- avg_coupling (0.0-1.0)
- max_coupling (0.0-1.0)
- complexity_score (0-100)
- parallelizability (0.0-1.0)

### Step 0.4: Predict Initial Topology (Optional)

If trained model exists, predict optimal topology:

```bash
python learn_pattern.py predict \
  --task-features .wf-agentteams/task-features.json \
  --model .wf-agentteams/topology-predictor.pkl \
  --output .wf-agentteams/topology-prediction.json
```

If prediction confidence >0.7 and recommends "hub_and_spoke", spawn coordinator from start. Otherwise, start flat (peer_to_peer).

### Step 0.5: Generate Role Names

Use **Opus** to generate semantic role names from clusters:

**Prompt template:**
```markdown
Generate semantic role names for these task clusters:

TASK OBJECTIVE: {{USER_TASK}}

CLUSTERS:
{{CLUSTER_DETAILS}}

For each cluster, generate:
1. Role name (2-4 words, descriptive)
2. Brief role responsibility

Output JSON:
{
  "roles": [
    {"cluster_id": "cluster_0", "role_name": "...", "responsibility": "..."}
  ]
}
```

---

## Phase 1: Initial Spawn (Flat Structure)

**Goal:** Spawn agents for each cluster, start peer-to-peer.

### Step 1.1: Create Team

```
TeamCreate({name: "wf-agentteams-[task-slug]"})
```

### Step 1.2: Initialize Shared State Tasks

Create 4 core Tasks:

**`team-topology`:**
```json
{
  "current_structure": "peer_to_peer",
  "coordinator_id": null,
  "agents": [
    {"agent_id": "agent-1", "role": "Database Optimizer", "status": "active"}
  ],
  "evolution_history": []
}
```

**`team-workqueue`:**
```json
{
  "queues": {
    "agent-1": {
      "pending": ["task-1", "task-2"],
      "in_progress": "task-3",
      "completed": ["task-0"],
      "queue_depth": 2,
      "last_heartbeat": "2026-02-20T15:30:00Z"
    }
  }
}
```

**`team-messages`:**
```json
{
  "messages": [],
  "contention_score": 0.0,
  "last_analyzed": null
}
```

**`team-health`:**
```json
{
  "agents": {
    "agent-1": {
      "status": "healthy",
      "last_heartbeat": "2026-02-20T15:30:00Z",
      "last_progress": "2026-02-20T15:29:00Z",
      "stuck_warnings": 0
    }
  },
  "system_health": "healthy"
}
```

### Step 1.3: Generate Agent Prompts

**CRITICAL:** All agent prompts MUST include scratchpad integration for context preservation.

For each role, generate prompt with:

**Load scratchpad integration template:**
```python
# Load context management snippet
scratchpad_snippet = load_template("prompts/scratchpad-integration.md")

# Replace tokens
scratchpad_snippet = scratchpad_snippet.replace("{{TEAM_ID}}", team_id)
scratchpad_snippet = scratchpad_snippet.replace("{{AGENT_ID}}", agent_id)
scratchpad_snippet = scratchpad_snippet.replace("{{TICKET_ID}}", ticket_id or "UNKNOWN")
```

**Template structure:**
```markdown
{{SCRATCHPAD_INTEGRATION_SNIPPET}}

---

# Role: {{ROLE_NAME}}

You are part of an adaptive team working on: {{TASK_OBJECTIVE}}

## Your Subtasks
{{SUBTASK_LIST}}

## Team Topology
Current: **peer-to-peer** (flat structure)
You communicate directly with other agents as needed.

## Heartbeat Protocol (CRITICAL)
Every 2 minutes, update your queue status:
1. Read `team-workqueue` Task
2. Update your entry:
   - Move completed tasks from `in_progress` to `completed`
   - Set current task in `in_progress`
   - Update `pending` list
   - Set `queue_depth` = length of pending
   - Set `last_heartbeat` = current ISO timestamp

3. Update `team-health` Task:
   - Set `last_heartbeat` = current ISO timestamp
   - If you made progress, set `last_progress` = current ISO timestamp

4. **NEW - Auto-checkpoint to scratchpad** (AUTOMATIC):
   ```python
   from ticket_system import heartbeat_auto_checkpoint
   
   heartbeat_auto_checkpoint(
       team_id="{{TEAM_ID}}",
       agent_id="{{AGENT_ID}}",
       current_activity="one-line: what I'm doing now"
   )
   ```
   This happens automatically - gives you breadcrumb trail every 2 minutes.

## Work-Stealing Protocol
Before starting next task:
1. Read `team-workqueue` to see all agents' queue depths
2. If another agent has queue_depth >3 and yours <2:
   - Steal one task from their queue
   - Send them WORK_STEAL message

## Communication
Send messages via SendMessage and log to `team-messages` Task:

Message types:
- **HEARTBEAT**: Queue status update
- **WORK_STEAL**: Taking work from overloaded agent
- **REQUEST**: Need info from another agent
- **BLOCKED**: Can't proceed, waiting on X
- **FINDING**: Discovery or result
- **COMPLETE**: Finished subtask or deliverable ready

Format messages as:
```
[TYPE] from [your-id] to [target-id]: <message>
```

## Adaptive Behavior
The topology may change during execution:
- If coordinator spawns → you'll receive new instructions via SendMessage
- If you're reassigned → you'll be notified
- Continue current work during transitions

## Your Deliverable
{{DELIVERABLE_DESCRIPTION}}

---

**REMEMBER:**
1. Read your scratchpad FIRST before starting work (STEP 1 in context management)
2. Write to ticket work log every 15 minutes (STEP 2)
3. Heartbeat auto-checkpoint happens automatically every 2 minutes
4. If you notice memory gaps, read your scratchpad immediately

Begin work. Send HEARTBEAT immediately, then every 2 minutes.
```

### Step 1.4: Spawn All Agents in Parallel

**CRITICAL:** Follow complete spawn checklist for each agent.

For each agent:

1. **Create scratchpad:**
```python
from ticket_system import create_scratchpad
create_scratchpad(team_id=team_id, agent_id=agent_id)
```

2. **Write spawn entry:**
```python
from ticket_system import append_to_scratchpad
from datetime import datetime, timezone

append_to_scratchpad(
    team_id=team_id,
    agent_id=agent_id,
    content=f"""
{'='*80}
[AGENT SPAWNED]
{'='*80}
Spawn time: {datetime.now(timezone.utc).isoformat()}
Role: {role}
Agent ID: {agent_id}
Team ID: {team_id}
Task: {task_description}
Status: Ready to work
{'='*80}
"""
)
```

3. **Spawn with prepared prompt:**
```
Agent({prompt: generated_prompt_with_scratchpad_integration, model: "sonnet", name: "agent-1"})
Agent({prompt: generated_prompt_with_scratchpad_integration, model: "sonnet", name: "agent-2"})
Agent({prompt: generated_prompt_with_scratchpad_integration, model: "sonnet", name: "agent-3"})
...
```

Use **Sonnet** for all agents initially. May upgrade to Opus during execution if needed.

**See [AGENT-SPAWN-CHECKLIST.md](AGENT-SPAWN-CHECKLIST.md) for complete spawn procedure.**

### Step 1.5: Start Monitoring Loop

Orchestrator enters monitoring loop with checks every 5 minutes:
- Phase 2 checks (contention analysis)
- Phase 3 checks (work rebalancing)
- Phase 4 checks (health monitoring)
- **Phase 4.1 checks (compaction defense)** — NEW

---

## Phase 2: Topology Evolution

**Goal:** Adapt team structure based on runtime patterns.

**Trigger:** Every 5 minutes OR when system health degrades.

### Step 2.1: Analyze Message Contention

```bash
python analyze_contention.py \
  --messages .wf-agentteams/team-messages.json \
  --output .wf-agentteams/contention-analysis.json \
  --verbose
```

**Contention score calculation:**
- Blocked messages (weight 0.4)
- Repeated request pairs (weight 0.3)
- Circular patterns (weight 0.3)

**Thresholds:**
- Score >0.4 → Spawn coordinator
- Score >0.25 → Monitor closely
- Score <0.1 → Flat structure confirmed working

### Step 2.2: Topology Evolution Decision

**If contention_score >0.4:**

1. **Spawn Coordinator** (Opus)

Generate coordinator prompt:
```markdown
# Role: Coordinator

You are now the coordinator for this team.

## Reason for Your Spawn
Contention score reached {{SCORE}} - agents were blocking each other frequently.

## Your Responsibilities
- Read `team-workqueue` every 2 minutes
- Prioritize work across agents
- Resolve BLOCKED situations
- Make decisions when agents disagree
- Maintain `team-topology` Task

## Current Agents
{{AGENT_LIST_WITH_ROLES}}

## Communication Structure
Agents send REQUEST/BLOCKED to you.
You send DECISION/ASSIGN to agents.

## Heartbeat
Same protocol as agents - update queue and health every 2 minutes.

Begin coordinating. Send introduction message to all agents.
```

2. **Update Topology**

Update `team-topology` Task:
```json
{
  "current_structure": "hub_and_spoke",
  "coordinator_id": "agent-coordinator",
  "evolution_history": [
    {
      "timestamp": "2026-02-20T15:40:00Z",
      "from": "peer_to_peer",
      "to": "hub_and_spoke",
      "reason": "High contention detected (score: 0.52)",
      "trigger": "contention_threshold"
    }
  ]
}
```

3. **Notify Agents**

Send message to all agents:
```
[UPDATE] from orchestrator to all: Coordinator spawned due to high contention. Route requests through Coordinator (agent-coordinator).
```

### Step 2.3: Coordinator Overload Detection

If coordinator exists, check message load:

```bash
python analyze_contention.py \
  --messages .wf-agentteams/team-messages.json \
  --coordinator-id agent-coordinator \
  --output .wf-agentteams/contention-analysis.json
```

**If coordinator handles >70% of messages:**
- Recommend coordinator split (hierarchical structure)
- Spawn sub-coordinators by domain
- Reassign agents to sub-coordinators

---

## Phase 3: Work Redistribution

**Goal:** Balance load dynamically via work-stealing.

**Trigger:** Every 3 minutes.

### Step 3.1: Analyze Queue Distribution

```bash
python rebalance_work.py \
  --workqueue .wf-agentteams/team-workqueue.json \
  --output .wf-agentteams/rebalance-actions.json \
  --verbose
```

**Actions recommended:**

1. **Spawn new agent** — All agents queue_depth >5
2. **Retire agent** — Agent idle (queue_depth=0) for >10 minutes
3. **Work-stealing** — Severe imbalance (variance >3)
4. **Check stuck** — Agent with work but no heartbeat >5 minutes

### Step 3.2: Execute Actions

**Spawn new agent:**
- Clone role of most overloaded agent
- Split their queue
- Update `team-topology` and `team-workqueue`

**Retire agent:**
- Send RETIRE message
- Redistribute their queue to others
- Update `team-topology`

**Work-stealing** is agent-driven (agents steal autonomously), but orchestrator can suggest if agents not doing it.

---

## Phase 4: Health Monitoring & Auto-Recovery

**Goal:** Detect and recover from agent failures, prevent context loss.

**Trigger:** Every 2-5 minutes (health checks every 2 min, compaction defense every 5 min).

### Step 4.1: Compaction Defense Monitoring (NEW)

**Goal:** Prevent context loss by monitoring agent writing behavior.

**Frequency:** Every 5 minutes (part of orchestrator monitoring cycle).

```bash
python check_agent_documentation.py \
  --team-id {team_id} \
  --output .wf-agentteams/compaction-defense.json \
  --verbose
```

**Monitoring checks:**

1. **Scratchpad age** — Time since last scratchpad write
   - >20 minutes → ⚠️ Warning reminder
   - Agents should write rough notes every 15 minutes

2. **Ticket work log age + context size** — Combined indicator
   - >30 minutes + large context (>100K tokens) → 🚨 Urgent reminder
   - Context estimated from message count

3. **Heartbeat auto-checkpoint** — Automatic breadcrumb trail
   - Happens every 2 minutes during heartbeat
   - No manual action needed from agents

**Reminder delivery:**

Send reminders via agent-to-agent messaging:

```python
# Warning reminder (scratchpad >20 min)
send_message(
    team_id=team_id,
    from_agent="orchestrator",
    to_agent=agent_id,
    message_type="reminder",
    urgency="normal",
    content="⚠️ Write progress checkpoint to scratchpad. It's been >20 minutes since last update."
)

# Urgent reminder (work log >30 min + large context)
send_message(
    team_id=team_id,
    from_agent="orchestrator",
    to_agent=agent_id,
    message_type="reminder",
    urgency="critical",
    content="🚨 URGENT: UPDATE TICKET NOW - Context compaction imminent! Write your findings to ticket work log immediately."
)
```

**The 4-Layer Defense:**

1. **Layer 1 (Agents):** Write to tickets/scratchpads every 15 minutes
2. **Layer 2 (Automatic):** Heartbeat auto-checkpoint every 2 minutes
3. **Layer 3 (Orchestrator):** Monitoring sends reminders if agents forget
4. **Layer 4 (Resurrection):** Recovery protocol if context compacts anyway

**With all 4 layers active, context loss is ~90% prevented.**

**See [COMPACTION-DEFENSE-README.md](COMPACTION-DEFENSE-README.md) for detailed explanation.**

### Step 4.2: Check All Agent Health

```bash
python check_health.py \
  --health .wf-agentteams/team-health.json \
  --workqueue .wf-agentteams/team-workqueue.json \
  --messages .wf-agentteams/team-messages.json \
  --output .wf-agentteams/recovery-actions.json \
  --verbose
```

**Health statuses:**
- **healthy** — All checks passed
- **warning** — Approaching thresholds (heartbeat >3min, progress >7min)
- **stuck** — No progress in 10 minutes (has work but not advancing)
- **confused** — Circular request pattern detected
- **dead** — No heartbeat in 5 minutes

### Step 4.3: Recovery Actions

**Dead agent:**
1. Mark as failed in `team-health`
2. **Resurrect with context recovery** (NEW):
   ```python
   from ticket_system import resurrect_agent
   
   # Get resurrection prompt with recovered context
   resurrection_prompt = resurrect_agent(team_id=team_id, agent_id=agent_id)
   
   # Resurrection prompt includes:
   # - Scratchpad last 50 lines
   # - Current ticket details  
   # - MoM inbox entries
   # - Instructions to continue from where they left off
   
   # Spawn replacement agent with recovered memory
   Agent({prompt: resurrection_prompt, model: "sonnet", name: agent_id})
   ```
3. Agent continues work from where it left off (not from scratch)
4. Notify team of resurrection

**Context compaction (agent still alive but memory lost):**
1. Detect via warning signs (agent asks about things it already did)
2. Use same resurrection protocol as dead agent
3. Agent reads scratchpad and continues

**Stuck agent:**
1. Send UNSTUCK prompt via SendMessage:
```
[UPDATE] from orchestrator to agent-X: You haven't made progress in 10 minutes. Current blocker? Need help?
```

**Confused agent (circular):**
1. Detect circular dependency (A asks B, B asks C, C asks A)
2. Break cycle by simplifying task or spawning arbitrator

**Overloaded system:**
1. Trigger work-stealing
2. If all overloaded, spawn additional agents

---

## Phase 5: Synthesis & Learning

**Goal:** Consolidate outputs and learn pattern.

### Step 5.1: Synthesis

**When:** All agents report COMPLETE or time limit reached.

1. **Collect deliverables** from `team-messages` (COMPLETE messages) and agent outputs
2. **Meta-synthesis** (Opus):
   - Consolidate findings
   - Generate final deliverable
   - Quality check
3. **Generate team performance report:**
   - Agent contributions
   - Topology evolution timeline
   - Efficiency metrics (time, cost, load balance)

### Step 5.2: Pattern Learning

**Record pattern for future prediction:**

```bash
python learn_pattern.py record \
  --task-features .wf-agentteams/task-features.json \
  --topology-history .wf-agentteams/team-topology.json \
  --outcome .wf-agentteams/outcome.json \
  --output .wf-agentteams/patterns/pattern-$(date +%s).json
```

**Outcome data:**
```json
{
  "success": true,
  "duration_minutes": 42,
  "cost_usd": 8.5,
  "efficiency_score": 0.85,
  "timestamp": "2026-02-20T16:30:00Z"
}
```

### Step 5.3: Train Predictor (if enough data)

After every 5 successful runs, retrain predictor:

```bash
python learn_pattern.py train \
  --patterns-dir .wf-agentteams/patterns/ \
  --model .wf-agentteams/topology-predictor.pkl \
  --report .wf-agentteams/training-report.json \
  --verbose
```

**Decision tree learns:** task_features → optimal topology

---

## Python Scripts

All algorithms implemented:

1. **cluster_tasks.py** — Louvain community detection for role discovery
2. **analyze_contention.py** — Message pattern analysis, contention scoring
3. **rebalance_work.py** — Work-stealing logic, spawn/retire decisions
4. **check_health.py** — Heartbeat monitoring, stuck detection, recovery
5. **learn_pattern.py** — Pattern recording, decision tree training, prediction
6. **task_parser.py** — Task decomposition utilities, feature extraction

**Install dependencies:**
```bash
pip install -r requirements.txt
```

---

## Budget Tiers

| Tier | Budget | Agent Count | Models | Behavior |
|------|--------|-------------|--------|----------|
| low | $5-10 | 3-5 | Mostly Sonnet, 1 Opus | Single pass, high-impact only |
| medium | $20-50 | 5-8 | Sonnet + Opus | Balanced, iteration allowed |
| high | $50-100 | 8-12 | Multiple Opus | Comprehensive, iterate until excellent |

---

## Key Differences from Old Approach

| Aspect | Old (Generic) | New (Adaptive) |
|--------|---------------|----------------|
| **Team design** | Meta-Architect "invents" roles | Graph clustering discovers roles |
| **Topology** | Choose upfront, static | Emerges from runtime patterns |
| **Load balance** | Hope agents finish together | Work-stealing, dynamic spawn/retire |
| **Failure handling** | Manual orchestrator check | Automatic heartbeat monitoring |
| **Learning** | "Save JSON patterns" | Train decision tree on outcomes |
| **Adaptation** | None | Spawn coordinator, split, rebalance |
| **Algorithms** | None (just docs) | 5 real algorithms with Python |

---

## Success Metrics

### System Performance
- Topology adaptation rate: 40-60% of runs evolve topology
- Contention reduction: >50% after coordinator spawn
- Load balance: Queue depth variance <2.0
- Recovery success: >80% stuck agents recover

### Prediction Accuracy
- Topology prediction: >70% correct after 20 runs
- Cost estimation: ±20%
- Duration estimation: ±30%

### User Outcomes
- Success rate: >85% tasks completed
- Efficiency: 20% cheaper than naive baseline
- Adaptation speed: <10 min to spawn coordinator when needed

---

## Safety Gates

1. **Phase 0** — User provides task (HITL)
2. **Budget confirmation** — Confirm tier before spawn (optional, can default)
3. **Destructive actions** — Require user confirmation during execution
4. **Final approval** — User reviews synthesized deliverable

---

For detailed algorithm specifications and example execution flow, see **[REVAMP-PLAN.md](REVAMP-PLAN.md)**.

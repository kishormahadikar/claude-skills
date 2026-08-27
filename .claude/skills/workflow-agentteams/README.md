# Workflow-AgentTeams — Adaptive Swarm Orchestration

**Version 2.0.0** | **Date:** 2026-02-20

An emergent, adaptive multi-agent orchestration system where team structure emerges from task structure and evolves during execution.

---

## What Makes This Different

**Team structure is not designed—it emerges.**

Traditional agent orchestration:
- Pre-define roles → hope they fit
- Choose topology upfront → stuck with it
- Manual intervention when things go wrong
- No learning between runs

**Adaptive Swarm Orchestration:**
- Task decomposition → dependency graph → discovers roles via graph clustering
- Starts flat (peer-to-peer) → spawns coordinator only if contention detected
- Work-stealing → idle agents steal from overloaded agents
- Heartbeat monitoring → auto-recovery from stuck/dead agents
- Pattern learning → trains decision tree to predict optimal topologies

---

## Core Innovations

### 1. Role Discovery via Graph Clustering

**Not:** "LLM invents roles"  
**Instead:** Parse task into dependency graph → Louvain community detection identifies natural clusters → each cluster = role

**Why:** Roles emerge from actual task structure, not LLM guessing.

### 2. Emergent Topology

**Not:** Choose hub-and-spoke vs peer-to-peer upfront  
**Instead:** Start flat → monitor contention → spawn coordinator if score >0.4 → split coordinator if bottleneck

**Why:** Topology adapts to actual agent behavior, not predictions.

### 3. Work-Stealing Load Balancing

**Not:** Hope all agents finish together  
**Instead:** Agents broadcast queue depths → idle agents steal work from overloaded agents → system spawns/retires agents dynamically

**Why:** Prevents some agents stuck while others idle.

### 4. Heartbeat Monitoring & Auto-Recovery

**Not:** Orchestrator manually checks if agents stuck  
**Instead:** Every 2 minutes: heartbeat protocol → detect dead (no heartbeat >5min), stuck (no progress >10min), circular dependencies → spawn replacement or break cycle

**Why:** Autonomous recovery without manual intervention.

### 5. Pattern Learning

**Not:** "Save JSON patterns" (no evolution)  
**Instead:** Record task features + topology outcomes → train scikit-learn decision tree → predict optimal topology for new tasks

**Why:** System learns what works and applies it to future tasks.

---

## Architecture

```
User Task
    ↓
Phase 0: Task Decomposition
    │   - LLM breaks into subtasks + dependencies
    │   - Graph clustering discovers role clusters
    │   - Calculate task features for learning
    │   - Predict initial topology (if model exists)
    ↓
Phase 1: Initial Spawn (Flat Structure)
    │   - Spawn agents for each cluster
    │   - Start peer-to-peer (no coordinator)
    │   - Initialize shared state Tasks
    │   - Agents begin work with heartbeat protocol
    ↓
Phase 2: Topology Evolution (every 5min)
    │   - Analyze message contention
    │   - If score >0.4 → spawn coordinator
    │   - If coordinator overloaded → split
    │   - Update topology, notify agents
    ↓
Phase 3: Work Redistribution (every 3min)
    │   - Check queue imbalance
    │   - Work-stealing recommendations
    │   - Spawn if all overloaded
    │   - Retire if idle >10min
    ↓
Phase 4: Health Monitoring (every 2min)
    │   - Check heartbeats
    │   - Detect stuck agents (no progress >10min)
    │   - Detect circular dependencies
    │   - Spawn replacement for dead agents
    ↓
Phase 5: Synthesis & Learning
    │   - Consolidate deliverables
    │   - Record pattern (features → topology → outcome)
    │   - Retrain predictor every 5 runs
    ↓
Final Deliverable
```

---

## Real Algorithms, Not Buzzwords

All algorithms implemented in Python:

### 1. `cluster_tasks.py` — Graph Clustering
- **Algorithm:** Louvain community detection (networkx)
- **Input:** Task dependency graph
- **Output:** Role clusters with coupling analysis
- **Purpose:** Discover natural roles from task structure

### 2. `analyze_contention.py` — Contention Scoring
- **Algorithm:** Weighted scoring (blocked 0.4, repeats 0.3, circular 0.3)
- **Input:** Inter-agent messages
- **Output:** Contention score + recommendation
- **Purpose:** Decide when to spawn coordinator

### 3. `rebalance_work.py` — Load Balancing
- **Algorithm:** Queue depth analysis + work-stealing recommendations
- **Input:** Agent workqueues
- **Output:** Spawn/retire/steal actions
- **Purpose:** Prevent idle/overload imbalance

### 4. `check_health.py` — Failure Detection
- **Algorithm:** Heartbeat protocol + progress tracking + circular detection
- **Input:** Health data, workqueues, messages
- **Output:** Health status + recovery actions
- **Purpose:** Auto-recovery from stuck/dead agents

### 5. `learn_pattern.py` — Pattern Learning
- **Algorithm:** Scikit-learn decision tree classifier
- **Input:** Historical (features, topology, outcome) tuples
- **Output:** Trained model predicting optimal topology
- **Purpose:** Learn from past runs to predict future

### 6. `task_parser.py` — Utilities
- **Algorithm:** Feature extraction from dependency graph
- **Input:** Task graph
- **Output:** 5 features (num_subtasks, avg_coupling, max_coupling, complexity, parallelizability)
- **Purpose:** Prepare data for pattern learning

---

## Example Execution

**Task:** "Optimize API performance for /users endpoint"

### Phase 0: Decomposition (2 min)
```
Subtasks identified:
1. Analyze database queries
2. Profile API code
3. Check caching layer
4. Propose optimizations (depends on 1,2,3)
5. Implement changes (depends on 4)
6. Validate improvements (depends on 5)

Graph clustering:
- Cluster 1: [1] Database Analysis
- Cluster 2: [2] API Profiling
- Cluster 3: [3] Cache Review
- Cluster 4: [4,5,6] Implementation

Coupling: 0.35 avg, 0.7 max
Recommendation: Start flat, may need coordinator
```

### Phase 1: Initial Spawn (1 min)
```
Spawned 4 agents (all Sonnet):
- agent-1: Database Analyst
- agent-2: API Profiler
- agent-3: Cache Reviewer
- agent-4: Implementation Engineer

Topology: peer_to_peer
All agents start work, send heartbeats.
```

### Phase 2: Runtime at T+15min
```
Contention analysis:
- 5 REQUEST messages between agent-4 and others
- 2 BLOCKED messages from agent-4
- Contention score: 0.45 (threshold: 0.4)

Action: SPAWN COORDINATOR (Opus)
- Coordinator spawned
- Topology: peer_to_peer → hub_and_spoke
- Agents notified: route decisions through Coordinator
```

### Phase 3: Runtime at T+25min
```
Queue analysis:
- agent-1: depth=0 (idle)
- agent-2: depth=0 (idle)
- agent-3: depth=0 (idle)
- agent-4: depth=2 (tasks 5,6)

Action: WORK_STEAL
- agent-1 steals task 6 from agent-4
- Both work in parallel
```

### Phase 4: Runtime at T+30min
```
Health check: All agents healthy
All tasks complete.
```

### Phase 5: Learning (2 min)
```
Pattern recorded:
- Features: 6 subtasks, coupling 0.35, complexity 58
- Topology: peer_to_peer → hub_and_spoke at T+15min
- Outcome: Success, 30min, $7.50

Decision tree updated:
- If avg_coupling >0.3 AND max_coupling >0.6 → predict hub_and_spoke

Next similar task: spawn coordinator from start.
```

---

## Usage

### Install Dependencies

```bash
cd .claude/skills/teamforge
pip install -r requirements.txt
```

**Dependencies:**
- networkx >= 3.0 (graph algorithms)
- scikit-learn >= 1.3 (machine learning)
- joblib >= 1.3 (model persistence)
- python-dateutil >= 2.8 (timestamp parsing)

### Invoke Skill

```bash
/workflow-agentteams "optimize API performance"
/workflow-agentteams --budget=medium "migrate auth to JWT"
/workflow-agentteams "research competitors and create comparison"
```

### Test Algorithms

```bash
# Run all tests
python test_algorithms.py

# Run specific test
python test_algorithms.py --test cluster
python test_algorithms.py --test contention
python test_algorithms.py --test health
```

---

## File Structure

```
.claude/skills/teamforge/
├── SKILL.md                    # Entry point with phase flow
├── REVAMP-PLAN.md              # Complete redesign documentation
├── README.md                   # This file
├── requirements.txt            # Python dependencies
├── cluster_tasks.py            # Graph clustering algorithm
├── analyze_contention.py       # Contention scoring algorithm
├── rebalance_work.py           # Load balancing algorithm
├── check_health.py             # Health monitoring algorithm
├── learn_pattern.py            # Pattern learning algorithm
├── task_parser.py              # Task decomposition utilities
├── test_algorithms.py          # Test suite
└── [legacy files]              # Old design (deprecated)
```

**Runtime state (auto-created):**
```
.wf-agentteams/
├── task-graph.json             # Dependency graph
├── clusters.json               # Role clusters
├── task-features.json          # Features for learning
├── topology-prediction.json    # Predicted topology
├── team-topology.json          # Current structure + history
├── team-workqueue.json         # Agent queues
├── team-messages.json          # Communication log
├── team-health.json            # Health status
├── contention-analysis.json    # Contention scores
├── rebalance-actions.json      # Load balancing actions
├── recovery-actions.json       # Health recovery actions
├── patterns/                   # Historical patterns
│   └── pattern-*.json
└── topology-predictor.pkl      # Trained model
```

---

## Budget Tiers

| Tier | Budget | Agents | Models | Use Case |
|------|--------|--------|--------|----------|
| **low** | $5-10 | 3-5 | Mostly Sonnet | Quick fixes, narrow scope |
| **medium** | $20-50 | 5-8 | Sonnet + Opus | Balanced projects |
| **high** | $50-100 | 8-12 | Multiple Opus | Complex, comprehensive work |

---

## Success Metrics

After 20 runs, expect:

### System Performance
- **Topology adaptation:** 40-60% runs evolve structure
- **Contention reduction:** >50% after coordinator spawn
- **Load balance:** Queue variance <2.0
- **Recovery success:** >80% stuck agents recover

### Prediction Accuracy
- **Topology prediction:** >70% correct
- **Cost estimation:** ±20%
- **Duration estimation:** ±30%

### User Outcomes
- **Success rate:** >85% tasks completed
- **Efficiency:** 20% cheaper than naive baseline
- **Adaptation speed:** <10min to spawn coordinator

---

## Comparison to Other Skills

| Aspect | godlevelanalysis | workstream-swarm | workflow-agentteams |
|--------|------------------|------------------|---------------------|
| **Purpose** | Bug finding | PSO/ACO optimization | Adaptive team orchestration |
| **Structure** | Layer analyzers | Queen + workers | Emergent topology |
| **Adaptation** | v2 allocator | Velocity updates | Contention-based spawning |
| **Learning** | Dedupe findings | Pheromone trails | Decision tree predictor |
| **Recovery** | Resume from checkpoint | Convergence detection | Heartbeat monitoring |

**When to use workflow-agentteams:**
- Multi-domain tasks (not just code analysis)
- Unknown optimal structure upfront
- Long-running tasks needing resilience
- Want system to learn from experience

---

## Design Principles

1. **Emergence over prescription** — Don't design teams, discover them from task structure
2. **Adaptation over prediction** — Start simple, evolve based on behavior
3. **Autonomy over coordination** — Agents self-organize, orchestrator intervenes minimally
4. **Recovery over failure** — System automatically recovers from stuck/dead agents
5. **Learning over repetition** — Every run improves future predictions

---

## Future Enhancements

Potential improvements (not yet implemented):

- **Multi-repo task decomposition** — Span multiple repositories
- **Human-in-the-loop approval** — Pause for user decisions during execution
- **Cost-adaptive scaling** — Automatically adjust agent count based on budget burn rate
- **Cross-run pheromone trails** — Persist successful communication patterns (like workstream-swarm)
- **Agent specialization tracking** — Track which agent types perform best for which subtask types

---

## Ticket System (Jira-Style Work Tracking)

The ticket system provides Jira-style work tracking with tickets, work logs, status management, dependencies, and scratchpads for context preservation across compaction/crashes.

### Core Concepts

**Like real engineers using Jira** — agents write work to tickets continuously so context survives compaction/crashes.

- **Tickets** = formal work records, shared with team
- **Scratchpads** = rough notes, stream of consciousness
- **Work Logs** = timestamped progress entries
- **Findings** = key discoveries during work
- **Deliverables** = final outputs

### Ticket Status Flow

```
TODO → IN_PROGRESS → REVIEW → DONE
          ↓           ↓
       BLOCKED    CANCELLED
```

**Status Transitions:**
- `TODO` → `IN_PROGRESS`, `CANCELLED`
- `IN_PROGRESS` → `BLOCKED`, `REVIEW`, `DONE`, `CANCELLED`
- `BLOCKED` → `IN_PROGRESS`, `CANCELLED`
- `REVIEW` → `IN_PROGRESS`, `DONE`, `CANCELLED`
- `DONE` = Terminal state
- `CANCELLED` = Terminal state

### API Reference

#### Ticket Management

```python
from ticket_system import (
    create_ticket,
    load_ticket,
    save_ticket,
    update_ticket_status,
    add_work_log_entry,
    add_finding,
    add_deliverable,
)

# Create ticket
ticket = create_ticket(
    team_id="team-001",
    title="Database Query Optimization",
    description="Analyze queries for /users endpoint",
    assigned_to="agent-db-optimizer",
    depends_on=["TICKET-001"],  # Optional dependencies
    priority="high"  # low/medium/high/urgent
)
# Returns: {"ticket_id": "TICKET-002", "status": "TODO", ...}

# Load ticket
ticket = load_ticket(team_id="team-001", ticket_id="TICKET-002")

# Update status
ticket = update_ticket_status(
    team_id="team-001",
    ticket_id="TICKET-002",
    new_status="IN_PROGRESS",
    note="Started analysis"  # Optional note
)

# Add work log entry
ticket = add_work_log_entry(
    team_id="team-001",
    ticket_id="TICKET-002",
    entry="Found N+1 query in User.posts"
)

# Add finding
ticket = add_finding(
    team_id="team-001",
    ticket_id="TICKET-002",
    finding="Missing index causes 850ms query time"
)

# Add deliverable
ticket = add_deliverable(
    team_id="team-001",
    ticket_id="TICKET-002",
    deliverable="✅ Migration: add_indexes.sql"
)
```

#### Queries

```python
from ticket_system import (
    get_agent_current_ticket,
    get_blocked_tickets,
    list_tickets,
)

# Get agent's current active ticket
ticket = get_agent_current_ticket(
    team_id="team-001",
    agent_id="agent-db-optimizer"
)

# Get all blocked tickets
blocked = get_blocked_tickets(team_id="team-001")

# List tickets with filters
tickets = list_tickets(
    team_id="team-001",
    filters={"assigned_to": "agent-db-optimizer", "status": "IN_PROGRESS"}
)
```

#### Dependencies

```python
from ticket_system import (
    detect_circular_dependencies,
    calculate_critical_path,
)

# Detect circular dependencies
cycles = detect_circular_dependencies(team_id="team-001")
# Returns: [["TICKET-001", "TICKET-002", "TICKET-001"]]

# Calculate critical path
path, depth = calculate_critical_path(team_id="team-001")
# Returns: (["TICKET-001", "TICKET-003", "TICKET-005"], 3)
```

#### Scratchpads

```python
from ticket_system import (
    create_scratchpad,
    append_to_scratchpad,
    read_scratchpad,
    get_last_scratchpad_update,
)

# Create scratchpad
create_scratchpad(team_id="team-001", agent_id="agent-1")

# Append to scratchpad
append_to_scratchpad(
    team_id="team-001",
    agent_id="agent-1",
    content="Found slow query in users_controller.rb:42"
)

# Read scratchpad (full or last N lines)
content = read_scratchpad(team_id="team-001", agent_id="agent-1")
recent = read_scratchpad(team_id="team-001", agent_id="agent-1", last_n_lines=50)

# Get last update timestamp
timestamp = get_last_scratchpad_update(team_id="team-001", agent_id="agent-1")
```

### Ticket File Format

Tickets are stored as markdown files in `.wf-agentteams/teams/{team-id}/tickets/`:

```markdown
# TICKET-001: Database Query Optimization

**Status:** 🔄 IN_PROGRESS
**Assigned:** agent-database-optimizer
**Created:** 2026-08-26T22:15:00Z
**Updated:** 2026-08-26T22:45:00Z
**Priority:** high
**Depends On:** None
**Blocks:** TICKET-003

---

## Description

Analyze database queries for /users endpoint. Find slow queries, missing indexes.

---

## Work Log

### 2026-08-26T22:20:00Z
Reviewed codebase, found 12 queries hitting endpoint

### 2026-08-26T22:30:00Z
Identified 3 potential bottlenecks

---

## Findings

- Missing index on posts.user_id causes 850ms query time
- Expected improvement: 850ms → 80ms (91% faster)

---

## Deliverables

- ✅ Analysis report: deliverables/db-optimization.md
- ✅ Migration scripts: deliverables/add_indexes.sql
```

### Context Management Protocol

**Multi-Layer Defense Against Context Compaction:**

**Layer 1: Agent Instructions**
- Write to ticket work log every 15 minutes
- Update scratchpad with findings/progress

**Layer 2: Heartbeat Auto-Checkpoint**
- Every 2 minutes: automatic scratchpad checkpoint
- Breadcrumb trail for context recovery

**Layer 3: Orchestrator Monitoring**
- Check last scratchpad update every 5 minutes
- Send reminders if >20 minutes without update

**Layer 4: Agent Resurrection**
- After compaction: read ticket + scratchpad (last 50 lines)
- Restore context and continue work

### Example Usage in Agent Prompts

```python
# In agent prompt
"""
## Context Management (CRITICAL)

Your context will compact when full. Write important info BEFORE this happens.

### MANDATORY: Write Every 15 Minutes

Update your ticket work log:
```python
add_work_log_entry(team_id, ticket_id, "Progress update: found X, next doing Y")
```

Update your scratchpad:
```python
append_to_scratchpad(team_id, agent_id, "Current thinking: ...")
```

**This is NOT optional. If you don't write it down, your work is LOST.**

## After Context Compaction

If you notice you've lost context:
1. Read your ticket: `load_ticket(team_id, ticket_id)`
2. Read your scratchpad: `read_scratchpad(team_id, agent_id, last_n_lines=50)`
3. Continue from where you left off
"""
```

### Example Tickets

See `examples/` directory for sample tickets in different states:
- `TICKET-001-in-progress.md` — Active work with findings
- `TICKET-003-blocked.md` — Blocked on dependency
- `TICKET-004-done.md` — Completed with full work trail

### Testing

```bash
# Run all ticket system tests
python -m pytest test_ticket_system.py -v

# 29 tests covering:
# - Ticket creation and status transitions
# - Work logs, findings, deliverables
# - Dependency tracking and notifications
# - Circular dependency detection
# - Critical path calculation
# - Scratchpad operations
# - Markdown persistence
```

---

## Credits

**Author:** Kishor Mahardikar  
**Version:** 2.0.0 (Complete Revamp)  
**Date:** 2026-02-20

**Inspired by:**
- workstream-swarm (PSO/ACO, cross-run memory)
- godlevelanalysis (complexity scoring, dynamic allocation)
- workstream-fdd (AST-based decomposition, biological algorithms)

**Novel contributions:**
- Louvain clustering for role discovery
- Contention-based topology evolution
- Work-stealing load balancing
- Heartbeat monitoring with auto-recovery
- Decision tree topology prediction

---

For detailed specifications, see **[REVAMP-PLAN.md](REVAMP-PLAN.md)**.  
For execution flow, see **[SKILL.md](SKILL.md)**.

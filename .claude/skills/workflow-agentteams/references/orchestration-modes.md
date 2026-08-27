# Orchestration Modes

**Team execution patterns for workflow-agentteams.**

Orchestration mode determines how agents coordinate and communicate. Meta-Architect chooses the mode based on the communication structure designed in Phase 3.

---

## Overview

| Mode | Communication Structure | Coordination | Use Case |
|------|------------------------|--------------|----------|
| **Hub-and-Spoke** | Centralized | Active Coordinator | Incident response, complex builds |
| **Peer-to-Peer** | Decentralized | Self-organizing | Parallel research, independent analysis |
| **Pipeline** | Sequential | Stage-gated | Data processing, content creation |
| **Matrix** | Parallel→Synthesis | Final consolidation | Comprehensive audits, research synthesis |

---

## Mode A: Hub-and-Spoke (Active Coordinator)

### Structure

```
        Coordinator (decision_maker)
       /     |      \
   Agent1  Agent2  Agent3
  (advisor) (advisor) (executor)
```

### Characteristics

- **Central authority:** One coordinator makes decisions
- **Hierarchical:** Clear authority levels
- **Coordinated:** Coordinator synthesizes and directs
- **Sequential decisions:** Advisors propose → Coordinator decides → Executors implement

### When to Use

✅ **Use when:**
- Need central coordination
- Sequential decisions required
- Clear hierarchy beneficial
- Cross-cutting concerns need synthesis

❌ **Don't use when:**
- Work is fully independent/parallel
- No decision-making needed
- Flat structure preferred

### Examples

- **Incident response:** IC coordinates SMEs, makes mitigation decisions
- **Complex builds:** Architect coordinates engineers across subsystems
- **Migrations:** Migration lead coordinates specialists, manages risk
- **Feature development:** Tech lead coordinates backend/frontend/QA

### Execution Flow

1. **Spawn all agents in parallel:**
   - 1 Coordinator (decision_maker authority)
   - N Advisors (advisor authority)
   - M Executors (executor authority)

2. **Advisors investigate:**
   - Work independently on their domains
   - Send FINDING messages to Coordinator
   - Update team-findings Task

3. **Coordinator synthesizes:**
   - Reads all FINDINGs
   - Identifies patterns/root causes
   - Makes decisions
   - Sends DECISION to team

4. **Executors implement:**
   - Wait for DECISION from Coordinator
   - Execute approved changes
   - Send UPDATE during work
   - Send COMPLETE when done

5. **Coordinator monitors:**
   - Tracks progress
   - Resolves BLOCKED agents
   - Can spawn additional agents if gaps found
   - Signals completion when all done

### Communication Patterns

```
Advisor → FINDING → Coordinator
Advisor → PROPOSAL → Coordinator
Advisor → QUESTION → Another Advisor (copy Coordinator)

Coordinator → REQUEST → Advisor
Coordinator → DECISION → team
Coordinator → APPROVE/REJECT → Advisor

Executor → UPDATE → Coordinator
Executor → BLOCKED → Coordinator
Executor → COMPLETE → Coordinator
```

### Coordinator Responsibilities

- Read all team-findings regularly
- Synthesize discoveries from multiple advisors
- Make decisions based on collective findings
- Delegate work to executors
- Resolve blocks
- Monitor progress
- Signal readiness for synthesis

### Advisor Responsibilities

- Investigate assigned domain
- Report FINDINGs to Coordinator
- Propose solutions (PROPOSALs)
- Answer QUESTIONs from Coordinator or peers
- Don't make decisions independently

### Executor Responsibilities

- Wait for decisions from Coordinator
- Implement approved changes
- Report progress (UPDATE)
- Ask for help if blocked (BLOCKED)
- Signal completion (COMPLETE)
- Don't propose or decide independently

---

## Mode B: Peer-to-Peer (Autonomous Collaboration)

### Structure

```
   Agent1 ↔ Agent2
     ↕       ↕
   Agent3 ↔ Agent4
```

### Characteristics

- **No central authority:** All agents equal
- **Autonomous:** Each agent self-directs
- **Direct communication:** Agents message each other directly
- **Parallel work:** Fully independent execution

### When to Use

✅ **Use when:**
- Highly parallel work
- Minimal dependencies between agents
- No central decision-making needed
- Speed is priority

❌ **Don't use when:**
- Need coordination across domains
- Sequential decisions required
- Risk of conflicts without oversight

### Examples

- **Parallel research:** Each researcher covers different competitor
- **Independent code analysis:** Each analyzer reviews different module
- **Parallel testing:** Each tester covers different test suite
- **Multi-dimensional audit:** Each auditor covers different dimension

### Execution Flow

1. **Spawn all agents in parallel:**
   - All agents have advisor or executor authority
   - No coordinator

2. **Agents work autonomously:**
   - Each focuses on assigned domain
   - Minimal cross-communication
   - Write findings to team-findings
   - Write deliverables to team-deliverables

3. **Agents communicate peer-to-peer:**
   - Send QUESTION if need info from peer
   - Send FINDING to team (broadcast)
   - Minimal coordination overhead

4. **Meta-Architect monitors from outside:**
   - Watches for stuck agents
   - Intervenes only if BLOCKED with no peer response
   - Spawns synthesizer when all complete

5. **All agents signal COMPLETE:**
   - No single coordinator to consolidate
   - Meta-Architect triggers synthesis phase

### Communication Patterns

```
Agent1 → FINDING → team (broadcast)
Agent1 → QUESTION → Agent2 (direct)
Agent2 → FINDING → team (broadcast)
Agent3 → COMPLETE → team (broadcast)
```

### Agent Responsibilities

- Work independently on assigned domain
- Broadcast important FINDINGs to team
- Respond to peer QUESTIONs
- Avoid stepping on others' toes
- Signal COMPLETE when done
- Don't wait for central coordination

### Meta-Architect Role

- Passive monitoring (not in conversation)
- Intervene only if:
  - Agent BLOCKED >5min with no peer response
  - No progress >10min
  - Conflicts detected
- Trigger synthesis when all COMPLETE

---

## Mode C: Pipeline (Sequential Stages)

### Structure

```
   Agent1 → Agent2 → Agent3 → Agent4
  (Stage1)  (Stage2)  (Stage3)  (Stage4)
```

### Characteristics

- **Sequential:** Each stage depends on previous
- **Handoffs:** Output of one is input to next
- **Staged spawning:** Next stage spawned only after previous completes
- **Linear dependency:** Can't parallelize

### When to Use

✅ **Use when:**
- Sequential stages required
- Output of one feeds next
- Clear transformation pipeline
- Each stage is distinct skillset

❌ **Don't use when:**
- Work can be parallelized
- Stages have dependencies in both directions
- Need iteration back to earlier stages

### Examples

- **Data processing:** Extract → Transform → Load → Validate
- **Content creation:** Research → Write → Edit → Publish
- **Feature pipeline:** Design → Implement → Test → Deploy
- **Analysis workflow:** Collect → Analyze → Visualize → Report

### Execution Flow

1. **Spawn Stage 1 agent:**
   - Single agent for first stage
   - Works independently

2. **Stage 1 completes:**
   - Writes output to team-deliverables
   - Sends COMPLETE message

3. **Meta-Architect spawns Stage 2:**
   - Passes Stage 1 output as input
   - Stage 2 agent can QUESTION Stage 1 if needed

4. **Repeat for all stages:**
   - Each stage completes before next spawns
   - Linear progression

5. **Final stage completes:**
   - Last agent writes final deliverable
   - Triggers synthesis phase

### Communication Patterns

```
Stage1 → COMPLETE → Meta-Architect (triggers Stage2)
Stage2 → QUESTION → Stage1 (if clarification needed)
Stage2 → COMPLETE → Meta-Architect (triggers Stage3)
...
StageN → COMPLETE → Meta-Architect (synthesis)
```

### Stage Responsibilities

- Execute assigned stage only
- Read previous stage output from team-deliverables
- Can QUESTION previous stage if unclear
- Write output to team-deliverables
- Signal COMPLETE when stage done
- Don't proceed to next stage (Meta-Architect handles)

### Meta-Architect Role

- Active orchestration (stage gating)
- Spawns next stage only after previous COMPLETE
- Passes context between stages
- Monitors for BLOCKED or failures
- Decides whether to proceed or stop

---

## Mode D: Matrix (Parallel → Synthesis)

### Structure

```
   Coordinator (optional)
         ↓
   Specialist1  Specialist2  Specialist3
   Specialist4  Specialist5  Specialist6
   (all parallel)
         ↓
   Synthesizer (consolidates)
```

### Characteristics

- **Parallel specialists:** All work independently
- **No interim coordination:** Specialists don't talk to each other
- **Final synthesis:** One agent consolidates all findings
- **Comprehensive coverage:** Multiple perspectives

### When to Use

✅ **Use when:**
- Need multiple independent perspectives
- Comprehensive analysis required
- Parallel work with final consolidation
- No dependencies between specialists

❌ **Don't use when:**
- Need coordination during work
- Specialists need to collaborate
- Incremental decisions required

### Examples

- **Comprehensive audit:** Multiple auditors (security, performance, code quality) → consolidated report
- **Competitive analysis:** Multiple researchers (one per competitor) → comparison matrix
- **System assessment:** Multiple specialists (database, API, frontend) → overall health report
- **Multi-dimensional review:** Multiple reviewers (functionality, UX, security) → unified feedback

### Execution Flow

1. **Spawn all specialists in parallel:**
   - 3-6 specialist agents
   - All have advisor authority
   - Work completely independently

2. **Specialists execute:**
   - Each focuses on assigned area
   - No cross-communication
   - Write findings to team-findings
   - Write deliverables to team-deliverables
   - Signal COMPLETE when done

3. **Meta-Architect waits for all COMPLETE:**
   - Monitors progress
   - Doesn't spawn synthesizer until ALL specialists done

4. **Spawn synthesizer:**
   - Opus agent with synthesis expertise
   - Reads ALL specialist outputs
   - Can QUESTION specialists if clarification needed

5. **Synthesizer produces consolidated output:**
   - Identifies patterns across findings
   - Resolves contradictions
   - Produces unified report
   - Signals COMPLETE

### Communication Patterns

```
Specialist1 → FINDING → team-findings (no coordination)
Specialist2 → FINDING → team-findings (independent)
...
SpecialistN → COMPLETE → (monitored by Meta-Architect)

(All complete)

Meta-Architect spawns Synthesizer

Synthesizer → QUESTION → Specialist1 (if needed)
Synthesizer reads all team-findings
Synthesizer → COMPLETE → final deliverable
```

### Specialist Responsibilities

- Work completely independently
- Don't coordinate with other specialists
- Write findings to team-findings
- Focus on depth in assigned area
- Signal COMPLETE when analysis done

### Synthesizer Responsibilities

- Wait for all specialists to complete
- Read ALL specialist findings
- Identify patterns and themes
- Resolve contradictions (or note them)
- Produce consolidated output
- Can QUESTION specialists for clarification

### Meta-Architect Role

- Spawn all specialists in parallel
- Monitor for COMPLETE from all
- Don't spawn synthesizer until all done
- Handle BLOCKED specialists
- Trigger synthesis phase after synthesizer COMPLETE

---

## Hybrid Modes

Some tasks may combine modes:

### Hub-and-Spoke + Matrix

```
        Coordinator
       /           \
   Matrix1         Matrix2
   (specialists)   (specialists)
      ↓               ↓
   Synth1          Synth2
      \               /
        Coordinator
```

**Use for:** Large complex tasks with multiple domains, each needing parallel coverage

### Pipeline with Parallel Stages

```
   Stage1 (single agent)
       ↓
   Stage2 (3 parallel agents)
       ↓
   Stage3 (single synthesizer)
```

**Use for:** Pipeline where one stage naturally parallelizes

---

## Choosing the Right Mode

Decision tree:

```
Is there a clear coordinator/decision-maker role?
├─ Yes → Hub-and-Spoke OR Matrix (with coordinator)
└─ No
   ├─ Are stages sequential?
   │  └─ Yes → Pipeline
   └─ No → Peer-to-Peer OR Matrix (without coordinator)

Do specialists need to coordinate during work?
├─ Yes → Hub-and-Spoke
└─ No → Matrix

Is work fully independent/parallel?
├─ Yes → Peer-to-Peer OR Matrix
└─ No → Hub-and-Spoke OR Pipeline
```

---

## Mode Comparison

| Aspect | Hub-and-Spoke | Peer-to-Peer | Pipeline | Matrix |
|--------|---------------|--------------|----------|--------|
| **Coordination** | High | Low | Medium | Medium |
| **Parallelism** | Partial | Full | None | Full |
| **Decision-making** | Centralized | Distributed | Stage-gated | Final only |
| **Communication overhead** | High | Low | Medium | Low |
| **Flexibility** | High | Low | Low | Medium |
| **Best for complexity** | High | Low-Medium | Medium | High |

---

**Meta-Architect selects orchestration mode based on task structure and team design.**

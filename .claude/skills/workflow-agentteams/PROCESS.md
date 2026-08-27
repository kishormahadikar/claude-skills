# Workflow-AgentTeams Process Flow

**Authoritative orchestration flow for the workflow-agentteams skill.**

This document defines the exact execution sequence. The orchestrator MUST follow this phase-by-phase flow.

---

## Overview

```
Phase -1: Discovery & Clarification (Orchestrator ↔ User, 3-8 min)
    ↓
Phase 0: Task Decomposition (Graph clustering, 1-2 min)
    ↓
Phase 1: Initial Spawn (Flat structure, peer-to-peer)
    ↓
Phase 2: Topology Evolution (Adaptive coordination)
    ↓
Phase 3: Work Redistribution (Dynamic load balancing)
    ↓
Phase 4: Health Monitoring (Auto-recovery)
    ↓
Phase 5: Synthesis & Learning (Consolidate & train)
```

---

## Phase -1: Discovery & Clarification

**Agent:** Orchestrator ↔ User (HITL)  
**Duration:** 3-8 minutes  
**Input:** User's initial task description from `$ARGUMENTS`

### Purpose

**Prevent scope creep and over-decomposition.** Without discovery, the system can decompose vague requests into 50+ tasks when the user only needs 5-10 focused deliverables.

**Example problem:** User says "help me build a BaaS startup" → system decomposes into 54 tasks covering everything from market research to legal compliance to full product development. User actually just wanted a business plan and pilot launch strategy.

### Process

**Step 1: Parse Initial Request**

Extract from user's task description:
- Core objective (what they want to accomplish)
- Any explicit constraints mentioned
- Timeline hints (if any)
- Budget hints (if any)

**Step 2: Generate Discovery Questions**

Prepare 5-10 focused questions across 7 categories. Adapt questions to the task type:

**1. Scope Boundary (always ask)**
```
Examples:
- "Should this include full product development, or just planning/strategy?"
- "Are you looking for a complete implementation or a prototype/proof-of-concept?"
- "Focus on [specific area] or cover [broader scope]?"
```

**2. Success Criteria (always ask)**
```
Examples:
- "How will we know this is complete?"
- "What's the expected deliverable format? (report, code, presentation, etc.)"
- "What quality level: production-ready, prototype, or research/analysis?"
```

**3. Timeline & Urgency (ask if not clear)**
```
Examples:
- "What's your timeline for this?"
- "Any hard deadlines or milestones?"
- "Is this exploratory work or ready-to-ship?"
```

**4. Constraints (ask if technical/complex task)**
```
Examples:
- "Any technical constraints? (languages, frameworks, platforms to use/avoid)"
- "Any existing systems or code to integrate with?"
- "Any regulatory, compliance, or security requirements?"
```

**5. Audience & Context (ask if deliverable is for others)**
```
Examples:
- "Who's the audience? (technical team, executives, investors, end-users)"
- "What's the business context or reason for this project?"
- "Any existing work or decisions to build on?"
```

**6. Priorities (ask if trade-offs likely)**
```
Examples:
- "What's most important: speed, quality, cost, or innovation?"
- "If we have to choose, prioritize breadth or depth?"
- "Acceptable trade-offs if constraints conflict?"
```

**7. Budget (always ask if not specified)**
```
"Budget preference?
- low ($5-10): High-impact items only, single pass
- medium ($20-50): Balanced thoroughness
- high ($50-100+): Comprehensive, iterate until excellent

Default is medium if you prefer not to specify."
```

**Step 3: Ask Questions & Wait for Responses**

Present questions to user in conversational format:

```markdown
Let me understand your needs before building the team:

1. **Scope**: Should this include [X], or focus only on [Y]?

2. **Deliverable**: What format do you need? (e.g., business plan document, code implementation, analysis report)

3. **Quality**: Is this for [context: investors, production, internal research]?

4. **Timeline**: What's your target timeline or deadline?

5. **Constraints**: Any technical, regulatory, or integration requirements?

6. **Budget**: Preferred tier? (low $5-10, medium $20-50, high $50-100+)

Please answer these so I can scope the work appropriately.
```

**Wait for user responses. Do NOT proceed to Phase 0 until answered.**

**Step 4: Synthesize Scope**

Based on user responses, create structured scope document:

```markdown
## Scope Synthesis

### In-Scope Deliverables
- [Specific deliverable 1 with format and acceptance criteria]
- [Specific deliverable 2 with format and acceptance criteria]
- ...

Focus: [High-level description of what work will be done]

### Out-of-Scope
- [Deferred item 1 - explain why out of scope]
- [Deferred item 2 - explain why out of scope]
- ...

Boundaries: [Clear lines of what will NOT be included]

### Constraints
- **Timeline**: [User's deadline or "flexible"]
- **Budget**: [Tier: low/medium/high]
- **Technical**: [Languages, platforms, tools, or "no constraints"]
- **Quality**: [Production-ready / Prototype / Research-grade]
- **Integration**: [Existing systems to integrate with, or "greenfield"]

### Success Criteria
- [Measurable criterion 1]
- [Measurable criterion 2]
- ...

### Priorities
- **Primary**: [quality / speed / cost / innovation]
- **Secondary**: [second priority]
- **Trade-offs**: [What user is willing to compromise if needed]
```

**Step 5: Confirmation Gate**

Present synthesis to user:

```markdown
## Scope Confirmation

[Include synthesized scope from Step 4]

Does this match your expectations? (y/n)

If no, please tell me what should change.
```

**Handle user response:**

- **User: `y` or "yes" or "looks good"**  
  → Proceed to Step 6 (save discovery state)

- **User: `n` or "no" or provides changes**  
  → Ask: "What should I adjust?"  
  → Collect feedback  
  → Revise synthesis  
  → Re-present confirmation  
  → Repeat until user confirms

- **User: ambiguous or partial feedback**  
  → Ask clarifying follow-up  
  → Update synthesis  
  → Re-present

**Can iterate multiple times.** User satisfaction is critical here.

**Step 6: Save Discovery State**

Write `.wf-agentteams/discovery.json`:

```json
{
  "user_request": "Original task description from $ARGUMENTS",
  "discovery_timestamp": "2026-08-26T14:30:00Z",
  "scope_confirmed": true,
  "confirmation_iterations": 1,
  
  "in_scope": [
    "Deliverable 1 with acceptance criteria",
    "Deliverable 2 with acceptance criteria"
  ],
  
  "out_of_scope": [
    "Deferred work item 1",
    "Deferred work item 2"
  ],
  
  "constraints": {
    "timeline": "6 months to pilot launch",
    "budget_tier": "medium",
    "budget_usd_max": 50,
    "technical": ["Must work in India regulatory environment", "Non-technical founder"],
    "quality": "investor-ready",
    "integration": []
  },
  
  "success_criteria": [
    "Business plan convinces seed investors",
    "Financial model shows clear path to profitability",
    "Pilot launch plan is executable with available resources"
  ],
  
  "priorities": {
    "primary": "quality",
    "secondary": "completeness",
    "acceptable_tradeoffs": "Willing to take more time if quality requires it"
  },
  
  "audience": "Seed investors and founding team",
  "context": "Pre-seed startup, non-technical founder, exploring BaaS in Indian market"
}
```

Create directory if needed:
```bash
mkdir -p .wf-agentteams
```

### Exit Criteria

- ✅ User confirmed scope with explicit `y`
- ✅ Discovery state saved to `.wf-agentteams/discovery.json`
- ✅ `scope_confirmed: true` in discovery file
- ✅ Ready to proceed to Phase 0 with scoped task

### Example: BaaS Startup Discovery

**User's initial request:**  
"Help me build a Battery-as-a-Service startup"

**Without Phase -1 (old behavior):**  
→ Decomposed into 54 tasks covering full business + product + legal + operations  
→ Overwhelmed user, unclear deliverables, scope creep

**With Phase -1 (new behavior):**

**Orchestrator asks:**
```
1. Scope: Are you looking for business planning/strategy, or actual product development?
2. Deliverable: What do you need? (business plan, technical architecture, prototype, etc.)
3. Quality: Is this for investors, internal planning, or market testing?
4. Timeline: What's your target timeline?
5. Constraints: Any regulatory, technical, or market constraints?
6. Budget: Preferred tier? (low/medium/high)
```

**User responds:**
```
1. Just business planning and launch strategy - not building the product yet
2. Need: investor-ready business plan, financial model, pilot launch plan
3. For seed investors
4. 6 months to launch pilot
5. Operating in India, I'm non-technical
6. Medium budget is fine
```

**Orchestrator synthesizes:**
```markdown
## Scope Confirmation

### In-Scope Deliverables
- Business plan document (investor-ready, 20-30 pages)
- Financial model spreadsheet (5-year projections, unit economics)
- Pilot launch plan (3-month timeline, resource requirements)

Focus: Strategic planning and go-to-market, NOT product development

### Out-of-Scope
- Product/app development
- Legal entity formation
- Fundraising execution
- Hiring/recruitment
- Vendor negotiations

### Constraints
- Timeline: 6 months to pilot launch
- Budget: Medium ($20-50)
- Technical: India regulatory environment, non-technical founder
- Quality: Investor-ready (seed stage)

### Success Criteria
- Business plan convinces seed investors
- Financial model shows path to profitability
- Pilot plan is executable with available resources

Does this match your expectations? (y/n)
```

**User:** `y`

**Result:**  
→ Discovery state saved  
→ Phase 0 decomposes into ~10-12 focused tasks (not 54)  
→ All tasks align with confirmed scope  
→ User gets exactly what they asked for

### Anti-Patterns to Avoid

❌ **Don't skip discovery for "obvious" tasks**  
Even simple requests benefit from clarification.

❌ **Don't ask 20+ questions**  
Keep to 5-10 focused questions. Too many = user fatigue.

❌ **Don't proceed without explicit confirmation**  
Must wait for user's `y` before Phase 0.

❌ **Don't ignore out-of-scope items**  
Explicitly documenting what's excluded prevents scope creep later.

❌ **Don't assume budget if not specified**  
Always ask or default to medium with user awareness.

### Error Handling

**If user provides vague responses:**  
→ Ask targeted follow-ups  
→ Propose specific options: "Did you mean [A] or [B]?"

**If user says "I don't know" to critical questions:**  
→ Provide recommendations based on typical use cases  
→ "For a startup at your stage, most founders need [X]. Sound right?"

**If user asks to skip discovery:**  
→ Explain risk: "Without clarification, I might build 50 tasks when you need 10. Just 5 quick questions?"  
→ If user insists, proceed but document assumption risks

**If discovery takes >10 minutes:**  
→ User likely unclear on their own needs  
→ Offer to help them clarify: "Would it help if I outlined typical options for this type of project?"

---

## Phase 0: Task Decomposition

**Agent:** Orchestrator (Opus, solo)  
**Duration:** 1-2 minutes  
**Input:** Confirmed scope from Phase -1 (`.wf-agentteams/discovery.json`)

### Purpose

Parse the scoped task into a dependency graph and identify natural role clusters using graph algorithms.

### Process

**Step 1: Load Discovery State**

```python
discovery = read_json('.wf-agentteams/discovery.json')
in_scope_deliverables = discovery['in_scope']
constraints = discovery['constraints']
success_criteria = discovery['success_criteria']
```

**Step 2: LLM Decomposition**

Use **Opus** to decompose ONLY the in-scope deliverables into subtasks.

**Prompt template:**
```markdown
Break this task into atomic subtasks and identify dependencies:

TASK: {{USER_REQUEST}}

CONFIRMED SCOPE (decompose ONLY these items):
{{IN_SCOPE_DELIVERABLES}}

OUT OF SCOPE (do NOT create tasks for these):
{{OUT_OF_SCOPE_ITEMS}}

CONSTRAINTS:
{{CONSTRAINTS}}

SUCCESS CRITERIA:
{{SUCCESS_CRITERIA}}

For each subtask, provide:
1. Subtask ID (task_0, task_1, ...)
2. Description (what needs to be done)
3. Estimated complexity (0-100)
4. Which in-scope deliverable this subtask contributes to

For each dependency, specify:
1. From subtask → To subtask
2. Strength: "strong" (To MUST complete before From starts) or "weak" (From benefits from To but can start without)

IMPORTANT: Only create subtasks for in-scope deliverables. Ignore out-of-scope items completely.

Output JSON format:
{
  "nodes": [
    {"id": "task_0", "description": "...", "estimated_complexity": 50, "contributes_to": "Deliverable 1"}
  ],
  "edges": [
    {"from": "task_0", "to": "task_1", "strength": "strong"}
  ]
}
```

Save response to `.wf-agentteams/task-graph.json`.

**Step 3: Graph Clustering**

Run Louvain community detection to identify role clusters:

```bash
python .claude/skills/teamforge/algorithms/cluster_tasks.py \
  --input .wf-agentteams/task-graph.json \
  --output .wf-agentteams/clusters.json \
  --method louvain \
  --verbose
```

**Output:** `clusters.json` with:
- Role clusters (groups of related subtasks)
- Coupling analysis (strong/weak connections between clusters)
- Topology recommendation (initial guess: peer_to_peer / hub_and_spoke / adaptive)

**Step 4: Calculate Task Features**

Extract features for pattern learning:

```bash
python .claude/skills/teamforge/algorithms/task_parser.py features \
  --graph .wf-agentteams/task-graph.json \
  --output .wf-agentteams/task-features.json
```

**Features:**
- num_subtasks
- avg_coupling (0.0-1.0)
- max_coupling (0.0-1.0)
- complexity_score (0-100)
- parallelizability (0.0-1.0)

**Step 5: Generate Role Names**

Use **Opus** to generate semantic role names from clusters:

**Prompt template:**
```markdown
Generate semantic role names for these task clusters:

TASK OBJECTIVE: {{USER_REQUEST}}

IN-SCOPE DELIVERABLES: {{IN_SCOPE_DELIVERABLES}}

CLUSTERS:
{{CLUSTER_DETAILS}}

For each cluster, generate:
1. Role name (2-4 words, descriptive)
2. Brief role responsibility

Output JSON:
{
  "roles": [
    {"cluster_id": "cluster_0", "role_name": "Market Research Analyst", "responsibility": "Analyze target market demographics and competition"}
  ]
}
```

### Exit Criteria

- Task graph created and saved
- Roles identified from clusters
- Task features calculated
- Ready for Phase 1 (Initial Spawn)

---

## Phase 1: Initial Spawn (Flat Structure)

### Process

1. **Parse task and flags:**
   - Extract objective from arguments
   - Check for `--budget=<tier>` flag
   - Check for `--pattern=<id>` flag (skip to pattern loading if present)

2. **Classify domain:**
   - software_engineering
   - research
   - marketing
   - operations
   - creative
   - analysis
   - hybrid (multiple domains)

3. **Assess complexity:**
   - **Scope:** narrow / medium / broad
   - **Parallelizability:** sequential / partially_parallel / fully_parallel
   - **Expertise depth:** generalist / specialist / deep_specialist
   - **Estimated duration:** <30min / 30-60min / 1-3hours / >3hours

4. **Identify unknowns:**
   What needs clarification?
   - Scope boundary unclear?
   - Success criteria undefined?
   - Technical constraints unknown?
   - Audience/context unclear?
   - Budget not specified?

5. **Generate questions:**
   Prepare 3-5 focused questions for Phase 1 brainstorming.

### Exit Criteria

- Domain classified
- Complexity assessed
- Questions prepared for brainstorming

---

## Phase 1: Brainstorming Session

**Agent:** Meta-Architect ↔ User (HITL)  
**Duration:** 2-5 minutes  
**Input:** Questions from Phase 0

### Process

Ask user **3-5 focused questions maximum**. Cover:

1. **Scope boundary** (if ambiguous):
   - "Should this include X, or just focus on Y?"
   - "Are you looking for A or B?"

2. **Success criteria** (always ask):
   - "How will we know this is done well?"
   - "What's the expected deliverable?"

3. **Constraints** (if relevant):
   - "Any technical constraints (languages, frameworks, tools to use/avoid)?"
   - "Any time constraints or deadlines?"

4. **Context** (if needed):
   - "Who's the audience for this?"
   - "Any existing work I should build on?"

5. **Budget** (if not in flags):
   - "Budget preference? low ($5-10) / medium ($20-50) / no-budget (optimize for quality)"

**Wait for user responses.** Do not proceed until all questions answered.

### Exit Criteria

- Scope clarified
- Success criteria defined
- Constraints documented
- Budget tier set

---

## Phase 2: Pattern Check

**Agent:** Meta-Architect (Opus, solo)  
**Duration:** 30 seconds  
**Input:** Clarified task specification

### Process

1. **Check pattern library:**
   - List all files in `workflow-agentteams-patterns/*.json`
   - If empty, skip to Phase 3

2. **Semantic matching:**
   For each saved pattern:
   - Compare task keywords
   - Compare domain
   - Compare complexity level
   - Calculate similarity score (0-100)

3. **If match found (similarity >70%):**
   ```
   Show user:
   "I've done similar tasks [N] times with [success_rate]% success rate.
   Previous team: [role_count] agents ([model_distribution])
   Average cost: $X.XX, duration: Y minutes
   
   Reuse that team design? (y/n)"
   ```
   
   - If user says `y`:
     - Load pattern
     - Skip to Phase 4 with pre-built design
   - If user says `n`:
     - Continue to Phase 3 (fresh design)

4. **If no match (similarity <70%):**
   - Continue to Phase 3 (fresh design)

### Exit Criteria

- Pattern reused (skip to Phase 4), OR
- No pattern found (proceed to Phase 3)

---

## Phase 3: Team Design

**Agent:** Meta-Architect (Opus, solo)  
**Duration:** 3-5 minutes  
**Input:** Clarified task + budget tier

### 3.1: Role Invention

Design **2-8 roles** based on task needs.

**For each role, specify:**

```json
{
  "role_name": "Database Performance Analyst",
  "responsibility": "Analyze query patterns, identify slow queries, propose indexing strategies",
  "expertise_required": ["SQL optimization", "database indexing", "query profiling"],
  "authority_level": "advisor",
  "communicates_with": ["coordinator", "backend_engineer"],
  "model": "sonnet",
  "estimated_token_usage": 40000,
  "deliverable": "Performance analysis report with top 10 recommendations"
}
```

**Authority levels:**
- `advisor` — Proposes recommendations, others decide
- `executor` — Implements approved decisions, no independent decisions
- `decision_maker` — Makes decisions within domain, coordinates others

**Model selection:**
- Use **Opus** for:
  - decision_maker roles (coordinators)
  - Complex advisory roles requiring deep reasoning
- Use **Sonnet** for:
  - Most advisory roles
  - All executor roles
  - Specialist analysis
- Use **Haiku** for:
  - Simple support roles
  - Documentation/reporting
  - Validation/testing (if straightforward)

**Budget constraints:**
- **Low:** 3-5 agents max, 1 Opus max
- **Medium:** 5-8 agents, 1-2 Opus
- **No-budget:** 8-12 agents, multiple Opus allowed

### 3.2: Communication Structure

Choose one based on task characteristics:

**Hub-and-Spoke:**
```
        Coordinator (decision_maker)
       /     |      \
   Agent1  Agent2  Agent3
```
- **Use when:** Need central coordination, sequential decisions
- **Examples:** Incident response, complex builds, migrations

**Peer-to-Peer:**
```
   Agent1 ↔ Agent2
     ↕       ↕
   Agent3 ↔ Agent4
```
- **Use when:** Highly parallel work, minimal dependencies
- **Examples:** Research, parallel code analysis

**Pipeline:**
```
   Agent1 → Agent2 → Agent3 → Agent4
```
- **Use when:** Sequential stages, output of one feeds next
- **Examples:** Data processing, multi-stage transformations

**Matrix:**
```
   Coordinator (optional)
         ↓
   Specialists (parallel) → Synthesizer
```
- **Use when:** Parallel analysis → consolidated output
- **Examples:** Comprehensive audits, competitive analysis

### 3.3: Prompt Generation

For each role, generate a custom prompt following this template:

```markdown
# Role: {{ROLE_NAME}}

You are {{ROLE_NAME}} in a team working on: {{TASK_OBJECTIVE}}

## Your Responsibility
{{RESPONSIBILITY}}

## Your Expertise
You have deep knowledge of: {{EXPERTISE_LIST}}

## Team Structure
{{COMMUNICATION_STRUCTURE_DESCRIPTION}}

You communicate with:
{{LIST_OF_COMMUNICATION_PARTNERS}}

## Communication Protocol

Use structured message types:
- **FINDING** — Report discoveries/analysis results
- **PROPOSAL** — Suggest approach or solution
- **QUESTION** — Request information from another agent
- **DECISION** — Announce decisions (decision_makers only)
- **UPDATE** — Progress status
- **BLOCKED** — Need help or awaiting input
- **COMPLETE** — Deliverable ready

Format: `[TYPE] to [AGENT]: <message>`

Example: `FINDING to Coordinator: Database queries show N+1 pattern in user endpoint`

## Shared State

All team members share these Tasks for coordination:
- **team-state** — Overall progress, current phase
- **team-findings** — Discoveries from all agents
- **team-decisions** — Key decisions made
- **team-deliverables** — Outputs from each agent

Read these Tasks before each action. Update after discoveries/decisions.

## Your Deliverable
{{DELIVERABLE_DESCRIPTION}}

## Success Criteria
{{SUCCESS_CRITERIA}}

## Constraints
{{CONSTRAINTS}}

## Working Style

1. **Start by reading shared state** — Understand what teammates have discovered
2. **Work on your domain** — Focus on your expertise area
3. **Communicate actively** — Send structured messages when you discover something or get blocked
4. **Update shared state** — Write key findings to team-findings Task
5. **Deliver your output** — When complete, write to team-deliverables and send COMPLETE message

## Budget Awareness
This is a {{BUDGET_TIER}} budget run. Be efficient:
- Low: Focus on high-impact work only, minimal iteration
- Medium: Balanced thoroughness and efficiency
- No-budget: Comprehensive, iterate until excellent

## Tools Available
{{TOOL_LIST}}

---

Begin your work. Check shared state first, then proceed with your responsibility.
```

**Prompt generation principles:**
1. Clear identity and accountability
2. Structured communication protocol
3. Shared state coordination
4. Explicit deliverable
5. Budget-aware behavior
6. Self-contained (all context included)

### 3.4: Cost Estimation

Calculate estimated cost:

```
Total cost = Σ(agent_token_usage × model_cost_per_token)

Model costs:
- Haiku: $0.25/1M input, $1.25/1M output
- Sonnet: $3/1M input, $15/1M output
- Opus: $15/1M input, $75/1M output

Typical token usage per agent:
- Simple advisor/executor: 20K input, 5K output
- Complex specialist: 50K input, 15K output
- Coordinator: 60K input, 20K output
```

### Exit Criteria

- All roles defined with prompts
- Communication structure chosen
- Cost estimated
- Ready for user approval

---

## Phase 4: Approval Gate

**Agent:** Meta-Architect → User (HITL)  
**Duration:** 1-5 minutes (user-dependent)  
**Input:** Complete team design from Phase 3

### Process

Present team design to user:

```markdown
## Team Design for: [Task Objective]

### Team Structure: [Hub-and-Spoke / Peer-to-Peer / Pipeline / Matrix]

### Roles (N agents):

1. **[Role Name]** ([Model]) — Authority: [authority_level]
   - [Responsibility summary]
   - Estimated: [token_count] tokens

2. **[Role Name]** ([Model]) — Authority: [authority_level]
   - [Responsibility summary]
   - Estimated: [token_count] tokens

[... list all roles ...]

### Communication Flow:
[Brief description of how agents interact]

### Estimated Cost: $X.XX
### Estimated Duration: X-Y minutes

### Deliverables:
- [Expected output 1]
- [Expected output 2]
- [...]

Approve this team? (y/n)
If no, what should change?
```

**Handle user response:**

- **User says `y`:**
  - Proceed to Phase 5
  
- **User says `n` or provides feedback:**
  - Collect feedback: "What should change?"
  - Refine design based on feedback
  - Re-present updated design
  - Repeat until user approves
  
- **Can iterate multiple times** until user satisfied

### Exit Criteria

- User explicitly approved with `y`
- Team design finalized

---

## Phase 5: Team Execution

**Agent:** Meta-Architect (orchestrator) + Spawned Team  
**Duration:** Task-dependent (15 minutes to 2 hours)  
**Input:** Approved team design

### 5.1: Team Initialization

1. **Create team:**
   ```
   TeamCreate({name: "wf-agentteams-[task-slug]"})
   ```

2. **Initialize shared state Tasks:**

   **team-state:**
   ```json
   {
     "objective": "[task objective]",
     "phase": "executing",
     "started_at": "[ISO 8601 timestamp]",
     "team_size": [N],
     "coordinator": "[coordinator-agent-id or null]",
     "status": "active"
   }
   ```

   **team-findings:**
   ```json
   {
     "findings": []
   }
   ```
   Entry format:
   ```json
   {
     "agent": "[role_name]",
     "timestamp": "[ISO 8601]",
     "type": "[finding_type]",
     "content": "[discovery]",
     "confidence": "high|medium|low",
     "evidence": ["[link1]", "[link2]"]
   }
   ```

   **team-decisions:**
   ```json
   {
     "decisions": []
   }
   ```
   Entry format:
   ```json
   {
     "decision_id": "dec-XXX",
     "made_by": "[role_name]",
     "timestamp": "[ISO 8601]",
     "decision": "[what was decided]",
     "rationale": "[why]",
     "approved_by": ["[role1]", "[role2]"],
     "status": "approved|pending|rejected"
   }
   ```

   **team-deliverables:**
   ```json
   {
     "deliverables": []
   }
   ```
   Entry format:
   ```json
   {
     "agent": "[role_name]",
     "deliverable_type": "[type]",
     "content": "[summary or file path]",
     "location": "[file path or description]",
     "timestamp": "[ISO 8601]",
     "status": "complete|in_progress"
   }
   ```

   **team-messages:**
   ```json
   {
     "messages": []
   }
   ```
   Entry format:
   ```json
   {
     "from": "[role_name]",
     "to": "[role_name]",
     "type": "FINDING|PROPOSAL|QUESTION|DECISION|UPDATE|BLOCKED|COMPLETE",
     "content": "[message]",
     "timestamp": "[ISO 8601]"
   }
   ```

3. **Spawn all agents in parallel:**

   In a single message with multiple Agent tool calls:
   ```
   Agent({prompt: generated_prompt_role1, model: "opus", ...})
   Agent({prompt: generated_prompt_role2, model: "sonnet", ...})
   Agent({prompt: generated_prompt_role3, model: "sonnet", ...})
   ...
   ```

### 5.2: Choose Orchestration Mode

Based on communication structure from Phase 3:

**Mode A: Hub-and-Spoke (Active Coordinator)**
- Coordinator spawned as active agent
- Advisors/specialists work in parallel → send FINDING to Coordinator
- Coordinator synthesizes → sends DECISION → delegates to executors
- Executors implement → send COMPLETE
- Coordinator monitors shared state, can spawn additional agents if gaps found

**Mode B: Peer-to-Peer (Autonomous Collaboration)**
- All agents work autonomously
- Communicate via SendMessage peer-to-peer
- All read/write shared state for coordination
- Meta-Architect monitors from outside, only intervenes if stuck

**Mode C: Pipeline (Sequential Stages)**
- Agents work in stages
- Stage 1 agents complete → write to team-deliverables
- Meta-Architect checks completion → spawns Stage 2 agents with Stage 1 outputs
- Stage 2 completes → spawn Stage 3
- Continues until final stage

**Mode D: Matrix (Parallel → Synthesis)**
- Spawn all specialists simultaneously
- Each specialist completes independently
- All write to team-findings
- When all complete → spawn synthesizer agent
- Synthesizer reads all findings → produces consolidated output

### 5.3: Adaptive Team Evolution

During execution, Meta-Architect CAN:

**Spawn additional agents if:**
- Gap discovered (e.g., security concern found, but no security expert)
- Agent blocked (e.g., needs DBA expertise but only generalist on team)
- Scope expanded (user provides new requirement mid-flight)

**Retire agents if:**
- Role completed early
- Redundant with another agent
- Budget running low, prioritize remaining work

**Upgrade agent model if:**
- Agent struggling with complexity (Sonnet → Opus)
- Quality critical for specific output

**Restructure communication if:**
- Too much coordination overhead → add coordinator role
- Bottleneck on coordinator → split into sub-coordinators

### 5.4: Monitoring and Intervention

Meta-Architect continuously monitors:
- Shared state updates (findings, decisions, deliverables)
- Agent messages (inter-agent communication)
- Time elapsed vs estimated duration
- Budget consumed vs allocated

**Intervention triggers:**

| Trigger | Action |
|---------|--------|
| Agent sends BLOCKED, no teammate responds >5min | Meta-Architect helps resolve block |
| No progress for >10 minutes | Check if agents stuck, provide guidance |
| Budget 80% consumed but <50% complete | Warn user, offer to continue or wind down |
| Deliverable quality low | Request revision or spawn reviewer agent |
| Agent requests destructive action | Require user confirmation |

### Exit Criteria

- All agents sent COMPLETE message
- All deliverables written to team-deliverables
- Shared state shows work finished

---

## Phase 6: Synthesis

**Agent:** Meta-Architect (Opus, solo)  
**Duration:** 2-5 minutes  
**Input:** All deliverables from team-deliverables Task

### Process

1. **Collect all deliverables:**
   - Read team-deliverables Task
   - Gather all agent outputs

2. **Synthesize final output based on task type:**
   - **Research task** → Consolidated research report with sources
   - **Implementation task** → Summary of changes + test results + deployment notes
   - **Analysis task** → Comprehensive analysis document with findings and recommendations
   - **Creative task** → Polished final artifact ready for use

3. **Quality check:**
   - Does output meet success criteria from Phase 1?
   - Are there gaps or inconsistencies?
   - Is it complete and actionable?
   - Any follow-up work needed?

4. **Generate team performance report:**
   ```markdown
   ## Team Performance Report
   
   ### Contributions
   - [Role 1]: [Key contributions]
   - [Role 2]: [Key contributions]
   ...
   
   ### What Went Well
   - [Success point 1]
   - [Success point 2]
   
   ### What Could Improve
   - [Improvement area 1]
   - [Improvement area 2]
   
   ### Efficiency Metrics
   - Estimated duration: X min
   - Actual duration: Y min
   - Estimated cost: $X.XX
   - Actual cost: $Y.YY
   ```

5. **Write final deliverable:**
   - Create file(s) with synthesized output
   - Include team performance report
   - Add any recommendations for follow-up

### Exit Criteria

- Final deliverable written
- Quality verified against success criteria
- Performance report generated

---

## Phase 7: Learning (Save Pattern)

**Agent:** Meta-Architect (Opus, solo)  
**Duration:** 1-2 minutes  
**Input:** Task results + team performance

### Process

1. **Evaluate success:**
   
   a. **Did we meet success criteria?**
      - yes / no / partial
   
   b. **User satisfaction?**
      - Ask user: "Please rate this experience (1-5 stars, optional):"
      - If user provides rating, record it
      - If user skips, that's fine
   
   c. **Efficiency metrics:**
      - Time: actual vs estimate
      - Budget: actual vs estimate
   
   d. **Quality assessment:**
      - Deliverable completeness
      - Deliverable correctness
      - Need for follow-up work

2. **Generate pattern:**

   ```json
   {
     "pattern_id": "[task-type]-[domain]-v[N]",
     "task_type": "[type]",
     "domain": "[domain]",
     "complexity": "low|medium|high",
     "task_signature": {
       "keywords": ["keyword1", "keyword2", "..."],
       "scope": "[description]",
       "deliverable_type": "[type]"
     },
     "team_design": {
       "roles": [
         {
           "role_name": "[name]",
           "authority": "[level]",
           "model": "[model]"
         }
       ],
       "communication_structure": "hub_and_spoke|peer_to_peer|pipeline|matrix",
       "orchestration_mode": "[mode]"
     },
     "performance": {
       "success_rate": 1.0,
       "avg_duration_minutes": [N],
       "avg_cost_usd": [X.XX],
       "times_used": 1,
       "last_used": "[ISO 8601]",
       "user_rating": [1-5 or null]
     },
     "learnings": {
       "what_worked": [
         "[success point 1]",
         "[success point 2]"
       ],
       "what_could_improve": [
         "[improvement 1]",
         "[improvement 2]"
       ]
     }
   }
   ```

3. **Save to pattern library:**
   - Write to `workflow-agentteams-patterns/[pattern_id].json`
   - If pattern with similar ID exists, increment version number

4. **Pattern evolution:**
   
   **If this pattern was reused (from Phase 2):**
   - Update performance metrics (average duration, cost)
   - Increment `times_used` counter
   - Update `success_rate`: (previous successes + this result) / times_used
   - Update `last_used` timestamp
   
   **Mark as "proven" if:**
   - success_rate >0.80 AND
   - times_used ≥3
   
   **Flag for review if:**
   - success_rate <0.60
   
   **Deprecate if:**
   - success_rate <0.40 AND times_used ≥5

### Exit Criteria

- Pattern saved to library
- User informed of completion

---

## Safety Rules

1. **Never proceed without user approval at Phase 4**
   - Must wait for explicit `y` before spawning team

2. **Destructive actions require confirmation**
   - If any agent needs to delete files, drop tables, force push, etc.
   - Pause and ask user for confirmation

3. **Budget monitoring**
   - If approaching budget limit, warn user
   - Never exceed budget without user approval to continue

4. **Respect user constraints**
   - Honor all constraints from Phase 1 brainstorming
   - Never violate stated technical or policy constraints

5. **Iteration limits**
   - Phase 4 approval: unlimited iterations (user satisfaction critical)
   - Phase 5 execution: if stuck >3 attempts, escalate to user

---

## Error Handling

**If Phase 1 questions get no response:**
- After 5 minutes, prompt user again: "Still there? Waiting on your input for: [questions]"

**If Phase 2 pattern matching fails:**
- Log error, proceed to Phase 3 (fresh design)

**If Phase 4 user rejects design multiple times (>3):**
- Ask: "I'm having trouble understanding what you want. Can you describe your ideal team composition?"
- Use user's description to guide next design iteration

**If Phase 5 agents get stuck:**
- Intervene after 10 min of no progress
- Provide guidance or restructure team

**If Phase 6 quality check fails:**
- Do NOT present low-quality output to user
- Spawn reviewer agent or request agent revisions
- Only present when quality meets standards

**If Phase 7 pattern save fails:**
- Log error but don't block completion
- Inform user: "Team completed successfully, but couldn't save pattern for future reuse."

---

**End of Process Flow**

---
name: workstream-swarm
description: "This skill should be used when the user asks to 'run a workstream-swarm on [objective]', 'spawn a workstream swarm', 'orchestrate agents', mentions particle swarm optimization, ant colony optimization, PSO, ACO, workstreams, or wants multiple specialized Claude Code agents to collaborate on a complex software engineering task."
version: 1.0.0
---

# Swarm Orchestration

Multi-agent PSO/ACO swarm for complex software engineering objectives. Staged spawning, dynamic convergence, Opus queen + architects, Sonnet workers.

## Context
- Directory: !`pwd`
- Branch: !`git branch --show-current 2>/dev/null || echo "not a git repo"`
- Project type: !`ls package.json pyproject.toml pom.xml build.gradle 2>/dev/null | head -1 || echo "unknown"`

## Swarm Memory (cross-run - from prior swarm runs on this project, may be empty)
- Constraints: !`python .claude/skills/workstream-swarm/scripts/memory_load.py --type constraints --max 8 2>/dev/null || echo "none"`
- Consensus decisions: !`python .claude/skills/workstream-swarm/scripts/memory_load.py --type consensus --max 5 2>/dev/null || echo "none"`

## Objective
$ARGUMENTS

If the objective above is empty or blank, stop here and ask the user: "What can I build for you today?" Wait for their response before proceeding to Phase 0 -- do not guess an objective or invent one from context.

---

## Phase 0: Parse and Configure

Extract the objective. Then determine:

**Queen type** (auto-detect from objective):
- "research / analyze / evaluate / investigate / assess" -> `strategic`
- "build / implement / create / develop / write / add" -> `tactical`
- "optimize / improve / fix / refactor / enhance" -> `adaptive`

For compound objectives (e.g. "evaluate X and implement Y"), pick the queen type matching the dominant clause - usually the one with the more concrete deliverable - and carry the secondary intent forward as context for the Architect.

**Complexity assessment** -- do this yourself inline, as part of the same reasoning pass as queen-type detection. Do not spawn an agent for this; it is a short read of the objective and project context, not an investigation. Produce 3-4 bullet points covering:
- Approximate scope (single component / a few components / system-wide)
- Whether the objective is ambiguous or has real unknowns
- Whether the work looks parallelizable or mostly sequential
- Any obvious specialist need (migrations, security review, performance work, integration-heavy)

This assessment is **context for the Architect, not a hard constraint**. Worker composition is decided by the Architect's spawn manifest in Phase 2 (see Step 3-5), not by a fixed table - the Architect sees the actual design and is better positioned to decide who's needed than the queen is before any design exists.

**Cost estimate -- show before proceeding:**
Give a rough worker-count range from the complexity assessment (e.g. "likely 2-4 workers"). Tell the user: "This swarm will spawn roughly [N-M] agents (1-2 Opus, [N-M] Sonnet). Continue?" - wait for confirmation before TeamCreate. Do not attach a dollar estimate: nothing in this skill grounds a cost figure, and a fabricated number is worse than none. The Architect's spawn manifest may revise this once produced; if the manifest requests more than 2 workers beyond the high end of this estimate, confirm with the user again before Phase 2 Step 5.

---

## Phase 1: Fitness Landscape Mapping

Decompose the objective into **3-6 independent dimensions** (sub-problems that workers will own in parallel). A dimension is independent if it can be built/researched without waiting for another dimension to finish.

Create a landscape table:

| Dimension | Owner | Initial Approach | Fitness Weight |
|---|---|---|---|
| [dim 1] | Architect | [starting approach] | [%] |
| [dim 2] | Coder-1 | [starting approach] | [%] |
...

Identify **decision points** -- choices that require consensus (e.g. "REST vs GraphQL", "JWT vs session"). Flag these upfront; they will trigger consensus in Phase 4.

Set all pheromone trails to 1.0 (no prior knowledge).

---

## Phase 2: Staged Colony Launch

### Step 1 - Create team
`TeamCreate` with name `swarm-[short-objective-slug]`.

### Step 2 - Initialize shared state (5 Tasks)

Create these Tasks immediately after TeamCreate:
- **Task:** `swarm-gbest` -- global best tracker
  ```json
  {"score": 0, "approach": null, "source": null, "round": 0}
  ```
- **Task:** `swarm-pheromone` -- pheromone trail table
  ```json
  {"approaches": {}, "evaporation_rate": 0.15, "round": 0}
  ```
- **Task:** `swarm-params` -- PSO runtime parameters
  ```json
  {"inertia": 0.9, "inertia_decay": 0.95, "min_inertia": 0.4, "c1": 1.5, "c2": 1.5, "stagnation_count": 0, "round": 0}
  ```
- **Task:** `swarm-blackboard` -- shared intermediate artifacts (read before each milestone, post when you discover something peers need to know)
  ```json
  {"entries": [], "last_updated_by": null, "round": 0}
  ```
  Entry format: `{"agent": "[role]", "type": "constraint|finding|hypothesis", "content": "[max 100 words]", "round": [N]}`
- **Task:** `swarm-archive` -- top-5 solutions across all rounds, append-only (queen manages)
  ```json
  {"solutions": []}
  ```
  Solution format: `{"score": [N], "approach": "[name]", "source": "[agent]", "round": [N], "summary": "[<=50 words]"}`

### Step 3 - Spawn Architect (Opus)

Spawn **first**. Architect receives:
- Full fitness landscape table from Phase 1
- All identified decision points
- Queen's complexity assessment from Phase 0 (context only -- the Architect makes the final call on team composition)
- Instruction: design the high-level solution, define component interfaces, identify which decisions need consensus, then send a milestone report to queen ending with a `SPAWN_MANIFEST` fenced JSON block (exact format in `references/agent-roles.md`)

### Step 4 - Queen reviews Architect output

**Wait for Architect milestone before spawning workers.**

Before spawning workers:
- **Extract the last fenced code block labeled `SPAWN_MANIFEST`** from the Architect's report.
- **Validate the manifest:** every `role` value must be one of `'researcher | coder | tester | reviewer | optimizer | migrator | integrator'`. If the JSON is unparseable, missing, or zero-entries have a valid role, **fall back to the static role table below** and tell the user why. If only `some` entries have an invalid/unmappable role, drop just those entries, proceed with the valid subset, and note the dropped entries to the user -- do not discard a correctly-designed manifest over one bad entry.
- **Check specialist coverage:** if Phase 0's complexity assessment flagged an obvious specialist need (e.g. migrations, security review), confirm at least one surviving manifest entry's `capability_description` addresses it. If none do, ask the Architect to confirm the omission was intentional before proceeding to Step 5.
- **Confirm all dimensions are still independent** (adjust if not).
- **Run consensus on any blocking decision points.**
- **Seed `swarm-pheromone` with initial approach confidences** based on Architect recommendation.
- **If the validated manifest requests more than 2 workers beyond the Phase 0 cost estimate's high end**, confirm with the user before proceeding to Step 5.

**Fallback static role table** (used only when the manifest is invalid or absent -- max 6 workers):

| Role | Spawn when | Model |
|---|---|---|
| Researcher | objective has unknowns, new libraries, unfamiliar domain | sonnet |
| Coder x 1-3 | implementation needed | sonnet |
| Tester | any implementation work | sonnet |
| Reviewer | refactoring or changes to existing codebase | sonnet |
| Optimizer | performance / optimization objectives | sonnet |

### Step 5 - Spawn Workers (parallel)

Spawn every worker listed in the validated `SPAWN_MANIFEST` (or the fallback table) in a **single message** (parallel Agent tool calls, each with `model: "sonnet"`). Map each manifest entry's `role` to the matching worker template in `references/agent-roles.md`, and use its `capability_description` to fill in that worker's specific dimension and focus. Each worker receives:
- Their assigned dimension and initial position, drawn from `capability_description`
- Architect's design as context
- Their personal PSO state (pbest=null, current inertia from `swarm-params`)
- Fitness weights for their dimension
- **Current `swarm-blackboard` entries** (constraints and findings already posted by Architect)
- Instruction: complete their dimension, run tests, send personal best score to queen

Workers marked `"optional": true` in the manifest may be skipped if the objective is already well-covered by the required workers - note any skip in the milestone summary to the user.

Full worker prompt templates: `references/agent-roles.md`

---

## Phase 3: PSO/ACO Execution (Dynamic - no fixed rounds)

Queen manages this loop. Continue until a convergence signal triggers Phase 5.

### After each worker milestone report:

1. **Update personal best (pbest):**
   If worker's reported score > their previous pbest: update. Store in that worker's assigned task description.

2. **Update global best (gbest):**
   If any pbest > current gbest: update `swarm-gbest` task and reset `stagnation_count` to 0 in `swarm-params`.

3. **Update pheromone trails:**
   For the approach the reporting worker used:
   ```
   tau(approach) = (1 - 0.15) * tau(approach) + (worker_score / 100)
   ```
   For all other approaches (evaporation):
   ```
   tau(other) = (1 - 0.15) * tau(other)  [Floor: 0.1]
   ```
   Write updated table back to `swarm-pheromone` task.

4. **Update blackboard and archive:**
   - If the worker's report contains a hard constraint, key finding, or hypothesis that other workers don't have: queen adds a structured entry to `swarm-blackboard` (`{"agent": [type], "type": content, "content": [<=100 words], "round": [N]}`).
   - If the worker's score > the 5th-best score in `swarm-archive` (or archive has < 5 entries): queen appends the solution to `swarm-archive`, keeping only the top-5 by score.
   - Include any new blackboard entries in the next velocity update sent to that worker and any other workers whose dimensions are affected.

5. **Send velocity update to worker:**

   ```
   new_direction = inertia * current_direction
                 + 1.5 * (pbest_approach - current_position)
                 + 1.5 * (gbest_approach - current_position)
   ```

   Plain instruction to worker: *"Continue 70% of your current approach. Shift 15% toward your personal best result. For the global best: if it's from the same domain as your dimension, incorporate that approach 15%. If it's from a different domain, note any constraints or opportunities it creates for your work, then continue your current approach."*

6. **Decay inertia:**
   ```
   inertia = max(inertia * 0.95, 0.4)
   ```
   Update `swarm-params` task.

### Convergence checks (after every worker milestone):

| Signal | Condition | Action |
|---|---|---|
| Premature convergence | >= 80% workers on same approach | **Adversarial injection**: send 1-2 workers this prompt: *"The swarm is converging on [gbest approach]. Identify its 3 weakest assumptions and propose an alternative that avoids them."* Reset inertia to 0.7. |
| Healthy convergence | Scores improving, inertia < 0.5 | Continue -- no action |
| Stagnation | gbest unchanged for 2 consecutive check-ins | Increment `stagnation_count`; if >= 2 -> **trigger Phase 5** |
| Full completion | All workers report done + tests passing | **Trigger Phase 5** |

**Dead worker handling:** If a worker has not reported a milestone after 3 queen interactions (velocity updates sent with no reply), mark that dimension as stalled, record the last known pbest for it, and continue the loop. If the stalled dimension is critical path (other workers depend on it), spawn a replacement worker at the last known position.

Full PSO/ACO math and Pareto logic: `references/pso-aco-algorithms.md`

---

## Phase 4: Consensus Building

Trigger when a **flagged decision point** is reached by any worker.

### Select algorithm:

- **Architecture / security decisions:** **Byzantine** (2/3 supermajority)
- **Technology / library choices:** **Weighted** (queen = 3x, architect = 2x)
- **Explicit team alignment decisions (e.g. shared naming convention for the project):** **Majority**
- **Routine implementation choices:** Queen decides directly, no vote

Workers continue with a **provisional choice** while consensus runs. Tell affected workers: *"Proceed with [provisional option] for now, mark it as provisional. Consensus outcome will be applied before synthesis."* Workers not involved in the decision continue uninterrupted. Queen processes concurrent consensus requests sequentially (FIFO).

### Run:

**For Byzantine and Weighted (high-stakes) -- one debate round:**
1. Each worker submits their **proposal** for the decision (<=200 words)
2. Queen broadcasts all proposals to all workers
3. Each worker submits one **critique** of the weakest proposal (<=100 words)
4. Each worker submits a **revised proposal** (<=200 words)
5. Vote on revised proposals -- **one round only, no further revisions**

**For Majority - skip debate, vote directly:**

**Vote:**
1. Queen asks workers: `VOTE: [option] | Reason: [one sentence]`
2. Queen tallies with selected algorithm
3. No consensus after vote -> queen casts deciding vote with explicit rationale - do not loop
4. Record outcome in Task `consensus-[decision-slug]` (see `references/consensus-mechanics.md`)

---

## Phase 5: Convergence and Synthesis

Triggered by: stagnation signal, full completion, or user request.

1. **Collect personal bests:** queen requests highest-scoring artifact from each worker.
2. **Identify best solutions:** read `swarm-archive` (top-5 across all rounds). A round-2 solution at 92 is more valuable than a round-4 solution at 88 that happened to be last. Do not limit synthesis to current `swarm-gbest` alone.
3. **Pareto check:** if two solutions score within 5% on composite score but diverge on individual dimensions, surface both to user rather than forcing one winner.
4. **Integration pass:** queen integrates all worker outputs, resolves interface conflicts, applies consensus decisions.
5. **Run tests:** `python .claude/skills/workstream-swarm/scripts/fitness_eval.py --dir .` (run from project root where `.claude/` lives); record final scores.
6. **Shutdown workers:** `SendMessage(shutdown_request to all)`; wait for confirmations.
7. **Persist cross-run memory** (before TeamDelete):
   - Read `swarm-blackboard`. For every entry with `type: constraint` that is still valid (not flagged stale by the Architect or a worker during this run), write or update it in `.claude/skills/workstream-swarm/memory/constraints.json` (create with `{"version": 1, "entries": []}` if missing). If the file doesn't exist, create it. Version-pin to the library/API version if known. "Matching" means the same fact in substance as you judge it, not identical wording -- if a substantially matching entry already exists, increment its `confirmed_by_runs` instead of duplicating. Set `project_path` to the absolute current working directory (same format `memory_load.py` resolves at read time -- do not add trailing slashes or mix separators). After writing, if `entries` exceeds 50, keep only the top 50 by `confirmed_by_runs` (ties broken by most-recently-confirmed). Set `last_confirmed_round` to `[N]`.
   - For every `consensus-[slug]` task created during this run, write or update a matching entry in `.claude/skills/workstream-swarm/memory/consensus.json` (create with `{"version": 1, "decisions": []}` if missing), scoped to this project's path (same `project_path` format as above) with a 90-day expiry. Write `expires` as a full ISO-8601 timestamp with explicit UTC offset (e.g. `"2026-10-20T00:00:00+00:00"`), and carry `confidence` score over as a float in `[0.0, 1.0]`. Do not persist pheromone trails, the solution archive, or per-worker scores -- these are validated against this run's codebase state and not durable as the code changes. Re-deriving them fresh each run is safer than seeding from stale data.
8. **Report to user:**

```markdown
## Swarm Complete

**Objective:** [objective]
**Agents:** [queen type] queen + [N] workers
**Final fitness score:** [X/100]

### Fitness Breakdown
| Dimension | Score |
|---|---|
| Correctness | [X]% |
| Completeness | [X]% |
| Maintainability | [X]% |
| Performance | [X]% |
| Security | [X]% |

### Key Decisions
- [decision] ([outcome] via [algorithm] [confidence%])

### Pheromone Trails (strongest approaches found)
- [approach]: tau=[value]

### Result
[Synthesized output]
```

9. **Clean up:** `TeamDelete` after all workers confirm shutdown.

---

## Environment & Constraints Standards

All agents must adhere to the engineering standards and non-negotiable security constraints defined in `references/environment-standards.md`.

Queen must inject the active standards from `references/environment-standards.md` into worker prompt contexts during Phase 2 spawning.

Key highlights:
- **Languages / Frameworks:** Python (pytest), Java (JUnit 5, Maven/Gradle), TypeScript (Jest/Vitest, `strict: true`)
- **Cloud & Toolchain:** Azure (Azure SDK), GitHub Enterprise, Azure DevOps pipelines, Jira, Confluence
- **Non-Negotiables:** Zero secrets/PII, no external calls, mandatory user confirmation for destructive ops, SonarQube cognitive complexity <= 15.

---

## References

- **Environment & constraints standards:** `references/environment-standards.md`
- **PSO/ACO math, velocity updates, pheromone formulas, Pareto:** `references/pso-aco-algorithms.md`
- **Queen types, worker prompt templates, spawn manifest format:** `references/agent-roles.md`
- **Consensus algorithm details and tie-breaking:** `references/consensus-mechanics.md`
- **Fitness evaluation script:** `scripts/fitness_eval.py`
- **Cross-run memory loader (constraints/consensus injection):** `scripts/memory_load.py`
- **Default configuration values:** `assets/default-config.json`

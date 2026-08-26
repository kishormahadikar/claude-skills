# Workstream Swarm Orchestration Skill

A Claude Code skill that orchestrates multiple AI agents to solve complex software engineering tasks using parallel workstreams, **Particle Swarm Optimization (PSO)**, **Ant Colony Optimization (ACO)**, and several supporting coordination algorithms.

**Author:** kishormahadikar
**Version:** 1.0.0

---

## What It Does

Invoke the skill with any software engineering objective:

---
/workstream-swarm "Build a JWT authentication service with refresh token support"
/workstream-swarm "Analyse and refactor the payment processing module for SonarQube compliance"
/workstream-swarm "Evaluate which messaging library best fits our Azure-based microservices"
---

The skill automatically:
- Decomposes the objective into parallel workstreams
- Spawns a coordinating queen agent (Opus) and specialised worker agents (Sonnet)
- Coordinates them using swarm intelligence - agents share discoveries, challenge each other, and converge on the best solution
- Runs your test suite to validate the result
- Delivers a synthesised output with a fitness breakdown and key decisions explained

---

## Algorithms

### 1. Particle Swarm Optimization (PSO)

PSO is a population-based optimisation algorithm inspired by the collective movement of bird flocks or fish schools. Each agent is a **particle** navigating a solution space.

**Core mechanics:**
- Each particle has a **"position"** (current approach), a **"velocity"** (direction of refinement), a **"personal best"** (**`pbest`** - the best solution it has found), and awareness of the **"global best"** (**`gbest`** - the best solution any particle has found).
- After each milestone, the particle updates its velocity:

---
v(t+1) = w * v(t) + c1 * r1 * (pbest - x(t)) + c2 * r2 * (gbest - x(t))
x(t+1) = x(t) + v(t+1)
---

| Parameter | Value | Role |
|---|---|---|
| `w` | 0.9 -> 0.4 (adaptive) | Inertia: how much past direction carries forward |
| `c1` | 1.5 | Cognitive: pull toward personal best |
| `c2` | 1.5 | Social: pull toward global best |

**Mapped to agents:** Each agent receives a velocity update as a plain instruction - "Continue 70% of your current approach, shift 15% toward your personal best result, and 15% toward the swarm's best result." The inertia starts high (broad exploration early) and decays toward 0.4 (committed refinement later), automatically shifting the swarm from divergent exploration to convergent exploitation.

**Adaptive inertia:** `w(t+1) = max(w * 0.95, 0.4)` after each milestone. Resets to 0.7 if premature convergence is detected.

**Shared state:** **`swarm-gbest`** and **`swarm-params`** tasks store the global best and current inertia, readable by all agents.

---

### 2. Ant Colony Optimization (ACO) - Pheromone Trails

ACO is inspired by how ants find the shortest path to food: they deposit chemical pheromones on paths they travel, and future ants preferentially follow high-pheromone paths. Pheromones evaporate over time, so bad paths are gradually forgotten.

**Core mechanics:**
- A **pheromone table** tracks confidence in each approach: `{"approach": tau}`.
- When a worker produces a good result using an approach, pheromone is deposited:

---
tau(approach) = (1 - 0.15) * tau(approach) + (score / 100)
---

- All other approaches evaporate each round:

---
tau(other) = (1 - 0.15) * tau(other)  [floor: 0.1]
---

- Workers select their starting approach by preferring the one with the **highest tau**, weighted against their domain expertise (a Tester rates testable approaches higher; a Researcher rates well-documented ones higher).

**Why it works for agents:** This is **stigmergy** - indirect coordination through a shared environment. Agents don't need to directly tell each other "use JWT" - they just deposit pheromone on JWT when it works, and future agents gravitate toward it naturally. Bad approaches decay and are forgotten without anyone actively discarding them.

**Shared state:** **`swarm-pheromone`** task stores the full table, updated by the queen after every milestone.

---

### 3. Digital Blackboard

The blackboard is a shared workspace where agents post structured **intermediate artifacts** - not just final answers.

**Why PSO/ACO alone isn't enough:** Pheromone trails encode **quality scores**. They can't encode **content** - the specific constraint the Architect discovered, the library limitation a Coder hit, the gap in coverage the Tester found. Without a blackboard, agents re-discover the same information independently, wasting compute.

**How it works:**
- The Architect posts hard constraints before workers are spawned (e.g. "Azure Blob SDK v12 does not support synchronous `upload_blob` in Python 3.10+").
- Workers read the blackboard before starting their dimension.
- Workers post their own constraints, findings, and hypotheses as they discover them.
- The queen propagates new entries to affected workers in the next velocity update.

**Entry format:**
```json
{
  "agent": "Architect",
  "type": "constraint",
  "content": "Azure Blob SDK v12 requires async context - all upload operations must use 'async with BlobClient' pattern",
  "round": 0
}
```

**Types:** `"constraint"` (rules out approaches), `"finding"` (informs others' work), `"hypothesis"` (testable claim other agents can verify).

---

### 4. Adversarial Injection (Premature Convergence Prevention)

If >= 80% of workers converge on the same approach, the swarm risks locking into a suboptimal solution - especially when an Opus Architect sets a strong early frame that Sonnet workers comply with rather than challenge.

**How it works:** When convergence is detected, the queen sends 1-2 workers an adversarial prompt:

> *"The swarm is converging on [gbest approach]. Identify its 3 weakest assumptions and propose an alternative that avoids them."*

Inertia is simultaneously reset to 0.7, re-opening the exploration window. The adversarial agent's findings are posted to the blackboard so other workers can evaluate the counterproposal.

**Basis:** This implements the information-theoretic intuition that if all agents share the same information, no new information is being generated. Forcing explicit contrast is the fastest way to restore epistemic diversity.

---

### 5. Consensus-by-Debate

For high-stakes decisions (architecture, security choices, technology selection), a simple vote on first proposals selects the modal answer, not the best-reasoned one.

**How it works (Byzantine and Weighted consensus only):**
---
Round 1 - Proposals: Each worker submits their position (<=200 words)
Round 2 - Critique:  Each worker targets the weakest proposal (<=100 words)
Round 3 - Revision:  Each worker revises their position incorporating critiques (<=200 words)
Vote:                Workers vote on revised proposals
---

If Byzantine consensus (2/3 supermajority) is not reached after vote, the queen decides with explicit rationale. One debate round only - no loops.

**Consensus algorithms used:**

| Algorithm | When | Rule |
|---|---|---|
| **Byzantine (BFT)** | Architecture, security decisions | 2/3 supermajority required |
| **Weighted** | Technology, library choices | Queen = 3x, Architect = 2x |
| **Majority** | Explicit team alignment decisions | Simple majority |
| **Queen decides** | Routine implementation choices | No vote triggered |

Workers continue with a **provisional choice** while consensus runs - they don't block, preventing deadlocks.

---

### 6. Solution Archive (Non-Recency-Biased Synthesis)

`swarm-gbest` tracks the current best, but a round-2 solution scoring 92 would be overwritten by a round-4 solution scoring 88 if nothing improves - permanently lost.

**How it works:** The queen maintains `swarm-archive`, an append-only top-5 list of the highest-scoring solutions across **all rounds**. At Phase 5 synthesis, the queen draws from the full archive, not just the final gbest. If two solutions in the archive are within 5% on composite score but diverge significantly on individual fitness dimensions (e.g. one is faster, one is more secure), both are surfaced to the user as a **Pareto front**.

---

### 7. Architect-Driven Spawn Manifest (Dynamic Team Composition)

A fixed worker table can't know what a specific objective actually needs - it either over-spawns generalists or misses a specialist the design turns out to require. Instead, team composition is decided **after** the design exists, by the agent that produced it.

**How it works:**
- In Phase 0, the queen does a lightweight **complexity assessment** inline (no agent spawned for this - it's a short read of the objective, not an investigation): scope, ambiguity, parallelizability, obvious specialist need. This produces 3-4 bullets and a rough worker-count range shown to the user as a cost estimate before anything is spawned.
- The Architect (Opus) receives that assessment as **context only** - not a constraint. After designing the solution, defining interfaces, and identifying decision points, the Architect decides the actual worker team itself and ends its milestone report with a fenced `SPAWN_MANIFEST` JSON block:

```json
{
  "workers": [
    {"role": "coder", "capability_description": "Implement the token refresh endpoint per the auth contract above", "optional": false},
    {"role": "tester", "capability_description": "Cover token expiry, refresh, and revocation paths", "optional": false}
  ],
  "rationale": "one sentence: why this composition"
}
```

- The queen validates the manifest: every `role` must be one of `'researcher | coder | tester | reviewer | optimizer | migrator | integrator'`. If the manifest is malformed, missing, or uses an unmappable role, the queen **falls back to a static role table** (Researcher, Coder x2-3, Tester, Reviewer, Optimizer - max 6) and tells the user why.
- If the validated manifest requests more workers than the Phase 0 estimate anticipated (by more than 2), the queen re-confirms with the user before spawning.
- Workers marked `"optional": true` may be skipped if the required workers already cover the objective; any skip is noted to the user.

**Why the queen doesn't spawn a Haiku agent for complexity assessment instead:** the assessment is a few bullets of judgment based on context the queen already has in-context (the objective, project type, branch) - spawning a separate agent would add a network round-trip and cost for no quality gain, and the assessment isn't a hard gate the way the Architect's manifest is.

---

### 8. Cross-Run Memory (Constraints and Consensus)

Swarm runs on the same project accumulate durable knowledge that shouldn't be re-discovered every time - but most of what a swarm produces (pheromone trails, the solution archive, per-worker scores) is tied to the state of the codebase **at that run** and goes stale the moment the code changes. Persisting it would seed future runs with misleading confidence.

**What persists (2 files, `memory/` directory):**
- `constraints.json` - durable hard facts discovered on the blackboard during a run (e.g. "Azure Blob SDK v12 requires async context for uploads") that are still valid when the run ends. No expiry - version-pinned to the library/API version when known. Re-discovering the same constraint in a later run increments `confirmed_by_runs` instead of duplicating the entry.
- `consensus.json` - team decisions reached via Phase 4 consensus (e.g. "REST vs GraphQL -> REST, Byzantine, 92% confidence"), scoped to the project path with a 90-day expiry. If a later run reverses an earlier decision, the old entry is marked `"superseded": true` rather than deleted.

**What does NOT persist, and why:** pheromone trails, the solution archive, and per-worker scores are excluded on purpose - they reflect confidence in the codebase as it existed during that run. Re-deriving them fresh each run is safer than seeding from data that may no longer apply.

**Injection mechanism:** `scripts/memory_load.py` reads both files at skill invocation time (via a `$()` command in SKILL.md's Context block), filters by expiry and project path, and prints a compact summary (`[CONSTRAINT] ...` / `[DECISION] ... -> ... (algorithm, confidence%)`) directly into the queen's context - or the literal string `"none"` if there's nothing relevant yet.

**Written back in Phase 5**, before `TeamDelete`: the queen reads the final `swarm-blackboard` for still-valid constraints and any `consensus-[slug]` tasks created during the run, and merges them into the two memory files using the dedup/supersede rules above.

---

## How It All Fits Together - The Phases

```
Phase 0: Parse objective -> detect queen type, inline complexity assessment, show cost estimate
Phase 1: Decompose into 3-6 independent dimensions -> identify decision points -> init pheromone
Phase 2: Staged Launch -> 5 shared tasks init -> spawn Architect (Opus) -> Architect proposes
         SPAWN_MANIFEST -> queen validates/falls back -> workers spawned from manifest
Phase 3: Dynamic execution loop:
         ├── worker milestone
         ├── update pbest / gbest / pheromone / blackboard / archive
         ├── send velocity update (PSO)
         ├── check convergence -> adversarial injection if needed
         └── repeat until stagnation or completion
Phase 4: Consensus building -> debate round -> vote -> record decision
Phase 5: Collect archive -> Pareto check -> integrate -> run tests -> report ->
         persist durable constraints/consensus to memory/ -> cleanup
```

---

## Agent Types

| Agent | Model | Role |
|---|---|---|
| **Queen (skill runner)** | Opus | Coordinates the swarm, maintains all shared state, runs consensus, synthesises output |
| **Architect** | Opus | First spawned; designs solution, defines interfaces, posts constraints to blackboard |
| **Researcher** | Sonnet | Investigates unknowns, evaluates libraries, posts findings |
| **Coder (1-3)** | Sonnet | Implements assigned dimensions per Architect's design |
| **Tester** | Sonnet | Writes and runs tests, flags coverage gaps |
| **Reviewer** | Sonnet | Reviews against SonarQube gates and language conventions |
| **Optimizer** | Sonnet | Profiles and improves performance, posts systemic findings |
| **Migrator** | Sonnet | Owns schema changes, data migrations, version upgrades - destructive operations require explicit user confirmation |
| **Integrator** | Sonnet | Wires components together, resolves interface contracts, owns cross-component integration |

Queen and Architect use **Opus** for strategic reasoning. Workers use **Sonnet** for cost efficiency. Which workers actually get spawned is decided by the Architect's `SPAWN_MANIFEST`, not a fixed table - this list is the full vocabulary of roles the manifest can choose from.

---

## Fitness Function

Solutions are scored on five weighted dimensions:

| Dimension | Weight | How measured |
|---|---|---|
| Correctness | 35% | Test pass rate (`scripts/fitness_eval.py`) |
| Completeness | 25% | Agent self-assessment |
| Maintainability | 20% | Agent self-assessment |
| Performance | 10% | Agent self-assessment |
| Security | 10% | Secret pattern scan (`scripts/fitness_eval.py`) |

`scripts/fitness_eval.py` auto-detects project type (Python/Node/Maven/Gradle) and runs the appropriate test suite.

---

## Approved Standards

All generated code targets the centralized engineering environment standards defined in [`references/environment-standards.md`](references/environment-standards.md):

- **Languages & Frameworks:** Python (pytest), Java (JUnit 5, Maven/Gradle), TypeScript (Jest/Vitest, `strict: true`)
- **Cloud & Toolchain:** Azure (Azure SDK), GitHub Enterprise, Azure DevOps pipelines, Jira, Confluence
- **Quality Gates:** SonarQube (cognitive complexity <= 15, no suppressed warnings), zero hardcoded secrets/PII

---

## File Structure

```
.claude/skills/workstream-swarm/
├── SKILL.md                        # Orchestration instructions (loaded by Claude Code)
├── README.md                       # Documentation
├── references/
│   ├── environment-standards.md     # Single source of truth for env rules & constraints
│   ├── pso-aco-algorithms.md        # PSO/ACO math and agent mapping
│   ├── agent-roles.md               # Queen and worker prompt templates
│   └── consensus-mechanics.md       # Consensus algorithm details
├── scripts/
│   ├── fitness_eval.py              # Test runner and fitness scorer
│   └── memory_load.py               # Cross-run memory loader (constraints/consensus injection)
├── memory/
│   ├── constraints.json             # Durable hard facts discovered across runs
│   └── consensus.json               # Team decisions from past consensus votes (90-day TTL)
└── assets/
    └── default-config.json          # Default swarm configuration
```

> **Note:** `SKILL.md` is the only file Claude Code loads automatically. All `references/` files are loaded on demand during a run. `README.md` is documentation only - not loaded by the skill. `memory/*.json` are read by `memory_load.py` at the start of every run and written by the queen in Phase 5.

---

## Author

**Kishor Mahadikar** - mahadikar.kishor@gmail.com

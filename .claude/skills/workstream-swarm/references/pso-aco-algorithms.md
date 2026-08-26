# PSO / ACO Algorithm Reference

## Particle Swarm Optimization (PSO)

### Core Concepts

Each agent is a **particle** with:
- **Position** `x` - current solution / approach being developed
- **Velocity** `v` - direction and magnitude of change
- **Personal best** `pbest` - best solution this agent has produced
- **Global best** `gbest` - best solution any agent has produced (shared via 'swarm-gbest' task)

### Velocity Update Formula

---
v(t+1) = w*v(t) + c1*r1*(pbest - x(t)) + c2*r2*(gbest - x(t))
x(t+1) = x(t) + v(t+1)
---

| Parameter | Value | Meaning |
|---|---|---|
| `w` | 0.9 -> 0.4 adaptive | Inertia: how much past velocity carries forward |
| `c1` | 1.5 | Cognitive coefficient: attraction to personal best |
| `c2` | 1.5 | Social coefficient: attraction to global best |
| `r1, r2` | random in [0,1] | Stochastic exploration factors |

### Mapping to Claude Agents

| PSO Concept | Agent Equivalent |
|---|---|
| Position | Current approach/solution the agent is developing |
| Velocity | Which direction the agent is refining their solution |
| pbest | "My best result so far" - stored in agent's assigned task |
| gbest | "Swarm's best result" - stored in 'swarm-gbest' task |
| Inertia decay | Agent narrows focus as swarm converges |
| Particle diversity | Sending an agent to explore an alternative approach |

### Adaptive Inertia Schedule

Inertia controls exploration vs exploitation:
- **High w (0.9):** agents explore broadly - diverse approaches
- **Low w (0.4):** agents commit to refining current best

Update rule: `w(t+1) = max(w(t) * 0.95, 0.4)` after each check-in round.

Reset to 0.7 when premature convergence is detected (>= 80% agents on same approach).

### Convergence Criteria

Converging when:
1. gbest score improvement < 5% over 2 consecutive check-ins
2. Inertia has decayed below 0.5

Stagnation (stop condition):
- gbest hasn't improved for 2 check-ins after convergence begins -> trigger Phase 5

---

## Ant Colony Optimization (ACO)

### Core Concepts

Agents are **ants** that:
1. Choose approaches probabilistically, biased by pheromone strength
2. Deposit pheromone on successful approaches after completing work
3. Pheromone evaporates over time (forgetting mechanism)

This creates **stigmergy:** indirect coordination through a shared environment - agents influence each other without direct communication.

### Pheromone Update Formula

After a successful result:

tau(approach, t+1) = (1 - rho) * tau(approach, t) + delta_tau

For all unused approaches (evaporation only):

tau(other, t+1) = (1 - rho) * tau(other, t)


| Parameter | Value | Meaning |
|---|---|---|
| `tau` | 0.1 ~ 2.0 | Pheromone level (cumulative confidence in approach) |
| `rho` | 0.15 | Evaporation rate - forgetting factor |
| `delta_tau` | worker_score / 100 | Pheromone deposited proportional to quality |

Initial pheromone: **1.0** for all known approaches (equal prior).
Minimum pheromone: **0.1** (prevent complete abandonment of any approach).

### Path Selection Probability

Workers select their next approach proportionally to:
P(approach) proportional to tau(approach)^alpha * eta(approach)^beta

| Parameter | Value | Meaning |
|---|---|---|
| `alpha` | 1.0 | Pheromone weight |
| `beta` | 2.0 | Heuristic weight (domain expertise of the agent) |
| `eta` | 0.0-1.0 | Heuristic desirability - how well approach fits this agent's specialization |

The `beta > alpha` ratio means domain expertise guides approach selection more than pheromone alone, preventing blind imitation of mediocre results.

### Mapping to Claude Agents

| ACO Concept | Agent Equivalent |
|---|---|
| Pheromone trail | Confidence score on a specific approach/pattern |
| Evaporation | Confidence decay on unused approaches each round |
| Ant path | Technical approach an agent is following |
| Stigmergy | Workers reading 'swarm-pheromone' task to inform approach selection |
| Heuristic eta | Agent's role specialization (Tester rates testable approaches higher, etc.) |

### Pheromone Table Format

Stored in 'swarm-pheromone' task description:
```json
{
  "approaches": {
    "jwt-authentication": 0.87,
    "session-based-auth": 0.43,
    "oauth2-integration": 0.61
  },
  "evaporation_rate": 0.15,
  "round": 3
}
```

Workers should **prefer the approach with the highest tau** as their starting point, adjusted by their own domain expertise (heuristic). Do not use a fixed threshold - tau values accumulate across rounds and all active approaches will exceed any fixed cutoff quickly.

---

## Multi-Objective Optimization - Pareto Front

When multiple fitness dimensions conflict, do not force a single winner.

**Pareto dominance:** Solution A dominates Solution B if A scores >= B on ALL dimensions AND strictly better on at least one.

**Pareto front:** The set of non-dominated solutions - the best tradeoff frontier.

**When to surface Pareto alternatives to the user:**
- Two or more solutions are within 5% on composite score
- But they differ by > 15% on at least one individual fitness dimension

Example:
---
Solution A: Correctness 95%, Security 70%, Performance 60% -> optimized for correctness
Solution B: Correctness 80%, Security 95%, Performance 75% -> optimized for security
Composite A: 84.5 | Composite B: 83.5 -> within 5% -> present both

Present as: "Two near-optimal solutions found. Choose based on your priority:" followed by side-by-side comparison.

---

## Topology

**Star (only supported topology):** All workers communicate through the queen. Queen maintains 'swarm-gbest' and propagates it via velocity updates. Premature convergence is handled by adversarial injection (Phase 3 convergence checks), not topology switching.

# Consensus Mechanics

## When to Trigger Consensus

Trigger consensus when:
1. A **flagged decision point** (identified in Phase 1) is reached by any worker
2. Workers are reporting conflicting approaches with similar pheromone strengths (within 10% tau)
3. Queen identifies a critical choice that will affect multiple dimensions

Do NOT trigger for minor implementation preferences - queen decides those directly.

---

## Majority Consensus

**Use for:** Implementation preferences, naming conventions, minor design choices.

**Rule:** Option with the most votes wins.

**Process:**
1. Queen broadcasts question via `SendMessage` to all active workers
2. Each worker replies: `VOTE: [option] | Reason: [one sentence]`
3. Queen counts votes
4. Majority wins. Tie -> queen casts deciding vote.

**Quorum:** >= 50% of workers must respond. If quorum not met -> queen decides.

---

## Weighted Consensus

**Use for:** Technology choices, library selection, architectural patterns where expertise matters.

**Rule:** Queen vote = 3x, Architect vote = 2x, all others = 1x.

**Process:**
1. Queen broadcasts question via `SendMessage`
2. Workers reply with vote + rationale
3. Apply weights and sum per option
4. Highest weighted total wins

**Rationale:** Strategic ownership (queen) and design authority (architect) should carry more weight on structural choices than implementation workers.

---

## Byzantine Fault Tolerant (BFT) Consensus

**Use for:** Security decisions, architecture decisions, release readiness, any choice with high cost of being wrong.

**Rule:** 2/3 supermajority required. Handles up to 1/3 divergent or "faulty" agents.

**Process:**
1. Queen broadcasts with explicit `[REQUIRES 2/3 MAJORITY]` flag
2. Workers submit votes
3. Required threshold: `ceil(2/3 * active_worker_count)`
4. Threshold met -> decision approved
5. Threshold not met -> queen escalates to user with full vote breakdown

**Confidence levels:**
- 100% agreement: confidence = 1.0
- 2/3 agreement: confidence = 0.67 (minimum for approval)
- < 2/3: no consensus - escalate to user, do not proceed autonomously

---

## Recording Decisions

Every consensus outcome is recorded as a Task:

**Task name:** `consensus-[decision-slug]`

**Description format:**
```json
{
  "question": "REST vs GraphQL API design",
  "algorithm": "byzantine",
  "outcome": "REST",
  "confidence": 0.83,
  "votes": {"REST": 5, "GraphQL": 1},
  "rationale": "5/6 agents preferred REST for toolchain compatibility and existing team expertise",
  "round": 2
}
```

These records are used in the Phase 5 synthesis report and explain decisions to the user.

---

## Tie-Breaking Protocol

When a vote results in a tie:

1. Queen reads 'swarm-pheromone' - prefer the option with higher tau (empirically validated by workers)
2. If pheromone is equal: queen decides based on fitness weight priorities
3. Queen documents the tie-break rationale in the consensus record
4. Never leave a decision unresolved - every consensus run produces a definitive outcome

---

## Algorithm Selection Guide

| Decision type | Algorithm | Why |
|---|---|---|
| Security model (e.g. auth method) | Byzantine | High cost of getting it wrong; needs supermajority confidence |
| Database schema choice | Byzantine | Structural, hard to reverse |
| REST vs GraphQL | Weighted | Architecture choice; queen + architect expertise matters |
| Library selection | Weighted | Technical judgment call |
| Naming conventions | Majority | Low stakes, democratic |
| Code style preference | Majority | Low stakes |
| Release readiness | Byzantine | Production impact; needs strong agreement |

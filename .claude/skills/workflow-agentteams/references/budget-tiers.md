# Budget Tiers

**Cost allocation and team sizing guidelines for workflow-agentteams.**

Budget tiers control team size, model selection, and execution approach. Each tier optimizes for different trade-offs between cost and quality.

---

## Overview

| Tier | Budget | Team Size | Primary Model | Approach | Use Case |
|------|--------|-----------|---------------|----------|----------|
| **Low** | $5-10 | 3-5 agents | Sonnet | Single-pass | Quick tasks, prototypes |
| **Medium** | $20-50 | 5-8 agents | Sonnet + Opus | Iteration allowed | Standard production work |
| **No-Budget** | Quality-optimized | 8-12 agents | Multiple Opus | Comprehensive | Critical work, complex projects |

---

## Low Budget ($5-10)

**Philosophy:** High-impact work only, minimal iteration, get it done efficiently.

### Constraints

- **Team size:** 3-5 agents maximum
- **Opus usage:** 0-1 (coordinator only if needed)
- **Sonnet usage:** 2-4 (most roles)
- **Haiku usage:** 0-1 (simple support only)
- **Iterations:** None (single-pass execution)
- **Parallelism:** Preferred (faster, same cost)

### Model Distribution Examples

**Example 1: Hub-and-Spoke (4 agents)**
- 1 Coordinator (Opus): 60K tokens = ~$1.80
- 2 Specialists (Sonnet): 40K tokens each = ~$2.40
- 1 Executor (Sonnet): 30K tokens = ~$1.20
- **Total: ~$5.40**

**Example 2: Peer-to-Peer (5 agents)**
- 4 Specialists (Sonnet): 40K tokens each = ~$4.80
- 1 Synthesizer (Sonnet): 35K tokens = ~$1.40
- **Total: ~$6.20**

**Example 3: Matrix (5 agents)**
- 4 Parallel Specialists (Sonnet): 30K tokens each = ~$3.60
- 1 Synthesizer (Opus): 50K tokens = ~$1.50
- **Total: ~$5.10**

### What to Cut

When staying under budget:
1. Remove optional specialist roles
2. Consolidate overlapping expertise
3. Use Sonnet instead of Opus for coordinator (if task simple)
4. Reduce scope to core requirements only

### Execution Approach

- **Single pass:** No iteration, no refinement
- **Focus:** High-impact work only
- **Quality bar:** Good enough, not perfect
- **Time pressure:** Move quickly, don't over-analyze

### Agent Prompts Should Say

```
This is a LOW budget run. Be efficient:
- Focus on high-impact work only
- Single pass, no iteration
- Good enough over perfect
- Move quickly through your domain
```

---

## Medium Budget ($20-50)

**Philosophy:** Balanced thoroughness and efficiency, allow iteration where valuable.

### Constraints

- **Team size:** 5-8 agents
- **Opus usage:** 1-2 (coordinator + 1 critical specialist)
- **Sonnet usage:** 3-6 (most roles)
- **Haiku usage:** 0-2 (support roles)
- **Iterations:** 1 cycle allowed if needed
- **Parallelism:** Balance parallel and sequential

### Model Distribution Examples

**Example 1: Hub-and-Spoke (7 agents)**
- 1 Coordinator (Opus): 60K tokens = ~$1.80
- 1 Critical Specialist (Opus): 50K tokens = ~$1.50
- 4 Specialists (Sonnet): 40K tokens each = ~$4.80
- 1 Executor (Sonnet): 30K tokens = ~$1.20
- **Total: ~$9.30**

**Example 2: Matrix (8 agents)**
- 5 Parallel Specialists (Sonnet): 45K tokens each = ~$6.75
- 1 Synthesizer (Opus): 60K tokens = ~$1.80
- 2 Reviewers (Sonnet): 30K tokens each = ~$2.40
- **Total: ~$10.95**

**Example 3: Pipeline (6 agents)**
- Stage 1 Researcher (Opus): 50K tokens = ~$1.50
- Stage 2 Analyzer (Sonnet): 45K tokens = ~$1.80
- Stage 3 Designer (Sonnet): 40K tokens = ~$1.60
- Stage 4 Implementer (Sonnet): 40K tokens = ~$1.60
- Stage 5 Reviewer (Sonnet): 35K tokens = ~$1.40
- Stage 6 Documenter (Haiku): 25K tokens = ~$0.20
- **Total: ~$8.10**

### Model Selection Logic

**Use Opus for:**
- Coordinators in complex tasks
- One critical specialist role (security, architecture, root cause)
- Synthesis roles combining multiple complex inputs

**Use Sonnet for:**
- All other advisory roles
- All implementation/execution roles
- Most analysis roles

**Use Haiku for:**
- Documentation
- Simple validation
- Progress tracking

### Execution Approach

- **Balanced:** Thorough where it matters, efficient elsewhere
- **Iteration:** Allow one revision cycle if quality issues found
- **Quality bar:** Production-ready
- **Time management:** Don't rush, but don't over-polish

### Agent Prompts Should Say

```
This is a MEDIUM budget run. Be balanced:
- Thoroughness where it matters
- Efficiency where it doesn't
- Allow iteration if quality issues found
- Aim for production-ready quality
```

---

## No-Budget (Quality-Optimized)

**Philosophy:** Comprehensive coverage, iterate until excellent, no cost constraints.

### Constraints

- **Team size:** 8-12 agents
- **Opus usage:** 2-4+ (multiple complex roles)
- **Sonnet usage:** 4-8 (implementation and analysis)
- **Haiku usage:** 0-2 (support)
- **Iterations:** Multiple cycles until excellent
- **Parallelism:** Maximize coverage and depth

### Model Distribution Examples

**Example 1: Comprehensive Hub-and-Spoke (10 agents)**
- 1 Coordinator (Opus): 80K tokens = ~$2.40
- 3 Senior Specialists (Opus): 60K tokens each = ~$5.40
- 4 Specialists (Sonnet): 50K tokens each = ~$6.00
- 1 Implementer (Sonnet): 40K tokens = ~$1.60
- 1 Validator (Haiku): 30K tokens = ~$0.30
- **Total: ~$15.70**

**Example 2: Adversarial Review (12 agents)**
- 1 Coordinator (Opus): 70K tokens = ~$2.10
- 5 Parallel Analysts (Sonnet): 50K tokens each = ~$7.50
- 1 Synthesizer (Opus): 60K tokens = ~$1.80
- 3 Adversarial Reviewers (Opus): 50K tokens each = ~$4.50
- 2 Implementers (Sonnet): 40K tokens each = ~$2.40
- **Total: ~$18.30**

**Example 3: Multi-Phase Deep Dive (11 agents)**
- Phase 1 Investigation (4 agents):
  - 1 Lead Investigator (Opus): 70K
  - 3 Specialists (Sonnet): 50K each
- Phase 2 Solution Design (3 agents):
  - 1 Architect (Opus): 60K
  - 2 Domain Experts (Opus): 55K each
- Phase 3 Implementation (3 agents):
  - 2 Engineers (Sonnet): 45K each
  - 1 Integrator (Sonnet): 40K
- Phase 4 Validation (1 agent):
  - 1 Comprehensive Reviewer (Opus): 60K
- **Total: ~$25-30**

### Model Selection Logic

**Use Opus liberally for:**
- All decision-making roles
- All complex advisory roles
- Synthesis and integration roles
- Adversarial review roles
- Architecture and design roles

**Use Sonnet for:**
- Implementation
- Standard analysis
- Execution tasks

**Use Haiku sparingly for:**
- Only truly simple support tasks
- Often better to use Sonnet even for support

### Execution Approach

- **Comprehensive:** Cover every angle
- **Iterative:** Refine until excellent
- **Adversarial:** Include review/challenge phases
- **Quality bar:** Best possible output
- **No rush:** Take the time needed

### Agent Prompts Should Say

```
This is a NO-BUDGET run. Optimize for quality:
- Comprehensive coverage of your domain
- Iterate until excellent quality
- Deep analysis, not surface-level
- Don't cut corners or rush
- Excellence is the only standard
```

---

## Cost Calculation Formula

```python
def calculate_agent_cost(model, input_tokens, output_tokens):
    """Calculate cost for one agent."""
    
    prices = {
        "haiku": {"input": 0.25, "output": 1.25},  # per 1M tokens
        "sonnet": {"input": 3.00, "output": 15.00},
        "opus": {"input": 15.00, "output": 75.00}
    }
    
    input_cost = (input_tokens / 1_000_000) * prices[model]["input"]
    output_cost = (output_tokens / 1_000_000) * prices[model]["output"]
    
    return input_cost + output_cost

def calculate_team_cost(agents):
    """Calculate total cost for team."""
    
    total = 0
    for agent in agents:
        total += calculate_agent_cost(
            agent["model"],
            agent["estimated_input_tokens"],
            agent["estimated_output_tokens"]
        )
    
    return round(total, 2)
```

---

## Token Usage Estimation

### By Role Type

**Coordinator / Decision-Maker:**
- Input: 60K tokens (reads all agent outputs, shared state)
- Output: 20K tokens (decisions, coordination messages)
- **Total: ~80K tokens**

**Senior Specialist / Complex Advisor:**
- Input: 50K tokens (domain analysis, cross-references)
- Output: 15K tokens (detailed findings, proposals)
- **Total: ~65K tokens**

**Standard Specialist / Advisor:**
- Input: 40K tokens (focused analysis)
- Output: 10K tokens (findings, recommendations)
- **Total: ~50K tokens**

**Executor / Implementer:**
- Input: 30K tokens (reads decisions, implements)
- Output: 10K tokens (implementation notes, code)
- **Total: ~40K tokens**

**Validator / Support:**
- Input: 25K tokens (checks outputs)
- Output: 5K tokens (validation results)
- **Total: ~30K tokens**

**Synthesizer:**
- Input: 60K tokens (reads all agent outputs)
- Output: 20K tokens (consolidated report)
- **Total: ~80K tokens**

### Input/Output Ratio

Typical ratios by role:
- **Advisory roles:** 4:1 (more reading than writing)
- **Execution roles:** 3:1 (moderate reading, moderate writing)
- **Synthesis roles:** 3:1 (lots of reading, substantial writing)

---

## Budget Monitoring During Execution

### Meta-Architect Should Track

```python
budget_state = {
    "allocated": target_budget,
    "spent": 0,
    "estimated_remaining": 0,
    "agents_spawned": 0,
    "agents_remaining": planned_count - spawned_count
}
```

### Intervention Points

**At 50% budget spent:**
- Check progress (should be ~50% complete)
- If behind, assess whether to continue or adjust

**At 80% budget spent:**
- Warn user if <80% complete
- Ask: "Continue to completion? May exceed budget slightly."
- If user says no, wind down gracefully

**At 100% budget spent:**
- Stop spawning new agents
- Let current agents finish
- Synthesize what's available

---

## Budget Tier Selection Guide

### Choose Low When:
- Task is straightforward
- Speed more important than perfection
- Prototype or proof-of-concept
- Budget-constrained
- Low-risk work

### Choose Medium When:
- Standard production work
- Moderate complexity
- Need solid quality
- Typical timeline
- Normal risk level

### Choose No-Budget When:
- Critical business decision
- High complexity
- Excellence required
- High-stakes outcome
- Security-sensitive
- Architecture-defining
- High visibility

---

## Dynamic Budget Adjustment

If user doesn't specify budget tier, Meta-Architect should recommend based on task:

```python
def recommend_budget_tier(complexity, risk, time_pressure):
    """Recommend budget tier based on task characteristics."""
    
    if complexity == "low" and risk == "low":
        return "low"
    
    if complexity == "high" or risk == "high":
        return "no-budget"
    
    if time_pressure == "high" and complexity == "low":
        return "low"
    
    # Default to medium for most tasks
    return "medium"
```

---

## Example Budget Breakdowns

### Low Budget: "Fix API Performance Issue"

**Team (4 agents, ~$6):**
- API Analyzer (Sonnet): 40K = $1.60
- Database Analyst (Sonnet): 40K = $1.60
- Coordinator (Opus): 50K = $1.50
- Fixer (Sonnet): 30K = $1.20

**Total: $5.90**

---

### Medium Budget: "Build Authentication System"

**Team (7 agents, ~$11):**
- Architect (Opus): 60K = $1.80
- Security Specialist (Opus): 50K = $1.50
- Backend Engineer (Sonnet): 45K = $1.80
- Frontend Engineer (Sonnet): 40K = $1.60
- Database Designer (Sonnet): 40K = $1.60
- Test Engineer (Sonnet): 35K = $1.40
- Documenter (Haiku): 25K = $0.25

**Total: $9.95**

---

### No-Budget: "Comprehensive Security Audit"

**Team (11 agents, ~$22):**
- Audit Lead (Opus): 70K = $2.10
- Auth Specialist (Opus): 60K = $1.80
- Input Validation Specialist (Sonnet): 50K = $1.50
- Crypto Specialist (Opus): 60K = $1.80
- API Security Specialist (Sonnet): 50K = $1.50
- Infrastructure Specialist (Sonnet): 50K = $1.50
- Data Protection Specialist (Sonnet): 50K = $1.50
- OWASP Auditor (Sonnet): 45K = $1.35
- Adversarial Tester (Opus): 55K = $1.65
- Synthesizer (Opus): 70K = $2.10
- Remediation Planner (Sonnet): 40K = $1.20

**Total: $18.00**

---

**Budget tiers enable flexible cost/quality trade-offs while maintaining predictable spending.**

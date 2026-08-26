# workstream-fdd

Feature-Driven Development with biological algorithms for intelligent decomposition, staged building, and cross-run learning.

**Author:** kishormahadikar  
**GitHub:** [@kishormahadikar](https://github.com/kishormahadikar)  
**Email:** mahadikar.kishor@gmail.com

## Overview

**workstream-fdd** breaks complex features into testable units, builds them incrementally with continuous testing, and learns from failures across runs. Uses 6 biological algorithms for multi-objective optimization, adaptive strategy selection, and failure pattern recognition.

## Quick Start

```bash
# Invoke the skill
Skill({skill: "workstream-fdd", args: "build user authentication system"})

# Or with scope
Skill({skill: "workstream-fdd", args: "add OAuth2 support to src/auth/"})
```

## What Makes This Different

### Real AST Parsing
- Uses tree-sitter for accurate multi-language parsing (50+ languages)
- Builds dependency graphs from actual code structure, not regex patterns
- Detects entry points, call relationships, cyclomatic complexity

### 6 Biological Algorithms (Not Buzzwords)

1. **Morphogenesis-StageBuilder:** Progressive staged building (embryonic → core → advanced → mature)
2. **Physarum-PathOptimizer:** Multi-objective build order optimization (speed + parallelism + safety)
3. **Genetic-StrategyExplorer:** Parallel evaluation of 5 decomposition strategies with fitness scoring
4. **AntColony-StrategyTracker:** Pheromone-based strategy weighting across runs (reinforce success, evaporate failure)
5. **ImmuneSystem-PatternMemory:** AST-based failure pattern recognition (threshold 0.8, 90-day memory)
6. **Hebbian-GranularityAdapter:** Test correlation analysis for granularity tuning (merge >0.9, separate <-0.7)

**Each algorithm solves a genuine problem:**
- Physarum: Better than topological sort (optimizes 3 objectives simultaneously)
- Immune System: Prevents repeat failures via learned pattern matching
- Genetic: Explores diverse strategies rather than committing to one prematurely
- ACO: Adapts strategy selection based on empirical project-specific success
- Hebbian: Data-driven granularity decisions from test correlations
- Morphogenesis: Staged assembly with rollback points at each checkpoint

### Cross-Run Learning
- **Failure patterns:** Remember what failed, flag similar code before it fails again
- **Strategy weights:** ACO pheromone reinforcement learns which decomposition works best for your project
- **Correlation matrix:** Hebbian learning tunes unit granularity from test co-activation
- **Project-scoped:** Memory persists per-project (different codebases have different optimal approaches)

### Staged Building with Checkpoints
- Build in stages: Embryonic (no deps) → Core → Advanced → Mature
- Git checkpoint after each stage (rollback without losing all work)
- Parallel agents within stages (max concurrency, isolated by file)
- Continuous testing (unit marked complete only after tests pass)

## Architecture

### 9-Phase Execution Flow

```
Phase 0: Initialize
  ├─ Create .fdd/ workspace
  ├─ Git checkpoint (rollback point)
  └─ Load cross-run memory (failure patterns, strategy weights, correlations)

Phase 1: Transcription (AST Parsing)
  └─ Transcriptionist → dependency-graph.json

Phase 2: Genome Mapping (Strategy Generation)
  └─ Genome-Architect → strategies.json (5 strategies, ranked by fitness)

Phase 3: Expression Control (Build Order Optimization)
  └─ Expression-Controller → build-plan.json (Physarum-optimized stages)

Phase 4: Immune Check (Pattern Matching)
  └─ (inline) → immune-flags/*.json (high-risk units flagged)

Phase 5: Translation (Building)
  └─ Ribosome-Builder (parallel per stage) → code + tests for each unit
      └─ Git checkpoint after each stage

Phase 6: Quality Control (Testing)
  └─ T-Cell-Tester (parallel per unit) → test-results.json

Phase 7: Cellular Repair (Retry)
  └─ (if failures) → Retry failed units with alternative strategy

Phase 8: Homeostasis (System Validation)
  └─ Homeostasis-Monitor → integration tests + regression check

Phase 9: Memory Consolidation (Learning)
  └─ Memory-Cell → Update failure patterns, strategy weights, correlation matrix
```

### 7 Specialized Agents

| Agent | Model | Phase | Role |
|-------|-------|-------|------|
| Transcriptionist | Sonnet | 1 | Parse AST, build dependency graph |
| Genome-Architect | Opus | 2 | Generate 5 strategies, evaluate fitness |
| Expression-Controller | Sonnet | 3 | Physarum optimization, staged build plan |
| Ribosome-Builder | Sonnet | 5 | Implement unit + tests (parallel per stage) |
| T-Cell-Tester | Haiku | 6 | Execute tests, validate quality (parallel per unit) |
| Homeostasis-Monitor | Sonnet | 8 | Integration tests, regression check |
| Memory-Cell | Haiku | 9 | Update cross-run memory |

### Parallelism Strategy

- **Phase 2:** Single Genome-Architect (strategy generation requires holistic view)
- **Phase 3:** Single Expression-Controller (optimization requires global state)
- **Phase 5:** Parallel Ribosome-Builders within each stage (no file conflicts)
- **Phase 6:** Parallel T-Cell-Testers for all units in stage (isolated test execution)
- **Phase 8:** Single Homeostasis-Monitor (integration requires system-level view)

## Cost Estimates

| Feature Size | Units | Stages | Estimated Cost | Duration |
|--------------|-------|--------|----------------|----------|
| Small (1-3 files) | 3-5 | 2 | $15-30 | 5-10 min |
| Medium (4-10 files) | 6-12 | 3 | $30-60 | 10-20 min |
| Large (11-25 files) | 13-30 | 4 | $60-100 | 20-40 min |

**Model Usage:**
- Opus: Strategy generation only (~10% of tokens)
- Sonnet: Building, optimization, validation (~80% of tokens)
- Haiku: Testing, reporting (~10% of tokens)

## Memory Files

**Location:** `.claude/skills/workstream-fdd/memory/`

**Files:**
- `failure-patterns.json` - AST patterns of past failures (90-day expiry, top 100 by occurrence)
- `success-strategies.json` - ACO pheromone weights per project (no expiry)
- `correlation-matrix.json` - Hebbian granularity hints (no expiry)

**Scoping:** All memory files are project-scoped via absolute `project_path`

**Persistence:** Survives across runs, grows smarter over time

## Output Artifacts

**Location:** `.fdd/` (auto-gitignored)

**Key Files:**
- `dependency-graph.json` - AST nodes + edges
- `strategies.json` - 5 strategies with fitness scores
- `build-plan.json` - Staged build order from Physarum
- `units/*/build-report.json` - Per-unit implementation report
- `units/*/test-results.json` - Per-unit test results
- `homeostasis-report.json` - System-level validation
- `memory-update-report.json` - Cross-run learning summary

## Quality Gates

### Unit-Level
- **Coverage:** ≥80% (≥90% if immune-flagged)
- **Pass rate:** 100% (all tests must pass)
- **Flakiness:** 0 flaky tests (re-run 3x to detect)
- **Performance:** <30s per unit

### System-Level
- **Integration:** All units interact correctly
- **Regression:** ≤2 new failures in existing tests
- **Completeness:** All units in build plan completed
- **Health:** `system_status: "healthy"` required to proceed

## Biological Algorithms Deep Dive

See [`docs/biological-algorithms.md`](.claude/skills/workstream-fdd/docs/biological-algorithms.md) for:
- Mathematical foundations
- Why each algorithm is better than naive alternatives
- Parameter explanations (α, β, γ weights, reinforcement rates, thresholds)
- "Not Just Buzzwords" validation for each

## AST Parsing Guide

See [`docs/ast-parsing.md`](.claude/skills/workstream-fdd/docs/ast-parsing.md) for:
- Tree-sitter setup and usage
- Multi-language query examples
- Complexity estimation formulas
- Entry point detection heuristics
- Mock fallback implementation

## Naming Conventions

See [`docs/naming-conventions.md`](.claude/skills/workstream-fdd/docs/naming-conventions.md) for:
- Why biological names (when accurate metaphors exist)
- Format: `BiologicalName-DescriptiveSuffix`
- Validation checklist (5 criteria)
- Examples of good vs bad names

## Example Session

```
User: "Build user authentication system with JWT tokens"

Phase 0: Initialize
  ✓ Created .fdd/ workspace
  ✓ Checkpoint: a1b2c3d
  ✓ Loaded memory: 3 failure patterns, 4 strategy weights

Phase 1: Transcription
  ✓ Parsed 5 files (Python)
  ✓ Dependency graph: 28 nodes, 42 edges, max depth 6

Phase 2: Genome Mapping
  ✓ Generated 5 strategies
  ✓ Fitness scores: file_based=0.75, component_based=0.82, hybrid=0.79
  ✓ Top 3 selected

Phase 3: Expression Control
  ✓ Physarum optimization (10 iterations)
  ✓ Build plan: 3 stages, parallelism=2.3, critical_path=5

Phase 4: Immune Check
  ⚠ Unit "token_validator" matched pattern fp-042 (NoneType error)
  ✓ Flagged for extra tests + defensive coding

Phase 5: Translation
  Stage 0 (Embryonic): 2 units built in parallel
  ✓ Checkpoint: d4e5f6g
  Stage 1 (Core): 3 units built in parallel
  ✓ Checkpoint: h7i8j9k
  Stage 2 (Advanced): 2 units built in parallel
  ✓ Checkpoint: l0m1n2o

Phase 6: Quality Control
  ✓ 7/7 units passed tests
  ✓ Coverage: 87% aggregate
  ✓ No flaky tests detected

Phase 8: Homeostasis
  ✓ Integration tests: 45/45 passed
  ✓ Regression check: 0 new failures
  ✓ System status: healthy

Phase 9: Memory Consolidation
  ✓ Strategy weights updated: component_based 0.25→0.32 (reinforced)
  ✓ No new failure patterns
  ✓ Correlation hints: 2 merge recommendations

Feature complete. 7 units built across 3 stages. All tests passing.
```

## Comparison to Other Skills

| Feature | workstream-swarm | workstream-fdd | godlevelanalysis |
|---------|-----------------|----------------|------------------|
| **Purpose** | Complex objectives | Feature building | Bug analysis |
| **Orchestration** | PSO + ACO swarm | Biological algorithms | Dynamic allocation |
| **Agents** | Queen + Architects + Workers | 7 specialized | Lazy-load analyzers |
| **Learning** | Consensus + constraints | Failure patterns + ACO | Complexity scoring |
| **Parallelism** | Staged spawning | Parallel per stage | Parallel per layer |
| **Checkpoints** | No (stateless) | Yes (per stage) | Yes (before dispatch) |
| **Best For** | Research, architecture, complex systems | Incremental feature dev | Deep bug hunting |

## Advanced Features

### Custom Strategy Weights

Override ACO weights for specific run:
```bash
# Edit memory/success-strategies.json before run
{
  "projects": [{
    "project_path": "/path/to/project",
    "strategies": {
      "split_by_file": 0.1,
      "split_by_function": 0.1,
      "split_by_data_flow": 0.2,
      "split_by_component": 0.5,  # Force component-based
      "hybrid": 0.1
    }
  }]
}
```

### Immune Pattern Injection

Add known failure pattern manually:
```bash
# Create memory/failure-patterns.json entry
{
  "id": "fp-custom",
  "ast_pattern": ["async", "await", "race_condition"],
  "error_type": "UnhandledPromiseRejection",
  "severity": "high",
  "recommended_tests": ["concurrent_access_test", "promise_chain_test"],
  "project_path": "/path/to/project",
  "last_seen": "2026-08-26T10:00:00+00:00",
  "occurrence_count": 1
}
```

### Stage Customization

Adjust Physarum weights in orchestrator:
```python
# In SKILL.md or custom fork
PHYSARUM_WEIGHTS = {
    "speed": 0.5,      # Prioritize fast builds
    "parallelism": 0.3,
    "safety": 0.2
}
```

## Troubleshooting

### "No tree-sitter parser available"
Install: `pip install tree-sitter tree-sitter-python`
Fallback: AST parser uses regex-based mock (less accurate)

### "Unit failed quality gates"
Check `.fdd/units/<unit_id>/test-results.json`
Common: Coverage <80%, failed tests, flaky tests
Fix: Add more tests, fix bugs, investigate non-determinism

### "Immune system false positive"
Pattern matched but unit is actually safe
Action: Let it build (extra tests won't hurt), or remove pattern from memory if consistently wrong

### "System status: degraded"
Some warnings but not critical
Action: Review `.fdd/homeostasis-report.json` recommendations, address before production

### "Strategy fitness all similar"
No clear winner among decomposition strategies
Action: Physarum picks most parallel by default, proceed normally

## Contributing

This skill is part of the ClaudeSkills repository. See top-level [`CLAUDE.md`](../../CLAUDE.md) for:
- Common patterns across skills
- Skill invocation guidelines
- Agent dispatch conventions
- State management standards

## References

- [Tree-Sitter](https://tree-sitter.github.io/tree-sitter/) - Multi-language parser
- [Physarum Algorithm](https://en.wikipedia.org/wiki/Physarum_polycephalum#Maze-solving) - Slime mold optimization
- [Ant Colony Optimization](https://en.wikipedia.org/wiki/Ant_colony_optimization_algorithms) - ACO pheromone trails
- [Hebbian Learning](https://en.wikipedia.org/wiki/Hebbian_theory) - "Fire together, wire together"
- [Genetic Algorithms](https://en.wikipedia.org/wiki/Genetic_algorithm) - Fitness-based evolution
- [Cyclomatic Complexity](https://en.wikipedia.org/wiki/Cyclomatic_complexity) - Code complexity metric

## License

Part of ClaudeSkills repository. See repository root for license.

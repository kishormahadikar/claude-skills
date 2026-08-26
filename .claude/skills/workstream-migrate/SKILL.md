---
name: workstream-migrate
description: "Large-scale code migration across languages, frameworks, or versions. Uses Lévy flight foraging for discovery, Louvain community detection for natural boundaries, feature compatibility scoring for feasibility, and hands off to workstream-fdd for incremental building. Supports migrations up to 500K LOC."
version: 1.0.0
triggers:
  - "workstream-migrate"
  - "migrate codebase"
  - "code migration"
  - "language migration"
allowed-tools:
  - Agent
  - Bash
  - Read
  - Write
  - Edit
  - Skill
---

# workstream-migrate: Large-Scale Code Migration

Multi-algorithm orchestration skill that migrates large, complex codebases across languages, frameworks, or versions using biological foraging, graph theory, and incremental execution via workstream-fdd.

## Context
- Directory: !`pwd`
- Branch: !`git branch --show-current 2>/dev/null || echo "not a git repo"`
- Git Status: !`git status --porcelain | wc -l | tr -d ' '` uncommitted changes

## Migration Request
$ARGUMENTS

If the migration request above is empty or blank, stop here and ask the user: "What would you like to migrate? Provide: source repo path, target language/framework, and scope (full or specific directories)." Wait for their response before proceeding to Phase 0.

---

## Overview

This skill solves the problem of large-scale code migrations that fail due to:
- **Scale** (100K+ LOC, exponential complexity)
- **Implicit dependencies** (runtime wiring not visible in static analysis)
- **Concurrency model mismatches** (sync→async, callbacks→promises)
- **Type system gaps** (dynamic→static)
- **Missing behavioral specs** (no way to verify equivalence)

**Solution**: 5-phase orchestration with dynamic agent scaling, language-agnostic feature compatibility, and incremental execution.

---

## Algorithm Stack

### Discovery Phase
- **Lévy Flights** - Heavy-tailed random walks for efficient large codebase coverage
- **Louvain Community Detection** - Natural module boundaries from coupling
- **PageRank** - Critical component identification
- **Feature Extraction** - Language feature usage patterns

### Analysis Phase
- **Feature Compatibility Matrix** - Language-agnostic difficulty scoring
- **Risk Scoring** - complexity × fan_out × difficulty
- **Feasibility Assessment** - Per-module and overall

### Planning Phase
- **Topological Sort** - Dependency-respecting order
- **Priority Queue** - Low-risk first within topo constraints
- **Graph Coloring** - Parallel batch assignment
- **Critical Path** - Timeline bottleneck identification

### Execution Phase
- **FDD Integration** - Module-by-module building via workstream-fdd
- **Adapter Generation** - Polyglot boundary bridges

### Verification Phase
- **Metamorphic Testing** - Behavioral equivalence via relational properties
- **Differential Testing** - Source vs target output comparison
- **Property-Based Testing** - QuickCheck-style edge case discovery
- **Performance Regression** - Statistical benchmarking

**Full phase flow**: See `PROCESS.md` for authoritative execution details.

---

## Phase 0: Initialize

1. **Parse migration request**: Extract source path, target language/framework, scope
2. **Validate git state**:
   ```bash
   if [ -n "$(git status --porcelain)" ]; then
     echo "ERROR: Working tree not clean. Commit or stash changes first."
     exit 1
   fi
   ```
3. **Create checkpoint**:
   ```bash
   git commit --allow-empty -m "chore: pre-migrate checkpoint $(date +%Y%m%d-%H%M%S)"
   ```
4. **Detect source context**:
   - Language/framework from file extensions + config files
   - Count LOC in scope: `cloc <scope> --json`
5. **Estimate cost**:
   - Discovery: $0.50 per 10K LOC
   - Analysis: $1.00 per community (estimated 10-15 communities)
   - Execution: $20-50 per module
   - Verification: $0.30 per module
   - Example (100K LOC, 12 modules): ~$420-550
6. **Prompt user**: "Estimated cost: $X-Y for Z modules. Continue? (y/n)"
7. **Initialize state**: `mkdir -p .migrate/{discovery,analysis,planning,execution,verification}`
8. **Write `.migrate/config.json`** with run metadata

---

## Phase 1: Discovery (Parallel Foraging)

**Goal**: Map codebase structure, dependencies, communities, features

**Dynamic Agent Count**: `max(5, min(20, LOC // 10000))`

**Process**:
1. Partition codebase into regions (one per forager)
2. Dispatch foragers in parallel with prompt from `prompts/forager-agent.md`:
   - Each uses Lévy flights (heavy-tailed random walks)
   - Calls `algorithms/ast-parser.py` per file
   - Extracts: functions, classes, imports, calls, complexity
3. Aggregate coverage, spawn more if < 80%
4. Build dependency graph: `algorithms/build-dep-graph.py`
5. Community detection: `algorithms/louvain-community.py`
6. Identify critical components: `algorithms/pagerank.py`
7. Extract features: `algorithms/feature-extractor.py`

**Output**:
- `.migrate/discovery/coverage-map.json`
- `.migrate/discovery/dependency-graph.json`
- `.migrate/discovery/communities.json`
- `.migrate/discovery/critical-components.json`
- `.migrate/discovery/features-extracted.json`

---

## Phase 2: Analysis (Feature Compatibility + Risk)

**Goal**: Assess feasibility, score risk per component

**Dynamic Agent Count**: `len(communities)` (one Opus Architect per community)

**Process**:
1. Define target features: `algorithms/target-features.py`
2. Compute compatibility: `algorithms/compatibility-matrix.py`
3. Dispatch Architect agents in parallel with prompt from `prompts/architect-analyzer.md`:
   - Compute complexity: `algorithms/complexity-scorer.py`
   - Compute fan-out: `algorithms/fan-out.py`
   - Compute risk: `complexity × fan_out × feature_difficulty`
   - Identify blockers (reflection-heavy, circular deps, etc.)
4. Aggregate analysis: `algorithms/aggregate-analysis.py`
5. **User gate**: Present feasibility report, wait for approval

**Output**:
- `.migrate/analysis/compatibility-matrix.json`
- `.migrate/analysis/feasibility-report.json`
- User approval to proceed

---

## Phase 3: Planning (Graph Algorithms)

**Goal**: Compute migration order, parallelization batches, critical path

**Pure Algorithms** (no agents)

**Process**:
1. Topological sort: `algorithms/topo-sort.py`
2. Priority ordering (risk-based): `algorithms/priority-order.py`
3. Graph coloring (parallelization): `algorithms/graph-coloring.py`
4. Critical path: `algorithms/critical-path.py`
5. Adapter boundaries: `algorithms/adapter-boundaries.py`

**Output**:
- `.migrate/planning/migration-order.json`
- `.migrate/planning/batches.json`
- `.migrate/planning/critical-path.json`
- `.migrate/planning/adapters-needed.json`

---

## Phase 4: Execution (FDD Integration)

**Goal**: Migrate modules one-by-one using workstream-fdd

**Per-Module Execution**

**Process**:
1. For each module in migration order:
   - Prepare FDD input: dependency subgraph, source files, target constraints
   - Invoke: `Skill({skill: "workstream-fdd", args: "--input-file .migrate/execution/module-X-fdd-input.json"})`
   - On success: checkpoint commit, record SHA
   - On failure: rollback, ask user (retry/skip/abort)
2. Generate adapters for cross-module boundaries:
   - Dispatch adapter generators with prompt from `prompts/adapter-generator.md`
   - Write to `.migrate/execution/adapters/`
3. Update migration status after each module

**Output**:
- `.migrate/execution/module-<id>-fdd-output.json` per module
- `.migrate/execution/adapters/*.{ext}` adapter code
- `.migrate/checkpoints.json` with git SHAs

---

## Phase 5: Verification (Behavioral Equivalence)

**Goal**: Verify source and target behave identically

**Dynamic Agent Count**: `len(migrated_modules)` (one Sonnet Verifier per module)

**Process**:
1. Dispatch verifiers in parallel with prompt from `prompts/verifier-agent.md`:
   - Metamorphic testing: `algorithms/metamorphic-tester.py`
   - Differential testing: `algorithms/differential-tester.py`
   - Property-based testing: `algorithms/property-tester.py`
   - Performance benchmarking: `algorithms/perf-benchmark.py`
2. Aggregate results: `algorithms/aggregate-verification.py`
3. **User gate**: Present verification report, wait for acceptance
4. Generate final report: `algorithms/generate-report.py`

**Output**:
- `.migrate/verification/final-report.json`
- `.migrate/MIGRATION-REPORT.md`
- User acceptance

---

## Final Report

```markdown
## Migration Report: {{SOURCE_LANG}} → {{TARGET_LANG}}

**Status**: {{STATUS}}
**Modules Migrated**: {{MIGRATED}}/{{TOTAL}}
**Verification Pass Rate**: {{PASS_RATE}}%
**Total Time**: {{DURATION_HOURS}}h ({{DURATION_DAYS}} days)
**Total Cost**: ${{COST}}

### Verification Results
- Metamorphic: {{META_PASS}}/{{META_TOTAL}} ({{META_RATE}}%)
- Differential: {{DIFF_PASS}}/{{DIFF_TOTAL}} ({{DIFF_RATE}}%)
- Property-based: {{PROP_PASS}}/{{PROP_TOTAL}} ({{PROP_RATE}}%)
- Performance: {{PERF_STATUS}}

### Known Issues
{{ISSUES}}

### Rollback Procedure
```bash
git reset --hard {{CHECKPOINT_SHA}}
```

**Migration complete. Ready for staging deployment.**
```

---

## Orchestration Notes

**Parallelism**:
- Phase 0: Sequential (initialization)
- Phase 1: **Parallel** (all foragers)
- Phase 2: **Parallel** (all architects)
- Phase 3: Sequential (pure algorithms, fast)
- Phase 4: Sequential per module (FDD handles internal parallelism)
- Phase 5: **Parallel** (all verifiers)

**Checkpoints**:
- After Phase 0: Initial checkpoint
- After each module in Phase 4: Module checkpoint
- After Phase 5: Final checkpoint

**User Gates**:
- Phase 0: Cost estimate approval
- Phase 2: Feasibility report approval
- Phase 5: Verification acceptance

**Error Handling**:
- Agent timeout: Retry once, then mark blocked
- Module migration failure: Rollback, ask user (retry/skip/abort)
- Verification failure: Present details, offer investigation

**Dynamic Scaling**:
- Foragers: `max(5, min(20, LOC // 10000))`, adaptive if coverage < 80%
- Architects: `len(communities)`
- Verifiers: `len(migrated_modules)`

**References**:
- **Authoritative phase flow**: `PROCESS.md`
- **Agent prompts**: `prompts/*.md`
- **Algorithm details**: `docs/algorithm-justifications.md`
- **FDD integration**: `docs/fdd-integration.md`

---

## Hard Safety Rules

1. **Never force-push** or modify user's working branch destructively
2. **Always create checkpoint commit** before Phase 4
3. **Never modify secrets files** (.env*, *.pem, *.key)
4. **Always verify git tree clean** before starting
5. **Always prompt user** at decision gates (cost, feasibility, verification)
6. **Never proceed without user approval** at gates
7. **Always create rollback points** (checkpoint per module)
8. **Always generate adapters** for cross-module boundaries

---

## Completion Criteria

Migration is complete when:
1. ✅ All modules migrated (or explicitly skipped)
2. ✅ All adapters generated
3. ✅ Verification pass rate > 95%
4. ✅ No performance regressions > 3x
5. ✅ All checkpoints recorded
6. ✅ Final report generated
7. ✅ User accepted results

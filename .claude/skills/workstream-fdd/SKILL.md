---
name: workstream-fdd
description: "Feature-Driven Development with biological algorithms. Real AST parsing via tree-sitter, Physarum path optimization, immune failure memory, genetic decomposition strategies, staged building with continuous testing. Builds complex features by breaking them into units, optimizing build order, and validating at every stage. Learns from failures across runs."
version: 1.0.0
triggers:
  - "workstream-fdd"
  - "feature driven development"
  - "build feature"
  - "fdd"
allowed-tools:
  - Agent
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
---

# workstream-fdd: Feature-Driven Development with Biological Algorithms

Multi-algorithm orchestration skill that decomposes complex features into testable units using real AST parsing, executes them with biological optimization algorithms, and ensures continuous validation at every stage.

## Context
- Directory: !`pwd`
- Branch: !`git branch --show-current 2>/dev/null || echo "not a git repo"`
- Language: !`find . -maxdepth 2 -name "*.py" -o -name "*.ts" -o -name "*.js" -o -name "*.java" -o -name "*.go" | head -1 | sed 's/.*\.//' || echo "unknown"`

## Feature Request
$ARGUMENTS

If the feature request above is empty or blank, stop here and ask the user: "What feature would you like me to build?" Wait for their response before proceeding to Phase 0.

---

## Overview

This skill uses 6 biological algorithms working together as an ecosystem:

1. **Morphogenesis-StageBuilder** - Progressive building (embryonic → core → advanced → mature)
2. **Physarum-PathOptimizer** - Multi-objective dependency path optimization
3. **AntColony-StrategyTracker** - Distributed strategy learning from success
4. **Genetic-StrategyExplorer** - Parallel decomposition strategy evaluation
5. **ImmuneSystem-PatternMemory** - Failure pattern recognition across runs
6. **Hebbian-GranularityAdapter** - Auto-adjusting unit granularity from test correlations

**Foundation**: Real AST parsing via tree-sitter (50+ languages) provides accurate dependency graphs.

**Full phase flow**: See `PROCESS.md` for authoritative execution details.

---

## Phase 0: Initialize

1. **Parse feature request**: Extract what needs to be built
2. **Detect project context**:
   - Language/framework (Python+pytest, TypeScript+Jest, Java+JUnit, etc.)
   - Test framework
   - Project structure
3. **Load cross-run memory**:
   - Failure patterns: `python .claude/skills/workstream-fdd/algorithms/load_memory.py --type failure-patterns`
   - Strategy weights: `python .claude/skills/workstream-fdd/algorithms/load_memory.py --type success-strategies`
   - Granularity hints: `python .claude/skills/workstream-fdd/algorithms/load_memory.py --type correlation-matrix`
4. **Create checkpoint**:
   - Verify git tree clean: `git status --porcelain` must be empty
   - Create checkpoint commit: `git commit --allow-empty -m "chore: pre-fdd checkpoint $(date +%Y%m%d-%H%M%S)"`
   - Record SHA in `.fdd/state.json`
5. **Initialize state directory**: `mkdir -p .fdd/logs`
6. **Cost estimate**: 
   - Simple feature (≤10 units): $15-25
   - Medium feature (10-30 units): $30-50
   - Complex feature (30+ units): $60-100
   - Prompt user: "Estimated cost: $X-Y. Continue? (y/n)"

---

## Phase 1: Transcription (AST Parsing)

**Goal**: Parse codebase into AST, extract dependency graph

**Agent**: Transcriptionist (Sonnet)

**Algorithm**: tree-sitter AST parsing

**Process**:
1. Identify relevant files for this feature (based on feature request + existing patterns)
2. Dispatch Transcriptionist agent with prompt from `prompts/transcriptionist.md`:
   - `{{FEATURE_REQUEST}}` = user's feature description
   - `{{PROJECT_ROOT}}` = absolute path
   - `{{LANGUAGE}}` = detected language
   - `{{RELEVANT_DIRS}}` = directories that likely contain related code
3. Agent calls `algorithms/ast-parser.py` for each file:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/ast-parser.py \
     --file <path> \
     --output .fdd/ast/<file_hash>.json
   ```
4. Agent builds dependency graph from AST outputs
5. Write `.fdd/dependency-graph.json`

**Output schema**:
```json
{
  "nodes": [
    {
      "id": "node_1",
      "type": "function|class|module",
      "name": "authenticate_user",
      "file": "src/auth.py",
      "lines": [10, 45],
      "complexity": 15
    }
  ],
  "edges": [
    {
      "from": "node_1",
      "to": "node_2",
      "type": "calls|imports|uses"
    }
  ]
}
```

---

## Phase 2: Genome Mapping (Feature → Units Decomposition)

**Goal**: Generate multiple decomposition strategies, pick best via fitness

**Agent**: Genome-Architect (Opus)

**Algorithm**: Genetic-StrategyExplorer

**Process**:
1. Load dependency graph from Phase 1
2. Dispatch Genome-Architect agent with prompt from `prompts/genome-architect.md`:
   - `{{FEATURE_REQUEST}}` = user's feature
   - `{{DEPENDENCY_GRAPH}}` = JSON from Phase 1
   - `{{FAILURE_PATTERNS}}` = loaded immune memory
   - `{{STRATEGY_WEIGHTS}}` = loaded success weights
   - `{{CORRELATION_HINTS}}` = loaded granularity hints
3. Agent generates 5 decomposition strategies:
   - Strategy A: Fine granularity, split by function
   - Strategy B: Medium granularity, split by file
   - Strategy C: Coarse granularity, split by feature component
   - Strategy D: Conservative (fewer, larger units)
   - Strategy E: Aggressive (many small units)
4. For each strategy, call:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/genetic-decomposer.py \
     --strategy .fdd/strategy-<N>.json \
     --dependency-graph .fdd/dependency-graph.json \
     --output .fdd/fitness-<N>.json
   ```
5. Pick strategy with highest fitness score
6. Write `.fdd/units.json` with winning strategy

**Units schema**:
```json
{
  "strategy_used": "strategy-B",
  "fitness_score": 0.87,
  "units": [
    {
      "id": "unit_1",
      "name": "user_authentication",
      "description": "Implement OAuth login flow",
      "stage": "core",
      "dependencies": [],
      "files_to_modify": ["src/auth.py"],
      "estimated_complexity": 20,
      "risk_level": "medium"
    }
  ]
}
```

---

## Phase 3: Expression Control (Build Order Optimization)

**Goal**: Find optimal build order maximizing parallelism + speed + safety

**Agent**: Expression-Controller (Sonnet)

**Algorithm**: Physarum-PathOptimizer

**Process**:
1. Load units from Phase 2
2. Call Physarum optimizer:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/physarum-optimizer.py \
     --units .fdd/units.json \
     --dependency-graph .fdd/dependency-graph.json \
     --iterations 10 \
     --output .fdd/build-order.json
   ```
3. Optimizer runs flow network simulation:
   - Initialize flow = 1.0 on all edges
   - Place food sources at leaf nodes
   - For 10 iterations: reinforce successful paths, decay others
   - Extract staged build order from final flow network
4. Write `.fdd/build-order.json`

**Build order schema**:
```json
{
  "stages": [
    {
      "stage": "embryonic",
      "units": ["unit_1", "unit_2"],
      "parallelism": 2,
      "description": "Minimal skeleton"
    },
    {
      "stage": "core",
      "units": ["unit_3", "unit_4", "unit_5"],
      "parallelism": 3,
      "description": "Essential functionality"
    }
  ],
  "total_units": 15,
  "max_parallelism": 5,
  "estimated_time": "~30min"
}
```

---

## Phase 4: Immune Check

**Goal**: Check units against failure pattern memory, adjust risky ones

**Algorithm**: ImmuneSystem-PatternMemory (pure algorithm, no agent)

**Process**:
1. Load failure patterns from memory
2. For each unit in build order:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/immune-matcher.py \
     --unit .fdd/units/<unit_id>.json \
     --patterns .claude/skills/workstream-fdd/memory/failure-patterns.json \
     --threshold 0.8 \
     --output .fdd/immune-flags/<unit_id>.json
   ```
3. If similarity > 0.8 to any pattern:
   - Flag unit as high-risk
   - Recommend finer granularity split
   - Add extra validation tests
   - Adjust strategy for that unit
4. Write `.fdd/build-order-adjusted.json`

---

## Phase 5: Translation (Build Units)

**Goal**: Implement each unit with tests, stage by stage

**Agent**: Ribosome-Builder (Sonnet, parallel per stage)

**Algorithm**: Morphogenesis-StageBuilder + AntColony-StrategyTracker

**Process**:
1. Load adjusted build order from Phase 4
2. For each stage (embryonic → core → advanced → mature):
   
   **Dispatch builders in parallel**:
   ```python
   # For all units in current stage with satisfied dependencies
   for unit in stage.units:
       if dependencies_satisfied(unit):
           Agent({
               subagent_type: "general-purpose",
               model: "sonnet",
               prompt: render_prompt(
                   "prompts/ribosome-builder.md",
                   {
                       "UNIT_ID": unit.id,
                       "UNIT_SPEC": unit.description,
                       "STRATEGY": weighted_choice(strategy_weights),  # ACO
                       "DEPENDENCIES": unit.dependencies,
                       "IMMUNE_FLAGS": unit.immune_flags,
                       "RISK_LEVEL": unit.risk_level,
                       "LANGUAGE": project.language,
                       "FRAMEWORK": project.framework,
                       "TEST_FRAMEWORK": project.test_framework
                   }
               )
           })
   ```
   
   **Wait for all stage builders to complete**
   
   **Checkpoint on success**:
   ```bash
   git add .
   git commit -m "feat: completed stage ${stage.name} - ${stage.units.length} units"
   ```
   
   **On failure**: Rollback unit, mark for retry with different strategy

3. Record results in `.fdd/translation-results.json`

---

## Phase 6: Quality Control (Testing)

**Goal**: Write and run tests for each unit

**Agent**: T-Cell-Tester (Sonnet, parallel per unit)

**Process**:
1. For each completed unit, dispatch tester in parallel:
   ```python
   Agent({
       model: "sonnet",
       prompt: render_prompt(
           "prompts/t-cell-tester.md",
           {
               "UNIT_ID": unit.id,
               "CODE_WRITTEN": unit.code_files,
               "TEST_FRAMEWORK": project.test_framework,
               "COVERAGE_TARGETS": ["happy_path", "edge_cases", "error_handling"]
           }
       )
   })
   ```
2. Each tester:
   - Writes test for the unit
   - Runs test
   - Records pass/fail + coverage
   - If failed: extracts failure signature
3. Aggregate results to `.fdd/test-results.json`
4. For failures: call immune matcher to create failure pattern

---

## Phase 7: Cellular Repair (Fix Failures)

**Goal**: Retry failed units with different strategies

**Agent**: Ribosome-Builder (retry mode)

**Process**:
1. Load failed units from Phase 6
2. For each failure:
   - Pick alternative strategy (highest weight, different from what failed)
   - Retry build with new strategy
   - Re-test
3. If still failing after 2 retries:
   - Mark as blocked
   - Escalate to user with details
   - Store failure pattern for immune memory

---

## Phase 8: Homeostasis (System Validation)

**Goal**: Verify entire system is healthy

**Agent**: Homeostasis-Monitor (Sonnet)

**Process**:
1. Dispatch monitor agent with prompt from `prompts/homeostasis-monitor.md`
2. Agent performs:
   - Full integration test run
   - Unit test regression check
   - API contract validation
   - Performance smoke test
   - Security scan (basic)
3. If any check fails:
   - Identify which units are responsible
   - Rollback to last stable stage checkpoint
   - Report details to user
4. If all pass:
   - Mark feature complete
   - Proceed to memory consolidation

---

## Phase 9: Memory Consolidation (Learning)

**Goal**: Learn from this run, update cross-run memory

**Agent**: Memory-Cell (Haiku)

**Algorithm**: Hebbian-GranularityAdapter

**Process**:
1. Analyze test correlation matrix:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/correlation-analyzer.py \
     --test-results .fdd/test-results.json \
     --output .fdd/correlation-analysis.json
   ```
2. Update cross-run memory files:
   
   **Failure patterns**:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type failure-patterns \
     --new-patterns .fdd/failure-patterns-this-run.json \
     --output .claude/skills/workstream-fdd/memory/failure-patterns.json
   ```
   
   **Strategy weights**:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type success-strategies \
     --results .fdd/translation-results.json \
     --output .claude/skills/workstream-fdd/memory/success-strategies.json
   ```
   
   **Correlation matrix**:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type correlation-matrix \
     --analysis .fdd/correlation-analysis.json \
     --output .claude/skills/workstream-fdd/memory/correlation-matrix.json
   ```

3. Dispatch Memory-Cell agent for final report generation

---

## Final Report

```markdown
## workstream-fdd: Feature Complete

**Feature**: {{FEATURE_REQUEST}}
**Strategy**: {{STRATEGY_USED}}
**Units built**: {{TOTAL_UNITS}}
**Stages completed**: {{STAGES}}
**Tests passing**: {{TEST_PASS_RATE}}%

### Build Timeline
| Stage | Units | Time | Status |
|-------|-------|------|--------|
| Embryonic | 2 | 3m | ✓ |
| Core | 5 | 12m | ✓ |
| Advanced | 8 | 18m | ✓ |

### Learning Summary
- New failure patterns recorded: {{NEW_PATTERNS}}
- Strategy weights updated: {{UPDATED_STRATEGIES}}
- Granularity adjustments: {{GRANULARITY_CHANGES}}

### Homeostasis Status
- Integration tests: ✓ PASS
- Unit tests: ✓ PASS ({{PASS_COUNT}}/{{TOTAL_COUNT}})
- Performance: ✓ PASS
- Security: ✓ PASS

**Feature is ready for review.**
```

---

## Orchestration Notes

**Parallelism**:
- Phase 1: Sequential (dependency graph)
- Phase 2: Sequential (strategy generation)
- Phase 3: Sequential (path optimization)
- Phase 4: Sequential (immune check)
- Phase 5: **Parallel within stage** (all units with satisfied dependencies)
- Phase 6: **Parallel** (all testers)
- Phase 7: **Parallel** (all retries)
- Phase 8: Sequential (system validation)
- Phase 9: Sequential (memory consolidation)

**Checkpoints**:
- After Phase 0: Initial checkpoint
- After each stage in Phase 5: Stage checkpoint
- After Phase 8: Final checkpoint

**Error Handling**:
- Agent timeout: Retry once, then mark unit as blocked
- Test failure: Trigger repair phase
- Homeostasis failure: Rollback to last stage checkpoint
- Memory update failure: Continue (non-critical)

**References**:
- **Authoritative phase flow**: `PROCESS.md`
- **Agent prompts**: `prompts/*.md`
- **Algorithm details**: `docs/biological-algorithms.md`
- **AST parsing guide**: `docs/ast-parsing.md`
- **Naming conventions**: `docs/naming-conventions.md`

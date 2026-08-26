# workstream-fdd Process Reference

Authoritative phase-by-phase flow. `SKILL.md` delegates to this document for execution details. Every orchestrator run MUST follow these phases in order.

## Phase 0: Initialize & Pre-flight

### Step 0.1: Parse Feature Request
Extract feature description from $ARGUMENTS. If empty, prompt user and wait.

### Step 0.2: Detect Project Context
```bash
# Language detection
find . -maxdepth 3 -name "*.py" -o -name "*.ts" -o -name "*.tsx" -o -name "*.js" -o -name "*.jsx" -o -name "*.java" -o -name "*.go" -o -name "*.rs" | head -20

# Framework detection
if [ -f "package.json" ]; then
  cat package.json | grep -E "react|vue|angular|express|nestjs"
elif [ -f "pyproject.toml" ]; then
  cat pyproject.toml | grep -E "django|fastapi|flask"
elif [ -f "pom.xml" ] || [ -f "build.gradle" ]; then
  echo "java/spring"
fi

# Test framework detection
if [ -f "pytest.ini" ] || grep -q "pytest" pyproject.toml 2>/dev/null; then
  echo "pytest"
elif grep -q "jest\|vitest" package.json 2>/dev/null; then
  grep -o "jest\|vitest" package.json | head -1
elif [ -f "pom.xml" ]; then
  echo "junit"
fi
```

Store results in `.fdd/project-context.json`:
```json
{
  "language": "typescript",
  "framework": "react",
  "test_framework": "vitest",
  "project_root": "/absolute/path",
  "detected_at": "2026-08-26T10:00:00Z"
}
```

### Step 0.3: Load Cross-Run Memory
```bash
python .claude/skills/workstream-fdd/algorithms/load_memory.py \
  --type failure-patterns \
  --project-root . \
  --max 20 \
  > .fdd/loaded-failure-patterns.json

python .claude/skills/workstream-fdd/algorithms/load_memory.py \
  --type success-strategies \
  --project-root . \
  > .fdd/loaded-strategies.json

python .claude/skills/workstream-fdd/algorithms/load_memory.py \
  --type correlation-matrix \
  --project-root . \
  > .fdd/loaded-correlations.json
```

If memory files don't exist yet (first run in this project), scripts return empty arrays - continue normally.

### Step 0.4: Verify Git State
```bash
# Check working tree clean
if [ -n "$(git status --porcelain)" ]; then
  echo "ERROR: Working tree not clean. Commit or stash changes first."
  exit 1
fi

# Check no secrets staged
if git diff --cached --name-only | grep -E '\.env|\.pem|\.key|credentials'; then
  echo "ERROR: Secrets files staged. Unstage before continuing."
  exit 1
fi
```

### Step 0.5: Create Checkpoint
```bash
# Create checkpoint commit
CHECKPOINT_SHA=$(git commit --allow-empty -m "chore: pre-fdd checkpoint $(date +%Y%m%d-%H%M%S)" | grep -oE '[0-9a-f]{40}' | head -1)

# Or extract from git log if commit succeeds but grep fails
if [ -z "$CHECKPOINT_SHA" ]; then
  CHECKPOINT_SHA=$(git rev-parse HEAD)
fi

echo "Checkpoint: $CHECKPOINT_SHA"
```

### Step 0.6: Initialize State
```bash
mkdir -p .fdd/logs .fdd/ast .fdd/strategies .fdd/immune-flags

# Write state.json
cat > .fdd/state.json << EOF
{
  "run_id": "fdd-$(date +%Y%m%d-%H%M%S)",
  "checkpoint_sha": "$CHECKPOINT_SHA",
  "feature_request": "$FEATURE_REQUEST",
  "phase": "initialized",
  "started_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "project_context": $(cat .fdd/project-context.json)
}
EOF
```

### Step 0.7: Cost Estimate & User Confirmation
Estimate based on project size:
```bash
# Count relevant files
FILE_COUNT=$(find . -name "*.py" -o -name "*.ts" -o -name "*.js" -o -name "*.java" | wc -l | tr -d ' ')

# Estimate units (heuristic)
if [ $FILE_COUNT -lt 10 ]; then
  EST_UNITS=5-10
  EST_COST="\$15-25"
elif [ $FILE_COUNT -lt 50 ]; then
  EST_UNITS=10-30
  EST_COST="\$30-50"
else
  EST_UNITS=30-60
  EST_COST="\$60-100"
fi

echo "Estimated: $EST_UNITS units, cost $EST_COST"
```

Prompt user: "Proceed with feature build? (y/n)"
Wait for explicit `y` before continuing.

---

## Phase 1: Transcription (AST Parsing)

### Step 1.1: Identify Relevant Files
Based on feature request, identify which files/directories are likely relevant.

Example heuristics:
- "authentication" → `**/auth*`, `**/login*`, `**/session*`
- "API endpoint" → `**/routes*`, `**/api*`, `**/controllers*`
- "database" → `**/models*`, `**/schema*`, `**/migrations*`

### Step 1.2: Dispatch Transcriptionist Agent
Read `prompts/transcriptionist.md`, substitute placeholders:
- `{{FEATURE_REQUEST}}` = user's feature description
- `{{PROJECT_ROOT}}` = absolute path to project root
- `{{LANGUAGE}}` = from project-context.json
- `{{FRAMEWORK}}` = from project-context.json
- `{{RELEVANT_PATTERNS}}` = glob patterns for relevant files
- `{{FILE_COUNT}}` = estimated file count

Dispatch:
```python
Agent({
    subagent_type: "general-purpose",
    model: "sonnet",
    prompt: rendered_transcriptionist_prompt
})
```

### Step 1.3: Agent Executes AST Parsing
Agent calls `algorithms/ast-parser.py` for each file:
```bash
python .claude/skills/workstream-fdd/algorithms/ast-parser.py \
  --file src/auth/login.ts \
  --language typescript \
  --output .fdd/ast/login_ts_abc123.json
```

Parser extracts:
- Function definitions
- Class definitions
- Import statements
- Function calls
- Variable references
- Control flow structures

### Step 1.4: Build Dependency Graph
Agent aggregates AST outputs into dependency graph with nodes (functions/classes) and edges (calls/imports/uses).

Write `.fdd/dependency-graph.json`:
```json
{
  "nodes": [
    {
      "id": "func_authenticate_user",
      "type": "function",
      "name": "authenticate_user",
      "file": "src/auth/login.ts",
      "lines": [15, 48],
      "complexity": 12,
      "calls": ["func_validate_token", "func_fetch_user"]
    }
  ],
  "edges": [
    {
      "from": "func_authenticate_user",
      "to": "func_validate_token",
      "type": "calls"
    }
  ],
  "metadata": {
    "total_nodes": 45,
    "total_edges": 78,
    "entry_points": ["func_login_handler"]
  }
}
```

### Step 1.5: Update State
```bash
jq '.phase = "transcription-complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 2: Genome Mapping (Feature → Units Decomposition)

### Step 2.1: Load Inputs
- Dependency graph: `.fdd/dependency-graph.json`
- Failure patterns: `.fdd/loaded-failure-patterns.json`
- Strategy weights: `.fdd/loaded-strategies.json`
- Correlation hints: `.fdd/loaded-correlations.json`

### Step 2.2: Dispatch Genome-Architect Agent
Read `prompts/genome-architect.md`, substitute:
- `{{FEATURE_REQUEST}}`
- `{{DEPENDENCY_GRAPH}}` = entire JSON (if <10KB) or path to file
- `{{FAILURE_PATTERNS}}` = loaded patterns summary
- `{{STRATEGY_WEIGHTS}}` = current weights
- `{{CORRELATION_HINTS}}` = granularity recommendations
- `{{PROJECT_CONTEXT}}`

Dispatch:
```python
Agent({
    subagent_type: "general-purpose",
    model: "opus",  # Opus for strategic decomposition
    prompt: rendered_genome_architect_prompt
})
```

### Step 2.3: Generate 5 Decomposition Strategies
Agent produces 5 strategies with different approaches:

**Strategy A** (fine-grained):
- Split by function
- Many small units
- High parallelism potential

**Strategy B** (medium):
- Split by file
- Balanced unit size
- Moderate parallelism

**Strategy C** (coarse):
- Split by feature component
- Fewer larger units
- Lower parallelism but clearer boundaries

**Strategy D** (conservative):
- Minimal splitting
- Only split where dependencies force it
- Lower risk

**Strategy E** (aggressive):
- Maximum splitting
- Every function = unit
- Maximum parallelism

Each strategy written to `.fdd/strategies/strategy-<A-E>.json`

### Step 2.4: Evaluate Fitness
For each strategy, call genetic decomposer:
```bash
python .claude/skills/workstream-fdd/algorithms/genetic-decomposer.py \
  --strategy .fdd/strategies/strategy-A.json \
  --dependency-graph .fdd/dependency-graph.json \
  --output .fdd/strategies/fitness-A.json
```

Fitness calculation:
```python
def fitness(strategy):
    # Test coverage estimate (can all units be tested independently?)
    coverage = estimate_test_coverage(strategy)
    
    # Parallelism (how many units can build concurrently?)
    parallelism = count_independent_units(strategy) / len(strategy.units)
    
    # Complexity penalty (smaller units = higher overhead)
    avg_complexity = sum(u.complexity for u in strategy.units) / len(strategy.units)
    complexity_score = 1.0 if 10 < avg_complexity < 50 else 0.5
    
    return (coverage * 0.4 + 
            parallelism * 0.3 + 
            complexity_score * 0.3)
```

### Step 2.5: Select Best Strategy
```bash
# Find highest fitness
BEST=$(jq -s 'sort_by(.fitness) | reverse | .[0]' .fdd/strategies/fitness-*.json)
BEST_NAME=$(echo $BEST | jq -r '.strategy_id')

cp .fdd/strategies/$BEST_NAME.json .fdd/units.json
```

### Step 2.6: Update State
```bash
jq --arg best "$BEST_NAME" --argjson fitness "$BEST_FITNESS" \
  '.phase = "genome-mapping-complete" | .best_strategy = $best | .fitness = $fitness' \
  .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 3: Expression Control (Build Order Optimization)

### Step 3.1: Load Units
Read `.fdd/units.json`

### Step 3.2: Run Physarum Optimizer
```bash
python .claude/skills/workstream-fdd/algorithms/physarum-optimizer.py \
  --units .fdd/units.json \
  --dependency-graph .fdd/dependency-graph.json \
  --iterations 10 \
  --alpha 0.4 \
  --beta 0.3 \
  --gamma 0.3 \
  --output .fdd/build-order.json \
  --log .fdd/logs/physarum.log
```

**Physarum Algorithm**:
```python
# Initialize flow network
flow = {edge: 1.0 for edge in dependency_graph.edges}

for iteration in range(10):
    # Try all paths from root to leaves
    for path in find_all_paths(dependency_graph):
        # Multi-objective fitness
        path_fitness = (
            alpha * (1.0 / path_length(path)) +      # Speed
            beta * parallelism_score(path) +          # Parallelism
            gamma * (1.0 - risk_score(path))         # Safety
        )
        
        # Reinforce successful paths
        if path_fitness > threshold:
            for edge in path:
                flow[edge] *= (1.0 + reinforcement_rate)
    
    # Decay all flows (evaporation)
    for edge in flow:
        flow[edge] *= decay_rate
    
    # Prune weak edges
    flow = {e: f for e, f in flow.items() if f >= min_flow}

# Extract staged build order from flow network
stages = extract_stages_from_flow(flow, dependency_graph)
```

Output `.fdd/build-order.json`:
```json
{
  "algorithm": "physarum",
  "iterations": 10,
  "stages": [
    {
      "stage": "embryonic",
      "description": "Minimal skeleton",
      "units": ["unit_1", "unit_2"],
      "dependencies_satisfied": true,
      "parallelism": 2
    },
    {
      "stage": "core",
      "description": "Essential functionality",
      "units": ["unit_3", "unit_4", "unit_5"],
      "dependencies_satisfied": true,
      "parallelism": 3
    }
  ],
  "total_units": 15,
  "max_parallelism": 5,
  "estimated_duration_minutes": 28
}
```

### Step 3.3: Update State
```bash
jq '.phase = "expression-control-complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 4: Immune Check

**Pure algorithm, no agent dispatch**

### Step 4.1: Load Inputs
- Build order: `.fdd/build-order.json`
- Failure patterns: `.fdd/loaded-failure-patterns.json`

### Step 4.2: Match Each Unit Against Patterns
```bash
for unit in $(jq -r '.stages[].units[]' .fdd/build-order.json); do
  python .claude/skills/workstream-fdd/algorithms/immune-matcher.py \
    --unit .fdd/units.json \
    --unit-id "$unit" \
    --patterns .fdd/loaded-failure-patterns.json \
    --threshold 0.8 \
    --output .fdd/immune-flags/${unit}.json
done
```

**Immune Matcher Algorithm**:
```python
def match_pattern(unit, patterns, threshold):
    for pattern in patterns:
        # AST structure similarity
        ast_sim = tree_edit_distance(unit.ast_hash, pattern.ast_pattern)
        
        # Error type match
        error_match = 1.0 if unit.involves_similar_code(pattern.error_context) else 0.0
        
        # Combined similarity
        similarity = 0.7 * ast_sim + 0.3 * error_match
        
        if similarity > threshold:
            return {
                "matched": True,
                "pattern_id": pattern.id,
                "similarity": similarity,
                "recommendations": pattern.recommended_actions
            }
    
    return {"matched": False}
```

### Step 4.3: Adjust Flagged Units
If unit matches failure pattern:
- Mark `risk_level = "high"`
- Recommend splitting into smaller units
- Add extra validation tests
- Adjust build strategy

### Step 4.4: Write Adjusted Build Order
```bash
# Merge immune flags into build order
python .claude/skills/workstream-fdd/algorithms/merge_immune_flags.py \
  --build-order .fdd/build-order.json \
  --immune-flags .fdd/immune-flags/*.json \
  --output .fdd/build-order-adjusted.json
```

### Step 4.5: Update State
```bash
jq '.phase = "immune-check-complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 5: Translation (Build Units)

**Morphogenesis: Stage-by-stage building with checkpoints**

### Step 5.1: Load Adjusted Build Order
Read `.fdd/build-order-adjusted.json`

### Step 5.2: For Each Stage

```python
for stage in build_order.stages:
    print(f"Building stage: {stage.stage}")
    
    # Step 5.2.1: Dispatch Parallel Builders
    builder_agents = []
    for unit in stage.units:
        if dependencies_satisfied(unit):
            # Load strategy weight
            strategy = weighted_choice(loaded_strategies)
            
            # Render prompt
            prompt = render_prompt(
                "prompts/ribosome-builder.md",
                {
                    "UNIT_ID": unit.id,
                    "UNIT_NAME": unit.name,
                    "UNIT_SPEC": unit.description,
                    "STRATEGY": strategy,
                    "DEPENDENCIES": unit.dependencies,
                    "IMMUNE_FLAGS": unit.immune_flags or "none",
                    "RISK_LEVEL": unit.risk_level,
                    "LANGUAGE": project.language,
                    "FRAMEWORK": project.framework,
                    "TEST_FRAMEWORK": project.test_framework,
                    "FILES_TO_MODIFY": unit.files_to_modify,
                    "EXISTING_CODE_CONTEXT": read_existing_files(unit.files)
                }
            )
            
            # Dispatch builder
            agent = Agent({
                subagent_type: "general-purpose",
                model: "sonnet",
                prompt: prompt
            })
            builder_agents.append((unit.id, agent, strategy))
    
    # Step 5.2.2: Wait for All Builders
    results = []
    for unit_id, agent, strategy in builder_agents:
        result = await agent.complete()
        results.append({
            "unit_id": unit_id,
            "strategy_used": strategy,
            "status": result.status,  # "success" or "failed"
            "files_modified": result.files,
            "error": result.error if result.status == "failed" else None
        })
    
    # Step 5.2.3: Check Stage Success
    all_success = all(r.status == "success" for r in results)
    
    if all_success:
        # Checkpoint
        git add .
        git commit -m "feat: completed ${stage.stage} - ${len(stage.units)} units"
        
        # Record checkpoint
        checkpoint_sha = git rev-parse HEAD
        jq --arg stage "${stage.stage}" --arg sha "$checkpoint_sha" \
          '.checkpoints += [{stage: $stage, sha: $sha}]' \
          .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
        
        # Emit differentiation signals (continue to next stage)
        continue
    else:
        # Rollback failed units
        failed_units = [r for r in results if r.status == "failed"]
        for failed in failed_units:
            # Revert files
            git checkout HEAD -- ${failed.files_modified}
            
            # Mark for retry in Phase 7
            echo ${failed.unit_id} >> .fdd/failed-units.txt
        
        # Continue with successful units (partial stage completion)
```

### Step 5.3: Record Translation Results
Write `.fdd/translation-results.json`:
```json
{
  "stages_completed": ["embryonic", "core", "advanced"],
  "units_succeeded": 13,
  "units_failed": 2,
  "failed_unit_ids": ["unit_7", "unit_12"],
  "checkpoints": [
    {"stage": "embryonic", "sha": "abc123..."},
    {"stage": "core", "sha": "def456..."}
  ],
  "strategies_used": {
    "split_by_file": 8,
    "split_by_function": 5
  }
}
```

### Step 5.4: Update State
```bash
jq '.phase = "translation-complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 6: Quality Control (Testing)

### Step 6.1: Load Completed Units
Read `.fdd/translation-results.json` for successful units

### Step 6.2: Dispatch Parallel Testers
```python
test_agents = []
for unit_id in translation_results.units_succeeded:
    unit = get_unit_by_id(unit_id)
    
    prompt = render_prompt(
        "prompts/t-cell-tester.md",
        {
            "UNIT_ID": unit.id,
            "UNIT_NAME": unit.name,
            "CODE_FILES": unit.files_modified,
            "TEST_FRAMEWORK": project.test_framework,
            "COVERAGE_TARGETS": ["happy_path", "edge_cases", "error_handling"],
            "EXISTING_TESTS": find_existing_tests(unit),
            "LANGUAGE": project.language
        }
    )
    
    agent = Agent({
        subagent_type: "general-purpose",
        model: "sonnet",
        prompt: prompt
    })
    test_agents.append((unit.id, agent))
```

### Step 6.3: Collect Test Results
```python
test_results = []
for unit_id, agent in test_agents:
    result = await agent.complete()
    
    # Agent writes test and runs it
    test_result = {
        "unit_id": unit_id,
        "test_file": result.test_file,
        "passed": result.test_passed,
        "coverage": result.coverage_percent,
        "failures": result.failures if not result.test_passed else [],
        "execution_time_ms": result.execution_time
    }
    
    test_results.append(test_result)
    
    # If failed, extract failure signature
    if not result.test_passed:
        failure_pattern = extract_failure_signature(unit_id, result)
        write_json(f".fdd/failure-patterns-this-run/{unit_id}.json", failure_pattern)
```

### Step 6.4: Write Test Results
```json
{
  "total_units_tested": 13,
  "passed": 11,
  "failed": 2,
  "pass_rate": 0.846,
  "average_coverage": 0.78,
  "results": [
    {
      "unit_id": "unit_1",
      "passed": true,
      "coverage": 0.85
    },
    {
      "unit_id": "unit_3",
      "passed": false,
      "failures": ["TypeError: Cannot read property 'id' of undefined"]
    }
  ],
  "new_failure_patterns": 2
}
```

### Step 6.5: Update State
```bash
jq '.phase = "quality-control-complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Phase 7: Cellular Repair (Fix Failures)

### Step 7.1: Load Failed Units
```bash
FAILED_UNITS=$(jq -r '.results[] | select(.passed == false) | .unit_id' .fdd/test-results.json)
```

### Step 7.2: Retry with Alternative Strategies
```python
for unit_id in failed_units:
    unit = get_unit_by_id(unit_id)
    
    # Get current strategy
    current_strategy = unit.strategy_used
    
    # Pick alternative (highest weight, different from current)
    alternative_strategies = [
        s for s in loaded_strategies 
        if s.name != current_strategy
    ]
    alternative_strategies.sort(key=lambda s: s.weight, reverse=True)
    
    if not alternative_strategies:
        # No alternatives, escalate
        mark_blocked(unit_id, "no alternative strategies")
        continue
    
    # Retry with top alternative
    new_strategy = alternative_strategies[0]
    
    prompt = render_prompt(
        "prompts/ribosome-builder.md",
        {
            # Same params as Phase 5, but different strategy
            "STRATEGY": new_strategy.name,
            "RETRY_MODE": True,
            "PREVIOUS_FAILURE": unit.test_failure_message
        }
    )
    
    retry_agent = Agent({
        model: "sonnet",
        prompt: prompt
    })
    
    retry_result = await retry_agent.complete()
    
    # Re-test
    if retry_result.status == "success":
        test_again(unit_id)
    else:
        # Still failing after retry
        retry_count = unit.retry_count + 1
        if retry_count >= 2:
            mark_blocked(unit_id, "failed after 2 retries")
            escalate_to_user(unit_id, retry_result.error)
        else:
            # Try once more with next alternative
            continue
```

### Step 7.3: Update Results
Append retry outcomes to `.fdd/repair-results.json`

---

## Phase 8: Homeostasis (System Validation)

### Step 8.1: Dispatch Homeostasis Monitor
```python
prompt = render_prompt(
    "prompts/homeostasis-monitor.md",
    {
        "PROJECT_ROOT": project.root,
        "TEST_FRAMEWORK": project.test_framework,
        "FEATURE_REQUEST": feature_request,
        "UNITS_BUILT": total_units,
        "TRANSLATION_RESULTS": read_json(".fdd/translation-results.json"),
        "TEST_RESULTS": read_json(".fdd/test-results.json")
    }
)

monitor = Agent({
    subagent_type: "general-purpose",
    model: "sonnet",
    prompt: prompt
})
```

### Step 8.2: Monitor Performs Checks
Agent runs:
1. **Integration tests**: Full test suite run
2. **Unit test regression**: Verify existing tests still pass
3. **API contracts**: Check interfaces haven't broken
4. **Performance smoke test**: Basic perf benchmarks
5. **Security scan**: Basic static analysis

### Step 8.3: Evaluate Homeostasis
```python
homeostasis_result = await monitor.complete()

if homeostasis_result.all_checks_passed:
    # Feature is healthy
    jq '.phase = "homeostasis-pass"' .fdd/state.json > .fdd/state.tmp
    mark_feature_complete()
else:
    # System unhealthy
    failed_checks = homeostasis_result.failed_checks
    
    # Identify responsible units
    problematic_units = identify_units_causing_failures(failed_checks)
    
    # Rollback to last stable checkpoint
    last_stable = get_last_stable_checkpoint()
    git reset --hard ${last_stable.sha}
    
    # Report to user
    report_homeostasis_failure(failed_checks, problematic_units)
    
    # Mark phase
    jq '.phase = "homeostasis-fail"' .fdd/state.json > .fdd/state.tmp
```

### Step 8.4: Write Validation Report
`.fdd/homeostasis-report.json`:
```json
{
  "status": "pass",
  "checks": {
    "integration_tests": {"passed": true, "duration_ms": 4500},
    "unit_test_regression": {"passed": true, "tests_run": 247},
    "api_contracts": {"passed": true},
    "performance": {"passed": true, "p95_latency_ms": 120},
    "security": {"passed": true, "issues_found": 0}
  },
  "system_healthy": true
}
```

---

## Phase 9: Memory Consolidation (Learning)

### Step 9.1: Analyze Test Correlations
```bash
python .claude/skills/workstream-fdd/algorithms/correlation-analyzer.py \
  --test-results .fdd/test-results.json \
  --units .fdd/units.json \
  --output .fdd/correlation-analysis.json
```

**Hebbian Learning Algorithm**:
```python
# Build correlation matrix
test_outcomes = {unit.id: unit.passed for unit in test_results}
correlation_matrix = compute_correlation_matrix(test_outcomes)

# Extract patterns
recommendations = []
for (unit_a, unit_b) in all_pairs:
    corr = correlation_matrix[unit_a, unit_b]
    
    if corr > 0.9:
        # High positive correlation - always pass/fail together
        recommendations.append({
            "action": "merge",
            "units": [unit_a, unit_b],
            "correlation": corr,
            "reason": "Always pass/fail together - unnecessary separation"
        })
    elif corr < -0.7:
        # High negative correlation - anti-correlated
        recommendations.append({
            "action": "keep_separate",
            "units": [unit_a, unit_b],
            "correlation": corr,
            "reason": "Anti-correlated - genuine complexity boundary"
        })

return recommendations
```

### Step 9.2: Update Cross-Run Memory

**Failure Patterns**:
```bash
python .claude/skills/workstream-fdd/algorithms/update_memory.py \
  --type failure-patterns \
  --new-patterns .fdd/failure-patterns-this-run/*.json \
  --existing .claude/skills/workstream-fdd/memory/failure-patterns.json \
  --project-root $(pwd) \
  --output .claude/skills/workstream-fdd/memory/failure-patterns.json
```

**Strategy Weights** (ACO update):
```bash
python .claude/skills/workstream-fdd/algorithms/update_memory.py \
  --type success-strategies \
  --translation-results .fdd/translation-results.json \
  --test-results .fdd/test-results.json \
  --existing .claude/skills/workstream-fdd/memory/success-strategies.json \
  --project-root $(pwd) \
  --output .claude/skills/workstream-fdd/memory/success-strategies.json
```

Algorithm:
```python
# For each strategy used
for strategy_name, units_using_it in translation_results.strategies_used.items():
    success_count = count_successful_units(units_using_it, test_results)
    total_count = len(units_using_it)
    success_rate = success_count / total_count
    
    # Update weight (pheromone reinforcement)
    if success_rate > 0.8:
        weights[strategy_name] += 0.1  # Reinforce
    elif success_rate < 0.5:
        weights[strategy_name] *= 0.85  # Evaporate
    
    # Normalize
    total_weight = sum(weights.values())
    weights = {k: v/total_weight for k, v in weights.items()}
```

**Correlation Matrix**:
```bash
python .claude/skills/workstream-fdd/algorithms/update_memory.py \
  --type correlation-matrix \
  --correlation-analysis .fdd/correlation-analysis.json \
  --existing .claude/skills/workstream-fdd/memory/correlation-matrix.json \
  --project-root $(pwd) \
  --output .claude/skills/workstream-fdd/memory/correlation-matrix.json
```

### Step 9.3: Generate Final Report
Dispatch Memory-Cell agent (Haiku) to generate human-readable report:
```python
prompt = render_prompt(
    "prompts/memory-cell.md",
    {
        "FEATURE_REQUEST": feature_request,
        "STATE": read_json(".fdd/state.json"),
        "TRANSLATION_RESULTS": read_json(".fdd/translation-results.json"),
        "TEST_RESULTS": read_json(".fdd/test-results.json"),
        "HOMEOSTASIS_REPORT": read_json(".fdd/homeostasis-report.json"),
        "CORRELATION_ANALYSIS": read_json(".fdd/correlation-analysis.json"),
        "NEW_FAILURE_PATTERNS": count_files(".fdd/failure-patterns-this-run/"),
        "STRATEGY_UPDATES": read_json(".fdd/strategy-weight-updates.json")
    }
)

reporter = Agent({
    model: "haiku",
    prompt: prompt
})

final_report = await reporter.complete()
write_file(".fdd/REPORT.md", final_report.text)
```

### Step 9.4: Update State
```bash
jq '.phase = "complete"' .fdd/state.json > .fdd/state.tmp && mv .fdd/state.tmp .fdd/state.json
```

---

## Error Handling

### Agent Timeout
If agent doesn't respond within 5 minutes:
1. Retry once with identical prompt
2. If second timeout: mark unit as blocked, continue with other units
3. Log timeout to `.fdd/logs/errors.log`

### Test Failure
1. Extract failure signature
2. Add to failure patterns for this run
3. Trigger Phase 7 (repair) for that unit
4. If still failing after 2 retries: escalate to user

### Homeostasis Failure
1. Identify which units caused the failure
2. Rollback to last stable checkpoint: `git reset --hard <checkpoint_sha>`
3. Report details to user
4. Offer options:
   - Retry with different strategies
   - Exclude problematic units
   - Abort feature build

### Memory Update Failure
1. Log error (non-critical)
2. Continue without memory update
3. Memory will be stale for next run but won't block current run

---

## Checkpoints & Rollback

### Checkpoint Strategy
- **Phase 0**: Initial checkpoint before any changes
- **Phase 5**: After each morphogenesis stage (embryonic, core, advanced, mature)
- **Phase 8**: Final checkpoint after homeostasis pass

### Rollback Command
```bash
# User-initiated rollback
git reset --hard $(jq -r '.checkpoints[-1].sha' .fdd/state.json)

# Or specific stage
git reset --hard $(jq -r '.checkpoints[] | select(.stage == "core") | .sha' .fdd/state.json)
```

---

## Parallelism Rules

| Phase | Parallelism | Why |
|-------|-------------|-----|
| 0 | Sequential | Initialization |
| 1 | Sequential | Dependency graph must be complete |
| 2 | Sequential | Strategy evaluation is fast, Opus does it |
| 3 | Sequential | Path optimization is pure algorithm |
| 4 | Sequential | Pattern matching is fast |
| 5 | **Parallel within stage** | Units with satisfied dependencies build concurrently |
| 6 | **Parallel** | All testers can run concurrently |
| 7 | **Parallel** | All retries can run concurrently |
| 8 | Sequential | System-wide validation |
| 9 | Sequential | Memory consolidation |

**Max concurrent agents**: 10 (platform limit)

---

## Cost Tracking

Track actual cost vs estimate:
```bash
# After each agent completes, log cost
echo "agent_id,model,input_tokens,output_tokens,cost_usd" >> .fdd/logs/cost.csv
echo "${agent_id},sonnet,${in},${out},${cost}" >> .fdd/logs/cost.csv

# At end, compare
ESTIMATED_COST=$(jq -r '.estimated_cost' .fdd/state.json)
ACTUAL_COST=$(awk -F, '{sum+=$5} END {print sum}' .fdd/logs/cost.csv)

echo "Estimated: \$$ESTIMATED_COST"
echo "Actual: \$$ACTUAL_COST"
```

---

## State Persistence

All state lives in `.fdd/` directory (gitignored):
```
.fdd/
├── state.json                    # Run state + checkpoints
├── project-context.json          # Detected language/framework
├── dependency-graph.json         # AST-derived graph
├── units.json                    # Selected decomposition
├── build-order.json              # Physarum output
├── build-order-adjusted.json     # Post-immune-check
├── translation-results.json      # Build outcomes
├── test-results.json             # Test outcomes
├── homeostasis-report.json       # System validation
├── correlation-analysis.json     # Hebbian learning
├── REPORT.md                     # Final human-readable report
├── ast/                          # Per-file AST outputs
├── strategies/                   # 5 generated strategies + fitness
├── immune-flags/                 # Per-unit immune warnings
├── failure-patterns-this-run/    # New patterns from this run
└── logs/
    ├── transcription.log
    ├── genome-mapping.log
    ├── physarum.log
    ├── cost.csv
    └── errors.log
```

Add `.fdd/` to `.gitignore` if not already present.

---

## Hard Rules

1. **Never force-push** to any branch
2. **Never run `git reset --hard`** on user's working branch without explicit user approval
3. **Never modify `.env*`, `*.pem`, `*.key`**, or secrets files
4. **Always create checkpoint commit** before Phase 5 (translation)
5. **Always verify git tree clean** before starting
6. **Always prompt user** for cost estimate approval in Phase 0
7. **Never skip homeostasis** - system validation is mandatory
8. **Never delete cross-run memory** without user approval
9. **Always checkpoint after each morphogenesis stage**
10. **Never proceed if homeostasis fails** - rollback and report

---

## Completion Criteria

Feature is marked complete when:
1. ✅ All units built successfully
2. ✅ All unit tests passing
3. ✅ Integration tests passing
4. ✅ No regressions detected
5. ✅ Homeostasis validation passes
6. ✅ Final checkpoint created
7. ✅ Memory consolidated
8. ✅ Report generated

User reviews `.fdd/REPORT.md` and decides whether to merge or request changes.

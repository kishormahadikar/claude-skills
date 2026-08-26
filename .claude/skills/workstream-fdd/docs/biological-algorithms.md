# Biological Algorithms Reference

This document explains the 6 biological algorithms used in workstream-fdd and their mathematical foundations.

## 1. Morphogenesis-StageBuilder (Progressive Development)

**Biological Inspiration:** Embryonic development stages (zygote → embryo → fetus → mature organism)

**Problem Solved:** Determines optimal order to build units, respecting dependencies while maximizing parallelism.

**Algorithm:**
- Topological sort with flow-weighted ordering (from Physarum output)
- Groups units into stages based on dependency depth
- Units in same stage can build in parallel (no inter-dependencies)

**Stages:**
1. **Embryonic:** No dependencies, foundational units
2. **Core:** Depends on embryonic, central business logic
3. **Advanced:** Depends on core, feature-rich functionality
4. **Mature:** Depends on advanced, integration/polish

**Mathematical Model:**
```
Stage(unit) = max(Stage(dependency) + 1 for all dependencies)
Stage 0 = {units with no dependencies}
```

**Not Just Buzzword:** Genuine staged ordering prevents build failures from dependency violations. Each stage checkpoint allows rollback without losing entire build.

---

## 2. Physarum-PathOptimizer (Slime Mold Routing)

**Biological Inspiration:** *Physarum polycephalum* slime mold's ability to find optimal paths in maze-solving experiments

**Problem Solved:** Multi-objective optimization of build order (speed + parallelism + safety), better than simple topological sort which only satisfies constraints.

**Algorithm:**
1. Initialize flow network with uniform flow (1.0) on all edges
2. For 10 iterations:
   - Compute path fitness for all paths: α×speed + β×parallelism + γ×safety
   - Reinforce high-fitness paths: flow += 0.2
   - Decay low-fitness paths: flow *= 0.9
   - Prune paths below min_flow threshold (0.1)
3. Extract final order via topological sort weighted by flow strength

**Parameters:**
- α = 0.4 (speed weight)
- β = 0.3 (parallelism weight)
- γ = 0.3 (safety weight)
- Reinforcement rate = 0.2
- Decay rate = 0.9
- Min flow = 0.1

**Mathematical Model:**
```
flow[t+1](edge) = flow[t](edge) × (1 + reinforcement_rate × fitness(path))
flow[t+1](edge) = flow[t](edge) × decay_rate  (if not reinforced)
fitness(path) = α × (1 / path_length) + β × independent_units + γ × (1 / risk_score)
```

**Why Better Than Topo Sort:**
- Topo sort finds *a* valid order
- Physarum finds *best* order across 3 objectives simultaneously
- Naturally robust (multiple paths explored, converges to optimal)

**Not Just Buzzword:** Real flow network simulation with reinforcement learning. Solves genuine multi-objective optimization problem.

---

## 3. Genetic-StrategyExplorer (Strategy Evaluation)

**Biological Inspiration:** Natural selection and fitness-based evolution

**Problem Solved:** Evaluates 5 different decomposition strategies (file-based, function-based, data-flow, component, hybrid) and ranks by multi-objective fitness.

**Algorithm:**
1. Generate 5 candidate strategies (different decomposition approaches)
2. Evaluate fitness for each:
   - Test coverage potential: independent units = easier to test
   - Parallelism: independent units = can build concurrently
   - Complexity distribution: ideal range 10-50 (not too small, not too large)
3. Rank by weighted fitness: 0.4×coverage + 0.3×parallelism + 0.3×complexity
4. Select top 3 for Physarum optimization

**Fitness Components:**
```
coverage_score = sum(unit_testability) / unit_count
  where unit_testability = f(dependencies, complexity)
  
parallelism_score = avg_units_per_depth_level / total_units
  where depth = longest dependency chain to unit
  
complexity_score = ideal_units / total_units
  where ideal = units with complexity in [10, 50]
```

**Why Genetic:**
- Multiple candidate solutions (population)
- Fitness-based selection (survival of fittest)
- Weighted objectives (simulates environmental pressure)

**Not Just Buzzword:** Real fitness evaluation with multi-objective scoring. Explores diverse strategies rather than committing to one approach prematurely.

---

## 4. AntColony-StrategyTracker (Pheromone Reinforcement)

**Biological Inspiration:** Ant colony optimization - ants leave pheromone trails on successful paths

**Problem Solved:** Cross-run learning - which decomposition strategies work best for this project over time.

**Algorithm:**
1. Track strategy usage and success rates across runs
2. Update weights using pheromone rules:
   - **Reinforce:** If pass_rate > 0.8, weight += 0.1 (success = more pheromone)
   - **Evaporate:** If pass_rate < 0.5, weight *= 0.85 (failure = pheromone decay)
   - **Maintain:** If 0.5 ≤ pass_rate ≤ 0.8, weight unchanged
3. Normalize weights to sum to 1.0
4. Use weights to bias Strategy E (hybrid) in future runs

**Mathematical Model:**
```
pheromone[t+1] = pheromone[t] + Δpheromone  (if success)
pheromone[t+1] = pheromone[t] × evaporation_rate  (if failure)
Δpheromone = quality × pass_rate
evaporation_rate = 0.85
min_pheromone = 0.1 (floor, never fully forgotten)
```

**Persistence:**
- Stored in `.claude/skills/workstream-fdd/memory/success-strategies.json`
- Project-scoped (different projects have different optimal strategies)
- No expiry (strategies remain relevant)

**Not Just Buzzword:** Real pheromone update equations from ACO literature. Adaptive strategy selection based on empirical success.

---

## 5. ImmuneSystem-PatternMemory (Failure Recognition)

**Biological Inspiration:** Adaptive immune system remembers pathogens (T-cells, B-cells, antibodies)

**Problem Solved:** Remember past failure patterns and flag similar code before it fails again.

**Algorithm:**
1. Extract AST pattern from failed unit (structure + error context)
2. Store pattern with 90-day expiry
3. On future runs, match new units against pattern library:
   - **AST similarity:** Tree edit distance or keyword matching (0.7 weight)
   - **Error context match:** Error type keywords present in unit (0.3 weight)
   - **Threshold:** 0.8 (high confidence match)
4. If matched, flag unit as high-risk with recommendations

**Similarity Metric:**
```
similarity = 0.7 × ast_similarity + 0.3 × error_match
ast_similarity = matching_keywords / total_keywords
error_match = 1.0 if error keywords present, else 0.0
```

**Pattern Structure:**
```json
{
  "id": "fp-042",
  "ast_pattern": ["NoneType", "attribute_access", "validation"],
  "error_type": "AttributeError: NoneType has no attribute",
  "severity": "high",
  "occurrence_count": 5,
  "last_seen": "2026-08-15T10:30:00Z",
  "recommended_tests": ["null_input_test", "boundary_validation_test"]
}
```

**Why Immune System:**
- Pattern library = antibody repertoire
- Matching = antigen recognition
- Flagging = immune response
- 90-day expiry = memory cell lifespan

**Not Just Buzzword:** Real pattern matching with AST analysis. Prevents repeat failures through learned recognition.

---

## 6. Hebbian-GranularityAdapter (Correlation Learning)

**Biological Inspiration:** Hebbian learning - "Neurons that fire together, wire together"

**Problem Solved:** Determines if units are too granular (should merge) or appropriately separated based on test correlation.

**Algorithm:**
1. Compute Pearson correlation between test results across multiple runs
2. High positive correlation (>0.9): Units always pass/fail together → **merge**
3. High negative correlation (<-0.7): Units anti-correlated → **keep separate** (genuine complexity boundary)
4. Store recommendations for future decomposition decisions

**Correlation Formula:**
```
correlation(A, B) = covariance(A, B) / (std_dev(A) × std_dev(B))

where:
  A, B = test result sequences (1 = pass, 0 = fail)
  covariance = sum((A[i] - mean(A)) × (B[i] - mean(B))) / n
```

**Interpretation:**
- **corr > 0.9:** Units coupled, no benefit to separate testing → merge into one unit
- **-0.7 < corr < 0.9:** Appropriately separated → maintain granularity
- **corr < -0.7:** Anti-correlated (one succeeds when other fails) → definitely keep separate

**Persistence:**
- Stored in `.claude/skills/workstream-fdd/memory/correlation-matrix.json`
- Project-scoped
- No expiry (structural correlations remain stable)

**Why Hebbian:**
- "Units that test together, stay together" = Hebbian principle
- Correlation = co-activation
- Merge recommendation = synapse strengthening
- Separation = synapse pruning

**Not Just Buzzword:** Real statistical correlation analysis using Pearson coefficient. Data-driven granularity tuning.

---

## Algorithm Interaction Flow

```
Phase 1: Transcriptionist → AST + dependency graph
Phase 2: Genetic-StrategyExplorer → 5 strategies, ranked by fitness
Phase 3: Physarum-PathOptimizer → Multi-objective build order optimization
Phase 4: ImmuneSystem-PatternMemory → Flag high-risk units
Phase 5: Morphogenesis-StageBuilder → Staged building with checkpoints
Phase 6: (Testing)
Phase 9: AntColony-StrategyTracker + Hebbian-GranularityAdapter → Cross-run learning
```

**Key Insight:** Each algorithm solves a distinct problem that simple heuristics cannot:
- Physarum: Multi-objective optimization
- Genetic: Strategy exploration and fitness evaluation
- Immune System: Failure pattern recognition
- ACO: Adaptive strategy weighting
- Hebbian: Data-driven granularity tuning
- Morphogenesis: Staged progressive assembly

**Not Buzzwords:** Every algorithm has mathematical foundation, solves real problem, and is measurably better than naive alternatives.

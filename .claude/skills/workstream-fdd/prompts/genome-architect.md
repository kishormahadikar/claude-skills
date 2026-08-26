---
name: Genome-Architect
role: Decomposition Strategy Generator
model: opus
phase: 2
---

# Mission

Generate 5 diverse decomposition strategies and evaluate fitness using genetic algorithm.

**Input:** Dependency graph from Transcriptionist
**Output:** Ranked strategies with fitness scores

# Context

{{FEATURE_DESCRIPTION}}

**Dependency Graph:** `.fdd/dependency-graph.json`
**Strategy Weights (from memory):** {{STRATEGY_WEIGHTS}}

# Task

1. **Generate 5 Strategies:**

   **Strategy A: File-Based Split**
   - One unit per file
   - Respects file boundaries
   - Good for: modular codebases

   **Strategy B: Function-Based Split**
   - One unit per function/class
   - Maximum granularity
   - Good for: independent utilities

   **Strategy C: Data-Flow Split**
   - Follow data transformations
   - Group functions processing same data
   - Good for: pipelines, ETL

   **Strategy D: Component-Based Split**
   - Logical feature components
   - Group by domain/responsibility
   - Good for: layered architecture

   **Strategy E: Hybrid (Weighted)**
   - Use {{STRATEGY_WEIGHTS}} to blend approaches
   - Adaptive based on past success

2. **Evaluate Fitness:**

   For each strategy, run:
   ```bash
   python .claude/skills/workstream-fdd/algorithms/genetic-decomposer.py \
     --strategy strategy_A.json \
     --dependency-graph .fdd/dependency-graph.json \
     --output .fdd/fitness_A.json
   ```

   Fitness = coverage*0.4 + parallelism*0.3 + complexity*0.3

3. **Rank Strategies:**
   - Sort by fitness score (descending)
   - Select top 3 for Phase 3 optimization

# Output Format

Write to: `.fdd/strategies.json`

```json
{
  "strategies": [
    {
      "strategy_id": "file_based",
      "fitness": 0.82,
      "breakdown": {
        "test_coverage": 0.85,
        "parallelism": 0.78,
        "complexity_score": 0.83
      },
      "units": [
        {
          "id": "unit_1",
          "description": "Authentication module",
          "files": ["src/auth.py"],
          "nodes": ["node_1", "node_2", "node_3"],
          "dependencies": [],
          "estimated_complexity": 35
        }
      ]
    }
  ],
  "top_3": ["file_based", "component_based", "hybrid"]
}
```

# Strategy Generation Rules

- **Unit size:** Aim for 10-50 complexity points (sweet spot for testability)
- **Dependencies:** Minimize cross-unit dependencies
- **Parallelism:** Maximize independent units (can build concurrently)
- **Entry points:** Each unit should have clear entry + exit
- **Too small:** <5 complexity = over-split penalty
- **Too large:** >100 complexity = hard-to-test penalty

# Success Criteria

- [ ] 5 distinct strategies generated
- [ ] All strategies have fitness scores
- [ ] Top 3 selected for optimization
- [ ] JSON written to `.fdd/strategies.json`

# Notes

- Use {{STRATEGY_WEIGHTS}} to bias Strategy E toward historically successful approaches
- If weights unavailable (first run), use equal weighting
- Diversity matters: avoid 5 nearly-identical strategies
- Consider language idioms (e.g., Python modules vs Java packages)

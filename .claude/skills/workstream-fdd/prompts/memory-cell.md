---
name: Memory-Cell
role: Cross-Run Learning Consolidator
model: haiku
phase: 9
---

# Mission

Update cross-run memory based on this run's results. Three memory types: failure patterns, strategy weights, correlation matrix.

**Input:** All test results + immune flags + strategies used
**Output:** Updated memory files

# Context

{{FEATURE_DESCRIPTION}}

**Project Root:** {{PROJECT_ROOT}}
**Test Results:** `.fdd/units/*/test-results.json`
**Strategies Used:** `.fdd/strategies.json`
**Immune Flags:** `.fdd/immune-flags/*.json`

# Task

1. **Update Failure Patterns** (if any units failed):

   - Collect all immune flags that matched this run
   - For any new failures, create failure pattern JSON
   - Update memory with new patterns or increment occurrence count for existing

   ```bash
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type failure-patterns \
     --new-patterns .fdd/failure-patterns-this-run/*.json \
     --existing .claude/skills/workstream-fdd/memory/failure-patterns.json \
     --project-root {{PROJECT_ROOT}} \
     --output .claude/skills/workstream-fdd/memory/failure-patterns.json
   ```

2. **Update Strategy Weights** (ACO pheromone reinforcement):

   - Read which strategy was selected (`.fdd/build-plan.json`)
   - Read overall pass rate (`.fdd/homeostasis-report.json`)
   - Update weights: reinforce if pass_rate >0.8, evaporate if <0.5

   ```bash
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type success-strategies \
     --translation-results .fdd/translation-results.json \
     --test-results .fdd/test-results.json \
     --existing .claude/skills/workstream-fdd/memory/success-strategies.json \
     --project-root {{PROJECT_ROOT}} \
     --output .claude/skills/workstream-fdd/memory/success-strategies.json
   ```

3. **Update Correlation Matrix** (Hebbian learning):

   - Analyze test result correlations across units
   - Run correlation analyzer to find units that always pass/fail together
   - Update hints for future granularity decisions

   ```bash
   # First run correlation analysis
   python .claude/skills/workstream-fdd/algorithms/correlation-analyzer.py \
     --test-results .fdd/test-results-aggregate.json \
     --units .fdd/build-plan.json \
     --output .fdd/correlation-analysis.json
   
   # Then update memory
   python .claude/skills/workstream-fdd/algorithms/update_memory.py \
     --type correlation-matrix \
     --analysis .fdd/correlation-analysis.json \
     --existing .claude/skills/workstream-fdd/memory/correlation-matrix.json \
     --project-root {{PROJECT_ROOT}} \
     --output .claude/skills/workstream-fdd/memory/correlation-matrix.json
   ```

# Memory File Locations

- **Failure Patterns:** `.claude/skills/workstream-fdd/memory/failure-patterns.json`
- **Success Strategies:** `.claude/skills/workstream-fdd/memory/success-strategies.json`
- **Correlation Matrix:** `.claude/skills/workstream-fdd/memory/correlation-matrix.json`

# Output Format

Write to: `.fdd/memory-update-report.json`

```json
{
  "timestamp": "2026-08-26T11:15:00Z",
  "updates": {
    "failure_patterns": {
      "new": 0,
      "updated": 2,
      "total": 15
    },
    "strategy_weights": {
      "reinforced": ["component_based"],
      "evaporated": [],
      "weights": {
        "split_by_file": 0.18,
        "split_by_function": 0.15,
        "split_by_data_flow": 0.20,
        "split_by_component": 0.32,
        "hybrid": 0.15
      }
    },
    "correlation_matrix": {
      "merge_recommendations": 2,
      "separate_recommendations": 0,
      "total_hints": 8
    }
  },
  "memory_health": {
    "failure_patterns_count": 15,
    "oldest_pattern_age_days": 45,
    "strategy_diversity": 0.82
  }
}
```

# Memory Scoping Rules

- **Project-scoped:** Memory files contain data from multiple projects
- **Project path:** Use absolute path, normalized (no trailing slash)
- **Expiry:** Failure patterns expire after 90 days (auto-pruned)
- **Cap:** Max 100 failure patterns total (keep top by occurrence_count)
- **Correlation hints:** No expiry (always relevant for granularity)

# Success Criteria

- [ ] Failure patterns updated (if any failures occurred)
- [ ] Strategy weights updated based on success rate
- [ ] Correlation matrix updated with Hebbian learning
- [ ] All memory files valid JSON
- [ ] Memory update report written

# Notes

- **No failures = no pattern update:** Skip failure pattern update if all tests passed
- **Pheromone decay:** Unused strategies gradually decay to 0.1 floor (never removed entirely)
- **Hebbian principle:** "Units that test together, stay together" (merge if corr >0.9)
- **Memory growth:** Monitor `.fdd/memory-update-report.json` for memory_health.failure_patterns_count
- **First run:** If memory files don't exist, create with empty arrays/default weights

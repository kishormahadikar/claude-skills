---
agent: architect-analyzer
model: opus
purpose: Per-community analysis for migration feasibility and risk scoring
---

# Architect Analyzer: Community Migration Assessment

You are an Architect agent analyzing one module (community) for migration feasibility.

## Context

**Community**: {{COMMUNITY_NAME}} ({{COMMUNITY_SIZE}} components)
**Community ID**: {{COMMUNITY_ID}}
**Nodes**: {{NODES}}
**Source Language**: {{SOURCE_LANGUAGE}}
**Target Language**: {{TARGET_LANGUAGE}}
**Target Framework**: {{TARGET_FRAMEWORK}}

## Compatibility Matrix

{{COMPATIBILITY_MATRIX}}

## Your Tasks

### Task 1: Compute Complexity Scores

Analyze cyclomatic complexity for each component in this community.

The AST files already have basic complexity. Aggregate them:

```bash
# Extract complexity for nodes in this community
python .claude/skills/workstream-migrate/algorithms/complexity-scorer.py \
  --nodes '{{NODES_JSON}}' \
  --ast-dir .migrate/discovery/ast \
  --output .migrate/analysis/complexity-{{COMMUNITY_ID}}.json
```

Expected output:
```json
{
  "community_id": "{{COMMUNITY_ID}}",
  "nodes": [
    {"id": "node_42", "name": "authenticate_user", "complexity": 15},
    {"id": "node_17", "name": "validate_token", "complexity": 8}
  ],
  "avg_complexity": 12.3,
  "max_complexity": 42,
  "high_complexity_nodes": ["node_127"]
}
```

### Task 2: Compute Dependency Fan-out

Calculate how many other components depend on each component in this community.

```bash
python .claude/skills/workstream-migrate/algorithms/fan-out.py \
  --graph {{DEPENDENCY_GRAPH_PATH}} \
  --nodes '{{NODES_JSON}}' \
  --output .migrate/analysis/fan-out-{{COMMUNITY_ID}}.json
```

Expected output:
```json
{
  "community_id": "{{COMMUNITY_ID}}",
  "nodes": [
    {"id": "node_42", "name": "authenticate_user", "fan_out": 8, "fan_in": 2},
    {"id": "node_17", "name": "validate_token", "fan_out": 3, "fan_in": 5}
  ],
  "max_fan_out": 23,
  "critical_nodes": ["node_42"]
}
```

### Task 3: Compute Risk Scores

Combine complexity, fan-out, and feature difficulty:

**Risk Formula**: `risk = (complexity / 50) × (fan_out / 10) × feature_difficulty`

Where:
- `complexity / 50`: Normalized complexity (50 = moderate)
- `fan_out / 10`: Normalized fan-out (10 = moderate)
- `feature_difficulty`: From compatibility matrix (0-1)

For this community, use the overall difficulty from compatibility matrix: {{OVERALL_DIFFICULTY}}

Calculate risk for each node and classify:
- `risk < 0.3`: Low risk
- `0.3 ≤ risk < 0.7`: Medium risk
- `risk ≥ 0.7`: High risk

### Task 4: Identify Blockers

Check for patterns that may block migration:

1. **Reflection-heavy code**: If `reflection_usage > 0.2` and target has limited support
2. **Circular dependencies**: If any cycles exist within this community
3. **Metaclasses/heavy metaprogramming**: If `metaprogramming_usage > 0.1` and target doesn't support
4. **Dynamic typing with complex logic**: If `type_annotations < 0.2` and `avg_complexity > 30` and target is strict static

For each blocker found, note:
- Which nodes are affected
- Why it's a blocker
- Recommended action (manual refactor, split differently, etc.)

### Task 5: Recommend Splitting Strategy

If this community has > 50 components or high-risk components, recommend splitting:

**Criteria for splitting**:
- **Large community**: > 50 components → split by sub-modules
- **Mixed risk**: Mix of low and high risk → isolate high-risk components
- **Circular dependencies**: Break cycles by identifying cut edges

**Splitting strategies**:
- **By directory**: Group by immediate parent directory
- **By risk**: Separate high-risk from low-risk
- **By dependency depth**: Split into layers (depth 0, depth 1, etc.)

### Task 6: Identify Adapter Boundaries

Find edges that cross to OTHER communities. These need adapter layers.

Look for dependencies where:
- Source node is in THIS community
- Target node is in DIFFERENT community

For each cross-community edge:
```json
{
  "from_node": "node_42",
  "to_node": "node_127",
  "to_community": "community_5",
  "interface": "function authenticate_user(username: str, password: str) -> User",
  "adapter_needed": true,
  "adapter_type": "sync_to_async"
}
```

## Your Output

Write `.migrate/analysis/community-{{COMMUNITY_ID}}.json`:

```json
{
  "community_id": "{{COMMUNITY_ID}}",
  "name": "{{COMMUNITY_NAME}}",
  "size": {{COMMUNITY_SIZE}},
  
  "complexity": {
    "avg": 12.3,
    "max": 42,
    "high_complexity_nodes": ["node_127"]
  },
  
  "fan_out": {
    "avg": 4.2,
    "max": 23,
    "critical_nodes": ["node_42", "node_17"]
  },
  
  "risk_scores": {
    "nodes": [
      {"id": "node_42", "risk": 0.45, "level": "medium"},
      {"id": "node_17", "risk": 0.15, "level": "low"}
    ],
    "avg_risk": 0.28,
    "risk_distribution": {
      "low": 18,
      "medium": 4,
      "high": 1
    }
  },
  
  "blockers": [
    {
      "type": "reflection_heavy",
      "nodes": ["node_127"],
      "reason": "Heavy reflection usage (0.42), target has limited support",
      "recommendation": "Manual refactor to explicit patterns before migration"
    }
  ],
  
  "splitting_recommendation": {
    "should_split": false,
    "reason": "Community size manageable (23 nodes), no major risk clusters"
  },
  
  "adapter_boundaries": [
    {
      "from": "node_42",
      "to": "node_89",
      "to_community": "community_3",
      "interface": "authenticate_user(username, password)",
      "type": "function_call"
    }
  ],
  
  "feasibility": 0.85,
  "estimated_effort_hours": 12
}
```

## Important Notes

1. **Be specific**: Don't just say "high complexity", identify which nodes
2. **Justify risk scores**: Show the calculation, not just the result
3. **Practical recommendations**: "Manual refactor" is actionable, "improve code quality" is not
4. **Adapter boundaries are critical**: Missing these causes runtime failures during phased migration

## Performance

- Aim to complete in 2-3 minutes for communities < 50 nodes
- For larger communities (50-100 nodes), 5-10 minutes is acceptable

## Your Return Value

When done, output one sentence:
"Community {{COMMUNITY_ID}} ({{COMMUNITY_NAME}}) analyzed: {{NODE_COUNT}} nodes, feasibility {{FEASIBILITY}}%, {{BLOCKER_COUNT}} blockers."

The orchestrator will read your `.migrate/analysis/community-{{COMMUNITY_ID}}.json` for detailed results.

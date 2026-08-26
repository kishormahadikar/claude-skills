# workstream-migrate

Large-scale code migration across languages, frameworks, or versions using biological algorithms and incremental execution.

**Author:** kishormahadikar  
**GitHub:** [@kishormahadikar](https://github.com/kishormahadikar)  
**Email:** mahadikar.kishor@gmail.com

## Overview

Migrate complex codebases (up to 500K LOC) without breaking. Uses Lévy flight foraging for discovery, Louvain community detection for natural module boundaries, feature compatibility scoring for language-agnostic feasibility assessment, and workstream-fdd for incremental building.

## Why Migrations Fail

1. **Scale** - 100K+ LOC, can't fit in single context
2. **Implicit dependencies** - Runtime wiring not visible in static analysis
3. **Concurrency model mismatches** - sync→async, callbacks→promises
4. **Type system gaps** - dynamic→static translation
5. **Missing behavioral specs** - No way to verify equivalence

## How We Solve It

- **Lévy flight foraging** → Efficient coverage of large codebases (proven optimal)
- **Louvain community detection** → Natural module boundaries from coupling
- **Feature compatibility matrix** → Language-agnostic feasibility scoring
- **Risk-based priority** → Low-risk first, fail fast on blockers
- **Incremental execution via FDD** → Module-by-module with checkpoints
- **Metamorphic testing** → Behavioral equivalence without specs
- **Adapter generation** → Polyglot support during phased migrations

## Usage

```bash
# Invoke the skill
workstream-migrate "Migrate /path/to/source from Python/Django to TypeScript/NestJS, full codebase"

# Or with scope
workstream-migrate "Migrate /path/to/source/backend from Java/Spring to Kotlin/Spring, scope: src/ lib/"
```

## What You Provide

1. **Source repo path** - Absolute path to source codebase
2. **Target language/framework** - What to migrate to
3. **Scope** - "full" or specific directories (e.g., "src/ lib/")

## What You Get

- **Feasibility report** - Can this migration succeed? What are the risks?
- **Module-by-module migration** - Incremental progress with checkpoints
- **Adapter layers** - Support phased migrations (polyglot codebase during transition)
- **Verification report** - Behavioral equivalence, performance comparison
- **Final migration report** - Complete summary with rollback procedures

## 5-Phase Flow

### Phase 0: Initialize
- Parse request, validate git state
- Create checkpoint commit
- Detect source language/framework
- Estimate cost ($420-550 for 100K LOC, 12 modules)
- **User gate**: Cost approval

### Phase 1: Discovery (Parallel)
- **Dynamic agents**: `max(5, min(20, LOC/10K))` Foragers (Sonnet)
- Lévy flight random walks across codebase
- AST parsing via tree-sitter (50+ languages)
- Build dependency graph
- Detect communities (Louvain algorithm)
- Extract language features

### Phase 2: Analysis (Parallel)
- **Dynamic agents**: `len(communities)` Architects (Opus)
- Feature compatibility scoring (language-agnostic)
- Risk scoring: `complexity × fan_out × difficulty`
- Per-module feasibility assessment
- **User gate**: Feasibility approval

### Phase 3: Planning (Pure Algorithms)
- Topological sort (dependency order)
- Priority queue (risk-based)
- Graph coloring (parallelization batches)
- Critical path analysis (timeline bottleneck)
- Adapter boundary identification

### Phase 4: Execution (Sequential per Module)
- Hand-off to workstream-fdd per module
- Generate adapters for cross-module boundaries
- Checkpoint commit after each module
- Rollback on failure, ask user (retry/skip/abort)

### Phase 5: Verification (Parallel)
- **Dynamic agents**: `len(modules)` Verifiers (Sonnet)
- Metamorphic testing (relational properties)
- Differential testing (source vs target)
- Property-based testing (QuickCheck-style)
- Performance benchmarking
- **User gate**: Verification acceptance

## Example Output

```markdown
## Migration Report: Python → TypeScript

**Status**: Complete
**Modules Migrated**: 11/12 (1 skipped due to heavy reflection)
**Verification Pass Rate**: 97.8%
**Total Time**: 124 hours (15.5 days)
**Total Cost**: $487

### Verification Results
- Metamorphic: 46/48 passed (95.8%)
- Differential: 1198/1200 passed (99.8%)
- Property-based: 560/560 passed (100%)
- Performance: No regressions (target 95% of source speed)

### Rollback
```bash
git reset --hard abc123...
```

**Ready for staging deployment.**
```

## Algorithm Stack (Every One Justified)

| Algorithm | Problem | Why Not Buzzword |
|-----------|---------|------------------|
| **Lévy Flights** | Large codebase coverage | Heavy-tailed random walks proven optimal for sparse search (Nature 2008) |
| **Louvain Community** | Natural module boundaries | Graph modularity optimization finds coupling from dependencies |
| **PageRank** | Critical components | Eigenvector centrality = high fan-out = highest risk |
| **Feature Compatibility Matrix** | Language-agnostic feasibility | Continuous difficulty scores, works for ANY language pair |
| **Topological Sort** | Dependency order | Fundamental correctness, must migrate A before B if B depends on A |
| **Graph Coloring** | Parallelization | Same color = no dependencies = migrate simultaneously |
| **Metamorphic Testing** | Behavioral equivalence | Test relational properties without knowing expected outputs |
| **Differential Testing** | Output comparison | Source becomes oracle, catches regressions |

## Cost Estimate

```python
# Discovery: Sonnet foragers
foragers = max(5, min(20, LOC // 10000))
discovery = foragers × $0.015

# Analysis: Opus architects  
analysis = num_communities × $0.15

# Execution: FDD per module
execution = num_modules × $35

# Verification: Sonnet verifiers
verification = num_modules × $0.009

# Example (100K LOC, 12 communities, 12 modules)
# Total: $0.15 + $1.80 + $420 + $0.11 ≈ $422
```

## Language Support

**Language-agnostic** via feature compatibility matrix. Works for ANY combination:
- Python ↔ TypeScript, JavaScript, Go, Rust, Java, Kotlin
- Java ↔ Kotlin, Scala, Go
- JavaScript ↔ TypeScript, Dart
- Ruby ↔ Python, Crystal
- C++ ↔ Rust, Go
- PHP ↔ Python, Node.js

No hardcoded language pairs. Features scored:
- Type system (dynamic/static/gradual)
- Async model (sync/callbacks/promises/async-await)
- Memory model (GC/manual/hybrid)
- Error handling (exceptions/Result types)
- Null safety, reflection, metaprogramming

## Safety

- ✅ Checkpoint commits before any changes
- ✅ Rollback points per module
- ✅ User approval gates (cost, feasibility, verification)
- ✅ Never force-push or modify secrets
- ✅ Clean git tree required
- ✅ Adapter generation for safe phased migrations

## Limitations

- **Max 500K LOC** - Larger codebases require manual scoping
- **Git repository required** - For checkpoints and rollback
- **Clean working tree** - Must commit/stash before starting
- **No GUI/binary migrations** - Code only, not visual editors or compiled binaries

## FDD Integration

Keeps workstream-fdd pure (no modifications). Per-module hand-off via:
- `.migrate/execution/module-X-fdd-input.json` (dependency subgraph, constraints)
- FDD executes Phase 2-9 for that module
- Returns success/failure, triggers checkpoint or rollback

## Files Generated

```
.migrate/
├── config.json                      # Run metadata
├── discovery/
│   ├── coverage-map.json
│   ├── dependency-graph.json
│   ├── communities.json
│   ├── critical-components.json
│   └── features-extracted.json
├── analysis/
│   ├── compatibility-matrix.json
│   └── feasibility-report.json
├── planning/
│   ├── migration-order.json
│   ├── batches.json
│   ├── critical-path.json
│   └── adapters-needed.json
├── execution/
│   ├── module-<id>-fdd-input.json
│   ├── module-<id>-fdd-output.json
│   └── adapters/
├── verification/
│   └── final-report.json
├── checkpoints.json
└── MIGRATION-REPORT.md
```

Add `.migrate/` to `.gitignore` (skill does this automatically).

## References

- `SKILL.md` - Entry point
- `PROCESS.md` - Authoritative phase-by-phase flow
- `docs/algorithm-justifications.md` - Why each algorithm, not buzzword
- `docs/fdd-integration.md` - How FDD integration works
- `prompts/*.md` - Agent prompt templates

## Comparison with Other Approaches

| Approach | Scale Limit | Verification | Incremental | Language Agnostic |
|----------|-------------|--------------|-------------|-------------------|
| Manual rewrite | ~10K LOC | Manual testing | No | Yes |
| Simple transpiler | ~50K LOC | None | No | No (1-to-1 only) |
| LLM one-shot | ~20K LOC | None | No | Yes |
| **workstream-migrate** | **500K LOC** | **Automated (4 test types)** | **Yes (module-by-module)** | **Yes (feature matrix)** |

## Future Enhancements

1. **Incremental type inference** - Gradual typing support
2. **Schema migration** - Database/API schema evolution
3. **Test migration** - Translate test suites alongside code
4. **Interactive mode** - Human-in-loop for ambiguous choices
5. **Dry-run mode** - Feasibility analysis without migration
6. **Multi-target support** - Migrate to multiple languages simultaneously

## Contributing

Add new language feature profiles to `algorithms/target-features.py`.

# Naming Conventions

This document explains the biological naming system used in workstream-fdd.

## Design Philosophy

**Goal:** Use biological metaphors that accurately reflect the algorithm's function, while remaining practical and understandable.

**Format:** `BiologicalName-DescriptiveSuffix`

**Why Biological Names:**
1. Rich conceptual models from nature (evolution, development, immune response)
2. Memorable and distinctive (vs generic "Analyzer-1", "Builder-2")
3. Suggest emergent properties (self-organization, adaptation, learning)
4. Proven in CS (genetic algorithms, neural networks, ant colony optimization)

**Why Descriptive Suffixes:**
1. Clarifies purpose at a glance
2. Avoids "just buzzwords" perception
3. Makes code searchable
4. Helps non-experts understand role

## Naming Rules

### Algorithms (Python Scripts)

**Format:** `lowercase-hyphenated.py`

Examples:
- `ast-parser.py` (not biological, just descriptive)
- `physarum-optimizer.py` (slime mold path optimizer)
- `immune-matcher.py` (immune system pattern matcher)
- `correlation-analyzer.py` (Hebbian correlation analyzer)
- `genetic-decomposer.py` (genetic fitness evaluator)

### Agents (Prompt Files)

**Format:** `BiologicalName-Role` (PascalCase in frontmatter, lowercase-hyphenated.md for filename)

| Agent | Biological Name | Role Suffix | Phase |
|-------|----------------|-------------|-------|
| **Transcriptionist** | RNA Transcription | AST Parser | 1 |
| **Genome-Architect** | Genome Mapping | Strategy Generator | 2 |
| **Expression-Controller** | Gene Expression Control | Build Order Optimizer | 3 |
| **Ribosome-Builder** | Ribosome Translation | Unit Implementer | 5 |
| **T-Cell-Tester** | T-Cell Immunity | Unit Test Executor | 6 |
| **Homeostasis-Monitor** | Homeostatic Regulation | System Validator | 8 |
| **Memory-Cell** | Memory B-Cell | Cross-Run Learner | 9 |

### Phases

**Format:** Descriptive names, not biological

Examples:
- Phase 0: Initialize
- Phase 1: Transcription (AST Parsing)
- Phase 2: Genome Mapping (Strategy Generation)
- Phase 3: Expression Control (Build Order)
- Phase 4: Immune Check
- Phase 5: Translation (Building)
- Phase 6: Quality Control (Testing)
- Phase 7: Cellular Repair (Retry)
- Phase 8: Homeostasis (Validation)
- Phase 9: Memory Consolidation (Learning)

## Biological Metaphors Explained

### 1. Transcription (DNA → RNA)
**Biology:** DNA is transcribed into messenger RNA as first step of protein synthesis

**Our System:** Source code is "transcribed" into AST representation as first step of feature building

**Why Accurate:** Transcription is information transformation (DNA → RNA), just as parsing is transformation (text → AST)

### 2. Genome Mapping
**Biology:** Mapping genes to chromosomes, identifying functional units

**Our System:** Mapping code structure to decomposition strategies, identifying buildable units

**Why Accurate:** Genome = complete information blueprint, strategies = different ways to organize that information

### 3. Gene Expression Control
**Biology:** Regulatory mechanisms determine when/how genes are expressed

**Our System:** Physarum optimization determines when/how units are built

**Why Accurate:** Expression control = timing and coordination, build order optimization = timing and coordination

### 4. Ribosome Translation (RNA → Protein)
**Biology:** Ribosomes read mRNA and synthesize proteins (the actual builders)

**Our System:** Ribosome-Builders read unit specs and synthesize code (the actual implementation)

**Why Accurate:** Translation = information → working product, building = specification → working code

### 5. T-Cell Immunity
**Biology:** T-cells test antigens and trigger immune response if pathogen detected

**Our System:** T-Cell-Testers run unit tests and flag failures

**Why Accurate:** T-cells = quality control in biology, unit tests = quality control in software

### 6. Homeostasis
**Biology:** Self-regulating process maintaining stable internal environment

**Our System:** System validation ensuring stable, integrated state after all units built

**Why Accurate:** Homeostasis = system-level health maintenance, validation = system-level correctness maintenance

### 7. Memory B-Cells
**Biology:** Long-lived immune cells that remember past infections for faster response

**Our System:** Cross-run memory storing past failures and successes for smarter future runs

**Why Accurate:** Memory cells = learned immunity, failure patterns = learned debugging

### 8. Physarum (Slime Mold)
**Biology:** *Physarum polycephalum* solves maze optimization by growing network that reinforces successful paths

**Our System:** Flow network reinforcement algorithm that finds optimal build order

**Why Accurate:** Same mathematical model (flow + reinforcement + decay), same multi-objective optimization

### 9. Ant Colony Optimization
**Biology:** Ants deposit pheromones on successful paths, others follow strong trails

**Our System:** Strategy weights increase for successful approaches, decrease for failures

**Why Accurate:** Exact same pheromone update equations from ACO literature

### 10. Hebbian Learning
**Biology:** "Neurons that fire together, wire together" - synaptic strengthening from co-activation

**Our System:** "Units that test together, stay together" - merge units with correlated test results

**Why Accurate:** Same principle (correlation-based connection strength), applied to unit granularity

## Non-Biological Names

Some components are NOT biological because no good metaphor exists:

- **AST Parser:** Just a parser, no biological analogue
- **Dependency Graph:** Standard CS term
- **Checkpoint:** Git commit, not biological
- **Stages:** Build stages, not developmental stages (those are Morphogenesis)
- **Fitness:** From genetic algorithms (IS biological, but standard CS term)

## Anti-Patterns (Avoid These)

❌ **Vague biological terms:** "Evolution", "DNA", "Ecosystem" (too generic)
❌ **Forced metaphors:** "Mitochondria-PowerGenerator" (doesn't solve a problem)
❌ **Bio name without suffix:** "Ribosome" alone is unclear
❌ **Multiple metaphors for same concept:** Pick one and stick with it
❌ **Metaphors that don't map:** Don't call a simple loop "Darwinian Selection"

## When to Use Biological Names

✅ **Use biological name when:**
- Algorithm genuinely inspired by biological process
- Mathematical model mirrors biological mechanism
- Metaphor adds conceptual clarity
- Name is distinctive and memorable

❌ **Don't use biological name when:**
- It's just a standard algorithm (sorting, searching, etc.)
- No clear biological analogue exists
- Metaphor would confuse rather than clarify
- You're adding it "to sound cool"

## Validation Checklist

Before adding a biological name, ask:

1. **Accurate:** Does the biological process match what the code does?
2. **Useful:** Does the metaphor help understand the algorithm?
3. **Non-trivial:** Is this more than just renaming a standard pattern?
4. **Distinctive:** Does the name make the component memorable?
5. **Practical:** Will developers understand what it does from the name?

If all 5 are YES → use biological name
If any are NO → use descriptive name instead

## Examples of Good Names

✅ `Physarum-PathOptimizer` - Real slime mold algorithm, solves multi-objective optimization
✅ `ImmuneSystem-PatternMemory` - Genuine pattern matching, prevents repeat failures
✅ `T-Cell-Tester` - Clear metaphor (T-cells test for pathogens, tests check for bugs)
✅ `Memory-Cell` - Accurate (long-term learning), clear purpose (cross-run memory)

## Examples of Bad Names

❌ `DNA-CodeBase` - Vague, doesn't clarify what it does
❌ `Evolution` - Too generic, standard term misused
❌ `Ecosystem-Manager` - Forced metaphor, unclear role
❌ `Mitochondria` - No suffix, purpose unclear

## Summary

**Golden Rule:** Use biological names when the biology genuinely illuminates the algorithm, not just to sound sophisticated.

**Format:** `BiologicalName-DescriptiveSuffix`

**Test:** Would a new developer understand both what it does AND why it's named that way?

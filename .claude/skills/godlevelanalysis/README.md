# godlevelanalysis

Deep, multi-round, swarm-based bug analysis for any codebase. **v2 dynamic allocator is the only mode** — complexity scoring + budget-aware allocation decides model and agent count per layer. No feature flags. Haiku refinement for ambiguity-band layers is mandatory.

**Author:** kishormahadikar  
**GitHub:** [@kishormahadikar](https://github.com/kishormahadikar)  
**Email:** mahadikar.kishor@gmail.com

## What it does

1. Scans repo structure and splits into analysis layers (by directory / LOC / role).
2. Scores each layer for complexity across 6 weighted signals. Haiku agents refine layers in the ambiguity band (55–70).
3. Budget allocator assigns model (Opus or Sonnet) and agent count to each layer within your tier's cap.
4. Shows you a full allocation plan and waits for confirmation before dispatching any expensive agents.
5. Dispatches parallel analyzers across all layers. Each agent lazy-loads files via tools — no file-content injection.
6. Merges + dedupes findings. Each bug classified `critical` / `high` / `medium` / `low`.
7. Revisits each finding with a fresh unbiased classifier — decides `real_bug` / `architectural_choice` / `needs_big_change`.
8. Auto-fixes `real_bug` findings with parallel Sonnet workers. Each fix independently reviewed.
9. Architectural bugs (≥3 files, schema change, topology change) deferred to **PENDING APPROVAL** — never auto-fixed.
10. Clears context, runs Round 2 with fresh agents that have NO memory of Round 1. Catches bugs unlocked by Round-1 fixes.
11. (god tier) Adversarial red-team pass generates synthetic edge inputs and files breakage.
12. Sweeps for dead code / sludge. Cross-checks for stub markers + dynamic refs. Lists for user approval — never auto-deletes.
13. Runs your test suite. Reports failures but does NOT auto-revert.
14. Haiku writes a master report to `docs/bugFixes/YYYY-MM-DD-godlevel-<tier>-<run-id>.md`.

## Key innovations in v2

**Dynamic per-layer complexity scoring + budget-aware allocation.** Fixed agent counts are gone. Each layer is scored independently and gets model/count that fits within the tier's budget cap. Critical layers get Opus; trivial layers get Sonnet. Budget is spent where it matters.

**Haiku refinement is mandatory for ambiguity-band layers.** Layers scoring 55–70 (the "could go either way" band) are always submitted to Haiku agents for ±10 adjustment before the allocator runs. This prevents model over-spend on falsely flagged layers and under-spend on genuinely tricky ones.

**Lazy-load analyzer prompts via tools.** Analyzer agents receive the file list and directory tree — they read files with `Read`/`Grep`/`Glob` tools on demand. No bulk file-content injection means far smaller prompts and better tool-use recall per agent (~30K tool-output tokens healthy budget per agent).

**Dependency-graph clustering for layer splits.** When a layer exceeds the size threshold (>100 files or >5K LOC), the allocator calls `cluster_layer_files.py` which groups files by import dependency graph rather than alphabetical slicing. Agents assigned to a cluster see a cohesive unit, not a random half of the codebase.

## Invocation

```
/godlevelanalysis [--tier=<nano|light|standard|deep|god|custom>] \
                  [--budget=<usd>] \
                  [--scope=<path>] \
                  [--force-model=<layer:model>] \
                  [--exclude-layer=<name>] \
                  [--dry-run]
```

Trigger phrases also work: `"god level analysis"`, `"godlevel scan"`, `"deep bug hunt"`, `"extreme bug sweep"`.

If `--tier=` is missing, skill prompts interactively with cost/wall-time estimates per tier.

**Custom tier additional flags:**
```
                  [--custom-quality-floor=<sonnet_only|sonnet_preferred|mixed|opus_preferred|opus_only>] \
                  [--custom-rounds=<n>] \
                  [--custom-revisit=<batched_sonnet|sonnet_per_bug|opus_per_bug>] \
                  [--custom-cross-cutting=<true|false>]
```

## Tier presets

Agent counts are NOT fixed per tier — they are decided by the allocator based on complexity scoring. These presets define budget cap, quality floor, rounds, revisit mode, and cross-cutting axis coverage.

| Tier | Budget cap | Quality floor | Rounds | Revisit | Cross-cutting |
|---|---|---|---|---|---|
| nano | $5 | sonnet_only | 1 | batched_sonnet | no |
| light | $10 | sonnet_preferred | 1 | batched_sonnet | no |
| standard | $20 | mixed | 1 | batched_sonnet | no |
| deep | $40 | opus_preferred | 2 | sonnet_per_bug | no |
| god | $100 | opus_only | 2 + adversarial | opus_per_bug | yes (3 axes) |
| custom | user | user | user | user | user |

**Quality floor** controls the minimum model assigned to any layer. `sonnet_only` means even critical layers get Sonnet. `opus_only` means every layer gets Opus. `mixed`/`_preferred` variants let the allocator choose based on complexity score — Opus for complex/critical, Sonnet for trivial/standard.

## Complexity scoring rubric

Each layer is scored 0–100 before model assignment. Higher score = more complex = more likely to get Opus and more agents.

| Signal | Weight | What is measured |
|---|---|---|
| LOC | 15% | Raw line count of the layer |
| Cyclomatic proxy | 25% | Density of `if` / `try` / `for` / `while` branches |
| Async / concurrency | 15% | `async`, `await`, `Thread`, `Promise`, `channel` keywords |
| External I/O | 15% | `requests`, `fetch`, `sql`, `db`, `redis`, `s3` call-sites |
| Security surface | 20% | `eval`, `exec`, `auth`, `token`, `password`, `secret`, `sign` |
| Orchestration | 10% | `state`, `graph`, `router`, `dispatch`, `workflow` patterns |

**Role-hint multipliers** applied after weighted sum:

| Role hint | Multiplier |
|---|---|
| tests | × 0.4 |
| generated | × 0.3 |
| config | × 0.5 |
| core | × 1.0 (no adjustment) |

**Bands:**

| Score range | Band | Allocator behavior |
|---|---|---|
| 0–30 | trivial | 1 Sonnet agent, batched revisit |
| 30–60 | standard | 1–2 Sonnet or mixed agents |
| 60–85 | complex | 1–2 Opus agents |
| 85–100 | critical | 2+ Opus agents |

**Ambiguity band 55–70 triggers mandatory Haiku refinement.** Haiku reads the layer's top-5 largest files (first 30 lines each) and returns `{"adjustment": <int>, "reason": "<str>"}`. Adjustment clamped to ±10. This moves borderline layers firmly into the right band before the allocator runs.

## Override flags

These flags override allocator decisions without changing the tier preset:

| Flag | Example | Effect |
|---|---|---|
| `--budget=<usd>` | `--budget=30` | Override the tier's budget cap for this run |
| `--force-model=<layer:model>` | `--force-model=backend/nodes:opus` | Force a specific model for one layer, ignoring complexity score |
| `--exclude-layer=<name>` | `--exclude-layer=tests` | Drop a layer entirely from allocation and analysis |
| `--scope=<path>` | `--scope=backend/nodes/` | Restrict prescan and allocation to a subtree |

Multiple `--force-model` and `--exclude-layer` flags may be given. `--force-model` accepts model names `opus`, `sonnet`, or `haiku`.

## Example allocation plan

This is what the Phase 0.8 confirmation gate shows before any agents are dispatched:

```
=== GODLEVEL ALLOCATION PLAN ===
Tier: standard   Budget cap: $20.00   Rounds: 1

Layer                       Score  Band      Model   Agents  Est. cost
backend/nodes/              78     complex   opus    2       $4.20
backend/workflow/           65*    complex   opus    1       $2.10   * Haiku-refined (+8, "dense async state routing")
backend/services/           58*    standard  sonnet  1       $0.60   * Haiku-refined (-4, "mostly thin LLM wrappers")
backend/api/                42     standard  sonnet  1       $0.55
backend/tests/              22     trivial   sonnet  1       $0.30
frontend/src/               37     standard  sonnet  1       $0.55

Revisit:    1 × batched Sonnet       est. $0.50
Fixers:     Sonnet (up to 20 bugs)   est. $1.80  (reserved from budget)
Report:     Haiku                    est. $0.10
                                     ─────────────
Total estimated:                     $10.70
Budget cap:                          $20.00

Proceed? [y / n / edit / details <layer>]:
```

Items marked `*` had Haiku refinement applied. `details backend/workflow/` shows per-signal breakdown and Haiku's reasoning.

## Quick-start example

```
$ /godlevelanalysis --tier=standard --scope=backend/nodes/
...
Checkpoint committed: fb6318b
Phase 0.8: confirm allocation (3 layers, est. $4.20)? y
Phase 1:  round1-analysis (3 analyzers dispatched in parallel)
Phase 2:  round1-revisit (14 bugs, batched Sonnet)
Phase 3:  round1-fix (10 real_bug, 2 architectural, 2 false_positive)
Phase 3:  round1-review (10 fixes: 9 passed, 1 reverted)
Phase 9:  sludge (3 candidates)
Phase 10: tests — 595 passed, 0 failed
Phase 11: report written
→ docs/bugFixes/2026-04-19-godlevel-standard-godlevel-2026-04-19T14-30.md
PENDING APPROVAL: 2 architectural bugs + 3 sludge candidates
```

## Rollback

Every run begins with a checkpoint commit. To undo everything:

```bash
git reset --hard <checkpoint_sha>
```

The SHA is printed at run start and captured in the report metadata.

## Approving PENDING items

After the report is written:

- `approve: bug_12, bug_15` — apply fixes for these architectural bugs
- `reject: bug_7` — dismiss
- `delete-sludge: sludge_3, sludge_5` — delete these sludge symbols
- `keep: all` — keep all sludge
- `done` — finalize run without further action

## Phases reference

See `PROCESS.md` for the full authoritative phase spec. Brief summary:

| Phase | Name | What happens |
|---|---|---|
| 0 | Pre-flight | Parse args, verify clean git tree, no secrets staged, disk free, init checkpoint |
| 0.5 | Structural pre-scan | Detect layers from directory tree + LOC; flag large dirs as split candidates |
| 0.6 | Complexity scoring + Haiku refinement | Heuristic 6-signal score; mandatory Haiku dispatch for 55–70 band; final `layer_scores.json` |
| 0.7 | Budget allocation | Allocator assigns model + agent count per layer within tier cap; validates plan |
| 0.8 | Confirmation gate | Render allocation plan; wait for explicit `y` — never auto-proceeds |
| 1 | Round 1 analysis | Dispatch all layer analyzers + cross-cutting (god) in parallel; lazy-load files |
| 2 | Round 1 revisit | Classify each finding: real_bug / architectural_choice / needs_big_change |
| 3 | Round 1 fix + review | Sonnet fixers (file-serialized batches); Sonnet reviewers; failed → PENDING_APPROVAL |
| 4–7 | Round 2 (if rounds ≥ 2) | Context-clear; repeat analysis/revisit/fix with fresh agents; cross-check against Round 1 |
| 8 | Adversarial (god only) | Opus red-team generates synthetic edge inputs; findings through revisit/fix flow |
| 9 | Sludge detection | Sonnet sludge agent; validate dynamic refs; report candidates — no auto-delete |
| 10 | Test run | Run detected test command; report pass/fail; never auto-revert on failure |
| 11 | Report | Haiku writes master markdown report to `docs/bugFixes/` |
| 12 | Awaiting approval | User approves/rejects PENDING bugs + sludge; skill applies on approval; `done` closes run |

## Troubleshooting

**"Allocator says budget too small (exit 4)"**
The tier's budget cap cannot cover the minimum coverage floor for your repo size. Options:
- Switch to `nano` or `light` tier for a cheaper run.
- Add `--budget=<higher>` to override the cap (e.g., `--budget=25` on standard tier).
- Add `--scope=<path>` to restrict analysis to a subtree.

**"Allocation picks wrong model for a layer"**
The heuristic scorer or Haiku refinement landed on the wrong band for a layer you know well. Use `--force-model=<layer:model>` to override:
```
/godlevelanalysis --tier=standard --force-model=backend/services:opus
```

**"Too many layers / want to skip tests"**
Use `--exclude-layer=<name>` to drop a layer from allocation entirely. The layer name matches the path prefix shown in the allocation plan:
```
/godlevelanalysis --tier=deep --exclude-layer=backend/tests
```

**"Checkpoint exists — resume or fresh?"**
If you want a clean run, pick `fresh`. Skill deletes `.godlevel/` and restarts from Phase 0.

**"Cost cap reached mid-run"**
Skill pauses at 85% of budget cap and asks to raise or abort. Add `--budget=<higher>` and continue, or abort and run a narrower `--scope=`.

**Fixes reverted — reviewer rejected them.** See the PENDING APPROVAL section of the report for the reviewer's reason. You may `approve:` the bug to request a revised fix with blast-radius context included.

**Test suite failures post-fix.** Skill does NOT auto-revert. Either accept the regression, fix the test, or `git reset --hard <checkpoint_sha>` and try a narrower scope.

## Hard gates (safety)

- Never force-push to any branch.
- Never run `git reset --hard` on user branches — rollback is always user-initiated.
- Never delete sludge candidates without explicit `delete-sludge:` approval.
- Never modify `.env*`, `*.pem`, `*.key`, or secrets-pattern files.
- Never touch files outside `--scope=` if one was passed.
- Respect repo-local rules (e.g. a `CLAUDE.md` stating "never force commit to github").
- Checkpoint commit must exist + SHA recorded before any agent dispatch.
- Phase 0.8 allocation gate is mandatory — never auto-proceed.
- Haiku refinement for ambiguity-band layers (55–70) is always executed — never skipped.

## Files the skill touches

- **Creates** in your repo:
  - `.godlevel/` (state, logs, findings — gitignored automatically)
  - `docs/bugFixes/<date>-godlevel-<tier>-<run-id>.md`
  - Appends `.godlevel/` entry to your `.gitignore` if absent.
- **Never modifies:** `.env*`, `*.pem`, `*.key`, files matching secrets patterns.
- **Modifies during fixes:** only source files the fix applier determined necessary — with per-fix file-level serialization so no two concurrent workers touch the same file.

## Running smoke tests

```bash
~/.claude/skills/godlevelanalysis/tests/run_all.sh
```

All smoke tests should print `PASS`. These validate the skill's scripts — not live agent behavior.

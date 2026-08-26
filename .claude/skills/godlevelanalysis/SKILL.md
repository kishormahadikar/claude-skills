---
name: godlevelanalysis
description: "Deep god-level bug analysis with dynamic per-layer agent allocation. Complexity scoring + budget-aware allocator decides how many Opus/Sonnet analyzers each layer gets. Haiku refines ambiguity-band layers. Lazy-load via tools (no file-content injection). Finds hidden bugs, wiring issues, broken logic across frontend + backend. Auto-fixes with Sonnet, human-approves architectural + sludge. Two-round analysis with context clear. Any language/stack."
triggers:
  - "god level analysis"
  - "godlevel scan"
  - "deep bug hunt"
  - "extreme bug sweep"
allowed-tools:
  - Agent
  - Bash
  - Read
  - Grep
  - Glob
  - Edit
  - Write
  - TodoWrite
---

# Godlevel Analysis

Run a deep, multi-round, swarm-based bug hunt on the current repository. **v2 dynamic allocator is the only mode** — complexity scoring + budget-aware allocation replaces fixed tier agent counts. No feature flags. Haiku refinement for ambiguity-band layers is mandatory.

Full orchestrator instructions live in `PROCESS.md`. Skill MUST read `PROCESS.md` before starting any run and follow its phase-by-phase flow exactly.

<HARD-GATES>
- Never force-push to any branch.
- Never run `git reset --hard` on user branches. User initiates rollback manually.
- Never delete sludge candidates. Sludge is reported only; user approves deletion after the run completes.
- Never modify `.env*`, `*.pem`, `*.key`, or any file matching secrets patterns.
- Never touch files outside the `--scope=` argument if one was passed.
- Respect repo-local rules (e.g. a `CLAUDE.md` stating "never force commit to github").
- Before any agent dispatch, create a `chore: pre-godlevel checkpoint <timestamp>` commit on the current branch and record its SHA in `.godlevel/checkpoint.json`.
- Never bypass the allocation confirmation gate (Phase 0.8). User must approve allocation before any expensive agent dispatch.
</HARD-GATES>

## Invocation

```
/godlevelanalysis [--tier=<nano|light|standard|deep|god|custom>] \
                  [--scope=<path>] \
                  [--budget=<usd>] \
                  [--force-model=<layer:model>] \
                  [--exclude-layer=<name>] \
                  [--dry-run]
```

Custom tier additional flags:
```
                  [--custom-quality-floor=<sonnet_only|sonnet_preferred|mixed|opus_preferred|opus_only>] \
                  [--custom-rounds=<n>] \
                  [--custom-revisit=<batched_sonnet|sonnet_per_bug|opus_per_bug>] \
                  [--custom-cross-cutting=<true|false>]
```

When `--tier=` absent, prompt user interactively. Show cost estimate per tier. `--budget=` overrides the tier preset cap.

## Orchestration

Read `PROCESS.md` for authoritative phase-by-phase flow. Execute phases in order. Do not skip phases. Do not collapse phases.

### Tier presets

Tiers are `(budget_cap, quality_floor, rounds, revisit_mode, cross_cutting)` tuples. **Agent counts are decided by the allocator per layer** based on complexity scoring.

| Tier | Budget cap | Quality floor | Rounds | Revisit | Cross-cutting |
|---|---|---|---|---|---|
| **nano** | $5 | sonnet_only | 1 | batched_sonnet | no |
| **light** | $10 | sonnet_preferred | 1 | batched_sonnet | no |
| **standard** | $20 | mixed | 1 | batched_sonnet | no |
| **deep** | $40 | opus_preferred | 2 | sonnet_per_bug | no |
| **god** | $100 | opus_only | 2 + adversarial | opus_per_bug | yes (3 axes) |
| **custom** | user | user | user | user | user |

### Agent model assignment

| Role | Model | Notes |
|---|---|---|
| Analyzers (find bugs) | Opus 4.7 OR Sonnet 4.6 | Allocator decides per layer based on complexity |
| Revisit classifier — standard/light | Sonnet 4.6 | Batched |
| Revisit classifier — deep | Sonnet 4.6 | Per-bug |
| Revisit classifier — god | Opus 4.7 | Per-bug |
| Blast-radius estimator | Opus 4.7 | |
| Fix applier | Sonnet 4.6 | |
| Fix reviewer | Sonnet 4.6 | |
| Adversarial red-team (god only) | Opus 4.7 | |
| Cross-cutting agents (god only) | Opus 4.7 | |
| Sludge detector | Sonnet 4.6 | |
| Complexity refinement (mandatory, 55–70 band) | Haiku 4.5 | |
| Report writer | Haiku 4.5 | |

Dispatch syntax: `Agent({subagent_type: "general-purpose", model: "opus"|"sonnet"|"haiku", prompt: <rendered_body>})`.

### Prompt substitution

When dispatching an agent, read the appropriate `prompts/*.md` file and replace `{{PLACEHOLDER}}` tokens with runtime values before passing the body as the `prompt` arg to `Agent`. Never pass a prompt with unreplaced `{{...}}` tokens.

**Analyzer prompts use lazy-load.** They receive `{{LAYER_FILE_LIST}}` + `{{DIRECTORY_TREE}}` + `{{COMPLEXITY_SCORE}}` + `{{AGENT_ROLE}}` — NOT `{{FILE_CONTENTS}}`. Agents read files via `Read`/`Grep`/`Glob` tools as needed. Token budget guidance: ~30K tool-output tokens per agent healthy.

### Parallelism

When dispatching multiple agents that can run in parallel (all Round-1 analyzers, all Sonnet fixers in a non-conflicting batch, Haiku refinement batch, etc.), make all Agent tool calls in a SINGLE assistant message with multiple tool_use blocks. Do NOT serialize what should be parallel.

### Progress reporting

Use `TodoWrite` to track active phase and per-bug fix status. Update after each agent completes. Emit short one-line progress updates every major phase boundary.

### Completion

When Phase 12 (awaiting-approval) finishes with user's `done` (or when every pending approval resolved), update `checkpoint.json` phase to `complete` and emit final summary: report path, checkpoint SHA, fixed count, pending count, sludge deleted count, test status, actual vs estimated cost.

# godlevelanalysis — Process Reference

Authoritative phase-by-phase flow. `SKILL.md` delegates to this document for details. Every orchestrator run MUST follow these phases in order.

**v2 dynamic allocator is the only mode.** No feature flags. Complexity scoring + budget-aware allocation is mandatory. Haiku refinement for ambiguity-band layers is mandatory. No fallback to fixed tier agent counts.

## Phase 0 — Pre-flight

1. Parse invocation args. If `--tier=` missing, prompt user interactively with cost/wall-time band and wait for choice. If `custom`, prompt each custom-tier param.
2. Run `scripts/detect_repo_lang.sh <repo_root>` → store JSON at `/tmp/godlevel-lang-<run_id>.json`.
3. Verify git tree clean: `git status --porcelain` must be empty. If not, show dirty files, require user to `commit`/`stash` first. Do not auto-stash.
4. Verify no secrets files staged: `git diff --cached --name-only | grep -E '\.env|\.pem|\.key|credentials'` must be empty.
5. Verify disk free: `df -k .` last field ≥ 200000.
6. Check resume: `scripts/apply_checkpoint.py --repo-root=<repo_root>`. If `resume: true`, confirm with user. If fresh, delete `.godlevel/` and continue.
7. If not resuming:
   - Create checkpoint commit: `git commit --allow-empty -m "chore: pre-godlevel checkpoint <timestamp>"` and capture SHA.
   - Run `scripts/init_godlevel_state.py` with SHA + tier config.

## Phase 0.5 — Structural pre-scan

1. Run `scripts/prescan_structure.sh --repo-root=<root> --scope=<scope> --output=.godlevel/layer_candidates.json`.
2. Script detects layers from directory tree + LOC + extension heuristics. Merges dirs <5 files or <200 LOC into parent. Flags dirs >100 files or >5000 LOC as split_candidates. Sets role_hint (core / test / generated / config).
3. Output written to `.godlevel/layer_candidates.json`.
4. Cost: $0, seconds wall-clock.
5. Update checkpoint phase: `pre-flight → prescan-complete`.

## Phase 0.6 — Complexity scoring + mandatory Haiku refinement

1. **Heuristic scoring.** Run `scripts/score_complexity.py --layer-candidates=.godlevel/layer_candidates.json --output=.godlevel/layer_scores_heuristic.json`.
   - 6 regex signals (LOC, cyclomatic proxy, async, I/O, security, orchestration), weighted sum, role-hint adjustment, 4 bands (trivial/standard/complex/critical).
   - Output schema includes per-signal breakdown for transparency.
2. **Haiku refinement — prepare.** Run `scripts/classify_complexity_llm.py --mode=prepare --layer-scores=.godlevel/layer_scores_heuristic.json --output-tasks=.godlevel/refinement_tasks.json`.
   - Script filters to layers scoring 55–70 (ambiguity band). Budget cap $0.10 default (tune via `--budget-cap-usd`).
   - Reads top-5 largest files, extracts first 30 lines each, substitutes into `prompts/haiku_complexity_refine.md`.
   - Output: `refinement_tasks.json` with fully-rendered prompts.
3. **Haiku refinement — dispatch.** If `refinement_tasks.json` has tasks:
   - Dispatch all tasks in PARALLEL via single multi-tool-use message: `Agent({subagent_type: "general-purpose", model: "haiku", prompt: task.prompt})` for each task.
   - Collect responses. Parse each as JSON object `{"adjustment": int, "reason": str}`. Malformed responses → record `adjustment: 0, reason: "malformed"` and continue.
   - Write aggregated `.godlevel/refinement_results.json`:
     ```json
     {"results": [{"layer_name": "...", "adjustment": 4, "reason": "..."}, ...]}
     ```
4. **Haiku refinement — apply.** Run `scripts/classify_complexity_llm.py --mode=apply --layer-scores=.godlevel/layer_scores_heuristic.json --refinement-results=.godlevel/refinement_results.json --output=.godlevel/layer_scores.json`.
   - Applies clamped ±10 adjustments, recomputes bands, annotates `llm_refined` flag + `refinement_reason`.
5. If `refinement_tasks.json` has 0 tasks (no layers in ambiguity band): skip dispatch. Copy heuristic output directly to `layer_scores.json`.
6. Update checkpoint: `prescan-complete → scored`.

## Phase 0.7 — Budget allocation

1. Run `scripts/allocate_agents.py --layer-scores=.godlevel/layer_scores.json --tier=<tier> [--budget=<usd>] [--force-model=...] [--exclude-layer=...] --output=.godlevel/allocation.json`.
2. Allocator: coverage floor pass → model upgrade pass → split pass (calls `cluster_layer_files.py` subprocess when splitting) → cross-cutting pass (god tier only) → fix reservation → rounds multiplier → force overrides.
3. On exit code 4 (budget too small for coverage floor): emit clear error with suggested minimum budget, abort.
4. On exit code 5 (fix reservation overflow): abort with clear error.
5. Run `scripts/validate_allocation.py --allocation=.godlevel/allocation.json`. Must exit 0. If invalid: halt with error (this indicates allocator bug — do not proceed).
6. Update checkpoint: `scored → allocated`.

## Phase 0.8 — Allocation confirmation gate

1. Run `scripts/render_allocation.py --allocation=.godlevel/allocation.json` to stdout. Show user the full allocation plan.
2. Prompt user:
   - `y` — proceed to Phase 1
   - `n` — abort (no state changes from here on)
   - `edit` — open `.godlevel/allocation.json` in `$EDITOR`, re-run `validate_allocation.py` on save, re-render for confirmation
   - `details <layer>` — run `render_allocation.py --details <layer>` for the score breakdown drill-down
3. No auto-proceed. Always require explicit `y`.
4. On `y`: persist `allocation.json` (already written), update checkpoint: `allocated → confirmed`.

## Phase 1 — Analysis (Round 1)

1. Load `.godlevel/allocation.json`. Dispatch analyzer agents per plan:
   - For each layer with `agents == 1`: 1 analyzer agent using `prompts/opus_analyzer_layer.md` with `{{LAYER_NAME}}` = layer.name, `{{COMPLEXITY_SCORE}}` = layer.complexity_score, `{{AGENT_ROLE}}` = `"sole agent on this layer"`, `{{LAYER_FILE_LIST}}` = file list from prescan, `{{DIRECTORY_TREE}}` = `find <layer_paths> -type f` output, `{{LAYER_FOCUS_HINTS}}` = hints derived from layer.complexity signals (e.g., high security score → "prioritize input validation"), `{{REPO_ROOT}}` = abs path. Model: layer.model.
   - For each layer with `agents > 1`: one analyzer per `file_slices[i]`, `{{AGENT_ROLE}}` = `"agent i+1 of N, assigned files: <slice>"`, `{{LAYER_FILE_LIST}}` = slice only. Model: layer.model.
   - For each cross-cutting axis (god tier only, if `allocation.cross_cutting` non-empty): 1 Opus agent using `prompts/opus_analyzer_crosscut.md` with `{{CROSS_CUTTING_AXIS}}` = axis name, `{{DIRECTORY_TREE}}` = full repo tree.
2. **DISPATCH ALL AGENTS IN PARALLEL** — single assistant message, multiple Agent tool_use blocks.
3. Simultaneously (do not block on agents): run `scripts/run_static_tools.sh` and every applicable scripted check in `scripts/scripted_checks/` (parallel bash background jobs, results → `.godlevel/findings/scripted-<check>-round1.json`).
4. When agents complete, write each output to `.godlevel/findings/analyzer-<agent_id>-round1.json`.
5. Run `scripts/dedupe_findings.py` with ALL JSON files → `.godlevel/findings/round1-raw.json`.
6. Update checkpoint: `confirmed → round1-analysis → round1-revisit`.

## Phase 2 — Revisit (Round 1)

1. Load `.godlevel/findings/round1-raw.json`.
2. Tier-dependent dispatch (from `allocation.revisit_mode`):
   - `batched_sonnet` (nano/light/standard): ONE Sonnet call using `prompts/opus_revisit_batched.md` with all bugs inline. Output: `round1-revisited.json`. Model: sonnet.
   - `sonnet_per_bug` (deep): one Sonnet call per bug using `prompts/opus_revisit_per_bug.md`. Run in parallel batches of up to 10. Aggregate outputs.
   - `opus_per_bug` (god): one Opus call per bug. Same prompt, model: opus.
3. For each bug with `revisit_verdict: needs_big_change`, dispatch Opus blast-radius estimator using `prompts/opus_arch_blast_radius.md`. Append blast_radius object, mark `fix_status: PENDING_APPROVAL`, persist to `.godlevel/pending-approval/architectural.json`.
4. Drop `revisit_verdict: architectural_choice` entries into `.godlevel/findings/round1-false-positives.json`.
5. Remaining `real_bug` entries proceed to fix.
6. Update checkpoint: `round1-revisit → round1-fix`.

## Phase 3 — Fix + Review (Round 1)

1. Take `real_bug` entries. Partition into batches so no two bugs in same batch touch same file (file-level edit serialization).
2. For each batch, dispatch Sonnet fix appliers in parallel using `prompts/sonnet_fix_applier.md`. Each receives single bug JSON.
3. For applier `status: "bailed_out"`: reclassify as `needs_big_change`, run Opus blast-radius, move to PENDING_APPROVAL.
4. For `status: "fixed"`: dispatch Sonnet reviewer using `prompts/sonnet_fix_reviewer.md`.
5. If reviewer `review_verdict: "failed"`: run `git checkout <checkpoint_sha> -- <files_changed>` to revert. Mark `fix_status: "fix_review_failed"`, move to PENDING_APPROVAL with reviewer reason.
6. If reviewer passed: `.godlevel/applied.json[bug_hash] = {status: "fixed", sha, timestamp, files_changed}`.
7. After all bugs processed: write `.godlevel/findings/round1-fixed.json`.
8. Update checkpoint: `round1-fix → round1-review → round1-complete`.

## Phase 4 — Context clear + Round 2

If `allocation.rounds >= 2`:
1. DO NOT carry round-1 agent memory into round 2. Each new Agent() call starts fresh. Round 2 analyzer prompts include only:
   - current repo state (post-round-1-fix)
   - a high-level "round 1 fixed N bugs" summary with NO bug list, NO fix diffs, NO reasoning
2. Repeat Phases 1-3 as Phases 5-7 with `_round1_` → `_round2_` in filenames. **Reuse same allocation.json** — no re-allocation.
3. Round 2 dedupe (`scripts/dedupe_findings.py --round=2`) cross-checks against `round1-fixed.json` — bug_hashes present in both → EXCLUDED from round2 findings, flagged as `fix_regression_candidate` for PENDING_APPROVAL.

## Phase 8 — Adversarial pass (god tier only)

1. Dispatch one Opus agent using `prompts/opus_adversarial.md`. Output: `.godlevel/findings/adversarial.json`.
2. Feed findings through revisit → fix → review sub-flow (Phases 2-3 logic, using current tier's revisit mode).

## Phase 9 — Sludge detection

1. Dispatch Sonnet agent using `prompts/sonnet_sludge.md`. Output raw candidates → `.godlevel/sludge/candidates-raw.json`.
2. Run `scripts/validate_sludge.py --candidates-json=<raw> --output=<validated>` to cross-check dynamic refs + stub markers.
3. Final candidates → `.godlevel/sludge/candidates.json`. DO NOT delete anything yet.
4. Skip entire phase at `nano` tier.

## Phase 10 — Test run

1. Detect test command: `pytest backend/tests/` for Python repos with `pyproject.toml`/`pytest.ini`; `npm test` for JS/TS with `package.json` test script; `cargo test` for Rust; language-appropriate for others. If no test command, skip.
2. Run tests, capture log to `.godlevel/logs/test-run.log`. Record pass/fail counts. Do NOT auto-revert on failure — user decides via checkpoint rollback.

## Phase 11 — Report

1. Aggregate state into single JSON context:
   - Run metadata (run_id, tier, scope, SHA, duration, **actual vs estimated cost**)
   - Allocation plan (from `.godlevel/allocation.json`)
   - Complexity scores + refinement adjustments
   - All findings (by severity, round, PENDING_APPROVAL, false positives)
   - Sludge candidates
   - Static tool summary
   - Adversarial findings (if any)
   - Test run result
2. Dispatch Haiku agent using `prompts/haiku_report.md` with context + `templates/report_master.md.tmpl`. Report → `<repo>/docs/bugFixes/YYYY-MM-DD-godlevel-<tier>-<run_id>.md`.
3. Update checkpoint: `report → awaiting-approval`.

## Phase 12 — Awaiting approval

1. Emit report path to user.
2. Prompt user:
   - `approve: <ids>` / `reject: <ids>` for PENDING_APPROVAL bugs
   - `delete-sludge: <ids>` / `keep: all` for sludge
   - `done` to finish
3. On approval of a bug: dispatch Sonnet fix applier with blast_radius context merged in. Apply, review, log.
4. On `delete-sludge` approval: for each symbol, `git rm` if whole-file, else `Edit` for symbol-within-file. Verify post-delete that tests still parse/import via quick syntax check.
5. Mark checkpoint phase `complete` when user replies `done` or list exhausted.

## Cost circuit breaker

Before every Agent dispatch, check `running_cost_usd` in `checkpoint.json` against `allocation.budget_cap`. If within 85% of cap, warn user. If at cap, pause, ask to raise cap or abort.

## Concurrency + serialization rules

- Max 10 concurrent Agent dispatches (platform cap). Queue beyond.
- Bash operations on `.godlevel/` serialized (no parallel writes to same JSON file).
- File edits serialized per-file — sort bugs so no two fix appliers touch same file at once.

## Error handling

- Allocator exit code 4 (budget too small) → abort with error, do NOT downgrade silently.
- Allocator exit code 5 (fix reservation overflow) → abort with error.
- `validate_allocation.py` exit 1 → halt (allocator bug, do not proceed).
- Haiku refinement dispatch failure → continue with heuristic score for that layer, record `llm_refined: false`.
- Analyzer crash → retry once with identical prompt → on second failure, skip that layer/axis and record `layer X: partial coverage` in report.
- Sonnet fixer fail → mark bug `fix_status: fix_failed`, skip reviewer, continue.
- Sonnet reviewer reject → revert via `git checkout <sha> -- <files>`, mark `fix_review_failed`, push to PENDING_APPROVAL.
- Haiku report fail → fallback to emitting template-only MD with raw JSON dumped inline.

## Hard rules (recap)

- Never force-push.
- Never `git reset --hard` user branches.
- Never delete sludge without explicit user approval.
- Never modify `.env*`, `*.pem`, `*.key`, secrets-pattern files.
- Never touch files outside `--scope=` if specified.
- Respect repo-local rules.
- Before any agent dispatch, ensure checkpoint commit exists + SHA recorded.
- Never bypass Phase 0.8 allocation confirmation.
- Never skip Haiku refinement for ambiguity-band layers (it is mandatory).

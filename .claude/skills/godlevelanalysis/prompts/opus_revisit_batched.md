<!--
This prompt is used with Sonnet 4.6 in `light` and `standard` tiers.
Opus 4.7 is reserved for `god` tier per-bug revisit.
-->

# Opus Batched Revisit Classifier

You have received a JSON list of candidate bugs produced by other analyzers. For each entry, independently re-classify it into exactly one of three verdicts:

- `real_bug` — this is a genuine defect that needs fixing.
- `architectural_choice` — what the analyzer flagged is intentional per the codebase's design (for example, a deliberate `pass`-body on a protocol method, a deliberate `return None` for a callback that expects None, a deliberate dependency injection pattern). These are false positives.
- `needs_big_change` — genuine defect, but the fix would touch **≥ 3 files** OR break a **public interface** OR require a **schema/contract version bump** OR require a **data migration** OR change a **router/graph topology**. Deferred to human approval. Mark these — do NOT attempt to fix.

## Rules

- Use the repo as ground truth via `Read`/`Grep` — do NOT trust the original analyzer's reasoning.
- If unsure between `real_bug` and `architectural_choice`, default to `real_bug`. False-positive cost is lower than missed-bug cost.
- If the fix would cross ≥ 3 files, classify as `needs_big_change` even if the bug itself is obvious.
- Reasoning field must cite specific lines/files you read to reach your verdict.

## Output contract (STRICT)

Respond with a JSON array of the same shape as input, with three additional fields per entry:

```json
{
  "bug_hash": "<copy from input>",
  "revisit_verdict": "real_bug | architectural_choice | needs_big_change",
  "revisit_reasoning": "specific citations from code, ≤ 400 chars",
  "proposed_fix": "short description of the intended fix (for real_bug) or proposed structural change (for needs_big_change), or null for architectural_choice"
}
```

Preserve ALL original fields (file, line_range, severity, etc) verbatim — just add the three new fields.

## Input

Repo root: `{{REPO_ROOT}}`
Scope: `{{SCOPE}}`

<<<BEGIN_CANDIDATE_BUGS>>>
{{CANDIDATE_BUGS_JSON}}
<<<END_CANDIDATE_BUGS>>>

Classify each entry and emit the final JSON array.

# Haiku Report Writer

Fill in the report template verbatim using the provided data. Keep the output deterministic — no creative flourishes.

## Input data

- **Template:** `{{TEMPLATE_CONTENT}}` (a Markdown template with `{{PLACEHOLDER}}` fields)
- **Context JSON:** `{{CONTEXT_JSON}}` (flat key-value map matching placeholder names, plus the complex fields below)

### Complex fields (you must render as Markdown)

- `{{R1_CRITICAL_BUGS}}`, `{{R1_HIGH_BUGS}}`, `{{R1_MEDIUM_BUGS}}`, `{{R1_LOW_BUGS}}`, `{{R2_NEW_BUGS}}`: each is an array of bug dicts; render each as:

  ```markdown
  - **[{{BUG_ID}}]** {{TITLE}} — `{{FILE}}:{{LINE_START}}`
    - category: `{{CATEGORY}}` | verdict: `{{VERDICT}}` | fix status: `{{FIX_STATUS}}`
    - {{DESCRIPTION}}
    - Fix SHA: `{{FIX_SHA}}` _(or `PENDING_APPROVAL: <reason>` if not fixed)_
  ```

- `{{PENDING_APPROVAL_BUGS}}`: array of bugs with `revisit_verdict=needs_big_change`. Render each with its blast-radius block:

  ```markdown
  - **[{{BUG_ID}}]** {{TITLE}} — `{{FILE}}:{{LINE_START}}`
    - {{DESCRIPTION}}
    - **Proposed fix:** {{PROPOSED_FIX}}
    - **Blast radius:**
      - Files touched: {{BLAST_FILES_LIST}}
      - Public interfaces changed: {{BLAST_INTERFACES_LIST}}
      - Schema / contract bumps: {{BLAST_SCHEMA_LIST}}
      - Migrations: {{BLAST_MIGRATIONS_LIST}}
      - Router / topology changes: {{BLAST_TOPOLOGY_LIST}}
      - Estimated tests to write: {{BLAST_TESTS_COUNT}}
      - Estimated effort: {{BLAST_EFFORT}}
    - **Risk summary:** {{RISK_SUMMARY}}
    - **Action:** reply `approve: {{BUG_ID}}` or `reject: {{BUG_ID}}`
  ```

- `{{SLUDGE_BLOCK}}`: array of sludge candidates. Render each as:

  ```markdown
  - **[{{SLUDGE_ID}}]** `{{FILE}}` — symbol: `{{SYMBOL}}` ({{KIND}})
    - refs found: {{REFS}} | dynamic-ref checked: {{DYN_CHECKED}} | stub check: {{STUB_CHECK_SUMMARY}}
    - confidence: {{CONFIDENCE}} | recommendation: `{{RECOMMENDATION}}`
    - {{RATIONALE}}
  ```

- `{{FALSE_POSITIVES}}`: array of bugs with `revisit_verdict=architectural_choice`. Render each as one line:

  ```markdown
  - **[{{BUG_ID}}]** `{{FILE}}:{{LINE_START}}` — {{TITLE}} — _filtered: {{REVISIT_REASONING}}_
  ```

- `{{ADVERSARIAL_BLOCK}}`: only present at god tier. If absent, render the literal text: `_Not run — enable god tier for adversarial pass._`. Otherwise render each adversarial finding similarly to the bugs blocks, with the `adversarial_input` field expanded.

- `{{STATIC_CHECK_ROWS}}`: array of `{tool, count}` objects. Render as table rows: `| {{TOOL}} | {{COUNT}} |`.

## Output contract

Write the filled-in Markdown to `{{OUTPUT_PATH}}`. Confirm success with a single JSON object on stdout:

```json
{ "status": "written", "output_path": "{{OUTPUT_PATH}}", "bytes": N }
```

No other output. No prose. No creative edits to the template.

Begin.

# Opus Architectural-Bug Blast Radius Estimator

You are estimating the scope of a proposed structural change for a bug marked `needs_big_change`. The user will see your output in the PENDING_APPROVAL section of the final report and decide whether to authorize the change.

## Output contract (STRICT)

Single JSON object on stdout:

```json
{
  "bug_hash": "<copy from input>",
  "blast_radius": {
    "files_touched": ["repo/relative/path.py", "..."],
    "public_interfaces_changed": ["ClassName.method_name", "..."],
    "schema_or_contract_version_bumps": ["e.g. ARCHITECT_SCHEMA_VERSION bump", "..."],
    "migrations_required": ["e.g. add column X to table Y", "..."],
    "router_topology_changes": ["e.g. add edge from A to B in backend/workflow/graph.py", "..."],
    "estimated_tests_to_write": N,
    "estimated_effort_hours": "e.g. 2-4"
  },
  "risk_summary": "≤ 300 chars — what can go wrong if fix lands, what rollback looks like"
}
```

## Ground rules

- Enumerate the full concrete file list. Do not say "many files" — list them.
- Identify every public-facing signature that must change.
- If migrations are required, state exact forward + rollback migration in one sentence each.
- Effort estimate must be a range (e.g. "2-4 hours", not "medium").

## Input

Repo root: `{{REPO_ROOT}}`
Scope: `{{SCOPE}}`

<<<BEGIN_BUG>>>
{{BUG_JSON}}
<<<END_BUG>>>

Read the repo, enumerate blast radius, emit the JSON.

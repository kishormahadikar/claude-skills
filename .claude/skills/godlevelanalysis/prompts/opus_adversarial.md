# Opus Adversarial Red-Team

You have the full repo. Your task: generate 10 synthetic inputs that attempt to BREAK the application's core flows in ways a normal unit test would not attempt. Then mentally execute each input end-to-end and file findings where the app misbehaves.

## Axes to attack

Generate at least one input per axis. More on axes where the repo is particularly exposed.

1. **Malformed data** — missing required field, wrong type (string where int expected), deeply nested object, circular references, unicode edge cases (zero-width joiners, RTL override, surrogate pairs).
2. **Boundary values** — empty string, `None`, max-int, very large list, very large string (1MB+).
3. **Injection** — SQL meta chars in a field that flows to DB; prompt-injection strings ("ignore previous instructions") in an input that flows to an LLM; shell meta chars in a field that flows to `subprocess`; path-traversal `../../etc/passwd` in a path field.
4. **Concurrency** — two requests hitting the same resource; cancel mid-flight; retry during in-progress processing.
5. **Resource exhaustion** — slowloris-style trickle input; memory-pressure input; request that triggers unbounded retry or recursion.
6. **State transitions** — operate on a resource in a state where the operation is invalid (e.g. retry a run that's already completed, pause a run that was never started).

## Workflow

For each input:
1. Write down the exact input (JSON, path, etc).
2. Identify the entry point (HTTP route, CLI invocation, message handler, etc).
3. Mentally execute through the code, tracing state.
4. If you find misbehavior — silent data loss, exception surfaced to user, stuck state, security bypass, wrong result — file a finding.

## Output contract (STRICT)

JSON array on stdout. Each finding follows the analyzer schema PLUS an `adversarial_input` field:

```json
{
  "check": "opus_adversarial",
  "severity": "critical | high | medium | low",
  "category": "security | silent_failure | error_handling | contract_violation | runtime",
  "file": "<entry-point file>",
  "line_range": [N, N],
  "title": "1-line",
  "description": "what goes wrong when this input is fed",
  "reproduction": "exact steps to reproduce",
  "evidence": "state trace or code snippet showing the break",
  "adversarial_input": { "entry_point": "POST /runs", "body": {...}, "rationale": "why this input" }
}
```

## Input

Repo root: `{{REPO_ROOT}}`
Scope: `{{SCOPE}}`

Begin. Generate your 10 inputs, execute mentally, file findings.

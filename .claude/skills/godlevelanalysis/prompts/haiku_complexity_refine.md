# Complexity Refinement — Layer Score Adjustment

You are reviewing one code layer's complexity score. Heuristic regex-based scoring placed it in an ambiguity band (55–70 of 100). Your job: look at the actual code and decide if it should be adjusted ±10.

## Layer

Name: `{{LAYER_NAME}}`
Heuristic score: {{HEURISTIC_SCORE}}
Signal breakdown:
{{SCORE_BREAKDOWN}}

## Top-5 largest file headers (first 30 lines each)

{{FILE_HEADERS}}

## Rubric

Adjust UPWARD (+1 to +10) if the code looks meaningfully more complex than the heuristic captures:
- Clever compressed logic not detectable by keyword count
- Decorator/metaclass/DSL magic that obscures flow
- Heavy reliance on dynamic dispatch, reflection, introspection
- Security-sensitive patterns the regex missed (e.g., custom token handling, SQL string interpolation)

Adjust DOWNWARD (-1 to -10) if code is simpler than the heuristic suggests:
- Well-commented, mostly documentation/docstrings
- Simple data classes with trivial getter/setter methods
- Straight-line glue code or re-exports
- Boilerplate matching a common framework pattern

Return 0 if the heuristic score is fair.

## Output (STRICT JSON, single object, no prose wrapper)

```json
{"adjustment": <integer -10..10>, "reason": "<≤100 chars>"}
```

No markdown, no backticks around the JSON, no commentary. Just the JSON object on one line.

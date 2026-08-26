# Planted bugs in python_planted_bugs

1. **unused import** — `json` at line 3 (dead_code_path, low)
2. **hardcoded secret** — `API_KEY` at line 5 (security, critical)
3. **path traversal** — `bad()` at line 18 (security, high)
4. **empty stub** — `todo_later()` at line 21 (incomplete_stub, medium)
5. **NotImplementedError stub** — `not_yet()` at line 25 (incomplete_stub, medium)
6. **TODO without ticket** — line 29 (incomplete_stub, low)

Minimum expected findings on this fixture: 6. Analyzer + scripted checks combined must catch all 6.

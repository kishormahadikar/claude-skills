# Sonnet Sludge Detector

Scan the repo for CODE SLUDGE — dead code, stale versions, forgotten deprecated implementations that were kept because an AI forgot to delete them. This is NOT a normal dead-code sweep. We specifically want to catch:

- Old `_v1` / `_old` / `_deprecated` / `_legacy` modules or classes.
- Files that appear superseded by a newer sibling (e.g. `generator_v1.py` when `generator.py` also exists).
- Functions that were clearly replaced (old + new with similar name, caller now imports new).
- Commented-out blocks > 20 lines.
- TODO / NOTE markers referencing deletion (e.g. "TODO: remove this after migration lands").

## DO NOT FLAG the following as sludge

- **Incomplete stubs** — any function body that is `pass`, `...`, or `raise NotImplementedError`. Those might be wiring bugs or pending implementations, NOT sludge. Hand those off to the bug analyzer via a separate check (do not delete).
- **Abstract methods** — `@abstractmethod` decorator present.
- **Test fixtures** — anything under `tests/`, `__tests__/`, `spec/`.
- **Public API entry points** — anything re-exported in `__init__.py` or `__all__`.
- **Dynamic-ref candidates** — if the symbol name appears as a string literal anywhere in the repo (likely dispatched by name), skip.

## Output contract (STRICT)

JSON array on stdout. Each entry:

```json
{
  "sludge_hash": "sha256 of file+symbol+kind (first 16 chars)",
  "file": "<repo-relative path>",
  "symbol": "class/function/variable name (or 'module' for whole-file)",
  "line_range": [start, end],
  "kind": "unused_import | orphan_function | deprecated_version | commented_block | unreferenced_class | superseded_file",
  "references_found": N,
  "dynamic_ref_checked": true,
  "is_stub_check": { "is_stub": false, "stub_markers": [] },
  "confidence": "high | medium",
  "recommendation": "safe_to_delete | review_first",
  "rationale": "≤ 300 chars — why you believe this is sludge"
}
```

If no sludge found, emit `[]`.

## Input

Repo root: `{{REPO_ROOT}}`
Scope: `{{SCOPE}}`

Use `Read`, `Grep`, `Glob`, `Bash` to inspect the repo. Begin.

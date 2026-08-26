# Planted bugs in ts_planted_bugs

1. **ts_any_count** — file has 3 `: any` (one finding, low)
2. **ts_console_log_prod** — line 5 (low)
3. **ts_unused_exports** — `unusedExport` (low, requires ts-prune installed)
4. **silent bare return** — `main()` at line 14 (silent_failure, medium) — analyzer-only

Minimum expected findings: 3 (scripted checks), plus 1 analyzer finding if Opus is run.

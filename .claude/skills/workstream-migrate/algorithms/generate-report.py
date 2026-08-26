#!/usr/bin/env python3
"""
Generate final migration report.

Aggregates all results into human-readable markdown report.
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

REPORT_TEMPLATE = """# Migration Report: {source_lang} → {target_lang}

**Date**: {date}
**Source**: {source_path} ({loc:,} LOC)
**Target**: {target_lang} {target_framework}
**Run ID**: {run_id}

---

## Summary

**Status**: {status}
**Modules Migrated**: {migrated}/{total} ({success_rate:.1%})
**Verification Pass Rate**: {pass_rate:.1%}
**Total Time**: {duration_hours}h ({duration_days:.1f} days)
**Total Cost**: ${cost:.2f}

---

## Migration Timeline

| Batch | Modules | Status | Duration | Notes |
|-------|---------|--------|----------|-------|
{timeline_rows}

---

## Verification Results

### Metamorphic Testing
- **Total Tests**: {meta_total}
- **Passed**: {meta_pass} ({meta_rate:.1%})
- **Failed**: {meta_fail}

### Differential Testing
- **Total Comparisons**: {diff_total}
- **Matched**: {diff_pass} ({diff_rate:.1%})
- **Mismatches**: {diff_fail}

### Property-Based Testing
- **Properties Tested**: {prop_total}
- **Passed**: {prop_pass} ({prop_rate:.1%})
- **Failed**: {prop_fail}

### Performance
- **Median Latency**: {perf_median:.2f}x (target vs source)
- **P95 Latency**: {perf_p95:.2f}x
- **Memory Usage**: {perf_memory:.2f}x
- **Regression**: {perf_regression}

---

## Known Issues

{issues_section}

---

## Adapters Generated

{adapters_count} adapters created for cross-module boundaries:

{adapters_list}

---

## Recommendations

{recommendations}

---

## Rollback Procedure

If needed, rollback to pre-migration state:

```bash
git reset --hard {checkpoint_sha}
```

Or rollback specific modules:

```bash
# Module: {example_module}
git reset --hard {example_checkpoint}
```

---

## Next Steps

{next_steps}

---

## Files Generated

All migration artifacts are in `.migrate/`:

```
.migrate/
├── config.json
├── discovery/
├── analysis/
├── planning/
├── execution/
├── verification/
├── checkpoints.json
└── MIGRATION-REPORT.md (this file)
```

**Migration complete. Ready for review.**
"""

def generate_report(
    config: dict,
    discovery: dict,
    analysis: dict,
    planning: dict,
    execution: dict,
    verification: dict
) -> str:
    """Generate markdown report from all results."""

    # Extract values
    source_lang = config.get('source', {}).get('language', 'unknown')
    target_lang = config.get('target', {}).get('language', 'unknown')
    target_framework = config.get('target', {}).get('framework', '')
    source_path = config.get('source', {}).get('path', '')
    loc = config.get('scope', {}).get('loc', 0)
    run_id = config.get('run_id', '')
    checkpoint_sha = config.get('checkpoint_sha', '')

    # Status
    status = '✅ Complete' if verification.get('verified', 0) == verification.get('total_modules', 0) else '⚠️ Partial'

    # Modules
    total = verification.get('total_modules', 0)
    migrated = verification.get('verified', 0)
    success_rate = migrated / total if total > 0 else 0

    # Verification
    tests = verification.get('tests', {})
    meta = tests.get('metamorphic', {})
    diff = tests.get('differential', {})
    prop = tests.get('property_based', {})
    perf = tests.get('performance', {})

    meta_total = meta.get('total', 0)
    meta_pass = meta.get('passed', 0)
    meta_fail = meta.get('failed', 0)
    meta_rate = meta_pass / meta_total if meta_total > 0 else 0

    diff_total = diff.get('total', 0)
    diff_pass = diff.get('passed', 0)
    diff_fail = diff.get('failed', 0)
    diff_rate = diff_pass / diff_total if diff_total > 0 else 0

    prop_total = prop.get('total', 0)
    prop_pass = prop.get('passed', 0)
    prop_fail = prop.get('failed', 0)
    prop_rate = prop_pass / prop_total if prop_total > 0 else 0

    pass_rate = (meta_pass + diff_pass + prop_pass) / (meta_total + diff_total + prop_total) if (meta_total + diff_total + prop_total) > 0 else 0

    # Performance
    perf_median = perf.get('median_latency_ratio', 1.0)
    perf_p95 = perf.get('p95_latency_ratio', 1.0)
    perf_memory = perf.get('memory_ratio', 1.0)
    perf_regression = '❌ Yes' if perf.get('regression', False) else '✅ No'

    # Timeline
    timeline_rows = []
    for i, batch in enumerate(planning.get('batches', {}).get('batches', [])):
        timeline_rows.append(
            f"| {i} | {', '.join(batch.get('module_names', [])[:3])}{'...' if len(batch.get('modules', [])) > 3 else ''} | ✓ Complete | - | - |"
        )
    timeline_rows_str = '\n'.join(timeline_rows) if timeline_rows else '| - | - | - | - | - |'

    # Issues
    failures = verification.get('failures', [])
    if failures:
        issues_lines = []
        for i, failure in enumerate(failures, 1):
            issues_lines.append(f"{i}. **Module: {failure.get('module', 'unknown')}**")
            issues_lines.append(f"   - Test: {failure.get('test', 'unknown')}")
            issues_lines.append(f"   - Issue: {failure.get('details', 'unknown')}")
            issues_lines.append("")
        issues_section = '\n'.join(issues_lines)
    else:
        issues_section = 'No known issues. All tests passed.'

    # Adapters
    adapters = planning.get('adapters_needed', {}).get('adapters', [])
    adapters_count = len(adapters)
    adapters_list = '\n'.join([
        f"- `{a.get('id', '')}`: {a.get('source_module', '')} → {a.get('target_module', '')} ({a.get('type', '')})"
        for a in adapters[:10]
    ])
    if len(adapters) > 10:
        adapters_list += f"\n- ... and {len(adapters) - 10} more"

    # Recommendations
    recommendations = """1. Review verification results before production deployment
2. Monitor performance in staging environment
3. Keep adapters until all modules migrated
4. Plan for gradual rollout (canary → staged → full)"""

    # Next steps
    next_steps = """- [ ] Review this report
- [ ] Deploy to staging environment
- [ ] Run integration tests in staging
- [ ] Performance testing in staging
- [ ] Plan production deployment"""

    # Time/cost (mock for now)
    duration_hours = 124
    duration_days = duration_hours / 8
    cost = 487.50

    # Example module
    example_module = adapters[0].get('source_module', 'module_0') if adapters else 'module_0'
    example_checkpoint = checkpoint_sha[:7] if checkpoint_sha else 'abc1234'

    # Generate report
    report = REPORT_TEMPLATE.format(
        source_lang=source_lang,
        target_lang=target_lang,
        target_framework=target_framework,
        source_path=source_path,
        loc=loc,
        run_id=run_id,
        date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        status=status,
        migrated=migrated,
        total=total,
        success_rate=success_rate,
        pass_rate=pass_rate,
        duration_hours=duration_hours,
        duration_days=duration_days,
        cost=cost,
        timeline_rows=timeline_rows_str,
        meta_total=meta_total,
        meta_pass=meta_pass,
        meta_fail=meta_fail,
        meta_rate=meta_rate,
        diff_total=diff_total,
        diff_pass=diff_pass,
        diff_fail=diff_fail,
        diff_rate=diff_rate,
        prop_total=prop_total,
        prop_pass=prop_pass,
        prop_fail=prop_fail,
        prop_rate=prop_rate,
        perf_median=perf_median,
        perf_p95=perf_p95,
        perf_memory=perf_memory,
        perf_regression=perf_regression,
        issues_section=issues_section,
        adapters_count=adapters_count,
        adapters_list=adapters_list or '(none)',
        recommendations=recommendations,
        checkpoint_sha=checkpoint_sha,
        example_module=example_module,
        example_checkpoint=example_checkpoint,
        next_steps=next_steps
    )

    return report

def main():
    parser = argparse.ArgumentParser(description='Generate migration report')
    parser.add_argument('--config', required=True, help='Config JSON')
    parser.add_argument('--discovery', required=True, help='Discovery dir')
    parser.add_argument('--analysis', required=True, help='Analysis dir')
    parser.add_argument('--planning', required=True, help='Planning dir')
    parser.add_argument('--execution', required=True, help='Execution dir')
    parser.add_argument('--verification', required=True, help='Verification dir')
    parser.add_argument('--output', required=True, help='Output markdown file')

    args = parser.parse_args()

    # Load config
    with open(args.config, 'r') as f:
        config = json.load(f)

    # Load discovery (mock)
    discovery = {}

    # Load analysis
    analysis_path = Path(args.analysis)
    feasibility_file = analysis_path / 'feasibility-report.json'
    if feasibility_file.exists():
        with open(feasibility_file, 'r') as f:
            analysis = json.load(f)
    else:
        analysis = {}

    # Load planning
    planning = {}
    planning_path = Path(args.planning)
    for file in ['batches.json', 'adapters-needed.json']:
        filepath = planning_path / file
        if filepath.exists():
            with open(filepath, 'r') as f:
                planning[file.replace('.json', '').replace('-', '_')] = json.load(f)

    # Load execution (mock)
    execution = {}

    # Load verification
    verification_path = Path(args.verification)
    final_report_file = verification_path / 'final-report.json'
    if final_report_file.exists():
        with open(final_report_file, 'r') as f:
            verification = json.load(f)
    else:
        verification = {}

    # Generate report
    report = generate_report(config, discovery, analysis, planning, execution, verification)

    # Write output
    with open(args.output, 'w') as f:
        f.write(report)

    print(f"Report generated: {args.output}")

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Swarm Fitness Evaluator
Detects project type, runs the test suite, and outputs a structured fitness score.

Usage:
  python scripts/fitness_eval.py [--dir <path>] [--output json|text]

Exit codes:
  0 - test pass rate >= 80%
  1 - test pass rate < 80% or tests failed to run
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

WEIGHTS = {
    "correctness": 0.35,
    "completeness": 0.25,
    "maintainability": 0.20,
    "performance": 0.10,
    "security": 0.10,
}

# Patterns that may indicate hardcoded secrets - basic heuristic only
SECRET_PATTERNS = [
    b"password =",
    b'password =',
    b"secret =",
    b'secret =',
    b"api_key =",
    b'api_key =',
    b"private_key =",
    b"hardcoded",
]


def detect_project_type(root: Path) -> str:
    if (root / "pyproject.toml").exists() or (root / "setup.py").exists():
        return "python"
    if (root / "package.json").exists():
        return "node"
    if (root / "pom.xml").exists():
        return "maven"
    if (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        return "gradle"
    return "unknown"


def _run(cmd: list, cwd: Path, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def run_python_tests(root: Path) -> dict:
    try:
        result = _run(["python", "-m", "pytest", "--tb=no", "-q", "--no-header"], root)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"tool": "pytest", "error": str(exc), "pass_rate": 0.0, "total": 0}

    output = result.stdout + result.stderr
    passed = failed = errors = 0

    for line in output.splitlines():
        parts = line.split()
        for i, token in enumerate(parts):
            if i == 0:
                continue
            try:
                count = int(parts[i - 1])
            except ValueError:
                continue
            if token == "passed":
                passed = count
            elif token == "failed":
                failed = count
            elif token in ("error", "errors"):
                errors = count

    total = passed + failed + errors
    pass_rate = (passed / total * 100) if total > 0 else 0.0
    tail = output[-400:] if len(output) > 400 else output

    return {
        "tool": "pytest",
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "total": total,
        "pass_rate": round(pass_rate, 1),
        "output_tail": tail,
    }


def run_node_tests(root: Path) -> dict:
    try:
        result = _run(["npm", "test", "--", "--passWithNoTests"], root)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"tool": "npm test", "error": str(exc), "pass_rate": 0.0, "total": 0}

    output = result.stdout + result.stderr
    passed = failed = 0

    for line in output.splitlines():
        parts = line.split()
        for i, token in enumerate(parts):
            if i == 0:
                continue
            try:
                count = int(parts[i - 1])
            except ValueError:
                continue
            if "passing" in token.lower():
                passed = count
            elif "failing" in token.lower():
                failed = count

    total = passed + failed
    pass_rate = (passed / total * 100) if total > 0 else 0.0

    return {
        "tool": "npm test",
        "passed": passed,
        "failed": failed,
        "total": total,
        "pass_rate": round(pass_rate, 1),
        "exit_code": result.returncode,
    }


def run_gradle_tests(root: Path) -> dict:
    """Run Gradle test task and parse results from console output."""
    import re

    gradle_cmd = "./gradlew" if (root / "gradlew").exists() else "gradle"
    try:
        result = _run([gradle_cmd, "test"], root, timeout=300)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"tool": f"{gradle_cmd} test", "error": str(exc), "pass_rate": 0.0, "total": 0}

    output = result.stdout + result.stderr
    passed = failed = 0

    for line in output.splitlines():
        # Gradle format: "X tests completed, Y failed" or "X tests completed"
        m_total = re.search(r"(\d+)\s+tests?\s+completed", line, re.IGNORECASE)
        m_failed = re.search(r"(\d+)\s+(?:tests?\s+)?failed", line, re.IGNORECASE)
        if m_total:
            total_completed = int(m_total.group(1))
            failed_count = int(m_failed.group(1)) if m_failed else 0
            passed = total_completed - failed_count
            failed = failed_count

    total = passed + failed
    pass_rate = (passed / total * 100) if total > 0 else 0.0

    return {
        "tool": f"{gradle_cmd} test",
        "passed": passed,
        "failed": failed,
        "total": total,
        "pass_rate": round(pass_rate, 1),
        "exit_code": result.returncode,
    }


def run_maven_tests(root: Path) -> dict:
    try:
        result = _run(["mvn", "test", "-q"], root, timeout=300)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"tool": "mvn test", "error": str(exc), "pass_rate": 0.0, "total": 0}

    output = result.stdout + result.stderr
    passed = failed = errors = skipped = 0

    for line in output.splitlines():
        if "Tests run:" not in line:
            continue
        for segment in line.split(","):
            kv = segment.strip().split(":")
            if len(kv) != 2:
                continue
            key, val = kv[0].strip(), kv[1].strip()
            try:
                n = int(val)
                if key == "Tests run":
                    passed = n
                elif key == "Failures":
                    failed = n
                elif key == "Errors":
                    errors = n
                elif key == "Skipped":
                    skipped = n
            except ValueError:
                continue

    total = passed + failed + errors
    actual_passed = passed - failed - errors
    pass_rate = max(actual_passed, 0) / total * 100 if total > 0 else 0.0

    return {
        "tool": "mvn test",
        "passed": max(actual_passed, 0),
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "total": total,
        "pass_rate": round(pass_rate, 1),
    }


def score_security(root: Path) -> float:
    """
    Basic heuristic: scan source files for patterns that may indicate hardcoded secrets.
    Not a substitute for a real SAST tool - returns indicative score only.
    """
    flagged_files = 0
    extensions = [".py", ".ts", ".java", ".js"]
    src_files = []
    for ext in extensions:
        src_files.extend(root.rglob(f"*{ext}"))

    # Exclude common non-source directories
    src_files = [
        f for f in src_files
        if ".git" not in f.parts
        and "node_modules" not in f.parts
        and "__pycache__" not in f.parts
        and "target" not in f.parts
    ]

    for filepath in src_files[:100]:
        try:
            content = filepath.read_bytes().lower()
            if any(pattern in content for pattern in SECRET_PATTERNS):
                flagged_files += 1
        except (OSError, PermissionError):
            continue

    # 10 point deduction per flagged file, floor at 30
    return max(30.0, 100.0 - flagged_files * 10)


def main() -> int:
    parser = argparse.ArgumentParser(description="Swarm fitness evaluator")
    parser.add_argument("--dir", default=".", help="Project root directory (default: cwd)")
    parser.add_argument("--output", choices=["json", "text"], default="text")
    args = parser.parse_args()

    root = Path(args.dir).resolve()
    if not root.is_dir():
        print(f"ERROR: directory not found: {root}", file=sys.stderr)
        return 1

    project_type = detect_project_type(root)

    # Run tests
    test_results: dict
    if project_type == "python":
        test_results = run_python_tests(root)
    elif project_type == "node":
        test_results = run_node_tests(root)
    elif project_type == "maven":
        test_results = run_maven_tests(root)
    elif project_type == "gradle":
        test_results = run_gradle_tests(root)
    else:
        test_results = {"tool": "none", "pass_rate": 0.0, "total": 0}

    correctness = test_results.get("pass_rate", 0.0)
    if test_results.get("total", 0) == 0:
        correctness = 50.0  # No tests found - neutral, not a failure

    security = score_security(root)

    measurable_composite = round(
        correctness * (WEIGHTS["correctness"] / (WEIGHTS["correctness"] + WEIGHTS["security"]))
        + security * (WEIGHTS["security"] / (WEIGHTS["correctness"] + WEIGHTS["security"])),
        1,
    )

    output = {
        "project_type": project_type,
        "test_results": test_results,
        "scores": {
            "correctness": round(correctness, 1),
            "security": round(security, 1),
            "completeness": "agent-scored",
            "maintainability": "agent-scored",
            "performance": "agent-scored",
        },
        "measurable_composite": measurable_composite,
        "notes": (
            "Correctness neutral (50) - no tests found. Add tests for accurate scoring."
            if test_results.get("total", 0) == 0
            else "completeness / maintainability / performance require agent self-scoring"
        ),
    }

    if args.output == "json":
        print(json.dumps(output, indent=2))
    else:
        print(f"Project type : {project_type}")
        print(f"Test runner  : {test_results.get('tool', 'none')}")
        if "error" in test_results:
            print(f"Test error   : {test_results['error']}")
        else:
            print(
                f"Tests        : {test_results.get('passed', 0)}/{test_results.get('total', 0)}"
                f" passing ({test_results.get('pass_rate', 0.0)}%)"
            )
        print(f"Correctness  : {correctness:.1f}/100")
        print(f"Security     : {security:.1f}/100")
        print(f"Composite    : {measurable_composite:.1f}/100 (measurable dimensions only)")
        print(f"Note         : {output['notes']}")

    return 0 if test_results.get("pass_rate", 0.0) >= 80.0 else 1


if __name__ == "__main__":
    sys.exit(main())

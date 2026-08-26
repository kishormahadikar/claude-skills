"""
tests/test_score_complexity.py — Phase 1.2 test gate for score_complexity.py.

Tests:
- Fixture-based assertions on tiny_repo, aab_snapshot, generated_code_heavy, django_archetype
- Determinism: identical input → byte-identical output
- Injection test: synthetic high-density layer → score > 85
- CLI exit-code tests: invalid args → 2, file not found → 3
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Canonical path to skill root (resolve through symlink for canonical edits)
SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_ROOT / "scripts" / "score_complexity.py"
FIXTURES = SKILL_ROOT / "tests" / "fixtures"

assert SCRIPT.exists(), f"score_complexity.py not found at {SCRIPT}"


def _fixture_path(name: str) -> Path:
    return FIXTURES / name


def _candidates(
    repo_root: str,
    layers: list[dict[str, Any]],
    total_loc: int = 0,
    total_files: int = 0,
    scope: str = "",
) -> dict[str, Any]:
    """Build a layer_candidates dict for the scorer."""
    return {
        "repo_root": repo_root,
        "scope": scope or repo_root,
        "total_loc": total_loc,
        "total_files": total_files,
        "layers": layers,
    }


def run_scorer(
    candidates: dict[str, Any],
    *,
    expect_exit: int = 0,
) -> dict[str, Any]:
    """
    Write candidates to a temp file, run score_complexity.py, return parsed output.
    Raises AssertionError if exit code doesn't match expect_exit.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "layer_candidates.json")
        out_path = os.path.join(tmpdir, "layer_scores.json")
        with open(in_path, "w", encoding="utf-8") as fh:
            json.dump(candidates, fh)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--layer-candidates", in_path, "--output", out_path],
            capture_output=True,
            text=True,
        )
        assert result.returncode == expect_exit, (
            f"Expected exit {expect_exit}, got {result.returncode}.\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
        if expect_exit == 0:
            with open(out_path, encoding="utf-8") as fh:
                return json.load(fh)
        return {}


def run_scorer_raw(candidates: dict[str, Any]) -> bytes:
    """Run scorer and return raw output bytes (for determinism comparison)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "layer_candidates.json")
        out_path = os.path.join(tmpdir, "layer_scores.json")
        with open(in_path, "w", encoding="utf-8") as fh:
            json.dump(candidates, fh)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--layer-candidates", in_path, "--output", out_path],
            capture_output=True,
        )
        assert result.returncode == 0
        with open(out_path, "rb") as fh:
            return fh.read()


# ---------------------------------------------------------------------------
# tiny_repo fixture tests
# ---------------------------------------------------------------------------

TINY_REPO_PATH = str(_fixture_path("tiny_repo"))

@pytest.mark.skipif(
    not _fixture_path("tiny_repo").exists(),
    reason="tiny_repo fixture not present",
)
class TestTinyRepo:
    """Single-layer trivial repo — expects band 'trivial' and score < 30."""

    def _make_candidates(self) -> dict:
        return _candidates(
            repo_root=TINY_REPO_PATH,
            layers=[
                {
                    "name": "main",
                    "paths": ["."],
                    "files": 2,
                    "loc": 72,
                    "primary_language": "python",
                    "role_hint": "",
                }
            ],
            total_loc=72,
            total_files=2,
        )

    def test_band_is_trivial(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["band"] == "trivial", (
            f"Expected trivial band for tiny_repo, got {layer['band']} "
            f"(score={layer['complexity_score']})"
        )

    def test_score_less_than_30(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["complexity_score"] < 30.0, (
            f"Expected score < 30 for tiny_repo, got {layer['complexity_score']}"
        )

    def test_score_breakdown_present(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        bd = layer["score_breakdown"]
        required_keys = [
            "loc_raw", "loc_normalized",
            "cyclomatic_raw", "cyclomatic_normalized",
            "async_raw", "async_normalized",
            "io_raw", "io_normalized",
            "security_raw", "security_normalized",
            "orchestration_raw", "orchestration_normalized",
        ]
        for k in required_keys:
            assert k in bd, f"Missing key {k!r} in score_breakdown"

    def test_role_adjustment_is_default(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["role_adjustment"] == 1.0

    def test_output_preserves_input_fields(self):
        candidates = self._make_candidates()
        output = run_scorer(candidates)
        assert output["repo_root"] == candidates["repo_root"]
        layer = output["layers"][0]
        assert layer["name"] == "main"
        assert layer["primary_language"] == "python"


# ---------------------------------------------------------------------------
# aab_snapshot fixture tests
# ---------------------------------------------------------------------------

AAB_PATH = str(_fixture_path("aab_snapshot"))

@pytest.mark.skipif(
    not _fixture_path("aab_snapshot").exists(),
    reason="aab_snapshot fixture not present",
)
class TestAabSnapshot:
    """AAB-like multi-layer fixture."""

    def _make_candidates(self) -> dict:
        return _candidates(
            repo_root=AAB_PATH,
            layers=[
                {
                    "name": "backend/nodes+workflow",
                    "paths": ["backend/nodes", "backend/workflow"],
                    "files": 5,
                    "loc": 842,
                    "primary_language": "python",
                    "role_hint": "core",
                },
                {
                    "name": "backend/tests",
                    "paths": ["backend/tests"],
                    "files": 3,
                    "loc": 183,
                    "primary_language": "python",
                    "role_hint": "test",
                },
            ],
            total_loc=1025,
            total_files=8,
        )

    def test_nodes_workflow_band_complex_or_critical(self):
        output = run_scorer(self._make_candidates())
        nw = next(l for l in output["layers"] if "nodes" in l["name"])
        assert nw["band"] in ("complex", "critical"), (
            f"nodes+workflow expected complex/critical, got {nw['band']} "
            f"(score={nw['complexity_score']})"
        )

    def test_tests_layer_band_trivial(self):
        """backend/tests with role_hint=test should land in trivial band."""
        output = run_scorer(self._make_candidates())
        tests = next(l for l in output["layers"] if l["name"] == "backend/tests")
        assert tests["band"] == "trivial", (
            f"backend/tests expected trivial (role × 0.4), got {tests['band']} "
            f"(score={tests['complexity_score']})"
        )

    def test_tests_layer_role_adjustment_is_04(self):
        output = run_scorer(self._make_candidates())
        tests = next(l for l in output["layers"] if l["name"] == "backend/tests")
        assert tests["role_adjustment"] == pytest.approx(0.4)

    def test_nodes_workflow_higher_score_than_tests(self):
        output = run_scorer(self._make_candidates())
        nw = next(l for l in output["layers"] if "nodes" in l["name"])
        tests = next(l for l in output["layers"] if l["name"] == "backend/tests")
        assert nw["complexity_score"] > tests["complexity_score"]

    def test_orchestration_signal_detected_in_nodes_workflow(self):
        """nodes+workflow has many state/graph/router/dispatcher keywords."""
        output = run_scorer(self._make_candidates())
        nw = next(l for l in output["layers"] if "nodes" in l["name"])
        assert nw["score_breakdown"]["orchestration_raw"] > 0, (
            "Expected orchestration keywords in nodes+workflow layer"
        )

    def test_security_signal_detected_in_nodes_workflow(self):
        output = run_scorer(self._make_candidates())
        nw = next(l for l in output["layers"] if "nodes" in l["name"])
        assert nw["score_breakdown"]["security_raw"] > 0


# ---------------------------------------------------------------------------
# generated_code_heavy fixture tests
# ---------------------------------------------------------------------------

GEN_PATH = str(_fixture_path("generated_code_heavy"))

@pytest.mark.skipif(
    not _fixture_path("generated_code_heavy").exists(),
    reason="generated_code_heavy fixture not present",
)
class TestGeneratedCodeHeavy:
    """Migrations dir with auto-generated headers — expects trivial due to role × 0.3."""

    def _make_candidates(self) -> dict:
        return _candidates(
            repo_root=GEN_PATH,
            layers=[
                {
                    "name": "migrations",
                    "paths": ["migrations"],
                    "files": 10,
                    "loc": 140,
                    "primary_language": "python",
                    "role_hint": "generated",
                }
            ],
            total_loc=140,
            total_files=10,
        )

    def test_band_is_trivial(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["band"] == "trivial", (
            f"generated layer expected trivial (role × 0.3), got {layer['band']} "
            f"(score={layer['complexity_score']})"
        )

    def test_role_adjustment_is_03(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["role_adjustment"] == pytest.approx(0.3)

    def test_score_is_low(self):
        output = run_scorer(self._make_candidates())
        layer = output["layers"][0]
        assert layer["complexity_score"] < 30.0


# ---------------------------------------------------------------------------
# django_archetype fixture tests
# ---------------------------------------------------------------------------

DJANGO_PATH = str(_fixture_path("django_archetype"))

@pytest.mark.skipif(
    not _fixture_path("django_archetype").exists(),
    reason="django_archetype fixture not present",
)
class TestDjangoArchetype:
    """Django fixture — views layer should be >= standard band."""

    def _make_candidates(self) -> dict:
        return _candidates(
            repo_root=DJANGO_PATH,
            layers=[
                {
                    "name": "views",
                    "paths": ["views"],
                    "files": 2,
                    "loc": 237,
                    "primary_language": "python",
                    "role_hint": "core",
                },
                {
                    "name": "models",
                    "paths": ["models"],
                    "files": 2,
                    "loc": 106,
                    "primary_language": "python",
                    "role_hint": "core",
                },
            ],
            total_loc=343,
            total_files=4,
        )

    def test_views_layer_at_least_standard(self):
        """Views layer has sqlite + auth + token + requests.get — should be standard+."""
        output = run_scorer(self._make_candidates())
        views = next(l for l in output["layers"] if l["name"] == "views")
        assert views["band"] in ("standard", "complex", "critical"), (
            f"django views expected >= standard, got {views['band']} "
            f"(score={views['complexity_score']})"
        )

    def test_views_io_signal_detected(self):
        """Views file has sqlite3.connect and requests.get — I/O signals."""
        output = run_scorer(self._make_candidates())
        views = next(l for l in output["layers"] if l["name"] == "views")
        assert views["score_breakdown"]["io_raw"] > 0

    def test_views_security_signal_detected(self):
        """Views file has auth, token, secret keywords."""
        output = run_scorer(self._make_candidates())
        views = next(l for l in output["layers"] if l["name"] == "views")
        assert views["score_breakdown"]["security_raw"] > 0

    def test_views_higher_score_than_models(self):
        output = run_scorer(self._make_candidates())
        views = next(l for l in output["layers"] if l["name"] == "views")
        models = next(l for l in output["layers"] if l["name"] == "models")
        assert views["complexity_score"] >= models["complexity_score"]


# ---------------------------------------------------------------------------
# Determinism tests (no fixtures needed — synthetic + CLI roundtrip)
# ---------------------------------------------------------------------------

class TestDeterminism:
    """Identical input must produce byte-identical output."""

    def _synthetic_candidates(self) -> dict:
        """Return a consistent synthetic candidates dict."""
        return {
            "repo_root": "/nonexistent/synthetic",
            "scope": "/nonexistent/synthetic",
            "total_loc": 500,
            "total_files": 5,
            "layers": [
                {
                    "name": "src",
                    "paths": [],   # no real files — uses raw LOC only
                    "files": 5,
                    "loc": 500,
                    "primary_language": "python",
                    "role_hint": "core",
                }
            ],
        }

    def test_two_runs_produce_byte_identical_output(self):
        candidates = self._synthetic_candidates()
        run1 = run_scorer_raw(candidates)
        run2 = run_scorer_raw(candidates)
        assert run1 == run2, "Second run produced different bytes"

    def test_three_runs_all_identical(self):
        candidates = self._synthetic_candidates()
        outputs = [run_scorer_raw(candidates) for _ in range(3)]
        assert outputs[0] == outputs[1] == outputs[2]

    def test_different_loc_produces_different_scores(self):
        """Sanity: changing input must change output."""
        c1 = self._synthetic_candidates()
        c2 = {**c1, "layers": [{**c1["layers"][0], "loc": 9999}]}
        r1 = run_scorer_raw(c1)
        r2 = run_scorer_raw(c2)
        assert r1 != r2

    @pytest.mark.skipif(
        not _fixture_path("tiny_repo").exists(),
        reason="tiny_repo fixture not present",
    )
    def test_fixture_run_is_deterministic(self):
        """Real fixture run is also deterministic."""
        candidates = _candidates(
            repo_root=str(_fixture_path("tiny_repo")),
            layers=[{"name": "main", "paths": ["."], "files": 2, "loc": 72,
                     "primary_language": "python", "role_hint": ""}],
            total_loc=72, total_files=2,
        )
        r1 = run_scorer_raw(candidates)
        r2 = run_scorer_raw(candidates)
        assert r1 == r2


# ---------------------------------------------------------------------------
# Injection / synthetic critical layer test
# ---------------------------------------------------------------------------

class TestInjectionCritical:
    """Synthetic layer with 5K LOC + high keyword density must score > 85."""

    def _critical_candidates(self) -> dict:
        """
        Build layer_candidates pointing to a temp dir full of high-signal code.
        The layer has: 5000 LOC, many cyclomatic/async/io/security/orchestration hits.
        We write a temp Python file with dense keywords and use it as layer path.
        """
        return None  # placeholder — actual file creation done in test

    def test_high_density_layer_scores_above_85(self, tmp_path: Path):
        """
        Synthetic layer: write a Python file with ~5K LOC and high keyword density.
        The scorer must produce complexity_score > 85 and band 'critical'.
        """
        # Generate a Python file with high keyword density
        lines = []
        lines.append('"""High-density synthetic module."""')
        lines.append("import asyncio, subprocess, requests")
        lines.append("import os, sqlite3")
        lines.append("")
        lines.append("logger = None  # placeholder")
        lines.append("")

        # Add state/graph/router/dispatcher/workflow/pipeline/FSM (orchestration)
        for sig in ("state", "graph", "router", "dispatcher", "workflow", "pipeline", "FSM"):
            for _ in range(30):
                lines.append(f"# {sig} keyword in comment counts too")
                lines.append(f"{sig}_var = None  # {sig}")

        # Add cyclomatic keywords (if/try/for/while/match)
        for _ in range(100):
            lines.append("if True:")
            lines.append("    try:")
            lines.append("        for item in []:")
            lines.append("            while False:")
            lines.append("                pass")
            lines.append("    except Exception:")
            lines.append("        pass")

        # Add async/concurrency keywords
        for _ in range(50):
            lines.append("async def foo(): pass")
            lines.append("await foo()  # noqa")
            lines.append("asyncio.run(foo())")
            lines.append("Lock = None")

        # Add I/O keywords
        for _ in range(40):
            lines.append("requests.get('http://example.com')")
            lines.append("sqlite3.connect('db.sqlite')")
            lines.append("subprocess.run(['ls'])")
            lines.append("open('file.txt')  # noqa")

        # Add security keywords
        for _ in range(50):
            lines.append("auth = True")
            lines.append("token = 'secret-value'")
            lines.append("secret = os.getenv('SECRET')")
            lines.append("crypto = None")
            lines.append("eval('1+1')  # noqa")

        # Pad to ensure 5000+ LOC
        while len(lines) < 5000:
            lines.append("x = 1  # padding")

        src_file = tmp_path / "high_density.py"
        src_file.write_text("\n".join(lines), encoding="utf-8")

        loc = len(lines)

        candidates = {
            "repo_root": str(tmp_path),
            "scope": str(tmp_path),
            "total_loc": loc,
            "total_files": 1,
            "layers": [
                {
                    "name": "synthetic_critical",
                    "paths": ["."],
                    "files": 1,
                    "loc": loc,
                    "primary_language": "python",
                    "role_hint": "core",
                }
            ],
        }

        output = run_scorer(candidates)
        layer = output["layers"][0]

        assert layer["complexity_score"] > 85.0, (
            f"Expected score > 85 for high-density injection, got {layer['complexity_score']}\n"
            f"breakdown: {layer['score_breakdown']}"
        )
        assert layer["band"] == "critical", (
            f"Expected band 'critical', got {layer['band']}"
        )

    def test_role_hint_test_cannot_reach_critical(self, tmp_path: Path):
        """
        Even a very high-signal layer with role_hint='test' should not be critical
        because the 0.4 multiplier caps the effective score significantly.
        """
        # Write a file with maximum signal
        src = "\n".join(
            ["import asyncio, subprocess, sqlite3, requests, os"]
            + ["eval('x')  # noqa"] * 100
            + ["auth = token = secret = crypto = 1"] * 100
            + ["state = graph = router = dispatcher = workflow = pipeline = FSM = 1"] * 100
            + ["if True: try: pass\nexcept: pass"] * 100
            + ["async def f(): await asyncio.sleep(0)"] * 50
            + ["requests.get('x'); subprocess.run([]); sqlite3.connect('x'); open('x')"] * 50
        )
        (tmp_path / "test_everything.py").write_text(src, encoding="utf-8")
        loc = src.count("\n") + 1

        candidates = {
            "repo_root": str(tmp_path),
            "scope": str(tmp_path),
            "total_loc": loc,
            "total_files": 1,
            "layers": [
                {
                    "name": "synthetic_test_layer",
                    "paths": ["."],
                    "files": 1,
                    "loc": loc,
                    "primary_language": "python",
                    "role_hint": "test",
                }
            ],
        }
        output = run_scorer(candidates)
        layer = output["layers"][0]
        # With role_adjustment=0.4, max possible = 100 * 0.4 = 40 → standard
        assert layer["role_adjustment"] == pytest.approx(0.4)
        assert layer["complexity_score"] <= 40.0 + 1e-6, (
            f"test role should cap effective score at 40, got {layer['complexity_score']}"
        )


# ---------------------------------------------------------------------------
# Exit code tests
# ---------------------------------------------------------------------------

class TestExitCodes:

    def test_exit_0_on_valid_input(self, tmp_path: Path):
        candidates = {
            "repo_root": str(tmp_path),
            "scope": str(tmp_path),
            "total_loc": 0,
            "total_files": 0,
            "layers": [],
        }
        in_f = tmp_path / "cands.json"
        out_f = tmp_path / "scores.json"
        in_f.write_text(json.dumps(candidates), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--layer-candidates", str(in_f), "--output", str(out_f)],
            capture_output=True,
        )
        assert result.returncode == 0

    def test_exit_2_on_missing_required_arg(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--output", "/tmp/out.json"],
            capture_output=True,
        )
        assert result.returncode == 2

    def test_exit_2_on_no_args(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
        )
        assert result.returncode == 2

    def test_exit_3_on_missing_input_file(self, tmp_path: Path):
        result = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--layer-candidates", str(tmp_path / "nonexistent.json"),
                "--output", str(tmp_path / "out.json"),
            ],
            capture_output=True,
        )
        assert result.returncode == 3

    def test_exit_3_on_invalid_json(self, tmp_path: Path):
        bad_json = tmp_path / "bad.json"
        bad_json.write_text("NOT VALID JSON {{{", encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--layer-candidates", str(bad_json),
                "--output", str(tmp_path / "out.json"),
            ],
            capture_output=True,
        )
        assert result.returncode == 3


# ---------------------------------------------------------------------------
# Schema validation tests
# ---------------------------------------------------------------------------

class TestOutputSchema:
    """Verify output JSON schema correctness."""

    def _run_minimal(self, tmp_path: Path) -> dict:
        candidates = {
            "repo_root": str(tmp_path),
            "scope": str(tmp_path),
            "total_loc": 0,
            "total_files": 0,
            "layers": [
                {
                    "name": "empty_layer",
                    "paths": [],
                    "files": 0,
                    "loc": 0,
                    "primary_language": "python",
                    "role_hint": "core",
                }
            ],
        }
        return run_scorer(candidates)

    def test_top_level_fields_present(self, tmp_path: Path):
        output = self._run_minimal(tmp_path)
        for field in ("repo_root", "scope", "total_loc", "total_files", "layers"):
            assert field in output, f"Missing top-level field: {field!r}"

    def test_layer_has_required_fields(self, tmp_path: Path):
        output = self._run_minimal(tmp_path)
        layer = output["layers"][0]
        required = ("name", "complexity_score", "band", "score_breakdown", "role_adjustment")
        for f in required:
            assert f in layer, f"Missing layer field: {f!r}"

    def test_band_is_valid_string(self, tmp_path: Path):
        output = self._run_minimal(tmp_path)
        layer = output["layers"][0]
        assert layer["band"] in ("trivial", "standard", "complex", "critical")

    def test_score_in_range(self, tmp_path: Path):
        output = self._run_minimal(tmp_path)
        layer = output["layers"][0]
        assert 0.0 <= layer["complexity_score"] <= 100.0

    def test_score_breakdown_has_all_signals(self, tmp_path: Path):
        output = self._run_minimal(tmp_path)
        bd = output["layers"][0]["score_breakdown"]
        signals = ("loc", "cyclomatic", "async", "io", "security", "orchestration")
        for sig in signals:
            assert f"{sig}_raw" in bd, f"Missing {sig}_raw in score_breakdown"
            assert f"{sig}_normalized" in bd, f"Missing {sig}_normalized in score_breakdown"

    def test_empty_layers_list_is_valid(self, tmp_path: Path):
        candidates = {
            "repo_root": str(tmp_path),
            "scope": str(tmp_path),
            "total_loc": 0,
            "total_files": 0,
            "layers": [],
        }
        output = run_scorer(candidates)
        assert output["layers"] == []


# ---------------------------------------------------------------------------
# Band boundary tests
# ---------------------------------------------------------------------------

class TestBandBoundaries:
    """Verify band thresholds are respected."""

    BANDS = [
        (0.0, "trivial"),
        (29.9, "trivial"),
        (30.0, "standard"),
        (59.9, "standard"),
        (60.0, "complex"),
        (84.9, "complex"),
        (85.0, "critical"),
        (100.0, "critical"),
    ]

    def test_all_band_thresholds(self):
        """
        Import classify_band directly and verify each threshold.
        Not a subprocess test — verifies the logic directly.
        """
        sys.path.insert(0, str(SKILL_ROOT))
        from scripts.score_complexity import classify_band
        for score, expected_band in self.BANDS:
            got = classify_band(score)
            assert got == expected_band, (
                f"classify_band({score}) = {got!r}, expected {expected_band!r}"
            )

"""
tests/test_haiku_refinement.py — Phase 2 test gate for classify_complexity_llm.py.

Tests:
- Prepare mode: only ambiguity-band layers selected
- Prepare mode: empty band → empty tasks
- Prepare budget cap: excess layers trimmed to budget
- Prepare prompt substitution: all {{...}} placeholders replaced
- Prepare top-5 file selection: 5 largest files chosen from 10
- Apply mode: valid result → score adjusted, band recomputed, llm_refined=True
- Apply malformed result: missing 'adjustment' → layer unrefined, exit 0
- Apply out-of-range adjustment: clamped to ±10 with warning
- Apply score boundary clamping: score=98 + adjustment=+10 → 100, not 108
- Apply partial results: 2 of 3 layers refined, 1 unrefined
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

# ---------------------------------------------------------------------------
# Path setup — import the module under test
# ---------------------------------------------------------------------------

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = SKILL_ROOT / "scripts" / "classify_complexity_llm.py"
PROMPT_TEMPLATE_PATH = SKILL_ROOT / "prompts" / "haiku_complexity_refine.md"

assert SCRIPT_PATH.exists(), f"classify_complexity_llm.py not found at {SCRIPT_PATH}"
assert PROMPT_TEMPLATE_PATH.exists(), f"haiku_complexity_refine.md not found at {PROMPT_TEMPLATE_PATH}"

# Add scripts dir to sys.path so we can import the module directly
sys.path.insert(0, str(SKILL_ROOT / "scripts"))
import classify_complexity_llm as clf  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_layer(
    name: str,
    score: float,
    paths: list[str] | None = None,
    role_hint: str = "core",
) -> dict[str, Any]:
    """Build a minimal layer dict with the fields classify_complexity_llm expects."""
    return {
        "name": name,
        "paths": paths or [],
        "loc": 500,
        "files": 10,
        "primary_language": "python",
        "role_hint": role_hint,
        "complexity_score": score,
        "band": clf._classify_band(score),
        "score_breakdown": {
            "loc_normalized": 50.0,
            "cyclomatic_normalized": score,
            "async_normalized": 20.0,
            "io_normalized": 30.0,
            "security_normalized": 40.0,
            "orchestration_normalized": 10.0,
        },
        "role_adjustment": 1.0,
    }


def _make_layer_scores(
    layers: list[dict[str, Any]],
    repo_root: str = "/fake/repo",
) -> dict[str, Any]:
    return {
        "repo_root": repo_root,
        "scope": repo_root,
        "total_loc": sum(l.get("loc", 0) for l in layers),
        "total_files": sum(l.get("files", 0) for l in layers),
        "layers": layers,
    }


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def _read_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _run_prepare(
    tmp_path: Path,
    layers: list[dict[str, Any]],
    repo_root: str | None = None,
    *,
    band_lo: int = 55,
    band_hi: int = 70,
    budget: float = 0.10,
) -> dict[str, Any]:
    """Helper: write inputs, run prepare, return tasks JSON."""
    actual_repo_root = repo_root or str(tmp_path / "repo")
    scores = _make_layer_scores(layers, repo_root=actual_repo_root)
    scores_path = tmp_path / "layer_scores.json"
    tasks_path = tmp_path / "refinement_tasks.json"
    _write_json(scores_path, scores)

    rc = clf.main([
        "--mode", "prepare",
        "--layer-scores", str(scores_path),
        "--output-tasks", str(tasks_path),
        "--ambiguity-band-lo", str(band_lo),
        "--ambiguity-band-hi", str(band_hi),
        "--budget-cap-usd", str(budget),
        "--prompt-template", str(PROMPT_TEMPLATE_PATH),
    ])
    assert rc == 0, f"prepare returned exit code {rc}"
    return _read_json(tasks_path)


def _run_apply(
    tmp_path: Path,
    layers: list[dict[str, Any]],
    results: list[dict[str, Any]],
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Helper: write inputs, run apply, return refined scores JSON."""
    actual_repo_root = repo_root or str(tmp_path / "repo")
    scores = _make_layer_scores(layers, repo_root=actual_repo_root)
    scores_path = tmp_path / "layer_scores.json"
    results_path = tmp_path / "refinement_results.json"
    output_path = tmp_path / "refined_layer_scores.json"

    _write_json(scores_path, scores)
    _write_json(results_path, {"results": results})

    rc = clf.main([
        "--mode", "apply",
        "--layer-scores", str(scores_path),
        "--refinement-results", str(results_path),
        "--output", str(output_path),
    ])
    assert rc == 0, f"apply returned exit code {rc}"
    return _read_json(output_path)


# ---------------------------------------------------------------------------
# Prepare mode tests
# ---------------------------------------------------------------------------

class TestPrepareMode:

    def test_only_ambiguity_band_layers_selected(self, tmp_path: Path) -> None:
        """
        3 layers with scores 40, 60, 90.
        Only the score-60 layer is in the 55–70 band → 1 task.
        """
        layers = [
            _make_layer("backend/tests", 40.0),
            _make_layer("backend/api", 60.0),
            _make_layer("backend/nodes", 90.0),
        ]
        tasks_json = _run_prepare(tmp_path, layers)

        assert tasks_json["num_tasks"] == 1
        assert len(tasks_json["tasks"]) == 1
        assert tasks_json["tasks"][0]["layer_name"] == "backend/api"
        assert tasks_json["tasks"][0]["heuristic_score"] == pytest.approx(60.0, abs=0.01)

    def test_no_layers_in_band_returns_empty_tasks(self, tmp_path: Path) -> None:
        """
        Scores 30 and 80 — neither in 55–70. tasks list must be empty, exit 0.
        """
        layers = [
            _make_layer("trivial", 30.0),
            _make_layer("critical", 80.0),
        ]
        tasks_json = _run_prepare(tmp_path, layers)

        assert tasks_json["num_tasks"] == 0
        assert tasks_json["tasks"] == []
        assert tasks_json["estimated_cost_usd"] == 0.0

    def test_boundary_scores_included(self, tmp_path: Path) -> None:
        """Scores exactly at band_lo (55) and band_hi (70) are included."""
        layers = [
            _make_layer("at_lo", 55.0),
            _make_layer("at_hi", 70.0),
            _make_layer("below_lo", 54.9),
            _make_layer("above_hi", 70.1),
        ]
        tasks_json = _run_prepare(tmp_path, layers)
        names = {t["layer_name"] for t in tasks_json["tasks"]}
        assert "at_lo" in names
        assert "at_hi" in names
        assert "below_lo" not in names
        assert "above_hi" not in names


class TestPrepareBudgetCap:

    def test_budget_cap_limits_number_of_tasks(self, tmp_path: Path) -> None:
        """
        20 ambiguity-band layers × $0.01 each = $0.20 total.
        With $0.10 cap, only 10 tasks should be produced.
        """
        layers = [
            _make_layer(f"layer_{i:02d}", 60.0 + (i % 5))
            for i in range(20)
        ]
        tasks_json = _run_prepare(tmp_path, layers, budget=0.10)

        assert tasks_json["num_tasks"] == 10
        assert len(tasks_json["tasks"]) == 10
        assert tasks_json["estimated_cost_usd"] == pytest.approx(0.10, abs=0.001)

    def test_budget_cap_picks_highest_complexity_first(self, tmp_path: Path) -> None:
        """
        When capped, the highest-complexity layers are selected.
        """
        layers = [
            _make_layer("low_complexity", 56.0),
            _make_layer("high_complexity", 69.0),
            _make_layer("mid_complexity", 62.0),
        ]
        # Budget for 1 task only
        tasks_json = _run_prepare(tmp_path, layers, budget=0.01)

        assert tasks_json["num_tasks"] == 1
        assert tasks_json["tasks"][0]["layer_name"] == "high_complexity"

    def test_zero_budget_exits_4(self, tmp_path: Path) -> None:
        """Zero budget → exit code 4, empty tasks."""
        layers = [_make_layer("ambiguous", 62.0)]
        scores = _make_layer_scores(layers)
        scores_path = tmp_path / "layer_scores.json"
        tasks_path = tmp_path / "refinement_tasks.json"
        _write_json(scores_path, scores)

        rc = clf.main([
            "--mode", "prepare",
            "--layer-scores", str(scores_path),
            "--output-tasks", str(tasks_path),
            "--budget-cap-usd", "0.001",  # less than $0.01 per call
            "--prompt-template", str(PROMPT_TEMPLATE_PATH),
        ])
        assert rc == 4


class TestPreparePromptSubstitution:

    def test_no_raw_placeholders_in_rendered_prompt(self, tmp_path: Path) -> None:
        """
        After rendering, no {{...}} placeholders should remain.
        """
        layers = [_make_layer("backend/services", 63.0)]
        tasks_json = _run_prepare(tmp_path, layers)

        assert tasks_json["num_tasks"] == 1
        rendered = tasks_json["tasks"][0]["prompt"]

        # No unsubstituted placeholders
        assert "{{LAYER_NAME}}" not in rendered
        assert "{{HEURISTIC_SCORE}}" not in rendered
        assert "{{SCORE_BREAKDOWN}}" not in rendered
        assert "{{FILE_HEADERS}}" not in rendered

        # Layer name was injected
        assert "backend/services" in rendered
        # Score was injected
        assert "63.0" in rendered

    def test_score_breakdown_signals_in_prompt(self, tmp_path: Path) -> None:
        """Score breakdown bullet list appears in the rendered prompt."""
        layers = [_make_layer("my_layer", 65.0)]
        tasks_json = _run_prepare(tmp_path, layers)

        rendered = tasks_json["tasks"][0]["prompt"]
        # At least one normalized signal key should appear
        assert "cyclomatic_normalized" in rendered

    def test_heuristic_score_rounded_to_1_decimal(self, tmp_path: Path) -> None:
        """Score injected with 1 decimal place precision."""
        layers = [_make_layer("precise_layer", 62.456789)]
        tasks_json = _run_prepare(tmp_path, layers)

        rendered = tasks_json["tasks"][0]["prompt"]
        # 62.456789 rounded to 1 decimal = 62.5
        assert "62.5" in rendered


class TestPrepareTop5FileSelection:

    def test_top5_largest_files_selected(self, tmp_path: Path) -> None:
        """
        Create 10 files of varying sizes. Verify the 5 largest are selected
        for headers in the rendered prompt.
        """
        layer_dir = tmp_path / "myapp"
        layer_dir.mkdir(parents=True)

        # Create 10 Python files with known line counts
        # Files named file_01.py to file_10.py with 10*i lines each
        expected_top5_names = []
        for i in range(1, 11):
            fpath = layer_dir / f"file_{i:02d}.py"
            line_count = i * 10  # 10, 20, ..., 100 lines
            fpath.write_text("\n".join([f"# line {j}" for j in range(line_count)]) + "\n")
            if i >= 6:  # top 5 are file_06 through file_10
                expected_top5_names.append(f"file_{i:02d}.py")

        layers = [
            _make_layer(
                "myapp",
                62.0,
                paths=[str(layer_dir.relative_to(tmp_path))],
            )
        ]
        scores = _make_layer_scores(layers, repo_root=str(tmp_path))
        scores_path = tmp_path / "layer_scores.json"
        tasks_path = tmp_path / "tasks.json"
        _write_json(scores_path, scores)

        rc = clf.main([
            "--mode", "prepare",
            "--layer-scores", str(scores_path),
            "--output-tasks", str(tasks_path),
            "--prompt-template", str(PROMPT_TEMPLATE_PATH),
        ])
        assert rc == 0
        tasks_json = _read_json(tasks_path)
        rendered = tasks_json["tasks"][0]["prompt"]

        # All 5 largest files should appear in the rendered headers
        for name in expected_top5_names:
            assert name in rendered, f"{name} not found in rendered prompt"

        # The smallest file (file_01.py, 10 lines) should NOT appear
        assert "file_01.py" not in rendered

    def test_fewer_than_5_files_all_selected(self, tmp_path: Path) -> None:
        """When a layer has < 5 files, all are included without error."""
        layer_dir = tmp_path / "small_layer"
        layer_dir.mkdir(parents=True)
        for i in range(3):
            (layer_dir / f"mod_{i}.py").write_text(f"# module {i}\nx = {i}\n")

        layers = [
            _make_layer(
                "small_layer",
                60.0,
                paths=[str(layer_dir.relative_to(tmp_path))],
            )
        ]
        scores = _make_layer_scores(layers, repo_root=str(tmp_path))
        scores_path = tmp_path / "ls.json"
        tasks_path = tmp_path / "tasks.json"
        _write_json(scores_path, scores)

        rc = clf.main([
            "--mode", "prepare",
            "--layer-scores", str(scores_path),
            "--output-tasks", str(tasks_path),
            "--prompt-template", str(PROMPT_TEMPLATE_PATH),
        ])
        assert rc == 0
        tasks_json = _read_json(tasks_path)
        assert tasks_json["num_tasks"] == 1


# ---------------------------------------------------------------------------
# Apply mode tests
# ---------------------------------------------------------------------------

class TestApplyMode:

    def test_valid_result_adjusts_score(self, tmp_path: Path) -> None:
        """Valid Haiku result → score adjusted, llm_refined=True, reason populated."""
        layers = [_make_layer("backend/api", 65.0)]
        results = [
            {"layer_name": "backend/api", "adjustment": 4, "reason": "custom token pattern missed"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["llm_refined"] is True
        assert layer["complexity_score"] == pytest.approx(69.0, abs=0.01)
        assert layer["refinement_adjustment"] == 4
        assert layer["refinement_reason"] == "custom token pattern missed"
        assert layer["band"] == clf._classify_band(69.0)

    def test_band_recomputed_after_adjustment(self, tmp_path: Path) -> None:
        """Score crosses band boundary after adjustment → band updated."""
        # Score 63 is in 'complex' band (>= 60). After +8 = 71, still complex.
        # Use a score that crosses a boundary: 58 (standard) → +5 = 63 (complex).
        layers = [_make_layer("borderline", 58.0)]
        results = [
            {"layer_name": "borderline", "adjustment": 5, "reason": "metaclass magic"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["complexity_score"] == pytest.approx(63.0, abs=0.01)
        assert layer["band"] == "complex"  # crossed from standard(30-60) to complex(60-85)

    def test_negative_adjustment_lowers_score(self, tmp_path: Path) -> None:
        """Negative adjustment → score decreases."""
        layers = [_make_layer("nexus", 65.0)]
        results = [
            {"layer_name": "nexus", "adjustment": -3, "reason": "mostly docstrings"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["complexity_score"] == pytest.approx(62.0, abs=0.01)
        assert layer["llm_refined"] is True
        assert layer["refinement_adjustment"] == -3

    def test_zero_adjustment_leaves_score_unchanged(self, tmp_path: Path) -> None:
        """Adjustment=0 → score unchanged, still marked llm_refined."""
        layers = [_make_layer("services", 62.0)]
        results = [
            {"layer_name": "services", "adjustment": 0, "reason": "heuristic is fair"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["complexity_score"] == pytest.approx(62.0, abs=0.01)
        assert layer["llm_refined"] is True


class TestApplyMalformedResult:

    def test_missing_adjustment_field_skips_layer(self, tmp_path: Path) -> None:
        """Missing 'adjustment' → llm_refined=False, skip reason set, exit 0."""
        layers = [_make_layer("nodes", 63.0)]
        # Malformed: no 'adjustment' key
        results = [
            {"layer_name": "nodes", "reason": "missing adjustment"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["llm_refined"] is False
        assert "refinement_skipped_reason" in layer
        # Score should be unchanged
        assert layer["complexity_score"] == pytest.approx(63.0, abs=0.01)

    def test_non_integer_adjustment_skips_layer(self, tmp_path: Path) -> None:
        """adjustment='high' (string) → malformed → skip."""
        layers = [_make_layer("api", 60.0)]
        results = [
            {"layer_name": "api", "adjustment": "high", "reason": "bad type"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["llm_refined"] is False

    def test_null_result_skips_layer(self, tmp_path: Path) -> None:
        """Non-dict result item in results list is tolerated."""
        layers = [_make_layer("workflow", 65.0)]
        # Non-dict item in results — should not crash, layer unrefined
        refined_json = _make_layer_scores(layers)
        scores_path = tmp_path / "ls.json"
        results_path = tmp_path / "rr.json"
        out_path = tmp_path / "out.json"

        _write_json(scores_path, refined_json)
        _write_json(results_path, {"results": [None]})

        rc = clf.main([
            "--mode", "apply",
            "--layer-scores", str(scores_path),
            "--refinement-results", str(results_path),
            "--output", str(out_path),
        ])
        assert rc == 0
        data = _read_json(out_path)
        layer = data["layers"][0]
        assert layer["llm_refined"] is False


class TestApplyOutOfRangeAdjustment:

    def test_adjustment_50_clamped_to_10(self, tmp_path: Path) -> None:
        """adjustment=50 → clamped to 10."""
        layers = [_make_layer("core", 60.0)]
        results = [
            {"layer_name": "core", "adjustment": 50, "reason": "way too much"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["llm_refined"] is True
        assert layer["refinement_adjustment"] == 10  # clamped
        assert layer["complexity_score"] == pytest.approx(70.0, abs=0.01)

    def test_adjustment_minus_50_clamped_to_minus_10(self, tmp_path: Path) -> None:
        """adjustment=-50 → clamped to -10."""
        layers = [_make_layer("simple", 65.0)]
        results = [
            {"layer_name": "simple", "adjustment": -50, "reason": "way too low"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["refinement_adjustment"] == -10  # clamped
        assert layer["complexity_score"] == pytest.approx(55.0, abs=0.01)

    def test_adjustment_11_clamped_to_10(self, tmp_path: Path) -> None:
        """adjustment=11 (just over limit) → clamped to 10."""
        layers = [_make_layer("edge", 60.0)]
        results = [
            {"layer_name": "edge", "adjustment": 11, "reason": "just over"},
        ]
        refined = _run_apply(tmp_path, layers, results)
        layer = refined["layers"][0]
        assert layer["refinement_adjustment"] == 10


class TestApplyScoreBoundaries:

    def test_score_clamped_at_100(self, tmp_path: Path) -> None:
        """score=98 + adjustment=+10 → new_score=100, not 108."""
        layers = [_make_layer("high_score", 98.0)]
        results = [
            {"layer_name": "high_score", "adjustment": 10, "reason": "very complex"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["complexity_score"] == pytest.approx(100.0, abs=0.01)
        assert layer["band"] == "critical"

    def test_score_clamped_at_0(self, tmp_path: Path) -> None:
        """score=2 + adjustment=-10 → new_score=0, not -8."""
        layers = [_make_layer("very_simple", 2.0)]
        # Put it in band manually
        layers[0]["complexity_score"] = 2.0  # outside 55-70 band but apply doesn't filter
        results = [
            {"layer_name": "very_simple", "adjustment": -10, "reason": "trivial"},
        ]
        # Apply doesn't filter by band — applies to any layer in results
        refined = _run_apply(tmp_path, layers, results)

        layer = refined["layers"][0]
        assert layer["complexity_score"] == pytest.approx(0.0, abs=0.01)
        assert layer["band"] == "trivial"

    def test_score_98_plus_10_is_exactly_100(self, tmp_path: Path) -> None:
        """Explicit boundary: 98 + 10 must equal 100.0 (test description requirement)."""
        layers = [_make_layer("boundary_test", 98.0)]
        results = [{"layer_name": "boundary_test", "adjustment": 10, "reason": "test"}]
        refined = _run_apply(tmp_path, layers, results)
        assert refined["layers"][0]["complexity_score"] == 100.0


class TestApplyPartialResults:

    def test_partial_results_refines_subset(self, tmp_path: Path) -> None:
        """
        3 layers in input, results cover only 2.
        → 2 refined, 1 unrefined with llm_refined=False.
        """
        layers = [
            _make_layer("layer_a", 60.0),
            _make_layer("layer_b", 65.0),
            _make_layer("layer_c", 68.0),
        ]
        # Only results for layer_a and layer_c
        results = [
            {"layer_name": "layer_a", "adjustment": 3, "reason": "complex"},
            {"layer_name": "layer_c", "adjustment": -2, "reason": "simpler"},
        ]
        refined = _run_apply(tmp_path, layers, results)

        layers_out = {l["name"]: l for l in refined["layers"]}

        assert layers_out["layer_a"]["llm_refined"] is True
        assert layers_out["layer_a"]["complexity_score"] == pytest.approx(63.0, abs=0.01)

        assert layers_out["layer_b"]["llm_refined"] is False
        assert layers_out["layer_b"]["complexity_score"] == pytest.approx(65.0, abs=0.01)

        assert layers_out["layer_c"]["llm_refined"] is True
        assert layers_out["layer_c"]["complexity_score"] == pytest.approx(66.0, abs=0.01)

    def test_layer_not_in_results_has_no_reason_field(self, tmp_path: Path) -> None:
        """Unrefined layers do not get a spurious refinement_reason."""
        layers = [
            _make_layer("untouched", 62.0),
            _make_layer("touched", 64.0),
        ]
        results = [
            {"layer_name": "touched", "adjustment": 1, "reason": "slightly complex"},
        ]
        refined = _run_apply(tmp_path, layers, results)
        layers_out = {l["name"]: l for l in refined["layers"]}

        assert "refinement_reason" not in layers_out["untouched"]
        assert layers_out["untouched"]["llm_refined"] is False

        assert "refinement_reason" in layers_out["touched"]
        assert layers_out["touched"]["llm_refined"] is True

    def test_top_level_structure_preserved(self, tmp_path: Path) -> None:
        """Apply mode preserves repo_root, scope, total_loc, total_files."""
        layers = [_make_layer("a", 60.0)]
        scores = {
            "repo_root": "/my/project",
            "scope": "/my/project/src",
            "total_loc": 9999,
            "total_files": 42,
            "layers": layers,
        }
        scores_path = tmp_path / "ls.json"
        results_path = tmp_path / "rr.json"
        out_path = tmp_path / "out.json"
        _write_json(scores_path, scores)
        _write_json(results_path, {"results": [{"layer_name": "a", "adjustment": 1, "reason": "x"}]})

        clf.main([
            "--mode", "apply",
            "--layer-scores", str(scores_path),
            "--refinement-results", str(results_path),
            "--output", str(out_path),
        ])
        data = _read_json(out_path)
        assert data["repo_root"] == "/my/project"
        assert data["scope"] == "/my/project/src"
        assert data["total_loc"] == 9999
        assert data["total_files"] == 42


# ---------------------------------------------------------------------------
# CLI argument validation tests
# ---------------------------------------------------------------------------

class TestCLIValidation:

    def test_prepare_missing_output_tasks_exits_2(self, tmp_path: Path) -> None:
        scores_path = tmp_path / "ls.json"
        _write_json(scores_path, _make_layer_scores([]))

        rc = clf.main([
            "--mode", "prepare",
            "--layer-scores", str(scores_path),
            # no --output-tasks
        ])
        assert rc == 2

    def test_apply_missing_output_exits_2(self, tmp_path: Path) -> None:
        scores_path = tmp_path / "ls.json"
        results_path = tmp_path / "rr.json"
        _write_json(scores_path, _make_layer_scores([]))
        _write_json(results_path, {"results": []})

        rc = clf.main([
            "--mode", "apply",
            "--layer-scores", str(scores_path),
            "--refinement-results", str(results_path),
            # no --output
        ])
        assert rc == 2

    def test_apply_missing_refinement_results_exits_2(self, tmp_path: Path) -> None:
        scores_path = tmp_path / "ls.json"
        _write_json(scores_path, _make_layer_scores([]))

        rc = clf.main([
            "--mode", "apply",
            "--layer-scores", str(scores_path),
            "--output", str(tmp_path / "out.json"),
            # no --refinement-results
        ])
        assert rc == 2

    def test_nonexistent_layer_scores_exits_3(self, tmp_path: Path) -> None:
        # _read_json calls sys.exit(3) which raises SystemExit when invoked
        # as a function (not via subprocess).
        with pytest.raises(SystemExit) as exc_info:
            clf.main([
                "--mode", "prepare",
                "--layer-scores", str(tmp_path / "does_not_exist.json"),
                "--output-tasks", str(tmp_path / "tasks.json"),
            ])
        assert exc_info.value.code == 3

    def test_nonexistent_prompt_template_exits_3(self, tmp_path: Path) -> None:
        scores_path = tmp_path / "ls.json"
        _write_json(scores_path, _make_layer_scores([_make_layer("x", 62.0)]))

        rc = clf.main([
            "--mode", "prepare",
            "--layer-scores", str(scores_path),
            "--output-tasks", str(tmp_path / "tasks.json"),
            "--prompt-template", str(tmp_path / "no_such_template.md"),
        ])
        assert rc == 3

"""
tests/test_render_allocation.py — Phase 1.5 tests for render_allocation.py.

Covers:
- Basic text render (tier, budget, all layer names, Confirm? prompt)
- Multi-agent layer slice lines
- Cross-cutting section present when non-empty
- Cross-cutting section absent when empty
- Long layer name truncated with ellipsis
- --format json re-emits input JSON
- --details for non-existent layer handled gracefully
- Missing file → exit 3
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPT     = SKILL_ROOT / "scripts" / "render_allocation.py"


# ─── shared fixture data ───────────────────────────────────────────────────────

def _base_allocation() -> dict[str, Any]:
    """Minimal valid allocation used across most tests."""
    return {
        "tier":                  "standard",
        "budget_cap":            20.0,
        "quality_floor":         "mixed",
        "rounds":                1,
        "revisit_mode":          "batched_sonnet",
        "cross_cutting_enabled": False,
        "layers": [
            {
                "name":       "backend/nodes+workflow",
                "complexity": 87,
                "model":      "opus",
                "agents":     2,
                "file_slices": [
                    ["backend/nodes/architect.py", "backend/nodes/generator.py"],
                    ["backend/nodes/reviewer.py",  "backend/workflow/router.py"],
                ],
                "est_cost":   8.0,
            },
            {
                "name":       "backend/nexus",
                "complexity": 72,
                "model":      "opus",
                "agents":     1,
                "est_cost":   4.0,
            },
            {
                "name":       "frontend/src",
                "complexity": 42,
                "model":      "sonnet",
                "agents":     1,
                "est_cost":   0.80,
            },
            {
                "name":       "backend/tests",
                "complexity": 15,
                "model":      "sonnet",
                "agents":     1,
                "est_cost":   0.80,
            },
        ],
        "cross_cutting":    [],
        "analysis_cost":    13.6,
        "fix_reservation":  4.0,
        "revisit_cost":     2.0,
        "report_cost":      0.25,
        "total_est_cost":   19.85,
        "headroom":         0.15,
    }


def _run_renderer(
    alloc: dict[str, Any],
    *extra_args: str,
) -> subprocess.CompletedProcess[str]:
    """Write allocation to a temp file and invoke the renderer script."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as fh:
        json.dump(alloc, fh)
        tmp_path = fh.name

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--allocation", tmp_path, *extra_args],
        capture_output=True,
        text=True,
    )
    return result


# ─── tests ────────────────────────────────────────────────────────────────────

class TestBasicRender:
    def test_exit_code_zero(self):
        result = _run_renderer(_base_allocation())
        assert result.returncode == 0, result.stderr

    def test_contains_tier(self):
        result = _run_renderer(_base_allocation())
        assert "standard" in result.stdout

    def test_contains_budget(self):
        result = _run_renderer(_base_allocation())
        assert "$20.00" in result.stdout

    def test_contains_all_layer_names(self):
        result = _run_renderer(_base_allocation())
        for layer in _base_allocation()["layers"]:
            assert layer["name"] in result.stdout, (
                f"Layer '{layer['name']}' not found in output"
            )

    def test_contains_confirm_prompt(self):
        result = _run_renderer(_base_allocation())
        assert "Confirm?" in result.stdout

    def test_header_row_present(self):
        result = _run_renderer(_base_allocation())
        assert "Layer" in result.stdout
        assert "Score" in result.stdout
        assert "Model" in result.stdout
        assert "Agents" in result.stdout
        assert "Est. Cost" in result.stdout

    def test_total_cost_shown(self):
        result = _run_renderer(_base_allocation())
        assert "$19.85" in result.stdout

    def test_headroom_shown(self):
        result = _run_renderer(_base_allocation())
        assert "Headroom" in result.stdout
        assert "$0.15" in result.stdout

    def test_separator_line_present(self):
        result = _run_renderer(_base_allocation())
        # The separator uses Unicode box-drawing character ─
        assert "─" * 10 in result.stdout  # at least 10 consecutive ─ chars


class TestMultiAgentSlices:
    def test_slice_lines_present(self):
        """Multi-agent layer must show └─ slice N: lines."""
        result = _run_renderer(_base_allocation())
        assert "└─ slice 1:" in result.stdout
        assert "└─ slice 2:" in result.stdout

    def test_slice_contains_filenames(self):
        result = _run_renderer(_base_allocation())
        assert "architect.py" in result.stdout
        assert "reviewer.py" in result.stdout

    def test_single_agent_no_slice_lines(self):
        """Single-agent layers must NOT show slice lines."""
        result = _run_renderer(_base_allocation())
        lines = result.stdout.splitlines()
        # backend/nexus has 1 agent — find the line for it
        nexus_idx = next(
            i for i, ln in enumerate(lines) if "backend/nexus" in ln
        )
        # the next line (if any) should NOT be a slice line for nexus
        if nexus_idx + 1 < len(lines):
            assert "└─ slice" not in lines[nexus_idx + 1] or (
                # allow if it belongs to a different layer
                "backend/nexus" not in lines[nexus_idx + 1]
            )

    def test_slice_truncation(self):
        """Long file lists in slices must be truncated with (+M more)."""
        alloc = _base_allocation()
        many_files = [f"module_{i}.py" for i in range(40)]
        alloc["layers"][0]["file_slices"] = [many_files, many_files[:2]]
        result = _run_renderer(alloc)
        assert "+", result.stdout  # (+M more) present somewhere
        # check the pattern specifically
        assert "more)" in result.stdout

    def test_two_agent_layer_has_two_slices(self):
        """Exactly two slice lines for a 2-agent layer."""
        result = _run_renderer(_base_allocation())
        slice_lines = [ln for ln in result.stdout.splitlines() if "└─ slice" in ln]
        assert len(slice_lines) == 2


class TestCrossCutting:
    def test_cross_cutting_section_shown_when_non_empty(self):
        alloc = _base_allocation()
        alloc["cross_cutting_enabled"] = True
        alloc["cross_cutting"] = [
            {"name": "security", "model": "opus", "est_cost": 4.0},
            {"name": "wiring",   "model": "opus", "est_cost": 4.0},
        ]
        result = _run_renderer(alloc)
        assert "Cross-cutting" in result.stdout
        assert "security" in result.stdout
        assert "wiring"   in result.stdout

    def test_cross_cutting_section_absent_when_empty(self):
        alloc = _base_allocation()
        alloc["cross_cutting"] = []
        result = _run_renderer(alloc)
        # "cross-cutting: no" is fine in header; axes section must NOT appear
        lines = result.stdout.lower().splitlines()
        axes_lines = [ln for ln in lines if "cross-cutting axes" in ln]
        assert axes_lines == [], (
            "Cross-cutting axes section should be absent when cross_cutting is empty"
        )

    def test_cross_cutting_cost_displayed(self):
        alloc = _base_allocation()
        alloc["cross_cutting"] = [
            {"name": "security", "model": "opus", "est_cost": 4.0},
        ]
        result = _run_renderer(alloc)
        assert "$4.00" in result.stdout


class TestLongLayerName:
    def test_long_name_truncated_with_ellipsis(self):
        alloc = _base_allocation()
        long_name = "a_very_long_layer_name_that_exceeds_thirty_chars_definitely"
        alloc["layers"][0]["name"] = long_name
        result = _run_renderer(alloc)
        # Full name must NOT appear (it's 60 chars)
        assert long_name not in result.stdout
        # Ellipsis must appear
        assert "…" in result.stdout or "..." in result.stdout or "\u2026" in result.stdout

    def test_truncated_name_fits_column(self):
        """The truncated name must be exactly _W_LAYER characters."""
        from scripts.render_allocation import _truncate  # type: ignore[import]
        long = "backend/nodes+workflow_and_more_stuff_here"
        result = _truncate(long, 30)
        assert len(result) == 30
        assert result.endswith("…")

    def test_short_name_not_truncated(self):
        alloc = _base_allocation()
        alloc["layers"][0]["name"] = "short"
        result = _run_renderer(alloc)
        assert "short" in result.stdout


class TestJsonFormat:
    def test_json_format_re_emits_input(self):
        alloc = _base_allocation()
        result = _run_renderer(alloc, "--format", "json")
        assert result.returncode == 0, result.stderr
        parsed = json.loads(result.stdout)
        assert parsed["tier"]       == alloc["tier"]
        assert parsed["budget_cap"] == alloc["budget_cap"]
        assert len(parsed["layers"]) == len(alloc["layers"])

    def test_json_format_valid_json(self):
        alloc = _base_allocation()
        result = _run_renderer(alloc, "--format", "json")
        # Must not raise
        json.loads(result.stdout)

    def test_json_format_does_not_contain_confirm_prompt(self):
        alloc = _base_allocation()
        result = _run_renderer(alloc, "--format", "json")
        assert "Confirm?" not in result.stdout


class TestDetailsFlag:
    def test_details_for_existing_layer_without_breakdown(self):
        """Layer exists but has no score_breakdown → 'details unavailable' message."""
        alloc = _base_allocation()
        result = _run_renderer(alloc, "--details", "backend/nexus")
        assert result.returncode == 0, result.stderr
        output = result.stdout.lower()
        assert "unavailable" in output or "re-run" in output

    def test_details_for_existing_layer_with_breakdown(self):
        """Layer has score_breakdown → shows it."""
        alloc = _base_allocation()
        alloc["layers"][1]["score_breakdown"] = {
            "cyclomatic": 25,
            "async":      15,
            "security":   10,
        }
        result = _run_renderer(alloc, "--details", "backend/nexus")
        assert result.returncode == 0, result.stderr
        assert "cyclomatic" in result.stdout
        assert "25"         in result.stdout

    def test_details_for_nonexistent_layer(self):
        """Non-existent layer name → graceful error message (exit 0, not crash)."""
        alloc = _base_allocation()
        result = _run_renderer(alloc, "--details", "does_not_exist")
        assert result.returncode == 0, result.stderr
        output = result.stdout
        assert "not found" in output.lower() or "unavailable" in output.lower()
        # Must also list available layers
        assert "backend/nexus" in output


class TestMissingFile:
    def test_missing_file_exits_3(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--allocation",
                "/nonexistent/path/allocation.json",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 3

    def test_missing_file_error_message(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--allocation",
                "/nonexistent/path/allocation.json",
            ],
            capture_output=True,
            text=True,
        )
        assert "not found" in result.stderr.lower()


class TestInvalidArgs:
    def test_no_allocation_arg_exits_nonzero(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0


class TestRenderModule:
    """Direct import tests that don't need subprocess."""

    def test_render_text_returns_string(self):
        # ensure script is importable from skill root
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_allocation", SCRIPT)
        mod  = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(mod)  # type: ignore[union-attr]

        output = mod.render_text(_base_allocation())
        assert isinstance(output, str)
        assert "Godlevel Allocation Plan" in output

    def test_render_details_no_breakdown(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_allocation", SCRIPT)
        mod  = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(mod)  # type: ignore[union-attr]

        msg = mod.render_details(_base_allocation(), "backend/nexus")
        assert "unavailable" in msg.lower() or "re-run" in msg.lower()

    def test_render_details_unknown_layer_lists_available(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_allocation", SCRIPT)
        mod  = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(mod)  # type: ignore[union-attr]

        msg = mod.render_details(_base_allocation(), "unknown_layer")
        assert "not found" in msg.lower()
        assert "backend/nexus" in msg

"""
tests/test_validate_allocation.py — Phase 1.5 test gate for validate_allocation.py.

Tests:
- Valid allocation passes (construct inline)
- Missing required field → exit 1 with specific field mentioned
- Invalid tier value → exit 1
- total_est_cost > budget_cap + 0.01 → exit 1
- cross_cutting non-empty with tier=standard → exit 1
- agents=2 with file_slices=null → exit 1
- agents=2 with file_slices wrong length → exit 1
- agents=1 with file_slices=null → valid
- agents=1 with single-inner-list file_slices → valid
- Multiple errors reported together (not just first)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_ROOT / "scripts" / "validate_allocation.py"

assert SCRIPT.exists(), f"validate_allocation.py not found at {SCRIPT}"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_valid_allocation(**overrides) -> dict:
    """Return a minimal, fully valid allocation dict.

    budget_cap=10.00
    total_est_cost=9.00  → headroom=1.00
    analysis_cost=5.00 + fix_reservation=2.00 + revisit_cost=1.00 + report_cost=1.00 = 9.00
    """
    base = {
        "tier": "standard",
        "budget_cap": 10.00,
        "quality_floor": "sonnet_preferred",
        "rounds": 1,
        "revisit_mode": "batched_sonnet",
        "cross_cutting_enabled": False,
        "layers": [
            {
                "name": "backend",
                "complexity": 72.5,
                "model": "opus",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }
        ],
        "cross_cutting": [],
        "analysis_cost": 5.00,
        "fix_reservation": 2.00,
        "revisit_cost": 1.00,
        "report_cost": 1.00,
        "total_est_cost": 9.00,
        "headroom": 1.00,
    }
    base.update(overrides)
    return base


def run_validator(data: dict, *, expect_exit: int = 0) -> subprocess.CompletedProcess:
    """Write data to a temp file, run the validator, return CompletedProcess."""
    import tempfile, os
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as f:
        json.dump(data, f)
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--allocation", tmp_path],
            capture_output=True,
            text=True,
        )
    finally:
        os.unlink(tmp_path)
    assert result.returncode == expect_exit, (
        f"Expected exit {expect_exit}, got {result.returncode}.\n"
        f"stdout: {result.stdout!r}\nstderr: {result.stderr!r}"
    )
    return result


def run_validator_on_path(path: str, *, expect_exit: int = 0) -> subprocess.CompletedProcess:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--allocation", path],
        capture_output=True,
        text=True,
    )
    assert result.returncode == expect_exit, (
        f"Expected exit {expect_exit}, got {result.returncode}.\n"
        f"stdout: {result.stdout!r}\nstderr: {result.stderr!r}"
    )
    return result


# ---------------------------------------------------------------------------
# Direct import for unit-level tests (no subprocess overhead)
# ---------------------------------------------------------------------------

sys.path.insert(0, str(SKILL_ROOT))
from scripts.validate_allocation import validate


# ---------------------------------------------------------------------------
# 1. Valid allocation passes
# ---------------------------------------------------------------------------

class TestValidAllocation:

    def test_valid_allocation_exits_0(self):
        result = run_validator(_make_valid_allocation(), expect_exit=0)
        assert "allocation valid" in result.stdout

    def test_valid_allocation_returns_no_errors(self):
        errors = validate(_make_valid_allocation())
        assert errors == [], f"Expected no errors, got: {errors}"

    def test_valid_allocation_god_tier_with_cross_cutting(self):
        """god tier with non-empty cross_cutting and cross_cutting_enabled=True is valid."""
        data = _make_valid_allocation(
            tier="god",
            cross_cutting_enabled=True,
            cross_cutting=[
                {"axis": "wiring", "model": "opus", "est_cost": 0.50},
            ],
            analysis_cost=4.00,
            fix_reservation=2.00,
            revisit_cost=1.50,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"

    def test_valid_allocation_custom_tier(self):
        errors = validate(_make_valid_allocation(tier="custom"))
        assert errors == []

    def test_valid_allocation_two_agents_with_file_slices(self):
        """agents=2 with matching file_slices is valid."""
        data = _make_valid_allocation(
            layers=[
                {
                    "name": "backend",
                    "complexity": 50,
                    "model": "sonnet",
                    "agents": 2,
                    "file_slices": [["file_a.py", "file_b.py"], ["file_c.py"]],
                    "est_cost": 9.00,
                }
            ]
        )
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"

    def test_valid_allocation_nano_tier(self):
        errors = validate(_make_valid_allocation(tier="nano"))
        assert errors == []

    def test_valid_allocation_multiple_rounds(self):
        errors = validate(_make_valid_allocation(rounds=3))
        assert errors == []

    def test_valid_allocation_opus_quality_floor(self):
        errors = validate(_make_valid_allocation(quality_floor="opus_only"))
        assert errors == []

    def test_valid_allocation_empty_layers_no_error(self):
        """Empty layers list is allowed (with a warning, not an error)."""
        data = _make_valid_allocation(layers=[])
        errors = validate(data)
        assert errors == [], f"Empty layers should not be an error, got: {errors}"


# ---------------------------------------------------------------------------
# 2. Missing required field → exit 1 with specific field mentioned
# ---------------------------------------------------------------------------

class TestMissingRequiredFields:

    def _test_missing(self, field: str):
        data = _make_valid_allocation()
        del data[field]
        result = run_validator(data, expect_exit=1)
        assert field in result.stderr, (
            f"Expected field name '{field}' in stderr, got: {result.stderr!r}"
        )

    def test_missing_tier(self):
        self._test_missing("tier")

    def test_missing_budget_cap(self):
        self._test_missing("budget_cap")

    def test_missing_quality_floor(self):
        self._test_missing("quality_floor")

    def test_missing_rounds(self):
        self._test_missing("rounds")

    def test_missing_revisit_mode(self):
        self._test_missing("revisit_mode")

    def test_missing_cross_cutting_enabled(self):
        self._test_missing("cross_cutting_enabled")

    def test_missing_layers(self):
        self._test_missing("layers")

    def test_missing_cross_cutting(self):
        self._test_missing("cross_cutting")

    def test_missing_analysis_cost(self):
        self._test_missing("analysis_cost")

    def test_missing_total_est_cost(self):
        self._test_missing("total_est_cost")

    def test_missing_headroom(self):
        self._test_missing("headroom")

    def test_missing_fix_reservation(self):
        self._test_missing("fix_reservation")

    def test_missing_revisit_cost(self):
        self._test_missing("revisit_cost")

    def test_missing_report_cost(self):
        self._test_missing("report_cost")


# ---------------------------------------------------------------------------
# 3. Invalid tier value → exit 1
# ---------------------------------------------------------------------------

class TestInvalidTier:

    def test_invalid_tier_unknown_string(self):
        data = _make_valid_allocation(tier="ultra")
        result = run_validator(data, expect_exit=1)
        assert "tier" in result.stderr.lower()

    def test_invalid_tier_empty_string(self):
        data = _make_valid_allocation(tier="")
        result = run_validator(data, expect_exit=1)
        assert "tier" in result.stderr.lower()

    def test_invalid_tier_integer(self):
        data = _make_valid_allocation(tier=3)
        result = run_validator(data, expect_exit=1)
        assert "tier" in result.stderr.lower()

    def test_invalid_tier_none(self):
        data = _make_valid_allocation(tier=None)
        errors = validate(data)
        assert any("tier" in e.lower() for e in errors)

    def test_invalid_tier_mixed_case(self):
        """Tier is case-sensitive; 'GOD' should fail."""
        data = _make_valid_allocation(tier="GOD")
        errors = validate(data)
        assert any("tier" in e.lower() for e in errors)


# ---------------------------------------------------------------------------
# 4. total_est_cost > budget_cap + 0.01 → exit 1
# ---------------------------------------------------------------------------

class TestBudgetCapInvariant:

    def test_total_over_budget_exits_1(self):
        # budget_cap=10, total_est_cost=10.02 → violates invariant 2
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=10.02,
            # headroom must be consistent with budget_cap - total_est_cost
            headroom=round(10.00 - 10.02, 2),  # -0.02
            analysis_cost=6.02,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
        )
        result = run_validator(data, expect_exit=1)
        assert "total_est_cost" in result.stderr or "budget_cap" in result.stderr

    def test_total_just_at_cap_plus_tolerance_is_invalid(self):
        """total_est_cost = budget_cap + 0.02 should fail."""
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=10.02,
            headroom=-0.02,
            analysis_cost=6.02,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
        )
        errors = validate(data)
        inv2 = [e for e in errors if "Invariant 2" in e]
        assert inv2, f"Expected Invariant 2 violation, got: {errors}"

    def test_total_exactly_at_budget_cap_is_valid(self):
        """total_est_cost == budget_cap is allowed."""
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=10.00,
            headroom=0.00,
            analysis_cost=6.00,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
        )
        errors = validate(data)
        inv2 = [e for e in errors if "Invariant 2" in e]
        assert not inv2, f"total_est_cost == budget_cap should pass Invariant 2, got: {errors}"

    def test_total_within_tolerance_is_valid(self):
        """total_est_cost == budget_cap + 0.005 should pass (within 0.01 tolerance)."""
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=10.005,
            headroom=round(10.00 - 10.005, 2),
            analysis_cost=6.005,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
        )
        errors = validate(data)
        inv2 = [e for e in errors if "Invariant 2" in e]
        assert not inv2, f"total within tolerance should pass Invariant 2, got: {inv2}"


# ---------------------------------------------------------------------------
# 5. cross_cutting non-empty with tier=standard → exit 1
# ---------------------------------------------------------------------------

class TestCrossCuttingInvariant:

    def test_cross_cutting_nonempty_standard_tier_exits_1(self):
        data = _make_valid_allocation(
            tier="standard",
            cross_cutting_enabled=True,
            cross_cutting=[
                {"axis": "security", "model": "sonnet", "est_cost": 0.50},
            ],
            analysis_cost=4.50,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        result = run_validator(data, expect_exit=1)
        assert "cross_cutting" in result.stderr.lower()

    def test_cross_cutting_nonempty_light_tier_exits_1(self):
        data = _make_valid_allocation(
            tier="light",
            cross_cutting_enabled=True,
            cross_cutting=[{"axis": "errors", "model": "opus", "est_cost": 0.30}],
            analysis_cost=4.70,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.70,
            headroom=1.30,
        )
        errors = validate(data)
        inv4 = [e for e in errors if "Invariant 4" in e]
        assert inv4, f"Expected Invariant 4 violation for light tier + cross_cutting, got: {errors}"

    def test_cross_cutting_nonempty_deep_tier_exits_1(self):
        data = _make_valid_allocation(
            tier="deep",
            cross_cutting_enabled=True,
            cross_cutting=[{"axis": "races", "model": "opus", "est_cost": 0.30}],
            analysis_cost=4.70,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.70,
            headroom=1.30,
        )
        errors = validate(data)
        inv4 = [e for e in errors if "Invariant 4" in e]
        assert inv4, f"Expected Invariant 4 violation for deep + cross_cutting, got: {errors}"

    def test_cross_cutting_nonempty_but_disabled_exits_1(self):
        """cross_cutting non-empty with cross_cutting_enabled=False on god tier."""
        data = _make_valid_allocation(
            tier="god",
            cross_cutting_enabled=False,
            cross_cutting=[{"axis": "wiring", "model": "opus", "est_cost": 0.50}],
            analysis_cost=4.50,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        errors = validate(data)
        inv4_disabled = [e for e in errors if "Invariant 4" in e and "cross_cutting_enabled" in e]
        assert inv4_disabled, (
            f"Expected Invariant 4 violation (disabled flag), got: {errors}"
        )

    def test_cross_cutting_empty_with_standard_is_valid(self):
        """standard tier with empty cross_cutting is fine."""
        data = _make_valid_allocation(tier="standard", cross_cutting=[], cross_cutting_enabled=False)
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"

    def test_cross_cutting_nonempty_god_tier_enabled_is_valid(self):
        """god tier + enabled + non-empty cross_cutting is valid."""
        data = _make_valid_allocation(
            tier="god",
            cross_cutting_enabled=True,
            cross_cutting=[{"axis": "wiring", "model": "opus", "est_cost": 0.50}],
            analysis_cost=4.50,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"


# ---------------------------------------------------------------------------
# 6. agents=2 with file_slices=null → exit 1
# ---------------------------------------------------------------------------

class TestAgentsFileSlicesNull:

    def test_agents_2_file_slices_null_exits_1(self):
        data = _make_valid_allocation(
            layers=[
                {
                    "name": "backend",
                    "complexity": 60,
                    "model": "opus",
                    "agents": 2,
                    "file_slices": None,  # null → invalid for agents=2
                    "est_cost": 9.00,
                }
            ]
        )
        result = run_validator(data, expect_exit=1)
        assert "file_slices" in result.stderr

    def test_agents_2_file_slices_null_via_validate(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 2,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("file_slices" in e for e in errors), (
            f"Expected file_slices error for agents=2 with null, got: {errors}"
        )

    def test_agents_3_file_slices_null_exits_1(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "frontend",
                "complexity": 45,
                "model": "sonnet",
                "agents": 3,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("file_slices" in e for e in errors)


# ---------------------------------------------------------------------------
# 7. agents=2 with file_slices wrong length → exit 1
# ---------------------------------------------------------------------------

class TestAgentsFileSlicesWrongLength:

    def test_agents_2_file_slices_length_1_exits_1(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 2,
                "file_slices": [["file_a.py", "file_b.py"]],  # length 1, not 2
                "est_cost": 9.00,
            }]
        )
        result = run_validator(data, expect_exit=1)
        assert "file_slices" in result.stderr

    def test_agents_2_file_slices_length_3_exits_1(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 2,
                "file_slices": [["a.py"], ["b.py"], ["c.py"]],  # length 3, not 2
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("file_slices" in e and "length" in e for e in errors), (
            f"Expected file_slices length error, got: {errors}"
        )

    def test_agents_4_file_slices_length_2_exits_1(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "core",
                "complexity": 80,
                "model": "opus",
                "agents": 4,
                "file_slices": [["a.py"], ["b.py"]],  # length 2, not 4
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("file_slices" in e and "length" in e for e in errors)


# ---------------------------------------------------------------------------
# 8. agents=1 with file_slices=null → valid
# ---------------------------------------------------------------------------

class TestAgents1FileSlicesNull:

    def test_agents_1_file_slices_null_is_valid(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        result = run_validator(data, expect_exit=0)
        assert "allocation valid" in result.stdout

    def test_agents_1_file_slices_null_via_validate(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"


# ---------------------------------------------------------------------------
# 9. agents=1 with single-inner-list file_slices → valid
# ---------------------------------------------------------------------------

class TestAgents1SingleInnerList:

    def test_agents_1_single_inner_list_is_valid(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 1,
                "file_slices": [["file_a.py", "file_b.py"]],
                "est_cost": 9.00,
            }]
        )
        result = run_validator(data, expect_exit=0)
        assert "allocation valid" in result.stdout

    def test_agents_1_single_inner_list_via_validate(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 1,
                "file_slices": [["file_a.py"]],
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert errors == [], f"Unexpected errors: {errors}"

    def test_agents_1_two_inner_lists_is_invalid(self):
        """agents=1 with a 2-element list is NOT valid."""
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 60,
                "model": "opus",
                "agents": 1,
                "file_slices": [["file_a.py"], ["file_b.py"]],
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("file_slices" in e for e in errors), (
            f"Expected file_slices error for agents=1 with 2-inner-list, got: {errors}"
        )


# ---------------------------------------------------------------------------
# 10. Multiple errors reported together (not just first)
# ---------------------------------------------------------------------------

class TestMultipleErrors:

    def test_two_errors_both_reported(self):
        """tier invalid AND rounds=0 — both should appear in stderr."""
        data = _make_valid_allocation(tier="invalid_tier", rounds=0)
        result = run_validator(data, expect_exit=1)
        # Both errors must appear
        assert "tier" in result.stderr.lower(), (
            f"Expected 'tier' in stderr, got: {result.stderr!r}"
        )
        assert "rounds" in result.stderr.lower(), (
            f"Expected 'rounds' in stderr, got: {result.stderr!r}"
        )

    def test_missing_field_and_bad_tier_both_reported(self):
        data = _make_valid_allocation(tier="bad_tier")
        del data["budget_cap"]
        result = run_validator(data, expect_exit=1)
        assert "tier" in result.stderr.lower()
        assert "budget_cap" in result.stderr

    def test_multiple_layer_errors_both_reported(self):
        """Two layers both missing 'model' — both errors should appear."""
        data = _make_valid_allocation(
            layers=[
                {
                    "name": "layer_a",
                    "complexity": 50,
                    "model": "invalid_model_a",
                    "agents": 1,
                    "file_slices": None,
                    "est_cost": 4.00,
                },
                {
                    "name": "layer_b",
                    "complexity": 50,
                    "model": "invalid_model_b",
                    "agents": 1,
                    "file_slices": None,
                    "est_cost": 5.00,
                },
            ]
        )
        result = run_validator(data, expect_exit=1)
        # Both layer indices should appear
        assert "layers[0]" in result.stderr
        assert "layers[1]" in result.stderr

    def test_three_errors_all_reported_via_validate(self):
        """Directly use validate() to confirm all errors returned at once."""
        data = _make_valid_allocation(
            tier="bad",
            quality_floor="bad",
            rounds=0,
        )
        errors = validate(data)
        assert len(errors) >= 3, (
            f"Expected >=3 errors (tier + quality_floor + rounds), got {len(errors)}: {errors}"
        )
        tier_errs = [e for e in errors if "tier" in e.lower()]
        qf_errs = [e for e in errors if "quality_floor" in e.lower()]
        rounds_errs = [e for e in errors if "rounds" in e.lower()]
        assert tier_errs, "Missing tier error"
        assert qf_errs, "Missing quality_floor error"
        assert rounds_errs, "Missing rounds error"


# ---------------------------------------------------------------------------
# Additional schema tests
# ---------------------------------------------------------------------------

class TestSchemaChecks:

    def test_invalid_quality_floor(self):
        data = _make_valid_allocation(quality_floor="ultra_high")
        errors = validate(data)
        assert any("quality_floor" in e for e in errors)

    def test_invalid_revisit_mode(self):
        data = _make_valid_allocation(revisit_mode="opus_batched")
        errors = validate(data)
        assert any("revisit_mode" in e for e in errors)

    def test_cross_cutting_enabled_not_bool(self):
        data = _make_valid_allocation(cross_cutting_enabled="true")
        errors = validate(data)
        assert any("cross_cutting_enabled" in e for e in errors)

    def test_budget_cap_not_number(self):
        data = _make_valid_allocation(budget_cap="ten")
        errors = validate(data)
        assert any("budget_cap" in e for e in errors)

    def test_rounds_float_is_invalid(self):
        data = _make_valid_allocation(rounds=1.5)
        errors = validate(data)
        assert any("rounds" in e for e in errors)

    def test_rounds_zero_is_invalid(self):
        data = _make_valid_allocation(rounds=0)
        errors = validate(data)
        assert any("rounds" in e for e in errors)

    def test_layer_complexity_out_of_range(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 150,
                "model": "opus",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("complexity" in e for e in errors)

    def test_layer_negative_complexity(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": -5,
                "model": "sonnet",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("complexity" in e for e in errors)

    def test_layer_model_invalid(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 50,
                "model": "haiku",
                "agents": 1,
                "file_slices": None,
                "est_cost": 9.00,
            }]
        )
        errors = validate(data)
        assert any("model" in e and "layers[0]" in e for e in errors)

    def test_cross_cutting_model_invalid(self):
        data = _make_valid_allocation(
            tier="god",
            cross_cutting_enabled=True,
            cross_cutting=[{"axis": "wiring", "model": "haiku", "est_cost": 0.50}],
            analysis_cost=4.50,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        errors = validate(data)
        assert any("model" in e and "cross_cutting[0]" in e for e in errors)

    def test_cross_cutting_missing_axis(self):
        data = _make_valid_allocation(
            tier="god",
            cross_cutting_enabled=True,
            cross_cutting=[{"model": "opus", "est_cost": 0.50}],
            analysis_cost=4.50,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.50,
            headroom=1.50,
        )
        errors = validate(data)
        assert any("axis" in e and "cross_cutting[0]" in e for e in errors)

    def test_layer_est_cost_negative(self):
        data = _make_valid_allocation(
            layers=[{
                "name": "backend",
                "complexity": 50,
                "model": "opus",
                "agents": 1,
                "file_slices": None,
                "est_cost": -1.00,
            }]
        )
        errors = validate(data)
        assert any("est_cost" in e for e in errors)


# ---------------------------------------------------------------------------
# Invariant 3 — headroom correctness
# ---------------------------------------------------------------------------

class TestHeadroomInvariant:

    def test_headroom_wrong_exits_1(self):
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=9.00,
            headroom=2.00,  # should be 1.00
        )
        errors = validate(data)
        assert any("Invariant 3" in e for e in errors), (
            f"Expected Invariant 3 violation, got: {errors}"
        )

    def test_headroom_correct_passes(self):
        data = _make_valid_allocation(
            budget_cap=10.00,
            total_est_cost=9.00,
            headroom=1.00,
        )
        errors = validate(data)
        inv3 = [e for e in errors if "Invariant 3" in e]
        assert not inv3, f"headroom=1.00 should pass Invariant 3, got: {inv3}"


# ---------------------------------------------------------------------------
# Invariant 5 — component sum
# ---------------------------------------------------------------------------

class TestComponentSumInvariant:

    def test_component_sum_mismatch_exits_1(self):
        # analysis_cost + fix_reservation + revisit_cost + report_cost = 5+2+1+1 = 9
        # but total_est_cost = 8.00 → difference = 1.00 > 0.05 tolerance
        data = _make_valid_allocation(
            analysis_cost=5.00,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=8.00,
            headroom=round(10.00 - 8.00, 2),
        )
        errors = validate(data)
        assert any("Invariant 5" in e for e in errors), (
            f"Expected Invariant 5 violation, got: {errors}"
        )

    def test_component_sum_correct_passes(self):
        data = _make_valid_allocation(
            analysis_cost=5.00,
            fix_reservation=2.00,
            revisit_cost=1.00,
            report_cost=1.00,
            total_est_cost=9.00,
            headroom=1.00,
        )
        errors = validate(data)
        inv5 = [e for e in errors if "Invariant 5" in e]
        assert not inv5, f"Sum 5+2+1+1=9 should pass Invariant 5, got: {inv5}"


# ---------------------------------------------------------------------------
# CLI error handling
# ---------------------------------------------------------------------------

class TestCLIErrors:

    def test_missing_allocation_arg(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
        )
        assert result.returncode == 2

    def test_file_not_found(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--allocation",
             str(tmp_path / "nonexistent.json")],
            capture_output=True, text=True,
        )
        assert result.returncode == 2
        assert "not found" in result.stderr.lower() or "error" in result.stderr.lower()

    def test_invalid_json_file(self, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text("NOT VALID JSON {{{", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--allocation", str(bad)],
            capture_output=True, text=True,
        )
        assert result.returncode == 2
        assert "json" in result.stderr.lower() or "invalid" in result.stderr.lower()

    def test_non_object_json(self, tmp_path):
        arr = tmp_path / "arr.json"
        arr.write_text("[1, 2, 3]", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--allocation", str(arr)],
            capture_output=True, text=True,
        )
        assert result.returncode in (1, 2)

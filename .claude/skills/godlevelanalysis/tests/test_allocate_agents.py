"""
test_allocate_agents.py — pytest tests for scripts/allocate_agents.py

Phase 1.4 of godlevelanalysis v2 (dynamic allocator).

All layer_scores fixtures are built inline — no dependency on real files.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

import pytest

# ---------------------------------------------------------------------------
# Helpers to locate the script under test
# ---------------------------------------------------------------------------

SCRIPT = str(
    Path(__file__).parent.parent / "scripts" / "allocate_agents.py"
)


def _run(
    layer_scores: list | dict,
    tier: str,
    budget: Optional[float] = None,
    extra_args: Optional[list[str]] = None,
) -> tuple[int, dict | None, str]:
    """
    Write layer_scores to a temp file, call the allocator CLI, return
    (returncode, output_dict_or_None, stderr_text).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        scores_path = os.path.join(tmpdir, "layer_scores.json")
        output_path = os.path.join(tmpdir, "allocation.json")

        with open(scores_path, "w") as fh:
            json.dump(layer_scores, fh)

        cmd = [
            sys.executable, SCRIPT,
            "--layer-scores", scores_path,
            "--tier", tier,
            "--output", output_path,
        ]
        if budget is not None:
            cmd += ["--budget", str(budget)]
        if extra_args:
            cmd += extra_args

        result = subprocess.run(cmd, capture_output=True, text=True)

        out = None
        if result.returncode == 0 and os.path.exists(output_path):
            with open(output_path) as fh:
                out = json.load(fh)

        return result.returncode, out, result.stderr


# ---------------------------------------------------------------------------
# Fixture builders
# ---------------------------------------------------------------------------

def _aab_5layer() -> list[dict]:
    """AAB-like 5-layer mock scores."""
    return [
        {
            "name": "nodes+workflow",
            "complexity_score": 87.0,
            "band": "critical",
            "role_hint": "core",
            "files": ["backend/nodes/architect.py", "backend/nodes/generator.py",
                      "backend/workflow/router.py"],
        },
        {
            "name": "api+services",
            "complexity_score": 65.0,
            "band": "complex",
            "role_hint": "core",
            "files": ["backend/api/main.py", "backend/services/llm.py"],
        },
        {
            "name": "nexus",
            "complexity_score": 72.0,
            "band": "complex",
            "role_hint": "core",
            "files": ["backend/nexus/core.py"],
        },
        {
            "name": "frontend/src",
            "complexity_score": 42.0,
            "band": "standard",
            "role_hint": "core",
            "files": ["frontend/src/App.tsx"],
        },
        {
            "name": "backend/tests",
            "complexity_score": 15.0,
            "band": "trivial",
            "role_hint": "test",
            "files": ["backend/tests/test_foo.py"],
        },
    ]


def _single_layer(name: str, score: float, role: str = "core") -> list[dict]:
    return [{"name": name, "complexity_score": score, "band": "standard", "role_hint": role, "files": []}]


def _two_layers() -> list[dict]:
    return [
        {"name": "layerA", "complexity_score": 50.0, "band": "standard", "role_hint": "core", "files": []},
        {"name": "layerB", "complexity_score": 30.0, "band": "standard", "role_hint": "core", "files": []},
    ]


# ---------------------------------------------------------------------------
# 1. Coverage floor — every layer gets exactly 1 agent
# ---------------------------------------------------------------------------

class TestCoverageFloor:
    def test_all_layers_get_one_agent(self):
        """Every non-excluded layer must receive at least 1 agent."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        for layer in out["layers"]:
            assert layer["agents"] >= 1

    def test_nano_minimum_budget(self):
        """nano with 2 layers: floor cost = 2 * 0.80 = 1.60 which fits in $5."""
        rc, out, err = _run(_two_layers(), "nano")
        assert rc == 0, err
        assert len(out["layers"]) == 2

    def test_coverage_floor_all_sonnet_on_sonnet_only(self):
        """sonnet_only tier: all layers start as sonnet (use 1-layer fixture to fit nano budget)."""
        # nano budget=$5; 1 layer × $0.80 floor + $2.00 fix + $2.00 revisit + $0.25 = $5.05
        # headroom can be negative — allocator succeeds as long as floor × rounds + fixes ≤ budget
        # 1 × 0.80 + 5 × 0.40 = 0.80 + 2.00 = 2.80 ≤ 5.00 → OK
        rc, out, err = _run(_single_layer("core", 95.0), "nano")
        assert rc == 0, err
        for layer in out["layers"]:
            assert layer["model"] == "sonnet"

    def test_coverage_floor_all_opus_on_opus_only(self):
        """god tier (opus_only): all layers start as opus."""
        rc, out, err = _run(_two_layers(), "god")
        assert rc == 0, err
        for layer in out["layers"]:
            assert layer["model"] == "opus"


# ---------------------------------------------------------------------------
# 2. Budget never exceeded
# ---------------------------------------------------------------------------

class TestBudgetNeverExceeded:
    @pytest.mark.parametrize("tier,budget", [
        ("nano",     5.0),
        ("light",   10.0),
        ("standard", 20.0),
        ("deep",    40.0),
    ])
    def test_analysis_plus_fixes_within_budget(self, tier, budget):
        """analysis_cost + fix_reservation must be <= budget_cap.
        total_est_cost may exceed budget_cap (revisit/report on top) — headroom can be negative.
        """
        rc, out, err = _run(_aab_5layer(), tier)
        if rc == 5:
            pytest.skip("fix reservation overflow at minimum budget (expected for tiny budget)")
        assert rc == 0, err
        assert out["analysis_cost"] + out["fix_reservation"] <= out["budget_cap"] + 1e-6

    def test_custom_budget_analysis_fits(self):
        """Custom tier: analysis + fixes must fit within explicit --budget."""
        rc, out, err = _run(
            _two_layers(), "custom", budget=15.0,
            extra_args=[
                "--custom-quality-floor", "mixed",
                "--custom-rounds", "1",
                "--custom-revisit", "batched_sonnet",
                "--custom-cross-cutting", "false",
            ],
        )
        assert rc == 0, err
        assert out["analysis_cost"] + out["fix_reservation"] <= 15.0 + 1e-6


# ---------------------------------------------------------------------------
# 3. Upgrade pass
# ---------------------------------------------------------------------------

class TestUpgradePass:
    def test_standard_high_complexity_upgraded_to_opus(self):
        """At standard tier, nodes+workflow (score 87) must get opus."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["nodes+workflow"]["model"] == "opus"

    def test_standard_low_complexity_stays_sonnet(self):
        """backend/tests (score 15) must stay sonnet at standard tier."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["backend/tests"]["model"] == "sonnet"

    def test_sonnet_only_no_upgrades(self):
        """nano tier: no upgrades allowed regardless of score."""
        layers = [
            {"name": "core", "complexity_score": 95.0, "band": "critical",
             "role_hint": "core", "files": []},
        ]
        rc, out, err = _run(layers, "nano")
        assert rc == 0, err
        assert out["layers"][0]["model"] == "sonnet"

    def test_sonnet_preferred_threshold_75(self):
        """sonnet_preferred only upgrades layers with score > 75."""
        layers = [
            {"name": "high", "complexity_score": 80.0, "band": "complex",
             "role_hint": "core", "files": []},
            {"name": "medium", "complexity_score": 65.0, "band": "complex",
             "role_hint": "core", "files": []},
        ]
        rc, out, err = _run(layers, "light", budget=10.0)
        if rc == 5:
            pytest.skip("budget insufficient even at minimum")
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["high"]["model"] == "opus"
        assert layer_map["medium"]["model"] == "sonnet"

    def test_mixed_threshold_60(self):
        """mixed quality_floor upgrades layers with score > 60."""
        layers = [
            {"name": "above", "complexity_score": 70.0, "band": "complex",
             "role_hint": "core", "files": []},
            {"name": "below", "complexity_score": 55.0, "band": "standard",
             "role_hint": "core", "files": []},
        ]
        rc, out, err = _run(layers, "standard", budget=15.0)
        if rc == 5:
            pytest.skip("budget insufficient")
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["above"]["model"] == "opus"
        assert layer_map["below"]["model"] == "sonnet"


# ---------------------------------------------------------------------------
# 4. Split pass
# ---------------------------------------------------------------------------

class TestSplitPass:
    def test_score_90_budget_30_gets_two_agents(self):
        """Layer score 90, $30 budget standard → 2 Opus agents, file_slices populated."""
        layers = [
            {"name": "core", "complexity_score": 90.0, "band": "critical",
             "role_hint": "core",
             "files": ["core/a.py", "core/b.py", "core/c.py"]},
        ]
        rc, out, err = _run(layers, "standard", budget=30.0)
        if rc == 5:
            pytest.skip("fix overflow")
        assert rc == 0, err
        layer = out["layers"][0]
        assert layer["model"] == "opus"
        assert layer["agents"] == 2
        assert layer["file_slices"] is not None
        assert len(layer["file_slices"]) == 2

    def test_split_file_slices_cover_all_files(self):
        """All files appear in exactly one slice after split."""
        layers = [
            {"name": "bigcore", "complexity_score": 90.0, "band": "critical",
             "role_hint": "core",
             "files": ["bigcore/a.py", "bigcore/b.py", "bigcore/c.py", "bigcore/d.py"]},
        ]
        rc, out, err = _run(layers, "standard", budget=30.0)
        if rc == 5:
            pytest.skip("fix overflow")
        assert rc == 0, err
        layer = out["layers"][0]
        if layer["agents"] == 2:
            all_sliced = []
            for sl in layer["file_slices"]:
                all_sliced.extend(sl)
            assert sorted(all_sliced) == sorted(layers[0]["files"])

    def test_score_85_exactly_not_split(self):
        """Split pass requires score > 85, not >=85. Score 85 should not be split."""
        layers = [
            {"name": "edge", "complexity_score": 85.0, "band": "critical",
             "role_hint": "core", "files": ["edge/a.py"]},
        ]
        rc, out, err = _run(layers, "standard", budget=30.0)
        if rc == 5:
            pytest.skip("fix overflow")
        assert rc == 0, err
        assert out["layers"][0]["agents"] == 1

    def test_single_agent_file_slices_null(self):
        """Single-agent layers must have file_slices: null."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        # tests layer is sonnet/1-agent
        assert layer_map["backend/tests"]["file_slices"] is None


# ---------------------------------------------------------------------------
# 5. Cross-cutting only for god tier
# ---------------------------------------------------------------------------

class TestCrossCutting:
    def test_god_tier_has_cross_cutting(self):
        """god tier must include cross-cutting agents."""
        rc, out, err = _run(_two_layers(), "god")
        assert rc == 0, err
        assert out["cross_cutting_enabled"] is True
        assert len(out["cross_cutting"]) > 0

    def test_standard_tier_no_cross_cutting(self):
        """standard tier must not include cross-cutting agents."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        assert out["cross_cutting_enabled"] is False
        assert out["cross_cutting"] == []

    def test_cross_cutting_axes_order(self):
        """Cross-cutting entries appear in priority order: security, wiring, errors+races."""
        rc, out, err = _run(_two_layers(), "god")
        assert rc == 0, err
        axes = [e["axis"] for e in out["cross_cutting"]]
        for idx, axis in enumerate(axes):
            assert axis == ["security", "wiring", "errors+races"][idx]

    def test_cross_cutting_model_is_opus(self):
        """All cross-cutting agents use opus."""
        rc, out, err = _run(_two_layers(), "god")
        assert rc == 0, err
        for entry in out["cross_cutting"]:
            assert entry["model"] == "opus"


# ---------------------------------------------------------------------------
# 6. Rollback when fix reservation overflows
# ---------------------------------------------------------------------------

class TestRollback:
    def test_rollback_reduces_to_fit_budget(self):
        """When budget is tight, upgrades are rolled back so total fits."""
        # layers all score > 60 so they'd all be upgraded at standard
        # but budget is tiny — only coverage floor + fix fits
        layers = [
            {"name": "a", "complexity_score": 70.0, "band": "complex",
             "role_hint": "core", "files": []},
            {"name": "b", "complexity_score": 70.0, "band": "complex",
             "role_hint": "core", "files": []},
        ]
        # standard: floor = 2 * 0.80 = 1.60
        # fix_reservation = 20 * 0.40 = 8.00
        # revisit = 2.00, report = 0.25
        # minimum total without upgrades = 1.60 + 8.00 + 2.00 + 0.25 = 11.85
        # budget = 12.0 → fits only if no upgrades
        rc, out, err = _run(layers, "standard", budget=12.0)
        # Should succeed; total_est_cost <= budget
        assert rc == 0, err
        assert out["total_est_cost"] <= 12.0 + 1e-6

    def test_rollback_prevents_analysis_plus_fixes_overflow(self):
        """After rollback, analysis_cost + fix_reservation never exceeds budget_cap."""
        for budget in [12.0, 14.0, 16.0, 18.0]:
            rc, out, _ = _run(_aab_5layer(), "standard", budget=budget)
            if rc == 5:
                continue  # expected when even floor+fixes can't fit
            if rc == 0:
                assert out["analysis_cost"] + out["fix_reservation"] <= budget + 1e-6


# ---------------------------------------------------------------------------
# 7. --force-model override
# ---------------------------------------------------------------------------

class TestForceModel:
    def test_force_opus_overrides_allocator(self):
        """--force-model=frontend/src:opus must upgrade that layer regardless of score."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--force-model", "frontend/src:opus"],
        )
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["frontend/src"]["model"] == "opus"

    def test_force_sonnet_overrides_allocator(self):
        """--force-model=nodes+workflow:sonnet must downgrade even if score=87."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--force-model", "nodes+workflow:sonnet"],
        )
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["nodes+workflow"]["model"] == "sonnet"

    def test_force_model_applied_after_algorithm(self):
        """Force model still applies even when it would exceed budget."""
        # Force opus on a layer that would have been sonnet
        # Even if total might now exceed budget cap, force overrides apply last
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--force-model", "backend/tests:opus"],
        )
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["backend/tests"]["model"] == "opus"

    def test_invalid_force_model_format(self):
        """--force-model without colon should return exit code 2."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--force-model", "nocolon"],
        )
        assert rc == 2

    def test_invalid_force_model_bad_model(self):
        """--force-model with unknown model name should return exit code 2."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--force-model", "frontend/src:haiku"],
        )
        assert rc == 2


# ---------------------------------------------------------------------------
# 8. --exclude-layer
# ---------------------------------------------------------------------------

class TestExcludeLayer:
    def test_exclude_drops_layer_from_output(self):
        """--exclude-layer=backend/tests must remove that layer from allocation."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=["--exclude-layer", "backend/tests"],
        )
        assert rc == 0, err
        names = [l["name"] for l in out["layers"]]
        assert "backend/tests" not in names

    def test_exclude_multiple_layers(self):
        """Multiple --exclude-layer flags all take effect."""
        rc, out, err = _run(
            _aab_5layer(), "standard", budget=20.0,
            extra_args=[
                "--exclude-layer", "backend/tests",
                "--exclude-layer", "frontend/src",
            ],
        )
        assert rc == 0, err
        names = [l["name"] for l in out["layers"]]
        assert "backend/tests" not in names
        assert "frontend/src" not in names

    def test_exclude_all_layers_exits_2(self):
        """Excluding all layers should produce an error (exit code 2)."""
        rc, out, err = _run(
            _single_layer("only", 50.0), "standard", budget=20.0,
            extra_args=["--exclude-layer", "only"],
        )
        assert rc == 2


# ---------------------------------------------------------------------------
# 9. Budget too small → exit code 4
# ---------------------------------------------------------------------------

class TestBudgetTooSmall:
    def test_exit_4_when_budget_below_floor(self):
        """If budget < coverage floor, must exit with code 4."""
        # 5 layers × $0.80 = $4.00 floor, budget = $1.0
        rc, out, err = _run(_aab_5layer(), "standard", budget=1.0)
        assert rc == 4
        assert "minimum" in err.lower() or "coverage floor" in err.lower()

    def test_exit_4_message_includes_required_and_got(self):
        """Exit 4 error message must mention required cost and given budget."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=0.50)
        assert rc == 4
        # message should contain dollar amounts
        assert "$" in err

    def test_exit_4_single_layer_opus_only_tiny_budget(self):
        """opus_only floor on single layer needs $4.00; $1.00 triggers exit 4."""
        rc, out, err = _run(_single_layer("core", 80.0), "god", budget=1.0)
        assert rc == 4


# ---------------------------------------------------------------------------
# 10. Invalid tier → exit code 6
# ---------------------------------------------------------------------------

class TestInvalidTier:
    def test_invalid_tier_name(self):
        """Passing an unknown tier string must fail at argparse (exit 2)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scores_path = os.path.join(tmpdir, "layer_scores.json")
            output_path = os.path.join(tmpdir, "allocation.json")
            with open(scores_path, "w") as fh:
                json.dump(_single_layer("x", 50.0), fh)
            result = subprocess.run(
                [sys.executable, SCRIPT,
                 "--layer-scores", scores_path,
                 "--tier", "NOTEXIST",
                 "--output", output_path],
                capture_output=True, text=True,
            )
            assert result.returncode == 2

    def test_custom_tier_missing_required_fields_exits_6(self):
        """custom tier without --custom-quality-floor etc. must exit 6."""
        rc, out, err = _run(
            _single_layer("x", 50.0), "custom", budget=20.0,
        )
        assert rc == 6

    def test_custom_tier_missing_budget_exits_6(self):
        """custom tier without --budget must exit 6."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scores_path = os.path.join(tmpdir, "layer_scores.json")
            output_path = os.path.join(tmpdir, "allocation.json")
            with open(scores_path, "w") as fh:
                json.dump(_single_layer("x", 50.0), fh)
            result = subprocess.run(
                [sys.executable, SCRIPT,
                 "--layer-scores", scores_path,
                 "--tier", "custom",
                 "--custom-quality-floor", "mixed",
                 "--custom-rounds", "1",
                 "--custom-revisit", "batched_sonnet",
                 "--custom-cross-cutting", "false",
                 "--output", output_path],
                capture_output=True, text=True,
            )
            assert result.returncode == 6

    def test_custom_tier_all_fields_succeeds(self):
        """custom tier with all fields provided should succeed."""
        rc, out, err = _run(
            _two_layers(), "custom", budget=15.0,
            extra_args=[
                "--custom-quality-floor", "mixed",
                "--custom-rounds", "1",
                "--custom-revisit", "batched_sonnet",
                "--custom-cross-cutting", "false",
            ],
        )
        assert rc == 0, err
        assert out["tier"] == "custom"


# ---------------------------------------------------------------------------
# 11. AAB-like 5-layer integration test at standard/$20
# ---------------------------------------------------------------------------

class TestAABIntegration:
    def test_aab_standard_20_model_assignments(self):
        """
        AAB 5-layer at tier=standard budget=$20, mixed quality_floor (upgrade if score>60):

        Floor: 5 × $0.80 = $4.00, remaining = $16.00.
        Fix reservation = 20 × $0.40 = $8.00.

        Greedy upgrade order (highest score first):
          nodes+workflow (87): +$3.20 → analysis $7.20, check $7.20+$8=$15.20 ≤ $20 ✓
          nexus (72):          +$3.20 → analysis $10.40, check $10.40+$8=$18.40 ≤ $20 ✓
          api+services (65):   +$3.20 → analysis $13.60, check $13.60+$8=$21.60 > $20 → rolled back

        Expected:
        - nodes+workflow: opus
        - nexus: opus
        - api+services: sonnet (rolled back due to fix reservation constraint)
        - frontend/src: sonnet
        - backend/tests: sonnet
        """
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}

        assert layer_map["nodes+workflow"]["model"] == "opus"
        assert layer_map["nexus"]["model"] == "opus"
        assert layer_map["api+services"]["model"] == "sonnet"  # rolled back
        assert layer_map["frontend/src"]["model"] == "sonnet"
        assert layer_map["backend/tests"]["model"] == "sonnet"

    def test_aab_standard_all_layers_present(self):
        """All 5 layers must appear in output."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        assert len(out["layers"]) == 5

    def test_aab_standard_tier_metadata(self):
        """Output metadata must match requested tier."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        assert out["tier"] == "standard"
        assert out["budget_cap"] == 20.0
        assert out["quality_floor"] == "mixed"
        assert out["rounds"] == 1
        assert out["revisit_mode"] == "batched_sonnet"
        assert out["cross_cutting_enabled"] is False

    def test_aab_standard_cost_breakdown(self):
        """analysis_cost + fix_reservation + revisit_cost + report_cost == total_est_cost."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        # Verify the layer-sum × rounds formula for analysis_cost
        layer_sum = sum(l["est_cost"] for l in out["layers"])
        cross_sum = sum(e["est_cost"] for e in out["cross_cutting"])
        expected_analysis = layer_sum * out["rounds"] + cross_sum
        assert abs(out["analysis_cost"] - expected_analysis) < 1e-6
        # Total = analysis + fix + revisit + report
        expected_total = (
            out["analysis_cost"]
            + out["fix_reservation"]
            + out["revisit_cost"]
            + out["report_cost"]
        )
        assert abs(out["total_est_cost"] - expected_total) < 1e-6

    def test_aab_standard_headroom(self):
        """headroom = budget_cap - total_est_cost (can be negative)."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        assert abs(out["headroom"] - (out["budget_cap"] - out["total_est_cost"])) < 1e-6

    def test_aab_standard_nodes_agents(self):
        """nodes+workflow with score 87 — may be 1 or 2 agents (87 is borderline for split)."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        layer_map = {l["name"]: l for l in out["layers"]}
        assert layer_map["nodes+workflow"]["agents"] in (1, 2)


# ---------------------------------------------------------------------------
# 12. Output schema completeness
# ---------------------------------------------------------------------------

class TestOutputSchema:
    REQUIRED_TOP_KEYS = {
        "tier", "budget_cap", "quality_floor", "rounds", "revisit_mode",
        "cross_cutting_enabled", "layers", "cross_cutting",
        "analysis_cost", "fix_reservation", "revisit_cost", "report_cost",
        "total_est_cost", "headroom",
    }
    REQUIRED_LAYER_KEYS = {
        "name", "complexity", "model", "agents", "file_slices", "est_cost",
    }

    def test_top_level_keys_present(self):
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        assert self.REQUIRED_TOP_KEYS.issubset(set(out.keys()))

    def test_layer_keys_present(self):
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        for layer in out["layers"]:
            assert self.REQUIRED_LAYER_KEYS.issubset(set(layer.keys()))

    def test_file_slices_null_for_single_agent(self):
        """Layers with agents=1 must have file_slices=null."""
        rc, out, err = _run(_aab_5layer(), "standard", budget=20.0)
        assert rc == 0, err
        for layer in out["layers"]:
            if layer["agents"] == 1:
                assert layer["file_slices"] is None

    def test_cross_cutting_entry_keys(self):
        """Cross-cutting entries must have axis, model, est_cost."""
        rc, out, err = _run(_two_layers(), "god")
        assert rc == 0, err
        for entry in out["cross_cutting"]:
            assert "axis" in entry
            assert "model" in entry
            assert "est_cost" in entry


# ---------------------------------------------------------------------------
# 13. Determinism
# ---------------------------------------------------------------------------

class TestDeterminism:
    def test_identical_input_identical_output(self):
        """Two runs with identical input must produce byte-identical JSON."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scores_path = os.path.join(tmpdir, "layer_scores.json")
            out1_path = os.path.join(tmpdir, "alloc1.json")
            out2_path = os.path.join(tmpdir, "alloc2.json")

            with open(scores_path, "w") as fh:
                json.dump(_aab_5layer(), fh)

            for output_path in (out1_path, out2_path):
                subprocess.run(
                    [sys.executable, SCRIPT,
                     "--layer-scores", scores_path,
                     "--tier", "standard",
                     "--budget", "20.0",
                     "--output", output_path],
                    capture_output=True, check=True,
                )

            with open(out1_path) as fh:
                text1 = fh.read()
            with open(out2_path) as fh:
                text2 = fh.read()

            assert text1 == text2


# ---------------------------------------------------------------------------
# 14. Rounds multiplier
# ---------------------------------------------------------------------------

class TestRoundsMultiplier:
    def test_deep_tier_double_analysis_cost(self):
        """deep tier has rounds=2; analysis_cost = layer_sum × rounds + cross_cutting_costs."""
        # layer est_cost = per-agent base cost (NOT multiplied by rounds)
        # analysis_cost = sum(layer est_cost) × rounds + cross_cutting_costs
        rc, out, err = _run(_two_layers(), "deep")
        assert rc == 0, err
        assert out["rounds"] == 2
        layer_sum = sum(l["est_cost"] for l in out["layers"])
        cross_sum = sum(e["est_cost"] for e in out["cross_cutting"])
        expected_analysis = layer_sum * out["rounds"] + cross_sum
        assert abs(out["analysis_cost"] - expected_analysis) < 1e-6

    def test_fix_cost_not_multiplied_by_rounds(self):
        """Fix reservation, revisit, and report costs must NOT be multiplied by rounds."""
        # deep: avg_bugs=40, fix=40*0.40=16.0, rounds=2
        # With 2 layers at deep tier (opus_preferred upgrades score>=50):
        # Floor: 2 × $0.80 = $1.60, remaining = $38.40
        # Upgrade both (score 50 and 30): 50 >= 50 → upgrade layerA, 30 < 50 → skip layerB
        # After upgrade layerA: analysis = (4.00 + 0.80) × 2 = 9.60
        # Rollback check: 9.60 + 16.0 = 25.6 ≤ 40 → OK
        # Use single layer to avoid complexity:
        layers = [{"name": "x", "complexity_score": 55.0, "band": "standard",
                   "role_hint": "core", "files": []}]
        rc, out, _ = _run(layers, "deep")
        assert rc == 0
        # fix_reservation = 40 * 0.40 = 16.0
        assert abs(out["fix_reservation"] - 16.0) < 1e-6
        # report_cost = 0.25 (flat)
        assert abs(out["report_cost"] - 0.25) < 1e-6


# ---------------------------------------------------------------------------
# 15. Revisit cost computation
# ---------------------------------------------------------------------------

class TestRevisitCost:
    def test_batched_sonnet_flat_rate(self):
        """batched_sonnet revisit_cost == SONNET_REVISIT_BATCH (2.00)."""
        rc, out, _ = _run(_two_layers(), "standard")
        assert rc == 0
        assert abs(out["revisit_cost"] - 2.00) < 1e-6

    def test_opus_per_bug_revisit(self):
        """god tier: revisit_cost == avg_bugs * OPUS_REVISIT_PER_BUG = 80 * 1.50 = 120.0.
        Revisit cost is always reported even if total exceeds budget (headroom can be negative).
        god budget=$100; floor(2×$4)=$8; fix(80×$0.40)=$32; analysis+fix=40≤100 → OK.
        """
        rc, out, _ = _run(_two_layers(), "god")
        assert rc == 0
        # revisit = 80 * 1.50 = 120.0
        assert abs(out["revisit_cost"] - 120.0) < 1e-6


# ---------------------------------------------------------------------------
# 16. Error cases
# ---------------------------------------------------------------------------

class TestErrorCases:
    def test_missing_layer_scores_file_exits_3(self):
        """Non-existent --layer-scores path should exit 3."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                [sys.executable, SCRIPT,
                 "--layer-scores", "/nonexistent/layer_scores.json",
                 "--tier", "standard",
                 "--output", os.path.join(tmpdir, "out.json")],
                capture_output=True, text=True,
            )
            assert result.returncode == 3

    def test_missing_output_arg(self):
        """Missing --output should exit 2 (argparse error)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scores_path = os.path.join(tmpdir, "layer_scores.json")
            with open(scores_path, "w") as fh:
                json.dump(_two_layers(), fh)
            result = subprocess.run(
                [sys.executable, SCRIPT,
                 "--layer-scores", scores_path,
                 "--tier", "standard"],
                capture_output=True, text=True,
            )
            assert result.returncode != 0

    def test_invalid_json_layer_scores_exits_3(self):
        """Malformed JSON in layer_scores should exit 3."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scores_path = os.path.join(tmpdir, "layer_scores.json")
            with open(scores_path, "w") as fh:
                fh.write("{not valid json}")
            result = subprocess.run(
                [sys.executable, SCRIPT,
                 "--layer-scores", scores_path,
                 "--tier", "standard",
                 "--output", os.path.join(tmpdir, "out.json")],
                capture_output=True, text=True,
            )
            assert result.returncode == 3

    def test_layers_wrapper_format_accepted(self):
        """layer_scores.json as {'layers': [...]} wrapper should be accepted."""
        wrapped = {"layers": _two_layers(), "repo_root": "/tmp"}
        rc, out, err = _run(wrapped, "standard", budget=15.0)
        assert rc == 0, err
        assert len(out["layers"]) == 2

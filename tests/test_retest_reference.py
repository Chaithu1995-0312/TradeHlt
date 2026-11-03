"""setup.retest_reference (2026-11-03, user decision): swept_edge (legacy) vs displacement_pullback.

The pullback arm accepts a RETEST when the close's FM-096 signed retrace of the displacement body
lies in execution_planner.pullback_retest_depth_min..max (inclusive) and FM-028 passes. The
swept-edge arm is the unchanged [PATCH 5] band. Evidence for the change:
docs/analysis/layer-trace-xauusd-1m-2026-11-03.md.
"""
import glob
import json
import math
from types import SimpleNamespace

import pytest

from config_layer.retest_geometry import (
    FAIL_OVEREXTENDED_DISPLACEMENT,
    FAIL_PULLBACK_ABOVE_MAX,
    FAIL_PULLBACK_BELOW_MIN,
    FAIL_PULLBACK_UNAVAILABLE,
    RETEST_REFERENCES,
    evaluate_pullback_retest,
    retest_reference_for,
)
from tests.flow_review.additional_probe import bar, review_engine


def test_retest_reference_mapping_is_strict():
    assert retest_reference_for("swept_edge") == "swept_edge"
    assert retest_reference_for("displacement_pullback") == "displacement_pullback"
    with pytest.raises(ValueError):
        retest_reference_for("pullback")


def test_every_setup_section_declares_retest_reference():
    seen = 0
    for path in glob.glob("configs/production/*.json"):
        with open(path, encoding="utf-8") as fh:
            cfg = json.load(fh)
        if "setup" not in cfg:
            continue
        seen += 1
        assert cfg["setup"].get("retest_reference") in RETEST_REFERENCES, path
    assert seen >= 14


@pytest.mark.parametrize("retrace, ratio, expected", [
    (0.30, 1.0, None),                              # lower edge inclusive
    (0.70, 1.0, None),                              # upper edge inclusive
    (0.45, None, None),                             # FM-028 skipped, as in the swept-edge test
    (0.29, 1.0, FAIL_PULLBACK_BELOW_MIN),
    (-0.2, 1.0, FAIL_PULLBACK_BELOW_MIN),           # extended past the displacement close
    (0.71, 1.0, FAIL_PULLBACK_ABOVE_MAX),
    (1.40, 1.0, FAIL_PULLBACK_ABOVE_MAX),           # back past the displacement open
    (0.45, 2.5, FAIL_OVEREXTENDED_DISPLACEMENT),
    (math.nan, 1.0, FAIL_PULLBACK_UNAVAILABLE),     # FM-096 unavailable must not pass
])
def test_pullback_rule(retrace, ratio, expected):
    assert evaluate_pullback_retest(
        retrace=retrace, displacement_atr_ratio=ratio,
        pullback_min=0.3, pullback_max=0.7, max_displacement_strength=2.0,
    ) == expected


def _setup_override(monkeypatch, **setup_keys):
    from config_layer import production_config as pc
    real = pc.get_prod_section

    def fake(section, version=None):
        out = real(section, version=version)
        return dict(out, **setup_keys) if section == "setup" else out

    monkeypatch.setattr(pc, "get_prod_section", fake)


def _expansion(engine, *, close):
    """LONG EXPANSION: range 60..150 (swept low 60), displacement 100 -> 110 (body 10, range 12)."""
    from config_layer.crt_engine_v2 import CRTState, Direction, Range
    s = engine.state
    s.current_state = CRTState.EXPANSION
    s.direction = Direction.LONG
    s.atr_abs = 10.0
    s.active_range = Range(150.0, 60.0, 105.0, bar(0).timestamp, "RR-TEST", "LONDON", 16)
    s.displacement_candle = bar(9, open=100.0, close=110.0, high=111.0, low=99.0)
    s.sweep_event = SimpleNamespace(double_confirmed=False, sweep_type=None, price=59.0)
    s.bar_features = {"sweep_detected": 1, "candles_since_sweep": 3, "momentum_score": 0.1}
    s.current_candle_index = 12
    return bar(12, close=close)


@pytest.mark.parametrize("close, accepted", [
    (106.0, True),    # retrace 0.4
    (107.0, True),    # retrace 0.3 (inclusive)
    (103.0, True),    # retrace 0.7 (inclusive)
    (108.0, False),   # retrace 0.2
    (102.0, False),   # retrace 0.8
])
def test_engine_pullback_arm(monkeypatch, close, accepted):
    from config_layer.crt_engine_v2 import CRTState
    _setup_override(monkeypatch, retest_reference="displacement_pullback")
    engine = review_engine()
    assert engine.sm._retest_reference == "displacement_pullback"
    candle = _expansion(engine, close=close)
    assert engine.sm.try_expansion_to_retest(engine.state, candle, 10.0) is accepted
    assert (engine.state.current_state == CRTState.RETEST) is accepted


def test_swept_edge_arm_rejects_the_same_pullback():
    """Default arm: close 106 is 46 above the swept low, far outside the edge band."""
    from config_layer.crt_engine_v2 import CRTState
    engine = review_engine()
    assert engine.sm._retest_reference == "swept_edge"
    candle = _expansion(engine, close=106.0)
    assert engine.sm.try_expansion_to_retest(engine.state, candle, 10.0) is False
    assert engine.state.current_state == CRTState.EXPANSION


def test_pullback_needs_signed_retrace(monkeypatch):
    _setup_override(monkeypatch, retest_reference="displacement_pullback",
                    retrace_semantics="legacy_kept_fraction")
    with pytest.raises(ValueError, match="signed_retrace"):
        review_engine()


def test_missing_key_raises(monkeypatch):
    from config_layer import production_config as pc
    real = pc.get_prod_section

    def fake(section, version=None):
        out = dict(real(section, version=version))
        if section == "setup":
            out.pop("retest_reference")
        return out

    monkeypatch.setattr(pc, "get_prod_section", fake)
    with pytest.raises(KeyError):
        review_engine()

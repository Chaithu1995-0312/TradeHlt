"""FR-019: expiry diagnostics must compare retest depth and ceiling in price units."""
import pytest
from additional_probe import bar, expanding_engine


@pytest.mark.xfail(strict=True, reason="FR-019")
def test_expiry_retest_distance_uses_price_unit_ceiling(monkeypatch):
    from config_layer import crt_constructor as constructor
    from config_layer.retest_geometry import evaluate_retest_geometry
    from config_layer.crt_engine_v2 import Range
    engine = expanding_engine()
    cfg = engine.config
    # Oracle is the real retest geometry authority, not a formula copied into this test.
    geometry = evaluate_retest_geometry(
        is_long=True, close=100.5, h_ref=150.0, l_ref=100.0, atr=10.0,
        displacement_range=None, displacement_atr=10.0, retest_depth_max=cfg.retest_depth_max,
        retest_atr_depth_fraction=cfg.retest_atr_depth_fraction,
        retest_min_depth_atr_fraction=cfg.retest_min_depth_atr_fraction,
        max_displacement_strength=cfg.max_displacement_strength)
    assert not geometry.passed, "retest must be rejected so expiry is reachable"
    engine.state.active_range = Range(150.0, 100.0, 125.0, bar(0).timestamp, "FR-019")
    events = []
    monkeypatch.setattr(constructor, "emit_integrity_event", lambda *args: events.append(args))
    action = {}
    engine.state.current_candle_index = 21
    outcome = engine.constructor.step(bar(21, close=100.5), action)
    assert outcome.state_after == "EXPIRED" and action["action"] == "EXPANSION_EXPIRED"
    assert engine.telemetry._expansion_max_depth == geometry.depth_abs, (
        outcome, engine.decider, engine.sm.telemetry is engine.telemetry,
        engine.telemetry._expansion_active)
    payload = next(args[3] for args in events if args[0] == "EXPANSION_EXPIRED")
    expected = max(0.0, geometry.adaptive_ceiling - geometry.depth_abs)
    assert payload["retest_distance_abs"] == pytest.approx(expected), payload

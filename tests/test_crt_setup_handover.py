"""Strict handover protects the execution boundary and persists joined evidence."""
import json
from dataclasses import FrozenInstanceError, fields, replace

import pytest

from config_layer.crt_engine_v2 import CRTState, Direction, SweepEvent, Trade
from config_layer.crt_constructor import CRTConstructor
from config_layer.crt_setup_handover import (
    HANDOVER_SCHEMA_VERSION, HandoverError, capture_handover, validate_handover,
)
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _candle
from tests.test_crt_strict_founding import _expansion, _observation


def _committed(*, resting=False):
    engine, bar = _expansion(index=11)
    st = engine.state
    st.active_range.h_ref = 112.0
    if resting:
        engine.entry_semantics = "resting_order"
    sweep = _candle(8, 92, 93, 89, 91)
    sweep.index = 8
    # Frozen founding reference and size, as RangeDetector records them; the structural score
    # (compute_score) refuses a sweep without them.
    st.sweep_event = SweepEvent(Direction.LONG, 89, sweep, candle_index=8,
                                founding_reference=st.active_range.l_ref,
                                founding_range_size=st.active_range.h_ref - st.active_range.l_ref)
    st.displacement_candle.index = 9
    st.bar_features = bar_features_for_test()
    engine.sm.try_expansion_to_retest = lambda state, candle, atr, ev: engine.sm._commit_retest(
        state, candle, ev, reason="test committed retest", guard_operands=[])
    step = engine.constructor.step(bar, {"action": "NONE"})
    assert step.retest_confirmed
    return engine, bar, step


def _approve_stub(engine, calls=None):
    """Approve every confirmation bar, recording the structural score as the real approval does
    (build_trade refuses a trade without it)."""
    real_score = engine.risk.compute_score

    def _approve(state, conf_candle):
        if calls is not None:
            calls.append((state, conf_candle))
        state.risk_score = real_score(state)
        return True, None, 0.8

    engine.risk.approve_with_soft_conf = _approve


def _pending(*, resting=False):
    engine, bar, step = _committed(resting=resting)
    action = {"action": "NONE"}
    engine._begin_confirmation(bar, action, step=step)
    assert engine.state.evaluating_soft_conf, action
    assert engine.state.construction_handover is not None
    engine.candle_buffer = [bar]
    return engine, bar


def _next(engine, index=12):
    bar = _candle(index, 100, 101, 99, 100.5)
    bar.index = index
    engine.state.current_candle_index = index
    _observation(engine, bar)
    return bar


def test_packet_is_detached_frozen_versioned_and_stably_identified():
    engine, bar, step = _committed()
    first = capture_handover(engine, bar, step)
    assert capture_handover(engine, bar, step) == first
    assert first.schema_version == HANDOVER_SCHEMA_VERSION
    assert len(first.handover_id) == 64
    with pytest.raises(FrozenInstanceError):
        first.handover_id = "changed"
    decoded = first.to_dict()
    decoded["payload"]["locked"]["direction"] = "SHORT"
    assert first.to_dict()["payload"]["locked"]["direction"] == "LONG"
    assert json.loads(json.dumps(first.to_dict())) == first.to_dict()
    assert "construction_handover" not in {f.name for f in fields(Trade)}


@pytest.mark.parametrize("bad", ["no_step", "copied_step", "missing_sweep", "missing_cache",
                                 "bad_cache", "mismatched_retest", "invalid_direction"])
def test_incomplete_commits_are_rejected_before_window_or_build(bad):
    engine, bar, step = _committed(resting=True)
    if bad == "no_step":
        step = None
    elif bad == "copied_step":
        step = replace(step)
    elif bad == "missing_sweep":
        engine.state.sweep_event = None
    elif bad == "missing_cache":
        engine.state.cached_features = None
    elif bad == "bad_cache":
        engine.state.cached_features["body_ratio"] = float("nan")
    elif bad == "mismatched_retest":
        engine.state.retest_candle = _candle(10, 100, 101, 99, 100.5)
    else:
        engine.state.direction = None
    engine.executor.build_trade = lambda *args: pytest.fail("invalid setup reached build")
    action = {}
    engine._begin_confirmation(bar, action, step=step)
    assert action["action"] == "CONSTRUCTION_REJECTED"
    assert engine.state.current_state == CRTState.RANGE
    assert not engine.state.evaluating_soft_conf and engine.state.construction_handover is None
    assert not any(e.event == "BEGIN_SOFT_CONF" for e in engine.state.event_log)
    assert any(e.reason == "construction_handover_invalid" for e in engine.state.event_log)


@pytest.mark.parametrize("changed", ["range", "displacement", "cache", "config", "risk_config", "selector",
                                     "policy", "profile", "packet", "direction", "missing_packet"])
def test_drift_is_rejected_before_risk_or_build(changed):
    engine, bar = _pending()
    if changed == "range":
        engine.state.active_range.h_ref += 1
    elif changed == "displacement":
        engine.state.displacement_candle.close += 0.1
    elif changed == "cache":
        engine.state.cached_features["momentum_score"] += 0.1
    elif changed == "config":
        engine.config = replace(engine.config, ema_fast=engine.config.ema_fast + 1)
    elif changed == "risk_config":
        engine.risk.config = replace(engine.config, score_threshold=0.9)
    elif changed == "selector":
        engine.executor.sl_anchor = "sweep_extreme"
    elif changed == "policy":
        engine.constructor.policy["profiles"]["strict_founding_v1"]["description"] = "changed"
    elif changed == "profile":
        engine.constructor = CRTConstructor(engine)
    elif changed == "packet":
        engine.state.construction_handover = replace(engine.state.construction_handover, handover_id="bad")
    elif changed == "direction":
        engine.state.direction = None
    else:
        engine.state.construction_handover = None
    engine.risk.approve_with_soft_conf = lambda *args: pytest.fail("drift reached approval")
    engine.executor.build_trade = lambda *args: pytest.fail("drift reached build")
    # Isolate this boundary from the earlier reset/trade-management services.
    engine.reset_lg.should_reset = lambda *args: (False, "")
    action = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                   bar_features=bar_features_for_test())
    assert action["action"] == "CONSTRUCTION_REJECTED"
    assert engine.state.current_state == CRTState.RANGE
    assert engine.state.construction_handover is None


def test_new_live_atr_is_validated_without_overwriting_founding_evidence():
    engine, bar = _pending()
    packet = engine.state.construction_handover
    later = _next(engine)
    engine.state.atr_abs = 7.0
    engine.state.atr_observation = replace(engine.state.atr_observation, value=7.0)
    engine.state.ema_fast_val = 101
    validate_handover(engine, later)
    assert packet.to_dict()["payload"]["founding_atr"]["value"] != 7.0
    engine.state.atr_observation = replace(engine.state.atr_observation, bar_index=11)
    with pytest.raises(HandoverError, match="ATR_BAR_MISMATCH"):
        validate_handover(engine, later)


def test_rejection_flattens_unconfirmed_order_even_after_selector_change():
    engine, bar = _pending(resting=True)
    trade = engine.state.active_trade
    assert trade is not None and trade.status == "OPEN"
    engine.entry_semantics = "legacy"
    with pytest.raises(HandoverError):
        validate_handover(engine, _next(engine))
    action = {}
    engine._reject_handover(bar, action, "selector changed")
    assert action["action"] == "TRADE_UNCONFIRMED" and trade.status == "UNCONFIRMED"
    assert engine.state.construction_handover is None
    assert any(e.event == "TRADE_UNCONFIRMED" for e in engine.state.event_log)


@pytest.mark.parametrize("resting", [False, True])
def test_valid_handover_reaches_existing_approval_and_trade_services(resting):
    engine, bar = _pending(resting=resting)
    packet = engine.state.construction_handover
    engine.reset_lg.should_reset = lambda *args: (False, "")
    engine._session_name_at = lambda candle: "LONDON"
    calls = []
    _approve_stub(engine, calls)
    action = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                   bar_features=bar_features_for_test())
    assert calls and engine.state.current_state == CRTState.EXECUTION
    assert action["action"] == ("TRADE_CONFIRMED" if resting else "TRADE_OPENED")
    assert engine.state.construction_handover is packet
    events = [e for e in engine.state.event_log if e.event == action["action"]]
    assert len(events) == 1
    assert events[0].metadata["construction_handover"]["handover_id"] == packet.handover_id


def test_existing_events_persist_detached_packet_with_run_and_trade_join(tmp_path):
    from runtime.backtest_v2 import ReportWriter
    engine, bar = _pending(resting=True)
    packet = engine.state.construction_handover
    engine.ev_log.record("TRADE_CONFIRMED", bar, metadata={"id": engine.state.active_trade.id})
    writer = ReportWriter(str(tmp_path), "TEST", run_id="handover-test")
    path = writer._write_events([e.to_dict() for e in engine.state.event_log], run_id="handover-test")
    with open(path, encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream]
    relevant = [r for r in records if r["event"] in {"BEGIN_SOFT_CONF", "TRADE_OPENED", "TRADE_CONFIRMED"}]
    assert len(relevant) == 3
    assert all(r["run_id"] == "handover-test" for r in relevant)
    assert all(r["metadata"]["construction_handover"] == packet.to_dict() for r in relevant)
    opened = next(r for r in relevant if r["event"] == "TRADE_OPENED")
    assert opened["metadata"]["id"] == engine.state.active_trade.id
    relevant[0]["metadata"]["construction_handover"]["payload"]["locked"]["direction"] = "SHORT"
    assert packet.to_dict()["payload"]["locked"]["direction"] == "LONG"


def test_reset_clears_packet_and_legacy_events_have_no_packet():
    engine, bar = _pending()
    engine.sm.reset_to_range(engine.state, "Post-resolution reset", bar, engine.ev_log)
    assert engine.state.construction_handover is None
    event = engine.ev_log.record("BEGIN_SOFT_CONF", bar)
    assert "construction_handover" not in event.metadata

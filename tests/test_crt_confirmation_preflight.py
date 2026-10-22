"""Pending strict handovers are checked before geometry and feed consumers."""
from dataclasses import replace
from datetime import timedelta, timezone

import pytest

from config_layer.crt_constructor import CRTConstructor
from config_layer.crt_setup_handover import HandoverError
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _candle
from tests.test_crt_setup_handover import _pending


def _fail(*args, **kwargs):
    pytest.fail("unadmitted pending setup/bar reached a service")


@pytest.mark.parametrize("resting", [False, True])
@pytest.mark.parametrize("drift", ["range", "displacement", "cache", "selector", "policy",
                                  "config", "risk_config", "packet"])
def test_drift_preempts_atr_reset_and_position_services(resting, drift):
    engine, founding = _pending(resting=resting)
    st = engine.state
    trade = st.active_trade
    before_buffer, before_atr = list(engine.candle_buffer), st.atr_observation
    if drift == "range":
        st.active_range = None
    elif drift == "displacement":
        st.displacement_candle = None
    elif drift == "cache":
        st.cached_features = None
    elif drift == "selector":
        engine.entry_semantics = "approval_bar_legacy" if resting else "resting_order"
    elif drift == "policy":
        engine.decider = "resolver"
    elif drift == "config":
        engine.config = replace(engine.config, atr_period=0)
    elif drift == "risk_config":
        engine.risk.config = replace(engine.config, score_threshold=0.9)
    else:
        st.construction_handover = None
    engine.detector.compute_atr_with_provenance = _fail
    engine.reset_lg.should_reset = _fail
    engine._intrabar_trigger_price = _fail
    engine._displacement_origin_kill = _fail
    engine.executor.update_trade = _fail
    engine.risk.approve_with_soft_conf = _fail
    bar = _candle(12, 100, 101, 80, 100.5)  # would cross the resting stop
    action = engine.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    assert action["action"] == ("TRADE_UNCONFIRMED" if resting else "CONSTRUCTION_REJECTED")
    assert st.current_candle_index == 12 and bar.index == 12
    assert engine.candle_buffer == before_buffer and st.atr_observation is before_atr
    assert st.current_state.name == "RANGE" and st.construction_handover is None
    if resting:
        assert trade.status == "UNCONFIRMED"
        assert not any(e.event in {"TRADE_STOPPED", "TRADE_TP1", "TRADE_ABORTED"} for e in st.event_log)


@pytest.mark.parametrize("bad", ["nan_close", "inf_high", "missing_open", "bad_bounds",
                                "naive_time", "nonutc_time", "invalid_counter"])
def test_bad_bar_has_no_state_event_buffer_or_order_side_effects_and_can_retry(bad):
    engine, founding = _pending(resting=True)
    st = engine.state
    packet, trade = st.construction_handover, st.active_trade
    bar = _candle(12, 100, 101, 99, 100.5)
    if bad == "nan_close":
        bar.close = float("nan")
    elif bad == "inf_high":
        bar.high = float("inf")
    elif bad == "missing_open":
        bar.open = None
    elif bad == "bad_bounds":
        bar.low = 102
    elif bad == "naive_time":
        bar.timestamp = bar.timestamp.replace(tzinfo=None)
    elif bad == "nonutc_time":
        bar.timestamp = bar.timestamp.astimezone(timezone(timedelta(hours=1)))
    else:
        st.current_candle_index = True
    before = (st.current_candle_index, list(engine.candle_buffer), st.atr_abs, st.atr_observation,
              st.ema_fast_val, st.ema_slow_val, st.bar_features, len(st.event_log), bar.index)
    original_atr = engine.detector.compute_atr_with_provenance
    engine.detector.compute_atr_with_provenance = _fail
    with pytest.raises(HandoverError):
        engine.process_candle(bar, "HTF-1", bar_features=None)
    assert before == (st.current_candle_index, engine.candle_buffer, st.atr_abs, st.atr_observation,
                      st.ema_fast_val, st.ema_slow_val, st.bar_features, len(st.event_log), bar.index)
    assert st.construction_handover is packet and st.active_trade is trade and trade.status == "OPEN"
    engine.detector.compute_atr_with_provenance = original_atr
    if bad == "invalid_counter":
        st.current_candle_index = 11  # caller repairs its counter before retry
    engine.risk.approve_with_soft_conf = lambda *args: (False, None, 0.1)
    result = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                    bar_features=bar_features_for_test())
    assert st.current_candle_index == 12 and st.evaluating_soft_conf
    assert st.construction_handover is packet and trade.status == "OPEN", result


def test_valid_resting_bar_keeps_reset_then_fill_then_approval_order():
    engine, founding = _pending(resting=True)
    calls = []
    reset, update = engine.reset_lg.should_reset, engine.executor.update_trade
    engine.reset_lg.should_reset = lambda *args: calls.append("reset") or reset(*args)
    engine.executor.update_trade = lambda *args: calls.append("fill") or update(*args)
    engine.risk.approve_with_soft_conf = lambda *args: calls.append("approval") or (False, None, 0.1)
    engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                          bar_features=bar_features_for_test())
    assert calls == ["reset", "fill", "approval"]


def test_valid_stop_still_fills_before_confirmation():
    engine, founding = _pending(resting=True)
    engine.risk.approve_with_soft_conf = _fail
    result = engine.process_candle(_candle(12, 100, 101, 80, 100.5), "HTF-1",
                                    bar_features=bar_features_for_test())
    assert result["action"] == "TRADE_STOPPED"
    assert engine.state.active_trade.status == "STOPPED"


def test_legacy_pending_confirmation_does_not_use_strict_preflight(monkeypatch):
    import config_layer.crt_engine_v2 as module
    engine, founding = _pending()
    engine.constructor = CRTConstructor(engine)
    engine.state.construction_handover = None
    monkeypatch.setattr(module, "inspect_pending_bar", _fail)
    monkeypatch.setattr(module, "validate_handover_lock", _fail)
    engine.risk.approve_with_soft_conf = lambda *args: (False, None, 0.1)
    engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                          bar_features=bar_features_for_test())
    assert engine.state.evaluating_soft_conf

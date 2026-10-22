"""CRTConstructor + SetupContext (CH-crt-combined-constructor B2).

The structural dispatch moved out of CRTEngine.process_candle unchanged; real-corpus parity is
checked against the BTCUSD M15 H4-clock baseline. These floors pin what the move must keep:
one setup-memory owner, the within-candle order, intermediate hops recorded separately from the
displayed state, RETEST over EXPIRED on the same bar, the engine's strict TTL boundary, HTF
protection of EXPANSION, and shadow-memory restoration.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from config_layer.crt_constructor import (
    STRUCTURAL_STATES, ConstructionStep, CRTConstructor,
)
from config_layer.crt_engine_v2 import (
    Candle, CRTState, Direction, EngineState, Range, SweepEvent,
)
from config_layer.crt_setup_context import SETUP_FIELDS, SetupContext
from config_layer.state_identity import VALID_TRANSITIONS
from tests.helpers.crt_config import bar_features_for_test, crt_config_for_test, crt_engine_for_test

_T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
_MAX_AGE = 4


def _candle(i: int, o: float, h: float, l: float, c: float) -> Candle:
    return Candle(timestamp=_T0 + timedelta(minutes=15 * i), open=o, high=h, low=l, close=c)


def _engine():
    return crt_engine_for_test(crt_config_for_test(
        max_expansion_age_candles=_MAX_AGE, max_expansion_age_hours=0.0))


def _range(htf_id: str = "HTF-1") -> Range:
    return Range(h_ref=110.0, l_ref=90.0, equilibrium=100.0, formed_at=_T0,
                 htf_candle_id=htf_id, session="LONDON")


def _in_expansion(engine, entry_idx: int = 10) -> None:
    st = engine.state
    st.active_range = _range()
    st.current_state = CRTState.EXPANSION
    st.direction = Direction.LONG
    st.displacement_candle = _candle(entry_idx - 1, 95.0, 104.0, 94.0, 103.0)
    st._expansion_entry_idx = entry_idx
    st._expansion_entry_ts = None
    st.atr_abs = 2.0


def _bar(engine, i: int) -> Candle:
    """The next candle at index i, as process_candle would have numbered it."""
    engine.state.current_candle_index = i
    c = _candle(i, 100.0, 101.0, 99.0, 100.5)
    c.index = i
    return c


# ── One setup-memory owner ─────────────────────────────────────────────────────────────────

def test_engine_state_holds_exactly_one_setup_context():
    engine = _engine()
    assert engine.constructor.context is engine.state.setup
    engine.state.direction = Direction.SHORT
    engine.state.pending_displacement_ttl = 3
    assert engine.constructor.context.direction is Direction.SHORT
    assert engine.constructor.context.pending_displacement_ttl == 3


def test_setup_fields_are_not_duplicated_on_engine_state():
    st = EngineState(direction=Direction.LONG, active_range=_range(), atr_abs=2.0)
    assert st.setup.direction is Direction.LONG and st.active_range is st.setup.active_range
    assert not set(SETUP_FIELDS) & set(EngineState.__dataclass_fields__)
    assert "current_state" not in SETUP_FIELDS and "active_trade" not in SETUP_FIELDS
    assert EngineState().setup is not EngineState().setup          # no shared default


def test_unregistered_constructor_profile_is_rejected():
    with pytest.raises(ValueError):
        CRTConstructor(object(), profile="combined")


def test_constructor_owns_only_structural_states():
    assert CRTState.RETEST not in STRUCTURAL_STATES
    assert CRTState.EXECUTION not in STRUCTURAL_STATES
    assert CRTState.EXPIRED in STRUCTURAL_STATES


# ── Intermediate hops vs displayed state ───────────────────────────────────────────────────

def test_shadow_resume_records_both_hops_and_restores_memory():
    engine = _engine()
    st = engine.state
    pending = _candle(3, 95.0, 104.0, 94.0, 103.0)
    st.active_range = _range("HTF-2")
    st.current_state = CRTState.SHADOW_PENDING
    st.pending_displacement_candle = pending
    st.pending_displacement_dir = Direction.LONG
    st.pending_displacement_ttl = 2
    st.pending_displacement_formed_idx = 3
    st.sweep_event = SweepEvent(direction=Direction.LONG, price=89.0,
                                candle=_candle(7, 92.0, 93.0, 89.0, 91.0), candle_index=7)

    step = engine.constructor.step(_bar(engine, 8), {"action": "NONE"})

    assert isinstance(step, ConstructionStep)
    assert [(t["from"], t["to"]) for t in step.transitions] == [
        ("SHADOW_PENDING", "SWEEP"), ("SWEEP", "EXPANSION")]
    assert step.state_before == "SHADOW_PENDING" and step.state_after == "EXPANSION"
    assert step.action == "SHADOW_EXPANSION_CONFIRMED"
    # every recorded hop is an identity edge; the collapsed display is not
    assert all(CRTState[t["to"]] in VALID_TRANSITIONS[CRTState[t["from"]]] for t in step.transitions)
    assert CRTState.EXPANSION not in VALID_TRANSITIONS[CRTState.SHADOW_PENDING]
    # shadow memory consumed, displacement restored from it
    assert st.displacement_candle is pending and st.direction is Direction.LONG
    assert st.pending_displacement_candle is None and st.pending_displacement_ttl == 0
    assert st._came_from_shadow is True


def test_shadow_direction_mismatch_is_a_leak_reset():
    engine = _engine()
    st = engine.state
    st.active_range = _range()
    st.current_state = CRTState.SHADOW_PENDING
    st.pending_displacement_candle = _candle(3, 95.0, 104.0, 94.0, 103.0)
    st.pending_displacement_dir = Direction.LONG
    st.sweep_event = SweepEvent(direction=Direction.SHORT, price=111.0,
                                candle=_candle(7, 108.0, 111.0, 107.0, 108.0), candle_index=7)
    step = engine.constructor.step(_bar(engine, 8), {"action": "NONE"})
    assert step.action == "SHADOW_LEAK" and step.state_after == "RANGE"
    assert st.pending_displacement_candle is None


# ── EXPANSION: RETEST over EXPIRED, TTL boundary ───────────────────────────────────────────

def _stub_retest(engine, passes: bool):
    def _try(state, candle, atr, ev):
        if not passes:
            return False
        return engine.sm._transition(state, CRTState.RETEST, "stub retest", candle, ev)
    engine.sm.try_expansion_to_retest = _try


def test_retest_wins_over_expiry_on_the_same_bar():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=True)
    step = engine.constructor.step(_bar(engine, 10 + _MAX_AGE + 5), {"action": "NONE"})
    assert step.retest_confirmed and step.state_after == "RETEST"
    assert [t["to"] for t in step.transitions] == ["RETEST"]


def test_ttl_equal_to_limit_does_not_expire_engine_boundary():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=False)
    step = engine.constructor.step(_bar(engine, 10 + _MAX_AGE), {"action": "NONE"})
    assert step.state_after == "EXPANSION" and step.transitions == ()


def test_ttl_past_limit_expires_then_resets_next_bar():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=False)
    step = engine.constructor.step(_bar(engine, 10 + _MAX_AGE + 1), {"action": "NONE"})
    assert step.state_after == "EXPIRED" and step.action == "EXPANSION_EXPIRED"
    step = engine.constructor.step(_bar(engine, 10 + _MAX_AGE + 2), {"action": "NONE"})
    assert step.state_after == "RANGE" and step.action == "EXPANSION_TTL_RESET"


# ── Engine integration: reset precedence, confirmation hand-over ───────────────────────────

def test_expansion_survives_an_htf_flip_and_reports_no_step_action_for_engine_reset():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=False)
    engine.state.current_candle_index = 11
    out = engine.process_candle(_candle(12, 100.0, 101.0, 99.0, 100.5), "HTF-2",
                                bar_features=bar_features_for_test())
    assert engine.state.current_state == CRTState.EXPANSION       # protected from every reset
    assert out["action"] == "NONE"


def test_confirmed_retest_opens_the_engine_confirmation_service():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=True)
    engine.state.current_candle_index = 11
    out = engine.process_candle(_candle(12, 100.0, 101.0, 99.0, 100.5), "HTF-1",
                                bar_features=bar_features_for_test())
    assert out["action"] == "RETEST_CONFIRMED"
    assert engine.state.evaluating_soft_conf is True and engine.state.soft_conf_candles == 0
    assert any(e.event == "BEGIN_SOFT_CONF" for e in engine.state.event_log)


def test_setup_context_dataclass_has_no_trade_or_state_track():
    names = {f for f in SETUP_FIELDS}
    assert not names & {"current_state", "active_trade", "risk_score", "atr_abs",
                        "evaluating_soft_conf", "cached_features"}
    assert SetupContext().direction is Direction.NONE

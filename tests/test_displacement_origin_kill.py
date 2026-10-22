"""SEM-021 Displacement-Origin Invalidation — the floor.

Five things are protected here, in descending order of how badly a failure would mislead:

  CLOSE-TRIGGERED  a wick through the origin that closes back INSIDE must not fire. This is
                   the property the whole rule's measurability rests on: F-087 put the
                   same-bar ambiguity band of every extreme-reading arm at 0.261R, 12-15x the
                   0.0198-0.0212R spread it would be used to measure, versus ~0.0005R for
                   close/elapsed-time arms. An extreme-triggered variant is not a slightly
                   different rule, it is an unrankable one.
  DEFAULT-INERT    with the flag off the rule must be a structural no-op, not a rule that
                   happens not to fire on the fixtures. A silently-inert arm is
                   indistinguishable from one measured and found ineffective (F-083, F-085).
  ORIGIN SURVIVAL  the origin is captured on the Trade, because reset_to_range moves
                   state.displacement_candle into pending_displacement_candle while the trade
                   may still be open.
  PRECEDENCE       the two config arms are NOT equivalent and must be separable.
  FAIL-CLOSED      an unrecognised precedence raises rather than defaulting, so a typo cannot
                   produce a run mislabelled as the other arm.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from tests.helpers.crt_config import crt_config_for_test

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config_layer.crt_engine_v2 import (  # noqa: E402
    Candle,
    Direction,
    ExecutionEngine,
    Trade,
)
from config_layer.state_identity import CRTConfig  # noqa: E402
from runtime.backtest_v2 import _resolve_exit  # noqa: E402
from tests.helpers.crt_config import crt_engine_for_test, execution_engine_for_test, reset_logic_for_test  # noqa: F401


# ── helpers ──────────────────────────────────────────────────────────────────────────
def _candle(o: float, h: float, l: float, c: float, idx: int = 1) -> Candle:
    return Candle(timestamp=None, open=o, high=h, low=l, close=c, volume=1000.0, index=idx)


def _trade(direction: Direction, origin: float | None, status: str = "OPEN") -> Trade:
    is_long = direction == Direction.LONG
    entry = 100.0
    t = Trade(
        id="T-1",
        direction=direction,
        entry_price=entry,
        sl_price=99.0 if is_long else 101.0,
        tp1_price=102.0 if is_long else 98.0,
        tp2_price=104.0 if is_long else 96.0,
        displacement_origin=origin,
    )
    t.status = status
    return t


class _Runner:
    """Minimal host exposing the predicate under test, without booting a full engine."""

    def __init__(self, cfg: CRTConfig):
        self.config = cfg

    from config_layer.crt_engine_v2 import CRTEngine as _E  # noqa: N801
    _displacement_origin_kill = _E._displacement_origin_kill


def _cfg(**kw) -> CRTConfig:
    return crt_config_for_test(**kw)


# ── CLOSE-TRIGGERED: the load-bearing property ───────────────────────────────────────
def test_long_kill_fires_when_close_is_below_the_displacement_origin():
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    t = _trade(Direction.LONG, origin=99.5)
    assert r._displacement_origin_kill(t, _candle(100.0, 100.2, 98.0, 99.0)) is True


def test_short_kill_fires_when_close_is_above_the_displacement_origin():
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    t = _trade(Direction.SHORT, origin=100.5)
    assert r._displacement_origin_kill(t, _candle(100.0, 102.0, 99.8, 101.0)) is True


@pytest.mark.parametrize(
    "direction,origin,bar",
    [
        # long: low pierces 99.5 but the bar closes back above it
        (Direction.LONG, 99.5, (100.0, 100.4, 98.2, 100.1)),
        # short: high pierces 100.5 but the bar closes back below it
        (Direction.SHORT, 100.5, (100.0, 101.9, 99.6, 99.9)),
    ],
)
def test_a_wick_through_the_origin_that_closes_back_inside_does_NOT_fire(direction, origin, bar):
    """THE test. If this ever passes on a wick, the rule has become extreme-triggered and
    inherits F-087's 0.261R ambiguity band -- 12-15x the effect it would be used to measure --
    i.e. it stops being rankable from M15 OHLC at all."""
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    t = _trade(direction, origin=origin)
    assert r._displacement_origin_kill(t, _candle(*bar)) is False


def test_close_exactly_at_the_origin_does_not_fire():
    """Strict inequality: `at` the origin is not `beyond` it."""
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    assert r._displacement_origin_kill(
        _trade(Direction.LONG, origin=99.5), _candle(100.0, 100.2, 99.0, 99.5)
    ) is False


# ── DEFAULT-INERT ────────────────────────────────────────────────────────────────────
def test_disabled_by_default_and_inert_even_on_a_violating_bar():
    assert crt_config_for_test().displacement_origin_kill_enabled is False
    r = _Runner(_cfg())  # defaults
    t = _trade(Direction.LONG, origin=99.5)
    assert r._displacement_origin_kill(t, _candle(100.0, 100.2, 98.0, 99.0)) is False


def test_missing_origin_is_fail_quiet_not_fail_open():
    """A trade with no displacement origin must behave exactly as before this rule existed."""
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    t = _trade(Direction.LONG, origin=None)
    assert r._displacement_origin_kill(t, _candle(100.0, 100.2, 90.0, 91.0)) is False


@pytest.mark.parametrize("status", ["PENDING", "TP2", "STOPPED", "STOPPED_STRUCTURAL"])
def test_kill_does_not_reanimate_a_non_live_trade(status):
    r = _Runner(_cfg(displacement_origin_kill_enabled=True))
    t = _trade(Direction.LONG, origin=99.5, status=status)
    assert r._displacement_origin_kill(t, _candle(100.0, 100.2, 98.0, 99.0)) is False


# ── ORIGIN SURVIVAL ──────────────────────────────────────────────────────────────────
def test_displacement_origin_is_a_trade_field_not_an_engine_state_read():
    """Captured on the Trade at build time. reset_to_range moves
    state.displacement_candle into pending_displacement_candle while the trade may still be
    open, so an engine-state read at kill time would silently no-op after any reset."""
    import dataclasses
    names = {f.name for f in dataclasses.fields(Trade)}
    assert "displacement_origin" in names
    t = _trade(Direction.LONG, origin=99.5)
    assert t.displacement_origin == 99.5


# ── close_structural booking ─────────────────────────────────────────────────────────
def test_structural_close_books_at_the_bar_close_not_at_the_origin():
    """Booking at the origin would assume a fill at a level the bar may never have offered
    after the trigger became knowable -- lookahead wearing a structural argument."""
    ex = execution_engine_for_test(crt_config_for_test())
    t = _trade(Direction.LONG, origin=99.5)
    assert ex.close_structural(t, 99.0) == "STOPPED_STRUCTURAL"
    assert t.pnl == pytest.approx(99.0 - 100.0)   # close, not origin (which would be -0.5)
    assert t.status == "STOPPED_STRUCTURAL"


def test_structural_close_after_tp1_keeps_the_partial_and_only_kills_the_runner():
    """This is what 'preempts the SEM-017 trail' means concretely: the TP1 fill genuinely
    happened and is kept; only the runner that the half-way trail would have carried is cut."""
    ex = execution_engine_for_test(crt_config_for_test())
    t = _trade(Direction.LONG, origin=99.5, status="TP1")
    t.partial_pnl = 1.0
    assert ex.close_structural(t, 99.0) == "STOPPED_STRUCTURAL"
    assert t.pnl == pytest.approx(1.0 + 0.5 * (99.0 - 100.0))


def test_structural_close_is_a_noop_on_an_already_closed_trade():
    ex = execution_engine_for_test(crt_config_for_test())
    t = _trade(Direction.LONG, origin=99.5, status="STOPPED")
    assert ex.close_structural(t, 99.0) == "UNCHANGED"


# ── PRECEDENCE + FAIL-CLOSED ─────────────────────────────────────────────────────────
def test_both_precedence_arms_are_constructible_and_distinct():
    a = _cfg(displacement_origin_kill_enabled=True, displacement_origin_kill_precedence="after_resting_fills")
    b = _cfg(displacement_origin_kill_enabled=True, displacement_origin_kill_precedence="absolute")
    assert a.displacement_origin_kill_precedence != b.displacement_origin_kill_precedence


def test_default_precedence_is_after_resting_fills():
    assert crt_config_for_test().displacement_origin_kill_precedence == "after_resting_fills"


def test_unknown_precedence_fails_closed():
    """A typo must NOT silently fall back. The two arms are not equivalent, so a run
    mislabelled as the other arm is worse than a crash -- it looks like evidence."""
    with pytest.raises(ValueError, match="displacement_origin_kill_precedence"):
        _cfg(displacement_origin_kill_precedence="fires_first")


def test_enabled_flag_rejects_non_bool():
    with pytest.raises(ValueError, match="displacement_origin_kill_enabled"):
        _cfg(displacement_origin_kill_enabled="true")


# ── shadow-config containment ────────────────────────────────────────────────────────
def test_the_arm_is_enabled_on_active_by_explicit_gated_decision():
    """D1 (2026-09-28, commit 97d563bc, EPIC-84 F1) turned this arm ON in the active config
    by explicit user decision -- the "requires freeze-pin re-certification" gate this test
    used to enforce as a permanent OFF was satisfied, not bypassed: the freeze pin was
    re-certified in the same program (source_sha_refresh covering active_config), and full
    XAUUSD parity (engine 7112/7112, resolver 47197/47197, layer_trace 94406/94406, oracle
    565884/565884, trades 3/3, all byte-identical baseline-tree vs D1-tree; the kill event
    never fires on this corpus) measured the flip as decision-neutral. This test now pins
    the DECLARED state (ON on active, and the shadow config retains its own ON declaration
    too) rather than a permanent OFF -- a dated policy update per CLAUDE.md 6.2 rule 4
    (superseding, not silently inverting, the prior "shadow-only" assertion)."""
    import json
    active = Path("configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    act = json.loads(Path(f"configs/production/{active}.json").read_text(encoding="utf-8"))
    assert act["crt_engine"]["displacement_origin_kill_enabled"] is True, (
        "SEM-021 is ON on active by D1 (97d563bc); if this reads False the config has "
        "drifted from the D1 decision -- either restore it or file a new dated waiver"
    )
    shadow = json.loads(
        Path("configs/production/v2_dispkill_shadow_2026_08.json").read_text(encoding="utf-8")
    )
    assert shadow["crt_engine"]["displacement_origin_kill_enabled"] is True


# ── backtest_v2._resolve_exit: STOPPED_STRUCTURAL must not collapse into STOPPED ──────
# close_structural() emits action="TRADE_STOPPED_STRUCTURAL". "TRADE_STOPPED" is a substring
# of that, so a naive `"STOPPED" in action` dispatch (the pre-fix bug) silently mislabels and
# misprices it as an ordinary SL touch. These pin the fix at the dispatch layer directly,
# without booting a full BacktestRunner loop.

def test_structural_stop_books_at_candle_close_not_sl_price():
    t = _trade(Direction.LONG, origin=99.5, status="OPEN")
    c = _candle(100.5, 100.8, 100.2, 100.6)   # close=100.6, distinct from sl_price=99.0
    exit_raw, reason = _resolve_exit(
        "TRADE_STOPPED_STRUCTURAL", t, "OPEN", c,
        partial_tp_enabled=False, partial_tp_fraction=0.5,
    )
    assert reason == "STOPPED_STRUCTURAL"
    assert exit_raw == pytest.approx(c.close)
    assert exit_raw != pytest.approx(t.sl_price)


def test_structural_stop_after_tp1_blends_toward_candle_close_not_sl_price():
    t = _trade(Direction.LONG, origin=99.5, status="TP1")
    c = _candle(100.5, 100.8, 100.2, 100.6)
    exit_raw, reason = _resolve_exit(
        "TRADE_STOPPED_STRUCTURAL", t, "TP1", c,
        partial_tp_enabled=True, partial_tp_fraction=0.5,
    )
    assert reason == "TP1_STRUCTURAL_STOP"
    expected = 0.5 * t.tp1_price + 0.5 * c.close
    assert exit_raw == pytest.approx(expected)
    # the pre-fix behaviour would have blended toward sl_price instead of candle.close
    assert exit_raw != pytest.approx(0.5 * t.tp1_price + 0.5 * t.sl_price)


def test_genuine_stop_is_unaffected_by_the_structural_branch():
    """The real TRADE_STOPPED path (ExecutionEngine.update_trade) must be byte-identical."""
    t = _trade(Direction.LONG, origin=None, status="OPEN")
    c = _candle(100.5, 100.8, 100.2, 100.6)
    exit_raw, reason = _resolve_exit(
        "TRADE_STOPPED", t, "OPEN", c,
        partial_tp_enabled=False, partial_tp_fraction=0.5,
    )
    assert (exit_raw, reason) == (t.sl_price, "STOPPED")


def test_genuine_stop_after_tp1_still_blends_toward_sl_price():
    t = _trade(Direction.LONG, origin=None, status="TP1")
    c = _candle(100.5, 100.8, 100.2, 100.6)
    exit_raw, reason = _resolve_exit(
        "TRADE_STOPPED", t, "TP1", c,
        partial_tp_enabled=True, partial_tp_fraction=0.5,
    )
    assert reason == "TP1_BE_STOP"
    assert exit_raw == pytest.approx(0.5 * t.tp1_price + 0.5 * t.sl_price)


@pytest.mark.parametrize(
    "action,trade_status,partial_tp_enabled,expected_exit_attr,expected_reason",
    [
        ("TRADE_TP2", "OPEN", False, "tp2_price", "TP2"),
        ("TRADE_TP1", "OPEN", False, "tp1_price", "TP1"),
    ],
)
def test_tp_paths_unaffected_by_the_extraction(
    action, trade_status, partial_tp_enabled, expected_exit_attr, expected_reason,
):
    t = _trade(Direction.LONG, origin=None, status=trade_status)
    c = _candle(100.5, 100.8, 100.2, 100.6)
    exit_raw, reason = _resolve_exit(
        action, t, trade_status, c,
        partial_tp_enabled=partial_tp_enabled, partial_tp_fraction=0.5,
    )
    assert (exit_raw, reason) == (getattr(t, expected_exit_attr), expected_reason)


def test_tp2_after_tp1_blends_toward_tp2_unchanged():
    t = _trade(Direction.LONG, origin=None, status="TP1")
    c = _candle(100.5, 100.8, 100.2, 100.6)
    exit_raw, reason = _resolve_exit(
        "TRADE_TP2", t, "TP1", c,
        partial_tp_enabled=True, partial_tp_fraction=0.5,
    )
    assert reason == "TP1_TP2"
    assert exit_raw == pytest.approx(0.5 * t.tp1_price + 0.5 * t.tp2_price)


# CPU alignment regression: no-touch bars must reach structural-close and TTL services.
def _idle_alignment_position(direction, status):
    from dataclasses import replace
    from tests.test_crt_position_admission import _live
    engine = _live()
    trade = engine.state.active_trade
    trade.direction = direction
    trade.entry_price = 100.0
    is_long = direction == Direction.LONG
    trade.sl_price = (95.0 if is_long else 105.0) if status == "OPEN" else (
        101.0 if is_long else 99.0)
    trade.tp1_price, trade.tp2_price = (102.0, 104.0) if is_long else (98.0, 96.0)
    trade.partial_pnl = 1.0 if status == "TP1" else 0.0
    trade.pnl = trade.partial_pnl
    trade.status = status
    engine.config = replace(engine.config,
        displacement_origin_kill_enabled=True,
        displacement_origin_kill_precedence="after_resting_fills")
    return engine, trade


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
@pytest.mark.parametrize("status", ["OPEN", "TP1"])
def test_idle_update_returns_unchanged_without_mutating_live_position(direction, status):
    from copy import deepcopy
    engine, trade = _idle_alignment_position(direction, status)
    price = 100.0 if status == "OPEN" else (101.2 if direction == Direction.LONG else 98.8)
    before = deepcopy(trade)
    assert engine.executor.update_trade(trade, price) == "UNCHANGED"
    assert trade == before


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
@pytest.mark.parametrize("status", ["OPEN", "TP1"])
@pytest.mark.parametrize("exit_service", ["structural", "ttl"])
def test_idle_bar_reaches_real_structural_and_timeout_services(direction, status, exit_service):
    from tests.test_crt_constructor import _candle as bar
    from tests.helpers.crt_config import bar_features_for_test
    engine, trade = _idle_alignment_position(direction, status)
    is_long = direction == Direction.LONG
    if status == "OPEN":
        candle = bar(13, 100.0, 100.5, 99.5, 100.0)
        origin = 100.2 if is_long else 99.8
        expected_pnl = 0.0
    else:
        candle = bar(13, 101.2, 101.4, 101.1, 101.2) if is_long else (
            bar(13, 98.8, 98.9, 98.6, 98.8))
        origin = 101.3 if is_long else 98.7
        expected_pnl = 1.6
    trade.displacement_origin = origin if exit_service == "structural" else None
    engine.trade_ttl_candles = 1 if exit_service == "ttl" else None
    result = engine.process_candle(candle, "HTF-1", bar_features=bar_features_for_test())
    expected = "STOPPED_STRUCTURAL" if exit_service == "structural" else "TIMEOUT"
    assert trade.status == expected
    assert result["action"] == "TRADE_" + expected
    assert trade.pnl == pytest.approx(expected_pnl)
    assert any(event.event == "TRADE_" + expected for event in engine.state.event_log)

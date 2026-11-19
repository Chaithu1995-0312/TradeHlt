"""TP1 partial must reach the ledger (net-R trace, 2026-10-01).

The runner closes a trade on the bar `process_candle` reports TRADE_TP2 / TRADE_STOPPED. By then
`ExecutionEngine.update_trade` has already overwritten `trade.status` (TP1 -> TP2/STOPPED), so
reading the status AFTER `process_candle` made `_resolve_exit`'s TP1 blend branches unreachable:
CRT-0003 (run_20260930_163142) was booked entirely at TP2 although the engine banked half at TP1.

Existing `_resolve_exit` unit tests passed `trade_status="TP1"` by hand and could not see this. So:
  (1) drive a REAL engine trade through TP1 then TP2 / trail stop and feed `_resolve_exit` the
      status the trade ENTERED the closing bar with -> blended exit;
  (2) show the post-update status would have produced the unblended (wrong) exit;
  (3) source-order guard: the runner captures that status BEFORE calling process_candle and passes
      it to `_resolve_exit`.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import CRTState, Direction
from runtime.backtest_v2 import _resolve_exit
from tests.test_entry_chain import _APPROVE, _BENIGN, _RETEST_BAR, _c, _engine, _step

_SRC = Path(__file__).resolve().parents[1] / "src" / "runtime" / "backtest_v2.py"


def _open_legacy_trade():
    eng = _engine("approval_bar_legacy", approve=_APPROVE)
    _step(eng, _c(0, *_RETEST_BAR))
    assert _step(eng, _c(1, *_BENIGN))["action"] == "TRADE_OPENED"
    t = eng.state.active_trade
    assert t.direction == Direction.LONG
    return eng, t


def _to_tp1(eng, t):
    r = _step(eng, _c(2, 92.6, t.tp1_price + 0.05, 92.4, t.tp1_price - 0.1))
    assert r["action"] == "TRADE_TP1" and t.status == "TP1"


def test_tp1_then_tp2_books_the_blend_not_the_full_tp2():
    eng, t = _open_legacy_trade()
    _to_tp1(eng, t)
    pre = t.status                                            # what the runner now captures
    candle = _c(3, t.tp1_price, t.tp2_price + 0.1, t.tp1_price - 0.1, t.tp2_price)
    r = _step(eng, candle)
    assert r["action"] == "TRADE_TP2" and t.status == "TP2"   # engine overwrote the status
    exit_raw, reason = _resolve_exit(r["action"], t, pre, candle, True, 0.5)
    assert reason == "TP1_TP2"
    assert exit_raw == pytest.approx(0.5 * t.tp1_price + 0.5 * t.tp2_price)
    # the engine's own accounting agrees with the blended exit
    assert t.pnl == pytest.approx(exit_raw - t.entry_price)
    # the OLD call (post-update status) books the full TP2 -- the defect
    assert _resolve_exit(r["action"], t, t.status, candle, True, 0.5) == (t.tp2_price, "TP2")


def test_tp1_then_trail_stop_books_the_blend():
    eng, t = _open_legacy_trade()
    _to_tp1(eng, t)
    trail = t.sl_price                                        # half-way trail set at TP1
    pre = t.status
    candle = _c(3, t.tp1_price - 0.2, t.tp1_price - 0.1, trail - 0.3, trail - 0.2)
    r = _step(eng, candle)
    assert r["action"] == "TRADE_STOPPED"
    exit_raw, reason = _resolve_exit(r["action"], t, pre, candle, True, 0.5)
    assert reason == "TP1_BE_STOP"
    assert exit_raw == pytest.approx(0.5 * t.tp1_price + 0.5 * trail)
    assert _resolve_exit(r["action"], t, t.status, candle, True, 0.5) == (trail, "STOPPED")


def test_tp_hit_counters_count_blended_partial_reasons():
    """Source pin (MetricsEngine.compute needs a full journal/capital to call). The behaviour is
    proved end-to-end by the full-corpus rerun: CRT-0003 closes as TP1_TP2 and the summary still
    reports tp1_hits=1, tp2_hits=1."""
    import inspect

    from runtime.backtest_v2 import MetricsEngine

    src = inspect.getsource(MetricsEngine.compute)
    assert 't.exit_reason.startswith("TP1_")' in src
    assert 't.exit_reason in ("TP2", "TP1_TP2")' in src


def test_runner_captures_status_before_process_candle_and_passes_it():
    tree = ast.parse(_SRC.read_text(encoding="utf-8"))
    # The per-bar loop (capture, shared driver, exit resolution) lives in `iter_steps`; `run` only
    # wraps it since the iterator split (backtest_v2.py).
    run = next(n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == "iter_steps")
    capture = call = resolve = None
    for node in ast.walk(run):
        if (isinstance(node, ast.Assign) and capture is None
                and any(getattr(t, "id", None) == "_pre_trade_status" for t in node.targets)):
            capture = node.lineno
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "driver"
                and node.func.attr == "process" and call is None):
            call = node.lineno
        if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_resolve_exit"
                and resolve is None):
            resolve = node
    assert capture and call and resolve is not None
    assert capture < call < resolve.lineno, "capture, shared driver and exit resolution must stay ordered"
    import inspect
    from runtime.crt_bar_driver import CRTBarDriver
    assert "self.engine.process_candle(" in inspect.getsource(CRTBarDriver.process)
    status_arg = resolve.args[2]
    assert isinstance(status_arg, ast.Name) and status_arg.id == "_trade_status"
    seg = ast.get_source_segment(_SRC.read_text(encoding="utf-8"), run)
    assert "_pre_trade_status if _pre_trade_status is not None" in seg


# F-123: current-candle partials must survive a following structural close.
def _f123_position(direction, precedence="after_resting_fills", tp1_at_entry=False):
    from dataclasses import replace
    eng, trade = _open_legacy_trade()
    eng._intrabar_exits = True
    eng.config = replace(eng.config, displacement_origin_kill_enabled=True,
                         displacement_origin_kill_precedence=precedence)
    trade.direction = direction
    trade.entry_price = 100.0
    trade.sl_price = 95.0 if direction == Direction.LONG else 105.0
    trade.tp1_price = 100.0 if tp1_at_entry else (102.0 if direction == Direction.LONG else 98.0)
    trade.tp2_price = 104.0 if direction == Direction.LONG else 96.0
    trade.displacement_origin = 101.0 if direction == Direction.LONG else 99.0
    trade.partial_pnl = trade.pnl = 0.0
    return eng, trade


def _f123_resolve(result, trade, pre, candle, enabled=True, fraction=0.5):
    # Also runs against the old signature: missing engine evidence stays missing.
    evidence = ({"tp1_filled_this_bar": result["tp1_filled_this_bar"]}
                if "tp1_filled_this_bar" in result else {})
    return _resolve_exit(result["action"], trade, pre, candle, enabled, fraction, **evidence)


@pytest.mark.parametrize("direction,fraction,expected", [
    (Direction.LONG, 0.5, 101.25), (Direction.SHORT, 0.5, 98.75),
    (Direction.LONG, 0.3, 100.95), (Direction.SHORT, 0.3, 99.05),
])
def test_f123_same_bar_partial_reaches_structural_ledger(direction, fraction, expected):
    from datetime import timezone
    from dataclasses import replace
    from features.feature_schema import CANONICAL_FEATURES
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    eng, trade = _f123_position(direction)
    journal = TradeJournal("SYNTHETIC", 1.0, SlippageModel(0.0, 42),
                           CapitalCurve(100000.0, 1.0, False), sl_atr_buffer=0.2)
    opened = _c(1, *_BENIGN)
    opened = replace(opened, timestamp=opened.timestamp.replace(tzinfo=timezone.utc))
    journal.on_trade_opened(trade, opened, 1, 0.8, [], "HTF", "LONDON",
                            1.0, 0.0, [0.0] * len(CANONICAL_FEATURES))
    pre = trade.status
    candle = _c(2, 100.0, 103.0, 99.0, 100.5) if direction == Direction.LONG else (
        _c(2, 100.0, 101.0, 97.0, 99.5))
    result = _step(eng, candle)
    assert result["action"] == "TRADE_STOPPED_STRUCTURAL"
    assert trade.status == "STOPPED_STRUCTURAL" and pre == "OPEN"
    assert trade.partial_pnl == pytest.approx(1.0)
    exit_raw, reason = _f123_resolve(result, trade, pre, candle, fraction=fraction)
    assert exit_raw == pytest.approx(expected)
    assert reason == "TP1_STRUCTURAL_STOP"
    assert result["tp1_filled_this_bar"] is True
    closed = replace(candle, timestamp=candle.timestamp.replace(tzinfo=timezone.utc))
    row = journal.on_trade_closed(trade, exit_raw, reason, closed, 2, 1.0, 0.0)
    assert row.exit_price_fill == pytest.approx(expected)
    assert len(journal.closed) == 1 and journal.open_trade is None
    if fraction == 0.5:
        assert trade.pnl == pytest.approx(1.25)
        assert row.pnl_pips_raw == pytest.approx(1.25)
        assert row.pnl_rr_raw == pytest.approx(0.25)


@pytest.mark.parametrize("direction,expected", [(Direction.LONG, 100.25), (Direction.SHORT, 99.75)])
def test_f123_zero_amount_partial_is_still_an_actual_fill(direction, expected):
    eng, trade = _f123_position(direction, tp1_at_entry=True)
    pre = trade.status
    candle = _c(2, 100., 103., 99., 100.5) if direction == Direction.LONG else (
        _c(2, 100., 101., 97., 99.5))
    result = _step(eng, candle)
    assert trade.partial_pnl == 0.0
    exit_raw, reason = _f123_resolve(result, trade, pre, candle)
    assert exit_raw == pytest.approx(expected)
    assert reason == "TP1_STRUCTURAL_STOP"
    assert result["tp1_filled_this_bar"] is True


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
@pytest.mark.parametrize("arm", ["absolute", "no_target_touch"])
def test_f123_no_partial_is_invented_when_tp1_did_not_fill(direction, arm):
    eng, trade = _f123_position(direction, precedence="absolute" if arm=="absolute" else "after_resting_fills")
    pre = trade.status
    if direction == Direction.LONG:
        candle = _c(2, 100., 103. if arm=="absolute" else 101.5, 99., 100.5)
    else:
        candle = _c(2, 100., 101., 97. if arm=="absolute" else 98.5, 99.5)
    result = _step(eng, candle)
    assert result["action"] == "TRADE_STOPPED_STRUCTURAL"
    assert not result.get("tp1_filled_this_bar", False)
    assert trade.partial_pnl == 0.0
    assert _f123_resolve(result, trade, pre, candle) == (candle.close, "STOPPED_STRUCTURAL")


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
def test_f123_disabled_partial_accounting_keeps_full_close_basis(direction):
    eng, trade = _f123_position(direction)
    candle = _c(2, 100., 103., 99., 100.5) if direction == Direction.LONG else (
        _c(2, 100., 101., 97., 99.5))
    result = _step(eng, candle)
    assert _f123_resolve(result, trade, "OPEN", candle, enabled=False) == (
        candle.close, "STOPPED_STRUCTURAL")


@pytest.mark.parametrize("direction,expected", [(Direction.LONG, 101.75), (Direction.SHORT, 98.25)])
def test_f123_previous_bar_partial_is_blended_once(direction, expected):
    eng, trade = _f123_position(direction)
    trade.displacement_origin = 102.0 if direction == Direction.LONG else 98.0
    first = _c(2, 100., 103.1, 99., 103.) if direction == Direction.LONG else (
        _c(2, 100., 101., 96.9, 97.))
    assert _step(eng, first)["action"] == "TRADE_TP1"
    pre = trade.status
    last = _c(3, 101.5, 102., 101.25, 101.5) if direction == Direction.LONG else (
        _c(3, 98.5, 98.75, 98., 98.5))
    result = _step(eng, last)
    assert result["action"] == "TRADE_STOPPED_STRUCTURAL"
    assert not result.get("tp1_filled_this_bar", False)
    exit_raw, reason = _f123_resolve(result, trade, pre, last)
    assert exit_raw == pytest.approx(expected)
    assert reason == "TP1_STRUCTURAL_STOP"
    assert trade.pnl == pytest.approx(1.75)

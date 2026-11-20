"""CH-live-sl-anchor (2026-10-15): config-gated live SL anchor + shared CRT bar driver.

The live hook's stop was anchored to THIS bar's low/high while the backtest's sits beyond the
displacement candle (or sweep wick). `execution_planner.live_sl_anchor` selects:
  current_bar      legacy, default on the active config, byte-identical
  crt_engine_stop  the stop `ExecutionEngine.stop_price` would place now, read from a shadow
                   CRTEngine the LiveRailFeeder drives through runtime.crt_bar_driver.CRTBarDriver
                   (the object BacktestRunner.run itself uses); no setup -> named REJECT.

Floors here: the strict key + its values, the reject paths (never a fall-back anchor), the
TP formula staying one authority (compute_crt_levels), the legacy feeder emitting nothing
new, and (slow, corpus-gated) bar-by-bar parity between the live shadow (features recomputed
per bar, as live does) and a batch-fed driver (features from one pipeline pass, as the
backtest does) on real XAUUSD bars.
"""
from __future__ import annotations

import json
from datetime import timedelta
from itertools import islice
from pathlib import Path

import pytest

from core.gate_intelligence import compute_crt_levels
from runtime.live_engine_hook import LIVE_SL_ANCHORS, _live_sl_anchor_stop

_REPO = Path(__file__).resolve().parents[2]
_CORPUS = _REPO / "data" / "mt5" / "XAUUSD_M15.csv"


def _plan(direction: int, entry: float) -> dict:
    return {"direction": direction, "entry_price": entry, "execution_id": "X-1"}


def _shadow(long=(None, "no_displacement_candle"), short=(None, "no_displacement_candle")) -> dict:
    return {1: {"stop": long[0], "reason": long[1]}, -1: {"stop": short[0], "reason": short[1]}}


# ── config ────────────────────────────────────────────────────────────────────

def test_active_config_declares_the_legacy_anchor() -> None:
    version = (_REPO / "configs/production/ACTIVE_VERSION").read_text().strip()
    cfg = json.loads((_REPO / f"configs/production/{version}.json").read_text(encoding="utf-8"))
    assert cfg["execution_planner"]["live_sl_anchor"] == "current_bar"
    assert "live_sl_anchor" not in cfg["params"]   # outside params: config hash unchanged


def test_key_is_strict_and_values_are_closed() -> None:
    with pytest.raises(KeyError):
        _live_sl_anchor_stop({}, {}, _plan(1, 100.0))
    with pytest.raises(ValueError):
        _live_sl_anchor_stop({"live_sl_anchor": "displacement"}, {}, _plan(1, 100.0))
    assert LIVE_SL_ANCHORS == ("current_bar", "crt_engine_stop")


def test_current_bar_is_a_no_op() -> None:
    assert _live_sl_anchor_stop({"live_sl_anchor": "current_bar"},
                                {"crt_shadow_stop": _shadow(long=(90.0, ""))},
                                _plan(1, 100.0)) == (None, None)


# ── crt_engine_stop: stop or named reject, never a fall-back ──────────────────

_ENGINE = {"live_sl_anchor": "crt_engine_stop"}


def test_engine_stop_is_used_for_the_plan_direction() -> None:
    stop, reject = _live_sl_anchor_stop(
        _ENGINE, {"crt_shadow_stop": _shadow(long=(97.5, ""))}, _plan(1, 100.0))
    assert (stop, reject) == (97.5, None)


@pytest.mark.parametrize("trade_data, plan, reason", [
    ({}, _plan(1, 100.0), "no_crt_shadow"),
    ({"crt_shadow_stop": _shadow()}, _plan(1, 100.0), "no_displacement_candle"),
    ({"crt_shadow_stop": _shadow(short=(None, "direction_mismatch:engine=LONG"))},
     _plan(-1, 100.0), "direction_mismatch:engine=LONG"),
    ({"crt_shadow_stop": _shadow(long=(101.0, ""))}, _plan(1, 100.0), "inverted_sl"),
    ({"crt_shadow_stop": _shadow(short=(99.0, ""))}, _plan(-1, 100.0), "inverted_sl"),
])
def test_engine_stop_rejects_with_a_named_reason(trade_data, plan, reason) -> None:
    stop, reject = _live_sl_anchor_stop(_ENGINE, trade_data, plan)
    assert stop is None
    assert reject["decision"] == "reject"
    assert reject["risk_reason"] == f"sl_anchor_unavailable:{reason}"
    assert reject["final_position_size"] == 0.0


# ── TP stays one formula ──────────────────────────────────────────────────────

def test_compute_crt_levels_legacy_unchanged_and_override_keeps_r_multiples() -> None:
    legacy = compute_crt_levels(100.0, 1, 98.0, 101.0, 2.0, 0.2, 1.5, 2.0)
    assert legacy == compute_crt_levels(100.0, 1, 98.0, 101.0, 2.0, 0.2, 1.5, 2.0, sl_override=None)
    assert legacy["sl"] == pytest.approx(97.6)
    over = compute_crt_levels(100.0, 1, 98.0, 101.0, 2.0, 0.2, 1.5, 2.0, sl_override=96.0)
    assert over["sl"] == 96.0 and over["risk_dist"] == pytest.approx(4.0)
    assert over["tp1"] == pytest.approx(106.0) and over["tp2"] == pytest.approx(108.0)
    short = compute_crt_levels(100.0, -1, 99.0, 102.0, 2.0, 0.2, 1.0, 2.0, sl_override=103.0)
    assert (short["tp1"], short["tp2"]) == (pytest.approx(97.0), pytest.approx(94.0))


# ── wiring ────────────────────────────────────────────────────────────────────

def test_backtest_reexports_the_driver_owned_classes() -> None:
    import runtime.backtest_v2 as bt
    import runtime.crt_bar_driver as drv
    assert bt.HTFBuilder is drv.HTFBuilder
    assert bt.GapDetector is drv.GapDetector


def test_no_shadow_on_the_legacy_config() -> None:
    from runtime.live_rail_orchestrator import build_crt_shadow_if_configured
    assert build_crt_shadow_if_configured("XAUUSD") is None


def test_legacy_feeder_emits_no_shadow_key() -> None:
    from tests.test_live_rail_feeder import _PORTFOLIO, _bar
    from runtime.live_rail_feeder import CRT_SHADOW_KEY, LiveRailFeeder

    feeder = LiveRailFeeder(symbol="XAUUSD", timeframe="M15")
    for i in range(feeder.warmup_rows + 2):
        feeder.push(_bar(i))
    assert CRT_SHADOW_KEY not in feeder.as_trade_data(_bar(feeder.warmup_rows + 1), _PORTFOLIO)


# ── parity on real bars (slow, corpus-gated) ──────────────────────────────────

@pytest.mark.slow
@pytest.mark.skipif(not _CORPUS.exists(), reason="XAUUSD corpus not on disk (gitignored data/)")
def test_live_shadow_matches_batch_driver_bar_by_bar() -> None:
    """The live shadow (features recomputed every bar from the growing window, as the live
    rail does) and a driver fed one batch pipeline pass (as BacktestRunner does) agree on
    every bar: CRT state and the stop each direction would get. Window = the first 200
    corpus bars, which contain shadow stops in BOTH directions (non-vacuity asserted)."""
    from features.bar_feature_frame import BarFeatureFrame
    from inout.live_rail.types import ClockBasis, ClosedBar, VenueName
    from runtime.backtest_v2 import CandleLoader
    from runtime.crt_bar_driver import CRTShadowEngine
    from runtime.live_rail_feeder import CRT_SHADOW_KEY, LiveRailFeeder

    candles = list(islice(CandleLoader(str(_CORPUS), "XAUUSD").stream(), 0, 200))
    assert len(candles) == 200
    from features.market_calendar import calendar_for_instrument
    batch = BarFeatureFrame.from_candles(candles, calendar=calendar_for_instrument("XAUUSD"))
    ref = CRTShadowEngine.from_prod_config("XAUUSD")
    live = CRTShadowEngine.from_prod_config("XAUUSD")
    feeder = LiveRailFeeder(symbol="XAUUSD", timeframe="M15", crt_shadow=live)

    stops = {1: 0, -1: 0}
    for i, c in enumerate(candles):
        ref.on_bar(c, batch.for_candle(c))
        bar = ClosedBar(candle=c, extras={}, symbol="XAUUSD", clock_basis=ClockBasis.BROKER_LOCAL,
                        venue=VenueName.TICKDB, n_ticks=1, period_start=c.timestamp,
                        period_end=c.timestamp + timedelta(minutes=15))
        feeder.push(bar)
        assert live.driver.engine.state.current_state == ref.driver.engine.state.current_state, i
        for d in (1, -1):
            assert live.stop_for(d) == ref.stop_for(d), (i, d)
            stops[d] += ref.stop_for(d)[0] is not None
        if feeder.ready():
            shadow = feeder.as_trade_data(bar, {
                "account_balance": 1.0, "total_open_risk_pct": 0.0, "trades_today": 0,
                "daily_loss_pct": 0.0, "open_positions": 0, "positions": {}})[CRT_SHADOW_KEY]
            assert shadow == {d: dict(zip(("stop", "reason"), ref.stop_for(d))) for d in (1, -1)}
    assert stops[1] > 0 and stops[-1] > 0, stops

"""SB-01 / SB-02 (strategy FM/policy boundary review, 2026-10-27): the live strategy boundary.

SB-01 — S1 reads the NAMED session label as text (live supplies ``london``); it used to float() it.
SB-02 — the typed strategy context travels beside the canonical features (the FeatureStore frame
        replaces the flat dict, so a flat copy is dropped) and is validated before the merge.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from config_layer.crt_engine_v2 import Candle                            # noqa: E402
from features import strategy_context as sc                             # noqa: E402
from features.feature_schema import CANONICAL_FEATURES as _CF            # noqa: E402
from inout.live_rail.types import ClockBasis, ClosedBar, VenueName       # noqa: E402
from runtime.live_rail_feeder import LiveRailFeeder                      # noqa: E402
from strategies import s01_crt_wrapper                                   # noqa: E402
from strategies.base_strategy import BaseStrategy, MissingStrategyInput  # noqa: E402
from strategies.s01_crt_wrapper import S01CRTWrapper                     # noqa: E402

_NEUTRAL = {**{k: 0.0 for k in _CF}, "rsi_14": 50.0, "volume_ratio": 1.0, "volatility_ratio": 1.0}
BAR = {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": "2026-01-02T01:00:00"}
PORTFOLIO = {"account_balance": 10_000.0, "total_open_risk_pct": 0.0, "trades_today": 0,
             "daily_loss_pct": 0.0, "open_positions": 0, "positions": {}}


# ── SB-01 ────────────────────────────────────────────────────────────────────

def test_label_is_the_strict_text_read():
    assert BaseStrategy._label({"session": "london"}, "session") == "london"
    assert BaseStrategy._label({"session": 1.0}, "session") == "1.0"
    with pytest.raises(MissingStrategyInput):
        BaseStrategy._label({}, "session")
    with pytest.raises(MissingStrategyInput):
        BaseStrategy._label({"session": None}, "session")


@pytest.mark.parametrize("session", ["london", 1.0])
def test_s1_scores_a_named_or_numeric_session(monkeypatch, session):
    """Named ``london`` used to raise ValueError in float() BEFORE the scorer; both now reach it."""
    seen = {}

    def fake_compute(trade_id, features, context):
        seen["trade_id"] = trade_id
        return {"score": 0.0}

    monkeypatch.setattr(s01_crt_wrapper.crt_engine, "compute", fake_compute)
    result = S01CRTWrapper("XAUUSD", "M15").compute({**_NEUTRAL, "session": session}, {"close": 2600.0})
    assert result.signal == "NO_TRADE"
    assert seen["trade_id"] == f"S1_XAUUSD_{session}"


# ── SB-02: the envelope contract ─────────────────────────────────────────────

def test_missing_envelope_merges_nothing_and_supplied_empty_is_distinct():
    assert sc.validate_context(None, BAR, _NEUTRAL) is None
    empty = sc.build_context({}, **BAR)
    assert sc.validate_context(empty, BAR, _NEUTRAL) == {}


def test_valid_envelope_round_trips_its_values():
    vals = {"bb_upper": 2610.0, "fvg_zone_side": 1.0, "fvg_zone_high": 2605.0}
    assert sc.validate_context(sc.build_context(vals, **BAR), BAR, _NEUTRAL) == vals


@pytest.mark.parametrize("field,value", [("instrument", "EURUSD"), ("timeframe", "H1"),
                                         ("timestamp", "2026-01-02T01:15:00")])
def test_wrong_bar_identity_is_rejected(field, value):
    env = sc.build_context({"bb_upper": 2610.0}, **{**BAR, field: value})
    with pytest.raises(ValueError, match="not"):
        sc.validate_context(env, BAR, _NEUTRAL)


def test_unknown_colliding_and_wrongly_typed_values_are_rejected():
    for bad, match in [({"not_a_context_key": 1.0}, "CONTEXT_SCHEMA"),
                       ({"bb_upper": float("nan")}, "finite price"),
                       ({"fvg_zone_side": 0.5}, "-1/0/\\+1")]:
        with pytest.raises(ValueError, match=match):
            sc.validate_context(sc.build_context(bad, **BAR), BAR, _NEUTRAL)
    with pytest.raises(ValueError, match="collides"):
        sc.validate_context(sc.build_context({"bb_upper": 1.0}, **BAR), BAR, {**_NEUTRAL, "bb_upper": 2.0})


def test_kinds_cover_every_context_column_and_id_timestamp_values_are_not_floated():
    assert set(sc.CONTEXT_SCHEMA) == set(sc.CONTEXT_COLUMNS)
    assert set(sc.CONTEXT_SCHEMA.values()) <= set(sc.CONTEXT_KINDS)
    assert sc._context_value("id", "ob-1") == "ob-1"
    assert sc._context_value("id", None) is None
    assert sc._context_value("timestamp", None) is None
    assert sc._context_value("price", float("nan")) is None
    assert sc._context_value("side", float("nan")) == 0.0


def test_row_context_values_is_the_backtest_composition(live_chain_arrays):
    arrays, row, canonical = live_chain_arrays
    bar = {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": "t"}
    vals = sc.row_context_values(arrays, row, bar, canonical)
    assert vals == sc.context_for_row(arrays, row) and "bb_upper" in vals
    assert sc.row_context_values(None, row, bar, canonical) == {}             # supplied-empty, as before
    with pytest.raises(ValueError, match="collides"):                         # a canonical key shadowed
        sc.row_context_values(arrays, row, bar, {**canonical, "bb_upper": 1.0})


def test_no_context_column_shadows_a_canonical_feature():
    assert not set(sc.CONTEXT_COLUMNS) & set(_CF)


# ── SB-02: the real feeder -> builder -> FeatureStore -> merge chain ─────────

def _bar(i: int, seed: int = 7) -> ClosedBar:
    rng = np.random.default_rng(seed + i)
    close = 2000.0 + float(np.cumsum(rng.normal(0.0, 0.4, i + 1))[-1])
    open_ = close - float(rng.normal(0.0, 0.2))
    high = max(close + abs(float(rng.normal(0.0, 0.3))), open_, close)
    low = min(close - abs(float(rng.normal(0.0, 0.3))), open_, close)
    ts = datetime(2026, 1, 2, 1, 0, tzinfo=timezone.utc) + timedelta(minutes=15 * i)
    candle = Candle(timestamp=ts, open=open_, high=high, low=low, close=close,
                    volume=float(100 + i), index=i)
    return ClosedBar(candle=candle, extras={}, symbol="XAUUSD", clock_basis=ClockBasis.BROKER_LOCAL,
                     venue=VenueName.TICKDB, n_ticks=1, period_start=ts, period_end=ts + timedelta(minutes=15))


@pytest.fixture(scope="module")
def live_chain_arrays():
    """The enriched frame of a warmed-up window, as the backtest holds it."""
    import pandas as pd
    from features.feature_pipeline import FeaturePipeline
    bars = [_bar(i).candle for i in range(LiveRailFeeder(symbol="XAUUSD", timeframe="M15").warmup_rows + 1)]
    frame = pd.DataFrame([{"timestamp": c.timestamp, "open": c.open, "high": c.high, "low": c.low,
                           "close": c.close, "volume": c.volume} for c in bars])
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert(None)
    frame.attrs["instrument"] = "XAUUSD"
    pipeline = FeaturePipeline(frame, timeframe="M15")
    enriched, _ = pipeline.run()
    arrays = sc.context_arrays(enriched, pipeline._fp_cfg["swing_window"])
    return arrays, len(enriched) - 1, {k: 0.0 for k in _CF}


@pytest.fixture(scope="module")
def live_chain():
    from runtime import live_engine_hook as hook
    feeder = LiveRailFeeder(symbol="XAUUSD", timeframe="M15")
    last = None
    for i in range(feeder.warmup_rows + 1):
        last = _bar(i)
        feeder.push(last)
    td = feeder.as_trade_data(last, PORTFOLIO)
    hook._load_engine_config()
    ohlcv, aux = hook._build_ohlcv_and_auxiliary(td)
    frame = hook._feature_store.process(last.candle.index, td["timestamp"], ohlcv, aux)
    return td, frame.features


def test_feeder_emits_one_typed_envelope_for_the_bar(live_chain):
    td, _ = live_chain
    env = td[sc.STRATEGY_CONTEXT_KEY]
    assert env["bar"] == {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": td["timestamp"]}
    assert env["values"]                                   # the bands / sides are present after warmup
    assert set(env["values"]) <= set(sc.CONTEXT_COLUMNS)


def test_featurestore_drops_the_flat_context_but_the_envelope_restores_it(live_chain):
    td, engine_input = live_chain
    assert not set(sc.CONTEXT_COLUMNS) & set(engine_input)        # the SB-02 defect, reproduced
    bar = {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": td["timestamp"]}
    values = sc.validate_context(td[sc.STRATEGY_CONTEXT_KEY], bar, engine_input)
    strategy_input = {**engine_input, **values}
    assert {"bb_upper", "bb_lower"} <= set(strategy_input)
    assert not set(sc.CONTEXT_COLUMNS) & set(engine_input)        # engine_input itself is untouched

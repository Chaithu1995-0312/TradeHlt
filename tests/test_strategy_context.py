"""features.strategy_context (FM-142..146) and the strategies that consume it (2026-10-21).

Pins: direction matching, missing-vs-zero handling, completed-bar context, one producer for every
caller, and the S2 / S4 / S5 / S7 / S9 migrations.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from features import strategy_context as sc                              # noqa: E402
from strategies.s02_mean_reversion import S02MeanReversion               # noqa: E402
from strategies.s04_stat_arb import S04StatArb                           # noqa: E402
from strategies.s05_grid import S05Grid                                  # noqa: E402
from strategies.s07_news_sentiment import S07NewsSentiment               # noqa: E402
from strategies.s09_pattern_recog import S09PatternRecog                 # noqa: E402

# Strategies read schema slots STRICTLY (2026-10-21, no defaults in code): a test vector carries
# every canonical slot, neutral values unless a test overrides them.
from features.feature_schema import CANONICAL_FEATURES as _CF   # noqa: E402
_NEUTRAL = {**{k: 0.0 for k in _CF}, "rsi_14": 50.0, "volume_ratio": 1.0, "volatility_ratio": 1.0}
CLOSE, ATR = 2600.0, 5.0


def _cfg(section: str, **overrides) -> dict:
    """The strategy's ACTIVE config section (every tunable lives in config), with test overrides."""
    from config_layer.production_config import get_prod_section
    return {**get_prod_section("strategy_engine")[section], **overrides}
WEIGHTS = {"hammer": 0.8, "pin_lower": 0.7, "dragonfly_doji": 0.6, "engulfing_bull": 0.9, "morning_star": 1.0,
           "shooting_star": 0.8, "pin_upper": 0.7, "gravestone_doji": 0.6, "engulfing_bear": 0.9}


def no_zones() -> dict:
    return {f"{k}_zone_side": 0.0 for k in sc.ZONE_KINDS}


# ── FM-143 directional rejection ─────────────────────────────────────────────

def test_rejection_matches_direction_only():
    f = {**_NEUTRAL, "pin_lower": 1.0}
    assert sc.rejection_support(f, "BUY") and not sc.rejection_support(f, "SELL")
    f = {**_NEUTRAL, "shooting_star": 1.0}
    assert sc.rejection_support(f, "SELL") and not sc.rejection_support(f, "BUY")
    with pytest.raises(ValueError):
        sc.rejection_support(f, "LONG")


# ── FM-144 pattern evidence ──────────────────────────────────────────────────

def test_pattern_score_is_the_max_weight_on_the_matching_side():
    f = {**_NEUTRAL, "hammer": 1.0, "engulfing_bull": 1.0, "shooting_star": 1.0}
    assert sc.pattern_evidence_score(f, "BUY", WEIGHTS) == pytest.approx(0.9)
    assert sc.pattern_evidence_score(f, "SELL", WEIGHTS) == pytest.approx(0.8)
    assert sc.pattern_evidence_score(_NEUTRAL, "BUY", WEIGHTS) == 0.0
    with pytest.raises(KeyError):                         # a missing slot is never read as 0
        sc.pattern_evidence_score({}, "BUY", WEIGHTS)


def test_pattern_weights_must_be_complete_and_bounded():
    with pytest.raises(KeyError):
        sc.pattern_evidence_score({**_NEUTRAL, "hammer": 1.0}, "BUY", {"hammer": 0.8})
    with pytest.raises(ValueError):
        sc.pattern_evidence_score({**_NEUTRAL, "hammer": 1.0}, "BUY", {**WEIGHTS, "hammer": 1.5})


# ── FM-145 zone proximity ────────────────────────────────────────────────────

def test_zone_proximity_direction_inside_and_radius():
    f = {**no_zones(), "order_block_zone_side": 1.0, "order_block_zone_high": 2598.0, "order_block_zone_low": 2594.0}
    assert sc.zone_proximity(f, "BUY", 2596.0, ATR, 1.0) == 1.0                 # inside
    assert sc.zone_proximity(f, "BUY", 2600.5, ATR, 1.0) == pytest.approx(0.5)  # 2.5 above, radius 5
    assert sc.zone_proximity(f, "BUY", 2610.0, ATR, 1.0) == 0.0                 # beyond the radius
    assert sc.zone_proximity(f, "SELL", 2596.0, ATR, 1.0) == 0.0                # support zone ≠ SELL


def test_zone_proximity_missing_is_none_not_zero():
    assert sc.zone_proximity({}, "BUY", CLOSE, ATR, 1.0) is None
    assert sc.zone_proximity(no_zones(), "BUY", CLOSE, ATR, 1.0) == 0.0


# ── FM-146 quote spread ──────────────────────────────────────────────────────

def test_quote_spread_fraction_and_missing():
    assert sc.quote_spread_fraction(2599.5, 2600.5) == pytest.approx(1.0 / 2600.0)
    for bid, ask in ((None, 2600.0), (2601.0, 2600.0), (0.0, 1.0), ("x", 1.0)):
        assert sc.quote_spread_fraction(bid, ask) is None


# ── FM-142 producer: the zones the finders report, completed-bar, one producer ──

def test_pipeline_emits_zone_bounds_that_agree_with_the_presence_slots():
    from data_ingestion.corpus_store import load
    from features.feature_pipeline import FeaturePipeline
    f = load("data/mt5/XAUUSD_M15.csv", "XAUUSD").frame()
    ts = pd.to_datetime(f["timestamp"])
    s = f[(ts >= pd.Timestamp("2026-04-01", tz=ts.dt.tz)) & (ts < pd.Timestamp("2026-04-08", tz=ts.dt.tz))]
    s = s.reset_index(drop=True)
    s.attrs = f.attrs
    e, _ = FeaturePipeline(s, timeframe="M15").run()
    for kind, present in (("order_block", "order_block_present"), ("fvg", "fvg_present"),
                          ("breaker", "breaker_present"), ("mitigation_block", "mitigation_block_present"),
                          ("rejection_bull", "rejection_bull_present"), ("rejection_bear", "rejection_bear_present")):
        side = e[f"{kind}_zone_side"].to_numpy()
        assert np.array_equal(side != 0, e[present].to_numpy() > 0), kind
        has = side != 0
        assert np.all(e[f"{kind}_zone_high"].to_numpy()[has] >= e[f"{kind}_zone_low"].to_numpy()[has])
        assert np.all(np.isnan(e[f"{kind}_zone_high"].to_numpy()[~has]))
    ctx = sc.context_arrays(e, 2)
    row = sc.context_for_row(ctx, len(e) - 1)
    assert set(f"{k}_zone_side" for k in sc.ZONE_KINDS) <= set(row)
    assert "bb_upper" in row and row["bb_upper"] >= row["bb_lower"]


def test_strategy_backtester_uses_schema_values_and_no_constants():
    from governance.strategy_backtest import StrategyBacktester
    row = pd.Series({"trend_bias": -1.0, "volatility_regime": 2.0, "swing_high": 1.0,
                     "last_swing_high_price": 2610.0, "bb_upper": 2620.0, "bb_lower": 2580.0,
                     "order_block_zone_side": float("nan")})
    feat = StrategyBacktester._row_to_features(row)
    assert feat["trend_bias"] == -1.0 and feat["volatility_regime"] == 2.0 and feat["swing_high"] == 1.0
    assert feat["last_swing_high_price"] == 2610.0 and feat["bb_upper"] == 2620.0
    assert feat["order_block_zone_side"] == 0.0
    for gone in ("pattern_score", "zone_strength", "spread_pct", "rejection_wick", "is_inside_bar"):
        assert gone not in feat


# ── strategy migrations ──────────────────────────────────────────────────────

def _f(**kw):
    return {**_NEUTRAL, "atr_relative": ATR / CLOSE, "trend_bias": 0.0, **kw}


def _candle(ts="2026-04-01 10:00:00", o=2598.0, c=CLOSE):
    return {"open": o, "high": max(o, c) + 1, "low": min(o, c) - 1, "close": c, "volume": 100.0, "timestamp": ts}


def test_s2_needs_registered_bands_and_directional_rejection():
    s2 = S02MeanReversion("XAUUSD", "M15", config=_cfg("s02_mean_reversion", rsi_oversold=30, rsi_overbought=70,
                                                  bb_proximity_pct=0.002, sl_atr_mult=1.0, tp_rr_ratio=2.0,
                                                  min_confidence=0.5))
    base = _f(rsi_14=25.0, volume_ratio=1.0)
    assert s2.compute(base, _candle()).signal == "NO_TRADE"                      # bands missing
    banded = {**base, "bb_upper": 2640.0, "bb_lower": 2599.0}
    plain = s2.compute(banded, _candle())
    with_rej = s2.compute({**banded, "pin_lower": 1.0}, _candle())
    wrong_side = s2.compute({**banded, "pin_upper": 1.0}, _candle())
    assert plain.signal == with_rej.signal == wrong_side.signal == "BUY"
    assert with_rej.confidence > plain.confidence == wrong_side.confidence


def _s4():
    return S04StatArb("XAUUSD", "M15", config=_cfg("s04_stat_arb", spread_atr_entry=1.5, sl_atr_mult=1.0,
                                               tp_rr_ratio=2.0, min_confidence=0.5))


def _spread_feats(spread_atr):
    return _f(ema_fast=2600.0 + spread_atr * ATR, ema_slow=2600.0, trend_bias=1.0 if spread_atr > 0 else -1.0)


def test_s4_fades_a_contracting_spread_even_with_the_trend():
    s4 = _s4()
    assert s4.compute(_spread_feats(3.0), _candle("2026-04-01 10:00:00")).signal == "NO_TRADE"   # no previous bar
    r = s4.compute(_spread_feats(2.5), _candle("2026-04-01 10:15:00"))                       # contracting
    assert r.signal == "SELL"                                       # trend_bias = +1 no longer vetoes it
    s4b = _s4()
    s4b.compute(_spread_feats(-3.0), _candle("2026-04-01 10:00:00"))
    assert s4b.compute(_spread_feats(-2.5), _candle("2026-04-01 10:15:00")).signal == "BUY"


@pytest.mark.parametrize("second,ts", [(3.5, "2026-04-01 10:15:00"),      # still widening
                                       (2.5, "2026-04-01 11:00:00"),      # gap
                                       (1.0, "2026-04-01 10:15:00")])     # below the entry threshold
def test_s4_rejects(second, ts):
    s4 = _s4()
    s4.compute(_spread_feats(3.0), _candle("2026-04-01 10:00:00"))
    assert s4.compute(_spread_feats(second), _candle(ts)).signal == "NO_TRADE"


def test_s5_needs_zone_context_and_uses_proximity():
    s5 = S05Grid("XAUUSD", "M15", config=_cfg("s05_grid", n_levels=5, proximity_atr_mult=0.4, sl_atr_mult=1.0,
                                         tp_rr_ratio=1.2, min_confidence=0.55, min_range_atr=3.0,
                                         block_volatility_regime=2))
    base = _f(last_swing_high_price=2650.0, last_swing_low_price=2600.0, volume_ratio=1.0, volatility_regime=0.0)
    assert s5.compute(base, _candle()).signal == "NO_TRADE"                      # zone context missing
    near = {**base, **no_zones(), "order_block_zone_side": 1.0, "order_block_zone_high": 2600.5,
            "order_block_zone_low": 2598.0}
    r = s5.compute(near, _candle())
    assert r.signal == "BUY" and r.confidence >= 0.6


def test_s7_needs_a_quote_spread():
    s7 = S07NewsSentiment("XAUUSD", "M15", config=_cfg("s07_news_sentiment", news_volatility_ratio=2.0,
                                                  max_spread_pct=0.0005, zone_proximity_min=0.5, sl_atr_mult=1.0,
                                                  tp_rr_ratio=2.0, min_confidence=0.55))
    zone = {**no_zones(), "fvg_zone_side": 1.0, "fvg_zone_high": 2600.5, "fvg_zone_low": 2595.0}
    feats = _f(trend_bias=1.0, volatility_ratio=1.0, ma_slope_z=0.8, **zone)
    assert s7.compute(feats, _candle()).signal == "NO_TRADE"                     # no quote: missing, not 0
    assert s7.compute({**feats, "spread_pct": 0.0002}, _candle()).signal == "BUY"
    assert s7.compute({**feats, "spread_pct": 0.001}, _candle()).signal == "NO_TRADE"   # too wide


def test_s9_reads_canonical_patterns_and_ties_do_not_trade():
    s9 = S09PatternRecog("XAUUSD", "M15", config=_cfg("s09_pattern_recog", min_pattern_score=0.6, sl_atr_mult=1.0,
                                                 tp_rr_ratio=2.0, min_confidence=0.5))
    assert s9.compute(_f(hammer=1.0), _candle()).signal == "BUY"
    assert s9.compute(_f(engulfing_bear=1.0), _candle()).signal == "SELL"
    assert s9.compute(_f(hammer=1.0, shooting_star=1.0), _candle()).signal == "NO_TRADE"   # 0.8 vs 0.8
    assert s9.compute(_f(dragonfly_doji=1.0), _candle()).signal == "BUY"     # 0.6 meets min 0.6
    assert s9.compute(_f(), _candle()).signal == "NO_TRADE"

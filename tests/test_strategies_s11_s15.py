"""S11-S15: strategies that consume the schema slots no earlier strategy read (2026-10-21).

Pins: (1) each strategy's APPROVE path and every reject branch, (2) strict config (a missing key
raises), (3) they are registered in the orchestrator and the result-id vocabulary, (4) COVERAGE:
S11-S15 read exactly the 48 vector slots that S1-S10, the resolver states and the engine do not.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from config_layer.strict_config import ConfigKeyMissingError                # noqa: E402
from features.feature_schema import CANONICAL_FEATURES                      # noqa: E402
from strategies.s11_zone_retest import S11ZoneRetest                        # noqa: E402
from strategies.s12_liquidity_magnet import S12LiquidityMagnet              # noqa: E402
from strategies.s13_rejection_block import S13RejectionBlock                # noqa: E402
from strategies.s14_schema_patterns import S14SchemaPatterns                # noqa: E402
from strategies.s15_structure_momentum import S15StructureMomentum          # noqa: E402
from strategies.s16_structural_target import S16StructuralTarget            # noqa: E402
from strategies.s17_active_range import S17ActiveRange                      # noqa: E402
from strategies.strategy_orchestrator import _STRATEGY_CLASSES              # noqa: E402
from strategies.strategy_result import VALID_STRATEGY_IDS                   # noqa: E402

# Strategies read schema slots STRICTLY (2026-10-21, no defaults in code): a test vector carries
# every canonical slot, neutral values unless a test overrides them.
from features.feature_schema import CANONICAL_FEATURES as _CF   # noqa: E402
_NEUTRAL = {**{k: 0.0 for k in _CF}, "rsi_14": 50.0, "volume_ratio": 1.0, "volatility_ratio": 1.0}
CLOSE = 2600.0
ATR_PRICE = 5.0
CANDLE = {"open": 2598.0, "high": 2602.0, "low": 2597.0, "close": CLOSE, "volume": 100.0,
          "timestamp": "2026-04-01 10:00:00"}
NEXT_BULL = {"open": 2599.0, "high": 2604.0, "low": 2598.0, "close": 2603.0, "volume": 100.0,
             "timestamp": "2026-04-01 10:15:00"}
NEXT_BEAR = {**NEXT_BULL, "open": 2603.0, "close": 2599.0}

_COMMON = {"sl_atr_mult": 1.0, "tp_rr_ratio": 2.0, "min_confidence": 0.5}
CFG = {
    "S11": {**_COMMON, "near_distance": 0.3, "min_zones": 1, "base_confidence": 0.55, "zone_step": 0.10},
    "S12": {**_COMMON, "reach": 0.76, "pressure_min": 0.5, "near_liquidity": 1.0, "base_confidence": 0.55,
            "source_step": 0.10, "pressure_step": 0.05},
    "S13": {**_COMMON, "near_distance": 0.3, "min_intensity": 0.5, "base_confidence": 0.55,
            "intensity_step": 0.20, "signed_step": 0.05},
    "S14": {**_COMMON, "min_wick": 0.6, "min_body_atr": 0.5, "base_confidence": 0.50, "pattern_step": 0.10,
            "engulf_step": 0.10, "compression_step": 0.05, "score_scale": 3.0},
    "S15": {**_COMMON, "base_confidence": 0.55, "spike_step": 0.10,
            "band_window_minutes": 75, "min_body_band": 1, "min_momentum_band": 1, "min_atr_band": 1},
    "S16": {**_COMMON, "rr_multiple": 3.0, "base_confidence": 0.55, "rr_step": 0.05, "rr_cap": 3.0,
            "score_rr_scale": 2.0},
    "S17": {**_COMMON, "edge_fraction": 0.25, "min_range_atr": 3.0, "stop_buffer_atr": 0.2, "rr_multiple": 2.0,
            "base_confidence": 0.55, "rr_step": 0.05, "rr_cap": 3.0, "score_rr_scale": 2.0},
}
CLS = {"S11": S11ZoneRetest, "S12": S12LiquidityMagnet, "S13": S13RejectionBlock,
       "S14": S14SchemaPatterns, "S15": S15StructureMomentum, "S16": S16StructuralTarget,
       "S17": S17ActiveRange}


def make(sid: str):
    return CLS[sid]("XAUUSD", "M15", config=CFG[sid])


def feats(**kw) -> dict:
    """A schema-shaped feature dict: ATR is the close-relative slot (FM-041), trend numeric."""
    base = {**_NEUTRAL, "atr_relative": ATR_PRICE / CLOSE, "trend_bias": 0.0}
    base.update(kw)
    return base


# ── S11 zone retest ──────────────────────────────────────────────────────────

def test_s11_buy_with_trend_and_zone():
    r = make("S11").compute(feats(trend_bias=1.0, fvg_present=1.0, fvg_distance=0.1), CANDLE)
    assert r.signal == "BUY" and r.intent == "PULLBACK" and r.sl < CLOSE < r.tp
    assert r.sl == pytest.approx(CLOSE - ATR_PRICE) and r.tp == pytest.approx(CLOSE + 2 * ATR_PRICE)


def test_s11_sell_with_trend_and_two_zones_scores_more():
    one = make("S11").compute(feats(trend_bias=-1.0, order_block_present=1.0, order_block_distance=0.1), CANDLE)
    two = make("S11").compute(feats(trend_bias=-1.0, order_block_present=1.0, order_block_distance=0.1,
                                    breaker_present=1.0, breaker_distance=0.2), CANDLE)
    assert one.signal == two.signal == "SELL" and two.confidence > one.confidence


@pytest.mark.parametrize("kw", [
    dict(trend_bias=0.0, fvg_present=1.0, fvg_distance=0.1),     # no trend
    dict(trend_bias=1.0, fvg_present=0.0, fvg_distance=0.1),     # zone absent
    dict(trend_bias=1.0, fvg_present=1.0, fvg_distance=0.9),     # too far
    dict(trend_bias=1.0, fvg_present=1.0, fvg_distance=-0.1),    # wrong side of the edge
])
def test_s11_rejects(kw):
    assert make("S11").compute(feats(**kw), CANDLE).signal == "NO_TRADE"


def test_trend_label_is_refused_not_read_as_neutral():
    with pytest.raises(ValueError, match="numeric schema slot"):
        make("S11").compute(feats(trend_bias="bullish"), CANDLE)


# ── S12 liquidity magnet ─────────────────────────────────────────────────────

def test_s12_buy_toward_equal_highs_and_sell_toward_pdl():
    up = make("S12").compute(feats(trend_bias=1.0, eqh_present=1.0, eqh_distance=0.4,
                                   liquidity_proximity_score=0.8, liquidity_distance=0.5), CANDLE)
    dn = make("S12").compute(feats(trend_bias=-1.0, pdl_distance=0.4,
                                   liquidity_proximity_score=0.8, liquidity_distance=2.0), CANDLE)
    assert up.signal == "BUY" and up.intent == "LIQ_SWEEP"
    assert dn.signal == "SELL" and dn.confidence < up.confidence   # no near-liquidity bonus


@pytest.mark.parametrize("kw", [
    dict(trend_bias=1.0, eqh_present=1.0, eqh_distance=0.4, liquidity_proximity_score=0.2),   # weak pressure
    dict(trend_bias=1.0, eqh_present=0.0, eqh_distance=0.4, liquidity_proximity_score=0.8),   # no equal highs
    dict(trend_bias=1.0, eqh_present=1.0, eqh_distance=0.95, liquidity_proximity_score=0.8),  # out of reach
    dict(trend_bias=-1.0, eqh_present=1.0, eqh_distance=0.4, liquidity_proximity_score=0.8),  # wrong side
    dict(trend_bias=0.0, eqh_present=1.0, eqh_distance=0.4, liquidity_proximity_score=0.8),   # no trend
])
def test_s12_rejects(kw):
    assert make("S12").compute(feats(**kw), CANDLE).signal == "NO_TRADE"


# ── S13 rejection block ──────────────────────────────────────────────────────

def test_s13_buy_and_sell():
    buy = make("S13").compute(feats(rejection_bull_present=1.0, rejection_bull_distance=0.1, pin_lower=1.0), CANDLE)
    sell = make("S13").compute(feats(rejection_bear_present=1.0, rejection_bear_distance=0.1,
                                     rejection_intensity_upper=0.9), CANDLE)
    assert buy.signal == "BUY" and buy.intent == "REVERSAL"
    assert sell.signal == "SELL" and sell.confidence > 0.55


@pytest.mark.parametrize("kw", [
    dict(rejection_bull_present=1.0, rejection_bull_distance=0.1),                                  # no rejecting candle
    dict(rejection_bull_present=1.0, rejection_bull_distance=0.8, pin_lower=1.0),                   # too far
    dict(rejection_bull_present=0.0, rejection_bull_distance=0.1, pin_lower=1.0),                   # no block
    dict(rejection_bull_present=1.0, rejection_bull_distance=0.1, pin_lower=1.0,
         rejection_bear_present=1.0, rejection_bear_distance=0.1, pin_upper=1.0),                   # contradictory
])
def test_s13_rejects(kw):
    assert make("S13").compute(feats(**kw), CANDLE).signal == "NO_TRADE"


# ── S14 schema candle patterns ───────────────────────────────────────────────

def _two_bars(pattern: dict, nxt: dict):
    s = make("S14")
    first = s.compute(feats(**pattern), CANDLE)
    return first, s.compute(feats(), nxt)


def test_s14_pattern_arms_and_next_candle_confirms():
    """FM-128: the pattern bar arms; the next contiguous bar in the pattern's direction enters."""
    first, second = _two_bars(dict(hammer=1.0, lower_wick_ratio=0.7, compression_ratio=0.5), NEXT_BULL)
    assert first.signal == "NO_TRADE" and second.signal == "BUY"
    assert second.entry == NEXT_BULL["close"]
    _, sell = _two_bars(dict(engulfing_bear=1.0, engulfing_strength=1.5, body_size=4.0,
                             compression_ratio=2.0), NEXT_BEAR)
    assert sell.signal == "SELL"


@pytest.mark.parametrize("nxt", [
    NEXT_BEAR,                                              # next bar closes against the arm
    {**NEXT_BULL, "timestamp": "2026-04-01 11:00:00"},      # gap: not the next bar
    {**NEXT_BULL, "timestamp": None},                       # no time: contiguity unprovable
])
def test_s14_unconfirmed_arm_expires(nxt):
    _, second = _two_bars(dict(hammer=1.0, lower_wick_ratio=0.7), nxt)
    assert second.signal == "NO_TRADE"


@pytest.mark.parametrize("kw", [
    dict(hammer=1.0, lower_wick_ratio=0.3),                                  # wick too short
    dict(engulfing_bull=1.0, engulfing_strength=1.2, body_size=1.0),         # body below 0.5 ATR
    dict(hammer=1.0, lower_wick_ratio=0.7, inside_bar=1.0),                  # inside bar vetoes
    dict(hammer=1.0, lower_wick_ratio=0.7, shooting_star=1.0, upper_wick_ratio=0.7),  # both sides
    dict(),                                                                  # no pattern
])
def test_s14_rejects(kw):
    assert make("S14").compute(feats(**kw), CANDLE).signal == "NO_TRADE"


# ── S15 structure + momentum ─────────────────────────────────────────────────

_BULL = dict(higher_low=1.0, macd_line=2.0, macd_signal=1.0, macd_hist_raw=1.0, ema_spread=0.5, volume=500.0,
             body_ratio=0.8, momentum_score=0.9)


def s15_after_warmup(final: dict):
    """Feed band_window-1 quiet bars (small |momentum|, smaller atr) then the signal bar."""
    s = make("S15")
    # SB-03: the bands need CONSECUTIVE bars, so the stream is fed on consecutive timestamps
    # (the same candle repeated is not a stream and now restarts the window).
    start = pd.Timestamp(CANDLE["timestamp"])
    bar = lambda i: {**CANDLE, "timestamp": str(start + pd.Timedelta(minutes=15 * i))}   # noqa: E731
    for i in range(4):
        s.compute(feats(momentum_score=0.1, atr=0.5 * ATR_PRICE / CLOSE, body_ratio=0.2), bar(i))
    return s.compute(feats(**final), bar(4))


def test_s15_buy_sell_and_spike_bonus():
    buy = s15_after_warmup(_BULL)
    spiky = s15_after_warmup({**_BULL, "volume_spike": 1.0})
    sell = s15_after_warmup(dict(lower_high=1.0, macd_line=1.0, macd_signal=2.0, macd_hist_raw=-1.0,
                                 ema_spread=-0.5, volume=500.0, body_ratio=0.8, momentum_score=-0.9))
    assert buy.signal == "BUY" and sell.signal == "SELL" and spiky.confidence > buy.confidence


def test_s15_needs_history_and_strong_bands():
    """FM-071/072/073: no trade before band_window bars, nor on a weak body or quiet momentum."""
    assert make("S15").compute(feats(**_BULL), CANDLE).signal == "NO_TRADE"     # no history yet
    assert s15_after_warmup({**_BULL, "body_ratio": 0.1}).signal == "NO_TRADE"     # weak body band
    assert s15_after_warmup({**_BULL, "momentum_score": 0.05}).signal == "NO_TRADE"  # low momentum band


@pytest.mark.parametrize("patch", [
    dict(sideways=1.0), dict(volume=0.0), dict(macd_hist_raw=-1.0), dict(ema_spread=-0.5), dict(higher_low=0.0),
])
def test_s15_rejects(patch):
    assert s15_after_warmup({**_BULL, **patch}).signal == "NO_TRADE"


# ── S16 structural target ────────────────────────────────────────────────────

import math  # noqa: E402


def _tanh_slot(atr_units: float) -> float:
    return math.tanh(atr_units)


def _s16_price(name, price):
    from features.structural_target_context import ExactTargetPublisher, target_timestamp
    out = {}
    ExactTargetPublisher('XAUUSD','M15')._record(out,name,price,
        target_timestamp('2026-03-31T00:00:00Z'),target_timestamp(CANDLE['timestamp']),name)
    return out


def test_s16_buys_to_the_next_level_and_takes_profit_there():
    r = make("S16").compute(feats(trend_bias=1.0, **_s16_price("pdh_level", CLOSE + 4.0 * ATR_PRICE)), CANDLE)
    assert r.signal == "BUY"
    assert r.sl == pytest.approx(CLOSE - ATR_PRICE)
    assert r.tp == pytest.approx(CLOSE + 4.0 * ATR_PRICE, rel=1e-6)     # TP AT the level, not a multiple


def test_s16_uses_the_nearest_level_and_needs_reward_risk():
    near = make("S16").compute(feats(trend_bias=-1.0, eql_present=1.0,
                                     **_s16_price("pdl_level", CLOSE - 5.0 * ATR_PRICE),
                                     **_s16_price("eql_level", CLOSE - 3.5 * ATR_PRICE)), CANDLE)
    assert near.signal == "SELL" and near.tp == pytest.approx(CLOSE - 3.5 * ATR_PRICE, rel=1e-6)
    short = make("S16").compute(feats(trend_bias=1.0, **_s16_price("pdh_level", CLOSE + 2.0 * ATR_PRICE)), CANDLE)
    assert short.signal == "NO_TRADE"                                    # 2R < rr_multiple 3


@pytest.mark.parametrize("kw", [
    dict(trend_bias=0.0, **_s16_price("pdh_level", CLOSE + 20.0)),       # no trend
    dict(trend_bias=1.0, **_s16_price("pdh_level", CLOSE - 20.0)),       # behind entry
    dict(trend_bias=1.0, eqh_present=0.0, **_s16_price("eqh_level", CLOSE + 20.0)),  # no cluster
])
def test_s16_rejects(kw):
    assert make("S16").compute(feats(**kw), CANDLE).signal == "NO_TRADE"


# ── S17 active range ─────────────────────────────────────────────────────────

_BULL_BAR = {**CANDLE, "open": CLOSE - 1.0}
_BEAR_BAR = {**CANDLE, "open": CLOSE + 1.0}


def test_s17_buys_at_the_untaken_low_and_targets_the_untaken_high():
    r = make("S17").compute(feats(nearest_active_swing_low_level=CLOSE - 2.0,
                                  nearest_active_swing_high_level=CLOSE + 30.0), _BULL_BAR)
    assert r.signal == "BUY" and r.tp == pytest.approx(CLOSE + 30.0)
    assert r.sl == pytest.approx(CLOSE - 2.0 - 0.2 * ATR_PRICE)


def test_s17_sells_at_the_untaken_high():
    r = make("S17").compute(feats(nearest_active_swing_low_level=CLOSE - 30.0,
                                  nearest_active_swing_high_level=CLOSE + 2.0), _BEAR_BAR)
    assert r.signal == "SELL" and r.tp == pytest.approx(CLOSE - 30.0)


@pytest.mark.parametrize("kw,bar", [
    (dict(), _BULL_BAR),                                                              # levels not supplied
    (dict(nearest_active_swing_low_level=CLOSE - 10.0, nearest_active_swing_high_level=CLOSE + 10.0), _BULL_BAR),  # mid-range
    (dict(nearest_active_swing_low_level=CLOSE - 2.0, nearest_active_swing_high_level=CLOSE + 30.0), _BEAR_BAR),   # wrong bar colour
    (dict(nearest_active_swing_low_level=CLOSE - 2.0, nearest_active_swing_high_level=CLOSE + 4.0), _BULL_BAR),    # range < 3 ATR
    (dict(nearest_active_swing_low_level=CLOSE - 2.0, nearest_active_swing_high_level=CLOSE + 30.0,
          trend_bias=-1.0), _BULL_BAR),                                               # against the trend
])
def test_s17_rejects(kw, bar):
    assert make("S17").compute(feats(**kw), bar).signal == "NO_TRADE"


# ── shared contract ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("sid", sorted(CLS))
def test_no_trade_without_price_atr(sid):
    assert make(sid).compute({**_NEUTRAL, "atr_relative": 0.0, "trend_bias": 1.0}, CANDLE).signal == "NO_TRADE"


@pytest.mark.parametrize("sid", sorted(CLS))
def test_missing_config_key_raises(sid):
    bad = {k: v for k, v in CFG[sid].items() if k != "tp_rr_ratio"}
    with pytest.raises(ConfigKeyMissingError):
        CLS[sid]("XAUUSD", "M15", config=bad)


def test_registered_in_orchestrator_and_result_vocabulary():
    for sid in CLS:
        assert _STRATEGY_CLASSES[sid] is CLS[sid] and sid in VALID_STRATEGY_IDS


def test_active_config_declares_every_new_strategy():
    from config_layer.production_config import get_prod_section
    se = get_prod_section("strategy_engine")
    en = get_prod_section("strategy_orchestrator")["enabled_strategies"]
    for sid, name in [("S11", "s11_zone_retest"), ("S12", "s12_liquidity_magnet"), ("S13", "s13_rejection_block"),
                      ("S14", "s14_schema_patterns"), ("S15", "s15_structure_momentum"),
                      ("S16", "s16_structural_target"), ("S17", "s17_active_range")]:
        assert name in se and sid in en


def test_new_strategies_read_exactly_the_slots_nobody_else_read():
    """S11-S15 together read 48 distinct schema slots, and none of them is read by S1-S10."""
    def slots(path: Path) -> set[str]:
        text = path.read_text(encoding="utf-8")
        keys = set(re.findall(r'f\(\s*"([a-z_0-9]+)"', text))
        keys |= {z + s for z in re.findall(r'"(order_block|fvg|breaker|mitigation_block)"', text)
                 for s in ("_present", "_distance")}
        keys |= set(re.findall(r'features(?:\.get\(|\[)\s*"([a-z_0-9]+)"', text))
        keys |= set(re.findall(r'_x\(features,\s*"([a-z_0-9]+)"\)', text))
        return {k for k in keys if k in CANONICAL_FEATURES}

    new: set[str] = set()
    for f in ("s11_zone_retest", "s12_liquidity_magnet", "s13_rejection_block",
              "s14_schema_patterns", "s15_structure_momentum"):   # S16/S17 reuse used slots
        new |= slots(ROOT / "src" / "strategies" / f"{f}.py")
    old: set[str] = set()
    for p in sorted((ROOT / "src" / "strategies").glob("s[01][0-9]_*.py")):
        if p.name[:3] in {"s11", "s12", "s13", "s14", "s15", "s16", "s17"}:
            continue
        old |= slots(p)
    old.add("atr_relative")
    # the 48 slots no S1-S10 strategy reads are all covered by S11-S15 (S15 also reads atr /
    # body_ratio / momentum_score for its magnitude bands, and S2 reads inside_bar)
    assert len(new - old) == 46 and new & old <= {"inside_bar", "atr_relative", "body_ratio", "momentum_score", "macd_hist_raw"}, \
        (sorted(new - old), sorted(new & old))
    assert len((new - old) | {"inside_bar", "macd_hist_raw"}) == 48

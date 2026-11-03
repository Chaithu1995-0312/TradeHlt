"""
s16_structural_target.py
================================================================================
S16 -- Structural Target (exact available source price)

Trades with the trend only when the next resting level on the target side is far enough to pay
the required reward:risk, and takes profit AT that level instead of a fixed multiple.

  BUY targets: exact EQH (FM-151), PDH (FM-149), bearish rejection near edge (FM-142 low).
  SELL targets: exact EQL (FM-152), PDL (FM-150), bullish rejection near edge (FM-142 high).
  Each candidate needs identity and formed_at <= available_at <= observed bar time.
  Select nearest available price strictly ahead; never reconstruct a price from tanh.
  sl = c -/+ atr * sl_atr_mult ; tp = selected source price
  trade <=> trend_bias agrees  and  reward_risk_clears(c, sl, tp, rr_multiple)        FM-129
  confidence = base_confidence + rr_step * min(reward:risk - rr_multiple, rr_cap)
Unused on purpose: FM-130..133 (order block / FVG / breaker / mitigation raw distances) carry no
zone side, so they cannot say whether the level is a target or support.

Named rule inputs: trend_bias, atr, EQH/EQL/rejection presence and typed exact target context.
Config section: strategy_engine.s16_structural_target in production JSON (strict, no defaults).
Registered 2026-10-21 (user: strategies that consume the schema slots no strategy read).
Effective consensus contribution depends on runtime regime weights and the fusion audit.
================================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from strategies.base_strategy import BaseStrategy, load_strategy_cfg   # type: ignore
from strategies.strategy_result import StrategyResult                   # type: ignore
from utils.logging_config import get_flow_logger                        # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")

_KEYS = ("sl_atr_mult", "rr_multiple", "base_confidence", "rr_step", "rr_cap", "min_confidence", "tp_rr_ratio", "score_rr_scale")


class S16StructuralTarget(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s16_structural_target", _KEYS, "S16StructuralTarget", config)
        else:
            if not S16StructuralTarget._cfg:
                S16StructuralTarget._cfg = load_strategy_cfg("s16_structural_target", _KEYS, "S16StructuralTarget")
            self._cfg = S16StructuralTarget._cfg

    @property
    def strategy_id(self) -> str:
        return "S16"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        from features.reward_bracket import reward_risk_clears          # type: ignore
        from features.structural_target_context import available_target_price
        trend = self._trend(features)
        if trend == 0:
            return self._no_trade("RANGING")
        observed_at = candle.get("timestamp")
        target = lambda prefix, key: available_target_price(
            features, prefix, key, observed_at, instrument=self.pair, timeframe=self.timeframe)
        if trend == 1:
            cands = [target("pdh_level", "pdh_level")]
            if f("eqh_present") > 0.0:
                cands.append(target("eqh_level", "eqh_level"))
            if f("rejection_bear_present") > 0.0 and features.get("rejection_bear_zone_side") == -1:
                cands.append(target("rejection_bear_zone", "rejection_bear_zone_low"))
        else:
            cands = [target("pdl_level", "pdl_level")]
            if f("eql_present") > 0.0:
                cands.append(target("eql_level", "eql_level"))
            if f("rejection_bull_present") > 0.0 and features.get("rejection_bull_zone_side") == 1:
                cands.append(target("rejection_bull_zone", "rejection_bull_zone_high"))
        ahead = [price for price in cands if price is not None and (price - close) * trend > 0.0]
        if not ahead:
            return self._no_trade("RANGING")
        selected = min(ahead) if trend == 1 else max(ahead)
        sl_dist = atr * float(cfg["sl_atr_mult"])
        signal = "BUY" if trend == 1 else "SELL"
        sl = close - sl_dist if trend == 1 else close + sl_dist
        tp = selected
        multiple = float(cfg["rr_multiple"])
        if not reward_risk_clears(close, sl, tp, multiple):
            return self._no_trade("RANGING")
        rr = abs(tp - close) / sl_dist
        confidence = min(float(cfg["base_confidence"])
                         + float(cfg["rr_step"]) * min(rr - multiple, float(cfg["rr_cap"])), 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal=signal, intent="BREAKOUT", regime="TRENDING", confidence=confidence,
            score=min(rr / (float(cfg["score_rr_scale"]) * multiple), 1.0), close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]), sl=sl, tp=tp,
        )

"""
s16_structural_target.py
================================================================================
S16 -- Structural Target (raw ATR distance to the next level)

Trades with the trend only when the next resting level on the target side is far enough to pay
the required reward:risk, and takes profit AT that level instead of a fixed multiple.

  raw_x = atr_distance_from_tanh(x_distance)          FM-130..139 (atanh of the stored tanh slot, ATR units)
  target side above price (BUY): eqh (FM-136), pdh (FM-134), bearish rejection block (FM-139)
      each raw_x > 0 while close is below that level/edge
  target side below price (SELL): eql (FM-137), pdl (FM-135), bullish rejection block (FM-138)
  d* = smallest raw_x > 0 on the target side (eqh/eql need eqh/eql_present = 1)
  sl = c -/+ atr * sl_atr_mult ;  tp = c +/- d* * atr
  trade <=> trend_bias agrees  and  reward_risk_clears(c, sl, tp, rr_multiple)        FM-129
  confidence = base_confidence + rr_step * min(reward:risk - rr_multiple, rr_cap)
Unused on purpose: FM-130..133 (order block / FVG / breaker / mitigation raw distances) carry no
zone side, so they cannot say whether the level is a target or support.

Slots read (schema 9): trend_bias, eqh/eql_present, eqh/eql/pdh/pdl/rejection_bull/rejection_bear_distance (as FM-134..139)
Config section: strategy_engine.s16_structural_target in production JSON (strict, no defaults).
Registered 2026-10-21 (user: strategies that consume the schema slots no strategy read).
No authority: the strategy consensus weight is 0.0 (Authority Ladder, CLAUDE.md 6.5).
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
        from features.smc.raw_distance import atr_distance_from_tanh     # type: ignore
        trend = self._trend(features)
        if trend == 0:
            return self._no_trade("RANGING")
        raw = lambda k: atr_distance_from_tanh(f(k))   # noqa: E731
        if trend == 1:
            cands = [raw("pdh_distance"), raw("rejection_bear_distance")]
            if f("eqh_present") > 0.0:
                cands.append(raw("eqh_distance"))
        else:
            cands = [raw("pdl_distance"), raw("rejection_bull_distance")]
            if f("eql_present") > 0.0:
                cands.append(raw("eql_distance"))
        ahead = [d for d in cands if d == d and d > 0.0]
        if not ahead:
            return self._no_trade("RANGING")
        d_star = min(ahead)
        sl_dist = atr * float(cfg["sl_atr_mult"])
        signal = "BUY" if trend == 1 else "SELL"
        sl = close - sl_dist if trend == 1 else close + sl_dist
        tp = close + d_star * atr if trend == 1 else close - d_star * atr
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

"""
s17_active_range.py
================================================================================
S17 -- Active Range (nearest untaken swing levels)

Trades between the nearest swing high and swing low that are still ACTIVE (not yet swept or broken):
buys a bullish bar near the untaken low, targets the untaken high; mirrored for sells.

  U* = nearest_active_swing_high_level (FM-140), L* = nearest_active_swing_low_level (FM-141)
       (features.level_lifecycle.nearest_active_levels, MKT-L01 lifecycle; supplied by the caller,
        absent -> NO_TRADE)
  pos = (c - L*) / (U* - L*), needs U* > L* and (U* - L*) >= min_range_atr * atr
  BUY  <=> pos <= edge_fraction and close > open and trend_bias >= 0
           sl = L* - stop_buffer_atr * atr ;  tp = U*
  SELL <=> pos >= 1 - edge_fraction and close < open and trend_bias <= 0
           sl = U* + stop_buffer_atr * atr ;  tp = L*
  trade needs reward_risk_clears(c, sl, tp, rr_multiple)                                FM-129
  confidence = base_confidence + rr_step * min(reward:risk - rr_multiple, rr_cap)

Slots read (schema 2): trend_bias + caller-supplied nearest_active_swing_high_level / nearest_active_swing_low_level (FM-140/141)
Config section: strategy_engine.s17_active_range in production JSON (strict, no defaults).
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

_KEYS = ("edge_fraction", "min_range_atr", "stop_buffer_atr", "rr_multiple", "base_confidence", "rr_step", "rr_cap", "min_confidence", "sl_atr_mult", "tp_rr_ratio", "score_rr_scale")


class S17ActiveRange(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s17_active_range", _KEYS, "S17ActiveRange", config)
        else:
            if not S17ActiveRange._cfg:
                S17ActiveRange._cfg = load_strategy_cfg("s17_active_range", _KEYS, "S17ActiveRange")
            self._cfg = S17ActiveRange._cfg

    @property
    def strategy_id(self) -> str:
        return "S17"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        from features.reward_bracket import reward_risk_clears          # type: ignore
        up = features.get("nearest_active_swing_high_level")
        dn = features.get("nearest_active_swing_low_level")
        if up is None or dn is None:
            return self._no_trade("UNKNOWN")
        up, dn = float(up), float(dn)
        if not (up == up and dn == dn) or up <= dn or (up - dn) < float(cfg["min_range_atr"]) * atr:
            return self._no_trade("RANGING")
        pos = (close - dn) / (up - dn)
        edge = float(cfg["edge_fraction"])
        trend = self._trend(features)
        bull_bar = close > float(candle["open"])
        bear_bar = close < float(candle["open"])
        buffer = float(cfg["stop_buffer_atr"]) * atr
        if pos <= edge and bull_bar and trend >= 0:
            signal, sl, tp = "BUY", dn - buffer, up
        elif pos >= 1.0 - edge and bear_bar and trend <= 0:
            signal, sl, tp = "SELL", up + buffer, dn
        else:
            return self._no_trade("RANGING")
        multiple = float(cfg["rr_multiple"])
        if not reward_risk_clears(close, sl, tp, multiple):
            return self._no_trade("RANGING")
        rr = abs(tp - close) / abs(close - sl)
        confidence = min(float(cfg["base_confidence"])
                         + float(cfg["rr_step"]) * min(rr - multiple, float(cfg["rr_cap"])), 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal=signal, intent="PULLBACK", regime="RANGING", confidence=confidence,
            score=min(rr / (float(cfg["score_rr_scale"]) * multiple), 1.0), close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]), sl=sl, tp=tp,
        )

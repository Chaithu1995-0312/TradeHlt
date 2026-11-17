"""
s12_liquidity_magnet.py
================================================================================
S12 -- Liquidity Magnet

Trades with the trend toward resting liquidity (equal highs/lows, previous-day high/low) that is in reach.

  eqh_distance / pdh_distance: positive while close is BELOW the level (level above price);
  eql_distance / pdl_distance: positive while close is ABOVE the level (level below price).
  up_sources   = [eqh_present = 1 and 0 < eqh_distance <= reach] + [0 < pdh_distance <= reach]
  down_sources = [eql_present = 1 and 0 < eql_distance <= reach] + [0 < pdl_distance <= reach]
  BUY  <=> trend_bias = +1 and up_sources >= 1 and liquidity_proximity_score >= pressure_min
  SELL <=> trend_bias = -1 and down_sources >= 1 and liquidity_proximity_score >= pressure_min
  confidence = base_confidence + source_step * sources + pressure_step * [liquidity_distance <= near_liquidity]

Slots read (schema 8): eqh_{present,distance}, eql_{present,distance}, pdh_distance, pdl_distance, liquidity_distance, liquidity_proximity_score
Config section: strategy_engine.s12_liquidity_magnet in production JSON (strict, no defaults).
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

_KEYS = ("reach", "pressure_min", "near_liquidity", "base_confidence", "source_step", "pressure_step", "sl_atr_mult", "tp_rr_ratio", "min_confidence")


class S12LiquidityMagnet(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s12_liquidity_magnet", _KEYS, "S12LiquidityMagnet", config)
        else:
            if not S12LiquidityMagnet._cfg:
                S12LiquidityMagnet._cfg = load_strategy_cfg("s12_liquidity_magnet", _KEYS, "S12LiquidityMagnet")
            self._cfg = S12LiquidityMagnet._cfg

    @property
    def strategy_id(self) -> str:
        return "S12"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        trend = self._trend(features)
        if trend == 0 or f("liquidity_proximity_score") < float(cfg["pressure_min"]):
            return self._no_trade("RANGING")
        reach = float(cfg["reach"])
        if trend == 1:
            sources = int(f("eqh_present") > 0.0 and 0.0 < f("eqh_distance") <= reach) \
                + int(0.0 < f("pdh_distance") <= reach)
        else:
            sources = int(f("eql_present") > 0.0 and 0.0 < f("eql_distance") <= reach) \
                + int(0.0 < f("pdl_distance") <= reach)
        if sources < 1:
            return self._no_trade("RANGING")
        confidence = float(cfg["base_confidence"]) + float(cfg["source_step"]) * sources
        if f("liquidity_distance") <= float(cfg["near_liquidity"]):
            confidence += float(cfg["pressure_step"])
        confidence = min(confidence, 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal="BUY" if trend == 1 else "SELL", intent="LIQ_SWEEP", regime="TRENDING",
            confidence=confidence, score=min(f("liquidity_proximity_score"), 1.0), close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]),
        )

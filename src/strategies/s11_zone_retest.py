"""
s11_zone_retest.py
================================================================================
S11 -- SMC Zone Retest

Trades with the trend when price sits just inside the favourable side of an active SMC zone.

  d_z = signed tanh ATR distance slot of zone z (positive = favourable side of the near edge, 0 = none/at edge)
  zone z agrees  <=>  present_z = 1  and  0 <= d_z <= near_distance
  BUY  <=> trend_bias = +1 and n_agree >= min_zones      SELL <=> trend_bias = -1 and n_agree >= min_zones
  confidence = base_confidence + zone_step * n_agree      score = n_agree / 4
Limit: a distance slot carries no zone side (bullish vs bearish), so the trend slot stands in for it.

Slots read (schema 8): order_block_{present,distance}, fvg_{present,distance}, breaker_{present,distance}, mitigation_block_{present,distance}
Config section: strategy_engine.s11_zone_retest in production JSON (strict, no defaults).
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

_ZONES = ("order_block", "fvg", "breaker", "mitigation_block")
_KEYS = ("near_distance", "min_zones", "base_confidence", "zone_step", "sl_atr_mult", "tp_rr_ratio", "min_confidence")


class S11ZoneRetest(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s11_zone_retest", _KEYS, "S11ZoneRetest", config)
        else:
            if not S11ZoneRetest._cfg:
                S11ZoneRetest._cfg = load_strategy_cfg("s11_zone_retest", _KEYS, "S11ZoneRetest")
            self._cfg = S11ZoneRetest._cfg

    @property
    def strategy_id(self) -> str:
        return "S11"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        trend = self._trend(features)
        if trend == 0:
            return self._no_trade("RANGING")
        near = float(cfg["near_distance"])
        n_agree = sum(
            1 for z in _ZONES
            if f(z + "_present") > 0.0 and 0.0 <= f(z + "_distance") <= near
        )
        if n_agree < int(cfg["min_zones"]):
            return self._no_trade("RANGING")
        confidence = min(float(cfg["base_confidence"]) + float(cfg["zone_step"]) * n_agree, 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal="BUY" if trend == 1 else "SELL", intent="PULLBACK", regime="TRENDING",
            confidence=confidence, score=n_agree / float(len(_ZONES)), close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]),
        )

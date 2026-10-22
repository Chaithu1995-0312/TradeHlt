"""
s13_rejection_block.py
================================================================================
S13 -- Rejection Block

Trades a live rejection block (wick of a confirmed swing) when price is at its near edge with a rejecting candle.

  rejection_bull_distance: positive when close is at/above the bullish block body-bottom edge;
  rejection_bear_distance: positive when close is at/below the bearish block body-top edge.
  BUY  <=> rejection_bull_present = 1 and 0 <= rejection_bull_distance <= near_distance
           and (pin_lower = 1 or rejection_intensity_lower >= min_intensity)
  SELL <=> rejection_bear_present = 1 and 0 <= rejection_bear_distance <= near_distance
           and (pin_upper = 1 or rejection_intensity_upper >= min_intensity)
  confidence = base_confidence + intensity_step * intensity_of_the_side + signed_step * [rejection_intensity_signed agrees]

Slots read (schema 9): rejection_{bull,bear}_{present,distance}, rejection_intensity_{signed,lower,upper}, pin_lower, pin_upper
Config section: strategy_engine.s13_rejection_block in production JSON (strict, no defaults).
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

_KEYS = ("near_distance", "min_intensity", "base_confidence", "intensity_step", "signed_step", "sl_atr_mult", "tp_rr_ratio", "min_confidence")


class S13RejectionBlock(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s13_rejection_block", _KEYS, "S13RejectionBlock", config)
        else:
            if not S13RejectionBlock._cfg:
                S13RejectionBlock._cfg = load_strategy_cfg("s13_rejection_block", _KEYS, "S13RejectionBlock")
            self._cfg = S13RejectionBlock._cfg

    @property
    def strategy_id(self) -> str:
        return "S13"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        near = float(cfg["near_distance"])
        min_i = float(cfg["min_intensity"])
        buy = (f("rejection_bull_present") > 0.0 and 0.0 <= f("rejection_bull_distance") <= near
               and (f("pin_lower") > 0.0 or f("rejection_intensity_lower") >= min_i))
        sell = (f("rejection_bear_present") > 0.0 and 0.0 <= f("rejection_bear_distance") <= near
                and (f("pin_upper") > 0.0 or f("rejection_intensity_upper") >= min_i))
        if buy == sell:   # none, or contradictory blocks on the same bar
            return self._no_trade("RANGING")
        signal = "BUY" if buy else "SELL"
        side_i = f("rejection_intensity_lower") if buy else f("rejection_intensity_upper")
        signed = f("rejection_intensity_signed")
        confidence = float(cfg["base_confidence"]) + float(cfg["intensity_step"]) * side_i
        if (signed > 0.0) == buy and signed != 0.0:
            confidence += float(cfg["signed_step"])
        confidence = min(confidence, 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal=signal, intent="REVERSAL", regime="RANGING", confidence=confidence,
            score=min(side_i, 1.0), close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]),
        )

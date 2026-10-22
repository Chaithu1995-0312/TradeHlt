"""
s14_schema_patterns.py
================================================================================
S14 -- Schema Candle Patterns

Trades the candle patterns the pipeline already computes (FM-103..119), instead of re-deriving them from raw candles (S9).

  bull = hammer or engulfing_bull or morning_star or dragonfly_doji        (hammer also needs lower_wick_ratio >= min_wick)
  bear = shooting_star or engulfing_bear or gravestone_doji                (star also needs upper_wick_ratio >= min_wick)
  engulfing patterns also need body_size >= min_body_atr * atr_price
  BUY <=> bull and not bear;  SELL <=> bear and not bull;  inside_bar or doji_material on the same bar = no trade
  confidence = base_confidence + pattern_step * n_patterns + engulf_step * engulfing_strength + compression_step * (1 - min(compression_ratio, 1))
  2026-10-21 update (FM-128 wait_for_next_candle): the pattern bar only ARMS the setup; the trade is
  taken on the NEXT contiguous bar when it closes in the pattern's direction
  (features.confirmation_state.wait_for_next_candle: +1 close > open after a long arm, -1 close < open
  after a short arm, a gap expires it). Entry price = the confirming bar's close.

Slots read (schema 14): hammer, shooting_star, doji_material, dragonfly_doji, gravestone_doji, engulfing_{bull,bear}, morning_star, inside_bar, compression_ratio, engulfing_strength, {upper,lower}_wick_ratio, body_size
Config section: strategy_engine.s14_schema_patterns in production JSON (strict, no defaults).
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

_KEYS = ("min_wick", "min_body_atr", "base_confidence", "pattern_step", "engulf_step", "compression_step", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "score_scale")


class S14SchemaPatterns(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s14_schema_patterns", _KEYS, "S14SchemaPatterns", config)
        else:
            if not S14SchemaPatterns._cfg:
                S14SchemaPatterns._cfg = load_strategy_cfg("s14_schema_patterns", _KEYS, "S14SchemaPatterns")
            self._cfg = S14SchemaPatterns._cfg

    @property
    def strategy_id(self) -> str:
        return "S14"

    _armed: Optional[dict] = None   # per instance: the setup armed on the previous bar

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        from features.confirmation_state import wait_for_next_candle   # type: ignore
        ts = candle.get("timestamp")
        armed, self._armed = self._armed, None
        if armed is not None:
            confirm = wait_for_next_candle(
                armed["signal"] == "BUY", armed["signal"] == "SELL",
                self._contiguous(armed["ts"], ts), float(candle["open"]), close)
            if confirm != 0:
                return self._finalize(
                    signal=armed["signal"], intent="REVERSAL", regime="RANGING",
                    confidence=armed["confidence"], score=armed["score"], close=close, atr=atr,
                    sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]),
                )
        if f("inside_bar") > 0.0 or f("doji_material") > 0.0:
            return self._no_trade("RANGING")
        min_wick = float(cfg["min_wick"])
        big_body = f("body_size") >= float(cfg["min_body_atr"]) * atr
        bull_p = [
            f("hammer") > 0.0 and f("lower_wick_ratio") >= min_wick,
            f("engulfing_bull") > 0.0 and big_body,
            f("morning_star") > 0.0,
            f("dragonfly_doji") > 0.0,
        ]
        bear_p = [
            f("shooting_star") > 0.0 and f("upper_wick_ratio") >= min_wick,
            f("engulfing_bear") > 0.0 and big_body,
            f("gravestone_doji") > 0.0,
        ]
        n_bull, n_bear = sum(bull_p), sum(bear_p)
        if (n_bull > 0) == (n_bear > 0):   # none, or both sides on the same bar
            return self._no_trade("RANGING")
        signal = "BUY" if n_bull else "SELL"
        n = n_bull or n_bear
        confidence = float(cfg["base_confidence"]) + float(cfg["pattern_step"]) * n
        if (bull_p[1] if n_bull else bear_p[1]):
            confidence += float(cfg["engulf_step"]) * f("engulfing_strength")
        confidence += float(cfg["compression_step"]) * (1.0 - min(f("compression_ratio"), 1.0))
        confidence = min(confidence, 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        # Arm only: the next contiguous bar must confirm (FM-128).
        self._armed = {"signal": signal, "confidence": confidence, "score": min(n / float(cfg["score_scale"]), 1.0), "ts": ts}
        return self._no_trade("RANGING")

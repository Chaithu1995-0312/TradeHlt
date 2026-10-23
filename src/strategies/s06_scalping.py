"""
s06_scalping.py
================================================================================
S6 — Scalping Strategy (MACD + Momentum, session-filtered)

Targets short-duration moves using MACD histogram direction + momentum
confirmation. Session and spread filters ensure only high-liquidity, low-cost
windows are traded.

Signal logic:
  BUY:  macd_hist > macd_hist_min  AND  momentum_score > momentum_min
  SELL: macd_hist < -macd_hist_min AND  momentum_score < -momentum_min

Guards (all must pass):
  1. hour_of_day in [session_hours_start, session_hours_end]   (London/NY only)
  2. spread_pct <= max_spread_pct                              (avoid wide spreads)
  3. volatility_ratio < 2.0                                    (avoid news spikes)

State buffer (maxlen=2):
  Detects MACD histogram sign-flip (cross) for higher-confidence entries.
  Cross detected → confidence += 0.15.

Confidence:
  base = 0.55
  + 0.15 if MACD histogram sign-flip on this bar
  + 0.10 if body_ratio > 0.6 (decisive bar)
  + 0.05 if volume_ratio > 1.1

Config section: strategy_engine.s06_scalping
================================================================================
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from config_layer.production_config import get_prod_section   # type: ignore
from config_layer.strict_config import ConfigKeyMissingError, require_all
from strategies.base_strategy import BaseStrategy              # type: ignore
from strategies.strategy_result import StrategyResult          # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")


_S06Scalping_KEYS = ("macd_hist_min", "momentum_min", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "session_hours_start", "session_hours_end", "max_spread_pct", "max_volatility_ratio", "base_confidence", "cross_step", "body_ratio_min", "body_step", "volume_ratio_min", "volume_step", "score_scale")

def _load_s6_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s06_scalping" not in se:
        raise ConfigKeyMissingError(
            ["s06_scalping"], section="strategy_engine", consumer="S06Scalping",
        )
    return require_all(
        se["s06_scalping"], _S06Scalping_KEYS,
        section_name="strategy_engine.s06_scalping", consumer="S06Scalping",
    )


class S06Scalping(BaseStrategy):
    """
    Strategy S6: MACD-Momentum Scalping with session + spread filters.

    Maintains a 2-bar MACD histogram history to detect fresh cross events.
    Tight SL (0.5 ATR) with 1:1.5 RR — designed for frequent small wins.
    """

    _cfg_s6: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        self._macd_buf: deque = deque(maxlen=2)
        if config is not None:
            self._cfg_s6 = require_all(
                config, _S06Scalping_KEYS,
                section_name="strategy_engine.s06_scalping", consumer="S06Scalping",
            )
        else:
            if not S06Scalping._cfg_s6:
                S06Scalping._cfg_s6 = _load_s6_cfg()
            self._cfg_s6 = S06Scalping._cfg_s6

    @property
    def strategy_id(self) -> str:
        return "S6"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s6
        macd_min: float = float(cfg["macd_hist_min"])
        mom_min: float = float(cfg["momentum_min"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])
        hour_start: int = int(cfg["session_hours_start"])
        hour_end: int = int(cfg["session_hours_end"])
        max_spread: float = float(cfg["max_spread_pct"])

        # FR-007: observe the histogram on EVERY bar (before any guard return) so a cross is
        # always between two adjacent stream bars, never against a stale accepted observation.
        # FR-005: the RAW histogram, the scale macd_hist_min is declared in (z-scores are not).
        macd_hist = self._x(features, "macd_hist_raw")
        self._macd_buf.append(macd_hist)

        hour = self._x(features, "hour_of_day")
        # FM-146 quote spread (fraction). Unknown spread is NOT zero: no quote -> no trade.
        if features.get("spread_pct") is None:
            return self._no_trade("UNKNOWN")
        spread_pct = float(features["spread_pct"])
        volatility_ratio = self._x(features, "volatility_ratio")

        # Session + quality guards
        if not (hour_start <= hour <= hour_end):
            return self._no_trade("UNKNOWN")
        if spread_pct > max_spread:
            return self._no_trade("UNKNOWN")
        if volatility_ratio > float(cfg["max_volatility_ratio"]):
            return self._no_trade("VOLATILE")

        momentum = self._x(features, "momentum_score")

        cross_detected = self._detect_cross()

        signal: Optional[str] = None

        if macd_hist > macd_min and momentum > mom_min:
            signal = "BUY"
        elif macd_hist < -macd_min and momentum < -mom_min:
            signal = "SELL"

        if signal is None:
            return self._no_trade("RANGING")

        body_ratio = self._x(features, "body_ratio")
        volume_ratio = self._x(features, "volume_ratio")
        close = float(candle["close"])
        atr = self._atr_price(features, close)

        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("RANGING")

        confidence = float(cfg["base_confidence"])
        if cross_detected:
            confidence += float(cfg["cross_step"])
        if body_ratio > float(cfg["body_ratio_min"]):
            confidence += float(cfg["body_step"])
        if volume_ratio > float(cfg["volume_ratio_min"]):
            confidence += float(cfg["volume_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return self._no_trade("RANGING")

        regime = "TRENDING"

        if signal == "BUY":
            sl = close - atr * sl_mult
            tp = close + (close - sl) * tp_rr
        else:
            sl = close + atr * sl_mult
            tp = close - (sl - close) * tp_rr

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips)
        if lot <= 0.0:
            return self._no_trade(regime)

        sl_inr = self._calc_sl_inr(close, sl, lot)
        tp_inr = self._calc_tp_inr(close, tp, lot)
        score = min(abs(macd_hist) / (macd_min * float(cfg["score_scale"])), 1.0)

        result = StrategyResult(
            score=score,
            intent="BREAKOUT",
            regime=regime,
            signal=signal,
            confidence=confidence,
            entry=close,
            sl=sl,
            tp=tp,
            sl_inr=sl_inr,
            tp_inr=tp_inr,
            roi_min=self._calc_roi(close, tp, self._ctx("roi_fill_fraction_min")),
            roi_max=self._calc_roi(close, tp, self._ctx("roi_fill_fraction_max")),
            strategy_id=self.strategy_id,
            pair=self.pair,
            timeframe=self.timeframe,
        )
        result.validate()
        logger.info(
            "S6 Scalp signal: %s %s macd_hist=%.5f cross=%s conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, macd_hist, cross_detected, confidence, sl_inr,
        )
        return result

    def _detect_cross(self) -> bool:
        """True when MACD histogram changed sign this bar (fresh cross)."""
        if len(self._macd_buf) < 2:
            return False
        prev, curr = self._macd_buf[0], self._macd_buf[1]
        return (prev >= 0.0) != (curr >= 0.0)

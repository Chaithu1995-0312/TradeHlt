"""
s06_scalping.py
================================================================================
S6 — Scalping Strategy (MACD + Momentum, session-filtered)

Emits closed-bar suggestions from raw price-unit MACD histogram and normalized
momentum thresholds. Fixed UTC-hour, spread-fraction and range/ATR guards are
proxies; they do not establish liquidity, absence of news or profitability.

Signal logic:
  BUY:  macd_hist_raw > macd_hist_min  AND  momentum_score > momentum_min
  SELL: macd_hist_raw < -macd_hist_min AND  momentum_score < -momentum_min

Guards (all must pass):
  1. UTC hour feature in [session_hours_start, session_hours_end], inclusive
  2. spread_pct <= max_spread_pct (fraction, not percentage points)
  3. volatility_ratio <= max_volatility_ratio (candle range / price ATR)

State buffer (maxlen=2):
  Observe each delivered histogram before quality vetoes; gaps reset adjacency.
  A cross is (previous >= 0) != (current >= 0), with zero nonnegative.
  Cross is an optional configured confidence bonus, not an entry prerequisite.
  Negative→zero→positive loses that bonus on the positive bar; positive→zero→negative
  retains it on the negative bar. This existing convention is preserved.

Confidence uses configured base and cross/body/relative-volume increments.
Score is capped absolute raw histogram divided by configured threshold and scale;
raw units remain instrument-sensitive. Neither value is a calibrated win probability.
Entry is close; stop/target are configured ATR/R suggestions. No holding duration
or frequency of wins is established by this module.

Config section: strategy_engine.s06_scalping
================================================================================
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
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

    Maintains timestamped histogram history for an optional adjacent-bar cross
    bonus. Quality vetoes do not suppress delivered observations. This is not
    a guarantee of session identity, execution quality or trade outcomes.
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
        self._macd_ts: deque = deque(maxlen=2)     # the bar time of each buffered histogram (SB-03)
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

        bar_ts = ""
        raw_ts = candle.get("timestamp")
        if raw_ts is not None:
            try:
                observed = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00"))
                if observed.tzinfo is None:
                    observed = observed.replace(tzinfo=timezone.utc)
                bar_ts = observed.astimezone(timezone.utc).isoformat()
            except (ValueError, TypeError, OverflowError):
                pass

        def no_trade(regime: str, reason: str) -> StrategyResult:
            rejected = self._no_trade(regime)
            rejected.ts = bar_ts
            rejected.reason = reason
            return rejected

        # FR-007: observe the histogram on every DELIVERED bar (before any guard return) so a cross is
        # always between two adjacent stream bars, never against a stale accepted observation.
        # FR-005: the RAW histogram, the scale macd_hist_min is declared in (z-scores are not).
        macd_hist = self._x(features, "macd_hist_raw")
        # SB-03: a cross is a sign change between two ADJACENT bars. When this bar is not exactly one
        # bar after the buffered one (a gap, or a bar without a time -> contiguity unprovable) the
        # buffered histogram is not a valid prior: drop it rather than compare across the gap.
        ts = candle.get("timestamp")
        if self._macd_ts and not self._contiguous(self._macd_ts[-1], ts):
            self._macd_buf.clear()
            self._macd_ts.clear()
        self._macd_buf.append(macd_hist)
        self._macd_ts.append(ts)

        hour = self._x(features, "hour_of_day")
        # FM-146 quote spread (fraction). Unknown spread is NOT zero: no quote -> no trade.
        if features.get("spread_pct") is None:
            return no_trade("UNKNOWN", "MISSING_SPREAD")
        spread_pct = float(features["spread_pct"])
        volatility_ratio = self._x(features, "volatility_ratio")

        # Session + quality guards
        if not (hour_start <= hour <= hour_end):
            return no_trade("UNKNOWN", "OUTSIDE_SESSION_HOURS")
        if spread_pct > max_spread:
            return no_trade("UNKNOWN", "SPREAD_ABOVE_MAXIMUM")
        if volatility_ratio > float(cfg["max_volatility_ratio"]):
            return no_trade("VOLATILE", "VOLATILITY_ABOVE_MAXIMUM")

        momentum = self._x(features, "momentum_score")

        cross_detected = self._detect_cross()

        signal: Optional[str] = None

        if macd_hist > macd_min and momentum > mom_min:
            signal = "BUY"
        elif macd_hist < -macd_min and momentum < -mom_min:
            signal = "SELL"

        if signal is None:
            return no_trade("RANGING", "NO_MACD_MOMENTUM_SIGNAL")

        body_ratio = self._x(features, "body_ratio")
        volume_ratio = self._x(features, "volume_ratio")
        close = float(candle["close"])
        atr = self._atr_price(features, close)

        if close <= 0.0 or atr <= 0.0:
            return no_trade("RANGING", "INVALID_PRICE_OR_ATR")

        confidence = float(cfg["base_confidence"])
        if cross_detected:
            confidence += float(cfg["cross_step"])
        if body_ratio > float(cfg["body_ratio_min"]):
            confidence += float(cfg["body_step"])
        if volume_ratio > float(cfg["volume_ratio_min"]):
            confidence += float(cfg["volume_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return no_trade("RANGING", "CONFIDENCE_BELOW_MINIMUM")

        regime = "TRENDING"

        if signal == "BUY":
            sl = close - atr * sl_mult
            tp = close + (close - sl) * tp_rr
        else:
            sl = close + atr * sl_mult
            tp = close - (sl - close) * tp_rr

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips, close)
        if lot <= 0.0:
            return no_trade(regime, "SIZING_REJECTED")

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
            ts=bar_ts,
        )
        result.validate()
        logger.info(
            "S6 Scalp signal: %s %s macd_hist=%.5f cross=%s conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, macd_hist, cross_detected, confidence, sl_inr,
        )
        return result

    def _detect_cross(self) -> bool:
        """Adjacent buffered histogram sides differ; zero belongs to the nonnegative side."""
        if len(self._macd_buf) < 2:
            return False
        prev, curr = self._macd_buf[0], self._macd_buf[1]
        return (prev >= 0.0) != (curr >= 0.0)

"""
s07_news_sentiment.py
================================================================================
S7 — Market-Proxy Guard + Zone-Proximity Trend Follower

Two-layer design:

  Layer 1 — S7-local market-quality guard:
    Rejects elevated candle-range/ATR ratios or wide quoted spread fractions.
    Missing quotes and nonfinite guard observations reject S7's own signal.
    No news/event feed is consumed and other strategies are not vetoed.

    Triggers:
      volatility_ratio  >= news_volatility_ratio  (e.g., 2.0×)
      spread_pct        >  max_spread_pct          (e.g., 0.05%)

  Layer 2 — Zone-Confirmed Trend Follow (when guard passes):
    trend_bias=+1 + zone_proximity(BUY, close) >= zone_proximity_min (FM-145) → BUY
    trend_bias=-1 + zone_proximity(SELL, close) >= zone_proximity_min → SELL
    trend_bias=0                                               → NO_TRADE

Confidence:
  base = 0.55
  + 0.15 if trend_strength_z > 0.7
  + 0.10 if momentum_score confirms direction
  + 0.10 if break_of_structure is nonzero (either direction)
  + 0.05 if volume_ratio > 1.2

Values above illustrate policy; configuration owns every threshold and increment.
FM-145 measures proximity, not zone quality. PULLBACK is an output label;
no temporal pullback sequence is checked. Entry is close with ATR/R geometry.
Score is proximity times positive strength (capped at 1), otherwise proximity;
the discontinuity at zero and direction-agnostic BOS bonus remain policy questions.
Neither score nor confidence is a calibrated outcome probability.
Config section: strategy_engine.s07_news_sentiment
================================================================================
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timezone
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


_S07NewsSentiment_KEYS = ("news_volatility_ratio", "max_spread_pct", "zone_proximity_min", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "base_confidence", "trend_strength_min", "trend_step", "momentum_min", "momentum_step", "bos_step", "volume_ratio_min", "volume_step")

def _load_s7_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s07_news_sentiment" not in se:
        raise ConfigKeyMissingError(
            ["s07_news_sentiment"], section="strategy_engine", consumer="S07NewsSentiment",
        )
    return require_all(
        se["s07_news_sentiment"], _S07NewsSentiment_KEYS,
        section_name="strategy_engine.s07_news_sentiment", consumer="S07NewsSentiment",
    )


class S07NewsSentiment(BaseStrategy):
    """
    Strategy S7: market-quality-guarded zone-proximity trend suggestion.

    The guard is local to S7. Proximity and EMA trend do not prove observed
    news sentiment, historical zone quality or a temporal pullback sequence.
    """

    _cfg_s7: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s7 = require_all(
                config, _S07NewsSentiment_KEYS,
                section_name="strategy_engine.s07_news_sentiment", consumer="S07NewsSentiment",
            )
        else:
            if not S07NewsSentiment._cfg_s7:
                S07NewsSentiment._cfg_s7 = _load_s7_cfg()
            self._cfg_s7 = S07NewsSentiment._cfg_s7

    @property
    def strategy_id(self) -> str:
        return "S7"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s7
        news_vol_ratio: float = float(cfg["news_volatility_ratio"])
        max_spread: float = float(cfg["max_spread_pct"])
        zone_min: float = float(cfg["zone_proximity_min"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])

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

        volatility_ratio = self._x(features, "volatility_ratio")
        # FM-146 quote spread (fraction). Unknown spread is NOT zero: no quote -> no trade.
        if features.get("spread_pct") is None:
            return no_trade("UNKNOWN", "MISSING_SPREAD")
        spread_pct = float(features["spread_pct"])

        if not math.isfinite(spread_pct):
            return no_trade("UNKNOWN", "NONFINITE_SPREAD")
        if not math.isfinite(volatility_ratio):
            return no_trade("UNKNOWN", "NONFINITE_VOLATILITY_RATIO")

        # Layer 1: market-quality veto for S7 only.
        if volatility_ratio >= news_vol_ratio:
            logger.debug(
                "S7 quality guard: vol_ratio=%.2f >= %.2f — NO_TRADE",
                volatility_ratio, news_vol_ratio,
            )
            return no_trade("VOLATILE", "VOLATILITY_AT_OR_ABOVE_MAXIMUM")
        if spread_pct > max_spread:
            logger.debug(
                "S7 quality guard: spread=%.5f > %.5f — NO_TRADE",
                spread_pct, max_spread,
            )
            return no_trade("VOLATILE", "SPREAD_ABOVE_MAXIMUM")

        # Layer 2: zone-confirmed trend
        trend = self._trend(features)
        trend_strength_z = self._x(features, "trend_strength_z")
        momentum = self._x(features, "momentum_score")
        bos = self._bos(features) != 0
        volume_ratio = self._x(features, "volume_ratio")

        if trend == 0:
            return no_trade("RANGING", "NO_DIRECTIONAL_TREND")
        signal: Optional[str] = "BUY" if trend == 1 else "SELL"
        from features.strategy_context import zone_proximity                     # FM-145
        from strategies.base_strategy import load_context_cfg                    # type: ignore
        _close = float(candle["close"])
        zone_prox = zone_proximity(features, signal, _close, self._atr_price(features, _close),
                                       float(load_context_cfg()["zone_proximity_radius_atr"]))
        if zone_prox is None:
            return no_trade("RANGING", "ZONE_PROXIMITY_UNAVAILABLE")
        if zone_prox < zone_min:
            return no_trade("RANGING", "ZONE_PROXIMITY_BELOW_MINIMUM")

        confidence = float(cfg["base_confidence"])
        if trend_strength_z > float(cfg["trend_strength_min"]):
            confidence += float(cfg["trend_step"])
        if signal == "BUY" and momentum > float(cfg["momentum_min"]):
            confidence += float(cfg["momentum_step"])
        elif signal == "SELL" and momentum < -float(cfg["momentum_min"]):
            confidence += float(cfg["momentum_step"])
        if bos:
            confidence += float(cfg["bos_step"])
        if volume_ratio > float(cfg["volume_ratio_min"]):
            confidence += float(cfg["volume_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return no_trade("RANGING", "CONFIDENCE_BELOW_MINIMUM")

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return no_trade("RANGING", "INVALID_PRICE_OR_ATR")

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
        score = min(zone_prox * trend_strength_z, 1.0) if trend_strength_z > 0 else zone_prox

        result = StrategyResult(
            score=score,
            intent="PULLBACK",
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
            "S7 Zone+Trend signal: %s %s zone=%.2f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, zone_prox, confidence, sl_inr,
        )
        return result

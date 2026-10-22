"""
s02_mean_reversion.py
================================================================================
S2 — Mean Reversion Strategy

Signals based on RSI extremes + Bollinger Band proximity.

BUY conditions (all required):
  1. rsi_14 < rsi_oversold threshold (default 30)
  2. close within bb_proximity_pct of bb_lower (price near lower band)
  3. trend_bias != "bearish"  (avoid trading into strong downtrend)

SELL conditions (all required):
  1. rsi_14 > rsi_overbought threshold (default 70)
  2. close within bb_proximity_pct of bb_upper (price near upper band)
  3. trend_bias != "bullish"  (avoid trading into strong uptrend)

Confidence scoring:
  base = 0.55
  + 0.10 if RSI extreme (< 20 BUY | > 80 SELL)
  + 0.10 if rejection_wick present (from feature set)
  + 0.10 if volume_ratio < 0.8 (low volume = exhaustion)
  + 0.05 if is_inside_bar (compression before reversal)

Config section: strategy_engine.s02_mean_reversion in production JSON.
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

from config_layer.production_config import get_prod_section   # type: ignore
from config_layer.strict_config import ConfigKeyMissingError, require_all
from strategies.base_strategy import BaseStrategy              # type: ignore
from strategies.strategy_result import StrategyResult          # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")


_S02MeanReversion_KEYS = ("rsi_oversold", "rsi_overbought", "bb_proximity_pct", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "base_confidence", "rsi_extreme_low", "rsi_extreme_high", "rsi_extreme_step", "rejection_step", "low_volume_ratio", "low_volume_step", "inside_bar_step")

def _load_s2_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s02_mean_reversion" not in se:
        raise ConfigKeyMissingError(
            ["s02_mean_reversion"], section="strategy_engine", consumer="S02MeanReversion",
        )
    return require_all(
        se["s02_mean_reversion"], _S02MeanReversion_KEYS,
        section_name="strategy_engine.s02_mean_reversion", consumer="S02MeanReversion",
    )


class S02MeanReversion(BaseStrategy):
    """
    Strategy S2: RSI + Bollinger Band Mean Reversion.

    Trades exhaustion moves — RSI at extremes, price at band boundaries.
    Avoids fading strong trends by checking trend_bias.
    """

    _cfg_s2: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s2 = require_all(
                config, _S02MeanReversion_KEYS,
                section_name="strategy_engine.s02_mean_reversion", consumer="S02MeanReversion",
            )
        else:
            if not S02MeanReversion._cfg_s2:
                S02MeanReversion._cfg_s2 = _load_s2_cfg()
            self._cfg_s2 = S02MeanReversion._cfg_s2

    @property
    def strategy_id(self) -> str:
        return "S2"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s2
        rsi_os: float = float(cfg["rsi_oversold"])
        rsi_ob: float = float(cfg["rsi_overbought"])
        bb_prox: float = float(cfg["bb_proximity_pct"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])

        rsi = self._x(features, "rsi_14")
        trend = self._trend(features)
        # Bollinger bands from the strategy context (pipeline mu_n +/- k*sigma_n, no second
        # calculation). Missing context = no trade, never a 0.0 band.
        if "bb_upper" not in features or "bb_lower" not in features:
            return self._no_trade("UNKNOWN")
        bb_upper = float(features["bb_upper"])
        bb_lower = float(features["bb_lower"])
        from features.strategy_context import rejection_support   # FM-143, directional
        volume_ratio = self._x(features, "volume_ratio")
        is_inside_bar = bool(self._x(features, "inside_bar"))   # schema slot 65 (was the off-schema name is_inside_bar)

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")

        signal: Optional[str] = None
        confidence = float(cfg["base_confidence"])

        # BUY: RSI oversold + price near lower BB + not in strong downtrend
        if (rsi < rsi_os
                and bb_lower > 0.0
                and abs(close - bb_lower) / close <= bb_prox
                and trend != -1):
            signal = "BUY"
            if rsi < float(cfg["rsi_extreme_low"]):
                confidence += float(cfg["rsi_extreme_step"])
            if rejection_support(features, "BUY"):
                confidence += float(cfg["rejection_step"])
            if volume_ratio < float(cfg["low_volume_ratio"]):
                confidence += float(cfg["low_volume_step"])
            if is_inside_bar:
                confidence += float(cfg["inside_bar_step"])

        # SELL: RSI overbought + price near upper BB + not in strong uptrend
        elif (rsi > rsi_ob
                and bb_upper > 0.0
                and abs(close - bb_upper) / close <= bb_prox
                and trend != 1):
            signal = "SELL"
            if rsi > float(cfg["rsi_extreme_high"]):
                confidence += float(cfg["rsi_extreme_step"])
            if rejection_support(features, "SELL"):
                confidence += float(cfg["rejection_step"])
            if volume_ratio < float(cfg["low_volume_ratio"]):
                confidence += float(cfg["low_volume_step"])
            if is_inside_bar:
                confidence += float(cfg["inside_bar_step"])

        if signal is None:
            return self._no_trade("RANGING")

        confidence = min(confidence, 1.0)
        if confidence < min_conf:
            return self._no_trade("RANGING")

        regime = "RANGING"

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

        # Normalised score: distance from RSI neutral (50) → 0..1
        score = min(abs(rsi - 50.0) / 50.0, 1.0)  # structural: RSI midpoint and half-range (the scale is 0..100)

        result = StrategyResult(
            score=score,
            intent="REVERSAL",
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
            "S2 MeanRev signal: %s %s rsi=%.1f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, rsi, confidence, sl_inr,
        )
        return result

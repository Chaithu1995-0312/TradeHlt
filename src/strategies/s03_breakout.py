"""
s03_breakout.py
================================================================================
S3 — Breakout Strategy

Evaluates closed-bar breakout conditions using confirmed swing prices and volume.
This adapter does not establish a fresh break, crossover, retest or setup identity.

BUY (bullish breakout):
  1. break_of_structure != 0 (any signed break; side is not matched here)
  2. close > last_swing_high_price + ATR_price * breakout_atr_mult
  3. volume_ratio >= min_volume_ratio  (volume confirms momentum)
  4. numeric trend_bias >= 0 (bullish or neutral)

SELL (bearish breakout):
  1. break_of_structure != 0
  2. close < last_swing_low_price - ATR_price * breakout_atr_mult
  3. volume_ratio >= min_volume_ratio
  4. numeric trend_bias <= 0 (bearish or neutral)

Confidence is configured base plus configured increments for displacement,
directional momentum, higher_high/lower_low and positive EMA alignment (not a cross).
The separate score caps positive displacement at 1; nonpositive displacement uses
the configured fallback. Neither value is established as a calibrated win probability.
Entry is the current close; SL is beyond the selected swing by configured price ATR,
and TP is a configured multiple of entry-to-stop distance. Geometry remains a suggestion.

Config section: strategy_engine.s03_breakout in production JSON.
================================================================================
"""

from __future__ import annotations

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


_S03Breakout_KEYS = ("breakout_atr_mult", "min_volume_ratio", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "base_confidence", "disp_strength_min", "disp_step", "momentum_min", "momentum_step", "structure_step", "ema_step", "score_without_displacement")

def _load_s3_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s03_breakout" not in se:
        raise ConfigKeyMissingError(
            ["s03_breakout"], section="strategy_engine", consumer="S03Breakout",
        )
    return require_all(
        se["s03_breakout"], _S03Breakout_KEYS,
        section_name="strategy_engine.s03_breakout", consumer="S03Breakout",
    )


class S03Breakout(BaseStrategy):
    """
    Strategy S3: Structural Breakout with Volume Confirmation.

    Evaluates price beyond a confirmed swing with configured relative volume.
    Entry is candle close; BUY stop is below the upper swing and SELL stop above
    the lower swing. Sustained conditions can emit again on subsequent bars.
    """

    _cfg_s3: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s3 = require_all(
                config, _S03Breakout_KEYS,
                section_name="strategy_engine.s03_breakout", consumer="S03Breakout",
            )
        else:
            if not S03Breakout._cfg_s3:
                S03Breakout._cfg_s3 = _load_s3_cfg()
            self._cfg_s3 = S03Breakout._cfg_s3

    @property
    def strategy_id(self) -> str:
        return "S3"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s3
        bo_atr_mult: float = float(cfg["breakout_atr_mult"])
        min_vol: float = float(cfg["min_volume_ratio"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])

        # Same observation contract as S1: runtime naive timestamps are UTC;
        # unavailable bar identity never becomes the current processing time.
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

        bos = self._bos(features) != 0   # signed slot: any break; direction comes from the price test below
        if not bos:
            return no_trade("UNKNOWN", "NO_STRUCTURE_BREAK")

        volume_ratio = self._x(features, "volume_ratio")
        if volume_ratio < min_vol:
            return no_trade("UNKNOWN", "VOLUME_BELOW_MINIMUM")

        trend = self._trend(features)
        # swing PRICES (FM-066/067); `swing_high` / `swing_low` are the 0/1 pivot flags.
        if "last_swing_high_price" not in features or "last_swing_low_price" not in features:
            return no_trade("UNKNOWN", "MISSING_SWING_CONTEXT")
        swing_high = float(features["last_swing_high_price"])
        swing_low = float(features["last_swing_low_price"])
        higher_high = bool(self._x(features, "higher_high"))
        lower_low = bool(self._x(features, "lower_low"))
        disp_strength = self._x(features, "disp_strength")
        momentum = self._x(features, "momentum_score")
        ema_fast = self._x(features, "ema_fast")
        ema_slow = self._x(features, "ema_slow")

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return no_trade("UNKNOWN", "INVALID_PRICE_OR_ATR")

        signal: Optional[str] = None
        confidence = float(cfg["base_confidence"])

        # Bullish breakout
        if (trend >= 0
                and swing_high > 0.0
                and close > swing_high + atr * bo_atr_mult):
            signal = "BUY"
            if disp_strength > float(cfg["disp_strength_min"]):
                confidence += float(cfg["disp_step"])
            if momentum > float(cfg["momentum_min"]):
                confidence += float(cfg["momentum_step"])
            if higher_high:
                confidence += float(cfg["structure_step"])
            if ema_fast > 0 and ema_slow > 0 and ema_fast > ema_slow:
                confidence += float(cfg["ema_step"])

        # Bearish breakout
        elif (trend <= 0
                and swing_low > 0.0
                and close < swing_low - atr * bo_atr_mult):
            signal = "SELL"
            if disp_strength > float(cfg["disp_strength_min"]):
                confidence += float(cfg["disp_step"])
            if momentum < -float(cfg["momentum_min"]):
                confidence += float(cfg["momentum_step"])
            if lower_low:
                confidence += float(cfg["structure_step"])
            if ema_fast > 0 and ema_slow > 0 and ema_fast < ema_slow:
                confidence += float(cfg["ema_step"])

        if signal is None:
            return no_trade("BREAKOUT", "NO_ELIGIBLE_BREAKOUT")

        confidence = min(confidence, 1.0)
        if confidence < min_conf:
            return no_trade("BREAKOUT", "CONFIDENCE_BELOW_MINIMUM")

        regime = "BREAKOUT"

        if signal == "BUY":
            # SL below the breakout level (swing_high)
            sl = swing_high - atr * sl_mult
            tp = close + (close - sl) * tp_rr
        else:
            # SL above the breakout level (swing_low)
            sl = swing_low + atr * sl_mult
            tp = close - (sl - close) * tp_rr

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips, close)
        if lot <= 0.0:
            return no_trade(regime, "SIZING_REJECTED")

        sl_inr = self._calc_sl_inr(close, sl, lot)
        tp_inr = self._calc_tp_inr(close, tp, lot)
        score = min(disp_strength, 1.0) if disp_strength > 0.0 else float(cfg["score_without_displacement"])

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
            "S3 Breakout signal: %s %s vol_ratio=%.2f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, volume_ratio, confidence, sl_inr,
        )
        return result

"""
s09_pattern_recog.py
================================================================================
S9 — Pattern Recognition Strategy

Maps the CANONICAL candle-pattern flags (FM-103..120, computed once by the pipeline) to a
same-bar directional signal through the registered pattern evidence score (FM-144):

  score_d = max over the patterns pointing in direction d of w_p * flag_p    (versioned weights,
            strategy_context.pattern_weights; LONG_ARM / SHORT_ARM of features.confirmation_state)
  BUY ⇔ score_BUY ≥ min_pattern_score and score_BUY > score_SELL;  SELL mirrored; a tie = no trade
  base confidence = score_d (evidence strength, NOT a win probability)

2026-10-21 (user): S9 no longer re-detects patterns from raw candles (that was a second copy of the
pattern rules); S14 is the separate next-candle-confirmed variant.

Confidence is then scaled by trend alignment and confirmation:
  +0.10 if trend_bias matches signal direction
  +0.10 if momentum_score > 0.5 (BUY) or < -0.5 (SELL)
  +0.05 if volume_ratio > 1.2 (confirmation volume)

Config section: strategy_engine.s09_pattern_recog in production JSON.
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


_S09PatternRecog_KEYS = ("min_pattern_score", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "trend_step", "momentum_min", "momentum_step", "volume_ratio_min", "volume_step")

def _load_s9_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s09_pattern_recog" not in se:
        raise ConfigKeyMissingError(
            ["s09_pattern_recog"], section="strategy_engine", consumer="S09PatternRecog",
        )
    return require_all(
        se["s09_pattern_recog"], _S09PatternRecog_KEYS,
        section_name="strategy_engine.s09_pattern_recog", consumer="S09PatternRecog",
    )


class S09PatternRecog(BaseStrategy):
    """
    Strategy S9: Candlestick Pattern Recognition.

    Maintains a 3-candle rolling buffer to detect both single-candle and
    two-candle reversal patterns. Falls back to single-candle only until
    buffer is warm (>= 2 candles).
    """

    _cfg_s9: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s9 = require_all(
                config, _S09PatternRecog_KEYS,
                section_name="strategy_engine.s09_pattern_recog", consumer="S09PatternRecog",
            )
        else:
            if not S09PatternRecog._cfg_s9:
                S09PatternRecog._cfg_s9 = _load_s9_cfg()
            self._cfg_s9 = S09PatternRecog._cfg_s9

    @property
    def strategy_id(self) -> str:
        return "S9"

    # ── Public interface ───────────────────────────────────────────────────────

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s9
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])

        from features.strategy_context import pattern_evidence_score   # FM-144
        from strategies.base_strategy import load_context_cfg           # type: ignore
        weights = load_context_cfg()["pattern_weights"]
        s_buy = pattern_evidence_score(features, "BUY", weights)
        s_sell = pattern_evidence_score(features, "SELL", weights)
        best = max(s_buy, s_sell)
        if best < float(cfg["min_pattern_score"]) or s_buy == s_sell:
            return self._no_trade("UNKNOWN")
        signal = "BUY" if s_buy > s_sell else "SELL"
        pattern = f"score_{signal.lower()}={best:.2f}"
        base_conf = best

        # Confidence adjustments
        trend = self._trend(features)
        momentum = self._x(features, "momentum_score")
        volume_ratio = self._x(features, "volume_ratio")

        confidence = base_conf
        if signal == "BUY" and trend == 1:
            confidence += float(cfg["trend_step"])
        elif signal == "SELL" and trend == -1:
            confidence += float(cfg["trend_step"])
        if signal == "BUY" and momentum > float(cfg["momentum_min"]):
            confidence += float(cfg["momentum_step"])
        elif signal == "SELL" and momentum < -float(cfg["momentum_min"]):
            confidence += float(cfg["momentum_step"])
        if volume_ratio > float(cfg["volume_ratio_min"]):
            confidence += float(cfg["volume_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return self._no_trade("UNKNOWN")

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")

        regime = "TRENDING" if trend != 0 else "RANGING"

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

        result = StrategyResult(
            score=base_conf,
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
            "S9 pattern=%s signal=%s %s conf=%.2f sl_inr=INR%.0f",
            pattern, signal, self.pair, confidence, sl_inr,
        )
        return result

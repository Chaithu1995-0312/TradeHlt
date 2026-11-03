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

Confidence adds configured trend, directional momentum and volume bonuses,
then clips at 1. Opposing trend is not a veto. Weights and thresholds are
configuration-owned policy; this evidence score is not a calibrated probability.

Config section: strategy_engine.s09_pattern_recog in production JSON.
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

    Consumes completed-bar pattern flags through FM-144, without a local buffer
    or detector. Stronger-side same-bar selection is distinct from S14's
    next-bar confirmation. REVERSAL is a policy label, not proof of a reversal.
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

        from features.strategy_context import pattern_evidence_score   # FM-144
        from features.confirmation_state import LONG_ARM, SHORT_ARM
        from strategies.base_strategy import load_context_cfg           # type: ignore
        context_cfg = load_context_cfg()
        weights = context_cfg["pattern_weights"]
        s_buy = pattern_evidence_score(features, "BUY", weights)
        s_sell = pattern_evidence_score(features, "SELL", weights)
        # Attribute the authority's scores; do not redetect patterns or rescore them.
        directional_scores = {"BUY": s_buy, "SELL": s_sell}
        active_patterns = {
            direction: [name for name in names if float(features[name]) > 0.0]
            for direction, names in (("BUY", LONG_ARM), ("SELL", SHORT_ARM))
        }
        score_evidence = {
            "pattern_weights_version": context_cfg["pattern_weights_version"],
            "configured_pattern_weights": {name: float(weights[name]) for name in (*LONG_ARM, *SHORT_ARM)},
            "pattern_flags": {name: float(features[name]) for name in (*LONG_ARM, *SHORT_ARM)},
            "directional_scores": directional_scores,
            "active_patterns": active_patterns,
            "winning_patterns": {
                direction: [name for name in names if float(weights[name]) == directional_scores[direction]]
                for direction, names in active_patterns.items()
            },
            "selected_direction": None,
            "confidence_increments": None,
            "confidence_before_clip": None,
            "confidence": None,
        }

        def no_trade(regime: str, reason: str) -> StrategyResult:
            rejected = self._no_trade(regime)
            rejected.ts = bar_ts
            rejected.reason = reason
            rejected.score_evidence = score_evidence
            return rejected

        best = max(s_buy, s_sell)
        if best < float(cfg["min_pattern_score"]):
            return no_trade("UNKNOWN", "PATTERN_SCORE_BELOW_MINIMUM")
        if s_buy == s_sell:
            return no_trade("UNKNOWN", "TIED_PATTERN_SCORES")
        signal = "BUY" if s_buy > s_sell else "SELL"
        score_evidence["selected_direction"] = signal
        pattern = f"score_{signal.lower()}={best:.2f}"
        base_conf = best

        # Confidence adjustments
        trend = self._trend(features)
        momentum = self._x(features, "momentum_score")
        volume_ratio = self._x(features, "volume_ratio")

        increments = {"trend": 0.0, "momentum": 0.0, "volume": 0.0}
        confidence = base_conf
        if signal == "BUY" and trend == 1:
            increments["trend"] = float(cfg["trend_step"])
            confidence += increments["trend"]
        elif signal == "SELL" and trend == -1:
            increments["trend"] = float(cfg["trend_step"])
            confidence += increments["trend"]
        if signal == "BUY" and momentum > float(cfg["momentum_min"]):
            increments["momentum"] = float(cfg["momentum_step"])
            confidence += increments["momentum"]
        elif signal == "SELL" and momentum < -float(cfg["momentum_min"]):
            increments["momentum"] = float(cfg["momentum_step"])
            confidence += increments["momentum"]
        if volume_ratio > float(cfg["volume_ratio_min"]):
            increments["volume"] = float(cfg["volume_step"])
            confidence += increments["volume"]
        score_evidence["confidence_increments"] = increments
        score_evidence["confidence_before_clip"] = confidence
        confidence = min(confidence, 1.0)
        score_evidence["confidence"] = confidence

        if confidence < min_conf:
            return no_trade("UNKNOWN", "CONFIDENCE_BELOW_MINIMUM")

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return no_trade("UNKNOWN", "INVALID_PRICE_OR_ATR")

        regime = "TRENDING" if trend != 0 else "RANGING"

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
            ts=bar_ts,
            score_evidence=score_evidence,
        )
        result.validate()
        logger.info(
            "S9 pattern=%s signal=%s %s conf=%.2f sl_inr=INR%.0f",
            pattern, signal, self.pair, confidence, sl_inr,
        )
        return result

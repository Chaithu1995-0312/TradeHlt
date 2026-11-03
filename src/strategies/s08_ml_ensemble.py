"""
s08_ml_ensemble.py
================================================================================
S8 — ML Ensemble Strategy (BitNet + Feature-Weighted Scorer)

Two-tier design with optional BitNet inference:

  Tier 1 — BitNet score (optional import, fail-open):
    If the facade imports, calls bitnet_score() with its separate six-field
    named packet and blends its scalar with the feature scorer. The facade's
    legacy composition loads a JSON model; this is not a zone-model vector.
    On import unavailability or packet/inference/decode error, uses the feature
    scorer alone. Import availability is not inference success. The CRT rail's
    use_bitnet flag does not select S8's independent optional call.

  Tier 2 — Feature-Weighted Scorer (always available):
    Combines five normalised sub-scores with configurable weights:
      rsi_score      = |rsi_14 − 50| / 50           (distance from neutral)
      momentum_score = min(|momentum_score|, 1)
      macd_score     = |tanh(macd_hist_z / (relative_atr * macd_atr_scale))|
      volume_score   = min(volume_ratio / volume_score_scale, 1)
      trend_score    = min(|trend_strength_z|, 1)

    Weighted sum feeds the optional blend, then the ensemble is clipped to [0, 1].
    The MACD z-score/relative-ATR policy is retained pending SB-07 resolution.

Signal direction:
    Determined by the sign of summed directional votes (abstentions allowed):
      - trend_bias:       bullish → +1,  bearish → -1
      - rsi_14:           < 45   → +1,  > 55    → -1
      - macd_hist_z:      > 0    → +1,  < 0     → -1
      - momentum_score:   > 0    → +1,  < 0     → -1
    Net vote > 0 → BUY, < 0 → SELL, == 0 → NO_TRADE.

The model scalar does not select direction. One non-abstaining vote can suffice.
Confidence is configured affine/clipped score, not a calibrated probability.
BREAKOUT/PULLBACK labels derive from nonzero/zero EMA trend, not an observed
breakout or pullback sequence. Geometry uses price ATR; scoring/model keep
relative ATR. Thresholds, weights and scales belong to configuration.
Config section: strategy_engine.s08_ml_ensemble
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

# Optional BitNet import — fail-open per CONVENTIONS.md §error-handling
try:
    from bitnet.bitnet_inference import bitnet_score as _bitnet_score  # type: ignore
    _BITNET_AVAILABLE = True
except Exception:
    _BITNET_AVAILABLE = False

from config_layer.production_config import get_prod_section   # type: ignore
from config_layer.strict_config import ConfigKeyMissingError, require_all
from strategies.base_strategy import BaseStrategy              # type: ignore
from strategies.strategy_result import StrategyResult          # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")

if not _BITNET_AVAILABLE:
    logger.warning("S8: bitnet_inference unavailable — using feature scorer only")


_S08MLEnsemble_KEYS = ("min_score", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "bitnet_weight", "feature_weight", "rsi_weight", "momentum_weight", "macd_weight", "volume_weight", "trend_weight", "conf_base", "conf_scale", "volume_score_scale", "macd_atr_scale", "rsi_vote_buy", "rsi_vote_sell")

def _load_s8_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s08_ml_ensemble" not in se:
        raise ConfigKeyMissingError(
            ["s08_ml_ensemble"], section="strategy_engine", consumer="S08MLEnsemble",
        )
    return require_all(
        se["s08_ml_ensemble"], _S08MLEnsemble_KEYS,
        section_name="strategy_engine.s08_ml_ensemble", consumer="S08MLEnsemble",
    )


class S08MLEnsemble(BaseStrategy):
    """
    Strategy S8: ML Ensemble (BitNet + Feature-Weighted).

    Blends an optional legacy JSON-model facade scalar with a deterministic
    feature score. Direction comes from net indicator votes; model-input
    semantics/calibration and MACD representation policy remain uncertified.
    """

    _cfg_s8: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s8 = require_all(
                config, _S08MLEnsemble_KEYS,
                section_name="strategy_engine.s08_ml_ensemble", consumer="S08MLEnsemble",
            )
        else:
            if not S08MLEnsemble._cfg_s8:
                S08MLEnsemble._cfg_s8 = _load_s8_cfg()
            self._cfg_s8 = S08MLEnsemble._cfg_s8

    @property
    def strategy_id(self) -> str:
        return "S8"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s8
        min_score: float = float(cfg["min_score"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])
        bn_weight: float = float(cfg["bitnet_weight"])
        feat_weight: float = float(cfg["feature_weight"])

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

        score_evidence = {
            "feature_score": None,
            "model_status": "not_attempted",
            "model_attempted": False,
            "model_score": None,
            "model_error_type": None,
            "fallback_stage": None,
            "configured_weights": {"bitnet": bn_weight, "feature": feat_weight},
            "effective_weights": None,
            "ensemble_score": None,
            "votes": None,
        }

        def no_trade(regime: str, reason: str) -> StrategyResult:
            rejected = self._no_trade(regime)
            rejected.ts = bar_ts
            rejected.reason = reason
            rejected.score_evidence = score_evidence
            return rejected

        close = float(candle["close"])
        atr = self._x(features, "atr")
        atr_px = self._atr_price(features, close)   # price-unit ATR for SL; score/BitNet keep relative `atr`
        if close <= 0.0 or atr <= 0.0:
            return no_trade("UNKNOWN", "INVALID_PRICE_OR_ATR")

        feature_score = self._feature_score(features, atr, cfg)
        score_evidence["feature_score"] = feature_score
        score_evidence["effective_weights"] = {"bitnet": 0.0, "feature": 1.0}

        # Blend with BitNet when available
        if _BITNET_AVAILABLE:
            model_stage = "input_projection"
            try:
                # Separate model packet; do not substitute a trained zone-model vector.
                packet = {
                    "body_ratio":          self._x(features, "body_ratio"),
                    "retest_depth":        self._x(features, "retest_depth"),
                    "disp_strength":       self._x(features, "disp_strength"),
                    "atr":                 atr,
                    "candles_since_sweep": int(self._x(features, "candles_since_sweep")),
                    "double_sweep":        float(bool(self._x(features, "double_sweep"))),
                }
                model_stage = "inference"
                score_evidence["model_attempted"] = True
                raw = _bitnet_score(packet)
                model_stage = "score_decode"
                bn_val = float(raw) if isinstance(raw, (int, float)) else float(raw["score"])
                model_stage = "blend"
                ensemble_score = bn_weight * bn_val + feat_weight * feature_score
                score_evidence["model_status"] = "succeeded"
                score_evidence["model_score"] = bn_val
                score_evidence["effective_weights"] = {"bitnet": bn_weight, "feature": feat_weight}
            except Exception as exc:
                logger.warning("S8: BitNet call failed (%s) — feature scorer only", exc)
                ensemble_score = feature_score
                score_evidence["model_status"] = "fallback_error"
                score_evidence["model_error_type"] = type(exc).__name__
                score_evidence["fallback_stage"] = model_stage
        else:
            ensemble_score = feature_score
            score_evidence["model_status"] = "import_unavailable"

        ensemble_score = min(max(ensemble_score, 0.0), 1.0)
        score_evidence["ensemble_score"] = ensemble_score

        if ensemble_score < min_score:
            return no_trade("UNKNOWN", "SCORE_BELOW_MINIMUM")

        vote_evidence: dict = {}
        signal = self._vote_signal(features, evidence=vote_evidence)
        score_evidence["votes"] = vote_evidence
        if signal is None:
            return no_trade("UNKNOWN", "NO_DIRECTIONAL_VOTE")

        trend = self._trend(features)
        regime = "TRENDING" if trend != 0 else "RANGING"

        confidence = float(cfg["conf_base"]) + ensemble_score * float(cfg["conf_scale"])
        confidence = min(confidence, 1.0)
        if confidence < min_conf:
            return no_trade(regime, "CONFIDENCE_BELOW_MINIMUM")

        if signal == "BUY":
            sl = close - atr_px * sl_mult
            tp = close + (close - sl) * tp_rr
        else:
            sl = close + atr_px * sl_mult
            tp = close - (sl - close) * tp_rr

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips, close)
        if lot <= 0.0:
            return no_trade(regime, "SIZING_REJECTED")

        sl_inr = self._calc_sl_inr(close, sl, lot)
        tp_inr = self._calc_tp_inr(close, tp, lot)

        result = StrategyResult(
            score=ensemble_score,
            intent="BREAKOUT" if regime == "TRENDING" else "PULLBACK",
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
            "S8 ensemble signal: %s %s score=%.3f conf=%.2f sl_inr=INR%.0f model_status=%s",
            signal, self.pair, ensemble_score, confidence, sl_inr, score_evidence["model_status"],
        )
        return result

    # ── Scoring helpers ───────────────────────────────────────────────────────

    def _feature_score(self, features: dict, atr: float, cfg: dict) -> float:
        """Weighted combination of five normalised sub-scores."""
        w_rsi = float(cfg["rsi_weight"])
        w_mom = float(cfg["momentum_weight"])
        w_macd = float(cfg["macd_weight"])
        w_vol = float(cfg["volume_weight"])
        w_trend = float(cfg["trend_weight"])

        rsi = self._x(features, "rsi_14")
        momentum = self._x(features, "momentum_score")
        macd_hist = self._x(features, "macd_hist_z")
        volume_ratio = self._x(features, "volume_ratio")
        trend_strength_z = self._x(features, "trend_strength_z")

        rsi_score = abs(rsi - 50.0) / 50.0  # structural: RSI midpoint and half-range (the scale is 0..100)
        mom_score = min(abs(momentum), 1.0)
        # Existing SB-07 policy: z-score divided by relative ATR and configured scale.
        # This is not raw MACD/price-ATR normalization; do not change representation here.
        macd_score = abs(math.tanh(macd_hist / (atr * float(cfg["macd_atr_scale"])))) if atr > 0 else 0.0
        vol_score = min(volume_ratio / float(cfg["volume_score_scale"]), 1.0)
        trend_score = min(abs(trend_strength_z), 1.0)

        return (w_rsi * rsi_score + w_mom * mom_score + w_macd * macd_score
                + w_vol * vol_score + w_trend * trend_score)

    def _vote_signal(self, features: dict, *, evidence: Optional[dict] = None) -> Optional[str]:
        """Sign of net votes; optionally retain the exact contributions used."""
        trend = self._trend(features)   # numeric schema slot: +1 / -1 / 0
        rsi = self._x(features, "rsi_14")
        macd_hist = self._x(features, "macd_hist_z")
        momentum = self._x(features, "momentum_score")

        contributions = {
            "trend": trend,
            "rsi": 1 if rsi < float(self._cfg_s8["rsi_vote_buy"]) else (-1 if rsi > float(self._cfg_s8["rsi_vote_sell"]) else 0),
            "macd_hist_z": 1 if macd_hist > 0 else (-1 if macd_hist < 0 else 0),
            "momentum": 1 if momentum > 0 else (-1 if momentum < 0 else 0),
        }
        if evidence is not None:
            evidence.update(contributions)
        votes = sum(contributions.values())

        if votes > 0:
            return "BUY"
        if votes < 0:
            return "SELL"
        return None

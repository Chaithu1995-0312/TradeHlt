"""
s01_crt_wrapper.py
================================================================================
S1 — CRT Strategy Wrapper

Adapter pattern: wraps the existing `engines.crt_engine.compute()` module
function and converts its score dict into a StrategyResult.

Zero changes to the existing CRT engine — this is a pure adapter.

Config section: strategy_engine.s01_crt in production JSON.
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

from config_layer.production_config import get_prod_section, get_prod_config   # type: ignore
from config_layer.strict_config import ConfigKeyMissingError, require_all
from engines import crt_engine                                                  # type: ignore
from strategies.base_strategy import BaseStrategy                               # type: ignore
from strategies.strategy_result import StrategyResult                           # type: ignore
from utils.logging_config import get_flow_logger                                # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")


_S01CRTWrapper_KEYS = ("min_score", "sl_atr_mult", "tp_rr_ratio", "confidence_scale", "pullback_retest_depth_min")

def _load_s1_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s01_crt" not in se:
        raise ConfigKeyMissingError(
            ["s01_crt"], section="strategy_engine", consumer="S01CRTWrapper",
        )
    return require_all(
        se["s01_crt"], _S01CRTWrapper_KEYS,
        section_name="strategy_engine.s01_crt", consumer="S01CRTWrapper",
    )


def _load_score_component_weights() -> tuple:
    """PLAN-002: read the HOW-owned engines-path weights from production config.
    Raises KeyError if missing — no CODE defaults permitted."""
    try:
        crt_sec = get_prod_section("crt_engine")
        raw = crt_sec["score_component_weights"]
        return tuple(float(c) for c in raw)
    except Exception as exc:
        logger.error("PLAN-002: score_component_weights not loadable from prod config: %s", exc)
        raise


class S01CRTWrapper(BaseStrategy):
    """
    Strategy S1: Candle Range Theory (CRT).

    Delegates scoring to the existing deterministic CRT engine and maps the
    numeric score + feature flags to a StrategyResult.

    Signal direction is determined by:
      trend_bias + break_of_structure or sweep_detected.
    Entry geometry: close ± ATR * sl_atr_mult; TP at 1:tp_rr_ratio.
    """

    _cfg_s1: dict = {}
    _score_component_weights: tuple = ()

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s1 = require_all(
                config, _S01CRTWrapper_KEYS,
                section_name="strategy_engine.s01_crt", consumer="S01CRTWrapper",
            )
        else:
            if not S01CRTWrapper._cfg_s1:
                S01CRTWrapper._cfg_s1 = _load_s1_cfg()
            self._cfg_s1 = S01CRTWrapper._cfg_s1
        if not S01CRTWrapper._score_component_weights:
            S01CRTWrapper._score_component_weights = _load_score_component_weights()

    @property
    def strategy_id(self) -> str:
        return "S1"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s1
        min_score: float = float(cfg["min_score"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        conf_scale: float = float(cfg["confidence_scale"])

        # Use the caller's bar identity, never replay processing time. Runtime bar
        # timestamps without an offset are UTC. Legacy callers without a valid
        # timestamp retain their decision, but cannot claim an observation time.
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

        def no_trade(regime: str = "UNKNOWN", reason: str = "") -> StrategyResult:
            rejected = self._no_trade(regime)
            rejected.ts = bar_ts
            rejected.reason = reason
            return rejected

        # The session is a NAMED label in live ("london"); it only builds the id (crt_engine.compute
        # never reads it), so it is read as text, not float-converted (SB-01).
        trade_id = f"S1_{self.pair}_{self._label(features, 'session')}"
        try:
            result = crt_engine.compute(
                trade_id, features,
                {"score_component_weights": list(self._score_component_weights)},
            )
        except Exception as exc:
            logger.warning("S1 CRT engine error: %s", exc)
            return no_trade(reason=f"CRT_SCORER_ERROR: {exc}")

        if result.get("reason"):
            return no_trade(reason=f"CRT_SCORER_ERROR: {result['reason']}")

        score = float(result["score"])
        if score < min_score:
            return no_trade(reason="SCORE_BELOW_MINIMUM")

        trend = self._trend(features)
        bos = self._bos(features)
        sweep = bool(self._x(features, "sweep_detected"))

        if trend == 1 and (bos == 1 or sweep):
            signal, regime, intent = "BUY", "TRENDING", "BREAKOUT"
        elif trend == -1 and (bos == -1 or sweep):
            signal, regime, intent = "SELL", "TRENDING", "BREAKOUT"
        elif trend == 1 and self._x(features, "retest_depth") > float(cfg["pullback_retest_depth_min"]):
            signal, regime, intent = "BUY", "RANGING", "PULLBACK"
        elif trend == -1 and self._x(features, "retest_depth") > float(cfg["pullback_retest_depth_min"]):
            signal, regime, intent = "SELL", "RANGING", "PULLBACK"
        else:
            return no_trade(reason="NO_DIRECTIONAL_SETUP")

        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return no_trade(regime, "INVALID_PRICE_OR_ATR")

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
        confidence = min(score * conf_scale, 1.0)

        result_obj = StrategyResult(
            score=score,
            intent=intent,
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
            # S01 understands CRT transition path — builder uses CRT-enriched evidence.
            capabilities=frozenset({"transition_path"}),
        )
        result_obj.validate()
        logger.info(
            "S1 signal: %s %s score=%.3f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, score, confidence, sl_inr,
        )
        return result_obj

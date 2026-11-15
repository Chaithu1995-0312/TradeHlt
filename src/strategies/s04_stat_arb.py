"""
s04_stat_arb.py
================================================================================
S4 — EMA-Spread Fade (ATR-normalised; not a statistical z-score)

  ema_spread_atr = (ema_fast − ema_slow) / ATR_price            (ATR_price = atr * close, FM-074)
  SELL ⇔ ema_spread_atr >  spread_atr_entry and ema_spread_atr < previous bar's value (contracting)
  BUY  ⇔ ema_spread_atr < −spread_atr_entry and ema_spread_atr > previous bar's value (contracting)

2026-10-21 (user): the old trend_filter is removed — trend_bias is sign(ema_fast − ema_slow), so it
vetoed exactly the side this fade signals and S4 could never trade. A replacement regime gate must
use evidence independent of the spread's sign. A missing previous bar (or a gap) is no trade.

FM-030 owns the normalized spread. Contraction is of that ratio: ATR growth can
reduce it even with unchanged EMAs. This is not a fitted statistical z-score or
evidence that the price spread must revert.
Confidence uses configured base plus a continuous, capped excess-spread increment,
configured RSI support and extension-direction momentum (negative for BUY,
positive for SELL). These bonuses do not establish reversal confirmation or a
calibrated win probability. Entry is close; SL/TP remain configured ATR/R geometry.

Config section: strategy_engine.s04_stat_arb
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
from features.fm_resolve import resolve_fm_callable
from strategies.base_strategy import BaseStrategy              # type: ignore
from strategies.strategy_result import StrategyResult          # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")

_EMA_SPREAD_ATR = resolve_fm_callable("FM-030")


_S04StatArb_KEYS = ("spread_atr_entry", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "base_confidence", "excess_step", "excess_cap", "rsi_confirm_buy", "rsi_confirm_sell", "rsi_step", "momentum_confirm", "momentum_step", "score_scale")

_S04StatArb_KEYS = ("z_entry_threshold", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "trend_filter")

def _load_s4_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s04_stat_arb" not in se:
        raise ConfigKeyMissingError(
            ["s04_stat_arb"], section="strategy_engine", consumer="S04StatArb",
        )
    return require_all(
        se["s04_stat_arb"], _S04StatArb_KEYS,
        section_name="strategy_engine.s04_stat_arb", consumer="S04StatArb",
    )


class S04StatArb(BaseStrategy):
    """
    Strategy S4: ATR-normalized EMA-spread fade.

    Measures how far the fast EMA has deviated from the slow EMA, normalised
    by ATR. Fades a still-extended ratio after one contiguous bar of contraction;
    this does not establish statistical arbitrage or a reversion probability.
    """

    _cfg_s4: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s4 = require_all(
                config, _S04StatArb_KEYS,
                section_name="strategy_engine.s04_stat_arb", consumer="S04StatArb",
            )
        else:
            if not S04StatArb._cfg_s4:
                S04StatArb._cfg_s4 = _load_s4_cfg()
            self._cfg_s4 = S04StatArb._cfg_s4

    @property
    def strategy_id(self) -> str:
        return "S4"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s4
        z_entry: float = float(cfg["spread_atr_entry"])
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

        ema_fast = self._x(features, "ema_fast")
        ema_slow = self._x(features, "ema_slow")
        atr = self._x(features, "atr")
        close = float(candle["close"])
        atr_px = self._atr_price(features, close)   # price-unit ATR for SL/TP

        if close <= 0.0 or atr <= 0.0 or ema_fast <= 0.0 or ema_slow <= 0.0:
            return no_trade("UNKNOWN", "INVALID_PRICE_ATR_OR_EMA")

        # Resolve the quantity explicitly; the named ema_spread slot can hold the
        # legacy FM-022 under other configs. No local re-derivation of FM-030.
        spread_atr = _EMA_SPREAD_ATR(ema_fast, ema_slow, atr, close)
        prev, prev_ts = self.__dict__.get("_prev_spread"), self.__dict__.get("_prev_ts")
        ts = candle.get("timestamp")
        self._prev_spread, self._prev_ts = spread_atr, ts
        contiguous = prev is not None and self._contiguous(prev_ts, ts)   # a missing time is not contiguous

        if abs(spread_atr) < z_entry or not contiguous:
            if not contiguous:
                reason = "PREVIOUS_BAR_UNAVAILABLE" if prev is None else "NONCONTIGUOUS_BAR"
            else:
                reason = "SPREAD_BELOW_MINIMUM"
            return no_trade("RANGING", reason)

        rsi = self._x(features, "rsi_14")
        momentum = self._x(features, "momentum_score")

        signal: Optional[str] = None

        # Spread overextended upward → expect reversion → SELL
        if spread_atr > z_entry and spread_atr < prev:
            signal = "SELL"

        # Spread overextended downward and contracting toward zero → BUY
        elif spread_atr < -z_entry and spread_atr > prev:
            signal = "BUY"

        if signal is None:
            return no_trade("RANGING", "NO_ELIGIBLE_CONTRACTION")

        # Confidence
        excess = max(abs(spread_atr) - z_entry, 0.0)
        confidence = float(cfg["base_confidence"]) + min(excess * float(cfg["excess_step"]),
                                                         float(cfg["excess_cap"]))
        if signal == "BUY" and rsi < float(cfg["rsi_confirm_buy"]):
            confidence += float(cfg["rsi_step"])
        elif signal == "SELL" and rsi > float(cfg["rsi_confirm_sell"]):
            confidence += float(cfg["rsi_step"])
        if signal == "BUY" and momentum < -float(cfg["momentum_confirm"]):
            confidence += float(cfg["momentum_step"])
        elif signal == "SELL" and momentum > float(cfg["momentum_confirm"]):
            confidence += float(cfg["momentum_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return no_trade("RANGING", "CONFIDENCE_BELOW_MINIMUM")

        regime = "RANGING"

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
        score = min(abs(spread_atr) / (z_entry * float(cfg["score_scale"])), 1.0)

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
            ts=bar_ts,
        )
        result.validate()
        logger.info(
            "S4 EMA-spread fade: %s %s spread_atr=%.2f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, spread_atr, confidence, sl_inr,
        )
        return result

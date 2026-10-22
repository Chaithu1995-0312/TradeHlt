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

Confidence scaling:
  base = 0.55
  + 0.10 per full ATR unit beyond z_entry (capped at +0.20)
  + 0.05 if rsi_14 confirms direction (< 45 BUY | > 55 SELL)
  + 0.05 if momentum_score confirms direction

Config section: strategy_engine.s04_stat_arb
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


_S04StatArb_KEYS = ("spread_atr_entry", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "base_confidence", "excess_step", "excess_cap", "rsi_confirm_buy", "rsi_confirm_sell", "rsi_step", "momentum_confirm", "momentum_step", "score_scale")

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
    Strategy S4: EMA-Spread Statistical Arbitrage.

    Measures how far the fast EMA has deviated from the slow EMA, normalised
    by ATR. Extreme deviations revert — trade the reversion.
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

        ema_fast = self._x(features, "ema_fast")
        ema_slow = self._x(features, "ema_slow")
        atr = self._x(features, "atr")
        close = float(candle["close"])
        atr_px = self._atr_price(features, close)   # price-unit ATR for SL; z-score keeps relative `atr`

        if close <= 0.0 or atr <= 0.0 or ema_fast <= 0.0 or ema_slow <= 0.0:
            return self._no_trade("UNKNOWN")

        ema_spread = ema_fast - ema_slow
        # One keyword, one meaning (D-1): the spread is in PRICE units, so it is divided by the
        # price-unit ATR (FM-074 atr*close). Dividing a price by the close-relative `atr` gave
        # |z| in the thousands, so every bar cleared z_entry.
        z_score = ema_spread / atr_px            # ema_spread_atr
        prev, prev_ts = self.__dict__.get("_prev_spread"), self.__dict__.get("_prev_ts")
        ts = candle.get("timestamp")
        self._prev_spread, self._prev_ts = z_score, ts
        contiguous = prev is not None and self._contiguous(prev_ts, ts)   # a missing time is not contiguous

        if abs(z_score) < z_entry or not contiguous:
            return self._no_trade("RANGING")

        rsi = self._x(features, "rsi_14")
        momentum = self._x(features, "momentum_score")

        signal: Optional[str] = None

        # Spread overextended upward → expect reversion → SELL
        if z_score > z_entry and z_score < prev:
            signal = "SELL"

        # Spread overextended downward and contracting toward zero → BUY
        elif z_score < -z_entry and z_score > prev:
            signal = "BUY"

        if signal is None:
            return self._no_trade("RANGING")

        # Confidence
        excess = max(abs(z_score) - z_entry, 0.0)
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
            return self._no_trade("RANGING")

        regime = "RANGING"

        if signal == "BUY":
            sl = close - atr_px * sl_mult
            tp = close + (close - sl) * tp_rr
        else:
            sl = close + atr_px * sl_mult
            tp = close - (sl - close) * tp_rr

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips)
        if lot <= 0.0:
            return self._no_trade(regime)

        sl_inr = self._calc_sl_inr(close, sl, lot)
        tp_inr = self._calc_tp_inr(close, tp, lot)
        score = min(abs(z_score) / (z_entry * float(cfg["score_scale"])), 1.0)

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
            "S4 StatArb signal: %s %s z=%.2f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, z_score, confidence, sl_inr,
        )
        return result

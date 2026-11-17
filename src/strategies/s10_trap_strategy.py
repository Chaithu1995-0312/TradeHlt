"""
s10_trap_strategy.py
================================================================================
S10 — Trap Strategy  (CORE FOCUS)

Detects liquidity traps: price sweeps a key stop-loss level (swing high or low),
then reverses sharply — trapping breakout traders.

Pattern taxonomy:
  TRAP     — classic false-breakout reversal after sweep
  LIQ_SWEEP — liquidity grab with immediate strong reversal body

Detection logic:
  Bull Trap (SELL signal):
    1. liquidity_sweep > 0  (upper sweep: price traded above a swing high and closed back below it)
    2. Close < swing_high  (reversal — price returned inside range)
    3. body_ratio >= reversal_body_ratio  (strong reversal candle)
    4. candles_since_sweep <= max_candles_since_sweep  (fresh signal)

  Bear Trap (BUY signal):
    1. liquidity_sweep < 0  (lower sweep: price traded below a swing low and closed back above it)
    2. Close > swing_low  (reversal — price returned inside range)
    3. body_ratio >= reversal_body_ratio
    4. candles_since_sweep <= max_candles_since_sweep

  Schema v11.0 (2026-11-17): the side of the trap is read from the sweep direction
  (`liquidity_sweep`, MKT-E01), which is what "price swept above the swing high" means. Before,
  it was read from `higher_high` / `lower_low`, which then meant "this bar traded beyond the
  last swing" (FM-055 / FM-056). Those slots now mean a higher swing high / lower swing low in
  the swing sequence (FM-304 / FM-305), which is a different thing and not this strategy's rule.

Confidence scoring:
  base = 0.55
  + 0.15 if liquidity_sweep=True
  + 0.10 if disp_strength > trap_min_disp_strength
  + 0.10 if double_sweep=True
  + 0.10 if volume_ratio > 1.5

Config section: strategy_engine.s10_trap in production JSON.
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


_S10TrapStrategy_KEYS = ("trap_min_disp_strength", "reversal_body_ratio", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "max_candles_since_sweep", "base_confidence", "liquidity_sweep_step", "disp_step", "double_sweep_step", "volume_ratio_min", "volume_step")

def _load_s10_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s10_trap" not in se:
        raise ConfigKeyMissingError(
            ["s10_trap"], section="strategy_engine", consumer="S10TrapStrategy",
        )
    return require_all(
        se["s10_trap"], _S10TrapStrategy_KEYS,
        section_name="strategy_engine.s10_trap", consumer="S10TrapStrategy",
    )


class S10TrapStrategy(BaseStrategy):
    """
    Strategy S10: Liquidity Trap / Stop Hunt Reversal.

    Identifies bull traps and bear traps by detecting sweep + reversal patterns
    on the current candle against key swing levels from the feature set.
    """

    _cfg_s10: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s10 = require_all(
                config, _S10TrapStrategy_KEYS,
                section_name="strategy_engine.s10_trap", consumer="S10TrapStrategy",
            )
        else:
            if not S10TrapStrategy._cfg_s10:
                S10TrapStrategy._cfg_s10 = _load_s10_cfg()
            self._cfg_s10 = S10TrapStrategy._cfg_s10

    @property
    def strategy_id(self) -> str:
        return "S10"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s10
        min_disp: float = float(cfg["trap_min_disp_strength"])
        rev_body: float = float(cfg["reversal_body_ratio"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])
        max_age: int = int(cfg["max_candles_since_sweep"])

        sweep = bool(self._x(features, "sweep_detected"))
        if not sweep:
            return self._no_trade("UNKNOWN")

        # Sweep direction (MKT-E01): +1 = an upper level was swept, -1 = a lower level.
        sweep_side = self._x(features, "liquidity_sweep")
        swept_high = sweep_side > 0
        swept_low = sweep_side < 0
        liquidity_sweep = bool(sweep_side)
        double_sweep = bool(self._x(features, "double_sweep"))
        body_ratio = self._x(features, "body_ratio")
        disp_strength = self._x(features, "disp_strength")
        candles_since = int(self._x(features, "candles_since_sweep"))
        volume_ratio = self._x(features, "volume_ratio")

        # swing PRICES (FM-066/067); `swing_high` / `swing_low` are the 0/1 pivot flags.
        if "last_swing_high_price" not in features or "last_swing_low_price" not in features:
            return self._no_trade("UNKNOWN")       # no confirmed swing yet: context missing
        swing_high = float(features["last_swing_high_price"])
        swing_low = float(features["last_swing_low_price"])
        close = float(candle["close"])
        atr = self._atr_price(features, close)

        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")

        # Stale sweep guard
        if candles_since > max_age:
            return self._no_trade("UNKNOWN")

        # Reversal candle strength guard
        if body_ratio < rev_body:
            return self._no_trade("UNKNOWN")

        signal: Optional[str] = None
        intent: str = "TRAP"

        # Bull trap: swept high but closed back below it → SELL
        if swept_high and swing_high > 0.0 and close < swing_high:
            signal = "SELL"

        # Bear trap: swept low but closed back above it → BUY
        elif swept_low and swing_low > 0.0 and close > swing_low:
            signal = "BUY"

        if signal is None:
            return self._no_trade("UNKNOWN")

        # Confidence build-up
        confidence = float(cfg["base_confidence"])
        if liquidity_sweep:
            confidence += float(cfg["liquidity_sweep_step"])
        if disp_strength > min_disp:
            confidence += float(cfg["disp_step"])
        if double_sweep:
            confidence += float(cfg["double_sweep_step"])
        if volume_ratio > float(cfg["volume_ratio_min"]):
            confidence += float(cfg["volume_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return self._no_trade("VOLATILE")

        # Classify as LIQ_SWEEP when both liquidity_sweep + double_sweep present
        if liquidity_sweep and double_sweep:
            intent = "LIQ_SWEEP"

        # Geometry — SL placed beyond the sweep spike; TP at RR multiple
        if signal == "BUY":
            sl = close - atr * sl_mult
            tp = close + (close - sl) * tp_rr
            regime = "VOLATILE"
        else:
            sl = close + atr * sl_mult
            tp = close - (sl - close) * tp_rr
            regime = "VOLATILE"

        sl_pips = self._sl_pips(close, sl)
        lot = self._get_lot_size(sl_pips, close)
        if lot <= 0.0:
            return self._no_trade(regime)

        sl_inr = self._calc_sl_inr(close, sl, lot)
        tp_inr = self._calc_tp_inr(close, tp, lot)
        score = min(disp_strength, 1.0) if disp_strength > 0 else body_ratio

        result = StrategyResult(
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
            # S10 trap detection uses CRT structure — builder uses CRT-enriched evidence.
            capabilities=frozenset({"transition_path"}),
        )
        result.validate()
        logger.info(
            "S10 TRAP signal: %s %s intent=%s conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, intent, confidence, sl_inr,
        )
        return result

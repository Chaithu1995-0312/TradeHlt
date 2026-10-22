"""
s05_grid.py
================================================================================
S5 — Grid Strategy

Divides the current swing range (swing_low → swing_high) into N equal price
levels. When the current close is within proximity_atr_mult * ATR of a grid
level, a trade is signalled:

  BUY  — price at or near a grid support level (lower half of grid)
  SELL — price at or near a grid resistance level (upper half of grid)

Guards:
  - Swing range must be >= min_range_atr * ATR (avoid degenerate ranges)
  - Grid levels that are too close to each other (range < 2 * ATR) are skipped
  - Trending regimes are filtered: volatility_regime != "TRENDING" preferred

Confidence:
  base = 0.50
  + 0.10 if zone_strength > 0.6 at the grid level
  + 0.10 if volume_ratio < 0.9 (low volume → exhaustion near level)
  + 0.10 if rejection_wick confirms direction

Config section: strategy_engine.s05_grid
================================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Tuple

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


_S05Grid_KEYS = ("n_levels", "proximity_atr_mult", "sl_atr_mult", "tp_rr_ratio", "min_confidence", "min_range_atr", "block_volatility_regime", "min_grid_step_atr", "base_confidence", "zone_proximity_threshold", "zone_step", "low_volume_ratio", "low_volume_step", "rejection_step")

def _load_s5_cfg() -> dict:
    se = get_prod_section("strategy_engine")
    if "s05_grid" not in se:
        raise ConfigKeyMissingError(
            ["s05_grid"], section="strategy_engine", consumer="S05Grid",
        )
    return require_all(
        se["s05_grid"], _S05Grid_KEYS,
        section_name="strategy_engine.s05_grid", consumer="S05Grid",
    )


class S05Grid(BaseStrategy):
    """
    Strategy S5: ATR-Grid Mean-Reversion.

    Constructs N grid levels from the current swing range and fires when price
    touches a level with volume/zone confirmation.
    """

    _cfg_s5: dict = {}

    def __init__(
        self,
        pair: str,
        timeframe: str,
        config: Optional[dict] = None,
    ) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg_s5 = require_all(
                config, _S05Grid_KEYS,
                section_name="strategy_engine.s05_grid", consumer="S05Grid",
            )
        else:
            if not S05Grid._cfg_s5:
                S05Grid._cfg_s5 = _load_s5_cfg()
            self._cfg_s5 = S05Grid._cfg_s5

    @property
    def strategy_id(self) -> str:
        return "S5"

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg_s5
        n_levels: int = int(cfg["n_levels"])
        prox_mult: float = float(cfg["proximity_atr_mult"])
        sl_mult: float = float(cfg["sl_atr_mult"])
        tp_rr: float = float(cfg["tp_rr_ratio"])
        min_conf: float = float(cfg["min_confidence"])
        min_range_atr: float = float(cfg["min_range_atr"])

        # swing PRICES (FM-066/067); `swing_high` / `swing_low` are the 0/1 pivot flags.
        if "last_swing_high_price" not in features or "last_swing_low_price" not in features:
            return self._no_trade("UNKNOWN")       # no confirmed swing yet: context missing
        swing_high = float(features["last_swing_high_price"])
        swing_low = float(features["last_swing_low_price"])
        close = float(candle["close"])
        atr = self._atr_price(features, close)

        if close <= 0.0 or atr <= 0.0 or swing_high <= swing_low:
            return self._no_trade("UNKNOWN")

        swing_range = swing_high - swing_low
        if swing_range < atr * min_range_atr:
            return self._no_trade("RANGING")

        grid_step = swing_range / n_levels
        # Avoid a degenerate grid where levels are closer than 2 ATR
        if grid_step < atr * float(cfg["min_grid_step_atr"]):
            return self._no_trade("RANGING")

        # Find closest grid level
        level, signal = self._nearest_grid_level(
            close, swing_low, grid_step, n_levels, atr * prox_mult
        )
        if signal is None or level is None:
            return self._no_trade("RANGING")

        # Confirmation features
        from features.strategy_context import rejection_support, zone_proximity   # FM-143 / FM-145
        from strategies.base_strategy import load_context_cfg                      # type: ignore
        zone_prox = zone_proximity(features, signal, level, atr,
                                   float(load_context_cfg()["zone_proximity_radius_atr"]))
        if zone_prox is None:                       # zone context not supplied -> no trade
            return self._no_trade("UNKNOWN")
        volume_ratio = self._x(features, "volume_ratio")
        rejection_wick = rejection_support(features, signal)
        volatility_regime = int(self._x(features, "volatility_regime"))   # FM-050 tercile 0/1/2

        # Avoid strong trending moves — grid works in ranging markets
        if volatility_regime >= int(cfg["block_volatility_regime"]):
            return self._no_trade("RANGING")

        confidence = float(cfg["base_confidence"])
        if zone_prox > float(cfg["zone_proximity_threshold"]):
            confidence += float(cfg["zone_step"])
        if volume_ratio < float(cfg["low_volume_ratio"]):
            confidence += float(cfg["low_volume_step"])
        if rejection_wick:
            confidence += float(cfg["rejection_step"])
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
        score = confidence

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
        )
        result.validate()
        logger.info(
            "S5 Grid signal: %s %s level=%.5f conf=%.2f sl_inr=INR%.0f",
            signal, self.pair, level, confidence, sl_inr,
        )
        return result

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _nearest_grid_level(
        self,
        close: float,
        swing_low: float,
        grid_step: float,
        n_levels: int,
        proximity: float,
    ) -> Tuple[Optional[float], Optional[str]]:
        """
        Find the grid level closest to close within proximity distance.
        Returns (level_price, signal) or (None, None).
        Levels in the lower half → BUY; upper half → SELL.
        """
        best_dist = float("inf")
        best_level: Optional[float] = None
        best_idx: int = -1

        for i in range(n_levels + 1):
            level = swing_low + i * grid_step
            dist = abs(close - level)
            if dist < best_dist:
                best_dist = dist
                best_level = level
                best_idx = i

        if best_dist > proximity:
            return None, None

        midpoint = n_levels / 2.0
        signal = "BUY" if best_idx <= midpoint else "SELL"
        return best_level, signal

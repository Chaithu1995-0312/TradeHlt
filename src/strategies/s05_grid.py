"""
s05_grid.py
================================================================================
S5 — Grid Strategy

Divides supplied swing-price bounds into N equal intervals, giving N+1 candidate
prices including both endpoints. When close is within configured price-ATR
proximity of the nearest candidate, a signal may pass the guards below:

  BUY  — selected index <= N/2 (including an exact central index)
  SELL — selected index > N/2
Exactly equal distance ties retain the earlier, lower-price candidate.

Guards:
  - Swing range must be >= min_range_atr * ATR (avoid degenerate ranges)
  - Grid step must be >= min_grid_step_atr * price ATR
  - Required zone context must be supplied; no eligible zones can still pass
  - ATR-volatility tercile >= block_volatility_regime rejects; this is not trend

Confidence is configured base plus optional bonuses for directional FM-145
proximity at the grid candidate, low relative volume and FM-143 rejection support.
Score equals confidence; neither is established as a calibrated win probability.
Entry is close, with configured ATR stop and fixed-R target, not next-grid TP.
This strategy suggests one signal; it does not manage an order ladder or positions.

Config section: strategy_engine.s05_grid
================================================================================
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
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

    Constructs N+1 prices from N intervals and evaluates proximity at candle close.
    Zone/rejection/volume observations support confidence rather than proving a
    temporal reversal. Sustained conditions may emit on later bars.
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

        # swing PRICES (FM-066/067); `swing_high` / `swing_low` are the 0/1 pivot flags.
        if "last_swing_high_price" not in features or "last_swing_low_price" not in features:
            return no_trade("UNKNOWN", "MISSING_SWING_CONTEXT")
        swing_high = float(features["last_swing_high_price"])
        swing_low = float(features["last_swing_low_price"])
        close = float(candle["close"])
        atr = self._atr_price(features, close)

        if close <= 0.0 or atr <= 0.0 or swing_high <= swing_low:
            return no_trade("UNKNOWN", "INVALID_PRICE_ATR_OR_RANGE")

        swing_range = swing_high - swing_low
        if swing_range < atr * min_range_atr:
            return no_trade("RANGING", "RANGE_BELOW_MINIMUM")

        grid_step = swing_range / n_levels
        # Minimum grid spacing is strategy configuration, in price ATR units.
        if grid_step < atr * float(cfg["min_grid_step_atr"]):
            return no_trade("RANGING", "GRID_STEP_BELOW_MINIMUM")

        # Find closest grid level
        level, signal = self._nearest_grid_level(
            close, swing_low, grid_step, n_levels, atr * prox_mult
        )
        if signal is None or level is None:
            return no_trade("RANGING", "NO_NEARBY_GRID_LEVEL")

        # Directional supporting evidence; proximity is not an entry veto when zero.
        from features.strategy_context import rejection_support, zone_proximity   # FM-143 / FM-145
        from strategies.base_strategy import load_context_cfg                      # type: ignore
        zone_prox = zone_proximity(features, signal, level, atr,
                                   float(load_context_cfg()["zone_proximity_radius_atr"]))
        if zone_prox is None:                       # zone context not supplied -> no trade
            return no_trade("UNKNOWN", "MISSING_ZONE_CONTEXT")
        volume_ratio = self._x(features, "volume_ratio")
        rejection_wick = rejection_support(features, signal)
        volatility_regime = int(self._x(features, "volatility_regime"))   # FM-050 tercile 0/1/2

        # Volatility-category veto, not a trend-direction or strength test.
        if volatility_regime >= int(cfg["block_volatility_regime"]):
            return no_trade("RANGING", "VOLATILITY_BLOCKED")

        confidence = float(cfg["base_confidence"])
        if zone_prox > float(cfg["zone_proximity_threshold"]):
            confidence += float(cfg["zone_step"])
        if volume_ratio < float(cfg["low_volume_ratio"]):
            confidence += float(cfg["low_volume_step"])
        if rejection_wick:
            confidence += float(cfg["rejection_step"])
        confidence = min(confidence, 1.0)

        if confidence < min_conf:
            return no_trade("RANGING", "CONFIDENCE_BELOW_MINIMUM")

        regime = "RANGING"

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
            ts=bar_ts,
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
        N intervals give N+1 prices. Equal-distance ties prefer the lower index.
        Index <= N/2 is BUY (including the exact central index); otherwise SELL.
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

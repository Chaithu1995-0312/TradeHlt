"""
s15_structure_momentum.py
================================================================================
S15 -- Structure and Momentum Sequence

Trades a confirmed swing sequence when MACD and the EMA spread agree.

  BUY  <=> higher_low = 1 and sideways = 0 and macd_line > macd_signal and macd_hist_raw > 0 and ema_spread > 0
  SELL <=> lower_high = 1 and sideways = 0 and macd_line < macd_signal and macd_hist_raw < 0 and ema_spread < 0
  volume > 0 is required (tick volume present); confidence = base_confidence + spike_step * volume_spike
  2026-10-21 update (FM-071/072/073 magnitude bands, MagnitudeStateEncoder, ontology band edges):
    body_commitment(body_ratio) >= min_body_band           (single bar)
    momentum_magnitude(|momentum_score| percentile over the last band_window bars) >= min_momentum_band
    atr_magnitude(atr percentile over the last band_window bars) >= min_atr_band   (no dead market)
  A band that cannot be evaluated yet (history shorter than band_window) is NO_TRADE.

Slots read (schema 9): higher_low, lower_high, sideways, macd_line, macd_signal, macd_hist_raw, ema_spread, volume, volume_spike
Config section: strategy_engine.s15_structure_momentum in production JSON (strict, no defaults).
Registered 2026-10-21 (user: strategies that consume the schema slots no strategy read).
No authority: the strategy consensus weight is 0.0 (Authority Ladder, CLAUDE.md 6.5).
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

from strategies.base_strategy import BaseStrategy, load_strategy_cfg   # type: ignore
from strategies.strategy_result import StrategyResult                   # type: ignore
from utils.logging_config import get_flow_logger                        # type: ignore

logger = get_flow_logger("STRATEGY_ENGINE")

_KEYS = ("base_confidence", "spike_step", "sl_atr_mult", "tp_rr_ratio", "min_confidence",
         "band_window", "min_body_band", "min_momentum_band", "min_atr_band")


class S15StructureMomentum(BaseStrategy):
    _cfg: dict = {}

    def __init__(self, pair: str, timeframe: str, config: Optional[dict] = None) -> None:
        super().__init__(pair, timeframe, config)
        if config is not None:
            self._cfg = load_strategy_cfg("s15_structure_momentum", _KEYS, "S15StructureMomentum", config)
        else:
            if not S15StructureMomentum._cfg:
                S15StructureMomentum._cfg = load_strategy_cfg("s15_structure_momentum", _KEYS, "S15StructureMomentum")
            self._cfg = S15StructureMomentum._cfg

    @property
    def strategy_id(self) -> str:
        return "S15"

    def _history(self) -> dict:
        h = self.__dict__.get("_hist")
        if h is None:
            from collections import deque
            n = int(self._cfg["band_window"])
            h = self.__dict__["_hist"] = {"atr": deque(maxlen=n), "momentum_score": deque(maxlen=n)}
        return h

    def compute(self, features: dict, candle: dict) -> StrategyResult:
        cfg = self._cfg
        close = float(candle["close"])
        atr = self._atr_price(features, close)
        if close <= 0.0 or atr <= 0.0:
            return self._no_trade("UNKNOWN")
        f = lambda k: self._x(features, k)   # noqa: E731  (strict: a missing schema slot raises)
        hist = self._history()
        hist["atr"].append(f("atr"))
        hist["momentum_score"].append(f("momentum_score"))
        if len(hist["atr"]) < int(cfg["band_window"]):
            return self._no_trade("RANGING")
        bands = (
            self._magnitude_code("body_commitment", f("body_ratio")),
            self._magnitude_code("momentum_magnitude", f("momentum_score"), list(hist["momentum_score"])),
            self._magnitude_code("atr_magnitude", f("atr"), list(hist["atr"])),
        )
        mins = (int(cfg["min_body_band"]), int(cfg["min_momentum_band"]), int(cfg["min_atr_band"]))
        if any(b is None or b < m for b, m in zip(bands, mins)):
            return self._no_trade("RANGING")
        if f("sideways") > 0.0 or f("volume") <= 0.0:
            return self._no_trade("RANGING")
        buy = (f("higher_low") > 0.0 and f("macd_line") > f("macd_signal")
               and f("macd_hist_raw") > 0.0 and f("ema_spread") > 0.0)
        sell = (f("lower_high") > 0.0 and f("macd_line") < f("macd_signal")
                and f("macd_hist_raw") < 0.0 and f("ema_spread") < 0.0)
        if buy == sell:
            return self._no_trade("RANGING")
        confidence = min(float(cfg["base_confidence"]) + float(cfg["spike_step"]) * f("volume_spike"), 1.0)
        if confidence < float(cfg["min_confidence"]):
            return self._no_trade("RANGING")
        return self._finalize(
            signal="BUY" if buy else "SELL", intent="BREAKOUT", regime="TRENDING",
            confidence=confidence, score=confidence, close=close, atr=atr,
            sl_mult=float(cfg["sl_atr_mult"]), tp_rr=float(cfg["tp_rr_ratio"]),
        )

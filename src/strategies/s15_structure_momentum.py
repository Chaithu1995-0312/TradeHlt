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
    momentum_magnitude(|momentum_score| percentile over the last band window) >= min_momentum_band
    atr_magnitude(atr percentile over the last band window) >= min_atr_band   (no dead market)
  A band that cannot be evaluated yet (history shorter than the band window) is NO_TRADE.
  2026-10-28: the band window is a DURATION, not a bar count (user: "not 200 bars hardcoded, based
  on span"): bars = band_window_minutes / BAR_MINUTES[timeframe], e.g. one week (10080) = 672 M15,
  168 H1, 42 H4, 7 D1 bars. A timeframe with no fixed bar size (W1) or a duration that is not a
  whole number of bars raises.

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
         "band_window_minutes", "min_body_band", "min_momentum_band", "min_atr_band")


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

    def _band_bars(self) -> int:
        """Band window in bars of this strategy's timeframe: band_window_minutes / bar minutes."""
        n = self.__dict__.get("_band_n")
        if n is None:
            from features.calendar_periods import BAR_MINUTES            # type: ignore
            minutes = BAR_MINUTES.get(self.timeframe)
            if minutes is None:
                raise ValueError(f"S15: timeframe {self.timeframe!r} has no fixed bar size; "
                                 "band_window_minutes cannot be converted to bars")
            total = int(self._cfg["band_window_minutes"])
            n, rem = divmod(total, minutes)
            if rem or n < 1:
                raise ValueError(f"S15: band_window_minutes={total} is not a whole number (>= 1) "
                                 f"of {self.timeframe} bars ({minutes} min)")
            self.__dict__["_band_n"] = n
        return n

    def _history(self) -> dict:
        h = self.__dict__.get("_hist")
        if h is None:
            from collections import deque
            n = self._band_bars()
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
        # SB-03: the percentile bands need band-window CONSECUTIVE TRADING bars. When this bar is not
        # the next trading bar after the last recorded one (a missing bar, a bar skipped by a guard
        # above, or no time -> contiguity unprovable) the earlier observations are not a valid
        # window: restart it. Declared market closures (daily break, weekend) are NOT gaps: exact-
        # one-bar would reset the band window at every daily break (longest run 92 bars on XAUUSD
        # M15, measured 2026-10-28) and make S15 permanently inert.
        ts = candle.get("timestamp")
        if "ts" in hist and not self._contiguous(hist["ts"], ts, across_closures=True):
            hist["atr"].clear()
            hist["momentum_score"].clear()
        hist["ts"] = ts
        hist["atr"].append(f("atr_relative"))
        hist["momentum_score"].append(f("momentum_score"))
        if len(hist["atr"]) < self._band_bars():
            return self._no_trade("RANGING")
        bands = (
            self._magnitude_code("body_commitment", f("body_ratio")),
            self._magnitude_code("momentum_magnitude", f("momentum_score"), list(hist["momentum_score"]),
                                 as_of_index=len(hist["momentum_score"]) - 1, window=self._band_bars()),
            self._magnitude_code("atr_magnitude", f("atr_relative"), list(hist["atr"]),
                                 as_of_index=len(hist["atr"]) - 1, window=self._band_bars()),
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

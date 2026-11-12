"""thesis_entry.py — a CRT thesis entered at the close of its displacement bar.

Why: the engine's own entry is the retest bar (TRS-04 ``resting_order``), which on XAUUSD M15
happens about once a month, too rarely to measure. A thesis exists from its MKT-E04 displacement
(TRS-01), so this replays that bar as the entry (TRS-04 ``displacement_close``, research only).

Nothing is derived here. Every number comes from the engine at the close of the event bar:
    direction = EngineState.direction               (MKT-E01 implied bias, confirmed by MKT-E04)
    E         = close of the displacement bar
    SL        = ExecutionEngine.stop_price(state)    (TRS-05, the run's backtest.sl_anchor)
    TP2       = ExecutionEngine.target2_price(...)   (TRS-06, the run's setup.target_policy)
all captured by ``event_link.capture_transitions`` during a real backtest of the same bars.

``ThesisReplay`` has the one method ``research.strategy_execution.execute_frame`` calls on a
strategy, so sizing, the account gate, the minimum net target, costs, carry, the TP2-only walk
and the controls are the account route's own. Research only; no economic claim.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

import pandas as pd

from research.state_entry.event_link import STOP_OK

ENTRY_STATE = "DISPLACEMENT"


def naive_utc(value) -> pd.Timestamp:
    """One timestamp basis for engine events and route rows: UTC, timezone dropped."""
    t = pd.Timestamp(value)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


@dataclass(frozen=True)
class ReplaySignal:
    """The fields ``execute_frame`` reads from a strategy result."""
    signal: Optional[str]
    reason: Optional[str]
    entry: float = float("nan")
    sl: float = float("nan")
    tp: float = float("nan")


class ThesisReplay:
    """Engine ``ENTRY_STATE`` events, replayed bar by bar as strategy signals."""

    def __init__(self, events: Sequence, *, state: str = ENTRY_STATE):
        self.state = state
        self.by_bar: dict = {}
        self.duplicates = 0
        for ev in events:
            if ev.state != state:
                continue
            key = naive_utc(ev.timestamp)
            if key in self.by_bar:      # two transitions into the state on one bar: keep the first
                self.duplicates += 1
                continue
            self.by_bar[key] = ev

    def compute(self, features: dict, candle: dict) -> ReplaySignal:
        ev = self.by_bar.get(naive_utc(candle["timestamp"]))
        if ev is None:
            return ReplaySignal(None, "NO_THESIS_EVENT")
        if abs(float(ev.close) - float(candle["close"])) > 1e-9:
            raise ValueError(f"thesis event at {ev.timestamp} closed at {ev.close}, route bar at {candle['close']}")
        if ev.stop_status != STOP_OK or ev.stop is None:
            return ReplaySignal(None, f"ENGINE_STOP:{ev.stop_status}")
        if ev.tp2 is None:
            return ReplaySignal(None, f"ENGINE_TARGET:{ev.tp2_status or 'UNAVAILABLE'}")
        return ReplaySignal("BUY" if ev.direction == "long" else "SELL", None,
                            float(ev.close), float(ev.stop), float(ev.tp2))

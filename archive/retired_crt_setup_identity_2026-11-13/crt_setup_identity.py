"""crt_setup_identity.py -- the identity one CRT setup carries from its sweep to its trade.

A setup's structural memory already lives in ONE ``SetupContext``. What was missing is the
*identity and evidence* a trade can be traced back through: which sweep founded it, which
displacement close fixed its geometry, which ATR priced its stop. ``reset_to_range`` moves the
displacement into shadow memory while the trade may still be open, so the evidence is captured
HERE at build time (the ``displacement_origin`` pattern), never re-read from engine state later.

Observation only: nothing here feeds a decision, a stop, a target or a size. It is derived from
the same fields ``build_trade`` already reads, so entry, SL, TP1 and TP2 are unchanged
(parity), and the stop/target equations are re-derivable from these fields alone
(``reprice``), which is what the per-trade parity check compares against the booked trade.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Optional

from config_layer.state_identity import Direction

SETUP_IDENTITY_SCHEMA = "crt_setup_identity.v1"


def _ts(candle: Any) -> Optional[str]:
    ts = getattr(candle, "timestamp", None)
    return ts.isoformat() if ts is not None else None


@dataclass(frozen=True)
class SetupIdentity:
    setup_id: str                       # deterministic: direction + sweep candle (timestamp, index)
    direction: int                      # +1 LONG / -1 SHORT (the d of the equation)
    sweep_candle_ts: Optional[str]
    sweep_candle_index: int
    swept_level: float                  # SweepEvent.price: the level that was taken
    sweep_wick: float                   # s: the sweep candle's wick extreme (low for LONG, high for SHORT)
    displacement_ts: Optional[str]
    displacement_close: float           # D
    displacement_open: float
    range_h_ref: float
    range_l_ref: float
    retest_ts: Optional[str]
    retest_edge: Optional[float]        # e: l_r for LONG, h_r for SHORT
    atr_abs: float                      # absolute ATR the stop was priced with (price units)
    sl_anchor: str
    sl_atr_buffer: float
    schema: str = SETUP_IDENTITY_SCHEMA

    def to_dict(self) -> dict:
        return asdict(self)

    def reprice(self, entry: float, tp1_multiple: float, tp2_multiple: float) -> dict:
        """Re-derive SL / risk / TP1 / TP2 from identity fields alone (the equation of record).

        ``sweep_extreme`` anchor: SL = s - d*buffer*ATR. ``displacement`` anchor: the stop sits
        beyond the displacement candle extreme, which is not carried as a separate field, so only
        the sweep_extreme arm is re-derivable here and the other returns None for every price.
        """
        d = self.direction
        if self.sl_anchor != "sweep_extreme":
            return {"sl": None, "risk": None, "tp1": None, "tp2": None}
        sl = self.sweep_wick - d * self.sl_atr_buffer * self.atr_abs
        risk = d * (entry - sl)
        if not math.isfinite(risk) or risk <= 0:
            return {"sl": sl, "risk": risk, "tp1": None, "tp2": None}
        return {"sl": sl, "risk": risk,
                "tp1": entry + d * tp1_multiple * risk,
                "tp2": entry + d * tp2_multiple * risk}


def capture_setup_identity(*, direction: Direction, sweep_event: Any, displacement_candle: Any,
                           active_range: Any, retest_candle: Any, atr_abs: float,
                           sl_anchor: str, sl_atr_buffer: float) -> Optional[SetupIdentity]:
    """Snapshot the identity of the setup being traded. None when a founding part is missing
    (build_trade has already refused such a setup, so this never hides a build)."""
    if (sweep_event is None or displacement_candle is None or active_range is None
            or direction not in (Direction.LONG, Direction.SHORT)):
        return None
    d = 1 if direction == Direction.LONG else -1
    sc = sweep_event.candle
    wick = sc.low if d == 1 else sc.high
    edge = None
    if retest_candle is not None:
        edge = retest_candle.low if d == 1 else retest_candle.high
    ts = _ts(sc)
    return SetupIdentity(
        setup_id=f"{'LONG' if d == 1 else 'SHORT'}@{ts}#{sweep_event.candle_index}",
        direction=d,
        sweep_candle_ts=ts,
        sweep_candle_index=int(sweep_event.candle_index),
        swept_level=float(sweep_event.price),
        sweep_wick=float(wick),
        displacement_ts=_ts(displacement_candle),
        displacement_close=float(displacement_candle.close),
        displacement_open=float(displacement_candle.open),
        range_h_ref=float(active_range.h_ref),
        range_l_ref=float(active_range.l_ref),
        retest_ts=_ts(retest_candle) if retest_candle is not None else None,
        retest_edge=float(edge) if edge is not None else None,
        atr_abs=float(atr_abs),
        sl_anchor=sl_anchor,
        sl_atr_buffer=float(sl_atr_buffer),
    )

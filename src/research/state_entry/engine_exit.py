"""engine_exit: a hypothetical entry priced with the engine's own stop and position service.

``research.state_entry.walk`` prices entries with a TP1 partial, a trail and no structural kill (and
anchors most stops on the displacement candle). This module is the other object: the trade the engine
would manage.

    stop    ``sl_anchor`` of the engine that is passed in. ``sweep_extreme``: sweep candle low (long) or
            high (short) -/+ ``sl_atr_buffer`` x ATR. ``displacement``: the same on the displacement candle.
            An EXECUTION_AT_APPROVAL unit keeps the stop the engine recorded.
    target  entry +/- ``tp2_atr_multiplier`` x |entry - stop| (``target_policy`` fixed_r only).
    exit    ``execution.primitives.crt_exit_walk`` (via ``multi_tp_walk(crt_policy=...)``): the engine's
            own ``advance_position``. No bar loop is written here.
    gap     the canonical ledger fills a stop whose bar OPENS beyond it at that open (``gapped`` flags it).

A unit with no displacement candle cannot have the structural kill (the engine's own check is quiet on a
missing origin), so it is walked on a copy of the engine config with the kill off. The template engine is
never changed. Research only: no cost, sizing or account rule is applied here.
"""
from __future__ import annotations

import dataclasses
from copy import copy
from typing import Optional, Sequence

from execution.primitives.crt_exit_walk import CRTExitPolicy
from execution.primitives.multi_tp_walk import multi_tp_walk
from research.state_entry.extract import EXECUTION_AT_APPROVAL, Bar, EntryUnit

ANCHOR_SWEEP = "sweep_extreme"
ANCHOR_DISPLACEMENT = "displacement"
EXIT_STOP = "STOPPED"
_FIRST_CHUNK = 500


def stop_for(unit: EntryUnit, bars: Sequence[Bar], atr_abs: float, sl_atr_buffer: float,
             sl_anchor: str) -> Optional[float]:
    """The stop for ``unit`` under ``sl_anchor``, or None when it cannot be placed on the losing side."""
    if sl_anchor not in (ANCHOR_SWEEP, ANCHOR_DISPLACEMENT):
        raise ValueError(f"engine_exit: unknown sl_anchor {sl_anchor!r}")
    sign = 1.0 if unit.direction == "long" else -1.0
    if unit.entry_kind == EXECUTION_AT_APPROVAL:
        sl = float(unit.engine_levels[0])
    else:
        row = unit.sweep_row if sl_anchor == ANCHOR_SWEEP else unit.displacement_row
        if row is None or not atr_abs > 0:
            return None
        candle = bars[row]
        wick = candle.low if sign > 0 else candle.high
        sl = wick - sign * sl_atr_buffer * atr_abs
    return sl if (unit.entry_price - sl) * sign > 0 else None


def _host(engine, kill_possible: bool):
    if kill_possible or not engine.config.displacement_origin_kill_enabled:
        return engine
    host = copy(engine)
    host.config = dataclasses.replace(engine.config, displacement_origin_kill_enabled=False)
    for name in ("executor", "risk", "sm", "detector"):
        service = copy(getattr(engine, name))
        service.config = host.config
        setattr(host, name, service)
    return host


def walk_engine_exit(engine, candles: Sequence, pos: int, *, direction: str, entry: float, sl: float,
                     entry_atr: float, displacement_origin: Optional[float]) -> dict:
    """Walk one trade entered at the close of ``candles[pos]`` until the engine closes it.

    ``candles`` are engine ``Candle`` objects with ``index`` equal to their position and timezone-aware
    timestamps. A trade still open at the last candle closes at that close (``BACKTEST_END``).
    """
    if engine.executor.target_policy != "fixed_r":
        raise ValueError("engine_exit: only target_policy fixed_r is priced")
    sign = 1.0 if direction == "long" else -1.0
    risk = abs(entry - sl)
    tp1 = entry + sign * risk
    tp2 = entry + sign * float(engine.config.tp2_atr_multiplier) * risk
    host = _host(engine, displacement_origin is not None)
    chunk = _FIRST_CHUNK
    while True:
        future = candles[pos + 1: pos + 1 + chunk]
        at_end = pos + 1 + chunk >= len(candles)
        policy = CRTExitPolicy(host, candles[pos], float(entry_atr), displacement_origin,
                               host.executor.tp1_partial, 0.0, at_end)
        result = multi_tp_walk(entry, direction, sl, tp1, tp2, list(future), entry_index=pos,
                               max_forward=chunk, crt_policy=policy, partial_fraction=0.0)
        if result.outcome is not None:
            break
        if at_end:
            raise ValueError(f"engine_exit: no exit at the end of the feed ({result.status})")
        chunk *= 4

    outcome = result.outcome
    stop_used = result.ledger_initial_sl
    risk_used = abs(entry - stop_used)
    reason, price, gross = outcome.outcome, float(outcome.exit_price), float(outcome.rr_gross)
    bars_held = int(outcome.duration_candles)
    exit_pos = pos + bars_held if bars_held else pos
    # The canonical ledger (`runtime.backtest_v2._resolve_exit`, audit 2026-11-25 m2) fills a stop whose bar
    # opens beyond it at that open; this only records that it happened.
    gapped = reason == EXIT_STOP and (stop_used - price) * sign > 0
    return {"exit_reason": reason, "exit_price": price, "exit_pos": exit_pos, "bars_held": bars_held,
            "gross_r": gross, "sl": stop_used, "tp2": tp2, "risk": risk_used, "gapped": gapped,
            "refloored": stop_used != sl}

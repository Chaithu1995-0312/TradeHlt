"""event_link.py — link every CRT decision event to a TP2-only ``multi_tp_walk`` outcome.

Why: a CRT backtest month can form zero trades (BTCUSDT 2026-09: 133 sweeps -> 0 retests),
so a link made only at TRADE_OPENED has nothing to link. This links each decision the engine
DID make (SWEEP / DISPLACEMENT / EXPANSION / RETEST / EXECUTION) to the trade that would follow
from it. The EXECUTION row is the approval bar the engine actually enters on, so it should
reproduce the recorded TRADE_OPENED walk; the RETEST row is one bar earlier (before confirmation).

Equations (all from the engine; nothing re-derived here):
    d     = +1 LONG / -1 SHORT                      (EngineState.direction)
    E     = close of the event bar                  (candidate entry)
    SL    = ExecutionEngine.stop_price(state)       (the stop build_trade would place on that bar)
    r     = |E - SL|
    TP2   = E + d * tp2_atr_multiplier * r          (CRTConfig.tp2_atr_multiplier, fixed_r)
    walk  = multi_tp_walk(..., partial_fraction=0, trail_fraction=None)   TP2 final, SL-first tie
    eng   = the same call with crt_policy=CRTExitPolicy(engine, ...): the engine's own position
            service (adds STOPPED_STRUCTURAL and TTL exits that the barrier walk cannot see)
At SWEEP the engine has no displacement candle, so ``stop_price`` returns None: those rows are
kept as ``NO_ENGINE_STOP`` and are not walked (no stop formula is invented for them).

Research/diagnostic only: gross R, no cost, no account sizing, no economic claim.
"""
from __future__ import annotations

import contextlib
import math
from dataclasses import asdict, dataclass
from typing import Optional, Sequence

from execution.primitives.multi_tp_walk import multi_tp_walk

LINK_STATES = ("SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION")
# States in which the engine still holds the setup at bar close (a RESET returns to RANGE).
_SETUP_STATES = ("SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION")

STOP_OK = "ENGINE_STOP"
STOP_NONE = "NO_ENGINE_STOP"          # stop_price returned None (e.g. SWEEP: no displacement yet)
STOP_RESET = "RESET_SAME_BAR"         # setup gone by bar close
STOP_NO_DIRECTION = "NO_DIRECTION"


@dataclass(frozen=True)
class EventSnapshot:
    """One engine transition into a LINK_STATES state, read at the close of its bar."""

    timestamp: str
    candle_index: int
    state: str                 # transition target
    end_state: str             # engine state at bar close
    direction: Optional[str]   # "long" | "short" | None
    close: float
    stop: Optional[float]
    atr_abs: Optional[float]
    tp2_multiple: float
    stop_status: str
    displacement_origin: Optional[float] = None   # displacement candle open (structural exit input)
    # The engine's own TP2 for an entry at this bar's close (ExecutionEngine.target2_price under the
    # run's setup.target_policy). None with a reason when the engine refuses it, or when no stop exists.
    tp2: Optional[float] = None
    tp2_status: Optional[str] = None


def _snapshot(engine, candle, target: str) -> EventSnapshot:
    st = engine.state
    end = st.current_state.name
    d = getattr(st.direction, "name", None)
    side = {"LONG": "long", "SHORT": "short"}.get(d)
    stop, status = None, STOP_OK
    if end not in _SETUP_STATES:
        status = STOP_RESET
    elif side is None:
        status = STOP_NO_DIRECTION
    else:
        stop = engine.executor.stop_price(st)
        if stop is None:
            status = STOP_NONE
    disp = st.displacement_candle
    tp2, tp2_status = None, None
    if stop is not None:
        tp2, tp2_status = engine.executor.target2_price(st, float(candle.close), float(stop))
        tp2 = None if tp2 is None else float(tp2)
    return EventSnapshot(
        timestamp=str(candle.timestamp), candle_index=int(candle.index), state=target,
        end_state=end, direction=side, close=float(candle.close),
        stop=None if stop is None else float(stop),
        atr_abs=None if st.atr_abs is None else float(st.atr_abs),
        tp2_multiple=float(engine.config.tp2_atr_multiplier), stop_status=status,
        displacement_origin=None if disp is None else float(disp.open),
        tp2=tp2, tp2_status=tp2_status)


@contextlib.contextmanager
def capture_transitions(sink: list, engines: Optional[list] = None):
    """Record an EventSnapshot for every transition into LINK_STATES while the block runs.
    When ``engines`` is a list, the CRTEngine that produced the events is appended to it once
    (needed for the engine-position walk).

    Wraps ``StateMachine._transition`` (to see which targets a bar reached) and
    ``CRTEngine.process_candle`` (to read the engine's state once the bar is done). Engine
    behaviour is unchanged: the wrappers call the originals and only read state. Restored in
    ``finally``, the same scoping pattern as ``research.bar_pipeline.config_scope``.
    """
    from config_layer import crt_engine_v2 as eng

    orig_transition = eng.StateMachine._transition
    orig_process = eng.CRTEngine.process_candle
    reached: list = []

    def _transition(self, state, target, reason, candle=None, ev_logger=None):
        ok = orig_transition(self, state, target, reason, candle, ev_logger)
        if ok:
            reached.append(target.name)
        return ok

    def _process(self, candle, *args, **kwargs):
        reached.clear()
        result = orig_process(self, candle, *args, **kwargs)
        if engines is not None and not any(e is self for e in engines):
            engines.append(self)
        for name in reached:
            if name in LINK_STATES:
                sink.append(_snapshot(self, candle, name))
        return result

    eng.StateMachine._transition = _transition
    eng.CRTEngine.process_candle = _process
    try:
        yield sink
    finally:
        eng.StateMachine._transition = orig_transition
        eng.CRTEngine.process_candle = orig_process


def walk_levels(entry: float, side: str, stop: float, tp2_multiple: float,
                future: Sequence, *, entry_index: int, max_forward: int) -> dict:
    """TP2-only walk of one candidate trade. Returns status + the kernel outcome fields."""
    r = abs(entry - stop)
    s = 1.0 if side == "long" else -1.0
    if not (math.isfinite(r) and r > 0) or (stop - entry) * s >= 0:
        return {"walk_status": "INVALID_GEOMETRY", "risk": r}
    tp2 = entry + s * tp2_multiple * r
    tp1 = entry + s * r            # not an event when partial_fraction=0 (TP2 final)
    if not future:
        return {"walk_status": "NO_FORWARD_BARS", "risk": r, "tp2": tp2}
    out = multi_tp_walk(entry, side, stop, tp1, tp2, list(future)[:max_forward],
                        entry_index=entry_index, partial_fraction=0.0, trail_fraction=None,
                        max_forward=max_forward)
    o = asdict(out)
    return {"walk_status": "WALKED", "risk": r, "tp2": tp2, "rr_gross": o["rr_gross"],
            "exit_kind": o["exit_kind"], "outcome": o["outcome"],
            "duration_candles": o["duration_candles"], "mfe": o["mfe"], "mae": o["mae"],
            "gapped_stop": o["gapped_stop"]}


def walk_engine(entry: float, side: str, stop: float, tp2_multiple: float, engine,
                candles: Sequence, pos: int, *, entry_atr: float,
                displacement_origin: Optional[float], max_forward: int) -> dict:
    """The same candidate trade walked through the engine's own position service
    (``crt_exit_walk.CRTExitPolicy``). ``candles`` are engine ``Candle`` objects indexed by
    position. Partial follows the engine's ``tp1_partial`` (False = TP2 final)."""
    from execution.primitives.crt_exit_walk import CRTExitPolicy

    r = abs(entry - stop)
    s = 1.0 if side == "long" else -1.0
    future = list(candles[pos + 1:pos + 1 + max_forward])
    try:
        # CRTExitPolicy validates the engine itself; read the partial switch without assuming it.
        tp1_partial = getattr(getattr(engine, "executor", None), "tp1_partial", None)
        policy = CRTExitPolicy(engine, candles[pos], float(entry_atr), displacement_origin,
                               tp1_partial, 0.0, len(future) < max_forward)
        # With crt_policy the kernel requires its canonical defaults (trail_fraction 0.5); the
        # engine's own position service decides exits and, with tp1_partial off, never trails.
        res = multi_tp_walk(entry, side, stop, entry + s * r, entry + s * tp2_multiple * r, future,
                            entry_index=pos, max_forward=max_forward, crt_policy=policy,
                            partial_fraction=0.0)
    except ValueError as exc:
        return {"eng_status": "ENGINE_WALK_REFUSED", "eng_error": str(exc)[:160]}
    o = res.outcome
    if o is None:
        return {"eng_status": res.status}
    return {"eng_status": res.status, "eng_rr": o.rr_gross, "eng_exit": o.exit_kind,
            "eng_bars": o.duration_candles}


def link_events(events: Sequence[EventSnapshot], bars: Sequence, position: dict,
                *, max_forward: int, engine=None, candles: Optional[Sequence] = None) -> list:
    """Walk every snapshot that carries an engine stop. ``bars`` are kernel bars (open/high/
    low/close/index) of the walk corpus; ``position`` maps an event timestamp to its index.
    With ``engine`` + ``candles`` each row is also walked through the engine's position service."""
    rows = []
    for ev in events:
        row = asdict(ev)
        pos = position.get(ev.timestamp)
        if ev.stop_status != STOP_OK:
            row["walk_status"] = ev.stop_status
        elif pos is None:
            row["walk_status"] = "NOT_IN_WALK_CORPUS"
        else:
            row.update(walk_levels(ev.close, ev.direction, ev.stop, ev.tp2_multiple,
                                   bars[pos + 1:], entry_index=pos, max_forward=max_forward))
            if engine is not None and candles is not None and row["walk_status"] == "WALKED":
                row.update(walk_engine(ev.close, ev.direction, ev.stop, ev.tp2_multiple, engine,
                                       candles, pos, entry_atr=ev.atr_abs,
                                       displacement_origin=ev.displacement_origin,
                                       max_forward=max_forward))
        rows.append(row)
    return rows

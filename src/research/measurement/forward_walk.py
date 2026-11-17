"""forward_walk.py — no-lookahead forward simulation of a Signal.

Lifted from `scripts/research/opportunity_scanner.py:_simulate` (trailing-stop
convention preserved verbatim so research RR matches the existing backtest), then
extended with `time_to_tp`, `time_to_failure`, and `reached_1r` for edge discovery.

NO-LOOKAHEAD GUARANTEE
----------------------
`forward_walk` receives ONLY the bars strictly after the signal's entry — the caller
slices `candles[entry_index+1:]`. The function additionally asserts every supplied bar
has `.index > signal.entry_index`; a bar at/before the entry raises ValueError. The
entry bar itself is never visible, so a hypothesis cannot leak its own bar's outcome.

The conservative tie-break matches the backtest: if a single bar touches both the
trailing stop and TP, the stop (SL) wins — unless the stop has already trailed past TP,
in which case price must have crossed TP first, so TP is honoured.

ONE WALK AUTHORITY (2026-11-17)
-------------------------------
This module is the single place that walks OHLC bars after an entry. Entry points:

  * `forward_walk(signal, ...)`         one stop, one target, levels from ATR multiples.
  * `walk_prices(direction, entry, sl, tp, ...)`  the same walk with explicit price levels;
                                         also returns the stop in force at the exit, the
                                         exit price and whether the stop gapped.
  * `level_touches(...)`                exit-agnostic first touch of any R level (e.g. 2R),
                                         with its order against the stop level and whether a
                                         production target order there would have filled.
  * `touch_window(...)`                 the elapsed-time window of a bar-level touch.
  * `refine_with_prints(...)`           the exact time of a touch from timestamped prints.
  * `horizon_excursion(...)`            exit-agnostic MFE/MAE labels (a view over
                                         `level_touches`).

Production since 2026-10-29 (user decision; `require_tp2_final` in every config) is
TP2-final: TP1 is not an event, the original stop stays, the whole position exits at TP2
or the stop, stop first on a shared bar. That is `research.oracle.multi_tp_walk` with
`partial_fraction=0`, equivalently `walk_prices(..., tp=TP2)`, and its TP2 fill bar is
`level_touches(...).levels[k].bar` where `production_fill` is True. `multi_tp_walk` with a
partial (TP1 half, trailed runner) is the pre-2026-10-29 production / a research arm.
Do not write another bar loop: call one of these.
"""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta
from typing import Optional, Sequence

from research.contracts import Outcome, Signal


@dataclasses.dataclass(frozen=True)
class AdverseFill:
    """How a STOP order actually fills. SEM-016 ADVERSE_STOP_FILL_EXCURSION.

    A stop-loss is an order, not a price guarantee. Two distinct effects:

    `model_gaps`   when a bar OPENS beyond the stop, price never traded at the stop
                   level at all — the fill is that open, which can be far worse than
                   the nominal 1R. This needs no broker calibration: the gap is
                   already in the OHLCV data.
    `stop_slippage` ordinary fill drift in price units, applied when the stop is
                   reached intrabar rather than gapped through.

    Deliberately asymmetric: there is no favourable counterpart. A take-profit is a
    resting limit order and never fills better than its level, so TP is untouched.
    """

    stop_slippage: float = 0.0
    model_gaps: bool = True

    def __post_init__(self) -> None:
        if self.stop_slippage < 0:
            raise ValueError(
                f"AdverseFill.stop_slippage must be >= 0 (got {self.stop_slippage}); "
                "it is a magnitude, direction is applied per-side"
            )


def _stop_fill(bar, stop: float, direction: str, adverse: "AdverseFill | None") -> tuple[float, bool]:
    """Price at which a triggered stop actually fills, and whether it gapped through.

    Returns `(stop, False)` when `adverse` is None — the historical behaviour, and
    the reason the default path stays bit-identical. `gapped` is only ever True when
    gaps are modelled: the bar opened at or beyond the stop and filled at that open.
    """
    if adverse is None:
        return stop, False
    if adverse.model_gaps:
        open_ = getattr(bar, "open", None)
        if open_ is None:
            # Fail closed. Silently skipping gap modelling would reintroduce exactly
            # the optimism this parameter exists to remove.
            raise ValueError(
                "forward_walk(adverse_fill=...) with model_gaps=True requires bars carrying "
                "`.open`; this bar has none. Pass model_gaps=False to price slippage only."
            )
        open_ = float(open_)
        if direction == "long" and open_ <= stop:
            return open_, True
        if direction == "short" and open_ >= stop:
            return open_, True
    fill = stop - adverse.stop_slippage if direction == "long" else stop + adverse.stop_slippage
    return fill, False


def _stop_fill_price(bar, stop: float, direction: str, adverse: "AdverseFill | None") -> float:
    """Price at which a triggered stop actually fills (see `_stop_fill`)."""
    return _stop_fill(bar, stop, direction, adverse)[0]


@dataclasses.dataclass(frozen=True)
class PriceWalk:
    """A walk result plus the price facts the R-rounded `Outcome` cannot carry.

    stop_level  the stop in force when the walk ended (the trailed level under
                exit_model="trailing", otherwise the fixed stop).
    exit_price  the price the position closed at: the stop fill, the target, or the
                last close on TIMEOUT. None only when no bar was walked.
    gapped      the exit was a stop that filled at a bar open beyond the stop
                (only possible with `AdverseFill(model_gaps=True)`).
    """

    outcome: Outcome
    stop_level: float
    exit_price: Optional[float]
    gapped: bool = False


def signal_geometry(signal: Signal) -> tuple[float, float, float, float]:
    """Canonical ATR-multiple encoding: risk, reward, fixed stop and fixed target.

    Extracted unchanged from forward_walk; callers may locate exits, but all fills
    and realized R still belong to forward_walk.
    """
    direction = signal.direction
    entry = signal.entry
    risk_distance = signal.sl_atr_mult * signal.atr
    reward_distance = signal.tp_atr_mult * signal.atr

    if risk_distance <= 0:
        raise ValueError(f"forward_walk: non-positive risk_distance ({risk_distance})")
    if direction not in ("long", "short"):
        raise ValueError(f"forward_walk: bad direction '{direction}'")
    if direction == "long":
        sl = entry - risk_distance
        tp = entry + reward_distance
    else:
        sl = entry + risk_distance
        tp = entry - reward_distance

    return risk_distance, reward_distance, sl, tp


def forward_walk(
    signal: Signal,
    future: Sequence,            # bars strictly after entry_index; each has .high/.low/.close/.index
    *,
    max_forward: int = 40,
    trail_mult: float = 0.5,
    exit_model: str = "intrabar_fixed",
    adverse_fill: "AdverseFill | None" = None,
    tie_break: str = "production",
) -> Outcome:
    """Forward-walk `future` bars; return a measured Outcome.

    `tie_break="observable_only"` (opt-in, intrabar_fixed only): a bar touching both the
    stop and the target is NOT ordered -- the walk returns an `ambiguous` Outcome carrying
    both branches (`rr_band`), because OHLC cannot say which came first. A later bar never
    removes that ambiguity. Default "production" is the historical SL-first path, unchanged.

    Exit geometry is intrabar high/low touch with a conservative SL-before-TP tie-break
    in BOTH modes (matches `CRTEngine._intrabar_trigger_price` / the governed spine truth).

    Args:
        signal: the candidate event. SL/TP are derived from its ATR multiples.
        future: ordered bars AFTER the entry bar (index strictly > signal.entry_index).
        max_forward: cap on bars simulated (timeout horizon).
        trail_mult: trailing-stop activation distance as a fraction of risk_distance
            (used only when exit_model == "trailing").
        exit_model: "intrabar_fixed" (GOVERNING truth — fixed SL + TP, intrabar wick touch,
            no ratchet); "trailing" (opt-in legacy — stop ratchets toward price); or
            "close_only" (MEASURE-ONLY forensic bound — fixed SL/TP triggered only when
            bar.close crosses the level, never a wick touch; the optimistic counterfactual).
        adverse_fill: SEM-016. When None (default) a triggered stop fills exactly at its
            level, so a fixed-stop SL_HIT is exactly -1.000R however far the bar gapped
            through it — the historical behaviour, preserved bit-identically. When supplied,
            the stop fills at the bar OPEN if the bar gapped past the level, otherwise at
            level +/- `stop_slippage`. TP is never adjusted: a resting limit order does not
            fill better than its level.
    """
    risk_distance, reward_distance, sl, tp = signal_geometry(signal)
    return _walk(signal, signal.direction, signal.entry, risk_distance, reward_distance, sl, tp,
                 future, max_forward=max_forward, trail_mult=trail_mult, exit_model=exit_model,
                 adverse_fill=adverse_fill, tie_break=tie_break).outcome


def walk_prices(
    direction: str,
    entry: float,
    sl: float,
    tp: float,
    future: Sequence,
    *,
    entry_index: int,
    risk_distance: Optional[float] = None,
    max_forward: int = 40,
    trail_mult: float = 0.5,
    exit_model: str = "intrabar_fixed",
    adverse_fill: "AdverseFill | None" = None,
    tie_break: str = "production",
    instrument: str = "",
    timestamp: Optional[datetime] = None,
) -> PriceWalk:
    """`forward_walk` with explicit stop and target PRICES instead of ATR multiples.

    Use this when the caller already holds price levels (a recorded opportunity, a
    study whose barriers are anchor +/- k*sigma). The levels are used exactly as given,
    so no rounding is introduced by converting them to multiples and back.

    risk_distance defaults to |entry - sl| (the 1R unit). The reward used for a target
    exit is the signed (tp - entry) for a long and (entry - tp) for a short.
    Every rule (tie-break, trailing, close_only, adverse fill, no-lookahead) is the
    forward_walk rule: this is the same loop.
    """
    if direction not in ("long", "short"):
        raise ValueError(f"walk_prices: bad direction '{direction}'")
    risk = abs(entry - sl) if risk_distance is None else float(risk_distance)
    if risk <= 0:
        raise ValueError(f"walk_prices: non-positive risk_distance ({risk})")
    reward = (tp - entry) if direction == "long" else (entry - tp)
    signal = Signal(instrument, timestamp or datetime(1970, 1, 1), int(entry_index), direction,
                    float(entry), 1.0, reward / risk, risk)
    return _walk(signal, direction, entry, risk, reward, sl, tp, future,
                 max_forward=max_forward, trail_mult=trail_mult, exit_model=exit_model,
                 adverse_fill=adverse_fill, tie_break=tie_break)


def _walk(signal: Signal, direction: str, entry: float, risk_distance: float,
          reward_distance: float, sl: float, tp: float, future: Sequence, *,
          max_forward: int, trail_mult: float, exit_model: str,
          adverse_fill: "AdverseFill | None", tie_break: str) -> PriceWalk:
    """The bar loop behind `forward_walk` and `walk_prices` (moved unchanged)."""
    if exit_model not in ("intrabar_fixed", "trailing", "close_only"):
        raise ValueError(f"forward_walk: bad exit_model '{exit_model}'")
    if tie_break not in ("production", "observable_only"):
        raise ValueError(f"forward_walk: bad tie_break '{tie_break}'")
    observable = tie_break == "observable_only"
    if observable and exit_model != "intrabar_fixed":
        raise ValueError("forward_walk: tie_break='observable_only' requires exit_model='intrabar_fixed'")

    trail_dist = trail_mult * risk_distance
    trail_stop = sl            # starts at original SL price
    peak = entry               # most favorable price seen
    mfe = 0.0                  # max favorable excursion (price units, >= 0)
    mae = 0.0                  # max adverse excursion (price units, <= 0)
    duration = 0
    time_to_tp: int | None = None

    bars = list(future)[:max_forward]

    for i, bar in enumerate(bars):
        # No-lookahead guard: forward bars must come strictly after the entry bar.
        if not hasattr(bar, "index") or bar.index <= signal.entry_index:
            raise ValueError(
                f"forward_walk lookahead: bar index {getattr(bar, 'index', None)} "
                f"<= entry_index {signal.entry_index}"
            )

        high = float(bar.high)
        low = float(bar.low)
        duration = i + 1

        close = float(bar.close)
        if direction == "long":
            peak = max(peak, high)
            if exit_model == "trailing" and peak >= entry + trail_dist:
                trail_stop = max(trail_stop, peak - trail_dist)
            unrealized_hi = high - entry
            unrealized_lo = low - entry
            # close_only: trigger on the bar CLOSE crossing the level (optimistic bound,
            # measure-only). intrabar_fixed/trailing: trigger on the wick touch (governing).
            if exit_model == "close_only":
                sl_hit = close <= trail_stop
                tp_hit = close >= tp
            else:
                sl_hit = low <= trail_stop
                tp_hit = high >= tp
        else:
            peak = min(peak, low)
            if exit_model == "trailing" and peak <= entry - trail_dist:
                trail_stop = min(trail_stop, peak + trail_dist)
            unrealized_hi = entry - low
            unrealized_lo = entry - high
            if exit_model == "close_only":
                sl_hit = close >= trail_stop
                tp_hit = close <= tp
            else:
                sl_hit = high >= trail_stop
                tp_hit = low <= tp

        if unrealized_hi > mfe:
            mfe = unrealized_hi
        if unrealized_lo < mae:
            mae = unrealized_lo
        if tp_hit and time_to_tp is None:
            time_to_tp = duration

        if observable and sl_hit and tp_hit:
            # Competing touches: order unobservable. Report both branches; invent no winner.
            fill, gapped = _stop_fill(bar, trail_stop, direction, adverse_fill)
            rr_sl = ((fill - entry) if direction == "long" else (entry - fill)) / risk_distance
            rr_tp = reward_distance / risk_distance
            lo_rr, hi_rr = min(rr_sl, rr_tp), max(rr_sl, rr_tp)
            sl_is_min = rr_sl <= rr_tp
            base = _result(signal, "SL_HIT" if sl_is_min else "TP_HIT", lo_rr, mfe, mae,
                           duration, time_to_tp, duration if sl_is_min else None, risk_distance)
            return PriceWalk(dataclasses.replace(base, ambiguous=True,
                                                 rr_band=(round(lo_rr, 4), round(hi_rr, 4))),
                             trail_stop, fill if sl_is_min else tp, gapped and sl_is_min)

        if sl_hit:
            # If the trail has moved past TP, price crossed TP first — honour TP.
            trail_past_tp = (
                (direction == "long" and trail_stop >= tp)
                or (direction == "short" and trail_stop <= tp)
            )
            if trail_past_tp:
                rr = reward_distance / risk_distance
                return PriceWalk(_result(signal, "TP_HIT", rr, mfe, mae, duration,
                                         time_to_tp, None, risk_distance), trail_stop, tp)
            fill, gapped = _stop_fill(bar, trail_stop, direction, adverse_fill)
            rr = ((fill - entry) if direction == "long" else (entry - fill)) / risk_distance
            return PriceWalk(_result(signal, "SL_HIT", rr, mfe, mae, duration,
                                     time_to_tp, duration, risk_distance), trail_stop, fill, gapped)

        if tp_hit:
            rr = reward_distance / risk_distance
            return PriceWalk(_result(signal, "TP_HIT", rr, mfe, mae, duration,
                                     time_to_tp, None, risk_distance), trail_stop, tp)

    # Timeout: mark-to-last-close.
    if not bars:
        unrealized = 0.0
        last_close = None
    else:
        last_close = float(bars[-1].close)
        unrealized = (last_close - entry) if direction == "long" else (entry - last_close)
    rr = unrealized / risk_distance
    return PriceWalk(_result(signal, "TIMEOUT", rr, mfe, mae, duration,
                             time_to_tp, None, risk_distance), trail_stop, last_close)


def forward_walk_oco(
    signal: Signal,
    future: Sequence,            # bars strictly after entry_index; each has .high/.low/.close/.index
    *,
    max_forward: int = 40,
    entry_ttl: int = 12,
    trail_mult: float = 0.5,
    exit_model: str = "intrabar_fixed",
) -> Outcome | None:
    """Both-sided stop-entry straddle (OCO) walk — Program 9's non-directional consumer.

    ADDITIVE by design: the legacy `forward_walk` above is byte-untouched; every filled
    straddle DELEGATES its post-fill bars to that unchanged function, so exit truth is
    the same audited kernel. Contract: `signal.direction == "oco"` with the box edges in
    `signal.meta["box_high"]` / `signal.meta["box_low"]`. `signal.entry` is telemetry
    only (e.g. box midpoint) — the real entry is the touched edge.

    Frozen pre-registration decisions (docs/research/preregistration-program-9.md):
      D1 — if BOTH edges are touched within one pending bar, the straddle is CANCELLED
           (returns None): the intrabar touch order is unknowable, inventing one is
           lookahead.
      D2 — on the fill bar, SL is checked by full-range wick touch but TP is NEVER
           credited (fill-touch vs TP-touch order unknowable; conservative, matches the
           kernel's SL-before-TP convention). `time_to_tp` is likewise never set from
           the fill bar.
      D3 — a straddle not filled within `entry_ttl` bars returns None (cancelled;
           excluded from n, same as no signal).

    Returned Outcome carries the RESOLVED signal (direction long/short, entry at the
    edge, entry_index = fill bar, meta["bars_to_fill"] = 1-based fill bar) with the
    fill bar merged in: duration/time_to_tp/time_to_failure offset by 1, MFE/MAE the
    max/min over fill bar + delegated walk. Same no-lookahead contract as forward_walk.
    """
    if signal.direction != "oco":
        raise ValueError(f"forward_walk_oco: bad direction '{signal.direction}' (expected 'oco')")
    if exit_model not in ("intrabar_fixed", "trailing", "close_only"):
        raise ValueError(f"forward_walk_oco: bad exit_model '{exit_model}'")
    if entry_ttl <= 0:
        raise ValueError(f"forward_walk_oco: non-positive entry_ttl ({entry_ttl})")
    try:
        box_high = float(signal.meta["box_high"])
        box_low = float(signal.meta["box_low"])
    except KeyError as e:
        raise ValueError(f"forward_walk_oco: signal.meta missing {e} (box edges required)")
    if not box_high > box_low:
        raise ValueError(f"forward_walk_oco: degenerate box (high {box_high} <= low {box_low})")
    risk_distance = signal.sl_atr_mult * signal.atr
    reward_distance = signal.tp_atr_mult * signal.atr
    if risk_distance <= 0:
        raise ValueError(f"forward_walk_oco: non-positive risk_distance ({risk_distance})")

    bars = list(future)

    # ── Phase A: pending straddle (bars 1..entry_ttl) ────────────────────────────
    fill_j: int | None = None
    direction = ""
    for j, bar in enumerate(bars[:entry_ttl]):
        if not hasattr(bar, "index") or bar.index <= signal.entry_index:
            raise ValueError(
                f"forward_walk_oco lookahead: bar index {getattr(bar, 'index', None)} "
                f"<= entry_index {signal.entry_index}")
        high, low = float(bar.high), float(bar.low)
        touched_high = high >= box_high
        touched_low = low <= box_low
        if touched_high and touched_low:
            return None                        # D1 — reject-bar: order unknowable
        if touched_high:
            fill_j, direction = j, "long"
            break
        if touched_low:
            fill_j, direction = j, "short"
            break
    if fill_j is None:
        return None                            # D3 — TTL expiry, never filled

    # ── Phase B: filled at the touched edge ──────────────────────────────────────
    fill_bar = bars[fill_j]
    entry = box_high if direction == "long" else box_low
    resolved = dataclasses.replace(
        signal, direction=direction, entry=entry, entry_index=int(fill_bar.index),
        meta={**signal.meta, "bars_to_fill": fill_j + 1, "oco_resolved": True},
    )

    high, low = float(fill_bar.high), float(fill_bar.low)
    if direction == "long":
        fill_mfe = max(0.0, high - entry)
        fill_mae = min(0.0, low - entry)
        fill_sl_hit = low <= entry - risk_distance
        sl_rr = -1.0
    else:
        fill_mfe = max(0.0, entry - low)
        fill_mae = min(0.0, entry - high)
        fill_sl_hit = high >= entry + risk_distance
        sl_rr = -1.0
    if fill_sl_hit:                            # D2 — SL honoured on the fill bar, TP never
        return Outcome(
            signal=resolved, outcome="SL_HIT", rr_achieved=round(sl_rr, 4),
            mfe=round(fill_mfe, 6), mae=round(fill_mae, 6), duration_candles=1,
            time_to_tp=None, time_to_failure=1, reached_1r=fill_mfe >= risk_distance,
        )

    # Delegate the post-fill bars to the UNCHANGED audited kernel, then merge the
    # fill bar back in (duration/time offsets +1; MFE/MAE = max/min across both).
    tail = bars[fill_j + 1:]
    oc = forward_walk(resolved, tail, max_forward=max_forward,
                      trail_mult=trail_mult, exit_model=exit_model)
    mfe = max(fill_mfe, oc.mfe)
    mae = min(fill_mae, oc.mae)
    return Outcome(
        signal=resolved,
        outcome=oc.outcome,
        rr_achieved=oc.rr_achieved,
        mfe=round(mfe, 6),
        mae=round(mae, 6),
        duration_candles=oc.duration_candles + 1,
        time_to_tp=None if oc.time_to_tp is None else oc.time_to_tp + 1,
        time_to_failure=None if oc.time_to_failure is None else oc.time_to_failure + 1,
        reached_1r=mfe >= risk_distance,
    )


def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:
    """[forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.

    Unlike `forward_walk`, this NEVER exits on SL/TP — it walks the full `max_forward` bars and
    measures raw price geometry in R (÷ risk_distance). It isolates the information in the ENTRY
    from the exit policy: a path that would have hit SL at bar 8 but later runs to +2.5R reports
    mfe_r≈2.5 / reached_2r=True. Same no-lookahead contract as `forward_walk`.

    Returns mfe_r, mae_r, reached_{0.5,1,1.5,2,3}r, favorable_first (+1R before −0.5R adverse),
    and bars_to_first_1r (1-based bar index of the first +1R, or None)."""
    risk = signal.sl_atr_mult * signal.atr
    t = level_touches(signal.direction, signal.entry, risk, future, (1.0, -0.5),
                      entry_index=signal.entry_index, max_forward=max_forward,
                      stop_r=None, caller="horizon_excursion", compare="excursion")
    mfe, mae = t.mfe, t.mae
    bars_to_first_1r = t.levels[0].bar
    first_adverse_05_bar = t.levels[1].bar

    mfe_r, mae_r = mfe / risk, mae / risk
    favorable_first = bars_to_first_1r is not None and (
        first_adverse_05_bar is None or bars_to_first_1r <= first_adverse_05_bar)
    return {
        "mfe_r": round(mfe_r, 4), "mae_r": round(mae_r, 4),
        "reached_0_5r": mfe_r >= 0.5, "reached_1r": mfe_r >= 1.0,
        "reached_1_5r": mfe_r >= 1.5, "reached_2r": mfe_r >= 2.0, "reached_3r": mfe_r >= 3.0,
        "favorable_first": favorable_first, "bars_to_first_1r": bars_to_first_1r,
    }


#: `LevelTouch.order` values: where the level's first touch falls against the stop's.
BEFORE_STOP = "before_stop"
SAME_BAR_AS_STOP = "same_bar_as_stop"   # OHLC cannot say which came first
AFTER_STOP = "after_stop"
NO_STOP_TOUCH = "no_stop_touch"         # the stop level was never touched in the horizon
NO_STOP_LEVEL = "no_stop_level"         # called with stop_r=None
NOT_TOUCHED = "not_touched"             # the level itself was never touched


@dataclasses.dataclass(frozen=True)
class LevelTouch:
    """First touch of one R level by the bar extremes, exit-agnostic.

    level_r  the level in R. Positive = favourable side, negative = adverse side.
    price    entry +/- level_r * risk (telemetry; the test is on excursion, see below).
    bar      1-based bar after entry of the first touch, None if never touched.
    index    that bar's `.index` in the source series, None if never touched.
    gapped   the touching bar OPENED at or beyond the level (None when the bar has no
             `.open`; False when never touched).
    order    BEFORE_STOP / SAME_BAR_AS_STOP / AFTER_STOP against the stop level's own
             first touch, or NOT_TOUCHED / NO_STOP_TOUCH / NO_STOP_LEVEL.
    production_fill
             a production target order resting at this level would have filled on `bar`:
             touched, and no stop touch on that bar or earlier (the engine checks the stop
             first on a shared bar, `CRTEngine._intrabar_trigger_price`). With TP1 partial
             off (every config since 2026-10-29) the TP2 fill bar is exactly this bar.
    """

    level_r: float
    price: float
    bar: Optional[int]
    index: Optional[int]
    gapped: Optional[bool]
    order: str
    production_fill: bool = False


@dataclasses.dataclass(frozen=True)
class Touches:
    """`level_touches` result: each level's first touch, the stop's, and MFE/MAE (price units)."""

    levels: tuple
    stop: Optional[LevelTouch]
    mfe: float
    mae: float
    bars_walked: int


def level_touches(
    direction: str,
    entry: float,
    risk_distance: float,
    future: Sequence,
    levels_r: Sequence[float],
    *,
    entry_index: int,
    max_forward: int = 40,
    stop_r: Optional[float] = -1.0,
    caller: str = "level_touches",
    compare: str = "price",
) -> Touches:
    """First bar on which price reached each R level, ignoring every exit.

    This is the bar-resolution answer to "how long did it take to reach 2R". The level
    price is entry +/- level_r * risk. compare="price" (default) tests the bar extreme
    against that price, inclusive (high >= price for a long's favourable level) -- the
    production comparison (`CRTEngine._intrabar_trigger_price`: hi >= tp2, lo <= sl).
    compare="excursion" tests (high - entry) >= level_r * risk instead; it differs only
    at exact floating-point ties and exists solely so `horizon_excursion`'s labels stay
    bit-identical. Use the default for anything new.

    OHLC does not say WHEN inside a bar the touch happened, nor whether the stop came
    first when both are touched in one bar. So each level carries `order` against the
    stop level (`stop_r`, default -1R; None skips it). Convert a touch bar to elapsed
    time with `touch_window`; resolve the exact time with `refine_with_prints`.

    Walks at most `max_forward` bars. Same no-lookahead guard as `forward_walk`.
    """
    if risk_distance <= 0:
        raise ValueError(f"{caller}: non-positive risk_distance ({risk_distance})")
    if direction not in ("long", "short"):
        raise ValueError(f"{caller}: bad direction '{direction}'")
    if stop_r is not None and stop_r >= 0:
        raise ValueError(f"{caller}: stop_r must be negative (got {stop_r})")
    if compare not in ("price", "excursion"):
        raise ValueError(f"{caller}: bad compare '{compare}'")
    levels = tuple(float(x) for x in levels_r)
    sign = 1.0 if direction == "long" else -1.0
    by_price = compare == "price"
    prices = tuple(entry + sign * lvl * risk_distance for lvl in levels)
    stop_price = None if stop_r is None else entry + sign * stop_r * risk_distance

    def _reached(lvl: float, price: float, target: float, fav: float, adv: float,
                 high: float, low: float) -> bool:
        if not by_price:
            return fav >= target if lvl >= 0 else adv <= target
        # favourable side of a long / adverse side of a short is "up"
        up = (lvl >= 0) == (direction == "long")
        return high >= price if up else low <= price

    first_bar: list = [None] * len(levels)
    first_index: list = [None] * len(levels)
    first_gap: list = [False] * len(levels)
    stop_bar = stop_index = None
    stop_gap: Optional[bool] = False
    mfe = 0.0
    mae = 0.0
    bars = list(future)[:max_forward]
    for i, bar in enumerate(bars):
        if not hasattr(bar, "index") or bar.index <= entry_index:
            raise ValueError(
                f"{caller} lookahead: bar index {getattr(bar, 'index', None)} "
                f"<= entry_index {entry_index}")
        high, low = float(bar.high), float(bar.low)
        if direction == "long":
            fav, adv = high - entry, low - entry
        else:
            fav, adv = entry - low, entry - high
        if fav > mfe:
            mfe = fav
        if adv < mae:
            mae = adv
        open_ = getattr(bar, "open", None)
        open_exc = None if open_ is None else sign * (float(open_) - entry)
        for k, lvl in enumerate(levels):
            if first_bar[k] is not None:
                continue
            target = lvl * risk_distance
            if _reached(lvl, prices[k], target, fav, adv, high, low):
                first_bar[k] = i + 1
                first_index[k] = int(bar.index)
                if open_ is None:
                    first_gap[k] = None
                elif by_price:
                    first_gap[k] = _reached(lvl, prices[k], target, open_exc, open_exc,
                                            float(open_), float(open_))
                else:
                    first_gap[k] = open_exc >= target if lvl >= 0 else open_exc <= target
        if stop_r is not None and stop_bar is None and _reached(
                stop_r, stop_price, stop_r * risk_distance, fav, adv, high, low):
            stop_bar, stop_index = i + 1, int(bar.index)
            stop_gap = None if open_ is None else _reached(
                stop_r, stop_price, stop_r * risk_distance, open_exc, open_exc,
                float(open_), float(open_))

    def _order(b: Optional[int]) -> str:
        if stop_r is None:
            return NO_STOP_LEVEL
        if b is None:
            return NOT_TOUCHED
        if stop_bar is None:
            return NO_STOP_TOUCH
        if b < stop_bar:
            return BEFORE_STOP
        return SAME_BAR_AS_STOP if b == stop_bar else AFTER_STOP

    def _fill(b: Optional[int]) -> bool:
        return b is not None and (stop_bar is None or b < stop_bar)

    out = tuple(
        LevelTouch(lvl, prices[k], first_bar[k], first_index[k], first_gap[k],
                   _order(first_bar[k]), _fill(first_bar[k]))
        for k, lvl in enumerate(levels))
    stop = None
    if stop_r is not None:
        stop = LevelTouch(float(stop_r), stop_price, stop_bar, stop_index, stop_gap,
                          NO_STOP_LEVEL, stop_bar is not None)
    return Touches(out, stop, mfe, mae, len(bars))


def touch_window(entry_time: datetime, touch_bar_open: datetime,
                 bar_length: timedelta) -> tuple[timedelta, timedelta]:
    """Elapsed time from entry to a bar-level touch, as the (earliest, latest) window.

    With OHLC the touch happened somewhere inside the touching bar, so the honest answer
    is the bar's span: from its open to its close (open + bar_length). `entry_time` is
    when the position was opened (normally the entry bar's close). Bar open times are
    the MT5 bar time (F-098) in canonical UTC (F-120); pass the corpus's own timestamps.
    """
    if bar_length <= timedelta(0):
        raise ValueError(f"touch_window: non-positive bar_length ({bar_length})")
    if touch_bar_open < entry_time:
        raise ValueError(
            f"touch_window: touch bar opens {touch_bar_open} before entry {entry_time}")
    earliest = touch_bar_open - entry_time
    return earliest, earliest + bar_length


def refine_with_prints(prints: Sequence, direction: str, level_price: float,
                       window_start: datetime, window_end: datetime, *,
                       favorable: bool = True) -> Optional[datetime]:
    """Exact time of a touch from timestamped trade prints, or None (UNRESOLVED).

    `prints` are (timestamp, price) pairs in time order. Returns the timestamp of the
    first print inside [window_start, window_end) at or through `level_price`
    (favourable: >= for a long, <= for a short; adverse: the reverse). None means the
    prints do not resolve it -- not that the level was untouched: bar data already
    says it was. Coverage of the window by the prints is the caller's responsibility.
    """
    if direction not in ("long", "short"):
        raise ValueError(f"refine_with_prints: bad direction '{direction}'")
    up = (direction == "long") == favorable
    for ts, price in prints:
        if ts < window_start:
            continue
        if ts >= window_end:
            break
        p = float(price)
        if (up and p >= level_price) or (not up and p <= level_price):
            return ts
    return None


def _result(signal: Signal, outcome: str, rr: float, mfe: float, mae: float,
            duration: int, time_to_tp: int | None, time_to_failure: int | None,
            risk_distance: float) -> Outcome:
    return Outcome(
        signal=signal,
        outcome=outcome,
        rr_achieved=round(float(rr), 4),
        mfe=round(float(mfe), 6),
        mae=round(float(mae), 6),
        duration_candles=duration,
        time_to_tp=time_to_tp,
        time_to_failure=time_to_failure,
        reached_1r=mfe >= risk_distance,   # favorable excursion reached 1R before exit
    )

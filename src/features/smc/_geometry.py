"""features.smc._geometry — shared, pure helpers for the SMC primitive modules.

Reimplemented locally (not imported from `features.causal_structure`) for the same isolation
reason `research.weekly_sweep.weekly_range` reimplements `RangeDetector.detect_sweep`: these
modules must stay pure, config-free, and independently testable, with an explicit `k` argument
rather than resolving `feature_pipeline.resolve_swing_window()` at call time.

CAUSALITY: `detect_causal_swing` only considers a pivot at position `j` CONFIRMED once at least
`k` bars have closed after it — i.e. the pivot is a local extreme over `[j-k, j+k]` and the
window has data through at least index `j+k`. This is the CAUSAL (lag-k) swing definition, not
the CENTERED batch-only definition the repo has separately flagged as leakage-adjacent for live
use (F-029/F-051 discussions) — a production feature must use the causal form.
"""

from __future__ import annotations

import functools as _functools
import math
from dataclasses import dataclass
from operator import attrgetter as _attrgetter
from typing import TYPE_CHECKING, Optional, Sequence

if TYPE_CHECKING:
    from config_layer.crt_engine_v2 import Candle


@dataclass(frozen=True)
class SwingPoint:
    index: int
    price: float
    kind: str   # "high" | "low"


@dataclass(frozen=True)
class Zone:
    """A price zone with a formation index and mitigation state. `near`/`far` are the zone's
    two edges — for a bullish zone `near` is the edge closer to price approaching from above
    (i.e. the top of the zone), for a bearish zone `near` is the bottom; callers pass them
    already oriented so `near` is always "the edge price reaches first on a retrace"."""

    high: float
    low: float
    formed_at_index: int
    bullish: bool   # True = support zone (price expected to react up from it)
    mitigated: bool = False


# --- swing scan kernels -------------------------------------------------------------------
# Same scan as the pure-Python bodies below (kept as the fallback): candidate j runs from the
# most recent confirmable bar backward; it is a swing high (low) when its high (low) is STRICTLY
# beyond every other bar in [j-k, j+k]. numba (optional, extras "speed") compiles the loop;
# without numba the kernel runs as plain Python over the same arrays with the same results.
try:  # pragma: no cover - exercised by whichever backend is installed
    import numpy as _np
    from numba import njit as _njit
    _HAVE_NUMBA = True
except Exception:  # noqa: BLE001
    _np = None
    _HAVE_NUMBA = False

    def _njit(*_a, **_k):
        def _wrap(fn):
            return fn
        return _wrap


@_njit(cache=True)
def _swing_scan(vals, k, is_high, max_count):
    """Window positions j (most recent first) of up to `max_count` confirmed swings."""
    n = vals.shape[0]
    out = []
    j = n - 1 - k
    while j >= k:
        v = vals[j]
        ok = True
        for m in range(j - k, j + k + 1):
            if m == j:
                continue
            if is_high:
                if not (v > vals[m]):
                    ok = False
                    break
            else:
                if not (v < vals[m]):
                    ok = False
                    break
        if ok:
            out.append(j)
            if len(out) >= max_count:
                break
        j -= 1
    return out


@_njit(cache=True)
def _break_events_scan(high, low, close, k):
    """One pass equal to the per-bar `detect_causal_swings(bars[:i], k)` loop: a swing's verdict
    depends only on its own [j-k, j+k] bars, so the latest confirmed swing as of prefix `i` is the
    newest j <= i-1-k that is a strict extreme. Returns (position, bullish) events, oldest first."""
    n = close.shape[0]
    pos_out = []
    bull_out = []
    last_h = -1
    last_l = -1
    prev = 0
    for i in range(2 * k, n):
        j = i - 1 - k
        if j >= k:
            hh = True
            ll = True
            for m in range(j - k, j + k + 1):
                if m == j:
                    continue
                if not (high[j] > high[m]):
                    hh = False
                if not (low[j] < low[m]):
                    ll = False
            if hh:
                last_h = j
            if ll:
                last_l = j
        if last_h >= 0 and close[i] > high[last_h]:
            pos = 1
        elif last_l >= 0 and close[i] < low[last_l]:
            pos = -1
        else:
            pos = 0
        if i >= 2 * k + 1 and pos != 0 and pos != prev:
            pos_out.append(i)
            bull_out.append(pos == 1)
        prev = pos
    return pos_out, bull_out


def break_events_fast(bars, k):
    """`_find_break_events` result via the one-pass kernel, or None when numba is absent."""
    if not _HAVE_NUMBA:
        return None
    n = len(bars)
    if n < 2 * k + 1:
        return []
    pos, bull = _break_events_scan(
        _np.array([b.high for b in bars], dtype=_np.float64),
        _np.array([b.low for b in bars], dtype=_np.float64),
        _np.array([b.close for b in bars], dtype=_np.float64), k)
    return list(zip(pos, bull))


_CHUNKS = (48, 160, 480)   # tail sizes tried before the whole window
_HIGH = _attrgetter("high")
_LOW = _attrgetter("low")


def _tail_scan(bars, k, is_high, max_count):
    """Window positions of up to `max_count` confirmed swings, most recent first, scanning the
    newest bars first. A swing's verdict only needs its own [j-k, j+k] neighbourhood, so a tail
    scan yields exactly the newest swings of the full window; widen only if too few were found."""
    n = len(bars)
    getter = _HIGH if is_high else _LOW
    for c in _CHUNKS:
        if 2 * c > n:        # a chunk over half the window saves nothing: go straight to the full scan
            break
        base = n - c
        found = _swing_scan(_np.fromiter(map(getter, bars[base:]), dtype=_np.float64, count=c), k, is_high, max_count)
        if len(found) >= max_count:
            return [base + j for j in found]
    return list(_swing_scan(_np.fromiter(map(getter, bars), dtype=_np.float64, count=n), k, is_high, max_count))


def _detect_causal_swings_py(window: "Sequence[Candle]", k: int) -> tuple[Optional[SwingPoint], Optional[SwingPoint]]:
    """Most recent CONFIRMED swing high and swing low visible in `window` (oldest-first,
    ending at the current bar). A candidate at local window-position `j` is confirmed once at
    least `k` later bars exist in `window` (so `j <= len(window) - 1 - k`), and is a strict
    local extreme over `[j-k, j+k]`: higher (lower) than every other bar of the window; a tie
    is not a swing (2026-10-21, MKT-L01).

    Returns (None, None) components independently — a swing high may be confirmed while no
    swing low is, or vice versa. Pure; only inspects `window`.
    """
    bars = list(window)
    n = len(bars)
    if n < 2 * k + 1:
        return None, None

    last_high: Optional[SwingPoint] = None
    last_low: Optional[SwingPoint] = None
    # Scan from the most recent confirmable candidate backward so the FIRST match found is the
    # most recent confirmed swing (what every caller wants).
    for j in range(n - 1 - k, k - 1, -1):
        lo = j - k
        hi = j + k + 1
        seg_h = [b.high for b in bars[lo:hi]]
        seg_l = [b.low for b in bars[lo:hi]]
        # 2026-10-21 (user: bug fix, MKT-L01): strict extreme -- a tie is not a pivot.
        oth_h = seg_h[:k] + seg_h[k + 1:]
        oth_l = seg_l[:k] + seg_l[k + 1:]
        if last_high is None and bars[j].high > max(oth_h, default=float("-inf")):
            last_high = SwingPoint(index=bars[j].index, price=bars[j].high, kind="high")
        if last_low is None and bars[j].low < min(oth_l, default=float("inf")):
            last_low = SwingPoint(index=bars[j].index, price=bars[j].low, kind="low")
        if last_high is not None and last_low is not None:
            break
    return last_high, last_low


def _collect_causal_swings_py(window: "Sequence[Candle]", k: int, kind: str, max_count: int = 8) -> list[SwingPoint]:
    """All CONFIRMED swings of `kind` ("high"|"low") visible in `window`, most-recent-first,
    up to `max_count`. Unlike `detect_causal_swings` (which returns only the single latest
    high AND low), this collects a short history of ONE kind — needed for equal-highs/lows
    clustering, which requires comparing several recent swings to each other."""
    bars = list(window)
    n = len(bars)
    out: list[SwingPoint] = []
    if n < 2 * k + 1:
        return out
    for j in range(n - 1 - k, k - 1, -1):
        lo, hi = j - k, j + k + 1
        if kind == "high":
            seg = [b.high for b in bars[lo:hi]]
            if bars[j].high > max(seg[:k] + seg[k + 1:], default=float("-inf")):   # strict (2026-10-21)
                out.append(SwingPoint(index=bars[j].index, price=bars[j].high, kind="high"))
        else:
            seg = [b.low for b in bars[lo:hi]]
            if bars[j].low < min(seg[:k] + seg[k + 1:], default=float("inf")):    # strict (2026-10-21)
                out.append(SwingPoint(index=bars[j].index, price=bars[j].low, kind="low"))
        if len(out) >= max_count:
            break
    return out


def detect_causal_swings(window: "Sequence[Candle]", k: int) -> tuple[Optional[SwingPoint], Optional[SwingPoint]]:
    """Most recent CONFIRMED swing high and swing low visible in `window` (oldest-first,
    ending at the current bar). A candidate at local window-position `j` is confirmed once at
    least `k` later bars exist in `window` (so `j <= len(window) - 1 - k`), and is a strict
    local extreme over `[j-k, j+k]`: higher (lower) than every other bar of the window; a tie
    is not a swing (2026-10-21, MKT-L01).

    Returns (None, None) components independently — a swing high may be confirmed while no
    swing low is, or vice versa. Pure; only inspects `window`.
    """
    if not _HAVE_NUMBA:
        return _detect_causal_swings_py(window, k)
    bars = list(window)
    if len(bars) < 2 * k + 1:
        return None, None
    hi = _tail_scan(bars, k, True, 1)
    lo = _tail_scan(bars, k, False, 1)
    last_high = SwingPoint(index=bars[hi[0]].index, price=bars[hi[0]].high, kind="high") if hi else None
    last_low = SwingPoint(index=bars[lo[0]].index, price=bars[lo[0]].low, kind="low") if lo else None
    return last_high, last_low


def collect_causal_swings(window: "Sequence[Candle]", k: int, kind: str, max_count: int = 8) -> list[SwingPoint]:
    """All CONFIRMED swings of `kind` ("high"|"low") visible in `window`, most-recent-first,
    up to `max_count`. Unlike `detect_causal_swings` (which returns only the single latest
    high AND low), this collects a short history of ONE kind — needed for equal-highs/lows
    clustering, which requires comparing several recent swings to each other."""
    if not _HAVE_NUMBA:
        return _collect_causal_swings_py(window, k, kind, max_count)
    bars = list(window)
    if len(bars) < 2 * k + 1:
        return []
    is_high = kind == "high"
    attr = "high" if is_high else "low"
    return [SwingPoint(index=bars[j].index, price=getattr(bars[j], attr), kind=attr)
            for j in _tail_scan(bars, k, is_high, max_count)]


def memo_last_window(*fields: str):
    """Remember the last call of a PURE window finder. `compute_smc_features` asks several finders
    about the same window several times per bar; the answer depends only on the candle fields the
    finder reads, so those fields (and the other arguments) are the key: an equal key returns the
    stored result, anything else recomputes. Keyed on content, never identity, so a changed candle
    can't return a stale result. Results are immutable (frozen Zone/SwingPoint, tuples, None).
    FAILS CLOSED: a window that is not a list/tuple, or a candle lacking one of `fields`, raises
    (no uncached fallback, no defaulted field)."""
    getter = _attrgetter(*fields)

    def _wrap(fn):
        slot = [None]

        @_functools.wraps(fn)
        def wrapper(window, *args, **kwargs):
            if not isinstance(window, (list, tuple)):
                raise TypeError(f"{fn.__name__}: window must be a list or tuple of candles, got {type(window).__name__}")
            try:
                window_key = tuple(map(getter, window))
            except AttributeError as exc:
                raise AttributeError(f"{fn.__name__}: a candle in the window lacks a required field {fields}: {exc}") from exc
            key = (
                window_key,
                tuple(tuple(a) if isinstance(a, list) else a for a in args),
                tuple(sorted(kwargs.items())),
            )
            hit = slot[0]
            if hit is not None and hit[0] == key:
                return hit[1]
            result = fn(window, *args, **kwargs)
            slot[0] = (key, result)
            return result

        return wrapper

    return _wrap


def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:
    """ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.

    `favorable_sign` is +1 if being ABOVE the edge is the "inside/favorable" reading (e.g. a
    bullish support zone: price above its top edge is fine, price crossing below is a break),
    -1 for the opposite. Non-positive/nonfinite ATR is unavailable (NaN).
    """
    return math.tanh(raw_signed_atr_distance(close, zone_edge, atr, favorable_sign=favorable_sign))


def raw_signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:
    """Direct price/price-ATR measurement; never invert a compressed slot."""
    if favorable_sign not in (-1, 1):
        raise ValueError("favorable_sign must be -1 or +1")
    if atr is None or not all(math.isfinite(v) for v in (close, zone_edge, atr)) or atr <= 0:
        return math.nan
    return favorable_sign * (close - zone_edge) / atr


def is_mitigated(zone: Zone, candle: "Candle") -> bool:
    """A zone is mitigated once price has traded back INTO it (any overlap), regardless of
    close — mitigation is about the wick reaching the zone, not a close-based confirmation
    (matches the standard ICT/SMC definition: a single touch mitigates)."""
    return candle.low <= zone.high and candle.high >= zone.low

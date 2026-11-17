"""Structure break events and the features classified from them (schema v11.0).

One definition of a structure break, shared by batch (`FeaturePipeline`) and the online twin
(`features.causal_structure`): the bar where the FM-057 close-beyond-swing position becomes
+1 / -1 and differs from the previous bar's position. This is the same transition rule as
`features.smc.order_block._find_break_events` (MKT-E02: a transition, not a state);
`tests/test_structure_events.py` pins the two against each other.

Registered identities (configs/formulas/market_ontology.yaml):
  FM-306 structure_break_event     signed event (+1 up, -1 down, 0 none); non-vector
  FM-307 structure_bias            direction of the latest break event; non-vector
  FM-308 break_of_structure_event  event in the direction of the structure before it (slot 22)
  FM-309 change_of_character_structure  event against the structure before it (slot 47)
  FM-310 level_retest_flag         price back at the level the latest event broke; non-vector
  FM-311 retest_depth_level        distance from close to that level, in price ATR (slot 34)

No lookahead: every value at bar t uses bars <= t. The inputs (close-beyond-swing position and
the swing reference prices) are already causal (FC1-A delayed confirmation).
"""
from __future__ import annotations

import numpy as np

from features import derived_math as _dm


def structure_break_events(position, ref_high, ref_low):
    """FM-306. `position` is the FM-057 close-beyond-swing state per bar (+1 / -1 / 0);
    `ref_high` / `ref_low` are the swing prices it was compared with on that bar.

    Returns (event int8, level float64). `level` is the swing price the event closed beyond,
    NaN on bars without an event."""
    pos = np.asarray(position)
    rh = np.asarray(ref_high, dtype=float)
    rl = np.asarray(ref_low, dtype=float)
    n = len(pos)
    if not (len(rh) == len(rl) == n):
        raise ValueError("structure_break_events: arrays must share one length")
    event = np.zeros(n, dtype=np.int8)
    level = np.full(n, np.nan, dtype=np.float64)
    prev = 0
    for i in range(n):
        p = int(pos[i])
        if p not in (-1, 0, 1):
            raise ValueError("structure_break_events: position must be -1, 0 or +1")
        if i > 0 and p != 0 and p != prev:
            event[i] = p
            level[i] = rh[i] if p == 1 else rl[i]
        prev = p
    return event, level


def classify_structure_events(event):
    """FM-307 / FM-308 / FM-309 from the FM-306 event series.

    structure_bias[i]   sign of the latest event at or before i (0 before the first event).
    break_of_structure  the event's sign when it agrees with the bias before it, else 0.
    change_of_character the event's sign when it opposes the bias before it, else 0.
    The first event has no structure before it: it sets the bias and is neither."""
    ev = np.asarray(event)
    n = len(ev)
    bias = np.zeros(n, dtype=np.int8)
    bos = np.zeros(n, dtype=np.int8)
    choch = np.zeros(n, dtype=np.int8)
    current = 0
    for i in range(n):
        e = int(ev[i])
        if e != 0:
            if current != 0:
                if e == current:
                    bos[i] = e
                else:
                    choch[i] = e
            current = e
        bias[i] = current
    return bias, bos, choch


def level_retest(high, low, close, atr_price, event, level, *, lookback, band_mult,
                 clip_low, clip_high):
    """FM-310 / FM-311.

    A retest is active on bar t when the latest break event happened 1..`lookback` bars
    earlier and price is back at the level L it broke, within `band_mult` x price ATR:
      up break    low[t]  <= L + band  and  close[t] >= L - band
      down break  high[t] >= L - band  and  close[t] <= L + band
    The event bar itself is not a retest. depth = clip(|close - L| / atr_price) on a retest
    bar, 0.0 otherwise. A retest bar whose ATR is missing or not positive has no depth: flag 0.

    Returns (flag int8, depth float64)."""
    h = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    c = np.asarray(close, dtype=float)
    a = np.asarray(atr_price, dtype=float)
    ev = np.asarray(event)
    lv = np.asarray(level, dtype=float)
    n = len(c)
    if not (len(h) == len(lo) == len(a) == len(ev) == len(lv) == n):
        raise ValueError("level_retest: arrays must share one length")
    if lookback < 1:
        raise ValueError("level_retest: lookback must be >= 1")
    flag = np.zeros(n, dtype=np.int8)
    depth = np.zeros(n, dtype=np.float64)
    last_bar = -1
    last_dir = 0
    last_level = np.nan
    for t in range(n):
        if last_bar >= 0 and (t - last_bar) <= lookback and ev[t] == 0:
            atr_t = a[t]
            if np.isfinite(atr_t) and atr_t > 0 and np.isfinite(last_level) \
                    and np.isfinite(c[t]) and np.isfinite(h[t]) and np.isfinite(lo[t]):
                band = band_mult * atr_t
                if last_dir == 1:
                    back = lo[t] <= last_level + band and c[t] >= last_level - band
                else:
                    back = h[t] >= last_level - band and c[t] <= last_level + band
                if back:
                    flag[t] = 1
                    depth[t] = _dm.retest_depth_level(
                        float(c[t]), float(last_level), float(atr_t),
                        clip_low=clip_low, clip_high=clip_high)
        if ev[t] != 0:
            last_bar, last_dir, last_level = t, int(ev[t]), lv[t]
    return flag, depth

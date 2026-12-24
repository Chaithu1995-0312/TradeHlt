"""Stricter FM words for names that said more than their formula did (owner 2026-12-24).

  FM-360 level_break_first_close           first close beyond the last swing level, once per level
  FM-361 break_of_structure_first_close    FM-360 in the direction of the FM-360 before it
  FM-362 level_retest_touch                first return to the level FM-360 broke, after price left it
  FM-363 equal_highs_unbroken_atr          ATR up to equal highs that no candle has closed above
  FM-364 equal_lows_unbroken_atr           ATR down to equal lows that no candle has closed below
  FM-365 sideways_inside_range             FM-314 until a candle closes outside the range
  FM-366 sweep_beyond_noise                FM-090, but the wick must go a minimum distance past the level
  FM-367 fair_value_gap_distinct_atr       ATR to the latest unfilled gap that has a minimum height

Every function takes whole series and uses candles up to and including each one, never later ones.
``swing_high`` / ``swing_low`` and the ``last_swing_*`` prices are the causal columns of ``FeaturePipeline``,
``atr`` is FM-074 (price units). ``noise_atr`` is ``eqh_eql_tolerance_atr`` of the active config: the distance
below which TradeHlt already treats two prices as equal. No other number is introduced.
Research only: nothing in the engine, a gate or the live rail reads these words, and a registered word is
not evidence of an edge. Policy: docs/governance/FM_NAME_DEFINITION_POLICY.md.
"""
from __future__ import annotations

import numpy as np

from features.structure_events import classify_structure_events
from features.structure_sequence import swing_sequence_states


def _arrays(*series):
    out = [np.asarray(s, dtype=float) for s in series]
    if len({len(a) for a in out}) != 1:
        raise ValueError("strict_words: series must share one length")
    return out


def level_break_first_close(close, swing_high, swing_low, last_swing_high_price, last_swing_low_price):
    """FM-360: (event, level). The level is the last swing known before the candle, as in FM-306."""
    c, sh, sl, hi, lo = _arrays(close, swing_high, swing_low, last_swing_high_price, last_swing_low_price)
    event, level = np.zeros(len(c), dtype=np.int8), np.full(len(c), np.nan)
    whole = {1: True, -1: True}                       # no close beyond the current level yet
    for i in range(1, len(c)):
        for side, new, price in ((1, sh[i - 1] == 1, hi[i - 1]), (-1, sl[i - 1] == 1, lo[i - 1])):
            whole[side] = whole[side] or new
            if side * (c[i] - price) > 0:             # False while the level is unknown (NaN)
                if whole[side]:
                    event[i], level[i] = side, price
                whole[side] = False
    return event, level


def break_of_structure_first_close(event):
    """FM-361: the FM-360 event when it goes the same way as the one before it, else 0."""
    return classify_structure_events(event)[1]


def level_retest_touch(high, low, close, atr, event, level, *, lookback, noise_atr):
    """FM-362: +1 / -1 on the first return to a level broken up / down, else 0."""
    h, lo, c, a, ev, lv = _arrays(high, low, close, atr, event, level)
    out = np.zeros(len(c), dtype=np.int8)
    start, side, price, left = -1, 0, np.nan, False
    for i in range(len(c)):
        if side and i - start <= lookback:
            gap = side * ((lo[i] if side > 0 else h[i]) - price)
            if side * (c[i] - price) < 0:
                side = 0                              # closed back through the level: it did not hold
            elif gap > noise_atr * a[i]:
                left = True                           # the whole candle is away from the level
            elif left and gap <= noise_atr * a[i]:
                out[i], side = side, 0
        if ev[i]:
            start, side, price, left = i, int(ev[i]), lv[i], False
    return out


def _equal_levels_unbroken(close, atr, swing, last_swing_price, side, *, window, max_swings, noise_atr):
    c, a, sw, px = _arrays(close, atr, swing, last_swing_price)
    out, known = np.full(len(c), np.nan), []          # [published at, price, unbroken], newest last
    for i in range(len(c)):
        if sw[i] == 1:
            known = (known + [[i, px[i], True]])[-max_swings:]
        for level in known:
            level[2] = level[2] and not side * (c[i] - level[1]) > 0
        prices = [p for at, p, unbroken in reversed(known) if i - at < window and unbroken]
        for n, p in enumerate(prices):
            if any(abs(p - q) <= noise_atr * a[i] for q in prices[n + 1:]):
                out[i] = side * (p - c[i]) / a[i]
                break
    return out


def equal_highs_unbroken_atr(close, atr, swing_high, last_swing_high_price, *, window, max_swings, noise_atr):
    """FM-363: ATR from the close up to the newest pair of equal swing highs; never negative; NaN when none."""
    return _equal_levels_unbroken(close, atr, swing_high, last_swing_high_price, 1,
                                  window=window, max_swings=max_swings, noise_atr=noise_atr)


def equal_lows_unbroken_atr(close, atr, swing_low, last_swing_low_price, *, window, max_swings, noise_atr):
    """FM-364: ATR from the close down to the newest pair of equal swing lows; never negative; NaN when none."""
    return _equal_levels_unbroken(close, atr, swing_low, last_swing_low_price, -1,
                                  window=window, max_swings=max_swings, noise_atr=noise_atr)


def sideways_inside_range(close, swing_high, swing_low, last_swing_high_price, last_swing_low_price):
    """FM-365: 1 while FM-314 holds and no candle closed above the last swing high or below the last swing low
    since that swing became known. A new swing on one side does not undo a close through the other."""
    c, sh, sl, hi, lo = _arrays(close, swing_high, swing_low, last_swing_high_price, last_swing_low_price)
    out = swing_sequence_states(sh, sl, hi, lo)[2].copy()
    above = below = False
    for i in range(len(c)):
        above = (above and sh[i] != 1) or c[i] > hi[i]
        below = (below and sl[i] != 1) or c[i] < lo[i]
        if above or below:
            out[i] = 0
    return out


def sweep_beyond_noise(high, low, close, atr, swing_high, swing_low, last_swing_high_price, last_swing_low_price,
                       *, noise_atr):
    """FM-366: (upper, lower) 0/1 arrays. The signed word is +1 for upper, else -1 for lower, else 0, as FM-090.

    A shallower poke neither sweeps nor ends the level; a close beyond the level ends it."""
    h, l, c, a, sh, sl, hi, lo = _arrays(high, low, close, atr, swing_high, swing_low,
                                         last_swing_high_price, last_swing_low_price)
    swept = {1: np.zeros(len(c), dtype=np.int8), -1: np.zeros(len(c), dtype=np.int8)}
    live = {1: [], -1: []}
    for i in range(len(c)):
        for side, new, price, reach in ((1, sh[i] == 1, hi[i], h[i]), (-1, sl[i] == 1, lo[i], l[i])):
            if new:
                live[side].append(price)
            keep = []
            for p in live[side]:
                back = side * (c[i] - p) < 0
                if back and side * (reach - p) >= noise_atr * a[i]:
                    swept[side][i] = 1
                elif not side * (c[i] - p) > 0:
                    keep.append(p)
            live[side] = keep
    return swept[1], swept[-1]


def fair_value_gap_distinct_atr(high, low, close, atr, *, window, noise_atr):
    """FM-367: ATR from the near edge of the latest unfilled gap to the close; NaN when none.

    Positive means price is still outside the gap on the side it left to. The height is judged once, with the
    ATR of the candle that completes the gap, so a gap cannot appear or vanish as ATR moves."""
    h, l, c, a = _arrays(high, low, close, atr)
    out, open_gaps = np.full(len(c), np.nan), []      # (middle candle, side, bottom, top), newest last
    for i in range(len(c)):
        open_gaps = [g for g in open_gaps if i - g[0] < window - 1 and not (l[i] <= g[3] and h[i] >= g[2])]
        if i >= 2:
            for side, bottom, top in ((1, h[i - 2], l[i]), (-1, h[i], l[i - 2])):
                if top > bottom and top - bottom >= noise_atr * a[i]:
                    open_gaps.append((i - 1, side, bottom, top))
        if open_gaps:
            _, side, bottom, top = open_gaps[-1]
            out[i] = side * (c[i] - (top if side > 0 else bottom)) / a[i]
    return out

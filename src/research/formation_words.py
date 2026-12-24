"""Equal highs and lows judged once, when the pair forms (owner 2026-12-24: the goal is to align with the market).

  FM-368 equal_highs_at_formation_atr   ATR up to equal highs that no candle has closed above
  FM-369 equal_lows_at_formation_atr    ATR down to equal lows that no candle has closed below

FM-363 and FM-364 judge "equal" with the ATR of the current candle, so two swings can become equal, or stop
being equal, days after both are known, only because candles grew or shrank. Here the pair is judged with the
ATR of the candle on which the later swing became known, and that answer does not change.

Every function uses candles up to and including each one, never later ones. ``atr`` is FM-074 (price units) and
``noise_atr`` is ``eqh_eql_tolerance_atr`` of the active config, as in ``strict_words``. No new number.
Research only: nothing in the engine, a gate or the live rail reads these words, and a registered word is not
evidence of an edge. Policy: docs/governance/FM_NAME_DEFINITION_POLICY.md.
"""
from __future__ import annotations

import numpy as np


def _equal_at_formation(close, atr, swing, last_swing_price, side, *, window, max_swings, noise_atr):
    c, a, sw, px = (np.asarray(s, dtype=float) for s in (close, atr, swing, last_swing_price))
    if not len(c) == len(a) == len(sw) == len(px):
        raise ValueError("formation_words: series must share one length")
    out, known = np.full(len(c), np.nan), []          # [published at, price, unbroken, allowed gap], newest last
    for i in range(len(c)):
        if sw[i] == 1:
            known = (known + [[i, px[i], True, noise_atr * a[i]]])[-max_swings:]
        for level in known:
            level[2] = level[2] and not side * (c[i] - level[1]) > 0
        live = [level for level in reversed(known) if i - level[0] < window and level[2]]
        for n, (_, price, _, allowed) in enumerate(live):
            if any(abs(price - older[1]) <= allowed for older in live[n + 1:]):
                out[i] = side * (price - c[i]) / a[i]
                break
    return out


def equal_highs_at_formation_atr(close, atr, swing_high, last_swing_high_price, *, window, max_swings, noise_atr):
    """FM-368: ATR from the close up to the newest pair of equal swing highs; never negative; NaN when none."""
    return _equal_at_formation(close, atr, swing_high, last_swing_high_price, 1,
                               window=window, max_swings=max_swings, noise_atr=noise_atr)


def equal_lows_at_formation_atr(close, atr, swing_low, last_swing_low_price, *, window, max_swings, noise_atr):
    """FM-369: ATR from the close down to the newest pair of equal swing lows; never negative; NaN when none."""
    return _equal_at_formation(close, atr, swing_low, last_swing_low_price, -1,
                               window=window, max_swings=max_swings, noise_atr=noise_atr)

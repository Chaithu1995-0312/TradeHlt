"""features.scale_free — price-unit FMs re-expressed in absolute-ATR units (FM-315..FM-333).

Owner ruling 2026-11-23 (FM walk-through step 2, "aim for semantic equivalence"): each
converted identity must mean exactly what its source means, only in a unit that does not
depend on the price level. The conversion is chosen by what the source quantity IS:

* ``size_over_atr(size, atr)`` — the source is a price LENGTH (body, range, wick, true range,
  MACD gap, sweep overshoot, quote spread). ``size / atr``: "how many typical candles long".
  Sign and order between bars are kept; ``size_over_atr(s, a) * a == s``.
* ``level_distance_atr(close, level, atr)`` — the source is a price LEVEL (EMA, Bollinger
  band, swing level). A level alone has no scale-free meaning; its meaning to the bar is
  where the close sits against it: ``(close - level) / atr``, positive when the close is
  above the level (no favourable-side flip). ``close - level_distance_atr(c, l, a) * a == l``.

``atr`` is FM-074 ``atr_absolute`` of the SAME completed bar (absolute price units, the
denominator FM-252..261 already use). A z-score was rejected: it measures how unusual a
value is against its own history, which is a different quantity.

Unavailable (NaN) when any input is missing or non-finite, or ``atr <= 0``. Valid zero stays
zero (e.g. a sweep overshoot of 0 on a bar with no sweep).
"""

from __future__ import annotations

import math

from features.smc._geometry import raw_signed_atr_distance


def _finite(*values) -> bool:
    return all(v is not None and math.isfinite(float(v)) for v in values)


def size_over_atr(size, atr) -> float:
    """A price length in absolute-ATR multiples: ``size / atr``."""
    if not _finite(size, atr) or float(atr) <= 0:
        return math.nan
    return float(size) / float(atr)


def level_distance_atr(close, level, atr) -> float:
    """Signed distance from the close to a price level in absolute-ATR multiples."""
    if not _finite(close, level, atr):
        return math.nan
    return raw_signed_atr_distance(float(close), float(level), float(atr), favorable_sign=1)

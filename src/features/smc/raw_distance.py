"""features.smc.raw_distance — the un-squashed ATR distance behind every SMC *_distance slot.

Every SMC distance slot stores `tanh(favorable_sign * (close - edge) / atr_price)`
(`_geometry.signed_atr_distance`). Some model reviews named the quantity BEFORE the tanh
("signed ATR distance"). That is a different number, so it is its own identity (FM-130..139),
recovered from the stored slot by the inverse: `atanh(distance)`.

No zone finder is re-run and no edge is re-derived: the input is the slot already in the
schema. `present == 0` implies `distance == 0` (same finder), and `atanh(0) == 0`, so no
presence gate is needed.

SATURATION: the slots are float32. The largest float32 below 1.0 is `1 - 2**-24`, so the
recovery is clipped there: |raw| is capped at `RAW_ATR_CAP` (about 8.66 ATR). Precision falls
as |raw| grows (d(raw) = d(distance) / (1 - distance**2)); a stored +/-1.0 only says the zone
is at least that far away.
"""

from __future__ import annotations

import math

_CLIP = 1.0 - 2.0 ** -24
RAW_ATR_CAP = math.atanh(_CLIP)


def atr_distance_from_tanh(distance: float) -> float:
    """FM-130..139: signed distance in ATR units, `atanh(clip(distance, -c, c))`.

    0.0 for 0.0 (no zone, or price on the edge). NaN stays NaN."""
    if math.isnan(distance):
        return math.nan
    return math.atanh(max(-_CLIP, min(_CLIP, float(distance))))

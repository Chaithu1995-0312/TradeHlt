"""FM-129 reward_risk_bracket — the card's reward:risk construction.

The card diagram is 1:3: abs(target - entry) / abs(entry - stop) >= 3.
`multiple` is required. There is no silent default. A zero risk distance does not clear.

This function does not read or write ultron_risk_gate.min_rr_ratio. The live gate stays
1.5. A ratio that clears 1.5 does not thereby clear the card's multiple of 3.
"""
from __future__ import annotations
import math


def reward_risk_clears(entry, stop, target, multiple, direction=None) -> bool:
    """Finite, correctly sided bracket before magnitude reward/risk.

    Old four-argument callers infer the intended side from entry-stop, never
    from the target. Explicit callers must pass +/-1. A wrong-side target fails.
    """
    if not all(isinstance(x, (int, float)) and math.isfinite(x)
               for x in (entry, stop, target, multiple)) or multiple <= 0:
        return False
    if direction is None:
        direction = 1 if entry > stop else -1 if entry < stop else 0
    if direction not in (-1, 1):
        return False
    if direction * (entry - stop) <= 0 or direction * (target - entry) <= 0:
        return False
    risk = abs(entry - stop)
    if risk == 0:
        return False
    return abs(target - entry) / risk >= multiple

"""crt_entry_margin.py -- where the entry sits relative to the structural-exit level, in units of R0.

    m = d (E - O_D) / R0,        R0 = d (E - SL) > 0

d = +1 LONG / -1 SHORT, E the entry level, SL the initial stop, O_D the open of the founding
displacement candle (the level whose close-through fires STOPPED_STRUCTURAL, see
``crt_engine_v2._displacement_origin_kill``). m >= 0 means the entry is on the valid side of that
level; m < 0 means the next close beyond it would end the trade at once (dead on arrival).

Observation of one quantity only: no threshold lives here. The refusal at m < 0 is the engine's
(``ExecutionEngine.build_trade``) and exists only while the structural exit itself is enabled.
Registered as FM-303 (configs/formulas/market_ontology.yaml); pre-registration:
docs/analysis/structural-s1-s2-forward-prereg-2026-11-13.md.
"""
from __future__ import annotations

import math
from typing import Optional


def entry_margin_r(direction: int, entry: float, stop: float, displacement_open: float) -> Optional[float]:
    """d (E - O_D) / R0, or None when R0 is not a finite positive distance or an input is not finite."""
    if direction not in (1, -1):
        return None
    values = (entry, stop, displacement_open)
    if any(isinstance(v, bool) or not math.isfinite(v) for v in values):
        return None
    risk = direction * (entry - stop)
    if not risk > 0:
        return None
    return direction * (entry - displacement_open) / risk

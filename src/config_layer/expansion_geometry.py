"""expansion_geometry.py — the ONE DISPLACEMENT->EXPANSION test (2026-10-16).

Extracted from ``StateMachine.try_displacement_to_expansion`` (crt_engine_v2.py, [PATCH 3]) so the
CRT engine and the CRTStateResolver call the same rule instead of each holding a copy (pattern of
``retest_geometry`` / ``reset_geometry``). The resolver used to hold a near-copy that differed in
two places (it inferred a direction from the bar body, and failed closed without ATR); both are
gone with the copy. The resolver still treats a displacement close of 0.0 as "no displacement
candle", its memory's reset value.

The test, on the bar after a DISPLACEMENT, checked in this order (first failure wins):
  * a displacement candle exists                          -> else ``no_displacement_candle``
  * LONG needs a bullish bar, SHORT a bearish bar        -> ``long_not_bullish_bar`` / ``short_not_bearish_bar``
  * LONG close > disp_close, SHORT close < disp_close    -> ``close_not_beyond_disp_close``
  * |close - disp_close| >= expansion_atr_min_distance * atr_abs, only when atr_abs > 0
                                                          -> ``distance_below_atr_min``
Direction NONE skips both directional checks, exactly as the engine always did.

Pure: no state, no I/O. Callers own tracing. Failure reasons are the engine's trace strings.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

FAIL_NO_DISPLACEMENT = "no_displacement_candle"
FAIL_LONG_NOT_BULLISH = "long_not_bullish_bar"
FAIL_SHORT_NOT_BEARISH = "short_not_bearish_bar"
FAIL_NOT_BEYOND_DISP_CLOSE = "close_not_beyond_disp_close"
FAIL_DISTANCE_BELOW_ATR_MIN = "distance_below_atr_min"


@dataclass(frozen=True)
class ExpansionGeometry:
    failure_reason: Optional[str]          # None = passed
    distance: Optional[float] = None       # |close - disp_close| when the ATR test ran
    min_distance: Optional[float] = None   # expansion_atr_min_distance * atr_abs when it ran

    @property
    def passed(self) -> bool:
        return self.failure_reason is None


def evaluate_displacement_to_expansion(
    *,
    direction: int,
    open_: float,
    close: float,
    disp_close: Optional[float],
    atr_abs: float,
    expansion_atr_min_distance: float,
) -> ExpansionGeometry:
    """``direction``: +1 LONG, -1 SHORT, 0 NONE. ``disp_close`` None = no displacement candle."""
    if disp_close is None:
        return ExpansionGeometry(FAIL_NO_DISPLACEMENT)
    if direction > 0 and not (close > open_):
        return ExpansionGeometry(FAIL_LONG_NOT_BULLISH)
    if direction < 0 and not (close < open_):
        return ExpansionGeometry(FAIL_SHORT_NOT_BEARISH)
    if direction > 0 and close <= disp_close:
        return ExpansionGeometry(FAIL_NOT_BEYOND_DISP_CLOSE)
    if direction < 0 and close >= disp_close:
        return ExpansionGeometry(FAIL_NOT_BEYOND_DISP_CLOSE)
    if atr_abs > 0:
        distance = abs(close - disp_close)
        min_distance = expansion_atr_min_distance * atr_abs
        if distance < min_distance:
            return ExpansionGeometry(FAIL_DISTANCE_BELOW_ATR_MIN, distance, min_distance)
        return ExpansionGeometry(None, distance, min_distance)
    return ExpansionGeometry(None)

"""reset_geometry.py — the ONE retrace / extension setup-reset rule (2026-10-16).

Extracted from ``ResetLogic.should_reset`` (crt_engine_v2.py) so the CRT engine and the
CRTStateResolver call the same rule instead of each holding a copy (same pattern as
``retest_geometry``, STORY-83.11a). Before this, the independent resolver had no retrace or
extension reset at all, so its EXPANSION outlived moves the engine resets, and mode-C founding
handed the engine setups already past its own retrace limit (26 of 26 on XAUUSD M15).

The rule, on the bar's close, given the setup's displacement candle and sweep:
  * retrace (against direction only): LONG ``(disp_close - close) / |disp_close - sweep_price|``
    when ``close < disp_close``; SHORT ``(close - disp_close) / move`` when ``close > disp_close``;
    direction NONE, no sweep price or a zero move skips it. Reset when ``retrace > retrace_reset_pct``
    (strict). Changed 2026-11-11 (C5.4, TRS-03): before, the move was the displacement body and ``>=``.
  * extension (needs both sweep and displacement): ``size = |disp_close - sweep_price| * fib``;
    LONG resets at ``close >= sweep_price + size``; otherwise (SHORT, and NONE exactly as the
    engine always did) at ``close <= sweep_price - size``.

Reasons are the engine's existing strings, unchanged. Pure: no state, no I/O. WHEN the rule
applies (HTF-flip protection, live trades) stays with each caller.
"""
from __future__ import annotations

from typing import Optional


def evaluate_retrace_extension(
    *,
    direction: int,
    close: float,
    disp_open: Optional[float],
    disp_close: Optional[float],
    sweep_price: Optional[float],
    retrace_reset_pct: float,
    extension_reset_fib: float,
) -> tuple[bool, str]:
    """Return ``(reset, reason)``. ``direction``: +1 LONG, -1 SHORT, 0 NONE.

    ``disp_open``/``disp_close`` None = no displacement candle (both rules skipped);
    ``sweep_price`` None = no sweep (extension skipped).
    """
    if disp_open is None or disp_close is None:
        return False, ""

    # target_state_equation.md C5.4 (user 2026-11-11; concept contract TRS-03): the retraced move is
    # the ONE displacement move, from the sweep bar's wick (MKT-E01 sweep_extreme = ``sweep_price``)
    # to the displacement close, and the breach is strict. It used to be the displacement candle's
    # body with ``>=``. No sweep price -> no move -> no retrace reset (as the extension rule).
    # The reason string is unchanged (terminal_reason_map keys on it).
    retrace = 0.0
    if sweep_price is not None:
        move = abs(disp_close - sweep_price)
        if move > 0 and direction > 0 and close < disp_close:
            retrace = (disp_close - close) / move
        elif move > 0 and direction < 0 and close > disp_close:
            retrace = (close - disp_close) / move
    if retrace > retrace_reset_pct:
        return True, f"50% retrace hit (retrace={retrace:.3f})"

    if sweep_price is not None:
        extension_size = abs(disp_close - sweep_price) * extension_reset_fib
        if direction > 0:
            ext_level = sweep_price + extension_size
            if close >= ext_level:
                return True, f"1.618 extension hit @ {ext_level:.5f}"
        else:
            ext_level = sweep_price - extension_size
            if close <= ext_level:
                return True, f"1.618 extension hit @ {ext_level:.5f}"

    return False, ""

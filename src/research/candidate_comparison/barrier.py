"""barrier.py — fixed-stop vs fixed-target classification of one candidate, on the repo's kernel.

One walk authority: `research.measurement.forward_walk.level_touches` (CLAUDE.md §3.5). It
reports each level's first touching bar and the stop's, so a bar that touches BOTH is visible
instead of silently resolved. The comparison spec keeps that ambiguity (it is not a win and
not a loss) and censors anything that never resolves inside the horizon.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence

from research.measurement.forward_walk import level_touches

HORIZON = 40          # next 40 completed M15 bars
STOP_ATR = 1.0        # reference stop distance, in ATR
TARGET_R = 2.0        # reference target, in R

WIN = "WIN"
LOSS = "LOSS"
AMBIGUOUS = "AMBIGUOUS_SAME_BAR"
CENSORED_UNRESOLVED = "CENSORED_UNRESOLVED"
CENSORED_INSUFFICIENT = "CENSORED_INSUFFICIENT_FUTURE"
INELIGIBLE = "INELIGIBLE"


def atr_eligibility(atr: Optional[float]) -> Optional[str]:
    """None if the ATR can price a candidate, else the reason it cannot."""
    if atr is None:
        return "ATR_MISSING"
    if isinstance(atr, bool) or not math.isfinite(float(atr)):
        return "ATR_NOT_FINITE"
    if float(atr) <= 0:
        return "ATR_NONPOSITIVE"
    return None


def classify_barrier(direction: str, entry: float, risk: float, future: Sequence, *,
                     entry_index: int, target_r: float = TARGET_R,
                     horizon: int = HORIZON) -> dict:
    """Outcome of an initial stop at -1R against a target at +`target_r`R, no exit management.

    `future` are the bars strictly after the entry bar (each with .open/.high/.low/.index).
    """
    t = level_touches(direction, entry, risk, future, (target_r,), entry_index=entry_index,
                      max_forward=horizon, stop_r=-1.0, caller="candidate_barrier")
    tp, stop = t.levels[0], t.stop
    tp_bar, sl_bar = tp.bar, stop.bar
    if tp_bar is not None and sl_bar is not None and tp_bar == sl_bar:
        outcome = AMBIGUOUS
    elif tp_bar is not None and (sl_bar is None or tp_bar < sl_bar):
        outcome = WIN
    elif sl_bar is not None:
        outcome = LOSS
    else:
        outcome = CENSORED_INSUFFICIENT if t.bars_walked < horizon else CENSORED_UNRESOLVED
    return {
        "outcome": outcome, "tp_bar": tp_bar, "stop_bar": sl_bar,
        "tp_gapped": tp.gapped, "stop_gapped": stop.gapped,
        "mfe_r": t.mfe / risk, "mae_r": t.mae / risk, "bars_walked": t.bars_walked,
    }


def r_bounds(counts: dict, *, wins_r: float | None = None, ambiguous_r: float | None = None) -> dict:
    """Definite-outcome expectancy plus the bounds ambiguity leaves open (gross R, descriptive)."""
    w, l, a = counts.get(WIN, 0), counts.get(LOSS, 0), counts.get(AMBIGUOUS, 0)
    win_reward = w * TARGET_R if wins_r is None else wins_r
    ambiguous_reward = a * TARGET_R if ambiguous_r is None else ambiguous_r
    n = w + l
    out = {"definite_n": n, "ambiguous_n": a}
    if n:
        out["definite_win_rate"] = w / n
        out["definite_expectancy_r"] = (win_reward - l) / n
    if n + a:
        out["lower_bound_r"] = (win_reward - l - a) / (n + a)     # every ambiguous bar a loss
        out["upper_bound_r"] = (win_reward - l + ambiguous_reward) / (n + a)   # every one a win
    return out

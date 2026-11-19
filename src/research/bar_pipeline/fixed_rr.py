"""fixed_rr.py — fixed-RR outcome of every HTF signal candle, walked on execution bars.

The object (one hypothetical trade per HTF candle x side x target):
  * entry  = OPEN of the first execution bar whose timestamp >= the HTF candle's
             `available_at` (decision uses only the completed HTF candle);
  * stop   = signal candle LOW - buffer x ATR (long) / HIGH + buffer x ATR (short), with ATR the
             HTF frame's own FM-074 `atr_14_raw` (price units);
  * target = entry +/- m x R, R = |entry - stop|; one full-size target, no partial, no trail.

Walk rules (Codex XAUUSD HTF RR grid ideas, re-implemented here on the repo's kernels):
  1. OPENING QUOTE FIRST. On every bar after the entry bar, a stop already crossed at the
     OPEN fills at the open (adverse gap); a target already crossed at the open fills AT the
     target (a resting limit is never improved). Only then are the bar's high/low read.
  2. INSIDE A BAR, SL-FIRST: one-bar steps through `multi_tp_walk` (tie_break="production",
     partial_fraction=0, trail None). The entry bar itself is walked: the entry is its open,
     so its high/low happen after the fill.
  3. NO ARTIFICIAL TIMEOUT. A one-step TIMEOUT means "no trigger on this bar" and the walk
     continues. A position still open at the last bar is UNRESOLVED and is never booked.
  4. TWIN. The same walk is repeated with `reference_walk` (independent two-leg kernel);
     `twin_agree` records whether outcome, exit bar and R match.

R is GROSS: no spread, commission, slippage or funding. BTCUSD CFD costs are unmeasured, and
no other instrument's calibration is substituted (F-082 is XAUUSD-only).
"""
from __future__ import annotations

import bisect
import dataclasses
import math

import pandas as pd

from execution.primitives.multi_tp_walk import OUT_TIMEOUT, TIE_BREAK_PRODUCTION, multi_tp_walk
from research.oracle.reference_walker import reference_walk

STATUS_RESOLVED = "RESOLVED"
STATUS_UNRESOLVED = "UNRESOLVED"
STATUS_NO_ENTRY_BAR = "NO_ENTRY_BAR"
STATUS_NO_ATR = "NO_ATR"
STATUS_INVALID_GEOMETRY = "INVALID_GEOMETRY"

EXIT_STOP_GAP = "STOP_GAP_AT_OPEN"
EXIT_TARGET_GAP = "TARGET_AT_OPEN"
EXIT_STOP = "STOP"
EXIT_TARGET = "TARGET"


@dataclasses.dataclass(frozen=True)
class FixedRRSpec:
    targets: tuple = (1.5, 3.0, 5.0)
    stop_buffer_atr: float = 0.2
    rules: tuple = ("H1", "H4")
    directions: tuple = ("long", "short")

    def as_dict(self) -> dict:
        return dataclasses.asdict(self)


def _walk(entry: float, direction: str, sl: float, tp: float, bars: list, k: int, kernel) -> dict:
    """Walk from entry bar `k` to resolution or the end of `bars`."""
    is_long = direction == "long"
    risk = abs(entry - sl)
    d = 1.0 if is_long else -1.0
    for j in range(k, len(bars)):
        b = bars[j]
        if j > k:
            if (is_long and b.open <= sl) or ((not is_long) and b.open >= sl):
                return {"status": STATUS_RESOLVED, "exit": EXIT_STOP_GAP, "exit_pos": j,
                        "exit_price": b.open, "r_gross": d * (b.open - entry) / risk}
            if (is_long and b.open >= tp) or ((not is_long) and b.open <= tp):
                return {"status": STATUS_RESOLVED, "exit": EXIT_TARGET_GAP, "exit_pos": j,
                        "exit_price": tp, "r_gross": d * (tp - entry) / risk}
        # A bar touching neither level cannot trigger; skip the kernel call (exact, not a shortcut
        # on semantics: the kernel's own touch tests are low<=sl / high>=tp for a long).
        if is_long and b.low > sl and b.high < tp:
            continue
        if (not is_long) and b.high < sl and b.low > tp:
            continue
        step = kernel(entry, direction, sl, tp, tp, [b], partial_fraction=0.0,
                      tie_break=TIE_BREAK_PRODUCTION, max_forward=1, entry_index=b.index - 1,
                      **({"trail_fraction": None} if kernel is multi_tp_walk else {"trail_fraction": 0.0}))
        if step.outcome == OUT_TIMEOUT:
            continue
        hit_target = step.rr_gross > 0
        return {"status": STATUS_RESOLVED, "exit": EXIT_TARGET if hit_target else EXIT_STOP,
                "exit_pos": j, "exit_price": tp if hit_target else sl, "r_gross": float(step.rr_gross)}
    return {"status": STATUS_UNRESOLVED, "exit": None, "exit_pos": None, "exit_price": None,
            "r_gross": None}


def label_htf_candidates(bars: list, base_ts: list, htf_frames: dict, spec: FixedRRSpec) -> tuple[pd.DataFrame, dict]:
    """Label every (rule, HTF candle, side, target). `bars[i].index` must equal i."""
    if any(b.index != i for i, b in enumerate(bars)):
        raise ValueError("fixed_rr: bars[i].index must equal i (positional walk)")
    rows = []
    for rule in spec.rules:
        frame = htf_frames.get(rule)
        if frame is None or frame.empty:
            continue
        for h in frame.itertuples(index=False):
            k = bisect.bisect_left(base_ts, h.available_at)
            atr = getattr(h, "atr_14_raw", float("nan"))
            for direction in spec.directions:
                base = {"rule": rule, "signal_ts": h.timestamp, "available_at": h.available_at,
                        "direction": direction, "signal_open": h.open, "signal_high": h.high,
                        "signal_low": h.low, "signal_close": h.close, "atr_htf": atr}
                if k >= len(bars):
                    rows += [{**base, "target_r": m, "status": STATUS_NO_ENTRY_BAR} for m in spec.targets]
                    continue
                if atr is None or not math.isfinite(atr) or atr <= 0:
                    rows += [{**base, "target_r": m, "status": STATUS_NO_ATR} for m in spec.targets]
                    continue
                entry = bars[k].open
                buf = spec.stop_buffer_atr * atr
                sl = h.low - buf if direction == "long" else h.high + buf
                if (direction == "long" and entry <= sl) or (direction == "short" and entry >= sl):
                    rows += [{**base, "target_r": m, "status": STATUS_INVALID_GEOMETRY,
                              "entry_ts": base_ts[k], "entry": entry, "stop": sl} for m in spec.targets]
                    continue
                risk = abs(entry - sl)
                for m in spec.targets:
                    tp = entry + m * risk if direction == "long" else entry - m * risk
                    w = _walk(entry, direction, sl, tp, bars, k, multi_tp_walk)
                    t = _walk(entry, direction, sl, tp, bars, k, reference_walk)
                    agree = (w["status"], w["exit_pos"]) == (t["status"], t["exit_pos"]) and (
                        w["r_gross"] is None and t["r_gross"] is None
                        or (w["r_gross"] is not None and t["r_gross"] is not None
                            and abs(w["r_gross"] - t["r_gross"]) <= 1e-9))
                    rows.append({
                        **base, "target_r": m, "status": w["status"], "entry_ts": base_ts[k],
                        "entry": entry, "stop": sl, "target": tp, "risk": risk,
                        "risk_atr": risk / atr, "exit": w["exit"],
                        "exit_ts": base_ts[w["exit_pos"]] if w["exit_pos"] is not None else None,
                        "bars_held": (w["exit_pos"] - k + 1) if w["exit_pos"] is not None else len(bars) - k,
                        "exit_price": w["exit_price"], "r_gross": w["r_gross"], "twin_agree": agree,
                    })
    labels = pd.DataFrame(rows)
    stats = {"spec": spec.as_dict(), "units": len(labels)}
    if not labels.empty:
        stats["status_counts"] = labels["status"].value_counts().to_dict()
        res = labels[labels["status"] == STATUS_RESOLVED]
        stats["twin_disagreements"] = int((~labels["twin_agree"].fillna(True).astype(bool)).sum()) \
            if "twin_agree" in labels else 0
        stats["exit_counts"] = res["exit"].value_counts().to_dict() if not res.empty else {}
    return labels, stats

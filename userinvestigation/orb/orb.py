"""Opening-range breakout (London open) on M15 bars — the rule in userinvestigation/orb/PREREG.md.

Pure functions over a bar frame with UTC timestamps. Walk, cost and account-B money all call the
existing authorities (multi_tp_walk, research.costs, core.position_sizing); nothing re-derived.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

import pandas as pd

from core.position_sizing import evaluate_net_target, size_trade_lots, usd_quote_pnl_inr
from research.oracle.labeler import Bar
from research.oracle.multi_tp_walk import multi_tp_walk

LONDON = "Europe/London"
OR_STARTS = ("08:00", "08:15", "08:30", "08:45")     # opening-range bars (London local open time)
BREAK_FIRST, BREAK_LAST = "09:00", "15:45"            # breakout window (bar open, London local)
TP2_R = 2.0
MAX_FORWARD = 32                                      # 8 h of M15 bars


@dataclass(frozen=True)
class Setup:
    day: str
    entry_idx: int        # position of the breakout bar (entry at its close)
    direction: str        # "long" | "short"
    entry: float
    stop: float
    or_high: float
    or_low: float
    window: tuple         # positions of every bar in that day's breakout window

    @property
    def risk(self) -> float:
        return abs(self.entry - self.stop)


def london_clock(frame: pd.DataFrame) -> pd.Series:
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    return ts.dt.tz_convert(LONDON)


def find_setups(frame: pd.DataFrame) -> list[Setup]:
    """One setup per London day at most (rule steps 1-3)."""
    local = london_clock(frame)
    hhmm = local.dt.strftime("%H:%M")
    day = local.dt.strftime("%Y-%m-%d")
    out = []
    for d, idx in frame.groupby(day.values).groups.items():
        idx = list(idx)
        or_rows = [i for i in idx if hhmm[i] in OR_STARTS]
        if sorted(hhmm[i] for i in or_rows) != list(OR_STARTS):
            continue
        hi = float(frame.loc[or_rows, "high"].max())
        lo = float(frame.loc[or_rows, "low"].min())
        window = tuple(i for i in idx if BREAK_FIRST <= hhmm[i] <= BREAK_LAST)
        for i in window:
            c = float(frame.at[i, "close"])
            if c > hi:
                out.append(Setup(d, i, "long", c, lo, hi, lo, window))
                break
            if c < lo:
                out.append(Setup(d, i, "short", c, hi, hi, lo, window))
                break
    return [s for s in out if s.risk > 0]


def kernel_bars(frame: pd.DataFrame) -> list[Bar]:
    return [Bar(high=float(r.high), low=float(r.low), close=float(r.close), open=float(r.open), index=i)
            for i, r in enumerate(frame.itertuples())]


def walk(entry: float, direction: str, risk: float, bars: list[Bar], pos: int) -> dict:
    """TP2-only walk from the bar after `pos` (rule step 5)."""
    s = 1.0 if direction == "long" else -1.0
    stop, tp2 = entry - s * risk, entry + s * TP2_R * risk
    o = multi_tp_walk(entry, direction, stop, entry + s * risk, tp2, bars[pos + 1:pos + 1 + MAX_FORWARD],
                      entry_index=pos, partial_fraction=0.0, trail_fraction=None, max_forward=MAX_FORWARD)
    return {"rr_gross": o.rr_gross, "exit_kind": o.exit_kind, "bars": o.duration_candles}


@dataclass(frozen=True)
class Account:
    """Account-B money inputs, read from capital_management + instrument_specs."""
    stop_budget_inr: float
    capital_inr: float
    usd_inr: float
    spec: dict
    instrument_specs: dict
    policy: object        # NetTargetPolicy

    def money(self, entry: float, direction: str, risk: float, rr_gross: float, exit_kind: str,
              cost_model) -> dict:
        lots, reason = size_trade_lots(self.stop_budget_inr, self.usd_inr, risk,
                                       float(self.spec["contract_size"]), float(self.spec["lot_step"]),
                                       float(self.spec["lot_min"]), float(self.spec["lot_max"]))
        if lots is None:
            return {"admitted": False, "reject": reason}
        s = 1.0 if direction == "long" else -1.0
        tp2 = entry + s * TP2_R * risk
        ok, why, _ = evaluate_net_target(self.policy, instrument_specs=self.instrument_specs,
                                         instrument="XAUUSD", entry=entry, tp1=tp2, tp2=tp2,
                                         tp1_fraction=0.0, lots=lots, capital_inr=self.capital_inr,
                                         usd_inr_rate=self.usd_inr, consumer="orb research")
        if not ok:
            return {"admitted": False, "reject": why, "lots": lots}
        cost = cost_model.cost_price(exit_kind=exit_kind, direction=direction)
        pre_tax = usd_quote_pnl_inr(rr_gross * risk - cost, float(self.spec["contract_size"]), lots,
                                    self.usd_inr)
        tax = pre_tax * self.policy.tax_rate_on_profit if pre_tax > 0 else 0.0
        return {"admitted": True, "lots": lots, "cost_r": cost / risk, "rr_net": rr_gross - cost / risk,
                "inr_pre_tax": pre_tax, "inr_net": pre_tax - tax}


def random_control(setups: list[Setup], frame: pd.DataFrame, bars: list[Bar], cost_model,
                   seeds: int = 500) -> list[float]:
    """Mean net R per seed: random bar in the same day's breakout window, random side, same r."""
    means = []
    for seed in range(seeds):
        rng = random.Random(seed)
        vals = []
        for s in setups:
            pos = rng.choice(s.window)
            side = rng.choice(("long", "short"))
            e = float(frame.at[pos, "close"])
            w = walk(e, side, s.risk, bars, pos)
            vals.append(w["rr_gross"] - cost_model.cost_price(exit_kind=w["exit_kind"], direction=side) / s.risk)
        means.append(sum(vals) / len(vals) if vals else 0.0)
    return means

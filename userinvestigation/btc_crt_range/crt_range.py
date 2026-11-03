"""CRT sweep-and-reclaim on H4/H1 ranges, walked on M15 — the rule in PREREG.md (same folder).

Pure functions. Candles come from research.resample (the repo's HTF authority); the walk, cost and
account money call multi_tp_walk, research.costs and core.position_sizing. Nothing re-derived.
"""
from __future__ import annotations

import bisect
import random
from dataclasses import dataclass
from datetime import timedelta, timezone

from core.position_sizing import net_profit_at_target_inr, size_trade_lots, usd_quote_pnl_inr
from research.costs import CostModel
from research.oracle.labeler import Bar
from research.oracle.multi_tp_walk import multi_tp_walk

RULE_HOURS = {"H4": 4, "H1": 1}
HORIZON_CANDLES = 6           # walk horizon in range candles
TP2_R = 2.0
COST = CostModel(round_trip_bps=22.0)      # 0.10% fee + 0.01% slippage, each side
BTC_SPEC = dict(contract_size=1.0, lot_step=0.00001, lot_min=0.00001, lot_max=100.0)   # research only


@dataclass(frozen=True)
class Signal:
    rule: str
    c2_start: object      # UTC datetime of C2's bucket start
    entry_pos: int        # M15 position of C2's last child (entry at its close)
    direction: str
    entry: float
    stop: float

    @property
    def risk(self) -> float:
        return abs(self.entry - self.stop)


def signal_side(c1, c2) -> str | None:
    """Rule: one-sided sweep of C1's range by C2, closed back inside C1."""
    h1, l1 = c1.high, c1.low
    inside = l1 < c2.close < h1
    if c2.low < l1 and c2.high <= h1 and inside:
        return "long"
    if c2.high > h1 and c2.low >= l1 and inside:
        return "short"
    return None


def find_signals(rule: str, htf: list, m15_times: list) -> list[Signal]:
    """`htf` = resampled candles (timestamp = bucket start, UTC); `m15_times` = sorted M15 starts."""
    width = timedelta(hours=RULE_HOURS[rule])
    out = []
    for c1, c2 in zip(htf, htf[1:]):
        side = signal_side(c1, c2)
        if side is None:
            continue
        # C2's last M15 child = the last M15 bar starting before C2's bucket end.
        # research.resample emits naive UTC bucket starts; the M15 list is tz-aware UTC.
        start = c2.timestamp if c2.timestamp.tzinfo else c2.timestamp.replace(tzinfo=timezone.utc)
        pos = bisect.bisect_left(m15_times, start + width) - 1
        if pos < 0 or m15_times[pos] < start:
            continue
        stop = c2.low if side == "long" else c2.high
        s = Signal(rule, start, pos, side, float(c2.close), float(stop))
        if s.risk > 0:
            out.append(s)
    return out


def walk(entry: float, side: str, risk: float, bars: list[Bar], pos: int, horizon: int) -> dict:
    s = 1.0 if side == "long" else -1.0
    o = multi_tp_walk(entry, side, entry - s * risk, entry + s * risk, entry + s * TP2_R * risk,
                      bars[pos + 1:pos + 1 + horizon], entry_index=pos, partial_fraction=0.0,
                      trail_fraction=None, max_forward=horizon)
    return {"rr_gross": o.rr_gross, "exit_kind": o.exit_kind, "bars": o.duration_candles}


def money(entry: float, risk: float, rr_gross: float, *, stop_budget_inr: float, min_net_inr: float,
          usd_inr: float, tax: float) -> dict:
    lots, reason = size_trade_lots(stop_budget_inr, usd_inr, risk, BTC_SPEC["contract_size"],
                                   BTC_SPEC["lot_step"], BTC_SPEC["lot_min"], BTC_SPEC["lot_max"])
    if lots is None:
        return {"admitted": False, "reject": reason}
    cost = COST.cost_r(entry, risk) * risk                      # price units per BTC, round trip
    at_tp2 = net_profit_at_target_inr(target_move_per_unit=TP2_R * risk, round_trip_cost_per_unit=cost,
                                      contract_size=BTC_SPEC["contract_size"], lots=lots,
                                      usd_inr_rate=usd_inr, tax_rate=tax)
    if at_tp2 < min_net_inr:
        return {"admitted": False, "reject": "net_target_below_min", "lots": lots}
    pre = usd_quote_pnl_inr(rr_gross * risk - cost, BTC_SPEC["contract_size"], lots, usd_inr)
    return {"admitted": True, "lots": lots, "cost_r": cost / risk, "rr_net": rr_gross - cost / risk,
            "inr_pre_tax": pre, "inr_net": pre * (1 - tax) if pre > 0 else pre}


def sequential(signals: list[Signal], bars: list[Bar], horizon: int) -> list[tuple[Signal, dict]]:
    """Walk signals in time order, one position at a time (a signal while busy is skipped)."""
    out, busy_until = [], -1
    for s in sorted(signals, key=lambda x: x.entry_pos):
        if s.entry_pos <= busy_until:
            continue
        w = walk(s.entry, s.direction, s.risk, bars, s.entry_pos, horizon)
        out.append((s, w))
        busy_until = s.entry_pos + w["bars"]
    return out


def random_side_control(taken: list[Signal], bars: list[Bar], horizon: int, seeds: int = 200) -> list[float]:
    """Mean net R per seed: the same entries and r, random side."""
    means = []
    for seed in range(seeds):
        rng = random.Random(seed)
        vals = []
        for s in taken:
            side = rng.choice(("long", "short"))
            w = walk(s.entry, side, s.risk, bars, s.entry_pos, horizon)
            vals.append(w["rr_gross"] - COST.cost_r(s.entry, s.risk))
        means.append(sum(vals) / len(vals) if vals else 0.0)
    return means

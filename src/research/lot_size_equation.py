"""lot_size_equation.py — the pass equation (C10.8) with lots the broker can really trade (FM-249).

    Lots = Risk / (contract x stop distance), rounded down to the lot step; below the smallest lot there is no trade
    b    = Lots x contract x stop distance / Risk       real risk / planned risk, for trades that open
    f    = share of signals that open

    m' = avg(b) m      W' = avg(b) W      Z' = avg(b) Z      n' = f n
    s' = sqrt(avg(b^2) (s^2 + m^2) - m'^2)

``account_pass_equation.phase`` then takes the primed values. Stop size is treated as unrelated to the result of the
trade. Signal, stop and target do not change. A pass chance is planning, never evidence of an edge.

    PYTHONPATH=src python -m research.lot_size_equation TRADES.json STOPS.json --risk 45 60 90 --mean 0.12 0 --year 2026
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Mapping, Optional, Sequence

from core.firm_rules import FirmRules, PayoutRules, TrialPolicy
from core.position_sizing import SPEC_SECTION, instrument_spec, size_trade_lots
from research import account_pass_equation as equation
from research.account_pass_equation import Trade, TradeProfile


def real_risk_share(risk_usd: float, stop_distance: float, spec: Mapping[str, float]) -> float:
    """b for one trade; 0.0 when the planned risk cannot buy the smallest lot."""
    lots, _ = size_trade_lots(risk_usd, 1.0, stop_distance, **spec)      # 1.0: the budget is already in USD
    return (lots or 0.0) * spec["contract_size"] * stop_distance / risk_usd


def with_lots(p: TradeProfile, risk_usd: float, stops: Sequence[float], spec: Mapping[str, float]) -> TradeProfile:
    """``p`` as the account sees it, still in units of the planned risk."""
    opened = [b for b in (real_risk_share(risk_usd, d, spec) for d in stops) if b > 0]
    if not opened:
        raise ValueError(f"no stop distance fits the smallest lot at ${risk_usd:g} risk")
    mean, square = statistics.mean(opened), statistics.mean(b * b for b in opened)
    return replace(p, avg_win_r=mean * p.avg_win_r, avg_loss_r=mean * p.avg_loss_r,
                   spread_r=math.sqrt(square * (p.spread_r ** 2 + p.mean_r ** 2) - (mean * p.mean_r) ** 2),
                   trades_per_month=p.trades_per_month * len(opened) / len(stops))


def trades_with_lots(trades: Sequence[Trade], risk_usd: float, stops: Sequence[float], spec: Mapping[str, float], *,
                     seed: int, laps: int = 5) -> list[Trade]:
    """The trades that open, each result scaled by a stop drawn at random: input for ``account_pass_equation.replay``.

    The list is repeated ``laps`` times in whole weeks with new draws, so that one lucky pairing of stops and wins does
    not shift the average.
    """
    rnd, rows = random.Random(seed), []
    lap = timedelta(weeks=math.ceil((trades[-1][1] - trades[0][0]) / timedelta(weeks=1)))
    for k in range(laps):
        for opened_at, closed_at, r in trades:
            b = real_risk_share(risk_usd, rnd.choice(stops), spec)
            if b > 0:
                rows.append((opened_at + k * lap, closed_at + k * lap, b * r))
    return rows


def load_stops(path: Path, year: Optional[int] = None) -> list[float]:
    """[[entry time UTC, stop distance in price units], ...]; ``year`` keeps one year."""
    return [float(d) for at, d in json.loads(path.read_text(encoding="utf-8"))
            if year is None or datetime.fromisoformat(at).year == year]


def main(argv: Optional[Sequence[str]] = None) -> int:
    from config_layer.production_config import get_prod_section

    ap = argparse.ArgumentParser(prog="python -m research.lot_size_equation", description=__doc__.split("\n")[0])
    ap.add_argument("trades", type=Path, help="JSON list of [entry UTC, exit UTC, R after costs]")
    ap.add_argument("stops", type=Path, help="JSON list of [entry UTC, stop distance]")
    ap.add_argument("--risk", type=float, nargs="+", required=True, help="USD planned per trade")
    ap.add_argument("--mean", type=float, nargs="*", default=[], help="other true averages (R) to try")
    ap.add_argument("--year", type=int, help="use the stop distances of this year only")
    ap.add_argument("--instrument", default="XAUUSD")
    ap.add_argument("--account", type=Path, default=equation.ACCOUNT_RECORD)
    ap.add_argument("--runs", type=int, default=0, help="random accounts per row for the check; 0 = equation only")
    ap.add_argument("--seed", type=int, default=20261224)
    a = ap.parse_args(argv)

    record = json.loads(a.account.read_text(encoding="utf-8"))
    firm = FirmRules.from_account(record, account_id=record["account_id"], consumer="lot_size_equation")
    pay = PayoutRules.from_account_record(record, firm, consumer="lot_size_equation")
    policy = TrialPolicy.from_account_record(record, equation.POLICY, consumer="lot_size_equation")
    spec = instrument_spec(get_prod_section(SPEC_SECTION), a.instrument, consumer="lot_size_equation")
    trades, stops = equation.load_trades(a.trades), load_stops(a.stops, a.year)
    base = TradeProfile.from_trades(trades, firm)

    print("Pass chances are not evidence that the rule works.")
    for risk in a.risk:
        shares = [real_risk_share(risk, d, spec) for d in stops]
        print(f"\nrisk ${risk:g}: {sum(b > 0 for b in shares)} of {len(stops)} stops fit a lot, "
              f"average real risk ${risk * statistics.mean(shares):.1f} a signal")
        for mean in [None, *a.mean]:
            p = base if mean is None else base.with_mean(mean)
            lots = with_lots(p, risk, stops, spec)
            for name, q in (("planned risk", p), ("real lots", lots)):
                est = [equation.phase(q, f, risk) for f in equation.phases_of(firm, pay)]
                print(f"  true average {round(p.mean_r, 6) + 0.0:+.3f}R, {name}: both phases "
                      f"{math.prod(e.chance for e in est):.0%}, {sum(e.months for e in est):.1f} months")
            if a.runs:
                got = equation.replay(trades_with_lots(trades, risk, stops, spec, seed=a.seed), lots, firm, pay, policy,
                                      risk_usd=risk, runs=a.runs, seed=a.seed)
                months = [g["months"] for g in got["phases"]]
                print(f"    replay of {a.runs} with real lots: both {got['both_phases']:.0%}"
                      + (f", {sum(months):.1f} months" if None not in months else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

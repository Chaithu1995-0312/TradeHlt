"""account_pass_equation.py — chance and time to pass an account's phases, as one equation (C10.8).

    P    = (1 - e^(-t L)) / (1 - e^(-t (L + U)))              chance of reaching the target before the loss limit
    N    = (C(L + U) - C(L)) / m                              average trades to pass
    C(x) = x (1 + e^(-t x)) / (1 - e^(-t x))
    t    = 2 m / s^2,   U = target / risk + W / 2,   L = max loss / risk,   m = w W - (1 - w) Z
    with m = 0:  P = L / (L + U)   and   N = ((L + U)^2 - L^2) / (3 s^2)

W / 2 is in U because the trade that crosses the target lands about half a win past it.

    daily limit      K = losses in one day that exceed it; q = chance a trading day has K; P x (1 - q)^days.
                     This is the breach of a trader who never holds back; the replay's own cap refuses or
                     shrinks such a trade first.
    minimum days     a target reached on trading day d < D waits D - d more days (one trade a day assumed).
    months           N / trades per month, plus that wait.

A pass chance says nothing about whether a rule has an edge: with m = 0 an account still passes by luck.
``replay`` is the check: the same trades in random order through ``core.firm_rules.payout_path``.

    PYTHONPATH=src python -m research.account_pass_equation TRADES.json --risk 45 60 90 --mean 0.12 0 --runs 1000
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from itertools import product
from pathlib import Path
from typing import Mapping, Optional, Sequence

from core.firm_rules import FirmRules, PayoutRules, TrialPolicy, payout_path

ACCOUNT_RECORD = Path("configs/research/accounts/account_d_stellar_2step_6k.json")
POLICY = "firm_legal"
DAYS_PER_MONTH = 365.25 / 12
NO_TIME_LIMIT_DAYS = 36_500      # the firm sets none; the record's 365 is a stand-in

Trade = tuple[datetime, datetime, float]     # opened, closed, result in R after costs


@dataclass(frozen=True)
class TradeProfile:
    """What the equation needs to know about a rule's trades. R = result / money risked."""

    win_rate: float                        # w
    avg_win_r: float                       # W
    avg_loss_r: float                      # Z, positive
    spread_r: float                        # s, standard deviation of one trade
    trades_per_month: float
    trades_per_day: Mapping[int, float]    # share of trading days that had 1, 2, ... trades

    def __post_init__(self):
        if not (0 <= self.win_rate <= 1 and min(self.avg_win_r, self.avg_loss_r, self.spread_r, self.trades_per_month) > 0):
            raise ValueError("win_rate must be in [0, 1] and the sizes, spread and pace above 0")
        if min(self.trades_per_day, default=0) < 1 or not math.isclose(sum(self.trades_per_day.values()), 1, abs_tol=1e-9):
            raise ValueError("trades_per_day must be shares of days with at least one trade, adding to 1")

    @property
    def mean_r(self) -> float:             # m
        return self.win_rate * self.avg_win_r - (1 - self.win_rate) * self.avg_loss_r

    def with_mean(self, mean_r: float) -> "TradeProfile":
        """The same trades with another true average: only the share of wins changes, s is kept."""
        return replace(self, win_rate=(mean_r + self.avg_loss_r) / (self.avg_win_r + self.avg_loss_r))

    @classmethod
    def from_trades(cls, trades: Sequence[Trade], firm: FirmRules) -> "TradeProfile":
        r = [t[2] for t in trades]
        wins, losses = [x for x in r if x > 0], [-x for x in r if x <= 0]
        if not wins or not losses:
            raise ValueError("needs at least one win and one loss")
        per_day = Counter(Counter(firm.day(t[0]) for t in trades).values())
        days = sum(per_day.values())
        months = (max(t[1] for t in trades) - min(t[0] for t in trades)) / timedelta(days=DAYS_PER_MONTH)
        return cls(win_rate=len(wins) / len(r), avg_win_r=statistics.mean(wins), avg_loss_r=statistics.mean(losses),
                   spread_r=statistics.stdev(r), trades_per_month=len(r) / months,
                   trades_per_day={k: v / days for k, v in sorted(per_day.items())})


@dataclass(frozen=True)
class PhaseEstimate:
    chance: float                    # P, with the daily limit in it
    trades: float                    # N, average over the accounts that pass
    months: float                    # average, minimum days included
    minimum_day_wait: float          # trading days the minimum adds on average
    losses_to_daily_limit: int       # K
    daily_breach_chance: float       # over the phase, if the trader never holds back


def phase(p: TradeProfile, firm: FirmRules, risk_usd: float) -> PhaseEstimate:
    """One phase of ``firm`` (its target, loss limits and minimum days) at ``risk_usd`` a trade."""
    if risk_usd <= 0:
        raise ValueError("risk_usd must be above 0")
    m, s = p.mean_r, p.spread_r
    need, room = firm.profit_target_usd / risk_usd, firm.max_loss_usd / risk_usd
    total, t = need + p.avg_win_r / 2 + room, 2 * m / s ** 2
    if abs(t * total) < 1e-6:
        chance, trades = room / total, (total ** 2 - room ** 2) / (3 * s ** 2)
    else:
        c = lambda x: x / math.tanh(t * x / 2)          # the same as x (1 + e^-tx) / (1 - e^-tx)
        chance, trades = math.expm1(-t * room) / math.expm1(-t * total), (c(total) - c(room)) / m

    losses = math.floor(firm.daily_loss_limit_usd / (p.avg_loss_r * risk_usd) + 1e-9) + 1
    per_day = sum(share * _at_least(losses, k, 1 - p.win_rate) for k, share in p.trades_per_day.items())
    days = trades / sum(k * share for k, share in p.trades_per_day.items())
    breach = 1 - (1 - per_day) ** days

    wait = _minimum_day_wait(p, need, room, firm.min_trading_days) / chance
    return PhaseEstimate(chance * (1 - breach), trades, trades / p.trades_per_month + wait * 7 / 5 / DAYS_PER_MONTH,
                         wait, losses, breach)


def _at_least(k: int, n: int, prob: float) -> float:
    return sum(math.comb(n, i) * prob ** i * (1 - prob) ** (n - i) for i in range(k, n + 1))


def _minimum_day_wait(p: TradeProfile, need: float, room: float, min_days: int) -> float:
    """Sum over d < min_days of (min_days - d) x chance the target is first reached on day d."""
    wait = 0.0
    for d in range(1, min_days):
        for path in product((True, False), repeat=d):
            total, first = 0.0, None
            for day, win in enumerate(path, start=1):
                total += p.avg_win_r if win else -p.avg_loss_r
                if total >= need or total <= -room:
                    first = day
                    break
            if first == d and total >= need:
                wins = sum(path)
                wait += (min_days - d) * p.win_rate ** wins * (1 - p.win_rate) ** (d - wins)
    return wait


def phases_of(firm: FirmRules, pay: PayoutRules) -> list[FirmRules]:
    return [replace(firm, profit_target_usd=float(target), min_trading_days=int(days))
            for target, days in zip(pay.phase_targets_usd, pay.phase_min_trading_days)]


def replay(trades: Sequence[Trade], p: TradeProfile, firm: FirmRules, pay: PayoutRules, policy: TrialPolicy, *,
           risk_usd: float, runs: int, seed: int) -> dict:
    """Random accounts through the firm's own rules, for checking ``phase``.

    Entry and closing times are the real ones, from a random start and repeated in whole weeks. Results are drawn at
    random: a win with chance ``p.win_rate``, its size from the real wins, otherwise a real loss.
    """
    rnd, times = random.Random(seed), [(o, c) for o, c, _ in trades]
    wins, losses = [t[2] for t in trades if t[2] > 0], [t[2] for t in trades if t[2] <= 0]
    lap = timedelta(weeks=math.ceil((times[-1][1] - times[0][0]) / timedelta(weeks=1)))
    timeless = replace(firm, period_calendar_days=NO_TIME_LIMIT_DAYS)
    ends, months, results = [Counter() for _ in pay.phase_targets_usd], [[] for _ in pay.phase_targets_usd], Counter()
    for _ in range(runs):
        at, rows = rnd.randrange(len(times)), []
        for i in range(at, at + 2 * len(times)):
            o, c = times[i % len(times)]
            r = rnd.choice(wins if rnd.random() < p.win_rate else losses)
            rows.append((o + lap * (i // len(times)), c + lap * (i // len(times)), r * risk_usd))
        # data_end = the first entry: the funded stage is not walked, only the phases are read
        path = payout_path(timeless, pay, rows, own_daily_cap_usd=firm.daily_loss_limit_usd, stop_budget_usd=risk_usd,
                           data_end=rows[0][0], policy=policy)
        began = rows[0][0]
        for k, stage in enumerate(path["phases"]):
            ends[k][stage["result"]] += 1
            if stage["result"] == "PASS":
                done = datetime.fromisoformat(stage["passed_at"])
                months[k].append((done - began) / timedelta(days=DAYS_PER_MONTH))
                began = done
        results["PASS" if path["reached_funded"] else path["phases"][-1]["result"]] += 1
    return {"runs": runs, "both_phases": results["PASS"] / runs, "ends": dict(results),
            "phases": [{"chance": e["PASS"] / max(sum(e.values()), 1), "ends": dict(e),
                        "months": statistics.mean(x) if x else None,
                        "nine_in_ten_within_months": sorted(x)[math.ceil(.9 * len(x)) - 1] if x else None}
                       for e, x in zip(ends, months)]}


def load_trades(path: Path) -> list[Trade]:
    """[[entry time, exit time, result in R after costs], ...], times in UTC."""
    return sorted((datetime.fromisoformat(o), datetime.fromisoformat(c), float(r))
                  for o, c, r in json.loads(path.read_text(encoding="utf-8")))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m research.account_pass_equation", description=__doc__.split("\n")[0])
    ap.add_argument("trades", type=Path, help="JSON list of [entry UTC, exit UTC, R after costs]")
    ap.add_argument("--risk", type=float, nargs="+", required=True, help="USD risked per trade")
    ap.add_argument("--mean", type=float, nargs="*", default=[], help="other true averages (R) to try")
    ap.add_argument("--spread", type=float, help="s, instead of the file's")
    ap.add_argument("--trades-per-month", type=float, help="instead of the file's")
    ap.add_argument("--account", type=Path, default=ACCOUNT_RECORD)
    ap.add_argument("--runs", type=int, default=0, help="random accounts per row for the check; 0 = equation only")
    ap.add_argument("--seed", type=int, default=20261223)
    a = ap.parse_args(argv)

    record = json.loads(a.account.read_text(encoding="utf-8"))
    firm = FirmRules.from_account(record, account_id=record["account_id"], consumer="account_pass_equation")
    pay = PayoutRules.from_account_record(record, firm, consumer="account_pass_equation")
    policy = TrialPolicy.from_account_record(record, POLICY, consumer="account_pass_equation")
    trades = load_trades(a.trades)
    base = TradeProfile.from_trades(trades, firm)
    base = replace(base, spread_r=a.spread or base.spread_r, trades_per_month=a.trades_per_month or base.trades_per_month)
    if a.runs and a.trades_per_month:
        ap.error("--runs uses the file's own dates; leave out --trades-per-month")

    print(f"{len(trades)} trades: w {base.win_rate:.1%}  W {base.avg_win_r:.2f}R  Z {base.avg_loss_r:.2f}R  "
          f"m {base.mean_r:+.3f}R  s {base.spread_r:.2f}R  {base.trades_per_month:.1f} a month, "
          f"at most {max(base.trades_per_day)} a day")
    print(f"Account {record['account_id']}: targets {', '.join(f'${x:g}' for x in pay.phase_targets_usd)}, "
          f"max loss ${firm.max_loss_usd:g}, daily limit ${firm.daily_loss_limit_usd:g}, "
          f"minimum days {', '.join(map(str, pay.phase_min_trading_days))}")
    print("Pass chances are not evidence that the rule works.")
    for risk in a.risk:
        for mean in [None, *a.mean]:
            p = base if mean is None else base.with_mean(mean)
            est = [phase(p, f, risk) for f in phases_of(firm, pay)]
            print(f"\nrisk ${risk:g}, true average {round(p.mean_r, 6) + 0.0:+.3f}R: both phases {math.prod(e.chance for e in est):.0%}, "
                  f"{sum(e.months for e in est):.1f} months")
            for k, e in enumerate(est, start=1):
                print(f"  phase {k}: {e.chance:.1%}, {e.trades:.0f} trades, {e.months:.1f} months; minimum days add "
                      f"{e.minimum_day_wait:.1f}; daily limit needs {e.losses_to_daily_limit} losses in a day "
                      f"({e.daily_breach_chance:.1%})")
            if a.runs:
                got = replay(trades, p, firm, pay, policy, risk_usd=risk, runs=a.runs, seed=a.seed)
                print(f"  replay of {a.runs}: both {got['both_phases']:.0%}, ended {got['ends']}")
                for k, g in enumerate(got["phases"], start=1):
                    if g["months"] is not None:
                        print(f"    phase {k}: {g['chance']:.1%}, {g['months']:.1f} months, 9 in 10 within "
                              f"{g['nine_in_ten_within_months']:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

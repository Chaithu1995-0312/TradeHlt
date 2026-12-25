"""account_rule_check.py — account D as criteria for the English rules.

A rule goes through three tests in order and stops at the first it fails:

    1. limits    its trades can be sized at a risk of at most the cap, and one loss breaks no account limit
    2. average   its recorded average result after costs is above zero
    3. proof     the cautious low end of that average, counting every rule tried on the same candles, is above zero

Risk is not fixed: each trade risks what whole lot steps allow, up to the cap, costs included. A stop too wide
for one step is no trade. Trading days are not fixed either: x is how many a rule needs on average to reach the
target of a phase, never below the account's minimum. x and the pass chance are reported and never decide: with no
edge at all an account still passes by luck, so the chance at an average of 0 R is always shown.

A rule whose recorded run traded something else than its text is NOT_TESTED.

It reads recorded results only (``rule_results.json``) and runs no backtest, so it adds no rule to the count.

    PYTHONPATH=src python -m research.account_rule_check [RULE ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence

from scipy import stats

from core.firm_rules import FirmRules, PayoutRules, TrialPolicy
from core.position_sizing import size_trade_lots
from execution.primitives.costs import EXIT_ORDER_STOP, ComponentCostModel
from research.account_pass_equation import POLICY, TradeProfile, phase, phases_of

ROOT = Path(__file__).resolve().parents[2]
CRITERIA = ROOT / "configs/research/account_rule_criteria.json"
REJECTED, NOT_PROVEN, ACCEPTED, NOT_TESTED = "REJECTED", "NOT_PROVEN", "ACCEPTED", "NOT_TESTED"


@dataclass(frozen=True)
class Criteria:
    firm: FirmRules
    pay: PayoutRules
    policy: TrialPolicy
    sizing: Mapping[str, float]
    stop_cost: float                 # USD per ounce lost to costs when the stop is hit
    rules_tried: int
    false_pass: float
    planning_averages: tuple[float, ...]


@dataclass(frozen=True)
class RealRisk:
    """What a trade really risks once lots are rounded down, costs included, in USD."""

    smallest: float
    average: float
    largest: float
    skipped: float                   # share of trades whose stop is too wide for one lot step
    average_stop_only: float         # the same without costs: what one R is worth, for the pass equation


@dataclass(frozen=True)
class Plan:
    """What passing would take if the true average were ``average_r``. Planning only."""

    average_r: float
    days: tuple[int, ...]            # x, one per phase
    months: float
    chance: float                    # all phases


@dataclass(frozen=True)
class Verdict:
    rule: str
    status: str
    reason: str
    average_r: float
    cautious_low_r: float
    risk: Optional[RealRisk]
    losses_a_day: Optional[int]      # full losses in one day that still keep the daily limit
    plans: tuple[Plan, ...]


def rule_text_sha256(book: str, rule: str) -> str:
    """Hash of everything that gives a rule its meaning: its lines, the shared names, and the rules it quotes."""
    lines = [re.sub(r"\s+$", "", x) for x in book.splitlines() if x.strip() and not x.lstrip().startswith("#")]
    blocks: dict[str, list[str]] = {}
    for line in lines:
        if not line[0].isspace():
            m = re.match(r"Rule (\w+):", line)
            key = m[1] if m else ""
        blocks.setdefault(key, []).append(line)
    if rule not in blocks:
        raise ValueError(f"rule {rule!r} is not in the rule book")
    wanted, seen = [rule], []
    while wanted:
        name = wanted.pop()
        if name not in seen:
            seen.append(name)
            wanted += re.findall(r"\brule (\w+) says\b", "\n".join(blocks[name]))
    text = "\n".join(line for name in ["", *sorted(seen)] for line in blocks.get(name, []))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_criteria(config: Mapping, root: Path = ROOT) -> Criteria:
    def read(key):
        return json.loads((root / config[key]).read_text(encoding="utf-8"))

    record, spec = read("account_record"), read("cost_spec")
    firm = FirmRules.from_account(record, account_id=record["account_id"], consumer="account_rule_check")
    cost = ComponentCostModel.from_spec_block(spec["round_trip_cost"], instrument=spec["instrument"])
    tried = [d["rules_tried_before_counting"] for d in read("rules_tried")["data_sets"]
             if d["name"] == config["rules_tried_data_set"]]
    if len(tried) != 1:
        raise ValueError(f"rules_tried has no single data set {config['rules_tried_data_set']!r}")
    return Criteria(firm=firm, pay=PayoutRules.from_account_record(record, firm, consumer="account_rule_check"),
                    policy=TrialPolicy.from_account_record(record, POLICY, consumer="account_rule_check"),
                    sizing=read("sizing_config"), stop_cost=cost.entry_leg_price() + cost.exit_leg_price(EXIT_ORDER_STOP),
                    rules_tried=tried[0], false_pass=config["chance_of_a_false_pass"],
                    planning_averages=tuple(config["planning_averages_r"]))


def real_risk(stops: Sequence[float], c: Criteria) -> Optional[RealRisk]:
    """Sizes every stop as the paper runner does. None when no stop fits."""
    s, full, bare = c.sizing, [], []
    for stop in stops:
        # the cap is already in dollars, so the sizing function's INR rate is 1
        lots, _ = size_trade_lots(s["risk_usd"], 1.0, stop + c.stop_cost, s["contract_size"], s["lot_step"],
                                  s["lot_min"], s["lot_max"])
        if lots:
            full.append(lots * s["contract_size"] * (stop + c.stop_cost))
            bare.append(lots * s["contract_size"] * stop)
    if not full:
        return None
    return RealRisk(min(full), statistics.mean(full), max(full), 1 - len(full) / len(stops), statistics.mean(bare))


def losses_a_day(c: Criteria) -> int:
    """Full losses at the cap in one day that stay strictly inside the daily limit, slippage allowance included."""
    return math.ceil(c.firm.daily_loss_limit_usd / (c.sizing["risk_usd"] * c.policy.loss_overshoot_multiple) - 1e-9) - 1


def cautious_low(mean_r: float, se: float, c: Criteria) -> float:
    """Low end of the average that a worthless rule clears once in 1 / false_pass whole searches (Bonferroni)."""
    return mean_r - float(stats.norm.isf(c.false_pass / c.rules_tried)) * se


def plan(row: Mapping, risk: RealRisk, average_r: float, c: Criteria) -> Plan:
    days = sum(row["days_by_trades"].values())
    p = TradeProfile(win_rate=row["win_rate"], avg_win_r=row["avg_win_r"], avg_loss_r=row["avg_loss_r"],
                     spread_r=row["spread_r"], trades_per_month=row["trades_per_month"] * (1 - risk.skipped),
                     trades_per_day={int(k): v / days for k, v in row["days_by_trades"].items()}).with_mean(average_r)
    a_day = sum(k * v for k, v in p.trades_per_day.items())
    phases = phases_of(c.firm, c.pay)
    est = [phase(p, f, risk.average_stop_only) for f in phases]
    x = tuple(max(f.min_trading_days, math.ceil(e.trades / a_day)) for f, e in zip(phases, est))
    return Plan(average_r, x, sum(e.months for e in est), math.prod(e.chance for e in est))


def check(rule: str, row: Mapping, c: Criteria) -> Verdict:
    mean, low = row["mean_r"], cautious_low(row["mean_r"], row["se_by_week"], c)
    risk = real_risk(row["stop_percentiles_usd"], c)
    if risk is None:
        return Verdict(rule, REJECTED, f"limits: no stop fits a risk of ${c.sizing['risk_usd']:g}", mean, low, None, None, ())
    allowed = losses_a_day(c)
    plans = tuple(plan(row, risk, m, c) for m in c.planning_averages)
    if allowed < 1 or c.sizing["risk_usd"] * c.policy.loss_overshoot_multiple >= c.firm.max_loss_usd:
        status, reason = REJECTED, "limits: one full loss can break an account limit"
    elif row.get("tested_differently"):
        status, reason = NOT_TESTED, f"average: no result for the rule as written, {row['tested_differently']}"
    elif mean <= 0:
        status, reason = REJECTED, "average: it lost money after costs"
    elif low <= 0:
        status, reason = NOT_PROVEN, f"proof: the gain is not beyond luck after {c.rules_tried:,} rules tried"
    else:
        status, reason = ACCEPTED, "passes the limits, the average and the proof"
    return Verdict(rule, status, reason, mean, low, risk, allowed, plans)


def check_all(config: Mapping, root: Path = ROOT, only: Sequence[str] = ()) -> list[Verdict]:
    c = load_criteria(config, root)
    rows = json.loads((root / config["rule_results"]).read_text(encoding="utf-8"))["rules"]
    book = (root / config["rule_book"]).read_text(encoding="utf-8")
    out = []
    for rule in only or re.findall(r"^Rule (\w+):", book, re.M):
        if rule not in rows or rows[rule]["rule_text_sha256"] != rule_text_sha256(book, rule):
            raise ValueError(f"rule {rule}: no recorded result for this wording. A new or changed rule needs its own "
                             "counted run before account D can judge it")
        out.append(check(rule, rows[rule], c))
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m research.account_rule_check", description=__doc__.split("\n")[0])
    ap.add_argument("rules", nargs="*", help="rule names; all rules when left out")
    a = ap.parse_args(argv)
    config = json.loads(CRITERIA.read_text(encoding="utf-8"))
    verdicts = check_all(config, only=a.rules)
    print("x = average trading days to reach the target, phase by phase. Pass chances are planning, not evidence.")
    for v in verdicts:
        print(f"\n{v.rule}: {v.status} ({v.reason}); recorded average {v.average_r:+.3f}R, cautious low {v.cautious_low_r:+.3f}R")
        if v.risk:
            print(f"  risk ${v.risk.smallest:.0f} to ${v.risk.largest:.0f}, average ${v.risk.average:.0f}, "
                  f"{v.risk.skipped:.0%} skipped; at most {v.losses_a_day} full losses in a day")
        for p in v.plans:
            print(f"  if the true average were {p.average_r:+.2f}R: x = {' and '.join(map(str, p.days))} days, "
                  f"{p.months:.1f} months, both phases {p.chance:.0%}")
    print("\n" + ", ".join(f"{s} {sum(v.status == s for v in verdicts)}" for s in (ACCEPTED, NOT_PROVEN, NOT_TESTED, REJECTED)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

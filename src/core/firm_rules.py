"""firm_rules.py — a prop firm's account rules as equations (target_state_equation.md Card 0, C8d).

An account entry in ``capital_management.accounts`` may declare ``firm_rules``; every key below is
then required (strict, no defaults). Accounts without it (A, B) are untouched. Money is in USD, the
firm's own currency; callers convert INR ledgers with ``capital_management.usd_to_inr_rate``.

Rules (FundedNext knowledge base, read 2026-11-11; Free Trial rules for account C):
  C0.1 pass           equity - initial >= profit_target  and  trading_days >= min_trading_days,
                      inside period_calendar_days from the first trade
  C0.2 daily breach   closed_today + floating <= -daily_loss_limit, where closed_today is the day's
                      NET closed result (a profit earlier that day therefore raises the room left;
                      FundedNext's example: +$5,000 then -$10,000 breaches a $5,000 limit)
  C0.3 overall breach equity < initial - max_loss  (not trailing)
  C0.4                no automated orders while automated_orders_allowed is false
  C0.6 payout path    phase 1 -> phase 2 -> funded reward cycles with a minimum withdrawal and a
                      processing fee (``PayoutRules``, ``payout_path``; C10.6 ``payout_goal``)
The firm's day is the market day of ``day_calendar`` (broker-server day: fx_metals starts 17:00
New York), never the UTC date.

Admission gates built on them (C8d):
  C8d.1 admit only if closed_today + floating - stop_budget >= -own_daily_cap
  C8d.2 admit only if equity - stop_budget >= initial - max_loss + max_loss_buffer
  C8d.3 no new trade once C0.1 holds          (trial episode only)
  C8d.4 no new trade after the period ends     (trial episode only)
C8d.1 applies to every admission on the account, in any run (``daily_gate``). C8d.2, C8d.3 and C8d.4
describe one trial (equity counted from the trial's start, a 14-day episode), so they are used by the
trial replay and by a live trial account (``admission``, ``trial_status``), never by a research run
that spans many trials: there the overall limit would freeze every later trade.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from datetime import date, datetime, timedelta
from typing import Iterable, Mapping, Optional

from config_layer.strict_config import ConfigKeyMissingError

FIRM_RULE_KEYS: tuple[str, ...] = (
    "firm", "program", "initial_balance_usd", "profit_target_usd", "daily_loss_limit_usd",
    "max_loss_usd", "max_loss_buffer_usd", "min_trading_days", "period_calendar_days",
    "day_calendar", "automated_orders_allowed",
)
# Declared only where the firm pays a reward share on this account. Absent means "not declared"
# (the payout split is then UNKNOWN, never a silent 100%), so existing accounts are unchanged.
OPTIONAL_FIRM_RULE_KEYS: tuple[str, ...] = ("reward_share_fraction",)

# Refusal / episode reasons (stable strings; ledgers and pages read them).
REASON_DAILY = "firm_next_trade_daily_limit"
REASON_OVERALL = "firm_max_loss_room"
REASON_PASSED = "firm_target_reached"
REASON_PERIOD = "firm_period_ended"
REASON_NO_AUTOMATION = "firm_automated_orders_not_allowed"


@lru_cache(maxsize=1 << 18)
def _firm_day(calendar_name: str, ts: datetime) -> date:
    """Pure: the calendar's wall-clock date of one UTC moment (cached; the trial replays ask for the same
    closed trades' days many times)."""
    from features.market_calendar import get_calendar
    return get_calendar(calendar_name).wall(ts).date()


def _naive(ts) -> datetime:
    t = ts.to_pydatetime() if hasattr(ts, "to_pydatetime") else ts
    if isinstance(t, str):
        t = datetime.fromisoformat(t.replace("Z", "+00:00"))
    if t.tzinfo is not None:
        from datetime import timezone
        t = t.astimezone(timezone.utc).replace(tzinfo=None)
    return t


@dataclass(frozen=True)
class FirmRules:
    firm: str
    program: str
    initial_balance_usd: float
    profit_target_usd: float
    daily_loss_limit_usd: float
    max_loss_usd: float
    max_loss_buffer_usd: float
    min_trading_days: int
    period_calendar_days: int
    day_calendar: str
    automated_orders_allowed: bool
    reward_share_fraction: Optional[float] = None   # trader's share of a funded-account payout

    def __post_init__(self) -> None:
        if self.reward_share_fraction is not None and not 0 < float(self.reward_share_fraction) <= 1:
            raise ValueError("firm_rules.reward_share_fraction must be in (0, 1]")
        for name in ("initial_balance_usd", "profit_target_usd", "daily_loss_limit_usd", "max_loss_usd"):
            v = float(getattr(self, name))
            if not (math.isfinite(v) and v > 0):
                raise ValueError(f"firm_rules.{name} must be > 0, got {v}")
        if not 0 <= float(self.max_loss_buffer_usd) < float(self.max_loss_usd):
            raise ValueError("firm_rules.max_loss_buffer_usd must be in [0, max_loss_usd)")
        if int(self.min_trading_days) < 0 or int(self.period_calendar_days) <= 0:
            raise ValueError("firm_rules day counts must be min >= 0 and period > 0")
        if not isinstance(self.automated_orders_allowed, bool):
            raise ValueError("firm_rules.automated_orders_allowed must be true or false")
        from features.market_calendar import get_calendar
        get_calendar(self.day_calendar)          # an undeclared calendar fails here, not mid-run

    @classmethod
    def from_account(cls, account: Mapping, *, account_id: str, consumer: str) -> Optional["FirmRules"]:
        """The account's firm rules, or None when the account declares none. Strict when declared."""
        raw = account.get("firm_rules")
        if raw is None:
            return None
        if not isinstance(raw, Mapping):
            raise ValueError(f"capital_management.accounts.{account_id}.firm_rules must be a mapping ({consumer})")
        missing = [k for k in FIRM_RULE_KEYS if k not in raw]
        if missing:
            raise ConfigKeyMissingError(missing, section=f"capital_management.accounts.{account_id}.firm_rules",
                                        consumer=consumer)
        unknown = sorted(k for k in raw if not str(k).startswith("_")
                         and k not in FIRM_RULE_KEYS and k not in OPTIONAL_FIRM_RULE_KEYS)
        if unknown:
            raise ValueError(f"capital_management.accounts.{account_id}.firm_rules: unknown key(s) {unknown} ({consumer})")
        return cls(firm=str(raw["firm"]), program=str(raw["program"]),
                   initial_balance_usd=float(raw["initial_balance_usd"]), profit_target_usd=float(raw["profit_target_usd"]),
                   daily_loss_limit_usd=float(raw["daily_loss_limit_usd"]), max_loss_usd=float(raw["max_loss_usd"]),
                   max_loss_buffer_usd=float(raw["max_loss_buffer_usd"]), min_trading_days=int(raw["min_trading_days"]),
                   period_calendar_days=int(raw["period_calendar_days"]), day_calendar=str(raw["day_calendar"]),
                   automated_orders_allowed=raw["automated_orders_allowed"],
                   reward_share_fraction=(float(raw["reward_share_fraction"])
                                          if raw.get("reward_share_fraction") is not None else None))

    @classmethod
    def from_capital_management(cls, capital_management: Mapping, *, consumer: str) -> Optional["FirmRules"]:
        """Firm rules of the active account (None when it declares none)."""
        from core.position_sizing import _active_account
        if "accounts" not in capital_management or "active_account" not in capital_management:
            return None
        account_id, account = _active_account(capital_management, consumer=consumer)
        return cls.from_account(account, account_id=account_id, consumer=consumer)

    # ── equations ────────────────────────────────────────────────────────────────────────────
    def payout_split_usd(self, profit_usd: float) -> Optional[dict]:
        """C0.5 ledger effect of the reward share: of a funded-account PROFIT, the firm pays the trader
        ``reward_share_fraction`` and keeps the rest; a loss or zero is never shared (no payout, and the
        trader owes nothing). None when the account declares no reward share (UNKNOWN, not 100%).
        Applies to payouts only: the target and both loss limits are still measured on the full balance,
        so R, admission and breach logic are unchanged. Tax on the trader's part is a separate step."""
        if self.reward_share_fraction is None:
            return None
        p = float(profit_usd)
        if not math.isfinite(p):
            raise ValueError("payout_split_usd: profit must be finite")
        gain = max(p, 0.0)
        to_trader = gain * float(self.reward_share_fraction)
        return {"profit_usd": p, "to_trader_usd": to_trader, "to_firm_usd": gain - to_trader,
                "reward_share_fraction": float(self.reward_share_fraction)}

    def day(self, ts) -> date:
        """The firm's trading day of a UTC moment (broker-server day of ``day_calendar``)."""
        return _firm_day(self.day_calendar, _naive(ts))

    def check_account(self, *, capital_inr: float, usd_inr_rate: float, own_daily_cap_usd: float,
                      stop_budget_usd: float) -> list[str]:
        """Problems that make the account's own settings unsafe under these rules ([] = consistent)."""
        problems = []
        if abs(capital_inr / usd_inr_rate - self.initial_balance_usd) > 1.0:
            problems.append(f"account capital {capital_inr / usd_inr_rate:.2f} USD != firm initial balance {self.initial_balance_usd}")
        if own_daily_cap_usd > self.daily_loss_limit_usd:
            problems.append(f"own daily cap {own_daily_cap_usd:.2f} USD > firm daily limit {self.daily_loss_limit_usd}")
        if stop_budget_usd + self.max_loss_buffer_usd > self.max_loss_usd:
            problems.append("one stop plus the buffer exceeds the firm's maximum loss")
        return problems


def _closed(trades: Iterable, now: datetime):
    for opened_at, closed_at, pnl_usd in trades:
        if closed_at is not None and _naive(closed_at) <= now:
            yield _naive(opened_at) if opened_at is not None else None, _naive(closed_at), float(pnl_usd)


def _account_state(firm: FirmRules, now: datetime, trades: Iterable, floating_usd: float, stop_budget_usd: float) -> dict:
    closed = list(_closed(trades, now))
    today = firm.day(now)
    closed_today = math.fsum(p for _, c, p in closed if firm.day(c) == today)
    equity = firm.initial_balance_usd + math.fsum(p for _, _, p in closed) + float(floating_usd)
    return {"firm_day": today.isoformat(), "closed_today_usd": closed_today, "floating_usd": float(floating_usd),
            "equity_usd": equity, "stop_budget_usd": float(stop_budget_usd),
            "worst_day_after_stop_usd": closed_today + float(floating_usd) - float(stop_budget_usd),
            "equity_after_stop_usd": equity - float(stop_budget_usd),
            "max_loss_floor_usd": firm.initial_balance_usd - firm.max_loss_usd + firm.max_loss_buffer_usd}


def daily_gate(firm: FirmRules, *, now, trades: Iterable, floating_usd: float, stop_budget_usd: float,
               own_daily_cap_usd: float) -> tuple[Optional[str], dict]:
    """C8d.1 alone: one more full stop may not take the firm day's net past the account's own cap.
    Valid for any run on the account, however long (a day is a day)."""
    m = _account_state(firm, _naive(now), trades, floating_usd, stop_budget_usd)
    return (REASON_DAILY if m["worst_day_after_stop_usd"] < -float(own_daily_cap_usd) else None), m


def admission(firm: FirmRules, *, now, trades: Iterable, floating_usd: float, stop_budget_usd: float,
              own_daily_cap_usd: float) -> tuple[Optional[str], dict]:
    """C8d.1 then C8d.2 for one candidate trade inside ONE trial (equity counted from the trial's
    start). ``trades`` = (opened_at, closed_at, pnl_usd) of that trial so far. A run spanning many
    trials must use ``daily_gate`` instead: the overall limit belongs to one trial's balance."""
    reason, m = daily_gate(firm, now=now, trades=trades, floating_usd=floating_usd, stop_budget_usd=stop_budget_usd,
                           own_daily_cap_usd=own_daily_cap_usd)
    if reason is not None:
        return reason, m
    if m["equity_after_stop_usd"] < m["max_loss_floor_usd"]:
        return REASON_OVERALL, m
    return None, m


def trial_status(firm: FirmRules, *, now, trades: Iterable) -> Optional[str]:
    """C8d.3 / C8d.4 for one trial episode whose first trade is the first in ``trades``."""
    now = _naive(now)
    rows = [(_naive(o) if o is not None else None, _naive(c) if c is not None else None, float(p)) for o, c, p in trades]
    opens = [o for o, _, _ in rows if o is not None]
    if not opens:
        return None
    first = min(opens)
    if now >= first + timedelta(days=firm.period_calendar_days):
        return REASON_PERIOD
    days = {firm.day(o) for o in opens if o <= now}
    gain = math.fsum(p for _, c, p in rows if c is not None and c <= now)
    if gain >= firm.profit_target_usd and len(days) >= firm.min_trading_days:
        return REASON_PASSED
    return None


def _rows(trades: Iterable) -> list[tuple]:
    """Time-ordered (opened_at, closed_at, pnl_usd, worst_open_usd).

    A trade is (opened_at, closed_at, pnl_usd) or (opened_at, closed_at, pnl_usd, worst_open_usd), where
    worst_open_usd is the trade's lowest open P/L while it was open (its adverse extreme, <= 0). The firm
    counts open loss (C0.2 / C0.3), so a trade that recovered before closing can still breach. A 3-value
    trade carries no open-path information: its worst open P/L is its closed result (closed-only basis)."""
    out = []
    for t in trades:
        o, c, p = t[0], t[1], float(t[2])
        w = min(p, float(t[3])) if len(t) > 3 and t[3] is not None else p
        out.append((_naive(o), _naive(c), p, w))
    return sorted(out, key=lambda r: r[0])


def _breach(firm: FirmRules, taken: list, closed_at: datetime, *, opened_at: Optional[datetime] = None,
            worst_open_usd: Optional[float] = None) -> Optional[str]:
    """C0.2 / C0.3 for the last trade in ``taken`` (3-tuples, time-ordered).

    Open loss first: while the trade was open, equity was at worst (earlier closed P/L) + worst_open_usd.
    Its moment inside the trade is unknown (OHLC), so it is checked against the firm day it opened on AND
    the day it closed on. Then the closed result, as before."""
    if worst_open_usd is not None and worst_open_usd < 0:
        prior = taken[:-1]
        days = {firm.day(closed_at)} | ({firm.day(opened_at)} if opened_at is not None else set())
        for d in days:
            if math.fsum(x for _, cc, x in prior if firm.day(cc) == d) + worst_open_usd <= -firm.daily_loss_limit_usd:
                return "DAILY_BREACH"
        if math.fsum(x for _, _, x in prior) + worst_open_usd < -firm.max_loss_usd:
            return "OVERALL_BREACH"
    day_net = math.fsum(x for _, cc, x in taken if firm.day(cc) == firm.day(closed_at))
    if day_net <= -firm.daily_loss_limit_usd:
        return "DAILY_BREACH"
    if math.fsum(x for _, _, x in taken) < -firm.max_loss_usd:
        return "OVERALL_BREACH"
    return None


def _trial(firm: FirmRules, rows: list[tuple], *, own_daily_cap_usd: float,
           stop_budget_usd: float) -> tuple[str, list]:
    """One trial whose first trade is ``rows[0]`` (time-ordered closed trades): PASS / DAILY_BREACH /
    OVERALL_BREACH / TIMEOUT and the trades it took. TIMEOUT also covers 'the data ended first'."""
    if not rows:
        return "TIMEOUT", []
    taken = []
    end = rows[0][0] + timedelta(days=firm.period_calendar_days)
    for o, c, p, w in rows:
        if o >= end:
            break
        if trial_status(firm, now=o, trades=taken) is not None:
            break
        reason, _ = admission(firm, now=o, trades=taken, floating_usd=0.0, stop_budget_usd=stop_budget_usd,
                              own_daily_cap_usd=own_daily_cap_usd)
        if reason is not None:
            continue
        taken.append((o, c, p))
        breach = _breach(firm, taken, c, opened_at=o, worst_open_usd=w)
        if breach is not None:
            return breach, taken
        if trial_status(firm, now=c, trades=taken) == REASON_PASSED:
            return "PASS", taken
    return "TIMEOUT", taken


def replay_trials(firm: FirmRules, trades: list[tuple], *, own_daily_cap_usd: float, stop_budget_usd: float) -> dict:
    """C10.1: start one trial at each trade of a time-ordered closed-trade list and run it under the
    firm's rules plus the account's own admission (C8d.1/.2, C8d.3/.4). A trade's closed P/L counts on
    the day it closes; a trade that carries worst_open_usd (``_rows``) is also checked at that open-loss
    extreme, so a floating breach is seen. A 3-value trade is judged on its close only.

    Returns counts of PASS / DAILY_BREACH / OVERALL_BREACH / TIMEOUT over all starts and over starts
    whose full period lies inside the data, plus each trial's outcome.
    """
    rows = _rows(trades)
    if not rows:
        return {"starts": 0, "outcomes": [], "all": {}, "full_period": {}}
    last_close = max(r[1] for r in rows)
    outcomes = []
    for i, (start, _, _, _) in enumerate(rows):
        end = start + timedelta(days=firm.period_calendar_days)
        result, taken = _trial(firm, rows[i:], own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd)
        outcomes.append({"start": start.isoformat(), "result": result, "trades": len(taken),
                         "trading_days": len({firm.day(o) for o, _, _ in taken}),
                         "net_usd": round(math.fsum(x for _, _, x in taken), 2), "full_period": end <= last_close})
    def tally(items):
        out = {"PASS": 0, "DAILY_BREACH": 0, "OVERALL_BREACH": 0, "TIMEOUT": 0}
        for o in items:
            out[o["result"]] += 1
        return out
    full = [o for o in outcomes if o["full_period"]]
    return {"starts": len(outcomes), "all": tally(outcomes), "full_period_starts": len(full),
            "full_period": tally(full), "outcomes": outcomes}


PAYOUT_RULE_KEYS: tuple[str, ...] = (
    "first_reward_after_days", "then_every_days", "min_withdrawal_usd", "payout_fee_fraction",
)


@dataclass(frozen=True)
class PayoutRules:
    """C0.6 the two-step path to a payout: phase 1 target, phase 2 target, then the funded account's
    reward cycles. Read from a research account record's ``phases`` (strict: every key required).

      phase_k            a fresh trial (``_trial``) on the initial balance with that phase's target and
                         minimum trading days; the firm's loss limits are the same in every phase
      funded cycle       the first cycle ends ``first_reward_after_days`` after the funded account's
                         first trade, later ones every ``then_every_days``
      settlement         at a cycle end, profit = closed P/L since the last payout; share = profit x
                         reward_share_fraction; share >= min_withdrawal_usd -> paid = share x (1 - fee),
                         balance back to the initial (assumed: the profit is withdrawn); share below the
                         minimum -> nothing paid this cycle, the profit carries to the next
      funded breach      the firm's daily / overall limit on the funded balance ends the path
    """
    phase_targets_usd: tuple[float, ...]
    phase_min_trading_days: tuple[int, ...]
    reward_share_fraction: float
    first_reward_after_days: int
    then_every_days: int
    min_withdrawal_usd: float
    payout_fee_fraction: float

    def __post_init__(self) -> None:
        if not self.phase_targets_usd or len(self.phase_targets_usd) != len(self.phase_min_trading_days):
            raise ValueError("payout rules: one target and one minimum-day count per phase")
        if any(not (math.isfinite(float(t)) and float(t) > 0) for t in self.phase_targets_usd):
            raise ValueError("payout rules: phase targets must be > 0")
        if not 0 < float(self.reward_share_fraction) <= 1:
            raise ValueError("payout rules: reward_share_fraction must be in (0, 1]")
        if int(self.first_reward_after_days) <= 0 or int(self.then_every_days) <= 0:
            raise ValueError("payout rules: cycle lengths must be > 0 days")
        if not float(self.min_withdrawal_usd) >= 0:
            raise ValueError("payout rules: min_withdrawal_usd must be >= 0")
        if not 0 <= float(self.payout_fee_fraction) < 1:
            raise ValueError("payout rules: payout_fee_fraction must be in [0, 1)")

    @classmethod
    def from_account_record(cls, record: Mapping, firm: FirmRules, *, consumer: str) -> "PayoutRules":
        phases = record.get("phases")
        if not isinstance(phases, Mapping):
            raise ConfigKeyMissingError(["phases"], section="account record", consumer=consumer)
        names = sorted((k for k in phases if str(k).startswith("phase_")), key=lambda k: int(str(k)[6:]))
        if not names or "funded" not in phases:
            raise ConfigKeyMissingError(["phases.phase_1", "phases.funded"], section="account record", consumer=consumer)
        for n in names:
            missing = [k for k in ("profit_target_usd", "min_trading_days") if k not in phases[n]]
            if missing:
                raise ConfigKeyMissingError(missing, section=f"phases.{n}", consumer=consumer)
        funded = phases["funded"]
        missing = [k for k in PAYOUT_RULE_KEYS if k not in funded]
        if missing:
            raise ConfigKeyMissingError(missing, section="phases.funded", consumer=consumer)
        if firm.reward_share_fraction is None:
            raise ValueError(f"payout rules need firm_rules.reward_share_fraction ({consumer})")
        if float(phases[names[0]]["profit_target_usd"]) != firm.profit_target_usd:
            raise ValueError(f"phases.{names[0]} target != firm_rules.profit_target_usd ({consumer})")
        return cls(phase_targets_usd=tuple(float(phases[n]["profit_target_usd"]) for n in names),
                   phase_min_trading_days=tuple(int(phases[n]["min_trading_days"]) for n in names),
                   reward_share_fraction=float(firm.reward_share_fraction),
                   first_reward_after_days=int(funded["first_reward_after_days"]),
                   then_every_days=int(funded["then_every_days"]),
                   min_withdrawal_usd=float(funded["min_withdrawal_usd"]),
                   payout_fee_fraction=float(funded["payout_fee_fraction"]))


def _funded(firm: FirmRules, pay: PayoutRules, rows: list[tuple], *, own_daily_cap_usd: float,
            stop_budget_usd: float, data_end: datetime) -> dict:
    """The funded stage from ``rows[0]`` on (C0.6). Settles every cycle end up to ``data_end``."""
    payouts, taken, end_reason = [], [], "DATA_END"
    if not rows:
        return {"payouts": [], "end": end_reason, "unsettled_profit_usd": 0.0, "trades": 0}
    first = rows[0][0]
    cycle_end = first + timedelta(days=pay.first_reward_after_days)
    n_trades = 0

    def settle(at: datetime) -> None:
        nonlocal taken
        closed = [t for t in taken if t[1] <= at]
        profit = math.fsum(x for _, _, x in closed)
        share = max(profit, 0.0) * pay.reward_share_fraction
        row = {"cycle_end": at.isoformat(), "profit_usd": round(profit, 2), "share_usd": round(share, 2)}
        if share > 0 and share >= pay.min_withdrawal_usd:
            fee = share * pay.payout_fee_fraction
            row.update(paid_usd=round(share - fee, 2), fee_usd=round(fee, 2), status="PAID")
            taken = [t for t in taken if t[1] > at]          # profit withdrawn; open trades carry on
        else:
            row.update(paid_usd=0.0, fee_usd=0.0, status="CARRIED" if share > 0 else "NO_PROFIT")
        payouts.append(row)

    for o, c, p, w in rows:
        while cycle_end <= o:
            settle(cycle_end)
            cycle_end += timedelta(days=pay.then_every_days)
        reason, _ = admission(firm, now=o, trades=taken, floating_usd=0.0, stop_budget_usd=stop_budget_usd,
                              own_daily_cap_usd=own_daily_cap_usd)
        if reason is not None:
            continue
        taken.append((o, c, p))
        n_trades += 1
        breach = _breach(firm, taken, c, opened_at=o, worst_open_usd=w)
        if breach is not None:
            end_reason = breach
            break
    if end_reason == "DATA_END":
        while cycle_end <= data_end:
            settle(cycle_end)
            cycle_end += timedelta(days=pay.then_every_days)
    return {"payouts": payouts, "end": end_reason, "trades": n_trades,
            "unsettled_profit_usd": round(math.fsum(x for _, _, x in taken), 2) if end_reason == "DATA_END" else 0.0}


def payout_path(firm: FirmRules, pay: PayoutRules, trades: list[tuple], *, own_daily_cap_usd: float,
                stop_budget_usd: float, data_end) -> dict:
    """C0.6 one account bought at the first trade of ``trades``: phase 1 -> phase 2 -> funded cycles.
    A phase starts at the first trade opened after the previous phase's passing trade closed. A breach
    or the end of the data ends the path; ``data_end`` is the last bar the run walked."""
    from dataclasses import replace
    rows, end = _rows(trades), _naive(data_end)
    out = {"start": rows[0][0].isoformat() if rows else None, "phases": [], "funded": None, "reached_funded": False}
    i = 0
    for k, (target, days) in enumerate(zip(pay.phase_targets_usd, pay.phase_min_trading_days), start=1):
        stage = replace(firm, profit_target_usd=float(target), min_trading_days=int(days))
        result, taken = _trial(stage, rows[i:], own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd)
        out["phases"].append({"phase": k, "result": result, "trades": len(taken),
                              "passed_at": taken[-1][1].isoformat() if result == "PASS" else None})
        if result != "PASS":
            return out
        passed_at = taken[-1][1]
        while i < len(rows) and rows[i][0] < passed_at:
            i += 1
    out["reached_funded"] = True
    funded_rows = rows[i:]
    out["funded"] = _funded(firm, pay, funded_rows, own_daily_cap_usd=own_daily_cap_usd,
                            stop_budget_usd=stop_budget_usd, data_end=end)
    out["funded"]["start"] = funded_rows[0][0].isoformat() if funded_rows else None
    return out


def payout_goal(firm: FirmRules, pay: PayoutRules, trades: Iterable, *, own_daily_cap_usd: float,
                stop_budget_usd: float, data_end) -> dict:
    """C10.6 the payout goal of one trade list (owner 2026-11-24: "goal for max and min payout"; no
    trade-count gate). One path per firm day that has a trade, started at that day's first trade (one
    account bought that day). Measure-only, gates nothing.

      min_payout_pass        at least one path has a PAID cycle (share >= min_withdrawal_usd). With one
                             path per trading day this is true for almost any trade list: it is NOT a
                             pass verdict; judge a candidate by the two shares below
      min_payout_path_share  share of paths with a PAID cycle
      breach_path_share      share of paths that end in a daily or overall breach (any phase or funded)
      max_single_payout_usd  largest paid amount after fee, over all paths
      max_total_paid_usd     largest total paid by one path
      days_to_first_payout   from the path's start to its first PAID cycle (min over paths)
    """
    rows = _rows(trades)
    starts, seen = [], set()
    for idx, (o, _, _, _) in enumerate(rows):
        d = firm.day(o)
        if d not in seen:
            seen.add(d)
            starts.append(idx)
    paths = [payout_path(firm, pay, rows[s:], own_daily_cap_usd=own_daily_cap_usd,
                         stop_budget_usd=stop_budget_usd, data_end=data_end) for s in starts]
    paid = []
    for p in paths:
        cycles = [c for c in ((p["funded"] or {}).get("payouts") or []) if c["status"] == "PAID"]
        first = (datetime.fromisoformat(cycles[0]["cycle_end"]) - datetime.fromisoformat(p["start"])).days if cycles else None
        paid.append({"n_paid": len(cycles), "max_paid": max((c["paid_usd"] for c in cycles), default=0.0),
                     "total_paid": round(math.fsum(c["paid_usd"] for c in cycles), 2), "days_to_first": first})
    with_paid = [x for x in paid if x["n_paid"]]

    def _breached(p) -> bool:
        ends = [ph["result"] for ph in p["phases"]] + ([p["funded"]["end"]] if p["funded"] else [])
        return any(e in ("DAILY_BREACH", "OVERALL_BREACH") for e in ends)

    breach_paths = sum(1 for p in paths if _breached(p))
    return {
        "schema": "firm_payout_goal.v1",
        "trades": len(rows), "paths": len(paths),
        "phase_1_pass_paths": sum(1 for p in paths if p["phases"] and p["phases"][0]["result"] == "PASS"),
        "funded_paths": sum(1 for p in paths if p["reached_funded"]),
        "min_withdrawal_usd": pay.min_withdrawal_usd, "payout_fee_fraction": pay.payout_fee_fraction,
        "min_payout_pass": bool(with_paid),
        "min_payout_paths": len(with_paid),
        "min_payout_path_share": round(len(with_paid) / len(paths), 4) if paths else None,
        "breach_paths": breach_paths,
        "breach_path_share": round(breach_paths / len(paths), 4) if paths else None,
        "paid_cycles_max": max((x["n_paid"] for x in paid), default=0),
        "days_to_first_payout_min": min((x["days_to_first"] for x in with_paid), default=None),
        "max_single_payout_usd": max((x["max_paid"] for x in paid), default=0.0),
        "max_total_paid_usd": max((x["total_paid"] for x in paid), default=0.0),
        "paths_detail": paths,
        "note": "research figure; open loss is seen only for trades that carry worst_open_usd; payout cycle is "
                "the account record's assumed option; no economic claim",
    }


def simulate_pass(firm: FirmRules, *, win_rate: float, win_usd: float, loss_usd: float, trades_per_day: int,
                  trading_days: int, own_daily_cap_usd: float, stop_budget_usd: float, runs: int, seed: int) -> dict:
    """C10.2: share of simulated trials that PASS / breach / time out, for independent trades with a
    fixed win rate and fixed win/loss sizes, ``trades_per_day`` attempts on each of ``trading_days``
    days. The same rules as ``replay_trials``: C8d.1 skips an attempt when one more stop would pass the
    own daily cap; C8d.2 skips it when equity after a stop would fall under the floor; a trial passes
    at +target with at least ``min_trading_days`` days traded; a day's net at or under -daily limit or
    equity under initial - max loss is a breach. Deterministic for a given ``seed``.
    """
    import random
    if not 0.0 <= win_rate <= 1.0 or win_usd <= 0 or loss_usd <= 0 or trades_per_day < 1 or trading_days < 1 or runs < 1:
        raise ValueError("simulate_pass: win_rate in [0, 1], positive sizes, >= 1 trade a day, day and run counts")
    rnd = random.Random(seed)
    floor = firm.initial_balance_usd - firm.max_loss_usd + firm.max_loss_buffer_usd
    out = {"PASS": 0, "DAILY_BREACH": 0, "OVERALL_BREACH": 0, "TIMEOUT": 0}
    for _ in range(runs):
        equity, days_traded, result = firm.initial_balance_usd, 0, "TIMEOUT"
        for _day in range(trading_days):
            day_net, traded = 0.0, False
            for _k in range(trades_per_day):
                if day_net - stop_budget_usd < -own_daily_cap_usd or equity - stop_budget_usd < floor:
                    break
                x = win_usd if rnd.random() < win_rate else -loss_usd
                day_net += x
                equity += x
                traded = True
                if day_net <= -firm.daily_loss_limit_usd:
                    result = "DAILY_BREACH"
                    break
                if equity < firm.initial_balance_usd - firm.max_loss_usd:
                    result = "OVERALL_BREACH"
                    break
                if equity - firm.initial_balance_usd >= firm.profit_target_usd and days_traded + 1 >= firm.min_trading_days:
                    result = "PASS"
                    break
            days_traded += int(traded)
            if result != "TIMEOUT":
                break
        out[result] += 1
    return {"runs": runs, "seed": seed, "counts": out, "share": {k: v / runs for k, v in out.items()}}


def account_limits_usd(capital_management: Mapping, gate_config: Mapping, *, consumer: str) -> Optional[dict]:
    """The active account's firm rules with its own limits in the firm's currency, or None when the
    account declares no firm rules. ONE place computes them, for every rail:
      own_daily_cap_usd = capital x max_daily_loss_pct / 100 / rate   (the account's value, else the gate's)
      stop_budget_usd   = AccountRules.max_sl_inr / rate              (one full stop, all-in)
    Raises when the account's own settings break the firm's rules (``FirmRules.check_account``)."""
    from core.position_sizing import AccountRules
    firm = FirmRules.from_capital_management(capital_management, consumer=consumer)
    if firm is None:
        return None
    rules = AccountRules.from_capital_management(capital_management, consumer=consumer)
    rate = float(capital_management["usd_to_inr_rate"])
    if not (math.isfinite(rate) and rate > 0):
        raise ValueError(f"capital_management.usd_to_inr_rate must be > 0 ({consumer})")
    cap_usd = rules.capital_inr * rules.gate_limit("max_daily_loss_pct", gate_config) / 100.0 / rate
    stop_usd = rules.max_sl_inr / rate
    problems = firm.check_account(capital_inr=rules.capital_inr, usd_inr_rate=rate, own_daily_cap_usd=cap_usd,
                                  stop_budget_usd=stop_usd)
    if problems:
        raise ValueError("Account settings break the firm rules: " + "; ".join(problems))
    return {"firm": firm, "account_id": rules.account_id, "usd_inr_rate": rate,
            "own_daily_cap_usd": cap_usd, "stop_budget_usd": stop_usd}


def goal_row(firm: FirmRules, trades: Iterable, *, own_daily_cap_usd: float, stop_budget_usd: float,
             span_start, span_end) -> dict:
    """C10.5: what one finished ledger says about the firm's goal. Measure-only: it gates nothing.

    ``trades`` = (opened_at, closed_at, pnl_usd) of the run's closed trades; ``span_start`` / ``span_end``
    = the first and last bar the run walked (calendar time, so weekends count, as they do in the firm's
    period). States, from the ledger alone:
      trades_per_period   closed trades x period_calendar_days / span days
      win_rate            share of closed trades with pnl > 0
      avg_win_usd, avg_loss_usd, breakeven_win_rate = avg_loss / (avg_win + avg_loss)
      replay              C10.1 (``replay_trials``): one trial started at each trade, with the gates
    A run shorter than one period has no full-period window; the row then says so instead of a share."""
    trades = [t for t in trades if t[0] is not None and t[1] is not None]
    full_rows = _rows(trades)
    rows = [(o, c, p) for o, c, p, _ in full_rows]
    span_days = None
    if span_start is not None and span_end is not None:
        span_days = (_naive(span_end) - _naive(span_start)).total_seconds() / 86400.0
    wins = [p for _, _, p in rows if p > 0]
    losses = [-p for _, _, p in rows if p <= 0]
    avg_win = math.fsum(wins) / len(wins) if wins else None
    avg_loss = math.fsum(losses) / len(losses) if losses else None
    replay = replay_trials(firm, full_rows, own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd)
    # Firm-style drawdown (C0.3 basis): loss from the STARTING balance, not from a moving peak, at the
    # closed equity and at each trade's open-loss extreme. Whole run, not one trial.
    equity, low_closed, low_open = 0.0, 0.0, 0.0
    for _, _, p, w in sorted(full_rows, key=lambda r: r[1]):
        low_open = min(low_open, equity + w)
        equity += p
        low_closed = min(low_closed, equity)
    has_open_path = any(len(t) > 3 and t[3] is not None for t in trades)
    # A window is fully observed when its whole period lies inside the bars the run walked.
    # ``replay_trials`` only knows the last trade's close, so with the run's own end known the
    # full-period set is re-counted against it (a quiet tail after the last trade still counts).
    full = {"PASS": 0, "DAILY_BREACH": 0, "OVERALL_BREACH": 0, "TIMEOUT": 0}
    if span_end is not None:
        data_end, period = _naive(span_end), timedelta(days=firm.period_calendar_days)
        observed = [o for o in replay.get("outcomes", []) if _naive(o["start"]) + period <= data_end]
    else:
        observed = [o for o in replay.get("outcomes", []) if o["full_period"]]
    for o in observed:
        full[o["result"]] += 1
    full_starts = len(observed)
    return {
        "schema": "firm_goal_row.v1",
        "firm": firm.firm, "program": firm.program,
        "target_usd": firm.profit_target_usd, "min_trading_days": firm.min_trading_days,
        "period_calendar_days": firm.period_calendar_days,
        "own_daily_cap_usd": round(float(own_daily_cap_usd), 2), "stop_budget_usd": round(float(stop_budget_usd), 2),
        "span_days": None if span_days is None else round(span_days, 2),
        "trades_closed": len(rows),
        "trades_per_period": (round(len(rows) * firm.period_calendar_days / span_days, 3)
                              if span_days and span_days > 0 else None),
        "trading_days": len({firm.day(o) for o, _, _ in rows}),
        "win_rate": round(len(wins) / len(rows), 4) if rows else None,
        "avg_win_usd": None if avg_win is None else round(avg_win, 2),
        "avg_loss_usd": None if avg_loss is None else round(avg_loss, 2),
        "breakeven_win_rate": (round(avg_loss / (avg_win + avg_loss), 4)
                               if avg_win is not None and avg_loss is not None and avg_win + avg_loss > 0 else None),
        "net_usd": round(math.fsum(p for _, _, p in rows), 2),
        "static_drawdown_usd": {"closed": round(-low_closed, 2),
                                "with_open_loss": round(-low_open, 2) if has_open_path else None,
                                "max_loss_usd": firm.max_loss_usd,
                                "basis": "loss from the starting balance (firm C0.3), whole run; with_open_loss "
                                         "adds each trade's worst open P/L"},
        "replay": {"basis": "one trial started at each closed trade; windows with the full period inside the run; "
                            + ("open loss checked at each trade's adverse extreme" if has_open_path
                               else "closed results only"),
                   "starts": int(replay.get("starts") or 0), "full_period_starts": full_starts,
                   "full_period": dict(full),
                   "pass_share": round(full.get("PASS", 0) / full_starts, 4) if full_starts else None},
        "note": ("research figure; the run's own ledger is not stopped at the max-loss floor (a run spans many "
                 "trials), so pass / breach come from the trial replay; no economic claim"),
    }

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
Trial policy (``TrialPolicy``, 2026-12-20 review FN-01/02/03/07): ``LEGACY_POLICY`` (the default) keeps
every replay exactly as before, so registered findings reproduce. The ``firm_legal`` policy in the account
record models what the firm allows a trader to do: lock a reached target with minimum-lot filler trades,
trade smaller near the max-loss floor (STUCK below ``min_risk_usd``), sum the open loss of overlapping
trades, and breach the daily limit only when it is exceeded (FundedNext: "must not exceed").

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
REASON_STUCK = "firm_max_loss_room_below_min_risk"

TRIAL_POLICY_KEYS: tuple[str, ...] = (
    "target_lock_fillers", "filler_pnl_usd", "size_down_near_floor", "min_risk_usd",
    "sum_overlapping_open_loss", "daily_limit_strict", "loss_overshoot_multiple",
)


@dataclass(frozen=True)
class TrialPolicy:
    """How a replay lets the trader act inside the firm's rules (review 2026-12-20, FN-01/02/03/07).

      target_lock_fillers        once closed gain >= target with too few trading days, place one minimum-lot
                                 trade (P/L ``filler_pnl_usd``) on each next open firm day instead of taking
                                 more full-risk trades (FundedNext: a 0.01-lot trade counts as a trading day)
      size_down_near_floor       risk = min(stop budget, daily room, max-loss room); below ``min_risk_usd`` the
                                 trade is refused, and a trial with no open trade left ends STUCK
      sum_overlapping_open_loss  a trade's open-loss check adds the worst open P/L of every trade open beside it
                                 (conservative: the extremes may not coincide); admission counts their stops
      daily_limit_strict         daily breach only when the day's loss EXCEEDS the limit (``<``, as C0.3 already is);
                                 both limits compared in whole cents, so landing exactly on a limit is never a breach
      loss_overshoot_multiple    (size-down policies) a loss can exceed its stop budget (swap, gap, slippage): each
                                 room is divided by this multiple before sizing, so a loss of up to multiple x risk
                                 still fits. 1.0 = size to the full room (2026-12-21 re-run: breaches doubled)
    """
    name: str
    target_lock_fillers: bool
    filler_pnl_usd: float
    size_down_near_floor: bool
    min_risk_usd: float
    sum_overlapping_open_loss: bool
    daily_limit_strict: bool
    loss_overshoot_multiple: float = 1.0

    def __post_init__(self) -> None:
        for k in ("target_lock_fillers", "size_down_near_floor", "sum_overlapping_open_loss", "daily_limit_strict"):
            if not isinstance(getattr(self, k), bool):
                raise ValueError(f"trial policy {self.name}: {k} must be true or false")
        if not (math.isfinite(float(self.filler_pnl_usd)) and float(self.filler_pnl_usd) <= 0):
            raise ValueError(f"trial policy {self.name}: filler_pnl_usd must be finite and <= 0")
        if not (math.isfinite(float(self.min_risk_usd)) and float(self.min_risk_usd) >= 0):
            raise ValueError(f"trial policy {self.name}: min_risk_usd must be >= 0")
        if not (math.isfinite(float(self.loss_overshoot_multiple)) and float(self.loss_overshoot_multiple) >= 1.0):
            raise ValueError(f"trial policy {self.name}: loss_overshoot_multiple must be >= 1")

    @classmethod
    def from_account_record(cls, record: Mapping, name: str, *, consumer: str) -> "TrialPolicy":
        """The named policy of a research account record's ``trial_policies`` (strict: every key)."""
        policies = record.get("trial_policies")
        if not isinstance(policies, Mapping) or name not in policies:
            raise ConfigKeyMissingError([f"trial_policies.{name}"], section="account record", consumer=consumer)
        raw = policies[name]
        missing = [k for k in TRIAL_POLICY_KEYS if k not in raw]
        if missing:
            raise ConfigKeyMissingError(missing, section=f"trial_policies.{name}", consumer=consumer)
        unknown = sorted(k for k in raw if not str(k).startswith("_") and k not in TRIAL_POLICY_KEYS)
        if unknown:
            raise ValueError(f"trial_policies.{name}: unknown key(s) {unknown} ({consumer})")
        return cls(name=str(name), target_lock_fillers=raw["target_lock_fillers"],
                   filler_pnl_usd=float(raw["filler_pnl_usd"]), size_down_near_floor=raw["size_down_near_floor"],
                   min_risk_usd=float(raw["min_risk_usd"]), sum_overlapping_open_loss=raw["sum_overlapping_open_loss"],
                   daily_limit_strict=raw["daily_limit_strict"],
                   loss_overshoot_multiple=float(raw["loss_overshoot_multiple"]))


# The behaviour every replay had before the 2026-12-20 review; the default, so registered findings reproduce.
LEGACY_POLICY = TrialPolicy(name="legacy", target_lock_fillers=False, filler_pnl_usd=0.0, size_down_near_floor=False,
                            min_risk_usd=0.0, sum_overlapping_open_loss=False, daily_limit_strict=False)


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
            worst_open_usd: Optional[float] = None, policy: TrialPolicy = LEGACY_POLICY,
            concurrent_worst_usd: float = 0.0) -> Optional[str]:
    """C0.2 / C0.3 for the last trade in ``taken`` (3-tuples, time-ordered).

    Open loss first: while the trade was open, equity was at worst (earlier closed P/L) + worst_open_usd.
    Its moment inside the trade is unknown (OHLC), so it is checked against the firm day it opened on AND
    the day it closed on. Then the closed result, as before.

    With ``policy.sum_overlapping_open_loss`` the open-loss check counts only trades closed before this one
    opened as realised, and adds ``concurrent_worst_usd`` (the worst open P/L of the trades open beside it).

    With ``policy.daily_limit_strict`` both limits are compared in whole cents (account money is in cents):
    a size-down trade stopped out exactly at the limit lands ON it, and float error of ~1e-12 would otherwise
    call that a breach (2026-12-21 re-run: 64 of 69 overall breaches were over by < $0.000001)."""
    cents = (lambda v: round(v, 2)) if policy.daily_limit_strict else (lambda v: v)
    daily_hit = ((lambda v: cents(v) < -firm.daily_loss_limit_usd) if policy.daily_limit_strict
                 else (lambda v: v <= -firm.daily_loss_limit_usd))
    if worst_open_usd is not None and (worst_open_usd < 0 or concurrent_worst_usd < 0):
        prior = taken[:-1]
        if policy.sum_overlapping_open_loss and opened_at is not None:
            prior = [t for t in prior if t[1] <= opened_at]
        extreme = min(worst_open_usd, 0.0) + min(concurrent_worst_usd, 0.0)
        days = {firm.day(closed_at)} | ({firm.day(opened_at)} if opened_at is not None else set())
        for d in days:
            if daily_hit(math.fsum(x for _, cc, x in prior if firm.day(cc) == d) + extreme):
                return "DAILY_BREACH"
        if cents(math.fsum(x for _, _, x in prior) + extreme) < -firm.max_loss_usd:
            return "OVERALL_BREACH"
    day_net = math.fsum(x for _, cc, x in taken if firm.day(cc) == firm.day(closed_at))
    if daily_hit(day_net):
        return "DAILY_BREACH"
    if cents(math.fsum(x for _, _, x in taken)) < -firm.max_loss_usd:
        return "OVERALL_BREACH"
    return None


def _fillers(firm: FirmRules, taken: list, after: datetime, pnl_usd: float) -> list:
    """FN-01: one minimum-lot trade on each next open firm day until ``min_trading_days`` hold, starting
    after ``after`` (the close that reached the target). Each opens one hour after the first moment of its
    firm day that this 24-hour step finds, and closes one minute later. ASSUMED timing: the earliest day."""
    from features.market_calendar import get_calendar
    closed = set(getattr(get_calendar(firm.day_calendar).closures, "closed_weekdays", ()) or ())
    days = {firm.day(o) for o, _, _ in taken}
    out, t = [], after
    while len(days) + len(out) < firm.min_trading_days:
        t = t + timedelta(hours=24)
        d = firm.day(t)
        if d in days or d.weekday() in closed or any(firm.day(o) == d for o, _, _ in out):
            continue
        out.append((t, t + timedelta(minutes=1), float(pnl_usd)))
    return out


def _sized(firm: FirmRules, m: dict, *, own_daily_cap_usd: float, stop_budget_usd: float,
           policy: TrialPolicy) -> Optional[float]:
    """FN-02: the risk the trade may carry under ``policy.size_down_near_floor`` (None = refused): the
    smaller of the stop budget, the room to the own daily cap and the room to the max-loss floor, each room
    divided by ``policy.loss_overshoot_multiple`` (a loss may run past its stop budget). The smallest risk
    worth taking is ``_least_risk``: ``min_risk_usd``, never above the stop budget itself, so it only refuses a
    trade that sizing down near a limit has shrunk, not a plan that risks less than ``min_risk_usd`` a trade."""
    k = float(policy.loss_overshoot_multiple)
    daily_room = m["closed_today_usd"] + m["floating_usd"] + float(own_daily_cap_usd)
    overall_room = m["equity_usd"] - m["max_loss_floor_usd"]
    risk = min(float(stop_budget_usd), daily_room / k, overall_room / k)
    return risk if risk >= _least_risk(policy, stop_budget_usd) and risk > 0 else None


def _least_risk(policy: TrialPolicy, stop_budget_usd: float) -> float:
    return min(float(policy.min_risk_usd), float(stop_budget_usd))


def _admit(firm: FirmRules, o: datetime, taken: list, risks: list, *, own_daily_cap_usd: float,
           stop_budget_usd: float, policy: TrialPolicy) -> tuple[Optional[str], float]:
    """Admission of a candidate opening at ``o`` under ``policy``: (refusal reason or None, risk scale).
    Overlap-aware policies count each still-open trade at its full stop as floating loss (its real floating
    P/L at ``o`` is not in the ledger, and using its worst would read the future)."""
    floating = 0.0
    if policy.sum_overlapping_open_loss:
        floating = -math.fsum(r for (oo, cc, _), r in zip(taken, risks) if oo <= o < cc)
    reason, m = admission(firm, now=o, trades=taken, floating_usd=floating, stop_budget_usd=stop_budget_usd,
                          own_daily_cap_usd=own_daily_cap_usd)
    if not policy.size_down_near_floor:
        return reason, (1.0 if reason is None else 0.0)
    # Size-down policies size every trade (also ones the full-stop gates admit): with a loss_overshoot_multiple
    # above 1 a full stop can fit the gates and still leave too little room for a loss past its budget.
    risk = _sized(firm, m, own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd, policy=policy)
    if risk is None:
        k = float(policy.loss_overshoot_multiple)
        floor_short = (m["equity_usd"] - m["max_loss_floor_usd"]) / k < max(_least_risk(policy, stop_budget_usd), 1e-9)
        return (REASON_STUCK if floor_short else REASON_DAILY), 0.0
    return None, risk / float(stop_budget_usd)


def _concurrent_worst(taken: list, worsts: list, o: datetime, c: datetime) -> float:
    """Sum of the worst open P/L of earlier taken trades whose open interval overlaps [o, c)."""
    return math.fsum(w for (oo, cc, _), w in zip(taken[:-1], worsts[:-1]) if oo < c and cc > o)


def _trial(firm: FirmRules, rows: list[tuple], *, own_daily_cap_usd: float,
           stop_budget_usd: float, policy: TrialPolicy = LEGACY_POLICY) -> tuple[str, list]:
    """One trial whose first trade is ``rows[0]`` (time-ordered closed trades): PASS / DAILY_BREACH /
    OVERALL_BREACH / TIMEOUT (and STUCK under a size-down policy) and the trades it took. TIMEOUT also
    covers 'the data ended first'. With ``LEGACY_POLICY`` the result is the pre-2026-12-20 replay."""
    if not rows:
        return "TIMEOUT", []
    taken, risks, worsts = [], [], []
    end = rows[0][0] + timedelta(days=firm.period_calendar_days)
    for o, c, p, w in rows:
        if o >= end:
            break
        if trial_status(firm, now=o, trades=taken) is not None:
            break
        reason, scale = _admit(firm, o, taken, risks, own_daily_cap_usd=own_daily_cap_usd,
                               stop_budget_usd=stop_budget_usd, policy=policy)
        if reason is not None:
            if reason == REASON_STUCK and not any(cc > o for _, cc, _ in taken):
                return "STUCK", taken
            continue
        p, w = p * scale, w * scale
        taken.append((o, c, p))
        risks.append(float(stop_budget_usd) * scale)
        worsts.append(min(w, p))
        concurrent = _concurrent_worst(taken, worsts, o, c) if policy.sum_overlapping_open_loss else 0.0
        breach = _breach(firm, taken, c, opened_at=o, worst_open_usd=w, policy=policy,
                         concurrent_worst_usd=concurrent)
        if breach is not None:
            return breach, taken
        if trial_status(firm, now=c, trades=taken) == REASON_PASSED:
            return "PASS", taken
        if policy.target_lock_fillers:
            gain = math.fsum(x for _, cc, x in taken if cc <= c)
            if gain >= firm.profit_target_usd and not any(cc > c for _, cc, _ in taken):
                fill = _fillers(firm, taken, c, policy.filler_pnl_usd)
                taken.extend(fill)
                if trial_status(firm, now=taken[-1][1], trades=taken) == REASON_PASSED:
                    return "PASS", taken
    return "TIMEOUT", taken


def replay_trials(firm: FirmRules, trades: list[tuple], *, own_daily_cap_usd: float, stop_budget_usd: float,
                  policy: TrialPolicy = LEGACY_POLICY) -> dict:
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
        result, taken = _trial(firm, rows[i:], own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd,
                               policy=policy)
        outcomes.append({"start": start.isoformat(), "result": result, "trades": len(taken),
                         "trading_days": len({firm.day(o) for o, _, _ in taken}),
                         "net_usd": round(math.fsum(x for _, _, x in taken), 2), "full_period": end <= last_close})
    def tally(items):
        out = {"PASS": 0, "DAILY_BREACH": 0, "OVERALL_BREACH": 0, "TIMEOUT": 0}
        if policy.size_down_near_floor:
            out["STUCK"] = 0
        for o in items:
            out[o["result"]] += 1
        return out
    full = [o for o in outcomes if o["full_period"]]
    return {"starts": len(outcomes), "all": tally(outcomes), "full_period_starts": len(full),
            "full_period": tally(full), "outcomes": outcomes, "policy": policy.name}


PAYOUT_RULE_KEYS: tuple[str, ...] = (
    "first_reward_after_days", "then_every_days", "min_withdrawal_usd", "payout_fee_fraction",
)
PAYOUT_OPTIONS: tuple[str, ...] = ("21_days", "three_day", "on_demand")
# Keys of one entry of ``phases.funded.payout_options`` (strict per option) and of the money view.
PAYOUT_OPTION_KEYS: dict[str, tuple[str, ...]] = {
    "21_days": ("reward_share_fraction", "first_reward_after_days", "then_every_days"),
    "three_day": ("reward_share_fraction", "profitable_days_required", "profitable_day_min_fraction"),
    "on_demand": ("reward_share_fraction", "min_growth_fraction", "best_day_max_fraction"),
}
MONEY_KEYS: tuple[str, ...] = ("challenge_fee_usd", "fee_refunded_with_first_reward")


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
    # FN-06 (review 2026-12-20). Defaults keep every existing PayoutRules unchanged.
    option: str = "21_days"                           # 21_days | three_day | on_demand
    min_growth_fraction: Optional[float] = None       # on_demand: profit >= this x initial balance
    best_day_max_fraction: Optional[float] = None     # on_demand: best day < this x profit
    profitable_days_required: Optional[int] = None    # three_day: this many days, each >= the next key
    profitable_day_min_fraction: Optional[float] = None
    challenge_fee_usd: Optional[float] = None         # money view; None = not declared, no money view
    fee_refunded_with_first_reward: Optional[bool] = None

    def __post_init__(self) -> None:
        if self.option not in PAYOUT_OPTIONS:
            raise ValueError(f"payout rules: option must be one of {PAYOUT_OPTIONS}")
        if self.option == "on_demand" and (self.min_growth_fraction is None or self.best_day_max_fraction is None):
            raise ValueError("payout rules: on_demand needs min_growth_fraction and best_day_max_fraction")
        if self.option == "three_day" and (self.profitable_days_required is None
                                           or self.profitable_day_min_fraction is None):
            raise ValueError("payout rules: three_day needs profitable_days_required and profitable_day_min_fraction")
        if (self.challenge_fee_usd is None) != (self.fee_refunded_with_first_reward is None):
            raise ValueError("payout rules: challenge_fee_usd and fee_refunded_with_first_reward go together")
        if self.challenge_fee_usd is not None and not float(self.challenge_fee_usd) >= 0:
            raise ValueError("payout rules: challenge_fee_usd must be >= 0")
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
    def from_account_record(cls, record: Mapping, firm: FirmRules, *, consumer: str,
                            option: Optional[str] = None) -> "PayoutRules":
        """The record's payout rules. ``option`` None = the record's assumed 21-day cycle from
        ``phases.funded`` (as before); a name = that entry of ``phases.funded.payout_options`` (strict).
        The money view (``phases.money``) is read when declared, strictly."""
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
        money = {}
        if "money" in phases:
            missing = [k for k in MONEY_KEYS if k not in phases["money"]]
            if missing:
                raise ConfigKeyMissingError(missing, section="phases.money", consumer=consumer)
            money = {"challenge_fee_usd": float(phases["money"]["challenge_fee_usd"]),
                     "fee_refunded_with_first_reward": bool(phases["money"]["fee_refunded_with_first_reward"])}
        base = dict(phase_targets_usd=tuple(float(phases[n]["profit_target_usd"]) for n in names),
                    phase_min_trading_days=tuple(int(phases[n]["min_trading_days"]) for n in names),
                    reward_share_fraction=float(firm.reward_share_fraction),
                    first_reward_after_days=int(funded["first_reward_after_days"]),
                    then_every_days=int(funded["then_every_days"]),
                    min_withdrawal_usd=float(funded["min_withdrawal_usd"]),
                    payout_fee_fraction=float(funded["payout_fee_fraction"]), **money)
        if option is None:
            return cls(**base)
        options = funded.get("payout_options")
        if option not in PAYOUT_OPTIONS:
            raise ValueError(f"payout option {option!r} is not one of {PAYOUT_OPTIONS} ({consumer})")
        if not isinstance(options, Mapping) or option not in options:
            raise ConfigKeyMissingError([f"payout_options.{option}"], section="phases.funded", consumer=consumer)
        raw = options[option]
        missing = [k for k in PAYOUT_OPTION_KEYS[option] if k not in raw]
        if missing:
            raise ConfigKeyMissingError(missing, section=f"phases.funded.payout_options.{option}", consumer=consumer)
        base.update(option=option, reward_share_fraction=float(raw["reward_share_fraction"]))
        if option == "21_days":
            base.update(first_reward_after_days=int(raw["first_reward_after_days"]),
                        then_every_days=int(raw["then_every_days"]))
        elif option == "three_day":
            base.update(profitable_days_required=int(raw["profitable_days_required"]),
                        profitable_day_min_fraction=float(raw["profitable_day_min_fraction"]))
        else:
            base.update(min_growth_fraction=float(raw["min_growth_fraction"]),
                        best_day_max_fraction=float(raw["best_day_max_fraction"]))
        return cls(**base)


def _funded(firm: FirmRules, pay: PayoutRules, rows: list[tuple], *, own_daily_cap_usd: float,
            stop_budget_usd: float, data_end: datetime, policy: TrialPolicy = LEGACY_POLICY) -> dict:
    """The funded stage from ``rows[0]`` on (C0.6). 21_days: settles every cycle end up to ``data_end``.
    on_demand / three_day (FN-06): checked at each trade close, paid as soon as the option's condition holds
    (ASSUMED: the trader requests at the first eligible close; a three_day day counts at the close that
    lifts it to the minimum, before the day has ended)."""
    payouts, taken, end_reason = [], [], "DATA_END"
    risks, worsts = [], []
    if not rows:
        return {"payouts": [], "end": end_reason, "unsettled_profit_usd": 0.0, "trades": 0}
    first = rows[0][0]
    cycle_end = first + timedelta(days=pay.first_reward_after_days)
    n_trades = 0
    initial = firm.initial_balance_usd

    def pay_out(at: datetime, closed: list, profit: float) -> bool:
        nonlocal taken, risks, worsts
        share = max(profit, 0.0) * pay.reward_share_fraction
        row = {"cycle_end": at.isoformat(), "profit_usd": round(profit, 2), "share_usd": round(share, 2)}
        paid = share > 0 and share >= pay.min_withdrawal_usd
        if paid:
            fee = share * pay.payout_fee_fraction
            row.update(paid_usd=round(share - fee, 2), fee_usd=round(fee, 2), status="PAID")
            keep = [i for i, t in enumerate(taken) if t[1] > at]          # profit withdrawn; open trades carry on
            taken, risks, worsts = [taken[i] for i in keep], [risks[i] for i in keep], [worsts[i] for i in keep]
        else:
            row.update(paid_usd=0.0, fee_usd=0.0, status="CARRIED" if share > 0 else "NO_PROFIT")
        payouts.append(row)
        return paid

    def settle(at: datetime) -> None:
        closed = [t for t in taken if t[1] <= at]
        pay_out(at, closed, math.fsum(x for _, _, x in closed))

    def on_close(at: datetime) -> None:
        closed = [t for t in taken if t[1] <= at]
        profit = math.fsum(x for _, _, x in closed)
        by_day: dict = {}
        for _, cc, x in closed:
            by_day[firm.day(cc)] = by_day.get(firm.day(cc), 0.0) + x
        if pay.option == "on_demand":
            ok = (profit >= float(pay.min_growth_fraction) * initial
                  and max(by_day.values(), default=0.0) < float(pay.best_day_max_fraction) * profit)
        else:
            good = sum(1 for v in by_day.values() if v >= float(pay.profitable_day_min_fraction) * initial)
            ok = profit > 0 and good >= int(pay.profitable_days_required)
        if ok:
            pay_out(at, closed, profit)

    for o, c, p, w in rows:
        if pay.option == "21_days":
            while cycle_end <= o:
                settle(cycle_end)
                cycle_end += timedelta(days=pay.then_every_days)
        reason, scale = _admit(firm, o, taken, risks, own_daily_cap_usd=own_daily_cap_usd,
                               stop_budget_usd=stop_budget_usd, policy=policy)
        if reason is not None:
            if reason == REASON_STUCK and not any(cc > o for _, cc, _ in taken):
                end_reason = "STUCK"
                break
            continue
        p, w = p * scale, w * scale
        taken.append((o, c, p))
        risks.append(float(stop_budget_usd) * scale)
        worsts.append(min(w, p))
        n_trades += 1
        concurrent = _concurrent_worst(taken, worsts, o, c) if policy.sum_overlapping_open_loss else 0.0
        breach = _breach(firm, taken, c, opened_at=o, worst_open_usd=w, policy=policy,
                         concurrent_worst_usd=concurrent)
        if breach is not None:
            end_reason = breach
            break
        if pay.option != "21_days":
            on_close(c)
    if end_reason == "DATA_END" and pay.option == "21_days":
        while cycle_end <= data_end:
            settle(cycle_end)
            cycle_end += timedelta(days=pay.then_every_days)
    return {"payouts": payouts, "end": end_reason, "trades": n_trades,
            "unsettled_profit_usd": round(math.fsum(x for _, _, x in taken), 2) if end_reason == "DATA_END" else 0.0}


def payout_path(firm: FirmRules, pay: PayoutRules, trades: list[tuple], *, own_daily_cap_usd: float,
                stop_budget_usd: float, data_end, policy: TrialPolicy = LEGACY_POLICY) -> dict:
    """C0.6 one account bought at the first trade of ``trades``: phase 1 -> phase 2 -> funded cycles.
    A phase starts at the first trade opened after the previous phase's passing trade closed. A breach
    or the end of the data ends the path; ``data_end`` is the last bar the run walked."""
    from dataclasses import replace
    rows, end = _rows(trades), _naive(data_end)
    out = {"start": rows[0][0].isoformat() if rows else None, "phases": [], "funded": None, "reached_funded": False}
    i = 0
    for k, (target, days) in enumerate(zip(pay.phase_targets_usd, pay.phase_min_trading_days), start=1):
        stage = replace(firm, profit_target_usd=float(target), min_trading_days=int(days))
        result, taken = _trial(stage, rows[i:], own_daily_cap_usd=own_daily_cap_usd, stop_budget_usd=stop_budget_usd,
                               policy=policy)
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
                            stop_budget_usd=stop_budget_usd, data_end=end, policy=policy)
    out["funded"]["start"] = funded_rows[0][0].isoformat() if funded_rows else None
    return out


def payout_goal(firm: FirmRules, pay: PayoutRules, trades: Iterable, *, own_daily_cap_usd: float,
                stop_budget_usd: float, data_end, policy: TrialPolicy = LEGACY_POLICY) -> dict:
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
      money (FN-06, only when the payout rules declare ``challenge_fee_usd``): each path is one purchase;
        net_cash_usd = total paid - fee (+ fee back with the first paid reward when refunded);
        expected_net_per_attempt_usd = its mean over paths; net_positive_path_share. Resets are not modelled.
    """
    rows = _rows(trades)
    starts, seen = [], set()
    for idx, (o, _, _, _) in enumerate(rows):
        d = firm.day(o)
        if d not in seen:
            seen.add(d)
            starts.append(idx)
    paths = [payout_path(firm, pay, rows[s:], own_daily_cap_usd=own_daily_cap_usd,
                         stop_budget_usd=stop_budget_usd, data_end=data_end, policy=policy) for s in starts]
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

    def _stuck(p) -> bool:
        ends = [ph["result"] for ph in p["phases"]] + ([p["funded"]["end"]] if p["funded"] else [])
        return "STUCK" in ends

    money = {}
    if pay.challenge_fee_usd is not None:
        fee = float(pay.challenge_fee_usd)
        net = [x["total_paid"] - fee + (fee if pay.fee_refunded_with_first_reward and x["n_paid"] else 0.0)
               for x in paid]
        money = {"challenge_fee_usd": fee, "fee_refunded_with_first_reward": pay.fee_refunded_with_first_reward,
                 "expected_net_per_attempt_usd": round(math.fsum(net) / len(net), 2) if net else None,
                 "net_positive_path_share": round(sum(1 for v in net if v > 0) / len(net), 4) if net else None}
    breach_paths = sum(1 for p in paths if _breached(p))
    return {
        "payout_option": pay.option, "trial_policy": policy.name,
        "stuck_paths": sum(1 for p in paths if _stuck(p)),
        **money,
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

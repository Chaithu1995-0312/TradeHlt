"""
position_sizing.py
==================
CANONICAL NAMING:
  ``size_trade_lots`` (THIS FILE) = THE SIZING BRIDGE. The ONE place where a risk
  budget expressed in the account's DEPOSIT CURRENCY (INR — user lock 2026-09-30)
  becomes a broker-legal LOT size. Ultron's ``final_position_size``, the live hook's
  ``position_size_hint`` and the backtest ``CapitalCurve`` all call it, so the three
  rails cannot disagree in units.

Why this module exists (D11, verified 2026-09-30)
-------------------------------------------------
Before this module the size was ``risk_usd / |entry - sl|`` — INSTRUMENT UNITS
(ounces for XAUUSD) — and that number was handed to MT5 as ``lot_size`` with no
contract conversion, on an account whose deposit currency is INR:

  * ``src/core/ultron_risk_gate.py`` Check 7 produced it (``final_position_size``),
  * ``src/runtime/live_engine_hook.py:1114`` produced a second copy for
    ``position_size_hint``,
  * ``src/runtime/backtest_v2.py`` ``CapitalCurve`` booked ``price_move × units``
    into an INR-labelled capital curve (implicitly 1 USD = 1 INR).

XAUUSD's broker contract is **100 oz per lot** (measured: the repo's own MT5 cost
calibration records ``contract_size: 100.0``), so every emitted size was ~100x
oversized, and the only thing bounding it was ``MT5Bridge``'s ``lot_max`` clamp.

Contract
--------
``size_trade_lots`` is deliberately arithmetic-only: it takes every broker fact as an
argument and returns ``(lots, None)`` or ``(None, reason)``. It performs NO price
arithmetic (no ``abs(entry - sl)``) and reads NO config — callers resolve the declared
values (instrument spec + USD/INR rate) and pass the stop distance in.

Broker facts are declared in the top-level ``instrument_specs`` config section
(parallel to ``capital_management``); the USD/INR rate is REUSED from the already
declared ``capital_management.usd_to_inr_rate`` — never re-declared here.

Rounding policy: FLOOR, never round. A size below the broker minimum is a REJECT with
reason ``size_below_min_lot`` (user decision 2026-09-30), never a rounded-up risk.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from config_layer.strict_config import ConfigKeyMissingError

__all__ = [
    "ACCOUNT_KEYS",
    "AccountRules",
    "INSTRUMENT_SPEC_KEYS",
    "NET_TARGET_KEYS",
    "NetTargetPolicy",
    "REASON_NET_TARGET_BELOW_MIN",
    "REASON_NET_TARGET_UNPRICED",
    "REASON_SIZE_BELOW_MIN_LOT",
    "evaluate_net_target",
    "net_profit_at_target_inr",
    "target_exit_round_trip_cost_per_unit",
    "SPEC_SECTION",
    "USD_INR_RATE_KEY",
    "USD_INR_RATE_SECTION",
    "floor_to_lot_step",
    "has_instrument_spec",
    "instrument_spec",
    "legacy_oz_size_units",
    "size_trade_lots",
    "usd_quote_pnl_inr",
]

#: Reject reason for a risk budget that cannot buy the broker's minimum lot.
REASON_SIZE_BELOW_MIN_LOT = "size_below_min_lot"

#: The four broker facts every instrument spec must declare.
INSTRUMENT_SPEC_KEYS: tuple[str, ...] = (
    "contract_size",   # units (oz for metals, base-currency units for FX) per lot
    "lot_step",        # broker volume step
    "lot_min",         # broker minimum volume
    "lot_max",         # broker maximum volume
)

#: Where the spec lives / where the rate is REUSED from (never re-declared).
SPEC_SECTION = "instrument_specs"
USD_INR_RATE_SECTION = "capital_management"
USD_INR_RATE_KEY = "usd_to_inr_rate"


def floor_to_lot_step(lots: float, lot_step: float) -> float:
    """Largest multiple of ``lot_step`` that does not exceed ``lots``.

    The broker's volume grid is a floor, never a round: 0.0299 lots at a 0.01 step is
    0.02 lots, NOT 0.03. ``math.floor`` (not ``round``) is load-bearing — ``round``
    would round half-away-from-zero and could risk MORE than the budget.
    """
    return math.floor(lots / lot_step) * lot_step


def size_trade_lots(
    risk_capital_inr: float,
    usd_inr_rate: float,
    price_risk_distance: float,
    contract_size: float,
    lot_step: float,
    lot_min: float,
    lot_max: float,
) -> tuple[float | None, str | None]:
    """Convert an INR risk budget into a broker-legal LOT size.

    Parameters
    ----------
    risk_capital_inr : float
        Risk budget in the account's DEPOSIT currency (INR). Callers compute it as
        ``balance_inr × risk_percent / 100`` (Ultron, live hook) or
        ``CapitalCurve.current_risk_amount`` (backtest).
    usd_inr_rate : float
        Declared ``capital_management.usd_to_inr_rate``. XAUUSD is USD-quoted, so the
        risk budget must be converted before it faces a USD price distance.
    price_risk_distance : float
        ``|entry - stop_loss|`` in PRICE units, computed BY THE CALLER (this module
        performs no price arithmetic).
    contract_size : float
        Units of the instrument per 1.00 lot (XAUUSD: 100 oz).
    lot_step, lot_min, lot_max : float
        Broker volume grid, minimum and maximum.

    Returns
    -------
    (lots, None)   on success — ``lots`` is already on the broker's step grid and
                   clamped to ``lot_max``.
    (None, reason) when the risk budget cannot buy ``lot_min``; the caller REJECTS the
                   trade (reason ``size_below_min_lot``). Callers must never substitute
                   a default size.

    Preconditions (owned by the CALLERS' guards)
    -------------------------------------------
    Positive ``usd_inr_rate``, ``price_risk_distance``, ``contract_size`` and
    ``lot_step``. Ultron rejects ``risk_per_unit == 0`` in its Check 6; the live hook
    guards ``risk_dist > 0``; the spec values come from the declared
    ``instrument_specs`` section. Kept out of this function on purpose so that the
    sizing math has exactly two outcomes.
    """
    risk_usd = risk_capital_inr / usd_inr_rate
    size_units = risk_usd / price_risk_distance
    lots = floor_to_lot_step(size_units / contract_size, lot_step)
    if lots < lot_min:
        return (None, REASON_SIZE_BELOW_MIN_LOT)
    return (min(lots, lot_max), None)


def instrument_spec(
    instrument_specs: Mapping | None,
    instrument: str,
    *,
    consumer: str = "position_sizing",
) -> dict[str, Any]:
    """STRICT: the declared broker spec for ``instrument``.

    Raises ``ConfigKeyMissingError`` — naming the exact key — when the section is
    absent, the instrument is undeclared, or one of :data:`INSTRUMENT_SPEC_KEYS` is
    missing. There is no default table and no fallback: an undeclared instrument fails
    closed on the live rail, or takes the explicitly-stamped legacy path on the
    backtest rail.
    """
    if not isinstance(instrument_specs, Mapping) or instrument not in instrument_specs:
        raise ConfigKeyMissingError(
            [instrument or "<instrument>"],
            section=SPEC_SECTION, consumer=consumer,
        )
    spec = instrument_specs[instrument]
    if not isinstance(spec, Mapping):
        raise TypeError(
            f"{SPEC_SECTION}.{instrument} must be a mapping, got {type(spec).__name__}"
        )
    missing = [k for k in INSTRUMENT_SPEC_KEYS if k not in spec]
    if missing:
        raise ConfigKeyMissingError(
            [f"{instrument}.{k}" for k in missing], section=SPEC_SECTION, consumer=consumer,
        )
    return {k: spec[k] for k in INSTRUMENT_SPEC_KEYS}


def has_instrument_spec(instrument_specs: Mapping | None, instrument: str) -> bool:
    """True when a COMPLETE spec is declared for ``instrument``.

    Used by the backtest rail to choose its basis explicitly and loudly: a declared
    instrument sizes in lots on an INR-money curve; an undeclared one keeps the pre-D11
    ounce math and is stamped ``legacy_oz`` (decision 2026-09-30, option B).
    """
    try:
        instrument_spec(instrument_specs, instrument, consumer="has_instrument_spec")
    except (ConfigKeyMissingError, TypeError):
        return False
    return True


def legacy_oz_size_units(risk_capital_inr: float, price_risk_distance: float) -> float:
    """The PRE-D11 sizing math, retained ONLY for the backtest rail.

    ``risk_amount / price_distance`` in instrument units, booked into an INR-labelled
    curve as if 1 USD = 1 INR. This is the defect F-110 describes; it survives here
    only so that instruments with no declared ``instrument_specs`` entry keep producing
    byte-identical ledgers instead of silently changing basis. The backtest stamps
    ``sizing_basis: "legacy_oz"`` on the run and logs a WARNING.

    NEVER call this from the live rail.
    """
    return risk_capital_inr / price_risk_distance


def usd_quote_pnl_inr(
    price_move_usd_per_unit: float,
    contract_size: float,
    lots: float,
    usd_inr_rate: float,
) -> float:
    """INR money from a USD-quoted price move.

    ``USD/unit × units/lot × lots × INR/USD``. One identity, one place: the live rail
    and the backtest rail derive money the same way, so a booked P&L can never again be
    ounces × dollars labelled INR.

    Applies to USD-QUOTED instruments (XAUUSD, and the USD-quoted FX majors). A
    non-USD-quoted pair (USDJPY/USDCHF/USDCAD) would need ITS quote currency's INR rate
    — declared nowhere — so those instruments must not be routed here.
    """
    return price_move_usd_per_unit * contract_size * lots * usd_inr_rate


# ─────────────────────────────────────────────────────────────────────────────
# ACCOUNT RULES (user decision 2026-10-21: per-account selection, stop budget from
# max_sl_fraction_of_trade — replaces the risk_pct / risk_percent keys)
# ─────────────────────────────────────────────────────────────────────────────
#   K       = capital_management.accounts[active_account].total_capital_inr
#   I       = per_trade_investment_pct · K                (money invested per trade)
#   SL_max  = max_sl_fraction_of_trade · I                (INR lost at the stop)
#   SL_max / K = per_trade_investment_pct · max_sl_fraction_of_trade
# K is the account's declared starting capital (no compounding), as in the account rules.

#: capital_management keys the account rules read (strict, no defaults).
ACCOUNT_KEYS: tuple[str, ...] = (
    "active_account",
    "accounts",
    "per_trade_investment_pct",
    "max_sl_fraction_of_trade",
)


@dataclass(frozen=True)
class AccountRules:
    """The selected account and its per-trade investment / stop budget."""

    account_id: str
    capital_inr: float                    # K
    per_trade_investment_fraction: float  # I / K (0.1)
    max_sl_fraction_of_trade: float       # SL_max / I (0.3)

    def __post_init__(self) -> None:
        if not self.capital_inr > 0:
            raise ValueError(f"AccountRules: account {self.account_id!r} capital must be > 0")
        for name in ("per_trade_investment_fraction", "max_sl_fraction_of_trade"):
            v = float(getattr(self, name))
            if not 0.0 < v <= 1.0:
                raise ValueError(f"AccountRules.{name} must be in (0, 1], got {v}")

    @classmethod
    def from_capital_management(cls, capital_management: Mapping, *, consumer: str) -> "AccountRules":
        """STRICT read; a missing key or an undeclared account raises, never a default."""
        missing = [k for k in ACCOUNT_KEYS if k not in capital_management]
        if missing:
            raise ConfigKeyMissingError(missing, section="capital_management", consumer=consumer)
        account_id = str(capital_management["active_account"])
        accounts = capital_management["accounts"]
        if not isinstance(accounts, Mapping) or account_id not in accounts:
            raise ConfigKeyMissingError([f"accounts.{account_id}"], section="capital_management",
                                        consumer=consumer)
        account = accounts[account_id]
        if "total_capital_inr" not in account:
            raise ConfigKeyMissingError([f"accounts.{account_id}.total_capital_inr"],
                                        section="capital_management", consumer=consumer)
        return cls(
            account_id=account_id,
            capital_inr=float(account["total_capital_inr"]),
            per_trade_investment_fraction=float(capital_management["per_trade_investment_pct"]),
            max_sl_fraction_of_trade=float(capital_management["max_sl_fraction_of_trade"]),
        )

    @property
    def investment_inr(self) -> float:
        """I = per_trade_investment_pct · K."""
        return self.capital_inr * self.per_trade_investment_fraction

    @property
    def max_sl_inr(self) -> float:
        """SL_max = max_sl_fraction_of_trade · I (INR lost when the stop fills)."""
        return self.investment_inr * self.max_sl_fraction_of_trade

    @property
    def max_sl_fraction_of_capital(self) -> float:
        """SL_max / K, as a FRACTION (0.03 = 3 percent)."""
        return self.per_trade_investment_fraction * self.max_sl_fraction_of_trade


# ─────────────────────────────────────────────────────────────────────────────
# MINIMUM NET TARGET (user account rules, 2026-10-17)
# ─────────────────────────────────────────────────────────────────────────────
# Rule: a trade's TP2 profit, after round-trip trading costs and tax, must be at least
# `min_net_target_fraction_of_trade` of the money invested in the trade, where the
# investment is `per_trade_investment_pct` of the account capital. With the declared
# values (10% invested, 30% target, 31.2% tax) a 1 lakh account needs >= 3,000 INR net,
# i.e. ~4,360 INR gross plus costs. Tax is charged per winning trade (conservative: real
# tax is yearly on net profit). A trade whose cost or contract is not declared is
# REJECTED ("net_target_unpriced"), never passed unchecked.

#: Reject reasons.
REASON_NET_TARGET_BELOW_MIN = "net_target_below_min"
REASON_NET_TARGET_UNPRICED = "net_target_unpriced"

#: capital_management keys the policy reads (strict, no defaults).
NET_TARGET_KEYS: tuple[str, ...] = (
    "net_target_check_enabled",
    "per_trade_investment_pct",
    "min_net_target_fraction_of_trade",
    "tax_rate_on_profit",
)

#: Where an instrument's measured round-trip cost is declared: instrument_specs.<SYM>.<key>.
ROUND_TRIP_COST_KEY = "round_trip_cost"

#: The exit this rule judges: a take-profit (limit) exit — no stop slippage is charged.
_TARGET_EXIT_KIND = "TP_HIT"


@dataclass(frozen=True)
class NetTargetPolicy:
    """The three declared fractions of the minimum-net-target rule."""

    per_trade_investment_fraction: float   # share of capital invested per trade (0.1)
    min_net_target_fraction_of_trade: float  # required net profit / investment (0.3)
    tax_rate_on_profit: float               # tax on a positive profit (0.312)

    def __post_init__(self) -> None:
        for name in ("per_trade_investment_fraction", "min_net_target_fraction_of_trade",
                     "tax_rate_on_profit"):
            v = float(getattr(self, name))
            if not 0.0 <= v < 1.0:
                raise ValueError(f"NetTargetPolicy.{name} must be in [0, 1), got {v}")

    @classmethod
    def from_capital_management(
        cls, capital_management: Mapping, *, consumer: str,
    ) -> "NetTargetPolicy | None":
        """STRICT read of the ``capital_management`` section.

        Returns None when ``net_target_check_enabled`` is false (rule declared off; the other
        keys are then not needed). A missing key raises ``ConfigKeyMissingError`` naming it —
        never a default.
        """
        if NET_TARGET_KEYS[0] not in capital_management:
            raise ConfigKeyMissingError([NET_TARGET_KEYS[0]], section="capital_management",
                                        consumer=consumer)
        if not bool(capital_management[NET_TARGET_KEYS[0]]):
            return None
        missing = [k for k in NET_TARGET_KEYS if k not in capital_management]
        if missing:
            raise ConfigKeyMissingError(missing, section="capital_management", consumer=consumer)
        return cls(
            per_trade_investment_fraction=float(capital_management["per_trade_investment_pct"]),
            min_net_target_fraction_of_trade=float(
                capital_management["min_net_target_fraction_of_trade"]),
            tax_rate_on_profit=float(capital_management["tax_rate_on_profit"]),
        )

    def min_net_target_inr(self, capital_inr: float) -> float:
        """Required net profit in INR for an account of ``capital_inr``."""
        return capital_inr * self.per_trade_investment_fraction * self.min_net_target_fraction_of_trade


def target_exit_round_trip_cost_per_unit(
    instrument_specs: Mapping | None, instrument: str, *, consumer: str,
) -> float:
    """Measured round-trip cost (price units per unit traded) of a trade closed at its target.

    Priced by the ONE cost authority, ``research.costs.ComponentCostModel.cost_price``
    (entry: half spread + commission + entry slippage; target exit: half spread +
    commission), built from ``instrument_specs.<SYM>.round_trip_cost``. Raises
    ``ConfigKeyMissingError`` when the block is not declared, ``KeyError`` when it is
    incomplete, ``UnmeasuredCostError`` when its status is not MEASURED.
    """
    from research.costs import ComponentCostModel  # lazy: keeps core import-light

    if not isinstance(instrument_specs, Mapping) or instrument not in instrument_specs \
            or not isinstance(instrument_specs[instrument], Mapping) \
            or ROUND_TRIP_COST_KEY not in instrument_specs[instrument]:
        raise ConfigKeyMissingError(
            [f"{instrument or '<instrument>'}.{ROUND_TRIP_COST_KEY}"],
            section=SPEC_SECTION, consumer=consumer,
        )
    model = ComponentCostModel.from_spec_block(
        dict(instrument_specs[instrument][ROUND_TRIP_COST_KEY]), instrument=instrument,
    )
    return model.cost_price(exit_kind=_TARGET_EXIT_KIND)


def net_profit_at_target_inr(
    *,
    target_move_per_unit: float,
    round_trip_cost_per_unit: float,
    contract_size: float,
    lots: float,
    usd_inr_rate: float,
    tax_rate: float,
) -> float:
    """INR profit kept from a target exit: (move - cost) in money, then tax on a positive result.

    A non-positive pre-tax result is returned as is (no tax on a loss).
    """
    pre_tax = usd_quote_pnl_inr(
        target_move_per_unit - round_trip_cost_per_unit, contract_size, lots, usd_inr_rate,
    )
    return pre_tax * (1.0 - tax_rate) if pre_tax > 0 else pre_tax


def evaluate_net_target(
    policy: NetTargetPolicy,
    *,
    instrument_specs: Mapping | None,
    instrument: str,
    entry: float,
    target: float,
    lots: float,
    capital_inr: float,
    usd_inr_rate: float,
    consumer: str,
) -> tuple[bool, str | None, dict[str, float]]:
    """Does the trade's target clear the minimum net target?

    Returns ``(passed, reason, detail)``. ``reason`` is None on a pass,
    ``net_target_below_min`` when the priced net is short, or
    ``net_target_unpriced:<cause>`` when the contract or cost is not declared (fail closed).
    ``detail`` carries net_inr / min_net_target_inr / round_trip_cost_per_unit when priced.
    """
    from research.costs import UnmeasuredCostError

    try:
        spec = instrument_spec(instrument_specs, instrument, consumer=consumer)
        cost = target_exit_round_trip_cost_per_unit(instrument_specs, instrument, consumer=consumer)
    except ConfigKeyMissingError as exc:
        keys = ",".join(getattr(exc, "missing", ()) or ()) or instrument
        return False, f"{REASON_NET_TARGET_UNPRICED}:config_key_missing:{keys}", {}
    except (KeyError, TypeError) as exc:
        return False, f"{REASON_NET_TARGET_UNPRICED}:incomplete_spec:{exc}", {}
    except UnmeasuredCostError:
        return False, f"{REASON_NET_TARGET_UNPRICED}:cost_not_measured", {}
    net = net_profit_at_target_inr(
        target_move_per_unit=abs(target - entry),
        round_trip_cost_per_unit=cost,
        contract_size=float(spec["contract_size"]),
        lots=lots,
        usd_inr_rate=usd_inr_rate,
        tax_rate=policy.tax_rate_on_profit,
    )
    need = policy.min_net_target_inr(capital_inr)
    detail = {"net_inr": net, "min_net_target_inr": need, "round_trip_cost_per_unit": cost}
    if net >= need:
        return True, None, detail
    return False, REASON_NET_TARGET_BELOW_MIN, detail


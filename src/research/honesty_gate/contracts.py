"""contracts.py — what a backtest must declare before it runs, and what it must report after.

Pydantic turns each of these mistakes into an error instead of something to remember: entering on the
signal candle's close, leaving a cost out, uneven risk per trade, hidden stop/target ties, and not
saying how many rules were tried.

A declaration alone proves nothing, so the engine backs the ones it can: it is the only place that
fills entries, and `walk_forward.check_no_lookahead` re-runs the signals on cut-off data.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from execution.primitives.costs import MEASURED, ComponentCostModel

MIN_SLIPPAGE_BPS = 0.5        # below this a market or stop fill is unrealistically good
MAX_RISK_DEVIATION = 0.01     # risk per trade must stay within 1% of the target
MAX_HOLD_HOURS = 48
BPS = 10_000.0

TIMEFRAME_MINUTES = {"M15": 15, "M30": 30, "H1": 60, "H4": 240}


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    @property
    def fingerprint(self) -> str:
        text = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


class CostModel(Contract):
    """Every cost is required; none has a default. All are magnitudes: positive means you pay."""

    spread_bps: float = Field(gt=0, description="full bid/ask gap; half is paid on each leg")
    slippage_bps: float = Field(ge=0, description="per market or stop fill; a target is a limit order and pays none")
    commission_per_lot: float = Field(ge=0, description="account currency per lot, per leg")
    contract_size: float = Field(gt=0, description="units in one lot (100 oz for gold)")
    swap_long_per_night: float = Field(ge=0, description="price units per unit per night; enter a credit as 0")
    swap_short_per_night: float = Field(ge=0)
    triple_swap_weekday: Optional[int] = Field(ge=0, le=6, description="0 = Monday; None if no night counts three times")
    source: str = Field(min_length=1, description="where these numbers come from")

    @model_validator(mode="after")
    def _slippage_is_realistic(self):
        if self.slippage_bps < MIN_SLIPPAGE_BPS:
            raise ValueError(f"slippage_bps < {MIN_SLIPPAGE_BPS} is unrealistically optimistic")
        return self

    def at_price(self, price: float, instrument: str, slippage_bps: Optional[float] = None) -> ComponentCostModel:
        """The repository's own cost model (SEM-015) at this price, so cost is charged in one place only."""
        slip = (self.slippage_bps if slippage_bps is None else slippage_bps) / BPS * price
        return ComponentCostModel(
            half_spread=self.spread_bps / BPS * price / 2, commission=self.commission_per_lot / self.contract_size,
            entry_slippage=slip, stop_slippage=slip,
            swap_long_per_night=-self.swap_long_per_night, swap_short_per_night=-self.swap_short_per_night,
            instrument=instrument, source=self.source, status=MEASURED,
            swap_triple_weekday=self.triple_swap_weekday,
            swap_triple_multiplier=1.0 if self.triple_swap_weekday is None else 3.0)


class SizingPlan(Contract):
    risk_per_trade_currency: float = Field(gt=0)
    unit_step: Optional[float] = Field(gt=0, description="smallest tradable size in units; None = fractional sizes")

    def size_for(self, stop_distance: float) -> "PositionSizing":
        size = self.risk_per_trade_currency / stop_distance
        if self.unit_step is not None:
            size = int(size / self.unit_step + 1e-9) * self.unit_step    # round down, never up
        return PositionSizing(risk_per_trade_currency=self.risk_per_trade_currency, size=size,
                              actual_risk=size * stop_distance)


class PositionSizing(Contract):
    """One trade's size. Refuses a trade whose risk is not the target risk."""

    risk_per_trade_currency: float = Field(gt=0)
    size: float = Field(gt=0)
    actual_risk: float = Field(gt=0)

    @property
    def risk_ratio(self) -> float:
        return self.actual_risk / self.risk_per_trade_currency

    @model_validator(mode="after")
    def _risk_must_match_target(self):
        if abs(self.risk_ratio - 1) > MAX_RISK_DEVIATION:
            raise ValueError(f"actual_risk {self.actual_risk:.2f} deviates more than {MAX_RISK_DEVIATION:.0%} "
                             f"from target {self.risk_per_trade_currency:.2f}")
        return self


class SessionFilter(Contract):
    """Which signal candles may trade, by the candle's opening time in UTC."""

    excluded_hours_utc: tuple[int, ...]
    excluded_weekdays: tuple[int, ...] = Field(description="0 = Monday")
    max_hold_candles: int = Field(ge=1)

    @field_validator("excluded_hours_utc", "excluded_weekdays")
    @classmethod
    def _known_values(cls, value, info):
        top = 23 if info.field_name == "excluded_hours_utc" else 6
        if len(set(value)) != len(value) or any(not 0 <= v <= top for v in value):
            raise ValueError(f"values must be unique and within 0..{top}")
        if len(value) == top + 1:
            raise ValueError("everything is excluded")
        return tuple(sorted(value))

    def allows(self, opened: datetime) -> bool:
        return opened.hour not in self.excluded_hours_utc and opened.weekday() not in self.excluded_weekdays


class SearchRecord(Contract):
    """How the rule was found. The significance test cannot be read without it."""

    rules_tried_total: int = Field(ge=1, description="every rule ever scored on this data, dropped ones included")
    rule_frozen_at: Optional[datetime] = Field(description="UTC time after which nothing changed; None = not frozen")

    @field_validator("rule_frozen_at")
    @classmethod
    def _aware(cls, value):
        if value is not None and value.utcoffset() is None:
            raise ValueError("rule_frozen_at needs a timezone")
        return value


class WalkForwardPlan(Contract):
    n_splits: int = Field(ge=2)
    test_candles: int = Field(ge=1, description="candles in each test fold")
    min_train_trades: int = Field(ge=20, description="a rule with fewer training trades cannot be picked")


class BacktestInput(Contract):
    strategy_id: str = Field(min_length=1)
    instrument: str = Field(min_length=1)
    timeframe: Literal["M15", "M30", "H1", "H4"]
    calendar: str = Field(min_length=1, description="market calendar for swap nights, e.g. fx_metals")
    entry_offset: Literal[1] = Field(description="Entry is at the OPEN of signal candle + 1. Never 0.")
    costs: CostModel
    sizing: SizingPlan
    session: SessionFilter
    search: SearchRecord
    walk_forward: WalkForwardPlan

    @model_validator(mode="before")
    @classmethod
    def _reject_lookahead(cls, data):
        if isinstance(data, dict) and data.get("entry_offset") == 0:
            raise ValueError("entry_offset=0 means 'enter at the signal candle's close', a price that is only known "
                             "once it has passed. Use entry_offset=1.")
        return data

    @model_validator(mode="after")
    def _hold_is_bounded(self):
        hours = self.session.max_hold_candles * TIMEFRAME_MINUTES[self.timeframe] / 60
        if hours > MAX_HOLD_HOURS:
            raise ValueError(f"max_hold_candles is {hours:g} hours on {self.timeframe}; the limit is {MAX_HOLD_HOURS}")
        return self


class Trade(Contract):
    fold: int
    rule: str
    direction: Literal["long", "short"]
    signal_at: datetime
    entry_at: datetime
    exit_at: datetime
    entry: float = Field(gt=0)
    stop_distance: float = Field(gt=0)
    exit_kind: Literal["SL_HIT", "TP_HIT", "TIMEOUT"]
    gross_r: float = Field(description="stop first when one candle touches both levels")
    optimistic_gross_r: float = Field(description="target first in that case; otherwise equal to gross_r")
    optimistic_exit_kind: Literal["SL_HIT", "TP_HIT", "TIMEOUT"]
    ambiguous: bool
    swap_nights: float = Field(ge=0)
    risk_ratio: float = Field(gt=0, description="actual risk / target risk")

    @model_validator(mode="after")
    def _entry_is_after_signal(self):
        if not self.signal_at < self.entry_at <= self.exit_at:
            raise ValueError("a trade must enter after its signal candle opened and exit no earlier than it entered")
        return self


class Bucket(Contract):
    trades: int
    mean_r: float
    total_r: float


class Significance(Contract):
    """All None when there are too few trades or weeks to compute them.

    ci_low and ci_high are the two-sided BACKTEST interval. They are not the one-sided bound of any
    pre-registered forward test, which has its own looks, z values and standard error.
    """

    ci_low: Optional[float]
    ci_high: Optional[float]
    ttest_p: Optional[float]
    deflated_sharpe: Optional[float]
    weeks: int
    rules_counted: int = Field(ge=1)


class BacktestOutput(Contract):
    n_trades: int = Field(ge=1)
    tie_rule: Literal["conservative"] = "conservative"
    mean_r: float = Field(description="after costs, stop first on a tie")
    conservative_mean_r: float
    optimistic_mean_r: Optional[float]
    ambiguous_bar_count: int = Field(ge=0)
    risk_constancy_std: float = Field(ge=0)
    risk_ratio_mean: float = Field(gt=0)
    breakeven_slippage_bps: Optional[float] = Field(description="None: loses even with no slippage")
    exits: dict[str, int]
    by_hour_utc: dict[int, Bucket]
    significance: Significance

    @model_validator(mode="after")
    def _ambiguity_must_be_visible(self):
        if self.ambiguous_bar_count > 0 and self.optimistic_mean_r is None:
            raise ValueError("ambiguous candles present but no optimistic comparison")
        if self.mean_r != self.conservative_mean_r:
            raise ValueError("mean_r must be the conservative result")
        return self

    @model_validator(mode="after")
    def _risk_must_be_constant(self):
        # The spread alone would miss a run that risks twice the target on every trade.
        if self.risk_constancy_std > MAX_RISK_DEVIATION or abs(self.risk_ratio_mean - 1) > MAX_RISK_DEVIATION:
            raise ValueError(f"risk not constant: std={self.risk_constancy_std}, mean ratio={self.risk_ratio_mean}")
        return self


class Fold(Contract):
    fold: int
    train_from: datetime
    train_to: datetime
    test_from: datetime
    test_to: datetime
    picked: Optional[str] = Field(description="None: no rule had enough training trades")
    is_trades: int
    is_mean_r: Optional[float]
    oos_trades: int
    oos_mean_r: Optional[float]


class Evidence(Contract):
    """The record of one run. `gate.judge` recomputes the numbers from `trades`; it never trusts `output`."""

    schema_version: Literal[1] = 1
    input: BacktestInput
    corpus_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    code_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    candidate_rules: int = Field(ge=1)
    lookahead_checks: int = Field(ge=0)
    unfinished_trades: int = Field(ge=0, description="still open when the data ended; not counted")
    folds: tuple[Fold, ...]
    trades: tuple[Trade, ...]
    output: Optional[BacktestOutput] = Field(description="None when the test folds had no trades")

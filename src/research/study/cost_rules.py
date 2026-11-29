"""Research cost rules: the per-trade cost limits a config version may declare for the research walk.

Owner 2026-11-28 ("build rules A and B into a new research version", scope "Research walk only"). The
rules are read from the version's ``research_cost_rules`` section; a version without that section
declares no cost rules and its walk is unchanged (optional section, as ``crt_transition_timing``).
Consumers: ``research.state_entry.walk.walk_all`` (``cost_rules=``) via ``research.study.stack_walk``.
Never read by the backtest engine, ``UltronRiskGate`` or the live rail.

  FM-335 entry_cost_r          round trip of a stop exit, in R: (entry leg + stop exit leg) / R0. Known at
                               entry (the exit is not), and the largest same-session round trip, so the
                               refusal never depends on how the trade ends.
  FM-336 bars_before_rollover  forward bars a trade may hold before it would cross more than
                               ``max_rollovers_held`` market-day rollovers (``rollover_weekdays``, the
                               ledger's rule, on the same bar timestamps the walk charges swap on).

Rule B refuses an entry with FM-335 > ``max_entry_cost_r``. Rule A walks at most FM-336 bars; a trade
still open there is closed at that bar's close as a market order (``EXIT_CAUSE_ROLLOVER``).
Evidence: HtmlArtifacts/rules_216_275_validation_20261127.html#cost-check (scratch, training windows).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

SECTION = "research_cost_rules"
EXIT_CAUSE_ROLLOVER = "ROLLOVER_CAP"
EXIT_CAUSE_WALK = "WALK"
_KEYS = ("max_entry_cost_r", "max_rollovers_held")


@dataclass(frozen=True)
class CostRules:
    max_entry_cost_r: float
    max_rollovers_held: int
    version: str

    @classmethod
    def from_section(cls, section: dict, *, version: str) -> "CostRules":
        from config_layer.strict_config import ConfigKeyMissingError

        missing = [k for k in _KEYS if k not in section]
        if missing:
            raise ConfigKeyMissingError(missing, section=SECTION, consumer="research.study.cost_rules",
                                        version=version)
        cap = float(section["max_entry_cost_r"])
        n = section["max_rollovers_held"]
        if not (cap > 0):
            raise ValueError(f"{SECTION}.max_entry_cost_r must be > 0 (got {cap!r}, version {version})")
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError(f"{SECTION}.max_rollovers_held must be an int >= 0 (got {n!r}, version {version})")
        return cls(max_entry_cost_r=cap, max_rollovers_held=n, version=version)

    @classmethod
    def for_version(cls, version: Optional[str]) -> Optional["CostRules"]:
        """The version's cost rules, or None when the version declares no ``research_cost_rules``."""
        from config_layer.production_config import PROD_VERSION, get_full_config_dict

        v = version or PROD_VERSION
        data = get_full_config_dict(v)
        return cls.from_section(data[SECTION], version=v) if SECTION in data else None


def entry_cost_r(cost_model, risk_distance: float) -> float:
    """FM-335: (entry leg + stop exit leg) / R0, price units per unit traded over the initial risk."""
    from execution.primitives.costs import EXIT_ORDER_STOP

    if not (risk_distance > 0):
        raise ValueError(f"entry_cost_r: non-positive risk_distance ({risk_distance})")
    return (cost_model.entry_leg_price() + cost_model.exit_leg_price(EXIT_ORDER_STOP)) / risk_distance


def capped_close_cost_r(cost_model, risk_distance: float) -> float:
    """Round trip of a rule-A close (market exit at a bar close), in R: (entry leg + market exit leg) / R0."""
    from execution.primitives.costs import EXIT_ORDER_MARKET

    return (cost_model.entry_leg_price() + cost_model.exit_leg_price(EXIT_ORDER_MARKET)) / risk_distance


def bars_before_rollover(calendar, bars: Sequence, entry_row: int, horizon: int, max_rollovers: int) -> int:
    """FM-336: the largest k <= horizon such that bars entry_row+1 .. entry_row+k cross at most
    ``max_rollovers`` rollovers from the entry bar (timestamps as the walk's swap charge uses them).
    0 = the first forward bar already crosses one: no trade can be held under the rule."""
    from features.market_calendar import rollover_weekdays

    t0 = bars[entry_row].timestamp
    k = 0
    for j in range(1, horizon + 1):
        if entry_row + j >= len(bars):
            break
        if len(rollover_weekdays(calendar, t0, bars[entry_row + j].timestamp)) > max_rollovers:
            break
        k = j
    return k

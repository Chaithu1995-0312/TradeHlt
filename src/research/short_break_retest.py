"""SEM-040: frozen SHORT break/retest research, explicit quote/close event phases.

Research custom path. Does not call CRT formation, fusion, Ultron or the live rail.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import hashlib
import json
import math
from pathlib import Path

from config_layer.crt_engine_v2 import Candle, Direction, RangeDetector
from config_layer.reviewed_lifecycle import ReviewedExecution
from core.execution_costs import ComponentCostModel
from core.position_sizing import size_trade_lots, usd_quote_pnl_inr
from features.candle_math import body_size
from features.calendar_periods import period_key
from features.parent_candle import ParentCandleBuilder

SEMANTIC_ID = "SEM-040"
STRATEGY_ID = "SBR-XAUUSD-M15-V1"
SPEC_HASH = "1b4cee3194929a7f15b4c9ff936ac78f1b8d019816175aea921475411366593c"
FREEZE_HASH = "25e957b78008ba2c1fbc55c7b6d20fd4ad54a659c8377951ea9f0666cfba146c"
BAR = timedelta(minutes=15)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frozen_package(root):
    """Verify every pinned declaration before interpreting any strategy setting."""
    folder = Path(root) / "docs/research/short-break-retest-v1"
    if sha256(folder / "freeze.json") != FREEZE_HASH:
        raise ValueError("freeze hash drift")
    freeze = json.loads((folder / "freeze.json").read_text(encoding="utf-8"))
    for name, expected in freeze["frozen_files"].items():
        if sha256(Path(root) / name) != expected:
            raise ValueError("frozen declaration hash drift: " + name)
    spec = json.loads((folder / "specification.json").read_text(encoding="utf-8"))
    plan = json.loads((folder / "validation-plan.json").read_text(encoding="utf-8"))
    if spec["strategy_id"] != STRATEGY_ID or sha256(folder / "specification.json") != SPEC_HASH:
        raise ValueError("strategy identity drift")
    return spec, plan


@dataclass(frozen=True)
class Episode:
    setup_id: str
    parent_at: datetime
    break_at: datetime
    level: float


@dataclass(frozen=True)
class Order:
    episode: Episode
    signal_at: datetime
    available_at: datetime
    stop: float
    atr: float
    body: float


@dataclass(frozen=True)
class Position:
    order: Order
    entry_at: datetime
    entry: float
    bid: float
    stop: float
    target: float
    lots: float
    risk_budget_inr: float
    ordinary_loss_price: float
    planned_exposure_inr: float


class ShortBreakRetest:
    """Streaming executable projection of the immutable v1 declaration.

    on_quote accepts only time and Bid. on_close is the first HLC consumer.
    Calls must alternate, including warmup. Open-position bars cannot form setups.
    """
    def __init__(self, spec, cost_scenario, account, arm, start, end, grace_end):
        if arm not in {"SBR", "NO_TOUCH_CONTROL"}:
            raise ValueError("undeclared arm")
        if not start < end <= grace_end:
            raise ValueError("invalid scoring/grace window")
        self.spec, self.scenario, self.account, self.arm = deepcopy((spec, cost_scenario, account, arm))
        self.start, self.end, self.grace_end = start, end, grace_end
        self.risk = spec["risk"]
        self.capital = float(account["capital"])
        self.cost = ComponentCostModel(
            half_spread=cost_scenario["spread"] / 2,
            commission=cost_scenario["commission_per_side"],
            entry_slippage=cost_scenario["entry_slip"],
            stop_slippage=cost_scenario["stop_slip"],
            swap_long_per_night=spec["cost"]["swap_long"],
            swap_short_per_night=spec["cost"]["swap_short"],
            instrument=spec["instrument"], source=spec["cost"]["reference"] + "#declared_scenario_proxy",
            status="MEASURED", entry_slippage_basis="PROXY_FROM_STOP")
        self.cost._require_usable()
        self.market_slip = cost_scenario["market_exit_slip"]
        self.carry_reserve = spec["cost"]["carry_reserve"]
        self.declaration = {"swap_triple_weekday": 2}
        values = [self.capital, *[cost_scenario[k] for k in (
            "spread", "entry_slip", "stop_slip", "market_exit_slip", "commission_per_side")]]
        if not all(math.isfinite(v) and v >= 0 for v in values) or self.capital <= 0:
            raise ValueError("invalid account or cost")
        self.parents = ParentCandleBuilder("H4", keep=2)
        self.children = {}
        self.parent_rows = []
        self.last_parent_at = None
        self.history = []
        self.episode = self.pending = self.position = None
        self.thesis_exit = False
        self.audit, self.trades, self.equity = [], [], []
        self.quote_at = None
        self.last_label = None
        self.blocked_bar = False

    sign = staticmethod(ReviewedExecution.sign)

    @property
    def full_friction(self):
        return (2 * self.cost.half_spread + self.cost.entry_slippage
                + max(self.cost.stop_slippage, self.market_slip) + 2 * self.cost.commission)

    def record(self, at, event, reason, **data):
        self.audit.append(dict(at=at.isoformat(), event=event, reason=reason, **data))

    def cancel(self, at, reason):
        ep = self.pending.episode if self.pending else self.episode
        if ep:
            self.record(at, "CANCELLED", reason, setup_id=ep.setup_id)
        self.episode = self.pending = None

    def advance_parents(self, at, bid):
        # Copy only CLOSED child history. The synthetic child carries OPEN alone.
        probe = deepcopy(self.parents)
        if not probe.push(Candle(at, bid, bid, bid, bid)):
            return
        parent = probe.parent_candle
        if parent.timestamp == self.last_parent_at:
            return
        labels = self.children.get(parent.timestamp, [])
        complete = labels == [parent.timestamp + i * BAR for i in range(16)]
        self.parent_rows.append((parent, complete))
        self.parent_rows = self.parent_rows[-2:]
        self.last_parent_at = parent.timestamp
        # Parent expiry applies even if the new closed parent was incomplete.
        if self.episode or self.pending:
            ep = self.pending.episode if self.pending else self.episode
            if ep.parent_at != parent.timestamp:
                self.cancel(at, "PARENT_EXPIRED")

    def _exposure(self, price, lots):
        return usd_quote_pnl_inr(price, self.risk["contract_size"], lots, self.risk["usd_inr"])

    def _carry(self, opened_at, closed_at):
        # Reuse the existing broker-midnight/Wednesday-triple proxy authority.
        return ReviewedExecution.carry(self, opened_at, closed_at, Direction.SHORT)

    def settle(self, at, reference, kind):
        p = self.position
        slip = self.cost.stop_slippage if kind == "SL_HIT" else self.market_slip
        fill = reference + slip
        nights, signed_carry = self._carry(p.entry_at, at)
        gross_move = p.entry - fill
        fees = 2 * self.cost.commission
        net_move = gross_move - fees + signed_carry
        pnl = self._exposure(net_move, p.lots)
        capital_before = self.capital
        self.capital += pnl
        row = dict(setup_id=p.order.episode.setup_id,
                   parent_at=p.order.episode.parent_at.isoformat(),
                   break_at=p.order.episode.break_at.isoformat(),
                   signal_at=p.order.signal_at.isoformat(),
                   decision_available_at=p.order.available_at.isoformat(),
                   entry_at=p.entry_at.isoformat(), exit_at=at.isoformat(), direction="SHORT",
                   level=p.order.episode.level, entry=p.entry, entry_bid=p.bid,
                   stop=p.stop, target=p.target, lots=p.lots, atr=p.order.atr,
                   risk_budget_inr=p.risk_budget_inr, planned_exposure_inr=p.planned_exposure_inr,
                   ordinary_loss_price=p.ordinary_loss_price, exit_reference=reference,
                   exit_fill=fill, exit_slip=slip, reason=kind, commission_price=fees,
                   carry_price=signed_carry, weighted_nights=nights,
                   gross_inr=self._exposure(gross_move, p.lots),
                   commission_inr=self._exposure(fees, p.lots),
                   carry_inr=self._exposure(signed_carry, p.lots),
                   net_inr=pnl, net_r=pnl / p.planned_exposure_inr,
                   net_without_swap_credit_inr=pnl - self._exposure(max(0, signed_carry), p.lots),
                   capital_before=capital_before, capital_after=self.capital,
                   gap_budget_excess=pnl < -p.risk_budget_inr - 1e-7)
        self.trades.append(row)
        self.record(at, "EXIT", kind, **{k: row[k] for k in (
            "setup_id", "exit_fill", "net_inr", "net_r")})
        self.position = None
        self.thesis_exit = False

    def on_quote(self, at, bid):
        if self.quote_at is not None or (self.last_label is not None and at <= self.last_label):
            raise ValueError("quotes must alternate with closes and increase strictly")
        if at.minute % 15 or at.second or at.microsecond or not math.isfinite(bid) or bid <= 0:
            raise ValueError("invalid M15 opening quote")
        self.quote_at = at
        self.blocked_bar = self.position is not None
        if self.last_label is not None and at - self.last_label > timedelta(minutes=120):
            self.cancel(at, "GAP_RESET")
        self.advance_parents(at, bid)
        ask = bid + 2 * self.cost.half_spread
        if self.position:
            p = self.position
            if self.end <= at < self.grace_end:
                self.settle(at, ask, "ADMIN_CUTOFF")
            elif at >= self.grace_end:
                return  # Unresolved; grace failure must not be concealed.
            elif ask >= p.stop:
                self.settle(at, max(ask, p.stop), "SL_HIT")
            elif ask <= p.target:
                self.settle(at, p.target, "TP_HIT")
            elif self.thesis_exit:
                self.settle(at, ask, "THESIS_RECLAIM")
        if self.pending and not self.position:
            order = self.pending
            if not self.start <= at < self.end:
                self.cancel(at, "OUTSIDE_ENTRY_WINDOW")
                return
            if at < order.available_at:
                raise ValueError("order not yet available")
            self.admit(at, bid, ask, order)

    def admit(self, at, bid, ask, order):
        entry = bid - self.cost.entry_slippage
        risk_distance = order.stop - entry
        loss = risk_distance + self.cost.stop_slippage + 2 * self.cost.commission + self.carry_reserve
        reason = None
        if bid >= order.episode.level:
            reason = "QUOTE_RECLAIM"
        elif ask >= order.stop or risk_distance <= 0:
            reason = "INVERTED_STOP"
        elif order.body < self.full_friction:
            reason = "FRICTION_BODY"
        elif self.capital <= 0:
            reason = "INSOLVENT"
        budget = (self.capital * self.account["risk_fraction"]
                  if self.account.get("compounding") else self.account["risk_budget"])
        if not reason and budget > self.capital:
            reason = "RISK_EXCEEDS_CAPITAL"
        lots = None
        if not reason:
            lots, reason = size_trade_lots(budget, self.risk["usd_inr"], loss,
                self.risk["contract_size"], self.risk["lot_step"],
                self.risk["lot_min"], self.risk["lot_max"])
        if reason:
            self.cancel(at, reason)
            return
        exposure = self._exposure(loss, lots)
        if exposure > budget + 1e-7:
            raise ArithmeticError("ordinary sizing exposure exceeds budget")
        profit_cost = self.market_slip + 2 * self.cost.commission + self.carry_reserve
        target_distance = self.spec["prices"]["net_rr"] * loss + profit_cost
        target = entry - target_distance
        if target <= 0:
            self.cancel(at, "NONPOSITIVE_TARGET")
            return
        self.position = Position(order, at, entry, bid, order.stop, target,
                                 lots, budget, loss, exposure)
        self.record(at, "FILLED", "NEXT_OPEN", setup_id=order.episode.setup_id,
                    entry=entry, stop=order.stop, target=target, lots=lots,
                    planned_exposure_inr=exposure)
        self.pending = self.episode = None
        self.blocked_bar = True

    def on_close(self, candle):
        if self.quote_at != candle.timestamp:
            raise ValueError("close without matching opening quote")
        at = candle.timestamp + BAR
        # No post-cutoff HLC can resolve a position that missed the liquidation grace.
        if candle.timestamp >= self.end:
            self.quote_at = None
            self.last_label = candle.timestamp
            return
        self.history.append(candle)
        self.history = self.history[-200:]
        key = period_key(candle.timestamp, "H4")
        self.children.setdefault(key, []).append(candle.timestamp)
        self.children = {k: v for k, v in self.children.items() if k >= key - timedelta(hours=8)}
        self.parents.push(candle)
        self.advance_parents(at, candle.close)
        if self.position:
            p = self.position
            spread = 2 * self.cost.half_spread
            if candle.high + spread >= p.stop:
                self.settle(candle.timestamp, max(candle.open + spread, p.stop), "SL_HIT")
            elif candle.low + spread <= p.target:
                self.settle(candle.timestamp, p.target, "TP_HIT")
            elif candle.close >= p.order.episode.level:
                self.thesis_exit = True
                self.record(at, "EXIT_QUEUED", "THESIS_RECLAIM", setup_id=p.order.episode.setup_id)
        if candle.timestamp >= self.start:
            marked = self.capital
            if self.position:
                p = self.position
                _, carry = self._carry(p.entry_at, at)
                marked += self._exposure(p.entry - (candle.close + 2 * self.cost.half_spread
                    + self.market_slip) - 2 * self.cost.commission + carry, p.lots)
            self.equity.append(dict(at=at.isoformat(), balance=self.capital, marked=marked))
            if not self.blocked_bar:
                self.signal(candle, at)
        self.quote_at = None
        self.last_label = candle.timestamp

    def signal(self, candle, at):
        if at >= self.end:
            self.cancel(at, "ENTRY_WINDOW_ENDED")
            return
        if self.episode and candle.close >= self.episode.level:
            self.cancel(at, "CLOSED_RECLAIM")
        if self.episode:
            ep = self.episode
            body = body_size(candle.open, candle.close)
            self.record(at, "RETEST_CHECK", "CLOSED_CANDLE", setup_id=ep.setup_id,
                        open=candle.open, high=candle.high, low=candle.low, close=candle.close,
                        touch=candle.high >= ep.level, bearish=candle.close < candle.open,
                        body=body, friction=self.full_friction)
            if (candle.timestamp > ep.break_at and candle.close < ep.level
                    and candle.close < candle.open and body >= self.full_friction
                    and (self.arm == "NO_TOUCH_CONTROL" or candle.high >= ep.level)):
                if len(self.history) < 15:
                    self.cancel(at, "ATR_WARMUP")
                    return
                atr = RangeDetector.compute_atr(None, self.history, period=14)
                if atr <= 0:
                    self.cancel(at, "ATR_UNAVAILABLE")
                    return
                stop = candle.high + 2 * self.cost.half_spread + self.spec["stop"]["buffer_atr"] * atr
                self.pending = Order(ep, candle.timestamp, at, stop, atr, body)
                self.record(at, "ORDER", "CLOSED_RETEST", setup_id=ep.setup_id,
                            signal_at=candle.timestamp.isoformat(), stop=stop, atr=atr, body=body)
                self.episode = None
            return
        if self.pending or len(self.parent_rows) < 2 or len(self.history) < 2:
            return
        (previous, complete_previous), (parent, complete_parent) = self.parent_rows
        if not complete_previous or not complete_parent:
            return
        if parent.timestamp - previous.timestamp != timedelta(hours=4):
            return
        if not (parent.high > previous.high and parent.close < previous.high and parent.close < parent.open):
            return
        level = parent.low
        if self.history[-2].close >= level and candle.close < level:
            setup_id = ":".join((self.spec["instrument"], parent.timestamp.isoformat(),
                                 candle.timestamp.isoformat(), "SHORT"))
            self.episode = Episode(setup_id, parent.timestamp, candle.timestamp, level)
            self.record(at, "CANDIDATE", "CLOSED_BREAK", setup_id=setup_id, level=level,
                        parent_at=parent.timestamp.isoformat(), break_at=candle.timestamp.isoformat(),
                        parent_ohlc=[parent.open,parent.high,parent.low,parent.close],
                        previous_parent_high=previous.high)

    def result(self):
        if self.episode or self.pending:
            ep = self.pending.episode if self.pending else self.episode
            unfilled = dict(setup_id=ep.setup_id, status="UNFILLED_AT_DATA_END")
        else:
            unfilled = None
        audit = list(self.audit)
        if unfilled or self.position:
            audit.append(dict(at=(self.last_label+BAR).isoformat(), event="CENSORED",
                              reason="OPEN_POSITION_AT_DATA_END" if self.position else "UNFILLED_AT_DATA_END",
                              setup_id=self.position.order.episode.setup_id if self.position else unfilled["setup_id"]))
        return dict(strategy_id=STRATEGY_ID, semantic_id=SEMANTIC_ID, arm=self.arm,
                    cost_scenario=self.scenario["id"], account=self.account["id"],
                    start=self.start.isoformat(), end_exclusive=self.end.isoformat(),
                    capital_start=self.account["capital"], capital_end=self.capital,
                    trades=self.trades, audit=audit, equity=self.equity,
                    unresolved=asdict(self.position) if self.position else None,
                    unfilled=unfilled)


def replay(candles, spec, scenario, account, arm, start, end, grace_end):
    before = [c for c in candles if c.timestamp < start]
    if len(before) < 200:
        raise ValueError("requires preceding 200 admitted M15 bars")
    runner = ShortBreakRetest(spec, scenario, account, arm, start, end, grace_end)
    warm_labels = {c.timestamp for c in before[-200:]}
    for candle in candles:
        if candle.timestamp < start and candle.timestamp not in warm_labels:
            continue
        if candle.timestamp >= grace_end:
            break
        runner.on_quote(candle.timestamp, candle.open)
        runner.on_close(candle)
    return runner.result()

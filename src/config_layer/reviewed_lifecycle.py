"""SEM-039: opt-in reviewed lifecycle. No live orders; explicit Bid-OHLC replay proxy."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
import math

from core.execution_costs import ComponentCostModel
from core.position_sizing import size_trade_lots

MODE = "reviewed_next_quote"
COST_ID = "reviewed_component_proxy_v1"
WALK_ID = "reviewed_fixed_structural"
FILL_ID = "next_open_bidask_proxy"


@dataclass(frozen=True)
class FrozenSetup:
    setup_id: str
    sweep_at: object
    displacement_at: object
    direction: object
    stop: float
    target: float
    atr: float


class ReviewedExecution:
    """Execution policy, not a replacement for the engine's setup/scoring gates."""

    def __init__(self, declaration: dict):
        required = {"min_net_rr", "quote_basis", "market_exit_slippage",
                    "carry_reserve", "carry_reserve_basis", "swap_triple_weekday", "cost"}
        if set(declaration) not in (required, required | {"comparison"}):
            raise ValueError(f"reviewed_execution requires exactly {sorted(required)}")
        self.declaration = declaration
        self.comparison = declaration.get("comparison")
        if self.comparison is not None:
            if set(self.comparison) != {"stop_policy", "atr_multiple", "wick_policy"}:
                raise ValueError("comparison requires stop_policy, atr_multiple, wick_policy")
            mode = self.comparison["stop_policy"]
            k = float(self.comparison["atr_multiple"])
            if (mode not in {"structural", "reject_below_atr", "widen_to_atr"}
                    or not math.isfinite(k) or k < 0
                    or (mode == "structural" and k != 0)
                    or (mode != "structural" and k <= 0)
                    or self.comparison["wick_policy"] not in {"diagnostic", "reject_pre_entry"}):
                raise ValueError("invalid comparison declaration")
        self.approval_atr = None
        self.pre_entry_wick_breached = False
        self.cost = ComponentCostModel(**declaration["cost"])
        self.cost._require_usable()
        self.min_rr = float(declaration["min_net_rr"])
        self.market_slip = float(declaration["market_exit_slippage"])
        self.carry_reserve = float(declaration["carry_reserve"])
        if (not all(math.isfinite(v) for v in (self.min_rr, self.market_slip, self.carry_reserve))
                or self.min_rr < 1.5 or self.market_slip < 0 or self.carry_reserve < 0):
            raise ValueError("reviewed_execution requires finite RR>=1.5 and nonnegative allowances")
        if declaration["quote_basis"] != "OHLC_BID_PROXY":
            raise ValueError("Only explicitly modeled Bid OHLC quotes are supported")
        if declaration["swap_triple_weekday"] not in range(7):
            raise ValueError("swap_triple_weekday must be 0..6")
        if not declaration["carry_reserve_basis"]:
            raise ValueError("carry reserve provenance required")
        for value in asdict(self.cost).values():
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("cost components must be finite")
        self.setup = None
        self.pending = None
        self.audit = []
        self.params_hash = hashlib.sha256(json.dumps(
            declaration, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    @staticmethod
    def sign(direction):
        return 1 if direction.value == "LONG" else -1

    def record(self, engine, candle, status, reason, **data):
        row = {"setup_id": self.setup.setup_id if self.setup else None,
               "timestamp": candle.timestamp.isoformat(), "status": status,
               "reason": reason, **data}
        self.audit.append(row)
        engine.ev_log.record("REVIEWED_" + status, candle, reason=reason, metadata=row)

    def clear_shadow(self, state):
        state.pending_displacement_candle = None
        state.pending_displacement_dir = type(state.direction).NONE
        state.pending_displacement_ttl = 0

    def capture(self, engine, candle):
        state = engine.state
        self.approval_atr = None
        self.pre_entry_wick_breached = False
        if state.displacement_candle is None or state.sweep_event is None:
            raise RuntimeError("reviewed setup needs an actual sweep and displacement")
        stop = engine.executor.stop_price(state)  # canonical sweep buffer math, frozen NOW
        rng = state.active_range
        target = rng.h_ref if self.sign(state.direction) == 1 else rng.l_ref
        setup_id = hashlib.sha256(
            f"{state.sweep_event.candle.timestamp}|{state.displacement_candle.timestamp}|"
            f"{state.direction.value}".encode()).hexdigest()[:20]
        self.setup = FrozenSetup(setup_id, state.sweep_event.candle.timestamp,
                                 state.displacement_candle.timestamp, state.direction,
                                 stop, target, state.atr_abs)
        self.record(engine, candle, "FORMED", "new_sweep_displacement",
                    frozen_stop=stop, frozen_target=target, frozen_atr=state.atr_abs)

    def expiry(self, engine, at, index):
        state = engine.state
        if state._expansion_entry_ts is None or not state._expansion_entry_idx:
            return False
        return ((engine.config.max_expansion_age_candles > 0
                 and index - state._expansion_entry_idx > engine.config.max_expansion_age_candles)
                or (engine.config.max_expansion_age_hours > 0
                    and (at - state._expansion_entry_ts).total_seconds() / 3600
                    > engine.config.max_expansion_age_hours))

    def cancel(self, engine, candle, reason, status="CANCELLED"):
        self.record(engine, candle, status, reason)
        if self.pending:
            self.pending["trade"].status = "CANCELLED"
        self.pending = None
        engine.sm.reset_to_range(engine.state, reason, candle, engine.ev_log)
        self.clear_shadow(engine.state)
        self.setup = None

    def pre_bar(self, engine, candle):
        """Closed candle checks precede retest and approval, irrespective of HTF rollover."""
        state = engine.state
        if state.current_state.name in ("RANGE", "SWEEP"):
            self.clear_shadow(state)
            self.setup = None
        if self.setup is None or state.active_trade and state.active_trade.status in ("OPEN", "TP1"):
            return None
        d = self.sign(self.setup.direction)
        reason = None
        if d * (candle.close - self.setup.stop) <= 0:
            reason = "closed_structural_breach"
        elif self.expiry(engine, candle.timestamp + timedelta(minutes=15), candle.index):
            reason = "declared_expansion_expiry"
        if reason:
            self.cancel(engine, candle, reason, "INVALIDATED" if "breach" in reason else "EXPIRED")
            return reason
        extreme = candle.low if d == 1 else candle.high
        if d * (extreme - self.setup.stop) <= 0:
            self.pre_entry_wick_breached = True
            self.record(engine, candle, "WICK_BREACH", "diagnostic_only")
        return None

    def prices(self, bid, direction):
        d = self.sign(direction)
        ask = bid + 2 * self.cost.half_spread
        reference = ask if d == 1 else bid
        return reference + d * self.cost.entry_slippage, reference, ask

    def plan(self, bid, direction):
        if self.setup is None:
            return None, "missing_founding_setup"
        d = self.sign(direction)
        entry, reference, ask = self.prices(bid, direction)
        stop, target = self.setup.stop, self.setup.target
        exit_quote = bid if d == 1 else ask
        if d * (exit_quote - stop) <= 0:
            return None, "quote_beyond_stop"
        risk = d * (entry - stop)
        reward = d * (target - entry)
        if risk <= 0 or reward <= 0:
            return None, "inverted_geometry"
        # SEM-039 execution comparison: raw thesis level is never changed.
        # Approval ATR is frozen; only the executable stop may widen before fill.
        if self.comparison and self.comparison["stop_policy"] != "structural":
            if self.approval_atr is None or not math.isfinite(self.approval_atr) or self.approval_atr <= 0:
                return None, "approval_atr_unavailable"
            minimum = float(self.comparison["atr_multiple"]) * self.approval_atr
            if self.comparison["stop_policy"] == "reject_below_atr" and risk < minimum:
                return None, "structural_stop_below_atr_floor"
            if self.comparison["stop_policy"] == "widen_to_atr":
                risk = max(risk, minimum)
                stop = entry - d * risk
        fees = 2 * abs(self.cost.commission)
        loss = risk + self.cost.stop_slippage + fees + self.carry_reserve
        profit = reward - self.market_slip - fees - self.carry_reserve
        rr = profit / loss
        plan = dict(entry=entry, entry_reference=reference, bid=bid, ask=ask,
                    stop=stop, target=target, ordinary_loss=loss, target_profit=profit,
                    planned_net_rr=rr, entry_slippage=self.cost.entry_slippage,
                    commission_round_trip=fees, carry_reserve=self.carry_reserve)
        if self.comparison:
            plan.update(comparison=self.comparison.copy(), approval_atr=self.approval_atr,
                        structural_stop=self.setup.stop,
                        pre_entry_wick_breached=self.pre_entry_wick_breached)
        return (plan, None) if rr >= self.min_rr else (plan, "net_rr_below_min")

    def submit(self, engine, candle, trade, score, shadow_context, shadow_body):
        self.approval_atr = engine.state.atr_abs  # canonical ATR of this CLOSED candle
        if (self.comparison and self.comparison["wick_policy"] == "reject_pre_entry"
                and self.pre_entry_wick_breached):
            reason = "pre_entry_structural_wick_breach"
            self.record(engine, candle, "REJECTED", reason)
            self.cancel(engine, candle, reason)
            return False
        plan, reason = self.plan(candle.close, trade.direction)
        if reason:
            self.record(engine, candle, "REJECTED", reason, plan=plan)
            self.cancel(engine, candle, reason)
            return False
        self.pending = dict(trade=trade, approval_at=candle.timestamp,
                            available_at=candle.timestamp + timedelta(minutes=15),
                            score=score, shadow_context=shadow_context, shadow_body=shadow_body,
                            journal_kwargs=None, submission_plan=plan)
        self.record(engine, candle, "SUBMITTED", "await_downstream_gates", plan=plan,
                    available_at=self.pending["available_at"].isoformat())
        return True

    @staticmethod
    def context_at_quote(parent_feed, candle):
        """Close a due parent using saved children, with no future fill-bar HLC.

        The canonical feed notices a calendar boundary on push. Advance a COPY
        with a timestamp/open-only quote, then discard it; the real feed still
        consumes each complete child bar once in the normal closed-bar loop.
        """
        if parent_feed is None:
            return None, None
        view = deepcopy(parent_feed)
        view.push(replace(candle, high=candle.open, low=candle.open,
                          close=candle.open, volume=0))
        return view.bias, view.objective.status

    def fill(self, engine, candle, parent_state, parent_objective, capital):
        """Uses only next bar OPEN and previous CLOSED parent/decision context."""
        pending = self.pending
        candle.index = engine.state.current_candle_index + 1
        if not pending or pending["journal_kwargs"] is None:
            return None, "not_admitted"
        if candle.timestamp < pending["available_at"]:
            raise RuntimeError("quote precedes decision availability")
        reason = None
        if self.setup is None or engine.state.current_state.name != "RETEST":
            reason = "setup_not_alive"
        elif self.expiry(engine, candle.timestamp, engine.state.current_candle_index + 1):
            reason = "declared_expansion_expiry"
        elif engine._session_name_at(candle) not in engine.config.allowed_sessions:
            reason = "fill_session_rejected"
        elif engine._parent_crt_enabled and parent_state is None:
            reason = "fill_parent_context_missing"
        elif (engine._parent_crt_enabled and parent_state is not None
              and parent_state.value != "NONE" and parent_state != self.setup.direction):
            reason = "fill_parent_bias"
        elif engine._objective_gate_enabled:
            from config_layer.htf_state import activation_allows
            if parent_objective is None or not activation_allows(parent_objective, engine._objective_gate_mode):
                reason = "fill_parent_objective"
        plan = None
        if reason is None:
            plan, reason = self.plan(candle.open, self.setup.direction)
        if reason is None:
            spec = capital._spec
            if spec is None:
                raise ValueError("reviewed execution requires canonical lot/INR sizing")
            lots, reason = size_trade_lots(
                capital.current_risk_amount, capital._usd_inr_rate, plan["ordinary_loss"],
                spec["contract_size"], spec["lot_step"], spec["lot_min"], spec["lot_max"])
        if reason:
            self.cancel(engine, candle, reason)
            return None, reason
        trade = pending["trade"]
        trade.risk_pct = capital.risk_pct
        trade.entry_price = plan["entry"]
        trade.sl_price = plan["stop"]
        trade.tp1_price = trade.tp2_price = plan["target"]  # one full structural exit, no trailing
        trade.execution = dict(
            setup_id=self.setup.setup_id, **plan, lots=lots,
            risk_budget_inr=capital.current_risk_amount,
            ordinary_stop_exposure_inr=plan["ordinary_loss"] * lots * spec["contract_size"] * capital._usd_inr_rate,
            decision_trace_id=pending.get("trace_id"),
            approval_at=pending["approval_at"].isoformat(),
            decision_available_at=pending["available_at"].isoformat(),
            fill_at=candle.timestamp.isoformat(), quote_basis="OHLC_BID_PROXY",
            actual_broker_fill=None, actual_broker_slippage=None,
            cost_source=self.cost.provenance(), market_exit_slippage=self.market_slip,
            cost_params_hash=self.params_hash, carry_reserve_basis=self.declaration["carry_reserve_basis"],
            signal_close=pending["submission_plan"]["bid"],
            signal_to_quote_move=candle.open - pending["submission_plan"]["bid"])
        engine.sm.try_retest_to_execution(engine.state, candle, engine.ev_log)
        engine.executor.open_trade(trade, candle.timestamp)
        trade.open_candle_index = engine.state.current_candle_index + 1
        engine.state.active_trade = trade
        action = {}
        engine._record_accepted(candle, trade, pending["score"], pending["shadow_context"],
                                pending["shadow_body"], action)
        trade.execution["candidate_id"] = action.get("candidate_id", "")
        self.record(engine, candle, "FILLED", "next_executable_quote", execution=trade.execution.copy())
        engine.ev_log.record("TRADE_OPENED", candle, direction=trade.direction.value,
                             price=trade.entry_price, metadata={"id": trade.id, **trade.execution.copy()})
        self.pending = None
        return (trade, pending["journal_kwargs"]), None

    def exit_fill(self, trade, bid_reference, kind):
        d = self.sign(trade.direction)
        quote_reference = bid_reference + (2 * self.cost.half_spread if d == -1 else 0)
        slip = self.cost.stop_slippage if kind == "SL_HIT" else self.market_slip
        return quote_reference - d * slip, quote_reference, slip

    def manage(self, engine, candle):
        trade = engine.state.active_trade
        d = self.sign(trade.direction)
        offset = 2 * self.cost.half_spread if d == -1 else 0
        low, high, opened = candle.low + offset, candle.high + offset, candle.open + offset
        stop_hit = low <= trade.sl_price if d == 1 else high >= trade.sl_price
        target_hit = high >= trade.tp2_price if d == 1 else low <= trade.tp2_price
        kind, reference, status = None, None, None
        if stop_hit:
            # Trigger-side gap first, then adverse stop slip exactly once.
            reference = min(opened, trade.sl_price) if d == 1 else max(opened, trade.sl_price)
            kind, status = "SL_HIT", "STOPPED"
        elif target_hit:
            reference, kind, status = trade.tp2_price, "TP_MARKET", "TP2"
        elif (engine.trade_ttl_candles is not None
              and candle.index - trade.open_candle_index >= engine.trade_ttl_candles):
            reference, kind, status = candle.close + offset, "TIMEOUT_MARKET", "TIMEOUT"
        if kind is None:
            return "UNCHANGED"
        slip = self.cost.stop_slippage if kind == "SL_HIT" else self.market_slip
        fill = reference - d * slip
        trade.execution["exit"] = dict(kind=kind, reference=reference, fill=fill, slippage=slip)
        trade.status = status
        trade.closed_at = candle.timestamp
        trade.pnl = d * (fill - trade.entry_price)
        return status

    def carry(self, opened_at, closed_at, direction):
        """Explicit proxy: broker-midnight rollover; Wed triple. Actual charges UNKNOWN."""
        day = opened_at.date()
        nights = 0
        while day < closed_at.date():
            nights += 3 if day.weekday() == self.declaration["swap_triple_weekday"] else 1
            day += timedelta(days=1)
        rate = self.cost.swap_long_per_night if self.sign(direction) == 1 else self.cost.swap_short_per_night
        if nights and rate is None:
            raise ValueError("overnight swap is UNKNOWN; refusing free carry")
        return nights, (rate * nights if nights else 0.0)

"""Canonical confirmed-position CPU exits, opt-in from multi_tp_walk.

The supplied engine is a declared control template, never advanced or mutated.
Runtime owns position transitions; TradeJournal owns gross exit accounting.
A research bar limit censors a live position. BACKTEST_END requires an explicit
complete-feed declaration. Resting/unconfirmed entries remain a separate route.
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import dataclass
import math

from config_layer.crt_engine_v2 import Candle, CRTEngine, CRTState, Direction, EngineState, Trade
from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS


@dataclass(frozen=True)
class CRTExitPolicy:
    engine: CRTEngine
    entry_candle: Candle
    entry_atr: float
    displacement_origin: float | None
    partial_tp_enabled: bool
    partial_fraction: float
    end_of_feed: bool

    def __post_init__(self):
        if not isinstance(self.engine, CRTEngine):
            raise ValueError("explicit canonical engine required")
        if self.engine.entry_semantics not in CONFIRMED_ENTRY_SEMANTICS:
            raise ValueError("CRT exit walk requires confirmed entry; resting orders need confirmation services")
        if any(type(v) is not bool for v in (self.partial_tp_enabled, self.end_of_feed)):
            raise ValueError("partial and complete-feed declarations must be boolean")
        if isinstance(self.entry_atr, bool) or not math.isfinite(self.entry_atr) or self.entry_atr <= 0:
            raise ValueError("explicit positive entry ATR required")
        if not math.isfinite(self.partial_fraction) or not 0 <= self.partial_fraction <= 1:
            raise ValueError("invalid ledger partial fraction")
        if self.displacement_origin is not None and (
                isinstance(self.displacement_origin, bool) or
                not math.isfinite(self.displacement_origin) or self.displacement_origin <= 0):
            raise ValueError("invalid displacement origin")
        if self.engine.config.displacement_origin_kill_enabled and self.displacement_origin is None:
            raise ValueError("enabled structural exit requires the recorded displacement origin")
        # One authority (2026-10-29): the ledger's partial setting is the engine's own switch.
        if self.partial_tp_enabled != self.engine.executor.tp1_partial:
            raise ValueError("ledger partial setting differs from the engine's tp1_partial")


@dataclass(frozen=True)
class CRTExitWalkResult:
    status: str
    outcome: object | None
    steps: tuple[dict, ...]
    entry_semantics: str
    ledger_initial_sl: float
    controls: dict
    basis: str = "canonical_runtime_gross_ledger"
    cost_r: None = None
    y_R_net: None = None


def _admit(candle):
    values = [candle.open, candle.high, candle.low, candle.close, candle.volume]
    if any(isinstance(x, bool) or not math.isfinite(float(x)) for x in values):
        raise ValueError("invalid CRT candle values")
    if candle.low <= 0 or candle.high < max(candle.open, candle.low, candle.close) or (
            candle.low > min(candle.open, candle.high, candle.close)) or candle.volume < 0:
        raise ValueError("invalid CRT candle geometry")
    if candle.timestamp is None or candle.timestamp.utcoffset() is None:
        raise ValueError("CRT candles require timezone-aware timestamps")


def walk_crt(entry, direction, sl, tp1, tp2, future, *, entry_index, max_forward, risk, policy):
    from features.feature_schema import CANONICAL_FEATURES
    from research.oracle.multi_tp_walk import OracleOutcome
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal, _resolve_exit

    if type(max_forward) is not int or max_forward < 1 or type(entry_index) is not int:
        raise ValueError("CRT walk requires integer entry index and positive bar limit")
    if not all(not isinstance(v, bool) and math.isfinite(float(v)) and v > 0
               for v in (entry, sl, tp1, tp2)):
        raise ValueError("invalid CRT price levels")
    if not (sl < entry <= tp1 <= tp2 if direction == "long" else sl > entry >= tp1 >= tp2):
        raise ValueError("invalid CRT target geometry")
    _admit(policy.entry_candle)
    if policy.entry_candle.index != entry_index:
        raise ValueError("CRT entry index differs from entry candle")
    if policy.engine.entry_semantics == "approval_bar_close" and entry != policy.entry_candle.close:
        raise ValueError("confirmation-close price differs from entry candle")
    bars = list(future)
    previous_index, previous_time = entry_index, policy.entry_candle.timestamp
    for candle in bars:
        _admit(candle)
        if type(candle.index) is not int or candle.index != previous_index + 1:
            raise ValueError("CRT future indices must be contiguous and strictly after entry")
        if candle.timestamp <= previous_time:
            raise ValueError("CRT future timestamps must be strictly chronological")
        previous_index, previous_time = candle.index, candle.timestamp

    # Only these objects are read by advance_position. No source setup, feed, hooks,
    # schedule or confirmation service is advanced in this position-only copy.
    host = copy(policy.engine)
    host.config = deepcopy(policy.engine.config)
    host.executor = copy(policy.engine.executor)
    host.executor.config = host.config
    trade = Trade(id="CRT-WALK", direction=Direction.LONG if direction == "long" else Direction.SHORT,
                  entry_price=entry, sl_price=sl, tp1_price=tp1, tp2_price=tp2,
                  status="OPEN", opened_at=policy.entry_candle.timestamp,
                  open_candle_index=entry_index, displacement_origin=policy.displacement_origin)
    host.state = EngineState(current_state=CRTState.EXECUTION, active_trade=trade,
                             current_candle_index=entry_index)
    # Zero friction is a gross accounting probe, not a declaration of measured costs.
    journal = TradeJournal("CRT-WALK", 1.0, SlippageModel(0.0, 42),
                           CapitalCurve(100000.0, 1.0, False),
                           tp1_fraction=policy.partial_fraction,
                           sl_atr_buffer=host.config.sl_atr_buffer,
                           intrabar_exits=host.intrabar_exits, sl_anchor=host.executor.sl_anchor)
    journal.on_trade_opened(trade, policy.entry_candle, entry_index, 0.0, [],
                            "CRT-WALK", "UNKNOWN", policy.entry_atr, 0.0,
                            [0.0] * len(CANONICAL_FEATURES))
    ledger_sl = journal.open_trade.sl_price
    if ledger_sl != sl:
        # Obtain the existing kernel's canonical risk quantity for the journal floor;
        # do not introduce a second risk-distance formula in this adapter.
        from research.oracle.multi_tp_walk import multi_tp_walk
        risk = multi_tp_walk(entry, direction, ledger_sl, tp1, tp2, (),
                             entry_index=entry_index).risk_distance
    from config_layer.crt_setup_handover import execution_snapshot
    controls = dict(execution_snapshot(policy.engine), intrabar_exits=host.intrabar_exits,
                    trade_ttl_candles=host.trade_ttl_candles,
                    displacement_origin=policy.displacement_origin,
                    partial_tp_enabled=policy.partial_tp_enabled,
                    partial_fraction=policy.partial_fraction, end_of_feed=policy.end_of_feed,
                    risk_basis="journal_initial_sl_after_existing_floor")
    steps, bars_to_tp1 = [], None

    def finish(row, status):
        path = row.path
        outcome = OracleOutcome(
            outcome=row.exit_reason, rr_gross=round(row.pnl_rr_raw, 6),
            exit_price=round(row.exit_price_fill, 8), duration_candles=row.duration_candles,
            reached_tp1=bars_to_tp1 is not None, bars_to_tp1=bars_to_tp1,
            mfe=path.mfe_price, mae=path.mae_price, risk_distance=risk,
            exit_kind=row.exit_reason, gapped_stop=False)
        return CRTExitWalkResult(status, outcome, tuple(steps), host.entry_semantics, ledger_sl, controls)

    for duration, original in enumerate(bars[:max_forward], 1):
        candle = deepcopy(original)
        host.state.current_candle_index = candle.index
        journal.observe_open_bar(candle)
        before = trade.status
        result, filled_this_bar = host.advance_position(candle)
        if result == "TP1" or filled_this_bar:
            bars_to_tp1 = duration
        steps.append(dict(index=candle.index, timestamp=candle.timestamp.isoformat(),
                          before=before, result=result, after=trade.status, sl=trade.sl_price,
                          tp1_filled_this_bar=filled_this_bar))
        if result == "TP1" and policy.partial_tp_enabled:
            journal.on_tp1_filled(candle.timestamp)
        if result == "UNCHANGED" or (result == "TP1" and policy.partial_tp_enabled):
            continue
        exit_raw, reason = _resolve_exit("TRADE_"+result, trade, before, candle,
                                        policy.partial_tp_enabled, policy.partial_fraction,
                                        tp1_filled_this_bar=filled_this_bar)
        row = journal.on_trade_closed(trade, exit_raw, reason, candle, candle.index,
                                      policy.entry_atr, 0.0,
                                      partial_fraction=(policy.partial_fraction
                                                        if reason.startswith("TP1_") else None))
        return finish(row, "CLOSED")

    if policy.end_of_feed and len(bars) <= max_forward:
        last = bars[-1] if bars else policy.entry_candle
        row = journal.on_trade_closed(trade, last.close, "BACKTEST_END", last, last.index,
                                      policy.entry_atr, 0.0, raw_is_runner=True)
        return finish(row, "CLOSED_AT_FEED_END")
    return CRTExitWalkResult("OPEN_AT_LIMIT", None, tuple(steps), host.entry_semantics, ledger_sl, controls)

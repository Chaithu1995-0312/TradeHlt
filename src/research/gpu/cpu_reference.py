"""Live CPU reference for the array exit kernel, and CPU money booking.

``reference_rows`` walks each case through TODAY's engine (``crt_exit_walk.walk_crt`` →
``CRTEngine.advance_position`` → ``ExecutionEngine.update_trade`` → ``TradeJournal``) and
returns rows in the shape ``exit_parity.compare_walk`` reads, so the kernel is compared
with the current code, not a frozen file.

``book_rows`` books the money for already-decided exits on CPU with the canonical
``TradeJournal`` on the measured cost basis (costs, tax, sizing, capital). It is applied to
the kernel's exits and to the reference's exits alike; the kernel never prices money.

Research only: cases are synthetic conformance inputs, not market trades.
"""
from __future__ import annotations

import dataclasses
from copy import copy
from datetime import datetime

from research.gpu.exit_parity import LEDGER_SL_ATR_BUFFER


def _require_current_cases(cases: list[dict]) -> None:
    """This adapter validates the current TP2-only policy, never legacy partial exits."""
    for case in cases:
        if case.get("partial_tp_enabled") is not False:
            raise ValueError("current TP2-only validation requires partial_tp_enabled=False")


def _candle(bar: dict):
    from config_layer.crt_engine_v2 import Candle
    return Candle(timestamp=datetime.fromisoformat(bar["timestamp"]), open=float(bar["open"]),
                  high=float(bar["high"]), low=float(bar["low"]), close=float(bar["close"]),
                  volume=float(bar["volume"]), index=int(bar["index"]))


def _host(engine, case: dict):
    """Per-case copy of the template engine carrying the case's declared controls."""
    host = copy(engine)
    config = dataclasses.replace(
        engine.config,
        sl_atr_buffer=LEDGER_SL_ATR_BUFFER,
        displacement_origin_kill_enabled=bool(case["structural_enabled"]),
        displacement_origin_kill_precedence=case["structural_precedence"],
    )
    # One config object for the engine and every service (execution_snapshot checks it);
    # services are copied so the template engine is never mutated.
    host.config = config
    for name in ("risk", "executor", "sm", "detector"):
        service = copy(getattr(engine, name))
        service.config = config
        setattr(host, name, service)
    host.executor.tp1_partial = bool(case["partial_tp_enabled"])
    host._intrabar_exits = bool(case["intrabar_exits"])
    host.trade_ttl_candles = case["trade_ttl_candles"]
    return host


def reference_rows(cases: list[dict], engine) -> list[dict]:
    """Walk each case through the current engine; rows match ``compare_walk``'s expected shape."""
    from execution.primitives.crt_exit_walk import CRTExitPolicy, walk_crt

    _require_current_cases(cases)
    rows = []
    for i, case in enumerate(cases):
        host = _host(engine, case)
        entry = _candle(case["entry_candle"])
        policy = CRTExitPolicy(host, entry, float(case["entry_atr"]), case["displacement_origin"],
                               bool(case["partial_tp_enabled"]), float(case["partial_fraction"]),
                               bool(case["end_of_feed"]))
        stop, entry_px = float(case["sl"]), float(case["entry"])
        res = walk_crt(entry_px, case["direction"], stop, float(case["tp1"]), float(case["tp2"]),
                       [_candle(b) for b in case["future"]], entry_index=int(case["entry_index"]),
                       max_forward=int(case["max_forward"]), risk=abs(entry_px - stop),
                       policy=policy)
        rows.append({
            "name": case.get("name", f"case{i}"),
            "direction": case["direction"],
            "expected": {
                "status": res.status,
                "outcome": None if res.outcome is None else dataclasses.asdict(res.outcome),
                "steps": [dict(s) for s in res.steps],
                "ledger_initial_sl": res.ledger_initial_sl,
            },
        })
    return rows


def _new_journal(*, instrument, instrument_specs, usd_inr_rate, tax_rate, tax_basis, net_target_policy,
                 capital_inr, risk_fraction):
    """One canonical TradeJournal on the measured cost basis, TP2-only (TP1 share 0)."""
    from execution.primitives.costs import ComponentCostModel
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal

    if net_target_policy is None:
        raise ValueError("current TP2-only booking requires the admission net-target policy")
    model = ComponentCostModel.from_spec_block(
        dict(instrument_specs[instrument]["round_trip_cost"]), instrument=instrument)
    # Fixed account budget (user 2026-10-29): never compounds.
    cap = CapitalCurve(capital_inr, risk_fraction, False, instrument=instrument,
                       instrument_specs=instrument_specs, usd_inr_rate=usd_inr_rate)
    return TradeJournal(instrument, 0.01, SlippageModel(0.0, 42), cap,
                        sl_atr_buffer=LEDGER_SL_ATR_BUFFER,
                        net_target_policy=net_target_policy,
                        instrument_specs=instrument_specs, usd_inr_rate=usd_inr_rate,
                        tp1_fraction=0.0, cost_model=model, tax_rate=tax_rate, tax_basis=tax_basis)


def _book_one(journal, case: dict, outcome: dict | None) -> tuple[dict, str]:
    """Open (admission) and close one case in ``journal``. Returns (record, last bar timestamp)."""
    from config_layer.crt_engine_v2 import Direction, Trade
    from features.feature_schema import CANONICAL_FEATURES

    trade = Trade(id=case.get("name", "BOOK"), direction=Direction.LONG if case["direction"] == "long"
                  else Direction.SHORT, entry_price=float(case["entry"]),
                  sl_price=float(case["sl"]), tp1_price=float(case["tp1"]),
                  tp2_price=float(case["tp2"]))
    capital_before = journal.cap.current_capital
    journal.on_trade_opened(trade, _candle(case["entry_candle"]), int(case["entry_index"]),
                            0.0, [], "BOOK", "UNKNOWN", float(case["entry_atr"]), 0.0,
                            [0.0] * len(CANONICAL_FEATURES))
    if journal.open_trade is None:
        return ({"status": "REJECTED", "reason": journal.rejections[-1].reason,
                 "capital_after": capital_before}, case["entry_candle"]["timestamp"])
    if outcome is None:
        return {"status": "OPEN_AT_LIMIT", "capital_after": capital_before}, ""
    bars = case["future"]
    k = int(outcome["duration_candles"]) - 1
    bar = bars[k] if 0 <= k < len(bars) else case["entry_candle"]
    partial = (float(case["partial_fraction"])
               if str(outcome["outcome"]).startswith("TP1_") else None)
    k1 = int(outcome.get("bars_to_tp1") or 0) - 1
    if partial is not None and 0 <= k1 < len(bars):
        journal.on_tp1_filled(_candle(bars[k1]).timestamp)
    rec = journal.on_trade_closed(trade, float(outcome["exit_price"]), outcome["outcome"],
                                  _candle(bar), int(bar["index"]), float(case["entry_atr"]), 0.0,
                                  partial_fraction=partial)
    return ({
        "status": "BOOKED", "exit_reason": rec.exit_reason, "exit_order": rec.exit_order,
        "lots": rec.position_size, "pnl_inr_pre_tax": rec.pnl_inr_pre_tax,
        "tax_inr": rec.tax_inr, "pnl_inr_net": rec.pnl_inr_net,
        "capital_before": rec.capital_before, "capital_after": rec.capital_after,
        "admission_net_inr": rec.admission_net_inr,
        "reconciliation_status": rec.reconciliation_status,
        "nights_held": rec.nights_held, "carry_status": rec.carry_status,
    }, bar["timestamp"])


def book_rows(cases: list[dict], outcomes: list[dict | None], *, instrument: str,
              instrument_specs: dict, usd_inr_rate: float, tax_rate: float, tax_basis: str,
              net_target_policy, capital_inr: float = 100_000.0,
              risk_fraction: float = 0.03) -> list[dict]:
    """Book each decided exit in its OWN fresh account (independent cases, the parallel unit).

    ``outcomes[i]`` is a walk outcome dict (``outcome`` reason, ``exit_price`` = ledger raw
    price, ``duration_candles``) or None for a position still open at the bar limit.
    """
    _require_current_cases(cases)
    if len(cases) != len(outcomes):
        raise ValueError("one outcome is required for every case")
    kw = dict(instrument=instrument, instrument_specs=instrument_specs, usd_inr_rate=usd_inr_rate,
              tax_rate=tax_rate, tax_basis=tax_basis, net_target_policy=net_target_policy,
              capital_inr=capital_inr, risk_fraction=risk_fraction)
    return [_book_one(_new_journal(**kw), case, outcome)[0]
            for case, outcome in zip(cases, outcomes)]


def book_sequence(cases: list[dict], outcomes: list[dict | None], *, instrument: str,
                  instrument_specs: dict, usd_inr_rate: float, tax_rate: float, tax_basis: str,
                  net_target_policy, capital_inr: float, risk_fraction: float) -> list[dict]:
    """Book cases in order through ONE account: wins, losses and rejected candidates share a
    balance. The stop budget and admission target stay fixed rupees of the account (no
    compounding, user 2026-10-29), so the balance changes but sizing does not follow it.

    Cases must be chronological and non-overlapping (each entry after the previous exit, or
    after the previous rejected entry); only the last case may stay open at its bar limit.
    """
    _require_current_cases(cases)
    if len(cases) != len(outcomes):
        raise ValueError("one outcome is required for every case")
    journal = _new_journal(instrument=instrument, instrument_specs=instrument_specs,
                           usd_inr_rate=usd_inr_rate, tax_rate=tax_rate, tax_basis=tax_basis,
                           net_target_policy=net_target_policy, capital_inr=capital_inr,
                           risk_fraction=risk_fraction)
    booked, last_time = [], ""
    for n, (case, outcome) in enumerate(zip(cases, outcomes)):
        entry_time = case["entry_candle"]["timestamp"]
        if last_time and datetime.fromisoformat(entry_time) <= datetime.fromisoformat(last_time):
            raise ValueError(f"sequence case {n} enters before the previous position ended")
        rec, last_time = _book_one(journal, case, outcome)
        if rec["status"] == "OPEN_AT_LIMIT" and n != len(cases) - 1:
            raise ValueError("only the last case in a sequence may stay open")
        booked.append(rec)
    return booked

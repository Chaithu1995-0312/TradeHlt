"""Array exit kernel vs the LIVE CPU engine under today's TP2-final policy, then CPU booking.

Tolerance is declared before any walk. The reference is recomputed from the current engine
on every run (research.gpu.cpu_reference.reference_rows), so a policy change in the engine
shows up here as a mismatch instead of hiding behind a frozen file.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from research.gpu.cpu_reference import book_rows, reference_rows
from research.gpu.exit_parity import compare_walk, walk_cases
from core.position_sizing import NetTargetPolicy
from tests.helpers.crt_config import crt_engine_for_test

EXIT_ABS_TOL = 1e-9
RR_ABS_TOL = 1e-9
INR_ABS_TOL = 1e-6
_REPO = Path(__file__).resolve().parents[2]
_T0 = datetime(2026, 3, 2, 14, 0, tzinfo=timezone.utc)    # Monday, inside one market day


def _bar(i, o, h, l, c):
    return {"timestamp": (_T0 + timedelta(minutes=15 * i)).isoformat(), "open": o, "high": h,
            "low": l, "close": c, "volume": 100, "index": i}


def _case(name, bars, *, direction="long", partial=False, intrabar=True, structural=False,
          precedence="after_resting_fills", origin=None, ttl=None, end_of_feed=False,
          max_forward=40, start=0):
    long = direction == "long"
    entry, sl = 100.0, (95.0 if long else 105.0)
    tp1, tp2 = (102.0, 104.0) if long else (98.0, 96.0)
    fut = [_bar(start + i + 1, *b) if long else _bar(start + i + 1, *_mirror(b))
           for i, b in enumerate(bars)]
    return {"name": name, "direction": direction, "entry": entry, "sl": sl, "tp1": tp1,
            "tp2": tp2, "entry_index": start, "max_forward": max_forward,
            "entry_candle": _bar(start, 100, 100.5, 99.5, 100), "entry_atr": 1.0,
            "displacement_origin": origin if (origin is None or long) else 200.0 - origin,
            "intrabar_exits": intrabar, "structural_enabled": structural,
            "structural_precedence": precedence, "trade_ttl_candles": ttl,
            "partial_tp_enabled": partial, "partial_fraction": 0.5, "end_of_feed": end_of_feed,
            "future": fut}


def _mirror(b):
    o, h, l, c = b
    return (200 - o, 200 - l, 200 - h, 200 - c)


def _boundary_cases():
    flat = (100, 100.5, 99.5, 100)
    cases = []
    for d in ("long", "short"):
        cases += [
            _case("tp1_touch_is_not_an_event", [(100, 102.5, 99.5, 101), flat, (101, 104.5, 100, 104)], direction=d),
            _case("tp1_then_original_stop", [(100, 102.5, 99.5, 101), (100, 100, 94.5, 95)], direction=d),
            _case("spanning_bar_stop_before_tp2", [(100, 104.5, 94.5, 100)], direction=d),
            _case("exact_tp2_touch", [(100, 104.0, 99.5, 103)], direction=d),
            _case("exact_stop_touch", [(100, 100.5, 95.0, 96)], direction=d),
            _case("close_only_gap_through_tp2", [(103, 106, 103, 105)], direction=d, intrabar=False),
            _case("close_only_tp1_close_no_event", [(100, 103, 99.5, 102.5), flat], direction=d,
                  intrabar=False),
            _case("ttl_deadline_bar_tp2_fill_wins", [flat, (100, 104.5, 99.5, 101)], direction=d, ttl=2),
            _case("ttl_deadline_no_fill", [flat, flat], direction=d, ttl=2),
            _case("structural_absolute_beats_tp2", [(100, 104.5, 98.5, 98.9)], direction=d,
                  structural=True, precedence="absolute", origin=99.0),
            _case("structural_after_resting_tp2_wins", [(100, 104.5, 98.5, 98.9)], direction=d,
                  structural=True, precedence="after_resting_fills", origin=99.0),
            _case("structural_after_resting_no_fill", [(100, 101, 98.5, 98.9)], direction=d,
                  structural=True, precedence="after_resting_fills", origin=99.0),
            _case("open_at_bar_limit", [flat, flat], direction=d, max_forward=2),
            _case("end_of_feed", [flat, flat], direction=d, end_of_feed=True),
        ]
    return cases


def _account_cases():
    """Current TP2 admission: both sides, passing target, rejected target and losing exit."""
    cases = []
    for direction in ("long", "short"):
        for name, target, bar in [
            ("account_tp2", 110.0, (100, 111, 99, 110)),
            ("account_rejected", 104.0, (100, 104.5, 99, 104)),
            ("account_stop", 110.0, (100, 101, 94, 95)),
            # Either side of the Rs 3,000 line at 0.06 lot: TP2 distance 8.92 nets ~3,002.9,
            # 8.90 nets ~2,998.7 (measured cost 0.26/oz round trip, tax 31.2%, 84 INR/USD).
            ("account_just_above", 108.92, (100, 109.5, 99, 109)),
            ("account_just_below", 108.90, (100, 109.5, 99, 109)),
        ]:
            case = _case(name, [bar], direction=direction)
            case["tp2"] = target if direction == "long" else 200.0 - target
            cases.append(case)
    return cases


@pytest.fixture(scope="module")
def engine():
    return crt_engine_for_test(intrabar_exits=True)


@pytest.fixture(scope="module")
def cases():
    return _boundary_cases() + _account_cases()


@pytest.fixture(scope="module")
def reference(cases, engine):
    return reference_rows(cases, engine)


def _assert_parity(report):
    assert report["n_categorical_mismatches"] == 0, report["mismatches"][:20]
    assert report["max_abs_rr"] <= RR_ABS_TOL and report["max_abs_exit"] <= EXIT_ABS_TOL
    assert report["max_abs_step_sl"] <= EXIT_ABS_TOL and report["max_abs_ledger_sl"] <= EXIT_ABS_TOL


@pytest.mark.parametrize("backend", ["numpy", "torch"])
def test_kernel_matches_live_engine(cases, reference, backend):
    report = compare_walk(reference, walk_cases(cases, backend=backend),
                          exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL)
    assert report["n_compared"] == len(cases)
    _assert_parity(report)


def test_boundary_expectations_under_tp2_final(reference):
    got = {(r["name"], r["direction"]): (r["expected"]["outcome"] or {}).get("outcome",
           r["expected"]["status"]) for r in reference}
    for d in ("long", "short"):
        assert got[("tp1_touch_is_not_an_event", d)] == "TP2"
        assert got[("tp1_then_original_stop", d)] == "STOPPED"
        assert got[("spanning_bar_stop_before_tp2", d)] == "STOPPED"
        assert got[("close_only_gap_through_tp2", d)] == "TP2"
        assert got[("ttl_deadline_bar_tp2_fill_wins", d)] == "TP2"
        assert got[("ttl_deadline_no_fill", d)] == "TIMEOUT"
        assert got[("structural_absolute_beats_tp2", d)] == "STOPPED_STRUCTURAL"
        assert got[("structural_after_resting_tp2_wins", d)] == "TP2"
        assert got[("open_at_bar_limit", d)] == "OPEN_AT_LIMIT"
        assert got[("end_of_feed", d)] == "BACKTEST_END"
    stop = next(r for r in reference if r["name"] == "tp1_then_original_stop" and r["direction"] == "long")
    assert stop["expected"]["outcome"]["exit_price"] == pytest.approx(95.0)   # original stop, no trail


def test_cpu_booking_matches_for_kernel_and_reference(cases, reference):
    import json as _json
    active = _json.loads((_REPO / "configs/production/v2_htfcrt_2026_08.json").read_text(encoding="utf-8"))
    specs = {"XAUUSD": active["instrument_specs"]["XAUUSD"]}
    tax = float(active["capital_management"]["tax_rate_on_profit"])
    policy = NetTargetPolicy.from_capital_management(active["capital_management"], consumer="test")
    kw = dict(instrument="XAUUSD", instrument_specs=specs, usd_inr_rate=84.0, tax_rate=tax,
              tax_basis=active["capital_management"]["tax_basis"], net_target_policy=policy)
    kernel = walk_cases(cases, backend="torch")
    ref_money = book_rows(cases, [r["expected"]["outcome"] for r in reference], **kw)
    ker_money = book_rows(cases, [r["outcome"] for r in kernel], **kw)
    assert len(ref_money) == len(ker_money) == len(cases)
    for a, b in zip(ref_money, ker_money):
        assert a["status"] == b["status"]
        if a["status"] == "REJECTED":
            assert a["reason"] == b["reason"]
        if a["status"] == "BOOKED":
            for k in ("exit_reason", "exit_order", "reconciliation_status", "carry_status"):
                assert a[k] == b[k]
            for k in ("lots", "pnl_inr_pre_tax", "tax_inr", "pnl_inr_net", "capital_after"):
                assert abs(a[k] - b[k]) <= INR_ABS_TOL
            assert a["admission_net_inr"] is not None
            assert abs(a["admission_net_inr"] - b["admission_net_inr"]) <= INR_ABS_TOL
            assert a["capital_after"] == pytest.approx(100_000.0 + a["pnl_inr_net"])
    account = {(c["name"], c["direction"]): m for c, m in zip(cases, ref_money)}
    for direction in ("long", "short"):
        target = account[("account_tp2", direction)]
        assert target["status"] == "BOOKED"
        assert target["pnl_inr_net"] == pytest.approx(target["admission_net_inr"], abs=INR_ABS_TOL)
        assert target["pnl_inr_net"] >= policy.min_net_target_inr(100_000.0)
        assert account[("account_rejected", direction)]["status"] == "REJECTED"
        assert account[("account_stop", direction)]["pnl_inr_net"] < 0
        above = account[("account_just_above", direction)]
        assert above["status"] == "BOOKED"
        assert 3000.0 <= above["admission_net_inr"] <= 3010.0
        assert above["pnl_inr_net"] == pytest.approx(above["admission_net_inr"], abs=INR_ABS_TOL)
        assert above["reconciliation_status"] == "MATCH"
        below = account[("account_just_below", direction)]
        assert below["status"] == "REJECTED" and below["reason"] == "net_target_below_min"
    assert sum(1 for m in ref_money if m["status"] == "BOOKED") > 0


def test_current_adapter_refuses_partial_cases(engine):
    case = _boundary_cases()[0]
    case["partial_tp_enabled"] = True
    with pytest.raises(ValueError, match="TP2-only"):
        reference_rows([case], engine)
    with pytest.raises(ValueError, match="TP2-only"):
        book_rows([case], [None], instrument="XAUUSD", instrument_specs={},
                  usd_inr_rate=84.0, tax_rate=0.312, tax_basis="net_profit_india_fy",
                  net_target_policy=None)


def test_booking_requires_admission_and_complete_inputs():
    case = _boundary_cases()[0]
    kw = dict(instrument="XAUUSD", instrument_specs={}, usd_inr_rate=84.0,
              tax_rate=0.312, tax_basis="net_profit_india_fy", net_target_policy=None)
    with pytest.raises(ValueError, match="every case"):
        book_rows([case], [], **kw)
    with pytest.raises(ValueError, match="admission"):
        book_rows([case], [None], **kw)


def test_ledger_partial_must_match_engine_switch(engine):
    from research.gpu.cpu_reference import _host
    from research.oracle.crt_exit_walk import CRTExitPolicy
    from research.gpu.cpu_reference import _candle
    case = _boundary_cases()[0]
    host = _host(engine, case)                       # tp1_partial False
    with pytest.raises(ValueError, match="tp1_partial"):
        CRTExitPolicy(host, _candle(case["entry_candle"]), 1.0, None, True, 0.5, False)


def _sequence_cases():
    """One account, in order: win, rejected, loss, near-line win, near-line reject, timeout,
    win, then a position still open at its bar limit. Each entry follows the previous exit."""
    plan = [
        ("seq_win", "long", 110.0, [(100, 111, 99, 110)], {}),
        ("seq_rejected", "short", 104.0, [(100, 104.5, 99, 104)], {}),
        ("seq_loss", "long", 110.0, [(100, 101, 94, 95)], {}),
        ("seq_near_win", "short", 108.92, [(100, 109.5, 99, 109)], {}),
        ("seq_near_reject", "long", 108.90, [(100, 109.5, 99, 109)], {}),
        ("seq_timeout", "long", 110.0, [(100, 101, 99, 100.5), (100.5, 101, 99, 100.8)], {"ttl": 2}),
        ("seq_win_2", "short", 110.0, [(100, 111, 99, 110)], {}),
        ("seq_open", "long", 110.0, [(100, 101, 99, 100), (100, 101, 99, 100)], {"max_forward": 2}),
    ]
    cases, start = [], 0
    for name, direction, target, bars, extra in plan:
        case = _case(name, bars, direction=direction, start=start, **extra)
        case["tp2"] = target if direction == "long" else 200.0 - target
        cases.append(case)
        start += len(bars) + 2          # next entry strictly after this case's last bar
    return cases


def _sequence_kw():
    active = json.loads((_REPO / "configs/production/v2_htfcrt_2026_08.json").read_text(encoding="utf-8"))
    cm = active["capital_management"]
    return dict(instrument="XAUUSD", instrument_specs={"XAUUSD": active["instrument_specs"]["XAUUSD"]},
                usd_inr_rate=84.0, tax_rate=float(cm["tax_rate_on_profit"]), tax_basis=cm["tax_basis"],
                net_target_policy=NetTargetPolicy.from_capital_management(cm, consumer="test"),
                capital_inr=100_000.0, risk_fraction=0.03)


def test_sequential_account_matches_after_every_trade(engine):
    from research.gpu.cpu_reference import book_sequence
    cases = _sequence_cases()
    reference = reference_rows(cases, engine)
    kernel = walk_cases(cases, backend="torch")
    _assert_parity(compare_walk(reference, kernel, exit_abs_tol=EXIT_ABS_TOL, rr_abs_tol=RR_ABS_TOL))
    kw = _sequence_kw()
    ref = book_sequence(cases, [r["expected"]["outcome"] for r in reference], **kw)
    ker = book_sequence(cases, [r["outcome"] for r in kernel], **kw)
    for case, a, b in zip(cases, ref, ker):
        assert a["status"] == b["status"], case["name"]
        assert a.get("reason") == b.get("reason"), case["name"]
        assert abs(a["capital_after"] - b["capital_after"]) <= INR_ABS_TOL, case["name"]
        for k in ("lots", "pnl_inr_pre_tax", "tax_inr", "pnl_inr_net", "admission_net_inr"):
            if a["status"] == "BOOKED":
                assert abs(a[k] - b[k]) <= INR_ABS_TOL, (case["name"], k)
    # One balance: every booked trade starts from the previous result, rejections change nothing.
    balance = 100_000.0
    for case, rec in zip(cases, ref):
        if rec["status"] == "BOOKED":
            assert rec["capital_before"] == pytest.approx(balance)
            balance += rec["pnl_inr_net"]
        assert rec["capital_after"] == pytest.approx(balance), case["name"]
    status = {c["name"]: r["status"] for c, r in zip(cases, ref)}
    assert status["seq_rejected"] == "REJECTED" and status["seq_open"] == "OPEN_AT_LIMIT"
    assert status["seq_win"] == status["seq_loss"] == "BOOKED"
    assert {r["exit_reason"] for r in ref if r["status"] == "BOOKED"} >= {"TP2", "STOPPED", "TIMEOUT"}
    near = dict(zip([c["name"] for c in cases], ref))
    assert near["seq_near_reject"]["status"] == "REJECTED"
    # Fixed Rs 3,000 (user 2026-10-29): after a win and a loss the target is still 3,000, so the
    # near-line TP2 (~3,002.9) books exactly as on a fresh account, and no stop loses more.
    assert near["seq_near_win"]["status"] == "BOOKED"
    for rec in ref:
        if rec["status"] == "BOOKED":
            assert rec["pnl_inr_net"] >= -3000.0
            assert rec["lots"] == pytest.approx(0.06)


def test_sequence_refuses_overlap_and_early_open():
    from research.gpu.cpu_reference import book_sequence
    cases = _sequence_cases()
    kw = _sequence_kw()
    overlap = [cases[0], {**cases[1], "entry_candle": cases[0]["entry_candle"]}]
    win = {"outcome": "TP2", "exit_price": cases[0]["tp2"], "duration_candles": 1}
    with pytest.raises(ValueError, match="before the previous position ended"):
        book_sequence(overlap, [win, None], **kw)
    with pytest.raises(ValueError, match="only the last case"):
        book_sequence(cases[:2], [None, None], **kw)

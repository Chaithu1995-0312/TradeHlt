"""Preregistered forward test: the lock, which trades count, and verdicts only at the fixed looks."""
import copy
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import research.asian_continuation_forward_test as ft
from research.asian_continuation import load_frozen_spec

ROOT = Path(__file__).resolve().parents[2]
SPEC = load_frozen_spec(ROOT)
TERMS, IDENTITY = ft.load_registration(ROOT, SPEC)
NOW = datetime(2028, 1, 1)
START = datetime(2026, 12, 26)


def trade(i, r, *, phase="live", side="BUY", lots=0.02, start=START, kind="CLOSE"):
    """A trade whose judged R is exactly r: $10 stop, quote 0.09 wide, target exit, no swap."""
    key = (start + timedelta(days=i)).isoformat()
    sign, cost = (1, 0.26) if side == "BUY" else (-1, 0.35)
    fill = 100.09 if side == "BUY" else 100.0
    opened = {"signal_at": key, "phase": phase, "side": side, "entry": 100.0, "stop": 100.0 - 10 * sign,
              "lots": lots, "bid": 100.0, "ask": 100.09}
    closed = {"kind": kind, "signal_at": key, "exit_by": "TP_HIT", "nights": 0,
              "exit_price": fill + sign * (10 * r + cost)}
    return key, opened, closed


def judge(trades, now=NOW, terms=TERMS):
    return ft.verdict({k: o for k, o, _ in trades}, {k: c for k, _, c in trades if c}, SPEC, terms, now)


def alternating(n, mean, spread=1.4, **kw):
    return [trade(i, mean + (spread if i % 2 else -spread), **kw) for i in range(n)]


@pytest.mark.parametrize("side", ["BUY", "SELL"])
def test_judged_r_uses_the_broker_quote_and_the_registered_costs(side):
    _, opened, closed = trade(0, 0.5, side=side)
    assert ft.judged_r(opened, closed, SPEC, TERMS) == pytest.approx(0.5)
    closed.update(exit_by="TIMEOUT", nights=3)
    swap = 1.07151 if side == "BUY" else 0.46917
    assert ft.judged_r(opened, closed, SPEC, TERMS) == pytest.approx(0.5 - (0.18 + 3 * swap) / 10)
    opened.update(bid=None, ask=None)
    closed.update(exit_by="TP_HIT", nights=0)
    assert ft.judged_r(opened, closed, SPEC, TERMS) == pytest.approx(0.5)


def test_an_unknown_result_is_a_full_stop_out():
    _, opened, _ = trade(0, 0)
    assert ft.judged_r(opened, {"kind": "UNRESOLVED"}, SPEC, TERMS) == pytest.approx(-(10 + 0.09 + 0.44) / 10)


def test_no_average_and_no_verdict_between_looks():
    out = judge(alternating(64, 5.0))
    assert out["status"] == "RUNNING" and out["looks"] == [] and out["next_look_at_trades"] == 65
    assert not any("mean" in key for key in out)


def test_supported_needs_the_lower_bound_above_zero():
    out = judge(alternating(130, 0.45))
    first, second = out["looks"]
    assert first["result"] == "RUNNING" and first["lower_bound_r"] < 0 < second["lower_bound_r"]
    assert out["status"] == "SUPPORTED" and out["next_look_at_trades"] is None
    error = math.sqrt(1.4 ** 2 * 130 / 129 / 130)
    assert second["lower_bound_r"] == pytest.approx(0.45 - 2.46 * error, abs=1e-4)


def test_futility_and_final_results_stand():
    lost = alternating(65, -0.2) + [trade(i, 9.0) for i in range(65, 260)]
    out = judge(lost)
    assert out["status"] == "STOPPED_FUTILE" and len(out["looks"]) == 1
    out = judge(alternating(260, 0.12))
    assert [x["result"] for x in out["looks"]] == ["RUNNING"] * 3 + ["NOT_SUPPORTED"]


def test_late_entries_do_not_count_but_can_block_a_pass():
    good = alternating(130, 0.6)
    late = [trade(i, -4.0, phase="history", start=START + timedelta(hours=12)) for i in range(40)]
    out = judge(good + late)
    assert out["counted_trades"] == 130 and out["late_entries_not_counted"] == 40
    assert out["looks"][-1]["lower_bound_r"] > 0 and out["status"] != "SUPPORTED"


def test_trades_without_a_size_count_and_early_ones_do_not():
    out = judge(alternating(10, 0, lots=None) + [trade(-1, 3.0)])
    assert out["counted_trades"] == 10 and out["counted_without_a_size"] == 10


def test_an_open_trade_waits_and_the_end_date_gives_insufficient():
    trades = alternating(65, 0.1)
    key, opened, _ = trades[-1]
    assert judge(trades[:-1] + [(key, opened, None)])["counted_trades"] == 64
    assert judge(trades[:20], now=datetime(2030, 12, 31))["status"] == "INSUFFICIENT"


def test_any_change_to_a_locked_file_is_refused(tmp_path):
    freeze = json.loads((ROOT / ft.PACKAGE / "freeze.json").read_text())
    names = [*freeze["locked_files"], ft.PACKAGE + "/freeze.json"]
    for name in names:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes((ROOT / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert ft.load_registration(tmp_path, SPEC)[1] == IDENTITY        # Windows line endings are fine
    terms = tmp_path / ft.PACKAGE / "test.json"
    terms.write_text(terms.read_text().replace("1.74", "1.64"))
    with pytest.raises(ValueError, match="files changed"):
        ft.load_registration(tmp_path, SPEC)


def test_a_change_in_behaviour_is_refused():
    spec = copy.deepcopy(SPEC)
    spec["exit"]["target_atr"] = 3.5
    with pytest.raises(ValueError, match="preregistered trades"):
        ft.load_registration(ROOT, spec)

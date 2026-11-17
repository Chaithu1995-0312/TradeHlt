"""
tests/control_plane/test_backtest_lab_api.py
==============================

Floor for ``src/control_plane/backtest_lab_api.py`` — the Backtest Lab page's
run-scoped, period-filtered payload and its launch preparation.

Run-payload tests build a tiny run folder under ``tmp_path`` (four hand-written
trades) so every KPI can be checked against arithmetic done here. The slice test
uses the real XAUUSD corpus and skips cleanly when this clone lacks it.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

import src.control_plane.dashboard_api as dash
from src.control_plane import backtest_lab_api as lab

INSTR = "XAUUSD"
RUN = "run_20250101_000000_XAUUSD__20250101..20250630"
# (opened_at, direction, pnl_rr_net, exit_reason, session ordinal, volatility_regime)
TRADES = [
    ("2025-01-10T10:00:00", "LONG",  1.0,  "TP2",     1.0, 0.0),
    ("2025-02-10T15:00:00", "SHORT", -1.0, "STOPPED", 2.0, 1.0),
    ("2025-03-10T15:00:00", "LONG",  -1.0, "STOPPED", 2.0, 2.0),
    ("2025-05-10T10:00:00", "LONG",  2.0,  "TP2",     1.0, 1.0),
]


@pytest.fixture
def results(tmp_path, monkeypatch):
    run_dir = tmp_path / RUN
    run_dir.mkdir()
    cap = 100_000.0
    with open(run_dir / f"{INSTR}_trades.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trade_id", "opened_at", "closed_at", "direction", "pnl_rr_net", "exit_reason",
                    "session", "volatility_regime", "capital_before", "capital_after", "duration_candles"])
        for i, (ts, d, r, ex, ses, reg) in enumerate(TRADES):
            after = cap * (1 + 0.01 * r)
            w.writerow([f"CRT-{i}", ts, ts, d, r, ex, ses, reg, cap, after, 2])
            cap = after
    (run_dir / f"{INSTR}_summary.json").write_text(json.dumps({
        "config_version": "v_test", "total_pnl_rr_net": 1.0, "win_rate": 0.5, "profit_factor": 1.5,
        "max_drawdown_rr": 2.0, "approved_trades": 4, "state_distribution": {"RANGE": 10},
        "run_id": "run_cfgdump",
    }), encoding="utf-8")
    monkeypatch.setattr(dash, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(lab, "CONFIG_DUMPS_DIR", tmp_path / "dumps")
    return tmp_path


def test_kpis_match_hand_arithmetic(results):
    p = lab.lab_payload(INSTR, RUN)
    assert p["ok"] and p["run_id"] == RUN
    k = p["kpis"]
    assert k["n_trades"] == 4
    assert k["total_r"] == 1.0
    assert k["win_rate_pct"] == 50.0
    assert k["profit_factor"] == 1.5          # 3R won / 2R lost
    assert k["max_dd_r"] == 2.0               # peak +1 -> trough -1
    assert k["expectancy_r"] == 0.25
    assert [e["cum_r"] for e in p["equity"]] == [1.0, 0.0, -1.0, 1.0]
    assert [e["dd_r"] for e in p["equity"]] == [0.0, -1.0, -2.0, 0.0]
    assert p["run"]["walked_range"] == ["2025-01-01", "2025-06-30"]
    assert p["summary_kpis"]["profit_factor"] == 1.5   # unfiltered -> summary echoed
    assert p["stats"]["max_loss_streak"] == 2 and p["stats"]["stop_exits"] == 2


def test_monthly_grid_only_has_traded_months(results):
    grid = {r["year"]: r["cells"] for r in lab.lab_payload(INSTR, RUN)["monthly"]}
    assert list(grid) == [2025]
    assert grid[2025][:5] == [1.0, -1.0, -1.0, None, 2.0]


def test_breakdowns_group_by_session_and_regime(results):
    b = lab.lab_payload(INSTR, RUN)["breakdowns"]
    ses = {r["key"]: r for r in b["session"]}
    assert ses["london"]["trades"] == 2 and ses["london"]["sum_r"] == 3.0
    assert ses["ny"]["trades"] == 2 and ses["ny"]["sum_r"] == -2.0
    assert {r["key"] for r in b["regime"]} == {"LOW", "NORMAL", "HIGH"}


def test_period_filter_restricts_trades_and_drops_summary_echo(results):
    p = lab.lab_payload(INSTR, RUN, start="2025-02-01", end="2025-03-31")
    assert p["kpis"]["n_trades"] == 2 and p["kpis"]["total_r"] == -2.0
    assert p["period"] == {"start": "2025-02-01", "end": "2025-03-31", "filtered": True, "trades_in_run": 4}
    assert p["summary_kpis"] is None


def test_inverted_period_and_foreign_run_fail_closed(results):
    assert lab.lab_payload(INSTR, RUN, start="2025-05-01", end="2025-01-01")["ok"] is False
    assert lab.lab_payload(INSTR, "run_20250101_000000_EURUSD")["ok"] is False
    assert lab.lab_payload("EURUSD", RUN)["ok"] is False


def test_monte_carlo_is_deterministic_and_flags_small_sample(results):
    a = lab.lab_payload(INSTR, RUN)["monte_carlo"]
    b = lab.lab_payload(INSTR, RUN)["monte_carlo"]
    assert a == b
    assert a["paths"] == lab.MC_PATHS and a["insufficient"] is True
    vals = [x["value"] for x in a["final_r"]]
    assert vals == sorted(vals)
    dds = [x["value"] for x in a["max_dd_r"]]
    assert dds == sorted(dds, reverse=True)      # 5th row = worst drawdown tail


def test_walk_forward_windows_cover_the_period(results):
    wf = lab.lab_payload(INSTR, RUN)["walk_forward"]
    assert wf["unit"] == "month"                 # < 6 months -> monthly windows
    assert [r["window"] for r in wf["rows"]] == ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]
    assert wf["rows"][-1]["cum_r_end"] == 1.0


def test_options_list_strategies_and_mark_only_active_launchable(results):
    o = lab.options_payload(INSTR)
    by = {s["config_version"]: s for s in o["strategies"]}
    assert by["v_test"]["n_runs"] == 1 and by["v_test"]["launchable"] is False
    act = lab.active_version()
    if act:
        assert by[act]["launchable"] is True
    assert o["model_sets"] == ["calibrated", "static"]


def test_launch_refusals():
    act = lab.active_version()
    with pytest.raises(lab.LaunchError, match="only the active config"):
        lab.prepare_launch(INSTR, "2025-01-01", "2025-02-01", "calibrated", strategy="not_" + str(act))
    with pytest.raises(lab.LaunchError, match="model set"):
        lab.prepare_launch(INSTR, "2025-01-01", "2025-02-01", "bogus")
    with pytest.raises(lab.LaunchError, match="after end"):
        lab.prepare_launch(INSTR, "2025-03-01", "2025-02-01", "static")


def test_launch_slice_starts_on_htf_grid_and_inherits_clock(tmp_path):
    if lab.corpus_path(INSTR) is None:
        pytest.skip("no XAUUSD M15 corpus in this clone")
    from config_layer.production_config import get_prod_section
    bt = get_prod_section("backtest")
    p = lab.prepare_launch(INSTR, "2025-01-01", "2025-01-31", "static", out_dir=tmp_path)
    path = Path(p["slice"]["path"])
    row0 = int(path.stem.rsplit("-r", 1)[1])
    if bt["htf_clock_basis"] == "count":
        assert row0 % int(bt["htf_candles_per_range"]) == 0
    assert p["slice"]["warmup_bars"] >= int(bt["warmup_candles"])
    # The sidecar is what clock_registry._inherit_from_parent reads (conftest declares pytest's
    # tmp tree in-process, so resolve_clock here would not exercise inheritance itself).
    from data_ingestion.clock_registry import sha256_file
    meta = json.loads(path.with_suffix(".parent.json").read_text(encoding="utf-8"))
    assert meta["derived_corpus_sha256"] == sha256_file(path)
    assert meta["derived_from"]["corpus_sha256"] == sha256_file(lab.corpus_path(INSTR))
    assert p["job_args"]["sweep_age"] is None and p["job_args"]["threshold"] is None


def test_backtest_command_accepts_xauusd_and_scorer():
    from src.control_plane.registry import build_command_line, core_command_specs, merge_command_args
    spec = next(s for s in core_command_specs() if s.id == "backtest.v2")
    args = merge_command_args(spec, {"csv": "data/slices/x.csv", "instrument": "XAUUSD", "scorer": "static",
                                     "sweep_age": None, "decay": None, "threshold": None})
    line = build_command_line(spec, args)
    assert line[2:] == ["--csv", "data/slices/x.csv", "--instrument", "XAUUSD",
                        "--output", "results", "--scorer", "static"]

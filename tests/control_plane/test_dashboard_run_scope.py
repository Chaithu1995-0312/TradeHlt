"""
tests/control_plane/test_dashboard_run_scope.py
==================================

Floor for the run-scoped Executive Overview surface added to
``src/control_plane/dashboard_api.py`` (instrument discovery from disk,
``_resolve_run``, ``executive_payload``) and the ordinal/name session-bucket
mapping real trade CSVs depend on.

No prior test covered this module (``test_control_plane_api.py`` exercises
only the generic job-lifecycle API). ``results/`` and ``logs/`` are gitignored
data trees, so every test here skips cleanly when the fixture it needs is
absent — this floor asserts real-corpus invariants where a run exists, and
never fabricates one, per CLAUDE.md §1.1 evidence discipline.
"""
from __future__ import annotations

import pytest

from src.control_plane.dashboard_api import (
    TradingDashboardAPI,
    _instruments_from_disk,
    _iter_run_dirs,
    _resolve_run,
    _session_bucket_ui,
    _volatility_regime_label,
)


def _any_instrument_with_runs() -> str | None:
    """First instrument (by disk scan) that has at least one backtest run."""
    for name in sorted(_instruments_from_disk()):
        if next(_iter_run_dirs(name), None) is not None:
            return name
    return None


# ── instrument discovery ────────────────────────────────────────────────────

def test_instruments_payload_includes_disk_only_instrument():
    """
    A regression guard for the XAUUSD bug: an instrument with runs on disk but
    absent from the active config's pairs/allowed_symbols must still appear.
    """
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")
    api = TradingDashboardAPI()
    names = api.instruments_payload()["instruments"]
    assert inst in names


# ── run resolution ──────────────────────────────────────────────────────────

def test_resolve_run_latest_and_exact_and_foreign_id():
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")

    runs = list(_iter_run_dirs(inst))
    assert runs, "sanity: _any_instrument_with_runs found none"

    latest = _resolve_run(inst, None)
    assert latest is not None
    assert latest.run_id == runs[-1].run_id  # lexicographic == chronological

    exact = _resolve_run(inst, runs[0].run_id)
    assert exact is not None
    assert exact.run_id == runs[0].run_id

    # Fail-closed: a run_id that exists for a DIFFERENT instrument must not
    # resolve here (prevents cross-coin runid confusion).
    foreign = _resolve_run(inst, "run_00000000_000000_NOT_A_REAL_INSTRUMENT")
    assert foreign is None


def test_resolve_run_none_when_instrument_has_no_runs():
    assert _resolve_run("NOT_A_REAL_INSTRUMENT_XYZ", None) is None


def _make_run(path, inst, trades=True):
    path.mkdir(parents=True)
    name = f"{inst}_trades.csv" if trades else f"{inst}_summary.json"
    (path / name).write_text("{}" if not trades else "trade_id\n", encoding="utf-8")


def test_run_folder_shapes_legacy_range_named_and_nested(tmp_path, monkeypatch):
    """Both ReportWriter folder shapes list and resolve; old ids are unchanged.

    Synthetic tree (no real results/ needed): legacy ``run_<ts>_<INSTR>``,
    config-suffixed, ``__<range>``-suffixed, a nested run (id ``<sub>/<name>``)
    whose folder name repeats a top-level one, plus decoys that must NOT list
    under XAUUSD (another instrument, a run with no trades/summary).
    """
    import src.control_plane.dashboard_api as dash

    inst = "XAUUSD"
    legacy = "run_20260916_101942_XAUUSD"
    cfg = "run_20260922_044800_XAUUSD_v2_htfcrt_2026_08_7de09f62"
    ranged = "run_20260923_072728_XAUUSD__20240522..20260521_v2_htfcrt_2026_08_7de09f62"
    nested = "k23_shadow/run_20260924_194133_XAUUSD__20240522..20260521_v2_cfg_7de09f62"
    dup = "run_fresh_stamp_20260916_2250_XAUUSD/run_20260916_101942_XAUUSD"
    for rid in (legacy, cfg, ranged, nested):
        _make_run(tmp_path / rid, inst)
    _make_run(tmp_path / dup, inst, trades=False)  # summary-only still counts
    _make_run(tmp_path / "run_20260930_000000_BTCUSDXAUUSD__20240101..20240201_x", "BTCUSDXAUUSD")
    _make_run(tmp_path / "run_20260930_000000_EURUSD__20240101..20240201_x", "EURUSD")
    (tmp_path / "run_20261001_000000_XAUUSD__20240101..20240201_empty").mkdir()
    monkeypatch.setattr(dash, "RESULTS_DIR", tmp_path)

    ids = [r.run_id for r in dash._iter_run_dirs(inst)]
    # chronological by run folder name; a repeated name puts top-level first
    assert ids == [legacy, dup, cfg, ranged, nested]

    # legacy id resolves to the same top-level dir it always did
    old = dash._resolve_run(inst, legacy)
    assert old is not None and old.run_dir == tmp_path / legacy
    # range-named + nested runs are openable by the id the picker shows
    for rid in (ranged, nested, dup):
        r = dash._resolve_run(inst, rid)
        assert r is not None and r.run_dir == tmp_path / rid
    assert dash._resolve_run(inst, None).run_id == nested  # latest
    # a run of another instrument never resolves under XAUUSD
    assert dash._resolve_run(inst, "run_20260930_000000_EURUSD__20240101..20240201_x") is None
    assert [r.run_id for r in dash._iter_run_dirs("EURUSD")] == [
        "run_20260930_000000_EURUSD__20240101..20240201_x"]

    payload = dash.TradingDashboardAPI().runs_payload(inst)
    assert [r["run_id"] for r in payload["runs"]] == list(reversed(ids))
    assert payload["runs"][0]["started_at"].startswith("20260924_194133_XAUUSD")


def test_deep_research_runs_list_and_resolve_without_cross_instrument_mix(tmp_path, monkeypatch):
    import src.control_plane.dashboard_api as dash

    name = "run_20261018_201653_BTCUSDT__20260726..20261008_research_cfg"
    first = f"research/mode_c/shared_native/{name}"
    second = f"research/mode_c/recorded_replay/{name}"
    summary_only = "research/_spine_entries/BTCUSDT__v2/run_20261009_212833_BTCUSDT"
    for run_id in (first, second):
        _make_run(tmp_path / run_id, "BTCUSDT")
    _make_run(tmp_path / summary_only, "BTCUSDT", trades=False)
    _make_run(tmp_path / "research/deep/run_20261019_000000_BTCUSD", "BTCUSD")
    (tmp_path / "research/deep/run_20261020_000000_BTCUSDT").mkdir()
    monkeypatch.setattr(dash, "RESULTS_DIR", tmp_path)

    expected = [summary_only, second, first]
    assert [run.run_id for run in dash._iter_run_dirs("BTCUSDT")] == expected
    assert [run["run_id"] for run in dash.TradingDashboardAPI().runs_payload("BTCUSDT")["runs"]] == expected[::-1]
    for run_id in expected:
        assert dash._resolve_run("BTCUSDT", run_id).run_dir == tmp_path / run_id
        assert dash._resolve_run("BTCUSD", run_id) is None
    assert dash._resolve_run("BTCUSDT", "../outside/run_20261018_201653_BTCUSDT") is None


def test_archived_and_hidden_runs_are_not_listed(tmp_path, monkeypatch):
    """results/archive/ is never walked; ids in its hidden_runs.json stay on disk unlisted."""
    import json

    import src.control_plane.dashboard_api as dash

    kept = "run_20261101_120000_XAUUSD"
    moved = "archive/runs_2026-11-01/run_20261028_211249_XAUUSD"
    hidden = "research/deep/run_20261020_000000_XAUUSD"
    nested_kept = "research/new/run_20261102_000000_XAUUSD"
    for rid in (kept, moved, hidden, nested_kept):
        _make_run(tmp_path / rid, "XAUUSD")
    monkeypatch.setattr(dash, "RESULTS_DIR", tmp_path)
    assert [r.run_id for r in dash._iter_run_dirs("XAUUSD")] == [hidden, kept, nested_kept]

    (tmp_path / "archive" / "hidden_runs.json").write_text(
        json.dumps({"run_ids": [hidden]}), encoding="utf-8")
    assert [r.run_id for r in dash._iter_run_dirs("XAUUSD")] == [kept, nested_kept]
    assert dash._resolve_run("XAUUSD", hidden) is None
    assert (tmp_path / hidden).is_dir()

    (tmp_path / "archive" / "hidden_runs.json").write_text(json.dumps({"run_ids": hidden}), encoding="utf-8")
    with pytest.raises(ValueError, match="run_ids"):
        list(dash._iter_run_dirs("XAUUSD"))


# ── executive_payload ───────────────────────────────────────────────────────

def test_executive_payload_unknown_run_id_is_not_ok():
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")
    api = TradingDashboardAPI()
    out = api.executive_payload(inst, "run_00000000_000000_" + inst)
    assert out["ok"] is False


def test_executive_payload_kpi_self_consistency():
    """expectancy_rr * n_trades must reconstruct total_pnl_rr_net (both are
    derived from the same trade list; divergence would mean a bug in either
    the KPI block or the pnl_over_time aggregation)."""
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")
    api = TradingDashboardAPI()
    out = api.executive_payload(inst)  # latest run
    assert out["ok"] is True
    kpis = out["kpis"]
    n = kpis["n_trades"]
    if n:
        assert kpis["expectancy_rr"] * n == pytest.approx(kpis["total_pnl_rr_net"], abs=1e-3)
    # Opportunity density rows carry exactly 12 cells (Jan..Dec) when present.
    for row in out["opportunity_density"]:
        assert len(row["cells"]) == 12
    assert out["alerts"]["status"] == "yet_to_integrate"


def test_runs_payload_newest_first_and_scoped_to_instrument():
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")
    api = TradingDashboardAPI()
    out = api.runs_payload(inst)
    ids = [r["run_id"] for r in out["runs"]]
    assert ids
    assert ids == sorted(ids, key=lambda run_id: (run_id.rsplit("/", 1)[-1], run_id), reverse=True)
    for row in out["runs"]:
        assert row["instrument"] == inst
        resolved = _resolve_run(inst, row["run_id"])
        assert resolved is not None and resolved.instrument == inst
        assert str(resolved.run_dir) == row["dir"]


# ── session bucket mapping (what real trade CSVs carry) ────────────────────

@pytest.mark.parametrize(
    "value,expected",
    [
        ("3.0", "overlap"),      # ordinal float form (OVERLAP), as emitted by backtest_v2
        ("0", "asian"),
        ("1", "london"),
        ("2", "ny"),
        ("NEWYORK", "ny"),
        ("NEW_YORK", "ny"),
        ("overlap", "overlap"),  # already-named, case-insensitive
        (None, None),
        ("", None),
        ("garbage", None),
    ],
)
def test_session_bucket_ui_mapping(value, expected):
    assert _session_bucket_ui(value) == expected


# ── volatility regime label mapping (what real trade CSVs carry) ───────────

@pytest.mark.parametrize(
    "value,expected",
    [
        (0, "LOW"), (1, "NORMAL"), (2, "HIGH"),
        ("0.0", "LOW"), ("1.0", "NORMAL"), ("2.0", "HIGH"),  # ordinal float-string form
        (None, None),
        ("", None),
        ("garbage", None),
        (3, None),  # out-of-range ordinal — never invent a 4th label
    ],
)
def test_volatility_regime_label_mapping(value, expected):
    assert _volatility_regime_label(value) == expected


def test_trades_payload_carries_conf_and_regime_fields():
    """Regression guard for the page1_runtime.jsx `t.conf.toFixed` crash: every
    trade record must carry a numeric risk_score and a resolved regime label
    (or an explicit None), never a missing key."""
    inst = _any_instrument_with_runs()
    if inst is None:
        pytest.skip("no results/run_*_<INSTR>/ fixtures on disk in this clone")
    api = TradingDashboardAPI()
    out = api.trades_payload(inst)
    for r in out["records"]:
        assert "risk_score" in r
        assert "volatility_regime_label" in r
        if r["risk_score"] is not None:
            assert isinstance(r["risk_score"], float)
        if r["volatility_regime_label"] is not None:
            assert r["volatility_regime_label"] in ("LOW", "NORMAL", "HIGH")

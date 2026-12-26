"""Floor for `charts.chart_api.chart_payload` (CH-trade-chart-tab, 2026-09-10).

The dashboard's `/api/chart_series` endpoint (`src/control_plane/server.py`) is a thin
route over this function; this floor tests the function directly, matching
`tests/control_plane/test_dashboard_run_scope.py`'s discipline (skip cleanly when a real
`results/run_*_<INSTR>/` fixture is absent; never fabricate one).

Every scenario that needs a REAL run uses whatever XAUUSD run already exists on disk
(read-only) rather than writing new ones under `results/` — a gitignored data tree other
concurrent sessions also write to (CLAUDE.md §1.1 / memory: concurrent-sessions gotcha).
The corpus-mismatch / degrade-path tests instead monkeypatch a resolved `RunContext`'s
`events_path` at a temp file, so they never depend on real fixtures at all.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from charts import chart_api                                    # noqa: E402
from control_plane.dashboard_api import _instruments_from_disk, _iter_run_dirs  # noqa: E402


def _any_xauusd_run():
    """First real XAUUSD run on disk, or None. XAUUSD is the standing probe corpus
    (CLAUDE.md §1.5) so this is the instrument every other chart test also targets."""
    if "XAUUSD" not in _instruments_from_disk():
        return None
    return next(_iter_run_dirs("XAUUSD"), None)


# ── fixture-independent: unknown run always fails closed ───────────────────

def test_chart_payload_unknown_run_is_ok_false():
    d = chart_api.chart_payload("XAUUSD", "run_totally_not_a_real_run_id")
    assert d["ok"] is False
    assert "error" in d and d["error"]


def test_chart_payload_unsupported_timeframe_is_ok_false():
    d = chart_api.chart_payload("XAUUSD", None, timeframe="M5")
    assert d["ok"] is False
    assert "timeframe" in d["error"]


# ── real-fixture scenarios (skip cleanly if absent) ─────────────────────────

def test_chart_uses_saved_corpus_and_rejects_changed_bytes(monkeypatch, tmp_path):
    from control_plane import dashboard_api as dash

    data = tmp_path / "data"
    data.mkdir()
    source = data / "saved_slice.csv"
    source.write_text("original corpus", encoding="utf-8")
    digest = chart_api.cs.sha256_file(source)
    run = dash.RunContext(tmp_path, "XAUUSD", "nested/saved-run")
    run.summary_path.write_text(json.dumps({"run_id": "r1", "dataset_hash": digest}), encoding="utf-8")
    (tmp_path / "run_manifest.json").write_text(json.dumps({
        "run_id": "r1", "instrument": "XAUUSD",
        "corpus": {"ssot": {"corpus_path": "data/saved_slice.csv", "corpus_sha256": digest,
                            "instrument": "XAUUSD", "timeframe": "M15", "timestamp_clock": "UTC"}},
    }), encoding="utf-8")
    run.trades_path.write_text(
        "trade_id,opened_at,closed_at,direction\nT1,2024-12-31T16:00:00,2024-12-31T16:15:00,SHORT\n",
        encoding="utf-8",
    )
    stamp = datetime(2024, 12, 31, 16)
    bars = [chart_api.cs.Candle(stamp + timedelta(minutes=m), 100, 101, 99, 100) for m in (0, 15)]
    seen = []

    def load_candles(path, instrument):
        seen.append(path)
        return bars

    monkeypatch.setattr(dash, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(dash, "_resolve_run", lambda *_: run)
    monkeypatch.setattr(chart_api, "_integrity_cached", lambda *_: {"decision": "APPROVE"})
    monkeypatch.setattr(chart_api.cs, "load_base_candles", load_candles)
    monkeypatch.setattr(chart_api.cs, "build_config_pin", lambda _i, path, **_kw: {
        "corpus_sha256": chart_api.cs.sha256_file(path),
    })

    payload = chart_api.chart_payload("XAUUSD", run.run_id)
    assert seen == [source.resolve()]
    assert payload["recorded_clock"]["status"] == "RESOLVED"
    assert [trade["trade_id"] for trade in payload["trades"]] == ["T1"]

    source.write_text("changed corpus", encoding="utf-8")
    refused = chart_api.chart_payload("XAUUSD", run.run_id)
    assert refused["ok"] is False and "hash does not match" in refused["error"]
    assert seen == [source.resolve()]


def test_chart_payload_limit_clamped_and_window_is_tail():
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15", limit=25)
    assert d["ok"] is True
    assert len(d["bars"]) == 25

    d_over = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15",
                                      limit=999999)
    assert len(d_over["bars"]) <= chart_api.MAX_LIMIT
    # tail window: the smaller request's last bar is the larger request's last bar too.
    assert d["bars"][-1]["time"] == d_over["bars"][-1]["time"]


def test_chart_payload_timeframe_aggregation_keeps_arrays_aligned():
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    for tf in ("M15", "H4", "D1"):
        d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe=tf, limit=40)
        assert d["ok"] is True, d.get("error")
        n = len(d["bars"])
        assert n > 0
        assert len(d["crt_state"]["engine"]["states"]) == n
        assert len(d["crt_state"]["resolver"]["states"]) == n


def test_chart_payload_integrity_decision_present():
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15", limit=10)
    assert d["ok"] is True
    assert d["integrity"]["decision"] in ("APPROVE", "WARN", "REJECT")


def test_chart_payload_resolver_reports_a_status_regardless_of_cache_state():
    """The resolver cache is built OFFLINE (scripts/analysis/build_resolver_overlay.py)
    and may or may not exist in a given clone/CI run — either is a valid, honest state,
    never a crash or a fabricated track."""
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15", limit=10)
    assert d["ok"] is True
    source = d["crt_state"]["resolver"]["source"]
    assert source.startswith("RESOLVED:") or source.startswith("UNAVAILABLE:")


def test_chart_payload_gap_bands_are_time_ordered_windows():
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15", limit=2000)
    assert d["ok"] is True
    for g in d["gap_bands"]:
        assert g["from"] < g["to"]
        assert g["span_minutes"] > 0


def test_gap_bands_use_the_displayed_timeframe_cadence():
    """H4 bars 4h apart are not gaps; a weekend is. MN1 has no fixed cadence -> none."""
    from types import SimpleNamespace
    t0 = datetime(2026, 5, 18, 1, 0)            # Monday
    times = [t0 + timedelta(hours=4 * i) for i in range(6)]
    times.append(times[-1] + timedelta(days=3))  # weekend-sized jump
    bars = [SimpleNamespace(timestamp=t) for t in times]

    h4 = chart_api._gap_bands_for(bars, "H4")
    assert [g["span_minutes"] for g in h4] == [4320.0]
    assert len(chart_api._gap_bands_for(bars, "M15")) == 6
    assert chart_api._gap_bands_for(bars, "MN1") == []


def test_integrity_skips_only_the_path_rule_for_hash_verified_saved_runs(monkeypatch, tmp_path):
    from data_ingestion import dataset_integrity
    calls = []

    def fake_validate(path, **kw):
        calls.append(kw)
        return {"decision": "WARN", "hard_failures": [], "warnings": ["gap"], "missing_pct": 0.1}

    monkeypatch.setattr(dataset_integrity, "validate_dataset", fake_validate)
    monkeypatch.setattr(chart_api, "_INTEGRITY_CACHE", {})
    csv_path = tmp_path / "XAUUSD_W2026-05-21-to-2026-08-19.csv"
    csv_path.write_text("x\n")

    verified = chart_api._integrity_cached(csv_path, "XAUUSD", True)
    plain = chart_api._integrity_cached(csv_path, "XAUUSD")
    assert calls[0]["cfg_override"] == {"enforce_path_consistency": False}
    assert calls[0]["bar_minutes"] == 15
    assert "cfg_override" not in calls[1]          # separate cache entry, full rules
    assert verified["warnings"] == ["gap", chart_api._SAVED_RUN_PATH_NOTE]
    assert plain["warnings"] == ["gap"]


def _saved_manifest(path: str) -> tuple:
    from types import SimpleNamespace
    run = SimpleNamespace(instrument="XAUUSD")
    summary = {"run_id": "r1", "dataset_hash": "abc"}
    manifest = {"run_id": "r1", "instrument": "XAUUSD", "corpus": {"ssot": {
        "corpus_path": path, "corpus_sha256": "abc", "instrument": "XAUUSD", "timeframe": "M15"}}}
    return run, summary, manifest


@pytest.mark.parametrize("rel", ["data/mt5/XAUUSD_M15.csv", "results/studies/s1/inputs/XAUUSD_W.csv"])
def test_saved_chart_corpus_accepts_data_and_results(tmp_path, rel):
    target = tmp_path / rel
    target.parent.mkdir(parents=True)
    target.write_text("x\n")
    path, digest = chart_api._saved_chart_corpus(*_saved_manifest(rel), tmp_path)
    assert path == target.resolve() and digest == "abc"


@pytest.mark.parametrize("rel", ["results/../outside.csv", "other/XAUUSD.csv", "results/s1/XAUUSD.txt"])
def test_saved_chart_corpus_refuses_paths_outside_or_non_csv(tmp_path, rel):
    target = (tmp_path / rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("x\n")
    with pytest.raises(ValueError):
        chart_api._saved_chart_corpus(*_saved_manifest(rel), tmp_path)


# ── degrade path: corpus/run mismatch, via a monkeypatched events file ──────

def test_chart_payload_engine_track_unavailable_on_corpus_mismatch(monkeypatch, tmp_path):
    """Wiring test for the fail-closed path `track_from_events` already proves in
    isolation (test_track_from_events.py): if a run's events.jsonl doesn't line up with
    the bound corpus, `chart_payload` must still return bars (ok:true) with an
    UNAVAILABLE engine-state source, never raise and never fabricate colour."""
    run = _any_xauusd_run()
    if run is None:
        pytest.skip("no results/run_*_XAUUSD/ fixture on disk in this clone")

    bad_events = tmp_path / "XAUUSD_events.jsonl"
    bad_events.write_text(json.dumps({
        "event": "STATE_TRANSITION", "timestamp": "1999-01-01T00:00:00",
        "candle_index": 0, "state_from": "RANGE", "state_to": "SWEEP",
    }) + "\n", encoding="utf-8")

    from control_plane import dashboard_api as dash

    real_resolve = dash._resolve_run

    def _patched(instrument, run_id=None):
        r = real_resolve(instrument, run_id)
        if r is not None:
            r.events_path = bad_events
        return r

    monkeypatch.setattr(dash, "_resolve_run", _patched)

    d = chart_api.chart_payload("XAUUSD", run.run_id, timeframe="M15", limit=10)
    assert d["ok"] is True
    assert len(d["bars"]) == 10
    assert d["crt_state"]["engine"]["source"].startswith("UNAVAILABLE")


def test_m30_candles_pair_m15_bars_and_drop_the_open_bucket():
    start = datetime(2026, 11, 18, 23)
    bars = [chart_api.cs.Candle(start + timedelta(minutes=15 * i), 100 + i, 102 + i, 99 + i, 101 + i)
            for i in range(5)]
    m30 = chart_api.cs.to_timeframe(bars, "M30")
    assert [b.timestamp for b in m30] == [start, start + timedelta(minutes=30)]
    assert (m30[0].open, m30[0].high, m30[0].low, m30[0].close) == (100, 103, 99, 102)
    assert chart_api.cs.downsample_states(bars, list("ABCDE"), m30, "M30") == ["B", "D"]


def test_recorded_foundings_project_onto_m30_bars():
    from charts.recorded_foundings import project_founding_ids
    start = datetime(2026, 11, 18, 23)
    bars = [chart_api.cs.Candle(start + timedelta(minutes=15 * i), 100, 101, 99, 100) for i in range(5)]
    m30 = chart_api.cs.to_timeframe(bars, "M30")
    assert project_founding_ids(bars, ["a", None, None, "b", None], m30, "M30", None) == [["a"], ["b"]]

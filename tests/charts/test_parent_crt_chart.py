"""Parent CRT chart evidence and causal projection regressions."""
from datetime import datetime, timedelta
import json
from types import SimpleNamespace

from charts import chart_series
from charts import parent_crt_overlay as overlay
from config_layer.crt_engine_v2 import Candle
from features.market_calendar import UTC_CALENDAR, get_calendar
from governance.run_identity import CandleFeedIdentity


def _bars():
    start = datetime(2026, 8, 3)
    levels = [(100, 110, 90, 100), (106, 112, 96, 105),
              (105, 107, 92, 95), (97, 101, 95, 100)]
    return [
        Candle(start + timedelta(hours=hour, minutes=minute), *ohlc, volume=1.0, index=index)
        for index, (hour, minute, ohlc) in enumerate(
            (hour, minute, ohlc) for hour, ohlc in enumerate(levels) for minute in (0, 15, 30, 45)
        )
    ]


def _manifest(bars):
    return {"corpus": {"start": bars[0].timestamp.isoformat(), "end": bars[-1].timestamp.isoformat(),
                       "rows": len(bars), "ssot": {"timestamp_clock": "UTC"}}}


def _parent():
    return {"enabled": True, "timeframe": "H4", "htf_state": {
        "expansion_min_range_ratio": 1.2, "accumulation_max_range_ratio": 0.7,
        "distribution_min_range_ratio": 1.0,
    }}


def _recorded_row():
    return {"phase": "LIVE", "parent_timeframe": "H4", "parent_enabled": True,
            "parent_crt_state": "RANGE_C1", "parent_bias": "NONE",
            "parent_range_h_ref": 108, "parent_range_l_ref": 92,
            "parent_closed_this_bar": True, "parent_last_close_ts": "2026-08-02T20:00:00",
            "htf_state": "ACCUMULATION", "objective_status": "NONE"}


def test_parent_rows_use_closed_prefix_and_do_not_replace_recorded_gaps():
    bars = _bars()
    manifest = _manifest(bars)
    trace = (_parent(), {bars[0].timestamp: (bars[0], _recorded_row())})
    result = overlay.build_tracks(bars, bars, "M15", UTC_CALENDAR, manifest, trace, None)
    tracks = {(track["timeframe"], track["source"]): track["samples"] for track in result["tracks"]}

    recorded = tracks[("H4", "recorded")]
    assert recorded[0]["range_high"] == 108
    assert recorded[1]["state"] is None and "No recorded" in recorded[1]["reason"]
    assert tracks[("H4", "reconstructed")][0]["state"] is None
    assert all(sample["state"] is None for sample in tracks[("D1", "reconstructed")])
    h1 = tracks[("H1", "reconstructed")]
    assert [h1[i]["state"] for i in (3, 4, 8, 12)] == [
        None, "RANGE_C1", "MANIPULATION_C2", "DISTRIBUTION_C3",
    ]
    assert h1[8]["bias"] == "NONE" and h1[8]["swept_side"] == "HIGH"
    assert h1[-1]["bias"] == "SHORT" and h1[-1]["sweep_price"] == 112
    assert h1[-1]["period_open"] == "2026-08-03T02:00:00+00:00"
    assert h1[-1]["period_close"] == "2026-08-03T03:00:00+00:00"
    assert h1[-1]["available_at_close"] == "2026-08-03T03:15:00+00:00"

    display = bars[9:12]
    cropped = overlay.build_tracks(bars, display, "M15", UTC_CALENDAR, manifest, trace, None)
    assert cropped["tracks"][-1]["samples"] == h1[9:12]
    hourly = chart_series.to_timeframe(bars, "H1", UTC_CALENDAR)
    grouped = overlay.build_tracks(bars, hourly, "H1", UTC_CALENDAR, manifest, trace, None)
    assert grouped["tracks"][-1]["samples"][-1]["state"] == "MANIPULATION_C2"
    assert grouped["tracks"][-1]["samples"][-1]["transitions"] == 1


def test_calendar_close_and_first_observation_are_separate_across_weekend():
    calendar = get_calendar("fx_metals")
    before = Candle(datetime(2026, 10, 30, 20, 45), 100, 110, 90, 100, volume=1)
    after = Candle(datetime(2026, 11, 1, 23), 100, 110, 90, 100, volume=1)
    bars = [before, after]
    result = overlay.build_tracks(bars, bars, "M15", calendar, _manifest(bars),
                                  (_parent(), {}), "Missing trace")
    daily = result["tracks"][0]["samples"]
    assert daily[0]["state"] is None
    assert daily[1]["period_close"] == "2026-10-30T21:00:00+00:00"
    assert daily[1]["available_on_bar"] == "2026-11-01T23:00:00+00:00"
    assert daily[1]["available_at_close"] == "2026-11-01T23:15:00+00:00"


def test_trace_rejects_foreign_row_and_retains_config_for_reconstruction(tmp_path):
    bars = _bars()
    directory = tmp_path / "logs" / "bar_structure" / "run_saved"
    directory.mkdir(parents=True)
    path = directory / "XAUUSD_bar_structure.jsonl"
    digest = "a" * 64
    summary = {"run_id": "run_saved", "dataset_hash": digest,
               "config_version": "saved", "config_hash": "saved-hash"}
    identity = {"run_id": "run_saved", "instrument": "XAUUSD", "timeframe": "M15",
                "corpus_sha256": digest, "config_version": "saved", "config_hash": "saved-hash"}
    (directory / "manifest.json").write_text(json.dumps({
        "emitted_by": "runtime.bar_structure_snapshot", "status": "finished",
        "jsonl": path.name, "rows": 1, "identity": identity,
        "config": {"version": "saved", "config_hash": "saved-hash", "parent_crt": _parent()},
    }), encoding="utf-8")
    row = {**identity, **_recorded_row(), "emitted_by": "runtime.bar_structure_snapshot",
           "timestamp_basis": "canonical_utc", "bar_index": 0, "timestamp": bars[0].timestamp.isoformat(),
           **{key: getattr(bars[0], key) for key in ("open", "high", "low", "close", "volume")}}
    path.write_text(json.dumps(row), encoding="utf-8")
    trace, error = overlay.load_trace(tmp_path, summary, identity, "XAUUSD", digest)
    assert error is None and trace[1][bars[0].timestamp][1]["parent_crt_state"] == "RANGE_C1"
    path.write_text(json.dumps({**row, "run_id": "different_run"}), encoding="utf-8")
    trace, error = overlay.load_trace(tmp_path, summary, identity, "XAUUSD", digest)
    assert "identity" in error and trace == (_parent(), {})


def test_process_local_snapshot_requires_exact_sealed_candles(tmp_path, monkeypatch):
    import pytest

    bars = _bars()
    path = tmp_path / "saved.csv"
    path.write_text("saved source", encoding="utf-8")
    digest = chart_series.sha256_file(path)
    feed = CandleFeedIdentity(bars, corpus_sha256=digest, rows=len(bars))
    for bar in bars:
        feed.admit(bar)
    expected = feed.finish()
    monkeypatch.setattr(overlay, "read_crt_consumer_artifacts", lambda *a, **kw: {
        "identity_evidence": "BOUND_VERIFIED",
        "identity": SimpleNamespace(crt_run_binding={"feed": expected}),
    })
    manifest = _manifest(bars)
    manifest["run_id"] = "run_saved"
    manifest["corpus"]["ssot"]["clock"] = {"origin": "in_process"}
    trace = (_parent(), {bar.timestamp: (bar, {}) for bar in bars})
    assert overlay.archived_candles(path, manifest, trace, tmp_path, digest) == bars
    bars[-1].close += 1
    with pytest.raises(ValueError, match="differs from the sealed stream"):
        overlay.archived_candles(path, manifest, trace, tmp_path, digest)


def test_process_local_snapshot_can_use_the_pinned_csv_without_a_trace(tmp_path, monkeypatch):
    import pytest
    from data_ingestion.clock_registry import load_clocks

    bars = _bars()
    path = tmp_path / "saved.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n" +
        "".join(f"{bar.timestamp},{bar.open},{bar.high},{bar.low},{bar.close},{bar.volume}\n" for bar in bars),
        encoding="utf-8",
    )
    digest = chart_series.sha256_file(path)
    feed = CandleFeedIdentity(bars, corpus_sha256=digest, rows=len(bars))
    for bar in bars:
        feed.admit(bar)
    expected = feed.finish()
    monkeypatch.setattr(overlay, "read_crt_consumer_artifacts", lambda *a, **kw: {
        "identity_evidence": "BOUND_VERIFIED",
        "identity": SimpleNamespace(crt_run_binding={"feed": expected}),
    })
    manifest = _manifest(bars)
    manifest.update(run_id="run_saved", instrument="XAUUSD")
    clock = {**load_clocks()["constructed_utc"].describe(), "origin": "in_process"}
    manifest["corpus"]["ssot"]["clock"] = clock
    projected = overlay.archived_candles(path, manifest, None, tmp_path, digest)
    assert [bar.timestamp for bar in projected] == [bar.timestamp for bar in bars]

    clock["timezone"] = "America/New_York"
    with pytest.raises(ValueError, match="clock definition differs"):
        overlay.archived_candles(path, manifest, None, tmp_path, digest)


def test_project_supports_m30_display_bars():
    start = datetime(2026, 11, 18, 23)
    run_bars = [Candle(start + timedelta(minutes=15 * i), 100, 101, 99, 100) for i in range(4)]
    samples = {bar.timestamp: {"state": state} for bar, state in zip(run_bars, "AABB")}
    shown = [run_bars[0], run_bars[2]]
    rows = overlay._project(samples, run_bars, shown, "M30", None, None)
    assert [row["state"] for row in rows] == ["A", "B"]
    assert [row["transitions"] for row in rows] == [0, 1]

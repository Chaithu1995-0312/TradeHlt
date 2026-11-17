"""Recorded clocks and refusal evidence: no inference of missing trades or profits."""
import csv
from datetime import datetime
import hashlib
import json
from types import SimpleNamespace

import pytest

from charts import recorded_run_evidence as evidence
from charts.chart_api import _read_trades, _read_event_pins
from data_ingestion.clock_contract import ClockDef


@pytest.fixture
def archive(tmp_path, monkeypatch):
    clock = ClockDef("test_broker", "mt5", "Test", "America/New_York", "17:00")
    monkeypatch.setattr("data_ingestion.clock_registry.load_clocks", lambda:{"test_broker":clock})
    run = SimpleNamespace(run_dir=tmp_path, instrument="XAUUSD",
                          trades_path=tmp_path/"XAUUSD_trades.csv",events_path=tmp_path/"XAUUSD_events.jsonl")
    (tmp_path/"run_manifest.json").write_text(json.dumps({"run_id":"r1","instrument":"XAUUSD"}))
    with run.trades_path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=["trade_id","opened_at","closed_at"])
        writer.writeheader();writer.writerow({"trade_id":"T1","opened_at":"2024-06-04T18:45:00","closed_at":"2024-06-04T19:00:00"})
    run.events_path.write_text(json.dumps({"event":"FILTER_REJECTED","timestamp":"2024-06-04T18:45:00","reason":"off_session:OFF_SESSION"})+"\n")
    summary={"run_id":"r1","dataset_hash":"corpus"}
    bindings=tmp_path/"bindings.json"
    bindings.write_text(json.dumps({"bindings":[{"run_id":"r1","instrument":"XAUUSD","corpus_sha256":"corpus",
        "timestamp_clock":"source","clock_id":"test_broker","files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (tmp_path/"run_manifest.json",run.events_path,run.trades_path)}}]}))
    return run,summary,bindings


def test_archival_binding_normalizes_dst_and_keeps_recorded_dates(archive):
    run,summary,binding=archive
    clock=evidence.recorded_clock(run,summary,corpus_sha="corpus",bindings_path=binding)
    assert clock.status=="RESOLVED"
    assert clock.convert("2024-06-04T18:45:00")=="2024-06-04T15:45:00"
    assert clock.convert("2024-11-12T15:30:00")=="2024-11-12T13:30:00"
    assert clock.event_times([datetime(2024,6,4,15,45)])==[datetime(2024,6,4,18,45)]
    rows=_read_trades(run.trades_path,"XAUUSD",datetime(2024,6,4,15,40),datetime(2024,6,4,15,50),clock.convert)
    assert rows[0]["opened_at"]=="2024-06-04T15:45:00"
    assert rows[0]["source_opened_at"]=="2024-06-04T18:45:00"


def test_changed_archive_and_wrong_corpus_refuse_clock_binding(archive):
    run,summary,binding=archive
    assert evidence.recorded_clock(run,summary,corpus_sha="other",bindings_path=binding).status=="UNAVAILABLE"
    run.events_path.write_text("changed")
    clock=evidence.recorded_clock(run,summary,bindings_path=binding)
    assert clock.status=="UNAVAILABLE" and "hash mismatch" in clock.note


def test_explicit_utc_manifest_is_not_converted_twice(archive):
    run,summary,_=archive
    (run.run_dir/"run_manifest.json").write_text(json.dumps({"run_id":"r1","instrument":"XAUUSD",
        "corpus":{"ssot":{"timestamp_clock":"UTC","corpus_sha256":"corpus"}}}))
    clock=evidence.recorded_clock(run,summary,corpus_sha="corpus")
    assert clock.basis=="UTC"
    assert clock.convert("2024-06-04T15:45:00")=="2024-06-04T15:45:00"
    assert clock.convert("2024-06-04T18:45:00+03:00")=="2024-06-04T15:45:00"


def test_unknown_clock_does_not_guess_from_matching_timestamps(archive):
    run,summary,binding=archive
    binding.write_text('{"bindings":[]}')
    clock=evidence.recorded_clock(run,summary,bindings_path=binding)
    assert clock.status=="UNAVAILABLE"
    row=evidence.rejection_evidence(run,clock)["rows"][0]
    assert row["timestamp"] is None and row["source_timestamp"]=="2024-06-04T18:45:00"


def test_rejections_use_events_not_empty_summary_and_report_partial_input(archive):
    run,_,_=archive
    run.events_path.write_text(run.events_path.read_text()+"broken json\n"+json.dumps({
        "event":"CONFIRMATION_FAILED","timestamp":"2024-06-04T16:00:00","reason":"timeout"})+"\n")
    result=evidence.rejection_evidence(run,evidence.RecordedClock("RESOLVED","UTC"),limit=1)
    assert result["status"]=="partial" and result["malformed_lines"]==1
    assert result["total"]==2 and result["truncated"]
    assert result["reason_counts"]=={"off_session:OFF_SESSION":1,"timeout":1}
    assert "pnl" not in result["rows"][0]


def test_event_pins_filter_using_converted_clock(archive):
    run,summary,binding=archive
    clock=evidence.recorded_clock(run,summary,bindings_path=binding)
    run.events_path.write_text(json.dumps({"event":"RESET","timestamp":"2024-06-04T18:45:00"})+"\n")
    pins=_read_event_pins(run.events_path,datetime(2024,6,4,15,40),datetime(2024,6,4,15,50),clock.convert)
    assert pins[0]["timestamp"]=="2024-06-04T15:45:00"
    assert pins[0]["source_timestamp"]=="2024-06-04T18:45:00"


def test_run_payload_exposes_rejections_and_normalized_trade_clock(archive, monkeypatch):
    from control_plane import backtest_lab_api as lab
    run,summary,binding=archive
    run.run_id="r1"
    run.summary_path=run.run_dir/"XAUUSD_summary.json"
    run.summary_path.write_text(json.dumps(summary))
    monkeypatch.setattr(evidence,"BINDINGS",binding)
    monkeypatch.setattr(lab,"_resolve_run",lambda *args:run)
    monkeypatch.setattr(lab,"_walked_range",lambda *args:(("2024-06-04","2024-06-04"),"test fixture"))
    payload=lab.lab_payload("XAUUSD","r1")
    assert payload["recorded_clock"]["status"]=="RESOLVED"
    assert payload["trades"][0]["opened_at"]=="2024-06-04T15:45:00"
    assert payload["funnel"]["rejection_reasons"]=={"off_session:OFF_SESSION":1}
    assert payload["rejected_setups"]["rows"][0]["timestamp"]=="2024-06-04T15:45:00"


def test_invalid_event_kind_and_bad_manifest_are_explicit(archive):
    run,summary,binding=archive
    run.events_path.write_text('{"event":{}}\n')
    result=evidence.rejection_evidence(run,evidence.RecordedClock("RESOLVED","UTC"))
    assert result["status"]=="partial" and result["malformed_lines"]==1
    (run.run_dir/"run_manifest.json").write_text('[]')
    assert evidence.recorded_clock(run,summary,bindings_path=binding).status=="UNAVAILABLE"

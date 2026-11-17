"""Recorded packets are reusable typed evidence, not implicit execution grants."""
import json
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest

from charts.recorded_foundings import load_recorded_foundings, founding_track, project_founding_ids
from config_layer.crt_setup_handover import SetupHandover, HandoverError, _identity, validate_handover
from tests.test_crt_setup_handover import _pending, _next

SHA = "a" * 64


@pytest.fixture
def recorded(tmp_path):
    from runtime.backtest_v2 import ReportWriter
    engine, bar = _pending(resting=True)
    packet = engine.state.construction_handover
    instrument = "XAUUSD"
    writer = ReportWriter(str(tmp_path), instrument, run_id="typed-founding-test")
    events_path = writer._write_events([e.to_dict() for e in engine.state.event_log],
                                       run_id=writer.run_id)
    manifest = {"run_id": writer.run_id, "instrument": instrument, "timeframe": "M15",
                "corpus": {"ssot": {"corpus_sha256": SHA, "instrument": instrument, "timeframe": "M15"}},
                "artifacts": {"events": events_path}}
    root = writer.output_dir
    (root / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with open(events_path, encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    return root, engine, bar, packet, rows, manifest


def _load(recorded, **kwargs):
    root, engine, bar, packet, rows, manifest = recorded
    args = dict(run_id=manifest["run_id"], instrument=manifest["instrument"], corpus_sha=SHA)
    args.update(kwargs)
    return load_recorded_foundings(root, **args)


def _write_rows(recorded, rows):
    with open(recorded[5]["artifacts"]["events"], "w", encoding="utf-8") as stream:
        stream.write("".join(json.dumps(row) + "\n" for row in rows))


def test_roundtrip_packet_is_frozen_detached_and_still_requires_live_validation(recorded):
    root, engine, bar, packet, rows, manifest = recorded
    record = packet.to_dict()
    decoded = SetupHandover.from_dict(record)
    assert decoded == packet
    record["payload"]["locked"]["cache"]["momentum_score"] += 1
    assert decoded == packet
    engine.state.construction_handover = decoded
    validate_handover(engine, _next(engine))
    engine.state.cached_features["momentum_score"] += 1
    with pytest.raises(HandoverError, match="locked setup"):
        validate_handover(engine, _next(engine))


@pytest.mark.parametrize("bad", ["envelope", "version", "id", "payload_version", "payload_shape",
                                 "snapshot_shape", "nonfinite", "policy_missing"])
def test_decoder_rejects_storage_drift(recorded, bad):
    record = recorded[3].to_dict()
    if bad == "envelope":
        record["unknown"] = True
    elif bad == "version":
        record["schema_version"] = "future"
    elif bad == "id":
        record["handover_id"] = "wrong"
    elif bad == "payload_version":
        record["payload"]["schema_version"] = "future"
    elif bad == "payload_shape":
        del record["payload"]["founding_atr"]
    elif bad == "snapshot_shape":
        del record["payload"]["locked"]["cache"]
    elif bad == "nonfinite":
        record["payload"]["locked"]["cache"]["momentum_score"] = float("nan")
    else:
        record["payload"]["policy_id"] = None
    with pytest.raises(HandoverError):
        SetupHandover.from_dict(record)


def test_reads_actual_founding_edge_and_deduplicates_later_trade_packet_copies(recorded):
    result = _load(recorded)
    packet = recorded[3]
    assert len(result.entries) == 1
    assert result.as_map() == {recorded[2].timestamp.isoformat(): packet}
    assert result.policy_id == packet.to_dict()["payload"]["policy_id"]
    assert result.source == "RECORDED:typed_foundings/events"
    result.as_map().clear()
    assert len(result.entries) == 1
    assert _load(recorded, expected_policy_id=result.policy_id) == result
    with pytest.raises(HandoverError, match="policy mismatch"):
        _load(recorded, expected_policy_id="another-policy")


@pytest.mark.parametrize("bad", ["run", "instrument", "corpus", "missing_ssot", "missing_pointer"])
def test_manifest_binding_is_mandatory(recorded, bad):
    manifest = deepcopy(recorded[5])
    if bad == "run":
        manifest["run_id"] = "other-run"
    elif bad == "instrument":
        manifest["instrument"] = "other-instrument"
    elif bad == "corpus":
        manifest["corpus"]["ssot"]["corpus_sha256"] = "b" * 64
    elif bad == "missing_ssot":
        manifest["corpus"]["ssot"] = None
    else:
        manifest["artifacts"] = {}
    (recorded[0] / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(HandoverError):
        _load(recorded)


@pytest.mark.parametrize("bad", ["mixed_run", "duplicate_begin", "trade_without_begin", "bar_index",
                                 "timestamp", "packet_drift", "wrong_event", "changed_policy", "changed_config"])
def test_ambiguous_event_evidence_fails_closed(recorded, bad):
    rows = deepcopy(recorded[4])
    begin = next(row for row in rows if row["event"] == "BEGIN_SOFT_CONF")
    opened = next(row for row in rows if row["event"] == "TRADE_OPENED")
    if bad == "mixed_run":
        opened["run_id"] = "another-run"
    elif bad == "duplicate_begin":
        rows.append(begin)
    elif bad == "trade_without_begin":
        rows.remove(begin)
    elif bad == "bar_index":
        begin["candle_index"] += 1
    elif bad == "timestamp":
        begin["timestamp"] = (recorded[2].timestamp + timedelta(minutes=15)).isoformat()
    elif bad == "wrong_event":
        opened["event"] = "RESET"
    else:
        target = opened["metadata"]["construction_handover"]
        if bad == "packet_drift":
            target["payload"]["locked"]["direction"] = "SHORT"
        elif bad == "changed_policy":
            target["payload"]["policy_id"] = "another-policy"
            target["handover_id"] = _identity(target["payload"])
        else:
            target["payload"]["locked"]["selectors"]["entry_semantics"] = "legacy"
            target["handover_id"] = _identity(target["payload"])
    _write_rows(recorded, rows)
    with pytest.raises(HandoverError):
        _load(recorded)


def test_legacy_missing_packet_is_reported_without_inventing_geometry(recorded):
    rows = deepcopy(recorded[4])
    for row in rows:
        row.get("metadata", {}).pop("construction_handover", None)
    _write_rows(recorded, rows)
    result = _load(recorded)
    assert result.entries == () and result.legacy_foundings == 1
    assert result.source == "RECORDED_PARTIAL:typed_foundings=0;legacy_without_packet=1"


def test_chart_consumes_founding_edge_once_and_keeps_all_edges_in_htf_bucket(recorded):
    from charts import chart_series as cs
    root, engine, bar, packet, rows, manifest = recorded
    times = [bar.timestamp + timedelta(minutes=15 * i) for i in range(3)]
    track = founding_track(root, run_id=manifest["run_id"], instrument=manifest["instrument"],
                            corpus_sha=SHA, base_ts=times)
    assert track["founding_handover_ids"] == [packet.handover_id, None, None]
    base = [replace(bar, timestamp=ts.replace(tzinfo=None)) for ts in times]
    htf = [replace(base[0], timestamp=cs.bucket_floor(base[0].timestamp, "H1"))]
    # Multiple events in one bucket are retained, rather than last-child state projection.
    within_bucket = [replace(bar, timestamp=htf[0].timestamp + timedelta(minutes=15 * i))
                     for i in range(3)]
    projected = project_founding_ids(within_bucket, ["first", "second", None], htf, "H1", None)
    assert projected == [["first", "second"]]
    assert project_founding_ids(base, track["founding_handover_ids"], base, "M15", None) == [
        [packet.handover_id], [], []]


def test_chart_degrades_explicitly_on_missing_recorded_foundings(tmp_path):
    track = founding_track(tmp_path, run_id="missing", instrument="TEST", corpus_sha=SHA, base_ts=[None])
    assert track["founding_handover_ids"] == [None]
    assert track["founding_source"].startswith("UNAVAILABLE:")


def test_actual_chart_payload_consumes_recorded_foundings(recorded, monkeypatch):
    from types import SimpleNamespace
    from charts import chart_api as api
    from control_plane import dashboard_api as dash
    root, engine, bar, packet, rows, manifest = recorded
    start = bar.timestamp.replace(tzinfo=None, minute=0)
    base = [replace(bar, timestamp=start + timedelta(minutes=15 * i)) for i in range(5)]
    run = SimpleNamespace(run_id=manifest["run_id"], run_dir=root, summary_path=root / "absent-summary",
                          events_path=root / "absent-events-for-engine-track", trades_path=root / "absent-trades")
    monkeypatch.setattr(dash, "_resolve_run", lambda *args: run)
    monkeypatch.setattr(api, "_load_base_cached", lambda *args: (base, None))
    monkeypatch.setattr(api, "_integrity_cached", lambda *args: {"decision": "APPROVE"})
    monkeypatch.setattr(api.cs, "build_config_pin", lambda *args, **kwargs: {"corpus_sha256": SHA})
    monkeypatch.setattr(api.cs, "build_legend", lambda *args: {})
    monkeypatch.setattr(api, "_resolver_states_full", lambda *args: (["UNAVAILABLE"] * 5, "missing", 0))
    for timeframe in ("M15", "H1"):
        result = api.chart_payload("XAUUSD", manifest["run_id"], timeframe=timeframe, limit=5)
        assert result["ok"], result
        track = result["crt_state"]["shared_construction"]
        assert track["founding_source"] == "RECORDED:typed_foundings/events"
        assert [pid for group in track["founding_handover_ids"] for pid in group] == [packet.handover_id]
        assert len(track["founding_handover_ids"]) == len(result["bars"])

def test_recorded_h4_manifest_requires_explicit_matching_timeframe(recorded):
    manifest = deepcopy(recorded[5])
    manifest["timeframe"] = manifest["corpus"]["ssot"]["timeframe"] = "H4"
    (recorded[0] / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = _load(recorded, timeframe="H4")
    assert len(result.entries) == 1
    with pytest.raises(HandoverError, match="identity mismatch"):
        _load(recorded)
    manifest["corpus"]["ssot"]["timeframe"] = "M15"
    (recorded[0] / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(HandoverError, match="identity mismatch"):
        _load(recorded, timeframe="H4")

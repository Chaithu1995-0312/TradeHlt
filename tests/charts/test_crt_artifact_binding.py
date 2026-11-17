"""Bound shared-chart provenance: synthetic files only, no market replay."""
from copy import deepcopy
from datetime import datetime, timezone
import csv
import json
from pathlib import Path

import pytest

from governance.run_identity import (build_identity, build_crt_run_binding, bind_crt_identity,
    seal_crt_artifacts, read_crt_consumer_artifacts, identity_digest)
from tests.test_crt_run_binding import package
from tests.charts.test_crt_shared_chart import recorded, _load


def _bound(recorded, *, unverified=False):
    root, trace, row, engine, bar = recorded
    m = json.loads((root / "run_manifest.json").read_text())
    p = package("recorded_replay")
    feed = dict(p["feed"], corpus_sha256="a" * 64,
                start=datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc).isoformat(),
                end=datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc).isoformat())
    binding = build_crt_run_binding("test_run", "recorded_replay", p["components"], feed, p["selection"])
    identity = bind_crt_identity(build_identity("test_run", row["config_version"],
                                "" if unverified else row["config_hash"], "a" * 64,
                                "2026-01-01T00:00:00+00:00"), binding).to_dict()
    path = root / "run_identity.json"
    path.write_text(json.dumps(identity), encoding="utf-8")
    m["identity"] = identity
    m["artifacts"]["identity"] = str(path)
    m["fingerprint"] = {k: identity[k] for k in ("config_version", "config_hash", "dataset_hash")}
    event = {"run_id": "test_run", "identity_status": identity["identity_status"],
             "crt_package_sha256": binding["package_sha256"], "event": "TEST"}
    events = root / "events.jsonl"
    events.write_text(json.dumps(event) + "\n", encoding="utf-8")
    trades = root / "trades.csv"
    with trades.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(event))
        writer.writeheader()
        writer.writerow(event)
    m["artifacts"].update(events=str(events), trades_csv=str(trades))
    m["crt_artifact_binding"] = seal_crt_artifacts(m, root=root)
    _save(recorded, m)
    return m


def _save(recorded, manifest):
    (recorded[0] / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_verified_bound_chart_consumes_checked_artifacts(recorded):
    m = _bound(recorded)
    result = _load(recorded)
    assert result["identity_evidence"] == "BOUND_VERIFIED"
    assert result["states"][1] == "SWEEP"
    evidence = read_crt_consumer_artifacts(m, root=recorded[0], run_id="test_run", corpus_sha="a" * 64)
    assert evidence["contents"]["construction_trace"] == recorded[1].read_bytes()
    assert not m["identity"]["crt_run_binding"]["production_eligible"]


@pytest.mark.parametrize("value", [None, {}, {"schema_version": "unknown"}])
def test_invalid_extension_never_falls_back_to_legacy(recorded, value):
    m = json.loads((recorded[0] / "run_manifest.json").read_text())
    m["identity"] = {"crt_run_binding": value}
    _save(recorded, m)
    result = _load(recorded)
    assert result["identity_evidence"] == "INVALID_BOUND"
    assert set(result["states"]) == {"UNAVAILABLE"}


@pytest.mark.parametrize("role", ["construction_trace", "events", "trades_csv"])
@pytest.mark.parametrize("change", ["bytes", "missing", "pointer"])
def test_content_and_pointer_tampering_rejects_entire_track(recorded, role, change):
    m = _bound(recorded)
    path = Path(m["artifacts"][role])
    if change == "bytes":
        path.write_bytes(path.read_bytes() + b" ")
    elif change == "missing":
        path.unlink()
    else:
        other = path.with_name("copied-" + path.name)
        other.write_bytes(path.read_bytes())
        m["artifacts"][role] = str(other)
        _save(recorded, m)
    assert set(_load(recorded)["states"]) == {"UNAVAILABLE"}


@pytest.mark.parametrize("change", ["seal_schema", "seal_digest", "package", "profile", "corpus", "config", "run", "one_sided", "identity_sidecar", "unverified"])
def test_identity_mismatches_and_unverified_never_certify(recorded, change):
    m = _bound(recorded, unverified=change == "unverified")
    if change == "unverified":
        result = _load(recorded)
        assert result["identity_evidence"] == "BOUND_UNVERIFIED"
    else:
        if change == "seal_schema":
            m["crt_artifact_binding"]["schema_version"] = "unknown"
        elif change == "seal_digest":
            m["crt_artifact_binding"]["envelope_sha256"] = "0" * 64
        elif change in {"package", "profile"}:
            m["identity"]["crt_run_binding"]["route" if change == "profile" else "package_sha256"] = "bad"
        elif change == "corpus":
            m["identity"]["dataset_hash"] = "b" * 64
        elif change == "config":
            m["fingerprint"]["config_hash"] = "other"
        elif change == "run":
            m["identity"]["run_id"] = "other"
        elif change == "one_sided":
            del m["identity"]["crt_run_binding"]
            del m["crt_artifact_binding"]
        else:
            Path(m["artifacts"]["identity"]).write_text("{}", encoding="utf-8")
        _save(recorded, m)
        result = _load(recorded)
    assert set(result["states"]) == {"UNAVAILABLE"}


@pytest.mark.parametrize("field", ["config_hash", "profile"])
def test_sealed_but_wrong_trace_context_is_rejected(recorded, field):
    m = _bound(recorded)
    row = deepcopy(recorded[2])
    if field == "profile":
        row["construction.step"].update(profile="strict_founding_v1", policy_id="other-policy")
    else:
        row[field] = "other"
    recorded[1].write_text(json.dumps(row) + "\n", encoding="utf-8")
    m["crt_artifact_binding"] = seal_crt_artifacts(m, root=recorded[0])
    _save(recorded, m)
    result = _load(recorded)
    assert set(result["states"]) == {"UNAVAILABLE"}
    assert result["identity_evidence"] == "INVALID_BOUND"


def test_no_extension_is_explicit_legacy_evidence(recorded):
    result = _load(recorded)
    assert result["identity_evidence"] == "LEGACY_UNBOUND"
    assert result["states"][1] == "SWEEP"


def test_empty_writer_outputs_are_explicit_and_cannot_hide_a_file(recorded):
    m = _bound(recorded)
    m["artifacts"]["events"] = m["artifacts"]["trades_csv"] = ""
    m["crt_artifact_binding"] = seal_crt_artifacts(m, root=recorded[0])
    assert m["crt_artifact_binding"]["artifacts"]["events"] is None
    _save(recorded, m)
    assert _load(recorded)["identity_evidence"] == "BOUND_VERIFIED"
    m["artifacts"]["events"] = str(recorded[0] / "events.jsonl")
    _save(recorded, m)
    assert set(_load(recorded)["states"]) == {"UNAVAILABLE"}


def test_wrong_run_event_cannot_be_resealed(recorded):
    m = _bound(recorded)
    p = Path(m["artifacts"]["events"])
    event = json.loads(p.read_text())
    event["run_id"] = "foreign"
    p.write_text(json.dumps(event) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="row differs"):
        seal_crt_artifacts(m, root=recorded[0])


def test_bound_evidence_status_reaches_actual_chart_payload(recorded, monkeypatch):
    from charts import chart_api as api
    from control_plane import dashboard_api as dash
    from dataclasses import replace
    from datetime import timedelta
    from types import SimpleNamespace
    _bound(recorded)
    root, path, row, engine, bar = recorded
    base = [replace(bar, timestamp=bar.timestamp.replace(tzinfo=None))]
    run = SimpleNamespace(run_id="test_run", run_dir=root, summary_path=root / "summary.json",
                          events_path=root / "absent", trades_path=root / "absent-trades")
    monkeypatch.setattr(dash, "_resolve_run", lambda *args: run)
    monkeypatch.setattr(api, "_load_base_cached", lambda *args: (base, None))
    monkeypatch.setattr(api, "_integrity_cached", lambda *args: {"decision": "APPROVE"})
    monkeypatch.setattr(api.cs, "build_config_pin", lambda *args, **kwargs: {"corpus_sha256": "a" * 64})
    monkeypatch.setattr(api.cs, "build_legend", lambda *args: {})
    monkeypatch.setattr(api, "_resolver_states_full", lambda *args: (["RANGE"], "legacy", 0))
    monkeypatch.setattr(api, "_lifecycle_full", lambda *args: (["RETEST"], ["engine"], "composed"))
    payload = api.chart_payload("XAUUSD", "test_run", timeframe="M15", limit=1)
    assert payload["ok"], payload
    shared = payload["crt_state"]["shared_construction"]
    assert shared["identity_evidence"] == "BOUND_VERIFIED"
    assert shared["states"] == ["SWEEP"]


def test_chart_parses_verified_bytes_without_reopening_trace(recorded, monkeypatch):
    import governance.run_identity as identity
    _bound(recorded)
    original = identity.read_crt_consumer_artifacts
    def checked_then_changed(*args, **kwargs):
        evidence = original(*args, **kwargs)
        recorded[1].write_bytes(b'changed after the checked read')
        return evidence
    monkeypatch.setattr(identity, 'read_crt_consumer_artifacts', checked_then_changed)
    result = _load(recorded)
    assert result['identity_evidence'] == 'BOUND_VERIFIED'
    assert result['states'][1] == 'SWEEP'


def test_selected_manifest_write_is_not_published_on_serialization_failure(tmp_path, monkeypatch):
    import runtime.backtest_v2 as backtest
    writer = object.__new__(backtest.ReportWriter)
    writer.output_dir = tmp_path
    def fail(*args, **kwargs):
        raise ValueError('synthetic serialization failure')
    monkeypatch.setattr(backtest.json, 'dump', fail)
    with pytest.raises(ValueError, match='serialization failure'):
        writer._write_run_manifest({'crt_artifact_binding': {}})
    assert not (tmp_path / 'run_manifest.json').exists()

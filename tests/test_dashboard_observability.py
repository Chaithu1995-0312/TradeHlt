"""Bounded, read-only dashboard evidence: missing data never becomes healthy."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.control_plane import dashboard_api as authority
from src.control_plane.dashboard_observability import _event_sample, run_evidence, system_health


def test_health_missing_and_corrupt_kill_switch_are_not_safe(tmp_path):
    assert system_health("XAUUSD", root=tmp_path)["kill_switch"]["status"] == "missing"
    (tmp_path / "logs").mkdir()
    state = tmp_path / "logs" / "kill_switch_state.json"
    state.write_text('{"tripped":"false"}', encoding="utf-8")
    assert system_health("XAUUSD", root=tmp_path)["kill_switch"]["status"] == "invalid"
    state.write_text('{"tripped":false}', encoding="utf-8")
    health = system_health("XAUUSD", root=tmp_path)
    assert health["kill_switch"]["tripped"] is False
    assert health["feed_health"]["status"] == "not_measured"
    assert health["storage"]["total_bytes"] > 0


def test_health_rejects_path_input(tmp_path):
    with pytest.raises(ValueError):
        system_health("../../secrets", root=tmp_path)


def test_tail_excludes_partial_and_counts_corruption(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(b'{"event":"old"}\n{broken}\n{"event":"latest"}\n{"event":')
    events, sample = _event_sample(path, 2)
    assert events == [{"event": "latest"}]
    assert sample["malformed_lines"] == 1
    assert sample["partial_line_ignored"] is True
    assert sample["window_limited"] is True


def test_tail_limits_bytes_for_an_oversized_line(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(b"x" * 100_000 + b'\n{"event":"last"}\n')
    events, sample = _event_sample(path, 1)
    assert events == [{"event": "last"}]
    assert sample["bytes_read"] <= 8192
    assert sample["window_limited"] is True


def test_evidence_is_instrument_scoped_and_sampled(tmp_path, monkeypatch):
    results = tmp_path / "results"
    folder = results / "run_20261016_000027_XAUUSD"
    folder.mkdir(parents=True)
    (folder / "XAUUSD_summary.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(authority, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(authority, "RESULTS_DIR", results)
    path = folder / "XAUUSD_events.jsonl"
    records = [{"event":"RESET","state_from":"RANGE","state_to":"RANGE"},
               {"event":"SWEEP","state_from":"RANGE","state_to":"SWEEP"}]
    path.write_text("\n".join(json.dumps(e) for e in records) + "\n", encoding="utf-8")
    before = path.read_bytes()
    payload = run_evidence("XAUUSD", folder.name, 1)
    assert payload["events"][0]["event"] == "SWEEP"
    assert payload["transitions"] == [{"from":"RANGE","to":"SWEEP","count":1}]
    assert payload["scope"] == "recorded event sample"
    assert not run_evidence("EURUSD", folder.name, 1)["ok"]
    assert not run_evidence("XAUUSD", "../../secrets", 1)["ok"]
    assert path.read_bytes() == before
    path.unlink()
    assert run_evidence("XAUUSD", folder.name, 1)["source"]["status"] == "missing"


def test_model_evidence_does_not_invent_lineage_or_drift(tmp_path, monkeypatch):
    from src.control_plane.dashboard_observability import model_evidence
    monkeypatch.setattr(authority, "REPO_ROOT", tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "gaussian_registry.json").write_text(
        json.dumps({"v1": {"version": "v1", "active": True},
                    "v2": {"version": "v2", "parent_version": "v1"}}), encoding="utf-8")
    result = model_evidence(10)
    assert result["models"][0]["parent_version"] is None
    assert result["models"][1]["parent_version"] == "v1"
    assert result["audits"]["drift"]["source"]["status"] == "missing"
    assert result["audits"]["drift"]["records"] == []


def test_new_http_routes_validate_queries(tmp_path, monkeypatch):
    import urllib.error
    import urllib.request
    from src.control_plane import dashboard_observability as observations
    from src.control_plane.cp_types import CommandSpec
    from src.control_plane.jobs import JobManager
    from src.control_plane.server import ControlPlaneServer
    original = observations.system_health
    monkeypatch.setattr(observations, "system_health", lambda instrument: original(instrument, root=tmp_path))
    monkeypatch.setattr(authority, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(authority, "RESULTS_DIR", tmp_path / "results")
    manager = JobManager(specs=(CommandSpec(id="test.observation", title="Observation", description="test",
                                          category="Test", mode="module", script="inout.runner"),),
                         repo_root=tmp_path, state_dir=tmp_path / "state")
    from types import SimpleNamespace
    fixture_job = SimpleNamespace(run_id="fixture", status="succeeded", exit_code=0,
                                  error=None, started_at=None, ended_at=None,
                                  artifact_paths=["large-artifact-list-must-not-be-polled"])
    monkeypatch.setattr(manager, "get_run", lambda identifier: fixture_job if identifier == "fixture" else None)
    server = ControlPlaneServer(port=0, manager=manager)
    server.start()
    try:
        from concurrent.futures import ThreadPoolExecutor
        def read_health(_):
            with urllib.request.urlopen(server.base_url + "/api/system_health?instrument=XAUUSD", timeout=10) as response:
                return json.load(response)["ok"]
        with ThreadPoolExecutor(max_workers=12) as pool:
            assert all(pool.map(read_health, range(24)))
        with urllib.request.urlopen(server.base_url + "/api/system_health?instrument=XAUUSD") as response:
            assert json.load(response)["kill_switch"]["status"] == "missing"
        with urllib.request.urlopen(server.base_url + "/api/model_evidence") as response:
            assert json.load(response)["models"] == []
        with urllib.request.urlopen(server.base_url + "/api/job_status?job_id=fixture") as response:
            payload = json.load(response)
            assert payload["job"]["status"] == "succeeded"
            assert "artifact_paths" not in payload["job"]
        for query, expected in (("/api/run_evidence?limit=0", 400),
                                ("/api/run_evidence?limit=nope", 400),
                                ("/api/run_evidence?instrument=XAUUSD&run_id=../../secret", 404),
                                ("/api/system_health?instrument=../secret", 400),
                                ("/api/job_status?job_id=missing", 404)):
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(server.base_url + query)
            assert error.value.code == expected
    finally:
        server.stop()


def test_health_reports_file_the_latest_run_recorded(tmp_path):
    run = tmp_path / "results" / "run_20260101_000000_XAUUSD"
    run.mkdir(parents=True)
    (run / "XAUUSD_summary.json").write_text("{}", encoding="utf-8")
    csv = tmp_path / "data" / "mt5" / "W" / "XAUUSD_M15.csv"
    csv.parent.mkdir(parents=True)
    csv.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
    assert system_health("XAUUSD", root=tmp_path)["run_source"]["status"] == "manifest_missing"
    manifest = {"corpus": {"rows": 7, "start": "a", "end": "b", "ssot": {
        "corpus_path": "data/mt5/W/XAUUSD_M15.csv", "corpus_sha256": "abc",
        "clock": {"clock_id": "mt5_icmarkets_xau"}}}}
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    src = system_health("XAUUSD", root=tmp_path)["run_source"]
    assert src["status"] == "recorded" and src["recorded_path"] == "data/mt5/W/XAUUSD_M15.csv"
    assert src["file"]["status"] == "observed" and src["rows"] == 7
    manifest["corpus"]["ssot"]["corpus_path"] = "../../outside.csv"
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert system_health("XAUUSD", root=tmp_path)["run_source"]["file"]["status"] == "refused"

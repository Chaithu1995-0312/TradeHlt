"""Run-bound chart consumption of actual completed construction evidence."""
import ast
import json
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from charts.shared_construction_overlay import load_shared_track
from tests.test_crt_shared_trace import _shared_emitter, _processed, _emit

SHA = "a" * 64


@pytest.fixture
def recorded(tmp_path):
    emitter = _shared_emitter(tmp_path)
    emitter._identity["corpus_sha256"] = SHA
    engine, adapter, bar, action = _processed()
    first = _emit(emitter, engine, bar)
    emitter.close()
    manifest = {"run_id": "test_run", "instrument": "XAUUSD", "timeframe": "M15",
                "artifacts": {"construction_trace": str(emitter.path)}}
    (tmp_path / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path, emitter.path, first, engine, bar


def _load(recorded, **kwargs):
    root, path, row, engine, bar = recorded
    args = dict(run_id="test_run", instrument="XAUUSD", corpus_sha=SHA,
                base_ts=[bar.timestamp - timedelta(minutes=15), bar.timestamp,
                         bar.timestamp + timedelta(minutes=15)])
    args.update(kwargs)
    return load_shared_track(root, **args)


def _rows(recorded, rows):
    recorded[1].write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_reads_real_completed_step_without_resolving_or_mutating(recorded, monkeypatch):
    root, path, row, engine, bar = recorded
    before = deepcopy(vars(engine.state))
    def fail(*args, **kwargs):
        pytest.fail("chart advanced construction")
    monkeypatch.setattr(engine.constructor, "step", fail)
    monkeypatch.setattr(engine._construction_resolver, "resolve", fail)
    import features.crt_state_resolver as legacy
    monkeypatch.setattr(legacy, "CRTStateResolver", fail)
    track = _load(recorded)
    assert track["source"] == "RECORDED:shared_constructor/schema3"
    assert track["states"] == ["UNAVAILABLE", "SWEEP", "UNAVAILABLE"]
    assert track["statuses"] == ["MISSING_BAR", "CURRENT_STEP", "MISSING_BAR"]
    assert vars(engine.state) == before


def test_service_bar_keeps_handover_id_without_carrying_structural_state(recorded):
    first = recorded[2]
    second = dict(first, timestamp=(recorded[4].timestamp + timedelta(minutes=15)).isoformat(),
                  bar_index=81)
    second.update({"construction.status": "NO_CURRENT_STEP", "construction.step": None,
                   "construction.handover_id": "recorded-packet-id"})
    _rows(recorded, [first, second])
    track = _load(recorded)
    assert track["states"][-1] == "UNAVAILABLE"
    assert track["statuses"][-1] == "NO_CURRENT_STEP"
    assert track["handover_ids"][-1] == "recorded-packet-id"


@pytest.mark.parametrize("field,value", [
    ("run_id", "other"), ("instrument", "BTCUSD"), ("timeframe", "H1"),
    ("schema_version", "2.0.0"), ("corpus_sha256", "b" * 64),
    ("construction.source", "historical_resolver"), ("producer_id", "other"),
    ("construction.status", "INVENTED"), ("construction.step", None),
    ("timestamp", "garbage"), ("bar_index", True), ("comparison_mode", "injected"),
])
def test_invalid_record_fails_whole_track_closed(recorded, field, value):
    row = dict(recorded[2])
    row[field] = value
    _rows(recorded, [row])
    track = _load(recorded)
    assert track["source"].startswith("UNAVAILABLE:")
    assert set(track["states"]) == {"UNAVAILABLE"}


@pytest.mark.parametrize("change", ["duplicate", "mixed_config", "stale_step", "bad_step"])
def test_ambiguous_or_stale_evidence_is_not_displayed(recorded, change):
    first = recorded[2]
    second = deepcopy(first)
    second["timestamp"] = (recorded[4].timestamp + timedelta(minutes=15)).isoformat()
    second["bar_index"] += 1
    if change == "duplicate":
        second = first
    elif change == "mixed_config":
        second["config_hash"] = "changed"
    elif change == "stale_step":
        second["construction.status"] = "NO_CURRENT_STEP"
    else:
        second["construction.step"]["state_after"] = "INVENTED"
    _rows(recorded, [first, second])
    assert _load(recorded)["source"].startswith("UNAVAILABLE:")


def test_missing_pointer_does_not_search_cache_or_trace_directories(recorded):
    (recorded[0] / "run_manifest.json").write_text("{}", encoding="utf-8")
    assert _load(recorded)["source"].startswith("UNAVAILABLE:")
    assert _load(recorded, corpus_sha=None)["source"].startswith("UNAVAILABLE:")


def test_strict_profile_requires_its_recorded_policy_identity(recorded):
    row = deepcopy(recorded[2])
    row["construction.step"]["profile"] = "strict_founding_v1"
    row["construction.step"]["policy_id"] = "recorded-strict-policy"
    _rows(recorded, [row])
    assert _load(recorded)["states"][1] == "SWEEP"
    row["construction.step"]["policy_id"] = None
    _rows(recorded, [row])
    assert _load(recorded)["source"].startswith("UNAVAILABLE:")


def test_timezone_equivalent_duplicate_is_rejected(recorded):
    row = recorded[2]
    duplicate = dict(row, timestamp=recorded[4].timestamp.replace(tzinfo=None).isoformat(),
                     bar_index=row["bar_index"] + 1)
    _rows(recorded, [row, duplicate])
    assert _load(recorded)["source"].startswith("UNAVAILABLE:")


def test_chart_payload_aligns_shared_evidence_and_preserves_legacy_tracks(recorded, monkeypatch):
    from charts import chart_api as api
    from control_plane import dashboard_api as dash
    root, path, row, engine, bar = recorded
    base = [replace(bar, timestamp=bar.timestamp.replace(tzinfo=None) + timedelta(minutes=15 * (i - 1)))
            for i in range(5)]  # next bucket's first child closes the H1 bucket
    _rows(recorded, [dict(row, timestamp=c.timestamp.isoformat(), bar_index=80 + i)
                     for i, c in enumerate(base)])
    run = SimpleNamespace(run_id="test_run", run_dir=root, summary_path=root / "summary.json",
                          events_path=root / "absent", trades_path=root / "absent-trades")
    monkeypatch.setattr(dash, "_resolve_run", lambda *args: run)
    monkeypatch.setattr(api, "_load_base_cached", lambda *args: (base, None))
    monkeypatch.setattr(api, "_integrity_cached", lambda *args: {"decision": "APPROVE"})
    monkeypatch.setattr(api.cs, "build_config_pin", lambda *args, **kwargs: {"corpus_sha256": SHA})
    monkeypatch.setattr(api.cs, "build_legend", lambda *args: {})
    monkeypatch.setattr(api, "_resolver_states_full", lambda *args: (["RANGE"] * 5, "legacy", 0))
    monkeypatch.setattr(api, "_lifecycle_full", lambda *args: (["RETEST"] * 5, ["engine"] * 5, "composed"))
    for timeframe in ("M15", "H1"):
        result = api.chart_payload("XAUUSD", "test_run", timeframe=timeframe, limit=1)
        assert result["ok"], result
        shared = result["crt_state"]["shared_construction"]
        assert shared["states"] == ["SWEEP"]
        assert shared["statuses"] == ["CURRENT_STEP"]
        assert shared["handover_ids"] == [None]
        assert shared["identity_evidence"] == "LEGACY_UNBOUND"
        assert result["crt_state"]["resolver"]["states"] == ["RANGE"]
        assert result["crt_state"]["lifecycle"]["states"] == ["RETEST"]


@pytest.mark.parametrize("schema", [None, "2.0.0", "3.0.0"])
def test_actual_runner_manifest_records_only_selected_schema3_artifact(schema, tmp_path):
    # Execute the actual bounded manifest branch, without running a market replay.
    tree = ast.parse(Path("src/runtime/backtest_v2.py").read_text(encoding="utf-8"))
    branches = [node for node in ast.walk(tree) if isinstance(node, ast.If)
                and "_construction_trace.cfg.schema_version" in ast.unparse(node.test)]
    assert len(branches) == 1
    manifest = {"artifacts": {"summary": "preserved"}}
    trace = None if schema is None else SimpleNamespace(
        cfg=SimpleNamespace(schema_version=schema), path=tmp_path / "trace.jsonl")
    scope = {"_manifest": manifest, "_construction_trace": trace}
    exec(compile(ast.Module(body=branches, type_ignores=[]), "<runner-manifest-branch>", "exec"), scope)
    expected = {"summary": "preserved"}
    if schema == "3.0.0":
        expected["construction_trace"] = str(trace.path.resolve())
    assert manifest["artifacts"] == expected

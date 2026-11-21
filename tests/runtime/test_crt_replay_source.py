"""Explicit runner binding, stable artifact hashes and admitted UTC representation."""
import ast
from copy import deepcopy
from dataclasses import replace
from datetime import timezone, timedelta
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from config_layer.crt_setup_handover import HandoverError
from runtime.crt_replay_source import (
    RecordedFoundingSource, bind_recorded_source, canonical_replay_candle, stamp_source_provenance,
)
from tests.test_crt_setup_handover import _pending
from tests.helpers.crt_config import crt_engine_for_test
from tests.test_crt_replay_schedule import scheduled

SHA = "a" * 64


@pytest.fixture
def recorded(tmp_path):
    from runtime.backtest_v2 import ReportWriter
    engine, bar = _pending()  # approval-bar source; resting mode-C is unsupported
    writer = ReportWriter(str(tmp_path), "XAUUSD", run_id="typed-runner-source")
    path = writer._write_events([event.to_dict() for event in engine.state.event_log], run_id=writer.run_id)
    manifest = {"run_id": writer.run_id, "instrument": "XAUUSD", "timeframe": "M15",
                "corpus": {"ssot": {"corpus_sha256": SHA, "instrument": "XAUUSD", "timeframe": "M15"}},
                "artifacts": {"events": path}}
    (writer.output_dir / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    return writer.output_dir, engine, bar, engine.state.construction_handover, rows, manifest


def corpus(instrument="XAUUSD", **updates):
    provenance = dict(timestamp_clock="UTC", authority="data_ingestion.corpus_store.load",
                      instrument=instrument, timeframe="M15", corpus_sha256=SHA)
    provenance.update(updates)
    return SimpleNamespace(sha256=provenance["corpus_sha256"], provenance=lambda: dict(provenance))


def source_of(recorded):
    return RecordedFoundingSource(recorded[0], recorded[5]["run_id"], recorded[1].constructor.policy_identity())


def test_binds_actual_recorded_artifacts_with_stable_hashes(recorded):
    from runtime.bar_structure_snapshot import corpus_sha256
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    bound = bind_recorded_source(host, source_of(recorded), corpus=corpus(), instrument="XAUUSD", timeframe="M15")
    assert bound["foundings"] == 1
    assert bound["source_manifest_sha256"] == corpus_sha256(recorded[0] / "run_manifest.json")
    assert bound["source_events_sha256"] == corpus_sha256(recorded[5]["artifacts"]["events"])
    assert host._founding_map is None and len(host._typed_founding_schedule.packets) == 1


@pytest.mark.parametrize("change", ["policy", "corpus", "clock", "timeframe", "legacy", "missing"])
def test_bad_bound_source_never_selects_engine_input(recorded, change):
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    selected, admitted, tf = source_of(recorded), corpus(), "M15"
    if change == "policy":
        selected = replace(selected, source_policy_id="other")
    elif change == "corpus":
        admitted = corpus(corpus_sha256="b" * 64)
    elif change == "clock":
        admitted = corpus(timestamp_clock="UNKNOWN")
    elif change == "timeframe":
        tf = "H1"
    elif change == "legacy":
        rows = deepcopy(recorded[4])
        for row in rows:
            row.get("metadata", {}).pop("construction_handover", None)
        Path(recorded[5]["artifacts"]["events"]).write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    else:
        selected = replace(selected, run_dir=recorded[0] / "absent")
    with pytest.raises(HandoverError):
        bind_recorded_source(host, selected, corpus=admitted, instrument="XAUUSD", timeframe=tf)
    assert host._typed_founding_schedule is None and host._founding_map is None


def test_source_change_during_loading_is_rejected_before_selection(recorded, monkeypatch):
    import charts.recorded_foundings as reader
    real = reader.load_recorded_foundings
    def changed(*args, **kwargs):
        result = real(*args, **kwargs)
        with open(recorded[5]["artifacts"]["events"], "a", encoding="utf-8") as stream:
            stream.write("\n")
        return result
    monkeypatch.setattr(reader, "load_recorded_foundings", changed)
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    with pytest.raises(HandoverError, match="changed while loading"):
        bind_recorded_source(host, source_of(recorded), corpus=corpus(), instrument="XAUUSD", timeframe="M15")
    assert host._typed_founding_schedule is None


def test_actual_runner_source_selection_uses_typed_reader_without_csv_fallback(recorded, monkeypatch):
    from runtime.backtest_v2 import BacktestRunner
    import charts.resolver_overlay as legacy
    runner = object.__new__(BacktestRunner)
    runner.cfg = SimpleNamespace(decider="resolver", timeframe="M15", instrument="XAUUSD")
    runner.corpus = corpus()
    runner._recorded_founding_source = runner._typed_founding_provenance = None
    runner._shared_construction_selected = False
    def fail(*args, **kwargs):
        pytest.fail("typed runner loaded legacy CSV")
    monkeypatch.setattr(legacy, "load_founding_map", fail)
    selected = source_of(recorded)
    assert runner.use_recorded_foundings(run_dir=selected.run_dir, run_id=selected.run_id,
                                        source_policy_id=selected.source_policy_id) is runner
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    runner._configure_founding_source(host)
    assert host._typed_founding_schedule is not None
    assert runner._typed_founding_provenance["source_run_id"] == selected.run_id
    with pytest.raises(ValueError, match="already selected"):
        runner.use_recorded_foundings(run_dir=selected.run_dir, run_id=selected.run_id,
                                      source_policy_id=selected.source_policy_id)


def test_default_runner_source_remains_legacy(recorded, monkeypatch):
    from runtime.backtest_v2 import BacktestRunner
    import charts.resolver_overlay as legacy
    runner = object.__new__(BacktestRunner)
    runner.cfg = SimpleNamespace(decider="resolver", instrument="XAUUSD")
    runner.csv_path = "declared.csv"
    calls = []
    monkeypatch.setattr(legacy, "_sha256_file", lambda path: SHA)
    monkeypatch.setattr(legacy, "load_founding_map", lambda *args: calls.append(args) or {})
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    runner._configure_founding_source(host)
    assert calls == [("XAUUSD", SHA)] and host._founding_map == {} and host._typed_founding_schedule is None


def test_utc_representation_requires_corpus_authority_and_preserves_values(recorded):
    bar = recorded[2]
    naive = replace(bar, timestamp=bar.timestamp.replace(tzinfo=None))
    normalized = canonical_replay_candle(naive, corpus())
    assert normalized == bar and normalized is not naive and naive.timestamp.tzinfo is None
    shifted = replace(bar, timestamp=bar.timestamp.astimezone(timezone(timedelta(hours=5, minutes=30))))
    assert canonical_replay_candle(shifted, corpus()) == bar
    with pytest.raises(HandoverError):
        canonical_replay_candle(naive, corpus(authority="unreviewed"))


@pytest.mark.parametrize("bound", [True, False], ids=["bound_route", "legacy_unbound"])
def test_actual_runner_loop_normalizes_before_driver_advance(recorded, bound):
    # Execute the actual bounded loop prefix without a backtest/corpus study.
    tree = ast.parse(Path("src/runtime/backtest_v2.py").read_text(encoding="utf-8"))
    run = next(node for node in ast.walk(tree) if isinstance(node, ast.ClassDef) and node.name == "BacktestRunner")
    run = next(node for node in run.body if isinstance(node, ast.FunctionDef) and node.name == "run")
    loop = next(node for node in ast.walk(run) if isinstance(node, ast.For)
                and isinstance(node.iter, ast.Name) and node.iter.id == "candle_source")
    # End at the real driver call: adding admission statements must not silently
    # remove advance from this test, as the former loop.body[:2] slice did.
    advance_index = next(i for i, node in enumerate(loop.body)
                         if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                         and isinstance(node.value.func, ast.Attribute)
                         and isinstance(node.value.func.value, ast.Name)
                         and node.value.func.value.id == "driver"
                         and node.value.func.attr == "advance")
    prefix = ast.Module(body=loop.body[:advance_index + 1], type_ignores=[])
    code = compile(prefix, "<actual-run-loop-prefix>", "exec")
    raw = replace(recorded[2], timestamp=recorded[2].timestamp.replace(tzinfo=None))
    seen = []
    binding = SimpleNamespace(admit=lambda candle: seen.append(("admit", candle))) if bound else None
    scope = {"self": SimpleNamespace(corpus=corpus()), "candle": raw,
             "_crt_binding": binding,
             "driver": SimpleNamespace(advance=lambda candle: seen.append(("advance", candle)))}
    exec(code, scope)
    assert [event for event, _ in seen] == (["admit", "advance"] if bound else ["advance"])
    advanced = seen[-1][1]
    assert raw.timestamp.tzinfo is None
    if not bound:
        assert advanced is raw
        return
    assert seen[0][1] is raw  # admit original feed before normalization/mutation
    assert advanced is not raw and advanced.timestamp == recorded[2].timestamp
    assert advanced.timestamp.utcoffset() == timedelta(0)

    # A refused feed may never reach the mutating driver.
    def reject(candle):
        raise HandoverError("synthetic feed rejection")
    seen.clear()
    scope.update(candle=raw, _crt_binding=SimpleNamespace(admit=reject))
    with pytest.raises(HandoverError, match="synthetic feed rejection"):
        exec(code, scope)
    assert seen == []


def test_source_stamping_preserves_canonical_identity_status(recorded):
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    bound = bind_recorded_source(host, source_of(recorded), corpus=corpus(), instrument="XAUUSD", timeframe="M15")
    manifest = dict(run_id="receiver", identity={"identity_status": "UNVERIFIED"},
                    artifacts={}, run_ids={}, fingerprint={"config_hash": "preserved"})
    stamp_source_provenance(manifest, bound)
    assert manifest["identity"] == {"identity_status": "UNVERIFIED"} and manifest["run_id"] == "receiver"
    assert manifest["run_ids"]["typed_founding_source"] == bound["source_run_id"]
    assert manifest["fingerprint"]["typed_founding_source_events_sha256"] == bound["source_events_sha256"]
    assert manifest["fingerprint"]["config_hash"] == "preserved"


def test_typed_utc_events_align_with_chart_naive_utc_base(recorded):
    from charts import crt_overlay, chart_api
    base = [recorded[2].timestamp.replace(tzinfo=None)]
    track = crt_overlay.track_from_events(recorded[5]["artifacts"]["events"], base, "typed-source")
    assert track.states == ["RETEST"] and not track.source.startswith("UNAVAILABLE")
    assert chart_api._parse_iso(recorded[2].timestamp.isoformat()) == base[0]


def test_runner_binding_and_actual_driver_process_form_typed_pipeline(scheduled, tmp_path):
    from runtime.backtest_v2 import BacktestRunner, ReportWriter
    from runtime.crt_bar_driver import CRTBarDriver
    from tests.helpers.crt_config import bar_features_for_test
    host, bar, packet, source = scheduled
    source._begin_confirmation(bar, {}, step=source.constructor.last_step)
    writer = ReportWriter(str(tmp_path), "XAUUSD", run_id="driver-source")
    events = writer._write_events([event.to_dict() for event in source.state.event_log], run_id=writer.run_id)
    manifest = {"run_id": writer.run_id, "instrument": "XAUUSD", "timeframe": "M15",
                "corpus": {"ssot": {"corpus_sha256": SHA, "instrument": "XAUUSD", "timeframe": "M15"}},
                "artifacts": {"events": events}}
    (writer.output_dir / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    runner = object.__new__(BacktestRunner)
    runner.cfg = SimpleNamespace(decider="resolver", timeframe="M15", instrument="XAUUSD")
    runner.corpus, runner._recorded_founding_source = corpus(), None
    runner._shared_construction_selected = False
    runner.use_recorded_foundings(run_dir=writer.output_dir, run_id=writer.run_id,
                                  source_policy_id=source.constructor.policy_identity())
    runner._configure_founding_source(host)
    driver = object.__new__(CRTBarDriver)
    driver.engine, driver.htf, driver.parent_feed = host, SimpleNamespace(current_htf_id="HTF-1"), None
    raw = replace(bar, timestamp=bar.timestamp.replace(tzinfo=None))
    result = driver.process(canonical_replay_candle(raw, runner.corpus), bar_features_for_test())
    assert result["action"] == "RETEST_CONFIRMED" and host.state.construction_handover == packet

def test_h4_source_binds_only_matching_h4_recipient(recorded):
    import pandas as pd
    manifest = deepcopy(recorded[5])
    manifest["timeframe"] = manifest["corpus"]["ssot"]["timeframe"] = "H4"
    (recorded[0] / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    admitted = corpus(timeframe="H4")
    admitted.frame = lambda: pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=28, freq="4h")})
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    bound = bind_recorded_source(host, source_of(recorded), corpus=admitted, instrument="XAUUSD", timeframe="H4")
    assert bound["foundings"] == 1 and host._typed_founding_schedule is not None
    wrong = crt_engine_for_test(recorded[1].config, decider="resolver")
    with pytest.raises(HandoverError, match="identity mismatch"):
        bind_recorded_source(wrong, source_of(recorded), corpus=corpus(), instrument="XAUUSD", timeframe="M15")
    assert wrong._typed_founding_schedule is None

def test_h4_route_rejects_m15_bars_even_if_metadata_says_h4(recorded):
    import pandas as pd
    from runtime.crt_replay_source import require_route_corpus
    admitted = corpus(timeframe="H4")
    admitted.frame = lambda: pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=28, freq="15min")})
    with pytest.raises(HandoverError, match="actual H4"):
        require_route_corpus(admitted, instrument="XAUUSD", timeframe="H4")

def test_route_timeframes_are_the_five_stack_timeframes(recorded):
    """Owner ruling 2026-11-21 generalized the route from M15/H4 to the stack; anything else is refused."""
    from runtime.crt_replay_source import SUPPORTED_CRT_REPLAY_TIMEFRAMES, require_route_corpus
    assert SUPPORTED_CRT_REPLAY_TIMEFRAMES == {"M15", "H1", "H4", "D1", "W1"}
    with pytest.raises(HandoverError, match="identity mismatch"):
        require_route_corpus(corpus(timeframe="M5"), instrument="XAUUSD", timeframe="M5")

def test_every_route_timeframe_above_m15_rejects_wrong_size_bars(recorded):
    import pandas as pd
    from runtime.crt_replay_source import require_route_corpus
    for tf in ("H1", "D1", "W1"):
        admitted = corpus(timeframe=tf)
        admitted.frame = lambda: pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=28, freq="15min")})
        with pytest.raises(HandoverError, match=f"actual {tf}"):
            require_route_corpus(admitted, instrument="XAUUSD", timeframe=tf)

def test_source_json_artifacts_use_file_hashes_not_ohlcv_clock_admission(recorded, monkeypatch):
    import runtime.bar_structure_snapshot as snapshot
    def refuse(*args, **kwargs):
        pytest.fail("JSON source artifacts must not be admitted as OHLCV corpora")
    monkeypatch.setattr(snapshot, "corpus_sha256", refuse)
    host = crt_engine_for_test(recorded[1].config, decider="resolver")
    result = bind_recorded_source(host, source_of(recorded), corpus=corpus(), instrument="XAUUSD", timeframe="M15")
    assert result["foundings"] == 1 and host._typed_founding_schedule is not None

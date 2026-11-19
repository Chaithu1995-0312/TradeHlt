"""Schema-3 trace observes the current shared step without resolving twice."""
import ast
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import logging

import pytest

from config_layer.crt_engine_v2 import CRTState
from config_layer.crt_engine_v2 import Direction, SweepEvent
from config_layer.crt_constructor import CRTConstructor, PROFILE_STRICT_FOUNDING
from runtime.crt_construction_trace import ConstructionTraceConfig, CURRENT_TRACE_SCHEMA_VERSION
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _engine, _candle, _range, _in_expansion
from tests.test_crt_construction_trace import _section
from tests.test_crt_construction_trace_envelope import _cfg, _emitter, _last_row


def _shared_emitter(tmp_path, *, mode="shared_only"):
    cfg = replace(_cfg(tmp_path, record_resolver_engine=True),
                  schema_version=CURRENT_TRACE_SCHEMA_VERSION, comparison_mode=mode)
    return _emitter(cfg)


def _processed(*, selected=True):
    engine = _engine()
    engine.state.active_range = _range()
    engine.candle_buffer = [_candle(0, 100, 101, 99, 100.5)]
    adapter = engine.enable_shared_construction_resolver() if selected else None
    bar = _candle(1, 100, 101, 89, 100.5)
    action = engine.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    assert engine.state.current_state == CRTState.SWEEP
    return engine, adapter, bar, action


def _emit(emitter, host, bar, **kwargs):
    args = dict(bar_index=80, timestamp=bar.timestamp, htf_id="HTF-1",
                engine_state_before="RANGE", engine_state_after=host.state.current_state,
                engine_action="SWEEP_DETECTED", engine_reason=None, feature_dict=None,
                gate_hooks=None, engine=host)
    args.update(kwargs)
    emitter.emit(**args)
    return _last_row(emitter)


def test_schema3_shared_only_does_not_construct_historical_resolver(tmp_path, monkeypatch):
    import features.crt_state_resolver as old
    def fail(*args, **kwargs):
        pytest.fail("shared-only trace instantiated the historical resolver")
    monkeypatch.setattr(old, "CRTStateResolver", fail)
    emitter = _shared_emitter(tmp_path)
    assert emitter._resolver is None
    engine, adapter, bar, action = _processed()
    row = _emit(emitter, engine, bar)
    assert row["construction.status"] == "CURRENT_STEP"
    assert row["ontology_state"] is None and row["agree"] is None
    assert row["divergence_pair"].endswith("ONTO:COMPARISON_DISABLED")
    assert emitter.agreement_rate is None and emitter.close()["compared_count"] == 0


def test_trace_reads_detached_step_without_advancing_or_changing_engine(tmp_path):
    engine, adapter, bar, action = _processed()
    emitter = _shared_emitter(tmp_path)
    before = deepcopy(vars(engine.state))
    step = engine.constructor.last_step
    observation = adapter._last_observation
    def fail(*args, **kwargs):
        pytest.fail("trace advanced construction")
    adapter.resolve = fail
    engine.constructor.step = fail
    row = _emit(emitter, engine, bar)
    assert vars(engine.state) == before
    assert adapter._last_observation is observation and engine.constructor.last_step is step
    assert row["construction.step"]["state_after"] == "SWEEP"
    assert row["construction.engine_bar_index"] == 1 and row["bar_index"] == 80
    row["construction.step"]["transitions"][0]["to"] = "EXPIRED"
    assert step.transitions[0]["to"] == "SWEEP"
    detached = adapter.observe(timestamp=bar.timestamp)
    detached["step"]["transitions"][0]["to"] = "EXPIRED"
    assert step.transitions[0]["to"] == "SWEEP"


def test_nonstructural_bar_does_not_repeat_previous_structural_step(tmp_path):
    engine, adapter, bar, action = _processed()
    previous = engine.constructor.last_step
    # Exercise the observer clock contract on a service bar with no constructor step.
    engine.state.current_state = CRTState.RETEST
    later = _candle(2, 100, 101, 99, 100.5)
    engine.process_candle(later, "HTF-1", bar_features=bar_features_for_test())
    assert engine.constructor.last_step is previous
    row = _emit(_shared_emitter(tmp_path), engine, later)
    assert row["construction.status"] == "NO_CURRENT_STEP" and row["construction.step"] is None


@pytest.mark.parametrize("case,status", [("no_engine", "NO_ENGINE"), ("not_selected", "NOT_SELECTED"),
                                        ("wrong_time", "BAR_MISMATCH"), ("read_error", "READ_ERROR"),
                                        ("foreign_host", "READ_ERROR"), ("malformed_read", "READ_ERROR")])
def test_absent_or_invalid_shared_observation_is_explicit_and_nonfatal(tmp_path, case, status):
    engine, adapter, bar, action = _processed(selected=case != "not_selected")
    timestamp = bar.timestamp
    passed_engine = engine
    if case == "no_engine":
        passed_engine = None
    elif case == "wrong_time":
        timestamp = _candle(2, 100, 101, 99, 100.5).timestamp
    elif case == "read_error":
        def fail(**kwargs):
            raise ValueError("test read failure")
        adapter.observe = fail
    elif case == "foreign_host":
        engine._construction_resolver = _engine().enable_shared_construction_resolver()
    elif case == "malformed_read":
        adapter.observe = lambda **kwargs: None
    row = _emit(_shared_emitter(tmp_path), engine, bar, engine=passed_engine, timestamp=timestamp)
    assert row["construction.status"] == status and row["construction.step"] is None


def test_warmup_and_live_schema3_rows_have_uniform_columns(tmp_path):
    emitter = _shared_emitter(tmp_path)
    engine, adapter, bar, action = _processed()
    emitter.emit_warmup(0, bar.timestamp)
    warm = _last_row(emitter)
    live = _emit(emitter, engine, bar)
    assert set(warm) == set(live)
    assert warm["construction.status"] == "WARMUP" and warm["construction.step"] is None
    assert warm["comparison_mode"] == live["comparison_mode"] == "shared_only"


def test_independent_comparison_remains_separate_from_shared_result(tmp_path):
    emitter = _shared_emitter(tmp_path, mode="independent")
    calls = []
    class Independent:
        def resolve(self, features, **kwargs):
            calls.append(kwargs)
            return "EXPANSION"
    emitter._resolver = Independent()
    engine, adapter, bar, action = _processed()
    row = _emit(emitter, engine, bar, feature_dict={"test": 1})
    assert row["ontology_state"] == "EXPANSION" and row["engine.crt_state"] == "SWEEP"
    assert row["agree"] is False and emitter.agreement_rate == 0
    assert row["construction.step"]["state_after"] == "SWEEP"
    assert calls == [{"timestamp": bar.timestamp, "htf_id": "HTF-1"}]


def test_schema2_output_does_not_change_when_engine_is_passed(tmp_path):
    emitter = _emitter(_cfg(tmp_path, record_resolver_engine=False))
    engine, adapter, bar, action = _processed()
    first = _emit(emitter, engine, bar, engine=None)
    second = _emit(emitter, engine, bar)
    assert first == second and not any(k.startswith("construction.") for k in second)
    assert "comparison_mode" not in second


def test_schema3_loader_requires_explicit_mode_and_preserves_legacy_config(monkeypatch):
    import config_layer.production_config as pc
    section = _section({"schema_version": CURRENT_TRACE_SCHEMA_VERSION})
    monkeypatch.setattr(pc, "get_prod_section", lambda *args, **kwargs: section)
    with pytest.raises(KeyError, match="comparison_mode"):
        ConstructionTraceConfig.from_prod_config()
    section["comparison_mode"] = "shared_only"
    assert ConstructionTraceConfig.from_prod_config().comparison_mode == "shared_only"
    section.update(schema_version="2.0.0")
    with pytest.raises(ValueError, match="comparison_mode"):
        ConstructionTraceConfig.from_prod_config()
    section.pop("comparison_mode")
    assert ConstructionTraceConfig.from_prod_config().comparison_mode == "independent"


@pytest.mark.parametrize("mode", ["automatic", "engine_injected", ""])
def test_undeclared_comparison_modes_fail_closed(tmp_path, mode):
    with pytest.raises(ValueError, match="comparison_mode"):
        _shared_emitter(tmp_path, mode=mode)


def test_backtest_trace_call_passes_its_engine_after_processing():
    tree = ast.parse(Path("src/runtime/backtest_v2.py").read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "emit"
             and isinstance(node.func.value, ast.Name) and node.func.value.id == "_construction_trace"]
    assert len(calls) == 1
    arg = next(k.value for k in calls[0].keywords if k.arg == "engine")
    assert isinstance(arg, ast.Name) and arg.id == "engine"


def test_real_strict_handover_identity_survives_into_service_bar_trace(tmp_path):
    engine, adapter, bar, action = _processed()
    _in_expansion(engine, entry_idx=10)
    st = engine.state
    st.current_candle_index = 11
    st.displacement_candle.index = 9
    sweep = _candle(8, 92, 93, 89, 91)
    sweep.index = 8
    st.sweep_event = SweepEvent(Direction.LONG, 89, sweep, candle_index=8,
                                founding_reference=st.active_range.l_ref,
                                founding_range_size=st.active_range.size)
    engine.candle_buffer = [_candle(11, 100, 101, 99, 100.5)]
    engine.constructor = CRTConstructor(engine, profile=PROFILE_STRICT_FOUNDING)
    engine.entry_semantics = "resting_order"
    engine.sm.try_expansion_to_retest = lambda state, candle, atr, ev: engine.sm._commit_retest(
        state, candle, ev, reason="test committed retest", guard_operands=[])
    founding = _candle(12, 100, 101, 99, 100.5)
    engine.process_candle(founding, "HTF-1", bar_features=bar_features_for_test())
    packet = st.construction_handover
    assert packet is not None and st.active_trade.status == "OPEN"
    emitter = _shared_emitter(tmp_path)
    row = _emit(emitter, engine, founding)
    assert row["construction.step"]["policy_id"] == packet.to_dict()["payload"]["policy_id"]
    assert row["construction.handover_id"] == packet.handover_id
    engine.risk.approve_with_soft_conf = lambda *args: (False, None, 0.1)
    later = _candle(13, 100, 101, 99, 100.5)
    engine.process_candle(later, "HTF-1", bar_features=bar_features_for_test())
    row = _emit(emitter, engine, later)
    assert row["construction.status"] == "NO_CURRENT_STEP" and row["construction.step"] is None
    assert row["construction.handover_id"] == packet.handover_id


def test_backtest_builder_shared_only_needs_no_historical_ontology_file(tmp_path, monkeypatch):
    from runtime.backtest_v2 import BacktestRunner
    cfg = replace(_cfg(tmp_path, record_resolver_engine=False),
                  schema_version=CURRENT_TRACE_SCHEMA_VERSION, comparison_mode="shared_only",
                  ontology_source=str(tmp_path / "absent-historical.yaml"))
    monkeypatch.setattr(ConstructionTraceConfig, "from_prod_config", classmethod(lambda cls: cfg))
    # The builder reads cfg.timeframe too; without it the construction error is swallowed and None returned.
    runner = SimpleNamespace(cfg=SimpleNamespace(instrument="XAUUSD", timeframe="M15"), csv_path=None,
                             log=logging.getLogger("shared-trace-builder-test"),
                             _bar_structure_config_hash=lambda: "testhash")
    emitter = BacktestRunner._build_construction_trace_emitter(runner, "test-run")
    assert emitter is not None and emitter._resolver is None
    assert emitter.close()["identity"]["ontology_version"] is None

"""FR-096: characterize failed-supply buffering without inventing atomic rollback.

No xfail: the emitter promises a visible error and no interruption of the engine;
neither resolve nor emit promises rollback of the independent resolver's memory.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path


def test_failed_supply_is_visible_and_ohlc_is_retained(tmp_path, monkeypatch):
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from features.feature_schema import CANONICAL_FEATURES
    from runtime.crt_construction_trace import ConstructionTraceConfig, ConstructionTraceEmitter

    root = Path(__file__).resolve().parents[2]
    from features import crt_state_resolver as resolver_module
    monkeypatch.setattr(resolver_module, "_LINKS_CONFIG", root / resolver_module._LINKS_CONFIG)
    from config_layer import production_config as prod
    monkeypatch.setattr(prod, "_get_registry_path", lambda version, *a, **kw: root / "configs/production" / (version + ".json"))
    cfg = ConstructionTraceConfig(True, "2.0.0", str(tmp_path), "_trace.jsonl", 1,
        str(root / "configs/formulas/market_crt_states.yaml"), False, True, True)
    monkeypatch.chdir(tmp_path)
    emitter = ConstructionTraceEmitter(cfg, run_id="tiny", instrument="XAUUSD", timeframe="M15",
        corpus_path="synthetic", corpus_hash="a" * 64, config_version="test",
        config_hash="b" * 64, ontology_version="test")
    resolver = emitter._resolver
    assert resolver._sweep_geometry == "htf_range"
    features = dict.fromkeys(CANONICAL_FEATURES, 0.0)
    features.update(dict.fromkeys(resolver._required_when_features, 0.0))
    missing = sorted(resolver._required_when_features - resolver._waived_when_features)[0]
    del features[missing]
    features.update(open=100.0, high=102.0, low=98.0, close=101.0, atr_relative=1.0)
    previous = list(resolver._memory.ohlc_buffer)
    emitter.emit(bar_index=0, timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc), htf_id="tiny-htf",
        engine_state_before="RANGE", engine_state_after="RANGE", engine_action=None,
        engine_reason=None, feature_dict=features, gate_hooks=None)
    row = json.loads(emitter.path.read_text())
    assert row["ontology_state"] is None
    assert row["divergence_pair"] == "ENGINE:RANGE|ONTO:RESOLVER_ERROR"
    assert resolver._memory.ohlc_buffer == previous + [(100.0, 102.0, 98.0, 101.0)]

"""FR-095: metadata projects at current memory; no pre-commit snapshot is promised.

No xfail: resolve_metadata documents current-memory projection, and emit calls it
after resolving. Pin that ordering with real resolver and emitter functions.
"""
import dataclasses
import json
import logging
from datetime import datetime, timezone
from pathlib import Path


def test_trace_metadata_matches_current_post_resolve_memory(tmp_path, monkeypatch):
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
    features = dict.fromkeys(CANONICAL_FEATURES, 0.0)
    features.update(dict.fromkeys(resolver._required_when_features, 0.0))
    features.update(open=100.0, high=102.0, low=98.0, close=101.0, atr_relative=1.0)
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    index = resolver._memory.candle_index
    emitter.emit(bar_index=0, timestamp=timestamp, htf_id="tiny-htf", engine_state_before="RANGE",
        engine_state_after="RANGE", engine_action=None, engine_reason=None,
        feature_dict=features, gate_hooks=None)
    assert resolver._memory.candle_index == index + 1
    memory = dataclasses.asdict(resolver._memory)
    metadata = resolver.resolve_metadata(features, timestamp=timestamp)
    row = json.loads(emitter.path.read_text())
    assert row["resolver.projected_site"] == metadata.projected_funnel_site
    assert row["resolver.predicate_affinity"] == metadata.predicate_affinity
    assert dataclasses.asdict(resolver._memory) == memory
    assert "RESOLVER_ERROR" not in (row["divergence_pair"] or "")

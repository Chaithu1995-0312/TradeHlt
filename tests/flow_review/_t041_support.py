"""T-codex-041 helpers. All mutation is restricted to pytest temporary roots."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t037_support import sandbox, write_jsonl

ROOT = Path(__file__).resolve().parents[2]

def rejected(call, errors=(ValueError, RuntimeError, TypeError, KeyError)):
    """Accept explicit rejection; otherwise fail only at the contract assertion."""
    try:
        value = call()
    except errors:
        return
    raise AssertionError(f"Invalid input accepted: {value!r}")

def features():
    from features.feature_schema import CANONICAL_FEATURES
    return {k: float(i + 1) / 100 for i, k in enumerate(CANONICAL_FEATURES)} | {"session": 0.0}

def stage_record():
    return {"timestamp": "2026-01-01T00:00:00Z", "instrument": "EURUSD",
            "rr_achieved": 1.0, "duration_candles": 5, "features": features()}

def stage_transform(raw):
    from training import stage1_dataset_builder as m
    ok, reason, norm = m.validate_record_shape(raw, "STRICT")
    assert ok, f"Control record invalid: {reason}"
    return m.transform_record(raw, norm, {"run_id": "probe", "line_no": 1, "path": "probe"}, .70)

def trigger(root):
    from training.training_trigger import TrainingTrigger, TrainingTriggerConfig
    return TrainingTrigger(TrainingTriggerConfig(2, 24, 1, 6, root / "marker.json",
                            "logs/**/opportunities.jsonl", root / "integrity.jsonl", ("DRIFT",)))

def retrieval_config(root, **changes):
    from dataclasses import replace
    from retrieval.config import build_default_config
    return replace(build_default_config(), repo_root=root, index_dir=root / "index",
                   chroma_path=root / "chroma", metrics_log_path=root / "metrics.jsonl", **changes)

def document(root, text, name="probe.md"):
    from retrieval.corpus import Document
    return Document(root / name, "CURRENT", 1, "probe", text, metadata={"filepath": name})

def envelope(**changes):
    from bitnet.composition import build_synthetic_bitlinear_envelope
    result = build_synthetic_bitlinear_envelope(input_dim=2, hidden_dim=2, latent_dim=2,
                         n_residual_blocks=1, feature_names=["a", "b"])
    result.update(changes)
    return result

def backbone(stages=None):
    from bitnet.backbones import BitLinearResBackbone, build_default_bitlinear_stages
    if stages is None:
        stages = build_default_bitlinear_stages(input_dim=2, hidden_dim=2, latent_dim=2,
                                               n_residual_blocks=1)
    return BitLinearResBackbone(input_dim=2, hidden_dim=2, latent_dim=2,
                               n_residual_blocks=1, stages=stages)

def legacy_model():
    return {"schema": "legacy_6input", "layer1_w": [[1.] * 6], "layer1_b": [0.],
            "layer2_w": [[1.]], "layer2_b": [0.], "out_w": [[1.]], "out_b": [0.]}

def canonical_model():
    from features.feature_schema import CANONICAL_FEATURES, FEATURE_ORDER_HASH
    return {"schema_version": "bitnet_v3", "feature_dim": len(CANONICAL_FEATURES),
            "feature_names": list(CANONICAL_FEATURES), "feature_order_hash": FEATURE_ORDER_HASH,
            "layers": [{"weights": [[1.] * len(CANONICAL_FEATURES)], "scale": [1.]}]}

def write_model(root, obj):
    path = root / "probe_model.json"
    path.write_text(json.dumps(obj), encoding="utf-8")
    return str(path)

def bundle(root, **changes):
    from bitnet.model_bundle import write_model_bundle
    obj = envelope(**changes)
    return write_model_bundle(root / "probe.bundle", envelope=obj, metadata={},
        feature_schema={"train_feature_identities": [{"name": "a"}, {"name": "b"}]},
        label_contract={"label_contract_id": "TEST_LABEL", "economic_authority": "DIAGNOSTIC_ONLY"},
        metrics={}, training_manifest={}, evaluation_report={})

def gaussian_pairs(root, count=30, missing_rr=False, reverse=False):
    rows = []
    for j in range(count):
        i = count - j if reverse else j
        entry = {"event": "ENTRY", "trade_id": str(i), "instrument": "EURUSD",
                 "timestamp": f"2026-01-01T00:{i:02d}:00Z", "features": features()}
        exit = {"event": "EXIT", "trade_id": str(i), "timestamp": entry["timestamp"],
                "pnl_rr_net": float(i % 3 - 1), "win": bool(i % 2)}
        if missing_rr and j == 0:
            exit.pop("pnl_rr_net")
        rows.extend([entry, exit])
    return write_jsonl(root / "fusion.jsonl", rows)

def stop_gaussian_at_train(monkeypatch):
    from training import trainer
    captured = {}
    class Stop(Exception):
        pass
    def train(X, y):
        captured.update(X=X, y=y)
        raise Stop
    monkeypatch.setattr(trainer, "train_gaussian", train)
    return captured, Stop


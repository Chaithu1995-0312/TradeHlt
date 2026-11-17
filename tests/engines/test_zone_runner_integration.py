"""Real zone projection/scoring -> EngineRunner handoff -> DecisionEngine.

Other engine evidence is controlled; no broker/risk approval is implied.
"""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from core import engine_runner as er
from core.decision_engine import DecisionEngine
from core.feature_store import FeatureStore
from engines.live_engine import BitNetZoneGate
from features.feature_pipeline import FeaturePipeline, build_features
from features.market_calendar import UTC_CALENDAR
from runtime.live_engine_hook import _build_ohlcv_and_auxiliary


@pytest.fixture(scope="module")
def pipeline_features():
    rng = np.random.default_rng(42)
    raw = pd.DataFrame({
        "timestamp": pd.date_range("2024-01-01", periods=500, freq="15min"),
        "open": 100.0, "high": rng.uniform(102.0, 104.0, 500),
        "low": rng.uniform(96.0, 98.0, 500),
        "close": rng.uniform(99.0, 101.0, 500), "volume": 100.0,
    })
    enriched, _ = FeaturePipeline(raw, calendar=UTC_CALENDAR).run()
    row = enriched.loc[enriched["session"] == 1].iloc[0]
    trade_data = build_features(row)
    trade_data["macd_hist"] = trade_data["macd_hist_z"]
    ohlcv, auxiliary = _build_ohlcv_and_auxiliary(trade_data)
    features = FeatureStore().process(0, row["timestamp"], ohlcv, auxiliary).features
    assert features["session"] == "london"
    return features


def _runner(monkeypatch, tmp_path, features, *, near=True, mode="hard",
            execution_mode="normal", order=None, samples=100):
    order = order or ["ema_fast", "session", "close"]
    # Synthetic artifact is centered on this observation; no trained model is changed.
    center = [1.0 if name == "session" else float(features[name]) for name in order]
    if not near:
        center = [value + 100.0 for value in center]
    zones = [{"id": f"synthetic-{i}", "mu": center,
              "sigma": [1.0] * len(order), "weights": [1.0] * len(order),
              "threshold": 0.25, "weight": samples} for i in range(3)]
    path = tmp_path / "synthetic-zones.json"
    path.write_text(json.dumps({"schema_version": "v4_gaussian",
                                "feature_order": order, "zones": zones}), encoding="utf-8")
    # Use the real loader, feature-order check, watcher, and Gaussian scorer.
    gate = BitNetZoneGate(zone_path=str(path), config={
        "feature_cluster_similarity_min_samples": 50, "zone_gate_top_k": 3,
    })
    assert gate.is_loaded
    assert gate.feature_order == order

    root = Path(__file__).resolve().parents[2]
    version = (root / "configs/production/ACTIVE_VERSION").read_text().strip()
    prod = json.loads((root / f"configs/production/{version}.json").read_text())
    runner = er.EngineRunner.__new__(er.EngineRunner)
    runner.config = {**deepcopy(er.ENGINE_RUNNER_DEFAULTS), **prod["decision_engine"],
                     "feature_cluster_similarity_mode": mode,
                     "feature_cluster_similarity_execution_mode": execution_mode}
    runner._zone_gate = gate
    runner.decision = DecisionEngine(runner.config)
    runner.adapter = Mock(compute=Mock(return_value={"score": 1.0}))
    runner.gaussian = Mock(compute=Mock(return_value={"score": 0.9}))
    runner.rr = Mock(compute=Mock(return_value={"score": 0.9}))
    runner.fusion = Mock(cfg=SimpleNamespace(**er.ENGINE_RUNNER_DEFAULTS["fusion_engine"]),
                         compute=Mock(return_value={"final_score": 0.9}))
    runner.collector = Mock()
    runner._audit = Mock()
    runner._acceptance = Mock(get_thresholds=Mock(return_value={}))
    runner._convergence = Mock()
    runner.dual_cfg = deepcopy(er.DUAL_ENGINE_DEFAULTS)
    runner._score_component_weights = (0.35, 0.25, 0.20, 0.20)
    runner.gaussian_shadow = None
    runner.rr_fusion = None
    runner._last_regime = "neutral"
    runner._belief_enabled = False
    runner._regime_governor_enabled = False
    runner._fusion_use_evaluate = False
    runner._fusion_compare_evaluate = False
    # Independent regime evidence is controlled; zone scoring and decisions stay real.
    for name in ("breakout_engine", "trap_engine"):
        monkeypatch.setattr(er, name, lambda *_: {"engine": "synthetic",
                                                "score": 0.9, "direction": 1})
    monkeypatch.setattr(er, "_emit_enveloped_jsonl", Mock())
    return runner, center


def _run(runner, features):
    inputs = {**deepcopy(features), "direction": 1}
    before = deepcopy(inputs)
    result = runner.run(inputs, {"symbol": "SYNTHETIC", "timeframe": "M15"})
    assert inputs == before
    record = runner.collector.log.call_args.args[0]
    # Exercise the public dictionary shape as a persisted consumer sees it.
    zone = json.loads(json.dumps(record["engines"]["feature_cluster_similarity"]))
    return result, zone


@pytest.mark.parametrize("order", [
    ["ema_fast", "session", "close"], ["close", "ema_fast", "session"],
])
def test_pipeline_named_session_reaches_real_runner_decision(monkeypatch, tmp_path, pipeline_features, order):
    runner, expected = _runner(monkeypatch, tmp_path, pipeline_features, order=order)
    result, zone = _run(runner, pipeline_features)
    assert zone["meta"]["vector"] == expected
    assert zone["score"] == pytest.approx(1.0)
    assert zone["passed"] is True
    assert result["decision"] == "execute"
    assert result["reason"] == "all_conditions_met"
    assert pipeline_features["session"] == "london"


@pytest.mark.parametrize("mode", ["hard", "soft"])
def test_computed_zone_failure_still_vetoes(monkeypatch, tmp_path, pipeline_features, mode):
    runner, _ = _runner(monkeypatch, tmp_path, pipeline_features, near=False, mode=mode)
    result, zone = _run(runner, pipeline_features)
    assert zone["passed"] is False
    assert result["decision"] == "reject"
    assert result["reason"] == "feature_cluster_similarity_invalid"


def test_force_pass_preserves_real_failure(monkeypatch, tmp_path, pipeline_features):
    runner, _ = _runner(monkeypatch, tmp_path, pipeline_features, near=False, execution_mode="force_pass")
    result, zone = _run(runner, pipeline_features)
    assert zone["passed"] is True
    assert zone["meta"]["real_passed"] is False
    assert zone["meta"]["force_pass_override"] is True
    assert result["decision"] == "execute"


def test_underpowered_registry_keeps_existing_bypass(monkeypatch, tmp_path, pipeline_features):
    runner, _ = _runner(monkeypatch, tmp_path, pipeline_features, near=False, samples=1)
    assert runner._zone_gate._underpowered
    result, zone = _run(runner, pipeline_features)
    assert zone["passed"] is True
    assert result["decision"] == "execute"


def test_invalid_session_cannot_reach_decision_as_pass(monkeypatch, tmp_path, pipeline_features):
    runner, _ = _runner(monkeypatch, tmp_path, pipeline_features)
    result, zone = _run(runner, {**pipeline_features, "session": "unknown-session"})
    assert zone["passed"] is False
    assert zone["meta"]["vector"] == []
    assert result["decision"] == "reject"
    assert result["reason"] == "feature_cluster_similarity_invalid"

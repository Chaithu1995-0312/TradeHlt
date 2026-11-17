"""Consensus caller parity and actual active-config fusion contribution."""
import ast
import json
from pathlib import Path

import pytest

from core.fusion_engine import FusionConfig, FusionEngine
from strategies.strategy_orchestrator import OrchestratorResult
from tests.engines.test_zone_runner_integration import pipeline_features  # shared real-pipeline fixture

ROOT = Path(__file__).resolve().parents[2]


def result(signal="BUY", score=0.8, confidence=0.6):
    return OrchestratorResult(signal, confidence, score, 3, 3, 3, 1.0,
                              None, [], "XAUUSD", "M15")


def fusion(**overrides):
    version = (ROOT / "configs/production/ACTIVE_VERSION").read_text().strip()
    section = json.loads((ROOT / f"configs/production/{version}.json").read_text())["fusion_engine"]
    return FusionEngine(None, config=FusionConfig.from_section({**section, **overrides}))


def engines(consensus=True):
    outputs = {k: {"score": 0.5, "direction": 1} for k in
               ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")}
    if consensus:
        outputs["strategy_consensus"] = {"score": 0.8, "direction": 1}
    return outputs


@pytest.mark.parametrize("signal,direction", [("BUY", 1), ("SELL", -1)])
def test_shared_handoff_uses_score_and_consensus_direction(signal, direction):
    assert result(signal).to_fusion_context() == {
        "strategy_consensus_score": 0.8, "strategy_consensus_direction": direction}


@pytest.mark.parametrize("signal,confidence", [("NO_TRADE", 0.6), ("BUY", 0.0)])
def test_nonactionable_consensus_is_absent(signal, confidence):
    assert result(signal, confidence=confidence).to_fusion_context() == {}


def test_both_production_callers_execute_shared_adapter():
    # Execute the actual caller handoff expressions, including a candidate whose
    # direction differs from the consensus. This catches score/confidence drift
    # and the former backtest candidate-direction substitution.
    for file, receiver, argument in [
        ("src/runtime/live_engine_hook.py", "context", "_orch_result.to_fusion_context()"),
        ("src/runtime/backtest_v2.py", "_er_context", "_strat_consensus_context"),
    ]:
        tree = ast.parse((ROOT / file).read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and ast.unparse(n.func) == f"{receiver}.update"
                 and len(n.args) == 1 and ast.unparse(n.args[0]) == argument]
        assert len(calls) == 1
        env = {receiver: {"candidate_direction": 1}, "_orch_result": result("SELL"),
               "_strat_consensus_context": result("SELL").to_fusion_context()}
        exec(compile(ast.fix_missing_locations(ast.Module(
            body=[ast.Expr(value=calls[0])], type_ignores=[])), file, "exec"), env)
        assert env[receiver]["strategy_consensus_score"] == 0.8
        assert env[receiver]["strategy_consensus_direction"] == -1


@pytest.mark.parametrize("regime,weight", [("trend", 0.1), ("range", 0.1),
                                        ("neutral", 0.0), ("HIGH_VOLATILITY", 0.3)])
def test_regime_override_contribution_with_zero_base(regime, weight):
    engine = fusion()
    assert engine.cfg.weight_strategy_consensus == 0.0
    output = engine.compute(engines(), regime=regime)
    audit = output["weight_audit"]
    assert audit["source"] == "regime"
    assert audit["effective_weights"]["strategy_consensus"] == pytest.approx(weight)
    assert audit["contributions"]["strategy_consensus"] == pytest.approx(weight * 0.8)
    assert sum(audit["contributions"].values()) == pytest.approx(audit["weighted_score"])
    # Direct perturbation establishes actual arithmetic participation.
    changed = engines()
    changed["strategy_consensus"]["score"] = 0.2
    other = fusion().compute(changed, regime=regime)
    assert output["final_score"] - other["final_score"] == pytest.approx(weight * 0.6)


def test_scalar_and_explicit_priority():
    assert fusion().compute(engines())["weight_audit"]["effective_weights"]["strategy_consensus"] == 0.0
    weights = {k: 0.125 for k in engines(False)}
    weights["strategy_consensus"] = 0.5
    audit = fusion().compute(engines(), weights=weights, regime="trend")["weight_audit"]
    assert audit["source"] == "explicit"
    assert audit["contributions"]["strategy_consensus"] == pytest.approx(0.4)


def test_absent_consensus_preserves_existing_zero_score_denominator_policy():
    output = fusion().compute(engines(False), regime="trend")
    audit = output["weight_audit"]
    assert audit["consensus_present"] is False
    assert audit["effective_weights"]["strategy_consensus"] == pytest.approx(0.1)
    assert audit["contributions"]["strategy_consensus"] == 0.0
    assert output["final_score"] == pytest.approx(0.45)


def test_dead_zone_renormalization_is_reported():
    engine = fusion()
    engine._health_zonegate.is_dead = lambda: True
    audit = engine.compute(engines(), regime="trend")["weight_audit"]
    assert audit["resolved_weights"]["feature_cluster_similarity"] == 0.12
    assert audit["effective_weights"]["feature_cluster_similarity"] == 0.0
    assert audit["effective_weights"]["strategy_consensus"] == pytest.approx(0.1 / 0.88)
    assert sum(audit["contributions"].values()) == pytest.approx(audit["weighted_score"])


def test_documented_synthetic_happy_flow_arithmetic():
    outputs = engines()
    for name, score in {"crt": 0.9, "ema_momentum_kernel": 0.8,
                        "feature_cluster_similarity": 0.7, "candle_commitment": 0.85}.items():
        outputs[name]["score"] = score
    assert fusion().compute(outputs, regime="trend")["final_score"] == 0.836


@pytest.mark.parametrize("evaluate_selected", [False, True])
def test_real_runner_forwards_consensus_to_real_fusion(monkeypatch, tmp_path, pipeline_features, evaluate_selected):
    from tests.engines.test_zone_runner_integration import _runner
    from core import engine_runner as er

    features = {**pipeline_features, "session": "london", "momentum_score": 0.5, "direction": 1,
                "ema_spread": 0.0, "volatility_ratio": 0.0, "instrument": "XAUUSD",
                "ema_fast": 100.0, "close": 100.0}
    runner, _ = _runner(monkeypatch, tmp_path, features)
    runner.fusion = fusion()
    runner._fusion_use_evaluate = evaluate_selected
    runner._evaluate_fusion_path = lambda *_: {"final_score": 0.75}
    inputs = dict(features)
    # The real detector selects range for these controlled regime inputs.
    assert er.detect_regime(inputs, runner.dual_cfg) == "range"
    runner.run(inputs, context=result().to_fusion_context())
    recorded = runner._audit.record_fusion.call_args.args[0]
    assert recorded["final_score_path"] == ("evaluate" if evaluate_selected else "compute")
    audit = recorded["weight_audit"]
    assert audit["regime"] == "RANGING"
    assert audit["consensus_present"] is True
    assert audit["contributions"]["strategy_consensus"] == pytest.approx(0.08)


def test_missing_regime_profile_uses_scalar_weights():
    audit = fusion(regime_fusion_weights={}).compute(engines(), regime="trend")["weight_audit"]
    assert audit["source"] == "scalar"
    assert audit["regime"] == "TRENDING"
    assert audit["contributions"]["strategy_consensus"] == 0.0


def test_rejected_conflict_has_no_computed_contribution():
    outputs = engines()
    outputs["crt"]["direction"] = -1
    output = fusion(conflict_resolution_policy="conservative").compute(outputs, regime="trend")
    assert output["reason"] == "directional_conflict"
    assert "weight_audit" not in output

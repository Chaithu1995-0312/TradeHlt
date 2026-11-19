from core import engine_runner
from core.signal_audit import SignalAuditRecorder
from core.engine_runner import ENGINE_RUNNER_DEFAULTS


def _make_runner():
    class DummyAdapter:
        def compute(self, payload):
            return {"score": 1.0, "reason": "ok"}

    class DummyGaussian:
        def compute(self, payload, **kwargs):
            return {"score": 0.2}

    class DummyBitNet:
        def compute(self, payload):
            return {"zone": 0.4}

    class DummyCandleCommitment:
        def compute(self, payload):
            return {"score": 0.3}

    class DummyDecision:
        def evaluate(self, score, p_win, feature_cluster_similarity, fusion, config):
            return {"decision": "Approved", "confidence": 0.9, "reason": "ok"}

    class DummyFusion:
        def __init__(self):
            self.called = False
            self.last = None
            # EPIC-84: run() reads the per-engine weights from fusion.cfg (FusionConfig).
            from types import SimpleNamespace
            self.cfg = SimpleNamespace(**ENGINE_RUNNER_DEFAULTS["fusion_engine"])

        def compute(self, payload, *, regime=None, **kwargs):
            self.called = True
            self.last = payload
            self.last_regime = regime
            return {"final_score": 0.8}

    class DummyCollector:
        def __init__(self):
            self.records = []

        def log(self, payload):
            self.records.append(payload)

    runner = engine_runner.EngineRunner.__new__(engine_runner.EngineRunner)
    runner.config = dict(ENGINE_RUNNER_DEFAULTS)
    runner.adapter = DummyAdapter()
    runner.gaussian = DummyGaussian()
    runner.bitnet = DummyBitNet()
    runner.candle_commitment = DummyCandleCommitment()
    runner.fusion = DummyFusion()
    runner.collector = DummyCollector()
    runner._zone_gate = None   # score_zone_cluster is stubbed; the gate object is never read
    runner.dual_cfg = dict(engine_runner.DUAL_ENGINE_DEFAULTS)
    runner._audit = SignalAuditRecorder(debug_mode=False)
    runner.decision = DummyDecision()
    runner.gaussian_shadow = None
    runner.rr_fusion = None
    runner._rr_fusion_enabled = False
    runner._last_regime = None
    runner._belief_enabled = False
    runner._regime_governor_enabled = False
    from core.regime_governor import RegimeGovernor
    runner._regime_governor = RegimeGovernor()
    runner._fusion_use_evaluate = False
    runner._fusion_compare_evaluate = False
    from core.acceptance_controller import AcceptanceController
    # EPIC-84 STORY-84.2: AcceptanceController has no defaults — explicit complete config
    # (active-config values + declared cold-path thresholds).
    runner._acceptance = AcceptanceController({
        "theta_min": 0.5, "theta_max": 0.95, "min_history": 10, "fusion_percentile": 85,
        "acceptance_alpha": 0.01, "acceptance_target_low": 0.05, "acceptance_target_high": 0.15,
        "acceptance_k_sigma": 1.0, "acceptance_window": 200,
        "engine_threshold": 0.60, "fusion_threshold": 0.65, "score_threshold": 0.45,
    })
    from core.convergence_controller import ConvergenceController
    runner._convergence = ConvergenceController(window_size=500)
    # PLAN-002: engines-path weights — test uses legacy defaults
    runner._score_component_weights = (0.35, 0.25, 0.20, 0.20)
    return runner


def _stub_zone_gate(*args, **kwargs):
    """Stub for engine_runner.score_zone_cluster — returns neutral pass so dual-gate tests
    are not affected by canonical-key validation added in feature_cluster_similarity.py."""
    return {"score": 0.4, "passed": True, "meta": {}}


def test_enabled_governor_rejects_invalid_candle_time_without_updating_history(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.1})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()
    runner._regime_governor_enabled = True
    features = {
        "direction": 1,
        "trend_bias": 1.0,
        "ema_spread": 0.9,
        "momentum_score": 0.8,
        "volatility_ratio": 1.2,
        "sweep_detected": 1.0,
        "disp_strength": 1.0,
    }
    for payload in (features, {**features, "timestamp": "invalid"}):
        result = runner.run(payload, {"symbol": "AUDUSD"})
        assert result["decision"] == "REJECT"
        assert result["reason"] == "ultron_gate:invalid_candle_timestamp"
        assert "evaluated=0" in runner._regime_governor.report()

    result = runner.run({**features, "timestamp": "2026-09-10T08:45:00+00:00"},
                        {"symbol": "AUDUSD"})
    assert result["selected_direction"] == 1
    assert "evaluated=1" in runner._regime_governor.report()


def test_dual_gate_trend_selects_breakout(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.1})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()

    input_data = {
        "direction": 1,  # EPIC-84: per-trade value, required (no fallback to long)
        "trend_bias": 1.0,
        "ema_spread": 0.9,
        "momentum_score": 0.8,
        "volatility_ratio": 1.2,
        "sweep_detected": 1.0,
        "disp_strength": 1.0,
    }

    out = runner.run(input_data, {"symbol": "AUDUSD"})
    assert out["decision"] == "Approved"
    assert out["selected_engine"] == "breakout"
    assert out["regime"] == "trend"


def test_dual_gate_range_selects_trap(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.1})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()

    input_data = {
        "direction": 1,  # EPIC-84: per-trade value, required (no fallback to long)
        "trend_bias": -1.0,
        "ema_spread": 0.05,
        "momentum_score": 0.1,
        "volatility_ratio": 0.5,
        "sweep_detected": 1.0,
        "disp_strength": 0.9,
    }

    out = runner.run(input_data, {"symbol": "AUDUSD"})
    assert out["decision"] == "Approved"
    assert out["selected_engine"] == "trap"
    assert out["regime"] == "range"


def test_dual_gate_neutral_low_confidence_rejects(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.1})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()

    input_data = {
        "direction": 1,  # EPIC-84: per-trade value, required (no fallback to long)
        "trend_bias": 0.0,
        "ema_spread": 0.02,
        "momentum_score": 0.02,
        "volatility_ratio": 1.1,
        "sweep_detected": 0.0,
        "disp_strength": 0.1,
    }

    out = runner.run(input_data, {"symbol": "AUDUSD"})
    # Owner decision 2026-11-18: the regime vote is information, not a veto. The thesis trade is
    # approved on its own direction and the refused vote is recorded next to it.
    assert out["decision"] == "Approved"
    assert out["approved_by"] == "crt_thesis"
    assert out["selected_direction"] == 1
    assert out["regime_vote"]["status"] == "REFUSED"
    assert out["regime_vote"]["reason"] == "neutral_low_confidence"


def test_layered_flow_fusion_runs_before_dual_vote(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.1})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()

    input_data = {
        "direction": 1,  # EPIC-84: per-trade value, required (no fallback to long)
        "trend_bias": 0.0,
        "ema_spread": 0.02,
        "momentum_score": 0.02,
        "volatility_ratio": 1.1,
        "sweep_detected": 0.0,
        "disp_strength": 0.1,
    }

    out = runner.run(input_data, {"symbol": "AUDUSD"})
    assert runner.fusion.called is True
    assert set(runner.fusion.last.keys()) == {"crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment"}
    assert out["regime_vote"]["status"] == "REFUSED"   # recorded, no longer a veto



def test_vote_that_disagrees_with_the_thesis_is_recorded_not_blocking(monkeypatch):
    monkeypatch.setattr(engine_runner, "crt_compute",
                        lambda trade_id, features, context: {"score": 0.6})
    monkeypatch.setattr(engine_runner, "score_zone_cluster", _stub_zone_gate)
    runner = _make_runner()
    features = {"direction": -1, "trend_bias": 1.0, "ema_spread": 0.9, "momentum_score": 0.8,
                "volatility_ratio": 1.2, "sweep_detected": 0.0, "disp_strength": 0.4}
    out = runner.run(features, {"symbol": "AUDUSD"})
    assert out["regime_vote"]["status"] == "DISAGREES"
    assert out["regime_vote"]["vote_direction"] == 1 and out["regime_vote"]["thesis_direction"] == -1
    assert out["selected_direction"] == -1          # the thesis direction, not the vote's
    assert out["approved_by"] == "crt_thesis"

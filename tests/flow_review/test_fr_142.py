"""FR-142: characterize the heuristic kernel scale, without claiming calibration.

INSUFFICIENT EVIDENCE: no requirement for a calibrated outcome probability was found.
"""


def test_kernel_score_is_bounded_for_synthetic_inputs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from engines.ema_momentum_kernel import EmaMomentumKernel
    from features.feature_schema import CANONICAL_FEATURES

    kernel = EmaMomentumKernel({"gaussian_mu": 0.0, "gaussian_sigma": 1.0,
                                "gaussian_registry_path": str(tmp_path / "registry.json")},
                               instrument="XAUUSD")
    features = dict.fromkeys(CANONICAL_FEATURES, 0.0)
    features.update(ema_fast=101.0, ema_slow=100.0, momentum_score=0.5,
                    _data_integrity="real")
    result = kernel.compute(features)
    assert 0 <= result["score"] <= 1

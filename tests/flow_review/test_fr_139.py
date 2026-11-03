"""FR-139: characterize attainable disagreement, without inventing calibration intent.

INSUFFICIENT EVIDENCE: no required penalty magnitude is specified.
"""


def test_penalty_increases_with_disagreement(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import logging
    from pathlib import Path
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from config_layer import production_config as prod
    root = Path(__file__).resolve().parents[2]
    version = (root / "configs/production/ACTIVE_VERSION").read_text().strip()
    config_copy = tmp_path / (version + ".json")
    config_copy.write_bytes((root / "configs/production" / (version + ".json")).read_bytes())
    monkeypatch.setattr(prod, "_get_registry_path", lambda *a, **kw: config_copy)
    import utils.logging_config as logs
    monkeypatch.setattr(logs, "LOG_DIR", tmp_path / "logs")
    from core.convergence_controller import ConvergenceController

    keys = ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")
    ctrl = ConvergenceController(warmup_bars=0)
    agreement = ctrl.apply(dict.fromkeys(keys, 0.0), weighted_score=0.8, debug=True)
    disagreement = ctrl.apply(dict(zip(keys, (0.0, 1.0, 0.0, 1.0))),
                              weighted_score=0.8, debug=True)
    assert agreement["variance"] == 0
    assert 0 < disagreement["variance"] <= 0.25
    assert 0 < agreement["debug"]["penalty"] < disagreement["debug"]["penalty"] < 0.12
    assert disagreement["final_score"] < agreement["final_score"]

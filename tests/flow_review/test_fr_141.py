"""FR-141: a weak check derived from score is not necessarily a duplicate gate."""


def test_weak_gate_rejects_a_score_that_passes_score_gate():
    from core.decision_engine import DecisionEngine

    cfg = dict(score_threshold=0.55, p_win_threshold=0.4, weak_link_weight=0.3,
               weak_component_threshold=0.4, threshold_percentile=85,
               threshold_min=0.45, threshold_max=0.65, threshold_window=100,
               fallback_top_n=3)
    engine = DecisionEngine(cfg)
    score = 0.57
    assert score > engine.current_threshold
    result = engine.evaluate(score, 0.9, {"valid": True},
                             {"candle_polarity": 0.8, "weak_component": 1 - score}, cfg)
    assert result["decision"] == "reject"
    assert result["reason"] == "weak_setup"

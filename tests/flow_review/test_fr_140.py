"""FR-140: non-finite evidence must not authorize execution."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-140")
@pytest.mark.parametrize("field", ["score", "p_win", "weak_component"])
def test_nan_evidence_is_rejected(field):
    from core.decision_engine import DecisionEngine

    cfg = dict(score_threshold=0.55, p_win_threshold=0.4, weak_link_weight=0.3,
               weak_component_threshold=0.4, threshold_percentile=85,
               threshold_min=0.45, threshold_max=0.65, threshold_window=100,
               fallback_top_n=3)
    values = dict(score=0.9, p_win=0.9, weak_component=0.1)
    values[field] = float("nan")
    result = DecisionEngine(cfg).evaluate(
        score=values["score"], p_win=values["p_win"],
        feature_cluster_similarity={"valid": True},
        fusion={"weak_component": values["weak_component"]}, config=cfg)
    assert result["decision"] == "reject", f"{field}=NaN authorized execution: {result}"

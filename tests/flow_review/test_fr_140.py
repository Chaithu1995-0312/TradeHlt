"""FR-140: explicit finite evidence; batch decisions never promote rejection."""
import pytest

from core.decision_engine import DecisionEngine


CFG = dict(score_threshold=0.55, p_win_threshold=0.4, weak_link_weight=0.3,
           weak_component_threshold=0.4, threshold_percentile=85,
           threshold_min=0.45, threshold_max=0.65, threshold_window=100,
           fallback_top_n=3)


def signal():
    return dict(score=0.9, p_win=0.9, feature_cluster_similarity={"valid": True},
                fusion={"weak_component": 0.1}, config=dict(CFG))


@pytest.mark.parametrize("field", ["score", "normalized_score", "p_win", "weak_component"])
@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -float("inf")],
                         ids=["nan", "positive_inf", "negative_inf"])
def test_non_finite_evidence_is_rejected_without_history_update(field, invalid):
    engine = DecisionEngine(CFG)
    clean = DecisionEngine(CFG)
    # Check both cold and populated history, and raw score even when normalization is valid.
    for populated in (False, True):
        if populated:
            engine.evaluate(**signal())
            clean.evaluate(**signal())
        item = signal()
        item["fusion"]["normalized_score"] = 0.9
        target = item["fusion"] if field in ("normalized_score", "weak_component") else item
        target[field] = invalid
        count = engine._dynamic_threshold.n_samples
        threshold = engine.current_threshold
        result = engine.evaluate(**item)
        assert result == dict(decision="reject", reason="non_finite_evidence",
                              confidence=0.0, threshold_used=round(threshold, 4),
                              reject_stage="non_finite_evidence")
        assert engine._dynamic_threshold.n_samples == count
        assert engine.current_threshold == threshold
        assert engine.evaluate(**signal()) == clean.evaluate(**signal())


def test_weak_component_is_required():
    engine = DecisionEngine(CFG)
    item = signal()
    del item["fusion"]["weak_component"]
    with pytest.raises(KeyError, match="weak_component"):
        engine.evaluate(**item)
    assert engine._dynamic_threshold.n_samples == 0


@pytest.mark.parametrize("missing", ["score", "p_win", "feature_cluster_similarity", "fusion", "config"])
def test_batch_requires_explicit_signal_fields(missing):
    engine = DecisionEngine(CFG)
    item = signal()
    del item[missing]
    with pytest.raises(KeyError, match=missing):
        engine.decide_batch([item])
    assert engine._dynamic_threshold.n_samples == 0


@pytest.mark.parametrize("missing", ["score", "p_win"])
def test_single_signal_requires_numeric_arguments(missing):
    item = signal()
    del item[missing]
    with pytest.raises(TypeError, match=missing):
        DecisionEngine(CFG).evaluate(**item)


def test_normalized_score_is_used_only_when_explicit():
    item = signal()
    item["score"] = 0.1
    assert DecisionEngine(CFG).evaluate(**item)["reason"] == "low_score"
    item["fusion"]["normalized_score"] = 0.9
    assert DecisionEngine(CFG).evaluate(**item)["decision"] == "execute"
    item["fusion"]["normalized_score"] = None
    with pytest.raises(TypeError):
        DecisionEngine(CFG).evaluate(**item)


def test_batch_preserves_all_rejections():
    items = [signal() for _ in range(4)]
    items[0]["score"] = float("nan")
    items[1]["score"] = 0.01
    items[2]["p_win"] = 0.01
    items[3]["fusion"]["weak_component"] = 0.9
    results = DecisionEngine(CFG).decide_batch(items)
    assert [r["decision"] for r in results] == ["reject"] * 4
    assert [r["reason"] for r in results] == [
        "non_finite_evidence", "low_score", "low_probability", "weak_setup"]


def test_all_invalid_batch_has_no_execution():
    items = [signal() for _ in range(3)]
    for item in items:
        item["p_win"] = float("nan")
    engine = DecisionEngine(CFG)
    assert all(r["decision"] == "reject" for r in engine.decide_batch(items))
    assert engine._dynamic_threshold.n_samples == 0


def test_batch_keeps_valid_acceptance_and_invalid_rejection():
    valid, invalid = signal(), signal()
    invalid["fusion"]["weak_component"] = float("nan")
    assert [r["decision"] for r in DecisionEngine(CFG).decide_batch([invalid, valid])] == [
        "reject", "execute"]

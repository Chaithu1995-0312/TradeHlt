"""The active config states the score bar the engine enforces, and an invalid price zone refuses a trade."""
import json
from pathlib import Path

import pytest

from config_layer.production_config import get_prod_section
from core.decision_engine import DecisionEngine

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = "v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11"


def decide(cfg, score, p_win=0.9, zone_valid=True):
    # EngineRunner passes weak_component = 1 - final_score and no normalized_score.
    return DecisionEngine(cfg).evaluate(
        score=score, p_win=p_win, feature_cluster_similarity={"valid": zone_valid},
        fusion={"weak_component": max(0.0, 1.0 - score)}, config=cfg)


def previous_decision_config():
    path = ROOT / f"configs/production/{PREVIOUS}.json"
    return json.loads(path.read_text(encoding="utf-8"))["decision_engine"]


def test_every_setting_that_names_the_score_bar_agrees():
    cfg = get_prod_section("decision_engine")
    bar = 1.0 - cfg["weak_component_threshold"]
    assert cfg["threshold_min"] == cfg["threshold_max"] == cfg["score_threshold"] == pytest.approx(bar)


def test_score_below_the_bar_is_refused_by_name_and_the_bar_itself_passes():
    cfg = get_prod_section("decision_engine")
    assert decide(cfg, 0.5999)["reason"] == "low_score"
    assert decide(cfg, 0.60)["decision"] == "execute"


def test_stating_the_bar_changes_no_decision():
    new, old = get_prod_section("decision_engine"), previous_decision_config()
    for i in range(0, 10001):
        for p_win in (0.39, 0.4):
            score = i / 10000
            assert decide(new, score, p_win)["decision"] == decide(old, score, p_win)["decision"], score


def test_invalid_price_zone_refuses_even_a_top_score_and_is_not_bypassed():
    result = decide(get_prod_section("decision_engine"), 0.99, zone_valid=False)
    assert (result["decision"], result["reason"]) == ("reject", "feature_cluster_similarity_invalid")
    assert get_prod_section("backtest")["bypass_zone_invalid"] is False

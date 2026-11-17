"""Joined equation chain (user design 2026-11-02): map generator + local reference evaluator.

The map must be read from the sources of truth on every run (no hand-copied equations), and
the evaluator's funnel and CRT-state join must add up. No economic claim is tested.
"""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _builder():
    spec = importlib.util.spec_from_file_location("build_equation_map", ROOT / "scripts/analysis/build_equation_map.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def eq_map():
    return _builder().build()


def test_reads_recognise_every_feature_access_form():
    module = _builder()
    fn = ast.parse(
        "def compute(self, features, candle):\n"
        "    a = self._x(features, 'rsi_14'); b = f('atr_relative'); c = features.get('trend_bias')\n"
        "    d = features['close']; e = candle['open']; g = cfg['min_score']; h = cfg.get('edge')\n"
    ).body[0]
    feats, cfgs = module._reads(fn)
    assert feats == {"rsi_14", "atr_relative", "trend_bias", "close", "open"}
    assert cfgs == {"min_score", "edge"}


def test_every_layer_is_present_and_linked(eq_map):
    counts = eq_map["counts"]
    assert counts["strategies"] == 17 and counts["crt_states"] >= 9 and counts["walk_cards"] == 9      # Cards 1-9: SWEEP ... ENGINE GATE
    assert counts["vector_slots_with_fm"] == counts["vector_slots"]       # every slot has an FM id
    assert counts["fm_with_formula"] >= counts["fm"] - 4
    kinds = {e["kind"] for e in eq_map["edges"]}
    # event_bound_input (CH-event-bound-inputs): FM reads a value the CRT engine records at an event,
    # drawn as CRT state -> FM (the reverse of the candle -> feature -> CRT state chain).
    assert kinds == {"fm_depends_on", "crt_predicate", "strategy_input", "trade_plan", "booked_trade",
                     "event_bound_input"}


def test_strategy_equations_come_from_source(eq_map):
    for s in eq_map["strategies"]:
        assert s["conditions"] and s["inputs"], s["id"]
        assert s["config_error"] is None, s["id"]
        assert "compute" in s["methods"]
        path, line = s["citation"].split(" · ")[0].rsplit(":", 1)
        assert "def compute" in (ROOT / path).read_text(encoding="utf-8").splitlines()[int(line) - 1]
        for i in s["inputs"]:
            assert i["status"] in {"FM", "CANDLE", "VECTOR_ONLY", "UNREGISTERED"}


def test_gaps_name_their_layer_and_item(eq_map):
    for g in eq_map["gaps"]:
        assert g["layer"] in {"FM", "FEATURE_STATE", "STRATEGY"} and g["where"] and g["item"]
    unregistered = {(g["where"], g["item"]) for g in eq_map["gaps"] if g["layer"] == "STRATEGY"}
    flagged = {(s["id"], i["name"]) for s in eq_map["strategies"] for i in s["inputs"]
               if i["status"] in ("UNREGISTERED", "VECTOR_ONLY")}
    assert unregistered == flagged


def test_account_layer_matches_the_account_rules(eq_map):
    from config_layer.production_config import get_prod_section
    from core.position_sizing import AccountRules

    rules = AccountRules.from_capital_management(get_prod_section("capital_management"), consumer="test")
    by_symbol = {e["symbol"]: e for e in eq_map["account"]["equations"]}
    assert eq_map["account"]["active_account"] == rules.account_id
    assert by_symbol["K"]["value_inr"] == rules.capital_inr
    assert by_symbol["SL_max"]["value_inr"] == pytest.approx(rules.max_sl_inr)
    assert by_symbol["day_stop_pct"]["value_inr"] is None and by_symbol["day_stop_pct"]["value_pct"] > 0


@pytest.mark.slow
def test_evaluator_funnel_and_crt_join_add_up():
    from research.equation_chain import evaluate_chain

    r = evaluate_chain("XAUUSD", "M15", "2024-07-01", "2024-07-07", "S2", "LONG", warmup_bars=2000)
    f = r["funnel"]
    assert f["crt_state_errors"] == 0 and f["strategy_errors"] == 0
    assert sum(row["bars"] for row in r["by_crt_state"]) == f["bars"]
    assert sum(row["trades"] for row in r["by_crt_state"]) == f["booked_trades"]
    assert f["directional_signals"] == (f["overlap_suppressed"] + f["invalid_geometry"]
                                        + f["account_rejected"] + f["booked_trades"] + f["no_future_bar"])
    assert r["economic_claims_allowed"] is False and r["validation"] == "EXPLORATORY_NOT_HOLDOUT"

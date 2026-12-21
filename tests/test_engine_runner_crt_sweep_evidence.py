"""engine_runner.crt_sweep_evidence (2026-12-21): where the fusion "crt" engine takes its sweep evidence.

execution_bar (legacy, the default when the key is absent) scores the execution bar's own sweep
columns; crt_setup scores the sweep the CRT state machine confirmed, passed in context["crt_setup"].
"""
import json
from pathlib import Path

import pytest

from core.engine_runner import (
    CRT_SWEEP_EVIDENCE_CRT_SETUP,
    CRT_SWEEP_EVIDENCE_EXECUTION_BAR,
    ENGINE_RUNNER_DEFAULTS,
    EngineRunner,
    crt_score_features,
)
from engines.crt_engine import compute as crt_compute

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = (0.35, 0.25, 0.2, 0.2)
# Execution bar of the synthetic "plain confirmation" case: no swing-level sweep on the bar itself.
BAR = {"body_ratio": 0.653, "disp_strength": 0.495, "atr_relative": 0.00046, "retest_depth": 0.0,
       "candles_since_sweep": 19, "sweep_detected": 0, "double_sweep": 0}
SETUP = {"crt_setup": {"sweep_detected": True, "double_sweep": False, "candles_since_sweep": 19}}


def _score(features):
    return crt_compute("t", features, {"score_component_weights": WEIGHTS})["score"]


def test_execution_bar_mode_is_unchanged():
    feats, source = crt_score_features(BAR, SETUP, CRT_SWEEP_EVIDENCE_EXECUTION_BAR)
    assert feats is BAR and source == CRT_SWEEP_EVIDENCE_EXECUTION_BAR


def test_crt_setup_mode_credits_the_confirmed_sweep():
    feats, source = crt_score_features(BAR, SETUP, CRT_SWEEP_EVIDENCE_CRT_SETUP)
    assert source == CRT_SWEEP_EVIDENCE_CRT_SETUP
    assert (feats["sweep_detected"], feats["double_sweep"], feats["candles_since_sweep"]) == (1, 0, 19)
    assert {k: v for k, v in feats.items() if k not in ("sweep_detected", "double_sweep", "candles_since_sweep")} == \
        {k: v for k, v in BAR.items() if k not in ("sweep_detected", "double_sweep", "candles_since_sweep")}
    assert BAR["sweep_detected"] == 0                       # input not mutated
    assert _score(feats) == pytest.approx(_score(BAR) + 0.35 * 0.7, abs=1e-3)


def test_crt_setup_mode_without_setup_is_labelled_not_silent():
    for ctx in (None, {}, {"crt_setup": {"sweep_detected": False, "candles_since_sweep": 3}}):
        feats, source = crt_score_features(BAR, ctx, CRT_SWEEP_EVIDENCE_CRT_SETUP)
        assert feats is BAR and source == "execution_bar_no_crt_setup"


def test_double_sweep_is_carried():
    feats, _ = crt_score_features(BAR, {"crt_setup": {"sweep_detected": True, "double_sweep": True,
                                                       "candles_since_sweep": 2}}, CRT_SWEEP_EVIDENCE_CRT_SETUP)
    assert feats["double_sweep"] == 1


def test_unknown_mode_fails_at_construction():
    with pytest.raises(ValueError, match="crt_sweep_evidence"):
        EngineRunner({**ENGINE_RUNNER_DEFAULTS, "ultron_gate_enabled": False, "signal_belief": {},
                      "cognitive_layer": {}, "crt_sweep_evidence": "bogus"})


def test_setupfix_candidate_config_changes_only_sweep_evidence_and_active_is_untouched():
    cand = json.loads((ROOT / "configs/production/v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_setupfix_2026_12.json")
                      .read_text(encoding="utf-8"))
    assert cand["engine_runner"]["crt_sweep_evidence"] == CRT_SWEEP_EVIDENCE_CRT_SETUP
    base = json.loads((ROOT / "configs/production/v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11.json")
                      .read_text(encoding="utf-8"))
    assert cand["crt_engine"] == base["crt_engine"]          # expiry change dropped: crt_engine identical
    active = (ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    assert active != cand["version"]

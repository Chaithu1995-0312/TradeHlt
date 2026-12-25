"""Round-one research quarantine preserves the frozen engine input boundary."""
import hashlib
from pathlib import Path

import pytest

from features.registry import load_ontology
from research.study.input_selection import candidate_inputs, _column_for, input_unavailable_reason, InputSelectionError
from research.study.lifecycle_profiles import round1_context, round1_policy_packet, freeze_round1_engine_contract

DIRECT = ("FM-025", "FM-077", "FM-099", "FM-254", "FM-079", "FM-080", "FM-256", "FM-257", "FM-325")
# Round one is sealed to the version it was accepted on, not to whatever is active.
ROUND1_VERSION = "v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11"
CFG = {"normalization_basis":"atr_absolute", "sweep_semantics":"e01_lifecycle"}


@pytest.mark.parametrize("fid", DIRECT)
@pytest.mark.parametrize("tf", ["M15", "H1", "H4", "D1", "W1"])
def test_all_nine_context_inputs_excluded_at_every_timeframe(fid, tf):
    ont = load_ontology()
    c = next(c for c in candidate_inputs(ont)[0] if c.fm_id == fid)
    spec = ont[c.section][c.name]
    key = (spec.get("lineage") or {}).get("vector_key")
    columns = [c.name]+([key] if isinstance(key,str) else [])
    assert _column_for(c, ont, columns, cfg=CFG, timeframe=tf, input_profile="lifecycle_round1") is None
    assert input_unavailable_reason(fid, tf, input_profile="lifecycle_round1", ontology=ont) == "ROUND1_QUARANTINE"


def test_derived_proximity_cannot_reintroduce_quarantined_distance():
    assert input_unavailable_reason("FM-026", "M15", input_profile="lifecycle_round1") == "ROUND1_QUARANTINE_DEPENDENCY"
    context = {"FM-025":1., "liquidity_distance":1., "liquidity_proximity_score":.5,
               "FM-026":.5, "body_ratio":.7, "FM-315":.8}
    original = dict(context)
    assert round1_context(context) == {"body_ratio":.7, "FM-315":.8}
    assert context == original  # engine/supplied mapping is never edited in place


def test_normal_fm_study_profile_is_not_silently_changed():
    assert input_unavailable_reason("FM-025", "M15") is None
    assert input_unavailable_reason("FM-079", "M15") is None
    with pytest.raises(InputSelectionError):
        input_unavailable_reason("FM-025", "M15", input_profile="unknown")


def test_recorded_engine_model_inputs_are_preserved():
    packet = round1_policy_packet(ROUND1_VERSION)
    root = Path(__file__).resolve().parents[2]
    registry = root/packet["engine_registry_path"]
    before = hashlib.sha256(registry.read_bytes()).hexdigest()
    assert packet["quarantine_scope"] == "research_context_and_map_b_only"
    assert packet["engine_inputs"] == "preserve_frozen_trained_inputs"
    assert "liquidity_distance" in packet["frozen_engine_feature_order"]
    assert "liquidity_distance" in packet["quarantined_context_names_retained_by_engine"]
    assert before == packet["engine_registry_sha256"]
    assert hashlib.sha256(registry.read_bytes()).hexdigest() == before
    cohort = {"corpus_sha256":"synthetic", "window":"2025-01-06..2025-01-07", "timeframe":"M15",
              "direction":"long", "horizon":96, "horizon_clock":"observed_bars"}
    c = freeze_round1_engine_contract(cohort=cohort, version=ROUND1_VERSION)
    assert c["basis"]["research_input_policy"] == packet
    assert c["basis"]["entry_price"] == "approval_bar_close"


def test_map_b_projection_cannot_expose_raw_engine_columns(monkeypatch):
    from types import SimpleNamespace
    from datetime import datetime
    import pandas as pd
    import features.feature_pipeline as pipeline
    import features.scale_free as scale
    import research.study.timeframe_stack as stack
    from research.study.lifecycle_profiles import round1_feature_frame

    ont = load_ontology()
    cs, _ = candidate_inputs(ont)
    data = {c.name:[1.] for c in cs}
    for c in cs:
        key = (ont[c.section][c.name].get("lineage") or {}).get("vector_key")
        if isinstance(key,str):
            data[key] = [1.]
    data["timestamp"] = [datetime(2025,1,6)]
    raw = pd.DataFrame(data)
    monkeypatch.setattr(pipeline,"FeaturePipeline",lambda *a,**kw:SimpleNamespace(run=lambda:(raw.copy(),None)))
    monkeypatch.setattr(scale,"scale_free_frame",lambda df,**kw:pd.DataFrame(index=df.index))
    monkeypatch.setattr(stack,"feature_cfg",lambda tf:{**CFG,"swing_window":1})
    bar = SimpleNamespace(timestamp=raw.timestamp[0],open=1.,high=2.,low=.5,close=1.,volume=1.)
    frame, measured, status = round1_feature_frame("M15",[bar],[bar],None,spread_frame=None,
                                                  point=.01,ontology=ont,candidates=cs)
    assert status == "OK" and not set(DIRECT).intersection(measured)
    assert "FM-026" not in measured
    assert "liquidity_distance" not in frame and "liquidity_proximity_score" not in frame
    assert "liquidity_distance" in raw  # the original engine frame is preserved
    assert frame.attrs["research_input_profile"] == "lifecycle_round1"

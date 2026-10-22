"""CPU handoff safety: activation clock, original feed coordinates and unknown net."""
from copy import deepcopy

import pandas as pd
import pytest

from research.oracle.lifecycle_alignment import (
    WalkSettings, all_bar_control, load_recorded, validate_feed, walk_opened,
)

SETTINGS = WalkSettings(2, 0.5, 0.5, "production", "ledger_blend", "mark_to_close")


def fixture(side="long"):
    raw = pd.DataFrame([
        ("2026-01-01T00:00:00Z", 100, 101, 99, 100, 10),
        ("2026-01-01T04:00:00Z", 100, 102.5, 99, 102, 10),
        ("2026-01-01T08:00:00Z", 102, 102.2, 100.5, 101.2, 10),
    ], columns=["timestamp", "open", "high", "low", "close", "volume"])
    if side == "short":
        original = raw.copy()
        raw["high"], raw["low"] = 200-original.low, 200-original.high
        raw["open"], raw["close"] = 200-original.open, 200-original.close
    trace = [dict(timestamp=r.timestamp, **{
        "construction.engine_bar_index": i-77,
        "bar_index": i, "engine.live_context": {"live_atr": 2.0},
    }) for i, r in enumerate(raw.itertuples())]
    event = dict(event="TRADE_OPENED", timestamp=raw.timestamp[0],
                 candle_index=-77, price=100, direction=side,
                 metadata=dict(id="trade-fixture", sl=98 if side=="long" else 102,
                               tp1=102 if side=="long" else 98,
                               tp2=104 if side=="long" else 96,
                               retest_index=-80))
    return raw, trace, event


@pytest.mark.parametrize("side", ["long", "short"])
def test_actual_activation_maps_offset_engine_index_and_mirrored_runner(side):
    raw, trace, event = fixture(side)
    row, = walk_opened([event], trace, raw, SETTINGS)
    assert row["engine_entry_index"] == -77
    assert row["corpus_entry_index"] == 0
    assert row["outcome"]["outcome"] == "TP1_BE_STOP"
    assert row["outcome"]["rr_gross"] == pytest.approx(0.75)
    assert row["outcome"]["exit_price"] == pytest.approx(101.5 if side=="long" else 98.5)
    assert row["y_R_net"] is None and row["cost_r"] is None
    assert row["engine_parity"] == "NOT_ASSERTED"


def test_recorded_entry_price_is_preserved_even_if_activation_close_differs():
    raw, trace, event = fixture()
    raw.loc[0, "close"] = 100.5
    assert walk_opened([event], trace, raw, SETTINGS)[0]["entry"] == 100


@pytest.mark.parametrize("change", [
    {"candle_index": 0}, {"direction": "unknown"}, {"price": float("nan")},
    {"price": None}, {"price": True}, {"timestamp": "2025-12-31T20:00:00Z"},
    {"metadata": {"id": "t", "sl": 101, "tp1": 102, "tp2": 104}},
    {"metadata": {"id": "t", "sl": 98, "tp1": 104, "tp2": 102}},
    {"metadata": {"id": "", "sl": 98, "tp1": 102, "tp2": 104}},
])
def test_malformed_opened_evidence_fails_closed(change):
    raw, trace, event = fixture()
    event.update(change)
    with pytest.raises(ValueError):
        walk_opened([event], trace, raw, SETTINGS)


def test_duplicate_activations_or_trace_are_rejected():
    raw, trace, event = fixture()
    with pytest.raises(ValueError, match="duplicate opened"):
        walk_opened([event, event], trace, raw, SETTINGS)
    with pytest.raises(ValueError, match="duplicate construction"):
        walk_opened([event], trace+[trace[0]], raw, SETTINGS)


def test_rejected_setup_is_never_promoted_and_full_horizon_required():
    raw, trace, event = fixture()
    rejected = deepcopy(event)
    rejected["event"] = "TRADE_BUILD_REJECTED"
    rejected["metadata"] = {"reason": "inverted_sl_long"}
    assert walk_opened([rejected], trace, raw, SETTINGS) == []
    row, = walk_opened([event], trace, raw.iloc[:2], SETTINGS)
    assert row["status"] == "INSUFFICIENT_FORWARD_WINDOW"
    assert row["outcome"] is None


@pytest.mark.parametrize("mutation", ["duplicate", "invalid_ohlc", "nan"])
def test_feed_admission(mutation):
    raw, _, _ = fixture()
    if mutation == "duplicate":
        raw.loc[1, "timestamp"] = raw.loc[0, "timestamp"]
    elif mutation == "invalid_ohlc":
        raw.loc[0, "high"] = 99
    else:
        raw.loc[0, "close"] = float("nan")
    with pytest.raises(ValueError):
        validate_feed(raw)


def control_contract():
    return dict(control=dict(geometry="disp_bar", sl_atr_buffer=0.2,
                             fixed_sl_atr_mult=1, tp1_r=1, tp2_r=2),
                window=dict(start="2026-01-01T00:00:00Z",
                            end_exclusive="2026-01-01T12:00:00Z", evaluation_bars=3))


def test_all_bar_uses_recorded_absolute_atr_one_geometry_and_full_future():
    raw, trace, _ = fixture()
    labels, stats = all_bar_control(raw, trace, control_contract(), SETTINGS)
    assert len(labels) == 2
    assert set(labels.direction) == {"long", "short"}
    assert set(labels.sl_geom) == {"disp_bar"}
    assert set(labels.tie_break) == {"production"}
    assert labels.cost_r.isna().all() and labels.y_R_net.isna().all()
    assert set(labels["_pos"]) == {0}
    assert stats["rejects"]["insufficient_forward_window"] == 2
    for row in trace:
        row["engine.live_context"]["live_atr"] = None
    with pytest.raises(ValueError, match="ATR unavailable"):
        all_bar_control(raw, trace, control_contract(), SETTINGS)


@pytest.mark.parametrize("kwargs", [
    {"horizon": 0}, {"horizon": True}, {"partial_fraction": 2},
    {"tie_break": "optimistic"}, {"runner_stop_pricing": "engine_pnl"},
])
def test_first_contract_rejects_undeclared_semantics(kwargs):
    from dataclasses import asdict
    values = asdict(SETTINGS)
    values.update(kwargs)
    with pytest.raises(ValueError):
        WalkSettings(**values)


def test_recorded_study_fails_closed_before_reading_unrelated_feed(tmp_path):
    import json
    (tmp_path/"result.json").write_text(json.dumps({"status": "INCOMPLETE"}))
    with pytest.raises(ValueError, match="completed typed H4"):
        load_recorded(tmp_path)


def test_report_has_nonempty_selected_arm_for_accepted_fixture(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import json
    from research.oracle import lifecycle_alignment as module

    raw, trace, event = fixture()
    contract = control_contract()
    contract.update(basis="GROSS_ONLY_UNMEASURED_COSTS", economic_claims_allowed=False,
                    corpus_sha256="fixture-sha",
                    walk=dict(horizon=2, partial_fraction=0.5, trail_fraction=0.5,
                              tie_break="production", runner_stop_pricing="ledger_blend",
                              timeout_pricing="mark_to_close"))
    contract_path = tmp_path/"contract.json"
    contract_path.write_text(json.dumps(contract), encoding="utf-8")
    study = tmp_path/"study"
    study.mkdir()
    result = dict(corpus_sha256="fixture-sha", start=contract["window"]["start"],
                  end_exclusive=contract["window"]["end_exclusive"])
    (study/"result.json").write_text(json.dumps(result), encoding="utf-8")
    runs = {role: dict(events=[event], trace=trace, run_id=role, manifest_sha256="test")
            for role in ("source", "replay")}
    monkeypatch.setattr(module, "load_recorded", lambda path: (
        result, {"setup": {"entry_semantics": "fixture"}},
        SimpleNamespace(path="synthetic_fixture", sha256="fixture-sha"), raw, runs))
    out = tmp_path/"output"
    report = module.run_study(study, contract_path, out)
    assert report["cohorts"]["replay_actual_geometry"]["rows"] == 1
    assert report["cohorts"]["all_bar_reference"]["rows"] == 2
    assert report["cohorts"]["selected_same_reference"]["rows"] == 1
    assert report["costs"] is None and report["net_results"] is None
    assert not report["economic_claims_allowed"]
    selected = pd.read_csv(out/"selected_reference.csv")
    assert selected.direction.tolist() == ["long"]
    assert selected.y_R_net.isna().all()
    assert (out/"report.html").exists()
    with pytest.raises(FileExistsError):
        module.run_study(study, contract_path, out)

def test_resting_order_placement_is_not_mistaken_for_an_execution():
    raw, trace, event = fixture()
    event["metadata"]["entry_semantics"] = "resting_order"
    with pytest.raises(ValueError, match="unconfirmed-exit bridge"):
        walk_opened([event], trace, raw, SETTINGS)


def test_missing_candle_timestamp_fails_closed():
    raw, _, _ = fixture()
    raw.loc[0, "timestamp"] = None
    with pytest.raises(ValueError, match="chronological"):
        validate_feed(raw)


def test_confirmation_close_adapter_preserves_price_and_rejects_a_stale_quote():
    raw, trace, event = fixture()
    event["metadata"]["entry_semantics"] = "approval_bar_close"
    assert walk_opened([event], trace, raw, SETTINGS)[0]["entry"] == raw.close.iloc[0]
    raw.loc[0,"close"] = 100.5
    with pytest.raises(ValueError, match="activation close"):
        walk_opened([event], trace, raw, SETTINGS)

def test_canonical_event_bridge_requires_locked_controls_and_recorded_atr():
    from config_layer.crt_setup_handover import execution_snapshot
    from tests.research.test_crt_exit_walk import engine
    raw,trace,event=fixture()
    host=engine()
    event["metadata"]["entry_semantics"]="approval_bar_close"
    locked={**execution_snapshot(host),"displacement":{"open":99.0}}
    founding=dict(event="BEGIN_SOFT_CONF",metadata={"construction_handover":{"payload":{"locked":locked}}})
    row,=walk_opened([founding,event],trace,raw,SETTINGS,crt_engine=host,
                     partial_tp_enabled=True,end_of_feed=True)
    assert row["status"]=="CLOSED"
    assert row["outcome"]["outcome"]["outcome"]=="TP1_BE_STOP"
    with pytest.raises(ValueError,match="locked founding"):
        walk_opened([event],trace,raw,SETTINGS,crt_engine=host,partial_tp_enabled=True)
    bad=deepcopy(founding)
    bad["metadata"]["construction_handover"]["payload"]["locked"]["selectors"]["entry_semantics"]="approval_bar_legacy"
    with pytest.raises(ValueError,match="controls"):
        walk_opened([bad,event],trace,raw,SETTINGS,crt_engine=host,partial_tp_enabled=True)
    trace[0]["engine.live_context"]={}
    with pytest.raises(ValueError,match="entry ATR"):
        walk_opened([founding,event],trace,raw,SETTINGS,crt_engine=host,partial_tp_enabled=True)

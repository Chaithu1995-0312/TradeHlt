"""Synthetic regressions for source-confirmed research audit failures."""
from datetime import datetime, timedelta

import pytest

from features.feature_schema import CANONICAL_FEATURES
from research.clean_labels.builder import LEGACY_FEATURE_NAMES, _feature_vector
from research.measurement.trade_lifecycle_engine import measure
from research.probes.excursion import excursion
from research.probes.phase1_replay import _tb_to_long_short


@pytest.mark.parametrize("minutes, gap", [(15, False), (30, False), (45, True)])
def test_excursion_retains_original_gap_policy(minutes, gap):
    start = datetime(2026, 1, 1)
    corpus = [
        {"index": i, "ts": start + timedelta(minutes=i * minutes),
         "open": 100.0, "high": 102.0, "low": 99.0, "close": 101.0}
        for i in range(3)
    ]
    result = excursion(corpus, 0, atr=1.0, horizon=2)
    assert result == {"up": 2.0, "down": 1.0, "spans_gap": gap}


@pytest.mark.parametrize("value, expected", [(1, "LONG"), (-1, "SHORT"), (0, None), (float("nan"), None)])
def test_replay_numeric_trend_bias(value, expected):
    assert _tb_to_long_short(value) == expected


def test_clean_labels_project_current_schema_to_frozen_legacy_order():
    features = {name: float(i) for i, name in enumerate(CANONICAL_FEATURES)}
    assert _feature_vector(features) == [features[name] for name in LEGACY_FEATURE_NAMES]
    assert len(LEGACY_FEATURE_NAMES) == 38


@pytest.mark.parametrize("side, sl, tp, late_high, late_low", [
    ("long", 99.0, 102.0, 103.0, 100.0),
    ("short", 101.0, 98.0, 100.0, 97.0),
])
def test_lifecycle_ignores_target_after_declared_horizon(side, sl, tp, late_high, late_low):
    bars = [{"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}
            for _ in range(40)]
    bars.append({"open": 100.0, "high": late_high, "low": late_low, "close": tp})
    result = measure(entry=100.0, sl=sl, tp=tp, side=side, forward_bars=bars, max_forward=40)
    assert result.Y_joint == "BOTH_TIMEOUT"
    assert result.duration_scanner == result.duration_oracle == 40


def test_lifecycle_requires_positive_horizon():
    with pytest.raises(ValueError, match="max_forward"):
        measure(entry=100.0, sl=90.0, tp=120.0, side="long", forward_bars=[], max_forward=0)


def test_optional_evidence_columns_do_not_crash():
    from research.evidence.queries import exit_research
    from research.evidence.atlases import state_value_surface
    assert exit_research({"y_tp1": [1.0, 0.0] * 20})
    assert state_value_surface({"y_tp1": [1, 0] * 40,
                                "features.session": [1.0] * 80, "y_mfe_r": [1.5] * 80})


@pytest.mark.parametrize("module_name", ["train", "shadow"])
def test_spearman_uses_average_tied_ranks(module_name):
    import importlib
    import numpy as np
    from scipy.stats import spearmanr
    module = importlib.import_module(f"research.envelope_offline.{module_name}")
    assert module._spearman(np.ones(40), np.ones(40)) is None
    x = np.tile([1.0, 1.0, 2.0, 3.0], 10)
    y = np.tile([3.0, 2.0, 2.0, 1.0], 10)
    assert module._spearman(x, y) == pytest.approx(spearmanr(x, y).statistic)


def test_projected_window_excludes_last_child_after_end():
    import pandas as pd
    from research.timeframe_build import window_membership
    frame = pd.DataFrame({"timestamp": pd.to_datetime(["2026-01-05 22:00", "2026-01-06 22:00"]),
                          "first_bar": pd.to_datetime(["2026-01-05 22:00", "2026-01-06 22:00"]),
                          "last_bar": pd.to_datetime(["2026-01-06 21:45", "2026-01-07 21:45"])})
    assert window_membership(frame, pd.Timestamp("2026-01-05"),
                             pd.Timestamp("2026-01-06 23:00")).tolist() == [True, False]


def test_purge_removes_training_labels_on_both_sides_of_test():
    import pandas as pd
    from research.study.input_selection import _purge
    train = pd.DataFrame({"entry_ts": ["2026-01-01", "2026-02-01", "2026-02-07"],
                          "walk_end_ts": ["2026-01-03", "2026-02-02", "2026-02-08"]})
    test = pd.DataFrame({"walk_end_ts": ["2026-02-05"]})
    kept, dropped = _purge(train, "2026-01-02..2026-01-31", test=test)
    assert dropped == 2
    assert kept.index.tolist() == [2]


def test_depth_zscore_is_unchanged_by_later_same_day_low():
    import pandas as pd
    from research.secondlow_v1.depth_metrics import compute_rolling_min_zscore
    index = pd.date_range("2026-01-01", periods=120, freq="12h")
    frame = pd.DataFrame({"low": [100.0 + i // 2 for i in range(120)]}, index=index)
    altered = frame.copy()
    altered.iloc[-1, 0] = -1000.0
    assert compute_rolling_min_zscore(frame).iloc[-2] == compute_rolling_min_zscore(altered).iloc[-2]


@pytest.mark.parametrize("entry, stop, target, expected", [
    (2010, 1995, 2000, None), (1990, 2005, 2000, None),
    (100, 99, 102, 2.0), (100, 101, 98, 2.0),
])
def test_structural_reward_rejects_wrong_side(entry, stop, target, expected):
    from research.sujan_crt.geometry import reward_to_risk
    assert reward_to_risk(entry, stop, target) == expected


def test_barrier_summary_uses_each_rows_target():
    import pandas as pd
    from research.candidate_comparison.barrier import WIN, LOSS, AMBIGUOUS
    from research.candidate_comparison.run import summarise
    frame = pd.DataFrame({"population": ["structural"] * 3, "direction": ["long"] * 3,
                          "barrier_outcome": [WIN, LOSS, AMBIGUOUS], "target_r": [3.0, 4.0, 5.0]})
    result = summarise(frame)["structural|long"]["barrier"]
    assert result["definite_expectancy_r"] == 1.0
    assert result["lower_bound_r"] == pytest.approx(1.0 / 3)
    assert result["upper_bound_r"] == pytest.approx(7.0 / 3)


def test_walk_cache_identity_pins_actual_risk_array():
    import numpy as np
    from types import SimpleNamespace
    from research.measurement.walk_ledger import RiskSource, PopulationSpec, stamp_fields
    corpus = SimpleNamespace(identity="test", sha256="same", instrument="TEST", timeframe="M15",
                             n_rows=2, frame=lambda: None)
    risk = np.array([float("nan"), 1.0])
    source = RiskSource("test", {}, lambda corpus, raw: risk)
    before = stamp_fields(corpus, PopulationSpec(), source)
    risk[0] = 2.0
    assert stamp_fields(corpus, PopulationSpec(), source) != before


def test_import_scan_handles_from_aliases_and_exact_modules():
    from research.measurement.mt00 import _runtime_imports
    imports = _runtime_imports("from research.mother_range import driver as d\n"
                               "import research.mother_range.driver_utils\n"
                               "from . import helper\n", "src/research/example/driver.py")
    assert "research.mother_range.driver" in imports
    assert "research.example.helper" in imports
    assert "research.mother_range.driver" not in _runtime_imports(
        "import research.mother_range.driver_utils", "src/research/example/driver.py")


@pytest.mark.parametrize("values", [[2.0], [2.0, 2.0, 2.0], [-1.0]])
def test_degenerate_arms_do_not_claim_significance(values):
    from research.visual_crt.measure import _stats
    assert _stats(values)["excludes_zero"] is False


def test_parent_and_join_timestamps_normalize_offsets():
    from research.sujan_manipulation.parent import _parse_ts
    from research.cross_family_join import _as_dt
    expected = datetime(2026, 1, 1, 4, 30)
    assert _parse_ts("2026-01-01T10:00:00+05:30") == expected
    assert _as_dt("2026-01-01T10:00:00+05:30") == _as_dt("2026-01-01 04:30:00")


@pytest.mark.parametrize("direction, stop, close", [("long", 99.0, 98.0), ("short", 101.0, 102.0)])
def test_stop_threat_includes_closes_beyond_stop(direction, stop, close):
    from types import SimpleNamespace as NS
    from research.episodes.events import _detect_sl_threat
    entry = NS(direction=direction, sl_price=stop, risk_distance=1.0)
    steps = [NS(obs=NS(close=close, t=1))]
    events = _detect_sl_threat(entry, steps, [NS()], {"sl_threat_r": 0.25})
    assert len(events) == 1
    assert events[0][2]["distance_to_sl_r"] == -1.0


def test_spine_entry_cache_isolated_by_resolved_csv(monkeypatch):
    from research.adapters.spine_signal_source import ProductionSpineSource
    source = ProductionSpineSource.__new__(ProductionSpineSource)
    source._cache = {}
    paths = ["first.csv"]
    monkeypatch.setattr(source, "_resolve_version", lambda: "version")
    monkeypatch.setattr(source, "_override_tag", lambda: "")
    monkeypatch.setattr(source, "_resolve_csv", lambda instrument: paths[0])
    monkeypatch.setattr(source, "_compute_entries", lambda instrument, version: {"path": paths[0]})
    assert source.entries("TEST")["path"] == "first.csv"
    paths[0] = "second.csv"
    assert source.entries("TEST")["path"] == "second.csv"


def test_inclusive_window_does_not_add_extra_day():
    from datetime import date
    from research.study.sources import StudySourceError, check_window
    cfg = {"max_window_months": 3}
    check_window(date(2024, 1, 1), date(2024, 3, 31), cfg=cfg)
    with pytest.raises(StudySourceError):
        check_window(date(2024, 1, 1), date(2024, 4, 1), cfg=cfg)


def test_crt_seed_is_canonical_and_immediately_precedes_scored_window(monkeypatch):
    import pandas as pd
    from types import SimpleNamespace as NS
    from pathlib import Path
    import config_layer.production_config as pc
    import research.model_runners.substrate as substrate
    from research.model_runners.adapters import crt_state_machine as csm
    frame = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=20, freq="15min"),
                          "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 1.0})
    captured = []
    engine = NS(initialise_range=lambda bars, **kw: captured.extend(bars),
                process_candle=lambda *a, **kw: {"action": "NONE", "state": "RANGE"})
    monkeypatch.setattr(csm.CRTEngine, "from_production", lambda *a: engine)
    monkeypatch.setattr(pc, "load_prod_config_from_registry", lambda *a: {})
    monkeypatch.setattr(pc, "get_active_version", lambda: "test")
    monkeypatch.setattr(substrate, "load_ohlcv_csv", lambda path: (frame, "hash"))
    adapter = csm.CrtStateMachineAdapter(contract=None, prod_config={"crt_engine": {}, "params": {},
        "model_runners": {"crt_state_machine": {"seed_bars": 2}}}, instrument="TEST",
        ohlcv_csv=Path("not-read-directly.csv"), emit="all")
    assert captured == []
    adapter.score_bar(substrate.BarContext(0, frame.timestamp.iloc[15].isoformat(),
        {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 1.0}, {}))
    assert [b.timestamp for b in captured] == frame.timestamp.iloc[13:15].tolist()


def test_parquet_check_joins_corpus_positions_across_broker_clock(monkeypatch, tmp_path):
    from types import SimpleNamespace as NS
    from research.sujan_manipulation import parquet_check as pc
    path = tmp_path / "labels.jsonl"
    path.touch()
    monkeypatch.setattr(pc, "parquet_available", lambda: True)
    monkeypatch.setattr(pc, "projection_status", lambda path: "FRESH")
    monkeypatch.setattr(pc, "iter_records", lambda *a, **kw: iter([
        {"decision_ts": "2026-01-01 03:00:00", "entry_index": 0, "side": "long",
         "features": {"candle_range": 2.0, "body_size": 0.5}}]))
    bars = [NS(timestamp=datetime(2026, 1, 1), index=0, open=100.0, high=101.0, low=99.0, close=100.5)]
    result = pc.cross_check(bars, source=path)
    assert result.status == "AGREES"
    assert result.compared == 1


def test_envelope_missing_metadata_does_not_shift_arrays(tmp_path):
    import json
    from research.envelope_offline.train import HEADS, load_l2_matrix
    path = tmp_path / "labels.jsonl"
    rows = [{"feature_vector": [float(i)] * 38, **{h: float(i) for h in HEADS},
             "entry_index": i, "side": "long"} for i in range(501)]
    del rows[3]["side"]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    x, targets, positions, sides, _ = load_l2_matrix(path)
    assert len(x) == len(positions) == len(sides) == 500
    assert x[:, 0].tolist() == positions.tolist()
    assert all(y.tolist() == positions.tolist() for y in targets.values())


def test_context_split_uses_sealed_source_clock(monkeypatch, tmp_path):
    import csv
    import pandas as pd
    from types import SimpleNamespace as NS
    from research.evidence import context_attribution as ca
    path = tmp_path / "labels.csv"
    record = {"sl_geom": ca.PRIMARY_SL_GEOM, "tie_break": ca.PRIMARY_TIE_BREAK,
              "_pos": 0, "y_R_net": 1.0, "y_R_gross": 1.1, "direction": "long",
              "timestamp": "2025-12-24 17:15:00"}
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(record))
        writer.writeheader()
        writer.writerow(record)
    monkeypatch.setattr(ca, "contract_corpus", lambda: NS(frame=lambda: pd.DataFrame(
        {"source_timestamp": ["2025-12-24 19:15:00"]})))
    rows = ca.unit_rows(path, {0: {"crt_state_after": "RANGE"}})
    assert rows[0]["ts"] == ca.HOLDOUT_START
    assert rows[0]["decision_ts"] == record["timestamp"]


def test_controls_keep_same_short_future_as_arm():
    from types import SimpleNamespace as NS
    from research.visual_crt.controls import _resolve
    bars = [NS(index=i, timestamp=datetime(2026, 1, 1) + timedelta(minutes=15 * i),
               open=100.0, high=100.1, low=99.9, close=100.0) for i in range(2)]
    model = NS(cost_r=lambda *a, **kw: 0.0)
    result = _resolve(bars, instrument="TEST", entry_index=0, direction="long", entry=100.0,
                      atr_abs=1.0, sl_atr_mult=1.0, tp_atr_mult=2.0, cost_model=model, adverse_fill=None)
    assert result is not None
    assert result[3] == 1


def test_cli_frequency_uses_declared_window(monkeypatch, tmp_path):
    import json
    from types import SimpleNamespace as NS
    from research import cli, goal_alignment
    cfg = NS(window={"start": "2026-01-01", "end": "2026-04-01"})
    edge = NS(n=30, win_rate=0.5, profit_factor=1.0, expectancy_rr=0.1)
    result = NS(pooled=edge, per_instrument={"TEST": edge}, config_sha256="a", hypothesis_sha256="b")
    monkeypatch.setattr(cli.ResearchConfig, "from_file", lambda path: cfg)
    monkeypatch.setattr(cli, "_build_csv_map", lambda cfg: {"TEST": "unused.csv"})
    monkeypatch.setattr(cli, "_which_hypotheses", lambda *a: ["test"])
    monkeypatch.setattr(cli, "_git_commit", lambda: "test")
    monkeypatch.setattr(cli, "edge_report_json", lambda result: "{}")
    monkeypatch.setattr(cli, "HypothesisRunner", lambda cfg: NS(run=lambda *a: result, corpus_provenance={}))
    monkeypatch.setattr(goal_alignment, "corpus_span_months", lambda path: pytest.fail("full corpus denominator used"))
    monkeypatch.setattr(goal_alignment, "goal_report_for_edge", lambda edge, months: {"months": months})
    assert cli.cmd_run(NS(config="test.json", hypothesis="test", controls=False, out=tmp_path)) == 0
    document = json.loads(next(tmp_path.rglob("goal_report.json")).read_text(encoding="utf-8"))
    assert document["per_instrument"]["TEST"]["months"] == pytest.approx(90 / 30.437)


def test_passive_reconstruction_reuses_projected_closes(monkeypatch):
    import pandas as pd
    from types import SimpleNamespace as NS
    import data_ingestion.corpus_store as store
    import src.control_plane.research_execution as execution
    import features.formula_registry as formulas
    from research.passive_benchmark import from_report
    native = pd.DataFrame({"timestamp": pd.to_datetime(["2026-01-01", "2026-01-01 00:15"], format="mixed"),
                           "close": [100.0, 101.0]})
    projected = pd.DataFrame({"timestamp": pd.to_datetime(["2026-01-01", "2026-01-02"]),
                              "close": [105.0, 110.0]})
    monkeypatch.setattr(store, "load", lambda *a, **kw: NS(sha256="same", frame=lambda **kw: native))
    monkeypatch.setattr(execution, "project_source", lambda *a: projected)
    monkeypatch.setattr(formulas, "load_ontology", lambda: {"report_metrics": {"passive_account_reference":
        {"id": "FM-153", "impl": "passive_benchmark.calculate"}}})
    monkeypatch.setitem(formulas.FORMULA_REGISTRY, "passive_benchmark.calculate",
                        lambda **kw: {"closes": [r["close"] for r in kw["rows"]]})
    report = {"source": {"path": "data/test.csv", "timeframe": "M15", "sha256": "same"},
              "selection": {"instrument": "TEST"}, "evaluation": {"start_utc": "2026-01-01",
              "end_utc": "2026-01-02", "projection": {"rule": "D1"}, "source_rows": 2}}
    assert from_report(report, {})["closes"] == [105.0, 110.0]


@pytest.mark.parametrize("risk_distance, expected", [(5.0, 0.06), (0.0, None)])
def test_execution_hint_is_lots_and_includes_stop_cost(monkeypatch, risk_distance, expected):
    from types import SimpleNamespace as NS
    import research.model_runners.adapters.execution_plan as ep
    import core.position_sizing as sizing
    adapter = ep.ExecutionPlanAdapter.__new__(ep.ExecutionPlanAdapter)
    adapter._instrument = "XAUUSD"
    adapter._balance = 100000.0
    adapter._dual_cfg = {}
    adapter._risk_percent = 1.0
    adapter._account = NS(max_sl_inr=3000.0)
    adapter._usd_to_inr = 88.0
    adapter._sl_atr_buffer = 0.2
    adapter._tp_multipliers = lambda intent: (1.0, 2.0)
    spec = dict.fromkeys(sizing.INSTRUMENT_SPEC_KEYS, 1.0)
    spec.update(contract_size=100.0, lot_step=0.01, lot_min=0.01, lot_max=100.0)
    adapter._instrument_specs = {"XAUUSD": spec}
    adapter._decision = NS(score_bar=lambda bar: {"decision": "execute", "confidence": 1.0, "input_final_score": 1.0})
    adapter._planner = NS(plan=lambda *a: {"decision": "execute", "direction": 1,
                                          "entry_price": 100.0, "trade_intent": "BREAKOUT"})
    monkeypatch.setattr(ep, "detect_regime", lambda *a: "trend")
    monkeypatch.setattr(ep, "breakout_engine", lambda *a: {})
    monkeypatch.setattr(ep, "trap_engine", lambda *a: {})
    monkeypatch.setattr(ep, "_select_direction", lambda *a: {"selected": {"direction": 1}, "engine": "breakout", "reason": "test"})
    monkeypatch.setattr(ep, "compute_crt_levels", lambda **kw: {"sl": 95.0, "tp1": 105.0, "tp2": 110.0, "risk_dist": risk_distance})
    monkeypatch.setattr(sizing, "stop_round_trip_cost_per_unit", lambda *a, **kw: 0.5)
    feats = dict.fromkeys(ep._REQUIRED_FEATURES, 1.0)
    feats.update(close=100.0, high=101.0, low=99.0, atr_relative=0.01)
    result = adapter.score_bar(NS(features=feats))
    assert result["position_size_hint"] == expected
    assert result["position_size_hint_unit"] == "lots"
    assert 0.06 * 100 * 88 * 5.5 <= 3000.0

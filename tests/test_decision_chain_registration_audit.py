"""STORY-85.2: source-backed audit, bounded formula parity and counterexamples.

No trading code is patched. Tolerance is fixed before measurement at 1e-12 for
numeric quantities and zero disagreements for predicates/rejection reasons.
Real checks use only the authorized XAUUSD slice, never a backtest or GPU search.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import logging
from pathlib import Path
import re
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/research/decision_chain_registration_audit.md"
TOLERANCE = 1e-12


def block(label):
    match = re.search(r"```json " + re.escape(label) + r"\n(.*?)\n```", AUDIT.read_text(encoding="utf-8"), re.S)
    assert match, f"missing machine-readable {label} block"
    return json.loads(match.group(1))


def ontology():
    return yaml.safe_load((ROOT / "configs/formulas/market_ontology.yaml").read_text(encoding="utf-8"))


def test_all_fifteen_rows_are_audited_and_citations_resolve():
    data = block("audit")
    assert [r["row"] for r in data["rows"]] == list(range(1, 16))
    for row in data["rows"]:
        assert row["verdict"] in {"EQUAL", "UNVERIFIED", "NEEDS_ID", "DISTINCT"}
        assert row["scope"] and row["reason"] and row["sources"]
        for citation in row["sources"]:
            path, line = citation.rsplit(":", 1)
            source = ROOT / path
            assert source.is_file(), citation
            assert 0 < int(line) <= len(source.read_text(encoding="utf-8").splitlines()), citation
        if row["verdict"] == "EQUAL":
            assert row["candidate_ids"]
            assert row["tolerance"] == TOLERANCE
            assert row["max_abs_difference"] <= TOLERANCE
            assert row["synthetic_cases"] > 0 and row["real_cases"] > 0
            assert row["boolean_disagreements"] == 0
            assert row["source_proof"] in data["source_proofs"]


def test_equality_requires_all_eleven_behavior_fields_and_real_registration():
    from features.semantic_equivalence import BEHAVIOR_FIELDS
    data = block("audit")
    ids = {spec["id"] for section in ontology().values() if isinstance(section, dict)
           for spec in section.values() if isinstance(spec, dict) and "id" in spec}
    for row in data["rows"]:
        for ident in row.get("candidate_ids", []):
            assert ident in ids, f"invented id {ident}"
        if row["verdict"] != "EQUAL":
            continue
        proof = data["source_proofs"][row["source_proof"]]
        assert set(proof) == set(BEHAVIOR_FIELDS)
        for field, evidence in proof.items():
            assert all(evidence.get(k) for k in ("contract", "implementation", "evidence")), field


def test_audit_snapshot_refuses_source_drift():
    for path, digest in block("audit")["source_sha256"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, (
            f"STALE audit source: {path}; review changes before refreshing the snapshot")


def synthetic():
    from config_layer.crt_engine_v2 import Candle
    rows = [(100, 111, 99, 110), (110, 111, 99, 100), (100, 100, 100, 100),
            (100, 102, 98, 100), (100, 102, 99, 101), (1.1, 1.5, .5, .7)]
    return [Candle(timestamp=datetime(2024, 1, 1), open=o, high=h, low=l, close=c, index=i)
            for i, (o, h, l, c) in enumerate(rows)]


def compare_contracts(candles):
    """Reference equations below are test-only readings of the pinned declarations."""
    from config_layer.crt_engine_v2 import RangeDetector
    from config_layer.retest_geometry import evaluate_retest_geometry
    from features import candle_math as cm
    from features.derived_math import displacement_atr_ratio
    from features.fm_resolve import bind_phase2_crt_callables
    from features.registry.predicate_registry import evaluate_predicate
    from structure.predicates import directional_impulse, swept_high, swept_low

    ont = ontology()
    fm = bind_phase2_crt_callables()
    detector = RangeDetector(SimpleNamespace())
    detector.log = SimpleNamespace(info=lambda *args, **kwargs: None)
    totals = {key: {"cases": 0, "max_abs_difference": 0., "boolean_disagreements": 0}
              for key in ("range", "sweep", "displacement_primitives", "retest_geometry")}

    def numeric(group, a, b):
        diff = abs(float(a) - float(b))
        assert diff <= TOLERANCE, (group, a, b)
        totals[group]["cases"] += 1
        totals[group]["max_abs_difference"] = max(totals[group]["max_abs_difference"], diff)

    def boolean(group, a, b):
        totals[group]["cases"] += 1
        totals[group]["boolean_disagreements"] += bool(a) != bool(b)
        assert bool(a) == bool(b), (group, a, b)

    for i, bar in enumerate(candles):
        window = candles[max(0, i - 13):i + 1]
        formed = detector.detect_m15_structural_range(window, "audit-clock", "UNKNOWN")
        high, low = max(b.high for b in window), min(b.low for b in window)
        for a, b in ((formed.h_ref, high), (formed.l_ref, low), (formed.equilibrium, (high + low) / 2)):
            numeric("range", a, b)
        prior = candles[max(0, i - 1)]
        values = dict(high=bar.high, low=bar.low, close=bar.close,
                      h_ref=prior.high, l_ref=prior.low)
        declared = evaluate_predicate("SP-001", values, ontology=ont)["clauses"]
        boolean("sweep", swept_high(bar.high, bar.close, prior.high), declared["swept_high"])
        boolean("sweep", swept_low(bar.low, bar.close, prior.low), declared["swept_low"])
        for a, b in ((bar.body_size, cm.body_size(bar.open, bar.close)),
                     (bar.wick_size, cm.candle_range(bar.high, bar.low)),
                     (bar.body_ratio, cm.body_ratio(bar.open, bar.high, bar.low, bar.close)),
                     (fm["FM-028"](bar.wick_size, 2.), displacement_atr_ratio(bar.wick_size, 2.))):
            numeric("displacement_primitives", a, b)
        for is_long in (True, False):
            sweep_price = prior.low if is_long else prior.high
            declared = evaluate_predicate("SP-002", dict(open=bar.open, close=bar.close,
                                         sweep_price=sweep_price, is_long=is_long), ontology=ont)["hit"]
            boolean("displacement_primitives", directional_impulse(
                bar.open, bar.close, sweep_price, is_long=is_long), declared)
            params = dict(is_long=is_long, close=bar.close, h_ref=prior.high, l_ref=prior.low,
                          atr=2., displacement_range=prior.wick_size, displacement_atr=2.,
                          retest_depth_max=.15, retest_atr_depth_fraction=.3,
                          retest_min_depth_atr_fraction=.05, max_displacement_strength=3.)
            actual = evaluate_retest_geometry(**params)
            depth = bar.close - prior.low if is_long else prior.high - bar.close
            static = .15 * (prior.high - prior.low)
            ceiling = max(static, .3 * 2.)
            ratio = displacement_atr_ratio(prior.wick_size, 2.)
            for a, b in ((actual.depth_abs, depth), (actual.min_depth, .05 * 2.),
                         (actual.static_ceiling, static), (actual.atr_ceiling, .3 * 2.),
                         (actual.adaptive_ceiling, ceiling), (actual.displacement_atr_ratio, ratio)):
                numeric("retest_geometry", a, b)
            boolean("retest_geometry", actual.passed,
                    depth >= .05 * 2. and depth <= ceiling and ratio <= 3.)
    return totals


def test_synthetic_contract_parity():
    values = compare_contracts(synthetic())
    print("SYNTHETIC_PARITY", json.dumps(values, sort_keys=True))
    expected = block("audit")["measurements"]["synthetic"]
    assert values == expected


def test_retest_declared_edges_fallback_and_failure_precedence():
    from config_layer.retest_geometry import evaluate_retest_geometry
    args = dict(is_long=True, close=100.1, h_ref=102., l_ref=100., atr=2.,
                displacement_range=None, displacement_atr=0., retest_depth_max=.25,
                retest_atr_depth_fraction=.5, retest_min_depth_atr_fraction=.125,
                max_displacement_strength=3.)
    # Binary-exact floor/ceiling fixtures prevent rounding from disguising inclusivity.
    args['close'] = 100.25
    assert evaluate_retest_geometry(**args).passed
    args['close'] = 101.
    assert evaluate_retest_geometry(**args).passed
    args.update(close=99., displacement_range=100., displacement_atr=2.)
    assert evaluate_retest_geometry(**args).failure_reason == 'depth_below_min'
    args['close'] = 102.
    assert evaluate_retest_geometry(**args).failure_reason == 'depth_above_ceiling'
    args['close'] = 100.5
    assert evaluate_retest_geometry(**args).failure_reason == 'overextended_displacement'
    args.update(atr=0., displacement_atr=0., close=100.)
    value = evaluate_retest_geometry(**args)
    assert value.passed and value.min_depth == 0.
    assert value.adaptive_ceiling == value.static_ceiling == value.atr_ceiling == .5
    assert value.displacement_atr_ratio is None
    args.update(atr=-2., displacement_range=None, close=100.5)
    assert evaluate_retest_geometry(**args).passed


def test_range_rejects_absence_and_preserves_caller_clock():
    from config_layer.m15_structural_range import from_child_window
    with pytest.raises(ValueError, match='at least one'):
        from_child_window([], 'clock')
    bar = synthetic()[2]
    value = from_child_window([bar], 'caller-clock')
    assert value.h_ref == value.l_ref == value.equilibrium == 100.
    assert value.clock_id == 'caller-clock' and value.formed_at == bar.timestamp


@pytest.mark.measurement
def test_real_xauusd_contract_parity():
    from runtime.backtest_v2 import CandleLoader
    loader = CandleLoader(str(ROOT / "data/mt5/XAUUSD_M15.csv"), "XAUUSD")
    assert loader.corpus.sha256 == '4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56', (
        'Corpus changed: rerun and review the audit against an explicitly selected input')
    candles = [bar for i, bar in enumerate(loader.stream())
               if i >= 8624 and str(bar.timestamp) < "2024-12-01"]
    assert len(candles) == 4013
    values = compare_contracts(candles)
    print("REAL_PARITY", len(candles), loader.corpus.sha256, json.dumps(values, sort_keys=True))
    assert values == block("audit")["measurements"]["real"]


def test_reset_is_not_raw_fm096_and_exact_touch_is_strict():
    # C5.4 (2026-11-11, TRS-03): the reset retrace is measured on the sweep-wick -> displacement-close
    # move and the breach is strict (GP-02 beyond); FM-096 stays the body-based signed retrace.
    from config_layer.reset_geometry import evaluate_retrace_extension
    from features.derived_math import displacement_retrace_signed
    args = dict(direction=1, close=105., disp_open=100., disp_close=110., sweep_price=100.,
                retrace_reset_pct=.5, extension_reset_fib=1.618)
    assert evaluate_retrace_extension(**args)[0] is False          # exactly 50%: strict, no reset
    assert evaluate_retrace_extension(**{**args, "close": 104.99})[0] is True
    assert displacement_retrace_signed(105., 100., 110.) == .5
    assert evaluate_retrace_extension(**{**args, "close": 104.0, "sweep_price": None})[0] is False   # no sweep, no move
    args.update(close=112.)
    assert evaluate_retrace_extension(**args)[0] is False
    assert displacement_retrace_signed(112., 100., 110.) == -.2
    args.update(direction=0, close=105.)
    assert evaluate_retrace_extension(**args)[0] is False
    assert displacement_retrace_signed(105., 100., 110.) == .5


def test_fm090_uses_same_strict_primitive_but_a_distinct_reference_and_lifecycle():
    from features.level_lifecycle import LevelBook, UPPER
    from structure.predicates import swept_high
    book = LevelBook()
    level = book.add(108., UPPER, formed_at=0, available_at=0)
    result = book.step(1, high=111., low=100., close=109.)
    assert swept_high(111., 109., 110.) is True  # founding range edge
    assert not result.swept and level in result.broken  # distinct swing reference
    book = LevelBook()
    book.add(110., UPPER, formed_at=0, available_at=0)
    assert not book.step(0, high=111., low=100., close=110.).swept  # equality does not reclaim
    assert book.step(1, high=111., low=100., close=109.).swept
    assert not book.step(2, high=111., low=100., close=109.).swept  # consumed, not reusable


def test_runner_stop_pnl_is_not_ledger_blend_even_when_trail_level_matches():
    from config_layer.crt_engine_v2 import ExecutionEngine, Trade
    from config_layer.state_identity import Direction
    from execution.primitives.multi_tp_walk import multi_tp_walk
    engine = ExecutionEngine.__new__(ExecutionEngine)
    engine.log = logging.getLogger("audit.test")
    trade = Trade("audit", Direction.LONG, 100., 98., 102., 104., status="OPEN")
    assert engine.update_trade(trade, 102.) == "TP1"
    assert trade.sl_price == 101.  # half-way, not breakeven
    assert engine.update_trade(trade, 101.) == "STOPPED"
    bars = [SimpleNamespace(open=100., high=102., low=99., close=102., index=1),
            SimpleNamespace(open=102., high=102., low=101., close=101., index=2)]
    ledger = multi_tp_walk(100., "long", 98., 102., 104., bars, entry_index=0)
    compatible = multi_tp_walk(100., "long", 98., 102., 104., bars, entry_index=0,
                               runner_stop_pricing="engine_pnl")
    assert trade.pnl / 2. == compatible.rr_gross == .5
    assert ledger.rr_gross == .75


def test_no_new_audit_ids_or_production_code_are_required():
    assert "NEEDS_ID" in AUDIT.read_text(encoding="utf-8")
    # Test-only independent equations never acquire a runtime producer.
    assert not (ROOT / "src/research/decision_chain_registration_audit.py").exists()

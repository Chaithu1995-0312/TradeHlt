"""Schema v13.0 - the bare key `atr` is not a canonical feature name.

Slot `atr` (FM-041, ATR divided by close) was renamed `atr_relative` because the common meaning
of ATR is a price-unit quantity (FM-074 `atr_absolute`). Two dict kinds carried the key `atr`
with different meanings; after the rename the canonical dict has no `atr`, so a reader that
still asks for it fails (strict read) instead of reading the wrong scale. This guard pins:

  * the vector and the ontology names;
  * that `atr` is NOT an ontology alias of FM-041 (an alias would make the old key resolve
    silently to the relative value);
  * the shrink-only list of source files that may still use the literal key `atr`. Every file
    on it holds PRICE-UNIT / local / legacy-model-input values (CRT engine state, trade
    records, BitNet legacy6 input name, ...), not the canonical vector.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

# Reviewed 2026-11-17 (schema v13.0). Shrink-only: do not add a file without deciding which
# quantity its `atr` is; a canonical-vector reader must use `atr_relative`.
_BARE_ATR_ALLOWED = frozenset({
    "src/bitnet/encoders.py",                       # legacy6 model INPUT name; maps from atr_relative / atr_abs
    "src/config_layer/crt_engine_v2.py",            # CRT engine state: atr_abs (price units)
    "src/core/feature_store.py",                    # internal OHLCV ring key, fed from atr_relative
    "src/features/feature_builder.py",              # legacy v1 raw-field builder
    "src/features/feature_schema.py",               # legacy v1 FEATURE_SCHEMA + SCHEMA_V12_ALIASES decode map
    "src/regime/regime_classifier.py",              # orphan signal schema (F-013)
    "src/research/btc_exit_fit/run.py",             # labels
    "src/research/candidate_comparison/run.py",    # reviewed 2026-11-19: local output, direct FM-074 atr_14_raw; unit regression below
    "src/research/episodes/projectors/detection.py",  # trade record
    "src/research/exit_grid.py",                    # trade records
    "src/research/forensics.py",                    # trade records
    "src/research/measurement/sbr_fixtures.py",     # order fixture
    "src/research/paper_sessions.py",               # signal dict, price-unit
    "src/research/process_diagnostics.py",          # label
    "src/research/secondlow_v1/detector.py",        # local true-range ATR column
    "src/research/state_entry/extract.py",          # CRT event metadata
    "src/research/synthetic/story_builder.py",      # geometry record
    "src/research/timeframe_ladder/stop_floor.py",  # local
    "src/runtime/backtest_v2.py",                   # setdefault of the CRT-engine price-unit ATR
    "src/runtime/crt_baseline_trace.py",            # CRT engine state
    "src/semantics/integration/checks.py",          # CRT engine facts
    "src/strategies/s08_ml_ensemble.py",            # BitNet legacy6 packet key
    "src/strategies/s15_structure_momentum.py",     # local history ring key
})


def _files_using_bare_atr() -> set[str]:
    found: set[str] = set()
    for path in _SRC.rglob("*.py"):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            hit = False
            if isinstance(node, ast.Subscript):
                hit = isinstance(node.slice, ast.Constant) and node.slice.value == "atr"
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                  and node.func.attr in ("get", "setdefault", "pop", "require", "_x", "_require")):
                hit = any(isinstance(a, ast.Constant) and a.value == "atr" for a in node.args[:2])
            elif isinstance(node, ast.Dict):
                hit = any(isinstance(k, ast.Constant) and k.value == "atr" for k in node.keys)
            if hit:
                found.add(path.relative_to(_ROOT).as_posix())
                break
    return found


def test_vector_carries_atr_relative_and_not_atr():
    from features.feature_schema import CANONICAL_FEATURES, SCHEMA_V12_ALIASES, SCHEMA_VERSION
    assert SCHEMA_VERSION == "13.0"
    assert "atr_relative" in CANONICAL_FEATURES
    assert "atr" not in CANONICAL_FEATURES
    assert SCHEMA_V12_ALIASES == {"atr": "atr_relative"}


def test_bare_atr_is_not_an_alias_of_the_relative_slot():
    from features.registry import load_ontology
    ont = load_ontology()
    owners: dict[str, str] = {}
    for section in ("rolling_indicators", "derived_metrics", "structural_states", "temporal_context",
                    "source_inputs", "primitives", "feature_compositions"):
        for key, spec in (ont.get(section) or {}).items():
            if not isinstance(spec, dict) or not str(spec.get("id", "")).startswith("FM-"):
                continue
            if key == "atr":
                owners["key"] = spec["id"]
            for alias in spec.get("aliases") or ():
                if alias == "atr":
                    owners["alias"] = spec["id"]
    assert owners == {}, f"the bare word atr must stay unregistered (price-unit ATR is FM-074): {owners}"
    fm041 = ont["rolling_indicators"]["atr_relative"]
    assert fm041["id"] == "FM-041" and fm041["lineage"]["vector_key"] == "atr_relative"
    assert ont["rolling_indicators"]["atr_absolute"]["id"] == "FM-074"


def test_only_reviewed_files_use_the_literal_key_atr():
    found = _files_using_bare_atr()
    extra = found - _BARE_ATR_ALLOWED
    assert not extra, (
        f"new literal 'atr' key in {sorted(extra)}: a canonical-vector reader must use 'atr_relative'; "
        "if the value really is price-unit ATR, add the file to _BARE_ATR_ALLOWED with the reason."
    )
    stale = _BARE_ATR_ALLOWED - found
    assert not stale, f"allow-list entries no longer needed (shrink it): {sorted(stale)}"


def test_canonical_readers_fail_instead_of_defaulting_when_atr_relative_is_absent():
    import pytest
    from config_layer.execution_planner import ExecutionPlannerV1_2  # noqa: F401  (import proves the module loads)
    from strategies.base_strategy import BaseStrategy, MissingStrategyInput
    with pytest.raises(MissingStrategyInput):
        BaseStrategy._atr_price({"close": 100.0}, 100.0)
    # the old key no longer satisfies a canonical read
    with pytest.raises(MissingStrategyInput):
        BaseStrategy._atr_price({"atr": 0.002, "close": 100.0}, 100.0)
    assert BaseStrategy._atr_price({"atr_relative": 0.002}, 100.0) == 0.002 * 100.0


def test_candidate_comparison_output_atr_is_price_units_not_a_canonical_ratio():
    """Review the allowed local key by actual geometry: ATR=5 at price=100, not 0.05."""
    import pandas as pd
    import pytest
    from research.candidate_comparison.run import every_bar_rows
    from research.oracle.labeler import Bar
    stamp = pd.Timestamp("2026-01-05T12:00:00")
    raw = pd.DataFrame({"timestamp": [stamp]})
    bars = [Bar(high=101.0, low=99.0, close=100.0, open=100.0, index=0)]
    rows = every_bar_rows(raw, bars, pd.Series([5.0], index=[stamp]), 0)
    assert len(rows) == 2
    for row in rows:
        assert row["atr"] == 5.0
        assert row["atr_source"] == "pipeline_atr_14_raw"
        assert row["risk"] == pytest.approx(5.0)
        assert abs(row["target"] - row["entry"]) == pytest.approx(10.0)

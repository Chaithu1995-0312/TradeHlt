"""FR-045: non-finite joined inputs must be reported as unavailable.

The observation join documents (None, None) as its unavailable result; it must
not supply NaN as though it were an available canonical feature value.
"""
from datetime import datetime
from types import SimpleNamespace

import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-045")
def test_nan_pipeline_join_reports_unavailable(tmp_path, monkeypatch):
    isolate_imports(monkeypatch, tmp_path)
    from features.feature_schema import CANONICAL_FEATURES, FEATURE_INDEX_MAP
    from runtime.backtest_v2 import BacktestRunner

    stamp = datetime(2026, 1, 5, 12)
    row = [0.0] * len(CANONICAL_FEATURES)
    row[FEATURE_INDEX_MAP["break_of_structure"]] = float("nan")
    row[FEATURE_INDEX_MAP["trend_bias"]] = float("nan")
    runner = BacktestRunner.__new__(BacktestRunner)
    runner.feature_vectors = [row]
    runner.feature_ts_to_idx = {stamp.strftime("%Y-%m-%d %H:%M:%S"): 0}
    result = runner._bar_structure_choch_inputs(SimpleNamespace(timestamp=stamp))
    assert result == (None, None), f"Non-finite pipeline inputs reported as available: {result}"

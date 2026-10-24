"""FR-049: month filtering must report mixed valid/unparseable timestamps."""
import pandas as pd
import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-049")
def test_month_filter_rejects_partial_timestamp_parse_failure(tmp_path, monkeypatch):
    isolate_imports(monkeypatch, tmp_path)
    from runtime.backtest_bitnet import _apply_month_filter

    frame = pd.DataFrame({"timestamp": ["2026-01-05 12:00:00", "invalid"], "close": [100.0, 101.0]})
    assert len(_apply_month_filter(frame.iloc[:1], 1)) == 1
    with pytest.raises(ValueError, match="(?i)timestamp|parse|invalid|NaT"):
        _apply_month_filter(frame, 1)

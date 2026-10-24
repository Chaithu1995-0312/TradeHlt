"""FRB-049: precision-sensitive timing target (ledger: DORMANT BUT VALID)."""
from types import SimpleNamespace

import pytest

from research.clean_labels import builder


@pytest.mark.xfail(strict=True, reason="FRB-049")
def test_label_one_unit_locates_unrounded_mfe(monkeypatch):
    # Isolate the feature adapter; all path measurement and label construction are real.
    monkeypatch.setattr(builder, "_feature_vector", lambda _: [0.0] * builder.LEGACY_FEATURE_DIM)
    candles = [SimpleNamespace(timestamp="2026-01-01 00:00:00", index=0),
               SimpleNamespace(timestamp="2026-01-01 00:15:00", index=1,
                               high=100.1234567, low=99.9, close=100.1, open=100)]
    rec = {"entry": 100.0, "sl": 99.0, "tp": 102.0, "direction": "long",
           "timestamp": "2026-01-01 00:00:00", "features": {}}
    cfg = builder.BuildConfig("TEST", 1, 0.0, None, "synthetic", "synthetic", "test")
    row, skip = builder.label_one_unit(rec, candles, {rec["timestamp"]: 0}, cfg)
    assert skip is None
    assert row["path_mfe_r"] == pytest.approx(0.123457)
    assert row["y_time_to_mfe"] == 1, "rounded-up MFE no longer matches its actual maximum bar"

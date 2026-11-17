"""FRC-293: label_contracts ATR-race uses price barriers; pipeline atr is atr_14_raw/close."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-293", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import pandas as pd
    from features import feature_pipeline as fp
    from bitnet import contract_c_trainer as c
    n = 100
    df = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=n, freq="15min"),
        "open": [100.] * n, "close": [100.] * n, "high": [100.] * n, "low": [100.] * n,
        "volume": [1.] * n, "atr_relative": [.01] * n, "retest_depth": [.2] * n, "marker": list(range(n))})
    df.loc[1, "high"] = 100.5
    df.loc[2, "low"] = 98.
    path = sandbox / "bars.csv"
    df.to_csv(path, index=False)
    monkeypatch.setattr(fp, "FeaturePipeline", lambda raw: SimpleNamespace(run=lambda: (raw, {})))
    X, y, meta = c.build_dataset_from_csv([str(path)], feature_names=["marker"],
        label_contract={"tp_atr_mult": 2., "sl_atr_mult": 1., "max_fwd": 2},
        warmup=0, bar_filter_min_retest_depth=.05)
    assert X[0, 0] == 0
    # Price ATR=1: first future bar does not hit TP=102; next hits SL=99.
    assert y[0] == 0., y[0]


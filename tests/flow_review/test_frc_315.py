"""FRC-315: population_label_audit stages claim alignment with trainer time-ordered preprocessing."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-315", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import pandas as pd
    from features import feature_pipeline as fp
    from bitnet import contract_c_trainer as c, population_label_audit as a
    df = pd.DataFrame({"timestamp": list(reversed(pd.date_range("2026-01-01", periods=100, freq="15min"))),
                      "open": [100.] * 100, "high": [101.] * 100, "low": [99.] * 100,
                      "close": [100.] * 100, "volume": [1.] * 100})
    path = sandbox / "bars.csv"
    df.to_csv(path, index=False)
    seen = []
    def pipeline(frame):
        seen.append(frame["timestamp"].tolist())
        raise RuntimeError("stop after observing input order")
    monkeypatch.setattr(fp, "FeaturePipeline", pipeline)
    try:
        c.build_dataset_from_csv([str(path)], feature_names=["close"],
           label_contract={"tp_atr_mult": 2., "sl_atr_mult": 1., "max_fwd": 2}, warmup=0)
    except ValueError:
        pass
    audit_cfg = a.running_audit_config()
    audit_cfg.warmup = 0
    a.audit_csv(path, cfg=audit_cfg)
    assert len(seen) == 2
    assert seen[0] == seen[1], (seen[0][:2], seen[1][:2])


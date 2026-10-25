"""FRC-322: BitNet spec C.1: real CSV training requires stable named identities, not synthetic fN."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-322", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet import r25_kill_test as r, contract_c_trainer as c
    cfg = r.running_r25_config()
    cfg.synthetic = False
    cfg.csv_paths = ["probe.csv"]
    seen = []
    class Stop(Exception):
        pass
    def build(*a, **kw):
        seen.extend(kw["feature_names"])
        raise Stop
    monkeypatch.setattr(r, "build_dataset_from_csv", build)
    try:
        r.load_dataset(cfg)
    except Stop:
        pass
    except ValueError:
        return
    assert not seen or not all(x.startswith("f") and x[1:].isdigit() for x in seen), seen


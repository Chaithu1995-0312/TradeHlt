"""FRC-296: BitNet spec C.1 locks train identities; missing schema cannot be replaced by fictitious fN identities."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-296", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import builtins
    from bitnet import contract_c_trainer as c
    from features.feature_schema import CANONICAL_FEATURES
    cfg = c.running_trainer_config()
    cfg.input_dim = len(CANONICAL_FEATURES)
    original = builtins.__import__
    def importing(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "features.feature_schema" and "CANONICAL_FEATURES" in fromlist:
            raise ImportError("probe schema unavailable")
        return original(name, globals, locals, fromlist, level)
    seen = []
    class Stop(Exception):
        pass
    def build(*a, **kw):
        seen.extend(kw["feature_names"])
        raise Stop
    monkeypatch.setattr(c, "build_dataset_from_csv", build)
    monkeypatch.setattr(builtins, "__import__", importing)
    try:
        c.train_and_export(csv_paths=["probe.csv"], out_dir=sandbox, cfg=cfg)
    except Stop:
        pass
    except (ValueError, ImportError):
        return
    assert not seen, seen


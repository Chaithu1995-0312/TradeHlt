"""FRC-321: R2.5 CLI documented runnable synthetic research path must construct TrainerConfig."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, ROOT


@pytest.mark.xfail(strict=True, reason="FRC-321", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import importlib.util
    path = ROOT / "scripts/research/bitnet_r25_kill_test.py"
    spec = importlib.util.spec_from_file_location("_t041_r25_cli", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    seen = []
    monkeypatch.setattr(module, "run_r25_kill_test", lambda cfg: seen.append(cfg) or {"pass": False, "status": "test", "tests": [], "threshold_version": "probe"})
    monkeypatch.setattr(module, "write_r25_report", lambda *a: sandbox / "report.json")
    try:
        module.main(["--synthetic", "--out-dir", str(sandbox)])
    except TypeError as exc:
        raise AssertionError(f"CLI config construction failed: {exc}") from exc
    assert seen


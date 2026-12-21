"""Dashboard backtests keep the active config; promotion re-validates every instrument."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.control_plane.registry import core_command_specs, render_command

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from governance import promotion_manager as pm  # noqa: E402

_OVERRIDE_FLAGS = ("--sweep-age", "--decay", "--threshold")


def _backtest_spec():
    return next(spec for spec in core_command_specs() if spec.id == "backtest.v2")


def test_backtest_command_sends_no_crt_override_by_default():
    command = render_command(_backtest_spec(), {"csv": "data/XAUUSD_M15.csv"})
    assert not set(_OVERRIDE_FLAGS) & set(command)


def test_backtest_command_still_sends_explicit_overrides():
    command = render_command(_backtest_spec(), {
        "csv": "data/XAUUSD_M15.csv", "sweep_age": 30, "decay": 0.0, "threshold": 0.5,
    })
    for flag, value in zip(_OVERRIDE_FLAGS, ("30", "0.0", "0.5")):
        assert command[command.index(flag) + 1] == value


def _declared_base() -> str:
    from config_layer.production_config import get_prod_section

    return get_prod_section("governance")["promotion_base_version"]


def _registry(root: Path, active: str | None) -> Path:
    """Temp registry holding the declared base file and, optionally, an ACTIVE_VERSION pointer."""
    registry = root / "registry"
    registry.mkdir()
    shutil.copy(_ROOT / "configs" / "production" / f"{_declared_base()}.json", registry)
    if active is not None:
        (registry / "ACTIVE_VERSION").write_text(active + "\n", encoding="utf-8")
    return registry


@pytest.fixture
def promotion(monkeypatch, tmp_path):
    """No real log, registry write or validator run."""
    monkeypatch.setattr(pm, "PROMOTION_LOG_FILE", str(tmp_path / "promotion_log.jsonl"))
    monkeypatch.setattr(pm, "PRODUCTION_REGISTRY_DIR", str(_registry(tmp_path, _declared_base())))
    calls = {"validated": [], "promoted": []}

    def validate(**kwargs):
        calls["validated"].append(sorted(kwargs["csv_paths"]))
        return {"decision": "APPROVE", "params": kwargs["params"]}

    monkeypatch.setattr(pm.ConfigValidator, "validate", validate)
    monkeypatch.setattr(
        pm.PromotionManager, "_execute_promotion",
        lambda report, version, notes: calls["promoted"].append(version) or {"status": "PROMOTED"},
    )

    def run(instruments, csv_paths):
        report = tmp_path / "report.json"
        body = {"decision": "APPROVE", "params": {"a": 1}}
        if instruments is not None:
            body["instruments_tested"] = instruments
        report.write_text(json.dumps(body), encoding="utf-8")
        return pm.PromotionManager.promote_from_report(str(report), "v_test", csv_paths)

    return run, calls


@pytest.mark.parametrize("tested,paths", [
    (["EURUSD", "XAUUSD"], {"EURUSD": "a.csv"}),
    (["XAUUSD"], {}),
    ([], {"XAUUSD": "a.csv"}),
    (None, {"XAUUSD": "a.csv"}),
])
def test_report_is_not_promoted_on_partial_instruments(promotion, tested, paths):
    run, calls = promotion
    assert run(tested, paths)["status"] == "FAILED"
    assert calls == {"validated": [], "promoted": []}


def test_report_is_promoted_when_every_instrument_is_covered(promotion):
    run, calls = promotion
    result = run(["eurusd", "XAUUSD"], {"EURUSD": "a.csv", "XAUUSD": "b.csv"})
    assert result["status"] == "PROMOTED"
    assert calls["validated"] == [["EURUSD", "XAUUSD"]]


def test_csv_resolution_names_every_missing_instrument(tmp_path):
    (tmp_path / "EURUSD_M15.csv").write_text("x", encoding="utf-8")
    (tmp_path / "XAUUSD.csv").write_text("x", encoding="utf-8")
    paths, missing = pm.resolve_csv_paths(tmp_path, ["eurusd", "XAUUSD", "GBPUSD", "BTCUSDT"])
    assert sorted(paths) == ["EURUSD", "XAUUSD"]
    assert missing == ["GBPUSD", "BTCUSDT"]


@pytest.mark.parametrize("command", [
    ["promote", "--checkpoint", "none.json", "--version", "v_test"],
    ["from-report", "--report", "none.json", "--version", "v_test"],
])
def test_cli_stops_when_any_requested_instrument_has_no_csv(tmp_path, command):
    (tmp_path / "EURUSD_M15.csv").write_text("x", encoding="utf-8")
    # The script reads configs/ relative to its cwd. A copy keeps any log write out of the repo.
    registry = tmp_path / "configs" / "production"
    registry.mkdir(parents=True)
    version = (_ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", f"{version}.json"):
        shutil.copy(_ROOT / "configs" / "production" / name, registry / name)
    done = subprocess.run(
        [sys.executable, str(_ROOT / "src" / "governance" / "promotion_manager.py"), *command,
         "--data-dir", str(tmp_path), "--instruments", "EURUSD", "GBPUSD"],
        cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=90,
    )
    assert done.returncode == 1
    assert "GBPUSD" in done.stdout and "No CSV" in done.stdout


@pytest.mark.parametrize("active", ["v_some_newer_version", "", None])
def test_nothing_is_written_when_base_is_not_the_active_version(monkeypatch, tmp_path, active):
    registry = _registry(tmp_path, active)
    log = tmp_path / "promotion_log.jsonl"
    monkeypatch.setattr(pm, "PROMOTION_LOG_FILE", str(log))
    monkeypatch.setattr(pm, "PRODUCTION_REGISTRY_DIR", str(registry))
    before = {p.name: p.read_bytes() for p in registry.iterdir()}

    result = pm.PromotionManager.promote_direct({"a": 1}, "v_test")

    assert result["status"] == "FAILED"
    assert "promotion_base_version" in result["reason"]
    assert {p.name: p.read_bytes() for p in registry.iterdir()} == before
    assert "PROMOTED" not in [json.loads(x)["event"] for x in log.read_text().splitlines()]


def test_second_promotion_is_refused_until_the_base_is_moved(monkeypatch, tmp_path):
    registry = _registry(tmp_path, _declared_base())
    monkeypatch.setattr(pm, "PROMOTION_LOG_FILE", str(tmp_path / "promotion_log.jsonl"))
    monkeypatch.setattr(pm, "PRODUCTION_REGISTRY_DIR", str(registry))

    assert pm.PromotionManager.promote_direct({"a": 1}, "v_first")["status"] == "PROMOTED"
    assert pm.PromotionManager.promote_direct({"a": 2}, "v_second")["status"] == "FAILED"
    assert not (registry / "v_second.json").exists()
    assert (registry / "ACTIVE_VERSION").read_text(encoding="utf-8").strip() == "v_first"


@pytest.mark.parametrize("entry", ["report", "checkpoint"])
def test_stale_base_stops_before_validation_runs(promotion, tmp_path, entry):
    run, calls = promotion
    pointer = Path(pm.PRODUCTION_REGISTRY_DIR) / "ACTIVE_VERSION"
    pointer.write_text("v_some_newer_version\n", encoding="utf-8")
    if entry == "report":
        result = run(["XAUUSD"], {"XAUUSD": "a.csv"})
    else:
        checkpoint = tmp_path / "checkpoint.json"
        checkpoint.write_text(json.dumps([{"score": 1.0, "params": {"a": 1}}]), encoding="utf-8")
        result = pm.PromotionManager.promote_from_tuner_checkpoint(
            str(checkpoint), "v_test", {"XAUUSD": "a.csv"})
    assert result["status"] == "FAILED"
    assert "promotion_base_version" in result["reason"]
    assert calls == {"validated": [], "promoted": []}


def test_multi_strategy_marker_is_never_promoted(promotion, tmp_path):
    _, calls = promotion
    report = tmp_path / "multi.json"
    report.write_text(json.dumps({
        "decision": "APPROVE", "params": {"strategy_system": "10-strategy-v2"},
        "instruments_tested": ["EURUSD"],
    }), encoding="utf-8")
    result = pm.PromotionManager.promote_from_report(str(report), "v_test", {"EURUSD": "a.csv"})
    assert result["status"] == "FAILED" and "multi-strategy" in result["reason"]
    assert calls == {"validated": [], "promoted": []}


def _load_promote_v2(monkeypatch, tmp_path, promote_result):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "promote_v2_under_test", _ROOT / "scripts" / "governance" / "promote_v2.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_ROOT", tmp_path)

    class _Validator:
        def validate(self, csv_paths, config_id):
            return {"decision": "APPROVE", "params": {"strategy_system": "x"}, "metrics": {}}

    monkeypatch.setattr(module.MultiStrategyValidator, "from_prod_config", classmethod(lambda cls: _Validator()))
    seen = {}

    def promote(**kwargs):
        seen.update(kwargs)
        return promote_result

    monkeypatch.setattr(module.PromotionManager, "promote_from_report", staticmethod(promote))
    monkeypatch.setattr(sys, "argv", ["promote_v2.py", "--version", "v_test"])
    return module, seen


@pytest.mark.parametrize("result,code", [({"status": "PROMOTED"}, None), ({"status": "FAILED", "reason": "r"}, 1)])
def test_promote_v2_passes_csv_paths_and_reports_failure(monkeypatch, tmp_path, result, code):
    module, seen = _load_promote_v2(monkeypatch, tmp_path, result)
    if code is None:
        module.main()
    else:
        with pytest.raises(SystemExit) as exit_info:
            module.main()
        assert exit_info.value.code == code
    assert seen["csv_paths"] == module.CSV_PATHS and seen["version"] == "v_test"

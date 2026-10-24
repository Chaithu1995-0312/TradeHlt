"""FRC-125: unreadable trade evidence must not fabricate an observed zero."""
import builtins

import pytest
from pathlib import Path
import shutil

@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path

@pytest.fixture
def dashboard(sandbox, monkeypatch):
    from src.control_plane import dashboard_api as d
    for attr, rel in (("REPO_ROOT", "."), ("MODELS_DIR", "models"),
                      ("RESULTS_DIR", "results"), ("LOGS_DIR", "logs"),
                      ("GAUSSIAN_REGISTRY", "models/gaussian_registry.json"),
                      ("KILL_SWITCH_FILE", "logs/kill_switch_state.json"),
                      ("ACTIVE_VERSION_FILE", "configs/production/ACTIVE_VERSION")):
        monkeypatch.setattr(d, attr, sandbox / rel)
    return d


@pytest.mark.xfail(strict=True, reason="FRC-125", raises=AssertionError)
def test_unreadable_trades_are_distinguishable_from_zero(dashboard, monkeypatch, sandbox):
    d = dashboard
    csv_path = sandbox / "empty_trades.csv"
    csv_path.write_text("opened_at\n", encoding="utf-8")
    monkeypatch.setattr(d, "_find_latest_trades_csv", lambda instrument: csv_path)
    api = d.TradingDashboardAPI()
    empty = api.status_payload("EURUSD")
    assert empty["trades_last_24h"] == 0
    original_open = builtins.open
    attempted = []

    def unreadable(path, *args, **kwargs):
        if path == csv_path:
            attempted.append(path)
            raise PermissionError("synthetic trades unreadable")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", unreadable)
    failed = api.status_payload("EURUSD")
    assert attempted == [csv_path]
    # CLAUDE.md 6.6: never fabricate a value the evidence does not support.
    # Allow any visible error representation; do not mandate a new API shape.
    assert failed != empty, failed

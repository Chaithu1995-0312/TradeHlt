"""Sandbox fixtures for T-codex-037; all generated artifacts stay in tmp_path."""
import json
from pathlib import Path
import shutil

import pytest


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    # Never inspect a real credential file, including import-time dotenv searches.
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


@pytest.fixture
def log_sandbox(sandbox, monkeypatch):
    from agent import log_query as q
    logs = sandbox / "logs"
    monkeypatch.setattr(q, "_LOGS_DIR", logs)
    for attr, name in (("_RUN_INDEX_PATH", "run_index"),
                       ("_INSTRUMENT_INDEX_PATH", "instrument_index"),
                       ("_TRADE_INDEX_PATH", "trade_index")):
        monkeypatch.setattr(q, attr, logs / "index" / (name + ".jsonl"))
    return q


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


@pytest.fixture
def chart(sandbox, monkeypatch):
    from charts import chart_api as c
    from src.control_plane import dashboard_api as d
    # chart_api uses the unprefixed import. Keep its resolver isolated too.
    from control_plane import dashboard_api as unprefixed
    run = d.RunContext(sandbox / "run_test_XAUUSD", "XAUUSD")
    run.run_dir.mkdir()
    for module in (d, unprefixed):
        monkeypatch.setattr(module, "_resolve_run", lambda *a, **kw: run)
    monkeypatch.setattr(c, "_integrity_cached", lambda *a: {"decision": "PASS"})
    monkeypatch.setattr(c, "_load_base_cached", lambda *a: ([], None))
    monkeypatch.setattr(c.cs, "build_config_pin", lambda *a, **kw: {})
    monkeypatch.setattr(c.cs, "build_legend", lambda *a: {})
    monkeypatch.setattr(c, "_resolver_states_full", lambda *a: ([], "UNAVAILABLE", 0))
    monkeypatch.setattr(c, "_lifecycle_full", lambda *a: ([], [], "UNAVAILABLE"))
    return c, run

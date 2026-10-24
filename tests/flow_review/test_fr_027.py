"""FR-027: discovery must cover the production router's declared universe."""
import logging
from pathlib import Path

import pytest


def isolate_imports(monkeypatch, tmp_path):
    """Keep import-time runtime logs in scratch; config reads stay in this clone."""
    from config_layer import production_config as prod

    root = Path(__file__).resolve().parents[2]
    registry = root / "configs" / "production"
    monkeypatch.setattr(prod, "PRODUCTION_REGISTRY_DIR", str(registry))
    monkeypatch.setattr(prod, "_ACTIVE_VERSION_FILE", registry / "ACTIVE_VERSION")
    monkeypatch.setattr(prod, "_get_registry_path", lambda version, *args, **kwargs: registry / f"{version}.json")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    original_mkdir = Path.mkdir

    def scratch_mkdir(path, *args, **kwargs):
        # backtest_v2 also tries an absolute repo/logs mkdir during import.
        if path.resolve() == root / "logs":
            return None
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", scratch_mkdir)
    import utils.logging_config as logs
    monkeypatch.setattr(logs, "LOG_DIR", tmp_path / "logs")
    return prod


@pytest.mark.xfail(strict=True, reason="FR-027")
def test_discovery_covers_declared_router_symbols(tmp_path, monkeypatch):
    prod = isolate_imports(monkeypatch, tmp_path)
    from config_layer.config_validator import ConfigValidator

    symbols = prod.get_prod_section("market_router")["symbol_map"]
    for symbol in symbols:
        (tmp_path / f"{symbol}_M15.csv").write_text("timestamp,close\n", encoding="utf-8")
    discovered = ConfigValidator._discover_csvs(str(tmp_path))
    assert set(symbols) <= set(discovered), f"Undiscovered declared symbols: {sorted(set(symbols) - set(discovered))}"

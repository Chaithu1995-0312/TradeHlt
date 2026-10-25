"""FRC-443: close_coin_logging promises to remove the per-coin handlers."""
import logging
import pytest
from _t044_support import fr006_temp_patch, sandbox, coin_logging


@pytest.mark.xfail(strict=True, reason="FRC-443", raises=AssertionError)
def test_contract(coin_logging, monkeypatch):
    m, loggers = coin_logging
    logger = m.logging.getLogger("probe")
    handler = logging.NullHandler()
    logger.addHandler(handler)
    monkeypatch.setattr(handler, "flush", lambda: (_ for _ in ()).throw(OSError("flush failed")))
    m._coin_file_handlers["EURUSD"] = [(logger, handler)]
    m.close_coin_logging("EURUSD")
    assert handler not in logger.handlers, "Failed flush leaves a handler attached after its registry entry is lost"

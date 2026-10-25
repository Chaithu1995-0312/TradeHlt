"""FRC-441: the advertised aggregate logger must persist ordinary records."""
import pytest
from _t044_support import fr006_temp_patch, sandbox, coin_logging


@pytest.mark.xfail(strict=True, reason="FRC-441", raises=AssertionError)
def test_contract(coin_logging, monkeypatch):
    m, loggers = coin_logging
    errors = []
    monkeypatch.setattr(m.logging.Handler, "handleError", lambda self, record: errors.append(record))
    m.init_coin_logging("EURUSD")
    loggers["trade_system"].warning("aggregate-probe")
    path = m.LOG_DIR / f"run_{m.RUN_ID}" / "EURUSD" / "trade_system.log"
    assert not errors and "aggregate-probe" in path.read_text(encoding="utf-8"), "Aggregate record dropped during formatting"

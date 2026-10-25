"""FRC-442: a timestamp labelled Z must represent UTC on a non-UTC host."""
import logging
import time
import pytest
from _t044_support import fr006_temp_patch, sandbox, coin_logging


@pytest.mark.xfail(strict=True, reason="FRC-442", raises=AssertionError)
def test_contract(coin_logging, monkeypatch):
    m, _ = coin_logging
    # Deterministically model a UTC+05:30 host, including on Windows (no tzset).
    if logging.Formatter.converter is time.localtime:
        monkeypatch.setattr(logging.Formatter, "converter", staticmethod(lambda timestamp: time.gmtime(timestamp + 19800)))
    m.init_coin_logging("EURUSD")
    formatter = m._coin_file_handlers["EURUSD"][0][1].formatter
    record = logging.LogRecord("probe", logging.WARNING, __file__, 1, "probe", (), None)
    record.created = 0
    assert formatter.formatTime(record, m.DATE_FORMAT) == "1970-01-01T00:00:00Z"

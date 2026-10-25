"""FRC-471: the declared JSONL trade format must contain valid JSON."""
import json
import pytest
from _t044_support import fr006_temp_patch, sandbox


@pytest.mark.xfail(strict=True, reason="FRC-471", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from utils import trade_logger as m
    monkeypatch.setattr(m, "_ENVELOPE_OK", False)
    writer = m.TradeLogger(sandbox / "trades.jsonl")
    writer.log_entry("probe", "EURUSD", "LONG", "LONDON", "RANGING",
                     {"body_ratio": float("nan"), "flag": True}, {}, .01, 100., 99., 101., 102.)
    line = writer.path.read_text(encoding="utf-8")
    invalid = []
    json.loads(line, parse_constant=lambda token: invalid.append(token))
    assert not invalid, f"Invalid JSON constants persisted: {invalid}"

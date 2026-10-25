"""FRC-335: ZoneValidator primary guard rejects garbage metrics; NaN cannot establish acceptance criteria."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-335", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.zone_validator import ZoneValidator
    metrics = {"trade_count": float("nan"), "avg_rr": float("nan"),
               "max_drawdown": float("nan"), "winrate": float("nan")}
    assert ZoneValidator.check(metrics)[0] is False


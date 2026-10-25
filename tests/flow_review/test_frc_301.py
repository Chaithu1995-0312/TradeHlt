"""FRC-301: ForwardTester requires test RR to retain at least threshold times train RR; NaN establishes neither."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-301", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.forward_tester import ForwardTester
    from bitnet import zone_cosine_searcher as z
    metrics = iter([{"trade_count": 100, "avg_rr": float("nan")},
                    {"trade_count": 100, "avg_rr": 1.}])
    monkeypatch.setattr(z, "_evaluate_subset", lambda *a: next(metrics))
    result = ForwardTester().validate([SimpleNamespace(candidate=object())], [[1.]] * 100, [1.] * 100, [1] * 100)
    assert result[0]["status"] != "passed", result


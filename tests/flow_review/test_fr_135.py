"""FR-135: characterize actual telemetry; execution acceptance is not a realized win.

No xfail: no contract establishes that an execute decision implies a profitable outcome.
The claim that RR is always zero is refuted by a nonzero supplied pnl.
"""
import json
import logging
from types import SimpleNamespace


def test_execute_preserves_supplied_pnl_and_none_defaults_to_zero(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector

    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    for pnl in (2.0, None):
        collector.Collector().log({"features": {"id": "tiny"}, "engines": {},
                                   "decision": "execute", "pnl": pnl})
    records = [json.loads(line) for line in lines]
    assert [r["outcome"]["rr"] for r in records] == [2.0, 0.0]
    assert [r["outcome"]["actual"]["win"] for r in records] == [False, False]

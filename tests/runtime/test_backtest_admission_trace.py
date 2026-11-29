"""L8 proves actual journal admission, including a real journal refusal."""
import pytest

from runtime.backtest_v2 import CapitalCurve, TradeJournal
from runtime.layer_trace import LayerTraceConfig, LayerTraceEmitter, TRACE_SCHEMA_VERSION
from tests.test_crt_replay_runner import full_run, _run, _select


@pytest.mark.parametrize("reject_size", [False, True], ids=["admitted", "zero-size"])
def test_l8_follows_successful_journal_admission(full_run, monkeypatch, reject_size):
    fixture = full_run
    timeline = []
    monkeypatch.setattr(LayerTraceConfig, "from_prod_config", classmethod(
        lambda cls, *args, **kwargs: LayerTraceConfig(
            enabled=True, schema_version=TRACE_SCHEMA_VERSION,
            output_dir=str(fixture.root / "layers"),
            filename_suffix="_layer_trace.jsonl", flush_every=20)))
    original_open, original_emit = TradeJournal.on_trade_opened, LayerTraceEmitter.emit

    def observe_open(self, *args, **kwargs):
        original_open(self, *args, **kwargs)
        timeline.append(("admission", None if self.open_trade is None else self.open_trade.trade_id))

    def observe_emit(self, **kwargs):
        if kwargs.get("layer") == "L8" and kwargs.get("status") == "PASS":
            timeline.append(("L8", kwargs["trade_id"]))
        return original_emit(self, **kwargs)

    monkeypatch.setattr(TradeJournal, "on_trade_opened", observe_open)
    monkeypatch.setattr(LayerTraceEmitter, "emit", observe_emit)
    # About the L8 trace only. The fixture's first trade gaps through its stop; filled at the bar's open
    # (audit 2026-11-25 m2) it loses -2.82R, and the firm day gate would then refuse the second trade.
    import core.firm_rules as _firm_rules
    monkeypatch.setattr(_firm_rules, "daily_gate", lambda firm, **kw: (None, {}))
    if reject_size:
        monkeypatch.setattr(CapitalCurve, "position_size", lambda *args, **kwargs: 0.0)
    _select(fixture)
    metrics = _run(fixture)
    admissions = [tid for kind, tid in timeline if kind == "admission"]
    traces = [tid for kind, tid in timeline if kind == "L8"]
    assert len(admissions) == 2  # both controlled episodes reach the actual journal
    assert metrics.approved_trades == (0 if reject_size else 2)
    assert traces == ([] if reject_size else admissions)
    for tid in traces:
        assert timeline.index(("admission", tid)) < timeline.index(("L8", tid))

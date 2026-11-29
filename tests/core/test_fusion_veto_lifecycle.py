"""A fusion veto discards an unbooked intent; admitted/bypassed entries remain real."""
import json
from pathlib import Path

import pytest

from core.engine_runner import EngineRunner
from config_layer.crt_engine_v2 import CRTState
from runtime.backtest_v2 import TradeJournal
from runtime.crt_bar_driver import CRTBarDriver
from runtime.layer_trace import LayerTraceConfig, LayerTraceEmitter, TRACE_SCHEMA_VERSION
from tests.test_crt_replay_runner import full_run, _run, _select


@pytest.mark.parametrize("full_run", [("M15", "approval_bar_close"), ("H4", "approval_bar_close")], indirect=True)
@pytest.mark.parametrize("scenario", ["REJECT", "REJECTED", "HOLD", "exception", "ACCEPT", "reject-then-accept", "bypass"])
def test_fusion_veto_releases_only_rejected_intents(full_run, monkeypatch, scenario):
    fixture = full_run
    calls, vetoed, accepted, pending, cleared, journals, ledger_traces = [], [], [], [], [], [], []
    monkeypatch.setenv("BACKTEST_ENGINE_GATE", "1")
    monkeypatch.setenv("BACKTEST_BYPASS_ZONE_INVALID", "1" if scenario == "bypass" else "0")
    monkeypatch.setattr(EngineRunner, "__init__", lambda self, config: None)
    original_build, original_init, original_emit = CRTBarDriver.build, TradeJournal.__init__, LayerTraceEmitter.emit
    monkeypatch.setattr(LayerTraceConfig, "from_prod_config", classmethod(
        lambda cls, *args, **kwargs: LayerTraceConfig(
            enabled=True, schema_version=TRACE_SCHEMA_VERSION, output_dir=str(fixture.root / "layers"),
            filename_suffix="_layer_trace.jsonl", flush_every=20)))

    def gate(self, features, context=None):
        trade = fixture.built[-1].engine.state.active_trade
        calls.append(trade.id)
        decision = ("REJECT" if len(calls) == 1 else "ACCEPT") if scenario == "reject-then-accept" else scenario
        if decision in ("REJECT", "REJECTED", "HOLD", "exception"):
            vetoed.append(trade.id)
            pending.append(trade.id)
        else:
            accepted.append(trade.id)
        if decision == "exception":
            raise RuntimeError("controlled fusion gate failure")
        if scenario == "bypass":
            return {"decision": "REJECT", "reason": "feature_cluster_similarity_invalid", "reject_stage": "test"}
        return {"decision": decision, "reason": "weak_setup", "reject_stage": "test"}

    def build(cls, *args, **kwargs):
        driver = original_build(*args, **kwargs)
        advance = driver.advance

        def observe_advance(bar):
            if pending:
                assert driver.engine.state.active_trade is None, "Fusion-vetoed trade blocked the next bar"
                assert driver.engine.state.current_state == CRTState.RANGE
                cleared.extend(pending)
                pending.clear()
            return advance(bar)

        monkeypatch.setattr(driver, "advance", observe_advance)
        return driver

    def journal_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        journals.append(self)

    def emit(self, **kwargs):
        if kwargs.get("layer") == "L8" and kwargs.get("status") == "PASS":
            ledger_traces.append(kwargs["trade_id"])
        return original_emit(self, **kwargs)

    monkeypatch.setattr(EngineRunner, "run", gate)
    # This test is about the fusion veto only. The fixture's first trade gaps through its stop; since the
    # ledger fills such a stop at the bar's open (audit 2026-11-25 m2) it loses -2.76R, and the account's
    # firm day gate would then (correctly) refuse the second trade. Keep that gate out of this test.
    import core.firm_rules as _firm_rules
    monkeypatch.setattr(_firm_rules, "daily_gate", lambda firm, **kw: (None, {}))
    monkeypatch.setattr(CRTBarDriver, "build", classmethod(build))
    monkeypatch.setattr(TradeJournal, "__init__", journal_init)
    monkeypatch.setattr(LayerTraceEmitter, "emit", emit)
    _select(fixture)
    metrics = _run(fixture)
    assert len(calls) == 2
    assert cleared == vetoed
    journal, = journals
    assert [row.trade_id for row in journal.closed] == accepted
    assert ledger_traces == accepted
    assert metrics.approved_trades == len(accepted)
    assert len(journal.rejections) == len(vetoed)
    assert all(r.reason.startswith("engine_runner:") for r in journal.rejections)
    if not accepted:
        assert journal.cap.current_capital == journal.cap.initial_capital
    manifest_path, = (fixture.root / "recipient").glob("*/run_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    events = [json.loads(line) for line in Path(manifest["artifacts"]["events"]).read_text(
        encoding="utf-8").splitlines() if line.strip()]
    refusals = [e for e in events if e["event"] == "TRADE_ADMISSION_REJECTED"]
    assert [e["metadata"]["id"] for e in refusals] == vetoed
    assert all(e["metadata"]["pnl_booked"] is False for e in refusals)

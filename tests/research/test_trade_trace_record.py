"""Artifact joins must preserve evidence and refuse guessed economics."""
import csv
import dataclasses
import json
from pathlib import Path

import jsonschema
import pytest

from research.trade_trace import TradeTraceRecord, read_run, trace_schema, write_trace


@pytest.fixture
def run_dir(tmp_path):
    row = dict(trade_id="T1", run_id="run1", instrument="XAUUSD", direction="LONG",
               entry_raw="100", entry_fill="100.1", sl="99", tp1="102", tp2="104",
               pnl_rr_net="1.7", exit_fill="102", exit_reason="TP1_TP2",
               candidate_id="candidate1", position_size="0.02", capital_before="100000",
               capital_after="101000", cost_model_id="legacy_cost",
               risk_denominator_id="filled_stop", walk_kernel="engine")
    with (tmp_path / "trades.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader(); w.writerow(row)
    event = dict(event_type="TRADE_OPENED", run_id="run1",
                 metadata=dict(id="T1", entry_semantics="resting_order"))
    (tmp_path / "events.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")
    manifest = dict(run_id="run1", instrument="XAUUSD", artifacts={
        "trades_csv": "trades.csv", "events": "events.jsonl"})
    (tmp_path / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path


def test_roundtrip_schema_and_frozen(run_dir):
    record, = read_run(run_dir)
    jsonschema.validate(record.to_dict(), trace_schema())
    assert TradeTraceRecord.from_dict(json.loads(record.to_json())) == record
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.entry_fill = 7
    assert record.entry_raw == 100 and record.entry_fill == 100.1
    assert record.entry_semantics == "resting_order"
    assert record.setup_ids == ("candidate1",)
    assert record.r_multiple is None
    assert json.loads(record.source_row_json)["pnl_rr_net"] == "1.7"
    assert record.identity_status == "UNVERIFIED"
    assert record.economic_claims_allowed is False


def test_no_guessed_account_lots_tax_or_rounded_cash(run_dir):
    record, = read_run(run_dir)
    assert record.account_id is None and record.lots is None
    assert record.pnl_net_inr is None and record.tax_inr is None
    assert record.risk_distance is None and record.rr_tp2 is None
    assert "pnl_net_inr" in record.missing
    assert json.loads(record.source_row_json)["position_size"] == "0.02"
    assert all(e.formula_id == "NEEDS_ID" for e in record.evidence)
    # Evidence retains the recorded R basis, not the newer proposed cash denominator.
    assert json.loads(record.measurement_basis_json)["risk_denominator_id"] == "filled_stop"


def test_config_is_context_not_historical_proof(run_dir):
    config = run_dir / "config.json"
    config.write_text(json.dumps({"capital_management": {"accounts": {"A": 1000000}},
                                 "instrument_specs": {"XAUUSD": {"lot_step": .01}}}))
    record, = read_run(run_dir, config_path=config)
    assert record.config_binding == "SUPPLIED_UNVERIFIED"
    assert record.account_id is None and record.lot_step is None
    assert len(record.source_digests) == 4


def test_writer_preserves_source_bytes_and_refuses_overwrite(run_dir):
    before = {p: p.read_bytes() for p in run_dir.iterdir()}
    out = run_dir / "trace.jsonl"
    records = write_trace(run_dir, out)
    assert all(p.read_bytes() == b for p, b in before.items())
    assert json.loads(out.read_text())["trade_id"] == records[0].trade_id
    with pytest.raises(FileExistsError):
        write_trace(run_dir, out)
    with pytest.raises(FileExistsError):
        write_trace(run_dir, run_dir / "trades.csv")


@pytest.mark.parametrize("key,value", [("run_id", "other"), ("instrument", "BTCUSD")])
def test_cross_run_or_instrument_rejected(run_dir, key, value):
    event = json.loads((run_dir / "events.jsonl").read_text())
    event[key] = value
    (run_dir / "events.jsonl").write_text(json.dumps(event))
    with pytest.raises(ValueError, match="cross-"):
        read_run(run_dir)


def test_duplicate_trade_and_open_events_rejected(run_dir):
    path = run_dir / "trades.csv"
    lines = path.read_text().splitlines()
    path.write_text("\n".join(lines + [lines[1]]))
    with pytest.raises(ValueError, match="duplicate trade"):
        read_run(run_dir)
    path.write_text("\n".join(lines))
    path = run_dir / "events.jsonl"
    path.write_text(path.read_text() * 2)
    with pytest.raises(ValueError, match="duplicate TRADE_OPENED"):
        read_run(run_dir)


def test_unknown_binding_and_path_escape_rejected(run_dir):
    with pytest.raises(ValueError, match="unknown formula"):
        read_run(run_dir, formula_bindings={"sl_price": "FM-999999"})
    with pytest.raises(ValueError, match="unknown trace"):
        read_run(run_dir, formula_bindings={"made_up": "FM-001"})
    p = run_dir / "run_manifest.json"
    data = json.loads(p.read_text()); data["artifacts"]["events"] = "../events.jsonl"
    p.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="within"):
        read_run(run_dir)


@pytest.mark.parametrize("value", [float("inf"), float("nan")])
def test_nonfinite_cannot_enter_record(value):
    with pytest.raises((ValueError, jsonschema.ValidationError)):
        TradeTraceRecord("T", "R", "XAUUSD", entry_fill=value)


def test_schema_closed_and_no_authority_upgrade():
    d = TradeTraceRecord("T", "R", "XAUUSD").to_dict()
    d["new_formula"] = 4
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(d, trace_schema())
    with pytest.raises(ValueError):
        TradeTraceRecord("T", "R", "XAUUSD", economic_claims_allowed=True)
    with pytest.raises(ValueError):
        TradeTraceRecord("T", "R", "XAUUSD", identity_status="VERIFIED")
    with pytest.raises(TypeError):
        TradeTraceRecord("T", "R", "XAUUSD", setup_ids=["mutable"])


def test_empty_run_is_not_fabricated_trade(tmp_path):
    (tmp_path / "run_manifest.json").write_text(json.dumps({
        "run_id": "empty", "instrument": "XAUUSD", "artifacts": {"trades_csv": ""}}))
    assert read_run(tmp_path) == ()


def test_generated_schema_and_real_trace_example_do_not_drift():
    package = Path(__file__).resolve().parents[2] / "src/research/trade_trace"
    assert json.loads((package / "trade_trace.schema.json").read_text()) == trace_schema()
    sample = Path(__file__).resolve().parents[2] / "docs/research/trade_trace/sample_trace.jsonl"
    for line in sample.read_text(encoding="utf-8").splitlines():
        record = TradeTraceRecord.from_dict(json.loads(line))
        assert record.economic_claims_allowed is False
        assert record.pnl_net_inr is None  # not recovered from a rounded capital difference


def test_cli_export_and_schema(run_dir, capsys):
    from research.trade_trace.__main__ import main
    assert main(["schema"]) == 0
    assert json.loads(capsys.readouterr().out) == trace_schema()
    assert main(["export", str(run_dir), str(run_dir / "cli.jsonl")]) == 0
    assert json.loads(capsys.readouterr().out)["records"] == 1

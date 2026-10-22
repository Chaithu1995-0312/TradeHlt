"""Render the XAU snapshot and recorded run views using the BTC selector shell.

Observation-only: read recorded bars/features/levels, never recalculate indicators.
"""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARTIFACT = ROOT / "docs/artifacts/2026-10-08_xauusd-bar-features.html"
EVIDENCE = ROOT / "results/client_trade_evidence_20261020"


def btc_renderer():
    spec = importlib.util.spec_from_file_location("xau_selector_shell", ROOT / "tools/btc_chart/render_btc.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_run(evidence=EVIDENCE):
    audit = json.loads((evidence / "fresh_audit.json").read_text(encoding="utf-8"))
    source = evidence / "fresh_source"
    for name, expected in audit["source_files"].items():
        if digest(source / name) != expected:
            raise ValueError("Recorded artifact hash differs: " + name)
    manifest = json.loads((source / "run_manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((source / "XAUUSD_summary.json").read_text(encoding="utf-8"))
    identity = manifest["corpus"]["ssot"]
    if (manifest["run_id"] != audit["run_id"] or manifest["instrument"] != "XAUUSD"
            or manifest["timeframe"] != "M15" or identity["timestamp_clock"] != "UTC"
            or identity["corpus_sha256"] != audit["csv_sha256"]
            or summary["run_id"] != manifest["run_id"]):
        raise ValueError("Recorded run identity, corpus or clock differs")
    with (source / "XAUUSD_trades.csv").open(encoding="utf-8", newline="") as stream:
        trades = list(csv.DictReader(stream))
    if len(trades) != summary["approved_trades"]:
        raise ValueError("Trade ledger count differs")
    trace_dir = Path(audit["source_run"]).parents[2] / "logs/bar_structure" / audit["run_id"]
    trace_manifest = json.loads((trace_dir / "manifest.json").read_text(encoding="utf-8"))
    trace = trace_dir / trace_manifest["jsonl"]
    expected_identity = trace_manifest["identity"]
    if (trace_manifest["status"] != "finished" or trace_manifest["rows"] != summary["total_candles"]
            or expected_identity["run_id"] != audit["run_id"]
            or expected_identity["corpus_sha256"] != audit["csv_sha256"]
            or expected_identity["config_version"] != summary["config_version"]
            or expected_identity["config_hash"] != summary["config_hash"]):
        raise ValueError("Recorded bar trace identity differs")
    fields = trace_manifest["feature_schema"]["names"]
    bars = []
    warmup = 0
    trace_hash = hashlib.sha256()
    with trace.open("rb") as stream:
        for line in stream:
            trace_hash.update(line)
            row = json.loads(line)
            for key in ("run_id", "instrument", "timeframe", "corpus_sha256", "config_version", "config_hash"):
                if row[key] != expected_identity[key]:
                    raise ValueError("Mixed identity in recorded bar trace: " + key)
            if row["timestamp_basis"] != "canonical_utc" or row["bar_index"] != len(bars):
                raise ValueError("Recorded bar clock/index differs")
            features = row["features"]
            if features is None:
                if row["phase"] != "WARMUP":
                    raise ValueError("Missing recorded features outside warmup")
                warmup += 1
            elif set(features) != set(fields):
                raise ValueError("Recorded feature schema differs")
            timestamp = row["timestamp"][:19] + "Z"
            if bars and timestamp <= bars[-1][0]:
                raise ValueError("Recorded bars must have unique increasing timestamps")
            bars.append([timestamp, *[row[k] for k in ("open", "high", "low", "close", "volume")],
                         row.get("crt_state_after"), row.get("crt_action"), row.get("crt_reject_reason"),
                         None if features is None else [features[k] for k in fields],
                         row.get("parent_crt_state")])
    if (len(bars) != summary["total_candles"] or len(bars) != trace_manifest["rows"]
            or bars[0][0] != summary["corpus_start"].replace(" ", "T") + "Z"
            or bars[-1][0] != summary["corpus_end"].replace(" ", "T") + "Z"):
        raise ValueError("Recorded bar coverage differs")
    times = {b[0] for b in bars}
    for trade in trades:
        if trade["run_id"] != audit["run_id"] or any(trade[k][:19] + "Z" not in times for k in ("opened_at", "closed_at")):
            raise ValueError("Trade does not belong to recorded bars")
    return dict(id=audit["run_id"], symbol="XAUUSD", timeframe="M15",
                summary=summary, trades=trades, bars=bars, features=fields, warmup=warmup,
                limits=audit["limits"], corpus_sha256=audit["csv_sha256"],
                trace_sha256=trace_hash.hexdigest(), trace=str(trace),
                economic_claims_allowed=False)


def original_snapshot():
    # Repeated rendering must preserve the original published snapshot, not nest selectors.
    content = ARTIFACT.read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="available-runs">(.*?)</script>', content, re.S)
    if match:
        record = next(r for r in json.loads(match[1]) if r["id"].startswith("snapshot:XAUUSD:"))
        marker = "<!-- xau-snapshot-frame -->"
        return record["document"].split(marker)[0]
    return content


def render():
    shared = btc_renderer()
    snapshot = original_snapshot()
    payload = re.search(r"const DATA = (.*?);\s*const M =", snapshot, re.S)
    if payload is None:
        raise ValueError("Original XAU snapshot data missing")
    meta = json.loads(payload[1])["meta"]
    snapshot_id = "snapshot:XAUUSD:M15:" + meta["raw_first"] + ".." + meta["raw_last"]
    snapshot_doc = snapshot + "<!-- xau-snapshot-frame -->"
    run = load_run()
    template = (HERE / "run_view.html").read_text(encoding="utf-8")
    run_doc = template.replace("__RECORDED_RUN__", shared.script_json(run))
    runs = [
        dict(id=snapshot_id, label="Snapshot · XAUUSD · 28 Sep–7 Oct 2026", symbol="XAUUSD",
             route="MT5 snapshot · hindsight studies",
             subtitle=meta["raw_first"] + " → " + meta["raw_last"] + " · " + meta["clock"],
             document=shared.frame_document(snapshot_doc, snapshot_id, hide_header=True, prefix="xau")),
        dict(id=run["id"], label=run["id"] + " · M15 · 3 closed trades", symbol="XAUUSD",
             route="Recorded historical backtest",
             subtitle=run["summary"]["corpus_start"] + " → " + run["summary"]["corpus_end"] + " · UTC",
             document=shared.frame_document(run_doc, run["id"], prefix="xau")),
    ]
    return shared.selector_shell(runs, symbol="XAUUSD", prefix="xau", label="Run details")


def main():
    page = render()
    for path in (HERE / "xau_bar_features.html", ARTIFACT):
        path.write_text(page, encoding="utf-8")
    print("Updated XAUUSD run selector:", ARTIFACT, "bytes", len(page.encode("utf-8")))


if __name__ == "__main__":
    main()

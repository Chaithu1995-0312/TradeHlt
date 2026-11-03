"""Read-only clock bindings and rejected-setup records; never changes trade eligibility."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from data_ingestion.clock_contract import from_utc_scalar, to_utc_scalar

ROOT = Path(__file__).resolve().parents[2]
BINDINGS = ROOT / "configs/data_provenance/archived_run_clocks.json"
REJECTIONS = frozenset({"FILTER_REJECTED", "CONFIRMATION_FAILED", "TRADE_BUILD_REJECTED",
                        "TRADE_ADMISSION_REJECTED"})


@dataclass
class RecordedClock:
    status: str
    basis: str | None = None
    clock: object = None
    note: str = ""

    def describe(self):
        return {"status": self.status, "recorded_basis": self.basis,
                "display_basis": "UTC" if self.status == "RESOLVED" else None,
                "clock_id": getattr(self.clock, "clock_id", None), "note": self.note}

    def convert(self, raw):
        if not raw:
            return raw
        if self.status != "RESOLVED":
            raise ValueError(self.note)
        ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if self.basis == "source":
            ts = to_utc_scalar(ts, self.clock)
        elif ts.tzinfo is not None:
            ts = ts.astimezone(timezone.utc).replace(tzinfo=None)
        return ts.isoformat()

    def event_times(self, canonical_times):
        return [from_utc_scalar(t, self.clock) for t in canonical_times] if self.basis == "source" else canonical_times


def recorded_clock(run, summary, *, corpus_sha=None, bindings_path=None):
    """No timestamp guessing: canonical manifest declaration or exact archival binding."""
    try:
        manifest_path = run.run_dir / "run_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        rid = summary.get("run_id")
        if not rid or manifest.get("run_id") != rid or manifest.get("instrument") != run.instrument:
            raise ValueError("run/manifest identity does not match")
        ssot = manifest.get("corpus", {}).get("ssot", {})
        if ssot.get("timestamp_clock") == "UTC":
            if corpus_sha and ssot.get("corpus_sha256") != corpus_sha:
                raise ValueError("canonical manifest corpus does not match chart candles")
            return RecordedClock("RESOLVED", "UTC", note="Run manifest declares canonical UTC; no source-clock conversion.")
        records = json.loads(Path(bindings_path or BINDINGS).read_text(encoding="utf-8"))["bindings"]
        matches = [b for b in records if b["run_id"] == rid and b["instrument"] == run.instrument]
        if len(matches) != 1:
            raise ValueError("No unique recorded clock declaration for this run")
        binding = matches[0]
        expected = binding["corpus_sha256"]
        if summary.get("dataset_hash") != expected or (corpus_sha and corpus_sha != expected):
            raise ValueError("archival clock binding corpus hash mismatch")
        required = {"run_manifest.json", run.events_path.name, run.trades_path.name}
        if set(binding["files"]) != required:
            raise ValueError("archival clock binding must pin manifest, events and ledger")
        paths = {"run_manifest.json": manifest_path, run.events_path.name:run.events_path,
                 run.trades_path.name:run.trades_path}
        for name, digest in binding["files"].items():
            if Path(name).name != name or hashlib.sha256(paths[name].read_bytes()).hexdigest() != digest:
                raise ValueError("archival clock binding artifact hash mismatch")
        if binding["timestamp_clock"] != "source":
            raise ValueError("unsupported archival clock basis")
        from data_ingestion.clock_registry import load_clocks
        clock = load_clocks()[binding["clock_id"]]
        return RecordedClock("RESOLVED", "source", clock, "Hash-bound archived source timestamps converted through the corpus clock contract.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return RecordedClock("UNAVAILABLE", note=str(exc))


def rejection_evidence(run, clock, *, limit=500):
    """Each row is one recorded refusal event, not an inferred trade or outcome."""
    rows, counts, malformed, total = [], Counter(), 0, 0
    if not run.events_path.exists():
        return {"status": "missing", "rows": [], "reason_counts": {}, "total": 0, "source": str(run.events_path)}
    with run.events_path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError("event is not an object")
                if not isinstance(event.get("event"), str):
                    raise ValueError("event kind is not a string")
            except (ValueError, TypeError):
                malformed += 1
                continue
            if event.get("event") not in REJECTIONS:
                continue
            total += 1
            reason = str(event.get("reason") or "Reason not recorded")
            counts[reason] += 1
            timestamp, clock_error = None, None
            try:
                timestamp = clock.convert(event.get("timestamp"))
            except (ValueError, TypeError) as exc:
                clock_error = str(exc)
            if len(rows) < limit:
                rows.append({"setup_id": f"event-{number}", "event": event["event"], "timestamp": timestamp,
                             "source_timestamp": event.get("timestamp"), "direction": event.get("direction"),
                             "reason": reason, "clock_error": clock_error})
    return {"status": "partial" if malformed else "recorded", "rows": rows,
            "reason_counts": dict(counts), "total": total, "truncated": total > len(rows),
            "malformed_lines": malformed, "source": str(run.events_path),
            "scope": "whole-run recorded refusal events; not all unentered candidates"}

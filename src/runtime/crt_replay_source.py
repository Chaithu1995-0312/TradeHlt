"""Bind explicit recorded founding input and UTC representation to a runner."""
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import json
from pathlib import Path

from config_layer.crt_setup_handover import HandoverError
from data_ingestion.clock_contract import CANONICAL_TIMEZONE
from config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): numbers live in the top-level `backtest_telemetry` section.
_BTT = _tunables("backtest_telemetry", ("gap_reset_modal_min_share", ), consumer="runtime")


_ROOT = Path(__file__).resolve().parents[2]
# Owner ruling 2026-11-21 (five-timeframe study stack, engine on all five): the route admits M15, H1, H4, D1
# and W1. Every timeframe above M15 must be actual bars of that size (checked in require_route_corpus).
SUPPORTED_CRT_REPLAY_TIMEFRAMES = frozenset({"M15", "H1", "H4", "D1", "W1"})


@dataclass(frozen=True)
class RecordedFoundingSource:
    run_dir: Path
    run_id: str
    source_policy_id: str


def require_utc_corpus(corpus):
    if corpus is None:
        raise HandoverError("typed replay requires an admitted corpus")
    provenance = corpus.provenance()
    if (provenance.get("timestamp_clock") != CANONICAL_TIMEZONE
            or provenance.get("authority") != "data_ingestion.corpus_store.load"):
        raise HandoverError("typed replay requires admitted canonical UTC provenance")
    return provenance


def require_route_corpus(corpus, *, instrument, timeframe):
    """Admit only supported declared routes; H1/H4/D1/W1 must be actual bars of that size."""
    provenance = require_utc_corpus(corpus)
    if (timeframe not in SUPPORTED_CRT_REPLAY_TIMEFRAMES
            or provenance.get("instrument") != instrument
            or provenance.get("timeframe") != timeframe
            or provenance.get("corpus_sha256") != corpus.sha256):
        raise HandoverError("typed replay corpus/timeframe identity mismatch")
    if timeframe != "M15":
        from features.calendar_periods import BAR_MINUTES, modal_bar_minutes
        if modal_bar_minutes(corpus.frame()["timestamp"], min_share=_BTT["gap_reset_modal_min_share"]) != BAR_MINUTES[timeframe]:
            raise HandoverError(f"typed {timeframe} replay requires actual {timeframe} bars")
    return provenance


def canonical_replay_candle(candle, corpus):
    """Declare already-canonical naive UTC explicitly; never infer a source clock."""
    require_utc_corpus(corpus)
    ts = candle.timestamp
    if not isinstance(ts, datetime):
        raise HandoverError("invalid typed replay candle timestamp")
    aware = ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)
    return replace(candle, timestamp=aware)


def bind_recorded_source(engine, source, *, corpus, instrument, timeframe):
    from charts.recorded_foundings import load_recorded_foundings
    from governance.run_identity import dataset_hash
    provenance = require_route_corpus(corpus, instrument=instrument, timeframe=timeframe)
    if not isinstance(source, RecordedFoundingSource) or not source.run_id or not source.source_policy_id:
        raise HandoverError("explicit typed source run and policy are required")
    manifest_path = Path(source.run_dir).resolve() / "run_manifest.json"
    try:
        manifest_hash = dataset_hash(manifest_path)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        events_path = Path(manifest["artifacts"]["events"])
        if not events_path.is_absolute():
            events_path = _ROOT / events_path
        events_hash = dataset_hash(events_path)
        result = load_recorded_foundings(source.run_dir, run_id=source.run_id, instrument=instrument,
                                         corpus_sha=corpus.sha256, expected_policy_id=source.source_policy_id,
                                         timeframe=timeframe)
        if (dataset_hash(manifest_path) != manifest_hash or dataset_hash(events_path) != events_hash):
            raise HandoverError("typed source artifacts changed while loading")
        if result.legacy_foundings or not result.entries:
            raise HandoverError("typed replay requires nonempty complete packet evidence; no legacy fallback")
        engine.set_typed_founding_map(result.as_map(), source_policy_id=source.source_policy_id)
    except (OSError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(str(exc)) from exc
    return {"source_run_id": source.run_id, "source_policy_id": source.source_policy_id,
            "source_manifest": str(manifest_path), "source_manifest_sha256": manifest_hash,
            "source_events_sha256": events_hash, "corpus_sha256": corpus.sha256,
            "foundings": len(result.entries), "timestamp_representation": "explicit_utc_from_admitted_corpus"}


def stamp_source_provenance(manifest, provenance):
    """Extend existing metadata maps; never mint or upgrade EFAP identity status."""
    manifest["artifacts"]["typed_founding_source"] = provenance["source_manifest"]
    manifest["run_ids"]["typed_founding_source"] = provenance["source_run_id"]
    for name in ("source_policy_id", "source_manifest_sha256", "source_events_sha256"):
        manifest["fingerprint"]["typed_founding_" + name] = provenance[name]

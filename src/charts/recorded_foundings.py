"""Typed founding evidence from existing run events; never an execution source.

BEGIN_SOFT_CONF is the founding edge. Later trade events may repeat its packet,
but cannot create a new founding. Legacy rows without packets remain explicit.
The historical CSV cache and mode-C execution path are deliberately separate.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from config_layer.crt_construction_inputs import _index, _utc
from runtime.crt_replay_source import SUPPORTED_CRT_REPLAY_TIMEFRAMES
from config_layer.crt_setup_handover import HandoverError, SetupHandover, _encode

_ROOT = Path(__file__).resolve().parents[2]
_PACKET_EVENTS = {"BEGIN_SOFT_CONF", "TRADE_OPENED", "TRADE_CONFIRMED"}


def _time(value):
    parsed = datetime.fromisoformat(value)
    if not _utc(parsed):
        raise HandoverError("recorded founding timestamp must be explicit UTC")
    return parsed


@dataclass(frozen=True)
class RecordedFoundings:
    entries: tuple[tuple[str, SetupHandover], ...]
    legacy_foundings: int
    policy_id: str | None

    def as_map(self) -> dict[str, SetupHandover]:
        """Detached mapping of founding timestamps to immutable packets."""
        return dict(self.entries)

    @property
    def source(self):
        if self.legacy_foundings:
            return f"RECORDED_PARTIAL:typed_foundings={len(self.entries)};legacy_without_packet={self.legacy_foundings}"
        if not self.entries:
            return "NO_TYPED_FOUNDINGS:events contain no recorded strict founding"
        return "RECORDED:typed_foundings/events"


def load_recorded_foundings(run_dir: Path, *, run_id: str, instrument: str,
                            corpus_sha: str, expected_policy_id: str | None = None,
                            timeframe: str = "M15") -> RecordedFoundings:
    """Read integrity-checked evidence; raises on missing/ambiguous provenance.

    This API does not rebuild candles, evaluate geometry or grant mode-C replay
    authority. The manifest binds run/corpus/instrument, not packet authenticity.
    """
    try:
        if (not isinstance(corpus_sha, str) or len(corpus_sha) != 64  # structural: sha256 hex digest length
                or any(c not in "0123456789abcdef" for c in corpus_sha)):
            raise HandoverError("recorded foundings require full corpus hash")
        manifest = json.loads((Path(run_dir) / "run_manifest.json").read_text(encoding="utf-8"))
        ssot = manifest["corpus"]["ssot"]
        if (manifest["run_id"] != run_id or manifest["instrument"] != instrument
                or timeframe not in SUPPORTED_CRT_REPLAY_TIMEFRAMES
                or manifest["timeframe"] != timeframe or ssot["corpus_sha256"] != corpus_sha
                or ssot["instrument"] != instrument or ssot["timeframe"] != timeframe):
            raise HandoverError("recorded founding manifest identity mismatch")
        pointer = manifest["artifacts"]["events"]
        if not isinstance(pointer, str) or not pointer:
            raise HandoverError("missing recorded founding events pointer")
        path = Path(pointer)
        if not path.is_absolute():
            path = _ROOT / path
        entries, by_id = {}, {}
        legacy = 0
        policy_id = config_identity = previous_time = previous_index = None
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                event = json.loads(line)
                if event["run_id"] != run_id:
                    raise HandoverError("mixed run identity in founding events")
                kind = event["event"]
                meta = event.get("metadata", {})
                if not isinstance(meta, dict):
                    raise HandoverError("invalid founding event metadata")
                record = meta.get("construction_handover")
                if record is None:
                    if kind == "BEGIN_SOFT_CONF":
                        legacy += 1
                    continue
                if kind not in _PACKET_EVENTS:
                    raise HandoverError("packet attached to unsupported founding event")
                packet = SetupHandover.from_dict(record)
                payload, locked = record["payload"], record["payload"]["locked"]
                # CRTConfig/packet 1.0 carries no instrument. Instrument binding
                # belongs to the source manifest, not an invented packet field.
                pid = payload["policy_id"]
                if ((expected_policy_id is not None and pid != expected_policy_id)
                        or (policy_id is not None and pid != policy_id)):
                    raise HandoverError("recorded founding policy mismatch")
                policy_id = pid
                config = _encode({"config": locked["config"], "selectors": locked["selectors"]})
                if config_identity is not None and config != config_identity:
                    raise HandoverError("mixed recorded founding execution configuration")
                config_identity = config
                retest = locked["retest"]
                founded_at, event_at = _time(retest["timestamp"]), _time(event["timestamp"])
                index, event_index = retest["index"], event["candle_index"]
                if (not _index(index) or not _index(event_index)
                        or event_at < founded_at or event_index < index):
                    raise HandoverError("invalid recorded founding bar binding")
                key = founded_at.isoformat()
                if kind == "BEGIN_SOFT_CONF":
                    if (event_at != founded_at or event_index != index or key in entries
                            or packet.handover_id in by_id
                            or (previous_time is not None and founded_at <= previous_time)
                            or (previous_index is not None and index <= previous_index)):
                        raise HandoverError("duplicate, unordered or mismatched founding edge")
                    entries[key] = packet
                    by_id[packet.handover_id] = packet
                    previous_time, previous_index = founded_at, index
                elif by_id.get(packet.handover_id) != packet:
                    raise HandoverError("trade packet has no matching prior founding edge")
        return RecordedFoundings(tuple(entries.items()), legacy, policy_id)
    except (OSError, AttributeError, TypeError, ValueError, KeyError) as exc:
        raise HandoverError(f"recorded foundings unavailable: {exc}") from exc


def founding_track(run_dir: Path, *, run_id: str, instrument: str,
                    corpus_sha: str | None, base_ts: list) -> dict:
    """Chart projection of actual founding edges, never a held setup label."""
    try:
        result = load_recorded_foundings(run_dir, run_id=run_id, instrument=instrument,
                                         corpus_sha=corpus_sha)
        by_time = {datetime.fromisoformat(ts).replace(tzinfo=None): packet.handover_id
                   for ts, packet in result.entries}
        ids = [by_time.get((ts.astimezone(timezone.utc) if ts.tzinfo is not None else ts)
                           .replace(tzinfo=None)) for ts in base_ts]
        return {"founding_handover_ids": ids, "founding_source": result.source}
    except HandoverError as exc:
        return {"founding_handover_ids": [None] * len(base_ts),
                "founding_source": f"UNAVAILABLE:{exc}"}


def project_founding_ids(base_bars, ids, htf_bars, timeframe, calendar):
    """Group ALL founding edges in each displayed bucket; never drop inner edges."""
    from charts import chart_series as cs

    def key(ts):
        if timeframe == "M15":
            return ts
        if timeframe in ("H1", "H4", "D1"):
            return cs.bucket_floor(ts, timeframe, calendar)
        return cs.display_key(ts, timeframe, calendar)

    grouped = {}
    for bar, handover_id in zip(base_bars, ids):
        if handover_id is not None:
            grouped.setdefault(key(bar.timestamp), []).append(handover_id)
    return [list(grouped.get(key(bar.timestamp), [])) for bar in htf_bars]

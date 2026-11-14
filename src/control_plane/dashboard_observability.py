"""Read-only dashboard observations. Never infer health or trading performance.

Run lookup is owned by dashboard_api; event counters describe a bounded recorded
sample, not a causal model, forecast, live feed or full-run statistic.
"""
from __future__ import annotations

import io
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.control_plane import dashboard_api


def _file_observation(path: Path, root: Path) -> dict[str, Any]:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        return {"status": "refused", "reason": "artifact escapes repository"}
    relative = str(path.relative_to(root)).replace("\\", "/")
    try:
        stat = path.stat()
        if not path.is_file():
            return {"path": relative, "status": "missing"}
        return {"path": relative, "status": "observed", "bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()}
    except FileNotFoundError:
        return {"path": relative, "status": "missing"}
    except OSError as exc:
        return {"path": relative, "status": "unreadable", "reason": type(exc).__name__}


def _latest_run_source(instrument: str, root: Path) -> dict[str, Any]:
    """Corpus file the latest backtest run recorded in its own run_manifest.json.

    Reads only what the run wrote (``corpus.ssot``); a missing/invalid manifest is
    reported as such, never guessed from files on disk.
    """
    try:
        runs = list(dashboard_api._iter_run_dirs(instrument, root / "results"))
    except (OSError, ValueError) as exc:
        return {"status": "unavailable", "reason": type(exc).__name__}
    if not runs:
        return {"status": "no_run"}
    run = runs[-1]
    base = {"run_id": run.run_id}
    manifest_path = run.run_dir / "run_manifest.json"
    try:
        corpus = json.loads(manifest_path.read_text(encoding="utf-8"))["corpus"]
        ssot = corpus.get("ssot") or {}
        recorded = ssot.get("corpus_path") or ssot.get("requested_path")
        if not isinstance(recorded, str) or not recorded:
            raise KeyError("corpus_path")
    except FileNotFoundError:
        return {**base, "status": "manifest_missing"}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return {**base, "status": "manifest_invalid", "reason": type(exc).__name__}
    candidate = Path(recorded)
    file_obs = _file_observation(candidate if candidate.is_absolute() else root / candidate, root)
    clock = ssot.get("clock") or {}
    return {**base, "status": "recorded", "recorded_path": recorded, "file": file_obs,
            "rows": corpus.get("rows"), "start": corpus.get("start"), "end": corpus.get("end"),
            "corpus_sha256": ssot.get("corpus_sha256"), "clock_id": clock.get("clock_id")}


def system_health(instrument: str, *, root: Path | None = None) -> dict[str, Any]:
    """Current disk observation and source metadata; missing kill state is UNKNOWN."""
    if not re.fullmatch(r"[A-Z0-9_.-]+", instrument):
        raise ValueError("invalid instrument")
    root = (root or dashboard_api.REPO_ROOT).resolve()
    now = datetime.now(timezone.utc).isoformat()
    try:
        disk = shutil.disk_usage(root)
        storage = {"status": "observed", "total_bytes": disk.total,
                   "used_bytes": disk.used, "free_bytes": disk.free}
    except OSError as exc:
        storage = {"status": "unavailable", "reason": type(exc).__name__}
    kill_path = root / "logs" / "kill_switch_state.json"
    kill = _file_observation(kill_path, root)
    if kill["status"] == "observed":
        try:
            raw = json.loads(kill_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or not isinstance(raw.get("tripped"), bool):
                raise ValueError("tripped must be a recorded boolean")
            kill.update(tripped=raw["tripped"], reason=raw.get("trip_reason"),
                        recorded_at=raw.get("trip_ts"))
        except (OSError, ValueError, TypeError) as exc:
            kill.update(status="invalid", reason=type(exc).__name__)
    return {"ok": True, "observed_at": now, "instrument": instrument,
            "storage": storage, "kill_switch": kill,
            "run_source": _latest_run_source(instrument, root),
            "sources": [_file_observation(root / "data" / f"{instrument}_M15.csv", root),
                        _file_observation(root / "data" / "mt5" / f"{instrument}_M15.csv", root)],
            "feed_health": {"status": "not_measured", "reason": "File timestamps do not establish a live market-feed heartbeat."}}


def _event_sample(path: Path, limit: int) -> tuple[list[dict], dict]:
    """Read a bounded tail using stdlib-sized blocks; omit incomplete JSONL writes."""
    if limit < 1:
        raise ValueError("limit must be positive")
    budget = limit * io.DEFAULT_BUFFER_SIZE
    with path.open("rb") as stream:
        end = stream.seek(0, io.SEEK_END)
        pos, read, newlines, pieces = end, 0, 0, []
        while pos > 0 and read < budget and newlines <= limit:
            size = min(io.DEFAULT_BUFFER_SIZE, pos, budget - read)
            pos -= size
            stream.seek(pos)
            chunk = stream.read(size)
            pieces.append(chunk)
            read += len(chunk)
            newlines += chunk.count(b"\n")
    data = b"".join(reversed(pieces))
    lines = data.splitlines()
    if pos > 0 and lines:
        lines.pop(0)  # first line may start before the bounded byte window
    partial = bool(data and not data.endswith(b"\n"))
    if partial and lines:
        lines.pop()
    events, malformed = [], 0
    for line in lines[-limit:]:
        try:
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("event must be an object")
            events.append(value)
        except (ValueError, UnicodeDecodeError):
            malformed += 1
    return events, {"limit": limit, "events": len(events), "bytes_read": read,
                    "file_bytes": end, "window_limited": pos > 0 or len(lines) > limit,
                    "malformed_lines": malformed, "partial_line_ignored": partial}


def run_evidence(instrument: str, run_id: str, limit: int) -> dict[str, Any]:
    """Return recorded events and observed transition counts for one admitted run."""
    if not run_id:
        return {"ok": False, "error": "Select a saved run", "code": "run_required"}
    run = dashboard_api._resolve_run(instrument, run_id)
    if run is None:
        return {"ok": False, "error": "Run does not belong to this instrument", "code": "run_not_found"}
    root = dashboard_api.REPO_ROOT
    observation = _file_observation(run.events_path, root)
    if observation["status"] != "observed":
        return {"ok": True, "instrument": instrument, "run_id": run_id,
                "source": observation, "events": [], "transitions": [], "event_counts": [],
                "scope": "recorded event sample", "sample": {"events": 0},
                "observed_at": datetime.now(timezone.utc).isoformat()}
    try:
        events, sample = _event_sample(run.events_path, limit)
    except OSError as exc:
        return {"ok": False, "error": type(exc).__name__, "code": "source_unreadable"}
    transitions = Counter((e["state_from"], e["state_to"]) for e in events
                          if isinstance(e.get("state_from"), str) and isinstance(e.get("state_to"), str))
    counts = Counter(e.get("event", "Unknown") for e in events if isinstance(e.get("event", "Unknown"), str))
    fields = ("event", "timestamp", "candle_index", "state_from", "state_to",
              "direction", "price", "reason", "run_id", "identity_status")
    return {"ok": True, "instrument": instrument, "run_id": run_id,
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "scope": "recorded event sample", "source": observation, "sample": sample,
            "events": [{k: e.get(k) for k in fields} for e in reversed(events)],
            "transitions": [{"from": a, "to": b, "count": count}
                            for (a, b), count in transitions.most_common()],
            "event_counts": [{"event": event, "count": count} for event, count in counts.most_common()]}


def model_evidence(limit: int) -> dict[str, Any]:
    """Explicit registry lineage and existing audits; never infer a parent."""
    root = dashboard_api.REPO_ROOT
    models, sources = [], []
    for family, filename in (("Gaussian", "gaussian_registry.json"), ("Zone Gate", "zone_gate_registry.json"),
                             ("RR", "rr_registry.json"), ("TradeNet", "tradenet_registry.json")):
        path = root / "models" / filename
        observation = _file_observation(path, root)
        if observation["status"] == "observed":
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    raise ValueError("registry must be an object")
                for key, record in raw.items():
                    if isinstance(record, dict):
                        models.append({"family": family, "version": record.get("version", key),
                                       "active": record.get("active") is True,
                                       "parent_version": record.get("parent_version"),
                                       "instrument": record.get("instrument"), "run_id": record.get("run_id"),
                                       "trained_at": record.get("trained_at"), "metrics": record.get("metrics"),
                                       "source": observation["path"]})
            except (OSError, ValueError) as exc:
                observation.update(status="invalid", reason=type(exc).__name__)
        sources.append(observation)
    audits = {}
    for kind, relative in (("drift", "logs/drift_audit.jsonl"), ("configuration_promotions", "configs/promotion_log.jsonl")):
        path = root / relative
        observation = _file_observation(path, root)
        records, sample = [], {"events": 0}
        if observation["status"] == "observed":
            try:
                records, sample = _event_sample(path, limit)
            except OSError as exc:
                observation.update(status="unreadable", reason=type(exc).__name__)
        audits[kind] = {"source": observation, "sample": sample, "records": list(reversed(records))}
    return {"ok": True, "scope": "global registries and recorded audits",
            "observed_at": datetime.now(timezone.utc).isoformat(), "models": models, "sources": sources, "audits": audits}

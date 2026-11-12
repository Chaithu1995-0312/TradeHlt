"""Read-only Parent CRT ribbons over a saved M15 run."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from charts.chart_series import sha256_file
from config_layer.crt_engine_v2 import Candle
from config_layer.htf_state import HTFStateThresholds
from config_layer.state_identity import PARENT_TIMEFRAME_STATES
from features.calendar_periods import BAR_MINUTES, HOUR_GRID_HOURS, period_key, period_start
from governance.run_identity import CandleFeedIdentity, identity_digest, read_crt_consumer_artifacts
from runtime.parent_crt_feed import ParentCRTFeed

RULES = ("D1", "H4", "H1")
_STATES = frozenset(state.name for state in PARENT_TIMEFRAME_STATES)
_PRODUCER = "runtime.bar_structure_snapshot"
_EVIDENCE_ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError)
_RECORDED_FIELDS = (
    "phase", "parent_timeframe", "parent_enabled", "parent_crt_state", "parent_bias",
    "parent_range_h_ref", "parent_range_l_ref", "parent_closed_this_bar",
    "parent_last_close_ts", "htf_state", "objective_status",
)


def _utc(value):
    stamp = datetime.fromisoformat(value)
    return stamp if stamp.tzinfo is None else stamp.astimezone(timezone.utc).replace(tzinfo=None)


def _iso(stamp):
    return stamp.replace(tzinfo=timezone.utc).isoformat() if stamp is not None else None


def _unavailable(reason):
    return {"state": None, "reason": reason}


def _sample(rule, calendar, state, parent_open, availability, **details):
    key = period_key(parent_open, rule, calendar)
    parent_close = period_start(key + timedelta(hours=HOUR_GRID_HOURS[rule]), rule, calendar)
    return {
        "state": state,
        "period_open": _iso(parent_open),
        "period_close": _iso(parent_close),
        "available_on_bar": _iso(availability),
        "available_at_close": _iso(availability + timedelta(minutes=BAR_MINUTES["M15"]))
        if availability is not None else None,
        **details,
    }


def _local_file(path, root):
    path = path.resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("missing or out-of-root parent trace artifact")
    return path


@lru_cache(maxsize=4)
def _read_trace_rows(path, mtime_ns, size, identity):
    """Cache the small observation projection, excluding feature vectors."""
    rows = {}
    previous_index = -1
    previous_ts = None
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if (any(row.get(key) != value for key, value in identity)
                    or row["emitted_by"] != _PRODUCER or row["timestamp_basis"] != "canonical_utc"):
                raise ValueError("parent trace row identity or clock mismatch")
            stamp, index = _utc(row["timestamp"]), row["bar_index"]
            if (type(index) is not int or index <= previous_index
                    or (previous_ts is not None and stamp <= previous_ts)):
                raise ValueError("parent trace bars are duplicated or out of order")
            bar = Candle(timestamp=stamp, index=index,
                         **{key: row[key] for key in ("open", "high", "low", "close", "volume")})
            rows[stamp] = (bar, {key: row.get(key) for key in _RECORDED_FIELDS})
            previous_index, previous_ts = index, stamp
    return rows


def load_trace(repo_root, summary, manifest, instrument, corpus_sha):
    """Find the sidecar by the canonical writer ID, never by folder display ID."""
    try:
        run_id = summary["run_id"]
        if (not isinstance(run_id, str) or run_id in {"", ".", ".."}
                or any(not (char.isascii() and (char.isalnum() or char in "._-")) for char in run_id)
                or manifest["run_id"] != run_id or manifest["instrument"] != instrument
                or manifest["timeframe"] != "M15" or summary["dataset_hash"] != corpus_sha
                or not isinstance(corpus_sha, str) or len(corpus_sha) != 64
                or not summary.get("config_version") or not summary.get("config_hash")):
            raise ValueError("parent trace requires a run-bound M15 identity")
        root = repo_root / "logs" / "bar_structure"
        directory = root / run_id
        path = _local_file(directory / "manifest.json", root)
        meta = json.loads(path.read_text(encoding="utf-8"))
        identity = {
            "run_id": run_id, "instrument": instrument, "timeframe": "M15",
            "corpus_sha256": corpus_sha, "config_version": summary["config_version"],
            "config_hash": summary["config_hash"],
        }
        if (meta["emitted_by"] != _PRODUCER or meta["status"] != "finished"
                or any(meta["identity"].get(key) != value for key, value in identity.items())):
            raise ValueError("parent trace manifest identity or completion mismatch")
        config = meta["config"]
        if config["version"] != identity["config_version"] or config["config_hash"] != identity["config_hash"]:
            raise ValueError("parent trace configuration mismatch")
        parent = config["parent_crt"]
        if type(parent["enabled"]) is not bool:
            raise ValueError("parent trace has an invalid feed flag")
    except _EVIDENCE_ERRORS as exc:
        return None, f"Parent trace unavailable: {exc}"

    # Retain verified config metadata when the observation file is missing. The
    # reconstruction can still proceed independently over a verified candle source.
    try:
        if meta["jsonl"] != f"{instrument}_bar_structure.jsonl":
            raise ValueError("unexpected parent trace artifact name")
        rows_path = _local_file(directory / meta["jsonl"], directory)
        info = rows_path.stat()
        rows = _read_trace_rows(rows_path, info.st_mtime_ns, info.st_size, tuple(identity.items()))
        if len(rows) != meta["rows"]:
            raise ValueError("parent trace row count mismatch")
        return (parent, rows), None
    except _EVIDENCE_ERRORS as exc:
        return (parent, {}), f"Parent trace rows unavailable: {exc}"


def _read_sealed_source(path, manifest, expected):
    """Parse verified run bytes with its pinned clock, without a global declaration."""
    from data_ingestion.clock_registry import load_clocks
    from data_ingestion.corpus_store import AdmittedCorpus
    from runtime.backtest_v2 import CandleLoader

    source = manifest["corpus"]["ssot"]
    clock_pin = source["clock"]
    clock = load_clocks()[clock_pin["clock_id"]]
    if clock.describe() != {key: value for key, value in clock_pin.items() if key != "origin"}:
        raise ValueError("saved source clock definition differs from the configured clock")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected["corpus_sha256"]:
        raise ValueError("saved source bytes differ from the sealed corpus")
    # Detached chart view only. Its canonical candles must match the full run
    # fingerprint before any view escapes this helper's caller.
    corpus = AdmittedCorpus(
        dataset_id=source.get("dataset_id"), bound=False, sha256=expected["corpus_sha256"],
        path=str(path), requested_path=str(path), rewritten=False,
        instrument=manifest["instrument"], timeframe="M15", n_rows=expected["rows"],
        start=expected["start"], end=expected["end"], sequence_checked=False,
        data=data, clock=clock, clock_origin="in_process",
    )
    return list(CandleLoader.from_admitted_corpus(corpus).stream())


def archived_candles(path, manifest, trace, repo_root, expected_sha):
    """Recover the exact sealed candle stream for a process-local saved corpus.

    This is a saved-run chart fallback. It does not admit the corpus in another
    process or accept the trace's OHLCV without the independent run feed seal.
    """
    ssot = manifest["corpus"]["ssot"]
    if (ssot["timestamp_clock"] != "UTC" or ssot["clock"]["origin"] != "in_process"
            or sha256_file(path) != expected_sha):
        raise ValueError("no verified canonical candle snapshot for this run")
    evidence = read_crt_consumer_artifacts(
        manifest, root=repo_root, run_id=manifest["run_id"], corpus_sha=expected_sha,
    )
    if evidence["identity_evidence"] != "BOUND_VERIFIED":
        raise ValueError("saved candle snapshot requires a verified CRT feed seal")
    expected = evidence["identity"].crt_run_binding["feed"]
    rows = trace[1] if trace is not None else {}
    if len(rows) == expected["rows"]:
        bars = [bar for bar, _row in rows.values()]
    else:
        bars = _read_sealed_source(path, manifest, expected)
    feed = CandleFeedIdentity(bars, corpus_sha256=expected_sha, rows=expected["rows"])
    for index, bar in enumerate(bars):
        if bar.index != index:
            raise ValueError("saved candle snapshot has missing bars")
        feed.admit(bar)
    if feed.finish() != expected:
        raise ValueError("saved candle snapshot differs from the sealed stream")
    return bars


def _recorded(bars, rule, rows, calendar):
    samples = {}
    last_open, availability = None, None
    for i, bar in enumerate(bars):
        stamp = bar.timestamp
        record = rows.get(stamp)
        if record is None:
            samples[stamp] = _unavailable("No recorded parent observation on this bar")
            continue
        recorded_bar, row = record
        if (recorded_bar.index != i
                or any(getattr(recorded_bar, name) != getattr(bar, name)
                       for name in ("open", "high", "low", "close", "volume"))):
            raise ValueError("parent trace candle does not match this run's corpus")
        if row["phase"] == "WARMUP":
            samples[stamp] = _unavailable("Parent state was not recorded during warmup")
            continue
        state = row["parent_crt_state"]
        if row["parent_enabled"] is not True or row["parent_timeframe"] != rule or state not in _STATES:
            raise ValueError("invalid recorded parent timeframe or state")
        if not row["parent_last_close_ts"]:
            samples[stamp] = _unavailable("Awaiting first closed parent")
            continue
        parent_open = _utc(row["parent_last_close_ts"])
        if period_key(parent_open, rule, calendar) >= period_key(stamp, rule, calendar):
            raise ValueError("parent trace refers to an unclosed parent")
        if row["parent_closed_this_bar"] is True:
            availability = stamp
        elif parent_open != last_open:
            availability = None
        last_open = parent_open
        samples[stamp] = _sample(
            rule, calendar, state, parent_open, availability, bias=row["parent_bias"],
            range_high=row["parent_range_h_ref"], range_low=row["parent_range_l_ref"],
            htf_state=row["htf_state"], objective=row["objective_status"],
        )
    return samples


def _reconstruct(bars, rule, thresholds, calendar):
    feed = ParentCRTFeed(rule, thresholds, calendar, log_transitions=False)
    current = _unavailable("Awaiting first closed parent")
    samples = {}
    for bar in bars:
        stamp = bar.timestamp
        if feed.push(bar):
            sweep, rng = feed.track.sweep, feed.track.range
            current = _sample(
                rule, calendar, feed.state.name, feed.last_parent_open, stamp,
                bias=feed.bias.name, range_high=rng.h_ref, range_low=rng.l_ref,
                swept_side={"SHORT": "HIGH", "LONG": "LOW"}.get(sweep.direction.name) if sweep else None,
                sweep_price=sweep.price if sweep else None, htf_state=feed.htf_state.name,
                objective=feed.objective.status.name,
            )
        samples[stamp] = current
    return samples


def _project(samples, run_bars, displayed, timeframe, calendar, reason):
    by_bucket = {}
    previous_state = None
    for bar in run_bars:
        stamp = bar.timestamp
        key = stamp if timeframe == "M15" else period_key(stamp, timeframe, calendar)
        sample = samples.get(stamp) or _unavailable(reason or "Parent observation unavailable")
        state = sample["state"]
        previous_count = by_bucket.get(key, {}).get("transitions", 0)
        changed = previous_state is not None and state is not None and state != previous_state
        by_bucket[key] = {**sample, "observed_on_bar": _iso(stamp),
                          "transitions": previous_count + int(changed)}
        previous_state = state
    return [
        by_bucket.get(bar.timestamp if timeframe == "M15" else period_key(bar.timestamp, timeframe, calendar),
                      _unavailable(reason or "Outside the verified run window"))
        for bar in displayed
    ]


@lru_cache(maxsize=1)
def _implementation_id():
    source = Path(__file__).resolve().parents[1]
    return identity_digest({
        name: sha256_file(source / name) for name in (
            "charts/parent_crt_overlay.py", "runtime/parent_crt_feed.py",
            "config_layer/parent_crt.py", "config_layer/htf_state.py",
            "features/parent_candle.py", "features/calendar_periods.py",
            "features/market_calendar.py", "structure/predicates.py",
        )
    })


def build_tracks(base, displayed, timeframe, calendar, manifest, trace, trace_error):
    """Use the exact walked prefix. Display clipping never restarts a feed."""
    try:
        start = _utc(manifest["corpus"]["start"])
        end = _utc(manifest["corpus"]["end"])
        run_bars = [bar for bar in base if start <= bar.timestamp <= end]
        if (not run_bars or len(run_bars) != manifest["corpus"]["rows"]
                or run_bars[0].timestamp != start or run_bars[-1].timestamp != end
                or manifest["corpus"]["ssot"]["timestamp_clock"] != "UTC"):
            raise ValueError("the full UTC run window is not available")
    except _EVIDENCE_ERRORS as exc:
        return {"tracks": [], "reason": f"Parent CRT tracks unavailable: {exc}"}
    if trace is None:
        return {"tracks": [], "reason": trace_error}

    parent, rows = trace
    active = parent["timeframe"] if parent["enabled"] else None
    tracks = []
    for rule in RULES:
        if rule == active:
            samples, error = {}, trace_error
            if not error:
                try:
                    samples = _recorded(run_bars, rule, rows, calendar)
                except _EVIDENCE_ERRORS as exc:
                    error = f"Recorded parent unavailable: {exc}"
            tracks.append({
                "timeframe": rule, "source": "recorded", "used_by_run": True,
                "reason": error, "samples": _project(samples, run_bars, displayed, timeframe, calendar, error),
            })
            if not error and samples.keys() <= rows.keys():
                continue
        samples, error = {}, None
        try:
            thresholds = HTFStateThresholds(**parent["htf_state"])
            samples = _reconstruct(run_bars, rule, thresholds, calendar)
        except _EVIDENCE_ERRORS as exc:
            error = f"Reconstruction unavailable: {exc}"
        tracks.append({
            "timeframe": rule, "source": "reconstructed", "used_by_run": False, "reason": error,
            "samples": _project(samples, run_bars, displayed, timeframe, calendar, error),
        })
    return {
        "tracks": tracks,
        "reason": ("Parent feed was disabled in this run" if not parent["enabled"] else
                   f"Run used {active}, outside the D1/H4/H1 chart projection" if active not in RULES else None),
        "provenance": {
            "calendar": calendar.name, "calendar_sha256": identity_digest(asdict(calendar)),
            "parent_config_sha256": identity_digest(parent),
            "implementation_sha256": _implementation_id(),
        },
    }

"""chart_api.py — read-only payload builder for the dashboard's Trade Chart tab.

Pure orchestration: every decision lives in the already-governed libraries this module
composes (`charts.chart_series`, `charts.crt_overlay`, `charts.resolver_overlay`,
`data_ingestion.dataset_integrity`, `control_plane.dashboard_api._resolve_run`). No new
authority is created here — CLAUDE.md §6.5: descriptive/UI only, no economic claim, no G001.

Every failure mode fails CLOSED and VISIBLY (the F-079/F-083/F-085 silent-gap class): a
missing run, an unbound corpus, a corpus/run mismatch, or a missing resolver cache all
return an explicit status string next to the data rather than an empty/successful-looking
payload.
"""
from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from charts import chart_series as cs
from charts import crt_overlay as co
from charts import parent_crt_overlay as parent_crt

log = logging.getLogger("charts.chart_api")

# `control_plane.dashboard_api` is imported LAZILY (inside `chart_payload`, not here), same
# discipline `crt_overlay.py` uses for `config_layer.production_config` / `runtime.backtest_v2`:
# `src/control_plane/__init__.py` eagerly imports `server`, and `server` imports THIS module
# at top level -- a module-level import here would close a circular-import loop
# (control_plane -> server -> chart_api -> control_plane) the moment this module loads.

MAX_LIMIT = 5000
DEFAULT_LIMIT = 1500

# One corpus resident per (path, mtime, size) — a 47k-row XAUUSD load is not cheap enough
# to repeat per request. Bounded: dashboards touch a handful of instruments in a session.
_CANDLE_CACHE: dict[tuple, list] = {}
_INTEGRITY_CACHE: dict[tuple, dict] = {}
_CACHE_MAX_ENTRIES = 8

_STATE_EVENT_KINDS = ("SWEEP", "DISPLACEMENT", "RETEST", "EXECUTION", "RESET")
_PARENT_REJECTION_REASONS = ("Against parent-timeframe bias (", "Against parent-timeframe objective (")


def _corpus_path(instrument: str) -> Path:
    return Path("data") / "mt5" / f"{instrument}_M15.csv"


def _saved_chart_corpus(run, summary: dict, manifest: dict, repo_root: Path) -> tuple[Path, str | None]:
    """Resolve the run's declared M15 source. Older runs may lack a path."""
    corpus = manifest.get("corpus")
    ssot = corpus.get("ssot") if isinstance(corpus, dict) else None
    if not isinstance(ssot, dict) or "corpus_path" not in ssot:
        return _corpus_path(run.instrument), None
    digest = ssot.get("corpus_sha256")
    path = ssot["corpus_path"]
    if (not summary.get("run_id") or manifest.get("run_id") != summary["run_id"]
            or manifest.get("instrument") != run.instrument or ssot.get("instrument") != run.instrument
            or not isinstance(digest, str) or not digest or summary.get("dataset_hash") != digest):
        raise ValueError("saved run and chart corpus identities do not match")
    if ssot.get("timeframe") != "M15":
        raise ValueError("saved run corpus is not an M15 chart source")
    if not isinstance(path, str) or not path.strip():
        raise ValueError("saved run corpus path is invalid")
    # Allowed roots: data/ (shared corpora) and results/ (study runs write their window
    # corpus under results/studies/<id>/inputs/). The digest is re-checked against the
    # loaded candles in chart_payload, so a wrong file still fails closed.
    allowed_roots = tuple((repo_root / name).resolve() for name in ("data", "results"))
    candidate = repo_root / path
    if not any(candidate.is_relative_to(root) for root in allowed_roots):
        raise ValueError("saved run corpus is outside the repository data/results directories")
    candidate = candidate.resolve()
    if (not any(candidate.is_relative_to(root) for root in allowed_roots)
            or candidate.suffix.lower() != ".csv" or not candidate.is_file()):
        raise ValueError("saved run corpus is unavailable or outside the repository data/results directories")
    return candidate, digest


def _cache_key(path: Path) -> Optional[tuple]:
    try:
        st = path.stat()
    except OSError:
        return None
    return (str(path), st.st_mtime_ns, st.st_size)


def _load_base_cached(path: Path, instrument: str) -> tuple[list, Optional[str]]:
    """Load the base M15 corpus once per (path, mtime, size). Returns (bars, error)."""
    key = _cache_key(path)
    if key is None:
        return [], f"corpus not found: {path}"
    if key in _CANDLE_CACHE:
        return _CANDLE_CACHE[key], None
    try:
        bars = cs.load_base_candles(path, instrument)
    except Exception as exc:                                       # noqa: BLE001
        return [], f"corpus load failed ({type(exc).__name__}: {exc})"
    if len(_CANDLE_CACHE) >= _CACHE_MAX_ENTRIES:
        _CANDLE_CACHE.pop(next(iter(_CANDLE_CACHE)))
    _CANDLE_CACHE[key] = bars
    return bars, None


_SAVED_RUN_PATH_NOTE = (
    "Path/filename rule skipped: saved-run corpus identity is verified by its recorded sha256."
)


def _integrity_cached(path: Path, instrument: str, saved_run_verified: bool = False) -> dict:
    """`saved_run_verified`: the file's sha256 already matched the run's recorded corpus.
    Then only the path/filename rule is skipped (study runs keep their window corpus
    under results/ with a non-canonical name); every data check still runs, at M15
    (the timeframe `_saved_chart_corpus` confirmed)."""
    key = _cache_key(path)
    if key is None:
        return {"decision": "REJECT", "hard_failures": [f"corpus not found: {path}"],
                "warnings": [], "missing_pct": None}
    key = (*key, saved_run_verified)
    if key in _INTEGRITY_CACHE:
        return _INTEGRITY_CACHE[key]
    try:
        from data_ingestion.dataset_integrity import validate_dataset
        if saved_run_verified:
            report = validate_dataset(
                str(path), instrument=instrument, bar_minutes=15, write_report=False,
                raise_on_fail=False, cfg_override={"enforce_path_consistency": False},
            )
            report = {**report, "warnings": [*report.get("warnings", []), _SAVED_RUN_PATH_NOTE]}
        else:
            report = validate_dataset(
                str(path), instrument=instrument, write_report=False, raise_on_fail=False,
            )
    except Exception as exc:                                       # noqa: BLE001
        report = {"decision": "WARN", "hard_failures": [],
                  "warnings": [f"integrity check failed to run ({type(exc).__name__}: {exc})"],
                  "missing_pct": None}
    if len(_INTEGRITY_CACHE) >= _CACHE_MAX_ENTRIES:
        _INTEGRITY_CACHE.pop(next(iter(_INTEGRITY_CACHE)))
    _INTEGRITY_CACHE[key] = report
    return report


def _find_gap_bands(bars: list, bar_minutes: float = 15.0, factor: float = 2.5) -> list[dict]:
    """Consecutive-bar gaps wider than `factor`x the base cadence — a description for the
    chart to shade, not a re-implementation of the dataset_integrity gap classifier (which
    reports counts/pct, not windows)."""
    out: list[dict] = []
    if len(bars) < 2:
        return out
    threshold = bar_minutes * factor * 60.0
    for i in range(1, len(bars)):
        delta = (bars[i].timestamp - bars[i - 1].timestamp).total_seconds()
        if delta > threshold:
            out.append({
                "from": bars[i - 1].timestamp.isoformat(),
                "to": bars[i].timestamp.isoformat(),
                "span_minutes": round(delta / 60.0, 1),
            })
    return out


def _gap_bands_for(bars: list, timeframe: str) -> list[dict]:
    """Gap bands at the displayed timeframe's own cadence. Calendar timeframes without a
    fixed bar length (MN1) get none."""
    from data_ingestion.dataset_integrity import _TF_MINUTES
    bar_minutes = _TF_MINUTES.get(timeframe.upper())
    return _find_gap_bands(bars, bar_minutes=bar_minutes) if bar_minutes else []


def _parse_iso(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    try:
        from features.market_calendar import UTC_CALENDAR
        return UTC_CALENDAR.wall(datetime.fromisoformat(raw))
    except ValueError:
        return None


def _read_trades(trades_path: Path, instrument: str,
                  start: Optional[datetime], end: Optional[datetime], normalize=None) -> list[dict]:
    if not trades_path.exists():
        return []
    out: list[dict] = []
    with open(trades_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            source_open, source_close = row.get("opened_at"), row.get("closed_at")
            if normalize:
                row["opened_at"] = normalize(source_open)
                row["closed_at"] = normalize(source_close)
            opened = _parse_iso(row.get("opened_at"))
            if opened is None:
                continue
            if start is not None and opened < start:
                continue
            if end is not None and opened > end:
                continue
            out.append({
                "trade_id":    row.get("trade_id"),
                "source_opened_at": source_open,
                "source_closed_at": source_close,
                "direction":   row.get("direction"),
                "opened_at":   row.get("opened_at"),
                "closed_at":   row.get("closed_at"),
                "entry_fill":  _safe_float(row.get("entry_fill")),
                "sl":          _safe_float(row.get("sl")),
                "tp1":         _safe_float(row.get("tp1")),
                "tp2":         _safe_float(row.get("tp2")),
                "exit_fill":   _safe_float(row.get("exit_fill")),
                "exit_reason": row.get("exit_reason"),
                "pnl_rr_net":  _safe_float(row.get("pnl_rr_net")),
            })
    return out


def _safe_float(v: Any) -> Optional[float]:
    if v in (None, ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _read_event_pins(events_path: Path,
                      start: Optional[datetime], end: Optional[datetime], normalize=None) -> list[dict]:
    if not events_path.exists():
        return []
    out: list[dict] = []
    with open(events_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or not any(k in line for k in (*_STATE_EVENT_KINDS, "FILTER_REJECTED")):
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind, reason = rec.get("event"), rec.get("reason")
            parent_rejection = (kind == "FILTER_REJECTED" and isinstance(reason, str)
                                and reason.startswith(_PARENT_REJECTION_REASONS))
            if kind not in _STATE_EVENT_KINDS and not parent_rejection:
                continue
            source_timestamp = rec.get("timestamp")
            if normalize:
                rec["timestamp"] = normalize(source_timestamp)
            ts = _parse_iso(rec.get("timestamp"))
            if ts is None:
                continue
            if start is not None and ts < start:
                continue
            if end is not None and ts > end:
                continue
            out.append({
                "event":     rec.get("event"),
                "source_timestamp": source_timestamp,
                "timestamp": rec.get("timestamp"),
                "direction": rec.get("direction"),
                "price":     rec.get("price"),
                "reason":    reason,
                **({"parent_rejection": True} if parent_rejection else {}),
            })
    return out


RESOLVER_UNAVAILABLE_FALLBACK = "UNAVAILABLE"


def _resolver_states_full(instrument: str, corpus_sha: Optional[str],
                           base_ts: list) -> tuple[list[str], str, int]:
    """Per-base-bar resolver states (aligned to `base_ts`) plus source + transition count.

    Serves a precomputed cache ONLY if it matches this exact corpus sha256 — never computed
    in-request (a multi-minute FeaturePipeline + resolver pass). Degrades to an all-
    UNAVAILABLE track on any miss, matching `charts.crt_overlay`'s discipline.
    """
    try:
        from charts.resolver_overlay import load_cached_track
    except Exception as exc:                                       # noqa: BLE001
        return ([RESOLVER_UNAVAILABLE_FALLBACK] * len(base_ts),
                f"UNAVAILABLE:resolver_overlay import failed ({exc})", 0)

    result = load_cached_track(instrument, corpus_sha, base_ts)
    return (result.states, result.source, result.transitions)


def _lifecycle_full(run_dir: Path, base_ts: list) -> tuple[list[str], list[str], str]:
    """Per-base-bar (state, owner) from THIS run's `lifecycle_track.csv` (P1 composed track).

    Read-only: the file is written offline by `build_resolver_overlay.py --compose-run`;
    never composed in-request. Bars the file does not cover read UNAVAILABLE; a run without
    the file is an explicit UNAVAILABLE source, not an empty success.
    """
    from charts.resolver_overlay import LIFECYCLE_FILE

    n = len(base_ts)
    path = run_dir / LIFECYCLE_FILE
    if not path.exists():
        return ([RESOLVER_UNAVAILABLE_FALLBACK] * n, [RESOLVER_UNAVAILABLE_FALLBACK] * n,
                "UNAVAILABLE:no lifecycle_track.csv for this run "
                "(build_resolver_overlay.py --compose-run)")
    by_ts: dict[str, tuple[str, str]] = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                by_ts[row["timestamp"]] = (row["state"], row["owner"])
    except Exception as exc:                                       # noqa: BLE001
        return ([RESOLVER_UNAVAILABLE_FALLBACK] * n, [RESOLVER_UNAVAILABLE_FALLBACK] * n,
                f"UNAVAILABLE:lifecycle_track.csv unreadable ({exc})")
    miss = (RESOLVER_UNAVAILABLE_FALLBACK, RESOLVER_UNAVAILABLE_FALLBACK)
    pairs = [by_ts.get(ts.isoformat(), miss) for ts in base_ts]
    covered = sum(1 for p in pairs if p is not miss)
    return ([p[0] for p in pairs], [p[1] for p in pairs],
            f"RESOLVED:{LIFECYCLE_FILE} ({covered} bars)")


def chart_payload(
    instrument: str,
    run_id: Optional[str],
    timeframe: str = "M15",
    limit: int = DEFAULT_LIMIT,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> dict:
    instrument = (instrument or "").upper()
    timeframe = (timeframe or "M15").upper()
    limit = max(1, min(int(limit or DEFAULT_LIMIT), MAX_LIMIT))

    if timeframe not in cs.TIMEFRAMES:
        return {"ok": False, "instrument": instrument, "run_id": run_id,
                "error": f"unsupported timeframe {timeframe!r} (expected {list(cs.TIMEFRAMES)})"}

    from control_plane import dashboard_api as dash
    run = dash._resolve_run(instrument, run_id)
    if run is None:
        return {"ok": False, "instrument": instrument, "run_id": run_id,
                "error": "no backtest run found for this instrument/run_id"}

    # G4 (2026-09-10): pull THIS run's own recorded config provenance from its
    # summary.json so the legend can't imply the CURRENT active config governs states
    # an archived run actually produced under a different one.
    run_summary = dash._read_json(run.summary_path)
    run_summary = run_summary if isinstance(run_summary, dict) else {}
    manifest = dash._read_json(run.run_dir / "run_manifest.json")
    manifest = manifest if isinstance(manifest, dict) else {}
    try:
        corpus_path, expected_sha = _saved_chart_corpus(
            run, run_summary, manifest, dash.REPO_ROOT,
        )
    except (ValueError, OSError, RuntimeError) as exc:
        return {"ok": False, "instrument": instrument, "run_id": run.run_id, "error": str(exc)}

    config_pin = cs.build_config_pin(
        instrument, corpus_path,
        run_config_version=run_summary.get("config_version"),
        run_htf_clock_basis=run_summary.get("htf_clock_basis"),
        run_htf_candles_per_range=run_summary.get("htf_candles_per_range"),
    )
    corpus_sha = config_pin.get("corpus_sha256")
    trace, trace_error = parent_crt.load_trace(
        dash.REPO_ROOT, run_summary, manifest, instrument, expected_sha or corpus_sha,
    )
    archived_bars = None
    ssot = manifest["corpus"]["ssot"] if expected_sha else {}
    saved_clock = ssot.get("clock")
    if (expected_sha and isinstance(corpus_sha, str) and corpus_sha.startswith("UNRESOLVED:")
            and isinstance(saved_clock, dict) and saved_clock.get("origin") == "in_process"):
        try:
            archived_bars = parent_crt.archived_candles(
                corpus_path, manifest, trace, dash.REPO_ROOT, expected_sha,
            )
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
            return {"ok": False, "instrument": instrument, "run_id": run.run_id,
                    "error": f"saved run candle snapshot unavailable: {exc}"}
        corpus_sha = expected_sha
        config_pin.update(corpus_sha256=corpus_sha, dataset_id=ssot.get("dataset_id"),
                          clock_id=ssot["clock"]["clock_id"], candle_source="sealed_run_snapshot")
    if expected_sha is not None and corpus_sha != expected_sha:
        return {"ok": False, "instrument": instrument, "run_id": run.run_id,
                "error": "saved run corpus hash does not match the chart candle source"}
    if archived_bars is not None:
        integrity = {"decision": "UNAVAILABLE",
                     "warnings": ["Fresh source-clock validation is unavailable. The chart uses the sealed UTC run snapshot."]}
        base_bars, load_err = archived_bars, None
    else:
        # Reaching here with expected_sha set means corpus_sha == expected_sha (checked above).
        integrity = _integrity_cached(corpus_path, instrument, expected_sha is not None)
        base_bars, load_err = _load_base_cached(corpus_path, instrument)
    if load_err:
        return {"ok": False, "instrument": instrument, "run_id": run.run_id,
                "error": load_err, "integrity": integrity}

    base_ts = [c.timestamp for c in base_bars]
    from charts.recorded_run_evidence import recorded_clock
    clock = recorded_clock(run, run_summary, corpus_sha=corpus_sha)
    event_base_ts = clock.event_times(base_ts) if clock.status == "RESOLVED" else base_ts

    start_dt = _parse_iso(start)
    end_dt = _parse_iso(end)

    # Engine (spine) CRT track from THIS run's own events.jsonl — never a fresh spine run.
    engine_track = co.track_from_events(run.events_path, event_base_ts, run.run_id) \
        if run.events_path.exists() and clock.status == "RESOLVED" else co.unavailable(
            f"recorded clock unavailable: {clock.note}" if run.events_path.exists() else "no events.jsonl for this run", len(base_ts))

    resolver_states_full, resolver_source, resolver_transitions = _resolver_states_full(
        instrument, corpus_sha, base_ts,
    )

    from features.market_calendar import calendar_for_instrument
    _cal = calendar_for_instrument(instrument)     # market calendar of the INSTRUMENT, not the broker
    htf_bars = cs.to_timeframe(base_bars, timeframe, _cal)
    engine_htf_states = cs.downsample_states(base_bars, engine_track.states, htf_bars, timeframe, _cal)
    resolver_htf_states = cs.downsample_states(base_bars, resolver_states_full, htf_bars, timeframe, _cal)
    # P1 composed track (owner per bar). Same causal downsample as the two ribbons above:
    # a higher-timeframe bucket shows the state AND owner of its last M15 child.
    lc_states_full, lc_owners_full, lc_source = _lifecycle_full(run.run_dir, event_base_ts)
    lc_htf_states = cs.downsample_states(base_bars, lc_states_full, htf_bars, timeframe, _cal)
    lc_htf_owners = cs.downsample_states(base_bars, lc_owners_full, htf_bars, timeframe, _cal)

    # B5c: recorded shared steps, separate from historical resolver/lifecycle.
    # `run.run_id` is the dashboard's results-relative id (a nested run is
    # "<subdir>/<run folder>"); the recorded artifacts carry the run's OWN id from its
    # manifest, so identity is checked against that, never against the folder path.
    own_run_id = manifest.get("run_id") if isinstance(manifest.get("run_id"), str) else run.run_id
    from charts.shared_construction_overlay import load_shared_track
    shared = load_shared_track(run.run_dir, run_id=own_run_id, instrument=instrument,
                               corpus_sha=corpus_sha, base_ts=base_ts)
    shared_htf = {key: cs.downsample_states(base_bars, shared[key], htf_bars, timeframe, _cal)
                  for key in ("states", "statuses", "handover_ids")}
    from charts.recorded_foundings import founding_track, project_founding_ids
    foundings = founding_track(run.run_dir, run_id=own_run_id, instrument=instrument,
                                corpus_sha=corpus_sha, base_ts=base_ts)
    founding_htf = project_founding_ids(base_bars, foundings["founding_handover_ids"],
                                        htf_bars, timeframe, _cal)

    # Window: default the tail `limit` bars; start/end override. One shared index list keeps
    # bars / engine states / resolver states aligned regardless of which branch is taken.
    if start_dt is not None or end_dt is not None:
        windowed_bars, idx = cs.slice_window(htf_bars, start_dt, end_dt)
    else:
        # Default: the tail `limit` bars of THIS run's own walked window (summary
        # corpus_start..corpus_end), so a slice run opens on its own bars. A full-corpus run
        # walked the whole file, so its default view is unchanged (the corpus tail).
        raw_start = run_summary.get("corpus_start")
        raw_end = run_summary.get("corpus_end")
        run_start = _parse_iso(clock.convert(raw_start) if clock.status == "RESOLVED" else raw_start)
        run_end = _parse_iso(clock.convert(raw_end) if clock.status == "RESOLVED" else raw_end)
        if run_start is not None and run_end is not None:
            _, run_idx = cs.slice_window(htf_bars, run_start, run_end)
        else:
            run_idx = list(range(len(htf_bars)))
        idx = run_idx[-limit:]
        windowed_bars = [htf_bars[i] for i in idx]
    windowed_engine_states = [engine_htf_states[i] for i in idx]
    windowed_resolver_states = [resolver_htf_states[i] for i in idx]

    win_start = windowed_bars[0].timestamp if windowed_bars else None
    win_end = windowed_bars[-1].timestamp if windowed_bars else None

    # `crt_aliasing` compares base-bar density to CRT dwell WITHIN the rendered window —
    # scoping `base_bars`/`base_transitions` to the full corpus here (instead of the base
    # bars this window actually spans) inflates bars-per-bucket by corpus_len/window_len and
    # falsely flags even M15 (window == base cadence) as ALIASED.
    base_window_bars, base_window_idx = cs.slice_window(base_bars, win_start, win_end)
    base_window_transitions = sum(
        1 for i in range(1, len(base_window_idx))
        if engine_track.states[base_window_idx[i]] != engine_track.states[base_window_idx[i] - 1]
    )

    series = cs.ChartSeries(
        instrument=instrument, timeframe=timeframe, bars=windowed_bars,
        crt_state=windowed_engine_states, crt_state_source=engine_track.source,
        config_pin=config_pin,
        base_bars=len(base_window_bars), base_transitions=base_window_transitions,
    )

    bars_payload = [{
        "time": c.timestamp.isoformat(), "open": c.open, "high": c.high,
        "low": c.low, "close": c.close, "volume": c.volume,
    } for c in windowed_bars]

    return {
        "ok": True,
        "instrument": instrument,
        "run_id": run.run_id,
        "timeframe": timeframe,
        "bars": bars_payload,
        "crt_state": {
            "engine": {
                "states": windowed_engine_states,
                "source": engine_track.source,
                "transitions": engine_track.transitions,
            },
            "resolver": {
                "states": windowed_resolver_states,
                "source": resolver_source,
                "transitions": resolver_transitions,
            },
            # Composed view (P1): resolver formation, engine approval/trade; never merged
            # into either track above.
            "lifecycle": {
                "states": [lc_htf_states[i] for i in idx],
                "owners": [lc_htf_owners[i] for i in idx],
                "source": lc_source,
            },
            "shared_construction": {
                **{key: [values[i] for i in idx] for key, values in shared_htf.items()},
                "source": shared["source"],
                "identity_evidence": shared["identity_evidence"],
                "founding_handover_ids": [founding_htf[i] for i in idx],
                "founding_source": foundings["founding_source"],
            },
        },
        "parent_crt": parent_crt.build_tracks(
            base_bars, windowed_bars, timeframe, _cal, manifest, trace, trace_error,
        ),
        "recorded_clock": clock.describe(),
        "trades": _read_trades(run.trades_path, instrument, win_start, win_end, clock.convert) if clock.status == "RESOLVED" else [],
        "event_pins": _read_event_pins(run.events_path, win_start, win_end, clock.convert) if clock.status == "RESOLVED" else [],
        "gap_bands": _gap_bands_for(windowed_bars, timeframe),
        "integrity": {
            "decision": integrity.get("decision"),
            "missing_pct": integrity.get("missing_pct"),
            "hard_failures": integrity.get("hard_failures", []),
            "warnings": integrity.get("warnings", []),
        },
        "legend": cs.build_legend(series),
        "config_pin": config_pin,
    }

"""resolver_overlay.py — precompute + serve the CRTStateResolver per-bar track for a chart.

Distinct from `charts.crt_overlay`, which reads the ENGINE (spine) track out of a run's
`events.jsonl`. This module runs `CRTStateResolver` (`features/market_crt_states.yaml`)
directly over a corpus and caches the result — the two tracks are DIFFERENT CONSTRUCTIONS
of "CRT state at bar t", not two measurements of the same thing (F-069: 88.16% agreement on
XAUUSD, EXPANSION recall 10.77%, structurally config-unreachable). Callers must show them as
two ribbons and never merge or reconcile them. `compose_lifecycle_track` (P1, 2026-10-16) is a
THIRD, labelled view for one mode-C run: it keeps both tracks as columns and names each bar's
owner (resolver formation / engine approval and trade); it reconciles nothing.

Reuses, unmodified, the exact chain `scripts/research/run_crt_state_on_mt5_xauusd.py`
established: `FeaturePipeline` -> `resolver_supply.build_resolver_supply` ->
`crt_state_resolver.build_htf_id_timeline` -> `CRTStateResolver.resolve` per bar. That chain
is a multi-minute pass over a full corpus, so it is NEVER run inside a dashboard request —
only via the offline CLI (`scripts/analysis/build_resolver_overlay.py`); the read path here
(`load_cached_track`) only ever reads a file.

KNOWN TRAP (recorded in project memory): `FeaturePipeline.run()` drops warmup rows and
resets the index. `states.csv` therefore holds one row per POST-WARMUP bar; alignment back
onto a full base series is by TIMESTAMP (never position), with warmup bars padded
`RESOLVER_UNAVAILABLE`.
"""
from __future__ import annotations

import csv as _csv
import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

log = logging.getLogger("charts.resolver_overlay")

CACHE_ROOT = Path("results/charts/_resolver_cache")

RESOLVER_UNAVAILABLE = "UNAVAILABLE"
DEFAULT_VARIANT = "default"


def _sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def _ts_iso(ts) -> str:
    return ts.isoformat() if hasattr(ts, "isoformat") else str(ts)


def cache_dir(instrument: str, corpus_sha256: str, variant: str = DEFAULT_VARIANT) -> Path:
    return CACHE_ROOT / f"{instrument}__{corpus_sha256[:8]}__{variant}"


@dataclass(frozen=True)
class ResolverCacheResult:
    status: str                     # "ok" | "not_cached" | "stale_cache" | "error"
    states: list[str]
    source: str
    transitions: int
    variant_id: Optional[str] = None
    detail: Optional[str] = None

    def as_dict(self) -> dict:
        return {
            "status": self.status, "states": self.states, "source": self.source,
            "transitions": self.transitions, "variant_id": self.variant_id,
            "detail": self.detail,
        }


SITES_FILE = "sites.csv"
FOUNDING_FILE = "founding.csv"
FOUNDING_FIELDS = ["timestamp", "direction", "h_ref", "l_ref",
                   "sweep_ts", "displacement_ts", "retest_ts"]
_DIRECTION_NAME = {1: "LONG", -1: "SHORT"}


def _founding_row(mem, bar_pos: int, timestamps: Sequence) -> dict:
    """One founding row from the resolver's memory on a RETEST-entry bar.

    Memory stores candle INDICES in the resolver's own counter (`_memory.candle_index`,
    bumped once per `resolve`); they are converted to bar POSITIONS in `timestamps` with an
    offset calibrated on the retest index itself (`retest_candle_index` is set on this very
    bar), then to TIMESTAMPS -- the join key the engine uses. An unknown index (-1, e.g. a
    shadow-resumed displacement) or one outside `timestamps` is written empty, never guessed.
    """
    offset = mem.retest_candle_index - bar_pos
    if mem.retest_candle_index < 0:
        raise ValueError(f"RETEST entry at bar {bar_pos} carries no retest_candle_index")

    def _ts(idx: int) -> str:
        pos = idx - offset
        if idx < 0 or not (0 <= pos < len(timestamps)):
            return ""
        t = timestamps[pos]
        return t.isoformat() if hasattr(t, "isoformat") else str(t)

    return {
        "timestamp": _ts(mem.retest_candle_index),
        "direction": _DIRECTION_NAME.get(int(mem.displacement_direction), "NONE"),
        "h_ref": repr(float(mem.range_h_ref)),
        "l_ref": repr(float(mem.range_l_ref)),
        "sweep_ts": _ts(mem.sweep_candle_index),
        "displacement_ts": _ts(mem.displacement_candle_index),
        "retest_ts": _ts(mem.retest_candle_index),
    }


def load_founding_map(instrument: str, corpus_sha256: str,
                      variant: str = DEFAULT_VARIANT) -> dict[str, dict]:
    """Read the mode-C founding sidecar -> {retest bar timestamp isoformat: row}.

    Fail-closed (raises FileNotFoundError / ValueError): mode C must never silently run on a
    missing, unreadable or corpus-mismatched sidecar. Never computes -- build it offline with
    `build_and_cache` (a sidecar-less cache from before STORY-83.11b is 'not built', not empty).
    """
    out_dir = cache_dir(instrument, corpus_sha256, variant)
    meta_path, founding_path = out_dir / "meta.json", out_dir / FOUNDING_FILE
    if not meta_path.exists() or not founding_path.exists():
        raise FileNotFoundError(
            f"founding sidecar not built for {instrument} corpus {corpus_sha256[:8]} "
            f"({founding_path}); run charts.resolver_overlay.build_and_cache first"
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("corpus_sha256") != corpus_sha256:
        raise ValueError(f"stale founding sidecar: cached={meta.get('corpus_sha256')} "
                         f"requested={corpus_sha256}")
    with open(founding_path, "r", newline="", encoding="utf-8") as f:
        rows = list(_csv.DictReader(f))
    if len(rows) != meta.get("founding_rows"):
        raise ValueError(f"founding sidecar row count {len(rows)} != meta {meta.get('founding_rows')}")
    return {r["timestamp"]: r for r in rows}


def build_and_cache(
    instrument: str,
    csv_path: str | Path,
    variant: str = DEFAULT_VARIANT,
) -> Path:
    """Run FeaturePipeline + CRTStateResolver over `csv_path` and cache the per-bar track.

    Offline-only (multi-minute on a full corpus). Returns the cache directory written.
    """
    import pandas as pd

    from features.feature_pipeline import FeaturePipeline
    from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
    from features.resolver_supply import build_resolver_supply
    from config_layer.production_config import get_prod_section

    # CH-corpus-ssot (2026-10-08): admission, bytes and hash from the corpus SSOT.
    # (Was enforce=False: a REJECT corpus no longer renders — it raises, like every consumer.)
    from data_ingestion.corpus_store import load as corpus_load

    corpus = corpus_load(csv_path, instrument)
    csv_path = Path(corpus.path)
    corpus_sha = corpus.sha256
    df = corpus.frame()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    total_raw = len(df)

    pipeline = FeaturePipeline(df)
    enriched_df, vectors = pipeline.run()
    total_enriched = len(enriched_df)
    dropped = total_raw - total_enriched

    candles_per_htf = int(get_prod_section("backtest")["htf_candles_per_range"])
    full_htf_ids = build_htf_id_timeline(
        total_raw, candles_per_htf=candles_per_htf, instrument=instrument,
    )
    htf_ids = full_htf_ids[dropped:]
    if len(htf_ids) != total_enriched:
        raise ValueError(
            f"htf_id timeline length {len(htf_ids)} != enriched row count {total_enriched}"
        )

    resolver = CRTStateResolver(instrument=instrument)
    supply_rows, supply_stats = build_resolver_supply(resolver, enriched_df, vectors)
    resolver.reset_counts()
    resolver.reset_memory()
    # P1 composed track: keep each bar's deciding stage (resolution_site, injection_applied).
    # Publishing only; the state each bar resolves to does not depend on this flag.
    resolver.record_resolver_evidence = True

    timestamps = enriched_df["timestamp"].tolist()
    states: list[str] = []
    founding_rows: list[dict] = []
    site_rows: list[tuple[str, str, bool]] = []
    for i, feat_dict in enumerate(supply_rows):
        st = resolver.resolve(feat_dict, timestamp=timestamps[i], htf_id=htf_ids[i])
        _ev = resolver.last_resolver_evidence or {}
        site_rows.append((_ts_iso(timestamps[i]), str(_ev.get("resolution_site") or ""),
                          bool(_ev.get("injection_applied", False))))
        # STORY-83.11b: snapshot the resolver's memory on every RETEST ENTRY bar (state changed
        # into RETEST). Entry decisions, never occupancy bars (entry-decisions-not-occupancy).
        if st == "RETEST" and (not states or states[-1] != "RETEST"):
            founding_rows.append(_founding_row(resolver._memory, i, timestamps))
        states.append(st)

    out_dir = cache_dir(instrument, corpus_sha, variant)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "states.csv", "w", newline="", encoding="utf-8") as f:
        w = _csv.writer(f)
        w.writerow(["timestamp", "state"])
        for ts, st in zip(timestamps, states):
            w.writerow([ts.isoformat() if hasattr(ts, "isoformat") else str(ts), st])

    # STORY-83.11b founding sidecar (mode C handover). states.csv above is unchanged.
    with open(out_dir / FOUNDING_FILE, "w", newline="", encoding="utf-8") as f:
        w = _csv.DictWriter(f, fieldnames=FOUNDING_FIELDS)
        w.writeheader()
        w.writerows(founding_rows)

    # P1 sites sidecar: the resolver's deciding stage per bar, for the composed track.
    with open(out_dir / SITES_FILE, "w", newline="", encoding="utf-8") as f:
        w = _csv.writer(f)
        w.writerow(["timestamp", "resolution_site", "injection_applied"])
        w.writerows(site_rows)

    meta = {
        "instrument": instrument,
        "corpus_path": str(csv_path).replace("\\", "/"),
        "corpus_sha256": corpus_sha,
        "corpus_rows": total_raw,
        "resolved_rows": total_enriched,
        "dropped_warmup_rows": dropped,
        "variant": variant,
        "variant_id": resolver.variant_id,
        "enabled_links": sorted(resolver.enabled_links),
        "waived_when_features": sorted(resolver.waived_when_features),
        "supply_set_id": supply_stats.get("supply_set_id"),
        "supply_fingerprint": supply_stats.get("supply_fingerprint"),
        "founding_file": FOUNDING_FILE,
        "founding_rows": len(founding_rows),
        "sites_file": SITES_FILE,
        "built_at": datetime.now().isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
    log.info("resolver_overlay: cached %d states -> %s", len(states), out_dir)
    return out_dir


def load_cached_track(
    instrument: str,
    corpus_sha256: Optional[str],
    base_ts: Sequence[datetime],
    variant: str = DEFAULT_VARIANT,
) -> ResolverCacheResult:
    """Read a cached resolver track and align it onto `base_ts` BY TIMESTAMP.

    Never computes — a missing or sha-mismatched cache degrades honestly rather than
    blocking the request or fabricating a state (same discipline as `crt_overlay`).
    """
    n = len(base_ts)
    if not corpus_sha256:
        return ResolverCacheResult("not_cached", [RESOLVER_UNAVAILABLE] * n,
                                    "UNAVAILABLE:no_corpus_sha", 0)

    out_dir = cache_dir(instrument, corpus_sha256, variant)
    meta_path = out_dir / "meta.json"
    states_path = out_dir / "states.csv"
    if not meta_path.exists() or not states_path.exists():
        return ResolverCacheResult("not_cached", [RESOLVER_UNAVAILABLE] * n,
                                    "UNAVAILABLE:not_cached", 0)

    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception as exc:                                       # noqa: BLE001
        return ResolverCacheResult("error", [RESOLVER_UNAVAILABLE] * n,
                                    f"UNAVAILABLE:meta_unreadable ({exc})", 0)

    if meta.get("corpus_sha256") != corpus_sha256:
        return ResolverCacheResult("stale_cache", [RESOLVER_UNAVAILABLE] * n,
                                    "UNAVAILABLE:stale_cache", 0,
                                    detail=f"cached={meta.get('corpus_sha256')} requested={corpus_sha256}")

    by_ts: dict[str, str] = {}
    try:
        with open(states_path, "r", newline="", encoding="utf-8") as f:
            for row in _csv.DictReader(f):
                by_ts[row["timestamp"]] = row["state"]
    except Exception as exc:                                       # noqa: BLE001
        return ResolverCacheResult("error", [RESOLVER_UNAVAILABLE] * n,
                                    f"UNAVAILABLE:states_unreadable ({exc})", 0)

    aligned = [by_ts.get(ts.isoformat(), RESOLVER_UNAVAILABLE) for ts in base_ts]
    transitions = sum(1 for i in range(1, n) if aligned[i] != aligned[i - 1]) if n else 0
    variant_id = meta.get("variant_id") or meta.get("variant") or variant
    return ResolverCacheResult("ok", aligned, f"RESOLVED:{variant_id}", transitions, variant_id)


# ── P1 composed lifecycle track (resolver formation -> engine approval / trade) ──────────
#
# A THIRD, labelled view built from the two tracks above; it does not merge or reconcile
# them (both stay as their own columns). USER decisions 2026-10-15/16: Option A (the
# resolver runs on its own; the tracks are only composed for display), and on a setup the
# engine did not take, the displayed state is the ENGINE's state with the resolver's RETEST
# kept in the side column. Every bar names its owner:
#   engine           RETEST / EXECUTION / RESOLUTION as the engine has it, or a live trade
#   engine_rejected  the resolver shows RETEST/EXECUTION/RESOLUTION; the engine did not take it
#   resolver         everything else (setup formation)
# `assisted` is True on every bar whose shown state is not the independent resolver's own
# answer: engine-owned bars, and resolver bars changed by engine-oracle injection.

LIFECYCLE_FILE = "lifecycle_track.csv"
LIFECYCLE_FIELDS = ["timestamp", "state", "owner", "resolver_state", "engine_state",
                    "resolution_site", "assisted", "trade_id", "engine_reason"]
OWNER_RESOLVER = "resolver"
OWNER_ENGINE = "engine"
OWNER_ENGINE_REJECTED = "engine_rejected"
_ENGINE_OWNED = frozenset({"RETEST", "EXECUTION", "RESOLUTION"})
_CLOSE_EVENTS = frozenset({"TRADE_STOPPED", "TRADE_TP2", "TRADE_TIMEOUT",
                           "TRADE_STOPPED_STRUCTURAL", "TRADE_ABORTED", "TRADE_UNCONFIRMED"})
_DECISIVE_EVENTS = frozenset({"TRADE_OPENED", "TRADE_CONFIRMED", "CONFIRMATION_FAILED",
                              "FILTER_REJECTED", "TRADE_BUILD_REJECTED", "SHADOW_ADVISORY_BLOCK",
                              "RESOLVER_FOUNDING_REJECTED", "RESOLVER_FOUNDING_SKIPPED", "RESET"})
SITES_UNRECORDED = "UNRECORDED"


def compose_lifecycle_track(
    instrument: str,
    corpus_sha256: str,
    run_dir: str | Path,
    variant: str = DEFAULT_VARIANT,
) -> dict:
    """Write `<run_dir>/lifecycle_track.csv` for one backtest run; return a summary.

    Inputs, both fail-closed: the resolver cache for this corpus (`states.csv`, plus
    `sites.csv` when present, else every site reads UNRECORDED), and the run's own
    `<INSTR>_events.jsonl` + `<INSTR>_summary.json`. Only bars inside the run's walked window
    (summary `corpus_start`..`corpus_end`) are composed; there is no engine state outside it.
    The engine track comes from `charts.crt_overlay.track_from_events` (the one reader that
    handles RESET correctly), never a second parser.
    """
    from charts.crt_overlay import track_from_events

    run_dir = Path(run_dir)
    cdir = cache_dir(instrument, corpus_sha256, variant)
    meta = json.loads((cdir / "meta.json").read_text(encoding="utf-8"))
    if meta.get("corpus_sha256") != corpus_sha256:
        raise ValueError(f"resolver cache {cdir} is stale for corpus {corpus_sha256[:8]}")
    events_path = run_dir / f"{instrument}_events.jsonl"
    summary = json.loads((run_dir / f"{instrument}_summary.json").read_text(encoding="utf-8"))
    start = str(summary["corpus_start"]).replace(" ", "T")
    end = str(summary["corpus_end"]).replace(" ", "T")

    res_state: dict[str, str] = {}
    with open(cdir / "states.csv", "r", newline="", encoding="utf-8") as f:
        for row in _csv.DictReader(f):
            if start <= row["timestamp"] <= end:
                res_state[row["timestamp"]] = row["state"]
    if not res_state:
        raise ValueError(f"no resolver bars inside the run window {start}..{end}")
    sites: dict[str, tuple[str, bool]] = {}
    if (cdir / SITES_FILE).exists():
        with open(cdir / SITES_FILE, "r", newline="", encoding="utf-8") as f:
            for row in _csv.DictReader(f):
                sites[row["timestamp"]] = (row["resolution_site"],
                                           row["injection_applied"] == "True")

    bars = sorted(res_state)
    base_ts = [datetime.fromisoformat(b) for b in bars]
    track = track_from_events(events_path, base_ts, f"run:{run_dir.name}")
    if not track.resolved:
        raise ValueError(f"engine track unavailable: {track.source}")

    by_ts: dict[str, list[dict]] = {}
    with open(events_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                by_ts.setdefault(rec["timestamp"], []).append(rec)
    ev_keys = sorted(by_ts)

    def _decisive(t0: str) -> str:
        """First engine decision at/after a resolver RETEST entry (its own founding reset excluded)."""
        for k in ev_keys:
            if k < t0:
                continue
            for e in by_ts[k]:
                if e["event"] not in _DECISIVE_EVENTS:
                    continue
                reason = e.get("reason") or ""
                if e["event"] == "RESET" and (k == t0 or reason == "resolver_founding"):
                    continue
                return f"{e['event']}: {reason}".rstrip(": ")
        return "no_engine_decision_in_window"

    rows: list[dict] = []
    owners: dict[str, int] = {}
    trade_id = ""
    run_reason = ""
    for i, b in enumerate(bars):
        rs, es = res_state[b], track.states[i]
        evs = by_ts.get(b, [])
        opened = [e for e in evs if e["event"] == "TRADE_OPENED"]
        if opened:
            trade_id = str((opened[-1].get("metadata") or {}).get("id") or "")
        closed = any(e["event"] in _CLOSE_EVENTS for e in evs)
        # The engine enters RESOLUTION and resets to RANGE on the SAME bar (also at TP1, while
        # the remaining position keeps running), so the forward-filled track never shows it.
        resolved_here = closed or any(e["event"] == "STATE_TRANSITION"
                                      and e.get("state_to") == "RESOLUTION" for e in evs)
        if rs in _ENGINE_OWNED and (i == 0 or res_state[bars[i - 1]] not in _ENGINE_OWNED):
            run_reason = _decisive(b)
        if trade_id or closed or es in _ENGINE_OWNED:
            owner, state, reason = OWNER_ENGINE, ("RESOLUTION" if resolved_here else es), ""
        elif rs in _ENGINE_OWNED:
            owner, state, reason = OWNER_ENGINE_REJECTED, es, run_reason
        else:
            owner, state, reason = OWNER_RESOLVER, rs, ""
        site, injected = sites.get(b, (SITES_UNRECORDED, False))
        rows.append({
            "timestamp": b, "state": state, "owner": owner, "resolver_state": rs,
            "engine_state": es, "resolution_site": site,
            "assisted": owner != OWNER_RESOLVER or injected,
            "trade_id": trade_id, "engine_reason": reason,
        })
        owners[owner] = owners.get(owner, 0) + 1
        if closed:
            trade_id = ""

    out = run_dir / LIFECYCLE_FILE
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = _csv.DictWriter(f, fieldnames=LIFECYCLE_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return {"path": str(out), "bars": len(rows), "owners": owners,
            "sites_recorded": bool(sites), "window": [start, end]}

"""bar_structure_snapshot.py — the v3 `BarStructureSnapshot`: one observation-only record per bar.

CH-v3-unified-market-structure-v1 (2026-08-29). SEM-035.

WHAT THIS IS
------------
The repository computes a rich structural vocabulary on every bar — 12 CRT states, a
calendar-true parent-CRT track (RANGE_C1 / MANIPULATION_C2 / DISTRIBUTION_C3), HTFState,
ObjectiveStatus, and 9 SMC primitives — and never records them together. This module emits one
flat JSONL record per bar carrying all of it, so the question "what did the whole structural
vocabulary say at this bar?" becomes answerable.

WHAT IS GENUINELY NEW (and what is merely joined)
-------------------------------------------------
Three things, exactly:

1. **ENGINE-authoritative CRT state.** `scripts/research/build_bar_matrix.py` already emits a
   per-bar CRT column, but it comes from `features.crt_state_resolver`. F-069 measured only
   88.16% agreement between the resolver and the engine, and F-086 measured the dwell gap
   directly (resolver RANGE 21,745 vs engine RANGE 35,159). This is the first per-bar engine
   state series with run identity.
2. **SMC Zone GEOMETRY.** Every `features.smc` detector already builds a full `Zone`
   (`_geometry.py:32` — high, low, formed_at_index, bullish, mitigated) and the `*_distance`
   wrapper immediately collapses it to one tanh scalar and discards it. Zone edges, age,
   polarity and containment are computed on every bar today and thrown away.
3. **Run-scoped identity.** `instrument` + `corpus_sha256` + `run_id` + a gapless `bar_index`
   over every bar INCLUDING warmup. This is precisely what `logs/crt_transitions.jsonl` lacks
   (empty instrument, no RESET record), which is why that stream is `CC-L3-GLOBAL-UNIDENTIFIED`
   and this one is not.

Everything else is JOINED from existing surfaces, never re-derived. If that delta ever shrinks
to zero, the right move is to extend `build_bar_matrix` instead of keeping this module.

OBSERVATION ONLY — the invariant this module exists under
---------------------------------------------------------
No value produced here reaches any decision path. Three independent reasons, in increasing
order of strength:

- `bar_structure_snapshot.enabled` defaults to **false** in every config.
- Emission happens **after** `CRTEngine.process_candle` has already returned. The emitter takes
  read-only views of engine/feed state and returns None; no caller consumes its output.
- Decision-neutrality is **proven, not asserted**: `scripts/analysis/v3_config_parity.py` (arm B)
  runs the same corpus with emission ON and OFF and requires a byte-identical trade ledger and
  event stream; `tests/test_bar_structure_snapshot.py` pins the no-mutation contract at unit level.
  Softening either would void the claim. CORRECTED 2026-09-28: this previously cited
  `tests/test_bar_structure_decision_neutrality.py`, which does not exist (the test file's own
  docstring names v3_config_parity arm B as the empirical proof).

Per CLAUDE.md §6.5 (Authority Ladder), observation earns *tunability*, never *authority*. A
context family may only influence a decision after `MC-CTXATTR-XAUUSD-M15-V1` produces holdout
evidence AND a separate authorized change program wires it in.

OUT-OF-VECTOR
-------------
This record adds ZERO canonical feature dimensions. `CANONICAL_FEATURES` stays a 48-tuple,
`SCHEMA_HASH` stays `f52bf5d3f2ae6ddb75e8a35e9c323e07`. Adding dimensions would break
`tests/test_feature_layer_freeze.py`'s XAUUSD `vector_sha256` pin and re-stale all six model
families (F-076). The snapshot is a sidecar; the vector is untouched.

KEY ORDER IS LOAD-BEARING
-------------------------
Records are emitted as `OrderedDict` with a fixed field order. `parquet_store._order_violation`
(`src/utils/parquet_store.py:620`) checks it, for the reason documented there: a reordered
flatten group yields a scrambled feature vector in `replay_memory_engine` with no error
anywhere. Do not sort these keys.

NULL SEMANTICS
--------------
`{f}_distance` is `0.0` and NEVER null — matching `features/smc/__init__.py`'s convention that
0.0 means *no structure exists*, not *zero distance*. Every other zone field is null iff
`{f}_present` is false.

`{f}_window_truncated` records that the trailing window was SATURATED (`len(window) >=
smc_max_window`), i.e. that older structure has scrolled out of view and a `False` presence
reading may be a window artifact rather than an absence of structure. Read it honestly: with
`smc_max_window = 100` it is False only for the first ~100 bars of a corpus and True for
everything after, so it is a warmup marker, NOT a per-bar exclusion criterion. The field that
actually measures boundary proximity is `{f}_age_bars` — a zone whose age approaches
`smc_window_len` is one scroll away from vanishing, and THAT is the quantity an attribution
program should condition on. Treating `_window_truncated` as an exclusion filter would drop
99.8% of the corpus while removing no bias; the SEM-036 contract records this explicitly under
`forbidden_metric_substitutions` so the mistake cannot be made quietly.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections import OrderedDict
from dataclasses import dataclass
from dataclasses import replace as _dc_replace
from pathlib import Path
from typing import Any, Optional

from features.parent_candle import ParentCandleBuilder
from features.smc.breaker import breaker_distance, find_active_breaker
from features.smc.choch import change_of_character
from features.smc.fvg import find_active_fvg, fvg_distance
from features.smc.levels import eqh_eql_distance, eqh_eql_present, pdh_pdl_distance
from features.smc.mitigation import find_active_mitigation_block, mitigation_block_distance
from features.smc.order_block import (
    _find_break_events,
    find_active_order_block,
    order_block_distance,
)

logger = logging.getLogger("CRT.BarStructure")

SNAPSHOT_SCHEMA_VERSION = "1.0.0"
EMITTED_BY = "runtime.bar_structure_snapshot"

#: The four SMC families that resolve to a `Zone`. Order is fixed and load-bearing (see the
#: module docstring on key order) — it is the order the record's zone blocks appear in.
ZONE_FAMILIES = ("fvg", "order_block", "breaker", "mitigation")

#: The three zone families whose detection runs off `_find_break_events`. Sharing one
#: precomputed scan across them is a ~68% saving on the SMC cost of a full corpus (measured:
#: 208s -> 66s over 47,275 XAUUSD M15 bars), and is bit-identical by construction because
#: `_find_break_events` is pure. Pinned by `tests/test_smc_break_event_memo.py`.
BREAK_EVENT_FAMILIES = ("order_block", "breaker", "mitigation")


def _require(section: dict, key: str) -> Any:
    """Strict config accessor — CLAUDE.md §6.5 forbids silent defaults for new behavioural keys."""
    if key not in section:
        raise KeyError(
            f"bar_structure_snapshot.{key} is required (no silent default). "
            "Add it to the production config bar_structure_snapshot section."
        )
    return section[key]


@dataclass(frozen=True)
class SnapshotConfig:
    """Resolved `bar_structure_snapshot` config. Frozen: read once at construction so a config
    edit mid-run cannot change what a run emits (same discipline as `CRTEngine.__init__`'s gate
    flags)."""

    enabled: bool
    schema_version: str
    output_dir: str
    filename_suffix: str
    flush_every: int
    emit_on_warmup_bars: bool
    families: dict
    eqh_eql_tolerance_atr: float
    eqh_eql_max_swings: int
    memoize_break_events: bool
    # ── Live Run Trace (optional; absent = today's behaviour, byte-identical) ──
    # Observation-only switches for the run-trace UI (ui_kits/run_trace). Python-level
    # defaults, not `_require`, for the same reason as backtest_v2's optional instrumentation
    # flags: these gate WHERE and HOW MUCH an observation sidecar writes, never a decision.
    #   per_run_dir     -> rows go to <output_dir>/<run_id>/<INSTR><suffix> plus a manifest.json
    #                      written before the first bar (live readers never scan other runs)
    #   include_features-> each LIVE row carries a trailing `features` block with the 48
    #                      canonical values (families.features); WARMUP rows carry null
    #   write_parquet   -> close() builds a parquet_store projection of the per-run JSONL
    per_run_dir: bool = False
    include_features: bool = False
    write_parquet: bool = False

    @classmethod
    def from_prod_config(cls, version: Optional[str] = None) -> Optional["SnapshotConfig"]:
        """None when the section is absent (v2 and earlier) or `enabled` is false.

        Returning None rather than raising on an ABSENT section is deliberate and is the one
        place this module departs from strict fail-fast: v3 must stay loadable by every caller
        that still runs v2_htfcrt_2026_08, and an absent section there means "this config
        predates the snapshot", not "authoring error". A PRESENT-but-incomplete section still
        fails fast via `_require`.
        """
        from config_layer.production_config import get_prod_section

        try:
            section = get_prod_section("bar_structure_snapshot", version=version)
        except (RuntimeError, KeyError):
            return None
        if not bool(_require(section, "enabled")):
            return None
        smc = _require(section, "smc")
        if not isinstance(smc, dict):
            raise TypeError("bar_structure_snapshot.smc must be a mapping")
        families = _require(section, "families")
        if not isinstance(families, dict):
            raise TypeError("bar_structure_snapshot.families must be a mapping")
        declared = str(_require(section, "schema_version"))
        if declared != SNAPSHOT_SCHEMA_VERSION:
            raise ValueError(
                f"bar_structure_snapshot.schema_version={declared!r} does not match this "
                f"module's SNAPSHOT_SCHEMA_VERSION={SNAPSHOT_SCHEMA_VERSION!r}. A schema "
                "change is a governed edit, not a config typo."
            )
        live = {
            "per_run_dir": section.get("per_run_dir", False),
            "include_features": families.get("features", False),
            "write_parquet": section.get("write_parquet", False),
        }
        for k, v in live.items():
            if not isinstance(v, bool):
                raise TypeError(f"bar_structure_snapshot live-trace switch {k} must be a JSON boolean, got {v!r}")
        return cls(
            enabled=True,
            schema_version=declared,
            output_dir=str(_require(section, "output_dir")),
            filename_suffix=str(_require(section, "filename_suffix")),
            flush_every=int(_require(section, "flush_every")),
            emit_on_warmup_bars=bool(_require(section, "emit_on_warmup_bars")),
            families=dict(families),
            eqh_eql_tolerance_atr=float(_require(smc, "eqh_eql_tolerance_atr")),
            eqh_eql_max_swings=int(_require(smc, "eqh_eql_max_swings")),
            memoize_break_events=bool(_require(smc, "memoize_break_events")),
            **live,
        )


def corpus_sha256(path: "Path | str") -> str:
    """SHA-256 of the corpus, so a record can never be silently re-attributed to a different
    corpus. CH-corpus-ssot (2026-10-08): taken from the corpus SSOT (`corpus_store.load`), the
    same object the run's CandleLoader consumed — never a separate file read."""
    from data_ingestion.corpus_store import corpus_sha256 as _ssot_sha256

    return _ssot_sha256(path)


def _state_name(state: Any) -> Optional[str]:
    """Normalise a CRT state to its NAME, accepting either the enum or an already-`.name`d str.

    `BacktestRunner` reads `engine.state.current_state.name` into `prev_state`/`curr_state`
    (`backtest_v2.py:2287,:2297`) and passes strings, while a direct `EngineState` read yields
    the enum. Accepting both here means the record's state fields are the same strings either
    way — a silent `getattr(str, "name", None) -> None` would have written nulls into the very
    column the attribution program strata on.
    """
    if state is None:
        return None
    return getattr(state, "name", None) or str(state)


def _zone_block(
    name: str,
    zone: Any,
    distance: float,
    close: float,
    atr_abs: float,
    engine_index: int,
    window_truncated: bool,
) -> "OrderedDict[str, Any]":
    """The uniform 11-field sub-record for one Zone family. See the module docstring on null
    semantics: `{f}_distance` is never null; everything else is null iff not present.

    FR-063 (user decision 2026-10-30): `{f}_age_bars` = closed bars since the formation bar,
    with BOTH ends on the CRT engine's candle counter (`engine_index` = the current bar's
    engine index; `zone.formed_at_index` is on the same clock because the emitter's window
    copies are stamped with it -- see `BarStructureEmitter._advance_window`). The formation
    bar itself is age 0."""
    present = zone is not None
    if not present:
        return OrderedDict(
            [
                (f"{name}_present", False),
                (f"{name}_bullish", None),
                (f"{name}_high", None),
                (f"{name}_low", None),
                (f"{name}_mid", None),
                (f"{name}_formed_at_index", None),
                (f"{name}_age_bars", None),
                (f"{name}_width_atr", None),
                (f"{name}_inside", None),
                (f"{name}_distance", float(distance)),
                (f"{name}_window_truncated", bool(window_truncated)),
            ]
        )
    hi = float(zone.high)
    lo = float(zone.low)
    return OrderedDict(
        [
            (f"{name}_present", True),
            (f"{name}_bullish", bool(zone.bullish)),
            (f"{name}_high", hi),
            (f"{name}_low", lo),
            (f"{name}_mid", (hi + lo) / 2.0),
            (f"{name}_formed_at_index", int(zone.formed_at_index)),
            (f"{name}_age_bars", int(engine_index - zone.formed_at_index)),
            # width in ATR multiples; None (not 0.0) when ATR is degenerate, because a
            # zero-ATR width is UNDEFINED rather than "no width" — the opposite of the
            # *_distance convention, and the distinction matters to the attribution program.
            (f"{name}_width_atr", (hi - lo) / atr_abs if atr_abs and atr_abs > 0 else None),
            (f"{name}_inside", bool(lo <= close <= hi)),
            (f"{name}_distance", float(distance)),
            (f"{name}_window_truncated", bool(window_truncated)),
        ]
    )


class BarStructureEmitter:
    """Streaming per-bar snapshot writer. One instance per run per instrument.

    Streaming, not batch: the trailing `Candle` window and the D1 `ParentCandleBuilder` are
    built incrementally in chronological order, exactly as `FeaturePipeline.compute_smc_features`
    (`feature_pipeline.py:1206-1310`) does, so bar `i` can only ever see bars `<= i`. There is
    no lookahead path even in principle.
    """

    def __init__(
        self,
        cfg: SnapshotConfig,
        *,
        run_id: str,
        instrument: str,
        timeframe: str,
        corpus_path: str,
        corpus_hash: str,
        config_version: str,
        config_hash: str,
        swing_window: int,
        smc_max_window: int,
        timestamp_basis: str,
        objective_gate_enabled: bool,
        objective_gate_mode: str,
        parent_timeframe: Optional[str],
        htf_thresholds: Optional[dict],
        feature_schema_version: str,
        feature_schema_hash: str,
        feature_names: Optional[tuple] = None,
        manifest_extra: Optional[dict] = None,
    ) -> None:
        self.cfg = cfg
        self._k = int(swing_window)
        self._max_window = int(smc_max_window)
        # Snapshot-owned Candle COPIES whose `.index` is the CRT engine's candle counter (FR-063).
        self._window: list = []
        self._engine_clock_anchored = False
        self._last_engine_index: Optional[int] = None
        self._engine_clock_warned = False
        from features.market_calendar import calendar_for_instrument
        # bars are canonical UTC; the D1 grid follows the INSTRUMENT's market calendar
        self._d1 = ParentCandleBuilder("D1", keep=2, calendar=calendar_for_instrument(instrument))
        self._buffer: list = []
        self._rows = 0
        self._feature_names = tuple(feature_names) if feature_names else ()
        if cfg.include_features and not self._feature_names:
            raise ValueError("families.features is on but no feature_names were supplied")
        if cfg.per_run_dir:
            self._run_dir: Optional[Path] = Path(cfg.output_dir) / run_id
            self._path = self._run_dir / f"{instrument}{cfg.filename_suffix}"
        else:
            self._run_dir = None
            self._path = Path(cfg.output_dir) / f"{instrument}{cfg.filename_suffix}"
        self._identity = OrderedDict(
            [
                ("schema_version", cfg.schema_version),
                ("run_id", run_id),
                ("instrument", instrument),
                ("timeframe", timeframe),
                ("corpus_path", corpus_path),
                ("corpus_sha256", corpus_hash),
                ("config_version", config_version),
                ("config_hash", config_hash),
                ("feature_schema_version", feature_schema_version),
                ("feature_schema_hash", feature_schema_hash),
            ]
        )
        self._timestamp_basis = timestamp_basis
        self._objective_gate_enabled = objective_gate_enabled
        self._objective_gate_mode = objective_gate_mode
        self._parent_timeframe = parent_timeframe
        self._htf_thresholds = htf_thresholds
        self._parent_closed_this_bar = False
        self._manifest: Optional[dict] = None
        if self._run_dir is not None:
            from datetime import datetime, timezone
            self._manifest = {
                "manifest_version": "1.0.0",
                "emitted_by": EMITTED_BY,
                "status": "running",
                "started_at": datetime.now(timezone.utc).isoformat(),
                "finished_at": None,
                "rows": 0,
                "jsonl": self._path.name,
                "identity": dict(self._identity),
                "feature_schema": {
                    "version": feature_schema_version,
                    "hash": feature_schema_hash,
                    "names": list(self._feature_names),
                },
                "features_in_rows": bool(cfg.include_features),
                "parquet": None,
            }
            if manifest_extra:
                self._manifest.update(manifest_extra)
            self._write_manifest()

    def _write_manifest(self) -> None:
        """Atomic replace so a live reader never sees a half-written manifest.

        BUG FOUND 2026-09-28 (RUNTIME, full-corpus run): `Path.replace` onto an existing
        destination can raise `PermissionError: [WinError 5]` on Windows when a concurrent
        reader (the run-trace UI polling `/api/run_trace/meta`, an AV scanner, an indexer) has
        the destination open at that instant -- POSIX's atomic-rename-over-an-open-file
        guarantee does not hold there. That exception propagated out of `emit()` -> `_write()`
        and killed the whole backtest: an observation sidecar took the real run down with it,
        the exact failure this module's own docstring says must never happen. Retried with a
        short backoff (transient locks clear in well under a second); if it still fails, the
        manifest write is skipped for this flush and retried on the NEXT one -- the JSONL rows
        (the actual data) are never affected, only the small summary manifest a live reader
        polls. Never raises.
        """
        if self._run_dir is None or self._manifest is None:
            return
        try:
            self._run_dir.mkdir(parents=True, exist_ok=True)
            tmp = self._run_dir / "manifest.json.tmp"
            tmp.write_text(json.dumps(self._manifest, indent=2, ensure_ascii=False, default=str),
                           encoding="utf-8")
            import time as _time
            last_exc = None
            for attempt in range(5):
                try:
                    tmp.replace(self._run_dir / "manifest.json")
                    return
                except OSError as exc:  # WinError 5 (locked by a reader) and friends
                    last_exc = exc
                    _time.sleep(0.05 * (attempt + 1))
            logger.warning("run-trace manifest write skipped this flush (%s): %s",
                          self._run_dir.name, last_exc)
        except Exception as exc:  # noqa: BLE001 -- observation must never break the real run
            logger.warning("run-trace manifest write failed (%s): %s", self._run_dir.name, exc)

    # ---- path / stats --------------------------------------------------------------------

    @property
    def path(self) -> Path:
        return self._path

    @property
    def rows_written(self) -> int:
        return self._rows

    # ---- ingestion -----------------------------------------------------------------------

    def note_parent_closed(self, closed: bool) -> None:
        """Record whether a parent candle closed on this bar.

        `BacktestRunner` discards `ParentCRTFeed.push`'s return value; this captures it so the
        record can distinguish "the parent state changed on this bar" from "it is unchanged and
        carried forward". Purely a note — nothing reads it back into a decision.
        """
        self._parent_closed_this_bar = bool(closed)

    # ---- FR-063: one clock (the CRT engine's candle counter) for every window candle ---------
    #
    # Before 2026-10-30 the window held the caller's Candle objects. Their `.index` was on two
    # clocks: LIVE candles had been restamped by `process_candle` with the engine counter
    # (`crt_engine_v2.py` "[PATCH 4] Auto-assign candle index"), while warmup/INIT candles kept
    # their loader position -- and `initialise_range` starts the engine counter at
    # `len(seed) - 1`, not at the loader position, so the clocks overlapped. Ages were then taken
    # against `bar_index` (a third, occupancy, clock). Now the window holds COPIES stamped with
    # the engine clock, so `formed_at_index`, `age_bars` and every detector's index match agree.
    #
    # Warmup/INIT bars have no engine index of their own (the engine never processes them). They
    # are stamped when the first LIVE bar arrives, by counting closed bars back from it: the bar
    # k positions before the first live bar gets `first_live_index - k`. That keeps "age = closed
    # bars since formation" exact for zones formed during warmup; such a zone's
    # `formed_at_index` can be <= the engine's init index and may be negative (formed before the
    # engine counter's origin). Copies only: the caller's candles (shared with the engine's own
    # buffers) are never mutated, so this stays observation-only.

    def _push_window(self, copy, original) -> None:
        self._window.append(copy)
        if len(self._window) > self._max_window:
            self._window = self._window[-self._max_window :]
        self._d1.push(original)

    def _advance_window(self, candle) -> None:
        """A LIVE bar, called after `process_candle` -- `candle.index` is the engine counter."""
        engine_index = int(candle.index)
        if not self._engine_clock_anchored:
            n = len(self._window)
            for k, c in enumerate(self._window):  # stamp the warmup copies back from this bar
                c.index = engine_index - (n - k)
            self._engine_clock_anchored = True
        elif engine_index != self._last_engine_index + 1:
            self._warn_clock(f"engine index {engine_index} after {self._last_engine_index}")
        self._last_engine_index = engine_index
        self._push_window(_dc_replace(candle, index=engine_index), candle)

    def _advance_warmup_window(self, candle) -> None:
        """A WARMUP/INIT bar: no engine index yet; the copy is stamped at the first LIVE bar."""
        copy = _dc_replace(candle)
        if self._engine_clock_anchored:  # not produced by the backtest loop; keep counting bars
            self._warn_clock("warmup bar after the first live bar")
            self._last_engine_index += 1
            copy.index = self._last_engine_index
        self._push_window(copy, candle)

    def _warn_clock(self, detail: str) -> None:
        if not self._engine_clock_warned:
            self._engine_clock_warned = True
            logger.warning("bar-structure engine clock is not +1 per closed bar (%s); "
                           "zone ages follow the engine counter as given", detail)

    def emit_warmup(self, candle, bar_index: int) -> None:
        """Identity + bar block only, for bars consumed before the engine starts.

        Emitted so `bar_index` is a GAPLESS 0..N-1 occupancy series. That gaplessness is what
        lets this stream carry `CC-CTX-RUN-SCOPED-OBSERVATION`: a stream with a coverage hole
        cannot support "the state at bar i was X" for arbitrary i, which is the failure mode
        that makes `logs/crt_transitions.jsonl` unidentified. The SMC window is still advanced
        so that post-warmup zone detection sees the same history the pipeline would have seen.
        """
        if not self.cfg.enabled:
            return
        self._advance_warmup_window(candle)
        if not self.cfg.emit_on_warmup_bars:
            return
        rec = OrderedDict(self._identity)
        rec["bar_index"] = int(bar_index)
        rec["engine_candle_index"] = None
        rec["timestamp"] = candle.timestamp.isoformat()
        rec["timestamp_basis"] = self._timestamp_basis
        rec["htf_candle_id"] = None
        rec["emitted_by"] = EMITTED_BY
        rec["phase"] = "WARMUP"
        rec["open"] = float(candle.open)
        rec["high"] = float(candle.high)
        rec["low"] = float(candle.low)
        rec["close"] = float(candle.close)
        rec["volume"] = float(candle.volume)
        rec["atr_abs"] = None
        if self.cfg.include_features:
            rec["features"] = None  # warmup: no feature row exists (T-16) -- never zero-filled
        self._write(rec)

    def emit(
        self,
        *,
        candle,
        bar_index: int,
        engine_state,
        result: dict,
        prev_state,
        curr_state,
        htf_candle_id: Optional[str],
        parent_feed,
        break_of_structure: Optional[float] = None,
        trend_bias: Optional[float] = None,
        features: Optional[Any] = None,
    ) -> None:
        """Build and write the full record for one processed bar.

        Called AFTER `CRTEngine.process_candle` has returned. Every argument is read-only; this
        method returns None and no caller consumes a value from it.
        """
        if not self.cfg.enabled:
            return
        self._advance_window(candle)
        close = float(candle.close)
        atr_abs = float(getattr(engine_state, "atr_abs", 0.0) or 0.0)

        rec = OrderedDict(self._identity)
        rec["bar_index"] = int(bar_index)
        rec["engine_candle_index"] = result.get("candle_index")
        rec["timestamp"] = candle.timestamp.isoformat()
        rec["timestamp_basis"] = self._timestamp_basis
        rec["htf_candle_id"] = htf_candle_id
        rec["emitted_by"] = EMITTED_BY
        rec["phase"] = "LIVE"

        # ---- bar block ----
        rec["open"] = float(candle.open)
        rec["high"] = float(candle.high)
        rec["low"] = float(candle.low)
        rec["close"] = close
        rec["volume"] = float(candle.volume)
        rec["atr_abs"] = atr_abs

        # ---- CRT block (ENGINE-authoritative; see module docstring item 1) ----
        rec.update(self._crt_block(engine_state, result, prev_state, curr_state))

        # ---- parent CRT / HTF / objective ----
        rec.update(self._parent_block(parent_feed))

        # ---- SMC ----
        rec.update(self._smc_block(close, atr_abs, break_of_structure, trend_bias))

        # ---- features (Live Run Trace; trailing so every earlier key keeps its position) ----
        if self.cfg.include_features:
            if features is None:
                rec["features"] = None
            else:
                vals = list(features)
                if len(vals) != len(self._feature_names):
                    raise ValueError(
                        f"feature vector has {len(vals)} values, schema names {len(self._feature_names)}"
                    )
                rec["features"] = OrderedDict(
                    (n, float(v)) for n, v in zip(self._feature_names, vals)
                )

        self._write(rec)

    # ---- block builders -------------------------------------------------------------------

    def _crt_block(self, st, result: dict, prev_state, curr_state) -> "OrderedDict[str, Any]":
        """Field accessors follow `crt_baseline_trace.snapshot_engine_state:196` verbatim rather
        than re-deriving attribute paths off `EngineState`."""
        ar = getattr(st, "active_range", None)
        se = getattr(st, "sweep_event", None)
        dc = getattr(st, "displacement_candle", None)
        rc = getattr(st, "retest_candle", None)
        direction = getattr(st, "direction", None)
        out: "OrderedDict[str, Any]" = OrderedDict()
        before = _state_name(prev_state)
        after = _state_name(curr_state)
        out["crt_state_before"] = before
        out["crt_state_after"] = after
        out["crt_state_changed"] = before != after
        out["crt_action"] = result.get("action", "NONE")
        # Fix (2026-08-30): the engine's per-bar result dict has never carried a
        # "reject_reason" key -- RESET populates "reason" (crt_engine_v2.py:2893) and,
        # as of this fix, every FILTER_REJECTED branch does too. "reject_reason" only
        # ever existed on the separate RETEST_REPLAY telemetry record (:771), a different
        # stream this field never actually read from. Read the key that is really there.
        out["crt_reject_reason"] = result.get("reason")
        out["crt_direction"] = getattr(direction, "name", None)
        out["crt_range_h_ref"] = getattr(ar, "h_ref", None) if ar is not None else None
        out["crt_range_l_ref"] = getattr(ar, "l_ref", None) if ar is not None else None
        out["crt_range_size"] = getattr(ar, "size", None) if ar is not None else None
        out["crt_range_session"] = getattr(ar, "session", None) if ar is not None else None
        out["crt_range_htf_id"] = getattr(ar, "htf_candle_id", None) if ar is not None else None
        out["crt_sweep_price"] = getattr(se, "price", None) if se is not None else None
        out["crt_sweep_candle_index"] = (
            getattr(se, "candle_index", None) if se is not None else None
        )
        out["crt_sweep_double_confirmed"] = (
            getattr(se, "double_confirmed", None) if se is not None else None
        )
        out["crt_displacement_candle_index"] = getattr(dc, "index", None) if dc is not None else None
        out["crt_retest_candle_index"] = getattr(rc, "index", None) if rc is not None else None
        out["crt_pending_displacement_ttl"] = getattr(st, "pending_displacement_ttl", None)
        out["crt_htf_remaining_candles"] = getattr(st, "htf_remaining_candles", None)
        out["crt_evaluating_soft_conf"] = getattr(st, "evaluating_soft_conf", None)
        # Fix (2026-11-14): the engine never sets `active_trade` back to None after a close
        # (crt_engine_v2 founding guard), so `bool(active_trade)` read "open" on every bar after
        # the first closed trade. Open means the engine's own liveness test: status OPEN or TP1.
        at = getattr(st, "active_trade", None)
        out["crt_trade_open"] = at is not None and getattr(at, "status", None) in ("OPEN", "TP1")
        # Run Trace (2026-09-30): the engine's Trade object, read-only. Null until the first
        # trade is built; after a close these keep the LAST trade's geometry and its closed
        # status until the next build, so read them with `crt_trade_open` / `crt_trade_status`.
        # Engine prices, not fills (slippage lives in the journal).
        out["crt_trade_id"] = getattr(at, "id", None) if at is not None else None
        out["crt_trade_direction"] = (
            getattr(getattr(at, "direction", None), "name", None) if at is not None else None
        )
        out["crt_trade_entry"] = getattr(at, "entry_price", None) if at is not None else None
        out["crt_trade_sl"] = getattr(at, "sl_price", None) if at is not None else None
        out["crt_trade_tp1"] = getattr(at, "tp1_price", None) if at is not None else None
        out["crt_trade_tp2"] = getattr(at, "tp2_price", None) if at is not None else None
        out["crt_trade_status"] = getattr(at, "status", None) if at is not None else None
        return out

    def _parent_block(self, feed) -> "OrderedDict[str, Any]":
        """All-null when `parent_crt.enabled` is false — `ParentCRTFeed.from_prod_config`
        returns None in that case, and a null is the honest reading (not observed), never 0."""
        out: "OrderedDict[str, Any]" = OrderedDict()
        out["parent_timeframe"] = self._parent_timeframe
        out["parent_enabled"] = feed is not None
        if feed is None:
            for key in (
                "parent_crt_state",
                "parent_bias",
                "parent_range_h_ref",
                "parent_range_l_ref",
                "parent_closed_this_bar",
                "parent_last_close_ts",
                "htf_state",
                "htf_range_ratio",
                "objective_status",
                "objective_direction",
                "objective_target",
                "objective_invalidate_at",
            ):
                out[key] = None
        else:
            rng = getattr(feed.track, "range", None)
            last_parent = feed._builder.parent_candle  # read-only; no public accessor exists
            obj = feed.objective
            out["parent_crt_state"] = getattr(feed.state, "name", None)
            out["parent_bias"] = getattr(feed.bias, "name", None)
            out["parent_range_h_ref"] = getattr(rng, "h_ref", None) if rng is not None else None
            out["parent_range_l_ref"] = getattr(rng, "l_ref", None) if rng is not None else None
            out["parent_closed_this_bar"] = self._parent_closed_this_bar
            out["parent_last_close_ts"] = (
                last_parent.timestamp.isoformat() if last_parent is not None else None
            )
            out["htf_state"] = getattr(feed.htf_state, "name", None)
            out["htf_range_ratio"] = feed.last_range_ratio
            out["objective_status"] = getattr(obj.status, "name", None)
            out["objective_direction"] = getattr(obj.direction, "name", None)
            out["objective_target"] = getattr(obj, "target", None)
            out["objective_invalidate_at"] = getattr(obj, "invalidate_at", None)
        out["htf_thresholds"] = self._htf_thresholds
        # Emitted alongside the status on purpose: it makes every record self-describing about
        # whether the objective was merely OBSERVED or actually ACTING. On v2/v3 the gate is
        # disabled, so the objective family is inert and the DATA says so (F-078) rather than
        # only a docstring.
        out["objective_gate_enabled"] = self._objective_gate_enabled
        out["objective_gate_mode"] = self._objective_gate_mode
        # Reset after consumption so a bar with no parent close cannot inherit the previous
        # bar's True.
        self._parent_closed_this_bar = False
        return out

    def _smc_block(
        self,
        close: float,
        atr_abs: float,
        break_of_structure: Optional[float],
        trend_bias: Optional[float],
    ) -> "OrderedDict[str, Any]":
        win = self._window
        k = self._k
        # FR-063: "now" is the current bar's ENGINE index (the window tail -- `emit` advances the
        # window before this runs), never the occupancy `bar_index`.
        now = int(win[-1].index) if win else 0
        # Window SATURATION, not "too short to look": once the trailing window is full, older
        # structure scrolls out and a False presence reading may be a boundary artifact. True
        # for all but the first ~smc_max_window bars, so it marks warmup, not a filterable
        # subset -- see the module docstring, and use `{f}_age_bars` against `smc_window_len`
        # for real boundary proximity.
        truncated = len(win) >= self._max_window
        out: "OrderedDict[str, Any]" = OrderedDict()
        out["smc_window_len"] = len(win)
        out["smc_max_window"] = self._max_window
        out["smc_swing_window"] = k

        if len(win) < 3:  # structural: three-bar swing window
            for fam in ZONE_FAMILIES:
                out.update(_zone_block(fam, None, 0.0, close, atr_abs, now, truncated))
            out.update(self._level_block(close, atr_abs, empty=True))
            out.update(self._choch_block(break_of_structure, trend_bias))
            return out

        events = _find_break_events(win, k) if self.cfg.memoize_break_events else None

        fvg_zone = find_active_fvg(win)
        out.update(
            _zone_block("fvg", fvg_zone, fvg_distance(win, atr_abs), close, atr_abs, now, truncated)
        )

        ob_zone = find_active_order_block(win, k, events)
        out.update(
            _zone_block(
                "order_block",
                ob_zone,
                order_block_distance(win, k, atr_abs, events),
                close,
                atr_abs,
                now,
                truncated,
            )
        )

        brk_zone = find_active_breaker(win, k, events)
        out.update(
            _zone_block(
                "breaker",
                brk_zone,
                breaker_distance(win, k, atr_abs, events),
                close,
                atr_abs,
                now,
                truncated,
            )
        )

        mit_zone = find_active_mitigation_block(win, k, events)
        out.update(
            _zone_block(
                "mitigation",
                mit_zone,
                mitigation_block_distance(win, k, atr_abs, events),
                close,
                atr_abs,
                now,
                truncated,
            )
        )

        out.update(self._level_block(close, atr_abs, empty=False))
        out.update(self._choch_block(break_of_structure, trend_bias))
        return out

    def _level_block(self, close: float, atr_abs: float, *, empty: bool) -> "OrderedDict[str, Any]":
        hist = self._d1.parent_history
        if empty:
            pdh_d = pdl_d = eqh_d = eql_d = 0.0
            eqh_p = eql_p = 0.0
            prev_day = None
        else:
            pdh_d, pdl_d = pdh_pdl_distance(close, hist, atr_abs)
            eqh_d, eql_d = eqh_eql_distance(
                self._window,
                self._k,
                atr_abs,
                tolerance_atr=self.cfg.eqh_eql_tolerance_atr,
                max_swings=self.cfg.eqh_eql_max_swings,
            )
            eqh_p, eql_p = eqh_eql_present(
                self._window,
                self._k,
                atr_abs,
                tolerance_atr=self.cfg.eqh_eql_tolerance_atr,
                max_swings=self.cfg.eqh_eql_max_swings,
            )
            prev_day = hist[-1] if hist else None
        out: "OrderedDict[str, Any]" = OrderedDict()
        out["pdh_present"] = prev_day is not None
        out["pdh_price"] = float(prev_day.high) if prev_day is not None else None
        out["pdh_distance"] = float(pdh_d)
        out["pdl_present"] = prev_day is not None
        out["pdl_price"] = float(prev_day.low) if prev_day is not None else None
        out["pdl_distance"] = float(pdl_d)
        out["pdh_pdl_day_ts"] = prev_day.timestamp.isoformat() if prev_day is not None else None
        # EQH/EQL presence comes from the canonical finder (levels.eqh_eql_present, FM-101/102).
        # CORRECTED 2026-10-08 (CH-feature-semantic-fixes-v7): it was inferred from a non-zero
        # distance, but eqh_eql_distance also returns 0.0 when price sits ON the cluster level, so
        # "on the level" was recorded as "no cluster".
        out["eqh_present"] = bool(eqh_p)
        out["eqh_distance"] = float(eqh_d)
        out["eql_present"] = bool(eql_p)
        out["eql_distance"] = float(eql_d)
        return out

    def _choch_block(self, bos: Optional[float], tb: Optional[float]) -> "OrderedDict[str, Any]":
        """CHoCH is JOINED from the canonical pipeline columns, never re-derived here.

        `change_of_character` (`smc/choch.py:20`) is pure algebra over `break_of_structure`
        (FM-057) and `trend_bias` (FM-054), both canonical pipeline columns. When the caller
        cannot supply them the value is null and `choch_basis` says so — it is NOT silently
        computed from a locally-invented BOS, which would fork from the canonical feature and
        reopen the ontology's BOS/CHoCH detection-state-machine exclusion
        (`market_ontology.yaml:32`).
        """
        out: "OrderedDict[str, Any]" = OrderedDict()
        if bos is None or tb is None:
            out["choch_value"] = None
            out["choch_basis"] = "UNAVAILABLE_NO_PIPELINE_COLUMNS"
            out["break_of_structure"] = None
            out["trend_bias"] = None
        else:
            out["choch_value"] = float(change_of_character(float(bos), float(tb)))
            out["choch_basis"] = "PIPELINE_FM057_FM054"
            out["break_of_structure"] = float(bos)
            out["trend_bias"] = float(tb)
        return out

    # ---- io ------------------------------------------------------------------------------

    def _write(self, rec: "OrderedDict[str, Any]") -> None:
        self._buffer.append(rec)
        self._rows += 1
        if len(self._buffer) >= self.cfg.flush_every:
            self.flush()

    def flush(self) -> None:
        if not self._buffer:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8", newline="\n") as fh:
            for rec in self._buffer:
                fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        self._buffer.clear()
        if self._manifest is not None:
            self._manifest["rows"] = self._rows
            self._write_manifest()

    def close(self) -> dict:
        """Flush and return a small run manifest."""
        self.flush()
        if self._manifest is not None:
            from datetime import datetime, timezone
            if self.cfg.write_parquet and self._rows:
                try:
                    from utils.parquet_store import compact_jsonl, parquet_available, projection_path
                    if parquet_available():
                        pm = compact_jsonl(self._path, verify=True)
                        self._manifest["parquet"] = {
                            "path": projection_path(self._path).name,
                            "rows": pm.get("rows"),
                            "verified": pm.get("verified"),
                        }
                except Exception as exc:  # noqa: BLE001 -- observation must never break a run
                    logger.warning("run-trace parquet projection failed (JSONL kept): %s", exc)
                    self._manifest["parquet"] = {"error": str(exc)}
            self._manifest["status"] = "finished"
            self._manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
            self._manifest["rows"] = self._rows
            self._write_manifest()
        return {
            "path": str(self._path),
            "rows": self._rows,
            "schema_version": self.cfg.schema_version,
            "identity": dict(self._identity),
        }

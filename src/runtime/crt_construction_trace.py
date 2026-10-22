"""crt_construction_trace.py — the v4 `CRTConstructionTrace`: engine vs ontology, per bar.

CH-v4-dual-construction-crt-trace-2026-08-30. SEM-TBD (allocate via Semantic OS before
promotion; not yet registered — see module docstring "AUTHORITY" section).

WHAT THIS IS
------------
SCHEMA 3 (B5b): explicit shared-constructor observation beside an optional
independent comparison. Schema 2 and the historical comparison contract below
remain supported unchanged. Shared-only mode never constructs the old resolver,
and never presents the engine's answer as independent ontology agreement.

`crt_engine_v2.py` (the EXECUTION authority) and `configs/formulas/market_crt_states.yaml` +
`features/crt_state_resolver.py` (the declarative MEANING layer) independently construct a CRT
state for every bar, and disagree substantially: F-069 measured 88.16% agreement as a one-off
study; F-086 measured the dwell gap directly (resolver RANGE 21,745 vs engine RANGE 35,159).
Neither number is a per-bar record — both are corpus-level aggregates from offline replay
scripts. This module emits one flat JSONL record per bar carrying BOTH constructions' answers,
plus the engine's own threshold-level gate trace for that bar, so "where and why do execution
and meaning diverge" becomes a query instead of a research program.

WHAT IS GENUINELY NEW (and what is merely joined)
-------------------------------------------------
1. **Per-bar identity for the comparison.** Every prior measurement (F-069, F-086,
   `scripts/research/run_crt_state_on_mt5_xauusd.py`) is a corpus-level aggregate. This is the
   first per-bar record with run identity, joinable to `v3`'s `bar_structure_snapshot` by
   `run_id` + `bar_index`.
2. **Almost nothing else is new code.** (v2.0.0 amends this: `CRTStateResolver.resolve_metadata()`
   is genuinely new — see "SCHEMA v2.0.0" below. Everything named in this item remains a join.)
   The ontology label is JOINED from `CRTStateResolver.resolve()`
   (unmodified, called with `injection="none"` — see RISK 1 below). The gate detail is JOINED
   from `CRTBaselineTraceHooks` (`runtime/crt_baseline_trace.py`), an EXISTING, already-decision-
   neutral, already-tested (`tests/test_crt_baseline_trace.py`) engine facility that has existed
   since before this module and was previously only reachable from one-off analysis scripts
   (`scripts/analysis/xauusd_crt_baseline_trace.py`). This module is a JOIN + persistence layer
   over two already-built read paths, not a new construction.

SCHEMA v2.0.0 — the ResolverEngine envelope
--------------------------------------------
v1.0.0 carried only the resolver's FINAL LABEL (`ontology_state`), which collapses the
interesting part: a disagreement was visible but never explicable. v2.0.0 widens the row into
a non-contradictory ENVELOPE — `engine.*` (the execution authority's state, every transition
taken on the bar, and its live indicator context) beside `resolver.*` (the L2 feature-state
map, per-state predicate affinity, continuous-gate outcomes, and the projected funnel site).

The invariant that makes one row able to hold both: **the resolver contributes `F_t | S_t`,
never a rival `S_t`.** `resolve_metadata()` deliberately returns no state label. The engine
owns `S_t`; this row does not adjudicate between the two constructions, it exhibits them.
That is a FORMALIZATION of the already-adjudicated INTENTIONAL SEMANTIC SEPARATION, not a
resolution of it — F-069's construction difference stays OPEN.

`engine.transitions` is a LIST because `try_shadow_resume` (`crt_engine_v2.py:1094-1105`)
performs two transitions inside one `process_candle`; a "last transition" scalar would drop
the intermediate one silently — the F-056/F-079/F-083/F-085 silent-gap class.

Legacy `ontology_state` / `agree` / `divergence_pair` are RETAINED (backward lineage), joined
by `agree_scope` so a reader cannot mistake that feature-conditioned diagnostic for a verdict
on engine truth.

OBSERVATION ONLY — the invariant this module exists under
---------------------------------------------------------
- `crt_construction_trace.enabled` defaults to **false** in every config.
- The resolver call and the baseline-trace read both happen AFTER `CRTEngine.process_candle`
  has already returned for this bar. Nothing produced here is consumed by the backtest loop.
- `engine.baseline_trace` attachment is itself decision-neutral by the PRE-EXISTING contract at
  `crt_baseline_trace.py`'s own docstring: "Does NOT recompute features, re-evaluate guards, or
  mutate CRT control flow." This module inherits that guarantee rather than re-proving it.
- CORRECTED 2026-09-05 (CH-resolver-engine-envelope): this docstring previously cited
  `tests/test_crt_construction_trace.py::test_decision_neutrality_full_corpus` as the parity
  re-proof. **That test has never existed** — the citation was to an unwritten artifact, which
  is the same declared-but-unexecuted class as F-083 (a contract naming evidence nothing
  produced). The parity proof that DOES exist is the 3-arm A/B/C run in
  `scripts/research/emit_dual_construction_trace.py` (active config / section OFF / section ON,
  compared via `scripts/analysis/v3_config_parity.py::compare` with a non-vacuity row-count
  gate). Neutrality of the v2.0.0 resolver envelope specifically is pinned by
  `tests/test_resolver_metadata.py::test_behavior_neutral`; row shape by
  `tests/test_crt_construction_trace_envelope.py`.

RISK 1 — INJECTION MUST STAY OFF (load-bearing)
------------------------------------------------
`CRTStateResolver.resolve()` accepts `engine_state_to=` / `engine_reset=` kwargs, documented
"Research-shadow only" — they inject the ENGINE's answer into the resolver's decision. F-069
records that the historical instrument ran with unconditional injection and produced 64-99%
"agreement" figures that "never measured configuration alone." This module NEVER passes either
kwarg (`_ONTOLOGY_INJECTION = "none"`, asserted in `__init__`). If agreement ever reads far above
F-069's 88.16% baseline on the same corpus, injection has leaked back in — treat that as a defect
in this module, not a finding about the ontology.

RISK 2 — RESOLVER EXECUTION/RESOLUTION ARE EXPECTED-ZERO
-----------------------------------------------------------
`market_crt_states.yaml`'s own header: the shadow resolver's EXECUTION gate fail-closes without
a risk-score feature, which the canonical pipeline vector does not carry. So `ontology_state`
will show 0 EXECUTION/RESOLUTION bars on any corpus, and every engine EXECUTION/RESOLUTION bar
will read as a disagreement. This is EXPECTED per the ontology's own documented limitation, not
a defect this module or a future reader should "discover" as a finding.

RISK 3 — 9 ONTOLOGY STATES vs 12 ENGINE STATES
-------------------------------------------------
`market_crt_states.yaml` defines 9 M15 states. `state_identity.py`'s `CRTState` enum carries 12
(F-075 added 3 parent-CRT states — RANGE_C1/MANIPULATION_C2/DISTRIBUTION_C3 — as a declared
DISJOINT sub-graph on a separate HTF track, already present in `v3`'s `parent_crt_state` field).
`agree` compares `engine_state` only against the 9 M15 states; parent-CRT is out of scope here
by construction, not by omission.

AUTHORITY
---------
Per CLAUDE.md §6.5 Authority Ladder: this module grants **information**, never economic value,
never production authority, never architecture justification. Per §6.6: it introduces no new
market quantity — both constructions it joins already exist and are independently authoritative
within their own scope; this module changes neither's meaning. A SEM id for the JOIN itself
(not for either construction) should be allocated through the Semantic OS registry before any
downstream program cites this stream as evidence — deliberately left unregistered pending that.
"""

from __future__ import annotations

import dataclasses
import json
import logging
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("CRT.ConstructionTrace")

TRACE_SCHEMA_VERSION = "2.0.0"  # preserved legacy default; schema 3 is explicitly selected
CURRENT_TRACE_SCHEMA_VERSION = "3.0.0"
TRACE_HISTORY = frozenset({"1.0.0", "2.0.0", "3.0.0"})
EMITTABLE_TRACE_VERSIONS = frozenset({TRACE_SCHEMA_VERSION, CURRENT_TRACE_SCHEMA_VERSION})
EMITTED_BY = "runtime.crt_construction_trace"

#: The 9 M15 CRT states `market_crt_states.yaml` defines. Frozen here rather than read from the
#: resolver at emit time so a value outside this set is loud (a KeyError from `.remove`-style
#: strict checks would be a schema drift signal, not silently absorbed).
ONTOLOGY_M15_STATES = frozenset(
    {"RANGE", "SWEEP", "DISPLACEMENT", "SHADOW_PENDING", "EXPANSION",
     "RETEST", "EXECUTION", "RESOLUTION", "EXPIRED"}
)

#: Hard-pinned — see module docstring RISK 1. Never override from a caller.
_ONTOLOGY_INJECTION = "none"


def _require(section: dict, key: str) -> Any:
    """Strict config accessor — CLAUDE.md §6.5 forbids silent defaults for new behavioural keys."""
    if key not in section:
        raise KeyError(
            f"crt_construction_trace.{key} is required (no silent default). "
            "Add it to the production config crt_construction_trace section."
        )
    return section[key]


@dataclass(frozen=True)
class ConstructionTraceConfig:
    """Resolved `crt_construction_trace` config. Frozen: read once at construction."""

    enabled: bool
    schema_version: str
    output_dir: str
    filename_suffix: str
    flush_every: int
    ontology_source: str
    record_engine_gates: bool
    emit_on_warmup_bars: bool
    record_resolver_engine: bool
    comparison_mode: str = "independent"  # historical schema-2 compatibility

    def __post_init__(self):
        if self.schema_version not in EMITTABLE_TRACE_VERSIONS:
            raise ValueError("unsupported construction trace schema_version")
        if self.comparison_mode not in {"independent", "shared_only"}:
            raise ValueError("comparison_mode must be independent or shared_only")
        if self.schema_version == TRACE_SCHEMA_VERSION and self.comparison_mode != "independent":
            raise ValueError("schema 2 supports only independent comparison")

    @classmethod
    def from_prod_config(cls, version: Optional[str] = None) -> Optional["ConstructionTraceConfig"]:
        """None when the section is absent (v3 and earlier) or `enabled` is false.

        Mirrors `bar_structure_snapshot.SnapshotConfig.from_prod_config`'s discipline exactly:
        absent section -> None (predates this feature), present-but-incomplete -> fail fast.
        """
        from config_layer.production_config import get_prod_section

        try:
            section = get_prod_section("crt_construction_trace", version=version)
        except (RuntimeError, KeyError):
            return None
        if not bool(_require(section, "enabled")):
            return None
        declared = str(_require(section, "schema_version"))
        if declared not in EMITTABLE_TRACE_VERSIONS:
            raise ValueError(
                f"crt_construction_trace.schema_version={declared!r} does not match this "
                f"module's supported versions {sorted(EMITTABLE_TRACE_VERSIONS)!r}. A schema change is "
                "a governed edit, not a config typo."
            )
        injection = str(_require(section, "injection"))
        if (declared == TRACE_SCHEMA_VERSION and
                section.get("comparison_mode", "independent") != "independent"):
            raise ValueError("schema 2 supports only independent comparison_mode")
        if injection != _ONTOLOGY_INJECTION:
            raise ValueError(
                f"crt_construction_trace.injection={injection!r} is not allowed — this module "
                f"hard-pins {_ONTOLOGY_INJECTION!r} (see module docstring RISK 1). The config "
                "key exists so intent is legible in the JSON, not to make injection selectable."
            )
        return cls(
            enabled=True,
            schema_version=declared,
            output_dir=str(_require(section, "output_dir")),
            filename_suffix=str(_require(section, "filename_suffix")),
            flush_every=int(_require(section, "flush_every")),
            ontology_source=str(_require(section, "ontology_source")),
            record_engine_gates=bool(_require(section, "record_engine_gates")),
            emit_on_warmup_bars=bool(_require(section, "emit_on_warmup_bars")),
            record_resolver_engine=bool(_require(section, "record_resolver_engine")),
            comparison_mode=(str(_require(section, "comparison_mode"))
                             if declared == CURRENT_TRACE_SCHEMA_VERSION else "independent"),
        )


def _state_name(state: Any) -> Optional[str]:
    """Normalise a CRT state to its NAME. Mirrors `bar_structure_snapshot._state_name` exactly
    so the two modules agree on how a state prints regardless of enum-vs-str input."""
    if state is None:
        return None
    return getattr(state, "name", None) or str(state)


class ConstructionTraceEmitter:
    """Streaming per-bar dual-construction record writer. One instance per run per instrument.

    In independent mode owns a `CRTStateResolver` (constructed once; NEVER passed injection kwargs at call time —
    see module docstring RISK 1) and, when `record_engine_gates` is true, a
    `CRTBaselineTraceHooks` that the caller must attach to `engine.baseline_trace` and enable
    before each `process_candle()` call this module will trace.
    """

    def __init__(
        self,
        cfg: ConstructionTraceConfig,
        *,
        run_id: str,
        instrument: str,
        timeframe: str,
        corpus_path: str,
        corpus_hash: str,
        config_version: str,
        config_hash: str,
        ontology_version: Any,
    ) -> None:
        from features.crt_state_resolver import CRTStateResolver

        self.cfg = cfg
        self._resolver = (CRTStateResolver(instrument=instrument, config_path=cfg.ontology_source)
                          if cfg.comparison_mode == "independent" else None)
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
                ("ontology_source", cfg.ontology_source),
                ("ontology_version", ontology_version),
            ]
        )
        self._buffer: list = []
        self._rows = 0
        self._agree_count = 0
        self._compared_count = 0

    # ---- path / stats --------------------------------------------------------------------

    @property
    def path(self) -> Path:
        return self._path

    @property
    def rows_written(self) -> int:
        return self._rows

    @property
    def agreement_rate(self) -> Optional[float]:
        """Running agreement over M15-scoped comparisons only (RISK 3). None until any exist."""
        if self._compared_count == 0:
            return None
        return self._agree_count / self._compared_count

    # ---- baseline-trace hook factory ------------------------------------------------------

    def new_gate_hooks(self):
        """A fresh `CRTBaselineTraceHooks`, or None if `record_engine_gates` is false.

        Caller attaches the result to `engine.baseline_trace` and toggles `.enabled` per bar
        (mirrors the established pattern in `scripts/analysis/xauusd_crt_baseline_trace.py`).
        A caller that never calls this and never attaches anything is unaffected — the engine's
        own `self.baseline_trace` defaults to None regardless of this module's existence.
        """
        if not self.cfg.record_engine_gates:
            return None
        from runtime.crt_baseline_trace import CRTBaselineTraceHooks

        hooks = CRTBaselineTraceHooks()
        hooks.enabled = True
        return hooks

    # ---- emission --------------------------------------------------------------------------

    def emit_warmup(self, bar_index: int, timestamp) -> None:
        """Identity-only row for a warmup bar, so `bar_index` stays gapless (mirrors
        `bar_structure_snapshot.emit_warmup`'s reasoning)."""
        if not self.cfg.enabled or not self.cfg.emit_on_warmup_bars:
            return
        rec = OrderedDict(self._identity)
        rec["bar_index"] = int(bar_index)
        rec["timestamp"] = timestamp.isoformat() if timestamp is not None else None
        rec["emitted_by"] = EMITTED_BY
        rec["phase"] = "WARMUP"
        rec["engine_state_before"] = None
        rec["engine_state_after"] = None
        rec["engine_action"] = None
        rec["engine_reason"] = None
        rec["ontology_state"] = None
        rec["agree"] = None
        rec["divergence_pair"] = None
        rec["engine_gates"] = None
        # v2.0.0: same columns as a LIVE row, all None — a warmup bar is identity-only, and a
        # uniform row shape means a reader never has to branch on `phase` to parse a record.
        rec["agree_scope"] = "m15_ontology_injection_none"
        rec["engine.crt_state"] = None
        rec["engine.transitions"] = None
        rec["engine.live_context"] = None
        rec["resolver.feature_vector"] = None
        rec["resolver.l2_map"] = None
        rec["resolver.predicate_affinity"] = None
        rec["resolver.continuous_passed"] = None
        rec["resolver.projected_site"] = None
        rec["resolver.supply_ok"] = None
        rec["resolver.missing_when"] = None
        rec["producer_id"] = "resolver_engine_v1"
        if self.cfg.schema_version == CURRENT_TRACE_SCHEMA_VERSION:
            self._shared_fields(rec, None, timestamp, warmup=True)
        self._write(rec)

    def emit(
        self,
        *,
        bar_index: int,
        timestamp,
        htf_id: Optional[str],
        engine_state_before,
        engine_state_after,
        engine_action: Optional[str],
        engine_reason: Optional[str],
        feature_dict: Optional[dict],
        gate_hooks,
        engine_live: Optional[dict] = None,
        transitions: Optional[list] = None,
        engine=None,
    ) -> None:
        """Build and write the full record for one processed bar.

        Called AFTER `CRTEngine.process_candle` has returned. `feature_dict` is the canonical
        vector as a name->value mapping for THIS bar, or None on a lookup miss (the ontology
        side is then recorded as `ontology_state=None`,
        `divergence_pair="ENGINE:X|ONTO:NO_FEATURES"` rather than silently skipped — a missing
        feature row is itself information, not a gap to paper over).
        """
        if not self.cfg.enabled:
            return

        eng_before = _state_name(engine_state_before)
        eng_after = _state_name(engine_state_after)

        onto_reason = "NO_FEATURES"
        if self.cfg.comparison_mode == "shared_only":
            onto_state = None
            onto_reason = "COMPARISON_DISABLED"
        elif feature_dict is None:
            onto_state = None
        else:
            # Never let a resolver failure (schema drift, an unexpected corpus, a future
            # predicate-validation error) take the backtest down with it -- this is an
            # observation sidecar, same discipline as `_build_bar_structure_emitter`
            # ("Construction failure NEVER breaks a backtest"). Degrades to
            # `ontology_state=None` (recorded via `divergence_pair`), never re-raises.
            try:
                onto_state = self._resolver.resolve(
                    feature_dict, timestamp=timestamp, htf_id=htf_id
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "CRTStateResolver.resolve() failed at bar_index=%s (recorded as "
                    "ontology_state=None, backtest unaffected): %s", bar_index, exc,
                )
                onto_state = None
                onto_reason = "RESOLVER_ERROR"

        # ---- resolver envelope (v2.0.0): F_t | S_t, never a rival S_t ----
        # OBSERVATION ONLY, and degrades the same way `resolve()` above does: this is a
        # sidecar, so a resolver failure records an absent envelope rather than taking the
        # backtest down. `resolve_metadata` is proven not to disturb the resolver's own
        # sequence (tests/test_resolver_metadata.py::test_behavior_neutral), so calling it
        # beside `resolve()` on the same bar cannot perturb `ontology_state`.
        resolver_meta = None
        if (self.cfg.comparison_mode == "independent" and
                self.cfg.record_resolver_engine and feature_dict is not None):
            try:
                resolver_meta = self._resolver.resolve_metadata(
                    feature_dict, timestamp=timestamp
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "CRTStateResolver.resolve_metadata() failed at bar_index=%s (recorded as "
                    "resolver.* = None, backtest unaffected): %s", bar_index, exc,
                )

        rec = OrderedDict(self._identity)
        rec["bar_index"] = int(bar_index)
        rec["timestamp"] = timestamp.isoformat() if timestamp is not None else None
        rec["emitted_by"] = EMITTED_BY
        rec["phase"] = "LIVE"
        rec["engine_state_before"] = eng_before
        rec["engine_state_after"] = eng_after
        rec["engine_action"] = engine_action
        rec["engine_reason"] = engine_reason
        rec["ontology_state"] = onto_state

        # ---- comparison (RISK 3: engine state must be one of the 9 M15 states to count) ----
        if onto_state is None:
            rec["agree"] = None
            rec["divergence_pair"] = f"ENGINE:{eng_after}|ONTO:{onto_reason}"
        elif eng_after not in ONTOLOGY_M15_STATES:
            # Parent-CRT / out-of-vocabulary engine state — not comparable (RISK 3), not a
            # disagreement. Recorded, not silently dropped.
            rec["agree"] = None
            rec["divergence_pair"] = f"ENGINE:{eng_after}|ONTO:{onto_state}|OUT_OF_SCOPE"
        else:
            agree = eng_after == onto_state
            rec["agree"] = agree
            rec["divergence_pair"] = None if agree else f"ENGINE:{eng_after}|ONTO:{onto_state}"
            self._compared_count += 1
            if agree:
                self._agree_count += 1

        # ---- engine gate detail (RISK: cost -- measured separately, see verification) ----
        if gate_hooks is not None and self.cfg.record_engine_gates:
            from runtime.crt_baseline_trace import _jsonable

            rec["engine_gates"] = [
                _jsonable(dataclasses.asdict(g)) for g in gate_hooks.guards
            ]
        else:
            rec["engine_gates"] = None

        # ---- v2.0.0 envelope: both constructions, side by side, non-contradictory ----
        # `engine.*` is the EXECUTION authority's answer; `resolver.*` is the feature-
        # conditioned view beside it. The legacy `ontology_state`/`agree`/`divergence_pair`
        # above are RETAINED for backward lineage, and `agree_scope` exists so no reader
        # mistakes that feature-conditioned diagnostic for a verdict on engine truth.
        rec["agree_scope"] = "m15_ontology_injection_none"
        rec["engine.crt_state"] = eng_after
        # A list, never a scalar: `try_shadow_resume` fires TWO transitions inside one
        # `process_candle` (crt_engine_v2.py:1094-1105), so a "last transition" field would
        # silently drop the intermediate one. Empty list = bar had none; None = caller did
        # not supply the capture at all. Absent and empty are different facts.
        rec["engine.transitions"] = transitions
        rec["engine.live_context"] = engine_live
        rec["resolver.feature_vector"] = resolver_meta.feature_vector if resolver_meta else None
        rec["resolver.l2_map"] = resolver_meta.l2_map if resolver_meta else None
        rec["resolver.predicate_affinity"] = (
            resolver_meta.predicate_affinity if resolver_meta else None
        )
        rec["resolver.continuous_passed"] = (
            resolver_meta.continuous_passed if resolver_meta else None
        )
        rec["resolver.projected_site"] = (
            resolver_meta.projected_funnel_site if resolver_meta else None
        )
        rec["resolver.supply_ok"] = resolver_meta.supply_ok if resolver_meta else None
        rec["resolver.missing_when"] = (
            list(resolver_meta.missing_when) if resolver_meta else None
        )
        rec["producer_id"] = "resolver_engine_v1"

        if self.cfg.schema_version == CURRENT_TRACE_SCHEMA_VERSION:
            self._shared_fields(rec, engine, timestamp)

        self._write(rec)

    def _shared_fields(self, rec, engine, timestamp, *, warmup=False):
        """Schema-3 observation only; never enable or advance a constructor."""
        rec["producer_id"] = "shared_construction_trace_v3"
        rec["comparison_mode"] = self.cfg.comparison_mode
        if self.cfg.comparison_mode == "shared_only":
            rec["agree_scope"] = "comparison_disabled_shared_observation"
        observed = {"status": "WARMUP" if warmup else "NO_ENGINE",
                    "engine_bar_index": None, "step": None, "handover_id": None}
        if not warmup and engine is not None:
            try:
                observed["engine_bar_index"] = engine.state.current_candle_index
                adapter = getattr(engine, "_construction_resolver", None)
                if adapter is None:
                    observed["status"] = "NOT_SELECTED"
                else:
                    if adapter._host is not engine:
                        raise ValueError("shared trace adapter belongs to a different engine")
                    supplied = adapter.observe(timestamp=timestamp)
                    observed = {key: supplied[key] for key in observed}
            except Exception as exc:  # observation errors cannot alter the completed decision
                logger.warning("Shared construction observation unavailable: %s", exc)
                observed["status"] = "READ_ERROR"
        rec["construction.source"] = "shared_constructor"
        rec["construction.status"] = observed["status"]
        rec["construction.engine_bar_index"] = observed["engine_bar_index"]
        rec["construction.step"] = observed["step"]
        rec["construction.handover_id"] = observed["handover_id"]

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

    def close(self) -> dict:
        """Flush and return a small run manifest."""
        self.flush()
        manifest = {
            "path": str(self._path),
            "rows": self._rows,
            "schema_version": self.cfg.schema_version,
            "identity": dict(self._identity),
            "agreement_rate": self.agreement_rate,
            "compared_count": self._compared_count,
        }
        if self.cfg.schema_version == CURRENT_TRACE_SCHEMA_VERSION:
            manifest["comparison_mode"] = self.cfg.comparison_mode
        return manifest

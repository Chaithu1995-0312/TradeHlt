"""
CRT State Resolver — Layer 5 of the semantic pipeline (2026-07-24).

PURPOSE
-------
Resolve the 9 CRT state machine states from DECLARED FEATURE STATES, using a
config-driven predicate system. Given a per-bar feature vector (canonical 39-dim),
determine which CRT state the bar belongs to.

This is a MARKET REALITY layer — it runs alongside the CRT engine, not replacing it.
The CRT engine (crt_engine_v2.py) remains the execution authority for live trading.

DESIGN
------
1. Reads ``configs/formulas/market_crt_states.yaml`` for state definitions,
   feature references, valid transitions, and tunable thresholds.
2. Uses ``FeatureStateEncoder`` (feature_states.py) to convert raw feature values
   into declared semantic states from ``configs/formulas/market_ontology.yaml``.
3. Evaluates state predicates per-bar: a bar matches a CRT state if, for every
   feature in the state's ``when`` block, the feature's current state is in the
   allowed list (AND across features, OR within a state list).
4. First-match precedence: states are evaluated in the order defined in config
   (most specific first). RANGE is the default/ground state.
5. Memory states (SHADOW_PENDING, EXPIRED, RESOLUTION) cannot be resolved from a
   single bar's features — they require the resolver to maintain a state machine
   that tracks the engine's progression across the valid_transitions graph.

USAGE
-----
    resolver = CRTStateResolver(instrument="XAUUSD")
    state = resolver.resolve(feature_vector, timestamp=ts)  # returns CRT state name
    counts = resolver.counts                  # per-state bar count

LIFECYCLE (HTF / gap RESET → RANGE)
-----------------------------------
Mirrors the engine's narrative termination:

  * **HTF window change** (every ``lifecycle.htf_candles_per_range`` bars, or
    when an explicit ``htf_id`` changes) → force RANGE, **except** when current
    state is EXPANSION/RETEST (engine protects active setups).
  * **Session gap** (timestamp delta > ``lifecycle.gap_reset_minutes``) → always
    force RANGE (including EXPANSION).
  * **HTF reset from DISPLACEMENT** may set ``pending_displacement_active``
    (shadow memory) when ``shadow_on_htf_displacement_reset`` is true.

Optional ``force_reset=True`` applies an unconditional RANGE reset (exact event
replay / external gap signal).

THRESHOLD TUNING
----------------
The ``thresholds`` block in market_crt_states.yaml can be tuned to adjust which
bars match which CRT states. This is how you make the resolver's counts match
real market data:
  - Increase body_ratio_min → fewer DISPLACEMENT matches
  - Increase expansion_atr_min_distance → fewer EXPANSION matches
  - Decrease max_sweep_age_candles → fewer stale SWEEP matches

B1 SWEEP GEOMETRY (BEHAVIOR_CHANGE_AUTHORIZED 2026-08-05)
---------------------------------------------------------
``thresholds.sweep_geometry`` selects the RANGE→SWEEP founding detector:

  * ``htf_range`` (default) — engine ``RangeDetector.detect_sweep`` geometry:
    compare bar high/low/close against a frozen HTF active range
    (h_ref/l_ref = max high / min low of the range seed window). Research-shadow
    only; does not alter the production CRT engine or the 39-dim pipeline vector.
  * ``pipeline_swing`` — legacy: rely on FeaturePipeline ``liquidity_sweep``
    (last-swing refs). Kept for A/B regression against pre-B1 shadow behaviour.

Seed pre-warmup OHLC via ``seed_ohlc`` so the first active range matches the
engine's ``initialise_range(htf.seed_candles())`` path after BacktestRunner warmup.
"""

from __future__ import annotations

import dataclasses
import math
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

import yaml

from config_layer.state_identity import CRTState
from features.feature_schema import CANONICAL_FEATURES
from features.feature_states import FeatureStateEncoder
from features.registry import load_ontology
# SK-1 (2026-08-19): SP-001 arithmetic only. The resolver's own SEQUENCING and its
# market_crt_states.yaml graph are deliberately untouched — the F-069 construction difference
# stays OPEN as ontology node UNK-006 and is NOT resolved by this migration.
from structure.predicates import swept_high as _swept_high, swept_low as _swept_low

logger = logging.getLogger("CRT_STATE_RESOLVER")

# ── Config path (resolved relative to project root) ──────────────
_CRT_STATES_CONFIG = Path("configs/formulas/market_crt_states.yaml")

# YAML names the resolver already reads. Values come from CRTConfig; a literal
# left in market_crt_states.yaml is a second copy and is rejected.
SHARED_THRESHOLD_TO_CRT: dict[str, str] = {
    "range_atr_period": "atr_period",
    "body_ratio_min": "body_ratio_min",
    "atr_multiplier_min": "atr_multiplier_min",
    "atr_min_displacement": "atr_min_displacement",
    "expansion_atr_min_distance": "expansion_atr_min_distance",
    "retest_depth_max": "retest_depth_max",
    "max_sweep_age_candles": "max_sweep_age_candles",
    "max_expansion_age_candles": "max_expansion_age_candles",
    "max_expansion_age_hours": "max_expansion_age_hours",
    "score_threshold": "score_threshold",
    "soft_conf_max_candles": "soft_conf_max_candles",
    # STORY-83.11a: the engine's EXPANSION->RETEST geometry (config_layer.retest_geometry)
    # is reused by the resolver, so its remaining three thresholds are read here too.
    "retest_atr_depth_fraction": "retest_atr_depth_fraction",
    "retest_min_depth_atr_fraction": "retest_min_depth_atr_fraction",
    "max_displacement_strength": "max_displacement_strength",
}
SHARED_LIFECYCLE_TO_CRT: dict[str, str] = {
    "pending_displacement_ttl_candles": "pending_displacement_ttl_candles",
}
_CRT_INT_FIELDS = frozenset({
    "atr_period",
    "max_sweep_age_candles",
    "max_expansion_age_candles",
    "max_expansion_age_hours",
    "soft_conf_max_candles",
    "pending_displacement_ttl_candles",
})


def _crt_config_version(cfg: object) -> str | None:
    """Version stamped on the object, or on its provenance record when the
    frozen CRTConfig itself has no version field."""
    direct = getattr(cfg, "version", None)
    if direct:
        return str(direct)
    try:
        from config_layer.crt_config_provenance import get_provenance
        from config_layer.state_identity import CRTConfig
    except ImportError:
        return None
    if not isinstance(cfg, CRTConfig):
        return None
    version = get_provenance(cfg).version
    return str(version) if version else None


def coerce_crt_field(field: str, value: object) -> object:
    if isinstance(value, bool):
        return value
    if field in _CRT_INT_FIELDS:
        return int(value)  # type: ignore[arg-type]
    if isinstance(value, (int, float)):
        return float(value)
    return value


# ── Exception types ──────────────────────────────────────────────

class CRTStateResolverError(Exception):
    """Base exception for resolver errors."""


class ConfigLoadError(CRTStateResolverError):
    """Failed to load or parse the CRT states config."""


class PredicateValidationError(CRTStateResolverError):
    """A predicate references an unknown feature or state."""


class TransitionError(CRTStateResolverError):
    """An illegal state transition was attempted."""


# ── Data structures ──────────────────────────────────────────────

@dataclass(frozen=True)
class ResolverMetadata:
    """The resolver's per-bar `F_t | S_t` view: what the FEATURES say, not a competing state.

    Produced by `CRTStateResolver.resolve_metadata()` for the dual-construction trace
    (`runtime/crt_construction_trace.py`). Deliberately carries NO resolved state label — the
    engine owns `S_t`; this is the feature-conditioned diagnostic beside it, so one trace row
    can hold both constructions without contradicting itself.
    """

    l2_map: dict[str, str]              # the 19 L2 feature states (13 vector-bound + 6 supplied)
    feature_vector: dict[str, float]    # the caller's normalized dict, echoed for the row
    predicate_affinity: dict[str, bool]  # state -> its `when:` clauses matched this bar
    continuous_passed: dict[str, bool]   # state -> `_continuous_gates_pass` on the raw values
    projected_funnel_site: Optional[str]  # `_resolve_from_features` site AT CURRENT MEMORY
    supply_ok: bool
    missing_when: tuple[str, ...]       # required `when:` names neither supplied nor waived
    config_source: str                  # instrument name, or "caller-supplied"
    config_version: Optional[str]       # set when the CRTConfig carries a version


@dataclass
class CRTStateMemory:
    """Stateful memory carried between bar resolutions.

    This mirrors EngineState from crt_engine_v2.py but uses only the subset
    needed for CRT state resolution — no trade state, no risk scores.
    """
    current_state: str = "RANGE"
    sweep_candle_index: int = -1           # last sweep candle index
    displacement_candle_index: int = -1    # last displacement candle index
    displacement_candle_close: float = 0.0  # displacement close price
    # STORY-83.11a: displacement candle high-low (engine Candle.wick_size), for the reused
    # [PATCH 7] strength check. 0.0 = unknown -> strength check skipped (engine semantics).
    displacement_candle_range: float = 0.0
    displacement_direction: int = 0        # +1 LONG / -1 SHORT at DISPLACEMENT entry
    retest_candle_index: int = -1          # last retest candle index
    expansion_entry_index: int = -1        # candle index when EXPANSION was entered
    expansion_entry_ts: Optional[Any] = None  # timestamp when EXPANSION was entered
    pending_displacement_active: bool = False  # cross-window shadow memory
    pending_displacement_formed_idx: int = -1
    pending_displacement_dir: str = "NONE"
    # STORY-83.11a: engine keeps the whole pending_displacement_candle; the resolver keeps the
    # one field the reused RETEST geometry needs (high-low), restored on shadow resume.
    pending_displacement_range: float = 0.0
    pending_displacement_ttl: int = 0      # bars remaining for shadow memory
    pending_displacement_created_idx: int = -1  # skip TTL tick on create bar (engine)
    # Mode-C founding: candle index of the RANGE->SHADOW_PENDING bar, the confirming sweep the
    # engine installs as `sweep_event` (try_range_to_shadow_pending). Restored into
    # sweep_candle_index on shadow resume, with displacement_candle_index from
    # pending_displacement_formed_idx, so founding rows carry both bars. -1 = none.
    pending_sweep_candle_index: int = -1
    # 2026-10-16: inputs of the engine's retrace / 1.618 extension reset
    # (config_layer.reset_geometry). None = unknown -> that rule is skipped, as the engine
    # skips it without a displacement candle / sweep. Sweep price follows detect_sweep:
    # the swept high (SHORT) or low (LONG) of the sweep bar.
    displacement_candle_open: Optional[float] = None
    sweep_price: Optional[float] = None
    pending_displacement_open: Optional[float] = None
    pending_displacement_close: Optional[float] = None
    pending_sweep_price: Optional[float] = None
    setup_reset_count: int = 0             # retrace / extension resets (engine ResetLogic rule)
    trade_active: bool = False             # EXECUTION → RESOLUTION tracking
    candle_index: int = 0
    # ── Lifecycle memory (HTF / gap) ────────────────────────────
    active_htf_id: str = ""                # last seen HTF window id
    htf_bars_in_window: int = 0            # bars pushed into current HTF buffer
    last_timestamp: Optional[Any] = None   # prior bar ts for gap detection
    last_reset_reason: str = ""            # most recent RESET reason (debug)
    htf_reset_count: int = 0
    gap_reset_count: int = 0
    forced_reset_count: int = 0
    # ── B1 HTF-range sweep memory (engine active_range + candle_buffer) ──
    # h_ref/l_ref frozen between resets; buffer holds recent OHLC for rebuild.
    range_h_ref: float = 0.0
    range_l_ref: float = 0.0
    range_ready: bool = False
    # Engine: active_range.htf_candle_id — frozen WITH the range, NOT advanced
    # during protected EXPANSION/RETEST. Post-protect, stale range_htf_id forces
    # RESET even if active_htf_id already caught up (ResetLogic.should_reset).
    range_htf_id: str = ""
    ohlc_buffer: list = field(default_factory=list)  # list[tuple[o,h,l,c]]
    # Warmup HTFBuilder-equivalent: non-overlapping completed windows for seed.
    seed_window_buf: list = field(default_factory=list)
    last_completed_seed: list = field(default_factory=list)
    last_completed_seed_htf_id: str = ""


# ── Resolver ─────────────────────────────────────────────────────

_LINKS_CONFIG = Path("configs/formulas/crt_resolver_links.yaml")

# `when:`-named features that are NOT vector-bound (ontology lineage.vector_key:
# []), mapped to what actually produces them. They are real pipeline outputs --
# just non-canonical columns, which a caller filtering to CANONICAL_FEATURES will
# silently drop. Naming the producer in the error turns "why is this missing?"
# into a one-line answer. Advisory text only; nothing branches on it.
_NON_VECTOR_PRODUCERS: dict[str, str] = {
    "retest_flag_e01": "FM-094 - FeaturePipeline.compute_canonical_structure_features; E01 lifecycle profile only",
    "retest_flag": "FM-061 - FeaturePipeline.compute_canonical_structure_features "
                   "(features/feature_pipeline.py:1030), non-canonical column",
    "displacement_flag": "FM-069 - FeaturePipeline.compute_canonical_structure_features "
                         "(features/feature_pipeline.py:1009), non-canonical column",
    "rsi_state": "FM-068 - FeaturePipeline.compute_indicators "
                 "(features/feature_pipeline.py:598), non-canonical column",
}

# ── Decision provenance: WHICH branch produced the state (CH-resolution-site) ──
#
# F-069 classified all 5,447 residual mismatches by MISMATCH CELL
# (engine_state -> resolver_state) and never by CODE PATH. Those are orthogonal:
# an `EXPANSION -> RANGE` mismatch can come from a TTL expiry, a dwell hold, or
# predicate exhaustion, and the cell cannot tell them apart. These ids name the
# REASON, not the output -- `sweep_age_expiry` and `ground_state_fallthrough`
# both return "RANGE" for opposite reasons and must never be merged.
#
# FOUR stages of resolve() can each decide, and later ones OVERWRITE earlier
# ones, so a site recorded only inside the funnel would bill a stage-3 rewrite
# to stage 2. `resolution_site` is the DECIDING stage: injection > validity >
# funnel. (Measured relevance: the largest single mismatch cell, EXPANSION->RANGE
# at 61.9% / 3,374 bars, is frequently a stage-3 rewrite, not a funnel return.)
#
# EXHAUSTIVENESS IS ENFORCED, not assumed: tests/research/test_rc003_distinct_object.py
# walks every ast.Return in _resolve_from_features and fails if one is not covered
# by a site here. A 17th unnamed return would silently under-attribute -- the same
# silent-gap class as F-056/F-079/F-083/F-085.
_RESOLUTION_SITES: tuple[str, ...] = (
    # stage 1 - lifecycle reset, returns from resolve() itself (:591) and never
    # enters the funnel. `else:` branch => pipeline_swing ONLY; under the default
    # htf_range a reset rebuilds the range and falls through, so a ZERO count here
    # on the active config is EXPECTED AND CORRECT, not a broken recorder.
    "lifecycle_reset_range",
    # stage 2 - funnel, pre-predicate (decided before any `when:` is evaluated)
    "ttl_expiry",
    "expansion_retest_geometry",   # STORY-83.11a: engine EXPANSION->RETEST rule, reused
    "expansion_dwell_hold",
    "execution_resolution",
    "execution_age_resolution",
    "sweep_age_expiry",
    "shadow_collapse_expansion",
    "shadow_leak_range",
    "htf_founding_shadow",
    "htf_founding_sweep",
    "funnel_displacement",
    "funnel_expansion",
    # stage 2 - funnel, predicate-derived (a `when:` block was evaluated)
    "funnel_entry_sweep_override",
    "sticky_protects_range_match",
    "predicate_match",
    "sticky_hold_no_match",
    "ground_state_fallthrough",
    # stage 3 - _apply_transition_validity rewrote the funnel's answer
    "transition_validity_rewrite",
    # stage 4 - engine-oracle injection overrode everything (diagnostic modes only)
    "engine_injection_shadow_pending",
    "engine_injection_expansion",
    "engine_injection_expansion_exit",
    "engine_injection_range_leave",
)

# The pre-predicate subset -- the answer to "how much of the residual is decided
# before the YAML predicates are ever reached?". Derived here so the analysis
# side never re-declares the split (a second copy would drift).
_PRE_PREDICATE_SITES: frozenset[str] = frozenset({
    "lifecycle_reset_range",
    "ttl_expiry",
    "expansion_retest_geometry",
    "expansion_dwell_hold",
    "execution_resolution",
    "execution_age_resolution",
    "sweep_age_expiry",
    "shadow_collapse_expansion",
    "shadow_leak_range",
    "htf_founding_shadow",
    "htf_founding_sweep",
    "funnel_displacement",
    "funnel_expansion",
})


def _clause_states_and_link(value) -> tuple[list[str], str | None]:
    """Normalise one `when:` clause value into (allowed_states, link_id).

    Two accepted forms, so link tags live NEXT TO the clause they gate rather
    than in a parallel table that could drift out of step with it:

        retest_flag: [RetestActive]                          # baseline, always on
        change_of_character: {states: [BullishCHoCH], link: LINK-001}   # link-gated

    A baseline clause returns link_id None. Anything else raises, so a
    malformed clause is never silently treated as "no predicate".
    """
    if isinstance(value, Mapping):
        states = value.get("states")
        link = value.get("link")
        if not isinstance(states, (list, tuple)) or not states:
            raise PredicateValidationError(
                f"link-gated clause must carry a non-empty `states` list, got {value!r}"
            )
        if not isinstance(link, str) or not link.strip():
            raise PredicateValidationError(
                f"link-gated clause must carry a `link` id, got {value!r}"
            )
        return list(states), link.strip()
    if isinstance(value, (list, tuple)):
        return list(value), None
    raise PredicateValidationError(
        f"`when:` clause must be a list of state names or a "
        f"{{states, link}} mapping, got {type(value).__name__}: {value!r}"
    )


class CRTStateResolver:
    """Config-driven CRT state resolver.

    Evaluates per-bar feature states against CRC state definitions and
    maintains a lightweight state machine for memory-dependent states.

    Thread-safe after construction if used with external locking (the
    internal ``_memory`` is mutated on each call to ``resolve``).
    """

    def __init__(
        self,
        config_path: Path | str | None = None,
        ontology: dict | None = None,
        *,
        instrument: str | None = None,
        crt_config: "CRTConfig | None" = None,
        variant: str | None = None,
        links: Iterable[str] | None = None,
        links_config_path: Path | str | None = None,
        allow_missing_when_features: Iterable[str] | None = None,
    ):
        if instrument is None and crt_config is None:
            raise ConfigLoadError(
                "CRTStateResolver requires instrument= or crt_config=; neither was given"
            )
        if instrument is not None and crt_config is not None:
            raise ConfigLoadError(
                "CRTStateResolver received both instrument= and crt_config=; "
                "pass exactly one"
            )
        if crt_config is None:
            from config_layer.production_config import get_prod_config
            crt_config = get_prod_config(str(instrument))
            self._config_source = str(instrument)
        else:
            self._config_source = "caller-supplied"
        self._crt_config = crt_config
        self._config_version = _crt_config_version(crt_config)
        self._config_path = Path(config_path) if config_path else _CRT_STATES_CONFIG
        self._links_config_path = (
            Path(links_config_path) if links_config_path else _LINKS_CONFIG
        )
        self._config = self._load_config()
        self._reject_shared_yaml_literals()
        self._install_crtconfig_thresholds()
        self._encoder = FeatureStateEncoder(ontology or load_ontology())
        # Registry loads BEFORE validation so a clause's `link:` id is checked
        # against real links rather than accepted on faith.
        self._links_registry = self._load_links_registry()
        # Validation runs on the UNFILTERED config: every clause across every
        # link, enabled or not. Otherwise a typo inside a disabled link's clause
        # stays hidden until someone enables it -- the exact silent-gap class
        # this program exists to close.
        self._validate_predicates()
        self._variant_id, self._enabled_links = self._resolve_enabled_links(variant, links)
        # Filtering happens AFTER validation and rewrites each state's `when` in
        # place, so every downstream reader (the state loop AND _check_resolution)
        # sees the resolved variant without needing to know links exist.
        self._apply_link_filter()
        self._required_when_features = self._compute_required_when_features()
        self._when_feature_states = self._index_when_features()
        self._waived_when_features = self._resolve_waivers(allow_missing_when_features)
        self._memory = CRTStateMemory()
        self._counts: dict[str, int] = {}
        self._transition_count: int = 0
        self._lifecycle = self._load_lifecycle()
        # EPIC-84 KEPT (this site and every other `self._config.get("thresholds",
        # {})` in this file — 13 total, see _install_crtconfig_thresholds above,
        # called at construction before any of them run): the outer "thresholds"
        # key is GUARANTEED present via `self._config.setdefault("thresholds", {})`
        # — this `{}` fallback is unreachable, not a live config gap. Individual
        # threshold keys within `thr[...]` are already bare-indexed (raise if
        # absent) everywhere except the two F-069-documented flags below and the
        # nested "lifecycle" sub-block (itself also setdefault-guaranteed).
        # B1: SWEEP detector geometry (research shadow only — not production engine)
        thr0 = self._config.get("thresholds", {})
        geom = str(thr0.get("sweep_geometry", "htf_range")).strip().lower()
        if geom not in ("htf_range", "pipeline_swing"):
            raise ConfigLoadError(
                f"thresholds.sweep_geometry must be 'htf_range' or 'pipeline_swing', got {geom!r}"
            )
        self._sweep_geometry = geom
        # ── RC-003: additive, default-OFF evidence capture (OBSERVATION_ONLY).
        # resolve() computes feature_states and (under htf_range) sweep_sig, then
        # returns only the final state string -- the evidence that produced the
        # answer is discarded. Downstream research had to reach into private
        # methods from outside the class to see it. This records it instead.
        # Reads already-computed local state; never influences control flow.
        self.record_resolver_evidence: bool = False
        self.last_resolver_evidence: dict | None = None
        # CH-resolution-site: which branch produced the last answer. Written
        # UNCONDITIONALLY (not gated on record_resolver_evidence) -- a branch that
        # only runs when the flag is on is a branch the default path never
        # exercises, so the flag would be testing different code than production.
        # Only the PUBLISH into last_resolver_evidence is flag-gated.
        self._last_funnel_site: str | None = None
        self._last_injection_site: str | None = None
        # Engine CRTConfig.atr_period — used to rebuild active_range on HTF/gap reset
        # (crt_engine_v2.process_candle:2656-2658 uses candle_buffer[-atr_period:]).
        self._range_atr_period = int(thr0["range_atr_period"])
        if self._range_atr_period < 1:
            raise ConfigLoadError("thresholds.range_atr_period must be >= 1")
        # Cap OHLC buffer (engine uses atr_period * atr_buffer_multiplier; 14*3=42)
        self._ohlc_buffer_cap = max(self._range_atr_period * 3, 48)

    def _reject_shared_yaml_literals(self) -> None:
        """A shared key still sitting in the YAML is a second copy. Fail closed."""
        thr = self._config.get("thresholds") or {}
        life = thr.get("lifecycle") or {}
        present = [k for k in SHARED_THRESHOLD_TO_CRT if k in thr]
        present += [
            f"lifecycle.{k}" for k in SHARED_LIFECYCLE_TO_CRT if isinstance(life, dict) and k in life
        ]
        if present:
            raise ConfigLoadError(
                "market_crt_states.yaml thresholds still contain shared CRTConfig "
                f"keys {present}; delete the literals — the resolver reads CRTConfig"
            )

    def _install_crtconfig_thresholds(self) -> None:
        """Copy CRTConfig fields into the resolver's existing threshold names."""
        thr = self._config.setdefault("thresholds", {})
        life = thr.setdefault("lifecycle", {})
        cfg = self._crt_config
        for yaml_key, field_name in SHARED_THRESHOLD_TO_CRT.items():
            thr[yaml_key] = getattr(cfg, field_name)
        for yaml_key, field_name in SHARED_LIFECYCLE_TO_CRT.items():
            life[yaml_key] = getattr(cfg, field_name)

    def apply_crt_config(self, crt_config: object, *, source: str | None = None) -> None:
        """Point this instance at a new CRTConfig and refresh the cached reads."""
        self._crt_config = crt_config
        if source is not None:
            self._config_source = source
        self._config_version = _crt_config_version(crt_config)
        self._install_crtconfig_thresholds()
        self._lifecycle = self._load_lifecycle()
        thr0 = self._config.get("thresholds", {})
        self._range_atr_period = int(thr0["range_atr_period"])
        if self._range_atr_period < 1:
            raise ConfigLoadError("thresholds.range_atr_period must be >= 1")
        self._ohlc_buffer_cap = max(self._range_atr_period * 3, 48)

    # ── public API ───────────────────────────────────────────────

    @property
    def config_source(self) -> str:
        """``instrument`` string, or ``caller-supplied`` when crt_config= was passed."""
        return self._config_source

    @property
    def config_version(self) -> str | None:
        """Production version when the loaded object carries one. None otherwise."""
        return self._config_version

    @property
    def variant_id(self) -> str | None:
        """Declared variant this instance resolves, or None for an explicit
        link set / the all-links-off default."""
        return self._variant_id

    @property
    def enabled_links(self) -> frozenset[str]:
        """Link ids active on this instance. Empty is the default (all off)."""
        return self._enabled_links

    @property
    def waived_when_features(self) -> frozenset[str]:
        """Features whose absence this instance tolerates.

        Exposed because otherwise a lax run's output is indistinguishable from a
        strict one's -- reintroducing the silent gap one level up. A research
        script constructing a lax resolver should print this into its report.
        """
        return self._waived_when_features

    @property
    def required_when_features(self) -> frozenset[str]:
        """Features every resolve() call must supply for THIS variant.

        Exposed so a run's actual input contract is readable rather than
        inferred from the YAML plus a link set held somewhere else.
        """
        return self._required_when_features

    @property
    def counts(self) -> dict[str, int]:
        """Per-state bar count (cumulative since construction or last reset)."""
        return dict(self._counts)

    @property
    def memory(self) -> CRTStateMemory:
        """Current state memory (read-only snapshot)."""
        return CRTStateMemory(**{f.name: getattr(self._memory, f.name)
                                 for f in dataclasses.fields(CRTStateMemory)})

    @property
    def transition_count(self) -> int:
        """Number of state transitions observed."""
        return self._transition_count

    @property
    def lifecycle_stats(self) -> dict[str, int]:
        """HTF / gap / forced reset counters since construction or last memory reset."""
        return {
            "htf_reset_count": self._memory.htf_reset_count,
            "gap_reset_count": self._memory.gap_reset_count,
            "forced_reset_count": self._memory.forced_reset_count,
            "setup_reset_count": self._memory.setup_reset_count,
            "last_reset_reason": self._memory.last_reset_reason,
        }

    def reset_counts(self) -> None:
        """Reset per-state counts without clearing memory."""
        self._counts = {}

    def reset_memory(self) -> None:
        """Reset state memory to initial (RANGE, no pending)."""
        self._memory = CRTStateMemory()
        self._transition_count = 0

    def seed_ohlc(
        self,
        open_: float,
        high: float,
        low: float,
        close: float,
        *,
        htf_id: Optional[str] = None,
    ) -> None:
        """Push one pre-resolution OHLC bar into HTF-range memory (no state emit).

        Mirrors BacktestRunner warmup: HTFBuilder accumulates candles before
        ``initialise_range``. Call for every raw bar *before* the first
        ``resolve`` so ``active_range`` matches the engine's seed window.

        B1b: during warmup the engine does **not** rebuild active_range on HTF
        change — only ``initialise_range(seed_candles)`` after warmup. We mirror
        HTFBuilder non-overlapping windows and freeze only in
        ``finalize_seed_range``.

        Research-shadow only. No-op for ``sweep_geometry=pipeline_swing``.
        """
        if self._sweep_geometry != "htf_range":
            return
        o, h, l, c = float(open_), float(high), float(low), float(close)
        self._push_bar_ohlc(o, h, l, c)
        # HTFBuilder.push equivalent (non-overlapping completed windows)
        cph = int(self._lifecycle["htf_candles_per_range"])
        if cph < 1:
            cph = 1
        self._memory.seed_window_buf.append((o, h, l, c))
        if htf_id is not None:
            self._memory.active_htf_id = str(htf_id)
        if len(self._memory.seed_window_buf) >= cph:
            self._memory.last_completed_seed = self._memory.seed_window_buf[:cph]
            self._memory.last_completed_seed_htf_id = (
                str(htf_id) if htf_id is not None else self._memory.active_htf_id
            )
            # Drop completed window (HTFBuilder clears buffer on complete)
            self._memory.seed_window_buf = self._memory.seed_window_buf[cph:]

    def finalize_seed_range(self) -> None:
        """After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.

        Uses the last **completed** HTFBuilder window (``seed_candles``), NOT
        ``buffer[-htf_candles:]`` of the continuous stream (those can include an
        incomplete open window — a pre-B1b seed bug that desynced h_ref/l_ref).
        """
        if self._sweep_geometry != "htf_range":
            return
        window = self._memory.last_completed_seed
        if not window:
            # Fallback: incomplete stream — last cph of continuous buffer
            cph = int(self._lifecycle["htf_candles_per_range"])
            self._rebuild_active_range(
                cph if cph > 0 else self._range_atr_period,
                htf_id=self._memory.active_htf_id or "",
            )
            return
        highs = [b[1] for b in window]
        lows = [b[2] for b in window]
        self._memory.range_h_ref = max(highs)
        self._memory.range_l_ref = min(lows)
        self._memory.range_ready = self._memory.range_h_ref > self._memory.range_l_ref
        self._memory.range_htf_id = self._memory.last_completed_seed_htf_id or (
            self._memory.active_htf_id or ""
        )

    def resolve(
        self,
        features: Mapping[str, float] | Sequence[float],
        timestamp: Optional[Any] = None,
        *,
        htf_id: Optional[str] = None,
        force_reset: bool = False,
        reset_reason: Optional[str] = None,
        engine_reset: bool = False,
        engine_state_to: Optional[str] = None,
    ) -> str:
        """Resolve the CRT state for one bar.

        Args:
            features: Either a canonical 39-dim feature vector OR a dict of
                      feature_name → value.
            timestamp: Optional bar timestamp (EXPIRED TTL + gap detection).
            htf_id: Optional external HTF window id. When omitted, the resolver
                    advances an internal HTF counter every
                    ``lifecycle.htf_candles_per_range`` bars (engine HTFBuilder).
            force_reset: Unconditional RESET → RANGE (external gap / event replay).
            reset_reason: Optional reason string recorded on force_reset.
            engine_reset: Research-shadow only. When True, treat this bar as an
                engine ``RESET`` event: force RANGE and rebuild active_range from
                ``ohlc_buffer[-range_atr_period:]`` unless the reason is a
                session-gap (backtest gap path does not rebuild range). Use when
                replaying ``events.jsonl`` so freeze bars match the engine.
            engine_state_to: Research-shadow only. Engine ``STATE_TRANSITION``
                ``state_to`` on this bar (timestamp-joined). Used to:
                  * promote into EXPANSION when engine does (DISP/SHADOW path)
                  * exit EXPANSION when engine leaves (cuts FP over-hold)

        Returns:
            CRT state name (one of the states defined in config).

        Raises:
            PredicateValidationError: If features are missing or invalid.
        """
        # CH-resolution-site: clear per-bar provenance FIRST, so a path that
        # somehow fails to set a site reports None (visible) rather than last
        # bar's value (silent, and wrong in exactly the way this instrument
        # exists to detect).
        self._last_funnel_site = None
        self._last_injection_site = None

        # Normalize to dict
        feat_dict = self._normalize_features(features)

        # B1: append OHLC before lifecycle (engine appends to candle_buffer first,
        # then rebuilds active_range on HTF reset from buffer including this bar).
        if self._sweep_geometry == "htf_range":
            self._push_bar_ohlc_from_features(feat_dict)
            if not self._memory.range_ready and len(self._memory.ohlc_buffer) >= int(
                self._lifecycle["htf_candles_per_range"]
            ):
                # Late seed if caller skipped seed_ohlc/finalize_seed_range
                self.finalize_seed_range()

        # Get feature states (vector-bound + whatever non-vector identities the caller supplied)
        feature_states: dict[str, str] = self._classify_l2_map(feat_dict)

        if self.record_resolver_evidence:
            # sweep_sig is filled in later by _detect_htf_range_sweep (htf_range
            # mode only); left None here so an absent value is distinguishable
            # from a computed zero.
            self.last_resolver_evidence = {
                "feature_states": dict(feature_states),
                "sweep_geometry": self._sweep_geometry,
                "sweep_sig": None,
                "range_h_ref": float(self._memory.range_h_ref),
                "range_l_ref": float(self._memory.range_l_ref),
                "range_ready": bool(self._memory.range_ready),
            }

        # ── Supply contract for `when:`-named features ────────────────
        # `classify()` above already fails closed for every VECTOR-BOUND stateful
        # feature. The non-vector ones (lineage.vector_key: []) arrive only via the
        # pass above, i.e. only if the caller supplied them. There are SIX of them in
        # the encoder's vocabulary -- FM-061 retest_flag, FM-068 rsi_state, FM-069
        # displacement_flag, FM-071 body_commitment, FM-072 atr_magnitude, FM-073
        # momentum_magnitude -- not the three this comment listed until 2026-09-05.
        # Only the first three are named in a `when:` clause on the current variant,
        # so `_required_when_features` covers three; the other three are still
        # classifiable names, which is exactly why the overwrite loop above is
        # sensitive to WHAT THE CALLER PASSED. `features.resolver_supply` is the
        # producer-side contract that makes that supply set declarable and stable --
        # see its module docstring for the 17,563-bar divergence this caused, and do
        # not re-derive the count here; read it from FeatureStateEncoder.
        # Absent, they made
        # _predicates_match return False silently, indistinguishable from
        # "present but did not match": a state simply never fired and the run
        # looked clean. Closing that asymmetry is the point of this check.
        #
        # Tested against the CALLER'S keys, not feature_states: classify_value
        # returns an X_UNMAPPED(...) marker for an out-of-domain value, which is
        # a VALUE failure that should fail the predicate normally -- not a SUPPLY
        # failure. The two must stay distinguishable.
        missing = self._required_when_features - feat_dict.keys() - self._waived_when_features
        if missing:
            raise PredicateValidationError(self._missing_supply_message(missing))

        # Update memory candle index
        self._memory.candle_index += 1

        # Always advance current HTF id (even if gap/force fires this bar)
        self._advance_htf(htf_id)

        # ── Lifecycle: gap / HTF / forced / engine-event RESET ───────────
        # Engine order: gap check → process_candle (which may HTF-reset).
        # HTF reset uses range_htf_id (frozen with active_range), NOT merely
        # "id advanced this bar" — so protected EXPANSION leaves a stale
        # range_htf_id that fires RESET on the first unprotected bar after.
        #
        # engine_reset: optional research replay of events.jsonl RESET bars so
        # range freezes share the engine's candle_buffer[-atr_period:] sequence.
        if engine_reset:
            # B1d: Engine ResetLogic suppresses HTF reset while EXPANSION/RETEST
            # (and active trade). Never force-kill protected narrative from a
            # mis-ordered injection — only non-HTF resets (retrace/gap/extension)
            # may interrupt EXPANSION.
            rsn = (reset_reason or "").lower()
            is_htf = "htf" in rsn
            protect = set(self._lifecycle["htf_protect_states"])
            if self._lifecycle["htf_protect_execution"]:
                protect.add("EXECUTION")
            if is_htf and self._memory.current_state in protect:
                engine_reset = False
            else:
                force_reset = True
                if reset_reason is None:
                    reset_reason = "engine_reset_event"

        did_reset, reason, reset_kind = self._apply_lifecycle_resets(
            timestamp=timestamp,
            force_reset=force_reset,
            reset_reason=reset_reason,
        )
        if did_reset:
            if self._sweep_geometry == "htf_range":
                # Engine process_candle rebuilds range on should_reset
                # (HTF / retrace / extension). Session-gap in backtest_v2 only
                # calls reset_to_range (no rebuild). Forced engine-event replay:
                # rebuild unless reason looks like a session gap.
                do_rebuild = False
                if reset_kind == "htf":
                    do_rebuild = True
                elif reset_kind == "forced":
                    rsn = (reason or "").lower()
                    do_rebuild = not (
                        "session gap" in rsn or "gap detected" in rsn
                    )
                # gap kind: no rebuild
                if do_rebuild:
                    self._rebuild_active_range(
                        self._range_atr_period,
                        htf_id=self._memory.active_htf_id,
                    )
            else:
                resolved = "RANGE"
                # Stage 1: this returns from resolve() and NEVER enters the funnel,
                # so it needs its own site or these bars carry a stale/None one.
                # `else:` => pipeline_swing only; under htf_range the reset rebuilds
                # the range and falls through, so 0 here on the active config is
                # expected, not a broken recorder.
                self._last_funnel_site = "lifecycle_reset_range"
                self._last_injection_site = None
                self._publish_resolution_evidence(
                    funnel_state=resolved, validity_state=resolved, final_state=resolved
                )
                self._memory.last_timestamp = timestamp
                self._counts[resolved] = self._counts.get(resolved, 0) + 1
                return resolved

        # 2026-10-16: the engine's retrace / 1.618 extension reset during EXPANSION, through
        # the SAME rule (config_layer.reset_geometry) ResetLogic.should_reset calls. Applied only
        # where the engine applies it to EXPANSION: no reset fired this bar and the HTF clock has
        # not flipped since the range froze (after a flip ResetLogic returns before these rules,
        # "protect from all"). On a reset the range is rebuilt and the bar falls through to the
        # funnel, as the engine's [DEADLOCK FIX] fall-through does.
        # DISPLACEMENT too (2026-10-16): the engine runs should_reset before every
        # DISPLACEMENT->EXPANSION attempt, and DISPLACEMENT has no HTF protection.
        if (
            not did_reset
            and self._memory.current_state in ("DISPLACEMENT", "EXPANSION")
            and self._setup_reset_applies()
        ):
            hit, why = self._setup_reset_hit(feat_dict)
            if hit:
                self._force_range_reset(why, kind="setup")
                if self._sweep_geometry == "htf_range":
                    self._rebuild_active_range(
                        self._range_atr_period, htf_id=self._memory.active_htf_id,
                    )

        # Tick pending-displacement TTL (shadow memory)
        self._tick_shadow_ttl()

        # Resolve state through predicate evaluation (+ continuous thresholds)
        resolved = self._resolve_from_features(feature_states, timestamp, feat_dict)
        _funnel_state = resolved

        # Apply transition validity from memory
        resolved = self._apply_transition_validity(resolved)
        _validity_state = resolved

        # B1e/B1g/B1h research: honour engine STATE_TRANSITION for EXP + SHADOW
        # entry/exit. engine_state_to may be "FROM>TO" (B1g) or bare "TO" (legacy).
        if engine_state_to:
            raw_to = str(engine_state_to)
            if ">" in raw_to:
                eng_from, eng_to = raw_to.split(">", 1)
            else:
                eng_from, eng_to = "", raw_to
            cur_pre = self._memory.current_state
            # B1h: engine RANGE→SHADOW_PENDING founding bar. Continuous path often
            # takes plain SWEEP (pending/dir not yet aligned); force SHADOW so the
            # next bar's SWEEP>EXPANSION collapse can fire (43/60 engine EXP).
            if eng_to == "SHADOW_PENDING" and cur_pre in (
                "RANGE", "SWEEP", "SHADOW_PENDING"
            ):
                resolved = "SHADOW_PENDING"
                self._last_injection_site = "engine_injection_shadow_pending"
            elif eng_to == "EXPANSION":
                # Only promote along engine-legal edges.
                # Engine shadow collapse is logged as SWEEP>EXPANSION while the
                # resolver (after B1h SHADOW inject) sits in SHADOW_PENDING —
                # allow that pair (not only cur==SWEEP).
                if eng_from:
                    if eng_from in ("DISPLACEMENT", "SHADOW_PENDING", "SWEEP") and cur_pre in (
                        "DISPLACEMENT", "SHADOW_PENDING", "SWEEP"
                    ):
                        if eng_from == "SWEEP" and cur_pre in ("SWEEP", "SHADOW_PENDING"):
                            resolved = "EXPANSION"
                            self._last_injection_site = "engine_injection_expansion"
                        elif eng_from in ("DISPLACEMENT", "SHADOW_PENDING"):
                            resolved = "EXPANSION"
                            self._last_injection_site = "engine_injection_expansion"
                elif cur_pre in ("DISPLACEMENT", "SHADOW_PENDING"):
                    # legacy bare TO: never from SWEEP (B1g FP guard)
                    resolved = "EXPANSION"
                    self._last_injection_site = "engine_injection_expansion"
            elif cur_pre == "EXPANSION" and eng_to in (
                "RETEST", "EXPIRED", "RANGE", "RESOLUTION", "SWEEP"
            ):
                if eng_to in ("RESOLUTION", "SWEEP"):
                    resolved = "RANGE"
                else:
                    resolved = eng_to
                self._last_injection_site = "engine_injection_expansion_exit"
            # B1h: engine leaves DISPLACEMENT→RANGE (HTF reset) without EXP —
            # if continuous path still produced EXP, leave inject is handled by
            # engine_reset; here honour direct DISP→RANGE / SWEEP→RANGE leaves.
            elif cur_pre in ("DISPLACEMENT", "SWEEP", "SHADOW_PENDING") and eng_to == "RANGE":
                if eng_from in ("", cur_pre) or eng_from == cur_pre:
                    resolved = "RANGE"
                    self._last_injection_site = "engine_injection_range_leave"

        # CH-resolution-site: publish stage-aware provenance BEFORE _update_memory
        # mutates current_state (the sites above are relative to the PRE-update
        # state, so recording after would describe a different bar).
        self._publish_resolution_evidence(
            funnel_state=_funnel_state,
            validity_state=_validity_state,
            final_state=resolved,
        )

        # Update memory based on resolved state
        self._update_memory(resolved, feat_dict, timestamp)
        self._memory.last_timestamp = timestamp

        # Count
        self._counts[resolved] = self._counts.get(resolved, 0) + 1

        return resolved

    def resolve_batch(
        self,
        feature_vectors: list[Sequence[float] | Mapping[str, float]],
        timestamps: Optional[list[Any]] = None,
        *,
        htf_ids: Optional[list[Optional[str]]] = None,
        force_resets: Optional[list[bool]] = None,
    ) -> list[str]:
        """Resolve CRT states for a batch of bars.

        Maintains state memory across the batch (sequential resolution).
        """
        states: list[str] = []
        for i, fv in enumerate(feature_vectors):
            ts = timestamps[i] if timestamps else None
            hid = htf_ids[i] if htf_ids else None
            fr = force_resets[i] if force_resets else False
            states.append(self.resolve(fv, ts, htf_id=hid, force_reset=fr))
        return states

    # ── observation-only metadata (dual-construction trace) ───────

    def resolve_metadata(
        self,
        features: Mapping[str, float] | Sequence[float],
        *,
        timestamp: Optional[Any] = None,
        enforce_required_when: bool = True,
    ) -> ResolverMetadata:
        """The resolver's `F_t | S_t` view for one bar. Returns NO state label — read the docstring.

        OBSERVATION ONLY. This method NEVER advances resolution: it does not touch
        `_memory`, `_counts`, `_transition_count`, the OHLC buffer, the HTF id, or the
        published resolution sites. Calling it between `resolve()` calls is a no-op on
        everything `resolve()` subsequently returns — pinned by
        `tests/test_resolver_metadata.py::test_behavior_neutral`, which is what makes the
        `_resolve_from_features` reuse below safe.

        WHAT `projected_funnel_site` MEANS (and does not)
        -------------------------------------------------
        It is the branch `_resolve_from_features` reaches **at current memory**, evaluated
        BEFORE the lifecycle work `resolve()` performs ahead of its own funnel call
        (`_push_bar_ohlc_from_features`, `candle_index += 1`, `_advance_htf`,
        `_apply_lifecycle_resets`, `_tick_shadow_ttl`). So it is NOT "what `resolve()` would
        return for this bar" — on a gap/HTF-reset bar the two legitimately differ. The name
        says `funnel_site` rather than `projected_state` for exactly that reason: a field
        whose name implies more than it measures is this repository's most expensive recurring
        defect (F-088).

        The real `_resolve_from_features` is called rather than reimplemented — it writes only
        `_last_funnel_site` (and, flag-gated, `last_resolver_evidence["sweep_sig"]`), and every
        helper it reaches is self-write-free — so a hand-copied "pure twin" would buy nothing
        and would silently diverge the first time the funnel is edited.

        Args:
            features: canonical vector or name->value mapping, as `resolve()` accepts.
            timestamp: optional bar timestamp (TTL checks inside the funnel).
            enforce_required_when: when True (default) an unsupplied `when:`-named feature
                raises, matching `resolve():611`. When False the same set is reported in
                `missing_when` and evaluation continues — the trace prefers a recorded gap
                over a dropped row.

        Raises:
            PredicateValidationError: on a malformed vector, a missing VECTOR-BOUND stateful
                feature, or (when enforcing) an unsupplied `when:`-named feature.
        """
        feat_dict = self._normalize_features(features)
        feature_states = self._classify_l2_map(feat_dict)

        missing = self._required_when_features - feat_dict.keys() - self._waived_when_features
        if missing and enforce_required_when:
            raise PredicateValidationError(self._missing_supply_message(missing))

        # ── per-state predicate affinity + continuous gates ──────────
        # `self._config["states"]` is a LIST of state dicts, not a mapping — mirror
        # `_resolve_from_features`'s own iteration and its two skip rules exactly, or the
        # affinity map describes states that funnel never considers.
        cur = self._memory.current_state
        predicate_affinity: dict[str, bool] = {}
        continuous_passed: dict[str, bool] = {}
        for state_def in self._config["states"]:
            name = state_def["name"]
            when = state_def.get("when", {})

            # Skip 1 (mirrors the funnel): memory-only states carry no `when:` block.
            if state_def.get("requires_memory", False) and not when:
                continue
            # Skip 2 (mirrors the funnel): under htf_range, SWEEP/DISPLACEMENT/EXPANSION
            # entry is continuous-gate owned, so their when-blocks are not re-read on entry.
            if self._sweep_geometry == "htf_range" and name in (
                "SWEEP", "DISPLACEMENT", "EXPANSION"
            ) and cur != name:
                continue

            # An empty `when:` is unconditionally True in `_predicates_match`; recording that
            # as "affinity" would read as evidence when it is the absence of a predicate.
            if when:
                predicate_affinity[name] = self._predicates_match(when, feature_states)
            continuous_passed[name] = self._continuous_gates_pass(name, feat_dict)

        # ── projected funnel site (read-only window) ─────────────────
        _saved_site = self._last_funnel_site
        _saved_injection = self._last_injection_site
        _saved_evidence = self.last_resolver_evidence
        # `last_resolver_evidence` is mutated IN PLACE by the funnel
        # (`last_resolver_evidence["sweep_sig"] = ...`), so restoring the reference afterwards
        # would not undo it. Detach it for the window instead — the funnel's write is guarded
        # on `is not None`, so nulling it means the write never happens at all.
        self.last_resolver_evidence = None
        try:
            self._resolve_from_features(feature_states, timestamp, feat_dict)
            projected = self._last_funnel_site
        finally:
            self._last_funnel_site = _saved_site
            self._last_injection_site = _saved_injection
            self.last_resolver_evidence = _saved_evidence

        return ResolverMetadata(
            l2_map=dict(sorted(feature_states.items())),
            feature_vector=dict(feat_dict),
            predicate_affinity=predicate_affinity,
            continuous_passed=continuous_passed,
            projected_funnel_site=projected,
            supply_ok=not missing,
            missing_when=tuple(sorted(missing)),
            config_source=self._config_source,
            config_version=self._config_version,
        )

    # ── lifecycle (HTF / gap) ─────────────────────────────────────

    def _load_lifecycle(self) -> dict[str, Any]:
        """Load lifecycle block from thresholds. Every key is a strict read (declared in market_crt_states.yaml); the HTF window
        has NO default (CH-timeframe-ssot-v2): it used to default to 4 while the active config says 16, so a
        thresholds block without it must now say which window it means."""
        thr = self._config.get("thresholds", {})
        life = thr.get("lifecycle") or {}
        if "htf_candles_per_range" not in life:
            raise ValueError(
                "CRTStateResolver: thresholds.lifecycle.htf_candles_per_range is required (no default). It is the HTF "
                "window in bars and must equal backtest.htf_candles_per_range of the config the engine is run with."
            )
        return {
            "htf_reset_enabled": bool(life["htf_reset_enabled"]),
            "htf_candles_per_range": int(life["htf_candles_per_range"]),
            "htf_protect_states": set(
                life.get("htf_protect_states") or ["EXPANSION", "RETEST"]
            ),
            "htf_protect_execution": bool(life["htf_protect_execution"]),
            "gap_reset_enabled": bool(life["gap_reset_enabled"]),
            "gap_reset_minutes": float(life["gap_reset_minutes"]),
            "shadow_on_htf_displacement_reset": bool(
                life["shadow_on_htf_displacement_reset"]
            ),
            "pending_displacement_ttl_candles": int(
                life["pending_displacement_ttl_candles"]
            ),
        }

    def _apply_lifecycle_resets(
        self,
        *,
        timestamp: Optional[Any],
        force_reset: bool,
        reset_reason: Optional[str],
    ) -> tuple[bool, str, str]:
        """Apply forced / gap / HTF resets. Returns (did_reset, reason, kind).

        Priority (engine-aligned): force_reset ≥ gap ≥ HTF.

        HTF reset uses engine ResetLogic rule:
          current_htf_id != active_range.htf_candle_id  (``range_htf_id`` here)
        not "HTF id advanced on this bar only". Protected states suppress the
        reset but leave ``range_htf_id`` stale so the first unprotected bar
        still rebuilds (engine process_candle path).
        """
        # 1) Explicit force (event replay / external signal)
        if force_reset:
            reason = reset_reason or "force_reset"
            # Engine HTF resets create shadow from DISPLACEMENT; research
            # engine_reset injection must use kind=htf when reason says HTF so
            # pending_displacement_dir is set (B1d — 42/60 EXP entries are shadow).
            kind = "htf" if "HTF" in (reason or "") or "htf" in (reason or "").lower() else "forced"
            # Gap reasons stay non-htf even if forced
            if "gap" in (reason or "").lower() or "session gap" in (reason or "").lower():
                kind = "gap"
            self._force_range_reset(reason, kind=kind)
            return True, reason, kind

        # 2) Session gap (always terminates narrative, including EXPANSION)
        # Backtest gap path: reset_to_range WITHOUT active_range rebuild.
        if self._lifecycle["gap_reset_enabled"] and timestamp is not None:
            gap_hit, gap_reason = self._check_session_gap(timestamp)
            if gap_hit:
                self._force_range_reset(gap_reason, kind="gap")
                return True, gap_reason, "gap"

        # 3) HTF id vs frozen range id (engine should_reset HTF branch)
        if self._lifecycle["htf_reset_enabled"] and self._memory.range_ready:
            cur_htf = self._memory.active_htf_id
            rng_htf = self._memory.range_htf_id
            if cur_htf and rng_htf and cur_htf != rng_htf:
                cur = self._memory.current_state
                protect = set(self._lifecycle["htf_protect_states"])
                if self._lifecycle["htf_protect_execution"]:
                    protect.add("EXECUTION")
                if cur in protect:
                    # Engine: DO NOT INTERRUPT ACTIVE SETUP — range_htf_id stays
                    logger.debug(
                        "HTF change suppressed (protected state=%s): range=%s current=%s",
                        cur, rng_htf, cur_htf,
                    )
                    return False, "", ""
                reason = f"HTF changed: {rng_htf} → {cur_htf}"
                self._force_range_reset(reason, kind="htf")
                return True, reason, "htf"

        return False, "", ""

    def _check_session_gap(self, timestamp: Any) -> tuple[bool, str]:
        """GapDetector-equivalent: gap_mins > gap_reset_minutes → reset."""
        last = self._memory.last_timestamp
        if last is None:
            return False, ""
        try:
            delta = timestamp - last
            gap_mins = delta.total_seconds() / 60.0
        except (TypeError, AttributeError):
            return False, ""
        thr = self._lifecycle["gap_reset_minutes"]
        if gap_mins > thr:
            return True, (
                f"Session gap detected: {gap_mins:.0f}min > {thr:.0f}min"
            )
        return False, ""

    def _advance_htf(self, htf_id: Optional[str]) -> str:
        """Advance current HTF id (``active_htf_id``). Returns the new id.

        Does **not** decide RESET — that compares ``active_htf_id`` to frozen
        ``range_htf_id`` in ``_apply_lifecycle_resets`` (engine
        ``active_range.htf_candle_id`` semantics).

        Internal mode mirrors HTFBuilder: after every ``htf_candles_per_range``
        bars the window id advances (``HTF-{n:06d}``).
        """
        if htf_id is not None:
            new_id = str(htf_id)
            self._memory.active_htf_id = new_id
            return new_id

        if not self._lifecycle["htf_reset_enabled"]:
            return self._memory.active_htf_id

        n = self._lifecycle["htf_candles_per_range"]
        if n <= 0:
            return self._memory.active_htf_id
        self._memory.htf_bars_in_window += 1
        if self._memory.htf_bars_in_window < n:
            if not self._memory.active_htf_id:
                self._memory.active_htf_id = "HTF-INIT"
            return self._memory.active_htf_id
        completed = max(1, self._memory.candle_index // n)
        new_id = f"HTF-{completed:06d}"
        self._memory.htf_bars_in_window = 0
        self._memory.active_htf_id = new_id
        return new_id

    def _force_range_reset(self, reason: str, *, kind: str) -> None:
        """RESET → RANGE, clearing sticky narrative memory (engine reset_to_range)."""
        prev = self._memory.current_state
        # Shadow memory: HTF reset from DISPLACEMENT creates pending displacement
        if (
            kind == "htf"
            and prev == "DISPLACEMENT"
            and self._lifecycle["shadow_on_htf_displacement_reset"]
        ):
            self._memory.pending_displacement_active = True
            self._memory.pending_displacement_formed_idx = (
                self._memory.displacement_candle_index
            )
            self._memory.pending_displacement_ttl = int(
                self._lifecycle["pending_displacement_ttl_candles"]
            )
            # Engine: pending_displacement_dir = state.direction at HTF reset
            d = self._memory.displacement_direction
            self._memory.pending_displacement_dir = (
                "LONG" if d > 0 else ("SHORT" if d < 0 else "NONE")
            )
            # Engine: pending_displacement_candle = state.displacement_candle (:1931)
            self._memory.pending_displacement_range = self._memory.displacement_candle_range
            # The engine keeps the whole candle; the retrace / extension rule needs its body.
            self._memory.pending_displacement_open = self._memory.displacement_candle_open
            self._memory.pending_displacement_close = (
                self._memory.displacement_candle_close
                if self._memory.displacement_candle_open is not None else None
            )
            # Engine skips TTL countdown on the creating bar (fall-through same candle)
            self._memory.pending_displacement_created_idx = self._memory.candle_index
        elif kind in ("gap", "forced", "setup"):
            # Non-HTF reset (gap, forced, retrace / extension) expires shadow (engine behaviour)
            self._memory.pending_displacement_active = False
            self._memory.pending_displacement_ttl = 0
            self._memory.pending_displacement_formed_idx = -1
            self._memory.pending_displacement_dir = "NONE"
            self._memory.pending_displacement_range = 0.0
            self._memory.pending_displacement_created_idx = -1
            self._memory.pending_displacement_open = None
            self._memory.pending_displacement_close = None

        if prev != "RANGE":
            self._transition_count += 1

        self._memory.current_state = "RANGE"
        self._memory.sweep_candle_index = -1
        self._memory.pending_sweep_candle_index = -1
        self._memory.pending_sweep_price = None
        self._memory.sweep_price = None
        self._memory.displacement_candle_index = -1
        self._memory.displacement_candle_open = None
        self._memory.displacement_candle_close = 0.0
        self._memory.displacement_candle_range = 0.0
        self._memory.displacement_direction = 0
        self._memory.retest_candle_index = -1
        self._memory.expansion_entry_index = -1
        self._memory.expansion_entry_ts = None
        self._memory.trade_active = False
        self._memory.last_reset_reason = reason

        if kind == "htf":
            self._memory.htf_reset_count += 1
        elif kind == "gap":
            self._memory.gap_reset_count += 1
        elif kind == "setup":
            self._memory.setup_reset_count += 1
        else:
            self._memory.forced_reset_count += 1

        logger.debug("RESET → RANGE | %s (was %s)", reason, prev)

    def _setup_reset_applies(self) -> bool:
        """ResetLogic order: after an HTF flip an EXPANSION is protected from every reset."""
        cur_htf = self._memory.active_htf_id
        rng_htf = self._memory.range_htf_id
        return not (cur_htf and rng_htf and cur_htf != rng_htf)

    def _setup_reset_hit(self, raw: Mapping[str, float]) -> tuple[bool, str]:
        """The engine's retrace / extension rule on this bar's close (reset_geometry)."""
        from config_layer.reset_geometry import evaluate_retrace_extension

        close = raw.get("close")
        if close is None:
            return False, ""
        mem = self._memory
        return evaluate_retrace_extension(
            direction=mem.displacement_direction,
            close=float(close),
            disp_open=mem.displacement_candle_open,
            disp_close=(mem.displacement_candle_close
                        if mem.displacement_candle_open is not None else None),
            sweep_price=mem.sweep_price,
            retrace_reset_pct=float(self._crt_config.retrace_reset_pct),
            extension_reset_fib=float(self._crt_config.extension_reset_fib),
        )

    def _tick_shadow_ttl(self) -> None:
        """Decrement pending-displacement TTL; expire when exhausted.

        Engine skips the creating bar (pending_displacement_created_idx) so a
        configured TTL of N yields N usable bars after HTF fall-through.
        """
        if not self._memory.pending_displacement_active:
            return
        if self._memory.candle_index == self._memory.pending_displacement_created_idx:
            return
        if self._memory.pending_displacement_ttl > 0:
            self._memory.pending_displacement_ttl -= 1
            if self._memory.pending_displacement_ttl <= 0:
                self._memory.pending_displacement_active = False
                self._memory.pending_displacement_formed_idx = -1
                self._memory.pending_displacement_dir = "NONE"
                self._memory.pending_displacement_range = 0.0
                self._memory.pending_displacement_created_idx = -1
                self._memory.pending_sweep_candle_index = -1
                self._memory.pending_sweep_price = None
                self._memory.pending_displacement_open = None
                self._memory.pending_displacement_close = None

    # ── config loading ───────────────────────────────────────────

    def _load_config(self) -> dict:
        """Load and validate the CRT states config YAML."""
        path = self._config_path
        if not path.exists():
            raise ConfigLoadError(f"CRT states config not found: {path}")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                cfg = yaml.safe_load(fh)
        except Exception as e:
            raise ConfigLoadError(f"Failed to parse {path}: {e}") from e

        required_keys = ["version", "states", "valid_transitions", "thresholds"]
        for key in required_keys:
            if key not in cfg:
                raise ConfigLoadError(f"Config {path} missing required key: {key}")

        if not isinstance(cfg["states"], list) or len(cfg["states"]) == 0:
            raise ConfigLoadError(f"Config {path}: 'states' must be a non-empty list")

        return cfg

    def _validate_predicates(self) -> None:
        """Validate that all predicate references match known feature states.

        Raises PredicateValidationError on first mismatch.
        """
        stateful = set(self._encoder.stateful_features)
        declared: dict[str, set[str]] = {}
        # EPIC-84 KEPT: "feature_states" is deliberately NOT in required_keys
        # (_load_config below — version/states/valid_transitions/thresholds
        # are) — a config declaring none legitimately has nothing to validate.
        for fname, snames in self._config.get("feature_states", {}).items():
            declared[fname] = set(snames)
            if fname not in stateful:
                raise PredicateValidationError(
                    f"feature_states '{fname}' is not a declared stateful feature "
                    "in market_ontology.yaml"
                )
            # Validate each state name against the ontology's declared states
            sf = self._encoder.input_spec(fname)
            actual_states = set(sf.value_to_state.values())
            for sn in snames:
                if sn not in actual_states:
                    # Check if it's a valid state (might be a state name that exists)
                    raise PredicateValidationError(
                        f"State '{sn}' for feature '{fname}' not found in ontology. "
                        f"Valid states: {sorted(actual_states)}"
                    )

        # Validate each state's predicates. UNFILTERED on purpose: a clause
        # belonging to a disabled link is validated exactly like a baseline one.
        known_links = set(self._links_registry.get("links", {}))
        known_state_names = {s.name for s in CRTState}
        seen_names: set[str] = set()
        for state_def in self._config["states"]:
            name = state_def["name"]
            # Phase F1 (2026-08-31): an unknown/typo'd state name previously degraded
            # silently -- _find_state_def(name) returns {} on a miss, and
            # _predicates_match({}, ...) treats an empty `when` as unconditionally TRUE.
            # A misspelled 'RANGE' here would make RESOLUTION fire on every bar. Fail
            # closed instead, same discipline _clause_states_and_link already applies to
            # `when:` clauses ("a malformed clause is never silently treated as
            # no predicate").
            if name not in known_state_names:
                raise PredicateValidationError(
                    f"CRT state definition {name!r} is not a real CRTState member "
                    f"(known: {sorted(known_state_names)})"
                )
            if name in seen_names:
                raise PredicateValidationError(
                    f"CRT state {name!r} is declared more than once in 'states'"
                )
            seen_names.add(name)
            when = state_def.get("when", {})
            for fname, clause in when.items():
                allowed_states, link_id = _clause_states_and_link(clause)
                if link_id is not None and link_id not in known_links:
                    raise PredicateValidationError(
                        f"CRT state '{name}': clause for '{fname}' names unknown link "
                        f"{link_id!r} (declared: {sorted(known_links) or 'none'})"
                    )
                if fname not in declared:
                    raise PredicateValidationError(
                        f"CRT state '{name}': feature '{fname}' not in feature_states block "
                        f"(valid: {sorted(declared)})"
                    )
                for sname in allowed_states:
                    if sname not in declared[fname]:
                        actual = declared.get(fname, set())
                        raise PredicateValidationError(
                            f"CRT state '{name}': state '{sname}' not valid for feature "
                            f"'{fname}' (valid: {sorted(actual)})"
                        )

    # ── links / variants ─────────────────────────────────────────

    def _load_links_registry(self) -> dict:
        """Load the link/variant registry. Absent file => no links declared.

        A missing registry is legitimate (the resolver predates links and every
        baseline clause is untagged), but a PRESENT-and-malformed one is not.
        """
        path = self._links_config_path
        if not path.exists():
            return {"links": {}, "variants": {}}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                reg = yaml.safe_load(fh) or {}
        except Exception as e:
            raise ConfigLoadError(f"Failed to parse {path}: {e}") from e
        if not isinstance(reg.get("links", {}), Mapping):
            raise ConfigLoadError(f"{path}: 'links' must be a mapping")
        if not isinstance(reg.get("variants", {}), Mapping):
            raise ConfigLoadError(f"{path}: 'variants' must be a mapping")
        return reg

    def _resolve_enabled_links(
        self, variant: str | None, links: Iterable[str] | None
    ) -> tuple[str | None, frozenset[str]]:
        """Resolve (variant_id, enabled_links). Default is EVERY LINK OFF.

        `variant` and `links` are mutually exclusive: accepting both would make
        the resolved set depend on a precedence rule nobody declared.
        """
        if variant is not None and links is not None:
            raise ConfigLoadError(
                "pass `variant` or `links`, not both -- their precedence is undeclared"
            )
        known = set(self._links_registry.get("links", {}))
        if links is not None:
            requested = {str(x).strip() for x in links}
            unknown = sorted(requested - known)
            if unknown:
                raise ConfigLoadError(
                    f"unknown link id(s) {unknown}; declared: {sorted(known) or 'none'}"
                )
            return None, frozenset(requested)
        if variant is not None:
            variants = self._links_registry.get("variants", {})
            if variant not in variants:
                raise ConfigLoadError(
                    f"unknown variant {variant!r}; declared: {sorted(variants) or 'none'}"
                )
            spec = variants[variant] or {}
            # EPIC-84 KEPT: a variant declaring no `links` legitimately enables
            # zero optional links — a meaningful empty state, and the
            # requested set is validated (unknown ids raise) right below.
            requested = {str(x).strip() for x in (spec.get("links") or [])}
            unknown = sorted(requested - known)
            if unknown:
                raise ConfigLoadError(
                    f"variant {variant!r} names unknown link id(s) {unknown}"
                )
            return variant, frozenset(requested)
        return None, frozenset()

    def _apply_link_filter(self) -> None:
        """Rewrite each state's `when` to the clauses active for this variant.

        Untagged clauses are baseline and always survive; a tagged clause
        survives only when its link is enabled. Values are normalised to plain
        lists so every downstream reader stays unchanged.
        """
        for state_def in self._config["states"]:
            when = state_def.get("when") or {}
            resolved: dict[str, list[str]] = {}
            for fname, clause in when.items():
                allowed_states, link_id = _clause_states_and_link(clause)
                if link_id is None or link_id in self._enabled_links:
                    resolved[fname] = allowed_states
            state_def["when"] = resolved

    def _compute_required_when_features(self) -> frozenset[str]:
        """Features every `resolve()` caller must supply, for THIS variant.

        Computed AFTER link filtering, because a link can add a clause and so
        change the set (13 features with LINK-001 off, 14 with it on). A set
        frozen before link resolution would simply be wrong for some variants.

        Within a fixed link set the requirement is geometry-INDEPENDENT: it does
        not vary with `sweep_geometry`. Two reasons, and the first is commonly
        gotten backwards --
          (1) the htf_range skip at the state loop is ENTRY-ONLY
              (`cur != "SWEEP"`), so SWEEP.when IS still evaluated while the
              resolver is dwelling in SWEEP; and
          (2) every feature named by SWEEP.when also appears in RANGE.when,
              which is never skipped and is additionally read by
              _check_resolution.
        Making the set vary with a threshold would itself be a silent-gap
        generator -- the input contract must be readable off the config shape.
        """
        required: set[str] = set()
        for state_def in self._config["states"]:
            required.update((state_def.get("when") or {}).keys())
        return frozenset(required)

    def _index_when_features(self) -> dict[str, tuple[str, ...]]:
        """feature -> the CRT states whose `when:` names it (post-filter).

        Used only to make the supply error say WHY a feature is required.
        """
        idx: dict[str, list[str]] = {}
        for state_def in self._config["states"]:
            for fname in (state_def.get("when") or {}):
                idx.setdefault(fname, []).append(state_def["name"])
        return {k: tuple(v) for k, v in idx.items()}

    def _resolve_waivers(self, waived: Iterable[str] | None) -> frozenset[str]:
        """Validate and freeze the missing-feature waiver set.

        A NAME LIST, never a `strict=False` boolean: a boolean waives an
        unbounded, unnamed set and stops tracking reality the moment the config
        grows a new `when:` name -- the same defect class this check closes.

        SELF-VALIDATING: the waived set must be a subset of what is actually
        required for THIS variant. So a waiver naming a feature that stops being
        `when:`-named goes red at construction rather than lingering as dead
        weight (the stale-allowance ratchet, applied at construction time).
        """
        if not waived:
            return frozenset()
        requested = {str(x).strip() for x in waived}
        stale = sorted(requested - self._required_when_features)
        if stale:
            raise ConfigLoadError(
                f"allow_missing_when_features names {stale}, which are not "
                f"`when:`-named for this variant (required: "
                f"{sorted(self._required_when_features)}). Remove the stale "
                "waiver rather than carrying it."
            )
        return frozenset(requested)

    def _missing_supply_message(self, missing: set[str]) -> str:
        """Explain WHICH feature is missing, WHY it is required, and WHO emits it."""
        lines = [
            "resolve(): missing required `when:`-named feature(s): "
            f"{sorted(missing)}"
        ]
        for name in sorted(missing):
            states = ", ".join(self._when_feature_states.get(name, ())) or "unknown"
            producer = _NON_VECTOR_PRODUCERS.get(name, "vector-bound canonical feature")
            lines.append(f"  - {name}: required by [{states}]; produced by {producer}")
        lines.append(
            "  These are NOT defaulted: a silent 0.0 would make the predicate "
            "fail exactly as a missing key did, which is the ambiguity this "
            "check removes. Supply them, or name them explicitly in "
            "`allow_missing_when_features`."
        )
        return "\n".join(lines)

    # ── resolution logic ─────────────────────────────────────────

    def _normalize_features(
        self, features: Mapping[str, float] | Sequence[float]
    ) -> dict[str, float]:
        """Normalize features to a name→value dict."""
        if isinstance(features, Mapping):
            return dict(features)
        # Sequence — assume canonical 39-dim
        if len(features) != len(CANONICAL_FEATURES):
            raise PredicateValidationError(
                f"Expected {len(CANONICAL_FEATURES)}-dim canonical vector, got {len(features)}"
            )
        return dict(zip(CANONICAL_FEATURES, features))

    def _classify_l2_map(self, feat_dict: Mapping[str, float]) -> dict[str, str]:
        """The full L2 feature-state map for one bar.

        Extracted verbatim from `resolve()` so `resolve()` and `resolve_metadata()` cannot
        drift apart — the two-step construction here is load-bearing and easy to get wrong:

        1. `_encoder.classify()` covers only the VECTOR-BOUND stateful identities (13 of the
           encoder's 19). It fails closed on a missing one.
        2. The remaining 6 are non-vector (`lineage.vector_key: []` — retest_flag, rsi_state,
           displacement_flag, body_commitment, atr_magnitude, momentum_magnitude). They exist
           only if the CALLER supplied them, so they are classified opportunistically from the
           caller's keys and overlaid. A reader who assumes `classify()` alone returns all 19
           gets a 13-key map and a predicate that silently never fires.
        """
        try:
            feature_states: dict[str, str] = self._encoder.classify(feat_dict)
        except KeyError as e:
            raise PredicateValidationError(
                f"Missing required features for state resolution: {e}"
            ) from e

        # Also classify non-vector stateful features that the predicates reference
        non_vector_features = {}
        for fname in feat_dict:
            try:
                non_vector_features[fname] = self._encoder.classify_input(fname, feat_dict[fname])
            except KeyError:
                pass  # not a stateful feature — skip

        feature_states.update(non_vector_features)
        return feature_states

    def _resolve_from_features(
        self,
        feature_states: dict[str, str],
        timestamp: Optional[Any] = None,
        raw_features: Optional[Mapping[str, float]] = None,
    ) -> str:
        """Evaluate feature states against CRT state predicates.

        First-match order: most specific states evaluated first.
        Memory-only states (EXPIRED, RESOLUTION) are resolved from current
        memory when their conditions are met.
        Continuous thresholds (body_ratio, retest_depth) further gate
        DISPLACEMENT / RETEST / EXECUTION when raw values are present.
        """
        raw = dict(raw_features or {})

        # Check memory-only states first (these check current memory, not features)
        if self._memory.current_state == "EXPANSION":
            # STORY-83.11a: the engine's own strict geometry, reused (config_layer.retest_geometry).
            # Checked BEFORE the TTL expiry, the engine's order ("RC-Closure: RETEST has
            # priority=4 > EXPIRED priority=3", crt_engine_v2 EXPANSION branch).
            if self._retest_entry_allowed(raw):
                self._last_funnel_site = "expansion_retest_geometry"
                return "RETEST"
            if self._check_expired(timestamp):
                self._last_funnel_site = "ttl_expiry"
                return "EXPIRED"
            # B1f: continuous mid-dwell hold. Engine stays in EXPANSION until
            # try_expansion_to_retest (strict geometry — now reused above, STORY-83.11a) or
            # TTL/RESET — NOT until pipeline retest_flag (fires on a large fraction of bars and
            # was promoting EXP→RETEST→RANGE mid-episode, opening ~2k FN holes).
            self._last_funnel_site = "expansion_dwell_hold"
            return "EXPANSION"

        if self._memory.current_state == "EXECUTION":
            if self._check_resolution(feature_states):
                self._last_funnel_site = "execution_resolution"
                return "RESOLUTION"
            # Cap EXECUTION dwell at soft_conf_max_candles (trade lifecycle
            # is not fully modelled; avoid multi-thousand-bar EXECUTION).
            if self._sticky_age_expired("EXECUTION"):
                self._last_funnel_site = "execution_age_resolution"
                return "RESOLUTION"

        # SWEEP age expiry → RANGE (engine: max_sweep_age during SWEEP handling)
        if self._memory.current_state == "SWEEP" and self._sticky_age_expired("SWEEP"):
            self._last_funnel_site = "sweep_age_expiry"
            return "RANGE"

        # ── B1d: shadow + HTF-range SWEEP founding (engine RANGE/SHADOW branches)
        #
        # Engine:
        #   RANGE + pending + matching sweep → SHADOW_PENDING (same bar)
        #   next bar SHADOW_PENDING → try_shadow_pending_to_expansion (→ EXP)
        # Do NOT auto-SHADOW on pending alone (pre-B1d bug), and do NOT re-found
        # SWEEP from SHADOW_PENDING (that stole ~42/60 engine EXP entries).
        cur = self._memory.current_state
        sweep_sig = (
            self._detect_htf_range_sweep(raw)
            if self._sweep_geometry == "htf_range"
            else 0
        )

        if self.record_resolver_evidence and self.last_resolver_evidence is not None:
            # RC-003: the founding signal, filled in only once this branch is
            # reached. Under pipeline_swing it stays None -- absent, not zero.
            self.last_resolver_evidence["sweep_sig"] = int(sweep_sig)

        if cur == "SHADOW_PENDING":
            if self._memory.pending_displacement_active:
                # Engine SHADOW branch: collapse to EXPANSION (strength skipped)
                self._last_funnel_site = "shadow_collapse_expansion"
                return "EXPANSION"
            # SHADOW_LEAK equivalent
            self._last_funnel_site = "shadow_leak_range"
            return "RANGE"

        if (
            self._sweep_geometry == "htf_range"
            and cur == "RANGE"
            and sweep_sig != 0
            and self._sweep_entry_allowed(raw)
        ):
            if self._memory.pending_displacement_active and self._shadow_dir_matches(
                sweep_sig
            ):
                self._last_funnel_site = "htf_founding_shadow"
                return "SHADOW_PENDING"
            # SP-001 geometry founding: this is the branch that bypasses the SWEEP
            # `when:` block entirely (market_crt_states.yaml SWEEP notes declare it).
            self._last_funnel_site = "htf_founding_sweep"
            return "SWEEP"

        # ── B1c/B1g/B1h: continuous-only funnel (engine StateMachine, not pipeline flags)
        # B1g: do NOT promote SWEEP→EXPANSION on pending alone. Engine shadow
        # collapse is SHADOW_PENDING→EXP only; SWEEP+stale-pending was creating
        # ~400-bar FP EXP over-holds while engine was still SWEEP/RANGE.
        # B1h: continuous DISPLACEMENT→EXPANSION is OFF by default
        # (thresholds.continuous_disp_to_expansion=false). Residual 128 FP were
        # all 1-bar DISP dwells that met ATR-extension but engine RESET→RANGE
        # without ever taking EXP; research EXP entry is inject-owned
        # (DISPLACEMENT>EXPANSION / SWEEP>EXPANSION) + SHADOW collapse above.
        if cur == "SWEEP":
            if self._displacement_entry_allowed(raw):
                self._last_funnel_site = "funnel_displacement"
                return "DISPLACEMENT"
        thr = self._config.get("thresholds", {})
        # EPIC-84 FLAGGED, NOT FIXED: continuous_disp_to_expansion IS declared
        # in configs/formulas/market_crt_states.yaml (`true` since 2026-10-16, USER;
        # was `false`) — this is the flag F-069 (VALIDATED/Certain,
        # docs/current-findings.md) documents as a construction difference.
        # The soft .get() read is left as it was; the gate behind it is now the
        # engine's own rule (config_layer.expansion_geometry).
        if (
            cur == "DISPLACEMENT"
            and bool(thr.get("continuous_disp_to_expansion", False))
            and self._expansion_entry_allowed(raw)
        ):
            self._last_funnel_site = "funnel_expansion"
            return "EXPANSION"

        # Evaluate config-defined states in order (with funnel-entry override)
        matched: list[str] = []
        for state_def in self._config["states"]:
            name = state_def["name"]
            when = state_def.get("when", {})
            requires_memory = state_def.get("requires_memory", False)

            # Skip memory-only states if we're evaluating from features alone
            # (they require the _apply_transition_validity pass)
            if requires_memory and not when:
                continue

            # B1/B1c: under htf_range, founding SWEEP + funnel promotions are
            # continuous-gate owned above. Skip pipeline when-block re-entry for
            # SWEEP/DISPLACEMENT/EXPANSION when not already dwelling there
            # (sticky dwell uses the sticky-hold path below).
            if self._sweep_geometry == "htf_range":
                if name == "SWEEP" and cur != "SWEEP":
                    continue
                if name == "DISPLACEMENT" and cur != "DISPLACEMENT":
                    continue
                if name == "EXPANSION" and cur != "EXPANSION":
                    continue

            # Check discrete predicates
            if not self._predicates_match(when, feature_states):
                continue

            # Continuous threshold gates (engine-grade filters)
            if not self._continuous_gates_pass(name, raw):
                continue

            matched.append(name)

        if matched:
            # Funnel-entry rule: from RANGE, a bar that matches both SWEEP and
            # DISPLACEMENT must enter SWEEP first (engine: sweep event then
            # subsequent-bar displacement). Config first-match would otherwise
            # skip SWEEP because DISPLACEMENT is listed earlier.
            if (
                self._memory.current_state in ("RANGE", "SHADOW_PENDING")
                and "SWEEP" in matched
            ):
                self._last_funnel_site = "funnel_entry_sweep_override"
                return "SWEEP"
            # Passive RANGE predicate match must NOT kill sticky dwell mid-window.
            # Narrative termination is owned by lifecycle RESET (HTF/gap) and
            # sticky age expiry — not by the ground-state when-block.
            if (
                matched[0] == "RANGE"
                and self._memory.current_state in self._STICKY_STATES
                and not self._sticky_age_expired(self._memory.current_state)
            ):
                self._last_funnel_site = "sticky_protects_range_match"
                return self._memory.current_state
            self._last_funnel_site = "predicate_match"
            return matched[0]

        # Sticky hold: if no new predicate matched, keep dwelling in the
        # current sticky state so multi-bar engine dwell is approximated.
        # Age expiry is enforced in _apply_transition_validity (entry indices
        # set only on transition — see _update_memory).
        if self._memory.current_state in self._STICKY_STATES:
            self._last_funnel_site = "sticky_hold_no_match"
            return self._memory.current_state

        # Predicate exhaustion -> ground state. Deliberately NOT the same site as
        # `sweep_age_expiry` above: same output "RANGE", opposite reasons.
        self._last_funnel_site = "ground_state_fallthrough"
        return "RANGE"

    def _continuous_gates_pass(self, state_name: str, raw: Mapping[str, float]) -> bool:
        """Apply continuous thresholds from config for selected states.

        Discrete feature states alone over-fire RETEST/EXECUTION because the
        pipeline ``retest_flag`` is a rolling-lookback OR of any recent sweep
        near EMA — far looser than the CRT engine's EXPANSION→RETEST gate.
        When raw continuous values are present, apply the declared thresholds.
        Missing values → pass (fail-open for synthetic / partial vectors).
        """
        thr = self._config.get("thresholds", {})

        if state_name == "SWEEP":
            return self._sweep_entry_allowed(raw)

        if state_name == "DISPLACEMENT":
            return self._displacement_entry_allowed(raw)

        if state_name == "EXPANSION":
            return self._expansion_entry_allowed(raw)

        if state_name in ("RETEST", "EXECUTION"):
            depth_max = float(thr["retest_depth_max"])
            depth = raw.get("retest_depth")
            if depth is not None and depth > depth_max:
                return False
            # Must arrive via the funnel (not cold-start from RANGE)
            if state_name == "RETEST" and self._memory.current_state not in (
                "EXPANSION", "RETEST"
            ):
                return False
            if state_name == "EXECUTION" and self._memory.current_state not in (
                "RETEST", "EXECUTION"
            ):
                return False
            # EXECUTION also requires risk score when present (engine score_threshold).
            # Without a score feature the gate fails closed — EXECUTION is the
            # rarest state and must not fire on retest_flag alone.
            if state_name == "EXECUTION":
                score = raw.get("score", raw.get("risk_score", raw.get("crt_structure_rule_score")))
                score_thr = float(thr["score_threshold"])
                if score is None:
                    return False  # fail closed: no score ⇒ no EXECUTION
                if score < score_thr:
                    return False

        return True

    def _sweep_entry_allowed(self, raw: Mapping[str, float]) -> bool:
        """Engine-grade SWEEP entry funnel (try_range_to_sweep).

        * Already in SWEEP → allow (sticky re-eval; age expiry handled earlier)
        * From RANGE → allow (founding event; detector is sweep_geometry)
        * From SHADOW_PENDING → allow (shadow collapse step to SWEEP)
        * Else → reject (cannot jump into SWEEP mid-funnel)

        Detector geometry (B1): ``htf_range`` uses engine HTF active-range
        cross-and-close-back; ``pipeline_swing`` uses FeaturePipeline
        liquidity_sweep when-block (legacy).
        """
        cur = self._memory.current_state
        if cur in ("SWEEP", "RANGE", "SHADOW_PENDING"):
            return True
        return False

    # ── B1 HTF-range sweep helpers ───────────────────────────────

    def _push_bar_ohlc(self, open_: float, high: float, low: float, close: float) -> None:
        buf = self._memory.ohlc_buffer
        buf.append((float(open_), float(high), float(low), float(close)))
        if len(buf) > self._ohlc_buffer_cap:
            del buf[: len(buf) - self._ohlc_buffer_cap]

    def _push_bar_ohlc_from_features(self, raw: Mapping[str, float]) -> None:
        o = raw.get("open")
        h = raw.get("high")
        l = raw.get("low")
        c = raw.get("close")
        if o is None or h is None or l is None or c is None:
            return
        self._push_bar_ohlc(float(o), float(h), float(l), float(c))

    def _rebuild_active_range(
        self, period: int, *, htf_id: Optional[str] = None
    ) -> None:
        """Freeze h_ref/l_ref from the last ``period`` OHLC bars (engine detect_htf_range).

        Also stamps ``range_htf_id`` (engine ``Range.htf_candle_id``) so subsequent
        HTF advances compare against the freeze, not the pre-rebuild current id.
        """
        buf = self._memory.ohlc_buffer
        if not buf or period < 1:
            self._memory.range_ready = False
            return
        window = buf[-period:] if len(buf) >= period else buf[:]
        highs = [b[1] for b in window]
        lows = [b[2] for b in window]
        self._memory.range_h_ref = max(highs)
        self._memory.range_l_ref = min(lows)
        self._memory.range_ready = self._memory.range_h_ref > self._memory.range_l_ref
        if htf_id is not None:
            self._memory.range_htf_id = str(htf_id)
        elif self._memory.active_htf_id:
            self._memory.range_htf_id = self._memory.active_htf_id

    def _publish_resolution_evidence(
        self, *, funnel_state: str, validity_state: str, final_state: str
    ) -> None:
        """Copy this bar's decision provenance into ``last_resolver_evidence``.

        `resolution_site` is the DECIDING stage, precedence
        ``injection > validity > funnel`` — because stages 3 and 4 OVERWRITE the
        funnel's answer, so attributing an overwritten bar to its funnel site
        would be confidently wrong. Both intermediate states are published too,
        so the analysis side can see the rewrite rather than infer it.

        No-op unless ``record_resolver_evidence`` is on. The SITES themselves are
        recorded unconditionally by the branches; only this publish is gated.
        """
        if not self.record_resolver_evidence or self.last_resolver_evidence is None:
            return
        validity_rewrote = validity_state != funnel_state
        injection_applied = final_state != validity_state
        if injection_applied:
            # An injection that changed the answer but named no site is a real
            # gap, not a zero — say so rather than silently crediting the funnel.
            site = self._last_injection_site or "engine_injection_unattributed"
        elif validity_rewrote:
            site = "transition_validity_rewrite"
        else:
            site = self._last_funnel_site
        self.last_resolver_evidence.update({
            "funnel_site": self._last_funnel_site,
            "funnel_state": funnel_state,
            "validity_state": validity_state,
            "validity_rewrote": validity_rewrote,
            "injection_state": final_state,
            "injection_applied": injection_applied,
            "resolution_site": site,
            "pre_predicate": site in _PRE_PREDICATE_SITES,
        })

    def _detect_htf_range_sweep(self, raw: Mapping[str, float]) -> int:
        """Engine RangeDetector.detect_sweep geometry.

        Returns +1 (sell-side / high sweep → SHORT), -1 (buy-side / low → LONG),
        or 0. Engine uses strict close inequalities: close < h_ref / close > l_ref.
        """
        if not self._memory.range_ready:
            return 0
        h = raw.get("high")
        l = raw.get("low")
        c = raw.get("close")
        if h is None or l is None or c is None:
            return 0
        h_ref = self._memory.range_h_ref
        l_ref = self._memory.range_l_ref
        swept_high = _swept_high(float(h), float(c), h_ref)
        swept_low = _swept_low(float(l), float(c), l_ref)
        if not swept_high and not swept_low:
            return 0
        # Engine (RangeDetector.detect_sweep, C1.4 / EQC-01, 2026-11-11): a bar that sweeps both
        # sides has no direction and makes no sweep. Mirrored here 2026-12-25 (was SHORT-first).
        if swept_high and swept_low:
            return 0
        if swept_high:
            return 1
        return -1

    def _shadow_dir_matches(self, sweep_sig: int) -> bool:
        """Engine: confirming sweep.direction == pending_displacement_dir."""
        pending = self._memory.pending_displacement_dir
        if pending in ("", "NONE") or sweep_sig == 0:
            # Unknown pending dir: allow resume (fail-open on incomplete memory)
            return True
        # sweep_sig +1 = sell-side = SHORT; -1 = buy-side = LONG
        want = "SHORT" if sweep_sig > 0 else "LONG"
        return pending == want

    def _displacement_entry_allowed(self, raw: Mapping[str, float]) -> bool:
        """Engine-grade DISPLACEMENT entry (try_sweep_to_displacement).

        ONLY from SWEEP. Gates (all must pass):
          0. directional contract (CH-directional-displacement-contract):
             LONG  → close > open; SHORT → close < open
          1. sweep age <= max_sweep_age_candles
          2. abs(close-open) >= atr_min_displacement * atr_abs
          3. body_ratio >= body_ratio_min
          4. candle_range (v4.0; ≡ engine wick_size) >= atr_multiplier_min * atr_abs
        """
        thr = self._config.get("thresholds", {})
        cur = self._memory.current_state

        if cur == "DISPLACEMENT":
            return True  # sticky dwell

        if cur != "SWEEP":
            return False

        # Stale sweep — do not promote (engine expires sweep → RANGE path)
        if self._sticky_age_expired("SWEEP"):
            return False

        close = raw.get("close")
        open_ = raw.get("open")
        if close is None or open_ is None:
            return False

        # Gate 0 — directional impulse. Sweep side is stored at SWEEP entry as
        # displacement_direction (+1 LONG / -1 SHORT). Fail-closed if unknown.
        want = int(self._memory.displacement_direction or 0)
        if want == 0:
            return False
        if want > 0 and not (float(close) > float(open_)):
            return False
        if want < 0 and not (float(close) < float(open_)):
            return False

        atr_abs = self._atr_abs(raw)
        if atr_abs is None or atr_abs <= 0:
            return False

        # (2) min body move in price units
        move = abs(float(close) - float(open_))
        min_move = float(thr["atr_min_displacement"]) * atr_abs
        if move < min_move:
            return False

        # (3) body_ratio
        body = raw.get("body_ratio")
        body_min = float(thr["body_ratio_min"])
        if body is not None and float(body) < body_min:
            return False

        # (4) candle_range vs ATR — engine try_sweep_to_displacement gate 4
        # (crt_engine_v2.py:1198 → candle.wick_size < atr_multiplier_min * atr_abs, where the
        # engine's Candle.wick_size ≡ FM-002 candle_range = high - low).
        # SCHEMA v4.0 renamed the canonical column `wick_size` → `candle_range`
        # (feature_schema.py:89): the canonical vector no longer carries `wick_size`, so the prior
        # `raw.get("wick_size")` was always None and this gate silently no-op'd on every real
        # vector — the shadow was looser than the engine here. feature_pipeline emits candle_range
        # ABSOLUTE (high - low, un-normalized), the same units as atr_abs, so the comparison is
        # direct (no relative/absolute guess). `wick_size` is kept only as a read-side fallback for
        # pre-v4 / synthetic dicts. Present on the canonical path ⇒ fail-closed like the engine;
        # genuinely absent (partial synthetic vector) ⇒ skip.
        candle_range = raw.get("candle_range", raw.get("wick_size"))
        if candle_range is not None:
            wick_min = float(thr["atr_multiplier_min"]) * atr_abs
            if float(candle_range) < wick_min:
                return False

        return True

    def _expansion_entry_allowed(self, raw: Mapping[str, float]) -> bool:
        """Engine-grade EXPANSION entry (try_displacement_to_expansion + shadow).

        Funnel (hard):
          * already in EXPANSION → allow (sticky re-evaluation / dwell)
          * from DISPLACEMENT → require ATR-distance extension past disp_close
          * from SWEEP / SHADOW_PENDING with pending_displacement_active →
            shadow resume (engine skips strength check)
          * otherwise → reject (engine never enters EXPANSION from RANGE)

        Continuous (DISPLACEMENT path only):
          * directional extension of close beyond displacement_candle_close
          * abs(close - disp_close) >= expansion_atr_min_distance * atr_abs
        """
        thr = self._config.get("thresholds", {})
        cur = self._memory.current_state

        if cur == "EXPANSION":
            return True  # dwell; lifecycle/TTL owns exit

        # Shadow resume: SHADOW_PENDING→SWEEP→EXPANSION collapse (43/60 engine entries)
        if cur in ("SWEEP", "SHADOW_PENDING") and self._memory.pending_displacement_active:
            return True

        if cur != "DISPLACEMENT":
            return False

        # ── DISPLACEMENT → EXPANSION: the engine's own rule (2026-10-16) ─────────────
        # config_layer.expansion_geometry is what StateMachine.try_displacement_to_expansion
        # calls; this used to be a near-copy. The bar's OHLC is required (no bar, no test).
        # Declared difference that remains: atr_abs is the vector's atr x close, not the
        # engine's own SMA-of-true-range state.atr_abs (same note as the reused RETEST rule).
        from config_layer.expansion_geometry import evaluate_displacement_to_expansion

        close, o = raw.get("close"), raw.get("open")
        if close is None or o is None:
            return False
        mem = self._memory
        geo = evaluate_displacement_to_expansion(
            direction=mem.displacement_direction,
            open_=float(o), close=float(close),
            # displacement_candle_close 0.0 is the memory's "unknown" (reset) value.
            disp_close=(mem.displacement_candle_close
                        if mem.displacement_candle_close > 0 else None),
            atr_abs=self._atr_abs(raw) or 0.0,
            expansion_atr_min_distance=float(thr["expansion_atr_min_distance"]),
        )
        return geo.passed

    def _atr_abs(self, raw: Mapping[str, float]) -> Optional[float]:
        """Resolve absolute ATR from the feature vector.

        Canonical ``atr_relative`` is ATR/close (FM-041); bare ``atr`` is price-unit ATR
        since schema 13.0. Engine gates use
        atr_abs in price units. When ``expansion_atr_is_relative`` is true
        (default), multiply by close.
        """
        atr = raw.get("atr_relative")
        if atr is None:
            return None
        thr = self._config.get("thresholds", {})
        # EPIC-84 FLAGGED, NOT FIXED: same reasoning as
        # continuous_disp_to_expansion above — expansion_atr_is_relative IS
        # declared in configs/formulas/market_crt_states.yaml (currently
        # `true`, matching this default); left unchanged given F-069's
        # documented sensitivity of this exact threshold cluster.
        relative = bool(thr["expansion_atr_is_relative"])
        close = raw.get("close")
        if relative and close is not None and close > 0:
            return float(atr) * float(close)
        return float(atr)

    def _retest_entry_allowed(self, raw: Mapping[str, float]) -> bool:
        """EXPANSION -> RETEST by the engine's OWN rule (STORY-83.11a).

        Calls ``config_layer.retest_geometry.evaluate_retest_geometry``, the function
        ``StateMachine.try_expansion_to_retest`` itself calls, so there is one rule, not two.
        Inputs come from resolver memory (the frozen range, the displacement direction and
        range) and this bar (close, atr). Fail-closed when any is missing: no range, unknown
        direction, no close, no ATR -> not a retest. Differences from the engine that remain
        and are declared, not hidden: ATR is the vector's ``atr`` (x close) rather than the
        engine's own ``atr_abs``; and on a shadow-resume EXPANSION the displacement range is
        unknown (memory was reset), so the [PATCH 7] strength check is skipped.
        """
        from config_layer.retest_geometry import evaluate_retest_geometry

        mem = self._memory
        if not mem.range_ready:
            return False
        direction = mem.displacement_direction
        if direction == 0:
            return False
        close = raw.get("close")
        if close is None:
            return False
        atr_abs = self._atr_abs(raw)
        if atr_abs is None:
            return False
        thr = self._config.get("thresholds", {})
        disp_range = mem.displacement_candle_range if mem.displacement_candle_range > 0 else None
        geo = evaluate_retest_geometry(
            is_long=(direction > 0),
            close=float(close), h_ref=mem.range_h_ref, l_ref=mem.range_l_ref,
            atr=atr_abs,
            displacement_range=disp_range,
            displacement_atr=atr_abs,
            retest_depth_max=float(thr["retest_depth_max"]),
            retest_atr_depth_fraction=float(thr["retest_atr_depth_fraction"]),
            retest_min_depth_atr_fraction=float(thr["retest_min_depth_atr_fraction"]),
            max_displacement_strength=float(thr["max_displacement_strength"]),
        )
        return geo.passed

    def _predicates_match(
        self,
        when: dict[str, list[str]],
        feature_states: dict[str, str],
    ) -> bool:
        """Check if all predicates in ``when`` match.

        AND across features: EVERY feature's state must be in its allowed list.
        OR within a feature: ANY of the listed states satisfies.
        """
        if not when:
            return True  # empty predicates always match
        for fname, allowed_states in when.items():
            actual = feature_states.get(fname)
            if actual is None:
                return False  # feature not available — predicate fails
            if actual not in allowed_states:
                return False
        return True

    def _apply_transition_validity(self, target: str) -> str:
        """Ensure the resolved state is a valid transition from current memory.

        Sticky dwell (engine-equivalent):
          - SWEEP / DISPLACEMENT / EXPANSION / RETEST persist across bars that
            no longer fire their entry predicates, until a *forward* transition
            or an age-based invalidate (thresholds.max_sweep_age_candles /
            expansion TTL). RANGE is NOT auto-reached on every non-match —
            that was collapsing multi-bar engine dwell into single-bar spikes.
          - RANGE remains reachable from sticky states only when the age window
            has expired (invalidate) or the target is an explicit valid edge.
        """
        current = self._memory.current_state
        if current == target:
            # Same-state hold: still check sticky age expiry
            if current in self._STICKY_STATES and self._sticky_age_expired(current):
                self._transition_count += 1
                return "RANGE"
            return target

        valid_targets = self._config["valid_transitions"].get(current, [])

        # Forward / lateral transitions declared in the graph.
        # RANGE from a sticky state is only taken on age expiry (or lifecycle
        # RESET, which bypasses this method via _force_range_reset). This keeps
        # multi-bar SWEEP/EXPANSION dwell intact inside an HTF window.
        if target in valid_targets:
            if (
                target == "RANGE"
                and current in self._STICKY_STATES
                and not self._sticky_age_expired(current)
            ):
                return current
            self._transition_count += 1
            return target

        # Not a declared edge: hold sticky state while age remains, else RANGE
        if current in self._STICKY_STATES:
            if self._sticky_age_expired(current):
                self._transition_count += 1
                return "RANGE"
            return current

        # Non-sticky (RANGE / SHADOW_PENDING / EXPIRED / RESOLUTION):
        # RANGE is always a valid soft reset from these
        if target == "RANGE":
            self._transition_count += 1
            return target

        return current

    # States that dwell across bars (engine state machine, not single-bar flags)
    _STICKY_STATES = frozenset({"SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION"})

    def _sticky_age_expired(self, state: str) -> bool:
        """Return True if the sticky state's age window has been exceeded."""
        thr = self._config.get("thresholds", {})
        idx = self._memory.candle_index

        if state == "SWEEP":
            # Engine: age > max_sweep_age_candles (strict greater-than)
            max_age = int(thr["max_sweep_age_candles"])
            if self._memory.sweep_candle_index < 0:
                return True
            return (idx - self._memory.sweep_candle_index) > max_age

        if state == "DISPLACEMENT":
            # B1e: engine has NO sticky age kill on DISPLACEMENT — only HTF reset
            # or successful →EXPANSION. A short max_displacement_age was forcing
            # RANGE before expansion gates could pass (7 fully-missed eng EXP eps).
            return False

        if state == "EXPANSION":
            return self._check_expired(self._memory.expansion_entry_ts)

        if state == "RETEST":
            # Soft-confirm window: soft_conf_max_candles (default 3)
            max_age = int(thr["soft_conf_max_candles"])
            if self._memory.retest_candle_index < 0:
                return True
            return (idx - self._memory.retest_candle_index) >= max_age

        if state == "EXECUTION":
            # Without full trade lifecycle, cap EXECUTION at soft-confirm window
            max_age = int(thr["soft_conf_max_candles"])
            # Use retest index as proxy entry if no dedicated execution index
            entry = self._memory.retest_candle_index
            if entry < 0:
                return True
            return (idx - entry) >= max_age

        return True

    def _update_memory(
        self,
        resolved: str,
        features: dict[str, float],
        timestamp: Optional[Any] = None,
    ) -> None:
        """Update state memory after resolution.

        Entry indices are set only on *transition into* a state (not on every
        dwell bar) so sticky age windows actually expire.
        """
        prev = self._memory.current_state
        entered = prev != resolved
        self._memory.current_state = resolved

        if resolved == "SWEEP" and entered:
            self._memory.sweep_candle_index = self._memory.candle_index
            # Engine: SellSideSweep (high) → SHORT (−1), BuySide → LONG (+1)
            if self._sweep_geometry == "htf_range":
                sig = self._detect_htf_range_sweep(features)
                if sig != 0:
                    # sig +1 = sell-side = SHORT; −1 = buy-side = LONG
                    self._memory.displacement_direction = -1 if sig > 0 else 1
                self._memory.sweep_price = self._sweep_price_of(sig, features)

        if resolved == "DISPLACEMENT" and entered:
            self._memory.displacement_candle_index = self._memory.candle_index
            self._memory.displacement_candle_close = float(features.get("close", 0.0) or 0.0)  # structural: absent close = no displacement price (0 identity)
            _o = features.get("open")
            self._memory.displacement_candle_open = float(_o) if _o is not None else None
            # STORY-83.11a: high-low of the displacement bar (engine Candle.wick_size), kept in
            # memory because EXPANSION can outlast the OHLC buffer. Unknown -> 0.0 (check skipped).
            _h, _l = features.get("high"), features.get("low")
            self._memory.displacement_candle_range = (
                float(_h) - float(_l) if _h is not None and _l is not None else 0.0
            )
            # Direction from candle body (engine Direction.LONG/SHORT); keep
            # sweep-direction fallback already stored at SWEEP entry.
            o = features.get("open")
            c = features.get("close")
            if o is not None and c is not None and c != o:
                self._memory.displacement_direction = 1 if c > o else -1
            elif self._memory.displacement_direction == 0:
                tb = features.get("trend_bias", 0.0)  # structural: absent bias = no direction (0 identity)
                self._memory.displacement_direction = (
                    1 if tb > 0 else (-1 if tb < 0 else 0)
                )

        if resolved == "EXPANSION" and entered:
            self._memory.expansion_entry_index = self._memory.candle_index
            self._memory.expansion_entry_ts = timestamp
            # Shadow resume consumes pending displacement (engine clears on confirm)
            if self._memory.pending_displacement_active:
                # STORY-83.11a: engine try_shadow_pending_to_expansion (crt_engine_v2.py:1118-1119)
                # RESTORES state.displacement_candle and state.direction from the pending memory
                # before collapsing to EXPANSION. The resolver used to discard them here, leaving
                # direction 0 for the whole shadow-resumed EXPANSION, so the reused RETEST geometry
                # could never be evaluated. Restore the two fields that geometry reads.
                _pdir = self._memory.pending_displacement_dir
                if _pdir in ("LONG", "SHORT"):
                    self._memory.displacement_direction = 1 if _pdir == "LONG" else -1
                self._memory.displacement_candle_range = self._memory.pending_displacement_range
                # Mode-C founding (2026-10-16): the reset wiped both bar indices, so every
                # shadow-resumed founding row had empty sweep_ts/displacement_ts and the engine
                # rejected it (resolver_founding_bar_missing). Restore them the way the engine
                # does: prior-window displacement candle + the new window's confirming sweep.
                # Nothing that picks a state reads these two indices here (SWEEP age is only
                # checked while in SWEEP), so the state track does not change.
                self._memory.displacement_candle_index = self._memory.pending_displacement_formed_idx
                self._memory.sweep_candle_index = self._memory.pending_sweep_candle_index
                self._memory.pending_sweep_candle_index = -1
                # Same pair for the retrace / extension reset: the engine restores the whole
                # displacement candle and keeps the confirming sweep as sweep_event.
                self._memory.displacement_candle_open = self._memory.pending_displacement_open
                if self._memory.pending_displacement_close is not None:
                    self._memory.displacement_candle_close = self._memory.pending_displacement_close
                self._memory.sweep_price = self._memory.pending_sweep_price
                self._memory.pending_displacement_open = None
                self._memory.pending_displacement_close = None
                self._memory.pending_sweep_price = None
                self._memory.pending_displacement_active = False
                self._memory.pending_displacement_ttl = 0
                self._memory.pending_displacement_formed_idx = -1
                self._memory.pending_displacement_dir = "NONE"
                self._memory.pending_displacement_range = 0.0

        if resolved == "RETEST" and entered:
            self._memory.retest_candle_index = self._memory.candle_index

        if resolved == "EXECUTION" and entered:
            self._memory.trade_active = True

        if resolved == "RESOLUTION":
            self._memory.trade_active = False

        if resolved == "RANGE" and prev == "SHADOW_PENDING":
            # Shadow expired — clear pending memory
            self._memory.pending_displacement_active = False
            self._memory.pending_sweep_candle_index = -1
            self._memory.pending_sweep_price = None

        if resolved == "SHADOW_PENDING" and entered:
            self._memory.pending_displacement_active = True
            self._memory.pending_sweep_candle_index = self._memory.candle_index
            self._memory.pending_sweep_price = (
                self._sweep_price_of(self._detect_htf_range_sweep(features), features)
                if self._sweep_geometry == "htf_range" else None
            )

    @staticmethod
    def _sweep_price_of(sig: int, features: Mapping[str, float]) -> Optional[float]:
        """detect_sweep's price: the swept high (sig +1, SHORT) or low (sig -1, LONG)."""
        key = "high" if sig > 0 else "low" if sig < 0 else None
        v = features.get(key) if key else None
        return float(v) if v is not None else None

    def _check_expired(self, timestamp: Optional[Any] = None) -> bool:
        """Check if the EXPANSION TTL has been exceeded.

        Returns True if the expansion has been active for too many candles
        or too many hours.
        """
        # 2026-10-21 (user: bug fix): the resolver calls the engine's own expiry rule
        # (crt_transition_ops.expansion_ttl_exceeded, gt_engine: age > limit) instead of
        # its former private age >= limit copy. MKT-P01.EXTENDED is the engine's EXPANSION.
        from config_layer.crt_transition_ops import EXPIRY_GT_ENGINE, expansion_ttl_exceeded

        thresholds = self._config.get("thresholds", {})
        max_candles = thresholds["max_expansion_age_candles"]
        max_hours = thresholds["max_expansion_age_hours"]
        age_hours = None
        if timestamp is not None and self._memory.expansion_entry_ts is not None:
            try:
                age_hours = (timestamp - self._memory.expansion_entry_ts).total_seconds() / 3600
            except (TypeError, AttributeError):
                age_hours = None  # cannot compute — skip hour check
        return expansion_ttl_exceeded(
            age_candles=self._memory.candle_index - self._memory.expansion_entry_index,
            age_hours=age_hours,
            max_candles=int(max_candles),
            max_hours=float(max_hours),
            boundary=EXPIRY_GT_ENGINE,
        )

    def _check_resolution(self, feature_states: dict[str, str]) -> bool:
        """Check if a trade should resolve.

        For feature-only resolution, we consider the trade resolved when
        the engine would reset to RANGE (no sweep, no displacement, etc.).
        This is a heuristic — actual resolution requires trade PnL tracking.
        """
        # If the bar is in RANGE and we had a trade active → resolved
        range_conditions = self._find_state_def("RANGE").get("when", {})
        return self._predicates_match(range_conditions, feature_states)

    def _find_state_def(self, name: str) -> dict:
        """Find a state definition by name."""
        for sd in self._config["states"]:
            if sd["name"] == name:
                return sd
        return {}


# ── HTF phase-lock helper ────────────────────────────────────────

def build_htf_id_timeline(
    n_bars: int,
    *,
    candles_per_htf: int = 4,
    instrument: str = "UNKNOWN",
) -> list[str]:
    """Build per-bar HTF window ids using the engine's HTFBuilder semantics.

    Byte-equivalent to ``runtime.backtest_v2.HTFBuilder``:
      - buffer candles until ``candles_per_htf`` is reached
      - on complete: ``{instrument}-HTF-{idx:06d}`` (1-based idx)
      - until first complete: id remains ``HTF-INIT``

    Used to **phase-lock** the resolver's HTF RESET clock to the engine so
    SWEEP↔RANGE off-diagonal cells are not inflated by warmup/index phase
    drift (FeaturePipeline drops ~78 warmup bars; internal counters would
    otherwise restart at 0 on the enriched slice).

    Args:
        n_bars: Length of the *raw* OHLCV stream (pre-warmup-drop).
        candles_per_htf: ``backtest.htf_candles_per_range`` (prod default 4).
        instrument: Prefix for HTF ids (e.g. ``XAUUSD``).

    Returns:
        List of length ``n_bars``; entry *i* is the HTF id *after* pushing
        candle *i* (0-based), matching ``htf.current_htf_id`` at the end of
        that bar's backtest iteration.
    """
    if n_bars < 0:
        raise ValueError(f"n_bars must be >= 0, got {n_bars}")
    if candles_per_htf <= 0:
        raise ValueError(f"candles_per_htf must be > 0, got {candles_per_htf}")

    ids: list[str] = []
    buffer_len = 0
    htf_idx = 0
    current_id = "HTF-INIT"
    for _ in range(n_bars):
        buffer_len += 1
        if buffer_len >= candles_per_htf:
            htf_idx += 1
            current_id = f"{instrument}-HTF-{htf_idx:06d}"
            buffer_len = 0
        ids.append(current_id)
    return ids


# ── Convenience function ─────────────────────────────────────────

def create_resolver(
    config_path: Optional[Path | str] = None,
    ontology_path: Optional[Path | str] = None,
    *,
    instrument: str | None = None,
    crt_config: object | None = None,
) -> CRTStateResolver:
    """Create a configured CRTStateResolver with optional overrides.

    Pass exactly one of ``instrument`` or ``crt_config`` (same rule as
    CRTStateResolver).
    """
    ontology = None
    if ontology_path:
        import yaml as _yaml
        with open(ontology_path, "r", encoding="utf-8") as fh:
            ontology = _yaml.safe_load(fh)
    return CRTStateResolver(
        config_path=config_path,
        ontology=ontology,
        instrument=instrument,
        crt_config=crt_config,
    )

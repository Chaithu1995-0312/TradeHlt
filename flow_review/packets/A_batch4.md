
============================== PACKET A-0121 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0121 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetZoneGate.__init__ -> ResolvedModel.require_artifact [i] -> recent_transition_path [i] -> BacktestRunner._bar_features_for [i] -> BarFeatureFrame.__init__ -> BarFeatureFrame.for_candle [i] -> BarFeatureFrame.for_timestamp -> BacktestRunner._bar_structure_choch_inputs [i]
- Called from: core.engine_runner:EngineRunner.__init__, engines.live_engine:get_zone_gate, identity.certify:run_certification, research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.__init__, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui

CODE (only these functions are under review; STUBS are context only)
### engines.live_engine:BitNetZoneGate.__init__  (src/engines/live_engine.py:100-173)
  100|     def __init__(
  101|         self,
  102|         zones:     list = None,
  103|         zone_path: str  = ZONE_REGISTRY_PATH,
  104|         enabled:   bool = True,
  105|         config:    dict = None,
  106|     ):
  107|         """
  108|         Parameters
  109|         ----------
  110|         zones     : pre-loaded zone list (if None, loaded from zone_path)
  111|         zone_path : path to zone_registry.json (default ZONE_REGISTRY_PATH)
  112|         enabled   : if False, gate is a no-op pass-through (default True)
  113|         config    : optional config dict. Supports:
  114|                     ``feature_cluster_similarity_min_samples`` (int, default 50) — if the total
  115|                     training sample count across all zones is below this
  116|                     threshold, the gate auto-bypasses with reason
  117|                     "underpowered_zone_registry" rather than producing
  118|                     spurious rejections from an under-trained registry.
  119|         """
  120|         self.enabled    = enabled
  121|         self._zone_path = zone_path
  122|         self._zones: list = []
  123|         self._underpowered: bool = False
  124|         # SCHEMA-V4 SAFETY NET (2026-07-22): the feature-name order the on-disk zone vectors
  125|         # (`mu`/`sigma`/`weights`) are aligned to. Read from the registry's own top-level
  126|         # `feature_order`; None means the registry predates the field and the caller must fall
  127|         # back to the ambient canonical order. See _validate_feature_order.
  128|         self.feature_order: list | None = None
  129|         # Number of top zone scores surfaced as ``top_scores`` for cluster weighting.
  130|         # The live spine enforces this fail-fast at the engine_runner config boundary
  131|         # (engine_runner.feature_cluster_similarity.top_k); the soft default here serves only standalone /
  132|         # manual callers (direct instantiation, _smoke_test.py). Default 3 = historical.
  133|         self._top_n: int = int((config or {}).get("zone_gate_top_k", 3))
  134|         # Hot-reload watcher: detects discover_zones promotion mid-session.
  135|         self._watcher = RegistryWatcher(zone_path)
  136| 
  137|         if not enabled:
  138|             log.info("BitNetZoneGate: disabled (pass-through mode)")
  139|             return
  140| 
  141|         if zones is not None:
  142|             self._zones = zones
  143|         else:
  144|             self._load_registry(zone_path)
  145|         self._watcher.mark_loaded()
  146| 
  147|         log.info(f"BitNetZoneGate: loaded {len(self._zones)} zones from {zone_path}")
  148| 
  149|         # ── Underpowered-registry guard ─────────────────────────────────────
  150|         # The zone "weight" field tracks the number of training samples in each
  151|         # cluster.  If the total is below feature_cluster_similarity_min_samples the registry was
  152|         # built from too few trades (often a cross-instrument bootstrap) and
  153|         # will produce noisy similarity scores.  In that case the gate
  154|         # auto-bypasses rather than injecting spurious rejections.
  155|         _cfg = config or {}
  156|         # T-22: NOT a silent config default. This is the standalone/unit-test tier of the
  157|         # same two-tier pattern used by core.acceptance_controller.__init__ — the live path
  158|         # always arrives via get_zone_gate(), which is fed from engine_runner's fail-fast
  159|         # _cfg_require("feature_cluster_similarity_min_samples"). A caller that constructs this class directly with
  160|         # no config is by definition not the configured spine, so there is no config to
  161|         # silently fall back FROM. Do not "fix" this to a strict read: it would break
  162|         # standalone construction without closing any real config-drift hole.
  163|         _min_samples = float(_cfg.get("feature_cluster_similarity_min_samples", 50))
  164|         _total_samples = sum(float(z.get("weight", 0)) for z in self._zones)
  165|         if self._zones and _total_samples < _min_samples:
  166|             self._underpowered = True
  167|             log.warning(
  168|                 "BitNetZoneGate: registry has only %.0f training samples "
  169|                 "(threshold %.0f).  Gate will auto-bypass with reason "
  170|                 "'underpowered_zone_registry'.  Rebuild the registry with "
  171|                 ">= %.0f per-instrument profitable trades to re-activate.",
  172|                 _total_samples, _min_samples, _min_samples,
  173|             )

### config_layer.model_resolver:ResolvedModel.require_artifact  (src/config_layer/model_resolver.py:68-74)
   68|     def require_artifact(self) -> Path:
   69|         if self.artifact_path is None or not self.artifact_path.exists():
   70|             raise RuntimeError(
   71|                 f"ResolvedModel[{self.family}]: artifact missing "
   72|                 f"version={self.version!r} path={self.artifact_path}"
   73|             )
   74|         return self.artifact_path

### config_layer.crt_engine_v2:recent_transition_path  (src/config_layer/crt_engine_v2.py:4211-4254)
 4211| def recent_transition_path(
 4212|     state: EngineState,
 4213|     n: int,
 4214| ) -> List[CRTTransitionEvent]:
 4215|     """Build a typed, windowed view of the last *n* state transitions.
 4216| 
 4217|     Reads from state.event_log (canonical truth) — no duplicate storage.
 4218|     Returns up to *n* `CRTTransitionEvent` items (fewer if the run has not
 4219|     yet produced that many transitions).
 4220| 
 4221|     Usage:
 4222|         path = recent_transition_path(engine.state, n=16)
 4223|         # Inject into features before orchestrator call:
 4224|         features["_transition_path"] = path
 4225| 
 4226|     The key ``"_transition_path"`` is the canonical dict key everywhere —
 4227|     never use ``"_transition_history"``.
 4228|     """
 4229|     transitions = [
 4230|         ev for ev in state.event_log
 4231|         if ev.event == "STATE_TRANSITION"
 4232|     ][-n:]
 4233| 
 4234|     result: List[CRTTransitionEvent] = []
 4235|     for ev in transitions:
 4236|         # EPIC-84: the STATE_TRANSITION emitter (StateMachine._transition) always writes these
 4237|         # four metadata keys and the from/to/reason fields -- read them strictly.
 4238|         meta = ev.metadata
 4239|         result.append(CRTTransitionEvent(
 4240|             candle_idx      = ev.candle_index,
 4241|             timestamp       = ev.timestamp,
 4242|             from_state      = ev.state_from,
 4243|             to_state        = ev.state_to,
 4244|             trigger_reason  = ev.reason,
 4245|             sweep_type      = meta["sweep_type"],
 4246|             disp_strength   = meta["displacement_atr_ratio"],   # FM-028 (legacy alias removed)
 4247|             atr             = float(meta["atr"]),
 4248|             # dict() copy THEN MappingProxyType:
 4249|             # - dict() prevents ev.metadata["features"]["x"]=y from silently
 4250|             #   reflecting through the proxy after construction.
 4251|             # - MappingProxyType raises TypeError on any write attempt.
 4252|             feature_snapshot = MappingProxyType(dict(meta["features"])),
 4253|         ))
 4254|     return result

### runtime.backtest_v2:BacktestRunner._bar_features_for  (src/runtime/backtest_v2.py:3006-3021)
 3006|     def _bar_features_for(self, candle: Candle) -> Optional[dict]:
 3007|         """[EPIC-84 A3b] The CRT engine's per-bar canonical features (intent keys only).
 3008| 
 3009|         A run with no feature frame at all is refused (never a silent zero-trade run). A bar
 3010|         with no row returns None: the engine then rejects a RETEST on that bar (user rule D7).
 3011|         """
 3012|         if self.feature_vectors is None:
 3013|             raise RuntimeError(
 3014|                 "EPIC-84 A3b: the CRT engine needs each bar's canonical features, but this run "
 3015|                 "has no feature frame (no csv_path). Construct BacktestRunner with the csv_path "
 3016|                 "or prebuilt_features."
 3017|             )
 3018|         if getattr(self, "_bar_feature_frame", None) is None:
 3019|             from features.bar_feature_frame import BarFeatureFrame
 3020|             self._bar_feature_frame = BarFeatureFrame(self.feature_vectors, self.feature_ts_to_idx)
 3021|         return self._bar_feature_frame.for_candle(candle)

### features.bar_feature_frame:BarFeatureFrame.for_timestamp  (src/features/bar_feature_frame.py:97-102)
   97|     def for_timestamp(self, ts) -> Optional[dict]:
   98|         idx = self._ts_to_idx.get(ts.strftime(_TS_FMT), -1)
   99|         if idx < 0:
  100|             return None
  101|         row = self._vectors[idx]
  102|         return {k: row[i] for k, i in _IDX.items()}

### runtime.backtest_v2:BacktestRunner._bar_structure_choch_inputs  (src/runtime/backtest_v2.py:2854-2875)
 2854|     def _bar_structure_choch_inputs(self, candle):
 2855|         """`(break_of_structure, trend_bias)` for this bar, JOINED from the canonical 48-dim
 2856|         vector — never re-derived.
 2857| 
 2858|         Both are canonical features (`FEATURE_INDEX_MAP`: break_of_structure=22, trend_bias=10),
 2859|         so reading them out of `self.feature_vectors` is a join against the same values the rest
 2860|         of the system uses. `(None, None)` when no vector exists for this timestamp, which the
 2861|         emitter records as `choch_basis="UNAVAILABLE_NO_PIPELINE_COLUMNS"` rather than silently
 2862|         substituting a locally-computed BOS.
 2863|         """
 2864|         if self.feature_vectors is None or not self.feature_ts_to_idx:
 2865|             return None, None
 2866|         try:
 2867|             idx = self.feature_ts_to_idx.get(
 2868|                 candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"), -1
 2869|             )
 2870|             if idx < 0:
 2871|                 return None, None
 2872|             row = self.feature_vectors[idx]
 2873|             return float(row[_BOS_IDX]), float(row[_TREND_BIAS_IDX])
 2874|         except Exception:  # noqa: BLE001
 2875|             return None, None
STUBS (callees outside this flow - signature + first docstring line only)
- utils.registry_refresh:RegistryWatcher.__init__  src/utils/registry_refresh.py:41  `def __init__(self, path: Union[str, Path]):`
- engines.live_engine:BitNetZoneGate._load_registry  src/engines/live_engine.py:227  `def _load_registry(self, path: str) -> None:`  - Load zone registry from JSON. Fail-safe: empty zones on any error.
- utils.registry_refresh:RegistryWatcher.mark_loaded  src/utils/registry_refresh.py:65  `def mark_loaded(self) -> None:`  - Latch the current mtime without signalling a reload.
TRIVIAL (omitted, <= 4 lines): BarFeatureFrame.__init__, BarFeatureFrame.for_candle

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0246 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0246 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  [config_layer.execution_planner] (authority: CLAUDE.md 11 (Phase 4), F-072, F-108)
  - Derives entry/SL/TP/RR/TTL from accepted signals; intent-specific TP multipliers and TTLs come from config.
  - SL/TP distances need a PRICE-UNIT ATR: canonical `atr` is close-relative (FM-041), price-unit is atr*close (FM-074).
  - Intent labels include REVERSAL and CONTINUATION; UNKNOWN is a rejection (F-108).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigRouter._load_map -> _require_symbol [i] -> _get_orchestrator [i] -> planner_config_from_production [i] -> ExecutionPlannerV1_2.__init__ [i] -> _tp_multiplier_reject [i] -> _live_sl_anchor_stop [i] -> compute_crt_levels [i]
- Called from: agent.modes.copilot_mode:_planner_plan, llm_research.forward_tester:run_forward_test, regime.config_router:ConfigRouter.__init__, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### regime.config_router:ConfigRouter._load_map  (src/regime/config_router.py:136-152)
  136|     def _load_map(self, map_path: str) -> dict:
  137|         """Load regime map from JSON file; falls back to hardcoded default."""
  138|         path = Path(map_path)
  139|         if not path.exists():
  140|             log.info(
  141|                 "ConfigRouter: regime map not found at %s — using default mapping",
  142|                 map_path,
  143|             )
  144|             return dict(_DEFAULT_REGIME_MAP)
  145|         try:
  146|             with open(path, encoding="utf-8") as f:
  147|                 loaded = json.load(f)
  148|             log.info("ConfigRouter: loaded regime map from %s", map_path)
  149|             return {**_DEFAULT_REGIME_MAP, **loaded}  # loaded overrides defaults
  150|         except Exception as exc:
  151|             log.warning("ConfigRouter: failed to load regime map (%s) — using default", exc)
  152|             return dict(_DEFAULT_REGIME_MAP)

### runtime.live_engine_hook:_require_symbol  (src/runtime/live_engine_hook.py:314-328)
  314| def _require_symbol(data: dict, *, source: str = "Live trade_data") -> str:
  315|     """Strict accessor for the instrument symbol — no fabricated default (T-11).
  316| 
  317|     Two call sites previously defaulted to ``"EURUSD"``, which invents a specific instrument:
  318|     orchestrator routing and downstream logging would then attribute a decision to the wrong
  319|     market. ``"UNKNOWN"`` (used for pure log strings elsewhere) is at least honest; a concrete
  320|     ticker is not.
  321|     """
  322|     v = data.get("symbol")
  323|     if v is None or not str(v).strip():
  324|         raise ValueError(
  325|             f"{source} missing required field: 'symbol'. No default is substituted "
  326|             "(T-11 no-silent-fallback rule) — a fabricated ticker misattributes the decision."
  327|         )
  328|     return str(v)

### runtime.live_engine_hook:_get_orchestrator  (src/runtime/live_engine_hook.py:780-788)
  780| def _get_orchestrator(pair: str, timeframe: str) -> "StrategyOrchestrator | None":
  781|     global _orchestrator
  782|     if _orchestrator is None and _ORCH_AVAILABLE and StrategyOrchestrator is not None:
  783|         try:
  784|             _orchestrator = StrategyOrchestrator(pair=pair, timeframe=timeframe)
  785|             logger.info("LIVE_HOOK: StrategyOrchestrator initialised (%s/%s).", pair, timeframe)
  786|         except Exception as exc:
  787|             logger.warning("LIVE_HOOK: StrategyOrchestrator init failed (ignored): %s", exc)
  788|     return _orchestrator

### config_layer.execution_planner:planner_config_from_production  (src/config_layer/execution_planner.py:125-144)
  125| def planner_config_from_production(prod_config: dict, symbol: str) -> dict:
  126|     """The planner config for ``symbol`` from a loaded production config (fail closed).
  127| 
  128|     execution_planner section  ∪  gate_intelligence section  ∪  breakout_disp_threshold
  129|     resolved per symbol from crt_engine (the SAME resolver the CRT engine uses, so the two
  130|     intent classifiers cannot diverge). Any missing section or key raises
  131|     ConfigKeyMissingError.
  132|     """
  133|     from config_layer.production_config import resolve_breakout_disp_threshold
  134| 
  135|     consumer = "planner_config_from_production"
  136|     ep = require_section(prod_config, "execution_planner", consumer=consumer)
  137|     gi = require_section(prod_config, "gate_intelligence", consumer=consumer)
  138|     crt = require_section(prod_config, "crt_engine", consumer=consumer)
  139|     params = require_section(prod_config, "params", consumer=consumer)
  140|     return {
  141|         **dict(ep),
  142|         **dict(gi),
  143|         "breakout_disp_threshold": resolve_breakout_disp_threshold(crt, symbol, params),
  144|     }

### config_layer.execution_planner:ExecutionPlannerV1_2.__init__  (src/config_layer/execution_planner.py:176-185)
  176|     def __init__(self, config: dict[str, Any]) -> None:
  177|         require_all(config, REQUIRED_CONFIG_KEYS,
  178|                     section_name="execution_planner", consumer="ExecutionPlannerV1_2")
  179|         self.config: dict[str, Any] = dict(config)
  180|         self._liq_sweep_semantics = str(self.config["liq_sweep_semantics"])
  181|         if self._liq_sweep_semantics not in LIQ_SWEEP_SEMANTICS:
  182|             raise ValueError(
  183|                 f"liq_sweep_semantics must be one of {LIQ_SWEEP_SEMANTICS}, "
  184|                 f"got {self._liq_sweep_semantics!r}"
  185|             )

### runtime.live_engine_hook:_tp_multiplier_reject  (src/runtime/live_engine_hook.py:186-203)
  186| def _tp_multiplier_reject(crt_cfg: dict, intent: str, execution_id: str) -> "dict | None":
  187|     """EPIC-84 D7: the reject result when the TP multipliers for ``intent`` are undeclared.
  188| 
  189|     Returns None when ``crt_engine.tp1_atr_multiplier_<intent>`` and ``tp2_atr_multiplier``
  190|     are both present; otherwise a reject dict with reason
  191|     ``config_key_missing:crt_engine.<key>`` (the trade is rejected, the engine keeps running).
  192|     """
  193|     tp1_key = f"tp1_atr_multiplier_{intent.lower()}"
  194|     missing = missing_keys(crt_cfg, [tp1_key, "tp2_atr_multiplier"])
  195|     if not missing:
  196|         return None
  197|     return {
  198|         "decision":            "reject",
  199|         "risk_reason":         missing_reason("crt_engine", missing),
  200|         "execution_id":        execution_id,
  201|         "final_position_size": 0.0,
  202|         "portfolio_state":     {},
  203|     }

### runtime.live_engine_hook:_live_sl_anchor_stop  (src/runtime/live_engine_hook.py:212-252)
  212| def _live_sl_anchor_stop(exec_cfg: dict, trade_data: dict,
  213|                          trade_plan: dict) -> "tuple[float | None, dict | None]":
  214|     """Resolve the live stop's anchor. Returns (sl_override, reject).
  215| 
  216|     `current_bar` (legacy) -> (None, None): compute_crt_levels anchors to this bar's low/high.
  217|     `crt_engine_stop` -> (stop, None) from the shadow CRT engine's `ExecutionEngine.stop_price`,
  218|     or (None, reject) naming why there is no stop: no shadow engine, no displacement setup,
  219|     the engine's direction differs from the plan's, or the stop is on the wrong side of entry.
  220|     The key is strict: a config without it raises (no silent default, §6.5).
  221|     """
  222|     anchor = _require_cfg(exec_cfg, "live_sl_anchor", "execution_planner")
  223|     if anchor not in LIVE_SL_ANCHORS:
  224|         raise ValueError(
  225|             f"execution_planner.live_sl_anchor={anchor!r} must be one of {LIVE_SL_ANCHORS}"
  226|         )
  227|     if anchor == "current_bar":
  228|         return None, None
  229| 
  230|     def _reject(reason: str) -> "tuple[None, dict]":
  231|         return None, {
  232|             "decision":            "reject",
  233|             "risk_reason":         f"sl_anchor_unavailable:{reason}",
  234|             "execution_id":        trade_plan.get("execution_id", "UNKNOWN"),
  235|             "final_position_size": 0.0,
  236|             "portfolio_state":     {},
  237|         }
  238| 
  239|     shadow = trade_data.get(_CRT_SHADOW_KEY)
  240|     if not isinstance(shadow, dict):
  241|         return _reject("no_crt_shadow")
  242|     direction = int(trade_plan["direction"])
  243|     slot = shadow.get(direction)
  244|     if not isinstance(slot, dict):
  245|         return _reject("invalid_direction")
  246|     stop = slot.get("stop")
  247|     if stop is None:
  248|         return _reject(str(slot.get("reason") or "unknown"))
  249|     entry = float(trade_plan["entry_price"])
  250|     if (direction == 1 and stop >= entry) or (direction == -1 and stop <= entry):
  251|         return _reject("inverted_sl")
  252|     return float(stop), None

### core.gate_intelligence:compute_crt_levels  (src/core/gate_intelligence.py:24-92)
   24| def compute_crt_levels(
   25|     entry: float,
   26|     direction: int,
   27|     low: float,
   28|     high: float,
   29|     atr: float,
   30|     sl_atr_buffer: float = 0.2,
   31|     tp1_mult: float = 1.0,
   32|     tp2_mult: float = 2.0,
   33|     *,
   34|     sl_override: float | None = None,
   35| ) -> dict[str, float]:
   36|     """
   37|     Compute SL, TP1, TP2 using the CRT engine formula.
   38| 
   39|     Mirrors crt_engine_v2.py lines 1162-1201 exactly.
   40|     LONG:  sl = low  - sl_atr_buffer * atr
   41|     SHORT: sl = high + sl_atr_buffer * atr
   42|     tp1   = entry + direction * tp1_mult * risk_dist
   43|     tp2   = entry + direction * tp2_mult * risk_dist
   44| 
   45|     Parameters
   46|     ----------
   47|     entry         : float — trade entry price
   48|     direction     : int   — 1 for LONG, -1 for SHORT
   49|     low           : float — current candle low
   50|     high          : float — current candle high
   51|     atr           : float — average true range (must be > 0)
   52|     sl_atr_buffer : float — ATR multiplier for SL offset (default 0.2)
   53|     tp1_mult      : float — TP1 R-multiple (default 1.0); use intent-specific values
   54|     tp2_mult      : float — TP2 R-multiple (default 2.0); use intent-specific values
   55|     sl_override   : float | None — a stop placed by another authority (the live hook's
   56|                     `live_sl_anchor=crt_engine_stop`: the shadow CRT engine's
   57|                     `ExecutionEngine.stop_price`). When given, it replaces the low/high anchor
   58|                     and TP1/TP2 are still R-multiples of |entry − sl|. None = legacy.
   59| 
   60|     Returns
   61|     -------
   62|     dict with keys: sl, tp1, tp2, risk_dist, rr
   63| 
   64|     Raises
   65|     ------
   66|     ValueError if atr <= 0 or direction not in (1, -1).
   67|     """
   68|     if atr <= 0:
   69|         raise ValueError(f"compute_crt_levels: atr must be > 0, got {atr}")
   70|     if direction not in (1, -1):
   71|         raise ValueError(
   72|             f"compute_crt_levels: direction must be 1 or -1, got {direction}"
   73|         )
   74| 
   75|     if sl_override is not None:
   76|         sl = float(sl_override)
   77|     elif direction == 1:
   78|         sl = low - sl_atr_buffer * atr
   79|     else:
   80|         sl = high + sl_atr_buffer * atr
   81| 
   82|     risk_dist = abs(entry - sl)
   83|     tp1 = entry + direction * tp1_mult * risk_dist
   84|     tp2 = entry + direction * tp2_mult * risk_dist
   85| 
   86|     return {
   87|         "sl":        sl,
   88|         "tp1":       tp1,
   89|         "tp2":       tp2,
   90|         "risk_dist": risk_dist,
   91|         "rr":        tp1_mult,
   92|     }
STUBS (callees outside this flow - signature + first docstring line only)
- strategies.strategy_orchestrator:StrategyOrchestrator.__init__  src/strategies/strategy_orchestrator.py:225  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:resolve_breakout_disp_threshold  src/config_layer/production_config.py:192  `def resolve_breakout_disp_threshold(`  - Resolve the per-symbol BREAKOUT displacement threshold.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- runtime.live_engine_hook:_require_cfg  src/runtime/live_engine_hook.py:168  `def _require_cfg(cfg: dict, key: str, section: str) -> object:`  - Strict CONFIG accessor — raises if the key is absent (T-22, CLAUDE.md Section 6.5).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0250 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0250 (tier A) - root runtime.analyze_fusion_shadow:main
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> analyze_log -> _extract_json_payload -> _safe_float
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.analyze_fusion_shadow:main  (src/runtime/analyze_fusion_shadow.py:128-160)
  128| def main() -> int:
  129|     parser = argparse.ArgumentParser(description="Analyze fusion evaluate_shadow telemetry.")
  130|     parser.add_argument(
  131|         "--log-path",
  132|         default="logs/flow_collector.log",
  133|         help="Collector log file path.",
  134|     )
  135|     parser.add_argument(
  136|         "--output-dir",
  137|         default="results/validation/automation",
  138|         help="Directory for analysis output JSON.",
  139|     )
  140|     args = parser.parse_args()
  141| 
  142|     log_path = (ROOT_DIR / args.log_path).resolve()
  143|     if not log_path.exists():
  144|         safe_print(f"[analyze_fusion_shadow] log file not found: {log_path}")
  145|         return 1
  146| 
  147|     summary = analyze_log(log_path)
  148|     out_dir = (ROOT_DIR / args.output_dir).resolve()
  149|     out_dir.mkdir(parents=True, exist_ok=True)
  150| 
  151|     stamp = summary["analyzed_at_utc"]
  152|     out_path = out_dir / f"fusion_shadow_{stamp}.json"
  153|     out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=True), encoding="utf-8")
  154|     safe_print(f"[analyze_fusion_shadow] wrote {out_path}")
  155|     safe_print(
  156|         "[analyze_fusion_shadow] "
  157|         f"shadow_records={summary['records_with_shadow']} "
  158|         f"avg_abs_delta={summary['delta_summary']['avg_abs_delta']:.6f}"
  159|     )
  160|     return 0

### runtime.analyze_fusion_shadow:analyze_log  (src/runtime/analyze_fusion_shadow.py:71-125)
   71| def analyze_log(log_path: Path) -> dict[str, Any]:
   72|     total_records = 0
   73|     fusion_records = 0
   74|     shadow_records = 0
   75|     missing_shadow_records = 0
   76|     deltas: list[float] = []
   77|     sample_ids: list[str] = []
   78| 
   79|     for raw_line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
   80|         payload = _extract_json_payload(raw_line)
   81|         if not isinstance(payload, dict):
   82|             continue
   83|         total_records += 1
   84| 
   85|         fusion = payload.get("fusion")
   86|         if not isinstance(fusion, dict):
   87|             continue
   88|         fusion_records += 1
   89| 
   90|         compute_score = _safe_float(fusion.get("final_score"))
   91|         shadow = fusion.get("evaluate_shadow")
   92|         if not isinstance(shadow, dict):
   93|             missing_shadow_records += 1
   94|             continue
   95| 
   96|         shadow_score = _safe_float(shadow.get("final_score"))
   97|         if compute_score is None or shadow_score is None:
   98|             missing_shadow_records += 1
   99|             continue
  100| 
  101|         shadow_records += 1
  102|         delta = shadow_score - compute_score
  103|         deltas.append(delta)
  104|         if len(sample_ids) < 10:
  105|             sample_ids.append(str(payload.get("id", "unknown")))
  106| 
  107|     avg_delta = sum(deltas) / len(deltas) if deltas else 0.0
  108|     abs_avg_delta = sum(abs(d) for d in deltas) / len(deltas) if deltas else 0.0
  109| 
  110|     return {
  111|         "analyzed_at_utc": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
  112|         "source_log": str(log_path.resolve()),
  113|         "records_total": total_records,
  114|         "records_with_fusion": fusion_records,
  115|         "records_with_shadow": shadow_records,
  116|         "records_missing_shadow": missing_shadow_records,
  117|         "delta_summary": {
  118|             "count": len(deltas),
  119|             "avg_delta_shadow_minus_compute": avg_delta,
  120|             "avg_abs_delta": abs_avg_delta,
  121|             "max_delta": max(deltas) if deltas else 0.0,
  122|             "min_delta": min(deltas) if deltas else 0.0,
  123|         },
  124|         "sample_trade_ids": sample_ids,
  125|     }

### runtime.analyze_fusion_shadow:_extract_json_payload  (src/runtime/analyze_fusion_shadow.py:44-68)
   44| def _extract_json_payload(line: str) -> dict[str, Any] | None:
   45|     line = line.strip()
   46|     if not line:
   47|         return None
   48|     # Collector log lines are prefixed by logger metadata before JSON payload.
   49|     idx = line.find("{")
   50|     if idx < 0:
   51|         return None
   52|     payload = line[idx:]
   53|     try:
   54|         loaded = json.loads(payload)
   55|     except json.JSONDecodeError as exc:
   56|         emit_integrity_event(
   57|             "JSONL_CORRUPTION",
   58|             "WARNING",
   59|             "src.runtime.analyze_fusion_shadow",
   60|             {
   61|                 "raw_preview": payload[:160],
   62|                 "error":       str(exc),
   63|             },
   64|         )
   65|         return None
   66|     if isinstance(loaded, dict):
   67|         return loaded
   68|     return None

### runtime.analyze_fusion_shadow:_safe_float  (src/runtime/analyze_fusion_shadow.py:34-41)
   34| def _safe_float(value: Any) -> float | None:
   35|     try:
   36|         num = float(value)
   37|     except (TypeError, ValueError):
   38|         return None
   39|     if not math.isfinite(num):
   40|         return None
   41|     return num
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0251 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0251 (tier A) - root runtime.unified_replay_harness:main
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _build_engine_runner_config -> _apply_month_filter [i] -> _resolve_timestamp_series -> _to_serializable [i] -> _summarize_bitnet_results [i]
- Called from: runtime.backtest_bitnet:run_backtest, runtime.unified_replay_harness:run_unified_replay
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_bitnet:_build_engine_runner_config  (src/runtime/backtest_bitnet.py:91-127)
   91| def _build_engine_runner_config(config: dict) -> dict:
   92|     """
   93|     Build EngineRunner config from the sectioned production config.
   94|     All sections are required — raises if any are absent.
   95|     Nested sections (fusion_engine, execution_planner, ultron_risk_gate)
   96|     are preserved as nested dicts so downstream consumers can access them.
   97|     """
   98|     if not isinstance(config, dict):
   99|         raise RuntimeError(
  100|             "_build_engine_runner_config: config must be a dict loaded from "
  101|             "configs/production/v1_multi_2026_03.json."
  102|         )
  103| 
  104|     required_sections = (
  105|         "engine_runner", "decision_engine", "fusion_engine",
  106|         "execution_planner", "ultron_risk_gate",
  107|     )
  108|     missing = [s for s in required_sections if not isinstance(config.get(s), dict)]
  109|     if missing:
  110|         raise RuntimeError(
  111|             f"_build_engine_runner_config: missing required sections in config: {missing}. "
  112|             "Add them to configs/production/v1_multi_2026_03.json."
  113|         )
  114| 
  115|     resolved = {}
  116|     resolved.update(config["engine_runner"])
  117|     resolved.update(config["decision_engine"])
  118|     # Nested sections preserved as keys for EngineRunner + downstream layers
  119|     resolved["fusion_engine"]    = config["fusion_engine"]
  120|     resolved["execution_planner"] = config["execution_planner"]
  121|     resolved["ultron_risk_gate"]  = config["ultron_risk_gate"]
  122| 
  123|     # Keep RR threshold consistent across DecisionEngine and CandleCommitment.
  124|     if "rr_threshold" in resolved and "min_rr" not in resolved:
  125|         resolved["min_rr"] = resolved["rr_threshold"]
  126| 
  127|     return resolved

### runtime.backtest_bitnet:_apply_month_filter  (src/runtime/backtest_bitnet.py:151-168)
  151| def _apply_month_filter(df: pd.DataFrame, months: int | None) -> pd.DataFrame:
  152|     """
  153|     Keep only the last `months` months (relative to max timestamp in the file).
  154|     """
  155|     if months is None:
  156|         return df
  157|     if months <= 0:
  158|         raise ValueError(f"months must be > 0, got {months}")
  159| 
  160|     ts = _resolve_timestamp_series(df)
  161|     if ts.isna().all():
  162|         raise ValueError("Timestamp parse failed for all rows; cannot apply month filter.")
  163| 
  164|     max_ts = ts.max()
  165|     cutoff = max_ts - pd.DateOffset(months=months)
  166|     mask = ts >= cutoff
  167|     out = df.loc[mask].copy()
  168|     return out.reset_index(drop=True)

### runtime.backtest_bitnet:_resolve_timestamp_series  (src/runtime/backtest_bitnet.py:130-148)
  130| def _resolve_timestamp_series(df: pd.DataFrame) -> pd.Series:
  131|     """
  132|     Resolve a timestamp series from common market-data column patterns.
  133|     """
  134|     lower_map = {str(c).strip().lower(): c for c in df.columns}
  135| 
  136|     single_candidates = ["timestamp", "datetime", "date time", "open time"]
  137|     for key in single_candidates:
  138|         if key in lower_map:
  139|             return pd.to_datetime(df[lower_map[key]], errors="coerce")
  140| 
  141|     if "date" in lower_map and "time" in lower_map:
  142|         merged = df[lower_map["date"]].astype(str) + " " + df[lower_map["time"]].astype(str)
  143|         return pd.to_datetime(merged, errors="coerce")
  144| 
  145|     raise ValueError(
  146|         "Could not resolve timestamp column. Expected one of "
  147|         "timestamp/datetime/date time/open time or date+time."
  148|     )

### runtime.backtest_bitnet:_to_serializable  (src/runtime/backtest_bitnet.py:76-88)
   76| def _to_serializable(obj):
   77|     """Recursively convert numpy types to Python native for JSON serialization."""
   78|     if isinstance(obj, np.floating):
   79|         return float(obj)
   80|     if isinstance(obj, np.integer):
   81|         return int(obj)
   82|     if isinstance(obj, np.ndarray):
   83|         return obj.tolist()
   84|     if isinstance(obj, dict):
   85|         return {k: _to_serializable(v) for k, v in obj.items()}
   86|     if isinstance(obj, (list, tuple)):
   87|         return [_to_serializable(i) for i in obj]
   88|     return obj

### runtime.unified_replay_harness:_summarize_bitnet_results  (src/runtime/unified_replay_harness.py:138-186)
  138| def _summarize_bitnet_results(results: list[dict]) -> dict:
  139|     total = len(results)
  140|     bitnet_reject = 0
  141|     errors = 0
  142|     execute = 0
  143|     reject = 0
  144|     adapter_reject = 0
  145|     accepted_by_score = 0
  146|     accepted_by_fallback = 0
  147|     accepted_by_override = 0
  148| 
  149|     for row in results:
  150|         decision = str(row.get("decision", "")).upper()
  151|         reason = str(row.get("reason", ""))
  152|         raw_decision = str(row.get("bitnet_raw_decision", row.get("bitnet_decision", ""))).upper()
  153|         final_decision = str(row.get("bitnet_decision", "")).upper()
  154|         bitnet_error = row.get("bitnet_error")
  155| 
  156|         if decision == "BITNET_REJECT":
  157|             bitnet_reject += 1
  158|         elif decision == "ERROR":
  159|             errors += 1
  160|         elif decision == "EXECUTE":
  161|             execute += 1
  162|         elif decision == "REJECT":
  163|             reject += 1
  164| 
  165|         if reason.startswith("adapter_"):
  166|             adapter_reject += 1
  167| 
  168|         if final_decision == "ACCEPT":
  169|             if raw_decision != "ACCEPT":
  170|                 accepted_by_override += 1
  171|             elif bitnet_error:
  172|                 accepted_by_fallback += 1
  173|             else:
  174|                 accepted_by_score += 1
  175| 
  176|     return {
  177|         "rows_total": total,
  178|         "bitnet_reject": bitnet_reject,
  179|         "errors": errors,
  180|         "engine_execute": execute,
  181|         "engine_reject": reject,
  182|         "adapter_reject": adapter_reject,
  183|         "accepted_by_score": accepted_by_score,
  184|         "accepted_by_fallback": accepted_by_fallback,
  185|         "accepted_by_override": accepted_by_override,
  186|     }

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0252 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0252 (tier A) - root runtime.backtest_v2:TradePathStats.to_dict
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradePathStats.to_dict -> TradeRecord.is_winner [i] -> TradeRecord.duration_candles [i] -> CapitalCurve.current_risk_amount [i] -> CapitalCurve.drawdown_pct [i] -> CapitalCurve.max_drawdown_pct [i] -> CapitalCurve.total_return_pct [i] -> CapitalCurve.to_dict [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:TradePathStats.to_dict  (src/runtime/backtest_v2.py:518-531)
  518|     def to_dict(self) -> dict:
  519|         return {
  520|             "mfe_price":      round(self.mfe_price, 8),
  521|             "mae_price":      round(self.mae_price, 8),
  522|             "bars_to_peak":   self.bars_to_peak,
  523|             "bars_to_trough": self.bars_to_trough,
  524|             "bars_observed":  self.bars_observed,
  525|             "mfe_rr":         round(self.mfe_rr, 6),
  526|             "mae_rr":         round(self.mae_rr, 6),
  527|             "capture_ratio":      None if self.capture_ratio is None else round(self.capture_ratio, 6),
  528|             "giveback":           None if self.giveback is None else round(self.giveback, 6),
  529|             "time_efficiency":    None if self.time_efficiency is None else round(self.time_efficiency, 6),
  530|             "adverse_efficiency": None if self.adverse_efficiency is None else round(self.adverse_efficiency, 6),
  531|         }

### runtime.backtest_v2:CapitalCurve.max_drawdown_pct  (src/runtime/backtest_v2.py:751-760)
  751|     def max_drawdown_pct(self) -> float:
  752|         if not self.equity_curve:
  753|             return 0.0
  754|         peak = self.equity_curve[0]
  755|         max_dd = 0.0
  756|         for eq in self.equity_curve:
  757|             peak = max(peak, eq)
  758|             dd = (peak - eq) / peak if peak > 0 else 0.0
  759|             max_dd = max(max_dd, dd)
  760|         return max_dd

### runtime.backtest_v2:CapitalCurve.to_dict  (src/runtime/backtest_v2.py:766-775)
  766|     def to_dict(self) -> dict:
  767|         return {
  768|             "initial_capital":    self.initial_capital,
  769|             "final_capital":      round(self.current_capital, 2),
  770|             "total_return_pct":   round(self.total_return_pct, 4),
  771|             "max_drawdown_pct":   round(self.max_drawdown_pct, 4),
  772|             "current_drawdown_pct": round(self.drawdown_pct, 4),
  773|             "peak_capital":       round(self.peak_capital, 2),
  774|             "equity_curve_len":   len(self.equity_curve),
  775|         }
TRIVIAL (omitted, <= 4 lines): TradeRecord.is_winner, TradeRecord.duration_candles, CapitalCurve.current_risk_amount, CapitalCurve.drawdown_pct, CapitalCurve.total_return_pct

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET A-0253 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0253 (tier A) - root runtime.backtest_v2:SlippageModel.compute_fill_prices
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SlippageModel.compute_fill_prices -> SlippageModel.entry_slip -> SlippageModel.exit_slip -> CandleLoader._detect_column [i] -> CandleLoader.stream [i] -> CandleLoader._parse_timestamp -> CandleLoader.count [i] -> TradeJournal.on_rejected [i]
- Called from: runtime.backtest_v2:TradeJournal.on_trade_closed, runtime.backtest_v2:TradeJournal.on_trade_opened
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:SlippageModel.compute_fill_prices  (src/runtime/backtest_v2.py:802-818)
  802|     def compute_fill_prices(
  803|         self, entry_raw: float, exit_raw: float,
  804|         direction: Direction, atr: float,
  805|         spread_half: float,
  806|     ) -> tuple[float, float, float, float]:
  807|         """
  808|         Returns (entry_fill, exit_fill, total_slippage, spread_cost).
  809|         spread_half = half_spread in price units.
  810|         """
  811|         e_slip = self.entry_slip(atr, direction)
  812|         x_slip = self.exit_slip(atr, direction)
  813|         # [G2] Spread: buyer pays ask (entry), seller receives bid (exit)
  814|         entry_fill = entry_raw + e_slip + spread_half
  815|         exit_fill  = exit_raw  + x_slip - spread_half
  816|         total_slip = abs(e_slip) + abs(x_slip)
  817|         spread_cost = 2 * spread_half   # round-trip spread cost in price units
  818|         return entry_fill, exit_fill, total_slip, spread_cost

### runtime.backtest_v2:CandleLoader._detect_column  (src/runtime/backtest_v2.py:1028-1033)
 1028|     def _detect_column(self, headers: list[str], field: str) -> Optional[int]:
 1029|         for alias in self.COLUMN_ALIASES.get(field, [field]):
 1030|             for i, h in enumerate(headers):
 1031|                 if h.strip().lower() == alias.lower():
 1032|                     return i
 1033|         return None

### runtime.backtest_v2:CandleLoader.stream  (src/runtime/backtest_v2.py:1039-1130)
 1039|     def stream(self) -> Iterator[Candle]:
 1040|         with io.StringIO(self.corpus.text, newline="") as f:
 1041|             reader = csv.reader(f)
 1042|             headers = [h.strip() for h in next(reader)]
 1043|             # B1 (2026-07-24): delegate ALL header resolution to the schema SSOT. This one call
 1044|             # replaces the former local `_detect_column` ×8 + `use_split` logic AND folds in the
 1045|             # L1 uniqueness + mandatory-presence checks. It raises on a duplicate header or a
 1046|             # missing mandatory column, so nothing here becomes a silent skip.
 1047|             cols = resolve_ohlcv_column_indices(
 1048|                 headers, source=f"Historical dataset {self.filepath}"
 1049|             )
 1050|             use_split = "date" in cols and "time" in cols
 1051|             date_col = cols.get("date")
 1052|             time_col = cols.get("time")
 1053|             ts_col   = cols.get("timestamp")
 1054|             o_col, h_col = cols["open"], cols["high"]
 1055|             l_col, c_col = cols["low"], cols["close"]
 1056|             v_col = cols["volume"]
 1057| 
 1058|             prev_ts: Optional[datetime] = None
 1059|             # B2 (2026-07-24): stamp a 0-based global candle position. The loader is now the
 1060|             # single INGESTION-stamp authority — `initialise_range` no longer re-stamps seed
 1061|             # candles off a `== 0` sentinel (which depended on this field being left at 0).
 1062|             # The CRT engine remains the SPINE authority: `process_candle` overwrites this with
 1063|             # its own `state.current_candle_index` on every bar, so spine reads are unchanged.
 1064|             # This stamp is what OFF-spine consumers (research scripts, telemetry on raw candles)
 1065|             # and the one-time seed window see. Counts YIELDED candles, not CSV lines, so a
 1066|             # skipped blank row does not create an index gap.
 1067|             _candle_pos = 0
 1068|             # B5 (2026-07-24): a trailing blank line at EOF is benign, but a blank line BETWEEN
 1069|             # data rows is corruption and must not be silently swallowed (the loader otherwise
 1070|             # never silent-skips). A streaming loop can't look ahead, so detect it RETROACTIVELY:
 1071|             # remember a skipped blank; if a real data row appears after it, that blank was
 1072|             # mid-file → raise.
 1073|             _pending_blank_line: Optional[int] = None
 1074|             for line_num, row in enumerate(reader, start=2):
 1075|                 if not row or all(not cell.strip() for cell in row):
 1076|                     _pending_blank_line = line_num   # tolerate iff nothing follows (trailing)
 1077|                     continue
 1078|                 if _pending_blank_line is not None:
 1079|                     raise DatasetIntegrityError(
 1080|                         f"Blank line {_pending_blank_line} inside data (a data row follows at "
 1081|                         f"line {line_num}) in {self.filepath} — a mid-file blank is corruption, "
 1082|                         "not a tolerable trailing newline."
 1083|                     )
 1084|                 # B4 (2026-07-24): coerce OHLCV with source/line context. `float()` used to run
 1085|                 # bare below, so a non-numeric cell (or a short row) raised a contextless
 1086|                 # ValueError/IndexError; validate_ohlcv_row's informative message never fired
 1087|                 # because coercion failed first. Coerce here, attributing the failure.
 1088|                 try:
 1089|                     if use_split:
 1090|                         raw_ts = row[date_col].strip() + " " + row[time_col].strip()
 1091|                     else:
 1092|                         raw_ts = row[ts_col].strip()
 1093|                     o   = float(row[o_col]); h = float(row[h_col])
 1094|                     l   = float(row[l_col]); c = float(row[c_col])
 1095|                     vol = float(row[v_col])
 1096|                 except (ValueError, IndexError) as exc:
 1097|                     raise ValueError(
 1098|                         f"Historical dataset {self.filepath} (line {line_num}): "
 1099|                         f"non-numeric or missing OHLCV cell: {exc}"
 1100|                     ) from exc
 1101|                 ts  = self._parse_timestamp(raw_ts)
 1102|                 # L2 inline backstop — sequence integrity. The full pre-flight
 1103|                 # gate (dataset_integrity.validate_dataset) does the complete
 1104|                 # analysis; this always-on guard catches duplicate/out-of-order
 1105|                 # timestamps even if a caller streams a file without pre-flight.
 1106|                 if prev_ts is not None:
 1107|                     if ts == prev_ts:
 1108|                         raise DatasetIntegrityError(
 1109|                             f"Duplicate timestamp {ts.isoformat()} (line {line_num}) "
 1110|                             f"in {self.filepath}"
 1111|                         )
 1112|                     if ts < prev_ts:
 1113|                         raise ValueError(
 1114|                             f"Out-of-order timestamp {ts.isoformat()} < "
 1115|                             f"{prev_ts.isoformat()} (line {line_num}) in {self.filepath}"
 1116|                         )
 1117|                 prev_ts = ts
 1118|                 # o/h/l/c/vol already coerced above (B4) with source/line context.
 1119|                 # Phase 2 — value integrity: non-negative volume, candle
 1120|                 # consistency. Malformed rows now RAISE (no silent skip) so a
 1121|                 # corrupt dataset fails fast instead of yielding a truncated
 1122|                 # candle stream.
 1123|                 validate_ohlcv_row(
 1124|                     o, h, l, c, vol,
 1125|                     source=f"Historical dataset {self.filepath}",
 1126|                     line=line_num,
 1127|                 )
 1128|                 yield Candle(timestamp=ts, open=o, high=h, low=l, close=c,
 1129|                              volume=vol, index=_candle_pos)
 1130|                 _candle_pos += 1

### runtime.backtest_v2:TradeJournal.on_rejected  (src/runtime/backtest_v2.py:1387-1392)
 1387|     def on_rejected(self, reason: str, candle_index: int, ts: datetime,
 1388|                     state_path: list, risk_score: float = 0.0) -> None:
 1389|         self.rejections.append(RejectionRecord(
 1390|             candle_index=candle_index, timestamp=ts,
 1391|             reason=reason, state_path=state_path[:], risk_score=risk_score,
 1392|         ))
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:resolve_ohlcv_column_indices  src/data_ingestion/ohlcv_schema.py:119  `def resolve_ohlcv_column_indices(`  - SSOT column-index resolver for row-streaming OHLCV loaders (B1).
- data_ingestion.ohlcv_schema:validate_ohlcv_row  src/data_ingestion/ohlcv_schema.py:283  `def validate_ohlcv_row(`  - Value-integrity gate for one already-parsed candle (streaming/CSV loaders).
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises
TRIVIAL (omitted, <= 4 lines): SlippageModel.entry_slip, SlippageModel.exit_slip, CandleLoader._parse_timestamp, CandleLoader.count

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.crt_engine_v2.Candle, data_ingestion.ohlcv_schema.DatasetIntegrityError

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


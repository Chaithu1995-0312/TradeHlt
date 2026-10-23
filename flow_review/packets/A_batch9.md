
============================== PACKET A-0280 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0280 (tier A) - root runtime.crt_construction_trace:ConstructionTraceEmitter.emit
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConstructionTraceEmitter.emit -> _state_name -> ConstructionTraceEmitter._write -> CRTStateResolver.resolve_metadata [i]
- Called from: runtime.crt_construction_trace:ConstructionTraceEmitter.emit_warmup, scripts.research.retest_divergence_probe:main
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_construction_trace:ConstructionTraceEmitter.emit  (src/runtime/crt_construction_trace.py:328-464)
  328|     def emit(
  329|         self,
  330|         *,
  331|         bar_index: int,
  332|         timestamp,
  333|         htf_id: Optional[str],
  334|         engine_state_before,
  335|         engine_state_after,
  336|         engine_action: Optional[str],
  337|         engine_reason: Optional[str],
  338|         feature_dict: Optional[dict],
  339|         gate_hooks,
  340|         engine_live: Optional[dict] = None,
  341|         transitions: Optional[list] = None,
  342|     ) -> None:
  343|         """Build and write the full record for one processed bar.
  344| 
  345|         Called AFTER `CRTEngine.process_candle` has returned. `feature_dict` is the canonical
  346|         vector as a name->value mapping for THIS bar, or None on a lookup miss (the ontology
  347|         side is then recorded as `ontology_state=None`,
  348|         `divergence_pair="ENGINE:X|ONTO:NO_FEATURES"` rather than silently skipped — a missing
  349|         feature row is itself information, not a gap to paper over).
  350|         """
  351|         if not self.cfg.enabled:
  352|             return
  353| 
  354|         eng_before = _state_name(engine_state_before)
  355|         eng_after = _state_name(engine_state_after)
  356| 
  357|         onto_reason = "NO_FEATURES"
  358|         if feature_dict is None:
  359|             onto_state = None
  360|         else:
  361|             # Never let a resolver failure (schema drift, an unexpected corpus, a future
  362|             # predicate-validation error) take the backtest down with it -- this is an
  363|             # observation sidecar, same discipline as `_build_bar_structure_emitter`
  364|             # ("Construction failure NEVER breaks a backtest"). Degrades to
  365|             # `ontology_state=None` (recorded via `divergence_pair`), never re-raises.
  366|             try:
  367|                 onto_state = self._resolver.resolve(
  368|                     feature_dict, timestamp=timestamp, htf_id=htf_id
  369|                 )
  370|             except Exception as exc:  # noqa: BLE001
  371|                 logger.warning(
  372|                     "CRTStateResolver.resolve() failed at bar_index=%s (recorded as "
  373|                     "ontology_state=None, backtest unaffected): %s", bar_index, exc,
  374|                 )
  375|                 onto_state = None
  376|                 onto_reason = "RESOLVER_ERROR"
  377| 
  378|         # ---- resolver envelope (v2.0.0): F_t | S_t, never a rival S_t ----
  379|         # OBSERVATION ONLY, and degrades the same way `resolve()` above does: this is a
  380|         # sidecar, so a resolver failure records an absent envelope rather than taking the
  381|         # backtest down. `resolve_metadata` is proven not to disturb the resolver's own
  382|         # sequence (tests/test_resolver_metadata.py::test_behavior_neutral), so calling it
  383|         # beside `resolve()` on the same bar cannot perturb `ontology_state`.
  384|         resolver_meta = None
  385|         if self.cfg.record_resolver_engine and feature_dict is not None:
  386|             try:
  387|                 resolver_meta = self._resolver.resolve_metadata(
  388|                     feature_dict, timestamp=timestamp
  389|                 )
  390|             except Exception as exc:  # noqa: BLE001
  391|                 logger.warning(
  392|                     "CRTStateResolver.resolve_metadata() failed at bar_index=%s (recorded as "
  393|                     "resolver.* = None, backtest unaffected): %s", bar_index, exc,
  394|                 )
  395| 
  396|         rec = OrderedDict(self._identity)
  397|         rec["bar_index"] = int(bar_index)
  398|         rec["timestamp"] = timestamp.isoformat() if timestamp is not None else None
  399|         rec["emitted_by"] = EMITTED_BY
  400|         rec["phase"] = "LIVE"
  401|         rec["engine_state_before"] = eng_before
  402|         rec["engine_state_after"] = eng_after
  403|         rec["engine_action"] = engine_action
  404|         rec["engine_reason"] = engine_reason
  405|         rec["ontology_state"] = onto_state
  406| 
  407|         # ---- comparison (RISK 3: engine state must be one of the 9 M15 states to count) ----
  408|         if onto_state is None:
  409|             rec["agree"] = None
  410|             rec["divergence_pair"] = f"ENGINE:{eng_after}|ONTO:{onto_reason}"
  411|         elif eng_after not in ONTOLOGY_M15_STATES:
  412|             # Parent-CRT / out-of-vocabulary engine state — not comparable (RISK 3), not a
  413|             # disagreement. Recorded, not silently dropped.
  414|             rec["agree"] = None
  415|             rec["divergence_pair"] = f"ENGINE:{eng_after}|ONTO:{onto_state}|OUT_OF_SCOPE"
  416|         else:
  417|             agree = eng_after == onto_state
  418|             rec["agree"] = agree
  419|             rec["divergence_pair"] = None if agree else f"ENGINE:{eng_after}|ONTO:{onto_state}"
  420|             self._compared_count += 1
  421|             if agree:
  422|                 self._agree_count += 1
  423| 
  424|         # ---- engine gate detail (RISK: cost -- measured separately, see verification) ----
  425|         if gate_hooks is not None and self.cfg.record_engine_gates:
  426|             from runtime.crt_baseline_trace import _jsonable
  427| 
  428|             rec["engine_gates"] = [
  429|                 _jsonable(dataclasses.asdict(g)) for g in gate_hooks.guards
  430|             ]
  431|         else:
  432|             rec["engine_gates"] = None
  433| 
  434|         # ---- v2.0.0 envelope: both constructions, side by side, non-contradictory ----
  435|         # `engine.*` is the EXECUTION authority's answer; `resolver.*` is the feature-
  436|         # conditioned view beside it. The legacy `ontology_state`/`agree`/`divergence_pair`
  437|         # above are RETAINED for backward lineage, and `agree_scope` exists so no reader
  438|         # mistakes that feature-conditioned diagnostic for a verdict on engine truth.
  439|         rec["agree_scope"] = "m15_ontology_injection_none"
  440|         rec["engine.crt_state"] = eng_after
  441|         # A list, never a scalar: `try_shadow_resume` fires TWO transitions inside one
  442|         # `process_candle` (crt_engine_v2.py:1094-1105), so a "last transition" field would
  443|         # silently drop the intermediate one. Empty list = bar had none; None = caller did
  444|         # not supply the capture at all. Absent and empty are different facts.
  445|         rec["engine.transitions"] = transitions
  446|         rec["engine.live_context"] = engine_live
  447|         rec["resolver.feature_vector"] = resolver_meta.feature_vector if resolver_meta else None
  448|         rec["resolver.l2_map"] = resolver_meta.l2_map if resolver_meta else None
  449|         rec["resolver.predicate_affinity"] = (
  450|             resolver_meta.predicate_affinity if resolver_meta else None
  451|         )
  452|         rec["resolver.continuous_passed"] = (
  453|             resolver_meta.continuous_passed if resolver_meta else None
  454|         )
  455|         rec["resolver.projected_site"] = (
  456|             resolver_meta.projected_funnel_site if resolver_meta else None
  457|         )
  458|         rec["resolver.supply_ok"] = resolver_meta.supply_ok if resolver_meta else None
  459|         rec["resolver.missing_when"] = (
  460|             list(resolver_meta.missing_when) if resolver_meta else None
  461|         )
  462|         rec["producer_id"] = "resolver_engine_v1"
  463| 
  464|         self._write(rec)

### runtime.crt_construction_trace:_state_name  (src/runtime/crt_construction_trace.py:203-208)
  203| def _state_name(state: Any) -> Optional[str]:
  204|     """Normalise a CRT state to its NAME. Mirrors `bar_structure_snapshot._state_name` exactly
  205|     so the two modules agree on how a state prints regardless of enum-vs-str input."""
  206|     if state is None:
  207|         return None
  208|     return getattr(state, "name", None) or str(state)

### features.crt_state_resolver:CRTStateResolver.resolve_metadata  (src/features/crt_state_resolver.py:976-1081)
  976|     def resolve_metadata(
  977|         self,
  978|         features: Mapping[str, float] | Sequence[float],
  979|         *,
  980|         timestamp: Optional[Any] = None,
  981|         enforce_required_when: bool = True,
  982|     ) -> ResolverMetadata:
  983|         """The resolver's `F_t | S_t` view for one bar. Returns NO state label — read the docstring.
  984| 
  985|         OBSERVATION ONLY. This method NEVER advances resolution: it does not touch
  986|         `_memory`, `_counts`, `_transition_count`, the OHLC buffer, the HTF id, or the
  987|         published resolution sites. Calling it between `resolve()` calls is a no-op on
  988|         everything `resolve()` subsequently returns — pinned by
  989|         `tests/test_resolver_metadata.py::test_behavior_neutral`, which is what makes the
  990|         `_resolve_from_features` reuse below safe.
  991| 
  992|         WHAT `projected_funnel_site` MEANS (and does not)
  993|         -------------------------------------------------
  994|         It is the branch `_resolve_from_features` reaches **at current memory**, evaluated
  995|         BEFORE the lifecycle work `resolve()` performs ahead of its own funnel call
  996|         (`_push_bar_ohlc_from_features`, `candle_index += 1`, `_advance_htf`,
  997|         `_apply_lifecycle_resets`, `_tick_shadow_ttl`). So it is NOT "what `resolve()` would
  998|         return for this bar" — on a gap/HTF-reset bar the two legitimately differ. The name
  999|         says `funnel_site` rather than `projected_state` for exactly that reason: a field
 1000|         whose name implies more than it measures is this repository's most expensive recurring
 1001|         defect (F-088).
 1002| 
 1003|         The real `_resolve_from_features` is called rather than reimplemented — it writes only
 1004|         `_last_funnel_site` (and, flag-gated, `last_resolver_evidence["sweep_sig"]`), and every
 1005|         helper it reaches is self-write-free — so a hand-copied "pure twin" would buy nothing
 1006|         and would silently diverge the first time the funnel is edited.
 1007| 
 1008|         Args:
 1009|             features: canonical vector or name->value mapping, as `resolve()` accepts.
 1010|             timestamp: optional bar timestamp (TTL checks inside the funnel).
 1011|             enforce_required_when: when True (default) an unsupplied `when:`-named feature
 1012|                 raises, matching `resolve():611`. When False the same set is reported in
 1013|                 `missing_when` and evaluation continues — the trace prefers a recorded gap
 1014|                 over a dropped row.
 1015| 
 1016|         Raises:
 1017|             PredicateValidationError: on a malformed vector, a missing VECTOR-BOUND stateful
 1018|                 feature, or (when enforcing) an unsupplied `when:`-named feature.
 1019|         """
 1020|         feat_dict = self._normalize_features(features)
 1021|         feature_states = self._classify_l2_map(feat_dict)
 1022| 
 1023|         missing = self._required_when_features - feat_dict.keys() - self._waived_when_features
 1024|         if missing and enforce_required_when:
 1025|             raise PredicateValidationError(self._missing_supply_message(missing))
 1026| 
 1027|         # ── per-state predicate affinity + continuous gates ──────────
 1028|         # `self._config["states"]` is a LIST of state dicts, not a mapping — mirror
 1029|         # `_resolve_from_features`'s own iteration and its two skip rules exactly, or the
 1030|         # affinity map describes states that funnel never considers.
 1031|         cur = self._memory.current_state
 1032|         predicate_affinity: dict[str, bool] = {}
 1033|         continuous_passed: dict[str, bool] = {}
 1034|         for state_def in self._config["states"]:
 1035|             name = state_def["name"]
 1036|             when = state_def.get("when", {})
 1037| 
 1038|             # Skip 1 (mirrors the funnel): memory-only states carry no `when:` block.
 1039|             if state_def.get("requires_memory", False) and not when:
 1040|                 continue
 1041|             # Skip 2 (mirrors the funnel): under htf_range, SWEEP/DISPLACEMENT/EXPANSION
 1042|             # entry is continuous-gate owned, so their when-blocks are not re-read on entry.
 1043|             if self._sweep_geometry == "htf_range" and name in (
 1044|                 "SWEEP", "DISPLACEMENT", "EXPANSION"
 1045|             ) and cur != name:
 1046|                 continue
 1047| 
 1048|             # An empty `when:` is unconditionally True in `_predicates_match`; recording that
 1049|             # as "affinity" would read as evidence when it is the absence of a predicate.
 1050|             if when:
 1051|                 predicate_affinity[name] = self._predicates_match(when, feature_states)
 1052|             continuous_passed[name] = self._continuous_gates_pass(name, feat_dict)
 1053| 
 1054|         # ── projected funnel site (read-only window) ─────────────────
 1055|         _saved_site = self._last_funnel_site
 1056|         _saved_injection = self._last_injection_site
 1057|         _saved_evidence = self.last_resolver_evidence
 1058|         # `last_resolver_evidence` is mutated IN PLACE by the funnel
 1059|         # (`last_resolver_evidence["sweep_sig"] = ...`), so restoring the reference afterwards
 1060|         # would not undo it. Detach it for the window instead — the funnel's write is guarded
 1061|         # on `is not None`, so nulling it means the write never happens at all.
 1062|         self.last_resolver_evidence = None
 1063|         try:
 1064|             self._resolve_from_features(feature_states, timestamp, feat_dict)
 1065|             projected = self._last_funnel_site
 1066|         finally:
 1067|             self._last_funnel_site = _saved_site
 1068|             self._last_injection_site = _saved_injection
 1069|             self.last_resolver_evidence = _saved_evidence
 1070| 
 1071|         return ResolverMetadata(
 1072|             l2_map=dict(sorted(feature_states.items())),
 1073|             feature_vector=dict(feat_dict),
 1074|             predicate_affinity=predicate_affinity,
 1075|             continuous_passed=continuous_passed,
 1076|             projected_funnel_site=projected,
 1077|             supply_ok=not missing,
 1078|             missing_when=tuple(sorted(missing)),
 1079|             config_source=self._config_source,
 1080|             config_version=self._config_version,
 1081|         )
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_baseline_trace:_jsonable  src/runtime/crt_baseline_trace.py:24  `def _jsonable(v: Any) -> Any:`
- runtime.crt_construction_trace:ConstructionTraceEmitter.flush  src/runtime/crt_construction_trace.py:474  `def flush(self) -> None:`
- features.crt_state_resolver:CRTStateResolver._normalize_features  src/features/crt_state_resolver.py:1596  `def _normalize_features(`  - Normalize features to a name→value dict.
- features.crt_state_resolver:CRTStateResolver._classify_l2_map  src/features/crt_state_resolver.py:1609  `def _classify_l2_map(self, feat_dict: Mapping[str, float]) -> dict[str, str]:`  - The full L2 feature-state map for one bar.
- features.crt_state_resolver:CRTStateResolver._missing_supply_message  src/features/crt_state_resolver.py:1576  `def _missing_supply_message(self, missing: set[str]) -> str:`  - Explain WHICH feature is missing, WHY it is required, and WHO emits it.
- features.crt_state_resolver:CRTStateResolver._predicates_match  src/features/crt_state_resolver.py:2194  `def _predicates_match(`  - Check if all predicates in ``when`` match.
- features.crt_state_resolver:CRTStateResolver._continuous_gates_pass  src/features/crt_state_resolver.py:1833  `def _continuous_gates_pass(self, state_name: str, raw: Mapping[str, float]) -> bool:`  - Apply continuous thresholds from config for selected states.
- features.crt_state_resolver:CRTStateResolver._resolve_from_features  src/features/crt_state_resolver.py:1641  `def _resolve_from_features(`  - Evaluate feature states against CRT state predicates.
TRIVIAL (omitted, <= 4 lines): ConstructionTraceEmitter._write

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


============================== PACKET A-0281 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0281 (tier A) - root runtime.crt_fail_reason_counters:CRTFailReasonCounters.reset_bar
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTFailReasonCounters.reset_bar -> CRTFailReasonCounters.record_guard [i] -> CRTFailReasonCounters.as_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_fail_reason_counters:CRTFailReasonCounters.record_guard  (src/runtime/crt_fail_reason_counters.py:59-83)
   59|     def record_guard(
   60|         self,
   61|         *,
   62|         guard_id: str,
   63|         guard_name: str = "",
   64|         source_location: str = "",
   65|         from_state: str = "",
   66|         candidate_to_state: str = "",
   67|         result: bool = False,
   68|         operator: str = "",
   69|         operands: Optional[list] = None,
   70|         thresholds: Optional[list] = None,
   71|         short_circuit_status: str = "NONE",
   72|         failure_reason: Optional[str] = None,
   73|         **_: Any,
   74|     ) -> None:
   75|         if not self.enabled:
   76|             return
   77|         try:
   78|             self.evaluations += 1
   79|             key_reason = "PASS" if result else (failure_reason or "UNKNOWN_FAIL")
   80|             self.counts[(guard_id, key_reason)] += 1
   81|             self.edge_counts[(from_state, candidate_to_state, key_reason)] += 1
   82|         except Exception as exc:  # never alter engine path
   83|             self.warnings.append(f"record_guard_failed:{exc}")

### runtime.crt_fail_reason_counters:CRTFailReasonCounters.as_dict  (src/runtime/crt_fail_reason_counters.py:85-103)
   85|     def as_dict(self) -> dict:
   86|         by_guard: dict[str, dict[str, int]] = {}
   87|         for (gid, reason), n in sorted(self.counts.items()):
   88|             by_guard.setdefault(gid, {})[reason] = n
   89|         by_edge: dict[str, dict[str, int]] = {}
   90|         for (fr, to, reason), n in sorted(self.edge_counts.items()):
   91|             ek = f"{fr}->{to}"
   92|             by_edge.setdefault(ek, {})[reason] = n
   93|         return {
   94|             "enabled": self.enabled,
   95|             "evaluations": self.evaluations,
   96|             "by_guard_id": by_guard,
   97|             "by_edge": by_edge,
   98|             "raw_counts": [
   99|                 {"guard_id": g, "reason": r, "count": n}
  100|                 for (g, r), n in sorted(self.counts.items(), key=lambda x: (-x[1], x[0]))
  101|             ],
  102|             "warnings": list(self.warnings),
  103|         }
TRIVIAL (omitted, <= 4 lines): CRTFailReasonCounters.reset_bar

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


============================== PACKET A-0282 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0282 (tier A) - root runtime.exit_model_band:compute_exit_model_band
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_exit_model_band -> _run_one -> _read_rr -> _band_from_models
- Called from: scripts.analysis.exit_model_band:main
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### runtime.exit_model_band:compute_exit_model_band  (src/runtime/exit_model_band.py:111-120)
  111| def compute_exit_model_band(
  112|     csv_path: str,
  113|     instrument: str,
  114|     *,
  115|     tmp_dir: str = "results/exit_model_band_tmp",
  116| ) -> dict:
  117|     """Run the backtest under both exit models and return the oracle-verified band."""
  118|     co = _run_one(csv_path, instrument, _MODELS["close_only"], tmp_dir)
  119|     ib = _run_one(csv_path, instrument, _MODELS["intrabar_touch"], tmp_dir)
  120|     return _band_from_models(co, ib, instrument)

### runtime.exit_model_band:_run_one  (src/runtime/exit_model_band.py:49-86)
   49| def _run_one(csv_path: str, instrument: str, env_val: str, tmp_dir: str) -> dict:
   50|     """Run one backtest under a forced exit model (via TRUST_INTRABAR_TOUCH) and
   51|     return oracle-recomputed metrics. Restores the prior env afterwards."""
   52|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
   53| 
   54|     prev = os.environ.get("TRUST_INTRABAR_TOUCH")
   55|     os.environ["TRUST_INTRABAR_TOUCH"] = env_val
   56|     try:
   57|         bt_cfg = BacktestConfig.from_prod_config(instrument=instrument, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   58|         loader = CandleLoader(csv_path, instrument)
   59|         n = loader.count()
   60|         runner = BacktestRunner(bt_cfg, csv_path=csv_path)
   61|         m = runner.run(loader.stream(), n, output_dir=tmp_dir)
   62|     finally:
   63|         if prev is None:
   64|             os.environ.pop("TRUST_INTRABAR_TOUCH", None)
   65|         else:
   66|             os.environ["TRUST_INTRABAR_TOUCH"] = prev
   67| 
   68|     pattern = str(Path(tmp_dir) / "**" / f"{instrument}_trades.csv")
   69|     matches = sorted(glob.glob(pattern, recursive=True),
   70|                      key=lambda p: Path(p).stat().st_mtime)
   71|     rr = _read_rr(matches[-1]) if matches else []
   72|     cap = m.capital_curve or {}
   73|     res = mo.recompute(
   74|         rr,
   75|         initial_capital=cap.get("initial_capital"),
   76|         final_capital=cap.get("final_capital"),
   77|         total_candles=m.total_candles,
   78|     )
   79|     return {
   80|         "pf": res.profit_factor,
   81|         "expectancy": res.expectancy_mean,
   82|         "win_rate": res.win_rate,
   83|         "trade_count": res.trades,
   84|         "max_drawdown": m.max_drawdown_pct,   # compounded DD from the run's equity curve
   85|         "total_return": res.total_return_pct,
   86|     }

### runtime.exit_model_band:_read_rr  (src/runtime/exit_model_band.py:35-46)
   35| def _read_rr(trades_csv: str) -> list[float]:
   36|     """Extract the per-trade net R-multiple ledger from a BacktestRunner trades CSV."""
   37|     rr: list[float] = []
   38|     with open(trades_csv, newline="", encoding="utf-8") as f:
   39|         for row in csv.DictReader(f):
   40|             raw = row.get("pnl_rr_net") or row.get("pnl_rr_raw") or ""
   41|             if str(raw).strip():
   42|                 try:
   43|                     rr.append(float(raw))
   44|                 except ValueError:
   45|                     pass
   46|     return rr

### runtime.exit_model_band:_band_from_models  (src/runtime/exit_model_band.py:89-108)
   89| def _band_from_models(co: dict, ib: dict, instrument: str) -> dict:
   90|     """Pure: assemble the flat dual-bound band from two per-model metric dicts.
   91|     Guards inflation_ratio against divide-by-zero. (Unit-testable without a run.)"""
   92|     band = {
   93|         "instrument": instrument,
   94|         "exit_model_governing": "intrabar_touch",
   95|         "pf_close_only": co["pf"], "pf_intrabar": ib["pf"],
   96|         "expectancy_close_only": co["expectancy"], "expectancy_intrabar": ib["expectancy"],
   97|         "win_rate_close_only": co["win_rate"], "win_rate_intrabar": ib["win_rate"],
   98|         "trade_count_close_only": co["trade_count"], "trade_count_intrabar": ib["trade_count"],
   99|         "max_drawdown_close_only": co["max_drawdown"], "max_drawdown_intrabar": ib["max_drawdown"],
  100|         "total_return_close_only": co["total_return"], "total_return_intrabar": ib["total_return"],
  101|     }
  102|     pf_co, pf_ib = co["pf"], ib["pf"]
  103|     if pf_ib == 0:
  104|         band["inflation_ratio"] = None
  105|         band["note"] = "both PF zero" if pf_co == 0 else "intrabar PF zero"
  106|     else:
  107|         band["inflation_ratio"] = round(pf_co / pf_ib, 4)
  108|     return band
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- analytics.metrics_oracle:recompute  src/analytics/metrics_oracle.py:179  `def recompute(`  - Recompute every headline metric from the ledger. Capital (%) metrics are

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET A-0283 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0283 (tier A) - root runtime.layer_trace:LayerTraceConfig.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LayerTraceConfig.from_prod_config -> _require -> LayerTraceEmitter.path [i] -> LayerTraceEmitter.rows_written [i] -> LayerTraceEmitter.emit [i] -> LayerTraceEmitter.close [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.layer_trace:LayerTraceConfig.from_prod_config  (src/runtime/layer_trace.py:119-153)
  119|     def from_prod_config(cls, version: Optional[str] = None) -> Optional["LayerTraceConfig"]:
  120|         """Default ON (2026-09-16).
  121| 
  122|         - Absent `layer_trace` section → enabled with module DEFAULT_* (observation-only).
  123|         - Present + `enabled: false` → None (explicit opt-out).
  124|         - Present + `enabled: true` → every key required via `_require` (fail fast on incomplete).
  125|         """
  126|         from config_layer.production_config import get_prod_section
  127| 
  128|         try:
  129|             section = get_prod_section("layer_trace", version=version)
  130|         except (RuntimeError, KeyError):
  131|             return cls(
  132|                 enabled=True,
  133|                 schema_version=TRACE_SCHEMA_VERSION,
  134|                 output_dir=DEFAULT_OUTPUT_DIR,
  135|                 filename_suffix=DEFAULT_FILENAME_SUFFIX,
  136|                 flush_every=DEFAULT_FLUSH_EVERY,
  137|             )
  138|         if not bool(_require(section, "enabled")):
  139|             return None
  140|         declared = str(_require(section, "schema_version"))
  141|         if declared != TRACE_SCHEMA_VERSION:
  142|             raise ValueError(
  143|                 f"layer_trace.schema_version={declared!r} does not match this module's "
  144|                 f"TRACE_SCHEMA_VERSION={TRACE_SCHEMA_VERSION!r}. A schema change is a governed "
  145|                 "edit, not a config typo."
  146|             )
  147|         return cls(
  148|             enabled=True,
  149|             schema_version=declared,
  150|             output_dir=str(_require(section, "output_dir")),
  151|             filename_suffix=str(_require(section, "filename_suffix")),
  152|             flush_every=int(_require(section, "flush_every")),
  153|         )

### runtime.layer_trace:_require  (src/runtime/layer_trace.py:98-105)
   98| def _require(section: dict, key: str) -> Any:
   99|     """Strict config accessor — CLAUDE.md §6.5 forbids silent defaults for new behavioural keys."""
  100|     if key not in section:
  101|         raise KeyError(
  102|             f"layer_trace.{key} is required (no silent default). "
  103|             "Add it to the production config layer_trace section."
  104|         )
  105|     return section[key]

### runtime.layer_trace:LayerTraceEmitter.emit  (src/runtime/layer_trace.py:233-274)
  233|     def emit(
  234|         self,
  235|         *,
  236|         trace_id: str,
  237|         bar_idx: int,
  238|         bar_ts,
  239|         layer: str,
  240|         module: str,
  241|         status: str,
  242|         input_hash: Optional[str] = None,
  243|         output_hash: Optional[str] = None,
  244|         artifact_path: Optional[str] = None,
  245|         note: Optional[str] = None,
  246|         trade_id: Optional[str] = None,   # Phase 3: named trade_id for L8 (runtime ledger) rows
  247|     ) -> None:
  248|         """Write one proof row. Called AFTER the named layer's own decision is already final —
  249|         this is a read-only observation of a result already produced elsewhere, never a
  250|         computation of it.
  251|         """
  252|         if not self.cfg.enabled:
  253|             return
  254|         if layer not in LAYERS:
  255|             raise ValueError(f"layer_trace.emit: unknown layer {layer!r} (expected one of {sorted(LAYERS)})")
  256|         if status not in STATUSES:
  257|             raise ValueError(f"layer_trace.emit: unknown status {status!r} (expected one of {sorted(STATUSES)})")
  258| 
  259|         rec = OrderedDict(self._identity)
  260|         rec["trace_id"] = trace_id
  261|         rec["span_id"] = f"{trace_id}:{layer}"
  262|         rec["bar_idx"] = int(bar_idx)
  263|         rec["bar_ts"] = bar_ts.isoformat() if bar_ts is not None else None
  264|         rec["trade_id"] = trade_id
  265|         rec["emitted_by"] = EMITTED_BY
  266|         rec["plane"] = LAYER_PLANE[layer]
  267|         rec["layer"] = layer
  268|         rec["module"] = module
  269|         rec["status"] = status
  270|         rec["input_hash"] = input_hash
  271|         rec["output_hash"] = output_hash
  272|         rec["artifact_path"] = artifact_path
  273|         rec["note"] = note
  274|         self._write(rec)

### runtime.layer_trace:LayerTraceEmitter.close  (src/runtime/layer_trace.py:314-322)
  314|     def close(self) -> dict:
  315|         """Flush and return a small run manifest."""
  316|         self.flush()
  317|         return {
  318|             "path": str(self._path),
  319|             "rows": self._rows,
  320|             "schema_version": self.cfg.schema_version,
  321|             "identity": dict(self._identity),
  322|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.layer_trace:LayerTraceEmitter._write  src/runtime/layer_trace.py:299  `def _write(self, rec: "OrderedDict[str, Any]") -> None:`
- runtime.layer_trace:LayerTraceEmitter.flush  src/runtime/layer_trace.py:305  `def flush(self) -> None:`
TRIVIAL (omitted, <= 4 lines): LayerTraceEmitter.path, LayerTraceEmitter.rows_written

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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


============================== PACKET A-0284 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0284 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _require_cfg -> FeatureStore.__init__ [i] -> _build_ohlcv_and_auxiliary [i] -> total_wick -> body_to_total_wick_ratio -> _get_regime_classifier [i] -> RegimeClassifier.__init__ -> ConfigRouter.__init__
- Called from: runtime.live_engine_hook:HookedLiveEngine.process, runtime.live_engine_hook:_live_sl_anchor_stop, runtime.live_engine_hook:_load_engine_config, runtime.live_engine_hook:_precision, scripts.analysis.mature_semantic_audit:_verify_primitive_geometry
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:_require_cfg  (src/runtime/live_engine_hook.py:168-183)
  168| def _require_cfg(cfg: dict, key: str, section: str) -> object:
  169|     """Strict CONFIG accessor — raises if the key is absent (T-22, CLAUDE.md Section 6.5).
  170| 
  171|     Section 6.5 hard rule: *"A missing key/section is an error (raise) — never
  172|     `get_prod_section(...).get(key, literal)`."* Mirrors the ten sibling `_require`-style
  173|     accessors already in this repo (`core/engine_runner._cfg_require`,
  174|     `config_layer/config_validator._validator_require`, `features/feature_pipeline._require_fp_cfg`,
  175|     the three `inout` fetchers, ...). A soft default here is worse than a missing key: it lets a
  176|     silently-undeclared literal govern live behaviour while looking configured.
  177|     """
  178|     if not isinstance(cfg, dict) or key not in cfg:
  179|         raise KeyError(
  180|             f"Required config key '{key}' missing from section '{section}'. "
  181|             "Add it to the active production config (no silent config defaults)."
  182|         )
  183|     return cfg[key]

### core.feature_store:FeatureStore.__init__  (src/core/feature_store.py:55-78)
   55|     def __init__(self, max_history: int = 1000):
   56|         self.max_history = max_history
   57|         self._history: Deque[FeatureFrame] = deque(maxlen=max_history)
   58|         # T-7 (2026-07-19): this ring feeds causal_structure_at_bar's double_sweep window, so it
   59|         # must never be SHORTER than that window or live would silently truncate a lookback the
   60|         # batch path honors — the same split-brain T-7 closed one level up. Floor of 10 keeps
   61|         # today's behavior byte-identical (config value is 5).
   62|         # Function-local import: same deferred-edge convention as the causal_structure_at_bar
   63|         # call site below (avoids a module-level core -> features -> config_layer chain).
   64|         from features.feature_pipeline import resolve_double_sweep_window
   65|         _ds_window = resolve_double_sweep_window()
   66|         self._liquidity_sweep_history: Deque[int] = deque(maxlen=max(10, _ds_window))
   67|         # OHLCV(+atr) ring for causal structure (FC1-A live contract)
   68|         self._ohlcv_hist: Deque[Dict[str, float]] = deque(maxlen=max_history)
   69|         # MKT-E01 sweep identity (feature_pipeline.sweep_semantics). In "e01_lifecycle" mode a
   70|         # level's consumption state cannot be rebuilt from the truncated OHLCV ring, so the store
   71|         # CARRIES the lifecycle across bars (features.level_lifecycle.LevelBook) and derives
   72|         # liquidity_sweep / sweep_detected / double_sweep / candles_since_sweep from it (FM-090..093).
   73|         from features.feature_pipeline import SWEEP_E01_LIFECYCLE, resolve_sweep_semantics, resolve_swing_window
   74|         self._sweep_semantics = resolve_sweep_semantics()
   75|         self._e01 = None
   76|         if self._sweep_semantics == SWEEP_E01_LIFECYCLE:
   77|             from features.level_lifecycle import LiveSweepState
   78|             self._e01 = LiveSweepState(k=resolve_swing_window(), window=_ds_window)

### runtime.live_engine_hook:_build_ohlcv_and_auxiliary  (src/runtime/live_engine_hook.py:597-744)
  597| def _build_ohlcv_and_auxiliary(trade_data: dict) -> tuple[dict, dict]:
  598|     """
  599|     Split trade_data into (ohlcv, auxiliary) for FeatureStore.process().
  600| 
  601|     ohlcv     — 5 core OHLCV fields required by FeatureStore._ensure_required().
  602|     auxiliary — all remaining CANONICAL_FEATURES. T-11 (2026-07-19): every one is MANDATORY;
  603|                 a missing field raises rather than defaulting to 0.0/1.0/close. The sole
  604|                 exception is double_sweep, which is a placeholder overwritten by
  605|                 FeatureStore._compute_derived() with the history-correct value.
  606|                 _data_integrity is NOT included — FeatureStore adds it post-validation.
  607| 
  608|     Returns (ohlcv: dict, auxiliary: dict).
  609|     """
  610|     # Six OHLCV fields are mandatory — strict access, no cascade/default.
  611|     close  = _require_ohlcv_value(trade_data, "close")
  612|     open_  = _require_ohlcv_value(trade_data, "open")
  613|     high   = _require_ohlcv_value(trade_data, "high")
  614|     low    = _require_ohlcv_value(trade_data, "low")
  615|     volume = _require_ohlcv_value(trade_data, "volume")
  616| 
  617|     ohlcv = {"open": open_, "high": high, "low": low, "close": close, "volume": volume}
  618| 
  619|     # Derived candle anatomy (computed here; FeatureStore does not derive these).
  620|     # Phase-1 identity closure (2026-07-10, GD-001) bound the live math to
  621|     # FEAT-BODY_TO_TOTAL_WICK_RATIO explicitly and dual-emitted both keys — lint-clean, but it
  622|     # left the runtime KEY `body_ratio` carrying body/total_wick while the pipeline, the CRT
  623|     # `Candle` property and the `body_ratio >= 0.70` gate all mean body/range.
  624|     #
  625|     # T-16 (2026-07-23): the runtime key now carries the CANONICAL identity
  626|     # (FEAT-BODY_TO_RANGE_RATIO / FM-010), closing the last live-vs-batch formula divergence for
  627|     # a real feature. Both identities stay dual-emitted under their own explicit names, so
  628|     # nothing loses access to either. Behavior-changing on the live path by construction; per
  629|     # F-047 V1-V10 the body_ratio flip reaches only the fused SCORE (reject-REASON), not the
  630|     # execute/veto boundary. NOTE (F-048 RESOLVED 2026-07-24): the old "run() executes 0/70,002
  631|     # because the RR gate compares polarity∈[0.5,1] vs rr_threshold=1.5" reasoning is SUPERSEDED —
  632|     # that RR gate has been removed (DecisionEngine is semantic-only; economic RR = UltronRiskGate).
  633|     # run() can now reach execute when the semantic gates pass, so the structural-inertness claim
  634|     # for body_ratio must be re-derived, not assumed — this comment no longer asserts it.
  635|     from features import candle_math as _cm
  636|     body_size = _cm.body_size(open_, close)
  637|     # Live legacy wick_size = total_wick (not pipeline candle_range) — FOLLOW_UP identity
  638|     wick_size = max(0.0, _cm.total_wick(open_, high, low, close))
  639|     # v4.0: the CANONICAL slot is `candle_range` = high - low, bound to the registered FM-002
  640|     # identity. This is a DIFFERENT quantity from the live `wick_size` above (total_wick); the
  641|     # rename made that distinction visible rather than creating it (GD-001/GD-002, F-047).
  642|     candle_range = _cm.candle_range(high, low)
  643|     body_to_total_wick_ratio = _cm.body_to_total_wick_ratio(open_, high, low, close)
  644|     body_to_range_ratio = _cm.body_ratio(open_, high, low, close)
  645|     # The runtime schema key `body_ratio` carries the CANONICAL body/range identity (FM-010),
  646|     # matching the batch pipeline and crt_engine_v2's Candle.body_ratio property. The total_wick
  647|     # quantity remains available under its own unambiguous name below.
  648|     body_ratio = body_to_range_ratio
  649| 
  650|     # `disp_str` is an accepted ALIAS (naming variant), not a default — if neither spelling is
  651|     # present the strict accessor below still raises.
  652|     if "disp_strength" not in trade_data and "disp_str" in trade_data:
  653|         trade_data = {**trade_data, "disp_strength": trade_data["disp_str"]}
  654| 
  655|     _req = _require_feature_value  # every field below is mandatory (T-11, one uniform rule)
  656|     auxiliary = {
  657|         # EMA / trend
  658|         "atr":                  _req(trade_data, "atr"),
  659|         "ema_fast":             _req(trade_data, "ema_fast"),
  660|         "ema_slow":             _req(trade_data, "ema_slow"),
  661|         "ema_spread":           _req(trade_data, "ema_spread"),
  662|         "session":              _derive_session(trade_data),
  663|         "trend_bias":           _req(trade_data, "trend_bias"),
  664|         "trend_strength_z":       _req(trade_data, "trend_strength_z"),
  665|         "momentum_score":       _req(trade_data, "momentum_score"),
  666|         "volatility_ratio":     _req(trade_data, "volatility_ratio"),
  667|         # Volume
  668|         "volume_ratio":         _req(trade_data, "volume_ratio"),
  669|         # Structure / sweep
  670|         "sweep_detected":       _req(trade_data, "sweep_detected"),
  671|         # NOT a default: FeatureStore._compute_derived() overwrites this with the
  672|         # history-correct value, so the placeholder is never read as data.
  673|         "double_sweep":         0.0,
  674|         "liquidity_sweep":      _req(trade_data, "liquidity_sweep"),
  675|         "break_of_structure":   _req(trade_data, "break_of_structure"),
  676|         # Swing levels
  677|         "swing_high":           _req(trade_data, "swing_high"),
  678|         "swing_low":            _req(trade_data, "swing_low"),
  679|         "higher_high":          _req(trade_data, "higher_high"),
  680|         "lower_low":            _req(trade_data, "lower_low"),
  681|         # Candle anatomy — identity-bound (Phase-1), computed here from strict OHLCV
  682|         "body_size":            body_size,
  683|         # v4.0 rename: the canonical slot is `candle_range` (high - low). NOTE the live path's
  684|         # local `wick_size` variable is total_wick, NOT the range — the pre-existing GD-001/GD-002
  685|         # divergence (F-047), unchanged here and still tracked separately. The canonical key now
  686|         # carries the canonical quantity; the divergent live value keeps its own name.
  687|         "candle_range":         candle_range,
  688|         "body_ratio":           body_ratio,  # CANONICAL body/range (FM-010) since T-16
  689|         # `wick_size` / `body_to_total_wick_ratio` / `body_to_range_ratio` are NOT canonical
  690|         # (GD-001/GD-002, F-047) and are deliberately dual-emitted elsewhere. They are not passed
  691|         # here: FeatureStore validates an EXACT canonical set and rejects extras, and its output
  692|         # replaces engine_input with canonical-only anyway, so these never survived this boundary.
  693|         # Nothing loses access to either identity -- this is the store's contract, not a demotion.
  694|         # Regime / volatility
  695|         "volatility_regime":    _req(trade_data, "volatility_regime"),
  696|         # Indicators — MANDATORY. Previously "passed through if supplied, otherwise 0.0", which
  697|         # made a defaulted indicator indistinguishable from a real zero reading.
  698|         "rsi_14":               _req(trade_data, "rsi_14"),
  699|         "macd_line":            _req(trade_data, "macd_line"),
  700|         "macd_signal":          _req(trade_data, "macd_signal"),
  701|         # v4.0 MACD split. The feeder supplies the value v3.0 called `macd_hist`, which was the
  702|         # Z-SCORED one (compute_normalization overwrote it in place), so it maps to macd_hist_z.
  703|         # macd_hist_raw is derived here from the two MACD legs — the declared FM-049 formula.
  704|         "macd_hist_z":          _req(trade_data, "macd_hist"),
  705|         "macd_hist_raw":        float(_req(trade_data, "macd_line")) - float(_req(trade_data, "macd_signal")),
  706|         # Time
  707|         "hour_of_day":          _req(trade_data, "hour_of_day"),
  708|         # CRT trade-specific
  709|         "disp_strength":        _req(trade_data, "disp_strength"),
  710|         "retest_depth":         _req(trade_data, "retest_depth"),
  711|         "candles_since_sweep": int(_req(trade_data, "candles_since_sweep")),
  712|         # Schema v5.0 remainder (F-076, CH-htfcrt-parent-candle-smc-v1). This literal predated
  713|         # v5.0 while the docstring above already promised "all remaining CANONICAL_FEATURES",
  714|         # so FeatureStore rejected every live bar for 12 missing canonical keys. MANDATORY via
  715|         # _req for the same reason as the indicators: a defaulted distance must never be
  716|         # indistinguishable from a real zero one.
  717|         "volume_spike":              _req(trade_data, "volume_spike"),
  718|         "liquidity_distance":        _req(trade_data, "liquidity_distance"),
  719|         "liquidity_pressure_score":  _req(trade_data, "liquidity_pressure_score"),
  720|         "order_block_distance":      _req(trade_data, "order_block_distance"),
  721|         "fvg_distance":              _req(trade_data, "fvg_distance"),
  722|         "breaker_distance":          _req(trade_data, "breaker_distance"),
  723|         "mitigation_block_distance": _req(trade_data, "mitigation_block_distance"),
  724|         "pdh_distance":              _req(trade_data, "pdh_distance"),
  725|         "pdl_distance":              _req(trade_data, "pdl_distance"),
  726|         "eqh_distance":              _req(trade_data, "eqh_distance"),
  727|         "eql_distance":              _req(trade_data, "eql_distance"),
  728|         "change_of_character":       _req(trade_data, "change_of_character"),
  729|         # Schema v7.0 (CH-feature-semantic-fixes-v7): zone/cluster presence flags (FM-097..102).
  730|         # MANDATORY for the same F-085 reason: a missing flag must not default to "no zone".
  731|         "order_block_present":       _req(trade_data, "order_block_present"),
  732|         "fvg_present":               _req(trade_data, "fvg_present"),
  733|         "breaker_present":           _req(trade_data, "breaker_present"),
  734|         "mitigation_block_present":  _req(trade_data, "mitigation_block_present"),
  735|         "eqh_present":               _req(trade_data, "eqh_present"),
  736|         "eql_present":               _req(trade_data, "eql_present"),
  737|         # Schema v8.0 (CH-candle-pattern-observations-v8): candle-pattern observations
  738|         # (FM-103..119, features.candle_patterns.PATTERN_COLUMNS). MANDATORY, same F-085 reason.
  739|         **{_k: _req(trade_data, _k) for _k in _CANDLE_PATTERN_KEYS},
  740|         # Schema v9.0 tail (CH-card-identity-census-v9): morning_star, swing-sequence states,
  741|         # and the rejection block. MANDATORY. A missing key fails closed (F-085).
  742|         **{_k: _req(trade_data, _k) for _k in _CANONICAL_FEATURES[_SCHEMA_V8_FEATURE_DIM:]},
  743|     }
  744|     return ohlcv, auxiliary

### features.candle_math:body_to_total_wick_ratio  (src/features/candle_math.py:64-74)
   64| def body_to_total_wick_ratio(open_: float, high: float, low: float, close: float) -> float:
   65|     """
   66|     Distinct semantic: body_size / total_wick (unbounded above 1 when body > wicks).
   67| 
   68|     Identity: FEAT-BODY_TO_TOTAL_WICK_RATIO / FORMULA-BODY-TO-TOTAL-WICK.
   69|     Historically emitted under the bare name ``body_ratio`` by live_engine_hook
   70|     (GD-001 / Q-BODY-RATIO-NONCANON-LIVE). Not interchangeable with body_ratio.
   71|     Returns 0.0 when total_wick is non-positive.
   72|     """
   73|     tw = total_wick(open_, high, low, close)
   74|     return body_size(open_, close) / tw if tw > 1e-8 else 0.0

### runtime.live_engine_hook:_get_regime_classifier  (src/runtime/live_engine_hook.py:791-800)
  791| def _get_regime_classifier() -> "RegimeClassifier | None":
  792|     global _regime_classifier, _config_router
  793|     if _regime_classifier is None and _REGIME_AVAILABLE and RegimeClassifier is not None:
  794|         try:
  795|             _regime_classifier = RegimeClassifier()
  796|             _config_router = ConfigRouter() if ConfigRouter is not None else None
  797|             logger.info("LIVE_HOOK: RegimeClassifier initialised.")
  798|         except Exception as exc:
  799|             logger.warning("LIVE_HOOK: RegimeClassifier init failed (ignored): %s", exc)
  800|     return _regime_classifier

### regime.regime_classifier:RegimeClassifier.__init__  (src/regime/regime_classifier.py:48-59)
   48|     def __init__(
   49|         self,
   50|         atr_high_threshold: float = _DEFAULT_ATR_HIGH_THRESHOLD,
   51|         trend_threshold: float = _DEFAULT_TREND_THRESHOLD,
   52|         cooldown_candles: int = _DEFAULT_COOLDOWN_CANDLES,
   53|     ):
   54|         self.atr_high_threshold = atr_high_threshold
   55|         self.trend_threshold = trend_threshold
   56|         self.cooldown_candles = cooldown_candles
   57| 
   58|         self._last_regime: Optional[str] = None
   59|         self._candles_since_switch: int = 0

### regime.config_router:ConfigRouter.__init__  (src/regime/config_router.py:62-81)
   62|     def __init__(
   63|         self,
   64|         regime_map: Optional[dict] = None,
   65|         map_path: Optional[str] = None,
   66|     ):
   67|         """
   68|         Args:
   69|             regime_map: optional dict override (regime → profile name).
   70|                         If None, loads from map_path or uses hardcoded default.
   71|             map_path: path to regime_map.json. Falls back to _DEFAULT_MAP_PATH.
   72|         """
   73|         if regime_map is not None:
   74|             self._map = dict(regime_map)
   75|         else:
   76|             self._map = self._load_map(map_path or str(_DEFAULT_MAP_PATH))
   77| 
   78|         if "DEFAULT" not in self._map:
   79|             raise ConfigKeyMissingError(
   80|                 ["DEFAULT"], section="regime_map", consumer="ConfigRouter",
   81|             )
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:resolve_double_sweep_window  src/features/feature_pipeline.py:269  `def resolve_double_sweep_window(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the `double_sweep` lookback window (T-7, 2026-07-19).
- features.feature_pipeline:resolve_sweep_semantics  src/features/feature_pipeline.py:238  `def resolve_sweep_semantics(cfg: Optional[dict] = None) -> str:`  - THE single source of truth for the sweep identity (batch pipeline, live FeatureStore and
- features.feature_pipeline:resolve_swing_window  src/features/feature_pipeline.py:250  `def resolve_swing_window(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).
- runtime.live_engine_hook:_require_ohlcv_value  src/runtime/live_engine_hook.py:120  `def _require_ohlcv_value(data: dict, field: str, *, source: str = "Live trade_data") -> float:`  - Strict accessor for a mandatory OHLCV field — no default, no substitution.
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- runtime.live_engine_hook:_derive_session  src/runtime/live_engine_hook.py:331  `def _derive_session(trade_data: dict) -> str:`  - Resolve the session label. RAISES if the feeder supplies none (T-11).
- features.candle_math:upper_wick  src/features/candle_math.py:35  `def upper_wick(open_: float, high: float, close: float) -> float:`  - Upper rejection wick: high - max(open, close).
- features.candle_math:lower_wick  src/features/candle_math.py:40  `def lower_wick(open_: float, low: float, close: float) -> float:`  - Lower rejection wick: min(open, close) - low.
- regime.config_router:ConfigRouter._load_map  src/regime/config_router.py:136  `def _load_map(self, map_path: str) -> dict:`  - Load regime map from JSON file; falls back to hardcoded default.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
TRIVIAL (omitted, <= 4 lines): total_wick

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
features.level_lifecycle.LiveSweepState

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


============================== PACKET A-0285 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0285 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  [core.ultron_risk_gate] (authority: CLAUDE.md 1, F-048, F-082, F-111)
  - Final position approval; returns a structured APPROVE/REJECT.
  - Owns cost-taxed min_rr_ratio, evaluated after the planner's SL/TP (economic RR).
  - Percent-unit convention: `_pct` here is a PERCENT (backtest/portfolio_validation use a fraction) - mixing the two is a defect (F-111).
  - Spread/slippage tax keys are optional and only act when > 0 (F-082).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _precision -> UltronRiskGate.__init__ [i] -> UltronRiskGateWrapper.__init__ [i] -> _get_kill_switch [i] -> HookedLiveEngine._emit_live_io [i] -> HookedLiveEngine._may_submit -> _decision_is_approve -> _get_telegram
- Called from: agent.modes.copilot_mode:_risk_check, runtime.live_engine_hook:HookedLiveEngine.process, runtime.live_engine_hook:register_trade_outcome, runtime.live_rail_orchestrator:LiveRailOrchestrator.from_config, scripts.research.live_path_replay:_replay
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:_precision  (src/runtime/live_engine_hook.py:255-265)
  255| def _precision(symbol: str, exec_cfg: dict) -> int:
  256|     """Return decimal precision for rounding prices for a given symbol.
  257| 
  258|     `precision_overrides` is a REQUIRED per-symbol MAP (EPIC-84); a symbol absent from it means
  259|     "no override for this symbol", so `.get(symbol, <declared precision_default>)` is correct.
  260|     """
  261|     return int(
  262|         _require_cfg(exec_cfg, "precision_overrides", "execution_planner").get(
  263|             symbol, _require_cfg(exec_cfg, "precision_default", "execution_planner")
  264|         )
  265|     )

### core.ultron_risk_gate:UltronRiskGate.__init__  (src/core/ultron_risk_gate.py:128-170)
  128|     def __init__(
  129|         self,
  130|         config: dict[str, Any],
  131|         *,
  132|         instrument_specs: dict[str, Any] | None = None,
  133|         usd_inr_rate: float | None = None,
  134|     ) -> None:
  135|         """
  136|         Parameters
  137|         ----------
  138|         config : dict
  139|             The ``ultron_risk_gate`` config section. Every key in ``_REQUIRED_KEYS``
  140|             must be present; a missing key raises ``ConfigKeyMissingError`` naming it.
  141|         instrument_specs : dict | None
  142|             The TOP-LEVEL ``instrument_specs`` section (broker contract facts:
  143|             contract_size / lot_step / lot_min / lot_max). Required to size anything:
  144|             absent/unresolved -> each trade REJECTS with
  145|             ``config_key_missing:instrument_specs...`` (never a literal size).
  146|         usd_inr_rate : float | None
  147|             The declared ``capital_management.usd_to_inr_rate``. REQUIRED here rather
  148|             than re-declared in this section. Absent -> per-trade REJECT.
  149| 
  150|         Construction deliberately does NOT require the two sizing inputs: callers that
  151|         only exercise non-sizing checks (RR floor, TTL, kill switch, exposure) keep
  152|         working unchanged, and the sizing step fails closed on its own.
  153|         """
  154|         require_all(
  155|             config, self._REQUIRED_KEYS,
  156|             section_name="ultron_risk_gate", consumer="UltronRiskGate",
  157|         )
  158|         self.config: dict[str, Any] = dict(config)
  159|         # D11 sizing context (top-level instrument_specs + capital_management rate).
  160|         # Kept as a plain dict / float; validated per trade so a config regression
  161|         # REJECTS the trade instead of taking down the engine (STORY-84.2 shape).
  162|         self._instrument_specs: dict[str, Any] = (
  163|             dict(instrument_specs) if isinstance(instrument_specs, dict) else {}
  164|         )
  165|         self._usd_inr_rate: float | None = (
  166|             None if usd_inr_rate is None else float(usd_inr_rate)
  167|         )
  168|         # FRAG-1 fix: load persisted kill-switch state from disk so the gate
  169|         # cannot be bypassed across instantiations by resetting daily_loss_pct.
  170|         self._kill_switch_tripped: bool = self._load_ks_state()

### core.ultron_risk_gate_wrapper:UltronRiskGateWrapper.__init__  (src/core/ultron_risk_gate_wrapper.py:66-86)
   66|     def __init__(
   67|         self,
   68|         gate: Any,
   69|         regime_factors: dict[str, float] | None,
   70|         debug_mode: bool = False,
   71|     ) -> None:
   72|         if regime_factors is None:
   73|             raise ConfigKeyMissingError(
   74|                 ["regime_factors"], section="ultron_risk_gate",
   75|                 consumer="UltronRiskGateWrapper",
   76|             )
   77|         if not isinstance(regime_factors, dict):
   78|             raise TypeError(
   79|                 "ultron_risk_gate.regime_factors must be a mapping, got "
   80|                 f"{type(regime_factors).__name__}"
   81|             )
   82|         self._gate           = gate
   83|         self._factors        = dict(regime_factors)
   84|         self.debug_mode      = debug_mode
   85|         # One-time warning flag: alert if regime defaults are used without explicit setting
   86|         self._warned_default = False

### runtime.live_engine_hook:_get_kill_switch  (src/runtime/live_engine_hook.py:803-811)
  803| def _get_kill_switch() -> "KillSwitch | None":
  804|     global _kill_switch
  805|     if _kill_switch is None and _KS_AVAILABLE and KillSwitch is not None:
  806|         try:
  807|             _kill_switch = KillSwitch.from_prod_config()
  808|             logger.info("LIVE_HOOK: KillSwitch initialised.")
  809|         except Exception as exc:
  810|             logger.warning("LIVE_HOOK: KillSwitch init failed (ignored): %s", exc)
  811|     return _kill_switch

### runtime.live_engine_hook:HookedLiveEngine._emit_live_io  (src/runtime/live_engine_hook.py:886-959)
  886|     def _emit_live_io(
  887|         self,
  888|         *,
  889|         ultron_result: dict,
  890|         ks_blocked: bool,
  891|         trade_plan: dict,
  892|         pair: str,
  893|         timeframe: str,
  894|         close: float,
  895|         confidence: float,
  896|         orch_result,
  897|     ) -> int | None:
  898|         """Telegram-as-order + MT5 send. Skipped when XOR is off.
  899| 
  900|         Side is still ``trade_intent`` here (historical). OrderManager (PR-3)
  901|         maps ``direction`` 1/-1 → BUY/SELL; this path is only for
  902|         ``hook_submit_orders=True`` isolation tests until that PR lands.
  903|         """
  904|         if not self._may_submit(ultron_result, ks_blocked):
  905|             return None
  906|         _tg = _get_telegram()
  907|         if _tg is not None:
  908|             try:
  909|                 _sl_inr = float(trade_plan.get("sl_inr", 0.0))
  910|                 _tp_inr = float(trade_plan.get("tp_inr", 0.0))
  911|                 _rr = float(trade_plan.get("rr_ratio", 0.0))
  912|                 _sig = str(trade_plan.get("trade_intent", "BUY"))
  913|                 _conf = float(confidence)
  914|                 _scores = (
  915|                     orch_result.to_dict().get("strategy_scores", {})
  916|                     if orch_result is not None else {}
  917|                 )
  918|                 _tg.send_signal_alert(
  919|                     pair=pair, timeframe=timeframe, signal=_sig,
  920|                     confidence=_conf, entry_price=close,
  921|                     sl_inr=_sl_inr, tp_inr=_tp_inr, rr_ratio=_rr,
  922|                     strategy_scores=_scores,
  923|                 )
  924|             except Exception as exc:
  925|                 logger.warning("LIVE_HOOK: Telegram signal alert failed (ignored): %s", exc)
  926|         ticket = None
  927|         _mt5_bridge = _get_mt5()
  928|         if _mt5_bridge is not None:
  929|             try:
  930|                 # D11 (2026-09-30): no default lot. final_position_size is now set by
  931|                 # UltronRiskGate on every approve decision (the only way this method's
  932|                 # caller reaches here, per _may_submit); a missing value means the
  933|                 # approve/size contract broke somewhere upstream, and the correct
  934|                 # response is to refuse to guess a size, not silently send 0.01 lots.
  935|                 _lot_raw = ultron_result.get("final_position_size")
  936|                 if _lot_raw is None:
  937|                     logger.error(
  938|                         "LIVE_HOOK: MT5 order skipped -- approve decision carried no "
  939|                         "final_position_size (execution_id=%s). Refusing to substitute "
  940|                         "a default lot size.", trade_plan.get("execution_id"),
  941|                     )
  942|                     return None
  943|                 _lot = float(_lot_raw)
  944|                 _act = str(trade_plan.get("trade_intent", "BUY"))
  945|                 _sl_p = float(trade_plan.get("stop_loss", trade_plan.get("sl_price", 0.0)))
  946|                 _tp_p = float(trade_plan.get("take_profit_1", trade_plan.get("tp_price", 0.0)))
  947|                 ticket = _mt5_bridge.send_order(
  948|                     symbol=pair, action=_act,
  949|                     lot_size=_lot, sl_price=_sl_p, tp_price=_tp_p,
  950|                     comment=f"tradelatest_{pair}_{timeframe}",
  951|                 )
  952|                 if ticket is not None:
  953|                     logger.info(
  954|                         "LIVE_HOOK: MT5 order placed — ticket=%s pair=%s action=%s lot=%.2f",
  955|                         ticket, pair, _act, _lot,
  956|                     )
  957|             except Exception as exc:
  958|                 logger.warning("LIVE_HOOK: MT5Bridge send_order failed (ignored): %s", exc)
  959|         return ticket

### runtime.live_engine_hook:HookedLiveEngine._may_submit  (src/runtime/live_engine_hook.py:879-884)
  879|     def _may_submit(self, ultron_result: dict, ks_blocked: bool) -> bool:
  880|         return (
  881|             self._hook_submit_orders
  882|             and _decision_is_approve(ultron_result)
  883|             and not ks_blocked
  884|         )

### runtime.live_engine_hook:_get_telegram  (src/runtime/live_engine_hook.py:814-821)
  814| def _get_telegram() -> "TelegramBridge | None":
  815|     global _telegram
  816|     if _telegram is None and _TELEGRAM_AVAILABLE and TelegramBridge is not None:
  817|         try:
  818|             _telegram = TelegramBridge.from_prod_config()
  819|         except Exception as exc:
  820|             logger.warning("LIVE_HOOK: TelegramBridge init failed (ignored): %s", exc)
  821|     return _telegram
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_engine_hook:_require_cfg  src/runtime/live_engine_hook.py:168  `def _require_cfg(cfg: dict, key: str, section: str) -> object:`  - Strict CONFIG accessor — raises if the key is absent (T-22, CLAUDE.md Section 6.5).
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- core.ultron_risk_gate:UltronRiskGate._load_ks_state  src/core/ultron_risk_gate.py:174  `def _load_ks_state(self) -> bool:`  - Read persisted kill-switch flag from disk.  Fail-open: returns False.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- runtime.live_engine_hook:_get_mt5  src/runtime/live_engine_hook.py:824  `def _get_mt5() -> "MT5Bridge | None":`
- live.telegram_bridge:TelegramBridge.send_signal_alert  src/live/telegram_bridge.py:152  `def send_signal_alert(`  - Format and send a new BUY/SELL signal alert.
- live.mt5_bridge:MT5Bridge.send_order  src/live/mt5_bridge.py:169  `def send_order(`  - Place a market order.
TRIVIAL (omitted, <= 4 lines): _decision_is_approve

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33]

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


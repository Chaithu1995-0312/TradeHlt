
============================== PACKET A-0173 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0173 (tier A) - root features.feature_schema:_FeatureIdentity.__init__
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _FeatureIdentity.__init__ -> validate_features [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### features.feature_schema:validate_features  (src/features/feature_schema.py:581-588)
  581| def validate_features(features: dict) -> None:
  582|     """
  583|     Validate that a feature dict exactly matches CANONICAL_FEATURES.
  584|     Raises ValueError with structured dict payload on any mismatch.
  585|     Delegates to schema_validator.validate_features with CANONICAL_FEATURES.
  586|     """
  587|     from features.schema_validator import validate_features as _sv
  588|     _sv(features, CANONICAL_FEATURES)
STUBS (callees outside this flow - signature + first docstring line only)
- features.schema_validator:validate_features  src/features/schema_validator.py:21  `def validate_features(features: dict, schema: tuple) -> None:`  - Strict key-set validator — fail fast on ANY mismatch.
TRIVIAL (omitted, <= 4 lines): _FeatureIdentity.__init__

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


============================== PACKET A-0174 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0174 (tier A) - root features.feature_schema:encode_session_ordinal
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): encode_session_ordinal -> encode_session_ordinal
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### features.feature_schema:encode_session_ordinal  (src/features/feature_schema.py:534-546)
  534| def encode_session_ordinal(session) -> int:
  535|     """
  536|     Encode a session name (or an already-encoded ordinal) to its canonical ordinal.
  537| 
  538|     Delegates to `session_classifier.encode_session_ordinal`; kept here as a stable re-export
  539|     because several modules import it from this path. Case-insensitive; accepts the legacy
  540|     spellings ("new_york", "asian", "off_session"). Returns -1 for unknown/None — the v3.0
  541|     sentinel contract is preserved.
  542| 
  543|     Domain is now {0..4} (ASIA, LONDON, NEWYORK, OVERLAP, CLOSED), not {0..2}: a caller that
  544|     branches exhaustively on the old three values will silently miss OVERLAP/CLOSED bars.
  545|     """
  546|     return _encode_session_ordinal(session)

### features.session_classifier:encode_session_ordinal  (src/features/session_classifier.py:109-121)
  109| def encode_session_ordinal(session) -> int:
  110|     """Encode a session name (or an already-encoded ordinal) to its canonical ordinal.
  111| 
  112|     Returns -1 for unknown/None, preserving the v3.0 `feature_schema.encode_session_ordinal`
  113|     sentinel so existing callers keep their error handling.
  114|     """
  115|     if isinstance(session, bool):
  116|         return -1
  117|     if isinstance(session, (int, float)) and not isinstance(session, bool):
  118|         iv = int(session)
  119|         return iv if iv in SESSION_ORDINAL_TO_NAME else -1
  120|     name = canonical_session_name(session)
  121|     return SESSION_NAME_TO_ORDINAL[name] if name else -1
STUBS (callees outside this flow - signature + first docstring line only)
- features.session_classifier:canonical_session_name  src/features/session_classifier.py:100  `def canonical_session_name(raw) -> Optional[str]:`  - Normalize any spelling to a canonical name, or None if unrecognised.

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


============================== PACKET A-0175 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0175 (tier A) - root features.feature_states:FeatureStateEncoder.stateful_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureStateEncoder.stateful_features -> FeatureStateEncoder.vector_bound_features [i] -> FeatureStateEncoder.continuous_features [i] -> FeatureStateEncoder.spec [i] -> FeatureStateEncoder.classify [i] -> FeatureStateEncoder.classify_value -> FeatureStateEncoder.classify_vector [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.feature_states:FeatureStateEncoder.classify  (src/features/feature_states.py:174-188)
  174|     def classify(self, features: Mapping[str, float]) -> dict[str, str]:
  175|         """Interpret every vector-bound stateful feature present in *features*.
  176| 
  177|         Every vector-bound stateful feature MUST be present — a missing key raises with the full
  178|         missing list. Non-vector stateful identities (rsi_state, displacement_flag, retest_flag)
  179|         are classified only via ``classify_value`` by callers that actually computed them; this
  180|         method never invents them from their inputs (that would be re-derivation).
  181|         """
  182|         missing = [sf.name for sf in self._vector_bound if sf.name not in features]
  183|         if missing:
  184|             raise KeyError(
  185|                 f"classify(): required stateful features absent from input: {missing} "
  186|                 "(no defaults — pass the full canonical mapping)"
  187|             )
  188|         return {sf.name: self.classify_value(sf.name, features[sf.name]) for sf in self._vector_bound}

### features.feature_states:FeatureStateEncoder.classify_value  (src/features/feature_states.py:158-172)
  158|     def classify_value(self, name: str, value: float) -> str:
  159|         """Map one feature's value to its declared state name.
  160| 
  161|         Out-of-domain values return an explicit ``X_``-prefixed marker (never coerced, never
  162|         dropped); an unknown feature NAME raises — that is a programming error, not data.
  163|         """
  164|         sf = self._stateful[name]  # KeyError = caller bug; no fallback
  165|         v = float(value)
  166|         if not math.isfinite(v):
  167|             return f"{X_PREFIX}NON_FINITE({value!r})"
  168|         r = round(v)
  169|         # Exact integer domain: 1.0 matches state 1; 0.5 matches nothing and must say so.
  170|         if abs(v - r) > 1e-6 or int(r) not in sf.value_to_state:
  171|             return f"{X_PREFIX}UNMAPPED({value!r})"
  172|         return sf.value_to_state[int(r)]

### features.feature_states:FeatureStateEncoder.classify_vector  (src/features/feature_states.py:190-200)
  190|     def classify_vector(self, vector: Sequence[float]) -> dict[str, str]:
  191|         """Interpret a full canonical vector (schema v5.0, 48 dims) into its state vector."""
  192|         if len(vector) != len(CANONICAL_FEATURES):
  193|             raise ValueError(
  194|                 f"classify_vector(): expected {len(CANONICAL_FEATURES)}-dim canonical vector, "
  195|                 f"got {len(vector)}"
  196|             )
  197|         return {
  198|             sf.name: self.classify_value(sf.name, vector[sf.vector_index])
  199|             for sf in self._vector_bound
  200|         }
TRIVIAL (omitted, <= 4 lines): FeatureStateEncoder.stateful_features, FeatureStateEncoder.vector_bound_features, FeatureStateEncoder.continuous_features, FeatureStateEncoder.spec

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


============================== PACKET A-0176 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0176 (tier A) - root features.fm_resolve:clear_fm_resolve_cache
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): clear_fm_resolve_cache -> assert_fm_in_contract [i] -> bind_phase3a_feature_builder_callables [i] -> bind_phase3b_scoring_callables [i] -> bind_phase3c_causal_structure_callables [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 

CODE (only these functions are under review; STUBS are context only)
### features.fm_resolve:assert_fm_in_contract  (src/features/fm_resolve.py:237-254)
  237| def assert_fm_in_contract(
  238|     bundle: Any,
  239|     state_id: str,
  240|     fm_id: str,
  241| ) -> None:
  242|     """
  243|     Assert that ``fm_id`` is declared in ``state_contracts[state_id].required_fm``.
  244| 
  245|     Used by tests / optional debug checks — not a hot-path auto-schedule.
  246|     ``bundle`` is a StateContractBundle (duck-typed via .get).
  247|     """
  248|     sc = bundle.get(state_id)
  249|     required = getattr(sc, "required_fm", ())
  250|     if fm_id not in required:
  251|         raise FMResolveError(
  252|             f"contract membership: {fm_id!r} not in "
  253|             f"state_contracts[{state_id!r}].required_fm={list(required)}"
  254|         )

### features.fm_resolve:bind_phase3a_feature_builder_callables  (src/features/fm_resolve.py:285-305)
  285| def bind_phase3a_feature_builder_callables() -> dict[str, Callable[..., float]]:
  286|     """
  287|     Phase-3a: geometry slice for ``crt_feature_builder`` (FM-001 / FM-002 / FM-010).
  288| 
  289|     Registry identities for primitives; FM-010 composition float-parity in tests.
  290|     Safe to call at module import of crt_feature_builder.
  291|     """
  292|     from features import candle_math as _cm
  293| 
  294|     assert_registry_identity("FM-001", _cm.body_size)
  295|     assert_registry_identity("FM-002", _cm.candle_range)
  296|     out: dict[str, Callable[..., float]] = {
  297|         "FM-001": resolve_fm_callable("FM-001"),
  298|         "FM-002": resolve_fm_callable("FM-002"),
  299|         "FM-010": resolve_fm_callable("FM-010"),
  300|     }
  301|     if set(out) != PHASE3A_FEATURE_BUILDER_FM_IDS:
  302|         raise FMResolveError(
  303|             f"phase3a bind key set {set(out)} != {PHASE3A_FEATURE_BUILDER_FM_IDS}"
  304|         )
  305|     return out

### features.fm_resolve:bind_phase3b_scoring_callables  (src/features/fm_resolve.py:308-325)
  308| def bind_phase3b_scoring_callables() -> dict[str, Callable[..., float]]:
  309|     """
  310|     Phase-3b: scoring_engine FM-029 (``disp_strength_atr_rescale``).
  311| 
  312|     Identity-equal to ``derived_math.disp_strength_atr_rescale`` (GD-004 as-wired math).
  313|     Safe to call at module import of scoring_engine.
  314|     """
  315|     from features import derived_math as _dm
  316| 
  317|     assert_registry_identity("FM-029", _dm.disp_strength_atr_rescale)
  318|     out: dict[str, Callable[..., float]] = {
  319|         "FM-029": resolve_fm_callable("FM-029"),
  320|     }
  321|     if set(out) != PHASE3B_SCORING_FM_IDS:
  322|         raise FMResolveError(
  323|             f"phase3b bind key set {set(out)} != {PHASE3B_SCORING_FM_IDS}"
  324|         )
  325|     return out

### features.fm_resolve:bind_phase3c_causal_structure_callables  (src/features/fm_resolve.py:328-348)
  328| def bind_phase3c_causal_structure_callables() -> dict[str, Callable[..., float]]:
  329|     """
  330|     Phase-3c: causal_structure FM-025 / FM-026 (liquidity distance + pressure).
  331| 
  332|     Identity-equal to ``derived_math.liquidity_distance`` /
  333|     ``derived_math.liquidity_pressure_score``. Safe to call at module import of
  334|     causal_structure (live FeatureStore online path).
  335|     """
  336|     from features import derived_math as _dm
  337| 
  338|     assert_registry_identity("FM-025", _dm.liquidity_distance)
  339|     assert_registry_identity("FM-026", _dm.liquidity_pressure_score)
  340|     out: dict[str, Callable[..., float]] = {
  341|         "FM-025": resolve_fm_callable("FM-025"),
  342|         "FM-026": resolve_fm_callable("FM-026"),
  343|     }
  344|     if set(out) != PHASE3C_CAUSAL_STRUCTURE_FM_IDS:
  345|         raise FMResolveError(
  346|             f"phase3c bind key set {set(out)} != {PHASE3C_CAUSAL_STRUCTURE_FM_IDS}"
  347|         )
  348|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.fm_resolve:assert_registry_identity  src/features/fm_resolve.py:218  `def assert_registry_identity(fm_id: str, expected: Callable[..., float]) -> None:`  - Fail-closed if a registry-kind FM does not resolve to the expected callable
- features.fm_resolve:resolve_fm_callable  src/features/fm_resolve.py:213  `def resolve_fm_callable(fm_id: str) -> Callable[..., float]:`  - Convenience: resolve and return only the callable.
TRIVIAL (omitted, <= 4 lines): clear_fm_resolve_cache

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


============================== PACKET A-0177 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0177 (tier A) - root features.fm_resolve:bind_phase2_crt_callables
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): bind_phase2_crt_callables -> assert_registry_identity -> resolve_fm -> _ontology_index -> compute_composition -> _primitive_arity -> resolve_fm_callable
- Called from: config_layer.state_contract_loader:_resolve_fm, features.fm_resolve:bind_phase3a_feature_builder_callables, features.fm_resolve:bind_phase3b_scoring_callables, features.fm_resolve:bind_phase3c_causal_structure_callables, scripts.analysis.feature_trace_report:_cross_check
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 

CODE (only these functions are under review; STUBS are context only)
### features.fm_resolve:bind_phase2_crt_callables  (src/features/fm_resolve.py:257-282)
  257| def bind_phase2_crt_callables() -> dict[str, Callable[..., float]]:
  258|     """
  259|     Resolve the Phase-2 CRT FM slice once; assert registry identity where applicable.
  260| 
  261|     Returns ``{fm_id: callable}``. Safe to call at module import of crt_engine_v2.
  262|     """
  263|     from features import candle_math as _cm
  264|     from features import derived_math as _dm
  265| 
  266|     # Registry identity proofs (STOP if FORMULA_REGISTRY drifts off canonical modules)
  267|     assert_registry_identity("FM-002", _cm.candle_range)
  268|     assert_registry_identity("FM-027", _dm.displacement_retrace)
  269|     assert_registry_identity("FM-096", _dm.displacement_retrace_signed)
  270|     assert_registry_identity("FM-028", _dm.displacement_atr_ratio)
  271|     assert_registry_identity("FM-070", _dm.candles_since_retest_state)
  272| 
  273|     # FM-010 composition: bind composition path; float parity checked in tests
  274|     out: dict[str, Callable[..., float]] = {
  275|         "FM-002": resolve_fm_callable("FM-002"),
  276|         "FM-010": resolve_fm_callable("FM-010"),
  277|         "FM-027": resolve_fm_callable("FM-027"),
  278|         "FM-028": resolve_fm_callable("FM-028"),
  279|         "FM-070": resolve_fm_callable("FM-070"),
  280|         "FM-096": resolve_fm_callable("FM-096"),
  281|     }
  282|     return out

### features.fm_resolve:assert_registry_identity  (src/features/fm_resolve.py:218-234)
  218| def assert_registry_identity(fm_id: str, expected: Callable[..., float]) -> None:
  219|     """
  220|     Fail-closed if a registry-kind FM does not resolve to the expected callable
  221|     by identity (``is``). Compositions are excluded (use float parity instead).
  222|     """
  223|     resolved = resolve_fm(fm_id)
  224|     if resolved.kind != "registry":
  225|         raise FMResolveError(
  226|             f"{fm_id}: assert_registry_identity only applies to registry-kind "
  227|             f"bindings (got kind={resolved.kind!r})"
  228|         )
  229|     if resolved.callable is not expected:
  230|         raise FMResolveError(
  231|             f"{fm_id}: resolved callable {resolved.callable!r} is not "
  232|             f"identity-equal to expected {expected!r} "
  233|             f"(impl_key={resolved.impl_key!r})"
  234|         )

### features.fm_resolve:resolve_fm  (src/features/fm_resolve.py:114-209)
  114| def resolve_fm(fm_id: str) -> ResolvedFM:
  115|     """
  116|     Resolve an FM id to a callable binding. Fail-closed.
  117| 
  118|     Does not execute the formula — only binds the implementation.
  119|     """
  120|     if not isinstance(fm_id, str) or not fm_id.startswith("FM-"):
  121|         raise FMResolveError(
  122|             f"Invalid FM id {fm_id!r}: expected FM-0NN form"
  123|         )
  124|     if any(ch in fm_id for ch in ("=", "*", "/", "(", ")", " ", "\t", "\n")):
  125|         raise FMResolveError(
  126|             f"Invalid FM id {fm_id!r}: looks like an expression"
  127|         )
  128| 
  129|     index = _ontology_index()
  130|     entry = index.get(fm_id)
  131|     if entry is None or fm_id.startswith("__"):
  132|         raise FMResolveError(
  133|             f"required_fm {fm_id!r}: FM ID not found in market ontology / FORMULA_REGISTRY"
  134|         )
  135| 
  136|     lifecycle = entry.get("lifecycle")
  137|     if lifecycle is not None and lifecycle not in _ACCEPTABLE_FM_LIFECYCLES:
  138|         raise FMResolveError(
  139|             f"required_fm {fm_id!r}: lifecycle={lifecycle!r} not in "
  140|             f"{sorted(_ACCEPTABLE_FM_LIFECYCLES)}"
  141|         )
  142| 
  143|     reg: Mapping[str, Any] = index["__FORMULA_REGISTRY__"]  # type: ignore[assignment]
  144|     prims: Mapping[str, Any] = index["__PRIMITIVE_SHORTNAME__"]  # type: ignore[assignment]
  145|     section = entry["section"]
  146|     name = entry["name"]
  147| 
  148|     if section in ("primitives", "derived_metrics"):
  149|         impl = entry.get("impl")
  150|         if not impl:
  151|             raise FMResolveError(
  152|                 f"required_fm {fm_id!r}: missing implementation binding (impl)"
  153|             )
  154|         if impl not in reg:
  155|             raise FMResolveError(
  156|                 f"required_fm {fm_id!r}: impl {impl!r} not in FORMULA_REGISTRY"
  157|             )
  158|         fn = reg[impl]
  159|         if not callable(fn):
  160|             raise FMResolveError(
  161|                 f"required_fm {fm_id!r}: impl {impl!r} is not callable"
  162|             )
  163|         return ResolvedFM(
  164|             fm_id=fm_id,
  165|             name=name,
  166|             section=section,
  167|             kind="registry",
  168|             callable=fn,
  169|             impl_key=impl,
  170|         )
  171| 
  172|     if section == "feature_compositions":
  173|         num = entry.get("numerator")
  174|         den = entry.get("denominator")
  175|         if not num or not den:
  176|             raise FMResolveError(
  177|                 f"required_fm {fm_id!r}: composition missing numerator/denominator"
  178|             )
  179|         if num not in prims or den not in prims:
  180|             raise FMResolveError(
  181|                 f"required_fm {fm_id!r}: composition primitives "
  182|                 f"numerator={num!r} denominator={den!r} unresolved"
  183|             )
  184|         if not callable(prims[num]) or not callable(prims[den]):
  185|             raise FMResolveError(
  186|                 f"required_fm {fm_id!r}: composition primitives not callable"
  187|             )
  188| 
  189|         from features.registry import compute_composition
  190| 
  191|         def _composition_fn(
  192|             open_: float, high: float, low: float, close: float
  193|         ) -> float:
  194|             return float(compute_composition(name, open_, high, low, close))
  195| 
  196|         _composition_fn.__name__ = f"composition_{name}"
  197|         _composition_fn.__qualname__ = f"fm_resolve.composition_{name}"
  198|         return ResolvedFM(
  199|             fm_id=fm_id,
  200|             name=name,
  201|             section=section,
  202|             kind="composition",
  203|             callable=_composition_fn,
  204|             impl_key=None,
  205|         )
  206| 
  207|     raise FMResolveError(
  208|         f"required_fm {fm_id!r}: unknown ontology section {section!r}"
  209|     )

### features.fm_resolve:_ontology_index  (src/features/fm_resolve.py:68-104)
   68| def _ontology_index() -> dict[str, dict[str, Any]]:
   69|     """Map FM-0NN → ontology entry metadata (no leading-underscore internal keys)."""
   70|     # facade rule: consumers import only the stable public surface (features.registry
   71|     # re-exports PRIMITIVE_SHORTNAME) — never internal subregistries directly
   72|     from features.registry import FORMULA_REGISTRY, PRIMITIVE_SHORTNAME, load_ontology
   73| 
   74|     ont = load_ontology()
   75|     index: dict[str, dict[str, Any]] = {}
   76|     for section in ("primitives", "feature_compositions", "derived_metrics"):
   77|         block = ont.get(section) or {}
   78|         if not isinstance(block, dict):
   79|             continue
   80|         for name, spec in block.items():
   81|             if not isinstance(spec, dict):
   82|                 continue
   83|             fid = spec.get("id")
   84|             if not fid:
   85|                 continue
   86|             if fid in index:
   87|                 raise FMResolveError(
   88|                     f"Ontology duplicate FM id {fid!r} "
   89|                     f"({index[fid]['name']} and {name})"
   90|                 )
   91|             index[fid] = {
   92|                 "id": fid,
   93|                 "name": name,
   94|                 "section": section,
   95|                 "impl": spec.get("impl"),
   96|                 "lifecycle": spec.get("lifecycle"),
   97|                 "numerator": spec.get("numerator"),
   98|                 "denominator": spec.get("denominator"),
   99|                 "spec": spec,
  100|             }
  101|     # Private attachments for resolvers (not FM ids)
  102|     index["__FORMULA_REGISTRY__"] = FORMULA_REGISTRY  # type: ignore[assignment]
  103|     index["__PRIMITIVE_SHORTNAME__"] = PRIMITIVE_SHORTNAME  # type: ignore[assignment]
  104|     return index

### features.registry.composition_registry:compute_composition  (src/features/registry/composition_registry.py:19-39)
   19| def compute_composition(name: str, open_: float, high: float, low: float, close: float,
   20|                         ontology: dict | None = None) -> float:
   21|     """
   22|     Compute a declared feature composition (e.g. body_ratio) from OHLC via the registry.
   23| 
   24|     numerator / denominator, bounded to the declared range when present. Denominator <= 0
   25|     returns 0.0 (matches the candle_math / pipeline guard). Raises KeyError for an unknown
   26|     composition or an unresolvable primitive reference.
   27|     """
   28|     ont = ontology or load_ontology()
   29|     comp = ont["feature_compositions"][name]
   30|     num_fn = PRIMITIVE_SHORTNAME[comp["numerator"]]
   31|     den_fn = PRIMITIVE_SHORTNAME[comp["denominator"]]
   32|     num = _primitive_arity(open_, high, low, close, num_fn)
   33|     den = _primitive_arity(open_, high, low, close, den_fn)
   34|     val = num / den if den > 0 else 0.0
   35|     bounds = comp.get("bounded")
   36|     if bounds:
   37|         lo, hi = bounds
   38|         val = max(lo, min(hi, val))
   39|     return val
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
TRIVIAL (omitted, <= 4 lines): _primitive_arity, resolve_fm_callable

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


============================== PACKET A-0178 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0178 (tier A) - root features.gaussian_schema_contract:assert_model_schema_compatible
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_model_schema_compatible -> resolve_trained_feature_schema -> resolve_trained_feature_name -> schema_alignment_report [i]
- Called from: training.trainer:load_gaussian_model

CODE (only these functions are under review; STUBS are context only)
### features.gaussian_schema_contract:assert_model_schema_compatible  (src/features/gaussian_schema_contract.py:104-119)
  104| def assert_model_schema_compatible(
  105|     saved_schema: Sequence[str],
  106|     *,
  107|     model_n_features: int,
  108| ) -> List[str]:
  109|     """Load-time gate: resolved schema must match model width.
  110| 
  111|     Returns the resolved live-name order for name-anchored extraction.
  112|     """
  113|     resolved = resolve_trained_feature_schema(saved_schema)
  114|     if len(resolved) != int(model_n_features):
  115|         raise GaussianSchemaError(
  116|             f"Gaussian resolved feature_schema length {len(resolved)} != "
  117|             f"model.n_features {model_n_features}."
  118|         )
  119|     return resolved

### features.gaussian_schema_contract:resolve_trained_feature_schema  (src/features/gaussian_schema_contract.py:69-101)
   69| def resolve_trained_feature_schema(saved_schema: Sequence[str]) -> List[str]:
   70|     """Resolve a full trained feature_schema list to live names (order preserved).
   71| 
   72|     Raises
   73|     ------
   74|     GaussianSchemaError
   75|         On empty schema, unresolvable names, or duplicate resolved names
   76|         (would collapse distinct trained dims).
   77|     """
   78|     if not saved_schema:
   79|         raise GaussianSchemaError(
   80|             "Gaussian model bundle has empty feature_schema — cannot name-align."
   81|         )
   82|     resolved: List[str] = []
   83|     missing: List[str] = []
   84|     for raw in saved_schema:
   85|         try:
   86|             resolved.append(resolve_trained_feature_name(str(raw)))
   87|         except GaussianSchemaError:
   88|             missing.append(str(raw))
   89|     if missing:
   90|         raise GaussianSchemaError(
   91|             f"Gaussian feature_schema has name(s) absent from live schema: {missing}. "
   92|             f"Known aliases: {dict(_READ_ALIASES)}. Remap or retrain."
   93|         )
   94|     # Collapse detection: two trained names must not map to the same live slot
   95|     # (would silently drop a dimension of the model).
   96|     if len(set(resolved)) != len(resolved):
   97|         raise GaussianSchemaError(
   98|             f"Gaussian feature_schema resolves to duplicate live names "
   99|             f"(trained dims would collapse): {resolved}"
  100|         )
  101|     return resolved

### features.gaussian_schema_contract:resolve_trained_feature_name  (src/features/gaussian_schema_contract.py:48-66)
   48| def resolve_trained_feature_name(name: str) -> str:
   49|     """Map one trained feature name to the live canonical name.
   50| 
   51|     Raises
   52|     ------
   53|     GaussianSchemaError
   54|         If the name is neither live nor a known v3 alias.
   55|     """
   56|     live = set(CANONICAL_FEATURE_ORDER)
   57|     if name in live:
   58|         return name
   59|     alias = _READ_ALIASES.get(name)
   60|     if alias is not None and alias in live:
   61|         return alias
   62|     raise GaussianSchemaError(
   63|         f"Gaussian feature '{name}' is absent from the live schema "
   64|         f"(CANONICAL_FEATURE_DIM={CANONICAL_FEATURE_DIM}) and has no "
   65|         f"SCHEMA_V3_ALIASES/SCHEMA_V5_ALIASES target. Remap or retrain."
   66|     )

### features.gaussian_schema_contract:schema_alignment_report  (src/features/gaussian_schema_contract.py:146-177)
  146| def schema_alignment_report(
  147|     saved_schema: Iterable[str],
  148| ) -> dict:
  149|     """Diagnostic report for validation harnesses (never throws on soft fields)."""
  150|     saved = list(saved_schema)
  151|     live = list(CANONICAL_FEATURE_ORDER)
  152|     resolved: List[str] = []
  153|     missing: List[str] = []
  154|     renames: dict = {}
  155|     for n in saved:
  156|         try:
  157|             r = resolve_trained_feature_name(n)
  158|             resolved.append(r)
  159|             if r != n:
  160|                 renames[n] = r
  161|         except GaussianSchemaError:
  162|             missing.append(n)
  163|     return {
  164|         "saved_dim": len(saved),
  165|         "live_dim": len(live),
  166|         "resolved_dim": len(resolved),
  167|         "missing": missing,
  168|         "renames": renames,
  169|         "resolved_order": resolved,
  170|         "alignable": missing == [] and len(set(resolved)) == len(resolved),
  171|         "is_full_live": resolved == live,
  172|         "is_strict_subset": (
  173|             missing == []
  174|             and len(resolved) < len(live)
  175|             and set(resolved) <= set(live)
  176|         ),
  177|     }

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


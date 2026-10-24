
============================== PACKET A-0024 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0024 (tier A) - root config_layer.crt_gaussian_scorer:CRTGaussianScorer.__init__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTGaussianScorer.__init__ -> _gs -> ScoringEngine.__init__
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-050: `retest_depth` had TWO mathematical definitions under one name — CRT emission renamed to FM-027/FM-028 [REMEDIATED CH-002]

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_gaussian_scorer:CRTGaussianScorer.__init__  (src/config_layer/crt_gaussian_scorer.py:69-75)
   69|     def __init__(self, decay_lambda: Optional[float] = None):
   70|         # None = "use the declared config value" (strict read), not a code literal.
   71|         self.decay_lambda = _gs("decay_lambda") if decay_lambda is None else decay_lambda
   72|         self._log = logging.getLogger("CRT.GaussianScorer")
   73|         from engines.scoring_engine import ScoringEngine
   74| 
   75|         self.scoring_engine = ScoringEngine()

### engines.scoring_engine:ScoringEngine.__init__  (src/engines/scoring_engine.py:103-117)
  103|     def __init__(
  104|         self,
  105|         mode: str = "deterministic",
  106|         neural_fn=None,
  107|         llm_enabled: bool = True,
  108|         llm_trigger_margin: float = 0.05,
  109|         threshold: float = 0.7,
  110|         insight_reporter=None,
  111|     ):
  112|         self.mode = mode
  113|         self.neural_fn = neural_fn
  114|         self.llm_enabled = llm_enabled
  115|         self.llm_trigger_margin = llm_trigger_margin
  116|         self.threshold = threshold
  117|         self._reporter = insight_reporter
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _gs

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


============================== PACKET A-0025 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0025 (tier A) - root config_layer.crt_gaussian_scorer:CRTGaussianScorer.compute
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTGaussianScorer.compute -> CRTGaussianScorer._reject -> CRTGaussianScorer._gaussian -> CRTGaussianScorer._p_win
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-050: `retest_depth` had TWO mathematical definitions under one name — CRT emission renamed to FM-027/FM-028 [REMEDIATED CH-002]

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_gaussian_scorer:CRTGaussianScorer.compute  (src/config_layer/crt_gaussian_scorer.py:85-176)
   85|     def compute(
   86|         self,
   87|         features: dict,
   88|         candle_idx: int = 0,
   89|         current_index: Optional[int] = None,
   90|     ) -> dict:
   91|         """
   92|         features = {
   93|             displacement_retrace (FM-027) or legacy retest_depth:
   94|                 float — fraction of displacement body retraced (0-1)
   95|             body_ratio:    float  - body / range of displacement candle (0-1)
   96|             displacement_atr_ratio (FM-028) or legacy disp_str/disp_strength:
   97|                 float — displacement range in ATR multiples
   98|             retest_index:  int    - candle index when retest was confirmed (cached)
   99|         }
  100|         candle_idx/current_index: current candle index for time-decay computation.
  101|         Returns dict with score, p_win, components, decision, reject_reason.
  102|         """
  103|         if current_index is not None:
  104|             candle_idx = current_index
  105|         # CH-002 / F-050: prefer governed CRT emission keys; accept legacy aliases
  106|         r = features.get(
  107|             "displacement_retrace",
  108|             features.get("retest_depth", 0.0),
  109|         )
  110|         b = features.get("body_ratio", 0.0)
  111|         d = features.get(
  112|             "displacement_atr_ratio",
  113|             features.get("disp_str", features.get("disp_strength", 0.0)),
  114|         )
  115|         self._log.debug("r=%.3f, b=%.3f, d=%.3f", r, b, d)
  116|         # Use retest_index from cached features; fall back to candles_since_sweep
  117|         retest_idx = features.get("retest_index", 0)
  118|         t = (
  119|             max(0, candle_idx - retest_idx)
  120|             if candle_idx > 0
  121|             else features.get("candles_since_sweep", 0)
  122|         )
  123| 
  124|         # Hard filters - capital protection
  125|         if r < self.RETEST_MIN or r > self.RETEST_MAX:
  126|             return self._reject(
  127|                 "filter_retest_depth_invalid",
  128|                 f"retest={r:.3f} outside [{self.RETEST_MIN},{self.RETEST_MAX}]",
  129|             )
  130|         if d > self.DISP_MAX:
  131|             return self._reject(
  132|                 "filter_displacement_exhaustion",
  133|                 f"disp_str={d:.2f} > {self.DISP_MAX}",
  134|             )
  135| 
  136|         # Gaussian component scores (all 0-1)
  137|         s_retest = self._gaussian(r, self.RETEST_MU, self.RETEST_S2)
  138|         s_body = self._gaussian(b, self.BODY_MU, self.BODY_S2)
  139|         s_disp = self._gaussian(d, self.DISP_MU, self.DISP_S2)
  140|         s_time = math.exp(-self.decay_lambda * t)
  141|         # Multiplicative aggregation (weighted exponents)
  142|         # Using weighted geometric mean - penalises weak links harder than linear addition.
  143|         final_score = (
  144|             (s_retest ** 0.35)
  145|             * (s_body ** 0.30)
  146|             * (s_disp ** 0.20)
  147|             * (s_time ** 0.15)
  148|         )
  149|         self._log.debug(
  150|             "s_r=%.3f, s_b=%.3f, s_d=%.3f, final=%.4f",
  151|             s_retest, s_body, s_disp, final_score,
  152|         )
  153| 
  154|         components = {
  155|             "retest": round(s_retest, 4),
  156|             "body": round(s_body, 4),
  157|             "disp": round(s_disp, 4),
  158|             "time": round(s_time, 4),
  159|         }
  160| 
  161|         # Pure Gaussian scoring only.
  162|         # Final execute/reject is decided in BacktestRunner by DecisionEngine.
  163|         p_win = self._p_win(final_score)
  164|         decision = "advisory"
  165|         self._log.debug(
  166|             f"Gaussian | r={r:.3f} b={b:.3f} d={d:.2f} t={t} "
  167|             f"-> score={final_score:.4f} p_win={p_win:.3f} -> {decision}"
  168|         )
  169| 
  170|         return {
  171|             "score": round(final_score, 6),
  172|             "p_win": round(p_win, 4),
  173|             "components": components,
  174|             "decision": decision,
  175|             "reject_reason": None,
  176|         }

### config_layer.crt_gaussian_scorer:CRTGaussianScorer._reject  (src/config_layer/crt_gaussian_scorer.py:179-186)
  179|     def _reject(reason: str, detail: str = "") -> dict:
  180|         return {
  181|             "score": 0.0,
  182|             "p_win": 0.0,
  183|             "components": {"retest": 0.0, "body": 0.0, "disp": 0.0, "time": 0.0},
  184|             "decision": "reject",
  185|             "reject_reason": reason,
  186|         }
TRIVIAL (omitted, <= 4 lines): CRTGaussianScorer._gaussian, CRTGaussianScorer._p_win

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


============================== PACKET A-0026 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0026 (tier A) - root config_layer.crt_gaussian_scorer:CRTGaussianScorer.extract_features
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTGaussianScorer.extract_features -> retrace_fm_for -> displacement_atr_ratio
- Called from: config_layer.crt_engine_v2:StateMachine.__init__, scripts.analysis.feature_semantic_adjudication_pass_a:target_c, scripts.analysis.phase1_duplicate_formula_identity_closure:_oracle_checks
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_gaussian_scorer:CRTGaussianScorer.extract_features  (src/config_layer/crt_gaussian_scorer.py:189-231)
  189|     def extract_features(state, candle_idx: int) -> Optional[dict]:
  190|         """
  191|         Returns cached_features if available (set at RETEST_CONFIRMED).
  192|         Falls back to live extraction if cache is missing.
  193|         Returns None on failure - safe no-op.
  194|         """
  195|         # Primary: use features cached at RETEST_CONFIRMED time
  196|         if state.cached_features is not None:
  197|             return state.cached_features
  198| 
  199|         # Fallback: live extraction (less reliable through confirmation window)
  200|         if state.displacement_candle is None or state.retest_candle is None:
  201|             return None
  202|         if state.active_range is None or state.active_range.size == 0:
  203|             return None
  204| 
  205|         disp = state.displacement_candle
  206|         retest = state.retest_candle
  207|         disp_move = abs(disp.close - disp.open)
  208|         if disp_move == 0 or state.atr_abs == 0:
  209|             return None
  210|         # CH-002 / F-050: emit FM-027 / FM-028 identities (match crt_engine_v2 cache).
  211|         # CH-feature-semantic-fixes-v7: the retrace identity follows setup.retrace_semantics
  212|         # exactly as the engine cache does (FM-027 legacy | FM-096 signed).
  213|         from features import derived_math as _dm
  214|         from config_layer.production_config import get_prod_section
  215|         from config_layer.crt_engine_v2 import retrace_fm_for
  216|         _retrace_fn = (_dm.displacement_retrace_signed
  217|                        if retrace_fm_for(get_prod_section("setup")["retrace_semantics"]) == "FM-096"
  218|                        else _dm.displacement_retrace)
  219|         return {
  220|             "displacement_retrace": _retrace_fn(
  221|                 retest_close=float(retest.close),
  222|                 disp_open=float(disp.open),
  223|                 disp_close=float(disp.close),
  224|             ),
  225|             "body_ratio": disp.body_ratio,
  226|             "displacement_atr_ratio": _dm.displacement_atr_ratio(
  227|                 candle_range=float(disp.wick_size),
  228|                 atr=float(state.atr_abs),
  229|             ),
  230|             "retest_index": state.retest_candle_index,
  231|         }

### config_layer.crt_engine_v2:retrace_fm_for  (src/config_layer/crt_engine_v2.py:41-46)
   41| def retrace_fm_for(semantics: str) -> str:
   42|     if semantics not in RETRACE_SEMANTICS:
   43|         raise ValueError(
   44|             f"setup.retrace_semantics={semantics!r} must be one of {tuple(RETRACE_SEMANTICS)}"
   45|         )
   46|     return RETRACE_SEMANTICS[semantics]

### features.derived_math:displacement_atr_ratio  (src/features/derived_math.py:200-208)
  200| def displacement_atr_ratio(candle_range: float, atr: float) -> float:
  201|     """
  202|     FM-028 (F-050 sibling): structural displacement magnitude in ATR units — candle_range / atr,
  203|     0.0 when ATR unavailable. Canonical: crt_engine_v2.py:1355 (family :1560, scorer :194) —
  204|     historically emitted as "disp_str"/"disp_strength", colliding with FM-020 body/(atr·close).
  205|     """
  206|     if atr > 0:
  207|         return candle_range / atr
  208|     return 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET A-0027 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0027 (tier A) - root config_layer.crt_identity_schema:validate_crt_identity_file
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _validate_tier1_states -> _reject_unknown_keys -> _require_keys -> _validate_disjointness [i] -> _validate_self_loops [i] -> _validate_signal_bias_uniqueness [i] -> _validate_constructors [i] -> _validate_engine_constructor
- Called from: config_layer.crt_identity_schema:_validate_capabilities, config_layer.crt_identity_schema:_validate_parameterization, config_layer.crt_identity_schema:_validate_resolver_constructor, config_layer.crt_identity_schema:validate_crt_identity

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_identity_schema:_validate_tier1_states  (src/config_layer/crt_identity_schema.py:285-374)
  285| def _validate_tier1_states(
  286|     ident: Mapping[str, Any], state_list: list[str], parent_set: frozenset[str]
  287| ) -> Mapping[str, Mapping[str, Any]]:
  288|     states = ident.get("states")
  289|     if not isinstance(states, dict):
  290|         raise CRTIdentityError("identity.states must be a mapping")
  291|     state_set = frozenset(state_list)
  292|     if set(states.keys()) != state_set:
  293|         raise CRTIdentityError(
  294|             f"identity.states keys != state_list (only in states: "
  295|             f"{sorted(set(states.keys()) - state_set)}; only in state_list: "
  296|             f"{sorted(state_set - set(states.keys()))})"
  297|         )
  298| 
  299|     ground_by_subgraph: dict[str, list[str]] = {}
  300|     for name, sd in states.items():
  301|         where = f"identity.states.{name}"
  302|         if not isinstance(sd, dict):
  303|             raise CRTIdentityError(f"{where} must be a mapping")
  304| 
  305|         forbidden = _FORBIDDEN_IN_TIER1 & set(sd.keys())
  306|         if forbidden:
  307|             raise CRTIdentityError(
  308|                 f"{where}: Tier-2/constructor field(s) {sorted(forbidden)} are forbidden in the "
  309|                 f"semantic core — move to identity.constructors.<name>.states.{name} instead "
  310|                 f"(neutrality lint)"
  311|             )
  312|         _reject_unknown_keys(sd, _TIER1_FIELDS, where=where)
  313|         _require_keys(sd, _TIER1_FIELDS, where=where)
  314| 
  315|         if sd["name"] != name:
  316|             raise CRTIdentityError(f"{where}.name ({sd['name']!r}) must equal the mapping key ({name!r})")
  317|         _check_identifier(sd["id"], where=f"{where}.id")
  318|         if not sd["id"].startswith("CRT-S-"):
  319|             raise CRTIdentityError(f"{where}.id must start with 'CRT-S-', got {sd['id']!r}")
  320|         if sd["sem_id"] is not None:
  321|             _check_identifier(sd["sem_id"], where=f"{where}.sem_id")
  322| 
  323|         if sd["timeframe_role"] not in _TIMEFRAME_ROLES:
  324|             raise CRTIdentityError(f"{where}.timeframe_role invalid: {sd['timeframe_role']!r}")
  325|         if sd["subgraph"] not in _SUBGRAPHS:
  326|             raise CRTIdentityError(f"{where}.subgraph invalid: {sd['subgraph']!r}")
  327|         expect_parent = name in parent_set
  328|         role_is_parent = sd["timeframe_role"] == "parent_timeframe"
  329|         if role_is_parent != expect_parent:
  330|             raise CRTIdentityError(
  331|                 f"{where}.timeframe_role={sd['timeframe_role']!r} disagrees with "
  332|                 f"parent_timeframe_states membership ({expect_parent})"
  333|             )
  334|         subgraph_is_parent = sd["subgraph"] == "parent_three_candle"
  335|         if subgraph_is_parent != expect_parent:
  336|             raise CRTIdentityError(
  337|                 f"{where}.subgraph={sd['subgraph']!r} disagrees with parent_timeframe_states "
  338|                 f"membership ({expect_parent})"
  339|             )
  340| 
  341|         if sd["occupancy_class"] not in _OCCUPANCY_CLASSES:
  342|             raise CRTIdentityError(f"{where}.occupancy_class invalid: {sd['occupancy_class']!r}")
  343|         for flag in (
  344|             "requires_memory", "is_ground", "can_emit_signal", "can_emit_bias",
  345|             "is_cycle_reset", "is_one_bar_archive", "self_loop_legal",
  346|         ):
  347|             if not isinstance(sd[flag], bool):
  348|                 raise CRTIdentityError(f"{where}.{flag} must be a bool")
  349|         if sd["lifecycle"] not in _LIFECYCLE:
  350|             raise CRTIdentityError(f"{where}.lifecycle invalid: {sd['lifecycle']!r}")
  351|         if sd["knowledge_status"] not in _KNOWLEDGE_STATUS:
  352|             raise CRTIdentityError(
  353|                 f"{where}.knowledge_status invalid or forbidden (no G001 rungs): {sd['knowledge_status']!r}"
  354|             )
  355|         if sd["knowledge_status"] in ("UNKNOWN", "OBSERVED") and sd["epistemic"] is None:
  356|             raise CRTIdentityError(
  357|                 f"{where}: knowledge_status={sd['knowledge_status']!r} requires a non-null epistemic block"
  358|             )
  359|         if not isinstance(sd["description"], str) or not sd["description"].strip():
  360|             raise CRTIdentityError(f"{where}.description must be a non-empty string")
  361|         if not isinstance(sd["notes"], str):
  362|             raise CRTIdentityError(f"{where}.notes must be a string (may be empty)")
  363| 
  364|         if sd["is_ground"]:
  365|             ground_by_subgraph.setdefault(sd["subgraph"], []).append(name)
  366| 
  367|     for subgraph in _SUBGRAPHS:
  368|         grounds = ground_by_subgraph.get(subgraph, [])
  369|         if len(grounds) != 1:
  370|             raise CRTIdentityError(
  371|                 f"subgraph {subgraph!r} must have exactly one is_ground state, found {grounds}"
  372|             )
  373| 
  374|     return states

### config_layer.crt_identity_schema:_validate_disjointness  (src/config_layer/crt_identity_schema.py:377-386)
  377| def _validate_disjointness(states: Mapping[str, Mapping[str, Any]], edges: Mapping[str, frozenset[str]]) -> None:
  378|     for src, targets in edges.items():
  379|         src_role = states[src]["timeframe_role"]
  380|         for dst in targets:
  381|             dst_role = states[dst]["timeframe_role"]
  382|             if src_role != dst_role:
  383|                 raise CRTIdentityError(
  384|                     f"identity.valid_transitions.{src} -> {dst} crosses timeframe_role "
  385|                     f"({src_role} -> {dst_role}) — parent/execution subgraphs must stay disjoint (F-075)"
  386|                 )

### config_layer.crt_identity_schema:_validate_self_loops  (src/config_layer/crt_identity_schema.py:389-397)
  389| def _validate_self_loops(states: Mapping[str, Mapping[str, Any]], edges: Mapping[str, frozenset[str]]) -> None:
  390|     for name, targets in edges.items():
  391|         has_self_loop = name in targets
  392|         declared_legal = states[name]["self_loop_legal"]
  393|         if has_self_loop != declared_legal:
  394|             raise CRTIdentityError(
  395|                 f"identity.states.{name}.self_loop_legal={declared_legal} disagrees with the "
  396|                 f"presence of a {name} -> {name} edge in valid_transitions ({has_self_loop})"
  397|             )

### config_layer.crt_identity_schema:_validate_signal_bias_uniqueness  (src/config_layer/crt_identity_schema.py:400-406)
  400| def _validate_signal_bias_uniqueness(states: Mapping[str, Mapping[str, Any]]) -> None:
  401|     signal_states = [n for n, sd in states.items() if sd["can_emit_signal"]]
  402|     if signal_states != ["EXECUTION"]:
  403|         raise CRTIdentityError(f"exactly one state (EXECUTION) may have can_emit_signal: true, got {signal_states}")
  404|     bias_states = [n for n, sd in states.items() if sd["can_emit_bias"]]
  405|     if bias_states != ["DISTRIBUTION_C3"]:
  406|         raise CRTIdentityError(f"exactly one state (DISTRIBUTION_C3) may have can_emit_bias: true, got {bias_states}")

### config_layer.crt_identity_schema:_validate_constructors  (src/config_layer/crt_identity_schema.py:693-709)
  693| def _validate_constructors(ident: Mapping[str, Any], state_list: list[str], identity_edges: Mapping[str, frozenset[str]]) -> Mapping[str, Any]:
  694|     constructors = ident.get("constructors")
  695|     if not isinstance(constructors, dict):
  696|         raise CRTIdentityError("identity.constructors must be a mapping")
  697|     _require_keys(constructors, frozenset({"engine", "resolver"}), where="identity.constructors")
  698|     _validate_engine_constructor(constructors["engine"], state_list, identity_edges)
  699|     _validate_resolver_constructor(constructors["resolver"], state_list, identity_edges)
  700| 
  701|     eligible = [
  702|         name for name, c in constructors.items()
  703|         if isinstance(c, dict) and c.get("capabilities", {}).get("runtime_eligible")
  704|     ]
  705|     if eligible != ["engine"]:
  706|         raise CRTIdentityError(
  707|             f"exactly one constructor must be runtime_eligible today (engine); got {eligible}"
  708|         )
  709|     return constructors

### config_layer.crt_identity_schema:_validate_engine_constructor  (src/config_layer/crt_identity_schema.py:574-639)
  574| def _validate_engine_constructor(
  575|     engine: Mapping[str, Any], state_list: list[str], identity_edges: Mapping[str, frozenset[str]]
  576| ) -> None:
  577|     where = "identity.constructors.engine"
  578|     if not isinstance(engine, dict):
  579|         raise CRTIdentityError(f"{where} must be a mapping")
  580|     _require_keys(
  581|         engine,
  582|         frozenset({"source", "description", "projection_allowances", "capabilities",
  583|                    "parameterization", "states"}),
  584|         where=where,
  585|     )
  586|     _validate_projection_allowances(
  587|         engine["projection_allowances"], frozenset(state_list), identity_edges, where=f"{where}.projection_allowances"
  588|     )
  589|     _validate_capabilities(engine["capabilities"], where=f"{where}.capabilities")
  590|     _validate_parameterization(
  591|         engine["parameterization"],
  592|         where=f"{where}.parameterization",
  593|         construction_fields=_ENGINE_CONSTRUCTION_FIELDS,
  594|         runtime_eligible=bool(engine["capabilities"]["runtime_eligible"]),
  595|     )
  596|     if not set(engine["capabilities"]["covers_states"]) <= frozenset(state_list):
  597|         raise CRTIdentityError(f"{where}.capabilities.covers_states must be a subset of state_list")
  598| 
  599|     states = engine.get("states")
  600|     if not isinstance(states, dict) or set(states.keys()) != frozenset(state_list):
  601|         raise CRTIdentityError(f"{where}.states must define every state in state_list, no more, no fewer")
  602|     for name, sd in states.items():
  603|         sub_where = f"{where}.states.{name}"
  604|         if not isinstance(sd, dict):
  605|             raise CRTIdentityError(f"{sub_where} must be a mapping")
  606|         _require_keys(sd, _ENGINE_BINDING_FIELDS, where=sub_where)
  607|         _reject_unknown_keys(sd, _ENGINE_BINDING_FIELDS, where=sub_where)
  608|         if sd["dispatch"] not in _DISPATCH:
  609|             raise CRTIdentityError(f"{sub_where}.dispatch invalid: {sd['dispatch']!r}")
  610|         if sd["dispatch"] == "none":
  611|             if sd["handler"] is not None:
  612|                 raise CRTIdentityError(f"{sub_where}.handler must be null when dispatch == 'none'")
  613|         else:
  614|             if sd["handler"] not in _HANDLER_ALLOWLIST:
  615|                 raise CRTIdentityError(
  616|                     f"{sub_where}.handler={sd['handler']!r} not in the planned allowlist {sorted(_HANDLER_ALLOWLIST)}"
  617|                 )
  618|         if sd["ttl_kind"] not in _TTL_KIND:
  619|             raise CRTIdentityError(f"{sub_where}.ttl_kind invalid: {sd['ttl_kind']!r}")
  620|         if sd["ttl_applies"] and sd["ttl_kind"] == "none":
  621|             raise CRTIdentityError(f"{sub_where}: ttl_applies=true requires ttl_kind != 'none'")
  622|         if not sd["ttl_applies"] and sd["ttl_kind"] != "none":
  623|             raise CRTIdentityError(f"{sub_where}: ttl_kind={sd['ttl_kind']!r} requires ttl_applies: true")
  624|         if sd["reset_telemetry"] not in _RESET_TELEMETRY:
  625|             raise CRTIdentityError(f"{sub_where}.reset_telemetry invalid: {sd['reset_telemetry']!r}")
  626|         if sd["reset_telemetry"] == "displacement_age" and sd["reset_telemetry"] == "candidate_age":
  627|             raise CRTIdentityError(f"{sub_where}: reset_telemetry arms are mutually exclusive")  # unreachable, defensive
  628|         _check_identifier(sd["reset_target"], where=f"{sub_where}.reset_target")
  629|         if sd["reset_target"] not in state_list:
  630|             raise CRTIdentityError(f"{sub_where}.reset_target references undeclared state {sd['reset_target']!r}")
  631|         for flag in (
  632|             "ttl_applies", "htf_protected", "htf_protect_via_active_trade",
  633|             "creates_shadow_on_htf_reset", "records_entry_index", "records_entry_timestamp",
  634|             "ends_expansion_telemetry_on_enter",
  635|         ):
  636|             if not isinstance(sd[flag], bool):
  637|                 raise CRTIdentityError(f"{sub_where}.{flag} must be a bool")
  638|         if not isinstance(sd["source_ref"], str) or not sd["source_ref"].strip():
  639|             raise CRTIdentityError(f"{sub_where}.source_ref must be a non-empty string")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_identity_schema:_check_identifier  src/config_layer/crt_identity_schema.py:171  `def _check_identifier(value: Any, *, where: str) -> str:`
- config_layer.crt_identity_schema:_validate_resolver_constructor  src/config_layer/crt_identity_schema.py:642  `def _validate_resolver_constructor(`
- config_layer.crt_identity_schema:_validate_projection_allowances  src/config_layer/crt_identity_schema.py:442  `def _validate_projection_allowances(`
- config_layer.crt_identity_schema:_validate_capabilities  src/config_layer/crt_identity_schema.py:411  `def _validate_capabilities(caps: Mapping[str, Any], *, where: str) -> None:`
- config_layer.crt_identity_schema:_validate_parameterization  src/config_layer/crt_identity_schema.py:482  `def _validate_parameterization(`  - Validate one constructor's parameterization manifest.
TRIVIAL (omitted, <= 4 lines): _reject_unknown_keys, _require_keys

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


============================== PACKET A-0028 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0028 (tier A) - root config_layer.crt_identity_schema:validate_crt_identity_file
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _validate_projection_allowances -> _validate_capabilities -> _validate_parameterization -> derive_constructor_id -> _validate_resolver_constructor [i] -> load_crt_identity_yaml [i]
- Called from: config_layer.crt_identity_schema:_validate_constructors, config_layer.crt_identity_schema:_validate_engine_constructor, config_layer.crt_identity_schema:validate_crt_identity_file, semantics.identity:parameterization_id

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_identity_schema:_validate_projection_allowances  (src/config_layer/crt_identity_schema.py:442-461)
  442| def _validate_projection_allowances(
  443|     allowances: Any, state_set: frozenset[str], identity_edges: Mapping[str, frozenset[str]], *, where: str
  444| ) -> None:
  445|     if not isinstance(allowances, list):
  446|         raise CRTIdentityError(f"{where} must be a list")
  447|     for i, allow in enumerate(allowances):
  448|         if not isinstance(allow, dict) or {"from", "to", "reason"} - set(allow.keys()):
  449|             raise CRTIdentityError(f"{where}[{i}] must carry from/to/reason")
  450|         src, dst = allow["from"], allow["to"]
  451|         _check_identifier(src, where=f"{where}[{i}].from")
  452|         _check_identifier(dst, where=f"{where}[{i}].to")
  453|         if src not in state_set or dst not in state_set:
  454|             raise CRTIdentityError(f"{where}[{i}] references undeclared state(s): {src!r} -> {dst!r}")
  455|         if dst in identity_edges.get(src, frozenset()):
  456|             raise CRTIdentityError(
  457|                 f"{where}[{i}] {src} -> {dst} is already an identity edge — a projection "
  458|                 f"allowance must be an ADDITIONAL edge, not a duplicate"
  459|             )
  460|         if not isinstance(allow["reason"], str) or not allow["reason"].strip():
  461|             raise CRTIdentityError(f"{where}[{i}].reason must be a non-empty string")

### config_layer.crt_identity_schema:_validate_capabilities  (src/config_layer/crt_identity_schema.py:411-439)
  411| def _validate_capabilities(caps: Mapping[str, Any], *, where: str) -> None:
  412|     if not isinstance(caps, dict):
  413|         raise CRTIdentityError(f"{where} must be a mapping")
  414|     _require_keys(caps, _REQUIRED_CONSTRUCTOR_CAPABILITY_FIELDS, where=where)
  415|     _reject_unknown_keys(caps, _REQUIRED_CONSTRUCTOR_CAPABILITY_FIELDS, where=where)
  416|     for flag in ("produces_occupancy", "produces_memory", "reaches_signal_state",
  417|                  "produces_trade_geometry", "runtime_eligible"):
  418|         if not isinstance(caps[flag], bool):
  419|             raise CRTIdentityError(f"{where}.{flag} must be a bool")
  420|     if not isinstance(caps["covers_states"], list):
  421|         raise CRTIdentityError(f"{where}.covers_states must be a list")
  422|     if not isinstance(caps["blocking_gaps"], list):
  423|         raise CRTIdentityError(f"{where}.blocking_gaps must be a list")
  424|     for i, gap in enumerate(caps["blocking_gaps"]):
  425|         if not isinstance(gap, dict) or not {"id", "capability", "summary", "evidence"} <= set(gap.keys()):
  426|             raise CRTIdentityError(
  427|                 f"{where}.blocking_gaps[{i}] must carry id/capability/summary/evidence"
  428|             )
  429|         _check_identifier(gap["id"], where=f"{where}.blocking_gaps[{i}].id")
  430| 
  431|     # The load-bearing bidirectional invariant: the flag cannot silently drift from the ledger.
  432|     has_gaps = bool(caps["blocking_gaps"])
  433|     if has_gaps and caps["runtime_eligible"]:
  434|         raise CRTIdentityError(f"{where}: runtime_eligible=true but blocking_gaps is non-empty")
  435|     if not has_gaps and not caps["runtime_eligible"] and caps["reaches_signal_state"] and caps["produces_trade_geometry"]:
  436|         raise CRTIdentityError(
  437|             f"{where}: runtime_eligible=false with no blocking_gaps despite full capability — "
  438|             f"either declare a gap or set runtime_eligible: true"
  439|         )

### config_layer.crt_identity_schema:_validate_parameterization  (src/config_layer/crt_identity_schema.py:482-571)
  482| def _validate_parameterization(
  483|     param: Any,
  484|     *,
  485|     where: str,
  486|     construction_fields: frozenset,
  487|     runtime_eligible: bool,
  488| ) -> None:
  489|     """Validate one constructor's parameterization manifest.
  490| 
  491|     Two bidirectional invariants, both fail-closed, in the same shape as the existing
  492|     `blocking_gaps <=> runtime_eligible` check:
  493| 
  494|       determined: true   => no null anywhere, and constructor_id == derive_constructor_id()
  495|       determined: false  => constructor_id is null, at least one field IS null (otherwise
  496|                             "undetermined" is a lie about a complete manifest), and the
  497|                             constructor is NOT runtime_eligible — a construction nobody can
  498|                             name cannot be eligible to run.
  499|     """
  500|     if not isinstance(param, dict):
  501|         raise CRTIdentityError(f"{where} must be a mapping")
  502|     _require_keys(param, _PARAM_TOP_FIELDS, where=where)
  503|     _reject_unknown_keys(param, _PARAM_TOP_FIELDS, where=where)
  504| 
  505|     if not isinstance(param["determined"], bool):
  506|         raise CRTIdentityError(f"{where}.determined must be a bool")
  507| 
  508|     construction = param["construction"]
  509|     if not isinstance(construction, dict):
  510|         raise CRTIdentityError(f"{where}.construction must be a mapping")
  511|     _require_keys(construction, construction_fields, where=f"{where}.construction")
  512|     _reject_unknown_keys(construction, construction_fields, where=f"{where}.construction")
  513| 
  514|     for field, vocab in (
  515|         ("expansion_entry", _EXPANSION_ENTRY),
  516|         ("expansion_expiry_boundary", _EXPANSION_EXPIRY_BOUNDARY),
  517|     ):
  518|         value = construction.get(field)
  519|         if value is not None and value not in vocab:
  520|             raise CRTIdentityError(
  521|                 f"{where}.construction.{field}={value!r} not in closed vocabulary {sorted(vocab)}"
  522|             )
  523| 
  524|     invocation = param["invocation"]
  525|     if not isinstance(invocation, dict):
  526|         raise CRTIdentityError(f"{where}.invocation must be a mapping")
  527|     _require_keys(invocation, _PARAM_INVOCATION_FIELDS, where=f"{where}.invocation")
  528|     _reject_unknown_keys(invocation, _PARAM_INVOCATION_FIELDS, where=f"{where}.invocation")
  529| 
  530|     for field, vocab in (
  531|         ("supply_set", _SUPPLY_SETS),
  532|         ("htf_source", _HTF_SOURCES),
  533|         ("injection", _INJECTION_MODES),
  534|     ):
  535|         value = invocation[field]
  536|         if value is not None and value not in vocab:
  537|             raise CRTIdentityError(
  538|                 f"{where}.invocation.{field}={value!r} not in closed vocabulary {sorted(vocab)}"
  539|             )
  540| 
  541|     has_null = any(v is None for v in construction.values()) or any(
  542|         v is None for v in invocation.values()
  543|     )
  544| 
  545|     if param["determined"]:
  546|         if has_null:
  547|             raise CRTIdentityError(
  548|                 f"{where}: determined=true but a construction/invocation field is null — "
  549|                 f"a determined manifest names every field"
  550|             )
  551|         expected = derive_constructor_id(param)
  552|         if param["constructor_id"] != expected:
  553|             raise CRTIdentityError(
  554|                 f"{where}.constructor_id does not match the derived manifest hash "
  555|                 f"(declared {param['constructor_id']!r}, derived {expected!r})"
  556|             )
  557|     else:
  558|         if param["constructor_id"] is not None:
  559|             raise CRTIdentityError(
  560|                 f"{where}: determined=false requires constructor_id: null"
  561|             )
  562|         if not has_null:
  563|             raise CRTIdentityError(
  564|                 f"{where}: determined=false but every field is named — either set "
  565|                 f"determined: true or null the field that is genuinely undetermined"
  566|             )
  567|         if runtime_eligible:
  568|             raise CRTIdentityError(
  569|                 f"{where}: runtime_eligible=true requires a determined parameterization — "
  570|                 f"a construction that cannot be named cannot be eligible to run"
  571|             )

### config_layer.crt_identity_schema:derive_constructor_id  (src/config_layer/crt_identity_schema.py:464-479)
  464| def derive_constructor_id(parameterization: Mapping[str, Any]) -> str:
  465|     """sha256 over the canonical JSON of {construction, invocation}.
  466| 
  467|     Same discipline `certify.py:238-240` already uses for `topology_id`, one level lower:
  468|     `topology_id` identifies the transition GRAPH (which both constructors share by
  469|     construction), this identifies the PARAMETERIZATION that produced a given occupancy.
  470| 
  471|     Sorted keys + compact separators so the id is a function of the declared values, not of
  472|     YAML authoring order.
  473|     """
  474|     payload = {
  475|         "construction": parameterization.get("construction"),
  476|         "invocation": parameterization.get("invocation"),
  477|     }
  478|     canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
  479|     return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

### config_layer.crt_identity_schema:_validate_resolver_constructor  (src/config_layer/crt_identity_schema.py:642-690)
  642| def _validate_resolver_constructor(
  643|     resolver: Mapping[str, Any], state_list: list[str], identity_edges: Mapping[str, frozenset[str]]
  644| ) -> None:
  645|     where = "identity.constructors.resolver"
  646|     if not isinstance(resolver, dict):
  647|         raise CRTIdentityError(f"{where} must be a mapping")
  648|     _require_keys(
  649|         resolver,
  650|         frozenset({"source", "description", "projection_allowances", "capabilities",
  651|                    "parameterization", "states"}),
  652|         where=where,
  653|     )
  654|     state_set = frozenset(state_list)
  655|     _validate_projection_allowances(
  656|         resolver["projection_allowances"], state_set, identity_edges, where=f"{where}.projection_allowances"
  657|     )
  658|     _validate_capabilities(resolver["capabilities"], where=f"{where}.capabilities")
  659|     _validate_parameterization(
  660|         resolver["parameterization"],
  661|         where=f"{where}.parameterization",
  662|         construction_fields=_RESOLVER_CONSTRUCTION_FIELDS,
  663|         runtime_eligible=bool(resolver["capabilities"]["runtime_eligible"]),
  664|     )
  665|     covers = resolver["capabilities"]["covers_states"]
  666|     if not set(covers) <= state_set:
  667|         raise CRTIdentityError(f"{where}.capabilities.covers_states must be a subset of state_list (no 13th state)")
  668|     # F-069 floor: 9 of 12 today. Not pinned to an exact count (a future measured change
  669|     # to resolver coverage should not require editing this validator), but it must never
  670|     # exceed identity's own state_list.
  671| 
  672|     states = resolver.get("states")
  673|     if not isinstance(states, dict) or not set(states.keys()) <= state_set:
  674|         raise CRTIdentityError(f"{where}.states keys must be a subset of state_list (no invented 13th state)")
  675|     for name, sd in states.items():
  676|         sub_where = f"{where}.states.{name}"
  677|         if not isinstance(sd, dict):
  678|             raise CRTIdentityError(f"{sub_where} must be a mapping")
  679|         _require_keys(sd, _RESOLVER_BINDING_REQUIRED, where=sub_where)
  680|         _reject_unknown_keys(sd, _RESOLVER_BINDING_ALLOWED, where=sub_where)
  681|         if not isinstance(sd["defined"], bool):
  682|             raise CRTIdentityError(f"{sub_where}.defined must be a bool")
  683|         if not isinstance(sd["sticky"], bool):
  684|             raise CRTIdentityError(f"{sub_where}.sticky must be a bool")
  685|         if not isinstance(sd["reachable"], bool):
  686|             raise CRTIdentityError(f"{sub_where}.reachable must be a bool")
  687|         if not sd["reachable"] and "unreachable_reason" not in sd:
  688|             raise CRTIdentityError(f"{sub_where}: reachable=false requires unreachable_reason")
  689|         if sd["reachable"] and sd["defined"] and not sd["predicate_source"]:
  690|             raise CRTIdentityError(f"{sub_where}: reachable+defined requires a non-empty predicate_source")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_identity_schema:_check_identifier  src/config_layer/crt_identity_schema.py:171  `def _check_identifier(value: Any, *, where: str) -> str:`
- config_layer.crt_identity_schema:_require_keys  src/config_layer/crt_identity_schema.py:181  `def _require_keys(mapping: Mapping[str, Any], required: frozenset, *, where: str) -> None:`
- config_layer.crt_identity_schema:_reject_unknown_keys  src/config_layer/crt_identity_schema.py:187  `def _reject_unknown_keys(mapping: Mapping[str, Any], allowed: frozenset, *, where: str) -> None:`
TRIVIAL (omitted, <= 4 lines): load_crt_identity_yaml

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


============================== PACKET A-0029 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0029 (tier A) - root config_layer.crt_identity_schema:validate_crt_identity_file
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_crt_identity_file -> validate_crt_identity -> _validate_root -> _validate_header -> _validate_state_list -> _check_identifier -> _validate_parent_partition -> _validate_transitions
- Called from: config_layer.crt_identity_schema:_validate_capabilities, config_layer.crt_identity_schema:_validate_engine_constructor, config_layer.crt_identity_schema:_validate_projection_allowances, config_layer.crt_identity_schema:_validate_tier1_states

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_identity_schema:validate_crt_identity  (src/config_layer/crt_identity_schema.py:714-732)
  714| def validate_crt_identity(doc: Mapping[str, Any]) -> Mapping[str, Any]:
  715|     """Fail-closed validation of a parsed `crt_state_identity.yaml` document.
  716| 
  717|     Returns the inner `identity` mapping on success. Raises `CRTIdentityError` on any
  718|     violation. Does not load a file, does not build a `CRTModel`, does not touch
  719|     `CRTEngine.__init__` (that binding is PR-2/PR-3 scope — see design KD-16: an unused
  720|     hold must not take down production).
  721|     """
  722|     ident = _validate_root(doc)
  723|     _validate_header(ident)
  724|     state_list = _validate_state_list(ident)
  725|     parent_set = _validate_parent_partition(ident, frozenset(state_list))
  726|     edges = _validate_transitions(ident, state_list)
  727|     states = _validate_tier1_states(ident, state_list, parent_set)
  728|     _validate_disjointness(states, edges)
  729|     _validate_self_loops(states, edges)
  730|     _validate_signal_bias_uniqueness(states)
  731|     _validate_constructors(ident, state_list, edges)
  732|     return ident

### config_layer.crt_identity_schema:_validate_root  (src/config_layer/crt_identity_schema.py:195-205)
  195| def _validate_root(doc: Mapping[str, Any]) -> Mapping[str, Any]:
  196|     if not isinstance(doc, dict):
  197|         raise CRTIdentityError(f"document root must be a mapping, got {type(doc).__name__}")
  198|     if set(doc.keys()) != {"identity"}:
  199|         raise CRTIdentityError(
  200|             f"document root must be exactly {{'identity': <schema>}}, got keys {sorted(doc.keys())}"
  201|         )
  202|     ident = doc["identity"]
  203|     if not isinstance(ident, dict):
  204|         raise CRTIdentityError("identity: must be a mapping")
  205|     return ident

### config_layer.crt_identity_schema:_validate_header  (src/config_layer/crt_identity_schema.py:208-218)
  208| def _validate_header(ident: Mapping[str, Any]) -> None:
  209|     if ident.get("schema") != "crt_state_identity/v1":
  210|         raise CRTIdentityError(f"identity.schema must be 'crt_state_identity/v1', got {ident.get('schema')!r}")
  211|     version = ident.get("version")
  212|     if not isinstance(version, int) or version < 1:
  213|         raise CRTIdentityError(f"identity.version must be an int >= 1, got {version!r}")
  214|     if ident.get("authority") != "user_approved":
  215|         raise CRTIdentityError(f"identity.authority must be 'user_approved', got {ident.get('authority')!r}")
  216|     for forbidden in _FORBIDDEN_AT_ROOT:
  217|         if forbidden in ident:
  218|             raise CRTIdentityError(f"identity.{forbidden} is forbidden — never eval'd, never authored here")

### config_layer.crt_identity_schema:_validate_state_list  (src/config_layer/crt_identity_schema.py:221-229)
  221| def _validate_state_list(ident: Mapping[str, Any]) -> list[str]:
  222|     state_list = ident.get("state_list")
  223|     if not isinstance(state_list, list) or not state_list:
  224|         raise CRTIdentityError("identity.state_list must be a non-empty list")
  225|     for i, name in enumerate(state_list):
  226|         _check_identifier(name, where=f"identity.state_list[{i}]")
  227|     if len(set(state_list)) != len(state_list):
  228|         raise CRTIdentityError(f"identity.state_list has duplicate names: {state_list}")
  229|     return list(state_list)

### config_layer.crt_identity_schema:_check_identifier  (src/config_layer/crt_identity_schema.py:171-178)
  171| def _check_identifier(value: Any, *, where: str) -> str:
  172|     if not isinstance(value, str) or not value.strip():
  173|         raise CRTIdentityError(f"{where}: expected a non-empty string identifier, got {value!r}")
  174|     if any(ch in value for ch in _IDENTIFIER_BAD_CHARS):
  175|         raise CRTIdentityError(
  176|             f"{where}={value!r} looks like an expression/formula — only bare identifiers allowed"
  177|         )
  178|     return value

### config_layer.crt_identity_schema:_validate_parent_partition  (src/config_layer/crt_identity_schema.py:232-245)
  232| def _validate_parent_partition(ident: Mapping[str, Any], state_set: frozenset[str]) -> frozenset[str]:
  233|     parent = ident.get("parent_timeframe_states")
  234|     if not isinstance(parent, list):
  235|         raise CRTIdentityError("identity.parent_timeframe_states must be a list")
  236|     parent_set = frozenset(parent)
  237|     unknown = parent_set - state_set
  238|     if unknown:
  239|         raise CRTIdentityError(f"identity.parent_timeframe_states names undeclared states: {sorted(unknown)}")
  240|     if "execution_timeframe_states" in ident:
  241|         raise CRTIdentityError(
  242|             "identity.execution_timeframe_states must NOT be authored — it is the derived "
  243|             "complement (state_list minus parent_timeframe_states)"
  244|         )
  245|     return parent_set

### config_layer.crt_identity_schema:_validate_transitions  (src/config_layer/crt_identity_schema.py:248-280)
  248| def _validate_transitions(ident: Mapping[str, Any], state_list: list[str]) -> dict[str, frozenset[str]]:
  249|     state_set = frozenset(state_list)
  250|     transitions = ident.get("valid_transitions")
  251|     if not isinstance(transitions, dict):
  252|         raise CRTIdentityError("identity.valid_transitions must be a mapping")
  253|     if set(transitions.keys()) != state_set:
  254|         only_t = sorted(set(transitions.keys()) - state_set)
  255|         only_s = sorted(state_set - set(transitions.keys()))
  256|         raise CRTIdentityError(
  257|             f"identity.valid_transitions keys != state_list (only in transitions: {only_t}; "
  258|             f"only in state_list: {only_s})"
  259|         )
  260|     edges: dict[str, frozenset[str]] = {}
  261|     for src, targets in transitions.items():
  262|         if not isinstance(targets, list):
  263|             raise CRTIdentityError(f"identity.valid_transitions.{src} must be a list")
  264|         for t in targets:
  265|             _check_identifier(t, where=f"identity.valid_transitions.{src}[]")
  266|             if t not in state_set:
  267|                 raise CRTIdentityError(f"identity.valid_transitions.{src} references undeclared state {t!r}")
  268|         if len(set(targets)) != len(targets):
  269|             raise CRTIdentityError(f"identity.valid_transitions.{src} has duplicate targets: {targets}")
  270|         edges[src] = frozenset(targets)
  271| 
  272|     # Ratchet: SHADOW_PENDING -> EXPANSION is a resolver projection allowance ONLY, never
  273|     # an identity edge (design KD-5).
  274|     if "EXPANSION" in edges.get("SHADOW_PENDING", frozenset()):
  275|         raise CRTIdentityError(
  276|             "identity.valid_transitions.SHADOW_PENDING must NOT contain EXPANSION — that edge "
  277|             "is a resolver projection allowance (constructors.resolver.projection_allowances), "
  278|             "not an identity edge"
  279|         )
  280|     return edges
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_identity_schema:load_crt_identity_yaml  src/config_layer/crt_identity_schema.py:735  `def load_crt_identity_yaml(path: Path | str = DEFAULT_IDENTITY_PATH) -> Mapping[str, Any]:`  - Read + parse (not validate) the identity YAML. utf-8, matching the generator's own
- config_layer.crt_identity_schema:_validate_tier1_states  src/config_layer/crt_identity_schema.py:285  `def _validate_tier1_states(`
- config_layer.crt_identity_schema:_validate_disjointness  src/config_layer/crt_identity_schema.py:377  `def _validate_disjointness(states: Mapping[str, Mapping[str, Any]], edges: Mapping[str, frozenset[str]]) -> None:`
- config_layer.crt_identity_schema:_validate_self_loops  src/config_layer/crt_identity_schema.py:389  `def _validate_self_loops(states: Mapping[str, Mapping[str, Any]], edges: Mapping[str, frozenset[str]]) -> None:`
- config_layer.crt_identity_schema:_validate_signal_bias_uniqueness  src/config_layer/crt_identity_schema.py:400  `def _validate_signal_bias_uniqueness(states: Mapping[str, Mapping[str, Any]]) -> None:`
- config_layer.crt_identity_schema:_validate_constructors  src/config_layer/crt_identity_schema.py:693  `def _validate_constructors(ident: Mapping[str, Any], state_list: list[str], identity_edges: Mapping[str, frozenset[str]]) -> Mapping[str, Any]:`
TRIVIAL (omitted, <= 4 lines): validate_crt_identity_file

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



============================== PACKET B-0365 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0365 (tier B) - root research.sujan_manipulation.state:ManipulationRunner.run
- Intended behaviour (spec):
  [research.sujan_manipulation.state] (authority: src/research/sujan_manipulation/state.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The Phase-1 state machine, implemented literally.
  - IDLE -> BULK_FOUND -> WAIT_FOR_MANIPULATION -> MANIPULATION_DETECTED -> ALERT
  - The specification draws exactly these five states, so they exist as five states rather than being collapsed into a boolean. Every transition is recorded, so "the machine ran" is an observation in the artifact and not a claim in prose.
  - BRIDGE RULINGS ENCODED HERE (drift log Record 5, 2026-08-28) ------------------------------------------------------------ * After ``ALERT`` the monitor returns to ``WAIT_FOR_MANIPULATION``. The parent range remains the reference object and alerts on every later qualifying candle. * There is NO expiry. The specification says "any later candle may qualify" and names no TTL, so none is invented; a parent stays armed to the end of the corpus. * Every supplied parent is monitored independently and in parallel. Monitors never interact and never retire one another.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ManipulationRunner.run -> ManipulationRunner.trace [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.state:ManipulationRunner.run  (src/research/sujan_manipulation/state.py:115-123)
  115|     def run(self, bars: Iterable[Bar]) -> list[ManipulationEvent]:
  116|         """Stream bars in order. Detection at bar i sees only bar i — no lookahead."""
  117|         events: list[ManipulationEvent] = []
  118|         for bar in bars:
  119|             for monitor in self.monitors:
  120|                 event = monitor.step(bar)
  121|                 if event is not None:
  122|                     events.append(event)
  123|         return events
TRIVIAL (omitted, <= 4 lines): ManipulationRunner.trace

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.step[5]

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


============================== PACKET B-0366 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0366 (tier B) - root research.synthetic.ontology:_crt_names
- Intended behaviour (spec):
  [research.synthetic.ontology] (authority: src/research/synthetic/ontology.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ontology.py — loader + six-layer binder for the market-story ontology.
  - Reads configs/research/market_story_ontology.yaml (descriptive-only; §6.5 grants NO runtime or promotion authority) and validates a StorySpec against the real executable substrate:
  - L1 family — family exists & active; phase structure-skeleton ⊆ canonical_state_sequence L2 states — every declared/used market state exists; phase tags are structure-layer states L3 crt_states — phase-derived CRT path == expected AND is a legal walk in VALID_TRANSITIONS L4 features — expected_feature_signature ⊆ CANONICAL_FEATURES ∩ (union of state signatures) L5 engines — produced engine scores map to the declared bands L6 outcome — produced forward_walk outcome == expected (+ rr floor when TP_HIT)
  - CRT-path truth is read from config_layer (the authoritative enum + seed graph) — never duplicated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _crt_names -> StoryOntology.score_band [i]
- Called from: research.synthetic.ontology:StoryOntology.bind

CODE (only these functions are under review; STUBS are context only)
### research.synthetic.ontology:StoryOntology.score_band  (src/research/synthetic/ontology.py:86-98)
   86|     def score_band(self, engine: str, value: float) -> str:
   87|         b = self.bands[engine]
   88|         if engine == "rr":
   89|             if value >= b["strong"]:
   90|                 return "strong"
   91|             if value < b["weak"]:
   92|                 return "weak"
   93|             return "moderate"
   94|         if value >= b["high"]:
   95|             return "high"
   96|         if value < b["low"]:
   97|             return "low"
   98|         return "neutral"
TRIVIAL (omitted, <= 4 lines): _crt_names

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


============================== PACKET B-0367 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0367 (tier B) - root research.synthetic.ontology:StoryOntology.bind
- Intended behaviour (spec):
  [research.synthetic.ontology] (authority: src/research/synthetic/ontology.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ontology.py — loader + six-layer binder for the market-story ontology.
  - Reads configs/research/market_story_ontology.yaml (descriptive-only; §6.5 grants NO runtime or promotion authority) and validates a StorySpec against the real executable substrate:
  - L1 family — family exists & active; phase structure-skeleton ⊆ canonical_state_sequence L2 states — every declared/used market state exists; phase tags are structure-layer states L3 crt_states — phase-derived CRT path == expected AND is a legal walk in VALID_TRANSITIONS L4 features — expected_feature_signature ⊆ CANONICAL_FEATURES ∩ (union of state signatures) L5 engines — produced engine scores map to the declared bands L6 outcome — produced forward_walk outcome == expected (+ rr floor when TP_HIT)
  - CRT-path truth is read from config_layer (the authoritative enum + seed graph) — never duplicated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StoryOntology.bind -> StoryOntology.phase_structure_skeleton -> _dedup_consecutive -> _is_subsequence -> StoryOntology.is_structure -> StoryOntology.derive_crt_path -> StoryOntology.crt_map -> crt_path_is_legal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.synthetic.ontology:StoryOntology.bind  (src/research/synthetic/ontology.py:118-194)
  118|     def bind(self, spec, produced_engine_scores: dict, produced_outcome: str,
  119|              produced_rr: float) -> dict:
  120|         checks: dict[str, dict] = {}
  121| 
  122|         # L1 — family + phase skeleton subsequence of canonical_state_sequence
  123|         fam = self.families.get(spec.family)
  124|         l1_reasons: list[str] = []
  125|         if fam is None:
  126|             l1_reasons.append(f"family '{spec.family}' not in ontology")
  127|         elif fam.get("status") != "active":
  128|             l1_reasons.append(f"family '{spec.family}' not active")
  129|         skeleton = self.phase_structure_skeleton(spec)
  130|         if fam is not None:
  131|             canon = list(fam.get("canonical_state_sequence", []))
  132|             if not _is_subsequence(skeleton, canon):
  133|                 l1_reasons.append(f"phase skeleton {skeleton} not a subsequence of {canon}")
  134|         checks["l1_family"] = {"pass": not l1_reasons, "skeleton": skeleton, "reasons": l1_reasons}
  135| 
  136|         # L2 — every declared + used state exists; phase tags are structure states
  137|         l2_reasons: list[str] = []
  138|         for sid in spec.expected_market_states:
  139|             if sid not in self.states:
  140|                 l2_reasons.append(f"declared state '{sid}' not in ontology")
  141|         for ph in spec.phases:
  142|             if ph.market_state not in self.states:
  143|                 l2_reasons.append(f"phase state '{ph.market_state}' not in ontology")
  144|             elif not self.is_structure(ph.market_state):
  145|                 l2_reasons.append(f"phase state '{ph.market_state}' is not a structure-layer state")
  146|         checks["l2_market_states"] = {"pass": not l2_reasons, "reasons": l2_reasons}
  147| 
  148|         # L3 — derived CRT path == expected AND legal walk
  149|         derived = self.derive_crt_path(spec)
  150|         expected_crt = list(spec.expected_crt_states)
  151|         legal, legal_msg = crt_path_is_legal(derived)
  152|         l3_pass = derived == expected_crt and legal
  153|         checks["l3_crt_states"] = {
  154|             "pass": l3_pass, "derived": derived, "expected": expected_crt,
  155|             "legal_walk": legal, "legal_msg": legal_msg,
  156|         }
  157| 
  158|         # L4 — feature signature ⊆ canonical ∩ union(state signatures)
  159|         canonical = set(CANONICAL_FEATURES)
  160|         state_union: set[str] = set()
  161|         for sid in spec.expected_market_states:
  162|             state_union.update(self.states.get(sid, {}).get("feature_signature", []))
  163|         l4_reasons: list[str] = []
  164|         for feat in spec.expected_feature_signature:
  165|             if feat not in canonical:
  166|                 l4_reasons.append(f"'{feat}' not in CANONICAL_FEATURES")
  167|             elif feat not in state_union:
  168|                 l4_reasons.append(f"'{feat}' not grounded in any declared state's signature")
  169|         checks["l4_feature_signature"] = {"pass": not l4_reasons, "reasons": l4_reasons}
  170| 
  171|         # L5 — engine bands
  172|         l5_detail: dict[str, dict] = {}
  173|         l5_pass = True
  174|         for eng, want in spec.expected_engine_signature.items():
  175|             val = float(produced_engine_scores.get(eng, 0.0))
  176|             got = self.score_band(eng, val)
  177|             ok = got == want
  178|             l5_pass = l5_pass and ok
  179|             l5_detail[eng] = {"pass": ok, "value": round(val, 4), "expected": want, "produced": got}
  180|         checks["l5_engine_signature"] = {"pass": l5_pass, "engines": l5_detail}
  181| 
  182|         # L6 — outcome (+ rr floor when TP)
  183|         l6_reasons: list[str] = []
  184|         if produced_outcome != spec.expected_outcome:
  185|             l6_reasons.append(f"outcome {produced_outcome} != expected {spec.expected_outcome}")
  186|         if spec.expected_outcome == "TP_HIT" and produced_rr + _EPS < spec.expected_rr_min:
  187|             l6_reasons.append(f"rr {produced_rr} < floor {spec.expected_rr_min}")
  188|         checks["l6_outcome"] = {
  189|             "pass": not l6_reasons, "produced_outcome": produced_outcome,
  190|             "produced_rr": round(float(produced_rr), 4), "reasons": l6_reasons,
  191|         }
  192| 
  193|         all_pass = all(c["pass"] for c in checks.values())
  194|         return {"all_pass": all_pass, "layers": checks}

### research.synthetic.ontology:_dedup_consecutive  (src/research/synthetic/ontology.py:62-67)
   62| def _dedup_consecutive(seq: list) -> list:
   63|     out: list = []
   64|     for x in seq:
   65|         if not out or out[-1] != x:
   66|             out.append(x)
   67|     return out

### research.synthetic.ontology:crt_path_is_legal  (src/research/synthetic/ontology.py:41-59)
   41| def crt_path_is_legal(crt_names: list[str]) -> tuple[bool, str]:
   42|     """True if the (consecutive-deduped) CRT-state name sequence is a legal walk in the module
   43|     seed VALID_TRANSITIONS. Empty/single paths are trivially legal."""
   44|     from config_layer.state_identity import CRTState
   45|     from config_layer.state_topology import module_seed_transition_graph
   46| 
   47|     graph = module_seed_transition_graph()
   48|     try:
   49|         states = [CRTState[n] for n in crt_names]
   50|     except KeyError as exc:
   51|         return False, f"unknown CRT state {exc}"
   52|     collapsed: list = []
   53|     for s in states:
   54|         if not collapsed or collapsed[-1] != s:
   55|             collapsed.append(s)
   56|     for a, b in zip(collapsed, collapsed[1:]):
   57|         if b not in tuple(graph.get(a, ())):
   58|             return False, f"illegal edge {a.name}->{b.name}"
   59|     return True, "ok"
STUBS (callees outside this flow - signature + first docstring line only)
- research.synthetic.ontology:StoryOntology.score_band  src/research/synthetic/ontology.py:86  `def score_band(self, engine: str, value: float) -> str:`
- config_layer.state_topology:module_seed_transition_graph  src/config_layer/state_topology.py:101  `def module_seed_transition_graph() -> Mapping[CRTState, tuple[CRTState, ...]]:`  - Immutable view of the module-level VALID_TRANSITIONS seed.
TRIVIAL (omitted, <= 4 lines): StoryOntology.phase_structure_skeleton, _is_subsequence, StoryOntology.is_structure, StoryOntology.derive_crt_path, StoryOntology.crt_map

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


============================== PACKET B-0368 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0368 (tier B) - root validation_access.ladder:_run_s
- Intended behaviour (spec):
  [research.synthetic.story_builder] (authority: src/research/synthetic/story_builder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - story_builder.py — turn a StorySpec into an intended-vs-produced golden trace + six-layer binding.
  - Generalizes scripts/research/erp_synth_4h_trace.py: the warmup pattern, geometry consistency, designed engine feature contract, closed-form intended scores, and the REAL engine callables are reused verbatim. Nothing is written to disk here — `build_story()` returns in-memory artifacts; the driver (scripts/research/story_library_build.py) is the sole writer.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _design_features -> _intended_scores [i] -> _produced_scores [i] -> _FWBar.__init__ [i]
- Called from: research.synthetic.story_builder:build_story

CODE (only these functions are under review; STUBS are context only)
### research.synthetic.story_builder:_design_features  (src/research/synthetic/story_builder.py:91-104)
   91| def _design_features(spec: StorySpec, entry_bar: _Bar) -> dict[str, Any]:
   92|     c = spec.contract
   93|     return {
   94|         "open": entry_bar.open, "high": entry_bar.high, "low": entry_bar.low, "close": entry_bar.close,
   95|         "body_ratio": float(cm_body_ratio(entry_bar.open, entry_bar.high, entry_bar.low, entry_bar.close)),
   96|         "disp_strength": float(c.disp_strength), "atr": float(c.atr),
   97|         "retest_depth": float(c.retest_depth), "candles_since_sweep": int(c.candles_since_sweep),
   98|         "sweep_detected": bool(c.sweep_detected), "double_sweep": bool(c.double_sweep),
   99|         "ema_fast": float(c.ema_fast), "ema_slow": float(c.ema_slow),
  100|         "momentum_score": float(c.momentum_score),
  101|         "zone_distance": float(c.zone_distance), "zone_freshness": float(c.zone_freshness),
  102|         "zone_strength": float(c.zone_strength),
  103|         "score_component_weights": list(c.score_component_weights),
  104|     }

### research.synthetic.story_builder:_intended_scores  (src/research/synthetic/story_builder.py:107-126)
  107| def _intended_scores(spec: StorySpec, feats: dict[str, Any]) -> dict[str, float]:
  108|     c = spec.contract
  109|     crt_parts = compute_scores(
  110|         body_ratio=float(feats["body_ratio"]), move=float(feats["disp_strength"]),
  111|         atr=float(feats["atr"]), retest_depth=float(feats["retest_depth"]),
  112|         candles_since_sweep=int(feats["candles_since_sweep"]),
  113|         sweep_detected=bool(feats["sweep_detected"]), double_sweep=bool(feats["double_sweep"]),
  114|         score_weights=tuple(feats["score_component_weights"]),
  115|     )
  116|     hi, lo, cl = float(feats["high"]), float(feats["low"]), float(feats["close"])
  117|     rng = hi - lo
  118|     rr = 0.0 if rng <= _EPS else round(max((hi - cl) / rng, (cl - lo) / rng), 4)
  119|     zone = float(_compute_soft_zone_score(
  120|         {"zone_distance": feats["zone_distance"], "zone_freshness": feats["zone_freshness"],
  121|          "zone_strength": feats["zone_strength"]}))
  122|     ema_diff = (float(feats["ema_fast"]) - float(feats["ema_slow"])) / float(feats["ema_slow"])
  123|     x = (ema_diff + math.tanh(float(feats["momentum_score"]))) / 2.0
  124|     g = math.exp(-((x - c.gauss_mu) ** 2) / (2 * c.gauss_sigma ** 2))
  125|     return {"crt": round(float(crt_parts["final"]), 4), "gaussian": round(g, 4),
  126|             "zone": round(zone, 6), "rr": rr}

### research.synthetic.story_builder:_produced_scores  (src/research/synthetic/story_builder.py:129-155)
  129| def _produced_scores(spec: StorySpec, feats: dict[str, Any], entry_bar: _Bar) -> dict[str, float]:
  130|     c = spec.contract
  131|     crt_out = crt_compute(spec.id, {
  132|         "body_ratio": feats["body_ratio"], "disp_strength": feats["disp_strength"],
  133|         "atr": feats["atr"], "retest_depth": feats["retest_depth"],
  134|         "candles_since_sweep": feats["candles_since_sweep"],
  135|         "sweep_detected": feats["sweep_detected"], "double_sweep": feats["double_sweep"],
  136|     }, {"score_component_weights": list(c.score_component_weights)})
  137|     rr_out = CandleCommitment({}).compute(
  138|         {"open": entry_bar.open, "high": entry_bar.high, "low": entry_bar.low, "close": entry_bar.close})
  139|     zone = float(_compute_soft_zone_score(
  140|         {"zone_distance": feats["zone_distance"], "zone_freshness": feats["zone_freshness"],
  141|          "zone_strength": feats["zone_strength"]}))
  142|     g_engine = EmaMomentumKernel(
  143|         {"gaussian_mu": c.gauss_mu, "gaussian_sigma": c.gauss_sigma}, instrument=spec.instrument,
  144|         preload_registry=False)
  145|     g_input = {k: 0.0 for k in CANONICAL_FEATURES}
  146|     g_input["ema_fast"], g_input["ema_slow"] = float(c.ema_fast), float(c.ema_slow)
  147|     g_input["momentum_score"] = float(c.momentum_score)
  148|     g_out = g_engine.compute(g_input, direction=spec.signal.direction)
  149|     return {"crt": round(float(require(crt_out, "score", section_name="engine.crt",
  150|                                        consumer="_produced_scores")), 4),
  151|             "gaussian": round(float(require(g_out, "score", section_name="engine.gaussian",
  152|                                             consumer="_produced_scores")), 4),
  153|             "zone": round(zone, 6),
  154|             "rr": round(float(require(rr_out, "score", section_name="engine.rr",
  155|                                       consumer="_produced_scores")), 4)}
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- engines.scoring_engine:compute_scores  src/engines/scoring_engine.py:19  `def compute_scores(`  - Canonical CRT scoring function.
- engines.feature_cluster_similarity:_compute_soft_zone_score  src/engines/feature_cluster_similarity.py:95  `def _compute_soft_zone_score(`  - Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _FWBar.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET B-0369 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0369 (tier B) - root research.synthetic.story_registry:stories_by_id
- Intended behaviour (spec):
  [research.synthetic.story_registry] (authority: src/research/synthetic/story_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - story_registry.py — the single collection point for every registered StorySpec.
  - Adding a story = adding a StorySpec to its family module under stories/ (geometry in CODE, D-23).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): stories_by_id
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.synthetic.story_registry:stories_by_id  (src/research/synthetic/story_registry.py:15-21)
   15| def stories_by_id() -> dict[str, StorySpec]:
   16|     out: dict[str, StorySpec] = {}
   17|     for s in ALL_STORIES:
   18|         if s.id in out:
   19|             raise ValueError(f"duplicate story id: {s.id}")
   20|         out[s.id] = s
   21|     return out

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


============================== PACKET B-0370 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0370 (tier B) - root research.timeframe_ladder.clusters:n_clusters
- Intended behaviour (spec):
  [research.timeframe_ladder.clusters] (authority: src/research/timeframe_ladder/clusters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Cluster id for one sweep→displacement episode, plus overlapping holds.
  - Two trades share a cluster when they name the same sweep bar, or when their holding windows overlap (inclusive). The power floor counts clusters, not trades.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): n_clusters -> assign_clusters -> _union -> _find -> _span
- Called from: research.timeframe_ladder.run:_control_kwargs, research.timeframe_ladder.run:assemble_report

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.clusters:assign_clusters  (src/research/timeframe_ladder/clusters.py:29-60)
   29| def assign_clusters(rows: list[dict]) -> list[int]:
   30|     """Return a 0-based cluster id per row, in first-seen order.
   31| 
   32|     Each row needs `entry_idx` and `exit_idx`. `sweep_idx` may be None.
   33|     """
   34|     n = len(rows)
   35|     parent = list(range(n))
   36|     by_sweep: dict[int, int] = {}
   37|     for i, row in enumerate(rows):
   38|         sweep = row.get("sweep_idx")
   39|         if sweep is None:
   40|             continue
   41|         key = int(sweep)
   42|         if key in by_sweep:
   43|             _union(parent, i, by_sweep[key])
   44|         else:
   45|             by_sweep[key] = i
   46|     spans = [_span(row) for row in rows]
   47|     for i in range(n):
   48|         lo, hi = spans[i]
   49|         for j in range(i + 1, n):
   50|             lo2, hi2 = spans[j]
   51|             if lo <= hi2 and lo2 <= hi:
   52|                 _union(parent, i, j)
   53|     order: list[int] = []
   54|     ids: list[int] = []
   55|     for i in range(n):
   56|         root = _find(parent, i)
   57|         if root not in order:
   58|             order.append(root)
   59|         ids.append(order.index(root))
   60|     return ids
TRIVIAL (omitted, <= 4 lines): n_clusters, _union, _find, _span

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


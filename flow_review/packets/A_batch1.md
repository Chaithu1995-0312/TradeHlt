
============================== PACKET A-0008 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0008 (tier A) - root config_layer.crt_config_provenance:CRTConfigProvenance.to_dict
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTConfigProvenance.to_dict -> clear_registry [i] -> observe_log_snapshot [i] -> mark_explicit [i] -> compare_surfaces [i] -> schema_fingerprint
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_config_provenance:CRTConfigProvenance.to_dict  (src/config_layer/crt_config_provenance.py:44-52)
   44|     def to_dict(self) -> dict[str, Any]:
   45|         return {
   46|             "mode": self.mode.value,
   47|             "instrument": self.instrument,
   48|             "version": self.version,
   49|             "override_keys": list(self.override_keys),
   50|             "stamped_utc": self.stamped_utc,
   51|             "note": self.note,
   52|         }

### config_layer.crt_config_provenance:mark_explicit  (src/config_layer/crt_config_provenance.py:212-226)
  212| def mark_explicit(
  213|     cfg: CRTConfig,
  214|     *,
  215|     instrument: Optional[str] = None,
  216|     note: str = "caller-marked EXPLICIT (test/A-B/injected)",
  217| ) -> CRTConfig:
  218|     """Stamp an existing CRTConfig as EXPLICIT (tests / intentional inject). Returns cfg."""
  219|     stamp(
  220|         cfg,
  221|         ConstructionMode.EXPLICIT,
  222|         instrument=instrument,
  223|         note=note,
  224|         log=False,
  225|     )
  226|     return cfg

### config_layer.crt_config_provenance:compare_surfaces  (src/config_layer/crt_config_provenance.py:241-285)
  241| def compare_surfaces(instrument: str, version: Optional[str] = None) -> dict[str, Any]:
  242|     """Live three-way fingerprint for census / multi-agent checks."""
  243|     from config_layer.config_builder import ConfigBuilder
  244|     from config_layer.production_config import get_active_version, load_prod_config_from_registry
  245| 
  246|     from config_layer.market_router import classify_market
  247|     from config_layer.production_config import get_prod_section
  248| 
  249|     del ConfigBuilder  # EPIC-84: no router-built config exists any more (profiles are partial)
  250|     ver = version or get_active_version()
  251|     schema_fields = schema_fingerprint()
  252|     prod = load_prod_config_from_registry(ver, instrument)
  253|     market_class = classify_market(instrument)
  254|     profile = dict(get_prod_section("market_router")["classes"][market_class])
  255|     differs = {
  256|         k: (v, getattr(prod, k)) for k, v in profile.items() if getattr(prod, k) != v
  257|     }
  258|     return {
  259|         "instrument": instrument,
  260|         "version": ver,
  261|         "schema": {
  262|             "mode": ConstructionMode.SCHEMA.value,
  263|             "n_fields": len(schema_fields),
  264|             "fields": [name for name, _ in schema_fields],
  265|         },
  266|         # The market_router class profile is a PARTIAL declared field set. Before EPIC-84 it
  267|         # was the base of ConfigBuilder.build(instrument) and every undeclared field came from
  268|         # a CRTConfig code default; now it is reported only as declared values vs production.
  269|         "router_profile": {
  270|             "class": market_class,
  271|             "n_declared": len(profile),
  272|             "differs_from_prod": {k: list(v) for k, v in differs.items()},
  273|         },
  274|         "production_merged": {
  275|             "mode": get_provenance(prod).mode.value,
  276|             "fp": list(fingerprint(prod)),
  277|             "body_ratio_min": prod.body_ratio_min,
  278|             "expansion_atr_min_distance": prod.expansion_atr_min_distance,
  279|         },
  280|         "router_equals_prod": not differs,
  281|         # Values live only in configs now; the schema can match prod only on field set.
  282|         "prod_declares_schema_fields": all(
  283|             hasattr(prod, name) for name, _ in schema_fields
  284|         ),
  285|     }

### config_layer.crt_config_provenance:schema_fingerprint  (src/config_layer/crt_config_provenance.py:229-238)
  229| def schema_fingerprint() -> tuple:
  230|     """The CRTConfig SCHEMA surface: field names and declared types, no values.
  231| 
  232|     EPIC-84 (no defaults): a schema has no threshold values to fingerprint -- CRTConfig
  233|     fields carry no code defaults, so ``CRTConfig()`` is not constructible. The schema
  234|     surface is therefore the declared field set itself.
  235|     """
  236|     import dataclasses
  237| 
  238|     return tuple((f.name, str(f.type)) for f in dataclasses.fields(CRTConfig))
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_config_provenance:stamp  src/config_layer/crt_config_provenance.py:77  `def stamp(`  - Record provenance for a CRTConfig instance (observe-only).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.market_router:classify_market  src/config_layer/market_router.py:59  `def classify_market(instrument: str) -> str:`  - Return the market class (e.g. "FOREX" / "CRYPTO") for `instrument`.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.crt_config_provenance:get_provenance  src/config_layer/crt_config_provenance.py:129  `def get_provenance(cfg: CRTConfig) -> CRTConfigProvenance:`  - Return provenance or UNKNOWN if never stamped (this process).
- config_layer.crt_config_provenance:fingerprint  src/config_layer/crt_config_provenance.py:65  `def fingerprint(cfg: CRTConfig) -> tuple:`  - Stable threshold fingerprint for loader comparison (not full equality).
TRIVIAL (omitted, <= 4 lines): clear_registry, observe_log_snapshot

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


============================== PACKET A-0010 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0010 (tier A) - root config_layer.crt_constructor:CRTConstructor.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTConstructor.step -> shadow_ttl_tick -> shadow_direction_matches -> _dir_int -> swept_high -> swept_low -> sweep_age_exceeded -> expansion_ttl_exceeded
- Called from: config_layer.crt_engine_v2:RangeDetector.detect_sweep, config_layer.crt_transition_ops:evaluate_sweep_to_displacement, config_layer.parent_crt:ParentCRTTrack._detect_parent_sweep, features.crt_state_resolver:CRTStateResolver._detect_htf_range_sweep, features.level_lifecycle:LevelBook.step

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_constructor:CRTConstructor.step  (src/config_layer/crt_constructor.py:88-433)
   88|     def step(self, candle: Any, action: dict) -> ConstructionStep:
   89|         """Advance the setup by one candle. Mutates the engine state and ``action`` exactly as
   90|         the inline dispatch did; returns what happened."""
   91|         h = self._host
   92|         before = h.state.current_state
   93|         log_start = len(h.state.transition_log)
   94|         action_before = action.get("action")
   95|         retest_confirmed = False
   96| 
   97|         # ── State machine processing ──────────────────────────
   98|         s = h.state.current_state
   99| 
  100|         if s == CRTState.RANGE:
  101|             # ── Pending displacement TTL countdown ─────────────────────
  102|             # Skip the creating bar: reset_to_range's [DEADLOCK FIX] fall-through
  103|             # (see the comment above the reset-check block) means a shadow created on
  104|             # this same candle already reaches this RANGE branch before any new sweep
  105|             # can be detected. Decrementing here too was an off-by-one — a configured
  106|             # TTL of N used to yield only N-1 usable bars. pending_displacement_created_idx
  107|             # is set once, on creation, so this only ever suppresses the very first tick.
  108|             _ttl, _expired = _OPS.shadow_ttl_tick(
  109|                 h.state.pending_displacement_ttl, candle.index,
  110|                 h.state.pending_displacement_created_idx,
  111|             )
  112|             if _ttl != h.state.pending_displacement_ttl:
  113|                 h.state.pending_displacement_ttl = _ttl
  114|                 if _expired:
  115|                     h.log.debug(
  116|                         f"Shadow memory expired (TTL exhausted) at idx={candle.index}"
  117|                     )
  118|                     h.state.pending_displacement_candle = None
  119|                     h.state.pending_displacement_dir    = Direction.NONE
  120|                     h.state.pending_displacement_created_idx = 0
  121| 
  122|             sweep = h.detector.detect_sweep(
  123|                 candle, h.state.active_range,
  124|                 h.state.sweep_event, h.state.current_candle_index,  # [PATCH 2]
  125|             )
  126|             # Baseline trace: record that sweep detection was evaluated (even if None).
  127|             if h.sm.trace_hooks is not None:
  128|                 _rng = h.state.active_range
  129|                 h.sm._trace_guard(
  130|                     guard_id="G_RANGE_SWEEP_DETECT",
  131|                     guard_name="detect_sweep",
  132|                     source_location="crt_engine_v2.CRTEngine.process_candle:RANGE",
  133|                     from_state="RANGE",
  134|                     candidate_to_state="SWEEP",
  135|                     result=bool(sweep),
  136|                     operator="RangeDetector.detect_sweep(...)",
  137|                     operands=[
  138|                         {"name": "high", "runtime_value": candle.high, "source_class": "RAW_OHLC",
  139|                          "source_name": "candle.high", "source_location": "process_candle:RANGE",
  140|                          "formula_id": None, "feature_id": "high", "config_key": None},
  141|                         {"name": "low", "runtime_value": candle.low, "source_class": "RAW_OHLC",
  142|                          "source_name": "candle.low", "source_location": "process_candle:RANGE",
  143|                          "formula_id": None, "feature_id": "low", "config_key": None},
  144|                         {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
  145|                          "source_name": "candle.close", "source_location": "process_candle:RANGE",
  146|                          "formula_id": None, "feature_id": "close", "config_key": None},
  147|                         {"name": "h_ref", "runtime_value": getattr(_rng, "h_ref", None),
  148|                          "source_class": "STATE_MEMORY", "source_name": "active_range.h_ref",
  149|                          "source_location": "process_candle:RANGE",
  150|                          "formula_id": None, "feature_id": None, "config_key": None},
  151|                         {"name": "l_ref", "runtime_value": getattr(_rng, "l_ref", None),
  152|                          "source_class": "STATE_MEMORY", "source_name": "active_range.l_ref",
  153|                          "source_location": "process_candle:RANGE",
  154|                          "formula_id": None, "feature_id": None, "config_key": None},
  155|                     ],
  156|                     thresholds=[],
  157|                     short_circuit_status="NONE" if sweep else "NO_SWEEP",
  158|                     failure_reason=None if sweep else "no_sweep_detected",
  159|                 )
  160|             if sweep:
  161|                 # ── Shadow resume path: sweep matches pending displacement ──
  162|                 if _OPS.shadow_direction_matches(
  163|                         h.state.pending_displacement_candle is not None,
  164|                         _dir_int(h.state.pending_displacement_dir), _dir_int(sweep.direction)):
  165|                     h.sm.try_range_to_shadow_pending(h.state, sweep, h.ev_log)
  166|                     action["action"] = "SHADOW_SWEEP_DETECTED"
  167|                     h.telemetry.on_candidate_opened(
  168|                         f"CAND-{candle.index}", candle.index, candle.timestamp.isoformat(),
  169|                         shadow=True,
  170|                     )
  171|                 else:
  172|                     # ── Normal sweep path ──────────────────────────────────
  173|                     h.ev_log.record(
  174|                         "SWEEP", candle,
  175|                         direction=sweep.direction.value, price=sweep.price,
  176|                         metadata={"double_confirmed": sweep.double_confirmed},
  177|                     )
  178|                     h.sm.try_range_to_sweep(h.state, sweep, h.ev_log)
  179|                     action["action"] = "SWEEP_DETECTED"
  180|                     # [TELEMETRY] Open candidate lifecycle record
  181|                     h.telemetry.on_candidate_opened(
  182|                         f"CAND-{candle.index}", candle.index, candle.timestamp.isoformat(),
  183|                         shadow=False,
  184|                     )
  185|                     # ── Layer 0: Sweep Trace Packet ────────────────────────
  186|                     if h._sweep_tracer is not None and h.state.active_range is not None:
  187|                         rng = h.state.active_range
  188|                         _cross_high = _swept_high(candle.high, candle.close, rng.h_ref)
  189|                         _cross_low  = _swept_low(candle.low, candle.close, rng.l_ref)
  190|                         _ref        = rng.h_ref if _cross_high else rng.l_ref
  191|                         _pen_pts    = abs(sweep.price - _ref)
  192|                         _pen_atr    = _pen_pts / h.state.atr_abs if h.state.atr_abs > 0 else 0.0
  193|                         h._sweep_tracer.emit(
  194|                             candle_index      = candle.index,
  195|                             range_high        = rng.h_ref,
  196|                             range_low         = rng.l_ref,
  197|                             candle_open       = candle.open,
  198|                             candle_high       = candle.high,
  199|                             candle_low        = candle.low,
  200|                             candle_close      = candle.close,
  201|                             cross_high        = _cross_high,
  202|                             cross_low         = _cross_low,
  203|                             penetration_points = _pen_pts,
  204|                             penetration_atr   = _pen_atr,
  205|                             decision          = "SWEEP_HIGH" if _cross_high else "SWEEP_LOW",
  206|                             state_before      = "RANGE",
  207|                             state_after       = "SWEEP",
  208|                             expired           = False,
  209|                         )
  210| 
  211|         elif s == CRTState.SHADOW_PENDING:
  212|             # ── SHADOW_LEAK integrity check ────────────────────────────────
  213|             _stored_sweep = h.state.sweep_event
  214|             _shadow_ok = _OPS.shadow_direction_matches(
  215|                 _stored_sweep is not None,
  216|                 _dir_int(h.state.pending_displacement_dir),
  217|                 _dir_int(_stored_sweep.direction) if _stored_sweep is not None else 0,
  218|             )
  219|             if not _shadow_ok:
  220|                 emit_integrity_event(
  221|                     "SHADOW_LEAK", "ERROR", "crt_engine",
  222|                     {
  223|                         "candidate_id": f"CAND-{candle.index}",
  224|                         "pending_dir":  h.state.pending_displacement_dir.value
  225|                                         if h.state.pending_displacement_dir else "NONE",
  226|                         "sweep_dir":    _stored_sweep.direction.value
  227|                                         if _stored_sweep else "NONE",
  228|                         "candle_index": candle.index,
  229|                     },
  230|                 )
  231|                 h.state.pending_displacement_ttl    = 0
  232|                 h.state.pending_displacement_candle = None
  233|                 h.state.pending_displacement_dir    = Direction.NONE
  234|                 h.state.pending_displacement_created_idx = 0
  235|                 h.sm.reset_to_range(
  236|                     h.state, "SHADOW_LEAK: sweep invalid or direction mismatch",
  237|                     candle, h.ev_log,
  238|                 )
  239|                 action["action"] = "SHADOW_LEAK"
  240|             else:
  241|                 # Valid resume: collapse SHADOW_PENDING → SWEEP → EXPANSION
  242|                 _pending_formed = h.state.pending_displacement_formed_idx
  243|                 _pending_src    = h.state.pending_displacement_source_htf
  244|                 if h.sm.try_shadow_pending_to_expansion(h.state, candle, h.ev_log):
  245|                     action["action"] = "SHADOW_EXPANSION_CONFIRMED"
  246|                     action["shadow_source_htf"]      = _pending_src
  247|                     action["shadow_formed_idx"]      = _pending_formed
  248|                     h.state._came_from_shadow     = True  # persists until reset
  249|                     # Phase 4b: compute HTF alignment BEFORE clearing pending_displacement_dir
  250|                     # True = pending direction still aligned with HTF range midpoint (discount/premium ok)
  251|                     # False = direction conflict; None = no range data available
  252|                     _rng = h.state.active_range
  253|                     _pdir = h.state.pending_displacement_dir
  254|                     if _rng is not None and _pdir != Direction.NONE:
  255|                         _htf_mid = (_rng.h_ref + _rng.l_ref) / 2.0
  256|                         h.state._shadow_htf_alignment = (
  257|                             (_pdir == Direction.LONG  and candle.close < _htf_mid)
  258|                             or (_pdir == Direction.SHORT and candle.close > _htf_mid)
  259|                         )
  260|                     else:
  261|                         h.state._shadow_htf_alignment = None
  262|                     # Clear pending memory now that it has been consumed
  263|                     h.state.pending_displacement_ttl            = 0
  264|                     h.state.pending_displacement_candle         = None
  265|                     h.state.pending_displacement_dir            = Direction.NONE
  266|                     h.state.pending_displacement_source_htf     = ""
  267|                     h.state.pending_displacement_formed_idx     = 0
  268|                     h.state.pending_displacement_age_at_reset   = 0
  269|                     h.state.pending_displacement_reason_created = ""
  270|                     h.state.pending_displacement_created_idx    = 0
  271| 
  272|         elif s == CRTState.SWEEP:
  273|             # [PATCH 2] Age check happens inside try_sweep_to_displacement
  274|             if h.sm.try_sweep_to_displacement(h.state, candle, h.ev_log):
  275|                 action["action"] = "DISPLACEMENT_CONFIRMED"
  276|             elif (
  277|                 h.state.sweep_event and
  278|                 _OPS.sweep_age_exceeded(h.state.current_candle_index,
  279|                                         h.state.sweep_event.candle_index,
  280|                                         h.config.max_sweep_age_candles)
  281|             ):
  282|                 # ── Layer 0: Sweep Trace Packet (expired) — capture BEFORE reset ──
  283|                 if h._sweep_tracer is not None and h.state.active_range is not None:
  284|                     rng = h.state.active_range
  285|                     _cross_high = _swept_high(candle.high, candle.close, rng.h_ref)
  286|                     _cross_low  = _swept_low(candle.low, candle.close, rng.l_ref)
  287|                     _ref        = rng.h_ref if _cross_high else rng.l_ref
  288|                     _pen_pts    = abs(candle.high - _ref) if _cross_high else abs(candle.low - _ref)
  289|                     _pen_atr    = _pen_pts / h.state.atr_abs if h.state.atr_abs > 0 else 0.0
  290|                     h._sweep_tracer.emit(
  291|                         candle_index      = candle.index,
  292|                         range_high        = rng.h_ref,
  293|                         range_low         = rng.l_ref,
  294|                         candle_open       = candle.open,
  295|                         candle_high       = candle.high,
  296|                         candle_low        = candle.low,
  297|                         candle_close      = candle.close,
  298|                         cross_high        = _cross_high,
  299|                         cross_low         = _cross_low,
  300|                         penetration_points = _pen_pts,
  301|                         penetration_atr   = _pen_atr,
  302|                         decision          = "NONE",
  303|                         state_before      = "SWEEP",
  304|                         state_after       = "RANGE",
  305|                         expired           = True,
  306|                     )
  307|                 h.sm.reset_to_range(h.state, "Sweep expired", candle, h.ev_log)
  308|                 action["action"] = "SWEEP_EXPIRED"
  309| 
  310|         elif s == CRTState.DISPLACEMENT:
  311|             if h.sm.try_displacement_to_expansion(h.state, candle, h.ev_log):
  312|                 action["action"] = "EXPANSION_CONFIRMED"
  313|         
  314| 
  315|         elif s == CRTState.EXPANSION:
  316|             h.log.debug(f"EXPANSION STATE ACTIVE | idx={candle.index}")
  317| 
  318|             # ── RC-Closure: RETEST has priority=4 > EXPIRED priority=3.
  319|             # Try retest FIRST so a qualifying retest always wins over TTL expiry
  320|             # on the same candle. If retest fires, we return before the TTL check runs.
  321|             # [STORY-83.11b] decider="resolver": the engine does NOT found its own RETEST.
  322|             # [entry-chain 2026-10-01] retest_stop_guard: ResetLogic deliberately lets EXPANSION
  323|             # outlive the HTF flip (should_reset returns early), so the retrace/extension resets
  324|             # stop applying after the first flip. A bar CLOSE at/through the stop a trade built on
  325|             # this bar would use means the setup is already invalidated: end it here, BEFORE a
  326|             # RETEST can be founded on its bounce. A direct reset (not EXPIRED) keeps the reason
  327|             # truthful (EXPIRED is the TTL archive state) and costs no dead bar.
  328|             _stop_breach = (
  329|                 h._expansion_stop_breach(candle) if h._retest_stop_guard else None
  330|             )
  331|             if _stop_breach is not None:
  332|                 h.sm.reset_to_range(
  333|                     h.state,
  334|                     f"stop_breached (close={candle.close:.5f} stop={_stop_breach:.5f})",
  335|                     candle, h.ev_log,
  336|                 )
  337|                 action["action"] = "EXPANSION_STOP_BREACHED"
  338|                 action["reason"] = "stop_breached"
  339| 
  340|             elif h.decider == "engine" and h.sm.try_expansion_to_retest(
  341|                     h.state, candle, h.state.atr_abs, h.ev_log):
  342|                 action["action"] = "RETEST_CONFIRMED"
  343|                 # The setup is handed over here. Opening the soft-confirmation window (and, for
  344|                 # resting_order, placing the order) is the engine's confirmation service:
  345|                 # CRTEngine._begin_confirmation, called on retest_confirmed.
  346|                 retest_confirmed = True
  347| 
  348|             else:
  349|                 # ── Phase 3b: Expansion TTL guard ─────────────────────────────────
  350|                 # Runs only when retest did NOT fire on this candle (RC-Closure).
  351|                 _max_c = h.config.max_expansion_age_candles
  352|                 _max_h = h.config.max_expansion_age_hours
  353|                 _exp_age_c = candle.index - h.state._expansion_entry_idx
  354| 
  355|                 # Hour-based age: prefer actual timestamp delta; fall back to M15 approximation
  356|                 if h.state._expansion_entry_ts is not None:
  357|                     _age_h = (candle.timestamp - h.state._expansion_entry_ts).total_seconds() / 3600.0
  358|                 else:
  359|                     _age_h = _exp_age_c * h.state.bar_minutes / 60.0   # bars x declared minutes-per-bar
  360| 
  361|                 _ttl_exceeded = _OPS.expansion_ttl_exceeded(
  362|                     age_candles=_exp_age_c, age_hours=_age_h,
  363|                     max_candles=_max_c, max_hours=_max_h, boundary=_OPS.EXPIRY_GT_ENGINE,
  364|                 )
  365| 
  366|                 if _ttl_exceeded:
  367|                     # ── would_trade_if_alive: structural quality check on displacement candle ──
  368|                     _dc = h.state.displacement_candle
  369|                     _would_trade = False
  370|                     _body_ratio  = 0.0
  371|                     if _dc is not None:
  372|                         # Route through the canonical primitive (byte-identical to the prior inline
  373|                         # body/(high-low) with the rng>0 guard) — single source of truth, no re-derivation.
  374|                         _body_ratio  = _cm.body_ratio(_dc.open, _dc.high, _dc.low, _dc.close)
  375|                         _would_trade = _body_ratio >= h.config.body_ratio_min
  376| 
  377|                     # freshness_ratio = age/ttl (0.20=fresh, 0.80=aging, >1.0=stale)
  378|                     _freshness_ratio = round(_exp_age_c / _max_c, 3) if _max_c > 0 else 0.0
  379|                     _age_pct         = round(_freshness_ratio * 100.0, 1)  # % form for on_expansion_ended
  380| 
  381|                     # retest_distance: how far was price from triggering a retest at expiry?
  382|                     # depth proxy = max retrace seen during this episode (from telemetry tracker)
  383|                     _current_depth_abs   = h.telemetry._expansion_max_depth
  384|                     _retest_ceiling      = h.config.retest_depth_max   # config fraction ceiling
  385|                     _retest_distance_abs = max(0.0, _retest_ceiling - _current_depth_abs)
  386|                     _retest_depth_pct    = (
  387|                         round(_current_depth_abs / _retest_ceiling, 3)
  388|                         if _retest_ceiling > 0 else 0.0
  389|                     )
  390| 
  391|                     emit_integrity_event("EXPANSION_EXPIRED", "WARNING", "crt_engine", {
  392|                         "candidate_id":          f"CAND-{h.state._expansion_entry_idx}",
  393|                         "expansion_age_candles": _exp_age_c,
  394|                         "expansion_age_hours":   round(_age_h, 1),
  395|                         "source":                "shadow" if h.state._came_from_shadow else "normal",
  396|                         "shadow_used":           h.state._came_from_shadow,
  397|                         "would_trade_if_alive":  _would_trade,
  398|                         "freshness_ratio":       _freshness_ratio,     # RC5: 0.20=fresh, 1.20=stale
  399|                         "age_pct_of_threshold":  _age_pct,             # e.g. 400/500 → 80.0%
  400|                         "retest_distance_abs":   round(_retest_distance_abs, 6),  # RC5
  401|                         "retest_depth_pct":      _retest_depth_pct,    # RC5: 0-1+, >1 = would have triggered
  402|                         "score":                 round(_body_ratio, 4),
  403|                         "candle_index":          candle.index,
  404|                     })
  405|                     h.telemetry.on_expansion_ended(
  406|                         candle.index, "EXPIRED",
  407|                         end_ts=candle.timestamp,
  408|                         shadow_used=h.state._came_from_shadow,
  409|                         candidate_age_at_entry=(
  410|                             h.state._expansion_entry_idx - h.state._displacement_entry_idx
  411|                         ),
  412|                         age_pct_of_threshold=_age_pct,
  413|                     )
  414|                     h.sm._transition(
  415|                         h.state, CRTState.EXPIRED, "expansion_ttl_exceeded", candle, h.ev_log
  416|                     )
  417|                     action["action"] = "EXPANSION_EXPIRED"
  418| 
  419|         # ── Phase 3b: EXPIRED branch ──────────────────────────────────────────
  420|         # One-candle soft archive state: the episode label is committed, now reset to RANGE.
  421|         elif s == CRTState.EXPIRED:
  422|             h.sm.reset_to_range(h.state, "expansion_ttl_exceeded", candle, h.ev_log)
  423|             action["action"] = "EXPANSION_TTL_RESET"
  424| 
  425|         transitions = tuple(dict(t) for t in h.state.transition_log[log_start:])
  426|         return ConstructionStep(
  427|             state_before=before.name,
  428|             state_after=h.state.current_state.name,
  429|             transitions=transitions,
  430|             # Only what this step set; an earlier RESET on the same candle is the engine's.
  431|             action=str(action["action"]) if action.get("action") != action_before else "NONE",
  432|             retest_confirmed=retest_confirmed,
  433|         )

### config_layer.crt_transition_ops:shadow_ttl_tick  (src/config_layer/crt_transition_ops.py:152-161)
  152| def shadow_ttl_tick(ttl: int, candle_index: int, created_index: int) -> tuple[int, bool]:
  153|     """One RANGE-bar tick of the pending-displacement TTL. Returns ``(new_ttl, expired_now)``.
  154| 
  155|     The creating bar does not tick (F-068: the [DEADLOCK FIX] fall-through reaches RANGE on the
  156|     same candle). A TTL of 0 never ticks and never expires again.
  157|     """
  158|     if ttl > 0 and candle_index != created_index:
  159|         ttl -= 1
  160|         return ttl, ttl == 0
  161|     return ttl, False

### structure.predicates:swept_high  (src/structure/predicates.py:71-80)
   71| def swept_high(high: float, close: float, h_ref: float) -> bool:
   72|     """Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
   73| 
   74|     Strict on both sides. A bar that merely touches `h_ref`, or that closes exactly at it,
   75|     is NOT a sweep — it has not demonstrated rejection. (The FM-058 feature family makes the
   76|     opposite choice, `close <= ref`; see the module docstring. Different quantity.)
   77| 
   78|     Direction convention: sweeping a HIGH implies SHORT.
   79|     """
   80|     return high > h_ref and close < h_ref

### structure.predicates:swept_low  (src/structure/predicates.py:83-88)
   83| def swept_low(low: float, close: float, l_ref: float) -> bool:
   84|     """Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
   85| 
   86|     Mirror of `swept_high`. Direction convention: sweeping a LOW implies LONG.
   87|     """
   88|     return low < l_ref and close > l_ref

### config_layer.crt_transition_ops:expansion_ttl_exceeded  (src/config_layer/crt_transition_ops.py:176-197)
  176| def expansion_ttl_exceeded(
  177|     *,
  178|     age_candles: int,
  179|     age_hours: Optional[float],
  180|     max_candles: int,
  181|     max_hours: float,
  182|     boundary: str = EXPIRY_GT_ENGINE,
  183| ) -> bool:
  184|     """Has the EXPANSION outlived its TTL? A limit <= 0 is off; ``age_hours`` None skips hours.
  185| 
  186|     ``gt_engine`` (engine, and the combined profile): age > limit.
  187|     ``ge_legacy_research`` (standalone resolver only): age >= limit.
  188|     """
  189|     if boundary not in EXPIRY_BOUNDARIES:
  190|         raise ValueError(f"expansion expiry boundary {boundary!r} not in {sorted(EXPIRY_BOUNDARIES)}")
  191|     if boundary == EXPIRY_GT_ENGINE:
  192|         over = lambda age, limit: age > limit  # noqa: E731
  193|     else:
  194|         over = lambda age, limit: age >= limit  # noqa: E731
  195|     if max_candles > 0 and over(age_candles, max_candles):
  196|         return True
  197|     return max_hours > 0 and age_hours is not None and over(age_hours, max_hours)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- config_layer.crt_engine_v2:RangeDetector.detect_sweep  src/config_layer/crt_engine_v2.py:972  `def detect_sweep(`
- config_layer.crt_engine_v2:StateMachine._trace_guard  src/config_layer/crt_engine_v2.py:1064  `def _trace_guard(self, **kwargs) -> None:`  - Observation-only; never alters control flow. No-op when hooks inactive.
- config_layer.crt_engine_v2:StateMachine.try_range_to_shadow_pending  src/config_layer/crt_engine_v2.py:1149  `def try_range_to_shadow_pending(`  - Transition RANGE→SHADOW_PENDING when a confirming sweep fires while pending memory is active.
- config_layer.crt_engine_v2:TelemetryCollector.on_candidate_opened  src/config_layer/crt_engine_v2.py:673  `def on_candidate_opened(`  - Called when a new SWEEP (or shadow sweep) is detected.
- config_layer.crt_engine_v2:StateMachine.try_range_to_sweep  src/config_layer/crt_engine_v2.py:1137  `def try_range_to_sweep(`
- config_layer.crt_engine_v2:StateMachine.reset_to_range  src/config_layer/crt_engine_v2.py:2022  `def reset_to_range(`
- config_layer.crt_engine_v2:StateMachine.try_shadow_pending_to_expansion  src/config_layer/crt_engine_v2.py:1162  `def try_shadow_pending_to_expansion(`  - Restore prior-window displacement context and collapse SHADOW_PENDING→SWEEP→EXPANSION.
- config_layer.crt_engine_v2:StateMachine.try_sweep_to_displacement  src/config_layer/crt_engine_v2.py:1188  `def try_sweep_to_displacement(`  - [PATCH 2] Sweep age check — invalidate if sweep is too old.
- config_layer.crt_engine_v2:StateMachine.try_displacement_to_expansion  src/config_layer/crt_engine_v2.py:1532  `def try_displacement_to_expansion(`  - [PATCH 3] Strengthened expansion guard.
- config_layer.crt_engine_v2:CRTEngine._expansion_stop_breach  src/config_layer/crt_engine_v2.py:3473  `def _expansion_stop_breach(self, candle: Candle) -> Optional[float]:`  - retest_stop_guard: the stop price when `candle`'s CLOSE has reached it, else None.
TRIVIAL (omitted, <= 4 lines): shadow_direction_matches, _dir_int, sweep_age_exceeded

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.emit[11], ?.record[3]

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


============================== PACKET A-0011 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0011 (tier A) - root config_layer.crt_engine_v2:Candle.body_size
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Candle.body_size -> Candle.wick_size [i] -> Candle.body_ratio [i] -> Candle.is_bullish [i] -> Candle.midpoint [i] -> EngineEvent.to_dict [i] -> RiskScore.final [i] -> Trade.risk_reward_tp1 [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:EngineEvent.to_dict  (src/config_layer/crt_engine_v2.py:174-185)
  174|     def to_dict(self) -> dict:
  175|         return {
  176|             "event":        self.event,
  177|             "timestamp":    self.timestamp.isoformat(),
  178|             "candle_index": self.candle_index,
  179|             "state_from":   self.state_from,
  180|             "state_to":     self.state_to,
  181|             "direction":    self.direction,
  182|             "price":        self.price,
  183|             "reason":       self.reason,
  184|             "metadata":     self.metadata,
  185|         }

### config_layer.crt_engine_v2:RiskScore.final  (src/config_layer/crt_engine_v2.py:217-227)
  217|     def final(self) -> float:
  218|         if self.score_override is not None:
  219|             return self.score_override
  220|         w_sweep, w_breakout, w_retest, w_time = self.weights
  221|         raw = (
  222|             w_sweep * self.sweep_score +
  223|             w_breakout * self.breakout_score +
  224|             w_retest * self.retest_score +
  225|             w_time * self.time_score
  226|         )
  227|         return raw * self.decay_factor
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
TRIVIAL (omitted, <= 4 lines): Candle.body_size, Candle.wick_size, Candle.body_ratio, Candle.is_bullish, Candle.midpoint, Trade.risk_reward_tp1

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


============================== PACKET A-0012 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0012 (tier A) - root config_layer.crt_engine_v2:EventLogger.record
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EventLogger.record -> EventLogger._emit_enveloped -> EventLogger.dump [i] -> TelemetryCollector.flush [i] -> UltronRiskEngine.set_spread [i] -> UltronRiskEngine.resolve_risk_pct [i] -> ExecutionEngine.generate_trade_id [i]
- Called from: config_layer.crt_engine_v2:ExecutionEngine.build_trade, config_layer.crt_engine_v2:UltronRiskEngine.approve
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:EventLogger.record  (src/config_layer/crt_engine_v2.py:335-363)
  335|     def record(
  336|         self,
  337|         event: str,
  338|         candle: Candle,
  339|         state_from: Optional[str] = None,
  340|         state_to:   Optional[str] = None,
  341|         direction:  Optional[str] = None,
  342|         price:      Optional[float] = None,
  343|         reason:     Optional[str] = None,
  344|         metadata:   Optional[dict] = None,
  345|     ) -> EngineEvent:
  346|         ev = EngineEvent(
  347|             event=event,
  348|             timestamp=candle.timestamp,
  349|             candle_index=candle.index,
  350|             state_from=state_from,
  351|             state_to=state_to,
  352|             direction=direction,
  353|             price=price,
  354|             reason=reason,
  355|             metadata=metadata or {},
  356|         )
  357|         self._state.event_log.append(ev)
  358|         self.log.debug(
  359|             f"EVENT | {ev.event} | idx={ev.candle_index} "
  360|             f"{ev.state_from}→{ev.state_to} | {ev.reason}"
  361|         )
  362|         self._emit_enveloped(ev)
  363|         return ev

### config_layer.crt_engine_v2:EventLogger._emit_enveloped  (src/config_layer/crt_engine_v2.py:365-384)
  365|     def _emit_enveloped(self, ev: EngineEvent) -> None:
  366|         """M2 dual-write: emit STATE_TRANSITION events as a canonical envelope to
  367|         logs/crt_transitions.jsonl. Read-only projection of the in-memory EngineEvent —
  368|         state.event_log above stays the source of truth and is never altered. The flat
  369|         payload carries candle ts + candle_index, so the stream is replay-comparable.
  370|         Fail-open: any error is swallowed so the state machine is never disrupted."""
  371|         if not _ENVELOPE_OK or ev.event != "STATE_TRANSITION":
  372|             return
  373|         try:
  374|             env = _make_event_envelope(
  375|                 event_type = _EventType.STATE_TRANSITION.value,
  376|                 instrument = "",
  377|                 source     = "CRTEngine",
  378|                 payload    = ev.to_dict(),
  379|             )
  380|             _CRT_TRANSITIONS_LOG.parent.mkdir(parents=True, exist_ok=True)
  381|             with open(_CRT_TRANSITIONS_LOG, "a", encoding="utf-8") as fh:
  382|                 fh.write(_json.dumps(env) + "\n")
  383|         except Exception as e:  # noqa: BLE001
  384|             self.log.debug(f"CRT transition envelope emit failed: {e}")

### config_layer.crt_engine_v2:TelemetryCollector.flush  (src/config_layer/crt_engine_v2.py:847-922)
  847|     def flush(self) -> list[dict]:
  848|         """Return all telemetry records. Called once at end-of-run."""
  849|         # Phase 3b RC1: use _last_expansion_seen_idx/ts, not _expansion_start_idx.
  850|         # Using start_idx caused open episodes to collapse to zero duration at flush time.
  851|         if self._expansion_active:
  852|             self.on_expansion_ended(
  853|                 self._last_expansion_seen_idx, "RUN_END",
  854|                 end_ts=self._last_expansion_seen_ts,
  855|                 # run end: shadow/age context is not tracked at flush time (recorded as 0/False)
  856|                 shadow_used=False,
  857|                 candidate_age_at_entry=0,
  858|                 age_pct_of_threshold=0.0,
  859|             )
  860|         if self._active_candidate is not None:
  861|             self._close_candidate("RUN_END", self._state_entered_idx)
  862| 
  863|         _dwells = self._expansion_dwells
  864|         _sorted_d = sorted(_dwells) if _dwells else []
  865|         _dwell_stats: dict = {
  866|             "count":   len(_dwells),
  867|             "mean":    round(_statistics.mean(_dwells), 1)    if _dwells else 0,
  868|             "median":  round(_statistics.median(_dwells), 1)  if _dwells else 0,
  869|             "p90":     _sorted_d[int(0.90 * len(_sorted_d))]  if len(_dwells) >= 10 else 0,
  870|             "p99":     _sorted_d[int(0.99 * len(_sorted_d))]  if len(_dwells) >= 10 else 0,  # Phase 3a
  871|             "max":     max(_dwells, default=0),
  872|             # Phase 3a: ended_by_counts — primary Case A/B diagnostic
  873|             "ended_by_counts": {
  874|                 "retest":  sum(1 for r in self._expansion_records if r.get("ended_by") == "retest"),
  875|                 "reset":   sum(1 for r in self._expansion_records if r.get("ended_by") == "reset"),
  876|                 "eof":     sum(1 for r in self._expansion_records if r.get("ended_by") == "eof"),
  877|                 "expired": sum(1 for r in self._expansion_records if r.get("ended_by") == "expired"),
  878|             },
  879|         }
  880| 
  881|         # Phase 3b RC3: UNBOUNDED_STATE — CRITICAL if any episode exceeds max(P95×3, median×25).
  882|         # P99 is self-referential with small N (the anomaly inflates P99, masking itself).
  883|         # P95×3 is stable: normal episodes stay below, the 20k-candle outlier fires reliably.
  884|         if len(_dwells) >= 10:
  885|             _p95    = _sorted_d[int(0.95 * len(_sorted_d))]
  886|             _median = _statistics.median(_dwells)
  887|             _threshold = max(_p95 * 3, _median * 25)
  888|             _unbounded = [d for d in _dwells if d > _threshold]
  889|             if _unbounded:
  890|                 emit_integrity_event(
  891|                     "UNBOUNDED_STATE", "CRITICAL", "crt_engine",
  892|                     {
  893|                         "state":     "EXPANSION",
  894|                         "p95":       _p95,
  895|                         "median":    _median,
  896|                         "threshold": _threshold,
  897|                         "offenders": _unbounded,
  898|                     },
  899|                 )
  900| 
  901|         # NOTE (documented 2026-08-30, not changed -- behavior-preserving): RANGE has two
  902|         # increment sites (this generic path at ~:425 AND the unconditional
  903|         # `on_reset()` bump at :580, which fires even when RANGE is already the current
  904|         # state), while every other state has exactly one. So
  905|         # state_entry_counts["RANGE"] counts "entered-or-re-entered-via-reset", not
  906|         # "distinct RANGE episodes" -- it will read higher than a state-CHANGE-based
  907|         # count (e.g. crt_state_changed in bar_structure_snapshot.py) for RANGE only.
  908|         # Confirmed empirically: XAUUSD Jul-Aug 2026 window, telemetry RANGE=144 vs
  909|         # 83 real before!=after transitions into RANGE (+57 RANGE->RANGE resets, +4
  910|         # warmup residual). Do not "fix" this counter without checking every consumer
  911|         # first -- it would change committed telemetry (F-068-style ledger impact).
  912|         records: list[dict] = [{
  913|             "kind":                  "TRANSITION_COUNTER",
  914|             "state_entry_counts":    dict(self._transition_counts),
  915|             "expansion_dwell_stats": _dwell_stats,
  916|         }]
  917|         records.extend(self._expansion_records)
  918|         records.extend(self._reset_records)
  919|         records.extend(self._candidate_records)
  920|         records.extend(self._decision_records)
  921|         records.extend(self._retest_replay_records)
  922|         return records

### config_layer.crt_engine_v2:UltronRiskEngine.resolve_risk_pct  (src/config_layer/crt_engine_v2.py:2228-2236)
 2228|     def resolve_risk_pct(self, final_score: float) -> float:
 2229|         """
 2230|         [PATCH: Proportional sizing] Map score to position risk %.
 2231|         Plugs directly into Ultron capital governance.
 2232|         """
 2233|         for threshold, pct in sorted(self.config.sizing_bands, reverse=True):
 2234|             if final_score >= threshold:
 2235|                 return pct
 2236|         return 0.0

### config_layer.crt_engine_v2:ExecutionEngine.generate_trade_id  (src/config_layer/crt_engine_v2.py:2559-2574)
 2559|     def generate_trade_id(instrument: str, opened_at, direction: str, entry: float) -> str:
 2560|         """
 2561|         Content-addressed trade ID. Unique across instruments, runs, and machines.
 2562|         Tier-1.1 hardening vs original:
 2563|           • 16 hex chars (was 12) — collision prob 2.7e-12 at 10k trades
 2564|           • Timestamp normalised to second precision — strips tz + microseconds
 2565|           • Entry rounded to 5dp with explicit .5f format — kills float repr drift
 2566|           • UTF-8 encoding — no locale dependency
 2567|         """
 2568|         from datetime import datetime as _dt
 2569|         if isinstance(opened_at, _dt):
 2570|             ts_norm = opened_at.strftime("%Y-%m-%dT%H:%M:%S")
 2571|         else:
 2572|             ts_norm = str(opened_at)[:19]   # "YYYY-MM-DDTHH:MM:SS"
 2573|         raw = f"{instrument}|{ts_norm}|{direction}|{round(entry, 5):.5f}"
 2574|         return "CRT-" + hashlib.md5(raw.encode("utf-8")).hexdigest()[:16]
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
- config_layer.crt_engine_v2:TelemetryCollector.on_expansion_ended  src/config_layer/crt_engine_v2.py:485  `def on_expansion_ended(`  - Emit per-episode EXPANSION_RETRACE_CHECK record when episode terminates.
- config_layer.crt_engine_v2:TelemetryCollector._close_candidate  src/config_layer/crt_engine_v2.py:747  `def _close_candidate(self, death_reason: str, candle_index: int) -> None:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): EventLogger.dump, UltronRiskEngine.set_spread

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


============================== PACKET A-0013 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0013 (tier A) - root config_layer.crt_constructor:CRTConstructor.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TelemetryCollector.on_state_entered -> TelemetryCollector.on_expansion_ended -> TelemetryCollector.on_candidate_opened [i] -> TelemetryCollector._close_candidate -> StateMachine.try_range_to_sweep [i] -> StateMachine.reset_to_range [i] -> TelemetryCollector.on_reset [i] -> StateMachine.try_shadow_pending_to_expansion [i]
- Called from: config_layer.crt_constructor:CRTConstructor.step, config_layer.crt_engine_v2:CRTEngine._begin_confirmation, config_layer.crt_engine_v2:CRTEngine._found_retest_from_resolver, config_layer.crt_engine_v2:CRTEngine._reject_failed_build, config_layer.crt_engine_v2:CRTEngine.process_candle
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:TelemetryCollector.on_state_entered  (src/config_layer/crt_engine_v2.py:441-465)
  441|     def on_state_entered(
  442|         self, state_name: str, candle_index: int,
  443|         candle_ts: Optional[datetime] = None,   # Phase 3a — wall-clock timestamp for age_hours_actual
  444|     ) -> None:
  445|         """Called from StateMachine._transition() on every valid state entry."""
  446|         self._transition_counts[state_name] = (
  447|             self._transition_counts.get(state_name, 0) + 1
  448|         )
  449|         self._state_entered_idx = candle_index
  450|         if state_name == "EXPANSION":
  451|             self._expansion_active         = True
  452|             self._expansion_start_idx      = candle_index
  453|             self._expansion_start_ts       = candle_ts     # Phase 3a
  454|             self._last_expansion_seen_idx  = candle_index  # Phase 3b RC1
  455|             self._last_expansion_seen_ts   = candle_ts     # Phase 3b RC1
  456|             self._expansion_ended_reason   = ""            # Phase 3b RC-Closure: reset per episode
  457|             self._expansion_max_depth      = 0.0
  458|             self._expansion_ceiling_at_max = 0.0
  459|             self._expansion_time_to_max    = 0
  460|         # Update active candidate state list (exclude RANGE / RESOLUTION)
  461|         if (self._active_candidate is not None
  462|                 and state_name not in ("RANGE", "RESOLUTION")
  463|                 and state_name not in self._active_candidate["entered_states"]):
  464|             self._active_candidate["entered_states"].append(state_name)
  465|             self._active_candidate["last_seen_idx"] = candle_index

### config_layer.crt_engine_v2:TelemetryCollector.on_expansion_ended  (src/config_layer/crt_engine_v2.py:485-584)
  485|     def on_expansion_ended(
  486|         self, candle_index: int, reason: str, *,
  487|         end_ts: Optional[datetime],               # Phase 3a — actual candle timestamp at episode end
  488|         shadow_used: bool,                        # Phase 3a — was this a shadow expansion?
  489|         candidate_age_at_entry: int,              # Phase 3a — candles from displacement → expansion
  490|         age_pct_of_threshold: float,              # Phase 3b — age/TTL×100; 0.0 if no TTL active
  491|     ) -> None:
  492|         """Emit per-episode EXPANSION_RETRACE_CHECK record when episode terminates."""
  493|         # Phase 3b RC-Closure: closure priority guard.
  494|         # Map reason to priority bucket. Any reason not in QUALIFIED/EXPIRED/RUN_END → RESET (2).
  495|         _new_prio = self._CLOSURE_PRIORITY.get(
  496|             reason if reason in self._CLOSURE_PRIORITY else "RESET", 0
  497|         )
  498|         if not self._expansion_active:
  499|             # Episode already closed — allow a higher-priority late arrival to patch the record
  500|             _old_prio = self._CLOSURE_PRIORITY.get(
  501|                 self._expansion_ended_reason if self._expansion_ended_reason in self._CLOSURE_PRIORITY
  502|                 else "RESET", 0
  503|             )
  504|             if _new_prio > _old_prio and self._expansion_records:
  505|                 # Patch the most recent record's ended_by and outcome
  506|                 _last = self._expansion_records[-1]
  507|                 _last["ended_by"] = (
  508|                     "retest"  if reason == "QUALIFIED"
  509|                     else "eof"      if reason == "RUN_END"
  510|                     else "expired"  if reason == "EXPIRED"
  511|                     else "reset"
  512|                 )
  513|                 _last["outcome"] = (
  514|                     "QUALIFIED"    if reason == "QUALIFIED"
  515|                     else "RUN_END"      if reason == "RUN_END"
  516|                     else "EXPIRED"      if reason == "EXPIRED"
  517|                     else "INTERRUPTED"
  518|                 )
  519|                 self._expansion_ended_reason = reason
  520|             return
  521|         self._expansion_active = False
  522|         self._expansion_ended_reason = reason  # Phase 3b RC-Closure: record winning reason
  523|         dwell = candle_index - self._expansion_start_idx
  524|         self._expansion_dwells.append(dwell)
  525| 
  526|         # Phase 3a: ended_by taxonomy (key diagnostic for Case A vs Case B)
  527|         _ended_by = (
  528|             "retest"   if reason == "QUALIFIED"
  529|             else "eof"      if reason == "RUN_END"
  530|             else "expired"  if reason == "EXPIRED"
  531|             else "reset"
  532|         )
  533| 
  534|         # Phase 3a: dual age_hours — actual from timestamps, estimated from bars x minutes-per-bar
  535|         _age_estimated: float = round(dwell * self.bar_minutes / 60, 2)
  536|         _age_actual: Optional[float] = None
  537|         if self._expansion_start_ts is not None and end_ts is not None:
  538|             _age_actual = round(
  539|                 (end_ts - self._expansion_start_ts).total_seconds() / 3600.0, 2
  540|             )
  541| 
  542|         # Phase 3b RC2: emit CLOCK_DRIFT — INFO if >10%, WARNING if >25%.
  543|         # 5% was too aggressive: markets have gaps, DST, and exchange timestamp variance.
  544|         if _age_actual is not None and _age_estimated > 0:
  545|             _drift_pct = abs(_age_actual - _age_estimated) / _age_estimated
  546|             if _drift_pct > 0.10:
  547|                 _drift_severity = "WARNING" if _drift_pct > 0.25 else "INFO"
  548|                 emit_integrity_event(
  549|                     "CLOCK_DRIFT", _drift_severity, "crt_engine",
  550|                     {
  551|                         "age_hours_actual":    _age_actual,
  552|                         "age_hours_estimated": _age_estimated,
  553|                         "drift_pct":           round(_drift_pct * 100, 1),
  554|                         "candle_index":        candle_index,
  555|                     },
  556|                 )
  557| 
  558|         outcome = (
  559|             "QUALIFIED"    if reason == "QUALIFIED"
  560|             else "RUN_END"      if reason == "RUN_END"
  561|             else "EXPIRED"      if reason == "EXPIRED"
  562|             else "RESET_HTF"    if "HTF" in reason
  563|             else "RESET_RETRACE"    if "retrace" in reason.lower()
  564|             else "RESET_EXTENSION"  if "extension" in reason.lower()
  565|             else "RESET_OTHER"
  566|         )
  567|         self._expansion_records.append({
  568|             "kind":                        "EXPANSION_RETRACE_CHECK",
  569|             "episode_start_idx":           self._expansion_start_idx,
  570|             "episode_end_idx":             candle_index,
  571|             "duration_candles":            dwell,
  572|             "age_hours_actual":            _age_actual,          # Phase 3a — None if timestamps absent
  573|             "age_hours_estimated":         _age_estimated,       # Phase 3a — M15 approximation
  574|             "ended_by":                    _ended_by,            # Phase 3a
  575|             "shadow_used":                 shadow_used,          # Phase 3a
  576|             "candidate_age_at_entry":      candidate_age_at_entry,  # Phase 3a
  577|             "max_retrace_depth_abs":       self._expansion_max_depth,
  578|             "ceiling_at_max":              self._expansion_ceiling_at_max,
  579|             "time_to_max_retrace_candles": self._expansion_time_to_max,
  580|             "age_pct_of_threshold":        age_pct_of_threshold,         # Phase 3b — 0.0 if no TTL active
  581|             "freshness_ratio":             round(age_pct_of_threshold / 100.0, 3),  # Phase 3b RC5
  582|             "qualified":                   outcome == "QUALIFIED",
  583|             "outcome":                     outcome,
  584|         })

### config_layer.crt_engine_v2:TelemetryCollector.on_candidate_opened  (src/config_layer/crt_engine_v2.py:673-696)
  673|     def on_candidate_opened(
  674|         self, candidate_id: str, candle_index: int, ts: str, *,
  675|         shadow: bool,
  676|     ) -> None:
  677|         """Called when a new SWEEP (or shadow sweep) is detected."""
  678|         if self._active_candidate is not None:
  679|             self._close_candidate("RUN_OVERLAP", candle_index)
  680|         self._active_candidate = {
  681|             "candidate_id":     candidate_id,
  682|             "first_seen_idx":   candle_index,
  683|             "first_seen_ts":    ts,
  684|             "last_seen_idx":    candle_index,
  685|             "entered_states":   ["SWEEP"],
  686|             "max_score_seen":   0.0,
  687|             "shadow_used":      shadow,
  688|             "score_at_approval": None,
  689|             "death_reason":     None,
  690|             # Declared at birth so the lifecycle record reads every field strictly (EPIC-84);
  691|             # overwritten on ACCEPTED. Empty/0.0/None = "not accepted", same values as before.
  692|             "shadow_context":         {},
  693|             "shadow_displacement_br": 0.0,
  694|             "trade_id":               None,
  695|             "bar_ts":                 None,
  696|         }

### config_layer.crt_engine_v2:TelemetryCollector._close_candidate  (src/config_layer/crt_engine_v2.py:747-768)
  747|     def _close_candidate(self, death_reason: str, candle_index: int) -> None:
  748|         if self._active_candidate is None:
  749|             return
  750|         c = self._active_candidate
  751|         self._candidate_records.append({
  752|             "kind":              "CANDIDATE_LIFECYCLE",
  753|             "candidate_id":      c["candidate_id"],
  754|             "first_seen_idx":    c["first_seen_idx"],
  755|             "first_seen_ts":     c["first_seen_ts"],
  756|             "last_seen_idx":     candle_index,
  757|             "age_candles":       candle_index - c["first_seen_idx"],
  758|             "entered_states":    c["entered_states"],
  759|             "max_score_seen":    c["max_score_seen"],
  760|             "shadow_used":          c["shadow_used"],
  761|             "score_at_approval":    c["score_at_approval"],    # None if not accepted
  762|             "shadow_context":       c["shadow_context"],       # Phase 4b — age/penalty/alignment
  763|             "shadow_displacement_br": c["shadow_displacement_br"],  # Phase 4b
  764|             "trade_id":             c["trade_id"],        # Phase 3 — only non-None when ACCEPTED
  765|             "bar_ts":               c["bar_ts"],          # Phase 3 — bar-open clock (ACCEPTED)
  766|             "death_reason":         death_reason,
  767|         })
  768|         self._active_candidate = None

### config_layer.crt_engine_v2:StateMachine.try_range_to_sweep  (src/config_layer/crt_engine_v2.py:1137-1147)
 1137|     def try_range_to_sweep(
 1138|         self, state: EngineState, sweep: SweepEvent,
 1139|         ev_logger: Optional[EventLogger] = None
 1140|     ) -> bool:
 1141|         state.sweep_event = sweep
 1142|         state.direction   = sweep.direction
 1143|         return self._transition(
 1144|             state, CRTState.SWEEP,
 1145|             f"Sweep @ {sweep.price:.5f} idx={sweep.candle_index}",
 1146|             sweep.candle, ev_logger,
 1147|         )

### config_layer.crt_engine_v2:StateMachine.reset_to_range  (src/config_layer/crt_engine_v2.py:2022-2112)
 2022|     def reset_to_range(
 2023|         self, state: EngineState, reason: str,
 2024|         candle: Optional[Candle] = None,
 2025|         ev_logger: Optional[EventLogger] = None,
 2026|     ) -> None:
 2027|         self.log.info(f"RESET → RANGE | {reason}")
 2028|         state.transition_log.append({"from": state.current_state.name, "to": "RANGE", "reason": reason})
 2029| 
 2030|         # [TELEMETRY] Reset attribution + expansion/candidate closure
 2031|         if self.telemetry and candle:
 2032|             _disp_age = (
 2033|                 candle.index - state._displacement_entry_idx
 2034|                 if state.current_state == CRTState.DISPLACEMENT
 2035|                 else 0
 2036|             )
 2037|             _ema_aligned = (
 2038|                 (state.ema_fast_val > state.ema_slow_val) == (state.direction.value == "LONG")
 2039|                 if state.direction.value in ("LONG", "SHORT") else False
 2040|             )
 2041|             _dir_con = (
 2042|                 (candle.close > candle.open) == (state.direction.value == "LONG")
 2043|                 if state.direction.value in ("LONG", "SHORT") else False
 2044|             )
 2045|             self.telemetry.on_reset(
 2046|                 state.current_state.name, reason, candle.index,
 2047|                 displacement_age_candles=_disp_age,
 2048|                 ema_aligned=_ema_aligned,
 2049|                 remaining_htf_candles=state.htf_remaining_candles,
 2050|                 htf_window_candles=state.htf_window_candles,   # CH-timeframe-ssot-v2
 2051|                 direction_consistent=_dir_con,
 2052|                 candle_ts=candle.timestamp,                              # Phase 3a
 2053|                 shadow_used=state._came_from_shadow,                     # Phase 3a
 2054|                 candidate_age_at_entry=(                                 # Phase 3a
 2055|                     state._expansion_entry_idx - state._displacement_entry_idx
 2056|                     if state.current_state == CRTState.EXPANSION else 0
 2057|                 ),
 2058|             )
 2059| 
 2060|         if ev_logger and candle:
 2061|             ev_logger.record(
 2062|                 "RESET", candle,
 2063|                 state_from=state.current_state.name,
 2064|                 state_to="RANGE",
 2065|                 reason=reason,
 2066|             )
 2067| 
 2068|         # [Phase 1] Create pending displacement memory before clearing, if appropriate
 2069|         _create_shadow = (
 2070|             state.current_state == CRTState.DISPLACEMENT
 2071|             and state.displacement_candle is not None
 2072|             and "HTF" in reason
 2073|         )
 2074|         if _create_shadow:
 2075|             state.pending_displacement_candle        = state.displacement_candle
 2076|             state.pending_displacement_dir           = state.direction
 2077|             state.pending_displacement_ttl           = self.config.pending_displacement_ttl_candles
 2078|             state.pending_displacement_source_htf    = (
 2079|                 state.active_range.htf_candle_id if state.active_range else ""
 2080|             )
 2081|             state.pending_displacement_formed_idx    = state._displacement_entry_idx
 2082|             state.pending_displacement_age_at_reset  = (
 2083|                 candle.index - state._displacement_entry_idx if candle else 0
 2084|             )
 2085|             state.pending_displacement_reason_created = reason
 2086|             # Record the creating bar so the RANGE-branch countdown (process_candle) can
 2087|             # skip it — the [DEADLOCK FIX] fall-through means that branch runs THIS same
 2088|             # candle, right after this assignment.
 2089|             state.pending_displacement_created_idx = (
 2090|                 candle.index if candle else state.current_candle_index
 2091|             )
 2092|         elif state.pending_displacement_ttl > 0 and not _create_shadow:
 2093|             # Non-HTF reset (retrace, extension, session) expires any existing shadow memory
 2094|             state.pending_displacement_candle  = None
 2095|             state.pending_displacement_ttl     = 0
 2096|             state.pending_displacement_dir     = Direction.NONE
 2097|             state.pending_displacement_created_idx = 0
 2098| 
 2099|         state.current_state        = CRTState.RANGE
 2100|         state.sweep_event          = None
 2101|         state.displacement_candle  = None
 2102|         state.retest_candle        = None
 2103|         state.retest_candle_index  = 0
 2104|         state.risk_score           = None
 2105|         state.direction            = Direction.NONE
 2106|         state.cached_features      = None   # [CACHE] invalidate on reset
 2107|         state.evaluating_soft_conf = False  # clear soft conf window on every reset
 2108|         state.soft_conf_candles    = 0
 2109|         state._came_from_shadow      = False  # [Phase 2b] clear shadow flag on reset
 2110|         state._expansion_entry_idx   = 0      # [Phase 3a] clear expansion entry tracker
 2111|         state._expansion_entry_ts    = None   # [Phase 3b] clear hour-based TTL anchor
 2112|         state._shadow_htf_alignment  = None   # [Phase 4b] clear HTF alignment signal

### config_layer.crt_engine_v2:TelemetryCollector.on_reset  (src/config_layer/crt_engine_v2.py:588-669)
  588|     def on_reset(
  589|         self, from_state: str, reason: str, candle_index: int, *,
  590|         displacement_age_candles: int,
  591|         ema_aligned: bool,
  592|         remaining_htf_candles: int,
  593|         direction_consistent: bool,
  594|         candle_ts: Optional[datetime],              # Phase 3a — for age_hours_actual
  595|         shadow_used: bool,                          # Phase 3a — was expansion shadow-sourced?
  596|         candidate_age_at_entry: int,                # Phase 3a — candles from displacement → expansion
  597|         htf_window_candles: int = 0,                # CH-timeframe-ssot-v2: window length in bars; 0 = not supplied
  598|     ) -> None:
  599|         """Called from StateMachine.reset_to_range() before state changes."""
  600|         state_age = candle_index - self._state_entered_idx
  601|         self._state_entered_idx = candle_index  # RANGE entry time
  602|         self._transition_counts["RANGE"] = (
  603|             self._transition_counts.get("RANGE", 0) + 1
  604|         )
  605|         # Compute expansion probability score for DISPLACEMENT+HTF resets.
  606|         # CH-timeframe-ssot-v2: the remaining-position term is read OUT OF THE HTF WINDOW (it was a hard-coded 4,
  607|         # right for a 4-bar window but saturating for the active 16-bar one). Callers that do not supply the
  608|         # window keep the legacy 4 and are warned once.
  609|         if htf_window_candles > 0:
  610|             _htf_window = htf_window_candles
  611|         else:
  612|             _htf_window = 4
  613|             if not getattr(self, "_warned_no_htf_window", False):
  614|                 self._warned_no_htf_window = True
  615|                 logging.getLogger("CRT.Telemetry").warning(
  616|                     "would_expand_score: htf_window_candles not supplied by the caller; using the legacy window of 4. "
  617|                     "Set engine.state.htf_window_candles next to htf_remaining_candles.")
  618|         _would_expand_score = 0.0
  619|         if from_state == "DISPLACEMENT" and "HTF" in reason:
  620|             _would_expand_score = (
  621|                 min(displacement_age_candles / 3, 1.0) * 0.30
  622|                 + (0.30 if ema_aligned else 0.0)
  623|                 + (0.25 if direction_consistent else 0.0)
  624|                 + min(remaining_htf_candles / _htf_window, 1.0) * 0.15
  625|             )
  626|         self._reset_records.append({
  627|             "kind":                  "RESET_ATTRIBUTED",
  628|             "candle_index":          candle_index,
  629|             "from_state":            from_state,
  630|             "to_state":              "RANGE",
  631|             "reason":                reason,
  632|             "state_age_candles":     state_age,
  633|             "candidate_id":          (
  634|                 self._active_candidate["candidate_id"]
  635|                 if self._active_candidate else None
  636|             ),
  637|             "htf_window_position":   (
  638|                 self._active_candidate.get("disp_htf_pos")
  639|                 if self._active_candidate else None
  640|             ),
  641|             "would_expand_score":    round(_would_expand_score, 4),
  642|             "would_expand_threshold": 0.55,
  643|             "would_expand":          _would_expand_score >= 0.55,
  644|         })
  645|         # Close expansion episode if it was active (pass Phase 3a context for rich records)
  646|         if from_state == "EXPANSION":
  647|             self.on_expansion_ended(
  648|                 candle_index, reason,
  649|                 end_ts=candle_ts,
  650|                 shadow_used=shadow_used,
  651|                 candidate_age_at_entry=candidate_age_at_entry,
  652|                 age_pct_of_threshold=0.0,   # reset path: no TTL age measured here
  653|             )
  654|         # Classify and close active candidate
  655|         if self._active_candidate is not None:
  656|             death = (
  657|                 "RESET_HTF"        if "HTF" in reason
  658|                 else "RESET_RETRACE"   if "retrace" in reason.lower()
  659|                 else "RESET_EXTENSION" if "extension" in reason.lower()
  660|                 else "SWEEP_EXPIRED"   if "expired" in reason.lower() or "Sweep expired" in reason
  661|                 else "SOFT_CONF_TIMEOUT" if ("confirmation" in reason.lower()
  662|                                               or "timeout" in reason.lower())
  663|                 else "FILTER_REJECTED" if any(k in reason for k in
  664|                                                ("discount zone", "premium zone", "off_session"))
  665|                 else "STOP_BREACHED"   if "stop_breached" in reason      # [entry-chain 2026-10-01]
  666|                 else "BUILD_REJECTED"  if "trade_build_rejected" in reason  # [entry-chain 2026-10-01]
  667|                 else "RESET_OTHER"
  668|             )
  669|             self._close_candidate(death, candle_index)

### config_layer.crt_engine_v2:StateMachine.try_shadow_pending_to_expansion  (src/config_layer/crt_engine_v2.py:1162-1186)
 1162|     def try_shadow_pending_to_expansion(
 1163|         self, state: EngineState, candle: Candle,
 1164|         ev_logger: Optional[EventLogger] = None
 1165|     ) -> bool:
 1166|         """Restore prior-window displacement context and collapse SHADOW_PENDING→SWEEP→EXPANSION.
 1167| 
 1168|         Bypasses the body_ratio / ATR displacement strength check because displacement
 1169|         was already validated in the previous HTF window.  The confirming sweep in the
 1170|         new window is sufficient evidence that the move is continuing.
 1171|         """
 1172|         state.displacement_candle = state.pending_displacement_candle
 1173|         state.direction           = state.pending_displacement_dir
 1174|         # Two-step transition for full audit trail
 1175|         ok_sweep = self._transition(
 1176|             state, CRTState.SWEEP,
 1177|             f"Shadow: prior-window displacement restored from idx={state.pending_displacement_formed_idx}",
 1178|             candle, ev_logger,
 1179|         )
 1180|         if not ok_sweep:
 1181|             return False
 1182|         return self._transition(
 1183|             state, CRTState.EXPANSION,
 1184|             "Shadow resume: displacement carried from prior HTF window — strength check skipped",
 1185|             candle, ev_logger,
 1186|         )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.crt_engine_v2:StateMachine._transition  src/config_layer/crt_engine_v2.py:1075  `def _transition(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3]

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


============================== PACKET A-0014 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0014 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TelemetryCollector.on_candidate_accepted -> EngineState.update_emas [i] -> ResetLogic.should_reset [i] -> evaluate_setup_reset -> ExecutionEngine.close_structural [i] -> ExecutionEngine.update_trade [i] -> ExecutionEngine.close_timeout [i] -> StateMachine.try_execution_to_resolution [i]
- Called from: config_layer.crt_engine_v2:CRTEngine._record_accepted, config_layer.crt_engine_v2:CRTEngine.process_candle
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:TelemetryCollector.on_candidate_accepted  (src/config_layer/crt_engine_v2.py:715-745)
  715|     def on_candidate_accepted(
  716|         self,
  717|         candle_index:          int,
  718|         *,
  719|         score_at_approval:     float,
  720|         candle_ts:             Optional[datetime],   # Phase 3 — bar-open clock (ACCEPTED)
  721|         trade_id:              Optional[str],        # Phase 3 — Option-A row trade_id
  722|         shadow_context:        dict,                 # Phase 4b ({} when not shadow-sourced)
  723|         shadow_displacement_br: float,               # Phase 4b — body_ratio of pending disp candle
  724|     ) -> Optional[str]:
  725|         """Called when TRADE_OPENED fires — candidate lifecycle ends as ACCEPTED.
  726| 
  727|         Phase 3 additive fields: ``candle_ts`` (bar-open clock, so the ACCEPTED row resolves to
  728|         the frozen PK) and ``trade_id`` (the engine's Option-A CRT-{seq} row id, so the
  729|         lifecycle record joins to trades.csv and L8 without a lookup). Returns the closed
  730|         candidate_id so the runner can stamp it on the trade row (trades.csv.candidate_id ->
  731|         lifecycle bidirectional closure, chain invariants 4/5).
  732|         """
  733|         if self._active_candidate is not None:
  734|             self._active_candidate["score_at_approval"]      = score_at_approval
  735|             self._active_candidate["shadow_context"]         = shadow_context          # Phase 4b
  736|             self._active_candidate["shadow_displacement_br"] = shadow_displacement_br  # Phase 4b
  737|             self._active_candidate["trade_id"]               = trade_id
  738|             self._active_candidate["bar_ts"]                 = (
  739|                 candle_ts.isoformat() if candle_ts is not None else None
  740|             )
  741|             cid = self._active_candidate["candidate_id"]
  742|         else:
  743|             cid = None
  744|         self._close_candidate("ACCEPTED", candle_index)
  745|         return cid

### config_layer.crt_engine_v2:EngineState.update_emas  (src/config_layer/crt_engine_v2.py:306-314)
  306|     def update_emas(self, close: float, *, fast: int, slow: int) -> None:
  307|         """Standard EMA update. α = 2/(N+1). Seeds from first close."""
  308|         if self.ema_fast_val == 0.0:
  309|             self.ema_fast_val = self.ema_slow_val = close
  310|             return
  311|         alpha_f = 2.0 / (fast + 1)
  312|         alpha_s = 2.0 / (slow + 1)
  313|         self.ema_fast_val = close * alpha_f + self.ema_fast_val * (1.0 - alpha_f)
  314|         self.ema_slow_val = close * alpha_s + self.ema_slow_val * (1.0 - alpha_s)

### config_layer.crt_engine_v2:ResetLogic.should_reset  (src/config_layer/crt_engine_v2.py:2923-2961)
 2923|     def should_reset(
 2924|         self,
 2925|         state: EngineState,
 2926|         current_candle: Candle,
 2927|         current_htf_id: str,
 2928|     ) -> tuple[bool, str]:
 2929|         # The rule is config_layer.crt_transition_ops.evaluate_setup_reset (B1), in this order:
 2930|         #   * no active range -> no reset
 2931|         #   * [Phase-A.3] a live trade (OPEN/TP1) -> no reset; SL/TP/TTL decide the exit
 2932|         #   * HTF reset CLOCK flipped (HTFBuilder tag on the M15 structural range):
 2933|         #       EXPANSION / RETEST -> no reset at all. INTENDED (user decision 2026-10-01,
 2934|         #       "protect from all"). SIDE EFFECT: this precedes the retrace / 1.618 extension
 2935|         #       rules, so after a flip those two stop applying for the rest of the setup's life;
 2936|         #       only a RETEST or the expansion TTL ends it, and a setup already closed through its
 2937|         #       stop stays alive unless setup.retest_stop_guard is on (_expansion_stop_breach).
 2938|         #       K23's F1 (retrace_reset_pct) therefore acts on EXPANSION only before the flip.
 2939|         #       SWEEP -> no reset when htf_reset_exempt_sweep ([K23 F4]); else reset.
 2940|         #   * otherwise retrace (against direction; NONE skips) then 1.618 extension
 2941|         #     (config_layer.reset_geometry, shared with CRTStateResolver).
 2942|         rng = state.active_range
 2943|         trade = state.active_trade
 2944|         disp = state.displacement_candle
 2945|         sweep = state.sweep_event
 2946|         return evaluate_setup_reset(
 2947|             has_active_range=rng is not None,
 2948|             trade_live=bool(trade) and trade.status in ("OPEN", "TP1"),
 2949|             state_name=state.current_state.name,
 2950|             current_clock_id=current_htf_id,
 2951|             range_clock_id=rng.clock_id if rng is not None else "",
 2952|             htf_reset_exempt_sweep=self.htf_reset_exempt_sweep,
 2953|             direction=(1 if state.direction == Direction.LONG
 2954|                        else -1 if state.direction == Direction.SHORT else 0),
 2955|             close=current_candle.close,
 2956|             disp_open=disp.open if disp is not None else None,
 2957|             disp_close=disp.close if disp is not None else None,
 2958|             sweep_price=sweep.price if sweep is not None else None,
 2959|             retrace_reset_pct=self.config.retrace_reset_pct,
 2960|             extension_reset_fib=self.config.extension_reset_fib,
 2961|         )

### config_layer.crt_transition_ops:evaluate_setup_reset  (src/config_layer/crt_transition_ops.py:110-147)
  110| def evaluate_setup_reset(
  111|     *,
  112|     has_active_range: bool,
  113|     trade_live: bool,
  114|     state_name: str,
  115|     current_clock_id: str,
  116|     range_clock_id: str,
  117|     htf_reset_exempt_sweep: bool,
  118|     direction: int,
  119|     close: float,
  120|     disp_open: Optional[float],
  121|     disp_close: Optional[float],
  122|     sweep_price: Optional[float],
  123|     retrace_reset_pct: float,
  124|     extension_reset_fib: float,
  125| ) -> tuple[bool, str]:
  126|     """``ResetLogic.should_reset`` as a pure rule. Returns ``(reset, reason)``.
  127| 
  128|     Order: no range -> no reset; a live trade (OPEN/TP1) -> no reset; HTF clock flipped ->
  129|     EXPANSION/RETEST protected from EVERY reset (including the two below), SWEEP protected when
  130|     ``htf_reset_exempt_sweep``, otherwise reset; same clock -> retrace then 1.618 extension
  131|     (``reset_geometry``).
  132|     """
  133|     if not has_active_range:
  134|         return False, ""
  135|     if trade_live:
  136|         return False, ""
  137|     if current_clock_id != range_clock_id:
  138|         if state_name in HTF_PROTECTED_STATES:
  139|             return False, ""
  140|         if htf_reset_exempt_sweep and state_name == "SWEEP":
  141|             return False, ""
  142|         return True, f"HTF changed: {range_clock_id} → {current_clock_id}"
  143|     return evaluate_retrace_extension(
  144|         direction=direction, close=close, disp_open=disp_open, disp_close=disp_close,
  145|         sweep_price=sweep_price, retrace_reset_pct=retrace_reset_pct,
  146|         extension_reset_fib=extension_reset_fib,
  147|     )

### config_layer.crt_engine_v2:ExecutionEngine.close_structural  (src/config_layer/crt_engine_v2.py:2833-2857)
 2833|     def close_structural(self, trade: Trade, exit_price: float) -> str:
 2834|         """[SEM-021] Terminate a trade whose founding displacement has been negated.
 2835| 
 2836|         Books at `exit_price` (the bar CLOSE), never at the displacement origin -- booking at
 2837|         the origin would assume a fill at a level the bar may never have offered after the
 2838|         trigger became knowable, which is lookahead wearing a structural argument.
 2839| 
 2840|         When the trade already reached TP1 the partial is KEPT and only the runner is
 2841|         terminated, so this preempts the SEM-017 half-way trail without discarding a fill that
 2842|         genuinely happened.
 2843|         """
 2844|         if trade.status not in ("OPEN", "TP1"):
 2845|             return "UNCHANGED"
 2846|         pnl_direction = 1 if trade.direction == Direction.LONG else -1
 2847|         if trade.status == "TP1":
 2848|             runner_pnl = 0.5 * pnl_direction * (exit_price - trade.entry_price)
 2849|             trade.pnl = trade.partial_pnl + runner_pnl
 2850|         else:
 2851|             trade.pnl = pnl_direction * (exit_price - trade.entry_price)
 2852|         trade.status = "STOPPED_STRUCTURAL"
 2853|         self.log.info(
 2854|             f"Trade STRUCTURAL KILL | {trade.id} | close={exit_price:.5f} "
 2855|             f"origin={trade.displacement_origin} PnL={trade.pnl:.5f}"
 2856|         )
 2857|         return "STOPPED_STRUCTURAL"

### config_layer.crt_engine_v2:ExecutionEngine.update_trade  (src/config_layer/crt_engine_v2.py:2772-2831)
 2772|     def update_trade(self, trade: Trade, current_price: float) -> str:
 2773|         """
 2774|         [P2] Partial close + break-even shift logic.
 2775|         TP1: close 50% of position, lock remaining at breakeven.
 2776|         TP2: close remaining 50% runner.
 2777|         SL after TP1: runner stopped at entry (breakeven) — no further loss.
 2778|         """
 2779|         if trade.status not in ("OPEN", "TP1"):
 2780|             return "UNCHANGED"
 2781| 
 2782|         is_long       = trade.direction == Direction.LONG
 2783|         pnl_direction = 1 if is_long else -1
 2784| 
 2785|         hit_sl  = current_price <= trade.sl_price  if is_long else current_price >= trade.sl_price
 2786|         hit_tp1 = current_price >= trade.tp1_price if is_long else current_price <= trade.tp1_price
 2787|         hit_tp2 = current_price >= trade.tp2_price if is_long else current_price <= trade.tp2_price
 2788| 
 2789|         # ── Priority order: TP2 > SL > TP1 (all on same candle, TP2 wins) ──
 2790| 
 2791|         if hit_tp2 and trade.status == "TP1":
 2792|             # Runner (50%) reaches full target
 2793|             runner_pnl   = 0.5 * pnl_direction * (trade.tp2_price - trade.entry_price)
 2794|             trade.pnl    = trade.partial_pnl + runner_pnl
 2795|             trade.status = "TP2"
 2796|             self.log.info(
 2797|                 f"Trade TP2 HIT | {trade.id} | "
 2798|                 f"partial={trade.partial_pnl:.5f} runner={runner_pnl:.5f} total={trade.pnl:.5f}"
 2799|             )
 2800|             return "TP2"
 2801| 
 2802|         if hit_sl:
 2803|             if trade.status == "TP1":
 2804|                 # [P2] Runner stopped at breakeven — SL was moved to entry after TP1
 2805|                 # No additional loss on the runner; only partial_pnl counts
 2806|                 trade.pnl    = trade.partial_pnl   # 0 on the runner (BE hit)
 2807|                 trade.status = "STOPPED"
 2808|                 self.log.info(
 2809|                     f"Trade BE HIT | {trade.id} | "
 2810|                     f"runner stopped at entry, partial locked: {trade.partial_pnl:.5f}"
 2811|                 )
 2812|             else:
 2813|                 # Full loss before TP1
 2814|                 trade.pnl    = pnl_direction * (trade.sl_price - trade.entry_price)
 2815|                 trade.status = "STOPPED"
 2816|                 self.log.info(f"Trade STOPPED | {trade.id} | PnL={trade.pnl:.5f}")
 2817|             return "STOPPED"
 2818| 
 2819|         if hit_tp1 and trade.status == "OPEN":
 2820|             # [P2] Partial close: book 50% of the TP1 move
 2821|             trade.partial_pnl = 0.5 * pnl_direction * (trade.tp1_price - trade.entry_price)
 2822|             trade.pnl         = trade.partial_pnl
 2823|             # [Phase-A.2] Half-way trail-SL on the runner: locks in 0.5R minimum
 2824|             # instead of plain breakeven. SL = entry + 0.5 * (TP1 − entry).
 2825|             trade.sl_price    = trade.entry_price + 0.5 * (trade.tp1_price - trade.entry_price)
 2826|             trade.status      = "TP1"
 2827|             self.log.info(
 2828|                 f"Trade TP1 HIT | {trade.id} | "
 2829|                 f"partial_pnl={trade.partial_pnl:.5f} SL→trail={trade.sl_price:.5f}"
 2830|             )
 2831|             return "TP1"

### config_layer.crt_engine_v2:ExecutionEngine.close_timeout  (src/config_layer/crt_engine_v2.py:2859-2882)
 2859|     def close_timeout(self, trade: Trade, exit_price: float) -> str:
 2860|         """[STORY-83.11 §6] Terminate a trade whose `trade_ttl_candles` window has elapsed.
 2861| 
 2862|         Books at `exit_price` — the bar CLOSE (§10 Q3c: TIMEOUT_MARK_TO_CLOSE is the default;
 2863|         `TIMEOUT_TRAIL` is a declared non-default that this method does not implement — a
 2864|         caller wanting it passes a different `exit_price`, this method's contract is just
 2865|         "book at whatever price the caller resolved").
 2866| 
 2867|         Mirrors `close_structural`'s TP1-partial accounting exactly: a runner that already
 2868|         banked its TP1 partial keeps it, and only the still-open leg is closed here.
 2869|         """
 2870|         if trade.status not in ("OPEN", "TP1"):
 2871|             return "UNCHANGED"
 2872|         pnl_direction = 1 if trade.direction == Direction.LONG else -1
 2873|         if trade.status == "TP1":
 2874|             runner_pnl = 0.5 * pnl_direction * (exit_price - trade.entry_price)
 2875|             trade.pnl = trade.partial_pnl + runner_pnl
 2876|         else:
 2877|             trade.pnl = pnl_direction * (exit_price - trade.entry_price)
 2878|         trade.status = "TIMEOUT"
 2879|         self.log.info(
 2880|             f"Trade TIMEOUT | {trade.id} | close={exit_price:.5f} PnL={trade.pnl:.5f}"
 2881|         )
 2882|         return "TIMEOUT"

### config_layer.crt_engine_v2:StateMachine.try_execution_to_resolution  (src/config_layer/crt_engine_v2.py:2015-2020)
 2015|     def try_execution_to_resolution(
 2016|         self, state: EngineState, reason: str,
 2017|         candle: Optional[Candle] = None,
 2018|         ev_logger: Optional[EventLogger] = None,
 2019|     ) -> bool:
 2020|         return self._transition(state, CRTState.RESOLUTION, reason, candle, ev_logger)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:TelemetryCollector._close_candidate  src/config_layer/crt_engine_v2.py:747  `def _close_candidate(self, death_reason: str, candle_index: int) -> None:`
- config_layer.reset_geometry:evaluate_retrace_extension  src/config_layer/reset_geometry.py:25  `def evaluate_retrace_extension(`  - Return ``(reset, reason)``. ``direction``: +1 LONG, -1 SHORT, 0 NONE.
- config_layer.crt_engine_v2:StateMachine._transition  src/config_layer/crt_engine_v2.py:1075  `def _transition(`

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


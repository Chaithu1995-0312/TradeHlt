
============================== PACKET C-0137 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0137 (tier C) - root msip.shadow_emitter:observe_crt_state
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): observe_crt_state -> emit_jsonl [i] -> stable_json_bytes [i]
- Called from: scripts.analysis.run_msip_shadow:main, scripts.research.run_h_msip_001:build_panel

CODE (only these functions are under review; STUBS are context only)
### msip.shadow_emitter:observe_crt_state  (src/msip/shadow_emitter.py:43-58)
   43| def observe_crt_state(snapshot: Mapping[str, Any]) -> CrtPhaseObservation:
   44|     """Pure read of a CRT observation snapshot — must not mutate anything."""
   45|     if not snapshot:
   46|         return CrtPhaseObservation(crt_state=None, observed=False, bar_index=None)
   47|     state = snapshot.get("crt_state")
   48|     if state is None:
   49|         state = snapshot.get("state")
   50|     observed = bool(snapshot.get("observed", state is not None))
   51|     bar_index = snapshot.get("bar_index")
   52|     if bar_index is not None:
   53|         bar_index = int(bar_index)
   54|     return CrtPhaseObservation(
   55|         crt_state=str(state) if state is not None else None,
   56|         observed=observed,
   57|         bar_index=bar_index,
   58|     )

### msip.shadow_emitter:emit_jsonl  (src/msip/shadow_emitter.py:285-291)
  285| def emit_jsonl(path: Path, vector: MarketStateVector) -> None:
  286|     """Append one vector as a JSON line (stable key order). Side effect: file I/O only."""
  287|     path = Path(path)
  288|     path.parent.mkdir(parents=True, exist_ok=True)
  289|     line = json.dumps(vector.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
  290|     with path.open("a", encoding="utf-8", newline="\n") as fh:
  291|         fh.write(line + "\n")
TRIVIAL (omitted, <= 4 lines): stable_json_bytes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
msip.market_state_vector.CrtPhaseObservation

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


============================== PACKET C-0138 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0138 (tier C) - root msip.shadow_emitter:build_market_state
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_market_state -> _get_feature -> _is_missing -> _resolve_label_bands -> _apply_label_bands
- Called from: scripts.analysis.run_msip_shadow:main, scripts.research.run_h_msip_001:build_panel

CODE (only these functions are under review; STUBS are context only)
### msip.shadow_emitter:build_market_state  (src/msip/shadow_emitter.py:121-282)
  121| def build_market_state(
  122|     bar_features: Mapping[str, Any],
  123|     config: MsipShadowConfig | Disabled,
  124|     provenance_ctx: ProvenanceContext,
  125|     crt_obs: CrtPhaseObservation | None = None,
  126|     *,
  127|     symbol: str = "UNKNOWN",
  128|     timeframe: str = "M15",
  129|     bar_timestamp: str | None = None,
  130|     bar_index: int | None = None,
  131| ) -> MarketStateVector | None:
  132|     """Assemble one MarketStateVector from FeaturePipeline row + HOW config.
  133| 
  134|     Pure w.r.t. CRT — no side effects except returning a value object.
  135|     Returns None if config is Disabled.
  136|     """
  137|     if isinstance(config, Disabled) or not config.enabled:
  138|         return None
  139|     assert isinstance(config, MsipShadowConfig)
  140| 
  141|     ts = bar_timestamp
  142|     if ts is None:
  143|         ts = str(bar_features.get("timestamp", bar_features.get("bar_timestamp", "")))
  144| 
  145|     dimensions: dict[str, dict[str, Any]] = {}
  146|     dimension_sources: dict[str, list[dict[str, Any]]] = {}
  147|     partial = False
  148|     invalid_how = False
  149|     how_labels_present: list[str] = []
  150|     how_label_paths: dict[str, str] = {}
  151| 
  152|     for dim_name, dim_cfg in config.dimensions.items():
  153|         if not dim_cfg.enabled:
  154|             continue
  155|         if dim_name == "crt_phase_observation":
  156|             continue  # handled separately
  157| 
  158|         payload: dict[str, Any] = {}
  159|         sources_meta: list[dict[str, Any]] = []
  160|         for feat in dim_cfg.source_features:
  161|             val = _get_feature(bar_features, feat)
  162|             if _is_missing(val):
  163|                 payload[feat] = None
  164|                 partial = True
  165|                 sources_meta.append({"feature": feat, "value": None, "missing": True})
  166|             else:
  167|                 jv = _jsonable(val)
  168|                 payload[feat] = jv
  169|                 sources_meta.append({"feature": feat, "value": jv, "missing": False})
  170| 
  171|         # Optional HOW label
  172|         label_spec = HOW_LABEL_SPEC.get(dim_name)
  173|         bands = _resolve_label_bands(dim_cfg, symbol, timeframe)
  174|         if label_spec and bands:
  175|             primary = label_spec["primary_feature"]
  176|             primary_val = payload.get(primary)
  177|             if primary_val is None:
  178|                 primary_val = _get_feature(bar_features, primary)
  179|             label = _apply_label_bands(primary_val, bands)
  180|             # continuous twins must be present
  181|             twins_ok = True
  182|             for twin in label_spec["continuous_twins"]:
  183|                 tv = payload.get(twin)
  184|                 if tv is None and twin not in dim_cfg.source_features:
  185|                     tv = _jsonable(_get_feature(bar_features, twin))
  186|                     if not _is_missing(tv):
  187|                         payload[twin] = tv
  188|                 if twin not in payload or payload[twin] is None:
  189|                     # allow twin missing → drop label (INVALID_HOW for this label)
  190|                     twins_ok = False
  191|             if label is not None and twins_ok:
  192|                 payload[label_spec["label_field"]] = label
  193|                 how_labels_present.append(f"{dim_name}.{label_spec['label_field']}")
  194|                 how_label_paths[f"{dim_name}.{label_spec['label_field']}"] = (
  195|                     f"msip_shadow.dimensions.{dim_name}.label_bands"
  196|                 )
  197|             elif label is not None and not twins_ok:
  198|                 # drop label; continuous WHAT still emitted
  199|                 invalid_how = True
  200|                 partial = True
  201| 
  202|         dimensions[dim_name] = payload
  203|         dimension_sources[dim_name] = sources_meta
  204| 
  205|     # CRT phase observation — never required for other dimension identity
  206|     if config.crt_phase_observation_enabled:
  207|         if crt_obs is None:
  208|             crt_payload = {"crt_state": None, "observed": False}
  209|         else:
  210|             crt_payload = {
  211|                 "crt_state": crt_obs.crt_state,
  212|                 "observed": bool(crt_obs.observed),
  213|             }
  214|             if crt_obs.bar_index is not None:
  215|                 crt_payload["bar_index"] = crt_obs.bar_index
  216|         dimensions["crt_phase_observation"] = crt_payload
  217| 
  218|     # Provenance
  219|     prov: dict[str, Any] = {
  220|         "schema_version": SCHEMA_VERSION,
  221|         "config_id": provenance_ctx.config_id,
  222|         "config_sha256": provenance_ctx.config_sha256,
  223|         "repository_commit": provenance_ctx.repository_commit,
  224|         "corpus_path": provenance_ctx.corpus_path,
  225|         "corpus_sha256": provenance_ctx.corpus_sha256,
  226|         "feature_schema_hash": provenance_ctx.feature_schema_hash,
  227|         "feature_order_hash": provenance_ctx.feature_order_hash,
  228|         "dimension_sources": dimension_sources,
  229|         "parity_audit_refs": list(provenance_ctx.parity_audit_refs),
  230|         "crt_observation": (
  231|             None
  232|             if crt_obs is None
  233|             else {
  234|                 "crt_state": crt_obs.crt_state,
  235|                 "bar_index": crt_obs.bar_index,
  236|                 "observed": crt_obs.observed,
  237|             }
  238|         ),
  239|     }
  240|     if how_labels_present:
  241|         prov["how_label_provenance"] = {
  242|             "msip_shadow_config_id": config.config_id,
  243|             "msip_shadow_config_sha256": config.config_sha256,
  244|             "interpretation_schema_version": provenance_ctx.interpretation_schema_version,
  245|             "per_label_band_source_path": how_label_paths,
  246|         }
  247|         prov["continuous_twins_present"] = True
  248|     else:
  249|         prov["continuous_twins_present"] = None
  250| 
  251|     if invalid_how and partial:
  252|         status = "PARTIAL"
  253|     elif invalid_how:
  254|         status = "INVALID_HOW"
  255|     elif partial:
  256|         status = "PARTIAL"
  257|     else:
  258|         status = "COMPLETE"
  259| 
  260|     # Provenance completeness: required fields
  261|     for req in (
  262|         "schema_version",
  263|         "config_id",
  264|         "config_sha256",
  265|         "feature_schema_hash",
  266|         "feature_order_hash",
  267|         "dimension_sources",
  268|     ):
  269|         if prov.get(req) in (None, ""):
  270|             status = "PARTIAL"
  271|             break
  272| 
  273|     return MarketStateVector(
  274|         schema_version=SCHEMA_VERSION,
  275|         symbol=symbol,
  276|         timeframe=timeframe,
  277|         bar_timestamp=str(ts),
  278|         bar_index=bar_index,
  279|         dimensions=dimensions,
  280|         provenance=prov,
  281|         status=status,
  282|     )

### msip.shadow_emitter:_is_missing  (src/msip/shadow_emitter.py:61-78)
   61| def _is_missing(value: Any) -> bool:
   62|     if value is None:
   63|         return True
   64|     try:
   65|         if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
   66|             return True
   67|     except Exception:
   68|         pass
   69|     try:
   70|         import numpy as np
   71| 
   72|         if isinstance(value, np.generic):
   73|             return _is_missing(value.item())
   74|         if value is np.nan:
   75|             return True
   76|     except Exception:
   77|         pass
   78|     return False

### msip.shadow_emitter:_resolve_label_bands  (src/msip/shadow_emitter.py:103-118)
  103| def _resolve_label_bands(
  104|     dim_cfg: Any,
  105|     symbol: str,
  106|     timeframe: str,
  107| ) -> tuple[dict[str, Any], ...]:
  108|     bands = dim_cfg.label_bands
  109|     # instrument / timeframe overrides (HOW only)
  110|     inst_map = dim_cfg.instrument_overrides
  111|     inst = inst_map[symbol] if symbol in inst_map else {}
  112|     if isinstance(inst, dict) and "label_bands" in inst:
  113|         bands = tuple(inst["label_bands"])
  114|     tf_map = dim_cfg.timeframe_overrides
  115|     tf = tf_map[timeframe] if timeframe in tf_map else {}
  116|     if isinstance(tf, dict) and "label_bands" in tf:
  117|         bands = tuple(tf["label_bands"])
  118|     return bands

### msip.shadow_emitter:_apply_label_bands  (src/msip/shadow_emitter.py:87-100)
   87| def _apply_label_bands(value: Any, bands: tuple[dict[str, Any], ...]) -> str | None:
   88|     if not bands or _is_missing(value):
   89|         return None
   90|     try:
   91|         v = float(value)
   92|     except (TypeError, ValueError):
   93|         return None
   94|     for band in bands:
   95|         lt = band.get("lt")
   96|         if lt is None:
   97|             return str(band["label"])
   98|         if v < float(lt):
   99|             return str(band["label"])
  100|     return str(bands[-1]["label"])
STUBS (callees outside this flow - signature + first docstring line only)
- msip.market_state_vector:_jsonable  src/msip/market_state_vector.py:92  `def _jsonable(value: Any) -> Any:`
TRIVIAL (omitted, <= 4 lines): _get_feature

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
msip.market_state_vector.MarketStateVector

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


============================== PACKET C-0116 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0116 (tier C) - root interpreters.adapter:InterpreterHypothesis.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): InterpreterHypothesis.__init__ -> InterpreterHypothesis.detect [i]
- Called from: scripts.research.qualify_interpreter:main

CODE (only these functions are under review; STUBS are context only)
### interpreters.adapter:InterpreterHypothesis.__init__  (src/interpreters/adapter.py:29-36)
   29|     def __init__(self, interpreter: Interpreter, *, family: str = "interpreter"):
   30|         self._interp = interpreter
   31|         # Labels for the research registry / M4.7 rationale gate (telemetry, not
   32|         # decisions). Reading them here does not violate identity-blindness, which is
   33|         # about detect()'s SIGNAL logic — that uses only events (see below).
   34|         self.name = f"interp:{interpreter.name}"
   35|         self.family = family
   36|         self.economic_rationale = getattr(interpreter, "economic_rationale", "")

### interpreters.adapter:InterpreterHypothesis.detect  (src/interpreters/adapter.py:38-72)
   38|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   39|         if not window:
   40|             return []
   41|         bar = window[-1]
   42|         idx = getattr(bar, "index", None)
   43|         if idx is None:
   44|             return []
   45| 
   46|         reading = self._interp.observe(window, features, ctx)
   47|         instrument = require(ctx, "instrument", section_name="bar_context",
   48|                              consumer="InterpreterHypothesis")
   49| 
   50|         signals: list[Signal] = []
   51|         for ev in reading.events:
   52|             # Identity-blind: only directional events with full geometry become trades.
   53|             if not ev.is_directional:
   54|                 continue
   55|             signals.append(Signal(
   56|                 instrument=instrument,
   57|                 timestamp=bar.timestamp,
   58|                 entry_index=idx,
   59|                 direction=ev.direction.value.lower(),   # Direction enum → "long"/"short"
   60|                 entry=float(ev.entry),
   61|                 sl_atr_mult=float(ev.sl_atr_mult),
   62|                 tp_atr_mult=float(ev.tp_atr_mult),
   63|                 atr=float(ev.atr),
   64|                 meta={                                    # provenance only (telemetry)
   65|                     "event_kind": ev.kind.value,
   66|                     "confidence": ev.confidence,
   67|                     "strength": ev.strength,
   68|                     "trace_id": reading.trace_id,
   69|                     "schema_version": reading.schema_version,
   70|                 },
   71|             ))
   72|         return signals
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.observe[3], research.contracts.Signal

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


============================== PACKET C-0117 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0117 (tier C) - root interpreters.contract:InterpreterEvent.is_directional
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): InterpreterEvent.is_directional -> Interpreter.observe [i] -> Interpreter.explain [i] -> BaseInterpreter.explain [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### interpreters.contract:InterpreterEvent.is_directional  (src/interpreters/contract.py:77-84)
   77|     def is_directional(self) -> bool:
   78|         """True iff this event carries a full directional trade geometry (so the
   79|         adapter can emit a Signal). Non-directional events feed fusion as context."""
   80|         return (
   81|             self.direction is not None and self.entry is not None
   82|             and self.sl_atr_mult is not None and self.tp_atr_mult is not None
   83|             and self.atr is not None
   84|         )
TRIVIAL (omitted, <= 4 lines): Interpreter.observe, Interpreter.explain, BaseInterpreter.explain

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


============================== PACKET C-0118 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0118 (tier C) - root interpreters.contract:BaseInterpreter.observe
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BaseInterpreter.observe -> BaseInterpreter._observe -> BaseInterpreter._trace_id -> BaseInterpreter.version -> BaseInterpreter.unknowns -> BaseInterpreter.failure_conditions -> BaseInterpreter._validate -> _require_unit
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### interpreters.contract:BaseInterpreter.observe  (src/interpreters/contract.py:153-168)
  153|     def observe(self, window: Sequence[Candle], features: dict, ctx: dict) -> InterpreterReading:
  154|         if not window:
  155|             raise InterpreterError(f"{self.name}: empty window — cannot observe")
  156|         events, confidence = self._observe(window, features, ctx)
  157|         ts = window[-1].timestamp     # deterministic, last bar — never wall-clock
  158|         reading = InterpreterReading(
  159|             events=list(events),
  160|             confidence=float(confidence),
  161|             trace_id=self._trace_id(ts),
  162|             observation_time=ts,
  163|             schema_version=self.schema_version,
  164|             unknowns=list(self.unknowns(window, features, ctx)),
  165|             failure_conditions=dict(self.failure_conditions(window, features, ctx)),
  166|         )
  167|         self._validate(reading)
  168|         return reading

### interpreters.contract:BaseInterpreter._validate  (src/interpreters/contract.py:170-183)
  170|     def _validate(self, reading: InterpreterReading) -> None:
  171|         """The contract's teeth — never trust subclasses."""
  172|         _require_unit(reading.confidence, "reading.confidence")
  173|         if not reading.trace_id:
  174|             raise InterpreterError("empty trace_id")
  175|         if reading.observation_time is None:
  176|             raise InterpreterError("missing observation_time")
  177|         for ev in reading.events:
  178|             if not isinstance(ev.kind, EventKind):
  179|                 raise InterpreterError(f"event.kind not an EventKind: {ev.kind!r}")
  180|             if ev.direction is not None and not isinstance(ev.direction, Direction):
  181|                 raise InterpreterError(f"event.direction not Direction|None: {ev.direction!r}")
  182|             _require_unit(ev.confidence, "event.confidence")
  183|             _require_unit(ev.strength, "event.strength")
TRIVIAL (omitted, <= 4 lines): BaseInterpreter._observe, BaseInterpreter._trace_id, BaseInterpreter.version, BaseInterpreter.unknowns, BaseInterpreter.failure_conditions, _require_unit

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


============================== PACKET C-0119 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0119 (tier C) - root interpreters.point_and_figure:PointAndFigureInterpreter.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PointAndFigureInterpreter.__init__ -> PointAndFigureInterpreter.version [i] -> PointAndFigureInterpreter._observe [i] -> _pnf_signals -> PointAndFigureInterpreter.explain [i]
- Called from: scripts.research.qualify_interpreter:_build_interpreter
KNOWN (already recorded - do NOT re-report these):
- F-028: P&F (PNF-v1) double-top/bottom carries NO standalone edge on crypto majors — first interpreter, REJECTED

CODE (only these functions are under review; STUBS are context only)
### interpreters.point_and_figure:PointAndFigureInterpreter.__init__  (src/interpreters/point_and_figure.py:87-95)
   87|     def __init__(self, *, box_atr_frac: float = 0.5, atr_period: int = 20, reversal: int = 3,
   88|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0):
   89|         # FROZEN config — do NOT sweep these. (Defaults ARE the experiment.)
   90|         self.box_atr_frac = float(box_atr_frac)
   91|         self.atr_period = int(atr_period)
   92|         self.reversal = int(reversal)
   93|         self.sl_atr_mult = float(sl_atr_mult)
   94|         self.tp_atr_mult = float(tp_atr_mult)
   95|         self._last_explain: dict = {"observation": "no signal", "reasoning": "", "unknowns": []}

### interpreters.point_and_figure:PointAndFigureInterpreter._observe  (src/interpreters/point_and_figure.py:100-141)
  100|     def _observe(self, window: Sequence[Candle], features: dict,
  101|                  ctx: dict) -> Tuple[list[InterpreterEvent], float]:
  102|         if len(window) < self.atr_period + 1:
  103|             return [], 0.0
  104|         a = atr(window, self.atr_period)
  105|         box = self.box_atr_frac * a
  106|         if box <= 0:
  107|             return [], 0.0
  108| 
  109|         closes = [c.close for c in window]
  110|         signals = _pnf_signals(closes, box, self.reversal)
  111|         if not signals:
  112|             return [], 0.0
  113| 
  114|         last_idx = len(window) - 1
  115|         # Fire ONLY if a breakout completed on the current (last) bar — no-lookahead.
  116|         fired = [s for s in signals if s[0] == last_idx]
  117|         if not fired:
  118|             return [], 0.0
  119|         _, kind, mag = fired[-1]
  120| 
  121|         direction = Direction.LONG if kind is EventKind.DOUBLE_TOP_BREAKOUT else Direction.SHORT
  122|         conf = min(mag / max(self.reversal, 1), 1.0)     # bounded ∈ [0,1]; ≥ ~1 box at breakout
  123|         bar = window[-1]
  124|         self._last_explain = {
  125|             "observation": f"{kind.value} (mag={mag} boxes, box={box:.6f})",
  126|             "reasoning": f"P&F {('X' if direction is Direction.LONG else 'O')}-column passed the "
  127|                          f"prior {'top' if direction is Direction.LONG else 'bottom'}",
  128|             "unknowns": [],
  129|         }
  130|         ev = InterpreterEvent(
  131|             kind=kind,
  132|             confidence=conf,
  133|             strength=conf,
  134|             direction=direction,
  135|             entry=bar.close,
  136|             sl_atr_mult=self.sl_atr_mult,
  137|             tp_atr_mult=self.tp_atr_mult,
  138|             atr=a,
  139|             meta={"box": box, "reversal": self.reversal, "mag_boxes": mag},
  140|         )
  141|         return [ev], conf

### interpreters.point_and_figure:_pnf_signals  (src/interpreters/point_and_figure.py:31-72)
   31| def _pnf_signals(closes: Sequence[float], box: float, reversal: int):
   32|     """Build P&F columns from `closes` and return [(bar_idx, EventKind, magnitude_boxes)].
   33| 
   34|     Pure: a function of (closes, box, reversal) only. A double-top/bottom is recorded at the
   35|     bar where the current column's extreme first passes the PRIOR same-direction column's extreme.
   36|     """
   37|     out: list[tuple[int, EventKind, int]] = []
   38|     if box <= 0 or len(closes) < 2:
   39|         return out
   40| 
   41|     def bidx(p: float) -> int:
   42|         return math.floor(p / box)
   43| 
   44|     direction: str | None = None          # 'X' (up) | 'O' (down) | None (not yet established)
   45|     col_top = col_bottom = bidx(closes[0])
   46|     prev_x_top: int | None = None         # top of the last COMPLETED X column
   47|     prev_o_bottom: int | None = None      # bottom of the last COMPLETED O column
   48| 
   49|     for i in range(1, len(closes)):
   50|         b = bidx(closes[i])
   51|         if direction is None:
   52|             if b > col_top:
   53|                 direction, col_top = "X", b
   54|             elif b < col_bottom:
   55|                 direction, col_bottom = "O", b
   56|         elif direction == "X":
   57|             if b > col_top:
   58|                 col_top = b
   59|                 if prev_x_top is not None and col_top > prev_x_top:
   60|                     out.append((i, EventKind.DOUBLE_TOP_BREAKOUT, col_top - prev_x_top))
   61|             elif b <= col_top - reversal:           # 3-box reversal → flip to O
   62|                 prev_x_top = col_top                 # this X column is now the prior X
   63|                 direction, col_bottom = "O", b
   64|         else:  # direction == "O"
   65|             if b < col_bottom:
   66|                 col_bottom = b
   67|                 if prev_o_bottom is not None and col_bottom < prev_o_bottom:
   68|                     out.append((i, EventKind.DOUBLE_BOTTOM_BREAKDOWN, prev_o_bottom - col_bottom))
   69|             elif b >= col_bottom + reversal:        # 3-box reversal → flip to X
   70|                 prev_o_bottom = col_bottom
   71|                 direction, col_top = "X", b
   72|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): PointAndFigureInterpreter.version, PointAndFigureInterpreter.explain

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
interpreters.contract.InterpreterEvent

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


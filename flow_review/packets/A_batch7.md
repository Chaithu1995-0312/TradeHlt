
============================== PACKET A-0268 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0268 (tier A) - root runtime.bar_structure_snapshot:SnapshotConfig.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SnapshotConfig.from_prod_config -> _require -> BarStructureEmitter.path [i] -> BarStructureEmitter.rows_written [i] -> BarStructureEmitter.emit_warmup [i] -> BarStructureEmitter._choch_block [i] -> BarStructureEmitter._write
- Called from: runtime.bar_structure_snapshot:BarStructureEmitter._smc_block, runtime.bar_structure_snapshot:BarStructureEmitter.emit
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### runtime.bar_structure_snapshot:SnapshotConfig.from_prod_config  (src/runtime/bar_structure_snapshot.py:163-213)
  163|     def from_prod_config(cls, version: Optional[str] = None) -> Optional["SnapshotConfig"]:
  164|         """None when the section is absent (v2 and earlier) or `enabled` is false.
  165| 
  166|         Returning None rather than raising on an ABSENT section is deliberate and is the one
  167|         place this module departs from strict fail-fast: v3 must stay loadable by every caller
  168|         that still runs v2_htfcrt_2026_08, and an absent section there means "this config
  169|         predates the snapshot", not "authoring error". A PRESENT-but-incomplete section still
  170|         fails fast via `_require`.
  171|         """
  172|         from config_layer.production_config import get_prod_section
  173| 
  174|         try:
  175|             section = get_prod_section("bar_structure_snapshot", version=version)
  176|         except (RuntimeError, KeyError):
  177|             return None
  178|         if not bool(_require(section, "enabled")):
  179|             return None
  180|         smc = _require(section, "smc")
  181|         if not isinstance(smc, dict):
  182|             raise TypeError("bar_structure_snapshot.smc must be a mapping")
  183|         families = _require(section, "families")
  184|         if not isinstance(families, dict):
  185|             raise TypeError("bar_structure_snapshot.families must be a mapping")
  186|         declared = str(_require(section, "schema_version"))
  187|         if declared != SNAPSHOT_SCHEMA_VERSION:
  188|             raise ValueError(
  189|                 f"bar_structure_snapshot.schema_version={declared!r} does not match this "
  190|                 f"module's SNAPSHOT_SCHEMA_VERSION={SNAPSHOT_SCHEMA_VERSION!r}. A schema "
  191|                 "change is a governed edit, not a config typo."
  192|             )
  193|         live = {
  194|             "per_run_dir": section.get("per_run_dir", False),
  195|             "include_features": families.get("features", False),
  196|             "write_parquet": section.get("write_parquet", False),
  197|         }
  198|         for k, v in live.items():
  199|             if not isinstance(v, bool):
  200|                 raise TypeError(f"bar_structure_snapshot live-trace switch {k} must be a JSON boolean, got {v!r}")
  201|         return cls(
  202|             enabled=True,
  203|             schema_version=declared,
  204|             output_dir=str(_require(section, "output_dir")),
  205|             filename_suffix=str(_require(section, "filename_suffix")),
  206|             flush_every=int(_require(section, "flush_every")),
  207|             emit_on_warmup_bars=bool(_require(section, "emit_on_warmup_bars")),
  208|             families=dict(families),
  209|             eqh_eql_tolerance_atr=float(_require(smc, "eqh_eql_tolerance_atr")),
  210|             eqh_eql_max_swings=int(_require(smc, "eqh_eql_max_swings")),
  211|             memoize_break_events=bool(_require(smc, "memoize_break_events")),
  212|             **live,
  213|         )

### runtime.bar_structure_snapshot:_require  (src/runtime/bar_structure_snapshot.py:123-130)
  123| def _require(section: dict, key: str) -> Any:
  124|     """Strict config accessor — CLAUDE.md §6.5 forbids silent defaults for new behavioural keys."""
  125|     if key not in section:
  126|         raise KeyError(
  127|             f"bar_structure_snapshot.{key} is required (no silent default). "
  128|             "Add it to the production config bar_structure_snapshot section."
  129|         )
  130|     return section[key]

### runtime.bar_structure_snapshot:BarStructureEmitter.emit_warmup  (src/runtime/bar_structure_snapshot.py:446-476)
  446|     def emit_warmup(self, candle, bar_index: int) -> None:
  447|         """Identity + bar block only, for bars consumed before the engine starts.
  448| 
  449|         Emitted so `bar_index` is a GAPLESS 0..N-1 occupancy series. That gaplessness is what
  450|         lets this stream carry `CC-CTX-RUN-SCOPED-OBSERVATION`: a stream with a coverage hole
  451|         cannot support "the state at bar i was X" for arbitrary i, which is the failure mode
  452|         that makes `logs/crt_transitions.jsonl` unidentified. The SMC window is still advanced
  453|         so that post-warmup zone detection sees the same history the pipeline would have seen.
  454|         """
  455|         if not self.cfg.enabled:
  456|             return
  457|         self._advance_window(candle)
  458|         if not self.cfg.emit_on_warmup_bars:
  459|             return
  460|         rec = OrderedDict(self._identity)
  461|         rec["bar_index"] = int(bar_index)
  462|         rec["engine_candle_index"] = None
  463|         rec["timestamp"] = candle.timestamp.isoformat()
  464|         rec["timestamp_basis"] = self._timestamp_basis
  465|         rec["htf_candle_id"] = None
  466|         rec["emitted_by"] = EMITTED_BY
  467|         rec["phase"] = "WARMUP"
  468|         rec["open"] = float(candle.open)
  469|         rec["high"] = float(candle.high)
  470|         rec["low"] = float(candle.low)
  471|         rec["close"] = float(candle.close)
  472|         rec["volume"] = float(candle.volume)
  473|         rec["atr_abs"] = None
  474|         if self.cfg.include_features:
  475|             rec["features"] = None  # warmup: no feature row exists (T-16) -- never zero-filled
  476|         self._write(rec)

### runtime.bar_structure_snapshot:BarStructureEmitter._choch_block  (src/runtime/bar_structure_snapshot.py:773-794)
  773|     def _choch_block(self, bos: Optional[float], tb: Optional[float]) -> "OrderedDict[str, Any]":
  774|         """CHoCH is JOINED from the canonical pipeline columns, never re-derived here.
  775| 
  776|         `change_of_character` (`smc/choch.py:20`) is pure algebra over `break_of_structure`
  777|         (FM-057) and `trend_bias` (FM-054), both canonical pipeline columns. When the caller
  778|         cannot supply them the value is null and `choch_basis` says so — it is NOT silently
  779|         computed from a locally-invented BOS, which would fork from the canonical feature and
  780|         reopen the ontology's BOS/CHoCH detection-state-machine exclusion
  781|         (`market_ontology.yaml:32`).
  782|         """
  783|         out: "OrderedDict[str, Any]" = OrderedDict()
  784|         if bos is None or tb is None:
  785|             out["choch_value"] = None
  786|             out["choch_basis"] = "UNAVAILABLE_NO_PIPELINE_COLUMNS"
  787|             out["break_of_structure"] = None
  788|             out["trend_bias"] = None
  789|         else:
  790|             out["choch_value"] = float(change_of_character(float(bos), float(tb)))
  791|             out["choch_basis"] = "PIPELINE_FM057_FM054"
  792|             out["break_of_structure"] = float(bos)
  793|             out["trend_bias"] = float(tb)
  794|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.bar_structure_snapshot:BarStructureEmitter._advance_window  src/runtime/bar_structure_snapshot.py:440  `def _advance_window(self, candle) -> None:`
- features.smc.choch:change_of_character  src/features/smc/choch.py:20  `def change_of_character(break_of_structure: float, trend_bias: float) -> float:`  - Signed {-1, 0, +1}: the direction of a genuine character change, or 0.0 when there is
- runtime.bar_structure_snapshot:BarStructureEmitter.flush  src/runtime/bar_structure_snapshot.py:804  `def flush(self) -> None:`
TRIVIAL (omitted, <= 4 lines): BarStructureEmitter.path, BarStructureEmitter.rows_written, BarStructureEmitter._write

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


============================== PACKET A-0269 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0269 (tier A) - root runtime.bar_structure_snapshot:BarStructureEmitter.emit
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarStructureEmitter.emit -> BarStructureEmitter._advance_window -> BarStructureEmitter._crt_block -> _state_name -> BarStructureEmitter._parent_block -> BarStructureEmitter._smc_block -> _zone_block -> BarStructureEmitter._level_block
- Called from: runtime.bar_structure_snapshot:BarStructureEmitter.emit_warmup
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### runtime.bar_structure_snapshot:BarStructureEmitter.emit  (src/runtime/bar_structure_snapshot.py:478-544)
  478|     def emit(
  479|         self,
  480|         *,
  481|         candle,
  482|         bar_index: int,
  483|         engine_state,
  484|         result: dict,
  485|         prev_state,
  486|         curr_state,
  487|         htf_candle_id: Optional[str],
  488|         parent_feed,
  489|         break_of_structure: Optional[float] = None,
  490|         trend_bias: Optional[float] = None,
  491|         features: Optional[Any] = None,
  492|     ) -> None:
  493|         """Build and write the full record for one processed bar.
  494| 
  495|         Called AFTER `CRTEngine.process_candle` has returned. Every argument is read-only; this
  496|         method returns None and no caller consumes a value from it.
  497|         """
  498|         if not self.cfg.enabled:
  499|             return
  500|         self._advance_window(candle)
  501|         close = float(candle.close)
  502|         atr_abs = float(getattr(engine_state, "atr_abs", 0.0) or 0.0)
  503| 
  504|         rec = OrderedDict(self._identity)
  505|         rec["bar_index"] = int(bar_index)
  506|         rec["engine_candle_index"] = result.get("candle_index")
  507|         rec["timestamp"] = candle.timestamp.isoformat()
  508|         rec["timestamp_basis"] = self._timestamp_basis
  509|         rec["htf_candle_id"] = htf_candle_id
  510|         rec["emitted_by"] = EMITTED_BY
  511|         rec["phase"] = "LIVE"
  512| 
  513|         # ---- bar block ----
  514|         rec["open"] = float(candle.open)
  515|         rec["high"] = float(candle.high)
  516|         rec["low"] = float(candle.low)
  517|         rec["close"] = close
  518|         rec["volume"] = float(candle.volume)
  519|         rec["atr_abs"] = atr_abs
  520| 
  521|         # ---- CRT block (ENGINE-authoritative; see module docstring item 1) ----
  522|         rec.update(self._crt_block(engine_state, result, prev_state, curr_state))
  523| 
  524|         # ---- parent CRT / HTF / objective ----
  525|         rec.update(self._parent_block(parent_feed))
  526| 
  527|         # ---- SMC ----
  528|         rec.update(self._smc_block(close, atr_abs, bar_index, break_of_structure, trend_bias))
  529| 
  530|         # ---- features (Live Run Trace; trailing so every earlier key keeps its position) ----
  531|         if self.cfg.include_features:
  532|             if features is None:
  533|                 rec["features"] = None
  534|             else:
  535|                 vals = list(features)
  536|                 if len(vals) != len(self._feature_names):
  537|                     raise ValueError(
  538|                         f"feature vector has {len(vals)} values, schema names {len(self._feature_names)}"
  539|                     )
  540|                 rec["features"] = OrderedDict(
  541|                     (n, float(v)) for n, v in zip(self._feature_names, vals)
  542|                 )
  543| 
  544|         self._write(rec)

### runtime.bar_structure_snapshot:BarStructureEmitter._crt_block  (src/runtime/bar_structure_snapshot.py:548-600)
  548|     def _crt_block(self, st, result: dict, prev_state, curr_state) -> "OrderedDict[str, Any]":
  549|         """Field accessors follow `crt_baseline_trace.snapshot_engine_state:196` verbatim rather
  550|         than re-deriving attribute paths off `EngineState`."""
  551|         ar = getattr(st, "active_range", None)
  552|         se = getattr(st, "sweep_event", None)
  553|         dc = getattr(st, "displacement_candle", None)
  554|         rc = getattr(st, "retest_candle", None)
  555|         direction = getattr(st, "direction", None)
  556|         out: "OrderedDict[str, Any]" = OrderedDict()
  557|         before = _state_name(prev_state)
  558|         after = _state_name(curr_state)
  559|         out["crt_state_before"] = before
  560|         out["crt_state_after"] = after
  561|         out["crt_state_changed"] = before != after
  562|         out["crt_action"] = result.get("action", "NONE")
  563|         # Fix (2026-08-30): the engine's per-bar result dict has never carried a
  564|         # "reject_reason" key -- RESET populates "reason" (crt_engine_v2.py:2893) and,
  565|         # as of this fix, every FILTER_REJECTED branch does too. "reject_reason" only
  566|         # ever existed on the separate RETEST_REPLAY telemetry record (:771), a different
  567|         # stream this field never actually read from. Read the key that is really there.
  568|         out["crt_reject_reason"] = result.get("reason")
  569|         out["crt_direction"] = getattr(direction, "name", None)
  570|         out["crt_range_h_ref"] = getattr(ar, "h_ref", None) if ar is not None else None
  571|         out["crt_range_l_ref"] = getattr(ar, "l_ref", None) if ar is not None else None
  572|         out["crt_range_size"] = getattr(ar, "size", None) if ar is not None else None
  573|         out["crt_range_session"] = getattr(ar, "session", None) if ar is not None else None
  574|         out["crt_range_htf_id"] = getattr(ar, "htf_candle_id", None) if ar is not None else None
  575|         out["crt_sweep_price"] = getattr(se, "price", None) if se is not None else None
  576|         out["crt_sweep_candle_index"] = (
  577|             getattr(se, "candle_index", None) if se is not None else None
  578|         )
  579|         out["crt_sweep_double_confirmed"] = (
  580|             getattr(se, "double_confirmed", None) if se is not None else None
  581|         )
  582|         out["crt_displacement_candle_index"] = getattr(dc, "index", None) if dc is not None else None
  583|         out["crt_retest_candle_index"] = getattr(rc, "index", None) if rc is not None else None
  584|         out["crt_pending_displacement_ttl"] = getattr(st, "pending_displacement_ttl", None)
  585|         out["crt_htf_remaining_candles"] = getattr(st, "htf_remaining_candles", None)
  586|         out["crt_evaluating_soft_conf"] = getattr(st, "evaluating_soft_conf", None)
  587|         out["crt_trade_open"] = bool(getattr(st, "active_trade", None))
  588|         # Run Trace (2026-09-30): the open trade's planned geometry, read-only from the engine's
  589|         # Trade object (null when flat). Engine prices, not fills (slippage lives in the journal).
  590|         at = getattr(st, "active_trade", None)
  591|         out["crt_trade_id"] = getattr(at, "id", None) if at is not None else None
  592|         out["crt_trade_direction"] = (
  593|             getattr(getattr(at, "direction", None), "name", None) if at is not None else None
  594|         )
  595|         out["crt_trade_entry"] = getattr(at, "entry_price", None) if at is not None else None
  596|         out["crt_trade_sl"] = getattr(at, "sl_price", None) if at is not None else None
  597|         out["crt_trade_tp1"] = getattr(at, "tp1_price", None) if at is not None else None
  598|         out["crt_trade_tp2"] = getattr(at, "tp2_price", None) if at is not None else None
  599|         out["crt_trade_status"] = getattr(at, "status", None) if at is not None else None
  600|         return out

### runtime.bar_structure_snapshot:_state_name  (src/runtime/bar_structure_snapshot.py:225-236)
  225| def _state_name(state: Any) -> Optional[str]:
  226|     """Normalise a CRT state to its NAME, accepting either the enum or an already-`.name`d str.
  227| 
  228|     `BacktestRunner` reads `engine.state.current_state.name` into `prev_state`/`curr_state`
  229|     (`backtest_v2.py:2287,:2297`) and passes strings, while a direct `EngineState` read yields
  230|     the enum. Accepting both here means the record's state fields are the same strings either
  231|     way — a silent `getattr(str, "name", None) -> None` would have written nulls into the very
  232|     column the attribution program strata on.
  233|     """
  234|     if state is None:
  235|         return None
  236|     return getattr(state, "name", None) or str(state)

### runtime.bar_structure_snapshot:BarStructureEmitter._parent_block  (src/runtime/bar_structure_snapshot.py:602-652)
  602|     def _parent_block(self, feed) -> "OrderedDict[str, Any]":
  603|         """All-null when `parent_crt.enabled` is false — `ParentCRTFeed.from_prod_config`
  604|         returns None in that case, and a null is the honest reading (not observed), never 0."""
  605|         out: "OrderedDict[str, Any]" = OrderedDict()
  606|         out["parent_timeframe"] = self._parent_timeframe
  607|         out["parent_enabled"] = feed is not None
  608|         if feed is None:
  609|             for key in (
  610|                 "parent_crt_state",
  611|                 "parent_bias",
  612|                 "parent_range_h_ref",
  613|                 "parent_range_l_ref",
  614|                 "parent_closed_this_bar",
  615|                 "parent_last_close_ts",
  616|                 "htf_state",
  617|                 "htf_range_ratio",
  618|                 "objective_status",
  619|                 "objective_direction",
  620|                 "objective_target",
  621|                 "objective_invalidate_at",
  622|             ):
  623|                 out[key] = None
  624|         else:
  625|             rng = getattr(feed.track, "range", None)
  626|             last_parent = feed._builder.parent_candle  # read-only; no public accessor exists
  627|             obj = feed.objective
  628|             out["parent_crt_state"] = getattr(feed.state, "name", None)
  629|             out["parent_bias"] = getattr(feed.bias, "name", None)
  630|             out["parent_range_h_ref"] = getattr(rng, "h_ref", None) if rng is not None else None
  631|             out["parent_range_l_ref"] = getattr(rng, "l_ref", None) if rng is not None else None
  632|             out["parent_closed_this_bar"] = self._parent_closed_this_bar
  633|             out["parent_last_close_ts"] = (
  634|                 last_parent.timestamp.isoformat() if last_parent is not None else None
  635|             )
  636|             out["htf_state"] = getattr(feed.htf_state, "name", None)
  637|             out["htf_range_ratio"] = feed.last_range_ratio
  638|             out["objective_status"] = getattr(obj.status, "name", None)
  639|             out["objective_direction"] = getattr(obj.direction, "name", None)
  640|             out["objective_target"] = getattr(obj, "target", None)
  641|             out["objective_invalidate_at"] = getattr(obj, "invalidate_at", None)
  642|         out["htf_thresholds"] = self._htf_thresholds
  643|         # Emitted alongside the status on purpose: it makes every record self-describing about
  644|         # whether the objective was merely OBSERVED or actually ACTING. On v2/v3 the gate is
  645|         # disabled, so the objective family is inert and the DATA says so (F-078) rather than
  646|         # only a docstring.
  647|         out["objective_gate_enabled"] = self._objective_gate_enabled
  648|         out["objective_gate_mode"] = self._objective_gate_mode
  649|         # Reset after consumption so a bar with no parent close cannot inherit the previous
  650|         # bar's True.
  651|         self._parent_closed_this_bar = False
  652|         return out

### runtime.bar_structure_snapshot:BarStructureEmitter._smc_block  (src/runtime/bar_structure_snapshot.py:654-730)
  654|     def _smc_block(
  655|         self,
  656|         close: float,
  657|         atr_abs: float,
  658|         bar_index: int,
  659|         break_of_structure: Optional[float],
  660|         trend_bias: Optional[float],
  661|     ) -> "OrderedDict[str, Any]":
  662|         win = self._window
  663|         k = self._k
  664|         # Window SATURATION, not "too short to look": once the trailing window is full, older
  665|         # structure scrolls out and a False presence reading may be a boundary artifact. True
  666|         # for all but the first ~smc_max_window bars, so it marks warmup, not a filterable
  667|         # subset -- see the module docstring, and use `{f}_age_bars` against `smc_window_len`
  668|         # for real boundary proximity.
  669|         truncated = len(win) >= self._max_window
  670|         out: "OrderedDict[str, Any]" = OrderedDict()
  671|         out["smc_window_len"] = len(win)
  672|         out["smc_max_window"] = self._max_window
  673|         out["smc_swing_window"] = k
  674| 
  675|         if len(win) < 3:
  676|             for fam in ZONE_FAMILIES:
  677|                 out.update(_zone_block(fam, None, 0.0, close, atr_abs, bar_index, truncated))
  678|             out.update(self._level_block(close, atr_abs, empty=True))
  679|             out.update(self._choch_block(break_of_structure, trend_bias))
  680|             return out
  681| 
  682|         events = _find_break_events(win, k) if self.cfg.memoize_break_events else None
  683| 
  684|         fvg_zone = find_active_fvg(win)
  685|         out.update(
  686|             _zone_block("fvg", fvg_zone, fvg_distance(win, atr_abs), close, atr_abs, bar_index, truncated)
  687|         )
  688| 
  689|         ob_zone = find_active_order_block(win, k, events)
  690|         out.update(
  691|             _zone_block(
  692|                 "order_block",
  693|                 ob_zone,
  694|                 order_block_distance(win, k, atr_abs, events),
  695|                 close,
  696|                 atr_abs,
  697|                 bar_index,
  698|                 truncated,
  699|             )
  700|         )
  701| 
  702|         brk_zone = find_active_breaker(win, k, events)
  703|         out.update(
  704|             _zone_block(
  705|                 "breaker",
  706|                 brk_zone,
  707|                 breaker_distance(win, k, atr_abs, events),
  708|                 close,
  709|                 atr_abs,
  710|                 bar_index,
  711|                 truncated,
  712|             )
  713|         )
  714| 
  715|         mit_zone = find_active_mitigation_block(win, k, events)
  716|         out.update(
  717|             _zone_block(
  718|                 "mitigation",
  719|                 mit_zone,
  720|                 mitigation_block_distance(win, k, atr_abs, events),
  721|                 close,
  722|                 atr_abs,
  723|                 bar_index,
  724|                 truncated,
  725|             )
  726|         )
  727| 
  728|         out.update(self._level_block(close, atr_abs, empty=False))
  729|         out.update(self._choch_block(break_of_structure, trend_bias))
  730|         return out

### runtime.bar_structure_snapshot:_zone_block  (src/runtime/bar_structure_snapshot.py:239-286)
  239| def _zone_block(
  240|     name: str,
  241|     zone: Any,
  242|     distance: float,
  243|     close: float,
  244|     atr_abs: float,
  245|     bar_index: int,
  246|     window_truncated: bool,
  247| ) -> "OrderedDict[str, Any]":
  248|     """The uniform 11-field sub-record for one Zone family. See the module docstring on null
  249|     semantics: `{f}_distance` is never null; everything else is null iff not present."""
  250|     present = zone is not None
  251|     if not present:
  252|         return OrderedDict(
  253|             [
  254|                 (f"{name}_present", False),
  255|                 (f"{name}_bullish", None),
  256|                 (f"{name}_high", None),
  257|                 (f"{name}_low", None),
  258|                 (f"{name}_mid", None),
  259|                 (f"{name}_formed_at_index", None),
  260|                 (f"{name}_age_bars", None),
  261|                 (f"{name}_width_atr", None),
  262|                 (f"{name}_inside", None),
  263|                 (f"{name}_distance", float(distance)),
  264|                 (f"{name}_window_truncated", bool(window_truncated)),
  265|             ]
  266|         )
  267|     hi = float(zone.high)
  268|     lo = float(zone.low)
  269|     return OrderedDict(
  270|         [
  271|             (f"{name}_present", True),
  272|             (f"{name}_bullish", bool(zone.bullish)),
  273|             (f"{name}_high", hi),
  274|             (f"{name}_low", lo),
  275|             (f"{name}_mid", (hi + lo) / 2.0),
  276|             (f"{name}_formed_at_index", int(zone.formed_at_index)),
  277|             (f"{name}_age_bars", int(bar_index - zone.formed_at_index)),
  278|             # width in ATR multiples; None (not 0.0) when ATR is degenerate, because a
  279|             # zero-ATR width is UNDEFINED rather than "no width" — the opposite of the
  280|             # *_distance convention, and the distinction matters to the attribution program.
  281|             (f"{name}_width_atr", (hi - lo) / atr_abs if atr_abs and atr_abs > 0 else None),
  282|             (f"{name}_inside", bool(lo <= close <= hi)),
  283|             (f"{name}_distance", float(distance)),
  284|             (f"{name}_window_truncated", bool(window_truncated)),
  285|         ]
  286|     )

### runtime.bar_structure_snapshot:BarStructureEmitter._level_block  (src/runtime/bar_structure_snapshot.py:732-771)
  732|     def _level_block(self, close: float, atr_abs: float, *, empty: bool) -> "OrderedDict[str, Any]":
  733|         hist = self._d1.parent_history
  734|         if empty:
  735|             pdh_d = pdl_d = eqh_d = eql_d = 0.0
  736|             eqh_p = eql_p = 0.0
  737|             prev_day = None
  738|         else:
  739|             pdh_d, pdl_d = pdh_pdl_distance(close, hist, atr_abs)
  740|             eqh_d, eql_d = eqh_eql_distance(
  741|                 self._window,
  742|                 self._k,
  743|                 atr_abs,
  744|                 tolerance_atr=self.cfg.eqh_eql_tolerance_atr,
  745|                 max_swings=self.cfg.eqh_eql_max_swings,
  746|             )
  747|             eqh_p, eql_p = eqh_eql_present(
  748|                 self._window,
  749|                 self._k,
  750|                 atr_abs,
  751|                 tolerance_atr=self.cfg.eqh_eql_tolerance_atr,
  752|                 max_swings=self.cfg.eqh_eql_max_swings,
  753|             )
  754|             prev_day = hist[-1] if hist else None
  755|         out: "OrderedDict[str, Any]" = OrderedDict()
  756|         out["pdh_present"] = prev_day is not None
  757|         out["pdh_price"] = float(prev_day.high) if prev_day is not None else None
  758|         out["pdh_distance"] = float(pdh_d)
  759|         out["pdl_present"] = prev_day is not None
  760|         out["pdl_price"] = float(prev_day.low) if prev_day is not None else None
  761|         out["pdl_distance"] = float(pdl_d)
  762|         out["pdh_pdl_day_ts"] = prev_day.timestamp.isoformat() if prev_day is not None else None
  763|         # EQH/EQL presence comes from the canonical finder (levels.eqh_eql_present, FM-101/102).
  764|         # CORRECTED 2026-10-08 (CH-feature-semantic-fixes-v7): it was inferred from a non-zero
  765|         # distance, but eqh_eql_distance also returns 0.0 when price sits ON the cluster level, so
  766|         # "on the level" was recorded as "no cluster".
  767|         out["eqh_present"] = bool(eqh_p)
  768|         out["eqh_distance"] = float(eqh_d)
  769|         out["eql_present"] = bool(eql_p)
  770|         out["eql_distance"] = float(eql_d)
  771|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.bar_structure_snapshot:BarStructureEmitter._write  src/runtime/bar_structure_snapshot.py:798  `def _write(self, rec: "OrderedDict[str, Any]") -> None:`
- runtime.bar_structure_snapshot:BarStructureEmitter._choch_block  src/runtime/bar_structure_snapshot.py:773  `def _choch_block(self, bos: Optional[float], tb: Optional[float]) -> "OrderedDict[str, Any]":`  - CHoCH is JOINED from the canonical pipeline columns, never re-derived here.
- features.smc.order_block:_find_break_events  src/features/smc/order_block.py:40  `def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:`  - All (position, bullish) structural-break events in `bars`, oldest-first. A break at
- features.smc.fvg:find_active_fvg  src/features/smc/fvg.py:40  `def find_active_fvg(window: "Sequence[Candle]") -> Optional[Zone]:`  - The most recent UNFILLED FVG as of `window[-1]`. Pure; only inspects `window`.
- features.smc.fvg:fvg_distance  src/features/smc/fvg.py:66  `def fvg_distance(window: "Sequence[Candle]", atr: float) -> float:`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.order_block:find_active_order_block  src/features/smc/order_block.py:55  `def find_active_order_block(`  - The most recent UNMITIGATED order block as of `window[-1]`. Pure; only inspects
- features.smc.order_block:order_block_distance  src/features/smc/order_block.py:101  `def order_block_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.breaker:find_active_breaker  src/features/smc/breaker.py:25  `def find_active_breaker(`  - The most recent un-retested breaker as of `window[-1]`. A breaker exists once an OB's
- features.smc.breaker:breaker_distance  src/features/smc/breaker.py:83  `def breaker_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.mitigation:find_active_mitigation_block  src/features/smc/mitigation.py:25  `def find_active_mitigation_block(`  - The body-only inner zone of the most recent OB origin whose OUTER zone has already been
- features.smc.mitigation:mitigation_block_distance  src/features/smc/mitigation.py:76  `def mitigation_block_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.levels:pdh_pdl_distance  src/features/smc/levels.py:26  `def pdh_pdl_distance(close: float, d1_parent_history: "Sequence[Candle]", atr: float) -> tuple[float, float]:`  - (pdh_distance, pdl_distance) — signed, ATR-normalized, tanh-bounded distances from
TRIVIAL (omitted, <= 4 lines): BarStructureEmitter._advance_window

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6]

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


============================== PACKET A-0270 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0270 (tier A) - root runtime.bar_structure_snapshot:BarStructureEmitter.close
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarStructureEmitter.close -> BarStructureEmitter.flush
- Called from: runtime.bar_structure_snapshot:BarStructureEmitter._write
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### runtime.bar_structure_snapshot:BarStructureEmitter.close  (src/runtime/bar_structure_snapshot.py:816-843)
  816|     def close(self) -> dict:
  817|         """Flush and return a small run manifest."""
  818|         self.flush()
  819|         if self._manifest is not None:
  820|             from datetime import datetime, timezone
  821|             if self.cfg.write_parquet and self._rows:
  822|                 try:
  823|                     from utils.parquet_store import compact_jsonl, parquet_available, projection_path
  824|                     if parquet_available():
  825|                         pm = compact_jsonl(self._path, verify=True)
  826|                         self._manifest["parquet"] = {
  827|                             "path": projection_path(self._path).name,
  828|                             "rows": pm.get("rows"),
  829|                             "verified": pm.get("verified"),
  830|                         }
  831|                 except Exception as exc:  # noqa: BLE001 -- observation must never break a run
  832|                     logger.warning("run-trace parquet projection failed (JSONL kept): %s", exc)
  833|                     self._manifest["parquet"] = {"error": str(exc)}
  834|             self._manifest["status"] = "finished"
  835|             self._manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
  836|             self._manifest["rows"] = self._rows
  837|             self._write_manifest()
  838|         return {
  839|             "path": str(self._path),
  840|             "rows": self._rows,
  841|             "schema_version": self.cfg.schema_version,
  842|             "identity": dict(self._identity),
  843|         }

### runtime.bar_structure_snapshot:BarStructureEmitter.flush  (src/runtime/bar_structure_snapshot.py:804-814)
  804|     def flush(self) -> None:
  805|         if not self._buffer:
  806|             return
  807|         self._path.parent.mkdir(parents=True, exist_ok=True)
  808|         with self._path.open("a", encoding="utf-8", newline="\n") as fh:
  809|             for rec in self._buffer:
  810|                 fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
  811|         self._buffer.clear()
  812|         if self._manifest is not None:
  813|             self._manifest["rows"] = self._rows
  814|             self._write_manifest()
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:parquet_available  src/utils/parquet_store.py:84  `def parquet_available() -> bool:`  - True when pyarrow imported. Callers degrade to JSONL when False.
- utils.parquet_store:compact_jsonl  src/utils/parquet_store.py:442  `def compact_jsonl(`  - Build a Parquet projection of *src*. Returns the manifest.
- utils.parquet_store:projection_path  src/utils/parquet_store.py:89  `def projection_path(src: "Path | str") -> Path:`  - Sidecar location for *src*: `foo.jsonl` -> `foo.parquet` (file or dataset dir).
- runtime.bar_structure_snapshot:BarStructureEmitter._write_manifest  src/runtime/bar_structure_snapshot.py:383  `def _write_manifest(self) -> None:`  - Atomic replace so a live reader never sees a half-written manifest.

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


============================== PACKET A-0271 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0271 (tier A) - root runtime.baseline_capture:main
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _safe_label -> build_manifest -> load_production_bundle -> _config_enable_flag -> derive_execution_status -> _sha256_file -> compute_stack_version
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.baseline_capture:main  (src/runtime/baseline_capture.py:169-190)
  169| def main() -> int:
  170|     parser = argparse.ArgumentParser(description="Capture baseline manifest for current repo state.")
  171|     parser.add_argument("--label", default="phase0", help="Short tag included in output directory.")
  172|     parser.add_argument(
  173|         "--output-dir",
  174|         default="results/baseline",
  175|         help="Base directory for captured baseline bundle.",
  176|     )
  177|     args = parser.parse_args()
  178| 
  179|     root = REPO_ROOT
  180|     label = _safe_label(args.label)
  181|     manifest = build_manifest(root=root, label=label)
  182| 
  183|     run_id = f"{manifest['captured_at_utc']}_{label}"
  184|     out_dir = (root / args.output_dir / run_id).resolve()
  185|     out_dir.mkdir(parents=True, exist_ok=True)
  186| 
  187|     out_path = out_dir / "manifest.json"
  188|     out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=True), encoding="utf-8")
  189|     safe_print(f"[baseline_capture] wrote {out_path}")
  190|     return 0

### runtime.baseline_capture:build_manifest  (src/runtime/baseline_capture.py:72-161)
   72| def build_manifest(root: Path, label: str) -> dict[str, Any]:
   73|     models_dir = root / "models"
   74|     prod_cfg_path = root / "configs/production" / f"{PROD_VERSION}.json"
   75| 
   76|     timestamp_utc = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   77|     production_meta: dict[str, Any] | None
   78|     try:
   79|         production_meta = get_prod_metadata()
   80|     except Exception as exc:  # Defensive: baseline capture should still complete.
   81|         production_meta = {"_error": str(exc)}
   82| 
   83|     # ── Research Provenance Spine Phase 0 (config_layer/stack_version.py) ──────
   84|     # `load_production_bundle()` reconciles Selected (registry __active__) vs
   85|     # Enabled (WHO identity + HOW config flags) across ALL 6 model families — this
   86|     # replaces the previous 2-family get_active()/get_active_gaussian() view and,
   87|     # critically, hashes each family's ACTUAL resolved artifact_path rather than a
   88|     # hand-picked filename. That fixes a real bug: this module used to hash
   89|     # `models/zone_registry.json` (the v3 rollback artifact) unconditionally, while
   90|     # the active config's `feature_cluster_similarity_registry_path` has pointed at
   91|     # `models/zone_registry_v4_2026_07.json` since promotion — so the old
   92|     # `zone_registry_json_sha256` field pinned a file that was NOT what loaded.
   93|     families: dict[str, Any] = {}
   94|     bundle_divergences: tuple[str, ...] = ()
   95|     try:
   96|         bundle = load_production_bundle(repo_root=root, active_version=PROD_VERSION)
   97|         bundle_divergences = bundle.divergences
   98|         for family, member in bundle.members.items():
   99|             families[family] = {
  100|                 "selected_version": member.selected_version,
  101|                 "artifact_path": (
  102|                     str(member.artifact_path) if member.artifact_path else None
  103|                 ),
  104|                 "artifact_sha256": (
  105|                     _sha256_file(member.artifact_path) if member.artifact_path else None
  106|                 ),
  107|                 "execution_status": member.execution_status,
  108|                 "executes_checkpoint": member.executes_checkpoint,
  109|                 "contested": member.contested,
  110|             }
  111|     except Exception as exc:  # Defensive: baseline capture should still complete.
  112|         families = {"_error": str(exc)}
  113| 
  114|     stack_version: dict[str, Any]
  115|     try:
  116|         sv = compute_stack_version(repo_root=root, active_version=PROD_VERSION)
  117|         stack_version = {
  118|             "behavior_hash": sv.behavior_hash,
  119|             "provenance_hash": sv.provenance_hash,
  120|             "executing_families": list(sv.executing_families),
  121|             "divergences": list(sv.divergences),
  122|             "git_sha_reliable": sv.meta.get("git_sha_reliable"),
  123|         }
  124|     except StackVersionError as exc:
  125|         stack_version = {"_error": str(exc)}
  126| 
  127|     return {
  128|         "captured_at_utc": timestamp_utc,
  129|         "label": label,
  130|         "root": str(root.resolve()),
  131|         "schema": {
  132|             "schema_version": SCHEMA_VERSION,
  133|             "schema_hash": SCHEMA_HASH,
  134|             "feature_dim": CANONICAL_FEATURE_DIM,
  135|             "feature_count": len(CANONICAL_FEATURES),
  136|         },
  137|         "production": {
  138|             "version": PROD_VERSION,
  139|             "config_path": str(prod_cfg_path),
  140|             "config_sha256": _sha256_file(prod_cfg_path),
  141|             "metadata": production_meta,
  142|             "validation_final_score": (
  143|                 (production_meta or {}).get("validation_summary", {}).get("final_score")
  144|                 if isinstance(production_meta, dict)
  145|                 else None
  146|             ),
  147|         },
  148|         "models": {
  149|             # Retained for back-compat with any existing consumer of this shape —
  150|             # both are a strict subset of `families` below, which is now authoritative.
  151|             "active_main_model": get_active(),
  152|             "active_gaussian_model": get_active_gaussian(),
  153|             "registry_entries": _count_entries(models_dir / "registry.json"),
  154|             "gaussian_registry_entries": _count_entries(models_dir / "gaussian_registry.json"),
  155|             # All 6 families (feature_cluster_similarity/rr/rr_fusion/gaussian/bitnet/tradenet), each
  156|             # hashed at its BUNDLE-RESOLVED artifact path — not a hardcoded filename.
  157|             "families": families,
  158|             "bundle_divergences": list(bundle_divergences),
  159|         },
  160|         "stack_version": stack_version,
  161|     }

### config_layer.production_bundle:load_production_bundle  (src/config_layer/production_bundle.py:154-271)
  154| def load_production_bundle(
  155|     *,
  156|     repo_root: Path | None = None,
  157|     active_version: str | None = None,
  158| ) -> ProductionBundle:
  159|     """Read-only: reconcile registry + identity + production config into one snapshot.
  160| 
  161|     Never writes, never promotes, never raises on divergence (an unreadable active config does raise).
  162|     """
  163|     root = (repo_root or _REPO_ROOT).resolve()
  164| 
  165|     # Tier-0 runtime truth (CLAUDE.md §4.0) — the config the bundle describes.
  166|     from config_layer.production_config import get_active_version, get_full_config_dict
  167| 
  168|     version = active_version or get_active_version()
  169|     # EPIC-84: an unreadable / empty active config is an error, not an empty dict (no fallback).
  170|     cfg = get_full_config_dict(version)
  171|     if not cfg:
  172|         raise RuntimeError(f"production_bundle: config {version!r} is unreadable or empty")
  173| 
  174|     identity_doc = {}
  175|     try:
  176|         identity_doc = _load_identity_doc(root)
  177|     except ModelResolveError as exc:
  178|         logger.warning("production_bundle: identity unavailable: %s", exc)
  179| 
  180|     members: dict[str, BundleMember] = {}
  181|     bundle_divergences: list[str] = []
  182| 
  183|     for family in list_model_families():
  184|         divergences: list[str] = []
  185| 
  186|         # ── Selected (registry) ────────────────────────────────────────────
  187|         try:
  188|             resolved = resolve_model(family, require_identity_parity=False, repo_root=root)
  189|             selected_version = resolved.version
  190|             artifact = resolved.artifact_path
  191|             runtime_enabled = bool(resolved.spine_wired)
  192|         except ModelResolveError as exc:
  193|             divergences.append(f"registry resolution failed: {exc}")
  194|             selected_version, artifact, runtime_enabled = None, None, False
  195| 
  196|         # ── Enabled (identity, declared) ───────────────────────────────────
  197|         ident = {}
  198|         blk = identity_doc.get(_IDENTITY_KEY[family]) or {}
  199|         if isinstance(blk, dict):
  200|             ident = blk.get("identity") or {}
  201|         declared_status = ident.get("identity_status") if isinstance(ident, dict) else None
  202| 
  203|         # ── Enabled (config, effective) ────────────────────────────────────
  204|         key_path = _CONFIG_ENABLE_KEY.get(family)
  205|         config_enabled = _config_enable_flag(cfg, key_path) if key_path else None
  206|         config_key = ".".join(key_path) if key_path else None
  207| 
  208|         # A governing config flag is the EFFECTIVE truth; identity is the declared mirror.
  209|         effective_enabled = runtime_enabled if config_enabled is None else config_enabled
  210|         if config_enabled is not None and config_enabled != runtime_enabled:
  211|             divergences.append(
  212|                 f"config {config_key}={config_enabled} != identity runtime_enabled={runtime_enabled}"
  213|             )
  214| 
  215|         status = derive_execution_status(
  216|             selected=selected_version is not None, enabled=effective_enabled
  217|         )
  218|         contested = bool(declared_status and declared_status != status)
  219|         if contested:
  220|             divergences.append(
  221|                 f"identity_status declared={declared_status!r} but derived={status!r} "
  222|                 "(CONTESTED - executes_checkpoint withheld)"
  223|             )
  224| 
  225|         # Feature width, from BOTH authorities. They can disagree: on the active patch
  226|         # feature_cluster_similarity identity claims 39 while the v4 artifact's own feature_order lists 38
  227|         # (missing macd_hist_raw). Report both; never pick a winner here.
  228|         identity_dim = resolved.feature_schema_dim if selected_version else None
  229|         registry_dim = None
  230|         if selected_version:
  231|             try:
  232|                 from config_layer.model_resolver import enumerate_versions
  233| 
  234|                 for row in enumerate_versions(family, repo_root=root):
  235|                     if row.version == selected_version:
  236|                         registry_dim = row.declared_feature_dim
  237|                         break
  238|             except ModelResolveError:
  239|                 registry_dim = None
  240|         if (
  241|             identity_dim is not None
  242|             and registry_dim is not None
  243|             and identity_dim != registry_dim
  244|         ):
  245|             divergences.append(
  246|                 f"feature dim: identity={identity_dim} != registry artifact={registry_dim}"
  247|             )
  248| 
  249|         members[family] = BundleMember(
  250|             family=family,
  251|             selected_version=selected_version,
  252|             artifact_path=artifact,
  253|             artifact_exists=bool(artifact and artifact.exists()),
  254|             runtime_enabled=runtime_enabled,
  255|             config_enabled=config_enabled,
  256|             config_enable_key=config_key,
  257|             execution_status=status,
  258|             declared_identity_status=declared_status,
  259|             registry_feature_dim=registry_dim,
  260|             identity_feature_dim=identity_dim,
  261|             contested=contested,
  262|             divergences=tuple(divergences),
  263|         )
  264|         bundle_divergences.extend(f"{family}: {d}" for d in divergences)
  265| 
  266|     return ProductionBundle(
  267|         active_version=version,
  268|         members=members,
  269|         divergences=tuple(bundle_divergences),
  270|         meta={"repo_root": str(root), "authority": "NONE"},
  271|     )

### config_layer.production_bundle:_config_enable_flag  (src/config_layer/production_bundle.py:145-151)
  145| def _config_enable_flag(cfg: Mapping[str, Any], path: tuple[str, ...]) -> Optional[bool]:
  146|     node: Any = cfg
  147|     for key in path:
  148|         if not isinstance(node, Mapping) or key not in node:
  149|             return None
  150|         node = node[key]
  151|     return bool(node) if isinstance(node, bool) else None

### config_layer.production_bundle:derive_execution_status  (src/config_layer/production_bundle.py:77-85)
   77| def derive_execution_status(*, selected: bool, enabled: bool) -> str:
   78|     """Pure function of (Selected, Enabled) -> the v2.3 status token."""
   79|     if selected and enabled:
   80|         return STATUS_SELECTED_AND_ENABLED
   81|     if selected and not enabled:
   82|         return STATUS_SELECTED_NOT_ENABLED
   83|     if not selected and enabled:
   84|         return STATUS_ENABLED_WITHOUT_CHECKPOINT
   85|     return STATUS_ABSENT

### runtime.baseline_capture:_sha256_file  (src/runtime/baseline_capture.py:46-53)
   46| def _sha256_file(path: Path) -> str | None:
   47|     if not path.exists() or not path.is_file():
   48|         return None
   49|     h = hashlib.sha256()
   50|     with path.open("rb") as f:
   51|         for chunk in iter(lambda: f.read(1024 * 1024), b""):
   52|             h.update(chunk)
   53|     return h.hexdigest()

### config_layer.stack_version:compute_stack_version  (src/config_layer/stack_version.py:128-274)
  128| def compute_stack_version(
  129|     *,
  130|     repo_root: Path | None = None,
  131|     active_version: str | None = None,
  132| ) -> StackVersion:
  133|     """Read-only: compute (behavior_hash, provenance_hash) for the current stack.
  134| 
  135|     Never writes, never raises on divergence (mirrors `production_bundle`'s
  136|     report-don't-resolve discipline) — but DOES raise `StackVersionError` if a
  137|     required source file (config, ontology, identity doc) cannot be read at all,
  138|     because a hash computed over a partially-missing stack is worse than no hash.
  139|     """
  140|     root = (repo_root or _REPO_ROOT).resolve()
  141| 
  142|     from config_layer.production_bundle import load_production_bundle
  143|     from config_layer.production_config import get_active_version, get_full_config_dict
  144|     from features.registry import load_ontology, _ONTOLOGY_PATH
  145|     from features.feature_schema import (
  146|         SCHEMA_VERSION,
  147|         CANONICAL_FEATURE_DIM,
  148|         SCHEMA_HASH,
  149|     )
  150| 
  151|     version = active_version or get_active_version()
  152| 
  153|     # ── HOW ──────────────────────────────────────────────────────────────────
  154|     config_path = root / "configs" / "production" / f"{version}.json"
  155|     config_sha256 = _sha256_file(config_path)
  156|     if config_sha256 is None:
  157|         raise StackVersionError(f"cannot read production config: {config_path}")
  158|     try:
  159|         cfg = get_full_config_dict(version)
  160|     except Exception as exc:
  161|         raise StackVersionError(f"cannot parse production config {config_path}: {exc}") from exc
  162| 
  163|     # ── WHAT ─────────────────────────────────────────────────────────────────
  164|     ontology_sha256 = _sha256_file(_ONTOLOGY_PATH)
  165|     if ontology_sha256 is None:
  166|         raise StackVersionError(f"cannot read ontology: {_ONTOLOGY_PATH}")
  167|     try:
  168|         ontology = load_ontology()
  169|     except Exception as exc:
  170|         raise StackVersionError(f"cannot parse ontology {_ONTOLOGY_PATH}: {exc}") from exc
  171| 
  172|     behavior_slice = _ontology_behavior_slice(ontology)
  173|     ontology_behavior_hash = _sha256_json(behavior_slice)
  174|     ontology_version = ontology.get("version")
  175|     semantic_registry_version = (
  176|         (ontology.get("spec_schema") or {}).get("semantic_registry", {}).get("version")
  177|         if isinstance(ontology.get("spec_schema"), Mapping)
  178|         else None
  179|     )
  180| 
  181|     # ── WHO / bundle (Selected vs Enabled reconciliation — reused, not rebuilt) ──
  182|     bundle = load_production_bundle(repo_root=root, active_version=version)
  183| 
  184|     # ── active_models.yaml full-file provenance ─────────────────────────────
  185|     active_models_path = root / "active_models.yaml"
  186|     active_models_sha256 = _sha256_file(active_models_path)
  187|     if active_models_sha256 is None:
  188|         raise StackVersionError(f"cannot read WHO identity file: {active_models_path}")
  189|     try:
  190|         import yaml
  191| 
  192|         identity_doc = yaml.safe_load(active_models_path.read_text(encoding="utf-8")) or {}
  193|     except Exception as exc:
  194|         raise StackVersionError(f"cannot parse {active_models_path}: {exc}") from exc
  195|     who_schema_version = (identity_doc.get("meta") or {}).get("schema_version")
  196|     state_contract_schema_version = (
  197|         ((identity_doc.get("crt") or {}).get("runtime") or {}).get(
  198|             "state_contract_schema_version"
  199|         )
  200|     )
  201| 
  202|     # ── EXECUTION: candle_math / derived_math source + schema identity ──────
  203|     candle_math_path = root / "src" / "features" / "candle_math.py"
  204|     derived_math_path = root / "src" / "features" / "derived_math.py"
  205|     candle_math_sha256 = _sha256_file(candle_math_path)
  206|     derived_math_sha256 = _sha256_file(derived_math_path)
  207|     if candle_math_sha256 is None:
  208|         raise StackVersionError(f"cannot read {candle_math_path}")
  209|     if derived_math_sha256 is None:
  210|         raise StackVersionError(f"cannot read {derived_math_path}")
  211| 
  212|     # ── WHO-enabled: only families that actually execute a checkpoint ───────
  213|     who_enabled = tuple(
  214|         sorted(
  215|             (
  216|                 m.family,
  217|                 m.selected_version,
  218|                 _sha256_file(m.artifact_path) if m.artifact_path else None,
  219|             )
  220|             for m in bundle.members.values()
  221|             if m.executes_checkpoint
  222|         )
  223|     )
  224| 
  225|     behavior_components = {
  226|         "active_version": version,
  227|         "config_sha256": config_sha256,
  228|         "ontology_behavior_hash": ontology_behavior_hash,
  229|         "schema_version": SCHEMA_VERSION,
  230|         "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  231|         "schema_hash": SCHEMA_HASH,
  232|         "candle_math_sha256": candle_math_sha256,
  233|         "derived_math_sha256": derived_math_sha256,
  234|         "who_enabled": who_enabled,
  235|     }
  236|     behavior_hash = _sha256_json(behavior_components)
  237| 
  238|     # ── provenance: everything above + all families + full-file hashes ─────
  239|     all_families_status = tuple(
  240|         sorted(
  241|             (m.family, m.selected_version, m.execution_status, m.contested)
  242|             for m in bundle.members.values()
  243|         )
  244|     )
  245|     provenance_components = {
  246|         **behavior_components,
  247|         "ontology_sha256": ontology_sha256,
  248|         "ontology_version": ontology_version,
  249|         "semantic_registry_version": semantic_registry_version,
  250|         "active_models_sha256": active_models_sha256,
  251|         "who_schema_version": who_schema_version,
  252|         "state_contract_schema_version": state_contract_schema_version,
  253|         "all_families_status": all_families_status,
  254|         "bundle_divergences": bundle.divergences,
  255|     }
  256|     provenance_hash = _sha256_json(provenance_components)
  257| 
  258|     return StackVersion(
  259|         active_version=version,
  260|         behavior_hash=behavior_hash,
  261|         provenance_hash=provenance_hash,
  262|         executing_families=bundle.executing_families(),
  263|         divergences=bundle.divergences,
  264|         components=provenance_components,
  265|         meta={
  266|             "repo_root": str(root),
  267|             "authority": "NONE",
  268|             # Working tree structurally diverges from HEAD (untracked files imported
  269|             # by tracked modules) — a bare git SHA would be a false pin. This module
  270|             # deliberately does NOT compute one; callers needing git provenance must
  271|             # verify tree cleanliness themselves before trusting a SHA.
  272|             "git_sha_reliable": False,
  273|         },
  274|     )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- core.model_registry:get_active  src/core/model_registry.py:1353  `def get_active() -> Optional[str]:`
- core.model_registry:get_active_gaussian  src/core/model_registry.py:1381  `def get_active_gaussian() -> Optional[str]:`
- runtime.baseline_capture:_count_entries  src/runtime/baseline_capture.py:65  `def _count_entries(path: Path) -> int:`
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- config_layer.model_resolver:_load_identity_doc  src/config_layer/model_resolver.py:102  `def _load_identity_doc(repo_root: Path) -> dict:`
- config_layer.model_resolver:list_model_families  src/config_layer/model_resolver.py:456  `def list_model_families() -> list[str]:`  - Every resolvable family, deterministically ordered.
- config_layer.model_resolver:resolve_model  src/config_layer/model_resolver.py:246  `def resolve_model(`  - Resolve a model family to its registry-active artifact.
- config_layer.model_resolver:enumerate_versions  src/config_layer/model_resolver.py:461  `def enumerate_versions(`  - All versions in a family's registry, sorted by version (deterministic).
- config_layer.stack_version:_sha256_file  src/config_layer/stack_version.py:69  `def _sha256_file(path: Path) -> Optional[str]:`
TRIVIAL (omitted, <= 4 lines): _safe_label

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


============================== PACKET A-0272 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0272 (tier A) - root runtime.crt_bar_driver:HTFBuilder.current_htf_id
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HTFBuilder.current_htf_id -> HTFBuilder.completed_window [i] -> HTFBuilder.push [i] -> HTFBuilder.parent_candle [i] -> HTFBuilder.parent_history [i] -> GapDetector.check [i] -> SessionLabeler.__call__ [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_bar_driver:HTFBuilder.push  (src/runtime/crt_bar_driver.py:83-113)
   83|     def push(self, candle: Candle) -> bool:
   84|         if self._clock_basis == "calendar":
   85|             # Mirrors features.parent_candle.ParentCandleBuilder.push() exactly: the first
   86|             # candle only seeds `_cal_key` (no spurious "closed" signal on a 1-candle
   87|             # buffer); a period boundary closes the PRIOR buffer and starts a fresh one
   88|             # with the boundary-crossing candle.
   89|             from features.calendar_periods import period_key
   90|             key = period_key(candle.timestamp, self._calendar_rule, self._calendar)
   91|             if self._cal_key is None:
   92|                 self._cal_key = key
   93|                 self._buffer  = [candle]
   94|                 return False
   95|             if key != self._cal_key:
   96|                 self._htf_idx    += 1
   97|                 self._complete    = self._buffer[:]
   98|                 self._complete_id = f"{self.instrument}-HTFCAL-{self._cal_key.isoformat()}"
   99|                 self._cal_key     = key
  100|                 self._buffer      = [candle]
  101|                 return True
  102|             self._buffer.append(candle)
  103|             return False
  104| 
  105|         # count basis (unchanged, byte-identical to pre-G2 behaviour)
  106|         self._buffer.append(candle)
  107|         if len(self._buffer) >= self.candles_per_htf:
  108|             self._htf_idx    += 1
  109|             self._complete    = self._buffer[:]
  110|             self._complete_id = f"{self.instrument}-HTF-{self._htf_idx:06d}"
  111|             self._buffer      = []
  112|             return True
  113|         return False

### runtime.crt_bar_driver:HTFBuilder.parent_candle  (src/runtime/crt_bar_driver.py:133-140)
  133|     def parent_candle(self) -> Candle | None:
  134|         """OHLC aggregate of the current `_complete` window, or None before the first
  135|         close. Real open/high/low/close/volume — unlike `current_htf_id` (an opaque id
  136|         string) or `seed_candles()` (the raw child list), this is an actual candle."""
  137|         if not self._complete:
  138|             return None
  139|         from features.parent_candle import _aggregate
  140|         return _aggregate(self._complete, self._complete[0].timestamp, self._htf_idx - 1)

### runtime.crt_bar_driver:HTFBuilder.parent_history  (src/runtime/crt_bar_driver.py:143-149)
  143|     def parent_history(self) -> list[Candle]:
  144|         """The single most recently closed window as a one-item list (oldest-first
  145|         convention, matching `ParentCandleBuilder.parent_history`), or `[]` before the
  146|         first close. Named/shaped identically to `ParentCandleBuilder.parent_history` for
  147|         call-site symmetry — it is NOT a multi-period ring; see the note above."""
  148|         pc = self.parent_candle
  149|         return [pc] if pc is not None else []

### runtime.crt_bar_driver:GapDetector.check  (src/runtime/crt_bar_driver.py:169-192)
  169|     def check(self, candle: Candle) -> tuple[bool, str]:
  170|         """Returns (gap_detected, reason_string)."""
  171|         if not self.enabled:
  172|             return False, ""
  173| 
  174|         if self._last_ts is None:
  175|             self._last_ts = candle.timestamp
  176|             return False, ""
  177| 
  178|         gap = candle.timestamp - self._last_ts
  179|         gap_mins = gap.total_seconds() / 60
  180| 
  181|         self._last_ts = candle.timestamp
  182| 
  183|         if gap_mins > self.gap_minutes:
  184|             reason = (
  185|                 f"Session gap detected: {gap_mins:.0f}min > {self.gap_minutes}min "
  186|                 f"({self._last_ts.strftime('%Y-%m-%d %H:%M')} → "
  187|                 f"{candle.timestamp.strftime('%Y-%m-%d %H:%M')})"
  188|             )
  189|             self.log.info(f"GAP RESET | {reason}")
  190|             return True, reason
  191| 
  192|         return False, ""

### runtime.crt_bar_driver:SessionLabeler.__call__  (src/runtime/crt_bar_driver.py:214-227)
  214|     def __call__(self, ts: datetime) -> str:
  215|         if self._basis == "exchange_local":   # [K23 F2]
  216|             from features.broker_clock import (
  217|                 exchange_sessions_at, parse_exchange_session_windows)
  218|             if self._exchange_windows_parsed is None:
  219|                 self._exchange_windows_parsed = parse_exchange_session_windows(
  220|                     self._exchange_session_windows)   # parsed once, not per candle
  221|             hits = exchange_sessions_at(ts, self._exchange_windows_parsed)
  222|             return hits[0] if hits else "OFF_SESSION"
  223|         t = ts.time()
  224|         for name, (start, end) in self._session_windows.items():
  225|             if start <= t <= end:
  226|                 return name
  227|         return "OFF_SESSION"
STUBS (callees outside this flow - signature + first docstring line only)
- features.calendar_periods:period_key  src/features/calendar_periods.py:144  `def period_key(ts: datetime, rule: str, calendar=None):`  - Unified bucket key for ANY supported rule (hour-grid or calendar).
- features.parent_candle:_aggregate  src/features/parent_candle.py:41  `def _aggregate(children: list, timestamp, index: int) -> "Candle":`  - Shared OHLC aggregation — identical contract to `resample._emit` /
- features.broker_clock:parse_exchange_session_windows  src/features/broker_clock.py:133  `def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:`  - Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.
- features.broker_clock:exchange_sessions_at  src/features/broker_clock.py:162  `def exchange_sessions_at(`  - Names of every session whose EXCHANGE-local window contains this bar, in declared order.
TRIVIAL (omitted, <= 4 lines): HTFBuilder.current_htf_id, HTFBuilder.completed_window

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


============================== PACKET A-0273 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0273 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTBarDriver.__init__ -> GapDetector.__init__ -> CRTShadowEngine.__init__ [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_bar_driver:CRTBarDriver.__init__  (src/runtime/crt_bar_driver.py:242-267)
  242|     def __init__(self, engine: CRTEngine, *, htf: HTFBuilder, parent_feed,
  243|                  gap_reset_minutes: int, gap_reset_enabled: bool,
  244|                  warmup_candles: int, htf_candles_per_range: int, bar_minutes: int,
  245|                  simulated_spread_pct: float, session_fn: Callable[[datetime], str],
  246|                  log: Optional[logging.Logger] = None):
  247|         self.engine = engine
  248|         self.htf = htf
  249|         self.parent_feed = parent_feed
  250|         # Constructed here (not injected) so the terminal-reason scanner
  251|         # (semantics.registry.reset_reason_literals) resolves the gap reset's reason literal.
  252|         self.gap_detector = GapDetector(gap_reset_minutes, gap_reset_enabled)
  253|         self._warmup_candles = int(warmup_candles)
  254|         self._htf_candles_per_range = int(htf_candles_per_range)
  255|         self._bar_minutes = int(bar_minutes)
  256|         self._spread_pct = float(simulated_spread_pct)
  257|         self._session_fn = session_fn
  258|         self._log = log or logging.getLogger("CRT.BarDriver")
  259|         self.candle_idx = 0
  260|         self.warmup_done = False
  261|         self.initialised = False
  262|         # [Phase 0b] HTF window position tracking (1-based within candles_per_range window)
  263|         self.htf_pos = 0
  264|         self.htf_remaining = self._htf_candles_per_range
  265|         self._prev_htf_id = ""
  266|         #: ParentCRTFeed.push()'s return on the last advanced bar (observation only).
  267|         self.parent_closed: Any = None
TRIVIAL (omitted, <= 4 lines): GapDetector.__init__, CRTShadowEngine.__init__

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


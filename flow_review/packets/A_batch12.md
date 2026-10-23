
============================== PACKET A-0299 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0299 (tier A) - root runtime.parent_crt_feed:ParentCRTFeed.rule
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCRTFeed.rule -> ParentCRTFeed.bias [i] -> ParentCRTFeed.state [i] -> ParentCRTFeed.track [i] -> ParentCRTFeed.htf_state [i] -> ParentCRTFeed.objective [i] -> ParentCRTFeed.last_range_ratio [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF

CODE (only these functions are under review; STUBS are context only)
### runtime.parent_crt_feed:ParentCRTFeed.last_range_ratio  (src/runtime/parent_crt_feed.py:103-121)
  103|     def last_range_ratio(self) -> Optional[float]:
  104|         """The parent range ratio `curr_range / prev_range` behind the CURRENT `htf_state`,
  105|         or None before two parents have closed.
  106| 
  107|         OBSERVATION ONLY (CH-v3-unified-market-structure-v1). `classify_htf_state` computes
  108|         this ratio at `htf_state.py:96` and returns only the enum, so the magnitude that
  109|         decided ACCUMULATION vs DISTRIBUTION vs EXPANSION is otherwise unrecoverable
  110|         downstream. Pure and derived — it reads `parent_history` (the same two already-closed
  111|         parents `push` passed to `classify_htf_state`) and stores no new state, so no decision
  112|         path can observe it and nothing here can drift from the classifier. The `prev_range > 0`
  113|         fallback deliberately mirrors `htf_state.py:96` exactly rather than returning None, so
  114|         the emitted value always equals the ratio the classifier actually used.
  115|         """
  116|         hist = self._builder.parent_history
  117|         if len(hist) < 2:
  118|             return None
  119|         prev, curr = hist[-2], hist[-1]
  120|         prev_range = prev.high - prev.low
  121|         return (curr.high - curr.low) / prev_range if prev_range > 0 else 1.0
TRIVIAL (omitted, <= 4 lines): ParentCRTFeed.rule, ParentCRTFeed.bias, ParentCRTFeed.state, ParentCRTFeed.track, ParentCRTFeed.htf_state, ParentCRTFeed.objective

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


============================== PACKET A-0300 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0300 (tier A) - root runtime.parent_crt_feed:ParentCRTFeed.push
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCRTFeed.push -> classify_htf_state -> resolve_objective -> ParentCRTTrack.on_parent_close [i] -> ParentCRTTrack._become_c1 -> ParentCRTTrack._detect_parent_sweep -> ParentCRTTrack._directional_impulse_confirmed
- Called from: research.sujan_crt.vetoes:_state, semantics.trading.roles:objective_role
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### runtime.parent_crt_feed:ParentCRTFeed.push  (src/runtime/parent_crt_feed.py:123-151)
  123|     def push(self, candle) -> bool:
  124|         """Feed one child candle. Returns True iff a parent just closed and the
  125|         track advanced on that closed parent."""
  126|         closed = self._builder.push(candle)
  127|         if not closed:
  128|             return False
  129|         parent = self._builder.parent_candle
  130|         if parent is None:  # pragma: no cover — push True always appends history
  131|             raise RuntimeError("ParentCRTFeed: builder reported a close with no parent_candle")
  132|         if self._prev_parent is not None:
  133|             self._htf_state = classify_htf_state(
  134|                 self._prev_parent, parent, self._thresholds
  135|             )
  136|         else:
  137|             self._htf_state = HTFState.UNKNOWN
  138|         prev = self._track.state
  139|         self._track.on_parent_close(parent)
  140|         self._objective = resolve_objective(
  141|             self._track.bias, self._track.range, parent.close
  142|         )
  143|         self._prev_parent = parent
  144|         if self._track.state != prev:
  145|             logger.info(
  146|                 "parent_crt %s %s -> %s bias=%s htf=%s obj=%s ts=%s",
  147|                 self._rule, prev.name, self._track.state.name,
  148|                 self._track.bias.value, self._htf_state.value,
  149|                 self._objective.status.value, parent.timestamp,
  150|             )
  151|         return True

### config_layer.htf_state:classify_htf_state  (src/config_layer/htf_state.py:88-113)
   88| def classify_htf_state(
   89|     prev: "Candle",
   90|     curr: "Candle",
   91|     thresholds: HTFStateThresholds,
   92| ) -> HTFState:
   93|     """Classify `curr` against `prev`. Both must be already-closed parents."""
   94|     prev_range = prev.high - prev.low
   95|     curr_range = curr.high - curr.low
   96|     ratio = curr_range / prev_range if prev_range > 0 else 1.0
   97|     broke_high = curr.close > prev.high
   98|     broke_low = curr.close < prev.low
   99|     inside = (not broke_high) and (not broke_low)
  100|     prev_bull = prev.close > prev.open
  101|     opposite_break = (prev_bull and broke_low) or ((not prev_bull) and broke_high)
  102| 
  103|     if opposite_break:
  104|         return HTFState.REVERSAL
  105|     if (broke_high or broke_low) and ratio >= thresholds.expansion_min_range_ratio:
  106|         return HTFState.EXPANSION
  107|     if broke_high or broke_low:
  108|         return HTFState.EXPANSION
  109|     if inside and ratio >= thresholds.distribution_min_range_ratio:
  110|         return HTFState.DISTRIBUTION
  111|     if inside and ratio <= thresholds.accumulation_max_range_ratio:
  112|         return HTFState.ACCUMULATION
  113|     return HTFState.ACCUMULATION

### config_layer.htf_state:resolve_objective  (src/config_layer/htf_state.py:116-142)
  116| def resolve_objective(
  117|     bias: Direction,
  118|     rng: Optional["ParentRange"],
  119|     last_close: Optional[float],
  120| ) -> Objective:
  121|     """NONE until C3 bias exists. Then EXISTS / ACHIEVED / INVALIDATED vs C1 bounds."""
  122|     if bias is Direction.NONE or rng is None or last_close is None:
  123|         return Objective(status=ObjectiveStatus.NONE, direction=Direction.NONE)
  124|     if bias is Direction.LONG:
  125|         target, invalidate_at = rng.h_ref, rng.l_ref
  126|         if last_close >= target:
  127|             status = ObjectiveStatus.ACHIEVED
  128|         elif last_close < invalidate_at:
  129|             status = ObjectiveStatus.INVALIDATED
  130|         else:
  131|             status = ObjectiveStatus.EXISTS
  132|         return Objective(status, bias, target, invalidate_at)
  133|     if bias is Direction.SHORT:
  134|         target, invalidate_at = rng.l_ref, rng.h_ref
  135|         if last_close <= target:
  136|             status = ObjectiveStatus.ACHIEVED
  137|         elif last_close > invalidate_at:
  138|             status = ObjectiveStatus.INVALIDATED
  139|         else:
  140|             status = ObjectiveStatus.EXISTS
  141|         return Objective(status, bias, target, invalidate_at)
  142|     return Objective(status=ObjectiveStatus.NONE, direction=Direction.NONE)

### config_layer.parent_crt:ParentCRTTrack.on_parent_close  (src/config_layer/parent_crt.py:112-148)
  112|     def on_parent_close(self, parent: "Candle") -> CRTState:
  113|         """Feed exactly one newly-closed parent candle. Returns the resulting state.
  114| 
  115|         Advances the disjoint C1/C2/C3 sub-graph by exactly one legal edge per call —
  116|         never more than one transition per candle, matching how the M15 engine's own
  117|         `process_candle` advances its state machine one bar at a time."""
  118|         if self._range is None:
  119|             # First candle this track has ever seen -> establishes the initial C1.
  120|             self._become_c1(parent)
  121|             return self._state
  122| 
  123|         if self._state == CRTState.RANGE_C1:
  124|             sweep = self._detect_parent_sweep(parent, self._range)
  125|             if sweep is not None:
  126|                 self._sweep = sweep
  127|                 self._state = CRTState.MANIPULATION_C2
  128|             else:
  129|                 # RANGE_C1 -> RANGE_C1 self-loop: roll the reference forward.
  130|                 self._become_c1(parent)
  131|             return self._state
  132| 
  133|         if self._state == CRTState.MANIPULATION_C2:
  134|             assert self._sweep is not None and self._range is not None
  135|             if self._directional_impulse_confirmed(parent, self._sweep):
  136|                 self._state = CRTState.DISTRIBUTION_C3
  137|             else:
  138|                 # MANIPULATION_C2 -> RANGE_C1: sweep didn't confirm; restart from here.
  139|                 self._become_c1(parent)
  140|             return self._state
  141| 
  142|         if self._state == CRTState.DISTRIBUTION_C3:
  143|             # DISTRIBUTION_C3 -> RANGE_C1 is the ONLY legal edge (VALID_TRANSITIONS) —
  144|             # the narrative always restarts fresh from the candle after distribution.
  145|             self._become_c1(parent)
  146|             return self._state
  147| 
  148|         raise AssertionError(f"ParentCRTTrack: unreachable state {self._state!r}")   # pragma: no cover

### config_layer.parent_crt:ParentCRTTrack._detect_parent_sweep  (src/config_layer/parent_crt.py:157-167)
  157|     def _detect_parent_sweep(self, candle: "Candle", rng: ParentRange) -> Optional[ParentSweepEvent]:
  158|         """Boundary-cross-then-close-back-inside, at parent scale. Mirrors
  159|         `RangeDetector.detect_sweep`'s geometry (crt_engine_v2.py) exactly, reimplemented
  160|         against a `ParentRange` rather than the M15 engine's `Range`."""
  161|         swept_high = _swept_high(candle.high, candle.close, rng.h_ref)
  162|         swept_low = _swept_low(candle.low, candle.close, rng.l_ref)
  163|         if not swept_high and not swept_low:
  164|             return None
  165|         direction = Direction.SHORT if swept_high else Direction.LONG
  166|         price = candle.high if swept_high else candle.low
  167|         return ParentSweepEvent(direction=direction, price=price, candle_index=candle.index)

### config_layer.parent_crt:ParentCRTTrack._directional_impulse_confirmed  (src/config_layer/parent_crt.py:169-179)
  169|     def _directional_impulse_confirmed(self, candle: "Candle", sweep: ParentSweepEvent) -> bool:
  170|         """The F-074 directional displacement contract, reimplemented at parent scale:
  171|         LONG (low swept) needs a bullish close above the sweep price; SHORT (high swept)
  172|         needs a bearish close below it. Unsigned/energy-only impulses do not qualify —
  173|         matching `try_sweep_to_displacement`'s CH-directional-displacement-contract
  174|         (crt_engine_v2.py, user-authorized 2026-08-13)."""
  175|         if sweep.direction == Direction.LONG:
  176|             return _directional_impulse(candle.open, candle.close, sweep.price, is_long=True)
  177|         if sweep.direction == Direction.SHORT:
  178|             return _directional_impulse(candle.open, candle.close, sweep.price, is_long=False)
  179|         return False
STUBS (callees outside this flow - signature + first docstring line only)
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- structure.predicates:directional_impulse  src/structure/predicates.py:95  `def directional_impulse(`  - The F-074 directional displacement contract (user-authorized 2026-08-13).
TRIVIAL (omitted, <= 4 lines): ParentCRTTrack._become_c1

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


============================== PACKET A-0301 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0301 (tier A) - root runtime.parent_crt_feed:ParentCRTFeed.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCRTFeed.from_prod_config -> _require
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF

CODE (only these functions are under review; STUBS are context only)
### runtime.parent_crt_feed:ParentCRTFeed.from_prod_config  (src/runtime/parent_crt_feed.py:154-197)
  154|     def from_prod_config(cls, calendar=None) -> Optional["ParentCRTFeed"]:
  155|         """None when `parent_crt.enabled` is false. Raises on missing/illegal keys.
  156|         `calendar`: the run's market calendar (features.market_calendar.CalendarSpec)."""
  157|         section = get_prod_section("parent_crt")
  158|         enabled = bool(_require(section, "enabled"))
  159|         timeframe = str(_require(section, "timeframe"))
  160|         mode = str(_require(section, "bias_gate_mode"))
  161|         if mode != _IMPLEMENTED_BIAS_MODE:
  162|             raise ValueError(
  163|                 f"parent_crt.bias_gate_mode={mode!r} is not implemented "
  164|                 f"(only {_IMPLEMENTED_BIAS_MODE!r} exists on CRTEngine.process_candle)"
  165|             )
  166|         if timeframe not in SUPPORTED_RULES:
  167|             raise ValueError(
  168|                 f"parent_crt.timeframe={timeframe!r} is not a parent rule "
  169|                 f"(expected one of {sorted(SUPPORTED_RULES)})"
  170|             )
  171|         htf_cfg = _require(section, "htf_state")
  172|         if not isinstance(htf_cfg, dict):
  173|             raise TypeError("parent_crt.htf_state must be a mapping")
  174|         thresholds = HTFStateThresholds(
  175|             expansion_min_range_ratio=float(
  176|                 _require(htf_cfg, "expansion_min_range_ratio")
  177|             ),
  178|             accumulation_max_range_ratio=float(
  179|                 _require(htf_cfg, "accumulation_max_range_ratio")
  180|             ),
  181|             distribution_min_range_ratio=float(
  182|                 _require(htf_cfg, "distribution_min_range_ratio")
  183|             ),
  184|         )
  185|         obj_cfg = _require(section, "objective_gate")
  186|         if not isinstance(obj_cfg, dict):
  187|             raise TypeError("parent_crt.objective_gate must be a mapping")
  188|         obj_mode = str(_require(obj_cfg, "mode"))
  189|         _require(obj_cfg, "enabled")
  190|         if obj_mode != "allow_exists_only":
  191|             raise ValueError(
  192|                 f"parent_crt.objective_gate.mode={obj_mode!r} is not implemented "
  193|                 "(only 'allow_exists_only' exists)"
  194|             )
  195|         if not enabled:
  196|             return None
  197|         return cls(timeframe, thresholds, calendar)

### runtime.parent_crt_feed:_require  (src/runtime/parent_crt_feed.py:49-55)
   49| def _require(section: dict, key: str) -> object:
   50|     if key not in section:
   51|         raise KeyError(
   52|             f"parent_crt.{key} is required (no silent default). "
   53|             "Add it to the production config parent_crt section."
   54|         )
   55|     return section[key]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls, config_layer.htf_state.HTFStateThresholds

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


============================== PACKET A-0302 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0302 (tier A) - root runtime.unified_replay_harness:main
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_unified_replay -> _materialize_month_window_csv -> _resolve_timestamp_series -> _derive_symbol_from_data_path -> _build_backtest_v2_config -> run_backtest -> _derive_symbol_from_data_path
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### runtime.unified_replay_harness:main  (src/runtime/unified_replay_harness.py:251-286)
  251| def main() -> int:
  252|     ap = argparse.ArgumentParser(description="Unified replay harness (v2 truth + BitNet gate modes)")
  253|     ap.add_argument("--config", default="configs/production/v1_multi_2026_03.json")
  254|     ap.add_argument("--data", required=True)
  255|     ap.add_argument("--months", type=int, default=None)
  256|     ap.add_argument("--output-dir", default="results/alignment")
  257|     args = ap.parse_args()
  258| 
  259|     with open(args.config, encoding="utf-8") as f:
  260|         config = json.load(f)
  261| 
  262|     data_path = Path(args.data)
  263|     if data_path.is_dir():
  264|         csv_files = sorted(data_path.glob("*.csv"))
  265|         if not csv_files:
  266|             safe_print(f"No CSV files found in {data_path}")
  267|             return 1
  268|         reports = []
  269|         for csv_file in csv_files:
  270|             report = run_unified_replay(
  271|                 config,
  272|                 str(csv_file),
  273|                 output_dir=args.output_dir,
  274|                 months=args.months,
  275|             )
  276|             reports.append({"report_path": report.get("report_path"), "instrument": report.get("instrument")})
  277|         safe_print(json.dumps(reports, indent=2))
  278|     else:
  279|         report = run_unified_replay(
  280|             config,
  281|             str(data_path),
  282|             output_dir=args.output_dir,
  283|             months=args.months,
  284|         )
  285|         safe_print(json.dumps({"report_path": report.get("report_path"), "instrument": report.get("instrument")}, indent=2))
  286|     return 0

### runtime.unified_replay_harness:run_unified_replay  (src/runtime/unified_replay_harness.py:189-248)
  189| def run_unified_replay(
  190|     config: dict,
  191|     data_path: str,
  192|     output_dir: str = "results/alignment",
  193|     months: int | None = None,
  194| ) -> dict:
  195|     effective_data_path = data_path
  196|     if months is not None:
  197|         effective_data_path = _materialize_month_window_csv(data_path, months, output_dir)
  198| 
  199|     instrument = _derive_symbol_from_data_path(effective_data_path)
  200|     ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
  201| 
  202|     out_base = Path(output_dir)
  203|     out_base.mkdir(parents=True, exist_ok=True)
  204| 
  205|     # Layer A: execution-truth metrics from backtest_v2
  206|     bt_cfg = _build_backtest_v2_config(config, instrument)
  207|     loader = CandleLoader(effective_data_path, instrument)
  208|     runner_v2 = BacktestRunner(bt_cfg, csv_path=effective_data_path)
  209|     metrics_v2 = runner_v2.run(
  210|         loader.stream(),
  211|         loader.count(),
  212|         output_dir=str(out_base / f"{instrument}_{ts}_v2_truth"),
  213|     )
  214| 
  215|     # Layer B: gate-mode comparisons (raises if BitNet model file is missing)
  216|     modes = ["hard_gate", "score_only_audit", "force_accept_baseline"]
  217|     gate_results = {}
  218|     try:
  219|         for mode in modes:
  220|             rows = run_backtest_bitnet(config, effective_data_path, gate_mode=mode, months=None)
  221|             gate_results[mode] = {
  222|                 "summary": _summarize_bitnet_results(rows),
  223|                 "sample_rows": rows[:25],
  224|             }
  225|     except FileNotFoundError as exc:
  226|         raise FileNotFoundError(
  227|             f"Unified replay requires a BitNet model but none was found: {exc}. "
  228|             f"Train one with: python scripts/training/train_bitnet.py --csv data/*.csv"
  229|         ) from exc
  230| 
  231|     report = {
  232|         "created_at_utc": datetime.now(timezone.utc).isoformat(),
  233|         "data_path": data_path,
  234|         "effective_data_path": effective_data_path,
  235|         "months_window": months,
  236|         "instrument": instrument,
  237|         "schema_hash": config.get("schema_hash"),
  238|         "config_version": config.get("version"),
  239|         "execution_truth_v2": metrics_v2.to_dict(),
  240|         "gate_modes": gate_results,
  241|     }
  242| 
  243|     out_path = out_base / f"{instrument}_{ts}_unified_report.json"
  244|     with open(out_path, "w", encoding="utf-8") as f:
  245|         json.dump(report, f, indent=2)
  246| 
  247|     report["report_path"] = str(out_path)
  248|     return report

### runtime.unified_replay_harness:_materialize_month_window_csv  (src/runtime/unified_replay_harness.py:69-112)
   69| def _materialize_month_window_csv(data_path: str, months: int, output_dir: str) -> str:
   70|     if months <= 0:
   71|         raise ValueError(f"months must be > 0, got {months}")
   72| 
   73|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   74|     parent = _corpus_load(data_path, sequence_check=False)
   75|     df = parent.frame()                       # canonical UTC `timestamp` + audit `source_timestamp`
   76|     ts = _resolve_timestamp_series(df)
   77|     if ts.isna().all():
   78|         raise ValueError("Timestamp parse failed for all rows; cannot apply month filter.")
   79| 
   80|     max_ts = ts.max()
   81|     cutoff = max_ts - pd.DateOffset(months=months)
   82|     # CH-corpus-clock-contract-v1 (contract §13): the window is cut on canonical UTC but WRITTEN in
   83|     # the parent's SOURCE representation, so its bytes are a true sub-range of the parent and it
   84|     # inherits the parent's declared clock through the sidecar below (never a fresh guess — the
   85|     # pytest tmp tree used to make a window look like a UTC corpus).
   86|     kept = df.loc[ts >= cutoff].copy()
   87|     window_start_utc = str(kept["timestamp"].iloc[0]) if len(kept) else ""
   88|     window_end_utc = str(kept["timestamp"].iloc[-1]) if len(kept) else ""
   89|     out_df = parent.to_source_rows(kept).reset_index(drop=True)
   90| 
   91|     out_dir = Path(output_dir) / "filtered_inputs"
   92|     out_dir.mkdir(parents=True, exist_ok=True)
   93|     stem = Path(data_path).stem
   94|     out_path = out_dir / f"{stem}_last_{months}m.csv"
   95|     out_df.to_csv(out_path, index=False)
   96|     # CH-corpus-ssot: a month window is a DERIVED corpus. Its parent identity is written next to
   97|     # it so every artifact built on the window can name the authoritative corpus it came from.
   98|     import json as _json
   99| 
  100|     import hashlib as _hashlib
  101| 
  102|     (out_path.with_suffix(".parent.json")).write_text(_json.dumps({
  103|         "derived_from": parent.provenance(),
  104|         "parent_dataset_id": parent.dataset_id,
  105|         "derived_corpus_sha256": _hashlib.sha256(out_path.read_bytes()).hexdigest(),
  106|         "window_start_utc": window_start_utc,
  107|         "window_end_utc": window_end_utc,
  108|         "selection_rule": f"last {months} month(s) by canonical-UTC timestamp, cutoff {cutoff}",
  109|         "clock_inherited_from": parent.sha256,
  110|         "rows": int(len(out_df)),
  111|     }, indent=2, default=str), encoding="utf-8")
  112|     return str(out_path)

### runtime.unified_replay_harness:_resolve_timestamp_series  (src/runtime/unified_replay_harness.py:51-66)
   51| def _resolve_timestamp_series(df: pd.DataFrame) -> pd.Series:
   52|     lower_map = {str(c).strip().lower(): c for c in df.columns}
   53| 
   54|     single_candidates = ["timestamp", "datetime", "date time", "open time"]
   55|     for key in single_candidates:
   56|         if key in lower_map:
   57|             return pd.to_datetime(df[lower_map[key]], errors="coerce")
   58| 
   59|     if "date" in lower_map and "time" in lower_map:
   60|         merged = df[lower_map["date"]].astype(str) + " " + df[lower_map["time"]].astype(str)
   61|         return pd.to_datetime(merged, errors="coerce")
   62| 
   63|     raise ValueError(
   64|         "Could not resolve timestamp column. Expected one of "
   65|         "timestamp/datetime/date time/open time or date+time."
   66|     )

### runtime.unified_replay_harness:_build_backtest_v2_config  (src/runtime/unified_replay_harness.py:115-135)
  115| def _build_backtest_v2_config(config: dict, instrument: str) -> BacktestConfig:
  116|     # F-057 fix (2026-07-29): route through the governed loader (production JSON
  117|     # params/crt_engine merge) instead of the bare router profile, so this
  118|     # programmatic path matches what the CLI would build for the same instrument.
  119|     from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
  120|     from config_layer.strict_config import require_section
  121|     # EPIC-84: `config` is a production config JSON; its `params` section is required.
  122|     params = dict(require_section(config, "params", consumer="unified_replay_harness"))
  123| 
  124|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  125|     if params:
  126|         crt_cfg = ConfigBuilder.from_existing(instrument, crt_cfg, extra_overrides=params)
  127| 
  128|     return BacktestConfig.from_prod_config(
  129|         instrument=instrument,
  130|         pip_size=INSTRUMENT_PIP.get(instrument, 0.0001),
  131|         crt_config=crt_cfg,
  132|         scorer_mode="calibrated",
  133|         allow_router_crt_config=False,
  134|         strategy_id="",
  135|     )

### runtime.backtest_bitnet:run_backtest  (src/runtime/backtest_bitnet.py:171-459)
  171| def run_backtest(
  172|     config: dict,
  173|     data_path: str,
  174|     gate_mode: str = "hard_gate",
  175|     months: int | None = None,
  176| ) -> list:
  177|     """
  178|     gate_mode:
  179|       - hard_gate: reject rows when BitNet decision != ACCEPT
  180|       - score_only_audit: always run EngineRunner; keep BitNet decision as audit metadata
  181|       - force_accept_baseline: treat every row as ACCEPT baseline for recall diagnostics
  182|     """
  183|     if gate_mode not in {"hard_gate", "score_only_audit", "force_accept_baseline"}:
  184|         raise ValueError(f"Unsupported gate_mode: {gate_mode}")
  185| 
  186|     # Instrument-aware Gaussian lookup (mirrors backtest_v2.py's
  187|     # `_er_cfg["instrument"] = self.cfg.instrument`, ~:3352) — symbol is derived early so it
  188|     # can be threaded into the EngineRunner config.
  189|     symbol = _derive_symbol_from_data_path(data_path)
  190|     _engine_runner_cfg = _build_engine_runner_config(config)
  191|     _engine_runner_cfg["instrument"] = symbol
  192|     runner = EngineRunner(_engine_runner_cfg)
  193|     # Shared collector so exception records appear in the same audit file
  194|     # as all accept/reject decisions written by engine_runner.
  195|     collector = runner.collector
  196|     results = []
  197| 
  198|     # Create unique decision log file for this run
  199|     timestamp = time.strftime("%Y%m%d_%H%M%S")
  200|     log_filename = f"logs/backtest_decisions_{symbol}_{timestamp}.jsonl"
  201|     decision_log = open(log_filename, 'w', encoding='utf-8')
  202|     logger.info("Writing all decision records to: %s", log_filename)
  203| 
  204|     # CH-corpus-ssot (2026-10-08): the same authoritative corpus as backtest_v2 / research —
  205|     # admitted (identity + sequence) and parsed from the SSOT's in-memory bytes.
  206|     from data_ingestion.corpus_store import load as corpus_load
  207| 
  208|     corpus = corpus_load(data_path, symbol)
  209|     logger.info("corpus SSOT: %s dataset_id=%s sha256=%s rows=%d",
  210|                 corpus.path, corpus.dataset_id, corpus.sha256[:16], corpus.n_rows)
  211|     raw_df = corpus.frame()
  212|     raw_rows = len(raw_df)
  213|     raw_df = _apply_month_filter(raw_df, months)
  214|     filtered_rows = len(raw_df)
  215|     if months is not None:
  216|         logger.info(
  217|             "Month filter applied: last %d month(s) | rows %d -> %d",
  218|             months,
  219|             raw_rows,
  220|             filtered_rows,
  221|         )
  222| 
  223|     # ── Pre-process: run full feature pipeline on entire DataFrame ────────────────────
  224|     try:
  225|         pipeline = FeaturePipeline(raw_df)
  226|         df, _ = pipeline.run()  # vectors discarded — single feature source used below
  227|         logger.info(
  228|             "FeaturePipeline completed: %d rows after warmup",
  229|             len(df),
  230|         )
  231|     except Exception as exc:
  232|         # A pipeline failure is fatal — no point running the loop with bad data.
  233|         logger.critical("FeaturePipeline failed: %s", exc)
  234|         raise RuntimeError(f"FeaturePipeline failed: {exc}") from exc
  235| 
  236|     # ── One-time schema integrity log ─────────────────────────────────────────────────
  237|     safe_print(f"SCHEMA HASH: {SCHEMA_HASH}")
  238|     safe_print(f"CANONICAL FEATURES ({len(CANONICAL_FEATURES)}): {list(CANONICAL_FEATURES)}")
  239|     safe_print("\n📊 PIPELINE OUTPUT KEYS:")
  240|     safe_print(df.columns.tolist()[:30])
  241|     # Validate that canonical features exist in output DataFrame
  242|     missing_canonical = [c for c in CANONICAL_FEATURES if c not in df.columns]
  243|     if missing_canonical:
  244|         raise ValueError(f"Pipeline missing canonical features: {missing_canonical}")
  245|     # ──────────────────────────────────────────────────────────────────────────────────
  246| 
  247|     # ── Load BitNet runner ───────────────────────────────────────────────────────────
  248|     from config_layer.strict_config import require_section
  249|     _er_section = require_section(config, "engine_runner", consumer="backtest_bitnet")  # EPIC-84
  250|     model_path = _er_section.get("model_path")
  251|     if not model_path:
  252|         raise KeyError(
  253|             "run_backtest: 'model_path' missing from 'engine_runner' section. "
  254|             "Add it to configs/production/v1_multi_2026_03.json under 'engine_runner'."
  255|         )
  256|     try:
  257|         runner_bitnet = BitNetRunner(model_path)
  258|         logger.info("BitNetRunner loaded from '%s'", model_path)
  259|     except FileNotFoundError as exc:
  260|         logger.critical("BitNetRunner: %s", exc)
  261|         raise
  262| 
  263|     # ── Metrics Tracking ─────────────────────────────────────────────────────────────
  264|     accept_count = 0
  265|     reject_count = 0
  266|     reason_counts = {
  267|         "bitnet_reject": 0,
  268|         "no_trade": 0,
  269|         "error": 0
  270|     }
  271|     accepted_by_score = 0
  272|     accepted_by_debug_fallback = 0
  273|     accepted_by_override = 0
  274|     adapter_reject_count = 0
  275|     debug_log = []
  276| 
  277|     # ─────────────────────────────────────────────────────────────────────────────────
  278| 
  279|     # ── Row loop ─────────────────────────────────────────────────────────────────────
  280|     MAX_DEBUG_ROWS = 10
  281|     PROGRESS_INTERVAL = 1000
  282|     total_rows = len(df)
  283|     
  284|     for i in range(total_rows):
  285|         try:
  286|             row = df.iloc[i]
  287| 
  288|             # ── STRICT SCHEMA ENFORCEMENT — fail loudly on missing features ───
  289|             missing = [k for k in CANONICAL_FEATURES if k not in row.index]
  290|             if missing:
  291|                 raise ValueError(f"Row {i}: Missing canonical features: {missing}")
  292| 
  293|             # SINGLE feature source — no dual pipeline, no vector
  294|             features = {k: float(row[k]) for k in CANONICAL_FEATURES}
  295| 
  296|             # ── NaN CHECK ─────────────────────────────────────────────────────
  297|             nan_keys = [k for k, v in features.items() if np.isnan(v)]
  298|             if nan_keys:
  299|                 raise ValueError(f"Row {i}: NaN detected in features: {nan_keys}")
  300| 
  301|             # EngineRunner compatibility patch (attach after numeric checks)
  302|             features["_data_integrity"] = "real"
  303| 
  304|             # ── Debug: first N rows ───────────────────────────────────────────
  305|             if i < MAX_DEBUG_ROWS:
  306|                 safe_print(f"\n=== DEBUG ROW {i} ===")
  307|                 for k, v in list(features.items())[:10]:
  308|                     safe_print(f"  {k:25s}: {v}")
  309| 
  310|             # ── BitNet HARD GATEKEEPER ────────────────────────────────────────
  311|             bitnet_result = runner_bitnet.predict(features)
  312|             score = bitnet_result["score"]
  313|             raw_decision = bitnet_result["decision"]
  314|             bitnet_error = bitnet_result.get("error")
  315|             decision = raw_decision
  316| 
  317|             if gate_mode == "force_accept_baseline":
  318|                 decision = "ACCEPT"
  319|                 if raw_decision == "ACCEPT":
  320|                     if bitnet_error:
  321|                         accepted_by_debug_fallback += 1
  322|                     else:
  323|                         accepted_by_score += 1
  324|                 else:
  325|                     accepted_by_override += 1
  326|             elif raw_decision == "ACCEPT":
  327|                 if bitnet_error:
  328|                     accepted_by_debug_fallback += 1
  329|                 else:
  330|                     accepted_by_score += 1
  331| 
  332|             if i < MAX_DEBUG_ROWS:
  333|                 safe_print(f"  BITNET: score={score:.4f} → {decision} (raw={raw_decision})")
  334| 
  335|             logger.debug("Row %d — BitNet score=%.4f, decision=%s", i, score, decision)
  336| 
  337|             # ── HARD REJECT — EngineRunner NEVER runs ─────────────────────────
  338|             if gate_mode == "hard_gate" and decision != "ACCEPT":
  339|                 reject_count += 1
  340|                 reason_counts["bitnet_reject"] += 1
  341| 
  342|                 confidence_bucket = (
  343|                     "HIGH_REJECT" if score < 0.2 else
  344|                     "MID_REJECT" if score < 0.5 else
  345|                     "EDGE_REJECT"
  346|                 )
  347|                 reject_record = {
  348|                     "decision": "BITNET_REJECT",
  349|                     "bitnet_score": score,
  350|                     "candle_idx": i,
  351|                     "confidence_bucket": confidence_bucket,
  352|                     "gate_mode": gate_mode,
  353|                     "months_window": months,
  354|                 }
  355|                 results.append(reject_record)
  356|                 decision_log.write(json.dumps(reject_record) + '\n')
  357|                 continue  # ← ABSOLUTE GATE: EngineRunner NEVER executes on reject
  358| 
  359|             # ── EngineRunner on accepted row (or audit/override mode) ─────────
  360|             accept_count += 1
  361| 
  362|             result = runner.run(features, context={})
  363|             result = _to_serializable(result)
  364| 
  365|             if str(result.get("reject_stage", "")) == "adapter":
  366|                 adapter_reject_count += 1
  367| 
  368|             result.update({
  369|                 "bitnet_score": score,
  370|                 "bitnet_decision": decision,
  371|                 "bitnet_raw_decision": raw_decision,
  372|                 "bitnet_error": bitnet_error,
  373|                 "candle_idx": i,
  374|                 "gate_mode": gate_mode,
  375|                 "months_window": months,
  376|             })
  377| 
  378|             results.append(result)
  379|             decision_log.write(json.dumps(result) + '\n')
  380| 
  381|             # Save debug sample
  382|             if i < MAX_DEBUG_ROWS:
  383|                 debug_log.append({
  384|                     "row_id": i,
  385|                     "score": score,
  386|                     "decision": decision,
  387|                 })
  388| 
  389|         except Exception as e:
  390|             logger.error("Row %d failed: %s", i, e)
  391|             reject_count += 1
  392|             reason_counts["error"] += 1
  393|             error_record = {
  394|                 "decision": "ERROR",
  395|                 "reason": str(e),
  396|                 "row_index": int(i),
  397|                 "score": 0.0,
  398|             }
  399|             # Guaranteed audit trail — every row produces a collector entry.
  400|             collector.log(error_record)
  401|             results.append(error_record)
  402| 
  403|             decision_log.write(json.dumps(error_record) + '\n')
  404|             
  405|         # Progress + Flush every N rows
  406|         if (i + 1) % PROGRESS_INTERVAL == 0:
  407|             decision_log.flush()
  408|             progress_pct = ((i + 1) / total_rows) * 100
  409|             safe_print(f"[{i+1:6d}/{total_rows}] {progress_pct:5.1f}% | ACCEPT: {accept_count:5d} | REJECT: {reject_count:5d} | Rate: {(accept_count/(i+1)*100):4.1f}%")
  410|             
  411|     # ─────────────────────────────────────────────────────────────────────────────────
  412| 
  413|     # Final flush before close
  414|     decision_log.flush()
  415|     
  416|     # Close decision log file
  417|     decision_log.close()
  418|     logger.info("Completed: %d decision records saved to %s", len(results), log_filename)
  419| 
  420|     # ── FINAL SUMMARY ────────────────────────────────────────────────────────────────
  421|     total = accept_count + reject_count
  422|     accept_rate = (accept_count / total * 100) if total > 0 else 0.0
  423| 
  424|     safe_print("\n" + "=" * 60)
  425|     safe_print("✅ BITNET BACKTEST COMPLETE")
  426|     safe_print("=" * 60)
  427|     safe_print(f"Total rows processed:    {len(results)}")
  428|     safe_print(f"BitNet ACCEPT:           {accept_count}")
  429|     safe_print(f"BitNet REJECT:           {reject_count}")
  430|     safe_print(f"Accept rate:             {accept_rate:.1f} %")
  431|     safe_print(f"BitNet rejected:         {reason_counts['bitnet_reject']}")
  432|     safe_print(f"Errors:                  {reason_counts['error']}")
  433|     safe_print(f"Accepted by score:       {accepted_by_score}")
  434|     safe_print(f"Accepted by fallback:    {accepted_by_debug_fallback}")
  435|     safe_print(f"Accepted by override:    {accepted_by_override}")
  436|     safe_print(f"Adapter rejects:         {adapter_reject_count}")
  437|     safe_print(f"Gate mode:               {gate_mode}")
  438|     if months is not None:
  439|         safe_print(f"Months window:           {months}")
  440|     safe_print("=" * 60)
  441| 
  442|     if debug_log:
  443|         safe_print("\n🔍 DEBUG SAMPLES (first accepted rows):")
  444|         for sample in debug_log:
  445|             safe_print(f"Row {sample['row_id']:3d} | Score: {sample['score']:.4f} | {sample['decision']}")
  446| 
  447|     logger.info(
  448|         "BitNet Summary[%s]: ACCEPT=%d REJECT=%d rate=%.1f%% score_accept=%d fallback_accept=%d override_accept=%d adapter_reject=%d",
  449|         gate_mode,
  450|         accept_count,
  451|         reject_count,
  452|         accept_rate,
  453|         accepted_by_score,
  454|         accepted_by_debug_fallback,
  455|         accepted_by_override,
  456|         adapter_reject_count,
  457|     )
  458| 
  459|     return results

### runtime.backtest_bitnet:_derive_symbol_from_data_path  (src/runtime/backtest_bitnet.py:64-73)
   64| def _derive_symbol_from_data_path(data_path: str) -> str:
   65|     """
   66|     Derive symbol from filename.
   67|     Example: AUDUSD_M15.csv -> AUDUSD
   68|     """
   69|     stem = os.path.splitext(os.path.basename(data_path))[0].upper()
   70|     if not stem:
   71|         return "UNKNOWN"
   72|     parts = stem.split("_")
   73|     return parts[0] if parts else stem
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- runtime.unified_replay_harness:_summarize_bitnet_results  src/runtime/unified_replay_harness.py:138  `def _summarize_bitnet_results(results: list[dict]) -> dict:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- data_ingestion.corpus_store:AdmittedCorpus.to_source_rows  src/data_ingestion/corpus_store.py:628  `def to_source_rows(self, df):`  - Re-express a (possibly filtered) canonical frame in SOURCE representation: the
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.config_builder:ConfigBuilder.from_existing  src/config_layer/config_builder.py:129  `def from_existing(`  - Build a config starting from the router base, then layering in all
- runtime.backtest_bitnet:_build_engine_runner_config  src/runtime/backtest_bitnet.py:91  `def _build_engine_runner_config(config: dict) -> dict:`  - Build EngineRunner config from the sectioned production config.
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- runtime.backtest_bitnet:_apply_month_filter  src/runtime/backtest_bitnet.py:151  `def _apply_month_filter(df: pd.DataFrame, months: int | None) -> pd.DataFrame:`  - Keep only the last `months` months (relative to max timestamp in the file).
TRIVIAL (omitted, <= 4 lines): _derive_symbol_from_data_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.provenance[2], ?.sha256[2], ?.stream[2]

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


============================== PACKET A-0076 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0076 (tier A) - root core.acceptance_controller:AcceptanceController.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AcceptanceController.from_prod_config -> AcceptanceController.__init__ [i] -> _clamp -> AcceptanceController.state [i] -> AcceptanceController.acceptance_rate
- Called from: core.acceptance_controller:AcceptanceController.adjust_thresholds, core.acceptance_controller:AcceptanceController.compute_thresholds

CODE (only these functions are under review; STUBS are context only)
### core.acceptance_controller:AcceptanceController.from_prod_config  (src/core/acceptance_controller.py:67-82)
   67|     def from_prod_config(cls, base_config: Optional[dict] = None) -> "AcceptanceController":
   68|         """Production constructor — fail-fast. Strict-reads the ``acceptance_controller``
   69|         section (no silent defaults) and injects the BEHAVIORAL knobs (formerly the module
   70|         constants _THETA_MIN/_THETA_MAX/_MIN_HISTORY + the hardcoded percentile) into the
   71|         base config. A missing section or key raises."""
   72|         from config_layer.production_config import get_prod_section
   73|         s = get_prod_section("acceptance_controller")
   74|         merged = dict(base_config or {})
   75|         # T-22 (2026-07-19) + EPIC-84 STORY-84.2: every section knob is strict-read in one pass
   76|         # (a single error lists all absent keys). score_threshold comes from base_config
   77|         # (decision_engine keys merged into the EngineRunner config) and is required by __init__.
   78|         merged.update(require_all(
   79|             s, _SECTION_KEYS,
   80|             section_name="acceptance_controller", consumer="AcceptanceController",
   81|         ))
   82|         return cls(merged)

### core.acceptance_controller:AcceptanceController.__init__  (src/core/acceptance_controller.py:87-123)
   87|     def __init__(self, config: dict) -> None:
   88|         # EPIC-84 STORY-84.2: no two-tier .get() defaults — one require_all, then index.
   89|         cfg = require_all(
   90|             config, self._REQUIRED_KEYS,
   91|             section_name="acceptance_controller", consumer="AcceptanceController",
   92|         )
   93| 
   94|         # BEHAVIORAL bounds/knobs
   95|         self._theta_min         = float(cfg["theta_min"])
   96|         self._theta_max         = float(cfg["theta_max"])
   97|         self._min_history       = int(cfg["min_history"])
   98|         self._fusion_percentile = float(cfg["fusion_percentile"])
   99| 
  100|         # Integral control parameters
  101|         self._alpha        = float(cfg["acceptance_alpha"])
  102|         self._target_low   = float(cfg["acceptance_target_low"])
  103|         self._target_high  = float(cfg["acceptance_target_high"])
  104|         self._k_sigma      = float(cfg["acceptance_k_sigma"])
  105|         self._window_size  = int(cfg["acceptance_window"])
  106| 
  107|         # Current theta (score_threshold fed to DecisionEngine)
  108|         # Store raw config value separately so cold-path returns it unchanged
  109|         self._cold_score_threshold = float(cfg["score_threshold"])
  110|         self._theta = _clamp(self._cold_score_threshold, self._theta_min, self._theta_max)
  111| 
  112|         # Rolling history windows
  113|         self._engine_scores:  deque[float] = deque(maxlen=self._window_size)
  114|         self._fusion_scores:  deque[float] = deque(maxlen=self._window_size)
  115|         self._accepted_flags: deque[bool]  = deque(maxlen=self._window_size)
  116| 
  117|         # Cached config defaults (returned when history is insufficient)
  118|         # Use the raw (pre-clamp) score_threshold so config values < _THETA_MIN are preserved
  119|         self._cfg_defaults = {
  120|             "score_threshold":  self._cold_score_threshold,
  121|             "engine_threshold": float(cfg["engine_threshold"]),
  122|             "fusion_threshold": float(cfg["fusion_threshold"]),
  123|         }

### core.acceptance_controller:AcceptanceController.state  (src/core/acceptance_controller.py:195-203)
  195|     def state(self) -> dict:
  196|         """Return controller state for logging/debugging."""
  197|         return {
  198|             "theta":           round(self._theta, 4),
  199|             "acceptance_rate": self.acceptance_rate(),
  200|             "history_len":     len(self._accepted_flags),
  201|             "target":          [self._target_low, self._target_high],
  202|             "alpha":           self._alpha,
  203|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): _clamp, AcceptanceController.acceptance_rate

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


============================== PACKET A-0077 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0077 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AcceptanceController.compute_thresholds -> AcceptanceController.update_metrics [i] -> AcceptanceController.adjust_thresholds [i] -> ConvergenceController.record_outcome [i]
- Called from: core.acceptance_controller:AcceptanceController.get_thresholds, core.engine_runner:EngineRunner.run

CODE (only these functions are under review; STUBS are context only)
### core.acceptance_controller:AcceptanceController.compute_thresholds  (src/core/acceptance_controller.py:147-165)
  147|     def compute_thresholds(self) -> dict:
  148|         """
  149|         Compute statistically-derived thresholds from current history.
  150|         Falls back to config defaults when history < _MIN_HISTORY.
  151|         """
  152|         if len(self._engine_scores) < self._min_history:
  153|             return dict(self._cfg_defaults)
  154| 
  155|         eng_arr    = np.array(self._engine_scores)
  156|         fus_arr    = np.array(self._fusion_scores)
  157| 
  158|         engine_thr = _clamp(float(np.mean(eng_arr) + self._k_sigma * np.std(eng_arr)), self._theta_min, self._theta_max)
  159|         fusion_thr = _clamp(float(np.percentile(fus_arr, self._fusion_percentile)), self._theta_min, self._theta_max)
  160| 
  161|         return {
  162|             "score_threshold":  round(self._theta,   4),
  163|             "engine_threshold": round(engine_thr,    4),
  164|             "fusion_threshold": round(fusion_thr,    4),
  165|         }

### core.acceptance_controller:AcceptanceController.update_metrics  (src/core/acceptance_controller.py:129-145)
  129|     def update_metrics(
  130|         self,
  131|         engine_scores: dict,
  132|         fusion_score:  float,
  133|         accepted:      bool,
  134|     ) -> None:
  135|         """
  136|         Record one bar's scores and acceptance outcome.
  137|         engine_scores: {"crt": float, "ema_momentum_kernel": float, ...}
  138|         """
  139|         if engine_scores:
  140|             values = [float(v) for v in engine_scores.values() if v is not None]
  141|             if values:
  142|                 self._engine_scores.append(float(np.mean(values)))
  143| 
  144|         self._fusion_scores.append(float(fusion_score))
  145|         self._accepted_flags.append(bool(accepted))

### core.acceptance_controller:AcceptanceController.adjust_thresholds  (src/core/acceptance_controller.py:167-180)
  167|     def adjust_thresholds(self) -> None:
  168|         """
  169|         Apply one integral control step to self._theta.
  170|         Called once per bar, AFTER update_metrics().
  171|         No-op if insufficient history.
  172|         """
  173|         if len(self._accepted_flags) < self._min_history:
  174|             return
  175| 
  176|         accept_rate = sum(self._accepted_flags) / len(self._accepted_flags)
  177|         target_mid  = (self._target_low + self._target_high) / 2.0
  178|         error       = accept_rate - target_mid
  179| 
  180|         self._theta = _clamp(self._theta + self._alpha * error, self._theta_min, self._theta_max)

### core.convergence_controller:ConvergenceController.record_outcome  (src/core/convergence_controller.py:299-304)
  299|     def record_outcome(self, accepted: bool) -> None:
  300|         """
  301|         Update the rolling outcome window after a bar decision.
  302|         Must be called once per bar, AFTER apply() is called.
  303|         """
  304|         self._outcome_window.append(bool(accepted))
STUBS (callees outside this flow - signature + first docstring line only)
- core.acceptance_controller:_clamp  src/core/acceptance_controller.py:48  `def _clamp(v: float, lo: float, hi: float) -> float:`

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


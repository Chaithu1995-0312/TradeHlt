
============================== PACKET B-0435 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0435 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.integration.observe] (authority: src/semantics/integration/observe.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Observe the REAL backtest on a corpus, bar by bar, without editing the engine.
  - `runtime.backtest_v2.main` is run exactly as the CLI runs it. The only intervention is that the engine it constructs gets an instance-level wrapper around `process_candle` which calls the real method and then copies read-only facts out of `engine.state`; and `BacktestRunner.__init__` is wrapped only to remember the runner, whose own feature frame is read afterwards (`export_features`). Nothing is written back.
  - Faithfulness is not assumed: `replay_gate` compares the observed run's event stream with a plain, unwrapped run of the same command. Any difference is REPLAY_NOT_FAITHFUL and no verdict may be drawn. The gate is a run-identity check, not a meaning oracle (decision O-1).
  [semantics.market.conditions] (authority: src/semantics/market/conditions.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market CONDITIONS: per-bar truths that persist until a defined market change.
  - MKT-C01 structural_position = FM-057 break_of_structure (what that slot actually measures) MKT-C03 momentum_bias = FM-054 trend_bias (EMA momentum sign, not structure) MKT-C04 two_sided_sweep{k,W} = MKT-E01 events of both sides within W (contract v2; the double_sweep slot's FM-060 rule is a recorded divergence) MKT-C06 session{basis} = FM-052 session (clock declared via basis) MKT-C07 break_against_momentum = FM-083 change_of_character (its documented meaning)
  - MKT-C02 structural_trend is PROPOSED and not implemented (I-18). Absence: a bar with no confirmed reference has value None, never 0 (I-7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): structural_position -> _series -> _refs_as_of_previous -> momentum_bias [i] -> two_sided_sweep [i] -> session [i] -> ts_key [i]
- Called from: semantics.integration.checks:_contract_series, semantics.integration.checks:check_feature_slots, semantics.integration.observe:observe_backtest

CODE (only these functions are under review; STUBS are context only)
### semantics.market.conditions:structural_position  (src/semantics/market/conditions.py:74-90)
   74| def structural_position(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
   75|                         *, k: int) -> ConditionSeries:
   76|     """Close relative to the last CONFIRMED swing high / low (FC1-A causal, references as of i-1).
   77| 
   78|     Reuses `causal_structure_series` (the BOS computation). Where neither reference exists yet the
   79|     value is None — the slot's 0 conflates "inside" with "no reference" (recorded divergence).
   80|     """
   81|     s = _series(highs, lows, closes, k=k)
   82|     ref_h, ref_l = _refs_as_of_previous(s)
   83|     vals = []
   84|     for i, b in enumerate(s["break_of_structure"]):
   85|         if ref_h[i] == 0.0 and ref_l[i] == 0.0:   # causal_structure encodes "no swing yet" as 0.0
   86|             vals.append(None)
   87|         else:
   88|             vals.append(StructuralPosition(int(b)))
   89|     pid = parameterization_id(STRUCTURAL_POSITION, {"k": int(k)}, ("k",))
   90|     return ConditionSeries(STRUCTURAL_POSITION, pid, tuple(vals), parameters=(("k", int(k)),))

### semantics.market.conditions:_series  (src/semantics/market/conditions.py:53-58)
   53| def _series(highs, lows, closes, *, k: int, window: int = 1) -> dict:
   54|     h = np.asarray(highs, dtype=float)
   55|     l = np.asarray(lows, dtype=float)
   56|     c = np.asarray(closes, dtype=float)
   57|     with np.errstate(all="ignore"):
   58|         return causal_structure_series(h, l, c, np.ones(len(h)), k=k, double_sweep_window=window)

### semantics.market.conditions:_refs_as_of_previous  (src/semantics/market/conditions.py:61-71)
   61| def _refs_as_of_previous(series: dict):
   62|     """Swing prices the BOS slot actually compared, as of t-1.
   63| 
   64|     `causal_structure` stores 'no swing yet' as 0.0 (recorded divergence). Callers treat
   65|     both refs at 0.0 as absence. A traded price of 0.0 would collide with that sentinel.
   66|     """
   67|     ref_h = np.roll(series["_last_swing_high_price"], 1)
   68|     ref_l = np.roll(series["_last_swing_low_price"], 1)
   69|     ref_h[0] = 0.0
   70|     ref_l[0] = 0.0
   71|     return ref_h, ref_l

### semantics.market.conditions:momentum_bias  (src/semantics/market/conditions.py:131-144)
  131| def momentum_bias(closes: Sequence[float], *, fast: int, slow: int) -> ConditionSeries:
  132|     """MKT-C03 = FM-054: sign(ema_fast - ema_slow), EMAs per FM-043/044 (`ewm(span, adjust=False)`).
  133| 
  134|     Momentum, not structure. The contract says "before EMA warmup = UNDEFINED" but declares no
  135|     warmup length, so no bar is marked None here (open contract question, not a choice made here).
  136|     """
  137|     import pandas as pd
  138| 
  139|     c = pd.Series(np.asarray(closes, dtype=float))
  140|     spread = (c.ewm(span=int(fast), adjust=False).mean() - c.ewm(span=int(slow), adjust=False).mean()).to_numpy()
  141|     vals = tuple(int(np.sign(v)) for v in spread)
  142|     params = {"ema_fast_span": int(fast), "ema_slow_span": int(slow)}
  143|     pid = parameterization_id(MOMENTUM_BIAS, params, ("ema_fast_span", "ema_slow_span"))
  144|     return ConditionSeries(MOMENTUM_BIAS, pid, vals, parameters=tuple(params.items()))

### semantics.market.conditions:two_sided_sweep  (src/semantics/market/conditions.py:93-128)
   93| def two_sided_sweep(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
   94|                     *, k: int, window: int) -> ConditionSeries:
   95|     """MKT-C04 (contract v2): an UPPER and a LOWER MKT-E01{swing_pivot(k)} event within the last
   96|     `window` bars, bar i included.
   97| 
   98|     The events come from the MKT-L01 lifecycle walk (`events.level_lifecycle`: any ACTIVE level,
   99|     consumed once SWEPT or BROKEN, strict GP-04), so a bar that sweeps both sides is two events and
  100|     counts. It never reads a signed sweep slot: the v1 rule FM-060 on `liquidity_sweep` is a recorded
  101|     divergence. UNDEFINED until at least one swing level is available (as of bar i-1).
  102|     """
  103|     from semantics.market.events import level_lifecycle   # events imports this module
  104|     from semantics.market.levels import swing_levels
  105|     from semantics.types import OhlcBar
  106| 
  107|     h = np.asarray(highs, dtype=float)
  108|     l = np.asarray(lows, dtype=float)
  109|     c = np.asarray(closes, dtype=float)
  110|     levels = swing_levels(h, l, k=k)
  111|     # GP-01/02/04 read high, low and close only; open is not an input, so it is left NaN.
  112|     bars = [OhlcBar(float("nan"), h[i], l[i], c[i], i) for i in range(len(c))]
  113|     life = level_lifecycle(levels, bars)
  114|     first_level = min((lvl.available_at for lvl in levels), default=None)
  115|     sides_per_bar = [{ev.side.value for ev in evs} for evs in life.events]
  116|     vals = []
  117|     for i in range(len(c)):
  118|         if first_level is None or first_level > i - 1:
  119|             vals.append(None)   # fewer than one reference level = UNDEFINED
  120|             continue
  121|         seen: set = set()
  122|         for t in range(max(0, i - int(window) + 1), i + 1):
  123|             seen |= sides_per_bar[t]
  124|         vals.append(len(seen) == 2)
  125|     pid = parameterization_id(TWO_SIDED_SWEEP, {"k": int(k), "window": int(window)}, ("k", "window"))
  126|     return ConditionSeries(
  127|         TWO_SIDED_SWEEP, pid, tuple(vals), parameters=(("k", int(k)), ("window", int(window))),
  128|     )

### semantics.market.conditions:session  (src/semantics/market/conditions.py:147-171)
  147| def session(timestamps: Sequence, *, basis: str, windows: dict) -> ConditionSeries:
  148|     """MKT-C06 = FM-052: the session ordinal of each bar on a declared clock.
  149| 
  150|     `basis` is the identity-bearing label of the clock the supplied `timestamps` are ON
  151|     (CH-corpus-clock-contract-v1, 2026-10-08: NO conversion happens here any more — corpora are
  152|     normalized to canonical UTC once at the corpus SSOT, so callers pass SSOT timestamps and
  153|     `utc_corrected` is the only label that is true for them; `broker_local` labels a series the
  154|     caller deliberately supplies on its source clock). `windows` is the
  155|     FM-052 `session_windows_utc` mapping; it is required, because the classifier's no-config path
  156|     falls back to built-in defaults. Reuses the registered FM-052 classifier
  157|     (`features.session_classifier.classify_session_feature`); the contract rule is that classifier.
  158|     Available at bar open.
  159|     """
  160|     import pandas as pd
  161| 
  162|     from features.session_classifier import classify_session_feature
  163| 
  164|     if basis not in ("broker_local", "utc_corrected"):
  165|         raise ValueError(f"MKT-C06 basis {basis!r} is not declared")
  166|     ts = pd.to_datetime(pd.Series(list(timestamps)))
  167|     clock = ts      # the supplied series IS the clock named by `basis`; no conversion
  168|     cfg = {"session_windows_utc": windows}
  169|     vals = tuple(int(classify_session_feature(int(h), cfg)) for h in clock.dt.hour)
  170|     pid = parameterization_id(SESSION, {"session_timestamp_basis": basis}, ("session_timestamp_basis",))
  171|     return ConditionSeries(SESSION, pid, vals, parameters=(("session_timestamp_basis", basis),))
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- features.causal_structure:causal_structure_series  src/features/causal_structure.py:73  `def causal_structure_series(`  - Full-series causal structure matching FeaturePipeline production binding.
- semantics.market.levels:swing_levels  src/semantics/market/levels.py:67  `def swing_levels(highs: Sequence[float], lows: Sequence[float], *, k: int,`  - Confirmed swing pivots as liquidity levels, founding `swing_pivot(k)`.
- semantics.market.events:level_lifecycle  src/semantics/market/events.py:196  `def level_lifecycle(levels: Sequence[Level], bars: Sequence[Bar]) -> LevelLifecycle:`  - Apply the MKT-L01 transitions bar by bar. Only ACTIVE, already-available levels are tested;
- features.session_classifier:classify_session_feature  src/features/session_classifier.py:177  `def classify_session_feature(hour, cfg: Optional[Mapping] = None) -> int:`  - FM-052: classify a UTC hour into the canonical session ordinal {0..4}.
TRIVIAL (omitted, <= 4 lines): ts_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
semantics.types.OhlcBar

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


============================== PACKET B-0438 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0438 (tier B) - root semantics.market.episodes:project_events_file
- Intended behaviour (spec):
  [semantics.market.episodes] (authority: src/semantics/market/episodes.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-P01 projection over a run-scoped events.jsonl.
  - Reads records the engine already wrote. Does not re-run or edit the engine.
  - Market stages are RANGE/SWEEP/SHADOW_PENDING/DISPLACEMENT/EXPANSION/RETEST. EXECUTION and RESOLUTION are a separate raw display track. Their conditional registry bindings point to DEX-05, but these enum-only marks retain concept_id=None: without same-position fill/status context they do not establish position instances. EXPIRED and the parent C1/C2/C3 states are unmapped: the market stage is left as it was.
  - A RESET terminates the open episode and is classified by terminal_reason_map.yaml. An unmatched reason raises. The successor AWAITING opened by that RESET is kept only if a later market stage arrives.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): project_events_file -> project_events -> _resolve_run_id -> _termination -> _Open.finish [i] -> _Open.enter [i] -> _Open.close_stage -> _Open.has_left_awaiting [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.market.episodes:project_events_file  (src/semantics/market/episodes.py:252-259)
  252| def project_events_file(path: Path | str, *, founding: str, run_id: Optional[str] = None) -> Projection:
  253|     rows = []
  254|     with Path(path).open(encoding="utf-8") as handle:
  255|         for line in handle:
  256|             line = line.strip()
  257|             if line:
  258|                 rows.append(json.loads(line))
  259|     return project_events(rows, founding=founding, run_id=run_id)

### semantics.market.episodes:project_events  (src/semantics/market/episodes.py:163-249)
  163| def project_events(rows: Sequence[dict], *, founding: str, run_id: Optional[str] = None,
  164|                    entries: Optional[Sequence[dict]] = None) -> Projection:
  165|     """Project engine event dicts onto MKT-P01. `founding` is the episode parameter."""
  166|     table = list(entries) if entries is not None else load_terminal_reason_map()["entries"]
  167|     resolved = _resolve_run_id(rows, run_id)
  168|     param_id = parameterization_id(EPISODE, {"founding": founding}, ("founding",))
  169|     ordered = [row for _i, row in sorted(enumerate(rows), key=lambda iv: (iv[1].get("candle_index", 0), iv[0]))]
  170| 
  171|     episodes: list[Episode] = []
  172|     positions: list[PositionMark] = []
  173|     unmapped: list[tuple[int, str]] = []
  174|     counts: dict[tuple[str, str], int] = {}
  175|     flags = {"DECISION": False, "OBSERVATION": False, "PRODUCER": False}
  176|     current: Optional[_Open] = None
  177| 
  178|     def finish_current() -> None:
  179|         nonlocal current
  180|         if current is None:
  181|             return
  182|         episodes.append(current.finish())
  183|         current = None
  184| 
  185|     def note(term: Termination) -> None:
  186|         key = (term.authority.value, term.terminal_class.value)
  187|         counts[key] = counts.get(key, 0) + 1
  188|         if term.authority.value in flags:
  189|             flags[term.authority.value] = True
  190| 
  191|     for row in ordered:
  192|         kind = row.get("event")
  193|         bar = int(row["candle_index"])
  194|         if kind == "STATE_TRANSITION":
  195|             dest = row.get("state_to")
  196|             if dest in _POSITION:
  197|                 positions.append(PositionMark(None, str(dest), bar, resolved))
  198|                 continue
  199|             if dest in _UNMAPPED:
  200|                 unmapped.append((bar, str(dest)))
  201|                 continue
  202|             if dest not in _STAGE:
  203|                 raise ValueError(f"unmapped engine state {dest!r} at bar {bar}")
  204|             stage = _STAGE[dest]
  205|             if current is None:
  206|                 current = _Open(resolved, param_id)
  207|                 current.enter(stage, bar)
  208|                 continue
  209|             if stage == _AWAITING and current.stages and current.stages[-1].concept_id == _AWAITING \
  210|                     and current.stages[-1].left_at is None:
  211|                 continue
  212|             if stage == _AWAITING and current.has_left_awaiting():
  213|                 # Every termination carries a terminal authority (spec §8); the engine logs a
  214|                 # RESET for each one. A return to RANGE without it has no authority to record.
  215|                 raise UnterminatedEpisode(
  216|                     f"episode left AWAITING_SWEEP and returned to RANGE at bar {bar} without a RESET"
  217|                 )
  218|             current.enter(stage, bar)
  219|         elif kind == "RESET":
  220|             reason = row.get("reason")
  221|             if not isinstance(reason, str) or reason == "":
  222|                 raise UnmatchedTerminalReason(f"RESET at bar {bar} has no reason")
  223|             term = _termination(reason, table)
  224|             note(term)
  225|             if current is None:
  226|                 episodes.append(Episode(EPISODE, param_id, resolved, None, bar, (), term))
  227|             else:
  228|                 current.close_stage(bar)
  229|                 current.termination = term
  230|                 finish_current()
  231|             current = _Open(resolved, param_id, opened_by_reset=True)
  232|             current.enter(_AWAITING, bar)
  233| 
  234|     if current is not None:
  235|         if current.opened_by_reset and not current.has_left_awaiting() and current.termination is None:
  236|             current = None
  237|         else:
  238|             finish_current()
  239| 
  240|     return Projection(
  241|         tuple(episodes),
  242|         tuple(positions),
  243|         flags["DECISION"],
  244|         flags["OBSERVATION"],
  245|         flags["PRODUCER"],
  246|         counts,
  247|         tuple(unmapped),
  248|         0,
  249|     )

### semantics.market.episodes:_resolve_run_id  (src/semantics/market/episodes.py:151-160)
  151| def _resolve_run_id(rows: Sequence[dict], run_id: Optional[str]) -> str:
  152|     seen = {r["run_id"] for r in rows if r.get("run_id")}
  153|     if run_id is None:
  154|         if len(seen) != 1:
  155|             raise ValueError(f"run_id is required; records carry {sorted(seen) or 'none'}")
  156|         return next(iter(seen))
  157|     foreign = seen - {run_id}
  158|     if foreign:
  159|         raise ValueError(f"run_id {run_id!r} disagrees with records {sorted(foreign)}")
  160|     return run_id

### semantics.market.episodes:_termination  (src/semantics/market/episodes.py:141-148)
  141| def _termination(reason: str, entries: Sequence[dict]) -> Termination:
  142|     hit = match_terminal(reason, entries)
  143|     return Termination(
  144|         TerminalAuthority(hit["authority"]),
  145|         TerminalClass(hit["class"]),
  146|         str(hit["code"]),
  147|         reason,
  148|     )

### semantics.market.episodes:_Open.finish  (src/semantics/market/episodes.py:132-138)
  132|     def finish(self) -> Episode:
  133|         instance = next((s.entered_at for s in self.stages if s.concept_id != _AWAITING), None)
  134|         available = self.stages[0].entered_at if self.stages else None
  135|         return Episode(
  136|             EPISODE, self.param_id, self.run_id, instance, available,
  137|             tuple(self.stages), self.termination,
  138|         )
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:load_terminal_reason_map  src/semantics/registry.py:105  `def load_terminal_reason_map(path: Optional[Path] = None) -> dict:`
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.registry:match_terminal  src/semantics/registry.py:118  `def match_terminal(reason: str, entries: Optional[Sequence[Mapping[str, Any]]] = None) -> dict:`  - Longest matching entry. Exact wins a tie of equal length. Unmatched raises.
TRIVIAL (omitted, <= 4 lines): _Open.enter, _Open.close_stage, _Open.has_left_awaiting

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
semantics.registry.UnmatchedTerminalReason, semantics.types.TerminalAuthority, semantics.types.TerminalClass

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


============================== PACKET B-0439 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0439 (tier B) - root semantics.market.events:structure_breaks
- Intended behaviour (spec):
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): structure_breaks -> zone_break [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.market.events:structure_breaks  (src/semantics/market/events.py:83-108)
   83| def structure_breaks(position: ConditionSeries, *, consumption: str = "onset") -> tuple[Optional[MarketEvent], ...]:
   84|     """MKT-E02 from MKT-C01: an event only on the bar where the position CHANGES to ABOVE/BELOW.
   85| 
   86|     Identity-bearing parameters are `k` (from the condition) and `consumption`. The only
   87|     accepted consumption is "onset". "once_per_level" is PROPOSED and raises.
   88|     """
   89|     if consumption != "onset":
   90|         raise ValueError(
   91|             f"MKT-E02 consumption {consumption!r} is not accepted (once_per_level is PROPOSED)"
   92|         )
   93|     params = dict(position.parameters)
   94|     if "k" not in params:
   95|         raise KeyError("MKT-E02: identity-bearing parameter(s) missing: ['k']")
   96|     pid = parameterization_id(
   97|         STRUCTURE_BREAK, {"k": int(params["k"]), "consumption": "onset"}, ("k", "consumption"),
   98|     )
   99|     out: list[Optional[MarketEvent]] = []
  100|     prev = None
  101|     for i, v in enumerate(position.values):
  102|         ev = None
  103|         if v is not None and v is not StructuralPosition.INSIDE and v != prev:
  104|             side = Side.UPPER if v is StructuralPosition.ABOVE_LAST_SWING_HIGH else Side.LOWER
  105|             ev = MarketEvent(STRUCTURE_BREAK, i, i, pid, side, None, "swing_pivot")
  106|         out.append(ev)
  107|         prev = v
  108|     return tuple(out)

### semantics.market.events:zone_break  (src/semantics/market/events.py:139-155)
  139| def zone_break(bar: Bar, *, zone_low: float, zone_high: float, available_at: int,
  140|                bullish: bool, reference: str) -> Optional[MarketEvent]:
  141|     """MKT-E07. Close beyond the far edge. Same bar as `available_at` is allowed (I-6)."""
  142|     if available_at > bar.index:
  143|         return None
  144|     if bullish:
  145|         hit = gp.beyond(bar, zone_low, Side.LOWER)
  146|         side = Side.LOWER
  147|         price = zone_low
  148|     else:
  149|         hit = gp.beyond(bar, zone_high, Side.UPPER)
  150|         side = Side.UPPER
  151|         price = zone_high
  152|     if not hit:
  153|         return None
  154|     return MarketEvent(ZONE_BREAK, bar.index, bar.index, _empty_pid(ZONE_BREAK),
  155|                        side, None, reference, price)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.geometry:beyond  src/semantics/geometry.py:33  `def beyond(bar: Bar, level: float, side: Side) -> bool:`  - GP-02 (strict).
- semantics.market.events:_empty_pid  src/semantics/market/events.py:42  `def _empty_pid(concept_id: str) -> str:`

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


============================== PACKET B-0440 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0440 (tier B) - root semantics.market.events:zone_touches
- Intended behaviour (spec):
  [semantics.geometry] (authority: src/semantics/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry primitives GP-01..GP-06 (concept_contracts.yaml). Pure bar-vs-price predicates.
  - Equality table (frozen in the contracts, enforced by tests/semantics/test_geometry.py):
  - GP-01 PIERCE high > L (UPPER) low < L (LOWER) GP-02 BEYOND close > L close < L strict GP-03 REACH close >= L close <= L inclusive GP-04 PIERCE_AND_REJECT PIERCE and close < L PIERCE and close > L strict (SP-001) GP-05 OVERLAP bar range intersects [zone_low, zone_high], edges inclusive GP-06 DIRECTIONAL_IMPULSE F-074 contract (SP-002)
  - A close exactly AT L is neither BEYOND nor PIERCE_AND_REJECT — it is "at the level". GP-07 IN_BAND is PROPOSED (SP-003 deferred on OQ7) and deliberately not implemented.
  - GP-04 / GP-05 / GP-06 delegate to the existing authorities whose meaning matches: structure.predicates (SP-001, SP-002) and features.smc._geometry.is_mitigated.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): zone_touches -> zone_touch -> overlap
- Called from: semantics.market.zones:_finder_views, semantics.market.zones:_ob_status, semantics.market.zones:fvg_views
KNOWN (already recorded - do NOT re-report these):
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### semantics.market.events:zone_touches  (src/semantics/market/events.py:126-136)
  126| def zone_touches(bars: Sequence[Bar], *, zone_low: float, zone_high: float, available_at: int,
  127|                  reference: str) -> tuple[Optional[MarketEvent], ...]:
  128|     """MKT-E06 once: the first overlapping bar after the zone is available, then silence."""
  129|     out: list[Optional[MarketEvent]] = []
  130|     emitted = False
  131|     for bar in bars:
  132|         ev = zone_touch(bar, zone_low=zone_low, zone_high=zone_high, available_at=available_at,
  133|                         reference=reference, already_touched=emitted)
  134|         emitted = emitted or ev is not None
  135|         out.append(ev)
  136|     return tuple(out)

### semantics.market.events:zone_touch  (src/semantics/market/events.py:111-123)
  111| def zone_touch(bar: Bar, *, zone_low: float, zone_high: float, available_at: int,
  112|                reference: str, already_touched: bool) -> Optional[MarketEvent]:
  113|     """MKT-E06 for one bar. The formation bar is not a touch (`available_at < bar`).
  114| 
  115|     MKT-E06 is the FIRST overlapping bar, so the caller declares whether the zone was
  116|     already touched; once it was, no later overlap is a touch event (`zone_touches`).
  117|     """
  118|     if already_touched or available_at >= bar.index:
  119|         return None
  120|     if not gp.overlap(bar, zone_low, zone_high):
  121|         return None
  122|     return MarketEvent(ZONE_TOUCH, bar.index, bar.index, _empty_pid(ZONE_TOUCH),
  123|                        reference=reference, reference_price=zone_low)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.market.events:_empty_pid  src/semantics/market/events.py:42  `def _empty_pid(concept_id: str) -> str:`
- features.smc._geometry:is_mitigated  src/features/smc/_geometry.py:118  `def is_mitigated(zone: Zone, candle: "Candle") -> bool:`  - A zone is mitigated once price has traded back INTO it (any overlap), regardless of
TRIVIAL (omitted, <= 4 lines): overlap

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
features.smc._geometry.Zone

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


============================== PACKET B-0441 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0441 (tier B) - root semantics.market.levels:Level.__post_init__
- Intended behaviour (spec):
  [semantics.market.levels] (authority: src/semantics/market/levels.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-L01 liquidity_level and MKT-L02 derived_level.
  - A LEVEL is a price the market defined. It never carries a role (objective / stop): roles are Trading-layer bindings onto a level (I-10).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Level.__post_init__ -> Level.with_status [i] -> prior_day_levels [i] -> structural_range_levels [i] -> equal_cluster_level [i] -> equilibrium [i] -> candle_extreme [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### semantics.market.levels:Level.__post_init__  (src/semantics/market/levels.py:52-59)
   52|     def __post_init__(self) -> None:
   53|         if self.available_at < self.formed_at:
   54|             raise ValueError(f"{self.concept_id}: available_at {self.available_at} < formed_at {self.formed_at}")
   55|         if self.concept_id == LIQUIDITY_LEVEL:
   56|             if self.founding not in FOUNDINGS:
   57|                 raise ValueError(f"unknown founding {self.founding!r}")
   58|             if self.side is None:
   59|                 raise ValueError("a liquidity level must declare its side")

### semantics.market.levels:prior_day_levels  (src/semantics/market/levels.py:107-113)
  107| def prior_day_levels(day_high: float, day_low: float, *, formed_at: int, available_at: int,
  108|                      clock: str) -> tuple[Level, Level]:
  109|     """PDH / PDL. The clock is declared by the caller (F-066: broker day is not the UTC day)."""
  110|     if not clock:
  111|         raise ValueError("prior_day requires a declared clock")
  112|     return range_levels(day_high, day_low, founding="prior_day", formed_at=formed_at,
  113|                         available_at=available_at, timeframe="D1", clock=clock)

### semantics.market.levels:structural_range_levels  (src/semantics/market/levels.py:116-126)
  116| def structural_range_levels(candles: Sequence[Bar], *, clock_id: str, formed_at: int,
  117|                             available_at: int, clock: str, session: str = "UNKNOWN",
  118|                             timeframe: str = "M15") -> tuple[Level, Level]:
  119|     """M15 structural-range edges. The envelope is built by `m15_structural_range.from_child_window`."""
  120|     from config_layer.m15_structural_range import from_child_window
  121| 
  122|     if not clock:
  123|         raise ValueError("m15_structural_range requires a declared clock")
  124|     env = from_child_window(list(candles), clock_id, session=session)
  125|     return range_levels(env.h_ref, env.l_ref, founding="m15_structural_range", formed_at=formed_at,
  126|                         available_at=available_at, timeframe=timeframe, clock=clock)

### semantics.market.levels:equal_cluster_level  (src/semantics/market/levels.py:129-145)
  129| def equal_cluster_level(window: Sequence[Bar], *, k: int, atr_abs: float, tolerance_atr: float,
  130|                         side: Side, max_swings: int = 8, timeframe: str = "M15") -> Optional[Level]:
  131|     """EQH / EQL: the most recent swing with another swing within `tolerance_atr * atr_abs`.
  132| 
  133|     Reuses `features.smc.levels._nearest_equal_cluster` over `collect_causal_swings`. Returns
  134|     None when no cluster exists (absence is None, never a sentinel price — I-7).
  135|     """
  136|     kind = "high" if side is Side.UPPER else "low"
  137|     swings = collect_causal_swings(window, k, kind, max_count=max_swings)
  138|     hit = _nearest_equal_cluster(swings, atr_abs, tolerance_atr)
  139|     if hit is None:
  140|         return None
  141|     pid = parameterization_id(LIQUIDITY_LEVEL,
  142|                               {"founding": "equal_cluster", "k": int(k), "tolerance_atr": float(tolerance_atr)},
  143|                               ("founding", "k", "tolerance_atr"))
  144|     return Level(LIQUIDITY_LEVEL, float(hit.price), side, "equal_cluster", timeframe, "bar_close",
  145|                  int(hit.index), int(hit.index) + k, pid)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.market.levels:range_levels  src/semantics/market/levels.py:93  `def range_levels(h_ref: float, l_ref: float, *, founding: str, formed_at: int, available_at: int,`  - Upper and lower boundary of a founded range (SEM-011 envelope, parent C1, weekly box …).
- config_layer.m15_structural_range:from_child_window  src/config_layer/m15_structural_range.py:70  `def from_child_window(`  - Build the envelope from a child-candle list. Same identities as the
- features.smc._geometry:collect_causal_swings  src/features/smc/_geometry.py:79  `def collect_causal_swings(window: "Sequence[Candle]", k: int, kind: str, max_count: int = 8) -> list[SwingPoint]:`  - All CONFIRMED swings of `kind` ("high"|"low") visible in `window`, most-recent-first,
- features.smc.levels:_nearest_equal_cluster  src/features/smc/levels.py:39  `def _nearest_equal_cluster(`  - The most recent swing that has at least one OTHER swing (any recency) within
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.market.levels:_derived  src/semantics/market/levels.py:150  `def _derived(price: float, side: Optional[Side], anchor: str, kind: str, params: dict,`
TRIVIAL (omitted, <= 4 lines): Level.with_status, equilibrium, candle_extreme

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


============================== PACKET B-0442 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0442 (tier B) - root semantics.market.zones:close_relation
- Intended behaviour (spec):
  [semantics.market.zones] (authority: src/semantics/market/zones.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market ZONES MKT-Z01..Z05.
  - Lifecycle (FILLED is PROPOSED and is not emitted):
  - MKT-Z01 range ACTIVE -> REFOUNDED on MKT-E12 MKT-Z02 fvg ACTIVE -> TOUCHED; available_at = close of bar i+1 MKT-Z03 order_block ACTIVE -> TOUCHED -> BROKEN; one zone per break onset MKT-Z04 breaker FLIPPED -> TOUCHED; available_at = first bar the finder returns it MKT-Z05 ob_body_zone ACTIVE -> TOUCHED; available_at = first bar the finder returns it
  - Absence is `present=False` with low/high None. A zone that has been touched or broken stays present. The per-bar view is the most recently available zone of that type.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): close_relation -> range_zone [i] -> apply_clock_rollover [i] -> fvg_views [i] -> order_block_views [i] -> _onsets -> _ob_status -> _broken
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.market.zones:close_relation  (src/semantics/market/zones.py:57-65)
   57| def close_relation(zone: MarketZone, bar: Bar) -> Optional[float]:
   58|     """None when no zone is present. 0.0 when close is inside or exactly on an edge."""
   59|     if not zone.present or zone.low is None or zone.high is None:
   60|         return None
   61|     if zone.low <= bar.close <= zone.high:
   62|         return 0.0
   63|     if bar.close > zone.high:
   64|         return bar.close - zone.high
   65|     return bar.close - zone.low

### semantics.market.zones:range_zone  (src/semantics/market/zones.py:68-87)
   68| def range_zone(upper: Level, lower: Level) -> MarketZone:
   69|     """MKT-Z01 from two MKT-L01 edges of one founding and one formation."""
   70|     if upper.concept_id != LIQUIDITY_LEVEL or lower.concept_id != LIQUIDITY_LEVEL:
   71|         raise ValueError("a range is two liquidity levels")
   72|     if upper.founding != lower.founding:
   73|         raise ValueError(f"range edges founding {upper.founding!r} != {lower.founding!r}")
   74|     if upper.formed_at != lower.formed_at:
   75|         raise ValueError("range edges must share a formation bar")
   76|     if upper.side is not Side.UPPER or lower.side is not Side.LOWER:
   77|         raise ValueError("range edges must be UPPER and LOWER")
   78|     if upper.price < lower.price:
   79|         raise ValueError(f"upper {upper.price} < lower {lower.price}")
   80|     if upper.clock != lower.clock or upper.timeframe != lower.timeframe:
   81|         raise ValueError("range edges must share timeframe and clock")
   82|     pid = parameterization_id(RANGE, {"founding": upper.founding}, ("founding",))
   83|     return MarketZone(
   84|         RANGE, pid, True, ZoneStatus.ACTIVE, lower.price, upper.price,
   85|         upper.formed_at, max(upper.available_at, lower.available_at),
   86|         founding=upper.founding, clock=upper.clock,
   87|     )

### semantics.market.zones:fvg_views  (src/semantics/market/zones.py:107-138)
  107| def fvg_views(bars: Sequence[Bar]) -> tuple[MarketZone, ...]:
  108|     """MKT-Z02 per bar. `available_at` is the bar after the middle candle (close of i+1)."""
  109|     pid = _pid(FVG, {}, ())
  110|     seq = list(bars)
  111|     if not seq:
  112|         return ()
  113|     by_index = {b.index: pos for pos, b in enumerate(seq)}
  114|     found = []
  115|     for zone in _find_fvg_events(seq):
  116|         pos = by_index.get(zone.formed_at_index)
  117|         if pos is None or pos + 1 >= len(seq):
  118|             continue
  119|         found.append((zone, seq[pos + 1].index))
  120|     out: list[MarketZone] = []
  121|     for i, bar in enumerate(seq):
  122|         eligible = [(z, av) for z, av in found if av <= bar.index]
  123|         if not eligible:
  124|             out.append(absent(FVG, pid))
  125|             continue
  126|         zone, available_at = eligible[-1]
  127|         status = ZoneStatus.ACTIVE
  128|         for b in seq[: i + 1]:
  129|             if b.index <= available_at:
  130|                 continue
  131|             if gp.overlap(b, zone.low, zone.high):
  132|                 status = ZoneStatus.TOUCHED
  133|                 break
  134|         out.append(MarketZone(
  135|             FVG, pid, True, status, zone.low, zone.high, zone.formed_at_index, available_at,
  136|             bullish=zone.bullish,
  137|         ))
  138|     return tuple(out)

### semantics.market.zones:order_block_views  (src/semantics/market/zones.py:184-201)
  184| def order_block_views(bars: Sequence[Bar], *, k: int) -> tuple[MarketZone, ...]:
  185|     """MKT-Z03 per bar. A BROKEN zone stays present."""
  186|     pid = _pid(ORDER_BLOCK, {"k": int(k)}, ("k",))
  187|     seq = list(bars)
  188|     specs = _onsets(seq, k)
  189|     out: list[MarketZone] = []
  190|     for bar in seq:
  191|         eligible = [s for s in specs if s["available_at"] <= bar.index]
  192|         if not eligible:
  193|             out.append(absent(ORDER_BLOCK, pid))
  194|             continue
  195|         spec = eligible[-1]
  196|         out.append(MarketZone(
  197|             ORDER_BLOCK, pid, True, _ob_status(seq, spec, bar.index),
  198|             spec["low"], spec["high"], spec["formed_at"], spec["available_at"],
  199|             bullish=spec["bullish"],
  200|         ))
  201|     return tuple(out)

### semantics.market.zones:_onsets  (src/semantics/market/zones.py:141-169)
  141| def _onsets(bars: Sequence[Bar], k: int) -> list[dict]:
  142|     """One order-block zone per onset. Later bars that re-fire the same origin are not new zones.
  143| 
  144|     `_find_break_events` emits a break on every bar beyond the swing (recorded on MKT-Z03).
  145|     Collapsing a consecutive same-origin run to its first bar is the MKT-E02 onset reading.
  146|     The finder itself is not modified.
  147|     """
  148|     seq = list(bars)
  149|     events = _find_break_events(seq, k)
  150|     onsets: list[dict] = []
  151|     prev_key = None
  152|     for break_pos, bullish in events:
  153|         origin_pos = _origin_candle(seq, break_pos, bullish)
  154|         if origin_pos is None:
  155|             prev_key = None
  156|             continue
  157|         origin = seq[origin_pos]
  158|         key = (origin.index, bullish, float(origin.low), float(origin.high))
  159|         if key == prev_key:
  160|             continue
  161|         prev_key = key
  162|         onsets.append({
  163|             "low": float(origin.low),
  164|             "high": float(origin.high),
  165|             "bullish": bullish,
  166|             "formed_at": origin.index,
  167|             "available_at": seq[break_pos].index,
  168|         })
  169|     return onsets

### semantics.market.zones:_ob_status  (src/semantics/market/zones.py:172-181)
  172| def _ob_status(bars: Sequence[Bar], spec: dict, upto: int) -> ZoneStatus:
  173|     status = ZoneStatus.ACTIVE
  174|     for bar in bars:
  175|         if bar.index < spec["available_at"] or bar.index > upto:
  176|             continue
  177|         if _broken(bar, spec["low"], spec["high"], spec["bullish"]):
  178|             return ZoneStatus.BROKEN
  179|         if bar.index > spec["available_at"] and gp.overlap(bar, spec["low"], spec["high"]):
  180|             status = ZoneStatus.TOUCHED
  181|     return status
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.market.zones:_pid  src/semantics/market/zones.py:97  `def _pid(concept_id: str, params: dict, bearing: tuple[str, ...]) -> str:`
- features.smc.fvg:_find_fvg_events  src/features/smc/fvg.py:23  `def _find_fvg_events(bars: "Sequence[Candle]") -> list[Zone]:`  - All FVG zones formed in `bars`, oldest-first, regardless of fill status. A 3-candle
- semantics.market.zones:absent  src/semantics/market/zones.py:53  `def absent(concept_id: str, param_id: str) -> MarketZone:`
- semantics.geometry:overlap  src/semantics/geometry.py:50  `def overlap(bar: Bar, zone_low: float, zone_high: float) -> bool:`  - GP-05 (edges inclusive) = features.smc._geometry.is_mitigated.
- features.smc.order_block:_find_break_events  src/features/smc/order_block.py:40  `def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:`  - All (position, bullish) structural-break events in `bars`, oldest-first. A break at
- features.smc.order_block:_origin_candle  src/features/smc/order_block.py:25  `def _origin_candle(bars: "Sequence[Candle]", break_pos: int, bullish: bool) -> Optional[int]:`  - Scan backward from `break_pos - 1` for the nearest opposite-colored candle (the OB
- semantics.geometry:beyond  src/semantics/geometry.py:33  `def beyond(bar: Bar, level: float, side: Side) -> bool:`  - GP-02 (strict).
TRIVIAL (omitted, <= 4 lines): apply_clock_rollover, _broken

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


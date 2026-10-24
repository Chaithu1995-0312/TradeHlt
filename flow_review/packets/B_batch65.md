
============================== PACKET B-0415 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0415 (tier B) - root semantics.execution.result:position_result
- Intended behaviour (spec):
  [semantics.execution.result] (authority: src/semantics/execution/result.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-09 position result. gross R from the bar replay; net subtracts TRS-07 cost and DEX-08 carry.
  - walk is bar_replay here (OHLC bars). broker_fills (live / paper fills) is a different walk and is never pooled with it (F-010). The identity also names the position's DEX-01 size, DEX-06 schedule and DEX-07 rule parameterizations.
  [semantics.trading.cost] (authority: src/semantics/trading/cost.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-07 cost. UNKNOWN is None, never 0. The R figure is the cost model's own cost_r.
  - A component cost depends on the exit kind, so it is available on the exit bar. A flat bps cost does not, so it stays on the plan bar.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): position_result -> component_cost -> _unavailable -> _exit_kind -> flat_cost
- Called from: semantics.trading.outcome:_charge

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.result:position_result  (src/semantics/execution/result.py:52-103)
   52| def position_result(
   53|     position: Position,
   54|     size: PositionSize,
   55|     *,
   56|     basis: str,
   57|     cost_model: object = None,
   58|     cost_source: Optional[str] = None,
   59|     carry: Optional[Carry] = None,
   60| ) -> Optional[PositionResult]:
   61|     """None while the position is open. A gross result carries no cost model (I-15)."""
   62|     if basis not in ("gross", "net"):
   63|         raise ValueError(f"DEX-09 basis {basis!r} is outside ['gross', 'net']")
   64|     if basis == "gross" and (cost_model is not None or carry is not None):
   65|         raise ValueError("I-15: a gross result carries no cost model and no carry")
   66|     if basis == "net" and cost_model is None:
   67|         raise ValueError("I-15: a net result requires a cost model other than none")
   68|     if position.state != CLOSED or position.gross_r is None or position.exit_bar is None:
   69|         return None
   70|     params: dict = {
   71|         "walk": BAR_REPLAY, "basis": basis, "cost_model": "none",
   72|         "position_size": size.parameterization_id,
   73|         "exit_schedule": position.schedule.parameterization_id,
   74|         "exit_rule": position.rule.parameterization_id,
   75|     }
   76|     gross = float(position.gross_r)
   77|     if basis == "gross":
   78|         pid = parameterization_id(POSITION_RESULT, params, tuple(params))
   79|         return PositionResult(POSITION_RESULT, pid, position.exit_bar, gross, None, BAR_REPLAY,
   80|                               basis, "none", None, position.exit_bar)
   81|     side = "long" if position.direction.value == "LONG" else "short"
   82|     entry = position.fill.price
   83|     if isinstance(cost_model, ComponentCostModel):
   84|         if cost_source is not None and cost_source != cost_model.source:
   85|             raise ValueError("DEX-09 cost_source must be the component model's source")
   86|         charged = component_cost(cost_model, entry=entry, risk_distance=position.risk_distance,
   87|                                  exit_kind=_exit_kind(position), direction=side,
   88|                                  exit_bar=position.exit_bar)
   89|     elif isinstance(cost_model, CostModel):
   90|         charged = flat_cost(cost_model, entry=entry, risk_distance=position.risk_distance,
   91|                             cost_source=cost_source, plan_bar=position.fill.bar)
   92|     else:
   93|         raise TypeError(f"DEX-09 cost model {type(cost_model).__name__} is not a TRS-07 model")
   94|     if charged is None:
   95|         raise ValueError("TRS-07 cost model status UNKNOWN yields no cost")
   96|     if carry is not None and carry.cost_source != charged.cost_source:
   97|         raise ValueError("DEX-09 carry and cost must name one calibration (cost_source)")
   98|     params["cost_model"] = charged.cost_model
   99|     params["cost_source"] = charged.cost_source
  100|     pid = parameterization_id(POSITION_RESULT, params, tuple(params))
  101|     net = None if carry is None else gross - charged.cost_r - carry.carry_r
  102|     return PositionResult(POSITION_RESULT, pid, position.exit_bar, gross, net, BAR_REPLAY, basis,
  103|                           charged.cost_model, charged.cost_source, position.exit_bar, charged, carry)

### semantics.trading.cost:component_cost  (src/semantics/trading/cost.py:35-63)
   35| def component_cost(
   36|     model: ComponentCostModel,
   37|     *,
   38|     entry: float,
   39|     risk_distance: Optional[float],
   40|     exit_kind: str,
   41|     direction: str,
   42|     exit_bar: int,
   43|     nights_held: int = 0,
   44| ) -> Optional[Cost]:
   45|     """None when status is UNKNOWN, before cost_r (that call raises unless MEASURED).
   46| 
   47|     INSUFFICIENT_DATA is not absence: the authority raises UnmeasuredCostError.
   48|     nights_held defaults to 0, which is "no overnight", not a hidden calibration.
   49|     available_at is the exit bar: the exit kind is not knowable before then.
   50|     """
   51|     if model.status == UNKNOWN:
   52|         return None
   53|     if _unavailable(risk_distance):
   54|         return None
   55|     value = model.cost_r(
   56|         entry, float(risk_distance), exit_kind=exit_kind, direction=direction, nights_held=nights_held,
   57|     )
   58|     source = model.source
   59|     if not source:
   60|         raise ValueError("TRS-07 cost_source is empty")
   61|     pid = parameterization_id(COST, {"cost_model": "component", "cost_source": source},
   62|                               ("cost_model", "cost_source"))
   63|     return Cost(COST, pid, exit_bar, float(value), "component", source)

### semantics.execution.result:_exit_kind  (src/semantics/execution/result.py:43-49)
   43| def _exit_kind(position: Position) -> str:
   44|     """Cost-model exit kind: stops are stop orders; rule closes are market closes."""
   45|     if position.stop_exit:
   46|         return "SL_HIT"
   47|     if position.exit_reason is ExitReason.TARGET_FINAL:
   48|         return "TP_HIT"
   49|     return "TIMEOUT"

### semantics.trading.cost:flat_cost  (src/semantics/trading/cost.py:66-83)
   66| def flat_cost(
   67|     model: CostModel,
   68|     *,
   69|     entry: float,
   70|     risk_distance: Optional[float],
   71|     cost_source: str,
   72|     plan_bar: int,
   73| ) -> Optional[Cost]:
   74|     """CostModel has no status. cost_source is required (identity-bearing, domain str)."""
   75|     if not isinstance(cost_source, str) or not cost_source:
   76|         raise ValueError("TRS-07 flat_bps requires a non-empty cost_source")
   77|     if _unavailable(risk_distance):
   78|         return None
   79|     value = model.cost_r(entry, float(risk_distance))
   80|     pid = parameterization_id(
   81|         COST, {"cost_model": "flat_bps", "cost_source": cost_source}, ("cost_model", "cost_source"),
   82|     )
   83|     return Cost(COST, pid, plan_bar, float(value), "flat_bps", cost_source)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): _unavailable

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3]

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


============================== PACKET B-0416 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0416 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.execution.fill] (authority: src/semantics/execution/fill.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-03 fill. An admitted plan becomes a position at the TRS-04 entry's bar and price.
  - Entry slippage is a TRS-07 cost, never folded into the price, so it is charged once.
  [semantics.execution.portfolio] (authority: src/semantics/execution/portfolio.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-02 portfolio admission. Over a cap the plan is FILTERED, never trimmed (D3-4).
  - Open risk is each open position's risk_fraction at entry; a stop moved after TP1 does not lower it. Positions of the same thesis count like any other and may overlap (D3-5). `PortfolioAllocator` is deliberately not called: it trims risk to fit (recorded divergence).
  [semantics.execution.position] (authority: src/semantics/execution/position.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-05 position under DEX-06 exit schedule and DEX-07 exit rule.
  - The resting exits (stop, TP1 partial, trailed runner, TP2, stop first on a shared bar) ARE `research.oracle.multi_tp_walk`; nothing here re-walks them. A DEX-07 rule that fires on the k-th bar after the fill closes the position at that bar's close AFTER the bar's resting fills (after_resting_fills). That is exactly a walk truncated to k bars with TIMEOUT_MARK_TO_CLOSE: the walk settles every bar's stop/targets first and marks the remainder at the last close.
  - The thesis invalidation is recorded on the thesis by slice-2 code (mark_failed) whatever the rule says; this module only reads it (D3-1). Closing a position never changes the thesis.
  [semantics.execution.size] (authority: src/semantics/execution/size.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-01 position size. quantity = risk_fraction * equity / R.
  - risk_fraction is a FRACTION (0.01 = 1 percent). A percent passed by mistake would size the position 100x too large, so anything outside (0, 1) raises (F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): position_size -> _check_fraction -> fill [i] -> admit [i] -> exit_rule [i] -> replay_position [i] -> _target_price -> _rule_firings
- Called from: semantics.integration.checks:check_positions

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.size:position_size  (src/semantics/execution/size.py:41-64)
   41| def position_size(
   42|     plan: TradePlan,
   43|     *,
   44|     risk_fraction: float,
   45|     equity: float,
   46|     equity_basis: str,
   47| ) -> Optional[PositionSize]:
   48|     """None when R is 0. equity is realised equity as of the plan bar (never open P&L)."""
   49|     fraction = _check_fraction(risk_fraction)
   50|     if equity_basis not in EQUITY_BASES:
   51|         raise ValueError(f"DEX-01 equity_basis {equity_basis!r} is outside {EQUITY_BASES}")
   52|     if not float(equity) > 0.0:
   53|         raise ValueError(f"DEX-01 equity {equity!r} must be positive")
   54|     risk = plan.R
   55|     if risk <= 0:
   56|         return None
   57|     pid = parameterization_id(
   58|         POSITION_SIZE, {"risk_fraction": fraction, "equity_basis": equity_basis},
   59|         ("risk_fraction", "equity_basis"),
   60|     )
   61|     quantity = fraction * float(equity) / risk
   62|     return PositionSize(
   63|         POSITION_SIZE, pid, plan.available_at, quantity, fraction, float(equity), equity_basis,
   64|     )

### semantics.execution.fill:fill  (src/semantics/execution/fill.py:31-37)
   31| def fill(entry: Entry, admission: Admission) -> Optional[Fill]:
   32|     """None when the plan was FILTERED. Never earlier than the entry or the admission (I-6)."""
   33|     if admission.verdict != ADMITTED:
   34|         return None
   35|     pid = parameterization_id(FILL, {"entry_semantics": entry.entry_semantics}, ("entry_semantics",))
   36|     available = max(entry.available_at, admission.available_at, entry.bar)
   37|     return Fill(FILL, pid, available, float(entry.price), entry.bar, entry.entry_semantics, entry.divergence)

### semantics.execution.portfolio:admit  (src/semantics/execution/portfolio.py:36-64)
   36| def admit(
   37|     size: PositionSize,
   38|     open_positions: Sequence[PositionSize],
   39|     *,
   40|     max_concurrent_positions: int,
   41|     max_open_risk: float,
   42|     bar: int,
   43| ) -> Admission:
   44|     """`open_positions` are the sizes of the positions open at `bar`'s close.
   45| 
   46|     The risk sum uses math.fsum so three positions of 0.01 equal a cap of 0.03 (no hidden epsilon).
   47|     """
   48|     if type(max_concurrent_positions) is not int or max_concurrent_positions < 0:
   49|         raise ValueError(f"DEX-02 max_concurrent_positions {max_concurrent_positions!r} must be an int >= 0")
   50|     cap = float(max_open_risk)
   51|     if not 0.0 <= cap <= 1.0:
   52|         raise ValueError(f"DEX-02 max_open_risk {max_open_risk!r} must be a fraction of equity, never a percent")
   53|     if bar < size.available_at:
   54|         raise ValueError(f"DEX-02 bar {bar} is earlier than the size's available_at {size.available_at} (I-6)")
   55|     pid = parameterization_id(
   56|         PORTFOLIO_ADMISSION,
   57|         {"max_concurrent_positions": max_concurrent_positions, "max_open_risk": cap},
   58|         ("max_concurrent_positions", "max_open_risk"),
   59|     )
   60|     fits_count = len(open_positions) + 1 <= max_concurrent_positions
   61|     fits_risk = math.fsum([p.risk_fraction for p in open_positions] + [size.risk_fraction]) <= cap
   62|     if fits_count and fits_risk:
   63|         return Admission(PORTFOLIO_ADMISSION, pid, bar, ADMITTED, None, size, bar)
   64|     return Admission(PORTFOLIO_ADMISSION, pid, bar, FILTERED, PORTFOLIO_CAP, size, bar)

### semantics.execution.position:exit_rule  (src/semantics/execution/position.py:135-147)
  135| def exit_rule(on_invalidation: str, *, plan_bar: int, ttl_bars: Optional[int] = None,
  136|               precedence: str = AFTER_RESTING_FILLS) -> ExitRule:
  137|     if on_invalidation not in ON_INVALIDATION:
  138|         raise ValueError(f"DEX-07 on_invalidation {on_invalidation!r} is outside {ON_INVALIDATION}")
  139|     if precedence != AFTER_RESTING_FILLS:
  140|         # `absolute` is a legacy value with a recorded divergence (it can cancel a fill that
  141|         # already happened on the bar); the contract never builds it.
  142|         raise ValueError(f"DEX-07 precedence {precedence!r}: only '{AFTER_RESTING_FILLS}' is the contract value")
  143|     if ttl_bars is not None and (type(ttl_bars) is not int or ttl_bars < 1):
  144|         raise ValueError(f"DEX-07 ttl_bars {ttl_bars!r} must be an int >= 1 or None")
  145|     params = {"on_invalidation": on_invalidation, "precedence": precedence, "ttl_bars": ttl_bars}
  146|     pid = parameterization_id(EXIT_RULE, params, tuple(params))
  147|     return ExitRule(EXIT_RULE, pid, plan_bar, on_invalidation, precedence, ttl_bars)

### semantics.execution.position:replay_position  (src/semantics/execution/position.py:191-249)
  191| def replay_position(
  192|     plan: TradePlan,
  193|     fill: Fill,
  194|     schedule: ExitSchedule,
  195|     rule: ExitRule,
  196|     future_bars: Sequence,
  197|     *,
  198|     origin_price: Optional[float] = None,
  199|     approval: Optional[Approval] = None,
  200| ) -> Position:
  201|     """bar_replay of one position. `future_bars` are the bars strictly after the fill bar.
  202| 
  203|     `approval` is the DEX-04 verdict when it follows a resting fill; FILTERED closes the
  204|     position at that bar's close (UNCONFIRMED). The earliest firing rule wins; on one bar the
  205|     order is UNCONFIRMED, INVALIDATION, ORIGIN, TIMEOUT. Without a firing rule the walk runs
  206|     over every bar given; reaching their end leaves the position OPEN or PARTIAL.
  207|     """
  208|     if fill.price != plan.entry.price:
  209|         raise ValueError("DEX-03 the fill price must be the plan's entry price")
  210|     direction = plan.thesis.direction
  211|     if direction not in (Bias.LONG, Bias.SHORT):
  212|         raise ValueError(f"DEX-05 direction {direction!r} is not LONG or SHORT")
  213|     bars = list(future_bars)
  214|     for bar in bars:
  215|         if bar.index <= fill.bar:
  216|             raise ValueError(f"DEX-05 bar {bar.index} is not after the fill bar {fill.bar} (I-6)")
  217|     pid = parameterization_id(POSITION, {}, ())
  218|     risk = plan.R
  219|     tp1 = _target_price(plan, 1)
  220|     tp2 = _target_price(plan, 2)
  221|     firings = _rule_firings(plan, fill, rule, bars, origin_price, approval)
  222|     reason_at = None
  223|     horizon = len(bars)
  224|     if firings:
  225|         horizon = min(firings.values())
  226|         reason_at = next(r for r in _RULE_ORDER if firings.get(r) == horizon)
  227|     walked = bars[:horizon]
  228|     if not walked:
  229|         return Position(POSITION, pid, fill.available_at, OPEN, direction, fill, schedule, rule,
  230|                         None, None, None, None, False, None, risk)
  231|     result = multi_tp_walk(
  232|         fill.price, "long" if direction is Bias.LONG else "short", plan.stop.price, tp1, tp2, walked,
  233|         partial_fraction=schedule.partial_fraction, trail_fraction=schedule.trail_fraction,
  234|         tie_break=TIE_BREAK_PRODUCTION, timeout_pricing=TIMEOUT_MARK_TO_CLOSE,
  235|         max_forward=len(walked), entry_index=fill.bar,
  236|     )
  237|     last_bar = int(walked[result.duration_candles - 1].index)
  238|     tp1_bar = None if result.bars_to_tp1 is None else int(walked[result.bars_to_tp1 - 1].index)
  239|     if result.outcome == OUT_TIMEOUT:
  240|         if reason_at is None:
  241|             state = PARTIAL if result.reached_tp1 else OPEN
  242|             return Position(POSITION, pid, last_bar, state, direction, fill, schedule, rule,
  243|                             None, None, None, None, result.reached_tp1, tp1_bar, risk)
  244|         exit_reason = reason_at
  245|     else:
  246|         exit_reason = _WALK_REASON[result.outcome]
  247|     return Position(POSITION, pid, last_bar, CLOSED, direction, fill, schedule, rule,
  248|                     exit_reason, last_bar, float(result.exit_price), float(result.rr_gross),
  249|                     result.reached_tp1, tp1_bar, risk)

### semantics.execution.position:_rule_firings  (src/semantics/execution/position.py:165-188)
  165| def _rule_firings(plan: TradePlan, fill: Fill, rule: ExitRule, bars: Sequence,
  166|                   origin_price: Optional[float], approval: Optional[Approval]) -> dict:
  167|     thesis = plan.thesis
  168|     firings: dict = {}
  169|     if approval is not None and approval.verdict == APPROVAL_FILTERED:
  170|         if approval.bar <= fill.bar:
  171|             raise ValueError("DEX-04 a plan FILTERED on or before its fill bar never fills (no position)")
  172|         k = _first(bars, lambda b: b.index == approval.bar)
  173|         if k is not None:
  174|             firings[ExitReason.UNCONFIRMED] = k
  175|     if rule.on_invalidation == CLOSE_ON_INVALIDATION:
  176|         k = _first(bars, lambda b: breach(thesis.invalidation, b, thesis.direction) is not None)
  177|         if k is not None:
  178|             firings[ExitReason.INVALIDATION] = k
  179|     if rule.on_invalidation == CLOSE_ON_ORIGIN:
  180|         if origin_price is None:
  181|             raise ValueError("DEX-07 close_on_origin needs the founding MKT-E04 candle's open")
  182|         side = Side.LOWER if thesis.direction is Bias.LONG else Side.UPPER
  183|         k = _first(bars, lambda b: gp.beyond(b, float(origin_price), side))
  184|         if k is not None:
  185|             firings[ExitReason.ORIGIN] = k
  186|     if rule.ttl_bars is not None and rule.ttl_bars <= len(bars):
  187|         firings[ExitReason.TIMEOUT] = rule.ttl_bars
  188|     return firings
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- research.oracle.multi_tp_walk:multi_tp_walk  src/research/oracle/multi_tp_walk.py:143  `def multi_tp_walk(`  - Walk `future` under the SEM-017 two-target partial-exit geometry.
- semantics.execution.position:_first  src/semantics/execution/position.py:157  `def _first(bars: Sequence, predicate) -> Optional[int]:`  - 1-based position of the first bar satisfying the predicate.
- semantics.trading.roles:breach  src/semantics/trading/roles.py:61  `def breach(invalidation: Invalidation, bar: Bar, move_bias: Bias):`  - MKT-E10 against the thesis direction. None when the close is not strictly beyond.
- semantics.geometry:beyond  src/semantics/geometry.py:33  `def beyond(bar: Bar, level: float, side: Side) -> bool:`  - GP-02 (strict).
TRIVIAL (omitted, <= 4 lines): _check_fraction, _target_price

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


============================== PACKET B-0418 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0418 (tier B) - root semantics.identity:SemanticIdentity.id
- Intended behaviour (spec):
  [semantics.identity] (authority: src/semantics/identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Identity contract (SEMANTIC_OS_V2_MEANING_PLANE.md §5).
  - SEMANTIC = (concept_id, kind, reference, timeframe, clock, availability_rule) PARAMETERIZATION= identity-bearing parameters only -> parameterization_id SETTINGS = config_hash / config_version (lineage; never identity) REPRESENTATION = SEMANTIC + parameterization_id + producer_id + encoding + schema_version INSTANCE = SEMANTIC + parameterization_id + instance_key (NO producer: engine and resolver describing the same bar are two representations, never one id — L3 §7.2 forbidden equality)
  - `parameterization_id` reuses `crt_identity_schema.derive_constructor_id` (the canonical-JSON sha256 the frozen L3 contract already uses for constructor identity) so both ids share one discipline.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticIdentity.id -> RepresentationIdentity.id [i] -> _canonical_hash
- Called from: semantics.identity:instance_id

CODE (only these functions are under review; STUBS are context only)
### semantics.identity:RepresentationIdentity.id  (src/semantics/identity.py:73-80)
   73|     def id(self) -> str:
   74|         return _canonical_hash({
   75|             "semantic": self.semantic.id,
   76|             "parameterization_id": self.parameterization_id,
   77|             "producer_id": self.producer_id,
   78|             "encoding": self.encoding,
   79|             "schema_version": self.schema_version,
   80|         })
TRIVIAL (omitted, <= 4 lines): SemanticIdentity.id, _canonical_hash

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


============================== PACKET B-0419 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0419 (tier B) - root semantics.integration.checks:Row.to_dict
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Row.to_dict -> CheckContext.__post_init__ [i] -> CheckContext.ohlc [i] -> to_bar -> _Contract.__post_init__ [i] -> _cmp_sweep_detected [i] -> _cmp_two_sided [i] -> _fm060_on_slot
- Called from: semantics.integration.checks:_contract_thesis, semantics.integration.checks:check_displacements, semantics.integration.checks:check_positions, semantics.integration.checks:check_sweeps, semantics.integration.checks:check_thesis_lifecycle

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:_Contract.__post_init__  (src/semantics/integration/checks.py:494-500)
  494|     def __post_init__(self) -> None:
  495|         for j, end in enumerate(self.life.ended):
  496|             if end is not None and end[0] is LevelStatus.SWEPT:
  497|                 self.swept_on.setdefault(end[1], {}).setdefault(self.life.levels[j].side.value, []).append(j)
  498|         for i, evs in enumerate(self.life.events):
  499|             if len(evs) != sum(len(v) for v in self.swept_on.get(i, {}).values()):
  500|                 raise AssertionError(f"lifecycle events and SWEPT levels disagree on bar {i}")

### semantics.integration.checks:_cmp_sweep_detected  (src/semantics/integration/checks.py:627-641)
  627| def _cmp_sweep_detected(ctx, cs, i, bar, key, cid, slot):
  628|     v = bool(slot[key])
  629|     hits = _e01_sides(cs, i)
  630|     if v and hits:
  631|         return [_row(cid, bar, AGREE, key, 1, sorted(hits))]
  632|     if not v and not hits:
  633|         return []
  634|     if v:
  635|         fired = [s for s in (UPPER, LOWER) if _slot_rule(cs, i, s)]
  636|         note, ref = _why_slot_fired(cs, i, fired[0]) if fired else (NOTE_OTHER, None)
  637|     else:
  638|         side, swept = next(iter(hits.items()))
  639|         note, ref = _why_contract_fired(cs, i, side, swept, None, hits)
  640|     verdict, dref = _verdict(ctx, cid, ref)
  641|     return [_row(cid, bar, verdict, key, int(v), sorted(hits), note, dref)]

### semantics.integration.checks:_cmp_two_sided  (src/semantics/integration/checks.py:656-669)
  656| def _cmp_two_sided(ctx, cs, i, bar, key, cid, slot):
  657|     """MKT-C04 contract v2 (`conditions.two_sided_sweep`: MKT-E01 events of both sides within W).
  658|     A disagreement is attributed to the recorded FM-060 divergence only when FM-060 on the slot's
  659|     own liquidity_sweep history reproduces the slot value; anything else stays UNEXPLAINED."""
  660|     v, want = bool(slot[key]), cs.two_sided[i]
  661|     if want is None:
  662|         return [] if not v else [_row(cid, bar, UNEXPLAINED, key, 1, None, "slot is 1 with no swing reference")]
  663|     if v == want:
  664|         return [_row(cid, bar, AGREE, key, int(v), want)] if v else []
  665|     if _fm060_on_slot(ctx, i, cs.window) == v:
  666|         return [_row(cid, bar, EXPECTED_DIVERGENCE, key, int(v), want,
  667|                      "slot follows FM-060 on its own liquidity_sweep history",
  668|                      attribute(ctx.concepts, cid, "FM-060 rule on the liquidity_sweep slot"))]
  669|     return [_row(cid, bar, UNEXPLAINED, key, int(v), want, "slot is not FM-060 of its own liquidity_sweep history")]

### semantics.integration.checks:_fm060_on_slot  (src/semantics/integration/checks.py:644-653)
  644| def _fm060_on_slot(ctx, i: int, window: int) -> Optional[bool]:
  645|     """The superseded v1 rule FM-060, evaluated on the run's own liquidity_sweep slot over W bars.
  646|     Used only to attribute a disagreement, never as the contract side. None if a row is missing."""
  647|     seen = set()
  648|     for t in range(max(0, i - window + 1), i + 1):
  649|         row = ctx.features.get(ctx.history["timestamp"][t])
  650|         if row is None:
  651|             return None
  652|         seen.add(int(row["liquidity_sweep"]))
  653|     return 1 in seen and -1 in seen
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:_e01_sides  src/semantics/integration/checks.py:556  `def _e01_sides(cs: _Contract, i: int) -> dict:`  - Contract MKT-E01 events on bar i, by side: side -> indices of the levels swept.
- semantics.integration.checks:_row  src/semantics/integration/checks.py:552  `def _row(cid: str, bar, verdict: str, key: str, value, contract, note: str = "", ref=None) -> Row:`
- semantics.integration.checks:_slot_rule  src/semantics/integration/checks.py:577  `def _slot_rule(cs: _Contract, i: int, side: str) -> bool:`  - Whether the slot's own rule (pierce, close not beyond, latest level) holds on `side` — used
- semantics.integration.checks:_why_slot_fired  src/semantics/integration/checks.py:561  `def _why_slot_fired(cs: _Contract, i: int, side: str) -> tuple[str, Optional[str]]:`  - Mechanism when the slot fires on `side` and the contract has no MKT-E01 there.
- semantics.integration.checks:_why_contract_fired  src/semantics/integration/checks.py:587  `def _why_contract_fired(cs: _Contract, i: int, side: str, swept: list, encoded: Optional[str],`  - Mechanism when the contract has a MKT-E01 event on `side` and the slot does not encode it.
- semantics.integration.checks:_verdict  src/semantics/integration/checks.py:601  `def _verdict(ctx, cid: str, ref: Optional[str]):`
- semantics.integration.checks:attribute  src/semantics/integration/checks.py:83  `def attribute(concepts: dict, concept_id: str, surface_prefix: str) -> str:`  - The recorded divergence a disagreement is attributed to. Raises if it is not recorded.
TRIVIAL (omitted, <= 4 lines): Row.to_dict, CheckContext.__post_init__, CheckContext.ohlc, to_bar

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


============================== PACKET B-0420 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0420 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
  [semantics.trading.thesis] (authority: src/semantics/trading/thesis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-01 thesis. Born on the MKT-E04 bar, or not at all.
  - A sweep with no directional displacement is an episode, not a failed thesis (D2-1). FAILED / SPENT / EXPIRED record the thesis lifecycle. They do not close a position.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cfg -> active_config_value -> check_thesis_lifecycle [i] -> _clock_ids -> mark_expired -> clock_rollovers -> _terminal -> _resets_on
- Called from: scripts.governance.semantic_os_integration:main, scripts.governance.semantic_os_trade_window:main, semantics.integration.checks:_contract_series, semantics.integration.checks:_contract_thesis, semantics.integration.checks:_param

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:active_config_value  (src/semantics/registry.py:160-172)
  160| def active_config_value(ref: str) -> Any:
  161|     """Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
  162| 
  163|     Read from the JSON file itself (no CRTConfig coercion). An unresolved reference returns
  164|     a sentinel the domain check rejects, so a REP cannot bind to a key that does not exist.
  165|     """
  166|     version = (ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
  167|     node: Any = json.loads((ROOT / "configs" / "production" / f"{version}.json").read_text(encoding="utf-8"))
  168|     for part in ref.split("."):
  169|         if not isinstance(node, dict) or part not in node:
  170|             return _MISSING
  171|         node = node[part]
  172|     return node

### semantics.integration.checks:check_thesis_lifecycle  (src/semantics/integration/checks.py:254-323)
  254| def check_thesis_lifecycle(ctx: CheckContext, setups: Iterable[Setup]) -> list[Row]:
  255|     """Per setup, walk the bars after the displacement until the engine or the contract ends it.
  256| 
  257|     Contract side: mark_failed / mark_spent per bar, mark_expired with the stage rule (R1-B: a
  258|     rollover expires the thesis only before the episode reaches MKT-P01.EXTENDED). The stage is the
  259|     MKT-P01 projection of the engine state (MKT-P01 rule), so extended_at = first EXPANSION bar.
  260|     """
  261|     from semantics.trading.thesis import ACTIVE, EXPIRED, FAILED, SPENT, mark_expired, mark_failed, mark_spent
  262| 
  263|     retrace_div = attribute(ctx.concepts, "TRS-03", "ResetLogic.should_reset retrace")
  264|     trade_div = attribute(ctx.concepts, "TRS-03", "ResetLogic.should_reset (crt_engine_v2.py:2876)")
  265|     flip_div = {FAILED: attribute(ctx.concepts, "TRS-03", "ResetLogic.should_reset HTF protection"),
  266|                 SPENT: attribute(ctx.concepts, "MKT-E11", "ResetLogic.should_reset HTF protection")}
  267|     rows = []
  268|     last_bar = max(ctx.by_index) if ctx.by_index else 0
  269|     clock_ids = _clock_ids(ctx, last_bar)
  270|     for setup in setups:
  271|         thesis = setup.thesis
  272|         if thesis is None:
  273|             continue
  274|         extended_at = next((r["bar"] for r in ctx.bars
  275|                             if r["bar"] > setup.disp_bar and r["after"].get("current_state") == "EXPANSION"), None)
  276|         expiry = mark_expired(thesis, clock_ids, extended_at=extended_at)
  277|         expired_at = expiry.terminal_at if expiry.status == EXPIRED else None
  278|         survived_flip = False
  279|         prev_clock = clock_ids[setup.disp_bar] if setup.disp_bar < len(clock_ids) else None
  280|         for rec in ctx.bars:
  281|             idx = rec["bar"]
  282|             if idx <= setup.disp_bar:
  283|                 continue
  284|             resets = _resets_on(rec)
  285|             engine_retrace = any(_RETRACE_RE.match(r) for r in resets)
  286|             engine_ext = any(r.startswith(_EXTENSION_PREFIX) for r in resets)
  287|             engine_clock = any(r.startswith("HTF changed:") for r in resets)
  288|             trade_open = ((rec["before"].get("trade") or {}).get("status") in ("OPEN", "TP1"))
  289|             bar = to_bar(rec["candle"], idx)
  290|             if rec["htf_candle_id"] != prev_clock and idx != expired_at:
  291|                 survived_flip = True        # a rollover the thesis outlives (R1-B)
  292|             prev_clock = rec["htf_candle_id"]
  293|             if idx == expired_at:
  294|                 contract = EXPIRED
  295|             else:
  296|                 contract = mark_failed(thesis, bar).status
  297|                 if contract == ACTIVE:
  298|                     contract = mark_spent(thesis, bar).status
  299|             engine = ("FAILED" if engine_retrace else "SPENT" if engine_ext
  300|                       else "EXPIRED" if engine_clock else ("ACTIVE" if rec["after"].get("current_state") in _LIVE
  301|                                                            or trade_open else "ENDED"))
  302|             if contract == ACTIVE and engine in ("ACTIVE", "ENDED"):
  303|                 if engine == "ENDED":
  304|                     break
  305|                 continue
  306|             if contract == engine:
  307|                 rows.append(Row("C4", _concept_for(contract), idx, AGREE, engine, contract))
  308|             elif trade_open:
  309|                 rows.append(Row("C4", _concept_for(contract), idx, EXPECTED_DIVERGENCE, engine, contract,
  310|                                 "resets are suppressed while a trade is open", trade_div))
  311|             elif survived_flip and contract in (FAILED, SPENT) and engine == "ACTIVE":
  312|                 rows.append(Row("C4", _concept_for(contract), idx, EXPECTED_DIVERGENCE, engine, contract,
  313|                                 "after a survived rollover the engine no longer evaluates retrace/extension",
  314|                                 flip_div[contract]))
  315|             elif FAILED in (contract, engine) and SPENT not in (contract, engine) and EXPIRED not in (contract, engine):
  316|                 rows.append(Row("C4", "TRS-03", idx, EXPECTED_DIVERGENCE, engine, contract,
  317|                                 "engine retrace uses the displacement body and >=; contract the sweep->close "
  318|                                 "move and strict GP-02", retrace_div))
  319|             else:
  320|                 rows.append(Row("C4", _concept_for(contract if contract != ACTIVE else engine), idx,
  321|                                 UNEXPLAINED, engine, contract, "thesis lifecycle disagrees"))
  322|             break
  323|     return rows

### semantics.integration.checks:_clock_ids  (src/semantics/integration/checks.py:241-251)
  241| def _clock_ids(ctx: CheckContext, upto: int) -> list:
  242|     """Clock id per bar index 0..upto (carried forward over unobserved indices), so a position in
  243|     the list IS the engine bar index that mark_expired / clock_rollovers report."""
  244|     ids, last = [], None
  245|     for i in range(upto + 1):
  246|         rec = ctx.by_index.get(i)
  247|         if rec is not None:
  248|             last = rec["htf_candle_id"]
  249|         ids.append(last)
  250|     first = next((x for x in ids if x is not None), None)
  251|     return [first if x is None else x for x in ids]

### semantics.trading.thesis:mark_expired  (src/semantics/trading/thesis.py:111-123)
  111| def mark_expired(thesis: Thesis, clock_ids: Sequence[str], *, extended_at: Optional[int] = None) -> Thesis:
  112|     """EXPIRED on the first MKT-E12 at or after the thesis is born, while its episode is still at
  113|     MKT-P01.DISPLACED. `extended_at` is the bar the episode reached MKT-P01.EXTENDED (None = it has
  114|     not): from that bar on a rollover is context, not termination (R1-B)."""
  115|     if thesis.status != ACTIVE:
  116|         return thesis
  117|     for event in clock_rollovers(clock_ids, clock=thesis.clock):
  118|         if event is None or event.bar < thesis.born_at:
  119|             continue
  120|         if extended_at is not None and event.bar >= extended_at:
  121|             continue
  122|         return _terminal(thesis, EXPIRED, event.bar)
  123|     return thesis

### semantics.market.events:clock_rollovers  (src/semantics/market/events.py:225-238)
  225| def clock_rollovers(clock_ids: Sequence[str], *, clock: str) -> tuple[Optional[MarketEvent], ...]:
  226|     """MKT-E12. One event on each bar whose clock period differs from the previous bar's."""
  227|     if clock not in _CLOCKS:
  228|         raise ValueError(f"MKT-E12 clock {clock!r} is not in {_CLOCKS}")
  229|     pid = parameterization_id(CLOCK_ROLLOVER, {"clock": clock}, ("clock",))
  230|     out: list[Optional[MarketEvent]] = []
  231|     prev = None
  232|     for i, cid in enumerate(clock_ids):
  233|         ev = None
  234|         if prev is not None and cid != prev:
  235|             ev = MarketEvent(CLOCK_ROLLOVER, i, i, pid, reference=cid)
  236|         out.append(ev)
  237|         prev = cid
  238|     return tuple(out)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:attribute  src/semantics/integration/checks.py:83  `def attribute(concepts: dict, concept_id: str, surface_prefix: str) -> str:`  - The recorded divergence a disagreement is attributed to. Raises if it is not recorded.
- semantics.integration.checks:to_bar  src/semantics/integration/checks.py:76  `def to_bar(candle: Optional[dict], index: Optional[int] = None) -> Optional[OhlcBar]:`
- semantics.trading.thesis:mark_failed  src/semantics/trading/thesis.py:87  `def mark_failed(thesis: Thesis, bar: Bar) -> Thesis:`  - FAILED on MKT-E10. Sets the thesis status only; it does not close a position (D2-2).
- semantics.trading.thesis:mark_spent  src/semantics/trading/thesis.py:97  `def mark_spent(thesis: Thesis, bar: Bar) -> Thesis:`  - SPENT on MKT-E11 (GP-03). A spent move is not an invalidation.
- semantics.integration.checks:_concept_for  src/semantics/integration/checks.py:326  `def _concept_for(status: str) -> str:`
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): _cfg, _terminal, _resets_on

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


============================== PACKET B-0421 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0421 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.geometry] (authority: src/semantics/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry primitives GP-01..GP-06 (concept_contracts.yaml). Pure bar-vs-price predicates.
  - Equality table (frozen in the contracts, enforced by tests/semantics/test_geometry.py):
  - GP-01 PIERCE high > L (UPPER) low < L (LOWER) GP-02 BEYOND close > L close < L strict GP-03 REACH close >= L close <= L inclusive GP-04 PIERCE_AND_REJECT PIERCE and close < L PIERCE and close > L strict (SP-001) GP-05 OVERLAP bar range intersects [zone_low, zone_high], edges inclusive GP-06 DIRECTIONAL_IMPULSE F-074 contract (SP-002)
  - A close exactly AT L is neither BEYOND nor PIERCE_AND_REJECT — it is "at the level". GP-07 IN_BAND is PROPOSED (SP-003 deferred on OQ7) and deliberately not implemented.
  - GP-04 / GP-05 / GP-06 delegate to the existing authorities whose meaning matches: structure.predicates (SP-001, SP-002) and features.smc._geometry.is_mitigated.
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.levels] (authority: src/semantics/market/levels.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-L01 liquidity_level and MKT-L02 derived_level.
  - A LEVEL is a price the market defined. It never carries a role (objective / stop): roles are Trading-layer bindings onto a level (I-10).
  [semantics.trading.roles] (authority: src/semantics/trading/roles.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-02 objective and TRS-03 invalidation.
  - A role names a market level. It never calls Level.with_status and never writes a level's status (I-10). Whether an invalidation closes an open position is slice 3.
  [semantics.trading.thesis] (authority: src/semantics/trading/thesis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-01 thesis. Born on the MKT-E04 bar, or not at all.
  - A sweep with no directional displacement is an episode, not a failed thesis (D2-1). FAILED / SPENT / EXPIRED record the thesis lifecycle. They do not close a position.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): check_displacements -> _bias -> directional_impulse -> _contract_thesis -> form_thesis -> make_invalidation -> retracement -> _derived
- Called from: semantics.integration.checks:run_checks, semantics.market.levels:candle_extreme, semantics.market.levels:equilibrium, semantics.market.levels:extension
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:check_displacements  (src/semantics/integration/checks.py:201-230)
  201| def check_displacements(ctx: CheckContext) -> tuple[list[Row], list[Setup]]:
  202|     rows, setups = [], []
  203|     for rec in ctx.bars:
  204|         before, after = rec["before"], rec["after"]
  205|         if before.get("current_state") != "SWEEP" or after.get("current_state") != "DISPLACEMENT":
  206|             continue
  207|         idx = rec["bar"]
  208|         se = before.get("sweep_event") or {}
  209|         bias = _bias(se.get("direction"))
  210|         bar = to_bar(rec["candle"], idx)
  211|         if bias is None or se.get("price") is None:
  212|             rows.append(Row("C3", "MKT-E04", idx, NOT_CHECKABLE, None, None, "no sweep direction/price"))
  213|             continue
  214|         wick = float(se["price"])
  215|         ok = gp.directional_impulse(bar, wick, bias)
  216|         rows.append(Row("C3", "MKT-E04", idx, AGREE if ok else UNEXPLAINED, "DISPLACEMENT", ok,
  217|                         "" if ok else "engine DISPLACEMENT fails GP-06 against the sweep extreme"))
  218|         thesis, why = _contract_thesis(ctx, rec)
  219|         if why:
  220|             rows.append(Row("C3", "TRS-01", idx, NOT_CHECKABLE, "DISPLACEMENT", None, why))
  221|         elif thesis is None:
  222|             rows.append(Row("C3", "TRS-01", idx, UNEXPLAINED, "DISPLACEMENT", None,
  223|                             "form_thesis returns no thesis: it tests GP-06 against the swept LEVEL price, "
  224|                             "MKT-E04 says the sweep EXTREME (wick)"))
  225|         else:
  226|             same = thesis.direction is bias
  227|             rows.append(Row("C3", "TRS-01", idx, AGREE if same else UNEXPLAINED, se.get("direction"),
  228|                             thesis.direction.value, "" if same else "thesis direction differs"))
  229|         setups.append(Setup(idx, se.get("candle_index"), se.get("direction"), thesis, why))
  230|     return rows, setups

### semantics.integration.checks:_contract_thesis  (src/semantics/integration/checks.py:181-198)
  181| def _contract_thesis(ctx: CheckContext, rec: dict):
  182|     from semantics.trading.thesis import form_thesis
  183| 
  184|     before = rec["before"]
  185|     se = before.get("sweep_event") or {}
  186|     sweep_idx = se.get("candle_index")
  187|     sweep_bar = to_bar(before.get("sweep_candle"), sweep_idx) or ctx.ohlc(sweep_idx)
  188|     sweep_rec = ctx.by_index.get(sweep_idx)
  189|     rng = (sweep_rec or {}).get("after", {}).get("active_range") or before.get("active_range")
  190|     edges = _range_edges(rng, (sweep_idx or 0) - 1)
  191|     if sweep_bar is None or edges is None:
  192|         return None, "sweep bar or its range not observed"
  193|     side = "UPPER" if str(se.get("direction")).upper() == "SHORT" else "LOWER"
  194|     level = next(lvl for lvl in edges if lvl.side.value == side)
  195|     thesis = form_thesis(sweep_bar, level, to_bar(rec["candle"], rec["bar"]),
  196|                          retrace_fraction=float(_cfg("crt_engine.retrace_reset_pct")),
  197|                          extension_fib=float(_cfg("crt_engine.extension_reset_fib")), clock=CLOCK)
  198|     return thesis, ""

### semantics.trading.thesis:form_thesis  (src/semantics/trading/thesis.py:48-80)
   48| def form_thesis(
   49|     sweep_bar: Bar,
   50|     level: Level,
   51|     displacement_bar: Bar,
   52|     *,
   53|     retrace_fraction: float,
   54|     extension_fib: float,
   55|     clock: str,
   56| ) -> Optional[Thesis]:
   57|     """None unless events.sweep fires and GP-06 confirms it on the displacement bar.
   58| 
   59|     The displacement move, shared by the invalidation retracement and the spent
   60|     extension, runs from MKT-E01 sweep_extreme (the sweep bar's wick, R1-A) to the
   61|     displacement close (MKT-E04: away from the sweep).
   62|     """
   63|     event = sweep(sweep_bar, level)
   64|     if event is None or event.implied_bias is None or event.extreme is None:
   65|         return None
   66|     if displacement_bar.index < event.bar:
   67|         return None
   68|     if not gp.directional_impulse(displacement_bar, event.extreme, event.implied_bias):
   69|         return None
   70|     founding = str(event.reference)
   71|     born = displacement_bar.index
   72|     invalidation = make_invalidation(
   73|         event.extreme, displacement_bar.close, retrace_fraction, formed_at=born,
   74|     )
   75|     pid = parameterization_id(THESIS, {"founding": founding}, ("founding",))
   76|     return Thesis(
   77|         THESIS, pid, born, event.implied_bias, founding, event.bar, born, invalidation,
   78|         ACTIVE, None, float(retrace_fraction), float(extension_fib),
   79|         float(event.extreme), float(displacement_bar.close), clock,
   80|     )

### semantics.trading.roles:make_invalidation  (src/semantics/trading/roles.py:51-58)
   51| def make_invalidation(move_start: float, move_end: float, fraction: float, *, formed_at: int) -> Invalidation:
   52|     """MKT-L02 retracement of the displacement move. Knowable on the MKT-E04 bar."""
   53|     level = retracement(
   54|         move_start, move_end, float(fraction),
   55|         anchor="displacement", formed_at=formed_at, available_at=formed_at,
   56|     )
   57|     pid = parameterization_id(INVALIDATION, {"retrace_fraction": float(fraction)}, ("retrace_fraction",))
   58|     return Invalidation(INVALIDATION, pid, formed_at, float(fraction), level)

### semantics.market.levels:retracement  (src/semantics/market/levels.py:157-163)
  157| def retracement(move_start: float, move_end: float, fraction: float, *, anchor: str,
  158|                 formed_at: int, available_at: int, timeframe: str = "M15") -> Level:
  159|     """Price that retraces `fraction` of the move start→end, measured back from `move_end`."""
  160|     price = move_end - fraction * (move_end - move_start)
  161|     side = Side.LOWER if move_end >= move_start else Side.UPPER
  162|     return _derived(price, side, anchor, "retracement", {"fraction": float(fraction)},
  163|                     formed_at, available_at, timeframe)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:to_bar  src/semantics/integration/checks.py:76  `def to_bar(candle: Optional[dict], index: Optional[int] = None) -> Optional[OhlcBar]:`
- structure.predicates:directional_impulse  src/structure/predicates.py:95  `def directional_impulse(`  - The F-074 directional displacement contract (user-authorized 2026-08-13).
- semantics.integration.checks:_range_edges  src/semantics/integration/checks.py:102  `def _range_edges(active_range: Optional[dict], available_at: int):`
- semantics.integration.checks:_cfg  src/semantics/integration/checks.py:91  `def _cfg(ref: str) -> Any:`
- semantics.market.events:sweep  src/semantics/market/events.py:61  `def sweep(bar: Bar, level: Level) -> Optional[MarketEvent]:`  - MKT-E01. `swept_side` = the level's side; implied bias is the opposite direction.
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): _bias, directional_impulse, _derived

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.ohlc[2]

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


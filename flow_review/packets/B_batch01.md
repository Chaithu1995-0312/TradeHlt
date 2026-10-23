
============================== PACKET B-0162 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0162 (tier B) - root research.costs:CostModel.net_rr
- Intended behaviour (spec):
  [research.costs] (authority: src/research/costs.py module docstring; F-025, F-035, F-082)
  - Flat conservative round-trip haircut for the falsification phase: entry 0.05% + exit 0.05% + slippage reserve 0.02% = 0.12% = 12 bps, applied symmetrically to every trade.
  - A model that slightly OVER-penalizes is preferred to one that under-estimates (it must not manufacture false edges).
  - forward_walk stays pure GROSS geometry; cost is converted to R units (cost_price / risk_distance) and subtracted so every gate qualifies on NET RR.
  - Measured per-instrument component costs (SEM-015 ComponentCostModel) are an additive, default-off alternative; the flat model must stay byte-identical when that is not selected (F-082).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CostModel.net_rr -> CostModel.cost_r -> ComponentCostModel.__post_init__ [i] -> ComponentCostModel.net_rr [i] -> ComponentCostModel.cost_r -> ComponentCostModel.cost_price -> ComponentCostModel._require_usable -> ComponentCostModel.provenance [i]
- Called from: research.costs:ComponentCostModel.effective_bps, research.oracle.exit_analysis:min_achievable_cost, research.probes.costs_path:net_r, scripts.analysis.all_states_economic_probe:main, scripts.analysis.all_states_persistence_probe:main
KNOWN (already recorded - do NOT re-report these):
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again

CODE (only these functions are under review; STUBS are context only)
### research.costs:CostModel.cost_r  (src/research/costs.py:29-39)
   29|     def cost_r(self, entry: float, risk_distance: float) -> float:
   30|         """Round-trip cost expressed in R units (= cost_price / risk_distance).
   31| 
   32|         risk_distance is the 1R price distance (sl_atr_mult * atr). A trade risking a
   33|         small distance relative to price pays proportionally more cost in R terms —
   34|         which correctly penalizes tight-stop / high-churn hypotheses.
   35|         """
   36|         if risk_distance <= 0:
   37|             raise ValueError(f"CostModel.cost_r: non-positive risk_distance ({risk_distance})")
   38|         cost_price = (self.round_trip_bps / 10_000.0) * entry
   39|         return cost_price / risk_distance

### research.costs:ComponentCostModel.__post_init__  (src/research/costs.py:129-148)
  129|     def __post_init__(self) -> None:
  130|         if self.status not in (MEASURED, INSUFFICIENT_DATA, UNKNOWN):
  131|             raise ValueError(
  132|                 f"ComponentCostModel.status must be one of "
  133|                 f"{(MEASURED, INSUFFICIENT_DATA, UNKNOWN)}, got {self.status!r}"
  134|             )
  135|         if self.entry_slippage_basis not in (ENTRY_SLIP_MEASURED, ENTRY_SLIP_PROXY_FROM_STOP):
  136|             raise ValueError(
  137|                 f"ComponentCostModel.entry_slippage_basis must be one of "
  138|                 f"{(ENTRY_SLIP_MEASURED, ENTRY_SLIP_PROXY_FROM_STOP)}, "
  139|                 f"got {self.entry_slippage_basis!r}"
  140|             )
  141|         if not self.source:
  142|             raise ValueError("ComponentCostModel.source is required (provenance is not optional)")
  143|         for name in ("half_spread", "commission", "entry_slippage", "stop_slippage"):
  144|             if float(getattr(self, name)) < 0.0:
  145|                 raise ValueError(
  146|                     f"ComponentCostModel.{name} must be >= 0 (got {getattr(self, name)}); "
  147|                     "costs are magnitudes, the caller applies direction"
  148|                 )

### research.costs:ComponentCostModel.net_rr  (src/research/costs.py:288-302)
  288|     def net_rr(
  289|         self,
  290|         gross_rr: float,
  291|         entry: float,
  292|         risk_distance: float,
  293|         *,
  294|         exit_kind: str = "SL_HIT",
  295|         direction: str = "long",
  296|         nights_held: int = 0,
  297|     ) -> float:
  298|         """Net an outcome's gross R by the round-trip cost."""
  299|         return gross_rr - self.cost_r(
  300|             entry, risk_distance,
  301|             exit_kind=exit_kind, direction=direction, nights_held=nights_held,
  302|         )

### research.costs:ComponentCostModel.cost_r  (src/research/costs.py:264-286)
  264|     def cost_r(
  265|         self,
  266|         entry: float,
  267|         risk_distance: float,
  268|         *,
  269|         exit_kind: str = "SL_HIT",
  270|         direction: str = "long",
  271|         nights_held: int = 0,
  272|     ) -> float:
  273|         """Round-trip cost in R units (= cost_price / risk_distance).
  274| 
  275|         Mirrors `CostModel.cost_r`'s ratio semantics, so a tight-stop / high-churn
  276|         hypothesis is still penalised proportionally. `entry` is accepted for
  277|         signature symmetry with `CostModel.cost_r` and is unused: component costs
  278|         are absolute price units and do not need the price level to scale.
  279|         """
  280|         if risk_distance <= 0:
  281|             raise ValueError(
  282|                 f"ComponentCostModel.cost_r: non-positive risk_distance ({risk_distance})"
  283|             )
  284|         return self.cost_price(
  285|             exit_kind=exit_kind, direction=direction, nights_held=nights_held
  286|         ) / risk_distance

### research.costs:ComponentCostModel.cost_price  (src/research/costs.py:227-262)
  227|     def cost_price(
  228|         self,
  229|         *,
  230|         exit_kind: str = "SL_HIT",
  231|         direction: str = "long",
  232|         nights_held: int = 0,
  233|     ) -> float:
  234|         """Round-trip cost in PRICE units per unit traded.
  235| 
  236|         entry leg : half_spread + commission + entry_slippage   (market order)
  237|         exit leg  : half_spread + commission + stop_slippage if a stop exit,
  238|                     else half_spread + commission               (limit order)
  239|         carry     : |swap| * nights_held, charged only when swap is a debit
  240|         """
  241|         self._require_usable()
  242|         entry_leg = self.half_spread + self.commission + self.entry_slippage
  243|         exit_leg = self.half_spread + self.commission
  244|         if exit_kind in _STOP_EXITS:
  245|             exit_leg += self.stop_slippage
  246|         total = entry_leg + exit_leg
  247|         if nights_held > 0:
  248|             swap = self.swap_long_per_night if direction == "long" else self.swap_short_per_night
  249|             if swap is None:
  250|                 raise UnmeasuredCostError(
  251|                     f"ComponentCostModel({self.instrument}): nights_held={nights_held} but the "
  252|                     f"{direction} overnight swap is UNMEASURED. Refusing to treat carry as free. "
  253|                     f"Source: {self.source}"
  254|                 )
  255|             # A positive swap is a CREDIT. Only a debit adds to cost; a credit is
  256|             # deliberately NOT netted off here. Letting overnight financing subsidise
  257|             # a losing entry conflates two different payoffs — the carry-HARVEST
  258|             # payoff was falsified separately as F-034 and must not leak in as a
  259|             # discount on a directional trade's cost.
  260|             if swap < 0:
  261|                 total += abs(swap) * nights_held
  262|         return total

### research.costs:ComponentCostModel._require_usable  (src/research/costs.py:220-225)
  220|     def _require_usable(self) -> None:
  221|         if self.status not in _USABLE_STATUS:
  222|             raise UnmeasuredCostError(
  223|                 f"ComponentCostModel({self.instrument}) has status={self.status!r}; "
  224|                 f"only {MEASURED} may be used to charge cost. Source: {self.source}"
  225|             )

### research.costs:ComponentCostModel.provenance  (src/research/costs.py:326-343)
  326|     def provenance(self) -> dict:
  327|         """Self-describing block for `research.provenance.truth_standard_block`."""
  328|         return {
  329|             "cost_model_id": "component_measured.v1",
  330|             "ontology_id": "SEM-015",
  331|             "instrument": self.instrument,
  332|             "status": self.status,
  333|             "source": self.source,
  334|             "entry_slippage_basis": self.entry_slippage_basis,
  335|             "components": {
  336|                 "half_spread": self.half_spread,
  337|                 "commission": self.commission,
  338|                 "entry_slippage": self.entry_slippage,
  339|                 "stop_slippage": self.stop_slippage,
  340|                 "swap_long_per_night": self.swap_long_per_night,
  341|                 "swap_short_per_night": self.swap_short_per_night,
  342|             },
  343|         }
TRIVIAL (omitted, <= 4 lines): CostModel.net_rr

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


============================== PACKET B-0250 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0250 (tier B) - root research.measurement.forward_walk:AdverseFill.__post_init__
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AdverseFill.__post_init__ -> forward_walk_oco [i]
- Called from: research.runner:HypothesisRunner.run_instrument, scripts.research.build_trace_corpus:_fw_worker
KNOWN (already recorded - do NOT re-report these):
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### research.measurement.forward_walk:AdverseFill.__post_init__  (src/research/measurement/forward_walk.py:47-52)
   47|     def __post_init__(self) -> None:
   48|         if self.stop_slippage < 0:
   49|             raise ValueError(
   50|                 f"AdverseFill.stop_slippage must be >= 0 (got {self.stop_slippage}); "
   51|                 "it is a magnitude, direction is applied per-side"
   52|             )

### research.measurement.forward_walk:forward_walk_oco  (src/research/measurement/forward_walk.py:241-359)
  241| def forward_walk_oco(
  242|     signal: Signal,
  243|     future: Sequence,            # bars strictly after entry_index; each has .high/.low/.close/.index
  244|     *,
  245|     max_forward: int = 40,
  246|     entry_ttl: int = 12,
  247|     trail_mult: float = 0.5,
  248|     exit_model: str = "intrabar_fixed",
  249| ) -> Outcome | None:
  250|     """Both-sided stop-entry straddle (OCO) walk — Program 9's non-directional consumer.
  251| 
  252|     ADDITIVE by design: the legacy `forward_walk` above is byte-untouched; every filled
  253|     straddle DELEGATES its post-fill bars to that unchanged function, so exit truth is
  254|     the same audited kernel. Contract: `signal.direction == "oco"` with the box edges in
  255|     `signal.meta["box_high"]` / `signal.meta["box_low"]`. `signal.entry` is telemetry
  256|     only (e.g. box midpoint) — the real entry is the touched edge.
  257| 
  258|     Frozen pre-registration decisions (docs/research/preregistration-program-9.md):
  259|       D1 — if BOTH edges are touched within one pending bar, the straddle is CANCELLED
  260|            (returns None): the intrabar touch order is unknowable, inventing one is
  261|            lookahead.
  262|       D2 — on the fill bar, SL is checked by full-range wick touch but TP is NEVER
  263|            credited (fill-touch vs TP-touch order unknowable; conservative, matches the
  264|            kernel's SL-before-TP convention). `time_to_tp` is likewise never set from
  265|            the fill bar.
  266|       D3 — a straddle not filled within `entry_ttl` bars returns None (cancelled;
  267|            excluded from n, same as no signal).
  268| 
  269|     Returned Outcome carries the RESOLVED signal (direction long/short, entry at the
  270|     edge, entry_index = fill bar, meta["bars_to_fill"] = 1-based fill bar) with the
  271|     fill bar merged in: duration/time_to_tp/time_to_failure offset by 1, MFE/MAE the
  272|     max/min over fill bar + delegated walk. Same no-lookahead contract as forward_walk.
  273|     """
  274|     if signal.direction != "oco":
  275|         raise ValueError(f"forward_walk_oco: bad direction '{signal.direction}' (expected 'oco')")
  276|     if exit_model not in ("intrabar_fixed", "trailing", "close_only"):
  277|         raise ValueError(f"forward_walk_oco: bad exit_model '{exit_model}'")
  278|     if entry_ttl <= 0:
  279|         raise ValueError(f"forward_walk_oco: non-positive entry_ttl ({entry_ttl})")
  280|     try:
  281|         box_high = float(signal.meta["box_high"])
  282|         box_low = float(signal.meta["box_low"])
  283|     except KeyError as e:
  284|         raise ValueError(f"forward_walk_oco: signal.meta missing {e} (box edges required)")
  285|     if not box_high > box_low:
  286|         raise ValueError(f"forward_walk_oco: degenerate box (high {box_high} <= low {box_low})")
  287|     risk_distance = signal.sl_atr_mult * signal.atr
  288|     reward_distance = signal.tp_atr_mult * signal.atr
  289|     if risk_distance <= 0:
  290|         raise ValueError(f"forward_walk_oco: non-positive risk_distance ({risk_distance})")
  291| 
  292|     bars = list(future)
  293| 
  294|     # ── Phase A: pending straddle (bars 1..entry_ttl) ────────────────────────────
  295|     fill_j: int | None = None
  296|     direction = ""
  297|     for j, bar in enumerate(bars[:entry_ttl]):
  298|         if not hasattr(bar, "index") or bar.index <= signal.entry_index:
  299|             raise ValueError(
  300|                 f"forward_walk_oco lookahead: bar index {getattr(bar, 'index', None)} "
  301|                 f"<= entry_index {signal.entry_index}")
  302|         high, low = float(bar.high), float(bar.low)
  303|         touched_high = high >= box_high
  304|         touched_low = low <= box_low
  305|         if touched_high and touched_low:
  306|             return None                        # D1 — reject-bar: order unknowable
  307|         if touched_high:
  308|             fill_j, direction = j, "long"
  309|             break
  310|         if touched_low:
  311|             fill_j, direction = j, "short"
  312|             break
  313|     if fill_j is None:
  314|         return None                            # D3 — TTL expiry, never filled
  315| 
  316|     # ── Phase B: filled at the touched edge ──────────────────────────────────────
  317|     fill_bar = bars[fill_j]
  318|     entry = box_high if direction == "long" else box_low
  319|     resolved = dataclasses.replace(
  320|         signal, direction=direction, entry=entry, entry_index=int(fill_bar.index),
  321|         meta={**signal.meta, "bars_to_fill": fill_j + 1, "oco_resolved": True},
  322|     )
  323| 
  324|     high, low = float(fill_bar.high), float(fill_bar.low)
  325|     if direction == "long":
  326|         fill_mfe = max(0.0, high - entry)
  327|         fill_mae = min(0.0, low - entry)
  328|         fill_sl_hit = low <= entry - risk_distance
  329|         sl_rr = -1.0
  330|     else:
  331|         fill_mfe = max(0.0, entry - low)
  332|         fill_mae = min(0.0, entry - high)
  333|         fill_sl_hit = high >= entry + risk_distance
  334|         sl_rr = -1.0
  335|     if fill_sl_hit:                            # D2 — SL honoured on the fill bar, TP never
  336|         return Outcome(
  337|             signal=resolved, outcome="SL_HIT", rr_achieved=round(sl_rr, 4),
  338|             mfe=round(fill_mfe, 6), mae=round(fill_mae, 6), duration_candles=1,
  339|             time_to_tp=None, time_to_failure=1, reached_1r=fill_mfe >= risk_distance,
  340|         )
  341| 
  342|     # Delegate the post-fill bars to the UNCHANGED audited kernel, then merge the
  343|     # fill bar back in (duration/time offsets +1; MFE/MAE = max/min across both).
  344|     tail = bars[fill_j + 1:]
  345|     oc = forward_walk(resolved, tail, max_forward=max_forward,
  346|                       trail_mult=trail_mult, exit_model=exit_model)
  347|     mfe = max(fill_mfe, oc.mfe)
  348|     mae = min(fill_mae, oc.mae)
  349|     return Outcome(
  350|         signal=resolved,
  351|         outcome=oc.outcome,
  352|         rr_achieved=oc.rr_achieved,
  353|         mfe=round(mfe, 6),
  354|         mae=round(mae, 6),
  355|         duration_candles=oc.duration_candles + 1,
  356|         time_to_tp=None if oc.time_to_tp is None else oc.time_to_tp + 1,
  357|         time_to_failure=None if oc.time_to_failure is None else oc.time_to_failure + 1,
  358|         reached_1r=mfe >= risk_distance,
  359|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Outcome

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


============================== PACKET B-0252 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0252 (tier B) - root research.measurement.metrics:EdgeAggregator.aggregate
- Intended behaviour (spec):
  [research.costs] (authority: src/research/costs.py module docstring; F-025, F-035, F-082)
  - Flat conservative round-trip haircut for the falsification phase: entry 0.05% + exit 0.05% + slippage reserve 0.02% = 0.12% = 12 bps, applied symmetrically to every trade.
  - A model that slightly OVER-penalizes is preferred to one that under-estimates (it must not manufacture false edges).
  - forward_walk stays pure GROSS geometry; cost is converted to R units (cost_price / risk_distance) and subtracted so every gate qualifies on NET RR.
  - Measured per-instrument component costs (SEM-015 ComponentCostModel) are an additive, default-off alternative; the flat model must stay byte-identical when that is not selected (F-082).
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EdgeAggregator.aggregate -> _percentile -> EdgeAggregator._max_drawdown_rr -> ComponentCostModel.effective_bps [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again

CODE (only these functions are under review; STUBS are context only)
### research.measurement.metrics:EdgeAggregator.aggregate  (src/research/measurement/metrics.py:45-133)
   45|     def aggregate(
   46|         self,
   47|         hypothesis: str,
   48|         instruments: Sequence[str],
   49|         outcomes: Sequence[Outcome],
   50|         cost_model: CostModel = DEFAULT_COST_MODEL,
   51|     ) -> EdgeReport:
   52|         outs = list(outcomes)
   53|         n = len(outs)
   54| 
   55|         if n == 0:
   56|             # `round_trip_bps` is a field of the flat model only (see the n>0 branch's own
   57|             # comment below). A component model with ZERO outcomes has no trades to average
   58|             # an effective bps over, so unlike the n>0 branch there is no realized value to
   59|             # report -- 0.0 (the EdgeReport field's own class default, contracts.py:115) is
   60|             # the honest value: no trades were charged any cost. Previously this read
   61|             # `cost_model.round_trip_bps` unconditionally, which raised AttributeError for
   62|             # any component-measured cost model producing zero outcomes -- a foreseeable and
   63|             # reproduced failure mode, not a hypothetical one.
   64|             return EdgeReport(
   65|                 hypothesis=hypothesis, instruments=list(instruments), n=0,
   66|                 wins=0, losses=0, win_rate=0.0, profit_factor=0.0, expectancy_rr=0.0,
   67|                 mfe_p50=0.0, mfe_p90=0.0, mae_p50=0.0, mae_p90=0.0,
   68|                 median_time_to_failure=0.0, continuation_prob=0.0, max_drawdown_rr=0.0,
   69|                 round_trip_bps=getattr(cost_model, "round_trip_bps", 0.0),
   70|                 reject_reasons=["no_outcomes"],
   71|             )
   72| 
   73|         # NET every gross R by the round-trip cost — all gates qualify on NET.
   74|         # `exit_kind` is passed only to a cost model that accepts it (SEM-015
   75|         # ComponentCostModel, which charges stop slippage on a stop exit and NOT on a
   76|         # take-profit). The flat `CostModel` has no such parameter and is called with
   77|         # the historical positional signature, so its arithmetic is byte-identical.
   78|         _exit_aware = "exit_kind" in inspect.signature(cost_model.net_rr).parameters
   79|         rrs = [
   80|             cost_model.net_rr(
   81|                 o.rr_achieved, o.signal.entry, o.signal.sl_atr_mult * o.signal.atr,
   82|                 **({"exit_kind": o.outcome, "direction": o.signal.direction} if _exit_aware else {}),
   83|             )
   84|             for o in outs
   85|         ]
   86|         # `round_trip_bps` is a field of the flat model only. A component model prices in
   87|         # absolute price units, so its bps equivalent moves with the price level — report the
   88|         # REALISED mean over this book rather than inventing a constant or a sentinel.
   89|         _rt_bps = getattr(cost_model, "round_trip_bps", None)
   90|         if _rt_bps is None:
   91|             _rt_bps = sum(
   92|                 cost_model.effective_bps(
   93|                     o.signal.entry, exit_kind=o.outcome, direction=o.signal.direction
   94|                 )
   95|                 for o in outs
   96|             ) / n
   97| 
   98|         wins = sum(1 for r in rrs if r > 0)
   99|         losses = sum(1 for r in rrs if r <= 0)
  100|         gross_win = sum(r for r in rrs if r > 0)
  101|         gross_loss = -sum(r for r in rrs if r < 0)   # positive magnitude
  102| 
  103|         win_rate = wins / n
  104|         # Profit factor: gross win / gross loss. No losses with positive wins -> inf-like cap.
  105|         if gross_loss > 0:
  106|             profit_factor = gross_win / gross_loss
  107|         else:
  108|             profit_factor = float("inf") if gross_win > 0 else 0.0
  109|         expectancy_rr = sum(rrs) / n
  110| 
  111|         mfes = [o.mfe for o in outs]
  112|         maes = [o.mae for o in outs]
  113|         failures = [o.time_to_failure for o in outs if o.time_to_failure is not None]
  114|         continuation_prob = sum(1 for o in outs if o.reached_1r) / n
  115| 
  116|         return EdgeReport(
  117|             hypothesis=hypothesis,
  118|             instruments=list(instruments),
  119|             n=n,
  120|             wins=wins,
  121|             losses=losses,
  122|             win_rate=round(win_rate, 4),
  123|             profit_factor=round(profit_factor, 4) if profit_factor != float("inf") else profit_factor,
  124|             expectancy_rr=round(expectancy_rr, 4),
  125|             mfe_p50=round(_percentile(mfes, 50), 6),
  126|             mfe_p90=round(_percentile(mfes, 90), 6),
  127|             mae_p50=round(_percentile(maes, 50), 6),
  128|             mae_p90=round(_percentile(maes, 10), 6),   # p10 = the worst-decile adverse move
  129|             median_time_to_failure=float(median(failures)) if failures else 0.0,
  130|             continuation_prob=round(continuation_prob, 4),
  131|             max_drawdown_rr=round(self._max_drawdown_rr(rrs), 4),
  132|             round_trip_bps=_rt_bps,
  133|         )

### research.measurement.metrics:_percentile  (src/research/measurement/metrics.py:28-39)
   28| def _percentile(values: list[float], p: float) -> float:
   29|     """Nearest-rank percentile (p in [0, 100]). Empty -> 0.0."""
   30|     if not values:
   31|         return 0.0
   32|     s = sorted(values)
   33|     if len(s) == 1:
   34|         return s[0]
   35|     k = (len(s) - 1) * (p / 100.0)
   36|     lo = int(k)
   37|     hi = min(lo + 1, len(s) - 1)
   38|     frac = k - lo
   39|     return s[lo] + (s[hi] - s[lo]) * frac

### research.measurement.metrics:EdgeAggregator._max_drawdown_rr  (src/research/measurement/metrics.py:136-145)
  136|     def _max_drawdown_rr(rrs: list[float]) -> float:
  137|         """Peak-to-trough drawdown of the cumulative-R equity curve (returned positive)."""
  138|         equity = 0.0
  139|         peak = 0.0
  140|         max_dd = 0.0
  141|         for r in rrs:
  142|             equity += r
  143|             peak = max(peak, equity)
  144|             max_dd = max(max_dd, peak - equity)
  145|         return max_dd

### research.costs:ComponentCostModel.effective_bps  (src/research/costs.py:304-323)
  304|     def effective_bps(
  305|         self,
  306|         entry: float,
  307|         *,
  308|         exit_kind: str = "SL_HIT",
  309|         direction: str = "long",
  310|         nights_held: int = 0,
  311|     ) -> float:
  312|         """Round-trip cost of ONE trade expressed in basis points of its entry price.
  313| 
  314|         Only for reporting alongside the flat model — a component cost has no single
  315|         bps value, because it is absolute price units and the bps equivalent moves with
  316|         the price level. Never use this to charge cost; use `cost_r`.
  317|         """
  318|         if entry <= 0:
  319|             raise ValueError(f"ComponentCostModel.effective_bps: non-positive entry ({entry})")
  320|         return (
  321|             self.cost_price(exit_kind=exit_kind, direction=direction, nights_held=nights_held)
  322|             / entry
  323|         ) * 10_000.0
STUBS (callees outside this flow - signature + first docstring line only)
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], median, research.contracts.EdgeReport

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


============================== PACKET B-0257 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0257 (tier B) - root research.measurement.trade_lifecycle_engine:measure
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): measure -> _side_to_direction -> _risk -> _run_scanner -> _bars_to_df -> _norm_terminal -> _exit_mechanism -> _run_oracle
- Called from: research.measurement.trade_lifecycle_engine:joint_state_id

CODE (only these functions are under review; STUBS are context only)
### research.measurement.trade_lifecycle_engine:measure  (src/research/measurement/trade_lifecycle_engine.py:257-326)
  257| def measure(
  258|     *,
  259|     entry: float,
  260|     sl: float,
  261|     tp: float,
  262|     side: str,
  263|     forward_bars: Sequence[Bar | Mapping[str, Any]],
  264|     trail_mult: float = DEFAULT_TRAIL_MULT,
  265|     max_forward: int = 40,
  266|     cost_bps: float = DEFAULT_COST_BPS,
  267|     meta: Mapping[str, Any] | None = None,
  268| ) -> LifecycleMeasurement:
  269|     """Emit MC-JOINT-01 measurement objects for one trade geometry + forward bars.
  270| 
  271|     `forward_bars` must be bars *after* the decision/entry bar (no lookahead),
  272|     matching opportunity_scanner / forward_walk conventions.
  273|     """
  274|     direction = _side_to_direction(side)
  275|     risk = _risk(entry, sl)
  276| 
  277|     scanner = _run_scanner(
  278|         direction=direction,
  279|         entry=float(entry),
  280|         sl=float(sl),
  281|         tp=float(tp),
  282|         forward_bars=forward_bars,
  283|         trail_mult=trail_mult,
  284|     )
  285|     oracle = _run_oracle(
  286|         direction=direction,
  287|         entry=float(entry),
  288|         sl=float(sl),
  289|         tp=float(tp),
  290|         forward_bars=forward_bars,
  291|         max_forward=max_forward,
  292|     )
  293| 
  294|     y_joint = joint_state_id(scanner.terminal, oracle.terminal)
  295|     cost_r = (float(cost_bps) / 10_000.0) * float(entry) / risk
  296|     y_r_net = float(oracle.rr) - cost_r
  297| 
  298|     return LifecycleMeasurement(
  299|         contract_id=CONTRACT_ID,
  300|         Y_scanner=scanner.terminal,
  301|         Y_oracle=oracle.terminal,
  302|         Y_joint=y_joint,
  303|         authority_outcome=AuthorityOutcome(
  304|             source="path",
  305|             path_outcome=oracle.terminal,
  306|             y_R_net=round(y_r_net, 6),
  307|         ),
  308|         rr_scanner=scanner.rr,
  309|         rr_oracle=oracle.rr,
  310|         duration_scanner=scanner.duration,
  311|         duration_oracle=oracle.duration,
  312|         mfe_scanner=scanner.mfe,
  313|         mae_scanner=scanner.mae,
  314|         mfe_oracle=oracle.mfe,
  315|         mae_oracle=oracle.mae,
  316|         exit_mechanism_scanner=scanner.exit_mechanism,
  317|         exit_mechanism_oracle=oracle.exit_mechanism,
  318|         meta={
  319|             "trail_mult": trail_mult,
  320|             "oracle_exit_model": "intrabar_fixed",
  321|             "cost_bps": cost_bps,
  322|             "risk": risk,
  323|             "direction": direction,
  324|             **dict(meta or {}),
  325|         },
  326|     )

### research.measurement.trade_lifecycle_engine:_side_to_direction  (src/research/measurement/trade_lifecycle_engine.py:80-86)
   80| def _side_to_direction(side: str) -> str:
   81|     s = str(side).lower().strip()
   82|     if s in {"long", "buy", "l"}:
   83|         return "long"
   84|     if s in {"short", "sell", "s"}:
   85|         return "short"
   86|     raise ValueError(f"bad side {side!r}")

### research.measurement.trade_lifecycle_engine:_run_scanner  (src/research/measurement/trade_lifecycle_engine.py:163-196)
  163| def _run_scanner(
  164|     *,
  165|     direction: str,
  166|     entry: float,
  167|     sl: float,
  168|     tp: float,
  169|     forward_bars: Sequence[Bar | Mapping[str, Any]],
  170|     trail_mult: float,
  171| ) -> WalkResult:
  172|     # Local import keeps scripts/ off the default research import graph until emit.
  173|     import sys
  174|     from pathlib import Path
  175| 
  176|     root = Path(__file__).resolve().parents[3]
  177|     scripts = root / "scripts" / "research"
  178|     if str(scripts) not in sys.path:
  179|         sys.path.insert(0, str(scripts))
  180|     from opportunity_scanner import _simulate  # type: ignore
  181| 
  182|     risk = _risk(entry, sl)
  183|     df = _bars_to_df(forward_bars)
  184|     raw = _simulate(direction, entry, sl, tp, df, risk, trail_mult=trail_mult)
  185|     outcome = str(raw["outcome"])
  186|     rr = float(raw["rr_achieved"])
  187|     return WalkResult(
  188|         outcome=outcome,
  189|         terminal=_norm_terminal(outcome),
  190|         rr=rr,
  191|         duration=int(raw["duration_candles"]),
  192|         mfe=float(raw["mfe"]),
  193|         mae=float(raw["mae"]),
  194|         exit_mechanism=_exit_mechanism(walk="scanner", outcome=outcome, rr=rr),
  195|         walk="scanner",
  196|     )

### research.measurement.trade_lifecycle_engine:_bars_to_df  (src/research/measurement/trade_lifecycle_engine.py:146-160)
  146| def _bars_to_df(bars: Sequence[Bar | Mapping[str, Any]]):
  147|     import pandas as pd
  148| 
  149|     rows = []
  150|     for b in bars:
  151|         if isinstance(b, Bar):
  152|             rows.append({"high": b.high, "low": b.low, "close": b.close, "open": b.open})
  153|         else:
  154|             rows.append({
  155|                 "high": float(b["high"]),
  156|                 "low": float(b["low"]),
  157|                 "close": float(b["close"]),
  158|                 "open": float(b["open"]) if b.get("open") is not None else None,
  159|             })
  160|     return pd.DataFrame(rows)

### research.measurement.trade_lifecycle_engine:_norm_terminal  (src/research/measurement/trade_lifecycle_engine.py:35-43)
   35| def _norm_terminal(outcome: str) -> str:
   36|     o = str(outcome).upper().strip()
   37|     if o in {"TP_HIT", "TP", "TP1", "TP2"}:
   38|         return "TP"
   39|     if o in {"SL_HIT", "SL", "STOP"}:
   40|         return "SL"
   41|     if o in {"TIMEOUT", "EXPIRED"}:
   42|         return "TIMEOUT"
   43|     raise ValueError(f"unknown terminal outcome {outcome!r}")

### research.measurement.trade_lifecycle_engine:_exit_mechanism  (src/research/measurement/trade_lifecycle_engine.py:60-70)
   60| def _exit_mechanism(*, walk: str, outcome: str, rr: float) -> str:
   61|     """Tag under the state — does not expand the six-state ontology."""
   62|     term = _norm_terminal(outcome)
   63|     if term == "TP":
   64|         return "TP_HIT"
   65|     if term == "TIMEOUT":
   66|         return "TIMEOUT"
   67|     # SL branch
   68|     if walk == "scanner" and rr > 0:
   69|         return "TRAIL_HIT"
   70|     return "FIXED_SL_HIT"

### research.measurement.trade_lifecycle_engine:_run_oracle  (src/research/measurement/trade_lifecycle_engine.py:199-254)
  199| def _run_oracle(
  200|     *,
  201|     direction: str,
  202|     entry: float,
  203|     sl: float,
  204|     tp: float,
  205|     forward_bars: Sequence[Bar | Mapping[str, Any]],
  206|     max_forward: int,
  207| ) -> WalkResult:
  208|     risk = _risk(entry, sl)
  209|     reward = abs(float(tp) - float(entry))
  210|     # Signal expresses SL/TP as ATR multiples; set atr=risk so sl_atr_mult=1, tp_atr_mult=R.
  211|     sig = Signal(
  212|         instrument="MEASUREMENT",
  213|         timestamp=datetime.now(timezone.utc),
  214|         entry_index=0,
  215|         direction=direction,
  216|         entry=float(entry),
  217|         sl_atr_mult=1.0,
  218|         tp_atr_mult=(reward / risk) if risk > 0 else 0.0,
  219|         atr=float(risk),
  220|         meta={"absolute_sl": float(sl), "absolute_tp": float(tp)},
  221|     )
  222| 
  223|     class _B:
  224|         __slots__ = ("high", "low", "close", "open", "index")
  225| 
  226|         def __init__(self, high, low, close, index, open_=None):
  227|             self.high = float(high)
  228|             self.low = float(low)
  229|             self.close = float(close)
  230|             self.open = float(open_) if open_ is not None else None
  231|             self.index = int(index)
  232| 
  233|     future = []
  234|     for i, b in enumerate(forward_bars, start=1):
  235|         if isinstance(b, Bar):
  236|             future.append(_B(b.high, b.low, b.close, i, b.open))
  237|         else:
  238|             future.append(_B(b["high"], b["low"], b["close"], i, b.get("open")))
  239| 
  240|     oc: Outcome = forward_walk(
  241|         sig, future, max_forward=max_forward, exit_model="intrabar_fixed"
  242|     )
  243|     outcome = str(oc.outcome)
  244|     rr = float(oc.rr_achieved)
  245|     return WalkResult(
  246|         outcome=outcome,
  247|         terminal=_norm_terminal(outcome),
  248|         rr=rr,
  249|         duration=int(oc.duration_candles),
  250|         mfe=float(oc.mfe),
  251|         mae=float(oc.mae),
  252|         exit_mechanism=_exit_mechanism(walk="oracle", outcome=outcome, rr=rr),
  253|         walk="oracle",
  254|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.trade_lifecycle_engine:joint_state_id  src/research/measurement/trade_lifecycle_engine.py:46  `def joint_state_id(y_scanner: str, y_oracle: str) -> str:`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): _risk

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_simulate, research.contracts.Signal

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


============================== PACKET B-0306 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0306 (tier B) - root research.oracle.reference_walker:reference_walk
- Intended behaviour (spec):
  [research.oracle] (authority: oracle/reference_walker.py + oracle/exit_sweep.py module docstrings; F-087, F-088, SEM-017, SEM-019)
  - reference_walker is a deliberately naive TWIN of multi_tp_walk: two INDEPENDENT legs (partial leg to TP1, runner leg to TP2), each walked to its own exit and SUMMED; it must agree algebraically with the blended single-position kernel.
  - Production trade object: close 50% at TP1, reassign the stop to entry + 0.5*(tp1-entry), run the rest to TP2; effective intra-bar tie-break is SL-FIRST (F-088).
  - exit_sweep: every cell is the SAME entry population (every bar, one direction) under a different exit, so differences are attributable to the exit alone.
  - A structurally unreachable cell (trail wider than the remaining distance to target) is labelled STRUCTURALLY_INERT, never reported as a measured no-effect (SEM-019).
  - Passive same-direction exposure is carried on every cell and is the binding control (no benchmarking against zero on a drifting instrument).
  - Intervals are block bootstrap sized to the horizon (overlapping labels are not independent); same-bar ambiguity band is reported, ratchet/breakeven arms are unrankable from M15 OHLC (F-087).
  - Cost in R is set by stop WIDTH: cost_r = cost_price / risk_distance (F-087).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): reference_walk -> _reference_observable
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### research.oracle.reference_walker:reference_walk  (src/research/oracle/reference_walker.py:168-362)
  168| def reference_walk(
  169|     entry: float,
  170|     direction: str,
  171|     sl: float,
  172|     tp1: float,
  173|     tp2: float,
  174|     future: Sequence,
  175|     *,
  176|     partial_fraction: float = 0.5,
  177|     tie_break: str = TIE_BREAK_PRODUCTION,
  178|     trail_fraction: float = 0.5,
  179|     runner_stop_pricing: str = RUNNER_LEDGER_BLEND,
  180|     timeout_pricing: str = TIMEOUT_MARK_TO_CLOSE,
  181|     max_forward: int = 40,
  182|     adverse_fill=None,
  183|     entry_index: int,
  184| ) -> OracleOutcome:
  185|     """Same contract as `multi_tp_walk`, computed by summing two independent legs."""
  186|     if entry_index is None:
  187|         raise ValueError("reference_walk: entry_index is required (entry-bar exclusion guard)")
  188|     if tie_break == TIE_BREAK_OBSERVABLE:
  189|         return _reference_observable(
  190|             entry, direction, sl, tp1, tp2, future, partial_fraction=partial_fraction,
  191|             trail_fraction=trail_fraction, runner_stop_pricing=runner_stop_pricing,
  192|             timeout_pricing=timeout_pricing, max_forward=max_forward,
  193|             adverse_fill=adverse_fill, entry_index=entry_index,
  194|         )
  195|     is_long = direction == "long"
  196|     d = 1.0 if is_long else -1.0
  197|     risk = abs(entry - sl)
  198|     f = float(partial_fraction)
  199|     trail_level = entry + trail_fraction * (tp1 - entry)
  200|     # See multi_tp_walk: a zero partial makes TP1 a non-event, collapsing the ladder to a
  201|     # single fixed-stop walk to TP2.
  202|     tp1_active = f > 0.0
  203| 
  204|     bars = list(future)[:max_forward]
  205| 
  206|     # ---- Pass 1: walk the bars and record WHAT HAPPENED, deciding nothing about price.
  207|     # A plain event log. Keeping discovery separate from pricing is the whole point of
  208|     # this file: if the two implementations disagree, the log says which bar diverged.
  209|     state = "OPEN"
  210|     stop_level = float(sl)
  211|     tp1_bar = None
  212|     exit_bar = None
  213|     exit_event = None          # "STOP" | "TP2"
  214|     n_walked = 0
  215| 
  216|     for i in range(len(bars)):
  217|         bar = bars[i]
  218|         if entry_index is not None:
  219|             bidx = getattr(bar, "index", None)
  220|             if bidx is None or int(bidx) <= int(entry_index):   # missing .index fails closed
  221|                 raise ValueError(
  222|                     f"reference_walk lookahead: bar index {bidx} <= entry_index {entry_index}"
  223|                 )
  224|         n_walked = i + 1
  225|         high = float(bar.high)
  226|         low = float(bar.low)
  227| 
  228|         if is_long:
  229|             stop_touched = low <= stop_level
  230|             tp1_touched = high >= tp1
  231|             tp2_touched = high >= tp2
  232|         else:
  233|             stop_touched = high >= stop_level
  234|             tp1_touched = low <= tp1
  235|             tp2_touched = low <= tp2
  236| 
  237|         if tie_break == TIE_BREAK_PRODUCTION:
  238|             # The engine resolves the bar to one trigger price, stop first, in both states.
  239|             if state == "OPEN":
  240|                 if stop_touched:
  241|                     exit_event, exit_bar = "STOP", i
  242|                     break
  243|                 if tp1_active and tp1_touched:
  244|                     state = "TP1"
  245|                     tp1_bar = i
  246|                     stop_level = trail_level
  247|                     continue
  248|                 if (not tp1_active) and tp2_touched:
  249|                     exit_event, exit_bar = "TP2", i
  250|                     break
  251|                 continue
  252|             if state == "TP1":
  253|                 if stop_touched:
  254|                     exit_event, exit_bar = "STOP", i
  255|                     break
  256|                 if tp2_touched:
  257|                     exit_event, exit_bar = "TP2", i
  258|                     break
  259|                 continue
  260| 
  261|         elif tie_break == TIE_BREAK_OPTIMISTIC:
  262|             # sl_tp_comparator.simulate_exit ordering: TP2 beats SL beats TP1.
  263|             if state == "OPEN":
  264|                 if tp2_touched:
  265|                     if tp1_active:
  266|                         state = "TP1"
  267|                         tp1_bar = i
  268|                     exit_event, exit_bar = "TP2", i
  269|                     break
  270|                 if stop_touched:
  271|                     exit_event, exit_bar = "STOP", i
  272|                     break
  273|                 if tp1_active and tp1_touched:
  274|                     state = "TP1"
  275|                     tp1_bar = i
  276|                     stop_level = trail_level
  277|                     continue
  278|                 continue
  279|             if state == "TP1":
  280|                 if tp2_touched:
  281|                     exit_event, exit_bar = "TP2", i
  282|                     break
  283|                 if stop_touched:
  284|                     exit_event, exit_bar = "STOP", i
  285|                     break
  286|                 continue
  287|         else:
  288|             raise ValueError(f"reference_walk: bad tie_break {tie_break!r}")
  289| 
  290|     # ---- Pass 2: excursions, measured over exactly the bars that were walked.
  291|     mfe = 0.0
  292|     mae = 0.0
  293|     for i in range(n_walked):
  294|         high = float(bars[i].high)
  295|         low = float(bars[i].low)
  296|         favourable = (high - entry) if is_long else (entry - low)
  297|         adverse = (low - entry) if is_long else (entry - high)
  298|         if favourable > mfe:
  299|             mfe = favourable
  300|         if adverse < mae:
  301|             mae = adverse
  302| 
  303|     # ---- Pass 3: price each leg independently, then SUM. No blend formula anywhere.
  304|     reached_tp1 = tp1_bar is not None
  305|     gapped = False
  306| 
  307|     if exit_event == "STOP":
  308|         fill, gapped = _stop_fill_price(bars[exit_bar], stop_level, is_long, adverse_fill)
  309|         if reached_tp1:
  310|             partial_leg_exit = tp1
  311|             if runner_stop_pricing == RUNNER_ENGINE_PNL:
  312|                 runner_leg_exit = entry     # engine credits the runner nothing
  313|             else:
  314|                 runner_leg_exit = fill
  315|             outcome, exit_kind = OUT_TP1_BE_STOP, "SL_HIT"
  316|         else:
  317|             partial_leg_exit = fill
  318|             runner_leg_exit = fill
  319|             outcome, exit_kind = OUT_STOPPED, "SL_HIT"
  320| 
  321|     elif exit_event == "TP2":
  322|         partial_leg_exit = tp1
  323|         runner_leg_exit = tp2
  324|         outcome, exit_kind = OUT_TP1_TP2, "TP_HIT"
  325| 
  326|     else:
  327|         outcome, exit_kind = OUT_TIMEOUT, "TIMEOUT"
  328|         if not bars:
  329|             partial_leg_exit = entry
  330|             runner_leg_exit = entry
  331|         else:
  332|             last_close = float(bars[-1].close)
  333|             if reached_tp1:
  334|                 partial_leg_exit = tp1
  335|                 runner_leg_exit = (
  336|                     last_close if timeout_pricing == TIMEOUT_MARK_TO_CLOSE else stop_level
  337|                 )
  338|             else:
  339|                 partial_leg_exit = last_close
  340|                 runner_leg_exit = last_close
  341| 
  342|     partial_contribution = f * d * (partial_leg_exit - entry)
  343|     runner_contribution = (1.0 - f) * d * (runner_leg_exit - entry)
  344|     rr = (partial_contribution + runner_contribution) / risk if risk > 0 else 0.0
  345| 
  346|     # Reported exit price is the position-weighted average of the two legs — the same
  347|     # number the blend produces, arrived at from the opposite direction.
  348|     exit_price = f * partial_leg_exit + (1.0 - f) * runner_leg_exit
  349| 
  350|     return OracleOutcome(
  351|         outcome=outcome,
  352|         rr_gross=round(float(rr), 6),
  353|         exit_price=round(float(exit_price), 8),
  354|         duration_candles=n_walked,
  355|         reached_tp1=reached_tp1,
  356|         bars_to_tp1=None if tp1_bar is None else tp1_bar + 1,
  357|         mfe=round(float(mfe), 8),
  358|         mae=round(float(mae), 8),
  359|         risk_distance=float(risk),
  360|         exit_kind=exit_kind,
  361|         gapped_stop=gapped,
  362|     )

### research.oracle.reference_walker:_reference_observable  (src/research/oracle/reference_walker.py:49-165)
   49| def _reference_observable(entry, direction, sl, tp1, tp2, future, *, partial_fraction,
   50|                           trail_fraction, runner_stop_pricing, timeout_pricing, max_forward,
   51|                           adverse_fill, entry_index) -> OracleOutcome:
   52|     """Naive observable_only twin: enumerate every legal path, price legs independently.
   53| 
   54|     Deliberately NOT sharing `_legal_branches` with the fast kernel: the fork rules are
   55|     re-stated inline from the price geometry so a mistake in one cannot hide in the other.
   56|     """
   57|     is_long = direction == "long"
   58|     d = 1.0 if is_long else -1.0
   59|     risk = abs(entry - sl)
   60|     f = float(partial_fraction)
   61|     tp1_active = f > 0.0
   62|     trail_level = float(sl) if trail_fraction is None else entry + trail_fraction * (tp1 - entry)
   63|     bars = list(future)[:max_forward]
   64| 
   65|     def touches(bar, level_stop):
   66|         hi, lo = float(bar.high), float(bar.low)
   67|         if is_long:
   68|             return lo <= level_stop, hi >= tp1, hi >= tp2
   69|         return hi >= level_stop, lo <= tp1, lo <= tp2
   70| 
   71|     paths = []  # (event, bar_i, reached_tp1, stop_level)
   72| 
   73|     def explore(i, state, stop_level):
   74|         # state: "OPEN" | "TP1". Returns nothing; appends terminal paths.
   75|         for j in range(i, len(bars)):
   76|             bar = bars[j]
   77|             if entry_index is not None:
   78|                 bidx = getattr(bar, "index", None)
   79|                 if bidx is None or int(bidx) <= int(entry_index):   # missing .index fails closed
   80|                     raise ValueError(
   81|                         f"reference_walk lookahead: bar index {bidx} <= entry_index {entry_index}"
   82|                     )
   83|             s, t1, t2 = touches(bar, stop_level)
   84|             # Legal continuations of this bar.
   85|             options = []
   86|             if state == "OPEN":
   87|                 if s:
   88|                     options.append("STOP")
   89|                 if t2:
   90|                     options.append("TP2")        # crossing TP2 means TP1 was crossed first
   91|                 elif tp1_active and t1:
   92|                     options.append("TP1")
   93|             else:
   94|                 if s:
   95|                     options.append("STOP")
   96|                 if t2:
   97|                     options.append("TP2")
   98|             if not options:
   99|                 continue
  100|             for opt in options:
  101|                 if opt == "STOP":
  102|                     paths.append(("STOP", j, state == "TP1", stop_level))
  103|                 elif opt == "TP2":
  104|                     paths.append(("TP2", j, tp1_active, stop_level))
  105|                 else:  # TP1 transition: the armed trail is not tested on this bar
  106|                     explore(j + 1, "TP1", trail_level if trail_fraction is not None else stop_level)
  107|             return
  108|         paths.append(("TIMEOUT", len(bars) - 1, state == "TP1", stop_level))
  109| 
  110|     explore(0, "OPEN", float(sl))
  111| 
  112|     priced = []
  113|     for event, bi, reached, stop_level in paths:
  114|         mfe = mae = 0.0
  115|         for k in range(bi + 1):
  116|             hi, lo = float(bars[k].high), float(bars[k].low)
  117|             mfe = max(mfe, (hi - entry) if is_long else (entry - lo))
  118|             mae = min(mae, (lo - entry) if is_long else (entry - hi))
  119|         gapped = False
  120|         if event == "STOP":
  121|             fill, gapped = _stop_fill_price(bars[bi], stop_level, is_long, adverse_fill)
  122|             if reached:
  123|                 p_leg = tp1
  124|                 r_leg = entry if runner_stop_pricing == RUNNER_ENGINE_PNL else fill
  125|                 outcome, kind = OUT_TP1_BE_STOP, "SL_HIT"
  126|             else:
  127|                 p_leg = r_leg = fill
  128|                 outcome, kind = OUT_STOPPED, "SL_HIT"
  129|         elif event == "TP2":
  130|             p_leg, r_leg = (tp1, tp2) if tp1_active else (tp2, tp2)
  131|             outcome, kind = OUT_TP1_TP2, "TP_HIT"
  132|         else:
  133|             outcome, kind = OUT_TIMEOUT, "TIMEOUT"
  134|             if not bars:
  135|                 p_leg = r_leg = entry
  136|             else:
  137|                 lc = float(bars[-1].close)
  138|                 if reached:
  139|                     p_leg = tp1
  140|                     r_leg = lc if timeout_pricing == TIMEOUT_MARK_TO_CLOSE else stop_level
  141|                 else:
  142|                     p_leg = r_leg = lc
  143|         rr = (f * d * (p_leg - entry) + (1.0 - f) * d * (r_leg - entry)) / risk
  144|         priced.append(dict(
  145|             outcome=outcome, kind=kind, rr=round(float(rr), 6),
  146|             px=round(float(f * p_leg + (1.0 - f) * r_leg), 8), dur=bi + 1 if bars else 0,
  147|             tp1=reached, mfe=mfe, mae=mae, gapped=gapped,
  148|         ))
  149| 
  150|     distinct = {(p["outcome"], p["rr"]) for p in priced}
  151|     compat = min(priced, key=lambda p: p["rr"])
  152|     amb = len(distinct) > 1
  153|     kinds = {p["kind"] for p in priced}
  154|     return OracleOutcome(
  155|         outcome=compat["outcome"], rr_gross=compat["rr"], exit_price=compat["px"],
  156|         duration_candles=compat["dur"], reached_tp1=compat["tp1"],
  157|         bars_to_tp1=None,  # not independently derived by this twin; callers must not compare
  158|         mfe=round(float(compat["mfe"]), 8), mae=round(float(compat["mae"]), 8),
  159|         risk_distance=float(risk),
  160|         exit_kind=compat["kind"] if len(kinds) == 1 else EXIT_KIND_AMBIGUOUS,
  161|         gapped_stop=compat["gapped"], ambiguous=amb,
  162|         rr_band=(min(p["rr"] for p in priced), max(p["rr"] for p in priced)) if amb else None,
  163|         n_branches=len(distinct),
  164|         rr_gross_basis=RR_BASIS_COMPAT_MIN_BRANCH if amb else RR_BASIS_ACTUAL,
  165|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.multi_tp_walk:_stop_fill_price  src/research/oracle/multi_tp_walk.py:114  `def _stop_fill_price(bar, stop: float, is_long: bool, adverse) -> "tuple[float, bool]":`  - Price at which a triggered stop actually fills, and whether it gapped.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.oracle.multi_tp_walk.OracleOutcome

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


============================== PACKET B-0303 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0303 (tier B) - root research.oracle.exit_sweep:sweep_cell
- Intended behaviour (spec):
  [research.oracle] (authority: oracle/reference_walker.py + oracle/exit_sweep.py module docstrings; F-087, F-088, SEM-017, SEM-019)
  - reference_walker is a deliberately naive TWIN of multi_tp_walk: two INDEPENDENT legs (partial leg to TP1, runner leg to TP2), each walked to its own exit and SUMMED; it must agree algebraically with the blended single-position kernel.
  - Production trade object: close 50% at TP1, reassign the stop to entry + 0.5*(tp1-entry), run the rest to TP2; effective intra-bar tie-break is SL-FIRST (F-088).
  - exit_sweep: every cell is the SAME entry population (every bar, one direction) under a different exit, so differences are attributable to the exit alone.
  - A structurally unreachable cell (trail wider than the remaining distance to target) is labelled STRUCTURALLY_INERT, never reported as a measured no-effect (SEM-019).
  - Passive same-direction exposure is carried on every cell and is the binding control (no benchmarking against zero on a drifting instrument).
  - Intervals are block bootstrap sized to the horizon (overlapping labels are not independent); same-bar ambiguity band is reported, ratchet/breakeven arms are unrankable from M15 OHLC (F-087).
  - Cost in R is set by stop WIDTH: cost_r = cost_price / risk_distance (F-087).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sweep_cell -> _sl_for -> multi_tp_walk -> _walk_observable -> _stop_fill_price -> _legal_branches -> _apply_policy -> tighten_only
- Called from: research.oracle.labeler:label_corpus, research.oracle.reference_walker:_reference_observable, research.oracle.reference_walker:reference_walk, research.state_entry.walk:walk_unit, research.timeframe_ladder.run:walk_journal
KNOWN (already recorded - do NOT re-report these):
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### research.oracle.exit_sweep:sweep_cell  (src/research/oracle/exit_sweep.py:74-173)
   74| def sweep_cell(
   75|     *,
   76|     bars: list,
   77|     pos_list: list,
   78|     close_list: list,
   79|     atr_list: list,
   80|     tp1_mult_list: list,
   81|     ts_by_pos: list,
   82|     direction: str,
   83|     sl_variant: str,
   84|     policy,
   85|     horizon: int,
   86|     tp2_mult: float,
   87|     partial_fraction: float,
   88|     sl_atr_buffer: float,
   89|     cost_model,
   90|     adverse_fill,
   91|     nights_fn,
   92|     trail_fraction,
   93|     same_bar_update: bool = False,
   94|     baseline_outcomes: "list | None" = None,
   95| ) -> tuple[CellResult, np.ndarray, np.ndarray, list]:
   96|     """Walk every bar in one direction under one exit configuration.
   97| 
   98|     Returns (summary, y_net, positions, outcome_tuples). `outcome_tuples` is kept so a
   99|     caller can compare against a baseline cell and count how many trades the policy
  100|     actually changed -- the structural-inertness check.
  101|     """
  102|     is_long = direction == "long"
  103|     n_raw = len(bars)
  104|     y_net, y_gross, costs, keep, durations, outcomes = [], [], [], [], [], []
  105|     stop_exits = 0
  106| 
  107|     for row_i, p in enumerate(pos_list):
  108|         if p + horizon >= n_raw:
  109|             continue
  110|         entry = close_list[row_i]
  111|         atr = atr_list[row_i]
  112|         if not (atr > 0):
  113|             continue
  114|         bar_t = bars[p]
  115|         sl = _sl_for(sl_variant, entry=entry, bar_low=bar_t.low, bar_high=bar_t.high,
  116|                      atr=atr, is_long=is_long, sl_atr_buffer=sl_atr_buffer)
  117|         if (is_long and sl >= entry) or ((not is_long) and sl <= entry):
  118|             continue
  119|         risk = abs(entry - sl)
  120|         d = 1.0 if is_long else -1.0
  121|         tp1 = entry + d * tp1_mult_list[row_i] * risk
  122|         tp2 = entry + d * tp2_mult * risk
  123| 
  124|         o = multi_tp_walk(
  125|             entry, direction, sl, tp1, tp2, bars[p + 1: p + 1 + horizon],
  126|             partial_fraction=partial_fraction, tie_break=TIE_BREAK_PRODUCTION,
  127|             trail_fraction=trail_fraction, max_forward=horizon,
  128|             adverse_fill=adverse_fill, entry_index=p,
  129|             stop_policy=policy, atr=atr, same_bar_update=same_bar_update,
  130|         )
  131|         nights = nights_fn(ts_by_pos[p], ts_by_pos[min(p + o.duration_candles, n_raw - 1)])
  132|         c = cost_model.cost_r(entry, risk, exit_kind=o.exit_kind,
  133|                               direction=direction, nights_held=nights)
  134|         y_net.append(o.rr_gross - c)
  135|         y_gross.append(o.rr_gross)
  136|         costs.append(c)
  137|         keep.append(p)
  138|         durations.append(o.duration_candles)
  139|         outcomes.append((o.outcome, round(o.rr_gross, 6)))
  140|         if o.exit_kind == "SL_HIT":
  141|             stop_exits += 1
  142| 
  143|     y_net = np.asarray(y_net, dtype=float)
  144|     y_gross = np.asarray(y_gross, dtype=float)
  145|     keep_arr = np.asarray(keep, dtype=int)
  146| 
  147|     changed = -1
  148|     status = "OK"
  149|     if baseline_outcomes is not None:
  150|         changed = sum(1 for a, b in zip(baseline_outcomes, outcomes) if a != b)
  151|         # Binary reachable/unreachable is not enough. A trail that alters 8 trades out of
  152|         # 1,900 has not been "measured and found neutral" -- it is the baseline with noise,
  153|         # and quoting its expectancy as a policy result would be reporting the control
  154|         # twice under two names.
  155|         if changed == 0:
  156|             status = "STRUCTURALLY_INERT"
  157|         elif outcomes and changed / len(outcomes) < NEARLY_INERT_FRACTION:
  158|             status = "NEARLY_INERT"
  159| 
  160|     from collections import Counter
  161|     mix = {k: int(v) for k, v in Counter(o[0] for o in outcomes).items()}
  162|     res = CellResult(
  163|         key="", n=int(y_net.size),
  164|         mean_net=float(y_net.mean()) if y_net.size else float("nan"),
  165|         mean_gross=float(y_gross.mean()) if y_gross.size else float("nan"),
  166|         mean_cost=float(np.mean(costs)) if costs else float("nan"),
  167|         win_rate=float((y_net > 0).mean()) if y_net.size else float("nan"),
  168|         passive_mean=float("nan"), vs_passive=float("nan"),
  169|         outcome_mix=mix, changed_vs_fixed=changed, status=status,
  170|         mean_duration=float(np.mean(durations)) if durations else float("nan"),
  171|         stop_exit_rate=(stop_exits / len(outcomes)) if outcomes else float("nan"),
  172|     )
  173|     return res, y_net, keep_arr, outcomes

### research.oracle.multi_tp_walk:multi_tp_walk  (src/research/oracle/multi_tp_walk.py:143-393)
  143| def multi_tp_walk(
  144|     entry: float,
  145|     direction: str,
  146|     sl: float,
  147|     tp1: float,
  148|     tp2: float,
  149|     future: Sequence,
  150|     *,
  151|     partial_fraction: float = 0.5,
  152|     tie_break: str = TIE_BREAK_PRODUCTION,
  153|     trail_fraction: "float | None" = 0.5,
  154|     runner_stop_pricing: str = RUNNER_LEDGER_BLEND,
  155|     timeout_pricing: str = TIMEOUT_MARK_TO_CLOSE,
  156|     max_forward: int = 40,
  157|     adverse_fill=None,
  158|     entry_index: int,
  159|     stop_policy=None,
  160|     atr: "float | None" = None,
  161|     same_bar_update: bool = False,
  162| ) -> OracleOutcome:
  163|     """Walk `future` under the SEM-017 two-target partial-exit geometry.
  164| 
  165|     Args:
  166|         entry: fill price of the hypothetical entry (production uses the retest close).
  167|         direction: "long" | "short".
  168|         sl: initial stop level, already placed by the caller's chosen geometry.
  169|         tp1, tp2: the two target levels, R-anchored off `abs(entry - sl)` by the caller.
  170|         future: bars strictly after the entry bar; each needs .high/.low/.close
  171|             (and .open when `adverse_fill.model_gaps`).
  172|         partial_fraction: fraction realised at TP1 (`execution_planner.partial_tp_fraction`).
  173|         tie_break: "production" (SL-first, the backtest path) or "optimistic"
  174|             (TP2 > SL > TP1 over raw high/low, the `sl_tp_comparator` convention).
  175|         trail_fraction: where the stop moves after TP1, as a fraction of the entry->TP1
  176|             distance. Production uses 0.5 — a HALF-WAY trail, not breakeven, despite the
  177|             config key being named `partial_tp_breakeven_enabled`. Reproduced as written.
  178|         runner_stop_pricing: see module docstring. "ledger_blend" is the backtest basis.
  179|         timeout_pricing: how an unresolved position is marked at the horizon.
  180|         max_forward: horizon in bars.
  181|         adverse_fill: SEM-016 `AdverseFill`-shaped object, or None for a perfect stop fill.
  182|         entry_index: REQUIRED. Every bar's `.index` must exceed it (no-lookahead guard):
  183|             SL / TP1 / TP2 are never evaluated on the entry bar.
  184|         stop_policy: SEM-019 causal stop policy, or None for no modification beyond the
  185|             TP1 trail. Consulted BEFORE the current bar is read, so the stop applied to
  186|             bar i depends only on bars strictly before i. Its output is clamped by
  187|             `tighten_only`, so a policy can never widen risk mid-trade.
  188|         atr: price-unit ATR at entry. REQUIRED when the policy declares `requires_atr`;
  189|             a missing value raises rather than silently making that arm inert.
  190|         same_bar_update: when True the policy also sees the CURRENT bar's extremes -- the
  191|             second arm of the intrabar path ambiguity, never the primary basis, because on
  192|             a real feed the ratchet and the stop touch could occur in either order and OHLC
  193|             cannot say which. It is NOT an optimism bound: arming a stop from the current
  194|             bar's own extreme makes it tighter sooner, which for a ratchet turns the very
  195|             spike that armed it into the exit. Measured direction is policy-dependent
  196|             (see stop_policy.py). Report both arms as a band.
  197| 
  198|     `trail_fraction=None` disables the TP1 stop move entirely, giving the two-target object
  199|     with NO stop modification -- the control that makes the production trail's value
  200|     measurable rather than assumed.
  201|     """
  202|     if direction not in ("long", "short"):
  203|         raise ValueError(f"multi_tp_walk: bad direction {direction!r}")
  204|     if entry_index is None:
  205|         raise ValueError("multi_tp_walk: entry_index is required (entry-bar exclusion guard)")
  206|     if tie_break not in _TIE_BREAKS:
  207|         raise ValueError(f"multi_tp_walk: bad tie_break {tie_break!r}, expected one of {_TIE_BREAKS}")
  208|     if runner_stop_pricing not in _RUNNER_PRICING:
  209|         raise ValueError(f"multi_tp_walk: bad runner_stop_pricing {runner_stop_pricing!r}")
  210|     if timeout_pricing not in _TIMEOUT_PRICING:
  211|         raise ValueError(f"multi_tp_walk: bad timeout_pricing {timeout_pricing!r}")
  212|     if not (0.0 <= partial_fraction <= 1.0):
  213|         raise ValueError(f"multi_tp_walk: partial_fraction must be in [0,1], got {partial_fraction}")
  214| 
  215|     is_long = direction == "long"
  216|     risk = abs(entry - sl)
  217|     if risk <= 0:
  218|         raise ValueError(f"multi_tp_walk: non-positive risk_distance ({risk})")
  219|     # The engine's inverted-SL guard, reproduced: a stop on the wrong side of entry is
  220|     # not a trade, it is a construction error, and must not be silently walked.
  221|     if is_long and sl >= entry:
  222|         raise ValueError(f"multi_tp_walk: long stop {sl} >= entry {entry}")
  223|     if (not is_long) and sl <= entry:
  224|         raise ValueError(f"multi_tp_walk: short stop {sl} <= entry {entry}")
  225| 
  226|     if stop_policy is not None and stop_policy.requires_atr:
  227|         if atr is None or not (float(atr) > 0):
  228|             # Fail loudly. A policy silently reduced to a no-op is indistinguishable from
  229|             # one that was measured and found inert -- the exact failure class this
  230|             # repository has hit repeatedly (declared-but-unreached surfaces).
  231|             raise ValueError(
  232|                 f"multi_tp_walk: stop_policy {stop_policy.name!r} "
  233|                 f"requires a positive atr, got {atr!r}"
  234|             )
  235| 
  236|     if tie_break == TIE_BREAK_OBSERVABLE:
  237|         if stop_policy is not None or same_bar_update:
  238|             # A stop policy moves the stop per branch from path state; combining that with
  239|             # branching is a separate semantic. Fail loudly rather than half-support it.
  240|             raise ValueError(
  241|                 "multi_tp_walk: tie_break='observable_only' does not support stop_policy / "
  242|                 "same_bar_update"
  243|             )
  244|         return _walk_observable(
  245|             entry, is_long, sl, tp1, tp2, bars_in=list(future)[:max_forward],
  246|             partial_fraction=partial_fraction, trail_fraction=trail_fraction,
  247|             runner_stop_pricing=runner_stop_pricing, timeout_pricing=timeout_pricing,
  248|             adverse_fill=adverse_fill, entry_index=entry_index, risk=risk,
  249|         )
  250| 
  251|     d = 1.0 if is_long else -1.0
  252|     f = float(partial_fraction)
  253|     sl_cur = float(sl)
  254|     # None => the stop does NOT move on the TP1 transition (the no-modification control).
  255|     trail_level = None if trail_fraction is None else entry + trail_fraction * (tp1 - entry)
  256|     # partial_fraction == 0 means nothing is realised at TP1, so TP1 is not an event:
  257|     # no partial, no transition, and critically no trail. The ladder collapses to a
  258|     # single fixed-stop walk to TP2 — which is what makes the forward_walk reduction
  259|     # test expressible at all.
  260|     tp1_active = f > 0.0
  261| 
  262|     status_tp1 = False
  263|     bars_to_tp1: "int | None" = None
  264|     mfe = 0.0
  265|     mae = 0.0
  266|     duration = 0
  267|     gapped = False
  268| 
  269|     bars = list(future)[:max_forward]
  270| 
  271|     def _finish(outcome: str, exit_price: float, rr: float, exit_kind: str) -> OracleOutcome:
  272|         return OracleOutcome(
  273|             outcome=outcome,
  274|             rr_gross=round(float(rr), 6),
  275|             exit_price=round(float(exit_price), 8),
  276|             duration_candles=duration,
  277|             reached_tp1=status_tp1,
  278|             bars_to_tp1=bars_to_tp1,
  279|             mfe=round(float(mfe), 8),
  280|             mae=round(float(mae), 8),
  281|             risk_distance=float(risk),
  282|             exit_kind=exit_kind,
  283|             gapped_stop=gapped,
  284|         )
  285| 
  286|     def _stop_out(bar) -> OracleOutcome:
  287|         """Resolve a triggered stop, from either OPEN or TP1 status."""
  288|         nonlocal gapped
  289|         fill, gp = _stop_fill_price(bar, sl_cur, is_long, adverse_fill)
  290|         gapped = gp
  291|         if not status_tp1:
  292|             rr = d * (fill - entry) / risk
  293|             return _finish(OUT_STOPPED, fill, rr, "SL_HIT")
  294|         # Runner stopped at the trail. The two bases disagree here by design.
  295|         if runner_stop_pricing == RUNNER_ENGINE_PNL:
  296|             rr = f * d * (tp1 - entry) / risk          # runner credited nothing
  297|             px = f * tp1 + (1.0 - f) * entry
  298|         else:
  299|             px = f * tp1 + (1.0 - f) * fill            # backtest_v2 TP1_BE_STOP blend
  300|             rr = d * (px - entry) / risk
  301|         return _finish(OUT_TP1_BE_STOP, px, rr, "SL_HIT")
  302| 
  303|     for i, bar in enumerate(bars):
  304|         if entry_index is not None:
  305|             bidx = getattr(bar, "index", None)
  306|             if bidx is None or int(bidx) <= int(entry_index):   # missing .index fails closed
  307|                 raise ValueError(
  308|                     f"multi_tp_walk lookahead: bar index {bidx} <= entry_index {entry_index}"
  309|                 )
  310|         hi = float(bar.high)
  311|         lo = float(bar.low)
  312|         duration = i + 1
  313| 
  314|         # SEM-019 CAUSALITY: the stop applied to THIS bar is decided from completed bars
  315|         # only. `mfe`/`mae` still hold bars 0..i-1 at this point, and `i` is the count of
  316|         # completed bars -- the current bar's extremes are read below, after this call.
  317|         if stop_policy is not None and not same_bar_update:
  318|             sl_cur = _apply_policy(stop_policy, sl_cur, entry, is_long, sl, tp1, tp2,
  319|                                    risk, atr, status_tp1, i, mfe, mae)
  320| 
  321|         fav = (hi - entry) if is_long else (entry - lo)
  322|         adv = (lo - entry) if is_long else (entry - hi)
  323|         if fav > mfe:
  324|             mfe = fav
  325|         if adv < mae:
  326|             mae = adv
  327| 
  328|         # The second ambiguity arm: the policy sees this bar's own extreme before the stop
  329|         # is tested against it. Not reachable by default, and NOT an upper bound -- it is
  330|         # usually WORSE for extreme-following policies. Reported beside the causal arm so
  331|         # the size of the unresolvable intrabar ambiguity is visible.
  332|         if stop_policy is not None and same_bar_update:
  333|             sl_cur = _apply_policy(stop_policy, sl_cur, entry, is_long, sl, tp1, tp2,
  334|                                    risk, atr, status_tp1, i + 1, mfe, mae)
  335| 
  336|         sl_touch = (lo <= sl_cur) if is_long else (hi >= sl_cur)
  337|         tp1_touch = (hi >= tp1) if is_long else (lo <= tp1)
  338|         tp2_touch = (hi >= tp2) if is_long else (lo <= tp2)
  339| 
  340|         if tie_break == TIE_BREAK_PRODUCTION:
  341|             # crt_engine_v2._intrabar_trigger_price: the stop is tested first in BOTH
  342|             # statuses, which is what makes the backtest path conservative.
  343|             if status_tp1:
  344|                 if sl_touch:
  345|                     return _stop_out(bar)
  346|                 if tp2_touch:
  347|                     px = f * tp1 + (1.0 - f) * tp2
  348|                     return _finish(OUT_TP1_TP2, px, d * (px - entry) / risk, "TP_HIT")
  349|             else:
  350|                 if sl_touch:
  351|                     return _stop_out(bar)
  352|                 if tp1_active and tp1_touch:
  353|                     # Transition only. update_trade is called once per bar, so the trail
  354|                     # cannot also trigger on this bar even if the low already pierced it.
  355|                     status_tp1 = True
  356|                     bars_to_tp1 = duration
  357|                     if trail_level is not None:
  358|                         sl_cur = trail_level
  359|                 elif (not tp1_active) and tp2_touch:
  360|                     return _finish(OUT_TP1_TP2, tp2, d * (tp2 - entry) / risk, "TP_HIT")
  361|         else:
  362|             # analytics/sl_tp_comparator.simulate_exit: TP2 > SL > TP1 over raw high/low.
  363|             if status_tp1:
  364|                 if tp2_touch:
  365|                     px = f * tp1 + (1.0 - f) * tp2
  366|                     return _finish(OUT_TP1_TP2, px, d * (px - entry) / risk, "TP_HIT")
  367|                 if sl_touch:
  368|                     return _stop_out(bar)
  369|             else:
  370|                 if tp2_touch:
  371|                     # A bar reaching TP2 has necessarily passed TP1; the optimistic
  372|                     # reading books both legs on the same bar.
  373|                     status_tp1 = tp1_active
  374|                     bars_to_tp1 = duration if tp1_active else None
  375|                     px = f * tp1 + (1.0 - f) * tp2
  376|                     return _finish(OUT_TP1_TP2, px, d * (px - entry) / risk, "TP_HIT")
  377|                 if sl_touch:
  378|                     return _stop_out(bar)
  379|                 if tp1_active and tp1_touch:
  380|                     status_tp1 = True
  381|                     bars_to_tp1 = duration
  382|                     if trail_level is not None:
  383|                         sl_cur = trail_level
  384| 
  385|     # Horizon expired.
  386|     if not bars:
  387|         return _finish(OUT_TIMEOUT, entry, 0.0, "TIMEOUT")
  388|     last_close = float(bars[-1].close)
  389|     if not status_tp1:
  390|         return _finish(OUT_TIMEOUT, last_close, d * (last_close - entry) / risk, "TIMEOUT")
  391|     runner_px = last_close if timeout_pricing == TIMEOUT_MARK_TO_CLOSE else sl_cur
  392|     px = f * tp1 + (1.0 - f) * runner_px
  393|     return _finish(OUT_TIMEOUT, px, d * (px - entry) / risk, "TIMEOUT")

### research.oracle.multi_tp_walk:_walk_observable  (src/research/oracle/multi_tp_walk.py:421-545)
  421| def _walk_observable(entry, is_long, sl, tp1, tp2, *, bars_in, partial_fraction,
  422|                      trail_fraction, runner_stop_pricing, timeout_pricing, adverse_fill,
  423|                      entry_index, risk) -> OracleOutcome:
  424|     """Branch-set walk: never infers the order of competing intrabar touches.
  425| 
  426|     A fork always has at most ONE surviving (non-terminal) branch -- the competing
  427|     alternative either ends the trade (STOP / TP2) or is the live TP1 state -- so the
  428|     walker keeps one live state plus the list of terminal branch results. A later
  429|     single-level touch advances the live branch only; it can never exclude a terminal
  430|     branch (the trade might already have ended on the ambiguous bar), so ambiguity is
  431|     never retroactively removed. Pricing of each branch reuses the production formulas.
  432|     """
  433|     d = 1.0 if is_long else -1.0
  434|     f = float(partial_fraction)
  435|     tp1_active = f > 0.0
  436|     trail_level = None if trail_fraction is None else entry + trail_fraction * (tp1 - entry)
  437| 
  438|     results: "list[dict]" = []
  439|     live = {"tp1": False, "sl": float(sl), "bars_to_tp1": None}
  440|     mfe = 0.0
  441|     mae = 0.0
  442|     last_i = -1
  443| 
  444|     def _rec(outcome, px, rr, kind, i, *, tp1_reached, b2tp1, gapped=False):
  445|         results.append(dict(
  446|             outcome=outcome, rr=round(float(rr), 6), px=round(float(px), 8), kind=kind,
  447|             dur=i + 1, tp1=tp1_reached, b2tp1=b2tp1, mfe=mfe, mae=mae, gapped=gapped,
  448|         ))
  449| 
  450|     def _stop(bar, i, tp1_state, sl_level, b2tp1):
  451|         fill, gp = _stop_fill_price(bar, sl_level, is_long, adverse_fill)
  452|         if not tp1_state:
  453|             _rec(OUT_STOPPED, fill, d * (fill - entry) / risk, "SL_HIT", i,
  454|                  tp1_reached=False, b2tp1=None, gapped=gp)
  455|             return
  456|         if runner_stop_pricing == RUNNER_ENGINE_PNL:
  457|             rr = f * d * (tp1 - entry) / risk
  458|             px = f * tp1 + (1.0 - f) * entry
  459|         else:
  460|             px = f * tp1 + (1.0 - f) * fill
  461|             rr = d * (px - entry) / risk
  462|         _rec(OUT_TP1_BE_STOP, px, rr, "SL_HIT", i, tp1_reached=True, b2tp1=b2tp1, gapped=gp)
  463| 
  464|     def _tp2(i, tp1_state, b2tp1):
  465|         if tp1_active:
  466|             px = f * tp1 + (1.0 - f) * tp2
  467|             _rec(OUT_TP1_TP2, px, d * (px - entry) / risk, "TP_HIT", i,
  468|                  tp1_reached=True, b2tp1=b2tp1 if tp1_state else i + 1)
  469|         else:
  470|             _rec(OUT_TP1_TP2, tp2, d * (tp2 - entry) / risk, "TP_HIT", i,
  471|                  tp1_reached=False, b2tp1=None)
  472| 
  473|     for i, bar in enumerate(bars_in):
  474|         if entry_index is not None:
  475|             bidx = getattr(bar, "index", None)
  476|             if bidx is None or int(bidx) <= int(entry_index):   # missing .index fails closed
  477|                 raise ValueError(
  478|                     f"multi_tp_walk lookahead: bar index {bidx} <= entry_index {entry_index}"
  479|                 )
  480|         hi, lo = float(bar.high), float(bar.low)
  481|         last_i = i
  482|         fav = (hi - entry) if is_long else (entry - lo)
  483|         adv = (lo - entry) if is_long else (entry - hi)
  484|         mfe = max(mfe, fav)
  485|         mae = min(mae, adv)
  486| 
  487|         sl_touch = (lo <= live["sl"]) if is_long else (hi >= live["sl"])
  488|         tp1_touch = (hi >= tp1) if is_long else (lo <= tp1)
  489|         tp2_touch = (hi >= tp2) if is_long else (lo <= tp2)
  490|         evs = _legal_branches(live["tp1"], tp1_active, sl_touch, tp1_touch, tp2_touch)
  491| 
  492|         survivor = None
  493|         for ev in evs:
  494|             if ev == EV_STOP:
  495|                 _stop(bar, i, live["tp1"], live["sl"], live["bars_to_tp1"])
  496|             elif ev == EV_TP2:
  497|                 _tp2(i, live["tp1"], live["bars_to_tp1"])
  498|             elif ev == EV_TP1:
  499|                 # Transition only; the trail it arms is not tested on this bar.
  500|                 survivor = {"tp1": True, "bars_to_tp1": i + 1,
  501|                             "sl": live["sl"] if trail_level is None else trail_level}
  502|             else:
  503|                 survivor = live
  504|         if survivor is None:
  505|             live = None
  506|             break
  507|         live = survivor
  508| 
  509|     if live is not None:
  510|         # Window ended with a branch still open -> existing timeout semantics.
  511|         if not bars_in:
  512|             _rec(OUT_TIMEOUT, entry, 0.0, "TIMEOUT", -1, tp1_reached=False, b2tp1=None)
  513|         else:
  514|             lc = float(bars_in[-1].close)
  515|             if not live["tp1"]:
  516|                 _rec(OUT_TIMEOUT, lc, d * (lc - entry) / risk, "TIMEOUT", last_i,
  517|                      tp1_reached=False, b2tp1=None)
  518|             else:
  519|                 runner_px = lc if timeout_pricing == TIMEOUT_MARK_TO_CLOSE else live["sl"]
  520|                 px = f * tp1 + (1.0 - f) * runner_px
  521|                 _rec(OUT_TIMEOUT, px, d * (px - entry) / risk, "TIMEOUT", last_i,
  522|                      tp1_reached=True, b2tp1=live["bars_to_tp1"])
  523| 
  524|     # Distinct branch outcomes only (identical outcome+R from different paths is one fact).
  525|     distinct = {(r["outcome"], r["rr"]) for r in results}
  526|     compat = min(results, key=lambda r: r["rr"])
  527|     ambiguous = len(distinct) > 1
  528|     kinds = {r["kind"] for r in results}
  529|     return OracleOutcome(
  530|         outcome=compat["outcome"],
  531|         rr_gross=compat["rr"],
  532|         exit_price=compat["px"],
  533|         duration_candles=compat["dur"],
  534|         reached_tp1=compat["tp1"],
  535|         bars_to_tp1=compat["b2tp1"],
  536|         mfe=round(float(compat["mfe"]), 8),
  537|         mae=round(float(compat["mae"]), 8),
  538|         risk_distance=float(risk),
  539|         exit_kind=(compat["kind"] if len(kinds) == 1 else EXIT_KIND_AMBIGUOUS),
  540|         gapped_stop=compat["gapped"],
  541|         ambiguous=ambiguous,
  542|         rr_band=(min(r["rr"] for r in results), max(r["rr"] for r in results)) if ambiguous else None,
  543|         n_branches=len(distinct),
  544|         rr_gross_basis=RR_BASIS_COMPAT_MIN_BRANCH if ambiguous else RR_BASIS_ACTUAL,
  545|     )

### research.oracle.multi_tp_walk:_stop_fill_price  (src/research/oracle/multi_tp_walk.py:114-140)
  114| def _stop_fill_price(bar, stop: float, is_long: bool, adverse) -> "tuple[float, bool]":
  115|     """Price at which a triggered stop actually fills, and whether it gapped.
  116| 
  117|     Returns `stop` unchanged when `adverse` is None — the historical behaviour, and the
  118|     reason the default path matches `forward_walk`'s perfect-fill convention exactly.
  119|     Deliberately asymmetric: take-profit is never adjusted, because a resting limit order
  120|     does not fill better than its level.
  121|     """
  122|     if adverse is None:
  123|         return stop, False
  124|     if adverse.model_gaps:
  125|         open_ = getattr(bar, "open", None)
  126|         if open_ is None:
  127|             # Fail closed. Silently skipping gap modelling reintroduces exactly the
  128|             # optimism this parameter exists to remove.
  129|             raise ValueError(
  130|                 "multi_tp_walk(adverse_fill=...) with model_gaps=True requires bars "
  131|                 "carrying `.open`; this bar has none. Pass model_gaps=False to price "
  132|                 "slippage only."
  133|             )
  134|         open_ = float(open_)
  135|         if is_long and open_ <= stop:
  136|             return open_, True
  137|         if (not is_long) and open_ >= stop:
  138|             return open_, True
  139|     slip = float(adverse.stop_slippage)
  140|     return (stop - slip if is_long else stop + slip), False

### research.oracle.multi_tp_walk:_legal_branches  (src/research/oracle/multi_tp_walk.py:399-418)
  399| def _legal_branches(status_tp1: bool, tp1_active: bool, sl_touch: bool,
  400|                     tp1_touch: bool, tp2_touch: bool) -> "list[str]":
  401|     """State-machine-legal ALTERNATIVE outcomes of one bar (observable_only).
  402| 
  403|     More than one entry means OHLC cannot order the touches. Only these forks exist:
  404|         OPEN: SL+TP1 -> {STOP, TP1}      OPEN: SL+TP2 -> {STOP, TP2 (TP1 crossed first)}
  405|         TP1 : SL(trail)+TP2 -> {STOP, TP2}
  406|     Never forks: TP1+TP2 (price must cross TP1 to reach TP2 -> deterministic), TP1 + the
  407|     trail it arms (the new trail is not tested on its own transition bar), and a trail
  408|     while OPEN (it does not exist yet). Never enumerates permutations of touched levels.
  409|     """
  410|     if status_tp1:
  411|         if tp2_touch:
  412|             return [EV_STOP, EV_TP2] if sl_touch else [EV_TP2]
  413|         return [EV_STOP] if sl_touch else [EV_STAY]
  414|     if tp2_touch:
  415|         return [EV_STOP, EV_TP2] if sl_touch else [EV_TP2]
  416|     if tp1_active and tp1_touch:
  417|         return [EV_STOP, EV_TP1] if sl_touch else [EV_TP1]
  418|     return [EV_STOP] if sl_touch else [EV_STAY]

### research.oracle.multi_tp_walk:_apply_policy  (src/research/oracle/multi_tp_walk.py:548-556)
  548| def _apply_policy(policy, current_stop, entry, is_long, initial_stop, tp1, tp2,
  549|                   risk, atr, reached_tp1, bars_elapsed, mfe, mae) -> float:
  550|     """Build the policy's view of the trade and clamp its answer to a tightening."""
  551|     st = StopState(
  552|         entry=entry, is_long=is_long, initial_stop=float(initial_stop),
  553|         tp1=tp1, tp2=tp2, risk=risk, atr=float(atr) if atr else 0.0,
  554|         reached_tp1=reached_tp1, bars_elapsed=bars_elapsed, mfe=mfe, mae=mae,
  555|     )
  556|     return tighten_only(current_stop, policy.stop_for_bar(st, current_stop), is_long)

### research.oracle.stop_policy:tighten_only  (src/research/oracle/stop_policy.py:89-97)
   89| def tighten_only(current: float, proposed: float, is_long: bool) -> float:
   90|     """Clamp a proposed stop so it can only move TOWARD price, never away.
   91| 
   92|     Enforced centrally rather than left to each policy: monotonicity is a property of the
   93|     class, and a policy bug must not be able to widen risk mid-trade.
   94|     """
   95|     if proposed is None or not math.isfinite(proposed):
   96|         return current
   97|     return max(current, proposed) if is_long else min(current, proposed)
TRIVIAL (omitted, <= 4 lines): _sl_for

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3], ?.stop_for_bar[6], _rec, research.oracle.stop_policy.StopState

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



============================== PACKET B-0422 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0422 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.trading.entry] (authority: src/semantics/trading/entry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-04 entry. resting_order is the contract value. approval_bar_legacy is recorded.
  [semantics.trading.plan] (authority: src/semantics/trading/plan.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TradePlan. A composition of a thesis, an entry, a stop and targets. Not a new concept id.
  - I-11: no invalidation or no stop raises. An inverted stop is no plan (None).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _concept_for -> check_trade_plans [i] -> engine_trades -> check_positions [i] -> legacy_entry -> _pid -> resting_entry -> trade_plan
- Called from: semantics.integration.checks:check_thesis_lifecycle, semantics.integration.checks:run_checks

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:check_trade_plans  (src/semantics/integration/checks.py:344-389)
  344| def check_trade_plans(ctx: CheckContext) -> list[Row]:
  345|     rows = []
  346|     entry_div = attribute(ctx.concepts, "TRS-04", "setup.entry_semantics")
  347|     tp1_multiples = sorted({float(_cfg(f"crt_engine.tp1_atr_multiplier_{k}"))
  348|                             for k in ("liq_sweep", "pullback", "breakout", "reversal")})
  349|     tp2_multiple = float(_cfg("crt_engine.tp2_atr_multiplier"))
  350|     buffer_atr = float(_cfg("crt_engine.sl_atr_buffer"))
  351|     trades = engine_trades(ctx)
  352|     if not trades:
  353|         return [Row("C5", cid, None, NOT_CHECKABLE, None, None, "the engine opened no trade on this corpus")
  354|                 for cid in ("TRS-04", "TRS-05", "TRS-06")]
  355|     for tid, slot in trades.items():
  356|         rec = slot["open"]
  357|         t, facts = rec["after"]["trade"], rec["after"]
  358|         idx = rec["bar"]
  359|         entry, sl = t["entry_price"], t["sl_price"]
  360|         risk = abs(entry - sl)
  361|         retest = ctx.ohlc(facts.get("retest_candle_index"))
  362|         if retest is None:
  363|             rows.append(Row("C5", "TRS-04", idx, NOT_CHECKABLE, entry, None, f"{tid}: retest bar not observed"))
  364|         else:
  365|             rows.append(Row("C5", "TRS-04", idx, AGREE if entry == retest.close else UNEXPLAINED, entry,
  366|                             retest.close, f"{tid}: entry price = retest close"))
  367|             if t.get("open_candle_index") != retest.index:
  368|                 rows.append(Row("C5", "TRS-04", idx, EXPECTED_DIVERGENCE, t.get("open_candle_index"),
  369|                                 retest.index, f"{tid}: booked on a later bar than the retest", entry_div))
  370|         disp = facts.get("displacement_candle") or rec["before"].get("displacement_candle")
  371|         atr = facts.get("atr")
  372|         if disp is None or atr is None:
  373|             rows.append(Row("C5", "TRS-05", idx, NOT_CHECKABLE, sl, None, f"{tid}: displacement candle not observed"))
  374|         else:
  375|             want = (disp["low"] - buffer_atr * atr) if t["direction"] == "LONG" else (disp["high"] + buffer_atr * atr)
  376|             same = abs(want - sl) <= 1e-9 * max(1.0, abs(sl))
  377|             rows.append(Row("C5", "TRS-05", idx, AGREE if same else UNEXPLAINED, sl, want,
  378|                             f"{tid}: displacement extreme -/+ {buffer_atr} x ATR (ATR at the open bar)"))
  379|         if risk <= 0:
  380|             rows.append(Row("C5", "TRS-06", idx, UNEXPLAINED, risk, None, f"{tid}: zero risk distance"))
  381|             continue
  382|         r1 = abs(t["tp1_price"] - entry) / risk
  383|         r2 = abs(t["tp2_price"] - entry) / risk
  384|         ok1 = any(abs(r1 - m) <= 1e-9 for m in tp1_multiples)
  385|         rows.append(Row("C5", "TRS-06", idx, AGREE if ok1 else UNEXPLAINED, round(r1, 9), tp1_multiples,
  386|                         f"{tid}: target 1 multiple of R"))
  387|         rows.append(Row("C5", "TRS-06", idx, AGREE if abs(r2 - tp2_multiple) <= 1e-9 else UNEXPLAINED,
  388|                         round(r2, 9), tp2_multiple, f"{tid}: target 2 multiple of R (fixed_r)"))
  389|     return rows

### semantics.integration.checks:engine_trades  (src/semantics/integration/checks.py:331-341)
  331| def engine_trades(ctx: CheckContext) -> dict:
  332|     """trade id -> {open: first record with it, last: last record with it, close: record where it ended}."""
  333|     trades: dict = {}
  334|     for rec in ctx.bars:
  335|         t = rec["after"].get("trade")
  336|         if t and t.get("id"):
  337|             slot = trades.setdefault(t["id"], {"open": rec, "last": rec, "close": None})
  338|             slot["last"] = rec
  339|             if t.get("status") not in ("PENDING", "OPEN", "TP1") and slot["close"] is None:
  340|                 slot["close"] = rec
  341|     return trades

### semantics.integration.checks:check_positions  (src/semantics/integration/checks.py:397-455)
  397| def check_positions(ctx: CheckContext, setups: Iterable[Setup]) -> list[Row]:
  398|     from semantics.execution.fill import fill
  399|     from semantics.execution.portfolio import admit
  400|     from semantics.execution.position import exit_rule, exit_schedule, replay_position
  401|     from semantics.execution.size import position_size
  402|     from semantics.trading.entry import legacy_entry, resting_entry
  403|     from semantics.trading.plan import trade_plan
  404|     from semantics.trading.stop import Stop
  405|     from semantics.trading.target import Target
  406| 
  407|     by_disp = {s.disp_bar: s for s in setups}
  408|     rows = []
  409|     trades = engine_trades(ctx)
  410|     if not trades:
  411|         return [Row("C6", cid, None, NOT_CHECKABLE, None, None, "the engine opened no trade on this corpus")
  412|                 for cid in ("DEX-05", "DEX-06", "DEX-07")]
  413|     for tid, slot in trades.items():
  414|         rec, t = slot["open"], slot["open"]["after"]["trade"]
  415|         facts = rec["after"]
  416|         open_idx = t.get("open_candle_index") or rec["bar"]
  417|         setup = by_disp.get(facts.get("displacement_candle_index"))
  418|         retest = ctx.ohlc(facts.get("retest_candle_index"))
  419|         if setup is None or setup.thesis is None or retest is None:
  420|             rows.append(Row("C6", "DEX-05", open_idx, NOT_CHECKABLE, tid, None, "no contract thesis or retest bar"))
  421|             continue
  422|         semantics_ = str(_cfg("setup.entry_semantics"))
  423|         entry = (legacy_entry(retest, approval_bar=open_idx) if semantics_ == "approval_bar_legacy"
  424|                  else resting_entry(retest))
  425|         stop = Stop("TRS-05", "engine", entry.available_at, float(t["sl_price"]), "engine", 0.0)
  426|         targets = [Target("TRS-06", "engine", entry.available_at, float(t["tp1_price"]), 1, 0.0),
  427|                    Target("TRS-06", "engine", entry.available_at, float(t["tp2_price"]), 2, 0.0)]
  428|         plan = trade_plan(setup.thesis, entry, stop, targets)
  429|         if plan is None:
  430|             rows.append(Row("C6", "DEX-05", open_idx, UNEXPLAINED, tid, None, "contract refuses the engine plan"))
  431|             continue
  432|         size = position_size(plan, risk_fraction=0.01, equity=1.0, equity_basis="initial_capital")
  433|         done = fill(plan.entry, admit(size, [], max_concurrent_positions=1, max_open_risk=1.0, bar=plan.available_at))
  434|         rule = exit_rule("close_on_origin" if active_config_value("crt_engine.displacement_origin_kill_enabled") is True
  435|                          else "hold", plan_bar=plan.available_at,
  436|                          precedence=str(_cfg("crt_engine.displacement_origin_kill_precedence")))
  437|         future = [to_bar(r["candle"], r["bar"]) for r in ctx.bars if r["bar"] > done.bar]
  438|         position = replay_position(plan, done, exit_schedule(0.5, 0.5, plan_bar=plan.available_at), rule,
  439|                                    future, origin_price=t.get("displacement_origin"))
  440|         close = slot["close"]
  441|         if close is None:
  442|             engine_exit, engine_bar = None, None
  443|         else:
  444|             status = close["after"]["trade"]["status"]
  445|             engine_exit = _ENGINE_EXIT.get(status)
  446|             if status == "STOPPED":
  447|                 engine_exit = "TRAIL_STOP" if (close["after"]["trade"].get("partial_pnl") or 0) != 0 else "STOP"
  448|             engine_bar = close["bar"]
  449|         contract_exit = position.exit_reason.value if position.exit_reason else None
  450|         same = (engine_exit, engine_bar) == (contract_exit, position.exit_bar)
  451|         rows.append(Row("C6", "DEX-05", open_idx, AGREE if same else UNEXPLAINED,
  452|                         {"exit": engine_exit, "bar": engine_bar},
  453|                         {"exit": contract_exit, "bar": position.exit_bar},
  454|                         f"{tid}: exit reason and bar under the engine's own settings"))
  455|     return rows

### semantics.trading.entry:legacy_entry  (src/semantics/trading/entry.py:52-61)
   52| def legacy_entry(retest_bar: Bar, approval_bar: int) -> Entry:
   53|     """The retest close booked on a later approval bar. available_at is the approval bar (I-6)."""
   54|     if approval_bar < retest_bar.index:
   55|         raise ValueError(
   56|             f"TRS-04 approval bar {approval_bar} is earlier than the retest bar {retest_bar.index} (I-6)"
   57|         )
   58|     return Entry(
   59|         ENTRY, _pid(APPROVAL_BAR_LEGACY), approval_bar, float(retest_bar.close),
   60|         approval_bar, APPROVAL_BAR_LEGACY, LEGACY_DIVERGENCE,
   61|     )

### semantics.trading.entry:resting_entry  (src/semantics/trading/entry.py:36-49)
   36| def resting_entry(retest_bar: Bar, event: Optional[MarketEvent] = None) -> Entry:
   37|     """Price and bar are the MKT-E09 retest bar's close. There is no MKT-E09 constructor;
   38|     the bar is the input. A supplied event must be that concept on that bar."""
   39|     if event is not None:
   40|         if event.concept_id != RETEST_TOUCH:
   41|             raise ValueError(f"TRS-04 resting_order expects {RETEST_TOUCH}, got {event.concept_id}")
   42|         if event.bar != retest_bar.index:
   43|             raise ValueError(
   44|                 f"TRS-04 retest event bar {event.bar} does not match the retest bar {retest_bar.index}"
   45|             )
   46|     return Entry(
   47|         ENTRY, _pid(RESTING_ORDER), retest_bar.index, float(retest_bar.close),
   48|         retest_bar.index, RESTING_ORDER, None,
   49|     )

### semantics.trading.plan:trade_plan  (src/semantics/trading/plan.py:41-66)
   41| def trade_plan(
   42|     thesis: Thesis,
   43|     entry: Entry,
   44|     stop: Optional[Stop],
   45|     targets: Sequence[Target] = (),
   46|     objective: Optional[Objective] = None,
   47| ) -> Optional[TradePlan]:
   48|     """None when the stop is on the wrong side of entry, including equality."""
   49|     if thesis.invalidation is None or stop is None:
   50|         raise ValueError("I-11: a TradePlan requires a thesis invalidation and a stop")
   51|     if thesis.direction is Bias.LONG and stop.price >= entry.price:
   52|         return None
   53|     if thesis.direction is Bias.SHORT and stop.price <= entry.price:
   54|         return None
   55|     if thesis.direction not in (Bias.LONG, Bias.SHORT):
   56|         raise ValueError(f"TradePlan direction {thesis.direction!r} is not LONG or SHORT")
   57|     available = max(
   58|         thesis.available_at, entry.available_at, stop.available_at,
   59|         *(target.available_at for target in targets),
   60|     )
   61|     if objective is not None:
   62|         available = max(available, objective.available_at)
   63|     return TradePlan(
   64|         thesis.concept_id, thesis.parameterization_id, available,
   65|         thesis, entry, stop, tuple(targets), objective,
   66|     )
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:attribute  src/semantics/integration/checks.py:83  `def attribute(concepts: dict, concept_id: str, surface_prefix: str) -> str:`  - The recorded divergence a disagreement is attributed to. Raises if it is not recorded.
- semantics.integration.checks:_cfg  src/semantics/integration/checks.py:91  `def _cfg(ref: str) -> Any:`
- semantics.execution.size:position_size  src/semantics/execution/size.py:41  `def position_size(`  - None when R is 0. equity is realised equity as of the plan bar (never open P&L).
- semantics.execution.fill:fill  src/semantics/execution/fill.py:31  `def fill(entry: Entry, admission: Admission) -> Optional[Fill]:`  - None when the plan was FILTERED. Never earlier than the entry or the admission (I-6).
- semantics.execution.portfolio:admit  src/semantics/execution/portfolio.py:36  `def admit(`  - `open_positions` are the sizes of the positions open at `bar`'s close.
- semantics.execution.position:exit_rule  src/semantics/execution/position.py:135  `def exit_rule(on_invalidation: str, *, plan_bar: int, ttl_bars: Optional[int] = None,`
- semantics.registry:active_config_value  src/semantics/registry.py:160  `def active_config_value(ref: str) -> Any:`  - Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
- semantics.integration.checks:to_bar  src/semantics/integration/checks.py:76  `def to_bar(candle: Optional[dict], index: Optional[int] = None) -> Optional[OhlcBar]:`
- semantics.execution.position:replay_position  src/semantics/execution/position.py:191  `def replay_position(`  - bar_replay of one position. `future_bars` are the bars strictly after the fill bar.
- semantics.execution.position:exit_schedule  src/semantics/execution/position.py:121  `def exit_schedule(partial_fraction: float, trail_fraction: float, *, plan_bar: int,`
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): _concept_for, _pid

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.ohlc[2], semantics.trading.stop.Stop, semantics.trading.target.Target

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


============================== PACKET B-0423 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0423 (tier B) - root semantics.integration.checks:_cmp_liquidity_sweep
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cmp_liquidity_sweep -> _e01_sides -> _why_slot_fired -> LevelLifecycle.status_before [i] -> _verdict -> attribute -> _why_contract_fired -> _slot_rule
- Called from: semantics.integration.checks:_cmp_position, semantics.integration.checks:_cmp_sweep_detected, semantics.integration.checks:_cmp_two_sided, semantics.integration.checks:check_thesis_lifecycle, semantics.integration.checks:check_trade_plans

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:_cmp_liquidity_sweep  (src/semantics/integration/checks.py:605-624)
  605| def _cmp_liquidity_sweep(ctx, cs, i, bar, key, cid, slot):
  606|     v = int(slot[key])
  607|     encoded = {1: UPPER, -1: LOWER}.get(v)
  608|     hits = _e01_sides(cs, i)
  609|     if encoded is None and not hits:
  610|         return []
  611|     rows = []
  612|     if encoded is not None:
  613|         if encoded in hits:
  614|             rows.append(_row(cid, bar, AGREE, key, v, sorted(hits)))
  615|         else:
  616|             note, ref = _why_slot_fired(cs, i, encoded)
  617|             verdict, dref = _verdict(ctx, cid, ref)
  618|             rows.append(_row(cid, bar, verdict, key, v, sorted(hits), note, dref))
  619|     for side, swept in hits.items():
  620|         if side != encoded:
  621|             note, ref = _why_contract_fired(cs, i, side, swept, encoded, hits)
  622|             verdict, dref = _verdict(ctx, cid, ref)
  623|             rows.append(_row(cid, bar, verdict, key, v, side, note, dref))
  624|     return rows

### semantics.integration.checks:_why_slot_fired  (src/semantics/integration/checks.py:561-574)
  561| def _why_slot_fired(cs: _Contract, i: int, side: str) -> tuple[str, Optional[str]]:
  562|     """Mechanism when the slot fires on `side` and the contract has no MKT-E01 there.
  563|     Returns (note, recorded-divergence prefix or None)."""
  564|     j = cs.latest[side][i]
  565|     if j is None:
  566|         return NOTE_OTHER, None
  567|     status = cs.life.status_before(j, i)
  568|     if status is LevelStatus.SWEPT:
  569|         return NOTE_SWEPT, None
  570|     if status is LevelStatus.BROKEN:
  571|         return NOTE_BROKEN, None
  572|     if cs.bars[i].close == cs.life.levels[j].price:
  573|         return NOTE_TIE, "FM-058 tie"
  574|     return NOTE_OTHER, None

### semantics.market.events:LevelLifecycle.status_before  (src/semantics/market/events.py:187-193)
  187|     def status_before(self, j: int, i: int) -> Optional[LevelStatus]:
  188|         """Status of levels[j] going into bar i, i.e. before bar i's own transition (None = not
  189|         available on bar i; same availability rule as the walk: available_at <= i)."""
  190|         if self.levels[j].available_at > i:
  191|             return None
  192|         end = self.ended[j]
  193|         return LevelStatus.ACTIVE if end is None or end[1] >= i else end[0]

### semantics.integration.checks:attribute  (src/semantics/integration/checks.py:83-88)
   83| def attribute(concepts: dict, concept_id: str, surface_prefix: str) -> str:
   84|     """The recorded divergence a disagreement is attributed to. Raises if it is not recorded."""
   85|     for item in (concepts.get(concept_id) or {}).get("divergences") or []:
   86|         if isinstance(item, dict) and str(item.get("surface", "")).startswith(surface_prefix):
   87|             return f"{concept_id} {item['surface']}"
   88|     raise KeyError(f"no recorded divergence on {concept_id} starting with {surface_prefix!r}")

### semantics.integration.checks:_why_contract_fired  (src/semantics/integration/checks.py:587-598)
  587| def _why_contract_fired(cs: _Contract, i: int, side: str, swept: list, encoded: Optional[str],
  588|                         hits: dict) -> tuple[str, Optional[str]]:
  589|     """Mechanism when the contract has a MKT-E01 event on `side` and the slot does not encode it.
  590|     Two-sided ONLY when the contract itself has events on both sides; the slot's own rule firing
  591|     on the other side is not enough (that was the 2026-10-03 mislabel, corrected)."""
  592|     if encoded is not None and encoded != side and encoded in hits:
  593|         return NOTE_TWO_SIDED, E01_TWO_SIDED
  594|     if encoded is not None and encoded != side and _slot_rule(cs, i, side):
  595|         return NOTE_PRECEDENCE, None
  596|     if all(j != cs.latest[side][i] for j in swept):
  597|         return NOTE_OLDER, None
  598|     return NOTE_OTHER, None

### semantics.integration.checks:_slot_rule  (src/semantics/integration/checks.py:577-584)
  577| def _slot_rule(cs: _Contract, i: int, side: str) -> bool:
  578|     """Whether the slot's own rule (pierce, close not beyond, latest level) holds on `side` — used
  579|     only to name a mechanism, never as the contract side."""
  580|     j = cs.latest[side][i]
  581|     if j is None:
  582|         return False
  583|     lvl, bar = cs.life.levels[j], cs.bars[i]
  584|     return gp.pierce(bar, lvl.price, lvl.side) and not gp.beyond(bar, lvl.price, lvl.side)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:_row  src/semantics/integration/checks.py:552  `def _row(cid: str, bar, verdict: str, key: str, value, contract, note: str = "", ref=None) -> Row:`
- semantics.geometry:pierce  src/semantics/geometry.py:28  `def pierce(bar: Bar, level: float, side: Side) -> bool:`  - GP-01.
- semantics.geometry:beyond  src/semantics/geometry.py:33  `def beyond(bar: Bar, level: float, side: Side) -> bool:`  - GP-02 (strict).
TRIVIAL (omitted, <= 4 lines): _e01_sides, _verdict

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


============================== PACKET B-0424 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0424 (tier B) - root semantics.integration.checks:_cmp_position
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cmp_position -> _cmp_formation [i] -> _cmp_every_bar [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:_cmp_position  (src/semantics/integration/checks.py:672-681)
  672| def _cmp_position(ctx, cs, i, bar, key, cid, slot):
  673|     v, want = int(slot[key]), cs.position[i]
  674|     if want is None:
  675|         if v == 0:
  676|             return [_row(cid, bar, EXPECTED_DIVERGENCE, key, v, None, "no swing reference yet; the slot writes 0",
  677|                          attribute(ctx.concepts, cid, "FM-057"))]
  678|         return [_row(cid, bar, UNEXPLAINED, key, v, None, "slot is non-zero with no swing reference")]
  679|     if v == int(want):
  680|         return [] if want == 0 else [_row(cid, bar, AGREE, key, v, want.name)]
  681|     return [_row(cid, bar, UNEXPLAINED, key, v, want.name, "structural position differs")]

### semantics.integration.checks:_cmp_formation  (src/semantics/integration/checks.py:696-702)
  696| def _cmp_formation(side: str):
  697|     def cmp(ctx, cs, i, bar, key, cid, slot):
  698|         v, want = bool(slot[key]), i in cs.formed[side]
  699|         if v == want:
  700|             return [_row(cid, bar, AGREE, key, int(v), True, f"{side} swing level becomes available")] if v else []
  701|         return [_row(cid, bar, UNEXPLAINED, key, int(v), want, f"{side} swing level formation differs")]
  702|     return cmp

### semantics.integration.checks:_cmp_every_bar  (src/semantics/integration/checks.py:718-725)
  718| def _cmp_every_bar(series: str, what: str):
  719|     """For conditions defined on every bar: disagreements per bar, agreement counted (see C7 header)."""
  720|     def cmp(ctx, cs, i, bar, key, cid, slot):
  721|         v, want = int(slot[key]), getattr(cs, series)[i]
  722|         if want is not None and v == int(want):
  723|             return [("agree", cid, key)]
  724|         return [_row(cid, bar, UNEXPLAINED, key, v, want, f"{what} differs")]
  725|     return cmp
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:_row  src/semantics/integration/checks.py:552  `def _row(cid: str, bar, verdict: str, key: str, value, contract, note: str = "", ref=None) -> Row:`
- semantics.integration.checks:attribute  src/semantics/integration/checks.py:83  `def attribute(concepts: dict, concept_id: str, surface_prefix: str) -> str:`  - The recorded divergence a disagreement is attributed to. Raises if it is not recorded.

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


============================== PACKET B-0425 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0425 (tier B) - root semantics.integration.checks:_cmp_against_momentum
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.conditions] (authority: src/semantics/market/conditions.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market CONDITIONS: per-bar truths that persist until a defined market change.
  - MKT-C01 structural_position = FM-057 break_of_structure (what that slot actually measures) MKT-C03 momentum_bias = FM-054 trend_bias (EMA momentum sign, not structure) MKT-C04 two_sided_sweep{k,W} = MKT-E01 events of both sides within W (contract v2; the double_sweep slot's FM-060 rule is a recorded divergence) MKT-C06 session{basis} = FM-052 session (clock declared via basis) MKT-C07 break_against_momentum = FM-083 change_of_character (its documented meaning)
  - MKT-C02 structural_trend is PROPOSED and not implemented (I-18). Absence: a bar with no confirmed reference has value None, never 0 (I-7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cmp_against_momentum -> break_against_momentum -> _row
- Called from: semantics.integration.checks:_cmp_every_bar, semantics.integration.checks:_cmp_formation, semantics.integration.checks:_cmp_liquidity_sweep, semantics.integration.checks:_cmp_pierce, semantics.integration.checks:_cmp_position

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:_cmp_against_momentum  (src/semantics/integration/checks.py:684-693)
  684| def _cmp_against_momentum(ctx, cs, i, bar, key, cid, slot):
  685|     from semantics.market.conditions import break_against_momentum
  686| 
  687|     v = int(slot[key])
  688|     want = break_against_momentum(cs.position[i], cs.momentum[i])
  689|     if want is None:
  690|         return [] if v == 0 else [_row(cid, bar, UNEXPLAINED, key, v, None, "slot is non-zero with an undefined input")]
  691|     if v == want:
  692|         return [_row(cid, bar, AGREE, key, v, want)] if v else []
  693|     return [_row(cid, bar, UNEXPLAINED, key, v, want, "break against momentum differs")]

### semantics.market.conditions:break_against_momentum  (src/semantics/market/conditions.py:174-182)
  174| def break_against_momentum(position: Optional[StructuralPosition], momentum_bias: Optional[int]) -> Optional[int]:
  175|     """FM-083 meaning: a non-INSIDE structural position whose sign opposes momentum_bias.
  176| 
  177|     Delegates to `features.smc.choch.change_of_character`. This is NOT the conventional CHoCH;
  178|     MKT-E03 `choch` stays PROPOSED with no representation (I-18).
  179|     """
  180|     if position is None or momentum_bias is None:
  181|         return None
  182|     return int(change_of_character(float(position), float(momentum_bias)))
STUBS (callees outside this flow - signature + first docstring line only)
- features.smc.choch:change_of_character  src/features/smc/choch.py:20  `def change_of_character(break_of_structure: float, trend_bias: float) -> float:`  - Signed {-1, 0, +1}: the direction of a genuine character change, or 0.0 when there is
TRIVIAL (omitted, <= 4 lines): _row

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


============================== PACKET B-0426 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0426 (tier B) - root semantics.integration.checks:_cmp_pierce
- Intended behaviour (spec):
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cmp_pierce -> level_pierce
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:_cmp_pierce  (src/semantics/integration/checks.py:705-715)
  705| def _cmp_pierce(side: str):
  706|     from semantics.market.events import level_pierce
  707| 
  708|     def cmp(ctx, cs, i, bar, key, cid, slot):
  709|         v = bool(slot[key])
  710|         j = cs.latest[side][i]
  711|         want = j is not None and level_pierce(cs.bars[i], cs.life.levels[j]) is not None
  712|         if v == want:
  713|             return [_row(cid, bar, AGREE, key, int(v), True, f"pierce of the last {side} swing level")] if v else []
  714|         return [_row(cid, bar, UNEXPLAINED, key, int(v), want, f"pierce of the last {side} swing level differs")]
  715|     return cmp

### semantics.market.events:level_pierce  (src/semantics/market/events.py:75-80)
   75| def level_pierce(bar: Bar, level: Level) -> Optional[MarketEvent]:
   76|     """MKT-E08. Pierce without any close condition."""
   77|     if level.side is None or level.available_at > bar.index or not gp.pierce(bar, level.price, level.side):
   78|         return None
   79|     pid = parameterization_id(LEVEL_PIERCE, {"founding": level.founding}, ("founding",))
   80|     return MarketEvent(LEVEL_PIERCE, bar.index, bar.index, pid, level.side, None, level.founding, level.price)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:_row  src/semantics/integration/checks.py:552  `def _row(cid: str, bar, verdict: str, key: str, value, contract, note: str = "", ref=None) -> Row:`
- semantics.geometry:pierce  src/semantics/geometry.py:28  `def pierce(bar: Bar, level: float, side: Side) -> bool:`  - GP-01.
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.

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


============================== PACKET B-0427 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0427 (tier B) - root semantics.integration.checks:run_checks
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
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
  [semantics.market.levels] (authority: src/semantics/market/levels.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-L01 liquidity_level and MKT-L02 derived_level.
  - A LEVEL is a price the market defined. It never carries a role (objective / stop): roles are Trading-layer bindings onto a level (I-10).
  [semantics.types] (authority: src/semantics/types.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Closed vocabularies of the meaning plane (SEMANTIC_OS_V2_MEANING_PLANE.md §3, §7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_checks -> check_terminations -> check_sweeps -> _range_edges -> range_levels -> sweep -> pierce_and_reject -> implied_bias_of_sweep
- Called from: scripts.governance.semantic_os_integration:main, semantics.integration.checks:_contract_thesis, semantics.market.events:level_lifecycle, semantics.market.levels:prior_day_levels, semantics.market.levels:structural_range_levels
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.checks:run_checks  (src/semantics/integration/checks.py:786-795)
  786| def run_checks(ctx: CheckContext, shards: dict) -> list[Row]:
  787|     rows = check_terminations(ctx)
  788|     rows += check_sweeps(ctx)
  789|     disp_rows, setups = check_displacements(ctx)
  790|     rows += disp_rows
  791|     rows += check_thesis_lifecycle(ctx, setups)
  792|     rows += check_trade_plans(ctx)
  793|     rows += check_positions(ctx, setups)
  794|     rows += check_feature_slots(ctx, shards)
  795|     return rows

### semantics.integration.checks:check_terminations  (src/semantics/integration/checks.py:110-124)
  110| def check_terminations(ctx: CheckContext) -> list[Row]:
  111|     rows = []
  112|     for ev in ctx.events:
  113|         if ev.get("event") != "RESET":
  114|             continue
  115|         reason = str(ev.get("reason") or "")
  116|         try:
  117|             entry = match_terminal(reason)
  118|         except UnmatchedTerminalReason:
  119|             rows.append(Row("C1", "MKT-P01", ev.get("candle_index"), UNEXPLAINED, reason, None,
  120|                             "RESET reason matches no terminal_reason_map entry (I-3)"))
  121|             continue
  122|         rows.append(Row("C1", "MKT-P01", ev.get("candle_index"), AGREE, reason,
  123|                         f"{entry.get('authority')}/{entry.get('class')}/{entry.get('code')}"))
  124|     return rows

### semantics.integration.checks:check_sweeps  (src/semantics/integration/checks.py:128-166)
  128| def check_sweeps(ctx: CheckContext) -> list[Row]:
  129|     rows = []
  130|     for rec in ctx.bars:
  131|         before, after = rec["before"], rec["after"]
  132|         if before.get("current_state") != "RANGE":
  133|             continue
  134|         idx = rec["bar"]
  135|         se = after.get("sweep_event")
  136|         engine_swept = (se is not None and se.get("candle_index") == idx
  137|                         and after.get("current_state") in ("SWEEP", "SHADOW_PENDING"))
  138|         rng = after.get("active_range") if engine_swept else before.get("active_range")
  139|         if (not engine_swept and before.get("range_clock_id") != after.get("range_clock_id")):
  140|             if _range_edges(before.get("active_range"), idx - 1) is not None:
  141|                 rows.append(Row("C2", "MKT-E01", idx, NOT_CHECKABLE, None, None,
  142|                                 "the range was re-founded on this bar"))
  143|             continue
  144|         edges = _range_edges(rng, idx - 1)
  145|         if edges is None:
  146|             continue
  147|         bar = to_bar(rec["candle"], idx)
  148|         contract = {lvl.side.value: sweep(bar, lvl) for lvl in edges}
  149|         hits = sorted(side for side, ev in contract.items() if ev is not None)
  150|         engine_side = None
  151|         if engine_swept:
  152|             engine_side = "UPPER" if str(se.get("direction")).upper() == "SHORT" else "LOWER"
  153|         if engine_side is None and not hits:
  154|             continue
  155|         if engine_side is not None:
  156|             verdict = AGREE if engine_side in hits else UNEXPLAINED
  157|             note = "" if verdict == AGREE else "engine SWEEP is not GP-04 on the range edge"
  158|             rows.append(Row("C2", "MKT-E01", idx, verdict, engine_side, hits, note))
  159|             for side in hits:
  160|                 if side != engine_side:
  161|                     rows.append(Row("C2", "MKT-E01", idx, UNEXPLAINED, engine_side, side,
  162|                                     "two-sided bar: both edges are GP-04 sweeps; the engine records one side"))
  163|         else:
  164|             rows.append(Row("C2", "MKT-E01", idx, UNEXPLAINED, None, hits,
  165|                             "GP-04 sweep of an ACTIVE range edge while the engine stayed in RANGE"))
  166|     return rows

### semantics.market.levels:range_levels  (src/semantics/market/levels.py:93-104)
   93| def range_levels(h_ref: float, l_ref: float, *, founding: str, formed_at: int, available_at: int,
   94|                  timeframe: str, clock: str) -> tuple[Level, Level]:
   95|     """Upper and lower boundary of a founded range (SEM-011 envelope, parent C1, weekly box …).
   96| 
   97|     The range object itself is built by its existing authority (e.g.
   98|     `config_layer.m15_structural_range.from_child_window`); this only types its two edges.
   99|     """
  100|     pid = parameterization_id(LIQUIDITY_LEVEL, {"founding": founding}, ("founding",))
  101|     return (
  102|         Level(LIQUIDITY_LEVEL, float(h_ref), Side.UPPER, founding, timeframe, clock, formed_at, available_at, pid),
  103|         Level(LIQUIDITY_LEVEL, float(l_ref), Side.LOWER, founding, timeframe, clock, formed_at, available_at, pid),
  104|     )

### semantics.market.events:sweep  (src/semantics/market/events.py:61-72)
   61| def sweep(bar: Bar, level: Level) -> Optional[MarketEvent]:
   62|     """MKT-E01. `swept_side` = the level's side; implied bias is the opposite direction."""
   63|     if level.side is None or level.available_at > bar.index:
   64|         return None   # a level not yet knowable cannot be swept (I-6)
   65|     if level.status is not LevelStatus.ACTIVE:
   66|         return None   # MKT-E01 rule: only an ACTIVE level can be swept
   67|     if not gp.pierce_and_reject(bar, level.price, level.side):
   68|         return None
   69|     pid = parameterization_id(SWEEP, {"founding": level.founding, "tie": "strict"}, ("founding", "tie"))
   70|     extreme = float(bar.high) if level.side is Side.UPPER else float(bar.low)
   71|     return MarketEvent(SWEEP, bar.index, bar.index, pid, level.side, implied_bias_of_sweep(level.side),
   72|                        level.founding, level.price, extreme)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.checks:check_displacements  src/semantics/integration/checks.py:201  `def check_displacements(ctx: CheckContext) -> tuple[list[Row], list[Setup]]:`
- semantics.integration.checks:check_thesis_lifecycle  src/semantics/integration/checks.py:254  `def check_thesis_lifecycle(ctx: CheckContext, setups: Iterable[Setup]) -> list[Row]:`  - Per setup, walk the bars after the displacement until the engine or the contract ends it.
- semantics.integration.checks:check_trade_plans  src/semantics/integration/checks.py:344  `def check_trade_plans(ctx: CheckContext) -> list[Row]:`
- semantics.integration.checks:check_positions  src/semantics/integration/checks.py:397  `def check_positions(ctx: CheckContext, setups: Iterable[Setup]) -> list[Row]:`
- semantics.integration.checks:check_feature_slots  src/semantics/integration/checks.py:744  `def check_feature_slots(ctx: CheckContext, shards: dict) -> list[Row]:`
- semantics.registry:match_terminal  src/semantics/registry.py:118  `def match_terminal(reason: str, entries: Optional[Sequence[Mapping[str, Any]]] = None) -> dict:`  - Longest matching entry. Exact wins a tie of equal length. Unmatched raises.
- semantics.integration.checks:to_bar  src/semantics/integration/checks.py:76  `def to_bar(candle: Optional[dict], index: Optional[int] = None) -> Optional[OhlcBar]:`
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
TRIVIAL (omitted, <= 4 lines): _range_edges, pierce_and_reject, implied_bias_of_sweep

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


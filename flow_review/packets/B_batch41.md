
============================== PACKET B-0353 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0353 (tier B) - root research.sujan_crt.__main__:main
- Intended behaviour (spec):
  [research.mc_kit] (authority: src/research/mc_kit/stats.py module docstring)
  - trade_stats returns {n, gross_mean, net_mean, win_rate, pf} from y_R_gross / y_R_net rows and replaces byte-identical copies in the sujan_crt and mother_range drivers.
  - arm_cells replaces computationally identical agree/disagree cell bodies (same four statistics per side, same null/zero handling), proven equal by a parity floor.
  - sign() is the shared >/</0/None classifier used by the asymmetry, magnitude and mother_range contracts.
  [research.sujan_crt.driver] (authority: src/research/sujan_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-SUJAN-XAUUSD-M15-V1 driver. Bindings frozen in the sealed instance.
  - PRIMARY admission is SEM-031 R4 (nested vetoes). SEM-023 score is diagnostic. F-083: split, embargo, purge, and controls are executed here, not merely declared.
  [research.sujan_crt.geometry] (authority: src/research/sujan_crt/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 primitives: calendar parents, SP-001 sweep, SP-002 displacement, return, RR.
  - No CRT engine. No ParentCRT C1/C2/C3. No visual_crt. Thresholds live on VetoParams (docs/research/sujan_veto_chain_object.md). No silent defaults.
  [research.sujan_crt.score] (authority: src/research/sujan_crt/score.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-023 comparison arm. Never admits or rejects a SEM-031 candidate.
  - Weights are the registered Score B cartoon (15+15+20+15+10+10+10+5 = 100). An unevaluable component returns None (UNDEFINED), never a silent 0.
  [research.sujan_crt.vetoes] (authority: src/research/sujan_crt/vetoes.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 nested veto chain. Conjunction is admission. SEM-023 never gates.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): body_bias -> _state [i] -> _thresholds -> alignment_score [i] -> _signal [i] -> parse_ts_iso19 -> _walk [i] -> _row [i]
- Called from: research.sujan_crt.driver:run, research.sujan_crt.vetoes:detect_funnel_entries
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.geometry:body_bias  (src/research/sujan_crt/geometry.py:76-81)
   76| def body_bias(bar: Bar) -> str:
   77|     if bar.close > bar.open:
   78|         return "long"
   79|     if bar.close < bar.open:
   80|         return "short"
   81|     return "none"

### research.sujan_crt.vetoes:_thresholds  (src/research/sujan_crt/vetoes.py:51-56)
   51| def _thresholds(params: VetoParams) -> HTFStateThresholds:
   52|     return HTFStateThresholds(
   53|         expansion_min_range_ratio=params.expansion_min_range_ratio,
   54|         accumulation_max_range_ratio=params.accumulation_max_range_ratio,
   55|         distribution_min_range_ratio=params.distribution_min_range_ratio,
   56|     )

### research.sujan_crt.score:alignment_score  (src/research/sujan_crt/score.py:20-45)
   20| def alignment_score(
   21|     *,
   22|     monthly_aligned: bool | None,
   23|     weekly_aligned: bool | None,
   24|     daily_objective_clear: bool | None,
   25|     htf_location: bool | None,
   26|     liquidity_sweep: bool | None,
   27|     rejection_block: bool | None,
   28|     displacement: bool | None,
   29|     bos_choch: bool | None,
   30| ) -> int | None:
   31|     if sum(WEIGHTS.values()) != 100:
   32|         raise RuntimeError("SEM-023 weights must sum to 100")
   33|     values = {
   34|         "monthly_aligned": monthly_aligned,
   35|         "weekly_aligned": weekly_aligned,
   36|         "daily_objective_clear": daily_objective_clear,
   37|         "htf_location": htf_location,
   38|         "liquidity_sweep": liquidity_sweep,
   39|         "rejection_block": rejection_block,
   40|         "displacement": displacement,
   41|         "bos_choch": bos_choch,
   42|     }
   43|     if any(v is None for v in values.values()):
   44|         return None
   45|     return sum(WEIGHTS[k] * (1 if values[k] else 0) for k in WEIGHTS)

### research.sujan_crt.driver:_signal  (src/research/sujan_crt/driver.py:59-72)
   59| def _signal(c: SujanCandidate, instrument: str) -> Signal:
   60|     risk = abs(c.entry - c.stop)
   61|     reward = abs(c.target - c.entry)
   62|     return Signal(
   63|         instrument=instrument,
   64|         timestamp=c.timestamp if isinstance(c.timestamp, datetime) else _parse_ts(str(c.timestamp)),
   65|         entry_index=c.entry_index,
   66|         direction=c.direction,
   67|         entry=c.entry,
   68|         sl_atr_mult=1.0,
   69|         tp_atr_mult=(reward / risk) if risk else 1.0,
   70|         atr=risk,
   71|         meta={"sem_id": SEM_ID, "contract_id": CONTRACT_ID, "max_rung": c.max_rung},
   72|     )

### research.mc_kit.bars:parse_ts_iso19  (src/research/mc_kit/bars.py:29-36)
   29| def parse_ts_iso19(raw: str) -> datetime:
   30|     """`"2026-01-01T00:00:00..."` or `"2026-01-01 00:00:00..."` -> the first 19 chars, ISO-parsed.
   31| 
   32|     Identical to every replaced `_parse_ts`: strip, swap a `T` separator for a space, then parse
   33|     only the first 19 characters (drops sub-second precision the sources never carry).
   34|     """
   35|     s = raw.strip().replace("T", " ")
   36|     return datetime.fromisoformat(s[:19])

### research.sujan_crt.driver:_row  (src/research/sujan_crt/driver.py:102-129)
  102| def _row(c: SujanCandidate, out: Any, split: str) -> dict[str, Any]:
  103|     risk = abs(c.entry - c.stop)
  104|     net = _XAU_COST.net_rr(out.rr_achieved, c.entry, risk, exit_kind=_exit_kind(out.outcome),
  105|                            direction=c.direction)
  106|     ts = c.timestamp.isoformat(sep=" ") if isinstance(c.timestamp, datetime) else str(c.timestamp)
  107|     return {
  108|         "split": split,
  109|         "timestamp": ts,
  110|         "entry_index": c.entry_index,
  111|         "direction": c.direction,
  112|         "entry": c.entry,
  113|         "stop": c.stop,
  114|         "target": c.target,
  115|         "risk": risk,
  116|         "rr_structural": c.rr,
  117|         "max_rung": c.max_rung,
  118|         "rungs": list(c.rungs),
  119|         "alignment_score": c.alignment_score,
  120|         "location_kind": c.location_kind,
  121|         "weekly_state": c.weekly_state,
  122|         "daily_state": c.daily_state,
  123|         "romeo_clock": c.romeo_clock,
  124|         "y_R_gross": out.rr_achieved,
  125|         "y_R_net": net,
  126|         "outcome": out.outcome,
  127|         "duration": out.duration_candles,
  128|         "cost_r": risk and (out.rr_achieved - net),
  129|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.htf_state:classify_htf_state  src/config_layer/htf_state.py:88  `def classify_htf_state(`  - Classify `curr` against `prev`. Both must be already-closed parents.
- research.mc_kit.trade:walk_horizon  src/research/mc_kit/trade.py:23  `def walk_horizon(`  - Forward-walk `sig` over up to `horizon_bars` bars strictly after its entry; `None` if none
- research.mc_kit.trade:exit_kind  src/research/mc_kit/trade.py:40  `def exit_kind(outcome: str) -> str:`  - `Outcome.outcome` ('TP_HIT'|'SL_HIT'|anything else) -> the 3-value exit-kind vocabulary
TRIVIAL (omitted, <= 4 lines): _state, _walk

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], config_layer.htf_state.HTFStateThresholds, research.contracts.Signal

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


============================== PACKET B-0354 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0354 (tier B) - root research.sujan_crt.__main__:main
- Intended behaviour (spec):
  [research.sujan_crt.geometry] (authority: src/research/sujan_crt/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 primitives: calendar parents, SP-001 sweep, SP-002 displacement, return, RR.
  - No CRT engine. No ParentCRT C1/C2/C3. No visual_crt. Thresholds live on VetoParams (docs/research/sujan_veto_chain_object.md). No silent defaults.
  [research.sujan_crt.vetoes] (authority: src/research/sujan_crt/vetoes.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 nested veto chain. Conjunction is admission. SEM-023 never gates.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detect_parent_sweep -> _sweep_levels [i] -> detect_displacement [i] -> detect_return [i] -> structural_stop [i] -> daily_target [i] -> reward_to_risk [i] -> location_admitted [i]
- Called from: research.sujan_crt.vetoes:detect_funnel_entries
KNOWN (already recorded - do NOT re-report these):
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.geometry:detect_parent_sweep  (src/research/sujan_crt/geometry.py:134-170)
  134| def detect_parent_sweep(
  135|     bar: Bar,
  136|     levels: Sequence[tuple[str, float, int]],
  137| ) -> SweepEvent | None:
  138|     """SP-001 against prior closed-parent levels. Deepest pierce wins."""
  139|     best: SweepEvent | None = None
  140|     best_depth = 0.0
  141|     for kind, price, formed_at in levels:
  142|         if formed_at >= bar.index:
  143|             continue
  144|         if kind.endswith("_high") or kind.endswith("_mid"):
  145|             if kind.endswith("_high") and swept_high(bar.high, bar.close, price):
  146|                 depth = bar.high - price
  147|                 if depth > best_depth or best is None:
  148|                     best_depth = depth
  149|                     best = SweepEvent(
  150|                         direction="short",
  151|                         sweep_price=bar.high,
  152|                         level_price=price,
  153|                         bar_index=bar.index,
  154|                         formed_at_index=formed_at,
  155|                         level_kind=kind,
  156|                     )
  157|         if kind.endswith("_low"):
  158|             if swept_low(bar.low, bar.close, price):
  159|                 depth = price - bar.low
  160|                 if depth > best_depth or best is None:
  161|                     best_depth = depth
  162|                     best = SweepEvent(
  163|                         direction="long",
  164|                         sweep_price=bar.low,
  165|                         level_price=price,
  166|                         bar_index=bar.index,
  167|                         formed_at_index=formed_at,
  168|                         level_kind=kind,
  169|                     )
  170|     return best

### research.sujan_crt.geometry:detect_displacement  (src/research/sujan_crt/geometry.py:173-191)
  173| def detect_displacement(
  174|     bars: Sequence[Bar],
  175|     sweep: SweepEvent,
  176|     max_age: int,
  177| ) -> DisplacementEvent | None:
  178|     is_long = sweep.direction == "long"
  179|     start = sweep.bar_index + 1
  180|     end = min(len(bars), sweep.bar_index + 1 + max_age)
  181|     for i in range(start, end):
  182|         b = bars[i]
  183|         if directional_impulse(b.open, b.close, sweep.sweep_price, is_long=is_long):
  184|             return DisplacementEvent(
  185|                 sweep=sweep,
  186|                 bar_index=b.index,
  187|                 high=b.high,
  188|                 low=b.low,
  189|                 close=b.close,
  190|             )
  191|     return None

### research.sujan_crt.geometry:detect_return  (src/research/sujan_crt/geometry.py:194-206)
  194| def detect_return(
  195|     bars: Sequence[Bar],
  196|     disp: DisplacementEvent,
  197|     max_age: int,
  198| ) -> Bar | None:
  199|     start = disp.bar_index + 1
  200|     end = min(len(bars), disp.bar_index + 1 + max_age)
  201|     for i in range(start, end):
  202|         b = bars[i]
  203|         overlaps = b.low <= disp.high and b.high >= disp.low
  204|         if overlaps:
  205|             return b
  206|     return None

### research.sujan_crt.geometry:location_admitted  (src/research/sujan_crt/geometry.py:228-246)
  228| def location_admitted(
  229|     entry: float,
  230|     levels: Sequence[tuple[str, float, int]],
  231|     *,
  232|     entry_index: int,
  233|     atr: float,
  234|     tolerance_atr: float,
  235| ) -> tuple[bool, str | None]:
  236|     band = tolerance_atr * atr
  237|     best_kind: str | None = None
  238|     best_dist = None
  239|     for kind, price, formed_at in levels:
  240|         if formed_at >= entry_index:
  241|             continue
  242|         dist = abs(entry - price)
  243|         if dist <= band and (best_dist is None or dist < best_dist):
  244|             best_dist = dist
  245|             best_kind = kind
  246|     return best_kind is not None, best_kind
STUBS (callees outside this flow - signature + first docstring line only)
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- structure.predicates:directional_impulse  src/structure/predicates.py:95  `def directional_impulse(`  - The F-074 directional displacement contract (user-authorized 2026-08-13).
TRIVIAL (omitted, <= 4 lines): _sweep_levels, structural_stop, daily_target, reward_to_risk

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


============================== PACKET B-0355 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0355 (tier B) - root research.sujan_crt.vetoes:detect_veto_chain_entries
- Intended behaviour (spec):
  [research.sujan_crt.vetoes] (authority: src/research/sujan_crt/vetoes.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 nested veto chain. Conjunction is admission. SEM-023 never gates.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detect_veto_chain_entries
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.vetoes:detect_veto_chain_entries  (src/research/sujan_crt/vetoes.py:198-205)
  198| def detect_veto_chain_entries(
  199|     bars: Sequence[Bar],
  200|     params: VetoParams,
  201|     atr: Sequence[float],
  202|     calendar=None,
  203| ) -> list[SujanCandidate]:
  204|     """SEM-031 method = R4 only (full nested conjunction)."""
  205|     return [c for c in detect_funnel_entries(bars, params, atr, calendar) if c.max_rung == "R4"]
STUBS (callees outside this flow - signature + first docstring line only)
- research.sujan_crt.vetoes:detect_funnel_entries  src/research/sujan_crt/vetoes.py:76  `def detect_funnel_entries(`  - Nested rungs R0..R4. SEM-023 score is diagnostic and never a rung.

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


============================== PACKET B-0356 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0356 (tier B) - root research.sujan_manipulation.__main__:_detect
- Intended behaviour (spec):
  [research.sujan_manipulation.__main__] (authority: src/research/sujan_manipulation/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-033 Phase-1 CLI. Two modes, deliberately separate.
  - Detect (the original path) — parents must already exist:
  - python -m research.sujan_manipulation detect --corpus data/mt5/XAUUSD_M15.csv --parents confirmed_parents.json
  - Shortlist candidates under the SEM-034 proxy, for you to confirm:
  - python -m research.sujan_manipulation candidates --corpus data/mt5/XAUUSD_M15.csv --top-n 50 --verify-parquet
  [research.sujan_manipulation.driver] (authority: src/research/sujan_manipulation/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SUJAN_MANIPULATION_RESEARCH_PHASE_1 run driver (SEM-033). Research only.
  - Loads a corpus, resolves EXTERNALLY-SUPPLIED parent bulk candles, streams bars through the Phase-1 state machine, and writes the alert stream plus a manifest recording exactly what was measured and what was not.
  - NOT IN THIS FILE, BY SPECIFICATION ---------------------------------- No entry, no stop, no target, no ``forward_walk``, no cost model, no controls, no split, no expectancy, no measurement contract. Phase 1 emits an alert and stops. The alert COUNT is an observation, never a result: nothing here derives a rate, a quality, or an economic reading from it.
  - ``runtime.backtest_v2`` is deliberately not used for loading — the CSV parse is local, matching the isolation idiom every ``src/research/`` program uses.
  [research.sujan_manipulation.parent] (authority: src/research/sujan_manipulation/parent.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The FOUNDING layer for SEM-033 — still incomplete, now with an approved proxy.
  - BULK_CANDLE_SELECTOR = APPROVED_PROXY_UNVALIDATED ------------------------------------------------- A "parent bulk candle" is, on current evidence, a VISUAL CONCEPT: a visually dominant candle that defines a range. The evidence says it is *often* large-bodied and *may* be wick-dominant, and **no approved percentage threshold exists**.
  - Until 2026-08-29 this package shipped NO selector at all and the constant read ``UNRESOLVED``. The human bridge then approved a **mechanical proxy** (drift log Record 6): top-N over the whole corpus by ``candle_range`` and, separately, by ``body_size``. That proxy is SEM-034 and its status is ``UNVALIDATED`` — it has never been agreement-checked against a hand-labelled set, so it shortlists for confirmation and does not define the concept. **UNK-007 stays OPEN.**
  - The charter permits a proxy only when it is bridge-approved, recorded, and still linked to the original; all three hold. What is still forbidden is a SECOND selector appearing here without its own recorded freeze.
  - Two conforming implementations therefore ship:
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _detect -> run -> load_parent_timestamps -> _parse_ts -> ExplicitTimestampSelector.__init__ -> _sha256 -> _alert_record -> _transition_record
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.__main__:_detect  (src/research/sujan_manipulation/__main__.py:34-48)
   34| def _detect(args: argparse.Namespace) -> int:
   35|     report = run(
   36|         Path(args.corpus),
   37|         Path(args.parents),
   38|         instrument=args.instrument,
   39|         preflight=not args.no_preflight,
   40|     )
   41|     write_report(report, Path(args.out))
   42|     print(
   43|         f"object={report['object']} parents={report['parents']['n_supplied']} "
   44|         f"alerts={report['n_alerts']} "
   45|         f"bulk_candle_selector={report['bulk_candle_selector']['status']} "
   46|         f"economic_claims_allowed={report['economic_claims_allowed']}"
   47|     )
   48|     return 0

### research.sujan_manipulation.driver:run  (src/research/sujan_manipulation/driver.py:127-199)
  127| def run(
  128|     corpus: Path,
  129|     parents_path: Path,
  130|     *,
  131|     instrument: str | None = None,
  132|     preflight: bool = True,
  133| ) -> dict[str, Any]:
  134|     """Execute one Phase-1 detection run and return the report."""
  135|     corpus = Path(corpus)
  136|     parents_path = Path(parents_path)
  137|     if preflight:
  138|         validate_dataset(
  139|             str(corpus), instrument=instrument, bar_minutes=BAR_MINUTES, write_report=False
  140|         )
  141| 
  142|     bars = load_bars(corpus)
  143|     if not bars:
  144|         raise ValueError(f"{corpus}: no bars loaded")
  145| 
  146|     timestamps = load_parent_timestamps(parents_path)
  147|     selector = ExplicitTimestampSelector(
  148|         timestamps, source=f"externally supplied: {parents_path.as_posix()}"
  149|     )
  150|     parents: Sequence[ParentBulkCandle] = selector.select(bars)
  151| 
  152|     runner = ManipulationRunner.from_parents(parents)
  153|     events = runner.run(bars)
  154| 
  155|     return {
  156|         "object": OBJECT_ID,
  157|         "sem_id": SEM_ID,
  158|         "phase": 1,
  159|         "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
  160|         "corpus": {
  161|             "path": corpus.as_posix(),
  162|             "sha256": _ssot(corpus).sha256, "dataset_id": _ssot(corpus).dataset_id,
  163|             "n_bars": len(bars),
  164|             "first_timestamp": bars[0].timestamp.isoformat(sep=" "),
  165|             "last_timestamp": bars[-1].timestamp.isoformat(sep=" "),
  166|         },
  167|         "parents": {
  168|             "path": parents_path.as_posix(),
  169|             "sha256": _sha256(parents_path),
  170|             "n_supplied": len(parents),
  171|             "source": selector.source,
  172|             "timestamps": [p.timestamp.isoformat(sep=" ") for p in parents],
  173|         },
  174|         "bulk_candle_selector": {
  175|             "status": BULK_CANDLE_SELECTOR,
  176|             "evidence": list(BULK_CANDLE_EVIDENCE),
  177|             "note": (
  178|                 "No selector ships in this package. Parent bulk candles are supplied "
  179|                 "externally by the human bridge. Resolving this requires a recorded freeze."
  180|             ),
  181|         },
  182|         "predicate": {
  183|             "purge": "SP-001 structure.predicates.swept_high / swept_low (strict both sides)",
  184|             "closes_back_inside": "range_low < close < range_high (literal reading, bridge Record 5)",
  185|             "alternative_reading_preserved": (
  186|                 "SP-001-only (closed back past the purged side) is re-derivable from every "
  187|                 "alert's bar_close / range_high / range_low fields without a re-run."
  188|             ),
  189|             "same_candle": "purge and close-back-inside are properties of ONE later candle",
  190|         },
  191|         "alerts": [_alert_record(e) for e in events],
  192|         "state_trace": [_transition_record(t) for t in runner.trace],
  193|         "n_alerts": len(events),
  194|         "economic_claims_allowed": False,
  195|         "authority": (
  196|             "Detection only. The alert count is an observation, not a result. No entry, "
  197|             "no outcome, no expectancy, no G001, no production authority."
  198|         ),
  199|     }

### research.sujan_manipulation.parent:load_parent_timestamps  (src/research/sujan_manipulation/parent.py:174-200)
  174| def load_parent_timestamps(path: Path) -> list[datetime]:
  175|     """Read an externally-produced parent list.
  176| 
  177|     Accepts a JSON array of timestamp strings, a JSON object with a ``timestamps`` key,
  178|     or a CSV with a ``timestamp`` column. Nothing else — the format is dumb on purpose,
  179|     because the file is the human bridge's chart reading, not a computed artifact.
  180|     """
  181|     if not path.exists():
  182|         raise FileNotFoundError(f"parent bulk-candle list not found: {path}")
  183|     text = path.read_text(encoding="utf-8")
  184|     if path.suffix.lower() == ".csv":
  185|         rows = list(csv.DictReader(text.splitlines()))
  186|         if not rows or "timestamp" not in rows[0]:
  187|             raise ValueError(f"{path}: CSV parent list needs a 'timestamp' column")
  188|         raw = [row["timestamp"] for row in rows]
  189|     else:
  190|         payload = json.loads(text)
  191|         if isinstance(payload, dict):
  192|             payload = payload.get("timestamps")
  193|         if not isinstance(payload, list):
  194|             raise ValueError(
  195|                 f"{path}: expected a JSON array of timestamps or an object with 'timestamps'"
  196|             )
  197|         raw = payload
  198|     if not raw:
  199|         raise ValueError(f"{path}: parent bulk-candle list is empty")
  200|     return [_parse_ts(item) for item in raw]

### research.sujan_manipulation.parent:ExplicitTimestampSelector.__init__  (src/research/sujan_manipulation/parent.py:131-137)
  131|     def __init__(self, timestamps: Sequence[datetime], *, source: str) -> None:
  132|         if not timestamps:
  133|             raise ValueError("no parent bulk-candle timestamps supplied")
  134|         if not source:
  135|             raise ValueError("source is required — who chose these candles must be recorded")
  136|         self._timestamps = tuple(timestamps)
  137|         self._source = source

### research.sujan_manipulation.driver:_sha256  (src/research/sujan_manipulation/driver.py:68-73)
   68| def _sha256(path: Path) -> str:
   69|     h = hashlib.sha256()
   70|     with path.open("rb") as fh:
   71|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   72|             h.update(chunk)
   73|     return h.hexdigest()

### research.sujan_manipulation.driver:_alert_record  (src/research/sujan_manipulation/driver.py:96-114)
   96| def _alert_record(event: ManipulationEvent) -> dict[str, Any]:
   97|     return {
   98|         "event": ALERT_KIND,
   99|         # ── the three fields the Phase-1 specification requires ──────────
  100|         "parent_timestamp": event.parent_timestamp.isoformat(sep=" "),
  101|         "manipulation_timestamp": event.manipulation_timestamp.isoformat(sep=" "),
  102|         "side": event.side.value,
  103|         # ── provenance ───────────────────────────────────────────────────
  104|         "object": OBJECT_ID,
  105|         "sem_id": SEM_ID,
  106|         "parent_index": event.parent_index,
  107|         "manipulation_index": event.manipulation_index,
  108|         "range_high": event.range_high,
  109|         "range_low": event.range_low,
  110|         "bar_high": event.bar_high,
  111|         "bar_low": event.bar_low,
  112|         "bar_close": event.bar_close,
  113|         "economic_claims_allowed": False,
  114|     }

### research.sujan_manipulation.driver:_transition_record  (src/research/sujan_manipulation/driver.py:117-124)
  117| def _transition_record(t: StateTransition) -> dict[str, Any]:
  118|     return {
  119|         "parent_timestamp": t.parent_timestamp.isoformat(sep=" "),
  120|         "from": t.from_state.value,
  121|         "to": t.to_state.value,
  122|         "bar_index": t.bar_index,
  123|         "bar_timestamp": None if t.bar_timestamp is None else t.bar_timestamp.isoformat(sep=" "),
  124|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.sujan_manipulation.driver:write_report  src/research/sujan_manipulation/driver.py:202  `def write_report(report: dict[str, Any], out_dir: Path) -> None:`
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- research.sujan_manipulation.driver:load_bars  src/research/sujan_manipulation/driver.py:76  `def load_bars(source: "Path | object") -> list[Bar]:`
- research.mc_kit.bars:as_corpus  src/research/mc_kit/bars.py:21  `def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:`  - The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via
- research.sujan_manipulation.state:ManipulationRunner.from_parents  src/research/sujan_manipulation/state.py:109  `def from_parents(cls, parents: Sequence[ParentBulkCandle]) -> "ManipulationRunner":`
TRIVIAL (omitted, <= 4 lines): _parse_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.select[3], ?.sha256[2]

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


============================== PACKET B-0357 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0357 (tier B) - root research.sujan_manipulation.__main__:_candidates
- Intended behaviour (spec):
  [research.sujan_manipulation.__main__] (authority: src/research/sujan_manipulation/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-033 Phase-1 CLI. Two modes, deliberately separate.
  - Detect (the original path) — parents must already exist:
  - python -m research.sujan_manipulation detect --corpus data/mt5/XAUUSD_M15.csv --parents confirmed_parents.json
  - Shortlist candidates under the SEM-034 proxy, for you to confirm:
  - python -m research.sujan_manipulation candidates --corpus data/mt5/XAUUSD_M15.csv --top-n 50 --verify-parquet
  [research.sujan_manipulation.bulk_proxy] (authority: src/research/sujan_manipulation/bulk_proxy.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-034 — the bulk-candle proxy. APPROVED by the human bridge, UNVALIDATED.
  - WHAT THIS IS ------------ UNK-007 (`UNKNOWN_FOUNDING__SUJAN_BULK_CANDLE`) asks which candle counts as the "parent bulk candle" SEM-033 monitors. The recorded evidence is four statements and no threshold:
  - visually dominant / often large-bodied / may also be wick-dominant / no approved percentage threshold exists
  - This module does NOT answer that question. It is a **mechanical proxy** the human bridge approved on 2026-08-29 (drift log Record 6) to produce a SHORTLIST for visual confirmation. Its status is `UNVALIDATED`: no agreement check against a hand-labelled set exists yet, because this build is what finally produces that set.
  - The identity charter permits a proxy only when it is (1) bridge-approved, (2) recorded, and (3) still linked to the original. All three hold: the approval is in Record 6, the node is SEM-034, and UNK-007 stays OPEN pointing at it.
  [research.sujan_manipulation.driver] (authority: src/research/sujan_manipulation/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SUJAN_MANIPULATION_RESEARCH_PHASE_1 run driver (SEM-033). Research only.
  - Loads a corpus, resolves EXTERNALLY-SUPPLIED parent bulk candles, streams bars through the Phase-1 state machine, and writes the alert stream plus a manifest recording exactly what was measured and what was not.
  - NOT IN THIS FILE, BY SPECIFICATION ---------------------------------- No entry, no stop, no target, no ``forward_walk``, no cost model, no controls, no split, no expectancy, no measurement contract. Phase 1 emits an alert and stops. The alert COUNT is an observation, never a result: nothing here derives a rate, a quality, or an economic reading from it.
  - ``runtime.backtest_v2`` is deliberately not used for loading — the CSV parse is local, matching the isolation idiom every ``src/research/`` program uses.
  [research.sujan_manipulation.parquet_check] (authority: src/research/sujan_manipulation/parquet_check.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Cross-check the proxy's CSV-derived magnitudes against the Parquet projection.
  - WHY THIS EXISTS --------------- The bulk-candle proxy ranks over `data/mt5/XAUUSD_M15.csv` — the tracked, complete, label-free corpus. The Parquet layer independently carries the SAME two quantities as precomputed columns (`features.candle_range` = FM-002, `features.body_size` = FM-001, both recorded MATCH_EXACT against `candle_math`). Comparing them turns "the two agree" from an assumption into a measurement.
  - Parquet is the CHECK, not the source. Three reasons it is not the source:
  - 1. `data/mt5/XAUUSD_M15.csv` has NO Parquet twin — nothing exists under `data/` at all. The XAUUSD projections live under `logs/` and `results/`, both gitignored, and the Sujan measurement contract forbids citing evidence inside a gitignored tree. 2. Grain differs: one row per (bar x direction), 47,166 timestamps x 2 sides, which is ~109 bars SHORT of the CSV's 47,275 (78-bar feature warmup plus edge trim). 3. `clean_labels` carries `y_R_net` / `y_tp1` / `y_mfe_r` in the same table. Selecting the founding from a label-bearing ledger puts forward outcomes in the read path.
  - FAIL CLOSED ----------- `parquet_store.iter_records` silently degrades to reading the JSONL source when pyarrow is missing — and pyarrow is installed only in the project venvs, not the bare `python` on PATH. A silent degrade here would make a SKIPPED check indistinguishable from a PASSED one: the F-079 / F-083 / F-085 failure class. So this module refuses to run without pyarrow rather than quietly reading a 299 MB JSONL and reporting success.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _candidates -> run_candidates -> load_bars -> _parse_ts -> build_selectors -> overlap_indices -> cross_check -> _projection_rows
- Called from: research.sujan_manipulation.driver:run
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.__main__:_candidates  (src/research/sujan_manipulation/__main__.py:51-72)
   51| def _candidates(args: argparse.Namespace) -> int:
   52|     report = run_candidates(
   53|         Path(args.corpus),
   54|         top_n=args.top_n,
   55|         instrument=args.instrument,
   56|         preflight=not args.no_preflight,
   57|         verify_parquet=args.verify_parquet,
   58|         parquet_source=Path(args.parquet_source),
   59|     )
   60|     out = Path(args.out)
   61|     write_candidates(report, out)
   62|     counts = " ".join(
   63|         f"{k}={len(v)}" for k, v in sorted(report["candidates"].items())
   64|     )
   65|     print(
   66|         f"proxy={PROXY_ID}({PROXY_STATUS}) top_n={args.top_n} {counts} "
   67|         f"overlap={report['overlap']['count']} "
   68|         f"parquet_cross_check={report['parquet_cross_check']['status']} "
   69|         f"economic_claims_allowed={report['economic_claims_allowed']}"
   70|     )
   71|     print(f"confirm candidates in: {(out / 'candidates.html').as_posix()}")
   72|     return 0

### research.sujan_manipulation.driver:run_candidates  (src/research/sujan_manipulation/driver.py:276-362)
  276| def run_candidates(
  277|     corpus: Path,
  278|     *,
  279|     top_n: int,
  280|     instrument: str | None = None,
  281|     preflight: bool = True,
  282|     verify_parquet: bool = False,
  283|     parquet_source: Path | str = DEFAULT_CLEAN_LABELS,
  284| ) -> dict[str, Any]:
  285|     """Shortlist bulk-candle candidates under the SEM-034 proxy. Detection does not run."""
  286|     corpus = Path(corpus)
  287|     if preflight:
  288|         validate_dataset(
  289|             str(corpus), instrument=instrument, bar_minutes=BAR_MINUTES, write_report=False
  290|         )
  291| 
  292|     bars = load_bars(corpus)
  293|     if not bars:
  294|         raise ValueError(f"{corpus}: no bars loaded")
  295| 
  296|     range_sel, body_sel = build_selectors(top_n)
  297|     ranked = {
  298|         range_sel.ranking: range_sel.rank(bars),
  299|         body_sel.ranking: body_sel.rank(bars),
  300|     }
  301|     overlap = overlap_indices(ranked[range_sel.ranking], ranked[body_sel.ranking])
  302| 
  303|     cross: dict[str, Any]
  304|     if verify_parquet:
  305|         try:
  306|             cross = cross_check(bars, source=parquet_source).as_dict()
  307|         except ParquetCheckUnavailable as exc:
  308|             # Fail closed and SAY SO. A skipped check must never read as a passed one.
  309|             cross = {"status": "UNAVAILABLE", "reason": str(exc)}
  310|     else:
  311|         cross = {"status": "SKIPPED", "reason": "--verify-parquet not requested"}
  312| 
  313|     return {
  314|         "object": OBJECT_ID,
  315|         "sem_id": SEM_ID,
  316|         "mode": "candidates",
  317|         "phase": 1,
  318|         "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
  319|         "corpus": {
  320|             "path": corpus.as_posix(),
  321|             "sha256": _ssot(corpus).sha256, "dataset_id": _ssot(corpus).dataset_id,
  322|             "n_bars": len(bars),
  323|             "first_timestamp": bars[0].timestamp.isoformat(sep=" "),
  324|             "last_timestamp": bars[-1].timestamp.isoformat(sep=" "),
  325|         },
  326|         "proxy": {
  327|             "id": PROXY_ID,
  328|             "status": PROXY_STATUS,
  329|             "rule": "top-N over the whole corpus, per ranking, ties broken by ascending bar index",
  330|             "top_n": top_n,
  331|             "frozen_top_n": FROZEN_TOP_N,
  332|             "rankings": list(ranked),
  333|             "magnitude_source": "features.candle_math FM-002 candle_range / FM-001 body_size",
  334|             "note": (
  335|                 "Bridge-approved mechanical proxy for a VISUAL concept (drift log Record 6). "
  336|                 "UNVALIDATED: never agreement-checked against a hand-labelled set. UNK-007 "
  337|                 "stays OPEN. A candidate is not a parent until the bridge confirms it."
  338|             ),
  339|         },
  340|         "overlap": {
  341|             "bar_indices": list(overlap),
  342|             "count": len(overlap),
  343|             "note": (
  344|                 "Reported, never merged. The two rankings measure DIFFERENT quantities "
  345|                 "(often large-bodied vs may be wick-dominant); where they disagree is "
  346|                 "information about how under-determined the concept is."
  347|             ),
  348|         },
  349|         "temporal_coverage": _temporal_coverage(bars, ranked),
  350|         "parquet_cross_check": cross,
  351|         "candidates": {
  352|             ranking: [_candidate_record(c) for c in cands] for ranking, cands in ranked.items()
  353|         },
  354|         "economic_claims_allowed": False,
  355|         "authority": (
  356|             "Shortlist only. No detection ran. The candidate count is an observation, not a "
  357|             "result, and says nothing about the market or about what Sujan means."
  358|         ),
  359|         "_bars": bars,
  360|         "_ranked": ranked,
  361|         "_overlap": overlap,
  362|     }

### research.sujan_manipulation.driver:load_bars  (src/research/sujan_manipulation/driver.py:76-93)
   76| def load_bars(source: "Path | object") -> list[Bar]:
   77|     # CH-corpus-ssot (2026-10-08): rows from the corpus SSOT (corpus_store.load), never a
   78|     # separate CSV open; a path resolves through the same process-cached SSOT object.
   79|     from research.mc_kit.bars import as_corpus
   80| 
   81|     rows = as_corpus(source).records()
   82|     return [
   83|         Bar(
   84|             timestamp=_parse_ts(row["timestamp"]),
   85|             open=float(row["open"]),
   86|             high=float(row["high"]),
   87|             low=float(row["low"]),
   88|             close=float(row["close"]),
   89|             volume=float(row.get("volume") or 0.0),
   90|             index=i,
   91|         )
   92|         for i, row in enumerate(rows)
   93|     ]

### research.sujan_manipulation.bulk_proxy:overlap_indices  (src/research/sujan_manipulation/bulk_proxy.py:164-172)
  164| def overlap_indices(
  165|     a: Sequence[RankedCandidate], b: Sequence[RankedCandidate]
  166| ) -> tuple[int, ...]:
  167|     """Bar indices shortlisted by BOTH readings.
  168| 
  169|     Reported, never used to merge or re-rank. Where the two disagree is information about
  170|     how under-determined "visually dominant" is, and folding it away would destroy that.
  171|     """
  172|     return tuple(sorted({c.parent.index for c in a} & {c.parent.index for c in b}))

### research.sujan_manipulation.parquet_check:cross_check  (src/research/sujan_manipulation/parquet_check.py:124-204)
  124| def cross_check(
  125|     bars: Sequence[Bar],
  126|     *,
  127|     source: Path | str = DEFAULT_CLEAN_LABELS,
  128| ) -> CrossCheckResult:
  129|     """Compare CSV-derived candle_range / body_size against the Parquet projection.
  130| 
  131|     Raises `ParquetCheckUnavailable` rather than returning a passing result it did not earn.
  132|     """
  133|     from features.candle_math import body_size, candle_range
  134| 
  135|     source = Path(source)
  136|     if not parquet_available():
  137|         raise ParquetCheckUnavailable(
  138|             "pyarrow is not importable, so iter_records would silently read the JSONL source "
  139|             "instead of the projection and this check would prove nothing. Run with a venv "
  140|             "interpreter (venv/Scripts/python.exe) or omit the cross-check."
  141|         )
  142|     if not source.exists():
  143|         raise ParquetCheckUnavailable(f"projection source not found: {source}")
  144| 
  145|     status = projection_status(source)
  146|     if status != "FRESH":
  147|         raise ParquetCheckUnavailable(
  148|             f"{source}: projection status is {status}, not FRESH. A stale or absent projection "
  149|             "cannot corroborate anything."
  150|         )
  151| 
  152|     csv_by_ts = {
  153|         bar.timestamp: (
  154|             candle_range(bar.high, bar.low),
  155|             body_size(bar.open, bar.close),
  156|         )
  157|         for bar in bars
  158|     }
  159| 
  160|     rows_read = 0
  161|     compared = 0
  162|     seen: set[datetime] = set()
  163|     mismatches: list[dict[str, Any]] = []
  164| 
  165|     for row in _projection_rows(source):
  166|         rows_read += 1
  167|         ts = row["timestamp"]
  168|         seen.add(ts)
  169|         expected = csv_by_ts.get(ts)
  170|         if expected is None:
  171|             continue
  172|         compared += 1
  173|         for i, ranking in enumerate((RANKING_RANGE, RANKING_BODY)):
  174|             got = row[ranking]
  175|             if got is None:
  176|                 mismatches.append(
  177|                     {"timestamp": ts.isoformat(sep=" "), "ranking": ranking,
  178|                      "csv": expected[i], "parquet": None, "reason": "column absent"}
  179|                 )
  180|                 continue
  181|             if abs(float(got) - expected[i]) > _TOL:
  182|                 mismatches.append(
  183|                     {"timestamp": ts.isoformat(sep=" "), "ranking": ranking,
  184|                      "csv": expected[i], "parquet": float(got),
  185|                      "delta": float(got) - expected[i]}
  186|                 )
  187| 
  188|     if compared == 0:
  189|         raise ParquetCheckUnavailable(
  190|             f"{source}: zero rows joined to the CSV corpus. Refusing to report AGREES on an "
  191|             "empty comparison."
  192|         )
  193| 
  194|     return CrossCheckResult(
  195|         status="AGREES" if not mismatches else "DISAGREES",
  196|         source_path=source.as_posix(),
  197|         projection_status=status,
  198|         csv_bars=len(csv_by_ts),
  199|         parquet_rows_read=rows_read,
  200|         compared=compared,
  201|         csv_only=len(set(csv_by_ts) - seen),
  202|         parquet_only=len(seen - set(csv_by_ts)),
  203|         mismatches=tuple(mismatches),
  204|     )

### research.sujan_manipulation.parquet_check:_projection_rows  (src/research/sujan_manipulation/parquet_check.py:104-121)
  104| def _projection_rows(path: Path) -> Iterable[dict[str, Any]]:
  105|     for rec in iter_records(path, columns=list(_COLUMNS), strict=True):
  106|         if rec.get("side") != _KEEP_SIDE:
  107|             continue
  108|         feats = rec.get("features")
  109|         if not isinstance(feats, dict):
  110|             raise ParquetCheckUnavailable(
  111|                 f"{path}: row has no nested 'features' dict — the column projection returned "
  112|                 f"{type(feats).__name__}. Refusing to report a check that compared nothing."
  113|             )
  114|         ts = _parse_ts(rec.get("decision_ts"))
  115|         if ts is None:
  116|             continue
  117|         yield {
  118|             "timestamp": ts,
  119|             RANKING_RANGE: feats.get("candle_range"),
  120|             RANKING_BODY: feats.get("body_size"),
  121|         }
STUBS (callees outside this flow - signature + first docstring line only)
- research.sujan_manipulation.driver:write_candidates  src/research/sujan_manipulation/driver.py:365  `def write_candidates(report: dict[str, Any], out_dir: Path) -> None:`
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- research.mc_kit.bars:as_corpus  src/research/mc_kit/bars.py:21  `def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:`  - The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via
- research.sujan_manipulation.driver:_temporal_coverage  src/research/sujan_manipulation/driver.py:244  `def _temporal_coverage(`  - Where the shortlist actually falls in time.
- research.sujan_manipulation.driver:_candidate_record  src/research/sujan_manipulation/driver.py:228  `def _candidate_record(c: RankedCandidate) -> dict[str, Any]:`
- utils.parquet_store:parquet_available  src/utils/parquet_store.py:84  `def parquet_available() -> bool:`  - True when pyarrow imported. Callers degrade to JSONL when False.
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.
- research.sujan_manipulation.parquet_check:_parse_ts  src/research/sujan_manipulation/parquet_check.py:92  `def _parse_ts(raw: Any) -> datetime | None:`
TRIVIAL (omitted, <= 4 lines): _parse_ts, build_selectors

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.rank[2], ?.records[7], research.sujan_manipulation.parent.Bar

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


============================== PACKET B-0358 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0358 (tier B) - root research.sujan_manipulation.__main__:main
- Intended behaviour (spec):
  [research.sujan_manipulation.__main__] (authority: src/research/sujan_manipulation/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-033 Phase-1 CLI. Two modes, deliberately separate.
  - Detect (the original path) — parents must already exist:
  - python -m research.sujan_manipulation detect --corpus data/mt5/XAUUSD_M15.csv --parents confirmed_parents.json
  - Shortlist candidates under the SEM-034 proxy, for you to confirm:
  - python -m research.sujan_manipulation candidates --corpus data/mt5/XAUUSD_M15.csv --top-n 50 --verify-parquet
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.__main__:main  (src/research/sujan_manipulation/__main__.py:75-115)
   75| def main() -> int:
   76|     p = argparse.ArgumentParser(
   77|         description="SUJAN_MANIPULATION_RESEARCH_PHASE_1 (SEM-033)"
   78|     )
   79|     sub = p.add_subparsers(dest="mode", required=True)
   80| 
   81|     d = sub.add_parser("detect", help="detect manipulation against supplied parents")
   82|     d.add_argument("--corpus", default=str(CORPUS))
   83|     d.add_argument(
   84|         "--parents",
   85|         required=True,
   86|         help="externally supplied or bridge-confirmed parent bulk-candle timestamps",
   87|     )
   88|     d.add_argument("--instrument", default=None)
   89|     d.add_argument("--out", default="docs/research-readiness/sujan_manipulation/phase1")
   90|     d.add_argument("--no-preflight", action="store_true")
   91|     d.set_defaults(func=_detect)
   92| 
   93|     c = sub.add_parser("candidates", help="shortlist bulk-candle candidates (SEM-034 proxy)")
   94|     c.add_argument("--corpus", default=str(CORPUS))
   95|     c.add_argument(
   96|         "--top-n",
   97|         type=int,
   98|         default=FROZEN_TOP_N,
   99|         help=f"candidates per ranking; {FROZEN_TOP_N} is the bridge-frozen value "
  100|         "(drift log Record 6)",
  101|     )
  102|     c.add_argument("--instrument", default=None)
  103|     c.add_argument("--out", default="docs/research-readiness/sujan_manipulation/candidates")
  104|     c.add_argument("--no-preflight", action="store_true")
  105|     c.add_argument(
  106|         "--verify-parquet",
  107|         action="store_true",
  108|         help="cross-check magnitudes against the Parquet projection; needs a venv "
  109|         "interpreter (pyarrow). Fails closed rather than degrading silently.",
  110|     )
  111|     c.add_argument("--parquet-source", default=str(DEFAULT_CLEAN_LABELS))
  112|     c.set_defaults(func=_candidates)
  113| 
  114|     args = p.parse_args()
  115|     return args.func(args)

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



============================== PACKET B-0310 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0310 (tier B) - root research.oracle.stop_policy:RatchetR.describe
- Intended behaviour (spec):
  [research.oracle.stop_policy] (authority: src/research/oracle/stop_policy.py module docstring; SEM-019; F-087)
  - Causal dynamic stop policies for the two-target object: the stop applied to bar i may depend ONLY on bars strictly before i.
  - tighten_only: a proposed stop may only move toward price, never away; enforced centrally so a policy bug cannot widen risk.
  - Ratchet-type rules cannot be faithfully simulated from OHLC when the ratchet condition and the stop touch fall in the same bar (within-bar order unknowable); such arms are reported as a band.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RatchetR.describe -> RatchetATR.stop_for_bar [i] -> RatchetATR.describe [i] -> TimeDecay.stop_for_bar [i] -> TimeDecay.describe [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### research.oracle.stop_policy:RatchetATR.stop_for_bar  (src/research/oracle/stop_policy.py:194-201)
  194|     def stop_for_bar(self, st: StopState, current_stop: float) -> float:
  195|         if st.atr <= 0:
  196|             return current_stop
  197|         dist = self.distance_atr * st.atr
  198|         if st.mfe < dist:
  199|             return current_stop
  200|         d = 1.0 if st.is_long else -1.0
  201|         return st.favourable_extreme - d * dist

### research.oracle.stop_policy:TimeDecay.stop_for_bar  (src/research/oracle/stop_policy.py:229-237)
  229|     def stop_for_bar(self, st: StopState, current_stop: float) -> float:
  230|         elapsed = st.bars_elapsed - self.start_bar
  231|         if elapsed <= 0:
  232|             return current_stop
  233|         frac = min(1.0, elapsed / self.decay_bars)
  234|         # Interpolate from the ORIGINAL stop toward entry, not from the current stop:
  235|         # compounding off an already-tightened stop would make the schedule depend on how
  236|         # often the policy happened to be called.
  237|         return st.initial_stop + frac * (st.entry - st.initial_stop)
TRIVIAL (omitted, <= 4 lines): RatchetR.describe, RatchetATR.describe, TimeDecay.describe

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


============================== PACKET B-0311 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0311 (tier B) - root research.oracle.stop_policy:default_policy_grid
- Intended behaviour (spec):
  [research.oracle.stop_policy] (authority: src/research/oracle/stop_policy.py module docstring; SEM-019; F-087)
  - Causal dynamic stop policies for the two-target object: the stop applied to bar i may depend ONLY on bars strictly before i.
  - tighten_only: a proposed stop may only move toward price, never away; enforced centrally so a policy bug cannot widen risk.
  - Ratchet-type rules cannot be faithfully simulated from OHLC when the ratchet condition and the stop touch fall in the same bar (within-bar order unknowable); such arms are reported as a band.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): default_policy_grid -> BreakevenAtR.__init__ -> RatchetR.__init__ -> RatchetATR.__init__ -> TimeDecay.__init__
- Called from: scripts.research.exit_geometry_scan:stage_interaction, scripts.research.exit_geometry_scan:stage_sweep
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### research.oracle.stop_policy:default_policy_grid  (src/research/oracle/stop_policy.py:246-253)
  246| def default_policy_grid() -> list[StopPolicy]:
  247|     return [
  248|         NoModification(),
  249|         BreakevenAtR(0.5), BreakevenAtR(1.0), BreakevenAtR(1.5),
  250|         RatchetR(0.5), RatchetR(1.0), RatchetR(1.5),
  251|         RatchetATR(1.0), RatchetATR(2.0), RatchetATR(3.0),
  252|         TimeDecay(6, 12), TimeDecay(18, 12),
  253|     ]

### research.oracle.stop_policy:BreakevenAtR.__init__  (src/research/oracle/stop_policy.py:136-141)
  136|     def __init__(self, trigger_r: float, offset_r: float = 0.0):
  137|         if trigger_r <= 0:
  138|             raise ValueError(f"BreakevenAtR: trigger_r must be positive (got {trigger_r})")
  139|         self.trigger_r = float(trigger_r)
  140|         self.offset_r = float(offset_r)
  141|         self.name = f"breakeven_at_{trigger_r:g}r"

### research.oracle.stop_policy:TimeDecay.__init__  (src/research/oracle/stop_policy.py:220-227)
  220|     def __init__(self, start_bar: int, decay_bars: int):
  221|         if start_bar < 0:
  222|             raise ValueError(f"TimeDecay: start_bar must be >= 0 (got {start_bar})")
  223|         if decay_bars <= 0:
  224|             raise ValueError(f"TimeDecay: decay_bars must be positive (got {decay_bars})")
  225|         self.start_bar = int(start_bar)
  226|         self.decay_bars = int(decay_bars)
  227|         self.name = f"time_decay_{start_bar}_{decay_bars}"
TRIVIAL (omitted, <= 4 lines): RatchetR.__init__, RatchetATR.__init__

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


============================== PACKET B-0312 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0312 (tier B) - root research.path.ambiguity_census:census_instrument
- Intended behaviour (spec):
  [research.path] (authority: src/research/path/ambiguity_census.py module docstring; F-025, F-087)
  - Measure-only census of how often the same-bar SL-before-TP tie-break fires and the worst case it could cost; reads forward_walk, never edits it; mirrors exit_grid.sweep_instrument cell-for-cell (same Entry population/grid/kernel call).
  - reality_gap == mfe_capture - e_gross: mfe_capture is tie-break IMMUNE, e_gross is tie-break EXPOSED, so a pessimistic tie-break inflates F-025 reality_gap one-for-one.
  - Three populations are counted separately; conflating them is the primary way the census could lie.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): census_instrument -> cell_census -> census_entry -> detect_p1 -> _session_of -> verify_sl_rr -> _conditioning
- Called from: research.path.ambiguity_census:overlap_census, scripts.research.path_ambiguity_census:main

CODE (only these functions are under review; STUBS are context only)
### research.path.ambiguity_census:census_instrument  (src/research/path/ambiguity_census.py:208-218)
  208| def census_instrument(entries: Sequence[Entry], candles: Sequence, *,
  209|                       sl_grid: Sequence[float], tp_grid: Sequence[float],
  210|                       max_forward: int) -> dict:
  211|     """Per-(sl,tp) P1 census for one instrument. Mirrors exit_grid.sweep_instrument's shape."""
  212|     ents = sorted(entries, key=lambda e: e.entry_index)
  213|     out: dict[str, dict] = {}
  214|     for sl_m in sl_grid:
  215|         for tp_m in tp_grid:
  216|             out[_cell_key(sl_m, tp_m)] = cell_census(
  217|                 ents, candles, sl_m, tp_m, max_forward=max_forward)
  218|     return out

### research.path.ambiguity_census:cell_census  (src/research/path/ambiguity_census.py:145-181)
  145| def cell_census(entries: Sequence[Entry], candles: Sequence, sl_m: float, tp_m: float, *,
  146|                 max_forward: int) -> dict:
  147|     """P1 statistics for one (sl_m, tp_m) cell.
  148| 
  149|     `max_bias_R` is an UPPER BOUND (every tie-break decided wrongly), never an estimate. It can
  150|     only trigger the 0A stop gate; establishing actual harm requires 0B's resolved split.
  151|     """
  152|     n_signals = 0
  153|     events: list[P1Event] = []
  154|     for e in entries:
  155|         if e.atr <= 0.0:
  156|             continue
  157|         future = candles[e.entry_index + 1: e.entry_index + 1 + max_forward]
  158|         if not future:
  159|             continue
  160|         n_signals += 1
  161|         ev = census_entry(e, candles, sl_m, tp_m, max_forward=max_forward)
  162|         if ev is not None:
  163|             events.append(ev)
  164| 
  165|     n_p1 = len(events)
  166|     rate = (n_p1 / n_signals) if n_signals else None
  167|     swings = [ev.r_swing for ev in events]
  168|     mean_swing = statistics.mean(swings) if swings else None
  169|     max_bias = (rate * mean_swing) if (rate is not None and mean_swing is not None) else None
  170| 
  171|     return {
  172|         "sl": sl_m, "tp": tp_m,
  173|         "n_signals": n_signals,
  174|         "n_p1": n_p1,
  175|         "ambiguity_rate": round(rate, 6) if rate is not None else None,
  176|         "mean_r_swing": round(mean_swing, 6) if mean_swing is not None else None,
  177|         "max_bias_R": round(max_bias, 6) if max_bias is not None else None,
  178|         "power": "INSUFFICIENT" if n_p1 < MIN_CELL_N else "POWERED",
  179|         "sl_rr_deviations": verify_sl_rr(events),
  180|         "conditioning": _conditioning(events),
  181|     }

### research.path.ambiguity_census:census_entry  (src/research/path/ambiguity_census.py:108-142)
  108| def census_entry(entry: Entry, candles: Sequence, sl_m: float, tp_m: float, *,
  109|                  max_forward: int) -> P1Event | None:
  110|     """Forward-walk one fixed entry under (sl_m, tp_m); return a P1Event iff the tie-break fired.
  111| 
  112|     Deliberately GROSS (no CostModel): F-025's `e_gross` is pre-cost, so the bias this census
  113|     bounds must be measured in the same units.
  114|     """
  115|     i = entry.entry_index
  116|     if entry.atr <= 0.0:
  117|         return None
  118|     future = candles[i + 1: i + 1 + max_forward]
  119|     if not future:
  120|         return None
  121| 
  122|     sig = Signal(instrument="_", timestamp=candles[i].timestamp, entry_index=i,
  123|                  direction=entry.direction, entry=entry.entry,
  124|                  sl_atr_mult=sl_m, tp_atr_mult=tp_m, atr=entry.atr)
  125|     o = forward_walk(sig, future, max_forward=max_forward, exit_model="intrabar_fixed")
  126|     if not detect_p1(o):
  127|         return None
  128| 
  129|     # The colliding bar is the exit bar: duration_candles is 1-based over `future`.
  130|     j = o.duration_candles - 1
  131|     exit_bar = future[j] if 0 <= j < len(future) else None
  132|     bar_range = (float(exit_bar.high) - float(exit_bar.low)) if exit_bar is not None else 0.0
  133| 
  134|     rr_if_sl = float(o.rr_achieved)
  135|     rr_if_tp = tp_m / sl_m
  136|     return P1Event(
  137|         entry_index=i, sl_m=sl_m, tp_m=tp_m,
  138|         rr_if_sl=rr_if_sl, rr_if_tp=rr_if_tp, r_swing=rr_if_tp - rr_if_sl,
  139|         duration=o.duration_candles, atr=entry.atr, entry=entry.entry,
  140|         exit_bar_range=bar_range, tp_dist=tp_m * entry.atr,
  141|         session=_session_of(exit_bar) if exit_bar is not None else "unknown",
  142|     )

### research.path.ambiguity_census:_session_of  (src/research/path/ambiguity_census.py:95-105)
   95| def _session_of(bar) -> str:
   96|     """Coarse UTC session bucket; 'unknown' when the bar carries no timestamp."""
   97|     ts = getattr(bar, "timestamp", None)
   98|     hour = getattr(ts, "hour", None)
   99|     if hour is None:
  100|         return "unknown"
  101|     if 0 <= hour < 8:
  102|         return "asia"
  103|     if 8 <= hour < 16:
  104|         return "london"
  105|     return "newyork"

### research.path.ambiguity_census:verify_sl_rr  (src/research/path/ambiguity_census.py:184-191)
  184| def verify_sl_rr(events: Sequence[P1Event]) -> int:
  185|     """Count events whose realized SL RR deviates from the expected exact -1.0.
  186| 
  187|     This checks the census's MODEL of the kernel against the kernel's actual output. A non-zero
  188|     count means `intrabar_fixed` did something other than resolve at the original stop, and the
  189|     `r_swing` arithmetic below would be wrong. Reported, never silently tolerated.
  190|     """
  191|     return sum(1 for ev in events if abs(ev.rr_if_sl - EXPECTED_SL_RR) > SL_RR_TOL)

### research.path.ambiguity_census:_conditioning  (src/research/path/ambiguity_census.py:194-205)
  194| def _conditioning(events: Sequence[P1Event]) -> dict:
  195|     """Descriptive conditioning of the ambiguous population (information only, no verdict)."""
  196|     if not events:
  197|         return {"by_session": {}, "mean_tp_dist_over_bar_range": None}
  198|     by_session: dict[str, int] = {}
  199|     for ev in events:
  200|         by_session[ev.session] = by_session.get(ev.session, 0) + 1
  201|     ratios = [ev.tp_dist / ev.exit_bar_range for ev in events if ev.exit_bar_range > 0.0]
  202|     return {
  203|         "by_session": dict(sorted(by_session.items())),
  204|         "mean_tp_dist_over_bar_range": round(statistics.mean(ratios), 6) if ratios else None,
  205|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.exit_grid:_cell_key  src/research/exit_grid.py:108  `def _cell_key(sl_m: float, tp_m: float) -> str:`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): detect_p1

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0313 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0313 (tier B) - root research.path.ambiguity_census:pool_census
- Intended behaviour (spec):
  [research.path] (authority: src/research/path/ambiguity_census.py module docstring; F-025, F-087)
  - Measure-only census of how often the same-bar SL-before-TP tie-break fires and the worst case it could cost; reads forward_walk, never edits it; mirrors exit_grid.sweep_instrument cell-for-cell (same Entry population/grid/kernel call).
  - reality_gap == mfe_capture - e_gross: mfe_capture is tie-break IMMUNE, e_gross is tie-break EXPOSED, so a pessimistic tie-break inflates F-025 reality_gap one-for-one.
  - Three populations are counted separately; conflating them is the primary way the census could lie.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): pool_census -> stop_gate [i] -> overlap_census [i] -> oco_census [i]
- Called from: scripts.research.path_ambiguity_census:main

CODE (only these functions are under review; STUBS are context only)
### research.path.ambiguity_census:pool_census  (src/research/path/ambiguity_census.py:221-260)
  221| def pool_census(per_instrument: dict, sl_grid: Sequence[float], tp_grid: Sequence[float]) -> dict:
  222|     """Pool each cell across instruments.
  223| 
  224|     Rates pool on TOTALS (sum n_p1 / sum n_signals), not as a mean of per-instrument rates, so an
  225|     instrument with few signals cannot dominate. Only POWERED cells contribute to the pooled
  226|     bias claim; INSUFFICIENT cells are reported but excluded.
  227|     """
  228|     pooled: dict[str, dict] = {}
  229|     for sl_m in sl_grid:
  230|         for tp_m in tp_grid:
  231|             key = _cell_key(sl_m, tp_m)
  232|             tot_sig = tot_p1 = 0
  233|             swings: list[float] = []
  234|             powered = 0
  235|             insufficient = 0
  236|             for inst in sorted(per_instrument):
  237|                 c = per_instrument[inst].get(key)
  238|                 if not c:
  239|                     continue
  240|                 tot_sig += c["n_signals"]
  241|                 tot_p1 += c["n_p1"]
  242|                 if c["mean_r_swing"] is not None:
  243|                     swings.append(c["mean_r_swing"])
  244|                 if c["power"] == "POWERED":
  245|                     powered += 1
  246|                 else:
  247|                     insufficient += 1
  248|             rate = (tot_p1 / tot_sig) if tot_sig else None
  249|             mean_swing = statistics.mean(swings) if swings else None
  250|             max_bias = (rate * mean_swing) if (rate is not None and mean_swing is not None) else None
  251|             pooled[key] = {
  252|                 "sl": sl_m, "tp": tp_m,
  253|                 "n_signals": tot_sig, "n_p1": tot_p1,
  254|                 "ambiguity_rate": round(rate, 6) if rate is not None else None,
  255|                 "mean_r_swing": round(mean_swing, 6) if mean_swing is not None else None,
  256|                 "max_bias_R": round(max_bias, 6) if max_bias is not None else None,
  257|                 "instruments_powered": powered,
  258|                 "instruments_insufficient": insufficient,
  259|             }
  260|     return pooled

### research.path.ambiguity_census:stop_gate  (src/research/path/ambiguity_census.py:263-296)
  263| def stop_gate(pooled: dict, *, incumbent_cell: str = "1.0x2.0",
  264|               threshold: float = STOP_GATE_MAX_BIAS_R) -> dict:
  265|     """Evaluate the FROZEN 0A stop gate.
  266| 
  267|     CLOSE_PROGRAM  -> the convention is immaterial at the incumbent geometry; 0B-0D unfunded.
  268|     PROCEED_TO_0B  -> the bound is material; M5 resolution is required to convert it into a
  269|                       measured split. NOTE: proceeding asserts only that the bound is large
  270|                       enough to matter, never that harm has been demonstrated.
  271|     """
  272|     inc = pooled.get(incumbent_cell, {})
  273|     inc_bias = inc.get("max_bias_R")
  274|     biases = [c["max_bias_R"] for c in pooled.values() if c.get("max_bias_R") is not None]
  275|     worst_key, worst = None, None
  276|     for key, c in pooled.items():
  277|         b = c.get("max_bias_R")
  278|         if b is not None and (worst is None or b > worst):
  279|             worst_key, worst = key, b
  280| 
  281|     if inc_bias is None:
  282|         verdict = "INSUFFICIENT"
  283|     elif inc_bias < threshold:
  284|         verdict = "CLOSE_PROGRAM"
  285|     else:
  286|         verdict = "PROCEED_TO_0B"
  287| 
  288|     return {
  289|         "threshold_max_bias_R": threshold,
  290|         "incumbent_cell": incumbent_cell,
  291|         "incumbent_max_bias_R": inc_bias,
  292|         "worst_cell": worst_key,
  293|         "worst_max_bias_R": round(worst, 6) if worst is not None else None,
  294|         "mean_max_bias_R": round(statistics.mean(biases), 6) if biases else None,
  295|         "verdict": verdict,
  296|     }

### research.path.ambiguity_census:overlap_census  (src/research/path/ambiguity_census.py:300-358)
  300| def overlap_census(entries: Sequence[Entry], candles: Sequence, sl_m: float, tp_m: float, *,
  301|                    max_forward: int) -> dict:
  302|     """Measure |P1 ∩ same_bar_conflict| and both set differences at ONE geometry.
  303| 
  304|     WHY THIS EXISTS (pre-registration correction, 2026-07-19). F-025's loss decomposition reports
  305|     a `same_bar_conflict` class, and this program's first draft treated its 9.11%/9.25% as an
  306|     estimate of P1's mass. It is not. `forensics._classify:100` defines it as
  307|     `close_only == TP_HIT and intrabar == SL_HIT`, which is:
  308| 
  309|       * NOT SUFFICIENT — a real P1 bar that wick-touches both levels then closes back inside is
  310|         classified `plain_stop_loss`, because close_only never crosses TP on the close.
  311|       * NOT NECESSARY  — a bar may wick the SL while closing high, after which close_only walks
  312|         on and closes above TP many bars later. Counted as `same_bar_conflict`, no collision.
  313| 
  314|     The two sets overlap but neither contains the other, so the relationship is measured here
  315|     rather than assumed. Run at the INCUMBENT geometry only: F-025's decomposition is itself
  316|     computed at sl=1.0/tp=2.0 (`phase_d_exit_grid._records_from_entries`), so that is the only
  317|     cell where the comparison is meaningful.
  318|     """
  319|     both = p1_only = sbc_only = neither = 0
  320|     for e in entries:
  321|         if e.atr <= 0.0:
  322|             continue
  323|         i = e.entry_index
  324|         future = candles[i + 1: i + 1 + max_forward]
  325|         if not future:
  326|             continue
  327|         sig = Signal(instrument="_", timestamp=candles[i].timestamp, entry_index=i,
  328|                      direction=e.direction, entry=e.entry,
  329|                      sl_atr_mult=sl_m, tp_atr_mult=tp_m, atr=e.atr)
  330|         ib = forward_walk(sig, future, max_forward=max_forward, exit_model="intrabar_fixed")
  331|         co = forward_walk(sig, future, max_forward=max_forward, exit_model="close_only")
  332|         p1 = detect_p1(ib)
  333|         sbc = (co.outcome == "TP_HIT" and ib.outcome == "SL_HIT")
  334|         if p1 and sbc:
  335|             both += 1
  336|         elif p1:
  337|             p1_only += 1
  338|         elif sbc:
  339|             sbc_only += 1
  340|         else:
  341|             neither += 1
  342| 
  343|     n_p1 = both + p1_only
  344|     n_sbc = both + sbc_only
  345|     return {
  346|         "geometry": _cell_key(sl_m, tp_m),
  347|         "n_p1": n_p1,
  348|         "n_same_bar_conflict": n_sbc,
  349|         "both": both,
  350|         "p1_only": p1_only,
  351|         "same_bar_conflict_only": sbc_only,
  352|         "neither": neither,
  353|         "jaccard": round(both / (both + p1_only + sbc_only), 6) if (both + p1_only + sbc_only) else None,
  354|         "p1_share_of_sbc": round(both / n_sbc, 6) if n_sbc else None,
  355|         "sbc_share_of_p1": round(both / n_p1, 6) if n_p1 else None,
  356|         "note": ("P1 and same_bar_conflict are DISTINCT populations; neither contains the other. "
  357|                  "Never equate these counts — cite this table."),
  358|     }

### research.path.ambiguity_census:oco_census  (src/research/path/ambiguity_census.py:362-429)
  362| def oco_census(signals: Sequence[Signal], candles: Sequence, *,
  363|                max_forward: int, entry_ttl: int) -> dict:
  364|     """P2 (D1 double-edge cancel) and P3 (D2 fill-bar TP suppression) over an OCO population.
  365| 
  366|     These belong to Program 9's straddle construction, NOT to F-025's directional population,
  367|     and never enter the F-025 revision rule. Reported so Program 9's cancelled mass — currently
  368|     an unquantified selection effect — becomes visible.
  369| 
  370|     `forward_walk_oco` returns None for BOTH D1 (double-edge) and D3 (TTL expiry), so unlike P1
  371|     these require an explicitly-specified re-scan. Consistency with the kernel is asserted by
  372|     tests/research/path/test_ambiguity_census.py.
  373|     """
  374|     n = n_p2 = n_p3 = n_filled = n_ttl = 0
  375|     for sig in signals:
  376|         i = sig.entry_index
  377|         future = candles[i + 1: i + 1 + max_forward]
  378|         if not future:
  379|             continue
  380|         n += 1
  381|         box_high = float(sig.meta["box_high"])
  382|         box_low = float(sig.meta["box_low"])
  383|         risk = sig.sl_atr_mult * sig.atr
  384|         reward = sig.tp_atr_mult * sig.atr
  385| 
  386|         # Re-scan the pending phase exactly as forward_walk_oco:213-230 does.
  387|         p2 = False
  388|         fill_j = None
  389|         direction = ""
  390|         for j, bar in enumerate(future[:entry_ttl]):
  391|             hi, lo = float(bar.high), float(bar.low)
  392|             th, tl = hi >= box_high, lo <= box_low
  393|             if th and tl:
  394|                 p2 = True
  395|                 break
  396|             if th:
  397|                 fill_j, direction = j, "long"
  398|                 break
  399|             if tl:
  400|                 fill_j, direction = j, "short"
  401|                 break
  402|         if p2:
  403|             n_p2 += 1
  404|             continue
  405|         if fill_j is None:
  406|             n_ttl += 1
  407|             continue
  408|         n_filled += 1
  409| 
  410|         # P3 = the fill bar hits SL (so D2 suppresses TP) AND that same bar also touched TP.
  411|         fb = future[fill_j]
  412|         hi, lo = float(fb.high), float(fb.low)
  413|         entry = box_high if direction == "long" else box_low
  414|         if direction == "long":
  415|             sl_hit, tp_touch = lo <= entry - risk, hi >= entry + reward
  416|         else:
  417|             sl_hit, tp_touch = hi >= entry + risk, lo <= entry - reward
  418|         if sl_hit and tp_touch:
  419|             n_p3 += 1
  420| 
  421|     return {
  422|         "n_straddles": n,
  423|         "n_filled": n_filled,
  424|         "n_ttl_expired": n_ttl,
  425|         "p2_double_edge_cancelled": n_p2,
  426|         "p2_rate": round(n_p2 / n, 6) if n else None,
  427|         "p3_fill_bar_tp_suppressed": n_p3,
  428|         "p3_rate_of_filled": round(n_p3 / n_filled, 6) if n_filled else None,
  429|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.exit_grid:_cell_key  src/research/exit_grid.py:108  `def _cell_key(sl_m: float, tp_m: float) -> str:`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.path.ambiguity_census:detect_p1  src/research/path/ambiguity_census.py:90  `def detect_p1(outcome) -> bool:`  - The exact P1 signature. See module docstring for the both-directions proof.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0248 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0248 (tier B) - root research.mc_kit.stats:sign
- Intended behaviour (spec):
  [research.mc_kit] (authority: src/research/mc_kit/stats.py module docstring)
  - trade_stats returns {n, gross_mean, net_mean, win_rate, pf} from y_R_gross / y_R_net rows and replaces byte-identical copies in the sujan_crt and mother_range drivers.
  - arm_cells replaces computationally identical agree/disagree cell bodies (same four statistics per side, same null/zero handling), proven equal by a parity floor.
  - sign() is the shared >/</0/None classifier used by the asymmetry, magnitude and mother_range contracts.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sign
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.mc_kit.stats:sign  (src/research/mc_kit/stats.py:98-106)
   98| def sign(x: Optional[float]) -> Optional[int]:
   99|     """`+1` / `-1` / `0` / `None` (`None` in, `None` out) — never raises."""
  100|     if x is None:
  101|         return None
  102|     if x > 0:
  103|         return 1
  104|     if x < 0:
  105|         return -1
  106|     return 0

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


============================== PACKET B-0247 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0247 (tier B) - root research.k23_table.table:permutation_gate
- Intended behaviour (spec):
  [research.k23_table] (authority: src/research/k23_table/table.py module docstring (pre-registration v1 sections 4-8))
  - Cells = (heuristic, bin, direction). S1 is vs the direction-matched pooled base, S2 vs the pooled long-only control; joint block bootstrap under two block schemes (A episode, B fixed 40-bar); reported CI = the LOWER of the two lower bounds, reported p = the LARGER p.
  - BH-FDR over eligible discovery cells; the holdout is read only after discovery verdicts exist.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): permutation_gate -> discovery_table -> _boot -> bh_pass
- Called from: research.k23_table.table:holdout_table, research.k23_table.table:planted_gate

CODE (only these functions are under review; STUBS are context only)
### research.k23_table.table:permutation_gate  (src/research/k23_table/table.py:221-242)
  221| def permutation_gate(part: Partition, cells: list[dict], y: dict, valid: dict, state: np.ndarray,
  222|                      n_perm: int = 200) -> dict:
  223|     """Permute whole-episode y-vectors within discovery (blocks intact) and count BH passes."""
  224|     bars = part.bars
  225|     ep = episode_ids(state)[bars]
  226|     uniq = np.unique(ep)
  227|     segs = {u: np.flatnonzero(ep == u) for u in uniq}
  228|     rng = np.random.default_rng(SEED + 999)
  229|     passes = []
  230|     for _ in range(n_perm):
  231|         order = rng.permutation(uniq)
  232|         idx = np.concatenate([segs[u] for u in order])
  233|         yp = {}
  234|         for d in DIRS:
  235|             arr = y[d].copy()
  236|             arr[bars] = y[d][bars][idx]
  237|             yp[d] = arr
  238|         dd = discovery_table(part, cells, yp, valid)
  239|         passes.append(int((dd["bh"] & (dd["S1_lo"] > 0)).sum()))
  240|     passes = np.array(passes)
  241|     return {"n_perm": n_perm, "mean_bh_passes": float(passes.mean()),
  242|             "share_zero": float((passes == 0).mean()), "max": int(passes.max())}

### research.k23_table.table:discovery_table  (src/research/k23_table/table.py:162-178)
  162| def discovery_table(part: Partition, cells: list[dict], y: dict, valid: dict) -> pd.DataFrame:
  163|     r = _boot(part, cells, y, valid)
  164|     df = pd.DataFrame({
  165|         "h": [c["h"] for c in cells], "bin": [c["bin"] for c in cells], "dir": [c["dir"] for c in cells],
  166|         "n": r["n"], "n_ep": r["n_ep"], "cell_mean": r["cm"], "base": r["base"],
  167|         "S1": r["S1"], "S1_lo": r["S1_lo"], "S1_p": r["S1_p"],
  168|         "S2": r["S2"], "S2_lo": r["S2_lo"], "cm_lo": r["cm_lo"],
  169|     })
  170|     df["eligible"] = (df["n"] >= MIN_UNITS) & (df["n_ep"] >= MIN_EPISODES)
  171|     df["q"] = np.nan
  172|     df["bh"] = False
  173|     e = df["eligible"].to_numpy()
  174|     if e.any():
  175|         rej, q = bh_pass(df.loc[e, "S1_p"].to_numpy())
  176|         df.loc[e, "q"] = q
  177|         df.loc[e, "bh"] = rej
  178|     return df

### research.k23_table.table:_boot  (src/research/k23_table/table.py:97-148)
   97| def _boot(part: Partition, cells: list[dict], y: dict[str, np.ndarray], valid: dict[str, np.ndarray],
   98|           need_ci: bool = True) -> dict:
   99|     """Point estimates + two-scheme bootstrap stats for the cells of ONE partition."""
  100|     bars = part.bars
  101|     out = {"n": [], "cm": [], "S1": [], "S2": [], "base": [], "long": [],
  102|            "S1_lo": [], "S1_p": [], "S2_lo": [], "cm_lo": [], "n_ep": []}
  103|     yb = {d: y[d][bars] for d in DIRS}
  104|     vb = {d: valid[d][bars] for d in DIRS}
  105|     yv = {d: np.where(vb[d], yb[d], 0.0) for d in DIRS}
  106|     base_pt = {d: yv[d][vb[d]].sum() / vb[d].sum() for d in DIRS}
  107|     long_pt = base_pt["long"]
  108|     cm_mask = np.stack([c["mask"][bars] for c in cells], axis=1)
  109|     ncell = len(cells)
  110|     n_units = cm_mask.sum(0)
  111|     dirs_of = np.array([c["dir"] for c in cells])
  112|     ysel = np.where(dirs_of[None, :] == "long", yv["long"][:, None], yv["short"][:, None])
  113|     sums = (cm_mask * ysel).sum(0)
  114|     cm_pt = np.where(n_units > 0, sums / np.maximum(n_units, 1), np.nan)
  115|     base_c = np.where(dirs_of == "long", base_pt["long"], base_pt["short"])
  116|     res = {"n": n_units, "cm": cm_pt, "base": base_c, "S1": cm_pt - base_c, "S2": cm_pt - long_pt}
  117|     # distinct episodes with units in the cell (scheme A)
  118|     biA = part.scheme["A"]["bi"]
  119|     res["n_ep"] = np.array([len(np.unique(biA[cm_mask[:, j]])) for j in range(ncell)])
  120|     if not need_ci:
  121|         return res
  122|     lo1 = np.full(ncell, np.inf); lo2 = np.full(ncell, np.inf); lom = np.full(ncell, np.inf)
  123|     p1 = np.zeros(ncell)
  124|     Cs = sparse.csr_matrix(cm_mask.astype(np.float64))
  125|     for s in ("A", "B"):
  126|         sc = part.scheme[s]
  127|         Bm, W = sc["Bm"], sc["W"]
  128|         Nc = np.asarray((Bm.T @ Cs).todense())
  129|         SYc = np.asarray((Bm.T @ sparse.csr_matrix(cm_mask * ysel)).todense())
  130|         num, den = W @ SYc, W @ Nc
  131|         with np.errstate(divide="ignore", invalid="ignore"):
  132|             cmb = num / den
  133|             baseb = {}
  134|             for d in DIRS:
  135|                 Bd = np.asarray(Bm.T @ vb[d].astype(np.float64)).ravel()
  136|                 Sd = np.asarray(Bm.T @ (yv[d] * vb[d])).ravel()
  137|                 baseb[d] = (W @ Sd) / (W @ Bd)
  138|         base_b = np.where(dirs_of[None, :] == "long", baseb["long"][:, None], baseb["short"][:, None])
  139|         S1b = cmb - base_b
  140|         S2b = cmb - baseb["long"][:, None]
  141|         lo1 = np.minimum(lo1, np.nanpercentile(S1b, 2.5, axis=0))
  142|         lo2 = np.minimum(lo2, np.nanpercentile(S2b, 2.5, axis=0))
  143|         lom = np.minimum(lom, np.nanpercentile(cmb, 2.5, axis=0))
  144|         fin = np.isfinite(S1b).sum(0)
  145|         pj = (1.0 + np.nansum(S1b <= 0.0, axis=0)) / (fin + 1.0)
  146|         p1 = np.maximum(p1, pj)
  147|     res.update({"S1_lo": lo1, "S2_lo": lo2, "cm_lo": lom, "S1_p": p1})
  148|     return res

### research.k23_table.table:bh_pass  (src/research/k23_table/table.py:151-159)
  151| def bh_pass(p: np.ndarray, q: float = Q_FDR) -> tuple[np.ndarray, np.ndarray]:
  152|     """BH step-up. Returns (reject mask, adjusted q-values)."""
  153|     m = len(p)
  154|     order = np.argsort(p)
  155|     ranked = p[order] * m / (np.arange(m) + 1.0)
  156|     qadj = np.minimum.accumulate(ranked[::-1])[::-1]
  157|     qadj = np.minimum(qadj, 1.0)
  158|     out_q = np.empty(m); out_q[order] = qadj
  159|     return out_q <= q, out_q
STUBS (callees outside this flow - signature + first docstring line only)
- research.k23_table.heuristics:episode_ids  src/research/k23_table/heuristics.py:67  `def episode_ids(state: np.ndarray) -> np.ndarray:`  - Maximal contiguous run of engine_state_after = one episode (block scheme A).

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


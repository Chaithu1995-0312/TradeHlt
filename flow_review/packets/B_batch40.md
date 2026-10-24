
============================== PACKET B-0347 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0347 (tier B) - root research.state_entry.evaluate:evaluate
- Intended behaviour (spec):
  [research.state_entry.evaluate] (authority: src/research/state_entry/evaluate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Split, family correction, controls and verdicts (MC-STATEENTRY splits + metrics).
  - Verdict ladder for one PRIMARY-arm cell (entry_kind x direction x geometry x horizon), evaluated in order and short-circuiting at the first failure — the controls are only drawn for cells that already cleared (1)-(3), which is equivalent to the contract's "POSITIVE only if ALL hold" and keeps 100 random draws off cells that cannot pass:
  - INSUFFICIENT train n < 30 (outside the BH family) or holdout n < 30 NEGATIVE train mean_net <= 0 NOT_SIGNIFICANT does not survive BH-FDR (q=0.10) on train HOLDOUT_FAIL holdout mean_net <= 0 FAILS_CONTROL (short cells) holdout mean_net does not beat long_only, or beats random_entry in fewer than 95 of 100 seeded draws POSITIVE every clause holds. Information only (Authority Ladder rung 1).
  [research.state_entry.walk] (authority: src/research/state_entry/walk.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - EntryUnit -> R under the SEM-017 two-target object (MC-STATEENTRY labels + exits).
  - Two exit ARMS, one kernel (``research.oracle.multi_tp_walk``):
  - close_only (PRIMARY) every forward bar is fed with open=high=low=close plus AdverseFill(model_gaps=True). A stop fires only when a bar CLOSES at/through it and fills at that close (losses can exceed -1R); a target fires only on a close at/through it and fills at the level. No intrabar ordering is assumed. sl_first (REFERENCE) real high/low, tie_break="production" (SL-first, F-088).
  - Two GEOMETRY arms: ``structural`` (the engine's own stop arithmetic) and ``fixed_atr`` (the oracle labeler's fixed_atr arm). Both are mirrored, not imported, so this module stays a pure function of its inputs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk_unit -> random_entry_beats [i] -> atr_at
- Called from: research.state_entry.evaluate:_walk_synthetic, research.state_entry.evaluate:evaluate, research.state_entry.walk:unit_levels, research.state_entry.walk:walk_all

CODE (only these functions are under review; STUBS are context only)
### research.state_entry.walk:walk_unit  (src/research/state_entry/walk.py:117-136)
  117| def walk_unit(unit: EntryUnit, levels: Levels, bars: Sequence[Bar], *, arm: str,
  118|               horizon: int, partial_fraction: float):
  119|     """One multi_tp_walk over the ``horizon`` bars strictly after the entry bar.
  120| 
  121|     ``bars`` must already be the arm's view (``close_only_bars`` for the primary arm).
  122|     Returns None when the corpus has fewer than ``horizon`` forward bars.
  123|     """
  124|     start = unit.entry_row + 1
  125|     future = bars[start: start + horizon]
  126|     if len(future) < horizon:
  127|         return None
  128|     return multi_tp_walk(
  129|         levels.entry, unit.direction, levels.sl, levels.tp1, levels.tp2, future,
  130|         partial_fraction=partial_fraction,
  131|         tie_break=TIE_BREAK_PRODUCTION,
  132|         trail_fraction=_TRAIL_FRACTION,
  133|         max_forward=horizon,
  134|         adverse_fill=_CLOSE_ONLY_FILL,
  135|         entry_index=unit.entry_row,
  136|     )

### research.state_entry.evaluate:random_entry_beats  (src/research/state_entry/evaluate.py:123-152)
  123| def random_entry_beats(hold_rows: Sequence[dict], cell_mean: float, bars, bars_view,
  124|                        hold_start: int, g: Geometry, cost_model) -> tuple[int, list[float]]:
  125|     """Seeds (of 100) whose matched random draw the cell beats. Matched on direction,
  126|     hour-of-day and stop distance in ATR units; ATR taken at the DRAWN bar."""
  127|     horizon = hold_rows[0]["horizon"]
  128|     last = len(bars) - horizon - 1
  129|     by_hour: dict[int, list[int]] = defaultdict(list)
  130|     for i in range(max(hold_start, 1), last + 1):
  131|         by_hour[bars[i].timestamp.hour].append(i)
  132|     beats, means = 0, []
  133|     for s in range(N_RANDOM_SEEDS):
  134|         rng = random.Random(SEED + s)
  135|         ys = []
  136|         for r in hold_rows:
  137|             pool = by_hour.get(r["hour"]) or []
  138|             if not pool:
  139|                 continue
  140|             row = rng.choice(pool)
  141|             a = atr_at(bars, row)
  142|             if not a > 0:
  143|                 continue
  144|             y = _walk_synthetic(bars_view, row, r["direction"], r["sl_atr"] * a,
  145|                                 g, horizon, cost_model)
  146|             if y is not None:
  147|                 ys.append(y)
  148|         m = sum(ys) / len(ys) if ys else None
  149|         means.append(m)
  150|         if m is not None and cell_mean > m:
  151|             beats += 1
  152|     return beats, means
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.multi_tp_walk:multi_tp_walk  src/research/oracle/multi_tp_walk.py:143  `def multi_tp_walk(`  - Walk `future` under the SEM-017 two-target partial-exit geometry.
- research.state_entry.evaluate:_walk_synthetic  src/research/state_entry/evaluate.py:97  `def _walk_synthetic(bars_view: Sequence[Bar], row: int, direction: str, risk: float,`  - A control trade: same stop distance and R multiples, any bar, any direction.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): atr_at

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


============================== PACKET B-0348 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0348 (tier B) - root research.structural_asymmetry:seed_for
- Intended behaviour (spec):
  [research.structural_asymmetry] (authority: src/research/structural_asymmetry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - structural_asymmetry.py — Program 2 / Phase E1 pure core: forward asymmetry of a structural-event population, measured PURELY (no exits, no RR, no expectancy).
  - Measures only raw forward price geometry from an anchor t0, in the continuation direction: * multi-horizon MFE_r / MAE_r at h ∈ {1,2,4,8,16} bars (running max-favorable / min-adverse ÷ ATR), * symmetric first-hit barrier race at L ∈ {0.25,0.5,1.0}R — does price touch +L or −L first (conservative SL-before-TP tie-break inside a bar) within the barrier window.
  - The question is asymmetry, never profitability: E[MFE] vs E[MAE], and P(+L first) vs P(−L first), of the COMPLETED sweep→displacement→retest population vs four controls (esp. the sweep-only control D).
  - Pure & deterministic: numpy + stdlib, seeded permutations, no spine import, no I/O.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): seed_for -> measure_path [i] -> _dir_sign -> aggregate [i] -> _mean -> _wilson_halfwidth
- Called from: research.structural_asymmetry:_excursion_asym, scripts.research.phase_e_structural_asymmetry:_calibration, scripts.research.phase_e_structural_asymmetry:_measure_events, scripts.research.phase_e_structural_asymmetry:_measure_idx_dir, scripts.research.phase_e_structural_asymmetry:main

CODE (only these functions are under review; STUBS are context only)
### research.structural_asymmetry:measure_path  (src/research/structural_asymmetry.py:43-78)
   43| def measure_path(entry: float, direction, atr: float, future: Sequence,
   44|                  *, horizons: Sequence[int] = HORIZONS_DEFAULT,
   45|                  levels: Sequence[float] = LEVELS_DEFAULT) -> PathMeasure:
   46|     """Exit-agnostic forward geometry from t0 (= entry close), continuation direction. Never closes a
   47|     position — records excursions + the first symmetric barrier touched. Barrier window = max(horizons)."""
   48|     sign = _dir_sign(direction)
   49|     risk = atr if atr > 0 else float("nan")
   50|     hmax = max(horizons)
   51|     mfe = {h: 0.0 for h in horizons}
   52|     mae = {h: 0.0 for h in horizons}
   53|     first_hit = {L: 0 for L in levels}
   54|     done = {L: False for L in levels}
   55|     run_fav = 0.0
   56|     run_adv = 0.0
   57|     bars = list(future)[:hmax]
   58|     for k, bar in enumerate(bars, start=1):
   59|         hi, lo = float(bar.high), float(bar.low)
   60|         fav = ((hi - entry) if sign > 0 else (entry - lo)) / risk   # max favorable this bar (R)
   61|         adv = ((lo - entry) if sign > 0 else (entry - hi)) / risk   # max adverse this bar (R, <=0)
   62|         run_fav = max(run_fav, fav)
   63|         run_adv = min(run_adv, adv)
   64|         for h in horizons:
   65|             if k <= h:
   66|                 mfe[h] = max(mfe[h], run_fav)
   67|                 mae[h] = min(mae[h], run_adv)
   68|         # symmetric first-hit (conservative: if a bar touches both ±L, count −L first)
   69|         for L in levels:
   70|             if done[L]:
   71|                 continue
   72|             if adv <= -L:
   73|                 first_hit[L] = -1; done[L] = True
   74|             elif fav >= L:
   75|                 first_hit[L] = +1; done[L] = True
   76|     return PathMeasure(mfe_r={h: round(mfe[h], 6) for h in horizons},
   77|                        mae_r={h: round(mae[h], 6) for h in horizons},
   78|                        first_hit=first_hit)

### research.structural_asymmetry:aggregate  (src/research/structural_asymmetry.py:87-110)
   87| def aggregate(measures: Sequence[PathMeasure], *, horizons=HORIZONS_DEFAULT, levels=LEVELS_DEFAULT) -> dict:
   88|     """Per-horizon excursion asymmetry + per-level first-hit asymmetry for a population."""
   89|     n = len(measures)
   90|     out = {"n": n, "excursion": {}, "first_hit": {}}
   91|     for h in horizons:
   92|         mfe = [m.mfe_r[h] for m in measures]
   93|         mae = [m.mae_r[h] for m in measures]
   94|         out["excursion"][str(h)] = {
   95|             "mfe_r": round(_mean(mfe), 6), "mae_r": round(_mean(mae), 6),
   96|             "asymmetry": round(_mean(mfe) + _mean(mae), 6),   # E[MFE] − E[|MAE|] = E[MFE]+E[MAE(neg)]
   97|         }
   98|     for L in levels:
   99|         hits = [m.first_hit[L] for m in measures]
  100|         n_plus = sum(1 for x in hits if x > 0)
  101|         n_minus = sum(1 for x in hits if x < 0)
  102|         decided = n_plus + n_minus
  103|         p_plus = (n_plus / n) if n else float("nan")
  104|         p_minus = (n_minus / n) if n else float("nan")
  105|         out["first_hit"][str(L)] = {
  106|             "n": n, "decided": decided, "p_plus": round(p_plus, 6), "p_minus": round(p_minus, 6),
  107|             "delta": round(p_plus - p_minus, 6),
  108|             "ci_halfwidth": round(_wilson_halfwidth(n_plus, decided), 6) if decided else None,
  109|         }
  110|     return out

### research.structural_asymmetry:_wilson_halfwidth  (src/research/structural_asymmetry.py:113-120)
  113| def _wilson_halfwidth(k: int, n: int, z: float = 1.96) -> float:
  114|     """Wilson-interval half-width for a proportion k/n (power diagnostic). 1.0 (max) if n==0."""
  115|     if n <= 0:
  116|         return 1.0
  117|     p = k / n
  118|     denom = 1.0 + z * z / n
  119|     half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
  120|     return half
TRIVIAL (omitted, <= 4 lines): seed_for, _dir_sign, _mean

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


============================== PACKET B-0349 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0349 (tier B) - root research.structural_asymmetry:permutation_vs_control
- Intended behaviour (spec):
  [research.structural_asymmetry] (authority: src/research/structural_asymmetry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - structural_asymmetry.py — Program 2 / Phase E1 pure core: forward asymmetry of a structural-event population, measured PURELY (no exits, no RR, no expectancy).
  - Measures only raw forward price geometry from an anchor t0, in the continuation direction: * multi-horizon MFE_r / MAE_r at h ∈ {1,2,4,8,16} bars (running max-favorable / min-adverse ÷ ATR), * symmetric first-hit barrier race at L ∈ {0.25,0.5,1.0}R — does price touch +L or −L first (conservative SL-before-TP tie-break inside a bar) within the barrier window.
  - The question is asymmetry, never profitability: E[MFE] vs E[MAE], and P(+L first) vs P(−L first), of the COMPLETED sweep→displacement→retest population vs four controls (esp. the sweep-only control D).
  - Pure & deterministic: numpy + stdlib, seeded permutations, no spine import, no I/O.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): permutation_vs_control -> _excursion_asym -> _firsthit_delta
- Called from: scripts.research.phase_e_structural_asymmetry:main

CODE (only these functions are under review; STUBS are context only)
### research.structural_asymmetry:permutation_vs_control  (src/research/structural_asymmetry.py:137-159)
  137| def permutation_vs_control(test: Sequence[PathMeasure], control: Sequence[PathMeasure],
  138|                            *, stat: str, key, n_permutations: int, seed: int) -> tuple[float, float]:
  139|     """One-sided permutation: is the test population's asymmetry > the control's? `stat` ∈
  140|     {'excursion','first_hit'}; `key` = horizon (int) or level (float). Returns (observed_delta, p)."""
  141|     if stat == "excursion":
  142|         f = lambda ms: _excursion_asym(ms, key)
  143|     else:
  144|         f = lambda ms: _firsthit_delta(ms, key)
  145|     nt = len(test)
  146|     if nt == 0 or len(control) == 0:
  147|         return float("nan"), 1.0
  148|     obs = f(list(test)) - f(list(control))
  149|     pool = list(test) + list(control)
  150|     rng = np.random.default_rng(seed)
  151|     idx = np.arange(len(pool))
  152|     ge = 0
  153|     for _ in range(n_permutations):
  154|         rng.shuffle(idx)
  155|         t = [pool[i] for i in idx[:nt]]
  156|         c = [pool[i] for i in idx[nt:]]
  157|         if (f(t) - f(c)) >= obs:
  158|             ge += 1
  159|     return round(obs, 6), (ge + 1) / (n_permutations + 1)

### research.structural_asymmetry:_firsthit_delta  (src/research/structural_asymmetry.py:128-134)
  128| def _firsthit_delta(measures, L) -> float:
  129|     n = len(measures)
  130|     if not n:
  131|         return float("nan")
  132|     p_plus = sum(1 for m in measures if m.first_hit[L] > 0) / n
  133|     p_minus = sum(1 for m in measures if m.first_hit[L] < 0) / n
  134|     return p_plus - p_minus
STUBS (callees outside this flow - signature + first docstring line only)
- research.structural_asymmetry:_mean  src/research/structural_asymmetry.py:82  `def _mean(xs) -> float:`
TRIVIAL (omitted, <= 4 lines): _excursion_asym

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


============================== PACKET B-0350 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0350 (tier B) - root research.sujan_crt.__main__:main
- Intended behaviour (spec):
  [research.sujan_crt.__main__] (authority: src/research/sujan_crt/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - python -m research.sujan_crt --out docs/research-readiness/sujan_crt/mc_sujan_xauusd_m15_v1
  [research.sujan_crt.driver] (authority: src/research/sujan_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-SUJAN-XAUUSD-M15-V1 driver. Bindings frozen in the sealed instance.
  - PRIMARY admission is SEM-031 R4 (nested vetoes). SEM-023 score is diagnostic. F-083: split, embargo, purge, and controls are executed here, not merely declared.
  [research.sujan_crt.geometry] (authority: src/research/sujan_crt/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 primitives: calendar parents, SP-001 sweep, SP-002 displacement, return, RR.
  - No CRT engine. No ParentCRT C1/C2/C3. No visual_crt. Thresholds live on VetoParams (docs/research/sujan_veto_chain_object.md). No silent defaults.
  [research.sujan_crt.vetoes] (authority: src/research/sujan_crt/vetoes.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 nested veto chain. Conjunction is admission. SEM-023 never gates.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_bars -> _atr_series -> detect_funnel_entries -> closed_parents -> _all_levels -> parent_levels
- Called from: research.sujan_crt.vetoes:detect_veto_chain_entries
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.__main__:main  (src/research/sujan_crt/__main__.py:10-21)
   10| def main() -> int:
   11|     p = argparse.ArgumentParser(description="MC-SUJAN-XAUUSD-M15-V1 SEM-031 funnel measurement")
   12|     p.add_argument("--corpus", default=str(CORPUS))
   13|     p.add_argument("--out", default="docs/research-readiness/sujan_crt/mc_sujan_xauusd_m15_v1")
   14|     args = p.parse_args()
   15|     report = run(Path(args.corpus))
   16|     write_report(report, Path(args.out))
   17|     print(
   18|         f"verdict={report['verdict']} holdout_n={report['holdout']['n']} "
   19|         f"detected={report['detected_funnel']}"
   20|     )
   21|     return 0

### research.sujan_crt.driver:run  (src/research/sujan_crt/driver.py:132-329)
  132| def run(
  133|     corpus: Path = CORPUS,
  134|     *,
  135|     instrument: str = "XAUUSD",
  136| ) -> dict[str, Any]:
  137|     admitted = corpus_load(corpus, instrument)   # SSOT: identity + sequence check + bytes
  138|     bars = load_bars(admitted)
  139|     n_bars = len(bars)
  140|     boundary = int(n_bars * 0.75)
  141|     embargo = HORIZON_BARS
  142|     atr = _atr_series(bars)
  143|     funnel = detect_funnel_entries(bars, PARAMS, atr, admitted.calendar)
  144|     adverse = AdverseFill(stop_slippage=0.09, model_gaps=True)
  145| 
  146|     ledger: list[dict[str, Any]] = []
  147|     purged = 0
  148|     for c in funnel:
  149|         if c.entry_index + HORIZON_BARS > n_bars:
  150|             continue
  151|         crosses = (c.entry_index < boundary <= c.entry_index + HORIZON_BARS)
  152|         in_embargo = boundary - embargo <= c.entry_index < boundary
  153|         if crosses or in_embargo:
  154|             purged += 1
  155|             continue
  156|         split = "holdout" if c.entry_index >= boundary else "train"
  157|         sig = _signal(c, instrument)
  158|         out = _walk(sig, bars, adverse)
  159|         if out is None:
  160|             continue
  161|         ledger.append(_row(c, out, split))
  162| 
  163|     def _rung_split(rung: str, split: str) -> list[dict[str, Any]]:
  164|         return [r for r in ledger if r["split"] == split and rung in r["rungs"]]
  165| 
  166|     funnel_stats = {
  167|         rung: {"train": _stats(_rung_split(rung, "train")), "holdout": _stats(_rung_split(rung, "holdout"))}
  168|         for rung in RUNGS
  169|     }
  170|     primary_h = _rung_split("R4", "holdout")
  171|     rho = _lag1_corr([float(r["y_R_net"]) for r in primary_h])
  172|     h_stats = _stats(primary_h)
  173| 
  174|     # Control 1: random_entry, 100 seeds, same n and direction mix and geometry.
  175|     rng_templates = primary_h
  176|     eligible = [
  177|         i for i in range(n_bars)
  178|         if i >= boundary and i + HORIZON_BARS <= n_bars and i >= boundary
  179|     ]
  180|     random_beats = 0
  181|     random_means: list[float] = []
  182|     n_ctl = len(rng_templates)
  183|     if n_ctl and eligible:
  184|         dirs = [r["direction"] for r in rng_templates]
  185|         for s in range(N_RANDOM_SEEDS):
  186|             rng = random.Random(SEED + s)
  187|             picks = [rng.choice(eligible) for _ in range(n_ctl)]
  188|             nets: list[float] = []
  189|             for k, idx in enumerate(picks):
  190|                 tmpl = rng_templates[k]
  191|                 bar = bars[idx]
  192|                 risk = float(tmpl["risk"])
  193|                 reward = abs(float(tmpl["target"]) - float(tmpl["entry"]))
  194|                 direction = dirs[k]
  195|                 entry = bar.close
  196|                 sl = entry - risk if direction == "long" else entry + risk
  197|                 tp = entry + reward if direction == "long" else entry - reward
  198|                 sig = Signal(
  199|                     instrument=instrument,
  200|                     timestamp=bar.timestamp,
  201|                     entry_index=bar.index,
  202|                     direction=direction,
  203|                     entry=entry,
  204|                     sl_atr_mult=1.0,
  205|                     tp_atr_mult=(reward / risk) if risk else 1.0,
  206|                     atr=risk,
  207|                     meta={"control": "random_entry", "seed": SEED + s},
  208|                 )
  209|                 out = _walk(sig, bars, adverse)
  210|                 if out is None:
  211|                     continue
  212|                 nets.append(_XAU_COST.net_rr(
  213|                     out.rr_achieved, entry, risk,
  214|                     exit_kind=_exit_kind(out.outcome),
  215|                     direction=direction,
  216|                 ))
  217|             if not nets:
  218|                 continue
  219|             mean = sum(nets) / len(nets)
  220|             random_means.append(mean)
  221|             if h_stats["net_mean"] is not None and h_stats["net_mean"] > mean:
  222|                 random_beats += 1
  223| 
  224|     # Control 2: long_only on PRIMARY holdout bars.
  225|     long_only_nets: list[float] = []
  226|     for r in primary_h:
  227|         entry = float(r["entry"])
  228|         risk = float(r["risk"])
  229|         reward = abs(float(r["target"]) - entry)
  230|         sig = Signal(
  231|             instrument=instrument,
  232|             timestamp=_parse_ts(r["timestamp"]),
  233|             entry_index=int(r["entry_index"]),
  234|             direction="long",
  235|             entry=entry,
  236|             sl_atr_mult=1.0,
  237|             tp_atr_mult=(reward / risk) if risk else 1.0,
  238|             atr=risk,
  239|             meta={"control": "long_only"},
  240|         )
  241|         out = _walk(sig, bars, adverse)
  242|         if out is None:
  243|             continue
  244|         long_only_nets.append(_XAU_COST.net_rr(
  245|             out.rr_achieved, entry, risk,
  246|             exit_kind=_exit_kind(out.outcome),
  247|             direction="long",
  248|         ))
  249|     lo_mean = (sum(long_only_nets) / len(long_only_nets)) if long_only_nets else None
  250| 
  251|     # Control 3: funnel_matched — n from R3 holdout (isolates SEM-025).
  252|     r3_h = _rung_split("R3", "holdout")
  253|     fm_nets: list[float] = []
  254|     if r3_h and n_ctl:
  255|         rng = random.Random(SEED)
  256|         picks = [rng.choice(r3_h) for _ in range(n_ctl)]
  257|         fm_nets = [float(p["y_R_net"]) for p in picks]
  258|     fm_mean = (sum(fm_nets) / len(fm_nets)) if fm_nets else None
  259| 
  260|     gate = {
  261|         "n_ge_30": h_stats["n"] >= 30,
  262|         "net_mean_gt_0": bool(h_stats["net_mean"] is not None and h_stats["net_mean"] > 0),
  263|         "pf_gt_1": bool(h_stats["pf"] is not None and h_stats["pf"] > 1),
  264|         "beats_long_only": bool(
  265|             h_stats["net_mean"] is not None and lo_mean is not None and h_stats["net_mean"] > lo_mean
  266|         ),
  267|         "beats_random_majority": bool(n_ctl and random_beats > 50),
  268|         "beats_funnel_matched": bool(
  269|             h_stats["net_mean"] is not None and fm_mean is not None and h_stats["net_mean"] > fm_mean
  270|         ),
  271|     }
  272|     promote_shaped = all((
  273|         gate["n_ge_30"], gate["net_mean_gt_0"], gate["pf_gt_1"],
  274|         gate["beats_long_only"], gate["beats_random_majority"],
  275|     ))
  276|     if h_stats["n"] < 30:
  277|         verdict = "INSUFFICIENT"
  278|     elif promote_shaped:
  279|         verdict = "DIAGNOSTIC_PASS_NOT_ECONOMIC"
  280|     else:
  281|         verdict = "REJECT"
  282| 
  283|     return {
  284|         "contract_id": CONTRACT_ID,
  285|         "sem_id": SEM_ID,
  286|         "corpus": Path(admitted.path).as_posix(),
  287|         "corpus_sha256": admitted.sha256,
  288|         "dataset_id": admitted.dataset_id,
  289|         "corpus_provenance": admitted.provenance(),
  290|         "n_bars": n_bars,
  291|         "boundary_index": boundary,
  292|         "boundary_timestamp": bars[boundary].timestamp.isoformat(sep=" ") if bars else None,
  293|         "embargo_bars": embargo,
  294|         "purged_cross_boundary": purged,
  295|         "detected_funnel": len(funnel),
  296|         "ledger_n": len(ledger),
  297|         "params": {
  298|             "expansion_min_range_ratio": PARAMS.expansion_min_range_ratio,
  299|             "accumulation_max_range_ratio": PARAMS.accumulation_max_range_ratio,
  300|             "distribution_min_range_ratio": PARAMS.distribution_min_range_ratio,
  301|             "location_tolerance_atr": PARAMS.location_tolerance_atr,
  302|             "rr_floor": PARAMS.rr_floor,
  303|             "max_sweep_age_bars": PARAMS.max_sweep_age_bars,
  304|             "max_return_age_bars": PARAMS.max_return_age_bars,
  305|             "atr_period": ATR_PERIOD,
  306|             "horizon_bars": HORIZON_BARS,
  307|         },
  308|         "funnel": funnel_stats,
  309|         "primary": "R4",
  310|         "holdout": h_stats,
  311|         "train": _stats(_rung_split("R4", "train")),
  312|         "holdout_net_lag1_rho": rho,
  313|         "holdout_effective_n": _effective_n(h_stats["n"], rho),
  314|         "controls": {
  315|             "random_entry_seeds": N_RANDOM_SEEDS,
  316|             "random_entry_r4_beats": random_beats,
  317|             "random_entry_mean_of_means": (sum(random_means) / len(random_means)) if random_means else None,
  318|             "long_only_n": len(long_only_nets),
  319|             "long_only_net_mean": lo_mean,
  320|             "funnel_matched_n": len(fm_nets),
  321|             "funnel_matched_net_mean": fm_mean,
  322|         },
  323|         "gate": gate,
  324|         "verdict": verdict,
  325|         "economic_claims_allowed": False,
  326|         "mt00": "UNRUN",
  327|         "mt01_matrix_coverage": "UNRUN",
  328|         "ledger": ledger,
  329|     }

### research.sujan_crt.vetoes:detect_funnel_entries  (src/research/sujan_crt/vetoes.py:76-195)
   76| def detect_funnel_entries(
   77|     bars: Sequence[Bar],
   78|     params: VetoParams,
   79|     atr: Sequence[float],
   80|     calendar=None,
   81| ) -> list[SujanCandidate]:
   82|     """Nested rungs R0..R4. SEM-023 score is diagnostic and never a rung."""
   83|     if len(atr) != len(bars):
   84|         raise ValueError("atr must be aligned 1:1 with bars")
   85|     if not bars:
   86|         return []
   87| 
   88|     by_rule = {rule: closed_parents(bars, rule, calendar) for rule in MEASURABLE_PARENTS}
   89|     candidates: list[SujanCandidate] = []
   90|     seen_entries: set[int] = set()
   91| 
   92|     for bar in bars:
   93|         visible = {
   94|             rule: [p for p in parents if p.index < bar.index]
   95|             for rule, parents in by_rule.items()
   96|         }
   97|         levels = _all_levels(visible)
   98|         sweep = detect_parent_sweep(bar, _sweep_levels(levels))
   99|         if sweep is None:
  100|             continue
  101|         disp = detect_displacement(bars, sweep, params.max_sweep_age_bars)
  102|         if disp is None:
  103|             continue
  104|         ret = detect_return(bars, disp, params.max_return_age_bars)
  105|         if ret is None or ret.index in seen_entries:
  106|             continue
  107| 
  108|         visible_e = {
  109|             rule: [p for p in parents if p.index < ret.index]
  110|             for rule, parents in by_rule.items()
  111|         }
  112|         d_e = visible_e["D1"]
  113|         if not d_e:
  114|             continue
  115|         entry = ret.close
  116|         stop = structural_stop(disp)
  117|         target = daily_target(d_e[-1], sweep.direction)
  118|         rr = reward_to_risk(entry, stop, target)
  119|         if rr is None:
  120|             continue
  121|         atr_i = float(atr[ret.index])
  122|         if atr_i <= 0:
  123|             continue
  124| 
  125|         loc_ok, loc_kind = location_admitted(
  126|             entry,
  127|             _all_levels(visible_e),
  128|             entry_index=ret.index,
  129|             atr=atr_i,
  130|             tolerance_atr=params.location_tolerance_atr,
  131|         )
  132|         d_bias = body_bias(d_e[-1])
  133|         daily_ok = d_bias == sweep.direction
  134|         w_e = visible_e["W1"]
  135|         mn_e = visible_e["MN1"]
  136|         h4_e = visible_e["H4"]
  137|         w_state_e = _state(w_e, params)
  138|         d_state_e = _state(d_e, params)
  139|         not_chase = not (
  140|             w_state_e is HTFState.EXPANSION and d_state_e is HTFState.EXPANSION
  141|         )
  142|         mn_ok = bool(
  143|             mn_e
  144|             and w_e
  145|             and body_bias(mn_e[-1]) == sweep.direction
  146|             and body_bias(w_e[-1]) == sweep.direction
  147|         )
  148|         rr_ok = rr >= params.rr_floor
  149| 
  150|         rungs = ["R0"]
  151|         if loc_ok:
  152|             rungs.append("R1")
  153|         if loc_ok and daily_ok and not_chase:
  154|             rungs.append("R2")
  155|         if loc_ok and daily_ok and not_chase and mn_ok:
  156|             rungs.append("R3")
  157|         if loc_ok and daily_ok and not_chase and mn_ok and rr_ok:
  158|             rungs.append("R4")
  159| 
  160|         h4_state = _state(h4_e, params)
  161|         size_hint = "full" if h4_state is HTFState.ACCUMULATION else "half"
  162|         score = alignment_score(
  163|             monthly_aligned=mn_ok,
  164|             weekly_aligned=bool(w_e) and body_bias(w_e[-1]) == sweep.direction,
  165|             daily_objective_clear=daily_ok,
  166|             htf_location=bool(loc_ok),
  167|             liquidity_sweep=True,
  168|             rejection_block=False,
  169|             displacement=True,
  170|             bos_choch=False,
  171|         )
  172|         candidates.append(
  173|             SujanCandidate(
  174|                 entry_index=ret.index,
  175|                 timestamp=ret.timestamp,
  176|                 direction=sweep.direction,
  177|                 entry=entry,
  178|                 stop=stop,
  179|                 target=target,
  180|                 rr=rr,
  181|                 location_kind=loc_kind or "",
  182|                 size_hint=size_hint,
  183|                 romeo_clock="UNUSED",
  184|                 alignment_score=score,
  185|                 weekly_state=w_state_e.value if w_state_e is not None else "UNKNOWN",
  186|                 daily_state=d_state_e.value if d_state_e is not None else "UNKNOWN",
  187|                 h4_state=h4_state.value if h4_state is not None else "UNKNOWN",
  188|                 sweep=sweep,
  189|                 displacement=disp,
  190|                 rungs=tuple(rungs),
  191|                 max_rung=rungs[-1],
  192|             )
  193|         )
  194|         seen_entries.add(ret.index)
  195|     return candidates

### research.sujan_crt.geometry:closed_parents  (src/research/sujan_crt/geometry.py:84-118)
   84| def closed_parents(bars: Sequence[Bar], rule: str, calendar=None) -> list[Bar]:
   85|     """Calendar-true closed parents. The in-progress bucket is dropped. Bars are canonical UTC;
   86|     `calendar` (features.market_calendar) defines the market day (None = UTC grid)."""
   87|     if not bars:
   88|         return []
   89|     groups: list[tuple[object, list[Bar]]] = []
   90|     current_key = None
   91|     bucket: list[Bar] = []
   92|     for b in bars:
   93|         key = period_key(b.timestamp, rule, calendar)
   94|         if current_key is None:
   95|             current_key = key
   96|             bucket = [b]
   97|             continue
   98|         if key != current_key:
   99|             groups.append((current_key, bucket))
  100|             current_key = key
  101|             bucket = [b]
  102|         else:
  103|             bucket.append(b)
  104|     out: list[Bar] = []
  105|     for i, (key, chunk) in enumerate(groups):
  106|         ts = period_start(key, rule, calendar)
  107|         out.append(
  108|             Bar(
  109|                 timestamp=ts,
  110|                 open=chunk[0].open,
  111|                 high=max(x.high for x in chunk),
  112|                 low=min(x.low for x in chunk),
  113|                 close=chunk[-1].close,
  114|                 volume=sum(x.volume for x in chunk),
  115|                 index=chunk[-1].index,
  116|             )
  117|         )
  118|     return out

### research.sujan_crt.geometry:parent_levels  (src/research/sujan_crt/geometry.py:121-131)
  121| def parent_levels(parents: Sequence[Bar], kind_prefix: str) -> list[tuple[str, float, int]]:
  122|     """(kind, price, formed_at_index) for high / low / mid of the last closed parent."""
  123|     if not parents:
  124|         return []
  125|     last = parents[-1]
  126|     mid = (last.high + last.low) / 2.0
  127|     return [
  128|         (f"{kind_prefix}_high", last.high, last.index),
  129|         (f"{kind_prefix}_low", last.low, last.index),
  130|         (f"{kind_prefix}_mid", mid, last.index),
  131|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- research.sujan_crt.driver:write_report  src/research/sujan_crt/driver.py:332  `def write_report(report: dict[str, Any], out_dir: Path) -> None:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.sujan_crt.driver:_signal  src/research/sujan_crt/driver.py:59  `def _signal(c: SujanCandidate, instrument: str) -> Signal:`
- research.sujan_crt.driver:_walk  src/research/sujan_crt/driver.py:75  `def _walk(sig: Signal, bars: list[Bar], adverse: AdverseFill) -> Any:`
- research.sujan_crt.driver:_row  src/research/sujan_crt/driver.py:102  `def _row(c: SujanCandidate, out: Any, split: str) -> dict[str, Any]:`
- research.mc_kit.stats:trade_stats  src/research/mc_kit/stats.py:23  `def trade_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:`  - {n, gross_mean, net_mean, win_rate, pf} from `y_R_gross`/`y_R_net` on each row.
- research.sujan_crt.driver:_lag1_corr  src/research/sujan_crt/driver.py:79  `def _lag1_corr(xs: list[float]) -> float | None:`
- research.mc_kit.trade:exit_kind  src/research/mc_kit/trade.py:40  `def exit_kind(outcome: str) -> str:`  - `Outcome.outcome` ('TP_HIT'|'SL_HIT'|anything else) -> the 3-value exit-kind vocabulary
- research.mc_kit.bars:parse_ts_iso19  src/research/mc_kit/bars.py:29  `def parse_ts_iso19(raw: str) -> datetime:`  - `"2026-01-01T00:00:00..."` or `"2026-01-01 00:00:00..."` -> the first 19 chars, ISO-parsed.
- research.sujan_crt.driver:_effective_n  src/research/sujan_crt/driver.py:92  `def _effective_n(n: int, rho: float | None) -> float | None:`
- research.mc_kit.bars:load_bars  src/research/mc_kit/bars.py:39  `def load_bars(`  - Turn the authoritative corpus into `[bar_cls(...), ...]`, index-stamped.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): load_bars, _atr_series, _all_levels

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], ?.provenance[2], research.contracts.Signal, research.measurement.forward_walk.AdverseFill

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


============================== PACKET B-0351 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0351 (tier B) - root research.sujan_crt.__main__:main
- Intended behaviour (spec):
  [research.sujan_crt.driver] (authority: src/research/sujan_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-SUJAN-XAUUSD-M15-V1 driver. Bindings frozen in the sealed instance.
  - PRIMARY admission is SEM-031 R4 (nested vetoes). SEM-023 score is diagnostic. F-083: split, embargo, purge, and controls are executed here, not merely declared.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _lag1_corr -> _effective_n [i] -> write_report [i]
- Called from: research.sujan_crt.__main__:main, research.sujan_crt.driver:run
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.driver:_lag1_corr  (src/research/sujan_crt/driver.py:79-89)
   79| def _lag1_corr(xs: list[float]) -> float | None:
   80|     if len(xs) < 3:
   81|         return None
   82|     a, b = xs[:-1], xs[1:]
   83|     ma, mb = sum(a) / len(a), sum(b) / len(b)
   84|     num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
   85|     da = math.sqrt(sum((x - ma) ** 2 for x in a))
   86|     db = math.sqrt(sum((y - mb) ** 2 for y in b))
   87|     if da == 0 or db == 0:
   88|         return None
   89|     return num / (da * db)

### research.sujan_crt.driver:_effective_n  (src/research/sujan_crt/driver.py:92-99)
   92| def _effective_n(n: int, rho: float | None) -> float | None:
   93|     if rho is None:
   94|         return None
   95|     if rho >= 1:
   96|         return 1.0
   97|     if rho <= 0:
   98|         return float(n)
   99|     return n * (1.0 - rho) / (1.0 + rho)

### research.sujan_crt.driver:write_report  (src/research/sujan_crt/driver.py:332-388)
  332| def write_report(report: dict[str, Any], out_dir: Path) -> None:
  333|     out_dir.mkdir(parents=True, exist_ok=True)
  334|     slim = {k: v for k, v in report.items() if k != "ledger"}
  335|     (out_dir / "metrics.json").write_text(json.dumps(slim, indent=2), encoding="utf-8")
  336|     (out_dir / "ledger.jsonl").write_text(
  337|         "\n".join(json.dumps(r) for r in report["ledger"]) + ("\n" if report["ledger"] else ""),
  338|         encoding="utf-8",
  339|     )
  340|     (out_dir / "split_manifest.json").write_text(
  341|         json.dumps({
  342|             "scheme": "single_holdout_chronologic",
  343|             "n_bars": report["n_bars"],
  344|             "boundary_index": report["boundary_index"],
  345|             "boundary_timestamp": report["boundary_timestamp"],
  346|             "embargo_bars": report["embargo_bars"],
  347|             "purge": "candidates whose forward window crosses the boundary, or that sit in the embargo, are dropped from BOTH partitions",
  348|             "seed": SEED,
  349|             "oos_fraction": 0.25,
  350|             "written_by_the_run": True,
  351|         }, indent=2),
  352|         encoding="utf-8",
  353|     )
  354|     (out_dir / "population_fingerprint.json").write_text(
  355|         json.dumps({
  356|             "corpus": report["corpus"],
  357|             "corpus_sha256": report["corpus_sha256"],
  358|             "n_bars": report["n_bars"],
  359|             "detected_funnel": report["detected_funnel"],
  360|             "ledger_n": report["ledger_n"],
  361|         }, indent=2),
  362|         encoding="utf-8",
  363|     )
  364|     md = [
  365|         f"# {CONTRACT_ID} measurement",
  366|         "",
  367|         f"**Verdict:** {report['verdict']}",
  368|         f"**PRIMARY:** {report['primary']} (SEM-031 full conjunction). SEM-023 is not a gate.",
  369|         f"**Economic claims allowed:** {report['economic_claims_allowed']}",
  370|         f"**Boundary:** index {report['boundary_index']} `{report['boundary_timestamp']}`",
  371|         "",
  372|         f"- funnel detected: {report['detected_funnel']}",
  373|         f"- purged cross-boundary/embargo: {report['purged_cross_boundary']}",
  374|         f"- train R4 n: {report['train']['n']}",
  375|         f"- holdout R4 n: {report['holdout']['n']}",
  376|         f"- holdout gross mean: {report['holdout']['gross_mean']}",
  377|         f"- holdout net mean: {report['holdout']['net_mean']}",
  378|         f"- holdout PF: {report['holdout']['pf']}",
  379|         f"- effective n: {report['holdout_effective_n']}",
  380|         f"- long_only net mean: {report['controls']['long_only_net_mean']}",
  381|         f"- random_entry R4 beats: {report['controls']['random_entry_r4_beats']}/{N_RANDOM_SEEDS}",
  382|         f"- funnel_matched net mean: {report['controls']['funnel_matched_net_mean']}",
  383|         f"- gate: {report['gate']}",
  384|         "",
  385|         "mt00/mt01 UNRUN. No retune. Not production. Not G001.",
  386|         "",
  387|     ]
  388|     (out_dir / "report.md").write_text("\n".join(md), encoding="utf-8")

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


============================== PACKET B-0352 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0352 (tier B) - root research.sujan_crt.geometry:VetoParams.__post_init__
- Intended behaviour (spec):
  [research.sujan_crt.geometry] (authority: src/research/sujan_crt/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-031 primitives: calendar parents, SP-001 sweep, SP-002 displacement, return, RR.
  - No CRT engine. No ParentCRT C1/C2/C3. No visual_crt. Thresholds live on VetoParams (docs/research/sujan_veto_chain_object.md). No silent defaults.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): VetoParams.__post_init__
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### research.sujan_crt.geometry:VetoParams.__post_init__  (src/research/sujan_crt/geometry.py:40-54)
   40|     def __post_init__(self) -> None:
   41|         if self.expansion_min_range_ratio <= 0:
   42|             raise ValueError("expansion_min_range_ratio must be > 0")
   43|         if self.accumulation_max_range_ratio <= 0:
   44|             raise ValueError("accumulation_max_range_ratio must be > 0")
   45|         if self.distribution_min_range_ratio <= 0:
   46|             raise ValueError("distribution_min_range_ratio must be > 0")
   47|         if self.location_tolerance_atr < 0:
   48|             raise ValueError("location_tolerance_atr must be >= 0")
   49|         if self.rr_floor <= 0:
   50|             raise ValueError("rr_floor must be > 0")
   51|         if self.max_sweep_age_bars < 1:
   52|             raise ValueError("max_sweep_age_bars must be >= 1")
   53|         if self.max_return_age_bars < 1:
   54|             raise ValueError("max_return_age_bars must be >= 1")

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



============================== PACKET B-0300 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0300 (tier B) - root research.oracle.exit_analysis:horizon_excursions
- Intended behaviour (spec):
  [research.oracle.exit_analysis] (authority: src/research/oracle/exit_analysis.py module docstring; SEM-020, SEM-017, SEM-015)
  - Exit-capture decomposition against the object and cost that actually apply: the SEM-017 two-target object and the measured component cost (SEM-015), not forward_walk + flat 12bps.
  - Three ceilings, only one is headroom: perfect_information (E[MFE_r] - min_cost, unattainable), causal (best net E over the declared policy grid using past bars only), incumbent (what production realises).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): horizon_excursions -> _sliding_max -> _sliding_min -> passive_exposure_r [i] -> min_achievable_cost [i]
- Called from: scripts.research.exit_geometry_scan:stage_ceilings, scripts.research.exit_geometry_scan:stage_sweep
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### research.oracle.exit_analysis:horizon_excursions  (src/research/oracle/exit_analysis.py:75-115)
   75| def horizon_excursions(
   76|     high: np.ndarray,
   77|     low: np.ndarray,
   78|     entry: np.ndarray,
   79|     *,
   80|     horizon: int,
   81| ) -> dict:
   82|     """Exit-agnostic MFE/MAE in PRICE units for every bar, both directions.
   83| 
   84|     Vectorised counterpart of `research.measurement.forward_walk.horizon_excursion`,
   85|     which this must agree with bar-for-bar (asserted by
   86|     `tests/research/test_exit_ceilings.py`, not assumed).
   87| 
   88|     For bar i the window is bars i+1 .. i+horizon — strictly after the entry bar, the
   89|     same no-lookahead contract the scalar version enforces per bar. Bars without a full
   90|     forward window yield NaN rather than a truncated measurement, because a short window
   91|     is a different measurement, not a missing one.
   92| 
   93|     MFE is clamped at >= 0 and MAE at <= 0, matching the scalar version, which starts
   94|     both accumulators at 0.0 and only moves them in one direction.
   95|     """
   96|     n = entry.size
   97|     fwd_hi = np.full(n, np.nan)
   98|     fwd_lo = np.full(n, np.nan)
   99|     # Window starting at i+1 of length `horizon`; valid while i+horizon <= n-1.
  100|     m = _sliding_max(high, horizon)
  101|     k = _sliding_min(low, horizon)
  102|     valid = n - horizon                      # bars 0 .. valid-1 have a full window
  103|     if valid > 0:
  104|         fwd_hi[:valid] = m[1 : valid + 1]
  105|         fwd_lo[:valid] = k[1 : valid + 1]
  106| 
  107|     long_mfe = np.maximum(0.0, fwd_hi - entry)
  108|     long_mae = np.minimum(0.0, fwd_lo - entry)
  109|     short_mfe = np.maximum(0.0, entry - fwd_lo)
  110|     short_mae = np.minimum(0.0, entry - fwd_hi)
  111|     return {
  112|         "long": {"mfe": long_mfe, "mae": long_mae},
  113|         "short": {"mfe": short_mfe, "mae": short_mae},
  114|         "n_valid": int(max(0, valid)),
  115|     }

### research.oracle.exit_analysis:_sliding_max  (src/research/oracle/exit_analysis.py:52-63)
   52| def _sliding_max(a: np.ndarray, window: int) -> np.ndarray:
   53|     """Max over `a[i : i+window]` for every i where a full window exists.
   54| 
   55|     Returned length is len(a) - window + 1. Uses a strided view: no copy of the data,
   56|     which matters because the horizon sweep builds one of these per horizon.
   57|     """
   58|     if window <= 0:
   59|         raise ValueError(f"_sliding_max: window must be positive (got {window})")
   60|     if a.size < window:
   61|         return np.empty(0, dtype=float)
   62|     view = np.lib.stride_tricks.sliding_window_view(a, window)
   63|     return view.max(axis=1)

### research.oracle.exit_analysis:_sliding_min  (src/research/oracle/exit_analysis.py:66-72)
   66| def _sliding_min(a: np.ndarray, window: int) -> np.ndarray:
   67|     if window <= 0:
   68|         raise ValueError(f"_sliding_min: window must be positive (got {window})")
   69|     if a.size < window:
   70|         return np.empty(0, dtype=float)
   71|     view = np.lib.stride_tricks.sliding_window_view(a, window)
   72|     return view.min(axis=1)

### research.oracle.exit_analysis:passive_exposure_r  (src/research/oracle/exit_analysis.py:118-139)
  118| def passive_exposure_r(
  119|     close: np.ndarray,
  120|     entry: np.ndarray,
  121|     risk_distance: np.ndarray,
  122|     *,
  123|     horizon: int,
  124|     direction: str,
  125| ) -> np.ndarray:
  126|     """Buy-and-hold the same direction for `horizon` bars, in R. The binding control.
  127| 
  128|     XAUUSD rose across this corpus, so a wide stop on a long is partly just exposure to
  129|     that drift. Benchmarking a cell against zero credits the drift to the exit rule;
  130|     benchmarking against this does not. Returns NaN where no full window exists.
  131|     """
  132|     n = entry.size
  133|     out = np.full(n, np.nan)
  134|     valid = n - horizon
  135|     if valid > 0:
  136|         exit_px = close[horizon : horizon + valid]
  137|         d = 1.0 if direction == "long" else -1.0
  138|         out[:valid] = d * (exit_px - entry[:valid]) / risk_distance[:valid]
  139|     return out

### research.oracle.exit_analysis:min_achievable_cost  (src/research/oracle/exit_analysis.py:142-162)
  142| def min_achievable_cost(
  143|     cost_model,
  144|     *,
  145|     entry: np.ndarray,
  146|     atr_abs: np.ndarray,
  147|     widest_sl_atr_mult: float,
  148|     direction: str = "long",
  149| ) -> float:
  150|     """Lowest cost in R any cell in the declared grid could incur.
  151| 
  152|     Three things are simultaneously most favourable: the WIDEST stop in the grid (cost_r
  153|     is cost_price/risk_distance, so a wide stop dilutes cost), a LIMIT exit (a take-profit
  154|     pays no stop slippage), and ZERO overnight nights. It is a genuine floor, not an
  155|     average — which is what makes it usable as a ceiling term.
  156|     """
  157|     risk = widest_sl_atr_mult * atr_abs
  158|     ok = risk > 0
  159|     if not ok.any():
  160|         return float("nan")
  161|     cost_price = cost_model.cost_price(exit_kind="TP_HIT", direction=direction, nights_held=0)
  162|     return float(np.mean(cost_price / risk[ok]))
STUBS (callees outside this flow - signature + first docstring line only)
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.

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


============================== PACKET B-0301 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0301 (tier B) - root research.oracle.exit_analysis:ceiling_block
- Intended behaviour (spec):
  [research.oracle.exit_analysis] (authority: src/research/oracle/exit_analysis.py module docstring; SEM-020, SEM-017, SEM-015)
  - Exit-capture decomposition against the object and cost that actually apply: the SEM-017 two-target object and the measured component cost (SEM-015), not forward_walk + flat 12bps.
  - Three ceilings, only one is headroom: perfect_information (E[MFE_r] - min_cost, unattainable), causal (best net E over the declared policy grid using past bars only), incumbent (what production realises).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ceiling_block -> _mean -> capture_ratios -> _pctl -> gate_verdict [i]
- Called from: scripts.research.exit_geometry_scan:stage_ceilings
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### research.oracle.exit_analysis:ceiling_block  (src/research/oracle/exit_analysis.py:188-241)
  188| def ceiling_block(
  189|     *,
  190|     mfe_r: np.ndarray,
  191|     realised_gross_r: np.ndarray,
  192|     min_cost: float,
  193|     passive_r: np.ndarray | None = None,
  194|     causal_best_net: float | None = None,
  195|     exit_object: str,
  196|     cost_basis: str,
  197|     tie_break: str,
  198| ) -> dict:
  199|     """The SEM-020 quantities for one (geometry, direction, horizon) cell.
  200| 
  201|     `exit_object`, `cost_basis` and `tie_break` are REQUIRED, not optional metadata: a
  202|     ceiling is only comparable to something measured on the same object, with the same
  203|     cost, under the same same-bar convention. Carrying them on the block is what stops
  204|     a number being quoted against a population it does not bound.
  205|     """
  206|     mfe_capture = _mean(mfe_r)
  207|     e_gross = _mean(realised_gross_r)
  208|     perfect = None if (mfe_capture is None or min_cost != min_cost) else mfe_capture - min_cost
  209|     structural = None if (e_gross is None or min_cost != min_cost) else e_gross - min_cost
  210|     gap = None if (perfect is None or structural is None) else perfect - structural
  211|     util = None if (not perfect or structural is None) else structural / perfect
  212| 
  213|     cr = capture_ratios(realised_gross_r, mfe_r)
  214|     finite_cr = cr[np.isfinite(cr)]
  215|     violations = int((finite_cr > CAPTURE_RATIO_MAX).sum())
  216| 
  217|     return {
  218|         "n": int(np.isfinite(realised_gross_r).sum()),
  219|         "exit_object": exit_object,
  220|         "cost_basis": cost_basis,
  221|         "tie_break": tie_break,
  222|         "mfe_capture": mfe_capture,
  223|         "expectancy_gross": e_gross,
  224|         "min_achievable_cost": None if min_cost != min_cost else round(min_cost, 6),
  225|         "perfect_information_upper_bound": None if perfect is None else round(perfect, 6),
  226|         "causal_upper_bound": None if causal_best_net is None else round(causal_best_net, 6),
  227|         "structural_upper_bound": None if structural is None else round(structural, 6),
  228|         "reality_gap": None if gap is None else round(gap, 6),
  229|         "ceiling_utilization": None if util is None else round(util, 4),
  230|         "regime": "ALPHA" if (structural is not None and structural > 0) else "ENGINEERING",
  231|         "capture_ratio_p50": _pctl(cr, 50),
  232|         "capture_ratio_p90": _pctl(cr, 90),
  233|         "n_with_opportunity": int(finite_cr.size),
  234|         "capture_ratio_violations": violations,
  235|         "mfe_r_p50": _pctl(mfe_r, 50),
  236|         "mfe_r_p90": _pctl(mfe_r, 90),
  237|         "passive_exposure_r": None if passive_r is None else _mean(passive_r),
  238|         # The gate. Reported as a field so a downstream stage cannot proceed on a verbal
  239|         # reading of the report; it reads this.
  240|         "exit_axis_open": bool(perfect is not None and perfect > 0),
  241|     }

### research.oracle.exit_analysis:capture_ratios  (src/research/oracle/exit_analysis.py:165-175)
  165| def capture_ratios(realised_r: np.ndarray, mfe_r: np.ndarray) -> np.ndarray:
  166|     """Fraction of the available favourable excursion the exit actually converted.
  167| 
  168|     Undefined where no favourable excursion existed (mfe_r ~ 0): a trade that was never
  169|     in profit has no capture to measure, and including it as a 0 would understate the
  170|     exit's performance on the trades where capture was possible at all.
  171|     """
  172|     out = np.full(realised_r.size, np.nan)
  173|     ok = mfe_r > 1e-9
  174|     out[ok] = realised_r[ok] / mfe_r[ok]
  175|     return out

### research.oracle.exit_analysis:gate_verdict  (src/research/oracle/exit_analysis.py:244-271)
  244| def gate_verdict(blocks: dict) -> dict:
  245|     """Stage-A gate: is there room for ANY exit rule to profit on this population?
  246| 
  247|     If no cell's perfect-foresight ceiling clears zero net of measured cost, then no exit
  248|     policy of any kind can help and the search is pointless — the SEM-020 falsification
  249|     condition. Computing this BEFORE the policy grid is the whole point of running Stage A
  250|     first; it costs one pass and can close the axis outright.
  251|     """
  252|     open_cells = [k for k, b in blocks.items() if b.get("exit_axis_open")]
  253|     worst = min((b["perfect_information_upper_bound"] for b in blocks.values()
  254|                  if b.get("perfect_information_upper_bound") is not None), default=None)
  255|     best = max((b["perfect_information_upper_bound"] for b in blocks.values()
  256|                 if b.get("perfect_information_upper_bound") is not None), default=None)
  257|     violations = sum(b.get("capture_ratio_violations", 0) for b in blocks.values())
  258|     return {
  259|         "cells": len(blocks),
  260|         "cells_with_room": len(open_cells),
  261|         "perfect_ceiling_min": worst,
  262|         "perfect_ceiling_max": best,
  263|         "capture_ratio_violations": violations,
  264|         "capture_ratio_ok": violations == 0,
  265|         "verdict": "EXIT_AXIS_OPEN" if open_cells else "EXIT_AXIS_CLOSED",
  266|         "note": (
  267|             "EXIT_AXIS_OPEN means only that a perfect-foresight exit could profit. It is "
  268|             "NOT headroom: no causal rule reaches that bound. The causal ceiling is the "
  269|             "attainable one and is measured in the policy sweep, not here."
  270|         ),
  271|     }
TRIVIAL (omitted, <= 4 lines): _mean, _pctl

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


============================== PACKET B-0302 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0302 (tier B) - root research.oracle.exit_sweep:sl_variants
- Intended behaviour (spec):
  [research.oracle.exit_sweep] (authority: oracle/exit_sweep.py module docstring; F-087, SEM-019)
  - exit_sweep: every cell is the SAME entry population (every bar, one direction) under a different exit, so differences are attributable to the exit alone.
  - A structurally unreachable cell (trail wider than the remaining distance to target) is labelled STRUCTURALLY_INERT, never reported as a measured no-effect (SEM-019).
  - Passive same-direction exposure is carried on every cell and is the binding control (no benchmarking against zero on a drifting instrument).
  - Intervals are block bootstrap sized to the horizon (overlapping labels are not independent); same-bar ambiguity band is reported, ratchet/breakeven arms are unrankable from M15 OHLC (F-087).
  - Cost in R is set by stop WIDTH: cost_r = cost_price / risk_distance (F-087).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sl_variants -> build_bars [i] -> policy_for [i]
- Called from: scripts.research.exit_geometry_scan:_net_by_pos, scripts.research.exit_geometry_scan:stage_interaction, scripts.research.exit_geometry_scan:stage_sweep
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### research.oracle.exit_sweep:policy_for  (src/research/oracle/exit_sweep.py:176-188)
  176| def policy_for(name: str, grid: dict):
  177|     """Resolve an arm name to (policy, trail_fraction).
  178| 
  179|     `production` is not a StopPolicy -- it is the kernel's own TP1 half-way trail, so it
  180|     is expressed as trail_fraction=0.5 with no policy. Every other arm sets
  181|     trail_fraction=None so the comparison isolates the stop-modification rule from the
  182|     partial exit, which all arms keep.
  183|     """
  184|     if name == POLICY_PRODUCTION:
  185|         return None, 0.5
  186|     if name == NoModification.name:
  187|         return NoModification(), None
  188|     return grid[name], None
TRIVIAL (omitted, <= 4 lines): sl_variants, build_bars

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.oracle.labeler.Bar, research.oracle.stop_policy.NoModification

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


============================== PACKET B-0304 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0304 (tier B) - root research.oracle.labeler:main
- Intended behaviour (spec):
  [research.oracle.labeler] (authority: src/research/oracle/labeler.py module docstring; SEM-018, SEM-017)
  - Simulates a hypothetical trade at EVERY bar in BOTH directions under the production Entry/SL/TP1/TP2 geometry (SEM-017); label set = bars x {long,short} x {disp_bar,fixed_atr} x {production,optimistic} (~378,000 units on XAUUSD M15).
  - Labels describe the past; selecting bars by realised outcome is lookahead BY CONSTRUCTION - they are not an edge and need a forward rule on an unselected partition.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> label_corpus -> _tp1_multiplier -> sweep_extreme_stop -> _nights_held -> _arm_summary -> _tie_break_divergence
- Called from: scripts.research.exit_geometry_scan:stage_ceilings, scripts.research.exit_geometry_scan:stage_interaction, scripts.research.exit_geometry_scan:stage_sweep
KNOWN (already recorded - do NOT re-report these):
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### research.oracle.labeler:main  (src/research/oracle/labeler.py:363-570)
  363| def main(argv=None) -> int:
  364|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  365|     ap.add_argument("--instrument", default="XAUUSD")
  366|     ap.add_argument("--timeframe", default="M15")
  367|     ap.add_argument("--matrix-dir", default=None)
  368|     ap.add_argument("--out-dir", default=None)
  369|     ap.add_argument("--max-forward", type=int, default=40)
  370|     ap.add_argument("--limit-bars", type=int, default=None, help="first N matrix rows (smoke)")
  371|     ap.add_argument("--no-adverse-fill", action="store_true",
  372|                     help="perfect stop fills; every stop books exactly -1R (diagnostic only)")
  373|     args = ap.parse_args(argv)
  374| 
  375|     tag = f"{args.instrument}_{args.timeframe}"
  376|     matrix_dir = Path(args.matrix_dir) if args.matrix_dir else (
  377|         _ROOT / "results" / "research" / "bar_matrix" / tag)
  378|     out_dir = Path(args.out_dir) if args.out_dir else (
  379|         _ROOT / "results" / "research" / "oracle_labels" / tag)
  380|     out_dir.mkdir(parents=True, exist_ok=True)
  381| 
  382|     matrix_csv = matrix_dir / "bar_matrix.csv"
  383|     if not matrix_csv.exists():
  384|         print(f"[FATAL] bar matrix not found: {matrix_csv}\n"
  385|               f"        run scripts/research/build_bar_matrix.py first")
  386|         return 2
  387|     bm_manifest = json.loads((matrix_dir / "manifest.json").read_text(encoding="utf-8"))
  388| 
  389|     matrix = pd.read_csv(matrix_csv, parse_dates=["timestamp"])
  390|     # [CH-oracle-join-spine] fail-closed, not `if col in df.columns`: a matrix built
  391|     # before this change carries none of these, and silently labeling it produces a
  392|     # labels.csv that identity_chain I8 will fail anyway — better to refuse now with the
  393|     # exact regenerate command than to let it surface later as an opaque chain failure.
  394|     _missing_identity_cols = [
  395|         c for c in ("lt_id", "trace_id", "bar_open_ts") if c not in matrix.columns
  396|     ]
  397|     if _missing_identity_cols:
  398|         print(
  399|             f"[FATAL] {matrix_csv} lacks join-spine identity columns {_missing_identity_cols} "
  400|             "-- this bar matrix is STALE (built before CH-oracle-join-spine).\n"
  401|             "        Regenerate: python scripts/research/build_bar_matrix.py "
  402|             f"--instrument {args.instrument} --timeframe {args.timeframe} --lt-id <LT_ID>"
  403|         )
  404|         return 2
  405|     if matrix["lt_id"].nunique() > 1:
  406|         print(f"[FATAL] {matrix_csv} mixes {matrix['lt_id'].nunique()} lt_ids -- a bar "
  407|               "matrix must come from exactly one build_bar_matrix.py run")
  408|         return 2
  409|     if args.limit_bars:
  410|         matrix = matrix.head(args.limit_bars)
  411|     # CH-corpus-ssot (2026-10-08): the labeler consumes the SAME authoritative corpus the bar
  412|     # matrix was built from — loaded through the SSOT and required to carry the matrix
  413|     # manifest's corpus_sha256 — instead of re-reading whatever file sits at that path.
  414|     from data_ingestion.corpus_store import load as corpus_load
  415| 
  416|     corpus = corpus_load(bm_manifest["corpus_path"], bm_manifest.get("instrument", ""))
  417|     if bm_manifest.get("corpus_sha256") and corpus.sha256 != bm_manifest["corpus_sha256"]:
  418|         print(f"[FATAL] SSOT corpus {corpus.sha256} != bar-matrix corpus "
  419|               f"{bm_manifest['corpus_sha256']} -- labels would describe a different corpus")
  420|         return 2
  421|     raw = corpus.frame(parse_dates=["timestamp"])
  422|     raw["_pos"] = range(len(raw))
  423| 
  424|     crt_cfg = get_prod_section("crt_engine")
  425|     ep_cfg = get_prod_section("execution_planner")
  426|     slt_cfg = get_prod_section("sl_tp_comparison")
  427|     # [K23 F3] strict read, no default: the HTF range length is the trailing window for the
  428|     # sweep_extreme proxy arm. A missing key raises KeyError rather than silently changing N.
  429|     sweep_lookback = int(get_prod_section("backtest")["htf_candles_per_range"])
  430| 
  431|     manifest_glob = sorted(glob.glob(
  432|         str(_ROOT / "results" / "research" / "xauusd_mt5_cost_calibration"
  433|             / "*manifest_LATEST.json")))
  434|     if not manifest_glob:
  435|         print("[FATAL] no SEM-015 cost manifest found")
  436|         return 2
  437|     cost_manifest_path = manifest_glob[-1]
  438|     cost_model = ComponentCostModel.from_manifest(
  439|         json.loads(Path(cost_manifest_path).read_text(encoding="utf-8")),
  440|         instrument=args.instrument, source=cost_manifest_path,
  441|     )
  442|     adverse = None if args.no_adverse_fill else AdverseFill(
  443|         stop_slippage=cost_model.stop_slippage, model_gaps=True)
  444| 
  445|     # ── [Phase 3] label-lineage identity: dataset_hash (registered formula, single
  446|     # authority — never re-inlined), one run_id per label invocation, and the UTC stamp.
  447|     _label_run_id = f"LABEL_{tag}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
  448|     _label_generated_utc = datetime.now(timezone.utc).isoformat()
  449|     _ds_hash = corpus.sha256   # CH-corpus-ssot: identity of the bytes actually labelled
  450| 
  451|     labels, stats = label_corpus(
  452|         matrix, raw,
  453|         cost_model=cost_model,
  454|         adverse_fill=adverse,
  455|         max_forward=args.max_forward,
  456|         sl_atr_buffer=float(crt_cfg["sl_atr_buffer"]),
  457|         tp2_mult=float(crt_cfg["tp2_atr_multiplier"]),
  458|         fixed_sl_atr_mult=float(slt_cfg["legacy_sl_atr_mult"]),
  459|         partial_fraction=float(ep_cfg["partial_tp_fraction"]),
  460|         trail_fraction=0.5,
  461|         crt_cfg=crt_cfg,
  462|         sweep_lookback=sweep_lookback,
  463|         calendar=corpus.calendar,
  464|     )
  465| 
  466|     # [Phase 3] label-lineage columns appended at the END (never shifting an existing
  467|     # column for a positional reader; pandas read_csv uses names anyway). These make every
  468|     # label row self-describing: which corpus bytes (dataset_hash), which labeling run
  469|     # (run_id), and when (label_generated_utc) produced it -> chain invariant 7 join key.
  470|     labels["dataset_hash"]        = _ds_hash
  471|     labels["label_run_id"]        = _label_run_id
  472|     labels["label_generated_utc"] = _label_generated_utc
  473|     labels.to_csv(out_dir / "labels.csv", index=False)
  474|     arms = _arm_summary(labels)
  475| 
  476|     # EXECUTION MANIFEST: every declared knob reports whether it actually FIRED, not just
  477|     # its configured value. A declared-but-unreached surface is invisible otherwise, which
  478|     # is the failure class this program exists downstream of.
  479|     manifest = {
  480|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  481|         "instrument": args.instrument,
  482|         "timeframe": args.timeframe,
  483|         "declares": ["SEM-017 exit geometry", "SEM-018 oracle label"],
  484|         "authority": "research_diagnostic_only",
  485|         "identity": {
  486|             # [Phase 3] label-lineage identity — recorded so the chain checker can bind
  487|             # every label row to its corpus bytes and invocation (invariant 7).
  488|             # `label_run_id` (renamed from `run_id`, CH-oracle-join-spine) scopes the
  489|             # LABELING invocation; `lt_id` on labels.csv itself (inherited from the
  490|             # matrix) scopes the SPINE walk — two differently-scoped ids, two names.
  491|             "dataset_hash":        _ds_hash,
  492|             "label_run_id":        _label_run_id,
  493|             "label_generated_utc": _label_generated_utc,
  494|             "lt_id":               matrix["lt_id"].iloc[0] if "lt_id" in matrix.columns else None,
  495|         },
  496|         # [CH-measurement-basis-declaration] the file-uniform axes of the declared
  497|         # measurement basis (the per-row columns carry sl_geom/tie_break/reference_level,
  498|         # which vary by arm — this block is the manifest-level summary of the OTHER two).
  499|         "measurement_basis": {
  500|             "walk_kernel":    labels["walk_kernel"].iloc[0] if len(labels) else None,
  501|             "cost_model_id":  labels["cost_model_id"].iloc[0] if len(labels) else None,
  502|             "fill_model_id":  labels["fill_model_id"].iloc[0] if len(labels) else None,
  503|         },
  504|         "economic_claims_allowed": False,
  505|         "bar_matrix_manifest": bm_manifest,
  506|         "geometry": {
  507|             "sl_atr_buffer": float(crt_cfg["sl_atr_buffer"]),
  508|             "tp2_atr_multiplier": float(crt_cfg["tp2_atr_multiplier"]),
  509|             "tp1_multipliers_by_intent": {
  510|                 i: _tp1_multiplier(crt_cfg, i)
  511|                 for i in sorted(set(matrix["trade_intent_long"]) | set(matrix["trade_intent_short"]))
  512|             },
  513|             "fixed_sl_atr_mult": float(slt_cfg["legacy_sl_atr_mult"]),
  514|             "partial_tp_fraction": float(ep_cfg["partial_tp_fraction"]),
  515|             "trail_fraction": 0.5,
  516|             "max_forward": args.max_forward,
  517|             "sweep_extreme_lookback_bars": sweep_lookback,
  518|         },
  519|         "cost_model": {
  520|             "id": "CM-XAUUSD-COMPONENT-MEASURED-V1",
  521|             "source": cost_manifest_path.replace("\\", "/"),
  522|             "half_spread": cost_model.half_spread,
  523|             "commission": cost_model.commission,
  524|             "entry_slippage": cost_model.entry_slippage,
  525|             "stop_slippage": cost_model.stop_slippage,
  526|             "entry_slippage_basis": cost_model.entry_slippage_basis,
  527|             "status": cost_model.status,
  528|         },
  529|         "adverse_fill": None if adverse is None else {
  530|             "stop_slippage": adverse.stop_slippage, "model_gaps": adverse.model_gaps},
  531|         "primary_arm": {"sl_geom": PRIMARY_ARM[0], "tie_break": PRIMARY_ARM[1]},
  532|         "stats": stats,
  533|         "arms": arms,
  534|         "execution_evidence": {
  535|             "adverse_fill_gap_events": int(labels["gapped_stop"].sum()),
  536|             "trades_with_swap_nights": int((labels["nights_held"] > 0).sum()),
  537|             "outcome_kinds_seen": sorted(labels["outcome"].unique().tolist()),
  538|             "tie_break_divergence": _tie_break_divergence(labels),
  539|         },
  540|         "caveats": [
  541|             "Labels select bars by their future. Stages 0-3 describe; only an untouched "
  542|             "non-overlapping partition can support a forward claim.",
  543|             "Adjacent labels overlap: effective independent n is about bars/max_forward, "
  544|             "not the row count.",
  545|             "cost_r is cost_price/risk_distance, so the tight-stopped disp_bar arm is far "
  546|             "more cost-dominated than fixed_atr. Gross is carried on every row for this reason.",
  547|             "nights_held counts stamped date boundaries as a declared proxy; the broker's "
  548|             "true rollover hour is not recorded in this repository.",
  549|             "The sweep_extreme arm anchors to the trailing N-bar extreme (N = "
  550|             "backtest.htf_candles_per_range, window includes bar t), a PROXY for the engine's "
  551|             "swept wick. Most bars have no engine sweep; exact engine parity holds only where "
  552|             "the engine's sweep candle is that extreme. It is a robustness arm, not PRIMARY_ARM.",
  553|         ],
  554|     }
  555|     (out_dir / "manifest.json").write_text(
  556|         json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  557| 
  558|     print(f"\n  labels -> {out_dir / 'labels.csv'}")
  559|     print(f"  {stats['units']} units over {stats['bars_labelled']} bars "
  560|           f"in {stats['elapsed_seconds']}s | rejects {stats['rejects']}")
  561|     print(f"  gap fills {manifest['execution_evidence']['adverse_fill_gap_events']} | "
  562|           f"swap-night trades {manifest['execution_evidence']['trades_with_swap_nights']}")
  563|     print(f"  tie-break divergence: {manifest['execution_evidence']['tie_break_divergence']}")
  564|     print("\n  ARM SUMMARY (base rates are what any pattern must beat)")
  565|     for k in sorted(arms):
  566|         a = arms[k]
  567|         print(f"   {k:34s} n={a['n']:6d}  win_net={a['base_rate_win_net']:.3f}  "
  568|               f"E_net={a['mean_R_net']:+.4f}R  E_gross={a['mean_R_gross']:+.4f}R  "
  569|               f"cost={a['mean_cost_r']:.4f}R")
  570|     return 0

### research.oracle.labeler:label_corpus  (src/research/oracle/labeler.py:159-345)
  159| def label_corpus(
  160|     matrix: pd.DataFrame,
  161|     raw: pd.DataFrame,
  162|     *,
  163|     cost_model: ComponentCostModel,
  164|     adverse_fill: AdverseFill | None,
  165|     max_forward: int = 40,
  166|     sl_atr_buffer: float = 0.2,
  167|     tp2_mult: float = 2.0,
  168|     fixed_sl_atr_mult: float = 1.0,
  169|     partial_fraction: float = 0.5,
  170|     trail_fraction: float = 0.5,
  171|     crt_cfg: dict | None = None,
  172|     charge_swap: bool = True,
  173|     sweep_lookback: int | None = None,
  174|     calendar=None,
  175| ) -> tuple[pd.DataFrame, dict]:
  176|     """Label every (bar, direction, sl_geom, tie_break) unit. Returns (labels, stats)."""
  177|     t0 = time.time()
  178|     crt_cfg = crt_cfg or {}
  179|     # [K23 F3] None = the sweep_extreme arm is not produced (legacy 8-unit-per-bar output,
  180|     # byte-identical). Set = trailing window length N in bars, window includes bar t.
  181|     if sweep_lookback is not None and int(sweep_lookback) < 1:
  182|         raise ValueError(f"sweep_lookback must be >= 1 or None, got {sweep_lookback!r}")
  183|     geometries = SL_GEOMETRIES if sweep_lookback is not None else (
  184|         SL_GEOM_DISP_BAR, SL_GEOM_FIXED_ATR)
  185| 
  186|     # [CH-measurement-basis-declaration] the file-uniform third of the basis: which cost
  187|     # model and fill model actually ran THIS invocation. Derived from what ran, not typed
  188|     # in — cost_model.provenance()['cost_model_id'] is the object's own self-description
  189|     # (costs.py:330), canonicalised through the alias table rather than re-literalled here.
  190|     # walk_kernel is a definitional constant of THIS file (the same way layer_trace.py
  191|     # hardcodes its own layer names), not something read back off a runtime value.
  192|     _basis_cost_model_id = canonicalise(
  193|         "cost_model_id", cost_model.provenance().get("cost_model_id")
  194|     ) or UNSTAMPED
  195|     _basis_fill_model_id = "sem016_adverse" if adverse_fill is not None else "touch_exact"
  196|     _basis_walk_kernel = "multi_tp_walk"
  197| 
  198|     bars = [
  199|         Bar(high=float(h), low=float(lo), close=float(c), open=float(o), index=int(i))
  200|         for h, lo, c, o, i in zip(
  201|             raw["high"], raw["low"], raw["close"], raw["open"], raw["_pos"]
  202|         )
  203|     ]
  204|     ts_by_pos = list(raw["timestamp"])
  205|     n_raw = len(bars)
  206| 
  207|     pos_list = matrix["_pos"].astype(int).tolist()
  208|     close_list = matrix["close"].astype(float).tolist()
  209|     atr_abs_list = matrix["atr_abs"].astype(float).tolist()
  210|     # EPIC-84 A3b: intent is per side (direction-aware pullback)
  211|     intent_by_side = {"long": matrix["trade_intent_long"].tolist(),
  212|                       "short": matrix["trade_intent_short"].tolist()}
  213|     # [CH-oracle-join-spine] identity columns, INHERITED by row_i — never re-derived, never
  214|     # minted here. Presence is enforced by the caller (`main`'s fail-closed matrix read);
  215|     # this function stays usable on an in-memory synthetic matrix that never went through
  216|     # that gate (test fixtures), so a bare KeyError here would be the wrong failure mode.
  217|     lt_id_list = matrix["lt_id"].tolist() if "lt_id" in matrix.columns else None
  218|     trace_id_list = matrix["trace_id"].tolist() if "trace_id" in matrix.columns else None
  219|     bar_open_ts_list = matrix["bar_open_ts"].tolist() if "bar_open_ts" in matrix.columns else None
  220| 
  221|     tp1_cache = {i: _tp1_multiplier(crt_cfg, i)
  222|                  for i in set(intent_by_side["long"]) | set(intent_by_side["short"])}
  223| 
  224|     out_rows = []
  225|     rejects = Counter()
  226|     swap_nights = Counter()
  227| 
  228|     for row_i, p in enumerate(pos_list):
  229|         # A unit needs a full forward window; a truncated one is a different measurement.
  230|         if p + max_forward >= n_raw:
  231|             rejects["insufficient_forward_window"] += 1
  232|             continue
  233|         entry = close_list[row_i]
  234|         atr_abs = atr_abs_list[row_i]
  235|         if not (atr_abs > 0):
  236|             rejects["non_positive_atr"] += 1
  237|             continue
  238|         bar_t = bars[p]
  239|         future = bars[p + 1 : p + 1 + max_forward]
  240|         entry_ts = ts_by_pos[p]
  241| 
  242|         for direction in ("long", "short"):
  243|             is_long = direction == "long"
  244|             tp1_mult = tp1_cache[intent_by_side[direction][row_i]]
  245|             for geom in geometries:
  246|                 if geom == SL_GEOM_SWEEP_EXTREME:
  247|                     if p < sweep_lookback - 1:
  248|                         rejects["insufficient_sweep_lookback"] += 1
  249|                         continue
  250|                     sl = sweep_extreme_stop(
  251|                         bars[p - sweep_lookback + 1 : p + 1], atr_abs, sl_atr_buffer, is_long)
  252|                 elif geom == SL_GEOM_DISP_BAR:
  253|                     # Bar t acts as the displacement candle: the same construction
  254|                     # `build_trade` uses, with this bar standing in for the one a CRT
  255|                     # sequence would have supplied.
  256|                     sl = (bar_t.low - sl_atr_buffer * atr_abs) if is_long else (
  257|                         bar_t.high + sl_atr_buffer * atr_abs)
  258|                 else:
  259|                     sl = (entry - fixed_sl_atr_mult * atr_abs) if is_long else (
  260|                         entry + fixed_sl_atr_mult * atr_abs)
  261| 
  262|                 # The engine's inverted-SL guard: it returns None rather than trading.
  263|                 if (is_long and sl >= entry) or ((not is_long) and sl <= entry):
  264|                     rejects[f"inverted_sl_{geom}_{direction}"] += 1
  265|                     continue
  266|                 risk = abs(entry - sl)
  267|                 tp1 = entry + (1 if is_long else -1) * tp1_mult * risk
  268|                 tp2 = entry + (1 if is_long else -1) * tp2_mult * risk
  269| 
  270|                 for tie in TIE_BREAKS:
  271|                     o = multi_tp_walk(
  272|                         entry, direction, sl, tp1, tp2, future,
  273|                         partial_fraction=partial_fraction,
  274|                         tie_break=tie,
  275|                         trail_fraction=trail_fraction,
  276|                         max_forward=max_forward,
  277|                         adverse_fill=adverse_fill,
  278|                         entry_index=p,
  279|                     )
  280|                     nights = 0
  281|                     if charge_swap:
  282|                         exit_ts = ts_by_pos[min(p + o.duration_candles, n_raw - 1)]
  283|                         nights = _nights_held(entry_ts, exit_ts, calendar)
  284|                         swap_nights[nights] += 1
  285|                     cost_r = cost_model.cost_r(
  286|                         entry, risk, exit_kind=o.exit_kind,
  287|                         direction=direction, nights_held=nights,
  288|                     )
  289|                     y_net = o.rr_gross - cost_r
  290|                     out_rows.append({
  291|                         "_pos": p,
  292|                         "timestamp": entry_ts,
  293|                         # [CH-oracle-join-spine] inherited from the matrix by row_i — the
  294|                         # SAME index already used for close_list/atr_abs_list/intent_list
  295|                         # above. All 8 units of this bar share these three values.
  296|                         "lt_id": lt_id_list[row_i] if lt_id_list is not None else None,
  297|                         "trace_id": trace_id_list[row_i] if trace_id_list is not None else None,
  298|                         "bar_open_ts": (
  299|                             bar_open_ts_list[row_i] if bar_open_ts_list is not None else None
  300|                         ),
  301|                         "direction": direction,
  302|                         "sl_geom": geom,
  303|                         "tie_break": tie,
  304|                         # [CH-measurement-basis-declaration] the declared measurement
  305|                         # basis (E1-E3 declare half). reference_level names what sl_geom
  306|                         # already anchors to: disp_bar is the CURRENT bar's own low/high
  307|                         # (signal_bar_extreme), NOT the engine's displacement_candle —
  308|                         # see the plan's correction 4 on why disp_bar's name is
  309|                         # misleading. fixed_atr anchors to entry (entry_close_atr).
  310|                         "reference_level": _REFERENCE_LEVEL_BY_GEOM[geom],
  311|                         "walk_kernel": _basis_walk_kernel,
  312|                         "fill_model_id": _basis_fill_model_id,
  313|                         "cost_model_id": _basis_cost_model_id,
  314|                         "intent": intent_by_side[direction][row_i],
  315|                         "entry": entry,
  316|                         "sl": sl,
  317|                         "tp1": tp1,
  318|                         "tp2": tp2,
  319|                         "risk_distance": risk,
  320|                         "tp1_mult": tp1_mult,
  321|                         "outcome": o.outcome,
  322|                         "exit_kind": o.exit_kind,
  323|                         "y_R_gross": o.rr_gross,
  324|                         "cost_r": round(cost_r, 6),
  325|                         "y_R_net": round(y_net, 6),
  326|                         "y_win": int(y_net > 0),
  327|                         "y_win_gross": int(o.rr_gross > 0),
  328|                         "duration_candles": o.duration_candles,
  329|                         "reached_tp1": int(o.reached_tp1),
  330|                         "bars_to_tp1": o.bars_to_tp1,
  331|                         "mfe": o.mfe,
  332|                         "mae": o.mae,
  333|                         "gapped_stop": int(o.gapped_stop),
  334|                         "nights_held": nights,
  335|                     })
  336| 
  337|     labels = pd.DataFrame(out_rows)
  338|     stats = {
  339|         "units": len(labels),
  340|         "bars_labelled": labels["_pos"].nunique() if len(labels) else 0,
  341|         "rejects": dict(rejects),
  342|         "elapsed_seconds": round(time.time() - t0, 1),
  343|         "swap_nights_distribution": dict(swap_nights),
  344|     }
  345|     return labels, stats

### research.oracle.labeler:_tp1_multiplier  (src/research/oracle/labeler.py:130-139)
  130| def _tp1_multiplier(crt_cfg: dict, intent: str) -> float:
  131|     """`crt_engine.tp1_atr_multiplier_<intent>`, falling back to the base key.
  132| 
  133|     Mirrors `ExecutionEngine.build_trade`'s getattr lookup. Despite the key name these
  134|     are R-multiples of `risk_dist`, not ATR multiples.
  135|     """
  136|     key = f"tp1_atr_multiplier_{intent}"
  137|     if key in crt_cfg:
  138|         return float(crt_cfg[key])
  139|     return float(crt_cfg["tp1_atr_multiplier"])

### research.oracle.labeler:sweep_extreme_stop  (src/research/oracle/labeler.py:103-111)
  103| def sweep_extreme_stop(window_bars, atr_abs: float, sl_atr_buffer: float, is_long: bool) -> float:
  104|     """Stop beyond the trailing-window extreme, -/+ `sl_atr_buffer * atr_abs`.
  105| 
  106|     Same arithmetic as `ExecutionEngine.build_trade`'s `sl_anchor="sweep_extreme"` branch
  107|     (swept candle low/high -/+ buffer*atr); only the choice of candle differs.
  108|     """
  109|     if is_long:
  110|         return min(b.low for b in window_bars) - sl_atr_buffer * atr_abs
  111|     return max(b.high for b in window_bars) + sl_atr_buffer * atr_abs

### research.oracle.labeler:_nights_held  (src/research/oracle/labeler.py:142-156)
  142| def _nights_held(entry_ts, exit_ts, calendar=None) -> int:
  143|     """Calendar-date boundaries crossed between entry and exit, as a declared proxy.
  144| 
  145|     The broker's true rollover hour is not recorded anywhere in this repository, so this
  146|     counts market-calendar date changes instead (timestamps are canonical UTC; `calendar` maps
  147|     them to the market day, whose boundary — 17:00 New York for FX/metals — is where swap
  148|     rolls). None = UTC dates. Declared as a proxy rather than presented as a
  149|     measurement; the count of affected trades is reported in the manifest so the
  150|     assumption is visible rather than buried.
  151|     """
  152|     if entry_ts is None or exit_ts is None:
  153|         return 0
  154|     if calendar is not None:
  155|         entry_ts, exit_ts = calendar.wall(entry_ts), calendar.wall(exit_ts)
  156|     return max(0, (exit_ts.date() - entry_ts.date()).days)

### research.oracle.labeler:_arm_summary  (src/research/oracle/labeler.py:348-360)
  348| def _arm_summary(labels: pd.DataFrame) -> dict:
  349|     out = {}
  350|     for (geom, tie, direction), g in labels.groupby(["sl_geom", "tie_break", "direction"]):
  351|         out[f"{geom}|{tie}|{direction}"] = {
  352|             "n": int(len(g)),
  353|             "base_rate_win_net": round(float(g["y_win"].mean()), 4),
  354|             "base_rate_win_gross": round(float(g["y_win_gross"].mean()), 4),
  355|             "mean_R_gross": round(float(g["y_R_gross"].mean()), 4),
  356|             "mean_R_net": round(float(g["y_R_net"].mean()), 4),
  357|             "mean_cost_r": round(float(g["cost_r"].mean()), 4),
  358|             "outcome_mix": {k: int(v) for k, v in g["outcome"].value_counts().items()},
  359|         }
  360|     return out

### research.oracle.labeler:_tie_break_divergence  (src/research/oracle/labeler.py:573-594)
  573| def _tie_break_divergence(labels: pd.DataFrame) -> dict:
  574|     """How often the two same-bar conventions actually disagree, and by how much.
  575| 
  576|     SEM-017's epistemic block asks exactly this question; answering it from the real
  577|     corpus is what turns its candidate hypotheses into measured statements.
  578|     """
  579|     key = ["_pos", "direction", "sl_geom"]
  580|     prod = labels[labels["tie_break"] == TIE_BREAK_PRODUCTION].set_index(key)
  581|     opt = labels[labels["tie_break"] == TIE_BREAK_OPTIMISTIC].set_index(key)
  582|     common = prod.index.intersection(opt.index)
  583|     if len(common) == 0:
  584|         return {"compared": 0}
  585|     p, o = prod.loc[common], opt.loc[common]
  586|     differ = (p["outcome"].values != o["outcome"].values)
  587|     gap = (o["y_R_gross"].values - p["y_R_gross"].values)
  588|     return {
  589|         "compared": int(len(common)),
  590|         "differing": int(differ.sum()),
  591|         "differing_pct": round(100.0 * float(differ.mean()), 3),
  592|         "mean_R_gap_all": round(float(gap.mean()), 5),
  593|         "mean_R_gap_differing": round(float(gap[differ].mean()), 5) if differ.any() else None,
  594|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.
- governance.measurement_basis:canonicalise  src/governance/measurement_basis.py:121  `def canonicalise(axis: str, value) -> Optional[str]:`  - Resolve any known spelling of ``value`` on ``axis`` to its ONE canonical member.
- research.oracle.multi_tp_walk:multi_tp_walk  src/research/oracle/multi_tp_walk.py:143  `def multi_tp_walk(`  - Walk `future` under the SEM-017 two-target partial-exit geometry.
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3], ?.frame[2], ?.provenance[2], research.measurement.forward_walk.AdverseFill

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


============================== PACKET B-0307 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0307 (tier B) - root research.oracle.scan:partition
- Intended behaviour (spec):
  [research.oracle.scan] (authority: src/research/oracle/scan.py module docstring)
  - Oracle labels OVERLAP (bar t and t+1 share horizon-1 forward bars): effective n is about bars/horizon, so every interval is a BLOCK bootstrap over _pos // horizon, never i.i.d.
  - A cell must beat the DIRECTION-MATCHED base rate and the long_only control (binding on a drifting corpus), not zero.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): partition -> effective_n [i] -> l1_marginal [i] -> rank_auc -> l2_state_cells [i] -> controls [i] -> _blocks_of -> block_bootstrap_mean_ci
- Called from: research.oracle.scan:l3_conjunctions, research.oracle.scan:l3_permutation_null, scripts.research.exit_geometry_scan:stage_interaction, scripts.research.exit_geometry_scan:stage_sweep, scripts.research.oracle_pattern_scan:main

CODE (only these functions are under review; STUBS are context only)
### research.oracle.scan:partition  (src/research/oracle/scan.py:45-85)
   45| def partition(
   46|     df: pd.DataFrame,
   47|     *,
   48|     oos_fraction: float = 0.2,
   49|     embargo_bars: int = 96,
   50|     horizon: int = DEFAULT_HORIZON,
   51| ) -> Partition:
   52|     """Chronological split with an embargo, a purge, and a non-overlapping test set.
   53| 
   54|     * TRAIN is the first (1 - oos_fraction) of bars.
   55|     * A row is PURGED from train when its forward horizon reaches into the test region,
   56|       which is what stops a train label from being partly computed on test bars.
   57|     * EMBARGO drops a further `embargo_bars` between the two.
   58|     * TEST_STRIDE keeps every `horizon`-th bar of the test region, so no two test labels
   59|       share a forward bar. This is the only surface a forward claim may be evaluated on.
   60|     """
   61|     positions = np.sort(df["_pos"].unique())
   62|     n = len(positions)
   63|     cut_idx = int(n * (1.0 - oos_fraction))
   64|     test_start_pos = int(positions[cut_idx])
   65| 
   66|     train_cutoff = test_start_pos - embargo_bars - horizon
   67|     train = df[df["_pos"] < train_cutoff].copy()
   68| 
   69|     test_positions = positions[positions >= test_start_pos]
   70|     stride_positions = set(test_positions[::horizon].tolist())
   71|     test_stride = df[df["_pos"].isin(stride_positions)].copy()
   72| 
   73|     meta = {
   74|         "bars_total": int(n),
   75|         "test_start_pos": test_start_pos,
   76|         "train_cutoff_pos": int(train_cutoff),
   77|         "embargo_bars": embargo_bars,
   78|         "purge_horizon": horizon,
   79|         "train_bars": int(train["_pos"].nunique()),
   80|         "test_bars_dense": int(len(test_positions)),
   81|         "test_bars_stride": int(len(stride_positions)),
   82|         "stride": horizon,
   83|         "oos_fraction": oos_fraction,
   84|     }
   85|     return Partition(train=train, test_stride=test_stride, meta=meta)

### research.oracle.scan:l1_marginal  (src/research/oracle/scan.py:171-226)
  171| def l1_marginal(
  172|     df: pd.DataFrame,
  173|     feature_cols: list[str],
  174|     *,
  175|     y_binary: str = "y_win",
  176|     y_value: str = "y_R_net",
  177|     horizon: int = DEFAULT_HORIZON,
  178|     n_boot: int = 1000,
  179|     seed: int = 20260820,
  180| ) -> pd.DataFrame:
  181|     """Per-feature separation of profitable from unprofitable bars.
  182| 
  183|     `auc` answers "does this feature order the outcome at all"; `top_decile_*` answers
  184|     "and is that ordering worth anything", which are different questions — a feature can
  185|     order weakly across the whole range yet carry the entire effect in one tail.
  186|     """
  187|     labels = df[y_binary].to_numpy().astype(int)
  188|     values = df[y_value].to_numpy(dtype=float)
  189|     blocks = _blocks_of(df, horizon)
  190|     base_mean, base_lo, base_hi = block_bootstrap_mean_ci(
  191|         values, blocks, n_boot=n_boot, seed=seed)
  192| 
  193|     rows = []
  194|     for col in feature_cols:
  195|         x = df[col].to_numpy(dtype=float)
  196|         finite = np.isfinite(x)
  197|         if finite.sum() < 100 or np.unique(x[finite]).size < 3:
  198|             rows.append({"feature": col, "auc": np.nan, "note": "degenerate_or_sparse"})
  199|             continue
  200|         auc = rank_auc(x[finite], labels[finite])
  201|         thr = np.nanpercentile(x[finite], 90)
  202|         top = finite & (x >= thr)
  203|         bot = finite & (x <= np.nanpercentile(x[finite], 10))
  204|         top_mean, top_lo, top_hi = block_bootstrap_mean_ci(
  205|             values[top], blocks[top], n_boot=n_boot, seed=seed)
  206|         bot_mean, _, _ = block_bootstrap_mean_ci(
  207|             values[bot], blocks[bot], n_boot=n_boot, seed=seed)
  208|         rows.append({
  209|             "feature": col,
  210|             "auc": round(auc, 5),
  211|             "auc_abs_lift": round(abs(auc - 0.5), 5),
  212|             "n": int(finite.sum()),
  213|             "eff_n": int(np.unique(blocks[finite]).size),
  214|             "top_decile_mean_R": round(top_mean, 5),
  215|             "top_decile_lo": round(top_lo, 5),
  216|             "top_decile_hi": round(top_hi, 5),
  217|             "bottom_decile_mean_R": round(bot_mean, 5),
  218|             "decile_spread_R": round(top_mean - bot_mean, 5),
  219|             "base_mean_R": round(base_mean, 5),
  220|             "top_beats_base": bool(top_lo > base_mean),
  221|             "note": "",
  222|         })
  223|     out = pd.DataFrame(rows)
  224|     out.attrs["base_mean_R"] = base_mean
  225|     out.attrs["base_ci"] = (base_lo, base_hi)
  226|     return out.sort_values("auc_abs_lift", ascending=False, na_position="last")

### research.oracle.scan:rank_auc  (src/research/oracle/scan.py:144-168)
  144| def rank_auc(scores: np.ndarray, labels: np.ndarray) -> float:
  145|     """AUC of `scores` separating `labels` (1/0), by the rank identity. 0.5 = nothing.
  146| 
  147|     Ties get midranks, so a constant feature scores exactly 0.5 rather than an artefact.
  148|     """
  149|     scores = np.asarray(scores, dtype=float)
  150|     labels = np.asarray(labels).astype(int)
  151|     n_pos = int(labels.sum())
  152|     n_neg = int(labels.size - n_pos)
  153|     if n_pos == 0 or n_neg == 0:
  154|         return float("nan")
  155|     order = np.argsort(scores, kind="stable")
  156|     ranks = np.empty(scores.size, dtype=float)
  157|     ranks[order] = np.arange(1, scores.size + 1, dtype=float)
  158|     # midranks for ties
  159|     s = scores[order]
  160|     i = 0
  161|     while i < s.size:
  162|         j = i
  163|         while j + 1 < s.size and s[j + 1] == s[i]:
  164|             j += 1
  165|         if j > i:
  166|             ranks[order[i:j + 1]] = (i + j + 2) / 2.0
  167|         i = j + 1
  168|     return float((ranks[labels == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))

### research.oracle.scan:l2_state_cells  (src/research/oracle/scan.py:229-275)
  229| def l2_state_cells(
  230|     df: pd.DataFrame,
  231|     state_cols: list[str],
  232|     *,
  233|     y_binary: str = "y_win",
  234|     y_value: str = "y_R_net",
  235|     horizon: int = DEFAULT_HORIZON,
  236|     min_eff_n: int = 30,
  237|     n_boot: int = 1000,
  238|     seed: int = 20260820,
  239| ) -> pd.DataFrame:
  240|     """One row per (state family, cell): rate, expectancy, and lift over the base rate.
  241| 
  242|     Cells below `min_eff_n` independent blocks are kept but flagged INSUFFICIENT. They
  243|     are not evidence of absence; dropping them silently would be the same mistake as
  244|     reporting them as findings.
  245|     """
  246|     values = df[y_value].to_numpy(dtype=float)
  247|     blocks = _blocks_of(df, horizon)
  248|     base_mean, _, _ = block_bootstrap_mean_ci(values, blocks, n_boot=n_boot, seed=seed)
  249|     base_rate = float(df[y_binary].mean())
  250| 
  251|     rows = []
  252|     for col in state_cols:
  253|         series = df[col]
  254|         for cell, idx in series.groupby(series, dropna=False).groups.items():
  255|             mask = df.index.isin(idx)
  256|             v, b = values[mask], blocks[mask]
  257|             eff = int(np.unique(b).size) if b.size else 0
  258|             m, lo, hi = block_bootstrap_mean_ci(v, b, n_boot=n_boot, seed=seed)
  259|             rows.append({
  260|                 "family": col,
  261|                 "cell": str(cell),
  262|                 "n": int(mask.sum()),
  263|                 "eff_n": eff,
  264|                 "win_rate": round(float(df.loc[mask, y_binary].mean()), 5) if mask.sum() else np.nan,
  265|                 "base_win_rate": round(base_rate, 5),
  266|                 "mean_R": round(m, 5),
  267|                 "ci_lo": round(lo, 5),
  268|                 "ci_hi": round(hi, 5),
  269|                 "base_mean_R": round(base_mean, 5),
  270|                 "lift_R": round(m - base_mean, 5),
  271|                 "beats_base": bool(lo > base_mean),
  272|                 "beats_zero": bool(lo > 0.0),
  273|                 "status": "OK" if eff >= min_eff_n else "INSUFFICIENT",
  274|             })
  275|     return pd.DataFrame(rows).sort_values("lift_R", ascending=False)

### research.oracle.scan:controls  (src/research/oracle/scan.py:384-429)
  384| def controls(
  385|     df: pd.DataFrame,
  386|     *,
  387|     y_value: str = "y_R_net",
  388|     horizon: int = DEFAULT_HORIZON,
  389|     n_boot: int = 1000,
  390|     seed: int = 20260820,
  391| ) -> dict:
  392|     """The benchmarks a candidate pattern has to clear.
  393| 
  394|     `long_only` is the binding one on a drifting instrument: a directional pattern that
  395|     beats zero but loses to passive long exposure has found the drift, not information.
  396|     `shuffled` must land on the base rate — if it does not, the harness itself is
  397|     manufacturing signal and nothing downstream can be believed.
  398|     """
  399|     rng = np.random.default_rng(seed)
  400|     blocks = _blocks_of(df, horizon)
  401|     out = {}
  402| 
  403|     v = df[y_value].to_numpy(dtype=float)
  404|     m, lo, hi = block_bootstrap_mean_ci(v, blocks, n_boot=n_boot, seed=seed)
  405|     out["all_units"] = {"n": int(len(df)), "eff_n": int(np.unique(blocks).size),
  406|                         "mean_R": round(m, 5), "ci_lo": round(lo, 5), "ci_hi": round(hi, 5)}
  407| 
  408|     for direction in ("long", "short"):
  409|         mask = (df["direction"] == direction).to_numpy()
  410|         if mask.sum() == 0:
  411|             continue
  412|         m, lo, hi = block_bootstrap_mean_ci(v[mask], blocks[mask], n_boot=n_boot, seed=seed)
  413|         out[f"{direction}_only"] = {
  414|             "n": int(mask.sum()), "eff_n": int(np.unique(blocks[mask]).size),
  415|             "mean_R": round(m, 5), "ci_lo": round(lo, 5), "ci_hi": round(hi, 5)}
  416| 
  417|     # random_entry: a same-sized draw of bars, direction mix preserved.
  418|     n_draw = min(len(df), max(200, int(len(df) * 0.1)))
  419|     pick = rng.choice(len(df), size=n_draw, replace=False)
  420|     m, lo, hi = block_bootstrap_mean_ci(v[pick], blocks[pick], n_boot=n_boot, seed=seed)
  421|     out["random_entry"] = {"n": int(n_draw), "mean_R": round(m, 5),
  422|                            "ci_lo": round(lo, 5), "ci_hi": round(hi, 5)}
  423| 
  424|     shuffled = v.copy()
  425|     rng.shuffle(shuffled)
  426|     m, lo, hi = block_bootstrap_mean_ci(shuffled, blocks, n_boot=n_boot, seed=seed)
  427|     out["shuffled_label"] = {"mean_R": round(m, 5), "ci_lo": round(lo, 5),
  428|                              "ci_hi": round(hi, 5)}
  429|     return out

### research.oracle.scan:block_bootstrap_mean_ci  (src/research/oracle/scan.py:98-134)
   98| def block_bootstrap_mean_ci(
   99|     values: np.ndarray,
  100|     blocks: np.ndarray,
  101|     *,
  102|     n_boot: int = 2000,
  103|     alpha: float = 0.05,
  104|     seed: int = 20260820,
  105| ) -> tuple[float, float, float]:
  106|     """(mean, lo, hi) of `values`, resampling whole BLOCKS with replacement.
  107| 
  108|     Blocks, not rows: overlapping labels inside a block are not independent of each
  109|     other, so resampling rows would treat one piece of information as `horizon` pieces.
  110|     """
  111|     values = np.asarray(values, dtype=float)
  112|     if values.size == 0:
  113|         return float("nan"), float("nan"), float("nan")
  114|     mean = float(values.mean())
  115|     uniq = np.unique(blocks)
  116|     if uniq.size < 2:
  117|         return mean, float("nan"), float("nan")
  118| 
  119|     order = np.argsort(blocks, kind="stable")
  120|     sorted_blocks = blocks[order]
  121|     sorted_vals = values[order]
  122|     starts = np.searchsorted(sorted_blocks, uniq, side="left")
  123|     ends = np.searchsorted(sorted_blocks, uniq, side="right")
  124|     sums = np.add.reduceat(sorted_vals, starts)
  125|     counts = (ends - starts).astype(float)
  126| 
  127|     rng = np.random.default_rng(seed)
  128|     idx = rng.integers(0, uniq.size, size=(n_boot, uniq.size))
  129|     boot_sums = sums[idx].sum(axis=1)
  130|     boot_counts = counts[idx].sum(axis=1)
  131|     boot_means = np.divide(boot_sums, boot_counts, out=np.full(n_boot, np.nan),
  132|                            where=boot_counts > 0)
  133|     lo, hi = np.nanpercentile(boot_means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
  134|     return mean, float(lo), float(hi)
TRIVIAL (omitted, <= 4 lines): effective_n, _blocks_of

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


============================== PACKET B-0308 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0308 (tier B) - root research.oracle.scan:state_columns
- Intended behaviour (spec):
  [research.oracle.scan] (authority: src/research/oracle/scan.py module docstring)
  - Oracle labels OVERLAP (bar t and t+1 share horizon-1 forward bars): effective n is about bars/horizon, so every interval is a BLOCK bootstrap over _pos // horizon, never i.i.d.
  - A cell must beat the DIRECTION-MATCHED base rate and the long_only control (binding on a drifting corpus), not zero.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): state_columns -> l3_permutation_null [i] -> l3_conjunctions
- Called from: scripts.research.exit_geometry_scan:stage_interaction, scripts.research.oracle_pattern_scan:main

CODE (only these functions are under review; STUBS are context only)
### research.oracle.scan:state_columns  (src/research/oracle/scan.py:448-463)
  448| def state_columns(df: pd.DataFrame) -> list[str]:
  449|     """Every declared state family carried on the bar matrix. Fail-closed: a matrix built
  450|     before CH-oracle-join-spine (still carrying `crt_state_resolved`) is a STALE artifact,
  451|     not a smaller one — regenerate it rather than silently scanning a reduced surface."""
  452|     for old, new in _RETIRED_COLUMNS.items():
  453|         if old in df.columns:
  454|             raise RuntimeError(
  455|                 f"state_columns: bar matrix carries retired column {old!r} -- regenerate "
  456|                 f"via scripts/research/build_bar_matrix.py (renamed to {new!r})"
  457|             )
  458|     missing = [c for c in _REQUIRED_STATE_COLUMNS if c not in df.columns]
  459|     if missing:
  460|         raise RuntimeError(f"state_columns: bar matrix missing required columns: {missing}")
  461|     cols = [c for c in df.columns if c.startswith("state__")]
  462|     cols.extend(_REQUIRED_STATE_COLUMNS)
  463|     return cols

### research.oracle.scan:l3_permutation_null  (src/research/oracle/scan.py:469-541)
  469| def l3_permutation_null(
  470|     df: pd.DataFrame,
  471|     state_cols: list[str],
  472|     *,
  473|     y_value: str = "y_R_net",
  474|     y_binary: str = "y_win",
  475|     horizon: int = DEFAULT_HORIZON,
  476|     max_depth: int = 3,
  477|     min_eff_n: int = 30,
  478|     n_perm: int = 3,
  479|     n_boot: int = 200,
  480|     seed: int = 20260820,
  481| ) -> dict:
  482|     """How many conjunctions clear the base when the labels carry NO information.
  483| 
  484|     The analytic "2.5% of scored" expectation assumes independent tests. Conjunctions
  485|     built from a few dozen literals overlap heavily, so that expectation is wrong and
  486|     can be wrong by a large factor in either direction. This measures the null instead
  487|     of assuming it: labels are permuted WHOLE BLOCKS AT A TIME, which destroys any
  488|     relationship to the states while preserving the within-block autocorrelation that
  489|     makes the intervals what they are. Shuffling rows would break that structure and
  490|     produce an optimistic null.
  491| 
  492|     Returns the real count alongside the permuted counts, which is the comparison that
  493|     licenses (or refuses) a statement about conditional structure.
  494|     """
  495|     rng = np.random.default_rng(seed)
  496|     blocks = _blocks_of(df, horizon)
  497|     uniq = np.unique(blocks)
  498| 
  499|     real = l3_conjunctions(df, state_cols, y_value=y_value, y_binary=y_binary,
  500|                            horizon=horizon, max_depth=max_depth, min_eff_n=min_eff_n,
  501|                            n_boot=n_boot, seed=seed, top_k=1)
  502|     real_scored = int(real.attrs.get("total_scored", 0))
  503|     real_base = int(real.attrs.get("total_beating_base", 0))
  504|     real_zero = int(real.attrs.get("total_beating_zero", 0))
  505| 
  506|     perm_base, perm_zero, perm_scored = [], [], []
  507|     for i in range(n_perm):
  508|         shuffled_blocks = rng.permutation(uniq)
  509|         mapping = dict(zip(uniq, shuffled_blocks))
  510|         # Reassign each row's LABEL to the label of a randomly matched block, keeping
  511|         # block-internal ordering intact.
  512|         order = np.argsort([mapping[b] for b in blocks], kind="stable")
  513|         perm_df = df.copy()
  514|         perm_df[y_value] = df[y_value].to_numpy()[order]
  515|         perm_df[y_binary] = df[y_binary].to_numpy()[order]
  516|         out = l3_conjunctions(perm_df, state_cols, y_value=y_value, y_binary=y_binary,
  517|                               horizon=horizon, max_depth=max_depth, min_eff_n=min_eff_n,
  518|                               n_boot=n_boot, seed=seed + 1 + i, top_k=1)
  519|         perm_scored.append(int(out.attrs.get("total_scored", 0)))
  520|         perm_base.append(int(out.attrs.get("total_beating_base", 0)))
  521|         perm_zero.append(int(out.attrs.get("total_beating_zero", 0)))
  522| 
  523|     return {
  524|         "n_perm": n_perm,
  525|         "real_scored": real_scored,
  526|         "real_beating_base": real_base,
  527|         "real_beating_zero": real_zero,
  528|         "perm_scored": perm_scored,
  529|         "perm_beating_base": perm_base,
  530|         "perm_beating_zero": perm_zero,
  531|         "perm_beating_base_mean": round(float(np.mean(perm_base)), 1) if perm_base else None,
  532|         "perm_beating_zero_mean": round(float(np.mean(perm_zero)), 1) if perm_zero else None,
  533|         "excess_ratio_base": (
  534|             round(real_base / np.mean(perm_base), 2)
  535|             if perm_base and np.mean(perm_base) > 0 else None),
  536|         "interpretation": (
  537|             "A real count comfortably above the permuted counts means the declared state "
  538|             "vocabulary carries conditional information about the outcome. It says nothing "
  539|             "about whether that information is economically consumable — that is the "
  540|             "separate beats-ZERO question."),
  541|     }

### research.oracle.scan:l3_conjunctions  (src/research/oracle/scan.py:281-378)
  281| def l3_conjunctions(
  282|     df: pd.DataFrame,
  283|     state_cols: list[str],
  284|     *,
  285|     y_value: str = "y_R_net",
  286|     y_binary: str = "y_win",
  287|     horizon: int = DEFAULT_HORIZON,
  288|     max_depth: int = 3,
  289|     min_eff_n: int = 30,
  290|     n_boot: int = 500,
  291|     seed: int = 20260820,
  292|     top_k: int = 40,
  293| ) -> pd.DataFrame:
  294|     """Conjunctions of declared state literals, pruned by minimum EFFECTIVE support.
  295| 
  296|     Support is counted in independent blocks, not rows — a conjunction holding on 400
  297|     consecutive bars is one piece of evidence, not 400. Pruning on effective support is
  298|     what stops the search from drowning in patterns that are a single afternoon.
  299|     """
  300|     values = df[y_value].to_numpy(dtype=float)
  301|     blocks = _blocks_of(df, horizon)
  302|     base_mean, _, _ = block_bootstrap_mean_ci(values, blocks, n_boot=n_boot, seed=seed)
  303| 
  304|     literals: list[tuple[str, np.ndarray]] = []
  305|     for col in state_cols:
  306|         s = df[col]
  307|         for cell in s.dropna().unique():
  308|             mask = (s == cell).to_numpy()
  309|             if np.unique(blocks[mask]).size >= min_eff_n:
  310|                 literals.append((f"{col}={cell}", mask))
  311| 
  312|     frontier = [((name,), mask) for name, mask in literals]
  313|     results = []
  314|     for depth in range(1, max_depth + 1):
  315|         scored = []
  316|         for names, mask in frontier:
  317|             v, b = values[mask], blocks[mask]
  318|             eff = int(np.unique(b).size)
  319|             if eff < min_eff_n:
  320|                 continue
  321|             m, lo, hi = block_bootstrap_mean_ci(v, b, n_boot=n_boot, seed=seed)
  322|             scored.append({
  323|                 "depth": depth,
  324|                 "pattern": " AND ".join(names),
  325|                 "n": int(mask.sum()),
  326|                 "eff_n": eff,
  327|                 "mean_R": round(m, 5),
  328|                 "ci_lo": round(lo, 5),
  329|                 "ci_hi": round(hi, 5),
  330|                 "win_rate": round(float(df.loc[mask, y_binary].mean()), 5),
  331|                 "lift_R": round(m - base_mean, 5),
  332|                 "beats_base": bool(lo > base_mean),
  333|                 "beats_zero": bool(lo > 0.0),
  334|             })
  335|         results.extend(scored)
  336|         if depth == max_depth:
  337|             break
  338|         # Extend only surviving conjunctions, and only with literals not already used.
  339|         nxt = []
  340|         seen = set()
  341|         for names, mask in frontier:
  342|             if np.unique(blocks[mask]).size < min_eff_n:
  343|                 continue
  344|             used_families = {n.split("=")[0] for n in names}
  345|             for lname, lmask in literals:
  346|                 if lname.split("=")[0] in used_families:
  347|                     continue
  348|                 combo = tuple(sorted(names + (lname,)))
  349|                 if combo in seen:
  350|                     continue
  351|                 m2 = mask & lmask
  352|                 if np.unique(blocks[m2]).size < min_eff_n:
  353|                     continue
  354|                 seen.add(combo)
  355|                 nxt.append((combo, m2))
  356|         frontier = nxt
  357|         if not frontier:
  358|             break
  359| 
  360|     out = pd.DataFrame(results)
  361|     total_scored = int(len(out))
  362|     n_beat_zero = int(out["beats_zero"].sum()) if total_scored else 0
  363|     n_beat_base = int(out["beats_base"].sum()) if total_scored else 0
  364|     if total_scored:
  365|         out = out.sort_values("lift_R", ascending=False).head(top_k)
  366|     out.attrs["base_mean_R"] = base_mean
  367|     out.attrs["total_scored"] = total_scored
  368|     out.attrs["total_beating_zero"] = n_beat_zero
  369|     out.attrs["total_beating_base"] = n_beat_base
  370|     # The chance expectation applies to BEATING THE BASE, not to beating zero. Under the
  371|     # null that a conjunction is just an arbitrary subset of bars, its expected mean is
  372|     # the base rate, so ~2.5% of scored patterns clear the base on the upper tail of a
  373|     # 95% interval. Comparing the beats-ZERO count against that same 2.5% would be wrong
  374|     # whenever the base is far from zero — here the base is about -0.29R, so almost
  375|     # nothing clears zero regardless of whether any signal exists, and a small count is
  376|     # not evidence of a strong null.
  377|     out.attrs["expected_beating_base_by_chance"] = round(0.025 * total_scored, 1)
  378|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.scan:_blocks_of  src/research/oracle/scan.py:137  `def _blocks_of(df: pd.DataFrame, horizon: int) -> np.ndarray:`
- research.oracle.scan:block_bootstrap_mean_ci  src/research/oracle/scan.py:98  `def block_bootstrap_mean_ci(`  - (mean, lo, hi) of `values`, resampling whole BLOCKS with replacement.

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


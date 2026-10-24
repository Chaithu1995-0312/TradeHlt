
============================== PACKET B-0397 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0397 (tier B) - root research.zone_mapping.gaussian_delta_gap_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_delta_gap_eval] (authority: src/research/zone_mapping/gaussian_delta_gap_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - H-GAUSS-DELTA-001 — calibration gap Δ = ML − H evaluation (measure-only).
  - Implements the frozen protocol in: docs/research-readiness/h-gauss-delta-001-preregistration.md
  - Primary signal: signed delta = score_ml - score_h NOT consensus / coordinator. No fusion authority.
  - Reuses dual-score bar collection from gaussian_family_shadow_eval.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_instrument -> _forward_net_r -> _boundary_ids_is_fit -> _time_split_mask -> _percentile -> _filter_stratum -> evaluate_stratum -> _ols_residual_coeffs
- Called from: research.zone_mapping.gaussian_delta_gap_eval:_tercile_edges, research.zone_mapping.gaussian_delta_gap_eval:run_from_csv

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_delta_gap_eval:evaluate_instrument  (src/research/zone_mapping/gaussian_delta_gap_eval.py:542-626)
  542| def evaluate_instrument(
  543|     bars: Sequence[GaussianShadowBar],
  544|     candles: Sequence[Candle],
  545|     *,
  546|     instrument: str,
  547| ) -> dict[str, Any]:
  548|     """Full H-GAUSS-DELTA-001 evaluation for one instrument."""
  549|     # ML readiness
  550|     n = len(bars)
  551|     n_fb = sum(1 for b in bars if b.ml_reason == "ml_gaussian_fallback")
  552|     fb_rate = (n_fb / n) if n else 1.0
  553|     if n == 0 or fb_rate > 0.01:
  554|         return {
  555|             "schema_version": SCHEMA_VERSION,
  556|             "program": PROGRAM,
  557|             "instrument": instrument,
  558|             "skipped": True,
  559|             "skip_reason": f"ml_fallback_rate={fb_rate:.4f} or empty",
  560|             "authority": "research_only",
  561|             "production_behavior_changed": False,
  562|         }
  563| 
  564|     # Precompute net_r for all directional bars once
  565|     net_cache: dict[int, float] = {}
  566|     for b in bars:
  567|         if b.direction == 0 or b.atr_price <= 0:
  568|             continue
  569|         nr = _forward_net_r(b, candles, instrument=instrument)
  570|         if nr is not None:
  571|             net_cache[b.bar_pos] = nr
  572| 
  573|     boundary_ids = _boundary_ids_is_fit(bars)
  574| 
  575|     stratum_results: list[dict[str, Any]] = []
  576|     all_strata = list(PRIMARY_STRATA) + list(DIAGNOSTIC_STRATA)
  577|     for sid in all_strata:
  578|         subset = _filter_stratum(bars, sid, boundary_ids=boundary_ids)
  579|         # time split within stratum (ordered as collected = time order)
  580|         mask = _time_split_mask(subset)
  581|         rows: list[_Row] = []
  582|         for b, is_oos in zip(subset, mask):
  583|             if b.bar_pos not in net_cache:
  584|                 continue
  585|             rows.append(_Row(bar=b, net_r=net_cache[b.bar_pos], is_oos=is_oos))
  586|         primary = sid in PRIMARY_STRATA
  587|         stratum_results.append(
  588|             evaluate_stratum(rows, stratum=sid, primary=primary)
  589|         )
  590| 
  591|     gate = _apply_bh_and_claims(stratum_results)
  592| 
  593|     return {
  594|         "schema_version": SCHEMA_VERSION,
  595|         "program": PROGRAM,
  596|         "instrument": instrument,
  597|         "skipped": False,
  598|         "authority": "research_only",
  599|         "production_behavior_changed": False,
  600|         "n_bars_scored": n,
  601|         "ml_fallback_rate": round(fb_rate, 4),
  602|         "agree_threshold_note": (
  603|             f"binary thr={AGREE_THR} is NOT a primary metric in this program"
  604|         ),
  605|         "protocol": {
  606|             "oos_fraction": OOS_FRACTION,
  607|             "min_n_oos": MIN_N_OOS,
  608|             "n_perm": N_PERM,
  609|             "perm_seed": PERM_SEED,
  610|             "bh_q": BH_Q,
  611|             "sl_atr_mult": SL_ATR,
  612|             "tp_atr_mult": TP_ATR,
  613|             "max_forward": MAX_FORWARD,
  614|             "cost_bps": DEFAULT_COST_MODEL.round_trip_bps,
  615|             "exit_model": "intrabar_fixed",
  616|             "primary_signal": "delta = score_ml - score_h",
  617|             "rare_zones": list(RARE_ZONES),
  618|         },
  619|         "strata": stratum_results,
  620|         "gate": gate,
  621|         "notes": [
  622|             "H-GAUSS-DELTA-001 measure-only; no GaussianCoordinator.",
  623|             "Primary evidence is OOS residual Spearman + Δ tercile lift under BH.",
  624|             "BNBUSDT full-sample shadow pilot is non-primary exploratory.",
  625|         ],
  626|     }

### research.zone_mapping.gaussian_delta_gap_eval:_forward_net_r  (src/research/zone_mapping/gaussian_delta_gap_eval.py:267-306)
  267| def _forward_net_r(
  268|     bar: GaussianShadowBar,
  269|     candles: Sequence[Candle],
  270|     *,
  271|     instrument: str,
  272|     cost: CostModel = DEFAULT_COST_MODEL,
  273| ) -> Optional[float]:
  274|     idx = bar.bar_pos
  275|     if idx < 0 or idx >= len(candles) - 1:
  276|         return None
  277|     if bar.atr_price <= 0 or bar.direction == 0:
  278|         return None
  279|     direction = "long" if bar.direction > 0 else "short"
  280|     future = [
  281|         _BarView(j, candles[j].high, candles[j].low, candles[j].close)
  282|         for j in range(idx + 1, min(len(candles), idx + 1 + MAX_FORWARD))
  283|     ]
  284|     entry_c = candles[idx]
  285|     ts = entry_c.timestamp
  286|     if not isinstance(ts, datetime):
  287|         ts = datetime.fromisoformat(str(ts))
  288|     sig = Signal(
  289|         instrument=instrument,
  290|         timestamp=ts,
  291|         entry_index=idx,
  292|         direction=direction,
  293|         entry=float(bar.close),
  294|         sl_atr_mult=SL_ATR,
  295|         tp_atr_mult=TP_ATR,
  296|         atr=float(bar.atr_price),
  297|         meta={"delta": bar.delta, "score_h": bar.score_h, "score_ml": bar.score_ml},
  298|     )
  299|     try:
  300|         out = forward_walk(
  301|             sig, future, max_forward=MAX_FORWARD, exit_model="intrabar_fixed"
  302|         )
  303|     except ValueError:
  304|         return None
  305|     risk = SL_ATR * bar.atr_price
  306|     return float(cost.net_rr(out.rr_achieved, bar.close, risk))

### research.zone_mapping.gaussian_delta_gap_eval:_boundary_ids_is_fit  (src/research/zone_mapping/gaussian_delta_gap_eval.py:242-264)
  242| def _boundary_ids_is_fit(bars: Sequence[GaussianShadowBar]) -> set[int]:
  243|     """
  244|     Label BOUNDARY using margin Q1 edges fit on the first 70% of directional bars
  245|     (time-ordered), applied to the full series — matches prereg §4 / §5 OOS rule.
  246|     """
  247|     directional = [b for b in bars if b.direction != 0 and b.atr_price > 0]
  248|     if not directional:
  249|         return set()
  250|     mask = _time_split_mask(directional)
  251|     is_margins = [
  252|         b.margin_best_second for b, oos in zip(directional, mask) if not oos
  253|     ]
  254|     if not is_margins:
  255|         return set()
  256|     # Q1 upper edge of equal-count quintile on IS
  257|     s = sorted(is_margins)
  258|     # edge between bin0 and bin1 of 5 bins ≈ 20th percentile
  259|     q1_hi = _percentile(s, 0.20)
  260|     return {
  261|         b.bar_pos
  262|         for b in directional
  263|         if b.margin_best_second <= q1_hi
  264|     }

### research.zone_mapping.gaussian_delta_gap_eval:_time_split_mask  (src/research/zone_mapping/gaussian_delta_gap_eval.py:309-315)
  309| def _time_split_mask(bars: Sequence[GaussianShadowBar]) -> list[bool]:
  310|     """True = OOS (last 30% by bar order / time)."""
  311|     n = len(bars)
  312|     if n == 0:
  313|         return []
  314|     cut = int(math.floor(n * (1.0 - OOS_FRACTION)))
  315|     return [i >= cut for i in range(n)]

### research.zone_mapping.gaussian_delta_gap_eval:_percentile  (src/research/zone_mapping/gaussian_delta_gap_eval.py:103-109)
  103| def _percentile(sorted_vals: Sequence[float], p: float) -> float:
  104|     if not sorted_vals:
  105|         return 0.0
  106|     if len(sorted_vals) == 1:
  107|         return float(sorted_vals[0])
  108|     idx = min(len(sorted_vals) - 1, max(0, int(round(p * (len(sorted_vals) - 1)))))
  109|     return float(sorted_vals[idx])

### research.zone_mapping.gaussian_delta_gap_eval:_filter_stratum  (src/research/zone_mapping/gaussian_delta_gap_eval.py:194-239)
  194| def _filter_stratum(
  195|     bars: Sequence[GaussianShadowBar],
  196|     stratum: str,
  197|     *,
  198|     boundary_ids: Optional[set[int]] = None,
  199| ) -> list[GaussianShadowBar]:
  200|     """
  201|     Filter bars into a geometry stratum.
  202| 
  203|     ``boundary_ids`` — bar_pos set labeled BOUNDARY using **IS-fit** margin Q1
  204|     edges (protocol §4). If None, falls back to collector full-sample flag
  205|     (exploratory only; primary runs should pass IS-fit ids).
  206|     """
  207|     s = stratum.upper()
  208| 
  209|     def _dir_ok(b: GaussianShadowBar) -> bool:
  210|         return b.direction != 0 and b.atr_price > 0
  211| 
  212|     def _is_boundary(b: GaussianShadowBar) -> bool:
  213|         if boundary_ids is not None:
  214|             return b.bar_pos in boundary_ids
  215|         return bool(b.is_boundary)
  216| 
  217|     if s == "S-ALL":
  218|         return [b for b in bars if _dir_ok(b)]
  219|     if s == "S-RARE_ZONE":
  220|         return [b for b in bars if b.is_rare_zone and _dir_ok(b)]
  221|     if s == "S-RARE_ENTRY":
  222|         return [b for b in bars if b.is_rare_entry and _dir_ok(b)]
  223|     if s == "S-BOUNDARY":
  224|         return [b for b in bars if _is_boundary(b) and _dir_ok(b)]
  225|     if s == "S-DISPLACEMENT":
  226|         return [b for b in bars if b.crt_state == "DISPLACEMENT" and _dir_ok(b)]
  227|     if s == "S-RARE_ENTRY_X_DISPLACEMENT":
  228|         return [
  229|             b
  230|             for b in bars
  231|             if b.is_rare_entry and b.crt_state == "DISPLACEMENT" and _dir_ok(b)
  232|         ]
  233|     if s == "S-BOUNDARY_X_DISPLACEMENT":
  234|         return [
  235|             b
  236|             for b in bars
  237|             if _is_boundary(b) and b.crt_state == "DISPLACEMENT" and _dir_ok(b)
  238|         ]
  239|     raise ValueError(f"unknown stratum {stratum!r}")

### research.zone_mapping.gaussian_delta_gap_eval:evaluate_stratum  (src/research/zone_mapping/gaussian_delta_gap_eval.py:350-459)
  350| def evaluate_stratum(
  351|     rows: Sequence[_Row],
  352|     *,
  353|     stratum: str,
  354|     primary: bool,
  355| ) -> dict[str, Any]:
  356|     """Evaluate one stratum on pre-built rows with net_r + OOS flags."""
  357|     oos = [r for r in rows if r.is_oos]
  358|     ins = [r for r in rows if not r.is_oos]
  359|     n_oos = len(oos)
  360|     n_is = len(ins)
  361|     base: dict[str, Any] = {
  362|         "stratum": stratum,
  363|         "primary": primary,
  364|         "n_is": n_is,
  365|         "n_oos": n_oos,
  366|         "insufficient": n_oos < MIN_N_OOS,
  367|     }
  368|     if n_oos < MIN_N_OOS or n_is < 10:
  369|         base["verdict"] = "INSUFFICIENT"
  370|         return base
  371| 
  372|     # IS fit residual coeffs: delta ~ a + b * score
  373|     d_is = [r.bar.delta for r in ins]
  374|     h_is = [r.bar.score_h for r in ins]
  375|     ml_is = [r.bar.score_ml for r in ins]
  376|     a_h, b_h = _ols_residual_coeffs(h_is, d_is)
  377|     a_ml, b_ml = _ols_residual_coeffs(ml_is, d_is)
  378| 
  379|     d_oos = [r.bar.delta for r in oos]
  380|     h_oos = [r.bar.score_h for r in oos]
  381|     ml_oos = [r.bar.score_ml for r in oos]
  382|     y_oos = [r.net_r for r in oos]
  383|     abs_d_oos = [abs(d) for d in d_oos]
  384| 
  385|     res_h_oos = _apply_residual(d_oos, h_oos, a_h, b_h)
  386|     res_ml_oos = _apply_residual(d_oos, ml_oos, a_ml, b_ml)
  387| 
  388|     # IS edges for Δ terciles applied to OOS
  389|     d_edges = _tercile_edges(d_is)
  390| 
  391|     rho_d, p_d = _perm_spearman_p(d_oos, y_oos)
  392|     rho_rh, p_rh = _perm_spearman_p(res_h_oos, y_oos)
  393|     rho_rm, p_rm = _perm_spearman_p(res_ml_oos, y_oos)
  394|     rho_h, p_h = _perm_spearman_p(h_oos, y_oos)
  395|     rho_ml, p_ml = _perm_spearman_p(ml_oos, y_oos)
  396|     rho_abs, p_abs = _perm_spearman_p(abs_d_oos, y_oos)
  397| 
  398|     terc_d = _tercile_econ(d_oos, y_oos, d_edges)
  399|     terc_h = _score_tercile_econ(h_oos, y_oos)
  400|     terc_ml = _score_tercile_econ(ml_oos, y_oos)
  401| 
  402|     base.update(
  403|         {
  404|             "mean_delta_oos": round(_mean(d_oos) or 0.0, 4),
  405|             "mean_h_oos": round(_mean(h_oos) or 0.0, 4),
  406|             "mean_ml_oos": round(_mean(ml_oos) or 0.0, 4),
  407|             "residual_fit_is": {
  408|                 "delta_on_h": {"intercept": a_h, "slope": b_h},
  409|                 "delta_on_ml": {"intercept": a_ml, "slope": b_ml},
  410|             },
  411|             "tests": {
  412|                 "T-SP-D": {
  413|                     "rho": (round(rho_d, 4) if rho_d is not None else None),
  414|                     "p_perm": (round(p_d, 4) if p_d is not None else None),
  415|                 },
  416|                 "T-SP-RES-H": {
  417|                     "rho": (round(rho_rh, 4) if rho_rh is not None else None),
  418|                     "p_perm": (round(p_rh, 4) if p_rh is not None else None),
  419|                 },
  420|                 "T-SP-RES-ML": {
  421|                     "rho": (round(rho_rm, 4) if rho_rm is not None else None),
  422|                     "p_perm": (round(p_rm, 4) if p_rm is not None else None),
  423|                 },
  424|                 "T-TERC-D": terc_d,
  425|                 "baseline_h": {
  426|                     "rho": (round(rho_h, 4) if rho_h is not None else None),
  427|                     "p_perm": (round(p_h, 4) if p_h is not None else None),
  428|                     "tercile": terc_h,
  429|                 },
  430|                 "baseline_ml": {
  431|                     "rho": (round(rho_ml, 4) if rho_ml is not None else None),
  432|                     "p_perm": (round(p_ml, 4) if p_ml is not None else None),
  433|                     "tercile": terc_ml,
  434|                 },
  435|                 "baseline_abs_delta": {
  436|                     "rho": (round(rho_abs, 4) if rho_abs is not None else None),
  437|                     "p_perm": (round(p_abs, 4) if p_abs is not None else None),
  438|                 },
  439|             },
  440|         }
  441|     )
  442|     # Provisional cell verdict before BH (BH applied at instrument rollup)
  443|     base["provisional"] = {
  444|         "terc_d_positive": bool(
  445|             (terc_d.get("delta_e_top_minus_bot") or 0) > 0
  446|         ),
  447|         "top_delta_e_positive": bool((terc_d.get("e_top") or 0) > 0),
  448|         "beats_h_top": (
  449|             terc_d.get("e_top") is not None
  450|             and terc_h.get("e_top") is not None
  451|             and terc_d["e_top"] > terc_h["e_top"]
  452|         ),
  453|         "beats_ml_top": (
  454|             terc_d.get("e_top") is not None
  455|             and terc_ml.get("e_top") is not None
  456|             and terc_d["e_top"] > terc_ml["e_top"]
  457|         ),
  458|     }
  459|     return base

### research.zone_mapping.gaussian_delta_gap_eval:_ols_residual_coeffs  (src/research/zone_mapping/gaussian_delta_gap_eval.py:119-134)
  119| def _ols_residual_coeffs(
  120|     x: Sequence[float], y: Sequence[float]
  121| ) -> tuple[float, float]:
  122|     """Return (intercept, slope) for y ~ a + b x. Degenerate → (mean(y), 0)."""
  123|     n = len(x)
  124|     if n < 2 or n != len(y):
  125|         return (0.0, 0.0)
  126|     mx = sum(x) / n
  127|     my = sum(y) / n
  128|     varx = sum((xi - mx) ** 2 for xi in x)
  129|     if varx <= 1e-18:
  130|         return (my, 0.0)
  131|     cov = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
  132|     b = cov / varx
  133|     a = my - b * mx
  134|     return (a, b)
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_delta_gap_eval:_apply_bh_and_claims  src/research/zone_mapping/gaussian_delta_gap_eval.py:462  `def _apply_bh_and_claims(stratum_results: list[dict[str, Any]]) -> dict[str, Any]:`  - BH over primary cells' residual p-values; attach claim labels.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.zone_mapping.gaussian_delta_gap_eval:_apply_residual  src/research/zone_mapping/gaussian_delta_gap_eval.py:137  `def _apply_residual(`
- research.zone_mapping.gaussian_delta_gap_eval:_tercile_edges  src/research/zone_mapping/gaussian_delta_gap_eval.py:112  `def _tercile_edges(values: Sequence[float]) -> tuple[float, float]:`
- research.zone_mapping.gaussian_delta_gap_eval:_perm_spearman_p  src/research/zone_mapping/gaussian_delta_gap_eval.py:163  `def _perm_spearman_p(`  - Two-sided perm p for Spearman(x,y); returns (rho, p).
- research.zone_mapping.gaussian_delta_gap_eval:_tercile_econ  src/research/zone_mapping/gaussian_delta_gap_eval.py:318  `def _tercile_econ(`
- research.zone_mapping.gaussian_delta_gap_eval:_score_tercile_econ  src/research/zone_mapping/gaussian_delta_gap_eval.py:342  `def _score_tercile_econ(`
- research.zone_mapping.gaussian_delta_gap_eval:_mean  src/research/zone_mapping/gaussian_delta_gap_eval.py:59  `def _mean(xs: Sequence[float]) -> Optional[float]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], research.contracts.Signal, research.zone_mapping.gaussian_family_shadow_eval._BarView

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


============================== PACKET B-0398 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0398 (tier B) - root research.zone_mapping.gaussian_delta_gap_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_delta_gap_eval] (authority: src/research/zone_mapping/gaussian_delta_gap_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - H-GAUSS-DELTA-001 — calibration gap Δ = ML − H evaluation (measure-only).
  - Implements the frozen protocol in: docs/research-readiness/h-gauss-delta-001-preregistration.md
  - Primary signal: signed delta = score_ml - score_h NOT consensus / coordinator. No fusion authority.
  - Reuses dual-score bar collection from gaussian_family_shadow_eval.
  [research.zone_mapping.gaussian_family_shadow_eval] (authority: src/research/zone_mapping/gaussian_family_shadow_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Gaussian family shadow measurement (H + ML via EngineRunner shadow_ml contract).
  - Research-only. No fusion wiring, no config promote, no ΔG001 authority.
  - Measures -------- 1. Agreement rate: sign(H>=0.5) == sign(ML>=0.5) 2. Disagreement magnitude: |score_ml - score_h| 3. Same metrics conditioned on Market Geometry contexts: - CRT state (RANGE / SWEEP / …) - rare zone occupancy (zone ∈ RARE_ZONES) - rare-zone *entry* bars - boundary (lowest margin quintile) 4. Economic performance (honest forward_walk intrabar_fixed + 12 bps) of subsets: - H_pass, ML_pass, agree_high, agree_low, disagree on a fixed candidate base (default: SWEEP bars + rare-zone entries)
  - Uses the same dual-score contract as ``EngineRunner`` ``removed_selector=shadow_ml``: primary H score + shadow ML with delta + agreement.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_from_csv -> collect_gaussian_shadow_bars -> _engine_config -> _direction_from_feat_and_crt -> _safe_float -> _quantile_edges -> _bin_index -> _load_candles
- Called from: research.zone_mapping.gaussian_family_shadow_eval:run_from_csv, scripts.research.build_gaussian_delta_gap_eval:_run_one

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_delta_gap_eval:run_from_csv  (src/research/zone_mapping/gaussian_delta_gap_eval.py:629-645)
  629| def run_from_csv(
  630|     csv_path: str,
  631|     *,
  632|     instrument: str,
  633|     max_bars: int = 0,
  634|     progress_every: int = 10000,
  635| ) -> dict[str, Any]:
  636|     bars = collect_gaussian_shadow_bars(
  637|         csv_path,
  638|         instrument=instrument,
  639|         max_bars=max_bars,
  640|         progress_every=progress_every,
  641|     )
  642|     candles = _load_candles(csv_path)
  643|     rep = evaluate_instrument(bars, candles, instrument=instrument)
  644|     rep["csv_path"] = str(csv_path)
  645|     return rep

### research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars  (src/research/zone_mapping/gaussian_family_shadow_eval.py:155-368)
  155| def collect_gaussian_shadow_bars(
  156|     csv_path: str,
  157|     *,
  158|     instrument: str = "BNBUSDT",
  159|     warmup_candles: int = 50,
  160|     htf_candles_per_range: int = 96,
  161|     zone_config: Optional[ZoneMapConfig] = None,
  162|     rare_zones: Sequence[str] = RARE_ZONES,
  163|     progress_every: int = 5000,
  164|     max_bars: int = 0,
  165| ) -> list[GaussianShadowBar]:
  166|     """
  167|     Stream OHLCV → FeaturePipeline + CRT + ZoneMapper + H/ML (shadow_ml contract).
  168| 
  169|     Mirrors EngineRunner dual-score attachment:
  170|       delta = ml - h
  171|       agreement = (ml>=0.5) == (h>=0.5)
  172|     """
  173|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  174|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  175|     raw.columns = [c.strip().lower() for c in raw.columns]
  176|     if "timestamp" not in raw.columns:
  177|         if "date" in raw.columns and "time" in raw.columns:
  178|             raw["timestamp"] = raw["date"].astype(str) + " " + raw["time"].astype(str)
  179|         elif "date" in raw.columns:
  180|             raw["timestamp"] = raw["date"]
  181|         else:
  182|             raise ValueError(f"No timestamp in {csv_path}")
  183| 
  184|     pipeline = FeaturePipeline(raw)
  185|     enriched, vectors = pipeline.run()
  186| 
  187|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  188|     _bar_frame = BarFeatureFrame.from_enriched(enriched, vectors)
  189|     ts_series = pd.to_datetime(enriched["timestamp"])
  190|     ts_to_idx = {
  191|         ts_series.iloc[i].strftime("%Y-%m-%d %H:%M:%S"): i
  192|         for i in range(len(ts_series))
  193|     }
  194| 
  195|     candles: list[Candle] = []
  196|     for _, row in raw.iterrows():
  197|         ts = pd.to_datetime(row["timestamp"]).to_pydatetime()
  198|         if getattr(ts, "tzinfo", None) is not None:
  199|             ts = ts.replace(tzinfo=None)
  200|         if not isinstance(ts, datetime):
  201|             ts = datetime.fromisoformat(str(ts))
  202|         candles.append(
  203|             Candle(
  204|                 timestamp=ts,
  205|                 open=float(row["open"]),
  206|                 high=float(row["high"]),
  207|                 low=float(row["low"]),
  208|                 close=float(row["close"]),
  209|                 volume=float(row["volume"])
  210|                 if "volume" in row and pd.notna(row["volume"])
  211|                 else 0.0,
  212|             )
  213|         )
  214| 
  215|     cfg = zone_config or ZoneMapConfig.from_prod_engine_runner()
  216|     mapper = HistoricalZoneMapper(cfg)
  217|     crt_cfg = _harden_crt_config(ConfigBuilder.from_production(instrument))
  218|     engine = CRTEngine.from_production(crt_cfg)
  219|     htf = HTFBuilder(htf_candles_per_range, instrument)
  220| 
  221|     eng_cfg = _engine_config(instrument)
  222|     # Ensure instrument-aware ML registry lookup (same as EngineRunner path).
  223|     os.environ["GAUSSIAN_INSTRUMENT"] = instrument
  224|     h_engine = EmaMomentumKernel(eng_cfg)
  225|     ml_engine = MLGaussianEngine(eng_cfg, preload=True)
  226| 
  227|     rare_set = set(rare_zones)
  228|     rows: list[dict[str, Any]] = []
  229|     initialised = False
  230|     candle_idx = 0
  231|     prev_htf = ""
  232|     htf_remaining = htf_candles_per_range
  233|     n_candles = len(candles)
  234|     prev_zone: Optional[str] = None
  235| 
  236|     for candle in candles:
  237|         candle_idx += 1
  238|         htf.push(candle)
  239|         if htf.current_htf_id != prev_htf:
  240|             prev_htf = htf.current_htf_id
  241|             htf_remaining = htf_candles_per_range - 1
  242|         else:
  243|             htf_remaining = max(0, htf_remaining - 1)
  244|         engine.state.htf_remaining_candles = htf_remaining
  245|         engine.state.htf_window_candles = htf_candles_per_range   # CH-timeframe-ssot-v2
  246| 
  247|         if candle_idx < warmup_candles:
  248|             continue
  249|         if not initialised:
  250|             seed = htf.seed_candles()
  251|             if seed:
  252|                 engine.initialise_range(seed, htf.current_htf_id, "OFF_SESSION")
  253|                 initialised = True
  254|             continue
  255| 
  256|         result = engine.process_candle(candle, htf.current_htf_id,
  257|                                        bar_features=_bar_frame.for_candle(candle))
  258|         action = str(result.get("action", "NONE"))
  259|         state_name = engine.state.current_state.name
  260| 
  261|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  262|         fv_idx = ts_to_idx.get(ts_key, -1)
  263|         if fv_idx < 0:
  264|             continue
  265| 
  266|         vec = vectors[fv_idx]
  267|         if hasattr(vec, "tolist"):
  268|             vec = vec.tolist()
  269|         feat = {name: float(vec[j]) for j, name in enumerate(CANONICAL_FEATURES)}
  270|         for col in ("open", "high", "low", "close", "volume"):
  271|             if col in enriched.columns:
  272|                 feat[col] = float(enriched.iloc[fv_idx][col])
  273| 
  274|         zrec = mapper.map_row(
  275|             feat, timestamp=ts_key, bar_index=candle_idx, instrument=instrument
  276|         )
  277|         zone_id = _zone_key(zrec.get("best_zone_id"))
  278|         # Match rare_zone_detection_eval.find_zone_entries: transition into rare.
  279|         is_rare_entry = bool(
  280|             prev_zone is not None
  281|             and zone_id in rare_set
  282|             and zone_id != prev_zone
  283|         )
  284|         prev_zone = zone_id
  285| 
  286|         direction = _direction_from_feat_and_crt(feat, engine.state.direction)
  287|         feat["direction"] = direction
  288|         feat["signal_dir"] = direction
  289|         _gauss_dir = "short" if direction < 0 else "long"
  290| 
  291|         h_res = h_engine.compute(feat, direction=_gauss_dir)
  292|         ml_res = ml_engine.compute(feat, direction=_gauss_dir)
  293|         score_h = _safe_float(h_res.get("score"), 0.5)
  294|         score_ml = _safe_float(ml_res.get("score"), 0.5)
  295|         delta = round(score_ml - score_h, 4)
  296|         agreement = bool((score_ml >= AGREE_THR) == (score_h >= AGREE_THR))
  297| 
  298|         atr_rel = _safe_float(feat.get("atr"), 0.0)
  299|         close = float(candle.close)
  300|         atr_price = atr_rel * close if atr_rel > 0 else 0.0
  301| 
  302|         rows.append(
  303|             {
  304|                 "timestamp": ts_key,
  305|                 "candle_index": candle_idx,
  306|                 "bar_pos": candle_idx - 1,  # 0-based into candles
  307|                 "crt_state": str(state_name),
  308|                 "zone_id": zone_id,
  309|                 "cluster_score": float(zrec.get("cluster_score", 0.0)),
  310|                 "margin_best_second": float(zrec.get("margin_best_second") or 0.0),
  311|                 "best_zone_score": float(zrec.get("best_zone_score") or 0.0),
  312|                 "second_best_score": float(zrec.get("second_best_score") or 0.0),
  313|                 "crt_action": action,
  314|                 "score_h": score_h,
  315|                 "score_ml": score_ml,
  316|                 "delta": delta,
  317|                 "agreement": agreement,
  318|                 "ml_reason": str(ml_res.get("reason", "")),
  319|                 "h_reason": str(h_res.get("reason", "")),
  320|                 "direction": direction,
  321|                 "close": close,
  322|                 "atr_price": atr_price,
  323|                 "is_rare_zone": zone_id in rare_set,
  324|                 "is_rare_entry": is_rare_entry,
  325|             }
  326|         )
  327|         if progress_every and candle_idx % progress_every == 0:
  328|             print(
  329|                 f"  gaussian shadow bars {len(rows)} (candle {candle_idx}/{n_candles})…",
  330|                 flush=True,
  331|             )
  332|         if max_bars and len(rows) >= max_bars:
  333|             break
  334| 
  335|     # Boundary flag: lowest margin quintile (global)
  336|     margins = [r["margin_best_second"] for r in rows]
  337|     edges = _quantile_edges(margins, 5)
  338|     bars: list[GaussianShadowBar] = []
  339|     for r in rows:
  340|         b = _bin_index(float(r["margin_best_second"]), edges)
  341|         is_boundary = b == 0
  342|         bars.append(
  343|             GaussianShadowBar(
  344|                 timestamp=r["timestamp"],
  345|                 candle_index=r["candle_index"],
  346|                 bar_pos=r["bar_pos"],
  347|                 crt_state=r["crt_state"],
  348|                 zone_id=r["zone_id"],
  349|                 cluster_score=r["cluster_score"],
  350|                 margin_best_second=r["margin_best_second"],
  351|                 best_zone_score=r["best_zone_score"],
  352|                 second_best_score=r["second_best_score"],
  353|                 crt_action=r["crt_action"],
  354|                 score_h=r["score_h"],
  355|                 score_ml=r["score_ml"],
  356|                 delta=r["delta"],
  357|                 agreement=r["agreement"],
  358|                 ml_reason=r["ml_reason"],
  359|                 h_reason=r["h_reason"],
  360|                 direction=r["direction"],
  361|                 close=r["close"],
  362|                 atr_price=r["atr_price"],
  363|                 is_rare_zone=r["is_rare_zone"],
  364|                 is_rare_entry=r["is_rare_entry"],
  365|                 is_boundary=is_boundary,
  366|             )
  367|         )
  368|     return bars

### research.zone_mapping.gaussian_family_shadow_eval:_direction_from_feat_and_crt  (src/research/zone_mapping/gaussian_family_shadow_eval.py:122-145)
  122| def _direction_from_feat_and_crt(
  123|     feat: Mapping[str, Any],
  124|     crt_direction: Any,
  125| ) -> int:
  126|     """Prefer CRT direction; fall back to EMA polarity."""
  127|     if crt_direction is not None:
  128|         try:
  129|             d = int(getattr(crt_direction, "value", crt_direction))
  130|             if d in (-1, 1):
  131|                 return d
  132|         except (TypeError, ValueError):
  133|             pass
  134|     ema_f = _safe_float(feat.get("ema_fast"), 0.0)
  135|     ema_s = _safe_float(feat.get("ema_slow"), 0.0)
  136|     if ema_f > ema_s:
  137|         return 1
  138|     if ema_f < ema_s:
  139|         return -1
  140|     mom = _safe_float(feat.get("momentum_score"), 0.0)
  141|     if mom > 0:
  142|         return 1
  143|     if mom < 0:
  144|         return -1
  145|     return 0

### research.zone_mapping.gaussian_family_shadow_eval:_safe_float  (src/research/zone_mapping/gaussian_family_shadow_eval.py:112-119)
  112| def _safe_float(x: Any, default: float = 0.0) -> float:
  113|     try:
  114|         v = float(x)
  115|         if math.isnan(v) or math.isinf(v):
  116|             return default
  117|         return v
  118|     except (TypeError, ValueError):
  119|         return default

### research.zone_mapping.gaussian_family_shadow_eval:_quantile_edges  (src/research/zone_mapping/gaussian_family_shadow_eval.py:89-102)
   89| def _quantile_edges(values: Sequence[float], n_bins: int = 5) -> list[float]:
   90|     if not values:
   91|         return [0.0, 1.0]
   92|     s = sorted(values)
   93|     n = len(s)
   94|     edges = [s[0]]
   95|     for b in range(1, n_bins):
   96|         idx = min(n - 1, int(round(b * n / n_bins)))
   97|         edges.append(s[idx])
   98|     edges.append(s[-1] + 1e-15)
   99|     for i in range(1, len(edges)):
  100|         if edges[i] <= edges[i - 1]:
  101|             edges[i] = edges[i - 1] + 1e-12
  102|     return edges

### research.zone_mapping.gaussian_family_shadow_eval:_load_candles  (src/research/zone_mapping/gaussian_family_shadow_eval.py:677-703)
  677| def _load_candles(csv_path: str) -> list[Candle]:
  678|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  679|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  680|     raw.columns = [c.strip().lower() for c in raw.columns]
  681|     if "timestamp" not in raw.columns:
  682|         if "date" in raw.columns and "time" in raw.columns:
  683|             raw["timestamp"] = raw["date"].astype(str) + " " + raw["time"].astype(str)
  684|         elif "date" in raw.columns:
  685|             raw["timestamp"] = raw["date"]
  686|     candles: list[Candle] = []
  687|     for _, row in raw.iterrows():
  688|         ts = pd.to_datetime(row["timestamp"]).to_pydatetime()
  689|         if getattr(ts, "tzinfo", None) is not None:
  690|             ts = ts.replace(tzinfo=None)
  691|         candles.append(
  692|             Candle(
  693|                 timestamp=ts,
  694|                 open=float(row["open"]),
  695|                 high=float(row["high"]),
  696|                 low=float(row["low"]),
  697|                 close=float(row["close"]),
  698|                 volume=float(row["volume"])
  699|                 if "volume" in row and pd.notna(row["volume"])
  700|                 else 0.0,
  701|             )
  702|         )
  703|     return candles
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_delta_gap_eval:evaluate_instrument  src/research/zone_mapping/gaussian_delta_gap_eval.py:542  `def evaluate_instrument(`  - Full H-GAUSS-DELTA-001 evaluation for one instrument.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.__init__  src/research/zone_mapping/historical_zone_mapper.py:86  `def __init__(self, config: ZoneMapConfig):`
- research.zone_mapping.collect_trade_opened_features:_harden_crt_config  src/research/zone_mapping/collect_trade_opened_features.py:61  `def _harden_crt_config(cfg):`  - Return CRTConfig with normalized session_windows (and uppercase allowed_sessions).
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- engines.ml_gaussian_engine:MLGaussianEngine.__init__  src/engines/ml_gaussian_engine.py:39  `def __init__(self, config: dict, preload: bool = False):`
- research.zone_mapping.zone_census:_zone_key  src/research/zone_mapping/zone_census.py:34  `def _zone_key(zid: Any) -> str:`
- features.bar_feature_frame:BarFeatureFrame.from_enriched  src/features/bar_feature_frame.py:37  `def from_enriched(cls, enriched_df, feature_vectors) -> "BarFeatureFrame":`  - From FeaturePipeline.run()'s (enriched_df, feature_vectors) pair.
- research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  src/research/zone_mapping/historical_zone_mapper.py:58  `def from_prod_engine_runner(cls) -> "ZoneMapConfig":`  - Load knobs from active production engine_runner (fail-closed).
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
TRIVIAL (omitted, <= 4 lines): _engine_config, _bin_index

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2], ?.from_production[2], ?.push[6], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0399 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0399 (tier B) - root research.zone_mapping.gaussian_family_shadow_eval:_mean
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_family_shadow_eval] (authority: src/research/zone_mapping/gaussian_family_shadow_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Gaussian family shadow measurement (H + ML via EngineRunner shadow_ml contract).
  - Research-only. No fusion wiring, no config promote, no ΔG001 authority.
  - Measures -------- 1. Agreement rate: sign(H>=0.5) == sign(ML>=0.5) 2. Disagreement magnitude: |score_ml - score_h| 3. Same metrics conditioned on Market Geometry contexts: - CRT state (RANGE / SWEEP / …) - rare zone occupancy (zone ∈ RARE_ZONES) - rare-zone *entry* bars - boundary (lowest margin quintile) 4. Economic performance (honest forward_walk intrabar_fixed + 12 bps) of subsets: - H_pass, ML_pass, agree_high, agree_low, disagree on a fixed candidate base (default: SWEEP bars + rare-zone entries)
  - Uses the same dual-score contract as ``EngineRunner`` ``removed_selector=shadow_ml``: primary H score + shadow ML with delta + agreement.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _mean -> _subset [i] -> _econ_stats [i] -> report_to_markdown [i]
- Called from: research.zone_mapping.gaussian_family_shadow_eval:evaluate_gaussian_family_shadow, scripts.research.build_gaussian_family_shadow_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_family_shadow_eval:_subset  (src/research/zone_mapping/gaussian_family_shadow_eval.py:520-577)
  520| def _subset(
  521|     cands: Sequence[GaussianShadowBar],
  522|     name: str,
  523|     *,
  524|     h_edges: Optional[tuple[float, float]] = None,
  525|     ml_edges: Optional[tuple[float, float]] = None,
  526|     abs_delta_edges: Optional[tuple[float, float]] = None,
  527| ) -> list[GaussianShadowBar]:
  528|     n = name.lower()
  529|     if n == "base":
  530|         return list(cands)
  531|     if n == "h_only" or n == "h_pass":
  532|         return [b for b in cands if b.score_h >= AGREE_THR]
  533|     if n == "ml_only" or n == "ml_pass":
  534|         return [b for b in cands if b.score_ml >= AGREE_THR]
  535|     if n == "agree_high":
  536|         return [
  537|             b
  538|             for b in cands
  539|             if b.score_h >= AGREE_THR and b.score_ml >= AGREE_THR
  540|         ]
  541|     if n == "agree_low":
  542|         return [
  543|             b for b in cands if b.score_h < AGREE_THR and b.score_ml < AGREE_THR
  544|         ]
  545|     if n == "agree_any":
  546|         return [b for b in cands if b.agreement]
  547|     if n == "disagree":
  548|         return [b for b in cands if not b.agreement]
  549|     # Continuous rank subsets (edges from candidate base)
  550|     if h_edges is not None:
  551|         lo, hi = h_edges
  552|         if n == "h_top_tercile":
  553|             return [b for b in cands if b.score_h >= hi]
  554|         if n == "h_bot_tercile":
  555|             return [b for b in cands if b.score_h <= lo]
  556|     if ml_edges is not None:
  557|         lo, hi = ml_edges
  558|         if n == "ml_top_tercile":
  559|             return [b for b in cands if b.score_ml >= hi]
  560|         if n == "ml_bot_tercile":
  561|             return [b for b in cands if b.score_ml <= lo]
  562|     if abs_delta_edges is not None:
  563|         lo, hi = abs_delta_edges
  564|         if n == "low_abs_delta":  # continuous agreement (scores close)
  565|             return [b for b in cands if abs(b.delta) <= lo]
  566|         if n == "high_abs_delta":  # continuous disagreement (scores far)
  567|             return [b for b in cands if abs(b.delta) >= hi]
  568|     if n in (
  569|         "h_top_tercile",
  570|         "h_bot_tercile",
  571|         "ml_top_tercile",
  572|         "ml_bot_tercile",
  573|         "low_abs_delta",
  574|         "high_abs_delta",
  575|     ):
  576|         return []  # edges missing
  577|     raise ValueError(f"unknown subset {name!r}")

### research.zone_mapping.gaussian_family_shadow_eval:_econ_stats  (src/research/zone_mapping/gaussian_family_shadow_eval.py:580-666)
  580| def _econ_stats(
  581|     bars: Sequence[GaussianShadowBar],
  582|     candles: Sequence[Candle],
  583|     *,
  584|     instrument: str,
  585|     sl_atr_mult: float = 1.0,
  586|     tp_atr_mult: float = 2.0,
  587|     max_forward: int = 40,
  588|     cost_model: CostModel = DEFAULT_COST_MODEL,
  589|     stride: int = 1,
  590| ) -> dict[str, Any]:
  591|     """Honest forward_walk net expectancy for a bar subset."""
  592|     if stride < 1:
  593|         stride = 1
  594|     rrs: list[float] = []
  595|     n_skip = 0
  596|     for i, b in enumerate(bars):
  597|         if stride > 1 and (i % stride) != 0:
  598|             continue
  599|         idx = b.bar_pos
  600|         if idx < 0 or idx >= len(candles) - 1:
  601|             n_skip += 1
  602|             continue
  603|         if b.atr_price <= 0 or b.direction == 0:
  604|             n_skip += 1
  605|             continue
  606|         direction = "long" if b.direction > 0 else "short"
  607|         # Attach .index for forward_walk no-lookahead assert
  608|         entry_c = candles[idx]
  609|         # Candle may not have .index — use synthetic bar list with index attrs
  610|         future = []
  611|         for j in range(idx + 1, min(len(candles), idx + 1 + max_forward)):
  612|             c = candles[j]
  613|             # duck-typed bar
  614|             future.append(_BarView(j, c.high, c.low, c.close))
  615|         sig = Signal(
  616|             instrument=instrument,
  617|             timestamp=entry_c.timestamp
  618|             if isinstance(entry_c.timestamp, datetime)
  619|             else datetime.fromisoformat(str(entry_c.timestamp)),
  620|             entry_index=idx,
  621|             direction=direction,
  622|             entry=float(b.close),
  623|             sl_atr_mult=float(sl_atr_mult),
  624|             tp_atr_mult=float(tp_atr_mult),
  625|             atr=float(b.atr_price),
  626|             meta={
  627|                 "score_h": b.score_h,
  628|                 "score_ml": b.score_ml,
  629|                 "crt_state": b.crt_state,
  630|                 "zone_id": b.zone_id,
  631|             },
  632|         )
  633|         try:
  634|             out = forward_walk(
  635|                 sig, future, max_forward=max_forward, exit_model="intrabar_fixed"
  636|             )
  637|         except ValueError:
  638|             n_skip += 1
  639|             continue
  640|         risk = sl_atr_mult * b.atr_price
  641|         net = cost_model.net_rr(out.rr_achieved, b.close, risk)
  642|         rrs.append(net)
  643| 
  644|     n = len(rrs)
  645|     if n == 0:
  646|         return {
  647|             "n": 0,
  648|             "n_skipped": n_skip,
  649|             "expectancy_rr_net": None,
  650|             "win_rate": None,
  651|             "profit_factor": None,
  652|             "sum_rr_net": None,
  653|         }
  654|     wins = [r for r in rrs if r > 0]
  655|     losses = [r for r in rrs if r < 0]
  656|     gw = sum(wins)
  657|     gl = abs(sum(losses))
  658|     pf = (gw / gl) if gl > 0 else (float("inf") if gw > 0 else 0.0)
  659|     return {
  660|         "n": n,
  661|         "n_skipped": n_skip,
  662|         "expectancy_rr_net": round(sum(rrs) / n, 4),
  663|         "win_rate": round(len(wins) / n, 4),
  664|         "profit_factor": (round(pf, 4) if pf != float("inf") else "inf"),
  665|         "sum_rr_net": round(sum(rrs), 4),
  666|     }

### research.zone_mapping.gaussian_family_shadow_eval:report_to_markdown  (src/research/zone_mapping/gaussian_family_shadow_eval.py:900-994)
  900| def report_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:
  901|     inst = rep.get("instrument", "?")
  902|     title = title or f"Gaussian family shadow — {inst}"
  903|     lines = [
  904|         f"# {title}",
  905|         "",
  906|         f"**Schema:** `{rep.get('schema_version')}`  ·  **Authority:** research only",
  907|         f"**Contract:** `{rep.get('removed_selector_contract')}`  ·  thr={rep.get('agree_threshold')}",
  908|         f"**Bars:** {rep.get('n_bars')}  ·  **CSV:** `{rep.get('csv_path', '')}`",
  909|         "",
  910|         "## Overall agreement",
  911|         "",
  912|     ]
  913|     o = rep.get("overall") or {}
  914|     lines.append("| metric | value |")
  915|     lines.append("|---|---|")
  916|     for k in (
  917|         "n",
  918|         "agreement_rate",
  919|         "binary_thr_informative",
  920|         "pearson_h_ml",
  921|         "mean_abs_delta",
  922|         "mean_delta",
  923|         "mean_score_h",
  924|         "mean_score_ml",
  925|         "min_score_h",
  926|         "min_score_ml",
  927|         "p10_score_h",
  928|         "p10_score_ml",
  929|         "p90_score_h",
  930|         "p90_score_ml",
  931|         "ml_fallback_rate",
  932|         "h_pass_rate",
  933|         "ml_pass_rate",
  934|         "agree_high_rate",
  935|         "agree_low_rate",
  936|         "disagree_rate",
  937|     ):
  938|         lines.append(f"| {k} | {o.get(k)} |")
  939| 
  940|     lines.extend(["", "## Agreement by geometry context", ""])
  941|     lines.append(
  942|         "| context | n | agree_rate | pearson | mean_abs_delta | mean_H | mean_ML |"
  943|     )
  944|     lines.append("|---|---:|---:|---:|---:|---:|---:|")
  945|     for ctx, pack in (rep.get("by_geometry_context") or {}).items():
  946|         lines.append(
  947|             f"| {ctx} | {pack.get('n')} | {pack.get('agreement_rate')} | "
  948|             f"{pack.get('pearson_h_ml')} | {pack.get('mean_abs_delta')} | "
  949|             f"{pack.get('mean_score_h')} | {pack.get('mean_score_ml')} |"
  950|         )
  951| 
  952|     econ = rep.get("economic") or {}
  953|     lines.extend(
  954|         [
  955|             "",
  956|             f"## Economic subsets (candidate={econ.get('candidate_mode')})",
  957|             "",
  958|             f"exit=`{econ.get('exit_model')}` · cost={econ.get('cost_round_trip_bps')} bps · "
  959|             f"SL/TP={econ.get('sl_atr_mult')}/{econ.get('tp_atr_mult')}R · "
  960|             f"horizon={econ.get('max_forward')} · stride={econ.get('econ_stride')}",
  961|             "",
  962|             "| subset | n | E[R]_net | win_rate | PF | sum_R |",
  963|             "|---|---:|---:|---:|---:|---:|",
  964|         ]
  965|     )
  966|     for name, s in (econ.get("subsets") or {}).items():
  967|         lines.append(
  968|             f"| {name} | {s.get('n')} | {s.get('expectancy_rr_net')} | "
  969|             f"{s.get('win_rate')} | {s.get('profit_factor')} | {s.get('sum_rr_net')} |"
  970|         )
  971| 
  972|     lines.extend(["", "## Economic by geometry context (all directional bars in context)", ""])
  973|     for geo, pack in (rep.get("economic_by_geometry") or {}).items():
  974|         lines.append(f"### {geo} (n_context_bars={pack.get('n_context_bars')})")
  975|         lines.append("")
  976|         lines.append("| subset | n | E[R]_net | win_rate | PF |")
  977|         lines.append("|---|---:|---:|---:|---:|")
  978|         for name, s in (pack.get("subsets") or {}).items():
  979|             lines.append(
  980|                 f"| {name} | {s.get('n')} | {s.get('expectancy_rr_net')} | "
  981|                 f"{s.get('win_rate')} | {s.get('profit_factor')} |"
  982|             )
  983|         lines.append("")
  984| 
  985|     lines.extend(
  986|         [
  987|             "## Notes",
  988|             "",
  989|         ]
  990|     )
  991|     for n in rep.get("notes") or []:
  992|         lines.append(f"- {n}")
  993|     lines.append("")
  994|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): _mean

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], research.contracts.Signal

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


============================== PACKET B-0400 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0400 (tier B) - root research.zone_mapping.gaussian_family_shadow_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_family_shadow_eval] (authority: src/research/zone_mapping/gaussian_family_shadow_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Gaussian family shadow measurement (H + ML via EngineRunner shadow_ml contract).
  - Research-only. No fusion wiring, no config promote, no ΔG001 authority.
  - Measures -------- 1. Agreement rate: sign(H>=0.5) == sign(ML>=0.5) 2. Disagreement magnitude: |score_ml - score_h| 3. Same metrics conditioned on Market Geometry contexts: - CRT state (RANGE / SWEEP / …) - rare zone occupancy (zone ∈ RARE_ZONES) - rare-zone *entry* bars - boundary (lowest margin quintile) 4. Economic performance (honest forward_walk intrabar_fixed + 12 bps) of subsets: - H_pass, ML_pass, agree_high, agree_low, disagree on a fixed candidate base (default: SWEEP bars + rare-zone entries)
  - Uses the same dual-score contract as ``EngineRunner`` ``removed_selector=shadow_ml``: primary H score + shadow ML with delta + agreement.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_from_csv -> evaluate_gaussian_family_shadow -> _agreement_pack -> _pearson -> _percentile_value -> _filter_context -> _candidate_bars -> _tercile_edges
- Called from: scripts.research.build_gaussian_family_shadow_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_family_shadow_eval:run_from_csv  (src/research/zone_mapping/gaussian_family_shadow_eval.py:873-897)
  873| def run_from_csv(
  874|     csv_path: str,
  875|     *,
  876|     instrument: str = "BNBUSDT",
  877|     candidate_mode: str = "sweep_or_rare_entry",
  878|     econ_stride: int = 1,
  879|     max_bars: int = 0,
  880|     progress_every: int = 5000,
  881| ) -> dict[str, Any]:
  882|     bars = collect_gaussian_shadow_bars(
  883|         csv_path,
  884|         instrument=instrument,
  885|         progress_every=progress_every,
  886|         max_bars=max_bars,
  887|     )
  888|     candles = _load_candles(csv_path)
  889|     rep = evaluate_gaussian_family_shadow(
  890|         bars,
  891|         candles,
  892|         instrument=instrument,
  893|         candidate_mode=candidate_mode,
  894|         econ_stride=econ_stride,
  895|     )
  896|     rep["csv_path"] = str(csv_path)
  897|     return rep

### research.zone_mapping.gaussian_family_shadow_eval:evaluate_gaussian_family_shadow  (src/research/zone_mapping/gaussian_family_shadow_eval.py:736-870)
  736| def evaluate_gaussian_family_shadow(
  737|     bars: Sequence[GaussianShadowBar],
  738|     candles: Sequence[Candle],
  739|     *,
  740|     instrument: str,
  741|     candidate_mode: str = "sweep_or_rare_entry",
  742|     sl_atr_mult: float = 1.0,
  743|     tp_atr_mult: float = 2.0,
  744|     max_forward: int = 40,
  745|     econ_stride: int = 1,
  746|     rare_zones: Sequence[str] = RARE_ZONES,
  747| ) -> dict[str, Any]:
  748|     """Full report: agreement global + contexts + economic subsets."""
  749|     overall = _agreement_pack(bars)
  750|     by_context: dict[str, Any] = {}
  751|     for ctx in CONTEXTS:
  752|         subset = _filter_context(bars, ctx)
  753|         by_context[ctx] = _agreement_pack(subset)
  754| 
  755|     # CRT state distribution
  756|     state_counts = Counter(b.crt_state for b in bars)
  757| 
  758|     cands = _candidate_bars(bars, mode=candidate_mode)
  759|     cand_agree = _agreement_pack(cands)
  760|     h_edges = _tercile_edges([b.score_h for b in cands])
  761|     ml_edges = _tercile_edges([b.score_ml for b in cands])
  762|     abs_delta_edges = _tercile_edges([abs(b.delta) for b in cands])
  763|     economic: dict[str, Any] = {
  764|         "candidate_mode": candidate_mode,
  765|         "candidate_agreement": cand_agree,
  766|         "exit_model": "intrabar_fixed",
  767|         "cost_round_trip_bps": DEFAULT_COST_MODEL.round_trip_bps,
  768|         "sl_atr_mult": sl_atr_mult,
  769|         "tp_atr_mult": tp_atr_mult,
  770|         "max_forward": max_forward,
  771|         "econ_stride": econ_stride,
  772|         "tercile_edges": {
  773|             "score_h": {"p33": h_edges[0], "p66": h_edges[1]},
  774|             "score_ml": {"p33": ml_edges[0], "p66": ml_edges[1]},
  775|             "abs_delta": {"p33": abs_delta_edges[0], "p66": abs_delta_edges[1]},
  776|         },
  777|         "subsets": {},
  778|     }
  779|     for name in ECON_SUBSETS:
  780|         sub = _subset(
  781|             cands,
  782|             name,
  783|             h_edges=h_edges,
  784|             ml_edges=ml_edges,
  785|             abs_delta_edges=abs_delta_edges,
  786|         )
  787|         economic["subsets"][name] = _econ_stats(
  788|             sub,
  789|             candles,
  790|             instrument=instrument,
  791|             sl_atr_mult=sl_atr_mult,
  792|             tp_atr_mult=tp_atr_mult,
  793|             max_forward=max_forward,
  794|             stride=econ_stride,
  795|         )
  796| 
  797|     # Economic × geometry — continuous subsets when binary thr saturates
  798|     geo_econ: dict[str, Any] = {}
  799|     for geo in ("SWEEP", "RANGE", "RARE_ENTRY", "BOUNDARY"):
  800|         geo_bars = _filter_context(bars, geo)
  801|         geo_cands = _candidate_bars(geo_bars, mode="all_directional")
  802|         g_h = _tercile_edges([b.score_h for b in geo_cands])
  803|         g_ml = _tercile_edges([b.score_ml for b in geo_cands])
  804|         g_ad = _tercile_edges([abs(b.delta) for b in geo_cands])
  805|         pack: dict[str, Any] = {
  806|             "n_context_bars": len(geo_bars),
  807|             "agreement": _agreement_pack(geo_cands),
  808|             "tercile_edges": {
  809|                 "score_h": {"p33": g_h[0], "p66": g_h[1]},
  810|                 "score_ml": {"p33": g_ml[0], "p66": g_ml[1]},
  811|                 "abs_delta": {"p33": g_ad[0], "p66": g_ad[1]},
  812|             },
  813|             "subsets": {},
  814|         }
  815|         for name in (
  816|             "base",
  817|             "h_pass",
  818|             "ml_pass",
  819|             "agree_high",
  820|             "disagree",
  821|             "h_top_tercile",
  822|             "h_bot_tercile",
  823|             "ml_top_tercile",
  824|             "ml_bot_tercile",
  825|             "low_abs_delta",
  826|             "high_abs_delta",
  827|         ):
  828|             sub = _subset(
  829|                 geo_cands,
  830|                 name,
  831|                 h_edges=g_h,
  832|                 ml_edges=g_ml,
  833|                 abs_delta_edges=g_ad,
  834|             )
  835|             pack["subsets"][name] = _econ_stats(
  836|                 sub,
  837|                 candles,
  838|                 instrument=instrument,
  839|                 sl_atr_mult=sl_atr_mult,
  840|                 tp_atr_mult=tp_atr_mult,
  841|                 max_forward=max_forward,
  842|                 stride=max(econ_stride, 1),
  843|             )
  844|         geo_econ[geo] = pack
  845| 
  846|     ml_reasons = Counter(b.ml_reason for b in bars)
  847|     return {
  848|         "schema_version": SCHEMA_VERSION,
  849|         "instrument": instrument,
  850|         "authority": "research_only",
  851|         "production_behavior_changed": False,
  852|         "removed_selector_contract": "shadow_ml",
  853|         "agree_threshold": AGREE_THR,
  854|         "rare_zones": list(rare_zones),
  855|         "n_bars": len(bars),
  856|         "crt_state_counts": dict(state_counts),
  857|         "ml_reason_counts": dict(ml_reasons),
  858|         "overall": overall,
  859|         "by_geometry_context": by_context,
  860|         "economic": economic,
  861|         "economic_by_geometry": geo_econ,
  862|         "notes": [
  863|             "Agreement uses EngineRunner shadow_ml contract: (H>=0.5)==(ML>=0.5).",
  864|             "If binary_thr_informative=false, both models never cross 0.5 — use pearson + terciles + |delta| strata.",
  865|             "Economic outcomes are forward_walk(intrabar_fixed) net of 12 bps — not spine ledger.",
  866|             "Candidate base default = SWEEP bars ∪ rare-zone entry bars with direction+ATR.",
  867|             "No fusion authority; do not promote from this report alone.",
  868|             "MLGaussianEngine registers FeatureSchemaRegistry under version id (not only model file path).",
  869|         ],
  870|     }

### research.zone_mapping.gaussian_family_shadow_eval:_agreement_pack  (src/research/zone_mapping/gaussian_family_shadow_eval.py:395-457)
  395| def _agreement_pack(bars: Sequence[GaussianShadowBar]) -> dict[str, Any]:
  396|     n = len(bars)
  397|     if n == 0:
  398|         return {
  399|             "n": 0,
  400|             "agreement_rate": None,
  401|             "mean_abs_delta": None,
  402|             "mean_delta": None,
  403|             "mean_score_h": None,
  404|             "mean_score_ml": None,
  405|             "ml_fallback_rate": None,
  406|             "h_pass_rate": None,
  407|             "ml_pass_rate": None,
  408|             "agree_high_rate": None,
  409|             "agree_low_rate": None,
  410|             "disagree_rate": None,
  411|             "pearson_h_ml": None,
  412|             "min_score_h": None,
  413|             "min_score_ml": None,
  414|             "p10_score_h": None,
  415|             "p10_score_ml": None,
  416|             "p90_score_h": None,
  417|             "p90_score_ml": None,
  418|             "binary_thr_informative": None,
  419|         }
  420|     n_agree = sum(1 for b in bars if b.agreement)
  421|     abs_deltas = [abs(b.delta) for b in bars]
  422|     deltas = [b.delta for b in bars]
  423|     hs = [b.score_h for b in bars]
  424|     mls = [b.score_ml for b in bars]
  425|     n_fb = sum(1 for b in bars if b.ml_reason == "ml_gaussian_fallback")
  426|     n_h = sum(1 for b in bars if b.score_h >= AGREE_THR)
  427|     n_ml = sum(1 for b in bars if b.score_ml >= AGREE_THR)
  428|     n_ah = sum(1 for b in bars if b.score_h >= AGREE_THR and b.score_ml >= AGREE_THR)
  429|     n_al = sum(1 for b in bars if b.score_h < AGREE_THR and b.score_ml < AGREE_THR)
  430|     n_dis = n - n_agree
  431|     hs_s = sorted(hs)
  432|     mls_s = sorted(mls)
  433|     pearson = _pearson(hs, mls)
  434|     # Binary thr is informative only if both sides of 0.5 appear for at least one model
  435|     thr_info = not (n_h in (0, n) and n_ml in (0, n))
  436|     return {
  437|         "n": n,
  438|         "agreement_rate": round(n_agree / n, 4),
  439|         "mean_abs_delta": round(sum(abs_deltas) / n, 4),
  440|         "mean_delta": round(sum(deltas) / n, 4),
  441|         "mean_score_h": round(sum(hs) / n, 4),
  442|         "mean_score_ml": round(sum(mls) / n, 4),
  443|         "ml_fallback_rate": round(n_fb / n, 4),
  444|         "h_pass_rate": round(n_h / n, 4),
  445|         "ml_pass_rate": round(n_ml / n, 4),
  446|         "agree_high_rate": round(n_ah / n, 4),
  447|         "agree_low_rate": round(n_al / n, 4),
  448|         "disagree_rate": round(n_dis / n, 4),
  449|         "pearson_h_ml": (round(pearson, 4) if pearson is not None else None),
  450|         "min_score_h": round(hs_s[0], 4),
  451|         "min_score_ml": round(mls_s[0], 4),
  452|         "p10_score_h": round(_percentile_value(hs_s, 0.10), 4),
  453|         "p10_score_ml": round(_percentile_value(mls_s, 0.10), 4),
  454|         "p90_score_h": round(_percentile_value(hs_s, 0.90), 4),
  455|         "p90_score_ml": round(_percentile_value(mls_s, 0.90), 4),
  456|         "binary_thr_informative": thr_info,
  457|     }

### research.zone_mapping.gaussian_family_shadow_eval:_pearson  (src/research/zone_mapping/gaussian_family_shadow_eval.py:371-382)
  371| def _pearson(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
  372|     n = len(xs)
  373|     if n < 3 or n != len(ys):
  374|         return None
  375|     mx = sum(xs) / n
  376|     my = sum(ys) / n
  377|     num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
  378|     dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
  379|     dy = math.sqrt(sum((y - my) ** 2 for y in ys))
  380|     if dx <= 0 or dy <= 0:
  381|         return None
  382|     return float(num / (dx * dy))

### research.zone_mapping.gaussian_family_shadow_eval:_percentile_value  (src/research/zone_mapping/gaussian_family_shadow_eval.py:385-392)
  385| def _percentile_value(sorted_vals: Sequence[float], p: float) -> float:
  386|     """p in [0,1]; nearest-rank on pre-sorted list."""
  387|     if not sorted_vals:
  388|         return 0.0
  389|     if len(sorted_vals) == 1:
  390|         return float(sorted_vals[0])
  391|     idx = min(len(sorted_vals) - 1, max(0, int(round(p * (len(sorted_vals) - 1)))))
  392|     return float(sorted_vals[idx])

### research.zone_mapping.gaussian_family_shadow_eval:_filter_context  (src/research/zone_mapping/gaussian_family_shadow_eval.py:460-483)
  460| def _filter_context(
  461|     bars: Sequence[GaussianShadowBar],
  462|     context: str,
  463| ) -> list[GaussianShadowBar]:
  464|     c = context.upper()
  465|     if c == "ALL":
  466|         return list(bars)
  467|     if c == "RANGE":
  468|         return [b for b in bars if b.crt_state == "RANGE"]
  469|     if c == "SWEEP":
  470|         return [b for b in bars if b.crt_state == "SWEEP"]
  471|     if c == "DISPLACEMENT":
  472|         return [b for b in bars if b.crt_state == "DISPLACEMENT"]
  473|     if c == "RARE_ZONE":
  474|         return [b for b in bars if b.is_rare_zone]
  475|     if c == "RARE_ENTRY":
  476|         return [b for b in bars if b.is_rare_entry]
  477|     if c == "BOUNDARY":
  478|         return [b for b in bars if b.is_boundary]
  479|     if c == "RARE_ENTRY_SWEEP":
  480|         return [b for b in bars if b.is_rare_entry and b.crt_state == "SWEEP"]
  481|     if c == "BOUNDARY_SWEEP":
  482|         return [b for b in bars if b.is_boundary and b.crt_state == "SWEEP"]
  483|     raise ValueError(f"unknown context {context!r}")

### research.zone_mapping.gaussian_family_shadow_eval:_candidate_bars  (src/research/zone_mapping/gaussian_family_shadow_eval.py:486-510)
  486| def _candidate_bars(
  487|     bars: Sequence[GaussianShadowBar],
  488|     mode: str = "sweep_or_rare_entry",
  489| ) -> list[GaussianShadowBar]:
  490|     """Fixed economic candidate base (pre-Gaussian filter)."""
  491|     m = mode.lower()
  492|     out: list[GaussianShadowBar] = []
  493|     for b in bars:
  494|         if b.direction == 0 or b.atr_price <= 0:
  495|             continue
  496|         if m == "all_directional":
  497|             out.append(b)
  498|         elif m == "sweep":
  499|             if b.crt_state == "SWEEP":
  500|                 out.append(b)
  501|         elif m == "rare_entry":
  502|             if b.is_rare_entry:
  503|                 out.append(b)
  504|         elif m == "trade_opened":
  505|             if "TRADE_OPENED" in (b.crt_action or ""):
  506|                 out.append(b)
  507|         else:  # sweep_or_rare_entry
  508|             if b.crt_state == "SWEEP" or b.is_rare_entry:
  509|                 out.append(b)
  510|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars  src/research/zone_mapping/gaussian_family_shadow_eval.py:155  `def collect_gaussian_shadow_bars(`  - Stream OHLCV → FeaturePipeline + CRT + ZoneMapper + H/ML (shadow_ml contract).
- research.zone_mapping.gaussian_family_shadow_eval:_load_candles  src/research/zone_mapping/gaussian_family_shadow_eval.py:677  `def _load_candles(csv_path: str) -> list[Candle]:`
- research.zone_mapping.gaussian_family_shadow_eval:_subset  src/research/zone_mapping/gaussian_family_shadow_eval.py:520  `def _subset(`
- research.zone_mapping.gaussian_family_shadow_eval:_econ_stats  src/research/zone_mapping/gaussian_family_shadow_eval.py:580  `def _econ_stats(`  - Honest forward_walk net expectancy for a bar subset.
TRIVIAL (omitted, <= 4 lines): _tercile_edges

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


============================== PACKET B-0401 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0401 (tier B) - root research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_dict
- Intended behaviour (spec):
  [research.zone_mapping.historical_zone_mapper] (authority: src/research/zone_mapping/historical_zone_mapper.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - HistoricalZoneMapper — every-bar (or batch) zone cluster assignment.
  - P1a: pure feature-dict mapping. Does NOT import CRT, EngineRunner, Fusion, or DecisionEngine. Reuses engines.zone_cluster_score.score_zone_cluster so scores match the EngineRunner hard zone stage under identical knobs + registry.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneMapConfig.from_dict -> HistoricalZoneMapper.map_frame [i] -> build_neutral_feature_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_dict  (src/research/zone_mapping/historical_zone_mapper.py:40-55)
   40|     def from_dict(cls, d: Mapping[str, Any]) -> "ZoneMapConfig":
   41|         k = require_all(
   42|             d,
   43|             ["registry_path", "feature_cluster_similarity_cluster_threshold", "top_k", "cluster_min_n",
   44|              "cluster_spread_max", "feature_cluster_similarity_min_samples", "execution_mode"],
   45|             section_name="engine_runner", consumer="ZoneMapConfig",
   46|         )
   47|         return cls(
   48|             registry_path=str(k["registry_path"]),
   49|             feature_cluster_similarity_cluster_threshold=float(k["feature_cluster_similarity_cluster_threshold"]),
   50|             top_k=int(k["top_k"]),
   51|             cluster_min_n=int(k["cluster_min_n"]),
   52|             cluster_spread_max=float(k["cluster_spread_max"]),
   53|             feature_cluster_similarity_min_samples=int(k["feature_cluster_similarity_min_samples"]),
   54|             execution_mode=str(k["execution_mode"]),
   55|         )

### research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_frame  (src/research/zone_mapping/historical_zone_mapper.py:143-170)
  143|     def map_frame(
  144|         self,
  145|         rows: Sequence[Mapping[str, Any]],
  146|         *,
  147|         timestamps: Optional[Sequence[str]] = None,
  148|         instrument: str = "",
  149|     ) -> list[dict]:
  150|         """
  151|         Map a batch of feature dicts (one record per row).
  152| 
  153|         Does not run FeaturePipeline — caller supplies canonical feature dicts.
  154|         """
  155|         if timestamps is not None and len(timestamps) != len(rows):
  156|             raise ValueError(
  157|                 f"timestamps length {len(timestamps)} != rows length {len(rows)}"
  158|             )
  159|         out: list[dict] = []
  160|         for i, row in enumerate(rows):
  161|             ts = timestamps[i] if timestamps is not None else None
  162|             out.append(
  163|                 self.map_row(
  164|                     row,
  165|                     timestamp=ts,
  166|                     bar_index=i,
  167|                     instrument=instrument,
  168|                 )
  169|             )
  170|         return out

### research.zone_mapping.historical_zone_mapper:build_neutral_feature_dict  (src/research/zone_mapping/historical_zone_mapper.py:186-216)
  186| def build_neutral_feature_dict(**overrides: Any) -> dict:
  187|     """
  188|     TRADE_OPENED-shaped synthetic feature dict: all CANONICAL_FEATURES present.
  189| 
  190|     Defaults are finite, adapter-friendly values; override for diversity.
  191|     """
  192|     base = {name: 0.0 for name in CANONICAL_FEATURES}
  193|     base.update(
  194|         {
  195|             "open": 100.0,
  196|             "high": 101.0,
  197|             "low": 99.0,
  198|             "close": 100.5,
  199|             "volume": 1000.0,
  200|             "volume_ratio": 1.0,
  201|             "ema_fast": 100.2,
  202|             "ema_slow": 100.0,
  203|             "ema_spread": 0.2,
  204|             "momentum_score": 0.1,
  205|             "atr": 0.5,
  206|             "volatility_ratio": 1.0,
  207|             "rsi_14": 50.0,
  208|             "body_ratio": 0.5,
  209|             "disp_strength": 0.3,
  210|             "retest_depth": 0.4,
  211|             "session": 1.0,  # london (canonical int)
  212|             "hour_of_day": 10.0,
  213|         }
  214|     )
  215|     base.update(overrides)
  216|     return base
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_row  src/research/zone_mapping/historical_zone_mapper.py:98  `def map_row(`  - Score one TRADE_OPENED-shaped (or any-bar) feature dict.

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


============================== PACKET B-0402 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0402 (tier B) - root research.zone_mapping.boundary_hypothesis_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.boundary_hypothesis_eval] (authority: src/research/zone_mapping/boundary_hypothesis_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry-boundary hypothesis test.
  - H1: DISPLACEMENT is enriched near zone *boundaries* (small best−second margin), not near zone *centers* (large margin / high center similarity).
  - H2: Under CRT-context conditioning (esp. SWEEP), margin explains DISPLACEMENT better than cluster_score — which can invert (high score → lower hit rate).
  - Measures -------- margin = best_zone_score − second_best_score (from top-2 Gaussian similarities) cluster_score = EngineRunner hard-path cluster aggregate
  - - Mean margin / score for DISPLACEMENT bars vs non-DISPLACEMENT - Same for DISPLACEMENT *starts* - Quintile enrichment: P(DISPLACEMENT | margin quintile) vs P(DISPLACEMENT | score quintile) - Conditioned on crt_state ∈ {RANGE, SWEEP, ALL} - Rank-style lift: top-20% lowest margin vs top-20% highest cluster_score
  [research.zone_mapping.displacement_zone_event_study] (authority: src/research/zone_mapping/displacement_zone_event_study.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Lead/lag event study: CRT DISPLACEMENT starts vs zone assignments.
  - For each bar where CRT state first enters DISPLACEMENT: - window [t-H, t+H] of best_zone_id (default H=10) - occupancy of rare geometry zones {zone_1, zone_4, zone_5, zone_6} - timing of transitions *into* those zones relative to t=0
  - Research-only. No admission authority.
  [research.zone_mapping.historical_zone_mapper] (authority: src/research/zone_mapping/historical_zone_mapper.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - HistoricalZoneMapper — every-bar (or batch) zone cluster assignment.
  - P1a: pure feature-dict mapping. Does NOT import CRT, EngineRunner, Fusion, or DecisionEngine. Reuses engines.zone_cluster_score.score_zone_cluster so scores match the EngineRunner hard zone stage under identical knobs + registry.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneMapConfig.from_prod_engine_runner -> _require -> HistoricalZoneMapper.map_row [i] -> evaluate_boundary_hypothesis [i] -> find_displacement_starts -> _forward_disp_start -> _enrichment_table -> _quantile_edges
- Called from: research.zone_mapping.boundary_hypothesis_eval:run_from_csv, research.zone_mapping.build_corpus_zone_map:map_corpus_frame, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels, research.zone_mapping.displacement_zone_event_study:compute_displacement_zone_event_study, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  (src/research/zone_mapping/historical_zone_mapper.py:58-80)
   58|     def from_prod_engine_runner(cls) -> "ZoneMapConfig":
   59|         """Load knobs from active production engine_runner (fail-closed)."""
   60|         from config_layer.production_config import get_prod_section
   61| 
   62|         er = get_prod_section("engine_runner")
   63|         zg = _require(er, "feature_cluster_similarity", "engine_runner")
   64|         if not isinstance(zg, Mapping):
   65|             raise TypeError("engine_runner.feature_cluster_similarity must be a mapping")
   66|         return cls(
   67|             registry_path=str(_require(er, "feature_cluster_similarity_registry_path", "engine_runner")),
   68|             feature_cluster_similarity_cluster_threshold=float(
   69|                 _require(er, "feature_cluster_similarity_cluster_threshold", "engine_runner")
   70|             ),
   71|             top_k=int(_require(zg, "top_k", "engine_runner.feature_cluster_similarity")),
   72|             cluster_min_n=int(_require(zg, "cluster_min_n", "engine_runner.feature_cluster_similarity")),
   73|             cluster_spread_max=float(
   74|                 _require(zg, "cluster_spread_max", "engine_runner.feature_cluster_similarity")
   75|             ),
   76|             feature_cluster_similarity_min_samples=int(_require(er, "feature_cluster_similarity_min_samples", "engine_runner")),
   77|             execution_mode=str(
   78|                 _require(er, "feature_cluster_similarity_execution_mode", "engine_runner")
   79|             ),
   80|         )

### research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_row  (src/research/zone_mapping/historical_zone_mapper.py:98-141)
   98|     def map_row(
   99|         self,
  100|         features: Mapping[str, Any],
  101|         *,
  102|         timestamp: Optional[str] = None,
  103|         bar_index: Optional[int] = None,
  104|         instrument: str = "",
  105|     ) -> dict:
  106|         """Score one TRADE_OPENED-shaped (or any-bar) feature dict."""
  107|         feat = dict(features)
  108|         scored = score_zone_cluster(
  109|             feat,
  110|             self._zone_gate,
  111|             feature_cluster_similarity_cluster_threshold=self.config.feature_cluster_similarity_cluster_threshold,
  112|             cluster_min_n=self.config.cluster_min_n,
  113|             cluster_spread_max=self.config.cluster_spread_max,
  114|             execution_mode=self.config.execution_mode,
  115|             zone_debug_config=None,
  116|         )
  117|         tops = [float(x) for x in (scored.get("top_scores") or [])]
  118|         best_sc = (
  119|             float(scored["best_zone_score"])
  120|             if scored.get("best_zone_score") is not None
  121|             else (tops[0] if tops else 0.0)
  122|         )
  123|         second_sc = tops[1] if len(tops) > 1 else 0.0
  124|         # Boundary proximity: small margin ⇒ competitive top-2 zones (near Voronoi edge).
  125|         margin = best_sc - second_sc
  126|         return {
  127|             "timestamp": timestamp if timestamp is not None else str(feat.get("timestamp", "")),
  128|             "instrument": instrument,
  129|             "bar_index": bar_index if bar_index is not None else -1,
  130|             "best_zone_id": scored.get("best_zone_id"),
  131|             "best_zone_score": best_sc,
  132|             "second_best_score": second_sc,
  133|             "margin_best_second": margin,
  134|             "top_scores": tops,
  135|             "cluster_score": float(scored["cluster_score"]),
  136|             "passed_cluster_threshold": bool(scored["passed"]),
  137|             "feature_cluster_similarity_cluster_threshold": float(self.config.feature_cluster_similarity_cluster_threshold),
  138|             "registry_sha256": self._registry_sha256,
  139|             "feature_schema_dim": CANONICAL_FEATURE_DIM,
  140|             "schema_version": SCHEMA_VERSION,
  141|         }

### research.zone_mapping.boundary_hypothesis_eval:evaluate_boundary_hypothesis  (src/research/zone_mapping/boundary_hypothesis_eval.py:202-398)
  202| def evaluate_boundary_hypothesis(
  203|     labels: Sequence[BarJointLabel],
  204|     *,
  205|     contexts: Sequence[str] = ("ALL", "RANGE", "SWEEP"),
  206|     n_bins: int = 5,
  207|     forward_K: int = 5,
  208| ) -> dict[str, Any]:
  209|     """
  210|     Test DISPLACEMENT enrichment near boundaries vs centers; compare to cluster_score.
  211| 
  212|     Context conditioning
  213|     --------------------
  214|     ALL:
  215|       - contemporaneous: crt_state == DISPLACEMENT vs not
  216|       - starts: DISPLACEMENT start bars vs not
  217|     RANGE / SWEEP:
  218|       - bars with that CRT state only
  219|       - positive = DISPLACEMENT *start* occurs in the next forward_K bars
  220|         (predictive; contemporaneous DISPLACEMENT is impossible inside RANGE/SWEEP)
  221|     """
  222|     n = len(labels)
  223|     starts = find_displacement_starts(labels)
  224|     disp_start_idx = sorted(e.t0_index for e in starts)
  225|     is_disp_state = [lab.crt_state == "DISPLACEMENT" for lab in labels]
  226|     is_disp_start = [False] * n
  227|     for e in starts:
  228|         if 0 <= e.t0_index < n:
  229|             is_disp_start[e.t0_index] = True
  230| 
  231|     by_context: dict[str, Any] = {}
  232|     for ctx in contexts:
  233|         if ctx == "ALL":
  234|             labs = list(labels)
  235|             y_state = is_disp_state
  236|             y_start = is_disp_start
  237|             y_fwd = [
  238|                 _forward_disp_start(disp_start_idx, i, forward_K) for i in range(n)
  239|             ]
  240|             mode = "contemporaneous_and_starts"
  241|         else:
  242|             labs = []
  243|             y_state = []  # unused for non-ALL
  244|             y_start = []
  245|             y_fwd = []
  246|             for i, lab in enumerate(labels):
  247|                 if lab.crt_state != ctx:
  248|                     continue
  249|                 labs.append(lab)
  250|                 y_state.append(False)
  251|                 y_start.append(False)
  252|                 y_fwd.append(_forward_disp_start(disp_start_idx, i, forward_K))
  253|             mode = f"forward_DISPLACEMENT_start_within_{forward_K}"
  254| 
  255|         if len(labs) < 50:
  256|             by_context[ctx] = {"n": len(labs), "insufficient": True}
  257|             continue
  258| 
  259|         # Primary positive for enrichment tables:
  260|         # ALL → contemporaneous DISPLACEMENT state; RANGE/SWEEP → forward start
  261|         y_primary = y_state if ctx == "ALL" else y_fwd
  262| 
  263|         margin_vals = [lab.margin_best_second for lab in labs]
  264|         score_vals = [lab.cluster_score for lab in labs]
  265|         m_pos = [lab.margin_best_second for lab, y in zip(labs, y_primary) if y]
  266|         m_neg = [lab.margin_best_second for lab, y in zip(labs, y_primary) if not y]
  267|         s_pos = [lab.cluster_score for lab, y in zip(labs, y_primary) if y]
  268|         s_neg = [lab.cluster_score for lab, y in zip(labs, y_primary) if not y]
  269| 
  270|         enr_margin = _enrichment_table(
  271|             labs,
  272|             feature="margin_best_second",
  273|             positive=y_primary,
  274|             n_bins=n_bins,
  275|             invert_for_boundary=True,
  276|         )
  277|         enr_score = _enrichment_table(
  278|             labs,
  279|             feature="cluster_score",
  280|             positive=y_primary,
  281|             n_bins=n_bins,
  282|             invert_for_boundary=False,
  283|         )
  284| 
  285|         # For ALL also keep start-based enrichment
  286|         enr_margin_start = None
  287|         enr_score_start = None
  288|         if ctx == "ALL":
  289|             enr_margin_start = _enrichment_table(
  290|                 labs,
  291|                 feature="margin_best_second",
  292|                 positive=y_start,
  293|                 n_bins=n_bins,
  294|                 invert_for_boundary=True,
  295|             )
  296|             enr_score_start = _enrichment_table(
  297|                 labs,
  298|                 feature="cluster_score",
  299|                 positive=y_start,
  300|                 n_bins=n_bins,
  301|                 invert_for_boundary=False,
  302|             )
  303| 
  304|         by_context[ctx] = {
  305|             "n": len(labs),
  306|             "positive_definition": mode,
  307|             "n_positive": sum(1 for y in y_primary if y),
  308|             "n_displacement_state": sum(1 for y in y_state if y) if ctx == "ALL" else None,
  309|             "n_displacement_starts_on_subset": (
  310|                 sum(1 for y in y_start if y) if ctx == "ALL" else sum(1 for y in y_fwd if y)
  311|             ),
  312|             "mean_margin_all": _mean(margin_vals),
  313|             "mean_margin_positive": _mean(m_pos),
  314|             "mean_margin_negative": _mean(m_neg),
  315|             # aliases for markdown / back-compat naming
  316|             "mean_margin_DISPLACEMENT_state": _mean(m_pos) if ctx == "ALL" else None,
  317|             "mean_margin_other_state": _mean(m_neg) if ctx == "ALL" else None,
  318|             "delta_margin_disp_minus_other": (
  319|                 (_mean(m_pos) - _mean(m_neg)) if m_pos and m_neg else None
  320|             ),
  321|             "mean_cluster_score_all": _mean(score_vals),
  322|             "mean_cluster_score_positive": _mean(s_pos),
  323|             "mean_cluster_score_negative": _mean(s_neg),
  324|             "mean_cluster_score_DISPLACEMENT_state": _mean(s_pos) if ctx == "ALL" else None,
  325|             "mean_cluster_score_other_state": _mean(s_neg) if ctx == "ALL" else None,
  326|             "delta_score_disp_minus_other": (
  327|                 (_mean(s_pos) - _mean(s_neg)) if s_pos and s_neg else None
  328|             ),
  329|             "enrichment_DISPLACEMENT_state": {
  330|                 "margin": enr_margin,
  331|                 "cluster_score": enr_score,
  332|             },
  333|             "enrichment_DISPLACEMENT_start": {
  334|                 "margin": enr_margin_start,
  335|                 "cluster_score": enr_score_start,
  336|             }
  337|             if ctx == "ALL"
  338|             else {"margin": enr_margin, "cluster_score": enr_score},
  339|             "top20pct": {
  340|                 "lowest_margin_state": _top_frac_hit_rate(
  341|                     labs, y_primary, feature="margin_best_second", frac=0.2, lowest=True
  342|                 ),
  343|                 "highest_margin_state": _top_frac_hit_rate(
  344|                     labs, y_primary, feature="margin_best_second", frac=0.2, lowest=False
  345|                 ),
  346|                 "lowest_score_state": _top_frac_hit_rate(
  347|                     labs, y_primary, feature="cluster_score", frac=0.2, lowest=True
  348|                 ),
  349|                 "highest_score_state": _top_frac_hit_rate(
  350|                     labs, y_primary, feature="cluster_score", frac=0.2, lowest=False
  351|                 ),
  352|             },
  353|             "hypothesis_support": {
  354|                 "margin_lower_on_positive": (
  355|                     _mean(m_pos) is not None
  356|                     and _mean(m_neg) is not None
  357|                     and _mean(m_pos) < _mean(m_neg)
  358|                 ),
  359|                 "score_higher_on_positive": (
  360|                     _mean(s_pos) is not None
  361|                     and _mean(s_neg) is not None
  362|                     and _mean(s_pos) > _mean(s_neg)
  363|                 ),
  364|                 "margin_boundary_bin_corr": enr_margin["bin_index_hit_rate_corr"],
  365|                 "score_center_bin_corr": enr_score["bin_index_hit_rate_corr"],
  366|                 "boundary_hyp_supported_for_state": enr_margin["bin_index_hit_rate_corr"]
  367|                 < -0.3,
  368|                 "score_hyp_supported_for_state": enr_score["bin_index_hit_rate_corr"]
  369|                 > 0.3,
  370|                 "score_inverted_for_state": enr_score["bin_index_hit_rate_corr"] < -0.3,
  371|                 # aliases used by CLI / markdown
  372|                 "margin_lower_on_DISPLACEMENT": (
  373|                     _mean(m_pos) is not None
  374|                     and _mean(m_neg) is not None
  375|                     and _mean(m_pos) < _mean(m_neg)
  376|                 ),
  377|                 "score_higher_on_DISPLACEMENT": (
  378|                     _mean(s_pos) is not None
  379|                     and _mean(s_neg) is not None
  380|                     and _mean(s_pos) > _mean(s_neg)
  381|                 ),
  382|             },
  383|         }
  384| 
  385|     return {
  386|         "schema_version": "boundary_hypothesis_eval_v1",
  387|         "n_bars": n,
  388|         "forward_K": forward_K,
  389|         "definitions": {
  390|             "margin_best_second": "best_zone_score − second_best_score (top-2 similarities)",
  391|             "boundary": "small margin (competitive zones)",
  392|             "center": "large margin (dominant single zone)",
  393|             "cluster_score": "EngineRunner hard-path cluster aggregate",
  394|             "ALL_positive": "crt_state == DISPLACEMENT (contemporaneous)",
  395|             "RANGE_SWEEP_positive": f"DISPLACEMENT start within next {forward_K} bars",
  396|         },
  397|         "by_context": by_context,
  398|     }

### research.zone_mapping.displacement_zone_event_study:find_displacement_starts  (src/research/zone_mapping/displacement_zone_event_study.py:35-49)
   35| def find_displacement_starts(labels: Sequence[BarJointLabel]) -> list[DisplacementEvent]:
   36|     """Indices of first bar of each DISPLACEMENT run."""
   37|     events: list[DisplacementEvent] = []
   38|     prev = None
   39|     for i, lab in enumerate(labels):
   40|         if lab.crt_state == "DISPLACEMENT" and prev != "DISPLACEMENT":
   41|             events.append(
   42|                 DisplacementEvent(
   43|                     t0_index=i,
   44|                     timestamp=lab.timestamp,
   45|                     candle_index=lab.candle_index,
   46|                 )
   47|             )
   48|         prev = lab.crt_state
   49|     return events

### research.zone_mapping.boundary_hypothesis_eval:_forward_disp_start  (src/research/zone_mapping/boundary_hypothesis_eval.py:188-199)
  188| def _forward_disp_start(
  189|     disp_start_indices: Sequence[int], i: int, K: int
  190| ) -> bool:
  191|     """True if a DISPLACEMENT start occurs in (i, i+K] (strictly after bar i)."""
  192|     hi = i + K
  193|     for d in disp_start_indices:
  194|         if d <= i:
  195|             continue
  196|         if d > hi:
  197|             break
  198|         return True
  199|     return False

### research.zone_mapping.boundary_hypothesis_eval:_enrichment_table  (src/research/zone_mapping/boundary_hypothesis_eval.py:67-152)
   67| def _enrichment_table(
   68|     labels: Sequence[BarJointLabel],
   69|     *,
   70|     feature: str,  # "margin_best_second" | "cluster_score"
   71|     positive: Sequence[bool],
   72|     n_bins: int = 5,
   73|     invert_for_boundary: bool = False,
   74| ) -> dict[str, Any]:
   75|     """
   76|     Bin feature into equal-count quintiles; report P(positive) per bin.
   77| 
   78|     If invert_for_boundary and feature is margin, bin 0 = lowest margin (boundary).
   79|     """
   80|     assert len(labels) == len(positive)
   81|     if feature == "cluster_score":
   82|         vals = [float(lab.cluster_score) for lab in labels]
   83|     elif feature == "margin_best_second":
   84|         vals = [float(lab.margin_best_second) for lab in labels]
   85|     else:
   86|         raise ValueError(f"unknown feature {feature!r}")
   87| 
   88|     edges = _quantile_edges(vals, n_bins)
   89|     bin_pos = [0] * n_bins
   90|     bin_n = [0] * n_bins
   91|     for v, y in zip(vals, positive):
   92|         b = _bin_index(v, edges)
   93|         bin_n[b] += 1
   94|         if y:
   95|             bin_pos[b] += 1
   96| 
   97|     base_rate = sum(1 for y in positive if y) / len(positive) if positive else 0.0
   98|     rows = []
   99|     for b in range(n_bins):
  100|         n = bin_n[b]
  101|         p = float(bin_pos[b]) / n if n else 0.0
  102|         rows.append(
  103|             {
  104|                 "bin": b,
  105|                 "n": n,
  106|                 "feature_lo": edges[b],
  107|                 "feature_hi": edges[b + 1],
  108|                 "hit_rate": p,
  109|                 "lift_vs_base": (p / base_rate) if base_rate > 0 else None,
  110|                 "label": (
  111|                     "boundary(low margin)"
  112|                     if invert_for_boundary and b == 0
  113|                     else (
  114|                         "center(high margin)"
  115|                         if invert_for_boundary and b == n_bins - 1
  116|                         else (
  117|                             "low score"
  118|                             if not invert_for_boundary and b == 0
  119|                             else (
  120|                                 "high score"
  121|                                 if not invert_for_boundary and b == n_bins - 1
  122|                                 else f"bin_{b}"
  123|                             )
  124|                         )
  125|                     )
  126|                 ),
  127|             }
  128|         )
  129| 
  130|     # Monotonicity score: for margin (boundary hyp), hit rate should fall with bin index
  131|     # Spearman-like: correlation of bin index with hit_rate
  132|     if n_bins >= 2:
  133|         xs = list(range(n_bins))
  134|         ys = [r["hit_rate"] for r in rows]
  135|         mx = sum(xs) / n_bins
  136|         my = sum(ys) / n_bins
  137|         num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
  138|         denx = sum((x - mx) ** 2 for x in xs) ** 0.5
  139|         deny = sum((y - my) ** 2 for y in ys) ** 0.5
  140|         corr = float(num / (denx * deny)) if denx > 0 and deny > 0 else 0.0
  141|     else:
  142|         corr = 0.0
  143| 
  144|     return {
  145|         "feature": feature,
  146|         "n_bins": n_bins,
  147|         "base_rate": base_rate,
  148|         "bins": rows,
  149|         "bin_index_hit_rate_corr": corr,
  150|         # boundary support: negative corr for margin (higher bin = higher margin = lower hits)
  151|         "boundary_pattern_score": (-corr if invert_for_boundary else corr),
  152|     }

### research.zone_mapping.boundary_hypothesis_eval:_quantile_edges  (src/research/zone_mapping/boundary_hypothesis_eval.py:41-56)
   41| def _quantile_edges(values: Sequence[float], n_bins: int = 5) -> list[float]:
   42|     """Return n_bins+1 edges for equal-count bins (sorted unique-aware)."""
   43|     if not values:
   44|         return [0.0, 1.0]
   45|     s = sorted(values)
   46|     n = len(s)
   47|     edges = [s[0]]
   48|     for b in range(1, n_bins):
   49|         idx = min(n - 1, int(round(b * n / n_bins)))
   50|         edges.append(s[idx])
   51|     edges.append(s[-1] + 1e-15)
   52|     # ensure strictly increasing
   53|     for i in range(1, len(edges)):
   54|         if edges[i] <= edges[i - 1]:
   55|             edges[i] = edges[i - 1] + 1e-12
   56|     return edges
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.
- research.zone_mapping.boundary_hypothesis_eval:_mean  src/research/zone_mapping/boundary_hypothesis_eval.py:37  `def _mean(xs: Sequence[float]) -> Optional[float]:`
- research.zone_mapping.boundary_hypothesis_eval:_top_frac_hit_rate  src/research/zone_mapping/boundary_hypothesis_eval.py:155  `def _top_frac_hit_rate(`  - Hit rate in the extreme fraction of the feature distribution.
- research.zone_mapping.boundary_hypothesis_eval:_bin_index  src/research/zone_mapping/boundary_hypothesis_eval.py:59  `def _bin_index(x: float, edges: Sequence[float]) -> int:`
TRIVIAL (omitted, <= 4 lines): _require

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


EPIC-86 TIER D batch 44 (wave D1): 4 flows, ~1404 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0438 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0438 (tier D) - root scripts.research.erp_synth_4h_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_bars -> _ohlc -> bars_to_df -> intended_spec -> _design_engine_features -> _intended_engine_scores -> _topic_intendeds
- Called from: scripts.research.erp_synth_4h_trace:produce_compare

CODE (only these functions are under review; STUBS are context only)
### scripts.research.erp_synth_4h_trace:main  (scripts/research/erp_synth_4h_trace.py:939-966)
  939| def main() -> int:
  940|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  941|     bars = build_bars()
  942|     df = bars_to_df(bars)
  943|     df.to_csv(CSV_PATH, index=False)
  944| 
  945|     intended = intended_spec(bars)
  946|     INTENDED_PATH.write_text(json.dumps(intended, indent=2), encoding="utf-8")
  947| 
  948|     produced = produce_compare(bars, intended)
  949|     PRODUCED_PATH.write_text(json.dumps(produced, indent=2), encoding="utf-8")
  950| 
  951|     narrative = write_narrative(intended, produced)
  952|     NARRATIVE_PATH.write_text(narrative, encoding="utf-8")
  953| 
  954|     # also mirror narrative into docs for program discoverability
  955|     docs_copy = _ROOT / "docs" / "research-readiness" / "erp-synthetic-4h-trace.md"
  956|     docs_copy.write_text(narrative, encoding="utf-8")
  957| 
  958|     ok = produced["compare"].get("all_critical_pass")
  959|     print(f"Wrote {CSV_PATH}")
  960|     print(f"Wrote {INTENDED_PATH}")
  961|     print(f"Wrote {PRODUCED_PATH}")
  962|     print(f"Wrote {NARRATIVE_PATH}")
  963|     print(f"Wrote {docs_copy}")
  964|     print(f"CRITICAL_COMPARE={'PASS' if ok else 'FAIL'}")
  965|     print(json.dumps(produced["compare"], indent=2))
  966|     return 0 if ok else 1

### scripts.research.erp_synth_4h_trace:build_bars  (scripts/research/erp_synth_4h_trace.py:121-193)
  121| def build_bars() -> list[Bar]:
  122|     bars: list[Bar] = []
  123|     ts = START
  124|     idx = 0
  125| 
  126|     # ── Warmup: alternating micro range about 100 ───────────────────────────
  127|     for i in range(WARMUP_BARS):
  128|         # deliberate 2-bar oscillation — not random
  129|         if i % 2 == 0:
  130|             o, c = BASE - 0.05, BASE + 0.05
  131|         else:
  132|             o, c = BASE + 0.05, BASE - 0.05
  133|         o, h, l, c = _ohlc(o, max(o, c) + RANGE_HALF, min(o, c) - RANGE_HALF, c)
  134|         bars.append(Bar(idx, ts, o, h, l, c, 1000.0 + i, "warmup", "tight range for ATR window"))
  135|         ts += timedelta(minutes=15)
  136|         idx += 1
  137| 
  138|     event_start_ts = ts
  139|     # last close ~100
  140|     prev_c = bars[-1].close
  141| 
  142|     # Event relative construction
  143|     plan: list[tuple[str, str, float, float, float, float, float]] = []
  144|     # (phase, note, o, h, l, c, vol)
  145| 
  146|     # 0-2: continue range at top of morning
  147|     plan.append(("event_range", "range hold pre-sweep", prev_c, 100.35, 99.70, 100.10, 1100))
  148|     plan.append(("event_range", "range hold", 100.10, 100.40, 99.75, 100.05, 1050))
  149|     plan.append(("event_range", "range hold", 100.05, 100.30, 99.80, 100.00, 1000))
  150| 
  151|     # 3: SWEEP — print SWEEP_LOW, close back inside range
  152|     plan.append(("sweep", "liquidity sweep below range, close reclaimed", 100.00, 100.20, SWEEP_LOW, 99.90, 5000))
  153| 
  154|     # 4-5: DISPLACEMENT up
  155|     plan.append(("displacement", "impulsive bullish displacement bar 1", 99.90, 102.60, 99.85, DISP_CLOSE_1, 4500))
  156|     plan.append(("displacement", "impulsive bullish displacement bar 2", DISP_CLOSE_1, 103.50, 102.20, DISP_CLOSE_2, 4200))
  157| 
  158|     # 6-7: EXPANSION / hold highs
  159|     plan.append(("expansion", "expansion print toward design TP zone", DISP_CLOSE_2, EXPANSION_HIGH, 103.00, 103.80, 3000))
  160|     plan.append(("expansion", "hold near highs", 103.80, 104.10, 103.40, 103.70, 2800))
  161| 
  162|     # 8: RETEST — pullback that does not violate design SL (101)
  163|     plan.append(("retest", "retest pullback above design SL=101", 103.70, 103.75, RETEST_LOW, 101.80, 3500))
  164| 
  165|     # 9: ENTRY bar — reclaim; designed long entry = ENTRY_PRICE
  166|     plan.append(("entry", "reclaim / designed LONG entry bar", 101.80, 102.40, 101.70, 102.15, 3200))
  167| 
  168|     # 10: mild adverse — low 101.20 > SL 101.00 (must NOT stop out)
  169|     plan.append(("path", "adverse excursion short of SL", 102.15, 102.30, 101.20, 101.90, 2500))
  170| 
  171|     # 11-12: recovery
  172|     plan.append(("path", "recovery", 101.90, 102.80, 101.85, 102.60, 2200))
  173|     plan.append(("path", "grind higher", 102.60, 103.40, 102.50, 103.20, 2100))
  174| 
  175|     # 13: TP touch — high >= 104.00, low > 101 (TP_HIT intended)
  176|     plan.append(("path_tp", "designed TP touch high>=104", 103.20, 104.25, 103.10, 104.05, 4000))
  177| 
  178|     # 14-15: post-TP noise (forward_walk should already have exited at bar 13 path)
  179|     plan.append(("post", "post-outcome residual bar", 104.05, 104.40, 103.80, 104.10, 1800))
  180|     plan.append(("post", "post-outcome residual bar", 104.10, 104.30, 103.90, 104.00, 1700))
  181| 
  182|     assert len(plan) == EVENT_BARS, f"event plan length {len(plan)} != {EVENT_BARS}"
  183| 
  184|     for phase, note, o, h, l, c, vol in plan:
  185|         o, h, l, c = _ohlc(o, h, l, c)
  186|         bars.append(Bar(idx, ts, o, h, l, c, float(vol), phase, note))
  187|         ts += timedelta(minutes=15)
  188|         idx += 1
  189| 
  190|     assert bars[WARMUP_BARS + REL_SWEEP].phase == "sweep"
  191|     assert bars[WARMUP_BARS + REL_ENTRY].phase == "entry"
  192|     assert abs(bars[WARMUP_BARS + REL_SWEEP].low - SWEEP_LOW) < 1e-9
  193|     return bars

### scripts.research.erp_synth_4h_trace:bars_to_df  (scripts/research/erp_synth_4h_trace.py:196-206)
  196| def bars_to_df(bars: list[Bar]) -> pd.DataFrame:
  197|     return pd.DataFrame(
  198|         {
  199|             "timestamp": [b.timestamp.strftime("%Y-%m-%d %H:%M:%S") for b in bars],
  200|             "open": [b.open for b in bars],
  201|             "high": [b.high for b in bars],
  202|             "low": [b.low for b in bars],
  203|             "close": [b.close for b in bars],
  204|             "volume": [b.volume for b in bars],
  205|         }
  206|     )

### scripts.research.erp_synth_4h_trace:intended_spec  (scripts/research/erp_synth_4h_trace.py:324-409)
  324| def intended_spec(bars: list[Bar]) -> dict[str, Any]:
  325|     entry_abs = WARMUP_BARS + REL_ENTRY
  326|     entry_bar = bars[entry_abs]
  327|     sl_price = ENTRY_PRICE - SL_ATR_MULT * DESIGN_ATR
  328|     tp_price = ENTRY_PRICE + TP_ATR_MULT * DESIGN_ATR
  329|     # forward_walk uses 1-based duration: first future bar => time_to_tp=1
  330|     tp_rel = None
  331|     for j, b in enumerate(bars[entry_abs + 1 :]):
  332|         if b.high >= tp_price:
  333|             tp_rel = j + 1
  334|             break
  335| 
  336|     engine_feats = _design_engine_features(entry_bar)
  337|     engines_intended = _intended_engine_scores(engine_feats)
  338| 
  339|     return {
  340|         "schema_version": "1.0",
  341|         "instrument": INSTRUMENT,
  342|         "timeframe": TIMEFRAME,
  343|         "design_principle": "deterministic_scripted_geometry_not_random",
  344|         "warmup_bars": WARMUP_BARS,
  345|         "event_bars": EVENT_BARS,
  346|         "event_hours": EVENT_BARS * 0.25,
  347|         "start_timestamp": START.isoformat(sep=" "),
  348|         "event_start_timestamp": bars[WARMUP_BARS].timestamp.isoformat(sep=" "),
  349|         "event_end_timestamp": bars[-1].timestamp.isoformat(sep=" "),
  350|         "price_base": BASE,
  351|         "geometry": {
  352|             "sweep_low": SWEEP_LOW,
  353|             "displacement_closes": [DISP_CLOSE_1, DISP_CLOSE_2],
  354|             "expansion_high": EXPANSION_HIGH,
  355|             "retest_low": RETEST_LOW,
  356|             "entry_price": ENTRY_PRICE,
  357|             "design_atr": DESIGN_ATR,
  358|             "sl_atr_mult": SL_ATR_MULT,
  359|             "tp_atr_mult": TP_ATR_MULT,
  360|             "sl_price": sl_price,
  361|             "tp_price": tp_price,
  362|         },
  363|         "signal_intended": {
  364|             "direction": "long",
  365|             "entry_index": entry_abs,
  366|             "entry_timestamp": entry_bar.timestamp.isoformat(sep=" "),
  367|             "entry": ENTRY_PRICE,
  368|             "atr": DESIGN_ATR,
  369|             "sl_atr_mult": SL_ATR_MULT,
  370|             "tp_atr_mult": TP_ATR_MULT,
  371|             "meta": {
  372|                 "story": "sweep→displacement→expansion→retest→entry",
  373|                 "rel_indices": {
  374|                     "sweep": REL_SWEEP,
  375|                     "disp1": REL_DISP1,
  376|                     "retest": REL_RETEST,
  377|                     "entry": REL_ENTRY,
  378|                 },
  379|             },
  380|         },
  381|         "outcome_intended": {
  382|             "exit_model": "intrabar_fixed",
  383|             "outcome": "TP_HIT",
  384|             "tp_touch_bar_offset": tp_rel,
  385|             "must_not_touch_sl_before_tp": True,
  386|             "sl_price": sl_price,
  387|             "tp_price": tp_price,
  388|             "expected_rr_achieved_min": 2.0 - 1e-6,
  389|         },
  390|         "engines_feature_contract": engine_feats,
  391|         "engines_intended": engines_intended,
  392|         "topic_intended_transforms": _topic_intendeds(
  393|             sl_price, tp_price, entry_abs, tp_rel, engines_intended
  394|         ),
  395|         "bars": [
  396|             {
  397|                 "index": b.index,
  398|                 "timestamp": b.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  399|                 "open": b.open,
  400|                 "high": b.high,
  401|                 "low": b.low,
  402|                 "close": b.close,
  403|                 "volume": b.volume,
  404|                 "phase": b.phase,
  405|                 "note": b.note,
  406|             }
  407|             for b in bars
  408|         ],
  409|     }

### scripts.research.erp_synth_4h_trace:_design_engine_features  (scripts/research/erp_synth_4h_trace.py:209-249)
  209| def _design_engine_features(entry_bar: Bar) -> dict[str, Any]:
  210|     """Feature inputs for engines at entry — derived from scripted geometry.
  211| 
  212|     Not random: each field is justified by the bar story or explicit design constants.
  213|     """
  214|     br = float(cm_body_ratio(entry_bar.open, entry_bar.high, entry_bar.low, entry_bar.close))
  215|     # Displacement magnitude in price units (sweep low → disp2 close); atr-scaled in scoring.
  216|     disp_move = float(round(DISP_CLOSE_2 - SWEEP_LOW, 4))  # 103.2 - 98.5 = 4.7
  217|     return {
  218|         "open": entry_bar.open,
  219|         "high": entry_bar.high,
  220|         "low": entry_bar.low,
  221|         "close": entry_bar.close,
  222|         "body_ratio": br,
  223|         "disp_strength": disp_move,
  224|         "atr": DESIGN_ATR,
  225|         "retest_depth": DESIGN_RETEST_DEPTH,
  226|         "candles_since_sweep": DESIGN_CANDLES_SINCE_RETEST,
  227|         "sweep_detected": True,
  228|         "double_sweep": False,
  229|         "ema_fast": DESIGN_EMA_FAST,
  230|         "ema_slow": DESIGN_EMA_SLOW,
  231|         "momentum_score": DESIGN_MOMENTUM,
  232|         "zone_distance": DESIGN_ZONE_DISTANCE,
  233|         "zone_freshness": DESIGN_ZONE_FRESHNESS,
  234|         "zone_strength": DESIGN_ZONE_STRENGTH,
  235|         "direction": 1,  # LONG
  236|         "score_component_weights": list(SCORE_COMPONENT_WEIGHTS),
  237|         "justification": {
  238|             "sweep_detected": "event phase sweep printed SWEEP_LOW then reclaimed",
  239|             "double_sweep": "only one designed sweep bar",
  240|             "body_ratio": "canonical FM body/range on entry OHLC",
  241|             "disp_strength": "DISP_CLOSE_2 - SWEEP_LOW (price units of thrust)",
  242|             "atr": "DESIGN_ATR of the pack signal",
  243|             "retest_depth": "0.5 = mid-pocket (CRT s_retest peak by design)",
  244|             "candles_since_sweep": "entry is one bar after retest phase",
  245|             "ema_fast/slow": "bullish stack after displacement (design seed, not live EMA)",
  246|             "momentum_score": "positive thrust seed consistent with long path",
  247|             "zone_*": "soft-zone near retest structure (not zone_registry lookup)",
  248|         },
  249|     }

### scripts.research.erp_synth_4h_trace:_intended_engine_scores  (scripts/research/erp_synth_4h_trace.py:252-321)
  252| def _intended_engine_scores(feats: dict[str, Any]) -> dict[str, Any]:
  253|     """Closed-form intended scores using the same formulas engines use."""
  254|     crt_parts = compute_scores(
  255|         body_ratio=float(feats["body_ratio"]),
  256|         move=float(feats["disp_strength"]),
  257|         atr=float(feats["atr"]),
  258|         retest_depth=float(feats["retest_depth"]),
  259|         candles_since_sweep=int(feats["candles_since_sweep"]),
  260|         sweep_detected=bool(feats["sweep_detected"]),
  261|         double_sweep=bool(feats["double_sweep"]),
  262|         score_weights=tuple(feats["score_component_weights"]),
  263|     )
  264|     # RR polarity (same as CandleCommitment)
  265|     hi, lo, cl = float(feats["high"]), float(feats["low"]), float(feats["close"])
  266|     rng = hi - lo
  267|     if rng <= 1e-9:
  268|         rr_score = 0.0
  269|     else:
  270|         rr_score = round(max((hi - cl) / rng, (cl - lo) / rng), 4)
  271|     # Soft zone
  272|     zone_score = float(
  273|         _compute_soft_zone_score(
  274|             {
  275|                 "zone_distance": feats["zone_distance"],
  276|                 "zone_freshness": feats["zone_freshness"],
  277|                 "zone_strength": feats["zone_strength"],
  278|             }
  279|         )
  280|     )
  281|     # Heuristic gaussian closed form (mu/sigma pack constants)
  282|     ema_diff = (float(feats["ema_fast"]) - float(feats["ema_slow"])) / float(feats["ema_slow"])
  283|     momentum_norm = math.tanh(float(feats["momentum_score"]))
  284|     x = (ema_diff + momentum_norm) / 2.0
  285|     g_score = math.exp(-((x - DESIGN_GAUSS_MU) ** 2) / (2 * DESIGN_GAUSS_SIGMA**2))
  286| 
  287|     return {
  288|         "crt": {
  289|             "score": crt_parts["final"],
  290|             "components": {
  291|                 "sweep": crt_parts["sweep"],
  292|                 "breakout": crt_parts["breakout"],
  293|                 "retest": crt_parts["retest"],
  294|                 "time": crt_parts["time"],
  295|             },
  296|             "weights": list(SCORE_COMPONENT_WEIGHTS),
  297|         },
  298|         "gaussian": {
  299|             "score": round(g_score, 4),
  300|             "mu": DESIGN_GAUSS_MU,
  301|             "sigma": DESIGN_GAUSS_SIGMA,
  302|             "x": round(x, 6),
  303|             "kernel": "heuristic_exp",
  304|         },
  305|         "feature_cluster_similarity": {
  306|             "score": round(zone_score, 6),
  307|             "mode": "soft_designed",
  308|             "passed": zone_score >= 0.25,  # informational only for pack
  309|             "inputs": {
  310|                 "zone_distance": DESIGN_ZONE_DISTANCE,
  311|                 "zone_freshness": DESIGN_ZONE_FRESHNESS,
  312|                 "zone_strength": DESIGN_ZONE_STRENGTH,
  313|             },
  314|         },
  315|         "rr": {
  316|             "score": rr_score,
  317|             "semantic": "candle_structure_quality",
  318|             "note": "polarity index, not true RR (F-048 class)",
  319|         },
  320|         "EXPECTED_ENGINES": sorted(["crt", "gaussian", "feature_cluster_similarity", "rr"]),
  321|     }

### scripts.research.erp_synth_4h_trace:_topic_intendeds  (scripts/research/erp_synth_4h_trace.py:412-468)
  412| def _topic_intendeds(
  413|     sl_price: float,
  414|     tp_price: float,
  415|     entry_abs: int,
  416|     tp_rel: int | None,
  417|     engines_intended: dict[str, Any] | None = None,
  418| ) -> dict[str, Any]:
  419|     eng = engines_intended or {}
  420|     return {
  421|         "market_data": {
  422|             "in": "scripted generator constants",
  423|             "out": f"{WARMUP_BARS + EVENT_BARS} OHLCV rows CSV schema timestamp,open,high,low,close,volume",
  424|         },
  425|         "schema_validation": {
  426|             "in": "CSV frame",
  427|             "out": "PASS validate_ohlcv_frame (no NaN, hi/lo consistent, vol>=0)",
  428|         },
  429|         "features_candle_math": {
  430|             "in": "each bar OHLC",
  431|             "out": "body_ratio in [0,1]; entry bar body_ratio computed from open/close/range",
  432|         },
  433|         "events_opportunity_seed": {
  434|             "in": "event geometry phases",
  435|             "out": f"one designed LONG Signal at entry_index={entry_abs} entry={ENTRY_PRICE}",
  436|             "note": "CRT engine not required to emit this seed — seed is design-injected for factory trace",
  437|         },
  438|         "engines_evidence": {
  439|             "in": "engines_feature_contract at entry (geometry-derived + design seeds)",
  440|             "out": {
  441|                 "crt": eng.get("crt", {}).get("score"),
  442|                 "gaussian": eng.get("gaussian", {}).get("score"),
  443|                 "feature_cluster_similarity": eng.get("feature_cluster_similarity", {}).get("score"),
  444|                 "rr": eng.get("rr", {}).get("score"),
  445|             },
  446|             "note": "scores from real engine formulas; features designed from story, not random",
  447|         },
  448|         "fusion_decision": {
  449|             "in": "N/A",
  450|             "out": "N/A — research lens isolation; no fusion claim",
  451|         },
  452|         "plan_risk": {
  453|             "in": "Signal SL/TP ATR mults",
  454|             "out": f"absolute SL={sl_price} TP={tp_price} from design ATR",
  455|         },
  456|         "execution": {
  457|             "in": "N/A dry path",
  458|             "out": "no broker call in this pack",
  459|         },
  460|         "outcome_forward_walk": {
  461|             "in": "Signal + bars after entry_index",
  462|             "out": f"TP_HIT at offset={tp_rel}, rr_achieved≈2.0, exit_model=intrabar_fixed",
  463|         },
  464|         "test_harness": {
  465|             "in": "this script as producer",
  466|             "out": "intended_spec.json + produced_compare.json for H1/H2/H3 comparison",
  467|         },
  468|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.erp_synth_4h_trace:produce_compare  scripts/research/erp_synth_4h_trace.py:481  `def produce_compare(bars: list[Bar], intended: dict[str, Any]) -> dict[str, Any]:`
- scripts.research.erp_synth_4h_trace:write_narrative  scripts/research/erp_synth_4h_trace.py:745  `def write_narrative(intended: dict[str, Any], produced: dict[str, Any]) -> str:`
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- engines.scoring_engine:compute_scores  src/engines/scoring_engine.py:19  `def compute_scores(`  - Canonical CRT scoring function.
- engines.feature_cluster_similarity:_compute_soft_zone_score  src/engines/feature_cluster_similarity.py:95  `def _compute_soft_zone_score(`  - Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
TRIVIAL (omitted, <= 4 lines): _ohlc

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


============================== PACKET D-0440 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0440 (tier D) - root scripts.research.execution_planner_replay:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_file -> _norm_ts -> _candles_fingerprint -> _run_backtest -> _load_replay -> _simulate_cell -> compute_attribution
- Called from: research.adapters.structural_event_source:harvest, scripts.research.execution_planner_replay:_simulate_cell_pair, scripts.research.execution_planner_replay:_walk_cell_block, scripts.research.execution_planner_replay:compute_by_reject_reason, scripts.research.phase_s_selection_effect:_harvest

CODE (only these functions are under review; STUBS are context only)
### scripts.research.execution_planner_replay:main  (scripts/research/execution_planner_replay.py:412-702)
  412| def main(argv=None) -> int:
  413|     ap = argparse.ArgumentParser(description=__doc__)
  414|     ap.add_argument("--instrument", default="BNBUSDT")
  415|     ap.add_argument("--csv", default=None, help="default data/<INSTR>_M15.csv")
  416|     ap.add_argument("--output-dir", default="results/execution_planner_replay")
  417|     ap.add_argument("--htf-clock-basis", default=None, choices=["count", "calendar"],
  418|                      help="Research-only override of BacktestConfig.htf_clock_basis "
  419|                           "(backtest_v2.py:207). Default: leave as read from the active config.")
  420|     args = ap.parse_args(argv)
  421| 
  422|     instrument = args.instrument
  423|     csv = args.csv or f"data/{instrument}_M15.csv"
  424|     out = Path(args.output_dir)
  425|     out.mkdir(parents=True, exist_ok=True)
  426| 
  427|     # ── Gate corpus admission before any content is read ─────────────────────
  428|     # Precedent: scripts/research/build_bar_matrix.py:375-396.
  429|     # write_report=False is mandatory: concurrent or read-only runs must not collide on the
  430|     # report file slot (corpus_gate.py:259-266).
  431|     try:
  432|         admission = admit_corpus(csv, instrument, write_report=False)
  433|     except (DatasetAdmissionError, DatasetIntegrityError, FileNotFoundError) as exc:
  434|         print(f"CORPUS ADMISSION REFUSED ({csv}, {instrument}): {exc}", file=sys.stderr)
  435|         return 3
  436| 
  437|     if not admission.approved:
  438|         print(
  439|             f"CORPUS ADMISSION REFUSED ({csv}, {instrument}): decision={admission.decision} "
  440|             f"reason={admission.reason}",
  441|             file=sys.stderr,
  442|         )
  443|         return 3
  444| 
  445|     csv_admitted = admission.filepath
  446|     declared_hash = (admission.file_hash or "").split(":")[-1]
  447|     recomputed_hash = _sha256_file(csv_admitted)
  448|     if declared_hash and declared_hash.lower() != recomputed_hash.lower():
  449|         raise SystemExit(
  450|             f"CORPUS INTEGRITY FAILURE: admitted file sha256 mismatch "
  451|             f"(declared={declared_hash}, recomputed={recomputed_hash})"
  452|         )
  453| 
  454|     # Candle-parity proof: fingerprint of requested-path load vs admitted-path load.
  455|     # On an in-place admission (rewritten=False) both point to the same file; the fingerprint
  456|     # proves the data the replay walks is bit-for-bit what the gate approved.
  457|     candles = SLTPComparator.load_candles_from_csv(csv_admitted)
  458|     candle_idx = {_norm_ts(c["timestamp"]): i for i, c in enumerate(candles)}
  459|     admitted_fingerprint = _candles_fingerprint(candles)
  460|     requested_fingerprint = _candles_fingerprint(SLTPComparator.load_candles_from_csv(csv))
  461| 
  462|     try:
  463|         max_candles = int(get_prod_section("sl_tp_comparison").get("max_candles_per_trade", 100))
  464|     except (RuntimeError, KeyError):
  465|         max_candles = 100
  466| 
  467|     # 1) one deterministic backtest -> RETEST_REPLAY telemetry + real trades
  468|     tel_path, trd_path, metrics = _run_backtest(instrument, csv_admitted, out / "_run", args.htf_clock_basis)
  469|     replay = _load_replay(tel_path)
  470|     if not replay:
  471|         raise SystemExit("no RETEST_REPLAY records found — is the additive telemetry wired?")
  472| 
  473|     selected = [r for r in replay if r["accepted"]]
  474|     rejected = [r for r in replay if not r["accepted"]]
  475| 
  476|     cells = {
  477|         "A_selected_vanilla":   _aggregate_variant_results(_simulate_cell(selected, _vanilla_levels,   candle_idx, candles, max_candles)),
  478|         "B_selected_structure": _aggregate_variant_results(_simulate_cell(selected, _structure_levels, candle_idx, candles, max_candles)),
  479|         "C_rejected_vanilla":   _aggregate_variant_results(_simulate_cell(rejected, _vanilla_levels,   candle_idx, candles, max_candles)),
  480|         "D_rejected_structure": _aggregate_variant_results(_simulate_cell(rejected, _structure_levels, candle_idx, candles, max_candles)),
  481|     }
  482|     exp = {k: v["expectancy_rr"] for k, v in cells.items()}
  483|     attribution = compute_attribution(exp)
  484|     by_reject_reason = compute_by_reject_reason(replay, candle_idx, candles, max_candles)
  485| 
  486|     # ── Trust gate = STRUCTURAL fidelity (not net-number match) ──────────────
  487|     # All four cells share the simplified simulate_exit model (TP2>SL>TP1, no 0.5R trail,
  488|     # no partial-TP, no costs), so the attribution deltas are apples-to-apples. The real
  489|     # net +0.545R is a SEPARATE figure: it differs from cell B only by the trail/partial/cost
  490|     # exit model, which is identical across cells and therefore cancels in every delta.
  491|     # The harness is trustworthy iff (a) the selected set == the real executed trades, and
  492|     # (b) the offline structure SL reconstruction reproduces the engine's recorded SL.
  493|     real_rr = None
  494|     sl_fidelity_mismatch = None
  495|     if trd_path is not None:
  496|         import csv as _csv
  497|         rows = list(_csv.DictReader(open(trd_path, encoding="utf-8")))
  498|         vals = []
  499|         for row in rows:
  500|             try:
  501|                 vals.append(float(row.get("pnl_rr_net")))
  502|             except (TypeError, ValueError):
  503|                 pass
  504|         real_rr = round(sum(vals) / len(vals), 4) if vals else None
  505|         by_ts = {_norm_ts(t.get("opened_at", "")): t for t in rows}
  506|         sl_fidelity_mismatch = 0
  507|         for r in selected:
  508|             t = by_ts.get(_norm_ts(r["timestamp"]))
  509|             if not t:
  510|                 continue
  511|             sl, _, _ = _structure_levels(r)
  512|             try:
  513|                 if abs(sl - float(t["sl"])) > 1e-4:
  514|                     sl_fidelity_mismatch += 1
  515|             except (TypeError, ValueError, KeyError):
  516|                 pass
  517| 
  518|     cell_b = exp["B_selected_structure"]
  519|     counts_ok = len(selected) == metrics.approved_trades and len(rejected) > 0
  520|     fidelity_ok = (sl_fidelity_mismatch == 0)
  521|     anchor_ok = counts_ok and fidelity_ok
  522| 
  523|     # dominant effect verdict
  524|     sltp = (attribution["sltp_effect_on_selected"] + attribution["sltp_effect_on_rejected"]) / 2.0
  525|     sel = (attribution["selection_effect_vanilla"] + attribution["selection_effect_structure"]) / 2.0
  526|     dominant = "selection" if abs(sel) > abs(sltp) else "sl_tp_structure"
  527| 
  528|     payload = {
  529|         "prod_version": PROD_VERSION,
  530|         "instrument": instrument,
  531|         "htf_clock_basis_override": args.htf_clock_basis,
  532|         "seed": SEED,
  533|         "max_candles": max_candles,
  534|         "vanilla_def": {"sl_atr": VANILLA_SL_ATR, "tp_atr": VANILLA_TP_ATR},
  535|         "counts": {
  536|             "retest_total": len(replay),
  537|             "selected": len(selected),
  538|             "rejected": len(rejected),
  539|             "reject_reasons": _reason_counts(rejected),
  540|             "backtest_trades": metrics.approved_trades,
  541|         },
  542|         "cells": cells,
  543|         "expectancy": {k: round(v, 4) for k, v in exp.items()},
  544|         "attribution": attribution,
  545|         "by_reject_reason": by_reject_reason,
  546|         "anchors": {
  547|             "cell_B_structure_selected_gross": cell_b,
  548|             "real_executed_mean_rr_net": real_rr,
  549|             "gross_vs_net_gap": (round(real_rr - cell_b, 4) if real_rr is not None else None),
  550|             "_note": "cells are gross/simplified-exit (no trail/partial/cost); the gross-vs-net gap "
  551|                      "is the trail+partial-TP+cost contribution, constant across cells.",
  552|             "selected_eq_backtest_trades": counts_ok,
  553|             "structure_sl_fidelity_mismatch": sl_fidelity_mismatch,
  554|             "harness_trustworthy": anchor_ok,
  555|         },
  556|         "verdict": {
  557|             "dominant_effect": dominant,
  558|             "avg_sltp_effect": round(sltp, 4),
  559|             "avg_selection_effect": round(sel, 4),
  560|         },
  561|     }
  562|     (out / "replay_bnbusdt.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
  563| 
  564|     # ── Arm 2 (multi_tp_walk) companion run ──────────────────────────────────
  565|     # Aggregates both arms side-by-side using the same records, slices and levels.
  566|     w_block_A, w_meta_A = _walk_cell_block(selected, _vanilla_levels,   candle_idx, candles, max_candles)
  567|     w_block_B, w_meta_B = _walk_cell_block(selected, _structure_levels, candle_idx, candles, max_candles)
  568|     w_block_C, w_meta_C = _walk_cell_block(rejected, _vanilla_levels,   candle_idx, candles, max_candles)
  569|     w_block_D, w_meta_D = _walk_cell_block(rejected, _structure_levels, candle_idx, candles, max_candles)
  570|     walk_cells = {
  571|         "A_selected_vanilla":   w_block_A,
  572|         "B_selected_structure": w_block_B,
  573|         "C_rejected_vanilla":   w_block_C,
  574|         "D_rejected_structure": w_block_D,
  575|     }
  576|     exp_walk = {k: v["agg_multi_tp_walk"]["expectancy_rr"] for k, v in walk_cells.items()}
  577|     walk_attribution = compute_attribution(exp_walk)
  578|     walk_cell_b = exp_walk["B_selected_structure"]
  579|     walk_sltp = (walk_attribution["sltp_effect_on_selected"] + walk_attribution["sltp_effect_on_rejected"]) / 2.0
  580|     walk_sel = (walk_attribution["selection_effect_vanilla"] + walk_attribution["selection_effect_structure"]) / 2.0
  581|     walk_dominant = "selection" if abs(walk_sel) > abs(walk_sltp) else "sl_tp_structure"
  582|     by_reject_reason_walk = compute_by_reject_reason_walk(replay, candle_idx, candles, max_candles)
  583| 
  584|     compare_payload = {
  585|         "prod_version": PROD_VERSION,
  586|         "instrument": instrument,
  587|         "htf_clock_basis_override": args.htf_clock_basis,
  588|         "seed": SEED,
  589|         "max_candles": max_candles,
  590|         "corpus_admission": {
  591|             "requested_csv": csv,
  592|             "admitted_csv": csv_admitted,
  593|             "dataset_id": admission.dataset_id,
  594|             "decision": admission.decision,
  595|             "bound": admission.bound,
  596|             "rewritten": admission.rewritten,
  597|             "declared_file_hash": admission.file_hash,
  598|             "recomputed_file_hash": f"sha256:{recomputed_hash}",
  599|             "fingerprint_requested_path": requested_fingerprint,
  600|             "fingerprint_admitted_path": admitted_fingerprint,
  601|             "fingerprints_identical": (requested_fingerprint == admitted_fingerprint),
  602|         },
  603|         "walk_arm_spec": {
  604|             "kernel": "research.oracle.multi_tp_walk",
  605|             "tie_break": WALK_TIE_BREAK,
  606|             "partial_fraction": WALK_PARTIAL_FRACTION,
  607|             "trail_fraction": WALK_TRAIL_FRACTION,
  608|             "runner_stop_pricing": WALK_RUNNER_STOP_PRICING,
  609|             "timeout_pricing": WALK_TIMEOUT_PRICING,
  610|             "exit_reason_map": _WALK_REASON_MAP,
  611|             "_mapping_note": "two-target object has no TP1-only terminal state; tp1_rate is structurally "
  612|                              "0.0, and OUT_TP1_BE_STOP is counted under SL in the standard aggregate. "
  613|                              "See walk_outcome_hist for un-collapsed counts.",
  614|         },
  615|         "counts": payload["counts"],
  616|         "cells": walk_cells,
  617|         "expectancy_simulate_exit": payload["expectancy"],
  618|         "expectancy_multi_tp_walk": {k: round(v, 4) for k, v in exp_walk.items()},
  619|         "attribution_simulate_exit": attribution,
  620|         "attribution_multi_tp_walk": walk_attribution,
  621|         "verdict_simulate_exit": payload["verdict"],
  622|         "verdict_multi_tp_walk": {
  623|             "dominant_effect": walk_dominant,
  624|             "avg_sltp_effect": round(walk_sltp, 4),
  625|             "avg_selection_effect": round(walk_sel, 4),
  626|         },
  627|         "trust_gate": {
  628|             "real_executed_mean_rr_net": real_rr,
  629|             "cell_B_simulate_exit": cell_b,
  630|             "gap_simulate_exit": (round(real_rr - cell_b, 4) if real_rr is not None else None),
  631|             "cell_B_multi_tp_walk": walk_cell_b,
  632|             "gap_multi_tp_walk": (round(real_rr - walk_cell_b, 4) if real_rr is not None else None),
  633|             "selected_eq_backtest_trades": counts_ok,
  634|             "structure_sl_fidelity_mismatch": sl_fidelity_mismatch,
  635|             "harness_trustworthy": anchor_ok,
  636|         },
  637|         "by_reject_reason_simulate_exit": by_reject_reason,
  638|         "by_reject_reason_multi_tp_walk": by_reject_reason_walk,
  639|     }
  640|     compare_path = out / f"replay_walk_compare_{instrument}.json"
  641|     compare_path.write_text(json.dumps(compare_payload, indent=2), encoding="utf-8")
  642| 
  643|     # human-readable summary
  644|     print(f"=== Execution-Planner Replay — {instrument} ({PROD_VERSION}) ===")
  645|     print(f"  corpus admission: {admission.dataset_id} decision={admission.decision} "
  646|           f"rewritten={admission.rewritten} bound={admission.bound}")
  647|     print(f"  fingerprints match: {requested_fingerprint == admitted_fingerprint} "
  648|           f"({admitted_fingerprint['count']} candles, sha={admitted_fingerprint['ohlcv_sha256'][:16]}...)")
  649|     print(f"  RETEST {len(replay)} = selected {len(selected)} + rejected {len(rejected)}  "
  650|           f"(backtest trades={metrics.approved_trades})")
  651|     print(f"  reject reasons: {payload['counts']['reject_reasons']}")
  652|     print()
  653|     print("  === ARM 1: simulate_exit (simplified: TP2>SL>TP1, no trail, no partial) ===")
  654|     print("  2x2 expectancy (R):")
  655|     print(f"                       vanilla      structure")
  656|     print(f"    Selected      A {exp['A_selected_vanilla']:+.3f}   B {exp['B_selected_structure']:+.3f}")
  657|     print(f"    Rejected      C {exp['C_rejected_vanilla']:+.3f}   D {exp['D_rejected_structure']:+.3f}")
  658|     print(f"  attribution: {attribution}")
  659|     print(f"  VERDICT: dominant effect = {dominant.upper()}  (selection {sel:+.3f} vs SL/TP {sltp:+.3f})")
  660|     print()
  661|     print("  === ARM 2: multi_tp_walk (SEM-017: 0.5 at TP1, 0.5 trail to half-way) ===")
  662|     print("  2x2 expectancy (R):")
  663|     print(f"                       vanilla      structure")
  664|     print(f"    Selected      A {exp_walk['A_selected_vanilla']:+.3f}   B {exp_walk['B_selected_structure']:+.3f}")
  665|     print(f"    Rejected      C {exp_walk['C_rejected_vanilla']:+.3f}   D {exp_walk['D_rejected_structure']:+.3f}")
  666|     print(f"  attribution: {walk_attribution}")
  667|     print(f"  VERDICT: dominant effect = {walk_dominant.upper()}  "
  668|           f"(selection {walk_sel:+.3f} vs SL/TP {walk_sltp:+.3f})")
  669|     print()
  670|     print("  === SIDE-BY-SIDE EXIT COMPARISON ===")
  671|     print(f"    {'cell':<24}{'n_old':>6}{'mean_old':>10}{'n_walk':>8}{'mean_walk':>11}"
  672|           f"{'n_pair':>8}{'paired_delta':>14}")
  673|     for k in ["A_selected_vanilla", "B_selected_structure", "C_rejected_vanilla", "D_rejected_structure"]:
  674|         b = walk_cells[k]
  675|         d_str = f"{b['delta_paired']:+.4f}" if b["delta_paired"] is not None else "n/a"
  676|         print(f"    {k:<24}{b['n_simulate_exit']:>6}{b['mean_rr_simulate_exit']:>10.4f}"
  677|               f"{b['n_multi_tp_walk']:>8}{b['mean_rr_multi_tp_walk']:>11.4f}"
  678|               f"{b['n_paired']:>8}{d_str:>14}")
  679|     print()
  680|     print("  === TRUST GATES & CONTEXT ===")
  681|     print(f"  selected==backtest_trades ({metrics.approved_trades})? {counts_ok}  "
  682|           f"structure-SL fidelity mismatches={sl_fidelity_mismatch} -> {'OK' if anchor_ok else 'FAIL'}")
  683|     print(f"  real executed mean net R: {real_rr}")
  684|     print(f"  cell B simulate_exit gross: {cell_b:+.4f}  |  gap (net - gross) = "
  685|           f"{(round(real_rr - cell_b, 4) if real_rr is not None else 'n/a')}")
  686|     print(f"  cell B multi_tp_walk gross: {walk_cell_b:+.4f}  |  gap (net - gross) = "
  687|           f"{(round(real_rr - walk_cell_b, 4) if real_rr is not None else 'n/a')}")
  688|     print()
  689|     print("  by_reject_reason (ARM 1 simulate_exit):")
  690|     print(f"    {'reason':<18}{'n':>5}{'win_rate':>10}{'expectancy_rr':>16}{'avg_realized_rr':>18}")
  691|     for reason, agg in sorted(by_reject_reason.items(), key=lambda kv: -kv[1]["total_trades"]):
  692|         print(f"    {reason:<18}{agg['total_trades']:>5}{agg['win_rate']:>10.3f}"
  693|               f"{agg['expectancy_rr']:>16.4f}{agg['avg_realized_rr']:>18.4f}")
  694|     print()
  695|     print("  by_reject_reason (ARM 2 multi_tp_walk):")
  696|     print(f"    {'reason':<18}{'n':>5}{'win_rate':>10}{'expectancy_rr':>16}{'avg_realized_rr':>18}")
  697|     for reason, agg in sorted(by_reject_reason_walk.items(), key=lambda kv: -kv[1]["total_trades"]):
  698|         print(f"    {reason:<18}{agg['total_trades']:>5}{agg['win_rate']:>10.3f}"
  699|               f"{agg['expectancy_rr']:>16.4f}{agg['avg_realized_rr']:>18.4f}")
  700|     print(f"  wrote {out / 'replay_bnbusdt.json'}")
  701|     print(f"  wrote {compare_path}")
  702|     return 0 if anchor_ok else 2

### scripts.research.execution_planner_replay:_sha256_file  (scripts/research/execution_planner_replay.py:249-254)
  249| def _sha256_file(path) -> str:
  250|     h = hashlib.sha256()
  251|     with open(path, "rb") as f:
  252|         for chunk in iter(lambda: f.read(1 << 20), b""):
  253|             h.update(chunk)
  254|     return h.hexdigest()

### scripts.research.execution_planner_replay:_candles_fingerprint  (scripts/research/execution_planner_replay.py:257-267)
  257| def _candles_fingerprint(candles: list[dict]) -> dict:
  258|     """Count, endpoints and a sha of the OHLCV lines — the candle-list equality proof."""
  259|     h = hashlib.sha256()
  260|     for c in candles:
  261|         h.update(f"{c['open']},{c['high']},{c['low']},{c['close']}\n".encode("utf-8"))
  262|     return {
  263|         "count": len(candles),
  264|         "first_ts": candles[0]["timestamp"] if candles else None,
  265|         "last_ts": candles[-1]["timestamp"] if candles else None,
  266|         "ohlcv_sha256": h.hexdigest(),
  267|     }

### scripts.research.execution_planner_replay:_run_backtest  (scripts/research/execution_planner_replay.py:99-134)
   99| def _run_backtest(
  100|     instrument: str, csv: str, out_dir: Path, htf_clock_basis: str | None = None,
  101| ) -> tuple[Path, Path, object]:
  102|     """Run one deterministic backtest on the ACTIVE prod config; return (telemetry, trades_csv, metrics).
  103| 
  104|     Faithful construction (mirrors phase6e_shadow_ab): load the registry crt_engine values + apply the
  105|     market router via ConfigBuilder.from_existing. BacktestConfig.from_prod_config(instrument) ALONE
  106|     rebuilds a CRTConfig from flat params/defaults (the session-sweep.md construction caveat) and would
  107|     silently drop the v4 all-sessions override.
  108| 
  109|     `htf_clock_basis`: optional research-only override of BacktestConfig.htf_clock_basis
  110|     ("count" | "calendar", backtest_v2.py:207/246). None (default) leaves the field exactly as
  111|     from_prod_config() read it from the active config's `backtest` section — byte-identical to
  112|     every other caller of this function. BacktestConfig is a plain (non-frozen) @dataclass, so
  113|     this is a post-construction field override here in the research script, not a config-file
  114|     or engine change — parent_crt.enabled=true on v2_htfcrt_2026_08 means ParentCRTFeed is
  115|     already constructed unconditionally inside BacktestRunner.run() (backtest_v2.py:2334), so
  116|     the calendar arm's own requirement (parent_feed is not None) is already satisfied.
  117|     """
  118|     base = load_prod_config_from_registry(PROD_VERSION, instrument)
  119|     crt = ConfigBuilder.from_existing(instrument, base)
  120|     cfg = BacktestConfig.from_prod_config(instrument=instrument, crt_config=crt, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  121|     if htf_clock_basis is not None:
  122|         if htf_clock_basis not in ("count", "calendar"):
  123|             raise ValueError(f"htf_clock_basis override must be 'count' or 'calendar', got {htf_clock_basis!r}")
  124|         cfg.htf_clock_basis = htf_clock_basis
  125|     loader = CandleLoader(csv, instrument)
  126|     runner = BacktestRunner(cfg, csv_path=csv)
  127|     m = runner.run(loader.stream(), loader.count(), str(out_dir))
  128|     tel = sorted(glob.glob(str(out_dir / "**" / f"*{instrument}*crt_telemetry*.jsonl"), recursive=True),
  129|                  key=os.path.getmtime, reverse=True)
  130|     trd = sorted(glob.glob(str(out_dir / "**" / f"{instrument}*trades.csv"), recursive=True),
  131|                  key=os.path.getmtime, reverse=True)
  132|     if not tel:
  133|         raise SystemExit(f"no crt_telemetry.jsonl produced under {out_dir}")
  134|     return Path(tel[0]), (Path(trd[0]) if trd else None), m

### scripts.research.execution_planner_replay:_load_replay  (scripts/research/execution_planner_replay.py:137-149)
  137| def _load_replay(telemetry_path: Path) -> list[dict]:
  138|     out = []
  139|     for line in open(telemetry_path, encoding="utf-8"):
  140|         line = line.strip()
  141|         if not line:
  142|             continue
  143|         try:
  144|             d = json.loads(line)
  145|         except json.JSONDecodeError:
  146|             continue
  147|         if d.get("kind") == "RETEST_REPLAY":
  148|             out.append(d)
  149|     return out

### scripts.research.execution_planner_replay:_simulate_cell  (scripts/research/execution_planner_replay.py:172-188)
  172| def _simulate_cell(records: list[dict], levels_fn, candle_idx: dict, candles: list[dict],
  173|                    max_candles: int) -> list[dict]:
  174|     """Forward-simulate one population under one SL/TP method; return per-record result dicts."""
  175|     results = []
  176|     for r in records:
  177|         i = candle_idx.get(_norm_ts(r["timestamp"]))
  178|         if i is None:
  179|             continue
  180|         forward = candles[i + 1 : i + 1 + max_candles]
  181|         if not forward:
  182|             continue
  183|         sl, tp1, tp2 = levels_fn(r)
  184|         ex = simulate_exit(r["entry"], r["direction"], sl, tp1, tp2, forward, max_candles)
  185|         ex["sl_dist_atr"] = round(abs(r["entry"] - sl) / r["atr"], 4) if r["atr"] > 0 else 0.0
  186|         ex["entry"] = r["entry"]
  187|         results.append(ex)
  188|     return results

### scripts.research.execution_planner_replay:compute_attribution  (scripts/research/execution_planner_replay.py:191-207)
  191| def compute_attribution(exp: dict) -> dict:
  192|     """Pure 2x2 decomposition from the four cell expectancies (keys A_/B_/C_/D_*).
  193| 
  194|     Identity (both paths reconstruct the observed C->B jump):
  195|         B - C == selection_effect_vanilla   + sltp_effect_on_selected
  196|         B - C == selection_effect_structure + sltp_effect_on_rejected
  197|     """
  198|     a, b = exp["A_selected_vanilla"], exp["B_selected_structure"]
  199|     c, d = exp["C_rejected_vanilla"], exp["D_rejected_structure"]
  200|     return {
  201|         "observed_C_to_B":            round(b - c, 4),
  202|         "sltp_effect_on_selected":    round(b - a, 4),
  203|         "sltp_effect_on_rejected":    round(d - c, 4),
  204|         "selection_effect_vanilla":   round(a - c, 4),
  205|         "selection_effect_structure": round(b - d, 4),
  206|         "interaction":                round((b - a) - (d - c), 4),
  207|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- analytics.sl_tp_comparator:_aggregate_variant_results  src/analytics/sl_tp_comparator.py:213  `def _aggregate_variant_results(results: list[dict]) -> dict[str, Any]:`  - Compute aggregate metrics from a list of simulate_exit() results
- scripts.research.execution_planner_replay:compute_by_reject_reason  scripts/research/execution_planner_replay.py:713  `def compute_by_reject_reason(`  - Additive breakdown: forward-simulate EVERY RETEST candidate — accepted AND every
- scripts.research.execution_planner_replay:_structure_levels  scripts/research/execution_planner_replay.py:152  `def _structure_levels(r: dict) -> tuple[float, float, float]:`  - Faithful build_trade SL/TP: SL anchored to displacement-candle extreme.
- scripts.research.execution_planner_replay:_reason_counts  scripts/research/execution_planner_replay.py:705  `def _reason_counts(records: list[dict]) -> dict:`
- scripts.research.execution_planner_replay:_walk_cell_block  scripts/research/execution_planner_replay.py:365  `def _walk_cell_block(records: list[dict], levels_fn, candle_idx: dict, candles: list[dict],`  - Both arms over one cell -> (report block, walk exp-dict entry).
- scripts.research.execution_planner_replay:compute_by_reject_reason_walk  scripts/research/execution_planner_replay.py:746  `def compute_by_reject_reason_walk(`  - Same buckets as compute_by_reject_reason, but simulated under SEM-017 multi_tp_walk.
- analytics.sl_tp_comparator:SLTPComparator.load_candles_from_csv  src/analytics/sl_tp_comparator.py:492  `def load_candles_from_csv(csv_path: str) -> list[dict]:`  - Load candle data from CSV into list of dicts.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.sha256[2], ?.stream[2]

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


============================== PACKET D-0442 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0442 (tier D) - root scripts.research.exit_geometry_scan:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> stage_ceilings -> _load_inputs -> _crt_cfgs -> stage_sweep -> stage_interaction -> _net_by_pos
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-087: The exit is not the binding constraint — gross expectancy is ≈0 at the every-bar level, net is just −cost, cost is set by stop WIDTH not sto

CODE (only these functions are under review; STUBS are context only)
### scripts.research.exit_geometry_scan:main  (scripts/research/exit_geometry_scan.py:597-614)
  597| def main(argv=None) -> int:
  598|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  599|     ap.add_argument("--stage", required=True, choices=("ceilings", "sweep", "interaction"))
  600|     ap.add_argument("--instrument", default="XAUUSD")
  601|     ap.add_argument("--timeframe", default="M15")
  602|     ap.add_argument("--limit-bars", type=int, default=None, help="first N matrix rows (smoke)")
  603|     ap.add_argument("--n-boot", type=int, default=500, help="block-bootstrap resamples per cell")
  604|     ap.add_argument("--n-perm", type=int, default=3, help="block permutations for the interaction null")
  605|     args = ap.parse_args(argv)
  606| 
  607|     if args.stage == "ceilings":
  608|         return stage_ceilings(args)
  609|     if args.stage == "sweep":
  610|         return stage_sweep(args)
  611|     if args.stage == "interaction":
  612|         return stage_interaction(args)
  613|     print(f"[stage {args.stage}] not yet implemented")
  614|     return 2

### scripts.research.exit_geometry_scan:stage_ceilings  (scripts/research/exit_geometry_scan.py:123-270)
  123| def stage_ceilings(args) -> int:
  124|     """SEM-020: what could any exit achieve, on the real object, under measured cost."""
  125|     t0 = time.time()
  126|     matrix, raw, bm_manifest, cost_model, cost_path = _load_inputs(
  127|         args.instrument, args.timeframe)
  128|     crt_cfg, ep_cfg, slt_cfg = _crt_cfgs()
  129|     if args.limit_bars:
  130|         matrix = matrix.head(args.limit_bars)
  131| 
  132|     high = raw["high"].to_numpy(float)
  133|     low = raw["low"].to_numpy(float)
  134|     close_raw = raw["close"].to_numpy(float)
  135|     n_raw = high.size
  136| 
  137|     pos = matrix["_pos"].to_numpy(int)
  138|     entry_all = np.full(n_raw, np.nan)
  139|     entry_all[pos] = matrix["close"].to_numpy(float)
  140|     atr_all = np.full(n_raw, np.nan)
  141|     atr_all[pos] = matrix["atr_abs"].to_numpy(float)
  142| 
  143|     adverse = AdverseFill(stop_slippage=cost_model.stop_slippage, model_gaps=True)
  144| 
  145|     blocks: dict = {}
  146|     arm_rows = []
  147|     for horizon in HORIZONS:
  148|         # Exit-agnostic excursions: what the path OFFERED, independent of any exit rule.
  149|         exc = horizon_excursions(high, low, np.nan_to_num(entry_all, nan=0.0),
  150|                                  horizon=horizon)
  151|         # Passive same-direction exposure over the same window, in PRICE units. Divided by
  152|         # each arm's own risk distance below so it lands in that arm's R units.
  153|         passive_price = {
  154|             d: passive_exposure_r(close_raw, close_raw, np.ones(n_raw),
  155|                                   horizon=horizon, direction=d)
  156|             for d in ("long", "short")
  157|         }
  158| 
  159|         # Realised gross under the incumbent two-target object at THIS horizon. Re-walked
  160|         # rather than reused, because the on-disk labels exist only at horizon 40 and a
  161|         # ceiling must be compared against the same horizon it was computed for.
  162|         labels, _stats = label_corpus(
  163|             matrix, raw, cost_model=cost_model, adverse_fill=adverse,
  164|             max_forward=horizon,
  165|             sl_atr_buffer=float(crt_cfg["sl_atr_buffer"]),
  166|             tp2_mult=float(crt_cfg["tp2_atr_multiplier"]),
  167|             fixed_sl_atr_mult=float(slt_cfg["legacy_sl_atr_mult"]),
  168|             partial_fraction=float(ep_cfg["partial_tp_fraction"]),
  169|             trail_fraction=0.5, crt_cfg=crt_cfg,
  170|         )
  171|         inc = labels[labels["tie_break"] == TIE_BREAK_PRODUCTION]
  172| 
  173|         for geom in SL_GEOMETRIES:
  174|             for direction in ("long", "short"):
  175|                 sub = inc[(inc["sl_geom"] == geom) & (inc["direction"] == direction)]
  176|                 if sub.empty:
  177|                     continue
  178|                 p = sub["_pos"].to_numpy(int)
  179|                 risk = sub["risk_distance"].to_numpy(float)
  180|                 gross = sub["y_R_gross"].to_numpy(float)
  181| 
  182|                 mfe_r = exc[direction]["mfe"][p] / risk
  183|                 passive = passive_price[direction][p] / risk
  184| 
  185|                 min_cost = min_achievable_cost(
  186|                     cost_model, entry=sub["entry"].to_numpy(float),
  187|                     atr_abs=atr_all[p], widest_sl_atr_mult=WIDEST_SL_ATR_MULT,
  188|                     direction=direction)
  189| 
  190|                 key = f"{geom}|{direction}|h{horizon}"
  191|                 blocks[key] = ceiling_block(
  192|                     mfe_r=mfe_r, realised_gross_r=gross, min_cost=min_cost,
  193|                     passive_r=passive,
  194|                     exit_object="SEM-017 two-target partial exit",
  195|                     cost_basis=f"SEM-015 component measured ({cost_model.instrument})",
  196|                     tie_break=TIE_BREAK_PRODUCTION,
  197|                 )
  198|                 blocks[key]["horizon"] = horizon
  199|                 blocks[key]["sl_geom"] = geom
  200|                 blocks[key]["direction"] = direction
  201|                 blocks[key]["mean_cost_r_incumbent"] = round(
  202|                     float(sub["cost_r"].mean()), 6)
  203|                 blocks[key]["expectancy_net_incumbent"] = round(
  204|                     float(sub["y_R_net"].mean()), 6)
  205|                 arm_rows.append({"cell": key, **{
  206|                     k: blocks[key][k] for k in (
  207|                         "n", "mfe_capture", "expectancy_gross", "expectancy_net_incumbent",
  208|                         "min_achievable_cost", "perfect_information_upper_bound",
  209|                         "structural_upper_bound", "reality_gap", "ceiling_utilization",
  210|                         "capture_ratio_p50", "passive_exposure_r", "regime",
  211|                         "exit_axis_open")}})
  212| 
  213|     verdict = gate_verdict(blocks)
  214|     out_dir = _ROOT / "results" / "research" / "exit_geometry" / f"{args.instrument}_{args.timeframe}"
  215|     out_dir.mkdir(parents=True, exist_ok=True)
  216|     report = {
  217|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  218|         "stage": "ceilings",
  219|         "instrument": args.instrument,
  220|         "timeframe": args.timeframe,
  221|         "declares": ["SEM-019 dynamic stop policy", "SEM-020 exit capture decomposition"],
  222|         "authority": "research_diagnostic_only",
  223|         "economic_claims_allowed": False,
  224|         "horizons": list(HORIZONS),
  225|         "widest_sl_atr_mult": WIDEST_SL_ATR_MULT,
  226|         "cost_manifest": cost_path.replace("\\", "/"),
  227|         "bar_matrix_manifest": bm_manifest,
  228|         "gate": verdict,
  229|         "cells": blocks,
  230|         "caveats": [
  231|             "The perfect-foresight ceiling is NOT headroom. It requires knowing the path in "
  232|             "advance; no causal rule reaches it. The attainable bound is the causal ceiling, "
  233|             "measured in the sweep stage.",
  234|             "reality_gap == mfe_capture - expectancy_gross exactly (the cost term cancels), so "
  235|             "any pessimism in the same-bar tie-break inflates it one-for-one. The tie-break is "
  236|             "recorded on every cell for that reason.",
  237|             "This instrument rose across the corpus. passive_exposure_r is carried on every cell "
  238|             "because a cell must beat passive same-direction exposure, not merely zero.",
  239|             "Ceilings here are computed on the SEM-017 two-target object under SEM-015 measured "
  240|             "cost. They are NOT commensurable with the F-025 lineage, which used a single-TP "
  241|             "object under flat 12bps on different instruments.",
  242|         ],
  243|         "elapsed_seconds": round(time.time() - t0, 1),
  244|     }
  245|     (out_dir / "ceilings_report.json").write_text(
  246|         json.dumps(report, indent=2, default=str), encoding="utf-8")
  247|     pd.DataFrame(arm_rows).to_csv(out_dir / "ceilings_cells.csv", index=False)
  248| 
  249|     print(f"\n  ceilings -> {out_dir / 'ceilings_report.json'}  ({report['elapsed_seconds']}s)")
  250|     print(f"\n  {'cell':28s} {'MFE_r':>8s} {'E_gross':>9s} {'E_net':>8s} "
  251|           f"{'minCost':>8s} {'perfect':>8s} {'struct':>8s} {'gap':>8s} {'cap50':>7s} {'passive':>8s}")
  252|     for k in sorted(blocks, key=lambda k: (blocks[k]["horizon"], blocks[k]["sl_geom"],
  253|                                            blocks[k]["direction"])):
  254|         b = blocks[k]
  255|         def f(x, w=8, p=4):
  256|             return f"{x:>{w}.{p}f}" if isinstance(x, (int, float)) else f"{'--':>{w}s}"
  257|         print(f"  {k:28s} {f(b['mfe_capture'])} {f(b['expectancy_gross'],9)} "
  258|               f"{f(b['expectancy_net_incumbent'])} {f(b['min_achievable_cost'])} "
  259|               f"{f(b['perfect_information_upper_bound'])} {f(b['structural_upper_bound'])} "
  260|               f"{f(b['reality_gap'])} {f(b['capture_ratio_p50'],7,3)} {f(b['passive_exposure_r'])}")
  261|     print(f"\n  GATE: {verdict['verdict']}  "
  262|           f"({verdict['cells_with_room']}/{verdict['cells']} cells with room; "
  263|           f"perfect ceiling range {verdict['perfect_ceiling_min']} .. "
  264|           f"{verdict['perfect_ceiling_max']})")
  265|     print(f"  capture-ratio violations: {verdict['capture_ratio_violations']} "
  266|           f"({'OK' if verdict['capture_ratio_ok'] else 'DEFECT — investigate before reporting'})")
  267|     if verdict["verdict"] == "EXIT_AXIS_CLOSED":
  268|         print("\n  No exit rule of any kind can profit on this population. "
  269|               "Stages B-D are not run.")
  270|     return 0

### scripts.research.exit_geometry_scan:_load_inputs  (scripts/research/exit_geometry_scan.py:91-113)
   91| def _load_inputs(instrument: str, timeframe: str):
   92|     tag = f"{instrument}_{timeframe}"
   93|     matrix_dir = _ROOT / "results" / "research" / "bar_matrix" / tag
   94|     matrix_csv = matrix_dir / "bar_matrix.csv"
   95|     if not matrix_csv.exists():
   96|         raise SystemExit(f"[FATAL] bar matrix not found: {matrix_csv}\n"
   97|                          f"        run scripts/research/build_bar_matrix.py first")
   98|     bm_manifest = json.loads((matrix_dir / "manifest.json").read_text(encoding="utf-8"))
   99|     matrix = pd.read_csv(matrix_csv, parse_dates=["timestamp"])
  100|     raw = pd.read_csv(Path(bm_manifest["corpus_path"]), parse_dates=["timestamp"])
  101|     raw["_pos"] = range(len(raw))
  102| 
  103|     manifests = sorted(glob.glob(str(
  104|         _ROOT / "results" / "research" / "xauusd_mt5_cost_calibration"
  105|         / "*manifest_LATEST.json")))
  106|     if not manifests:
  107|         raise SystemExit("[FATAL] no SEM-015 cost manifest found")
  108|     cost_path = manifests[-1]
  109|     cost_model = ComponentCostModel.from_manifest(
  110|         json.loads(Path(cost_path).read_text(encoding="utf-8")),
  111|         instrument=instrument, source=cost_path,
  112|     )
  113|     return matrix, raw, bm_manifest, cost_model, cost_path

### scripts.research.exit_geometry_scan:stage_sweep  (scripts/research/exit_geometry_scan.py:273-414)
  273| def stage_sweep(args) -> int:
  274|     """SEM-019: does ANY causal stop policy, at any geometry, move the needle?"""
  275|     t0 = time.time()
  276|     matrix, raw, bm_manifest, cost_model, cost_path = _load_inputs(
  277|         args.instrument, args.timeframe)
  278|     crt_cfg, ep_cfg, slt_cfg = _crt_cfgs()
  279|     if args.limit_bars:
  280|         matrix = matrix.head(args.limit_bars)
  281| 
  282|     bars = build_bars(raw)
  283|     ts_by_pos = list(raw["timestamp"])
  284|     close_raw = raw["close"].to_numpy(float)
  285|     n_raw = len(bars)
  286| 
  287|     pos_list = matrix["_pos"].astype(int).tolist()
  288|     close_list = matrix["close"].astype(float).tolist()
  289|     atr_list = matrix["atr_abs"].astype(float).tolist()
  290|     # EPIC-84 A3b: intent (hence TP1) is per side
  291|     _intents = {d: matrix[f"trade_intent_{d}"].tolist() for d in ("long", "short")}
  292|     tp1_cache = {i: _tp1_multiplier(crt_cfg, i) for d in _intents for i in set(_intents[d])}
  293|     tp1_by_side = {d: [tp1_cache[i] for i in _intents[d]] for d in _intents}
  294| 
  295|     adverse = AdverseFill(stop_slippage=cost_model.stop_slippage, model_gaps=True)
  296|     grid = {p.name: p for p in default_policy_grid()}
  297|     arms = [POLICY_PRODUCTION, NoModification.name] + [
  298|         n for n in grid if n != NoModification.name]
  299| 
  300|     sl_atr_buffer = float(crt_cfg["sl_atr_buffer"])
  301|     tp2_mult = float(crt_cfg["tp2_atr_multiplier"])
  302|     partial = float(ep_cfg["partial_tp_fraction"])
  303| 
  304|     rows = []
  305|     out_dir = (_ROOT / "results" / "research" / "exit_geometry"
  306|                / f"{args.instrument}_{args.timeframe}")
  307|     out_dir.mkdir(parents=True, exist_ok=True)
  308|     for horizon in SWEEP_HORIZON_ORDER:
  309|         passive_price = {
  310|             d: passive_exposure_r(close_raw, close_raw, np.ones(n_raw),
  311|                                   horizon=horizon, direction=d)
  312|             for d in ("long", "short")
  313|         }
  314|         for variant in sl_variants():
  315|             for direction in ("long", "short"):
  316|                 common = dict(
  317|                     bars=bars, pos_list=pos_list, close_list=close_list,
  318|                     atr_list=atr_list, tp1_mult_list=tp1_by_side[direction],
  319|                     ts_by_pos=ts_by_pos, direction=direction, sl_variant=variant,
  320|                     horizon=horizon, tp2_mult=tp2_mult, partial_fraction=partial,
  321|                     sl_atr_buffer=sl_atr_buffer, cost_model=cost_model,
  322|                     adverse_fill=adverse, nights_fn=_nights_held,
  323|                 )
  324|                 base_res, base_net, base_pos, base_out = sweep_cell(
  325|                     policy=NoModification(), trail_fraction=None, **common)
  326|                 print(f"      h{horizon} {variant}/{direction} baseline n={base_res.n} "
  327|                       f"({round(time.time()-t0,1)}s)", flush=True)
  328| 
  329|                 for arm in arms:
  330|                     policy, trail = policy_for(arm, grid)
  331|                     if arm == NoModification.name:
  332|                         res, y_net, keep = base_res, base_net, base_pos
  333|                         res = dataclasses.replace(res, changed_vs_fixed=0,
  334|                                                   status="BASELINE")
  335|                     else:
  336|                         res, y_net, keep, _ = sweep_cell(
  337|                             policy=policy, trail_fraction=trail,
  338|                             baseline_outcomes=base_out, **common)
  339|                     if y_net.size == 0:
  340|                         continue
  341|                     blocks = keep // horizon
  342|                     mean, lo, hi = block_bootstrap_mean_ci(
  343|                         y_net, blocks, n_boot=args.n_boot, seed=20260821)
  344|                     pv = float(np.nanmean(passive_price[direction][keep]))
  345|                     rows.append({
  346|                         "horizon": horizon, "sl_variant": variant,
  347|                         "direction": direction, "arm": arm, "status": res.status,
  348|                         "n": res.n, "changed_vs_fixed": res.changed_vs_fixed,
  349|                         "mean_net": round(res.mean_net, 6),
  350|                         "ci_lo": round(lo, 6), "ci_hi": round(hi, 6),
  351|                         "mean_gross": round(res.mean_gross, 6),
  352|                         "mean_cost": round(res.mean_cost, 6),
  353|                         "win_rate": round(res.win_rate, 4),
  354|                         "stop_exit_rate": round(res.stop_exit_rate, 4),
  355|                         "mean_duration": round(res.mean_duration, 2),
  356|                         "passive_price_mean": round(pv, 6),
  357|                         "beats_zero": bool(lo > 0),
  358|                         "outcome_mix": json.dumps(res.outcome_mix, sort_keys=True),
  359|                     })
  360|         # Written after EVERY horizon, not once at the end: a multi-hour sweep that is
  361|         # interrupted should leave usable evidence rather than nothing.
  362|         pd.DataFrame(rows).to_csv(out_dir / "sweep_cells.csv", index=False)
  363|         print(f"  ...horizon {horizon} done ({round(time.time()-t0,1)}s, "
  364|               f"{len(rows)} cells written)", flush=True)
  365| 
  366|     df = pd.DataFrame(rows)
  367|     df.to_csv(out_dir / "sweep_cells.csv", index=False)
  368| 
  369|     inert = df[df["status"] == "STRUCTURALLY_INERT"]
  370|     summary = {
  371|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  372|         "stage": "sweep",
  373|         "instrument": args.instrument,
  374|         "declares": ["SEM-019 dynamic stop policy"],
  375|         "authority": "research_diagnostic_only",
  376|         "economic_claims_allowed": False,
  377|         "cells": int(len(df)),
  378|         "arms": arms,
  379|         "sl_variants": list(sl_variants()),
  380|         "horizons": list(HORIZONS),
  381|         "n_boot": args.n_boot,
  382|         "cells_beating_zero": int(df["beats_zero"].sum()),
  383|         "structurally_inert_cells": int(len(inert)),
  384|         "structurally_inert_examples": inert[
  385|             ["horizon", "sl_variant", "direction", "arm"]].head(20).to_dict("records"),
  386|         "cost_manifest": cost_path.replace(chr(92), "/"),
  387|         "elapsed_seconds": round(time.time() - t0, 1),
  388|         "caveats": [
  389|             "Entries are identical in every cell, so a difference is attributable to the "
  390|             "exit alone. That is also why NO cell here is an edge: the entry population "
  391|             "is every bar, so an unconditionally positive cell is a defect signal.",
  392|             "STRUCTURALLY_INERT cells could never have fired (the trail is wider than the "
  393|             "distance to the target). They are not evidence that stop policies do not help.",
  394|             "Intervals are block bootstraps sized to the horizon; adjacent labels overlap.",
  395|         ],
  396|     }
  397|     (out_dir / "sweep_report.json").write_text(
  398|         json.dumps(summary, indent=2, default=str), encoding="utf-8")
  399| 
  400|     print(f"\n  sweep -> {out_dir / 'sweep_cells.csv'}  ({summary['elapsed_seconds']}s)")
  401|     print(f"  {summary['cells']} cells | beating zero: "
  402|           f"{summary['cells_beating_zero']} | structurally inert: "
  403|           f"{summary['structurally_inert_cells']}")
  404|     ref = df[(df["horizon"] == 40) & (df["sl_variant"].isin(("disp_bar", "fixed_1")))]
  405|     print("\n  ARM COMPARISON (h40, net R, block-bootstrap 95% CI)")
  406|     for (v, d), g in ref.groupby(["sl_variant", "direction"]):
  407|         print(f"   {v}/{d}:")
  408|         for _, r in g.sort_values("mean_net", ascending=False).iterrows():
  409|             flag = "  INERT" if r["status"] == "STRUCTURALLY_INERT" else ""
  410|             print(f"      {r['arm']:20s} {r['mean_net']:+.4f}R "
  411|                   f"[{r['ci_lo']:+.4f},{r['ci_hi']:+.4f}] "
  412|                   f"chg={r['changed_vs_fixed']:6d} "
  413|                   f"stop%={r['stop_exit_rate']:.3f}{flag}")
  414|     return 0

### scripts.research.exit_geometry_scan:stage_interaction  (scripts/research/exit_geometry_scan.py:431-594)
  431| def stage_interaction(args) -> int:
  432|     """Does exit geometry INTERACT with the entry information, or just shift its level?
  433| 
  434|     The test is paired, which matters: every exit config is measured on the SAME bars, so
  435|     the sampling noise is shared and an unpaired comparison would be badly mis-specified.
  436|     Pairing collapses the question to something simple and already-tested -- for two exits
  437|     A and B, define d = y_A - y_B per bar and ask whether d is PREDICTABLE FROM THE STATE.
  438| 
  439|         d predictable from state  =>  the state says which exit wins  =>  INTERACTION
  440|         d unpredictable           =>  the exit is a level shift       =>  LEVEL
  441| 
  442|     That is exactly the question `l2_state_cells` already answers, so it is reused verbatim
  443|     on the difference series rather than reimplemented.
  444|     """
  445|     t0 = time.time()
  446|     matrix, raw, bm_manifest, cost_model, cost_path = _load_inputs(
  447|         args.instrument, args.timeframe)
  448|     crt_cfg, ep_cfg, slt_cfg = _crt_cfgs()
  449|     if args.limit_bars:
  450|         matrix = matrix.head(args.limit_bars)
  451| 
  452|     bars = build_bars(raw)
  453|     ts_by_pos = list(raw["timestamp"])
  454|     pos_list = matrix["_pos"].astype(int).tolist()
  455|     close_list = matrix["close"].astype(float).tolist()
  456|     atr_list = matrix["atr_abs"].astype(float).tolist()
  457|     # EPIC-84 A3b: intent (hence TP1) is per side
  458|     _intents = {d: matrix[f"trade_intent_{d}"].tolist() for d in ("long", "short")}
  459|     tp1_cache = {i: _tp1_multiplier(crt_cfg, i) for d in _intents for i in set(_intents[d])}
  460|     tp1_by_side = {d: [tp1_cache[i] for i in _intents[d]] for d in _intents}
  461| 
  462|     adverse = AdverseFill(stop_slippage=cost_model.stop_slippage, model_gaps=True)
  463|     grid = {p.name: p for p in default_policy_grid()}
  464|     h = INTERACTION_HORIZON
  465| 
  466|     state_df = matrix.set_index("_pos")
  467|     scols = [c for c in state_columns(matrix) if c in state_df.columns]
  468| 
  469|     results = []
  470|     perm_summary = []
  471|     for geom in INTERACTION_GEOMS:
  472|         for direction in ("long", "short"):
  473|             common = dict(
  474|                 bars=bars, pos_list=pos_list, close_list=close_list,
  475|                 atr_list=atr_list, tp1_mult_list=tp1_by_side[direction], ts_by_pos=ts_by_pos,
  476|                 direction=direction, sl_variant=geom, horizon=h,
  477|                 tp2_mult=float(crt_cfg["tp2_atr_multiplier"]),
  478|                 partial_fraction=float(ep_cfg["partial_tp_fraction"]),
  479|                 sl_atr_buffer=float(crt_cfg["sl_atr_buffer"]),
  480|                 cost_model=cost_model, adverse_fill=adverse, nights_fn=_nights_held,
  481|             )
  482|             base = _net_by_pos(common, NoModification.name, grid)
  483| 
  484|             for arm in INTERACTION_ARMS:
  485|                 arm_net = _net_by_pos(common, arm, grid)
  486|                 common_idx = base.index.intersection(arm_net.index)
  487|                 d = (arm_net.loc[common_idx] - base.loc[common_idx])
  488| 
  489|                 frame = pd.DataFrame({"_pos": common_idx, "d": d.to_numpy()})
  490|                 for c in scols:
  491|                     frame[c] = state_df.loc[common_idx, c].to_numpy()
  492|                 # TRAIN only. The holdout is not read by this stage.
  493|                 frame["y_win"] = (frame["d"] > 0).astype(int)
  494|                 part = partition(frame, oos_fraction=0.2, embargo_bars=96, horizon=h)
  495|                 tr = part.train.reset_index(drop=True)
  496| 
  497|                 cells = l2_state_cells(tr, scols, y_value="d", horizon=h,
  498|                                        min_eff_n=30, n_boot=args.n_boot)
  499|                 ok = cells[cells["status"] == "OK"]
  500|                 real_hits = int(ok["beats_base"].sum())
  501| 
  502|                 # Block-permutation null: shuffle WHOLE blocks of the difference series so
  503|                 # any state-conditional signal is destroyed while the overlap structure is
  504|                 # preserved. A naive row shuffle would understate the null badly.
  505|                 rng = np.random.default_rng(20260821)
  506|                 perm_hits = []
  507|                 for _ in range(args.n_perm):
  508|                     blk = (tr["_pos"].to_numpy() // h)
  509|                     uniq = np.unique(blk)
  510|                     mapping = dict(zip(uniq, rng.permutation(uniq)))
  511|                     order = np.argsort([mapping[b] for b in blk], kind="stable")
  512|                     shuffled = tr.copy()
  513|                     shuffled["d"] = tr["d"].to_numpy()[order]
  514|                     pc = l2_state_cells(shuffled, scols, y_value="d", horizon=h,
  515|                                         min_eff_n=30, n_boot=max(100, args.n_boot // 4))
  516|                     pok = pc[pc["status"] == "OK"]
  517|                     perm_hits.append(int(pok["beats_base"].sum()))
  518| 
  519|                 # Empirical p-value, not a max() comparison. With k permutations the
  520|                 # smallest attainable p is 1/(k+1), so a verdict of INTERACTION is only
  521|                 # reachable when enough permutations were actually run -- which is the
  522|                 # honest way to say that a small permutation budget cannot license a
  523|                 # positive. `real_hits > max(perm)` on 2 draws is close to a coin flip.
  524|                 ge = sum(1 for x in perm_hits if x >= real_hits)
  525|                 pval = (1.0 + ge) / (1.0 + len(perm_hits)) if perm_hits else None
  526|                 if real_hits == 0 or pval is None or pval > 0.05:
  527|                     verdict = "LEVEL" if (pval is None or pval > 0.20) else "INDETERMINATE"
  528|                 else:
  529|                     verdict = "INTERACTION"
  530|                 row = {
  531|                     "geom": geom, "direction": direction, "arm": arm,
  532|                     "n": int(len(tr)), "cells_scored": int(len(ok)),
  533|                     "mean_d": round(float(tr["d"].mean()), 6),
  534|                     "cells_state_predicts_d": real_hits,
  535|                     "permuted": perm_hits,
  536|                     "permuted_mean": round(float(np.mean(perm_hits)), 2) if perm_hits else None,
  537|                     "p_value": None if pval is None else round(pval, 4),
  538|                     "min_attainable_p": round(1.0 / (1.0 + len(perm_hits)), 4) if perm_hits else None,
  539|                     "verdict": verdict,
  540|                 }
  541|                 results.append(row)
  542|                 perm_summary.append(row)
  543|                 print(f"   {geom:10s} {direction:5s} {arm:18s} "
  544|                       f"meanD={row['mean_d']:+.5f} cells={real_hits:3d} "
  545|                       f"permMean={row['permuted_mean']} "
  546|                       f"p={row['p_value']} -> {verdict}")
  547| 
  548|     df = pd.DataFrame(results)
  549|     out_dir = (_ROOT / "results" / "research" / "exit_geometry"
  550|                / f"{args.instrument}_{args.timeframe}")
  551|     out_dir.mkdir(parents=True, exist_ok=True)
  552|     df.to_csv(out_dir / "interaction_cells.csv", index=False)
  553| 
  554|     n_inter = int((df["verdict"] == "INTERACTION").sum())
  555|     n_indet = int((df["verdict"] == "INDETERMINATE").sum())
  556|     report = {
  557|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  558|         "stage": "interaction",
  559|         "instrument": args.instrument,
  560|         "declares": ["SEM-019 dynamic stop policy", "SEM-020 exit capture decomposition"],
  561|         "authority": "research_diagnostic_only",
  562|         "economic_claims_allowed": False,
  563|         "horizon": h,
  564|         "arms": list(INTERACTION_ARMS),
  565|         "geoms": list(INTERACTION_GEOMS),
  566|         "n_perm": args.n_perm,
  567|         "comparisons": int(len(df)),
  568|         "interaction_verdicts": n_inter,
  569|         "indeterminate_verdicts": n_indet,
  570|         "level_verdicts": int(len(df) - n_inter - n_indet),
  571|         "min_attainable_p": round(1.0 / (1.0 + args.n_perm), 4),
  572|         "overall": "INTERACTION" if n_inter > len(df) / 2 else "LEVEL",
  573|         "rows": results,
  574|         "caveats": [
  575|             "The test is PAIRED: every exit is measured on the same bars, so the noise is "
  576|             "shared. An unpaired comparison of two exits' cell expectancies would be "
  577|             "mis-specified and would find differences that are pure common noise.",
  578|             "A LEVEL verdict means the exit does not unlock the entry information: it "
  579|             "shifts every cell together. That is a real answer, not a failed search.",
  580|             "TRAIN partition only. The stride holdout is not read by this stage.",
  581|             "Verdicts use an empirical p-value over block permutations, so the smallest "
  582|             "attainable p is 1/(n_perm+1). A permutation budget too small to reach 0.05 "
  583|             "cannot license an INTERACTION verdict, and that limit is reported rather than "
  584|             "worked around with a max() comparison.",
  585|         ],
  586|         "elapsed_seconds": round(time.time() - t0, 1),
  587|     }
  588|     (out_dir / "interaction_report.json").write_text(
  589|         json.dumps(report, indent=2, default=str), encoding="utf-8")
  590|     print(f"\n  interaction -> {out_dir / 'interaction_report.json'} "
  591|           f"({report['elapsed_seconds']}s)")
  592|     print(f"  {n_inter}/{len(df)} comparisons show INTERACTION -> overall "
  593|           f"{report['overall']}")
  594|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.exit_analysis:horizon_excursions  src/research/oracle/exit_analysis.py:75  `def horizon_excursions(`  - Exit-agnostic MFE/MAE in PRICE units for every bar, both directions.
- research.oracle.exit_analysis:passive_exposure_r  src/research/oracle/exit_analysis.py:118  `def passive_exposure_r(`  - Buy-and-hold the same direction for `horizon` bars, in R. The binding control.
- research.oracle.labeler:label_corpus  src/research/oracle/labeler.py:159  `def label_corpus(`  - Label every (bar, direction, sl_geom, tie_break) unit. Returns (labels, stats).
- research.oracle.exit_analysis:min_achievable_cost  src/research/oracle/exit_analysis.py:142  `def min_achievable_cost(`  - Lowest cost in R any cell in the declared grid could incur.
- research.oracle.exit_analysis:ceiling_block  src/research/oracle/exit_analysis.py:188  `def ceiling_block(`  - The SEM-020 quantities for one (geometry, direction, horizon) cell.
- research.oracle.exit_analysis:gate_verdict  src/research/oracle/exit_analysis.py:244  `def gate_verdict(blocks: dict) -> dict:`  - Stage-A gate: is there room for ANY exit rule to profit on this population?
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- research.oracle.exit_sweep:build_bars  src/research/oracle/exit_sweep.py:68  `def build_bars(raw) -> list:`
- research.oracle.labeler:_tp1_multiplier  src/research/oracle/labeler.py:130  `def _tp1_multiplier(crt_cfg: dict, intent: str) -> float:`  - `crt_engine.tp1_atr_multiplier_<intent>`, falling back to the base key.
- research.oracle.stop_policy:default_policy_grid  src/research/oracle/stop_policy.py:246  `def default_policy_grid() -> list[StopPolicy]:`
- research.oracle.exit_sweep:sl_variants  src/research/oracle/exit_sweep.py:40  `def sl_variants() -> tuple[str, ...]:`
TRIVIAL (omitted, <= 4 lines): _crt_cfgs, _net_by_pos

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.measurement.forward_walk.AdverseFill, research.oracle.stop_policy.NoModification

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


============================== PACKET D-0444 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0444 (tier D) - root scripts.research.feature_region_oos_study:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> study_instrument -> _inv_std_weights -> _assign -> _tier -> _pca_coords
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.feature_region_oos_study:main  (scripts/research/feature_region_oos_study.py:180-203)
  180| def main(argv=None) -> int:
  181|     import argparse
  182|     ap = argparse.ArgumentParser(description=__doc__)
  183|     ap.add_argument("--instrument", required=True)
  184|     ap.add_argument("--opportunities", required=True, help="path to opportunities.jsonl")
  185|     ap.add_argument("--no-normalize", action="store_true", help="equal weights (price-scale-dominated; diagnostic only)")
  186|     args = ap.parse_args(argv)
  187| 
  188|     OUT.mkdir(parents=True, exist_ok=True)
  189|     res = study_instrument(args.instrument, Path(args.opportunities), normalize=not args.no_normalize)
  190|     _pca_coords(Path(args.opportunities), args.instrument, _inv_std_weights([r for r in dz._load_records(Path(args.opportunities)) if isinstance(r.get('features'),dict)]) if not args.no_normalize else [1.0]*_DIM)
  191|     (OUT / f"{args.instrument}_oos.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
  192| 
  193|     print(f"\n=== OOS persistence — {res['instrument']} "
  194|           f"(n={res['n_records']}, train={res['n_train']}, test={res['n_test']}) ===")
  195|     print(f"  zones={res['n_zones']} gated(test_n>={MIN_TEST_TRADES} & train_rr>0)={res['n_zones_gated']}")
  196|     print(f"  {'zone':>4} {'tr_n':>6} {'tr_rr':>7} {'tp%':>6} {'te_n':>5} {'te_rr':>7} {'reten':>7}  tier")
  197|     for r in sorted(res["zones"], key=lambda x: -x["retention"]):
  198|         print(f"  {r['zone_id']:>4} {r['train_n']:>6} {r['train_mean_rr']:>7.3f} "
  199|               f"{r['train_tp_rate']:>6.2f} {r['test_n']:>5} {r['test_mean_rr']:>7.3f} "
  200|               f"{r['retention']:>7.3f}  {r['tier']}")
  201|     print(f"  tier trade-counts: {res['tier_trade_counts']}  | persist_share="
  202|           f"{res['persist_share']}")
  203|     return 0

### scripts.research.feature_region_oos_study:study_instrument  (scripts/research/feature_region_oos_study.py:74-138)
   74| def study_instrument(instrument: str, opps_path: Path, normalize: bool = True) -> dict:
   75|     recs = [r for r in dz._load_records(opps_path) if isinstance(r.get("features"), dict)]
   76|     recs.sort(key=lambda r: str(r.get("timestamp", "")))
   77|     n = len(recs)
   78|     split = int(n * TRAIN_SPLIT)
   79|     train_recs, test_recs = recs[:split], recs[split:]
   80| 
   81|     # Feature weights computed on TRAIN only. normalize=True → 1/std (scale-invariant,
   82|     # geometry-driven clustering); False → equal weights (price-scale-dominated, diagnostic).
   83|     weights = _inv_std_weights(train_recs) if normalize else [1.0] * _DIM
   84| 
   85|     # 3. discover zones on TRAIN only (write temp jsonl; discover() takes file paths)
   86|     with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as tf:
   87|         for r in train_recs:
   88|             tf.write(json.dumps(r) + "\n")
   89|         train_path = Path(tf.name)
   90|     try:
   91|         reg = dz.discover([train_path], n_clusters=N_CLUSTERS, min_samples=MIN_SAMPLES,
   92|                           feature_weights=weights)
   93|     finally:
   94|         train_path.unlink(missing_ok=True)
   95|     zones = reg["zones"]
   96|     centers = [(z["zone_id"], z["center"]) for z in zones]
   97|     train_by_zone = {z["zone_id"]: z for z in zones}
   98| 
   99|     # 4-5. assign TEST records, accumulate per-zone test RR
  100|     test_rr: dict[int, list] = {z["zone_id"]: [] for z in zones}
  101|     for r in test_recs:
  102|         v = dz._vector_from_record(r, weights)
  103|         if v is None or not centers:
  104|             continue
  105|         zid = _assign(v, centers)
  106|         test_rr[zid].append(float(r.get("rr_achieved", 0.0) or 0.0))
  107| 
  108|     rows = []
  109|     for z in zones:
  110|         zid = z["zone_id"]
  111|         tr_rr = z["mean_rr"]
  112|         te = test_rr[zid]
  113|         te_n = len(te)
  114|         te_rr = round(_st.mean(te), 4) if te else 0.0
  115|         retention = round(te_rr / tr_rr, 4) if tr_rr > 0 else 0.0
  116|         tier = _tier(retention) if (tr_rr > 0 and te_n >= MIN_TEST_TRADES) else "insufficient"
  117|         rows.append({
  118|             "zone_id": zid, "train_n": z["n_samples"], "train_mean_rr": tr_rr,
  119|             "train_tp_rate": z["tp_hit_rate"], "test_n": te_n, "test_mean_rr": te_rr,
  120|             "retention": retention, "tier": tier,
  121|         })
  122| 
  123|     # tier summary weighted by test trades (only zones meeting test_n + profitable-train gate)
  124|     gated = [r for r in rows if r["tier"] != "insufficient"]
  125|     tier_trades = {t: 0 for t in ("Strong", "Usable", "Weak", "Collapse")}
  126|     for r in gated:
  127|         tier_trades[r["tier"]] += r["test_n"]
  128|     total_gated_trades = sum(tier_trades.values()) or 1
  129|     persist_share = round((tier_trades["Strong"] + tier_trades["Usable"]) / total_gated_trades, 4)
  130| 
  131|     return {
  132|         "instrument": instrument, "opportunities": str(opps_path),
  133|         "n_records": n, "n_train": len(train_recs), "n_test": len(test_recs),
  134|         "n_zones": len(zones), "n_zones_gated": len(gated),
  135|         "tier_trade_counts": tier_trades, "persist_share": persist_share,
  136|         "normalized": bool(normalize),
  137|         "zones": rows,
  138|     }

### scripts.research.feature_region_oos_study:_inv_std_weights  (scripts/research/feature_region_oos_study.py:42-51)
   42| def _inv_std_weights(train_recs) -> list[float]:
   43|     """Per-feature 1/std weights computed on TRAIN only (no test leakage).
   44| 
   45|     Delegates to discover_zones._inv_std_weights (single source of truth, also
   46|     used by the --normalize CLI flag and consumed by ReplayMemoryEngine via the
   47|     registry's stored feature_weights). weight_i = 1/std_i makes the weighted-
   48|     Euclidean K-Means scale-invariant — otherwise raw OHLCV (~$100s) + volume
   49|     dominate the O(0–1) geometry features and zones become price-era bands.
   50|     """
   51|     return dz._inv_std_weights(train_recs)

### scripts.research.feature_region_oos_study:_assign  (scripts/research/feature_region_oos_study.py:64-71)
   64| def _assign(vec, centers) -> int:
   65|     """Nearest center by weighted-Euclidean — identical metric to discover_zones._kmeans."""
   66|     best, best_d = 0, float("inf")
   67|     for zid, c in centers:
   68|         d = sum((vec[j] - c[j]) ** 2 for j in range(min(len(vec), len(c))))
   69|         if d < best_d:
   70|             best_d, best = d, zid
   71|     return best

### scripts.research.feature_region_oos_study:_tier  (scripts/research/feature_region_oos_study.py:54-61)
   54| def _tier(retention: float) -> str:
   55|     if retention >= 0.80:
   56|         return "Strong"
   57|     if retention >= 0.60:
   58|         return "Usable"
   59|     if retention >= 0.40:
   60|         return "Weak"
   61|     return "Collapse"

### scripts.research.feature_region_oos_study:_pca_coords  (scripts/research/feature_region_oos_study.py:141-177)
  141| def _pca_coords(opps_path: Path, instrument: str, weights, max_pts: int = 4000) -> None:
  142|     """Secondary diagnostic: PCA(2) of features colored by outcome. matplotlib optional."""
  143|     try:
  144|         from sklearn.decomposition import PCA
  145|     except Exception as exc:                       # pragma: no cover
  146|         print(f"  [pca] sklearn unavailable: {exc}")
  147|         return
  148|     recs = [r for r in dz._load_records(opps_path) if isinstance(r.get("features"), dict)]
  149|     step = max(1, len(recs) // max_pts)
  150|     sample = recs[::step]
  151|     X = [dz._vector_from_record(r, weights) for r in sample]
  152|     X = [x for x in X if x is not None]
  153|     outcomes = [r.get("outcome", "?") for r in sample][:len(X)]
  154|     coords = PCA(n_components=2, random_state=1337).fit_transform(X)
  155|     OUT.mkdir(parents=True, exist_ok=True)
  156|     try:
  157|         import matplotlib
  158|         matplotlib.use("Agg")
  159|         import matplotlib.pyplot as plt
  160|         cmap = {"TP_HIT": "tab:green", "SL_HIT": "tab:red", "TIMEOUT": "tab:gray"}
  161|         fig, ax = plt.subplots(figsize=(7, 6))
  162|         for oc in cmap:
  163|             pts = [coords[i] for i, o in enumerate(outcomes) if o == oc]
  164|             if pts:
  165|                 ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=4, alpha=0.4,
  166|                            c=cmap[oc], label=oc)
  167|         ax.legend(); ax.set_title(f"{instrument} feature space (PCA), colored by outcome")
  168|         fig.savefig(OUT / f"{instrument}_pca.png", dpi=110)
  169|         plt.close(fig)
  170|         print(f"  [pca] wrote {OUT / f'{instrument}_pca.png'}")
  171|     except Exception:
  172|         import csv as _csv
  173|         with (OUT / f"{instrument}_pca_coords.csv").open("w", newline="", encoding="utf-8") as fh:
  174|             w = _csv.writer(fh); w.writerow(["pc1", "pc2", "outcome"])
  175|             for i in range(len(X)):
  176|                 w.writerow([round(float(coords[i][0]), 5), round(float(coords[i][1]), 5), outcomes[i]])
  177|         print(f"  [pca] matplotlib unavailable -> wrote coords CSV ({len(X)} pts)")
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.corpus:CorpusDiscoverer.discover  src/retrieval/corpus.py:77  `def discover(self) -> list[Document]:`  - Walk the repository and return all indexable documents.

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


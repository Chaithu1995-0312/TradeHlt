EPIC-86 TIER D batch 76 (wave D2): 6 flows, ~1324 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0434 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0434 (tier D) - root scripts.research.edge_attribution_study:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_md
- Called from: scripts.research.edge_attribution_study:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.edge_attribution_study:write_md  (scripts/research/edge_attribution_study.py:370-465)
  370| def write_md(meta, rows, interactions):
  371|     durable = [r for r in rows if r["robust"]]
  372|     mirage = [r for r in rows if not r["robust"]]
  373|     fam_top = {}
  374|     for r in durable:
  375|         fam_top[r["family"]] = fam_top.get(r["family"], 0) + 1
  376|     # honest headline driven by the multivariate model + marginal contribution, NOT family-count
  377|     auc, r2 = meta["full_model_auc_win"], meta["full_model_r2_rr"]
  378|     max_marg = max((r["marginal_dr2"] for r in rows), default=0.0)
  379|     n_marg = sum(1 for r in rows if r["marginal_dr2"] > 0.001)
  380|     near_chance = (auc < 0.55 and r2 < 0.02)
  381|     if near_chance:
  382|         scenario = ("(3) **No durable static feature-edge at the per-candle level.** The full multivariate "
  383|                     f"model is at chance (AUC={auc}, R²={r2}); drop-column marginal contribution is ~0 for all "
  384|                     f"but {n_marg} feature(s). The edge is NOT a static feature→outcome map — it lives in the "
  385|                     "**selection process** (CRT state machine + session + score selectivity) and **throughput "
  386|                     "policy**, which this unfiltered-opportunity dataset deliberately does not apply. This is a "
  387|                     "valuable, engineering-saving negative result for the cluster-space / probability-surface thesis.")
  388|         dom = "selection-process (not static features)"
  389|     else:
  390|         dom = max(fam_top, key=fam_top.get) if fam_top else "none"
  391|         scenario = {"state": "(1) STATE dominates → future M6 = market-state engine",
  392|                     "geometry": "(2) GEOMETRY dominates → future M6 = structure intelligence"}.get(dom, dom)
  393|     top_feats = ", ".join(f"{r['feature']}({r['edge_score']:.2f})" for r in durable[:3]) or "∅"
  394| 
  395|     L = []
  396|     L.append("# Edge Attribution + Survivability Study\n")
  397|     L.append(f"> Point-in-time, generated {meta['generated']} (seed {meta['seed']}). PURE MEASUREMENT — no "
  398|              f"production/config/spine change. Depth set: `{meta['depth_set']}` (N={meta['depth_n']:,}, ETH). "
  399|              f"Cross-instrument: {', '.join(meta['cross_instruments'])}. "
  400|              f"Full multivariate model: R²(rr)={meta['full_model_r2_rr']}, AUC(win)={meta['full_model_auc_win']}.\n")
  401|     L.append("## Headline\n")
  402|     L.append(f"- **Full multivariate model is at/near chance:** AUC(win)={meta['full_model_auc_win']}, "
  403|              f"R²(rr)={meta['full_model_r2_rr']}. Individual features → outcome carry almost no signal at the "
  404|              f"per-candle level; **drop-column marginal ΔR² is ~0 for every feature except the top one(s)**.")
  405|     L.append(f"- **Where any edge lives (empirical):** **{dom}**. Top durable features by Edge Score: {top_feats}.")
  406|     L.append(f"- **Roadmap implication:** {scenario}")
  407|     L.append(f"- **Durable tier:** {len(durable)} / {len(rows)} cleared the meaningful-effect coverage gate "
  408|              f"(a decile expectancy departing ≥{EDGE_DECILE_THRESH}R from baseline, with edge-support N ≥ "
  409|              f"{meta['floors']['edge_support_n']}, and activation ≥ {meta['floors']['activation']}). The other "
  410|              f"{len(mirage)} never move binned expectancy ≥{EDGE_DECILE_THRESH}R (tiny-effect) or fire too rarely "
  411|              f"(tiny-coverage) — reported, never elevated.\n")
  412|     L.append("### Interpretation (read before acting)\n")
  413|     L.append("- **This is measured on per-candle scanner *opportunities* (every candle → a long/short setup), "
  414|              "NOT executed trades.** The production system filters these via the CRT state machine + session "
  415|              "gate + score threshold down to ~15–35 trades (BNB v4 backtest PF≈2.5). So near-chance feature→"
  416|              "outcome here is *expected* and does **not** mean the live system has no edge — it means the edge "
  417|              "is created by **selectivity** (which candles are allowed to trade), not by a static map from "
  418|              "features to outcome.")
  419|     L.append("- **Consequence for the roadmap:** a static feature-cluster predictor (Probability Surface / "
  420|              "cluster-space / a TradeNet that scores raw setups) is unlikely to add edge on this evidence — the "
  421|              "demonstrated lever remains **throughput/selection policy** (the session change that moved BNB "
  422|              "+4.91%→+20.59%). Invest there before more feature-cluster intelligence.")
  423|     L.append("- The only features with any unique, broadly-supported, stable effect are **candles_since_sweep** "
  424|              "(retest timing) and **volatility_ratio** — and even these are modest (marginal ΔR² ≤ 0.0024). "
  425|              "Interactions (Phase 2) are at best 'regime-conditional' with best-cell PF≈1.25 — positive but not "
  426|              "a strong, standalone edge.\n")
  427|     L.append("## Phase 1 — Edge Attribution Table (durable tier, sorted by Edge Score)\n")
  428|     hdr = ("| Feature | Family | Importance | Marginal(ΔR²) | PF-spread | Exp-spread | Temporal | X-Inst | "
  429|            "Coverage(act%/edgeN) | Edge Score |")
  430|     L.append(hdr); L.append("|" + "---|" * 11)
  431|     for r in durable:
  432|         L.append(f"| {r['feature']} | {r['family']} | {r['importance']:.3f} | {r['marginal_dr2']:.4f} | "
  433|                  f"{r['pf_spread']:.2f} | {r['exp_spread']:.3f} | {r['temporal_stability']:.2f} | "
  434|                  f"{r['xinst_stability']:.2f} | {r['activation_rate']*100:.0f}% / {r['edge_support_n']:,} | "
  435|                  f"**{r['edge_score']:.4f}** |")
  436|     L.append("\n### MIRAGE / low-coverage (demoted — not durable)\n")
  437|     L.append("| Feature | Family | Importance | Edge Score | activation% | edge-N | why |")
  438|     L.append("|---|---|---|---|---|---|---|")
  439|     for r in mirage:
  440|         why = []
  441|         if r["activation_rate"] < meta["floors"]["activation"]: why.append("activation<floor")
  442|         if r["edge_support_n"] < meta["floors"]["edge_support_n"]: why.append("edgeN<floor")
  443|         L.append(f"| {r['feature']} | {r['family']} | {r['importance']:.3f} | {r['edge_score']:.4f} | "
  444|                  f"{r['activation_rate']*100:.0f}% | {r['edge_support_n']:,} | {', '.join(why) or '—'} |")
  445|     L.append("\n## Phase 2 — Interaction Survivability (Top-10 pairs; cells require N≥%d)\n" % meta["floors"]["cell_n"])
  446|     if interactions:
  447|         L.append("| Pair | best cell (A-tercile,B-tercile) | cell-N | exp | PF | interaction-lift | temporal-stable | verdict |")
  448|         L.append("|---|---|---|---|---|---|---|---|")
  449|         for it in interactions[:20]:
  450|             bc = it["best_cell"]
  451|             L.append(f"| {it['pair']} | ({bc['a_bucket']},{bc['b_bucket']}) | {bc['n']:,} | {bc['exp']:.3f} | "
  452|                      f"{bc['pf']:.2f} | {it['interaction_lift']:.3f} | {it['temporal_stable']} | {it['verdict']} |")
  453|     else:
  454|         L.append("_No Top-10 pair produced a cell clearing the N-floor — interaction edge is not robustly supported._")
  455|     L.append("\n## Caveats (non-negotiable)\n")
  456|     L.append("- **Collinearity/leakage:** univariate importance overstates correlated features; the drop-column "
  457|              "**Marginal(ΔR²)** column is the antidote — a high-importance/low-marginal feature is a passenger.")
  458|     L.append("- **Outcome definition:** `rr_achieved` uses the scanner's SL/TP + 0.5R trail; a different exit "
  459|              "definition could move ranks.")
  460|     L.append("- **Depth vs breadth:** importance/temporal from ETH depth set; cross-instrument from 4 instruments' "
  461|              "opportunities (per-candle, NOT executed trades — session/score filters not applied here).")
  462|     L.append("- **correlation ≠ causation; importance ≠ tradeable edge** until placed in the gate/throughput context.")
  463|     L.append("- Price-level features (open/high/low/close) are non-stationary; treat any 'importance' there as suspect.")
  464|     OUT_MD.parent.mkdir(parents=True, exist_ok=True)
  465|     OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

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


============================== PACKET D-0437 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0437 (tier D) - root scripts.research.erp_synth_4h_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): produce_compare -> _FWBar.__init__ -> write_narrative [i]
- Called from: scripts.research.erp_synth_4h_trace:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.erp_synth_4h_trace:produce_compare  (scripts/research/erp_synth_4h_trace.py:481-742)
  481| def produce_compare(bars: list[Bar], intended: dict[str, Any]) -> dict[str, Any]:
  482|     df = bars_to_df(bars)
  483|     produced: dict[str, Any] = {
  484|         "run_at": datetime.now().astimezone().isoformat(),
  485|         "csv_path": str(CSV_PATH.relative_to(_ROOT)).replace("\\", "/"),
  486|         "checks": {},
  487|         "topic_produced": {},
  488|         "compare": {},
  489|     }
  490| 
  491|     # ── schema ──────────────────────────────────────────────────────────────
  492|     try:
  493|         require_ohlcv_columns(df.columns)
  494|         validate_ohlcv_frame(df)
  495|         produced["checks"]["schema"] = {"ok": True, "n_rows": len(df)}
  496|     except Exception as e:
  497|         produced["checks"]["schema"] = {"ok": False, "error": str(e)}
  498| 
  499|     # ── load counts ─────────────────────────────────────────────────────────
  500|     produced["checks"]["row_count"] = {
  501|         "ok": len(df) == WARMUP_BARS + EVENT_BARS,
  502|         "n": len(df),
  503|         "expected": WARMUP_BARS + EVENT_BARS,
  504|     }
  505|     produced["checks"]["event_hours"] = {
  506|         "ok": True,
  507|         "hours": EVENT_BARS * 0.25,
  508|         "bars": EVENT_BARS,
  509|     }
  510| 
  511|     # ── candle math on entry bar ────────────────────────────────────────────
  512|     entry_abs = intended["signal_intended"]["entry_index"]
  513|     eb = bars[entry_abs]
  514|     rng = eb.high - eb.low
  515|     body = abs(eb.close - eb.open)
  516|     br_manual = (body / rng) if rng > 0 else 0.0
  517|     br = float(cm_body_ratio(eb.open, eb.high, eb.low, eb.close))
  518|     produced["topic_produced"]["features_candle_math"] = {
  519|         "entry_index": entry_abs,
  520|         "range": rng,
  521|         "body": body,
  522|         "body_ratio_manual_body_over_range": br_manual,
  523|         "body_ratio_module": br,
  524|         "body_ratio_match": math.isclose(br, br_manual, abs_tol=1e-12),
  525|     }
  526| 
  527|     # ── designed signal + forward_walk ──────────────────────────────────────
  528|     sig = Signal(
  529|         instrument=INSTRUMENT,
  530|         timestamp=bars[entry_abs].timestamp,
  531|         entry_index=entry_abs,
  532|         direction="long",
  533|         entry=float(intended["signal_intended"]["entry"]),
  534|         sl_atr_mult=float(intended["signal_intended"]["sl_atr_mult"]),
  535|         tp_atr_mult=float(intended["signal_intended"]["tp_atr_mult"]),
  536|         atr=float(intended["signal_intended"]["atr"]),
  537|         meta=dict(intended["signal_intended"]["meta"]),
  538|     )
  539|     future = [
  540|         _FWBar(b.index, b.high, b.low, b.close)
  541|         for b in bars
  542|         if b.index > entry_abs
  543|     ]
  544|     outcome = forward_walk(sig, future, max_forward=40, exit_model="intrabar_fixed")
  545|     produced["topic_produced"]["outcome_forward_walk"] = {
  546|         "outcome": outcome.outcome,
  547|         "rr_achieved": outcome.rr_achieved,
  548|         "mfe": outcome.mfe,
  549|         "mae": outcome.mae,
  550|         "duration_candles": outcome.duration_candles,
  551|         "time_to_tp": outcome.time_to_tp,
  552|         "time_to_failure": outcome.time_to_failure,
  553|         "reached_1r": outcome.reached_1r,
  554|     }
  555|     produced["topic_produced"]["plan_risk"] = {
  556|         "sl_price": sig.entry - sig.sl_atr_mult * sig.atr,
  557|         "tp_price": sig.entry + sig.tp_atr_mult * sig.atr,
  558|     }
  559|     produced["topic_produced"]["events_opportunity_seed"] = {
  560|         "signal": {
  561|             "instrument": sig.instrument,
  562|             "entry_index": sig.entry_index,
  563|             "direction": sig.direction,
  564|             "entry": sig.entry,
  565|             "atr": sig.atr,
  566|             "sl_atr_mult": sig.sl_atr_mult,
  567|             "tp_atr_mult": sig.tp_atr_mult,
  568|         }
  569|     }
  570| 
  571|     # ── geometric guards on path ────────────────────────────────────────────
  572|     sl_p = produced["topic_produced"]["plan_risk"]["sl_price"]
  573|     tp_p = produced["topic_produced"]["plan_risk"]["tp_price"]
  574|     touched_sl_before_tp = False
  575|     tp_offset = None
  576|     for j, b in enumerate(bars[entry_abs + 1 :]):
  577|         hit_sl = b.low <= sl_p
  578|         hit_tp = b.high >= tp_p
  579|         if hit_sl and not hit_tp:
  580|             touched_sl_before_tp = True
  581|             break
  582|         if hit_sl and hit_tp:
  583|             # conservative SL-first in same bar — would be SL_HIT
  584|             touched_sl_before_tp = True
  585|             break
  586|         if hit_tp:
  587|             tp_offset = j
  588|             break
  589| 
  590|     produced["checks"]["path_geometry"] = {
  591|         "touched_sl_before_tp": touched_sl_before_tp,
  592|         "tp_offset_observed": tp_offset,
  593|         "sweep_low_observed": bars[WARMUP_BARS + REL_SWEEP].low,
  594|         "retest_low_observed": bars[WARMUP_BARS + REL_RETEST].low,
  595|     }
  596| 
  597|     # ── engines (designed features → real engine callables) ─────────────────
  598|     feats = dict(intended["engines_feature_contract"])
  599|     feats.pop("justification", None)
  600|     weights = list(feats["score_component_weights"])
  601| 
  602|     crt_out = crt_compute(
  603|         "SYNTH_4H",
  604|         {
  605|             "body_ratio": feats["body_ratio"],
  606|             "disp_strength": feats["disp_strength"],
  607|             "atr": feats["atr"],
  608|             "retest_depth": feats["retest_depth"],
  609|             "candles_since_sweep": feats["candles_since_sweep"],
  610|             "sweep_detected": feats["sweep_detected"],
  611|             "double_sweep": feats["double_sweep"],
  612|         },
  613|         {"score_component_weights": weights},
  614|     )
  615|     rr_out = CandleCommitment({}).compute(
  616|         {
  617|             "open": feats["open"],
  618|             "high": feats["high"],
  619|             "low": feats["low"],
  620|             "close": feats["close"],
  621|         }
  622|     )
  623|     zone_out_score = float(
  624|         _compute_soft_zone_score(
  625|             {
  626|                 "zone_distance": feats["zone_distance"],
  627|                 "zone_freshness": feats["zone_freshness"],
  628|                 "zone_strength": feats["zone_strength"],
  629|             }
  630|         )
  631|     )
  632|     g_engine = EmaMomentumKernel(
  633|         {"mu": DESIGN_GAUSS_MU, "sigma": DESIGN_GAUSS_SIGMA},
  634|         instrument=INSTRUMENT,
  635|         preload_registry=False,
  636|     )
  637|     g_input = {k: 0.0 for k in CANONICAL_FEATURES}
  638|     g_input["ema_fast"] = float(feats["ema_fast"])
  639|     g_input["ema_slow"] = float(feats["ema_slow"])
  640|     g_input["momentum_score"] = float(feats["momentum_score"])
  641|     g_out = g_engine.compute(g_input, direction="long")
  642| 
  643|     produced["topic_produced"]["engines_evidence"] = {
  644|         "status": "RUN",
  645|         "feature_contract_keys": sorted(
  646|             k for k in intended["engines_feature_contract"] if k != "justification"
  647|         ),
  648|         "crt": {"score": float(crt_out.get("score", 0.0)), "raw": crt_out},
  649|         "gaussian": {
  650|             "score": float(g_out.get("score", 0.0)),
  651|             "reason": g_out.get("reason"),
  652|             "meta": g_out.get("meta", {}),
  653|         },
  654|         "feature_cluster_similarity": {
  655|             "score": round(zone_out_score, 6),
  656|             "mode": "soft_designed",
  657|             "passed": zone_out_score >= 0.25,
  658|         },
  659|         "rr": {
  660|             "score": float(rr_out.get("score", 0.0)),
  661|             "candle_polarity": rr_out.get("candle_polarity"),
  662|             "semantic": rr_out.get("semantic"),
  663|             "reason": rr_out.get("reason"),
  664|         },
  665|     }
  666| 
  667|     ei = intended["engines_intended"]
  668|     ep = produced["topic_produced"]["engines_evidence"]
  669|     eng_match = {
  670|         "crt": math.isclose(ep["crt"]["score"], ei["crt"]["score"], abs_tol=1e-4),
  671|         "gaussian": math.isclose(
  672|             ep["gaussian"]["score"], ei["gaussian"]["score"], abs_tol=1e-4
  673|         ),
  674|         "feature_cluster_similarity": math.isclose(
  675|             ep["feature_cluster_similarity"]["score"], ei["feature_cluster_similarity"]["score"], abs_tol=1e-5
  676|         ),
  677|         "rr": math.isclose(ep["rr"]["score"], ei["rr"]["score"], abs_tol=1e-4),
  678|     }
  679| 
  680|     # ── intended vs produced ────────────────────────────────────────────────
  681|     oi = intended["outcome_intended"]
  682|     op = produced["topic_produced"]["outcome_forward_walk"]
  683|     produced["compare"] = {
  684|         "schema_pass": produced["checks"]["schema"].get("ok"),
  685|         "row_count_match": produced["checks"]["row_count"]["ok"],
  686|         "outcome_match": op["outcome"] == oi["outcome"],
  687|         "outcome_intended": oi["outcome"],
  688|         "outcome_produced": op["outcome"],
  689|         "tp_offset_intended": oi["tp_touch_bar_offset"],
  690|         "tp_offset_produced": op["time_to_tp"],
  691|         "rr_produced": op["rr_achieved"],
  692|         "rr_intended_min": oi["expected_rr_achieved_min"],
  693|         "rr_ok": op["rr_achieved"] + 1e-9 >= oi["expected_rr_achieved_min"],
  694|         "tp_offset_match": op["time_to_tp"] == oi["tp_touch_bar_offset"],
  695|         "sl_not_hit_first": not touched_sl_before_tp,
  696|         "sweep_low_match": math.isclose(
  697|             bars[WARMUP_BARS + REL_SWEEP].low, SWEEP_LOW, abs_tol=1e-9
  698|         ),
  699|         "engines_match": eng_match,
  700|         "engines_all_match": all(eng_match.values()),
  701|         "engines_intended_scores": {
  702|             "crt": ei["crt"]["score"],
  703|             "gaussian": ei["gaussian"]["score"],
  704|             "feature_cluster_similarity": ei["feature_cluster_similarity"]["score"],
  705|             "rr": ei["rr"]["score"],
  706|         },
  707|         "engines_produced_scores": {
  708|             "crt": ep["crt"]["score"],
  709|             "gaussian": ep["gaussian"]["score"],
  710|             "feature_cluster_similarity": ep["feature_cluster_similarity"]["score"],
  711|             "rr": ep["rr"]["score"],
  712|         },
  713|         "all_critical_pass": False,  # set below
  714|     }
  715|     c = produced["compare"]
  716|     c["all_critical_pass"] = bool(
  717|         c["schema_pass"]
  718|         and c["row_count_match"]
  719|         and c["outcome_match"]
  720|         and c["rr_ok"]
  721|         and c["tp_offset_match"]
  722|         and c["sl_not_hit_first"]
  723|         and c["sweep_low_match"]
  724|         and c["engines_all_match"]
  725|     )
  726| 
  727|     # topics not executed (honest N/A — do not invent)
  728|     for topic in (
  729|         "fusion_decision",
  730|         "execution_mt5",
  731|         "qualification_m4",
  732|         "promotion",
  733|         "control_plane_ui",
  734|         "binance_live",
  735|         "oi_positioning",
  736|     ):
  737|         produced["topic_produced"][topic] = {
  738|             "status": "NOT_RUN",
  739|             "reason": "out of scope for this pack; no hallucinated outputs",
  740|         }
  741| 
  742|     return produced

### scripts.research.erp_synth_4h_trace:write_narrative  (scripts/research/erp_synth_4h_trace.py:745-936)
  745| def write_narrative(intended: dict[str, Any], produced: dict[str, Any]) -> str:
  746|     c = produced["compare"]
  747|     lines = [
  748|         "# Synthetic 4h OHLCV — Transformation Trace (Intended vs Produced)",
  749|         "",
  750|         f"> Generated by `scripts/research/erp_synth_4h_trace.py`.  ",
  751|         f"> Instrument `{INSTRUMENT}` · M15 · event window **4.0 hours** ({EVENT_BARS} bars)  ",
  752|         f"> Warmup {WARMUP_BARS} bars (indicator window only).  ",
  753|         f"> Critical compare: **{'PASS' if c.get('all_critical_pass') else 'FAIL'}**",
  754|         "",
  755|         "## Design principle",
  756|         "",
  757|         "This series is **not random**. Every bar phase is scripted so that:",
  758|         "1. A liquidity **sweep** prints a known low.",
  759|         "2. **Displacement / expansion** create upside structure.",
  760|         "3. A **retest** holds above the design SL.",
  761|         "4. A design-injected LONG signal has a path that **hits TP before SL** under `forward_walk(intrabar_fixed)`.",
  762|         "",
  763|         "That lets us compare **intended_spec.json** vs **produced_compare.json** without market noise.",
  764|         "",
  765|         "## Files",
  766|         "",
  767|         f"| File | Role |",
  768|         f"|---|---|",
  769|         f"| `SYNTH_4H_M15.csv` | OHLCV input artifact |",
  770|         f"| `intended_spec.json` | Ground-truth design |",
  771|         f"| `produced_compare.json` | What code actually produced |",
  772|         f"| `TRACE_NARRATIVE.md` | This narration |",
  773|         "",
  774|         "## Bar phases (event window only)",
  775|         "",
  776|         "| Abs idx | Time | Phase | Note |",
  777|         "|---|---|---|---|",
  778|     ]
  779|     for b in intended["bars"]:
  780|         if b["phase"] == "warmup":
  781|             continue
  782|         lines.append(
  783|             f"| {b['index']} | {b['timestamp']} | `{b['phase']}` | {b['note']} |"
  784|         )
  785| 
  786|     lines += [
  787|         "",
  788|         "## Topic-by-topic transformation",
  789|         "",
  790|     ]
  791| 
  792|     topics = [
  793|         (
  794|             "1. Market data collect",
  795|             "Generator constants → CSV rows",
  796|             f"n={WARMUP_BARS + EVENT_BARS} rows written",
  797|             f"row_count ok={c.get('row_count_match')}",
  798|         ),
  799|         (
  800|             "2. Schema validation",
  801|             "CSV frame → `validate_ohlcv_frame`",
  802|             "PASS (six columns, monotonic ts, OHLC consistency)",
  803|             f"schema ok={produced['checks'].get('schema', {}).get('ok')}",
  804|         ),
  805|         (
  806|             "3. Features (candle math sample)",
  807|             "Entry bar OHLC → body/range",
  808|             "body_ratio in [0,1] from designed open/close/range",
  809|             json.dumps(produced["topic_produced"].get("features_candle_math", {}), sort_keys=True),
  810|         ),
  811|         (
  812|             "4. Events / opportunity seed",
  813|             "Scripted phases → design Signal (injected; CRT not required)",
  814|             f"LONG entry_index={intended['signal_intended']['entry_index']} entry={ENTRY_PRICE}",
  815|             json.dumps(produced["topic_produced"].get("events_opportunity_seed", {}), sort_keys=True),
  816|         ),
  817|         (
  818|             "5. Engines evidence",
  819|             "Design feature contract → CRT/Gaussian/Zone soft/RR engines",
  820|             json.dumps(produced["compare"].get("engines_intended_scores", {}), sort_keys=True),
  821|             json.dumps(
  822|                 {
  823|                     "status": produced["topic_produced"]["engines_evidence"].get("status"),
  824|                     "scores": produced["compare"].get("engines_produced_scores"),
  825|                     "match": produced["compare"].get("engines_match"),
  826|                 },
  827|                 sort_keys=True,
  828|             ),
  829|         ),
  830|         (
  831|             "6. Fusion / decision",
  832|             "Scores → execute/reject",
  833|             "NOT IN THIS PACK",
  834|             produced["topic_produced"]["fusion_decision"]["status"],
  835|         ),
  836|         (
  837|             "7. Plan + risk levels",
  838|             "ATR mults → absolute SL/TP",
  839|             f"SL={intended['geometry']['sl_price']} TP={intended['geometry']['tp_price']}",
  840|             json.dumps(produced["topic_produced"].get("plan_risk", {}), sort_keys=True),
  841|         ),
  842|         (
  843|             "8. Execution (MT5)",
  844|             "Order intent → ticket",
  845|             "NOT IN THIS PACK",
  846|             produced["topic_produced"]["execution_mt5"]["status"],
  847|         ),
  848|         (
  849|             "9. Outcome factory (`forward_walk`)",
  850|             "Signal + future bars → Outcome",
  851|             f"{intended['outcome_intended']['outcome']} rr≥{intended['outcome_intended']['expected_rr_achieved_min']}",
  852|             json.dumps(produced["topic_produced"].get("outcome_forward_walk", {}), sort_keys=True),
  853|         ),
  854|         (
  855|             "10. Test harness compare",
  856|             "intended_spec vs produced_compare",
  857|             "all_critical_pass=true",
  858|             f"all_critical_pass={c.get('all_critical_pass')}",
  859|         ),
  860|     ]
  861| 
  862|     for title, tin, tout_i, tout_p in topics:
  863|         lines += [
  864|             f"### {title}",
  865|             "",
  866|             f"| | |",
  867|             f"|---|---|",
  868|             f"| **Transform** | {tin} |",
  869|             f"| **Intended out** | {tout_i} |",
  870|             f"| **Produced out** | `{tout_p}` |",
  871|             "",
  872|         ]
  873| 
  874|     lines += [
  875|         "## Critical comparison table",
  876|         "",
  877|         "| Check | Intended | Produced | Match |",
  878|         "|---|---|---|---|",
  879|         f"| Schema | PASS | {produced['checks'].get('schema', {}).get('ok')} | {c.get('schema_pass')} |",
  880|         f"| Row count | {WARMUP_BARS + EVENT_BARS} | {produced['checks'].get('row_count', {}).get('n')} | {c.get('row_count_match')} |",
  881|         f"| Sweep low | {SWEEP_LOW} | {produced['checks'].get('path_geometry', {}).get('sweep_low_observed')} | {c.get('sweep_low_match')} |",
  882|         f"| Outcome | {c.get('outcome_intended')} | {c.get('outcome_produced')} | {c.get('outcome_match')} |",
  883|         f"| TP offset (bars after entry) | {c.get('tp_offset_intended')} | {c.get('tp_offset_produced')} | {c.get('tp_offset_intended') == c.get('tp_offset_produced')} |",
  884|         f"| RR ≥ 2 | ≥2 | {c.get('rr_produced')} | {c.get('rr_ok')} |",
  885|         f"| SL not first | true | {c.get('sl_not_hit_first')} | {c.get('sl_not_hit_first')} |",
  886|         f"| Engines all match | true | {c.get('engines_all_match')} | {c.get('engines_all_match')} |",
  887|         f"| CRT score | {c.get('engines_intended_scores', {}).get('crt')} | {c.get('engines_produced_scores', {}).get('crt')} | {c.get('engines_match', {}).get('crt')} |",
  888|         f"| Gaussian score | {c.get('engines_intended_scores', {}).get('gaussian')} | {c.get('engines_produced_scores', {}).get('gaussian')} | {c.get('engines_match', {}).get('gaussian')} |",
  889|         f"| Zone soft score | {c.get('engines_intended_scores', {}).get('feature_cluster_similarity')} | {c.get('engines_produced_scores', {}).get('feature_cluster_similarity')} | {c.get('engines_match', {}).get('feature_cluster_similarity')} |",
  890|         f"| RR polarity | {c.get('engines_intended_scores', {}).get('rr')} | {c.get('engines_produced_scores', {}).get('rr')} | {c.get('engines_match', {}).get('rr')} |",
  891|         "",
  892|         f"**Overall critical: {'PASS' if c.get('all_critical_pass') else 'FAIL'}**",
  893|         "",
  894|         "## Engines design (topic 5)",
  895|         "",
  896|         "Features at entry are **not random scores** — they are a design contract from the story:",
  897|         "",
  898|         "- `sweep_detected=True` (sweep bar exists); `double_sweep=False`",
  899|         "- `body_ratio` from entry OHLC via `candle_math`",
  900|         "- `disp_strength = DISP_CLOSE_2 - SWEEP_LOW` (thrust magnitude)",
  901|         "- `retest_depth=0.5` (CRT retest component peak by design)",
  902|         "- EMA/momentum seeds for bullish heuristic gaussian (fixed mu/sigma for pack)",
  903|         "- Soft zone distance/freshness/strength near retest structure",
  904|         "",
  905|         "Produced via real callables: `crt_engine.compute`, `EmaMomentumKernel`,",
  906|         "`_compute_soft_zone_score`, `CandleCommitment.compute` — intended closed-form must match.",
  907|         "",
  908|         "## Narration of the 4-hour path",
  909|         "",
  910|         "1. **Warmup (prior 8h):** price oscillates in a ±0.30 band around 100 so later ATR-style",
  911|         "   windows see a calm regime (features may still use longer windows elsewhere).",
  912|         "2. **Event +0:00–0:45:** three range bars — market still balanced.",
  913|         f"3. **Sweep:** one bar prints low **{SWEEP_LOW}** then closes back up — designed liquidity grab.",
  914|         "4. **Displacement:** two strong up bars into the 102–103 area.",
  915|         "5. **Expansion:** highs probe the **104** region (design TP neighborhood).",
  916|         f"6. **Retest:** pullback low **{RETEST_LOW}** stays **above** design SL **{intended['geometry']['sl_price']}**.",
  917|         f"7. **Entry:** designed long at **{ENTRY_PRICE}** (index {intended['signal_intended']['entry_index']}).",
  918|         "8. **Path:** one mild adverse bar (low 101.20) that **must not** hit SL 101.00,",
  919|         "   then grind higher until a bar high **≥ 104.00** → **TP_HIT** under intrabar_fixed.",
  920|         "9. **Post bars:** residual after outcome (should not change forward_walk result).",
  921|         "",
  922|         "## What this does *not* claim",
  923|         "",
  924|         "- Not a CRT engine detection proof (seed is design-injected).",
  925|         "- Not fusion/live/MT5/Binance proof.",
  926|         "- Not economic edge — only that the **measurement path** matches geometry we built.",
  927|         "- Outputs remain research fixtures; trust token still starts `UNTRUSTED_RAW` until flow review.",
  928|         "",
  929|         "## Reproduce",
  930|         "",
  931|         "```bash",
  932|         "PYTHONPATH=src python scripts/research/erp_synth_4h_trace.py",
  933|         "```",
  934|         "",
  935|     ]
  936|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.erp_synth_4h_trace:bars_to_df  scripts/research/erp_synth_4h_trace.py:196  `def bars_to_df(bars: list[Bar]) -> pd.DataFrame:`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:validate_ohlcv_frame  src/data_ingestion/ohlcv_schema.py:255  `def validate_ohlcv_frame(df, *, source: str = "Historical dataset") -> None:`  - Full value-integrity gate for a DataFrame. Assumes the six columns have
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- engines.feature_cluster_similarity:_compute_soft_zone_score  src/engines/feature_cluster_similarity.py:95  `def _compute_soft_zone_score(`  - Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
TRIVIAL (omitted, <= 4 lines): _FWBar.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], research.contracts.Signal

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


============================== PACKET D-0445 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0445 (tier D) - root scripts.research.gate0_tn_env_feasibility:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pct -> _render_tn_report [i] -> _render_env_report [i]
- Called from: scripts.research.gate0_tn_env_feasibility:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate0_tn_env_feasibility:_pct  (scripts/research/gate0_tn_env_feasibility.py:41-52)
   41| def _pct(xs: list[float], p: float) -> float | None:
   42|     if not xs:
   43|         return None
   44|     if len(xs) == 1:
   45|         return round(float(xs[0]), 6)
   46|     xs = sorted(xs)
   47|     k = (len(xs) - 1) * (p / 100.0)
   48|     f = math.floor(k)
   49|     c = math.ceil(k)
   50|     if f == c:
   51|         return round(float(xs[int(k)]), 6)
   52|     return round(float(xs[f] * (c - k) + xs[c] * (k - f)), 6)

### scripts.research.gate0_tn_env_feasibility:_render_tn_report  (scripts/research/gate0_tn_env_feasibility.py:644-720)
  644| def _render_tn_report(s: dict) -> str:
  645|     q = s["tn_questions"]
  646|     lines = [
  647|         f"# TradeNet GATE-0 Feasibility Report",
  648|         "",
  649|         f"| Field | Value |",
  650|         f"|-------|--------|",
  651|         f"| run_id | `{s['run_id']}` |",
  652|         f"| created_utc | {s['created_utc']} |",
  653|         f"| instrument | {s['instrument']} |",
  654|         f"| opportunities | `{s['opportunities']}` |",
  655|         f"| candles | `{s['candles']}` |",
  656|         f"| exit_model | `{s['exit_model']}` max_forward={s['max_forward']} |",
  657|         f"| **verdict** | **{s['tn_verdict']}** |",
  658|         f"| authority | {s['authority']} |",
  659|         "",
  660|         "## Census",
  661|         "",
  662|         "```json",
  663|         json.dumps(s["census"], indent=2),
  664|         "```",
  665|         "",
  666|         "## G0-Q1 … G0-Q9",
  667|         "",
  668|     ]
  669|     for k in [f"G0-Q{i}" for i in range(1, 10)]:
  670|         cell = q[k]
  671|         lines += [
  672|             f"### {k} — {cell['question']}",
  673|             "",
  674|             f"- **practical:** `{cell['practical']}`",
  675|             f"- **evidence:**",
  676|             "",
  677|             "```json",
  678|             json.dumps(cell["evidence"], indent=2, default=str),
  679|             "```",
  680|             "",
  681|         ]
  682|     lines += [
  683|         "## Verdict rule application",
  684|         "",
  685|         f"- Q1–Q5 practical: `{all(q[f'G0-Q{i}']['practical'] for i in range(1,6))}`",
  686|         f"- Q7 power plan: `{q['G0-Q7']['practical']}` (expected_clean_full={s['census']['expected_clean_full']})",
  687|         f"- Q8 cost bounded: `{q['G0-Q8']['practical']}`",
  688|         f"- Q9 worth now: `{q['G0-Q9']['evidence']['worth_now']}`",
  689|         "",
  690|         f"**GATE-0 verdict: {s['tn_verdict']}**",
  691|         "",
  692|         "### Effect",
  693|         "",
  694|     ]
  695|     if s["tn_verdict"] == "FEASIBLE_GO":
  696|         lines += [
  697|             "- `TRADENET_GATE_0_STATUS = PASS`",
  698|             "- GATE-L engineering **may** start (research builder only)",
  699|             "- Still **forbidden**: train promote, KEEP/RETIRE authority, neural_fn wire, GATE-P",
  700|             "",
  701|         ]
  702|     elif s["tn_verdict"] == "FEASIBLE_DEFER":
  703|         lines += [
  704|             "- Assessment complete; GATE-L **BLOCKED_DEFER** until User reopens",
  705|             "",
  706|         ]
  707|     else:
  708|         lines += [
  709|             "- Clean-label program stop or remediate hard-fail questions",
  710|             "",
  711|         ]
  712|     lines += [
  713|         "## Dual-track note",
  714|         "",
  715|         f"Envelope ENV-0 ran on the same pilot (`env_verdict={s['env_verdict']}`). "
  716|         "Shared substrate: `honest_outcome` + `horizon_excursion`. "
  717|         "See `docs/governance/envelope_gate0_feasibility.LATEST.md`.",
  718|         "",
  719|     ]
  720|     return "\n".join(lines)

### scripts.research.gate0_tn_env_feasibility:_render_env_report  (scripts/research/gate0_tn_env_feasibility.py:723-793)
  723| def _render_env_report(s: dict) -> str:
  724|     e = s["env_summary"]
  725|     lines = [
  726|         f"# EnvelopeNet ENV-0 Feasibility Report",
  727|         "",
  728|         f"| Field | Value |",
  729|         f"|-------|--------|",
  730|         f"| run_id | `{s['run_id']}` |",
  731|         f"| design | `ENV_ARCH_V1` (accepted) |",
  732|         f"| created_utc | {s['created_utc']} |",
  733|         f"| instrument | {s['instrument']} |",
  734|         f"| **verdict** | **{s['env_verdict']}** |",
  735|         f"| authority | {s['authority']} |",
  736|         "",
  737|         "## Purpose",
  738|         "",
  739|         "Is a clean-label path for EnvelopeNet operating-boundary targets **practical** and **worth implementing**?",
  740|         "Labels: MFE/MAE (R), holding bars, time-to-MFE — via `horizon_excursion` + `forward_walk`, never stream MFE alone.",
  741|         "",
  742|         "## Pilot quantiles (exit-agnostic envelope)",
  743|         "",
  744|         "```json",
  745|         json.dumps(e, indent=2, default=str),
  746|         "```",
  747|         "",
  748|         "## Shared logistics (with TradeNet GATE-0)",
  749|         "",
  750|         "```json",
  751|         json.dumps(
  752|             {
  753|                 "census": s["census"],
  754|                 "pilot": s["pilot"],
  755|                 "G0-Q1_geometry": s["tn_questions"]["G0-Q1"]["practical"],
  756|                 "G0-Q3_ohlcv": s["tn_questions"]["G0-Q3"]["practical"],
  757|                 "G0-Q4_features": s["tn_questions"]["G0-Q4"]["practical"],
  758|                 "G0-Q5_walk": s["tn_questions"]["G0-Q5"]["practical"],
  759|                 "agreement_stream_vs_clean_tp1": s["tn_questions"]["G0-Q6"]["evidence"]["agree_tp1_rate"],
  760|             },
  761|             indent=2,
  762|             default=str,
  763|         ),
  764|         "```",
  765|         "",
  766|         f"**ENV-0 verdict: {s['env_verdict']}**",
  767|         "",
  768|         "### Effect",
  769|         "",
  770|     ]
  771|     if s["env_verdict"] == "FEASIBLE_GO":
  772|         lines += [
  773|             "- ENV-L clean-label builder **may** start (research only), preferably **shared** with TN GATE-L walk",
  774|             "- Still **forbidden**: spine attach, planner TTL rewrite, fusion coherence channel, train promote",
  775|             "",
  776|         ]
  777|     else:
  778|         lines += [
  779|             f"- Verdict `{s['env_verdict']}` — do not implement ENV-L until remediated or User reopens",
  780|             "",
  781|         ]
  782|     lines += [
  783|         "## Distinction check (non-duplication)",
  784|         "",
  785|         "- TradeNet pilot heads: Bernoulli y_tp1 / y_survives_be (and tp2 surrogate)",
  786|         "- Envelope pilot heads: continuous mfe_r / mae_r_heat / holding_bars / time_to_mfe",
  787|         "- Related horizon, different information kind — design non-duplication rule held in pilot schema",
  788|         "",
  789|         f"TN GATE-0 verdict on same run: **{s['tn_verdict']}** "
  790|         f"(`docs/governance/tradenet_gate0_feasibility.LATEST.md`).",
  791|         "",
  792|     ]
  793|     return "\n".join(lines)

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


============================== PACKET D-0448 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0448 (tier D) - root scripts.research.gate_o_nonlinear_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): regime_slice_binary -> eval_reg [i] -> _r2 -> _rmse -> _spearman -> _tag_reg -> _render [i]
- Called from: scripts.research.gate_o_nonlinear_probe:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate_o_nonlinear_probe:regime_slice_binary  (scripts/research/gate_o_nonlinear_probe.py:352-380)
  352| def regime_slice_binary(X, y, vol, side, model_factory) -> dict:
  353|     """In-sample fit on all; report AUC on vol terciles and sides (descriptive)."""
  354|     from sklearn.ensemble import HistGradientBoostingClassifier
  355| 
  356|     m = np.isfinite(y)
  357|     if m.sum() < 500 or y[m].min() == y[m].max():
  358|         return {}
  359|     clf = HistGradientBoostingClassifier(
  360|         max_depth=5, max_iter=60, learning_rate=0.1, min_samples_leaf=50, random_state=0
  361|     )
  362|     clf.fit(X[m], y[m])
  363|     p = clf.predict_proba(X[m])[:, 1]
  364|     out = {}
  365|     v = vol[m]
  366|     yy = y[m]
  367|     pp = p
  368|     v1, v2 = np.percentile(v, [33.3, 66.7])
  369|     for name, mask in [
  370|         ("low_vol", v <= v1),
  371|         ("mid_vol", (v > v1) & (v <= v2)),
  372|         ("high_vol", v > v2),
  373|         ("long", side[m] == 1),
  374|         ("short", side[m] == 0),
  375|     ]:
  376|         if mask.sum() < 50 or yy[mask].min() == yy[mask].max():
  377|             out[name] = None
  378|         else:
  379|             out[name] = round(_auc(yy[mask], pp[mask]), 4)
  380|     return out

### scripts.research.gate_o_nonlinear_probe:eval_reg  (scripts/research/gate_o_nonlinear_probe.py:264-337)
  264| def eval_reg(X, y, folds, feature_names) -> dict[str, Any]:
  265|     from sklearn.ensemble import HistGradientBoostingRegressor
  266|     from sklearn.linear_model import Ridge
  267|     from sklearn.pipeline import make_pipeline
  268|     from sklearn.preprocessing import StandardScaler
  269| 
  270|     mask_all = np.isfinite(y)
  271|     lin_r2, nlin_r2 = [], []
  272|     lin_rmse, nlin_rmse = [], []
  273|     nlin_ic = []
  274|     imp = np.zeros(X.shape[1])
  275| 
  276|     for tr, te in folds:
  277|         tr = tr[mask_all[tr]]
  278|         te = te[mask_all[te]]
  279|         if len(tr) < 200 or len(te) < 100:
  280|             continue
  281|         Xtr, Xte = X[tr], X[te]
  282|         ytr, yte = y[tr], y[te]
  283|         lin = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
  284|         lin.fit(Xtr, ytr)
  285|         pl = lin.predict(Xte)
  286|         lin_r2.append(_r2(yte, pl))
  287|         lin_rmse.append(_rmse(yte, pl))
  288|         reg = HistGradientBoostingRegressor(
  289|             max_depth=6,
  290|             max_iter=80,
  291|             learning_rate=0.08,
  292|             min_samples_leaf=40,
  293|             random_state=42,
  294|         )
  295|         reg.fit(Xtr, ytr)
  296|         pn = reg.predict(Xte)
  297|         nlin_r2.append(_r2(yte, pn))
  298|         nlin_rmse.append(_rmse(yte, pn))
  299|         nlin_ic.append(_spearman(pn, yte))
  300|         if hasattr(reg, "feature_importances_"):
  301|             imp += reg.feature_importances_
  302| 
  303|     def _summ(xs):
  304|         xs = [x for x in xs if x == x]
  305|         if not xs:
  306|             return {"mean": None, "std": None, "per_fold": []}
  307|         return {
  308|             "mean": round(float(np.mean(xs)), 4),
  309|             "std": round(float(np.std(xs)), 4),
  310|             "per_fold": [round(float(x), 4) for x in xs],
  311|         }
  312| 
  313|     top_feat = []
  314|     if imp.sum() > 0:
  315|         order = np.argsort(-imp)[:8]
  316|         top_feat = [
  317|             {"feature": feature_names[i], "importance": round(float(imp[i] / max(imp.sum(), 1e-12)), 4)}
  318|             for i in order
  319|         ]
  320| 
  321|     ic_m = _summ(nlin_ic)["mean"]
  322|     r2_m = _summ(nlin_r2)["mean"]
  323|     return {
  324|         "n_finite": int(mask_all.sum()),
  325|         "missing_rate": round(float(1 - mask_all.mean()), 6),
  326|         "y_mean": round(float(np.nanmean(y)), 6),
  327|         "y_std": round(float(np.nanstd(y)), 6),
  328|         "linear": {"r2": _summ(lin_r2), "rmse": _summ(lin_rmse)},
  329|         "nonlinear": {
  330|             "model": "HistGradientBoostingRegressor",
  331|             "r2": _summ(nlin_r2),
  332|             "rmse": _summ(nlin_rmse),
  333|             "spearman_ic": _summ(nlin_ic),
  334|         },
  335|         "top_features_nonlinear": top_feat,
  336|         "learnability": _tag_reg(r2_m, ic_m),
  337|     }

### scripts.research.gate_o_nonlinear_probe:_r2  (scripts/research/gate_o_nonlinear_probe.py:167-172)
  167| def _r2(y, p):
  168|     ss_res = np.sum((y - p) ** 2)
  169|     ss_tot = np.sum((y - y.mean()) ** 2)
  170|     if ss_tot <= 0:
  171|         return float("nan")
  172|     return float(1 - ss_res / ss_tot)

### scripts.research.gate_o_nonlinear_probe:_spearman  (scripts/research/gate_o_nonlinear_probe.py:148-160)
  148| def _spearman(a: np.ndarray, b: np.ndarray) -> float:
  149|     m = np.isfinite(a) & np.isfinite(b)
  150|     if m.sum() < 30:
  151|         return float("nan")
  152|     aa, bb = a[m], b[m]
  153|     ra = aa.argsort().argsort().astype(float)
  154|     rb = bb.argsort().argsort().astype(float)
  155|     ra -= ra.mean()
  156|     rb -= rb.mean()
  157|     den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
  158|     if den <= 0:
  159|         return float("nan")
  160|     return float((ra * rb).sum() / den)

### scripts.research.gate_o_nonlinear_probe:_tag_reg  (scripts/research/gate_o_nonlinear_probe.py:340-349)
  340| def _tag_reg(r2, ic) -> str:
  341|     if r2 is None and ic is None:
  342|         return "INDETERMINATE"
  343|     r2 = r2 or 0.0
  344|     ic = abs(ic or 0.0)
  345|     if r2 >= 0.05 or ic >= 0.15:
  346|         return "CANDIDATE_LEARNABLE"
  347|     if r2 >= 0.02 or ic >= 0.08:
  348|         return "WEAK_SIGNAL"
  349|     return "NOISY"

### scripts.research.gate_o_nonlinear_probe:_render  (scripts/research/gate_o_nonlinear_probe.py:545-607)
  545| def _render(r: dict) -> str:
  546|     lines = [
  547|         "# GATE-O Nonlinear Learnability — TN_ENV_CLEAN_L2",
  548|         "",
  549|         f"| Field | Value |",
  550|         f"|-------|--------|",
  551|         f"| created | {r['created_utc']} |",
  552|         f"| dataset | `{r['dataset']}` |",
  553|         f"| n_rows_used | {r['n_rows_used']} |",
  554|         f"| folds | {r['n_folds']} (time-ordered expanding) |",
  555|         f"| dataset_sha256 | `{r.get('dataset_sha256', '')[:16]}…` |",
  556|         f"| authority | {r['authority']} |",
  557|         "",
  558|         "## TradeNet binary heads",
  559|         "",
  560|         "| Label | base_rate | Lin AUC | NLin AUC | Lift | ECE | Tag |",
  561|         "|-------|-----------|---------|----------|------|-----|-----|",
  562|     ]
  563|     for t, d in r["binary"].items():
  564|         la = d["linear"]["auc"]["mean"]
  565|         na = d["nonlinear"]["auc"]["mean"]
  566|         lift = None if la is None or na is None else round(na - la, 4)
  567|         ece = d["nonlinear"]["ece"]["mean"]
  568|         lines.append(
  569|             f"| `{t}` | {d['base_rate']} | {la} | {na} | {lift} | {ece} | **{d['learnability']}** |"
  570|         )
  571|     lines += ["", "## Envelope regression heads", "",
  572|               "| Label | y_mean | Lin R² | NLin R² | Spearman IC | Tag |",
  573|               "|-------|--------|--------|---------|-------------|-----|"]
  574|     for t, d in r["regression"].items():
  575|         lines.append(
  576|             f"| `{t}` | {d['y_mean']} | {d['linear']['r2']['mean']} | "
  577|             f"{d['nonlinear']['r2']['mean']} | {d['nonlinear']['spearman_ic']['mean']} | "
  578|             f"**{d['learnability']}** |"
  579|         )
  580|     a = r["architecture"]
  581|     lines += [
  582|         "",
  583|         "## Architectural answers",
  584|         "",
  585|         f"1. Envelope more learnable than outcomes? **{a['q1_envelope_more_learnable_than_outcome']}**",
  586|         f"2. Nonlinear changes prior conclusions? **{a['q2_nonlinear_changes_prior']}**",
  587|         f"3. Fundamentally noisy: `{a['fundamentally_noisy']}`",
  588|         f"4. Deserve production models: {a['deserve_production_models']}",
  589|         f"5. Diagnostic-only candidates: `{a['diagnostic_only']}`",
  590|         f"6. Multi-head envelope still justified? **{a['multi_head_envelope_still_justified']}**",
  591|         "",
  592|         f"### TradeNet GO/NO-GO: **{a['tradenet_go_nogo']}**",
  593|         f"### EnvelopeNet GO/NO-GO: **{a['envelope_go_nogo']}**",
  594|         "",
  595|         "### Regime / side AUC (in-sample descriptive — not CV)",
  596|         "",
  597|     ]
  598|     for t, d in r["binary"].items():
  599|         lines.append(f"- `{t}`: {d.get('regime_auc_insample')}")
  600|     lines += [
  601|         "",
  602|         "---",
  603|         "",
  604|         "GATE-O does **not** authorize training promotion, shadow weight, or spine wire.",
  605|         "",
  606|     ]
  607|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.gate_o_nonlinear_probe:_auc  scripts/research/gate_o_nonlinear_probe.py:115  `def _auc(y_true: np.ndarray, scores: np.ndarray) -> float:`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): _rmse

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


============================== PACKET D-0450 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0450 (tier D) - root scripts.research.gaussian_rr_scatter:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_ema -> compute_momentum -> make_canonical_features
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gaussian_rr_scatter:main  (scripts/research/gaussian_rr_scatter.py:62-276)
   62| def main():
   63|     print("=" * 60)
   64|     print("Phase 1: Gaussian ↔ RR Coupling Diagnostic")
   65|     print("=" * 60)
   66| 
   67|     # 1. Load data
   68|     print(f"\n[1] Loading data: {CSV_PATH}")
   69|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   70|     df = _corpus_load(CSV_PATH, sequence_check=False).frame(parse_dates=["timestamp"])
   71|     print(f"    Rows available: {len(df):,}")
   72| 
   73|     # Take last N bars
   74|     if len(df) > MAX_BARS:
   75|         df = df.tail(MAX_BARS)
   76|     print(f"    Rows used:      {len(df):,}")
   77|     print(f"    Date range:     {df['timestamp'].min()} → {df['timestamp'].max()}")
   78| 
   79|     # ── Compute features needed by EmaMomentumKernel ──────────
   80|     # It needs: ema_fast, ema_slow, momentum_score (plus 38-key assertion)
   81|     print("\n[2] Computing EMA/momentum/ATR features ...")
   82|     close = df["close"]
   83|     high = df["high"]
   84|     low = df["low"]
   85|     ema_fast = compute_ema(close, period=12)
   86|     ema_slow = compute_ema(close, period=26)
   87|     momentum_score = compute_momentum(close, period=14)
   88|     # Simple ATR (14-period)
   89|     tr = pd.concat([
   90|         high - low,
   91|         (high - close.shift(1)).abs(),
   92|         (low - close.shift(1)).abs(),
   93|     ], axis=1).max(axis=1)
   94|     atr = tr.rolling(window=14).mean()
   95| 
   96|     # ── Initialise engines ──────────────────────────────────────────
   97|     candle_commitment = CandleCommitment(config={"min_rr": 1.5})
   98|     # Gaussian engine with mu=0, sigma=1 (no registry model)
   99|     gauss_engine = EmaMomentumKernel(
  100|         {"gaussian_mu": 0.0, "gaussian_sigma": 1.0},
  101|         instrument="BNBUSDT",
  102|         preload_registry=False,
  103|     )
  104| 
  105|     # ── Per-bar scoring ─────────────────────────────────────────────
  106|     print("\n[3] Running per-bar engines ...")
  107|     rr_scores = []
  108|     gauss_scores = []
  109|     gauss_fails = 0
  110|     rr_fails = 0
  111| 
  112|     total = len(df)
  113|     for i in range(total):
  114|         row = df.iloc[i]
  115| 
  116|         # Build full canonical feature dict
  117|         feat = make_canonical_features(
  118|             row,
  119|             ema_fast=float(ema_fast.iloc[i]) if not pd.isna(ema_fast.iloc[i]) else 0.0,
  120|             ema_slow=float(ema_slow.iloc[i]) if not pd.isna(ema_slow.iloc[i]) else 0.0,
  121|             momentum=float(momentum_score.iloc[i]) if not pd.isna(momentum_score.iloc[i]) else 0.0,
  122|             atr=float(atr.iloc[i]) if not pd.isna(atr.iloc[i]) else 0.0,
  123|         )
  124| 
  125|         # CandleCommitment
  126|         try:
  127|             rr_result = candle_commitment.compute({
  128|                 "close": float(row["close"]),
  129|                 "high":  float(row["high"]),
  130|                 "low":   float(row["low"]),
  131|             })
  132|             rr_scores.append(rr_result.get("score", 0.0))
  133|         except Exception as e:
  134|             rr_scores.append(0.0)
  135|             rr_fails += 1
  136| 
  137|         # EmaMomentumKernel
  138|         try:
  139|             gauss_result = gauss_engine.compute(feat)
  140|             gauss_scores.append(gauss_result.get("score", 0.5))
  141|         except Exception as e:
  142|             gauss_scores.append(0.5)
  143|             gauss_fails += 1
  144| 
  145|         if (i + 1) % 10000 == 0:
  146|             print(f"    Scored {i+1:,}/{total:,} bars ...")
  147| 
  148|     # ── Clean invalid entries (NaN from momentum warm-up) ───────────
  149|     rr_arr = np.array(rr_scores, dtype=float)
  150|     gauss_arr = np.array(gauss_scores, dtype=float)
  151|     valid = ~(np.isnan(rr_arr) | np.isnan(gauss_arr))
  152|     rr_arr = rr_arr[valid]
  153|     gauss_arr = gauss_arr[valid]
  154| 
  155|     print(f"\n[4] Results ({len(rr_arr):,} valid bars scored)")
  156|     print(f"    RR  fails: {rr_fails}  |  Gaussian fails: {gauss_fails}")
  157| 
  158|     # ── Basic statistics ────────────────────────────────────────────
  159|     rr_mean = float(np.mean(rr_arr))
  160|     gauss_mean = float(np.mean(gauss_arr))
  161|     rr_std = float(np.std(rr_arr))
  162|     gauss_std = float(np.std(gauss_arr))
  163|     rr_median = float(np.median(rr_arr))
  164|     gauss_median = float(np.median(gauss_arr))
  165| 
  166|     print(f"\n{'Metric':<25} {'RR (Candle Polarity)':<25} {'Gaussian':<25}")
  167|     print("-" * 75)
  168|     print(f"{'Count':<25} {len(rr_arr):<25} {len(gauss_arr):<25}")
  169|     print(f"{'Mean':<25} {rr_mean:<25.6f} {gauss_mean:<25.6f}")
  170|     print(f"{'Std':<25} {rr_std:<25.6f} {gauss_std:<25.6f}")
  171|     print(f"{'Median':<25} {rr_median:<25.6f} {gauss_median:<25.6f}")
  172|     print(f"{'Min':<25} {float(np.min(rr_arr)):<25.6f} {float(np.min(gauss_arr)):<25.6f}")
  173|     print(f"{'Max':<25} {float(np.max(rr_arr)):<25.6f} {float(np.max(gauss_arr)):<25.6f}")
  174| 
  175|     # ── Identical means check ───────────────────────────────────────
  176|     print(f"\n[5] Coupling check:")
  177|     print(f"    RR mean:      {rr_mean:.6f}")
  178|     print(f"    Gaussian mean: {gauss_mean:.6f}")
  179|     print(f"    Mean diff:     {abs(rr_mean - gauss_mean):.6f}")
  180|     print(f"    Target diff (vs reported 0.7468):")
  181|     print(f"      RR  − target: {abs(rr_mean - RR_MEAN_TARGET):.6f}")
  182|     print(f"      Gauss − target: {abs(gauss_mean - GAUSS_MEAN_TARGET):.6f}")
  183| 
  184|     # ── Correlation ─────────────────────────────────────────────────
  185|     # Guard against constant array (std == 0)
  186|     if gauss_std > 0 and rr_std > 0:
  187|         corr = float(np.corrcoef(rr_arr, gauss_arr)[0, 1])
  188|     else:
  189|         corr = None
  190|     print(f"\n    Pearson correlation: {corr if corr is not None else 'N/A (zero variance)'}")
  191| 
  192|     # ── Exact identity check ────────────────────────────────────────
  193|     exact_match = int(np.sum(np.isclose(rr_arr, gauss_arr, atol=1e-6)))
  194|     print(f"    Bars with exact identical scores: {exact_match:,} / {len(rr_arr):,} "
  195|           f"({100.0 * exact_match / len(rr_arr):.2f}%)")
  196| 
  197|     # Bars where score differs by > 0.001
  198|     diff = np.abs(rr_arr - gauss_arr)
  199|     different_bars = int(np.sum(diff > 0.001))
  200|     print(f"    Bars with diff > 0.001: {different_bars:,} / {len(rr_arr):,} "
  201|           f"({100.0 * different_bars / len(rr_arr):.2f}%)")
  202| 
  203|     # ── Saturation check ────────────────────────────────────────────
  204|     rr_saturated = int(np.sum(rr_arr >= 0.95))
  205|     gauss_saturated = int(np.sum(gauss_arr >= 0.95))
  206|     print(f"\n    RR  scores ≥ 0.95: {rr_saturated:,} ({100.0 * rr_saturated / len(rr_arr):.1f}%)")
  207|     print(f"    Gauss scores ≥ 0.95: {gauss_saturated:,} ({100.0 * gauss_saturated / len(gauss_arr):.1f}%)")
  208| 
  209|     # ── Scatter plot (if matplotlib available) ──────────────────────
  210|     try:
  211|         import matplotlib.pyplot as plt
  212|         print("\n[6] Generating scatter plot ...")
  213|         fig, axes = plt.subplots(1, 2, figsize=(14, 5))
  214| 
  215|         # Scatter
  216|         ax = axes[0]
  217|         corr_label = f"r = {corr:.4f}" if corr is not None else "r = N/A"
  218|         ax.scatter(gauss_arr, rr_arr, s=1, alpha=0.3, c="#1f77b4")
  219|         ax.plot([0, 1], [0, 1], "r--", lw=1, alpha=0.7, label="y=x (perfect match)")
  220|         ax.set_xlabel("Gaussian Score")
  221|         ax.set_ylabel("RR (Candle Polarity) Score")
  222|         ax.set_title(f"Gaussian vs RR Score ({corr_label})")
  223|         ax.legend()
  224|         ax.set_xlim(0, 1)
  225|         ax.set_ylim(0, 1)
  226|         ax.grid(True, alpha=0.3)
  227| 
  228|         # Histogram overlay
  229|         ax = axes[1]
  230|         ax.hist(gauss_arr, bins=80, alpha=0.6, label=f"Gaussian (μ={gauss_mean:.3f}, σ={gauss_std:.3f})", color="#ff7f0e")
  231|         ax.hist(rr_arr, bins=80, alpha=0.6, label=f"RR (μ={rr_mean:.3f}, σ={rr_std:.3f})", color="#1f77b4")
  232|         ax.set_xlabel("Score")
  233|         ax.set_ylabel("Frequency")
  234|         ax.set_title("Score Distribution")
  235|         ax.legend()
  236|         ax.grid(True, alpha=0.3)
  237| 
  238|         plt.tight_layout()
  239|         out_path = PROJECT_ROOT / "reports" / "gaussian_rr_scatter.png"
  240|         plt.savefig(str(out_path), dpi=150)
  241|         print(f"    Plot saved: {out_path}")
  242|         plt.close()
  243|     except ImportError:
  244|         print("\n[6] matplotlib not available — skipping scatter plot.")
  245| 
  246|     # ── Verdict ─────────────────────────────────────────────────────
  247|     print("\n" + "=" * 60)
  248|     print("VERDICT")
  249|     print("=" * 60)
  250|     if corr is not None:
  251|         if corr > 0.95:
  252|             print("STRONG COUPLING: Correlation > 0.95")
  253|         elif corr > 0.80:
  254|             print("MODERATE COUPLING: Correlation > 0.80")
  255|         elif corr > 0.50:
  256|             print("WEAK COUPLING: Correlation between 0.50 and 0.80")
  257|         else:
  258|             print("NO MEANINGFUL COUPLING: Correlation < 0.50")
  259|     else:
  260|         print("COUPLING INDETERMINATE: Zero variance in at least one engine")
  261| 
  262|     if exact_match > 0.5 * len(rr_arr):
  263|         print("IDENTICAL SCORES: >50% of bars have exactly identical scores")
  264|     elif exact_match > 0.1 * len(rr_arr):
  265|         print(f"FREQUENT IDENTICAL SCORES: {100.0 * exact_match / len(rr_arr):.1f}% of bars are identical")
  266|     else:
  267|         print(f"SCORES DIFFER PER-BAR: only {100.0 * exact_match / len(rr_arr):.1f}% of bars are identical")
  268| 
  269|     match_target = abs(rr_mean - RR_MEAN_TARGET) < 0.001 and abs(gauss_mean - GAUSS_MEAN_TARGET) < 0.001
  270|     if match_target:
  271|         print("REPORTED 0.7468 MATCH: Both engines matched the reported mean.")
  272|     else:
  273|         print(f"REPORTED 0.7468 MISMATCH (RR: {rr_mean:.4f}, Gauss: {gauss_mean:.4f})")
  274|         print("The reported identical means were likely a fused/combined score, not raw engine means.")
  275| 
  276|     print("=" * 60)

### scripts.research.gaussian_rr_scatter:make_canonical_features  (scripts/research/gaussian_rr_scatter.py:41-58)
   41| def make_canonical_features(row: pd.Series, ema_fast: float, ema_slow: float,
   42|                               momentum: float, atr: float) -> dict:
   43|     """Build a dict with all 38 CANONICAL_FEATURES keys, filling defaults
   44|     for unused ones and real values for the features the engines actually use."""
   45|     d = {}
   46|     for k in CANONICAL_FEATURES:
   47|         d[k] = 0.0  # default for all
   48|     # Override with real values
   49|     d["open"] = float(row["open"])
   50|     d["high"] = float(row["high"])
   51|     d["low"] = float(row["low"])
   52|     d["close"] = float(row["close"])
   53|     d["volume"] = float(row.get("volume", 0))
   54|     d["ema_fast"] = ema_fast
   55|     d["ema_slow"] = ema_slow
   56|     d["momentum_score"] = momentum
   57|     d["atr"] = atr
   58|     return d
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
TRIVIAL (omitted, <= 4 lines): compute_ema, compute_momentum

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2]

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


============================== PACKET D-0463 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0463 (tier D) - root scripts.research.high_acceptance_scan:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_raw -> add_local_atr -> build_candidate_table -> compute_horizon -> sliding_forward_windows -> build_summary -> summarize_horizon
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_scan:main  (scripts/research/high_acceptance_scan.py:300-317)
  300| def main() -> None:
  301|     df = load_raw()
  302|     df = add_local_atr(df)
  303|     cand = build_candidate_table(df)
  304| 
  305|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  306|     cand.to_parquet(OUT_PARQUET_CANDIDATES, engine="pyarrow", index=False)
  307|     cand.to_csv(OUT_CSV_CANDIDATES, index=False)
  308| 
  309|     summary = build_summary(df, cand)
  310|     OUT_SUMMARY_JSON.write_text(json.dumps(summary, indent=2, default=str))
  311| 
  312|     print(f"raw candles: {len(df)}")
  313|     print(f"candidate rows (all horizons): {len(cand)}")
  314|     print(f"wrote: {OUT_PARQUET_RAW}")
  315|     print(f"wrote: {OUT_PARQUET_CANDIDATES}")
  316|     print(f"wrote: {OUT_CSV_CANDIDATES}")
  317|     print(f"wrote: {OUT_SUMMARY_JSON}")

### scripts.research.high_acceptance_scan:load_raw  (scripts/research/high_acceptance_scan.py:64-70)
   64| def load_raw() -> pd.DataFrame:
   65|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   66|     df = _corpus_load(SRC_CSV, sequence_check=False).frame(parse_dates=["timestamp"])
   67|     df = df.sort_values("timestamp").reset_index(drop=True)
   68|     OUT_DIR.mkdir(parents=True, exist_ok=True)
   69|     df.to_parquet(OUT_PARQUET_RAW, engine="pyarrow", index=False)
   70|     return df

### scripts.research.high_acceptance_scan:add_local_atr  (scripts/research/high_acceptance_scan.py:73-88)
   73| def add_local_atr(df: pd.DataFrame) -> pd.DataFrame:
   74|     high, low, close = df["high"], df["low"], df["close"]
   75|     prev_close = close.shift(1)
   76|     tr = pd.concat(
   77|         [
   78|             (high - low).abs(),
   79|             (high - prev_close).abs(),
   80|             (low - prev_close).abs(),
   81|         ],
   82|         axis=1,
   83|     ).max(axis=1)
   84|     df = df.copy()
   85|     df["true_range"] = tr
   86|     df["atr_local"] = tr.rolling(ATR_PERIOD, min_periods=ATR_PERIOD).mean()
   87|     df["candle_range"] = high - low
   88|     return df

### scripts.research.high_acceptance_scan:compute_horizon  (scripts/research/high_acceptance_scan.py:97-149)
   97| def compute_horizon(df: pd.DataFrame, n: int) -> pd.DataFrame:
   98|     high = df["high"].to_numpy()
   99|     low = df["low"].to_numpy()
  100|     ts = df["timestamp"].to_numpy()
  101|     atr = df["atr_local"].to_numpy()
  102|     rng = df["candle_range"].to_numpy()
  103| 
  104|     n_valid = len(df) - n
  105|     if n_valid <= 0:
  106|         return pd.DataFrame()
  107| 
  108|     candidate_high = high[:n_valid]
  109|     win_low = sliding_forward_windows(low, n)[:n_valid]
  110|     win_high = sliding_forward_windows(high, n)[:n_valid]
  111| 
  112|     future_min_low = win_low.min(axis=1)
  113|     acceptance_score = future_min_low - candidate_high
  114|     mfe = win_high.max(axis=1) - candidate_high
  115|     mae = candidate_high - future_min_low
  116| 
  117|     reclaim_mask = win_low < candidate_high[:, None]
  118|     any_reclaim = reclaim_mask.any(axis=1)
  119|     first_reclaim_offset = np.where(any_reclaim, reclaim_mask.argmax(axis=1) + 1, n)
  120|     survival_bars = np.where(any_reclaim, first_reclaim_offset, n)
  121| 
  122|     # first_reclaim_ts: timestamp at candidate_index + first_reclaim_offset, only when reclaimed
  123|     reclaim_idx = np.arange(n_valid) + first_reclaim_offset
  124|     first_reclaim_ts = np.where(any_reclaim, ts[reclaim_idx], np.datetime64("NaT"))
  125| 
  126|     atr_i = atr[:n_valid]
  127|     range_i = rng[:n_valid]
  128|     with np.errstate(divide="ignore", invalid="ignore"):
  129|         acceptance_atr_norm = np.where(atr_i > 0, acceptance_score / atr_i, np.nan)
  130|         acceptance_range_norm = np.where(range_i > 0, acceptance_score / range_i, np.nan)
  131| 
  132|     return pd.DataFrame(
  133|         {
  134|             "instrument": INSTRUMENT,
  135|             "timeframe": TIMEFRAME,
  136|             "candidate_ts": ts[:n_valid],
  137|             "candidate_index": np.arange(n_valid),
  138|             "candidate_high": candidate_high,
  139|             "N": n,
  140|             "future_min_low": future_min_low,
  141|             "acceptance_score": acceptance_score,
  142|             "survival_bars": survival_bars,
  143|             "first_reclaim_ts": first_reclaim_ts,
  144|             "mfe": mfe,
  145|             "mae": mae,
  146|             "acceptance_score_atr_norm": acceptance_atr_norm,
  147|             "acceptance_score_range_norm": acceptance_range_norm,
  148|         }
  149|     )

### scripts.research.high_acceptance_scan:build_summary  (scripts/research/high_acceptance_scan.py:276-297)
  276| def build_summary(df: pd.DataFrame, cand: pd.DataFrame) -> dict:
  277|     raw_len = len(df)
  278|     per_horizon = {str(n): summarize_horizon(cand, n, raw_len) for n in HORIZONS}
  279|     return {
  280|         "instrument_level_statistics": [
  281|             {
  282|                 "instrument": INSTRUMENT,
  283|                 "timeframe": TIMEFRAME,
  284|                 "n_raw_candles": raw_len,
  285|                 "date_range_start": str(df["timestamp"].min()),
  286|                 "date_range_end": str(df["timestamp"].max()),
  287|                 "atr_period_local": ATR_PERIOD,
  288|             }
  289|         ],
  290|         "horizons": HORIZONS,
  291|         "per_horizon": per_horizon,
  292|         "note": (
  293|             "Purely descriptive numerical output. No classification, no trading meaning, "
  294|             "no ontology vocabulary attached. atr_local is a display-only rolling SMA(TR), "
  295|             "not a registered canonical feature."
  296|         ),
  297|     }

### scripts.research.high_acceptance_scan:summarize_horizon  (scripts/research/high_acceptance_scan.py:204-273)
  204| def summarize_horizon(cand: pd.DataFrame, n: int, raw_len: int) -> dict:
  205|     sub = cand[cand["N"] == n].sort_values("candidate_index").reset_index(drop=True)
  206|     if sub.empty:
  207|         return {"n_candidates": 0}
  208| 
  209|     score = sub["acceptance_score"]
  210|     hist_counts, hist_edges = np.histogram(score.dropna(), bins=20)
  211| 
  212|     accepted_flag = (score > 0).to_numpy()
  213|     max_run, top_runs = _longest_runs(accepted_flag, sub["candidate_ts"].to_numpy(), LONGEST_RUNS_TOP_K)
  214| 
  215|     cluster = (
  216|         sub.set_index(pd.DatetimeIndex(sub["candidate_ts"]))
  217|         .resample(CLUSTER_FREQ)
  218|         .agg(n_candidates=("acceptance_score", "size"), n_accepted=("acceptance_score", lambda s: int((s > 0).sum())))
  219|     )
  220|     cluster["fraction_accepted"] = cluster["n_accepted"] / cluster["n_candidates"].replace(0, np.nan)
  221|     cluster_records = [
  222|         {
  223|             "period_start": str(idx),
  224|             "n_candidates": int(row.n_candidates),
  225|             "n_accepted": int(row.n_accepted),
  226|             "fraction_accepted": None if pd.isna(row.fraction_accepted) else float(row.fraction_accepted),
  227|         }
  228|         for idx, row in cluster.iterrows()
  229|         if row.n_candidates > 0
  230|     ]
  231| 
  232|     longest_survivors = None
  233|     if n == LONGEST_SURVIVORS_HORIZON:
  234|         top_surv = sub.nlargest(LONGEST_SURVIVORS_N, "survival_bars")
  235|         longest_survivors = top_surv.assign(
  236|             candidate_ts=lambda d: d["candidate_ts"].astype(str),
  237|             first_reclaim_ts=lambda d: d["first_reclaim_ts"].astype(str),
  238|         )[["candidate_ts", "candidate_high", "survival_bars", "first_reclaim_ts"]].to_dict("records")
  239| 
  240|     return {
  241|         "n_candidates": int(len(sub)),
  242|         "coverage_fraction_of_full_series": round(len(sub) / raw_len, 4),
  243|         "distribution": {
  244|             "acceptance_score": {
  245|                 "count": int(score.count()),
  246|                 "mean": float(score.mean()),
  247|                 "std": float(score.std()),
  248|                 "min": float(score.min()),
  249|                 "max": float(score.max()),
  250|                 "histogram_counts": hist_counts.tolist(),
  251|                 "histogram_bin_edges": hist_edges.tolist(),
  252|             }
  253|         },
  254|         "percentiles": {
  255|             "acceptance_score": _percentiles(score),
  256|             "acceptance_score_atr_norm": _percentiles(sub["acceptance_score_atr_norm"]),
  257|             "acceptance_score_range_norm": _percentiles(sub["acceptance_score_range_norm"]),
  258|         },
  259|         "top_decile_by_acceptance_score": _top_decile_tables(sub, "acceptance_score"),
  260|         "top_decile_by_acceptance_score_atr_norm": _top_decile_tables(sub, "acceptance_score_atr_norm"),
  261|         "longest_survivors_top50": longest_survivors,
  262|         "consecutive_accepted_sequences": {
  263|             "max_run_length": int(max_run),
  264|             "top_runs": top_runs,
  265|         },
  266|         "clusters_through_time": {
  267|             "bucket_freq": CLUSTER_FREQ,
  268|             "buckets": cluster_records,
  269|         },
  270|         "fraction_accepted_overall": float((score > 0).mean()),
  271|         "fraction_exact_touch": float((score == 0).mean()),
  272|         "fraction_reclaimed": float((score < 0).mean()),
  273|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- scripts.research.high_acceptance_scan:_longest_runs  scripts/research/high_acceptance_scan.py:178  `def _longest_runs(flags: np.ndarray, ts: np.ndarray, top_k: int) -> tuple[int, list[dict]]:`
- scripts.research.high_acceptance_scan:_percentiles  scripts/research/high_acceptance_scan.py:158  `def _percentiles(series: pd.Series) -> dict:`
- scripts.research.high_acceptance_scan:_top_decile_tables  scripts/research/high_acceptance_scan.py:163  `def _top_decile_tables(sub: pd.DataFrame, col: str, top_n: int = 25) -> dict:`
TRIVIAL (omitted, <= 4 lines): build_candidate_table, sliding_forward_windows

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


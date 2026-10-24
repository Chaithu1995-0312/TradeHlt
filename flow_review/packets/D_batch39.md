EPIC-86 TIER D batch 39 (wave D1): 7 flows, ~1245 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0370 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0370 (tier D) - root scripts.research._enrich_xauusd_engines:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_crt_score -> compute_gaussian_score -> compute_zone_score -> compute_rr_score -> compute_fusion
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research._enrich_xauusd_engines:main  (scripts/research/_enrich_xauusd_engines.py:161-311)
  161| def main():
  162|     log.info("=" * 60)
  163|     log.info("Phase 2: Enrich XAUUSD trace corpus with engine outputs")
  164|     log.info("=" * 60)
  165| 
  166|     # 1. Load enriched corpus
  167|     with open(INPUT_PATH) as f:
  168|         traces = [json.loads(line) for line in f]
  169|     log.info("Loaded %d enriched traces", len(traces))
  170| 
  171|     # 2. Initialise engines once (reused for all traces)
  172|     global candle_commitment
  173|     gauss_engine = EmaMomentumKernel(
  174|         {"gaussian_mu": 0.0, "gaussian_sigma": 1.0},
  175|         instrument="XAUUSD",
  176|         preload_registry=False,
  177|     )
  178|     candle_commitment = CandleCommitment(config={"min_rr": 1.5})
  179| 
  180|     # 3. Score each trace
  181|     enriched_count = 0
  182|     for i, trace in enumerate(traces):
  183|         # Build feature dict from feature_* fields
  184|         features = {}
  185|         for feat_name in CANONICAL_FEATURES:
  186|             key = f"feature_{feat_name}"
  187|             val = trace.get(key)
  188|             if val is not None:
  189|                 try:
  190|                     features[feat_name] = float(val)
  191|                 except (TypeError, ValueError):
  192|                     features[feat_name] = 0.0
  193|             else:
  194|                 features[feat_name] = 0.0
  195| 
  196|         # Skip traces without features (warmup period)
  197|         if all(v == 0.0 for v in features.values()):
  198|             trace["engine_crt_score"] = None
  199|             trace["engine_gaussian_score"] = None
  200|             trace["engine_zone_score"] = None
  201|             trace["engine_rr_score"] = None
  202|             trace["fusion_composite"] = None
  203|             trace["fusion_decision"] = None
  204|             trace["engine_disagreement"] = None
  205|             continue
  206| 
  207|         # CRT
  208|         crt_result = compute_crt_score(features)
  209|         trace["engine_crt_score"] = crt_result["score"]
  210| 
  211|         # Gaussian
  212|         gauss_result = compute_gaussian_score(features, gauss_engine)
  213|         trace["engine_gaussian_score"] = gauss_result["score"]
  214| 
  215|         # Zone (heuristic proxy)
  216|         zone_result = compute_zone_score(features)
  217|         trace["engine_zone_score"] = zone_result["score"]
  218|         trace["engine_zone_id"] = zone_result["zone_id"]
  219| 
  220|         # RR
  221|         rr_result = compute_rr_score(features)
  222|         trace["engine_rr_score"] = rr_result["score"]
  223| 
  224|         # Fusion
  225|         engine_scores = {
  226|             "crt": crt_result,
  227|             "gaussian": gauss_result,
  228|             "feature_cluster_similarity": zone_result,
  229|             "rr": rr_result,
  230|         }
  231|         fusion = compute_fusion(engine_scores)
  232|         trace["fusion_composite"] = fusion["composite"]
  233|         trace["fusion_decision"] = fusion["decision"]
  234|         trace["engine_disagreement"] = fusion["disagreement"]
  235| 
  236|         enriched_count += 1
  237| 
  238|         if (i + 1) % 5000 == 0:
  239|             log.info("  Processed %d / %d traces (engine-enriched=%d)",
  240|                      i + 1, len(traces), enriched_count)
  241| 
  242|     log.info("Done: %d engine-enriched out of %d total", enriched_count, len(traces))
  243| 
  244|     # 4. Write updated corpus
  245|     with open(OUTPUT_PATH, "w") as f:
  246|         for trace in traces:
  247|             f.write(json.dumps(trace, default=str) + "\n")
  248|     log.info("Wrote engine-enriched corpus to %s", OUTPUT_PATH)
  249| 
  250|     # 5. Summary statistics
  251|     scores = {
  252|         "crt": [],
  253|         "gaussian": [],
  254|         "zone": [],
  255|         "rr": [],
  256|         "fusion": [],
  257|         "disagreement": [],
  258|     }
  259|     for t in traces:
  260|         if t.get("engine_crt_score") is not None:
  261|             scores["crt"].append(t["engine_crt_score"])
  262|             scores["gaussian"].append(t["engine_gaussian_score"])
  263|             scores["zone"].append(t["engine_zone_score"])
  264|             scores["rr"].append(t["engine_rr_score"])
  265|             scores["fusion"].append(t["fusion_composite"])
  266|             scores["disagreement"].append(t["engine_disagreement"])
  267| 
  268|     log.info("\nEngine score summary (mean ± std):")
  269|     for name, vals in scores.items():
  270|         if vals:
  271|             log.info("  %-12s: %.4f ± %.4f  [%.4f, %.4f]",
  272|                      name, np.mean(vals), np.std(vals), min(vals), max(vals))
  273| 
  274|     # Agreement analysis
  275|     crt_arr = np.array(scores["crt"])
  276|     gauss_arr = np.array(scores["gaussian"])
  277|     zone_arr = np.array(scores["zone"])
  278|     rr_arr = np.array(scores["rr"])
  279| 
  280|     # Pairwise correlations
  281|     log.info("\nPairwise Pearson correlations:")
  282|     pairs = [("CRT", "Gaussian", crt_arr, gauss_arr),
  283|              ("CRT", "Zone", crt_arr, zone_arr),
  284|              ("CRT", "RR", crt_arr, rr_arr),
  285|              ("Gaussian", "Zone", gauss_arr, zone_arr),
  286|              ("Gaussian", "RR", gauss_arr, rr_arr),
  287|              ("Zone", "RR", zone_arr, rr_arr)]
  288|     for n1, n2, a1, a2 in pairs:
  289|         if np.std(a1) > 0 and np.std(a2) > 0:
  290|             corr = float(np.corrcoef(a1, a2)[0, 1])
  291|             log.info("  %s ↔ %s: r=%.4f", n1, n2, corr)
  292| 
  293|     # Agreement: all 4 engines agree on direction (score >= 0.5 = bullish)
  294|     # Use logical AND of pairwise equality
  295|     agree_mask = ((crt_arr >= 0.5) == (gauss_arr >= 0.5)) & \
  296|                  ((gauss_arr >= 0.5) == (zone_arr >= 0.5)) & \
  297|                  ((zone_arr >= 0.5) == (rr_arr >= 0.5))
  298|     all_agree = int(np.sum(agree_mask))
  299|     log.info("\nAll-4-engine agreement: %d / %d (%.1f%%)",
  300|              all_agree, len(crt_arr), 100 * all_agree / len(crt_arr))
  301| 
  302|     # Fusion decision distribution
  303|     decisions = {}
  304|     for t in traces:
  305|         d = t.get("fusion_decision", "NONE")
  306|         decisions[d] = decisions.get(d, 0) + 1
  307|     log.info("\nFusion decision distribution:")
  308|     for d, n in sorted(decisions.items(), key=lambda x: -x[1]):
  309|         log.info("  %s: %d (%.1f%%)", d, n, 100 * n / len(traces))
  310| 
  311|     log.info("\nEngine enrichment complete.")

### scripts.research._enrich_xauusd_engines:compute_crt_score  (scripts/research/_enrich_xauusd_engines.py:52-66)
   52| def compute_crt_score(features: dict) -> dict:
   53|     """Run CRT engine on a feature dict."""
   54|     try:
   55|         result = crt_compute(
   56|             trade_id="enrich",
   57|             features=features,
   58|             context={"score_component_weights": CRT_SCORE_WEIGHTS},
   59|         )
   60|         return {
   61|             "score": result.get("score", 0.0),
   62|             "reason": result.get("reason", ""),
   63|         }
   64|     except Exception as e:
   65|         log.warning("CRT engine failed: %s", e)
   66|         return {"score": 0.0, "reason": str(e)}

### scripts.research._enrich_xauusd_engines:compute_gaussian_score  (scripts/research/_enrich_xauusd_engines.py:69-78)
   69| def compute_gaussian_score(features: dict, engine: EmaMomentumKernel) -> dict:
   70|     """Run Gaussian engine on a feature dict."""
   71|     try:
   72|         result = engine.compute(features)
   73|         return {
   74|             "score": float(result.get("score", 0.5)),
   75|         }
   76|     except Exception as e:
   77|         log.warning("Gaussian engine failed: %s", e)
   78|         return {"score": 0.5}

### scripts.research._enrich_xauusd_engines:compute_zone_score  (scripts/research/_enrich_xauusd_engines.py:81-110)
   81| def compute_zone_score(features: dict) -> dict:
   82|     """
   83|     Compute a simple zone-proxy score based on feature geometry.
   84|     Since we don't have a full zone registry loaded, we use a heuristic:
   85|     - body_ratio > 0.7 → strong candle → higher zone score
   86|     - sweep_detected → zone activation
   87|     - retest_depth > 0 → retest zone
   88|     """
   89|     try:
   90|         body_ratio = float(features.get("body_ratio", 0.0))
   91|         sweep = bool(features.get("sweep_detected", False))
   92|         retest = float(features.get("retest_depth", 0.0))
   93|         disp = float(features.get("disp_strength", 0.0))
   94| 
   95|         # Simple heuristic zone score
   96|         score = 0.0
   97|         if body_ratio > 0.7:
   98|             score += 0.3
   99|         if sweep:
  100|             score += 0.3
  101|         if retest > 0.1:
  102|             score += 0.2
  103|         if disp > 0.5:
  104|             score += 0.2
  105| 
  106|         score = min(score, 1.0)
  107|         return {"score": round(score, 4), "zone_id": -1}
  108|     except Exception as e:
  109|         log.warning("Zone score failed: %s", e)
  110|         return {"score": 0.5, "zone_id": -1}

### scripts.research._enrich_xauusd_engines:compute_rr_score  (scripts/research/_enrich_xauusd_engines.py:116-130)
  116| def compute_rr_score(features: dict) -> dict:
  117|     """Run RR engine on a feature dict's OHLC data."""
  118|     global candle_commitment
  119|     try:
  120|         result = candle_commitment.compute({
  121|             "close": float(features.get("close", 0)),
  122|             "high": float(features.get("high", 0)),
  123|             "low": float(features.get("low", 0)),
  124|         })
  125|         return {
  126|             "score": float(result.get("score", 0.5)),
  127|         }
  128|     except Exception as e:
  129|         log.warning("RR engine failed: %s", e)
  130|         return {"score": 0.5}

### scripts.research._enrich_xauusd_engines:compute_fusion  (scripts/research/_enrich_xauusd_engines.py:133-158)
  133| def compute_fusion(engine_scores: dict) -> dict:
  134|     """Compute weighted fusion score from all 4 engine scores."""
  135|     composite = 0.0
  136|     total_w = 0.0
  137|     scores = {}
  138|     for name, weight in FUSION_WEIGHTS.items():
  139|         s = engine_scores.get(name, {}).get("score", 0.5)
  140|         scores[name] = s
  141|         composite += weight * s
  142|         total_w += weight
  143| 
  144|     composite = composite / total_w if total_w > 0 else 0.5
  145| 
  146|     # Decision: EXECUTE if composite >= 0.5, VETO otherwise
  147|     decision = "EXECUTE" if composite >= 0.5 else "VETO"
  148| 
  149|     # Disagreement: std of engine scores
  150|     score_vals = list(scores.values())
  151|     disagreement = float(np.std(score_vals)) if len(score_vals) > 1 else 0.0
  152| 
  153|     return {
  154|         "composite": round(composite, 4),
  155|         "decision": decision,
  156|         "disagreement": round(disagreement, 4),
  157|         "scores": scores,
  158|     }
STUBS (callees outside this flow - signature + first docstring line only)
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET D-0373 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0373 (tier D) - root scripts.research.ab_rr_slot_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_jsonl -> _moments -> _pearson -> _spearman -> _auroc
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ab_rr_slot_xauusd:main  (scripts/research/ab_rr_slot_xauusd.py:87-240)
   87| def main() -> int:
   88|     ap = argparse.ArgumentParser(description=__doc__)
   89|     ap.add_argument("--out", default=str(ROOT / "results" / "research"))
   90|     args = ap.parse_args()
   91| 
   92|     out_dir = Path(args.out)
   93|     if not out_dir.is_absolute():
   94|         out_dir = ROOT / out_dir
   95|     out_dir.mkdir(parents=True, exist_ok=True)
   96| 
   97|     base = _load_jsonl(BASELINE_SCORES)
   98|     rrt = _load_jsonl(RR_TRAINED_SCORES)
   99|     base_by_ts = {r["timestamp"]: r for r in base}
  100|     rrt_by_ts = {r["timestamp"]: r for r in rrt}
  101| 
  102|     # Weights from the baseline (crt 0.4, others 0.2).
  103|     w = dict(base[0]["native"]["weights_used"])
  104|     wc, wg, wz, wr = w["crt"], w["gaussian"], w["feature_cluster_similarity"], w["rr"]
  105| 
  106|     # Raw closes -> forward returns (raw row order; warmup is the first 78 rows).
  107|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  108|     raw = _corpus_load(CSV, sequence_check=False).frame()
  109|     close = raw["close"].to_numpy(dtype=float)
  110|     ts_to_idx = {
  111|         pd.to_datetime(t).isoformat(): i for i, t in enumerate(raw["timestamp"])
  112|     }
  113|     # Canonicalise the timestamp key the same way scores.jsonl does.
  114|     base_ts_key = next(iter(base_by_ts))
  115|     try:
  116|         pd.Timestamp(base_ts_key)
  117|     except Exception:
  118|         pass
  119| 
  120|     comps = []
  121|     for ts, rec in base_by_ts.items():
  122|         rr = rrt_by_ts.get(ts)
  123|         if rr is None:
  124|             continue
  125|         scores = rec["native"]["scores"]
  126|         s_crt, s_gauss, s_zone, s_rr = (
  127|             scores["crt"], scores["gaussian"], scores["feature_cluster_similarity"], scores["rr"],
  128|         )
  129|         s_rrt = rr["native"]["score"]
  130|         fused_base = wc * s_crt + wg * s_gauss + wz * s_zone + wr * s_rr
  131|         fused_rrt = wc * s_crt + wg * s_gauss + wz * s_zone + wr * s_rrt
  132|         row = {
  133|             "timestamp": ts,
  134|             "bar_index": rec["bar_index"],
  135|             "base_final_score": rec["native"]["final_score"],
  136|             "fused_base_live_rr": float(fused_base),
  137|             "fused_rr_trained": float(fused_rrt),
  138|             "crt": float(s_crt),
  139|             "gaussian": float(s_gauss),
  140|             "feature_cluster_similarity": float(s_zone),
  141|             "rr_live_polarity": float(s_rr),
  142|             "rr_trained": float(s_rrt),
  143|         }
  144|         idx = ts_to_idx.get(ts)
  145|         if idx is not None:
  146|             for h in HORIZONS:
  147|                 j = idx + h
  148|                 row[f"fwd_ret_h{h}"] = (
  149|                     float(close[j] / close[idx] - 1.0) if j < len(close) else np.nan
  150|                 )
  151|         comps.append(row)
  152| 
  153|     df = pd.DataFrame(comps)
  154|     repro = max(abs(df["fused_base_live_rr"] - df["base_final_score"]))
  155|     print(f"aligned bars: {len(df)}")
  156|     print(f"reproduce base final_score: max|fused_base_live_rr - base_final_score| = {repro:.2e}")
  157| 
  158|     result = {
  159|         "baseline_run": "20260914T072116Z",
  160|         "rr_trained_run": "20260914T093317Z",
  161|         "weights_used": w,
  162|         "n_aligned": int(len(df)),
  163|         "distribution": {
  164|             "live_rr_fused": _moments(df["fused_base_live_rr"].to_numpy()),
  165|             "rr_trained_fused": _moments(df["fused_rr_trained"].to_numpy()),
  166|             "rr_live_polarity": _moments(df["rr_live_polarity"].to_numpy()),
  167|             "rr_trained": _moments(df["rr_trained"].to_numpy()),
  168|         },
  169|         "rr_pair": {
  170|             "pearson": _pearson(df["rr_live_polarity"].to_numpy(),
  171|                                 df["rr_trained"].to_numpy()),
  172|             "spearman": _spearman(df["rr_live_polarity"].to_numpy(),
  173|                                   df["rr_trained"].to_numpy()),
  174|         },
  175|         "fused_pair": {
  176|             "pearson": _pearson(df["fused_base_live_rr"].to_numpy(),
  177|                                 df["fused_rr_trained"].to_numpy()),
  178|             "spearman": _spearman(df["fused_base_live_rr"].to_numpy(),
  179|                                   df["fused_rr_trained"].to_numpy()),
  180|         },
  181|     }
  182| 
  183| 
  184|     # Discrimination vs forward-return direction labels.
  185|     disc = {}
  186|     for h in HORIZONS:
  187|         col = f"fwd_ret_h{h}"
  188|         sub = df.dropna(subset=[col])
  189|         y = sub[col].to_numpy()
  190|         f_live = sub["fused_base_live_rr"].to_numpy()
  191|         f_rrt = sub["fused_rr_trained"].to_numpy()
  192|         disc[f"h{h}"] = {
  193|             "n": int(len(sub)),
  194|             "up_frac": float((y > 0).mean()),
  195|             "live_rr_fused": {
  196|                 "auroc": _auroc(f_live, y),
  197|                 "spearman": _spearman(f_live, y),
  198|             },
  199|             "rr_trained_fused": {
  200|                 "auroc": _auroc(f_rrt, y),
  201|                 "spearman": _spearman(f_rrt, y),
  202|             },
  203|         }
  204|     result["discrimination"] = disc
  205| 
  206|     ts_s = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  207|     json_out = out_dir / f"ab_rr_slot_XAUUSD_{ts_s}.json"
  208|     json_out.write_text(json.dumps(result, indent=2), encoding="utf-8")
  209|     aligned_out = out_dir / f"ab_rr_slot_aligned_XAUUSD_{ts_s}.jsonl"
  210|     with aligned_out.open("w", encoding="utf-8") as fh:
  211|         for _, r in df.iterrows():
  212|             d = r.to_dict()
  213|             clean = {
  214|                 k: (None if isinstance(v, float) and np.isnan(v) else v)
  215|                 for k, v in d.items()
  216|             }
  217|             fh.write(json.dumps(clean, default=float) + "\n")
  218| 
  219|     print("\n=== rr-slot A/B ===")
  220|     for k, m in result["distribution"].items():
  221|         print(f"{k:22s} mean={m['mean']:.4f} p50={m['p50']:.4f} "
  222|               f"std={m['std']:.4f} range=[{m['min']:.4f},{m['max']:.4f}]")
  223|     print(f"\nrr_pair    pearson={result['rr_pair']['pearson']:.4f} "
  224|           f"spearman={result['rr_pair']['spearman']:.4f}")
  225|     print(f"fused_pair pearson={result['fused_pair']['pearson']:.4f} "
  226|           f"spearman={result['fused_pair']['spearman']:.4f}")
  227|     for h, d in disc.items():
  228|         a_live = d["live_rr_fused"]["auroc"]
  229|         a_rrt = d["rr_trained_fused"]["auroc"]
  230|         s_live = d["live_rr_fused"]["spearman"]
  231|         s_rrt = d["rr_trained_fused"]["spearman"]
  232|         print(f"\nh{h} (n={d['n']}, up_frac={d['up_frac']:.3f})")
  233|         print(f"    live_rr fused:     auroc={a_live if a_live is None else round(a_live,4)} "
  234|               f"spearman={s_live if s_live is None else round(s_live,4)}")
  235|         print(f"    rr_trained fused:  auroc={a_rrt if a_rrt is None else round(a_rrt,4)} "
  236|               f"spearman={s_rrt if s_rrt is None else round(s_rrt,4)}")
  237| 
  238|     print(f"\nwrote {json_out}")
  239|     print(f"wrote {aligned_out}")
  240|     return 0

### scripts.research.ab_rr_slot_xauusd:_load_jsonl  (scripts/research/ab_rr_slot_xauusd.py:46-53)
   46| def _load_jsonl(path: Path) -> list[dict]:
   47|     rows = []
   48|     with path.open("r", encoding="utf-8") as fh:
   49|         for line in fh:
   50|             line = line.strip()
   51|             if line:
   52|                 rows.append(json.loads(line))
   53|     return rows

### scripts.research.ab_rr_slot_xauusd:_moments  (scripts/research/ab_rr_slot_xauusd.py:56-64)
   56| def _moments(x: np.ndarray) -> dict:
   57|     return {
   58|         "n": int(len(x)),
   59|         "mean": float(np.mean(x)),
   60|         "p50": float(np.median(x)),
   61|         "std": float(np.std(x)),
   62|         "min": float(np.min(x)),
   63|         "max": float(np.max(x)),
   64|     }

### scripts.research.ab_rr_slot_xauusd:_auroc  (scripts/research/ab_rr_slot_xauusd.py:79-84)
   79| def _auroc(score: np.ndarray, y: np.ndarray) -> float | None:
   80|     mask = y != 0  # drop exact ties for a clean binary split
   81|     s, t = score[mask], (y[mask] > 0).astype(int)
   82|     if len(np.unique(t)) < 2:
   83|         return None
   84|     return float(roc_auc_score(t, s))
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _pearson, _spearman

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


============================== PACKET D-0378 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0378 (tier D) - root scripts.research.analyze_clean_labels_tn_env:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_columns -> _to_float -> stage1 -> _quantiles -> _hist -> _spearman -> stage2
- Called from: scripts.research.analyze_clean_labels_tn_env:stage4

CODE (only these functions are under review; STUBS are context only)
### scripts.research.analyze_clean_labels_tn_env:main  (scripts/research/analyze_clean_labels_tn_env.py:938-1040)
  938| def main(argv=None) -> int:
  939|     ap = argparse.ArgumentParser(description=__doc__)
  940|     ap.add_argument(
  941|         "--dataset",
  942|         default=None,
  943|         help="path to clean_labels.jsonl (default: BNBUSDT LATEST pointer)",
  944|     )
  945|     ap.add_argument("--out-dir", default=None)
  946|     args = ap.parse_args(argv)
  947| 
  948|     if args.dataset:
  949|         dataset = Path(args.dataset)
  950|         if not dataset.is_absolute():
  951|             dataset = ROOT / dataset
  952|     else:
  953|         pointer = ROOT / "results" / "clean_labels" / "BNBUSDT" / "LATEST" / "pointer.json"
  954|         p = json.loads(pointer.read_text(encoding="utf-8"))
  955|         dataset = Path(p["paths"]["dataset"])
  956| 
  957|     if not dataset.is_file():
  958|         print(f"ERROR: dataset not found: {dataset}")
  959|         return 2
  960| 
  961|     run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  962|     out_dir = (
  963|         Path(args.out_dir)
  964|         if args.out_dir
  965|         else dataset.parent / f"analysis_{run_id}"
  966|     )
  967|     if not out_dir.is_absolute():
  968|         out_dir = ROOT / out_dir
  969|     out_dir.mkdir(parents=True, exist_ok=True)
  970| 
  971|     print(f"[analyze] loading {dataset}")
  972|     cols = load_columns(dataset)
  973|     n = int(cols["_n"][0])
  974|     print(f"[analyze] n={n} stage1…")
  975|     s1 = stage1(cols)
  976|     print("[analyze] stage2…")
  977|     s2 = stage2(cols)
  978|     print("[analyze] stage3…")
  979|     s3 = stage3()
  980|     print("[analyze] stage4…")
  981|     s4 = stage4(cols)
  982|     print("[analyze] stage5…")
  983|     s5 = stage5(s1, s2, s3, s4)
  984| 
  985|     meta = {
  986|         "created_utc": datetime.now(timezone.utc).isoformat(),
  987|         "dataset": str(dataset),
  988|         "n_rows": n,
  989|         "out_dir": str(out_dir),
  990|     }
  991|     (out_dir / "stage1_inventory.json").write_text(
  992|         json.dumps(s1, indent=2), encoding="utf-8"
  993|     )
  994|     (out_dir / "stage2_redundancy.json").write_text(
  995|         json.dumps(s2, indent=2), encoding="utf-8"
  996|     )
  997|     (out_dir / "stage3_grouping.json").write_text(
  998|         json.dumps(s3, indent=2), encoding="utf-8"
  999|     )
 1000|     (out_dir / "stage4_predictability.json").write_text(
 1001|         json.dumps(s4, indent=2), encoding="utf-8"
 1002|     )
 1003|     (out_dir / "stage5_architecture.json").write_text(
 1004|         json.dumps(s5, indent=2), encoding="utf-8"
 1005|     )
 1006|     # correlation CSV
 1007|     names = s1["correlation"]["names"]
 1008|     mat = s1["correlation"]["spearman"]
 1009|     with (out_dir / "label_correlation_spearman.csv").open("w", encoding="utf-8") as fh:
 1010|         fh.write("," + ",".join(names) + "\n")
 1011|         for i, name in enumerate(names):
 1012|             fh.write(name + "," + ",".join(str(x) for x in mat[i]) + "\n")
 1013| 
 1014|     report = render_report(s1, s2, s3, s4, s5, meta)
 1015|     report_path = out_dir / "report.md"
 1016|     report_path.write_text(report, encoding="utf-8")
 1017| 
 1018|     # durable docs copy
 1019|     docs_path = ROOT / "docs" / "analysis" / "clean-label-intelligence-analysis-BNBUSDT.LATEST.md"
 1020|     docs_path.parent.mkdir(parents=True, exist_ok=True)
 1021|     docs_path.write_text(report, encoding="utf-8")
 1022|     (ROOT / "docs" / "analysis" / "clean-label-intelligence-analysis-BNBUSDT.LATEST.json").write_text(
 1023|         json.dumps(
 1024|             {"meta": meta, "stage5": s5, "stage4_summary": {
 1025|                 t: {
 1026|                     "learnability_tag": s4["per_target"][t]["learnability_tag"],
 1027|                     "max_abs_feature_spearman": s4["per_target"][t]["max_abs_feature_spearman"],
 1028|                     "best_feature": s4["per_target"][t]["best_feature_spearman"],
 1029|                 }
 1030|                 for t in s4["per_target"]
 1031|             }, "stage2_classification": s2["classification"]},
 1032|             indent=2,
 1033|         ),
 1034|         encoding="utf-8",
 1035|     )
 1036| 
 1037|     print(f"[analyze] envelope_structure={s5['envelope_structure_recommendation']}")
 1038|     print(f"[analyze] wrote {out_dir}")
 1039|     print(f"[analyze] docs {docs_path}")
 1040|     return 0

### scripts.research.analyze_clean_labels_tn_env:load_columns  (scripts/research/analyze_clean_labels_tn_env.py:156-192)
  156| def load_columns(path: Path) -> dict[str, np.ndarray]:
  157|     """Stream JSONL into column arrays (labels + probe features + meta)."""
  158|     cols: dict[str, list] = defaultdict(list)
  159|     feat_idx = {n: i for i, n in enumerate(CANONICAL_FEATURES)}
  160|     probe_set = [f for f in PROBE_FEATS if f in feat_idx]
  161| 
  162|     n = 0
  163|     with path.open(encoding="utf-8") as fh:
  164|         for line in fh:
  165|             line = line.strip()
  166|             if not line:
  167|                 continue
  168|             r = json.loads(line)
  169|             n += 1
  170|             for name in PRIMARY_Y:
  171|                 cols[name].append(_to_float(r.get(name)))
  172|             cols["risk_distance"].append(_to_float(r.get("risk_distance")))
  173|             cols["entry_index"].append(_to_float(r.get("entry_index")))
  174|             side = str(r.get("side", "")).lower()
  175|             cols["side_long"].append(1.0 if side == "long" else 0.0)
  176|             # path outcome one-hot light
  177|             po = str(r.get("path_outcome", ""))
  178|             cols["path_sl"].append(1.0 if po == "SL_HIT" else 0.0)
  179|             cols["path_tp"].append(1.0 if po == "TP_HIT" else 0.0)
  180|             cols["path_timeout"].append(1.0 if po == "TIMEOUT" else 0.0)
  181|             # stream diagnostic
  182|             d = r.get("diagnostics") or {}
  183|             cols["stream_y_tp1"].append(_to_float(d.get("stream_y_tp1")))
  184|             vec = r.get("feature_vector") or []
  185|             for f in probe_set:
  186|                 i = feat_idx[f]
  187|                 cols[f"f_{f}"].append(_to_float(vec[i]) if i < len(vec) else float("nan"))
  188|             # decision_ts for temporal — use entry_index as time order proxy
  189|     out: dict[str, Any] = {k: np.asarray(v, dtype=float) for k, v in cols.items()}
  190|     out["_n"] = np.array([float(n)])
  191|     out["_probe_feats"] = list(probe_set)
  192|     return out

### scripts.research.analyze_clean_labels_tn_env:_to_float  (scripts/research/analyze_clean_labels_tn_env.py:95-105)
   95| def _to_float(x) -> float:
   96|     if x is None:
   97|         return float("nan")
   98|     if x is True:
   99|         return 1.0
  100|     if x is False:
  101|         return 0.0
  102|     try:
  103|         return float(x)
  104|     except (TypeError, ValueError):
  105|         return float("nan")

### scripts.research.analyze_clean_labels_tn_env:stage1  (scripts/research/analyze_clean_labels_tn_env.py:195-268)
  195| def stage1(cols: dict) -> dict[str, Any]:
  196|     n = int(cols["_n"][0])
  197|     inventory = []
  198|     for spec in LABEL_CATALOG:
  199|         name = spec["name"]
  200|         if name not in cols and name not in ("risk_distance",):
  201|             # skip if not loaded
  202|             if name not in cols:
  203|                 continue
  204|         x = cols[name]
  205|         finite = np.isfinite(x)
  206|         n_miss = int((~finite).sum())
  207|         n_ok = int(finite.sum())
  208|         entry: dict[str, Any] = {
  209|             **spec,
  210|             "n": n,
  211|             "n_finite": n_ok,
  212|             "n_missing": n_miss,
  213|             "missing_rate": round(n_miss / n, 6) if n else None,
  214|         }
  215|         if spec["kind"] == "binary":
  216|             # treat nan as missing; rate among finite
  217|             if n_ok:
  218|                 rate = float(np.nanmean(x))
  219|                 entry["positive_rate"] = round(rate, 6)
  220|                 entry["imbalance_ratio_pos_neg"] = (
  221|                     round(rate / (1 - rate), 4) if 0 < rate < 1 else None
  222|                 )
  223|                 entry["class_balance"] = (
  224|                     "severe_imbalance" if rate < 0.05 or rate > 0.95
  225|                     else "moderate_imbalance" if rate < 0.2 or rate > 0.8
  226|                     else "usable"
  227|                 )
  228|         else:
  229|             m = x[finite]
  230|             if m.size:
  231|                 entry["mean"] = round(float(m.mean()), 6)
  232|                 entry["std"] = round(float(m.std()), 6)
  233|                 entry["min"] = round(float(m.min()), 6)
  234|                 entry["max"] = round(float(m.max()), 6)
  235|                 entry["quantiles"] = {k: (round(v, 6) if v is not None else None)
  236|                                       for k, v in _quantiles(x).items()}
  237|                 entry["histogram"] = _hist(x)
  238|                 # zero/near-zero mass
  239|                 entry["frac_zero"] = round(float((np.abs(m) < 1e-12).mean()), 6)
  240|         inventory.append(entry)
  241| 
  242|     # correlation matrix on primary continuous+binary labels
  243|     corr_names = [c for c in PRIMARY_Y if c in cols]
  244|     mat = []
  245|     for a in corr_names:
  246|         row = []
  247|         for b in corr_names:
  248|             row.append(round(_spearman(cols[a], cols[b]), 4))
  249|         mat.append(row)
  250| 
  251|     # high pairs |rho|>=0.7
  252|     high = []
  253|     for i, a in enumerate(corr_names):
  254|         for j, b in enumerate(corr_names):
  255|             if j <= i:
  256|                 continue
  257|             rho = mat[i][j]
  258|             if rho is not None and abs(rho) >= 0.7:
  259|                 high.append({"a": a, "b": b, "spearman": rho})
  260| 
  261|     return {
  262|         "n_rows": n,
  263|         "inventory": inventory,
  264|         "correlation": {"names": corr_names, "spearman": mat, "high_pairs_abs_ge_0.7": high},
  265|         "stream_vs_clean_tp1_agree": float(
  266|             np.nanmean(cols["stream_y_tp1"] == cols["y_tp1"])
  267|         ) if "stream_y_tp1" in cols else None,
  268|     }

### scripts.research.analyze_clean_labels_tn_env:_hist  (scripts/research/analyze_clean_labels_tn_env.py:144-153)
  144| def _hist(x: np.ndarray, bins: int = 20) -> dict[str, Any]:
  145|     m = x[np.isfinite(x)]
  146|     if m.size == 0:
  147|         return {"counts": [], "edges": []}
  148|     # clip extreme for hist readability
  149|     lo, hi = np.percentile(m, [1, 99])
  150|     if lo == hi:
  151|         lo, hi = float(m.min()), float(m.max() + 1e-9)
  152|     counts, edges = np.histogram(np.clip(m, lo, hi), bins=bins)
  153|     return {"counts": counts.tolist(), "edges": edges.tolist(), "clip_lo": float(lo), "clip_hi": float(hi)}

### scripts.research.analyze_clean_labels_tn_env:_spearman  (scripts/research/analyze_clean_labels_tn_env.py:108-121)
  108| def _spearman(a: np.ndarray, b: np.ndarray) -> float:
  109|     """Spearman rho on finite pairs; returns nan if <30 pairs."""
  110|     m = np.isfinite(a) & np.isfinite(b)
  111|     if m.sum() < 30:
  112|         return float("nan")
  113|     aa, bb = a[m], b[m]
  114|     ra = aa.argsort().argsort().astype(float)
  115|     rb = bb.argsort().argsort().astype(float)
  116|     ra -= ra.mean()
  117|     rb -= rb.mean()
  118|     den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
  119|     if den <= 0:
  120|         return float("nan")
  121|     return float((ra * rb).sum() / den)

### scripts.research.analyze_clean_labels_tn_env:stage2  (scripts/research/analyze_clean_labels_tn_env.py:271-447)
  271| def stage2(cols: dict) -> dict[str, Any]:
  272|     """Semantic redundancy: conditional rates and near-deterministic links."""
  273|     n = len(cols["y_tp1"])
  274|     def rate(mask) -> float | None:
  275|         m = mask & np.isfinite(cols["y_tp1"])  # any finite anchor
  276|         if m.sum() == 0:
  277|             return None
  278|         return float(np.nanmean(cols["y_tp1"][m]))  # placeholder unused
  279| 
  280|     def cond_binary(target: str, condition: np.ndarray) -> dict[str, Any]:
  281|         m = condition & np.isfinite(cols[target])
  282|         if m.sum() == 0:
  283|             return {"n": 0, "rate": None}
  284|         return {"n": int(m.sum()), "rate": round(float(cols[target][m].mean()), 6)}
  285| 
  286|     def cond_cont(target: str, condition: np.ndarray) -> dict[str, Any]:
  287|         m = condition & np.isfinite(cols[target])
  288|         if m.sum() == 0:
  289|             return {"n": 0, "mean": None, "q50": None}
  290|         x = cols[target][m]
  291|         return {
  292|             "n": int(m.sum()),
  293|             "mean": round(float(x.mean()), 6),
  294|             "q50": round(float(np.median(x)), 6),
  295|         }
  296| 
  297|     y_tp1 = cols["y_tp1"] == 1
  298|     y_tp2 = cols["y_tp2"] == 1
  299|     y_be = cols["y_survives_be"] == 1
  300|     mfe = cols["y_mfe_r"]
  301|     mae = cols["y_mae_r_heat"]
  302| 
  303|     # MFE terciles
  304|     mfe_ok = np.isfinite(mfe)
  305|     t1, t2 = np.nanpercentile(mfe[mfe_ok], [33.3, 66.7])
  306|     low_mfe = mfe_ok & (mfe <= t1)
  307|     mid_mfe = mfe_ok & (mfe > t1) & (mfe <= t2)
  308|     high_mfe = mfe_ok & (mfe > t2)
  309| 
  310|     # MAE terciles
  311|     mae_ok = np.isfinite(mae)
  312|     a1, a2 = np.nanpercentile(mae[mae_ok], [33.3, 66.7])
  313|     low_mae = mae_ok & (mae <= a1)
  314|     high_mae = mae_ok & (mae > a2)
  315| 
  316|     # time-to-mfe terciles among finite
  317|     ttm = cols["y_time_to_mfe"]
  318|     ttm_ok = np.isfinite(ttm)
  319|     if ttm_ok.sum() > 100:
  320|         u1, u2 = np.nanpercentile(ttm[ttm_ok], [33.3, 66.7])
  321|         fast_mfe = ttm_ok & (ttm <= u1)
  322|         slow_mfe = ttm_ok & (ttm > u2)
  323|     else:
  324|         fast_mfe = slow_mfe = np.zeros(n, dtype=bool)
  325| 
  326|     checks = {
  327|         "P_tp1_given_high_mfe": cond_binary("y_tp1", high_mfe),
  328|         "P_tp1_given_low_mfe": cond_binary("y_tp1", low_mfe),
  329|         "P_tp2_given_high_mfe": cond_binary("y_tp2", high_mfe),
  330|         "P_tp2_given_y_reached_2r_horizon": cond_binary(
  331|             "y_tp2", cols["y_reached_2r_horizon"] == 1
  332|         ),
  333|         "P_survives_be_given_high_mae": cond_binary("y_survives_be", high_mae),
  334|         "P_survives_be_given_low_mae": cond_binary("y_survives_be", low_mae),
  335|         "P_tp2_given_fast_time_to_mfe": cond_binary("y_tp2", fast_mfe),
  336|         "P_tp2_given_slow_time_to_mfe": cond_binary("y_tp2", slow_mfe),
  337|         "P_tp1_given_survives_be": cond_binary("y_tp1", y_be),
  338|         "P_tp2_given_tp1": cond_binary("y_tp2", y_tp1),
  339|         "P_survives_be_given_tp1": cond_binary("y_survives_be", y_tp1),
  340|         "mean_mfe_given_tp1": cond_cont("y_mfe_r", y_tp1),
  341|         "mean_mfe_given_not_tp1": cond_cont("y_mfe_r", ~y_tp1 & np.isfinite(cols["y_tp1"])),
  342|         "mean_mae_given_survives_be": cond_cont("y_mae_r_heat", y_be),
  343|         "mean_mae_given_not_survives": cond_cont(
  344|             "y_mae_r_heat", ~y_be & np.isfinite(cols["y_survives_be"])
  345|         ),
  346|         "mean_holding_given_tp1": cond_cont("y_holding_bars", y_tp1),
  347|         "mean_holding_given_sl": cond_cont("y_holding_bars", cols["path_sl"] == 1),
  348|         # near identity: y_tp2 vs horizon 2R (different SL gating)
  349|         "agree_y_tp2_vs_reached_2r_horizon": float(
  350|             np.nanmean(cols["y_tp2"] == cols["y_reached_2r_horizon"])
  351|         ),
  352|         "agree_y_survives_be_vs_reached_1r_horizon": float(
  353|             np.nanmean(cols["y_survives_be"] == cols["y_reached_1r_horizon"])
  354|         ),
  355|         "spearman_mfe_tp1": round(_spearman(cols["y_mfe_r"], cols["y_tp1"]), 4),
  356|         "spearman_mfe_tp2": round(_spearman(cols["y_mfe_r"], cols["y_tp2"]), 4),
  357|         "spearman_mae_survives_be": round(_spearman(cols["y_mae_r_heat"], cols["y_survives_be"]), 4),
  358|         "spearman_ttm_tp2": round(_spearman(cols["y_time_to_mfe"], cols["y_tp2"]), 4),
  359|         "spearman_holding_mfe": round(_spearman(cols["y_holding_bars"], cols["y_mfe_r"]), 4),
  360|         "spearman_path_mfe_vs_horizon_mfe": round(
  361|             _spearman(cols["path_mfe_r"], cols["y_mfe_r"]), 4
  362|         ),
  363|         "spearman_path_mae_vs_horizon_mae": round(
  364|             _spearman(cols["path_mae_r_heat"], cols["y_mae_r_heat"]), 4
  365|         ),
  366|         "mfe_tercile_cuts": {"t1": float(t1), "t2": float(t2)},
  367|         "mae_tercile_cuts": {"a1": float(a1), "a2": float(a2)},
  368|     }
  369| 
  370|     # Independence classification heuristics
  371|     independent = []
  372|     redundant = []
  373|     related = []
  374| 
  375|     def classify(pair: str, rho: float | None, note: str):
  376|         if rho is None or (isinstance(rho, float) and math.isnan(rho)):
  377|             return
  378|         item = {"pair": pair, "spearman": rho, "note": note}
  379|         if abs(rho) >= 0.85:
  380|             redundant.append(item)
  381|         elif abs(rho) >= 0.5:
  382|             related.append(item)
  383|         else:
  384|             independent.append(item)
  385| 
  386|     classify("y_mfe_r↔y_tp1", checks["spearman_mfe_tp1"], "excursion vs discrete TP1")
  387|     classify("y_mfe_r↔y_tp2", checks["spearman_mfe_tp2"], "excursion vs discrete TP2")
  388|     classify("y_mae_r_heat↔y_survives_be", checks["spearman_mae_survives_be"], "heat vs BE survival")
  389|     classify("y_time_to_mfe↔y_tp2", checks["spearman_ttm_tp2"], "timing vs TP2")
  390|     classify("y_holding_bars↔y_mfe_r", checks["spearman_holding_mfe"], "duration vs MFE")
  391|     classify(
  392|         "path_mfe_r↔y_mfe_r",
  393|         checks["spearman_path_mfe_vs_horizon_mfe"],
  394|         "walk-bounded vs exit-agnostic MFE",
  395|     )
  396|     classify(
  397|         "path_mae↔horizon_mae",
  398|         checks["spearman_path_mae_vs_horizon_mae"],
  399|         "walk-bounded vs exit-agnostic MAE",
  400|     )
  401|     # binary agreements as soft redundancy
  402|     if checks["agree_y_tp2_vs_reached_2r_horizon"] >= 0.9:
  403|         redundant.append({
  404|             "pair": "y_tp2↔y_reached_2r_horizon",
  405|             "agreement": checks["agree_y_tp2_vs_reached_2r_horizon"],
  406|             "note": "near-duplicate if SL rarely truncates before 2R",
  407|         })
  408|     elif checks["agree_y_tp2_vs_reached_2r_horizon"] >= 0.7:
  409|         related.append({
  410|             "pair": "y_tp2↔y_reached_2r_horizon",
  411|             "agreement": checks["agree_y_tp2_vs_reached_2r_horizon"],
  412|             "note": "related; SL-gating differs from pure horizon",
  413|         })
  414|     if checks["agree_y_survives_be_vs_reached_1r_horizon"] >= 0.9:
  415|         redundant.append({
  416|             "pair": "y_survives_be↔y_reached_1r_horizon",
  417|             "agreement": checks["agree_y_survives_be_vs_reached_1r_horizon"],
  418|             "note": "near-duplicate 1R definitions",
  419|         })
  420|     else:
  421|         related.append({
  422|             "pair": "y_survives_be↔y_reached_1r_horizon",
  423|             "agreement": checks["agree_y_survives_be_vs_reached_1r_horizon"],
  424|             "note": "walk MFE@exit vs full-horizon 1R",
  425|         })
  426| 
  427|     # dependency graph edges
  428|     edges = []
  429|     for item in redundant:
  430|         edges.append({"from": item["pair"].split("↔")[0], "to": item["pair"].split("↔")[1],
  431|                       "type": "redundant", **{k: v for k, v in item.items() if k != "pair"}})
  432|     for item in related:
  433|         edges.append({"from": item["pair"].split("↔")[0], "to": item["pair"].split("↔")[1],
  434|                       "type": "related", **{k: v for k, v in item.items() if k != "pair"}})
  435|     for item in independent:
  436|         edges.append({"from": item["pair"].split("↔")[0], "to": item["pair"].split("↔")[1],
  437|                       "type": "independent", **{k: v for k, v in item.items() if k != "pair"}})
  438| 
  439|     return {
  440|         "conditional": checks,
  441|         "classification": {
  442|             "redundant": redundant,
  443|             "related": related,
  444|             "independent": independent,
  445|         },
  446|         "dependency_edges": edges,
  447|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.analyze_clean_labels_tn_env:stage3  scripts/research/analyze_clean_labels_tn_env.py:450  `def stage3() -> dict[str, Any]:`  - Architectural grouping (static + informed by catalog).
- scripts.research.analyze_clean_labels_tn_env:stage4  scripts/research/analyze_clean_labels_tn_env.py:495  `def stage4(cols: dict) -> dict[str, Any]:`  - Predictability probes — association + stability, not full ML authority.
- scripts.research.analyze_clean_labels_tn_env:stage5  scripts/research/analyze_clean_labels_tn_env.py:605  `def stage5(s1: dict, s2: dict, s3: dict, s4: dict) -> dict[str, Any]:`  - Architecture implications driven by evidence.
- scripts.research.analyze_clean_labels_tn_env:render_report  scripts/research/analyze_clean_labels_tn_env.py:739  `def render_report(`
TRIVIAL (omitted, <= 4 lines): _quantiles

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
classify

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


============================== PACKET D-0379 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0379 (tier D) - root scripts.research.analyze_trace_corpus:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> analyze -> _feature_stats -> _stats -> _markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.analyze_trace_corpus:main  (scripts/research/analyze_trace_corpus.py:126-153)
  126| def main() -> int:
  127|     if not CORPUS.exists():
  128|         safe_print(f"No corpus at {CORPUS} — run build_trace_corpus.py first.")
  129|         return 1
  130|     df = pd.read_json(CORPUS, lines=True)
  131|     rep = analyze(df)
  132| 
  133|     CORPUS_DIR.mkdir(parents=True, exist_ok=True)
  134|     (CORPUS_DIR / "distributions.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
  135|     (CORPUS_DIR / "DISTRIBUTIONS.md").write_text(_markdown(rep), encoding="utf-8")
  136| 
  137|     manifest = build_manifest(
  138|         command="python scripts/research/analyze_trace_corpus.py",
  139|         argv=sys.argv,
  140|         validation_lens="trace_corpus_descriptive",
  141|         exit_model="intrabar_fixed", cost_model_bps=0,
  142|         label_source="forward_walk_intrabar_fixed",
  143|         instruments=["XAUUSD"], timeframe="M15",
  144|         data_source="local_csv_mt5", network="none", dry_run=True,
  145|         intended_work_item_id="WI-005",
  146|     )
  147|     write_run(RUNS_DIR / manifest["run_id"], manifest,
  148|               {"descriptive_only": True, "non_promotable": True, "n_traces": rep["n_traces"],
  149|                "outcome_counts": rep["outcome_counts"], "note": _BANNER})
  150| 
  151|     safe_print(f"Analyzed {rep['n_traces']} traces -> {CORPUS_DIR / 'DISTRIBUTIONS.md'}")
  152|     safe_print(_BANNER)
  153|     return 0

### scripts.research.analyze_trace_corpus:analyze  (scripts/research/analyze_trace_corpus.py:52-88)
   52| def analyze(df: pd.DataFrame) -> dict:
   53|     out: dict = {"banner": _BANNER, "n_traces": int(len(df)),
   54|                  "families": sorted(df["family"].unique().tolist()),
   55|                  "outcome_counts": {k: int(v) for k, v in df["outcome"].value_counts().items()}}
   56| 
   57|     # per-feature distributions: overall + by outcome
   58|     out["overall"] = _feature_stats(df)
   59|     out["by_outcome"] = {oc: _feature_stats(g) for oc, g in df.groupby("outcome")}
   60| 
   61|     # loser timing terciles (among SL_HIT, by survival duration)
   62|     losers = df[df["outcome"] == "SL_HIT"].copy()
   63|     out["loser_timing"] = {}
   64|     if len(losers) >= 6:
   65|         losers["_dur_bucket"] = pd.qcut(losers["duration_candles"].rank(method="first"),
   66|                                         3, labels=["fast", "mid", "slow"])
   67|         out["loser_timing"] = {str(b): _feature_stats(g) for b, g in losers.groupby("_dur_bucket")}
   68|         # near-miss: SL_HIT whose MFE reached the top quartile of loser MFE
   69|         thr = float(losers["mfe"].quantile(0.75))
   70|         near = losers[losers["mfe"] >= thr]
   71|         out["near_miss_sl"] = {"mfe_p75_threshold": round(thr, 6), "n": int(len(near)),
   72|                                "features": _feature_stats(near)}
   73| 
   74|     # MFE terciles (all trades)
   75|     d = df.copy()
   76|     out["mfe_segments"] = {}
   77|     if len(d) >= 6:
   78|         d["_mfe_bucket"] = pd.qcut(d["mfe"].rank(method="first"), 3, labels=["low", "mid", "high"])
   79|         out["mfe_segments"] = {str(b): _feature_stats(g) for b, g in d.groupby("_mfe_bucket")}
   80| 
   81|     # family comparison — per-feature mean per family (spine n=1 flagged non-comparable)
   82|     fam_means: dict = {}
   83|     for fam, g in df.groupby("family"):
   84|         fam_means[fam] = {"n": int(len(g)),
   85|                           "comparable": bool(len(g) >= 30),
   86|                           "feature_mean": {n: _stats(g[f"feature_{n}"]).get("mean") for n in CANONICAL_FEATURES}}
   87|     out["family_comparison"] = fam_means
   88|     return out

### scripts.research.analyze_trace_corpus:_stats  (scripts/research/analyze_trace_corpus.py:36-45)
   36| def _stats(s: pd.Series) -> dict:
   37|     s = pd.to_numeric(s, errors="coerce").dropna()
   38|     if s.empty:
   39|         return {"n_valid": 0}
   40|     return {
   41|         "n_valid": int(s.size), "mean": round(float(s.mean()), 6), "std": round(float(s.std()), 6),
   42|         "p10": round(float(s.quantile(0.10)), 6), "p25": round(float(s.quantile(0.25)), 6),
   43|         "p50": round(float(s.quantile(0.50)), 6), "p75": round(float(s.quantile(0.75)), 6),
   44|         "p90": round(float(s.quantile(0.90)), 6),
   45|     }

### scripts.research.analyze_trace_corpus:_markdown  (scripts/research/analyze_trace_corpus.py:91-123)
   91| def _markdown(rep: dict) -> str:
   92|     L = ["# XAUUSD Mathematical Trace Corpus — Descriptive Distributions", "",
   93|          f"> {rep['banner']}", "",
   94|          f"Traces: **{rep['n_traces']}** · families: {rep['families']} · outcomes: {rep['outcome_counts']}",
   95|          "", "## Per-feature mean by outcome (SL_HIT vs TP_HIT vs TIMEOUT)", "",
   96|          "| Feature | SL_HIT | TP_HIT | TIMEOUT | overall |", "|---|--:|--:|--:|--:|"]
   97| 
   98|     def _m(block, feat):
   99|         v = block.get(feat, {}).get("mean")
  100|         return "—" if v is None else f"{v:.4f}"
  101| 
  102|     for n in CANONICAL_FEATURES:
  103|         L.append(f"| {n} | {_m(rep['by_outcome'].get('SL_HIT', {}), n)} "
  104|                  f"| {_m(rep['by_outcome'].get('TP_HIT', {}), n)} "
  105|                  f"| {_m(rep['by_outcome'].get('TIMEOUT', {}), n)} "
  106|                  f"| {_m(rep['overall'], n)} |")
  107| 
  108|     L += ["", "## Family comparison (per-feature mean; spine n=1 non-comparable)", "",
  109|           "| Feature | " + " | ".join(f"{f} (n={d['n']})" for f, d in rep["family_comparison"].items()) + " |",
  110|           "|---|" + "|".join(["--:"] * len(rep["family_comparison"])) + "|"]
  111|     for n in CANONICAL_FEATURES:
  112|         cells = []
  113|         for _f, d in rep["family_comparison"].items():
  114|             v = d["feature_mean"].get(n)
  115|             cells.append("—" if v is None else f"{v:.4f}")
  116|         L.append(f"| {n} | " + " | ".join(cells) + " |")
  117| 
  118|     if rep.get("near_miss_sl"):
  119|         nm = rep["near_miss_sl"]
  120|         L += ["", f"## Near-miss losers (SL_HIT, MFE ≥ p75={nm['mfe_p75_threshold']:.4f}; n={nm['n']})",
  121|               "", "Structures that ran favorably before stopping out — descriptive only.", ""]
  122|     L += ["", f"> {rep['banner']}", ""]
  123|     return "\n".join(L)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
TRIVIAL (omitted, <= 4 lines): _feature_stats

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2]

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


============================== PACKET D-0382 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0382 (tier D) - root scripts.research.bitnet_shadow_diagnostic:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> diagnose -> _stats -> _rr
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-055: Enabling the EXISTING BitNet gate does NOT improve the CRT spine — book expectancy degrades or is inert; enablement stays unjustified (§6.5)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.bitnet_shadow_diagnostic:main  (scripts/research/bitnet_shadow_diagnostic.py:121-179)
  121| def main(argv=None) -> int:
  122|     ap = argparse.ArgumentParser(description="BitNet existing-model shadow diagnostic (gate ON vs OFF).")
  123|     ap.add_argument("--instruments", nargs="*", default=DEFAULT_INSTRUMENTS)
  124|     ap.add_argument("--out", default="results/bitnet/shadow_diagnostic.json")
  125|     args = ap.parse_args(argv)
  126| 
  127|     results = []
  128|     pooled_off, pooled_on = [], []
  129|     for inst in args.instruments:
  130|         print(f"[RUN] {inst}: OFF spine + ON spine (BitNet gate) ...", flush=True)
  131|         r = diagnose(inst)
  132|         results.append(r)
  133|         print(
  134|             f"  {inst}: n_off={r['n_off']} n_on={r['n_on']} "
  135|             f"removed={r['n_removed_by_bitnet']} added={r['n_added_by_divergence']} "
  136|             f"| E_off={r['off_book']['expectancy_rr']} E_on={r['on_book']['expectancy_rr']} "
  137|             f"delta={r['book_delta_expectancy']} | {r['verdict']}",
  138|             flush=True,
  139|         )
  140|         # pooled book lists (sources are in-process cached from diagnose())
  141|         off = ProductionSpineSource(config_path=OFF_CONFIG).entries(inst)
  142|         on = ProductionSpineSource(config_path=ON_CONFIG).entries(inst)
  143|         pooled_off.extend(off.values())
  144|         pooled_on.extend(on.values())
  145| 
  146|     s_pool_off, s_pool_on = _stats(pooled_off), _stats(pooled_on)
  147|     pool_delta = None
  148|     if s_pool_off["expectancy_rr"] is not None and s_pool_on["expectancy_rr"] is not None:
  149|         pool_delta = round(s_pool_on["expectancy_rr"] - s_pool_off["expectancy_rr"], 4)
  150|     pooled = {"off_book": s_pool_off, "on_book": s_pool_on, "book_delta_expectancy": pool_delta}
  151| 
  152|     total_off = sum(r["n_off"] for r in results)
  153|     total_on = sum(r["n_on"] for r in results)
  154|     total_removed = sum(r["n_removed_by_bitnet"] for r in results)
  155|     total_added = sum(r["n_added_by_divergence"] for r in results)
  156| 
  157|     report = {
  158|         "kind": "bitnet_existing_model_shadow_diagnostic",
  159|         "off_config": OFF_CONFIG, "on_config": ON_CONFIG,
  160|         "model_artifact": "model.json (legacy_6input, F-050 skewed serve-math)",
  161|         "scope": "research-authority-only; no promotion; use_bitnet stays false on active",
  162|         "note": "Entry sets are NOT nested: a BitNet reject resets the CRT state machine, so gate-ON "
  163|                 "is a divergent trajectory (removed != added). Compare at the BOOK level (off vs on).",
  164|         "per_instrument": results,
  165|         "pooled": pooled,
  166|         "totals": {"n_off": total_off, "n_on": total_on,
  167|                    "n_removed_by_bitnet": total_removed, "n_added_by_divergence": total_added},
  168|     }
  169|     out = Path(args.out)
  170|     out.parent.mkdir(parents=True, exist_ok=True)
  171|     out.write_text(json.dumps(report, indent=2), encoding="utf-8")
  172| 
  173|     print("\n===== POOLED (book-level A/B) =====")
  174|     print(f"  spine entries: OFF={total_off}  ON={total_on}  (removed={total_removed}, added={total_added})")
  175|     print(f"  E_off : {s_pool_off['expectancy_rr']}  (PF {s_pool_off['profit_factor']}, WR {s_pool_off['win_rate']}, n {s_pool_off['n']})")
  176|     print(f"  E_on  : {s_pool_on['expectancy_rr']}  (PF {s_pool_on['profit_factor']}, WR {s_pool_on['win_rate']}, n {s_pool_on['n']})")
  177|     print(f"  book delta expectancy (on - off): {pool_delta}")
  178|     print(f"\n[OK] wrote {out}")
  179|     return 0

### scripts.research.bitnet_shadow_diagnostic:diagnose  (scripts/research/bitnet_shadow_diagnostic.py:71-118)
   71| def diagnose(instrument: str) -> dict:
   72|     off_src = ProductionSpineSource(config_path=OFF_CONFIG)
   73|     on_src = ProductionSpineSource(config_path=ON_CONFIG)
   74| 
   75|     off = off_src.entries(instrument)   # {research_index: SpineEntry}
   76|     on = on_src.entries(instrument)
   77| 
   78|     off_keys, on_keys = set(off), set(on)
   79|     kept_keys = off_keys & on_keys
   80|     removed_keys = off_keys - on_keys     # in OFF, gone in ON (BitNet rejected -> trajectory diverged)
   81|     added_keys = on_keys - off_keys       # NOT nested: a reset after a reject can form a new setup
   82| 
   83|     off_book = [off[k] for k in sorted(off_keys)]
   84|     on_book = [on[k] for k in sorted(on_keys)]
   85|     removed = [off[k] for k in sorted(removed_keys)]
   86|     added = [on[k] for k in sorted(added_keys)]
   87| 
   88|     s_off, s_on = _stats(off_book), _stats(on_book)     # the HONEST book-level A/B
   89|     s_removed, s_added = _stats(removed), _stats(added)
   90| 
   91|     # Book-level economic delta: does turning the gate ON improve realized expectancy?
   92|     book_delta = None
   93|     if s_off["expectancy_rr"] is not None and s_on["expectancy_rr"] is not None:
   94|         book_delta = round(s_on["expectancy_rr"] - s_off["expectancy_rr"], 4)
   95| 
   96|     # Verdict on the ECONOMIC effect of enabling the gate (§6.5 Authority Ladder).
   97|     if not removed_keys and not added_keys:
   98|         verdict = "INERT"                       # gate rejected nothing that mattered
   99|     elif book_delta is None:
  100|         verdict = "UNDETERMINED"
  101|     elif book_delta > 1e-9:
  102|         verdict = "HELPFUL"                     # ON book expectancy higher
  103|     elif book_delta < -1e-9:
  104|         verdict = "HARMFUL"                     # ON book expectancy lower
  105|     else:
  106|         verdict = "NEUTRAL"
  107| 
  108|     return {
  109|         "instrument": instrument,
  110|         "n_off": len(off), "n_on": len(on),
  111|         "n_removed_by_bitnet": len(removed_keys), "n_added_by_divergence": len(added_keys),
  112|         "removed_research_indices": sorted(removed_keys),
  113|         "added_research_indices": sorted(added_keys),
  114|         "off_book": s_off, "on_book": s_on,
  115|         "removed": s_removed, "added": s_added,
  116|         "book_delta_expectancy": book_delta,
  117|         "verdict": verdict,
  118|     }

### scripts.research.bitnet_shadow_diagnostic:_stats  (scripts/research/bitnet_shadow_diagnostic.py:52-68)
   52| def _stats(entries: list[SpineEntry]) -> dict:
   53|     n = len(entries)
   54|     if n == 0:
   55|         return {"n": 0, "expectancy_rr": None, "win_rate": None, "profit_factor": None}
   56|     rrs = [_rr(e) for e in entries]
   57|     wins = [r for r in rrs if r > 0]
   58|     losses = [r for r in rrs if r < 0]
   59|     gross_win = sum(wins)
   60|     gross_loss = abs(sum(losses))
   61|     pf = (gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
   62|     return {
   63|         "n": n,
   64|         "expectancy_rr": round(sum(rrs) / n, 4),
   65|         "win_rate": round(len(wins) / n, 4),
   66|         "profit_factor": (round(pf, 4) if pf != float("inf") else "inf"),
   67|         "sum_rr": round(sum(rrs), 4),
   68|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`
TRIVIAL (omitted, <= 4 lines): _rr

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4]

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


============================== PACKET D-0385 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0385 (tier D) - root scripts.research.bnbusdt_conditional_edge:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> _atr_quartile_fn -> _bucket_cuts -> _net -> _seed -> _bh_qvalues -> _year_breakdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.bnbusdt_conditional_edge:main  (scripts/research/bnbusdt_conditional_edge.py:99-186)
   99| def main() -> int:
  100|     ctrl = _load(_ROOT / "results/research/_controls/bnbusdt/random_uniform/trades.jsonl")
  101|     atr_fn = _atr_quartile_fn(ctrl)
  102| 
  103|     all_tests = []
  104|     survivor_rows = {}   # id -> hyp rows (for year_breakdown)
  105|     for hyp in _HYPS:
  106|         hrecs = _load(_ROOT / f"results/research/bnbusdt/{hyp}/trades.jsonl")
  107|         for cut_name, key_fn in _bucket_cuts(hrecs, atr_fn):
  108|             values = sorted({key_fn(r) for r in hrecs}, key=str)
  109|             for v in values:
  110|                 hb = [r for r in hrecs if key_fn(r) == v]
  111|                 cb = [r for r in ctrl if key_fn(r) == v]
  112|                 if min(len(hb), len(cb)) < _MIN_N:
  113|                     continue
  114|                 hr, cr = _net(hb), _net(cb)
  115|                 eh, ec = statistics.mean(hr), statistics.mean(cr)
  116|                 delta = eh - ec
  117|                 # two-sided p via the observed-direction one-sided permutation (reused fn).
  118|                 if delta >= 0:
  119|                     p_one = permutation_p_value(hr, cr, _N_PERM, _seed(hyp, cut_name, v))
  120|                 else:
  121|                     p_one = permutation_p_value(cr, hr, _N_PERM, _seed(hyp, cut_name, v))
  122|                 p_two = min(1.0, 2 * p_one)
  123|                 pooled_sd = statistics.pstdev(hr + cr) or 1.0
  124|                 all_tests.append({
  125|                     "behavior": hyp, "bucket_name": cut_name, "bucket_value": str(v),
  126|                     "n_hypothesis": len(hb), "n_control": len(cb),
  127|                     "expectancy_hypothesis": round(eh, 4), "expectancy_control": round(ec, 4),
  128|                     "delta_expectancy": round(delta, 4),
  129|                     "effect_size_r": round(delta / pooled_sd, 4),
  130|                     "p_raw": round(p_two, 6),
  131|                     "power_warning": min(len(hb), len(cb)) < _POWER_N,
  132|                 })
  133|                 survivor_rows[(hyp, cut_name, str(v))] = hb
  134| 
  135|     qs = _bh_qvalues([t["p_raw"] for t in all_tests])
  136|     for t, q in zip(all_tests, qs):
  137|         t["bh_q"] = q
  138| 
  139|     pos, neg = [], []
  140|     for t in all_tests:
  141|         if t["bh_q"] < _Q and t["delta_expectancy"] > _DELTA:
  142|             t2 = dict(t, year_breakdown=_year_breakdown(
  143|                 survivor_rows[(t["behavior"], t["bucket_name"], t["bucket_value"])]))
  144|             pos.append(t2)
  145|         elif t["bh_q"] < _Q and t["delta_expectancy"] < -_DELTA:
  146|             t2 = dict(t, year_breakdown=_year_breakdown(
  147|                 survivor_rows[(t["behavior"], t["bucket_name"], t["bucket_value"])]))
  148|             neg.append(t2)
  149| 
  150|     by_delta = sorted(all_tests, key=lambda t: t["delta_expectancy"])
  151|     report = {
  152|         "metadata": {
  153|             "instrument": "BNBUSDT", "control": "random_uniform",
  154|             "min_n": _MIN_N, "power_n": _POWER_N, "n_permutations": _N_PERM,
  155|             "bh_alpha": _Q, "effect_size_floor_r": _DELTA,
  156|             "axis": "realized_net_expectancy", "note": "opportunity-profile metrics NOT used",
  157|         },
  158|         "all_tests": all_tests,
  159|         "bh_survivors": pos,
  160|         "negative_survivors": neg,
  161|         "largest_positive_deltas": by_delta[-10:][::-1],
  162|         "largest_negative_deltas": by_delta[:10],
  163|         "summary": {
  164|             "number_of_tests": len(all_tests),
  165|             "number_of_bh_survivors": len(pos),
  166|             "number_of_negative_survivors": len(neg),
  167|             "aggregate_world_A_survived_conditionally": len(pos) == 0,
  168|             "reminder": "Any survivor is a PRE-REGISTERED OOS CANDIDATE, not evidence of an edge.",
  169|         },
  170|     }
  171|     out = _ROOT / "results/research/bnbusdt_conditional_edge.json"
  172|     out.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  173| 
  174|     s = report["summary"]
  175|     safe_print(f"  tests={s['number_of_tests']}  bh_survivors={s['number_of_bh_survivors']}  "
  176|                f"negative_survivors={s['number_of_negative_survivors']}  "
  177|                f"conditional_world_A={s['aggregate_world_A_survived_conditionally']}")
  178|     for t in pos:
  179|         safe_print(f"  [+SURVIVOR] {t['behavior']} {t['bucket_name']}={t['bucket_value']} "
  180|                    f"dE={t['delta_expectancy']:+.3f} q={t['bh_q']:.4f} "
  181|                    f"(power_warning={t['power_warning']})")
  182|     for t in neg:
  183|         safe_print(f"  [-SURVIVOR] {t['behavior']} {t['bucket_name']}={t['bucket_value']} "
  184|                    f"dE={t['delta_expectancy']:+.3f} q={t['bh_q']:.4f}")
  185|     safe_print(f"\n  report -> {out}")
  186|     return 0

### scripts.research.bnbusdt_conditional_edge:_atr_quartile_fn  (scripts/research/bnbusdt_conditional_edge.py:51-57)
   51| def _atr_quartile_fn(control: list[dict]):
   52|     atrs = sorted(r["atr"] for r in control)
   53|     q = [atrs[int(len(atrs) * f)] for f in (0.25, 0.5, 0.75)]
   54|     def fn(r):
   55|         a = r["atr"]
   56|         return "Q1" if a <= q[0] else "Q2" if a <= q[1] else "Q3" if a <= q[2] else "Q4"
   57|     return fn

### scripts.research.bnbusdt_conditional_edge:_bucket_cuts  (scripts/research/bnbusdt_conditional_edge.py:82-88)
   82| def _bucket_cuts(records, atr_fn):
   83|     yield "direction", lambda r: r["direction"]
   84|     yield "atr_quartile", atr_fn
   85|     yield "hour", lambda r: r["hour"]
   86|     yield "day_of_week", lambda r: r["dow"]
   87|     yield "month", lambda r: r["month"]
   88|     yield "trend_proxy", _trend

### scripts.research.bnbusdt_conditional_edge:_bh_qvalues  (scripts/research/bnbusdt_conditional_edge.py:65-75)
   65| def _bh_qvalues(pvals: list[float]) -> list[float]:
   66|     """Benjamini-Hochberg q-values (monotone), aligned to the input order."""
   67|     m = len(pvals)
   68|     order = sorted(range(m), key=lambda i: pvals[i])
   69|     q = [0.0] * m
   70|     prev = 1.0
   71|     for rank in range(m, 0, -1):
   72|         i = order[rank - 1]
   73|         prev = min(prev, pvals[i] * m / rank)
   74|         q[i] = round(prev, 6)
   75|     return q

### scripts.research.bnbusdt_conditional_edge:_year_breakdown  (scripts/research/bnbusdt_conditional_edge.py:91-96)
   91| def _year_breakdown(rows) -> dict:
   92|     out = {}
   93|     for y in ("2024", "2025", "2026"):
   94|         yr = [r["rr_net_intrabar"] for r in rows if r["timestamp"][:4] == y]
   95|         out[y] = {"n": len(yr), "expectancy": round(statistics.mean(yr), 4) if yr else None}
   96|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:permutation_p_value  src/research/qualification.py:107  `def permutation_p_value(`  - One-sided two-sample permutation test: P(perm mean-diff >= observed) under the
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _load, _net, _seed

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


============================== PACKET D-0386 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0386 (tier D) - root scripts.research.bnbusdt_forensics:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _write_jsonl
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.bnbusdt_forensics:main  (scripts/research/bnbusdt_forensics.py:42-85)
   42| def main() -> int:
   43|     ap = argparse.ArgumentParser(description="BNBUSDT Layer-6 forensics")
   44|     ap.add_argument("--behaviors", default="expansion_breakout,mean_reversion")
   45|     ap.add_argument("--instrument", default="BNBUSDT")
   46|     ap.add_argument("--csv", default=None)
   47|     ap.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
   48|     ap.add_argument("--out", default=str(_ROOT / "results" / "research"))
   49|     args = ap.parse_args()
   50| 
   51|     # Pin the spine source to the SAME config (so spine.prod_version follows --config).
   52|     import os
   53|     os.environ["RESEARCH_SPINE_CONFIG"] = str(args.config)
   54|     cfg = ResearchConfig.from_file(args.config)
   55|     csv_path = args.csv or str(_ROOT / "data" / f"{args.instrument}_M15.csv")
   56|     out_root = Path(args.out)
   57|     behaviors = [b.strip() for b in args.behaviors.split(",") if b.strip()]
   58| 
   59|     per_behavior_records = {}
   60|     all_records = []
   61|     for behavior in behaviors:
   62|         recs = collect_records(behavior, csv_path, args.instrument, cfg)
   63|         per_behavior_records[behavior] = recs
   64|         all_records.extend(recs)
   65|         bdir = out_root / "bnbusdt" / behavior
   66|         _write_jsonl(bdir / "signals.jsonl", ({k: r[k] for k in _SIGNAL_KEYS} for r in recs))
   67|         _write_jsonl(bdir / "trades.jsonl", recs)
   68|         safe_print(f"  {behavior}: {len(recs)} signals -> {bdir}")
   69| 
   70|     report = build_report(per_behavior_records, cfg)
   71|     (out_root / "bnbusdt_forensics.json").write_text(
   72|         json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
   73|     _write_jsonl(out_root / "bnbusdt_forensics.jsonl", all_records)
   74| 
   75|     safe_print("")
   76|     for behavior in behaviors:
   77|         agg = report["behaviors"][behavior]
   78|         ed = agg["expectancy_decomposition"]
   79|         lm = agg["loss_mechanisms"]
   80|         top = lm[0] if lm else {"name": "n/a", "r_lost_pct": 0.0}
   81|         safe_print(f"  [{behavior}] n={ed.get('n', 0)} E_net={ed.get('expectancy_net', 0):+.4f} "
   82|                    f"WR={ed.get('win_rate', 0):.3f}  top_destroyer={top['name']} "
   83|                    f"({top.get('r_lost_pct', 0)}% of R lost)")
   84|     safe_print(f"\n  report -> {out_root / 'bnbusdt_forensics.json'}")
   85|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.forensics:collect_records  src/research/forensics.py:34  `def collect_records(behavior: str, csv_path: str, instrument: str,`  - Detect signals and dual-model forward-walk each → ordered per-trade records.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.forensics:build_report  src/research/forensics.py:385  `def build_report(behaviors: dict[str, list[dict]], cfg: ResearchConfig) -> dict:`  - Top-level forensic report across behaviors, with provenance.
TRIVIAL (omitted, <= 4 lines): _write_jsonl

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3]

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


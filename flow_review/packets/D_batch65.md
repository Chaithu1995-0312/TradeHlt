EPIC-86 TIER D batch 65 (wave D2): 8 flows, ~1489 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0072 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0072 (tier D) - root scripts.analysis.feature_math_decision_flip_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_probe -> _install_zone_bypass -> _merged_config -> _current_body_ratio_wick -> _build_input -> _approve -> _summarize
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_decision_flip_probe:main  (scripts/analysis/feature_math_decision_flip_probe.py:311-329)
  311| def main() -> int:
  312|     ap = argparse.ArgumentParser(description="Gate-2 Step 7c decision-flip probe (read-only).")
  313|     ap.add_argument("--symbol", default="BNBUSDT")
  314|     ap.add_argument("--limit", type=int, default=0, help="max raw candles (0 = all)")
  315|     args = ap.parse_args()
  316| 
  317|     rep = run_probe(args.symbol, args.limit)
  318|     out = _ROOT / "reports"
  319|     out.mkdir(parents=True, exist_ok=True)
  320|     (out / "feature-math-decision-flip-probe.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
  321|     (out / "feature-math-decision-flip-probe.md").write_text(_to_md(rep), encoding="utf-8")
  322|     ad, fr = rep["adaptive"], rep["frozen"]
  323|     print(f"decision-flip probe → reports/feature-math-decision-flip-probe.{{json,md}}  ({rep['symbol']}, {rep['events']} events)")
  324|     print(f"  ADAPTIVE flip rate {ad['flip_rate']:.3%}  ({ad['flips']} flips: +{ad['canonicalizing_adds_trade']} / -{ad['canonicalizing_removes_trade']})")
  325|     print(f"  conditional (score-gated candles, n={ad['score_gated_candles']}): {ad['conditional_flip_rate']:.3%}")
  326|     print(f"  reasonB histogram: {ad['reasonB_histogram']}")
  327|     print(f"  FROZEN   flip rate {fr['flip_rate']:.3%}  ({fr['flips']} flips)")
  328|     print(f"  approve current {ad['approve_current_A']} vs canonical {ad['approve_canonical_B']}")
  329|     return 0

### scripts.analysis.feature_math_decision_flip_probe:run_probe  (scripts/analysis/feature_math_decision_flip_probe.py:146-192)
  146| def run_probe(symbol: str, limit: int) -> dict:
  147|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
  148|     if not csv.exists():
  149|         raise FileNotFoundError(csv)
  150|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  151|     df = _corpus_load(csv, sequence_check=False).frame()
  152|     if limit:
  153|         df = df.head(limit).copy()
  154|     feat_df, _ = FeaturePipeline(df).run()
  155| 
  156|     _install_zone_bypass()             # zone gate is orthogonal to body_ratio; bypass like backtest
  157|     cfg = _merged_config()
  158|     runner_ref = EngineRunner(cfg)     # ADAPTIVE: advances along canonical (Branch B)
  159|     runner_init = EngineRunner(cfg)    # FROZEN: never advanced (deepcopied per candle)
  160|     ctx = {"instrument": symbol, "timeframe": "M15"}
  161| 
  162|     ev = []            # per-candle records (adaptive)
  163|     for _, r in feat_df.iterrows():
  164|         o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
  165|         canon_br = float(r["body_ratio"]); canon_ws = h - l
  166|         cur_br, cur_ws = _current_body_ratio_wick(o, h, l, c)
  167|         inA = _build_input(r, cur_br, cur_ws)
  168|         inB = _build_input(r, canon_br, canon_ws)
  169| 
  170|         # ADAPTIVE: same evolved state S_t for A and B (probe = deepcopy before ref commits)
  171|         probe = copy.deepcopy(runner_ref)
  172|         resA = probe.run(inA, ctx)
  173|         resB = runner_ref.run(inB, ctx)   # commits → advances S
  174| 
  175|         # FROZEN: both on a never-advanced init copy (fixed default thresholds)
  176|         fa, fb = copy.deepcopy(runner_init), copy.deepcopy(runner_init)
  177|         frA, frB = fa.run(inA, ctx), fb.run(inB, ctx)
  178| 
  179|         ev.append({
  180|             "session": _PIPE_SESSION_STR.get(int(r.get("session", -1)), "unknown"),
  181|             "regime": str((resB or {}).get("regime") or "unknown"),
  182|             "apA": _approve(resA), "apB": _approve(resB),
  183|             "scoreB": float((resB or {}).get("final_score", 0.0) or 0.0),
  184|             "thrB": float((resB or {}).get("threshold_used", 0.0) or 0.0),
  185|             "stageA": str((resA or {}).get("reject_stage") or "?"),
  186|             "stageB": str((resB or {}).get("reject_stage") or "?"),
  187|             "reasonA": str((resA or {}).get("reason") or "?"),
  188|             "reasonB": str((resB or {}).get("reason") or "?"),
  189|             "fr_apA": _approve(frA), "fr_apB": _approve(frB),
  190|         })
  191| 
  192|     return _summarize(symbol, feat_df, ev)

### scripts.analysis.feature_math_decision_flip_probe:_install_zone_bypass  (scripts/analysis/feature_math_decision_flip_probe.py:98-122)
   98| def _install_zone_bypass():
   99|     """Replicate backtest_v2's BACKTEST_BYPASS_ZONE_INVALID in-process (read-only CLASS-level monkeypatch).
  100|     DecisionEngine:129 rejects with 'feature_cluster_similarity_invalid' unless feature_cluster_similarity['valid'] is True, but run()'s
  101|     zone_result never sets that flag → it rejects EVERY candle. That gate is ORTHOGONAL to body_ratio
  102|     (identical for A and B); bypassing it (as the backtest does) lets candles reach the score/p_win/rr/weak
  103|     gates where body_ratio actually acts. CLASS-level (not instance) so deepcopy(runner) probes resolve
  104|     `self` to the COPY's own dynamic-threshold state — instance patching would leak state across the A/B
  105|     isolation via the captured closure."""
  106|     from core.decision_engine import DecisionEngine
  107|     if getattr(DecisionEngine, "_zone_bypassed", False):
  108|         return
  109|     orig = DecisionEngine.evaluate
  110| 
  111|     def patched(self, *args, **kwargs):
  112|         if "feature_cluster_similarity" in kwargs and isinstance(kwargs["feature_cluster_similarity"], dict):
  113|             kwargs["feature_cluster_similarity"] = {**kwargs["feature_cluster_similarity"], "valid": True}
  114|         else:
  115|             a = list(args)
  116|             if len(a) >= 3 and isinstance(a[2], dict):
  117|                 a[2] = {**a[2], "valid": True}
  118|                 args = tuple(a)
  119|         return orig(self, *args, **kwargs)
  120| 
  121|     DecisionEngine.evaluate = patched
  122|     DecisionEngine._zone_bypassed = True

### scripts.analysis.feature_math_decision_flip_probe:_merged_config  (scripts/analysis/feature_math_decision_flip_probe.py:61-70)
   61| def _merged_config() -> dict:
   62|     md = get_prod_metadata()
   63|     merged: dict = {}
   64|     merged.update(md["engine_runner"])
   65|     merged.update(md["decision_engine"])
   66|     merged["fusion_engine"] = md["fusion_engine"]
   67|     merged["ultron_risk_gate"] = md["ultron_risk_gate"]
   68|     merged["execution_planner"] = md["execution_planner"]
   69|     merged["debug_mode"] = False
   70|     return merged

### scripts.analysis.feature_math_decision_flip_probe:_current_body_ratio_wick  (scripts/analysis/feature_math_decision_flip_probe.py:73-78)
   73| def _current_body_ratio_wick(o, h, l, c):
   74|     """Replicate live_engine_hook.py:360-362 exactly (read-only reproduction)."""
   75|     body = abs(c - o)
   76|     tw = max(0.0, (h - l) - body)
   77|     br = body / tw if tw > 1e-8 else 0.0
   78|     return br, tw

### scripts.analysis.feature_math_decision_flip_probe:_build_input  (scripts/analysis/feature_math_decision_flip_probe.py:81-95)
   81| def _build_input(row, body_ratio, wick_size):
   82|     inp = {n: float(row[n]) for n in CANONICAL_FEATURES if n in row.index}
   83|     inp["body_ratio"] = float(body_ratio)
   84|     inp["wick_size"] = float(wick_size)
   85|     inp["close"] = float(row["close"]); inp["high"] = float(row["high"])
   86|     inp["low"] = float(row["low"]); inp["open"] = float(row["open"])
   87|     inp["volume"] = float(row["volume"]); inp["atr"] = float(row["atr"])
   88|     inp["timestamp"] = str(row.get("timestamp", ""))
   89|     inp["session"] = _PIPE_SESSION_STR.get(int(row.get("session", -1)), "london")  # STRING (see note above)
   90|     inp["_data_integrity"] = "real"
   91|     # direction is identical for A/B (body_ratio doesn't set it); derive from trend_bias for realism.
   92|     tb = float(row.get("trend_bias", 0.0))
   93|     d = 1 if tb > 0 else (-1 if tb < 0 else 1)
   94|     inp["direction"] = d; inp["signal_dir"] = d; inp["trade_direction"] = d
   95|     return inp

### scripts.analysis.feature_math_decision_flip_probe:_summarize  (scripts/analysis/feature_math_decision_flip_probe.py:195-276)
  195| def _summarize(symbol, feat_df, ev) -> dict:
  196|     n = len(ev)
  197|     sorted_scores = sorted(e["scoreB"] for e in ev)
  198| 
  199|     def block(apA_key, apB_key, tag):
  200|         flips = [e for e in ev if e[apA_key] != e[apB_key]]
  201|         add = sum(1 for e in flips if e[apB_key] and not e[apA_key])   # canonical executes, current rejects → ADD
  202|         rem = sum(1 for e in flips if e[apA_key] and not e[apB_key])   # current executes, canonical rejects → REMOVE
  203|         return {
  204|             "tag": tag,
  205|             "approve_current_A": sum(1 for e in ev if e[apA_key]),
  206|             "approve_canonical_B": sum(1 for e in ev if e[apB_key]),
  207|             "flips": len(flips), "flip_rate": len(flips) / n if n else 0.0,
  208|             "canonicalizing_adds_trade": add, "canonicalizing_removes_trade": rem,
  209|         }
  210| 
  211|     adaptive = block("apA", "apB", "adaptive")
  212|     frozen = block("fr_apA", "fr_apB", "frozen")
  213| 
  214|     # Conditional denominator: SCORE-GATED candles — those where the decision actually hinged on the
  215|     # fused SCORE (reason ∈ low_score/low_fusion_score/execute), i.e. they passed the body_ratio-INDEPENDENT
  216|     # hard vetoes (zone-hard in-zone, session, engine-completeness, belief, regime/ultron). Body_ratio can
  217|     # ONLY flip a decision within this set. The raw all-candle rate is diluted because the zone-hard gate +
  218|     # session veto reject the vast majority regardless of body_ratio (and this harness evaluates every bar,
  219|     # not just CRT-state-gated setups like the live spine).
  220|     reachable = [e for e in ev
  221|                  if e["reasonB"] in _SCORE_GATED_REASONS or e["reasonA"] in _SCORE_GATED_REASONS]
  222|     ad_flips = [e for e in reachable if e["apA"] != e["apB"]]
  223|     adaptive["score_gated_candles"] = len(reachable)
  224|     adaptive["conditional_flip_rate"] = len(ad_flips) / len(reachable) if reachable else 0.0
  225|     # hard-veto histogram (what absorbs body_ratio) — top reasons on the canonical branch
  226|     _reasons: dict = {}
  227|     for e in ev:
  228|         _reasons[e["reasonB"]] = _reasons.get(e["reasonB"], 0) + 1
  229|     adaptive["reasonB_histogram"] = dict(sorted(_reasons.items(), key=lambda kv: -kv[1])[:8])
  230| 
  231|     # among ADAPTIVE flips: distance-to-threshold + which gate produced the reject
  232|     flips = [e for e in ev if e["apA"] != e["apB"]]
  233|     dist_fusion = [abs(e["scoreB"] - 0.25) for e in flips]
  234|     dist_decision = [abs(e["scoreB"] - e["thrB"]) for e in flips if e["thrB"] > 0]
  235|     stage_bucket: dict = {}
  236|     for e in flips:
  237|         stg = e["stageB"] if not e["apB"] else e["stageA"]   # the rejecting branch's stage
  238|         stage_bucket[stg] = stage_bucket.get(stg, 0) + 1
  239| 
  240|     def rate_by(keyfn):
  241|         agg: dict = {}
  242|         for e in ev:
  243|             k = keyfn(e)
  244|             a = agg.setdefault(k, [0, 0])
  245|             a[1] += 1
  246|             if e["apA"] != e["apB"]:
  247|                 a[0] += 1
  248|         return {k: {"flips": v[0], "n": v[1], "rate": v[0] / v[1] if v[1] else 0.0}
  249|                 for k, v in sorted(agg.items())}
  250| 
  251|     by_decile = {}
  252|     for e in ev:
  253|         d = _decile(e["scoreB"], sorted_scores)
  254|         a = by_decile.setdefault(d, [0, 0]); a[1] += 1
  255|         if e["apA"] != e["apB"]:
  256|             a[0] += 1
  257|     by_decile = {f"d{k}": {"flips": v[0], "n": v[1], "rate": v[0] / v[1] if v[1] else 0.0}
  258|                  for k, v in sorted(by_decile.items())}
  259| 
  260|     return {
  261|         "generated_at": datetime.now(timezone.utc).isoformat(),
  262|         "symbol": symbol, "config_version": PROD_VERSION, "events": n,
  263|         "gd_ids": ["GD-001", "GD-002"],
  264|         "adaptive": adaptive, "frozen": frozen,
  265|         "distance_to_threshold_among_adaptive_flips": {
  266|             "abs_fusion_gap_final_minus_0.25": _stats(dist_fusion),
  267|             "abs_decision_gap_final_minus_dyn": _stats(dist_decision),
  268|         },
  269|         "adaptive_flip_by_reject_stage": stage_bucket,
  270|         "adaptive_flip_rate_by_regime": rate_by(lambda e: e["regime"]),
  271|         "adaptive_flip_rate_by_session": rate_by(lambda e: e["session"]),
  272|         "adaptive_flip_rate_by_score_decile": by_decile,
  273|         "scope_caveat": ("Decision-flip at the REAL fusion/decision boundary. NO P&L. live-hook path is "
  274|                          "F-010-unverified and backtests bypass it (F-037) → bounds potential impact only, "
  275|                          "NOT a production-loss claim."),
  276|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_math_decision_flip_probe:_to_md  scripts/analysis/feature_math_decision_flip_probe.py:279  `def _to_md(r: dict) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- scripts.analysis.feature_math_decision_flip_probe:_decile  scripts/analysis/feature_math_decision_flip_probe.py:138  `def _decile(score, sorted_scores):`
- scripts.analysis.feature_math_decision_flip_probe:_stats  scripts/analysis/feature_math_decision_flip_probe.py:130  `def _stats(xs):`
TRIVIAL (omitted, <= 4 lines): _approve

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


============================== PACKET D-0074 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0074 (tier D) - root scripts.analysis.feature_math_lint:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pinned_keys -> load_retirements [i] -> _scan_structural_shapes [i] -> _simple_compare -> _cmp_dir -> _unwrap_casts -> _leaf -> check_structural_shape_violations [i]
- Called from: scripts.analysis.feature_math_lint:build_report, scripts.analysis.feature_math_lint:check_violations
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_lint:_scan_structural_shapes  (scripts/analysis/feature_math_lint.py:714-765)
  714| def _scan_structural_shapes(src_root: Path) -> list[dict]:
  715|     """Find sweep-shape and F-074-core-shape pairs across the scan universe."""
  716|     out: list[dict] = []
  717|     scan_roots = [src_root / d for d in _SCAN_DIRS]
  718|     for path in sorted(src_root.rglob("*.py")):
  719|         rel = _rel(path)
  720|         if not any(str(path).startswith(str(r)) for r in scan_roots):
  721|             continue
  722|         if _is_allowlisted(rel) or path.name == "__init__.py":
  723|             continue
  724|         try:
  725|             tree = ast.parse(path.read_text(encoding="utf-8"))
  726|         except SyntaxError:                                    # pragma: no cover
  727|             continue
  728|         for node in ast.walk(tree):
  729|             if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And)):
  730|                 continue
  731|             parts = [_simple_compare(v) for v in node.values]
  732|             pairs = [p for p in parts if p]
  733|             if len(pairs) < 2:
  734|                 continue
  735|             for i in range(len(pairs)):
  736|                 for j in range(len(pairs)):
  737|                     if i == j:
  738|                         continue
  739|                     (d1, l1, r1), (d2, l2, r2) = pairs[i], pairs[j]
  740|                     lf1, lf2 = _leaf(l1), _leaf(l2)
  741| 
  742|                     # SP-001: <extreme> <dir> REF  AND  close <opposite> SAME REF
  743|                     if lf1 in _EXTREMES and d1 == _EXTREMES[lf1] and lf2 == "close" and r1 == r2:
  744|                         if d2 != d1:
  745|                             out.append({
  746|                                 "module": rel, "line": node.lineno, "kind": "sweep_shape",
  747|                                 "text": ast.unparse(node)[:160],
  748|                                 "detail": f"pierce({lf1} {d1} {r1}) AND close-back(close {d2} {r2})",
  749|                             })
  750|                     # SP-002 core: close <dir> open AND close <same dir> <sweep level>
  751|                     if lf1 == "close" and lf2 == "close" and d1 == d2 and _leaf(r1) == "open" and _leaf(r2) != "open":
  752|                         out.append({
  753|                             "module": rel, "line": node.lineno, "kind": "f074_core_shape",
  754|                             "text": ast.unparse(node)[:160],
  755|                             "detail": f"body-sign(close {d1} open) AND clear-level(close {d2} {r2})",
  756|                         })
  757|     # de-duplicate: one finding per (module, line, kind)
  758|     seen: set[tuple] = set()
  759|     uniq: list[dict] = []
  760|     for v in out:
  761|         k = (v["module"], v["line"], v["kind"])
  762|         if k not in seen:
  763|             seen.add(k)
  764|             uniq.append(v)
  765|     return uniq

### scripts.analysis.feature_math_lint:_simple_compare  (scripts/analysis/feature_math_lint.py:688-699)
  688| def _simple_compare(node: ast.AST) -> tuple[str, str, str] | None:
  689|     """(direction, left_src, right_src) for a single two-operand comparison, else None."""
  690|     if not isinstance(node, ast.Compare) or len(node.ops) != 1 or len(node.comparators) != 1:
  691|         return None
  692|     d = _cmp_dir(node.ops[0])
  693|     if d is None:
  694|         return None
  695|     return (
  696|         d,
  697|         ast.unparse(_unwrap_casts(node.left)),
  698|         ast.unparse(_unwrap_casts(node.comparators[0])),
  699|     )

### scripts.analysis.feature_math_lint:_cmp_dir  (scripts/analysis/feature_math_lint.py:663-668)
  663| def _cmp_dir(op: ast.cmpop) -> str | None:
  664|     if isinstance(op, (ast.Gt, ast.GtE)):
  665|         return "gt"
  666|     if isinstance(op, (ast.Lt, ast.LtE)):
  667|         return "lt"
  668|     return None

### scripts.analysis.feature_math_lint:_unwrap_casts  (scripts/analysis/feature_math_lint.py:671-685)
  671| def _unwrap_casts(node: ast.AST) -> ast.AST:
  672|     """Peel single-argument wrapper calls: `float(bar.high)` -> `bar.high`.
  673| 
  674|     RC-6 recall fix (2026-08-19), found by this check's own regression test: the original
  675|     `weekly_range.py` copy was written `float(bar.high) > wr.h_ref and float(bar.close) < ...`,
  676|     and without unwrapping, the leaf of `float(bar.high)` reads as `float` — so the detector
  677|     would have missed a REAL pre-migration copy. Only single-arg, no-keyword calls are peeled,
  678|     so this cannot swallow a genuine computation like `max(a, b)`.
  679|     """
  680|     seen = 0
  681|     while (isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords
  682|            and seen < 4):
  683|         node = node.args[0]
  684|         seen += 1
  685|     return node

### scripts.analysis.feature_math_lint:_leaf  (scripts/analysis/feature_math_lint.py:702-708)
  702| def _leaf(expr_src: str) -> str:
  703|     """Last attribute/subscript component, lowercased: `candle.high` -> `high`."""
  704|     txt = expr_src.split("(")[0].rstrip("]")
  705|     for sep in (".", "["):
  706|         if sep in txt:
  707|             txt = txt.rsplit(sep, 1)[-1]
  708|     return txt.strip().strip("'\"").lower()

### scripts.analysis.feature_math_lint:check_structural_shape_violations  (scripts/analysis/feature_math_lint.py:768-782)
  768| def check_structural_shape_violations(violations: list[dict]) -> list[str]:
  769|     _WHY = {
  770|         "sweep_shape": (
  771|             "re-derives SP-001 swept_boundary geometry inline — route through "
  772|             "structure.predicates.swept_high/swept_low (the ontology `definition` is the meaning)"
  773|         ),
  774|         "f074_core_shape": (
  775|             "re-derives SP-002 directional_impulse core (F-074) inline — route through "
  776|             "structure.predicates.directional_impulse"
  777|         ),
  778|     }
  779|     return [
  780|         f"{v['module']}:{v['line']} — {_WHY[v['kind']]}; found {v['detail']}"
  781|         for v in violations
  782|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_math_lint:_rel  scripts/analysis/feature_math_lint.py:231  `def _rel(path: Path) -> str:`
- scripts.analysis.feature_math_lint:_is_allowlisted  scripts/analysis/feature_math_lint.py:239  `def _is_allowlisted(rel: str) -> bool:`
TRIVIAL (omitted, <= 4 lines): _pinned_keys, load_retirements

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


============================== PACKET D-0078 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0078 (tier D) - root scripts.analysis.feature_pipeline_fc05_closure:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): consumer_bindings -> vol_regime_adjudication [i] -> search_coverage [i]
- Called from: scripts.analysis.feature_pipeline_fc05_closure:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_pipeline_fc05_closure:consumer_bindings  (scripts/analysis/feature_pipeline_fc05_closure.py:672-860)
  672| def consumer_bindings() -> dict:
  673|     consumers = [
  674|         {
  675|             "consumer": "FeaturePipeline",
  676|             "type": "authority_batch",
  677|             "active": True,
  678|             "entrypoint": "src/features/feature_pipeline.py:FeaturePipeline.run",
  679|             "features": list(CANONICAL_FEATURES),
  680|             "current_formula_binding": "LEGACY_FEATURE_SEMANTICS_V1 / default env",
  681|             "training_semantic_binding": "same as current for research train paths using pipeline",
  682|             "compatibility_verdict": "FORMULA_CHANGE",
  683|             "migration_action": "SHADOW_REPLAY_REQUIRED",
  684|             "retrain_required": False,
  685|             "evidence": ["feature_pipeline.py"],
  686|             "unknowns": [],
  687|         },
  688|         {
  689|             "consumer": "BacktestRunner",
  690|             "type": "backtest",
  691|             "active": True,
  692|             "entrypoint": "src/runtime/backtest_v2.py:BacktestRunner",
  693|             "features": list(CANONICAL_FEATURES),
  694|             "current_formula_binding": "FeaturePipeline dual pd.read_csv",
  695|             "compatibility_verdict": "MULTIPLE_CHANGES",
  696|             "migration_action": "SHADOW_REPLAY_REQUIRED",
  697|             "retrain_required": False,
  698|             "evidence": ["backtest_v2.py"],
  699|             "unknowns": [],
  700|         },
  701|         {
  702|             "consumer": "CRTEngine",
  703|             "type": "structure_sm",
  704|             "active": True,
  705|             "entrypoint": "src/config_layer/crt_engine_v2.py",
  706|             "features": ["body_ratio", "displacement_retrace", "displacement_atr_ratio", "session", "double_sweep"],
  707|             "current_formula_binding": "FM-027/028 + candle_math; CH-002 emission",
  708|             "compatibility_verdict": "VALUE_COMPATIBLE_IDENTITY_RENAME",
  709|             "migration_action": "METADATA_BINDING_ONLY",
  710|             "retrain_required": False,
  711|             "evidence": ["crt_engine_v2.py cached_features", "CH-002"],
  712|             "unknowns": ["BitNet alias map if use_bitnet true"],
  713|         },
  714|         {
  715|             "consumer": "BitNet",
  716|             "type": "trained_model",
  717|             "active": False,
  718|             "entrypoint": "src/engines/live_engine.py BitNetZoneGate",
  719|             "features": ["body_ratio", "retest_depth", "disp_strength", "atr", "candles_since_sweep", "double_sweep"],
  720|             "artifact": "models/bitnet/",
  721|             "current_formula_binding": "ARTIFACT_BINDING_UNKNOWN for train-time; CRT maps FM-027/028 to retest_depth/disp_strength names at execute",
  722|             "compatibility_verdict": "ARTIFACT_BINDING_UNKNOWN",
  723|             "migration_action": "RETRAIN_REQUIRED",
  724|             "retrain_required": True,
  725|             "evidence": ["active_models.yaml bitnet", "crt_engine_v2 BitNet map", "use_bitnet:false"],
  726|             "unknowns": ["exact training corpus/code for each bitnet artifact"],
  727|             "enablement_unchanged": True,
  728|         },
  729|         {
  730|             "consumer": "Gaussian_live_heuristic",
  731|             "type": "engine",
  732|             "active": True,
  733|             "entrypoint": "src/engines/ema_momentum_kernel.py",
  734|             "features": ["ema_fast", "ema_slow", "momentum_score"],
  735|             "current_formula_binding": "3-feature momentum vote; not 38-dim",
  736|             "compatibility_verdict": "EXACT_COMPATIBLE",
  737|             "migration_action": "NONE",
  738|             "retrain_required": False,
  739|             "evidence": ["active_models.yaml gaussian"],
  740|             "unknowns": [],
  741|         },
  742|         {
  743|             "consumer": "Gaussian_v4_mirrored_38dim",
  744|             "type": "trained_model",
  745|             "active": False,
  746|             "entrypoint": "models/gaussian_registry.json",
  747|             "features": list(CANONICAL_FEATURES),
  748|             "current_formula_binding": "ARTIFACT_BINDING_UNKNOWN",
  749|             "compatibility_verdict": "ARTIFACT_BINDING_UNKNOWN",
  750|             "migration_action": "RETRAIN_REQUIRED",
  751|             "retrain_required": True,
  752|             "evidence": ["active_models.yaml experimental 38-dim"],
  753|             "unknowns": ["train script/version/corpus"],
  754|             "enablement_unchanged": True,
  755|         },
  756|         {
  757|             "consumer": "ZoneGate",
  758|             "type": "engine",
  759|             "active": True,
  760|             "entrypoint": "src/engines/feature_cluster_similarity.py",
  761|             "features": ["zone geometry from registry; not full 38"],
  762|             "current_formula_binding": "zone_registry.json membership",
  763|             "compatibility_verdict": "NOT_APPLICABLE",
  764|             "migration_action": "NONE",
  765|             "retrain_required": False,
  766|             "evidence": ["feature_cluster_similarity", "F-041"],
  767|             "unknowns": ["whether any zone path uses swing features"],
  768|         },
  769|         {
  770|             "consumer": "RR_Engine",
  771|             "type": "engine",
  772|             "active": True,
  773|             "entrypoint": "src/engines/candle_commitment.py",
  774|             "features": ["candle polarity / structure quality — not full pipeline vector"],
  775|             "current_formula_binding": "CandleCommitment.compute local",
  776|             "compatibility_verdict": "NOT_APPLICABLE",
  777|             "migration_action": "NONE",
  778|             "retrain_required": False,
  779|             "evidence": ["candle_commitment.py", "F-048"],
  780|             "unknowns": [],
  781|         },
  782|         {
  783|             "consumer": "rr_fusion",
  784|             "type": "trained_model_layer",
  785|             "active": False,
  786|             "entrypoint": "rr_fusion enabled:false",
  787|             "features": ["38-dim Mahalanobis path historically"],
  788|             "current_formula_binding": "ARTIFACT_BINDING_UNKNOWN + F-044/F-045",
  789|             "compatibility_verdict": "ARTIFACT_BINDING_UNKNOWN",
  790|             "migration_action": "REMAIN_UNWIRED",
  791|             "retrain_required": True,
  792|             "evidence": ["F-038/044/045", "rr_fusion.enabled false"],
  793|             "unknowns": ["label provenance F-022"],
  794|             "enablement_unchanged": True,
  795|         },
  796|         {
  797|             "consumer": "TradeNet",
  798|             "type": "trained_model",
  799|             "active": False,
  800|             "entrypoint": "models/tradenet_registry.json",
  801|             "features": ["CANONICAL_FEATURES intended"],
  802|             "current_formula_binding": "ARTIFACT_BINDING_UNKNOWN",
  803|             "compatibility_verdict": "ARTIFACT_BINDING_UNKNOWN",
  804|             "migration_action": "REMAIN_UNWIRED",
  805|             "retrain_required": True,
  806|             "evidence": ["F-005 unwired"],
  807|             "unknowns": ["training lineage"],
  808|             "enablement_unchanged": True,
  809|         },
  810|         {
  811|             "consumer": "secondlow",
  812|             "type": "research",
  813|             "active": True,
  814|             "entrypoint": "src/research/secondlow_v1",
  815|             "features": ["raw OHLCV only"],
  816|             "current_formula_binding": "N/A FeaturePipeline",
  817|             "compatibility_verdict": "NOT_APPLICABLE",
  818|             "migration_action": "NONE",
  819|             "retrain_required": False,
  820|             "evidence": ["detector uses load_ohlcv"],
  821|             "unknowns": [],
  822|         },
  823|         {
  824|             "consumer": "HypothesisRunner",
  825|             "type": "research",
  826|             "active": True,
  827|             "entrypoint": "src/research/runner.py",
  828|             "features": ["OHLCV candles; some paths FeaturePipeline"],
  829|             "compatibility_verdict": "MULTIPLE_CHANGES",
  830|             "migration_action": "SHADOW_REPLAY_REQUIRED",
  831|             "retrain_required": False,
  832|             "evidence": ["research runner"],
  833|             "unknowns": ["per-hypothesis feature use"],
  834|         },
  835|         {
  836|             "consumer": "live_engine_hook",
  837|             "type": "live",
  838|             "active": True,
  839|             "entrypoint": "src/runtime/live_engine_hook.py",
  840|             "features": ["live feature construction + engines"],
  841|             "current_formula_binding": "must align with FeaturePipeline if used; CRT/BitNet paths separate",
  842|             "compatibility_verdict": "MULTIPLE_CHANGES",
  843|             "migration_action": "BLOCKED_PENDING_EVIDENCE",
  844|             "retrain_required": False,
  845|             "evidence": ["live_engine_hook", "active_models"],
  846|             "unknowns": ["exact live feature builder path parity vs batch"],
  847|         },
  848|     ]
  849|     return {
  850|         "_doc": "FC-0.5 consumer + model artifact formula binding (no retrain, no enablement change)",
  851|         "generated_at_utc": _now(),
  852|         "consumers": consumers,
  853|         "counts": {
  854|             "n_consumers": len(consumers),
  855|             "retrain_required_true": sum(1 for c in consumers if c.get("retrain_required") is True),
  856|             "artifact_binding_unknown": sum(
  857|                 1 for c in consumers if c.get("compatibility_verdict") == "ARTIFACT_BINDING_UNKNOWN"
  858|             ),
  859|         },
  860|     }

### scripts.analysis.feature_pipeline_fc05_closure:vol_regime_adjudication  (scripts/analysis/feature_pipeline_fc05_closure.py:863-974)
  863| def vol_regime_adjudication(df: pd.DataFrame) -> dict:
  864|     """Compare expanding vs rolling vs global on frozen corpus — semantic only."""
  865|     for k in ("TRUST_SWING_CAUSAL", "TRUST_VOLREGIME_CAUSAL"):
  866|         os.environ.pop(k, None)
  867| 
  868|     def run(env_val: str | None):
  869|         if env_val is None:
  870|             os.environ.pop("TRUST_VOLREGIME_CAUSAL", None)
  871|         else:
  872|             os.environ["TRUST_VOLREGIME_CAUSAL"] = env_val
  873|         pipe = FeaturePipeline(df.copy())
  874|         pipe.compute_price_features()
  875|         pipe.compute_volume_features()
  876|         pipe.compute_indicators()
  877|         pipe.compute_volatility_regime()
  878|         return pipe.df["volatility_regime"].astype(int).to_numpy()
  879| 
  880|     g = run(None)
  881|     e = run("expanding")
  882|     r = run("rolling")
  883|     os.environ.pop("TRUST_VOLREGIME_CAUSAL", None)
  884| 
  885|     def stats(x):
  886|         return {
  887|             "class_balance": {str(i): int((x == i).sum()) for i in range(3)},
  888|             "transitions": int((x[1:] != x[:-1]).sum()),
  889|             "mean": float(x.mean()),
  890|         }
  891| 
  892|     # prefix invariance sample for expanding vs global
  893|     t = min(20000, len(df) - 1)
  894|     # correlation with atr
  895|     pipe = FeaturePipeline(df.copy())
  896|     pipe.compute_price_features()
  897|     pipe.compute_volume_features()
  898|     pipe.compute_indicators()
  899|     atr = pipe.df["atr_14"].astype(float).to_numpy()
  900|     # pearson approx
  901|     def corr(a, b):
  902|         m = np.isfinite(a) & np.isfinite(b)
  903|         if m.sum() < 10:
  904|             return None
  905|         return float(np.corrcoef(a[m], b[m])[0, 1])
  906| 
  907|     # Consumer evidence from active_models / pipeline comments
  908|     consumers = {
  909|         "FeaturePipeline vector": True,
  910|         "s05_grid TRENDING block": "documented in pipeline comment F-029",
  911|         "Regime Detection subsystem": "separate architecture — do not conflate without proof",
  912|     }
  913| 
  914|     # Intent adjudication: live/PIT + training must be causal; global rank is batch-only
  915|     # Expanding is pure causal percentile of history; rolling is local context
  916|     # Architecture: Regime Detection owns latent regime; this feature is ATR tercile context
  917|     # Recommendation: ROLLING for local vol context OR rename; expanding for long-memory rank
  918|     # Given name "volatility_regime" and pipeline note decision-reachable, causal is required
  919|     # Local vol context better matches rolling; expanding has early instability and long memory
  920|     # But Regime Detection exists separately → VR-C also strong
  921|     # Select: SEPARATE_LOCAL_VOLATILITY_CONTEXT_FEATURE with causal rolling implementation intent
  922|     # because (1) name overclaims "regime" vs Regime Detection, (2) consumers need local ATR context,
  923|     # (3) rolling(200) already coded as env variant, (4) expanding drifts with history length
  924| 
  925|     selected = "SEPARATE_LOCAL_VOLATILITY_CONTEXT_FEATURE"
  926|     # with implementation preference for FC-1: rolling causal percentile N=200 (existing hook)
  927|     # as the mathematics behind the renamed local context feature
  928| 
  929|     return {
  930|         "_doc": "FC-0.5 volatility_regime semantic adjudication — no production change",
  931|         "generated_at_utc": _now(),
  932|         "candidates": {
  933|             "VR-A_EXPANDING": {
  934|                 "stats": stats(e),
  935|                 "corr_with_atr": corr(atr, e.astype(float)),
  936|                 "vs_global_diff_rate": float((e != g).mean()),
  937|             },
  938|             "VR-B_ROLLING_200": {
  939|                 "stats": stats(r),
  940|                 "corr_with_atr": corr(atr, r.astype(float)),
  941|                 "vs_global_diff_rate": float((r != g).mean()),
  942|                 "N_justification": "existing TRUST_VOLREGIME_CAUSAL=rolling uses 200; ~2 trading days M15*96≈192",
  943|             },
  944|             "VR-C_SEPARATE_LOCAL_CONTEXT": {
  945|                 "rationale": "Regime Detection subsystem owns latent regime; this feature is ATR tercile context",
  946|                 "recommended_math": "causal rolling percentile of ATR",
  947|             },
  948|             "VR-GLOBAL_LEGACY": {
  949|                 "stats": stats(g),
  950|                 "corr_with_atr": corr(atr, g.astype(float)),
  951|                 "pit": "GLOBAL_FIT_DEPENDENCE proven PASS-A",
  952|             },
  953|         },
  954|         "consumers": consumers,
  955|         "selected_semantic": selected,
  956|         "selected_implementation_intent_for_FC1": {
  957|             "feature_rename_candidate": "volatility_context or atr_percentile_tercile",
  958|             "math": "rolling causal ATR percentile rank, N=200 unless FC-1 design revises N",
  959|             "legacy_global_rank": "preserve under LEGACY only",
  960|         },
  961|         "rejected": {
  962|             "GLOBAL": "non-causal; fails prefix invariance",
  963|             "EXPANDING_as_named_regime": "causal but long-memory / early unstable; still not latent Regime Detection",
  964|             "ROLLING_keeping_name_regime": "math OK but ontology collision with Regime Detection",
  965|         },
  966|         "verdict": selected,
  967|         "consumer_impact": "FeaturePipeline vector index changes meaning; any s05_grid path needs shadow",
  968|         "retraining_consequences": "models trained on global rank labels need retrain if they used this feature",
  969|         "remaining_unknowns": [
  970|             "exact s05_grid production reachability today",
  971|             "optimal N beyond 200 not exhaustively searched (not optimization for PnL)",
  972|         ],
  973|         "evidence_type": "STATIC_AND_EXECUTED",
  974|     }

### scripts.analysis.feature_pipeline_fc05_closure:search_coverage  (scripts/analysis/feature_pipeline_fc05_closure.py:977-1027)
  977| def search_coverage() -> dict:
  978|     roots = ["src", "scripts", "models", "configs", "docs/governance", "tests"]
  979|     counts = {}
  980|     for r in roots:
  981|         p = ROOT / r
  982|         if not p.exists():
  983|             counts[r] = {"files": 0}
  984|             continue
  985|         files = list(p.rglob("*"))
  986|         files = [f for f in files if f.is_file()]
  987|         py = [f for f in files if f.suffix == ".py"]
  988|         jsons = [f for f in files if f.suffix in (".json", ".yaml", ".yml")]
  989|         counts[r] = {
  990|             "files": len(files),
  991|             "py": len(py),
  992|             "json_yaml": len(jsons),
  993|         }
  994|     return {
  995|         "_doc": "FC-0.5 search coverage. Shallow text hits ≠ semantic coverage.",
  996|         "directories": counts,
  997|         "methods": [
  998|             "static read of feature_pipeline / derived_math / candle_math",
  999|             "active_models.yaml model inventory",
 1000|             "PASS-A executable probes",
 1001|             "FeaturePipeline runtime probes on frozen XAUUSD",
 1002|             "AST FunctionDef scan on features/*",
 1003|             "contract feature list enumeration",
 1004|         ],
 1005|         "model_artifacts_inspected": [
 1006|             "active_models.yaml",
 1007|             "models/gaussian_registry.json (referenced)",
 1008|             "models/zone_registry.json (referenced)",
 1009|             "models/rr_model.json (referenced)",
 1010|             "models/tradenet_registry.json (referenced)",
 1011|             "models/bitnet/ (referenced)",
 1012|         ],
 1013|         "unresolved_dynamic_paths": [
 1014|             "optional imports in live_engine_hook",
 1015|             "config-driven strategy modules",
 1016|             "historical training scripts not bit-identical to current HEAD",
 1017|         ],
 1018|         "excluded": [
 1019|             {"path": "venv/", "reason": "third-party"},
 1020|             {"path": "data/", "reason": "corpus only; binding via phase1"},
 1021|         ],
 1022|         "coverage_limitations": [
 1023|             "Not every scripts/research file re-executed",
 1024|             "Model binary weights not reverse-engineered",
 1025|             "Notebooks not exhaustively present",
 1026|         ],
 1027|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_pipeline_fc05_closure:_now  scripts/analysis/feature_pipeline_fc05_closure.py:48  `def _now() -> str:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_price_features  src/features/feature_pipeline.py:511  `def compute_price_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volume_features  src/features/feature_pipeline.py:536  `def compute_volume_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volatility_regime  src/features/feature_pipeline.py:676  `def compute_volatility_regime(self) -> None:`  - Emit three distinct volatility-rank identities (Phase-1 + FC1-D).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
run, stats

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


============================== PACKET D-0080 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0080 (tier D) - root scripts.analysis.feature_semantic_adjudication_pass_a:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): target_d -> _render_md [i]
- Called from: scripts.analysis.feature_semantic_adjudication_pass_a:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_semantic_adjudication_pass_a:target_d  (scripts/analysis/feature_semantic_adjudication_pass_a.py:548-603)
  548| def target_d(df: pd.DataFrame) -> dict:
  549|     cols = ["volatility_regime"]
  550|     idxs = list(range(2000, len(df) - 50, 500))
  551|     prefix = _prefix_invariance(df, cols, idxs)
  552|     fut = _future_mutation(df, cols, t=min(25000, len(df) - 100), mutate_col="high")
  553|     # reference population: global rank uses ALL rows
  554|     full = _run_pipeline(df)
  555|     # expanding causal compare
  556|     exp = _run_pipeline(df, env={"TRUST_VOLREGIME_CAUSAL": "expanding"})
  557|     roll = _run_pipeline(df, env={"TRUST_VOLREGIME_CAUSAL": "rolling"})
  558|     # disagreement rates
  559|     def _disagree(a, b):
  560|         n = min(len(a), len(b))
  561|         d = 0
  562|         for i in range(n):
  563|             if int(a.iloc[i]) != int(b.iloc[i]):
  564|                 d += 1
  565|         return d, n
  566| 
  567|     d_ge, n_ge = _disagree(full["volatility_regime"], exp["volatility_regime"])
  568|     d_gr, n_gr = _disagree(full["volatility_regime"], roll["volatility_regime"])
  569| 
  570|     leaking = prefix["volatility_regime"]["mismatch"] > 0 or not fut["volatility_regime"][
  571|         "equal_at_t"
  572|     ]
  573|     verdict = "GLOBAL_FIT_DEPENDENCE" if leaking else "PROVEN_PIT_SAFE"
  574|     # production default is global rank → GLOBAL_FIT_DEPENDENCE / LEAKING
  575|     if leaking:
  576|         verdict = "GLOBAL_FIT_DEPENDENCE"
  577| 
  578|     return {
  579|         "target": "D_VOLATILITY_REGIME",
  580|         "formula_default": (
  581|             "atr_pct = atr_14.rank(pct=True) GLOBAL over full DataFrame; "
  582|             "regime = 0 if pct<0.33 else 1 if pct<0.66 else 2"
  583|         ),
  584|         "impl": "feature_pipeline.compute_volatility_regime lines 303-328",
  585|         "reference_population_default": "ALL rows in batch DataFrame",
  586|         "includes_current_row": True,
  587|         "includes_future_rows": True,
  588|         "env_variants": {
  589|             "TRUST_VOLREGIME_CAUSAL=expanding": "expanding rank pct",
  590|             "TRUST_VOLREGIME_CAUSAL=rolling": "rolling(200) rank pct",
  591|             "default": "global rank",
  592|         },
  593|         "prefix_invariance": prefix,
  594|         "future_mutation": fut,
  595|         "default_vs_expanding_disagreement": {"different": d_ge, "n": n_ge},
  596|         "default_vs_rolling_disagreement": {"different": d_gr, "n": n_gr},
  597|         "consumers": [
  598|             "FeaturePipeline vector[volatility_regime]",
  599|             "s05_grid / strategies (documented decision-reachable in pipeline comment)",
  600|         ],
  601|         "verdict": verdict,
  602|         "evidence_type": "STATIC_AND_EXECUTED",
  603|     }

### scripts.analysis.feature_semantic_adjudication_pass_a:_render_md  (scripts/analysis/feature_semantic_adjudication_pass_a.py:825-903)
  825| def _render_md(report: dict, binding: dict) -> str:
  826|     v = report["verdicts"]
  827|     a, b, c, d = report["targets"]["A"], report["targets"]["B"], report["targets"]["C"], report["targets"]["D"]
  828|     lines = [
  829|         "# Feature Semantic Adjudication — PASS A",
  830|         "",
  831|         f"Generated (UTC): `{report['generated_at_utc']}`",
  832|         "",
  833|         "**Read-only. No remediation. No promotion. No economic claims.**",
  834|         "",
  835|         "## Binding",
  836|         "",
  837|         "```json",
  838|         json.dumps(binding, indent=2),
  839|         "```",
  840|         "",
  841|         "## Target verdicts",
  842|         "",
  843|         f"- **TARGET_A_SWING_PIT_STATUS** = `{v['TARGET_A_SWING_PIT_STATUS']}`",
  844|         f"- **TARGET_B_VOLUME_SEMANTIC_STATUS** = `{v['TARGET_B_VOLUME_SEMANTIC_STATUS']}`",
  845|         f"- **TARGET_C_FORMULA_AUTHORITY_STATUS** = `{v['TARGET_C_FORMULA_AUTHORITY_STATUS']}`",
  846|         f"- **TARGET_D_VOLATILITY_REGIME_PIT_STATUS** = `{v['TARGET_D_VOLATILITY_REGIME_PIT_STATUS']}`",
  847|         f"- **FEATURE_SEMANTIC_ADJUDICATION_PASS_A_STATUS** = `{v['FEATURE_SEMANTIC_ADJUDICATION_PASS_A_STATUS']}`",
  848|         "",
  849|         "## Target A — Centered swing",
  850|         "",
  851|         f"- Window: SWING_WINDOW={a['swing_window_param']} → rolling width {a['rolling_width']}, future bars k={a['future_bars_required']}",
  852|         f"- Algorithm: {a['algorithm']}",
  853|         f"- Math ID time: {a['mathematical_identification_time']}",
  854|         f"- Publication default: {a['publication_time_default']}",
  855|         f"- Delay enforced default: {a['confirmation_delay_enforced_default']}",
  856|         f"- Direct: {a['direct_features']}",
  857|         f"- Transitive structure: {a['transitive_structure_features']}",
  858|         f"- Transitive retest chain: {a['transitive_retest_chain']}",
  859|         f"- Membership count (code-derived): **{a['membership_count']}**",
  860|         f"- Prefix invariance (swing_high): {a['prefix_invariance'].get('swing_high')}",
  861|         f"- Causal env: {a['causal_env_probe']}",
  862|         "",
  863|         "## Target B — Volume",
  864|         "",
  865|         f"- MT5 field: {b['upstream_mt5_field']}",
  866|         f"- XAU unchanged through pipeline: {b['volume_unchanged_through_pipeline_on_xau']}",
  867|         f"- T-003 activates on all-zero mutant: {b['t003_activates_on_all_zero_mutant']}",
  868|         f"- Production semantic detector: {b['semantic_substitution_detector_exists']}",
  869|         "",
  870|         "## Target C — disp/retest formula authority",
  871|         "",
  872|         f"- Pipeline disp: {c['pipeline_disp_strength']['formula']}",
  873|         f"- Pipeline retest: {c['pipeline_retest_depth']['formula']}",
  874|         f"- CRT: FM-027/FM-028 with BitNet alias map to retest_depth/disp_strength keys",
  875|         f"- FM-020 vs FM-028 different samples: {c['cross_fm020_vs_fm028']['n_different']}",
  876|         f"- Secondary: {c.get('secondary_flags')}",
  877|         "",
  878|         "## Target D — volatility_regime",
  879|         "",
  880|         f"- Default formula: {d['formula_default']}",
  881|         f"- Prefix invariance: {d['prefix_invariance']}",
  882|         f"- Future mutation equal_at_t: {d['future_mutation']['volatility_regime']['equal_at_t']}",
  883|         f"- Default vs expanding disagreement: {d['default_vs_expanding_disagreement']}",
  884|         "",
  885|         "## Adversarial coverage",
  886|         "",
  887|         "```json",
  888|         json.dumps(report["adversarial"], indent=2, default=str)[:2000],
  889|         "```",
  890|         "",
  891|         "## What this does NOT prove",
  892|         "",
  893|         "- Feature layer closed",
  894|         "- All 38 features validated",
  895|         "- Economic usefulness",
  896|         "- E-MT-01 complete",
  897|         "- Phase-2 complete",
  898|         "- XAUUSD AUTHORITATIVE promotion",
  899|         "",
  900|         "Companions: availability graph, formula call-site binding, adversarial matrix JSON.",
  901|         "",
  902|     ]
  903|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_semantic_adjudication_pass_a:_prefix_invariance  scripts/analysis/feature_semantic_adjudication_pass_a.py:94  `def _prefix_invariance(`  - Compare feature@t on prefix[0:t+1] vs full batch[t].
- scripts.analysis.feature_semantic_adjudication_pass_a:_future_mutation  scripts/analysis/feature_semantic_adjudication_pass_a.py:140  `def _future_mutation(`  - Hold ≤t constant; mutate rows >t; recompute; see if cols at t change.
- scripts.analysis.feature_semantic_adjudication_pass_a:_run_pipeline  scripts/analysis/feature_semantic_adjudication_pass_a.py:58  `def _run_pipeline(df: pd.DataFrame, env: dict | None = None) -> pd.DataFrame:`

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


============================== PACKET D-0082 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0082 (tier D) - root scripts.analysis.feature_surface_closure_audit:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _dep_nodes -> _index_contract [i] -> _identity_by_name [i] -> _write_sites [i] -> _rr_zone_exposure [i] -> _fc1a_overlay [i] -> _closure_status [i] -> _overall_verdict [i]
- Called from: scripts.analysis.feature_surface_closure_audit:run_audit

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_surface_closure_audit:_dep_nodes  (scripts/analysis/feature_surface_closure_audit.py:164-172)
  164| def _dep_nodes(dep: dict | None) -> dict[str, dict]:
  165|     if not dep:
  166|         return {}
  167|     nodes = dep.get("nodes") or {}
  168|     if isinstance(nodes, list):
  169|         return {n.get("name") or n.get("feature"): n for n in nodes if isinstance(n, dict)}
  170|     if isinstance(nodes, dict):
  171|         return nodes
  172|     return {}

### scripts.analysis.feature_surface_closure_audit:_index_contract  (scripts/analysis/feature_surface_closure_audit.py:142-150)
  142| def _index_contract(contract: dict | None) -> dict[str, dict]:
  143|     if not contract:
  144|         return {}
  145|     feats = contract.get("features") or {}
  146|     if isinstance(feats, list):
  147|         return {f.get("name") or f.get("feature"): f for f in feats if isinstance(f, dict)}
  148|     if isinstance(feats, dict):
  149|         return feats
  150|     return {}

### scripts.analysis.feature_surface_closure_audit:_identity_by_name  (scripts/analysis/feature_surface_closure_audit.py:175-181)
  175| def _identity_by_name(identities: list) -> dict[str, list[dict]]:
  176|     m: dict[str, list[dict]] = defaultdict(list)
  177|     for ident in identities or []:
  178|         for key in (ident.get("canonical_name"), *(ident.get("legacy_names") or [])):
  179|             if key:
  180|                 m[str(key)].append(ident)
  181|     return m

### scripts.analysis.feature_surface_closure_audit:_rr_zone_exposure  (scripts/analysis/feature_surface_closure_audit.py:190-219)
  190| def _rr_zone_exposure() -> dict[str, Any]:
  191|     out: dict[str, Any] = {"rr": None, "zone": None}
  192|     rr_path = _ROOT / "models" / "rr_model.json"
  193|     if rr_path.is_file():
  194|         rr = json.loads(rr_path.read_text(encoding="utf-8"))
  195|         zi = set(rr.get("zero_indices") or [])
  196|         out["rr"] = {
  197|             "path": "models/rr_model.json",
  198|             "zero_indices": sorted(zi),
  199|             "provenance": "models/rr_model.provenance.json",
  200|             "pit_status": None,
  201|         }
  202|         prov = _ROOT / "models" / "rr_model.provenance.json"
  203|         if prov.is_file():
  204|             out["rr"]["pit_status"] = json.loads(prov.read_text(encoding="utf-8")).get("pit_status")
  205|     zone_path = _ROOT / "models" / "zone_registry.json"
  206|     if zone_path.is_file():
  207|         z = json.loads(zone_path.read_text(encoding="utf-8"))
  208|         zones = z.get("zones") or []
  209|         out["zone"] = {
  210|             "path": "models/zone_registry.json",
  211|             "n_zones": len(zones),
  212|             "feature_order": z.get("feature_order") or list(CANONICAL_FEATURES),
  213|             "provenance": "models/zone_registry.provenance.json",
  214|             "pit_status": None,
  215|         }
  216|         prov = _ROOT / "models" / "zone_registry.provenance.json"
  217|         if prov.is_file():
  218|             out["zone"]["pit_status"] = json.loads(prov.read_text(encoding="utf-8")).get("pit_status")
  219|     return out

### scripts.analysis.feature_surface_closure_audit:_fc1a_overlay  (scripts/analysis/feature_surface_closure_audit.py:222-264)
  222| def _fc1a_overlay(name: str, pit_class: str | None) -> dict[str, Any]:
  223|     """Post-FC1-A PIT status for structure family (code-verified binding)."""
  224|     if name in _FC1A_STRUCTURE:
  225|         return {
  226|             "fc1a_applies": True,
  227|             "pre_fc1a_pit_class": pit_class,
  228|             "post_fc1a_pit_class": (
  229|                 "CAUSAL_DELAYED_PUBLICATION"
  230|                 if name in ("swing_high", "swing_low")
  231|                 else "STRUCTURE_WITH_CAUSAL_SWING"
  232|             ),
  233|             "production_bind": "causal_confirmed (available_at=t+k, k=SWING_WINDOW)",
  234|             "research_bind": "*_centered_batch preserved" if name.startswith("swing_") else "derived from causal refs",
  235|             "evidence": "CH-fc1a-swing-causal / F-051",
  236|             "doc_stale": pit_class in (
  237|                 "CENTERED_SWING_LOOKAHEAD_IN_BATCH",
  238|                 "STRUCTURE_WITH_CENTERED_SWING",
  239|             ),
  240|         }
  241|     if name in _FC1A_RETEST_SECONDARIES:
  242|         return {
  243|             "fc1a_applies": True,
  244|             "role": "coherent_secondary",
  245|             "note": "retest_* derives from liquidity_sweep; must follow causal sweep (no hybrid)",
  246|             "post_fc1a_pit_class": pit_class if pit_class and "CAUSAL" in pit_class else "CAUSAL_DERIVED",
  247|             "evidence": "FC1-A contract §2",
  248|             "doc_stale": False,
  249|         }
  250|     if name == "volatility_regime":
  251|         return {
  252|             "fc1a_applies": False,
  253|             "fc1d_applies": True,
  254|             "pre_fc1d_pit_class": pit_class,
  255|             "post_fc1a_pit_class": (
  256|                 "CAUSAL_ROLLING"
  257|                 if pit_class in ("CAUSAL_ROLLING", "REGIME_RANK_REVIEW") or pit_class is None
  258|                 else pit_class
  259|             ),
  260|             "production_bind": "rolling ATR percentile tercile N=200 (FC1-D)",
  261|             "evidence": "CH-fc1d-volregime-causal / FC-0.5 adjudication",
  262|             "doc_stale": pit_class == "REGIME_RANK_REVIEW",
  263|         }
  264|     return {"fc1a_applies": False}

### scripts.analysis.feature_surface_closure_audit:_closure_status  (scripts/analysis/feature_surface_closure_audit.py:267-336)
  267| def _closure_status(row: dict) -> dict:
  268|     """
  269|     Split code-surface closure from doc alignment and artifact exposure.
  270| 
  271|     code_status:
  272|       CLOSED  — in schema + lineage + producer + effective PIT not an open LEAKING class
  273|       PARTIAL — present but missing consumer annotation or open regime review
  274|       OPEN    — missing lineage or producer
  275|     doc_alignment: ALIGNED | STALE_CENSUS (lineage PIT label pre-dates FC1-A)
  276|     ontology: IN_SCOPE_HIT | IN_SCOPE_MISS | N_A (ontology covers geometry/derived only)
  277|     artifact_flags: list (RR/Zone unclean exposure is artifact-level, not code-open)
  278|     """
  279|     out = {
  280|         "code_status": "CLOSED",
  281|         "doc_alignment": "ALIGNED",
  282|         "ontology": "N_A",
  283|         "artifact_flags": [],
  284|         "issues": [],
  285|     }
  286|     if not row.get("in_schema"):
  287|         out["code_status"] = "MISSING_FROM_SCHEMA"
  288|         return out
  289|     if not row.get("lineage"):
  290|         out["code_status"] = "OPEN_NO_LINEAGE"
  291|         out["issues"].append("NO_LINEAGE")
  292|         return out
  293|     if not row.get("has_producer"):
  294|         out["code_status"] = "OPEN_NO_PRODUCER"
  295|         out["issues"].append("NO_PRODUCER")
  296|         return out
  297| 
  298|     # Ontology is authoritative for geometry + registered derived metrics only
  299|     geom_like = row["name"] in {
  300|         "body_size", "wick_size", "body_ratio", "disp_strength", "retest_depth",
  301|         "ema_spread", "momentum_score", "volatility_ratio",
  302|         "liquidity_distance", "liquidity_pressure_score",
  303|     }
  304|     if geom_like:
  305|         out["ontology"] = "IN_SCOPE_HIT" if row.get("ontology_hit") else "IN_SCOPE_MISS"
  306|         if not row.get("ontology_hit"):
  307|             out["issues"].append("ONTOLOGY_MISS")
  308|             out["code_status"] = "PARTIAL_ONTOLOGY"
  309| 
  310|     # Effective PIT: leaking class still open if not remapped
  311|     pit_eff = row.get("pit_class_effective") or ""
  312|     if "LOOKAHEAD" in pit_eff or pit_eff == "CENTERED_SWING_LOOKAHEAD_IN_BATCH":
  313|         out["issues"].append("PIT_LEAKING")
  314|         out["code_status"] = "OPEN_PIT_LEAK"
  315|     if pit_eff == "REGIME_RANK_REVIEW":
  316|         out["issues"].append("REGIME_RANK_OPEN")
  317|         if out["code_status"] == "CLOSED":
  318|             out["code_status"] = "PARTIAL_REGIME_REVIEW"
  319| 
  320|     if row.get("fc1a_overlay", {}).get("doc_stale"):
  321|         out["doc_alignment"] = "STALE_CENSUS"
  322|         out["issues"].append("DOC_STALE_PIT_LABEL")
  323| 
  324|     if not row.get("consumers"):
  325|         out["issues"].append("NO_CURATED_CONSUMER")
  326|         if out["code_status"] == "CLOSED":
  327|             out["code_status"] = "PARTIAL_NO_CONSUMER"
  328| 
  329|     # Artifact exposure (informational; does not open code surface)
  330|     me = row.get("model_exposure") or {}
  331|     if me.get("rr_active") and me.get("rr_pit_unclean"):
  332|         out["artifact_flags"].append("RR_DIM_ACTIVE_ON_PIT_UNCLEAN_MODEL")
  333|     if me.get("zone_weight_mass_sum") and me.get("zone_pit_unclean") and float(me["zone_weight_mass_sum"] or 0) > 0:
  334|         out["artifact_flags"].append("ZONE_WEIGHT_ON_PIT_UNCLEAN_MODEL")
  335| 
  336|     return out

### scripts.analysis.feature_surface_closure_audit:_overall_verdict  (scripts/analysis/feature_surface_closure_audit.py:627-677)
  627| def _overall_verdict(status_counts: Counter, rows: list) -> dict:
  628|     """Surface-level verdict — no economic claims."""
  629|     n = len(rows)
  630|     closed = status_counts.get("CLOSED", 0)
  631|     partial = sum(v for k, v in status_counts.items() if k.startswith("PARTIAL"))
  632|     open_n = sum(v for k, v in status_counts.items() if k.startswith("OPEN"))
  633|     stale = sum(1 for r in rows if r["closure"].get("doc_alignment") == "STALE_CENSUS")
  634|     return {
  635|         "surface": "38_canonical_features",
  636|         "n": n,
  637|         "closed": closed,
  638|         "partial": partial,
  639|         "open": open_n,
  640|         "doc_stale_census_labels": stale,
  641|         "summary": (
  642|             f"Code surface: {closed}/{n} CLOSED · {partial}/{n} PARTIAL · {open_n}/{n} OPEN. "
  643|             f"Doc alignment: {stale}/{n} STALE_CENSUS labels. "
  644|             "FC1-A structure + FC1-D rolling volregime production binds applied. "
  645|             "RR/Zone remain PIT_UNCLEAN (separate economic-admissibility machine). "
  646|             "No economic authority claimed."
  647|         ),
  648|         "CANONICAL_FEATURE_CODE_SURFACE_STATUS": (
  649|             "CLOSED" if closed == n and partial == 0 and open_n == 0 and stale == 0 else "NOT_CLOSED"
  650|         ),
  651|         "blocked_for_canonical_feature_surface_closure": (
  652|             []
  653|             if closed == n and partial == 0 and open_n == 0 and stale == 0
  654|             else [
  655|                 *(["residual PARTIAL code rows"] if partial else []),
  656|                 *(["residual OPEN code rows"] if open_n else []),
  657|                 *(["re-export lineage census (STALE_CENSUS labels)"] if stale else []),
  658|             ]
  659|         ),
  660|         "blocked_for_economic_use_of_existing_artifacts": [
  661|             "RR PIT_UNCLEAN_CENTERED_SWINGS — no promote/re-enable without causal revalidation",
  662|             "Zone PIT_UNCLEAN_CENTERED_SWINGS — same provenance rule",
  663|             "Causal dataset regeneration / revalidation before promotion of structure-sensitive models",
  664|             "Existing model-specific lineage defects and §6.5 marginal-value requirements",
  665|         ],
  666|         "ready_for": [
  667|             "PIT-correct batch production structure vectors (FC1-A)",
  668|             "PIT-correct production volatility_regime rolling causal (FC1-D)",
  669|             "Live delayed-confirmed structure via FeatureStore",
  670|             "Research use of *_centered_batch / volatility_regime_global_batch",
  671|             "wick_size as exact FM-002 candle_range alias (ontology)",
  672|         ],
  673|         "note_separation": (
  674|             "Feature-surface closure and artifact economic admissibility are separate. "
  675|             "Closing the 38-feature code surface does NOT authorize RR/Zone reuse or imply edge."
  676|         ),
  677|     }
TRIVIAL (omitted, <= 4 lines): _write_sites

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


============================== PACKET D-0083 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0083 (tier D) - root scripts.analysis.feature_surface_closure_audit:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _to_md
- Called from: scripts.analysis.feature_surface_closure_audit:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_surface_closure_audit:_to_md  (scripts/analysis/feature_surface_closure_audit.py:680-812)
  680| def _to_md(audit: dict) -> str:
  681|     r = audit["rollup"]
  682|     v = audit["closure_verdict"]
  683|     lines = [
  684|         "# Feature Surface Closure Audit — 38 Canonical Features",
  685|         "",
  686|         f"_Generated {audit['generated_at']} · ACTIVE_VERSION=`{audit['active_version']}` · read-only synthesis._",
  687|         "",
  688|         "## Verdict",
  689|         "",
  690|         f"**{v['summary']}**",
  691|         "",
  692|         "### Ready for",
  693|         *[f"- {x}" for x in v["ready_for"]],
  694|         "",
  695|         "### Blocked for CANONICAL FEATURE-SURFACE CLOSURE",
  696|         *(
  697|             [f"- {x}" for x in v.get("blocked_for_canonical_feature_surface_closure") or []]
  698|             or ["- *(none — see rollup for residual PARTIAL/OPEN if any)*"]
  699|         ),
  700|         "",
  701|         "### Blocked for ECONOMIC USE OF EXISTING ARTIFACTS",
  702|         *(
  703|             [f"- {x}" for x in v.get("blocked_for_economic_use_of_existing_artifacts") or []]
  704|         ),
  705|         "",
  706|         f"> {v.get('note_separation', '')}",
  707|         "",
  708|         "## Schema",
  709|         "",
  710|         f"- dim={audit['schema']['canonical_feature_dim']} · "
  711|         f"schema_hash={audit['schema']['schema_hash_md5']} · "
  712|         f"order_hash={audit['schema']['feature_order_hash']}",
  713|         "",
  714|         "## Rollup",
  715|         "",
  716|         f"| Metric | Value |",
  717|         f"|---|---:|",
  718|         f"| CLOSED (code) | {r['closure_status_counts'].get('CLOSED', 0)} |",
  719|         f"| PARTIAL_* (code) | {sum(v for k,v in r['closure_status_counts'].items() if k.startswith('PARTIAL'))} |",
  720|         f"| OPEN_* (code) | {sum(v for k,v in r['closure_status_counts'].items() if k.startswith('OPEN'))} |",
  721|         f"| Doc STALE_CENSUS | {r.get('doc_alignment_counts', {}).get('STALE_CENSUS', 0)} |",
  722|         f"| Ontology hits | {r['n_ontology_hits']}/38 |",
  723|         f"| Identity-registry hits | {r['n_identity_registry_hits']}/38 |",
  724|         f"| Write-site hits | {r['n_with_write_sites']}/38 |",
  725|         f"| RR active dims | {r['n_rr_active_dims']}/38 |",
  726|         f"| Features with artifact flags | {r.get('n_with_artifact_flags', 0)} |",
  727|         "",
  728|         "### Code-closure status histogram",
  729|         "",
  730|         "```json",
  731|         json.dumps(r["closure_status_counts"], indent=2),
  732|         "```",
  733|         "",
  734|         "### PIT class — census vs effective (FC1-A overlay)",
  735|         "",
  736|         "| Class | Census (2026-07-10) | Effective (post-FC1-A) |",
  737|         "|---|---:|---:|",
  738|     ]
  739|     all_pit = sorted(set(r["pit_class_census_counts"]) | set(r["pit_class_effective_counts"]))
  740|     for c in all_pit:
  741|         lines.append(
  742|             f"| `{c}` | {r['pit_class_census_counts'].get(c, 0)} | "
  743|             f"{r['pit_class_effective_counts'].get(c, 0)} |"
  744|         )
  745|     lines += [
  746|         "",
  747|         "## FC1-A status",
  748|         "",
  749|         f"- contract: **{audit['fc1a_status']['contract_status']}**",
  750|         f"- change: `{audit['fc1a_status']['implementation_change_id']}`",
  751|         f"- finding: {audit['fc1a_status']['finding']}",
  752|         f"- structure remapped: {', '.join(f'`{x}`' for x in audit['fc1a_status']['structure_features_remapped'])}",
  753|         f"- ledger importance: {audit['fc1a_status']['ledger_importance']}",
  754|         "",
  755|         "## Families",
  756|         "",
  757|         "| Family | n | code statuses | doc |",
  758|         "|---|---:|---|---|",
  759|     ]
  760|     for fam, info in audit["families"].items():
  761|         lines.append(
  762|             f"| `{fam}` | {info['n']} | `{info['status_counts']}` | `{info.get('doc_alignment', {})}` |"
  763|         )
  764|     lines += [
  765|         "",
  766|         "## Per-feature matrix",
  767|         "",
  768|         "| # | Feature | PIT effective | Code closure | Doc | Ontology | RR | Zone Σ|w| | FC1-A |",
  769|         "|---:|---|---|---|---|---|---|---:|---|",
  770|     ]
  771|     for f in audit["features"]:
  772|         ont = f["closure"].get("ontology", "—")
  773|         if ont == "N_A":
  774|             ont = "—"
  775|         elif ont == "IN_SCOPE_HIT":
  776|             ont = "Y"
  777|         elif ont == "IN_SCOPE_MISS":
  778|             ont = "MISS"
  779|         rr = f["model_exposure"].get("rr_active")
  780|         rr_s = "Y" if rr else ("N" if rr is False else "—")
  781|         zw = f["model_exposure"].get("zone_weight_mass_sum")
  782|         zw_s = f"{zw:.3f}" if isinstance(zw, (int, float)) else "—"
  783|         fc = "Y" if f["fc1a_overlay"].get("fc1a_applies") else "—"
  784|         doc = f["closure"].get("doc_alignment", "—")
  785|         lines.append(
  786|             f"| {f['index']} | `{f['name']}` | `{f['pit_class_effective']}` | "
  787|             f"**{f['closure_status']}** | {doc} | {ont} | {rr_s} | {zw_s} | {fc} |"
  788|         )
  789|     lines += [
  790|         "",
  791|         "## Open remediations (adjacent surface)",
  792|         "",
  793|         "```json",
  794|         json.dumps(audit["open_remediations"], indent=2, default=str)[:4000],
  795|         "```",
  796|         "",
  797|         "## Sources",
  798|         "",
  799|     ]
  800|     for k, v in audit["sources"].items():
  801|         lines.append(f"- **{k}:** `{v}`")
  802|     lines += [
  803|         "",
  804|         "## Method notes",
  805|         "",
  806|         "1. **Read-only** — no `src/` or config mutation; synthesizes dated artifacts.",
  807|         "2. **FC1-A overlay** updates *effective* PIT for the structure family; census file remains historical (DOC_STALE flag).",
  808|         "3. **CLOSED** requires schema + lineage + producer + no blocking issue; ontology gaps and stale docs yield PARTIAL.",
  809|         "4. **Authority:** architecture/governance surface hygiene only — no ΔG001 claim.",
  810|         "",
  811|     ]
  812|     return "\n".join(lines)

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


============================== PACKET D-0087 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0087 (tier D) - root scripts.analysis.feature_trace_report:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _render_header -> _render_pipeline_stage_ledger -> _stage_group_title -> _build_bar_record [i] -> _build_feature_entry -> _citation_for -> _interpret -> _parse_numeric_bounds
- Called from: scripts.analysis.feature_trace_report:_render_bar_markdown, scripts.analysis.feature_trace_report:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_trace_report:_render_header  (scripts/analysis/feature_trace_report.py:902-954)
  902| def _render_header(args, csv_path: Path, csv_sha256: str, prod_version: str, first_valid: dict,
  903|                    n_total_rows: int, stage_provenance: dict) -> str:
  904|     lines = []
  905|     lines.append("# XAUUSD M15 Feature Explainability Trace")
  906|     lines.append("")
  907|     lines.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
  908|     lines.append(f"Source CSV: `{csv_path}` (SHA-256: `{csv_sha256}`), {n_total_rows} total rows")
  909|     lines.append(f"Active production config: `{prod_version}`")
  910|     lines.append(f"Canonical feature schema version: v{SCHEMA_VERSION} ({len(CANONICAL_FEATURES)}-dim)")
  911|     lines.append(f"Bars rendered: {args.start_bar}-{args.end_bar} (1-based; bar 1 = the first CSV "
  912|                  "data row after the header, in original chronological order, no sampling/skipping)")
  913|     lines.append("")
  914|     lines.append(
  915|         "**Warmup-gap policy:** the real pipeline's `finalize()` step drops every row where any "
  916|         "canonical feature is still NaN (rolling-window warmup) -- this would silently delete the "
  917|         "early bars this report shows. This report calls the same `compute_*`/`promote_*` methods "
  918|         "`FeaturePipeline.run()` calls, in the same order, over the COMPLETE dataset, but never "
  919|         "calls `finalize()`. Any feature still NaN at a bar is rendered as the literal string "
  920|         "`NOT_YET_AVAILABLE (warmup: needs N bars, have M)` -- never a fabricated number."
  921|     )
  922|     lines.append("")
  923|     gaps = {n: fv for n, fv in first_valid.items() if fv is not None and fv > 0}
  924|     if gaps:
  925|         lines.append("**Warmup gaps within the rendered window** (computed from the real pipeline "
  926|                      "output via `Series.first_valid_index()`, not hardcoded):")
  927|         for name, fv in sorted(gaps.items(), key=lambda kv: kv[1]):
  928|             lines.append(f"  - `{name}`: NaN through bar {fv}, first valid at bar {fv + 1}")
  929|     else:
  930|         lines.append("**Warmup gaps within the rendered window:** none -- every rendered bar has "
  931|                      "all 39 canonical features populated.")
  932|     lines.append("")
  933|     lines.append(
  934|         "Interpretation-text provenance tags: `[ONTOLOGY]` = exact enumerated-state match from "
  935|         "`configs/formulas/market_ontology.yaml`; `[HEURISTIC-BUCKET]` = ontology-authored high/low "
  936|         "text, selected by a heuristic (bounds midpoint or full-dataset percentile rank) -- only the "
  937|         "*selection* is heuristic, the sentence itself is ontology text; `[SCRIPT-NOTE]` = the 5 raw "
  938|         "OHLCV columns only (no ontology entry -- they are base inputs, not derived quantities)."
  939|     )
  940|     lines.append("")
  941|     lines.append(
  942|         "**Two DISTINCT lineage views in this report -- do not conflate them.** The per-feature "
  943|         "*dependency tree* below is the ontology's DECLARED (semantic) lineage: what a feature "
  944|         "means it depends on. The *Pipeline Stage Column Ledger* right below is the ACTUAL column "
  945|         "materialization order. These can differ: `trend_strength_z` declares `close` directly (the "
  946|         "semantic dependency), but the pipeline actually computes it through the materialized chain "
  947|         "`ma_20 -> ma_slope_20 -> trend_strength_z` across two separate stage functions. Presenting "
  948|         "either view as the other would be exactly the kind of overclaim this report exists to avoid."
  949|     )
  950|     lines.append("")
  951|     lines.extend(_render_pipeline_stage_ledger(stage_provenance))
  952|     lines.append("---")
  953|     lines.append("")
  954|     return "\n".join(lines)

### scripts.analysis.feature_trace_report:_render_pipeline_stage_ledger  (scripts/analysis/feature_trace_report.py:867-899)
  867| def _render_pipeline_stage_ledger(stage_provenance: dict) -> list:
  868|     """Global, once-per-report section: which pipeline stage introduces / rewrites which columns.
  869| 
  870|     Cross-feature by nature (a stage introduces many columns at once), so it does NOT belong in a
  871|     per-bar per-feature entry -- rendered once, here, in the header.
  872|     """
  873|     by_stage: dict = {}
  874|     rewrites: dict = {}
  875|     for col, prov in stage_provenance.items():
  876|         idx = prov["born_stage_index"] or 0
  877|         by_stage.setdefault(idx, []).append(col)
  878|         for m in prov["rewritten_by"]:
  879|             rewrites.setdefault(m["stage_index"], []).append((col, m["stage_name"]))
  880| 
  881|     lines = ["## Pipeline Stage Column Ledger", ""]
  882|     lines.append(
  883|         "Empirically detected from the real stage loop (column existence + value diffs across "
  884|         "consecutive stage snapshots over the RENDERED bars) -- not asserted from the ontology. "
  885|         "`FeaturePipeline.run()`'s real call order: " + " -> ".join(PIPELINE_STAGES) + "."
  886|     )
  887|     lines.append("")
  888|     # Union of both maps' keys: a stage that introduces ZERO new columns (e.g. promote_volume_spike,
  889|     # which only rewrites the pre-existing volume_spike column) must still get a line so its
  890|     # rewrite is visible -- iterating by_stage alone silently drops exactly that case.
  891|     for idx in sorted(set(by_stage) | set(rewrites)):
  892|         cols = sorted(by_stage.get(idx, []))
  893|         intro = f"introduces `{', '.join(cols)}`" if cols else "introduces no new columns"
  894|         lines.append(f"- **{_stage_group_title(idx)}**: {intro}")
  895|         for rw_col, rw_stage in rewrites.get(idx, []):
  896|             lines.append(f"    - rewrites `{rw_col}` (previously born earlier; value changes "
  897|                          "detected across the rendered bars)")
  898|     lines.append("")
  899|     return lines

### scripts.analysis.feature_trace_report:_build_bar_record  (scripts/analysis/feature_trace_report.py:749-779)
  749| def _build_bar_record(bar_number: int, row: "pd.Series", ontology_index: dict, rank_lookup: "pd.Series",
  750|                        cfg: dict, ont: dict, first_valid: dict, snap_vol_seed, snap_pre_norm_trend,
  751|                        csv_path: Path, csv_sha256: str, prod_version: str, lineage: dict,
  752|                        stage_provenance: dict, col_first_valid: dict) -> dict:
  753|     features = {}
  754|     for name in CANONICAL_FEATURES:
  755|         features[name] = _build_feature_entry(
  756|             name, row, ontology_index, rank_lookup, cfg, ont, bar_number, first_valid,
  757|             snap_vol_seed, snap_pre_norm_trend, lineage, stage_provenance, col_first_valid,
  758|         )
  759|     canonical_vector = [features[n]["value"] for n in CANONICAL_FEATURES]
  760|     ts = row["timestamp"]
  761|     ts_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
  762|     return {
  763|         "schema_version": SCHEMA_VERSION,
  764|         "generator": "scripts/analysis/feature_trace_report.py",
  765|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  766|         "source_csv": str(csv_path),
  767|         "source_csv_sha256": csv_sha256,
  768|         "prod_config_version": prod_version,
  769|         "bar_number": bar_number,
  770|         "row_index_0based": bar_number - 1,
  771|         "timestamp": ts_str,
  772|         "ohlcv": {
  773|             "open": _to_native(row["open"]), "high": _to_native(row["high"]),
  774|             "low": _to_native(row["low"]), "close": _to_native(row["close"]),
  775|             "volume": _to_native(row["volume"]),
  776|         },
  777|         "features": features,
  778|         "canonical_vector": canonical_vector,
  779|     }

### scripts.analysis.feature_trace_report:_build_feature_entry  (scripts/analysis/feature_trace_report.py:670-746)
  670| def _build_feature_entry(name: str, row: "pd.Series", ontology_index: dict, rank_lookup: "pd.Series",
  671|                           cfg: dict, ont: dict, bar_number: int, first_valid: dict,
  672|                           snap_vol_seed, snap_pre_norm_trend, lineage: dict,
  673|                           stage_provenance: dict, col_first_valid: dict) -> dict:
  674|     citation = _citation_for(name, ontology_index)
  675|     raw_value = row[name]
  676|     is_nan = raw_value != raw_value
  677|     warmup_gap = None
  678|     if is_nan:
  679|         fv = first_valid[name]
  680|         warmup_gap = f"NOT_YET_AVAILABLE (warmup: needs {fv + 1} bars, have {bar_number})"
  681|         interpretation_text, interpretation_class = (
  682|             "(warmup -- not yet computable; see warmup_gap)", "SCRIPT-NOTE",
  683|         )
  684|     else:
  685|         interpretation_text, interpretation_class = _interpret(name, float(raw_value), citation, rank_lookup)
  686| 
  687|     intermediates = []
  688|     if not citation["is_raw_input"]:
  689|         for dep in (citation["spec"].get("depends_on") or []):
  690|             dep_val, dep_note = _dependency_value(dep, row)
  691|             intermediates.append({"name": dep, "value": _to_native(dep_val), "note": dep_note})
  692| 
  693|     cross_val, cross_matches = (None, None) if is_nan else _cross_check(name, citation, row, cfg, ont)
  694| 
  695|     # ── Dependency tree (items 1, 3, 5): grounds at base_inputs; raises if it doesn't. ──
  696|     dep_tree = _build_dep_tree(name, row, lineage)
  697|     unresolved = _tree_unresolved_leaves(dep_tree)
  698|     if unresolved:
  699|         raise RuntimeError(
  700|             f"feature_trace_report: dependency tree for '{name}' has unresolved leaf node(s) "
  701|             f"{unresolved} that are neither materialized columns nor declared base_inputs. "
  702|             "This must be fixed in market_ontology.yaml (depends_on / base_inputs), never "
  703|             "silently truncated."
  704|         )
  705|     declared_depth = (citation.get("spec") or {}).get("lineage", {}).get("derivation_depth")
  706| 
  707|     # ── Created-by / modified-by (items 2, 4): empirically detected from the real stage loop. ──
  708|     prov = stage_provenance.get(name, {"born_stage_index": None, "born_stage_name": None,
  709|                                         "rewritten_by": []})
  710|     created_by = {
  711|         "function": (f"FeaturePipeline.{prov['born_stage_name']}" if prov["born_stage_name"]
  712|                      else "raw input (predates the pipeline)"),
  713|         "stage_index": prov["born_stage_index"],
  714|         "stage_name": prov["born_stage_name"],
  715|         "column": name,
  716|     }
  717| 
  718|     # ── Birth certificate (item 6): first available bar + a DERIVED (not asserted) reason. ──
  719|     birth_cert = _birth_certificate(name, citation, lineage, first_valid, col_first_valid, cfg)
  720| 
  721|     entry = {
  722|         "vector_index": FEATURE_INDEX_MAP[name],
  723|         "formula": citation["formula"] or citation["note"],
  724|         "source": citation["source"],
  725|         "ontology_id": citation["id"],
  726|         "value": None if is_nan else _to_native(raw_value),
  727|         "warmup_gap": warmup_gap,
  728|         "intermediates": intermediates,
  729|         "normalization_method": _normalization_method(name, cfg),
  730|         "interpretation": interpretation_text,
  731|         "interpretation_class": interpretation_class,
  732|         "cross_check_value": cross_val,
  733|         "cross_check_matches": cross_matches,
  734|         "dependency_tree": dep_tree,
  735|         "dependency_fm_ids": _tree_fm_ids(dep_tree),
  736|         "declared_derivation_depth": declared_depth,
  737|         "computed_tree_depth": _tree_depth(dep_tree),
  738|         "created_by": created_by,
  739|         "modified_by_stages": prov["rewritten_by"],
  740|         "birth_certificate": birth_cert,
  741|     }
  742|     if name == "trend_strength_z" and snap_pre_norm_trend is not None:
  743|         entry["pre_normalization_raw_value"] = _to_native(snap_pre_norm_trend.iloc[row.name])
  744|     if name == "volume_spike" and snap_vol_seed is not None:
  745|         entry["pre_normalization_seed_value"] = _to_native(snap_vol_seed.iloc[row.name])
  746|     return entry

### scripts.analysis.feature_trace_report:_citation_for  (scripts/analysis/feature_trace_report.py:135-160)
  135| def _citation_for(name: str, ontology_index: dict) -> dict:
  136|     if name in RAW_OHLCV_NOTES:
  137|         return {
  138|             "is_raw_input": True, "section": "base_input",
  139|             "formula": None, "source": RAW_OHLCV_SOURCE, "id": None,
  140|             "note": RAW_OHLCV_NOTES[name], "spec": {},
  141|         }
  142|     entry = ontology_index[name]
  143|     spec = entry["spec"]
  144|     section = entry["section"]
  145|     if section == "feature_compositions":
  146|         # feature_compositions entries declare numerator/denominator/bounded instead of a
  147|         # formula/impl string -- construct the citation from those declared fields.
  148|         num, den, bounded = spec.get("numerator"), spec.get("denominator"), spec.get("bounded")
  149|         formula = f"{num} / {den}" + (f", bounded {bounded}" if bounded else "")
  150|         source = f"features.registry.compute_composition (numerator={num}, denominator={den})"
  151|         return {
  152|             "is_raw_input": False, "section": section,
  153|             "formula": formula, "source": source, "id": spec.get("id"),
  154|             "note": None, "spec": spec,
  155|         }
  156|     return {
  157|         "is_raw_input": False, "section": section,
  158|         "formula": spec.get("formula"), "source": spec.get("impl"), "id": spec.get("id"),
  159|         "note": None, "spec": spec,
  160|     }

### scripts.analysis.feature_trace_report:_interpret  (scripts/analysis/feature_trace_report.py:497-531)
  497| def _interpret(name: str, value: float, citation: dict, rank_lookup: "pd.Series"):
  498|     if citation["is_raw_input"]:
  499|         return citation["note"], "SCRIPT-NOTE"
  500|     spec = citation["spec"]
  501|     states = spec.get("states") or []
  502|     if states:
  503|         for st in states:
  504|             try:
  505|                 if float(st["value"]) == float(value):
  506|                     return f"{st['name']} -- {st['description']}", "ONTOLOGY"
  507|             except (TypeError, ValueError):
  508|                 continue
  509|         return f"(bar value {value!r} matched no declared state for {name})", "SCRIPT-NOTE"
  510|     interp = (spec.get("semantics") or {}).get("interpretation") or {}
  511|     high_txt, low_txt = interp.get("high"), interp.get("low")
  512|     if not (high_txt or low_txt):
  513|         return "(ontology declares no interpretation text for this feature)", "SCRIPT-NOTE"
  514|     bounds = _parse_numeric_bounds(spec)
  515|     if bounds is not None:
  516|         lo, hi = bounds
  517|         mid = (lo + hi) / 2.0
  518|         chosen = high_txt if value >= mid else low_txt
  519|         note = f"(bar value {value:.6g} vs declared range [{lo:g}, {hi:g}], midpoint {mid:g})"
  520|     else:
  521|         pct = rank_lookup.get(name)
  522|         if pct is None or pct != pct:
  523|             chosen, note = (high_txt or low_txt or ""), "(no full-dataset percentile available)"
  524|         else:
  525|             chosen = high_txt if pct >= 0.5 else low_txt
  526|             note = f"(bar value ranks at the {pct * 100:.1f} percentile of this feature's full-dataset distribution)"
  527|     text = f"{chosen} {note}"
  528|     caveat = interp.get("caveat")
  529|     if caveat:
  530|         text += f" CAVEAT: {caveat}"
  531|     return text, "HEURISTIC-BUCKET"

### scripts.analysis.feature_trace_report:_parse_numeric_bounds  (scripts/analysis/feature_trace_report.py:477-494)
  477| def _parse_numeric_bounds(spec: dict):
  478|     for key in ("clip", "bounded"):
  479|         val = spec.get(key)
  480|         if isinstance(val, (list, tuple)) and len(val) == 2:
  481|             try:
  482|                 return float(val[0]), float(val[1])
  483|             except (TypeError, ValueError):
  484|                 pass
  485|     bounds = spec.get("bounds")
  486|     if isinstance(bounds, str):
  487|         s = bounds.strip()
  488|         if s.startswith("[") and s.endswith("]"):
  489|             try:
  490|                 lo_s, hi_s = s[1:-1].split(",")
  491|                 return float(lo_s), float(hi_s)
  492|             except ValueError:
  493|                 return None
  494|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_trace_report:_to_native  scripts/analysis/feature_trace_report.py:651  `def _to_native(v):`
- scripts.analysis.feature_trace_report:_dependency_value  scripts/analysis/feature_trace_report.py:369  `def _dependency_value(dep: str, row: "pd.Series"):`  - Returns (value_or_None, note_or_None). Never fabricates -- a genuinely unrecoverable
- scripts.analysis.feature_trace_report:_cross_check  scripts/analysis/feature_trace_report.py:539  `def _cross_check(name: str, citation: dict, row: "pd.Series", cfg: dict, ont: dict):`
- scripts.analysis.feature_trace_report:_build_dep_tree  scripts/analysis/feature_trace_report.py:215  `def _build_dep_tree(name: str, row: "pd.Series", lineage: dict, _depth: int = 0,`  - Recursive dependency tree with this bar's ACTUAL value substituted at every node.
- scripts.analysis.feature_trace_report:_tree_unresolved_leaves  scripts/analysis/feature_trace_report.py:272  `def _tree_unresolved_leaves(node: dict) -> list:`  - Leaf nodes that are NOT declared base_inputs -- i.e. the tree failed to ground.
- scripts.analysis.feature_trace_report:_birth_certificate  scripts/analysis/feature_trace_report.py:424  `def _birth_certificate(name: str, citation: dict, lineage: dict, first_valid: dict,`
- scripts.analysis.feature_trace_report:_normalization_method  scripts/analysis/feature_trace_report.py:315  `def _normalization_method(name: str, cfg: dict) -> str:`
- scripts.analysis.feature_trace_report:_tree_fm_ids  scripts/analysis/feature_trace_report.py:251  `def _tree_fm_ids(node: dict) -> list:`  - Flat, de-duplicated FM-id list for every node BELOW the root (discovery order).
- scripts.analysis.feature_trace_report:_tree_depth  scripts/analysis/feature_trace_report.py:247  `def _tree_depth(node: dict) -> int:`
TRIVIAL (omitted, <= 4 lines): _stage_group_title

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


============================== PACKET D-0094 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0094 (tier D) - root scripts.analysis.gate2b_adjudication:RB
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RB -> row [i] -> main [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gate2b_adjudication:main  (scripts/analysis/gate2b_adjudication.py:326-391)
  326| def main() -> int:
  327|     cen = [json.loads(l) for l in CENSUS.read_text(encoding="utf-8").splitlines() if l.strip()]
  328|     gov = [r for r in cen if r["derivation_id_or_null"]]
  329|     out, missing = [], []
  330|     used = set()
  331|     for r in sorted(gov, key=lambda r: (r["file"], r["line_span"][0], r["occurrence_id"])):
  332|         key = None
  333|         for (fs, ln, sym), t in T.items():
  334|             if r["file"].endswith(fs) and r["line_span"][0] == ln and r["target_symbol"] == sym:
  335|                 key = (fs, ln, sym)
  336|                 break
  337|         if key is None:
  338|             missing.append(f'{r["file"]}:{r["line_span"][0]}::{r["target_symbol"]}')
  339|             continue
  340|         t = T[key]
  341|         used.add(key)
  342|         out.append({
  343|             "derivation_id": r["derivation_id_or_null"],
  344|             "occurrence_id": r["occurrence_id"],
  345|             "file": r["file"], "line": r["line_span"][0],
  346|             "enclosing_qualname": r["enclosing_qualname"],
  347|             "target_symbol": r["target_symbol"],
  348|             "census_form": r["feature_candidate"], "census_flags": r.get("flags", []),
  349|             "semantic_relation": t["relation"],
  350|             "semantic_family_id": t["family"],
  351|             "implementation_variant": t["variant"],
  352|             "zero_range_policy": t["zero_range_policy"],
  353|             **t["reach"],
  354|             "evidence": t["evidence"],
  355|             "hypothesis_comparison": t["hypothesis_comparison"],
  356|             "contradiction_status": t["contradiction_status"],
  357|             "gate5_followup": t["gate5_followup"],
  358|         })
  359|     with OUT.open("w", encoding="utf-8") as fh:
  360|         for rec in out:
  361|             fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
  362| 
  363|     fams: dict = {}
  364|     for rec in out:
  365|         f = rec["semantic_family_id"]
  366|         if f == "-":
  367|             continue
  368|         d = fams.setdefault(f, {"family_id": f, "member_site_ids": [], "variants": {}})
  369|         d["member_site_ids"].append(rec["derivation_id"])
  370|         d["variants"].setdefault(rec["implementation_variant"], []).append(rec["derivation_id"])
  371|     FAMOUT.write_text(json.dumps({
  372|         "_doc": "F-049 Gate-2B FAMILY + IMPLEMENTATION_VARIANT registries (derived from the adjudication artifact).",
  373|         "family_count": len(fams),
  374|         "variant_count": sum(len(d["variants"]) for d in fams.values()),
  375|         "families": fams}, indent=1), encoding="utf-8")
  376| 
  377|     from collections import Counter
  378|     print("governed:", len(gov), "| adjudicated:", len(out), "| missing:", len(missing))
  379|     for m in missing:
  380|         print("  MISSING:", m)
  381|     print("relations:", dict(Counter(r["semantic_relation"] for r in out)))
  382|     print("families:", len(fams), "| variants:", sum(len(d["variants"]) for d in fams.values()))
  383|     print("hypothesis:", dict(Counter(r["hypothesis_comparison"] for r in out)))
  384|     unk = Counter()
  385|     for rec in out:
  386|         for dim in ("runtime_reachable","decision_reachable","research_reachable","training_reachable","artifact_reachable"):
  387|             if rec[dim] == "UNKNOWN":
  388|                 unk[dim] += 1
  389|     print("UNKNOWN reachability by dim:", dict(unk))
  390|     print("gate5 followups:", sum(1 for r in out if r["gate5_followup"]))
  391|     return 0 if not missing else 1
TRIVIAL (omitted, <= 4 lines): RB, row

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


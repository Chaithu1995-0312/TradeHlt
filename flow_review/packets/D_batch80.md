EPIC-86 TIER D batch 80 (wave D2): 10 flows, ~1393 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0571 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0571 (tier D) - root scripts.research.transition_information:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> _analyze -> _targets -> _pooled
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-040: The volatility-EXPANSION / compression→expansion TRANSITION channel (F-030's untested successor) is INFORMATIVE but NOT economically consuma

CODE (only these functions are under review; STUBS are context only)
### scripts.research.transition_information:main  (scripts/research/transition_information.py:161-212)
  161| def main(argv=None) -> int:
  162|     ap = argparse.ArgumentParser(prog="transition_information",
  163|                                  description="Stage-1 information gate (Program 4b/4c/4d)")
  164|     ap.add_argument("--permutations", type=int, default=2000)
  165|     ap.add_argument("--out", default="results/research/candle_state")
  166|     args = ap.parse_args(argv)
  167| 
  168|     builder = MultiTFConjunctionBuilder(CandleStateEncoder(atr_period=ATR_PERIOD))
  169| 
  170|     loaded = {sym: _load(sym) for sym in CRYPTO + FX}
  171|     per_instrument: dict[str, dict] = {}
  172|     for sym in CRYPTO + FX:
  173|         safe_print(f"  analyzing {sym} ...")
  174|         per_instrument[sym] = _analyze(sym, loaded[sym], builder, args.permutations)
  175| 
  176|     crypto_pool = _pooled(CRYPTO, loaded, builder, args.permutations, "crypto")
  177|     fx_pool = _pooled(FX, loaded, builder, args.permutations, "fx")
  178| 
  179|     # Cross-market verdict per program (pooled-group Stage-1 pass).
  180|     cross: dict[str, str] = {}
  181|     for prog in PROGRAMS:
  182|         cross[prog] = cross_market(crypto_pool[prog]["stage1_pass"], fx_pool[prog]["stage1_pass"])
  183| 
  184|     body = {
  185|         "frozen_thresholds": {"permutation_alpha": 0.05, "mi_retention_min": 0.5,
  186|                               "half_life_min_bars": 4, "theta": THETA, "k_decision": K_DECISION},
  187|         "permutations": args.permutations,
  188|         "horizons": HORIZONS,
  189|         "crypto_symbols": CRYPTO,
  190|         "fx_symbols": FX,
  191|         "per_instrument": per_instrument,
  192|         "pooled": {"crypto": crypto_pool, "fx": fx_pool},
  193|         "cross_market": cross,
  194|     }
  195| 
  196|     out_dir = Path(args.out)
  197|     write_report(out_dir, "transition_information", body, include_body_sha256=False)
  198| 
  199|     # Console summary.
  200|     safe_print("\nSTAGE-1 INFORMATION GATE — pooled cross-market verdict (frozen thresholds)\n")
  201|     safe_print(f"| {'Program':22s} | {'crypto p':>9s} | {'crypto HL':>9s} | {'crypto ret':>10s} | "
  202|                f"{'fx p':>8s} | {'verdict':14s} |")
  203|     for prog in PROGRAMS:
  204|         c, f = crypto_pool[prog], fx_pool[prog]
  205|         safe_print(f"| {prog:22s} | {c['decision_p_value']:9.4f} | "
  206|                    f"{c['half_life']['half_life_bars']:9d} | {c['stability']['retention']:10.3f} | "
  207|                    f"{f['decision_p_value']:8.4f} | {cross[prog]:14s} |")
  208|     any_pass = any(v != "REJECTED" for v in cross.values())
  209|     safe_print(f"\nStage-1 survivors (-> Stage 2): "
  210|                f"{[p for p in PROGRAMS if cross[p] != 'REJECTED'] or 'none'}")
  211|     safe_print(f"-> {out_dir / 'transition_information.json'}")
  212|     return 0

### scripts.research.transition_information:_load  (scripts/research/transition_information.py:53-59)
   53| def _load(symbol: str) -> list:
   54|     from runtime.backtest_v2 import CandleLoader
   55|     path = _ROOT / "data" / f"{symbol}_M15.csv"
   56|     candles = list(CandleLoader(str(path), symbol).stream())
   57|     for i, c in enumerate(candles):
   58|         c.index = i
   59|     return candles

### scripts.research.transition_information:_analyze  (scripts/research/transition_information.py:72-105)
   72| def _analyze(symbol: str, candles, builder, n_perm: int) -> dict:
   73|     keys = builder.key_series(candles)
   74|     atrs = atr_per_bar(candles, ATR_PERIOD)
   75|     # M15 vol axis parsed from the conjunction key ("M15=DIR/VOL|...").
   76|     m15_vol = [k.split("|")[0].split("=")[1].split("/")[1] for k in keys]
   77|     years = np.asarray([c.timestamp.year for c in candles], dtype=int)
   78| 
   79|     per_program: dict[str, dict] = {}
   80|     for prog in PROGRAMS:
   81|         ig_curve: dict[int, float] = {}
   82|         for k in HORIZONS:
   83|             tgt, val = _targets(candles, atrs, keys, m15_vol, k)[prog]
   84|             ig_curve[k] = information_gain(keys, tgt, val)
   85| 
   86|         # decision horizon: permutation significance + stability (2024 train -> 2025 test)
   87|         tdec, vdec = _targets(candles, atrs, keys, m15_vol, K_DECISION)[prog]
   88|         p = permutation_p(keys, tdec, vdec, n_permutations=n_perm,
   89|                           name=f"transition:{prog}:{symbol}:k{K_DECISION}")
   90|         train_valid = vdec & (years == 2024)
   91|         test_valid = vdec & (years == 2025)
   92|         stab = mi_stability(keys, tdec, train_valid, keys, tdec, test_valid)
   93|         half = info_half_life(ig_curve)
   94|         n_dec = int(vdec.sum())
   95|         per_program[prog] = {
   96|             "n_decision": n_dec,
   97|             "ig_curve": {str(k): round(v, 6) for k, v in ig_curve.items()},
   98|             "decision_p_value": round(p, 6),
   99|             "decision_significant": bool(p <= 0.05),
  100|             "half_life": half,
  101|             "stability": stab,
  102|             # Stage-1 PASS requires ALL frozen gates (see pre-registration).
  103|             "stage1_pass": bool(p <= 0.05 and half["passed"] and stab["passed"] and n_dec >= 30),
  104|         }
  105|     return {"n_bars": len(candles), "programs": per_program}

### scripts.research.transition_information:_targets  (scripts/research/transition_information.py:62-69)
   62| def _targets(candles, atrs, keys, m15_vol, k):
   63|     """Return {program: (target, valid)} at horizon k."""
   64|     return {
   65|         "4b_vol_expansion": vol_expansion_target(atrs, k=k, theta=THETA),
   66|         "4b_range_expansion": range_expansion_target(candles, k=k, theta=THETA),
   67|         "4c_persistence": persistence_target(keys, k=k),
   68|         "4d_regime_transition": regime_transition_target(m15_vol, k=k),
   69|     }

### scripts.research.transition_information:_pooled  (scripts/research/transition_information.py:108-155)
  108| def _pooled(symbols: list[str], loaded: dict, builder, n_perm: int, label: str) -> dict:
  109|     """Pool conjunction cells + targets across a group (cells are instrument-agnostic tokens)."""
  110|     all_keys: list[str] = []
  111|     dec: dict[str, list] = {p: [] for p in PROGRAMS}
  112|     dec_valid: dict[str, list] = {p: [] for p in PROGRAMS}
  113|     years_all: list[int] = []
  114|     curve_acc: dict[str, dict[int, list]] = {p: {k: [] for k in HORIZONS} for p in PROGRAMS}
  115|     curve_val: dict[str, dict[int, list]] = {p: {k: [] for k in HORIZONS} for p in PROGRAMS}
  116| 
  117|     for sym in symbols:
  118|         candles = loaded[sym]
  119|         keys = builder.key_series(candles)
  120|         atrs = atr_per_bar(candles, ATR_PERIOD)
  121|         m15_vol = [k.split("|")[0].split("=")[1].split("/")[1] for k in keys]
  122|         all_keys.extend(keys)
  123|         years_all.extend(c.timestamp.year for c in candles)
  124|         for prog in PROGRAMS:
  125|             td, vd = _targets(candles, atrs, keys, m15_vol, K_DECISION)[prog]
  126|             dec[prog].extend(td.tolist())
  127|             dec_valid[prog].extend(vd.tolist())
  128|             for k in HORIZONS:
  129|                 tk, vk = _targets(candles, atrs, keys, m15_vol, k)[prog]
  130|                 curve_acc[prog][k].extend(tk.tolist())
  131|                 curve_val[prog][k].extend(vk.tolist())
  132| 
  133|     years_arr = np.asarray(years_all, dtype=int)
  134|     out: dict[str, dict] = {}
  135|     for prog in PROGRAMS:
  136|         td = np.asarray(dec[prog], dtype=np.int64)
  137|         vd = np.asarray(dec_valid[prog], dtype=bool)
  138|         ig_curve = {k: information_gain(all_keys, np.asarray(curve_acc[prog][k], dtype=np.int64),
  139|                                         np.asarray(curve_val[prog][k], dtype=bool)) for k in HORIZONS}
  140|         p = permutation_p(all_keys, td, vd, n_permutations=n_perm,
  141|                           name=f"transition:pooled:{label}:{prog}")
  142|         stab = mi_stability(all_keys, td, vd & (years_arr == 2024),
  143|                             all_keys, td, vd & (years_arr == 2025))
  144|         half = info_half_life(ig_curve)
  145|         n_dec = int(vd.sum())
  146|         out[prog] = {
  147|             "n_decision": n_dec,
  148|             "ig_curve": {str(k): round(v, 6) for k, v in ig_curve.items()},
  149|             "decision_p_value": round(p, 6),
  150|             "decision_significant": bool(p <= 0.05),
  151|             "half_life": half,
  152|             "stability": stab,
  153|             "stage1_pass": bool(p <= 0.05 and half["passed"] and stab["passed"] and n_dec >= 30),
  154|         }
  155|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.__init__  src/research/candle_state/mtf_conjunction.py:47  `def __init__(`
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.candle_state.info_robustness:cross_market  src/research/candle_state/info_robustness.py:89  `def cross_market(crypto_pass: bool, fx_pass: bool) -> str:`  - Pre-registered cross-market policy → UNIVERSAL | DOMAIN_SPECIFIC | REJECTED.
- research.provenance:write_report  src/research/provenance.py:190  `def write_report(`  - Write `body` -> `{stem}.json` (deterministic, sort_keys, indent=2 — no wall-clock, safe
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.candle_state.transition_target:atr_per_bar  src/research/candle_state/transition_target.py:25  `def atr_per_bar(candles: Sequence, period: int = 14) -> np.ndarray:`  - Trailing ATR at each bar (atr over the trailing `period`+1 window). atrs[t]=0 in warmup.
- research.candle_state.info_robustness:information_gain  src/research/candle_state/info_robustness.py:30  `def information_gain(cells: Sequence[str], target: np.ndarray, valid: np.ndarray) -> float:`  - IG (bits) of `target` given the partition `cells`, over valid bars only. 0.0 if empty.
- research.candle_state.info_robustness:permutation_p  src/research/candle_state/info_robustness.py:40  `def permutation_p(cells: Sequence[str], target: np.ndarray, valid: np.ndarray,`  - Add-one permutation p-value of the partition's IG (reuses the audited test).
- research.candle_state.info_robustness:mi_stability  src/research/candle_state/info_robustness.py:50  `def mi_stability(`  - IG on train vs test; retention = IG_test / IG_train. PASS iff retention ≥ MI_RETENTION_MIN.
- research.candle_state.info_robustness:info_half_life  src/research/candle_state/info_robustness.py:66  `def info_half_life(ig_by_horizon: dict[int, float], *, min_bars: int = HALF_LIFE_MIN_BARS) -> dict:`  - Decay curve of IG across horizons. half_life = largest horizon h with IG(h) ≥ 0.5·IG(h0)
- research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.key_series  src/research/candle_state/mtf_conjunction.py:95  `def key_series(self, m15_candles: Sequence) -> list[str]:`  - Per-bar conjunction `key` for an entire M15 series in O(n log n).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stream[2]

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


============================== PACKET D-0572 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0572 (tier D) - root scripts.research.tv_engine_odds:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): corpus_coverage -> naive_sum_comparison [i]
- Called from: scripts.research.tv_engine_odds:build_report
KNOWN (already recorded - do NOT re-report these):
- F-080: Engine-vs-TradingView OHLC agreement is exact everywhere except the daily-open bar — 30/30 divergences localize to one slot per trading day,

CODE (only these functions are under review; STUBS are context only)
### scripts.research.tv_engine_odds:corpus_coverage  (scripts/research/tv_engine_odds.py:303-327)
  303| def corpus_coverage(unique: dict, csv_path: str) -> dict:
  304|     """How much of the pinned month actually got compared.
  305| 
  306|     The odds are only as meaningful as the fraction of the corpus behind them,
  307|     so the coverage figure belongs next to the rate, not in a footnote.
  308|     """
  309|     engine_bars = load_engine_bars(_ROOT / csv_path)
  310|     corpus_ts = {ts.strftime("%Y-%m-%d %H:%M") for ts in engine_bars}
  311|     compared_m15 = {
  312|         b["broker"] for b in unique.values()
  313|         if b["interval_min"] == "15" and b["status"] in _COMPARABLE
  314|     }
  315|     uncovered = sorted(corpus_ts - compared_m15)
  316|     return {
  317|         "engine_csv": csv_path,
  318|         "corpus_m15_bars": len(corpus_ts),
  319|         "corpus_first_bar": min(corpus_ts) if corpus_ts else None,
  320|         "corpus_last_bar": max(corpus_ts) if corpus_ts else None,
  321|         "m15_bars_compared_vs_tv": len(compared_m15),
  322|         "coverage_fraction": (
  323|             round(len(compared_m15) / len(corpus_ts), 6) if corpus_ts else None
  324|         ),
  325|         "uncovered_bar_count": len(uncovered),
  326|         "uncovered_bars": uncovered,
  327|     }

### scripts.research.tv_engine_odds:naive_sum_comparison  (scripts/research/tv_engine_odds.py:330-372)
  330| def naive_sum_comparison(sidecars: list[dict], unique: dict) -> dict:
  331|     """Reproduce the overlapping per-shot sum, and show what it double-counted.
  332| 
  333|     This exists so the correction to F-080 is auditable rather than asserted:
  334|     the old number is recomputed here from the same inputs, next to the new one.
  335|     """
  336|     naive_compared = 0
  337|     naive_divergent = 0
  338|     per_shot = []
  339|     for d in sidecars:
  340|         shot = d.get("shot", {})
  341|         s = (d.get("engine_vs_tv") or {}).get("summary")
  342|         if not s:
  343|             continue
  344|         naive_compared += s.get("compared", 0)
  345|         naive_divergent += s.get("divergent", 0)
  346|         per_shot.append({
  347|             "shot": shot.get("name"),
  348|             "interval_min": str(shot.get("interval")),
  349|             "window": f"{shot.get('start')} -> {shot.get('end')} ({shot.get('clock')})",
  350|             "resolved_offset_hours": (d.get("clock") or {}).get("resolved_offset_hours"),
  351|             "clock_decisive": (d.get("clock") or {}).get("decisive"),
  352|             "compared": s.get("compared", 0),
  353|             "divergent": s.get("divergent", 0),
  354|         })
  355| 
  356|     comparable = [b for b in unique.values() if b["status"] in _COMPARABLE]
  357|     dedup_compared = len(comparable)
  358|     dedup_divergent = sum(1 for b in comparable if b["status"] == "DIVERGENT")
  359|     overlap_counts = Counter(len(set(b["shots"])) for b in unique.values())
  360| 
  361|     return {
  362|         "per_shot": per_shot,
  363|         "naive_sum": {"compared": naive_compared, "divergent": naive_divergent},
  364|         "deduplicated": {"compared": dedup_compared, "divergent": dedup_divergent},
  365|         "double_counted": {
  366|             "compared": naive_compared - dedup_compared,
  367|             "divergent": naive_divergent - dedup_divergent,
  368|         },
  369|         "bars_by_shot_multiplicity": {
  370|             f"covered_by_{k}_shots": v for k, v in sorted(overlap_counts.items())
  371|         },
  372|     }

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_engine_bars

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


============================== PACKET D-0574 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0574 (tier D) - root scripts.research.tv_structure_comparison:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_trace -> analyze_shot -> _to_iso -> _transitions -> _last_before_or_at
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.tv_structure_comparison:main  (scripts/research/tv_structure_comparison.py:158-188)
  158| def main() -> int:
  159|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  160|     ap.add_argument("--shots", default=",".join(DEFAULT_SHOTS))
  161|     ap.add_argument("--out", default="results/tv_structure_comparison/comparison.json")
  162|     args = ap.parse_args()
  163| 
  164|     trace = _load_trace()
  165|     narration = {}
  166|     if NARRATION_PATH.is_file():
  167|         narration = json.loads(NARRATION_PATH.read_text(encoding="utf-8"))
  168|     else:
  169|         print(f"WARNING: no narration file at {NARRATION_PATH} -- arm3/arm4 narration will be absent")
  170| 
  171|     names = [s.strip() for s in args.shots.split(",") if s.strip()]
  172|     results = [analyze_shot(name, trace, narration) for name in names]
  173| 
  174|     out_path = REPO / args.out
  175|     out_path.parent.mkdir(parents=True, exist_ok=True)
  176|     out_path.write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
  177|     print(f"wrote {out_path} ({len(results)} shots)")
  178| 
  179|     for r in results:
  180|         a1, a2, a4 = r["arm1_bars_vs_tv"], r["arm2_engine_vs_resolver"], r["arm4_till_this_time"]
  181|         print(f"\n{r['shot']}")
  182|         print(f"  Arm1 TV      : status={a1['status']} mean_err={a1['mean_abs_error']}")
  183|         print(f"  Arm2 eng/res : {a2['agree_n']}/{a2['bars_in_window']} = {a2['agreement_pct']}%  "
  184|               f"({len(a2['engine_transitions'])} eng transitions, {len(a2['resolver_transitions'])} resolver)")
  185|         print(f"  Arm4 till-T  : engine={a4['last_engine_transition']} "
  186|               f"resolver={a4['last_resolver_transition']} narrated={a4['last_narrated_structure']} "
  187|               f"-> {a4['classification']}")
  188|     return 0

### scripts.research.tv_structure_comparison:_load_trace  (scripts/research/tv_structure_comparison.py:52-60)
   52| def _load_trace() -> list[dict]:
   53|     if not TRACE_PATH.is_file():
   54|         raise SystemExit(f"construction trace missing: {TRACE_PATH} -- run Phase 3's emitter first")
   55|     out = []
   56|     with TRACE_PATH.open(encoding="utf-8") as f:
   57|         for line in f:
   58|             out.append(json.loads(line))
   59|     out.sort(key=lambda d: d["bar_index"])
   60|     return out

### scripts.research.tv_structure_comparison:analyze_shot  (scripts/research/tv_structure_comparison.py:88-155)
   88| def analyze_shot(name: str, trace: list[dict], narration: dict) -> dict:
   89|     sidecar_path = SHOTS_DIR / f"{name}.json"
   90|     if not sidecar_path.is_file():
   91|         raise SystemExit(f"shot sidecar missing: {sidecar_path}")
   92|     sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
   93|     shot = sidecar["shot"]
   94|     start_iso = _to_iso(shot["start"])
   95|     end_iso = _to_iso(shot["end"])
   96| 
   97|     window = [r for r in trace if start_iso <= r["timestamp"] <= end_iso]
   98|     live = [r for r in window if r.get("phase") == "LIVE"]
   99| 
  100|     agree_n = sum(1 for r in live if r.get("agree"))
  101|     total_n = len(live)
  102| 
  103|     eng_trans = _transitions(window, "engine_state_after")
  104|     ont_trans = _transitions(window, "ontology_state")
  105| 
  106|     last_eng = _last_before_or_at(eng_trans, end_iso)
  107|     last_ont = _last_before_or_at(ont_trans, end_iso)
  108| 
  109|     narr = narration.get(name)
  110|     last_narr = None
  111|     if narr and narr.get("last_structure_seen"):
  112|         ls = narr["last_structure_seen"]
  113|         last_narr = (ls.get("timestamp"), ls.get("label"))
  114| 
  115|     # Arm 4 classification.
  116|     if last_narr is None:
  117|         classification = "ABSENT"
  118|     else:
  119|         eng_state = last_eng[1] if last_eng else None
  120|         ont_state = last_ont[1] if last_ont else None
  121|         narr_label = (last_narr[1] or "").upper()
  122|         state_match = bool(eng_state) and eng_state.upper() in narr_label
  123|         if state_match:
  124|             # crude timing check: within 2 bars (30 min) of the narrated timestamp
  125|             classification = "AGREE"
  126|         elif ont_state and ont_state.upper() in narr_label:
  127|             classification = "STATE_DIVERGENT"  # narration matches resolver, not engine
  128|         else:
  129|             classification = "TIMING_DIVERGENT" if eng_trans or ont_trans else "STATE_DIVERGENT"
  130| 
  131|     ev = sidecar.get("engine_vs_tv") or {}
  132|     return {
  133|         "shot": name,
  134|         "window": {"start_broker": shot["start"], "end_broker": shot["end"]},
  135|         "arm1_bars_vs_tv": {
  136|             "status": ev.get("status"),
  137|             "bars_compared": (ev.get("summary") or {}).get("compared"),
  138|             "mean_abs_error": (ev.get("summary") or {}).get("mean_abs_error"),
  139|             "max_abs_error": (ev.get("summary") or {}).get("max_abs_error"),
  140|         },
  141|         "arm2_engine_vs_resolver": {
  142|             "bars_in_window": total_n,
  143|             "agree_n": agree_n,
  144|             "agreement_pct": round(100 * agree_n / total_n, 2) if total_n else None,
  145|             "engine_transitions": eng_trans,
  146|             "resolver_transitions": ont_trans,
  147|         },
  148|         "arm3_narration": narr,
  149|         "arm4_till_this_time": {
  150|             "last_engine_transition": last_eng,
  151|             "last_resolver_transition": last_ont,
  152|             "last_narrated_structure": last_narr,
  153|             "classification": classification,
  154|         },
  155|     }

### scripts.research.tv_structure_comparison:_to_iso  (scripts/research/tv_structure_comparison.py:63-68)
   63| def _to_iso(broker_ts: str) -> str:
   64|     """'YYYY-MM-DD HH:MM' or '...:SS' -> 'YYYY-MM-DDTHH:MM:SS' (M15-snapped)."""
   65|     s = broker_ts.strip().replace(" ", "T")
   66|     if len(s) == 16:  # no seconds
   67|         s += ":00"
   68|     return s

### scripts.research.tv_structure_comparison:_transitions  (scripts/research/tv_structure_comparison.py:71-80)
   71| def _transitions(records: list[dict], field: str) -> list[tuple[str, str]]:
   72|     """[(timestamp, state), ...] at every bar where `field` changes from the prior bar."""
   73|     out: list[tuple[str, str]] = []
   74|     prev = object()
   75|     for r in records:
   76|         val = r.get(field)
   77|         if val != prev:
   78|             out.append((r["timestamp"], val))
   79|             prev = val
   80|     return out
TRIVIAL (omitted, <= 4 lines): _last_before_or_at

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


============================== PACKET D-0575 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0575 (tier D) - root scripts.research.ultron_sem_r_shadow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ultron_sem_r_shadow:main  (scripts/research/ultron_sem_r_shadow.py:20-93)
   20| def main() -> None:
   21|     trades = ROOT / "results/run_20260916_225925_XAUUSD/XAUUSD_trades.csv"
   22|     df = pd.read_csv(trades)
   23|     sem = xau_measured_cost_model()
   24|     min_rr = 1.5  # ultron_risk_gate default / config
   25| 
   26|     rows = []
   27|     for _, t in df.iterrows():
   28|         entry_raw = float(t.entry_raw)
   29|         entry_fill = float(t.entry_fill)
   30|         sl = float(t.sl)
   31|         direction = str(t.direction).lower()
   32|         exit_reason = str(t.exit_reason).upper()
   33|         exit_kind = "SL_HIT" if exit_reason in ("STOPPED", "SL", "SL_HIT") else "TP_HIT"
   34|         risk_raw = abs(entry_raw - sl)
   35|         risk_fill = abs(entry_fill - sl)
   36|         # Planned RR proxy: use ledger pnl_rr_raw as gross geometry under fill denom
   37|         gross_ledger = float(t.pnl_rr_raw)
   38|         # Admission uses raw CRT RR before fills — approximate with |tp1-entry|/risk_raw sign by direction
   39|         tp1 = float(t.tp1)
   40|         if direction == "long":
   41|             planned_raw = (tp1 - entry_raw) / risk_raw if risk_raw else float("nan")
   42|         else:
   43|             planned_raw = (entry_raw - tp1) / risk_raw if risk_raw else float("nan")
   44| 
   45|         cost_r_sl = sem.cost_r(entry_raw, risk_raw, exit_kind="SL_HIT", direction=direction)
   46|         cost_r_actual = sem.cost_r(entry_raw, risk_raw, exit_kind=exit_kind, direction=direction)
   47|         # Conservative gate haircut assumes stop exit (worst common case)
   48|         gate_rr_sem_shadow = planned_raw - cost_r_sl
   49|         admit_gross = planned_raw >= min_rr
   50|         admit_sem_shadow = gate_rr_sem_shadow >= min_rr
   51| 
   52|         rows.append(
   53|             {
   54|                 "trade_id": t.trade_id,
   55|                 "direction": direction,
   56|                 "exit_reason": exit_reason,
   57|                 "planned_rr_raw_tp1": round(planned_raw, 4),
   58|                 "pnl_rr_raw_ledger": round(gross_ledger, 4),
   59|                 "pnl_rr_net_g1g2": round(float(t.pnl_rr_net), 4),
   60|                 "sem_cost_r_sl_assumption": round(cost_r_sl, 4),
   61|                 "sem_cost_r_actual_exit": round(cost_r_actual, 4),
   62|                 "gate_rr_sem_shadow": round(gate_rr_sem_shadow, 4),
   63|                 "min_rr": min_rr,
   64|                 "admit_gross_none": bool(admit_gross),
   65|                 "admit_sem_shadow": bool(admit_sem_shadow),
   66|                 "flip_vs_gross": bool(admit_gross) != bool(admit_sem_shadow),
   67|                 "cost_model_id": t.get("cost_model_id", ""),
   68|                 "risk_denominator_id": t.get("risk_denominator_id", ""),
   69|             }
   70|         )
   71| 
   72|     out_dir = ROOT / "results/run_20260916_225925_XAUUSD/cost_audit"
   73|     out_dir.mkdir(parents=True, exist_ok=True)
   74|     out_csv = out_dir / "ultron_sem_r_shadow.csv"
   75|     out_json = out_dir / "ultron_sem_r_shadow.json"
   76|     pd.DataFrame(rows).to_csv(out_csv, index=False)
   77|     payload = {
   78|         "authority": "RESEARCH_ONLY — REM-SOFT-01 shadow; Ultron tax NOT activated",
   79|         "min_rr_ratio": min_rr,
   80|         "sem_components": {
   81|             "half_spread": sem.half_spread,
   82|             "commission": sem.commission,
   83|             "entry_slippage": sem.entry_slippage,
   84|             "stop_slippage": sem.stop_slippage,
   85|             "entry_slippage_basis": sem.entry_slippage_basis,
   86|         },
   87|         "n_trades": len(rows),
   88|         "n_flip_vs_gross": sum(1 for r in rows if r["flip_vs_gross"]),
   89|         "rows": rows,
   90|         "design_note": "docs/research/REM_SOFT_01_ULTRON_GROSS_VS_LEDGER_NET_2026-09-16.md",
   91|     }
   92|     out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
   93|     print(json.dumps({"out_csv": str(out_csv), "n_flip": payload["n_flip_vs_gross"], "rows": rows}, indent=2))
STUBS (callees outside this flow - signature + first docstring line only)
- research.costs:xau_measured_cost_model  src/research/costs.py:347  `def xau_measured_cost_model() -> ComponentCostModel:`  - The F-082 measured XAUUSD broker calibration — the `_XAU_COST` literal that was

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3]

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


============================== PACKET D-0576 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0576 (tier D) - root scripts.research.validate_crt_state_resolver:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): print_report -> run_synthetic_test [i] -> _generate_synthetic_sequence -> _make_synthetic_features -> interactive_tune [i] -> _write_markdown_report [i] -> _match_rate
- Called from: scripts.research.validate_crt_state_resolver:main, scripts.research.validate_crt_state_resolver:run_data_test

CODE (only these functions are under review; STUBS are context only)
### scripts.research.validate_crt_state_resolver:print_report  (scripts/research/validate_crt_state_resolver.py:301-328)
  301| def print_report(report: dict[str, Any], reference: dict[str, int] | None = None) -> None:
  302|     """Print a formatted validation report."""
  303|     safe_print(f"\n{'='*60}")
  304|     safe_print(f"CRT State Resolver Validation: {report['label']}")
  305|     safe_print(f"{'='*60}")
  306|     safe_print(f"Total bars: {report['total_bars']}")
  307|     safe_print(f"Transitions: {report['transitions']}")
  308|     safe_print(f"\n{'State':<20} {'Count':<10} {'%':<8} {'Reference':<10} {'Match?':<10}")
  309|     safe_print(f"{'-'*60}")
  310| 
  311|     counts = report["counts"]
  312|     total = report["total_bars"]
  313|     ref = reference or {}
  314| 
  315|     for state in ALL_STATES:
  316|         c = counts.get(state, 0)
  317|         pct = (c / total * 100) if total > 0 else 0
  318|         r = ref.get(state, 0)
  319|         match = "✓" if abs(c - r) <= max(1, r * 0.1) else "✗"
  320|         safe_print(f"{state:<20} {c:<10} {pct:<8.2f} {r:<10} {match:<10}")
  321| 
  322|     # Unmatched states
  323|     unmatched = set(counts.keys()) - set(ALL_STATES)
  324|     if unmatched:
  325|         safe_print(f"\nUNMATCHED STATES: {unmatched}")
  326| 
  327|     safe_print(f"\nFirst 20 states: {report['state_sequence_sample']}")
  328|     safe_print(f"{'='*60}\n")

### scripts.research.validate_crt_state_resolver:run_synthetic_test  (scripts/research/validate_crt_state_resolver.py:331-342)
  331| def run_synthetic_test(resolver: CRTStateResolver, bars: int = 5000) -> dict[str, Any]:
  332|     """Run the resolver on synthetic data that exercises all states.
  333| 
  334|     `bars` was previously hardcoded here, so the `--bars` CLI flag was declared
  335|     but never read -- a declared-but-unconsumed knob (the config-illusion class,
  336|     cf. F-056). It is threaded through now.
  337|     """
  338|     print(f"Generating synthetic feature sequence ({bars} bars)...")
  339|     sequence = _generate_synthetic_sequence(bars)
  340|     report = validate_resolver(resolver, sequence, "synthetic")
  341|     print_report(report, REFERENCE_COUNTS)
  342|     return report

### scripts.research.validate_crt_state_resolver:_generate_synthetic_sequence  (scripts/research/validate_crt_state_resolver.py:145-267)
  145| def _generate_synthetic_sequence(length: int = 1000) -> list[dict[str, float]]:
  146|     """Generate a synthetic feature sequence that exercises all CRT states.
  147| 
  148|     Creates a realistic sequence with:
  149|     - Mostly RANGE bars
  150|     - Occasional SWEEP events
  151|     - Some SWEEP → DISPLACEMENT progressions
  152|     - Some DISPLACEMENT → EXPANSION progressions
  153|     - Rare EXPANSION → RETEST progressions
  154|     - Very rare RETEST → EXECUTION progressions
  155|     """
  156|     import random
  157|     random.seed(42)
  158| 
  159|     sequence: list[dict[str, float]] = []
  160|     sweep_cooldown = 0
  161|     displacement_cooldown = 0
  162|     expansion_active = False
  163|     expansion_bars = 0
  164|     retest_active = False
  165|     execution_active = False
  166| 
  167|     for i in range(length):
  168|         # Default: RANGE
  169|         feat = _make_synthetic_features()
  170| 
  171|         if execution_active:
  172|             # EXECUTION → RESOLUTION after a few bars
  173|             if random.random() < 0.3:
  174|                 execution_active = False
  175|                 feat["retest_flag"] = 0
  176|                 feat["trend_bias"] = 0
  177|                 feat["rsi_state"] = 0
  178|             else:
  179|                 feat["retest_flag"] = 1
  180|                 feat["trend_bias"] = 1
  181|                 feat["rsi_state"] = 0
  182|                 feat["session"] = 3.0  # OVERLAP — required for EXECUTION predicate
  183|             sequence.append(feat)
  184|             continue
  185| 
  186|         if retest_active:
  187|             # RETEST → EXECUTION rarely
  188|             if random.random() < 0.05:
  189|                 retest_active = False
  190|                 execution_active = True
  191|                 feat["retest_flag"] = 1
  192|                 feat["trend_bias"] = 1
  193|                 feat["rsi_state"] = 0
  194|             elif random.random() < 0.3:
  195|                 retest_active = False
  196|                 expansion_active = False
  197|                 # Back to RANGE
  198|             else:
  199|                 feat["retest_flag"] = 1
  200|                 feat["sweep_detected"] = 1
  201|                 feat["break_of_structure"] = 0
  202|             sequence.append(feat)
  203|             continue
  204| 
  205|         if expansion_active:
  206|             expansion_bars += 1
  207|             # EXPANSION → RETEST rarely
  208|             if expansion_bars > 5 and random.random() < 0.02:
  209|                 expansion_active = False
  210|                 retest_active = True
  211|                 feat["retest_flag"] = 1
  212|                 feat["sweep_detected"] = 1
  213|                 feat["break_of_structure"] = 0
  214|                 feat["displacement_flag"] = 0
  215|             elif expansion_bars > 20 and random.random() < 0.1:
  216|                 expansion_active = False
  217|                 # Back to RANGE
  218|             else:
  219|                 feat["break_of_structure"] = 1
  220|                 feat["volatility_regime"] = 2
  221|                 feat["displacement_flag"] = 1
  222|             sequence.append(feat)
  223|             continue
  224| 
  225|         if displacement_cooldown > 0:
  226|             displacement_cooldown -= 1
  227|             if displacement_cooldown == 0 and random.random() < 0.3:
  228|                 # DISPLACEMENT → EXPANSION
  229|                 expansion_active = True
  230|                 expansion_bars = 0
  231|                 feat["break_of_structure"] = 1
  232|                 feat["volatility_regime"] = 2
  233|                 feat["displacement_flag"] = 1
  234|             else:
  235|                 feat["sweep_detected"] = 1
  236|                 feat["displacement_flag"] = 1
  237|                 feat["break_of_structure"] = 0
  238|             sequence.append(feat)
  239|             continue
  240| 
  241|         if sweep_cooldown > 0:
  242|             sweep_cooldown -= 1
  243|             if sweep_cooldown == 0 and random.random() < 0.15:
  244|                 # SWEEP → DISPLACEMENT
  245|                 displacement_cooldown = random.randint(1, 3)
  246|                 feat["sweep_detected"] = 1
  247|                 feat["displacement_flag"] = 1
  248|                 feat["break_of_structure"] = 0
  249|             else:
  250|                 feat["liquidity_sweep"] = random.choice([-1, 1])
  251|                 feat["sweep_detected"] = 1
  252|                 feat["break_of_structure"] = 0
  253|                 feat["displacement_flag"] = 0
  254|             sequence.append(feat)
  255|             continue
  256| 
  257|         # RANGE: occasional sweep
  258|         if random.random() < 0.05:
  259|             sweep_cooldown = random.randint(1, 3)
  260|             feat["liquidity_sweep"] = random.choice([-1, 1])
  261|             feat["sweep_detected"] = 1
  262|             feat["break_of_structure"] = 0
  263|             feat["displacement_flag"] = 0
  264| 
  265|         sequence.append(feat)
  266| 
  267|     return sequence

### scripts.research.validate_crt_state_resolver:_make_synthetic_features  (scripts/research/validate_crt_state_resolver.py:85-142)
   85| def _make_synthetic_features(
   86|     liquidity_sweep: int = 0,
   87|     sweep_detected: int = 0,
   88|     double_sweep: int = 0,
   89|     break_of_structure: int = 0,
   90|     higher_high: int = 0,
   91|     lower_low: int = 0,
   92|     retest_flag: int = 0,
   93|     displacement_flag: int = 0,
   94|     volatility_regime: int = 1,
   95|     trend_bias: int = 0,
   96|     rsi_state: int = 0,
   97|     **kwargs,
   98| ) -> dict[str, float]:
   99|     """Create a synthetic feature dict for testing.
  100| 
  101|     Only the stateful features that the CRT resolver predicates reference
  102|     are meaningful. Other features are filled with defaults.
  103|     """
  104|     features = {
  105|         # Stateful features (vector-bound)
  106|         "liquidity_sweep": float(liquidity_sweep),
  107|         "sweep_detected": float(sweep_detected),
  108|         "double_sweep": float(double_sweep),
  109|         "break_of_structure": float(break_of_structure),
  110|         "higher_high": float(higher_high),
  111|         "lower_low": float(lower_low),
  112|         "volatility_regime": float(volatility_regime),
  113|         "trend_bias": float(trend_bias),
  114|         # Non-vector stateful features
  115|         "retest_flag": float(retest_flag),
  116|         "displacement_flag": float(displacement_flag),
  117|         "rsi_state": float(rsi_state),
  118|         # Fillers (continuous features the encoder doesn't care about)
  119|         "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0,
  120|         "volume": 1000.0, "volume_ratio": 1.0,
  121|         "ema_fast": 1.0, "ema_slow": 1.0, "ema_spread": 0.0,
  122|         "trend_strength_z": 0.0, "momentum_score": 0.0,
  123|         "atr": 0.01, "volatility_ratio": 1.0, "rsi_14": 50.0,
  124|         "macd_line": 0.0, "macd_signal": 0.0, "macd_hist": 0.0,
  125|         "swing_high": 0.0, "swing_low": 0.0,
  126|         "body_size": 0.0, "wick_size": 0.0, "body_ratio": 0.5,
  127|         "session": 0.0, "hour_of_day": 0.0,
  128|         "disp_strength": 0.0, "retest_depth": 0.0,
  129|         "candles_since_sweep": 0.0,
  130|         "liquidity_distance": 10.0, "liquidity_pressure_score": 0.0,
  131|         "volume_spike": 0.0,
  132|         # FM-083, vector-bound (idx 47) AND stateful since 2026-08-15, so
  133|         # FeatureStateEncoder.classify() hard-requires it. Its absence made this
  134|         # synthetic path raise on bar 0 before it could validate anything.
  135|         "change_of_character": 0.0,
  136|         # v4.0 canonical name. `wick_size` above is the pre-v4.0 spelling, kept
  137|         # because _displacement_entry_allowed still carries a documented
  138|         # wick_size fallback -- both are supplied so neither branch is starved.
  139|         "candle_range": 0.0,
  140|     }
  141|     features.update(kwargs)
  142|     return features

### scripts.research.validate_crt_state_resolver:interactive_tune  (scripts/research/validate_crt_state_resolver.py:551-642)
  551| def interactive_tune(resolver: CRTStateResolver, feature_vectors: list[dict[str, float]]) -> None:
  552|     """Interactive threshold tuning mode.
  553| 
  554|     Allows the user to adjust thresholds and see how counts change.
  555|     """
  556|     import shlex
  557| 
  558|     print("\n" + "="*60)
  559|     print("INTERACTIVE THRESHOLD TUNING MODE")
  560|     print("="*60)
  561|     print("Commands:")
  562|     print("  show                    — show current thresholds and counts")
  563|     print("  set <key> <value>      — set a threshold (e.g., set body_ratio_min 0.80)")
  564|     print("  reload                 — reload config from file")
  565|     print("  run                    — re-run validation with current thresholds")
  566|     print("  save <path>            — save current config to path")
  567|     print("  help                   — show this help")
  568|     print("  quit                   — exit")
  569|     print()
  570| 
  571|     while True:
  572|         try:
  573|             cmd = input("tune> ").strip()
  574|         except (EOFError, KeyboardInterrupt):
  575|             print()
  576|             break
  577| 
  578|         if not cmd:
  579|             continue
  580| 
  581|         parts = shlex.split(cmd)
  582|         action = parts[0].lower()
  583| 
  584|         if action == "quit":
  585|             break
  586|         elif action == "show":
  587|             print(f"\nCurrent thresholds:")
  588|             for k, v in resolver._config.get("thresholds", {}).items():
  589|                 print(f"  {k}: {v}")
  590|             print(f"\nCurrent counts:")
  591|             for state, count in sorted(resolver.counts.items()):
  592|                 print(f"  {state}: {count}")
  593|         elif action == "set" and len(parts) >= 3:
  594|             key = parts[1]
  595|             try:
  596|                 value = float(parts[2])
  597|             except ValueError:
  598|                 print(f"Invalid value: {parts[2]}")
  599|                 continue
  600|             field = SHARED_THRESHOLD_TO_CRT.get(key)
  601|             if field is None and key in SHARED_LIFECYCLE_TO_CRT:
  602|                 field = SHARED_LIFECYCLE_TO_CRT[key]
  603|             if field is None and key.startswith("lifecycle."):
  604|                 sub = key.split(".", 1)[1]
  605|                 field = SHARED_LIFECYCLE_TO_CRT.get(sub)
  606|             if field is not None:
  607|                 from dataclasses import replace
  608|                 new_cfg = replace(
  609|                     resolver._crt_config, **{field: coerce_crt_field(field, value)}
  610|                 )
  611|                 resolver.apply_crt_config(new_cfg, source="caller-supplied")
  612|                 print(f"Set {key} = {getattr(new_cfg, field)} via crt_config.{field}")
  613|             else:
  614|                 if "thresholds" not in resolver._config:
  615|                     resolver._config["thresholds"] = {}
  616|                 resolver._config["thresholds"][key] = value
  617|                 print(f"Set {key} = {value}")
  618|         elif action == "reload":
  619|             resolver._config = resolver._load_config()
  620|             resolver._reject_shared_yaml_literals()
  621|             resolver.apply_crt_config(resolver._crt_config, source=resolver.config_source)
  622|             print("Config reloaded.")
  623|         elif action == "run":
  624|             resolver.reset_counts()
  625|             resolver.reset_memory()
  626|             for fv in feature_vectors:
  627|                 resolver.resolve(fv)
  628|             print(f"\nResults after tuning:")
  629|             for state, count in sorted(resolver.counts.items()):
  630|                 ref = REFERENCE_COUNTS.get(state, 0)
  631|                 match = "✓" if abs(count - ref) <= max(1, ref * 0.1) else "✗"
  632|                 print(f"  {state:<20} {count:<10} (ref: {ref:<10}) {match}")
  633|         elif action == "save" and len(parts) >= 2:
  634|             path = parts[1]
  635|             try:
  636|                 with open(path, "w", encoding="utf-8") as fh:
  637|                     yaml.dump(resolver._config, fh, default_flow_style=False)
  638|                 print(f"Config saved to {path}")
  639|             except Exception as e:
  640|                 print(f"Save failed: {e}")
  641|         else:
  642|             print("Unknown command. Type 'help' for available commands.")

### scripts.research.validate_crt_state_resolver:_write_markdown_report  (scripts/research/validate_crt_state_resolver.py:766-862)
  766| def _write_markdown_report(
  767|     reports: list[dict[str, Any]],
  768|     path: str,
  769|     reference: dict[str, int] | None = None,
  770| ) -> None:
  771|     """Write a Markdown validation report."""
  772|     ref = reference or REFERENCE_COUNTS
  773|     lines = [
  774|         "# CRT State Resolver Validation Report",
  775|         f"\n> Generated: {__import__('datetime').datetime.now().isoformat()}",
  776|         "",
  777|         "## Reference source",
  778|         "",
  779|         "CRT engine dwell counts from XAUUSD M15 (`state_distribution` in engine",
  780|         "summary). Resolver counts are **bar-level predicate + transition graph**",
  781|         "classifications — not expected to match byte-for-byte (engine has soft-confirm,",
  782|         "score threshold, session filter, and HTF reset logic beyond feature predicates).",
  783|         "",
  784|         f"Reference total: **{sum(ref.values()):,}** bar-dwells",
  785|         "",
  786|     ]
  787| 
  788|     for report in reports:
  789|         counts = report["counts"]
  790|         total = report["total_bars"]
  791|         n_match = sum(
  792|             1 for s in ALL_STATES
  793|             if abs(counts.get(s, 0) - ref.get(s, 0)) <= max(1, ref.get(s, 0) * 0.1)
  794|         )
  795|         lines.extend([
  796|             f"## Dataset: `{report['label']}`",
  797|             f"",
  798|             f"- **Total bars resolved:** {total:,}",
  799|             f"- **Transitions:** {report['transitions']:,}",
  800|             f"- **States within 10% of reference:** {n_match}/{len(ALL_STATES)}",
  801|             f"",
  802|             f"| State | Resolver | % | Reference | Δ | Rel. match | Within 10% |",
  803|             f"|-------|----------|---|-----------|---|------------|------------|",
  804|         ])
  805|         for state in ALL_STATES:
  806|             c = counts.get(state, 0)
  807|             pct = (c / total * 100) if total > 0 else 0
  808|             r = ref.get(state, 0)
  809|             delta = c - r
  810|             mr = _match_rate(c, r)
  811|             ok = "✓" if abs(c - r) <= max(1, r * 0.1) else "✗"
  812|             lines.append(
  813|                 f"| {state} | {c:,} | {pct:.2f}% | {r:,} | {delta:+,} | {mr:.1%} | {ok} |"
  814|             )
  815| 
  816|         # Funnel view (engine ordering)
  817|         funnel = ["RANGE", "SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION"]
  818|         lines.extend([
  819|             f"",
  820|             f"### Funnel (resolver vs engine)",
  821|             f"",
  822|             f"| Stage | Resolver | Reference | Conversion (resolver) |",
  823|             f"|-------|----------|-----------|----------------------|",
  824|         ])
  825|         prev_c = None
  826|         for state in funnel:
  827|             c = counts.get(state, 0)
  828|             r = ref.get(state, 0)
  829|             if prev_c and prev_c > 0:
  830|                 conv = f"{100.0 * c / prev_c:.2f}%"
  831|             else:
  832|                 conv = "—"
  833|             lines.append(f"| {state} | {c:,} | {r:,} | {conv} |")
  834|             prev_c = c if c > 0 else prev_c
  835| 
  836|         lines.extend([
  837|             f"",
  838|             f"### State Sequence (first 20 bars)",
  839|             f"```",
  840|             f"{' → '.join(report['state_sequence_sample'])}",
  841|             f"```",
  842|             f"",
  843|             f"### Interpretation notes",
  844|             f"",
  845|             f"- **RANGE/SWEEP** should be in the same order of magnitude if",
  846|             f"  `liquidity_sweep` / `sweep_detected` match the engine's sweep geometry.",
  847|             f"- **DISPLACEMENT/EXPANSION/RETEST** diverge when predicates use feature-pipeline",
  848|             f"  flags (`displacement_flag`, `retest_flag`) that are *similar but not identical*",
  849|             f"  to CRT engine gates (`body_ratio>=0.70`, EMA retest band, expansion ATR distance).",
  850|             f"- **EXECUTION** requires `session ∈ {{LONDON,NEWYORK,OVERLAP}}` + retest + trend +",
  851|             f"  neutral RSI — still under-counts vs engine because score/soft-confirm are not",
  852|             f"  feature-state predicates.",
  853|             f"- **SHADOW_PENDING / EXPIRED / RESOLUTION** are memory states; feature-only",
  854|             f"  resolution cannot fully reproduce HTF-reset and trade-lifecycle logic.",
  855|             f"",
  856|         ])
  857| 
  858|     out = Path(path)
  859|     out.parent.mkdir(parents=True, exist_ok=True)
  860|     with open(out, "w", encoding="utf-8") as fh:
  861|         fh.write("\n".join(lines) + "\n")
  862|     print(f"Report written to {out}")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- scripts.research.validate_crt_state_resolver:validate_resolver  scripts/research/validate_crt_state_resolver.py:272  `def validate_resolver(`  - Run the resolver on a sequence of feature vectors and report results.
- features.crt_state_resolver:coerce_crt_field  src/features/crt_state_resolver.py:148  `def coerce_crt_field(field: str, value: object) -> object:`
- features.crt_state_resolver:CRTStateResolver.apply_crt_config  src/features/crt_state_resolver.py:519  `def apply_crt_config(self, crt_config: object, *, source: str | None = None) -> None:`  - Point this instance at a new CRTConfig and refresh the cached reads.
- features.crt_state_resolver:CRTStateResolver._load_config  src/features/crt_state_resolver.py:1344  `def _load_config(self) -> dict:`  - Load and validate the CRT states config YAML.
- features.crt_state_resolver:CRTStateResolver._reject_shared_yaml_literals  src/features/crt_state_resolver.py:495  `def _reject_shared_yaml_literals(self) -> None:`  - A shared key still sitting in the YAML is a second copy. Fail closed.
- features.crt_state_resolver:CRTStateResolver.reset_counts  src/features/crt_state_resolver.py:602  `def reset_counts(self) -> None:`  - Reset per-state counts without clearing memory.
- features.crt_state_resolver:CRTStateResolver.reset_memory  src/features/crt_state_resolver.py:606  `def reset_memory(self) -> None:`  - Reset state memory to initial (RANGE, no pending).
TRIVIAL (omitted, <= 4 lines): _match_rate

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


============================== PACKET D-0579 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0579 (tier D) - root scripts.research.validate_fm030_bands:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _candidate_partitions
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.validate_fm030_bands:main  (scripts/research/validate_fm030_bands.py:47-89)
   47| def main() -> int:
   48|     ap = argparse.ArgumentParser(description=__doc__)
   49|     ap.add_argument("--csv", required=True, help="OHLCV CSV with a timestamp column")
   50|     ap.add_argument("--horizon", required=True, type=int, help="forward-return horizon in bars")
   51|     ap.add_argument("--n-perm", type=int, default=2000, help="permutation-null iterations")
   52|     ap.add_argument("--out", default=None, help="optional JSON output path")
   53|     args = ap.parse_args()
   54| 
   55|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   56|     raw = _corpus_load(args.csv, sequence_check=False).frame()
   57|     values, fwd, years = prepare_fm030_series(raw, horizon=args.horizon)
   58| 
   59|     params = BandValidationParams(
   60|         k_persist=4, fwd_horizon=args.horizon, n_perm=args.n_perm, alpha=0.05,
   61|         rho_min=0.6, stab_min=0.3, min_cell=30,
   62|         ci=BootstrapSpec(n_boot=2000, alpha=0.05, seed=1), seed=7,
   63|     )
   64|     report = validate_partitions(values, fwd, years, _candidate_partitions(values), params)
   65|     d = report.to_dict()
   66| 
   67|     print(f"bars={d['n_bars']} horizon={d['fwd_horizon']} recommended={d['recommended']}")
   68|     for p in d["partitions"]:
   69|         fr = p["forward_return"]
   70|         print(f"\n== {p['name']:14s} -> {p['verdict']}  ({p['reason']}) ==")
   71|         print(f"   persistence p={p['persistence']['p']:.4f} real={p['persistence']['real_rate']:.3f} "
   72|               f"null={p['persistence']['null_mean']:.3f}")
   73|         print(f"   transition  p={p['transition']['p']:.4f} dist={p['transition']['real_mean_distance']:.3f} "
   74|               f"null={p['transition']['null_mean_distance']:.3f} adj={p['transition']['adjacency_fraction']:.3f}")
   75|         print(f"   fwd monotonic_rho={fr['spearman_rho']} stability_rho={fr['stability_rho']} "
   76|               f"supported_edges={p['supported_edges']}")
   77|         for b, s in fr["per_band"].items():
   78|             star = "*" if s["insufficient"] else " "
   79|             lo = f"{s['ci_lo']:+.4f}" if s["ci_lo"] == s["ci_lo"] else "  nan "
   80|             hi = f"{s['ci_hi']:+.4f}" if s["ci_hi"] == s["ci_hi"] else "  nan "
   81|             print(f"      {b:12s} n={s['n']:6d}{star} mean={s['mean']:+.4f} CI=[{lo},{hi}]")
   82|     print("\nDESCRIPTIVE ONLY - licenses the semantic LABEL, not a trading edge (M4 owns that).")
   83| 
   84|     if args.out:
   85|         out = Path(args.out)
   86|         out.parent.mkdir(parents=True, exist_ok=True)
   87|         out.write_text(json.dumps(d, indent=2), encoding="utf-8")
   88|         print(f"wrote {out}")
   89|     return 0

### scripts.research.validate_fm030_bands:_candidate_partitions  (scripts/research/validate_fm030_bands.py:35-44)
   35| def _candidate_partitions(values: np.ndarray) -> list[BandSpec]:
   36|     finite = values[np.isfinite(values)]
   37|     p2, p98 = float(np.percentile(finite, 2)), float(np.percentile(finite, 98))
   38|     eq = tuple(round(p2 + (p98 - p2) * i / 5.0, 6) for i in range(1, 5))   # equal-width interior cuts
   39|     return [
   40|         BandSpec("quintile", (-0.466786, -0.069504, 0.288226, 0.708429), _Q5),
   41|         BandSpec("tercile", (-0.20185, 0.402123), _Q3),
   42|         BandSpec("zero_centered", (-0.59, -0.18, 0.18, 0.59), _Q5),
   43|         BandSpec("equal_width", eq, _Q5),
   44|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.band_validation:prepare_fm030_series  src/research/band_validation.py:89  `def prepare_fm030_series(raw, *, horizon: int):`  - From an OHLCV frame, return (fm030_values, fwd_ret, years) aligned to pipeline rows.
- research.band_validation:validate_partitions  src/research/band_validation.py:403  `def validate_partitions(values: Sequence[float], fwd_ret: Sequence[float], years: Sequence[int],`  - Run every candidate partition; recommend the behaviorally-best (most supported boundaries,

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], research.band_validation.BandSpec, research.band_validation.BandValidationParams, research.shape_statistics.BootstrapSpec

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


============================== PACKET D-0581 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0581 (tier D) - root scripts.research.vcrt_remeasure_v2:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _default_out_dir
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-084: The Visual CRT null SURVIVES the corrected measurement basis — under measured broker costs and honest stop fills both pre-registered arms st

CODE (only these functions are under review; STUBS are context only)
### scripts.research.vcrt_remeasure_v2:main  (scripts/research/vcrt_remeasure_v2.py:44-87)
   44| def main(argv: list[str] | None = None) -> int:
   45|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   46|     ap.add_argument("--contract", default=DEFAULT_CONTRACT,
   47|                     help=f"MC-* contract id under {CONTRACT_DIR.name}/ (default: {DEFAULT_CONTRACT})")
   48|     ap.add_argument("--out-dir", default=None,
   49|                     help="output directory (default: results/visual_crt/<contract_id lowercased>)")
   50|     args = ap.parse_args(argv)
   51| 
   52|     contract_path = CONTRACT_DIR / f"{args.contract}.json"
   53|     if not contract_path.is_file():
   54|         ap.error(f"no such contract: {contract_path}")
   55|     out_dir = Path(args.out_dir) if args.out_dir else _default_out_dir(args.contract)
   56| 
   57|     metrics = run_contract(contract_path, out_dir)
   58| 
   59|     print(f"contract   : {metrics['contract_id']}")
   60|     print(f"corpus     : {metrics['corpus']['bars']} bars  sha256 {metrics['corpus']['sha256'][:16]}...")
   61|     print(f"authority  : {metrics['authority']}")
   62|     print()
   63|     for arm, b in metrics["arms"].items():
   64|         g, n_ = b["gross"], b["net"]
   65|         print(f"ARM {arm}  n={b['n']}  ({b['entry_rule']})  outcomes={b['outcomes']}")
   66|         print(f"   gross  mean {g['mean_R']:+.6f}R  t={g['t']:+.3f}  "
   67|               f"CI97.5 [{g['ci975'][0]:+.4f}, {g['ci975'][1]:+.4f}]  "
   68|               f"excludes_zero={g['excludes_zero']}")
   69|         print(f"   net    mean {n_['mean_R']:+.6f}R  t={n_['t']:+.3f}  "
   70|               f"CI97.5 [{n_['ci975'][0]:+.4f}, {n_['ci975'][1]:+.4f}]  "
   71|               f"PF={b['profit_factor_net']}")
   72|         print(f"   verdict: {b['verdict']}")
   73|         sp = metrics["splits"].get(arm)
   74|         if sp:
   75|             print(f"   split  IS n={sp['counts']['is']} net {sp['is']['mean_R']:+.6f}R  |  "
   76|                   f"OOS n={sp['counts']['oos']} net {sp['oos']['mean_R']:+.6f}R  "
   77|                   f"(purged {sp['counts']['purged']}, embargoed {sp['counts']['embargoed']})")
   78|         ct = metrics["controls"].get(arm)
   79|         if ct:
   80|             print(f"   control long_only     net {ct['long_only']['net']['mean_R']:+.6f}R  "
   81|                   f"-> arm beats it: {ct['arm_beats_long_only']}")
   82|             print(f"   control random_entry  net {ct['random_entry']['net']['mean_R']:+.6f}R  "
   83|                   f"-> arm beats it: {ct['arm_beats_random_entry']}")
   84|         print()
   85|     print(f"CONCLUSION : {metrics['conclusion']}")
   86|     print(f"artifacts  : {out_dir}")
   87|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.visual_crt.measure:run_contract  src/research/visual_crt/measure.py:191  `def run_contract(contract_path: str | Path, out_dir: str | Path) -> dict:`  - Execute a sealed contract. Returns the metrics dict (also written to disk).
TRIVIAL (omitted, <= 4 lines): _default_out_dir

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


============================== PACKET D-0582 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0582 (tier D) - root scripts.research.verify_m5_resample_parity:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> _compare
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.verify_m5_resample_parity:main  (scripts/research/verify_m5_resample_parity.py:88-121)
   88| def main() -> int:
   89|     report: dict = {"vol_rel_tol": VOL_REL_TOL, "groups": {}}
   90|     n_fail = 0
   91|     for group, symbols in GROUPS.items():
   92|         gdir = _ROOT / "data" / group
   93|         gres: dict = {}
   94|         for sym in symbols:
   95|             m5_path = gdir / f"{sym}_M5.csv"
   96|             if not m5_path.exists():
   97|                 gres[sym] = {"status": "SKIP", "reason": f"missing {m5_path}"}
   98|                 continue
   99|             m5 = _load(m5_path, sym)
  100|             per_rule: dict = {}
  101|             for rule in RULES:
  102|                 ref_path = gdir / f"{sym}_{rule}.csv"
  103|                 if not ref_path.exists():
  104|                     per_rule[rule] = {"status": "SKIP", "reason": f"missing {ref_path}"}
  105|                     continue
  106|                 res = _compare(resample(m5, rule), _load(ref_path, sym))
  107|                 per_rule[rule] = res
  108|                 if res["status"] == "FAIL":
  109|                     n_fail += 1
  110|                 safe_print(f"  {group}/{sym} M5->{rule}: {res['status']}"
  111|                            + (f" ({res.get('reason', '')})" if res["status"] != "PASS" else f" rows={res['rows']}"))
  112|             gres[sym] = per_rule
  113|         report["groups"][group] = gres
  114|     report["verdict"] = "PASS" if n_fail == 0 else "FAIL"
  115|     report["n_fail"] = n_fail
  116| 
  117|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  118|     out = OUT_DIR / "resample_parity.json"
  119|     out.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  120|     safe_print(f"verdict={report['verdict']} n_fail={n_fail} -> {out}")
  121|     return 0 if n_fail == 0 else 1

### scripts.research.verify_m5_resample_parity:_load  (scripts/research/verify_m5_resample_parity.py:42-47)
   42| def _load(path: Path, symbol: str) -> list:
   43|     from runtime.backtest_v2 import CandleLoader
   44|     candles = list(CandleLoader(str(path), symbol).stream())
   45|     for i, c in enumerate(candles):
   46|         c.index = i
   47|     return candles

### scripts.research.verify_m5_resample_parity:_compare  (scripts/research/verify_m5_resample_parity.py:50-85)
   50| def _compare(resampled: list, fetched: list) -> dict:
   51|     """STRICT 1:1 comparison over the coverage INTERSECTION.
   52| 
   53|     The fetched trailing row is dropped (the resampler never emits the in-progress
   54|     bucket), then both series are sliced to the overlapping window — provider ladders
   55|     can have different depths (MT5 M5 retention ~270d vs 2yr M15/H1/H4; F-027 fetch
   56|     boundary). Inside the overlap the match must be exact: same timestamps, exact OHLC,
   57|     volume within rel 1e-8."""
   58|     ref = fetched[:-1]                      # resampler drops the trailing bucket
   59|     if not resampled or not ref:
   60|         return {"status": "FAIL", "reason": "empty series"}
   61|     lo = max(resampled[0].timestamp, ref[0].timestamp)
   62|     hi = min(resampled[-1].timestamp, ref[-1].timestamp)
   63|     if lo > hi:
   64|         return {"status": "FAIL", "reason": f"no coverage overlap ({lo} > {hi})"}
   65|     resampled = [c for c in resampled if lo <= c.timestamp <= hi]
   66|     ref = [c for c in ref if lo <= c.timestamp <= hi]
   67|     if len(resampled) != len(ref):
   68|         return {"status": "FAIL",
   69|                 "reason": f"row count in overlap {len(resampled)} != {len(ref)}",
   70|                 "rows_resampled": len(resampled), "rows_fetched": len(ref)}
   71|     for i, (a, b) in enumerate(zip(resampled, ref)):
   72|         if a.timestamp != b.timestamp:
   73|             return {"status": "FAIL", "reason": f"timestamp mismatch at row {i}: {a.timestamp} != {b.timestamp}"}
   74|         for field in ("open", "high", "low", "close"):
   75|             va, vb = float(getattr(a, field)), float(getattr(b, field))
   76|             if va != vb:
   77|                 return {"status": "FAIL",
   78|                         "reason": f"{field} mismatch at row {i} ({a.timestamp}): {va!r} != {vb!r}"}
   79|         va, vb = float(a.volume), float(b.volume)
   80|         denom = max(abs(va), abs(vb), 1e-12)
   81|         if abs(va - vb) / denom > VOL_REL_TOL:
   82|             return {"status": "FAIL",
   83|                     "reason": f"volume mismatch at row {i} ({a.timestamp}): {va!r} vs {vb!r}"}
   84|     return {"status": "PASS", "rows": len(resampled),
   85|             "overlap": [str(lo), str(hi)]}
STUBS (callees outside this flow - signature + first docstring line only)
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stream[2]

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


============================== PACKET D-0584 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0584 (tier D) - root scripts.research.visual_state_sample:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assign_shot -> _sidecar_ts_index -> _bar_epoch_to_broker -> render_item [i] -> _try_import_pil -> build_public_item [i] -> _render_html [i] -> assert_surface_blind [i]
- Called from: scripts.research.visual_state_sample:run

CODE (only these functions are under review; STUBS are context only)
### scripts.research.visual_state_sample:assign_shot  (scripts/research/visual_state_sample.py:403-440)
  403| def assign_shot(item: dict, sidecars: list[dict]) -> dict:
  404|     """Pick a sidecar that contains the full 48-bar context. Fail closed if none."""
  405|     target_ts = item["timestamp"]
  406|     candidates: list[tuple[float, dict, dict]] = []
  407|     for doc in sidecars:
  408|         idx = _sidecar_ts_index(doc)
  409|         if target_ts not in idx:
  410|             continue
  411|         bars = doc["bars"]
  412|         # Require 47 bars to the left of the target in sidecar order.
  413|         pos = next(i for i, b in enumerate(bars) if _bar_epoch_to_broker(
  414|             b["t"], int((doc.get("clock") or {}).get("offset_hours") or 0)
  415|         ) == target_ts)
  416|         if pos < CONTEXT_BARS - 1:
  417|             continue
  418|         window = bars[pos - CONTEXT_BARS + 1: pos + 1]
  419|         if len(window) != CONTEXT_BARS:
  420|             continue
  421|         xs = [b["x"] for b in window]
  422|         if any(xs[i] >= xs[i + 1] for i in range(len(xs) - 1)):
  423|             continue
  424|         px = (xs[-1] - xs[0]) / (CONTEXT_BARS - 1)
  425|         if px < MIN_PX_PER_CANDLE:
  426|             continue
  427|         # Prefer the shot where the target is most centered.
  428|         center = (len(bars) - 1) / 2.0
  429|         candidates.append((abs(pos - center), doc, {"pos": pos, "window": window, "px": px}))
  430|     if not candidates:
  431|         raise SystemExit(
  432|             f"no legible sidecar contains a full {CONTEXT_BARS}-bar context "
  433|             f"for {target_ts} at >= {MIN_PX_PER_CANDLE} px/candle"
  434|         )
  435|     candidates.sort(key=lambda t: t[0])
  436|     _, doc, meta = candidates[0]
  437|     item["shot_name"] = (doc.get("shot") or {}).get("name")
  438|     item["px_per_candle"] = float(meta["px"])
  439|     item["_render"] = {"doc": doc, **meta}
  440|     return item

### scripts.research.visual_state_sample:_sidecar_ts_index  (scripts/research/visual_state_sample.py:395-400)
  395| def _sidecar_ts_index(doc: dict) -> dict[str, dict]:
  396|     offset = int(((doc.get("clock") or {}).get("offset_hours")) or 0)
  397|     out: dict[str, dict] = {}
  398|     for bar in doc.get("bars") or []:
  399|         out[_bar_epoch_to_broker(bar["t"], offset)] = bar
  400|     return out

### scripts.research.visual_state_sample:render_item  (scripts/research/visual_state_sample.py:454-513)
  454| def render_item(item: dict, out_arm1: Path, out_arm2: Path) -> None:
  455|     Image, ImageDraw = _try_import_pil()
  456|     sys.path.insert(0, str(ROOT / "tools" / "tv_forensic"))
  457|     import annotate as an  # local tool; Frame.y_of is the only mapping we use
  458| 
  459|     meta = item["_render"]
  460|     doc = meta["doc"]
  461|     window = meta["window"]
  462|     png_path = Path(doc["_png_path"])
  463|     if not png_path.is_file():
  464|         raise SystemExit(f"shot PNG missing: {png_path}")
  465|     img = Image.open(png_path).convert("RGBA")
  466|     xs = [b["x"] for b in window]
  467|     spacing = (xs[-1] - xs[0]) / (CONTEXT_BARS - 1)
  468|     if spacing < MIN_PX_PER_CANDLE:
  469|         raise SystemExit(
  470|             f"legibility FAIL: {item['item_id']} is {spacing:.3f} px/candle "
  471|             f"(floor {MIN_PX_PER_CANDLE})"
  472|         )
  473|     rect = doc["plot"]["rect"]
  474|     pad = spacing * 0.6
  475|     left = max(0, int(xs[0] - pad))
  476|     right = min(img.width, int(xs[-1] + pad))
  477|     top = max(0, int(rect["y"]) - 4)
  478|     # Extra strip below the plot so the tick sits outside the candles.
  479|     tick_band = 18
  480|     bottom = min(img.height, int(rect["y"] + rect["h"] + tick_band))
  481|     crop = img.crop((left, top, right, bottom))
  482| 
  483|     def _stamp_tick(target: "Image.Image") -> None:
  484|         d = ImageDraw.Draw(target)
  485|         tx = xs[-1] - left
  486|         by = (rect["y"] + rect["h"]) - top + 2
  487|         d.polygon([(tx - 5, by + 10), (tx + 5, by + 10), (tx, by + 2)], fill=TICK_FILL)
  488| 
  489|     arm1 = crop.copy()
  490|     _stamp_tick(arm1)
  491|     arm1_path = out_arm1 / f"{item['item_id']}.png"
  492|     arm1.save(arm1_path)
  493| 
  494|     arm2 = crop.copy()
  495|     fr = an.Frame(doc)
  496|     d2 = ImageDraw.Draw(arm2)
  497|     for price in (item.get("h_ref"), item.get("l_ref")):
  498|         if price is None:
  499|             continue
  500|         try:
  501|             y = fr.y_of(float(price)) - top
  502|         except (TypeError, ValueError):
  503|             continue
  504|         if 0 <= y < arm2.height:
  505|             d2.line([(0, y), (arm2.width, y)], fill=NEUTRAL_LINE, width=1)
  506|     _stamp_tick(arm2)
  507|     arm2_path = out_arm2 / f"{item['item_id']}.png"
  508|     arm2.save(arm2_path)
  509|     item["files"] = {
  510|         "arm1": str(arm1_path.as_posix()),
  511|         "arm2": str(arm2_path.as_posix()),
  512|     }
  513|     item.pop("_render", None)

### scripts.research.visual_state_sample:_try_import_pil  (scripts/research/visual_state_sample.py:443-451)
  443| def _try_import_pil():
  444|     try:
  445|         from PIL import Image, ImageDraw  # type: ignore
  446|     except ImportError as exc:  # pragma: no cover
  447|         raise SystemExit(
  448|             "Pillow is required to render item crops. "
  449|             "Install it or pass --skip-render for a manifest-only run."
  450|         ) from exc
  451|     return Image, ImageDraw

### scripts.research.visual_state_sample:build_public_item  (scripts/research/visual_state_sample.py:631-655)
  631| def build_public_item(it: dict) -> dict:
  632|     """Manifest record: answer key. Never copied into a labeling surface."""
  633|     return {
  634|         "item_id": it["item_id"],
  635|         "display_position": it["display_position"],
  636|         "role": it["role"],
  637|         "timestamp": it["timestamp"],
  638|         "csv_index": it["csv_index"],
  639|         "context_start_index": it["context_start_index"],
  640|         "context_end_index": it["context_end_index"],
  641|         "engine_state": it["engine_state"],
  642|         "engine_from": it.get("engine_from"),
  643|         "direction": it.get("direction"),
  644|         "session": it.get("session"),
  645|         "range_percentile": it.get("range_percentile"),
  646|         "candle_range": it.get("candle_range"),
  647|         "h_ref": it.get("h_ref"),
  648|         "l_ref": it.get("l_ref"),
  649|         "answers": it["answers"],
  650|         "overlaps_prior_item": it["overlaps_prior_item"],
  651|         "shot_name": it.get("shot_name"),
  652|         "px_per_candle": it.get("px_per_candle"),
  653|         "matched_to": it.get("matched_to"),
  654|         "files": it.get("files"),
  655|     }

### scripts.research.visual_state_sample:_render_html  (scripts/research/visual_state_sample.py:516-614)
  516| def _render_html(items: list[dict], arm: str, image_rel: str) -> str:
  517|     body = []
  518|     for it in items:
  519|         q_blocks = []
  520|         for q in QUESTIONS:
  521|             opts = "".join(
  522|                 f'<label><input type="radio" name="{q["id"]}__{it["item_id"]}" '
  523|                 f'value="{val}"> {label}</label>'
  524|                 for val, label in q["options"]
  525|             )
  526|             q_blocks.append(
  527|                 f'<div class="qblock"><p>{html.escape(q["text"])}</p>{opts}'
  528|                 f'<p>Confidence: '
  529|                 f'<label><input type="radio" name="{q["id"]}conf__{it["item_id"]}" value="HIGH"> HIGH</label>'
  530|                 f'<label><input type="radio" name="{q["id"]}conf__{it["item_id"]}" value="MEDIUM"> MEDIUM</label>'
  531|                 f'<label><input type="radio" name="{q["id"]}conf__{it["item_id"]}" value="LOW"> LOW</label>'
  532|                 f'</p></div>'
  533|             )
  534|         body.append(
  535|             f'<section class="item" data-item="{it["item_id"]}" '
  536|             f'data-pos="{it["display_position"]}">'
  537|             f'<h3>Chart {it["display_position"]} of {len(items)}</h3>'
  538|             f'<img src="{html.escape(it["item_id"])}.png" alt="chart">'
  539|             f'{"".join(q_blocks)}'
  540|             f'<label>Visible evidence<br>'
  541|             f'<textarea name="evidence__{it["item_id"]}" rows="3"></textarea></label>'
  542|             f'</section>'
  543|         )
  544|     return f"""<!doctype html><html><head><meta charset="utf-8">
  545| <title>Marked-bar labeling</title>
  546| <style>
  547| body {{ background:#111; color:#eee; font-family:system-ui,sans-serif; max-width:900px;
  548|        margin:0 auto; padding:16px; }}
  549| .item {{ background:#1a1a1a; border-radius:8px; padding:12px; margin-bottom:20px; }}
  550| img {{ width:100%; height:auto; background:#000; }}
  551| .qblock {{ margin-top:10px; }}
  552| .qblock label {{ display:inline-block; margin-right:16px; cursor:pointer; }}
  553| textarea {{ width:100%; background:#000; color:#eee; border:1px solid #333; }}
  554| #progress {{ position:sticky; top:0; background:#111; padding:8px 0; z-index:10; }}
  555| button {{ background:#f5a623; color:#111; border:none; padding:8px 16px; border-radius:4px;
  556|          font-weight:bold; cursor:pointer; }}
  557| </style></head><body>
  558| <div id="progress">Answered: <span id="count">0</span> / {len(items)}
  559| &nbsp; <button id="dl">Download JSONL</button></div>
  560| {"".join(body)}
  561| <script>
  562| const STORE_KEY = "visual_state_{arm}_v1";
  563| function loadState() {{ try {{ return JSON.parse(localStorage.getItem(STORE_KEY)) || {{}}; }}
  564|                         catch(e) {{ return {{}}; }} }}
  565| function saveState(s) {{ localStorage.setItem(STORE_KEY, JSON.stringify(s)); }}
  566| let state = loadState();
  567| function restore() {{
  568|   document.querySelectorAll('input[type=radio]').forEach(inp => {{
  569|     const [q, itemId] = inp.name.split('__');
  570|     if (state[itemId] && state[itemId][q] === inp.value) inp.checked = true;
  571|   }});
  572|   document.querySelectorAll('textarea').forEach(t => {{
  573|     const itemId = t.name.split('__')[1];
  574|     if (state[itemId] && state[itemId].evidence) t.value = state[itemId].evidence;
  575|   }});
  576|   updateCount();
  577| }}
  578| function updateCount() {{
  579|   let answered = 0;
  580|   document.querySelectorAll('.item').forEach(sec => {{
  581|     const id = sec.getAttribute('data-item');
  582|     if (state[id] && state[id].v1) answered += 1;
  583|   }});
  584|   document.getElementById('count').textContent = answered;
  585| }}
  586| document.addEventListener('change', ev => {{
  587|   const t = ev.target;
  588|   if (!t.name || !t.name.includes('__')) return;
  589|   const [q, itemId] = t.name.split('__');
  590|   state[itemId] = state[itemId] || {{item_id: itemId}};
  591|   if (t.name.startsWith('evidence')) state[itemId].evidence = t.value;
  592|   else state[itemId][q] = t.value;
  593|   saveState(state); updateCount();
  594| }});
  595| document.addEventListener('input', ev => {{
  596|   const t = ev.target;
  597|   if (t.tagName === 'TEXTAREA' && t.name && t.name.includes('__')) {{
  598|     const itemId = t.name.split('__')[1];
  599|     state[itemId] = state[itemId] || {{item_id: itemId}};
  600|     state[itemId].evidence = t.value;
  601|     saveState(state);
  602|   }}
  603| }});
  604| document.getElementById('dl').onclick = () => {{
  605|   const lines = Object.values(state).map(o => JSON.stringify(o));
  606|   const blob = new Blob([lines.join('\\n')], {{type: 'application/jsonl'}});
  607|   const a = document.createElement('a');
  608|   a.href = URL.createObjectURL(blob);
  609|   a.download = '{arm}_labels.jsonl';
  610|   a.click();
  611| }};
  612| restore();
  613| </script></body></html>
  614| """

### scripts.research.visual_state_sample:assert_surface_blind  (scripts/research/visual_state_sample.py:617-628)
  617| def assert_surface_blind(text: str, items: list[dict]) -> None:
  618|     """Mechanical blinding: no timestamp, no engine field, no CRT noun."""
  619|     low = text.lower()
  620|     for tok in BANNED_SURFACE_TOKENS:
  621|         if tok in low:
  622|             raise AssertionError(f"labeling surface leaks banned token {tok!r}")
  623|     for it in items:
  624|         if it["timestamp"] in text:
  625|             raise AssertionError(f"labeling surface leaks timestamp {it['timestamp']}")
  626|         if it.get("engine_state") and str(it["engine_state"]).lower() in low:
  627|             # engine_state is a CRT noun already banned; keep the explicit check
  628|             raise AssertionError("labeling surface leaks engine_state")
TRIVIAL (omitted, <= 4 lines): _bar_epoch_to_broker

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7], ?.y_of[2]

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


============================== PACKET D-0585 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0585 (tier D) - root scripts.research.visual_state_sample:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_parser -> run -> assert_user_predictions_sealed -> recorded_seal_digest -> load_events -> _norm_ts -> load_trace_by_ts
- Called from: scripts.research.visual_state_sample:load_csv_rows

CODE (only these functions are under review; STUBS are context only)
### scripts.research.visual_state_sample:build_parser  (scripts/research/visual_state_sample.py:734-746)
  734| def build_parser() -> argparse.ArgumentParser:
  735|     p = argparse.ArgumentParser(description="Blinded visual CRT state-fidelity sampler")
  736|     p.add_argument("--seed", type=int, default=DEFAULT_SEED)
  737|     p.add_argument("--out-dir", default=str(ROOT / "results" / "visual_crt_state_fidelity"))
  738|     p.add_argument("--events", default=str(DEFAULT_EVENTS))
  739|     p.add_argument("--trace", default=str(DEFAULT_TRACE))
  740|     p.add_argument("--csv", default=str(DEFAULT_CSV))
  741|     p.add_argument("--shots-dir", default=str(DEFAULT_SHOTS))
  742|     p.add_argument("--allow-unsealed", action="store_true",
  743|                    help="TEST ONLY. Emit a sample before the user-prediction SHA is recorded.")
  744|     p.add_argument("--skip-render", action="store_true",
  745|                    help="Manifest + HTML only (used by floors that do not need pixels).")
  746|     return p

### scripts.research.visual_state_sample:run  (scripts/research/visual_state_sample.py:658-731)
  658| def run(args: argparse.Namespace) -> Path:
  659|     if not args.allow_unsealed:
  660|         assert_user_predictions_sealed(PREREG, SEALED)
  661|     rng = random.Random(int(args.seed))
  662|     events = load_events(Path(args.events))
  663|     trace = load_trace_by_ts(Path(args.trace))
  664|     consistency = verify_config_consistency(events, trace)
  665|     rows = load_csv_rows(Path(args.csv))
  666|     items, balance = select_items(events, trace, rows, rng)
  667| 
  668|     out = Path(args.out_dir)
  669|     arm1 = out / "arm1"
  670|     arm2 = out / "arm2"
  671|     arm1.mkdir(parents=True, exist_ok=True)
  672|     arm2.mkdir(parents=True, exist_ok=True)
  673| 
  674|     sidecars: list[dict] = []
  675|     if not args.skip_render:
  676|         sidecars = load_sidecars(Path(args.shots_dir))
  677|         if not sidecars:
  678|             raise SystemExit(f"no sidecars in {args.shots_dir}")
  679|         for it in items:
  680|             assign_shot(it, sidecars)
  681|             render_item(it, arm1, arm2)
  682|     else:
  683|         for it in items:
  684|             it["files"] = {
  685|                 "arm1": f"arm1/{it['item_id']}.png",
  686|                 "arm2": f"arm2/{it['item_id']}.png",
  687|             }
  688| 
  689|     public = [build_public_item(it) for it in items]
  690|     html1 = _render_html(items, "arm1", "arm1")
  691|     html2 = _render_html(items, "arm2", "arm2")
  692|     assert_surface_blind(html1, items)
  693|     assert_surface_blind(html2, items)
  694|     (arm1 / "label.html").write_text(html1, encoding="utf-8")
  695|     (arm2 / "label.html").write_text(html2, encoding="utf-8")
  696| 
  697|     # Copy the brief next to each arm so a labeler does not need the repo tree.
  698|     brief = (ROOT / "docs" / "research" / "visual-crt-labeler-brief.md").read_text(encoding="utf-8")
  699|     assert_surface_blind(brief, items)
  700|     (arm1 / "brief.md").write_text(brief, encoding="utf-8")
  701|     (arm2 / "brief.md").write_text(brief, encoding="utf-8")
  702| 
  703|     manifest = {
  704|         "seed": int(args.seed),
  705|         "context_bars": CONTEXT_BARS,
  706|         "min_px_per_candle": MIN_PX_PER_CANDLE,
  707|         "events_path": str(Path(args.events)),
  708|         "trace_path": str(Path(args.trace)),
  709|         "csv_path": str(Path(args.csv)),
  710|         "events_sha256": _sha256_file(Path(args.events)),
  711|         "trace_sha256": _sha256_file(Path(args.trace)),
  712|         "csv_sha256": _sha256_file(Path(args.csv)),
  713|         "config_consistency": consistency,
  714|         "control_balance": balance,
  715|         "n_items": len(public),
  716|         "join": "timestamp",
  717|         "sealed_sha256": recorded_seal_digest() if not args.allow_unsealed else None,
  718|         "allow_unsealed": bool(args.allow_unsealed),
  719|         "skip_render": bool(args.skip_render),
  720|         "arm1_labeler": None,
  721|         "arm2_labeler": None,
  722|         "arm_independence_rule": (
  723|             "Arm 1 and Arm 2 must be labelled by different cold agents. "
  724|             "Record agent ids here before scoring."
  725|         ),
  726|         "items": public,
  727|     }
  728|     (out / "manifest.json").write_text(
  729|         json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
  730|     )
  731|     return out

### scripts.research.visual_state_sample:assert_user_predictions_sealed  (scripts/research/visual_state_sample.py:94-115)
   94| def assert_user_predictions_sealed(
   95|     prereg_path: Path | None = None,
   96|     sealed_path: Path | None = None,
   97| ) -> str:
   98|     prereg_path = prereg_path or PREREG
   99|     sealed_path = sealed_path or SEALED
  100|     digest = recorded_seal_digest(prereg_path)
  101|     if digest is None:
  102|         raise SystemExit(
  103|             "prereg SHA-256 slot is empty — will not emit the real item set "
  104|             "until the user seals docs/research/visual-crt-user-predictions.SEALED.md "
  105|             "and the digest is recorded. Tests may pass --allow-unsealed."
  106|         )
  107|     if not sealed_path.is_file():
  108|         raise SystemExit(f"sealed prediction file missing: {sealed_path}")
  109|     actual = _sha256_file(sealed_path)
  110|     if actual != digest:
  111|         raise SystemExit(
  112|             f"sealed file SHA-256 {actual} != recorded {digest} — "
  113|             "predictions moved after seal, or the recorded digest is wrong"
  114|         )
  115|     return digest

### scripts.research.visual_state_sample:recorded_seal_digest  (scripts/research/visual_state_sample.py:83-91)
   83| def recorded_seal_digest(prereg_path: Path | None = None) -> str | None:
   84|     text = (prereg_path or PREREG).read_text(encoding="utf-8")
   85|     m = SHA_SLOT_RE.search(text)
   86|     if not m:
   87|         return None
   88|     val = m.group("digest")
   89|     if val.startswith("<"):
   90|         return None
   91|     return val.lower()

### scripts.research.visual_state_sample:load_events  (scripts/research/visual_state_sample.py:118-128)
  118| def load_events(path: Path) -> list[dict]:
  119|     out: list[dict] = []
  120|     with path.open(encoding="utf-8") as fh:
  121|         for line in fh:
  122|             line = line.strip()
  123|             if not line:
  124|                 continue
  125|             rec = json.loads(line)
  126|             rec["_ts"] = _norm_ts(rec["timestamp"])
  127|             out.append(rec)
  128|     return out

### scripts.research.visual_state_sample:_norm_ts  (scripts/research/visual_state_sample.py:74-80)
   74| def _norm_ts(ts: object) -> str:
   75|     if ts is None:
   76|         raise ValueError("timestamp is required (join is never by candle_index)")
   77|     s = str(ts).replace("T", " ").replace("Z", "")
   78|     if "." in s:
   79|         s = s.split(".", 1)[0]
   80|     return s[:19]

### scripts.research.visual_state_sample:load_trace_by_ts  (scripts/research/visual_state_sample.py:131-140)
  131| def load_trace_by_ts(path: Path) -> dict[str, dict]:
  132|     by_ts: dict[str, dict] = {}
  133|     with path.open(encoding="utf-8") as fh:
  134|         for line in fh:
  135|             line = line.strip()
  136|             if not line:
  137|                 continue
  138|             rec = json.loads(line)
  139|             by_ts[_norm_ts(rec["timestamp"])] = rec
  140|     return by_ts
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.visual_state_sample:verify_config_consistency  scripts/research/visual_state_sample.py:143  `def verify_config_consistency(events: list[dict], trace: dict[str, dict]) -> dict:`  - Fail closed if events and trace disagree on state at any shared timestamp.
- scripts.research.visual_state_sample:load_csv_rows  scripts/research/visual_state_sample.py:197  `def load_csv_rows(path: Path) -> list[dict]:`
- scripts.research.visual_state_sample:select_items  scripts/research/visual_state_sample.py:220  `def select_items(`
- scripts.research.visual_state_sample:load_sidecars  scripts/research/visual_state_sample.py:362  `def load_sidecars(shots_dir: Path) -> list[dict]:`
- scripts.research.visual_state_sample:assign_shot  scripts/research/visual_state_sample.py:403  `def assign_shot(item: dict, sidecars: list[dict]) -> dict:`  - Pick a sidecar that contains the full 48-bar context. Fail closed if none.
- scripts.research.visual_state_sample:render_item  scripts/research/visual_state_sample.py:454  `def render_item(item: dict, out_arm1: Path, out_arm2: Path) -> None:`
- scripts.research.visual_state_sample:build_public_item  scripts/research/visual_state_sample.py:631  `def build_public_item(it: dict) -> dict:`  - Manifest record: answer key. Never copied into a labeling surface.
- scripts.research.visual_state_sample:_render_html  scripts/research/visual_state_sample.py:516  `def _render_html(items: list[dict], arm: str, image_rel: str) -> str:`
- scripts.research.visual_state_sample:assert_surface_blind  scripts/research/visual_state_sample.py:617  `def assert_surface_blind(text: str, items: list[dict]) -> None:`  - Mechanical blinding: no timestamp, no engine field, no CRT noun.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
TRIVIAL (omitted, <= 4 lines): main

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


EPIC-86 TIER D batch 77 (wave D2): 7 flows, ~1392 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0464 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0464 (tier D) - root scripts.research.high_acceptance_structural_scan:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_inputs -> build_structural_features -> add_local_atr -> cohort_contrast -> _cohens_d -> pooled_correlation
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_structural_scan:main  (scripts/research/high_acceptance_structural_scan.py:252-296)
  252| def main() -> None:
  253|     df = load_inputs()
  254|     feat = build_structural_features(df)
  255| 
  256|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  257|     feat.to_parquet(OUT_PARQUET_FEATURES, engine="pyarrow", index=False)
  258|     feat.to_csv(OUT_CSV_FEATURES, index=False)
  259| 
  260|     score = feat["acceptance_score_atr_norm"]
  261|     weak_threshold = np.percentile(score.dropna(), WEAK_PCT)
  262|     weak = feat[score <= weak_threshold]
  263| 
  264|     cohorts_out = {}
  265|     for pct in STRONG_PCTS:
  266|         strong_threshold = np.percentile(score.dropna(), 100 - pct)
  267|         strong = feat[score >= strong_threshold]
  268|         cohorts_out[f"top_{pct}pct"] = {
  269|             "n_strong": int(len(strong)),
  270|             "n_weak": int(len(weak)),
  271|             "strong_threshold_atr_norm": float(strong_threshold),
  272|             "weak_threshold_atr_norm": float(weak_threshold),
  273|             "contrast": cohort_contrast(strong, weak),
  274|         }
  275| 
  276|     summary = {
  277|         "horizon": HORIZON,
  278|         "n_population": int(len(feat)),
  279|         "primary_reporting_cohort": f"top_{PRIMARY_STRONG_PCT}pct",
  280|         "cohorts": cohorts_out,
  281|         "pooled_correlation_full_population": pooled_correlation(feat),
  282|         "note": (
  283|             "Effect sizes and correlations only. No classification, no trading meaning, no "
  284|             "ontology vocabulary attached. is_new_high_* / bars_since_prior_higher_high are "
  285|             "plain rolling-max arithmetic, not a registered ontology feature."
  286|         ),
  287|     }
  288|     OUT_SUMMARY_JSON.write_text(json.dumps(summary, indent=2, default=str))
  289| 
  290|     print(f"N=500 population: {len(feat)}")
  291|     for pct in STRONG_PCTS:
  292|         print(f"  top {pct}% n={cohorts_out[f'top_{pct}pct']['n_strong']}")
  293|     print(f"  bottom {WEAK_PCT}% n={len(weak)}")
  294|     print(f"wrote: {OUT_PARQUET_FEATURES}")
  295|     print(f"wrote: {OUT_CSV_FEATURES}")
  296|     print(f"wrote: {OUT_SUMMARY_JSON}")

### scripts.research.high_acceptance_structural_scan:load_inputs  (scripts/research/high_acceptance_structural_scan.py:69-79)
   69| def load_inputs() -> pd.DataFrame:
   70|     raw = pd.read_parquet(RAW_PARQUET)
   71|     cand = pd.read_parquet(CANDIDATES_PARQUET)
   72|     cand = cand[cand["N"] == HORIZON].reset_index(drop=True)
   73|     df = cand.merge(
   74|         raw[["open", "high", "low", "close", "volume"]],
   75|         left_on="candidate_index",
   76|         right_index=True,
   77|         how="left",
   78|     )
   79|     return df.sort_values("candidate_index").reset_index(drop=True)

### scripts.research.high_acceptance_structural_scan:build_structural_features  (scripts/research/high_acceptance_structural_scan.py:91-158)
   91| def build_structural_features(df: pd.DataFrame) -> pd.DataFrame:
   92|     raw = pd.read_parquet(RAW_PARQUET)
   93|     raw["atr_local"] = add_local_atr(raw)
   94|     raw["sma20"] = raw["close"].rolling(20, min_periods=20).mean()
   95|     high, low, close, open_ = raw["high"], raw["low"], raw["close"], raw["open"]
   96| 
   97|     rng = high - low
   98|     body = (close - open_).abs()
   99|     upper_wick = high - pd.concat([open_, close], axis=1).max(axis=1)
  100|     lower_wick = pd.concat([open_, close], axis=1).min(axis=1) - low
  101| 
  102|     feat = pd.DataFrame(index=raw.index)
  103|     feat["range"] = rng
  104|     feat["body"] = body
  105|     with np.errstate(divide="ignore", invalid="ignore"):
  106|         feat["body_frac"] = np.where(rng > 0, body / rng, np.nan)
  107|         feat["upper_wick_frac"] = np.where(rng > 0, upper_wick / rng, np.nan)
  108|         feat["lower_wick_frac"] = np.where(rng > 0, lower_wick / rng, np.nan)
  109|         feat["close_position_in_range"] = np.where(rng > 0, (close - low) / rng, np.nan)
  110|     feat["direction_up"] = (close > open_)
  111|     feat["volume_raw"] = raw["volume"]
  112|     vol_roll = raw["volume"].rolling(VOLUME_ZSCORE_WINDOW, min_periods=VOLUME_ZSCORE_WINDOW)
  113|     feat["volume_zscore"] = (raw["volume"] - vol_roll.mean()) / vol_roll.std()
  114| 
  115|     feat["atr_local"] = raw["atr_local"]
  116|     atr_roll = raw["atr_local"].rolling(ATR_ZSCORE_WINDOW, min_periods=ATR_ZSCORE_WINDOW)
  117|     feat["atr_zscore"] = (raw["atr_local"] - atr_roll.mean()) / atr_roll.std()
  118|     with np.errstate(divide="ignore", invalid="ignore"):
  119|         feat["range_to_atr"] = np.where(raw["atr_local"] > 0, rng / raw["atr_local"], np.nan)
  120| 
  121|     feat["ret_5"] = close.pct_change(5)
  122|     feat["ret_20"] = close.pct_change(20)
  123|     feat["ret_50"] = close.pct_change(50)
  124|     with np.errstate(divide="ignore", invalid="ignore"):
  125|         feat["dist_from_sma20"] = np.where(
  126|             raw["atr_local"] > 0, (close - raw["sma20"]) / raw["atr_local"], np.nan
  127|         )
  128|         feat["sma20_slope_5"] = np.where(
  129|             raw["atr_local"] > 0, (raw["sma20"] - raw["sma20"].shift(5)) / raw["atr_local"], np.nan
  130|         )
  131| 
  132|     for w in NEW_HIGH_WINDOWS:
  133|         rolling_max = high.rolling(w, min_periods=w).max()
  134|         feat[f"is_new_high_{w}"] = high >= rolling_max
  135| 
  136|     bars_since = np.full(len(raw), np.nan)
  137|     high_vals = high.to_numpy()
  138|     for i in range(len(raw)):
  139|         lo = max(0, i - PRIOR_HIGHER_HIGH_LOOKBACK)
  140|         window = high_vals[lo:i]
  141|         if len(window) == 0:
  142|             continue
  143|         higher = np.where(window > high_vals[i])[0]
  144|         if len(higher):
  145|             bars_since[i] = i - (lo + higher[-1])
  146|     feat["bars_since_prior_higher_high"] = bars_since
  147| 
  148|     ts = raw["timestamp"]
  149|     feat["hour_of_day"] = ts.dt.hour
  150|     feat["day_of_week"] = ts.dt.dayofweek
  151| 
  152|     accepted_at_i = pd.Series(False, index=raw.index)
  153|     for _, row in df.iterrows():
  154|         accepted_at_i.iloc[int(row["candidate_index"])] = bool(row["acceptance_score"] > 0)
  155|     feat["prior_candidate_accepted"] = accepted_at_i.shift(1).fillna(False)
  156| 
  157|     merged = df.merge(feat, left_on="candidate_index", right_index=True, how="left")
  158|     return merged

### scripts.research.high_acceptance_structural_scan:add_local_atr  (scripts/research/high_acceptance_structural_scan.py:82-88)
   82| def add_local_atr(raw: pd.DataFrame) -> pd.Series:
   83|     high, low, close = raw["high"], raw["low"], raw["close"]
   84|     prev_close = close.shift(1)
   85|     tr = pd.concat(
   86|         [(high - low).abs(), (high - prev_close).abs(), (low - prev_close).abs()], axis=1
   87|     ).max(axis=1)
   88|     return tr.rolling(14, min_periods=14).mean()

### scripts.research.high_acceptance_structural_scan:cohort_contrast  (scripts/research/high_acceptance_structural_scan.py:172-229)
  172| def cohort_contrast(strong: pd.DataFrame, weak: pd.DataFrame) -> dict:
  173|     continuous = {}
  174|     for col in CONTINUOUS_COLS:
  175|         a, b = strong[col], weak[col]
  176|         d = _cohens_d(a, b)
  177|         try:
  178|             _, p = mannwhitneyu(a.dropna(), b.dropna(), alternative="two-sided")
  179|         except ValueError:
  180|             p = float("nan")
  181|         continuous[col] = {
  182|             "strong_mean": float(a.mean()) if a.notna().any() else None,
  183|             "weak_mean": float(b.mean()) if b.notna().any() else None,
  184|             "cohens_d": d,
  185|             "mannwhitney_p": float(p),
  186|         }
  187| 
  188|     boolean = {}
  189|     for col in BOOLEAN_COLS:
  190|         a, b = strong[col].astype(bool), weak[col].astype(bool)
  191|         rate_a, rate_b = float(a.mean()), float(b.mean())
  192|         table = [[int(a.sum()), int((~a).sum())], [int(b.sum()), int((~b).sum())]]
  193|         try:
  194|             _, p = fisher_exact(table)
  195|         except ValueError:
  196|             p = float("nan")
  197|         boolean[col] = {
  198|             "strong_rate": rate_a,
  199|             "weak_rate": rate_b,
  200|             "rate_diff": rate_a - rate_b,
  201|             "fisher_p": float(p),
  202|         }
  203| 
  204|     ranked = []
  205|     for col, stats in continuous.items():
  206|         if stats["cohens_d"] is not None and not np.isnan(stats["cohens_d"]):
  207|             ranked.append({"characteristic": col, "kind": "continuous", "effect_size": stats["cohens_d"]})
  208|     for col, stats in boolean.items():
  209|         ranked.append({"characteristic": col, "kind": "boolean", "effect_size": stats["rate_diff"]})
  210|     ranked.sort(key=lambda r: abs(r["effect_size"]), reverse=True)
  211| 
  212|     calendar = {}
  213|     for col in CALENDAR_COLS:
  214|         buckets = sorted(set(strong[col].dropna().unique()) | set(weak[col].dropna().unique()))
  215|         calendar[col] = [
  216|             {
  217|                 "bucket": int(b),
  218|                 "strong_fraction": float((strong[col] == b).mean()),
  219|                 "weak_fraction": float((weak[col] == b).mean()),
  220|             }
  221|             for b in buckets
  222|         ]
  223| 
  224|     return {
  225|         "continuous": continuous,
  226|         "boolean": boolean,
  227|         "ranked_by_abs_effect_size": ranked,
  228|         "calendar": calendar,
  229|     }

### scripts.research.high_acceptance_structural_scan:_cohens_d  (scripts/research/high_acceptance_structural_scan.py:161-169)
  161| def _cohens_d(a: pd.Series, b: pd.Series) -> float:
  162|     a, b = a.dropna(), b.dropna()
  163|     n1, n2 = len(a), len(b)
  164|     if n1 < 2 or n2 < 2:
  165|         return float("nan")
  166|     pooled_std = np.sqrt(((n1 - 1) * a.var() + (n2 - 1) * b.var()) / (n1 + n2 - 2))
  167|     if pooled_std == 0 or np.isnan(pooled_std):
  168|         return float("nan")
  169|     return float((a.mean() - b.mean()) / pooled_std)

### scripts.research.high_acceptance_structural_scan:pooled_correlation  (scripts/research/high_acceptance_structural_scan.py:232-249)
  232| def pooled_correlation(df: pd.DataFrame) -> dict:
  233|     target = df["acceptance_score_atr_norm"]
  234|     out = {}
  235|     for col in CONTINUOUS_COLS:
  236|         sub = df[[col]].join(target.rename("target")).dropna()
  237|         if len(sub) < 3:
  238|             out[col] = {"n": len(sub), "spearman_r": None, "p": None}
  239|             continue
  240|         r, p = spearmanr(sub[col], sub["target"])
  241|         out[col] = {"n": len(sub), "spearman_r": float(r), "p": float(p)}
  242|     for col in BOOLEAN_COLS:
  243|         sub = df[[col]].astype({col: float}).join(target.rename("target")).dropna()
  244|         if len(sub) < 3:
  245|             out[col] = {"n": len(sub), "spearman_r": None, "p": None}
  246|             continue
  247|         r, p = spearmanr(sub[col], sub["target"])
  248|         out[col] = {"n": len(sub), "spearman_r": float(r), "p": float(p)}
  249|     return out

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


============================== PACKET D-0465 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0465 (tier D) - root scripts.research.htf_objective_gate_shadow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _event_line_diff -> _verdict [i]
- Called from: scripts.research.htf_objective_gate_shadow:_run_scope
KNOWN (already recorded - do NOT re-report these):
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF

CODE (only these functions are under review; STUBS are context only)
### scripts.research.htf_objective_gate_shadow:_event_line_diff  (scripts/research/htf_objective_gate_shadow.py:215-229)
  215| def _event_line_diff(off_events: list[dict], on_events: list[dict]) -> dict:
  216|     off_lines = [json.dumps(e, sort_keys=True) for e in off_events]
  217|     on_lines = [json.dumps(e, sort_keys=True) for e in on_events]
  218|     n = min(len(off_lines), len(on_lines))
  219|     differing = [
  220|         {"index": i, "off": off_events[i], "on": on_events[i]}
  221|         for i in range(n) if off_lines[i] != on_lines[i]
  222|     ]
  223|     return {
  224|         "n_off": len(off_lines),
  225|         "n_on": len(on_lines),
  226|         "same_length": len(off_lines) == len(on_lines),
  227|         "n_differing_lines": len(differing),
  228|         "differing_lines": differing[:50],  # cap — full arrays live in the per-arm ledgers
  229|     }

### scripts.research.htf_objective_gate_shadow:_verdict  (scripts/research/htf_objective_gate_shadow.py:232-253)
  232| def _verdict(off: dict, on: dict, diff: dict) -> str:
  233|     off_trades = off["approved_trades"] or 0
  234|     on_trades = on["approved_trades"] or 0
  235|     objective_fired = any(
  236|         k.startswith(OBJECTIVE_REASON_PREFIX) for k in on["filter_rejected_reasons"]
  237|     )
  238|     if not objective_fired:
  239|         return "NOT_REACHED (objective elif never fired on the ON arm — vacuous comparison)"
  240|     if off_trades == 0 and on_trades == 0:
  241|         if diff["n_differing_lines"] == 0:
  242|             return "INERT (gate reachable, no reject fired, ledger byte-identical)"
  243|         return "NOT_MEASURABLE (gate fired on the ON arm; 0 trades on both arms so no economic delta exists to measure)"
  244|     off_e = off.get("avg_rr_net") or 0.0
  245|     on_e = on.get("avg_rr_net") or 0.0
  246|     delta = round(on_e - off_e, 4)
  247|     if off_trades != on_trades:
  248|         return f"UNDETERMINED (trade count changed {off_trades}->{on_trades}; book-level, not per-trade nested — read the full ledger)"
  249|     if delta > 1e-9:
  250|         return f"HELPFUL (avg_rr_net delta={delta:+.4f})"
  251|     if delta < -1e-9:
  252|         return f"HARMFUL (avg_rr_net delta={delta:+.4f})"
  253|     return f"NEUTRAL (avg_rr_net delta={delta:+.4f})"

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


============================== PACKET D-0483 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0483 (tier D) - root scripts.research.link001_choch_measurement:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_resolver_pass
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.link001_choch_measurement:main  (scripts/research/link001_choch_measurement.py:113-274)
  113| def main() -> int:
  114|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  115|     from features.feature_schema import CANONICAL_FEATURES
  116| 
  117|     PROBE_ROOT.mkdir(parents=True, exist_ok=True)
  118| 
  119|     print(f"[1/4] Loading frozen engine timeline from {DEFAULT_EVENTS} ...")
  120|     engine_ctx = cm.prepare_engine_context(
  121|         DEFAULT_OHLCV, DEFAULT_EVENTS, reference_summary_path=DEFAULT_SUMMARY
  122|     )
  123| 
  124|     print("[2/4] Running FeaturePipeline once, shared by both resolver passes ...")
  125|     enriched = cm.compute_enriched_frame(DEFAULT_OHLCV)
  126|     source_indices = [int(v) for v in enriched["_src_idx"].tolist()]
  127| 
  128|     ts_col = None
  129|     for cand in ("timestamp", "time", "datetime"):
  130|         if cand in enriched.columns:
  131|             ts_col = cand
  132|             break
  133|     if ts_col is not None:
  134|         enriched = enriched.copy()
  135|         enriched[ts_col] = pd.to_datetime(enriched[ts_col])
  136| 
  137|     n_raw = int(_corpus_load(DEFAULT_OHLCV, sequence_check=False).n_rows)  # CH-corpus-ssot
  138| 
  139|     results = {}
  140|     for variant in ("base", "choch"):
  141|         print(f"[3/4] Sequential resolve() pass -- variant={variant!r} ...")
  142|         resolver = CRTStateResolver(instrument=INSTRUMENT, variant=variant)
  143|         thr = resolver._config.get("thresholds", {})
  144|         rsi_ob = float(thr.get("rsi_overbought", 70.0))
  145|         rsi_os = float(thr.get("rsi_oversold", 30.0))
  146|         life = thr.get("lifecycle") or {}
  147|         cph = int(life.get("htf_candles_per_range", 4))
  148|         engine_htf_ids = build_htf_id_timeline(n_raw, candles_per_htf=cph, instrument=INSTRUMENT)
  149| 
  150|         first_src = int(source_indices[0]) if source_indices else 0
  151|         if getattr(resolver, "_sweep_geometry", "pipeline_swing") == "htf_range" and first_src > 0:
  152|             df_raw = _corpus_load(DEFAULT_OHLCV, sequence_check=False).frame()
  153|             df_raw.columns = [c.lower() for c in df_raw.columns]
  154|             raw_o = df_raw["open"].astype(float).tolist()
  155|             raw_h = df_raw["high"].astype(float).tolist()
  156|             raw_l = df_raw["low"].astype(float).tolist()
  157|             raw_c = df_raw["close"].astype(float).tolist()
  158|             for i in range(first_src):
  159|                 hid = engine_htf_ids[i] if i < len(engine_htf_ids) else None
  160|                 resolver.seed_ohlc(raw_o[i], raw_h[i], raw_l[i], raw_c[i], htf_id=hid)
  161|             resolver.finalize_seed_range()
  162| 
  163|         res_states, res_sites = _run_resolver_pass(
  164|             resolver, enriched, engine_htf_ids, source_indices,
  165|             CANONICAL_FEATURES, thr, rsi_ob, rsi_os, ts_col,
  166|         )
  167| 
  168|         engine_states = engine_ctx.timeline.exit_states  # matches run_once's default engine_mode
  169|         report = cm.build_confusion(
  170|             engine_states, res_states, source_indices,
  171|             engine_mode="exit", reference=engine_ctx.reference,
  172|             engine_events=engine_ctx.events, max_episodes=10_000,
  173|             resolution_sites=res_sites,
  174|         )
  175|         results[variant] = {
  176|             "resolver_config": {
  177|                 "variant_id": resolver.variant_id,
  178|                 "enabled_links": sorted(resolver.enabled_links),
  179|                 "required_when_features_count": len(resolver.required_when_features),
  180|             },
  181|             "report": report,
  182|             "per_state": per_state_summary(report),
  183|         }
  184|         print(f"      variant={variant!r}: agreement={report.agreement}/{report.total} "
  185|               f"({report.agreement / report.total:.4%})" if report.total else "      n/a")
  186| 
  187|     print("[4/4] Comparing base vs choch ...")
  188|     base_ps = results["base"]["per_state"]
  189|     choch_ps = results["choch"]["per_state"]
  190|     ok, violations = anti_simpson_ok(base_ps, choch_ps)
  191| 
  192|     base_report = results["base"]["report"]
  193|     choch_report = results["choch"]["report"]
  194|     base_agree_pct = base_report.agreement / base_report.total if base_report.total else 0.0
  195|     choch_agree_pct = choch_report.agreement / choch_report.total if choch_report.total else 0.0
  196| 
  197|     per_state_delta = {}
  198|     for s in sorted(set(base_ps) | set(choch_ps)):
  199|         b = base_ps.get(s, {})
  200|         c = choch_ps.get(s, {})
  201|         per_state_delta[s] = {
  202|             "base": b, "choch": c,
  203|             "resolver_n_delta": (c.get("resolver_n", 0) - b.get("resolver_n", 0))
  204|                 if b and c else None,
  205|         }
  206| 
  207|     n_matrix_cells_changed = sum(
  208|         1 for k in set(base_report.matrix) | set(choch_report.matrix)
  209|         if base_report.matrix.get(k, 0) != choch_report.matrix.get(k, 0)
  210|     )
  211| 
  212|     verdict_lines = [
  213|         f"base agreement:  {base_report.agreement}/{base_report.total} ({base_agree_pct:.4%})",
  214|         f"choch agreement: {choch_report.agreement}/{choch_report.total} ({choch_agree_pct:.4%})",
  215|         f"agreement delta: {(choch_agree_pct - base_agree_pct):+.4%}",
  216|         f"confusion-matrix cells that changed: {n_matrix_cells_changed}",
  217|         f"anti-Simpson guard (base vs choch, POWERED states only): "
  218|         f"{'PASS' if ok else 'VIOLATIONS: ' + '; '.join(violations)}",
  219|         "AUTHORITY: none. Wiring-phase measurement only (crt_resolver_links.yaml "
  220|         "'no variant is canonical during the wiring phase') -- grants no production "
  221|         "authority regardless of result (CLAUDE.md S6.5).",
  222|     ]
  223|     if n_matrix_cells_changed == 0:
  224|         verdict_lines.append(
  225|             "NULL RESULT: the confusion matrix is byte-identical between base and choch. "
  226|             "The DISPLACEMENT dwell clause this link adds never changes the resolver's "
  227|             "output on this corpus -- either change_of_character rarely/never takes a "
  228|             "non-zero value during DISPLACEMENT dwell here, or (per this session's Phase-A "
  229|             "finding pattern) a different funnel/gate already fully determines these bars "
  230|             "before the when: block is reached. Do not assume a mechanism without reading "
  231|             "results.rows / predicate_affinity -- this script does not attribute a null."
  232|         )
  233| 
  234|     def _confusion_report_to_dict(r: "cm.ConfusionReport") -> dict:
  235|         return {
  236|             "engine_mode": r.engine_mode,
  237|             "agreement": r.agreement,
  238|             "total": r.total,
  239|             "n_aligned_bars": r.n_aligned_bars,
  240|             "engine_counts": dict(r.engine_counts),
  241|             "resolver_counts": dict(r.resolver_counts),
  242|             "matrix": {f"{k[0]}|{k[1]}": v for k, v in r.matrix.items()},
  243|             "top_confusions": r.top_confusions,
  244|             "residual_site_counts": r.residual_site_counts,
  245|             "residual_pre_predicate": r.residual_pre_predicate,
  246|             "residual_predicate_derived": r.residual_predicate_derived,
  247|             "residual_site_unattributed": r.residual_site_unattributed,
  248|         }
  249| 
  250|     out = {
  251|         "probe": "link001_choch_measurement",
  252|         "purpose": "measure whether binding LINK-001 (change_of_character on "
  253|                    "DISPLACEMENT) changes resolver/engine agreement vs base; "
  254|                    "wiring-phase only, grants no authority regardless of result",
  255|         "ohlcv": str(DEFAULT_OHLCV),
  256|         "events": str(DEFAULT_EVENTS),
  257|         "base": {
  258|             "resolver_config": results["base"]["resolver_config"],
  259|             "report": _confusion_report_to_dict(base_report),
  260|             "per_state": base_ps,
  261|         },
  262|         "choch": {
  263|             "resolver_config": results["choch"]["resolver_config"],
  264|             "report": _confusion_report_to_dict(choch_report),
  265|             "per_state": choch_ps,
  266|         },
  267|         "per_state_delta": per_state_delta,
  268|         "anti_simpson": {"ok": ok, "violations": violations},
  269|         "verdict": verdict_lines,
  270|     }
  271|     OUT_JSON.write_text(json.dumps(out, indent=2, sort_keys=False, default=str), encoding="utf-8")
  272|     print(f"\nWrote {OUT_JSON}")
  273|     print("\n".join(verdict_lines))
  274|     return 0

### scripts.research.link001_choch_measurement:_run_resolver_pass  (scripts/research/link001_choch_measurement.py:72-110)
   72| def _run_resolver_pass(resolver, enriched, engine_htf_ids, source_indices,
   73|                         CANONICAL_FEATURES, thr, rsi_ob, rsi_os, ts_col):
   74|     """Drive one resolver instance sequentially over `enriched`; return
   75|     (states, resolution_sites). Mirrors build_resolver_timeline's per-bar
   76|     fv-construction exactly (same feature set, same rsi_state derivation,
   77|     same injection=none semantics) so this is a faithful second instance of
   78|     the SAME procedure that function runs for a single resolver -- not a
   79|     divergent reimplementation."""
   80|     states: list[str] = []
   81|     resolution_sites: list = []
   82|     for row_i, (_, row) in enumerate(enriched.iterrows()):
   83|         fv: dict[str, float] = {}
   84|         for name in CANONICAL_FEATURES:
   85|             if name in enriched.columns:
   86|                 val = row[name]
   87|                 fv[name] = 0.0 if pd.isna(val) else float(val)
   88|         for name in ("retest_flag", "displacement_flag"):
   89|             if name in enriched.columns:
   90|                 val = row[name]
   91|                 fv[name] = 0.0 if pd.isna(val) else float(val)
   92|             else:
   93|                 fv[name] = 0.0
   94|         rsi = fv.get("rsi_14", 50.0)
   95|         fv["rsi_state"] = 1.0 if rsi > rsi_ob else (-1.0 if rsi < rsi_os else 0.0)
   96| 
   97|         ts = row[ts_col] if ts_col is not None else None
   98|         if ts is not None and pd.isna(ts):
   99|             ts = None
  100| 
  101|         src = source_indices[row_i]
  102|         htf_id = engine_htf_ids[src] if 0 <= src < len(engine_htf_ids) else None
  103| 
  104|         resolved = resolver.resolve(
  105|             fv, timestamp=ts, htf_id=htf_id,
  106|             engine_reset=False, engine_state_to=None,  # injection=none
  107|         )
  108|         states.append(resolved)
  109|         resolution_sites.append(resolver._last_funnel_site)
  110|     return states, resolution_sites
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.seed_ohlc  src/features/crt_state_resolver.py:611  `def seed_ohlc(`  - Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
- features.crt_state_resolver:CRTStateResolver.finalize_seed_range  src/features/crt_state_resolver.py:652  `def finalize_seed_range(self) -> None:`  - After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], anti_simpson_ok, per_state_summary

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


============================== PACKET D-0486 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0486 (tier D) - root scripts.research.live_path_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _features_from_row -> _pref -> _direction [i] -> _planned_rr [i] -> _attribution [i] -> _bucket_stats -> _verdict -> _unknown_attribution [i]
- Called from: scripts.research.live_path_replay:_replay, scripts.research.live_path_replay:main
KNOWN (already recorded - do NOT re-report these):
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### scripts.research.live_path_replay:_features_from_row  (scripts/research/live_path_replay.py:131-174)
  131| def _features_from_row(row: dict) -> dict:
  132|     feats = {k: _f(row, k) for k in _FEATURE_KEYS}
  133|     if _FEATURE_SOURCE == "canonical":
  134|         # 2026-09-25: the Engine rail's LiveRailFeeder hands the planner the CANONICAL pipeline
  135|         # columns (atr = FM-041 close-relative; the planner derives FM-074 atr_abs = atr*close itself
  136|         # since F-072). Feeding the price-unit `live_atr` here would scale every offset by ~close.
  137|         feats["sweep_detected"] = bool(_f(row, "sweep_detected"))
  138|         feats["double_sweep"] = bool(_f(row, "double_sweep"))
  139|         feats["candles_since_sweep"] = int(_f(row, "candles_since_sweep", 99))
  140|         for k in _OPTIONAL_KEYS:
  141|             if k in row:
  142|                 feats[k] = _f(row, k)
  143|         vr = _f(row, "volume_ratio")
  144|         if vr > 0:
  145|             feats["volume_ma20"] = _f(row, "volume") / vr
  146|         return feats
  147|     # --feature-source runtime: the pre-F-072 behaviour below (CRT-engine runtime copies).
  148|     # ── Use the RUNTIME values the engine/gate actually consumed (cached_/live_), not the
  149|     #    post-hoc batch columns. Critically, the plain "atr" column is FeaturePipeline's NORMALISED
  150|     #    atr (~0.001); the gate/CRT use price-unit atr = live_atr (~1.0). Wrong scale → vol_score=0. ──
  151|     feats["atr"] = _pref(row, "live_atr", "atr")
  152|     feats["ema_fast"] = _pref(row, "live_ema_fast", "ema_fast")
  153|     feats["ema_slow"] = _pref(row, "live_ema_slow", "ema_slow")
  154|     feats["retest_depth"] = _pref(row, "cached_retest_depth", "retest_depth")
  155|     feats["body_ratio"] = _pref(row, "cached_body_ratio", "body_ratio")
  156|     feats["disp_strength"] = _pref(row, "cached_disp_strength", "disp_strength")
  157|     # sweep flags are stored as float 0.0/1.0 → planner casts via bool(); preserve truthiness.
  158|     feats["sweep_detected"] = bool(_f(row, "sweep_detected"))
  159|     feats["double_sweep"] = bool(_pref(row, "cached_double_sweep", "double_sweep"))
  160|     feats["candles_since_sweep"] = int(_f(row, "candles_since_sweep", 99))
  161|     for k in _OPTIONAL_KEYS:
  162|         if k in row:
  163|             feats[k] = _f(row, k)
  164|     # GateIntelligence._liquidity_score needs volume_ma20 for its volume sub-score.
  165|     # trades.csv stores volume_ratio (= volume / volume_ma20, FeaturePipeline:225) but not
  166|     # volume_ma20 itself — reconstruct it so vol_score is faithful (not collapsed to 0).
  167|     vr = _f(row, "volume_ratio")
  168|     if vr > 0:
  169|         feats["volume_ma20"] = _f(row, "volume") / vr
  170|     # NOTE: lowest_low_20/5 + highest_high_20/5 are NOT produced by FeaturePipeline (and are not
  171|     # canonical), so the sweep sub-component of _liquidity_score is 0 on BOTH the live path and
  172|     # here — faithful. This is the only residual gate caveat; it can only make live MORE permissive
  173|     # than this replay (i.e. our reject count is an upper bound).
  174|     return feats

### scripts.research.live_path_replay:_pref  (scripts/research/live_path_replay.py:117-125)
  117| def _pref(row: dict, runtime_key: str, batch_key: str) -> float:
  118|     """Prefer the RUNTIME value the engine actually consumed (cached_/live_ columns) over the
  119|     post-hoc FeaturePipeline batch column. The live gate sees the runtime vector, so this is the
  120|     faithful source. backtest_v2.py:264 documents live_atr as 'raw price-unit ATR used for SL/TP'."""
  121|     if runtime_key in row and str(row.get(runtime_key, "")).strip() != "":
  122|         v = _f(row, runtime_key)
  123|         if v != 0.0:
  124|             return v
  125|     return _f(row, batch_key)

### scripts.research.live_path_replay:_planned_rr  (scripts/research/live_path_replay.py:475-483)
  475| def _planned_rr(intent: str, crt_cfg: dict, planner_cfg: dict) -> float:
  476|     """Blended planned RR handed to Ultron — mirrors live_engine_hook.py:799 fix exactly:
  477|     partial scale-out → ptf*tp1_mult + (1-ptf)*tp2_mult ; else full TP2 target."""
  478|     i = str(intent or "UNKNOWN").lower()
  479|     tp1m = float(crt_cfg.get(f"tp1_atr_multiplier_{i}", crt_cfg.get("tp1_atr_multiplier", 1.0)))
  480|     tp2m = float(crt_cfg.get("tp2_atr_multiplier", 2.0))
  481|     ptf = float(planner_cfg.get("partial_tp_fraction", 0.5))
  482|     partial_on = bool(planner_cfg.get("partial_tp_breakeven_enabled", False))
  483|     return (ptf * tp1m + (1.0 - ptf) * tp2m) if partial_on else tp2m

### scripts.research.live_path_replay:_attribution  (scripts/research/live_path_replay.py:274-290)
  274| def _attribution(rr_by_reason: dict) -> dict:
  275|     """Build the per-bucket attribution + opportunity-cost ranking from raw reason→rr lists."""
  276|     buckets = {}
  277|     for key, lst in rr_by_reason.items():
  278|         s = _bucket_stats(lst)
  279|         # ACCEPTED is the reference population, not a filter — no Good/Harmful verdict.
  280|         v = "(accepted reference)" if key == "accepted" else _verdict(s)
  281|         buckets[_REASON_LABEL.get(key, key)] = {**s, "verdict": v, "raw_reason": key}
  282|     # opportunity-cost ranking over REJECT buckets only (exclude ACCEPTED), by total forgone R desc
  283|     ranking = sorted(
  284|         ((lbl, b) for lbl, b in buckets.items() if b["raw_reason"] != "accepted"),
  285|         key=lambda kv: kv[1]["sum_r"], reverse=True,
  286|     )
  287|     opp = [{"bucket": lbl, "count": b["count"], "mean_r": b["mean_r"], "sum_r": b["sum_r"],
  288|             "alpha_forgone": b["sum_positive"], "losses_avoided": b["sum_negative"],
  289|             "verdict": b["verdict"]} for lbl, b in ranking]
  290|     return {"buckets": buckets, "opportunity_cost_ranking": opp}

### scripts.research.live_path_replay:_bucket_stats  (scripts/research/live_path_replay.py:230-251)
  230| def _bucket_stats(rr: list[float]) -> dict:
  231|     """Per-population R stats: expectancy + lottery-ticket detectors + profit density."""
  232|     n = len(rr)
  233|     if n == 0:
  234|         return {"count": 0, "mean_r": 0.0, "pct_positive": 0.0, "median_r": 0.0,
  235|                 "max_r": 0.0, "min_r": 0.0, "sum_r": 0.0, "sum_positive": 0.0,
  236|                 "sum_negative": 0.0, "avg_positive": 0.0, "avg_negative": 0.0}
  237|     pos = [x for x in rr if x > 0]
  238|     neg = [x for x in rr if x < 0]
  239|     return {
  240|         "count": n,
  241|         "mean_r": round(sum(rr) / n, 4),
  242|         "pct_positive": round(len(pos) / n, 4),
  243|         "median_r": round(statistics.median(rr), 4),
  244|         "max_r": round(max(rr), 4),
  245|         "min_r": round(min(rr), 4),
  246|         "sum_r": round(sum(rr), 4),
  247|         "sum_positive": round(sum(pos), 4),                             # alpha forgone (if rejected)
  248|         "sum_negative": round(sum(neg), 4),                             # losses avoided (if rejected)
  249|         "avg_positive": round(sum(pos) / len(pos), 4) if pos else 0.0,   # profit density (winners)
  250|         "avg_negative": round(sum(neg) / len(neg), 4) if neg else 0.0,   # profit density (losers)
  251|     }

### scripts.research.live_path_replay:_verdict  (scripts/research/live_path_replay.py:254-262)
  254| def _verdict(s: dict) -> str:
  255|     """Hardened thresholds: Mean AND Median must agree (an outlier-inflated mean ≠ forgone alpha)."""
  256|     if s["count"] == 0:
  257|         return "n/a"
  258|     if s["mean_r"] < 0 and s["median_r"] < 0:
  259|         return "Good (removes garbage)"
  260|     if s["mean_r"] > 0 and s["median_r"] > 0 and s["pct_positive"] > 0.5:
  261|         return "HARMFUL (forgoes alpha)"
  262|     return "Mixed"

### scripts.research.live_path_replay:_unknown_attribution  (scripts/research/live_path_replay.py:356-363)
  356| def _unknown_attribution(unknown_rows: list) -> dict:
  357|     diags = [_unknown_diag(u) for u in unknown_rows]
  358|     agg: dict[str, dict] = {}
  359|     for r in diags:
  360|         a = agg.setdefault(r["cause"], {"count": 0, "sum_r": 0.0})
  361|         a["count"] += 1
  362|         a["sum_r"] = round(a["sum_r"] + r["rr"], 4)
  363|     return {"per_trade": diags, "by_cause": agg}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.live_path_replay:_f  scripts/research/live_path_replay.py:106  `def _f(row: dict, key: str, default: float = 0.0) -> float:`
- scripts.research.live_path_replay:_unknown_diag  scripts/research/live_path_replay.py:316  `def _unknown_diag(u: dict) -> dict:`  - Classify WHY one trade is UNKNOWN: nearest rule + failing margins + cause bucket.
TRIVIAL (omitted, <= 4 lines): _direction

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


============================== PACKET D-0487 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0487 (tier D) - root scripts.research.live_path_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _unknown_diag -> _mirror_intent -> _disp_sweep [i] -> _make_derive_intent -> _disp_sweep_full [i] -> _make_crt_intent -> _backtest_book
- Called from: scripts.research.live_path_replay:_unknown_attribution, scripts.research.live_path_replay:main
KNOWN (already recorded - do NOT re-report these):
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### scripts.research.live_path_replay:_unknown_diag  (scripts/research/live_path_replay.py:316-353)
  316| def _unknown_diag(u: dict) -> dict:
  317|     """Classify WHY one trade is UNKNOWN: nearest rule + failing margins + cause bucket."""
  318|     f = u["feats"]
  319|     d = int(u["direction"])
  320|     body = float(f.get("body_ratio", 0.0)); disp = float(f.get("disp_strength", 0.0))
  321|     depth = float(f.get("retest_depth", 0.0)); csr = int(f.get("candles_since_sweep", 99))
  322|     mom = float(f.get("momentum_score", 0.0)); atr = float(f.get("atr", 0.0))
  323|     ef = float(f.get("ema_fast", 0.0)); es = float(f.get("ema_slow", 0.0))
  324|     ema_dir = "fast>slow" if ef > es else ("fast<slow" if ef < es else "flat")
  325| 
  326|     mirrored = _mirror_intent(f, d)
  327|     # BREAKOUT near-miss: BOTH features within relaxed bands (body≥0.5 vs 0.6; disp≥1.2 vs 1.5) but
  328|     # NOT both strictly passing — i.e. one condition passes and the other marginally fails (or both
  329|     # marginally fail). A feature far below its relaxed floor → NOT a near-miss (taxonomy).
  330|     bo_near = (body >= 0.5 and disp >= 1.2) and not (body > 0.6 and disp > 1.5)
  331|     # PULLBACK near-miss: within 0.1 of the depth band, recent-ish, momentum not strongly negative.
  332|     pb_pass = (0.3 <= depth <= 0.7 and csr <= 5 and mom > 0)
  333|     pb_near = (not pb_pass) and (0.2 <= depth <= 0.8) and csr <= 8 and mom > -0.1
  334| 
  335|     if mirrored != "UNKNOWN":
  336|         cause, nearest = "CLASSIFIER_BUG", mirrored
  337|     elif body == 0.0 or disp == 0.0 or atr == 0.0 or depth == 0.0:
  338|         cause, nearest = "MISSING_FEATURE", "-"
  339|     elif bo_near or pb_near:
  340|         cause, nearest = "THRESHOLDING", ("BREAKOUT" if bo_near else "PULLBACK")
  341|     else:
  342|         cause = "TAXONOMY_GAP"
  343|         d_bo = max(0.0, 0.6 - body) / 0.6 + max(0.0, 1.5 - disp) / 1.5
  344|         d_pb = ((0.0 if 0.3 <= depth <= 0.7 else min(abs(depth - 0.3), abs(depth - 0.7)) / 0.3)
  345|                 + max(0, csr - 5) / 5.0 + (0.0 if mom > 0 else min(1.0, abs(mom))))
  346|         d_rev = 0.0 if ((ef > es and d == -1) or (ef < es and d == 1)) else 1.0
  347|         nearest = min([("BREAKOUT", d_bo), ("PULLBACK", d_pb), ("REVERSAL", d_rev)],
  348|                       key=lambda x: x[1])[0]
  349|     return {
  350|         "ts": u["ts"][:16], "rr": round(float(u["rr"]), 3), "nearest": nearest, "cause": cause,
  351|         "body": round(body, 2), "disp": round(disp, 2), "depth": round(depth, 2),
  352|         "csr": csr, "mom": round(mom, 2), "ema": ema_dir, "dir": d,
  353|     }

### scripts.research.live_path_replay:_mirror_intent  (scripts/research/live_path_replay.py:294-313)
  294| def _mirror_intent(feats: dict, direction: int) -> str:
  295|     """Faithful mirror of ExecutionPlannerV1_2._derive_intent (execution_planner.py:353-371)."""
  296|     sweep = bool(feats.get("sweep_detected", False))
  297|     dsweep = bool(feats.get("double_sweep", False))
  298|     depth = float(feats.get("retest_depth", 0.0))
  299|     csr = int(feats.get("candles_since_sweep", 99))
  300|     mom = float(feats.get("momentum_score", 0.0))
  301|     body = float(feats.get("body_ratio", 0.0))
  302|     disp = float(feats.get("disp_strength", 0.0))
  303|     ef = float(feats.get("ema_fast", 0.0))
  304|     es = float(feats.get("ema_slow", 0.0))
  305|     if sweep or dsweep:
  306|         return "LIQ_SWEEP"
  307|     if 0.3 <= depth <= 0.7 and csr <= 5 and mom > 0:
  308|         return "PULLBACK"
  309|     if body > 0.6 and disp > 1.5:
  310|         return "BREAKOUT"
  311|     if (ef > es and direction == -1) or (ef < es and direction == 1):
  312|         return "REVERSAL"
  313|     return "UNKNOWN"

### scripts.research.live_path_replay:_disp_sweep  (scripts/research/live_path_replay.py:390-417)
  390| def _disp_sweep(rows, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance,
  391|                 thresholds=(1.5, 1.4, 1.3, 1.2, 1.1)) -> dict:
  392|     """Per disp threshold X, monkeypatch the gate's intent classifier and re-run the full live replay.
  393|     Measures gate-admission economics (CRT SL/TP/R held fixed). Restores the original method."""
  394|     ts_rr = {str(r.get("opened_at", "")): _f(r, "pnl_rr_net") for r in rows}
  395|     orig = ExecutionPlannerV1_2._derive_intent
  396|     rows_out, admitted_by_x = [], {}
  397|     try:
  398|         for x in thresholds:
  399|             ExecutionPlannerV1_2._derive_intent = _make_derive_intent(x)
  400|             live_x = _replay(rows, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance, control=False)
  401|             admitted_by_x[x] = set(live_x.get("survivor_ts", []))
  402|             rows_out.append({
  403|                 "disp_thresh": x,
  404|                 "trades": live_x["trades"], "pf": live_x["pf"], "avg_r": live_x["avg_r"],
  405|                 "return_pct": live_x["total_return_pct"], "max_dd_pct": live_x["max_dd_pct"],
  406|                 "unknown_rejects": live_x["rejects"].get("planner_reject_unknown_intent", 0),
  407|             })
  408|     finally:
  409|         ExecutionPlannerV1_2._derive_intent = orig   # always restore
  410| 
  411|     base = admitted_by_x.get(thresholds[0], set())
  412|     for r in rows_out:
  413|         new = admitted_by_x[r["disp_thresh"]] - base
  414|         r["new_admitted"] = len(new)
  415|         r["sum_r_new"] = round(sum(ts_rr.get(t, 0.0) for t in new), 4)
  416|         r["r_per_added"] = round(r["sum_r_new"] / r["new_admitted"], 4) if r["new_admitted"] else 0.0
  417|     return {"thresholds": list(thresholds), "rows": rows_out}

### scripts.research.live_path_replay:_make_derive_intent  (scripts/research/live_path_replay.py:367-387)
  367| def _make_derive_intent(disp_thresh: float):
  368|     """Faithful copy of ExecutionPlannerV1_2._derive_intent (execution_planner.py:339-371) with the
  369|     BREAKOUT `disp_strength > X` bound parameterized. Everything else identical."""
  370|     def _di(self, features, engine_result):
  371|         direction = int(engine_result.get("direction", engine_result.get("selected_direction", 0)))
  372|         if bool(features.get("sweep_detected", False)) or bool(features.get("double_sweep", False)):
  373|             return "LIQ_SWEEP", "sweep detected"
  374|         depth = float(features.get("retest_depth", 0.0))
  375|         csr = int(features.get("candles_since_sweep", 99))
  376|         mom = float(features.get("momentum_score", 0.0))
  377|         if 0.3 <= depth <= 0.7 and csr <= 5 and mom > 0:
  378|             return "PULLBACK", "retest depth within 0.3-0.7, recent, positive momentum"
  379|         body = float(features.get("body_ratio", 0.0))
  380|         disp = float(features.get("disp_strength", 0.0))
  381|         if body > 0.6 and disp > disp_thresh:
  382|             return "BREAKOUT", "strong body and displacement"
  383|         ef = float(features.get("ema_fast", 0.0)); es = float(features.get("ema_slow", 0.0))
  384|         if (ef > es and direction == -1) or (ef < es and direction == 1):
  385|             return "REVERSAL", "counter-trend signal (EMA vs direction)"
  386|         return "UNKNOWN", "no clear pattern"
  387|     return _di

### scripts.research.live_path_replay:_disp_sweep_full  (scripts/research/live_path_replay.py:441-469)
  441| def _disp_sweep_full(instrument, csv, out, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance,
  442|                      thresholds=(1.5, 1.4, 1.3, 1.2, 1.1)) -> dict:
  443|     """Per X: monkeypatch BOTH intent classifiers to breakout disp>X, re-run a FRESH backtest (rebuilds
  444|     TP1 mults/exits), then live-gate it. Captures the TP1-mult→exit blast radius the replay reused away.
  445|     Restores both methods via try/finally."""
  446|     from config_layer.crt_engine_v2 import ExecutionEngine
  447|     orig_crt = ExecutionEngine._derive_trade_intent
  448|     orig_plan = ExecutionPlannerV1_2._derive_intent
  449|     rows_out = []
  450|     try:
  451|         for x in thresholds:
  452|             ExecutionEngine._derive_trade_intent = staticmethod(_make_crt_intent(x, orig_crt))
  453|             ExecutionPlannerV1_2._derive_intent = _make_derive_intent(x)
  454|             tcsv, _m = _run_backtest(instrument, csv, out / "_sweep_full" / f"x{x:.2f}")
  455|             book = _backtest_book(tcsv, initial_balance)
  456|             brows, ib = book.pop("_rows"), book.pop("_ib")
  457|             live_x = _replay(brows, planner_cfg, ultron_cfg, crt_cfg, regime, ib, control=False)
  458|             rows_out.append({
  459|                 "disp_thresh": x,
  460|                 "backtest": {k: book[k] for k in ("trades", "pf", "avg_r", "total_return_pct",
  461|                                                   "max_dd_pct", "exit_dist")},
  462|                 "live": {"trades": live_x["trades"], "pf": live_x["pf"],
  463|                          "return_pct": live_x["total_return_pct"], "max_dd_pct": live_x["max_dd_pct"],
  464|                          "avg_r": live_x["avg_r"]},
  465|             })
  466|     finally:
  467|         ExecutionEngine._derive_trade_intent = orig_crt
  468|         ExecutionPlannerV1_2._derive_intent = orig_plan
  469|     return {"thresholds": list(thresholds), "rows": rows_out}

### scripts.research.live_path_replay:_make_crt_intent  (scripts/research/live_path_replay.py:421-427)
  421| def _make_crt_intent(disp_thresh: float, real):
  422|     """The REAL ExecutionEngine._derive_trade_intent with the breakout threshold overridden to X
  423|     (EPIC-84 A3b: was a hand-copied rule that had drifted from the engine -- it read the legacy
  424|     retest_depth/disp_strength aliases and ignored direction)."""
  425|     def _di(inputs, _disp_threshold, direction):
  426|         return real(inputs, disp_thresh, direction)   # `real` = the unpatched engine function
  427|     return _di

### scripts.research.live_path_replay:_backtest_book  (scripts/research/live_path_replay.py:430-438)
  430| def _backtest_book(trades_csv: Path, initial_balance: float) -> dict:
  431|     """Full backtest-book metrics from a fresh trades.csv (the 35-trade spine, not the live subset)."""
  432|     import collections
  433|     rows = _load_trades(trades_csv)
  434|     rr = [_f(r, "pnl_rr_net") for r in rows]
  435|     eq = [_f(r, "capital_after") for r in rows]
  436|     ib = _f(rows[0], "capital_before", initial_balance) if rows else initial_balance
  437|     exits = dict(collections.Counter(str(r.get("exit_reason", "?")) for r in rows))
  438|     return {**_r_metrics(rr), **_dollar_metrics(eq, ib), "exit_dist": exits, "_rows": rows, "_ib": ib}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.live_path_replay:_f  scripts/research/live_path_replay.py:106  `def _f(row: dict, key: str, default: float = 0.0) -> float:`
- scripts.research.live_path_replay:_replay  scripts/research/live_path_replay.py:486  `def _replay(rows, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance, *, control=False,`  - Run every backtest trade through the real plan()+evaluate() path, threading portfolio state.
- scripts.research.live_path_replay:_run_backtest  scripts/research/live_path_replay.py:84  `def _run_backtest(instrument: str, csv: str, out_dir: Path):`
- scripts.research.live_path_replay:_load_trades  scripts/research/live_path_replay.py:100  `def _load_trades(path: Path) -> list[dict]:`
- scripts.research.live_path_replay:_r_metrics  scripts/research/live_path_replay.py:180  `def _r_metrics(rr: list[float]) -> dict:`
- scripts.research.live_path_replay:_dollar_metrics  scripts/research/live_path_replay.py:203  `def _dollar_metrics(equity: list[float], initial: float) -> dict:`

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


============================== PACKET D-0489 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0489 (tier D) - root scripts.research.m5_mtf_information:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> _analyze -> _program_block -> _targets -> _chrono_split -> _pooled
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.m5_mtf_information:main  (scripts/research/m5_mtf_information.py:211-299)
  211| def main(argv=None) -> int:
  212|     ap = argparse.ArgumentParser(prog="m5_mtf_information",
  213|                                  description="Stage-1 information gate (Program 9)")
  214|     ap.add_argument("--permutations", type=int, default=2000)
  215|     ap.add_argument("--out", default="results/research/m5_mtf")
  216|     args = ap.parse_args(argv)
  217| 
  218|     builder = MultiTFConjunctionBuilder(
  219|         CandleStateEncoder(atr_period=ATR_PERIOD),
  220|         rules=M5_RULES, base_label=M5_BASE_LABEL)
  221| 
  222|     loaded: dict = {}
  223|     universe_exclusions: dict = {}
  224|     for sym in CRYPTO + FX:
  225|         try:
  226|             loaded[sym] = _load(sym)
  227|         except Exception as exc:  # noqa: BLE001 — record and continue; never silent-drop
  228|             universe_exclusions[sym] = {
  229|                 "error_type": type(exc).__name__,
  230|                 "message": str(exc)[:800],
  231|             }
  232|             safe_print(f"  EXCLUDED {sym}: {type(exc).__name__}")
  233| 
  234|     crypto_loaded = [s for s in CRYPTO if s in loaded]
  235|     fx_loaded = [s for s in FX if s in loaded]
  236|     if not crypto_loaded:
  237|         raise SystemExit("no crypto M5 corpora admitted — cannot run Stage-1 primary group")
  238|     if not fx_loaded:
  239|         raise SystemExit("no FX M5 corpora admitted — cannot run Stage-1 robustness group")
  240|     per_instrument: dict[str, dict] = {}
  241|     for sym in crypto_loaded + fx_loaded:
  242|         safe_print(f"  analyzing {sym} ...")
  243|         per_instrument[sym] = _analyze(sym, loaded[sym], builder, args.permutations)
  244| 
  245|     safe_print("  pooling crypto ...")
  246|     crypto_pool = _pooled(crypto_loaded, loaded, builder, args.permutations, "crypto")
  247|     safe_print("  pooling fx ...")
  248|     fx_pool = _pooled(fx_loaded, loaded, builder, args.permutations, "fx")
  249| 
  250|     # Cross-market verdict per program (pooled-group Stage-1 A-AND-B pass).
  251|     cross: dict[str, str] = {}
  252|     for prog in PROGRAMS:
  253|         cross[prog] = cross_market(crypto_pool[prog]["stage1_pass"], fx_pool[prog]["stage1_pass"])
  254| 
  255|     body = {
  256|         "preregistration": "docs/research/preregistration-program-9.md",
  257|         "frozen_thresholds": {
  258|             "permutation_alpha": 0.05, "mi_retention_min": 0.5,
  259|             "half_life_min_bars": M5_HALF_LIFE_MIN_BARS, "theta": THETA,
  260|             "k_decision": M5_K_DECISION,
  261|             "incremental_gate": "within-K15-cell permutation p <= 0.05 (Gate B, D6)",
  262|             "stability_split": "per-instrument chronological 50/50 of valid decision bars (D5)",
  263|         },
  264|         "permutations": args.permutations,
  265|         "horizons": M5_HORIZONS,
  266|         "base_label": M5_BASE_LABEL,
  267|         "rules": list(M5_RULES),
  268|         "crypto_symbols": CRYPTO,
  269|         "fx_symbols": FX,
  270|         "crypto_symbols_loaded": crypto_loaded,
  271|         "fx_symbols_loaded": fx_loaded,
  272|         "universe_exclusions": universe_exclusions,
  273|         "universe_complete": not universe_exclusions,
  274|         "per_instrument": per_instrument,
  275|         "pooled": {"crypto": crypto_pool, "fx": fx_pool},
  276|         "cross_market": cross,
  277|     }
  278| 
  279|     out_dir = Path(args.out)
  280|     out_dir.mkdir(parents=True, exist_ok=True)
  281|     (out_dir / "m5_mtf_information.json").write_text(
  282|         json.dumps(body, sort_keys=True, indent=2), encoding="utf-8")
  283|     (out_dir / "m5_mtf_information_manifest.json").write_text(
  284|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  285|                     "git_commit": _git_commit()}, sort_keys=True, indent=2), encoding="utf-8")
  286| 
  287|     # Console summary.
  288|     safe_print("\nSTAGE-1 (Program 9) — pooled cross-market verdicts (frozen thresholds)\n")
  289|     safe_print(f"| {'Program':22s} | {'crypto p':>9s} | {'crypto inc-p':>12s} | {'crypto verdict':>14s} | "
  290|                f"{'fx p':>8s} | {'fx inc-p':>9s} | {'fx verdict':>14s} | {'cross':14s} |")
  291|     for prog in PROGRAMS:
  292|         c, f = crypto_pool[prog], fx_pool[prog]
  293|         safe_print(f"| {prog:22s} | {c['decision_p_value']:9.4f} | {c['incremental_p_value']:12.4f} | "
  294|                    f"{c['verdict']:>14s} | {f['decision_p_value']:8.4f} | "
  295|                    f"{f['incremental_p_value']:9.4f} | {f['verdict']:>14s} | {cross[prog]:14s} |")
  296|     safe_print(f"\nStage-1 survivors (-> Stage 2 per D7): "
  297|                f"{[p for p in PROGRAMS if cross[p] != 'REJECTED'] or 'none'}")
  298|     safe_print(f"-> {out_dir / 'm5_mtf_information.json'}")
  299|     return 0

### scripts.research.m5_mtf_information:_load  (scripts/research/m5_mtf_information.py:65-71)
   65| def _load(symbol: str) -> list:
   66|     from runtime.backtest_v2 import CandleLoader
   67|     path = _ROOT / "data" / GROUP_DIR[symbol] / f"{symbol}_M5.csv"
   68|     candles = list(CandleLoader(str(path), symbol).stream())
   69|     for i, c in enumerate(candles):
   70|         c.index = i
   71|     return candles

### scripts.research.m5_mtf_information:_analyze  (scripts/research/m5_mtf_information.py:127-139)
  127| def _analyze(symbol: str, candles, builder, n_perm: int) -> dict:
  128|     keys = builder.key_series(candles)
  129|     coarse = [coarse_key(k) for k in keys]
  130|     atrs = atr_per_bar(candles, ATR_PERIOD)
  131|     # M5 vol axis parsed from the conjunction key ("M5=DIR/VOL|...").
  132|     base_vol = [k.split("|")[0].split("=")[1].split("/")[1] for k in keys]
  133| 
  134|     per_program: dict[str, dict] = {}
  135|     for prog in PROGRAMS:
  136|         per_program[prog] = _program_block(
  137|             keys, coarse, candles, atrs, base_vol, prog, n_perm,
  138|             name=f"m5mtf:{prog}:{symbol}:k{M5_K_DECISION}")
  139|     return {"n_bars": len(candles), "programs": per_program}

### scripts.research.m5_mtf_information:_program_block  (scripts/research/m5_mtf_information.py:94-124)
   94| def _program_block(keys, coarse, candles, atrs, base_vol, prog, n_perm, name) -> dict:
   95|     """Per-scope Stage-1 evaluation for one program (shared by per-instrument + pooled)."""
   96|     ig_curve: dict[int, float] = {}
   97|     for k in M5_HORIZONS:
   98|         tgt, val = _targets(candles, atrs, base_vol, k)[prog]
   99|         ig_curve[k] = information_gain(keys, tgt, val)
  100| 
  101|     tdec, vdec = _targets(candles, atrs, base_vol, M5_K_DECISION)[prog]
  102|     p_raw = permutation_p(keys, tdec, vdec, n_permutations=n_perm, name=f"{name}:raw")
  103|     p_inc = within_coarse_permutation_p(keys, coarse, tdec, vdec,
  104|                                         n_permutations=n_perm, name=f"{name}:inc")
  105|     train_valid, test_valid = _chrono_split(vdec)          # D5 chronological 50/50
  106|     stab = mi_stability(keys, tdec, train_valid, keys, tdec, test_valid)
  107|     half = info_half_life(ig_curve, min_bars=M5_HALF_LIFE_MIN_BARS)
  108|     n_dec = int(vdec.sum())
  109|     gate_a = bool(p_raw <= 0.05 and half["passed"] and stab["passed"] and n_dec >= 30)
  110|     verdict = stage1_verdict(gate_a, p_inc)
  111|     return {
  112|         "n_decision": n_dec,
  113|         "ig_curve": {str(k): round(v, 6) for k, v in ig_curve.items()},
  114|         "decision_p_value": round(p_raw, 6),
  115|         "decision_significant": bool(p_raw <= 0.05),
  116|         "incremental_p_value": round(p_inc, 6),
  117|         "incremental_significant": bool(p_inc <= 0.05),
  118|         "half_life": half,
  119|         "stability": stab,
  120|         "gate_a_pass": gate_a,
  121|         # Stage-1 verdict per pre-reg D6: PASS / M15_REDUNDANT / FAIL.
  122|         "verdict": verdict,
  123|         "stage1_pass": bool(verdict == VERDICT_PASS),
  124|     }

### scripts.research.m5_mtf_information:_targets  (scripts/research/m5_mtf_information.py:74-80)
   74| def _targets(candles, atrs, base_vol, k):
   75|     """{program: (target, valid)} at horizon k. Targets = the unchanged Program-4 kernels."""
   76|     return {
   77|         "9a_vol_expansion": vol_expansion_target(atrs, k=k, theta=THETA),
   78|         "9b_range_expansion": range_expansion_target(candles, k=k, theta=THETA),
   79|         "9c_regime_transition": regime_transition_target(base_vol, k=k),
   80|     }

### scripts.research.m5_mtf_information:_chrono_split  (scripts/research/m5_mtf_information.py:83-91)
   83| def _chrono_split(valid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
   84|     """D5: per-instrument chronological 50/50 split of the VALID decision bars."""
   85|     idx = np.flatnonzero(valid)
   86|     half = idx.size // 2
   87|     train = np.zeros(valid.size, dtype=bool)
   88|     test = np.zeros(valid.size, dtype=bool)
   89|     train[idx[:half]] = True
   90|     test[idx[half:]] = True
   91|     return train, test

### scripts.research.m5_mtf_information:_pooled  (scripts/research/m5_mtf_information.py:142-205)
  142| def _pooled(symbols: list[str], loaded: dict, builder, n_perm: int, label: str) -> dict:
  143|     """Pool conjunction cells + targets across a group. The D5 stability split stays
  144|     PER-INSTRUMENT chronological (each instrument contributes its own halves)."""
  145|     all_keys: list[str] = []
  146|     all_coarse: list[str] = []
  147|     dec: dict[str, list] = {p: [] for p in PROGRAMS}
  148|     dec_valid: dict[str, list] = {p: [] for p in PROGRAMS}
  149|     train_m: dict[str, list] = {p: [] for p in PROGRAMS}
  150|     test_m: dict[str, list] = {p: [] for p in PROGRAMS}
  151|     curve_acc: dict[str, dict[int, list]] = {p: {k: [] for k in M5_HORIZONS} for p in PROGRAMS}
  152|     curve_val: dict[str, dict[int, list]] = {p: {k: [] for k in M5_HORIZONS} for p in PROGRAMS}
  153| 
  154|     for sym in symbols:
  155|         candles = loaded[sym]
  156|         keys = builder.key_series(candles)
  157|         coarse = [coarse_key(k) for k in keys]
  158|         atrs = atr_per_bar(candles, ATR_PERIOD)
  159|         base_vol = [k.split("|")[0].split("=")[1].split("/")[1] for k in keys]
  160|         all_keys.extend(keys)
  161|         all_coarse.extend(coarse)
  162|         for prog in PROGRAMS:
  163|             td, vd = _targets(candles, atrs, base_vol, M5_K_DECISION)[prog]
  164|             tr, te = _chrono_split(vd)
  165|             dec[prog].extend(td.tolist())
  166|             dec_valid[prog].extend(vd.tolist())
  167|             train_m[prog].extend(tr.tolist())
  168|             test_m[prog].extend(te.tolist())
  169|             for k in M5_HORIZONS:
  170|                 tk, vk = _targets(candles, atrs, base_vol, k)[prog]
  171|                 curve_acc[prog][k].extend(tk.tolist())
  172|                 curve_val[prog][k].extend(vk.tolist())
  173| 
  174|     out: dict[str, dict] = {}
  175|     for prog in PROGRAMS:
  176|         td = np.asarray(dec[prog], dtype=np.int64)
  177|         vd = np.asarray(dec_valid[prog], dtype=bool)
  178|         ig_curve = {k: information_gain(all_keys, np.asarray(curve_acc[prog][k], dtype=np.int64),
  179|                                         np.asarray(curve_val[prog][k], dtype=bool))
  180|                     for k in M5_HORIZONS}
  181|         p_raw = permutation_p(all_keys, td, vd, n_permutations=n_perm,
  182|                               name=f"m5mtf:pooled:{label}:{prog}:raw")
  183|         p_inc = within_coarse_permutation_p(all_keys, all_coarse, td, vd,
  184|                                             n_permutations=n_perm,
  185|                                             name=f"m5mtf:pooled:{label}:{prog}:inc")
  186|         stab = mi_stability(all_keys, td, np.asarray(train_m[prog], dtype=bool),
  187|                             all_keys, td, np.asarray(test_m[prog], dtype=bool))
  188|         half = info_half_life(ig_curve, min_bars=M5_HALF_LIFE_MIN_BARS)
  189|         n_dec = int(vd.sum())
  190|         gate_a = bool(p_raw <= 0.05 and half["passed"] and stab["passed"] and n_dec >= 30)
  191|         verdict = stage1_verdict(gate_a, p_inc)
  192|         out[prog] = {
  193|             "n_decision": n_dec,
  194|             "ig_curve": {str(k): round(v, 6) for k, v in ig_curve.items()},
  195|             "decision_p_value": round(p_raw, 6),
  196|             "decision_significant": bool(p_raw <= 0.05),
  197|             "incremental_p_value": round(p_inc, 6),
  198|             "incremental_significant": bool(p_inc <= 0.05),
  199|             "half_life": half,
  200|             "stability": stab,
  201|             "gate_a_pass": gate_a,
  202|             "verdict": verdict,
  203|             "stage1_pass": bool(verdict == VERDICT_PASS),
  204|         }
  205|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.__init__  src/research/candle_state/mtf_conjunction.py:47  `def __init__(`
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.candle_state.info_robustness:cross_market  src/research/candle_state/info_robustness.py:89  `def cross_market(crypto_pass: bool, fx_pass: bool) -> str:`  - Pre-registered cross-market policy → UNIVERSAL | DOMAIN_SPECIFIC | REJECTED.
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.candle_state.m5_incremental:coarse_key  src/research/candle_state/m5_incremental.py:52  `def coarse_key(key: str) -> str:`  - Project a fine key "M5=…|M15=…|H1=…|H4=…" onto its coarse remainder
- research.candle_state.transition_target:atr_per_bar  src/research/candle_state/transition_target.py:25  `def atr_per_bar(candles: Sequence, period: int = 14) -> np.ndarray:`  - Trailing ATR at each bar (atr over the trailing `period`+1 window). atrs[t]=0 in warmup.
- research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.key_series  src/research/candle_state/mtf_conjunction.py:95  `def key_series(self, m15_candles: Sequence) -> list[str]:`  - Per-bar conjunction `key` for an entire M15 series in O(n log n).
- research.candle_state.info_robustness:information_gain  src/research/candle_state/info_robustness.py:30  `def information_gain(cells: Sequence[str], target: np.ndarray, valid: np.ndarray) -> float:`  - IG (bits) of `target` given the partition `cells`, over valid bars only. 0.0 if empty.
- research.candle_state.info_robustness:permutation_p  src/research/candle_state/info_robustness.py:40  `def permutation_p(cells: Sequence[str], target: np.ndarray, valid: np.ndarray,`  - Add-one permutation p-value of the partition's IG (reuses the audited test).
- research.candle_state.m5_incremental:within_coarse_permutation_p  src/research/candle_state/m5_incremental.py:58  `def within_coarse_permutation_p(`  - Add-one p-value of IG(target | fine) under the WITHIN-coarse-cell shuffle null.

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


============================== PACKET D-0492 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0492 (tier D) - root scripts.research.mc_cpr_l0_residual_harness:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _load_ohlcv -> _tag_events -> _compute_pressure -> _fill_targets -> _rolling_cpr_raw -> _rolling_z
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.mc_cpr_l0_residual_harness:main  (scripts/research/mc_cpr_l0_residual_harness.py:679-701)
  679| def main() -> int:
  680|     ap = argparse.ArgumentParser(description="MC-CPR-L0 observe-only residual harness")
  681|     ap.add_argument(
  682|         "--csv",
  683|         type=Path,
  684|         default=ROOT / "data" / "mt5" / "XAUUSD_M15.csv",
  685|         help="XAUUSD M15 OHLCV CSV",
  686|     )
  687|     ap.add_argument(
  688|         "--out-dir",
  689|         type=Path,
  690|         default=ROOT / "results" / "research" / "mc_cpr_l0",
  691|         help="Output directory for fingerprints/metrics",
  692|     )
  693|     args = ap.parse_args()
  694|     if not args.csv.is_file():
  695|         print(f"CSV not found: {args.csv}", file=sys.stderr)
  696|         return 2
  697|     print(f"Contract {CONTRACT_ID}")
  698|     print(f"CSV {args.csv}")
  699|     result = run(args.csv.resolve(), args.out_dir.resolve())
  700|     print(json.dumps({"l1_pass": result["l1_pass"], "paths": result["paths"]}, indent=2))
  701|     return 0

### scripts.research.mc_cpr_l0_residual_harness:run  (scripts/research/mc_cpr_l0_residual_harness.py:349-676)
  349| def run(csv_path: Path, out_dir: Path) -> dict[str, Any]:
  350|     out_dir.mkdir(parents=True, exist_ok=True)
  351|     rng = np.random.default_rng(SEED)
  352| 
  353|     df = _load_ohlcv(csv_path)
  354|     df["E_event"] = _tag_events(df["timestamp_utc"])
  355|     df = _compute_pressure(df)
  356|     df = _fill_targets(df)
  357| 
  358|     # gap drop: dt > 20 min between consecutive bars
  359|     ts = df["timestamp_utc"]
  360|     dt = ts.diff().dt.total_seconds().fillna(0)
  361|     gap_drop = int((dt > 20 * 60).sum())
  362| 
  363|     # CPR raw + z
  364|     buy = df["buy_pressure"].to_numpy(dtype=np.float64)
  365|     sell = df["sell_pressure"].to_numpy(dtype=np.float64)
  366|     event = df["E_event"].to_numpy(dtype=bool)
  367|     for n in N_LIST:
  368|         raw = _rolling_cpr_raw(buy, sell, n)
  369|         df[f"cpr_raw_n{n}"] = raw
  370|         df[f"cpr_z_n{n}"] = _rolling_z(raw, M_Z, event)
  371| 
  372|     print("Building 39-dim feature frame…")
  373|     _, F = _build_39dim(df)
  374|     n_feat_ok = int(np.sum(np.all(np.isfinite(F), axis=1)))
  375| 
  376|     # eligible: features + primary z + not event for residual predictive tests
  377|     # Primary residual on N=16
  378|     train_mask, test_mask = _chrono_split(len(df), OOS_FRAC, EMBARGO_BARS)
  379| 
  380|     tests: list[dict[str, Any]] = []
  381|     residual_meta: dict[str, Any] = {}
  382| 
  383|     for n in N_LIST:
  384|         zcol = f"cpr_z_n{n}"
  385|         yz = df[zcol].to_numpy(dtype=np.float64)
  386|         # residualization train excludes events (contract: event bars out of predictive tests)
  387|         fit_mask = train_mask & (~event) & np.isfinite(yz) & np.all(np.isfinite(F), axis=1)
  388|         eta, meta = _ols_residualize(yz, F, fit_mask)
  389|         df[f"eta_n{n}"] = eta
  390|         residual_meta[f"n{n}"] = meta
  391| 
  392|         # OOS residual R2 of eta vs predicting yz from F: measure residual variance ratio
  393|         te = test_mask & (~event) & np.isfinite(eta) & np.isfinite(yz)
  394|         # collinearity diagnostic: how much of CPR_Z is explained by 39-dim on OOS
  395|         if te.sum() > 30:
  396|             v_y = float(np.var(yz[te])) + EPS
  397|             v_e = float(np.var(eta[te]))
  398|             fit_r2_oos = 1.0 - v_e / v_y  # high ≈ rename of existing features
  399|         else:
  400|             fit_r2_oos = float("nan")
  401|         residual_meta[f"n{n}"]["oos_fit_r2_cpr_on_39dim"] = fit_r2_oos
  402|         residual_meta[f"n{n}"]["n_oos"] = int(te.sum())
  403|         residual_meta[f"n{n}"]["eta_var_oos"] = float(np.var(eta[te])) if te.sum() > 30 else float("nan")
  404| 
  405|         targets = [
  406|             ("fwd_return_1b", "continuous"),
  407|             ("fwd_return_4b", "continuous"),
  408|             ("displacement_continuation", "binary"),
  409|         ]
  410|         for tname, kind in targets:
  411|             y = df[tname].to_numpy(dtype=np.float64)
  412|             m = te & np.isfinite(y) & np.isfinite(eta)
  413|             row: dict[str, Any] = {
  414|                 "horizon_n": n,
  415|                 "target": tname,
  416|                 "kind": kind,
  417|                 "n_oos": int(m.sum()),
  418|                 "fit_r2_cpr_on_39dim_oos": fit_r2_oos,
  419|             }
  420|             # Incremental R²: does eta add over 39-dim for continuous targets?
  421|             if kind == "continuous" and m.sum() > 50:
  422|                 yhat_base = _ols_predict(y, F, train_mask & (~event))
  423|                 X_aug = np.column_stack([F, eta.reshape(-1, 1)])
  424|                 yhat_full = _ols_predict(y, X_aug, train_mask & (~event))
  425|                 r2_base = _r2(y[m], yhat_base[m])
  426|                 r2_full = _r2(y[m], yhat_full[m])
  427|                 delta_r2 = r2_full - r2_base if np.isfinite(r2_full) and np.isfinite(r2_base) else float("nan")
  428|                 row["oos_r2_base_39dim"] = r2_base
  429|                 row["oos_r2_full_39dim_plus_eta"] = r2_full
  430|                 row["oos_delta_r2_eta"] = delta_r2
  431|             if kind == "continuous":
  432|                 ic, p_ic = _spearman_ic(eta[m], y[m]) if m.sum() else (float("nan"), float("nan"))
  433|                 mi, p_mi = _mi_regression(eta[m], y[m], rng) if m.sum() else (float("nan"), float("nan"))
  434|                 row.update(
  435|                     {
  436|                         "spearman_ic": ic,
  437|                         "spearman_p": p_ic,
  438|                         "mi": mi,
  439|                         "mi_perm_p": p_mi,
  440|                         "gate_p": p_ic if np.isfinite(p_ic) else p_mi,
  441|                         "gate_stat": ic,
  442|                         "gate_metric": "spearman_ic",
  443|                     }
  444|                 )
  445|             else:
  446|                 auc, p_auc = _auc(eta[m], y[m]) if m.sum() else (float("nan"), float("nan"))
  447|                 row.update(
  448|                     {
  449|                         "auc": auc,
  450|                         "auc_p": p_auc,
  451|                         "gate_p": p_auc,
  452|                         "gate_stat": auc,
  453|                         "gate_metric": "auc",
  454|                     }
  455|                 )
  456|             tests.append(row)
  457| 
  458|     # BH-FDR on the 9 prereg tests (3 N × 3 targets) using gate_p
  459|     pvals = [t.get("gate_p", float("nan")) for t in tests]
  460|     rejects = _bh_fdr(pvals, BH_Q)
  461|     for t, rej in zip(tests, rejects):
  462|         t["bh_reject_q001"] = bool(rej)
  463| 
  464|     # L1 pass: BH hit AND eta not a pure 39-dim rename (fit R2 of CPR~F not ~1)
  465|     # AND incremental residual content: max delta_r2 > 0 OR BH hit already measures association
  466|     any_bh = any(t["bh_reject_q001"] for t in tests)
  467|     fit_r2_16 = residual_meta.get("n16", {}).get("oos_fit_r2_cpr_on_39dim", float("nan"))
  468|     # novelty: CPR_Z not fully explained by 39-dim (fit R2 < 0.99)
  469|     novelty_pass = bool(np.isfinite(fit_r2_16) and fit_r2_16 < 0.99)
  470|     # incremental: any positive delta_r2 on continuous targets for N=16
  471|     delta_r2s = [
  472|         t.get("oos_delta_r2_eta", float("nan"))
  473|         for t in tests
  474|         if t["horizon_n"] == 16 and t["kind"] == "continuous"
  475|     ]
  476|     max_delta_r2 = float(np.nanmax(delta_r2s)) if delta_r2s else float("nan")
  477|     incremental_pass = bool(np.isfinite(max_delta_r2) and max_delta_r2 > 0)
  478|     residual_r2_pass = novelty_pass and incremental_pass
  479|     l1_pass = bool(any_bh and residual_r2_pass)
  480| 
  481|     kill_reasons = []
  482|     if not any_bh:
  483|         kill_reasons.append("no_BH_significant_association")
  484|     if not novelty_pass:
  485|         kill_reasons.append("cpr_z_nearly_spanned_by_39dim_fit_r2_ge_0.99_or_nan")
  486|     if not incremental_pass:
  487|         kill_reasons.append("no_positive_oos_delta_r2_eta_over_39dim")
  488| 
  489|     fingerprint = {
  490|         "contract_id": CONTRACT_ID,
  491|         "experiment_id": EXPERIMENT_ID,
  492|         "instrument": "XAUUSD",
  493|         "timeframe": "M15",
  494|         "clock_basis": "utc_corrected_from_mt5_broker_labels",
  495|         "corpus_path": str(csv_path.as_posix()),
  496|         "corpus_sha256": _sha256(csv_path),
  497|         "n_bars_raw": int(len(df)),
  498|         "n_bars_feature_ok": n_feat_ok,
  499|         "timestamp_utc_start": str(df["timestamp_utc"].iloc[0]),
  500|         "timestamp_utc_end": str(df["timestamp_utc"].iloc[-1]),
  501|         "timestamp_broker_start": str(df["timestamp"].iloc[0]),
  502|         "timestamp_broker_end": str(df["timestamp"].iloc[-1]),
  503|         "gap_dt_gt_20min_count": gap_drop,
  504|         "n_event_bars": int(event.sum()),
  505|         "seed": SEED,
  506|         "oos_frac": OOS_FRAC,
  507|         "embargo_bars": EMBARGO_BARS,
  508|         "n_train": int(train_mask.sum()),
  509|         "n_test": int(test_mask.sum()),
  510|         "canonical_features": list(CANONICAL_FEATURES),
  511|         "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  512|     }
  513| 
  514|     split_manifest = {
  515|         "scheme": "single_holdout_chronologic",
  516|         "seed": SEED,
  517|         "embargo_bars": EMBARGO_BARS,
  518|         "oos_frac": OOS_FRAC,
  519|         "train_end_utc": str(df.loc[train_mask, "timestamp_utc"].iloc[-1]) if train_mask.any() else None,
  520|         "test_start_utc": str(df.loc[test_mask, "timestamp_utc"].iloc[0]) if test_mask.any() else None,
  521|         "test_end_utc": str(df.loc[test_mask, "timestamp_utc"].iloc[-1]) if test_mask.any() else None,
  522|         "event_exclusion": "E_event bars excluded from residual predictive OOS tests and from z-score sample",
  523|     }
  524| 
  525|     metrics = {
  526|         "contract_id": CONTRACT_ID,
  527|         "l1_pass": l1_pass,
  528|         "any_bh_reject": any_bh,
  529|         "fit_r2_cpr_on_39dim_n16": fit_r2_16,
  530|         "max_delta_r2_eta_n16": max_delta_r2,
  531|         "novelty_pass": novelty_pass,
  532|         "incremental_pass": incremental_pass,
  533|         "residual_r2_pass": residual_r2_pass,
  534|         "kill_reasons": kill_reasons,
  535|         "tests": tests,
  536|         "residual_meta": residual_meta,
  537|         "authority": {
  538|             "economic_claims_allowed": False,
  539|             "economic_admissible": False,
  540|             "note": "Info-stage only; E_OOS not evaluated as pass gate",
  541|         },
  542|         "production_behavior_changed": False,
  543|     }
  544| 
  545|     # E-MT-00 clean-path report (declare what was checked this run)
  546|     mt00 = {
  547|         "contract_id": CONTRACT_ID,
  548|         "status": "PARTIAL",
  549|         "note": "Observe-only residual harness; not full E-MT-00 probe matrix. Clean-path identity checks recorded.",
  550|         "checks": [
  551|             {
  552|                 "id": "POP-CORPUS-LOCKED",
  553|                 "result": "PASS",
  554|                 "detail": f"sha256={fingerprint['corpus_sha256'][:16]}… n={fingerprint['n_bars_raw']}",
  555|             },
  556|             {
  557|                 "id": "PIT-ROLLING-CAUSAL",
  558|                 "result": "PASS",
  559|                 "detail": "CPR rolling sums min_periods=N; z uses causal non-event window",
  560|             },
  561|             {
  562|                 "id": "RESIDUAL-VS-39DIM",
  563|                 "result": "PASS" if n_feat_ok > 1000 else "FAIL",
  564|                 "detail": f"feature_ok_rows={n_feat_ok}",
  565|             },
  566|             {
  567|                 "id": "SPLIT-CHRONO-EMBARGO",
  568|                 "result": "PASS",
  569|                 "detail": split_manifest,
  570|             },
  571|             {
  572|                 "id": "L1-SUCCESS-GATE",
  573|                 "result": "PASS" if l1_pass else "FAIL",
  574|                 "detail": {
  575|                     "any_bh": any_bh,
  576|                     "fit_r2_cpr_on_39dim_n16": fit_r2_16,
  577|                     "max_delta_r2_eta_n16": max_delta_r2,
  578|                     "novelty_pass": novelty_pass,
  579|                     "incremental_pass": incremental_pass,
  580|                 },
  581|             },
  582|             {
  583|                 "id": "NO-RUNTIME-SPINE",
  584|                 "result": "PASS",
  585|                 "detail": "EngineRunner/DecisionEngine/Ultron not imported for scoring path",
  586|             },
  587|         ],
  588|         "l1_pass": l1_pass,
  589|         "kill_reasons": kill_reasons,
  590|     }
  591| 
  592|     mt01 = {
  593|         "contract_id": CONTRACT_ID,
  594|         "status": "INCOMPLETE",
  595|         "note": "Adversarial matrix not fully automated this run; declared seed classes only.",
  596|         "coverage": [
  597|             {
  598|                 "class": "lookahead_pit",
  599|                 "seed": "manual_code_review_causal_rolling",
  600|                 "clean": "PASS",
  601|                 "mutant": "NOT_RUN",
  602|             },
  603|             {
  604|                 "class": "feature_rename_skip_residual",
  605|                 "seed": "compare_raw_vs_eta_reported",
  606|                 "clean": "PASS_eta_only_gates",
  607|                 "mutant": "NOT_RUN",
  608|             },
  609|             {
  610|                 "class": "split_leakage",
  611|                 "seed": "chrono_holdout_embargo_96",
  612|                 "clean": "PASS",
  613|                 "mutant": "NOT_RUN",
  614|             },
  615|         ],
  616|     }
  617| 
  618|     # write artifacts
  619|     paths = {
  620|         "population_fingerprint": out_dir / "population_fingerprint.json",
  621|         "split_manifest": out_dir / "split_manifest.json",
  622|         "metrics": out_dir / "metrics.json",
  623|         "mt00_report": out_dir / "mt00_report.json",
  624|         "mt01_coverage": out_dir / "mt01_coverage.json",
  625|         "summary_md": out_dir / "summary.md",
  626|     }
  627|     paths["population_fingerprint"].write_text(json.dumps(fingerprint, indent=2), encoding="utf-8")
  628|     paths["split_manifest"].write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")
  629|     paths["metrics"].write_text(json.dumps(metrics, indent=2), encoding="utf-8")
  630|     paths["mt00_report"].write_text(json.dumps(mt00, indent=2), encoding="utf-8")
  631|     paths["mt01_coverage"].write_text(json.dumps(mt01, indent=2), encoding="utf-8")
  632| 
  633|     # human summary
  634|     lines = [
  635|         f"# MC-CPR-L0 residual harness summary",
  636|         "",
  637|         f"**Contract:** `{CONTRACT_ID}`",
  638|         f"**Corpus:** `{csv_path}`",
  639|         f"**UTC window:** {fingerprint['timestamp_utc_start']} → {fingerprint['timestamp_utc_end']}",
  640|         f"**n bars:** {fingerprint['n_bars_raw']} (feature-ok {n_feat_ok})",
  641|         f"**L1 pass:** `{l1_pass}`",
  642|         f"**CPR~39dim fit R² (N=16 OOS):** `{fit_r2_16}` (high ≈ rename)",
  643|         f"**Max ΔR² eta over 39dim (N=16):** `{max_delta_r2}`",
  644|         f"**Any BH reject q<0.01:** `{any_bh}`",
  645|         f"**Kill reasons:** `{kill_reasons}`",
  646|         f"**economic_claims_allowed:** `false`",
  647|         f"**production_behavior_changed:** `false`",
  648|         "",
  649|         "## Tests (OOS residual η)",
  650|         "",
  651|         "| N | target | metric | stat | p | BH |",
  652|         "|---|---|---|---:|---:|---|",
  653|     ]
  654|     for t in tests:
  655|         lines.append(
  656|             f"| {t['horizon_n']} | {t['target']} | {t['gate_metric']} | "
  657|             f"{t.get('gate_stat', float('nan')):.6g} | {t.get('gate_p', float('nan')):.4g} | "
  658|             f"{t['bh_reject_q001']} |"
  659|         )
  660|     lines += [
  661|         "",
  662|         "## Interpretation",
  663|         "",
  664|         "- This run measures whether synthetic CPR_Z residual has OOS information beyond the 39-dim vector.",
  665|         "- It does **not** estimate true BI/SI capital (UNK-004/005 remain latent).",
  666|         "- It grants **no** fusion/risk/runtime authority.",
  667|         "",
  668|     ]
  669|     paths["summary_md"].write_text("\n".join(lines), encoding="utf-8")
  670| 
  671|     return {
  672|         "l1_pass": l1_pass,
  673|         "paths": {k: str(v) for k, v in paths.items()},
  674|         "metrics": metrics,
  675|         "fingerprint": fingerprint,
  676|     }

### scripts.research.mc_cpr_l0_residual_harness:_load_ohlcv  (scripts/research/mc_cpr_l0_residual_harness.py:53-69)
   53| def _load_ohlcv(csv_path: Path) -> pd.DataFrame:
   54|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   55|     df = _corpus_load(csv_path, sequence_check=False).frame()
   56|     need = {"timestamp", "open", "high", "low", "close", "volume"}
   57|     missing = need - set(df.columns)
   58|     if missing:
   59|         raise ValueError(f"CSV missing columns {missing}")
   60|     df = df.copy()
   61|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   62|     # Research UTC: the corpus SSOT frame is already canonical UTC (clock contract); the raw broker
   63|     # label is `source_timestamp`. No second conversion here.
   64|     df["timestamp_utc"] = df["timestamp"]
   65|     df = df.sort_values("timestamp_utc").reset_index(drop=True)
   66|     for c in ("open", "high", "low", "close", "volume"):
   67|         df[c] = pd.to_numeric(df[c], errors="coerce")
   68|     df = df.dropna(subset=["open", "high", "low", "close", "volume"]).reset_index(drop=True)
   69|     return df

### scripts.research.mc_cpr_l0_residual_harness:_tag_events  (scripts/research/mc_cpr_l0_residual_harness.py:72-82)
   72| def _tag_events(ts_utc: pd.Series) -> np.ndarray:
   73|     """E_event=1 for first-Friday 12:30 and 13:30 UTC (NFP-class; incomplete calendar)."""
   74|     out = np.zeros(len(ts_utc), dtype=bool)
   75|     for i, t in enumerate(ts_utc):
   76|         if t.weekday() != 4:  # Friday
   77|             continue
   78|         if t.day > 7:  # first Friday only
   79|             continue
   80|         if (t.hour, t.minute) in ((12, 30), (13, 30)):
   81|             out[i] = True
   82|     return out

### scripts.research.mc_cpr_l0_residual_harness:_compute_pressure  (scripts/research/mc_cpr_l0_residual_harness.py:85-98)
   85| def _compute_pressure(df: pd.DataFrame) -> pd.DataFrame:
   86|     o = df["open"].to_numpy(dtype=np.float64)
   87|     h = df["high"].to_numpy(dtype=np.float64)
   88|     l = df["low"].to_numpy(dtype=np.float64)
   89|     c = df["close"].to_numpy(dtype=np.float64)
   90|     v = df["volume"].to_numpy(dtype=np.float64)
   91|     rng = h - l + EPS
   92|     buy = v * (c - l) / rng
   93|     sell = v * (h - c) / rng
   94|     out = df.copy()
   95|     out["buy_pressure"] = buy
   96|     out["sell_pressure"] = sell
   97|     out["body_ratio_local"] = np.abs(c - o) / rng
   98|     return out

### scripts.research.mc_cpr_l0_residual_harness:_fill_targets  (scripts/research/mc_cpr_l0_residual_harness.py:166-191)
  166| def _fill_targets(df: pd.DataFrame) -> pd.DataFrame:
  167|     c = df["close"].to_numpy(dtype=np.float64)
  168|     o = df["open"].to_numpy(dtype=np.float64)
  169|     n = len(c)
  170|     fwd1 = np.full(n, np.nan)
  171|     fwd4 = np.full(n, np.nan)
  172|     cont4 = np.full(n, np.nan)
  173|     cont16 = np.full(n, np.nan)
  174|     for t in range(n):
  175|         if t + 1 < n and c[t] != 0:
  176|             fwd1[t] = (c[t + 1] - c[t]) / c[t]
  177|         if t + 4 < n and c[t] != 0:
  178|             fwd4[t] = (c[t + 4] - c[t]) / c[t]
  179|             body_sign = np.sign(c[t] - o[t])
  180|             if body_sign != 0:
  181|                 cont4[t] = 1.0 if np.sign(c[t + 4] - c[t]) == body_sign else 0.0
  182|         if t + 16 < n and c[t] != 0:
  183|             body_sign = np.sign(c[t] - o[t])
  184|             if body_sign != 0:
  185|                 cont16[t] = 1.0 if np.sign(c[t + 16] - c[t]) == body_sign else 0.0
  186|     out = df.copy()
  187|     out["fwd_return_1b"] = fwd1
  188|     out["fwd_return_4b"] = fwd4
  189|     out["displacement_continuation"] = cont4  # primary h=4
  190|     out["displacement_continuation_h16"] = cont16
  191|     return out

### scripts.research.mc_cpr_l0_residual_harness:_rolling_z  (scripts/research/mc_cpr_l0_residual_harness.py:108-136)
  108| def _rolling_z(
  109|     x: np.ndarray,
  110|     m: int,
  111|     event_mask: np.ndarray,
  112| ) -> np.ndarray:
  113|     """
  114|     Causal z-score: mu/sigma of up to M non-event samples with indices <= t.
  115|     Event bars excluded from mu/sigma sample; z still defined on event bars from history.
  116|     """
  117|     from collections import deque
  118| 
  119|     n = len(x)
  120|     z = np.full(n, np.nan, dtype=np.float64)
  121|     window: deque[float] = deque()
  122|     for t in range(n):
  123|         if not np.isfinite(x[t]):
  124|             continue
  125|         # stats before updating with t would be stricter; contract allows <= t
  126|         if not event_mask[t]:
  127|             window.append(float(x[t]))
  128|             while len(window) > m:
  129|                 window.popleft()
  130|         if len(window) < max(30, m // 10):
  131|             continue
  132|         arr = np.fromiter(window, dtype=np.float64, count=len(window))
  133|         mu = float(arr.mean())
  134|         sig = float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
  135|         z[t] = (float(x[t]) - mu) / (sig + EPS)
  136|     return z
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.mc_cpr_l0_residual_harness:_build_39dim  scripts/research/mc_cpr_l0_residual_harness.py:194  `def _build_39dim(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:`  - FeaturePipeline on broker timestamps for parity with production frame; map by UTC key.
- scripts.research.mc_cpr_l0_residual_harness:_chrono_split  scripts/research/mc_cpr_l0_residual_harness.py:338  `def _chrono_split(n: int, oos_frac: float, embargo: int) -> tuple[np.ndarray, np.ndarray]:`
- scripts.research.mc_cpr_l0_residual_harness:_ols_residualize  scripts/research/mc_cpr_l0_residual_harness.py:226  `def _ols_residualize(`  - Fit OLS on train; return residuals for all finite rows; report train R2 of fit.
- scripts.research.mc_cpr_l0_residual_harness:_ols_predict  scripts/research/mc_cpr_l0_residual_harness.py:150  `def _ols_predict(y: np.ndarray, X: np.ndarray, train_mask: np.ndarray) -> np.ndarray:`  - Fit on train, predict on all finite rows.
- scripts.research.mc_cpr_l0_residual_harness:_r2  scripts/research/mc_cpr_l0_residual_harness.py:139  `def _r2(y: np.ndarray, yhat: np.ndarray) -> float:`
- scripts.research.mc_cpr_l0_residual_harness:_spearman_ic  scripts/research/mc_cpr_l0_residual_harness.py:260  `def _spearman_ic(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:`
- scripts.research.mc_cpr_l0_residual_harness:_mi_regression  scripts/research/mc_cpr_l0_residual_harness.py:297  `def _mi_regression(x: np.ndarray, y: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:`  - sklearn MI + permutation null p-value (200 perms for speed).
- scripts.research.mc_cpr_l0_residual_harness:_auc  scripts/research/mc_cpr_l0_residual_harness.py:270  `def _auc(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:`
- scripts.research.mc_cpr_l0_residual_harness:_bh_fdr  scripts/research/mc_cpr_l0_residual_harness.py:318  `def _bh_fdr(pvals: list[float], q: float = BH_Q) -> list[bool]:`  - Benjamini-Hochberg; returns reject flags aligned to input.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _rolling_cpr_raw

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


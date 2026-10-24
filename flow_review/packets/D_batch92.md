EPIC-86 TIER D batch 92 (wave D3): 12 flows, ~1405 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0491 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0491 (tier D) - root scripts.research.mc_cpr_l0_residual_harness:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _bh_fdr
- Called from: scripts.research.mc_cpr_l0_residual_harness:run

CODE (only these functions are under review; STUBS are context only)
### scripts.research.mc_cpr_l0_residual_harness:_bh_fdr  (scripts/research/mc_cpr_l0_residual_harness.py:318-335)
  318| def _bh_fdr(pvals: list[float], q: float = BH_Q) -> list[bool]:
  319|     """Benjamini-Hochberg; returns reject flags aligned to input."""
  320|     m = len(pvals)
  321|     order = np.argsort([p if np.isfinite(p) else 1.0 for p in pvals])
  322|     reject = [False] * m
  323|     max_k = -1
  324|     for rank, idx in enumerate(order, start=1):
  325|         p = pvals[idx]
  326|         if not np.isfinite(p):
  327|             continue
  328|         if p <= (rank / m) * q:
  329|             max_k = rank
  330|     if max_k < 0:
  331|         return reject
  332|     for rank, idx in enumerate(order, start=1):
  333|         if rank <= max_k:
  334|             reject[idx] = True
  335|     return reject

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


============================== PACKET D-0494 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0494 (tier D) - root scripts.research.momentum_continuation_bnbusdt:rolling_sma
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): rolling_sma -> rolling_std [i] -> rolling_max [i] -> rolling_min [i] -> entry_close_up [i] -> entry_above_ema20 [i] -> entry_ema_slope_pos [i] -> entry_momentum_threshold [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.momentum_continuation_bnbusdt:rolling_sma  (scripts/research/momentum_continuation_bnbusdt.py:86-93)
   86| def rolling_sma(values: np.ndarray, period: int) -> np.ndarray:
   87|     """Simple moving average."""
   88|     sma = np.empty_like(values)
   89|     cumsum = np.cumsum(np.insert(values, 0, 0))
   90|     for i in range(len(values)):
   91|         start = max(0, i - period + 1)
   92|         sma[i] = (cumsum[i + 1] - cumsum[start]) / (i - start + 1)
   93|     return sma

### scripts.research.momentum_continuation_bnbusdt:rolling_std  (scripts/research/momentum_continuation_bnbusdt.py:96-103)
   96| def rolling_std(values: np.ndarray, period: int) -> np.ndarray:
   97|     """Rolling standard deviation."""
   98|     std = np.empty_like(values)
   99|     for i in range(len(values)):
  100|         start = max(0, i - period + 1)
  101|         window = values[start:i + 1]
  102|         std[i] = np.std(window, ddof=0)
  103|     return std

### scripts.research.momentum_continuation_bnbusdt:rolling_max  (scripts/research/momentum_continuation_bnbusdt.py:106-111)
  106| def rolling_max(values: np.ndarray, period: int) -> np.ndarray:
  107|     rmax = np.empty_like(values)
  108|     for i in range(len(values)):
  109|         start = max(0, i - period + 1)
  110|         rmax[i] = np.max(values[start:i + 1])
  111|     return rmax

### scripts.research.momentum_continuation_bnbusdt:rolling_min  (scripts/research/momentum_continuation_bnbusdt.py:114-119)
  114| def rolling_min(values: np.ndarray, period: int) -> np.ndarray:
  115|     rmin = np.empty_like(values)
  116|     for i in range(len(values)):
  117|         start = max(0, i - period + 1)
  118|         rmin[i] = np.min(values[start:i + 1])
  119|     return rmin
TRIVIAL (omitted, <= 4 lines): entry_close_up, entry_above_ema20, entry_ema_slope_pos, entry_momentum_threshold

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


============================== PACKET D-0495 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0495 (tier D) - root scripts.research.momentum_continuation_bnbusdt:entry_volume_expansion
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): entry_volume_expansion -> entry_combined [i] -> entry_momentum_top_20pct [i] -> safe_median [i] -> analyze_feature_clusters [i] -> generate_report [i]
- Called from: scripts.research.momentum_continuation_bnbusdt:compute_statistics, scripts.research.momentum_continuation_bnbusdt:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.momentum_continuation_bnbusdt:entry_combined  (scripts/research/momentum_continuation_bnbusdt.py:258-267)
  258| def entry_combined(row: pd.Series, _df: pd.DataFrame) -> bool:
  259|     """
  260|     Combined: EMA slope positive AND close > EMA20 AND volume expansion AND RSI > 50
  261|     """
  262|     return (
  263|         row["ema20_slope"] > 0
  264|         and row["close"] > row["ema20"]
  265|         and row["volume_ratio"] > 1.5
  266|         and row["rsi_14"] > 50
  267|     )

### scripts.research.momentum_continuation_bnbusdt:entry_momentum_top_20pct  (scripts/research/momentum_continuation_bnbusdt.py:270-275)
  270| def entry_momentum_top_20pct(row: pd.Series, _df: pd.DataFrame) -> bool:
  271|     """Close change in top 20% of 20-bar window"""
  272|     return (
  273|         not np.isnan(row["mom_percentile"])
  274|         and row["mom_percentile"] >= 80.0
  275|     )

### scripts.research.momentum_continuation_bnbusdt:safe_median  (scripts/research/momentum_continuation_bnbusdt.py:465-472)
  465| def safe_median(vals: list[float]) -> float:
  466|     if not vals:
  467|         return 0.0
  468|     s = sorted(vals)
  469|     n = len(s)
  470|     if n % 2 == 1:
  471|         return s[n // 2]
  472|     return (s[n // 2 - 1] + s[n // 2]) / 2.0

### scripts.research.momentum_continuation_bnbusdt:analyze_feature_clusters  (scripts/research/momentum_continuation_bnbusdt.py:537-615)
  537| def analyze_feature_clusters(outcomes: list[dict], stats: dict) -> dict:
  538|     """Search for feature clusters that discriminate winners vs losers."""
  539|     n = len(outcomes)
  540|     if n < 20:
  541|         return {"warning": "Too few trades for feature clustering"}
  542| 
  543|     winners = [o for o in outcomes if o["is_winner"] == 1]
  544|     losers = [o for o in outcomes if o["is_winner"] == 0]
  545| 
  546|     if len(winners) < 5 or len(losers) < 5:
  547|         return {"warning": "Winner/loser subgroups too small"}
  548| 
  549|     results = {}
  550|     for feat in COMPARE_FEATURES:
  551|         w_vals = [o[feat] for o in winners if not isinstance(o[feat], str)]
  552|         l_vals = [o[feat] for o in losers if not isinstance(o[feat], str)]
  553| 
  554|         if not w_vals or not l_vals:
  555|             continue
  556| 
  557|         w_mean = safe_mean(w_vals)
  558|         l_mean = safe_mean(l_vals)
  559| 
  560|         # t-test for significance
  561|         try:
  562|             t_stat, p_value = scipy_stats.ttest_ind(w_vals, l_vals, equal_var=False)
  563|         except Exception:
  564|             t_stat, p_value = 0.0, 1.0
  565| 
  566|         results[feat] = {
  567|             "winner_mean": round(w_mean, 4),
  568|             "loser_mean": round(l_mean, 4),
  569|             "diff": round(w_mean - l_mean, 4),
  570|             "p_value": round(p_value, 6),
  571|             "significant_005": p_value < 0.05,
  572|         }
  573| 
  574|     # Find top clusters (composite: combine features)
  575|     # Look for 2-feature combinations that maximize separation
  576|     numeric_features = [f for f in COMPARE_FEATURES if f not in ("session", "hour", "dow", "regime")]
  577|     clusters = []
  578| 
  579|     for i, f1 in enumerate(numeric_features):
  580|         for f2 in numeric_features[i + 1:]:
  581|             w_combo = [
  582|                 (o[f1], o[f2])
  583|                 for o in winners
  584|                 if not isinstance(o.get(f1), str) and not isinstance(o.get(f2), str)
  585|             ]
  586|             l_combo = [
  587|                 (o[f1], o[f2])
  588|                 for o in losers
  589|                 if not isinstance(o.get(f1), str) and not isinstance(o.get(f2), str)
  590|             ]
  591|             if not w_combo or not l_combo:
  592|                 continue
  593| 
  594|             # Compute euclidean distance between centroids
  595|             w_centroid = (safe_mean([c[0] for c in w_combo]), safe_mean([c[1] for c in w_combo]))
  596|             l_centroid = (safe_mean([c[0] for c in l_combo]), safe_mean([c[1] for c in l_combo]))
  597|             dist = math.sqrt((w_centroid[0] - l_centroid[0])**2 + (w_centroid[1] - l_centroid[1])**2)
  598| 
  599|             clusters.append({
  600|                 "features": (f1, f2),
  601|                 "distance": round(dist, 4),
  602|                 "w_centroid": (round(w_centroid[0], 4), round(w_centroid[1], 4)),
  603|                 "l_centroid": (round(l_centroid[0], 4), round(l_centroid[1], 4)),
  604|             })
  605| 
  606|     clusters.sort(key=lambda c: c["distance"], reverse=True)
  607| 
  608|     return {
  609|         "single_features": dict(sorted(
  610|             results.items(),
  611|             key=lambda x: abs(x[1]["diff"]),
  612|             reverse=True,
  613|         )),
  614|         "top_clusters": clusters[:10],
  615|     }

### scripts.research.momentum_continuation_bnbusdt:generate_report  (scripts/research/momentum_continuation_bnbusdt.py:622-955)
  622| def generate_report(all_stats: dict[str, dict], all_outcomes: dict[str, list[dict]],
  623|                     all_clusters: dict[str, dict]) -> str:
  624|     """Generate the full markdown report."""
  625|     lines = []
  626|     lines.append("# BNBUSDT M15 — Momentum Continuation Research")
  627|     lines.append("")
  628|     lines.append(f"> **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}")
  629|     lines.append(f"> **Data:** `data/BNBUSDT_M15.csv` (70,080 candles, 2024-05-22 to 2026-05-21)")
  630|     lines.append(f"> **Purpose:** Measure whether momentum continuation can be exploited on BNBUSDT")
  631|     lines.append("> **Methodology:** No optimization. No curve-fitting. Pure measurement from historical data.")
  632|     lines.append("")
  633| 
  634|     # ── Overview table ──
  635|     lines.append("## Overview — All Entry Definitions")
  636|     lines.append("")
  637|     lines.append("| Entry Definition | Trades | Win Rate (90m) | Avg Return 60m | Med MFE | Med MAE | Med Peak (m) |")
  638|     lines.append("|---|---|---|---|---|---|---|")
  639| 
  640|     best_def = None
  641|     best_return = -999
  642| 
  643|     for def_name in sorted(all_stats.keys(), key=lambda x: all_stats[x].get("n_trades", 0), reverse=True):
  644|         s = all_stats[def_name]
  645|         n_t = s.get("n_trades", 0)
  646|         if n_t == 0:
  647|             continue
  648|         wr = s.get("win_rate_90m", 0)
  649|         ar = s.get("avg_return_60m", "N/A")
  650|         ar_str = f"{ar:+.4f}%" if ar is not None else "N/A"
  651|         mmfe = s.get("med_mfe", 0)
  652|         mmae = s.get("med_mae", 0)
  653|         mpeak = s.get("med_time_to_peak", 0) * 15  # convert candles to minutes
  654|         lines.append(f"| {def_name} | {n_t} | {wr:.1f}% | {ar_str} | {mmfe:.4f} | {mmae:.4f} | {mpeak:.0f}m |")
  655| 
  656|         if ar is not None and ar > best_return:
  657|             best_return = ar
  658|             best_def = def_name
  659| 
  660|     lines.append("")
  661| 
  662|     # ── Per-definition detailed stats ──
  663|     lines.append("---")
  664|     lines.append("")
  665|     lines.append("## Detailed Results Per Entry Definition")
  666|     lines.append("")
  667| 
  668|     for def_name in sorted(all_stats.keys(), key=lambda x: all_stats[x].get("n_trades", 0), reverse=True):
  669|         s = all_stats[def_name]
  670|         n_t = s.get("n_trades", 0)
  671|         if n_t == 0:
  672|             continue
  673| 
  674|         lines.append(f"### {def_name}")
  675|         lines.append("")
  676|         lines.append(f"- **Total trades:** {n_t}")
  677|         lines.append(f"- **Win rate (90m):** {s.get('win_rate_90m', 0):.1f}%")
  678|         lines.append("")
  679| 
  680|         # Frequency
  681|         lines.append("#### Trade Frequency")
  682|         lines.append(f"- Per day: {s.get('trades_per_day', 0):.2f}")
  683|         lines.append(f"- Per week: {s.get('trades_per_week', 0):.2f}")
  684|         lines.append(f"- Per month: {s.get('trades_per_month', 0):.1f}")
  685|         lines.append(f"- Per year: {s.get('trades_per_year', 0):.0f}")
  686|         lines.append("")
  687| 
  688|         # MFE / MAE
  689|         lines.append("#### MFE & MAE (60m horizon)")
  690|         lines.append(f"- Average MFE: {s.get('avg_mfe', 0):.6f}")
  691|         lines.append(f"- Median MFE: {s.get('med_mfe', 0):.6f}")
  692|         lines.append(f"- Average MAE: {s.get('avg_mae', 0):.6f}")
  693|         lines.append(f"- Median MAE: {s.get('med_mae', 0):.6f}")
  694|         lines.append(f"- MFE/MAE ratio: {s.get('avg_mfe', 0) / max(s.get('avg_mae', 0.0001), 0.0001):.2f}x")
  695|         lines.append("")
  696| 
  697|         # Time to peak/bottom
  698|         lines.append("#### Time Analysis")
  699|         lines.append(f"- Median time to peak: {s.get('med_time_to_peak', 0) * 15:.0f} minutes")
  700|         lines.append(f"- Median time to bottom: {s.get('med_time_to_bottom', 0) * 15:.0f} minutes")
  701|         lines.append("")
  702| 
  703|         # Returns
  704|         lines.append("#### Returns at Fixed Horizons")
  705|         lines.append("")
  706|         lines.append("| Horizon | Avg Return (%) | Prob Positive (%) |")
  707|         lines.append("|---|---|---|")
  708|         for h in ["15m", "30m", "45m", "60m", "90m"]:
  709|             ar_h = s.get(f"avg_return_{h}")
  710|             pp_h = s.get(f"prob_pos_{h}")
  711|             ar_s = f"{ar_h:+.4f}" if ar_h is not None else "N/A"
  712|             pp_s = f"{pp_h:.1f}" if pp_h is not None else "N/A"
  713|             lines.append(f"| {h} | {ar_s}% | {pp_s}% |")
  714|         lines.append("")
  715| 
  716|         # Continuation survival
  717|         lines.append("#### Continuation Survival Table")
  718|         lines.append("")
  719|         lines.append("| Time | % Trades Still Positive |")
  720|         lines.append("|---|---|")
  721|         surv = s.get("survival_table", {})
  722|         for h in ["15m", "30m", "45m", "60m", "90m"]:
  723|             pct = surv.get(h)
  724|             pct_s = f"{pct:.1f}%" if pct is not None else "N/A"
  725|             lines.append(f"| {h} | {pct_s} |")
  726|         lines.append("")
  727|         # Determine where edge decays
  728|         decay_point = None
  729|         for h in ["15m", "30m", "45m", "60m", "90m"]:
  730|             pct = surv.get(h)
  731|             if pct is not None and pct < 50:
  732|                 decay_point = h
  733|                 break
  734|         if decay_point:
  735|             lines.append(f"> **Edge decay point:** Probability drops below 50% at `{decay_point}`")
  736|         else:
  737|             lines.append(f"> **Edge persists** through 90m (probability stays above 50%)")
  738|         lines.append("")
  739| 
  740|     # ── Feature Discovery ──
  741|     lines.append("---")
  742|     lines.append("")
  743|     lines.append("## Feature Discovery — Winners vs Losers")
  744|     lines.append("")
  745| 
  746|     for def_name in sorted(all_clusters.keys(), key=lambda x: all_stats[x].get("n_trades", 0), reverse=True):
  747|         cluster_data = all_clusters[def_name]
  748|         if "warning" in cluster_data:
  749|             lines.append(f"### {def_name}")
  750|             lines.append("")
  751|             lines.append(f"*{cluster_data['warning']}*")
  752|             lines.append("")
  753|             continue
  754| 
  755|         if "single_features" not in cluster_data:
  756|             continue
  757| 
  758|         s = all_stats.get(def_name, {})
  759|         n_t = s.get("n_trades", 0)
  760|         if n_t == 0:
  761|             continue
  762| 
  763|         lines.append(f"### {def_name} — Feature Comparison")
  764|         lines.append("")
  765|         lines.append(f"| Feature | Winner Mean | Loser Mean | Diff | p-value | Significant? |")
  766|         lines.append("|---|---|---|---|---|---|")
  767| 
  768|         single = cluster_data.get("single_features", {})
  769|         for feat, data in single.items():
  770|             wm = data.get("winner_mean", "N/A")
  771|             lm = data.get("loser_mean", "N/A")
  772|             diff = data.get("diff", 0)
  773|             pv = data.get("p_value", 1)
  774|             sig = "✅" if data.get("significant_005") else "❌"
  775|             lines.append(f"| {feat} | {wm} | {lm} | {diff:+.4f} | {pv} | {sig} |")
  776| 
  777|         lines.append("")
  778| 
  779|         # Top clusters
  780|         clusters = cluster_data.get("top_clusters", [])
  781|         if clusters:
  782|             lines.append(f"#### Top Feature Clusters (2D centroids)")
  783|             lines.append("")
  784|             lines.append("| Rank | Features | Distance | Winner Centroid | Loser Centroid |")
  785|             lines.append("|---|---|---|---|---|")
  786|             for rank, c in enumerate(clusters, 1):
  787|                 f1, f2 = c["features"]
  788|                 wc = c["w_centroid"]
  789|                 lc = c["l_centroid"]
  790|                 lines.append(f"| {rank} | {f1} + {f2} | {c['distance']:.4f} | {wc} | {lc} |")
  791|             lines.append("")
  792| 
  793|     # ── Recommended Holding Time ──
  794|     lines.append("---")
  795|     lines.append("")
  796|     lines.append("## Recommended Holding Time")
  797|     lines.append("")
  798| 
  799|     for def_name in sorted(all_stats.keys(), key=lambda x: all_stats[x].get("n_trades", 0), reverse=True):
  800|         s = all_stats[def_name]
  801|         n_t = s.get("n_trades", 0)
  802|         if n_t == 0:
  803|             continue
  804| 
  805|         # Find horizon with highest avg return
  806|         best_h = None
  807|         best_ret = -999
  808|         for h in ["15m", "30m", "45m", "60m", "90m"]:
  809|             r = s.get(f"avg_return_{h}")
  810|             if r is not None and r > best_ret:
  811|                 best_ret = r
  812|                 best_h = h
  813| 
  814|         if best_h:
  815|             lines.append(f"- **{def_name}:** `{best_h}` (avg return {best_ret:+.4f}%)")
  816|     lines.append("")
  817| 
  818|     # ── Fixed-time exits vs TP/SL ──
  819|     lines.append("## Fixed-Time Exits vs TP/SL")
  820|     lines.append("")
  821|     lines.append("This research uses **fixed-time exits** exclusively (no TP/SL). The data shows:")
  822|     lines.append("")
  823|     for def_name in sorted(all_stats.keys(), key=lambda x: all_stats[x].get("n_trades", 0), reverse=True):
  824|         s = all_stats[def_name]
  825|         n_t = s.get("n_trades", 0)
  826|         if n_t == 0:
  827|             continue
  828| 
  829|         mfe = s.get("avg_mfe", 0)
  830|         mae = s.get("avg_mae", 0)
  831|         lines.append(f"- **{def_name}:** MFE {mfe:.4f} vs MAE {mae:.4f} (ratio {mfe/max(mae,0.0001):.2f}x)")
  832|         lines.append(f"  - Avg return at best horizon: {s.get(f'avg_return_{best_h}', 'N/A')}%" if any(
  833|             s.get(f"avg_return_{h}") is not None for h in ["15m", "30m", "45m", "60m", "90m"]
  834|         ) else "")
  835|     lines.append("")
  836|     lines.append("**Finding:** Fixed-time exits reveal whether momentum has a natural decay horizon that "
  837|                  "outperforms discretionary exit. If avg returns are positive at some horizons but "
  838|                  "negative at others, fixed-time exits can be calibrated to capture the edge before decay.")
  839|     lines.append("")
  840| 
  841|     # ── Top Feature Clusters Summary ──
  842|     lines.append("## Top Feature Clusters (All Definitions)")
  843|     lines.append("")
  844|     all_clusters_flat = []
  845|     for def_name, cluster_data in all_clusters.items():
  846|         if "top_clusters" not in cluster_data:
  847|             continue
  848|         for c in cluster_data["top_clusters"]:
  849|             all_clusters_flat.append({
  850|                 "def_name": def_name,
  851|                 "features": c["features"],
  852|                 "distance": c["distance"],
  853|             })
  854|     all_clusters_flat.sort(key=lambda x: x["distance"], reverse=True)
  855| 
  856|     if all_clusters_flat:
  857|         lines.append("| Rank | Strategy | Features | Separation Distance |")
  858|         lines.append("|---|---|---|---|")
  859|         for rank, c in enumerate(all_clusters_flat[:15], 1):
  860|             f1, f2 = c["features"]
  861|             lines.append(f"| {rank} | {c['def_name']} | {f1} + {f2} | {c['distance']:.4f} |")
  862|         lines.append("")
  863| 
  864|     # ── Confidence ──
  865|     lines.append("## Confidence Level")
  866|     lines.append("")
  867|     total_all = sum(s.get("n_trades", 0) for s in all_stats.values())
  868|     lines.append(f"| Factor | Assessment |")
  869|     lines.append("|---|---|")
  870|     lines.append(f"| Total signals across all definitions | {total_all} |")
  871|     lines.append(f"| Data period | 2 years (70,080 M15 candles) |")
  872|     lines.append(f"| Multiple definitions tested | {len([s for s in all_stats.values() if s.get('n_trades',0) > 0])} |")
  873|     lines.append("| Statistical tests | Welch t-test on feature differences |")
  874|     lines.append("| Lookahead bias | None — only past data used for indicators, only forward data for outcomes |")
  875|     lines.append("| Survivorship bias | None — Binance live data |")
  876|     lines.append("| Precision | M15 OHLCV (intra-candle moves not captured) |")
  877|     lines.append("")
  878| 
  879|     if total_all < 100:
  880|         lines.append("> **Overall confidence: LOW.** Limited sample size. Treat as exploratory.")
  881|     elif total_all < 1000:
  882|         lines.append("> **Overall confidence: MODERATE.** Adequate sample for preliminary conclusions.")
  883|     else:
  884|         lines.append("> **Overall confidence: HIGH.** Large sample size across multiple definitions.")
  885|     lines.append("")
  886| 
  887|     # ── Failure Modes ──
  888|     lines.append("## Failure Modes")
  889|     lines.append("")
  890|     lines.append("1. **Fake breakouts:** Price spikes above EMA/previous close but immediately reverses")
  891|     lines.append("2. **Mean reversion:** Strong moves attract counter-traders, reversing gains")
  892|     lines.append("3. **Low volatility chop:** In low-vol regimes, momentum signals produce many false starts")
  893|     lines.append("4. **Session dependency:** Momentum may work in one session but fail in another")
  894|     lines.append("5. **Large spread events:** News/release events create gaps that invalidate entries")
  895|     lines.append("6. **M15 limitation:** Intra-candle momentum cannot be captured at this resolution")
  896|     lines.append("7. **Volume reliability:** Volume on low-vol candles may be misleading")
  897|     lines.append("")
  898| 
  899|     # ── Final Conclusion ──
  900|     lines.append("## Final Conclusion")
  901|     lines.append("")
  902| 
  903|     best_name = best_def or "N/A"
  904|     best_s = all_stats.get(best_name, {})
  905|     best_n = best_s.get("n_trades", 0)
  906|     best_wr = best_s.get("win_rate_90m", 0)
  907| 
  908|     lines.append("### Summary")
  909|     lines.append("")
  910|     lines.append(f"1. **Total trades analyzed:** {total_all} across {len([s for s in all_stats.values() if s.get('n_trades',0) > 0])} entry definitions")
  911|     lines.append(f"2. **Average trades per month:** varies by definition (see per-definition tables)")
  912|     lines.append(f"3. **Average MFE/MAE:** varies by definition — see MFE/MAE tables above")
  913|     lines.append(f"4. **Median time to peak:** {best_s.get('med_time_to_peak', 0) * 15:.0f} minutes (best definition)")
  914|     lines.append(f"5. **Recommended holding time:** see per-definition analysis above")
  915|     lines.append(f"6. **Fixed-time exits vs TP/SL:** see analysis above")
  916|     lines.append(f"7. **Top feature clusters:** see cluster tables above")
  917|     lines.append(f"8. **Confidence level:** see confidence assessment above")
  918|     lines.append(f"9. **Failure modes:** listed above")
  919|     lines.append("")
  920| 
  921|     if best_wr > 55 and best_n >= 30:
  922|         lines.append(f"### Verdict: POTENTIAL EDGE DETECTED")
  923|         lines.append("")
  924|         lines.append(f"The best definition (`{best_name}`) produced a {best_wr:.1f}% win rate "
  925|                      f"over {best_n} trades. This suggests momentum continuation *may* be exploitable "
  926|                      f"on BNBUSDT M15, but requires further validation on out-of-sample data.")
  927|     elif best_wr > 50:
  928|         lines.append(f"### Verdict: WEAK SIGNAL — INCONCLUSIVE")
  929|         lines.append("")
  930|         lines.append(f"The best definition (`{best_name}`) produced a {best_wr:.1f}% win rate "
  931|                      f"over {best_n} trades. This is barely above 50% and may be random noise. "
  932|                      f"Further research needed with larger sample sizes.")
  933|     else:
  934|         lines.append(f"### Verdict: NO EDGE DETECTED")
  935|         lines.append("")
  936|         lines.append(f"No entry definition produced a statistically significant edge. "
  937|                      f"Momentum continuation on BNBUSDT M15 appears to be random "
  938|                      f"or negative expectancy over this period.")
  939|     lines.append("")
  940| 
  941|     lines.append("### Key Recommendations")
  942|     lines.append("")
  943|     lines.append("1. **Do not optimize** — this is purely exploratory")
  944|     lines.append("2. **Test on other instruments** — momentum may work differently on BTC/ETH/SOL")
  945|     lines.append("3. **Test on tick data** — M15 OHLCV misses intra-candle momentum dynamics")
  946|     lines.append("4. **Test different timeframes** — momentum may work on H1/H4 but not M15")
  947|     lines.append("5. **Forward test** — run the best definition on live data to verify")
  948|     lines.append("")
  949| 
  950|     lines.append("---")
  951|     lines.append("")
  952|     lines.append("*Report generated by `scripts/research/momentum_continuation_bnbusdt.py`*")
  953|     lines.append(f"*{datetime.now().strftime('%Y-%m-%d %H:%M')} UTC*")
  954| 
  955|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.momentum_continuation_bnbusdt:safe_mean  scripts/research/momentum_continuation_bnbusdt.py:461  `def safe_mean(vals: list[float]) -> float:`
TRIVIAL (omitted, <= 4 lines): entry_volume_expansion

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


============================== PACKET D-0532 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0532 (tier D) - root scripts.research.rc003_distinct_object:main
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
### scripts.research.rc003_distinct_object:main  (scripts/research/rc003_distinct_object.py:29-42)
   29| def main(argv: list[str] | None = None) -> int:
   30|     p = argparse.ArgumentParser(description=__doc__)
   31|     p.add_argument("--corpus", default="data/mt5/XAUUSD_M15.csv")
   32|     p.add_argument("--out", default="docs/research-readiness/rc003_distinct_object")
   33|     p.add_argument("--instrument", default="XAUUSD")
   34|     a = p.parse_args(argv)
   35| 
   36|     res = run_rc003(a.corpus, a.out, instrument=a.instrument)
   37|     print(json.dumps(res, indent=2))
   38| 
   39|     if res["insufficient"]:
   40|         print("\nSTOP CONDITION: raw n below the declared floor in at least one group.")
   41|         print("Per pre-registration section 8 this is INSUFFICIENT — no claim is made.")
   42|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.rc003_distinct_object.driver:run_rc003  src/research/rc003_distinct_object/driver.py:335  `def run_rc003(corpus: str | Path, out_dir: str | Path, instrument: str = "XAUUSD") -> dict:`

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


============================== PACKET D-0543 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0543 (tier D) - root scripts.research.run_h_g001_001_sweep_veto:FilteringSpineSource.entries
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FilteringSpineSource.entries -> _NamedSpineHypothesis.detect [i] -> _metrics_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_g001_001_sweep_veto:FilteringSpineSource.entries  (scripts/research/run_h_g001_001_sweep_veto.py:90-96)
   90|     def entries(self, instrument: str) -> dict[int, SpineEntry]:
   91|         if instrument not in self._cache:
   92|             raw = self._base.entries(instrument)
   93|             self._cache[instrument] = {
   94|                 i: e for i, e in raw.items() if i in self._keep
   95|             }
   96|         return self._cache[instrument]

### scripts.research.run_h_g001_001_sweep_veto:_metrics_dict  (scripts/research/run_h_g001_001_sweep_veto.py:163-183)
  163| def _metrics_dict(report, months: float) -> dict[str, Any]:
  164|     n = int(report.n)
  165|     tpm = n / months if months > 0 else 0.0
  166|     return {
  167|         "n": n,
  168|         "wins": int(report.wins),
  169|         "losses": int(report.losses),
  170|         "win_rate": float(report.win_rate),
  171|         "profit_factor": (
  172|             float(report.profit_factor)
  173|             if report.profit_factor != float("inf")
  174|             else None
  175|         ),
  176|         "profit_factor_raw": report.profit_factor,
  177|         "expectancy_rr": float(report.expectancy_rr),
  178|         "max_drawdown_rr": float(report.max_drawdown_rr),
  179|         "trades_per_month": round(tpm, 4),
  180|         "mfe_p50": float(report.mfe_p50),
  181|         "mae_p50": float(report.mae_p50),
  182|         "continuation_prob": float(report.continuation_prob),
  183|     }
TRIVIAL (omitted, <= 4 lines): _NamedSpineHypothesis.detect

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.entries[4]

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


============================== PACKET D-0549 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0549 (tier D) - root scripts.research.run_h_msip_002:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _is_target -> estimand_e1 [i] -> _design_matrix -> _logistic_irls -> estimand_e2 [i] -> classify [i] -> _git_meta [i] -> _sha256_file [i]
- Called from: scripts.research.run_h_msip_002:estimand_e0, scripts.research.run_h_msip_002:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_msip_002:estimand_e1  (scripts/research/run_h_msip_002.py:383-534)
  383| def estimand_e1(bars: list[h017.BarRec]) -> dict[str, Any]:
  384|     """Overlap-weighted: all occupancy P-BOS=+1 vs RANGE, covariates session/vol/trend only."""
  385|     treat = [b for b in bars if _is_target(b) and _covars(b) is not None]
  386|     control = [
  387|         b
  388|         for b in bars
  389|         if b.crt_state == "RANGE" and b.r8 is not None and _covars(b) is not None
  390|     ]
  391|     n_t0, n_c0 = len(treat), len(control)
  392|     if n_t0 < MIN_N or n_c0 < MIN_N:
  393|         return {
  394|             "id": "E1",
  395|             "support": "INSUFFICIENT",
  396|             "n_treatment_raw": n_t0,
  397|             "n_control_raw": n_c0,
  398|             "severe_overlap_violation": True,
  399|         }
  400| 
  401|     y_t = np.array([b.r8 for b in treat], dtype=float)
  402|     y_c = np.array([b.r8 for b in control], dtype=float)
  403|     cov_t = [_covars(b) for b in treat]
  404|     cov_c = [_covars(b) for b in control]
  405|     folds_t = np.array([b.fold for b in treat], dtype=int)
  406| 
  407|     # Fit propensity on pooled sample: T=1 treatment, T=0 RANGE
  408|     all_cov = cov_t + cov_c
  409|     X, _, _, _ = _design_matrix(all_cov)  # type: ignore
  410|     y_bin = np.concatenate([np.ones(n_t0), np.zeros(n_c0)])
  411|     beta = _logistic_irls(X, y_bin)
  412|     eta = np.clip(X @ beta, -20, 20)
  413|     ps = 1.0 / (1.0 + np.exp(-eta))
  414|     ps_t = ps[:n_t0]
  415|     ps_c = ps[n_t0:]
  416| 
  417|     a = COMMON_SUPPORT_ALPHA
  418|     # common support on pooled
  419|     in_cs_t = (ps_t >= a) & (ps_t <= 1 - a)
  420|     in_cs_c = (ps_c >= a) & (ps_c <= 1 - a)
  421|     retained_frac = float(in_cs_t.mean())
  422|     severe_overlap = retained_frac < MIN_TREATMENT_RETAINED
  423| 
  424|     # stabilized IPTW: w_t = p_bar / ps, w_c = (1-p_bar)/(1-ps)
  425|     p_bar = float(y_bin.mean())
  426|     w_t = np.where(in_cs_t, p_bar / np.clip(ps_t, 1e-6, 1 - 1e-6), 0.0)
  427|     w_c = np.where(in_cs_c, (1 - p_bar) / np.clip(1 - ps_c, 1e-6, 1 - 1e-6), 0.0)
  428|     # no extra clipping beyond common-support zeroing (protocol: no unspec clipping)
  429| 
  430|     def wmean(y, w):
  431|         sw = w.sum()
  432|         if sw <= 0:
  433|             return float("nan")
  434|         return float((y * w).sum() / sw)
  435| 
  436|     def ess(w):
  437|         s = w.sum()
  438|         if s <= 0:
  439|             return 0.0
  440|         return float((s * s) / (w * w).sum())
  441| 
  442|     delta = wmean(y_t, w_t) - wmean(y_c, w_c)
  443|     ess_t, ess_c = ess(w_t), ess(w_c)
  444|     support_ok = ess_t >= MIN_N and ess_c >= MIN_N and not severe_overlap
  445| 
  446|     # held-out: recompute weights frozen; restrict treatment fold==3
  447|     mask_h = folds_t == HELD_OUT_FOLD
  448|     if mask_h.sum() >= 10 and (~mask_h).sum() >= 10:
  449|         # use same ps; subset
  450|         d_hold = wmean(y_t[mask_h], w_t[mask_h]) - wmean(y_c, w_c)
  451|     else:
  452|         d_hold = None
  453| 
  454|     # balance before/after: SMD of session levels among T vs C with weights
  455|     def balance(weights_t, weights_c):
  456|         out = {}
  457|         for j, name in enumerate(("session", "vol", "trend")):
  458|             levels = sorted({c[j] for c in all_cov})
  459|             for lev in levels:
  460|                 ind_t = np.array([c[j] == lev for c in cov_t], dtype=float)
  461|                 ind_c = np.array([c[j] == lev for c in cov_c], dtype=float)
  462|                 p1 = wmean(ind_t, weights_t) if weights_t.sum() > 0 else float(ind_t.mean())
  463|                 p0 = wmean(ind_c, weights_c) if weights_c.sum() > 0 else float(ind_c.mean())
  464|                 out[f"{name}={lev}"] = {
  465|                     "p_t": p1,
  466|                     "p_c": p0,
  467|                     "smd": _smd_binary_or_cat(p1, p0),
  468|                 }
  469|         return out
  470| 
  471|     w_t_unit = np.ones(n_t0)
  472|     w_c_unit = np.ones(n_c0)
  473|     bal_before = balance(w_t_unit, w_c_unit)
  474|     bal_after = balance(w_t, w_c)
  475| 
  476|     # permutation: shuffle treatment outcomes under fixed weights
  477|     rng = np.random.default_rng(PERM_SEED)
  478|     real = delta
  479|     nulls = np.empty(N_PERM)
  480|     for i in range(N_PERM):
  481|         yt_p = rng.permutation(y_t)
  482|         nulls[i] = wmean(yt_p, w_t) - wmean(y_c, w_c)
  483|     p_perm = float((np.abs(nulls) >= abs(real)).mean()) if not math.isnan(real) else 1.0
  484| 
  485|     return {
  486|         "id": "E1",
  487|         "name": "overlap_weighted_broader_treatment",
  488|         "estimand_definition": (
  489|             "E[R8|occupancy,P-BOS=+1] - E[R8|RANGE] with stabilized IPTW on "
  490|             "session×vol×trend; common support ps in [α,1-α], α=0.05; no extra weight clip"
  491|         ),
  492|         "common_support_alpha": COMMON_SUPPORT_ALPHA,
  493|         "covariates_only": ["session", "volatility_regime", "trend_bias"],
  494|         "n_treatment_raw": n_t0,
  495|         "n_control_raw": n_c0,
  496|         "n_treatment_cs": int(in_cs_t.sum()),
  497|         "n_control_cs": int(in_cs_c.sum()),
  498|         "treatment_retained_fraction": retained_frac,
  499|         "severe_overlap_violation": severe_overlap,
  500|         "propensity": {
  501|             "mean_t": float(ps_t.mean()),
  502|             "mean_c": float(ps_c.mean()),
  503|             "min_t": float(ps_t.min()),
  504|             "max_t": float(ps_t.max()),
  505|         },
  506|         "weights": {
  507|             "mean_t": float(w_t[w_t > 0].mean()) if (w_t > 0).any() else None,
  508|             "max_t": float(w_t.max()),
  509|             "max_c": float(w_c.max()),
  510|             "ess_treatment": ess_t,
  511|             "ess_control": ess_c,
  512|         },
  513|         "balance_before_weighting": bal_before,
  514|         "balance_after_weighting": bal_after,
  515|         "delta": float(delta) if not math.isnan(delta) else None,
  516|         "direction": (
  517|             "negative" if isinstance(delta, float) and delta < 0 else (
  518|                 "positive" if isinstance(delta, float) and delta > 0 else None
  519|             )
  520|         ),
  521|         "held_out_delta": d_hold,
  522|         "held_out_direction": (
  523|             "negative" if d_hold is not None and d_hold < 0 else (
  524|                 "positive" if d_hold is not None and d_hold > 0 else None
  525|             )
  526|         ),
  527|         "held_out_direction_matches": (
  528|             d_hold is not None
  529|             and not math.isnan(delta)
  530|             and ((d_hold < 0 and delta < 0) or (d_hold > 0 and delta > 0))
  531|         ),
  532|         "p_perm": p_perm,
  533|         "support": "OK" if support_ok else "INSUFFICIENT",
  534|     }

### scripts.research.run_h_msip_002:_design_matrix  (scripts/research/run_h_msip_002.py:340-356)
  340| def _design_matrix(covars: list[tuple[int, int, int]]) -> np.ndarray:
  341|     """One-hot for session, vol, trend (levels observed)."""
  342|     sessions = sorted({c[0] for c in covars})
  343|     vols = sorted({c[1] for c in covars})
  344|     trends = sorted({c[2] for c in covars})
  345|     rows = []
  346|     for s, v, t in covars:
  347|         row = []
  348|         for ss in sessions[:-1]:
  349|             row.append(1.0 if s == ss else 0.0)
  350|         for vv in vols[:-1]:
  351|             row.append(1.0 if v == vv else 0.0)
  352|         for tt in trends[:-1]:
  353|             row.append(1.0 if t == tt else 0.0)
  354|         row.append(1.0)  # intercept
  355|         rows.append(row)
  356|     return np.asarray(rows, dtype=float), sessions, vols, trends

### scripts.research.run_h_msip_002:_logistic_irls  (scripts/research/run_h_msip_002.py:359-380)
  359| def _logistic_irls(X: np.ndarray, y: np.ndarray, max_iter: int = 50) -> np.ndarray:
  360|     """Simple logistic regression via IRLS; returns coefficients."""
  361|     n, p = X.shape
  362|     beta = np.zeros(p)
  363|     for _ in range(max_iter):
  364|         eta = X @ beta
  365|         eta = np.clip(eta, -20, 20)
  366|         mu = 1.0 / (1.0 + np.exp(-eta))
  367|         w = mu * (1 - mu)
  368|         w = np.clip(w, 1e-6, None)
  369|         z = eta + (y - mu) / w
  370|         # weighted least squares
  371|         WX = X * w[:, None]
  372|         try:
  373|             beta_new = np.linalg.solve(X.T @ WX, X.T @ (w * z))
  374|         except np.linalg.LinAlgError:
  375|             beta_new = np.linalg.lstsq(X.T @ WX, X.T @ (w * z), rcond=None)[0]
  376|         if np.max(np.abs(beta_new - beta)) < 1e-8:
  377|             beta = beta_new
  378|             break
  379|         beta = beta_new
  380|     return beta

### scripts.research.run_h_msip_002:estimand_e2  (scripts/research/run_h_msip_002.py:537-688)
  537| def estimand_e2(bars: list[h017.BarRec]) -> dict[str, Any]:
  538|     """Time-blocked stratified: within session×vol×trend×calendar_fold."""
  539|     treat = [b for b in bars if _is_target(b) and _covars(b) is not None]
  540|     control = [
  541|         b
  542|         for b in bars
  543|         if b.crt_state == "RANGE" and b.r8 is not None and _covars(b) is not None
  544|     ]
  545| 
  546|     # group by (session, vol, trend, fold)
  547|     t_groups: dict[tuple, list[float]] = defaultdict(list)
  548|     c_groups: dict[tuple, list[float]] = defaultdict(list)
  549|     for b in treat:
  550|         cv = _covars(b)
  551|         assert cv is not None
  552|         key = (cv[0], cv[1], cv[2], int(b.fold))
  553|         t_groups[key].append(b.r8)  # type: ignore
  554|     for b in control:
  555|         cv = _covars(b)
  556|         assert cv is not None
  557|         key = (cv[0], cv[1], cv[2], int(b.fold))
  558|         c_groups[key].append(b.r8)  # type: ignore
  559| 
  560|     strata = []
  561|     unsupported = []
  562|     for key in sorted(set(t_groups) | set(c_groups)):
  563|         yt = t_groups.get(key, [])
  564|         yc = c_groups.get(key, [])
  565|         n_t, n_c = len(yt), len(yc)
  566|         if n_t < MIN_STRATUM or n_c < MIN_STRATUM:
  567|             unsupported.append(
  568|                 {
  569|                     "stratum": {
  570|                         "session": key[0],
  571|                         "vol": key[1],
  572|                         "trend": key[2],
  573|                         "fold": key[3],
  574|                     },
  575|                     "n_treatment": n_t,
  576|                     "n_control": n_c,
  577|                 }
  578|             )
  579|             continue
  580|         yt_a = np.asarray(yt, dtype=float)
  581|         yc_a = np.asarray(yc, dtype=float)
  582|         d = float(yt_a.mean() - yc_a.mean())
  583|         var = yt_a.var(ddof=1) / n_t + yc_a.var(ddof=1) / n_c
  584|         strata.append(
  585|             {
  586|                 "stratum": {
  587|                     "session": key[0],
  588|                     "vol": key[1],
  589|                     "trend": key[2],
  590|                     "fold": key[3],
  591|                 },
  592|                 "n_treatment": n_t,
  593|                 "n_control": n_c,
  594|                 "delta": d,
  595|                 "var": float(var) if var > 0 else 1e-12,
  596|             }
  597|         )
  598| 
  599|     if not strata:
  600|         return {
  601|             "id": "E2",
  602|             "support": "INSUFFICIENT",
  603|             "n_supported_strata": 0,
  604|             "unsupported_strata_count": len(unsupported),
  605|             "unsupported_strata": unsupported[:50],
  606|         }
  607| 
  608|     # sample-size weighted
  609|     w_n = np.array([s["n_treatment"] + s["n_control"] for s in strata], dtype=float)
  610|     d_a = np.array([s["delta"] for s in strata], dtype=float)
  611|     delta_ss = float((d_a * w_n).sum() / w_n.sum())
  612|     # inverse-variance
  613|     w_iv = np.array([1.0 / s["var"] for s in strata], dtype=float)
  614|     delta_iv = float((d_a * w_iv).sum() / w_iv.sum())
  615|     # primary aggregate pre-registered both; decision uses sample-size weighted as primary
  616|     # (document both); held-out = fold 3 strata only
  617|     hold = [s for s in strata if s["stratum"]["fold"] == HELD_OUT_FOLD]
  618|     if hold:
  619|         wn = np.array([s["n_treatment"] + s["n_control"] for s in hold], dtype=float)
  620|         da = np.array([s["delta"] for s in hold], dtype=float)
  621|         d_hold = float((da * wn).sum() / wn.sum())
  622|     else:
  623|         d_hold = None
  624| 
  625|     fold_est = []
  626|     for f in range(4):
  627|         fs = [s for s in strata if s["stratum"]["fold"] == f]
  628|         if not fs:
  629|             fold_est.append(None)
  630|             continue
  631|         wn = np.array([s["n_treatment"] + s["n_control"] for s in fs], dtype=float)
  632|         da = np.array([s["delta"] for s in fs], dtype=float)
  633|         fold_est.append(float((da * wn).sum() / wn.sum()))
  634| 
  635|     # counts by fold
  636|     fold_counts = {}
  637|     for f in range(4):
  638|         nt = sum(s["n_treatment"] for s in strata if s["stratum"]["fold"] == f)
  639|         nc = sum(s["n_control"] for s in strata if s["stratum"]["fold"] == f)
  640|         fold_counts[str(f)] = {"n_treatment": nt, "n_control": nc}
  641| 
  642|     n_t_tot = sum(s["n_treatment"] for s in strata)
  643|     n_c_tot = sum(s["n_control"] for s in strata)
  644|     support_ok = n_t_tot >= MIN_N and n_c_tot >= MIN_N and len(strata) >= 1
  645| 
  646|     # permutation: shuffle treatment outcomes globally then re-stratum? 
  647|     # Approximate: permute signs of stratum deltas weighted
  648|     rng = np.random.default_rng(PERM_SEED)
  649|     real = delta_ss
  650|     nulls = np.empty(N_PERM)
  651|     for i in range(N_PERM):
  652|         signs = rng.choice([-1.0, 1.0], size=len(d_a))
  653|         nulls[i] = float((d_a * signs * w_n).sum() / w_n.sum())
  654|     p_perm = float((np.abs(nulls) >= abs(real)).mean())
  655| 
  656|     return {
  657|         "id": "E2",
  658|         "name": "time_blocked_stratified",
  659|         "time_block_definition": "fold 0..3 = four contiguous equal-count eligible-bar folds (H-017)",
  660|         "stratum_definition": "session × volatility_regime × trend_bias × calendar_fold",
  661|         "min_n_per_stratum_arm": MIN_STRATUM,
  662|         "n_supported_strata": len(strata),
  663|         "unsupported_strata_count": len(unsupported),
  664|         "unsupported_strata_sample": unsupported[:30],
  665|         "fold_counts": fold_counts,
  666|         "aggregation": {
  667|             "sample_size_weighted_delta": delta_ss,
  668|             "inverse_variance_weighted_delta": delta_iv,
  669|             "primary_for_decision": "sample_size_weighted_delta",
  670|         },
  671|         "delta": delta_ss,
  672|         "direction": "negative" if delta_ss < 0 else ("positive" if delta_ss > 0 else "zero"),
  673|         "fold_estimates": fold_est,
  674|         "held_out_delta": d_hold,
  675|         "held_out_direction": (
  676|             "negative" if d_hold is not None and d_hold < 0 else (
  677|                 "positive" if d_hold is not None and d_hold > 0 else None
  678|             )
  679|         ),
  680|         "held_out_direction_matches": (
  681|             d_hold is not None and ((d_hold < 0 and delta_ss < 0) or (d_hold > 0 and delta_ss > 0))
  682|         ),
  683|         "n_treatment_supported": n_t_tot,
  684|         "n_control_supported": n_c_tot,
  685|         "p_perm": p_perm,
  686|         "support": "OK" if support_ok else "INSUFFICIENT",
  687|         "strata_table": strata,
  688|     }

### scripts.research.run_h_msip_002:classify  (scripts/research/run_h_msip_002.py:691-736)
  691| def classify(e0: dict, e1: dict, e2: dict, composition: dict) -> str:
  692|     if not e0.get("reproduces_h017"):
  693|         return "PROTOCOL_FAILURE"
  694|     if e0.get("support") != "OK":
  695|         return "PROTOCOL_FAILURE"
  696| 
  697|     # severe overlap on E1 cannot be erased by favorable result
  698|     e1_severe = bool(e1.get("severe_overlap_violation"))
  699|     e1_ok = e1.get("support") == "OK" and not e1_severe
  700|     e2_ok = e2.get("support") == "OK"
  701| 
  702|     if not e1_ok and not e2_ok:
  703|         return "INCONCLUSIVE"
  704|     if e1.get("support") != "OK" and e1_severe:
  705|         # E1 unusable; if E2 also insufficient → inconclusive; if E2 only...
  706|         if not e2_ok:
  707|             return "INCONCLUSIVE"
  708| 
  709|     def dir_neg(d: dict) -> bool:
  710|         return d.get("direction") == "negative"
  711| 
  712|     def hold_ok(d: dict) -> bool:
  713|         return bool(d.get("held_out_direction_matches"))
  714| 
  715|     e0_neg = dir_neg(e0) and hold_ok(e0)
  716|     # E1: if severe overlap, does not count toward ROBUST
  717|     e1_survives = e1_ok and dir_neg(e1) and hold_ok(e1)
  718|     e2_survives = e2_ok and dir_neg(e2) and hold_ok(e2)
  719| 
  720|     if e0_neg and e1_survives and e2_survives and not e1_severe:
  721|         return "ROBUST"
  722| 
  723|     # MATCHING_DEPENDENT: E0 preserves direction but broader estimands lose/reverse
  724|     e1_fails = (not e1_ok) or (e1_ok and not dir_neg(e1)) or e1_severe
  725|     e2_fails = (not e2_ok) or (e2_ok and not dir_neg(e2))
  726|     if e0_neg and (e1_fails or e2_fails):
  727|         # if both broader fail or reverse while E0 holds
  728|         if (e1_fails and e2_fails) or (
  729|             e1_ok and not dir_neg(e1)
  730|         ) or (e2_ok and not dir_neg(e2)):
  731|             return "MATCHING_DEPENDENT"
  732| 
  733|     if not e1_ok or not e2_ok:
  734|         return "INCONCLUSIVE"
  735| 
  736|     return "INCONCLUSIVE"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.run_h_msip_002:_bos  scripts/research/run_h_msip_002.py:72  `def _bos(b: h017.BarRec) -> int | None:`
- scripts.research.run_h_msip_002:_covars  scripts/research/run_h_msip_002.py:82  `def _covars(b: h017.BarRec) -> tuple[int, int, int] | None:`  - session, vol_regime, trend_bias from block (same matching covariates).
- scripts.research.run_h_msip_002:_smd_binary_or_cat  scripts/research/run_h_msip_002.py:113  `def _smd_binary_or_cat(p1: float, p0: float) -> float:`  - SMD for proportions.
TRIVIAL (omitted, <= 4 lines): _is_target, _git_meta, _sha256_file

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


============================== PACKET D-0552 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0552 (tier D) - root scripts.research.run_xau_metals_protocol_v1:FixedUsdCostAdapter.net_rr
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FixedUsdCostAdapter.net_rr -> FixedUsdCostAdapter.cost_r
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_xau_metals_protocol_v1:FixedUsdCostAdapter.cost_r  (scripts/research/run_xau_metals_protocol_v1.py:73-78)
   73|     def cost_r(self, entry: float, risk_distance: float) -> float:
   74|         if risk_distance <= 0:
   75|             raise ValueError(
   76|                 f"FixedUsdCostAdapter.cost_r: non-positive risk_distance ({risk_distance})"
   77|             )
   78|         return float(self.usd_round_trip) / float(risk_distance)
TRIVIAL (omitted, <= 4 lines): FixedUsdCostAdapter.net_rr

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


============================== PACKET D-0560 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0560 (tier D) - root scripts.research.smc_visual_verification:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): check_fvg_unfilled -> check_zone_is_a_real_candle_range [i] -> note_mitigation_not_auditable [i] -> check_pdh_pdl [i] -> render [i] -> Frame.price_visible [i]
- Called from: scripts.research.smc_visual_verification:main, tools.tv_forensic.annotate:draw_events
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### scripts.research.smc_visual_verification:check_fvg_unfilled  (scripts/research/smc_visual_verification.py:306-337)
  306| def check_fvg_unfilled(row: dict, zone: Zone) -> Check:
  307|     """An active FVG must be unfilled — checked over the detector's OWN documented
  308|     mitigation window, recomputed here from raw bars.
  309| 
  310|     CORRECTED (2026-08-17, pre-registration ritual): the first version of this
  311|     check asserted simply "the current bar must not overlap the zone" and failed
  312|     197 times across every shot. That was a defect in the CHECK, not in the code.
  313|     `find_active_fvg` documents that the gap-closing candle (`i+1`) does NOT fill
  314|     the gap and scans `bars[formed_pos+2:]`; `find_active_order_block` likewise
  315|     measures mitigation from the confirming BREAK candle, not the origin, because
  316|     "the break candle itself almost always geometrically overlaps the origin's
  317|     range." A naive current-bar overlap test contradicts both contracts and
  318|     measures a rule neither detector claims to follow. Reporting those 197 as
  319|     defects would have been an overclaim against explicitly documented behaviour
  320|     (CLAUDE.md 6.8: rule out an incomplete contract before concluding "defect").
  321| 
  322|     This form is still independent — the fill window is recomputed from raw bars
  323|     rather than by re-calling the detector — but it now tests the contract that
  324|     actually exists.
  325|     """
  326|     bars = row["window"]
  327|     pos = next((p for p, b in enumerate(bars) if b.index == zone.formed_at_index), None)
  328|     if pos is None:
  329|         return Check("fvg_distance", row["timestamp"], "unfilled", False,
  330|                      "formation candle not in window")
  331|     later = bars[pos + 2:]
  332|     filler = next((b for b in later if is_mitigated(zone, b)), None)
  333|     ok = filler is None
  334|     return Check("fvg_distance", row["timestamp"], "unfilled", ok,
  335|                  f"zone [{zone.low}, {zone.high}] over {len(later)} post-formation bars"
  336|                  + ("" if ok else
  337|                     f"  FILLED at {filler.timestamp:%Y-%m-%d %H:%M} but reported active"))

### scripts.research.smc_visual_verification:check_zone_is_a_real_candle_range  (scripts/research/smc_visual_verification.py:263-296)
  263| def check_zone_is_a_real_candle_range(feature: str, row: dict, zone: Zone) -> Check:
  264|     """Order-block / breaker / mitigation zones are candle-derived: the zone's
  265|     edges must coincide with an actual bar's geometry at its formation index.
  266| 
  267|     WHICH geometry differs by family, and that difference is documented, not
  268|     incidental. Order blocks and breakers use the origin candle's full RANGE
  269|     (high/low). A mitigation block is explicitly "the body-only inner zone of the
  270|     most recent OB origin" (`features/smc/mitigation.py:26`) — `max(open, close)`
  271|     / `min(open, close)`.
  272| 
  273|     CORRECTED (2026-08-17): this check originally asserted high/low for all three
  274|     and produced 66 `origin_candle` failures, every one of them on
  275|     `mitigation_block_distance` and none on the other two — the signature of a
  276|     wrong expectation, not a wrong implementation. The zone always sat strictly
  277|     INSIDE the bar range, which is what a body is. Second overclaim caught by the
  278|     same discipline as the first; both are recorded rather than quietly amended.
  279|     """
  280|     bars = row["window"]
  281|     origin = next((b for b in bars if b.index == zone.formed_at_index), None)
  282|     if origin is None:
  283|         return Check(feature, row["timestamp"], "origin_candle", False,
  284|                      f"formation index {zone.formed_at_index} not in window")
  285| 
  286|     if feature == "mitigation_block_distance":
  287|         want_hi, want_lo = max(origin.open, origin.close), min(origin.open, origin.close)
  288|         what = "origin BODY"
  289|     else:
  290|         want_hi, want_lo = origin.high, origin.low
  291|         what = "origin RANGE"
  292| 
  293|     ok = abs(zone.high - want_hi) < 1e-9 and abs(zone.low - want_lo) < 1e-9
  294|     return Check(feature, row["timestamp"], "origin_candle", ok,
  295|                  f"zone [{zone.low}, {zone.high}] vs {what} [{want_lo}, {want_hi}] "
  296|                  f"@ {origin.timestamp:%Y-%m-%d %H:%M}" + ("" if ok else "  MISMATCH"))

### scripts.research.smc_visual_verification:note_mitigation_not_auditable  (scripts/research/smc_visual_verification.py:340-354)
  340| def note_mitigation_not_auditable(feature: str, row: dict, zone: Zone) -> Check:
  341|     """Recorded, not silently skipped (the D-1 failure class).
  342| 
  343|     For order-block / breaker / mitigation zones the mitigation window starts at
  344|     the CONFIRMING BREAK candle, and `Zone` exposes only `formed_at_index` (the
  345|     origin) — not the break index. So an INDEPENDENT mitigation audit is not
  346|     constructible without reimplementing `_find_break_events`, which is exactly
  347|     the duplicate-geometry the repo's doctrine forbids. This is a contract gap in
  348|     `Zone`'s surface, not evidence either way about the detector, and it is
  349|     reported as such rather than being quietly dropped from the check list.
  350|     """
  351|     return Check(feature, row["timestamp"], "mitigation_audit_unavailable", True,
  352|                  "SKIPPED-BY-CONTRACT: Zone exposes formed_at_index (origin) but not the "
  353|                  "confirming break index, so mitigation state cannot be audited "
  354|                  "independently without duplicating _find_break_events")

### scripts.research.smc_visual_verification:check_pdh_pdl  (scripts/research/smc_visual_verification.py:357-378)
  357| def check_pdh_pdl(row: dict, df: pd.DataFrame) -> list[Check]:
  358|     """PDH/PDL must equal the PRIOR calendar day's true high/low — recomputed by
  359|     grouping raw rows on the broker date, deliberately WITHOUT going through
  360|     `ParentCandleBuilder`, so the check is independent of the thing it checks."""
  361|     hist = row["d1_history"]
  362|     if not hist:
  363|         return []
  364|     parent = hist[-1]
  365|     day = parent.timestamp.strftime("%Y-%m-%d")
  366|     same = df[df["timestamp"].dt.strftime("%Y-%m-%d") == day]
  367|     if same.empty:
  368|         return [Check("pdh_distance", row["timestamp"], "prior_day_levels", False,
  369|                       f"no raw rows for D1 parent day {day}")]
  370|     hi, lo = float(same["high"].max()), float(same["low"].min())
  371|     ok_h = abs(parent.high - hi) < 1e-9
  372|     ok_l = abs(parent.low - lo) < 1e-9
  373|     return [
  374|         Check("pdh_distance", row["timestamp"], "prior_day_levels", ok_h,
  375|               f"D1 parent {day} high {parent.high} vs raw-row max {hi}"),
  376|         Check("pdl_distance", row["timestamp"], "prior_day_levels", ok_l,
  377|               f"D1 parent {day} low {parent.low} vs raw-row min {lo}"),
  378|     ]

### scripts.research.smc_visual_verification:render  (scripts/research/smc_visual_verification.py:431-482)
  431| def render(shot_stem: str, sidecar: dict, marks: list[dict]) -> Path | None:
  432|     """Draw the zones onto the shot PNG. Reuses annotate.py's Frame/dash_h/font
  433|     so pixel geometry comes from the sidecar's own calibration, never remeasured."""
  434|     try:
  435|         from PIL import Image, ImageDraw
  436|     except ImportError:
  437|         print("  (Pillow absent — skipping render)")
  438|         return None
  439|     import annotate as an
  440| 
  441|     png = SHOTS_DIR / f"{shot_stem}.png"
  442|     if not png.exists():
  443|         return None
  444|     img = Image.open(png).convert("RGB")
  445|     d = ImageDraw.Draw(img)
  446|     fr = an.Frame(sidecar)
  447|     f_small = an.font(14)
  448|     f_bold = an.font(15, bold=True)
  449| 
  450|     drawn = 0
  451|     for m in marks:
  452|         colour = ZONE_COLOURS[m["kind"]]
  453|         for edge in ("low", "high"):
  454|             price = m[edge]
  455|             if not fr.price_visible(price):
  456|                 continue
  457|             y = fr.y_of(price)
  458|             an.dash_h(d, fr.left, fr.right, y, colour, w=2)
  459|             drawn += 1
  460|         if fr.price_visible(m["high"]):
  461|             label = f"{m['kind']} @ {m['timestamp'][5:16]}"
  462|             y = fr.y_of(m["high"])
  463|             d.text((fr.left + 6, y - 17), label, fill=colour, font=f_bold)
  464| 
  465|     if not drawn:
  466|         return None
  467|     # Bottom-left: TradingView paints its own symbol/OHLC overlay across the top
  468|     # of the plot, and a legend at fr.top lands right on top of it.
  469|     legend_h = 18 + len(ZONE_COLOURS) * 16
  470|     legend_y = fr.bottom - legend_h - 10
  471|     d.rectangle(
  472|         [fr.left + 2, legend_y - 4, fr.left + 190, legend_y + legend_h + 2],
  473|         fill=(255, 255, 255), outline=(180, 180, 180),
  474|     )
  475|     d.text((fr.left + 6, legend_y), "SMC zone verification (edges dashed)",
  476|            fill=(20, 20, 20), font=f_bold)
  477|     for i, (kind, colour) in enumerate(ZONE_COLOURS.items()):
  478|         d.text((fr.left + 6, legend_y + 18 + i * 16), f"— {kind}", fill=colour, font=f_small)
  479| 
  480|     out = SHOTS_DIR / f"{shot_stem}_SMC_ANNOTATED.png"
  481|     img.save(out)
  482|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.smc._geometry:is_mitigated  src/features/smc/_geometry.py:118  `def is_mitigated(zone: Zone, candle: "Candle") -> bool:`  - A zone is mitigated once price has traded back INTO it (any overlap), regardless of
- data_ingestion.corpus_store:AdmittedCorpus.text  src/data_ingestion/corpus_store.py:599  `def text(self) -> str:`
TRIVIAL (omitted, <= 4 lines): Frame.price_visible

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


============================== PACKET D-0577 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0577 (tier D) - root scripts.research.validate_crt_state_resolver:run_parquet_test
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_parquet_test -> run_data_test
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.validate_crt_state_resolver:run_data_test  (scripts/research/validate_crt_state_resolver.py:524-538)
  524| def run_data_test(
  525|     resolver: CRTStateResolver,
  526|     data_path: str,
  527|     reference: dict[str, int] | None = None,
  528| ) -> dict[str, Any]:
  529|     """Run the resolver on real data (OHLCV CSV / Parquet / JSONL)."""
  530|     thr = resolver._config.get("thresholds", {})
  531|     feature_vectors, label = load_feature_vectors(
  532|         data_path,
  533|         rsi_overbought=float(thr.get("rsi_overbought", 70)),
  534|         rsi_oversold=float(thr.get("rsi_oversold", 30)),
  535|     )
  536|     report = validate_resolver(resolver, feature_vectors, label)
  537|     print_report(report, reference or REFERENCE_COUNTS)
  538|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.validate_crt_state_resolver:load_feature_vectors  scripts/research/validate_crt_state_resolver.py:468  `def load_feature_vectors(`  - Load feature vectors from CSV/Parquet/JSONL.
- scripts.research.validate_crt_state_resolver:validate_resolver  scripts/research/validate_crt_state_resolver.py:272  `def validate_resolver(`  - Run the resolver on a sequence of feature vectors and report results.
- scripts.research.validate_crt_state_resolver:print_report  scripts/research/validate_crt_state_resolver.py:301  `def print_report(report: dict[str, Any], reference: dict[str, int] | None = None) -> None:`  - Print a formatted validation report.
TRIVIAL (omitted, <= 4 lines): run_parquet_test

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


============================== PACKET D-0583 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0583 (tier D) - root scripts.research.visual_state_sample:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): verify_config_consistency -> load_csv_rows [i] -> select_items [i] -> _range_percentile -> engine_to_visual -> _make_item_id -> _count_key -> load_sidecars [i]
- Called from: scripts.research.visual_state_sample:run

CODE (only these functions are under review; STUBS are context only)
### scripts.research.visual_state_sample:verify_config_consistency  (scripts/research/visual_state_sample.py:143-194)
  143| def verify_config_consistency(events: list[dict], trace: dict[str, dict]) -> dict:
  144|     """Fail closed if events and trace disagree on state at any shared timestamp.
  145| 
  146|     The known 85-vs-84 sweep delta is a warmup-only SWEEP_DETECTED in the
  147|     trace (no matching STATE_TRANSITION). That is recorded, not a mismatch.
  148|     """
  149|     disagreements: list[dict] = []
  150|     shared = 0
  151|     warmup_only_sweeps = 0
  152|     for ev in events:
  153|         if ev.get("event") != "STATE_TRANSITION":
  154|             continue
  155|         tr = trace.get(ev["_ts"])
  156|         if tr is None:
  157|             disagreements.append({
  158|                 "timestamp": ev["_ts"],
  159|                 "reason": "transition timestamp missing from trace",
  160|                 "event_state": ev.get("state_to"),
  161|             })
  162|             continue
  163|         shared += 1
  164|         sa = (tr.get("crt") or {}).get("state_after")
  165|         if sa != ev.get("state_to"):
  166|             disagreements.append({
  167|                 "timestamp": ev["_ts"],
  168|                 "event_state": ev.get("state_to"),
  169|                 "trace_state": sa,
  170|             })
  171|     trans_ts = {ev["_ts"] for ev in events if ev.get("event") == "STATE_TRANSITION"}
  172|     for ts, tr in trace.items():
  173|         crt = tr.get("crt") or {}
  174|         if crt.get("action") == "SWEEP_DETECTED" and ts not in trans_ts:
  175|             warmup_only_sweeps += 1
  176|             if crt.get("warmup_complete") not in (False, None) and (tr.get("bar_index") or 0) >= 78:
  177|                 disagreements.append({
  178|                     "timestamp": ts,
  179|                     "reason": "trace SWEEP_DETECTED outside warmup with no matching event",
  180|                     "bar_index": tr.get("bar_index"),
  181|                 })
  182|     if disagreements:
  183|         raise SystemExit(
  184|             "config-consistency FAIL: events and trace disagree "
  185|             f"({len(disagreements)}). Re-run "
  186|             "scripts/analysis/xauusd_excel_feature_state_trace.py "
  187|             "--csv data/XAUUSD_M15.csv against the active config; "
  188|             f"do not reconcile by hand. sample={disagreements[:5]}"
  189|         )
  190|     return {
  191|         "shared_transition_timestamps": shared,
  192|         "warmup_only_trace_sweeps": warmup_only_sweeps,
  193|         "disagreements": 0,
  194|     }

### scripts.research.visual_state_sample:load_csv_rows  (scripts/research/visual_state_sample.py:197-206)
  197| def load_csv_rows(path: Path) -> list[dict]:
  198|     rows: list[dict] = []
  199|     with path.open(encoding="utf-8") as fh:
  200|         for i, rec in enumerate(csv.DictReader(fh)):
  201|             rec = {k.lower(): v for k, v in rec.items()}
  202|             rec["_ts"] = _norm_ts(rec.get("timestamp") or rec.get("time"))
  203|             rec["_i"] = i
  204|             rec["_range"] = float(rec["high"]) - float(rec["low"])
  205|             rows.append(rec)
  206|     return rows

### scripts.research.visual_state_sample:select_items  (scripts/research/visual_state_sample.py:220-351)
  220| def select_items(
  221|     events: list[dict],
  222|     trace: dict[str, dict],
  223|     rows: list[dict],
  224|     rng: random.Random,
  225| ) -> tuple[list[dict], dict]:
  226|     by_ts = {r["_ts"]: r for r in rows}
  227|     ranges = [r["_range"] for r in rows]
  228|     transitions = [ev for ev in events if ev.get("event") == "STATE_TRANSITION"]
  229|     positive_ts = {ev["_ts"] for ev in transitions}
  230| 
  231|     positives: list[dict] = []
  232|     skipped_no_direction = 0
  233|     skipped_no_context = 0
  234|     for ev in transitions:
  235|         row = by_ts.get(ev["_ts"])
  236|         if row is None:
  237|             raise SystemExit(
  238|                 f"ground-truth join FAIL: transition {ev['_ts']} has no CSV row "
  239|                 "(timestamp join, never candle_index)"
  240|             )
  241|         if row["_i"] < CONTEXT_BARS - 1:
  242|             skipped_no_context += 1
  243|             continue
  244|         tr = trace.get(ev["_ts"]) or {}
  245|         direction = ev.get("direction") or (tr.get("crt") or {}).get("direction")
  246|         if ev.get("state_to") in ("SWEEP", "DISPLACEMENT") and (
  247|             not direction or str(direction).upper() in ("NONE", "NULL")
  248|         ):
  249|             skipped_no_direction += 1
  250|             continue
  251|         session = (tr.get("features") or {}).get("session")
  252|         rng_pct = _range_percentile(ranges, row["_range"])
  253|         answers = engine_to_visual(ev.get("state_to"), direction)
  254|         ar = (tr.get("crt_inputs") or {}).get("active_range") or {}
  255|         positives.append({
  256|             "role": "positive",
  257|             "timestamp": ev["_ts"],
  258|             "csv_index": row["_i"],
  259|             "engine_state": ev.get("state_to"),
  260|             "engine_from": ev.get("state_from"),
  261|             "direction": None if direction is None else str(direction).upper(),
  262|             "session": session,
  263|             "range_percentile": rng_pct,
  264|             "candle_range": row["_range"],
  265|             "h_ref": ar.get("h_ref"),
  266|             "l_ref": ar.get("l_ref"),
  267|             "answers": answers,
  268|         })
  269| 
  270|     # Controls: action == NONE, matched on session + range percentile.
  271|     candidates: list[dict] = []
  272|     for ts, tr in trace.items():
  273|         crt = tr.get("crt") or {}
  274|         if crt.get("action") != "NONE":
  275|             continue
  276|         if ts in positive_ts:
  277|             continue
  278|         row = by_ts.get(ts)
  279|         if row is None or row["_i"] < CONTEXT_BARS - 1:
  280|             continue
  281|         session = (tr.get("features") or {}).get("session")
  282|         rng_pct = _range_percentile(ranges, row["_range"])
  283|         ar = (tr.get("crt_inputs") or {}).get("active_range") or {}
  284|         candidates.append({
  285|             "role": "control",
  286|             "timestamp": ts,
  287|             "csv_index": row["_i"],
  288|             "engine_state": crt.get("state_after") or "RANGE",
  289|             "engine_from": crt.get("state_before"),
  290|             "direction": None,
  291|             "session": session,
  292|             "range_percentile": rng_pct,
  293|             "candle_range": row["_range"],
  294|             "h_ref": ar.get("h_ref"),
  295|             "l_ref": ar.get("l_ref"),
  296|             "answers": engine_to_visual(None, None),
  297|         })
  298| 
  299|     controls: list[dict] = []
  300|     unused = list(candidates)
  301|     rng.shuffle(unused)
  302|     for pos in positives:
  303|         best_i = None
  304|         best_d = 1e9
  305|         for i, c in enumerate(unused):
  306|             if c["session"] != pos["session"]:
  307|                 continue
  308|             d = abs(c["range_percentile"] - pos["range_percentile"])
  309|             if d < best_d:
  310|                 best_d = d
  311|                 best_i = i
  312|         if best_i is None:
  313|             continue
  314|         pick = unused.pop(best_i)
  315|         pick["matched_to"] = pos["timestamp"]
  316|         pick["match_range_delta"] = best_d
  317|         controls.append(pick)
  318| 
  319|     items = positives + controls
  320|     for it in items:
  321|         it["item_id"] = _make_item_id(rng)
  322|         it["context_start_index"] = int(it["csv_index"] - CONTEXT_BARS + 1)
  323|         it["context_end_index"] = int(it["csv_index"])
  324| 
  325|     # overlaps_prior_item: another selected item's 48-bar window overlaps this one.
  326|     windows = [(it["context_start_index"], it["context_end_index"], it["item_id"]) for it in items]
  327|     for it in items:
  328|         a0, a1 = it["context_start_index"], it["context_end_index"]
  329|         it["overlaps_prior_item"] = any(
  330|             oid != it["item_id"] and not (a1 < b0 or b1 < a0)
  331|             for b0, b1, oid in windows
  332|         )
  333| 
  334|     rng.shuffle(items)
  335|     for i, it in enumerate(items, start=1):
  336|         it["display_position"] = i
  337| 
  338|     pos_pct = [it["range_percentile"] for it in positives]
  339|     ctl_pct = [it["range_percentile"] for it in controls]
  340|     balance = {
  341|         "n_positives": len(positives),
  342|         "n_controls": len(controls),
  343|         "n_control_candidates": len(candidates),
  344|         "skipped_no_context": skipped_no_context,
  345|         "skipped_no_direction": skipped_no_direction,
  346|         "positive_range_pct_mean": (sum(pos_pct) / len(pos_pct)) if pos_pct else None,
  347|         "control_range_pct_mean": (sum(ctl_pct) / len(ctl_pct)) if ctl_pct else None,
  348|         "positive_sessions": _count_key(positives, "session"),
  349|         "control_sessions": _count_key(controls, "session"),
  350|     }
  351|     return items, balance

### scripts.research.visual_state_questions:engine_to_visual  (scripts/research/visual_state_questions.py:69-95)
   69| def engine_to_visual(state_to: str | None, direction: str | None) -> dict[str, str]:
   70|     """Map one engine transition onto the four visual answers.
   71| 
   72|     SWEEP SHORT = spike through a high (Above). SWEEP LONG = spike through a
   73|     low (Below). DISPLACEMENT follows F-074 (LONG = Up, SHORT = Down).
   74|     """
   75|     st = (state_to or "").upper()
   76|     d = (direction or "").upper()
   77|     v1 = "neither"
   78|     v2 = "neither"
   79|     v3 = "no"
   80|     v4 = "no"
   81|     if st == "SWEEP":
   82|         if d == "SHORT":
   83|             v1 = "above"
   84|         elif d == "LONG":
   85|             v1 = "below"
   86|     elif st == "DISPLACEMENT":
   87|         if d == "LONG":
   88|             v2 = "up"
   89|         elif d == "SHORT":
   90|             v2 = "down"
   91|     elif st == "EXPANSION":
   92|         v3 = "yes"
   93|     elif st == "RETEST":
   94|         v4 = "yes"
   95|     return {"v1": v1, "v2": v2, "v3": v3, "v4": v4}

### scripts.research.visual_state_sample:_count_key  (scripts/research/visual_state_sample.py:354-359)
  354| def _count_key(items: list[dict], key: str) -> dict:
  355|     out: dict[str, int] = {}
  356|     for it in items:
  357|         k = str(it.get(key))
  358|         out[k] = out.get(k, 0) + 1
  359|     return out

### scripts.research.visual_state_sample:load_sidecars  (scripts/research/visual_state_sample.py:362-386)
  362| def load_sidecars(shots_dir: Path) -> list[dict]:
  363|     sidecars: list[dict] = []
  364|     for path in sorted(shots_dir.glob("*_m15_legible_*.json")):
  365|         if "ANNOTATED" in path.name or "PRE_" in path.name:
  366|             continue
  367|         doc = json.loads(path.read_text(encoding="utf-8"))
  368|         if doc.get("shot", {}).get("interval") not in ("15", 15, "m15"):
  369|             continue
  370|         png = shots_dir / doc.get("saved", path.with_suffix(".png").name)
  371|         doc["_sidecar_path"] = str(path)
  372|         doc["_png_path"] = str(png)
  373|         sidecars.append(doc)
  374|     if not sidecars:
  375|         # Tests / dry runs may drop synthetic sidecars with any name.
  376|         for path in sorted(shots_dir.glob("*.json")):
  377|             if path.name.startswith("_"):
  378|                 continue
  379|             doc = json.loads(path.read_text(encoding="utf-8"))
  380|             if "bars" not in doc or "plot" not in doc:
  381|                 continue
  382|             png = shots_dir / doc.get("saved", path.with_suffix(".png").name)
  383|             doc["_sidecar_path"] = str(path)
  384|             doc["_png_path"] = str(png)
  385|             sidecars.append(doc)
  386|     return sidecars
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.visual_state_sample:_norm_ts  scripts/research/visual_state_sample.py:74  `def _norm_ts(ts: object) -> str:`
TRIVIAL (omitted, <= 4 lines): _range_percentile, _make_item_id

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


============================== PACKET D-0588 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0588 (tier D) - root scripts.research.xau_1009_h4_next_high_walk:walk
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk -> summarize [i] -> show [i] -> wilson [i] -> ambiguous [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_h4_next_high_walk:walk  (scripts/research/xau_1009_h4_next_high_walk.py:59-76)
   59| def walk(i, side):
   60|     e = c[i]
   61|     stop = l[i] if side == "long" else h[i]
   62|     risk = (e - stop) if side == "long" else (stop - e)
   63|     best, best_k, stopped, stop_k = e, 0, False, None
   64|     for k in range(1, MAX_BARS + 1):
   65|         j = i + k
   66|         if j >= n:
   67|             return None                      # not enough future bars: drop, do not guess
   68|         if (l[j] <= stop) if side == "long" else (h[j] >= stop):
   69|             stopped, stop_k = True, k
   70|             break
   71|         px = h[j] if side == "long" else l[j]
   72|         if (px > best) if side == "long" else (px < best):
   73|             best, best_k = px, k
   74|     gain = (best - e) if side == "long" else (e - best)
   75|     return {"risk": risk, "gain": gain, "R": gain / risk if risk > 0 else np.nan, "peak_k": best_k,
   76|             "stopped": stopped, "stop_k": stop_k}

### scripts.research.xau_1009_h4_next_high_walk:summarize  (scripts/research/xau_1009_h4_next_high_walk.py:87-104)
   87| def summarize(idx, side):
   88|     rs = [rows[side][i] for i in idx if rows[side][i] is not None]
   89|     if not rs:
   90|         return None
   91|     risk = np.array([r["risk"] for r in rs]); gain = np.array([r["gain"] for r in rs])
   92|     R = np.array([r["R"] for r in rs]); peak = np.array([r["peak_k"] for r in rs])
   93|     stopped = np.array([r["stopped"] for r in rs]); stop_k = np.array([r["stop_k"] or 0 for r in rs])
   94|     okR = R[~np.isnan(R)]
   95|     need = (risk + COST)                     # reach 1R AND cover cost
   96|     return {"n": len(rs), "zero_risk": int((risk <= 0).sum()),
   97|             "risk_med": float(np.median(risk)), "gain_med": float(np.median(gain)), "gain_mean": float(gain.mean()),
   98|             "R_med": float(np.median(okR)), "R_p75": float(np.percentile(okR, 75)),
   99|             "hit_1R": float((okR >= 1).mean()), "hit_2R": float((okR >= 2).mean()), "hit_3R": float((okR >= 3).mean()),
  100|             "hit_1R_net": float((gain >= need).mean()),
  101|             "no_progress": float((gain <= 0).mean()),
  102|             "peak_bars_med": float(np.median(peak[gain > 0])) if (gain > 0).any() else None,
  103|             "stopped": float(stopped.mean()),
  104|             "stop_bars_med": float(np.median(stop_k[stopped])) if stopped.any() else None}

### scripts.research.xau_1009_h4_next_high_walk:show  (scripts/research/xau_1009_h4_next_high_walk.py:119-124)
  119| def show(name, s, side):
  120|     if s is None:
  121|         print(f"{name:16s} {side:5s} none"); return
  122|     print(f"{name:16s} {side:5s} n={s['n']:5d} risk${s['risk_med']:6.2f} gain${s['gain_med']:6.2f} R_med={s['R_med']:5.2f} "
  123|           f">=1R {s['hit_1R']:.2f} >=2R {s['hit_2R']:.2f} >=3R {s['hit_3R']:.2f} 1R+cost {s['hit_1R_net']:.2f} "
  124|           f"none {s['no_progress']:.2f} peak@{s['peak_bars_med']} stopped {s['stopped']:.2f} stop@{s['stop_bars_med']}", flush=True)

### scripts.research.xau_1009_h4_next_high_walk:ambiguous  (scripts/research/xau_1009_h4_next_high_walk.py:143-148)
  143| def ambiguous(i, side, r):
  144|     """Stop bar whose own extreme also reached +1R: order inside the bar unknown."""
  145|     if r is None or not r["stopped"] or r["risk"] <= 0:
  146|         return False
  147|     j = i + r["stop_k"]; e = c[i]
  148|     return (h[j] - e >= r["risk"]) if side == "long" else (e - l[j] >= r["risk"])
TRIVIAL (omitted, <= 4 lines): wilson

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


============================== PACKET D-0590 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0590 (tier D) - root scripts.research.xau_1009_pattern_info_test:trade_r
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): trade_r -> two_sided [i] -> eff_n [i] -> bh [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_pattern_info_test:trade_r  (scripts/research/xau_1009_pattern_info_test.py:41-48)
   41| def trade_r(i, sgn):
   42|     a, e = atr[i], c[i]
   43|     for j in range(i + 1, i + ZS.H + 1):
   44|         if (lo[j] <= e - ZS.STOP * a) if sgn > 0 else (hi[j] >= e + ZS.STOP * a):
   45|             return -1.0
   46|         if (hi[j] >= e + ZS.TGT * a) if sgn > 0 else (lo[j] <= e - ZS.TGT * a):
   47|             return ZS.TGT / ZS.STOP
   48|     return sgn * (c[i + ZS.H] - e) / (ZS.STOP * a)

### scripts.research.xau_1009_pattern_info_test:bh  (scripts/research/xau_1009_pattern_info_test.py:113-119)
  113| def bh(ps, alpha=0.05):
  114|     ps = np.asarray(ps); m = len(ps); order = np.argsort(ps)
  115|     thr = alpha * (np.arange(1, m + 1)) / m
  116|     passed = ps[order] <= thr
  117|     kmax = np.max(np.where(passed)[0]) + 1 if passed.any() else 0
  118|     out = np.zeros(m, bool); out[order[:kmax]] = True
  119|     return out
TRIVIAL (omitted, <= 4 lines): two_sided, eff_n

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


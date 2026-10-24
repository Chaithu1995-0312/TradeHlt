EPIC-86 TIER D batch 78 (wave D2): 7 flows, ~1460 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0496 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0496 (tier D) - root scripts.research.momentum_continuation_bnbusdt:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_indicators -> rolling_ema -> percentile_rank -> generate_signals -> compute_outcomes -> compute_statistics -> safe_mean
- Called from: scripts.research.momentum_continuation_bnbusdt:analyze_feature_clusters

CODE (only these functions are under review; STUBS are context only)
### scripts.research.momentum_continuation_bnbusdt:main  (scripts/research/momentum_continuation_bnbusdt.py:962-1046)
  962| def main() -> int:
  963|     print("=" * 72)
  964|     print("BNBUSDT M15 — Momentum Continuation Research")
  965|     print("=" * 72)
  966| 
  967|     # ── Load data ──
  968|     print(f"\nLoading candles from {CANDLES_CSV}...")
  969|     df = pd.read_csv(CANDLES_CSV)
  970|     print(f"Loaded {len(df)} candles")
  971|     print(f"Date range: {df['timestamp'].iloc[0]} to {df['timestamp'].iloc[-1]}")
  972| 
  973|     # ── Compute indicators ──
  974|     print("\nComputing indicators...")
  975|     df = compute_indicators(df)
  976|     print(f"Indicators computed. Columns: {list(df.columns)}")
  977| 
  978|     # ── Generate signals ──
  979|     print("\nGenerating entry signals...")
  980|     signals = generate_signals(df)
  981|     for name, sig_list in signals.items():
  982|         print(f"  {name}: {len(sig_list)} signals")
  983| 
  984|     # ── Compute outcomes ──
  985|     print("\nComputing forward outcomes...")
  986|     all_outcomes = {}
  987|     for name, sig_list in signals.items():
  988|         if len(sig_list) == 0:
  989|             print(f"  {name}: no signals, skipping")
  990|             continue
  991|         outcomes = compute_outcomes(sig_list, df)
  992|         all_outcomes[name] = outcomes
  993|         print(f"  {name}: {len(outcomes)} outcomes computed")
  994| 
  995|     # ── Statistics ──
  996|     print("\nComputing statistics...")
  997|     all_stats = {}
  998|     for name, outcomes in all_outcomes.items():
  999|         all_stats[name] = compute_statistics(outcomes, name)
 1000|         s = all_stats[name]
 1001|         n_t = s.get("n_trades", 0)
 1002|         if n_t > 0:
 1003|             print(f"  {name}: {n_t} trades, WR={s['win_rate_90m']:.1f}%, "
 1004|                   f"AvgRet60m={s.get('avg_return_60m', 'N/A')}")
 1005| 
 1006|     # ── Feature clustering ──
 1007|     print("\nAnalyzing feature clusters...")
 1008|     all_clusters = {}
 1009|     for name, outcomes in all_outcomes.items():
 1010|         all_clusters[name] = analyze_feature_clusters(outcomes, all_stats.get(name, {}))
 1011|         if "warning" not in all_clusters[name]:
 1012|             n_single = len(all_clusters[name].get("single_features", {}))
 1013|             n_clust = len(all_clusters[name].get("top_clusters", []))
 1014|             print(f"  {name}: {n_single} features, {n_clust} clusters")
 1015|         else:
 1016|             print(f"  {name}: {all_clusters[name]['warning']}")
 1017| 
 1018|     # ── Write dataset ──
 1019|     print(f"\nWriting combined dataset...")
 1020|     os.makedirs(OUTPUT_DIR, exist_ok=True)
 1021|     all_rows = []
 1022|     for def_name, outcomes in all_outcomes.items():
 1023|         for o in outcomes:
 1024|             row = {"definition": def_name}
 1025|             row.update(o)
 1026|             all_rows.append(row)
 1027| 
 1028|     if all_rows:
 1029|         dataset_df = pd.DataFrame(all_rows)
 1030|         dataset_df.to_csv(OUTPUT_DATASET, index=False)
 1031|         print(f"  Written: {OUTPUT_DATASET} ({len(all_rows)} rows)")
 1032|     else:
 1033|         print("  No data to write")
 1034| 
 1035|     # ── Generate report ──
 1036|     print(f"\nGenerating report...")
 1037|     os.makedirs(os.path.dirname(OUTPUT_REPORT), exist_ok=True)
 1038|     report = generate_report(all_stats, all_outcomes, all_clusters)
 1039|     with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
 1040|         f.write(report)
 1041|     print(f"  Written: {OUTPUT_REPORT}")
 1042| 
 1043|     print("\n" + "=" * 72)
 1044|     print("RESEARCH COMPLETE")
 1045|     print("=" * 72)
 1046|     return 0

### scripts.research.momentum_continuation_bnbusdt:compute_indicators  (scripts/research/momentum_continuation_bnbusdt.py:135-226)
  135| def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
  136|     """Add all indicator columns to the DataFrame."""
  137|     closes = df["close"].values
  138|     highs = df["high"].values
  139|     lows = df["low"].values
  140|     volumes = df["volume"].values
  141|     opens = df["open"].values
  142|     n = len(df)
  143| 
  144|     # EMA20
  145|     df["ema20"] = rolling_ema(closes, 20)
  146| 
  147|     # EMA20 slope (1-candle change, normalized by price)
  148|     ema20 = df["ema20"].values
  149|     ema20_slope = np.full(n, 0.0)
  150|     ema20_slope[1:] = (ema20[1:] - ema20[:-1])
  151|     df["ema20_slope"] = ema20_slope
  152|     df["ema20_slope_pct"] = np.where(closes > 0, ema20_slope / closes * 100, 0.0)
  153| 
  154|     # Close change %
  155|     close_change = np.full(n, 0.0)
  156|     close_change[1:] = (closes[1:] - closes[:-1]) / np.maximum(closes[:-1], 1e-10) * 100
  157|     df["mom_change_pct"] = close_change
  158| 
  159|     # ATR14
  160|     tr = np.maximum(
  161|         highs - lows,
  162|         np.maximum(
  163|             np.abs(highs - np.roll(closes, 1)),
  164|             np.abs(lows - np.roll(closes, 1)),
  165|         ),
  166|     )
  167|     tr[0] = highs[0] - lows[0]
  168|     df["atr"] = rolling_ema(tr, 14)
  169|     df["atr_pct"] = df["atr"] / np.maximum(closes, 1e-10) * 100
  170| 
  171|     # Volume EMA20 ratio
  172|     df["volume_ema20"] = rolling_ema(volumes, 20)
  173|     df["volume_ratio"] = volumes / np.maximum(df["volume_ema20"].values, 1e-10)
  174| 
  175|     # Body size (percent of price)
  176|     body = np.abs(closes - opens)
  177|     df["body_pct"] = body / np.maximum(closes, 1e-10) * 100
  178| 
  179|     # RSI 14
  180|     gains = np.where(close_change > 0, close_change, 0)
  181|     losses = np.where(close_change < 0, -close_change, 0)
  182|     avg_gain = rolling_ema(gains, 14)
  183|     avg_loss = rolling_ema(losses, 14)
  184|     rs = avg_gain / np.maximum(avg_loss, 1e-10)
  185|     df["rsi_14"] = 100 - (100 / (1 + rs))
  186| 
  187|     # Trend strength (ADX-like: abs(close - ema20) / atr)
  188|     df["trend_strength_z"] = np.abs(closes - ema20) / np.maximum(df["atr"].values, 1e-10)
  189| 
  190|     # Session detection (UTC)
  191|     # Asia: 0-8, London: 8-16, New York: 16-24
  192|     # Binance is 24/7 so we map broadly
  193|     timestamps = pd.to_datetime(df["timestamp"])
  194|     df["hour"] = timestamps.dt.hour
  195|     df["dow"] = timestamps.dt.dayofweek  # 0=Monday
  196| 
  197|     def get_session(h: int) -> int:
  198|         if 0 <= h < 8:
  199|             return 0  # Asia
  200|         elif 8 <= h < 16:
  201|             return 1  # London/Europe
  202|         else:
  203|             return 2  # New York/Americas
  204| 
  205|     df["session"] = df["hour"].apply(get_session)
  206| 
  207|     # Regime: volatility percentile
  208|     atr_20 = rolling_ema(tr, 20)
  209|     regime = np.full(n, 1, dtype=int)  # default to medium volatility
  210|     for i in range(20, n):
  211|         rank = percentile_rank(atr_20[i], atr_20[:i])
  212|         if rank < 33:
  213|             regime[i] = 0  # low vol
  214|         elif rank < 66:
  215|             regime[i] = 1  # med vol
  216|         else:
  217|             regime[i] = 2  # high vol
  218|     df["regime"] = regime
  219| 
  220|     # Momentum percentile rank (20-bar lookback)
  221|     mom_rank = np.full(n, np.nan)
  222|     for i in range(20, n):
  223|         mom_rank[i] = percentile_rank(close_change[i], close_change[i - 19:i + 1])
  224|     df["mom_percentile"] = mom_rank
  225| 
  226|     return df

### scripts.research.momentum_continuation_bnbusdt:rolling_ema  (scripts/research/momentum_continuation_bnbusdt.py:76-83)
   76| def rolling_ema(values: np.ndarray, period: int) -> np.ndarray:
   77|     """Exponential moving average."""
   78|     alpha = 2.0 / (period + 1)
   79|     ema = np.empty_like(values)
   80|     ema[0] = values[0]
   81|     for i in range(1, len(values)):
   82|         ema[i] = alpha * values[i] + (1 - alpha) * ema[i - 1]
   83|     return ema

### scripts.research.momentum_continuation_bnbusdt:percentile_rank  (scripts/research/momentum_continuation_bnbusdt.py:122-128)
  122| def percentile_rank(value: float, history: np.ndarray) -> float:
  123|     """Percentile rank of value within history (0-100)."""
  124|     if len(history) == 0:
  125|         return 50.0
  126|     count_less = np.sum(history < value)
  127|     count_equal = np.sum(history == value)
  128|     return (count_less + 0.5 * count_equal) / len(history) * 100

### scripts.research.momentum_continuation_bnbusdt:generate_signals  (scripts/research/momentum_continuation_bnbusdt.py:293-332)
  293| def generate_signals(df: pd.DataFrame, min_idx: int = 60) -> dict[str, list[dict]]:
  294|     """
  295|     Generate entry signals for all definitions.
  296|     min_idx: skip early rows until indicators are stable.
  297|     Returns dict { entry_name: [signal_dict, ...] }
  298|     """
  299|     n = len(df)
  300|     signals: dict[str, list[dict]] = {name: [] for name in ENTRY_DEFINITIONS}
  301| 
  302|     for idx in range(min_idx, n - max(HORIZONS.values()) - 1):
  303|         row = df.iloc[idx]
  304| 
  305|         for name, func in ENTRY_DEFINITIONS.items():
  306|             if func(row, df):
  307|                 signals[name].append({
  308|                     "idx": idx,
  309|                     "timestamp": row["timestamp"],
  310|                     "entry_price": row["close"],
  311|                     "open": row["open"],
  312|                     "high": row["high"],
  313|                     "low": row["low"],
  314|                     "close": row["close"],
  315|                     "volume": row["volume"],
  316|                     # Store features for clustering
  317|                     "ema20_slope": row["ema20_slope"],
  318|                     "mom_change_pct": row["mom_change_pct"],
  319|                     "volume_ratio": row["volume_ratio"],
  320|                     "atr_pct": row["atr_pct"],
  321|                     "atr": row["atr"],
  322|                     "body_pct": row["body_pct"],
  323|                     "rsi_14": row["rsi_14"],
  324|                     "trend_strength_z": row["trend_strength_z"],
  325|                     "session": row["session"],
  326|                     "regime": row["regime"],
  327|                     "hour": row["hour"],
  328|                     "dow": row["dow"],
  329|                     "mom_percentile": row["mom_percentile"] if not np.isnan(row["mom_percentile"]) else 50,
  330|                 })
  331| 
  332|     return signals

### scripts.research.momentum_continuation_bnbusdt:compute_outcomes  (scripts/research/momentum_continuation_bnbusdt.py:339-454)
  339| def compute_outcomes(signals: list[dict], df: pd.DataFrame) -> list[dict]:
  340|     """
  341|     For each signal, compute forward outcomes.
  342| 
  343|     For each trade:
  344|     - entry_price (close at signal candle)
  345|     - max_up_{horizon} / max_down_{horizon}  (max favorable/adverse excursion)
  346|     - close_{horizon} (close price at each horizon)
  347|     - time_to_peak (candles to best price within 90m)
  348|     - time_to_bottom (candles to worst price within 90m)
  349|     - MFE_60 / MAE_60 (max favorable/adverse in 60min in price units)
  350|     - return_{horizon} as %
  351|     """
  352|     n = len(df)
  353|     max_horizon_candles = max(HORIZONS.values())
  354| 
  355|     outcomes = []
  356|     for sig in signals:
  357|         entry_idx = sig["idx"]
  358|         entry_price = sig["entry_price"]
  359| 
  360|         # Initialize tracking
  361|         best_price = entry_price
  362|         worst_price = entry_price
  363|         time_to_peak = 0
  364|         time_to_bottom = 0
  365| 
  366|         # Excursions by horizon
  367|         max_up = {h: 0.0 for h in HORIZONS}
  368|         max_down = {h: 0.0 for h in HORIZONS}
  369|         close_at = {h: None for h in HORIZONS}
  370|         return_pct = {h: None for h in HORIZONS}
  371| 
  372|         for horizon_label, horizon_candles in HORIZONS.items():
  373|             end_idx = min(entry_idx + horizon_candles, n - 1)
  374|             window = df.iloc[entry_idx + 1: end_idx + 1]
  375| 
  376|             if len(window) == 0:
  377|                 continue
  378| 
  379|             window_high = window["high"].max()
  380|             window_low = window["low"].min()
  381|             window_close = window["close"].iloc[-1]
  382| 
  383|             max_up_val = max(window_high - entry_price, 0)
  384|             max_down_val = max(entry_price - window_low, 0)
  385| 
  386|             max_up[horizon_label] = round(max_up_val, 4)
  387|             max_down[horizon_label] = round(max_down_val, 4)
  388|             close_at[horizon_label] = round(window_close, 4)
  389|             return_pct[horizon_label] = round(
  390|                 (window_close - entry_price) / entry_price * 100, 4
  391|             )
  392| 
  393|             # Track global best/worst across all horizons
  394|             if window_high > best_price:
  395|                 best_price = window_high
  396|                 # Recalculate time_to_peak
  397|                 peak_idx = window["high"].idxmax()
  398|                 time_to_peak = peak_idx - entry_idx
  399| 
  400|             if window_low < worst_price:
  401|                 worst_price = window_low
  402|                 bottom_idx = window["low"].idxmin()
  403|                 time_to_bottom = bottom_idx - entry_idx
  404| 
  405|         # MFE/MAE in 60min (in price units)
  406|         mfe_60 = max_up.get("60m", 0.0)
  407|         mae_60 = max_down.get("60m", 0.0)
  408| 
  409|         # Direction of trade is implicitly LONG (momentum continuation = prices rising)
  410|         # So positive return = win
  411| 
  412|         outcome = {
  413|             "entry_price": entry_price,
  414|             "max_up_15m": max_up["15m"],
  415|             "max_up_30m": max_up["30m"],
  416|             "max_up_45m": max_up["45m"],
  417|             "max_up_60m": max_up["60m"],
  418|             "max_up_90m": max_up["90m"],
  419|             "max_down_15m": max_down["15m"],
  420|             "max_down_30m": max_down["30m"],
  421|             "max_down_45m": max_down["45m"],
  422|             "max_down_60m": max_down["60m"],
  423|             "max_down_90m": max_down["90m"],
  424|             "close_15m": close_at["15m"],
  425|             "close_30m": close_at["30m"],
  426|             "close_45m": close_at["45m"],
  427|             "close_60m": close_at["60m"],
  428|             "close_90m": close_at["90m"],
  429|             "return_15m": return_pct["15m"],
  430|             "return_30m": return_pct["30m"],
  431|             "return_45m": return_pct["45m"],
  432|             "return_60m": return_pct["60m"],
  433|             "return_90m": return_pct["90m"],
  434|             "time_to_peak": time_to_peak,
  435|             "time_to_bottom": time_to_bottom,
  436|             "mfe_60": mfe_60,
  437|             "mae_60": mae_60,
  438|         }
  439| 
  440|         # Is positive after each horizon?
  441|         for h in HORIZONS:
  442|             r = return_pct.get(h)
  443|             outcome[f"positive_{h}"] = 1 if r is not None and r > 0 else 0
  444| 
  445|         # Overall win/loss (return at 90m > 0)
  446|         outcome["is_winner"] = 1 if return_pct.get("90m", -999) is not None and return_pct["90m"] > 0 else 0
  447| 
  448|         # Carry forward features
  449|         for feat in COMPARE_FEATURES:
  450|             outcome[feat] = sig[feat]
  451| 
  452|         outcomes.append(outcome)
  453| 
  454|     return outcomes

### scripts.research.momentum_continuation_bnbusdt:compute_statistics  (scripts/research/momentum_continuation_bnbusdt.py:475-530)
  475| def compute_statistics(outcomes: list[dict], strategy_name: str) -> dict:
  476|     """Compute all requested statistics."""
  477|     n = len(outcomes)
  478|     if n == 0:
  479|         return {"strategy": strategy_name, "n_trades": 0}
  480| 
  481|     mfe_60s = [o["mfe_60"] for o in outcomes]
  482|     mae_60s = [o["mae_60"] for o in outcomes]
  483| 
  484|     stats = {
  485|         "strategy": strategy_name,
  486|         "n_trades": n,
  487|         "avg_mfe": round(safe_mean(mfe_60s), 6),
  488|         "med_mfe": round(safe_median(mfe_60s), 6),
  489|         "avg_mae": round(safe_mean(mae_60s), 6),
  490|         "med_mae": round(safe_median(mae_60s), 6),
  491|     }
  492| 
  493|     # Average return at each horizon
  494|     for h in HORIZONS:
  495|         returns = [o[f"return_{h}"] for o in outcomes if o[f"return_{h}"] is not None]
  496|         stats[f"avg_return_{h}"] = round(safe_mean(returns), 4) if returns else None
  497| 
  498|     # Median time to peak/bottom
  499|     peak_times = [o["time_to_peak"] for o in outcomes if o["time_to_peak"] > 0]
  500|     bottom_times = [o["time_to_bottom"] for o in outcomes if o["time_to_bottom"] > 0]
  501|     stats["med_time_to_peak"] = safe_median(peak_times) if peak_times else 0
  502|     stats["med_time_to_bottom"] = safe_median(bottom_times) if bottom_times else 0
  503| 
  504|     # Probability positive at each horizon
  505|     for h in HORIZONS:
  506|         pos = [o[f"positive_{h}"] for o in outcomes]
  507|         stats[f"prob_pos_{h}"] = round(sum(pos) / len(pos) * 100, 1) if pos else 0.0
  508| 
  509|     # Win rate (90m)
  510|     winners = [o for o in outcomes if o["is_winner"] == 1]
  511|     stats["win_rate_90m"] = round(len(winners) / n * 100, 1)
  512| 
  513|     # Trade frequency
  514|     stats["total_trades"] = n
  515|     # Date range from the data (we can estimate)
  516|     # 70,080 candles = ~2 years
  517|     total_days = 70080 // 96  # ~730 days
  518|     total_months = total_days / 30.44
  519|     stats["trades_per_day"] = round(n / total_days, 2)
  520|     stats["trades_per_week"] = round(n / (total_days / 7), 2)
  521|     stats["trades_per_month"] = round(n / total_months, 1)
  522|     stats["trades_per_year"] = round(n / (total_days / 365), 0)
  523| 
  524|     # Continuation survival table
  525|     survival = {}
  526|     for h in HORIZONS:
  527|         survival[h] = stats[f"prob_pos_{h}"]
  528|     stats["survival_table"] = survival
  529| 
  530|     return stats
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.momentum_continuation_bnbusdt:analyze_feature_clusters  scripts/research/momentum_continuation_bnbusdt.py:537  `def analyze_feature_clusters(outcomes: list[dict], stats: dict) -> dict:`  - Search for feature clusters that discriminate winners vs losers.
- scripts.research.momentum_continuation_bnbusdt:generate_report  scripts/research/momentum_continuation_bnbusdt.py:622  `def generate_report(all_stats: dict[str, dict], all_outcomes: dict[str, list[dict]],`  - Generate the full markdown report.
- scripts.research.momentum_continuation_bnbusdt:safe_median  scripts/research/momentum_continuation_bnbusdt.py:465  `def safe_median(vals: list[float]) -> float:`
TRIVIAL (omitted, <= 4 lines): safe_mean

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


============================== PACKET D-0501 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0501 (tier D) - root scripts.research.parent_crt_pivotality_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_profile
- Called from: scripts.research.parent_crt_pivotality_probe:run
KNOWN (already recorded - do NOT re-report these):
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### scripts.research.parent_crt_pivotality_probe:load_profile  (scripts/research/parent_crt_pivotality_probe.py:202-232)
  202| def load_profile(events_path: str | Path) -> dict:
  203|     """Reduce one run's event stream to the surfaces a decision could differ on."""
  204|     seq: list[tuple] = []
  205|     events: collections.Counter = collections.Counter()
  206|     rejections: dict[str, str] = {}
  207| 
  208|     with open(events_path, "r", encoding="utf-8") as f:
  209|         for line in f:
  210|             line = line.strip()
  211|             if not line:
  212|                 continue
  213|             try:
  214|                 rec = json.loads(line)
  215|             except json.JSONDecodeError:
  216|                 continue
  217|             kind = rec.get("event")
  218|             events[kind] += 1
  219|             if kind in _STATE_EVENTS:
  220|                 seq.append((kind, rec.get("timestamp"),
  221|                             rec.get("state_from"), rec.get("state_to")))
  222|             elif kind == "FILTER_REJECTED":
  223|                 rejections[str(rec.get("timestamp"))] = str(rec.get("reason") or "")
  224| 
  225|     return {
  226|         "state_seq_sha256": hashlib.sha256(
  227|             json.dumps(seq, sort_keys=False).encode("utf-8")).hexdigest(),
  228|         "state_events": len(seq),
  229|         "event_counts": dict(events),
  230|         "rejections": rejections,
  231|         "trades": {k: events.get(k, 0) for k in _TRADE_EVENTS},
  232|     }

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


============================== PACKET D-0503 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0503 (tier D) - root scripts.research.parity_v5:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _verdict -> _load_jsonl -> _deep_diffs -> _public_declared -> _surface_resolver [i] -> _run -> _env -> _surface_layer_trace [i]
- Called from: scripts.research.parity_v5:_surface_ledger, scripts.research.parity_v5:_surface_oracle, scripts.research.parity_v5:run_window

CODE (only these functions are under review; STUBS are context only)
### scripts.research.parity_v5:_verdict  (scripts/research/parity_v5.py:231-250)
  231| def _verdict(surface: str, path_a, path_b, n_a: int, n_b: int,
  232|              diffs: list, extra: dict | None = None,
  233|              ignored: set | None = None) -> dict:
  234|     rec = {
  235|         "surface": surface,
  236|         "arm_a_path": str(path_a),
  237|         "arm_b_path": str(path_b),
  238|         "n_rows_a": n_a,
  239|         "n_rows_b": n_b,
  240|         "verdict": "IDENTICAL" if not diffs and n_a == n_b else "DIFFERS",
  241|         "ignored_fields": sorted(IGNORE_KEYS if ignored is None else ignored),
  242|         "first_diffs": diffs[:5],
  243|     }
  244|     if extra:
  245|         rec.update(extra)
  246|     print(
  247|         f"{surface}: {rec['verdict']} rows {n_a}/{n_b} diffs {len(diffs)}",
  248|         flush=True,
  249|     )
  250|     return rec

### scripts.research.parity_v5:_load_jsonl  (scripts/research/parity_v5.py:213-220)
  213| def _load_jsonl(path: Path) -> list:
  214|     rows = []
  215|     with path.open(encoding="utf-8") as fh:
  216|         for line in fh:
  217|             line = line.strip()
  218|             if line:
  219|                 rows.append(json.loads(line))
  220|     return rows

### scripts.research.parity_v5:_deep_diffs  (scripts/research/parity_v5.py:179-210)
  179| def _deep_diffs(a, b, path: str, out: list, limit: int = 5,
  180|                 ignore: set | None = None, declared: list | None = None) -> None:
  181|     if len(out) >= limit:
  182|         return
  183|     skip = IGNORE_KEYS if ignore is None else ignore
  184|     if isinstance(a, dict) and isinstance(b, dict):
  185|         for key in sorted(set(a) | set(b)):
  186|             child = f"{path}.{key}" if path else key
  187|             if key == "config_hash":
  188|                 if declared is not None:
  189|                     _declare_hash(declared, child, a.get(key), b.get(key))
  190|                 continue
  191|             if key in skip:
  192|                 continue
  193|             if key not in a or key not in b:
  194|                 out.append({"path": child, "a": a.get(key), "b": b.get(key)})
  195|                 if len(out) >= limit:
  196|                     return
  197|                 continue
  198|             _deep_diffs(a[key], b[key], child, out, limit, skip, declared)
  199|         return
  200|     if isinstance(a, list) and isinstance(b, list):
  201|         if len(a) != len(b):
  202|             out.append({"path": path, "a_len": len(a), "b_len": len(b)})
  203|             return
  204|         for i, (x, y) in enumerate(zip(a, b)):
  205|             _deep_diffs(x, y, f"{path}[{i}]", out, limit, skip, declared)
  206|             if len(out) >= limit:
  207|                 return
  208|         return
  209|     if a != b:
  210|         out.append({"path": path, "a": a, "b": b})

### scripts.research.parity_v5:_public_declared  (scripts/research/parity_v5.py:223-228)
  223| def _public_declared(declared: list) -> list:
  224|     out = []
  225|     for item in declared:
  226|         cleaned = {k: v for k, v in item.items() if k != "_sig"}
  227|         out.append(cleaned)
  228|     return out

### scripts.research.parity_v5:_surface_resolver  (scripts/research/parity_v5.py:344-391)
  344| def _surface_resolver(root_a: Path, root_b: Path, corpus_rel: str) -> dict:
  345|     py = sys.executable
  346|     caches = {}
  347|     for name, root in (("a", root_a), ("b", root_b)):
  348|         csv_path = str(root / corpus_rel)
  349|         code = (
  350|             "from charts.resolver_overlay import build_and_cache\n"
  351|             f"print(build_and_cache({INSTRUMENT!r}, {csv_path!r}))\n"
  352|         )
  353|         _run([py, "-c", code], root, f"resolver {name}")
  354|         cache_root = root / "results" / "charts" / "_resolver_cache"
  355|         dirs = sorted(p for p in cache_root.iterdir() if p.is_dir())
  356|         if len(dirs) != 1:
  357|             raise RuntimeError(f"resolver cache dirs in {cache_root}: {dirs}")
  358|         caches[name] = dirs[0]
  359|     states_a = caches["a"] / "states.csv"
  360|     states_b = caches["b"] / "states.csv"
  361|     byte_equal = states_a.read_bytes() == states_b.read_bytes()
  362|     ra = _csv_rows(states_a)
  363|     rb = _csv_rows(states_b)
  364|     diffs: list = []
  365|     if not byte_equal:
  366|         if len(ra) != len(rb):
  367|             diffs.append({"path": "states.len", "a": len(ra), "b": len(rb)})
  368|         else:
  369|             for i, (xa, xb) in enumerate(zip(ra, rb)):
  370|                 if xa != xb:
  371|                     diffs.append({"path": f"states[{i}]", "a": xa, "b": xb})
  372|                     if len(diffs) >= 5:
  373|                         break
  374|     meta_a = json.loads((caches["a"] / "meta.json").read_text(encoding="utf-8"))
  375|     meta_b = json.loads((caches["b"] / "meta.json").read_text(encoding="utf-8"))
  376|     meta_diffs: list = []
  377|     _deep_diffs(meta_a, meta_b, "meta", meta_diffs, ignore=RESOLVER_META_IGNORE)
  378|     diffs.extend(meta_diffs)
  379|     ignored_obs = []
  380|     for key in ("built_at", "corpus_path"):
  381|         if meta_a.get(key) != meta_b.get(key):
  382|             ignored_obs.append({
  383|                 "field": f"meta.{key}", "a": meta_a.get(key), "b": meta_b.get(key),
  384|             })
  385|     return _verdict(
  386|         "resolver_states", caches["a"], caches["b"], len(ra), len(rb), diffs[:5],
  387|         {"states_csv_byte_equal": byte_equal,
  388|          "surface_file": "states.csv",
  389|          "ignored_observations": ignored_obs},
  390|         ignored=RESOLVER_META_IGNORE,
  391|     )

### scripts.research.parity_v5:_run  (scripts/research/parity_v5.py:145-157)
  145| def _run(cmd: list[str], cwd: Path, label: str) -> subprocess.CompletedProcess:
  146|     print(f"  $ {' '.join(cmd)}  (cwd={cwd})", flush=True)
  147|     proc = subprocess.run(
  148|         cmd, cwd=str(cwd), env=_env(_ARM_REPO[Path(cwd)]), capture_output=True, text=True,
  149|         encoding="utf-8", errors="replace",
  150|     )
  151|     tail = ((proc.stdout or "") + "\n" + (proc.stderr or ""))[-4000:]
  152|     if proc.returncode != 0:
  153|         print(tail, flush=True)
  154|         raise RuntimeError(f"{label} failed exit {proc.returncode}")
  155|     if tail.strip():
  156|         print(tail[-1500:], flush=True)
  157|     return proc

### scripts.research.parity_v5:_surface_layer_trace  (scripts/research/parity_v5.py:398-480)
  398| def _surface_layer_trace(root_a: Path, root_b: Path) -> dict:
  399|     # Both configs carry layer_trace.enabled true. Cite the active file; v5 is the copy.
  400|     cfg_a = json.loads(
  401|         (_ARM_REPO[root_a] / "configs" / "production" / f"{ARM_A}.json").read_text(encoding="utf-8")
  402|     )
  403|     cfg_b = json.loads(
  404|         (_ARM_REPO[root_b] / "configs" / "production" / f"{ARM_B}.json").read_text(encoding="utf-8")
  405|     )
  406|     en_a = bool(cfg_a.get("layer_trace", {}).get("enabled", True))
  407|     en_b = bool(cfg_b.get("layer_trace", {}).get("enabled", True))
  408|     path_a = _layer_trace_paths(root_a)
  409|     path_b = _layer_trace_paths(root_b)
  410|     if not en_a and not en_b:
  411|         print(
  412|             "layer_trace: NOT EMITTED "
  413|             f"(v2 layer_trace.enabled false at configs/production/{ARM_A}.json; "
  414|             f"v5 same key)",
  415|             flush=True,
  416|         )
  417|         return {
  418|             "surface": "layer_trace",
  419|             "arm_a_path": str(path_a),
  420|             "arm_b_path": str(path_b),
  421|             "n_rows_a": 0,
  422|             "n_rows_b": 0,
  423|             "verdict": "NOT_EMITTED",
  424|             "ignored_fields": sorted(IGNORE_KEYS),
  425|             "first_diffs": [],
  426|             "config_key": (
  427|                 f"configs/production/{ARM_A}.json layer_trace.enabled=false; "
  428|                 f"configs/production/{ARM_B}.json layer_trace.enabled=false"
  429|             ),
  430|         }
  431|     rows_a = _load_jsonl(path_a) if path_a.exists() else []
  432|     rows_b = _load_jsonl(path_b) if path_b.exists() else []
  433| 
  434|     def key_of(rec: dict):
  435|         if rec.get("trade_id"):
  436|             return ("trade_id", rec.get("trade_id"), rec.get("layer"), rec.get("bar_ts"))
  437|         return (
  438|             "bar", rec.get("bar_ts"), rec.get("bar_idx"), rec.get("layer"),
  439|             rec.get("module"), rec.get("status"),
  440|         )
  441| 
  442|     declared: list = []
  443|     if rows_a and rows_b:
  444|         _declare_hash(
  445|             declared, "config_hash",
  446|             rows_a[0].get("config_hash"), rows_b[0].get("config_hash"),
  447|         )
  448| 
  449|     def canon(rec: dict) -> str:
  450|         cleaned = {
  451|             k: v for k, v in rec.items()
  452|             if k not in IGNORE_KEYS and k != "config_hash"
  453|         }
  454|         return json.dumps(cleaned, sort_keys=True, default=str)
  455| 
  456|     from collections import defaultdict
  457|     ga, gb = defaultdict(list), defaultdict(list)
  458|     for rec in rows_a:
  459|         ga[key_of(rec)].append(canon(rec))
  460|     for rec in rows_b:
  461|         gb[key_of(rec)].append(canon(rec))
  462|     diffs = []
  463|     for key in sorted(set(ga) | set(gb), key=str):
  464|         if sorted(ga.get(key, [])) != sorted(gb.get(key, [])):
  465|             diffs.append({
  466|                 "path": str(key),
  467|                 "a": ga.get(key, [])[:1],
  468|                 "b": gb.get(key, [])[:1],
  469|             })
  470|             if len(diffs) >= 5:
  471|                 break
  472|     extra = {
  473|         "enabled_a": en_a, "enabled_b": en_b,
  474|         "join": "trade_id+layer+bar_ts when trade_id is set; else bar_ts+bar_idx+layer+module+status",
  475|     }
  476|     if declared:
  477|         extra["declared_differences"] = _public_declared(declared)
  478|     return _verdict(
  479|         "layer_trace", path_a, path_b, len(rows_a), len(rows_b), diffs, extra,
  480|     )
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.parity_v5:_declare_hash  scripts/research/parity_v5.py:160  `def _declare_hash(declared: list, path: str, a, b) -> None:`
- scripts.research.parity_v5:_csv_rows  scripts/research/parity_v5.py:253  `def _csv_rows(path: Path) -> list[dict]:`
- scripts.research.parity_v5:_layer_trace_paths  scripts/research/parity_v5.py:394  `def _layer_trace_paths(root: Path) -> Path:`
TRIVIAL (omitted, <= 4 lines): _env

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


============================== PACKET D-0506 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0506 (tier D) - root scripts.research.path_ambiguity_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_candles -> _harvest_universe -> _pool_overlap -> _git_commit -> _print_summary
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.path_ambiguity_census:main  (scripts/research/path_ambiguity_census.py:128-229)
  128| def main(argv: list[str] | None = None) -> int:
  129|     parser = argparse.ArgumentParser(prog="path_ambiguity_census")
  130|     parser.add_argument("--config", default=DEFAULT_CONFIG)
  131|     parser.add_argument("--out", default="results/research/path")
  132|     args = parser.parse_args(argv)
  133| 
  134|     cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
  135|     instruments = cfg["universe"]["instruments"]
  136|     data_dir = Path(cfg["universe"]["data_dir"])
  137|     sl_grid = list(cfg["grid"]["sl_atr_mults"])
  138|     tp_grid = list(cfg["grid"]["tp_atr_mults"])
  139|     warmup = int(cfg["harness"]["warmup"])
  140|     window = int(cfg["harness"]["window_size"])
  141|     max_forward = int(cfg["forward_walk"]["max_forward"])
  142|     hyp = get_hypothesis(cfg["entry_sources"]["universe_hypothesis"])
  143| 
  144|     inc_cell = cfg["census"]["incumbent_cell"]
  145|     inc_sl, inc_tp = (float(x) for x in inc_cell.split("x"))
  146| 
  147|     per_inst: dict[str, dict] = {}
  148|     per_inst_n: dict[str, int] = {}
  149|     per_inst_overlap: dict[str, dict] = {}
  150|     for inst in instruments:
  151|         csv = data_dir / f"{inst}_M15.csv"
  152|         if not csv.exists():
  153|             safe_print(f"  [skip] {inst}: {csv} not found")
  154|             continue
  155|         candles = _load_candles(str(csv), inst)
  156|         safe_print(f"  [{inst}] loaded {len(candles)} candles; harvesting...", flush=True)
  157|         entries = _harvest_universe(hyp, candles, warmup, window)
  158|         per_inst_n[inst] = len(entries)
  159|         safe_print(f"  [{inst}] entries={len(entries)}; census over "
  160|                    f"{len(sl_grid) * len(tp_grid)} cells...", flush=True)
  161|         if not entries:
  162|             continue
  163|         per_inst[inst] = census_instrument(
  164|             entries, candles, sl_grid=sl_grid, tp_grid=tp_grid, max_forward=max_forward)
  165|         # Overlap vs F-025's `same_bar_conflict`, at the incumbent geometry only (the only cell
  166|         # where F-025's own loss decomposition is computed, so the only meaningful comparison).
  167|         per_inst_overlap[inst] = overlap_census(
  168|             entries, candles, inc_sl, inc_tp, max_forward=max_forward)
  169|         safe_print(f"  [{inst}] done: incumbent n_p1="
  170|                    f"{per_inst[inst][inc_cell]['n_p1']} "
  171|                    f"overlap both={per_inst_overlap[inst]['both']}", flush=True)
  172| 
  173|     pooled = pool_census(per_inst, sl_grid, tp_grid)
  174|     gate = stop_gate(pooled,
  175|                      incumbent_cell=cfg["census"]["incumbent_cell"],
  176|                      threshold=float(cfg["census"]["stop_gate_max_bias_R"]))
  177| 
  178|     deviations = sum(c["sl_rr_deviations"]
  179|                      for inst in per_inst.values() for c in inst.values())
  180| 
  181|     report = {
  182|         "program": "10",
  183|         "phase": "0A",
  184|         "truth_standard": {
  185|             "exit_model": cfg["forward_walk"]["exit_model"],
  186|             "max_forward": max_forward,
  187|             "measurement": "GROSS (pre-cost) — matches F-025's e_gross",
  188|         },
  189|         "grid_axes": {"sl_atr_mults": sl_grid, "tp_atr_mults": tp_grid,
  190|                       "incumbent": cfg["census"]["incumbent_cell"]},
  191|         "population": {
  192|             "source": cfg["entry_sources"]["universe_hypothesis"],
  193|             "parity_note": "mirrors phase_d_exit_grid._harvest_universe verbatim",
  194|             "per_instrument_n": per_inst_n,
  195|             "n_entries_total": sum(per_inst_n.values()),
  196|         },
  197|         "per_instrument": per_inst,
  198|         "pooled": pooled,
  199|         "stop_gate": gate,
  200|         "overlap_vs_f025_same_bar_conflict": {
  201|             "per_instrument": per_inst_overlap,
  202|             "pooled": _pool_overlap(per_inst_overlap),
  203|         },
  204|         "integrity": {
  205|             "sl_rr_deviations_total": deviations,
  206|             "note": ("rr_if_sl must be exactly -1.0 in intrabar_fixed (trail_stop never ratchets). "
  207|                      "Non-zero means the census's model of the kernel is wrong and r_swing is "
  208|                      "unreliable."),
  209|         },
  210|         "scope": {
  211|             "p1_only": True,
  212|             "p2_p3": "NOT_MEASURED — OCO/straddle population (Program 9), not F-025's directional set",
  213|             "bound_semantics": ("max_bias_R is an UPPER BOUND (every tie-break wrong), never an "
  214|                                 "estimate; it may CLOSE the program but cannot establish harm. "
  215|                                 "0B converts it to a measured split."),
  216|         },
  217|     }
  218| 
  219|     out_dir = Path(args.out)
  220|     out_dir.mkdir(parents=True, exist_ok=True)
  221|     (out_dir / "ambiguity_census.json").write_text(
  222|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  223|     (out_dir / "ambiguity_census_manifest.json").write_text(
  224|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  225|                     "git_commit": _git_commit(), "config": args.config},
  226|                    sort_keys=True, indent=2), encoding="utf-8")
  227|     _print_summary(report)
  228|     safe_print(f"\n-> {out_dir / 'ambiguity_census.json'}")
  229|     return 0

### scripts.research.path_ambiguity_census:_load_candles  (scripts/research/path_ambiguity_census.py:45-50)
   45| def _load_candles(csv: str, instrument: str) -> list:
   46|     from runtime.backtest_v2 import CandleLoader
   47|     candles = list(CandleLoader(csv, instrument).stream())
   48|     for i, c in enumerate(candles):
   49|         c.index = i
   50|     return candles

### scripts.research.path_ambiguity_census:_harvest_universe  (scripts/research/path_ambiguity_census.py:53-62)
   53| def _harvest_universe(hyp, candles, warmup: int, window_size: int) -> list[Entry]:
   54|     """Verbatim mirror of phase_d_exit_grid._harvest_universe — population parity is the point."""
   55|     out: list[Entry] = []
   56|     n = len(candles)
   57|     for i in range(warmup, n):
   58|         lo = max(0, i - window_size + 1)
   59|         window = candles[lo:i + 1]
   60|         for s in hyp.detect(window, {}, {"instrument": "_"}):
   61|             out.append(Entry(entry_index=i, entry=s.entry, direction=s.direction, atr=s.atr))
   62|     return out

### scripts.research.path_ambiguity_census:_pool_overlap  (scripts/research/path_ambiguity_census.py:65-82)
   65| def _pool_overlap(per_inst: dict) -> dict:
   66|     """Sum the overlap contingency across instruments (totals, never mean-of-rates)."""
   67|     keys = ("both", "p1_only", "same_bar_conflict_only", "neither")
   68|     tot = {k: sum(v[k] for v in per_inst.values()) for k in keys}
   69|     n_p1 = tot["both"] + tot["p1_only"]
   70|     n_sbc = tot["both"] + tot["same_bar_conflict_only"]
   71|     union = tot["both"] + tot["p1_only"] + tot["same_bar_conflict_only"]
   72|     tot.update({
   73|         "n_p1": n_p1,
   74|         "n_same_bar_conflict": n_sbc,
   75|         "jaccard": round(tot["both"] / union, 6) if union else None,
   76|         "p1_share_of_sbc": round(tot["both"] / n_sbc, 6) if n_sbc else None,
   77|         "sbc_share_of_p1": round(tot["both"] / n_p1, 6) if n_p1 else None,
   78|         "note": ("DISTINCT populations (pre-registration correction 2026-07-19): neither set "
   79|                  "contains the other. F-025's same_bar_conflict is close_only-TP-vs-intrabar-SL; "
   80|                  "P1 is a single-bar wick collision. Never equate the counts."),
   81|     })
   82|     return tot

### scripts.research.path_ambiguity_census:_git_commit  (scripts/research/path_ambiguity_census.py:85-90)
   85| def _git_commit() -> str:
   86|     try:
   87|         return subprocess.check_output(
   88|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True).strip()
   89|     except Exception:
   90|         return "unknown"

### scripts.research.path_ambiguity_census:_print_summary  (scripts/research/path_ambiguity_census.py:93-125)
   93| def _print_summary(report: dict) -> None:
   94|     g = report["stop_gate"]
   95|     safe_print("\n" + "=" * 74)
   96|     safe_print("PROGRAM 10 / 0A — SAME-BAR SL/TP AMBIGUITY CENSUS")
   97|     safe_print("=" * 74)
   98|     safe_print(f"  population        : {report['population']['n_entries_total']} entries "
   99|                f"across {len(report['population']['per_instrument_n'])} instruments")
  100|     safe_print(f"  incumbent cell    : {g['incumbent_cell']}")
  101|     inc = report["pooled"].get(g["incumbent_cell"], {})
  102|     safe_print(f"    ambiguity_rate  : {inc.get('ambiguity_rate')}  "
  103|                f"(n_p1={inc.get('n_p1')} / n={inc.get('n_signals')})")
  104|     safe_print(f"    mean_r_swing    : {inc.get('mean_r_swing')}")
  105|     safe_print(f"    max_bias_R      : {g['incumbent_max_bias_R']}   "
  106|                f"(UPPER BOUND — every tie-break decided wrongly)")
  107|     safe_print(f"  worst cell        : {g['worst_cell']}  max_bias_R={g['worst_max_bias_R']}")
  108|     safe_print(f"  threshold         : {g['threshold_max_bias_R']}")
  109|     safe_print(f"  VERDICT           : {g['verdict']}")
  110|     dev = report["integrity"]["sl_rr_deviations_total"]
  111|     safe_print(f"  kernel-model check: {dev} deviations from rr_if_sl == -1.0 "
  112|                f"({'OK' if dev == 0 else 'INVESTIGATE — r_swing arithmetic suspect'})")
  113|     ov = report["overlap_vs_f025_same_bar_conflict"]["pooled"]
  114|     safe_print("\n  OVERLAP vs F-025 'same_bar_conflict' (incumbent geometry, DISTINCT sets):")
  115|     safe_print(f"    P1 total            : {ov['n_p1']}")
  116|     safe_print(f"    same_bar_conflict   : {ov['n_same_bar_conflict']}  (F-025 reported 3334)")
  117|     safe_print(f"    both                : {ov['both']}")
  118|     safe_print(f"    P1 only             : {ov['p1_only']}")
  119|     safe_print(f"    same_bar only       : {ov['same_bar_conflict_only']}")
  120|     safe_print(f"    jaccard             : {ov['jaccard']}")
  121|     safe_print("\n  Prior (pre-registered, CORRECTED 2026-07-19): P1's mass is unknown a priori.")
  122|     safe_print("  F-025's 9.11%/9.25% measures a NEIGHBOURING quantity, not P1 — see the overlap")
  123|     safe_print("  table above. max_bias_R is an UPPER BOUND: it can only CLOSE the program;")
  124|     safe_print("  establishing actual harm requires 0B's M5-resolved split.")
  125|     safe_print("=" * 74)
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.path.ambiguity_census:census_instrument  src/research/path/ambiguity_census.py:208  `def census_instrument(entries: Sequence[Entry], candles: Sequence, *,`  - Per-(sl,tp) P1 census for one instrument. Mirrors exit_grid.sweep_instrument's shape.
- research.path.ambiguity_census:overlap_census  src/research/path/ambiguity_census.py:300  `def overlap_census(entries: Sequence[Entry], candles: Sequence, sl_m: float, tp_m: float, *,`  - Measure |P1 ∩ same_bar_conflict| and both set differences at ONE geometry.
- research.path.ambiguity_census:pool_census  src/research/path/ambiguity_census.py:221  `def pool_census(per_instrument: dict, sl_grid: Sequence[float], tp_grid: Sequence[float]) -> dict:`  - Pool each cell across instruments.
- research.path.ambiguity_census:stop_gate  src/research/path/ambiguity_census.py:263  `def stop_gate(pooled: dict, *, incumbent_cell: str = "1.0x2.0",`  - Evaluate the FROZEN 0A stop gate.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.stream[2], research.exit_grid.Entry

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


============================== PACKET D-0508 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0508 (tier D) - root scripts.research.phase0_economic_edge_diagnosis:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> diagnose_instrument -> load_full -> _subsample -> _auc_with_model -> _best_top_slice -> _cluster_path_stats -> _ClusterStatStub.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase0_economic_edge_diagnosis:main  (scripts/research/phase0_economic_edge_diagnosis.py:334-380)
  334| def main(argv=None) -> int:
  335|     ap = argparse.ArgumentParser(description="Phase-0 Economic Edge Diagnosis (measure-only).")
  336|     ap.add_argument("--instruments", default="BNBUSDT,SOLUSDT,ETHUSDT,BTCUSDT")
  337|     ap.add_argument("--min-oos-n", type=int, default=50, help="min OOS sample floor for a PASS slice")
  338|     ap.add_argument("--migration-cost-roi-pct", default=None,
  339|                     help="operator estimate of V2 migration cost in ROI %% (economic floor); TBD if unset")
  340|     args = ap.parse_args(argv)
  341|     mig = None if args.migration_cost_roi_pct in (None, "", "TBD") else float(args.migration_cost_roi_pct)
  342| 
  343|     insts = [s.strip() for s in args.instruments.split(",") if s.strip()]
  344|     results = []
  345|     for inst in insts:
  346|         p = INSTRUMENTS.get(inst)
  347|         if p is None or not p.exists():
  348|             print(f"[warn] missing data for {inst}: {p}"); continue
  349|         print(f"[diagnose] {inst} ...")
  350|         r = diagnose_instrument(inst, p, args.min_oos_n)
  351|         results.append(r)
  352|         print(f"  baseline_auc={r['baseline_auc']}  best={r['best_track']['track']} "
  353|               f"d_auc={r['best_track']['delta']}  instrument_pass={r['instrument_pass']}")
  354| 
  355|     n_pass = sum(1 for r in results if r["instrument_pass"])
  356|     repo_pass = n_pass > len(results) / 2 if results else False
  357|     # §8 realized figure uses the best LEGIT (matched win-label, path/regime) lift — NOT the
  358|     # leakage-prone relabel AUC, which is on a different, partly-mechanical target.
  359|     best_legit_delta = max((r["legit_delta"] for r in results), default=0.0)
  360|     roi = roi_translation(best_legit_delta, mig)
  361| 
  362|     # sanity anchor (CLAUDE.md no-lookahead / known near-chance result)
  363|     sane = all(0.45 <= r["baseline_auc"] <= 0.62 for r in results)
  364| 
  365|     meta = dict(
  366|         generated=datetime.now(timezone.utc).isoformat(), seed=SEED,
  367|         delta_gate=DELTA_GATE, min_oos_n=args.min_oos_n, n_clusters=N_CLUSTERS,
  368|         train_frac=TRAIN_FRAC, instruments=insts,
  369|         instruments_pass=n_pass, instruments_total=len(results),
  370|         repo_verdict="PASS" if repo_pass else "FAIL",
  371|         baseline_sane=bool(sane), roi=roi,
  372|     )
  373|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  374|     json.dump(dict(meta=meta, instruments=results), open(OUT_JSON, "w", encoding="utf-8"), indent=2)
  375|     print(f"[write] {OUT_JSON.relative_to(ROOT)}")
  376|     write_md(meta, results)
  377|     print(f"[write] {OUT_MD.relative_to(ROOT)}")
  378|     print(f"\n=== PHASE-0 VERDICT: {meta['repo_verdict']} "
  379|           f"({n_pass}/{len(results)} instruments) ===")
  380|     return 0

### scripts.research.phase0_economic_edge_diagnosis:diagnose_instrument  (scripts/research/phase0_economic_edge_diagnosis.py:199-307)
  199| def diagnose_instrument(inst: str, path: Path, min_oos_n: int) -> dict:
  200|     X, rr, win, ts, outcome, mfe, atr = load_full(path)
  201|     n = X.shape[0]
  202|     order = np.argsort(ts, kind="stable")
  203|     split = int(TRAIN_FRAC * n)
  204|     tr_idx, te_idx = order[:split], order[split:]
  205|     tr = tr_idx[_subsample(tr_idx.size, FIT_CAP)]
  206|     te = te_idx[_subsample(te_idx.size, TEST_CAP)]
  207| 
  208|     base_te_meanrr = float(np.mean(rr[te]))
  209|     incumbent = BASE_RBAR   # production realized expectancy (+0.328R) — the bar the challenger
  210|     #                         must beat. "Expectancy survives the gate context" (§7) means beat
  211|     #                         what the live selection ALREADY earns, NOT the ~0 unfiltered pool.
  212| 
  213|     # ── baseline (win) + its economic top-slice ──
  214|     base_model, base_proba, baseline_auc = _auc_with_model(X[tr], win[tr], X[te], win[te])
  215|     base_sel_rr, base_sel_n, _ = _best_top_slice(base_proba, rr[te], min_oos_n)
  216| 
  217|     # ── Track R — relabel (38-dim model, alt targets) + ECONOMIC translation ──
  218|     # AUC on an alt label can be high for trivial reasons (e.g. mfe_positive / first_tp are
  219|     # partly mechanical functions of `atr`, itself an input feature → leakage). So a relabel
  220|     # PASS additionally REQUIRES that ranking test trades by the model selects a net-rr slice
  221|     # beating the incumbent — predicting the label must translate to economic selection.
  222|     relabel, relabel_econ = {}, {}
  223|     labels = {
  224|         "first_tp": (outcome == "TP_HIT").astype(int),
  225|         "survival": (rr >= 0).astype(int),
  226|         "mfe_positive": (mfe >= ATR_MFE_MULT * np.maximum(atr, 1e-9)).astype(int),
  227|     }
  228|     for name, y in labels.items():
  229|         _m, proba, auc = _auc_with_model(X[tr], y[tr], X[te], y[te])
  230|         relabel[name] = round(auc, 4)
  231|         sl_rr, sl_n, sl_fr = _best_top_slice(proba, rr[te], min_oos_n)
  232|         relabel_econ[name] = dict(sel_mean_rr=round(sl_rr, 4), sel_n=sl_n, sel_frac=sl_fr)
  233| 
  234|     # ── Track P — path enrichment (train-only cluster stats) + economic top-slice ──
  235|     scaler = StandardScaler().fit(X[tr])                       # train-only standardization
  236|     km = KMeans(n_clusters=N_CLUSTERS, random_state=SEED, n_init=10).fit(scaler.transform(X[tr]))
  237|     tr_lab = km.labels_
  238|     te_lab = km.predict(scaler.transform(X[te]))
  239|     stats_by_cluster = {c: _cluster_path_stats(rr[tr][tr_lab == c], outcome[tr][tr_lab == c])
  240|                         for c in range(N_CLUSTERS)}
  241|     P_tr = np.hstack([X[tr], np.array([stats_by_cluster[c] for c in tr_lab])])
  242|     P_te = np.hstack([X[te], np.array([stats_by_cluster[c] for c in te_lab])])
  243|     _pm, path_proba, path_auc_f = _auc_with_model(P_tr, win[tr], P_te, win[te])
  244|     path_auc = round(path_auc_f, 4)
  245|     path_sel_rr, path_sel_n, _ = _best_top_slice(path_proba, rr[te], min_oos_n)
  246| 
  247|     # ── Track G — regime decomposition (per-regime OOS AUC + expectancy) ──
  248|     eng = MarketStateClusterEngine(cooldown_bars=0)
  249|     te_stats = {c: _ClusterStatStub(c, rr[tr][tr_lab == c], outcome[tr][tr_lab == c])
  250|                 for c in range(N_CLUSTERS)}
  251|     regimes_te = np.array([
  252|         eng.classify({FEATURES[k]: float(X[i, k]) for k in range(NF)},
  253|                      cluster_stats=te_stats[te_lab[j]]).market_state
  254|         for j, i in enumerate(te)
  255|     ], dtype=object)
  256|     regime_rows = []
  257|     best_regime = None
  258|     for reg in np.unique(regimes_te):
  259|         m = regimes_te == reg
  260|         n_reg = int(m.sum())
  261|         if n_reg < 2 or len(np.unique(win[te][m])) < 2:
  262|             continue
  263|         reg_auc = float(roc_auc_score(win[te][m], base_proba[m]))
  264|         reg_meanrr = float(np.mean(rr[te][m]))
  265|         row = dict(regime=str(reg), n=n_reg, auc=round(reg_auc, 4), mean_rr=round(reg_meanrr, 4),
  266|                    pf=_pf(rr[te][m]))
  267|         regime_rows.append(row)
  268|         if n_reg >= min_oos_n and (best_regime is None or reg_auc > best_regime["auc"]):
  269|             best_regime = row
  270|     regime_rows.sort(key=lambda r: r["auc"], reverse=True)
  271| 
  272|     # ── §7 gate: statistical (ΔAUC ≥ gate) AND economic (selected net-rr > incumbent) AND N floor ──
  273|     contributions = []
  274|     contributions.append(dict(
  275|         track="path", auc=path_auc, matched_baseline=round(baseline_auc, 4),
  276|         delta=round(path_auc - baseline_auc, 4), sel_mean_rr=round(path_sel_rr, 4),
  277|         sel_n=path_sel_n, incumbent=incumbent,
  278|         passes=(path_auc >= baseline_auc + DELTA_GATE and path_sel_rr > incumbent and path_sel_n >= min_oos_n)))
  279|     if best_regime is not None:
  280|         contributions.append(dict(
  281|             track=f"regime:{best_regime['regime']}", auc=best_regime["auc"],
  282|             matched_baseline=round(baseline_auc, 4), delta=round(best_regime["auc"] - baseline_auc, 4),
  283|             sel_mean_rr=best_regime["mean_rr"], sel_n=best_regime["n"], incumbent=incumbent,
  284|             passes=(best_regime["auc"] >= baseline_auc + DELTA_GATE
  285|                     and best_regime["mean_rr"] > incumbent and best_regime["n"] >= min_oos_n)))
  286|     best_relabel = max(relabel.items(), key=lambda kv: kv[1])
  287|     bre = relabel_econ[best_relabel[0]]
  288|     contributions.append(dict(
  289|         track=f"relabel:{best_relabel[0]}", auc=best_relabel[1], matched_baseline=0.5,
  290|         delta=round(best_relabel[1] - 0.5, 4), sel_mean_rr=bre["sel_mean_rr"], sel_n=bre["sel_n"],
  291|         incumbent=incumbent,
  292|         passes=(best_relabel[1] >= 0.5 + DELTA_GATE and bre["sel_mean_rr"] > incumbent and bre["sel_n"] >= min_oos_n)))
  293| 
  294|     inst_pass = any(c["passes"] for c in contributions)
  295|     best = max(contributions, key=lambda c: c["delta"])
  296|     # best LEGIT (matched win-label) lift — for the §8 ROI realized figure (excludes leakage relabel)
  297|     legit_delta = max([c["delta"] for c in contributions if c["track"].startswith(("path", "regime"))],
  298|                       default=0.0)
  299| 
  300|     return dict(
  301|         instrument=inst, n_total=n, n_train=int(tr.size), n_test=int(te.size),
  302|         baseline_auc=round(baseline_auc, 4), baseline_test_mean_rr=round(base_te_meanrr, 4),
  303|         baseline_sel_mean_rr=round(base_sel_rr, 4), incumbent_rbar=incumbent,
  304|         relabel_auc=relabel, relabel_econ=relabel_econ, path_auc=path_auc, regimes=regime_rows,
  305|         contributions=contributions, best_track=best, legit_delta=round(legit_delta, 4),
  306|         instrument_pass=bool(inst_pass),
  307|     )

### scripts.research.phase0_economic_edge_diagnosis:load_full  (scripts/research/phase0_economic_edge_diagnosis.py:74-105)
   74| def load_full(path: Path):
   75|     """Return X[N,38], rr, win, ts, outcome, mfe, atr — all aligned. Reads the same
   76|     opportunity JSONL as edge_attribution_study.load but keeps outcome/mfe for relabeling."""
   77|     Xs, rr, win, ts, outc, mfe = [], [], [], [], [], []
   78|     with open(path, encoding="utf-8") as fh:
   79|         for line in fh:
   80|             line = line.strip()
   81|             if not line:
   82|                 continue
   83|             try:
   84|                 d = json.loads(line)
   85|             except json.JSONDecodeError:
   86|                 continue
   87|             f = d.get("features")
   88|             if not isinstance(f, dict) or "rr_achieved" not in d:
   89|                 continue
   90|             try:
   91|                 vec = [float(f[name]) for name in FEATURES]
   92|             except (KeyError, TypeError, ValueError):
   93|                 continue
   94|             r = d.get("rr_achieved")
   95|             if r is None:
   96|                 continue
   97|             Xs.append(vec); rr.append(float(r))
   98|             win.append(1 if float(r) > 0 else 0)
   99|             ts.append(str(d.get("timestamp", "")))
  100|             outc.append(str(d.get("outcome", "UNKNOWN")))
  101|             mfe.append(float(d.get("mfe", 0.0) or 0.0))
  102|     X = np.asarray(Xs, float)
  103|     atr = X[:, FEATURES.index("atr")] if X.size else np.asarray([])
  104|     return (X, np.asarray(rr, float), np.asarray(win, int), np.asarray(ts, object),
  105|             np.asarray(outc, object), np.asarray(mfe, float), atr)

### scripts.research.phase0_economic_edge_diagnosis:_auc_with_model  (scripts/research/phase0_economic_edge_diagnosis.py:124-129)
  124| def _auc_with_model(Xtr, ytr, Xte, yte):
  125|     m = HistGradientBoostingClassifier(random_state=SEED, max_iter=120)
  126|     m.fit(Xtr, ytr)
  127|     proba = m.predict_proba(Xte)[:, 1] if len(np.unique(ytr)) > 1 else np.full(len(Xte), 0.5)
  128|     auc = float(roc_auc_score(yte, proba)) if len(np.unique(yte)) > 1 else 0.5
  129|     return m, proba, auc

### scripts.research.phase0_economic_edge_diagnosis:_best_top_slice  (scripts/research/phase0_economic_edge_diagnosis.py:132-151)
  132| def _best_top_slice(proba, rr, min_n, fracs=(0.10, 0.05, 0.02, 0.01)):
  133|     """Tie a model's RANKING back to the ECONOMIC target: the best (highest mean net-rr)
  134|     top-by-probability slice with N >= min_n. This is the §7 'expectancy survives the gate
  135|     context' check — a model that predicts a leakage label but cannot *select* high-net-rr
  136|     trades fails here. Returns (mean_net_rr, n, frac)."""
  137|     order = np.argsort(-proba)
  138|     n = len(proba)
  139|     best = (-1e9, 0, 0.0)
  140|     for fr in fracs:
  141|         k = max(int(fr * n), 1)
  142|         if k < min_n:
  143|             continue
  144|         sel = order[:k]
  145|         mr = float(np.mean(rr[sel]))
  146|         if mr > best[0]:
  147|             best = (mr, k, fr)
  148|     if best[1] == 0:
  149|         k = max(min_n, 1)
  150|         best = (float(np.mean(rr[order[:k]])), k, k / n)
  151|     return best

### scripts.research.phase0_economic_edge_diagnosis:_cluster_path_stats  (scripts/research/phase0_economic_edge_diagnosis.py:155-177)
  155| def _cluster_path_stats(rr, outcome):
  156|     """8 path-stats for one cluster's TRAIN rows (no age/decay terms — those need
  157|     timestamps+decay config and are freshness, not outcome-discriminative)."""
  158|     n = len(rr)
  159|     if n == 0:
  160|         return [0.5, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0, 1.0]
  161|     mean_rr = float(np.mean(rr))
  162|     std_rr = float(np.std(rr))
  163|     win_rate = float(np.mean(rr >= 1.0))                                  # win_rate
  164|     neg = rr[rr < 0]
  165|     drawdown = float(abs(np.mean(neg))) if neg.size else 0.0             # historical_drawdown
  166|     stability = 1.0 - std_rr / (abs(mean_rr) + 1.0)                       # cluster_stability
  167|     sl = outcome == "SL_HIT"
  168|     failure_freq = float(np.mean(sl))                                     # failure_frequency
  169|     trap_freq = float(np.mean(sl & (rr < 0)))                            # trap_frequency
  170|     transition = float(np.mean(outcome == "TIMEOUT"))                     # transition_probability
  171|     # market_state_entropy: normalized Shannon entropy of outcome counts
  172|     vals, counts = np.unique(outcome, return_counts=True)
  173|     p = counts / counts.sum()
  174|     ent = float(-(p * np.log2(p)).sum())
  175|     max_ent = math.log2(max(len(vals), 2))
  176|     entropy = ent / max_ent if max_ent > 0 else 0.0
  177|     return [win_rate, mean_rr, drawdown, stability, failure_freq, trap_freq, transition, entropy]

### scripts.research.phase0_economic_edge_diagnosis:_ClusterStatStub.__init__  (scripts/research/phase0_economic_edge_diagnosis.py:185-195)
  185|     def __init__(self, cid, rr, outcome):
  186|         self.cluster_id = int(cid)
  187|         self.n_samples = len(rr)
  188|         self.mean_rr = float(np.mean(rr)) if len(rr) else 0.0
  189|         self.std_rr = float(np.std(rr)) if len(rr) else 0.0
  190|         self.win_rate = float(np.mean(rr >= 1.0)) if len(rr) else 0.5
  191|         sl = outcome == "SL_HIT"
  192|         self.trap_frequency = float(np.mean(sl & (rr < 0))) if len(rr) else 0.0
  193|         vals, counts = (np.unique(outcome, return_counts=True) if len(rr) else ([], []))
  194|         self.failure_modes = {str(v): int(c) for v, c in zip(vals, counts)}
  195|         self.staleness_days = 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.phase0_economic_edge_diagnosis:roi_translation  scripts/research/phase0_economic_edge_diagnosis.py:316  `def roi_translation(best_realized_delta: float, migration_cost_roi_pct):`  - AUC→expected R̄ lift→ROI via ROI ≈ N × R̄ × risk%. The AUC→R̄ map is an
- scripts.research.phase0_economic_edge_diagnosis:write_md  scripts/research/phase0_economic_edge_diagnosis.py:383  `def write_md(meta, results):`
- regime.market_state_cluster_engine:MarketStateClusterEngine.__init__  src/regime/market_state_cluster_engine.py:102  `def __init__(`
- scripts.research.phase0_economic_edge_diagnosis:_pf  scripts/research/phase0_economic_edge_diagnosis.py:310  `def _pf(rr):`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): _subsample

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4]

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


============================== PACKET D-0510 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0510 (tier D) - root scripts.research.phase_b_conditional_entropy:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _csv_map -> _load_candles -> _stat_to_dict -> _economic_confirm -> _print
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase_b_conditional_entropy:main  (scripts/research/phase_b_conditional_entropy.py:139-263)
  139| def main(argv: list[str] | None = None) -> int:
  140|     parser = argparse.ArgumentParser(prog="phase_b_conditional_entropy")
  141|     parser.add_argument("--config", default=DEFAULT_CONFIG)
  142|     parser.add_argument("--out", default="results/research/phase_b")
  143|     args = parser.parse_args(argv)
  144| 
  145|     cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
  146|     grid, sig, s2, s3 = cfg["grid"], cfg["significance"], cfg["stage2"], cfg["stage3"]
  147|     horizons = list(grid["horizons"])
  148|     csv_map = _csv_map(cfg)
  149|     if not csv_map:
  150|         safe_print("No CSVs matched the universe."); return 1
  151|     instruments = sorted(csv_map)
  152| 
  153|     fkw = dict(session_windows=grid["session_windows"], atr_period=int(grid["atr_period"]),
  154|                mom_lookback=int(grid["momentum_lookback"]), mom_eps=float(grid["momentum_eps"]))
  155| 
  156|     # Build per-instrument bar features once; cache candles for stage 3.
  157|     candles_by: dict[str, list] = {}
  158|     feats_by: dict[str, BarFeatures] = {}
  159|     for inst in instruments:
  160|         candles_by[inst] = _load_candles(csv_map[inst], inst)
  161|         feats_by[inst] = bar_features(candles_by[inst], **fkw)
  162|         safe_print(f"  loaded {inst}: {len(candles_by[inst])} candles")
  163| 
  164|     # ---- Stage 1: partition stats + permutation p per (instrument|pooled, horizon) ----
  165|     nperm = int(sig["n_permutations"])
  166|     statA: dict[str, PartitionStat] = {}
  167|     pA: dict[str, float] = {}
  168|     for inst in instruments:
  169|         for h in horizons:
  170|             labels, ups, _ = horizon_pairs(feats_by[inst], h)
  171|             st = partition_stat(labels, ups)
  172|             key = f"{inst}@{h}"
  173|             statA[key] = st
  174|             pA[key] = permutation_pvalue(labels, ups, nperm, seed_for(inst, h))
  175| 
  176|     statB: dict[str, PartitionStat] = {}
  177|     pB: dict[str, float] = {}
  178|     for h in horizons:
  179|         labels_all: list[str] = []
  180|         ups_all: list[int] = []
  181|         for inst in instruments:
  182|             labels, ups, _ = horizon_pairs(feats_by[inst], h)
  183|             labels_all.extend(labels); ups_all.extend(ups.tolist())
  184|         ups_arr = np.asarray(ups_all, dtype=np.int64)
  185|         st = partition_stat(labels_all, ups_arr)
  186|         key = f"POOLED@{h}"
  187|         statB[key] = st
  188|         pB[key] = permutation_pvalue(labels_all, ups_arr, nperm, seed_for("POOLED", h))
  189| 
  190|     # ---- BH within each family separately ----
  191|     alpha = float(sig["alpha"])
  192|     sigA = benjamini_hochberg(pA, alpha)
  193|     sigB = benjamini_hochberg(pB, alpha)
  194| 
  195|     # ---- Stage 2: candidate cells inside significant partitions ----
  196|     minn, floor = int(s2["min_cell_n"]), float(s2["direction_floor"])
  197|     famA = {k: _stat_to_dict(statA[k], p_value=pA[k], significant=(k in sigA),
  198|                              candidates=candidate_cells(statA[k], min_n=minn, dir_floor=floor)
  199|                              if k in sigA else [])
  200|             for k in sorted(statA)}
  201|     famB = {k: _stat_to_dict(statB[k], p_value=pB[k], significant=(k in sigB),
  202|                              candidates=candidate_cells(statB[k], min_n=minn, dir_floor=floor)
  203|                              if k in sigB else [])
  204|             for k in sorted(statB)}
  205| 
  206|     # ---- Stage 3: economic confirmation (per-instrument candidates only; pooled candidates
  207|     #      flagged for follow-up). Separate multiple-testing family. ----
  208|     s3_tests: list[dict] = []
  209|     s3_min = int(s3["min_cell_n"])
  210|     for key in sorted(sigA):
  211|         inst, h = key.split("@"); h = int(h)
  212|         for c in candidate_cells(statA[key], min_n=s3_min, dir_floor=floor):
  213|             res = _economic_confirm(candles_by[inst], feats_by[inst], h, c.cell,
  214|                                     majority_long=(c.p_up >= 0.5), s3=s3,
  215|                                     seed=seed_for("econ", inst, h, c.cell))
  216|             res.update(instrument=inst, horizon=h)
  217|             s3_tests.append(res)
  218| 
  219|     pockets: list[dict] = []
  220|     if s3_tests:
  221|         s3p = {f"{t['instrument']}@{t['horizon']}|{t['cell']}|{t['direction']}": t["p_raw"]
  222|                for t in s3_tests}
  223|         s3_surv = benjamini_hochberg(s3p, alpha)
  224|         eff = float(s3["effect_floor_r"])
  225|         for t in s3_tests:
  226|             tkey = f"{t['instrument']}@{t['horizon']}|{t['cell']}|{t['direction']}"
  227|             t["bh_significant"] = tkey in s3_surv
  228|             if t["bh_significant"] and abs(t["delta_expectancy"]) >= eff:
  229|                 pockets.append(t)
  230| 
  231|     report = {
  232|         "phase": "B1",
  233|         "grid": {k: grid[k] for k in ("horizons", "atr_period", "momentum_lookback",
  234|                                       "momentum_eps", "session_windows")},
  235|         "truth_standard": {"exit_model": s3["exit_model"], "round_trip_bps": s3["round_trip_bps"],
  236|                            "significance_permutations": nperm, "alpha": alpha,
  237|                            "stage2_min_cell_n": minn, "stage2_direction_floor": floor},
  238|         "family_A_per_instrument": famA,
  239|         "family_B_pooled": famB,
  240|         "stage3_economic": sorted(s3_tests, key=lambda t: (t["instrument"], t["horizon"], t["cell"])),
  241|         "pockets": pockets,
  242|         "summary": {
  243|             "n_partitions_A": len(statA), "n_significant_A": len(sigA),
  244|             "n_partitions_B": len(statB), "n_significant_B": len(sigB),
  245|             "n_stage3_candidates": len(s3_tests), "n_pockets": len(pockets),
  246|             "verdict": "POCKET_FOUND" if pockets else (
  247|                 "ENTROPY_LEAD_NO_ECON" if (sigA or sigB) else "NULL_NO_CONDITIONAL_EDGE"),
  248|             "doctrine": "a survivor is a PRE-REGISTERED OOS CANDIDATE, never an edge",
  249|         },
  250|     }
  251| 
  252|     out_dir = Path(args.out)
  253|     out_dir.mkdir(parents=True, exist_ok=True)
  254|     (out_dir / "phase_b_conditional_entropy.json").write_text(
  255|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  256|     manifest = {"generated_at": datetime.now(timezone.utc).isoformat(),
  257|                 "git_commit": _git_commit(), "config": args.config, "instruments": instruments}
  258|     (out_dir / "phase_b_manifest.json").write_text(
  259|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  260| 
  261|     _print(report)
  262|     safe_print(f"\n-> {out_dir / 'phase_b_conditional_entropy.json'}")
  263|     return 0

### scripts.research.phase_b_conditional_entropy:_csv_map  (scripts/research/phase_b_conditional_entropy.py:65-74)
   65| def _csv_map(cfg: dict) -> dict[str, str]:
   66|     uni = cfg["universe"]
   67|     data_dir = Path(uni["data_dir"])
   68|     keep = set(uni["instruments"])
   69|     out: dict[str, str] = {}
   70|     for p in sorted(data_dir.glob(uni["pattern"])):
   71|         inst = p.stem.split("_")[0]
   72|         if inst in keep:
   73|             out[inst] = str(p)
   74|     return out

### scripts.research.phase_b_conditional_entropy:_load_candles  (scripts/research/phase_b_conditional_entropy.py:57-62)
   57| def _load_candles(csv_path: str, instrument: str) -> list:
   58|     from runtime.backtest_v2 import CandleLoader   # the one proven primitive (like the runner)
   59|     candles = list(CandleLoader(csv_path, instrument).stream())
   60|     for i, c in enumerate(candles):
   61|         c.index = i
   62|     return candles

### scripts.research.phase_b_conditional_entropy:_stat_to_dict  (scripts/research/phase_b_conditional_entropy.py:78-92)
   78| def _stat_to_dict(stat: PartitionStat, *, p_value: float, significant: bool,
   79|                   candidates: list) -> dict:
   80|     return {
   81|         "n": stat.n,
   82|         "p_up": stat.p_up,
   83|         "h_unconditional": stat.h_unconditional,
   84|         "h_conditional": stat.h_conditional,
   85|         "information_gain": stat.information_gain,
   86|         "p_value": round(p_value, 6),
   87|         "bh_significant": significant,
   88|         "n_cells": len(stat.cells),
   89|         "candidate_cells": [
   90|             {"cell": c.cell, "n": c.n, "p_up": c.p_up, "h_cell": c.h_cell} for c in candidates
   91|         ],
   92|     }

### scripts.research.phase_b_conditional_entropy:_economic_confirm  (scripts/research/phase_b_conditional_entropy.py:96-136)
   96| def _economic_confirm(candles: list, feats: BarFeatures, horizon: int, cell: str,
   97|                       majority_long: bool, s3: dict, seed: int) -> dict:
   98|     labels, ups, idx = horizon_pairs(feats, horizon)
   99|     cost = CostModel(float(s3["round_trip_bps"]))
  100|     direction = "long" if majority_long else "short"
  101|     mf = int(s3["max_forward"])
  102|     hyp: list[float] = []
  103|     ctrl: list[float] = []
  104|     rng = np.random.default_rng(seed)
  105|     for lab, t in zip(labels, idx.tolist()):
  106|         if lab != cell:
  107|             continue
  108|         atr_t = float(feats.atrs[t])
  109|         if atr_t <= 0.0:
  110|             continue
  111|         future = candles[t + 1: t + 1 + mf]
  112|         if not future:
  113|             continue
  114|         base = dict(instrument="_", timestamp=candles[t].timestamp, entry_index=t,
  115|                     entry=float(feats.closes[t]), sl_atr_mult=float(s3["sl_atr_mult"]),
  116|                     tp_atr_mult=float(s3["tp_atr_mult"]), atr=atr_t)
  117|         sig_h = Signal(direction=direction, **base)
  118|         o_h = forward_walk(sig_h, future, max_forward=mf, exit_model=s3["exit_model"])
  119|         hyp.append(cost.net_rr(o_h.rr_achieved, base["entry"], base["sl_atr_mult"] * atr_t))
  120|         cdir = "long" if int(rng.integers(0, 2)) == 1 else "short"
  121|         sig_c = Signal(direction=cdir, **base)
  122|         o_c = forward_walk(sig_c, future, max_forward=mf, exit_model=s3["exit_model"])
  123|         ctrl.append(cost.net_rr(o_c.rr_achieved, base["entry"], base["sl_atr_mult"] * atr_t))
  124| 
  125|     eh = float(np.mean(hyp)) if hyp else 0.0
  126|     ec = float(np.mean(ctrl)) if ctrl else 0.0
  127|     delta = eh - ec
  128|     if delta >= 0:
  129|         p_one = permutation_p_value(hyp, ctrl, int(s3["n_permutations"]), seed)
  130|     else:
  131|         p_one = permutation_p_value(ctrl, hyp, int(s3["n_permutations"]), seed)
  132|     return {
  133|         "cell": cell, "direction": direction, "n": len(hyp),
  134|         "expectancy_hypothesis": round(eh, 4), "expectancy_control": round(ec, 4),
  135|         "delta_expectancy": round(delta, 4), "p_raw": round(min(1.0, 2 * p_one), 6),
  136|     }

### scripts.research.phase_b_conditional_entropy:_print  (scripts/research/phase_b_conditional_entropy.py:269-290)
  269| def _print(report: dict) -> None:
  270|     safe_print("\nPHASE B1 — conditional-entropy map (lower H = more predictable; "
  271|                "IG>0 + significant = partition carries info)\n")
  272|     hdr = f"| {'Partition':14s} | {'n':>7s} | {'p_up':>6s} | {'H|part':>7s} | {'IG':>8s} | {'perm_p':>7s} | {'BH sig':6s} |"
  273|     sep = "|" + "-" * 16 + "|" + "-" * 9 + "|" + "-" * 8 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 9 + "|" + "-" * 8 + "|"
  274|     for fam_name, fam in (("Family A (per-instrument)", report["family_A_per_instrument"]),
  275|                           ("Family B (pooled)", report["family_B_pooled"])):
  276|         safe_print(fam_name); safe_print(hdr); safe_print(sep)
  277|         for k in sorted(fam):
  278|             r = fam[k]
  279|             safe_print(f"| {k:14s} | {r['n']:7d} | {r['p_up']:.4f} | {r['h_conditional']:7.4f} | "
  280|                        f"{r['information_gain']:+8.5f} | {r['p_value']:7.4f} | "
  281|                        f"{('YES' if r['bh_significant'] else '-'):6s} |")
  282|         safe_print(sep)
  283|     s = report["summary"]
  284|     safe_print(f"\nsignificant partitions: A={s['n_significant_A']}/{s['n_partitions_A']}  "
  285|                f"B={s['n_significant_B']}/{s['n_partitions_B']}  "
  286|                f"stage3_candidates={s['n_stage3_candidates']}  pockets={s['n_pockets']}")
  287|     safe_print(f"VERDICT: {s['verdict']}")
  288|     for p in report["pockets"]:
  289|         safe_print(f"  [POCKET] {p['instrument']}@{p['horizon']} {p['cell']} {p['direction']} "
  290|                    f"dE={p['delta_expectancy']:+.3f} (PRE-REGISTERED OOS CANDIDATE, not an edge)")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.conditional_entropy_grid:bar_features  src/research/conditional_entropy_grid.py:86  `def bar_features(`
- research.conditional_entropy_grid:horizon_pairs  src/research/conditional_entropy_grid.py:114  `def horizon_pairs(feats: BarFeatures, horizon: int) -> tuple[list[str], np.ndarray, np.ndarray]:`  - For a horizon h, return (cell_labels, up[int8], bar_index) over valid bars where the
- research.conditional_entropy_grid:partition_stat  src/research/conditional_entropy_grid.py:164  `def partition_stat(labels: Sequence[str], ups: np.ndarray) -> PartitionStat:`
- research.conditional_entropy_grid:permutation_pvalue  src/research/conditional_entropy_grid.py:189  `def permutation_pvalue(labels: Sequence[str], ups: np.ndarray, n_permutations: int, seed: int) -> float:`  - Label-permutation test of the PARTITION's information gain. Null = direction is
- research.conditional_entropy_grid:seed_for  src/research/conditional_entropy_grid.py:185  `def seed_for(*parts) -> int:`
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.conditional_entropy_grid:candidate_cells  src/research/conditional_entropy_grid.py:232  `def candidate_cells(stat: PartitionStat, *, min_n: int, dir_floor: float) -> list[CellStat]:`  - Cells inside a (significant) partition worth interpreting: powered + directional.
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.qualification:permutation_p_value  src/research/qualification.py:107  `def permutation_p_value(`  - One-sided two-sample permutation test: P(perm mean-diff >= observed) under the

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], ?.stream[2], research.contracts.Signal, research.costs.CostModel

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


============================== PACKET D-0511 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0511 (tier D) - root scripts.research.phase_d_exit_grid:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _harvest_universe -> _harvest_spine -> _run_population -> _load_candles -> _records_from_entries -> _print -> _pct
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase_d_exit_grid:main  (scripts/research/phase_d_exit_grid.py:145-201)
  145| def main(argv: list[str] | None = None) -> int:
  146|     parser = argparse.ArgumentParser(prog="phase_d_exit_grid")
  147|     parser.add_argument("--config", default=DEFAULT_CONFIG)
  148|     parser.add_argument("--out", default="results/research/phase_d")
  149|     args = parser.parse_args(argv)
  150| 
  151|     cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
  152|     os.environ["RESEARCH_SPINE_CONFIG"] = args.config   # spine block read by ProductionSpineSource
  153|     instruments = cfg["universe"]["instruments"]
  154|     cost = CostModel(float(cfg["costs"]["round_trip_bps"]))
  155|     sl_grid = list(cfg["grid"]["sl_atr_mults"])
  156|     tp_grid = list(cfg["grid"]["tp_atr_mults"])
  157|     warmup = int(cfg["harness"]["warmup"])
  158|     window = int(cfg["harness"]["window_size"])
  159|     atr_period = int(cfg["entry_sources"]["atr_period"])
  160|     hyp = get_hypothesis(cfg["entry_sources"]["universe_hypothesis"])
  161| 
  162|     def harvest_universe(inst, candles):
  163|         return _harvest_universe(hyp, candles, warmup, window)
  164| 
  165|     from research.adapters.spine_signal_source import ProductionSpineSource
  166|     spine_source = ProductionSpineSource()
  167| 
  168|     def harvest_spine(inst, candles):
  169|         return _harvest_spine(inst, candles, atr_period, spine_source)
  170| 
  171|     universe = _run_population("universe", harvest_universe, instruments, cfg, cost, sl_grid, tp_grid)
  172|     spine = _run_population("spine", harvest_spine, instruments, cfg, cost, sl_grid, tp_grid)
  173| 
  174|     report = {
  175|         "phase": "D1+D2",
  176|         "truth_standard": {"exit_model": cfg["forward_walk"]["exit_model"],
  177|                            "round_trip_bps": cfg["costs"]["round_trip_bps"],
  178|                            "max_forward": cfg["forward_walk"]["max_forward"],
  179|                            "oos_split": cfg["oos"]["split"]},
  180|         "grid_axes": {"sl_atr_mults": sl_grid, "tp_atr_mults": tp_grid, "incumbent": [1.0, 2.0]},
  181|         "populations": {"universe": universe, "spine": spine},
  182|         "summary": {
  183|             "universe_regime": universe["regime"],
  184|             "universe_max_recoverable_E": universe["verdict"]["max_recoverable_E"],
  185|             "universe_has_lead": universe["verdict"]["has_lead"],
  186|             "spine_regime": spine["regime"],
  187|             "spine_has_lead": spine["verdict"]["has_lead"],
  188|             "doctrine": "only E>0 AND OOS counts as success; else risk/cost engineering, never alpha",
  189|         },
  190|     }
  191|     out_dir = Path(args.out)
  192|     out_dir.mkdir(parents=True, exist_ok=True)
  193|     (out_dir / "phase_d_exit_grid.json").write_text(
  194|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  195|     (out_dir / "phase_d_manifest.json").write_text(
  196|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  197|                     "git_commit": _git_commit(), "config": args.config}, sort_keys=True, indent=2),
  198|         encoding="utf-8")
  199|     _print(report)
  200|     safe_print(f"\n-> {out_dir / 'phase_d_exit_grid.json'}")
  201|     return 0

### scripts.research.phase_d_exit_grid:_harvest_universe  (scripts/research/phase_d_exit_grid.py:62-70)
   62| def _harvest_universe(hyp, candles, warmup: int, window_size: int) -> list[Entry]:
   63|     out: list[Entry] = []
   64|     n = len(candles)
   65|     for i in range(warmup, n):
   66|         lo = max(0, i - window_size + 1)
   67|         window = candles[lo:i + 1]
   68|         for s in hyp.detect(window, {}, {"instrument": "_"}):
   69|             out.append(Entry(entry_index=i, entry=s.entry, direction=s.direction, atr=s.atr))
   70|     return out

### scripts.research.phase_d_exit_grid:_harvest_spine  (scripts/research/phase_d_exit_grid.py:73-81)
   73| def _harvest_spine(instrument: str, candles, atr_period: int, source) -> list[Entry]:
   74|     out: list[Entry] = []
   75|     for idx, se in sorted(source.entries(instrument).items()):
   76|         if idx < 1 or idx >= len(candles):
   77|             continue
   78|         a = research_atr(candles[max(0, idx - atr_period):idx + 1], atr_period)
   79|         if a > 0:
   80|             out.append(Entry(entry_index=idx, entry=se.entry, direction=se.direction, atr=a))
   81|     return out

### scripts.research.phase_d_exit_grid:_run_population  (scripts/research/phase_d_exit_grid.py:110-142)
  110| def _run_population(name: str, harvest_fn, instruments, cfg, cost, sl_grid, tp_grid) -> dict:
  111|     es = cfg["entry_sources"]
  112|     mf = int(cfg["forward_walk"]["max_forward"])
  113|     per_inst_grid: dict[str, dict] = {}
  114|     per_inst_n: dict[str, int] = {}
  115|     pooled_records: list[dict] = []
  116|     for inst in instruments:
  117|         csv = str(Path(cfg["universe"]["data_dir"]) / f"{inst}_M15.csv")
  118|         if not Path(csv).exists():
  119|             continue
  120|         candles = _load_candles(csv, inst)
  121|         entries = harvest_fn(inst, candles)
  122|         per_inst_n[inst] = len(entries)
  123|         if not entries:
  124|             continue
  125|         pooled_records.extend(_records_from_entries(entries, candles, cost, mf))
  126|         per_inst_grid[inst] = sweep_instrument(
  127|             entries, candles, sl_grid=sl_grid, tp_grid=tp_grid,
  128|             max_forward=mf, cost=cost, oos_split=float(cfg["oos"]["split"]))
  129|         safe_print(f"  [{name}] {inst}: entries={len(entries)}")
  130|     decomp = _expectancy_decomposition(pooled_records)
  131|     ceil = ceilings(pooled_records, decomp, widest_sl=float(cfg["ceiling"]["widest_sl_for_min_cost"]),
  132|                     bps=float(cfg["costs"]["round_trip_bps"]))
  133|     pooled = pool_cells(per_inst_grid, sl_grid, tp_grid)
  134|     vd = verdict(pooled)
  135|     loss = _loss_mechanisms(pooled_records)
  136|     return {
  137|         "n_total": len(pooled_records), "per_instrument_n": per_inst_n,
  138|         "regime": ceil["regime"], "ceiling": ceil,
  139|         "expectancy_decomposition": decomp,
  140|         "loss_mechanisms_top": loss[:4],
  141|         "grid": pooled, "verdict": vd,
  142|     }

### scripts.research.phase_d_exit_grid:_load_candles  (scripts/research/phase_d_exit_grid.py:54-59)
   54| def _load_candles(csv: str, instrument: str) -> list:
   55|     from runtime.backtest_v2 import CandleLoader
   56|     candles = list(CandleLoader(csv, instrument).stream())
   57|     for i, c in enumerate(candles):
   58|         c.index = i
   59|     return candles

### scripts.research.phase_d_exit_grid:_records_from_entries  (scripts/research/phase_d_exit_grid.py:84-107)
   84| def _records_from_entries(entries: list[Entry], candles, cost: CostModel, max_forward: int) -> list[dict]:
   85|     """Forensics-shaped per-trade records at the INCUMBENT (sl=1,tp=2) geometry, for the D1 ceilings."""
   86|     recs: list[dict] = []
   87|     for e in entries:
   88|         if e.atr <= 0:
   89|             continue
   90|         future = candles[e.entry_index + 1: e.entry_index + 1 + max_forward]
   91|         if not future:
   92|             continue
   93|         sig = Signal(instrument="_", timestamp=candles[e.entry_index].timestamp, entry_index=e.entry_index,
   94|                      direction=e.direction, entry=e.entry, sl_atr_mult=1.0, tp_atr_mult=2.0, atr=e.atr)
   95|         ib = forward_walk(sig, future, max_forward=max_forward, exit_model="intrabar_fixed")
   96|         co = forward_walk(sig, future, max_forward=max_forward, exit_model="close_only")
   97|         exc = horizon_excursion(sig, future, max_forward=max_forward)
   98|         risk = 1.0 * e.atr
   99|         net_ib = cost.net_rr(ib.rr_achieved, e.entry, risk)
  100|         recs.append({
  101|             "rr_gross_intrabar": ib.rr_achieved, "rr_net_intrabar": round(net_ib, 6),
  102|             "rr_net_close_only": round(cost.net_rr(co.rr_achieved, e.entry, risk), 6),
  103|             "outcome_intrabar": ib.outcome, "outcome_close_only": co.outcome,
  104|             "max_favorable_excursion_r": exc["mfe_r"], "entry": e.entry, "atr": e.atr,
  105|             "damage_source": _classify(ib, co, net_ib),
  106|         })
  107|     return recs

### scripts.research.phase_d_exit_grid:_print  (scripts/research/phase_d_exit_grid.py:211-245)
  211| def _print(report: dict) -> None:
  212|     for pop in ("universe", "spine"):
  213|         p = report["populations"][pop]
  214|         c = p["ceiling"]
  215|         struct = c["structural_upper_bound"]
  216|         perfect = c["perfect_information_upper_bound"]
  217|         v_entries = (None if (struct is None or perfect in (None, 0))
  218|                      else max(0.0, 1.0 - (struct / perfect)) if perfect > 0 else None)
  219|         safe_print(f"\n{'='*70}\nPHASE D — {pop.upper()}  (n={p['n_total']})")
  220|         if c["regime"] == "ALPHA":
  221|             safe_print("REGIME: ALPHA (ceiling positive — grid may search for a realizable fraction)")
  222|         else:
  223|             safe_print("REGIME: ENGINEERING (alpha ceiling non-positive — grid results are "
  224|                        "cost/risk shaping ONLY, never alpha)")
  225|         safe_print(f"  STRUCTURAL UPPER BOUND      : "
  226|                    f"{'n/a' if struct is None else f'{struct:+.4f} R'}")
  227|         safe_print(f"  PERFECT INFORMATION CEILING : "
  228|                    f"{'n/a' if perfect is None else f'{perfect:+.4f} R'}")
  229|         safe_print(f"  REALITY GAP                 : "
  230|                    f"{'n/a' if c['reality_gap'] is None else f'{c['reality_gap']:+.4f} R'}")
  231|         safe_print(f"  CEILING UTILIZATION         : {_pct(c['ceiling_utilization'])}")
  232|         safe_print(f"  INTERPRETATION  value lost to entries: {_pct(v_entries)}  "
  233|                    f"value lost to exits: {'n/a' if v_entries is None else f'{100*(1-v_entries):.0f}%'}")
  234|         d = p["expectancy_decomposition"]
  235|         safe_print(f"  decomposition: E_gross={d.get('expectancy_gross')} "
  236|                    f"E_net={d.get('expectancy_net')} cost_drag={d.get('cost_drag_rr')}")
  237|         vd = p["verdict"]
  238|         safe_print(f"  GRID: incumbent {vd['incumbent_cell']} E_oos={vd['incumbent_expectancy_oos']}  "
  239|                    f"best {vd['best_cell']} E_oos={vd['best_expectancy_oos']}  "
  240|                    f"max_recoverable_E={vd['max_recoverable_E']}")
  241|         safe_print(f"  VERDICT: {'LEAD(S) ' + str(vd['leads']) if vd['has_lead'] else 'NO LEAD'} "
  242|                    f"(success = E>0 IS&OOS + sign-consistent)")
  243|     s = report["summary"]
  244|     safe_print(f"\n{'='*70}\nSUMMARY: universe={s['universe_regime']}/lead={s['universe_has_lead']}  "
  245|                f"spine={s['spine_regime']}/lead={s['spine_has_lead']}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- research.exit_grid:sweep_instrument  src/research/exit_grid.py:85  `def sweep_instrument(entries: Sequence[Entry], candles: Sequence, *,`  - Per-(sl,tp) cell metrics for one instrument, split IS/OOS chronologically by entry_index.
- research.forensics:_expectancy_decomposition  src/research/forensics.py:144  `def _expectancy_decomposition(records) -> dict:`
- research.exit_grid:ceilings  src/research/exit_grid.py:182  `def ceilings(records: Sequence[dict], decomposition: dict, *, widest_sl: float, bps: float) -> dict:`  - The four recoverable-value quantities + regime classification. `records` are forensics
- research.exit_grid:pool_cells  src/research/exit_grid.py:113  `def pool_cells(per_instrument: dict, sl_grid, tp_grid) -> dict:`  - per_instrument = {inst: sweep_instrument(...)}. For each cell, pool IS/OOS expectancy as the
- research.exit_grid:verdict  src/research/exit_grid.py:146  `def verdict(pooled: dict) -> dict:`  - Strict bar: a lead requires E_IS>0 AND E_OOS>0 AND sign-consistent (>= majority).
- research.forensics:_loss_mechanisms  src/research/forensics.py:201  `def _loss_mechanisms(records) -> list[dict]:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
TRIVIAL (omitted, <= 4 lines): _pct

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.entries[4], ?.net_rr[3], ?.stream[2], research.contracts.Signal, research.costs.CostModel, research.exit_grid.Entry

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


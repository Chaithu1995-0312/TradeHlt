EPIC-86 TIER D batch 87 (wave D3): 11 flows, ~1366 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0170 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0170 (tier D) - root scripts.analysis.purge_delay_scan:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): post_purge_analysis -> _parse_horizons [i] -> add_forward_returns [i] -> forward_return_summary [i] -> _baseline
- Called from: scripts.analysis.purge_delay_scan:_main_second_low, scripts.analysis.purge_delay_scan:main
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.purge_delay_scan:post_purge_analysis  (scripts/analysis/purge_delay_scan.py:264-369)
  264| def post_purge_analysis(df: pd.DataFrame, setups: pd.DataFrame,
  265|                         bar_minutes: float = 15) -> pd.DataFrame:
  266|     r"""Extract exact 8-bar post-window for each second-low purge event and compute metrics.
  267| 
  268|     Uses positional indexing (``iloc``) to avoid inclusive-endpoint off-by-one errors
  269|     that ``df.loc[purge_time : purge_time + 2h]`` would produce (9 bars instead of 8).
  270| 
  271|     Validates:
  272|     * exactly 8 bars in the window
  273|     * first bar timestamp == purge_time + bar_minutes
  274|     * last bar timestamp  == purge_time + 8 * bar_minutes
  275| 
  276|     Invalid windows are flagged (window_valid=False) rather than producing silent bad metrics.
  277| 
  278|     Metrics computed (for a LOWER purge / BUY bias):
  279|         post_high          — highest high in the 8-bar window
  280|         post_low           — lowest low  in the 8-bar window
  281|         post_close         — close of the 8th bar (2h after purge)
  282|         mfe                — maximum favourable excursion = post_high - purge_low
  283|         mae                — maximum adverse   excursion = purge_low - post_low
  284|         close_displacement — post_close - purge_low  (positive = price above purge low)
  285|         time_to_high_min   — minutes from purge_time to the bar containing post_high
  286|         time_to_low_min    — minutes from purge_time to the bar containing post_low
  287|     """
  288|     N_POST = 8
  289|     step = pd.Timedelta(minutes=bar_minutes)
  290|     purge_col = "purge_low"
  291|     post_rows = []
  292| 
  293|     for _, row in setups.iterrows():
  294|         purge_time = row["purge_time"]
  295|         purge_low = row["purge_price"]
  296| 
  297|         # Locate the purge bar's positional index.
  298|         try:
  299|             purge_pos = df.index.get_loc(purge_time)
  300|         except (KeyError, TypeError):
  301|             post_rows.append({
  302|                 "purge_time": purge_time, purge_col: purge_low,
  303|                 "window_valid": False, "window_n_bars": 0,
  304|                 "window_msg": "purge_time_not_found_in_df",
  305|             })
  306|             continue
  307| 
  308|         # Handle potential duplicate timestamps (keep first occurrence).
  309|         if isinstance(purge_pos, slice):
  310|             purge_pos = purge_pos.start
  311|         elif isinstance(purge_pos, np.ndarray):
  312|             purge_pos = int(np.flatnonzero(purge_pos)[0])
  313| 
  314|         # Slice: iloc[pos+1 : pos+1+N_POST] = exactly N_POST bars after (excluding) purge bar.
  315|         if purge_pos + 1 + N_POST > len(df):
  316|             actual = len(df) - purge_pos - 1
  317|             post_rows.append({
  318|                 "purge_time": purge_time, purge_col: purge_low,
  319|                 "window_valid": False, "window_n_bars": max(0, actual),
  320|                 "window_msg": f"insufficient_bars_after_purge_need_{N_POST}_got_{actual}",
  321|             })
  322|             continue
  323| 
  324|         post = df.iloc[purge_pos + 1: purge_pos + 1 + N_POST]
  325| 
  326|         # --- Validation ---
  327|         valid = True
  328|         msg = "ok"
  329|         if len(post) != N_POST:
  330|             valid = False
  331|             msg = f"expected_{N_POST}_bars_got_{len(post)}"
  332|         elif post.index[0] != purge_time + step:
  333|             valid = False
  334|             msg = "first_bar_offset_mismatch"
  335|         elif post.index[-1] != purge_time + N_POST * step:
  336|             valid = False
  337|             msg = "last_bar_offset_mismatch"
  338| 
  339|         # --- Metrics (computed regardless of validity for debugging) ---
  340|         post_high = float(post["high"].max())
  341|         post_low = float(post["low"].min())
  342|         post_close = float(post["close"].iloc[-1])
  343|         mfe = post_high - purge_low          # max favourable  (for BUY)
  344|         mae = purge_low - post_low            # max adverse     (for BUY)
  345|         close_disp = post_close - purge_low   # close displacement
  346| 
  347|         # Time to extreme (minutes from purge bar).
  348|         tth = int((post["high"].idxmax() - purge_time).total_seconds() / 60.0)
  349|         ttl = int((post["low"].idxmin() - purge_time).total_seconds() / 60.0)
  350| 
  351|         post_rows.append({
  352|             "purge_time": purge_time,
  353|             purge_col: purge_low,
  354|             "level_2nd": row.get("level", np.nan),
  355|             "purge_depth_price": row.get("purge_depth_price", np.nan),
  356|             "purge_depth_atr": row.get("purge_depth_atr", np.nan),
  357|             "window_valid": valid,
  358|             "window_msg": msg,
  359|             "post_high": post_high,
  360|             "post_low": post_low,
  361|             "post_close": post_close,
  362|             "mfe": mfe,
  363|             "mae": mae,
  364|             "close_displacement": close_disp,
  365|             "time_to_high_min": tth,
  366|             "time_to_low_min": ttl,
  367|         })
  368| 
  369|     return pd.DataFrame(post_rows)

### scripts.analysis.purge_delay_scan:_parse_horizons  (scripts/analysis/purge_delay_scan.py:372-383)
  372| def _parse_horizons(spec: str, bar_minutes: float) -> list[tuple[str, float, int]]:
  373|     """'1,2,4,24' (hours) -> [(label, hours, bars), ...] with bars inferred from timeframe."""
  374|     out = []
  375|     for tok in spec.split(","):
  376|         tok = tok.strip()
  377|         if not tok:
  378|             continue
  379|         h = float(tok)
  380|         bars = max(1, int(round(h * 60.0 / bar_minutes)))
  381|         label = f"{int(h // 24)}d" if h >= 24 and h % 24 == 0 else f"{h:g}h"
  382|         out.append((label, h, bars))
  383|     return out

### scripts.analysis.purge_delay_scan:add_forward_returns  (scripts/analysis/purge_delay_scan.py:386-410)
  386| def add_forward_returns(df: pd.DataFrame, setups: pd.DataFrame,
  387|                         horizons: list[tuple[str, float, int]]) -> pd.DataFrame:
  388|     """Direction-adjusted % return from the ENTRY bar to each horizon (mark-to-market)."""
  389|     close = df["close"].to_numpy()
  390|     n = len(df)
  391|     entry_pos = setups["entry_pos"].to_numpy()
  392|     entry_px = setups["entry_price"].to_numpy()
  393|     is_buy = (setups["signal"] == "BUY").to_numpy()
  394|     atr_frac = setups["atr_frac_entry"].to_numpy()
  395| 
  396|     for label, _h, bars in horizons:
  397|         col = np.full(len(setups), np.nan)
  398|         for i in range(len(setups)):
  399|             e = int(entry_pos[i])
  400|             fut = e + bars
  401|             if e >= n or fut >= n or np.isnan(entry_px[i]):
  402|                 continue
  403|             raw = close[fut] / entry_px[i] - 1.0
  404|             col[i] = (raw if is_buy[i] else -raw) * 100.0
  405|         setups[f"ret_{label}"] = col
  406|         # ATR-normalized R-multiple = fractional move / (ATR_at_entry / entry_px).
  407|         with np.errstate(divide="ignore", invalid="ignore"):
  408|             r = (col / 100.0) / np.where((atr_frac > 0), atr_frac, np.nan)
  409|         setups[f"ret_R_{label}"] = r
  410|     return setups

### scripts.analysis.purge_delay_scan:forward_return_summary  (scripts/analysis/purge_delay_scan.py:424-456)
  424| def forward_return_summary(df: pd.DataFrame, setups: pd.DataFrame,
  425|                            horizons: list[tuple[str, float, int]]) -> pd.DataFrame:
  426|     """Per (direction, horizon): signal stats + direction-matched all-bars baseline + edge."""
  427|     close = df["close"].to_numpy()
  428|     n_buy = int((setups["signal"] == "BUY").sum())
  429|     n_sell = int((setups["signal"] == "SELL").sum())
  430|     tot = n_buy + n_sell
  431|     rows = []
  432|     for label, _h, bars in horizons:
  433|         col = f"ret_{label}"
  434|         long_mean, up, down = _baseline(close, bars)
  435|         for direction in ("BUY", "SELL", "ALL"):
  436|             if direction == "ALL":
  437|                 sub = setups[col].dropna()
  438|                 base_mean = (n_buy * long_mean + n_sell * (-long_mean)) / tot if tot else np.nan
  439|                 base_win = (n_buy * up + n_sell * down) / tot if tot else np.nan
  440|             else:
  441|                 sub = setups.loc[setups["signal"] == direction, col].dropna()
  442|                 base_mean = long_mean if direction == "BUY" else -long_mean
  443|                 base_win = up if direction == "BUY" else down
  444|             if sub.empty:
  445|                 rows.append({"dir": direction, "horizon": label, "n": 0, "mean%": np.nan,
  446|                              "median%": np.nan, "win%": np.nan, "base_mean%": round(base_mean, 3),
  447|                              "base_win%": round(base_win, 1), "edge%": np.nan})
  448|                 continue
  449|             rows.append({
  450|                 "dir": direction, "horizon": label, "n": int(len(sub)),
  451|                 "mean%": round(float(sub.mean()), 3), "median%": round(float(sub.median()), 3),
  452|                 "win%": round(float((sub > 0).mean()) * 100.0, 1),
  453|                 "base_mean%": round(base_mean, 3), "base_win%": round(base_win, 1),
  454|                 "edge%": round(float(sub.mean()) - base_mean, 3),
  455|             })
  456|     return pd.DataFrame(rows)

### scripts.analysis.purge_delay_scan:_baseline  (scripts/analysis/purge_delay_scan.py:413-421)
  413| def _baseline(close: np.ndarray, bars: int) -> tuple[float, float, float]:
  414|     """All-bars forward drift: (long_mean%, P(up)%, P(down)%)."""
  415|     if bars >= len(close):
  416|         return np.nan, np.nan, np.nan
  417|     a = close[bars:] / close[:-bars] - 1.0
  418|     a = a[~np.isnan(a)]
  419|     if a.size == 0:
  420|         return np.nan, np.nan, np.nan
  421|     return a.mean() * 100.0, (a > 0).mean() * 100.0, (a < 0).mean() * 100.0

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


============================== PACKET D-0172 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0172 (tier D) - root scripts.analysis.purge_slice:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_corpus -> _instrument -> add_terciles -> slice_report -> _meta -> _recommend
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.purge_slice:main  (scripts/analysis/purge_slice.py:188-200)
  188| def main(argv: list[str] | None = None) -> int:
  189|     ap = argparse.ArgumentParser(description="Conditional meta-analysis of the purge event corpus.")
  190|     ap.add_argument("--glob", default="data/*_setups_reversion.csv", help="Setups CSV glob.")
  191|     ap.add_argument("--min-n", type=int, default=30, help="Min events per instrument-cell to count (default 30).")
  192|     ap.add_argument("--top", type=int, default=10, help="Top-N slices to rank (default 10).")
  193|     args = ap.parse_args(argv)
  194| 
  195|     df = load_corpus(args.glob)
  196|     df = add_terciles(df)
  197|     instruments = sorted(df["instrument"].unique())
  198|     print(f"Corpus: {len(df):,} events across {len(instruments)} instruments: {', '.join(instruments)}")
  199|     slice_report(df, args.min_n, args.top)
  200|     return 0

### scripts.analysis.purge_slice:load_corpus  (scripts/analysis/purge_slice.py:49-57)
   49| def load_corpus(pattern: str) -> pd.DataFrame:
   50|     frames = []
   51|     for p in sorted(glob.glob(pattern)):
   52|         d = pd.read_csv(p)
   53|         d["instrument"] = _instrument(p)
   54|         frames.append(d)
   55|     if not frames:
   56|         raise SystemExit(f"No files matched {pattern!r}. Run purge_delay_scan.py first.")
   57|     return pd.concat(frames, ignore_index=True)

### scripts.analysis.purge_slice:add_terciles  (scripts/analysis/purge_slice.py:60-76)
   60| def add_terciles(df: pd.DataFrame) -> pd.DataFrame:
   61|     """atr_tercile from the global volatility rank; pen_tercile per-instrument."""
   62|     def atr_t(v):
   63|         if pd.isna(v):
   64|             return np.nan
   65|         return "low" if v < 1 / 3 else ("high" if v > 2 / 3 else "mid")
   66|     df["atr_tercile"] = df["atr_pctile"].map(atr_t)
   67| 
   68|     df["pen_tercile"] = pd.Series(pd.NA, index=df.index, dtype="object")
   69|     for inst, g in df.groupby("instrument"):
   70|         vals = g["pen_atr"]
   71|         try:
   72|             labels = pd.qcut(vals, 3, labels=["low", "mid", "high"]).astype("object")
   73|             df.loc[g.index, "pen_tercile"] = labels
   74|         except (ValueError, IndexError):
   75|             pass  # too few distinct values for this instrument -> leave NA
   76|     return df

### scripts.analysis.purge_slice:slice_report  (scripts/analysis/purge_slice.py:111-185)
  111| def slice_report(df: pd.DataFrame, min_n: int, top_n: int) -> None:
  112|     rcols = {h: f"ret_R_{h}" for h in HORIZONS if f"ret_R_{h}" in df.columns}
  113|     horizons = [h for h in HORIZONS if h in rcols]
  114| 
  115|     # ---- Unsliced sanity: meta over ALL events (reproduces unconditional per-inst means) ----
  116|     print("=" * 92)
  117|     print("UNCONDITIONAL (all events) meta -- equal-weight instrument mean R:")
  118|     base = {h: _meta(df, rcols[h], min_n) for h in horizons}
  119|     print("  " + " | ".join(
  120|         f"{h}: mean_R={base[h]['mean_R']:+.3f} k/N={base[h]['k']}/{base[h]['N']}"
  121|         for h in horizons if base[h]))
  122|     print()
  123| 
  124|     rows = []  # for Top-N (one per dimension/bucket/horizon)
  125|     for dim in DIMENSIONS:
  126|         buckets = [b for b in df[dim].dropna().unique()]
  127|         # keep a stable, meaningful order
  128|         order = {"low": 0, "mid": 1, "high": 2, "BUY": 0, "SELL": 1,
  129|                  "Asia": 0, "London": 1, "Overlap": 2, "NY": 3, "Late": 4}
  130|         buckets = sorted(buckets, key=lambda b: order.get(b, 99))
  131| 
  132|         print("-" * 92)
  133|         print(f"DIMENSION: {dim}")
  134|         header = f"{'bucket':<10}" + "".join(f"{h:>18}" for h in horizons)
  135|         print(header)
  136|         print(f"{'':<10}" + "".join(f"{'meanR  k/N':>18}" for _ in horizons))
  137| 
  138|         for b in buckets:
  139|             sub = df[df[dim] == b]
  140|             metas = {h: _meta(sub, rcols[h], min_n) for h in horizons}
  141|             # temporal sign-stability across horizons (dominant sign count)
  142|             signs = [np.sign(metas[h]["mean_R"]) for h in horizons if metas[h]]
  143|             if signs:
  144|                 dom = 1 if sum(s > 0 for s in signs) >= sum(s < 0 for s in signs) else -1
  145|                 stability = sum(1 for s in signs if s == dom)
  146|             else:
  147|                 stability = 0
  148|             cells = []
  149|             for h in horizons:
  150|                 m = metas[h]
  151|                 if m is None:
  152|                     cells.append(f"{'--':>18}")
  153|                     continue
  154|                 cells.append(f"{m['mean_R']:+.3f} {m['k']}/{m['N']:>2}".rjust(18))
  155|                 rows.append({
  156|                     "condition": f"{dim}={b} @{h}",
  157|                     "k": m["k"], "N": m["N"], "kN": m["k"] / m["N"],
  158|                     "mean_R": m["mean_R"], "median_R": m["median_R"],
  159|                     "between_SD": m["between_SD"], "median_n": m["median_n"],
  160|                     "stability": stability,
  161|                 })
  162|             print(f"{str(b):<10}" + "".join(cells) + f"   [sign-stability {stability}/{len(horizons)}]")
  163|         print()
  164| 
  165|     # ---- Top-N: three-tier ranking (consistency -> magnitude -> evidence), stability tiebreak ----
  166|     ranked = sorted(
  167|         rows,
  168|         key=lambda r: (r["kN"], abs(r["mean_R"]), r["median_n"], r["stability"]),
  169|         reverse=True,
  170|     )[:top_n]
  171| 
  172|     print("=" * 92)
  173|     print(f"TOP {top_n} CONDITIONAL SLICES  (ranked: consistency k/N -> |mean R| -> median n)")
  174|     print(f"{'#':>2}  {'condition':<24}{'k/N':>6}{'mean_R':>9}{'med_R':>8}"
  175|           f"{'btwSD':>8}{'stab':>6}{'med_n':>7}  recommendation")
  176|     for i, r in enumerate(ranked, 1):
  177|         rec = _recommend(r["kN"], r["N"], r["stability"], r["median_n"], min_n)
  178|         print(f"{i:>2}  {r['condition']:<24}{r['k']}/{r['N']:<3}{r['mean_R']:>+9.3f}"
  179|               f"{r['median_R']:>+8.3f}{r['between_SD']:>8.3f}"
  180|               f"{r['stability']:>4}/{len(horizons)}{r['median_n']:>7}  {rec}")
  181|     print()
  182|     print("NOTE: descriptive / hypothesis-generating ONLY. Unit = ATR-normalized R-multiple.")
  183|     print("      Cross-instrument consistency (k/N) is the anti-dredge filter, not magnitude.")
  184|     print("      Recommendation is capped at 'Candidate' (for pre-registration + OOS). Nothing acts")
  185|     print("      on this table. continuation mode = exact per-event sign-flip of these slices.")

### scripts.analysis.purge_slice:_meta  (scripts/analysis/purge_slice.py:79-100)
   79| def _meta(sub: pd.DataFrame, col: str, min_n: int) -> dict | None:
   80|     """Meta-analysis of instrument-level mean R for one slice at one horizon."""
   81|     means, ns = [], []
   82|     for _inst, g in sub.groupby("instrument"):
   83|         vals = g[col].dropna()
   84|         if len(vals) < min_n:
   85|             continue
   86|         means.append(float(vals.mean()))
   87|         ns.append(len(vals))
   88|     if not means:
   89|         return None
   90|     means = np.array(means)
   91|     ns = np.array(ns)
   92|     N = len(means)
   93|     return {
   94|         "k": int((means > 0).sum()),
   95|         "N": N,
   96|         "mean_R": float(means.mean()),          # equal-weight across instruments
   97|         "median_R": float(np.median(means)),
   98|         "between_SD": float(means.std(ddof=1)) if N > 1 else 0.0,
   99|         "median_n": int(np.median(ns)),
  100|     }

### scripts.analysis.purge_slice:_recommend  (scripts/analysis/purge_slice.py:103-108)
  103| def _recommend(kN: float, N: int, stability: int, median_n: int, min_n: int) -> str:
  104|     if N >= 6 and kN >= 7 / 8 and stability >= 3 and median_n >= min_n:
  105|         return "Candidate"
  106|     if N >= 5 and kN >= 6 / 8 and stability >= 2:
  107|         return "Watch"
  108|     return "Ignore"
TRIVIAL (omitted, <= 4 lines): _instrument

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


============================== PACKET D-0173 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0173 (tier D) - root scripts.analysis.python_source_static_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): code_loc -> count_pattern_hits [i] -> internal_import_names [i] -> entry_point_markers [i] -> is_main_guard -> top_level_execution [i]
- Called from: scripts.analysis.python_source_static_census:analyze_file

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.python_source_static_census:code_loc  (scripts/analysis/python_source_static_census.py:107-129)
  107| def code_loc(text: str) -> int:
  108|     """
  109|     Approximate source LOC:
  110|     count non-empty, non-comment physical lines.
  111| 
  112|     Important:
  113|     This is NOT authoritative cloc LOC.
  114|     cloc reconciliation is performed separately.
  115|     """
  116|     count = 0
  117| 
  118|     for line in text.splitlines():
  119|         stripped = line.strip()
  120| 
  121|         if not stripped:
  122|             continue
  123| 
  124|         if stripped.startswith("#"):
  125|             continue
  126| 
  127|         count += 1
  128| 
  129|     return count

### scripts.analysis.python_source_static_census:internal_import_names  (scripts/analysis/python_source_static_census.py:153-177)
  153| def internal_import_names(imports: list[str]) -> list[str]:
  154|     internal = []
  155| 
  156|     for name in imports:
  157|         normalized = name.lstrip(".")
  158| 
  159|         if (
  160|             normalized == "src"
  161|             or normalized.startswith("src.")
  162|             or normalized == "scripts"
  163|             or normalized.startswith("scripts.")
  164|             or normalized == "config_layer"
  165|             or normalized.startswith("config_layer.")
  166|             or normalized == "core"
  167|             or normalized.startswith("core.")
  168|             or normalized == "engines"
  169|             or normalized.startswith("engines.")
  170|             or normalized == "features"
  171|             or normalized.startswith("features.")
  172|             or normalized == "runtime"
  173|             or normalized.startswith("runtime.")
  174|         ):
  175|             internal.append(name)
  176| 
  177|     return sorted(set(internal))

### scripts.analysis.python_source_static_census:entry_point_markers  (scripts/analysis/python_source_static_census.py:232-244)
  232| def entry_point_markers(tree: ast.Module) -> list[str]:
  233|     markers = set()
  234| 
  235|     for node in tree.body:
  236|         if is_main_guard(node):
  237|             markers.add("__main__")
  238| 
  239|     for node in ast.walk(tree):
  240|         if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
  241|             if node.name in {"main", "cli", "run", "serve", "worker"}:
  242|                 markers.add(f"function:{node.name}")
  243| 
  244|     return sorted(markers)

### scripts.analysis.python_source_static_census:is_main_guard  (scripts/analysis/python_source_static_census.py:214-229)
  214| def is_main_guard(node: ast.AST) -> bool:
  215|     if not isinstance(node, ast.If):
  216|         return False
  217| 
  218|     test = node.test
  219| 
  220|     return (
  221|         isinstance(test, ast.Compare)
  222|         and isinstance(test.left, ast.Name)
  223|         and test.left.id == "__name__"
  224|         and len(test.ops) == 1
  225|         and isinstance(test.ops[0], ast.Eq)
  226|         and len(test.comparators) == 1
  227|         and isinstance(test.comparators[0], ast.Constant)
  228|         and test.comparators[0].value == "__main__"
  229|     )

### scripts.analysis.python_source_static_census:top_level_execution  (scripts/analysis/python_source_static_census.py:180-211)
  180| def top_level_execution(tree: ast.Module) -> bool:
  181|     """
  182|     Detect executable module-level statements.
  183| 
  184|     Imports, definitions, assignments, and docstrings do not count.
  185|     __main__ guards count separately as entry-point markers.
  186|     """
  187| 
  188|     passive_nodes = (
  189|         ast.Import,
  190|         ast.ImportFrom,
  191|         ast.FunctionDef,
  192|         ast.AsyncFunctionDef,
  193|         ast.ClassDef,
  194|         ast.Assign,
  195|         ast.AnnAssign,
  196|     )
  197| 
  198|     for node in tree.body:
  199|         if isinstance(node, passive_nodes):
  200|             continue
  201| 
  202|         if isinstance(node, ast.Expr):
  203|             if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
  204|                 continue
  205| 
  206|         if is_main_guard(node):
  207|             continue
  208| 
  209|         return True
  210| 
  211|     return False
TRIVIAL (omitted, <= 4 lines): count_pattern_hits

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


============================== PACKET D-0175 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0175 (tier D) - root scripts.analysis.query_decision_atlas:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _rel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.query_decision_atlas:main  (scripts/analysis/query_decision_atlas.py:46-169)
   46| def main() -> int:
   47|     import duckdb
   48| 
   49|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
   50|     ap.add_argument("--atlas", default="results/decision_atlas")
   51|     ap.add_argument("--top", type=int, default=20)
   52|     ap.add_argument("--horizon", type=int, default=20)
   53|     ap.add_argument("--sql", help="Run one ad-hoc query against the atlas views and exit.")
   54|     args = ap.parse_args()
   55| 
   56|     d = ROOT / args.atlas
   57|     if not (d / "transition_decision.parquet").exists():
   58|         print(f"no atlas at {d} -- run build_decision_atlas.py first")
   59|         return 1
   60| 
   61|     con = duckdb.connect()
   62|     for t in ("transition_decision", "episode", "envelope_bar", "excursion"):
   63|         con.execute(f"create view {t} as select * from {_rel(d, t)}")
   64| 
   65|     if args.sql:
   66|         con.execute(args.sql).df().to_string(sys.stdout)
   67|         print()
   68|         return 0
   69| 
   70|     H, N = args.horizon, args.top
   71| 
   72|     print("=== decision mix (what the decision rows actually are) ===")
   73|     print(con.execute("""
   74|         select decision_class, is_self_transition,
   75|                count(*) as n,
   76|                count(direction) as with_direction
   77|         from transition_decision
   78|         group by 1,2 order by n desc
   79|     """).df().to_string(index=False))
   80| 
   81|     print("\n=== by decision type (from -> to, reason_family) ===")
   82|     print(con.execute("""
   83|         select from_state, to_state, reason_family, decision_class, count(*) as n,
   84|                count(direction) as directional
   85|         from transition_decision group by 1,2,3,4 order by n desc
   86|     """).df().to_string(index=False))
   87| 
   88|     print(f"\n=== TOP {N} MARKET decisions by fav_minus_adv @H{H} ===")
   89|     print("(CLOCK resets, self-transitions and direction-less terminations excluded)")
   90|     top = con.execute(f"""
   91|         select d.decision_id, d.ts, d.from_state || '->' || d.to_state as decision,
   92|                d.direction, d.episode_id, d.bars_to_prior_decision as gap_bars,
   93|                e.fav_minus_adv, e.fav_exc, e.adv_exc, e.spans_gap,
   94|                d.parent_crt_state, d.htf_state
   95|         from transition_decision d join excursion e using (decision_id)
   96|         where e.horizon = {H} and d.decision_class = 'MARKET'
   97|           and not d.is_self_transition and d.direction is not null
   98|           and e.fav_minus_adv is not null
   99|         order by e.fav_minus_adv desc limit {N}
  100|     """).df()
  101|     print(top.to_string(index=False))
  102| 
  103|     conc = con.execute(f"""
  104|         with t as (
  105|           select d.episode_id, e.fav_minus_adv
  106|           from transition_decision d join excursion e using (decision_id)
  107|           where e.horizon = {H} and d.decision_class = 'MARKET'
  108|             and not d.is_self_transition and d.direction is not null
  109|             and e.fav_minus_adv is not null
  110|           order by e.fav_minus_adv desc limit {N}
  111|         )
  112|         select count(*) as rows, count(distinct episode_id) as distinct_episodes
  113|         from t
  114|     """).df()
  115|     r, ep = int(conc.iloc[0]["rows"]), int(conc.iloc[0]["distinct_episodes"])
  116|     print(f"\n  CONCENTRATION: the top {r} rows come from {ep} distinct episode(s).")
  117|     if ep <= 3:
  118|         print(f"  -> This ranking is a fact about {ep} event(s), not a population.")
  119| 
  120|     print(f"\n=== per-state summary @H{H} (entry decisions only, with power) ===")
  121|     print(con.execute(f"""
  122|         select d.to_state as entered,
  123|                count(*) as n,
  124|                count(distinct d.episode_id) as episodes,
  125|                round(median(e.fav_minus_adv), 3) as fav_minus_adv_median,
  126|                round(median(e.fav_exc), 3) as fav_median,
  127|                round(median(e.adv_exc), 3) as adv_median,
  128|                case when count(*) < 30 then 'INSUFFICIENT' else 'WEAK' end as power
  129|         from transition_decision d join excursion e using (decision_id)
  130|         where e.horizon = {H} and d.decision_class = 'MARKET'
  131|           and not d.is_self_transition and d.direction is not null
  132|         group by 1 order by n desc
  133|     """).df().to_string(index=False))
  134| 
  135|     print("\n=== engine EXPANSION episodes (the E1..E4 objects) ===")
  136|     print(con.execute("""
  137|         select episode_id, entry_ts, bars, direction, net_atr, right_censored,
  138|                resolver_agree_bars, resolver_lag_bars
  139|         from episode where state = 'EXPANSION' order by entry_ts
  140|     """).df().to_string(index=False))
  141| 
  142|     print("\n=== resolver lag: where the two constructions agree on a state ===")
  143|     print(con.execute("""
  144|         select state, count(*) as episodes,
  145|                sum(case when resolver_agree_bars > 0 then 1 else 0 end) as episodes_with_agreement,
  146|                min(resolver_lag_bars) as min_lag, max(resolver_lag_bars) as max_lag
  147|         from episode group by 1 order by episodes desc
  148|     """).df().to_string(index=False))
  149| 
  150|     print("\n=== top disagreement episodes (bars where engine != resolver) ===")
  151|     print(con.execute("""
  152|         select b.episode_id, any_value(b.engine_state) as engine_state,
  153|                count(*) as bars,
  154|                sum(case when b.agree = false then 1 else 0 end) as disagree_bars,
  155|                round(100.0 * sum(case when b.agree = false then 1 else 0 end) / count(*), 1) as pct
  156|         from envelope_bar b group by 1
  157|         having disagree_bars > 0 order by disagree_bars desc limit 10
  158|     """).df().to_string(index=False))
  159| 
  160|     print("\n=== dwell check: decisions are entry bars, not occupancy ===")
  161|     print(con.execute("""
  162|         select engine_state,
  163|                count(*) as occupancy_bars,
  164|                sum(case when bars_since_entry = 0 then 1 else 0 end) as entry_bars
  165|         from envelope_bar group by 1 order by occupancy_bars desc
  166|     """).df().to_string(index=False))
  167| 
  168|     print("\nDESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  169|     return 0
TRIVIAL (omitted, <= 4 lines): _rel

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


============================== PACKET D-0190 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0190 (tier D) - root scripts.analysis.schema_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _audit_csvs -> _read_csv_schema
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.schema_audit:main  (scripts/analysis/schema_audit.py:57-75)
   57| def main() -> None:
   58|     ap = argparse.ArgumentParser(description="Audit schema consistency across outputs")
   59|     ap.add_argument("--root", help="Root to scan for *_trades.csv")
   60|     ap.add_argument("--csv", help="Single trades CSV to check")
   61|     args = ap.parse_args()
   62| 
   63|     if args.root:
   64|         _audit_csvs(args.root)
   65|     if args.csv:
   66|         name, ver = _read_csv_schema(args.csv)
   67|         print(f"\n[CSV] {args.csv}")
   68|         print(f"  schema_name={name} schema_version={ver}")
   69|         if name == "trade_record" and ver == SCHEMA_VERSION:
   70|             print("  PASS")
   71|         else:
   72|             print("  FAIL")
   73| 
   74|     if not any([args.root, args.csv]):
   75|         ap.print_help()

### scripts.analysis.schema_audit:_audit_csvs  (scripts/analysis/schema_audit.py:34-54)
   34| def _audit_csvs(root: str) -> None:
   35|     print(f"\n[CSV] Scanning {root} ...")
   36|     count = 0
   37|     mism = 0
   38|     for dirpath, _, filenames in os.walk(root):
   39|         for fn in filenames:
   40|             if not fn.endswith("_trades.csv"):
   41|                 continue
   42|             path = os.path.join(dirpath, fn)
   43|             name, ver = _read_csv_schema(path)
   44|             count += 1
   45|             ok = (name == "trade_record" and ver == SCHEMA_VERSION)
   46|             if not ok:
   47|                 mism += 1
   48|                 print(f"  FAIL {path} schema_name={name} schema_version={ver}")
   49|     if count == 0:
   50|         print("  No trades CSVs found.")
   51|     elif mism == 0:
   52|         print(f"  PASS {count} CSVs (schema_name=trade_record, version={SCHEMA_VERSION})")
   53|     else:
   54|         print(f"  FAIL {mism}/{count} CSVs mismatched")

### scripts.analysis.schema_audit:_read_csv_schema  (scripts/analysis/schema_audit.py:22-31)
   22| def _read_csv_schema(csv_path: str) -> tuple[Optional[str], Optional[str]]:
   23|     try:
   24|         with open(csv_path, "r", newline="") as f:
   25|             reader = csv.DictReader(f)
   26|             first = next(reader, None)
   27|             if not first:
   28|                 return None, None
   29|             return first.get("schema_name"), first.get("schema_version")
   30|     except Exception:
   31|         return None, None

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


============================== PACKET D-0193 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0193 (tier D) - root scripts.analysis.semantic_layer_validation:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _bar_evidence -> _latching_analysis [i] -> _cooccurrence [i] -> _wick_analysis [i] -> _rule_selected_examples [i]
- Called from: scripts.analysis.semantic_layer_validation:_contradiction_scan, scripts.analysis.semantic_layer_validation:main
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.semantic_layer_validation:_bar_evidence  (scripts/analysis/semantic_layer_validation.py:185-196)
  185| def _bar_evidence(r: pd.Series, extra: tuple = ()) -> dict:
  186|     d = {"timestamp": _native(r["timestamp"]),
  187|          "open": _native(r["open"]), "high": _native(r["high"]),
  188|          "low": _native(r["low"]), "close": _native(r["close"]),
  189|          "volume": _native(r["volume"]),
  190|          "body_size": _native(r["body_size"]), "candle_range": _native(r["candle_range"]),
  191|          "body_ratio": _native(r["body_ratio"]),
  192|          "upper_wick": _native(r["upper_wick"]), "lower_wick": _native(r["lower_wick"])}
  193|     for c in extra:
  194|         if c in r.index:
  195|             d[c] = _native(r[c])
  196|     return d

### scripts.analysis.semantic_layer_validation:_latching_analysis  (scripts/analysis/semantic_layer_validation.py:280-308)
  280| def _latching_analysis(w: pd.DataFrame, col: str) -> dict:
  281|     """Is this feature an EVENT (fires once) or a LEVEL STATE (re-fires while a condition holds)?"""
  282|     s = w[col]
  283|     nz = (s != 0)
  284|     fresh = nz & (s != s.shift(1))
  285|     runs = []
  286|     cur = 0
  287|     for v in s:
  288|         if v != 0:
  289|             cur += 1
  290|         else:
  291|             if cur:
  292|                 runs.append(cur)
  293|             cur = 0
  294|     if cur:
  295|         runs.append(cur)
  296|     return {
  297|         "feature": col,
  298|         "nonzero_bars": int(nz.sum()),
  299|         "nonzero_pct": _native(100.0 * nz.sum() / len(w)),
  300|         "fresh_transitions": int(fresh.sum()),
  301|         "fresh_pct_of_nonzero": _native(100.0 * fresh.sum() / max(1, nz.sum())),
  302|         "latched_continuations": int(nz.sum() - fresh.sum()),
  303|         "latched_pct_of_nonzero": _native(100.0 * (nz.sum() - fresh.sum()) / max(1, nz.sum())),
  304|         "run_count": len(runs),
  305|         "run_mean": _native(float(np.mean(runs))) if runs else None,
  306|         "run_median": _native(float(np.median(runs))) if runs else None,
  307|         "run_max": int(max(runs)) if runs else None,
  308|     }

### scripts.analysis.semantic_layer_validation:_cooccurrence  (scripts/analysis/semantic_layer_validation.py:311-337)
  311| def _cooccurrence(w: pd.DataFrame) -> dict:
  312|     n = len(w)
  313| 
  314|     def pair(a_desc, a, b_desc, b):
  315|         a, b = a.fillna(False), b.fillna(False)
  316|         both = int((a & b).sum())
  317|         return {"a": a_desc, "b": b_desc,
  318|                 "a_count": int(a.sum()), "b_count": int(b.sum()), "both": both,
  319|                 "both_pct_of_window": _native(100.0 * both / n),
  320|                 "p_b_given_a_pct": _native(100.0 * both / max(1, int(a.sum()))),
  321|                 "p_b_baseline_pct": _native(100.0 * int(b.sum()) / n)}
  322| 
  323|     return {
  324|         "bos_x_displacement": pair("break_of_structure != 0", w["break_of_structure"] != 0,
  325|                                    "displacement_flag == 1", w["displacement_flag"] == 1),
  326|         "sweep_x_retest": pair("sweep_detected == 1", w["sweep_detected"] == 1,
  327|                                "retest_flag == 1", w["retest_flag"] == 1),
  328|         "sweep_x_bos": pair("liquidity_sweep != 0", w["liquidity_sweep"] != 0,
  329|                             "break_of_structure != 0", w["break_of_structure"] != 0),
  330|         "volume_spike_x_displacement": pair("volume_spike == 1", w["volume_spike"] == 1,
  331|                                             "displacement_flag == 1", w["displacement_flag"] == 1),
  332|         "highvol_regime_x_top_decile_range": pair(
  333|             "volatility_regime == 2", w["volatility_regime"] == 2,
  334|             "candle_range in top decile", w["candle_range"] > w["candle_range"].quantile(0.90)),
  335|         "double_sweep_x_bos": pair("double_sweep == 1", w["double_sweep"] == 1,
  336|                                    "break_of_structure != 0", w["break_of_structure"] != 0),
  337|     }

### scripts.analysis.semantic_layer_validation:_wick_analysis  (scripts/analysis/semantic_layer_validation.py:340-353)
  340| def _wick_analysis(w: pd.DataFrame) -> dict:
  341|     rng = w["candle_range"].replace(0, np.nan)
  342|     dom = w[["upper_wick", "lower_wick"]].max(axis=1) / rng
  343|     asym = (w["upper_wick"] - w["lower_wick"]) / rng
  344|     return {
  345|         "dominant_wick_fraction_of_range": _distribution(dom),
  346|         "wick_asymmetry_upper_minus_lower_over_range": _distribution(asym),
  347|         "bars_single_wick_gt_50pct_range": int((dom > 0.5).sum()),
  348|         "pct_single_wick_gt_50pct_range": _native(100.0 * (dom > 0.5).sum() / len(w)),
  349|         "bars_single_wick_gt_70pct_range": int((dom > 0.7).sum()),
  350|         "pct_single_wick_gt_70pct_range": _native(100.0 * (dom > 0.7).sum() / len(w)),
  351|         "note": "upper_wick / lower_wick are production-computed but absent from "
  352|                 "CANONICAL_FEATURES; this quantifies what the 39-dim vector cannot express.",
  353|     }

### scripts.analysis.semantic_layer_validation:_rule_selected_examples  (scripts/analysis/semantic_layer_validation.py:356-377)
  356| def _rule_selected_examples(w: pd.DataFrame, name: str, cfg: dict) -> dict:
  357|     """Examples chosen by EXPLICIT RULE, never hand-picked."""
  358|     s = pd.to_numeric(w[name], errors="coerce")
  359|     ex = {}
  360|     extra = ("atr", "disp_strength", "trend_bias", "break_of_structure", "liquidity_sweep",
  361|              "volatility_regime", "retest_flag", "retest_depth", "volume_ratio", "rsi_14")
  362|     if s.notna().any():
  363|         ex["best_rule"] = "argmax of the feature's own value"
  364|         ex["best"] = _bar_evidence(w.loc[s.idxmax()], extra + (name,))
  365|         med = s.median()
  366|         ex["typical_rule"] = f"bar nearest the median ({med:.6g})"
  367|         ex["typical"] = _bar_evidence(w.loc[(s - med).abs().idxmin()], extra + (name,))
  368|         if name in BINARY_FEATURES or name in CATEGORICAL_FEATURES:
  369|             chg = w.index[s != s.shift(1)]
  370|             if len(chg) > 1:
  371|                 ex["borderline_rule"] = "first state transition in the window"
  372|                 ex["borderline"] = _bar_evidence(w.loc[chg[1]], extra + (name,))
  373|         else:
  374|             ex["borderline_rule"] = "bar nearest the 90th percentile (upper activation edge)"
  375|             ex["borderline"] = _bar_evidence(
  376|                 w.loc[(s - s.quantile(0.90)).abs().idxmin()], extra + (name,))
  377|     return ex
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.semantic_layer_validation:_native  scripts/analysis/semantic_layer_validation.py:82  `def _native(v):`
- scripts.analysis.semantic_layer_validation:_distribution  scripts/analysis/semantic_layer_validation.py:99  `def _distribution(s: pd.Series) -> dict:`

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


============================== PACKET D-0195 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0195 (tier D) - root scripts.analysis.session_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): oracle_source_hash -> build_artifact [i]
- Called from: scripts.analysis.session_certification:main, scripts.analysis.session_certification:run_battery

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.session_certification:build_artifact  (scripts/analysis/session_certification.py:449-521)
  449| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  450|     from features.feature_schema import CANONICAL_FEATURES
  451| 
  452|     return {
  453|         "_doc": "M12B canonical FeaturePipeline session certification ONLY.",
  454|         "schema_version": "2.0",  # 2.0 (2026-07-31): rewritten for FM-052 v4.0 (was 1.0, v3.0-era)
  455|         "generated_at": datetime.now(timezone.utc).isoformat(),
  456|         "session_program": "M12B",
  457|         "TARGET_FEATURE": "session",
  458|         "checkpoint": checkpoint["counts"],
  459|         "intended_quantity": (
  460|             "int8 canonical FM-052 v4.0 session code: a window model over "
  461|             "feature_pipeline.session_windows_utc (defaults ASIA=[0,9) LONDON=[7,16) "
  462|             "NEWYORK=[12,21), half-open, precedence OVERLAP(London&NY) > NEWYORK > LONDON > "
  463|             "ASIA > CLOSED) applied to hour_of_day, NOT the v3.0 3-value hour partition; "
  464|             "invalid/NaT timestamps fail upstream during hour_of_day int8 cast; no "
  465|             "session-specific fallback"
  466|         ),
  467|         "dependency_classification": "EXECUTABLE_REUSE_HOUR_OF_DAY_IDENTITY",
  468|         "CURRENT_DAG_DEPS": ["hour_of_day"],
  469|         "IMPLEMENTATION_REUSE": "hour_of_day column",
  470|         "EXECUTABLE_DATAFLOW_DEPENDENCY": "hour_of_day column",
  471|         "GOVERNED_SEMANTIC_ROOT": "hour_of_day (itself timestamp wall-clock hour)",
  472|         "CERTIFICATION_AUTHORITY_DEPENDENCY": "hour_of_day (CORRECTED 2026-07-31: was 'timestamp only', "
  473|         "which contradicted the DAG's own declared session.depends_on=[hour_of_day] -- both the "
  474|         "ontology (FM-052) and feature_dag_layers.py already agreed on hour_of_day before this "
  475|         "probe was rewritten to match)",
  476|         "exact_piecewise_function": {
  477|             "0": "0<=h<9 and not (7<=h<16 and 12<=h<21)",
  478|             "1": "7<=h<16 and not (12<=h<21)",
  479|             "2": "12<=h<21 and not (7<=h<16)",
  480|             "3": "7<=h<16 and 12<=h<21",
  481|             "4": "not (0<=h<9) and not (7<=h<16) and not (12<=h<21)",
  482|             "labels": {"0": "ASIA", "1": "LONDON", "2": "NEWYORK", "3": "OVERLAP", "4": "CLOSED"},
  483|         },
  484|         "boundary_table": {
  485|             str(h): int(oracle_session_code_from_hour(h)) for h in range(24)
  486|         },
  487|         "dtype": "int8",
  488|         "domain": [0, 1, 2, 3, 4],
  489|         "timezone_semantics": "NO timezone conversion; wall-clock hour of stored datetime",
  490|         "invalid_timestamp_policy": (
  491|             "NaT/invalid fails at hour extraction/int8 cast; no session soft path"
  492|         ),
  493|         "oracle_implementation_identity_hash": battery["oracle_source_sha256"],
  494|         "oracle_independence_statement": (
  495|             "oracle_session uses per-element Timestamp→pydatetime.hour and explicit "
  496|             "if/elif branches over hardcoded window bounds only; no FeaturePipeline, np.where, "
  497|             "SESSION_MAP, SESSION_ORDINAL, CRT/live/backtest session helpers, pipeline columns, "
  498|             "or the live feature_pipeline.session_windows_utc config"
  499|         ),
  500|         "probes": battery,
  501|         "deferred_encoding_debts": [
  502|             "RESOLVED 2026-07-22 (v4.0 migration): SESSION_MAP london=0/newyork=1/asian=2 no "
  503|             "longer permutes the pipeline's Asia=0/London=1/NY=2 -- SESSION_MAP is now derived "
  504|             "from the single-owner session_classifier.SESSION_NAME_TO_ORDINAL, so it and the "
  505|             "pipeline necessarily agree (see the encoding_isolation/parity probe above, which "
  506|             "asserts parity rather than the old divergence).",
  507|             "dashboard SESSION_LABELS 1.0/2.0/3.0 vs pipeline 0/1/2/3/4 -- STILL OPEN, not "
  508|             "re-audited by this rewrite.",
  509|             "CRT/live/backtest string or config-window session paths not certified here -- "
  510|             "STILL OPEN; this probe certifies only the canonical FeaturePipeline column.",
  511|         ],
  512|         "PER_NODE_VERDICT": battery["overall_verdict"],
  513|         "PRODUCTION_BEHAVIOR_CHANGED": "NO",
  514|         "CANONICAL_VECTOR_DIMENSION": len(CANONICAL_FEATURES),
  515|         "authority": (
  516|             "research/governance only — descriptive certification; grants no runtime authority (§6.5)"
  517|         ),
  518|         "scope_boundary": (
  519|             "canonical FeaturePipeline session only; trend_strength_z/volatility_regime untouched"
  520|         ),
  521|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.session_certification:oracle_session_code_from_hour  scripts/analysis/session_certification.py:57  `def oracle_session_code_from_hour(hour: int) -> np.int8:`  - Explicit branch classification against the FM-052 v4.0 window model. Fails on
TRIVIAL (omitted, <= 4 lines): oracle_source_hash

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


============================== PACKET D-0197 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0197 (tier D) - root scripts.analysis.session_cost_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_trades -> analyse -> _session_from_hour -> print_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.session_cost_audit:main  (scripts/analysis/session_cost_audit.py:126-136)
  126| def main() -> None:
  127|     if len(sys.argv) < 2:
  128|         print(f"Usage: {sys.argv[0]} <BNBUSDT_trades.csv>")
  129|         sys.exit(1)
  130|     path = sys.argv[1]
  131|     if not Path(path).exists():
  132|         print(f"ERROR: file not found: {path}")
  133|         sys.exit(1)
  134|     trades = load_trades(path)
  135|     stats  = analyse(trades)
  136|     print_report(stats, path)

### scripts.analysis.session_cost_audit:load_trades  (scripts/analysis/session_cost_audit.py:20-25)
   20| def load_trades(path: str) -> list[dict]:
   21|     rows = []
   22|     with open(path, newline="", encoding="utf-8") as f:
   23|         for row in csv.DictReader(f):
   24|             rows.append(row)
   25|     return rows

### scripts.analysis.session_cost_audit:analyse  (scripts/analysis/session_cost_audit.py:45-75)
   45| def analyse(trades: list[dict]) -> dict:
   46|     sessions: dict[str, dict] = defaultdict(lambda: {
   47|         "trades": 0, "wins": 0, "losses": 0,
   48|         "gross_rr": 0.0, "net_rr": 0.0,
   49|         "slippage_pips": 0.0, "spread_pips": 0.0,
   50|     })
   51| 
   52|     for t in trades:
   53|         try:
   54|             hour = int(float(t.get("hour_of_day", -1)))
   55|         except (TypeError, ValueError):
   56|             hour = -1
   57|         sess = _session_from_hour(hour) if hour >= 0 else "UNKNOWN"
   58|         s = sessions[sess]
   59|         s["trades"] += 1
   60| 
   61|         net = float(t.get("pnl_rr_net", 0) or 0)
   62|         raw = float(t.get("pnl_rr_raw", 0) or 0)
   63|         slip = float(t.get("slippage_pips", 0) or 0)
   64|         sprd = float(t.get("spread_pips", 0) or 0)
   65| 
   66|         s["gross_rr"]      += raw
   67|         s["net_rr"]        += net
   68|         s["slippage_pips"] += slip
   69|         s["spread_pips"]   += sprd
   70|         if net > 0:
   71|             s["wins"] += 1
   72|         else:
   73|             s["losses"] += 1
   74| 
   75|     return dict(sessions)

### scripts.analysis.session_cost_audit:print_report  (scripts/analysis/session_cost_audit.py:78-123)
   78| def print_report(stats: dict, csv_path: str) -> None:
   79|     W = 65
   80|     print("=" * W)
   81|     print(f"  SESSION COST AUDIT  --  {Path(csv_path).name}")
   82|     print("=" * W)
   83|     fmt = (
   84|         "{:<14}  {:>6}  {:>5}  {:>7}  {:>7}  {:>7}  {:>8}  {:>8}"
   85|     )
   86|     print(fmt.format(
   87|         "SESSION", "TRADES", "WR", "GrossR", "NetR",
   88|         "Drag%", "SlipPips", "SprdPips",
   89|     ))
   90|     print("-" * W)
   91|     for sess, s in sorted(stats.items()):
   92|         n   = s["trades"]
   93|         wr  = s["wins"] / n if n else 0
   94|         gross = s["gross_rr"]
   95|         net   = s["net_rr"]
   96|         drag  = (gross - net) / abs(gross) if gross != 0 else 0
   97|         slip  = s["slippage_pips"]
   98|         sprd  = s["spread_pips"]
   99|         print(fmt.format(
  100|             sess, n, f"{wr:.0%}",
  101|             f"{gross:+.3f}R", f"{net:+.3f}R",
  102|             f"{drag:.0%}",
  103|             f"{slip:,.0f}", f"{sprd:,.0f}",
  104|         ))
  105|     print("=" * W)
  106|     # Totals
  107|     all_trades = sum(s["trades"] for s in stats.values())
  108|     all_gross  = sum(s["gross_rr"] for s in stats.values())
  109|     all_net    = sum(s["net_rr"] for s in stats.values())
  110|     all_drag   = (all_gross - all_net) / abs(all_gross) if all_gross != 0 else 0
  111|     all_slip   = sum(s["slippage_pips"] for s in stats.values())
  112|     all_sprd   = sum(s["spread_pips"] for s in stats.values())
  113|     print(fmt.format(
  114|         "TOTAL", all_trades, "",
  115|         f"{all_gross:+.3f}R", f"{all_net:+.3f}R",
  116|         f"{all_drag:.0%}",
  117|         f"{all_slip:,.0f}", f"{all_sprd:,.0f}",
  118|     ))
  119|     print()
  120|     print("Interpretation guide:")
  121|     print("  Drag% > 20% in a session -> spread/slip materially erodes edge there.")
  122|     print("  SlipPips >> SprdPips -> volatile fills; consider tighter ATR fraction.")
  123|     print("  SprdPips >> SlipPips -> illiquid session; consider session filter.")
TRIVIAL (omitted, <= 4 lines): _session_from_hour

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


============================== PACKET D-0202 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0202 (tier D) - root scripts.analysis.shadow_cross_range_restoration_probe:_WarningCapture.emit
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _WarningCapture.emit -> _render_md [i]
- Called from: scripts.analysis.shadow_cross_range_restoration_probe:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.shadow_cross_range_restoration_probe:_render_md  (scripts/analysis/shadow_cross_range_restoration_probe.py:447-479)
  447| def _render_md(a: dict) -> str:
  448|     ct = a["contingency_table"]
  449|     lines = [
  450|         "# Shadow Cross-Range Restoration Probe",
  451|         "",
  452|         f"**Instrument:** {a['instrument']}  **Config:** {a['config_version']}  "
  453|         f"**CSV SHA256:** {a['csv_sha256'][:16]}...",
  454|         f"**git_sha:** {a['provenance']['git_sha']}  **tree_dirty:** {a['provenance']['tree_dirty']}",
  455|         "",
  456|         "## Contingency table (bucket x outcome)",
  457|         "",
  458|         "| Bucket | " + " | ".join(_OUTCOMES) + " |",
  459|         "|---" * (len(_OUTCOMES) + 1) + "|",
  460|     ]
  461|     for b in _BUCKETS:
  462|         row = [str(ct[b][o]) for o in _OUTCOMES]
  463|         lines.append(f"| {b} | " + " | ".join(row) + " |")
  464|     lines += [
  465|         "",
  466|         f"- n_restorations_total: {a['n_restorations_total']}",
  467|         f"- n_overwritten_unresolved_prior_episode: {a['n_overwritten_unresolved_prior_episode']}",
  468|         f"- n_log_handler_disagreements: {a['n_log_handler_disagreements']}",
  469|         "",
  470|         "## Self-consistency",
  471|         f"- n_mismatches: {a['self_consistency_check']['n_mismatches']}",
  472|         "",
  473|         "## Known n=2 sanity replay",
  474|         f"- reproduced: {a['known_n2_sanity_check']['reproduced']}",
  475|         "",
  476|         "## Authority disclaimer",
  477|         a["authority_disclaimer"]["note"],
  478|     ]
  479|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): _WarningCapture.emit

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


============================== PACKET D-0205 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0205 (tier D) - root scripts.analysis.src_business_functionality_inventory:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _summarize -> _first_sentence -> _iter_tree_files [i] -> _style [i] -> _readme_rows [i]
- Called from: scripts.analysis.src_business_functionality_inventory:analyze_file, scripts.analysis.src_business_functionality_inventory:inventory_tree, scripts.analysis.src_business_functionality_inventory:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.src_business_functionality_inventory:_summarize  (scripts/analysis/src_business_functionality_inventory.py:270-313)
  270| def _summarize(tree: ast.AST, source: str, file_path: Path) -> str:
  271|     doc = ast.get_docstring(tree) if isinstance(tree, ast.Module) else None
  272|     if doc:
  273|         s = _first_sentence(doc)
  274|         if s:
  275|             return s
  276| 
  277|     # Fallback: first non-shebang/comment/import block comment or module-level string
  278|     classes: list[str] = []
  279|     funcs: list[str] = []
  280|     for node in getattr(tree, "body", []) or []:
  281|         if isinstance(node, ast.ClassDef):
  282|             classes.append(node.name)
  283|         elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
  284|             if node.name not in _SKIP_NAMES:
  285|                 funcs.append(node.name)
  286| 
  287|     name = file_path.stem
  288|     package = file_path.parent.name
  289| 
  290|     if name == "__init__":
  291|         if classes or funcs:
  292|             bits = []
  293|             if classes:
  294|                 bits.append("exports: " + ", ".join(classes[:8]))
  295|             if funcs:
  296|                 bits.append("fns: " + ", ".join(funcs[:6]))
  297|             return f"Package init for `{package}` ({'; '.join(bits)})."
  298|         return f"Package init for `{package}` (re-export / package marker)."
  299| 
  300|     parts: list[str] = []
  301|     if classes:
  302|         parts.append("Defines " + ", ".join(classes[:6]) + ("…" if len(classes) > 6 else ""))
  303|     if funcs:
  304|         parts.append("functions " + ", ".join(funcs[:6]) + ("…" if len(funcs) > 6 else ""))
  305|     if parts:
  306|         return f"{name}: " + "; ".join(parts) + "."
  307| 
  308|     # Last resort: first meaningful comment
  309|     for line in source.splitlines()[:40]:
  310|         line = line.strip()
  311|         if line.startswith("#") and len(line) > 4 and "coding" not in line.lower():
  312|             return _first_sentence(line.lstrip("# ").strip()) or f"{name}: Python module (no docstring)."
  313|     return f"{name}: Python module (no docstring or public API detected)."

### scripts.analysis.src_business_functionality_inventory:_first_sentence  (scripts/analysis/src_business_functionality_inventory.py:127-154)
  127| def _first_sentence(text: str, max_len: int = 320) -> str:
  128|     if not text:
  129|         return ""
  130|     # Drop decorative banner lines (====, ----, ────, filename.py headers)
  131|     lines = []
  132|     for line in text.splitlines():
  133|         s = line.strip()
  134|         if not s:
  135|             if lines:
  136|                 break  # blank after content often ends title block
  137|             continue
  138|         if re.fullmatch(r"[=#\-─═━┄┈_~*+]{4,}", s):
  139|             continue
  140|         if re.fullmatch(r"[\w./\\-]+\.py\s*[=#\-─═━┄┈_~*+]*", s, flags=re.I):
  141|             continue
  142|         if re.fullmatch(r"[=#\-─═━┄┈_~*+]{2,}\s*[\w./\\-]+\.py\s*[=#\-─═━┄┈_~*+]{2,}", s, flags=re.I):
  143|             continue
  144|         lines.append(s)
  145|     text = " ".join(lines)
  146|     text = re.sub(r"\s+", " ", text).strip()
  147|     text = re.sub(r"^(#+\s*|\"\"\"|'''|\*)", "", text).strip()
  148|     # Prefer first sentence
  149|     m = re.search(r"^(.+?[.!?])(\s|$)", text)
  150|     if m and len(m.group(1)) >= 20:
  151|         text = m.group(1).strip()
  152|     if len(text) > max_len:
  153|         text = text[: max_len - 1].rstrip() + "…"
  154|     return text

### scripts.analysis.src_business_functionality_inventory:_style  (scripts/analysis/src_business_functionality_inventory.py:517-526)
  517| def _style(ws) -> None:
  518|     from openpyxl.styles import Alignment
  519| 
  520|     ws.freeze_panes = "A2"
  521|     ws.auto_filter.ref = ws.dimensions
  522|     for col, w in {"A": 55, "B": 90, "C": 80}.items():
  523|         ws.column_dimensions[col].width = w
  524|     for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=3):
  525|         for cell in row:
  526|             cell.alignment = Alignment(wrap_text=True, vertical="top")

### scripts.analysis.src_business_functionality_inventory:_readme_rows  (scripts/analysis/src_business_functionality_inventory.py:529-552)
  529| def _readme_rows(trees: list[Tree], counts: dict[str, int]) -> list[str]:
  530|     lines = [
  531|         "Python business-functionality inventory — one sheet per tree.",
  532|         f"Generated by: scripts/analysis/{Path(__file__).name}",
  533|         "Regenerate: python scripts/analysis/src_business_functionality_inventory.py",
  534|         "Summary of functionality: module docstring first line, else inferred from class/function names.",
  535|         "Referred files: direct imports only, resolved to project-relative paths (stdlib/third-party omitted).",
  536|         "No transitive dependency analysis.",
  537|         "",
  538|         "Sheets:",
  539|     ]
  540|     for t in trees:
  541|         scope = f"{t.root.relative_to(ROOT).as_posix() or '.'}/*.py" + ("" if t.recursive else " (non-recursive)")
  542|         ident = "identities declared" if t.has_identities else "NO Semantic OS identities declared for this tree"
  543|         lines.append(f"  {t.sheet}: {scope} — {counts[t.key]} files — {ident}")
  544|     lines += [
  545|         "",
  546|         "Semantic identity columns are appended by",
  547|         "scripts/governance/enrich_workbooks_with_semantic_identity.py (run it AFTER this script;",
  548|         "regeneration overwrites the sheet and drops those columns).",
  549|         "A sheet marked 'NO Semantic OS identities' is left un-enriched on purpose: a blank",
  550|         "Semantic ID column would read as 'coverage measured at zero', not 'coverage not measured'.",
  551|     ]
  552|     return lines
TRIVIAL (omitted, <= 4 lines): _iter_tree_files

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


============================== PACKET D-0206 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0206 (tier D) - root scripts.analysis.src_business_functionality_inventory:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> inventory_tree -> analyze_file -> _import_to_module -> _resolve_relative -> _is_project_ref -> _project_tops -> _module_to_file_hint
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.src_business_functionality_inventory:main  (scripts/analysis/src_business_functionality_inventory.py:555-609)
  555| def main(argv: list[str] | None = None) -> int:
  556|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  557|     ap.add_argument(
  558|         "--tree",
  559|         action="append",
  560|         choices=sorted(TREES),
  561|         help=f"tree(s) to inventory; default: {' '.join(DEFAULT_TREES)}",
  562|     )
  563|     ap.add_argument("--out", type=Path, help=f"output workbook (default: {OUT.relative_to(ROOT).as_posix()})")
  564|     args = ap.parse_args(argv)
  565| 
  566|     keys = args.tree or list(DEFAULT_TREES)
  567|     trees = [TREES[k] for k in keys]
  568|     out = args.out or OUT
  569| 
  570|     frames = {t.key: inventory_tree(t) for t in trees}
  571|     counts = {k: len(df) for k, df in frames.items()}
  572| 
  573|     out.parent.mkdir(parents=True, exist_ok=True)
  574|     with pd.ExcelWriter(out, engine="openpyxl") as writer:
  575|         for t in trees:
  576|             frames[t.key].to_excel(writer, index=False, sheet_name=t.sheet)
  577|             _style(writer.sheets[t.sheet])
  578|         for t in trees:
  579|             if not t.counts_sheet:
  580|                 continue
  581|             df = frames[t.key]
  582|             refs = df["Referred files"]
  583|             summ = df["Summary of functionality"]
  584|             pd.DataFrame(
  585|                 {
  586|                     "Metric": [
  587|                         f"Total Python files under {t.root.relative_to(ROOT).as_posix()}/",
  588|                         "Files with referred project imports",
  589|                         "Files with empty referred files",
  590|                         "Parse/read errors",
  591|                     ],
  592|                     "Value": [
  593|                         len(df),
  594|                         int((refs != _NO_REFS).sum()),
  595|                         int((refs == _NO_REFS).sum()),
  596|                         int(summ.str.startswith(("SYNTAX ERROR", "UNREADABLE")).sum()),
  597|                     ],
  598|                 }
  599|             ).to_excel(writer, index=False, sheet_name="Counts")
  600|             writer.sheets["Counts"].column_dimensions["A"].width = 42
  601| 
  602|         readme = pd.DataFrame({"README": _readme_rows(trees, counts)})
  603|         readme.to_excel(writer, index=False, sheet_name="README")
  604|         writer.sheets["README"].column_dimensions["A"].width = 110
  605| 
  606|     total = sum(counts.values())
  607|     detail = ", ".join(f"{t.sheet}={counts[t.key]}" for t in trees)
  608|     print(f"Wrote {total} rows ({detail}) -> {out}")
  609|     return 0

### scripts.analysis.src_business_functionality_inventory:inventory_tree  (scripts/analysis/src_business_functionality_inventory.py:508-514)
  508| def inventory_tree(tree: Tree) -> "pd.DataFrame":
  509|     """Analyze one tree. Sets the module-level ``_TREE`` the import helpers read."""
  510|     global _TREE, _PROJECT_TOPS
  511|     _TREE = tree
  512|     _PROJECT_TOPS = None  # recompute: the project-reference filter is tree-scoped
  513|     rows = [analyze_file(f) for f in _iter_tree_files(tree)]
  514|     return pd.DataFrame(rows, columns=["File Name", "Summary of functionality", "Referred files"])

### scripts.analysis.src_business_functionality_inventory:analyze_file  (scripts/analysis/src_business_functionality_inventory.py:316-499)
  316| def analyze_file(path: Path) -> dict:
  317|     base = _TREE.root if _TREE.relative_to_tree else ROOT
  318|     rel = path.relative_to(base).as_posix()
  319|     try:
  320|         source = path.read_text(encoding="utf-8", errors="replace")
  321|     except OSError as e:
  322|         return {
  323|             "File Name": rel,
  324|             "Summary of functionality": f"UNREADABLE: {e}",
  325|             "Referred files": "",
  326|         }
  327| 
  328|     try:
  329|         tree = ast.parse(source, filename=str(path))
  330|     except SyntaxError as e:
  331|         # Still try crude import scrape
  332|         refs = sorted(
  333|             set(
  334|                 re.findall(
  335|                     r"^(?:from|import)\s+([\w.]+)",
  336|                     source,
  337|                     flags=re.M,
  338|                 )
  339|             )
  340|         )
  341|         return {
  342|             "File Name": rel,
  343|             "Summary of functionality": f"SYNTAX ERROR (line {e.lineno}): {e.msg}",
  344|             "Referred files": "; ".join(refs),
  345|         }
  346| 
  347|     raw_mods: list[str] = []
  348|     for node in ast.walk(tree):
  349|         if isinstance(node, (ast.Import, ast.ImportFrom)):
  350|             # only top-level-ish: skip imports nested deep? User asked for referred files in imports — all imports.
  351|             raw_mods.extend(_import_to_module(node))
  352| 
  353|     # Prefer project-local refs; if none, show all non-stdlib-ish
  354|     resolved: list[str] = []
  355|     for m in raw_mods:
  356|         if m.startswith("."):
  357|             resolved.append(_resolve_relative(path, m))
  358|         else:
  359|             resolved.append(m)
  360| 
  361|     project = [m for m in resolved if _is_project_ref(m)]
  362|     # de-dupe preserve order
  363|     seen: set[str] = set()
  364|     ordered: list[str] = []
  365|     for m in project if project else resolved:
  366|         if m not in seen:
  367|             seen.add(m)
  368|             ordered.append(m)
  369| 
  370|     # Drop pure stdlib when falling back to all
  371|     if not project:
  372|         stdlibish = {
  373|             "os",
  374|             "sys",
  375|             "re",
  376|             "json",
  377|             "math",
  378|             "time",
  379|             "datetime",
  380|             "pathlib",
  381|             "typing",
  382|             "dataclasses",
  383|             "enum",
  384|             "collections",
  385|             "functools",
  386|             "itertools",
  387|             "logging",
  388|             "argparse",
  389|             "hashlib",
  390|             "copy",
  391|             "abc",
  392|             "contextlib",
  393|             "concurrent",
  394|             "threading",
  395|             "multiprocessing",
  396|             "subprocess",
  397|             "tempfile",
  398|             "shutil",
  399|             "glob",
  400|             "io",
  401|             "csv",
  402|             "statistics",
  403|             "random",
  404|             "string",
  405|             "struct",
  406|             "base64",
  407|             "urllib",
  408|             "http",
  409|             "socket",
  410|             "ssl",
  411|             "email",
  412|             "unittest",
  413|             "pytest",
  414|             "asyncio",
  415|             "inspect",
  416|             "traceback",
  417|             "warnings",
  418|             "importlib",
  419|             "pkgutil",
  420|             "types",
  421|             "operator",
  422|             "numbers",
  423|             "decimal",
  424|             "fractions",
  425|             "heapq",
  426|             "bisect",
  427|             "array",
  428|             "queue",
  429|             "weakref",
  430|             "gc",
  431|             "pickle",
  432|             "sqlite3",
  433|             "zlib",
  434|             "gzip",
  435|             "zipfile",
  436|             "tarfile",
  437|             "configparser",
  438|             "tomllib",
  439|             "pprint",
  440|             "textwrap",
  441|             "difflib",
  442|             "fnmatch",
  443|             "linecache",
  444|             "tokenize",
  445|             "uuid",
  446|             "secrets",
  447|             "hmac",
  448|             "platform",
  449|             "signal",
  450|             "errno",
  451|             "ctypes",
  452|             "dataclasses",
  453|             "annotated_types",
  454|             "__future__",
  455|             "numpy",
  456|             "pandas",
  457|             "torch",
  458|             "sklearn",
  459|             "scipy",
  460|             "yaml",
  461|             "requests",
  462|             "httpx",
  463|             "pydantic",
  464|             "fastapi",
  465|             "flask",
  466|             "django",
  467|             "openai",
  468|             "groq",
  469|             "dotenv",
  470|             "tqdm",
  471|             "joblib",
  472|             "matplotlib",
  473|             "seaborn",
  474|             "PIL",
  475|             "cv2",
  476|             "MetaTrader5",
  477|             "mt5",
  478|         }
  479|         ordered = [
  480|             m
  481|             for m in ordered
  482|             if m.split(".")[0].split("{")[0] not in stdlibish
  483|         ]
  484| 
  485|     # Present referred modules as file-path hints when resolvable
  486|     referred_display: list[str] = []
  487|     seen_disp: set[str] = set()
  488|     for m in ordered:
  489|         hint = _module_to_file_hint(m) if _is_project_ref(m) else m
  490|         if hint not in seen_disp:
  491|             seen_disp.add(hint)
  492|             referred_display.append(hint)
  493| 
  494|     summary = _summarize(tree, source, path)
  495|     return {
  496|         "File Name": rel,
  497|         "Summary of functionality": summary,
  498|         "Referred files": "; ".join(referred_display) if referred_display else _NO_REFS,
  499|     }

### scripts.analysis.src_business_functionality_inventory:_import_to_module  (scripts/analysis/src_business_functionality_inventory.py:157-177)
  157| def _import_to_module(node: ast.AST) -> list[str]:
  158|     """Return dotted module paths from an import node."""
  159|     out: list[str] = []
  160|     if isinstance(node, ast.Import):
  161|         for alias in node.names:
  162|             out.append(alias.name)
  163|     elif isinstance(node, ast.ImportFrom):
  164|         if node.module:
  165|             # relative imports: level > 0
  166|             if node.level and node.level > 0:
  167|                 out.append("." * node.level + (node.module or ""))
  168|             else:
  169|                 out.append(node.module)
  170|         elif node.level and node.level > 0:
  171|             # from . import x
  172|             names = [a.name for a in node.names if a.name != "*"]
  173|             if names:
  174|                 out.append("." * node.level + "{" + ", ".join(names) + "}")
  175|             else:
  176|                 out.append("." * node.level)
  177|     return out

### scripts.analysis.src_business_functionality_inventory:_resolve_relative  (scripts/analysis/src_business_functionality_inventory.py:180-203)
  180| def _resolve_relative(file_path: Path, raw: str) -> str:
  181|     """Best-effort resolve relative import to package path under src."""
  182|     if not raw.startswith("."):
  183|         return raw
  184|     # count leading dots
  185|     level = 0
  186|     while level < len(raw) and raw[level] == ".":
  187|         level += 1
  188|     rest = raw[level:]
  189|     # file package: parent of file relative to the tree root, then go up (level-1)
  190|     try:
  191|         rel = file_path.relative_to(_TREE.root)
  192|     except ValueError:
  193|         return raw
  194|     parts = list(rel.parts[:-1])  # package dirs
  195|     # level 1 = current package; level 2 = parent, etc.
  196|     up = max(level - 1, 0)
  197|     if up:
  198|         parts = parts[:-up] if up <= len(parts) else []
  199|     if rest.startswith("{"):
  200|         return ("." if not parts else ".".join(parts)) + rest if parts else rest
  201|     if rest:
  202|         parts = parts + rest.split(".")
  203|     return ".".join(parts) if parts else rest or raw

### scripts.analysis.src_business_functionality_inventory:_is_project_ref  (scripts/analysis/src_business_functionality_inventory.py:226-240)
  226| def _is_project_ref(mod: str) -> bool:
  227|     """Keep project-local and relative refs; drop stdlib/third-party."""
  228|     global _PROJECT_TOPS
  229|     if _PROJECT_TOPS is None:
  230|         _PROJECT_TOPS = _project_tops()
  231|     if not mod:
  232|         return False
  233|     if mod.startswith("."):
  234|         return True
  235|     top = mod.split(".")[0].split("{")[0]
  236|     if top in _PROJECT_TOPS:
  237|         return True
  238|     if (SRC / top).exists():
  239|         return True
  240|     return False

### scripts.analysis.src_business_functionality_inventory:_project_tops  (scripts/analysis/src_business_functionality_inventory.py:206-220)
  206| def _project_tops() -> set[str]:
  207|     """Top-level import names treated as project-local.
  208| 
  209|     Always ``src/``'s own subpackages plus ``src`` itself — that is the whole set for
  210|     the ``src`` tree, which keeps its sheet identical to the original single-tree run.
  211|     Other trees additionally claim the sibling tree names they legitimately import from.
  212|     """
  213|     tops = {
  214|         p.name
  215|         for p in SRC.iterdir()
  216|         if p.is_dir() and not p.name.startswith("__") and p.name != "tradelatest.egg-info"
  217|     }
  218|     tops.add("src")
  219|     tops |= set(_TREE.extra_tops)
  220|     return tops

### scripts.analysis.src_business_functionality_inventory:_module_to_file_hint  (scripts/analysis/src_business_functionality_inventory.py:243-267)
  243| def _module_to_file_hint(mod: str) -> str:
  244|     """Map a project module path to a best-effort file path under src/."""
  245|     if not mod or mod.startswith(".") and "{" in mod:
  246|         return mod
  247|     clean = mod.lstrip(".")
  248|     if "{" in clean:
  249|         return mod
  250|     # try src/a/b.py then src/a/b/__init__.py
  251|     parts = clean.split(".")
  252|     if parts and parts[0] == "src":
  253|         parts = parts[1:]
  254|     if not parts:
  255|         return mod
  256|     # A sibling tree (tools.x, scripts.y, mt5_analytics.z) lives under ROOT, not src/.
  257|     base, prefix = (SRC, "src/")
  258|     if parts[0] in _TREE_TOPS and (ROOT / parts[0]).is_dir():
  259|         base, prefix = (ROOT, "")
  260|     py = base.joinpath(*parts).with_suffix(".py")
  261|     init = base.joinpath(*parts) / "__init__.py"
  262|     if py.is_file():
  263|         return py.relative_to(ROOT).as_posix()
  264|     if init.is_file():
  265|         return init.relative_to(ROOT).as_posix()
  266|     # package prefix only
  267|     return prefix + "/".join(parts)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.src_business_functionality_inventory:_style  scripts/analysis/src_business_functionality_inventory.py:517  `def _style(ws) -> None:`
- scripts.analysis.src_business_functionality_inventory:_readme_rows  scripts/analysis/src_business_functionality_inventory.py:529  `def _readme_rows(trees: list[Tree], counts: dict[str, int]) -> list[str]:`
- scripts.analysis.src_business_functionality_inventory:_iter_tree_files  scripts/analysis/src_business_functionality_inventory.py:502  `def _iter_tree_files(tree: Tree) -> list[Path]:`  - Every non-``__pycache__`` ``.py`` in the tree, sorted.
- scripts.analysis.src_business_functionality_inventory:_summarize  scripts/analysis/src_business_functionality_inventory.py:270  `def _summarize(tree: ast.AST, source: str, file_path: Path) -> str:`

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


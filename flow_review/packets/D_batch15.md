EPIC-86 TIER D batch 15 (wave D1): 6 flows, ~1447 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0023 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0023 (tier D) - root scripts.analysis.build_pattern_library:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> _is_crt_like -> _cell_stats -> _pctl
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_pattern_library:main  (scripts/analysis/build_pattern_library.py:223-277)
  223| def main(argv=None) -> int:
  224|     ap = argparse.ArgumentParser(description=__doc__)
  225|     ap.add_argument("--instrument", required=True)
  226|     ap.add_argument("--opportunities", type=Path, default=None,
  227|                     help="opportunities.jsonl path (file or dir). "
  228|                          "Default: logs/{INSTRUMENT}/**/opportunities.jsonl (first found)")
  229|     ap.add_argument("--csv", type=Path, default=None,
  230|                     help="M15 candle CSV for offline timing backfill. "
  231|                          "Default: data/{INSTRUMENT}_M15.csv")
  232|     ap.add_argument("--output", type=Path, default=None,
  233|                     help="Default: results/analysis/pattern_library_{INSTRUMENT}.json")
  234|     ap.add_argument("--min-cell", type=int, default=30)
  235|     ap.add_argument("--max-forward-candles", type=int, default=40)
  236|     ap.add_argument("--trail-mult", type=float, default=0.5)
  237|     ap.add_argument("--crt-filter", action="store_true",
  238|                     help="Restrict to CRT-like geometry (BOS / sweep present).")
  239|     args = ap.parse_args(argv)
  240| 
  241|     logging.basicConfig(level=logging.INFO,
  242|                         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
  243| 
  244|     opp = args.opportunities
  245|     if opp is None:
  246|         base = Path("logs") / args.instrument
  247|         found = sorted(base.rglob("opportunities.jsonl")) if base.exists() else []
  248|         if not found:
  249|             ap.error(f"No opportunities.jsonl under {base}; pass --opportunities")
  250|         opp = found[0]
  251|     elif opp.is_dir():
  252|         found = sorted(opp.rglob("opportunities.jsonl"))
  253|         if not found:
  254|             ap.error(f"No opportunities.jsonl under {opp}")
  255|         opp = found[0]
  256| 
  257|     csv_path = args.csv or (Path("data") / f"{args.instrument}_M15.csv")
  258|     out = args.output or (Path("results/analysis") /
  259|                           f"pattern_library_{args.instrument}.json")
  260|     out.parent.mkdir(parents=True, exist_ok=True)
  261| 
  262|     logger.info("Building pattern library: instrument=%s opp=%s csv=%s",
  263|                 args.instrument, opp, csv_path)
  264|     lib = build(opp, args.instrument, csv_path,
  265|                 min_cell=args.min_cell,
  266|                 max_forward_candles=args.max_forward_candles,
  267|                 trail_mult=args.trail_mult, crt_filter=args.crt_filter)
  268|     out.write_text(json.dumps(lib, indent=2), encoding="utf-8")
  269|     c = lib["counts"]
  270|     logger.info("Wrote %s | n=%d cells=%d backfilled=%d skipped=%d",
  271|                 out, c["n_records"], c["n_cells"], c["n_backfilled"], c["n_skipped"])
  272|     o = lib["overall"]
  273|     logger.info("OVERALL win_rate=%.3f expectancy_R=%.3f exp/candle=%s "
  274|                 "median_res=%s", o.get("win_rate"), o.get("expectancy_R"),
  275|                 o.get("expectancy_per_candle"), o.get("median_resolution_candles"))
  276|     print(f"OUTPUT:pattern_library:{out.resolve()}")
  277|     return 0

### scripts.analysis.build_pattern_library:build  (scripts/analysis/build_pattern_library.py:135-220)
  135| def build(opp_path: Path, instrument: str, csv_path: "Path | None",
  136|           *, min_cell: int, max_forward_candles: int, trail_mult: float,
  137|           crt_filter: bool) -> dict:
  138|     # Candle arrays only needed to backfill records that lack timing fields.
  139|     highs = lows = closes = None
  140|     ts_index = {}
  141|     if csv_path and csv_path.exists():
  142|         ts, highs, lows, closes = load_candles(csv_path)
  143|         ts_index = {t: i for i, t in enumerate(ts)}
  144| 
  145|     cells: dict = {}
  146|     overall_rows: list = []
  147|     n_total = 0
  148|     n_filtered = 0
  149|     n_backfilled = 0
  150|     n_skipped = 0
  151| 
  152|     for rec in iter_jsonl(opp_path):
  153|         feats = rec.get("features", {})
  154|         if crt_filter and not _is_crt_like(feats):
  155|             n_filtered += 1
  156|             continue
  157| 
  158|         # timing: prefer stored fields; else reconstruct offline.
  159|         if "time_to_025R" in rec:
  160|             t025, t05, t1 = rec.get("time_to_025R"), rec.get("time_to_05R"), rec.get("time_to_1R")
  161|             dur = rec.get("duration_candles", 0)
  162|             rr = float(rec.get("rr_achieved", 0.0))
  163|             mfe = float(rec.get("mfe", 0.0)); mae = float(rec.get("mae", 0.0))
  164|         elif ts_index:
  165|             r = reconstruct_record(rec, highs, lows, closes, ts_index,
  166|                                    max_forward_candles=max_forward_candles,
  167|                                    trail_mult=trail_mult)
  168|             if r is None:
  169|                 n_skipped += 1
  170|                 continue
  171|             n_backfilled += 1
  172|             t025, t05, t1 = r["time_to_025R"], r["time_to_05R"], r["time_to_1R"]
  173|             dur, rr, mfe, mae = r["duration_candles"], r["rr_achieved"], r["mfe"], r["mae"]
  174|         else:
  175|             n_skipped += 1
  176|             continue
  177| 
  178|         rd = abs(float(rec["entry"]) - float(rec["sl"]))
  179|         if rd <= 0:
  180|             n_skipped += 1
  181|             continue
  182|         row = {
  183|             "rr": rr, "dur": dur,
  184|             "mfe_R": mfe / rd, "mae_R": mae / rd,
  185|             "time_to_025R": t025, "time_to_05R": t05, "time_to_1R": t1,
  186|         }
  187|         n_total += 1
  188|         overall_rows.append(row)
  189| 
  190|         key = cluster_key_from_features(rec["direction"], feats)
  191|         cells.setdefault(key, []).append(row)
  192| 
  193|     cell_out = {k: _cell_stats(v) for k, v in cells.items() if len(v) >= min_cell}
  194|     thin = {k: len(v) for k, v in cells.items() if len(v) < min_cell}
  195| 
  196|     return {
  197|         "schema": "pattern_timing_v1",
  198|         "instrument": instrument,
  199|         "generated_at": datetime.now(timezone.utc).isoformat(),
  200|         "source": str(opp_path),
  201|         "params": {
  202|             "min_cell": min_cell,
  203|             "max_forward_candles": max_forward_candles,
  204|             "trail_mult": trail_mult,
  205|             "crt_filter": crt_filter,
  206|             "r_levels": list(R_LEVELS),
  207|             "decay_candles": list(_DECAY_CANDLES),
  208|         },
  209|         "counts": {
  210|             "n_records": n_total,
  211|             "n_backfilled": n_backfilled,
  212|             "n_crt_filtered_out": n_filtered,
  213|             "n_skipped": n_skipped,
  214|             "n_cells": len(cell_out),
  215|             "n_thin_cells_below_min": len(thin),
  216|         },
  217|         "overall": _cell_stats(overall_rows) if overall_rows else {},
  218|         "cells": cell_out,
  219|         "thin_cells": thin,
  220|     }

### scripts.analysis.build_pattern_library:_is_crt_like  (scripts/analysis/build_pattern_library.py:72-79)
   72| def _is_crt_like(features: dict) -> bool:
   73|     """Coarse CRT-geometry filter for the 'this exact setup occurred N x' view:
   74|     a structural break or a detected sweep is present."""
   75|     return bool(
   76|         float(features.get("break_of_structure", 0.0) or 0.0)
   77|         or float(features.get("sweep_detected", 0.0) or 0.0)
   78|         or float(features.get("liquidity_sweep", 0.0) or 0.0)
   79|     )

### scripts.analysis.build_pattern_library:_cell_stats  (scripts/analysis/build_pattern_library.py:82-132)
   82| def _cell_stats(rows: list) -> dict:
   83|     """rows: list of dicts each with rr, dur, mfe_R, mae_R, t025, t05, t1.
   84|     t* are candle counts or None (not reached within the trade's life)."""
   85|     n = len(rows)
   86|     rr = [r["rr"] for r in rows]
   87|     wins = sum(1 for x in rr if x > 0)
   88|     expectancy = sum(rr) / n if n else 0.0
   89|     durs = sorted(r["dur"] for r in rows)
   90|     med_dur = _pctl(durs, 0.5) or 0.0
   91|     epc = (expectancy / med_dur) if med_dur else None
   92| 
   93|     levels = {}
   94|     for lvl, key in _LEVEL_KEYS.items():
   95|         reached = sorted(r[key] for r in rows if r[key] is not None)
   96|         levels[key] = {
   97|             "reach_rate": round(len(reached) / n, 4) if n else 0.0,
   98|             "p10": _pctl(reached, 0.10),
   99|             "p50": _pctl(reached, 0.50),
  100|             "p90": _pctl(reached, 0.90),
  101|         }
  102| 
  103|     # Conditional win-rate decay on the +0.25R signal (abnormality curve).
  104|     decay = {}
  105|     for k in _DECAY_CANDLES:
  106|         # "not yet +0.25R by candle k" => time_to_025R is None or > k
  107|         slow = [r for r in rows
  108|                 if r["time_to_025R"] is None or r["time_to_025R"] > k]
  109|         fast = [r for r in rows
  110|                 if r["time_to_025R"] is not None and r["time_to_025R"] <= k]
  111|         sw = sum(1 for r in slow if r["rr"] > 0)
  112|         fw = sum(1 for r in fast if r["rr"] > 0)
  113|         decay[str(k)] = {
  114|             "n_slow": len(slow),
  115|             "win_rate_if_not_by_k": round(sw / len(slow), 4) if slow else None,
  116|             "n_fast": len(fast),
  117|             "win_rate_if_by_k": round(fw / len(fast), 4) if fast else None,
  118|         }
  119| 
  120|     mfes = sorted(r["mfe_R"] for r in rows)
  121|     maes = sorted(r["mae_R"] for r in rows)
  122|     return {
  123|         "n": n,
  124|         "win_rate": round(wins / n, 4) if n else 0.0,
  125|         "expectancy_R": round(expectancy, 4),
  126|         "median_resolution_candles": med_dur,
  127|         "expectancy_per_candle": round(epc, 5) if epc is not None else None,
  128|         "time_to": levels,
  129|         "median_mfe_R": _pctl(mfes, 0.5),
  130|         "median_mae_R": _pctl(maes, 0.5),
  131|         "winrate_decay_on_025R": decay,
  132|     }

### scripts.analysis.build_pattern_library:_pctl  (scripts/analysis/build_pattern_library.py:60-69)
   60| def _pctl(sorted_vals, p):
   61|     if not sorted_vals:
   62|         return None
   63|     if len(sorted_vals) == 1:
   64|         return float(sorted_vals[0])
   65|     k = (len(sorted_vals) - 1) * p
   66|     f = int(k)
   67|     if f + 1 >= len(sorted_vals):
   68|         return float(sorted_vals[f])
   69|     return round(sorted_vals[f] + (sorted_vals[f + 1] - sorted_vals[f]) * (k - f), 2)
STUBS (callees outside this flow - signature + first docstring line only)
- replay.timing_reconstructor:load_candles  src/replay/timing_reconstructor.py:175  `def load_candles(csv_path: "str | Path") -> Tuple[List[str], List[float],`  - Load an M15 OHLCV CSV the same way the scanner does (lowercased headers,
- replay.timing_reconstructor:iter_jsonl  src/replay/timing_reconstructor.py:243  `def iter_jsonl(path: "str | Path"):`  - Yield parsed records from an opportunities.jsonl, skipping the
- replay.timing_reconstructor:reconstruct_record  src/replay/timing_reconstructor.py:213  `def reconstruct_record(record: dict,`  - Recompute the outcome+timing dict for one stored opportunity record by
- replay.timing_advisor:cluster_key_from_features  src/replay/timing_advisor.py:50  `def cluster_key_from_features(direction: str, features: dict) -> str:`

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


============================== PACKET D-0028 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0028 (tier D) - root scripts.analysis.compare_guard_ablation_datasets:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> arm_map -> rank -> spearman_top
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.compare_guard_ablation_datasets:main  (scripts/analysis/compare_guard_ablation_datasets.py:75-363)
   75| def main() -> int:
   76|     reports = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in PATHS.items()}
   77|     maps = {k: arm_map(r) for k, r in reports.items()}
   78| 
   79|     metrics = ["d_disp", "d_ret", "d_tr", "d_pnl"]
   80|     rankings = {
   81|         ds: {m: rank(maps[ds], m) for m in metrics} for ds in maps
   82|     }
   83| 
   84|     # persistence: does #1 by d_disp / d_ret match across datasets?
   85|     top1 = {
   86|         m: {ds: rankings[ds][m][0][0] if rankings[ds][m] else None for ds in maps}
   87|         for m in metrics
   88|     }
   89| 
   90|     # all ablation arm ids (exclude baseline)
   91|     arms = sorted({a for m in maps.values() for a in m if a != "baseline"})
   92| 
   93|     # sign agreement: for each arm, is delta_retest sign consistent?
   94|     sign_matrix = {}
   95|     for arm in arms:
   96|         row = {}
   97|         for ds, m in maps.items():
   98|             if arm not in m:
   99|                 row[ds] = None
  100|             else:
  101|                 v = m[arm]["d_ret"]
  102|                 row[ds] = 1 if v > 0 else (-1 if v < 0 else 0)
  103|                 row[f"{ds}_d_ret"] = v
  104|                 row[f"{ds}_d_disp"] = m[arm]["d_disp"]
  105|                 row[f"{ds}_d_tr"] = m[arm]["d_tr"]
  106|                 row[f"{ds}_d_pnl"] = m[arm]["d_pnl"]
  107|         sign_matrix[arm] = row
  108| 
  109|     # classification
  110|     essential = []  # positive d_ret on >=2 datasets with max d_disp often top
  111|     inert = []
  112|     unstable = []
  113|     for arm in arms:
  114|         signs = [
  115|             sign_matrix[arm][ds]
  116|             for ds in maps
  117|             if sign_matrix[arm].get(ds) is not None
  118|         ]
  119|         d_rets = [sign_matrix[arm][f"{ds}_d_ret"] for ds in maps]
  120|         if all(s == 0 for s in signs):
  121|             inert.append(arm)
  122|         elif all(s >= 0 for s in signs) and any(s > 0 for s in signs):
  123|             essential.append(
  124|                 {
  125|                     "arm": arm,
  126|                     "d_ret_by_ds": {ds: sign_matrix[arm][f"{ds}_d_ret"] for ds in maps},
  127|                     "d_disp_by_ds": {ds: sign_matrix[arm][f"{ds}_d_disp"] for ds in maps},
  128|                 }
  129|             )
  130|         else:
  131|             unstable.append(
  132|                 {
  133|                     "arm": arm,
  134|                     "signs": {ds: sign_matrix[arm][ds] for ds in maps},
  135|                     "d_ret_by_ds": {ds: sign_matrix[arm][f"{ds}_d_ret"] for ds in maps},
  136|                 }
  137|             )
  138| 
  139|     comparison = {
  140|         "protocol": "CRT_GUARD_ABLATION_V1",
  141|         "authority": "DESCRIPTIVE_ONLY_NOT_PROMOTION",
  142|         "datasets": {
  143|             k: {
  144|                 "path": str(PATHS[k].relative_to(ROOT)).replace("\\", "/"),
  145|                 "label": reports[k].get("label") or k,
  146|                 "regime_note": reports[k].get("regime_note")
  147|                 or reports[k].get("window"),
  148|                 "baseline": {
  149|                     "n_retest": maps[k]["baseline"]["n_retest"],
  150|                     "trades": maps[k]["baseline"]["trades"],
  151|                     "disp": maps[k]["baseline"]["disp"],
  152|                     "exp": maps[k]["baseline"]["exp"],
  153|                     "avg_rr": maps[k]["baseline"]["avg_rr"],
  154|                     "pnl": maps[k]["baseline"]["pnl"],
  155|                 },
  156|             }
  157|             for k in maps
  158|         },
  159|         "rankings": {
  160|             ds: {m: [{"arm": a, "delta": v} for a, v in rankings[ds][m]] for m in metrics}
  161|             for ds in maps
  162|         },
  163|         "top1_by_metric": top1,
  164|         "spearman_rho": {
  165|             "d_ret_6m_vs_trend": spearman_top(
  166|                 rankings["xau_6m_mixed"]["d_ret"], rankings["xau_trend_3m"]["d_ret"]
  167|             ),
  168|             "d_ret_6m_vs_range": spearman_top(
  169|                 rankings["xau_6m_mixed"]["d_ret"], rankings["xau_range_3m"]["d_ret"]
  170|             ),
  171|             "d_ret_trend_vs_range": spearman_top(
  172|                 rankings["xau_trend_3m"]["d_ret"], rankings["xau_range_3m"]["d_ret"]
  173|             ),
  174|             "d_disp_6m_vs_trend": spearman_top(
  175|                 rankings["xau_6m_mixed"]["d_disp"], rankings["xau_trend_3m"]["d_disp"]
  176|             ),
  177|             "d_disp_6m_vs_range": spearman_top(
  178|                 rankings["xau_6m_mixed"]["d_disp"], rankings["xau_range_3m"]["d_disp"]
  179|             ),
  180|             "d_disp_trend_vs_range": spearman_top(
  181|                 rankings["xau_trend_3m"]["d_disp"], rankings["xau_range_3m"]["d_disp"]
  182|             ),
  183|         },
  184|         "arm_deltas": sign_matrix,
  185|         "classification": {
  186|             "positive_retest_delta_on_some_no_negative": essential,
  187|             "inert_zero_retest_delta_all": inert,
  188|             "unstable_sign_flip_or_mixed": unstable,
  189|         },
  190|         "conclusion": None,  # filled below
  191|     }
  192| 
  193|     # conclusion text
  194|     top_disp = [top1["d_disp"][ds] for ds in maps]
  195|     top_ret = [top1["d_ret"][ds] for ds in maps]
  196|     move_is_top_disp = all(t == "ablate_disp_move" for t in top_disp)
  197|     conclusion = {
  198|         "disp_move_is_top_structure_gate_all_ds": move_is_top_disp,
  199|         "top1_d_disp": top1["d_disp"],
  200|         "top1_d_ret": top1["d_ret"],
  201|         "top1_d_tr": top1["d_tr"],
  202|         "summary": (
  203|             "P_DISP_MOVE (ablate_disp_move) is the only arm that consistently ranks "
  204|             "first on Δ displacement across mixed/trend/range. "
  205|             "Retest and trade rankings are less stable and often admission-capped "
  206|             "(session filter). Expectancy deltas remain underpowered (tiny trade n)."
  207|             if move_is_top_disp
  208|             else "Structure-gate ranking is NOT stable across regimes; treat priors as window-specific."
  209|         ),
  210|     }
  211|     comparison["conclusion"] = conclusion
  212| 
  213|     OUT_JSON.write_text(
  214|         json.dumps(comparison, indent=2, ensure_ascii=True, default=str) + "\n",
  215|         encoding="utf-8",
  216|     )
  217| 
  218|     # Markdown
  219|     lines = [
  220|         "# Cross-Dataset Guard Ablation Comparison",
  221|         "",
  222|         "**Protocol:** CRT_GUARD_ABLATION_V1 (identical arms)  ",
  223|         "**Authority:** descriptive only — no promotion  ",
  224|         "",
  225|         "## Datasets",
  226|         "",
  227|         "| Label | Window | Baseline retest | Trades | avgRR |",
  228|         "|---|---|---:|---:|---:|",
  229|     ]
  230|     notes = {
  231|         "xau_6m_mixed": "Mixed recent 6m (baseline characterization)",
  232|         "xau_trend_3m": "Strong uptrend 2025-08→10 (+21.6%)",
  233|         "xau_range_3m": "Near-flat 2024-10→12 (−0.35%)",
  234|     }
  235|     for k in maps:
  236|         b = maps[k]["baseline"]
  237|         lines.append(
  238|             f"| `{k}` | {notes[k]} | {b['n_retest']} | {b['trades']} | {b['avg_rr']} |"
  239|         )
  240| 
  241|     lines += [
  242|         "",
  243|         "## Δ retest by arm × dataset",
  244|         "",
  245|         "| Arm | 6m mixed | Trend 3m | Range 3m |",
  246|         "|---|---:|---:|---:|",
  247|     ]
  248|     for arm in arms:
  249|         lines.append(
  250|             f"| `{arm}` | {maps['xau_6m_mixed'][arm]['d_ret']} | "
  251|             f"{maps['xau_trend_3m'][arm]['d_ret']} | "
  252|             f"{maps['xau_range_3m'][arm]['d_ret']} |"
  253|         )
  254| 
  255|     lines += [
  256|         "",
  257|         "## Δ displacement by arm × dataset",
  258|         "",
  259|         "| Arm | 6m mixed | Trend 3m | Range 3m |",
  260|         "|---|---:|---:|---:|",
  261|     ]
  262|     for arm in arms:
  263|         lines.append(
  264|             f"| `{arm}` | {maps['xau_6m_mixed'][arm]['d_disp']} | "
  265|             f"{maps['xau_trend_3m'][arm]['d_disp']} | "
  266|             f"{maps['xau_range_3m'][arm]['d_disp']} |"
  267|         )
  268| 
  269|     lines += [
  270|         "",
  271|         "## Δ trades by arm × dataset",
  272|         "",
  273|         "| Arm | 6m mixed | Trend 3m | Range 3m |",
  274|         "|---|---:|---:|---:|",
  275|     ]
  276|     for arm in arms:
  277|         lines.append(
  278|             f"| `{arm}` | {maps['xau_6m_mixed'][arm]['d_tr']} | "
  279|             f"{maps['xau_trend_3m'][arm]['d_tr']} | "
  280|             f"{maps['xau_range_3m'][arm]['d_tr']} |"
  281|         )
  282| 
  283|     lines += [
  284|         "",
  285|         "## Δ Σ PnL (R) by arm × dataset",
  286|         "",
  287|         "| Arm | 6m mixed | Trend 3m | Range 3m |",
  288|         "|---|---:|---:|---:|",
  289|     ]
  290|     for arm in arms:
  291|         lines.append(
  292|             f"| `{arm}` | {maps['xau_6m_mixed'][arm]['d_pnl']} | "
  293|             f"{maps['xau_trend_3m'][arm]['d_pnl']} | "
  294|             f"{maps['xau_range_3m'][arm]['d_pnl']} |"
  295|         )
  296| 
  297|     lines += [
  298|         "",
  299|         "## Top-1 arm by metric",
  300|         "",
  301|         "| Metric | 6m mixed | Trend | Range | Stable? |",
  302|         "|---|---|---|---|---|",
  303|     ]
  304|     for m in metrics:
  305|         vals = [top1[m][ds] for ds in maps]
  306|         stable = "YES" if len(set(vals)) == 1 else "NO"
  307|         lines.append(
  308|             f"| {m} | `{top1[m]['xau_6m_mixed']}` | `{top1[m]['xau_trend_3m']}` | "
  309|             f"`{top1[m]['xau_range_3m']}` | **{stable}** |"
  310|         )
  311| 
  312|     lines += [
  313|         "",
  314|         "## Spearman ρ (rank correlation)",
  315|         "",
  316|         "```json",
  317|         json.dumps(comparison["spearman_rho"], indent=2),
  318|         "```",
  319|         "",
  320|         "## Classification",
  321|         "",
  322|         "### Structure-positive (Δ retest ≥ 0 everywhere; >0 somewhere)",
  323|         "",
  324|     ]
  325|     for e in essential:
  326|         lines.append(f"- `{e['arm']}`: d_ret={e['d_ret_by_ds']} d_disp={e['d_disp_by_ds']}")
  327|     if not essential:
  328|         lines.append("- *(none)*")
  329|     lines += ["", "### Inert (Δ retest = 0 on all three)", ""]
  330|     for a in inert:
  331|         lines.append(f"- `{a}`")
  332|     if not inert:
  333|         lines.append("- *(none)*")
  334|     lines += ["", "### Unstable (sign flip on Δ retest)", ""]
  335|     for u in unstable:
  336|         lines.append(f"- `{u['arm']}`: {u['d_ret_by_ds']}")
  337|     if not unstable:
  338|         lines.append("- *(none)*")
  339| 
  340|     lines += [
  341|         "",
  342|         "## Conclusion",
  343|         "",
  344|         conclusion["summary"],
  345|         "",
  346|         f"- `disp_move` top on Δ disp all datasets: "
  347|         f"**{conclusion['disp_move_is_top_structure_gate_all_ds']}**",
  348|         f"- Top-1 Δ retest: `{conclusion['top1_d_ret']}`",
  349|         f"- Top-1 Δ trades: `{conclusion['top1_d_tr']}`",
  350|         "",
  351|         "Expectancy rankings remain **not durable** (n_trades often 0–2).",
  352|         "",
  353|         f"JSON: `{OUT_JSON.relative_to(ROOT).as_posix()}`",
  354|         "",
  355|     ]
  356|     OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
  357|     print("Wrote", OUT_JSON)
  358|     print("Wrote", OUT_MD)
  359|     print("CONCLUSION:", conclusion["summary"])
  360|     print("top1 d_disp", top1["d_disp"])
  361|     print("top1 d_ret", top1["d_ret"])
  362|     print("top1 d_tr", top1["d_tr"])
  363|     return 0

### scripts.analysis.compare_guard_ablation_datasets:arm_map  (scripts/analysis/compare_guard_ablation_datasets.py:23-53)
   23| def arm_map(report: dict) -> dict:
   24|     out = {}
   25|     for a in report.get("arms") or []:
   26|         aid = a["arm_id"]
   27|         base = {
   28|             "n_retest": a["throughput"]["n_retest"],
   29|             "trades": a["throughput"]["approved_trades"],
   30|             "disp": a["structure"].get("n_displacement"),
   31|             "exp": a["structure"].get("n_expansion"),
   32|             "sweep": a["structure"].get("n_sweep"),
   33|             "avg_rr": a["expectancy"]["avg_rr_net"],
   34|             "pnl": a["expectancy"]["total_pnl_rr_net"],
   35|         }
   36|         if aid == "baseline":
   37|             base.update(
   38|                 {k: 0 for k in ("d_ret", "d_tr", "d_disp", "d_exp", "d_pnl", "d_avg")}
   39|             )
   40|         else:
   41|             d = a.get("delta_vs_baseline") or {}
   42|             base.update(
   43|                 {
   44|                     "d_ret": d.get("delta_n_retest") or 0,
   45|                     "d_tr": d.get("delta_approved_trades") or 0,
   46|                     "d_disp": d.get("delta_n_displacement") or 0,
   47|                     "d_exp": d.get("delta_n_expansion") or 0,
   48|                     "d_pnl": d.get("delta_total_pnl_rr_net") or 0,
   49|                     "d_avg": d.get("delta_avg_rr_net") or 0,
   50|                 }
   51|             )
   52|         out[aid] = base
   53|     return out

### scripts.analysis.compare_guard_ablation_datasets:spearman_top  (scripts/analysis/compare_guard_ablation_datasets.py:62-72)
   62| def spearman_top(rank_a: list, rank_b: list) -> dict:
   63|     """Spearman on common arms using rank positions."""
   64|     pos_a = {a: i + 1 for i, (a, _) in enumerate(rank_a)}
   65|     pos_b = {a: i + 1 for i, (a, _) in enumerate(rank_b)}
   66|     common = sorted(set(pos_a) & set(pos_b))
   67|     if len(common) < 2:
   68|         return {"n": len(common), "rho": None}
   69|     n = len(common)
   70|     d2 = sum((pos_a[a] - pos_b[a]) ** 2 for a in common)
   71|     rho = 1 - (6 * d2) / (n * (n * n - 1))
   72|     return {"n": n, "rho": round(rho, 4), "arms": common}
TRIVIAL (omitted, <= 4 lines): rank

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


============================== PACKET D-0029 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0029 (tier D) - root scripts.analysis.compress_logs_for_llm:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _expand_globs -> _read_run_id_from_jsonl -> compress -> _iter_records -> _quantile
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.compress_logs_for_llm:main  (scripts/analysis/compress_logs_for_llm.py:265-320)
  265| def main(argv=None) -> int:
  266|     ap = argparse.ArgumentParser(description=__doc__)
  267|     ap.add_argument("--logs", nargs="+", required=True,
  268|                     help="One or more JSONL paths (globs allowed)")
  269|     ap.add_argument("--output", type=Path, default=None,
  270|                     help="Destination JSON file. Required unless --instrument is provided.")
  271|     ap.add_argument("--instrument", default="",
  272|                     help="Instrument label (e.g. EURUSD, BTCUSDT). When provided and "
  273|                          "--output is absent, output is run-scoped: "
  274|                          "logs/{instrument}/{run_id}/compressed.json")
  275|     ap.add_argument("--run-id", default=None,
  276|                     help="Override run_id for output path "
  277|                          "(default: read from JSONL run_header)")
  278|     ap.add_argument("--top-n-features", type=int, default=8)
  279|     args = ap.parse_args(argv)
  280| 
  281|     logging.basicConfig(
  282|         level=logging.INFO,
  283|         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
  284|     )
  285| 
  286|     # Upfront input validation (must happen before output path resolution so we
  287|     # can read the run_header from the first JSONL file)
  288|     expanded = _expand_globs(args.logs)
  289|     missing = [p for p in expanded if not p.exists()]
  290|     if missing:
  291|         for p in missing:
  292|             print(f"ERROR: input file not found: {p}", file=sys.stderr)
  293|         return 1
  294|     paths = expanded
  295| 
  296|     # Resolve output path (run-scoped when instrument is given)
  297|     if args.output is None:
  298|         _run_id = args.run_id
  299|         if not _run_id and paths:
  300|             _run_id = _read_run_id_from_jsonl(paths[0])
  301|         if args.instrument and _run_id:
  302|             args.output = Path("logs") / args.instrument / _run_id / "compressed.json"
  303|         elif args.instrument:
  304|             # Fallback: no run_id available (old flat JSONL without run_header)
  305|             args.output = Path("logs") / f"compressed_{args.instrument}.json"
  306|         else:
  307|             print("ERROR: --output is required when --instrument is not given.",
  308|                   file=sys.stderr)
  309|             return 1
  310| 
  311|     summary = compress(paths, top_n_features=args.top_n_features)
  312| 
  313|     args.output.parent.mkdir(parents=True, exist_ok=True)
  314|     args.output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
  315|     logger.info(
  316|         "compressed %d files -> %s (%d records)",
  317|         len(paths), args.output, summary["summary"]["n_total"],
  318|     )
  319|     print(f"OUTPUT:compressed:{args.output.resolve()}")
  320|     return 0

### scripts.analysis.compress_logs_for_llm:_expand_globs  (scripts/analysis/compress_logs_for_llm.py:254-262)
  254| def _expand_globs(patterns: list[str]) -> list[Path]:
  255|     paths: list[Path] = []
  256|     for pat in patterns:
  257|         matched = sorted(glob.glob(pat))
  258|         if matched:
  259|             paths.extend(Path(m) for m in matched)
  260|         else:
  261|             paths.append(Path(pat))
  262|     return paths

### scripts.analysis.compress_logs_for_llm:_read_run_id_from_jsonl  (scripts/analysis/compress_logs_for_llm.py:242-251)
  242| def _read_run_id_from_jsonl(path: Path) -> str:
  243|     """Return run_id from the first-line run_header of a JSONL, or empty string."""
  244|     try:
  245|         with path.open("r", encoding="utf-8") as fh:
  246|             rec = json.loads(fh.readline().strip())
  247|         if rec.get("type") == "run_header":
  248|             return rec.get("run_id", "")
  249|     except Exception:
  250|         pass
  251|     return ""

### scripts.analysis.compress_logs_for_llm:compress  (scripts/analysis/compress_logs_for_llm.py:96-239)
   96| def compress(paths: list[Path], top_n_features: int = 8) -> dict:
   97|     n_total = 0
   98|     counts_outcome: dict[str, int] = {}
   99|     counts_direction: dict[str, int] = {}
  100|     counts_instrument: dict[str, int] = {}
  101|     rr_values: list[float] = []
  102|     mae_values: list[float] = []
  103|     duration_values: list[int] = []
  104| 
  105|     # Streaming sums for per-feature correlation with rr
  106|     feature_sum_x: dict[str, float] = {}
  107|     feature_sum_x2: dict[str, float] = {}
  108|     feature_sum_xy: dict[str, float] = {}
  109|     feature_count: dict[str, int] = {}
  110| 
  111|     rr_sum = 0.0
  112|     rr_sum_sq = 0.0
  113| 
  114|     # Mean features per outcome bucket
  115|     feature_bucket_sum: dict[str, dict[str, float]] = {"TP_HIT": {}, "SL_HIT": {}}
  116|     feature_bucket_count: dict[str, int] = {"TP_HIT": 0, "SL_HIT": 0}
  117| 
  118|     severe_mae: list[dict] = []
  119|     sl_clusters: list[dict] = []
  120| 
  121|     for rec in _iter_records(paths):
  122|         n_total += 1
  123|         outcome = str(rec.get("outcome", "UNKNOWN"))
  124|         direction = str(rec.get("direction", "UNKNOWN"))
  125|         instrument = str(rec.get("instrument", "UNKNOWN"))
  126|         rr = float(rec.get("rr_achieved", 0.0) or 0.0)
  127|         mae = float(rec.get("mae", 0.0) or 0.0)
  128|         duration = int(rec.get("duration_candles", 0) or 0)
  129| 
  130|         counts_outcome[outcome] = counts_outcome.get(outcome, 0) + 1
  131|         counts_direction[direction] = counts_direction.get(direction, 0) + 1
  132|         counts_instrument[instrument] = counts_instrument.get(instrument, 0) + 1
  133|         rr_values.append(rr)
  134|         mae_values.append(mae)
  135|         duration_values.append(duration)
  136|         rr_sum += rr
  137|         rr_sum_sq += rr * rr
  138| 
  139|         feats = rec.get("features") or {}
  140|         if isinstance(feats, dict):
  141|             for fname, fval in feats.items():
  142|                 try:
  143|                     fv = float(fval)
  144|                 except (TypeError, ValueError):
  145|                     continue
  146|                 feature_sum_x[fname] = feature_sum_x.get(fname, 0.0) + fv
  147|                 feature_sum_x2[fname] = feature_sum_x2.get(fname, 0.0) + fv * fv
  148|                 feature_sum_xy[fname] = feature_sum_xy.get(fname, 0.0) + fv * rr
  149|                 feature_count[fname] = feature_count.get(fname, 0) + 1
  150|                 if outcome in feature_bucket_sum:
  151|                     feature_bucket_sum[outcome][fname] = \
  152|                         feature_bucket_sum[outcome].get(fname, 0.0) + fv
  153| 
  154|         if outcome in feature_bucket_count:
  155|             feature_bucket_count[outcome] += 1
  156| 
  157|         if mae <= -0.005:
  158|             if len(severe_mae) < 32:
  159|                 severe_mae.append({
  160|                     "timestamp": rec.get("timestamp"),
  161|                     "instrument": instrument,
  162|                     "direction": direction,
  163|                     "mae": mae,
  164|                     "rr_achieved": rr,
  165|                 })
  166| 
  167|     if n_total == 0:
  168|         raise ValueError("No records found in inputs.")
  169| 
  170|     rr_values.sort()
  171|     rr_mean = rr_sum / n_total
  172|     rr_var = max(0.0, rr_sum_sq / n_total - rr_mean * rr_mean)
  173|     rr_std = math.sqrt(rr_var)
  174| 
  175|     correlations: dict[str, float] = {}
  176|     for fname, count in feature_count.items():
  177|         if count < 30:
  178|             continue
  179|         sum_x = feature_sum_x[fname]
  180|         sum_x2 = feature_sum_x2[fname]
  181|         sum_xy = feature_sum_xy[fname]
  182|         n = count
  183|         mean_x = sum_x / n
  184|         var_x = max(0.0, sum_x2 / n - mean_x * mean_x)
  185|         cov_xy = sum_xy / n - mean_x * rr_mean
  186|         denom = math.sqrt(var_x * rr_var)
  187|         if denom <= 1e-12:
  188|             continue
  189|         correlations[fname] = float(round(cov_xy / denom, 4))
  190| 
  191|     sorted_corrs = sorted(correlations.items(), key=lambda kv: kv[1], reverse=True)
  192|     top_positive = sorted_corrs[:top_n_features]
  193|     top_negative = sorted_corrs[-top_n_features:][::-1] if sorted_corrs else []
  194| 
  195|     feature_deltas: dict[str, float] = {}
  196|     if feature_bucket_count["TP_HIT"] and feature_bucket_count["SL_HIT"]:
  197|         for fname in feature_sum_x.keys():
  198|             tp_mean = (
  199|                 feature_bucket_sum["TP_HIT"].get(fname, 0.0)
  200|                 / feature_bucket_count["TP_HIT"]
  201|             )
  202|             sl_mean = (
  203|                 feature_bucket_sum["SL_HIT"].get(fname, 0.0)
  204|                 / feature_bucket_count["SL_HIT"]
  205|             )
  206|             feature_deltas[fname] = float(round(tp_mean - sl_mean, 4))
  207| 
  208|     sorted_deltas = sorted(
  209|         feature_deltas.items(), key=lambda kv: abs(kv[1]), reverse=True
  210|     )[:top_n_features]
  211| 
  212|     # Anomaly: any outcome accounts for >70% of records
  213|     for outcome, count in counts_outcome.items():
  214|         share = count / n_total
  215|         if share > 0.7:
  216|             sl_clusters.append({
  217|                 "outcome": outcome,
  218|                 "share": round(share, 4),
  219|                 "count": count,
  220|             })
  221| 
  222|     summary = {
  223|         "n_total":      n_total,
  224|         "rr_mean":      round(rr_mean, 4),
  225|         "rr_std":       round(rr_std, 4),
  226|         "rr_p10":       round(_quantile(rr_values, 0.10), 4),
  227|         "rr_p50":       round(_quantile(rr_values, 0.50), 4),
  228|         "rr_p90":       round(_quantile(rr_values, 0.90), 4),
  229|         "counts_outcome":    counts_outcome,
  230|         "counts_direction":  counts_direction,
  231|         "counts_instrument": counts_instrument,
  232|     }
  233|     data = {
  234|         "top_positive_corr": top_positive,
  235|         "top_negative_corr": top_negative,
  236|         "top_tp_minus_sl_delta": sorted_deltas,
  237|     }
  238|     anomalies = severe_mae + sl_clusters
  239|     return {"summary": summary, "data": data, "anomalies": anomalies}

### scripts.analysis.compress_logs_for_llm:_iter_records  (scripts/analysis/compress_logs_for_llm.py:42-86)
   42| def _iter_records(paths: Iterable[Path]):
   43|     for p in paths:
   44|         try:
   45|             fh = p.open("r", encoding="utf-8")
   46|         except OSError as exc:
   47|             logger.warning("skip %s: %s", p, exc)
   48|             continue
   49|         malformed = 0
   50|         valid = 0
   51|         with fh:
   52|             for lineno, line in enumerate(fh, 1):
   53|                 line = line.strip()
   54|                 if not line:
   55|                     continue
   56|                 try:
   57|                     rec = json.loads(line)
   58|                     valid += 1
   59|                     yield rec
   60|                 except json.JSONDecodeError as exc:
   61|                     malformed += 1
   62|                     emit_integrity_event(
   63|                         "JSONL_CORRUPTION",
   64|                         "WARNING",
   65|                         "compress_logs_for_llm",
   66|                         {
   67|                             "path":        str(p),
   68|                             "line_number": lineno,
   69|                             "raw_preview": line[:160],
   70|                             "error":       str(exc),
   71|                         },
   72|                     )
   73|                     continue
   74|         total = malformed + valid
   75|         if total and (malformed / total) > MAX_CORRUPTION_RATIO:
   76|             emit_integrity_event(
   77|                 "JSONL_CORRUPTION_THRESHOLD_EXCEEDED",
   78|                 "ERROR",
   79|                 "compress_logs_for_llm",
   80|                 {
   81|                     "path":             str(p),
   82|                     "malformed_lines":  malformed,
   83|                     "valid_lines":      valid,
   84|                     "corruption_ratio": malformed / total,
   85|                 },
   86|             )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): _quantile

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


============================== PACKET D-0033 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0033 (tier D) - root scripts.analysis.config_reachability:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _is_tooling -> _is_dormant [i] -> _attr_refs [i] -> _dynamic_family_refs [i] -> render_md [i] -> build_graph [i] -> render_graph_md [i]
- Called from: scripts.analysis.config_reachability:_classify_refs, scripts.analysis.config_reachability:build_report, scripts.analysis.config_reachability:main
KNOWN (already recorded - do NOT re-report these):
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_reachability:_attr_refs  (scripts/analysis/config_reachability.py:162-175)
  162| def _attr_refs(token: str, corpus: dict[Path, str]) -> list[str]:
  163|     """Rel-paths of src files using `token` as an ATTRIBUTE access (`.token`).
  164| 
  165|     For CRTConfig fields, consumption is `cfg.<field>` / `self.config.<field>`. The
  166|     leading dot cleanly excludes the dataclass declaration line (`field: type = ...`,
  167|     no dot) WITHOUT excluding the file — so the engine logic that lives alongside the
  168|     CRTConfig definition in crt_engine_v2.py is correctly counted as a consumer.
  169|     """
  170|     pat = re.compile(r"\." + re.escape(token) + r"(?![A-Za-z0-9_])")
  171|     hits: list[str] = []
  172|     for path, text in corpus.items():
  173|         if pat.search(text):
  174|             hits.append(path.relative_to(_ROOT).as_posix())
  175|     return sorted(hits)

### scripts.analysis.config_reachability:_dynamic_family_refs  (scripts/analysis/config_reachability.py:199-206)
  199| def _dynamic_family_refs(token: str, bases: dict[str, list[str]]) -> list[str]:
  200|     """A CRTConfig field is dynamically consumed if its name starts with any
  201|     getattr f-string base (so `tp1_atr_multiplier_liq_sweep` matches base
  202|     `tp1_atr_multiplier_` regardless of how many underscores the suffix has)."""
  203|     for base, files in bases.items():
  204|         if token.startswith(base):
  205|             return files
  206|     return []

### scripts.analysis.config_reachability:render_md  (scripts/analysis/config_reachability.py:386-461)
  386| def render_md(report: dict) -> str:
  387|     lines = [
  388|         "# Config Reachability Report",
  389|         "",
  390|         f"> Generated `{report['generated_at']}` · ACTIVE_VERSION = "
  391|         f"`{report['active_version']}` · branch-scoped (CLAUDE.md §4.0).",
  392|         "> Auto-generated by `scripts/analysis/config_reachability.py` — re-run to refresh.",
  393|         "",
  394|         "## Verdict summary",
  395|         "",
  396|         "| Verdict | Count |",
  397|         "|---|---|",
  398|     ]
  399|     for verdict in ("READ_AND_USED", "TOOLING_ONLY", "READ_BUT_INERT", "SHADOW_ONLY",
  400|                     "DOC_ONLY", "DEAD", "HARDCODED_OVERRIDE", "METADATA"):
  401|         if verdict in report["summary"]:
  402|             lines.append(f"| {verdict} | {report['summary'][verdict]} |")
  403|     lines += [
  404|         "",
  405|         "**Legend** — READ_AND_USED: loads and consumed by live src/ code · TOOLING_ONLY: "
  406|         "consumed only by scripts/ (CLI / research / training) — a real consumer, not the "
  407|         "live spine · READ_BUT_INERT: loads but never referenced · SHADOW_ONLY: only "
  408|         "dormant/sidecar code reads it (F-012) · DEAD: cannot be consumed · METADATA: "
  409|         "bookkeeping. HARDCODED_OVERRIDE is advisory and requires manual dataflow "
  410|         "confirmation (not auto-assigned).",
  411|         "",
  412|         "## Per-key verdicts",
  413|         "",
  414|         "| Section | Key | Verdict | Evidence (first ref) | Note |",
  415|         "|---|---|---|---|---|",
  416|     ]
  417|     for k in report["keys"]:
  418|         ev = k["evidence"][0] if k["evidence"] else "—"
  419|         n_more = len(k["evidence"]) - 1
  420|         ev_str = f"`{ev}`" + (f" (+{n_more})" if n_more > 0 else "")
  421|         lines.append(
  422|             f"| {k['section']} | `{k['key']}` | {k['verdict']} | {ev_str} | {k['note']} |"
  423|         )
  424|     # Flag the inert / dead for quick scanning
  425|     flagged = [k for k in report["keys"]
  426|                if k["verdict"] in ("READ_BUT_INERT", "DEAD", "SHADOW_ONLY")]
  427|     lines += ["", "## Flagged (inert / dead / shadow)", ""]
  428|     if flagged:
  429|         for k in flagged:
  430|             lines.append(f"- **{k['verdict']}** `{k['section']}.{k['key']}` — {k['note'] or 'no live reference found'}")
  431|     else:
  432|         lines.append("_None._")
  433|     # ── Confidence & limitations (travels with the artifact; §6.5 Authority Ladder) ──
  434|     lines += [
  435|         "",
  436|         "## Confidence & limitations",
  437|         "",
  438|         "This is a **best-effort STATIC analyzer** (string-literal + attribute matching over "
  439|         "the src/ + scripts/ corpus — no dataflow). Read the verdicts at their true confidence:",
  440|         "",
  441|         "- **DEAD = structurally decidable → Certain.** A key with no CRTConfig field and no "
  442|         "section-literal load genuinely cannot be consumed. `--check` gates on this.",
  443|         "- **READ_AND_USED → referenced is Likely, *consumed in a decision* is only Possible.** "
  444|         "A literal match proves the name appears in live code, not that its value influences an "
  445|         "outcome (it may be logged, shadowed by a hardcoded value, or read-then-discarded).",
  446|         "- **TOOLING_ONLY / SHADOW_ONLY / READ_BUT_INERT → advisory.** TOOLING_ONLY = a real "
  447|         "consumer but outside the spine (tuner / dataset builders); INERT here means *no literal "
  448|         "reference in src/+scripts/*, NOT provably dead — confirm via the evidence column and the "
  449|         "curated notes before treating any as removable.",
  450|         "",
  451|         "**Scope:** scans `src/` (live spine) + `scripts/` (tooling); `tests/` is excluded. "
  452|         "String-literal matching can over-count (same-named unrelated strings) and can miss "
  453|         "keys consumed only as a whole-dict cfg_override (see curated notes).",
  454|         "",
  455|         "**§6.5 caveat — GREEN certifies plumbing, not correctness.** 0 DEAD + no link-rot means "
  456|         "nothing is structurally orphaned; it says NOTHING about whether a knob behaves correctly "
  457|         "or carries economic authority (*tunable ≠ authority*). Authority is earned only by "
  458|         "demonstrated ΔG001, never by appearing here.",
  459|     ]
  460|     lines.append("")
  461|     return "\n".join(lines)

### scripts.analysis.config_reachability:build_graph  (scripts/analysis/config_reachability.py:464-505)
  464| def build_graph(report: dict) -> dict:
  465|     """Config-key -> consumer-file graph (target-strategy-architecture.md §13 item9 /
  466|     §14.H "generated config->consumer graph"). A thin re-projection of the SAME
  467|     evidence `build_report()` already resolved — no new analysis, no new corpus scan.
  468| 
  469|     Node ids are namespaced so config keys and file paths never collide:
  470|       "cfg:<section>.<key>"   — a config key
  471|       "file:<path>"           — a consumer file (evidence entry)
  472|     Edges are directed key -> file ("this file reads this key"), one per
  473|     (key, evidence-file) pair, deduplicated.
  474|     """
  475|     nodes: dict[str, dict] = {}
  476|     edges: list[dict] = []
  477|     seen_edges: set[tuple[str, str]] = set()
  478| 
  479|     for row in report["keys"]:
  480|         key_id = f"cfg:{row['section']}.{row['key']}"
  481|         if key_id not in nodes:
  482|             nodes[key_id] = {
  483|                 "id": key_id, "type": "config_key",
  484|                 "section": row["section"], "key": row["key"],
  485|                 "verdict": row["verdict"],
  486|             }
  487|         for ev in row["evidence"]:
  488|             file_id = f"file:{ev}"
  489|             if file_id not in nodes:
  490|                 nodes[file_id] = {"id": file_id, "type": "file", "path": ev}
  491|             edge_key = (key_id, file_id)
  492|             if edge_key not in seen_edges:
  493|                 seen_edges.add(edge_key)
  494|                 edges.append({"from": key_id, "to": file_id})
  495| 
  496|     return {
  497|         "generated_at":   report["generated_at"],
  498|         "active_version": report["active_version"],
  499|         "source":         "scripts/analysis/config_reachability.py --graph "
  500|                            "(re-projection of build_report()'s evidence — no new scan)",
  501|         "node_count":     len(nodes),
  502|         "edge_count":     len(edges),
  503|         "nodes":          list(nodes.values()),
  504|         "edges":          edges,
  505|     }

### scripts.analysis.config_reachability:render_graph_md  (scripts/analysis/config_reachability.py:508-534)
  508| def render_graph_md(graph: dict) -> str:
  509|     by_file: dict[str, list[str]] = {}
  510|     for e in graph["edges"]:
  511|         by_file.setdefault(e["to"], []).append(e["from"])
  512| 
  513|     lines = [
  514|         "# Config -> Consumer Graph",
  515|         "",
  516|         f"> Generated `{graph['generated_at']}` · ACTIVE_VERSION = `{graph['active_version']}`.",
  517|         "> Auto-generated by `scripts/analysis/config_reachability.py --graph` — re-run to "
  518|         "refresh. Re-projection of config-reachability-report.json's evidence; not a new scan.",
  519|         "",
  520|         f"{graph['node_count']} nodes ({sum(1 for n in graph['nodes'] if n['type'] == 'config_key')} "
  521|         f"config keys, {sum(1 for n in graph['nodes'] if n['type'] == 'file')} consumer files), "
  522|         f"{graph['edge_count']} edges.",
  523|         "",
  524|         "## Consumer file -> config keys it reads",
  525|         "",
  526|     ]
  527|     for file_id in sorted(by_file):
  528|         path = file_id[len("file:"):]
  529|         keys = sorted(k[len("cfg:"):] for k in by_file[file_id])
  530|         lines.append(f"- `{path}`")
  531|         for k in keys:
  532|             lines.append(f"  - {k}")
  533|     lines.append("")
  534|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): _is_tooling, _is_dormant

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


============================== PACKET D-0035 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0035 (tier D) - root scripts.analysis.config_reachability:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _load_corpus -> _iter_src_py -> _getattr_fstring_bases -> _string_literal_refs -> _references -> _classify_refs
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_reachability:main  (scripts/analysis/config_reachability.py:537-578)
  537| def main() -> int:
  538|     ap = argparse.ArgumentParser(description="Config reachability analyzer (read-only).")
  539|     ap.add_argument("--check", action="store_true",
  540|                     help="exit 1 if any DEAD key is found (CI guard)")
  541|     ap.add_argument("--out-dir", default="docs/research-readiness")
  542|     ap.add_argument("--graph", action="store_true",
  543|                     help="also emit the config->consumer graph (§13 item9 / §14.H) to "
  544|                          "docs/architecture/config-consumer-graph.generated.{json,md}")
  545|     args = ap.parse_args()
  546| 
  547|     report = build_report()
  548|     out_dir = _ROOT / args.out_dir
  549|     out_dir.mkdir(parents=True, exist_ok=True)
  550|     (out_dir / "config-reachability-report.json").write_text(
  551|         json.dumps(report, indent=2), encoding="utf-8")
  552|     (out_dir / "config-reachability-report.md").write_text(
  553|         render_md(report), encoding="utf-8")
  554| 
  555|     print(f"ACTIVE_VERSION = {report['active_version']}")
  556|     for verdict, n in sorted(report["summary"].items()):
  557|         print(f"  {verdict:<18} {n}")
  558|     print(f"Report → {args.out_dir}/config-reachability-report.{{json,md}}")
  559| 
  560|     if args.graph:
  561|         graph = build_graph(report)
  562|         graph_dir = _ROOT / "docs" / "architecture"
  563|         graph_dir.mkdir(parents=True, exist_ok=True)
  564|         (graph_dir / "config-consumer-graph.generated.json").write_text(
  565|             json.dumps(graph, indent=2), encoding="utf-8")
  566|         (graph_dir / "config-consumer-graph.generated.md").write_text(
  567|             render_graph_md(graph), encoding="utf-8")
  568|         print(f"Graph → docs/architecture/config-consumer-graph.generated.{{json,md}} "
  569|               f"({graph['node_count']} nodes, {graph['edge_count']} edges)")
  570| 
  571|     if args.check:
  572|         dead = [k for k in report["keys"] if k["verdict"] == "DEAD"]
  573|         if dead:
  574|             print(f"\nDEAD keys ({len(dead)}):")
  575|             for k in dead:
  576|                 print(f"  {k['section']}.{k['key']}")
  577|             return 1
  578|     return 0

### scripts.analysis.config_reachability:build_report  (scripts/analysis/config_reachability.py:252-362)
  252| def build_report() -> dict:
  253|     version = get_active_version()
  254|     cfg = get_full_config_dict(version)
  255|     crt_fields = {f.name for f in dataclasses.fields(CRTConfig)}
  256|     corpus = _load_corpus()
  257|     getattr_bases = _getattr_fstring_bases(corpus)
  258| 
  259|     # Which sections are reachable? A section is loaded if its name appears as a
  260|     # string literal anywhere in src/ — accessor-agnostic (covers get_prod_section
  261|     # aliases, full_cfg["section"] dict access, and from_prod_config patterns).
  262|     section_loaded: dict[str, list[str]] = {}
  263|     for section in cfg:
  264|         section_loaded[section] = _string_literal_refs(section, corpus)
  265| 
  266|     keys: list[dict] = []
  267| 
  268|     def add(section: str, key: str, verdict: str, evidence, note: str = "") -> None:
  269|         # curated, manually-verified hardcoded-override reclassification
  270|         if key in _HARDCODED_OVERRIDES and verdict in ("READ_BUT_INERT", "DEAD"):
  271|             verdict = "HARDCODED_OVERRIDE"
  272|             note = _HARDCODED_OVERRIDES[key]
  273|         # curated indirect-consumer NOTE — annotation only, never changes the verdict
  274|         ck = f"{section}.{key}"
  275|         if ck in _INDIRECT_CONSUMERS and not note:
  276|             note = _INDIRECT_CONSUMERS[ck]
  277|         keys.append({
  278|             "section": section, "key": key, "verdict": verdict,
  279|             "evidence": evidence if isinstance(evidence, list) else [evidence],
  280|             "note": note,
  281|         })
  282| 
  283|     for section, value in cfg.items():
  284|         # ── metadata top-level keys ─────────────────────────────────────────
  285|         if section in _METADATA_KEYS:
  286|             add(section, "<section>", "METADATA", [], "bookkeeping, not a tunable")
  287|             continue
  288| 
  289|         # ── CRTConfig load-path sections (params / crt_engine) ──────────────
  290|         if section in ("params", "crt_engine") and isinstance(value, dict):
  291|             for key, _ in value.items():
  292|                 if key in _CRT_META_SUBDICTS:
  293|                     hits = _references(key, corpus, exclude=("crt_engine_v2.py",))
  294|                     add(section, key, _classify_refs(hits) if hits else "READ_BUT_INERT",
  295|                         hits, "resolver-handled meta sub-dict")
  296|                     continue
  297|                 if key in crt_fields:
  298|                     # field loads; is the attribute (`.field`) consumed anywhere?
  299|                     # Attribute-style match excludes the declaration line itself.
  300|                     hits = _attr_refs(key, corpus)
  301|                     if hits:
  302|                         add(section, key, _classify_refs(hits), hits)
  303|                     else:
  304|                         # no static attr access → try dynamic getattr dispatch,
  305|                         # then a literal string read (getattr(cfg, "field")).
  306|                         dyn = _dynamic_family_refs(key, getattr_bases)
  307|                         if dyn:
  308|                             add(section, key, _classify_refs(dyn), dyn,
  309|                                 "consumed via dynamic getattr() dispatch")
  310|                         else:
  311|                             lit = _string_literal_refs(key, corpus)
  312|                             if lit:
  313|                                 add(section, key, _classify_refs(lit), lit,
  314|                                     "read as string-literal getattr key")
  315|                             else:
  316|                                 add(section, key, "READ_BUT_INERT", [],
  317|                                     "loads into CRTConfig but never consumed")
  318|                 else:
  319|                     add(section, key, "DEAD", [],
  320|                         "not a CRTConfig field — stripped/ignored at load")
  321|             continue
  322| 
  323|         # ── engine_runner (resolvers in production_config ARE consumers) ────
  324|         if section == "engine_runner" and isinstance(value, dict):
  325|             for key, _ in value.items():
  326|                 hits = _string_literal_refs(key, corpus)
  327|                 add(section, key, _classify_refs(hits), hits)
  328|             continue
  329| 
  330|         # ── all other dict sections: reachable iff the section name appears as
  331|         #    a string literal in src/; per-key consumption via key string literal ─
  332|         if isinstance(value, dict):
  333|             sec_load = section_loaded.get(section, [])
  334|             if not sec_load:
  335|                 add(section, "<section>", "DEAD", [],
  336|                     "section name never referenced as a string literal in src/")
  337|                 for key in value:
  338|                     add(section, key, "DEAD", [], "parent section never loaded")
  339|                 continue
  340|             for key, _ in value.items():
  341|                 hits = _string_literal_refs(key, corpus)
  342|                 add(section, key, _classify_refs(hits), hits)
  343|         else:
  344|             # scalar top-level non-metadata key
  345|             hits = _string_literal_refs(section, corpus)
  346|             add(section, "<scalar>", _classify_refs(hits), hits)
  347| 
  348|     # ── summary ─────────────────────────────────────────────────────────────
  349|     summary: dict[str, int] = {}
  350|     for k in keys:
  351|         summary[k["verdict"]] = summary.get(k["verdict"], 0) + 1
  352| 
  353|     return {
  354|         "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
  355|         "active_version": version,
  356|         "crtconfig_field_count": len(crt_fields),
  357|         "section_loaded_via_get_prod_section": {
  358|             s: v for s, v in section_loaded.items() if v
  359|         },
  360|         "summary": summary,
  361|         "keys": keys,
  362|     }

### scripts.analysis.config_reachability:_load_corpus  (scripts/analysis/config_reachability.py:137-144)
  137| def _load_corpus() -> dict[Path, str]:
  138|     corpus: dict[Path, str] = {}
  139|     for p in _iter_src_py():
  140|         try:
  141|             corpus[p] = p.read_text(encoding="utf-8", errors="replace")
  142|         except OSError:
  143|             continue
  144|     return corpus

### scripts.analysis.config_reachability:_iter_src_py  (scripts/analysis/config_reachability.py:119-134)
  119| def _iter_src_py() -> list[Path]:
  120|     """All .py under the corpus roots (src/ + scripts/), minus excluded dirs.
  121| 
  122|     scripts/ is included so a knob consumed only by CLI/research/training tooling is
  123|     classified TOOLING_ONLY (a real consumer) instead of a false READ_BUT_INERT. tests/
  124|     is NOT a corpus root — test fixtures are not production consumption.
  125|     """
  126|     out: list[Path] = []
  127|     for root in _CORPUS_ROOTS:
  128|         if not root.exists():
  129|             continue
  130|         out.extend(
  131|             p for p in root.rglob("*.py")
  132|             if not any(part in _PY_EXCLUDE_DIRS for part in p.parts)
  133|         )
  134|     return out

### scripts.analysis.config_reachability:_getattr_fstring_bases  (scripts/analysis/config_reachability.py:185-196)
  185| def _getattr_fstring_bases(corpus: dict[Path, str]) -> dict[str, list[str]]:
  186|     """Map each f-string key-base (ending in '_') → files that use it AND getattr."""
  187|     bases: dict[str, list[str]] = {}
  188|     for path, text in corpus.items():
  189|         if "getattr" not in text:
  190|             continue
  191|         rel = path.relative_to(_ROOT).as_posix()
  192|         for m in _FSTRING_BASE.finditer(text):
  193|             base = m.group(1)
  194|             if len(base) >= 6:                       # avoid spuriously short bases
  195|                 bases.setdefault(base, []).append(rel)
  196|     return {b: sorted(set(v)) for b, v in bases.items()}

### scripts.analysis.config_reachability:_string_literal_refs  (scripts/analysis/config_reachability.py:209-221)
  209| def _string_literal_refs(token: str, corpus: dict[Path, str]) -> list[str]:
  210|     """Rel-paths of src files where `token` appears as a quoted string literal.
  211| 
  212|     This is accessor-agnostic: it catches get_prod_section aliases, dict access
  213|     (full_cfg["section"]), and from_prod_config(cfg["section"]) patterns alike —
  214|     the literal section/key name must appear in code regardless of how it is read.
  215|     """
  216|     pat = re.compile(r"""['"]""" + re.escape(token) + r"""['"]""")
  217|     hits: list[str] = []
  218|     for path, text in corpus.items():
  219|         if pat.search(text):
  220|             hits.append(path.relative_to(_ROOT).as_posix())
  221|     return sorted(hits)

### scripts.analysis.config_reachability:_references  (scripts/analysis/config_reachability.py:147-159)
  147| def _references(token: str, corpus: dict[Path, str],
  148|                 exclude: tuple[str, ...] = ()) -> list[str]:
  149|     """Return rel-paths of src files that reference `token` as a whole word,
  150|     skipping files whose path contains any `exclude` fragment."""
  151|     pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(token) + r"(?![A-Za-z0-9_])")
  152|     hits: list[str] = []
  153|     for path, text in corpus.items():
  154|         rel = path.relative_to(_ROOT).as_posix()
  155|         if any(frag in rel for frag in exclude):
  156|             continue
  157|         if pat.search(text):
  158|             hits.append(rel)
  159|     return sorted(hits)

### scripts.analysis.config_reachability:_classify_refs  (scripts/analysis/config_reachability.py:234-249)
  234| def _classify_refs(hits: list[str]) -> str:
  235|     """Given the files that reference a token, derive the verdict by precedence:
  236|     live src/ (non-dormant) > scripts/ (tooling) > dormant src/ only > nowhere.
  237| 
  238|     A knob read by the live spine is READ_AND_USED even if tooling also reads it; a knob
  239|     read only by a real CLI/training script is TOOLING_ONLY (more alive than a sidecar-only
  240|     knob); a knob read only inside dormant/sidecar modules is SHADOW_ONLY; none = INERT.
  241|     """
  242|     if not hits:
  243|         return "READ_BUT_INERT"
  244|     live_src = [h for h in hits if not _is_tooling(h) and not _is_dormant(h)]
  245|     if live_src:
  246|         return "READ_AND_USED"
  247|     if any(_is_tooling(h) for h in hits):
  248|         return "TOOLING_ONLY"
  249|     return "SHADOW_ONLY"          # remaining hits are all dormant src/
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.config_reachability:render_md  scripts/analysis/config_reachability.py:386  `def render_md(report: dict) -> str:`
- scripts.analysis.config_reachability:build_graph  scripts/analysis/config_reachability.py:464  `def build_graph(report: dict) -> dict:`  - Config-key -> consumer-file graph (target-strategy-architecture.md §13 item9 /
- scripts.analysis.config_reachability:render_graph_md  scripts/analysis/config_reachability.py:508  `def render_graph_md(graph: dict) -> str:`
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- scripts.analysis.config_reachability:_attr_refs  scripts/analysis/config_reachability.py:162  `def _attr_refs(token: str, corpus: dict[Path, str]) -> list[str]:`  - Rel-paths of src files using `token` as an ATTRIBUTE access (`.token`).
- scripts.analysis.config_reachability:_dynamic_family_refs  scripts/analysis/config_reachability.py:199  `def _dynamic_family_refs(token: str, bases: dict[str, list[str]]) -> list[str]:`  - A CRTConfig field is dynamically consumed if its name starts with any
- scripts.analysis.config_reachability:_is_tooling  scripts/analysis/config_reachability.py:229  `def _is_tooling(rel: str) -> bool:`  - A reference living under scripts/ = CLI / research / training tooling (not spine).
- scripts.analysis.config_reachability:_is_dormant  scripts/analysis/config_reachability.py:224  `def _is_dormant(rel: str) -> bool:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], add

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


============================== PACKET D-0037 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0037 (tier D) - root scripts.analysis.consensus_sweep:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_grid -> _run_one -> _profit_factor -> _score -> _verdict -> _deltas
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.consensus_sweep:main  (scripts/analysis/consensus_sweep.py:223-348)
  223| def main(argv=None) -> int:
  224|     ap = argparse.ArgumentParser(description=__doc__)
  225|     ap.add_argument("--instrument", default="BNBUSDT")
  226|     ap.add_argument("--csv", default=None)
  227|     ap.add_argument("--output-dir",
  228|                     default=str(_ROOT / "results" / "consensus_sweep" / "_runs"))
  229|     ap.add_argument("--results-json", default=None)
  230|     ap.add_argument("--signals",   default=None,
  231|                     help="Comma-separated signal counts, e.g. '1,2,3'")
  232|     ap.add_argument("--agreement", default=None,
  233|                     help="Comma-separated agreement values, e.g. '0.50,0.55,0.60'")
  234|     args = ap.parse_args(argv)
  235| 
  236|     instrument = args.instrument
  237|     csv_path   = args.csv or str(_ROOT / "data" / f"{instrument}_M15.csv")
  238|     if not Path(csv_path).exists():
  239|         sys.exit(f"[ERROR] data file not found: {csv_path}")
  240|     Path(args.output_dir).mkdir(parents=True, exist_ok=True)
  241| 
  242|     signals_list    = ([int(x) for x in args.signals.split(",")]
  243|                        if args.signals else _DEFAULT_SIGNALS)
  244|     agreements_list = ([float(x) for x in args.agreement.split(",")]
  245|                        if args.agreement else _DEFAULT_AGREEMENTS)
  246| 
  247|     grid = _build_grid(signals_list, agreements_list)
  248|     n    = len(grid)
  249| 
  250|     print(f"[consensus_sweep] instrument={instrument}  prod={PROD_VERSION}")
  251|     print(f"[consensus_sweep] grid: {n} runs  "
  252|           f"signals={signals_list}  agreements={agreements_list}\n")
  253| 
  254|     rows: list[dict] = []
  255|     v0: dict | None  = None
  256| 
  257|     for i, (sig, agr) in enumerate(grid, 1):
  258|         label = (f"s{sig}_a{agr:.2f}_baseline" if (sig, agr) == BASELINE
  259|                  else f"s{sig}_a{agr:.2f}")
  260|         print(f"  [{i}/{n}] {label} ...", end=" ", flush=True)
  261|         row = _run_one(instrument, csv_path, args.output_dir, label, sig, agr)
  262| 
  263|         if row["is_baseline"]:
  264|             row["score"]          = 1.000
  265|             row["pass"]           = True
  266|             row["verdict"]        = {}
  267|             row["delta_pf_pct"]   = 0.0
  268|             row["delta_trades_pct"] = 0.0
  269|             row["delta_avg_rr_pct"] = 0.0
  270|             row["delta_dd_pct"]   = 0.0
  271|             v0 = row
  272|         elif v0 is not None:
  273|             row["score"]   = _score(row, v0)
  274|             verdict        = _verdict(row, v0)
  275|             row["pass"]    = verdict["PASS"]
  276|             row["verdict"] = verdict
  277|             row.update(_deltas(row, v0))
  278|         else:
  279|             # baseline not in grid (override mode), no relative scoring
  280|             row["score"] = None
  281|             row["pass"]  = None
  282|             row["verdict"] = {}
  283|             row.update({"delta_pf_pct": None, "delta_trades_pct": None,
  284|                         "delta_avg_rr_pct": None, "delta_dd_pct": None})
  285| 
  286|         rows.append(row)
  287|         pf_str = (f"{row['profit_factor']:.3f}" if row['profit_factor'] != float("inf")
  288|                   else "inf")
  289|         verdict_str = ""
  290|         if row["pass"] is True and not row["is_baseline"]:
  291|             verdict_str = "  [PASS]"
  292|         elif row["pass"] is False:
  293|             verdict_str = "  [fail]"
  294|         print(f"trades={row['approved_trades']}  PF={pf_str}  "
  295|               f"avg_rr={row['avg_rr_net']:+.3f}  "
  296|               f"maxDD={row['max_drawdown_pct']*100:.2f}%  "
  297|               f"score={row['score']}  {row['elapsed_s']}s{verdict_str}")
  298| 
  299|     # ── ASCII summary table (sorted by score desc, then PF, trades) ──────────
  300|     if len(rows) > 1 and v0 is not None:
  301|         ranked = sorted(
  302|             rows,
  303|             key=lambda r: (
  304|                 r["score"] if r["score"] is not None else -1,
  305|                 r["profit_factor"] if r["profit_factor"] != float("inf") else 999,
  306|                 r["approved_trades"],
  307|             ),
  308|             reverse=True,
  309|         )
  310|         print(f"\n{'─'*90}")
  311|         print(f"{'RANK':<5} {'LABEL':<28} {'SIG':>3} {'AGR':>5} "
  312|               f"{'TRADES':>7} {'PF':>7} {'AVG_RR':>7} {'DD%':>7} "
  313|               f"{'SCORE':>6} {'PASS':<5}")
  314|         print(f"{'─'*90}")
  315|         for rank, r in enumerate(ranked, 1):
  316|             pf_s  = f"{r['profit_factor']:.3f}" if r['profit_factor'] != float("inf") else "inf"
  317|             pass_s = "✓" if r["pass"] is True else ("✗" if r["pass"] is False else "–")
  318|             base_s = " *" if r["is_baseline"] else ""
  319|             print(f"{rank:<5} {r['label']+base_s:<28} {r['min_consensus_signals']:>3} "
  320|                   f"{r['min_consensus_agreement']:>5.2f} "
  321|                   f"{r['approved_trades']:>7} {pf_s:>7} "
  322|                   f"{r['avg_rr_net']:>+7.3f} {r['max_drawdown_pct']*100:>7.2f} "
  323|                   f"{str(r['score']):>6} {pass_s:<5}")
  324|         print(f"{'─'*90}")
  325|         print("* = baseline\n")
  326| 
  327|     # ── Write JSON output ─────────────────────────────────────────────────────
  328|     ts  = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  329|     out = Path(args.results_json) if args.results_json else (
  330|         _ROOT / "results" / "consensus_sweep" / f"{instrument.lower()}_{ts}.json")
  331|     out.parent.mkdir(parents=True, exist_ok=True)
  332|     out.write_text(json.dumps({
  333|         "schema":          "consensus_sweep_v1",
  334|         "status":          "MEASURE-ONLY (no config change / no promotion)",
  335|         "generated_at":    datetime.now(timezone.utc).isoformat(),
  336|         "instrument":      instrument,
  337|         "prod_version":    PROD_VERSION,
  338|         "baseline":        BASELINE,
  339|         "guardrails": {
  340|             "trade_retention": _TRADE_RETENTION,
  341|             "pf_retention":    _PF_RETENTION,
  342|             "exp_retention":   _EXP_RETENTION,
  343|             "maxdd_ceil":      _MAXDD_CEIL,
  344|         },
  345|         "rows": rows,
  346|     }, indent=2), encoding="utf-8")
  347|     print(f"OUTPUT:consensus_sweep:{out.resolve()}")
  348|     return 0

### scripts.analysis.consensus_sweep:_run_one  (scripts/analysis/consensus_sweep.py:105-151)
  105| def _run_one(instrument: str, csv_path: str, output_dir: str,
  106|              label: str, signals: int, agreement: float) -> dict:
  107|     global _sweep_overrides
  108|     _sweep_overrides = {"min_consensus_signals": signals,
  109|                         "min_consensus_agreement": agreement}
  110|     try:
  111|         cfg = BacktestConfig.from_prod_config(instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  112|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
  113|         loader = CandleLoader(csv_path, instrument)
  114|         runner = BacktestRunner(cfg, csv_path=csv_path,
  115|                                 overrides={"diagnostic": label, "instrument": instrument})
  116| 
  117|         # Fail-fast assertion: verify override propagated into FusionConfig before run.
  118|         er = getattr(runner, "_engine_runner", None)
  119|         if er is not None:
  120|             fe = getattr(er, "fusion", None)
  121|             fc = getattr(fe, "cfg", None)
  122|             if fc is not None:
  123|                 if fc.min_consensus_signals != signals:
  124|                     raise RuntimeError(
  125|                         f"[consensus_sweep] monkeypatch did not propagate: "
  126|                         f"expected signals={signals}, got {fc.min_consensus_signals}"
  127|                     )
  128|                 if abs(fc.min_consensus_agreement - agreement) > 1e-9:
  129|                     raise RuntimeError(
  130|                         f"[consensus_sweep] monkeypatch did not propagate: "
  131|                         f"expected agreement={agreement}, got {fc.min_consensus_agreement}"
  132|                     )
  133| 
  134|         t0 = time.time()
  135|         m = runner.run(loader.stream(), loader.count(), output_dir)
  136|     finally:
  137|         _sweep_overrides = {}
  138| 
  139|     return {
  140|         "label":                    label,
  141|         "min_consensus_signals":    signals,
  142|         "min_consensus_agreement":  agreement,
  143|         "approved_trades":          int(m.approved_trades),
  144|         "profit_factor":            _profit_factor(m),
  145|         "win_rate":                 round(float(m.win_rate), 4),
  146|         "avg_rr_net":               round(float(m.avg_rr_net), 4),
  147|         "total_pnl_rr_net":         round(float(m.total_pnl_rr_net), 4),
  148|         "max_drawdown_pct":         round(float(m.max_drawdown_pct), 6),
  149|         "is_baseline":              (signals, agreement) == BASELINE,
  150|         "elapsed_s":                round(time.time() - t0, 1),
  151|     }

### scripts.analysis.consensus_sweep:_profit_factor  (scripts/analysis/consensus_sweep.py:89-102)
   89| def _profit_factor(m) -> float:
   90|     """
   91|     Approximate PF from BacktestMetrics using total_pnl_rr_raw + losses count.
   92|     Uses pre-cost raw PnL so spread/slippage don't distort the ratio.
   93|     Assumes fixed 1R loss per losing trade (valid for fixed-SL system; bias is
   94|     consistent across all 15 runs so relative ranking is stable).
   95|     """
   96|     if m.losses == 0:
   97|         return float("inf")
   98|     gross_losses = float(m.losses)                     # 1R per loss
   99|     gross_wins   = float(m.total_pnl_rr_raw) + gross_losses
  100|     if gross_wins <= 0:
  101|         return 0.0
  102|     return round(gross_wins / gross_losses, 4)

### scripts.analysis.consensus_sweep:_score  (scripts/analysis/consensus_sweep.py:154-173)
  154| def _score(row: dict, v0: dict) -> float:
  155|     pf_cap   = 5.0
  156|     pf       = min(row["profit_factor"], pf_cap)
  157|     v0_pf    = min(v0["profit_factor"], pf_cap)
  158|     trades   = row["approved_trades"]
  159|     avg_rr   = row["avg_rr_net"]
  160|     dd       = row["max_drawdown_pct"]
  161| 
  162|     v0_trades = max(v0["approved_trades"], 1)
  163|     v0_avg_rr = v0["avg_rr_net"]
  164|     v0_dd     = max(v0["max_drawdown_pct"], 1e-9)
  165|     v0_pf_s   = max(v0_pf, 1e-9)
  166| 
  167|     s = (
  168|         0.35 * (pf / v0_pf_s)
  169|         + 0.25 * (trades / v0_trades)
  170|         + 0.20 * (avg_rr / v0_avg_rr if v0_avg_rr > 0 else (1.0 if avg_rr >= v0_avg_rr else 0.0))
  171|         + 0.20 * (v0_dd / max(dd, 1e-9))
  172|     )
  173|     return round(min(max(s, 0.0), 2.0), 3)

### scripts.analysis.consensus_sweep:_verdict  (scripts/analysis/consensus_sweep.py:176-203)
  176| def _verdict(row: dict, v0: dict) -> dict:
  177|     v0_trades = max(v0["approved_trades"], 1)
  178|     v0_pf     = v0["profit_factor"]
  179|     v0_avg_rr = v0["avg_rr_net"]
  180|     v0_dd     = max(v0["max_drawdown_pct"], 1e-9)
  181| 
  182|     tr_ret  = row["approved_trades"] / v0_trades
  183|     pf_ret  = row["profit_factor"] / v0_pf if v0_pf > 0 else (1.0 if row["profit_factor"] >= 0 else 0.0)
  184|     exp_ret = (row["avg_rr_net"] / v0_avg_rr
  185|                if v0_avg_rr > 0 else (1.0 if row["avg_rr_net"] >= v0_avg_rr else 0.0))
  186|     dd_ratio = row["max_drawdown_pct"] / v0_dd
  187| 
  188|     checks = {
  189|         "trades_ge_90pct":     tr_ret  >= _TRADE_RETENTION,
  190|         "pf_ge_90pct":         pf_ret  >= _PF_RETENTION,
  191|         "avg_rr_ge_90pct":     exp_ret >= _EXP_RETENTION,
  192|         "maxdd_le_125pct":     dd_ratio <= _MAXDD_CEIL,
  193|         "pf_abs_ge_1":         row["profit_factor"] >= 1.0,
  194|         "avg_rr_positive":     row["avg_rr_net"] > 0.0,
  195|     }
  196|     return {
  197|         "trade_retention": round(tr_ret, 3),
  198|         "pf_retention":    round(pf_ret, 3),
  199|         "exp_retention":   round(exp_ret, 3),
  200|         "maxdd_ratio":     round(dd_ratio, 3),
  201|         "checks":          checks,
  202|         "PASS":            all(checks.values()),
  203|     }

### scripts.analysis.consensus_sweep:_deltas  (scripts/analysis/consensus_sweep.py:206-214)
  206| def _deltas(row: dict, v0: dict) -> dict:
  207|     def _pct(a, b):
  208|         return round((a - b) / abs(b) * 100, 1) if b else 0.0
  209|     return {
  210|         "delta_pf_pct":     _pct(row["profit_factor"], v0["profit_factor"]),
  211|         "delta_trades_pct": _pct(row["approved_trades"], v0["approved_trades"]),
  212|         "delta_avg_rr_pct": _pct(row["avg_rr_net"], v0["avg_rr_net"]),
  213|         "delta_dd_pct":     _pct(row["max_drawdown_pct"], v0["max_drawdown_pct"]),
  214|     }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): _build_grid

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2], _pct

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


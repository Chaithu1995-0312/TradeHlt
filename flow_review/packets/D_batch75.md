EPIC-86 TIER D batch 75 (wave D2): 12 flows, ~1415 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0397 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0397 (tier D) - root scripts.research.build_rare_zone_detection_eval:main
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
### scripts.research.build_rare_zone_detection_eval:main  (scripts/research/build_rare_zone_detection_eval.py:14-70)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser()
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--K", default="1,2,3,5,10", help="Comma-separated horizons")
   19|     ap.add_argument("--random-trials", type=int, default=50)
   20|     ap.add_argument("--out-dir", default="results/zone_maps")
   21|     ap.add_argument("--stem", default="xauusd_phase1_rare_zone_detection_eval")
   22|     ap.add_argument("--no-guard-xauusd", action="store_true")
   23|     args = ap.parse_args()
   24| 
   25|     csv_path = args.csv
   26|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   27|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   28| 
   29|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   30| 
   31|     K_values = [int(x.strip()) for x in args.K.split(",") if x.strip()]
   32| 
   33|     from research.zone_mapping.rare_zone_detection_eval import (
   34|         detection_eval_to_markdown,
   35|         run_eval_from_csv,
   36|     )
   37| 
   38|     print(f"Evaluating rare-zone detection on {csv_path} K={K_values} …", flush=True)
   39|     ev = run_eval_from_csv(
   40|         csv_path,
   41|         instrument=args.instrument,
   42|         K_values=K_values,
   43|         n_random_trials=args.random_trials,
   44|     )
   45|     out = Path(args.out_dir)
   46|     out.mkdir(parents=True, exist_ok=True)
   47|     jp = out / f"{args.stem}.json"
   48|     mp = out / f"{args.stem}.md"
   49|     jp.write_text(json.dumps(ev, indent=2), encoding="utf-8")
   50|     mp.write_text(
   51|         detection_eval_to_markdown(
   52|             ev,
   53|             title=f"Rare-zone → DISPLACEMENT detection — {args.instrument}",
   54|         ),
   55|         encoding="utf-8",
   56|     )
   57|     print(f"wrote {jp}")
   58|     print(f"wrote {mp}")
   59|     for K in K_values:
   60|         pack = ev["by_K"][str(K)]
   61|         r = pack["rare_zone_entry"]
   62|         rnd = pack["random_timing"]
   63|         p = pack["persistent_zone_entry"]
   64|         print(
   65|             f"K={K}: rare P={r['precision']:.3f} R={r['recall']:.3f} "
   66|             f"| random P={rnd['precision_mean']:.3f} "
   67|             f"| persistent P={p['precision']:.3f} "
   68|             f"| ΔP_rand={pack['precision_delta_vs_random']:+.3f}"
   69|         )
   70|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.rare_zone_detection_eval:run_eval_from_csv  src/research/zone_mapping/rare_zone_detection_eval.py:493  `def run_eval_from_csv(`
- research.zone_mapping.rare_zone_detection_eval:detection_eval_to_markdown  src/research/zone_mapping/rare_zone_detection_eval.py:366  `def detection_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:`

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


============================== PACKET D-0398 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0398 (tier D) - root scripts.research.build_rare_zone_fa_characterization:main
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
### scripts.research.build_rare_zone_fa_characterization:main  (scripts/research/build_rare_zone_fa_characterization.py:14-61)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser()
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--K", type=int, default=5)
   19|     ap.add_argument("--follow", type=int, default=20)
   20|     ap.add_argument("--out-dir", default="results/zone_maps")
   21|     ap.add_argument("--stem", default="xauusd_phase1_rare_zone_fa_char")
   22|     ap.add_argument("--no-guard-xauusd", action="store_true")
   23|     args = ap.parse_args()
   24| 
   25|     csv_path = args.csv
   26|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   27|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   28| 
   29|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   30| 
   31|     from research.zone_mapping.rare_zone_fa_characterization import (
   32|         fa_char_to_markdown,
   33|         run_from_csv,
   34|     )
   35| 
   36|     print(
   37|         f"FA characterization on {csv_path} K={args.K} follow={args.follow} …",
   38|         flush=True,
   39|     )
   40|     rep = run_from_csv(
   41|         csv_path, instrument=args.instrument, K=args.K, follow=args.follow
   42|     )
   43|     out = Path(args.out_dir)
   44|     out.mkdir(parents=True, exist_ok=True)
   45|     # Drop ultra-verbose path lists from JSON if any — keep samples only
   46|     jp = out / f"{args.stem}.json"
   47|     mp = out / f"{args.stem}.md"
   48|     jp.write_text(json.dumps(rep, indent=2), encoding="utf-8")
   49|     mp.write_text(
   50|         fa_char_to_markdown(
   51|             rep,
   52|             title=f"Rare-zone FA characterization — {args.instrument} (K={args.K})",
   53|         ),
   54|         encoding="utf-8",
   55|     )
   56|     print(f"n_sig={rep['n_signals']} TP={rep['n_tp']} FA={rep['n_fa']}")
   57|     print("FA top evolutions:", list((rep['overall']['FA']['by_primary'] or {}).items())[:6])
   58|     print("TP top evolutions:", list((rep['overall']['TP']['by_primary'] or {}).items())[:6])
   59|     print(f"wrote {jp}")
   60|     print(f"wrote {mp}")
   61|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.rare_zone_fa_characterization:run_from_csv  src/research/zone_mapping/rare_zone_fa_characterization.py:491  `def run_from_csv(`
- research.zone_mapping.rare_zone_fa_characterization:fa_char_to_markdown  src/research/zone_mapping/rare_zone_fa_characterization.py:377  `def fa_char_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:`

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


============================== PACKET D-0399 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0399 (tier D) - root scripts.research.build_resampled_data:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_m15
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_resampled_data:main  (scripts/research/build_resampled_data.py:41-67)
   41| def main(argv: list[str] | None = None) -> int:
   42|     p = argparse.ArgumentParser(
   43|         prog="build_resampled_data",
   44|         description="Resample crypto-major M15 CSVs to higher timeframes (Program 3 prep)")
   45|     p.add_argument("--data-dir", default="data", help="source dir holding {INST}_M15.csv")
   46|     p.add_argument("--out", default="data/resampled", help="destination dir for {INST}_{TF}.csv")
   47|     p.add_argument("--tf", nargs="+", default=["H1", "H4"], choices=["H1", "H4"],
   48|                    help="target timeframes")
   49|     p.add_argument("--instruments", nargs="+", default=MAJORS)
   50|     args = p.parse_args(argv)
   51| 
   52|     data_dir = Path(args.data_dir)
   53|     out_dir = Path(args.out)
   54|     safe_print(f"build_resampled_data: {sorted(args.instruments)} -> {args.tf}  ({data_dir} -> {out_dir})\n")
   55| 
   56|     for inst in sorted(args.instruments):
   57|         src = data_dir / f"{inst}_M15.csv"
   58|         if not src.exists():
   59|             raise SystemExit(f"missing source CSV: {src}")
   60|         m15 = _load_m15(src, inst)
   61|         for tf in args.tf:
   62|             htf = resample(m15, tf)
   63|             dst = out_dir / f"{inst}_{tf}.csv"
   64|             write_csv(htf, dst)
   65|             safe_print(f"  {inst:8s} M15 {len(m15):>7d} -> {tf} {len(htf):>6d}  {dst}")
   66|     safe_print(f"\n-> {out_dir}")
   67|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- research.resample:write_csv  src/research/resample.py:178  `def write_csv(candles: list[Candle], path: str | Path) -> None:`  - Write resampled candles to `path` in the canonical OHLCV schema (no wall-clock).
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
TRIVIAL (omitted, <= 4 lines): _load_m15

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


============================== PACKET D-0405 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0405 (tier D) - root scripts.research.certify_xauusd_corpus:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> certify
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.certify_xauusd_corpus:main  (scripts/research/certify_xauusd_corpus.py:79-110)
   79| def main() -> int:
   80|     try:
   81|         assertions = certify()
   82|     except Phase1CandidateError as exc:
   83|         print(f"CERTIFY_FAIL (frozen-candidate drift): {exc}")
   84|         return 1
   85| 
   86|     manifest = build_manifest(
   87|         command="python scripts/research/certify_xauusd_corpus.py",
   88|         argv=sys.argv,
   89|         validation_lens="dataset_certification",
   90|         exit_model="none",
   91|         cost_model_bps=0,
   92|         label_source="frozen_corpus",
   93|         instruments=["XAUUSD"],
   94|         timeframe="M15",
   95|         data_source="local_csv_mt5",
   96|         network="none",
   97|         dry_run=True,
   98|         intended_work_item_id="WI-004",
   99|     )
  100|     run_dir = RUNS_DIR / manifest["run_id"]
  101|     written = write_run(run_dir, manifest, assertions)
  102| 
  103|     print(f"XAUUSD corpus certified: {assertions['corpus_path']}")
  104|     print(f"  sha256={assertions['corpus_sha256'][:16]}… rows={assertions['rows']} "
  105|           f"range={assertions['range'][0]}..{assertions['range'][1]}")
  106|     print(f"  integrity_decision={assertions['integrity_decision']} "
  107|           f"monotonic={assertions['timestamps_monotonic_unique']} status={assertions['phase1_status']}")
  108|     print(f"  manifest={written['sha256'][:16]}… -> {run_dir}")
  109|     print("  NOT AUTHORITATIVE / VALIDATED / APPROVED / ECONOMICALLY_ADMISSIBLE (frozen candidate)")
  110|     return 0

### scripts.research.certify_xauusd_corpus:certify  (scripts/research/certify_xauusd_corpus.py:47-76)
   47| def certify() -> dict:
   48|     """Run the full certification and return the assertions dict (raises only on drift/corruption)."""
   49|     # 1. Single load authority — rewrites any XAUUSD M15 request to the frozen candidate + verifies.
   50|     guarded = guard_xauusd_csv_path("data/XAUUSD_M15.csv", "XAUUSD")
   51|     verify = verify_phase1_frozen_candidate()  # fail-closed sha256/rows/range/status; raises on drift
   52| 
   53|     # 2. L2 dataset-integrity gate (record decision; do NOT hard-fail on WARN/REJECT).
   54|     integrity = validate_dataset(guarded, instrument="XAUUSD", raise_on_fail=False)
   55| 
   56|     # 3. Schema contract + strict monotonic UTC timestamps.
   57|     df = pd.read_csv(guarded)
   58|     require_ohlcv_columns(df.columns)
   59|     validate_ohlcv_frame(df)
   60|     ts = pd.to_datetime(df["timestamp"], utc=False)
   61|     monotonic = bool(ts.is_monotonic_increasing and ts.is_unique)
   62| 
   63|     return {
   64|         "corpus_path": verify["physical_path"],
   65|         "corpus_sha256": verify["content_hash_sha256"],
   66|         "rows": verify["rows"],
   67|         "range": [verify["first_timestamp"], verify["last_timestamp"]],
   68|         "phase1_status": PHASE1_STATUS,
   69|         "authority_labels_forbidden": verify["authority_labels_forbidden"],
   70|         "integrity_decision": integrity.get("decision"),
   71|         "integrity_hard_failures": integrity.get("hard_failures", []),
   72|         "schema_ok": True,
   73|         "timestamps_monotonic_unique": monotonic,
   74|         "authority_note": authority_status_note(),
   75|         "non_promotable": True,
   76|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.xauusd_phase1_candidate:verify_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:86  `def verify_phase1_frozen_candidate(`  - Verify on-disk bytes match the frozen candidate binding.
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:validate_ohlcv_frame  src/data_ingestion/ohlcv_schema.py:255  `def validate_ohlcv_frame(df, *, source: str = "Historical dataset") -> None:`  - Full value-integrity gate for a DataFrame. Assumes the six columns have
- data_ingestion.xauusd_phase1_candidate:authority_status_note  src/data_ingestion/xauusd_phase1_candidate.py:265  `def authority_status_note() -> str:`  - Machine/human note: frozen candidate is not production-authoritative.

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


============================== PACKET D-0409 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0409 (tier D) - root scripts.research.crt_parity_classifier:classify_mismatch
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_mismatch -> aggregate_categories [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_parity_classifier:classify_mismatch  (scripts/research/crt_parity_classifier.py:176-313)
  176| def classify_mismatch(
  177|     engine_state: str,
  178|     resolver_state: str,
  179|     episode: Mapping[str, object],
  180|     ctx: MismatchContext,
  181| ) -> Classification:
  182|     """Classify one engine/resolver mismatch cell. Pure — no I/O, no mutation.
  183| 
  184|     `episode` is expected to optionally carry `engine_transition_reason`
  185|     (str | None) — the engine STATE_TRANSITION `reason` text associated with
  186|     entries into `engine_state`, used only for the B-NO-COUNTERPART check.
  187|     Absent/empty is handled gracefully (that check is simply skipped).
  188|     """
  189|     # 1. Structural unreachability — deductive fact from source, Certain even
  190|     #    at low n (this is why it precedes the power gate).
  191|     if engine_state in STRUCTURALLY_UNREACHABLE_STATES:
  192|         return Classification(
  193|             category="B",
  194|             code="B-UNREACHABLE-STATE",
  195|             summary=f"{engine_state} cannot be reproduced by any resolver configuration.",
  196|             rationale=STRUCTURALLY_UNREACHABLE_STATES[engine_state],
  197|             evidence_ref=STRUCTURAL_EVIDENCE[engine_state],
  198|             payload={"engine_state": engine_state, "resolver_state": resolver_state},
  199|         )
  200| 
  201|     eng_n, res_n, tp = ctx.state_marginals.get(engine_state, (0, 0, 0))
  202| 
  203|     # 2. Power gate — statistical (not deductive) claims require MIN_CELL_N.
  204|     if eng_n < MIN_CELL_N:
  205|         return Classification(
  206|             category="INSUFFICIENT",
  207|             code="INSUFFICIENT",
  208|             summary=f"{engine_state}: engine_n={eng_n} below the power floor.",
  209|             rationale=(
  210|                 f"engine_n={eng_n} < MIN_CELL_N={MIN_CELL_N}; a causal "
  211|                 "classification would overclaim precision the sample can't support."
  212|             ),
  213|             evidence_ref="scripts/analysis/blind_label_score.py (MIN_CELL_N precedent)",
  214|             payload={"engine_n": eng_n, "resolver_n": res_n, "tp": tp},
  215|         )
  216| 
  217|     # 3. No-counterpart — the engine transition reason names a gate with no
  218|     #    resolver-side counterpart.
  219|     reason = str(episode.get("engine_transition_reason") or "").lower()
  220|     no_counterpart_hit = next(
  221|         (name for name in sorted(ctx.engine_only_threshold_names) if name.lower() in reason),
  222|         None,
  223|     )
  224|     if no_counterpart_hit:
  225|         return Classification(
  226|             category="B",
  227|             code="B-NO-COUNTERPART",
  228|             summary=f"{engine_state}->{resolver_state}: engine gate has no resolver counterpart.",
  229|             rationale=(
  230|                 f"Engine transition reason references '{no_counterpart_hit}', which has no "
  231|                 "key in the resolver's threshold config — not tunable from the resolver side."
  232|             ),
  233|             evidence_ref="configs/formulas/market_crt_states.yaml (thresholds:)",
  234|             payload={"engine_state": engine_state, "resolver_state": resolver_state,
  235|                       "matched_threshold": no_counterpart_hit},
  236|         )
  237| 
  238|     # 4. Threshold-delta — a shared-name threshold differs between the two configs.
  239|     delta_names = sorted(
  240|         name for name in SHARED_THRESHOLD_NAMES
  241|         if name in ctx.resolver_thresholds and name in ctx.engine_thresholds
  242|         and ctx.resolver_thresholds[name] != ctx.engine_thresholds[name]
  243|     )
  244|     if delta_names:
  245|         return Classification(
  246|             category="A",
  247|             code="A-THRESHOLD-DELTA",
  248|             summary=f"{engine_state}->{resolver_state}: shared threshold(s) diverge.",
  249|             rationale=(
  250|                 f"Threshold(s) {delta_names} exist by the same name on both sides with "
  251|                 "different values — a direct, tunable configuration lever."
  252|             ),
  253|             evidence_ref="configs/formulas/market_crt_states.yaml vs "
  254|                          "src/config_layer/state_identity.py (CRTConfig)",
  255|             payload={"engine_state": engine_state, "resolver_state": resolver_state,
  256|                       "delta_names": delta_names},
  257|         )
  258| 
  259|     # 5. Sweep-reachable — a candidate demonstrably shrank this exact cell.
  260|     if (engine_state, resolver_state) in ctx.cells_improved_by_sweep:
  261|         return Classification(
  262|             category="A",
  263|             code="A-SWEEP-REACHABLE",
  264|             summary=f"{engine_state}->{resolver_state}: shrunk by a swept candidate.",
  265|             rationale="A candidate in the swept parameter range demonstrably reduced this cell.",
  266|             evidence_ref="results/analysis/crt_parity_sweep/ledger.jsonl",
  267|             payload={"engine_state": engine_state, "resolver_state": resolver_state},
  268|         )
  269| 
  270|     # 6. Phase error — marginals agree but positions don't.
  271|     recall = tp / eng_n if eng_n else 0.0
  272|     marginal_delta = abs(res_n - eng_n) / eng_n if eng_n else 1.0
  273|     if marginal_delta <= TAU_MARGINAL and recall <= TAU_RECALL:
  274|         return Classification(
  275|             category="C",
  276|             code="C-PHASE-ERROR",
  277|             summary=f"{engine_state}: right count, wrong bars (recall={recall:.2f}).",
  278|             rationale=(
  279|                 f"Resolver emits a similar TOTAL count of {engine_state} "
  280|                 f"(res_n={res_n} vs eng_n={eng_n}, delta={marginal_delta:.2%}) but recall is "
  281|                 f"only {recall:.2%} — the state fires on the wrong bars, not the wrong count. "
  282|                 "Timing/lifecycle defect, not a volume defect."
  283|             ),
  284|             evidence_ref="results/analysis/crt_parity_sweep/ (per-state marginals)",
  285|             payload={"engine_state": engine_state, "eng_n": eng_n, "res_n": res_n,
  286|                       "recall": recall, "marginal_delta": marginal_delta},
  287|         )
  288| 
  289|     # 7. Geometry — same-named quantity, structurally different derivation.
  290|     if (engine_state, resolver_state) in ctx.known_geometry_divergent_pairs:
  291|         return Classification(
  292|             category="C",
  293|             code="C-GEOMETRY",
  294|             summary=f"{engine_state}->{resolver_state}: divergent detector geometry.",
  295|             rationale=(
  296|                 "The two sides compute a same-named quantity from structurally different "
  297|                 "inputs (e.g. pipeline last-swing detection vs engine frozen-HTF-range "
  298|                 "detection) — not a threshold value, a different construction."
  299|             ),
  300|             evidence_ref="src/features/crt_state_resolver.py vs "
  301|                          "src/config_layer/crt_engine_v2.py (RangeDetector)",
  302|             payload={"engine_state": engine_state, "resolver_state": resolver_state},
  303|         )
  304| 
  305|     # 8. Fallthrough — investigated, never left silently unlabeled.
  306|     return Classification(
  307|         category="D",
  308|         code="D-UNKNOWN",
  309|         summary=f"{engine_state}->{resolver_state}: no rule matched.",
  310|         rationale="None of the B/A/C rules applied; requires manual investigation.",
  311|         evidence_ref="",
  312|         payload={"engine_state": engine_state, "resolver_state": resolver_state},
  313|     )

### scripts.research.crt_parity_classifier:aggregate_categories  (scripts/research/crt_parity_classifier.py:316-349)
  316| def aggregate_categories(classifications: Sequence[Classification]) -> dict:
  317|     """Pure rollup. Never returns a determination stronger than the weakest
  318|     evidence present (E-001E: parent verdict <= children).
  319|     """
  320|     total = len(classifications)
  321|     by_category = Counter(c.category for c in classifications)
  322|     by_code = Counter(c.code for c in classifications)
  323| 
  324|     if total == 0:
  325|         determination = "Inconclusive"
  326|     elif by_category.get("D", 0) > 0:
  327|         determination = "Inconclusive"
  328|     else:
  329|         has_a = by_category.get("A", 0) > 0
  330|         has_b = by_category.get("B", 0) > 0
  331|         has_c = by_category.get("C", 0) > 0
  332|         n_causal_kinds = sum([has_a, has_b, has_c])
  333|         if n_causal_kinds == 0:
  334|             # Only INSUFFICIENT (and/or nothing) present — no causal claim earned.
  335|             determination = "Inconclusive"
  336|         elif n_causal_kinds == 1:
  337|             determination = "Configuration" if has_a else (
  338|                 "Implementation" if has_b else "Implementation"
  339|             )
  340|         else:
  341|             determination = "Mixed"
  342| 
  343|     return {
  344|         "cert_version": CERT_VERSION,
  345|         "total": total,
  346|         "by_category": dict(by_category),
  347|         "by_code": dict(by_code),
  348|         "determination": determination,
  349|     }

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


============================== PACKET D-0416 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0416 (tier D) - root scripts.research.crt_resolver_economic_comparison:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_report -> _edge_report_row
- Called from: scripts.research.crt_resolver_economic_comparison:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_resolver_economic_comparison:write_report  (scripts/research/crt_resolver_economic_comparison.py:561-717)
  561| def write_report(out_path: Path, *, comparison: dict, engine_provenance: dict,
  562|                   resolver_counters: dict, forward_walk_counters: dict,
  563|                   engine_trades: list, corpus_path: Path) -> None:
  564|     lines: list[str] = []
  565|     a = lines.append
  566| 
  567|     a("# CRT Resolver vs Engine — Economic Comparison (XAUUSD M15)")
  568|     a("")
  569|     a("> Research only (§6.5 Authority Ladder). Grants no authority to modify "
  570|       "CRTStateResolver, the CRT engine, or any production config regardless of "
  571|       "the numbers below.")
  572|     a(f"> cert_version={CERT_VERSION}")
  573|     a("")
  574|     a("## Methodology (read this before the numbers)")
  575|     a("")
  576|     a("**Trigger rule — the two arms use DIFFERENT rules, not the same strategy:**")
  577|     a("")
  578|     a("- **Engine arm**: the real production trigger — RETEST -> EXECUTION via "
  579|       "`CRTEngine.try_retest_to_execution` (`src/config_layer/crt_engine_v2.py`).")
  580|     a("- **Resolver arm**: EXPANSION-entry transition — a relaxed proxy. "
  581|       "`CRTStateResolver`'s own EXECUTION branch is structurally unreachable "
  582|       "(F-069): `_continuous_gates_pass` requires a `score`/`risk_score`/"
  583|       "`crt_structure_rule_score` feature absent from `CANONICAL_FEATURES` "
  584|       "(`src/features/feature_schema.py`) — confirmed 0 in every measurement "
  585|       "this program has taken. A strict same-trigger comparison is therefore a "
  586|       "foregone conclusion (0 trades) before any numbers are computed.")
  587|     a("")
  588|     a("**SL/TP construction:** engine = `ExecutionEngine.build_trade()` "
  589|       "(displacement-candle-anchored SL, per-intent TP1/TP2). Resolver arm "
  590|       "mirrors the SL anchor formula (`sl_atr_buffer` read from the active "
  591|       "config, not hardcoded) but uses a **single flat TP1 multiplier only** — "
  592|       "no per-intent classification, no TP1-partial/breakeven-trail/TP2 "
  593|       "two-leg structure. This is an illustrative single-leg proxy.")
  594|     a("")
  595|     a("**Direction:** tried in order — resolver's own "
  596|       "`CRTStateMemory.displacement_direction` (tracked at DISPLACEMENT/SWEEP "
  597|       "entry), then its shadow-preserved fallback `pending_displacement_dir`, "
  598|       "then `trend_bias` from the feature vector. **Empirical finding on this "
  599|       "corpus:** every real EXPANSION-entry bar has BOTH memory fields empty — "
  600|       "these entries fire via the declarative `displacement_flag` predicate "
  601|       "match, a path that never touches direction-tracking memory — so "
  602|       "`trend_bias` is the source actually used throughout, not memory. "
  603|       "Bars where all three are empty are skipped and counted, never guessed. "
  604|       "**SL anchor** similarly falls back from the displacement candle (never "
  605|       "available here, same root cause) to the entry bar's own low/high — "
  606|       "counted per-signal via `sl_anchor_source`.")
  607|     a("")
  608|     a("**Cost model:** two columns, never blended — the engine's own native "
  609|       "cost (`pnl_rr_net`, its stochastic ATR-slippage+spread simulation) and "
  610|       "a flat 12bps `DEFAULT_COST_MODEL` applied identically to both arms.")
  611|     a("")
  612|     a(f"**Provenance:** engine ledger = `{engine_provenance.get('trades_csv')}` "
  613|       f"(mode: {engine_provenance.get('mode')}). Corpus: `{corpus_path}`. "
  614|       "Resolver config: the current committed `market_crt_states.yaml`, "
  615|       "untouched for this comparison.")
  616|     a("")
  617| 
  618|     a("## A finding about the cost model, before the table")
  619|     a("")
  620|     eng_cost = comparison["engine"]["cost_r_flat"]
  621|     res_cost = comparison["resolver"]["cost_r_flat"]
  622|     avg_res_cost = sum(res_cost) / len(res_cost) if res_cost else 0.0
  623|     eng_risk_distance = (abs(engine_trades[0].entry_raw - engine_trades[0].sl)
  624|                           if engine_trades else 0.0)
  625|     a("This strategy's stops are ATR-buffer-anchored and genuinely tight relative to "
  626|       "price (a property of the construction, not a measurement artifact). The flat "
  627|       "12bps-of-**price** research cost model (`src/research/costs.py`, designed for "
  628|       "the Edge Discovery program's typically wider stops) converts to an enormous "
  629|       "cost in **R** terms when the risk distance is this small: "
  630|       "`cost_r(entry, risk_distance) = (12bps * entry) / risk_distance`. On the "
  631|       f"engine's real trade, `risk_distance` = {eng_risk_distance:.4f} price units "
  632|       f"(entry ~{engine_trades[0].entry_raw if engine_trades else 0:.2f}) — the flat-"
  633|       f"cost model alone contributes **{eng_cost[0]:+.2f}R** of cost on a trade whose "
  634|       "entire realized result was "
  635|       f"{comparison['engine']['native_pnl_rr_net'][0] if comparison['engine']['native_pnl_rr_net'] else 'n/a'}R "
  636|       "under the engine's OWN (correct) cost model. On the resolver arm, the same "
  637|       f"effect contributes an average of **{avg_res_cost:+.2f}R** per signal. "
  638|       "**This is the 12bps model being the wrong tool for this geometry, not evidence "
  639|       "either arm performed catastrophically** — the GROSS (pre-cost) row below is the "
  640|       "more honest number to read for this strategy, with the flat-cost row kept only "
  641|       "for the apples-to-apples formula comparison the methodology promised, not as "
  642|       "the headline economic verdict.")
  643|     a("")
  644| 
  645|     a("## Comparison table")
  646|     a("")
  647|     a("**GROSS (pre-cost) — the more honest number given the cost-model mismatch above:**")
  648|     a("")
  649|     a("| Arm | n | mean gross R | 95% CI (gross) |")
  650|     a("|---|---:|---:|---|")
  651|     for label, key in (("Engine (native EXECUTION trigger)", "engine"),
  652|                         ("Resolver (EXPANSION-entry, relaxed)", "resolver")):
  653|         d = comparison[key]
  654|         gross = d["gross_rrs"]
  655|         mean_gross = sum(gross) / len(gross) if gross else 0.0
  656|         ci = d["ci_95_gross"]
  657|         ci_str = f"[{ci[0]:+.4f}, {ci[1]:+.4f}]" if ci else "n/a"
  658|         a(f"| {label} | {len(gross)} | {mean_gross:+.4f} | {ci_str} |")
  659|     a("")
  660|     native = comparison["engine"]["native_pnl_rr_net"]
  661|     if native:
  662|         a(f"Engine's own NATIVE cost model (real stochastic slippage+spread): "
  663|           f"`pnl_rr_net` = {native} — this, not either column below, is the engine "
  664|           "arm's real, governing result.")
  665|         a("")
  666| 
  667|     a("**Flat-12bps-cost (apples-to-apples formula, degenerate here — see finding above):**")
  668|     a("")
  669|     a("| Arm | n | wins | losses | win rate | PF | expectancy (flat-cost R) | "
  670|       "max DD (R) | 95% CI (flat-cost) | CI degenerate | power |")
  671|     a("|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|")
  672|     a(_edge_report_row("Engine (native EXECUTION trigger)", comparison["engine"]))
  673|     a(_edge_report_row("Resolver (EXPANSION-entry, relaxed)", comparison["resolver"]))
  674|     a("")
  675| 
  676|     a("### Resolver-arm counters (transparency on what got filtered out)")
  677|     a("")
  678|     a("| Counter | Value |")
  679|     a("|---|---:|")
  680|     for k, v in {**resolver_counters, **forward_walk_counters}.items():
  681|         a(f"| {k} | {v} |")
  682|     a("")
  683| 
  684|     a("## Epistemic Integrity caveat (Program E-001)")
  685|     a("")
  686|     n_eng = comparison["engine"]["report"].n
  687|     n_res = comparison["resolver"]["report"].n
  688|     a(f"Both arms are reported **INSUFFICIENT** for an economic conclusion "
  689|       f"(n={n_eng} engine, n={n_res} resolver, both below `MIN_CELL_N={MIN_CELL_N}` "
  690|       "— precedent: `scripts/analysis/blind_label_score.py`). Neither win rate, "
  691|       "profit factor, nor expectancy above should be read as evidence that "
  692|       "either arm is economically 'better' — at these sample sizes a single "
  693|       "trade dominates the entire result.")
  694|     a("")
  695|     a("**The only decisive, non-statistical finding is structural**: "
  696|       "`BacktestRunner` can produce a trade under its own native rule; "
  697|       "`CRTStateResolver`'s own native EXECUTION rule structurally cannot "
  698|       "(deductive, F-069, not a sample-size question). The numbers above exist "
  699|       "only under an explicitly different, relaxed resolver-side trigger and "
  700|       "should be read as illustrative, not as a finding in either direction.")
  701|     a("")
  702| 
  703|     a("## Correction to a concurrent document")
  704|     a("")
  705|     a("`reports/crt_state_resolver_vs_backtest_runner_report.md` (a separate, "
  706|       "descriptive doc, correctly cites this program's F-069 finding) contains "
  707|       "a fabricated worked example (entry=2352.10, sl=2350.21) that does **not** "
  708|       "match the real trade row this report reads directly from "
  709|       f"`{engine_provenance.get('trades_csv')}` "
  710|       f"(entry_raw={engine_trades[0].entry_raw if engine_trades else 'n/a'}, "
  711|       f"sl={engine_trades[0].sl if engine_trades else 'n/a'}). Do not cite that "
  712|       "document's worked-example numbers as real.")
  713|     a("")
  714| 
  715|     out_path.parent.mkdir(parents=True, exist_ok=True)
  716|     out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  717|     print(f"Report written to {out_path}")

### scripts.research.crt_resolver_economic_comparison:_edge_report_row  (scripts/research/crt_resolver_economic_comparison.py:550-558)
  550| def _edge_report_row(label: str, d: dict[str, Any]) -> str:
  551|     r = d["report"]
  552|     ci = d["ci_95_flat_cost"]
  553|     ci_str = f"[{ci[0]:+.4f}, {ci[1]:+.4f}]" if ci else "n/a"
  554|     pf = "inf" if r.profit_factor == float("inf") else f"{r.profit_factor:.3f}"
  555|     return (f"| {label} | {r.n} | {r.wins} | {r.losses} | {r.win_rate:.1%} | {pf} | "
  556|             f"{r.expectancy_rr:+.4f} | {r.max_drawdown_rr:.4f} | {ci_str} | "
  557|             f"{'yes' if d['ci_degenerate'] else 'no'} | "
  558|             f"{'INSUFFICIENT' if d['insufficient'] else 'powered'} |")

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


============================== PACKET D-0417 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0417 (tier D) - root scripts.research.crt_resolver_economic_comparison:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_engine_ledger -> load_engine_trades -> drive_resolver_with_memory -> build_expansion_entry_signals -> run_resolver_arm -> run_engine_arm -> compare
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_resolver_economic_comparison:main  (scripts/research/crt_resolver_economic_comparison.py:720-809)
  720| def main() -> int:
  721|     parser = argparse.ArgumentParser(description="CRT resolver vs engine economic comparison")
  722|     parser.add_argument("--ohlcv", default=str(DEFAULT_OHLCV))
  723|     parser.add_argument("--engine-run-dir", default=str(DEFAULT_ENGINE_RUN_DIR))
  724|     parser.add_argument("--force-fresh-run", action="store_true")
  725|     parser.add_argument("--instrument", default="XAUUSD")
  726|     parser.add_argument("--max-forward", type=int, default=DEFAULT_MAX_FORWARD)
  727|     parser.add_argument("--output-json", default=str(
  728|         _ROOT / "results" / "analysis" / "crt_resolver_economic_comparison.LATEST.json"
  729|     ))
  730|     parser.add_argument("--output-md", default=str(
  731|         _ROOT / "reports" / "crt_resolver_economic_comparison.md"
  732|     ))
  733|     args = parser.parse_args()
  734| 
  735|     ohlcv_path = Path(args.ohlcv)
  736|     t0 = time.time()
  737| 
  738|     print("Loading engine-side trade ledger...")
  739|     engine_trades, engine_provenance = resolve_engine_ledger(
  740|         engine_run_dir=Path(args.engine_run_dir), force_fresh=args.force_fresh_run,
  741|         ohlcv_path=ohlcv_path, instrument=args.instrument,
  742|     )
  743|     print(f"  {engine_provenance}")
  744| 
  745|     print("Driving resolver with memory capture (this runs FeaturePipeline once)...")
  746|     states, memories, atr_abs_list, trend_bias_list, source_indices, raw_df = drive_resolver_with_memory(
  747|         ohlcv_path, config_path=None, htf_mode="engine", instrument=args.instrument,
  748|     )
  749|     print(f"  n_bars_resolved={len(states)}")
  750| 
  751|     from config_layer.config_builder import ConfigBuilder
  752|     crt_cfg = ConfigBuilder.from_production(args.instrument)
  753| 
  754|     print("Building EXPANSION-entry signals...")
  755|     signals, resolver_counters = build_expansion_entry_signals(
  756|         states, memories, atr_abs_list, trend_bias_list, source_indices, raw_df,
  757|         sl_atr_buffer=crt_cfg.sl_atr_buffer, tp1_atr_multiplier=crt_cfg.tp1_atr_multiplier,
  758|     )
  759|     print(f"  {resolver_counters} -> {len(signals)} usable signals")
  760| 
  761|     print("Running forward_walk on resolver-side signals...")
  762|     from runtime.backtest_v2 import CandleLoader
  763|     candles = list(CandleLoader(str(ohlcv_path), args.instrument).stream())
  764|     resolver_outcomes, fw_counters = run_resolver_arm(
  765|         signals, candles, args.instrument, max_forward=args.max_forward,
  766|     )
  767|     print(f"  {fw_counters} -> {len(resolver_outcomes)} outcomes")
  768| 
  769|     engine_outcomes = run_engine_arm(engine_trades, args.instrument)
  770| 
  771|     print("Comparing arms...")
  772|     comparison = compare(resolver_outcomes, engine_outcomes)
  773| 
  774|     write_report(
  775|         Path(args.output_md), comparison=comparison, engine_provenance=engine_provenance,
  776|         resolver_counters=resolver_counters, forward_walk_counters=fw_counters,
  777|         engine_trades=engine_trades, corpus_path=ohlcv_path,
  778|     )
  779| 
  780|     def _report_to_dict(r) -> dict:
  781|         return {
  782|             "hypothesis": r.hypothesis, "instruments": r.instruments, "n": r.n,
  783|             "wins": r.wins, "losses": r.losses, "win_rate": r.win_rate,
  784|             "profit_factor": (None if r.profit_factor == float("inf") else r.profit_factor),
  785|             "profit_factor_is_inf": r.profit_factor == float("inf"),
  786|             "expectancy_rr": r.expectancy_rr, "max_drawdown_rr": r.max_drawdown_rr,
  787|         }
  788| 
  789|     json_out = {
  790|         "cert_version": CERT_VERSION, "authority": "research_only",
  791|         "engine_provenance": engine_provenance,
  792|         "resolver_counters": resolver_counters, "forward_walk_counters": fw_counters,
  793|         "resolver": {**{k: v for k, v in comparison["resolver"].items() if k != "report"},
  794|                      "report": _report_to_dict(comparison["resolver"]["report"])},
  795|         "engine": {**{k: v for k, v in comparison["engine"].items() if k != "report"},
  796|                    "report": _report_to_dict(comparison["engine"]["report"])},
  797|         "elapsed_s": round(time.time() - t0, 2),
  798|     }
  799|     out_json_path = Path(args.output_json)
  800|     out_json_path.parent.mkdir(parents=True, exist_ok=True)
  801|     out_json_path.write_text(json.dumps(json_out, indent=2, default=str), encoding="utf-8")
  802|     print(f"JSON written to {out_json_path}")
  803| 
  804|     print(f"\nEngine arm: n={comparison['engine']['report'].n} "
  805|           f"(INSUFFICIENT={comparison['engine']['insufficient']})")
  806|     print(f"Resolver arm: n={comparison['resolver']['report'].n} "
  807|           f"(INSUFFICIENT={comparison['resolver']['insufficient']})")
  808|     print(f"Elapsed: {time.time() - t0:.1f}s")
  809|     return 0

### scripts.research.crt_resolver_economic_comparison:resolve_engine_ledger  (scripts/research/crt_resolver_economic_comparison.py:141-180)
  141| def resolve_engine_ledger(
  142|     *,
  143|     engine_run_dir: Path = DEFAULT_ENGINE_RUN_DIR,
  144|     force_fresh: bool = False,
  145|     ohlcv_path: Path = DEFAULT_OHLCV,
  146|     instrument: str = "XAUUSD",
  147| ) -> tuple[list[EngineTrade], dict[str, Any]]:
  148|     """Reuse an existing BacktestRunner run by default (verified this session:
  149|     the current run dir's trade CSV postdates the engine code/config it was
  150|     produced from — it is current, trustworthy ground truth). `force_fresh`
  151|     re-runs BacktestRunner via the `detection_sweep.py:71-79` idiom.
  152|     """
  153|     if not force_fresh:
  154|         trades_csv = engine_run_dir / f"{instrument}_trades.csv"
  155|         if trades_csv.exists():
  156|             trades = load_engine_trades(trades_csv)
  157|             return trades, {
  158|                 "mode": "reuse", "engine_run_dir": str(engine_run_dir),
  159|                 "trades_csv": str(trades_csv), "n_trades": len(trades),
  160|             }
  161| 
  162|     from config_layer.config_builder import ConfigBuilder
  163|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader, MultiInstrumentRunner
  164| 
  165|     crt_cfg = ConfigBuilder.from_production(instrument)
  166|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.01), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  167|     cfg.instrument = instrument
  168|     cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.01)
  169|     loader = CandleLoader(str(ohlcv_path), instrument)
  170|     out_dir = (_ROOT / "results" / "analysis" / "crt_resolver_econ_compare_fresh_run").resolve()
  171|     runner = BacktestRunner(
  172|         cfg, csv_path=str(ohlcv_path),
  173|         overrides={"diagnostic": "crt_resolver_economic_comparison", "instrument": instrument},
  174|     )
  175|     runner.run(loader.stream(), loader.count(), str(out_dir))
  176|     matches = list(out_dir.glob(f"run_*_{instrument}/{instrument}_trades.csv"))
  177|     if len(matches) != 1:
  178|         raise RuntimeError(f"Expected exactly 1 trades.csv under {out_dir}, found {matches}")
  179|     trades = load_engine_trades(matches[0])
  180|     return trades, {"mode": "fresh_run", "trades_csv": str(matches[0]), "n_trades": len(trades)}

### scripts.research.crt_resolver_economic_comparison:load_engine_trades  (scripts/research/crt_resolver_economic_comparison.py:121-138)
  121| def load_engine_trades(trades_csv: Path) -> list[EngineTrade]:
  122|     trades: list[EngineTrade] = []
  123|     with trades_csv.open(newline="", encoding="utf-8") as fh:
  124|         for row in csv.DictReader(fh):
  125|             trades.append(EngineTrade(
  126|                 trade_id=row["trade_id"],
  127|                 direction=row["direction"].lower(),
  128|                 entry_raw=float(row["entry_raw"]),
  129|                 sl=float(row["sl"]),
  130|                 tp1=float(row["tp1"]),
  131|                 pnl_rr_net=float(row["pnl_rr_net"]),
  132|                 pnl_rr_raw=float(row["pnl_rr_raw"]),
  133|                 exit_reason=row["exit_reason"],
  134|                 duration_candles=int(row["duration_candles"]),
  135|                 opened_at=row["opened_at"],
  136|                 candle_idx=int(row["candle_idx"]),
  137|             ))
  138|     return trades

### scripts.research.crt_resolver_economic_comparison:drive_resolver_with_memory  (scripts/research/crt_resolver_economic_comparison.py:196-308)
  196| def drive_resolver_with_memory(
  197|     ohlcv_path: Path,
  198|     config_path: Optional[Path] = None,
  199|     *,
  200|     htf_mode: str = "engine",
  201|     instrument: str = "XAUUSD",
  202| ) -> tuple[list[str], list[Any], list[float], list[float], list[int], Any]:
  203|     """Mirrors `crt_state_confusion_matrix.build_resolver_timeline`'s per-bar
  204|     loop, but ALSO captures a `resolver.memory` snapshot (a fresh dataclass
  205|     copy per the property's own definition), `resolver._atr_abs(fv)`, and the
  206|     bar's `trend_bias` feature after every `resolve()` call — needed for
  207|     direction inference (see finding below) and absolute ATR, none of which
  208|     the upstream function exposes (it returns only state-name strings).
  209|     Duplicated rather than modifying `build_resolver_timeline` (frozen,
  210|     F-069-committed) or `CRTStateResolver` (no modification authority for
  211|     this program).
  212| 
  213|     DIRECTION-SOURCE FINDING (empirically verified, not assumed): at every
  214|     real EXPANSION-entry bar in this corpus, BOTH `memory.displacement_direction`
  215|     AND its shadow-preserved fallback `memory.pending_displacement_dir` are
  216|     empty (0 / "NONE"). This is because these entries fire via the
  217|     DECLARATIVE `when: {displacement_flag:[Displacement]}` predicate matching
  218|     the pipeline's own `displacement_flag` feature directly — a path that
  219|     never touches the state-machine memory fields that track direction
  220|     (those are set only inside the SWEEP/DISPLACEMENT state-machine code
  221|     paths, `crt_state_resolver.py:1376-1398`). So `trend_bias` (a feature-
  222|     vector-level signal, already computed by FeaturePipeline) is captured
  223|     here as the ONLY available direction source for these bars — stated
  224|     explicitly in the report, never silently substituted for the memory-based
  225|     field it is not.
  226| 
  227|     Returns (states, memory_snapshots, atr_abs_list, trend_bias_list, source_indices, raw_df).
  228|     """
  229|     import numpy as np
  230|     import pandas as pd
  231|     from crt_state_confusion_matrix import compute_enriched_frame
  232|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  233|     from features.feature_schema import CANONICAL_FEATURES
  234| 
  235|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  236|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  237|     rename = {c: c.lower() for c in df.columns if c.lower() in
  238|               {"open", "high", "low", "close", "volume", "timestamp", "time"}}
  239|     df = df.rename(columns=rename)
  240|     n_raw = len(df)
  241| 
  242|     enriched = compute_enriched_frame(ohlcv_path, fp_cfg=None, _df=df)
  243|     source_indices = [int(v) for v in enriched["_src_idx"].tolist()]
  244| 
  245|     resolver = CRTStateResolver(instrument=instrument, config_path=config_path)
  246|     thr = resolver._config.get("thresholds", {})
  247|     thr_defaults = {"rsi_overbought": 70.0, "rsi_oversold": 30.0}
  248|     rsi_ob = float(thr.get("rsi_overbought", thr_defaults["rsi_overbought"]))
  249|     rsi_os = float(thr.get("rsi_oversold", thr_defaults["rsi_oversold"]))
  250|     life = thr.get("lifecycle") or {}
  251|     cph = int(life.get("htf_candles_per_range", 4))
  252| 
  253|     engine_htf_ids = None
  254|     if htf_mode == "engine":
  255|         engine_htf_ids = build_htf_id_timeline(n_raw, candles_per_htf=cph, instrument=instrument)
  256| 
  257|     first_src = int(source_indices[0]) if source_indices else 0
  258|     if getattr(resolver, "_sweep_geometry", "pipeline_swing") == "htf_range" and first_src > 0:
  259|         raw_o = df["open"].astype(float).tolist()
  260|         raw_h = df["high"].astype(float).tolist()
  261|         raw_l = df["low"].astype(float).tolist()
  262|         raw_c = df["close"].astype(float).tolist()
  263|         for i in range(first_src):
  264|             hid = engine_htf_ids[i] if engine_htf_ids is not None else None
  265|             resolver.seed_ohlc(raw_o[i], raw_h[i], raw_l[i], raw_c[i], htf_id=hid)
  266|         resolver.finalize_seed_range()
  267| 
  268|     ts_col = None
  269|     for cand in ("timestamp", "time", "datetime"):
  270|         if cand in enriched.columns:
  271|             ts_col = cand
  272|             break
  273|     if ts_col is not None:
  274|         enriched = enriched.copy()
  275|         enriched[ts_col] = pd.to_datetime(enriched[ts_col])
  276| 
  277|     states: list[str] = []
  278|     memories: list[Any] = []
  279|     atr_abs_list: list[float] = []
  280|     trend_bias_list: list[float] = []
  281|     for row_i, (_, row) in enumerate(enriched.iterrows()):
  282|         fv: dict[str, float] = {}
  283|         for name in CANONICAL_FEATURES:
  284|             if name in enriched.columns:
  285|                 val = row[name]
  286|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  287|         for name in ("retest_flag", "displacement_flag"):
  288|             if name in enriched.columns:
  289|                 val = row[name]
  290|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  291|             else:
  292|                 fv[name] = 0.0
  293|         rsi = fv.get("rsi_14", 50.0)
  294|         fv["rsi_state"] = 1.0 if rsi > rsi_ob else (-1.0 if rsi < rsi_os else 0.0)
  295|         ts = row[ts_col] if ts_col is not None else None
  296|         if ts is not None and pd.isna(ts):
  297|             ts = None
  298|         src = source_indices[row_i]
  299|         htf_id = (engine_htf_ids[src]
  300|                   if (engine_htf_ids is not None and 0 <= src < len(engine_htf_ids)) else None)
  301| 
  302|         state = resolver.resolve(fv, timestamp=ts, htf_id=htf_id)
  303|         states.append(state)
  304|         memories.append(resolver.memory)
  305|         atr_abs_list.append(resolver._atr_abs(fv) or 0.0)
  306|         trend_bias_list.append(fv.get("trend_bias", 0.0))
  307| 
  308|     return states, memories, atr_abs_list, trend_bias_list, source_indices, df

### scripts.research.crt_resolver_economic_comparison:build_expansion_entry_signals  (scripts/research/crt_resolver_economic_comparison.py:311-422)
  311| def build_expansion_entry_signals(
  312|     states: list[str],
  313|     memories: list[Any],
  314|     atr_abs_list: list[float],
  315|     trend_bias_list: list[float],
  316|     source_indices: list[int],
  317|     raw_df: Any,
  318|     *,
  319|     sl_atr_buffer: float,
  320|     tp1_atr_multiplier: float,
  321| ) -> tuple[list[ExpansionEntrySignal], dict[str, int]]:
  322|     """
  323|     EMPIRICAL FINDING (verified on this corpus, not assumed): every real
  324|     EXPANSION-entry bar has `memory.displacement_direction == 0` AND
  325|     `memory.pending_displacement_dir == "NONE"` AND
  326|     `memory.displacement_candle_index == -1`. These entries fire via the
  327|     DECLARATIVE `when: {displacement_flag:[Displacement]}` predicate matching
  328|     the pipeline's own `displacement_flag` feature directly, a path that never
  329|     touches the state-machine memory fields that track direction/displacement
  330|     geometry (`crt_state_resolver.py:1376-1398`). So this function falls back,
  331|     transparently and with a recorded `direction_source`/`sl_anchor_source`
  332|     tag per signal:
  333|       - direction: memory.displacement_direction -> memory.pending_displacement_dir
  334|         -> sign(trend_bias at the entry bar). All three empty -> skip, counted.
  335|       - SL anchor: memory's displacement candle (when trackable) -> the
  336|         ENTRY bar's OWN low/high (when no displacement candle is trackable,
  337|         i.e. the empirically-common case here) -> same buffer formula, just a
  338|         different reference candle. This changes WHAT the SL is anchored to,
  339|         not the formula shape.
  340|     CORRECTED 2026-10-16: shadow-resumed EXPANSION entries now carry the prior-window
  341|     `displacement_candle_index` (restored from `pending_displacement_formed_idx` for mode-C
  342|     founding), so on a re-run those entries move from `sl_anchor_source_entry_bar_fallback`
  343|     to `sl_anchor_source_displacement_candle`. Outputs recorded before that date used the
  344|     fallback for them.
  345|     """
  346|     counters = {
  347|         "entries_found": 0, "skipped_no_direction": 0, "rejected_inverted_sl": 0,
  348|         "direction_source_memory": 0, "direction_source_pending_shadow": 0,
  349|         "direction_source_trend_bias_fallback": 0,
  350|         "sl_anchor_source_displacement_candle": 0, "sl_anchor_source_entry_bar_fallback": 0,
  351|     }
  352|     signals: list[ExpansionEntrySignal] = []
  353|     for i, state in enumerate(states):
  354|         if state != "EXPANSION":
  355|             continue
  356|         if i > 0 and states[i - 1] == "EXPANSION":
  357|             continue  # sticky-dwell occupancy, not an entry transition
  358|         counters["entries_found"] += 1
  359| 
  360|         mem = memories[i]
  361|         direction_sign = mem.displacement_direction
  362|         direction_source = "memory"
  363|         if direction_sign == 0:
  364|             pending = mem.pending_displacement_dir
  365|             if pending == "LONG":
  366|                 direction_sign, direction_source = 1, "pending_shadow"
  367|             elif pending == "SHORT":
  368|                 direction_sign, direction_source = -1, "pending_shadow"
  369|             else:
  370|                 tb = trend_bias_list[i]
  371|                 if tb > 0:
  372|                     direction_sign, direction_source = 1, "trend_bias_fallback"
  373|                 elif tb < 0:
  374|                     direction_sign, direction_source = -1, "trend_bias_fallback"
  375|         if direction_sign == 0:
  376|             counters["skipped_no_direction"] += 1
  377|             continue
  378|         counters[f"direction_source_{direction_source}"] += 1
  379|         direction = "long" if direction_sign > 0 else "short"
  380| 
  381|         entry_src_idx = source_indices[i]
  382|         entry_close = float(raw_df["close"].iloc[entry_src_idx])
  383|         atr_abs = atr_abs_list[i]
  384|         if atr_abs <= 0:
  385|             counters["skipped_no_direction"] += 1  # degenerate ATR — treat as unusable, same bucket
  386|             continue
  387| 
  388|         disp_idx_1based = mem.displacement_candle_index
  389|         disp_row_i = disp_idx_1based - 1  # candle_index increments BEFORE use (resolver.py:377)
  390|         if disp_idx_1based >= 0 and 0 <= disp_row_i < len(source_indices):
  391|             disp_src_idx = source_indices[disp_row_i]
  392|             anchor_low = float(raw_df["low"].iloc[disp_src_idx])
  393|             anchor_high = float(raw_df["high"].iloc[disp_src_idx])
  394|             counters["sl_anchor_source_displacement_candle"] += 1
  395|         else:
  396|             anchor_low = float(raw_df["low"].iloc[entry_src_idx])
  397|             anchor_high = float(raw_df["high"].iloc[entry_src_idx])
  398|             counters["sl_anchor_source_entry_bar_fallback"] += 1
  399| 
  400|         if direction == "long":
  401|             sl_raw = anchor_low - sl_atr_buffer * atr_abs
  402|             inverted = sl_raw >= entry_close
  403|         else:
  404|             sl_raw = anchor_high + sl_atr_buffer * atr_abs
  405|             inverted = sl_raw <= entry_close
  406|         if inverted:
  407|             counters["rejected_inverted_sl"] += 1
  408|             continue
  409| 
  410|         risk_raw = abs(entry_close - sl_raw)
  411|         tp1_raw = (entry_close + tp1_atr_multiplier * risk_raw if direction == "long"
  412|                    else entry_close - tp1_atr_multiplier * risk_raw)
  413| 
  414|         signals.append(ExpansionEntrySignal(
  415|             entry_index=entry_src_idx, direction=direction, entry=entry_close,
  416|             sl_raw=sl_raw, tp1_raw=tp1_raw, atr_abs=atr_abs,
  417|             meta={"resolver_row_index": i, "direction_source": direction_source,
  418|                   "sl_anchor_source": ("displacement_candle" if disp_idx_1based >= 0
  419|                                         and 0 <= disp_row_i < len(source_indices)
  420|                                         else "entry_bar_fallback")},
  421|         ))
  422|     return signals, counters

### scripts.research.crt_resolver_economic_comparison:run_resolver_arm  (scripts/research/crt_resolver_economic_comparison.py:427-451)
  427| def run_resolver_arm(
  428|     signals: list[ExpansionEntrySignal], candles: list[Any], instrument: str,
  429|     *, max_forward: int = DEFAULT_MAX_FORWARD,
  430| ) -> tuple[list, dict[str, int]]:
  431|     from research.contracts import Signal
  432|     from research.measurement.forward_walk import forward_walk
  433| 
  434|     outcomes = []
  435|     counters = {"future_empty_near_corpus_end": 0}
  436|     for sig in signals:
  437|         future = candles[sig.entry_index + 1: sig.entry_index + 1 + max_forward]
  438|         if not future:
  439|             counters["future_empty_near_corpus_end"] += 1
  440|             continue
  441|         risk_raw = abs(sig.entry - sig.sl_raw)
  442|         reward_raw = abs(sig.tp1_raw - sig.entry)
  443|         research_signal = Signal(
  444|             instrument=instrument, timestamp=candles[sig.entry_index].timestamp,
  445|             entry_index=sig.entry_index, direction=sig.direction, entry=sig.entry,
  446|             sl_atr_mult=risk_raw, tp_atr_mult=reward_raw, atr=1.0,  # raw-price trick
  447|             meta=sig.meta,
  448|         )
  449|         outcomes.append(forward_walk(research_signal, future, max_forward=max_forward,
  450|                                       exit_model="intrabar_fixed"))
  451|     return outcomes, counters

### scripts.research.crt_resolver_economic_comparison:run_engine_arm  (scripts/research/crt_resolver_economic_comparison.py:454-482)
  454| def run_engine_arm(engine_trades: list[EngineTrade], instrument: str) -> list:
  455|     """Wraps each real, already-realized EngineTrade as a synthetic Outcome so
  456|     EdgeAggregator/bootstrap_ci run identically on both arms. Uses GROSS R
  457|     (pnl_rr_raw) so EdgeAggregator's own flat-cost netting isn't double-applied
  458|     on top of the engine's native slippage/spread — the native-cost column is
  459|     reported separately from pnl_rr_net directly.
  460|     """
  461|     from datetime import datetime
  462| 
  463|     from research.contracts import Outcome, Signal
  464| 
  465|     outcomes = []
  466|     for t in engine_trades:
  467|         risk_raw = abs(t.entry_raw - t.sl)
  468|         reward_raw = abs(t.tp1 - t.entry_raw)
  469|         sig = Signal(
  470|             instrument=instrument, timestamp=datetime.fromisoformat(t.opened_at),
  471|             entry_index=t.candle_idx, direction=t.direction, entry=t.entry_raw,
  472|             sl_atr_mult=risk_raw, tp_atr_mult=reward_raw, atr=1.0,
  473|             meta={"trade_id": t.trade_id, "native_pnl_rr_net": t.pnl_rr_net},
  474|         )
  475|         outcomes.append(Outcome(
  476|             signal=sig, outcome=("SL_HIT" if t.exit_reason == "STOPPED" else t.exit_reason),
  477|             rr_achieved=t.pnl_rr_raw, mfe=0.0, mae=0.0,
  478|             duration_candles=t.duration_candles, time_to_tp=None,
  479|             time_to_failure=(t.duration_candles if t.exit_reason == "STOPPED" else None),
  480|             reached_1r=False,
  481|         ))
  482|     return outcomes

### scripts.research.crt_resolver_economic_comparison:compare  (scripts/research/crt_resolver_economic_comparison.py:485-545)
  485| def compare(resolver_outcomes: list, engine_outcomes: list) -> dict[str, Any]:
  486|     from research.costs import DEFAULT_COST_MODEL
  487|     from research.measurement.bootstrap import bootstrap_ci, seed_from_key
  488|     from research.measurement.metrics import EdgeAggregator
  489| 
  490|     agg = EdgeAggregator()
  491|     resolver_report = agg.aggregate("crt_resolver_expansion_entry", ["XAUUSD"], resolver_outcomes)
  492|     engine_report = agg.aggregate("backtest_runner_native_execution", ["XAUUSD"], engine_outcomes)
  493| 
  494|     seed = seed_from_key("crt_resolver_economic_comparison_v1")
  495| 
  496|     def _net_rrs(outcomes: list) -> list[float]:
  497|         return [
  498|             DEFAULT_COST_MODEL.net_rr(o.rr_achieved, o.signal.entry,
  499|                                        o.signal.sl_atr_mult * o.signal.atr)
  500|             for o in outcomes
  501|         ]
  502| 
  503|     def _cost_in_r(outcomes: list) -> list[float]:
  504|         # cost_r isolated (not netted) — makes the "cost dominates the trade"
  505|         # finding concrete: this strategy's ATR-based stops are tight relative
  506|         # to price, so a flat bps-of-PRICE model produces a cost several R
  507|         # wide, dwarfing the trade. This is a property of the 12bps model
  508|         # being the wrong tool for THIS geometry, not a real execution cost.
  509|         return [
  510|             DEFAULT_COST_MODEL.cost_r(o.signal.entry, o.signal.sl_atr_mult * o.signal.atr)
  511|             for o in outcomes
  512|         ]
  513| 
  514|     resolver_gross = [o.rr_achieved for o in resolver_outcomes]
  515|     engine_gross = [o.rr_achieved for o in engine_outcomes]
  516|     resolver_net = _net_rrs(resolver_outcomes)
  517|     engine_net = _net_rrs(engine_outcomes)
  518|     resolver_cost_r = _cost_in_r(resolver_outcomes)
  519|     engine_cost_r = _cost_in_r(engine_outcomes)
  520|     resolver_ci = bootstrap_ci(resolver_net, n_boot=DEFAULT_N_BOOT, alpha=DEFAULT_ALPHA, seed=seed) \
  521|         if resolver_net else None
  522|     engine_ci = bootstrap_ci(engine_net, n_boot=DEFAULT_N_BOOT, alpha=DEFAULT_ALPHA, seed=seed) \
  523|         if engine_net else None
  524|     resolver_gross_ci = bootstrap_ci(resolver_gross, n_boot=DEFAULT_N_BOOT, alpha=DEFAULT_ALPHA, seed=seed) \
  525|         if resolver_gross else None
  526|     engine_gross_ci = bootstrap_ci(engine_gross, n_boot=DEFAULT_N_BOOT, alpha=DEFAULT_ALPHA, seed=seed) \
  527|         if engine_gross else None
  528| 
  529|     return {
  530|         "resolver": {
  531|             "report": resolver_report, "net_rrs_flat_cost": resolver_net,
  532|             "gross_rrs": resolver_gross, "cost_r_flat": resolver_cost_r,
  533|             "ci_95_flat_cost": resolver_ci, "ci_95_gross": resolver_gross_ci,
  534|             "ci_degenerate": len(resolver_net) <= 1,
  535|             "insufficient": resolver_report.n < MIN_CELL_N,
  536|         },
  537|         "engine": {
  538|             "report": engine_report, "net_rrs_flat_cost": engine_net,
  539|             "gross_rrs": engine_gross, "cost_r_flat": engine_cost_r,
  540|             "ci_95_flat_cost": engine_ci, "ci_95_gross": engine_gross_ci,
  541|             "ci_degenerate": len(engine_net) <= 1,
  542|             "insufficient": engine_report.n < MIN_CELL_N,
  543|             "native_pnl_rr_net": [o.signal.meta.get("native_pnl_rr_net") for o in engine_outcomes],
  544|         },
  545|     }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- scripts.research.crt_resolver_economic_comparison:write_report  scripts/research/crt_resolver_economic_comparison.py:561  `def write_report(out_path: Path, *, comparison: dict, engine_provenance: dict,`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.seed_ohlc  src/features/crt_state_resolver.py:611  `def seed_ohlc(`  - Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
- features.crt_state_resolver:CRTStateResolver.finalize_seed_range  src/features/crt_state_resolver.py:652  `def finalize_seed_range(self) -> None:`  - After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.
- features.crt_state_resolver:CRTStateResolver._atr_abs  src/features/crt_state_resolver.py:2131  `def _atr_abs(self, raw: Mapping[str, float]) -> Optional[float]:`  - Resolve absolute ATR from the feature vector.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.measurement.bootstrap:seed_from_key  src/research/measurement/bootstrap.py:30  `def seed_from_key(key: str) -> int:`  - Stable 32-bit seed from a string key. Mirrors qualification._seed_for.
- research.measurement.bootstrap:bootstrap_ci  src/research/measurement/bootstrap.py:35  `def bootstrap_ci(values, *, n_boot: int, alpha: float, seed: int) -> tuple[float, float]:`  - Percentile bootstrap CI for the MEAN of ``values`` at central (1 - alpha) coverage.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.cost_r[3], ?.frame[2], ?.from_prod_config[33], ?.from_production[2], ?.net_rr[3], ?.stream[2], _net_rrs, compute_enriched_frame, research.contracts.Outcome, research.contracts.Signal, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0424 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0424 (tier D) - root scripts.research.derive_opportunity_rr_bands:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> derive_file
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.derive_opportunity_rr_bands:main  (scripts/research/derive_opportunity_rr_bands.py:157-180)
  157| def main(argv: list[str] | None = None) -> int:
  158|     args = _parse_args(argv)
  159|     logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
  160|                         format="%(asctime)s %(levelname)s %(name)s: %(message)s")
  161| 
  162|     output_path = args.output or (args.input.parent / SIDECAR_FILENAME)
  163|     try:
  164|         summary = derive_file(args.input, output_path, force=args.force)
  165|     except (FileNotFoundError, FileExistsError, OpportunityBandsError) as exc:
  166|         logger.error(str(exc))
  167|         return 1
  168| 
  169|     logger.info("wrote %d/%d rows to %s (run_id=%s trace_id=%s)",
  170|                 summary["rows_written"], summary["rows_read"], summary["output"],
  171|                 summary["run_id"], summary["trace_id"])
  172|     if summary["errors"]:
  173|         logger.warning("%d rows failed to classify (fail-closed, not skipped silently):",
  174|                        len(summary["errors"]))
  175|         for err in summary["errors"][:10]:
  176|             logger.warning("  %s", err)
  177|         if len(summary["errors"]) > 10:
  178|             logger.warning("  ... and %d more", len(summary["errors"]) - 10)
  179|     logger.info("exit_mechanism_counts: %s", summary["exit_mechanism_counts"])
  180|     return 0 if not summary["errors"] else 2

### scripts.research.derive_opportunity_rr_bands:_parse_args  (scripts/research/derive_opportunity_rr_bands.py:52-61)
   52| def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
   53|     p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
   54|     p.add_argument("--input", required=True, type=Path,
   55|                     help="path to an opportunity_scanner.py output JSONL (must start with a run_header line)")
   56|     p.add_argument("--output", type=Path, default=None,
   57|                     help=f"sidecar output path (default: colocated with --input as {SIDECAR_FILENAME})")
   58|     p.add_argument("--force", action="store_true",
   59|                     help="overwrite an existing sidecar (default: fail closed if it already exists)")
   60|     p.add_argument("-v", "--verbose", action="store_true")
   61|     return p.parse_args(argv)

### scripts.research.derive_opportunity_rr_bands:derive_file  (scripts/research/derive_opportunity_rr_bands.py:64-154)
   64| def derive_file(input_path: Path, output_path: Path, *, force: bool = False) -> dict:
   65|     """Reads input_path (a scanner run), writes output_path (the sidecar).
   66| 
   67|     Returns a summary dict {rows_read, rows_written, errors, exit_mechanism_counts,
   68|     ...} for the caller to log/assert on. Raises FileExistsError if output_path
   69|     exists and force is False — never silently overwrites a prior derivation.
   70|     """
   71|     if not input_path.exists():
   72|         raise FileNotFoundError(f"--input does not exist: {input_path}")
   73|     if output_path.exists() and not force:
   74|         raise FileExistsError(
   75|             f"{output_path} already exists — pass --force to overwrite, or this run's "
   76|             "prior derivation stays untouched (fail-closed, mirrors the scanner's own "
   77|             "overwrite-in-place caution)")
   78| 
   79|     econ_table = load_band_table("BT-RR-ECON-V1")
   80|     capture_table = load_band_table("BT-CAPTURE-V1")
   81| 
   82|     run_header: dict | None = None
   83|     rows_read = 0
   84|     rows_written = 0
   85|     errors: list[str] = []
   86|     exit_mechanism_counts: dict[str, int] = {}
   87| 
   88|     output_path.parent.mkdir(parents=True, exist_ok=True)
   89|     with open(input_path, encoding="utf-8") as fin, open(output_path, "w", encoding="utf-8") as fout:
   90|         for line_no, line in enumerate(fin, start=1):
   91|             line = line.strip()
   92|             if not line:
   93|                 continue
   94|             record = json.loads(line)
   95| 
   96|             if record.get("type") == "run_header":
   97|                 if run_header is not None:
   98|                     raise OpportunityBandsError(f"{input_path}: more than one run_header line")
   99|                 run_header = record
  100|                 header = sidecar_header(
  101|                     source_path=str(input_path).replace("\\", "/"),
  102|                     source_run_id=record.get("run_id", "UNKNOWN"),
  103|                     source_trace_id=record.get("trace_id", "UNKNOWN"),
  104|                 )
  105|                 fout.write(json.dumps(header) + "\n")
  106|                 continue
  107| 
  108|             if run_header is None:
  109|                 raise OpportunityBandsError(
  110|                     f"{input_path}:{line_no}: data row before any run_header line — "
  111|                     "refusing to derive from a file whose source run is unidentified")
  112| 
  113|             rows_read += 1
  114|             try:
  115|                 d = derive_row_bands(record, econ_table=econ_table, capture_table=capture_table)
  116|             except OpportunityBandsError as exc:
  117|                 errors.append(f"{input_path}:{line_no}: {exc}")
  118|                 continue
  119| 
  120|             exit_mechanism_counts[d.exit_mechanism] = exit_mechanism_counts.get(d.exit_mechanism, 0) + 1
  121|             out_row = {
  122|                 # Join keys — copied verbatim from the source, not a claim of any kind.
  123|                 "timestamp": record["timestamp"],
  124|                 "instrument": record["instrument"],
  125|                 "direction": record["direction"],
  126|                 # Derived fields — every one CC-OPP-BAND-RESTATEMENT admissible.
  127|                 "exit_mechanism": d.exit_mechanism,
  128|                 "trail_state": d.trail_state,
  129|                 "risk_distance": d.risk_distance,
  130|                 "mfe_r": d.mfe_r,
  131|                 "mae_r": d.mae_r,
  132|                 "exit_bounded_capture": d.exit_bounded_capture,
  133|                 "capture_state": d.capture_state,
  134|                 "rr_band": d.rr_band,
  135|             }
  136|             fout.write(json.dumps(out_row) + "\n")
  137|             rows_written += 1
  138| 
  139|     if run_header is None:
  140|         # Nothing valid was written; remove the empty/partial file rather than leave
  141|         # a header-less sidecar that would silently fail CC-ENVELOPE-SHAPE.
  142|         output_path.unlink(missing_ok=True)
  143|         raise OpportunityBandsError(f"{input_path}: no run_header line found")
  144| 
  145|     return {
  146|         "input": str(input_path),
  147|         "output": str(output_path),
  148|         "run_id": run_header.get("run_id"),
  149|         "trace_id": run_header.get("trace_id"),
  150|         "rows_read": rows_read,
  151|         "rows_written": rows_written,
  152|         "errors": errors,
  153|         "exit_mechanism_counts": exit_mechanism_counts,
  154|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.band_tables:load_band_table  src/research/band_tables.py:41  `def load_band_table(table_id: str, *, path: Path = DEFAULT_BAND_TABLES_PATH) -> dict[str, Any]:`  - Load one table by id from the PRIMARY JSON registry. Strict: no default table.
- research.opportunity_bands:sidecar_header  src/research/opportunity_bands.py:134  `def sidecar_header(*, source_path: str, source_run_id: str, source_trace_id: str) -> dict[str, Any]:`  - The provenance header line every sidecar file must lead with (F-079/F-083/F-085's
- research.opportunity_bands:derive_row_bands  src/research/opportunity_bands.py:89  `def derive_row_bands(`  - Derive every Phase-1 field for one opportunities.jsonl data row (not the

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.opportunity_bands.OpportunityBandsError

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


============================== PACKET D-0425 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0425 (tier D) - root scripts.research.diagnose_gaussian_pivotality:_PinGaussian.__enter__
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _PinGaussian.__enter__ -> _PinGaussian.__exit__ [i] -> main [i] -> _selfcheck -> _PinGaussian.__init__ -> _run_cell
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.research.diagnose_gaussian_pivotality:_PinGaussian.__enter__  (scripts/research/diagnose_gaussian_pivotality.py:144-156)
  144|     def __enter__(self):
  145|         orig = EmaMomentumKernel.compute
  146|         val = self.value
  147| 
  148|         def patched(self_engine, input_data, candle_idx=0, direction="long"):
  149|             if val is None:
  150|                 return orig(self_engine, input_data, candle_idx=candle_idx, direction=direction)
  151|             return {"score": val, "reason": "ablation_pinned",
  152|                     "meta": {"mu": None, "sigma": None, "x": None}}
  153| 
  154|         self._orig = orig
  155|         EmaMomentumKernel.compute = patched
  156|         return self

### scripts.research.diagnose_gaussian_pivotality:main  (scripts/research/diagnose_gaussian_pivotality.py:187-311)
  187| def main(argv: list[str] | None = None) -> int:
  188|     p = argparse.ArgumentParser(
  189|         prog="diagnose_gaussian_pivotality",
  190|         description="Does the (unparameterized) Gaussian channel change any trade? [F-060]")
  191|     p.add_argument("--instruments", nargs="*", default=MAJORS)
  192|     p.add_argument("--out", default="results/research/gaussian_pivotality")
  193|     p.add_argument("--selfcheck-only", action="store_true")
  194|     p.add_argument("--no-selfcheck", action="store_true")
  195|     args = p.parse_args(argv)
  196| 
  197|     os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG
  198|     for name in ("CRT", "ENGINE_RUNNER", "ZONE_GATE", "HEURISTIC_GAUSSIAN"):
  199|         logging.getLogger(name).setLevel(logging.ERROR)
  200| 
  201|     spine_block = json.loads(Path(SPINE_CONFIG).read_text(encoding="utf-8")).get("spine", {})
  202|     version = spine_block.get("prod_version") or qz._bt.PROD_VERSION
  203|     instruments = [i for i in args.instruments if (Path("data") / f"{i}_M15.csv").exists()]
  204|     if not instruments:
  205|         raise SystemExit(f"no data CSVs for {args.instruments}")
  206| 
  207|     out_dir = Path(args.out)
  208|     out_dir.mkdir(parents=True, exist_ok=True)
  209|     spine_root = out_dir / "_spine"
  210| 
  211|     gate = os.environ["BACKTEST_ENGINE_GATE"]
  212|     safe_print(f"BACKTEST_ENGINE_GATE={gate} (must be 1, else this measures nothing)")
  213|     safe_print(f"prod_version={version}  instruments={instruments}\n")
  214| 
  215|     # ── self-check ────────────────────────────────────────────────────────────
  216|     selfcheck = None
  217|     if not args.no_selfcheck:
  218|         safe_print("self-check (compute-wrap neutral as passthrough)…")
  219|         selfcheck = _selfcheck(version, spine_root, instruments[0])
  220|         safe_print(f"  {selfcheck['instrument']}: byte_identical={selfcheck['byte_identical']}")
  221|         if not selfcheck["byte_identical"]:
  222|             raise SystemExit("self-check FAILED — compute wrap not neutral as passthrough. STOP.")
  223|     if args.selfcheck_only:
  224|         safe_print("\nself-check only — exiting before the ablation cells.")
  225|         return 0
  226| 
  227|     # ── cells ─────────────────────────────────────────────────────────────────
  228|     safe_print("\n[cell baseline] gaussian live (exp(-x^2/2))")
  229|     baseline = _run_cell(None, version, spine_root, instruments, "baseline")
  230| 
  231|     safe_print(f"\n[cell pinned_at_saturation] variation removed, level kept ({SATURATION_SCORE})")
  232|     saturated = _run_cell(SATURATION_SCORE, version, spine_root, instruments, "saturation")
  233| 
  234|     safe_print(f"\n[cell pinned_0p5] level shifted to the neutral vote ({PINNED_SCORE})")
  235|     pinned = _run_cell(PINNED_SCORE, version, spine_root, instruments, "pinned")
  236| 
  237|     # ── verdict (pre-registered; see module docstring) ────────────────────────
  238|     per_inst = {}
  239|     info_change = False   # baseline vs saturation — does the channel's VARIATION matter?
  240|     level_change = False  # baseline vs 0.5        — does its LEVEL matter?
  241|     for inst in instruments:
  242|         b, s, q = baseline[inst], saturated[inst], pinned[inst]
  243|         info_identical = bool(b["trades_sha256"]) and b["trades_sha256"] == s["trades_sha256"]
  244|         level_identical = bool(b["trades_sha256"]) and b["trades_sha256"] == q["trades_sha256"]
  245|         info_change = info_change or not info_identical
  246|         level_change = level_change or not level_identical
  247|         per_inst[inst] = {
  248|             "information_byte_identical": info_identical,
  249|             "level_byte_identical": level_identical,
  250|             "baseline_sha256": b["trades_sha256"],
  251|             "saturation_sha256": s["trades_sha256"],
  252|             "pinned_0p5_sha256": q["trades_sha256"],
  253|             "baseline_trades": b["approved_trades"],
  254|             "saturation_trades": s["approved_trades"],
  255|             "pinned_0p5_trades": q["approved_trades"],
  256|             "baseline_expectancy_r": b["expectancy_r"],
  257|             "saturation_expectancy_r": s["expectancy_r"],
  258|             "pinned_0p5_expectancy_r": q["expectancy_r"],
  259|             "delta_trades_level": q["approved_trades"] - b["approved_trades"],
  260|         }
  261| 
  262|     pooled_n = sum(v["baseline_trades"] for v in per_inst.values())
  263|     if not info_change:
  264|         verdict = "GAUSSIAN_INFORMATION_INERT"
  265|         authority = ("research/docs only — a byte-identical ledger under variation-removal is a "
  266|                      "proof, not an estimate: the channel is a constant offset, not a model")
  267|     else:
  268|         verdict = "GAUSSIAN_INFORMATION_PIVOTAL_UNDERPOWERED"
  269|         authority = ("NONE — the channel's variation moves the entry set, but pooled n is below "
  270|                      "the min_samples=30 floor; no expectancy claim, no re-weight, no removal (§6.5)")
  271| 
  272|     rc = ResearchConfig.from_file(SPINE_CONFIG)
  273|     body = {
  274|         "experiment": "gaussian_channel_pivotality",
  275|         "registers_finding": "F-060",
  276|         "method": "F-036 ledger-sha ablation; seam = EmaMomentumKernel.compute",
  277|         "cells": {"baseline": "live kernel",
  278|                   "pinned_at_saturation": SATURATION_SCORE,
  279|                   "pinned_0p5": PINNED_SCORE},
  280|         "channel_distribution_prerun": CHANNEL_DISTRIBUTION,
  281|         "backtest_engine_gate": gate,
  282|         "instruments": instruments,
  283|         "prod_version": version,
  284|         "qualification_version": QUALIFICATION_VERSION,
  285|         "spine_config_sha256": rc.sha256(),
  286|         **provenance_block(rc.exit_model, rc.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  287|         "selfcheck": selfcheck,
  288|         "per_instrument": per_inst,
  289|         "pooled_baseline_trades": pooled_n,
  290|         "power_floor_min_samples": 30,
  291|         "underpowered": pooled_n < 30,
  292|         "information_entry_change": info_change,
  293|         "level_entry_change": level_change,
  294|         "verdict": verdict,
  295|         "authority_granted": authority,
  296|         "production_behavior_changed": "NO",
  297|     }
  298|     body_sha = hashlib.sha256(json.dumps(body, sort_keys=True, indent=2).encode("utf-8")).hexdigest()
  299|     write_report(
  300|         out_dir, "gaussian_pivotality", body,
  301|         extra_manifest={"spine_config_sha256": rc.sha256(), "backtest_engine_gate": gate},
  302|     )
  303| 
  304|     safe_print(f"\nVERDICT: {verdict}")
  305|     safe_print(f"information channel changed entries: {info_change}")
  306|     safe_print(f"level channel changed entries:       {level_change}")
  307|     safe_print(f"pooled baseline trades={pooled_n} (floor 30) underpowered={pooled_n < 30}")
  308|     safe_print(f"authority: {authority}")
  309|     safe_print(f"body_sha256={body_sha}")
  310|     safe_print(f"-> {out_dir / 'gaussian_pivotality.json'}")
  311|     return 0

### scripts.research.diagnose_gaussian_pivotality:_selfcheck  (scripts/research/diagnose_gaussian_pivotality.py:164-170)
  164| def _selfcheck(version: str, root: Path, instrument: str) -> dict:
  165|     """Unpatched vs patched-passthrough must be byte-identical, else the hook is not neutral."""
  166|     _, _, sha_un = qz._run_spine_once(instrument, version, root / "_selfcheck_unpatched")
  167|     with _PinGaussian(None):
  168|         _, _, sha_pa = qz._run_spine_once(instrument, version, root / "_selfcheck_patched")
  169|     return {"instrument": instrument, "unpatched_sha": sha_un, "patched_passthrough_sha": sha_pa,
  170|             "byte_identical": bool(sha_un) and sha_un == sha_pa}

### scripts.research.diagnose_gaussian_pivotality:_run_cell  (scripts/research/diagnose_gaussian_pivotality.py:173-183)
  173| def _run_cell(value: float | None, version: str, root: Path, instruments: list[str],
  174|               tag: str) -> dict:
  175|     out: dict[str, dict] = {}
  176|     ctx = _PinGaussian(value) if value is not None else _PinGaussian(None)
  177|     with ctx:
  178|         for inst in instruments:
  179|             l1, _entries, sha = qz._run_spine_once(inst, version, root / tag / inst)
  180|             out[inst] = {"trades_sha256": sha, **l1}
  181|             safe_print(f"    {inst}: trades={l1['approved_trades']} "
  182|                        f"E={l1['expectancy_r']} sha={sha[:12]}")
  183|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:write_report  src/research/provenance.py:190  `def write_report(`  - Write `body` -> `{stem}.json` (deterministic, sort_keys, indent=2 — no wall-clock, safe
TRIVIAL (omitted, <= 4 lines): _PinGaussian.__exit__, _PinGaussian.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2]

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


============================== PACKET D-0426 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0426 (tier D) - root scripts.research.diagnose_zone_inertness:_InjectZoneChannels.__enter__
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _InjectZoneChannels.__enter__ -> _InjectZoneChannels.__exit__ [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.diagnose_zone_inertness:_InjectZoneChannels.__enter__  (scripts/research/diagnose_zone_inertness.py:98-116)
   98|     def __enter__(self):
   99|         orig = _pc.get_prod_section
  100|         w, t, dbg = self.weight, self.threshold, self.debug
  101| 
  102|         def patched(name, *args, **kwargs):
  103|             sec = orig(name, *args, **kwargs)
  104|             if name == "fusion_engine":
  105|                 sec = copy.deepcopy(sec)
  106|                 sec["weight_feature_cluster_similarity"] = w
  107|             elif name == "engine_runner":
  108|                 sec = copy.deepcopy(sec)
  109|                 sec["feature_cluster_similarity_cluster_threshold"] = t
  110|                 if dbg is not None:
  111|                     sec["debug_mode"] = dbg
  112|             return sec
  113| 
  114|         self._orig = orig
  115|         _pc.get_prod_section = patched
  116|         return self
TRIVIAL (omitted, <= 4 lines): _InjectZoneChannels.__exit__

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


============================== PACKET D-0428 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0428 (tier D) - root scripts.research.dimensional_mix_shadow_diagnostic:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _regime_change_events
- Called from: scripts.research.dimensional_mix_shadow_diagnostic:diagnose
KNOWN (already recorded - do NOT re-report these):
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a

CODE (only these functions are under review; STUBS are context only)
### scripts.research.dimensional_mix_shadow_diagnostic:_regime_change_events  (scripts/research/dimensional_mix_shadow_diagnostic.py:136-161)
  136| def _regime_change_events(start_iso: str, end_iso: str) -> dict:
  137|     """Count REGIME_CLASSIFICATION events in a wall-clock window (the Q3 instrument).
  138| 
  139|     `engine_runner` emits this stream ON CHANGE ONLY (`:843-849`), so the event count IS the
  140|     discrimination measure: a layer that never changes its label emits exactly one event (the
  141|     initial `null -> <regime>`). The stream carries no run id, so runs are separated by their
  142|     wall-clock window; `instrument` is empty in the envelope.
  143|     """
  144|     counts: dict[str, int] = {}
  145|     total = 0
  146|     if not _REGIME_LOG.is_file():
  147|         return {"total": None, "by_regime": {}, "note": "stream absent"}
  148|     with _REGIME_LOG.open(encoding="utf-8") as fh:
  149|         for line in fh:
  150|             if '"REGIME_CLASSIFICATION"' not in line:
  151|                 continue
  152|             try:
  153|                 rec = json.loads(line)
  154|             except json.JSONDecodeError:
  155|                 continue
  156|             ts = rec.get("timestamp", "")
  157|             if start_iso <= ts < end_iso:
  158|                 total += 1
  159|                 r = str(rec.get("payload", {}).get("regime", "?"))
  160|                 counts[r] = counts.get(r, 0) + 1
  161|     return {"total": total, "by_regime": counts}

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


============================== PACKET D-0432 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0432 (tier D) - root scripts.research.e1_retest_depth_max_probe:main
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
### scripts.research.e1_retest_depth_max_probe:main  (scripts/research/e1_retest_depth_max_probe.py:75-143)
   75| def main() -> int:
   76|     import yaml
   77| 
   78|     print(f"Preparing engine context ({DEFAULT_OHLCV}, {DEFAULT_EVENTS})...")
   79|     engine_ctx = cm.prepare_engine_context(DEFAULT_OHLCV, DEFAULT_EVENTS)
   80|     print(f"  n_bars={engine_ctx.n_bars} transitions={engine_ctx.timeline.n_transitions}")
   81|     enriched = cm.compute_enriched_frame(engine_ctx.ohlcv_path)
   82|     base_cfg = yaml.safe_load(DEFAULT_BASE_CONFIG.read_text(encoding="utf-8"))
   83| 
   84|     PROBE_ROOT.mkdir(parents=True, exist_ok=True)
   85| 
   86|     records = []
   87|     baseline_per_state = None
   88|     baseline_agreement = 0
   89|     baseline_total = 0
   90| 
   91|     for i, (label, delta) in enumerate(CANDIDATES, start=1):
   92|         cand_path = materialize_candidate(base_cfg, delta, PROBE_ROOT) if delta else None
   93|         record = evaluate_candidate(
   94|             engine_ctx, iter_num=i, stage="E1", delta=delta, cand_path=cand_path,
   95|             enriched=enriched,
   96|             baseline_agreement=baseline_agreement, baseline_total=baseline_total,
   97|             best_agreement=baseline_agreement,
   98|         )
   99|         record["label"] = label
  100|         if baseline_per_state is None:
  101|             baseline_per_state = record["per_state"]
  102|             baseline_agreement = record["agreement"]
  103|             baseline_total = record["total"]
  104|             record["anti_simpson_ok"] = True
  105|             record["anti_simpson_violations"] = []
  106|         else:
  107|             ok, violations = anti_simpson_ok(baseline_per_state, record["per_state"])
  108|             record["anti_simpson_ok"] = ok
  109|             record["anti_simpson_violations"] = violations
  110|         records.append(record)
  111| 
  112|         ret = record["per_state"].get("RETEST", {})
  113|         print(
  114|             f"\n[{label}] retest_depth_max delta={delta or '(baseline, 0.08)'}"
  115|             f"\n  agreement: {record['agreement_rate']:.4%} "
  116|             f"({record['delta_vs_baseline_pp']:+.2f}pp vs candidate-1 baseline)"
  117|             f"\n  RETEST:    engine_n={ret.get('engine_n')} resolver_n={ret.get('resolver_n')} "
  118|             f"tp={ret.get('tp')} recall={ret.get('recall')}"
  119|             f"\n  anti_simpson: {'OK' if record['anti_simpson_ok'] else 'VIOLATED: ' + '; '.join(record['anti_simpson_violations'])}"
  120|         )
  121| 
  122|     out = {
  123|         "purpose": "Phase E1 adjudication probe: retest_depth_max at {0.08, 0.15, 0.25}, "
  124|                    "unconfounded (no other threshold changed)",
  125|         "records": records,
  126|     }
  127|     OUT_JSON.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
  128|     print(f"\nwrote {OUT_JSON.relative_to(_ROOT)}")
  129| 
  130|     agreements = {r["label"]: r["agreement_rate"] for r in records}
  131|     retest_recalls = {r["label"]: r["per_state"].get("RETEST", {}).get("recall")
  132|                        for r in records}
  133|     print("\n" + "=" * 68)
  134|     print("E1 SUMMARY")
  135|     for label in agreements:
  136|         print(f"  {label:28s} agreement={agreements[label]:.4%}  "
  137|               f"RETEST recall={retest_recalls[label]}")
  138|     all_same_agreement = len(set(agreements.values())) == 1
  139|     all_same_retest = len(set(retest_recalls.values())) == 1
  140|     print(f"\n  All 3 candidates identical agreement: {all_same_agreement}")
  141|     print(f"  All 3 candidates identical RETEST recall: {all_same_retest}")
  142|     print("=" * 68)
  143|     return 0

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
anti_simpson_ok, evaluate_candidate, materialize_candidate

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


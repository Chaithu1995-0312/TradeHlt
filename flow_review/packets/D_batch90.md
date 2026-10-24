EPIC-86 TIER D batch 90 (wave D3): 12 flows, ~1089 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0380 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0380 (tier D) - root scripts.research.bitnet_population_label_audit:main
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
### scripts.research.bitnet_population_label_audit:main  (scripts/research/bitnet_population_label_audit.py:33-116)
   33| def main(argv: list[str] | None = None) -> int:
   34|     p = argparse.ArgumentParser(
   35|         description="Population/label balance audit (read-only; no CONTRACT-C change)"
   36|     )
   37|     p.add_argument("--csv", action="append", default=[], help="OHLCV CSV (repeatable)")
   38|     p.add_argument(
   39|         "--xauusd-windows",
   40|         action="store_true",
   41|         help="Include all data/XAUUSD_W*.csv",
   42|     )
   43|     p.add_argument(
   44|         "--label-contract",
   45|         default="BITNET_LABEL_ATR_RACE_BULL_V1",
   46|     )
   47|     p.add_argument("--warmup", type=int, default=60)
   48|     p.add_argument("--retest-min", type=float, default=0.05)
   49|     p.add_argument("--holdout-fraction", type=float, default=0.25)
   50|     p.add_argument("--no-bearish-mirror", action="store_true")
   51|     p.add_argument(
   52|         "--out",
   53|         default=None,
   54|         help="Output JSON path (default results/bitnet/audit/population_label_*.json)",
   55|     )
   56|     p.add_argument("-v", "--verbose", action="store_true")
   57|     args = p.parse_args(argv)
   58| 
   59|     logging.basicConfig(
   60|         level=logging.DEBUG if args.verbose else logging.INFO,
   61|         format="%(levelname)s %(name)s: %(message)s",
   62|     )
   63| 
   64|     paths = list(args.csv)
   65|     if args.xauusd_windows:
   66|         paths.extend(sorted(str(p) for p in Path("data").glob("XAUUSD_W*.csv")))
   67|     # de-dupe preserve order
   68|     seen = set()
   69|     uniq = []
   70|     for pth in paths:
   71|         if pth not in seen:
   72|             seen.add(pth)
   73|             uniq.append(pth)
   74|     if not uniq:
   75|         p.error("Provide --csv and/or --xauusd-windows")
   76| 
   77|     cfg = AuditConfig(
   78|         label_contract_id=args.label_contract,
   79|         warmup=args.warmup,
   80|         bar_filter_min_retest_depth=args.retest_min,
   81|         holdout_fraction=args.holdout_fraction,
   82|         include_bearish_mirror_diagnostic=not args.no_bearish_mirror,
   83|     )
   84|     report = audit_many(uniq, cfg)
   85| 
   86|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   87|     out = args.out or f"results/bitnet/audit/population_label_{ts}.json"
   88|     path = write_audit_report(report, out)
   89| 
   90|     print(f"protocol: {report['protocol_id']}")
   91|     print(f"label_contract: {report['label_contract_id']}")
   92|     print(f"report: {path}")
   93|     print(f"markdown: {Path(path).with_suffix('.md')}")
   94|     print()
   95|     print("S5 (final labeled) by file:")
   96|     for row in report["cross_dataset_S5_summary"]:
   97|         if row.get("error"):
   98|             print(f"  ERR {row['path']}: {row['error']}")
   99|             continue
  100|         print(
  101|             f"  {Path(row['path']).name}: n={row['n_S5']} "
  102|             f"pos={row['n_pos']} neg={row['n_neg']} "
  103|             f"pos_rate={row['pos_rate']:.4f} "
  104|             f"majority={row['majority_rate']:.4f} "
  105|             f"flags={row['flags']}"
  106|         )
  107|     pooled = report.get("pooled_S5") or {}
  108|     if pooled:
  109|         print(
  110|             f"\nPooled S5: n={pooled.get('n_labeled')} "
  111|             f"pos_rate={pooled.get('pos_rate')} "
  112|             f"majority_rate={pooled.get('majority_rate')}"
  113|         )
  114|     print("\n" + report["authority"])
  115|     print(report["recommendation_hint"])
  116|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.population_label_audit:audit_many  src/bitnet/population_label_audit.py:394  `def audit_many(`  - Audit multiple datasets; return combined report.
- bitnet.population_label_audit:write_audit_report  src/bitnet/population_label_audit.py:472  `def write_audit_report(report: Mapping[str, Any], out_path: str | Path) -> Path:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.population_label_audit.AuditConfig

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


============================== PACKET D-0381 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0381 (tier D) - root scripts.research.bitnet_r25_kill_test:main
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
### scripts.research.bitnet_r25_kill_test:main  (scripts/research/bitnet_r25_kill_test.py:34-112)
   34| def main(argv: list[str] | None = None) -> int:
   35|     p = argparse.ArgumentParser(description="BitNet R2.5 kill-test (falsify before R3)")
   36|     p.add_argument("--csv", action="append", default=[], help="OHLCV CSV (repeatable)")
   37|     p.add_argument("--synthetic", action="store_true", help="Use synthetic data")
   38|     p.add_argument(
   39|         "--signal",
   40|         choices=("strong", "weak", "none"),
   41|         default="strong",
   42|         help="Synthetic signal strength (default strong for harness smoke)",
   43|     )
   44|     p.add_argument("--synthetic-n", type=int, default=400)
   45|     p.add_argument("--out-dir", default="results/bitnet/r25")
   46|     p.add_argument("--run-name", default=None)
   47|     p.add_argument("--epochs", type=int, default=25)
   48|     p.add_argument("--lr", type=float, default=1e-2)
   49|     p.add_argument("--hidden-dim", type=int, default=16)
   50|     p.add_argument("--latent-dim", type=int, default=8)
   51|     p.add_argument("--n-res", type=int, default=1)
   52|     p.add_argument("--seed", type=int, default=42)
   53|     p.add_argument("--n-seeds", type=int, default=3)
   54|     p.add_argument("--max-samples", type=int, default=None)
   55|     p.add_argument("--holdout-fraction", type=float, default=0.25)
   56|     p.add_argument("--print-thresholds", action="store_true")
   57|     p.add_argument("-v", "--verbose", action="store_true")
   58|     args = p.parse_args(argv)
   59| 
   60|     logging.basicConfig(
   61|         level=logging.DEBUG if args.verbose else logging.INFO,
   62|         format="%(levelname)s %(name)s: %(message)s",
   63|     )
   64| 
   65|     if args.print_thresholds:
   66|         print(json.dumps({
   67|             "threshold_version": R25_THRESHOLD_VERSION,
   68|             "thresholds": R25_THRESHOLDS,
   69|         }, indent=2))
   70|         return 0
   71| 
   72|     if not args.synthetic and not args.csv:
   73|         # default synthetic strong for convenience
   74|         args.synthetic = True
   75| 
   76|     trainer = TrainerConfig(
   77|         epochs=args.epochs,
   78|         lr=args.lr,
   79|         hidden_dim=args.hidden_dim,
   80|         latent_dim=args.latent_dim,
   81|         n_residual_blocks=args.n_res,
   82|         seed=args.seed,
   83|         max_samples=args.max_samples,
   84|         holdout_fraction=args.holdout_fraction,
   85|         batch_size=32,
   86|     )
   87|     cfg = R25Config(
   88|         trainer=trainer,
   89|         n_seeds=args.n_seeds,
   90|         synthetic=args.synthetic or not args.csv,
   91|         synthetic_n=args.synthetic_n,
   92|         synthetic_signal=args.signal,
   93|         csv_paths=args.csv or None,
   94|         out_dir=args.out_dir,
   95|         run_name=args.run_name,
   96|     )
   97| 
   98|     report = run_r25_kill_test(cfg)
   99|     path = write_r25_report(report, cfg.out_dir, cfg.run_name)
  100| 
  101|     print(f"R2.5 status: {report['status']}")
  102|     print(f"threshold_version: {report['threshold_version']}")
  103|     print(f"report: {path}")
  104|     for t in report["tests"]:
  105|         mark = "PASS" if t["pass"] else "FAIL"
  106|         print(f"  [{mark}] {t['id']}: {t.get('observed')}")
  107|     print(report.get("authority"))
  108|     if report["pass"]:
  109|         print("NEXT: R3 offline comparison authorized (research only).")
  110|         return 0
  111|     print("NEXT: investigate pipeline; do NOT run R3.")
  112|     return 2  # fail exit for CI/scripts
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.r25_kill_test:run_r25_kill_test  src/bitnet/r25_kill_test.py:225  `def run_r25_kill_test(cfg: Optional[R25Config] = None) -> Dict[str, Any]:`  - Execute full R2.5 suite. Returns report dict with overall_pass and per-test rows.
- bitnet.r25_kill_test:write_r25_report  src/bitnet/r25_kill_test.py:445  `def write_r25_report(report: Mapping[str, Any], out_dir: str | Path, run_name: Optional[str] = None) -> Path:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.contract_c_trainer.TrainerConfig, bitnet.r25_kill_test.R25Config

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


============================== PACKET D-0383 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0383 (tier D) - root scripts.research.bnbusdt_analyze_report:safe_int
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): safe_int -> median_feature [i] -> median -> discriminator_score [i] -> avg_feature -> safe_float -> mean
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.bnbusdt_analyze_report:median  (scripts/research/bnbusdt_analyze_report.py:47-55)
   47| def median(lst):
   48|     sorted_lst = sorted(lst)
   49|     l = len(sorted_lst)
   50|     if l == 0:
   51|         return 0.0
   52|     if l % 2 == 1:
   53|         return sorted_lst[l // 2]
   54|     else:
   55|         return (sorted_lst[l // 2 - 1] + sorted_lst[l // 2]) / 2
TRIVIAL (omitted, <= 4 lines): safe_int, median_feature, discriminator_score, avg_feature, safe_float, mean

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


============================== PACKET D-0401 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0401 (tier D) - root scripts.research.build_trace_corpus:_init_worker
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _init_worker -> _fw_worker [i] -> _future -> _FWBar.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_trace_corpus:_init_worker  (scripts/research/build_trace_corpus.py:114-121)
  114| def _init_worker(guarded: str, instrument: str, mf: int, ttl, tm: float, em: str) -> None:
  115|     from runtime.backtest_v2 import CandleLoader
  116|     cs = list(CandleLoader(guarded, instrument).stream())
  117|     _W["hi"] = [c.high for c in cs]
  118|     _W["lo"] = [c.low for c in cs]
  119|     _W["cl"] = [c.close for c in cs]
  120|     _W["n"] = len(cs)
  121|     _W.update(mf=mf, ttl=ttl, tm=tm, em=em)

### scripts.research.build_trace_corpus:_fw_worker  (scripts/research/build_trace_corpus.py:136-149)
  136| def _fw_worker(sig_kind):
  137|     from research.measurement.forward_walk import forward_walk, forward_walk_oco
  138|     sig, kind = sig_kind
  139|     ei = sig.entry_index
  140|     if kind == "oco":
  141|         fut = _future(ei + 1, ei + 1 + _W["mf"] + _W["ttl"])
  142|         if not fut:
  143|             return None
  144|         return forward_walk_oco(sig, fut, max_forward=_W["mf"], entry_ttl=_W["ttl"],
  145|                                 trail_mult=_W["tm"], exit_model=_W["em"])
  146|     fut = _future(ei + 1, ei + 1 + _W["mf"])
  147|     if not fut:
  148|         return None
  149|     return forward_walk(sig, fut, max_forward=_W["mf"], trail_mult=_W["tm"], exit_model=_W["em"])
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.measurement.forward_walk:forward_walk_oco  src/research/measurement/forward_walk.py:241  `def forward_walk_oco(`  - Both-sided stop-entry straddle (OCO) walk — Program 9's non-directional consumer.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): _future, _FWBar.__init__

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


============================== PACKET D-0403 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0403 (tier D) - root scripts.research.build_zone_census:main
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
### scripts.research.build_zone_census:main  (scripts/research/build_zone_census.py:13-59)
   13| def main() -> int:
   14|     ap = argparse.ArgumentParser(description="Zone geometry census over OHLCV corpus")
   15|     ap.add_argument(
   16|         "--csv",
   17|         default="data/mt5/XAUUSD_M15.csv",
   18|         help="OHLCV CSV (default: Phase-1 XAUUSD M15)",
   19|     )
   20|     ap.add_argument("--instrument", default="XAUUSD")
   21|     ap.add_argument(
   22|         "--out-dir",
   23|         default="results/zone_maps",
   24|         help="Output directory for census JSON/MD",
   25|     )
   26|     ap.add_argument("--stem", default="xauusd_phase1_zone_census")
   27|     ap.add_argument(
   28|         "--guard-xauusd",
   29|         action="store_true",
   30|         default=True,
   31|         help="Fail-closed Phase-1 XAUUSD path guard (default on)",
   32|     )
   33|     ap.add_argument("--no-guard-xauusd", action="store_true")
   34|     args = ap.parse_args()
   35| 
   36|     csv_path = args.csv
   37|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   38|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   39| 
   40|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   41| 
   42|     from research.zone_mapping.build_corpus_zone_map import (
   43|         map_corpus_frame,
   44|         write_census_artifacts,
   45|     )
   46| 
   47|     print(f"Mapping corpus {csv_path} …", flush=True)
   48|     _records, census = map_corpus_frame(csv_path, instrument=args.instrument)
   49|     paths = write_census_artifacts(census, args.out_dir, stem=args.stem)
   50|     print(f"n_bars={census['n_bars']} passed_pct={census['passed_threshold_pct']:.2f}")
   51|     for z, row in (census.get("per_zone") or {}).items():
   52|         print(
   53|             f"  {z}: n={row['n_bars']} cov={row['coverage_pct']:.2f}% "
   54|             f"mean_score={row['mean_cluster_score']} mean_dwell={row['mean_dwell_length']}"
   55|         )
   56|     print(f"wrote {paths['json']}")
   57|     if "md" in paths:
   58|         print(f"wrote {paths['md']}")
   59|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.build_corpus_zone_map:map_corpus_frame  src/research/zone_mapping/build_corpus_zone_map.py:45  `def map_corpus_frame(`  - FeaturePipeline → map every finalized bar → census.
- research.zone_mapping.build_corpus_zone_map:write_census_artifacts  src/research/zone_mapping/build_corpus_zone_map.py:112  `def write_census_artifacts(`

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


============================== PACKET D-0407 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0407 (tier D) - root scripts.research.crt_occupancy_feeder_smoke:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_occupancy_feeder_smoke:main  (scripts/research/crt_occupancy_feeder_smoke.py:51-95)
   51| def main() -> int:
   52|     args = _parse_args()
   53|     logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
   54|     log = logging.getLogger("crt_occupancy_feeder_smoke")
   55| 
   56|     result = run_crt_occupancy_feeder(
   57|         out_dir=Path(args.out_dir),
   58|         limit=int(args.limit),
   59|         csv=args.csv,
   60|         instrument=args.instrument,
   61|         version=args.version,
   62|         source="dual_write_smoke",
   63|         verify=True,
   64|     )
   65|     verify = result.get("verify") or {}
   66|     log.info("Wrote %s (%d events)", result["events_path"], result["n_events"])
   67|     log.info("META %s", result["meta_path"])
   68|     log.info(
   69|         "VERIFY %s | stateish=%s | parseable=%s | track_ok=%s",
   70|         result.get("verify_path"),
   71|         verify.get("n_stateish"),
   72|         verify.get("chart_overlay_parseable"),
   73|         verify.get("track_from_events_ok"),
   74|     )
   75|     print(
   76|         json.dumps(
   77|             {
   78|                 "ok": True,
   79|                 "out_dir": result["out_dir"],
   80|                 **{
   81|                     k: verify[k]
   82|                     for k in (
   83|                         "n_events_total",
   84|                         "n_stateish",
   85|                         "sample_state_names",
   86|                         "chart_overlay_parseable",
   87|                         "track_from_events_ok",
   88|                     )
   89|                     if k in verify
   90|                 },
   91|             },
   92|             indent=2,
   93|         )
   94|     )
   95|     return 0

### scripts.research.crt_occupancy_feeder_smoke:_parse_args  (scripts/research/crt_occupancy_feeder_smoke.py:36-48)
   36| def _parse_args() -> argparse.Namespace:
   37|     ap = argparse.ArgumentParser(description="REM-CRT-02 CRT occupancy feeder smoke")
   38|     ap.add_argument("--limit", type=int, default=3000, help="Max candles to stream (smoke)")
   39|     ap.add_argument(
   40|         "--out-dir",
   41|         type=str,
   42|         default="results/live_crt_occupancy_smoke_20260916",
   43|         help="Output directory for events + meta + verify",
   44|     )
   45|     ap.add_argument("--csv", type=str, default=CSV_DEFAULT)
   46|     ap.add_argument("--instrument", type=str, default=INSTRUMENT_DEFAULT)
   47|     ap.add_argument("--version", type=str, default=VERSION_DEFAULT)
   48|     return ap.parse_args()

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
run_crt_occupancy_feeder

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


============================== PACKET D-0414 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0414 (tier D) - root scripts.research.crt_range_rebuild_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_bar -> build_report [i]
- Called from: scripts.research.crt_range_rebuild_probe:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_range_rebuild_probe:classify_bar  (scripts/research/crt_range_rebuild_probe.py:400-446)
  400| def classify_bar(
  401|     eng_state: str,
  402|     res_state: str,
  403|     eng_sig: int,
  404|     res_sig: int,
  405|     range_match: bool,
  406|     eng_ready: bool,
  407|     res_ready: bool,
  408| ) -> str:
  409|     """Label residual mechanism for SWEEP-related disagreement."""
  410|     if eng_state == res_state:
  411|         if eng_state == "SWEEP":
  412|             return "AGREE_SWEEP"
  413|         return "AGREE_OTHER"
  414| 
  415|     # SWEEP cell residuals
  416|     if eng_state == "SWEEP" and res_state == "RANGE":
  417|         if not res_ready:
  418|             return "E_SWEEP_R_RANGE__resolver_range_not_ready"
  419|         if not eng_ready:
  420|             return "E_SWEEP_R_RANGE__engine_range_not_ready"
  421|         if not range_match:
  422|             return "E_SWEEP_R_RANGE__range_ref_diverge"
  423|         if eng_sig != 0 and res_sig == 0:
  424|             return "E_SWEEP_R_RANGE__signal_diverge_same_refs"  # should be rare if refs match
  425|         if eng_sig == 0 and res_sig == 0:
  426|             return "E_SWEEP_R_RANGE__sticky_or_lifecycle"  # engine holding SWEEP, no founding sig
  427|         if eng_sig != 0 and res_sig != 0:
  428|             return "E_SWEEP_R_RANGE__both_signal_but_state_miss"  # funnel/transition
  429|         return "E_SWEEP_R_RANGE__other"
  430| 
  431|     if eng_state == "RANGE" and res_state == "SWEEP":
  432|         if not res_ready:
  433|             return "E_RANGE_R_SWEEP__resolver_range_not_ready"
  434|         if not range_match and eng_ready:
  435|             return "E_RANGE_R_SWEEP__range_ref_diverge"
  436|         if res_sig != 0 and eng_sig == 0:
  437|             return "E_RANGE_R_SWEEP__resolver_fp_signal"
  438|         if res_sig != 0 and eng_sig != 0:
  439|             return "E_RANGE_R_SWEEP__both_signal_engine_not_in_sweep"  # engine in different state machine path
  440|         if res_sig == 0:
  441|             return "E_RANGE_R_SWEEP__sticky_resolver"
  442|         return "E_RANGE_R_SWEEP__other"
  443| 
  444|     if eng_state == "SWEEP" or res_state == "SWEEP":
  445|         return f"SWEEP_MIXED__eng_{eng_state}__res_{res_state}"
  446|     return "NON_SWEEP_MISMATCH"

### scripts.research.crt_range_rebuild_probe:build_report  (scripts/research/crt_range_rebuild_probe.py:449-629)
  449| def build_report(
  450|     diags: list[BarDiag],
  451|     eng_meta: dict,
  452|     res_meta: dict,
  453|     *,
  454|     ohlcv: str,
  455|     events: str,
  456| ) -> tuple[str, dict]:
  457|     total = len(diags)
  458|     agree = sum(1 for d in diags if d.engine_state == d.resolver_state)
  459|     range_ready_both = sum(1 for d in diags if d.eng_ready and d.res_ready)
  460|     range_match_n = sum(1 for d in diags if d.range_match)
  461|     class_counts = Counter(d.class_tag for d in diags)
  462| 
  463|     # SWEEP residual focus
  464|     e_s_r_r = [d for d in diags if d.engine_state == "SWEEP" and d.resolver_state == "RANGE"]
  465|     e_r_r_s = [d for d in diags if d.engine_state == "RANGE" and d.resolver_state == "SWEEP"]
  466| 
  467|     # Range ref error stats where both ready
  468|     both = [d for d in diags if d.eng_ready and d.res_ready]
  469|     if both:
  470|         dh = [abs(d.eng_h - d.res_h) for d in both]
  471|         dl = [abs(d.eng_l - d.res_l) for d in both]
  472|         import statistics as st
  473| 
  474|         ref_stats = {
  475|             "n_both_ready": len(both),
  476|             "frac_exact_match": sum(1 for d in both if d.range_match) / len(both),
  477|             "mean_abs_dh": st.mean(dh),
  478|             "mean_abs_dl": st.mean(dl),
  479|             "median_abs_dh": st.median(dh),
  480|             "median_abs_dl": st.median(dl),
  481|             "p90_abs_dh": sorted(dh)[int(0.9 * len(dh)) - 1] if dh else 0,
  482|             "p90_abs_dl": sorted(dl)[int(0.9 * len(dl)) - 1] if dl else 0,
  483|         }
  484|     else:
  485|         ref_stats = {}
  486| 
  487|     lines: list[str] = []
  488|     a = lines.append
  489|     a("# CRT Range-Rebuild Edge Probe (OBSERVATION_ONLY)")
  490|     a("")
  491|     a(f"> Generated: {__import__('datetime').datetime.now().isoformat()}")
  492|     a(">")
  493|     a("> **Authority:** research only. No production behavior change.")
  494|     a("> Purpose: classify residual SWEEP↔RANGE cells after B1 as range-ref")
  495|     a("> divergence vs sticky/lifecycle vs false-positive signal.")
  496|     a("")
  497|     a("## Inputs")
  498|     a("")
  499|     a(f"| Field | Value |")
  500|     a(f"|-------|-------|")
  501|     a(f"| OHLCV | `{ohlcv}` |")
  502|     a(f"| Events | `{events}` |")
  503|     a(f"| Aligned bars | **{total:,}** |")
  504|     a(f"| Sweep geometry | `{res_meta.get('sweep_geometry')}` |")
  505|     a(f"| range_atr_period | `{res_meta.get('range_atr_period')}` |")
  506|     a("")
  507|     a("## Agreement (aligned slice)")
  508|     a("")
  509|     a(f"- Exact state match: **{agree:,} / {total:,} ({100*agree/total:.2f}%)**")
  510|     a(f"- Both ranges ready: **{range_ready_both:,}**")
  511|     a(f"- Range refs match (both ready + eps): **{range_match_n:,}** "
  512|       f"({100*range_match_n/range_ready_both:.2f}% of both-ready)" if range_ready_both else "- Range refs match: n/a")
  513|     a("")
  514|     a("## Active-range reference error (both ready)")
  515|     a("")
  516|     if ref_stats:
  517|         a(f"| Stat | Value |")
  518|         a(f"|------|------:|")
  519|         for k, v in ref_stats.items():
  520|             if isinstance(v, float):
  521|                 a(f"| {k} | {v:.6g} |")
  522|             else:
  523|                 a(f"| {k} | {v} |")
  524|     else:
  525|         a("_No bars with both ranges ready._")
  526|     a("")
  527|     a("## SWEEP residual classification")
  528|     a("")
  529|     a(f"- Engine SWEEP → Resolver RANGE: **{len(e_s_r_r):,}**")
  530|     a(f"- Engine RANGE → Resolver SWEEP: **{len(e_r_r_s):,}**")
  531|     a("")
  532|     a("### Class histogram (all aligned bars)")
  533|     a("")
  534|     a("| Class | N | % |")
  535|     a("|-------|--:|--:|")
  536|     for tag, n in class_counts.most_common():
  537|         a(f"| `{tag}` | {n:,} | {100*n/total:.2f}% |")
  538|     a("")
  539|     a("### Interpretation guide")
  540|     a("")
  541|     a("| Class prefix | Meaning | Next lever |")
  542|     a("|--------------|---------|------------|")
  543|     a("| `range_ref_diverge` | h_ref/l_ref disagree | rebuild window / seed timing / protect-state carry |")
  544|     a("| `sticky_or_lifecycle` | engine holds SWEEP without founding sig this bar | age/HTF exit parity |")
  545|     a("| `resolver_fp_signal` | resolver detects HTF sweep, engine not in SWEEP | engine already in other state / reset race |")
  546|     a("| `both_signal_engine_not_in_sweep` | geometry agrees, state machine disagrees | funnel / state legality |")
  547|     a("| `resolver_range_not_ready` | resolver missing active_range | seed_ohlc coverage |")
  548|     a("")
  549|     a("## Sample bars (first 25 of each residual cell)")
  550|     a("")
  551| 
  552|     def _sample_table(rows: list[BarDiag], title: str) -> None:
  553|         a(f"### {title}")
  554|         a("")
  555|         a("| idx | eng | res | class | eng_h | res_h | eng_l | res_l | eng_sig | res_sig | reset |")
  556|         a("|----:|-----|-----|-------|------:|------:|------:|------:|--------:|--------:|:-----:|")
  557|         for d in rows[:25]:
  558|             a(
  559|                 f"| {d.idx} | {d.engine_state} | {d.resolver_state} | `{d.class_tag}` | "
  560|                 f"{d.eng_h:.4f} | {d.res_h:.4f} | {d.eng_l:.4f} | {d.res_l:.4f} | "
  561|                 f"{d.eng_sweep_sig} | {d.res_sweep_sig} | {int(d.reset_this_bar)} |"
  562|             )
  563|         a("")
  564| 
  565|     _sample_table(e_s_r_r, "Engine SWEEP → Resolver RANGE")
  566|     _sample_table(e_r_r_s, "Engine RANGE → Resolver SWEEP")
  567| 
  568|     a("## Engine reconstruction meta")
  569|     a("")
  570|     a("```json")
  571|     a(json.dumps(eng_meta, indent=2))
  572|     a("```")
  573|     a("")
  574|     a("## Resolver meta")
  575|     a("")
  576|     a("```json")
  577|     a(json.dumps({k: v for k, v in res_meta.items() if k != "lifecycle_stats"}, indent=2, default=str))
  578|     a("```")
  579|     a("")
  580|     a("## Vision dual-geometry note")
  581|     a("")
  582|     a("If `range_ref_diverge` dominates residual SWEEP cells, Vision/ontology should")
  583|     a("register **two distinct sweep geometries** as separate nodes (HTF-range vs")
  584|     a("last-swing), not one overloaded `liquidity_sweep` state. If sticky/lifecycle")
  585|     a("dominates, the residual is state-machine memory, not geometry ontology.")
  586|     a("")
  587| 
  588|     payload = {
  589|         "authority": "research_only",
  590|         "observation_only": True,
  591|         "total": total,
  592|         "agreement": agree,
  593|         "agreement_rate": agree / total if total else 0.0,
  594|         "class_counts": dict(class_counts),
  595|         "ref_stats": ref_stats,
  596|         "e_sweep_r_range": len(e_s_r_r),
  597|         "e_range_r_sweep": len(e_r_r_s),
  598|         "eng_meta": eng_meta,
  599|         "res_meta": res_meta,
  600|         "samples": {
  601|             "e_sweep_r_range": [
  602|                 {
  603|                     "idx": d.idx,
  604|                     "class": d.class_tag,
  605|                     "eng_h": d.eng_h,
  606|                     "res_h": d.res_h,
  607|                     "eng_l": d.eng_l,
  608|                     "res_l": d.res_l,
  609|                     "eng_sig": d.eng_sweep_sig,
  610|                     "res_sig": d.res_sweep_sig,
  611|                 }
  612|                 for d in e_s_r_r[:100]
  613|             ],
  614|             "e_range_r_sweep": [
  615|                 {
  616|                     "idx": d.idx,
  617|                     "class": d.class_tag,
  618|                     "eng_h": d.eng_h,
  619|                     "res_h": d.res_h,
  620|                     "eng_l": d.eng_l,
  621|                     "res_l": d.res_l,
  622|                     "eng_sig": d.eng_sweep_sig,
  623|                     "res_sig": d.res_sweep_sig,
  624|                 }
  625|                 for d in e_r_r_s[:100]
  626|             ],
  627|         },
  628|     }
  629|     return "\n".join(lines) + "\n", payload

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


============================== PACKET D-0422 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0422 (tier D) - root scripts.research.crt_variant_surface:VariantInput.__post_init__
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): VariantInput.__post_init__ -> VariantStream.identity_key [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_variant_surface:VariantInput.__post_init__  (scripts/research/crt_variant_surface.py:70-77)
   70|     def __post_init__(self) -> None:
   71|         if not self.variant_id.strip():
   72|             raise ValueError("variant_id must be non-empty")
   73|         if not self.rationale.strip():
   74|             raise ValueError(
   75|                 "variant {0!r}: rationale must state what the comparison tests "
   76|                 "(duplicate-vs-variant rule)".format(self.variant_id)
   77|             )
TRIVIAL (omitted, <= 4 lines): VariantStream.identity_key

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


============================== PACKET D-0423 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0423 (tier D) - root scripts.research.crt_variant_surface:build_surface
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_surface -> run_variant -> _load_sibling -> align -> build_mismatch_context -> attribute_causes -> per_state_per_cause -> pairwise_stream_identity
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_variant_surface:build_surface  (scripts/research/crt_variant_surface.py:285-332)
  285| def build_surface(
  286|     engine_ctx,
  287|     variants: Sequence[VariantInput],
  288|     *,
  289|     ctx=None,
  290|     **run_kwargs,
  291| ) -> dict[str, Any]:
  292|     """Run every variant against one engine context and assemble the surface.
  293| 
  294|     ``ctx=None`` (the default) builds a PER-STREAM context, because the
  295|     classifier's power gate reads that stream's own marginals. An explicit ctx
  296|     is applied to every stream unchanged -- use it only when you deliberately
  297|     want one fixed frame of reference.
  298|     """
  299|     seen: set[str] = set()
  300|     for v in variants:
  301|         if v.variant_id in seen:
  302|             raise ValueError("duplicate variant_id {0!r}".format(v.variant_id))
  303|         seen.add(v.variant_id)
  304| 
  305|     streams = [run_variant(engine_ctx, v, **run_kwargs) for v in variants]
  306| 
  307|     per_variant: dict[str, Any] = {}
  308|     for s in streams:
  309|         stream_ctx = ctx if ctx is not None else build_mismatch_context(s)
  310|         causes = attribute_causes(s, stream_ctx)
  311|         per_variant[s.variant_id] = {
  312|             "agreement": s.agreement,
  313|             "total": s.total,
  314|             "per_state_per_cause": {
  315|                 k: dict(v) for k, v in per_state_per_cause(s, causes).items()
  316|             },
  317|             "cell_causes": {
  318|                 "{0}->{1}".format(e, r): c.code for (e, r), c in causes.items()
  319|             },
  320|             "meta": dict(s.meta),
  321|         }
  322| 
  323|     return {
  324|         "anchor": "CRT_ENGINE",         # cause attribution is always vs the engine
  325|         "canonical_variant": None,      # zero by design during the wiring phase
  326|         "variants": per_variant,
  327|         "pairwise_stream_identity": {
  328|             "{0}|{1}".format(a, b): v
  329|             for (a, b), v in pairwise_stream_identity(streams).items()
  330|         },
  331|         "_streams": streams,            # in-memory only; not serialised
  332|     }

### scripts.research.crt_variant_surface:run_variant  (scripts/research/crt_variant_surface.py:212-282)
  212| def run_variant(
  213|     engine_ctx,
  214|     variant: VariantInput,
  215|     *,
  216|     engine_mode: str = "exit",
  217|     injection: str = "none",
  218|     htf_mode: str = "engine",
  219|     instrument: str = "XAUUSD",
  220|     enriched: Optional[Any] = None,
  221|     fp_cfg: Optional[dict] = None,
  222| ) -> VariantStream:
  223|     """Produce one labelled stream against the FIXED engine context.
  224| 
  225|     ``injection="none"`` is the only mode that answers "can the resolver
  226|     reproduce the engine from configuration alone"; the others are
  227|     oracle-assisted diagnostics. Defaulted here so a surface run cannot silently
  228|     be oracle-fed.
  229|     """
  230|     cm = _load_sibling("crt_state_confusion_matrix")
  231| 
  232|     # ONE pipeline run per variant. `run_once` would recompute the resolver
  233|     # timeline internally, so calling it as well would double the cost of the
  234|     # most expensive step (a full FeaturePipeline pass over the corpus).
  235|     reset_map, state_to_map = cm._injection_maps_for_mode(
  236|         injection, engine_ctx.engine_reset_by_idx, engine_ctx.engine_state_to_by_idx
  237|     )
  238|     res_states, source_indices, meta = cm.build_resolver_timeline(
  239|         engine_ctx.ohlcv_path,
  240|         variant.config_path,
  241|         htf_mode=htf_mode,
  242|         instrument=instrument,
  243|         engine_reset_by_idx=reset_map,
  244|         engine_state_to_by_idx=state_to_map,
  245|         enriched=enriched,
  246|         fp_cfg=fp_cfg,
  247|     )
  248|     meta = dict(meta, injection=injection)
  249|     engine_states = (
  250|         engine_ctx.timeline.enter_states if engine_mode == "enter"
  251|         else engine_ctx.timeline.exit_states
  252|     )
  253|     report = cm.build_confusion(
  254|         engine_states,
  255|         res_states,
  256|         source_indices,
  257|         engine_mode=engine_mode,
  258|         reference=engine_ctx.reference,
  259|         engine_events=engine_ctx.events,
  260|         max_episodes=10 ** 9,   # a TRUE total, never capped by the CLI default
  261|     )
  262|     idx, eng, res = align(engine_states, res_states, source_indices)
  263|     agreement = sum(1 for e, r in zip(eng, res) if e == r)
  264| 
  265|     # Self-check: our alignment must reproduce build_confusion's integers exactly.
  266|     if (agreement, len(eng)) != (report.agreement, report.total):
  267|         raise AssertionError(
  268|             "variant {0!r}: surface alignment ({1}/{2}) disagrees with "
  269|             "build_confusion ({3}/{4}) -- the two alignment paths have drifted".format(
  270|                 variant.variant_id, agreement, len(eng), report.agreement, report.total
  271|             )
  272|         )
  273| 
  274|     return VariantStream(
  275|         variant_id=variant.variant_id,
  276|         bar_indices=tuple(idx),
  277|         states=tuple(res),
  278|         engine_states=tuple(eng),
  279|         agreement=agreement,
  280|         total=len(eng),
  281|         meta=dict(meta, links=sorted(variant.links), rationale=variant.rationale),
  282|     )

### scripts.research.crt_variant_surface:align  (scripts/research/crt_variant_surface.py:98-117)
   98| def align(
   99|     engine_states: Sequence[str],
  100|     resolver_states: Sequence[str],
  101|     source_indices: Sequence[int],
  102| ) -> tuple[list[int], list[str], list[str]]:
  103|     """Align resolver bars onto the engine timeline.
  104| 
  105|     Mirrors crt_state_confusion_matrix.build_confusion's alignment exactly.
  106|     ``run_variant`` asserts the agreement integer derived here equals the one
  107|     build_confusion reports, so the two cannot silently drift apart.
  108|     """
  109|     idx: list[int] = []
  110|     eng: list[str] = []
  111|     res: list[str] = []
  112|     for res_i, src_i in enumerate(source_indices):
  113|         if 0 <= src_i < len(engine_states):
  114|             idx.append(src_i)
  115|             eng.append(engine_states[src_i])
  116|             res.append(resolver_states[res_i])
  117|     return idx, eng, res

### scripts.research.crt_variant_surface:build_mismatch_context  (scripts/research/crt_variant_surface.py:120-150)
  120| def build_mismatch_context(stream: VariantStream, **overrides):
  121|     """Build the classifier context for ONE stream.
  122| 
  123|     ``state_marginals`` is per-stream by construction: it is (engine_n,
  124|     resolver_n, true_positive_n) for this variant's own output. Passing an empty
  125|     context instead makes the classifier's power gate fire on every cell, so
  126|     everything returns INSUFFICIENT and the surface reports no causes at all --
  127|     a silently vacuous result that looks like a clean run.
  128| 
  129|     The two structural constant sets are REUSED from crt_parity_report (the
  130|     definition of record for the F-069 program) rather than restated here; a
  131|     second copy would be a duplicate that could drift.
  132|     """
  133|     cpc = _load_sibling("crt_parity_classifier")
  134|     rep = _load_sibling("crt_parity_report")
  135| 
  136|     eng_n = Counter(stream.engine_states)
  137|     res_n = Counter(stream.states)
  138|     tp_n = Counter(e for e, r in zip(stream.engine_states, stream.states) if e == r)
  139|     marginals = {
  140|         s: (eng_n.get(s, 0), res_n.get(s, 0), tp_n.get(s, 0))
  141|         for s in sorted(set(eng_n) | set(res_n))
  142|     }
  143| 
  144|     kwargs = {
  145|         "state_marginals": marginals,
  146|         "engine_only_threshold_names": rep.ENGINE_ONLY_THRESHOLD_NAMES,
  147|         "known_geometry_divergent_pairs": rep.KNOWN_GEOMETRY_DIVERGENT_PAIRS,
  148|     }
  149|     kwargs.update(overrides)
  150|     return cpc.MismatchContext(**kwargs)

### scripts.research.crt_variant_surface:attribute_causes  (scripts/research/crt_variant_surface.py:153-162)
  153| def attribute_causes(stream: VariantStream, ctx) -> dict[tuple[str, str], Any]:
  154|     """Classify each distinct (engine_state, resolver_state) MISMATCH cell once.
  155| 
  156|     Engine-anchored by construction. Returns cell -> Classification. A bar's
  157|     cause is its cell's cause, so a 47k-bar frame costs one classification per
  158|     distinct cell rather than one per bar.
  159|     """
  160|     cpc = _load_sibling("crt_parity_classifier")
  161|     cells = {(e, r) for e, r in zip(stream.engine_states, stream.states) if e != r}
  162|     return {(e, r): cpc.classify_mismatch(e, r, {}, ctx) for e, r in sorted(cells)}

### scripts.research.crt_variant_surface:per_state_per_cause  (scripts/research/crt_variant_surface.py:165-178)
  165| def per_state_per_cause(
  166|     stream: VariantStream, causes: Mapping[tuple[str, str], Any]
  167| ) -> dict[str, Counter]:
  168|     """engine_state -> Counter(cause_code -> n_bars).
  169| 
  170|     The per-state, per-cause attribution that replaces a headline scalar.
  171|     """
  172|     out: dict[str, Counter] = {}
  173|     for e, r in zip(stream.engine_states, stream.states):
  174|         if e == r:
  175|             continue
  176|         c = causes.get((e, r))
  177|         out.setdefault(e, Counter())[c.code if c else "D-UNKNOWN"] += 1
  178|     return out

### scripts.research.crt_variant_surface:pairwise_stream_identity  (scripts/research/crt_variant_surface.py:181-208)
  181| def pairwise_stream_identity(
  182|     streams: Sequence[VariantStream],
  183| ) -> dict[tuple[str, str], dict[str, Any]]:
  184|     """Variant-vs-variant STREAM IDENTITY ONLY -- no cause attribution.
  185| 
  186|     ``identical`` is the inert-link criterion (bit-identical => the link changed
  187|     nothing => dead code => revert). ``n_differing_bars`` is reported alongside
  188|     so "same agreement rate, different bars" (two genuinely different models) is
  189|     distinguishable from "same agreement rate, same bars" (one is inert).
  190|     """
  191|     out: dict[tuple[str, str], dict[str, Any]] = {}
  192|     for i, a in enumerate(streams):
  193|         for b in streams[i + 1:]:
  194|             if a.bar_indices != b.bar_indices:
  195|                 out[(a.variant_id, b.variant_id)] = {
  196|                     "identical": False,
  197|                     "comparable": False,
  198|                     "reason": "different aligned bar sets -- not comparable bar-for-bar",
  199|                 }
  200|                 continue
  201|             diff = sum(1 for x, y in zip(a.states, b.states) if x != y)
  202|             out[(a.variant_id, b.variant_id)] = {
  203|                 "identical": diff == 0,
  204|                 "comparable": True,
  205|                 "n_differing_bars": diff,
  206|                 "same_agreement_rate": a.agreement == b.agreement,
  207|             }
  208|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load_sibling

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


============================== PACKET D-0439 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0439 (tier D) - root scripts.research.execution_planner_replay:_vanilla_levels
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _vanilla_levels -> _reason_hist -> compute_by_reject_reason_walk [i]
- Called from: scripts.research.execution_planner_replay:_walk_cell_block, scripts.research.execution_planner_replay:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.execution_planner_replay:_vanilla_levels  (scripts/research/execution_planner_replay.py:163-169)
  163| def _vanilla_levels(r: dict) -> tuple[float, float, float]:
  164|     """Vanilla fixed SL/TP: sl = 1*ATR, tp = 2*ATR (opportunity_scanner definition)."""
  165|     d = r["direction"]
  166|     risk = VANILLA_SL_ATR * r["atr"]
  167|     sl = r["entry"] - d * risk
  168|     tp = r["entry"] + d * VANILLA_TP_ATR * r["atr"]
  169|     return sl, tp, tp  # single TP -> tp1 == tp2

### scripts.research.execution_planner_replay:_reason_hist  (scripts/research/execution_planner_replay.py:357-362)
  357| def _reason_hist(rows: list[dict], field: str) -> dict[str, int]:
  358|     out: dict[str, int] = {}
  359|     for r in rows:
  360|         k = r[field]
  361|         out[k] = out.get(k, 0) + 1
  362|     return out

### scripts.research.execution_planner_replay:compute_by_reject_reason_walk  (scripts/research/execution_planner_replay.py:746-772)
  746| def compute_by_reject_reason_walk(
  747|     replay: list[dict], candle_idx: dict, candles: list[dict], max_candles: int,
  748| ) -> dict:
  749|     """Same buckets as compute_by_reject_reason, but simulated under SEM-017 multi_tp_walk."""
  750|     buckets: dict[str, list[dict]] = {}
  751|     for r in replay:
  752|         key = "ACCEPTED" if r["accepted"] else (r.get("reject_reason") or "UNKNOWN")
  753|         buckets.setdefault(key, []).append(r)
  754| 
  755|     out: dict[str, dict] = {}
  756|     for reason, records in buckets.items():
  757|         _, walk_rows, _, _, skipped = _simulate_cell_pair(
  758|             records, _structure_levels, candle_idx, candles, max_candles)
  759|         agg = _aggregate_variant_results(walk_rows)
  760|         out[reason] = {
  761|             "total_trades":   agg["total_trades"],
  762|             "win_rate":       agg["win_rate"],
  763|             "expectancy_rr":  agg["expectancy_rr"],
  764|             "avg_realized_rr": agg["avg_realized_rr"],
  765|             "tp1_rate":       agg["tp1_rate"],
  766|             "tp2_rate":       agg["tp2_rate"],
  767|             "sl_rate":        agg["sl_rate"],
  768|             "timeout_rate":   agg["timeout_rate"],
  769|             "n_walk_skipped": len(skipped),
  770|             "walk_outcome_hist": _reason_hist(walk_rows, "walk_outcome"),
  771|         }
  772|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.execution_planner_replay:_simulate_cell_pair  scripts/research/execution_planner_replay.py:300  `def _simulate_cell_pair(records: list[dict], levels_fn, candle_idx: dict,`  - One population, one forward slice, BOTH arms; aligned by record key.
- analytics.sl_tp_comparator:_aggregate_variant_results  src/analytics/sl_tp_comparator.py:213  `def _aggregate_variant_results(results: list[dict]) -> dict[str, Any]:`  - Compute aggregate metrics from a list of simulate_exit() results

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


============================== PACKET D-0441 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0441 (tier D) - root scripts.research.execution_planner_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_by_reject_reason -> _structure_levels [i] -> _reason_counts [i] -> _walk_cell_block [i] -> _simulate_cell_pair -> _walk_future -> _walk_row -> _mean_rr
- Called from: scripts.research.execution_planner_replay:compute_by_reject_reason_walk, scripts.research.execution_planner_replay:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.execution_planner_replay:compute_by_reject_reason  (scripts/research/execution_planner_replay.py:713-743)
  713| def compute_by_reject_reason(
  714|     replay: list[dict], candle_idx: dict, candles: list[dict], max_candles: int,
  715| ) -> dict:
  716|     """Additive breakdown: forward-simulate EVERY RETEST candidate — accepted AND every
  717|     rejected reason — under the SAME structure SL/TP (_structure_levels, the real build_trade
  718|     formula). This is "force-approve every candidate" for the rejected buckets: each one is
  719|     walked forward exactly as if it had opened a real trade. Buckets are apples-to-apples with
  720|     each other and with the real executed trades (ACCEPTED bucket == cell B).
  721| 
  722|     Does not touch the existing A/B/C/D cells — those still lump all rejected candidates
  723|     together for the 2x2 attribution. This is a separate, finer-grained view."""
  724|     buckets: dict[str, list[dict]] = {}
  725|     for r in replay:
  726|         key = "ACCEPTED" if r["accepted"] else (r.get("reject_reason") or "UNKNOWN")
  727|         buckets.setdefault(key, []).append(r)
  728| 
  729|     out: dict[str, dict] = {}
  730|     for reason, records in buckets.items():
  731|         sim = _simulate_cell(records, _structure_levels, candle_idx, candles, max_candles)
  732|         agg = _aggregate_variant_results(sim)
  733|         out[reason] = {
  734|             "total_trades":   agg["total_trades"],
  735|             "win_rate":       agg["win_rate"],
  736|             "expectancy_rr":  agg["expectancy_rr"],
  737|             "avg_realized_rr": agg["avg_realized_rr"],
  738|             "tp1_rate":       agg["tp1_rate"],
  739|             "tp2_rate":       agg["tp2_rate"],
  740|             "sl_rate":        agg["sl_rate"],
  741|             "timeout_rate":   agg["timeout_rate"],
  742|         }
  743|     return out

### scripts.research.execution_planner_replay:_structure_levels  (scripts/research/execution_planner_replay.py:152-160)
  152| def _structure_levels(r: dict) -> tuple[float, float, float]:
  153|     """Faithful build_trade SL/TP: SL anchored to displacement-candle extreme."""
  154|     d = r["direction"]
  155|     sl = r["disp_low"] - r["sl_atr_buffer"] * r["atr"] if d == 1 \
  156|         else r["disp_high"] + r["sl_atr_buffer"] * r["atr"]
  157|     risk = abs(r["entry"] - sl)
  158|     tp1 = r["entry"] + d * r["tp1_mult"] * risk
  159|     tp2 = r["entry"] + d * r["tp2_mult"] * risk
  160|     return sl, tp1, tp2

### scripts.research.execution_planner_replay:_reason_counts  (scripts/research/execution_planner_replay.py:705-710)
  705| def _reason_counts(records: list[dict]) -> dict:
  706|     out: dict[str, int] = {}
  707|     for r in records:
  708|         k = r.get("reject_reason") or "none"
  709|         out[k] = out.get(k, 0) + 1
  710|     return out

### scripts.research.execution_planner_replay:_walk_cell_block  (scripts/research/execution_planner_replay.py:365-409)
  365| def _walk_cell_block(records: list[dict], levels_fn, candle_idx: dict, candles: list[dict],
  366|                      max_candles: int) -> tuple[dict, dict]:
  367|     """Both arms over one cell -> (report block, walk exp-dict entry).
  368| 
  369|     agg_walk uses the walk arm's full walked set so compute_attribution sees an
  370|     apples-to-apples 2x2. Paired subset means are reported alongside for audit.
  371|     """
  372|     old_rows = _simulate_cell(records, levels_fn, candle_idx, candles, max_candles)
  373|     pair_old, walk_rows, keys_old, keys_walk, skipped = _simulate_cell_pair(
  374|         records, levels_fn, candle_idx, candles, max_candles)
  375| 
  376|     agg_old = _aggregate_variant_results(old_rows)
  377|     agg_pair_old = _aggregate_variant_results(pair_old)
  378|     if agg_old != agg_pair_old:
  379|         raise SystemExit(
  380|             "HARNESS: the paired old arm diverged from _simulate_cell — the walk arm's "
  381|             "alignment is unproven, refusing to report a difference table"
  382|         )
  383| 
  384|     agg_walk = _aggregate_variant_results(walk_rows)
  385|     walk_keys = set(keys_walk)
  386|     paired = [k for k in keys_old if k in walk_keys]
  387|     old_by_key = {k: r for k, r in zip(keys_old, pair_old)}
  388|     walk_by_key = {k: r for k, r in zip(keys_walk, walk_rows)}
  389|     mean_old_paired = _mean_rr([old_by_key[k] for k in paired])
  390|     mean_walk_paired = _mean_rr([walk_by_key[k] for k in paired])
  391| 
  392|     block = {
  393|         "n_simulate_exit": len(old_rows),
  394|         "mean_rr_simulate_exit": _mean_rr(old_rows),
  395|         "agg_simulate_exit": agg_old,
  396|         "n_multi_tp_walk": len(walk_rows),
  397|         "mean_rr_multi_tp_walk": _mean_rr(walk_rows),
  398|         "agg_multi_tp_walk": agg_walk,
  399|         "n_paired": len(paired),
  400|         "mean_rr_simulate_exit_paired": mean_old_paired,
  401|         "mean_rr_multi_tp_walk_paired": mean_walk_paired,
  402|         "delta_paired": (round(mean_walk_paired - mean_old_paired, 4)
  403|                          if (mean_old_paired is not None and mean_walk_paired is not None) else None),
  404|         "n_walk_skipped": len(skipped),
  405|         "walk_skipped": skipped[:20],
  406|         "walk_outcome_hist": _reason_hist(walk_rows, "walk_outcome"),
  407|         "walk_exit_reason_hist": _reason_hist(walk_rows, "exit_reason"),
  408|     }
  409|     return block, {"agg": agg_walk, "walk_by_key": walk_by_key}

### scripts.research.execution_planner_replay:_simulate_cell_pair  (scripts/research/execution_planner_replay.py:300-350)
  300| def _simulate_cell_pair(records: list[dict], levels_fn, candle_idx: dict,
  301|                         candles: list[dict], max_candles: int,
  302|                         ) -> tuple[list[dict], list[dict], list[str], list[str], list[dict]]:
  303|     """One population, one forward slice, BOTH arms; aligned by record key.
  304| 
  305|     Arm 1 is inlined verbatim from _simulate_cell so the pairing cannot drift; caller asserts
  306|     the two produce identical aggregates. Returns (old, walk, keys_old, keys_walk, skipped).
  307|     """
  308|     old: list[dict] = []
  309|     walk: list[dict] = []
  310|     keys_old: list[str] = []
  311|     keys_walk: list[str] = []
  312|     skipped: list[dict] = []
  313|     for r in records:
  314|         key = _norm_ts(r["timestamp"])
  315|         i = candle_idx.get(key)
  316|         if i is None:
  317|             continue
  318|         forward = candles[i + 1: i + 1 + max_candles]
  319|         if not forward:
  320|             continue
  321|         sl, tp1, tp2 = levels_fn(r)
  322| 
  323|         # ---- ARM 1 — identical to _simulate_cell -------------------------------------
  324|         ex = simulate_exit(r["entry"], r["direction"], sl, tp1, tp2, forward, max_candles)
  325|         ex["sl_dist_atr"] = round(abs(r["entry"] - sl) / r["atr"], 4) if r["atr"] > 0 else 0.0
  326|         ex["entry"] = r["entry"]
  327|         old.append(ex)
  328|         keys_old.append(key)
  329| 
  330|         # ---- ARM 2 — SEM-017 two-target partial + trail ------------------------------
  331|         try:
  332|             outcome = multi_tp_walk(
  333|                 r["entry"],
  334|                 "long" if r["direction"] == 1 else "short",
  335|                 sl, tp1, tp2,
  336|                 _walk_future(forward, i),
  337|                 tie_break=WALK_TIE_BREAK,
  338|                 partial_fraction=WALK_PARTIAL_FRACTION,
  339|                 trail_fraction=WALK_TRAIL_FRACTION,
  340|                 runner_stop_pricing=WALK_RUNNER_STOP_PRICING,
  341|                 timeout_pricing=WALK_TIMEOUT_PRICING,
  342|                 max_forward=max_candles,
  343|                 entry_index=i,
  344|             )
  345|         except ValueError as exc:
  346|             skipped.append({"key": key, "reason": str(exc)})
  347|             continue
  348|         walk.append(_walk_row(outcome, r["entry"], sl, r["atr"], key))
  349|         keys_walk.append(key)
  350|     return old, walk, keys_old, keys_walk, skipped

### scripts.research.execution_planner_replay:_walk_future  (scripts/research/execution_planner_replay.py:270-280)
  270| def _walk_future(forward: list[dict], entry_i: int) -> list[_WalkBar]:
  271|     return [
  272|         _WalkBar(
  273|             high=float(c["high"]),
  274|             low=float(c["low"]),
  275|             close=float(c["close"]),
  276|             open=float(c.get("open", c["close"])),
  277|             index=entry_i + 1 + k,
  278|         )
  279|         for k, c in enumerate(forward)
  280|     ]

### scripts.research.execution_planner_replay:_walk_row  (scripts/research/execution_planner_replay.py:283-297)
  283| def _walk_row(outcome, entry: float, sl: float, atr: float, key: str) -> dict:
  284|     """Reshape one OracleOutcome into the dict shape _aggregate_variant_results consumes."""
  285|     return {
  286|         "realized_rr": outcome.rr_gross,
  287|         "candles_held": outcome.duration_candles,
  288|         "exit_reason": _WALK_REASON_MAP[outcome.outcome],
  289|         "sl_dist_atr": round(abs(entry - sl) / atr, 4) if atr > 0 else 0.0,
  290|         "entry": entry,
  291|         # un-collapsed diagnostics; ignored by the aggregator, kept for the mapping audit
  292|         "walk_outcome": outcome.outcome,
  293|         "reached_tp1": outcome.reached_tp1,
  294|         "bars_to_tp1": outcome.bars_to_tp1,
  295|         "gapped_stop": outcome.gapped_stop,
  296|         "_key": key,
  297|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.execution_planner_replay:_simulate_cell  scripts/research/execution_planner_replay.py:172  `def _simulate_cell(records: list[dict], levels_fn, candle_idx: dict, candles: list[dict],`  - Forward-simulate one population under one SL/TP method; return per-record result dicts.
- analytics.sl_tp_comparator:_aggregate_variant_results  src/analytics/sl_tp_comparator.py:213  `def _aggregate_variant_results(results: list[dict]) -> dict[str, Any]:`  - Compute aggregate metrics from a list of simulate_exit() results
- scripts.research.execution_planner_replay:_reason_hist  scripts/research/execution_planner_replay.py:357  `def _reason_hist(rows: list[dict], field: str) -> dict[str, int]:`
- scripts.research.execution_planner_replay:_norm_ts  scripts/research/execution_planner_replay.py:95  `def _norm_ts(s: str) -> str:`
- analytics.sl_tp_comparator:simulate_exit  src/analytics/sl_tp_comparator.py:150  `def simulate_exit(`  - Simulate trade exit by walking forward candles.
- research.oracle.multi_tp_walk:multi_tp_walk  src/research/oracle/multi_tp_walk.py:143  `def multi_tp_walk(`  - Walk `future` under the SEM-017 two-target partial-exit geometry.
TRIVIAL (omitted, <= 4 lines): _mean_rr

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


============================== PACKET D-0443 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0443 (tier D) - root scripts.research.feature_formula_coverage_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _paths_exist
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.feature_formula_coverage_report:main  (scripts/research/feature_formula_coverage_report.py:218-258)
  218| def main() -> int:
  219|     parser = argparse.ArgumentParser(description=__doc__)
  220|     parser.add_argument("--json", action="store_true", help="emit JSON only")
  221|     args = parser.parse_args()
  222| 
  223|     report = build_report()
  224|     if args.json:
  225|         print(json.dumps(report, indent=2))
  226|         return 0 if report["summary"]["gap_count"] == 0 else 1
  227| 
  228|     s = report["summary"]
  229|     print("=== Feature formula coverage report ===")
  230|     print(
  231|         f"total={s['total']}  covered={s['covered']}  "
  232|         f"deferred={s['deferred']}  gaps={s['gap_count']}"
  233|     )
  234|     print()
  235|     for row in report["features"]:
  236|         mark = {
  237|             "COVERED": "OK",
  238|             "DEFERRED": "DF",
  239|             "GAP": "!!",
  240|             "UNMAPPED": "??",
  241|         }[row["status"]]
  242|         tests = ",".join(row["tests"]) if row["tests"] else "-"
  243|         print(
  244|             f"[{mark}] {row['id']:8} {row['section']:22} {row['name']:28} "
  245|             f"lifecycle={row['lifecycle']:16} tests={tests}"
  246|         )
  247|         if row["note"]:
  248|             print(f"       note: {row['note']}")
  249| 
  250|     if s["gaps"]:
  251|         print()
  252|         print("GAPS (must map or defer explicitly):")
  253|         for g in s["gaps"]:
  254|             print(f"  - {g}")
  255|         return 1
  256|     print()
  257|     print("No coverage gaps.")
  258|     return 0

### scripts.research.feature_formula_coverage_report:build_report  (scripts/research/feature_formula_coverage_report.py:139-215)
  139| def build_report() -> dict[str, Any]:
  140|     ont = load_ontology()
  141|     rows: list[dict[str, Any]] = []
  142|     missing_lifecycle: list[str] = []
  143|     gaps: list[str] = []
  144|     covered = 0
  145|     deferred = 0
  146|     unmapped = 0
  147| 
  148|     for section in _SECTIONS:
  149|         if section not in ont:
  150|             raise KeyError(f"ontology missing required section {section!r}")
  151|         block = ont[section]
  152|         if not isinstance(block, dict):
  153|             raise TypeError(f"ontology section {section!r} must be a mapping")
  154| 
  155|         for name, spec in block.items():
  156|             if not isinstance(spec, dict):
  157|                 raise TypeError(f"{section}.{name} must be a mapping")
  158|             if "lifecycle" not in spec:
  159|                 missing_lifecycle.append(f"{section}.{name}")
  160|                 continue
  161|             if "id" not in spec:
  162|                 raise KeyError(f"{section}.{name}: missing id (no silent skip)")
  163| 
  164|             fid = spec["id"]
  165|             lifecycle = spec["lifecycle"]
  166|             status: str
  167|             tests: list[str] = []
  168|             note = ""
  169| 
  170|             if name in _DEFERRED:
  171|                 status = "DEFERRED"
  172|                 note = _DEFERRED[name]
  173|                 deferred += 1
  174|             elif name in _TEST_TARGETS:
  175|                 tests = _paths_exist(_TEST_TARGETS[name])
  176|                 if not tests:
  177|                     status = "GAP"
  178|                     note = f"expected targets missing on disk: {_TEST_TARGETS[name]}"
  179|                     gaps.append(f"{section}.{name}")
  180|                 else:
  181|                     status = "COVERED"
  182|                     covered += 1
  183|             else:
  184|                 status = "UNMAPPED"
  185|                 note = "no entry in _TEST_TARGETS or _DEFERRED"
  186|                 unmapped += 1
  187|                 gaps.append(f"{section}.{name}")
  188| 
  189|             rows.append(
  190|                 {
  191|                     "section": section,
  192|                     "name": name,
  193|                     "id": fid,
  194|                     "lifecycle": lifecycle,
  195|                     "status": status,
  196|                     "tests": tests,
  197|                     "note": note,
  198|                 }
  199|             )
  200| 
  201|     if missing_lifecycle:
  202|         raise KeyError(
  203|             "features missing required lifecycle (no silent default): "
  204|             + ", ".join(missing_lifecycle)
  205|         )
  206| 
  207|     summary = {
  208|         "total": len(rows),
  209|         "covered": covered,
  210|         "deferred": deferred,
  211|         "unmapped_or_gap": unmapped + len([g for g in gaps if g.split(".")[-1] not in _DEFERRED]),
  212|         "gap_count": len(gaps),
  213|         "gaps": gaps,
  214|     }
  215|     return {"summary": summary, "features": rows}

### scripts.research.feature_formula_coverage_report:_paths_exist  (scripts/research/feature_formula_coverage_report.py:131-136)
  131| def _paths_exist(rel_paths: list[str]) -> list[str]:
  132|     found = []
  133|     for rel in rel_paths:
  134|         if (ROOT / rel).is_file():
  135|             found.append(rel)
  136|     return found
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.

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


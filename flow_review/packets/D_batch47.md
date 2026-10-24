EPIC-86 TIER D batch 47 (wave D1): 6 flows, ~1125 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0466 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0466 (tier D) - root scripts.research.htf_objective_gate_shadow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_arm -> _run_scope -> _run_one_arm_subprocess -> _find_run_dir -> _attribute -> _load_jsonl -> _reason_bucket
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF

CODE (only these functions are under review; STUBS are context only)
### scripts.research.htf_objective_gate_shadow:main  (scripts/research/htf_objective_gate_shadow.py:285-344)
  285| def main(argv=None) -> int:
  286|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  287|     ap.add_argument("--_run-arm", action="store_true", help=argparse.SUPPRESS)
  288|     ap.add_argument("--version")
  289|     ap.add_argument("--csv")
  290|     ap.add_argument("--output")
  291|     ap.add_argument("--instrument", default="XAUUSD")
  292|     ap.add_argument("--one-month", action="store_true", default=False)
  293|     ap.add_argument("--scope", choices=["one_month", "two_year", "both"], default="both")
  294|     ap.add_argument("--off-version", default=OFF_VERSION_DEFAULT)
  295|     ap.add_argument("--on-version", default=ON_VERSION_DEFAULT)
  296|     ap.add_argument("--one-month-csv", default=ONE_MONTH_CSV)
  297|     ap.add_argument("--two-year-csv", default=TWO_YEAR_CSV)
  298|     ap.add_argument("--out", default="results/htf_objective_shadow")
  299|     ap.add_argument("--python-exe", default=str(_ROOT / "venv" / "Scripts" / "python.exe"))
  300|     args = ap.parse_args(argv)
  301| 
  302|     if args._run_arm:
  303|         if not (args.version and args.csv and args.output):
  304|             ap.error("--_run-arm requires --version, --csv, --output")
  305|         _run_arm(args.version, args.csv, args.output, args.instrument, args.one_month)
  306|         return 0
  307| 
  308|     out_root = Path(args.out)
  309|     out_root.mkdir(parents=True, exist_ok=True)
  310| 
  311|     scopes = ["one_month", "two_year"] if args.scope == "both" else [args.scope]
  312|     csv_by_scope = {"one_month": args.one_month_csv, "two_year": args.two_year_csv}
  313| 
  314|     results = {}
  315|     for scope in scopes:
  316|         results[scope] = _run_scope(
  317|             args.python_exe, scope, csv_by_scope[scope], args.off_version, args.on_version, out_root,
  318|         )
  319| 
  320|     report = {
  321|         "kind": "htf_objective_gate_shadow",
  322|         "label": "P-HTF-01",
  323|         "scope": "research-authority-only (CLAUDE.md sec6.5) — this script NEVER writes "
  324|                  "objective_gate.enabled to any production config; enabling the gate on "
  325|                  "ACTIVE_VERSION is a separate, human-approved governance act",
  326|         "note": "Entry sets are NOT nested: a gate reject calls reset_to_range on the ON arm, "
  327|                 "so ON is a divergent trajectory the moment the objective elif fires. Compare "
  328|                 "at ledger/book level (model_shadow_protocol.py precedent), not per-trade.",
  329|         "pre_registration": {
  330|             "one_month": "gate ordering (zone -> parent-bias elif -> objective elif -> else "
  331|                          "{session filter}) means Jul 20 17:00 is consumed by parent-bias "
  332|                          "before the objective elif is ever reached; Jul 15 22:30 has bias=NONE "
  333|                          "so the objective elif fires and its FILTER_REJECTED reason flips from "
  334|                          "off_session:OFF_SESSION to 'Against parent-timeframe objective (NONE)'. "
  335|                          "Predicted: 0 trades both arms, exactly 1 differing event line.",
  336|         },
  337|         "results": results,
  338|     }
  339|     out_path = out_root / "report.json"
  340|     out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
  341|     print(f"\n[OK] wrote {out_path}")
  342|     print("[SCOPE] No enable flag written. Enabling parent_crt.objective_gate on ACTIVE_VERSION "
  343|           "requires separate, human-approved promotion.")
  344|     return 0

### scripts.research.htf_objective_gate_shadow:_run_arm  (scripts/research/htf_objective_gate_shadow.py:75-111)
   75| def _run_arm(version: str, csv_path: str, output: str, instrument: str, one_month: bool) -> None:
   76|     # Patch PROD_VERSION on the production_config MODULE before backtest_v2
   77|     # does `from config_layer.production_config import PROD_VERSION` — that
   78|     # import statement binds the value at import time, so the patch must land
   79|     # first (same requirement documented at backtest_v2.py:3167-3175's own
   80|     # --config-override path, which patches the module attribute for the
   81|     # same reason, though only for logging there).
   82|     import config_layer.production_config as pc
   83|     pc.PROD_VERSION = version
   84| 
   85|     import runtime.backtest_v2 as bt
   86| 
   87|     if bt.PROD_VERSION != version:
   88|         raise RuntimeError(
   89|             f"PROD_VERSION patch did not take: backtest_v2.PROD_VERSION="
   90|             f"{bt.PROD_VERSION!r}, expected {version!r}. The import order in "
   91|             f"this function was changed — patch config_layer.production_config."
   92|             f"PROD_VERSION strictly before `import runtime.backtest_v2`."
   93|         )
   94| 
   95|     if one_month:
   96|         # Scope this process only. The Phase-1 XAUUSD guard
   97|         # (data_ingestion.xauusd_phase1_candidate.guard_xauusd_csv_path)
   98|         # rewrites any XAUUSD_M15* path to the 2-year frozen candidate —
   99|         # correct default behavior, identity-patched here (subprocess-local,
  100|         # production guard on disk is untouched) so the one-month scope can
  101|         # stream data/XAUUSD_M15.csv as-is, same technique the prior Grok
  102|         # session used for results/htfcrt_1month/run_20260816_005200_XAUUSD.
  103|         bt.guard_xauusd_csv_path = lambda fp, instrument="", **kw: str(fp)
  104| 
  105|     sys.argv = [
  106|         "backtest_v2.py",
  107|         "--csv", csv_path,
  108|         "--instrument", instrument,
  109|         "--output", output,
  110|     ]
  111|     bt.main()

### scripts.research.htf_objective_gate_shadow:_run_scope  (scripts/research/htf_objective_gate_shadow.py:256-282)
  256| def _run_scope(python_exe: str, scope: str, csv_path: str, off_version: str, on_version: str, out_root: Path) -> dict:
  257|     instrument = "XAUUSD"
  258|     one_month = scope == "one_month"
  259|     off_dir = _run_one_arm_subprocess(python_exe, off_version, csv_path, out_root / scope / "off", instrument, one_month)
  260|     on_dir = _run_one_arm_subprocess(python_exe, on_version, csv_path, out_root / scope / "on", instrument, one_month)
  261| 
  262|     off = _attribute(off_dir, instrument)
  263|     on = _attribute(on_dir, instrument)
  264|     diff = _event_line_diff(off.pop("_raw_events"), on.pop("_raw_events"))
  265|     verdict = _verdict(off, on, diff)
  266| 
  267|     result = {
  268|         "scope": scope,
  269|         "csv": csv_path,
  270|         "off_version": off_version,
  271|         "on_version": on_version,
  272|         "off": off,
  273|         "on": on,
  274|         "event_diff": diff,
  275|         "verdict": verdict,
  276|     }
  277|     print(
  278|         f"[{scope}] off_trades={off['approved_trades']} on_trades={on['approved_trades']} "
  279|         f"events_diff={diff['n_differing_lines']}/{diff['n_off']} | {verdict}",
  280|         flush=True,
  281|     )
  282|     return result

### scripts.research.htf_objective_gate_shadow:_run_one_arm_subprocess  (scripts/research/htf_objective_gate_shadow.py:125-147)
  125| def _run_one_arm_subprocess(
  126|     python_exe: str, version: str, csv_path: str, output: Path, instrument: str, one_month: bool,
  127| ) -> Path:
  128|     output.mkdir(parents=True, exist_ok=True)
  129|     cmd = [
  130|         python_exe, str(Path(__file__).resolve()),
  131|         "--_run-arm",
  132|         "--version", version,
  133|         "--csv", csv_path,
  134|         "--output", str(output),
  135|         "--instrument", instrument,
  136|     ]
  137|     if one_month:
  138|         cmd.append("--one-month")
  139|     print(f"[RUN] version={version} csv={csv_path} -> {output}", flush=True)
  140|     proc = subprocess.run(cmd, cwd=str(_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
  141|     if proc.returncode != 0:
  142|         raise RuntimeError(
  143|             f"Arm failed (version={version}, csv={csv_path}, rc={proc.returncode}).\n"
  144|             f"--- stdout (tail) ---\n{proc.stdout[-4000:]}\n"
  145|             f"--- stderr (tail) ---\n{proc.stderr[-4000:]}"
  146|         )
  147|     return _find_run_dir(output, instrument)

### scripts.research.htf_objective_gate_shadow:_attribute  (scripts/research/htf_objective_gate_shadow.py:180-212)
  180| def _attribute(run_dir: Path, instrument: str) -> dict:
  181|     summary = json.loads((run_dir / f"{instrument}_summary.json").read_text(encoding="utf-8"))
  182|     events = _load_jsonl(run_dir / f"{instrument}_events.jsonl")
  183|     telemetry = _load_jsonl(run_dir / f"{instrument}_crt_telemetry.jsonl")
  184| 
  185|     filter_rejected_reasons = Counter(
  186|         _reason_bucket(e["reason"]) for e in events if e.get("event") == "FILTER_REJECTED"
  187|     )
  188|     reset_reasons = Counter(
  189|         _reason_bucket(e["reason"]) for e in events if e.get("event") == "RESET"
  190|     )
  191|     retest_replay_rejects = Counter(
  192|         r.get("reject_reason", "<accepted>")
  193|         for r in telemetry
  194|         if r.get("kind") == "RETEST_REPLAY"
  195|     )
  196| 
  197|     return {
  198|         "run_dir": str(run_dir),
  199|         "total_setups": summary.get("total_setups"),
  200|         "approved_trades": summary.get("approved_trades"),
  201|         "rejected_trades": summary.get("rejected_trades"),
  202|         "win_rate": summary.get("win_rate"),
  203|         "avg_rr_net": summary.get("avg_rr_net"),
  204|         "total_pnl_rr_net": summary.get("total_pnl_rr_net"),
  205|         "funnel_counts": summary.get("funnel_counts") or summary.get("state_distribution"),
  206|         "n_events": len(events),
  207|         "filter_rejected_reasons": dict(filter_rejected_reasons),
  208|         "reset_reasons": dict(reset_reasons),
  209|         "retest_replay_reject_reasons": dict(retest_replay_rejects),
  210|         "goal_report": (summary.get("distribution") or {}).get("goal_report"),
  211|         "_raw_events": events,
  212|     }

### scripts.research.htf_objective_gate_shadow:_load_jsonl  (scripts/research/htf_objective_gate_shadow.py:150-158)
  150| def _load_jsonl(path: Path) -> list[dict]:
  151|     if not path.exists():
  152|         return []
  153|     rows = []
  154|     for line in path.read_text(encoding="utf-8").splitlines():
  155|         line = line.strip()
  156|         if line:
  157|             rows.append(json.loads(line))
  158|     return rows

### scripts.research.htf_objective_gate_shadow:_reason_bucket  (scripts/research/htf_objective_gate_shadow.py:161-177)
  161| def _reason_bucket(reason: str) -> str:
  162|     """Collapse timestamp/id-suffixed reasons into a stable bucket for counting."""
  163|     if reason.startswith(OBJECTIVE_REASON_PREFIX):
  164|         return reason  # "Against parent-timeframe objective (<status>)" — keep status
  165|     if reason.startswith(BIAS_REASON_PREFIX):
  166|         return reason  # "Against parent-timeframe bias (<direction>)" — keep direction
  167|     if reason.startswith("HTF changed"):
  168|         return "HTF changed"
  169|     if reason.startswith("1.618 extension hit"):
  170|         return "1.618 extension hit"
  171|     if reason.startswith("50% retrace hit"):
  172|         return "50% retrace hit"
  173|     if reason.startswith("Session gap detected"):
  174|         return "Session gap detected"
  175|     if ":" in reason:
  176|         return reason.split(":", 1)[0]
  177|     return reason
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:main  src/runtime/backtest_v2.py:4802  `def main():`
- scripts.research.htf_objective_gate_shadow:_event_line_diff  scripts/research/htf_objective_gate_shadow.py:215  `def _event_line_diff(off_events: list[dict], on_events: list[dict]) -> dict:`
- scripts.research.htf_objective_gate_shadow:_verdict  scripts/research/htf_objective_gate_shadow.py:232  `def _verdict(off: dict, on: dict, diff: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): _find_run_dir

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


============================== PACKET D-0467 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0467 (tier D) - root scripts.research.htf_parent_telemetry_extract:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _extract_telemetry -> _ohlc_clock_reconciliation
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-077: Romeo/Sujan 4H CRT is not the same object as repo H4 ParentCRT or the M15 episode — equivalence is NOT established
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun
- F-080: Engine-vs-TradingView OHLC agreement is exact everywhere except the daily-open bar — 30/30 divergences localize to one slot per trading day,

CODE (only these functions are under review; STUBS are context only)
### scripts.research.htf_parent_telemetry_extract:main  (scripts/research/htf_parent_telemetry_extract.py:205-243)
  205| def main(argv=None) -> int:
  206|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  207|     ap.add_argument("--csv", default=DEFAULT_CSV)
  208|     ap.add_argument("--instrument", default="XAUUSD")
  209|     ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
  210|     ap.add_argument("--with-ohlc-check", action="store_true", default=False)
  211|     args = ap.parse_args(argv)
  212| 
  213|     out_dir = Path(args.out_dir)
  214|     out_dir.mkdir(parents=True, exist_ok=True)
  215| 
  216|     rows = _extract_telemetry(args.csv, args.instrument)
  217|     telemetry_path = out_dir / "htf_parent_telemetry.jsonl"
  218|     with telemetry_path.open("w", encoding="utf-8") as f:
  219|         for row in rows:
  220|             f.write(json.dumps(row) + "\n")
  221| 
  222|     from collections import Counter
  223|     state_counts = Counter(r["track_state"] for r in rows)
  224|     dist_c3 = state_counts.get("DISTRIBUTION_C3", 0)
  225|     non_vacuous = dist_c3 == EXPECTED_DISTRIBUTION_C3_CLOSES
  226| 
  227|     print(f"[OK] wrote {len(rows)} H4-close rows -> {telemetry_path}")
  228|     print(f"[STATE COUNTS] {dict(state_counts)}")
  229|     print(
  230|         f"[NON-VACUITY CHECK] DISTRIBUTION_C3 closes = {dist_c3} "
  231|         f"(expected {EXPECTED_DISTRIBUTION_C3_CLOSES}, per F-077 on this exact corpus): "
  232|         f"{'PASS' if non_vacuous else 'FAIL - HARNESS BUG, DO NOT TRUST DOWNSTREAM ROWS'}"
  233|     )
  234| 
  235|     if args.with_ohlc_check:
  236|         recon = _ohlc_clock_reconciliation()
  237|         recon_path = out_dir / "ohlc_clock_reconciliation.json"
  238|         recon_path.write_text(json.dumps(recon, indent=2), encoding="utf-8")
  239|         print(f"[OK] wrote OHLC/clock reconciliation -> {recon_path}")
  240|         print(f"[ROLLUP] {recon['rollup']}")
  241| 
  242|     print("[SCOPE] Read-only. No configs/production/ file or ACTIVE_VERSION was touched.")
  243|     return 0 if non_vacuous else 1

### scripts.research.htf_parent_telemetry_extract:_extract_telemetry  (scripts/research/htf_parent_telemetry_extract.py:79-122)
   79| def _extract_telemetry(csv_path: str, instrument: str) -> list[dict]:
   80|     # Process-local CSV scope only (mirrors scripts/research/htf_objective_gate_shadow.py):
   81|     # the Phase-1 XAUUSD guard rewrites any XAUUSD_M15* path to the 2-year frozen candidate;
   82|     # identity-patched here so the one-month corpus streams as-is. Production guard on disk
   83|     # is untouched.
   84|     import runtime.backtest_v2 as bt
   85|     bt.guard_xauusd_csv_path = lambda fp, instrument="", **kw: str(fp)
   86| 
   87|     from runtime.parent_crt_feed import ParentCRTFeed
   88| 
   89|     feed = ParentCRTFeed.from_prod_config()
   90|     if feed is None:
   91|         raise RuntimeError(
   92|             "parent_crt.enabled is false on the active config — nothing to extract. "
   93|             "This script measures what the ACTIVE config computes; it does not flip gates."
   94|         )
   95| 
   96|     loader = bt.CandleLoader(csv_path, instrument)
   97|     rows: list[dict] = []
   98|     for candle in loader.stream():
   99|         closed = feed.push(candle)
  100|         if not closed:
  101|             continue
  102|         parent = feed.track.range  # ParentRange | None (C1 reference), not the OHLC we want
  103|         # feed.push() advances the builder internally; the just-closed parent OHLC is not
  104|         # re-exposed by ParentCRTFeed itself (by design — see its no-lookahead docstring),
  105|         # so we read it back off the same builder the feed owns.
  106|         parent_candle = feed._builder.parent_candle  # noqa: SLF001 — read-only introspection,
  107|         # not a supported public API; acceptable in a research script that must not modify
  108|         # src/runtime/parent_crt_feed.py just to expose a getter for one report.
  109|         rows.append({
  110|             "h4_close_ts": parent_candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  111|             "h4_close_index": parent_candle.index,
  112|             "parent_ohlc": {
  113|                 "open": parent_candle.open, "high": parent_candle.high,
  114|                 "low": parent_candle.low, "close": parent_candle.close,
  115|             },
  116|             "track_state": feed.state.name,
  117|             "bias": feed.bias.value,
  118|             "htf_state": feed.htf_state.value,
  119|             "objective_status": feed.objective.status.value,
  120|             "objective_direction": feed.objective.direction.value,
  121|         })
  122|     return rows

### scripts.research.htf_parent_telemetry_extract:_ohlc_clock_reconciliation  (scripts/research/htf_parent_telemetry_extract.py:125-202)
  125| def _ohlc_clock_reconciliation() -> dict:
  126|     # Exclude _ANNOTATED sidecars (a different schema, see annotate.py) and any
  127|     # _PRE_* backup snapshot (D-1/D-6 write these before mutating a base sidecar
  128|     # in place, per CLAUDE.md 6.2 rule 4 — they must never be double-counted as
  129|     # if they were additional captured shots).
  130|     sidecars = sorted(
  131|         p for p in SHOTS_DIR.glob("*.json")
  132|         if not p.stem.endswith("_ANNOTATED") and "_PRE_" not in p.stem
  133|     )
  134|     per_shot = []
  135|     unreconciled_shots: list[str] = []
  136|     for p in sidecars:
  137|         d = json.loads(p.read_text(encoding="utf-8"))
  138|         shot = d.get("shot", {})
  139|         clock = d.get("clock", {})
  140|         evt = d.get("engine_vs_tv") or {}
  141|         summary = evt.get("summary")
  142|         # D-1: read the explicit status capture_tv.py now writes (OK / DIVERGENT /
  143|         # NOT_APPLICABLE) instead of inferring meaning from an absent key. A sidecar
  144|         # captured before this fix and not yet backfilled falls through to
  145|         # "UNKNOWN_NOT_RECORDED" — reported honestly, never silently summed as zero.
  146|         status = evt.get("status")
  147|         if status is None:
  148|             status = "UNKNOWN_NOT_RECORDED" if summary is None else "OK_LEGACY_UNMARKED"
  149|         name = shot.get("name", p.stem)
  150|         if summary is None:
  151|             unreconciled_shots.append(name)
  152|         per_shot.append({
  153|             "shot": name,
  154|             "symbol": shot.get("symbol"),
  155|             "interval_min": shot.get("interval"),
  156|             "window": f"{shot.get('start')} -> {shot.get('end')} ({shot.get('clock')})",
  157|             "resolved_offset_hours": clock.get("resolved_offset_hours"),
  158|             "clock_decisive": clock.get("decisive"),
  159|             "engine_vs_tv_status": status,
  160|             "engine_vs_tv_reason": evt.get("reason"),
  161|             "engine_vs_tv_summary": summary,
  162|         })
  163|     total_compared = sum((s["engine_vs_tv_summary"] or {}).get("compared", 0) for s in per_shot)
  164|     total_divergent = sum((s["engine_vs_tv_summary"] or {}).get("divergent", 0) for s in per_shot)
  165| 
  166|     # D-11: report the defined-vs-captured delta instead of leaving it None for a
  167|     # caller to fill in — nobody did. Ground truth is shot_plan.json's own `shots`
  168|     # dict; a shot missing from disk (h4_july_macro/h4_july_setup as of this
  169|     # review) is named explicitly, not silently absent from every downstream count.
  170|     plan_path = _ROOT / "tools" / "tv_forensic" / "shot_plan.json"
  171|     defined_names: list[str] = []
  172|     never_captured: list[str] = []
  173|     if plan_path.exists():
  174|         plan = json.loads(plan_path.read_text(encoding="utf-8"))
  175|         defined_names = sorted(v["name"] for v in plan.get("shots", {}).values())
  176|         captured_names = {s["shot"] for s in per_shot}
  177|         never_captured = sorted(n for n in defined_names if n not in captured_names)
  178| 
  179|     return {
  180|         "note": (
  181|             "Aggregated from the pre-computed engine_vs_tv/clock blocks already stored in "
  182|             "each tools/tv_forensic/shots/*.json sidecar at capture time — NOT re-run here "
  183|             "(diff_table is M15-only; a non-M15 shot's engine_vs_tv.status is "
  184|             "NOT_APPLICABLE by construction, not silently absent — see capture_tv.py's "
  185|             "run_shot, D-1 fix, 2026-08-16 semantic+screenshot layer review)."
  186|         ),
  187|         "shots_found_on_disk": len(per_shot),
  188|         "shots_defined_in_shot_plan": len(defined_names) if defined_names else None,
  189|         "shots_never_captured": never_captured,
  190|         "unreconciled_shots": unreconciled_shots,
  191|         "per_shot": per_shot,
  192|         "rollup": {
  193|             "total_bars_compared": total_compared,
  194|             "total_divergent": total_divergent,
  195|             "any_divergent": total_divergent > 0,
  196|             "note": (
  197|                 f"Sums only shots with an actual engine_vs_tv.summary "
  198|                 f"({len(per_shot) - len(unreconciled_shots)}/{len(per_shot)} captured shots). "
  199|                 f"{len(unreconciled_shots)} shot(s) unreconciled: {unreconciled_shots}."
  200|             ),
  201|         },
  202|     }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.push[6], ?.stream[2]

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


============================== PACKET D-0472 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0472 (tier D) - root scripts.research.ic003b_derive_information:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d3_path_morphology -> d4_shape_as_signal [i] -> _wilson -> _bh -> _spearman -> _write_md [i] -> _print_headlines [i]
- Called from: scripts.research.ic003b_derive_information:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic003b_derive_information:d3_path_morphology  (scripts/research/ic003b_derive_information.py:189-216)
  189| def d3_path_morphology() -> dict:
  190|     b = load_batch(IC002, 4)
  191|     Z = np.asarray(b.Z, float)  # (n, N, D)
  192|     labels = np.array([_load_assignment("S", 4)[t] for t in b.trade_ids])
  193|     fids = list(b.feature_ids)
  194|     ch_idx = {c: fids.index(c) for c in D3_CHANNELS if c in fids}
  195|     out = {}
  196|     for l in sorted(set(labels.tolist())):
  197|         mean_path = Z[labels == l].mean(0)  # (N, D)
  198|         shape = {}
  199|         for c, j in ch_idx.items():
  200|             series = mean_path[:, j]
  201|             slope = float(series[-1] - series[0])
  202|             rng = float(series.max() - series.min())
  203|             # descriptor from slope vs range
  204|             if abs(slope) < 0.15 * (rng if rng else 1.0):
  205|                 desc = "flat"
  206|             elif slope > 0:
  207|                 desc = "rising"
  208|             else:
  209|                 desc = "falling"
  210|             # mean-reversion: end returns toward start relative to the extreme
  211|             if rng and abs(series[-1] - series[0]) < 0.4 * rng and (series.max() - series[0]) > 0.5 * rng:
  212|                 desc = "mean-reverting"
  213|             shape[c] = {"start": round(float(series[0]), 3), "end": round(float(series[-1]), 3),
  214|                         "slope": round(slope, 3), "descriptor": desc}
  215|         out[f"S_N4_k6_s{l:02d}"] = shape
  216|     return out

### scripts.research.ic003b_derive_information:d4_shape_as_signal  (scripts/research/ic003b_derive_information.py:219-248)
  219| def d4_shape_as_signal() -> dict:
  220|     b = load_batch(IC002, 4)
  221|     asg = _load_assignment("S", 4)
  222|     labels = np.array([asg[t] for t in b.trade_ids])
  223|     outcomes = np.array(list(b.outcomes))
  224|     oos = _oos_mask(b); is_ = ~oos
  225|     win_oos = (outcomes[oos] == "TP_HIT").astype(int); lab_oos = labels[oos]
  226|     win_is = (outcomes[is_] == "TP_HIT").astype(int); lab_is = labels[is_]
  227|     base = float(win_oos.mean())
  228|     rows = []; pvals = []
  229|     for l in sorted(set(labels.tolist())):
  230|         k = int(win_oos[lab_oos == l].sum()); n = int((lab_oos == l).sum())
  231|         p = k / n if n else 0.0
  232|         lo, hi = _wilson(k, n)
  233|         se = math.sqrt(base * (1 - base) / n) if n else 1.0
  234|         z = (p - base) / se if se else 0.0
  235|         # two-sided normal p-value
  236|         pval = math.erfc(abs(z) / math.sqrt(2))
  237|         rows.append({"shape_id": f"S_N4_k6_s{l:02d}", "n_oos": n, "tp_oos": round(p, 4),
  238|                      "wilson95": [round(lo, 4), round(hi, 4)], "z_vs_base": round(z, 2), "p_two_sided": round(pval, 4)})
  239|         pvals.append(pval)
  240|     sig = _bh(pvals)
  241|     for r, s in zip(rows, sig):
  242|         r["bh_significant_0.05"] = bool(s)
  243|     # IS->OOS tp rank stability
  244|     tp_is = [float(win_is[lab_is == l].mean()) for l in sorted(set(labels.tolist()))]
  245|     tp_oos = [r["tp_oos"] for r in rows]
  246|     return {"base_tp_oos": round(base, 4), "shapes": rows,
  247|             "is_oos_tp_rank_spearman": round(_spearman(tp_is, tp_oos), 3),
  248|             "any_bh_significant": bool(any(sig))}

### scripts.research.ic003b_derive_information:_wilson  (scripts/research/ic003b_derive_information.py:92-99)
   92| def _wilson(k: int, n: int, z: float = 1.96):
   93|     if n == 0:
   94|         return (0.0, 0.0)
   95|     p = k / n
   96|     d = 1 + z * z / n
   97|     c = (p + z * z / (2 * n)) / d
   98|     h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
   99|     return (max(0.0, c - h), min(1.0, c + h))

### scripts.research.ic003b_derive_information:_bh  (scripts/research/ic003b_derive_information.py:102-113)
  102| def _bh(pvals: list, alpha: float = 0.05):
  103|     m = len(pvals)
  104|     order = sorted(range(m), key=lambda i: pvals[i])
  105|     sig = [False] * m
  106|     thr = 0.0
  107|     for rank, i in enumerate(order, start=1):
  108|         if pvals[i] <= (rank / m) * alpha:
  109|             thr = rank
  110|     for rank, i in enumerate(order, start=1):
  111|         if rank <= thr:
  112|             sig[i] = True
  113|     return sig

### scripts.research.ic003b_derive_information:_spearman  (scripts/research/ic003b_derive_information.py:116-126)
  116| def _spearman(a: list, b: list) -> float:
  117|     def rank(x):
  118|         order = sorted(range(len(x)), key=lambda i: x[i])
  119|         r = [0.0] * len(x)
  120|         for pos, i in enumerate(order):
  121|             r[i] = pos
  122|         return r
  123|     ra, rb = np.array(rank(a)), np.array(rank(b))
  124|     if ra.std() == 0 or rb.std() == 0:
  125|         return 0.0
  126|     return float(np.corrcoef(ra, rb)[0, 1])

### scripts.research.ic003b_derive_information:_write_md  (scripts/research/ic003b_derive_information.py:267-305)
  267| def _write_md(res: dict) -> None:
  268|     d1 = res["D1_information_content"]; d2 = res["D2_cross_representation_concordance"]
  269|     d4 = res["D4_shape_as_conditional_signal_arm_S_N4"]
  270|     L = []
  271|     L.append("# IC-003B — Derived Information (measured)\n")
  272|     L.append("> **Authority: NONE — descriptive / information-only (6.5).** No edge claim, no promotion. "
  273|              "These numbers QUANTIFY the near-noise IC-003B library; they do not create a signal.\n")
  274|     L.append("## D1 — Information content (shape -> outcome, OOS)\n")
  275|     L.append("| unit | k | MI (bits) | MI null | excess | Cramer's V | eta^2 win |")
  276|     L.append("|---|---:|---:|---:|---:|---:|---:|")
  277|     for u, d in d1.items():
  278|         if not u.startswith(("S_N", "T_N")):
  279|             continue
  280|         L.append(f"| {u} | {d['k']} | {d['mi_bits']} | {d['mi_null_mean_bits']} | "
  281|                  f"{d['mi_excess_over_null_bits']} | {d['cramers_v']} | {d['eta_sq_win_by_shape']} |")
  282|     L.append("\n**What the Arm-S N4 shapes separate on (top variance-explained dims):**")
  283|     for t in d1["arm_S_N4_top_separating_dims"]:
  284|         L.append(f"- `{t['dim']}` — {t['variance_explained']}")
  285|     L.append("\n## D2 — Cross-representation concordance (Arm S Euclidean vs Arm T DTW)\n")
  286|     L.append("| N | n_common | k_S | k_T | Adjusted Rand | AMI |")
  287|     L.append("|---:|---:|---:|---:|---:|---:|")
  288|     for n, d in d2.items():
  289|         L.append(f"| {n[1:]} | {d['n_common']} | {d['k_S']} | {d['k_T']} | "
  290|                  f"{d['adjusted_rand_index']} | {d['adjusted_mutual_info']} |")
  291|     L.append("\n## D3 — Path morphology (Arm-S N4 cluster-mean trajectories)\n")
  292|     for sid, ch in res["D3_path_morphology_arm_S_N4"].items():
  293|         parts = ", ".join(f"{c}:{v['descriptor']}" for c, v in ch.items())
  294|         L.append(f"- `{sid}` — {parts}")
  295|     L.append("\n## D4 — Shape as conditional signal (OOS, Arm-S N4)\n")
  296|     L.append(f"base tp_oos = {d4['base_tp_oos']} · IS->OOS tp rank Spearman = {d4['is_oos_tp_rank_spearman']} "
  297|              f"· **any BH-significant: {d4['any_bh_significant']}**\n")
  298|     L.append("| shape | n_oos | tp_oos | Wilson95 | z vs base | p | BH-sig |")
  299|     L.append("|---|---:|---:|---|---:|---:|:--:|")
  300|     for r in d4["shapes"]:
  301|         L.append(f"| `{r['shape_id']}` | {r['n_oos']} | {r['tp_oos']} | {r['wilson95']} | "
  302|                  f"{r['z_vs_base']} | {r['p_two_sided']} | {r['bh_significant_0.05']} |")
  303|     L.append("\n> D4 caveat (E-001): any apparent separation is subject to multiple-comparisons + the "
  304|              "IC-003B seed-fragility/near-noise caveat; it is a MEASUREMENT, never a signal to wire.")
  305|     OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

### scripts.research.ic003b_derive_information:_print_headlines  (scripts/research/ic003b_derive_information.py:308-314)
  308| def _print_headlines(res: dict) -> None:
  309|     d1 = res["D1_information_content"]["S_N4"]
  310|     d2 = res["D2_cross_representation_concordance"]["N4"]
  311|     d4 = res["D4_shape_as_conditional_signal_arm_S_N4"]
  312|     print(f"  D1 S_N4: MI={d1['mi_bits']} bits (null {d1['mi_null_mean_bits']}), Cramer's V={d1['cramers_v']}, eta^2={d1['eta_sq_win_by_shape']}")
  313|     print(f"  D2 N4: ARI={d2['adjusted_rand_index']} AMI={d2['adjusted_mutual_info']}")
  314|     print(f"  D4: any BH-significant={d4['any_bh_significant']} | IS->OOS rank Spearman={d4['is_oos_tp_rank_spearman']}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic002_entry_evolution.io_util:load_batch  src/research/ic002_entry_evolution/io_util.py:115  `def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:`
- scripts.research.ic003b_derive_information:_load_assignment  scripts/research/ic003b_derive_information.py:40  `def _load_assignment(arm: str, N: int) -> dict:`
- scripts.research.ic003b_derive_information:_oos_mask  scripts/research/ic003b_derive_information.py:51  `def _oos_mask(batch) -> np.ndarray:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
rank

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


============================== PACKET D-0473 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0473 (tier D) - root scripts.research.ic003b_derive_information:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> d1_information_content -> _load_assignment -> _oos_mask -> _mi_bits -> _cramers_v -> _eta_sq_win -> d2_cross_representation
- Called from: scripts.research.ic003b_derive_information:d3_path_morphology, scripts.research.ic003b_derive_information:d4_shape_as_signal

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic003b_derive_information:main  (scripts/research/ic003b_derive_information.py:251-264)
  251| def main() -> None:
  252|     res = {
  253|         "authority": "descriptive / information-only (CLAUDE.md 6.5); NO edge claim; NO promotion",
  254|         "source": "results/research/ic_003b/ (IC003B_PARTIAL) + results/research/ic_002/ trajectories",
  255|         "seed": SEED,
  256|         "D1_information_content": d1_information_content(),
  257|         "D2_cross_representation_concordance": d2_cross_representation(),
  258|         "D3_path_morphology_arm_S_N4": d3_path_morphology(),
  259|         "D4_shape_as_conditional_signal_arm_S_N4": d4_shape_as_signal(),
  260|     }
  261|     OUT_JSON.write_text(json.dumps(res, indent=2, sort_keys=True), encoding="utf-8")
  262|     _write_md(res)
  263|     print(f"[ic003b-derive] wrote {OUT_JSON} and {OUT_MD}")
  264|     _print_headlines(res)

### scripts.research.ic003b_derive_information:d1_information_content  (scripts/research/ic003b_derive_information.py:131-171)
  131| def d1_information_content() -> dict:
  132|     rng = np.random.RandomState(SEED)
  133|     out = {}
  134|     for arm in ("S", "T"):
  135|         for N in (4, 16, 8):
  136|             b = load_batch(IC002, N)
  137|             asg = _load_assignment(arm, N)
  138|             labels = np.array([asg[t] for t in b.trade_ids])
  139|             outcomes = np.array(list(b.outcomes))
  140|             oos = _oos_mask(b)
  141|             lab, oc = labels[oos], outcomes[oos]
  142|             win = (oc == "TP_HIT").astype(float)
  143|             mi = _mi_bits(lab, oc)
  144|             null = [_mi_bits(lab, rng.permutation(oc)) for _ in range(N_SHUFFLE)]
  145|             out[f"{arm}_N{N}"] = {
  146|                 "n_oos": int(oos.sum()),
  147|                 "k": int(len(set(lab.tolist()))),
  148|                 "mi_bits": round(mi, 6),
  149|                 "mi_null_mean_bits": round(float(np.mean(null)), 6),
  150|                 "mi_excess_over_null_bits": round(mi - float(np.mean(null)), 6),
  151|                 "cramers_v": round(_cramers_v(lab, oc), 4),
  152|                 "eta_sq_win_by_shape": round(_eta_sq_win(lab, win), 5),
  153|                 "base_tp_rate": round(float(win.mean()), 4),
  154|             }
  155|     # D1b: what the Arm-S N4 shapes separate on (per-summary-dim F-ratio)
  156|     b = load_batch(IC002, 4)
  157|     X = path_summary_matrix(np.asarray(b.Z, float))
  158|     labels = np.array([_load_assignment("S", 4)[t] for t in b.trade_ids])
  159|     grand = X.mean(0)
  160|     fr = []
  161|     for j in range(X.shape[1]):
  162|         col = X[:, j]
  163|         sst = float(np.sum((col - grand[j]) ** 2)) or 1.0
  164|         ssb = sum(len(col[labels == l]) * (col[labels == l].mean() - grand[j]) ** 2 for l in set(labels.tolist()))
  165|         fr.append(ssb / sst)
  166|     stats = ["mean", "std", "first", "last", "min", "max", "slope"]
  167|     fids = list(b.feature_ids)
  168|     dim_names = [f"{fids[j // len(stats)]}::{stats[j % len(stats)]}" for j in range(X.shape[1])]
  169|     top = sorted(zip(dim_names, fr), key=lambda kv: -kv[1])[:8]
  170|     out["arm_S_N4_top_separating_dims"] = [{"dim": d, "variance_explained": round(v, 3)} for d, v in top]
  171|     return out

### scripts.research.ic003b_derive_information:_load_assignment  (scripts/research/ic003b_derive_information.py:40-48)
   40| def _load_assignment(arm: str, N: int) -> dict:
   41|     p = IC003B / f"arm_{arm}_N{N}" / "assignment.jsonl"
   42|     out = {}
   43|     for line in p.read_text(encoding="utf-8").splitlines():
   44|         if not line.strip():
   45|             continue
   46|         r = json.loads(line)
   47|         out[r["trade_id"]] = int(r["label"])
   48|     return out

### scripts.research.ic003b_derive_information:_oos_mask  (scripts/research/ic003b_derive_information.py:51-57)
   51| def _oos_mask(batch) -> np.ndarray:
   52|     n = batch.Z.shape[0]
   53|     order = sorted(range(n), key=lambda i: (batch.timestamps[i] or "", batch.entry_indices[i]))
   54|     cut = int(round(n * (1 - OOS_SPLIT)))
   55|     m = np.zeros(n, dtype=bool)
   56|     m[np.array(order[cut:])] = True
   57|     return m

### scripts.research.ic003b_derive_information:_cramers_v  (scripts/research/ic003b_derive_information.py:60-71)
   60| def _cramers_v(labels: np.ndarray, outcomes: np.ndarray) -> float:
   61|     ls = sorted(set(labels.tolist())); os_ = sorted(set(outcomes.tolist()))
   62|     tab = np.zeros((len(ls), len(os_)), float)
   63|     li = {v: i for i, v in enumerate(ls)}; oi = {v: i for i, v in enumerate(os_)}
   64|     for l, o in zip(labels, outcomes):
   65|         tab[li[l], oi[o]] += 1
   66|     n = tab.sum()
   67|     if n == 0 or min(tab.shape) < 2:
   68|         return 0.0
   69|     exp = np.outer(tab.sum(1), tab.sum(0)) / n
   70|     chi2 = float(np.sum((tab - exp) ** 2 / np.where(exp == 0, 1, exp)))
   71|     return math.sqrt(chi2 / (n * (min(tab.shape) - 1)))

### scripts.research.ic003b_derive_information:_eta_sq_win  (scripts/research/ic003b_derive_information.py:79-89)
   79| def _eta_sq_win(labels: np.ndarray, win: np.ndarray) -> float:
   80|     """Fraction of win-indicator variance explained by shape membership (one-way eta^2)."""
   81|     grand = win.mean()
   82|     ss_tot = float(np.sum((win - grand) ** 2))
   83|     if ss_tot == 0:
   84|         return 0.0
   85|     ss_between = 0.0
   86|     for l in set(labels.tolist()):
   87|         g = win[labels == l]
   88|         ss_between += len(g) * (g.mean() - grand) ** 2
   89|     return ss_between / ss_tot

### scripts.research.ic003b_derive_information:d2_cross_representation  (scripts/research/ic003b_derive_information.py:174-186)
  174| def d2_cross_representation() -> dict:
  175|     out = {}
  176|     for N in (4, 16, 8):
  177|         s, t = _load_assignment("S", N), _load_assignment("T", N)
  178|         common = sorted(set(s) & set(t))
  179|         ls = [s[k] for k in common]; lt = [t[k] for k in common]
  180|         out[f"N{N}"] = {
  181|             "n_common": len(common),
  182|             "k_S": len(set(ls)), "k_T": len(set(lt)),
  183|             "adjusted_rand_index": round(float(adjusted_rand_score(ls, lt)), 4),
  184|             "adjusted_mutual_info": round(float(adjusted_mutual_info_score(ls, lt)), 4),
  185|         }
  186|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.ic003b_derive_information:d3_path_morphology  scripts/research/ic003b_derive_information.py:189  `def d3_path_morphology() -> dict:`
- scripts.research.ic003b_derive_information:d4_shape_as_signal  scripts/research/ic003b_derive_information.py:219  `def d4_shape_as_signal() -> dict:`
- scripts.research.ic003b_derive_information:_write_md  scripts/research/ic003b_derive_information.py:267  `def _write_md(res: dict) -> None:`
- scripts.research.ic003b_derive_information:_print_headlines  scripts/research/ic003b_derive_information.py:308  `def _print_headlines(res: dict) -> None:`
- research.ic002_entry_evolution.io_util:load_batch  src/research/ic002_entry_evolution/io_util.py:115  `def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:`
- research.ic003b_sequence_geometry.summarize:path_summary_matrix  src/research/ic003b_sequence_geometry/summarize.py:9  `def path_summary_matrix(Z: np.ndarray) -> np.ndarray:`  - Z: (n, N, D) path-relative trajectories.
TRIVIAL (omitted, <= 4 lines): _mi_bits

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


============================== PACKET D-0474 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0474 (tier D) - root scripts.research.ingest_live_outcomes:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_alerts -> _load_outcomes -> _merge -> _classify_outcome
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ingest_live_outcomes:main  (scripts/research/ingest_live_outcomes.py:139-186)
  139| def main(argv=None) -> int:
  140|     ap = argparse.ArgumentParser(description=__doc__)
  141|     ap.add_argument("--alert-log", type=Path, required=True,
  142|                     help="Path to logs/live_alerts.jsonl produced by LiveEngine")
  143|     ap.add_argument("--outcomes", type=Path, required=True,
  144|                     help="CSV or JSONL with columns: alert_id, pnl_rr_net, "
  145|                          "exit_reason, [win], [outcome]")
  146|     ap.add_argument("--output", type=Path, required=True,
  147|                     help="Output JSONL — compatible with "
  148|                          "TradeDataset.from_live_alerts() / from_opportunities()")
  149|     args = ap.parse_args(argv)
  150| 
  151|     logging.basicConfig(
  152|         level=logging.INFO,
  153|         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
  154|     )
  155| 
  156|     alerts = _load_alerts(args.alert_log)
  157|     _LOG.info("Indexed %d alerts from %s", len(alerts), args.alert_log)
  158| 
  159|     outcomes = _load_outcomes(args.outcomes)
  160|     _LOG.info("Loaded %d outcome rows from %s", len(outcomes), args.outcomes)
  161| 
  162|     args.output.parent.mkdir(parents=True, exist_ok=True)
  163|     matched = unmatched = unusable = 0
  164|     with args.output.open("w", encoding="utf-8") as out_fh:
  165|         for row in outcomes:
  166|             aid = row.get("alert_id")
  167|             if not aid:
  168|                 continue
  169|             alert = alerts.get(aid)
  170|             if alert is None:
  171|                 _LOG.warning("Outcome alert_id=%s has no matching alert", aid)
  172|                 unmatched += 1
  173|                 continue
  174|             rec = _merge(alert, row)
  175|             if rec is None:
  176|                 unusable += 1
  177|                 continue
  178|             out_fh.write(json.dumps(rec, default=str) + "\n")
  179|             matched += 1
  180| 
  181|     _LOG.info(
  182|         "Ingest complete: matched=%d unmatched=%d unusable=%d -> %s",
  183|         matched, unmatched, unusable, args.output,
  184|     )
  185|     print(f"OUTPUT:training_jsonl:{args.output.resolve()}")
  186|     return 0 if matched > 0 else 1

### scripts.research.ingest_live_outcomes:_load_alerts  (scripts/research/ingest_live_outcomes.py:62-83)
   62| def _load_alerts(path: Path) -> dict[str, dict]:
   63|     """Read live_alerts.jsonl and index by alert_id. Records missing alert_id
   64|     (decision='BLOCK' before snapshot, etc.) are skipped."""
   65|     if not path.exists():
   66|         raise FileNotFoundError(f"alert log not found: {path}")
   67|     by_id: dict[str, dict] = {}
   68|     with path.open("r", encoding="utf-8") as fh:
   69|         for line in fh:
   70|             line = line.strip()
   71|             if not line:
   72|                 continue
   73|             try:
   74|                 rec = json.loads(line)
   75|             except json.JSONDecodeError:
   76|                 continue
   77|             aid = rec.get("alert_id")
   78|             if not aid:
   79|                 continue
   80|             # Keep the latest record per alert_id (alerts may be rewritten on
   81|             # status change inside one decision cycle).
   82|             by_id[aid] = rec
   83|     return by_id

### scripts.research.ingest_live_outcomes:_load_outcomes  (scripts/research/ingest_live_outcomes.py:86-105)
   86| def _load_outcomes(path: Path) -> list[dict]:
   87|     """Accept CSV or JSONL — distinguish by suffix."""
   88|     if not path.exists():
   89|         raise FileNotFoundError(f"outcomes file not found: {path}")
   90|     rows: list[dict] = []
   91|     if path.suffix.lower() in (".jsonl", ".ndjson"):
   92|         with path.open("r", encoding="utf-8") as fh:
   93|             for line in fh:
   94|                 line = line.strip()
   95|                 if not line:
   96|                     continue
   97|                 try:
   98|                     rows.append(json.loads(line))
   99|                 except json.JSONDecodeError:
  100|                     continue
  101|     else:
  102|         with path.open("r", encoding="utf-8-sig", newline="") as fh:
  103|             for row in csv.DictReader(fh):
  104|                 rows.append(dict(row))
  105|     return rows

### scripts.research.ingest_live_outcomes:_merge  (scripts/research/ingest_live_outcomes.py:116-136)
  116| def _merge(alert: dict, outcome: dict) -> dict | None:
  117|     """Combine one alert + one outcome into a training-ready record."""
  118|     feats = alert.get("features")
  119|     if not isinstance(feats, dict) or not feats:
  120|         return None  # alert never reached the snapshot stage — unusable
  121|     try:
  122|         rr = float(outcome.get("pnl_rr_net", outcome.get("rr_achieved", 0.0)))
  123|     except (TypeError, ValueError):
  124|         return None
  125|     direction = str(alert.get("direction", "")).lower() or "long"
  126|     return {
  127|         "timestamp":   alert.get("candle_ts") or alert.get("timestamp"),
  128|         "instrument":  alert.get("symbol", ""),
  129|         "direction":   direction,
  130|         "features":    feats,
  131|         "rr_achieved": rr,
  132|         "outcome":     str(outcome.get("outcome") or _classify_outcome(rr)),
  133|         "exit_reason": str(outcome.get("exit_reason", "")),
  134|         "alert_id":    alert.get("alert_id"),
  135|         "source":      "live_alerts",
  136|     }

### scripts.research.ingest_live_outcomes:_classify_outcome  (scripts/research/ingest_live_outcomes.py:108-113)
  108| def _classify_outcome(pnl_rr_net: float) -> str:
  109|     if pnl_rr_net > 0.05:
  110|         return "WIN"
  111|     if pnl_rr_net < -0.05:
  112|         return "LOSS"
  113|     return "BREAKEVEN"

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


============================== PACKET D-0475 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0475 (tier D) - root scripts.research.jse001_crt_context_join:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> find_largest_events -> y_joint_state -> load_engine_state_series -> asof_join -> chi2_independence -> one_vs_rest_auc_from_state -> multiclass_ovr_macro_auc
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse001_crt_context_join:main  (scripts/research/jse001_crt_context_join.py:185-448)
  185| def main() -> int:
  186|     ap = argparse.ArgumentParser()
  187|     ap.add_argument("--repo", type=Path, default=Path(r"D:\Tradelatest"))
  188|     ap.add_argument(
  189|         "--anatomy",
  190|         type=Path,
  191|         default=None,
  192|         help="Default: results/research/bnbusdt_trade_anatomy/trade_dataset_BNBUSDT.csv",
  193|     )
  194|     ap.add_argument(
  195|         "--events",
  196|         type=Path,
  197|         default=None,
  198|         help="Default: largest results/run_*_BNBUSDT/BNBUSDT_events.jsonl",
  199|     )
  200|     ap.add_argument("--min-n-state", type=int, default=500)
  201|     ap.add_argument("--holdout-frac", type=float, default=0.30)
  202|     ap.add_argument("--run-id", type=str, default=None)
  203|     args = ap.parse_args()
  204| 
  205|     repo = args.repo
  206|     anatomy_path = args.anatomy or (
  207|         repo / "results/research/bnbusdt_trade_anatomy/trade_dataset_BNBUSDT.csv"
  208|     )
  209|     events_path = args.events or find_largest_events(repo / "results")
  210| 
  211|     now = datetime.now(timezone.utc)
  212|     run_id = args.run_id or f"jse001_crt_context_bnbusdt_{now.strftime('%Y%m%d_%H%M%S')}"
  213|     version = "JSE-001.v1"
  214| 
  215|     anatomy = pd.read_csv(anatomy_path, usecols=["timestamp", "art_outcome", "outcome", "hour", "session_derived"])
  216|     anatomy["timestamp"] = pd.to_datetime(anatomy["timestamp"])
  217|     anatomy["Y_joint"] = [
  218|         y_joint_state(a, o) for a, o in zip(anatomy["art_outcome"], anatomy["outcome"])
  219|     ]
  220|     anatomy["scanner_terminal_label"] = anatomy["art_outcome"]
  221|     anatomy["oracle_terminal_label"] = anatomy["outcome"]
  222| 
  223|     series, event_counts = load_engine_state_series(events_path)
  224|     joined = asof_join(anatomy, series)
  225| 
  226|     n_total = len(joined)
  227|     n_joined = int(joined["engine_state"].notna().sum())
  228|     coverage = float(n_joined / n_total) if n_total else 0.0
  229|     crt_join_weak = coverage < 0.50
  230| 
  231|     sub = joined[joined["engine_state"].notna()].copy()
  232|     base_rates = sub["Y_joint"].value_counts(normalize=True).to_dict()
  233|     base_counts = sub["Y_joint"].value_counts().to_dict()
  234|     state_marginals = sub["engine_state"].value_counts().to_dict()
  235| 
  236|     focus = ["STATE_SL_TP", "STATE_SL_SL", "STATE_TP_TP"]
  237|     lifts = []
  238|     for eng, n in sorted(state_marginals.items(), key=lambda x: -x[1]):
  239|         if n < args.min_n_state:
  240|             continue
  241|         g = sub[sub["engine_state"] == eng]
  242|         row = {"engine_state": eng, "n": int(n)}
  243|         for s in focus:
  244|             rate = float((g["Y_joint"] == s).mean())
  245|             base = float(base_rates.get(s, 0.0))
  246|             row[f"rate_{s}"] = rate
  247|             row[f"base_{s}"] = base
  248|             row[f"lift_{s}"] = (rate / base) if base > 0 else None
  249|             row[f"delta_{s}"] = rate - base
  250|         lifts.append(row)
  251| 
  252|     # Contingency chi-square: engine_state (n>=min) x focus states + OTHER
  253|     eng_keep = [e for e, n in state_marginals.items() if n >= args.min_n_state]
  254|     if eng_keep:
  255|         mat = []
  256|         for e in eng_keep:
  257|             g = sub[sub["engine_state"] == e]
  258|             mat.append([(g["Y_joint"] == s).sum() for s in focus])
  259|         chi = chi2_independence(np.array(mat))
  260|     else:
  261|         chi = {"chi2": None, "dof": None, "p": None}
  262| 
  263|     # Chronological holdout within BNB joined subset
  264|     sub = sub.sort_values("timestamp").reset_index(drop=True)
  265|     n_sub = len(sub)
  266|     cut = int(math.floor(n_sub * (1.0 - args.holdout_frac)))
  267|     train_idx = np.arange(0, cut)
  268|     test_idx = np.arange(cut, n_sub)
  269|     y_sl_tp = (sub["Y_joint"] == "STATE_SL_TP").astype(int).to_numpy()
  270| 
  271|     pred_sl_tp = one_vs_rest_auc_from_state(sub["engine_state"], y_sl_tp, train_idx, test_idx)
  272|     pred_multi = multiclass_ovr_macro_auc(
  273|         sub["engine_state"], sub["Y_joint"], train_idx, test_idx, focus
  274|     )
  275| 
  276|     # Optional: engine_state + hour (report engine_state-only first; include secondary)
  277|     hour_auc = None
  278|     try:
  279|         enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
  280|         feats = sub[["engine_state"]].astype(str).copy()
  281|         feats["hour"] = sub["hour"].fillna(-1).astype(int).astype(str)
  282|         X = enc.fit_transform(feats)
  283|         X_tr, X_te = X[train_idx], X[test_idx]
  284|         y_tr, y_te = y_sl_tp[train_idx], y_sl_tp[test_idx]
  285|         if len(np.unique(y_tr)) >= 2 and len(np.unique(y_te)) >= 2:
  286|             clf = LogisticRegression(max_iter=1000, solver="lbfgs")
  287|             clf.fit(X_tr, y_tr)
  288|             hour_auc = {
  289|                 "auc_test": float(roc_auc_score(y_te, clf.predict_proba(X_te)[:, 1])),
  290|                 "auc_train": float(roc_auc_score(y_tr, clf.predict_proba(X_tr)[:, 1])),
  291|                 "features": "engine_state + hour",
  292|             }
  293|     except Exception as ex:
  294|         hour_auc = {"error": str(ex)}
  295| 
  296|     l003g_prior_auc = 0.516
  297|     auc_test = pred_sl_tp.get("auc_test")
  298|     # Primary falsification target = STATE_SL_TP (episode question); other states reported separately
  299|     lifts_null = True
  300|     for row in lifts:
  301|         lift = row.get("lift_STATE_SL_TP")
  302|         if lift is not None and abs(lift - 1.0) >= 0.10:
  303|             lifts_null = False
  304|             break
  305| 
  306|     if auc_test is None:
  307|         lean = "INCONCLUSIVE"
  308|         lean_reason = "AUC unavailable (degenerate split or empty join)"
  309|     elif 0.5 <= auc_test <= 0.55 and lifts_null:
  310|         lean = "FALSIFY"
  311|         lean_reason = (
  312|             "AUC in ~0.5-0.55 and STATE_SL_TP lifts ~null => CRT/engine context on this join does NOT "
  313|             "explain STATE_SL_TP membership (BNB-only). Valid negative result."
  314|         )
  315|     elif auc_test > 0.55 and not lifts_null:
  316|         lean = "SUPPORT_LEAN"
  317|         lean_reason = "AUC > 0.55 with non-null STATE_SL_TP lifts; engine_state_asof may associate (not causal claim)"
  318|     else:
  319|         lean = "WEAK_MIXED"
  320|         lean_reason = f"auc_test={auc_test:.4f}, lifts_null_STATE_SL_TP={lifts_null}"
  321| 
  322|     better_than_l003g = None if auc_test is None else bool(auc_test > l003g_prior_auc + 0.02)
  323| 
  324|     out_dir = repo / "results/research/jse001_crt_context_bnbusdt"
  325|     out_dir.mkdir(parents=True, exist_ok=True)
  326| 
  327|     artifact = {
  328|         "finding_id": "JSE-001",
  329|         "version": version,
  330|         "run_id": run_id,
  331|         "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  332|         "git_commit_sha": "d7c25f6e55616261b8b229b000875abd3bd315eb",
  333|         "branch": "feature/trace-parquet-duckdb-query",
  334|         "episode": "JOINT_STATE_EXPLAINABILITY",
  335|         "scope": "BNB-only (honest scope)",
  336|         "question": "Does engine_state_asof explain / predict joint-state membership on this join?",
  337|         "measurement_process": {
  338|             "name": "engine_state_asof",
  339|             "definition": (
  340|                 "As-of last known engine state_to at or before anatomy entry timestamp, "
  341|                 "from piecewise-constant series built from STATE_TRANSITION (+ RESET->RANGE) "
  342|                 "in ONE runtime BNBUSDT_events.jsonl population (GT-3)."
  343|             ),
  344|             "not_claimed": [
  345|                 "full CRT ontology",
  346|                 "HTF parent context",
  347|                 "parent_crt without evidence",
  348|             ],
  349|         },
  350|         "reset_rule": {
  351|             "rule": "RESET updates engine state to state_to (observed RANGE in this stream)",
  352|             "interpretation": "RESET clears engine path state back to RANGE for the piecewise series (not a CRT ontology claim)",
  353|             "included_in_series": True,
  354|         },
  355|         "data": {
  356|             "anatomy_path": str(anatomy_path),
  357|             "anatomy_n": int(n_total),
  358|             "anatomy_ts_min": str(anatomy["timestamp"].min()),
  359|             "anatomy_ts_max": str(anatomy["timestamp"].max()),
  360|             "events_path": str(events_path),
  361|             "events_run_dir": events_path.parent.name,
  362|             "events_bytes": int(events_path.stat().st_size),
  363|             "events_series_n_updates": int(len(series)),
  364|             "events_ts_min": str(series["timestamp"].min()),
  365|             "events_ts_max": str(series["timestamp"].max()),
  366|             "event_type_counts_in_file": event_counts,
  367|             "gt3": "ONE runtime events population only; no integrity_events / secondlow / other instruments mixed",
  368|             "Y_scanner_col": "art_outcome",
  369|             "Y_oracle_col": "outcome",
  370|             "state_map": "L-003M canonical STATE_* from (scanner_terminal_label, oracle_terminal_label)",
  371|         },
  372|         "coverage": {
  373|             "n_anatomy": n_total,
  374|             "n_joined_non_null": n_joined,
  375|             "fraction": coverage,
  376|             "CRT_JOIN_WEAK": crt_join_weak,
  377|             "threshold": 0.50,
  378|         },
  379|         "joined_subset": {
  380|             "n": int(n_sub),
  381|             "Y_joint_counts": {k: int(v) for k, v in base_counts.items()},
  382|             "Y_joint_base_rates": {k: float(v) for k, v in base_rates.items()},
  383|             "engine_state_marginals": {k: int(v) for k, v in state_marginals.items()},
  384|         },
  385|         "lifts_by_engine_state_n_ge_500": lifts,
  386|         "chi_square_engine_state_x_focus_joint": chi,
  387|         "predictability": {
  388|             "target_primary": "STATE_SL_TP membership (one-vs-rest)",
  389|             "features_primary": "engine_state only (one-hot)",
  390|             "holdout": {
  391|                 "scheme": "chronological within BNB joined subset",
  392|                 "train_frac": 1.0 - args.holdout_frac,
  393|                 "test_frac": args.holdout_frac,
  394|                 "cut_index": cut,
  395|             },
  396|             "engine_state_only_STATE_SL_TP": pred_sl_tp,
  397|             "engine_state_only_multiclass_ovr_focus": pred_multi,
  398|             "secondary_engine_state_plus_hour": hour_auc,
  399|             "L003G_prior_entry_time_AUC": l003g_prior_auc,
  400|             "engine_state_better_than_L003G_by_0p02": better_than_l003g,
  401|         },
  402|         "falsification": {
  403|             "stance": "If AUC≈0.5–0.55 and lifts null → engine_state_asof on this join does not explain STATE_SL_TP (BNB). Not a CRT-falsified claim.",
  404|             "lifts_null_STATE_SL_TP_abs_lt_0p10": lifts_null,
  405|             "primary_target": "STATE_SL_TP",
  406|             "lean": lean,
  407|             "lean_reason": lean_reason,
  408|         },
  409|         "non_promotions": {
  410|             "edge": False,
  411|             "attribution": False,
  412|             "which_outcome_correct": False,
  413|             "l003_doctrine_edit": False,
  414|             "full_crt_ontology_claim": False,
  415|         },
  416|         "artifacts": [
  417|             "docs/research/JOINT_STATE_EXPLAINABILITY.md",
  418|             "docs/research/jse001_crt_context_bnbusdt-2026-09-07.json",
  419|             "scripts/research/jse001_crt_context_join.py",
  420|             "results/research/jse001_crt_context_bnbusdt/",
  421|             "docs/research/joint_state_explainability_pin.json",
  422|         ],
  423|     }
  424| 
  425|     json_path = repo / "docs/research/jse001_crt_context_bnbusdt-2026-09-07.json"
  426|     json_path.parent.mkdir(parents=True, exist_ok=True)
  427|     json_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  428| 
  429|     summary_path = out_dir / f"{run_id}_summary.json"
  430|     summary_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  431| 
  432|     # Compact CSV lifts
  433|     if lifts:
  434|         pd.DataFrame(lifts).to_csv(out_dir / f"{run_id}_lifts.csv", index=False)
  435| 
  436|     print(json.dumps({
  437|         "run_id": run_id,
  438|         "coverage": coverage,
  439|         "CRT_JOIN_WEAK": crt_join_weak,
  440|         "n_joined": n_joined,
  441|         "auc_test": auc_test,
  442|         "lean": lean,
  443|         "events": events_path.parent.name,
  444|         "json_path": str(json_path),
  445|         "summary_path": str(summary_path),
  446|         "top_lifts": lifts[:8],
  447|     }, indent=2, default=str))
  448|     return 0

### scripts.research.jse001_crt_context_join:find_largest_events  (scripts/research/jse001_crt_context_join.py:38-54)
   38| def find_largest_events(results_root: Path) -> Path:
   39|     best = None
   40|     best_sz = -1
   41|     for d in results_root.iterdir():
   42|         if not d.is_dir():
   43|             continue
   44|         if not (d.name.startswith("run_") and d.name.endswith("_BNBUSDT")):
   45|             continue
   46|         ev = d / "BNBUSDT_events.jsonl"
   47|         if ev.exists():
   48|             sz = ev.stat().st_size
   49|             if sz > best_sz:
   50|                 best_sz = sz
   51|                 best = ev
   52|     if best is None:
   53|         raise FileNotFoundError("No results/run_*_BNBUSDT/BNBUSDT_events.jsonl found")
   54|     return best

### scripts.research.jse001_crt_context_join:load_engine_state_series  (scripts/research/jse001_crt_context_join.py:57-94)
   57| def load_engine_state_series(events_path: Path) -> pd.DataFrame:
   58|     """Build piecewise-constant updates from STATE_TRANSITION + RESET.
   59| 
   60|     RESET rule (documented): RESET events carry state_to='RANGE' in this stream
   61|     and are treated as clearing CRT path state back to RANGE (include in series).
   62|     Non-STATE_TRANSITION / non-RESET events are ignored for the state series
   63|     (GT-3: single events population only; SWEEP etc. may set state_to null).
   64|     """
   65|     rows = []
   66|     n_by_event = Counter()
   67|     with events_path.open(encoding="utf-8") as f:
   68|         for line in f:
   69|             line = line.strip()
   70|             if not line:
   71|                 continue
   72|             o = json.loads(line)
   73|             ev = o.get("event")
   74|             n_by_event[ev] += 1
   75|             if ev not in ("STATE_TRANSITION", "RESET"):
   76|                 continue
   77|             ts = o.get("timestamp")
   78|             st = o.get("state_to")
   79|             if ts is None or st is None:
   80|                 continue
   81|             rows.append(
   82|                 {
   83|                     "timestamp": pd.Timestamp(ts),
   84|                     "engine_state": str(st),
   85|                     "event": ev,
   86|                     "state_from": o.get("state_from"),
   87|                 }
   88|             )
   89|     if not rows:
   90|         raise RuntimeError(f"No STATE_TRANSITION/RESET with state_to in {events_path}")
   91|     df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
   92|     # Deduplicate identical timestamps: keep last update in file order (already sorted stable)
   93|     df = df.drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)
   94|     return df, dict(n_by_event)

### scripts.research.jse001_crt_context_join:asof_join  (scripts/research/jse001_crt_context_join.py:97-105)
   97| def asof_join(anatomy: pd.DataFrame, series: pd.DataFrame) -> pd.DataFrame:
   98|     a = anatomy.sort_values("timestamp").copy()
   99|     s = series[["timestamp", "engine_state"]].sort_values("timestamp").copy()
  100|     a["timestamp"] = pd.to_datetime(a["timestamp"])
  101|     s["timestamp"] = pd.to_datetime(s["timestamp"])
  102|     joined = pd.merge_asof(
  103|         a, s, on="timestamp", direction="backward", suffixes=("", "_eng")
  104|     )
  105|     return joined

### scripts.research.jse001_crt_context_join:chi2_independence  (scripts/research/jse001_crt_context_join.py:108-127)
  108| def chi2_independence(counts_2d: np.ndarray) -> dict:
  109|     """Simple chi-square for contingency; returns chi2, dof, p (approx via scipy if present else None)."""
  110|     observed = counts_2d.astype(float)
  111|     if observed.size == 0 or observed.sum() == 0:
  112|         return {"chi2": None, "dof": None, "p": None}
  113|     row = observed.sum(axis=1, keepdims=True)
  114|     col = observed.sum(axis=0, keepdims=True)
  115|     expected = row @ col / observed.sum()
  116|     with np.errstate(divide="ignore", invalid="ignore"):
  117|         mask = expected > 0
  118|         chi2 = float(np.sum((observed[mask] - expected[mask]) ** 2 / expected[mask]))
  119|     dof = int((observed.shape[0] - 1) * (observed.shape[1] - 1))
  120|     p = None
  121|     try:
  122|         from scipy.stats import chi2 as chi2_dist
  123| 
  124|         p = float(chi2_dist.sf(chi2, dof)) if dof > 0 else None
  125|     except Exception:
  126|         p = None
  127|     return {"chi2": chi2, "dof": dof, "p": p, "expected_min": float(expected.min()) if expected.size else None}

### scripts.research.jse001_crt_context_join:one_vs_rest_auc_from_state  (scripts/research/jse001_crt_context_join.py:130-159)
  130| def one_vs_rest_auc_from_state(
  131|     engine_state: pd.Series, y_binary: np.ndarray, train_idx, test_idx
  132| ) -> dict:
  133|     """One-hot engine_state -> LogisticRegression; report train/test AUC for STATE_SL_TP."""
  134|     enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
  135|     X = enc.fit_transform(engine_state.astype(str).to_frame())
  136|     X_tr, X_te = X[train_idx], X[test_idx]
  137|     y_tr, y_te = y_binary[train_idx], y_binary[test_idx]
  138|     if y_tr.sum() == 0 or y_tr.sum() == len(y_tr) or y_te.sum() == 0 or y_te.sum() == len(y_te):
  139|         return {
  140|             "auc_train": None,
  141|             "auc_test": None,
  142|             "n_train": int(len(y_tr)),
  143|             "n_test": int(len(y_te)),
  144|             "base_test": float(y_te.mean()) if len(y_te) else None,
  145|             "note": "degenerate class split",
  146|         }
  147|     clf = LogisticRegression(max_iter=1000, solver="lbfgs")
  148|     clf.fit(X_tr, y_tr)
  149|     p_tr = clf.predict_proba(X_tr)[:, 1]
  150|     p_te = clf.predict_proba(X_te)[:, 1]
  151|     return {
  152|         "auc_train": float(roc_auc_score(y_tr, p_tr)),
  153|         "auc_test": float(roc_auc_score(y_te, p_te)),
  154|         "n_train": int(len(y_tr)),
  155|         "n_test": int(len(y_te)),
  156|         "base_test": float(y_te.mean()),
  157|         "n_features": int(X.shape[1]),
  158|         "categories": [str(c) for c in enc.categories_[0]],
  159|     }

### scripts.research.jse001_crt_context_join:multiclass_ovr_macro_auc  (scripts/research/jse001_crt_context_join.py:162-182)
  162| def multiclass_ovr_macro_auc(engine_state: pd.Series, y_state: pd.Series, train_idx, test_idx, targets) -> dict:
  163|     """One-vs-rest macro AUC across target joint states from engine_state only."""
  164|     enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
  165|     X = enc.fit_transform(engine_state.astype(str).to_frame())
  166|     X_tr, X_te = X[train_idx], X[test_idx]
  167|     aucs = {}
  168|     for t in targets:
  169|         y = (y_state == t).astype(int).to_numpy()
  170|         y_tr, y_te = y[train_idx], y[test_idx]
  171|         if len(np.unique(y_tr)) < 2 or len(np.unique(y_te)) < 2:
  172|             aucs[t] = None
  173|             continue
  174|         clf = LogisticRegression(max_iter=1000, solver="lbfgs")
  175|         clf.fit(X_tr, y_tr)
  176|         p_te = clf.predict_proba(X_te)[:, 1]
  177|         aucs[t] = float(roc_auc_score(y_te, p_te))
  178|     vals = [v for v in aucs.values() if v is not None]
  179|     return {
  180|         "per_state_auc_test": aucs,
  181|         "macro_auc_test": float(np.mean(vals)) if vals else None,
  182|     }
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): y_joint_state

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


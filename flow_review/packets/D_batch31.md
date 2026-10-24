EPIC-86 TIER D batch 31 (wave D1): 4 flows, ~1345 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0185 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0185 (tier D) - root scripts.analysis.run_crt_trace_workflow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> preflight -> run_stage -> summarize_survey -> summarize_locate -> summarize_prove -> write_index
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_crt_trace_workflow:main  (scripts/analysis/run_crt_trace_workflow.py:306-365)
  306| def main(argv: list[str] | None = None) -> int:
  307|     ap = argparse.ArgumentParser(description=__doc__,
  308|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  309|     ap.add_argument("--instrument", default=DEFAULT_INSTRUMENT)
  310|     ap.add_argument("--corpus", type=Path, default=None,
  311|                     help="CSV or XLSX; defaults to data/mt5/<INSTRUMENT>_M15.csv")
  312|     ap.add_argument("--arms", default="A0,A1,A2,A3")
  313|     ap.add_argument("--prove-arms", default="A0,A3",
  314|                     help="arms to render episode proofs for (a subset of --arms)")
  315|     ap.add_argument("--overlay", choices=("all", "events", "none"), default="events")
  316|     ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
  317|     args = ap.parse_args(argv or sys.argv[1:])
  318| 
  319|     instrument = args.instrument.upper()
  320|     corpus = (args.corpus or (ROOT / "data" / "mt5" / f"{instrument}_M15.csv")).resolve()
  321| 
  322|     info = preflight(instrument, corpus)
  323| 
  324|     stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  325|     out_dir = args.output_dir / f"{instrument}_{stamp}"
  326|     out_dir.mkdir(parents=True, exist_ok=True)
  327|     corpus_flag = "--xlsx" if corpus.suffix.lower() in (".xlsx", ".xlsm") else "--csv"
  328| 
  329|     d1 = run_stage("1/3 SURVEY", S1_SURVEY,
  330|                    ["--instrument", instrument, corpus_flag, str(corpus),
  331|                     "--overlay", args.overlay, "--output-dir", str(out_dir / "stage_1_survey")],
  332|                    out_dir / "stage_1_survey")
  333|     d2 = run_stage("2/3 LOCATE", S2_LOCATE,
  334|                    ["--instrument", instrument, corpus_flag, str(corpus),
  335|                     "--arms", args.arms, "--output-dir", str(out_dir / "stage_2_locate")],
  336|                    out_dir / "stage_2_locate")
  337|     d3 = run_stage("3/3 PROVE", S3_PROVE,
  338|                    ["--instrument", instrument, corpus_flag, str(corpus),
  339|                     "--arms", args.prove_arms, "--output-dir", str(out_dir / "stage_3_prove")],
  340|                    out_dir / "stage_3_prove")
  341| 
  342|     stages = {
  343|         "survey": f"stage_1_survey/{d1.name}",
  344|         "locate": f"stage_2_locate/{d2.name}",
  345|         "prove": f"stage_3_prove/{d3.name}",
  346|     }
  347|     summ = {"survey": summarize_survey(d1), "locate": summarize_locate(d2),
  348|             "prove": summarize_prove(d3)}
  349|     write_index(out_dir, info, stages, summ)
  350| 
  351|     with open(out_dir / "workflow.json", "w", encoding="utf-8") as fh:
  352|         json.dump({"preflight": info, "stages": stages, "summary": summ}, fh,
  353|                   indent=2, default=str)
  354| 
  355|     logger.info("workflow complete -> %s", out_dir.relative_to(ROOT))
  356|     print()
  357|     print(f"  instrument : {instrument}")
  358|     print(f"  bars       : {summ['survey']['bars']:,}  RETESTs: {summ['survey']['retests']}")
  359|     for r in summ["locate"]["arms"]:
  360|         print(f"  {r['arm']:3} passed={r['session_passed']:<3} "
  361|               f"build_failed={r['trade_build_failed']:<3} trades={r['trades']}")
  362|     for r in summ["prove"]["parity"]:
  363|         print(f"  parity {r['arm']} {r['ts']} |delta|={r['delta_sl']:.3e} {r['verdict']}")
  364|     print(f"\n-> {(out_dir / 'INDEX.md').relative_to(ROOT)}")
  365|     return 0

### scripts.analysis.run_crt_trace_workflow:preflight  (scripts/analysis/run_crt_trace_workflow.py:70-115)
   70| def preflight(instrument: str, corpus: Path) -> dict[str, Any]:
   71|     """Fail before any replay, naming the cause. Never half-run."""
   72|     try:
   73|         cfg = load_prod_config_from_registry(get_active_version(), instrument)
   74|     except Exception as exc:
   75|         raise SystemExit(
   76|             f"PREFLIGHT FAILED: config does not resolve for instrument {instrument!r}: "
   77|             f"{type(exc).__name__}: {exc}"
   78|         )
   79|     if not corpus.exists():
   80|         raise SystemExit(f"PREFLIGHT FAILED: corpus not found for {instrument}: {corpus}")
   81| 
   82|     if corpus.suffix.lower() in (".xlsx", ".xlsm"):
   83|         candles, _ = S1_SURVEY.load_from_xlsx(corpus)
   84|     else:
   85|         candles, _ = S1_SURVEY.load_from_csv(corpus)
   86|     if not candles:
   87|         raise SystemExit(f"PREFLIGHT FAILED: corpus {corpus} contains no candles")
   88| 
   89|     windows = {k: [v[0].strftime("%H:%M"), v[1].strftime("%H:%M")]
   90|                for k, v in cfg.session_windows.items()}
   91|     # Surface the dead-token class directly: an allowed session with no window can never match.
   92|     unmatched = [s for s in cfg.allowed_sessions if s.upper() not in
   93|                  {k.upper() for k in cfg.session_windows}]
   94| 
   95|     info = {
   96|         "instrument": instrument,
   97|         "active_version": get_active_version(),
   98|         "corpus": str(corpus.relative_to(ROOT)) if corpus.is_relative_to(ROOT) else str(corpus),
   99|         "corpus_sha256": S1_SURVEY._sha256(corpus),
  100|         "bars": len(candles),
  101|         "first_timestamp": candles[0].timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  102|         "last_timestamp": candles[-1].timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  103|         "allowed_sessions": list(cfg.allowed_sessions),
  104|         "session_windows": windows,
  105|         "sl_atr_buffer": float(cfg.sl_atr_buffer),
  106|         "body_ratio_min": float(cfg.body_ratio_min),
  107|         "unmatchable_allowed_sessions": unmatched,
  108|         "config_invariance_note": CONFIG_INVARIANCE_NOTE,
  109|     }
  110|     logger.info("preflight OK — %s, %d bars, %s -> %s", instrument, info["bars"],
  111|                 info["first_timestamp"], info["last_timestamp"])
  112|     if unmatched:
  113|         logger.warning("allowed_sessions %s have NO window and can never match (dead tokens)",
  114|                        unmatched)
  115|     return info

### scripts.analysis.run_crt_trace_workflow:run_stage  (scripts/analysis/run_crt_trace_workflow.py:121-140)
  121| def run_stage(label: str, module, argv: list[str], stage_dir: Path) -> Path:
  122|     """Call a stage's main(argv) in-process. Abort the workflow on any failure."""
  123|     logger.info("[%s] %s ...", label, module.__name__)
  124|     stage_dir.mkdir(parents=True, exist_ok=True)
  125|     before = {p.name for p in stage_dir.iterdir() if p.is_dir()}
  126|     try:
  127|         rc = module.main(argv)
  128|     except Exception as exc:
  129|         traceback.print_exc()
  130|         raise SystemExit(
  131|             f"WORKFLOW ABORTED at {label} ({module.__name__}): {type(exc).__name__}: {exc}\n"
  132|             f"A partial workflow is not a complete one — nothing downstream was run."
  133|         )
  134|     if rc != 0:
  135|         raise SystemExit(f"WORKFLOW ABORTED at {label} ({module.__name__}): exit code {rc}")
  136| 
  137|     created = [p for p in stage_dir.iterdir() if p.is_dir() and p.name not in before]
  138|     if not created:
  139|         raise SystemExit(f"WORKFLOW ABORTED at {label}: stage produced no output directory")
  140|     return sorted(created)[-1]

### scripts.analysis.run_crt_trace_workflow:summarize_survey  (scripts/analysis/run_crt_trace_workflow.py:146-154)
  146| def summarize_survey(d: Path) -> dict[str, Any]:
  147|     man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
  148|     return {
  149|         "bars": man["corpus"]["bars"],
  150|         "warmup_complete_bars": man["features"]["warmup_complete_bars"],
  151|         "state_counts": man["states"]["state_after_counts"],
  152|         "action_counts": man["states"]["action_counts"],
  153|         "retests": man["states"]["action_counts"].get("RETEST_CONFIRMED", 0),
  154|     }

### scripts.analysis.run_crt_trace_workflow:summarize_locate  (scripts/analysis/run_crt_trace_workflow.py:157-173)
  157| def summarize_locate(d: Path) -> dict[str, Any]:
  158|     rates = json.loads((d / "rates.json").read_text(encoding="utf-8"))
  159|     funnel = pd.read_csv(d / "funnel.csv")
  160|     rows = []
  161|     for r in rates["rates"]:
  162|         arm = r["arm"]
  163|         g = funnel[funnel.arm == arm].set_index("stage_key")["count"].to_dict()
  164|         rows.append({
  165|             "arm": arm, "label": r["label"],
  166|             "retests": r["retest_confirmed"]["count"],
  167|             "reached_session": r["reached_session"],
  168|             "session_passed": r["session_passed"],
  169|             "trade_build_failed": int(g.get("trade_build_failed", 0)),
  170|             "trades": r["trade_opened"]["count"],
  171|             "days_between_trades": r["trade_opened"]["calendar_days_between"],
  172|         })
  173|     return {"arms": rows}

### scripts.analysis.run_crt_trace_workflow:summarize_prove  (scripts/analysis/run_crt_trace_workflow.py:176-193)
  176| def summarize_prove(d: Path) -> dict[str, Any]:
  177|     if not (d / "episodes.json").exists():
  178|         return {"episodes": [], "parity": []}
  179|     eps = json.loads((d / "episodes.json").read_text(encoding="utf-8"))["episodes"]
  180|     parity = []
  181|     for e in eps:
  182|         g = (e.get("bars") or [{}])[-1].get("geometry") or {}
  183|         if g.get("parity"):
  184|             parity.append({
  185|                 "arm": e["arm"], "ts": e["terminal_ts"], "direction": e["direction"],
  186|                 "sl_engine": g["engine"]["sl"], "sl_trace": g["sl"],
  187|                 "delta_sl": g["parity"]["delta_sl"], "verdict": g["parity"]["verdict"],
  188|             })
  189|     return {
  190|         "episodes": [{"arm": e["arm"], "ts": e["terminal_ts"], "direction": e["direction"],
  191|                       "terminal": e["terminal_action"]} for e in eps],
  192|         "parity": parity,
  193|     }

### scripts.analysis.run_crt_trace_workflow:write_index  (scripts/analysis/run_crt_trace_workflow.py:199-300)
  199| def write_index(out_dir: Path, info: dict, stages: dict, summ: dict) -> None:
  200|     L = [f"# CRT trace workflow — {info['instrument']}", ""]
  201|     L.append(f"Generated {datetime.now(timezone.utc).isoformat()} · "
  202|              f"active config `{info['active_version']}` · read-only")
  203|     L.append("")
  204| 
  205|     L.append("## Preflight")
  206|     L.append("")
  207|     L.append(f"- corpus `{info['corpus']}` (sha256 `{info['corpus_sha256'][:12]}…`)")
  208|     L.append(f"- **{info['bars']:,} bars**, {info['first_timestamp']} → {info['last_timestamp']} "
  209|              f"(broker-server time, F-066)")
  210|     L.append(f"- `allowed_sessions` = {info['allowed_sessions']}")
  211|     L.append(f"- `session_windows` = {info['session_windows']}")
  212|     L.append(f"- `sl_atr_buffer` = {info['sl_atr_buffer']} · "
  213|              f"`body_ratio_min` = {info['body_ratio_min']}")
  214|     if info["unmatchable_allowed_sessions"]:
  215|         L.append(f"- ⚠ **dead tokens**: {info['unmatchable_allowed_sessions']} are in "
  216|                  f"`allowed_sessions` but have no window — they can never match.")
  217|     L.append(f"- {info['config_invariance_note']}")
  218|     L.append("")
  219| 
  220|     s = summ["survey"]
  221|     L.append("## [1/3] SURVEY — what happened")
  222|     L.append("")
  223|     L.append(f"{s['bars']:,} bars · {s['warmup_complete_bars']:,} warmup-complete · "
  224|              f"**{s['retests']} RETEST_CONFIRMED**")
  225|     L.append("")
  226|     L.append(f"States: `{s['state_counts']}`")
  227|     L.append("")
  228|     L.append(f"Actions: `{s['action_counts']}`")
  229|     L.append("")
  230|     if s["retests"] == 0:
  231|         L.append("> **No RETESTs in this corpus.** Stages 2 and 3 have nothing to explain — this "
  232|                  "is a real finding about the window, not an error. Widen the corpus or pick a "
  233|                  "different instrument.")
  234|         L.append("")
  235|     L.append(f"Artifacts: [`trace.csv`]({stages['survey']}/trace.csv) · "
  236|              f"[`trace.jsonl`]({stages['survey']}/trace.jsonl) · "
  237|              f"[`manifest.json`]({stages['survey']}/manifest.json)")
  238|     L.append("")
  239| 
  240|     L.append("## [2/3] LOCATE — where it dies")
  241|     L.append("")
  242|     L.append("| arm | setup | RETESTs | reached session | passed | build failed | trades | days/trade |")
  243|     L.append("|---|---|---|---|---|---|---|---|")
  244|     for r in summ["locate"]["arms"]:
  245|         L.append(f"| {r['arm']} | {r['label']} | {r['retests']} | {r['reached_session']} | "
  246|                  f"{r['session_passed']} | {r['trade_build_failed']} | {r['trades']} | "
  247|                  f"{r['days_between_trades'] or '—'} |")
  248|     L.append("")
  249|     L.append(f"Artifacts: [`funnel.csv`]({stages['locate']}/funnel.csv) · "
  250|              f"[`rejections.csv`]({stages['locate']}/rejections.csv) · "
  251|              f"[`hour_profile.csv`]({stages['locate']}/hour_profile.csv) · "
  252|              f"[`events.csv`]({stages['locate']}/events.csv) · "
  253|              f"[`summary.md`]({stages['locate']}/summary.md)")
  254|     L.append("")
  255| 
  256|     p = summ["prove"]
  257|     L.append("## [3/3] PROVE — exactly which numbers")
  258|     L.append("")
  259|     if not p["episodes"]:
  260|         L.append("> No episodes reached a terminal decision worth proving.")
  261|     else:
  262|         L.append("| arm | timestamp | dir | terminal |")
  263|         L.append("|---|---|---|---|")
  264|         for e in p["episodes"]:
  265|             L.append(f"| {e['arm']} | {e['ts']} | {e['direction']} | `{e['terminal']}` |")
  266|         L.append("")
  267|         if p["parity"]:
  268|             L.append("**Engine-parity** (`DERIVED` vs `ENGINE`, never collapsed):")
  269|             L.append("")
  270|             L.append("| arm | timestamp | dir | sl_engine | sl_trace | \\|delta\\| | verdict |")
  271|             L.append("|---|---|---|---|---|---|---|")
  272|             for r in p["parity"]:
  273|                 L.append(f"| {r['arm']} | {r['ts']} | {r['direction']} | {r['sl_engine']} | "
  274|                          f"{r['sl_trace']:.7f} | {r['delta_sl']:.3e} | **{r['verdict']}** |")
  275|             L.append("")
  276|     L.append(f"Artifacts: [`journeys.md`]({stages['prove']}/journeys.md) · "
  277|              f"[`operands.csv`]({stages['prove']}/operands.csv) · "
  278|              f"[`bars.csv`]({stages['prove']}/bars.csv) · "
  279|              f"[`episodes.json`]({stages['prove']}/episodes.json)")
  280|     L.append("")
  281|     L.append("---")
  282|     L.append("")
  283|     L.append("> **Scope.** Descriptive. This workflow explains engine behavior and surfaces "
  284|              "defects; it grants no authority to change the SL rule, the session windows, the "
  285|              "RETEST acceptance rule, or any config. Anything here that warrants a behavior "
  286|              "change is a separate, separately authorized decision.")
  287|     L.append("")
  288|     L.append("Method: [`CRT_TRACE_WORKFLOW.md`](../../../scripts/analysis/CRT_TRACE_WORKFLOW.md)")
  289| 
  290|     text = "\n".join(L)
  291|     (out_dir / "INDEX.md").write_text(text, encoding="utf-8")
  292| 
  293|     # No dead links: every relative artifact path in the index must exist on disk.
  294|     import re as _re
  295|     missing = [
  296|         m for m in _re.findall(r"\]\((stage_\d_[^)]+)\)", text)
  297|         if not (out_dir / m).exists()
  298|     ]
  299|     if missing:
  300|         raise SystemExit(f"INDEX.md references {len(missing)} missing artifact(s): {missing}")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.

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


============================== PACKET D-0186 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0186 (tier D) - root scripts.analysis.run_gaussian_xauusd_2m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_gaussian_xauusd_2m:main  (scripts/analysis/run_gaussian_xauusd_2m.py:79-402)
   79| def main() -> int:
   80|     from data_ingestion.xauusd_phase1_candidate import (
   81|         PHASE1_SHA256,
   82|         PHASE1_STATUS,
   83|         guard_xauusd_csv_path,
   84|     )
   85|     from engines.ema_momentum_kernel import EmaMomentumKernel
   86|     from features.feature_pipeline import FeaturePipeline
   87|     from features.feature_schema import (
   88|         CANONICAL_FEATURE_ORDER,
   89|         FEATURE_ORDER_HASH,
   90|         SCHEMA_HASH,
   91|     )
   92|     from features.gaussian_schema_contract import extract_model_feature_vector
   93|     from training.trainer import load_gaussian_model
   94| 
   95|     OUT_DIR.mkdir(parents=True, exist_ok=True)
   96|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   97| 
   98|     corpus = Path(guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", "XAUUSD"))
   99|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  100|     df = _corpus_load(corpus, sequence_check=False).frame()
  101|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  102|     corpus_sha = _sha256_file(corpus)
  103| 
  104|     print(f"corpus rows={len(df)} range={df.timestamp.iloc[0]} .. {df.timestamp.iloc[-1]}")
  105|     print(f"corpus sha256={corpus_sha[:16]}... phase1_status={PHASE1_STATUS}")
  106| 
  107|     end = df["timestamp"].max()
  108|     start = end - pd.DateOffset(months=2)
  109|     mask = (df["timestamp"] >= start) & (df["timestamp"] <= end)
  110|     print(f"2m window: {start} .. {end}  n={int(mask.sum())}")
  111| 
  112|     print("building features on full corpus (warmup)...")
  113|     pipe = FeaturePipeline(df)
  114|     enriched, vectors = pipe.run()
  115|     print(f"enriched={len(enriched)} vectors={vectors.shape}")
  116| 
  117|     if "timestamp" not in enriched.columns:
  118|         raise RuntimeError("FeaturePipeline output missing timestamp column")
  119|     enr_ts = pd.to_datetime(enriched["timestamp"])
  120|     enr_mask = (enr_ts >= start) & (enr_ts <= end)
  121|     window_df = enriched.loc[enr_mask].reset_index(drop=True)
  122|     print(
  123|         f"window enriched rows={len(window_df)} "
  124|         f"ts={window_df.timestamp.iloc[0]} .. {window_df.timestamp.iloc[-1]}"
  125|     )
  126| 
  127|     cols = [c for c in CANONICAL_FEATURE_ORDER if c in window_df.columns]
  128|     records = window_df[cols].to_dict(orient="records")
  129|     timestamps = [str(t) for t in window_df["timestamp"].tolist()]
  130| 
  131|     candidates = [
  132|         {
  133|             "version": "p5_20260524T120449",
  134|             "instrument_trained": "BNBUSDT",
  135|             "registry_active": True,
  136|             "path": "models/BNBUSDT/bnbusdt_balanced_20260524/gaussian_p5_20260524T120449.json",
  137|             "primary": True,
  138|         },
  139|         {
  140|             "version": "v5_auto_2026_06_eth",
  141|             "instrument_trained": "ETHUSDT",
  142|             "registry_active": True,
  143|             "path": "models/ETHUSDT/20260519_113806/gaussian_v5_auto_2026_06_eth.json",
  144|             "primary": False,
  145|         },
  146|         {
  147|             "version": "v6_2026_05_eur",
  148|             "instrument_trained": "EURUSD",
  149|             "registry_active": False,
  150|             "path": "models/EURUSD/20260519_002117/gaussian_v6_2026_05_eur.json",
  151|             "primary": False,
  152|         },
  153|     ]
  154| 
  155|     model_reports = []
  156|     score_table: dict = {"timestamp": timestamps}
  157| 
  158|     for cand in candidates:
  159|         p = Path(cand["path"])
  160|         rep = {
  161|             "version": cand["version"],
  162|             "instrument_trained": cand["instrument_trained"],
  163|             "registry_active": cand["registry_active"],
  164|             "path": cand["path"],
  165|             "path_exists": p.exists(),
  166|             "primary_report": cand["primary"],
  167|             "target_instrument": "XAUUSD",
  168|             "cross_instrument_note": (
  169|                 "No XAUUSD Gaussian checkpoint in registry; "
  170|                 "scoring is cross-instrument application of trained NB"
  171|             ),
  172|         }
  173|         if not p.exists():
  174|             rep["status"] = "MISSING_CHECKPOINT"
  175|             model_reports.append(rep)
  176|             print(f"MISSING {cand['version']}")
  177|             continue
  178| 
  179|         rep["sha256"] = _sha256_file(p)
  180|         mf = cand["path"].replace("\\", "/")
  181|         if mf.startswith("models/"):
  182|             mf = mf[len("models/") :]
  183|         try:
  184|             model, scaler, meta = load_gaussian_model(mf)
  185|         except Exception as e:
  186|             rep["status"] = "LOAD_FAIL"
  187|             rep["error"] = f"{type(e).__name__}: {e}"
  188|             model_reports.append(rep)
  189|             print(f"LOAD_FAIL {cand['version']}: {e}")
  190|             continue
  191| 
  192|         schema_resolved = list((meta or {}).get("feature_schema_resolved") or [])
  193|         schema_alignment = (meta or {}).get("schema_alignment")
  194|         name_anchored = bool((meta or {}).get("name_anchored"))
  195|         bundle = json.loads(p.read_text(encoding="utf-8"))
  196|         schema_saved = list(bundle.get("feature_schema") or [])
  197|         order = schema_resolved or schema_saved
  198| 
  199|         rep.update(
  200|             {
  201|                 "status": "LOADED",
  202|                 "model_n_features": getattr(model, "n_features", None),
  203|                 "schema_alignment": schema_alignment,
  204|                 "name_anchored": name_anchored,
  205|                 "feature_schema_resolved_dim": len(schema_resolved),
  206|                 "feature_schema_saved_dim": len(schema_saved),
  207|                 "feature_order_hash_bundle": bundle.get("feature_order_hash"),
  208|                 "feature_order_hash_runtime": FEATURE_ORDER_HASH,
  209|                 "hash_match_runtime": bundle.get("feature_order_hash")
  210|                 == FEATURE_ORDER_HASH,
  211|             }
  212|         )
  213| 
  214|         scores = np.full(len(records), np.nan)
  215|         expected_rrs = np.full(len(records), np.nan)
  216|         confs = np.full(len(records), np.nan)
  217|         exceptions = 0
  218|         fallback = 0
  219|         reasons: Counter = Counter()
  220|         first_err = None
  221| 
  222|         for i, feat in enumerate(records):
  223|             try:
  224|                 vec = extract_model_feature_vector(feat, order)
  225|                 if len(vec) != model.n_features:
  226|                     fallback += 1
  227|                     scores[i] = 0.5
  228|                     reasons["dim_mismatch"] += 1
  229|                     continue
  230|                 scaled = scaler.transform_one(vec)
  231|                 expected_rr, confidence, _probs = model.predict_expected_rr(scaled)
  232|                 sc = 1.0 / (1.0 + math.exp(-float(expected_rr)))
  233|                 scores[i] = max(0.0, min(1.0, sc))
  234|                 expected_rrs[i] = float(expected_rr)
  235|                 confs[i] = float(confidence)
  236|                 reasons["ml_gaussian"] += 1
  237|             except Exception as e:
  238|                 exceptions += 1
  239|                 reasons[type(e).__name__] += 1
  240|                 if first_err is None:
  241|                     first_err = f"{type(e).__name__}: {e}"
  242| 
  243|         rep["runtime"] = {
  244|             "n_rows": len(records),
  245|             "exceptions": exceptions,
  246|             "fallback_dim_mismatch": fallback,
  247|             "reason_counts": dict(reasons),
  248|             "first_error": first_err,
  249|             "extract_path": "name_anchored_extract",
  250|         }
  251|         rep["score_stats"] = _stats(scores)
  252|         rep["expected_rr_stats"] = _stats(expected_rrs)
  253|         rep["confidence_stats"] = _stats(confs)
  254|         rep["status"] = "EXECUTED" if exceptions == 0 else "EXECUTED_WITH_ERRORS"
  255|         if rep["score_stats"].get("is_constant"):
  256|             rep["note_constant"] = "scores constant — zero discrimination on this window"
  257|         if (
  258|             rep["score_stats"].get("frac_ge_0_99") is not None
  259|             and rep["score_stats"]["frac_ge_0_99"] > 0.9
  260|         ):
  261|             rep["note_saturated"] = "scores saturated near 1.0 on majority of bars"
  262| 
  263|         score_table[f"score_{cand['version']}"] = [
  264|             None if not np.isfinite(x) else round(float(x), 6) for x in scores
  265|         ]
  266|         score_table[f"expected_rr_{cand['version']}"] = [
  267|             None if not np.isfinite(x) else round(float(x), 6) for x in expected_rrs
  268|         ]
  269|         model_reports.append(rep)
  270|         print(
  271|             f"EXECUTED {cand['version']} n={len(records)} "
  272|             f"mean={rep['score_stats'].get('mean')} "
  273|             f"std={rep['score_stats'].get('std')} "
  274|             f"exceptions={exceptions} fallback={fallback}"
  275|         )
  276| 
  277|     print("running live heuristic gaussian (reference, not trained)...")
  278|     h_eng = EmaMomentumKernel(
  279|         {"instrument": "XAUUSD"}, instrument="XAUUSD", preload_registry=True
  280|     )
  281|     h_scores = np.full(len(records), np.nan)
  282|     h_reasons: Counter = Counter()
  283|     h_exc = 0
  284|     for i, feat in enumerate(records):
  285|         try:
  286|             out = h_eng.compute(feat, candle_idx=i)
  287|             h_scores[i] = float(out.get("score", float("nan")))
  288|             h_reasons[str(out.get("reason", ""))] += 1
  289|         except Exception:
  290|             h_exc += 1
  291|     heuristic_rep = {
  292|         "model": "EmaMomentumKernel_live",
  293|         "note": (
  294|             "LIVE fusion path when removed_selector=heuristic; "
  295|             "NOT the trained NB (F-060)"
  296|         ),
  297|         "mu": h_eng.mu,
  298|         "sigma": h_eng.sigma,
  299|         "loaded_version": h_eng._loaded_version,
  300|         "exceptions": h_exc,
  301|         "reason_counts": dict(h_reasons),
  302|         "score_stats": _stats(h_scores),
  303|     }
  304|     score_table["score_heuristic_live"] = [
  305|         None if not np.isfinite(x) else round(float(x), 6) for x in h_scores
  306|     ]
  307|     print(
  308|         f"HEURISTIC mean={heuristic_rep['score_stats'].get('mean')} "
  309|         f"std={heuristic_rep['score_stats'].get('std')}"
  310|     )
  311| 
  312|     scores_csv = OUT_DIR / f"gaussian_scores_xauusd_2m_{ts}.csv"
  313|     pd.DataFrame(score_table).to_csv(scores_csv, index=False)
  314| 
  315|     active_version = None
  316|     av = ROOT / "configs" / "production" / "ACTIVE_VERSION"
  317|     if av.exists():
  318|         active_version = av.read_text(encoding="utf-8").strip()
  319| 
  320|     manifest = {
  321|         "run_id": f"gaussian_xauusd_2m_{ts}",
  322|         "timestamp_utc": ts,
  323|         "task": "Run trained Gaussian NB on XAUUSD ~2 months M15; record output",
  324|         "authority": (
  325|             "OBSERVATION_ONLY — no promote / no config edit / no economic claim"
  326|         ),
  327|         "instrument": "XAUUSD",
  328|         "timeframe": "M15",
  329|         "active_config": active_version,
  330|         "corpus": {
  331|             "path": str(corpus).replace("\\", "/"),
  332|             "sha256": corpus_sha,
  333|             "phase1_pin": PHASE1_SHA256,
  334|             "phase1_status": PHASE1_STATUS,
  335|             "full_rows": int(len(df)),
  336|             "full_range": [str(df.timestamp.iloc[0]), str(df.timestamp.iloc[-1])],
  337|         },
  338|         "window": {
  339|             "definition": (
  340|                 "trailing 2 calendar months from corpus end "
  341|                 "(export_xauusd_window DEFAULT_MONTHS=2)"
  342|             ),
  343|             "named_export_file": WINDOW_NOTE,
  344|             "start": str(start),
  345|             "end": str(end),
  346|             "n_bars_raw_mask": int(mask.sum()),
  347|             "n_bars_scored": len(records),
  348|             "ts_first_scored": timestamps[0] if timestamps else None,
  349|             "ts_last_scored": timestamps[-1] if timestamps else None,
  350|         },
  351|         "feature_pipeline": {
  352|             "schema_hash": SCHEMA_HASH,
  353|             "feature_order_hash": FEATURE_ORDER_HASH,
  354|             "canonical_dim": len(CANONICAL_FEATURE_ORDER),
  355|             "warmup": "features built on FULL frozen corpus, then 2m slice applied",
  356|             "vector_shape_full": list(vectors.shape),
  357|         },
  358|         "registry_note": {
  359|             "xauusd_active_gaussian": None,
  360|             "active_map": {
  361|                 "ETHUSDT": "v5_auto_2026_06_eth",
  362|                 "BNBUSDT": "p5_20260524T120449",
  363|             },
  364|             "live_removed_selector": "heuristic (trained NB not on spine; F-060)",
  365|         },
  366|         "trained_models": model_reports,
  367|         "live_heuristic_reference": heuristic_rep,
  368|         "artifacts": {
  369|             "scores_csv": str(scores_csv).replace("\\", "/"),
  370|         },
  371|         "interpretation_guardrails": [
  372|             "No XAUUSD-trained Gaussian exists; scores are cross-instrument "
  373|             "application of BNB/ETH/EUR checkpoints.",
  374|             "Descriptive stats only — NOT economic validation, NOT promote "
  375|             "authority (§6.5).",
  376|             "Live spine uses EmaMomentumKernel, not these trained "
  377|             "checkpoints (removed_selector=heuristic).",
  378|             "Labels/training of NB artifacts are F-022 contaminated (F-060) — "
  379|             "research/docs only.",
  380|         ],
  381|     }
  382| 
  383|     manifest_path = OUT_DIR / f"gaussian_xauusd_2m_manifest_{ts}.json"
  384|     latest_path = OUT_DIR / "gaussian_xauusd_2m_LATEST.json"
  385|     for path in (manifest_path, latest_path):
  386|         manifest["artifacts"]["manifest_json"] = str(manifest_path).replace("\\", "/")
  387|         manifest["artifacts"]["latest_json"] = str(latest_path).replace("\\", "/")
  388|         path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  389| 
  390|     print("--- DONE ---")
  391|     print(f"manifest: {manifest_path}")
  392|     print(f"scores:   {scores_csv}")
  393|     print(f"latest:   {latest_path}")
  394|     for m in model_reports:
  395|         summary = {
  396|             k: m[k]
  397|             for k in ("version", "status", "score_stats", "runtime")
  398|             if k in m
  399|         }
  400|         print(json.dumps(summary, indent=2, default=str))
  401|     print("heuristic", json.dumps(heuristic_rep["score_stats"], indent=2))
  402|     return 0

### scripts.analysis.run_gaussian_xauusd_2m:_stats  (scripts/analysis/run_gaussian_xauusd_2m.py:50-76)
   50| def _stats(arr) -> dict:
   51|     a = np.asarray(arr, dtype=np.float64)
   52|     finite = a[np.isfinite(a)]
   53|     if finite.size == 0:
   54|         return {"n": int(a.size), "n_finite": 0, "n_nan": int(a.size)}
   55|     return {
   56|         "n": int(a.size),
   57|         "n_finite": int(finite.size),
   58|         "n_nan": int(a.size - finite.size),
   59|         "mean": float(finite.mean()),
   60|         "std": float(finite.std()),
   61|         "min": float(finite.min()),
   62|         "max": float(finite.max()),
   63|         "p01": float(np.percentile(finite, 1)),
   64|         "p10": float(np.percentile(finite, 10)),
   65|         "p50": float(np.percentile(finite, 50)),
   66|         "p90": float(np.percentile(finite, 90)),
   67|         "p99": float(np.percentile(finite, 99)),
   68|         "n_unique_6dp": int(np.unique(np.round(finite, 6)).size),
   69|         "is_constant": bool(finite.std() < 1e-12),
   70|         "frac_ge_0_99": (
   71|             float((finite >= 0.99).mean()) if finite.max() <= 1.01 else None
   72|         ),
   73|         "frac_le_0_01": (
   74|             float((finite <= 0.01).mean()) if finite.min() >= -0.01 else None
   75|         ),
   76|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2]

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


============================== PACKET D-0187 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0187 (tier D) - root scripts.analysis.run_msip_shadow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_ohlcv -> _git_commit
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_msip_shadow:main  (scripts/analysis/run_msip_shadow.py:81-251)
   81| def main(argv: list[str] | None = None) -> int:
   82|     p = argparse.ArgumentParser(description="MSIP shadow batch runner (OBSERVATION_ONLY)")
   83|     p.add_argument(
   84|         "--csv",
   85|         type=Path,
   86|         default=_ROOT / "data" / "mt5" / "XAUUSD_M15.csv",
   87|         help="OHLCV CSV (default Phase-1 XAUUSD path)",
   88|     )
   89|     p.add_argument("--symbol", default="XAUUSD")
   90|     p.add_argument("--timeframe", default="M15")
   91|     p.add_argument("--limit", type=int, default=500, help="Bar cap (default 500)")
   92|     p.add_argument("--run-id", default=None)
   93|     p.add_argument(
   94|         "--config-json",
   95|         type=Path,
   96|         default=None,
   97|         help="JSON file with msip_shadow section or full prod-like dict",
   98|     )
   99|     p.add_argument("--with-how-labels", action="store_true")
  100|     p.add_argument(
  101|         "--out-root",
  102|         type=Path,
  103|         default=_ROOT / "results" / "msip_shadow",
  104|     )
  105|     p.add_argument(
  106|         "--expected-corpus-sha256",
  107|         default="4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56",
  108|         help="Phase-1 pin; set empty to skip check",
  109|     )
  110|     args = p.parse_args(argv)
  111| 
  112|     csv_path = args.csv.resolve()
  113|     if not csv_path.is_file():
  114|         print(f"ERROR: corpus not found: {csv_path}", file=sys.stderr)
  115|         return 2
  116| 
  117|     corpus_sha = _sha256_file(csv_path)
  118|     if args.expected_corpus_sha256 and corpus_sha != args.expected_corpus_sha256:
  119|         print(
  120|             f"ERROR: corpus sha mismatch\n  got  {corpus_sha}\n"
  121|             f"  want {args.expected_corpus_sha256}",
  122|             file=sys.stderr,
  123|         )
  124|         return 3
  125| 
  126|     if args.config_json:
  127|         raw = json.loads(args.config_json.read_text(encoding="utf-8"))
  128|         if "msip_shadow" in raw:
  129|             prod_like = raw
  130|         else:
  131|             prod_like = {"msip_shadow": raw}
  132|     else:
  133|         prod_like = {
  134|             "msip_shadow": default_experimental_section(
  135|                 with_how_labels=args.with_how_labels
  136|             )
  137|         }
  138| 
  139|     cfg = load_msip_shadow_config(prod_like)
  140|     if not getattr(cfg, "enabled", False):
  141|         print("shadow disabled by config", file=sys.stderr)
  142|         return 4
  143| 
  144|     run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  145|     out_dir = args.out_root / run_id
  146|     out_dir.mkdir(parents=True, exist_ok=True)
  147|     market_path = out_dir / "market_state.jsonl"
  148|     disagree_path = out_dir / "disagreement.jsonl"
  149|     if market_path.exists():
  150|         market_path.unlink()
  151|     if disagree_path.exists():
  152|         disagree_path.unlink()
  153| 
  154|     df = _load_ohlcv(csv_path, args.limit)
  155|     pipeline = FeaturePipeline(df)
  156|     enriched, _vectors = pipeline.run()
  157| 
  158|     prov = ProvenanceContext(
  159|         config_id=cfg.config_id,
  160|         config_sha256=cfg.config_sha256,
  161|         repository_commit=_git_commit(_ROOT),
  162|         corpus_path=str(csv_path.relative_to(_ROOT)) if csv_path.is_relative_to(_ROOT) else str(csv_path),
  163|         corpus_sha256=corpus_sha,
  164|         feature_schema_hash=SCHEMA_HASH,
  165|         feature_order_hash=FEATURE_ORDER_HASH,
  166|         parity_audit_refs=[],
  167|     )
  168| 
  169|     n_complete = 0
  170|     n_partial = 0
  171|     n_total = 0
  172|     det_hashes: list[str] = []
  173| 
  174|     for i, (idx, row) in enumerate(enriched.iterrows()):
  175|         bar_features = row.to_dict()
  176|         ts = bar_features.get("timestamp", idx)
  177|         # No CRT co-run in default path — observation optional null
  178|         crt_obs = observe_crt_state({"observed": False})
  179|         vec = build_market_state(
  180|             bar_features,
  181|             cfg,
  182|             prov,
  183|             crt_obs=crt_obs if cfg.crt_phase_observation_enabled else None,
  184|             symbol=args.symbol,
  185|             timeframe=args.timeframe,
  186|             bar_timestamp=str(ts),
  187|             bar_index=int(i),
  188|         )
  189|         if vec is None:
  190|             continue
  191|         emit_jsonl(market_path, vec)
  192|         n_total += 1
  193|         if vec.status == "COMPLETE":
  194|             n_complete += 1
  195|         else:
  196|             n_partial += 1
  197|         det_hashes.append(hashlib.sha256(stable_json_bytes(vec)).hexdigest())
  198|         if cfg.emit_disagreement_events:
  199|             recs = classify_disagreements(vec, crt_state=None)
  200|             if recs:
  201|                 emit_disagreement_jsonl(disagree_path, recs)
  202| 
  203|     coverage = (n_complete / n_total) if n_total else 0.0
  204|     manifest = {
  205|         "schema_id": "MSIP_SHADOW_RUN_MANIFEST_V1",
  206|         "run_id": run_id,
  207|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  208|         "task_class": "OBSERVATION_ONLY",
  209|         "implementation_authorized": "NARROW_SHADOW_ONLY",
  210|         "affects_crt": False,
  211|         "affects_execution": False,
  212|         "symbol": args.symbol,
  213|         "timeframe": args.timeframe,
  214|         "corpus_path": prov.corpus_path,
  215|         "corpus_sha256": corpus_sha,
  216|         "config_id": cfg.config_id,
  217|         "config_sha256": cfg.config_sha256,
  218|         "feature_schema_hash": SCHEMA_HASH,
  219|         "feature_order_hash": FEATURE_ORDER_HASH,
  220|         "repository_commit": prov.repository_commit,
  221|         "bars_input_limit": args.limit,
  222|         "bars_enriched": int(len(enriched)),
  223|         "bars_emitted": n_total,
  224|         "bars_complete": n_complete,
  225|         "bars_partial": n_partial,
  226|         "coverage_complete": coverage,
  227|         "metrics": {
  228|             "COV-01": coverage,
  229|             "DET-01": "run_twice_externally",
  230|             "PROV-01": "per_bar_status",
  231|         },
  232|         "output": {
  233|             "market_state_jsonl": str(market_path.relative_to(_ROOT))
  234|             if market_path.is_relative_to(_ROOT)
  235|             else str(market_path),
  236|             "disagreement_jsonl": str(disagree_path.relative_to(_ROOT))
  237|             if disagree_path.is_relative_to(_ROOT)
  238|             else str(disagree_path),
  239|         },
  240|         "payload_sha256_chain": hashlib.sha256(
  241|             "".join(det_hashes).encode("utf-8")
  242|         ).hexdigest()
  243|         if det_hashes
  244|         else None,
  245|         "G-SHADOW-01": "NOT_EVALUATED_IN_RUNNER",
  246|         "G-MIG-01": "CLOSED",
  247|     }
  248|     man_path = out_dir / "run_manifest.json"
  249|     man_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  250|     print(json.dumps({"run_id": run_id, "coverage_complete": coverage, "bars_emitted": n_total}, indent=2))
  251|     return 0

### scripts.analysis.run_msip_shadow:_load_ohlcv  (scripts/analysis/run_msip_shadow.py:62-78)
   62| def _load_ohlcv(path: Path, limit: int | None) -> pd.DataFrame:
   63|     df = pd.read_csv(path)
   64|     # normalize columns
   65|     cols = {c.lower(): c for c in df.columns}
   66|     rename = {}
   67|     for want in ("timestamp", "open", "high", "low", "close", "volume"):
   68|         for k, orig in cols.items():
   69|             if k == want or k.replace(" ", "_") == want:
   70|                 rename[orig] = want
   71|                 break
   72|     df = df.rename(columns=rename)
   73|     if "timestamp" not in df.columns:
   74|         # try first column
   75|         df = df.rename(columns={df.columns[0]: "timestamp"})
   76|     if limit is not None:
   77|         df = df.iloc[: int(limit)].copy()
   78|     return df

### scripts.analysis.run_msip_shadow:_git_commit  (scripts/analysis/run_msip_shadow.py:47-59)
   47| def _git_commit(root: Path) -> str | None:
   48|     head = root / ".git" / "HEAD"
   49|     if not head.is_file():
   50|         return None
   51|     try:
   52|         ref = head.read_text(encoding="utf-8").strip()
   53|         if ref.startswith("ref:"):
   54|             ref_path = root / ".git" / ref.split(" ", 1)[1].strip()
   55|             if ref_path.is_file():
   56|                 return ref_path.read_text(encoding="utf-8").strip()[:40]
   57|         return ref[:40]
   58|     except Exception:
   59|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- msip.interpretation_config:default_experimental_section  src/msip/interpretation_config.py:291  `def default_experimental_section(`  - Build a minimal experimental msip_shadow section (not production CRT config).
- msip.interpretation_config:load_msip_shadow_config  src/msip/interpretation_config.py:229  `def load_msip_shadow_config(prod_cfg: Mapping[str, Any]) -> MsipShadowConfig | Disabled:`  - Load msip_shadow from a production-like config dict.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- msip.shadow_emitter:observe_crt_state  src/msip/shadow_emitter.py:43  `def observe_crt_state(snapshot: Mapping[str, Any]) -> CrtPhaseObservation:`  - Pure read of a CRT observation snapshot — must not mutate anything.
- msip.shadow_emitter:build_market_state  src/msip/shadow_emitter.py:121  `def build_market_state(`  - Assemble one MarketStateVector from FeaturePipeline row + HOW config.
- msip.shadow_emitter:emit_jsonl  src/msip/shadow_emitter.py:285  `def emit_jsonl(path: Path, vector: MarketStateVector) -> None:`  - Append one vector as a JSON line (stable key order). Side effect: file I/O only.
- msip.shadow_emitter:stable_json_bytes  src/msip/shadow_emitter.py:294  `def stable_json_bytes(vector: MarketStateVector) -> bytes:`  - Deterministic serialization for DET-01 comparisons.
- msip.disagreement:classify_disagreements  src/msip/disagreement.py:43  `def classify_disagreements(`  - Emit zero or more disagreement records for one bar (no CRT mutation).
- msip.disagreement:emit_disagreement_jsonl  src/msip/disagreement.py:119  `def emit_disagreement_jsonl(path: Path, records: list[DisagreementRecord]) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], msip.shadow_emitter.ProvenanceContext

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


============================== PACKET D-0188#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0188#1/2 (tier D) - root scripts.analysis.run_rr_xauusd_2m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_v3_order -> extract_v3_vector -> raw_ml_path -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_rr_xauusd_2m:main  (scripts/analysis/run_rr_xauusd_2m.py:188-592)  [WINDOW 188-537 of a 405-line function: names defined above line 188 are out of view - list them under Need to see, do not guess]
  188| def main() -> int:
  189|     from config_layer.rr.rr_fusion import RRFusionLayer
  190|     from config_layer.rr.rr_trained import NanoInferenceEngine
  191|     from data_ingestion.xauusd_phase1_candidate import (
  192|         PHASE1_SHA256,
  193|         PHASE1_STATUS,
  194|         guard_xauusd_csv_path,
  195|     )
  196|     from engines.ema_momentum_kernel import EmaMomentumKernel
  197|     from engines.candle_commitment import CandleCommitment
  198|     from features.feature_pipeline import FeaturePipeline
  199|     from features.feature_schema import (
  200|         CANONICAL_FEATURE_DIM,
  201|         CANONICAL_FEATURE_ORDER,
  202|         FEATURE_ORDER_HASH,
  203|         SCHEMA_HASH,
  204|         SCHEMA_V3_FEATURE_DIM,
  205|     )
  206| 
  207|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  208|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  209| 
  210|     corpus = Path(guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", "XAUUSD"))
  211|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  212|     df = _corpus_load(corpus, sequence_check=False).frame()
  213|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  214|     corpus_sha = _sha256_file(corpus)
  215| 
  216|     print(f"corpus rows={len(df)} range={df.timestamp.iloc[0]} .. {df.timestamp.iloc[-1]}")
  217|     print(f"corpus sha256={corpus_sha[:16]}... phase1_status={PHASE1_STATUS}")
  218| 
  219|     end = df["timestamp"].max()
  220|     start = end - pd.DateOffset(months=2)
  221|     mask = (df["timestamp"] >= start) & (df["timestamp"] <= end)
  222|     print(f"2m window: {start} .. {end}  n={int(mask.sum())}")
  223| 
  224|     print("building features on full corpus (warmup)...")
  225|     pipe = FeaturePipeline(df)
  226|     enriched, vectors = pipe.run()
  227|     print(f"enriched={len(enriched)} vectors={vectors.shape}")
  228| 
  229|     if "timestamp" not in enriched.columns:
  230|         raise RuntimeError("FeaturePipeline output missing timestamp column")
  231|     enr_ts = pd.to_datetime(enriched["timestamp"])
  232|     enr_mask = (enr_ts >= start) & (enr_ts <= end)
  233|     window_df = enriched.loc[enr_mask].reset_index(drop=True)
  234|     print(
  235|         f"window enriched rows={len(window_df)} "
  236|         f"ts={window_df.timestamp.iloc[0]} .. {window_df.timestamp.iloc[-1]}"
  237|     )
  238| 
  239|     cols = [c for c in CANONICAL_FEATURE_ORDER if c in window_df.columns]
  240|     records = window_df[cols].to_dict(orient="records")
  241|     timestamps = [str(t) for t in window_df["timestamp"].tolist()]
  242| 
  243|     v3_order = build_v3_order(list(CANONICAL_FEATURE_ORDER))
  244|     if len(v3_order) != SCHEMA_V3_FEATURE_DIM:
  245|         raise RuntimeError(
  246|             f"v3 order len {len(v3_order)} != SCHEMA_V3_FEATURE_DIM={SCHEMA_V3_FEATURE_DIM}"
  247|         )
  248| 
  249|     # ── load trained model ──────────────────────────────────────────────
  250|     p_trained = Path(TRAINED_PATH)
  251|     p_reg = Path(REGISTRY_ACTIVE_PATH)
  252|     bundle = json.loads(p_trained.read_text(encoding="utf-8"))
  253|     byte_identical = (
  254|         p_reg.exists() and p_trained.read_bytes() == p_reg.read_bytes()
  255|     )
  256| 
  257|     reg_active = {}
  258|     reg_path = Path("models/rr_registry.json")
  259|     if reg_path.exists():
  260|         reg = json.loads(reg_path.read_text(encoding="utf-8"))
  261|         reg_active = {
  262|             k: {
  263|                 "model_file": v.get("model_file"),
  264|                 "n_features": v.get("n_features"),
  265|                 "active": v.get("active"),
  266|             }
  267|             for k, v in reg.items()
  268|             if isinstance(v, dict) and v.get("active")
  269|         }
  270| 
  271|     # Production layer refuses load under v4 — record that
  272|     layer = RRFusionLayer(model_path=TRAINED_PATH, threshold=0.5, enabled=True)
  273|     layer_status = {
  274|         "is_loaded": bool(layer.is_loaded),
  275|         "load_error": layer.load_error,
  276|         "note": "RRFusionLayer fail-closed under n_features 38 != CANONICAL 39",
  277|     }
  278|     print(f"RRFusionLayer loaded={layer.is_loaded} err={layer.load_error}")
  279| 
  280|     engine = NanoInferenceEngine.load(TRAINED_PATH)
  281|     print(f"NanoInferenceEngine n_features={engine.n_features}")
  282| 
  283|     # Optional: heuristic gaussian for blend path (what fusion would pass in)
  284|     print("scoring heuristic gaussian for fusion-blend context...")
  285|     h_eng = EmaMomentumKernel(
  286|         {"instrument": "XAUUSD"}, instrument="XAUUSD", preload_registry=True
  287|     )
  288|     g_scores = np.full(len(records), np.nan)
  289|     for i, feat in enumerate(records):
  290|         try:
  291|             g_scores[i] = float(h_eng.compute(feat, candle_idx=i).get("score", 0.5))
  292|         except Exception:
  293|             g_scores[i] = 0.5
  294| 
  295|     # ── trained RR predict + raw ML path ────────────────────────────────
  296|     n = len(records)
  297|     final_scores = np.full(n, np.nan)
  298|     expected_rrs = np.full(n, np.nan)
  299|     p_wins = np.full(n, np.nan)
  300|     confidences = np.full(n, np.nan)
  301|     statuses: list[str] = []
  302|     status_counts: Counter = Counter()
  303| 
  304|     raw_expected = np.full(n, np.nan)
  305|     raw_p_win = np.full(n, np.nan)
  306|     raw_ml_score = np.full(n, np.nan)
  307|     raw_conf = np.full(n, np.nan)
  308|     d_sqs = np.full(n, np.nan)
  309| 
  310|     exceptions = 0
  311|     extract_fail = 0
  312|     first_err = None
  313| 
  314|     for i, feat in enumerate(records):
  315|         try:
  316|             vec = extract_v3_vector(feat, v3_order)
  317|         except Exception as e:
  318|             extract_fail += 1
  319|             statuses.append("extract_fail")
  320|             status_counts["extract_fail"] += 1
  321|             if first_err is None:
  322|                 first_err = f"extract: {type(e).__name__}: {e}"
  323|             continue
  324| 
  325|         try:
  326|             raw = raw_ml_path(engine, vec)
  327|             raw_expected[i] = raw["expected_rr_raw"]
  328|             raw_p_win[i] = raw["p_win_raw"]
  329|             raw_ml_score[i] = raw["ml_score_raw"]
  330|             raw_conf[i] = raw["confidence_raw"]
  331|             d_sqs[i] = raw["d_sq"]
  332|         except Exception as e:
  333|             if first_err is None:
  334|                 first_err = f"raw: {type(e).__name__}: {e}"
  335| 
  336|         try:
  337|             g = float(g_scores[i]) if np.isfinite(g_scores[i]) else 0.5
  338|             out = engine.predict(
  339|                 vec,
  340|                 ema_momentum_kernel_score=g,
  341|                 gaussian_p_win=0.5,
  342|                 threshold=0.5,
  343|             )
  344|             final_scores[i] = float(out.get("final_score", float("nan")))
  345|             expected_rrs[i] = float(out.get("expected_rr", float("nan")))
  346|             p_wins[i] = float(out.get("probability_of_win", float("nan")))
  347|             confidences[i] = float(out.get("confidence", float("nan")))
  348|             st = str(out.get("status", ""))
  349|             statuses.append(st)
  350|             status_counts[st] += 1
  351|         except Exception as e:
  352|             exceptions += 1
  353|             statuses.append(type(e).__name__)
  354|             status_counts[type(e).__name__] += 1
  355|             if first_err is None:
  356|                 first_err = f"predict: {type(e).__name__}: {e}"
  357| 
  358|     while len(statuses) < n:
  359|         statuses.append("")
  360| 
  361|     bypass_n = int(status_counts.get("bypassed_low_confidence", 0))
  362|     success_n = int(status_counts.get("success", 0))
  363|     print(
  364|         f"TRAINED RR: n={n} exceptions={exceptions} extract_fail={extract_fail} "
  365|         f"bypass={bypass_n} success={success_n}"
  366|     )
  367|     print(
  368|         f"  gated final_score mean={_stats(final_scores).get('mean')} "
  369|         f"raw expected_rr mean={_stats(raw_expected).get('mean')} "
  370|         f"raw conf mean={_stats(raw_conf).get('mean')}"
  371|     )
  372| 
  373|     # ── live polarity CandleCommitment ──────────────────────────────────────────
  374|     print("scoring live CandleCommitment polarity...")
  375|     pol_eng = CandleCommitment({"min_rr": 1.5})
  376|     pol_scores = np.full(n, np.nan)
  377|     pol_reasons: Counter = Counter()
  378|     pol_exc = 0
  379|     for i, feat in enumerate(records):
  380|         try:
  381|             out = pol_eng.compute(feat)
  382|             pol_scores[i] = float(out.get("score", float("nan")))
  383|             pol_reasons[str(out.get("reason", ""))[:40]] += 1
  384|         except Exception:
  385|             pol_exc += 1
  386|     print(
  387|         f"POLARITY mean={_stats(pol_scores).get('mean')} "
  388|         f"std={_stats(pol_scores).get('std')} exceptions={pol_exc}"
  389|     )
  390| 
  391|     # ── persist CSV ─────────────────────────────────────────────────────
  392|     score_table = {
  393|         "timestamp": timestamps,
  394|         # trained gated path (official predict)
  395|         "rr_trained_final_score": [
  396|             None if not np.isfinite(x) else round(float(x), 6) for x in final_scores
  397|         ],
  398|         "rr_trained_expected_rr_gated": [
  399|             None if not np.isfinite(x) else round(float(x), 6) for x in expected_rrs
  400|         ],
  401|         "rr_trained_p_win_gated": [
  402|             None if not np.isfinite(x) else round(float(x), 6) for x in p_wins
  403|         ],
  404|         "rr_trained_confidence": [
  405|             None if not np.isfinite(x) else round(float(x), 6) for x in confidences
  406|         ],
  407|         "rr_trained_status": statuses,
  408|         # raw ML (gate-bypassed observation — F-044 context)
  409|         "rr_trained_expected_rr_raw": [
  410|             None if not np.isfinite(x) else round(float(x), 6) for x in raw_expected
  411|         ],
  412|         "rr_trained_p_win_raw": [
  413|             None if not np.isfinite(x) else round(float(x), 6) for x in raw_p_win
  414|         ],
  415|         "rr_trained_ml_score_raw": [
  416|             None if not np.isfinite(x) else round(float(x), 6) for x in raw_ml_score
  417|         ],
  418|         "rr_trained_confidence_raw": [
  419|             None if not np.isfinite(x) else round(float(x), 6) for x in raw_conf
  420|         ],
  421|         "rr_trained_d_sq": [
  422|             None if not np.isfinite(x) else round(float(x), 6) for x in d_sqs
  423|         ],
  424|         # live polarity
  425|         "rr_polarity_score": [
  426|             None if not np.isfinite(x) else round(float(x), 6) for x in pol_scores
  427|         ],
  428|         # context gaussian used for blend
  429|         "gaussian_heuristic_for_blend": [
  430|             None if not np.isfinite(x) else round(float(x), 6) for x in g_scores
  431|         ],
  432|     }
  433|     scores_csv = OUT_DIR / f"rr_scores_xauusd_2m_{ts}.csv"
  434|     pd.DataFrame(score_table).to_csv(scores_csv, index=False)
  435| 
  436|     active_version = None
  437|     av = ROOT / "configs" / "production" / "ACTIVE_VERSION"
  438|     if av.exists():
  439|         active_version = av.read_text(encoding="utf-8").strip()
  440| 
  441|     trained_stats = {
  442|         "gated_final_score": _stats(final_scores),
  443|         "gated_expected_rr": _stats(expected_rrs),
  444|         "gated_p_win": _stats(p_wins),
  445|         "confidence": _stats(confidences),
  446|         "raw_expected_rr": _stats(raw_expected),
  447|         "raw_p_win": _stats(raw_p_win),
  448|         "raw_ml_score": _stats(raw_ml_score),
  449|         "raw_confidence": _stats(raw_conf),
  450|         "d_sq": _stats(d_sqs),
  451|     }
  452| 
  453|     manifest = {
  454|         "run_id": f"rr_xauusd_2m_{ts}",
  455|         "timestamp_utc": ts,
  456|         "task": (
  457|             "Run RR trained NanoInference model on XAUUSD ~2 months M15 "
  458|             "(same window as Gaussian + ZoneGate); record dual path"
  459|         ),
  460|         "authority": (
  461|             "OBSERVATION_ONLY — no promote / no rr_fusion re-enable / no economic claim"
  462|         ),
  463|         "instrument": "XAUUSD",
  464|         "timeframe": "M15",
  465|         "active_config": active_version,
  466|         "paired_with": [
  467|             "results/gaussian_xauusd_2m/gaussian_xauusd_2m_LATEST.json",
  468|             "results/zonegate_xauusd_2m/zonegate_xauusd_2m_LATEST.json",
  469|         ],
  470|         "corpus": {
  471|             "path": str(corpus).replace("\\", "/"),
  472|             "sha256": corpus_sha,
  473|             "phase1_pin": PHASE1_SHA256,
  474|             "phase1_status": PHASE1_STATUS,
  475|             "full_rows": int(len(df)),
  476|             "full_range": [str(df.timestamp.iloc[0]), str(df.timestamp.iloc[-1])],
  477|         },
  478|         "window": {
  479|             "definition": (
  480|                 "trailing 2 calendar months from corpus end "
  481|                 "(export_xauusd_window DEFAULT_MONTHS=2)"
  482|             ),
  483|             "named_export_file": WINDOW_NOTE,
  484|             "start": str(start),
  485|             "end": str(end),
  486|             "n_bars_raw_mask": int(mask.sum()),
  487|             "n_bars_scored": n,
  488|             "ts_first_scored": timestamps[0] if timestamps else None,
  489|             "ts_last_scored": timestamps[-1] if timestamps else None,
  490|         },
  491|         "feature_pipeline": {
  492|             "schema_hash": SCHEMA_HASH,
  493|             "feature_order_hash": FEATURE_ORDER_HASH,
  494|             "canonical_dim_live": CANONICAL_FEATURE_DIM,
  495|             "schema_v3_feature_dim": SCHEMA_V3_FEATURE_DIM,
  496|             "warmup": "features built on FULL frozen corpus, then 2m slice applied",
  497|             "vector_shape_full": list(vectors.shape),
  498|         },
  499|         "rr_trained_model": {
  500|             "kind": "NanoInferenceEngine / rr_fusion checkpoint",
  501|             "path": TRAINED_PATH,
  502|             "registry_active_path": REGISTRY_ACTIVE_PATH,
  503|             "byte_identical_to_registry_active": byte_identical,
  504|             "sha256": _sha256_file(p_trained),
  505|             "n_features": bundle.get("n_features"),
  506|             "feature_schema": bundle.get("feature_schema"),
  507|             "schema_version": bundle.get("schema_version"),
  508|             "n_train": bundle.get("n_train"),
  509|             "ridge_alpha": bundle.get("ridge_alpha"),
  510|             "zero_indices": bundle.get("zero_indices"),
  511|             "incompatible_with_schema": bundle.get("incompatible_with_schema"),
  512|             "quarantine_reason": bundle.get("quarantine_reason"),
  513|             "quarantined_at": bundle.get("quarantined_at"),
  514|             "registry_active": reg_active,
  515|             "rr_fusion_layer": layer_status,
  516|             "spine_enabled": False,
  517|             "spine_note": (
  518|                 "engine_runner.rr_fusion.enabled=false (F-038); "
  519|                 "selected_not_enabled in active_models.yaml"
  520|             ),
  521|             "extract_path": "name_mapped_v3_order_38",
  522|             "v3_order": v3_order,
  523|             "v3_order_dim": len(v3_order),
  524|             "blend_gaussian": "EmaMomentumKernel on same bars (for predict blend)",
  525|         },
  526|         "rr_polarity_live": {
  527|             "kind": "CandleCommitment candle polarity (NOT trained)",
  528|             "spine_enabled": True,
  529|             "note": "Live fusion 'rr' slot; polarity ∈[0.5,1] — F-048 name mismatch vs thr 1.5",
  530|             "score_stats": _stats(pol_scores),
  531|             "exceptions": pol_exc,
  532|             "reason_counts": dict(pol_reasons.most_common(10)),
  533|         },
  534|         "runtime_trained": {
  535|             "n_rows": n,
  536|             "exceptions": exceptions,
  537|             "extract_fail": extract_fail,
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.rr.rr_fusion:RRFusionLayer.__init__  src/config_layer/rr/rr_fusion.py:54  `def __init__(`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2]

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


============================== PACKET D-0188#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0188#2/2 (tier D) - root scripts.analysis.run_rr_xauusd_2m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_v3_order -> extract_v3_vector -> raw_ml_path -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_rr_xauusd_2m:main  (scripts/analysis/run_rr_xauusd_2m.py:188-592)  [WINDOW 508-592 of a 405-line function: names defined above line 508 are out of view - list them under Need to see, do not guess]
  188| def main() -> int:
  189|     from config_layer.rr.rr_fusion import RRFusionLayer
  190|     from config_layer.rr.rr_trained import NanoInferenceEngine
  191|     from data_ingestion.xauusd_phase1_candidate import (
  192|         PHASE1_SHA256,
  193|         PHASE1_STATUS,
  194|         guard_xauusd_csv_path,
  ...
  508|             "n_train": bundle.get("n_train"),
  509|             "ridge_alpha": bundle.get("ridge_alpha"),
  510|             "zero_indices": bundle.get("zero_indices"),
  511|             "incompatible_with_schema": bundle.get("incompatible_with_schema"),
  512|             "quarantine_reason": bundle.get("quarantine_reason"),
  513|             "quarantined_at": bundle.get("quarantined_at"),
  514|             "registry_active": reg_active,
  515|             "rr_fusion_layer": layer_status,
  516|             "spine_enabled": False,
  517|             "spine_note": (
  518|                 "engine_runner.rr_fusion.enabled=false (F-038); "
  519|                 "selected_not_enabled in active_models.yaml"
  520|             ),
  521|             "extract_path": "name_mapped_v3_order_38",
  522|             "v3_order": v3_order,
  523|             "v3_order_dim": len(v3_order),
  524|             "blend_gaussian": "EmaMomentumKernel on same bars (for predict blend)",
  525|         },
  526|         "rr_polarity_live": {
  527|             "kind": "CandleCommitment candle polarity (NOT trained)",
  528|             "spine_enabled": True,
  529|             "note": "Live fusion 'rr' slot; polarity ∈[0.5,1] — F-048 name mismatch vs thr 1.5",
  530|             "score_stats": _stats(pol_scores),
  531|             "exceptions": pol_exc,
  532|             "reason_counts": dict(pol_reasons.most_common(10)),
  533|         },
  534|         "runtime_trained": {
  535|             "n_rows": n,
  536|             "exceptions": exceptions,
  537|             "extract_fail": extract_fail,
  538|             "first_error": first_err,
  539|             "status_counts": dict(status_counts),
  540|             "bypass_count": bypass_n,
  541|             "bypass_rate": bypass_n / max(n, 1),
  542|             "success_count": success_n,
  543|             "status": (
  544|                 "EXECUTED"
  545|                 if exceptions == 0 and extract_fail == 0
  546|                 else "EXECUTED_WITH_ERRORS"
  547|             ),
  548|         },
  549|         "score_stats_trained": trained_stats,
  550|         "artifacts": {
  551|             "scores_csv": str(scores_csv).replace("\\", "/"),
  552|         },
  553|         "interpretation_guardrails": [
  554|             "OBSERVATION ONLY — rr_fusion stays enabled:false; no promote (F-038/F-044).",
  555|             "Model quarantined under schema v4 (positional vectors invalid if ambient-sliced); "
  556|             "this run used name-mapped v3 order, not fail-open truncate.",
  557|             "Gated path expected to high-bypass under legacy_scalar conf gate (F-044); "
  558|             "raw_* columns expose ML expected_rr without that gate for diagnostics.",
  559|             "Labels F-022 contaminated historically (F-045/F-059); no economic authority.",
  560|             "PIT_UNCLEAN provenance (F-051) — no causal retrain performed.",
  561|             "Polarity path is the LIVE consumer; trained path is orphan vs spine.",
  562|         ],
  563|     }
  564| 
  565|     manifest_path = OUT_DIR / f"rr_xauusd_2m_manifest_{ts}.json"
  566|     latest_path = OUT_DIR / "rr_xauusd_2m_LATEST.json"
  567|     for path in (manifest_path, latest_path):
  568|         manifest["artifacts"]["manifest_json"] = str(manifest_path).replace("\\", "/")
  569|         manifest["artifacts"]["latest_json"] = str(latest_path).replace("\\", "/")
  570|         path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  571| 
  572|     print("--- DONE ---")
  573|     print(f"manifest: {manifest_path}")
  574|     print(f"scores:   {scores_csv}")
  575|     print(f"latest:   {latest_path}")
  576|     print(
  577|         json.dumps(
  578|             {
  579|                 "status": manifest["runtime_trained"]["status"],
  580|                 "bypass_rate": manifest["runtime_trained"]["bypass_rate"],
  581|                 "status_counts": dict(status_counts),
  582|                 "gated_final_score": trained_stats["gated_final_score"],
  583|                 "raw_expected_rr": trained_stats["raw_expected_rr"],
  584|                 "raw_confidence": trained_stats["raw_confidence"],
  585|                 "polarity": _stats(pol_scores),
  586|                 "layer_fail_closed": not layer.is_loaded,
  587|             },
  588|             indent=2,
  589|             default=str,
  590|         )
  591|     )
  592|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.rr.rr_fusion:RRFusionLayer.__init__  src/config_layer/rr/rr_fusion.py:54  `def __init__(`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2]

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


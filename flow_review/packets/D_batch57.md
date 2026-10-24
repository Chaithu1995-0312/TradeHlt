EPIC-86 TIER D batch 57 (wave D1): 9 flows, ~1433 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0555 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0555 (tier D) - root scripts.research.run_xauusd_all_models_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolve_envelope_artifact -> _run_one
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_xauusd_all_models_report:main  (scripts/research/run_xauusd_all_models_report.py:256-503)
  256| def main() -> int:
  257|     from research.model_runners.contracts import list_models
  258|     from research.model_runners.require_config import sha256_file
  259| 
  260|     if not CSV.is_file():
  261|         print(f"ERROR: missing {CSV}", file=sys.stderr)
  262|         return 2
  263|     if not CONFIG.is_file():
  264|         print(f"ERROR: missing {CONFIG}", file=sys.stderr)
  265|         return 2
  266| 
  267|     csv_sha = sha256_file(CSV)
  268|     created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
  269|     day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
  270| 
  271|     results: list[dict] = []
  272| 
  273|     for m in list_models():
  274|         entry: dict = {
  275|             "model_id": m.model_id,
  276|             "runnable": m.runnable,
  277|             "spine_active": m.spine_active,
  278|             "audit_status": m.audit_status,
  279|             "entry_point": m.entry_point,
  280|             "description": m.description,
  281|             "feature_flow": FEATURE_FLOWS.get(m.model_id, {}),
  282|         }
  283|         if not m.runnable:
  284|             entry["status"] = "BLOCKED"
  285|             entry["block_reason"] = FEATURE_FLOWS.get(m.model_id, {}).get(
  286|                 "block_reason", m.description
  287|             )
  288|             print(f"[BLOCK] {m.model_id}: {entry['block_reason']}")
  289|             results.append(entry)
  290|             continue
  291| 
  292|         kwargs: dict = {}
  293|         if m.model_id == "tradenet":
  294|             if not TRADENET_ARTIFACT.is_file():
  295|                 entry["status"] = "BLOCKED"
  296|                 entry["block_reason"] = f"artifact missing: {TRADENET_ARTIFACT}"
  297|                 print(f"[BLOCK] tradenet: {entry['block_reason']}")
  298|                 results.append(entry)
  299|                 continue
  300|             kwargs["artifact"] = TRADENET_ARTIFACT
  301|         if m.model_id == "rr_trained":
  302|             if not RR_TRAINED_ARTIFACT.is_file():
  303|                 entry["status"] = "BLOCKED"
  304|                 entry["block_reason"] = f"artifact missing: {RR_TRAINED_ARTIFACT}"
  305|                 print(f"[BLOCK] rr_trained: {entry['block_reason']}")
  306|                 results.append(entry)
  307|                 continue
  308|             kwargs["artifact"] = RR_TRAINED_ARTIFACT
  309|         if m.model_id == "nb_outcome_classifier":
  310|             if not GAUSSIAN_ML_ARTIFACT.is_file():
  311|                 entry["status"] = "BLOCKED"
  312|                 entry["block_reason"] = f"artifact missing: {GAUSSIAN_ML_ARTIFACT}"
  313|                 print(f"[BLOCK] nb_outcome_classifier: {entry['block_reason']}")
  314|                 results.append(entry)
  315|                 continue
  316|             kwargs["artifact"] = GAUSSIAN_ML_ARTIFACT
  317|         if m.model_id == "envelope":
  318|             env_art = _resolve_envelope_artifact()
  319|             if env_art is None:
  320|                 entry["status"] = "BLOCKED"
  321|                 entry["block_reason"] = (
  322|                     "no XAUUSD envelope bundle "
  323|                     "(train: scripts/research/train_envelope_offline.py --instrument XAUUSD)"
  324|                 )
  325|                 print(f"[BLOCK] envelope: {entry['block_reason']}")
  326|                 results.append(entry)
  327|                 continue
  328|             kwargs["artifact"] = env_art
  329|         if m.model_id == "crt_state_machine":
  330|             kwargs["emit"] = "all"
  331| 
  332|         print(f"[RUN ] {m.model_id} ...")
  333|         try:
  334|             res = _run_one(m.model_id, **kwargs)
  335|             man_path = res.manifest_path
  336|             man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.is_file() else {}
  337|             summary_path = res.run_dir / "summary.json"
  338|             summary = (
  339|                 json.loads(summary_path.read_text(encoding="utf-8"))
  340|                 if summary_path.is_file()
  341|                 else {}
  342|             )
  343|             # sample first ok native
  344|             sample = None
  345|             jsonl = res.run_dir / "scores.jsonl"
  346|             if jsonl.is_file():
  347|                 for line in jsonl.read_text(encoding="utf-8").splitlines():
  348|                     rec = json.loads(line)
  349|                     if rec.get("status") == "ok":
  350|                         sample = rec.get("native")
  351|                         break
  352|             entry.update(
  353|                 {
  354|                     "status": "OK" if res.n_error == 0 else "PARTIAL",
  355|                     "run_id": res.run_id,
  356|                     "run_dir": str(res.run_dir),
  357|                     "n_ok": res.n_ok,
  358|                     "n_error": res.n_error,
  359|                     "summary": summary,
  360|                     "config_keys_read": man.get("config_keys_read"),
  361|                     "artifact": man.get("artifact"),
  362|                     "sample_native": sample,
  363|                 }
  364|             )
  365|             print(
  366|                 f"       n_ok={res.n_ok} n_error={res.n_error} dir={res.run_dir}"
  367|             )
  368|         except Exception as exc:
  369|             entry["status"] = "ERROR"
  370|             entry["error"] = f"{type(exc).__name__}: {exc}"
  371|             entry["traceback"] = traceback.format_exc()
  372|             print(f"       ERROR: {entry['error']}")
  373|         results.append(entry)
  374| 
  375|     # write summary JSON
  376|     summary_root = OUT_DIR / INSTRUMENT
  377|     summary_root.mkdir(parents=True, exist_ok=True)
  378|     all_path = summary_root / "ALL_MODELS_SUMMARY.json"
  379|     payload = {
  380|         "schema": "xauusd_all_models_summary_v1",
  381|         "authority": "research_only",
  382|         "PRODUCTION_BEHAVIOR_CHANGED": False,
  383|         "created_at": created,
  384|         "instrument": INSTRUMENT,
  385|         "csv": str(CSV),
  386|         "csv_sha256": csv_sha,
  387|         "config": str(CONFIG),
  388|         "limit": LIMIT,
  389|         "models": results,
  390|     }
  391|     all_path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
  392| 
  393|     # markdown report
  394|     report_path = (
  395|         ROOT / "docs" / "analysis" / f"xauusd-model-layer-run-report-{day}.md"
  396|     )
  397|     report_path.parent.mkdir(parents=True, exist_ok=True)
  398|     lines: list[str] = []
  399|     lines.append(f"# XAUUSD Model Layer Run Report — {day}")
  400|     lines.append("")
  401|     lines.append("**Authority:** research_only · OBSERVATION_ONLY · no promote")
  402|     lines.append(f"**Corpus:** `{CSV.as_posix()}` sha256=`{csv_sha[:16]}…`")
  403|     lines.append(f"**Config:** `{CONFIG.name}`")
  404|     lines.append(f"**Bars scored:** post-warmup `--limit {LIMIT}` (full CSV used for FeaturePipeline warmup)")
  405|     lines.append(f"**Created:** {created}")
  406|     lines.append("")
  407|     lines.append("**Refresh note:** includes post-unblock `envelope` (XAU train) and "
  408|                  "`nb_outcome_classifier` (artifact offline, not gated by `removed_selector`); "
  409|                  "TradeNet 39-dim shadow envelope.")
  410|     lines.append("")
  411|     lines.append("## Executive scoreboard")
  412|     lines.append("")
  413|     lines.append("| Model | Status | Spine | Audit | n_ok | n_err | Notes |")
  414|     lines.append("|---|---|---|---|---:|---:|---|")
  415|     for r in results:
  416|         note = r.get("block_reason") or r.get("error") or r.get("run_id") or ""
  417|         if isinstance(note, str) and len(note) > 60:
  418|             note = note[:57] + "..."
  419|         lines.append(
  420|             f"| `{r['model_id']}` | **{r['status']}** | {r['spine_active']} | "
  421|             f"{r['audit_status']} | {r.get('n_ok', '—')} | {r.get('n_error', '—')} | {note} |"
  422|         )
  423|     lines.append("")
  424|     lines.append("## Shared substrate (all feature-path models)")
  425|     lines.append("")
  426|     lines.append("```text")
  427|     lines.append("data/mt5/XAUUSD_M15.csv")
  428|     lines.append("  → normalize OHLCV columns")
  429|     lines.append("  → FeaturePipeline.run()  # full corpus warmup")
  430|     lines.append("  → build_features(row) → 39-key CANONICAL_FEATURES dict")
  431|     lines.append("  → model adapter.score_bar(BarContext)")
  432|     lines.append("  → scores.jsonl + manifest.json")
  433|     lines.append("```")
  434|     lines.append("")
  435|     lines.append("**Canonical dim:** 39 (schema v4.0).")
  436|     lines.append("")
  437| 
  438|     for r in results:
  439|         mid = r["model_id"]
  440|         lines.append(f"## Model: `{mid}`")
  441|         lines.append("")
  442|         lines.append(f"- **Status:** {r['status']}")
  443|         lines.append(f"- **Entry:** `{r['entry_point']}`")
  444|         lines.append(f"- **Spine active:** {r['spine_active']}")
  445|         lines.append(f"- **Audit tag:** {r['audit_status']}")
  446|         lines.append(f"- **Description:** {r['description']}")
  447|         flow = r.get("feature_flow") or {}
  448|         lines.append("")
  449|         lines.append("### Feature flow")
  450|         lines.append("")
  451|         if flow:
  452|             for k, v in flow.items():
  453|                 if k == "block_reason":
  454|                     continue
  455|                 lines.append(f"- **{k}:** `{v}`" if not isinstance(v, list) else f"- **{k}:**")
  456|                 if isinstance(v, list):
  457|                     for item in v:
  458|                         lines.append(f"  - `{item}`")
  459|         else:
  460|             lines.append("_No flow metadata._")
  461|         lines.append("")
  462|         if r["status"] in ("OK", "PARTIAL"):
  463|             lines.append("### Run capture")
  464|             lines.append("")
  465|             lines.append(f"- **run_dir:** `{r.get('run_dir')}`")
  466|             lines.append(f"- **n_ok / n_error:** {r.get('n_ok')} / {r.get('n_error')}")
  467|             if r.get("summary"):
  468|                 lines.append(f"- **summary:** `{json.dumps(r['summary'], default=str)[:500]}`")
  469|             if r.get("sample_native"):
  470|                 lines.append("- **sample native (first ok bar):**")
  471|                 lines.append("```json")
  472|                 lines.append(json.dumps(r["sample_native"], indent=2, default=str)[:2000])
  473|                 lines.append("```")
  474|             if r.get("config_keys_read"):
  475|                 lines.append(f"- **config keys read:** {r['config_keys_read']}")
  476|         elif r["status"] == "BLOCKED":
  477|             lines.append(f"**Blocked:** {r.get('block_reason')}")
  478|         elif r["status"] == "ERROR":
  479|             lines.append(f"**Error:** {r.get('error')}")
  480|             if r.get("traceback"):
  481|                 lines.append("```")
  482|                 lines.append(r["traceback"][:3000])
  483|                 lines.append("```")
  484|         lines.append("")
  485| 
  486|     lines.append("## Authority & non-claims")
  487|     lines.append("")
  488|     lines.append("- No economic edge claim from these scores.")
  489|     lines.append("- No production config or model registry mutation.")
  490|     lines.append("- Fusion compose ≠ full EngineRunner decision path.")
  491|     lines.append("- BitNet/TradeNet/rr_trained runs do **not** enable those systems in production.")
  492|     lines.append("")
  493|     lines.append(f"Machine summary: `{all_path.as_posix()}`")
  494|     lines.append("")
  495| 
  496|     report_path.write_text("\n".join(lines), encoding="utf-8")
  497|     print(f"\nSUMMARY → {all_path}")
  498|     print(f"REPORT  → {report_path}")
  499|     n_ok = sum(1 for r in results if r["status"] in ("OK", "PARTIAL"))
  500|     n_block = sum(1 for r in results if r["status"] == "BLOCKED")
  501|     n_err = sum(1 for r in results if r["status"] == "ERROR")
  502|     print(f"done: ok/partial={n_ok} blocked={n_block} error={n_err}")
  503|     return 0 if n_err == 0 else 1

### scripts.research.run_xauusd_all_models_report:_resolve_envelope_artifact  (scripts/research/run_xauusd_all_models_report.py:50-80)
   50| def _resolve_envelope_artifact() -> Path | None:
   51|     """Prefer LATEST pointer under results/envelope_offline/XAUUSD."""
   52|     pointer = ROOT / "results" / "envelope_offline" / INSTRUMENT / "LATEST" / "pointer.json"
   53|     if pointer.is_file():
   54|         data = json.loads(pointer.read_text(encoding="utf-8"))
   55|         # bundle field or out_dir
   56|         if "bundle" in data:
   57|             p = Path(data["bundle"])
   58|             if p.is_file():
   59|                 return p.parent
   60|             if not p.is_absolute():
   61|                 p2 = ROOT / p
   62|                 if p2.is_file():
   63|                     return p2.parent
   64|         if "out_dir" in data:
   65|             d = Path(data["out_dir"])
   66|             if not d.is_absolute():
   67|                 d = ROOT / d
   68|             if (d / "envelope_bundle.json").is_file():
   69|                 return d
   70|     # fallthrough: newest run dir with bundle
   71|     root = ROOT / "results" / "envelope_offline" / INSTRUMENT
   72|     if root.is_dir():
   73|         candidates = sorted(
   74|             [p for p in root.iterdir() if p.is_dir() and p.name != "LATEST"],
   75|             reverse=True,
   76|         )
   77|         for d in candidates:
   78|             if (d / "envelope_bundle.json").is_file():
   79|                 return d
   80|     return None

### scripts.research.run_xauusd_all_models_report:_run_one  (scripts/research/run_xauusd_all_models_report.py:236-253)
  236| def _run_one(model_id: str, **kwargs):
  237|     from research.model_runners.runner import RunRequest, run_model
  238| 
  239|     req = RunRequest(
  240|         model_id=model_id,
  241|         csv_path=CSV,
  242|         instrument=INSTRUMENT,
  243|         out_dir=OUT_DIR,
  244|         repo_root=ROOT,
  245|         config_path=CONFIG,
  246|         start=None,
  247|         end=None,
  248|         limit=LIMIT,
  249|         formats="jsonl,manifest,summary,csv",
  250|         artifact=kwargs.get("artifact"),
  251|         emit=kwargs.get("emit"),
  252|     )
  253|     return run_model(req)
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.require_config:sha256_file  src/research/model_runners/require_config.py:76  `def sha256_file(path: Path) -> str:`
- research.model_runners.contracts:list_models  src/research/model_runners/contracts.py:539  `def list_models() -> list[ModelContract]:`
- research.model_runners.runner:run_model  src/research/model_runners/runner.py:64  `def run_model(req: RunRequest) -> RunResult:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.model_runners.runner.RunRequest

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


============================== PACKET D-0556 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0556 (tier D) - root scripts.research.setup_grid_s4:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_arm -> enable_live_trace -> arm_basis -> cross_check_basis_against_trades -> build_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.setup_grid_s4:main  (scripts/research/setup_grid_s4.py:227-270)
  227| def main() -> int:
  228|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  229|     ap.add_argument("--full-corpus", action="store_true",
  230|                      help="Run the real 47k-bar XAUUSD_M15 corpus instead of the short-window fixture (default). NOT the default -- explicit opt-in only.")
  231|     ap.add_argument("--ttl", type=int, default=20, help="trade_ttl_candles for every arm (default 20, see module docstring)")
  232|     ap.add_argument("--out", default=None, help="Output dir (default: results/setup_grid_s4/<ts>)")
  233|     ap.add_argument("--live-trace", action="store_true",
  234|                      help="Stream per-bar rows (OHLC, CRT state, 48 features) + manifest to "
  235|                           "logs/bar_structure/<run_id>/ for ui_kits/run_trace (observation only)")
  236|     ap.add_argument("--arms", default=None,
  237|                      help="Comma list of arms to run, e.g. displacement__fixed_r (default: all 4)")
  238|     args = ap.parse_args()
  239| 
  240|     corpus_rel = FULL_CORPUS if args.full_corpus else SHORT_WINDOW_CORPUS
  241|     if not (REPO / corpus_rel).exists():
  242|         raise SystemExit(f"corpus not found: {corpus_rel}")
  243| 
  244|     from datetime import datetime, timezone
  245|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  246|     out_dir = Path(args.out) if args.out else (REPO / "results" / "setup_grid_s4" / ts)
  247|     out_dir.mkdir(parents=True, exist_ok=True)
  248| 
  249|     with tempfile.TemporaryDirectory(prefix="setup_grid_s4_") as tmp_s:
  250|         tmp = Path(tmp_s)
  251|         arms = []
  252|         only = set(args.arms.split(",")) if args.arms else None
  253|         for sl_anchor in SL_ANCHORS:
  254|             for target_policy in TARGET_POLICIES:
  255|                 if only and f"{sl_anchor}__{target_policy}" not in only:
  256|                     continue
  257|                 print(f"[arm] sl_anchor={sl_anchor} target_policy={target_policy} ttl={args.ttl} corpus={corpus_rel}", flush=True)
  258|                 arms.append(run_arm(tmp, sl_anchor, target_policy, args.ttl, corpus_rel,
  259|                                     live_trace=args.live_trace))
  260| 
  261|     report = build_report(arms)
  262|     report["corpus"] = corpus_rel
  263|     report["generated_at"] = ts
  264|     report_path = out_dir / "report.json"
  265|     report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  266|     print(f"[report] {report_path}")
  267|     for a in arms:
  268|         print(f"  {a['arm']:30s} trades={a['approved_trades']!s:>4} "
  269|               f"net%={a['total_return_pct']!s:>8} rr_net={a['total_pnl_rr_net']!s:>8}")
  270|     return 0

### scripts.research.setup_grid_s4:run_arm  (scripts/research/setup_grid_s4.py:135-188)
  135| def run_arm(tmp: Path, sl_anchor: str, target_policy: str, ttl: int, corpus_rel: str,
  136|             live_trace: bool = False) -> dict:
  137|     name = f"{sl_anchor}__{target_policy}"
  138|     root = tmp / name
  139|     equity_basis: dict = {}
  140| 
  141|     def mutate(cfg: dict) -> None:
  142|         cfg.setdefault("backtest", {})["sl_anchor"] = sl_anchor
  143|         # Override only the two grid axes; every other declared `setup` key (decider,
  144|         # entry_semantics, retest_stop_guard, ...) is strict-required and must survive.
  145|         cfg["setup"] = {**cfg["setup"], "target_policy": target_policy, "trade_ttl_candles": ttl}
  146|         if live_trace:
  147|             enable_live_trace(cfg)
  148|         # §7.3 required "equity basis" field -- read back, not guessed. Every arm shares this
  149|         # value by construction (mutate never touches sizing), which is what Q5's fixed-ruler
  150|         # rule requires; recorded per-arm anyway so the report proves it rather than assuming it.
  151|         equity_basis["risk_pct_per_trade"] = cfg["backtest"].get("risk_pct_per_trade")
  152|         equity_basis["sizing_mode"] = cfg["backtest"].get("sizing_mode")
  153|         equity_basis["per_trade_investment_inr"] = cfg["backtest"].get("per_trade_investment_inr")
  154| 
  155|     build_config_root(REPO, root, V5, mutate_config=mutate)
  156|     run_dir = run_backtest(REPO, root, corpus_rel, INSTRUMENT)
  157| 
  158|     summary_path = run_dir / f"{INSTRUMENT}_summary.json"
  159|     trades_path = run_dir / f"{INSTRUMENT}_trades.csv"
  160|     summary = json.loads(summary_path.read_text(encoding="utf-8"))
  161| 
  162|     exit_model = "intrabar_touch"  # v5's crt_engine.exit_model (verified at write time)
  163|     basis = arm_basis(sl_anchor, exit_model)
  164|     cross_check_basis_against_trades(basis, trades_path)
  165| 
  166|     return {
  167|         "arm": name,
  168|         "sl_anchor": sl_anchor,
  169|         "target_policy": target_policy,
  170|         "trade_ttl_candles": ttl,
  171|         "decider": "engine",
  172|         "basis": basis.as_dict(),
  173|         "approved_trades": summary.get("approved_trades"),
  174|         "rejected_trades": summary.get("rejected_trades"),
  175|         "total_setups": summary.get("total_setups"),
  176|         "win_rate": summary.get("win_rate"),
  177|         "total_return_pct": summary.get("total_return_pct"),
  178|         "annualized_return_pct": summary.get("annualized_return_pct"),
  179|         "max_drawdown_pct": summary.get("max_drawdown_pct"),
  180|         "max_drawdown_rr": summary.get("max_drawdown_rr"),
  181|         "total_pnl_rr_net": summary.get("total_pnl_rr_net"),
  182|         "avg_rr_net": summary.get("avg_rr_net"),
  183|         "equity_basis": equity_basis,
  184|         "config_version": summary.get("config_version"),
  185|         "target_policy_stamped": summary.get("target_policy"),
  186|         "trade_ttl_candles_stamped": summary.get("trade_ttl_candles"),
  187|         "run_dir": str(run_dir),
  188|     }

### scripts.research.setup_grid_s4:enable_live_trace  (scripts/research/setup_grid_s4.py:116-132)
  116| def enable_live_trace(cfg: dict) -> None:
  117|     """Turn on the per-bar Live Run Trace sidecar in THIS arm's config copy only.
  118| 
  119|     `output_dir` is made ABSOLUTE: the arm runs with cwd = its isolated root, whose `logs/` is a
  120|     fresh scratch dir, so a relative path would hide the rows from ui_kits/run_trace.
  121|     Observation-only (bar_structure_snapshot) -- decision neutrality is pinned by
  122|     tests/test_bar_structure_decision_neutrality.py.
  123|     """
  124|     bs = cfg.get("bar_structure_snapshot")
  125|     if not isinstance(bs, dict):
  126|         raise SystemExit("config has no bar_structure_snapshot section; --live-trace needs v3+")
  127|     bs["enabled"] = True
  128|     bs["output_dir"] = str(LIVE_TRACE_DIR)
  129|     bs["per_run_dir"] = True
  130|     bs["write_parquet"] = True
  131|     bs["flush_every"] = 50
  132|     bs.setdefault("families", {})["features"] = True

### scripts.research.setup_grid_s4:arm_basis  (scripts/research/setup_grid_s4.py:83-91)
   83| def arm_basis(sl_anchor: str, exit_model: str) -> Basis:
   84|     tie_break = TIE_BREAK_PRODUCTION if exit_model == "intrabar_touch" else TIE_BREAK_CLOSE_ONLY
   85|     return Basis(
   86|         walk_kernel=BACKTEST_WALK_KERNEL,
   87|         cost_model_id=BACKTEST_COST_MODEL_ID,
   88|         fill_model_id=ENGINE_FILL_MODEL_ID,
   89|         tie_break=tie_break,
   90|         reference_level=SL_ANCHOR_REFERENCE_LEVEL[sl_anchor],
   91|     )

### scripts.research.setup_grid_s4:cross_check_basis_against_trades  (scripts/research/setup_grid_s4.py:94-110)
   94| def cross_check_basis_against_trades(expected: Basis, trades_csv: Path) -> None:
   95|     """Fail loudly if a real trade row's stamped basis disagrees with the computed one."""
   96|     if not trades_csv.exists():
   97|         return
   98|     with open(trades_csv, newline="", encoding="utf-8") as fh:
   99|         rows = list(csv.DictReader(fh))
  100|     if not rows:
  101|         return
  102|     r = rows[0]
  103|     for axis in ("walk_kernel", "cost_model_id", "fill_model_id", "tie_break", "reference_level"):
  104|         stamped = r.get(axis)
  105|         expect = getattr(expected, axis)
  106|         if stamped and stamped != expect:
  107|             raise RuntimeError(
  108|                 f"basis mismatch: computed {axis}={expect!r} but trade row stamps {stamped!r} "
  109|                 f"({trades_csv}) -- the constants above have drifted from backtest_v2.py, fix them"
  110|             )

### scripts.research.setup_grid_s4:build_report  (scripts/research/setup_grid_s4.py:191-224)
  191| def build_report(arms: list[dict]) -> dict:
  192|     comparisons = []
  193|     for i, a in enumerate(arms):
  194|         for b in arms[i + 1:]:
  195|             ba = Basis(**a["basis"])
  196|             bb = Basis(**b["basis"])
  197|             verdict, rationale = can_compare(ba, bb)
  198|             comparisons.append({
  199|                 "a": a["arm"], "b": b["arm"], "verdict": verdict, "rationale": rationale,
  200|             })
  201|     money_ranked = sorted(
  202|         arms, key=lambda a: (a["total_return_pct"] if a["total_return_pct"] is not None else float("-inf")),
  203|         reverse=True,
  204|     )
  205|     r_groups: dict[str, list[dict]] = {}
  206|     for a in arms:
  207|         r_groups.setdefault(a["sl_anchor"], []).append(a)
  208|     r_ranked = {
  209|         k: sorted(v, key=lambda a: (a["total_pnl_rr_net"] if a["total_pnl_rr_net"] is not None else float("-inf")), reverse=True)
  210|         for k, v in r_groups.items()
  211|     }
  212|     return {
  213|         "authority": "NONE",
  214|         "experiment_kind": "comparison",
  215|         "arms": arms,
  216|         "pairwise_basis_comparisons": comparisons,
  217|         "money_basis_ranking_all_arms": [a["arm"] for a in money_ranked],
  218|         "r_basis_ranking_within_anchor": {k: [a["arm"] for a in v] for k, v in r_ranked.items()},
  219|         "caveats": [
  220|             "trade_ttl_candles=20 is a first-pass exploratory value (F-024-informed), not tuned",
  221|             "R-basis ranking is valid ONLY within one sl_anchor (reference_level differs across anchors -- can_compare DENY expected there, see pairwise_basis_comparisons)",
  222|             "no economic claim: authority NONE, this is a comparison arm, not a promotion input",
  223|         ],
  224|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.isolated_config_root:build_config_root  src/utils/isolated_config_root.py:75  `def build_config_root(`  - Create `root` as an isolated run root pinned to `version`.
- utils.isolated_config_root:run_backtest  src/utils/isolated_config_root.py:111  `def run_backtest(`  - Run `runtime.backtest_v2` inside `root`; return its result directory.
- governance.measurement_basis:can_compare  src/governance/measurement_basis.py:224  `def can_compare(a: Basis, b: Basis) -> tuple[str, str]:`  - Whether two rows' declared bases permit a numeric comparison between them.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], governance.measurement_basis.Basis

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


============================== PACKET D-0558 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0558 (tier D) - root scripts.research.smc_feature_month_extract:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _captured_shot_windows
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.smc_feature_month_extract:main  (scripts/research/smc_feature_month_extract.py:86-174)
   86| def main(argv=None) -> int:
   87|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
   88|     ap.add_argument("--csv", default=DEFAULT_CSV)
   89|     ap.add_argument("--out", default=DEFAULT_OUT)
   90|     args = ap.parse_args(argv)
   91| 
   92|     from features.feature_pipeline import FeaturePipeline
   93| 
   94|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   95|     df = _corpus_load(args.csv, sequence_check=False).frame()
   96|     total_bars = len(df)
   97| 
   98|     pipeline = FeaturePipeline(df)
   99|     enriched_df, _vectors = pipeline.run()
  100|     bars_after_warmup_trim = len(enriched_df)
  101| 
  102|     missing = [c for c in SMC_COLUMNS if c not in enriched_df.columns]
  103|     if missing:
  104|         raise RuntimeError(
  105|             f"SMC columns missing from FeaturePipeline output: {missing}. "
  106|             "Schema v5.0 / compute_smc_features() may not be wired — stop, this "
  107|             "invalidates every downstream row in this extraction."
  108|         )
  109| 
  110|     active_mask = (enriched_df[SMC_COLUMNS] != 0).any(axis=1)
  111|     active = enriched_df.loc[active_mask, ["timestamp"] + SMC_COLUMNS]
  112| 
  113|     windows = _captured_shot_windows()
  114| 
  115|     per_feature = {}
  116|     for col in SMC_COLUMNS:
  117|         col_active = enriched_df.loc[enriched_df[col] != 0, ["timestamp", col]]
  118|         hits_by_shot = {}
  119|         n_in_windows = 0
  120|         for shot_name, w in windows.items():
  121|             in_window = col_active[
  122|                 (col_active["timestamp"] >= w["start"]) & (col_active["timestamp"] <= w["end"])
  123|             ]
  124|             hits = [
  125|                 {"timestamp": str(row["timestamp"]), "value": float(row[col])}
  126|                 for _, row in in_window.iterrows()
  127|             ]
  128|             hits_by_shot[shot_name] = hits
  129|             n_in_windows += len(hits)
  130|         per_feature[col] = {
  131|             "n_active_total_month": int(len(col_active)),
  132|             "n_active_in_reused_shot_windows": n_in_windows,
  133|             "status": (
  134|                 "observed_in_reused_window" if n_in_windows > 0
  135|                 else "not_observed_in_reused_sample_window"
  136|             ),
  137|             "hits_by_shot": hits_by_shot,
  138|         }
  139| 
  140|     out = {
  141|         "schema_version": "5.0",
  142|         "csv": args.csv,
  143|         "total_bars": total_bars,
  144|         "bars_after_warmup_trim": bars_after_warmup_trim,
  145|         "n_bars_any_smc_active": int(active_mask.sum()),
  146|         "shot_windows_used": windows,
  147|         "shot_windows_note": (
  148|             f"{len(windows)} windows read from actually-captured sidecars under "
  149|             f"tools/tv_forensic/shots/*.json — NOT shot_plan.json's full definition list "
  150|             f"(2 of its 9 defined shots, h4_july_macro and h4_july_setup, were never "
  151|             f"captured and are excluded here rather than falsely claimed as coverage)."
  152|         ),
  153|         "per_feature": per_feature,
  154|         "scope": (
  155|             "Read-only spot-validation only. Does not wire any SMC feature into a "
  156|             "decision path (see F-076). Never writes configs/production/ or "
  157|             "ACTIVE_VERSION."
  158|         ),
  159|     }
  160| 
  161|     out_path = Path(args.out)
  162|     out_path.parent.mkdir(parents=True, exist_ok=True)
  163|     out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
  164| 
  165|     print(f"[OK] wrote {out_path}")
  166|     print(f"[NON-VACUITY] all 9 SMC columns present: {'PASS' if not missing else 'FAIL'}")
  167|     print(f"[SUMMARY] total_bars={total_bars} after_warmup={bars_after_warmup_trim} "
  168|           f"any_smc_active_bars={int(active_mask.sum())}")
  169|     for col in SMC_COLUMNS:
  170|         pf = per_feature[col]
  171|         print(f"  {col}: month_active={pf['n_active_total_month']} "
  172|               f"in_reused_windows={pf['n_active_in_reused_shot_windows']} ({pf['status']})")
  173|     print("[SCOPE] Read-only. No configs/production/ file or ACTIVE_VERSION was touched.")
  174|     return 0

### scripts.research.smc_feature_month_extract:_captured_shot_windows  (scripts/research/smc_feature_month_extract.py:70-83)
   70| def _captured_shot_windows() -> dict:
   71|     """Windows for shots that actually have a sidecar JSON on disk (ground truth,
   72|     not shot_plan.json's aspirational list — see module docstring)."""
   73|     windows = {}
   74|     for p in sorted(SHOTS_DIR.glob("*.json")):
   75|         if p.stem.endswith("_ANNOTATED"):
   76|             continue
   77|         d = json.loads(p.read_text(encoding="utf-8"))
   78|         shot = d.get("shot", {})
   79|         windows[shot["name"]] = {
   80|             "start": shot["start"], "end": shot["end"],
   81|             "symbol": shot.get("symbol"), "interval_min": shot.get("interval"),
   82|         }
   83|     return windows
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET D-0561 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0561 (tier D) - root scripts.research.smc_visual_verification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_bars -> scan -> compute_atr_absolute -> parity_gate -> check_causal -> check_within_tv_range -> check_fvg
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### scripts.research.smc_visual_verification:main  (scripts/research/smc_visual_verification.py:488-657)
  488| def main(argv: list[str] | None = None) -> int:
  489|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  490|     ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
  491|     ap.add_argument("--shot", action="append", help="limit to these shot stems")
  492|     ap.add_argument("--no-render", action="store_true", help="mechanical checks only")
  493|     ap.add_argument("--per-shot-samples", type=int, default=6,
  494|                     help="zone instances sampled per feature per shot")
  495|     args = ap.parse_args(argv)
  496| 
  497|     fp = get_prod_section("feature_pipeline")
  498|     k = int(fp["swing_window"])
  499|     max_window = int(fp["smc_max_window"])
  500|     atr_period = int(fp["atr_period"])
  501|     print(f"config: swing_window={k} smc_max_window={max_window} atr_period={atr_period}")
  502| 
  503|     df = load_bars(args.csv)
  504|     print(f"corpus: {len(df)} bars from {args.csv}")
  505|     rows = scan(df, k, max_window, atr_period)
  506| 
  507|     if not MONTH_JSON.exists():
  508|         print(f"FATAL: {MONTH_JSON} absent — parity gate cannot run")
  509|         return 2
  510|     month = json.loads(MONTH_JSON.read_text(encoding="utf-8"))
  511|     ok, problems = parity_gate(rows, month)
  512|     print(f"parity gate vs pipeline output: {'PASS' if ok else 'FAIL'}")
  513|     if not ok:
  514|         for p in problems:
  515|             print(f"  {p}")
  516|         print("ABORTING: recomputed windows differ from production; zones would be "
  517|               "evidence about this script, not about the pipeline.")
  518|         return 2
  519| 
  520|     by_ts = {r["timestamp"]: r for r in rows}
  521|     sidecars = [
  522|         p for p in sorted(SHOTS_DIR.glob("*.json"))
  523|         if not p.stem.endswith("_ANNOTATED") and "_PRE_" not in p.stem
  524|         and (not args.shot or p.stem in args.shot)
  525|     ]
  526| 
  527|     checks: list[Check] = []
  528|     per_shot: dict[str, dict] = {}
  529|     rendered: list[str] = []
  530| 
  531|     for path in sidecars:
  532|         doc = json.loads(path.read_text(encoding="utf-8"))
  533|         start = datetime.strptime(doc["shot"]["start"], "%Y-%m-%d %H:%M")
  534|         end = datetime.strptime(doc["shot"]["end"], "%Y-%m-%d %H:%M")
  535|         bars = doc.get("bars") or []
  536|         if not bars:
  537|             continue
  538|         tv_lo = min(b["l"] for b in bars)
  539|         tv_hi = max(b["h"] for b in bars)
  540| 
  541|         in_window = [
  542|             r for r in rows
  543|             if start <= datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S") <= end
  544|         ]
  545|         marks, seen = [], {}
  546|         shot_checks: list[Check] = []
  547| 
  548|         for r in in_window:
  549|             for feature, kind in ZONE_FEATURES.items():
  550|                 zone = r["zones"][kind]
  551|                 if zone is None:
  552|                     continue
  553|                 key = (kind, zone.formed_at_index, zone.high, zone.low)
  554|                 if key in seen:
  555|                     continue
  556|                 if len([m for m in marks if m["kind"] == kind]) >= args.per_shot_samples:
  557|                     continue
  558|                 seen[key] = True
  559| 
  560|                 shot_checks.append(check_causal(feature, r, zone))
  561|                 shot_checks.append(
  562|                     check_within_tv_range(feature, r, zone, tv_lo, tv_hi, start, end)
  563|                 )
  564|                 if kind == "fvg":
  565|                     shot_checks.append(check_fvg(r, zone))
  566|                     shot_checks.append(check_fvg_unfilled(r, zone))
  567|                 else:
  568|                     shot_checks.append(check_zone_is_a_real_candle_range(feature, r, zone))
  569|                     shot_checks.append(note_mitigation_not_auditable(feature, r, zone))
  570| 
  571|                 marks.append({
  572|                     "kind": kind, "timestamp": r["timestamp"],
  573|                     "high": zone.high, "low": zone.low,
  574|                     "bullish": zone.bullish, "formed_at_index": zone.formed_at_index,
  575|                 })
  576| 
  577|         for r in in_window[:: max(1, len(in_window) // 5 or 1)][:5]:
  578|             shot_checks.extend(check_pdh_pdl(r, df))
  579| 
  580|         checks.extend(shot_checks)
  581|         failed = [c for c in shot_checks if not c.passed]
  582|         per_shot[path.stem] = {
  583|             "bars_in_window": len(in_window),
  584|             "zone_instances_checked": len(marks),
  585|             "checks": len(shot_checks),
  586|             "failed": len(failed),
  587|             "tv_price_range": [tv_lo, tv_hi],
  588|         }
  589|         print(f"  {path.stem}: {len(marks)} zones, {len(shot_checks)} checks, "
  590|               f"{len(failed)} FAILED")
  591| 
  592|         if not args.no_render and marks:
  593|             out = render(path.stem, doc, marks)
  594|             if out:
  595|                 rendered.append(out.name)
  596|                 per_shot[path.stem]["annotated_png"] = out.name
  597| 
  598|     failed = [c for c in checks if not c.passed]
  599|     # Skips are counted and named, never folded into the pass total silently —
  600|     # a "passed" that was never actually evaluated is the D-1 failure class.
  601|     skipped = [c for c in checks if c.passed and c.detail.startswith("SKIPPED-BY-")]
  602|     skip_kinds: dict[str, int] = {}
  603|     for c in skipped:
  604|         skip_kinds[c.kind] = skip_kinds.get(c.kind, 0) + 1
  605|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  606|     report = {
  607|         "kind": "smc_visual_verification",
  608|         "scope": (
  609|             "Report row 8 follow-up. MECHANICAL checks are verifiable and their "
  610|             "failures are defects. The VISUAL claim is NOT self-certified here — "
  611|             "the annotated PNGs are rendered for human adjudication."
  612|         ),
  613|         "config": {"swing_window": k, "smc_max_window": max_window,
  614|                    "atr_period": atr_period},
  615|         "corpus": {"csv": str(args.csv).replace("\\", "/"), "bars": len(df)},
  616|         "parity_gate_vs_pipeline": "PASS",
  617|         "mechanical": {
  618|             "checks_run": len(checks),
  619|             "evaluated": len(checks) - len(skipped),
  620|             "passed": len(checks) - len(failed) - len(skipped),
  621|             "failed": len(failed),
  622|             "skipped_by_construction": len(skipped),
  623|             "skipped_by_kind": skip_kinds,
  624|             "skip_reasons": {
  625|                 "within_tv_price_range": (
  626|                     "zone formed outside the captured frame (trailing smc_max_window "
  627|                     "reaches back before the shot start), so its prices need not be on screen"
  628|                 ),
  629|                 "mitigation_audit_unavailable": (
  630|                     "Zone exposes formed_at_index (origin) but not the confirming break "
  631|                     "index, so mitigation state is not independently auditable without "
  632|                     "duplicating _find_break_events — a contract gap in Zone's surface"
  633|                 ),
  634|             },
  635|             "failures": [c.as_dict() for c in failed[:50]],
  636|         },
  637|         "visual": {
  638|             "status": "RENDERED_PENDING_HUMAN_ADJUDICATION",
  639|             "annotated_pngs": rendered,
  640|         },
  641|         "per_shot": per_shot,
  642|         "grants_no_authority": (
  643|             "Descriptive only (CLAUDE.md 6.5). Does not wire any SMC feature into "
  644|             "a decision path; F-076's UNUSED conclusion is unchanged."
  645|         ),
  646|     }
  647|     out_path = OUT_DIR / "smc_visual_verification.json"
  648|     out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
  649| 
  650|     print(f"\nMECHANICAL: {len(checks) - len(failed) - len(skipped)}/"
  651|           f"{len(checks) - len(skipped)} evaluated checks passed "
  652|           f"({len(skipped)} skipped by construction: {skip_kinds})")
  653|     for c in failed[:15]:
  654|         print(f"  FAIL [{c.kind}] {c.feature} @ {c.timestamp}: {c.detail}")
  655|     print(f"VISUAL: {len(rendered)} annotated PNG(s) — pending human adjudication")
  656|     print(f"wrote {out_path}")
  657|     return 1 if failed else 0

### scripts.research.smc_visual_verification:scan  (scripts/research/smc_visual_verification.py:149-199)
  149| def scan(df: pd.DataFrame, k: int, max_window: int, atr_period: int):
  150|     """Replay the pipeline's SMC loop, keeping the ZONES it throws away.
  151| 
  152|     Deliberately the same shape as `FeaturePipeline.compute_smc_features`: a
  153|     trailing `Candle` window bounded by `smc_max_window`, a parallel D1
  154|     `ParentCandleBuilder`, absolute ATR. Only the retention differs.
  155|     """
  156|     atr_abs = compute_atr_absolute(df, atr_period)
  157|     ts = df["timestamp"].tolist()
  158|     o, h, low_, c = (df[x].tolist() for x in ("open", "high", "low", "close"))
  159| 
  160|     window: list[Candle] = []
  161|     d1 = ParentCandleBuilder("D1", keep=2)
  162|     rows = []
  163| 
  164|     for i in range(len(df)):
  165|         candle = Candle(
  166|             timestamp=ts[i].to_pydatetime(), open=float(o[i]), high=float(h[i]),
  167|             low=float(low_[i]), close=float(c[i]), volume=0.0, index=i,
  168|         )
  169|         window.append(candle)
  170|         if len(window) > max_window:
  171|             window = window[-max_window:]
  172|         d1.push(candle)
  173| 
  174|         a = float(atr_abs[i])
  175|         pdh, pdl = pdh_pdl_distance(float(c[i]), d1.parent_history, a)
  176|         eqh, eql = eqh_eql_distance(window, k, a)
  177|         rows.append({
  178|             "i": i,
  179|             "timestamp": ts[i].strftime("%Y-%m-%d %H:%M:%S"),
  180|             "close": float(c[i]),
  181|             "atr_abs": a,
  182|             "d1_history": list(d1.parent_history),
  183|             "window": list(window),
  184|             "zones": {
  185|                 "order_block": find_active_order_block(window, k),
  186|                 "fvg": find_active_fvg(window),
  187|                 "breaker": find_active_breaker(window, k),
  188|                 "mitigation": find_active_mitigation_block(window, k),
  189|             },
  190|             "values": {
  191|                 "order_block_distance": order_block_distance(window, k, a),
  192|                 "fvg_distance": fvg_distance(window, a),
  193|                 "breaker_distance": breaker_distance(window, k, a),
  194|                 "mitigation_block_distance": mitigation_block_distance(window, k, a),
  195|                 "pdh_distance": pdh, "pdl_distance": pdl,
  196|                 "eqh_distance": eqh, "eql_distance": eql,
  197|             },
  198|         })
  199|     return rows

### scripts.research.smc_visual_verification:compute_atr_absolute  (scripts/research/smc_visual_verification.py:136-146)
  136| def compute_atr_absolute(df: pd.DataFrame, period: int) -> list[float]:
  137|     """Wilder-free SMA(true_range) — the same `atr` the pipeline emits, but kept
  138|     in PRICE UNITS. The pipeline stores `atr` close-relative and multiplies by
  139|     close at the SMC call site (F-072/FM-074 `atr_absolute`); computing the
  140|     absolute form directly is the identical quantity by that identity."""
  141|     high, low, close = df["high"], df["low"], df["close"]
  142|     prev_close = close.shift(1)
  143|     tr = pd.concat(
  144|         [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
  145|     ).max(axis=1)
  146|     return tr.rolling(period).mean().fillna(0.0).tolist()

### scripts.research.smc_visual_verification:parity_gate  (scripts/research/smc_visual_verification.py:202-235)
  202| def parity_gate(rows: list[dict], month: dict, tol: float = 2e-3) -> tuple[bool, list[str]]:
  203|     """Do the recomputed distances match the pipeline's own stored values?
  204| 
  205|     Compared against `smc_feature_month.json`'s `hits_by_shot` — the pipeline's
  206|     output, not this script's. Disagreement means the window construction here
  207|     diverged from production, so no zone it produced could be trusted.
  208|     """
  209|     by_ts = {r["timestamp"]: r for r in rows}
  210|     problems, compared = [], 0
  211|     for feat, blob in month.get("per_feature", {}).items():
  212|         if feat not in ZONE_FEATURES and feat not in (
  213|             "pdh_distance", "pdl_distance", "eqh_distance", "eql_distance"
  214|         ):
  215|             continue
  216|         hits = blob.get("hits_by_shot") or {}
  217|         if isinstance(hits, str):          # tolerate a repr-serialized blob
  218|             continue
  219|         for shot, entries in hits.items():
  220|             for e in entries[:40]:         # a sample per shot is plenty
  221|                 row = by_ts.get(e["timestamp"])
  222|                 if row is None:
  223|                     continue
  224|                 got = row["values"].get(feat)
  225|                 if got is None:
  226|                     continue
  227|                 compared += 1
  228|                 if abs(got - float(e["value"])) > tol:
  229|                     problems.append(
  230|                         f"{feat} @ {e['timestamp']} ({shot}): recomputed {got:.6f} "
  231|                         f"vs pipeline {float(e['value']):.6f}"
  232|                     )
  233|     if compared == 0:
  234|         problems.append("parity gate compared 0 values — cannot vouch for any zone")
  235|     return not problems, problems[:20]

### scripts.research.smc_visual_verification:check_within_tv_range  (scripts/research/smc_visual_verification.py:381-425)
  381| def check_within_tv_range(
  382|     feature: str, row: dict, zone: Zone, tv_lo: float, tv_hi: float,
  383|     start: datetime, end: datetime,
  384| ) -> Check:
  385|     """Cross-check against the chart: a zone whose prices sit outside the range
  386|     TradingView actually printed could never line up visually.
  387| 
  388|     ONLY MEANINGFUL WHEN THE ZONE FORMED IN FRAME. The SMC detectors run on a
  389|     trailing `smc_max_window` (100) window, so at a shot's opening bars the
  390|     active zone routinely originates from candles BEFORE the capture starts, at
  391|     prices the screenshot never shows. That is the window reaching back, not a
  392|     misplaced zone.
  393| 
  394|     CORRECTED (2026-08-17): the first version omitted this gate and produced 18
  395|     failures — all of them in the 5 NARROWEST shots (a 1.25-hour and a 3-hour
  396|     window among them) and ZERO in the three widest, which is the trailing-window
  397|     signature rather than a defect signature. Third and last overclaim of this
  398|     same shape caught in this script; the skip is REPORTED (below), never silently
  399|     dropped from the totals.
  400|     """
  401|     origin = next((b for b in row["window"] if b.index == zone.formed_at_index), None)
  402|     if origin is None or not (start <= origin.timestamp <= end):
  403|         where = f"{origin.timestamp:%Y-%m-%d %H:%M}" if origin else "unknown"
  404|         return Check(feature, row["timestamp"], "within_tv_price_range", True,
  405|                      f"SKIPPED-BY-CONSTRUCTION: zone formed at {where}, outside the "
  406|                      f"captured frame — the trailing smc_max_window reaches back "
  407|                      f"before this shot starts, so its prices need not be on screen")
  408|     # Cross-feed comparison: the zone's edges are ENGINE-feed prices, the frame's
  409|     # min/max are OANDA's. A zone edge that IS the window's extreme bar therefore
  410|     # differs by the spread between the two feeds — `engine_data`'s module note
  411|     # records that as "~0.1-0.5 total absolute error across O/H/L/C" and encodes
  412|     # it as MATCH_TOLERANCE (an L1 sum over 4 fields). The per-field bound is
  413|     # derived from that same constant rather than invented here, so this stays a
  414|     # real test: the earlier genuinely off-chart zones missed by ~23-39 points and
  415|     # would still fail loudly.
  416|     slack = ED_MATCH_TOLERANCE / 4.0
  417|     over_hi = max(0.0, zone.high - tv_hi)
  418|     under_lo = max(0.0, tv_lo - zone.low)
  419|     excess = max(over_hi, under_lo)
  420|     ok = excess <= slack
  421|     detail = f"zone [{zone.low}, {zone.high}] vs TV [{tv_lo}, {tv_hi}]"
  422|     if excess > 0:
  423|         detail += f"  (outside by {excess:.3f}, cross-feed slack {slack:.3f})"
  424|     return Check(feature, row["timestamp"], "within_tv_price_range", ok,
  425|                  detail + ("" if ok else "  OFF-CHART despite forming in frame"))

### scripts.research.smc_visual_verification:check_fvg  (scripts/research/smc_visual_verification.py:241-260)
  241| def check_fvg(row: dict, zone: Zone) -> Check:
  242|     """An FVG's edges must BE the 3-candle gap: `[bars[i-1].high, bars[i+1].low]`
  243|     for a bullish gap. Recomputed straight from raw OHLC."""
  244|     bars = row["window"]
  245|     pos = next((p for p, b in enumerate(bars) if b.index == zone.formed_at_index), None)
  246|     if pos is None or pos == 0 or pos + 1 >= len(bars):
  247|         return Check("fvg_distance", row["timestamp"], "gap_geometry", False,
  248|                      "formation candle not in window with both neighbours")
  249|     prev_b, next_b = bars[pos - 1], bars[pos + 1]
  250|     if zone.bullish:
  251|         ok = (abs(zone.low - prev_b.high) < 1e-9 and abs(zone.high - next_b.low) < 1e-9
  252|               and prev_b.high < next_b.low)
  253|         want = f"[{prev_b.high}, {next_b.low}]"
  254|     else:
  255|         ok = (abs(zone.high - prev_b.low) < 1e-9 and abs(zone.low - next_b.high) < 1e-9
  256|               and prev_b.low > next_b.high)
  257|         want = f"[{next_b.high}, {prev_b.low}]"
  258|     return Check("fvg_distance", row["timestamp"], "gap_geometry", ok,
  259|                  f"zone [{zone.low}, {zone.high}] vs 3-candle gap {want}"
  260|                  + ("" if ok else "  MISMATCH"))
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- scripts.research.smc_visual_verification:check_fvg_unfilled  scripts/research/smc_visual_verification.py:306  `def check_fvg_unfilled(row: dict, zone: Zone) -> Check:`  - An active FVG must be unfilled — checked over the detector's OWN documented
- scripts.research.smc_visual_verification:check_zone_is_a_real_candle_range  scripts/research/smc_visual_verification.py:263  `def check_zone_is_a_real_candle_range(feature: str, row: dict, zone: Zone) -> Check:`  - Order-block / breaker / mitigation zones are candle-derived: the zone's
- scripts.research.smc_visual_verification:note_mitigation_not_auditable  scripts/research/smc_visual_verification.py:340  `def note_mitigation_not_auditable(feature: str, row: dict, zone: Zone) -> Check:`  - Recorded, not silently skipped (the D-1 failure class).
- scripts.research.smc_visual_verification:check_pdh_pdl  scripts/research/smc_visual_verification.py:357  `def check_pdh_pdl(row: dict, df: pd.DataFrame) -> list[Check]:`  - PDH/PDL must equal the PRIOR calendar day's true high/low — recomputed by
- scripts.research.smc_visual_verification:render  scripts/research/smc_visual_verification.py:431  `def render(shot_stem: str, sidecar: dict, marks: list[dict]) -> Path | None:`  - Draw the zones onto the shot PNG. Reuses annotate.py's Frame/dash_h/font
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.parent_candle:ParentCandleBuilder.__init__  src/features/parent_candle.py:70  `def __init__(self, rule: str, keep: int = 1, calendar=None):`
- features.smc.levels:pdh_pdl_distance  src/features/smc/levels.py:26  `def pdh_pdl_distance(close: float, d1_parent_history: "Sequence[Candle]", atr: float) -> tuple[float, float]:`  - (pdh_distance, pdl_distance) — signed, ATR-normalized, tanh-bounded distances from
- features.smc.levels:eqh_eql_distance  src/features/smc/levels.py:77  `def eqh_eql_distance(`  - (eqh_distance, eql_distance) — signed, ATR-normalized, tanh-bounded distances from
- features.smc.order_block:find_active_order_block  src/features/smc/order_block.py:55  `def find_active_order_block(`  - The most recent UNMITIGATED order block as of `window[-1]`. Pure; only inspects
- features.smc.fvg:find_active_fvg  src/features/smc/fvg.py:40  `def find_active_fvg(window: "Sequence[Candle]") -> Optional[Zone]:`  - The most recent UNFILLED FVG as of `window[-1]`. Pure; only inspects `window`.
TRIVIAL (omitted, <= 4 lines): load_bars, check_causal

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.frame[2], ?.push[6], config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0562 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0562 (tier D) - root scripts.research.state_entry_walk:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_backtest -> _geometry -> _sha256
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.state_entry_walk:main  (scripts/research/state_entry_walk.py:82-149)
   82| def main(argv=None) -> int:
   83|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   84|     ap.add_argument("--csv", required=True, type=Path)
   85|     ap.add_argument("--instrument", default="XAUUSD")
   86|     ap.add_argument("--events", type=Path, default=None,
   87|                     help="existing <instrument>_events.jsonl from a run over the SAME csv")
   88|     ap.add_argument("--out", type=Path, default=_OUT)
   89|     args = ap.parse_args(argv)
   90| 
   91|     from runtime.backtest_v2 import CandleLoader
   92| 
   93|     active = get_active_version()
   94|     bars = bars_from_candles(CandleLoader(str(args.csv), args.instrument).stream())
   95|     print(f"[ORIENT] ACTIVE_VERSION={active}  csv={args.csv}  rows={len(bars)}  "
   96|           f"{bars[0].timestamp} -> {bars[-1].timestamp}")
   97| 
   98|     events_path = args.events or _run_backtest(args.csv, args.instrument)
   99|     events = load_events(events_path)
  100|     print(f"[EVENTS] {events_path}  lines={len(events)}")
  101| 
  102|     units, ext_counts = extract_units(events, bars)
  103|     g = _geometry()
  104|     cost = xau_measured_cost_model()
  105|     rows, walk_drops = walk_all(units, bars, g, cost)
  106|     result = evaluate(rows, bars, g, cost)
  107| 
  108|     args.out.mkdir(parents=True, exist_ok=True)
  109|     fingerprint = {
  110|         "contract_id": CONTRACT_ID,
  111|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  112|         "active_version": active,
  113|         "corpus_path": str(args.csv),
  114|         "corpus_sha256": _sha256(args.csv),
  115|         "corpus_rows": len(bars),
  116|         "events_path": str(events_path),
  117|         "events_sha256": _sha256(events_path),
  118|         "n_units": len(units),
  119|         "extract_counts": ext_counts,
  120|         "walk_drops": walk_drops,
  121|         "n_rows": len(rows),
  122|         "geometry": g.__dict__,
  123|         "cost_model": cost.provenance() if hasattr(cost, "provenance") else cost.source,
  124|     }
  125|     (args.out / "population_fingerprint.json").write_text(json.dumps(fingerprint, indent=2, default=str))
  126|     (args.out / "split_manifest.json").write_text(json.dumps(result["split_manifest"], indent=2))
  127|     (args.out / "metrics.json").write_text(json.dumps(result, indent=2, default=str))
  128|     with open(args.out / "rows.csv", "w", newline="", encoding="utf-8") as fh:
  129|         if rows:
  130|             w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
  131|             w.writeheader()
  132|             w.writerows(rows)
  133| 
  134|     print(f"[UNITS] {ext_counts}")
  135|     print(f"[FAMILY] {result['family_size']} cells with train n>=30, BH q={result['bh_q']}")
  136|     print(f"[VERDICTS] {result['verdict_counts']}")
  137|     print("\nPRIMARY (close_only) cells, holdout mean net R  (diagnostic, not evidence of edge):")
  138|     print(f"{'cell':58s} {'trn_n':>6s} {'trn_net':>8s} {'hld_n':>6s} {'hld_net':>8s} "
  139|           f"{'ref_hld':>8s}  verdict")
  140|     for k, c in sorted(result["cells"].items(),
  141|                        key=lambda kv: -(kv[1]["hold_net"]["mean"] or -9e9)):
  142|         tn, hn = c["train_net"], c["hold_net"]
  143|         ref = c["reference_sl_first"]["hold_net_mean"]
  144|         f = lambda v: f"{v:+.3f}" if isinstance(v, (int, float)) else "   n/a"  # noqa: E731
  145|         print(f"{k:58s} {tn['n']:6d} {f(tn['mean']):>8s} {hn['n']:6d} {f(hn['mean']):>8s} "
  146|               f"{f(ref):>8s}  {c['verdict']}")
  147|     n_pos = result["verdict_counts"].get(POSITIVE, 0)
  148|     print(f"\n{n_pos} POSITIVE cell(s). Outputs: {args.out}")
  149|     return 0

### scripts.research.state_entry_walk:_run_backtest  (scripts/research/state_entry_walk.py:50-68)
   50| def _run_backtest(csv_path: Path, instrument: str) -> Path:
   51|     """One unmodified BacktestRunner run of the ACTIVE config; returns its events.jsonl."""
   52|     from config_layer.production_config import load_prod_config_from_registry
   53|     from runtime.backtest_v2 import (BacktestConfig, BacktestRunner, CandleLoader,
   54|                                      MultiInstrumentRunner)
   55| 
   56|     crt_cfg = load_prod_config_from_registry(get_active_version(), instrument)
   57|     cfg = BacktestConfig.from_prod_config(
   58|         instrument=instrument, crt_config=crt_cfg,
   59|         pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
   60|         scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   61|     out_dir = Path(tempfile.mkdtemp(prefix="state_entry_bt_"))
   62|     loader = CandleLoader(str(csv_path), instrument)
   63|     BacktestRunner(cfg, csv_path=str(csv_path)).run(loader.stream(), loader.count(),
   64|                                                    output_dir=str(out_dir))
   65|     found = sorted(out_dir.rglob(f"{instrument}_events.jsonl"))
   66|     if not found:
   67|         raise RuntimeError(f"backtest wrote no {instrument}_events.jsonl under {out_dir}")
   68|     return found[0]

### scripts.research.state_entry_walk:_geometry  (scripts/research/state_entry_walk.py:71-79)
   71| def _geometry() -> Geometry:
   72|     crt = get_prod_section("crt_engine")
   73|     return Geometry(
   74|         sl_atr_buffer=float(crt["sl_atr_buffer"]),
   75|         tp1_mult=float(crt["tp1_atr_multiplier"]),
   76|         tp2_mult=float(crt["tp2_atr_multiplier"]),
   77|         fixed_sl_atr_mult=float(get_prod_section("sl_tp_comparison")["legacy_sl_atr_mult"]),
   78|         partial_fraction=float(get_prod_section("execution_planner")["partial_tp_fraction"]),
   79|     )

### scripts.research.state_entry_walk:_sha256  (scripts/research/state_entry_walk.py:42-47)
   42| def _sha256(path: Path) -> str:
   43|     h = hashlib.sha256()
   44|     with open(path, "rb") as fh:
   45|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   46|             h.update(chunk)
   47|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- research.state_entry.extract:bars_from_candles  src/research/state_entry/extract.py:98  `def bars_from_candles(candles: Iterable) -> list[Bar]:`  - Corpus candles -> Bars re-indexed by ROW (ignores any engine-stamped index).
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.state_entry.extract:load_events  src/research/state_entry/extract.py:107  `def load_events(path: Path) -> list[dict]:`
- research.state_entry.extract:extract_units  src/research/state_entry/extract.py:131  `def extract_units(events: Sequence[dict], bars: Sequence[Bar]) -> tuple[list[EntryUnit], dict]:`  - Walk the engine's event stream in order and emit one unit per (setup, kind).
- research.costs:xau_measured_cost_model  src/research/costs.py:347  `def xau_measured_cost_model() -> ComponentCostModel:`  - The F-082 measured XAUUSD broker calibration — the `_XAU_COST` literal that was
- research.state_entry.walk:walk_all  src/research/state_entry/walk.py:139  `def walk_all(units: Sequence[EntryUnit], bars: Sequence[Bar], g: Geometry, cost_model, *,`  - Every unit x geometry x horizon x arm -> one row. Returns (rows, drop counts).
- research.state_entry.evaluate:evaluate  src/research/state_entry/evaluate.py:155  `def evaluate(rows: Sequence[dict], bars: Sequence[Bar], g: Geometry, cost_model) -> dict:`  - All cells, both arms. Tests and verdicts on the PRIMARY arm only.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.provenance[2], ?.sha256[2], ?.stream[2], research.state_entry.walk.Geometry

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


============================== PACKET D-0563 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0563 (tier D) - root scripts.research.story_library_build:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _intended_spec -> _produced_compare -> _narrative
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.story_library_build:main  (scripts/research/story_library_build.py:117-177)
  117| def main() -> int:
  118|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  119|     onto = StoryOntology()
  120|     index = []
  121|     all_pass = True
  122|     for spec in all_stories():
  123|         r = build_story(spec, onto)
  124|         sdir = OUT_DIR / r["id"]
  125|         sdir.mkdir(parents=True, exist_ok=True)
  126|         r["df"].to_csv(sdir / f"{r['id'].upper()}.csv", index=False)
  127|         (sdir / "intended_spec.json").write_text(
  128|             json.dumps(_intended_spec(spec, r), indent=2), encoding="utf-8")
  129|         (sdir / "produced_compare.json").write_text(
  130|             json.dumps(_produced_compare(r), indent=2), encoding="utf-8")
  131|         (sdir / "NARRATIVE.md").write_text(_narrative(spec, r), encoding="utf-8")
  132| 
  133|         story_ok = bool(r["all_critical_pass"] and r["ontology_binding"]["all_pass"])
  134|         all_pass = all_pass and story_ok
  135|         index.append({
  136|             "id": r["id"], "family": r["family"], "outcome": r["outcome"]["outcome"],
  137|             "rr_achieved": r["outcome"]["rr_achieved"],
  138|             "all_critical_pass": r["all_critical_pass"],
  139|             "ontology_binding_all_pass": r["ontology_binding"]["all_pass"],
  140|         })
  141|         print(f"{'PASS' if story_ok else 'FAIL'}  {r['id']:<34} "
  142|               f"CRITICAL={r['all_critical_pass']} BINDING={r['ontology_binding']['all_pass']} "
  143|               f"OUT={r['outcome']['outcome']}")
  144| 
  145|     (OUT_DIR / "INDEX.json").write_text(
  146|         json.dumps({"n": len(index), "all_pass": all_pass, "stories": index}, indent=2),
  147|         encoding="utf-8")
  148| 
  149|     # ── provenance manifest (ERP testing-plan §3.3; first real producer, WI-002) ──────────
  150|     assertions = {
  151|         "n_stories": len(index),
  152|         "library_all_pass": all_pass,
  153|         "outcome_coverage": sorted({s["outcome"] for s in index}),
  154|         "active_families": sorted({s["family"] for s in index}),
  155|         "per_story_pass": {s["id"]: bool(s["all_critical_pass"]
  156|                                          and s["ontology_binding_all_pass"]) for s in index},
  157|     }
  158|     manifest = build_manifest(
  159|         command="python scripts/research/story_library_build.py",
  160|         argv=sys.argv,
  161|         validation_lens="synthetic_story_golden",
  162|         exit_model="intrabar_fixed",
  163|         cost_model_bps=0,
  164|         label_source="forward_walk_intrabar_fixed",
  165|         instruments=["SYNTHUSDT"],
  166|         timeframe="M15",
  167|         data_source="synthetic",
  168|         network="none",
  169|         dry_run=True,
  170|         intended_work_item_id="WI-002",
  171|     )
  172|     written = write_run(OUT_DIR, manifest, assertions)
  173| 
  174|     print(f"\nWrote {len(index)} stories to {OUT_DIR}")
  175|     print(f"Wrote run_manifest ({written['sha256'][:16]}…) to {OUT_DIR}")
  176|     print(f"LIBRARY_ALL_PASS={'PASS' if all_pass else 'FAIL'}")
  177|     return 0 if all_pass else 1

### scripts.research.story_library_build:_intended_spec  (scripts/research/story_library_build.py:37-56)
   37| def _intended_spec(spec, r: dict) -> dict:
   38|     return {
   39|         "schema_version": "1.0",
   40|         "id": r["id"], "family": r["family"], "instrument": r["instrument"],
   41|         "timeframe": r["timeframe"], "story": r["story"],
   42|         "design_principle": "deterministic_scripted_geometry_not_random",
   43|         "warmup_bars": r["warmup_bars"], "event_bars": r["event_bars"],
   44|         "entry_index": r["entry_index"], "direction": r["direction"],
   45|         "geometry": r["geometry"],
   46|         "engines_intended": r["engines_intended"],
   47|         "expected": {
   48|             "market_states": list(spec.expected_market_states),
   49|             "crt_states": list(spec.expected_crt_states),
   50|             "feature_signature": list(spec.expected_feature_signature),
   51|             "engine_signature": dict(spec.expected_engine_signature),
   52|             "outcome": spec.expected_outcome,
   53|             "rr_min": spec.expected_rr_min,
   54|         },
   55|         "bars": r["bars"],
   56|     }

### scripts.research.story_library_build:_produced_compare  (scripts/research/story_library_build.py:59-69)
   59| def _produced_compare(r: dict) -> dict:
   60|     return {
   61|         "id": r["id"],
   62|         "engines_produced": r["engines_produced"],
   63|         "engines_match": r["engines_match"],
   64|         "outcome": r["outcome"],
   65|         "checks": r["checks"],
   66|         "all_critical_pass": r["all_critical_pass"],
   67|         "ontology_binding": r["ontology_binding"],
   68|         "trust": "UNTRUSTED_RAW until flow review (D-04); no runtime/promotion authority",
   69|     }

### scripts.research.story_library_build:_narrative  (scripts/research/story_library_build.py:72-114)
   72| def _narrative(spec, r: dict) -> str:
   73|     b = r["ontology_binding"]
   74|     lines = [
   75|         f"# Story `{r['id']}` — {r['family']}",
   76|         "",
   77|         f"> {r['story']}",
   78|         f"> Instrument `{r['instrument']}` · {r['timeframe']} · warmup {r['warmup_bars']} + "
   79|         f"{r['event_bars']} event bars.",
   80|         f"> Critical compare: **{'PASS' if r['all_critical_pass'] else 'FAIL'}** · "
   81|         f"Six-layer binding: **{'PASS' if b['all_pass'] else 'FAIL'}**",
   82|         "",
   83|         "## Six-layer ontology binding",
   84|         "",
   85|         "| Layer | Pass |",
   86|         "|---|---|",
   87|     ]
   88|     for k, v in b["layers"].items():
   89|         lines.append(f"| {k} | {'PASS' if v['pass'] else 'FAIL'} |")
   90|     lines += [
   91|         "",
   92|         "## Engine signature (produced vs declared band)",
   93|         "",
   94|         "| Engine | Value | Declared | Produced band |",
   95|         "|---|---|---|---|",
   96|     ]
   97|     for e, d in b["layers"]["l5_engine_signature"]["engines"].items():
   98|         lines.append(f"| {e} | {d['value']} | {d['expected']} | {d['produced']} |")
   99|     lines += [
  100|         "",
  101|         "## Outcome (governing forward_walk, intrabar_fixed)",
  102|         "",
  103|         f"- outcome: **{r['outcome']['outcome']}** · rr_achieved: {r['outcome']['rr_achieved']} · "
  104|         f"time_to_tp: {r['outcome']['time_to_tp']} · duration: {r['outcome']['duration_candles']}",
  105|         "",
  106|         "## CRT skeleton path (semantic -> executable)",
  107|         "",
  108|         f"- derived: `{b['layers']['l3_crt_states']['derived']}` (legal walk: "
  109|         f"{b['layers']['l3_crt_states']['legal_walk']})",
  110|         "",
  111|         "> Research fixture — UNTRUSTED_RAW until flow review; grants no runtime/promotion authority.",
  112|         "",
  113|     ]
  114|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- research.synthetic.ontology:StoryOntology.__init__  src/research/synthetic/ontology.py:78  `def __init__(self, raw: dict | None = None):`
- research.synthetic.story_registry:all_stories  src/research/synthetic/story_registry.py:11  `def all_stories() -> list[StorySpec]:`
- research.synthetic.story_builder:build_story  src/research/synthetic/story_builder.py:158  `def build_story(spec: StorySpec, ontology: StoryOntology | None = None) -> dict[str, Any]:`  - Build the full intended-vs-produced trace + six-layer ontology binding for one story.
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.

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


============================== PACKET D-0565 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0565 (tier D) - root scripts.research.timeframe_ladder:main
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
KNOWN (already recorded - do NOT re-report these):
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.timeframe_ladder:main  (scripts/research/timeframe_ladder.py:38-83)
   38| def main(argv: list[str] | None = None) -> int:
   39|     del argv  # the sealed parent is the only corpus this command runs
   40|     parent_path = _ROOT / DECLARED_PARENT_PATH
   41|     if not parent_path.is_file():
   42|         safe_print(f"PARENT_MISSING path={DECLARED_PARENT_PATH}")
   43|         return 2
   44|     identity = parent_file_identity(parent_path)
   45|     safe_print(
   46|         f"parent path={identity['path']} n={identity['n']} "
   47|         f"first={identity['first']} last={identity['last']} sha256={identity['sha256']}"
   48|     )
   49|     try:
   50|         assert_declared_parent(identity)
   51|     except ParentWindowError as exc:
   52|         safe_print(str(exc))
   53|         return 2
   54| 
   55|     parent = load_ohlcv_csv(parent_path)
   56|     reports = []
   57|     for timeframe in ("H1", "H4"):
   58|         projected = project(parent, timeframe)
   59|         out = _ROOT / "results" / "program12_slice2" / timeframe
   60|         csv_path = out / PROJECTED_CSV_NAME
   61|         write_csv(projected, csv_path)
   62|         declare_in_process(
   63|             csv_path,
   64|             TZ_MT5_SERVER_NY_DST,
   65|             reason="Program 12 Slice 2 projected ladder bars from the sealed one-month parent",
   66|         )
   67|         safe_print(f"{timeframe} projected_n={len(projected)} csv={PROJECTED_CSV_NAME}")
   68|         report = execute_timeframe(
   69|             timeframe, projected, csv_path, out, parent=identity,
   70|         )
   71|         reports.append(report)
   72|         safe_print(format_funnel_line(report))
   73| 
   74|     payload = {"parent": identity, "timeframes": reports}
   75|     results_dir = _ROOT / "results" / "program12_slice2"
   76|     results_dir.mkdir(parents=True, exist_ok=True)
   77|     (results_dir / "funnel.json").write_text(
   78|         json.dumps(payload, indent=2) + "\n", encoding="utf-8"
   79|     )
   80|     md = render_funnel_markdown(payload)
   81|     (_ROOT / "docs" / "research" / "program12-slice2-funnel.md").write_text(md, encoding="utf-8")
   82|     failed = [r for r in reports if r.get("status") != "OK"]
   83|     return 1 if failed else 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.timeframe_ladder.run:parent_file_identity  src/research/timeframe_ladder/run.py:51  `def parent_file_identity(path: str | Path) -> dict:`  - Hash the file bytes and read n / first / last. No corpus admission.
- research.timeframe_ladder.run:assert_declared_parent  src/research/timeframe_ladder/run.py:68  `def assert_declared_parent(identity: dict) -> None:`  - Refuse a parent that is not the sealed Slice 2/3 window.
- research.timeframe_ladder.parity:load_ohlcv_csv  src/research/timeframe_ladder/parity.py:32  `def load_ohlcv_csv(path: str | Path) -> list[Candle]:`  - Read canonical OHLCV CSV into Candle objects. No corpus admission.
- research.timeframe_ladder.parity:project  src/research/timeframe_ladder/parity.py:94  `def project(parent: list[Candle], rule: str) -> list[Candle]:`  - Calendar resample of the parent series. Drops the trailing partial bucket.
- research.resample:write_csv  src/research/resample.py:178  `def write_csv(candles: list[Candle], path: str | Path) -> None:`  - Write resampled candles to `path` in the canonical OHLCV schema (no wall-clock).
- data_ingestion.clock_registry:declare_in_process  src/data_ingestion/clock_registry.py:270  `def declare_in_process(path: str | os.PathLike, clock_id: str, *, reason: str) -> None:`  - Declare one process-local file's configured clock. Never persisted to the registry.
- research.timeframe_ladder.run:execute_timeframe  src/research/timeframe_ladder/run.py:464  `def execute_timeframe(`  - Run one projected series. Imports the backtest stack only inside this function.
- research.timeframe_ladder.run:format_funnel_line  src/research/timeframe_ladder/run.py:525  `def format_funnel_line(report: dict) -> str:`
- research.timeframe_ladder.run:render_funnel_markdown  src/research/timeframe_ladder/run.py:539  `def render_funnel_markdown(payload: dict) -> str:`  - Counts and the pre-registered label. No R aggregate unless the floor is met.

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


============================== PACKET D-0566 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0566 (tier D) - root scripts.research.trace_geometry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> _matrix -> _sweep -> _load -> _markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.trace_geometry:main  (scripts/research/trace_geometry.py:170-203)
  170| def main(argv=None) -> int:
  171|     ap = argparse.ArgumentParser(prog="trace_geometry",
  172|                                  description="Descriptive KMeans geometry over the XAUUSD trace corpus")
  173|     ap.add_argument("--features", choices=["morphology", "all"], default="morphology",
  174|                     help="'morphology' = dimensionless shape features (default); 'all' = 38 incl. price levels")
  175|     args = ap.parse_args(argv)
  176|     if not CORPUS.exists():
  177|         safe_print(f"No corpus at {CORPUS} — run build_trace_corpus.py first.")
  178|         return 1
  179|     GEO_DIR.mkdir(parents=True, exist_ok=True)
  180|     feature_names = list(CANONICAL_FEATURES) if args.features == "all" else MORPHOLOGY_FEATURES
  181|     rep = build(_load(), feature_names, args.features)
  182| 
  183|     # numpy artifact (centroids + standardized matrix + labels) — no pyarrow needed
  184|     np.savez(GEO_DIR / "geometry.npz", Xs=rep.pop("_Xs"), centroids=rep.pop("_centroids"),
  185|              labels=rep.pop("_labels"), features=np.array(rep["features_used"]))
  186|     assignments = rep.pop("_assignments")
  187|     (GEO_DIR / "cluster_assignments.jsonl").write_text(
  188|         "\n".join(json.dumps(a) for a in assignments) + "\n", encoding="utf-8")
  189|     (GEO_DIR / "cluster_library.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
  190|     (GEO_DIR / "CLUSTERS.md").write_text(_markdown(rep), encoding="utf-8")
  191| 
  192|     manifest = build_manifest(
  193|         command="python scripts/research/trace_geometry.py", argv=sys.argv,
  194|         validation_lens="trace_geometry_descriptive", exit_model="intrabar_fixed", cost_model_bps=0,
  195|         label_source="forward_walk_intrabar_fixed", instruments=["XAUUSD"], timeframe="M15",
  196|         data_source="local_csv_mt5", network="none", dry_run=True, intended_work_item_id="WI-006")
  197|     write_run(RUNS_DIR / manifest["run_id"], manifest,
  198|               {"descriptive_only": True, "non_promotable": True, "k_selected": rep["k_selected"],
  199|                "n_kept": rep["n_kept"], "note": BANNER})
  200| 
  201|     safe_print(f"k={rep['k_selected']} over {rep['n_kept']} traces -> {GEO_DIR / 'CLUSTERS.md'}")
  202|     safe_print(BANNER)
  203|     return 0

### scripts.research.trace_geometry:build  (scripts/research/trace_geometry.py:88-140)
   88| def build(df: pd.DataFrame, feature_names: list[str], feature_set: str) -> dict:
   89|     kept, Xdf, used, n_dropped, zero_var = _matrix(df, feature_names)
   90|     names = [c.replace("feature_", "") for c in used]
   91|     scaler = StandardScaler().fit(Xdf.values)
   92|     Xs = scaler.transform(Xdf.values)
   93| 
   94|     k_sel, sweep, models = _sweep(Xs)
   95|     km = models[k_sel]
   96|     labels = km.labels_
   97|     # distance of each point to its own centroid (standardized space)
   98|     dists = np.linalg.norm(Xs - km.cluster_centers_[labels], axis=1)
   99| 
  100|     clusters: dict[str, dict] = {}
  101|     for c in range(k_sel):
  102|         idx = np.where(labels == c)[0]
  103|         if idx.size == 0:
  104|             continue
  105|         members = kept.iloc[idx]
  106|         oc = members["outcome"].value_counts()
  107|         total = int(idx.size)
  108|         # feature signature: standardized centroid components, largest |z| first
  109|         z = km.cluster_centers_[c]
  110|         sig = sorted(({"feature": names[j], "z": round(float(z[j]), 4)} for j in range(len(names))),
  111|                      key=lambda d: abs(d["z"]), reverse=True)[:8]
  112|         reps = members.assign(_d=dists[idx]).nsmallest(N_REP, "_d")["trade_id"].tolist()
  113|         clusters[str(c)] = {
  114|             "size": total,
  115|             "family_composition": {k: int(v) for k, v in members["family"].value_counts().items()},
  116|             "outcome_distribution": {
  117|                 "counts": {k: int(v) for k, v in oc.items()},
  118|                 "fractions": {k: round(int(v) / total, 4) for k, v in oc.items()},
  119|             },
  120|             "median_mfe": round(float(members["mfe"].median()), 6),
  121|             "median_mae": round(float(members["mae"].median()), 6),
  122|             "median_duration": round(float(members["duration_candles"].median()), 2),
  123|             "mean_rr_achieved": round(float(members["rr_achieved"].mean()), 4),  # DESCRIPTIVE, not a signal
  124|             "centroid_original_units": {names[j]: round(float(Xdf[used[j]].iloc[idx].mean()), 6)
  125|                                         for j in range(len(names))},
  126|             "feature_signature": sig,
  127|             "representative_trade_ids": reps,
  128|         }
  129| 
  130|     return {
  131|         "banner": BANNER, "n_traces": int(len(df)), "n_kept": int(len(kept)), "n_dropped_rows": n_dropped,
  132|         "feature_set": feature_set,
  133|         "level_features_excluded": ([] if feature_set == "all" else _LEVEL_FEATURES),
  134|         "dropped_zero_variance_features": zero_var, "features_used": names,
  135|         "k_selected": k_sel, "k_sweep": sweep,
  136|         "clusters": clusters,
  137|         "_labels": labels, "_Xs": Xs, "_centroids": km.cluster_centers_,
  138|         "_assignments": [{"trade_id": t, "cluster": int(l), "dist_to_centroid": round(float(d), 6)}
  139|                          for t, l, d in zip(kept["trade_id"], labels, dists)],
  140|     }

### scripts.research.trace_geometry:_matrix  (scripts/research/trace_geometry.py:63-72)
   63| def _matrix(df: pd.DataFrame, feature_names: list[str]):
   64|     """Return (kept_df, X original, feat_names_used, n_dropped_rows, dropped_zero_var)."""
   65|     feat_cols = [f"feature_{n}" for n in feature_names]
   66|     kept = df.dropna(subset=feat_cols).reset_index(drop=True)
   67|     n_dropped = int(len(df) - len(kept))
   68|     X = kept[feat_cols].astype(float)
   69|     stds = X.std(axis=0)
   70|     zero_var = [c for c in feat_cols if stds[c] == 0.0]
   71|     used = [c for c in feat_cols if c not in zero_var]
   72|     return kept, X[used], used, n_dropped, [c.replace("feature_", "") for c in zero_var]

### scripts.research.trace_geometry:_sweep  (scripts/research/trace_geometry.py:75-85)
   75| def _sweep(Xs: np.ndarray) -> tuple[int, list[dict], dict]:
   76|     results, models = [], {}
   77|     for k in K_SWEEP:
   78|         if k >= len(Xs):
   79|             continue
   80|         km = KMeans(n_clusters=k, random_state=0, n_init=10).fit(Xs)
   81|         sil = float(silhouette_score(Xs, km.labels_, sample_size=min(2000, len(Xs)), random_state=0))
   82|         results.append({"k": k, "silhouette": round(sil, 6), "inertia": round(float(km.inertia_), 4)})
   83|         models[k] = km
   84|     best = max(results, key=lambda r: r["silhouette"])["k"]
   85|     return best, results, models

### scripts.research.trace_geometry:_markdown  (scripts/research/trace_geometry.py:143-167)
  143| def _markdown(rep: dict) -> str:
  144|     L = ["# XAUUSD Trace Geometry — Descriptive Cluster Library", "",
  145|          f"> {rep['banner']}", "",
  146|          f"Traces: **{rep['n_traces']}** (kept {rep['n_kept']}, dropped {rep['n_dropped_rows']} NaN-feature rows) · "
  147|          f"feature_set: **{rep['feature_set']}** ({len(rep['features_used'])} features) · "
  148|          f"dropped zero-variance: {rep['dropped_zero_variance_features']}",
  149|          "", f"> Clustered on dimensionless SHAPE features; absolute price-LEVEL features excluded "
  150|          f"({rep['level_features_excluded'] or 'none'}) — their trajectory variance would split on price "
  151|          f"regime, not morphology (descriptive note).",
  152|          "", f"**k selected = {rep['k_selected']}** by subsampled silhouette. Sweep:",
  153|          "", "| k | silhouette | inertia |", "|--:|--:|--:|"]
  154|     for s in rep["k_sweep"]:
  155|         L.append(f"| {s['k']} | {s['silhouette']:.4f} | {s['inertia']:.1f} |")
  156|     L += ["", "## Clusters (descriptive population structure — NOT edges)", ""]
  157|     for c, d in sorted(rep["clusters"].items(), key=lambda kv: -kv[1]["size"]):
  158|         fr = d["outcome_distribution"]["fractions"]
  159|         sig = ", ".join(f"{s['feature']}({s['z']:+.2f})" for s in d["feature_signature"][:6])
  160|         L += [f"### Cluster {c} — n={d['size']}",
  161|               f"- family: {d['family_composition']}",
  162|               f"- outcome: SL {fr.get('SL_HIT', 0):.0%} · TP {fr.get('TP_HIT', 0):.0%} · TIMEOUT {fr.get('TIMEOUT', 0):.0%}",
  163|               f"- median MFE {d['median_mfe']:.4f} · median MAE {d['median_mae']:.4f} · median dur {d['median_duration']} · mean R {d['mean_rr_achieved']:+.3f} (descriptive)",
  164|               f"- feature signature (|z| top): {sig}",
  165|               f"- representatives: {d['representative_trade_ids']}", ""]
  166|     L += [f"> {rep['banner']}", ""]
  167|     return "\n".join(L)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
TRIVIAL (omitted, <= 4 lines): _load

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


============================== PACKET D-0567 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0567 (tier D) - root scripts.research.trace_knn:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> _load -> _quantiles -> _markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.trace_knn:main  (scripts/research/trace_knn.py:143-172)
  143| def main(argv=None) -> int:
  144|     ap = argparse.ArgumentParser(prog="trace_knn", description="Descriptive k-NN similarity graph")
  145|     ap.add_argument("--k", type=int, default=10)
  146|     ap.add_argument("--metric", choices=["cosine", "euclidean"], default="cosine")
  147|     args = ap.parse_args(argv)
  148|     if not (GEO_DIR / "geometry.npz").exists():
  149|         safe_print("No geometry.npz — run scripts/research/trace_geometry.py first.")
  150|         return 1
  151| 
  152|     KNN_DIR.mkdir(parents=True, exist_ok=True)
  153|     summary, graph = build(args.k, args.metric)
  154|     (KNN_DIR / "knn_graph.jsonl").write_text(
  155|         "\n".join(json.dumps(g) for g in graph) + "\n", encoding="utf-8")
  156|     (KNN_DIR / "knn_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
  157|     (KNN_DIR / "KNN.md").write_text(_markdown(summary), encoding="utf-8")
  158| 
  159|     manifest = build_manifest(
  160|         command="python scripts/research/trace_knn.py", argv=sys.argv,
  161|         validation_lens="trace_knn_descriptive", exit_model="intrabar_fixed", cost_model_bps=0,
  162|         label_source="forward_walk_intrabar_fixed", instruments=["XAUUSD"], timeframe="M15",
  163|         data_source="local_csv_mt5", network="none", dry_run=True, intended_work_item_id="WI-007")
  164|     write_run(RUNS_DIR / manifest["run_id"], manifest,
  165|               {"descriptive_only": True, "non_promotable": True, "k": args.k, "metric": args.metric,
  166|                "n_traces": summary["n_traces"], "note": BANNER})
  167| 
  168|     safe_print(f"k-NN (k={args.k}, {args.metric}) over {summary['n_traces']} traces -> {KNN_DIR / 'KNN.md'}")
  169|     safe_print(f"  concordance mean={summary['neighbourhood_outcome_concordance']['mean']} "
  170|                f"vs baseline={summary['random_baseline']['same_outcome_concordance']}")
  171|     safe_print(BANNER)
  172|     return 0

### scripts.research.trace_knn:build  (scripts/research/trace_knn.py:71-119)
   71| def build(k: int, metric: str) -> tuple[dict, list]:
   72|     Xs, trade_ids, clusters, outcomes, rrs = _load()
   73|     n = len(Xs)
   74|     nn = NearestNeighbors(n_neighbors=min(k + 1, n), metric=metric).fit(Xs)
   75|     dist, idx = nn.kneighbors(Xs)  # includes self at col 0
   76| 
   77|     agg = ReplaySimilarityIndex(n_features=Xs.shape[1], top_k=k, use_faiss=False)
   78|     # similarity: cosine distance in [0,2] -> sim=1-d; euclidean -> sim=1/(1+d) (monotone, descriptive)
   79|     def _sim(d):
   80|         return (1.0 - d) if metric == "cosine" else (1.0 / (1.0 + d))
   81| 
   82|     counts = Counter(outcomes)
   83|     base_same = sum((v / n) ** 2 for v in counts.values())      # random same-outcome concordance
   84|     base_tp = counts.get("TP_HIT", 0) / n                        # global TP rate
   85| 
   86|     graph: list[dict] = []
   87|     conc = np.zeros(n); tprate = np.zeros(n); dens = np.zeros(n); xclu = np.zeros(n)
   88|     nb_win = np.zeros(n)
   89|     for i in range(n):
   90|         nbr = [j for j in idx[i] if j != i][:k]
   91|         sims = [_sim(float(d)) for d, j in zip(dist[i], idx[i]) if j != i][:k]
   92|         nb_out = [outcomes[j] for j in nbr]
   93|         conc[i] = sum(1 for o in nb_out if o == outcomes[i]) / max(len(nbr), 1)
   94|         tprate[i] = sum(1 for o in nb_out if o == "TP_HIT") / max(len(nbr), 1)
   95|         dens[i] = float(np.mean([d for d, j in zip(dist[i], idx[i]) if j != i][:k]))
   96|         xclu[i] = sum(1 for j in nbr if clusters[j] != clusters[i]) / max(len(nbr), 1)
   97|         stats = agg.aggregate_top_k_stats([(s, {"rr": rrs[j], "outcome": outcomes[j]})
   98|                                            for s, j in zip(sims, nbr)])
   99|         nb_win[i] = stats["win_rate"]
  100|         graph.append({"trade_id": trade_ids[i], "cluster": clusters[i], "outcome": outcomes[i],
  101|                       "neighbours": [{"trade_id": trade_ids[j], "similarity": round(s, 4),
  102|                                       "cluster": clusters[j], "outcome": outcomes[j]}
  103|                                      for s, j in zip(sims, nbr)]})
  104| 
  105|     summary = {
  106|         "banner": BANNER, "n_traces": n, "k": k, "metric": metric,
  107|         "outcome_base_rates": {o: round(c / n, 4) for o, c in counts.items()},
  108|         "random_baseline": {"same_outcome_concordance": round(base_same, 4), "tp_rate": round(base_tp, 4)},
  109|         "neighbourhood_outcome_concordance": _quantiles(conc),
  110|         "neighbourhood_tp_rate": _quantiles(tprate),
  111|         "neighbourhood_win_rate_replay_agg": _quantiles(nb_win),
  112|         "local_density_dist_to_k": _quantiles(dens),
  113|         "cross_cluster_edge_fraction": _quantiles(xclu),
  114|         "read": ("concordance ≈ random baseline ⇒ static entry-state OHLCV morphology gives no LOCAL "
  115|                  "outcome structure on this corpus (finer-resolution F-023). This is NOT a claim about "
  116|                  "UNMEASURED information classes (temporal/HTF/execution/order-flow/macro/alt-data — see "
  117|                  "docs/research-readiness/erp-information-class-boundary.md). Descriptive, no edge claim."),
  118|     }
  119|     return summary, graph

### scripts.research.trace_knn:_load  (scripts/research/trace_knn.py:50-62)
   50| def _load():
   51|     Xs = np.load(GEO_DIR / "geometry.npz", allow_pickle=True)["Xs"]
   52|     assign = [json.loads(ln) for ln in (GEO_DIR / "cluster_assignments.jsonl")
   53|               .read_text(encoding="utf-8").splitlines() if ln.strip()]
   54|     if len(assign) != len(Xs):
   55|         raise SystemExit(f"alignment error: {len(assign)} assignments != {len(Xs)} Xs rows")
   56|     corpus = pd.read_json(CORPUS_DIR / "trace_corpus.jsonl", lines=True)
   57|     meta = corpus.set_index("trade_id")[["outcome", "rr_achieved"]].to_dict("index")
   58|     trade_ids = [a["trade_id"] for a in assign]
   59|     clusters = [int(a["cluster"]) for a in assign]
   60|     outcomes = [meta[t]["outcome"] for t in trade_ids]
   61|     rrs = [float(meta[t]["rr_achieved"]) for t in trade_ids]
   62|     return Xs, trade_ids, clusters, outcomes, rrs

### scripts.research.trace_knn:_markdown  (scripts/research/trace_knn.py:122-140)
  122| def _markdown(s: dict) -> str:
  123|     c, b = s["neighbourhood_outcome_concordance"], s["random_baseline"]
  124|     tp = s["neighbourhood_tp_rate"]
  125|     return "\n".join([
  126|         "# XAUUSD Trace k-NN Similarity Graph — Descriptive", "",
  127|         f"> {s['banner']}", "",
  128|         f"n={s['n_traces']} · k={s['k']} · metric={s['metric']}", "",
  129|         "## Local outcome structure (the sharp question)", "",
  130|         f"- neighbourhood same-outcome concordance: mean **{c['mean']}** "
  131|         f"(p10 {c['p10']} / p50 {c['p50']} / p90 {c['p90']}) vs random baseline "
  132|         f"**{b['same_outcome_concordance']}**",
  133|         f"- neighbourhood TP-rate: mean **{tp['mean']}** vs global TP-rate **{b['tp_rate']}**",
  134|         f"- replay-agg neighbourhood win_rate: mean {s['neighbourhood_win_rate_replay_agg']['mean']}",
  135|         "", f"> {s['read']}", "",
  136|         "## Graph geometry", "",
  137|         f"- local density (mean dist to k): mean {s['local_density_dist_to_k']['mean']}",
  138|         f"- cross-cluster edge fraction (bridges): mean {s['cross_cluster_edge_fraction']['mean']}",
  139|         "", f"> {s['banner']}", "",
  140|     ])
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
- replay.replay_similarity_index:ReplaySimilarityIndex.__init__  src/replay/replay_similarity_index.py:63  `def __init__(`
- replay.replay_similarity_index:ReplaySimilarityIndex.aggregate_top_k_stats  src/replay/replay_similarity_index.py:181  `def aggregate_top_k_stats(self, results: List[Tuple[float, dict]]) -> dict:`  - Aggregate win_rate and mean_rr from top-k search results.
TRIVIAL (omitted, <= 4 lines): _quantiles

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


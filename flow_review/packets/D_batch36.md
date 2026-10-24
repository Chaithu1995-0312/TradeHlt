EPIC-86 TIER D batch 36 (wave D1): 4 flows, ~1496 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0225#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0225#1/2 (tier D) - root scripts.analysis.xauusd_crt_transition_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_configs -> effective_config_snapshot -> match_family -> make_bar_record -> deep_jsonable
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_crt_transition_trace:main  (scripts/analysis/xauusd_crt_transition_trace.py:262-738)  [WINDOW 262-611 of a 477-line function: names defined above line 262 are out of view - list them under Need to see, do not guess]
  262| def main() -> int:
  263|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  264|     run_id = (
  265|         f"xauusd-crt-transition-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-"
  266|         f"{uuid.uuid4().hex[:8]}"
  267|     )
  268|     git = git_meta(ROOT)
  269| 
  270|     csv_path = guard_xauusd_csv_path(str(ROOT / "data/XAUUSD_M15.csv"), "XAUUSD")
  271|     corpus = Path(csv_path)
  272|     corpus_sha = sha256_file(corpus)
  273|     if corpus_sha != CORPUS_PIN:
  274|         print(f"BLOCKED: corpus hash mismatch {corpus_sha}")
  275|         return 2
  276|     try:
  277|         corpus_rel = str(corpus.resolve().relative_to(ROOT)).replace("\\", "/")
  278|     except Exception:
  279|         corpus_rel = "data/mt5/XAUUSD_M15.csv"
  280| 
  281|     prod_path = ROOT / "configs/production/v2_multi_2026_04.json"
  282|     prod_sha = sha256_file(prod_path)
  283|     bt_cfg, crt_cfg = load_configs()
  284|     eff_cfg = effective_config_snapshot(crt_cfg, prod_sha)
  285| 
  286|     # FeaturePipeline once
  287|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  288|     raw_df = _corpus_load(csv_path, sequence_check=False).frame()
  289|     raw_df.columns = [c.strip().lower() for c in raw_df.columns]
  290|     pipeline = FeaturePipeline(raw_df)
  291|     enriched_df, feature_vectors = pipeline.run()
  292|     ts_series = pd.to_datetime(enriched_df["timestamp"])
  293|     feature_ts_to_idx = {
  294|         ts.strftime("%Y-%m-%d %H:%M:%S"): i for i, ts in enumerate(ts_series)
  295|     }
  296| 
  297|     # ── Pass 1: find first RANGE→SWEEP index and first occurrence of each family ──
  298|     engine = CRTEngine.from_production(crt_cfg)
  299|     htf = HTFBuilder(bt_cfg.htf_candles_per_range, "XAUUSD")
  300|     loader = CandleLoader(str(csv_path), "XAUUSD")
  301| 
  302|     candle_idx = 0
  303|     warmup_done = False
  304|     initialised = False
  305|     first_sweep_stream_idx = None  # 1-based candle_idx of selected SWEEP_DETECTED
  306|     first_family_hits: dict[str, dict] = {}
  307|     history: list[dict] = []  # lightweight per-bar history after init
  308| 
  309|     def _window_feature_ready(hist: list[dict], center_i: int) -> bool:
  310|         """PRE+center+POST timestamps all present in finalized FeaturePipeline map."""
  311|         lo = center_i - PRE_N
  312|         hi = center_i + POST_N
  313|         if lo < 0 or hi >= len(hist):
  314|             return False
  315|         for j in range(lo, hi + 1):
  316|             if hist[j]["ts"] not in feature_ts_to_idx:
  317|                 return False
  318|         return True
  319| 
  320|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  321|     _bar_frame = BarFeatureFrame.from_csv(str(loader.filepath))
  322|     for candle in loader.stream():
  323|         candle_idx += 1
  324|         htf.push(candle)
  325|         if not warmup_done:
  326|             if candle_idx < bt_cfg.warmup_candles:
  327|                 continue
  328|             warmup_done = True
  329|         if not initialised:
  330|             if htf.seed_candles():
  331|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  332|                 initialised = True
  333|             continue
  334| 
  335|         state_before = engine.state.current_state.name
  336|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  337|         state_after = engine.state.current_state.name
  338|         action = result.get("action", "NONE")
  339|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  340|         families = match_family(state_before, state_after, action)
  341|         rec_lite = {
  342|             "candle_idx": candle_idx,
  343|             "ts": ts_key,
  344|             "state_before": state_before,
  345|             "state_after": state_after,
  346|             "action": action,
  347|             "families": families,
  348|             "feature_ready": ts_key in feature_ts_to_idx,
  349|         }
  350|         history.append(rec_lite)
  351| 
  352|         # First SWEEP_DETECTED with PRE_N history AND full 24-bar feature coverage
  353|         if action == "SWEEP_DETECTED" and first_sweep_stream_idx is None:
  354|             hist_i = len(history) - 1
  355|             if hist_i >= PRE_N and _window_feature_ready(history, hist_i):
  356|                 first_sweep_stream_idx = candle_idx
  357| 
  358|         for fid in families:
  359|             if fid not in first_family_hits:
  360|                 first_family_hits[fid] = {
  361|                     "family_id": fid,
  362|                     "first_candle_idx": candle_idx,
  363|                     "timestamp": ts_key,
  364|                     "state_before": state_before,
  365|                     "state_after": state_after,
  366|                     "action": action,
  367|                     "status": "OBSERVED_TRUE",
  368|                     "feature_ready": ts_key in feature_ts_to_idx,
  369|                 }
  370| 
  371|     # Fallback: any SWEEP with PRE_N + feature window readiness (scan history)
  372|     if first_sweep_stream_idx is None:
  373|         for i, h in enumerate(history):
  374|             if h["action"] == "SWEEP_DETECTED" and i >= PRE_N and _window_feature_ready(history, i):
  375|                 first_sweep_stream_idx = h["candle_idx"]
  376|                 break
  377|     if first_sweep_stream_idx is None:
  378|         print("BLOCKED: no RANGE→SWEEP with PRE/POST feature-ready context found")
  379|         return 2
  380| 
  381|     # Window: 8 before + transition + 15 after
  382|     hist_by_idx = {h["candle_idx"]: i for i, h in enumerate(history)}
  383|     if first_sweep_stream_idx not in hist_by_idx:
  384|         print("BLOCKED: first sweep not in post-init history")
  385|         return 2
  386|     h_i = hist_by_idx[first_sweep_stream_idx]
  387|     start_i = max(0, h_i - PRE_N)
  388|     end_i = min(len(history) - 1, h_i + POST_N)
  389|     window_hist = history[start_i : end_i + 1]
  390|     window_idxs = {h["candle_idx"] for h in window_hist}
  391|     # roles
  392|     role_by_idx = {}
  393|     for h in window_hist:
  394|         if h["candle_idx"] < first_sweep_stream_idx:
  395|             role_by_idx[h["candle_idx"]] = "PRE_CONTEXT"
  396|         elif h["candle_idx"] == first_sweep_stream_idx:
  397|             role_by_idx[h["candle_idx"]] = "TRANSITION"
  398|         else:
  399|             role_by_idx[h["candle_idx"]] = "POST_CONTEXT"
  400| 
  401|     # ── Pass 2: replay with trace ON only for window ──
  402|     engine2 = CRTEngine.from_production(crt_cfg)
  403|     hooks = CRTBaselineTraceHooks()
  404|     engine2.baseline_trace = hooks
  405|     htf2 = HTFBuilder(bt_cfg.htf_candles_per_range, "XAUUSD")
  406|     loader2 = CandleLoader(str(csv_path), "XAUUSD")
  407| 
  408|     records = []
  409|     candle_idx = 0
  410|     warmup_done = False
  411|     initialised = False
  412|     seq = 0
  413|     state_at_window_start = None
  414|     state_at_window_end = None
  415| 
  416|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  417|     _bar_frame2 = BarFeatureFrame.from_csv(str(loader2.filepath))
  418|     for candle in loader2.stream():
  419|         candle_idx += 1
  420|         htf2.push(candle)
  421|         if not warmup_done:
  422|             if candle_idx < bt_cfg.warmup_candles:
  423|                 continue
  424|             warmup_done = True
  425|         if not initialised:
  426|             if htf2.seed_candles():
  427|                 engine2.initialise_range(htf2.seed_candles(), htf2.current_htf_id, "UNKNOWN")
  428|                 initialised = True
  429|             continue
  430| 
  431|         in_window = candle_idx in window_idxs
  432|         if in_window and state_at_window_start is None:
  433|             state_at_window_start = engine2.state.current_state.name
  434| 
  435|         if in_window:
  436|             hooks.enabled = True
  437|         else:
  438|             hooks.enabled = False
  439|             engine2.sm.trace_hooks = None
  440| 
  441|         events_before = len(engine2.state.event_log)
  442|         state_before = engine2.state.current_state.name
  443|         result = engine2.process_candle(candle, htf2.current_htf_id, bar_features=_bar_frame2.for_candle(candle))
  444|         state_after = engine2.state.current_state.name
  445|         action = result.get("action", "NONE")
  446|         events_after = list(engine2.state.event_log[events_before:])
  447|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  448| 
  449|         if not in_window:
  450|             continue
  451| 
  452|         families = match_family(state_before, state_after, action)
  453|         rec = make_bar_record(
  454|             run_id=run_id,
  455|             git=git,
  456|             corpus_rel=corpus_rel,
  457|             corpus_sha=corpus_sha,
  458|             prod_sha=prod_sha,
  459|             eff_cfg=eff_cfg,
  460|             candle_idx=candle_idx,
  461|             candle=candle,
  462|             ts_key=ts_key,
  463|             feature_ts_to_idx=feature_ts_to_idx,
  464|             feature_vectors=feature_vectors,
  465|             hooks=hooks,
  466|             events_after=events_after,
  467|             result=result,
  468|             sequence=seq,
  469|             window_role=role_by_idx.get(candle_idx, "TARGET"),
  470|             families=families,
  471|         )
  472|         records.append(rec)
  473|         seq += 1
  474|         state_at_window_end = engine2.state.current_state.name
  475| 
  476|         if candle_idx == max(window_idxs):
  477|             hooks.enabled = False
  478|             engine2.sm.trace_hooks = None
  479|             break
  480| 
  481|     if len(records) < PRE_N + 1:
  482|         print(f"BLOCKED: insufficient window records {len(records)}")
  483|         return 2
  484| 
  485|     # Write JSONL
  486|     trace_path = OUT_DIR / "xauusd_crt_transition_trace_v1.jsonl"
  487|     with trace_path.open("w", encoding="utf-8") as f:
  488|         for r in records:
  489|             f.write(json.dumps(deep_jsonable(r), ensure_ascii=False) + "\n")
  490|     trace_sha = sha256_file(trace_path)
  491| 
  492|     # Aggregate inputs/config from window
  493|     input_usage: dict[str, dict] = {}
  494|     config_usage: dict[str, dict] = {}
  495|     for r in records:
  496|         for inp in r["crt_inputs"]["inputs"]:
  497|             n = inp.get("name") or "?"
  498|             u = input_usage.setdefault(
  499|                 n,
  500|                 {
  501|                     "input": n,
  502|                     "source_class": inp.get("source_class"),
  503|                     "source_name": inp.get("source_name"),
  504|                     "formula_id": inp.get("formula_id"),
  505|                     "feature_id": inp.get("feature_id"),
  506|                     "canonical_feature": bool(
  507|                         inp.get("feature_id") in CANONICAL_FEATURES if inp.get("feature_id") else False
  508|                     ),
  509|                     "bars_read": 0,
  510|                     "guards_affected": set(),
  511|                     "provenance_status": inp.get("provenance_status"),
  512|                 },
  513|             )
  514|             u["bars_read"] += 1
  515|         for g in r["state_transition"]["guards_evaluated"]:
  516|             gid = g.get("guard_id")
  517|             for inp in g.get("operands") or []:
  518|                 n = inp.get("name") or "?"
  519|                 if n in input_usage:
  520|                     input_usage[n]["guards_affected"].add(gid)
  521|             for th in g.get("thresholds") or []:
  522|                 ck = th.get("config_key") or th.get("name")
  523|                 u = config_usage.setdefault(
  524|                     ck,
  525|                     {
  526|                         "config_key": ck,
  527|                         "effective_value": th.get("runtime_value"),
  528|                         "bars_read": 0,
  529|                         "guards_affected": set(),
  530|                         "provenance_status": "PROVEN",
  531|                     },
  532|                 )
  533|                 u["bars_read"] += 1
  534|                 u["guards_affected"].add(gid)
  535| 
  536|     for u in input_usage.values():
  537|         u["guards_affected"] = sorted(u["guards_affected"])
  538|     for u in config_usage.values():
  539|         u["guards_affected"] = sorted(u["guards_affected"])
  540| 
  541|     # Coverage corpus
  542|     coverage_families = []
  543|     for fam in FAMILY_SPECS:
  544|         fid = fam["family_id"]
  545|         if fid in first_family_hits:
  546|             hit = dict(first_family_hits[fid])
  547|             hit["classification"] = "OBSERVED_TRUE"
  548|             coverage_families.append(hit)
  549|         else:
  550|             coverage_families.append(
  551|                 {
  552|                     "family_id": fid,
  553|                     "classification": "REACHABLE_NOT_OBSERVED"
  554|                     if fid
  555|                     not in (
  556|                         # none forced unreachable
  557|                     )
  558|                     else "UNKNOWN",
  559|                     "status": "NOT_OBSERVED_IN_CORPUS_SCAN",
  560|                     "note": "No first occurrence in full Phase-1 corpus scan under active config",
  561|                 }
  562|             )
  563| 
  564|     # Refine: observed false guards in window
  565|     observed_false_guards = []
  566|     observed_true_guards = []
  567|     for r in records:
  568|         for g in r["state_transition"]["guards_evaluated"]:
  569|             entry = {
  570|                 "timestamp": r["trace_identity"]["timestamp"],
  571|                 "guard_id": g["guard_id"],
  572|                 "from_state": g["from_state"],
  573|                 "candidate_to_state": g["candidate_to_state"],
  574|                 "result": g["result"],
  575|                 "window_role": r["trace_identity"]["window_role"],
  576|             }
  577|             if g["result"]:
  578|                 observed_true_guards.append(entry)
  579|             else:
  580|                 observed_false_guards.append(entry)
  581| 
  582|     coverage = {
  583|         "_doc": "CRT_EXECUTABLE_TRANSITION_COVERAGE_CORPUS V1 — first-occurrence scan + primary transition window",
  584|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  585|         "run_id": run_id,
  586|         "corpus_path": corpus_rel,
  587|         "corpus_sha256": corpus_sha,
  588|         "primary_window": {
  589|             "anchor_family": "RANGE_TO_SWEEP",
  590|             "anchor_candle_idx": first_sweep_stream_idx,
  591|             "anchor_timestamp": next(
  592|                 h["ts"] for h in history if h["candle_idx"] == first_sweep_stream_idx
  593|             ),
  594|             "pre_context_bars": PRE_N,
  595|             "post_context_bars": POST_N,
  596|             "records_captured": len(records),
  597|             "trace_sha256": trace_sha,
  598|         },
  599|         "families": coverage_families,
  600|         "window_guard_true": observed_true_guards,
  601|         "window_guard_false": observed_false_guards,
  602|         "full_scan_family_first_hits": first_family_hits,
  603|         "classification_legend": {
  604|             "OBSERVED_TRUE": "At least one occurrence in corpus scan or window",
  605|             "OBSERVED_FALSE": "Guard evaluated false in instrumented window",
  606|             "REACHABLE_NOT_OBSERVED": "Family defined in code; not hit in this corpus/config scan",
  607|             "UNREACHABLE": "Structurally impossible under current code (none asserted yet)",
  608|             "UNKNOWN": "Insufficient evidence",
  609|         },
  610|         "architectural_note": (
  611|             "CRT transition guards do not consume the 38-dim FeaturePipeline vector. "
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_baseline_trace:git_meta  src/runtime/crt_baseline_trace.py:415  `def git_meta(root: Path) -> dict:`
- runtime.crt_baseline_trace:sha256_file  src/runtime/crt_baseline_trace.py:407  `def sha256_file(path: Path) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  src/runtime/crt_baseline_trace.py:91  `def __init__(self) -> None:`
- features.bar_feature_frame:BarFeatureFrame.from_csv  src/features/bar_feature_frame.py:45  `def from_csv(cls, csv_path: str) -> "BarFeatureFrame":`  - Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
TRIVIAL (omitted, <= 4 lines): load_configs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2], runtime.backtest_v2.guard_xauusd_csv_path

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


============================== PACKET D-0225#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0225#2/2 (tier D) - root scripts.analysis.xauusd_crt_transition_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_configs -> effective_config_snapshot -> match_family -> make_bar_record -> deep_jsonable
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_crt_transition_trace:main  (scripts/analysis/xauusd_crt_transition_trace.py:262-738)  [WINDOW 582-738 of a 477-line function: names defined above line 582 are out of view - list them under Need to see, do not guess]
  262| def main() -> int:
  263|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  264|     run_id = (
  265|         f"xauusd-crt-transition-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-"
  266|         f"{uuid.uuid4().hex[:8]}"
  267|     )
  268|     git = git_meta(ROOT)
  ...
  582|     coverage = {
  583|         "_doc": "CRT_EXECUTABLE_TRANSITION_COVERAGE_CORPUS V1 — first-occurrence scan + primary transition window",
  584|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  585|         "run_id": run_id,
  586|         "corpus_path": corpus_rel,
  587|         "corpus_sha256": corpus_sha,
  588|         "primary_window": {
  589|             "anchor_family": "RANGE_TO_SWEEP",
  590|             "anchor_candle_idx": first_sweep_stream_idx,
  591|             "anchor_timestamp": next(
  592|                 h["ts"] for h in history if h["candle_idx"] == first_sweep_stream_idx
  593|             ),
  594|             "pre_context_bars": PRE_N,
  595|             "post_context_bars": POST_N,
  596|             "records_captured": len(records),
  597|             "trace_sha256": trace_sha,
  598|         },
  599|         "families": coverage_families,
  600|         "window_guard_true": observed_true_guards,
  601|         "window_guard_false": observed_false_guards,
  602|         "full_scan_family_first_hits": first_family_hits,
  603|         "classification_legend": {
  604|             "OBSERVED_TRUE": "At least one occurrence in corpus scan or window",
  605|             "OBSERVED_FALSE": "Guard evaluated false in instrumented window",
  606|             "REACHABLE_NOT_OBSERVED": "Family defined in code; not hit in this corpus/config scan",
  607|             "UNREACHABLE": "Structurally impossible under current code (none asserted yet)",
  608|             "UNKNOWN": "Insufficient evidence",
  609|         },
  610|         "architectural_note": (
  611|             "CRT transition guards do not consume the 38-dim FeaturePipeline vector. "
  612|             "Coverage is over CRT-local inputs + config + state memory."
  613|         ),
  614|     }
  615|     cov_path = OUT_DIR / "crt_executable_transition_coverage_corpus_v1.json"
  616|     cov_path.write_text(json.dumps(deep_jsonable(coverage), indent=2) + "\n", encoding="utf-8")
  617| 
  618|     # Manifest
  619|     anchor_ts = next(h["ts"] for h in history if h["candle_idx"] == first_sweep_stream_idx)
  620|     manifest = {
  621|         "artifact_id": "XAUUSD_CRT_TRANSITION_TRACE_V1",
  622|         "run_id": run_id,
  623|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  624|         "repository_commit": git["repository_commit"],
  625|         "dirty_worktree_status": git["dirty_worktree_status"],
  626|         "does_not_overwrite": "XAUUSD_CRT_BASELINE_TRACE_V1",
  627|         "baseline_v1_sha256": "26e185b943ec5caeee31d32a0b598b543f00a48f953d9fefc9a272eb77ea72d7",
  628|         "corpus_path": corpus_rel,
  629|         "corpus_hash": corpus_sha,
  630|         "corpus_rows": CORPUS_ROWS,
  631|         "config_path": "configs/production/v2_multi_2026_04.json",
  632|         "config_hash": prod_sha,
  633|         "config_id": "v2_multi_2026_04",
  634|         "prod_version": eff_cfg["prod_version"],
  635|         "feature_schema_hash": SCHEMA_HASH,
  636|         "feature_order_hash": FEATURE_ORDER_HASH,
  637|         "canonical_feature_count": 38,
  638|         "selection_rule": (
  639|             f"First SWEEP_DETECTED after normal warmup+init; capture {PRE_N} bars before + "
  640|             f"transition bar + {POST_N} bars after (target up to {WINDOW_N}). "
  641|             "Full-corpus first-occurrence scan for coverage corpus (trace off)."
  642|         ),
  643|         "pre_context_bars": PRE_N,
  644|         "post_context_bars": POST_N,
  645|         "anchor_family": "RANGE_TO_SWEEP",
  646|         "anchor_timestamp": anchor_ts,
  647|         "anchor_candle_idx": first_sweep_stream_idx,
  648|         "target_start_timestamp": records[0]["trace_identity"]["timestamp"],
  649|         "target_end_timestamp": records[-1]["trace_identity"]["timestamp"],
  650|         "target_bar_count": len(records),
  651|         "CRT_state_at_window_start": state_at_window_start,
  652|         "CRT_state_at_window_end": state_at_window_end,
  653|         "trace_file_path": str(trace_path.relative_to(ROOT)).replace("\\", "/"),
  654|         "trace_sha256": trace_sha,
  655|         "coverage_corpus_path": str(cov_path.relative_to(ROOT)).replace("\\", "/"),
  656|         "families_observed_in_full_scan": sorted(first_family_hits.keys()),
  657|         "trace_completeness_verdict": (
  658|             "COMPLETE"
  659|             if all(r["integrity"]["status"] == "COMPLETE" for r in records)
  660|             else "PARTIAL"
  661|         ),
  662|         "behavior_parity_verdict": "INHERITED_FROM_BASELINE_HOOKS_TESTS",
  663|     }
  664|     man_path = OUT_DIR / "xauusd_crt_transition_trace_v1.manifest.json"
  665|     man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  666| 
  667|     # Summary MD
  668|     lines = [
  669|         "# XAUUSD CRT Transition Trace V1 — Summary",
  670|         "",
  671|         f"**run_id:** `{run_id}`  ",
  672|         f"**anchor:** RANGE→SWEEP @ `{anchor_ts}` (candle_idx={first_sweep_stream_idx})  ",
  673|         f"**window:** {records[0]['trace_identity']['timestamp']} → {records[-1]['trace_identity']['timestamp']} "
  674|         f"({len(records)} bars; PRE={PRE_N} +1 + POST={POST_N})  ",
  675|         f"**states:** {state_at_window_start} → {state_at_window_end}  ",
  676|         f"**trace_sha256:** `{trace_sha}`  ",
  677|         f"**does not overwrite baseline V1** (`26e185b9…`)",
  678|         "",
  679|         "## Window matrix",
  680|         "",
  681|         "| seq | role | ts | before | after | action | guards | class | status |",
  682|         "|---|---|---|---|---|---|---|---|---|",
  683|     ]
  684|     for r in records:
  685|         st = r["state_transition"]
  686|         lines.append(
  687|             f"| {r['trace_identity']['trace_sequence']} | {r['trace_identity']['window_role']} | "
  688|             f"{r['trace_identity']['timestamp']} | {st['state_before']} | {st['state_after']} | "
  689|             f"{(st.get('action') or {}).get('action')} | {r['integrity']['evaluated_guard_count']} | "
  690|             f"{r['outputs']['output_classification']} | {r['integrity']['status']} |"
  691|         )
  692|     lines += ["", "## Full-scan first family hits", ""]
  693|     for fid, hit in sorted(first_family_hits.items()):
  694|         lines.append(
  695|             f"- `{fid}` @ {hit['timestamp']} {hit['state_before']}→{hit['state_after']} action={hit['action']}"
  696|         )
  697|     lines += ["", "## Families not observed in full scan", ""]
  698|     for fam in coverage_families:
  699|         if fam.get("classification") == "REACHABLE_NOT_OBSERVED":
  700|             lines.append(f"- `{fam['family_id']}`")
  701|     lines += ["", "## CRT inputs observed in window", ""]
  702|     for u in input_usage.values():
  703|         lines.append(
  704|             f"- `{u['input']}` class={u['source_class']} bars={u['bars_read']} "
  705|             f"canonical_name={u['canonical_feature']} formula={u.get('formula_id')}"
  706|         )
  707|     lines += ["", "## Config keys observed in window", ""]
  708|     if not config_usage:
  709|         lines.append("- _(none — no thresholded try_* path entered in window after sweep)_")
  710|     for u in config_usage.values():
  711|         lines.append(f"- `{u['config_key']}` value={u['effective_value']} bars={u['bars_read']}")
  712|     sum_path = OUT_DIR / "xauusd_crt_transition_trace_v1.summary.md"
  713|     sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  714| 
  715|     (OUT_DIR / "xauusd_crt_transition_trace_v1.summary.json").write_text(
  716|         json.dumps(
  717|             deep_jsonable(
  718|                 {
  719|                     "input_usage": list(input_usage.values()),
  720|                     "config_usage": list(config_usage.values()),
  721|                     "first_family_hits": first_family_hits,
  722|                     "records": len(records),
  723|                 }
  724|             ),
  725|             indent=2,
  726|         )
  727|         + "\n",
  728|         encoding="utf-8",
  729|     )
  730| 
  731|     print("SUCCESS")
  732|     print("run_id", run_id)
  733|     print("anchor", anchor_ts, "idx", first_sweep_stream_idx)
  734|     print("records", len(records))
  735|     print("trace_sha256", trace_sha)
  736|     print("families_observed", sorted(first_family_hits.keys()))
  737|     print("completeness", manifest["trace_completeness_verdict"])
  738|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_baseline_trace:git_meta  src/runtime/crt_baseline_trace.py:415  `def git_meta(root: Path) -> dict:`
- runtime.crt_baseline_trace:sha256_file  src/runtime/crt_baseline_trace.py:407  `def sha256_file(path: Path) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  src/runtime/crt_baseline_trace.py:91  `def __init__(self) -> None:`
- features.bar_feature_frame:BarFeatureFrame.from_csv  src/features/bar_feature_frame.py:45  `def from_csv(cls, csv_path: str) -> "BarFeatureFrame":`  - Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
TRIVIAL (omitted, <= 4 lines): load_configs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2], runtime.backtest_v2.guard_xauusd_csv_path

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


============================== PACKET D-0227 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0227 (tier D) - root scripts.analysis.xauusd_excel_feature_state_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _features_at_bar -> _parse_float_grid [i] -> write_outputs [i] -> _rel [i]
- Called from: scripts.analysis.xauusd_excel_feature_state_trace:main, scripts.analysis.xauusd_excel_feature_state_trace:run_xy_research

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_excel_feature_state_trace:_features_at_bar  (scripts/analysis/xauusd_excel_feature_state_trace.py:542-559)
  542| def _features_at_bar(feat_df: pd.DataFrame, bar_index: int) -> dict[str, Any]:
  543|     row = feat_df.iloc[bar_index]
  544|     out: dict[str, Any] = {
  545|         "warmup_complete": bool(row["warmup_complete"]),
  546|     }
  547|     for col in CANONICAL_FEATURES:
  548|         if col not in feat_df.columns:
  549|             out[col] = None
  550|             continue
  551|         val = row[col]
  552|         out[col] = None if pd.isna(val) else (float(val) if col != "session" else val)
  553|     # session may be numeric ordinal or label depending on pipeline emission
  554|     if "session" in feat_df.columns and not pd.isna(row["session"]):
  555|         try:
  556|             out["session"] = float(row["session"])
  557|         except (TypeError, ValueError):
  558|             out["session"] = row["session"]
  559|     return out

### scripts.analysis.xauusd_excel_feature_state_trace:_parse_float_grid  (scripts/analysis/xauusd_excel_feature_state_trace.py:533-539)
  533| def _parse_float_grid(raw: str, default: tuple[float, ...]) -> tuple[float, ...]:
  534|     if raw is None or str(raw).strip() == "":
  535|         return default
  536|     vals = tuple(float(p.strip()) for p in str(raw).split(",") if p.strip())
  537|     if not vals:
  538|         raise ValueError("empty research grid")
  539|     return vals

### scripts.analysis.xauusd_excel_feature_state_trace:write_outputs  (scripts/analysis/xauusd_excel_feature_state_trace.py:831-968)
  831| def write_outputs(
  832|     instrument: str,
  833|     out_dir: Path,
  834|     feat_df: pd.DataFrame,
  835|     crt_records: list[dict[str, Any]],
  836|     gate_rows: list[dict[str, Any]],
  837|     manifest: dict[str, Any],
  838| ) -> None:
  839|     out_dir.mkdir(parents=True, exist_ok=True)
  840| 
  841|     # ── trace.csv — the flat joined table ──────────────────────────────────
  842|     flat = pd.DataFrame(
  843|         [{k: v for k, v in r.items() if not k.startswith("_")} for r in crt_records]
  844|     )
  845|     gate_df = pd.DataFrame(gate_rows)
  846|     for col in GATE_COLS:
  847|         if col not in gate_df.columns:
  848|             gate_df[col] = np.nan
  849| 
  850|     ordered = ["timestamp", "bar_index", "open", "high", "low", "close", "volume"]
  851|     csv = pd.concat(
  852|         [
  853|             feat_df[["timestamp", "open", "high", "low", "close", "volume"]].reset_index(drop=True),
  854|             feat_df[list(CANONICAL_FEATURES)].reset_index(drop=True),
  855|             flat.drop(columns=["timestamp"], errors="ignore").reset_index(drop=True),
  856|             gate_df[GATE_COLS].reset_index(drop=True),
  857|         ],
  858|         axis=1,
  859|     )
  860|     csv["timestamp"] = [r["timestamp"] for r in crt_records]
  861|     cols = (
  862|         ordered
  863|         + list(CANONICAL_FEATURES)
  864|         + [c for c in STATE_COLS if c in csv.columns]
  865|         + GATE_COLS
  866|     )
  867|     csv = csv[[c for c in cols if c in csv.columns]]
  868|     csv.to_csv(out_dir / "trace.csv", index=False, na_rep="")
  869| 
  870|     # ── trace.jsonl — same bars, with the nested crt_inputs block ──────────
  871|     with open(out_dir / "trace.jsonl", "w", encoding="utf-8") as fh:
  872|         for i, rec in enumerate(crt_records):
  873|             row = feat_df.iloc[i]
  874|             payload = {
  875|                 "symbol": instrument,
  876|                 "timestamp": rec["timestamp"],
  877|                 "bar_index": rec["bar_index"],
  878|                 "raw_ohlcv": {
  879|                     k: float(row[k]) for k in ("open", "high", "low", "close", "volume")
  880|                 },
  881|                 "features": {
  882|                     c: (None if pd.isna(row[c]) else float(row[c]))
  883|                     for c in CANONICAL_FEATURES if c in feat_df.columns
  884|                 },
  885|                 "warmup_complete": bool(row["warmup_complete"]),
  886|                 "crt": {
  887|                     k: v for k, v in rec.items()
  888|                     if not k.startswith("_") and k not in ("timestamp", "bar_index")
  889|                 },
  890|                 "crt_inputs": _plain(rec["_crt_inputs"]),
  891|                 "gate_overlay": _plain(gate_rows[i]) or None,
  892|             }
  893|             fh.write(json.dumps(payload, default=str) + "\n")
  894| 
  895|     with open(out_dir / "manifest.json", "w", encoding="utf-8") as fh:
  896|         json.dump(manifest, fh, indent=2, default=str)
  897| 
  898|     knobs = manifest.get("configurable") or []
  899|     with open(out_dir / "knobs.json", "w", encoding="utf-8") as fh:
  900|         json.dump(knobs, fh, indent=2, default=str)
  901| 
  902|     feat_block = manifest.get("features") or {}
  903|     with open(out_dir / "feature_config.json", "w", encoding="utf-8") as fh:
  904|         json.dump(
  905|             {
  906|                 "identity_selectors": feat_block.get("identity_selectors"),
  907|                 "derived_warmup_rows": feat_block.get("derived_warmup_rows"),
  908|                 "config_source": feat_block.get("config_source"),
  909|                 "config_untouched_by_htf": feat_block.get("config_untouched_by_htf"),
  910|                 "config": feat_block.get("config"),
  911|             },
  912|             fh,
  913|             indent=2,
  914|             default=str,
  915|         )
  916| 
  917|     setups = [r for r in crt_records if r.get("action") in ("RETEST_CONFIRMED", "TRADE_OPENED")]
  918|     if setups:
  919|         keep = [
  920|             "bar_index", "timestamp", "action", "direction",
  921|             "plan_entry", "plan_sl", "plan_tp1", "plan_tp2", "plan_risk",
  922|             "plan_tp1_r", "plan_tp2_r", "plan_sl_atr_buffer", "plan_sl_valid",
  923|             "plan_outcome", "plan_exit_bar", "plan_exit_ts", "plan_exit_price",
  924|             "plan_disp_index", "plan_retest_index", "plan_atr_abs",
  925|             "trade_entry", "trade_sl", "trade_tp1", "trade_tp2", "trade_id",
  926|             "reject_reason",
  927|         ]
  928|         rows = [{k: s.get(k) for k in keep} for s in setups]
  929|         pd.DataFrame(rows).to_csv(out_dir / "setups.csv", index=False, na_rep="")
  930| 
  931|     xy = manifest.get("xy_research")
  932|     if xy:
  933|         slim_rows = [
  934|             {k: r.get(k) for k in (
  935|                 "timestamp", "bar_index", "direction",
  936|                 "x_tp1", "y_tp2", "z_sl_atr_buffer", "xy_order_ok",
  937|                 "plan_entry", "plan_sl", "plan_tp1", "plan_tp2", "plan_risk",
  938|                 "plan_sl_valid", "plan_outcome", "plan_exit_ts", "r_if_all_in",
  939|             )}
  940|             for r in xy.get("rows", [])
  941|         ]
  942|         pd.DataFrame(slim_rows).to_csv(out_dir / "research_xy.csv", index=False, na_rep="")
  943|         setups_feat = []
  944|         for s in xy.get("setups", []):
  945|             setups_feat.append(
  946|                 {
  947|                     "bar_index": s["bar_index"],
  948|                     "timestamp": s["timestamp"],
  949|                     "direction": s["direction"],
  950|                     "crt_atr_abs": s["crt_atr_abs"],
  951|                     "crt_reject_reason": s.get("crt_reject_reason"),
  952|                     "feature_config_identity": s["feature_config_at_bar"]["identity_selectors"],
  953|                     **{f"feat_{k}": v for k, v in s["feature_values_at_bar"].items()},
  954|                 }
  955|             )
  956|         pd.DataFrame(setups_feat).to_csv(
  957|             out_dir / "research_xy_setup_features.csv", index=False, na_rep=""
  958|         )
  959|         with open(out_dir / "research_xy_summary.json", "w", encoding="utf-8") as fh:
  960|             payload = {k: v for k, v in xy.items() if k != "rows"}
  961|             # Drop full 39-dim from summary JSON; CSV + trace.jsonl keep values.
  962|             slim_setups = []
  963|             for s in payload.get("setups", []):
  964|                 slim = dict(s)
  965|                 slim.pop("canonical_features_at_bar", None)
  966|                 slim_setups.append(slim)
  967|             payload["setups"] = slim_setups
  968|             json.dump(payload, fh, indent=2, default=str)

### scripts.analysis.xauusd_excel_feature_state_trace:_rel  (scripts/analysis/xauusd_excel_feature_state_trace.py:411-416)
  411| def _rel(path: Path) -> str:
  412|     path = Path(path).resolve()
  413|     try:
  414|         return str(path.relative_to(ROOT))
  415|     except ValueError:
  416|         return str(path)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.xauusd_excel_feature_state_trace:_plain  scripts/analysis/xauusd_excel_feature_state_trace.py:393  `def _plain(obj: Any) -> Any:`  - Enum/dataclass -> JSON-safe scalar.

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


============================== PACKET D-0229 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0229 (tier D) - root scripts.analysis.xauusd_phase1_finish_validation:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _write -> _load_rows
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_phase1_finish_validation:main  (scripts/analysis/xauusd_phase1_finish_validation.py:75-362)
   75| def main() -> int:
   76|     report: dict = {
   77|         "_doc": "XAUUSD M15 Phase-1 validation report on frozen candidate. Not economic.",
   78|         "generated_at_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
   79|         "binding_status_before": PHASE1_STATUS,
   80|         "gates": {},
   81|         "adversarial_clean_path": {},
   82|         "verdict": {},
   83|     }
   84| 
   85|     # ── Gate 0: binding ─────────────────────────────────────────────
   86|     try:
   87|         b = require_phase1_frozen_candidate(repo_root=ROOT)
   88|         report["gates"]["G0_BINDING"] = {
   89|             "status": "PASS",
   90|             "path": str(b.physical_path).replace("\\", "/"),
   91|             "sha256": b.content_hash_sha256,
   92|             "rows": b.rows,
   93|             "range": [b.start.isoformat(sep="T"), b.end.isoformat(sep="T")],
   94|             "explicitly_not": list(b.explicitly_not),
   95|         }
   96|     except Phase1CandidateError as e:
   97|         report["gates"]["G0_BINDING"] = {"status": "FAIL", "error": str(e)}
   98|         report["verdict"] = {
   99|             "XAUUSD_PHASE1_VALIDATION_STATUS": f"BLOCKED:binding:{e}",
  100|             "promotable": False,
  101|         }
  102|         _write(report)
  103|         return 1
  104| 
  105|     path = ROOT / PHASE1_PHYSICAL_PATH
  106|     rows = _load_rows(path)
  107|     report["gates"]["G0b_L1_FULL_STREAM"] = {
  108|         "status": "PASS",
  109|         "rows_validated": len(rows),
  110|         "first": rows[0]["ts"].isoformat(sep="T"),
  111|         "last": rows[-1]["ts"].isoformat(sep="T"),
  112|     }
  113| 
  114|     # ── G1 source provenance ────────────────────────────────────────
  115|     # Evidence: path under data/mt5 + lineage map + fetcher code + no yfinance twin identity
  116|     mt5_fetcher = (ROOT / "src/inout/mt5_candle_fetcher.py").is_file()
  117|     fetch_script = (ROOT / "scripts/data/fetch_and_verify_mt5.py").is_file()
  118|     lineage_doc = (
  119|         ROOT / "docs/governance/ohlcv-source-lineage-map-2026-07-10.md"
  120|     ).read_text(encoding="utf-8")
  121|     yf = ROOT / "data/yfinance/XAUUSD_M15.csv"
  122|     yf_same = yf.is_file() and _sha(yf) == PHASE1_SHA256
  123|     report["gates"]["G1_SOURCE_PROVENANCE"] = {
  124|         "status": "PASS_WITH_RESIDUAL",
  125|         "family": "mt5",
  126|         "physical_path_under_mt5_tree": True,
  127|         "acquisition_code_present": mt5_fetcher and fetch_script,
  128|         "lineage_map_family_mt5": "Family `mt5`" in lineage_doc,
  129|         "byte_identical_to_yfinance": yf_same,
  130|         "per_file_fetch_session_log": "ABSENT",
  131|         "confidence": "LIKELY",
  132|         "note": (
  133|             "PROVEN write path: MT5 copy_rates → data/mt5 + strict gate. "
  134|             "Per-instance acquisition session not logged → residual UNKNOWN on "
  135|             "exact fetch wall-clock; content-addressed pin still holds."
  136|         ),
  137|         "evidence": [
  138|             "docs/governance/ohlcv-source-lineage-map-2026-07-10.md §1",
  139|             "src/inout/mt5_candle_fetcher.py",
  140|             "scripts/data/fetch_and_verify_mt5.py",
  141|         ],
  142|     }
  143| 
  144|     # ── G2 timestamp / open-time semantics ──────────────────────────
  145|     # MT5 rates['time'] = bar open (static). Modal delta 15m. No mid-interval
  146|     # dual-fetch proof in-repo for this file → UNPROVEN for open-time at
  147|     # acquisition-family level (BC-2), but CONSISTENT with open-time grid.
  148|     deltas = [
  149|         int((rows[i + 1]["ts"] - rows[i]["ts"]).total_seconds() // 60)
  150|         for i in range(len(rows) - 1)
  151|         if rows[i + 1]["ts"] > rows[i]["ts"]
  152|     ]
  153|     modal = Counter(deltas).most_common(1)[0][0] if deltas else None
  154|     ooo = sum(1 for i in range(len(rows) - 1) if rows[i + 1]["ts"] < rows[i]["ts"])
  155|     dups = len(rows) - len({r["ts"] for r in rows})
  156|     report["gates"]["G2_TIMESTAMP_OPEN_TIME"] = {
  157|         "status": "PASS_CONSISTENT_UNPROVEN_LABEL",
  158|         "modal_delta_minutes": modal,
  159|         "expected_bar_minutes": 15,
  160|         "duplicates": dups,
  161|         "out_of_order": ooo,
  162|         "static_claim_mt5_open_time": (
  163|             "mt5_candle_fetcher uses rates['time'] as bar open epoch → UTC naive string "
  164|             "(lineage map PROVEN static)"
  165|         ),
  166|         "executable_open_vs_close_label_proof": "ABSENT (BC-2)",
  167|         "note": (
  168|             "Grid is 15m-monotonic with 0 dups/OOO. Open-time labeling for MT5 is "
  169|             "STATIC/NARRATIVE-supported in code; independent mid-interval re-fetch "
  170|             "proof not available in this pass → label convention remains "
  171|             "CONSISTENT_WITH_OPEN_TIME but not EXECUTABLE-PROVEN."
  172|         ),
  173|     }
  174| 
  175|     # ── G3 broker session / holiday behavior ────────────────────────
  176|     sc = get_prod_section("dataset_integrity").get("session_calendar", {})
  177|     holidays = set(sc.get("holidays") or [])
  178|     # Observed: Mon–Fri hour-00 missing (75m), first bar after weekend Mon 01:00
  179|     missing_hour0 = 0
  180|     for i in range(len(rows) - 1):
  181|         a, b = rows[i]["ts"], rows[i + 1]["ts"]
  182|         if (b - a) == timedelta(minutes=75) and a.minute == 45 and a.hour == 23:
  183|             missing_hour0 += 1
  184|     wd_hour = Counter((r["ts"].weekday(), r["ts"].hour) for r in rows)
  185|     sunday_bars = sum(1 for r in rows if r["ts"].weekday() == 6)
  186|     saturday_bars = sum(1 for r in rows if r["ts"].weekday() == 5)
  187|     # L3 on frozen
  188|     rep_l3 = validate_dataset(
  189|         str(path), instrument="XAUUSD", raise_on_fail=False, write_report=False
  190|     )
  191|     report["gates"]["G3_BROKER_SESSION_HOLIDAY"] = {
  192|         "status": "PASS_OBSERVED_PATTERN",
  193|         "l3_decision": rep_l3.get("decision"),
  194|         "l3_hard_failures": rep_l3.get("hard_failures"),
  195|         "saturday_bars": saturday_bars,
  196|         "sunday_bars": sunday_bars,
  197|         "n_75m_midnight_rollover_gaps": missing_hour0,
  198|         "config_weekday_open": f"wd={sc.get('weekday_open_weekday')} hour={sc.get('weekday_open_hour')}",
  199|         "config_daily_break_hours": sc.get("weekday_daily_break_hours"),
  200|         "config_holidays_count": len(holidays),
  201|         "session_calendar_consistency": "FAIL_VS_CONFIG",
  202|         "note": (
  203|             "Observed broker pattern on frozen bytes: 0 weekend bars; daily 23:45→01:00 "
  204|             "(75m) rollover; Mon open ~01:00 — disagrees with config daily_break_hours=[21] "
  205|             "and Sunday 22:00 open. Session semantics are OBSERVED+CONTENT-STABLE, not "
  206|             "independent broker-calendar certified. L3 default gate: "
  207|             f"{rep_l3.get('decision')}."
  208|         ),
  209|         "independent_broker_calendar": "UNPROVEN",
  210|     }
  211| 
  212|     # ── G4 volume semantics ─────────────────────────────────────────
  213|     vols = [r["v"] for r in rows]
  214|     zero_v = sum(1 for v in vols if v == 0)
  215|     neg_v = sum(1 for v in vols if v < 0)
  216|     report["gates"]["G4_VOLUME_SEMANTICS"] = {
  217|         "status": "PASS_DECLARED",
  218|         "volume_semantic": "TICK_VOLUME",
  219|         "rationale": (
  220|             "MT5 FX/metals rates tick_volume field written as 'volume' column "
  221|             "(broker tick count, not base/quote asset volume)"
  222|         ),
  223|         "is_synthetic": False,
  224|         "zero_volume_rows": zero_v,
  225|         "zero_volume_rate": zero_v / len(vols),
  226|         "negative_volume_rows": neg_v,
  227|         "min_volume": min(vols),
  228|         "median_volume": sorted(vols)[len(vols) // 2],
  229|         "max_volume": max(vols),
  230|         "feature_pipeline_proxy_branch_would_fire": zero_v == len(vols),
  231|         "note": (
  232|             "Semantic is DECLARED for Phase-1 on this corpus (tick volume). "
  233|             "Not base/quote asset volume. T-003 proxy does not fire (volume not all-zero)."
  234|         ),
  235|     }
  236| 
  237|     # ── G5 applicable adversarial clean-path probes ─────────────────
  238|     adv = {}
  239|     # Clean: CandleLoader streams full file
  240|     try:
  241|         n = 0
  242|         for _ in CandleLoader(str(path), "XAUUSD").stream():
  243|             n += 1
  244|         adv["PROBE_LOADER_CLEAN"] = {"status": "PASS", "rows": n}
  245|     except Exception as e:
  246|         adv["PROBE_LOADER_CLEAN"] = {"status": "FAIL", "error": str(e)}
  247| 
  248|     # Clean: L3
  249|     adv["PROBE_L3_CLEAN"] = {
  250|         "status": "PASS" if not rep_l3.get("hard_failures") else "FAIL",
  251|         "decision": rep_l3.get("decision"),
  252|         "hard_failures": rep_l3.get("hard_failures"),
  253|     }
  254| 
  255|     # Mutant probes: use non-XAUUSD filenames so Phase-1 guard does NOT rewrite
  256|     # the path back to the clean frozen candidate (would false-pass the probe).
  257|     with tempfile.TemporaryDirectory() as td:
  258|         mut = Path(td) / "MUTANT_DUP_M15.csv"
  259|         lines = path.read_text(encoding="utf-8").splitlines()
  260|         mid = len(lines) // 2
  261|         lines.insert(mid, lines[mid])
  262|         mut.write_text("\n".join(lines) + "\n", encoding="utf-8")
  263|         try:
  264|             n = 0
  265|             for _ in CandleLoader(str(mut), "MUTANT").stream():
  266|                 n += 1
  267|             adv["PROBE_LOADER_DUP_MUTANT"] = {
  268|                 "status": "FAIL_PROBE",
  269|                 "note": "expected raise on duplicate ts, streamed ok",
  270|                 "rows": n,
  271|             }
  272|         except Exception as e:
  273|             adv["PROBE_LOADER_DUP_MUTANT"] = {
  274|                 "status": "PASS",
  275|                 "raised": type(e).__name__,
  276|                 "message": str(e)[:200],
  277|             }
  278| 
  279|     with tempfile.TemporaryDirectory() as td:
  280|         mut = Path(td) / "MUTANT_GEOM_M15.csv"
  281|         lines = path.read_text(encoding="utf-8").splitlines()
  282|         parts = lines[100].split(",")
  283|         if len(parts) >= 6:
  284|             parts[2], parts[3] = parts[3], parts[2]
  285|             lines[100] = ",".join(parts)
  286|         mut.write_text("\n".join(lines) + "\n", encoding="utf-8")
  287|         try:
  288|             n = 0
  289|             for _ in CandleLoader(str(mut), "MUTANT").stream():
  290|                 n += 1
  291|             adv["PROBE_LOADER_GEOM_MUTANT"] = {"status": "FAIL_PROBE", "rows": n}
  292|         except Exception as e:
  293|             adv["PROBE_LOADER_GEOM_MUTANT"] = {
  294|                 "status": "PASS",
  295|                 "raised": type(e).__name__,
  296|                 "message": str(e)[:200],
  297|             }
  298| 
  299|     # Phase-1 identity: wrong path rewrite
  300|     g = guard_xauusd_csv_path(str(ROOT / "data" / "XAUUSD_M15.csv"), "XAUUSD", repo_root=ROOT)
  301|     adv["PROBE_IDENTITY_GUARD"] = {
  302|         "status": "PASS" if "mt5" in g.replace("\\", "/") else "FAIL",
  303|         "rewritten_to": g,
  304|     }
  305| 
  306|     # Binding pin drift detector (hash match already in G0)
  307|     adv["PROBE_FC23_PIN"] = {
  308|         "status": "PASS",
  309|         "on_disk_sha256": _sha(path),
  310|         "bound_sha256": PHASE1_SHA256,
  311|         "match": _sha(path) == PHASE1_SHA256,
  312|     }
  313| 
  314|     report["adversarial_clean_path"] = adv
  315|     probe_pass = all(v.get("status") == "PASS" for v in adv.values())
  316|     report["gates"]["G5_ADVERSARIAL_APPLICABLE"] = {
  317|         "status": "PASS" if probe_pass else "FAIL",
  318|         "probes_run": list(adv.keys()),
  319|         "note": (
  320|             "Applicable detectors that exist today: loader L1/L2, L3 hard-fail, "
  321|             "geometry, identity guard, pin hash. FC-04/05/06/08 (temporal label) "
  322|             "remain NO_CURRENT_DETECTOR — do not claim E-MT-01 complete."
  323|         ),
  324|         "e_mt_01_complete": False,
  325|     }
  326| 
  327|     # ── Rollup ──────────────────────────────────────────────────────
  328|     def _ok(st: str) -> bool:
  329|         return st.startswith("PASS")
  330| 
  331|     gate_statuses = {k: v.get("status", "FAIL") for k, v in report["gates"].items()}
  332|     all_pass = all(_ok(s) for s in gate_statuses.values())
  333|     # Residual: open-time not executable-proven; session calendar independent UNPROVEN;
  334|     # provenance per-fetch session ABSENT — still Phase-1 pass for content-addressed
  335|     # candidate if integrity + identity + volume declaration hold.
  336|     report["verdict"] = {
  337|         "XAUUSD_PHASE1_VALIDATION_STATUS": "PASS_CONTENT_ADDRESSED"
  338|         if all_pass
  339|         else "BLOCKED:gate_fail",
  340|         "promotable_to_authoritative": False,
  341|         "reason_not_promoted": (
  342|             "Phase-1 content-addressed validation can PASS while remaining "
  343|             "NOT AUTHORITATIVE / NOT VALIDATED / NOT ECONOMICALLY_ADMISSIBLE until "
  344|             "independent open-time proof + broker calendar certification + full "
  345|             "E-MT-01 mutation score. User promotion decision still required."
  346|         ),
  347|         "gate_statuses": gate_statuses,
  348|         "residuals": [
  349|             "G1: no per-fetch session log",
  350|             "G2: open-time label not dual-fetch proven",
  351|             "G3: independent broker calendar UNPROVEN; config session mismatch",
  352|             "G5: 8 FC classes still detector-less (temporal/identity contract)",
  353|         ],
  354|         "binding_unchanged": {
  355|             "path": PHASE1_PHYSICAL_PATH.as_posix(),
  356|             "sha256": PHASE1_SHA256,
  357|             "status_remains": PHASE1_STATUS,
  358|         },
  359|     }
  360|     _write(report)
  361|     print(json.dumps(report["verdict"], indent=2))
  362|     return 0 if all_pass else 1

### scripts.analysis.xauusd_phase1_finish_validation:_write  (scripts/analysis/xauusd_phase1_finish_validation.py:365-404)
  365| def _write(report: dict) -> None:
  366|     OUT_JSON.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
  367|     v = report["verdict"]
  368|     lines = [
  369|         "# XAUUSD Phase-1 Validation Report",
  370|         "",
  371|         f"Generated (UTC): `{report.get('generated_at_utc')}`",
  372|         "",
  373|         f"**Verdict:** `{v.get('XAUUSD_PHASE1_VALIDATION_STATUS')}`",
  374|         "",
  375|         f"Promotable to AUTHORITATIVE: **{v.get('promotable_to_authoritative')}**",
  376|         "",
  377|         v.get("reason_not_promoted", ""),
  378|         "",
  379|         "## Gate statuses",
  380|         "",
  381|         "| Gate | Status |",
  382|         "|---|---|",
  383|     ]
  384|     for k, st in (v.get("gate_statuses") or {}).items():
  385|         lines.append(f"| `{k}` | {st} |")
  386|     lines += ["", "## Residuals", ""]
  387|     for r in v.get("residuals") or []:
  388|         lines.append(f"- {r}")
  389|     lines += [
  390|         "",
  391|         "## Binding (unchanged)",
  392|         "",
  393|         "```json",
  394|         json.dumps(v.get("binding_unchanged"), indent=2),
  395|         "```",
  396|         "",
  397|         "Machine twin: `docs/governance/xauusd_phase1_validation_report-2026-07-10.json`",
  398|         "",
  399|         "Authority: research/governance only. Grants no economic claims.",
  400|         "",
  401|     ]
  402|     OUT_MD.write_text("\n".join(lines), encoding="utf-8")
  403|     print(f"Wrote {OUT_JSON}")
  404|     print(f"Wrote {OUT_MD}")

### scripts.analysis.xauusd_phase1_finish_validation:_load_rows  (scripts/analysis/xauusd_phase1_finish_validation.py:50-72)
   50| def _load_rows(path: Path):
   51|     rows = []
   52|     with open(path, encoding="utf-8") as f:
   53|         hdr = [h.strip().lower() for h in f.readline().strip().split(",")]
   54|         require_ohlcv_columns(hdr, source=str(path))
   55|         ti, oi, hi, li, ci, vi = (
   56|             hdr.index("timestamp"),
   57|             hdr.index("open"),
   58|             hdr.index("high"),
   59|             hdr.index("low"),
   60|             hdr.index("close"),
   61|             hdr.index("volume"),
   62|         )
   63|         for i, line in enumerate(f, start=2):
   64|             line = line.strip()
   65|             if not line:
   66|                 continue
   67|             p = line.split(",")
   68|             ts = parse_ohlcv_timestamp(p[ti])
   69|             o, h, l, c, v = map(float, (p[oi], p[hi], p[li], p[ci], p[vi]))
   70|             validate_ohlcv_row(o, h, l, c, v, source=str(path), line=i)
   71|             rows.append({"ts": ts, "o": o, "h": h, "l": l, "c": c, "v": v})
   72|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises
- data_ingestion.ohlcv_schema:validate_ohlcv_row  src/data_ingestion/ohlcv_schema.py:283  `def validate_ohlcv_row(`  - Value-integrity gate for one already-parsed candle (streaming/CSV loaders).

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


============================== PACKET D-0231 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0231 (tier D) - root scripts.analysis.zone_assignment_parity_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _variance_decomposition -> _load_kmeans_mirror -> _cohens_kappa
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.zone_assignment_parity_probe:main  (scripts/analysis/zone_assignment_parity_probe.py:151-457)
  151| def main(argv=None) -> int:
  152|     ap = argparse.ArgumentParser(description=__doc__,
  153|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  154|     ap.add_argument("--source", default=DEFAULT_SOURCE)
  155|     ap.add_argument("--registry", default=DEFAULT_REGISTRY)
  156|     ap.add_argument("--oracle", default=DEFAULT_ORACLE)
  157|     ap.add_argument("--out", default=DEFAULT_OUT)
  158|     ap.add_argument("--n-clusters", type=int, default=8)
  159|     ap.add_argument("--instrument", default="BNBUSDT")
  160|     ap.add_argument("--limit", type=int, default=None,
  161|                     help="cap records for a smoke run; a capped run CANNOT reproduce the "
  162|                          "oracle and is diagnostic only")
  163|     args = ap.parse_args(argv)
  164| 
  165|     registry = json.loads((_ROOT / args.registry).read_text(encoding="utf-8"))
  166|     zones = registry["zones"]
  167|     k = args.n_clusters
  168| 
  169|     report: dict = {
  170|         "probe": "zone assignment parity (label KMeans vs runtime Gaussian)",
  171|         "authority": "research/governance only; no G001 authority (CLAUDE.md 6.5)",
  172|         "instrument": args.instrument,
  173|         "source": args.source,
  174|         "registry": args.registry,
  175|         "scope_note": ("The live spine consumes only top_scores and never assigns a zone "
  176|                        "(live_engine.py check() note). This metric describes a partition "
  177|                        "no decision path acts on."),
  178|         "variance_decomposition": _variance_decomposition(registry),
  179|     }
  180| 
  181|     # ── load corpus exactly as the audit does ───────────────────────────────
  182|     weights = [1.0] * len(CANONICAL_FEATURE_ORDER)
  183|     vecs, raws, outcomes, rrs, feat_dicts = [], [], [], [], []
  184|     for rec in dz._load_records(_ROOT / args.source):
  185|         v = dz._vector_from_record(rec, weights)
  186|         if v is None:
  187|             continue
  188|         feats = rec["features"]
  189|         vecs.append(v)
  190|         raws.append([float(feats[name]) for name in CANONICAL_FEATURE_ORDER])
  191|         rrs.append(float(rec.get("rr_achieved", 0.0) or 0.0))
  192|         outcomes.append(str(rec.get("outcome", "UNKNOWN")))
  193|         feat_dicts.append(feats)
  194|         if args.limit is not None and len(vecs) >= args.limit:
  195|             break
  196|     n = len(vecs)
  197|     report["n_records"] = n
  198|     print(f"[parity] loaded {n} records")
  199| 
  200|     # ── label side: proven-equivalent vectorised KMeans ─────────────────────
  201|     mirror = _load_kmeans_mirror()
  202|     assign_np, _ = mirror._kmeans_vectorised_chunked(
  203|         np.asarray(vecs, dtype=np.float64), k, seed=1337)
  204|     assignments = [int(a) for a in assign_np]
  205|     reconstructed = [[i for i, a in enumerate(assignments) if a == c] for c in range(k)]
  206| 
  207|     membership = verify_membership(zones, reconstructed, outcomes, rrs)
  208|     report["membership_status"] = membership["status"]
  209|     print(f"[parity] membership_verification.status = {membership['status']}")
  210|     if membership["status"] == "FAILED":
  211|         report["verdict"] = "HALT_MEMBERSHIP_RECONSTRUCTION_FAILED"
  212|         (_ROOT / args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
  213|         print("[parity] HALT: membership mismatch - no conclusions drawn.")
  214|         return 2
  215|     mapping = membership["mapping"]
  216| 
  217|     # ── BLOCKING self-check: reproduce the recorded 0.4140 ──────────────────
  218|     parity = assignment_parity(raws, assignments, zones, mapping)
  219|     oracle = json.loads((_ROOT / args.oracle).read_text(encoding="utf-8"))["assignment_parity"]
  220|     d_overall = abs(parity["overall"] - oracle["overall"])
  221|     per_zone_deltas = {z: abs(parity["per_zone"].get(z, -1) - v)
  222|                        for z, v in oracle["per_zone"].items()}
  223|     reproduced = d_overall <= ORACLE_TOL and max(per_zone_deltas.values()) <= ORACLE_TOL
  224|     report["oracle_reproduction"] = {
  225|         "oracle_overall": oracle["overall"],
  226|         "probe_overall": parity["overall"],
  227|         "overall_delta": d_overall,
  228|         "max_per_zone_delta": max(per_zone_deltas.values()),
  229|         "reproduced": bool(reproduced),
  230|     }
  231|     # ASCII only: Windows console is cp1252 (CLAUDE.md 4 - console encoding constraint).
  232|     print(f"[parity] oracle {oracle['overall']} vs probe {parity['overall']} "
  233|           f"-> reproduced={reproduced}")
  234|     if not reproduced:
  235|         report["verdict"] = "HALT_ORACLE_NOT_REPRODUCED"
  236|         report["note"] = ("The probe could not reproduce the recorded parity, so no new "
  237|                           "metric from this pipeline is trustworthy. No conclusions drawn.")
  238|         (_ROOT / args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
  239|         print("[parity] HALT: oracle not reproduced.")
  240|         return 1
  241|     report["assignment_parity"] = parity
  242| 
  243|     # ── runtime side via the live-consistent path (margins) ─────────────────
  244|     mapper = HistoricalZoneMapper(ZoneMapConfig.from_prod_engine_runner())
  245|     label_of = [mapping.get(a, -1) for a in assignments]
  246|     runtime_of, margins = [], []
  247|     for i, feats in enumerate(feat_dicts):
  248|         row = mapper.map_row(feats, bar_index=i, instrument=args.instrument)
  249|         zid = row.get("best_zone_id")
  250|         runtime_of.append(int(str(zid).split("_")[-1]) if zid not in (None, "none") else -1)
  251|         margins.append(float(row.get("margin_best_second", 0.0)))
  252|         if (i + 1) % 25000 == 0:
  253|             print(f"[parity]   mapped {i + 1}/{n}")
  254|     report["registry_sha256"] = mapper._registry_sha256
  255| 
  256|     agree = [a == b for a, b in zip(label_of, runtime_of)]
  257|     counts = Counter(label_of)
  258|     majority = max(counts.values()) / n
  259| 
  260|     # Cross-check: the audit's standalone argmax re-implementation vs the live-consistent
  261|     # score_zone_cluster path. These SHOULD agree; a gap would mean the recorded metric
  262|     # never described the path it claimed to.
  263|     report["path_crosscheck"] = {
  264|         "audit_standalone_argmax_overall": parity["overall"],
  265|         "live_consistent_path_overall": sum(agree) / n,
  266|         "delta": abs(parity["overall"] - sum(agree) / n),
  267|         "paths_agree": bool(abs(parity["overall"] - sum(agree) / n) <= ORACLE_TOL),
  268|     }
  269| 
  270|     report["agreement"] = {
  271|         "raw": sum(agree) / n,
  272|         "majority_class_baseline": majority,
  273|         "uniform_random_baseline": 1.0 / k,
  274|         "cohens_kappa": _cohens_kappa(label_of, runtime_of, k),
  275|         "lift_over_majority": sum(agree) / n - majority,
  276|         "note": ("kappa corrects for the very unbalanced zone marginals; the majority "
  277|                  "baseline is the honest null, not 1/k."),
  278|     }
  279| 
  280|     # ── confusion matrix: where does each label zone actually land? ─────────
  281|     conf = [[0] * k for _ in range(k)]
  282|     for a, b in zip(label_of, runtime_of):
  283|         if 0 <= a < k and 0 <= b < k:
  284|             conf[a][b] += 1
  285|     report["confusion_matrix"] = {
  286|         "orientation": "rows = label (KMeans) zone, cols = runtime (Gaussian) zone",
  287|         "matrix": conf,
  288|         "row_normalised": [
  289|             [round(c / max(sum(row), 1), 4) for c in row] for row in conf
  290|         ],
  291|         "runtime_assignment_distribution": {
  292|             str(i): Counter(runtime_of).get(i, 0) for i in range(k)
  293|         },
  294|         "label_distribution": {str(i): counts.get(i, 0) for i in range(k)},
  295|     }
  296| 
  297|     # ── runtime concentration: does the argmax collapse onto a few zones? ───
  298|     rt_counts = Counter(runtime_of)
  299|     top2 = sorted(rt_counts.items(), key=lambda kv: -kv[1])[:2]
  300|     report["runtime_concentration"] = {
  301|         "note": ("The runtime argmax is not spread over the 8 zones. Concentration is "
  302|                  "itself part of why parity is low for the zones the runtime seldom picks."),
  303|         "top2_zones": [int(z) for z, _ in top2],
  304|         "top2_runtime_share": sum(c for _, c in top2) / n,
  305|         "top2_label_share": sum(counts.get(z, 0) for z, _ in top2) / n,
  306|     }
  307| 
  308|     # ── per-zone agreement AND margins ──────────────────────────────────────
  309|     m = np.asarray(margins, dtype=np.float64)
  310|     ag = np.asarray(agree, dtype=bool)
  311|     lab = np.asarray(label_of, dtype=int)
  312| 
  313|     per_zone = []
  314|     for i in range(k):
  315|         sel = lab == i
  316|         n_i = int(sel.sum())
  317|         if n_i == 0:
  318|             continue
  319|         m_i = m[sel]
  320|         marg = rt_counts.get(i, 0) / n                      # runtime marginal
  321|         parity_i = float(ag[sel].mean())
  322|         # agreement stratified by WITHIN-ZONE margin tercile
  323|         terciles = []
  324|         if n_i >= 3:
  325|             cuts = np.quantile(m_i, [0.0, 1 / 3, 2 / 3, 1.0])
  326|             for t in range(3):
  327|                 lo, hi = cuts[t], cuts[t + 1]
  328|                 s = (m_i >= lo) & (m_i <= hi) if t == 2 else (m_i >= lo) & (m_i < hi)
  329|                 if s.sum():
  330|                     terciles.append({
  331|                         "tercile": t + 1, "margin_lo": float(lo), "margin_hi": float(hi),
  332|                         "n": int(s.sum()), "agreement": float(ag[sel][s].mean()),
  333|                     })
  334|         per_zone.append({
  335|             "zone": i,
  336|             "label_n": n_i,
  337|             "label_share": n_i / n,
  338|             "runtime_n": rt_counts.get(i, 0),
  339|             "runtime_marginal": marg,
  340|             "parity": parity_i,
  341|             "lift": parity_i - marg,
  342|             "enrichment": (parity_i / marg) if marg > 0 else None,
  343|             "margin_median": float(np.median(m_i)),
  344|             "margin_p10": float(np.quantile(m_i, 0.10)),
  345|             "margin_p90": float(np.quantile(m_i, 0.90)),
  346|             "frac_margin_lt_0.01": float((m_i < 0.01).mean()),
  347|             "frac_margin_lt_0.05": float((m_i < 0.05).mean()),
  348|             "agreement_by_margin_tercile": terciles,
  349|         })
  350|     report["per_zone"] = per_zone
  351| 
  352|     # ── apply the PRE-DECLARED anomaly criterion ────────────────────────────
  353|     lifts = np.array([z["lift"] for z in per_zone], dtype=np.float64)
  354|     thr_lift = float(lifts.mean() + ANOMALY_LIFT_SD_MULT * lifts.std(ddof=0))
  355|     selected = [
  356|         z["zone"] for z in per_zone
  357|         if z["lift"] > thr_lift
  358|         or (z["enrichment"] is not None and z["enrichment"] > ANOMALY_ENRICHMENT_X)
  359|     ]
  360|     report["anomaly_criterion"] = {
  361|         "declared_before_inspection": True,
  362|         "expected_agreement_baseline": "runtime marginal m_i (not label share, not 1/k)",
  363|         "lift_threshold": thr_lift,
  364|         "lift_rule": f"lift > mean + {ANOMALY_LIFT_SD_MULT}*sd",
  365|         "enrichment_rule": f"enrichment > {ANOMALY_ENRICHMENT_X}x",
  366|         "selected_zones": selected,
  367|         "not_anomalous_note": ("Zones failing BOTH rules are explained by their runtime "
  368|                                "marginal alone. In particular a large LABEL zone with low "
  369|                                "parity is not anomalous if the runtime seldom picks it."),
  370|     }
  371| 
  372|     # ── focused investigation: ONLY the selected zones ──────────────────────
  373|     investigations = []
  374|     for zi in selected:
  375|         row = conf[zi]
  376|         tot = max(sum(row), 1)
  377|         dests = sorted(range(k), key=lambda j: -row[j])[:3]
  378|         zrec = next(z for z in per_zone if z["zone"] == zi)
  379|         terc = zrec["agreement_by_margin_tercile"]
  380|         grad = (terc[-1]["agreement"] - terc[0]["agreement"]) if len(terc) >= 2 else None
  381|         investigations.append({
  382|             "zone": zi,
  383|             "why_selected": {
  384|                 "lift": zrec["lift"], "exceeds_lift_threshold": zrec["lift"] > thr_lift,
  385|                 "enrichment": zrec["enrichment"],
  386|                 "exceeds_enrichment": (zrec["enrichment"] or 0) > ANOMALY_ENRICHMENT_X,
  387|             },
  388|             "top_runtime_destinations": [
  389|                 {"runtime_zone": j, "n": row[j], "share_of_label_zone": row[j] / tot}
  390|                 for j in dests
  391|             ],
  392|             "margin_profile": {
  393|                 "median": zrec["margin_median"],
  394|                 "frac_lt_0.01": zrec["frac_margin_lt_0.01"],
  395|                 "frac_lt_0.05": zrec["frac_margin_lt_0.05"],
  396|             },
  397|             "within_zone_margin_gradient": grad,
  398|             "instability_driven": (None if grad is None else bool(grad > 0.15)),
  399|         })
  400|     report["anomalous_zone_investigations"] = investigations
  401| 
  402|     # ── margin-gradient structure ───────────────────────────────────────────
  403|     # DO NOT average these. The per-zone gradients are BIMODAL in sign: zones the runtime
  404|     # favours agree MORE as margin grows, while zones it disfavours fall toward 0.000
  405|     # agreement at high margin. A mean over opposing signs is meaningless and would report
  406|     # a single "instability" verdict for two opposite behaviours. Report the split.
  407|     grads = {z["zone"]: (z["agreement_by_margin_tercile"][-1]["agreement"]
  408|                          - z["agreement_by_margin_tercile"][0]["agreement"])
  409|              for z in per_zone if len(z["agreement_by_margin_tercile"]) >= 2}
  410|     rising = sorted(z for z, g in grads.items() if g > 0.05)
  411|     falling = sorted(z for z, g in grads.items() if g < -0.05)
  412|     flat = sorted(z for z, g in grads.items() if -0.05 <= g <= 0.05)
  413|     top2_set = set(report["runtime_concentration"]["top2_zones"])
  414| 
  415|     report["margin_gradient_structure"] = {
  416|         "per_zone_gradient": {str(z): g for z, g in sorted(grads.items())},
  417|         "rising_zones": rising,
  418|         "falling_zones": falling,
  419|         "flat_zones": flat,
  420|         "bimodal": bool(rising and falling),
  421|         "mean_is_meaningless": bool(rising and falling),
  422|         "rising_are_runtime_attractors": bool(set(rising) & top2_set == top2_set),
  423|         "interpretation": (
  424|             "RISING zone: when the runtime is confident (large top1-top2 margin) it agrees "
  425|             "with the label -> disagreement there is near-tie INSTABILITY. "
  426|             "FALLING zone: when the runtime is confident it systematically picks a "
  427|             "DIFFERENT zone (agreement -> ~0) -> that disagreement is SYSTEMATIC "
  428|             "re-routing, not noise. Both mechanisms operate simultaneously on different "
  429|             "zones, which is why no single scalar describes the 41.4%."
  430|         ),
  431|     }
  432| 
  433|     report["verdict"] = {
  434|         "parity_reproduced": True,
  435|         "mechanical_cause": ("KMeans variance is 99.99% carried by dims the runtime "
  436|                              "zeroes; the two partitions are built on near-disjoint "
  437|                              "information."),
  438|         "all_zones_positive_lift": bool(all(z["lift"] > 0 for z in per_zone)),
  439|         "residual_over_majority_baseline": report["agreement"]["lift_over_majority"],
  440|         "cohens_kappa": report["agreement"]["cohens_kappa"],
  441|         "near_tie_prevalence": {
  442|             "frac_margin_lt_0.05_overall": float((m < 0.05).mean()),
  443|             "frac_margin_lt_0.01_overall": float((m < 0.01).mean()),
  444|         },
  445|         "two_mechanisms": ("near-tie instability (margins are tiny corpus-wide) AND "
  446|                            "systematic re-routing into the runtime's attractor zones"),
  447|         "instability_driven": "BIMODAL_SEE_margin_gradient_structure",
  448|         "anomalous_zones": selected,
  449|     }
  450| 
  451|     out = _ROOT / args.out
  452|     out.parent.mkdir(parents=True, exist_ok=True)
  453|     out.write_text(json.dumps(report, indent=2), encoding="utf-8")
  454|     print(f"[parity] wrote {out}")
  455|     print(json.dumps({"agreement": report["agreement"],
  456|                       "verdict": report["verdict"]}, indent=2))
  457|     return 0

### scripts.analysis.zone_assignment_parity_probe:_variance_decomposition  (scripts/analysis/zone_assignment_parity_probe.py:113-138)
  113| def _variance_decomposition(registry: dict) -> dict:
  114|     """Share of the KMeans (squared-Euclidean) variance carried by each dim.
  115| 
  116|     sigma IS the global per-dim std, so var_j = sigma_j^2 is exactly the per-dim
  117|     contribution to the unnormalised Euclidean objective.
  118|     """
  119|     fo = registry["feature_order"]
  120|     z0 = registry["zones"][0]
  121|     sigma = [float(s) for s in z0["sigma"]]
  122|     zero_idx = set(int(i) for i in z0["meta"]["zero_indices"])
  123|     var = [s * s for s in sigma]
  124|     total = sum(var)
  125|     zeroed = sum(var[i] for i in zero_idx)
  126|     ranked = sorted(range(len(fo)), key=lambda j: -var[j])
  127|     return {
  128|         "note": ("var_j = sigma_j^2 = per-dim contribution to the unnormalised squared-"
  129|                  "Euclidean objective KMeans minimises."),
  130|         "total_variance": total,
  131|         "zeroed_dims_variance_share": zeroed / total,
  132|         "active_dims_variance_share": (total - zeroed) / total,
  133|         "top_contributors": [
  134|             {"feature": fo[j], "sigma": sigma[j], "variance_share": var[j] / total,
  135|              "zeroed_at_runtime": j in zero_idx}
  136|             for j in ranked[:8]
  137|         ],
  138|     }

### scripts.analysis.zone_assignment_parity_probe:_cohens_kappa  (scripts/analysis/zone_assignment_parity_probe.py:141-148)
  141| def _cohens_kappa(labels: list[int], runtime: list[int], k: int) -> float:
  142|     n = len(labels)
  143|     if n == 0:
  144|         return 0.0
  145|     po = sum(1 for a, b in zip(labels, runtime) if a == b) / n
  146|     lc, rc = Counter(labels), Counter(runtime)
  147|     pe = sum((lc.get(i, 0) / n) * (rc.get(i, 0) / n) for i in range(k))
  148|     return (po - pe) / (1.0 - pe) if pe < 1.0 else 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_label_audit:verify_membership  src/research/zone_label_audit.py:129  `def verify_membership(stored_zones: list[dict],`  - Tiered proof that the reconstructed KMeans partition IS the one that made the stored labels.
- research.zone_label_audit:assignment_parity  src/research/zone_label_audit.py:206  `def assignment_parity(vectors: list[list[float]], recon_assign: list[int],`  - Fraction of members whose reconstructed-KMeans zone == runtime-Gaussian zone.
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.__init__  src/research/zone_mapping/historical_zone_mapper.py:86  `def __init__(self, config: ZoneMapConfig):`
- research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  src/research/zone_mapping/historical_zone_mapper.py:58  `def from_prod_engine_runner(cls) -> "ZoneMapConfig":`  - Load knobs from active production engine_runner (fail-closed).
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_row  src/research/zone_mapping/historical_zone_mapper.py:98  `def map_row(`  - Score one TRADE_OPENED-shaped (or any-bar) feature dict.
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load_kmeans_mirror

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


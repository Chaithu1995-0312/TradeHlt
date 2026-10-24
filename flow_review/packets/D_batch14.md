EPIC-86 TIER D batch 14 (wave D1): 7 flows, ~1300 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0641 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0641 (tier D) - root scripts.training.train_trade_net_v2:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _glob_opportunity_files -> load_opportunity_records -> filter_usable_records -> is_closed -> _resolve_outcome -> _load_min_new_samples -> _emit
- Called from: scripts.training.train_trade_net_v2:extract_labels
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_trade_net_v2:main  (scripts/training/train_trade_net_v2.py:471-585)
  471| def main() -> int:
  472|     ap = argparse.ArgumentParser(description="Train TradeNet v2 for a single instrument.")
  473|     ap.add_argument("--instrument", required=True, help="Target instrument (e.g. ETHUSDT)")
  474|     ap.add_argument("--logs-root", default="logs", help="Root directory for opportunities JSONLs")
  475|     ap.add_argument("--epochs", type=int, default=100)
  476|     ap.add_argument("--batch-size", type=int, default=64)
  477|     ap.add_argument("--lr", type=float, default=1e-3)
  478|     ap.add_argument("--shadow", action="store_true",
  479|                     help="Register only, do not promote (for shadow validation)")
  480|     ap.add_argument("--force-promote", action="store_true",
  481|                     help="Bypass auc_p_tp1 regression guard during promotion")
  482|     ap.add_argument("--version", default=None,
  483|                     help="Explicit version label; defaults to v2_{INSTR}_{YYYYMMDDHHMMSS}")
  484|     args = ap.parse_args()
  485| 
  486|     logs_root = Path(args.logs_root)
  487|     if not logs_root.is_absolute():
  488|         logs_root = _REPO / logs_root
  489| 
  490|     paths = _glob_opportunity_files(logs_root, args.instrument)
  491|     if not paths:
  492|         log.error("No opportunities files found for %s under %s", args.instrument, logs_root)
  493|         return 2
  494|     log.info("found %d opportunity file(s) for %s", len(paths), args.instrument)
  495|     records = load_opportunity_records(paths, args.instrument)
  496|     log.info("loaded %d raw records (instrument-filtered)", len(records))
  497| 
  498|     records = filter_usable_records(records)
  499|     closed = [r for r in records if is_closed(r)]
  500|     log.info("usable=%d  closed=%d", len(records), len(closed))
  501| 
  502|     min_samples = _load_min_new_samples()
  503|     if len(closed) < min_samples:
  504|         _emit("TRADENET_INSUFFICIENT_DATA", "WARNING",
  505|               {"instrument": args.instrument,
  506|                "n_closed": len(closed), "floor": min_samples})
  507|         log.error(
  508|             "Insufficient closed records: %d < %d. Skipping train. (Override the "
  509|             "floor by editing training_trigger.min_new_samples in the production "
  510|             "config.)", len(closed), min_samples)
  511|         return 1
  512| 
  513|     X = build_input_matrix(closed)
  514|     Y = extract_labels(closed)
  515|     if X.shape[0] != Y.shape[0]:
  516|         log.error("X/Y row mismatch: X=%s Y=%s — aborting", X.shape, Y.shape)
  517|         return 1
  518|     if X.shape[0] == 0:
  519|         log.error("No usable records after feature extraction")
  520|         return 1
  521|     if X.shape[1] != INPUT_DIM:
  522|         log.error(
  523|             "Feature width %d != INPUT_DIM %d (CANONICAL_FEATURE_DIM=%d)",
  524|             X.shape[1],
  525|             INPUT_DIM,
  526|             CANONICAL_FEATURE_DIM,
  527|         )
  528|         return 1
  529|     log.info(
  530|         "training matrix | n=%d feature_dim=%d (canonical live schema)",
  531|         X.shape[0],
  532|         X.shape[1],
  533|     )
  534| 
  535|     class_balance = {
  536|         head: [int((Y[:, i] <= 0.5).sum()), int((Y[:, i] > 0.5).sum())]
  537|         for i, head in enumerate(HEAD_NAMES)
  538|     }
  539|     log.info("class_balance | tp1=%s tp2=%s be=%s",
  540|              class_balance["p_tp1"], class_balance["p_tp2"], class_balance["p_survives_be"])
  541| 
  542|     model, mean, std, metrics = _train_model(
  543|         X, Y, epochs=args.epochs, lr=args.lr, batch_size=args.batch_size,
  544|     )
  545|     log.info("training complete | metrics=%s", metrics)
  546| 
  547|     ts = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
  548|     version = args.version or f"v2_{args.instrument.lower()}_{ts}"
  549|     model_dir = _REPO / "models" / args.instrument / ts
  550|     model_path = model_dir / f"tradenet_v2_{args.instrument}_{ts}.json"
  551|     _export_envelope(
  552|         model, mean, std,
  553|         instrument=args.instrument,
  554|         version=version,
  555|         metrics=metrics,
  556|         n_total=len(records),
  557|         n_closed=len(closed),
  558|         class_balance=class_balance,
  559|         output_path=model_path,
  560|     )
  561| 
  562|     try:
  563|         from core.model_registry import register_tradenet, promote_tradenet
  564|     except Exception as exc:
  565|         log.error("Could not import model_registry helpers: %s", exc)
  566|         return 1
  567| 
  568|     register_tradenet(
  569|         version=version,
  570|         model_file=str(model_path),
  571|         metrics=metrics,
  572|         instrument=args.instrument,
  573|         run_id=ts,
  574|     )
  575|     log.info("registered TradeNet v2 version=%s", version)
  576| 
  577|     if args.shadow:
  578|         log.info("shadow mode — skipping promotion. Validate then run promote_tradenet manually.")
  579|         return 0
  580| 
  581|     ok, reason = promote_tradenet(
  582|         version, instrument=args.instrument, force=args.force_promote,
  583|     )
  584|     log.info("promotion result | ok=%s reason=%s", ok, reason)
  585|     return 0 if ok else 3

### scripts.training.train_trade_net_v2:_glob_opportunity_files  (scripts/training/train_trade_net_v2.py:79-98)
   79| def _glob_opportunity_files(root: Path, instrument: str) -> list[Path]:
   80|     """Find opportunities_*.jsonl files relevant to the instrument.
   81| 
   82|     Matches both ``logs/opportunities_{INSTR}.jsonl`` and
   83|     ``logs/{INSTR}/**/opportunities.jsonl``. Returns files in deterministic order.
   84|     """
   85|     candidates: list[Path] = []
   86|     candidates.extend(root.glob(f"opportunities_{instrument}.jsonl"))
   87|     candidates.extend(root.glob(f"opportunities_{instrument}_*.jsonl"))
   88|     candidates.extend(root.glob(f"{instrument}/**/opportunities.jsonl"))
   89|     candidates.extend(root.glob(f"{instrument}/**/opportunities_*.jsonl"))
   90|     # Dedup, keep stable order.
   91|     seen: set[Path] = set()
   92|     out: list[Path] = []
   93|     for p in candidates:
   94|         if p in seen:
   95|             continue
   96|         seen.add(p)
   97|         out.append(p)
   98|     return sorted(out)

### scripts.training.train_trade_net_v2:load_opportunity_records  (scripts/training/train_trade_net_v2.py:101-123)
  101| def load_opportunity_records(
  102|     paths: Iterable[Path],
  103|     instrument: str,
  104| ) -> list[dict]:
  105|     """Stream JSONL files and keep only records matching the instrument."""
  106|     out: list[dict] = []
  107|     for p in paths:
  108|         try:
  109|             with p.open("r", encoding="utf-8") as fh:
  110|                 for line in fh:
  111|                     line = line.strip()
  112|                     if not line:
  113|                         continue
  114|                     try:
  115|                         rec = json.loads(line)
  116|                     except json.JSONDecodeError:
  117|                         continue
  118|                     if rec.get("instrument") and rec["instrument"] != instrument:
  119|                         continue
  120|                     out.append(rec)
  121|         except OSError as exc:
  122|             log.warning("could not read %s — %s", p, exc)
  123|     return out

### scripts.training.train_trade_net_v2:filter_usable_records  (scripts/training/train_trade_net_v2.py:196-207)
  196| def filter_usable_records(records: list[dict]) -> list[dict]:
  197|     """Drop records lacking a complete live canonical features dict."""
  198|     out: list[dict] = []
  199|     required = set(CANONICAL_FEATURES)
  200|     for rec in records:
  201|         feats = rec.get("features")
  202|         if not isinstance(feats, dict):
  203|             continue
  204|         if not required.issubset(feats.keys()):
  205|             continue
  206|         out.append(rec)
  207|     return out

### scripts.training.train_trade_net_v2:_load_min_new_samples  (scripts/training/train_trade_net_v2.py:431-456)
  431| def _load_min_new_samples() -> int:
  432|     """Read training_trigger.min_new_samples from the production config; falls
  433|     back to 500 if the key is absent. Mirrors the Gaussian/RR pipeline floor."""
  434|     try:
  435|         from config_layer.production_loader import get_prod_config
  436|         cfg = get_prod_config()
  437|     except Exception:
  438|         try:
  439|             cfg_path = _REPO / "configs" / "production" / "v1_multi_2026_03.json"
  440|             cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
  441|         except Exception:
  442|             return 500
  443|     # Two possible nesting paths — direct or under "training".
  444|     for path in (("training", "training_trigger"), ("training_trigger",)):
  445|         node = cfg
  446|         for k in path:
  447|             if not isinstance(node, dict):
  448|                 node = None
  449|                 break
  450|             node = node.get(k)
  451|         if isinstance(node, dict) and "min_new_samples" in node:
  452|             try:
  453|                 return int(node["min_new_samples"])
  454|             except (TypeError, ValueError):
  455|                 pass
  456|     return 500

### scripts.training.train_trade_net_v2:_emit  (scripts/training/train_trade_net_v2.py:459-464)
  459| def _emit(event: str, severity: str, payload: dict) -> None:
  460|     try:
  461|         from utils.integrity_events import emit_integrity_event
  462|         emit_integrity_event(event, severity, "train_trade_net_v2", payload)
  463|     except Exception:
  464|         pass
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.train_trade_net_v2:build_input_matrix  scripts/training/train_trade_net_v2.py:173  `def build_input_matrix(records: list[dict]) -> np.ndarray:`  - Build (N, CANONICAL_FEATURE_DIM) feature matrix from opportunity records.
- scripts.training.train_trade_net_v2:extract_labels  scripts/training/train_trade_net_v2.py:148  `def extract_labels(records: list[dict]) -> np.ndarray:`  - Build (N, 3) label matrix [reaches_tp1, reaches_tp2, survives_be].
- scripts.training.train_trade_net_v2:_train_model  scripts/training/train_trade_net_v2.py:254  `def _train_model(`  - Train the 3-head model. Returns (model, scaler_mean, scaler_std, metrics).
- scripts.training.train_trade_net_v2:_export_envelope  scripts/training/train_trade_net_v2.py:358  `def _export_envelope(`
- core.model_registry:register_tradenet  src/core/model_registry.py:1460  `def register_tradenet(version: str, model_file: str, metrics: dict,`
- core.model_registry:promote_tradenet  src/core/model_registry.py:1467  `def promote_tradenet(`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): is_closed, _resolve_outcome

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
get_prod_config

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


============================== PACKET D-0004 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0004 (tier D) - root scripts.analysis.analytics_evidence_class_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_payload
- Called from: scripts.analysis.analytics_evidence_class_census:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.analytics_evidence_class_census:write_payload  (scripts/analysis/analytics_evidence_class_census.py:185-209)
  185| def write_payload(payload: dict, output_dir: Path) -> tuple[Path, Path]:
  186|     date = payload["generated_at_utc"][:10]
  187|     stem = f"analytics_evidence_class_census-{date}"
  188|     json_path = output_dir / f"{stem}.json"
  189|     md_path = output_dir / f"{stem}.md"
  190|     if json_path.exists() or md_path.exists():
  191|         raise FileExistsError(f"dated EC-001 artifact already exists: {stem}")
  192|     output_dir.mkdir(parents=True, exist_ok=True)
  193|     json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
  194|     lines = [
  195|         "# EC-001 Evidence Class Census",
  196|         "",
  197|         f"- Run: `{payload['run_id']}`",
  198|         f"- Commit: `{payload['git_commit_sha']}`",
  199|         f"- Classifier: `{payload['classifier_version']}`",
  200|         f"- Registry: `{payload['registry_path']}` (`{payload['registry_sha256']}`)",
  201|         "",
  202|         "| Evidence class | Count |",
  203|         "|---|---:|",
  204|         *[f"| {name} | {payload['counts'][name]} |" for name in CLASSIFICATIONS],
  205|         "",
  206|         "This is an observation artifact. It does not promote an analytics-registry column or attribution eligibility.",
  207|     ]
  208|     md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  209|     return json_path, md_path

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


============================== PACKET D-0009 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0009 (tier D) - root scripts.analysis.b2a_feature_candidate_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _provenance -> downstream_diagnostics [i] -> _spearman -> _pearson -> _write_artifact [i] -> _to_md
- Called from: scripts.analysis.b2a_feature_candidate_certification:build_report, scripts.analysis.b2a_feature_candidate_certification:main
KNOWN (already recorded - do NOT re-report these):
- F-053: B2A — the FM-030/FM-031 candidate formulas (`ema_spread_atr`/`momentum_score_atr`) are CERTIFIED mathematically/temporally sound (PROMOTE = 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.b2a_feature_candidate_certification:_provenance  (scripts/analysis/b2a_feature_candidate_certification.py:414-456)
  414| def _provenance() -> dict:
  415|     guard = "atr>0 and close>0 else nan"
  416|     return {
  417|         "ema_spread_atr": {
  418|             "candidate_id": "FM-030", "replaces": "FM-022",
  419|             "semantic_version": "2.0-atr-absolute", "units": "dimensionless",
  420|             "normalization_basis": "atr_absolute",
  421|             "formula": "(ema_fast - ema_slow) / (atr * close)",
  422|             "guard": guard,
  423|             "linked_formula_dag": {
  424|                 "ema_fast": "close.ewm(span=9, adjust=False).mean()",
  425|                 "ema_slow": "close.ewm(span=21, adjust=False).mean()",
  426|                 "TR_abs": "max(high-low, |high-prev_close|, |low-prev_close|)",
  427|                 "ATR_abs": "SMA14(TR_abs)  (== feature_pipeline atr_14_raw)",
  428|                 "atr_relative": "atr_14_raw / close  (pipeline `atr` column)",
  429|                 "atr_absolute_reconstructed": "atr_relative * close  (== ATR_abs)",
  430|                 "ema_spread_atr": "(ema_fast - ema_slow) / ATR_abs",
  431|             },
  432|             "raw_inputs": ["high", "low", "close"],
  433|             "lookback": {"ema_fast": 9, "ema_slow": 21, "atr": 14},
  434|             "warmup": "first ATR_LOOKBACK-1 bars have NaN ATR_abs → candidate NaN (dropped by pipeline finalize)",
  435|             "availability": "bar t uses OHLC ≤ t only (trailing SMA/EWM); no lookahead",
  436|             "pit_semantics": "same-bar / backward-looking; prefix-invariant",
  437|         },
  438|         "momentum_score_atr": {
  439|             "candidate_id": "FM-031", "replaces": "FM-023",
  440|             "semantic_version": "2.0-atr-absolute", "units": "dimensionless",
  441|             "normalization_basis": "atr_absolute",
  442|             "formula": "close_delta / (atr * close)",
  443|             "guard": guard,
  444|             "linked_formula_dag": {
  445|                 "close_delta": "close.diff()  (one-bar change)",
  446|                 "TR_abs": "max(high-low, |high-prev_close|, |low-prev_close|)",
  447|                 "ATR_abs": "SMA14(TR_abs)  (== feature_pipeline atr_14_raw)",
  448|                 "momentum_score_atr": "close_delta / ATR_abs",
  449|             },
  450|             "raw_inputs": ["high", "low", "close"],
  451|             "lookback": {"close_delta": 1, "atr": 14},
  452|             "warmup": "row 0 close_delta NaN + first ATR_LOOKBACK-1 bars NaN ATR_abs → candidate NaN",
  453|             "availability": "bar t uses OHLC ≤ t only; no lookahead",
  454|             "pit_semantics": "same-bar delta / backward-looking; prefix-invariant",
  455|         },
  456|     }

### scripts.analysis.b2a_feature_candidate_certification:downstream_diagnostics  (scripts/analysis/b2a_feature_candidate_certification.py:324-357)
  324| def downstream_diagnostics(base: pd.DataFrame) -> dict:
  325|     """authority: none. Legacy-vs-candidate behavior, incl. the legacy scale defect.
  326|     Prior behavioral/decision-impact/economic evidence is UNKNOWN for certification."""
  327|     pipe = _run_pipeline(base)
  328|     indep = _independent_reconstruction(base)
  329|     shared = pipe.index.intersection(indep.index)
  330|     diag = {"_authority": "none — NEVER an input to the certification verdict"}
  331|     for feat, legacy_col in (("ema_spread", "ema_spread"), ("momentum_score", "momentum_score")):
  332|         cand = indep.loc[shared, "cand_es" if feat == "ema_spread" else "cand_ms"].to_numpy("float64")
  333|         leg = pipe.loc[shared, legacy_col].to_numpy("float64")
  334|         m = np.isfinite(cand) & np.isfinite(leg)
  335|         sign_dis = float(np.mean(np.sign(cand[m]) != np.sign(leg[m]))) if m.any() else float("nan")
  336|         diag[feat] = {
  337|             "spearman_rank_correlation_legacy_vs_candidate": _spearman(leg, cand),
  338|             "sign_disagreement_fraction": sign_dis,
  339|             "note": "monotone within-instrument by construction; kept for context only",
  340|         }
  341|     # legacy scale defect (the thing FM-030/031 corrects) — diagnostic reproduction
  342|     p1 = _run_pipeline(base)
  343|     scaled = base.copy()
  344|     for c in ("open", "high", "low", "close"):
  345|         scaled[c] = scaled[c] * 100.0
  346|     p100 = _run_pipeline(scaled)
  347|     sh = p1.index.intersection(p100.index)
  348|     for feat in ("ema_spread", "momentum_score"):
  349|         a = np.abs(p1.loc[sh, feat].to_numpy("float64"))
  350|         b = np.abs(p100.loc[sh, feat].to_numpy("float64"))
  351|         mm = np.isfinite(a) & np.isfinite(b) & (a > 0)
  352|         ratio = float(np.median(b[mm] / a[mm])) if mm.any() else float("nan")
  353|         diag.setdefault("legacy_scale_defect", {})[feat] = {
  354|             "median_ratio_x100_over_x1": ratio,
  355|             "interpretation": "legacy scales with price (~100x) — the defect; candidate is scale-invariant",
  356|         }
  357|     return diag

### scripts.analysis.b2a_feature_candidate_certification:_spearman  (scripts/analysis/b2a_feature_candidate_certification.py:190-196)
  190| def _spearman(a: np.ndarray, b: np.ndarray) -> float:
  191|     m = np.isfinite(a) & np.isfinite(b)
  192|     if m.sum() < 2:
  193|         return float("nan")
  194|     ra = pd.Series(a[m]).rank().to_numpy()
  195|     rb = pd.Series(b[m]).rank().to_numpy()
  196|     return _pearson(ra, rb)

### scripts.analysis.b2a_feature_candidate_certification:_write_artifact  (scripts/analysis/b2a_feature_candidate_certification.py:582-602)
  582| def _write_artifact(rep: dict) -> tuple[Path, str]:
  583|     stem = f"b2a_feature_candidate_certification-{_STAMP}"
  584|     out_json = _GOV / f"{stem}.json"
  585|     out_md = _GOV / f"{stem}.md"
  586|     out_ptr = _GOV / "b2a_feature_candidate_certification.LATEST.json"
  587|     payload = json.dumps(rep, indent=2, default=str) + "\n"
  588|     out_json.write_text(payload, encoding="utf-8")
  589|     out_md.write_text(_to_md(rep), encoding="utf-8")
  590|     sha = hashlib.sha256(payload.encode("utf-8")).hexdigest()
  591|     out_ptr.write_text(json.dumps({
  592|         "_doc": ("Stable pointer to the freshest B2A candidate-formula certification. Dated "
  593|                  "artifacts are immutable; resolve via this pointer (verify sha256) or embedded "
  594|                  "generated_at — never by filename date."),
  595|         "path": str(out_json.relative_to(_ROOT)).replace("\\", "/"),
  596|         "generated_at": rep["generated_at"],
  597|         "schema_hash": hashlib.sha256(
  598|             json.dumps(sorted(rep["provenance"].keys())).encode()).hexdigest()[:16],
  599|         "sha256": sha,
  600|         "overall_verdict": rep["certification"]["overall_verdict"],
  601|     }, indent=2) + "\n", encoding="utf-8")
  602|     return out_json, sha

### scripts.analysis.b2a_feature_candidate_certification:_to_md  (scripts/analysis/b2a_feature_candidate_certification.py:536-579)
  536| def _to_md(rep: dict) -> str:
  537|     c = rep["certification"]
  538|     lines = [
  539|         "# B2A — Candidate-Formula Certification (FM-030 / FM-031)",
  540|         "",
  541|         f"_Generated {rep['generated_at']} · method {rep['b2a_cert_version']} · READ-ONLY._",
  542|         "",
  543|         f"**Overall verdict: `{c['overall_verdict']}`**",
  544|         "",
  545|         f"> {rep['authority']}",
  546|         "",
  547|         f"> Scope: {rep['scope_boundary']}",
  548|         "",
  549|         "## Per-feature certification",
  550|         "",
  551|         "| Candidate | Verdict | 3-path | scalar↔vector | NaN/Inf | scale-invariant | PIT |",
  552|         "|---|---|---|---|---|---|---|",
  553|     ]
  554|     for name, f in c["per_feature"].items():
  555|         lines.append(
  556|             f"| `{name}` | **{f['verdict']}** | {f['three_path_agree']} | "
  557|             f"{f['scalar_vector_parity']} | {f['nan_discipline_ok']}/inf={f['inf_count']} | "
  558|             f"{f['scale_invariant']} (err={f['scale_invariance_error']:.2e}) | {f['pit_invariant']} |"
  559|         )
  560|     lines += [
  561|         "",
  562|         f"Corpus arms: {', '.join(rep['corpus_arms'])}.",
  563|         "",
  564|         "Three cross-checked reconstruction paths (A independent raw-OHLC float64 · "
  565|         "B linked `atr_relative*close` · C legacy-column identity `legacy/close`) agree within "
  566|         "float32 tolerance; independent SMA14(TR) == pipeline `atr_14_raw`.",
  567|         "",
  568|         "## Downstream diagnostics — NON-AUTHORITATIVE",
  569|         "",
  570|         "> The block below is DIAGNOSTIC ONLY (authority: none) and is NOT an input to the verdict. "
  571|         "All prior behavioral / decision-impact / economic / cross-instrument evidence for these "
  572|         "formulas is treated as UNKNOWN for certification. Fresh B2B must regenerate it from the "
  573|         "certified candidate semantics.",
  574|     ]
  575|     dd = rep["NON_AUTHORITATIVE_DOWNSTREAM_DIAGNOSTICS"].get("legacy_scale_defect", {})
  576|     for feat, v in dd.items():
  577|         lines.append(f"- legacy `{feat}` scale ratio ×100/×1 ≈ {v['median_ratio_x100_over_x1']:.1f} "
  578|                      f"(the defect FM-030/031 corrects)")
  579|     return "\n".join(lines) + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.b2a_feature_candidate_certification:_run_pipeline  scripts/analysis/b2a_feature_candidate_certification.py:126  `def _run_pipeline(raw: pd.DataFrame) -> pd.DataFrame:`  - Finalized frame (all columns retained) indexed by timestamp.
- scripts.analysis.b2a_feature_candidate_certification:_independent_reconstruction  scripts/analysis/b2a_feature_candidate_certification.py:136  `def _independent_reconstruction(raw: pd.DataFrame) -> pd.DataFrame:`  - Path A: candidate reconstructed from OHLC ALONE, float64, causal/trailing only.
TRIVIAL (omitted, <= 4 lines): _pearson

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2], ?.sha256[2]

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


============================== PACKET D-0017 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0017 (tier D) - root scripts.analysis.bnb_ema_gate_ab:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _candidate_override -> _run_one -> _verdict -> _git_commit
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.bnb_ema_gate_ab:main  (scripts/analysis/bnb_ema_gate_ab.py:121-184)
  121| def main(argv=None) -> int:
  122|     ap = argparse.ArgumentParser(description=__doc__)
  123|     ap.add_argument("--instrument", default="BNBUSDT")
  124|     ap.add_argument("--csv", default=None)
  125|     ap.add_argument("--output", type=Path, default=None)
  126|     ap.add_argument("--output-dir",
  127|                     default=str(_ROOT / "results" / "bnb_ema_gate_ab" / "_runs"))
  128|     args = ap.parse_args(argv)
  129| 
  130|     instrument = args.instrument
  131|     csv_path = args.csv or str(_ROOT / "data" / f"{instrument}_M15.csv")
  132|     if not Path(csv_path).exists():
  133|         safe_print(f"ERROR: data file not found: {csv_path}", file=sys.stderr)
  134|         return 2
  135|     Path(args.output_dir).mkdir(parents=True, exist_ok=True)
  136| 
  137|     baseline_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  138|     override = _candidate_override(baseline_cfg)
  139|     candidate_cfg = ConfigBuilder.from_existing(instrument, baseline_cfg,
  140|                                                 extra_overrides=override)
  141| 
  142|     base = _run_one(baseline_cfg, instrument, csv_path, args.output_dir, "baseline")
  143|     cand = _run_one(candidate_cfg, instrument, csv_path, args.output_dir, "ema_gate_off")
  144|     verdict = _verdict(base, cand)
  145| 
  146|     body = {
  147|         "instrument": instrument,
  148|         "exit_model": baseline_cfg.exit_model,
  149|         "candidate_override": {"conf_weights": list(override["conf_weights"]),
  150|                                "weak_link_weight": override["weak_link_weight"]},
  151|         "baseline_conf_weights": list(baseline_cfg.conf_weights),
  152|         "baseline": base,
  153|         "candidate": cand,
  154|         "verdict": verdict,
  155|         # ready-to-paste governed deployment block for the promotion follow-up
  156|         "promotion_block_crt_engine_instrument_overrides": {
  157|             instrument: {"conf_weights": list(override["conf_weights"]),
  158|                          "weak_link_weight": override["weak_link_weight"]}
  159|         },
  160|     }
  161| 
  162|     out = args.output or (_ROOT / "results" / "analysis" / "bnb_ema_gate_ab.json")
  163|     out.parent.mkdir(parents=True, exist_ok=True)
  164|     out.write_text(json.dumps(body, indent=2, sort_keys=True), encoding="utf-8")
  165|     run_out = out.with_name(out.stem + "_run_manifest.json")
  166|     run_out.write_text(json.dumps({
  167|         "instrument": instrument, "csv": csv_path, "prod_version": PROD_VERSION,
  168|         "generated_at": datetime.now(timezone.utc).isoformat(),
  169|         "git_commit": _git_commit(),
  170|     }, indent=2, sort_keys=True), encoding="utf-8")
  171| 
  172|     safe_print(f"==== BNB EMA-GATE A/B — {instrument} (exit={baseline_cfg.exit_model}) ====")
  173|     safe_print(f"  baseline conf_weights={list(baseline_cfg.conf_weights)} weak_link={baseline_cfg.weak_link_weight}")
  174|     safe_print(f"  candidate conf_weights={list(override['conf_weights'])} weak_link=0.0")
  175|     for tag, r in (("BASELINE", base), ("CANDIDATE", cand)):
  176|         safe_print(f"  {tag:<9} trades={r['approved_trades']:<4} "
  177|                    f"PF={r['profit_factor']:+.3f} exp={r['expectancy_rr']:+.4f} "
  178|                    f"maxDD={r['max_drawdown_pct']*100:.2f}% ret={r['total_return_pct']*100:+.2f}%")
  179|     safe_print(f"  DELTA     exp={verdict['delta_expectancy_rr']:+.4f} "
  180|                f"PF={verdict['delta_profit_factor']:+.4f} trades={verdict['delta_trades']:+d}")
  181|     safe_print(f"  CHECKS: {verdict['checks']}")
  182|     safe_print(f"  CANDIDATE_SUPPORTED (measurement only): {verdict['candidate_supported']}")
  183|     safe_print(f"OUTPUT:bnb_ema_gate_ab:{out.resolve()}")
  184|     return 0

### scripts.analysis.bnb_ema_gate_ab:_candidate_override  (scripts/analysis/bnb_ema_gate_ab.py:49-56)
   49| def _candidate_override(baseline) -> dict:
   50|     """EMA-gate isolation override, derived from the baseline's own conf_weights so it
   51|     works regardless of whether the JSON set them. Removes the momentum weight (index 1)
   52|     and renormalizes the remaining three to sum 1.0; disables the weak-link penalty."""
   53|     w_body, w_mom, w_dist, w_disp = baseline.conf_weights
   54|     rest = w_body + w_dist + w_disp
   55|     cw = (round(w_body / rest, 6), 0.0, round(w_dist / rest, 6), round(w_disp / rest, 6))
   56|     return {"conf_weights": cw, "weak_link_weight": 0.0}

### scripts.analysis.bnb_ema_gate_ab:_run_one  (scripts/analysis/bnb_ema_gate_ab.py:59-79)
   59| def _run_one(crt_cfg, instrument: str, csv_path: str, output_dir: str, label: str) -> dict:
   60|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   61|     cfg.instrument = instrument
   62|     cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
   63|     loader = CandleLoader(csv_path, instrument)
   64|     runner = BacktestRunner(cfg, csv_path=csv_path,
   65|                             overrides={"diagnostic": label, "instrument": instrument})
   66|     m = runner.run(loader.stream(), loader.count(), output_dir)
   67|     fc = m.funnel_counts or {}
   68|     return {  # deterministic only — no timing fields in the comparison body
   69|         "label": label,
   70|         "approved_trades": int(m.approved_trades),
   71|         "win_rate": round(float(m.win_rate), 4),
   72|         "expectancy_rr": round(float(m.avg_rr_net), 4),
   73|         "profit_factor": round(float(m.profit_factor), 4),
   74|         "total_return_pct": round(float(m.total_return_pct), 6),
   75|         "max_drawdown_pct": round(float(m.max_drawdown_pct), 6),
   76|         "return_to_max_dd": round(float(m.return_to_max_dd), 4),
   77|         "funnel": {k: int(fc.get(k, 0)) for k in
   78|                    ("DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION")},
   79|     }

### scripts.analysis.bnb_ema_gate_ab:_verdict  (scripts/analysis/bnb_ema_gate_ab.py:82-109)
   82| def _verdict(base: dict, cand: dict) -> dict:
   83|     """Candidate-vs-baseline deltas + ABSOLUTE profitability floors. 'Beats random' in the
   84|     World-A sense requires positive net expectancy in absolute terms (retention vs a losing
   85|     baseline is degenerate); the formal random-control permutation is the World-A bar,
   86|     referenced not re-fabricated here."""
   87|     d_exp = round(cand["expectancy_rr"] - base["expectancy_rr"], 4)
   88|     d_pf = round(cand["profit_factor"] - base["profit_factor"], 4)
   89|     d_trades = cand["approved_trades"] - base["approved_trades"]
   90|     d_dd = round(cand["max_drawdown_pct"] - base["max_drawdown_pct"], 6)
   91|     checks = {
   92|         "candidate_expectancy_positive": cand["expectancy_rr"] > 0.0,
   93|         "candidate_pf_ge_1": cand["profit_factor"] >= 1.0,
   94|         "candidate_beats_baseline_expectancy": d_exp > 0.0,
   95|         "candidate_not_worse_dd": cand["max_drawdown_pct"] <= base["max_drawdown_pct"],
   96|     }
   97|     return {
   98|         "delta_expectancy_rr": d_exp,
   99|         "delta_profit_factor": d_pf,
  100|         "delta_trades": d_trades,
  101|         "delta_max_drawdown_pct": d_dd,
  102|         "checks": checks,
  103|         "candidate_supported": all(checks.values()),
  104|         "note": ("'candidate_supported' is a measurement signal, NOT a promotion. "
  105|                  "Promotion requires ConfigValidator.validate() APPROVE on a hashed "
  106|                  "candidate config version (separate governed step). World-A baseline: "
  107|                  "BNBUSDT entries are statistically random, net E≈0 before cost / "
  108|                  "negative after."),
  109|     }

### scripts.analysis.bnb_ema_gate_ab:_git_commit  (scripts/analysis/bnb_ema_gate_ab.py:112-118)
  112| def _git_commit() -> str:
  113|     try:
  114|         out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(_ROOT),
  115|                              capture_output=True, text=True, timeout=5)
  116|         return out.stdout.strip() or "unknown"
  117|     except Exception:
  118|         return "unknown"
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.config_builder:ConfigBuilder.from_existing  src/config_layer/config_builder.py:129  `def from_existing(`  - Build a config starting from the router base, then layering in all
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0018 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0018 (tier D) - root scripts.analysis.bnbusdt_trade_anatomy:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _session_from_hour -> write_csv [i] -> aggregate [i] -> _pct -> cluster_morphology
- Called from: scripts.analysis.bnbusdt_trade_anatomy:derive_row, scripts.analysis.bnbusdt_trade_anatomy:main
KNOWN (already recorded - do NOT re-report these):
- F-022: opportunities.jsonl is a DETECTION STREAM, not a trade ledger (its outcome/rr are internally inconsistent)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.bnbusdt_trade_anatomy:_session_from_hour  (scripts/analysis/bnbusdt_trade_anatomy.py:65-74)
   65| def _session_from_hour(h: float) -> str:
   66|     """DERIVED session proxy from UTC hour (clearly not the spine's resolver)."""
   67|     h = int(h) % 24
   68|     if h < 7:
   69|         return "ASIA"
   70|     if h < 13:
   71|         return "LONDON"
   72|     if h < 21:
   73|         return "NEWYORK"
   74|     return "OFF"

### scripts.analysis.bnbusdt_trade_anatomy:write_csv  (scripts/analysis/bnbusdt_trade_anatomy.py:450-465)
  450| def write_csv(rows, out_csv: Path):
  451|     cols = [k for k in rows[0] if k != "_r"]
  452|     out_csv.parent.mkdir(parents=True, exist_ok=True)
  453|     with out_csv.open("w", newline="", encoding="utf-8") as fh:
  454|         w = csv.DictWriter(fh, fieldnames=cols)
  455|         w.writeheader()
  456|         for r in rows:
  457|             w.writerow({k: r[k] for k in cols})
  458|     # optional parquet
  459|     try:
  460|         import pandas as pd
  461|         pd.DataFrame([{k: r[k] for k in cols} for r in rows]).to_parquet(
  462|             out_csv.with_suffix(".parquet"))
  463|         return True
  464|     except Exception:
  465|         return False

### scripts.analysis.bnbusdt_trade_anatomy:aggregate  (scripts/analysis/bnbusdt_trade_anatomy.py:271-411)
  271| def aggregate(rows, spine, spine_cfg, spine_run):
  272|     n = len(rows)
  273|     wins = [r for r in rows if r["win"]]
  274|     losers = [r for r in rows if not r["win"]]
  275|     ts_sorted = sorted(r["timestamp"] for r in rows)
  276|     d0 = datetime.fromisoformat(ts_sorted[0].replace(" ", "T"))
  277|     d1 = datetime.fromisoformat(ts_sorted[-1].replace(" ", "T"))
  278|     span_days = max((d1 - d0).days, 1)
  279| 
  280|     def dist(key):
  281|         out = {}
  282|         for r in rows:
  283|             out[str(r[key])] = out.get(str(r[key]), 0) + 1
  284|         return dict(sorted(out.items()))
  285| 
  286|     # time decay: P(return>0) gross & net
  287|     decay = {}
  288|     for mins in HORIZON_BARS:
  289|         g = [r[f"return_{mins}m_gross"] for r in rows if not math.isnan(r[f"return_{mins}m_gross"])]
  290|         net = [r[f"return_{mins}m_net"] for r in rows if not math.isnan(r[f"return_{mins}m_net"])]
  291|         decay[mins] = {
  292|             "p_positive_gross": round(sum(x > 0 for x in g) / len(g), 4) if g else None,
  293|             "p_positive_net": round(sum(x > 0 for x in net) / len(net), 4) if net else None,
  294|             "n": len(g),
  295|         }
  296| 
  297|     # hold-time fixed-exit expectancy (mean R) gross & net
  298|     hold = {}
  299|     for mins in HORIZON_BARS:
  300|         gr = [r["_r"][mins][0] for r in rows if not math.isnan(r["_r"][mins][0])]
  301|         nr = [r["_r"][mins][1] for r in rows if not math.isnan(r["_r"][mins][1])]
  302|         hold[mins] = {
  303|             "mean_R_gross": round(stats.fmean(gr), 4) if gr else None,
  304|             "mean_R_net": round(stats.fmean(nr), 4) if nr else None,
  305|             "n": len(gr),
  306|         }
  307|     best_net = max((m for m in hold if hold[m]["mean_R_net"] is not None),
  308|                    key=lambda m: hold[m]["mean_R_net"], default=None)
  309| 
  310|     # survival: P(not stopped by bar k)  (stopped = SL_HIT with duration <= k)
  311|     survival = {}
  312|     for k in SURVIVAL_K:
  313|         stopped = sum(1 for r in rows if r["outcome"] == "SL_HIT" and 0 < r["duration_candles"] <= k)
  314|         survival[k] = round(1 - stopped / n, 4)
  315| 
  316|     # peak-timing distribution — TWO never-mixed fields × winners/losers/all, full percentiles.
  317|     def _peak_pcts(subset, key):
  318|         vals = [r[key] for r in subset if r[key] is not None]
  319|         if not vals:
  320|             return {"n": 0}
  321|         return {"n": len(vals), "p10": _pct(vals, 10), "p25": _pct(vals, 25),
  322|                 "p50": round(stats.median(vals), 2), "p75": _pct(vals, 75),
  323|                 "p90": _pct(vals, 90), "mean": round(stats.fmean(vals), 2)}
  324|     peak_timing = {}
  325|     for key in ("bars_to_peak_path", "bars_to_peak_within_trade"):
  326|         peak_timing[key] = {"winners": _peak_pcts(wins, key),
  327|                             "losers": _peak_pcts(losers, key),
  328|                             "all": _peak_pcts(rows, key)}
  329|     peak_timing["peak_window_bars"] = PEAK_HORIZON
  330|     peak_timing["censoring_note"] = (
  331|         "bars_to_peak_path observed over PEAK_HORIZON bars (exit-agnostic); "
  332|         "bars_to_peak_within_trade is bounded by the realized exit (≤ duration_candles).")
  333| 
  334|     # duration vs expectancy buckets (minutes)
  335|     def bucket(durc):
  336|         m = durc * 15
  337|         if m <= 30:
  338|             return "0-30m"
  339|         if m <= 60:
  340|             return "30-60m"
  341|         if m <= 90:
  342|             return "60-90m"
  343|         if m <= 180:
  344|             return "90-180m"
  345|         return "180m+"
  346|     dur_exp = {}
  347|     for b in ["0-30m", "30-60m", "60-90m", "90-180m", "180m+"]:
  348|         sub = [r["rr_achieved"] for r in rows if bucket(r["duration_candles"]) == b]
  349|         dur_exp[b] = {"n": len(sub), "mean_R": round(stats.fmean(sub), 4) if sub else None}
  350| 
  351|     # capture / giveback
  352|     cap = [r["capture_ratio"] for r in rows if not math.isnan(r["capture_ratio"])]
  353|     gb = [r["giveback"] for r in rows if not math.isnan(r["giveback"])]
  354|     cap_w = [r["capture_ratio"] for r in wins if not math.isnan(r["capture_ratio"])]
  355| 
  356|     mfe_px = [r["mfe"] for r in rows]
  357|     mae_px = [r["mae"] for r in rows]
  358|     mfe_r = [r["mfe_r"] for r in rows if r["mfe_r"] is not None]
  359|     mae_r = [r["mae_r"] for r in rows if r["mae_r"] is not None]
  360| 
  361|     summary = {
  362|         "grain": "opportunity (unfiltered detection — NOT tradeable count)",
  363|         "n_opportunities": n,
  364|         "date_range": [ts_sorted[0], ts_sorted[-1]],
  365|         "frequency": {
  366|             "total": n, "span_days": span_days,
  367|             "per_day": round(n / span_days, 3),
  368|             "per_week": round(n / span_days * 7, 2),
  369|             "per_month": round(n / span_days * 30.44, 1),
  370|             "per_year": round(n / span_days * 365.25, 1),
  371|         },
  372|         "splits": {
  373|             "by_year": dist("year"), "by_month": dist("month"),
  374|             "by_weekday": dist("weekday"), "by_hour": dist("hour"),
  375|             "by_session_derived": dist("session_derived"),
  376|             "by_volatility_regime": dist("volatility_regime"),
  377|         },
  378|         "outcome_distribution_governing": dist("outcome"),
  379|         "outcome_distribution_artifact": dist("art_outcome"),
  380|         "artifact_consistency_rate": round(sum(r["art_consistent"] for r in rows) / n, 4),
  381|         "artifact_truth_conflict": (
  382|             "opportunities.jsonl outcome/rr is INTERNALLY INCONSISTENT (SL_HIT rows whose adverse "
  383|             "excursion never reaches the stop). Realized layer is therefore DERIVED via governing "
  384|             "forward_walk(intrabar_fixed); artifact outcome/rr kept only as flagged cross-reference."),
  385|         "win_rate": round(len(wins) / n, 4),
  386|         "mfe_mae": {
  387|             "mfe_price_mean": round(stats.fmean(mfe_px), 5),
  388|             "mae_price_mean": round(stats.fmean(mae_px), 5),
  389|             "mfe_r_median": round(stats.median(mfe_r), 4) if mfe_r else None,
  390|             "mfe_r_p90": _pct(mfe_r, 90), "mae_r_median": round(stats.median(mae_r), 4) if mae_r else None,
  391|         },
  392|         "time_decay_P_positive": decay,
  393|         "survival_P_not_stopped": survival,
  394|         "peak_timing": peak_timing,
  395|         "hold_time_fixed_exit_expectancy_R": hold,
  396|         "best_net_hold_minutes": best_net,
  397|         "duration_vs_expectancy": dur_exp,
  398|         "mfe_capture": {
  399|             "capture_ratio_median_all": round(stats.median(cap), 4) if cap else None,
  400|             "capture_ratio_median_winners": round(stats.median(cap_w), 4) if cap_w else None,
  401|             "giveback_median": round(stats.median(gb), 4) if gb else None,
  402|         },
  403|         "spine_grain": {
  404|             "run": str(spine_run) if spine_run else None,
  405|             "config_version": spine_cfg,
  406|             "n_trades": len(spine),
  407|             "note": "illustrative-only (N too small for clustering)",
  408|         },
  409|     }
  410|     summary["morphology_clusters"] = cluster_morphology(rows)
  411|     return summary

### scripts.analysis.bnbusdt_trade_anatomy:cluster_morphology  (scripts/analysis/bnbusdt_trade_anatomy.py:414-447)
  414| def cluster_morphology(rows):
  415|     """DESCRIPTIVE KMeans (k=4) on standardized features — trade *morphology*, NOT predictive edge."""
  416|     try:
  417|         import numpy as np
  418|         from sklearn.cluster import KMeans
  419|         from sklearn.preprocessing import StandardScaler
  420|     except Exception as e:  # graceful degrade
  421|         return {"status": f"skipped ({type(e).__name__})"}
  422|     X, keep = [], []
  423|     for r in rows:
  424|         vals = [r.get(f"f_{f}") for f in CLUSTER_FEATS]
  425|         if all(v is not None for v in vals):
  426|             X.append([float(v) for v in vals])
  427|             keep.append(r)
  428|     if len(X) < 100:
  429|         return {"status": "insufficient"}
  430|     Xs = StandardScaler().fit_transform(np.asarray(X))
  431|     km = KMeans(n_clusters=4, random_state=0, n_init=10).fit(Xs)
  432|     out = {"status": "ok", "feats": CLUSTER_FEATS, "k": 4,
  433|            "note": "descriptive morphology only — clusters are NOT edges", "clusters": {}}
  434|     for c in range(4):
  435|         members = [keep[i] for i in range(len(keep)) if km.labels_[i] == c]
  436|         if not members:
  437|             continue
  438|         tp = [m["bars_to_peak_path"] for m in members if m["bars_to_peak_path"]]
  439|         out["clusters"][str(c)] = {
  440|             "n": len(members),
  441|             "win_rate": round(sum(m["win"] for m in members) / len(members), 4),
  442|             "mean_R": round(stats.fmean([m["rr_achieved"] for m in members]), 4),
  443|             "median_bars_to_peak_path": round(stats.median(tp), 2) if tp else None,
  444|             "median_duration": round(stats.median([m["duration_candles"] for m in members]), 1),
  445|             "mean_mfe_r": round(stats.fmean([m["mfe_r"] for m in members if m["mfe_r"] is not None]), 4),
  446|         }
  447|     return out
TRIVIAL (omitted, <= 4 lines): _pct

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


============================== PACKET D-0019 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0019 (tier D) - root scripts.analysis.bnbusdt_trade_anatomy:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_candles -> _norm_ts -> pick_spine_run -> load_spine -> _f -> derive_row -> _safe_div
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-022: opportunities.jsonl is a DETECTION STREAM, not a trade ledger (its outcome/rr are internally inconsistent)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.bnbusdt_trade_anatomy:main  (scripts/analysis/bnbusdt_trade_anatomy.py:468-521)
  468| def main():
  469|     ap = argparse.ArgumentParser(description="Trade-anatomy substrate (measure-only, any instrument).")
  470|     ap.add_argument("--instrument", default="BNBUSDT", help="e.g. BNBUSDT, BTCUSDT, ETHUSDT, SOLUSDT")
  471|     ap.add_argument("--opportunities", default=None, help="default derived from --instrument")
  472|     ap.add_argument("--candles", default=None, help="default data/{INSTRUMENT}_M15.csv")
  473|     ap.add_argument("--spine-run", default=None)
  474|     ap.add_argument("--out-dir", default=None, help="default results/research/{instrument-lower}_trade_anatomy")
  475|     args = ap.parse_args()
  476| 
  477|     inst = args.instrument
  478|     # BNB keeps its frozen Phase-1 source for byte-identical reproduction; others use the regen run.
  479|     _OPP_DEFAULTS = {"BNBUSDT": "logs/BNBUSDT/20260530_011521/opportunities.jsonl"}
  480|     opp_path = args.opportunities or _OPP_DEFAULTS.get(
  481|         inst, f"logs/{inst}/anatomy_{inst}_20260613/opportunities.jsonl")
  482|     candles_path = args.candles or f"data/{inst}_M15.csv"
  483|     out_dir_rel = args.out_dir or f"results/research/{inst.lower()}_trade_anatomy"
  484| 
  485|     candles, ts_to_idx, closes = load_candles(ROOT_DIR / candles_path)
  486|     spine_run = pick_spine_run(args.spine_run, inst)
  487|     spine, spine_cfg = load_spine(spine_run)
  488|     print(f"instrument={inst}  candles={len(candles)}  opp={opp_path}  spine_run={spine_run}  spine_trades={len(spine)} cfg={spine_cfg}")
  489| 
  490|     rows, skips = [], {}
  491|     with (ROOT_DIR / opp_path).open(encoding="utf-8") as fh:
  492|         for ln, line in enumerate(fh):
  493|             line = line.strip()
  494|             if not line:
  495|                 continue
  496|             opp = json.loads(line)
  497|             if opp.get("type") == "run_header":
  498|                 continue
  499|             row, status = derive_row(opp, candles, ts_to_idx, closes, spine, inst)
  500|             if row is None:
  501|                 skips[status] = skips.get(status, 0) + 1
  502|                 continue
  503|             rows.append(row)
  504|             if len(rows) % 20000 == 0:
  505|                 print(f"  ... {len(rows)} rows")
  506|     print(f"derived rows={len(rows)}  skips={skips}")
  507| 
  508|     out_dir = ROOT_DIR / out_dir_rel
  509|     out_csv = out_dir / f"trade_dataset_{inst}.csv"
  510|     had_parquet = write_csv(rows, out_csv)
  511|     summary = aggregate(rows, spine, spine_cfg, spine_run)
  512|     summary["skips"] = skips
  513|     summary["parquet_written"] = had_parquet
  514|     # Canonical-substrate freeze: pin the CSV content hash (deterministic across runs).
  515|     sha = hashlib.sha256(out_csv.read_bytes()).hexdigest()
  516|     summary["dataset_sha256"] = sha
  517|     summary["dataset_rows"] = len(rows)
  518|     (out_dir / "anatomy_summary.json").write_text(json.dumps(summary, indent=2, default=str),
  519|                                                   encoding="utf-8")
  520|     print(f"wrote {out_csv}  (parquet={had_parquet})  sha256={sha}")
  521|     print(json.dumps(summary, indent=2, default=str))

### scripts.analysis.bnbusdt_trade_anatomy:load_candles  (scripts/analysis/bnbusdt_trade_anatomy.py:87-114)
   87| def load_candles(csv_path: Path):
   88|     """Return (candles list with .index, ts→index dict, close-by-index list)."""
   89|     # No instrument argument on this function. Symbol is the filename stem
   90|     # before the first "_" (BNBUSDT_M15.csv -> BNBUSDT, XAUUSD_M15.csv -> XAUUSD).
   91|     instrument = Path(csv_path).stem.split("_", 1)[0]
   92|     from data_ingestion.corpus_gate import admit_corpus
   93|     adm = admit_corpus(csv_path, instrument, write_report=False)
   94|     csv_path = Path(adm.filepath)
   95|     candles, ts_to_idx, closes = [], {}, []
   96|     # Same census constraint as rr_l3_label_generation._load_candles: the
   97|     # DictReader call is gated only when its argument opens adm.filepath.
   98|     _fh = None
   99|     try:
  100|         for i, row in enumerate(csv.DictReader(_fh := open(adm.filepath, encoding="utf-8"))):
  101|             ts = _norm_ts(row["timestamp"])
  102|             c = Candle(
  103|                 timestamp=datetime.fromisoformat(ts.replace(" ", "T")),
  104|                 open=float(row["open"]), high=float(row["high"]),
  105|                 low=float(row["low"]), close=float(row["close"]),
  106|                 volume=float(row.get("volume", 0) or 0), index=i,
  107|             )
  108|             candles.append(c)
  109|             ts_to_idx[ts] = i
  110|             closes.append(c.close)
  111|     finally:
  112|         if _fh is not None:
  113|             _fh.close()
  114|     return candles, ts_to_idx, closes

### scripts.analysis.bnbusdt_trade_anatomy:pick_spine_run  (scripts/analysis/bnbusdt_trade_anatomy.py:142-152)
  142| def pick_spine_run(explicit: str | None, inst: str = "BNBUSDT") -> Path | None:
  143|     if explicit:
  144|         return Path(explicit)
  145|     pats = [f"results/research/{inst.lower()}_authoritative/run_*_{inst}/{inst}_trades.csv",
  146|             f"results/_s0_baseline/_run/run_*_{inst}/{inst}_trades.csv",
  147|             f"results/{inst}/run_*_{inst}/{inst}_trades.csv"]
  148|     for pat in pats:
  149|         hits = sorted(glob.glob(str(ROOT_DIR / pat)))
  150|         if hits:
  151|             return Path(hits[-1])
  152|     return None

### scripts.analysis.bnbusdt_trade_anatomy:load_spine  (scripts/analysis/bnbusdt_trade_anatomy.py:117-132)
  117| def load_spine(run_csv: Path):
  118|     """Governed-spine trades keyed by normalized opened_at (low-N, illustrative-only join)."""
  119|     spine = {}
  120|     cfg = ""
  121|     if not run_csv or not run_csv.exists():
  122|         return spine, cfg
  123|     with run_csv.open(encoding="utf-8") as fh:
  124|         for r in csv.DictReader(fh):
  125|             cfg = r.get("config_version", cfg)
  126|             spine[_norm_ts(r["opened_at"])] = {
  127|                 "bitnet_score": _f(r.get("bitnet_score_at_entry")),
  128|                 "pnl_rr_net": _f(r.get("pnl_rr_net")),
  129|                 "cost_pips": (_f(r.get("slippage_pips")) or 0) + (_f(r.get("spread_pips")) or 0),
  130|                 "exit_reason": r.get("exit_reason", ""),
  131|             }
  132|     return spine, cfg

### scripts.analysis.bnbusdt_trade_anatomy:derive_row  (scripts/analysis/bnbusdt_trade_anatomy.py:156-267)
  156| def derive_row(opp, candles, ts_to_idx, closes, spine, inst="BNBUSDT"):
  157|     ts = _norm_ts(opp["timestamp"])
  158|     idx = ts_to_idx.get(ts)
  159|     if idx is None:
  160|         return None, "no_candle"
  161|     direction = opp["direction"].lower()
  162|     entry = float(opp["entry"])
  163|     sl = float(opp["sl"])
  164|     tp = float(opp.get("tp", entry))
  165|     risk = abs(entry - sl)
  166|     if risk <= 0:
  167|         return None, "zero_risk"
  168|     feats = opp.get("features", {})
  169| 
  170|     # RECOVERED artifact fields (UNRELIABLE: outcome/rr internally inconsistent — kept for x-ref only)
  171|     art_rr = _f(opp.get("rr_achieved")) or 0.0
  172|     art_mfe = _f(opp.get("mfe")) or 0.0
  173|     art_mae = _f(opp.get("mae")) or 0.0
  174|     art_outcome = opp.get("outcome", "")
  175|     art_dur = int(opp.get("duration_candles") or 0)
  176|     # consistency flag: an SL_HIT must have adverse excursion reaching the stop (mae <= -risk)
  177|     art_consistent = not (art_outcome == "SL_HIT" and art_mae > -risk)
  178| 
  179|     # DERIVED — fixed-horizon close returns (price-fraction), gross + net
  180|     rets = {}
  181|     rets_R = {}
  182|     n = len(closes)
  183|     for mins, k in HORIZON_BARS.items():
  184|         j = idx + k
  185|         if j < n:
  186|             cf = closes[j]
  187|             move = (cf - entry) if direction == "long" else (entry - cf)
  188|             rets[mins] = (move / entry, move / entry - COST_RT)      # (gross, net) fraction
  189|             rets_R[mins] = (move / risk, move / risk - COST_RT * entry / risk)  # R gross/net
  190|         else:
  191|             rets[mins] = (float("nan"), float("nan"))
  192|             rets_R[mins] = (float("nan"), float("nan"))
  193| 
  194|     # DERIVED — GOVERNING realized exit (REUSE forward_walk, intrabar_fixed) — the trusted layer.
  195|     # One 96-bar slice feeds everything; forward_walk/horizon_excursion internally cap at MAX_FORWARD
  196|     # (=40), so the realized layer stays byte-identical while peak-timing observes the full 96 bars.
  197|     future = candles[idx + 1: idx + 1 + PEAK_HORIZON]
  198|     sig = Signal(instrument=inst, timestamp=candles[idx].timestamp, entry_index=idx,
  199|                  direction=direction, entry=entry, sl_atr_mult=1.0,
  200|                  tp_atr_mult=abs(tp - entry) / risk, atr=risk)
  201|     if not future:
  202|         return None, "no_future"
  203|     fw = forward_walk(sig, future, max_forward=MAX_FORWARD, exit_model="intrabar_fixed")
  204|     rr = fw.rr_achieved            # governing realized R
  205|     mfe = fw.mfe                   # governing max favorable excursion (price units)
  206|     mae = fw.mae
  207|     outcome = fw.outcome           # TP_HIT | SL_HIT | TIMEOUT (consistent with geometry)
  208|     dur = fw.duration_candles
  209|     # DERIVED — exit-agnostic R excursion (REUSE primitive, 40-bar cap, unchanged)
  210|     hx = horizon_excursion(sig, future, max_forward=MAX_FORWARD)
  211|     # DERIVED — TWO distinct, never-mixed peak fields (per user):
  212|     #   bars_to_peak_path        = favorable peak over the full PEAK_HORIZON (exit-agnostic; de-censored)
  213|     #   bars_to_peak_within_trade = favorable peak bounded by the realized exit (≤ dur)
  214|     t_peak_path, t_bottom_path, best_fav, worst_adv = None, None, 0.0, 0.0
  215|     t_peak_within, best_fav_within = None, 0.0
  216|     for i, b in enumerate(future):
  217|         fav = (b.high - entry) if direction == "long" else (entry - b.low)
  218|         adv = (b.low - entry) if direction == "long" else (entry - b.high)
  219|         if fav > best_fav:
  220|             best_fav, t_peak_path = fav, i + 1
  221|         if adv < worst_adv:
  222|             worst_adv, t_bottom_path = adv, i + 1
  223|         if i < dur and fav > best_fav_within:        # within the realized trade life only
  224|             best_fav_within, t_peak_within = fav, i + 1
  225| 
  226|     # DERIVED combine — capture / giveback (governing realized vs governing MFE)
  227|     realized_px = rr * risk
  228|     capture = _safe_div(realized_px, mfe) if mfe > 0 else float("nan")
  229|     giveback = _safe_div(mfe - realized_px, mfe) if mfe > 0 else float("nan")
  230| 
  231|     dt = candles[idx].timestamp
  232|     row = {
  233|         "timestamp": ts, "entry_index": idx, "direction": direction,
  234|         "entry": entry, "sl": sl, "tp": tp, "risk_distance": risk,
  235|         "outcome": outcome, "win": int(rr > 0), "rr_achieved": rr, "duration_candles": dur,
  236|         "mfe": mfe, "mae": mae,
  237|         "art_outcome": art_outcome, "art_rr": art_rr, "art_mfe": art_mfe, "art_mae": art_mae,
  238|         "art_consistent": int(art_consistent),
  239|         "mfe_r": hx.get("mfe_r"), "mae_r": hx.get("mae_r"),
  240|         "reached_0_5r": int(bool(hx.get("reached_0_5r"))),
  241|         "reached_1r": int(bool(hx.get("reached_1r"))),
  242|         "reached_2r": int(bool(hx.get("reached_2r"))),
  243|         "favorable_first": int(bool(hx.get("favorable_first"))),
  244|         "bars_to_first_1r": hx.get("bars_to_first_1r"),
  245|         "bars_to_peak_path": t_peak_path, "bars_to_peak_within_trade": t_peak_within,
  246|         "time_to_bottom_path": t_bottom_path,
  247|         "capture_ratio": capture, "giveback": giveback,
  248|         "year": dt.year, "month": dt.month, "weekday": dt.weekday(),
  249|         "hour": int(feats.get("hour_of_day", dt.hour)),
  250|         "session_derived": _session_from_hour(feats.get("hour_of_day", dt.hour)),
  251|         "session_code": feats.get("session"),
  252|         "volatility_regime": feats.get("volatility_regime"),
  253|         "trend_bias": feats.get("trend_bias"),
  254|     }
  255|     for mins in HORIZON_BARS:
  256|         row[f"return_{mins}m_gross"] = rets[mins][0]
  257|         row[f"return_{mins}m_net"] = rets[mins][1]
  258|     for f in THE_38:
  259|         row[f"f_{f}"] = feats.get(f)
  260|     # internal-only R returns for hold-time expectancy aggregation
  261|     row["_r"] = {m: rets_R[m] for m in HORIZON_BARS}
  262| 
  263|     sp = spine.get(ts)
  264|     row["bitnet_score"] = sp["bitnet_score"] if sp else None
  265|     row["spine_pnl_rr_net"] = sp["pnl_rr_net"] if sp else None
  266|     row["spine_cost_pips"] = sp["cost_pips"] if sp else None
  267|     return row, "ok"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.bnbusdt_trade_anatomy:write_csv  scripts/analysis/bnbusdt_trade_anatomy.py:450  `def write_csv(rows, out_csv: Path):`
- scripts.analysis.bnbusdt_trade_anatomy:aggregate  scripts/analysis/bnbusdt_trade_anatomy.py:271  `def aggregate(rows, spine, spine_cfg, spine_run):`
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
- scripts.analysis.bnbusdt_trade_anatomy:_session_from_hour  scripts/analysis/bnbusdt_trade_anatomy.py:65  `def _session_from_hour(h: float) -> str:`  - DERIVED session proxy from UTC hour (clearly not the spine's resolver).
TRIVIAL (omitted, <= 4 lines): _norm_ts, _f, _safe_div

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], config_layer.crt_engine_v2.Candle, research.contracts.Signal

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


============================== PACKET D-0021 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0021 (tier D) - root scripts.analysis.build_decision_atlas:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_bar_structure -> cross_checks -> _runs_of -> build -> classify_reason -> write_parquet
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_decision_atlas:main  (scripts/analysis/build_decision_atlas.py:394-485)
  394| def main() -> int:
  395|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  396|     d = "logs/dual_construction_v2_envelope_safe"
  397|     ap.add_argument("--stream", default=f"{d}/XAUUSD_crt_construction.jsonl")
  398|     ap.add_argument("--bar-structure", default=f"{d}/XAUUSD_bar_structure.jsonl")
  399|     ap.add_argument("--csv", default="data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv")
  400|     ap.add_argument("--out", default="results/decision_atlas")
  401|     ap.add_argument("--other-corpus", action="store_true",
  402|                     help=("Pointed at a corpus OTHER than the 2,300-bar calibration window, so "
  403|                           "the window-specific pins (transitions_total=203, etc.) are expected "
  404|                           "to differ and are reported rather than enforced. STRUCTURAL "
  405|                           "invariants (occupancy==transitions, join integrity, row-count "
  406|                           "parity) are enforced regardless -- this flag can never waive them."))
  407|     args = ap.parse_args()
  408| 
  409|     corpus = load_corpus(ROOT / args.csv)
  410|     live = load_live_rows(ROOT / args.stream)
  411|     bstruct = load_bar_structure(ROOT / args.bar_structure)
  412|     joined, integrity = join_and_verify(live, corpus)
  413|     if integrity["ohlc_mismatches"] or integrity["unmatched"]:
  414|         print(f"FATAL: join integrity failed: {integrity}")
  415|         return 1
  416| 
  417|     eng_states = [str(r.get("engine.crt_state")) for r in live]
  418|     cc = cross_checks(live, bstruct, joined, integrity, eng_states)
  419|     label = ("window-calibration pins expected to differ (--other-corpus)" if args.other_corpus
  420|              else "pinned against three prior independent measurements")
  421|     print(f"=== cross-checks ({label}) ===")
  422|     for k, v in cc["checks"].items():
  423|         print(f"  {'OK ' if v['ok'] else 'FAIL'} {k:32s} got={v['got']:<6} want={v['want']}")
  424|     print(f"  {'OK ' if cc['resolver_expansion_subset_of_engine'] else 'FAIL'} "
  425|           f"{'resolver_exp_subset_of_engine':32s} {cc['resolver_expansion_subset_of_engine']}")
  426|     if cc["invariant_failures"]:
  427|         print(f"\nFATAL: {len(cc['invariant_failures'])} STRUCTURAL invariant(s) failed -> the "
  428|               "builder is wrong, not the data. Never waivable by --other-corpus. Nothing written.")
  429|         return 1
  430|     if cc["window_pin_failures"] and not args.other_corpus:
  431|         print(f"\nFATAL: {len(cc['window_pin_failures'])} window-calibration pin(s) failed on "
  432|               "what should be the SAME 2,300-bar window -> a real regression, not an expected "
  433|               "corpus difference. Pass --other-corpus only when deliberately pointing elsewhere. "
  434|               "Nothing written.")
  435|         return 1
  436|     if cc["window_pin_failures"] and args.other_corpus:
  437|         print(f"\n{len(cc['window_pin_failures'])} window-calibration pin(s) differ, as expected "
  438|               "on a different corpus (reported above, not enforced). Proceeding.")
  439| 
  440|     tables = build(live, bstruct, joined, corpus)
  441|     written = write_parquet(tables, ROOT / args.out)
  442| 
  443|     print("\n=== tables ===")
  444|     for name, rows in tables.items():
  445|         print(f"  {name:22s} {len(rows):6d} rows -> {written[name]}")
  446| 
  447|     dec = tables["transition_decision"]
  448|     print("\n=== decision mix ===")
  449|     by_class: dict[str, int] = {}
  450|     for x in dec:
  451|         by_class[x["decision_class"]] = by_class.get(x["decision_class"], 0) + 1
  452|     print(f"  by class      : {by_class}")
  453|     print(f"  self-transitions: {sum(1 for x in dec if x['is_self_transition'])}")
  454|     print(f"  directional     : {sum(1 for x in dec if x['direction'])} "
  455|           f"/ {len(dec)}  (the rest are terminations into the neutral RANGE state)")
  456|     eps = tables["episode"]
  457|     # NOT `sum(not is_self_transition)` -- that counts non-self HOPS (5269-1089=4180 on the
  458|     # full corpus), which overcounts by exactly the multi-hop discrepancy fixed above (67
  459|     # multi-hop bars contribute 2 hops each but only 0 or 1 occupancy change). Episodes are
  460|     # bar-run boundaries, so report the per-BAR count that actually produced them.
  461|     n_bar_changes = sum(1 for r in live if r.get("engine_state_before") != r.get("engine_state_after"))
  462|     print(f"  episodes        : {len(eps)}  (= {n_bar_changes} bar-level state changes + 1 initial)")
  463| 
  464|     meta = {
  465|         "generated_utc": datetime.now().astimezone().isoformat(),
  466|         "claim_class": "DESCRIPTIVE_ONLY",
  467|         "economic_claims_allowed": False,
  468|         "authority": "none",
  469|         "window": args.csv,
  470|         "streams": {"envelope": args.stream, "bar_structure": args.bar_structure},
  471|         "cross_checks": cc["checks"],
  472|         "row_counts": {k: len(v) for k, v in tables.items()},
  473|         "note": (
  474|             "Grain is the TRANSITION DECISION. Dwell bars are not observations: filter "
  475|             "bars_since_entry=0 or group by episode_id. ~99 of 199 decisions are HTF-clock "
  476|             "resets (decision_class=CLOCK) and 38 are self-transitions that do not open an "
  477|             "episode. fav/adv are NULL wherever no side is declared."
  478|         ),
  479|     }
  480|     (ROOT / args.out / "atlas_manifest.json").write_text(
  481|         json.dumps(meta, indent=2), encoding="utf-8")
  482|     assert_no_claim_keys(meta)
  483|     print(f"\nmanifest: {ROOT / args.out / 'atlas_manifest.json'}")
  484|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  485|     return 0

### scripts.analysis.build_decision_atlas:load_bar_structure  (scripts/analysis/build_decision_atlas.py:131-138)
  131| def load_bar_structure(path: Path) -> dict[int, dict]:
  132|     out: dict[int, dict] = {}
  133|     with path.open(encoding="utf-8") as fh:
  134|         for line in fh:
  135|             rec = json.loads(line)
  136|             if rec.get("phase") != "WARMUP":
  137|                 out[int(rec["bar_index"])] = rec
  138|     return out

### scripts.analysis.build_decision_atlas:cross_checks  (scripts/analysis/build_decision_atlas.py:141-236)
  141| def cross_checks(live: list[dict], bstruct: dict[int, dict], joined: list[dict],
  142|                  integrity: dict, eng_states: list[str]) -> dict:
  143|     """Already-measured invariants. If the builder disagrees, the BUILDER is wrong -- abort.
  144| 
  145|     These are not tests of the market; they are tests that this script reproduces numbers three
  146|     prior measurements already established by independent routes.
  147|     """
  148|     hops = [(i, t) for i, r in enumerate(live) for t in (r.get("engine.transitions") or [])]
  149|     n_hops = len(hops)
  150|     n_self = sum(1 for _, t in hops if t["from"] == t["to"])
  151|     # NOT n_hops - n_self. That equated "count of non-self HOPS" with "count of bars whose
  152|     # occupancy actually changed" -- true only when every bar carries at most one hop. On the
  153|     # calibration window (multi_hop_bars=0) the two coincide; on the full corpus (67 multi-hop
  154|     # bars, all exactly 2 hops) they diverge by exactly 22: 7 round-trip bars (e.g. a gap-reset
  155|     # SWEEP->RANGE immediately followed by a fresh RANGE->SWEEP the same bar) each contribute 2
  156|     # non-self hops but 0 occupancy change, and 60 net-change multi-hop bars (e.g. the
  157|     # SHADOW_PENDING->SWEEP->EXPANSION shadow-resume path) each contribute 2 non-self hops for
  158|     # 1 occupancy change. The correct comparison is per BAR (before != after), not per hop --
  159|     # verified: engine_state_before(i) == engine_state_after(i-1) on all 47,196 bar boundaries
  160|     # of the full corpus, so this is mathematically the same quantity the occupancy-run scan
  161|     # computes, just derived from the emitted before/after fields instead of adjacent states.
  162|     n_change = sum(1 for r in live if r.get("engine_state_before") != r.get("engine_state_after"))
  163|     multi = sum(1 for r in live if len(r.get("engine.transitions") or []) > 1)
  164|     changed_flag = sum(1 for b in bstruct.values() if b.get("crt_state_changed") is True)
  165| 
  166|     actions: dict[str, int] = {}
  167|     for b in bstruct.values():
  168|         a = str(b.get("crt_action"))
  169|         actions[a] = actions.get(a, 0) + 1
  170| 
  171|     eng_exp_runs = [r for r in _runs_of(eng_states) if r[2] == "EXPANSION"]
  172|     res_states = [str(r.get("ontology_state")) for r in live]
  173|     res_exp_runs = [r for r in _runs_of(res_states) if r[2] == "EXPANSION"]
  174|     eng_exp_idx = {i for a, b, _ in eng_exp_runs for i in range(a, b + 1)}
  175|     res_exp_idx = {i for a, b, _ in res_exp_runs for i in range(a, b + 1)}
  176| 
  177|     # THE INVARIANT THAT CAUGHT THE CAPTURE BUG. Every change in engine-state occupancy must be
  178|     # explained by a recorded non-self transition. It first read 162 vs 161: the G4 gap reset in
  179|     # backtest_v2 calls reset_to_range BEFORE the trace marked the transition log, so weekend
  180|     # gap resets were appended outside the capture window and vanished from engine.transitions.
  181|     # Keep this pinned -- an atlas built on a stream that under-reports decisions is worse than
  182|     # no atlas, and the shortfall is invisible in every other count.
  183|     occ_changes = sum(1 for i in range(1, len(eng_states)) if eng_states[i] != eng_states[i - 1])
  184| 
  185|     # PIN VALUES CORRECTED after the gap-capture fix. The earlier pins (199 / 161 / 38) were
  186|     # measured against a trace that marked the transition log AFTER backtest_v2's G4 gap reset
  187|     # and therefore never saw gap-driven resets. Fixing the mark recovered 4 transitions:
  188|     # 1 real state change (a weekend-gap SWEEP->RANGE) and 3 self-transitions (gap resets that
  189|     # fired while already in RANGE). The counts below are the post-fix truth.
  190|     # STRUCTURAL INVARIANTS -- must hold on ANY corpus, never skippable. These test the
  191|     # BUILDER's own correctness (capture completeness, join fidelity, row-count parity), not a
  192|     # fact about this particular window. `occupancy_changes_equal_transitions` is the one that
  193|     # caught the gap-capture bug; disabling it on a new corpus would re-open exactly that class
  194|     # of silent under-reporting.
  195|     invariants = {
  196|         "occupancy_changes_equal_transitions": (occ_changes, n_change),
  197|         "join_unmatched": (integrity["unmatched"], 0),
  198|         "join_ohlc_mismatches": (integrity["ohlc_mismatches"], 0),
  199|         "envelope_rows_equal_bar_structure_rows": (len(live), len(bstruct)),
  200|     }
  201| 
  202|     # WINDOW-CALIBRATION PINS -- true of the 2,300-bar XAUUSD window this builder was verified
  203|     # against, and expected to legitimately differ on any other corpus (more bars -> more of
  204|     # everything). Reported always; enforced only when `window_pins_expected` is True (the
  205|     # caller's way of saying "this IS that calibration window"), so a genuine regression on the
  206|     # SAME corpus still aborts, but pointing at a bigger corpus does not trip a false alarm.
  207|     window_pins = {
  208|         "transitions_total": (n_hops, 203),
  209|         "multi_hop_bars": (multi, 0),
  210|         "state_changes": (n_change, 162),
  211|         "self_transitions": (n_self, 41),
  212|         # NOT a target -- a pinned OBSERVATION about the sibling stream. bar_structure derives
  213|         # `crt_state_changed` from crt_state_before/after, which are read after the same gap
  214|         # reset, so it under-reports by the same 1 gap-driven change (161 vs 162 occupancy
  215|         # changes). Pre-existing in that module; recorded here, deliberately not fixed.
  216|         "crt_state_changed_flag_known_undercount": (changed_flag, 161),
  217|         "action_sweep_detected": (actions.get("SWEEP_DETECTED", 0), 72),
  218|         "action_displacement_confirmed": (actions.get("DISPLACEMENT_CONFIRMED", 0), 13),
  219|         "action_expansion_confirmed": (actions.get("EXPANSION_CONFIRMED", 0), 4),
  220|         "action_retest_confirmed": (actions.get("RETEST_CONFIRMED", 0), 2),
  221|         "envelope_live_rows": (len(live), 2222),
  222|         "bar_structure_rows": (len(bstruct), 2222),
  223|         "engine_expansion_episodes": (len(eng_exp_runs), 4),
  224|         "resolver_expansion_episodes": (len(res_exp_runs), 1),
  225|     }
  226|     checks = {**invariants, **window_pins}
  227|     invariant_failures = {k: v for k, v in invariants.items() if v[0] != v[1]}
  228|     window_pin_failures = {k: v for k, v in window_pins.items() if v[0] != v[1]}
  229|     failures = {**invariant_failures, **window_pin_failures}
  230|     return {
  231|         "checks": {k: {"got": g, "want": w, "ok": g == w} for k, (g, w) in checks.items()},
  232|         "resolver_expansion_subset_of_engine": res_exp_idx <= eng_exp_idx,
  233|         "invariant_failures": invariant_failures,
  234|         "window_pin_failures": window_pin_failures,
  235|         "failures": failures,
  236|     }

### scripts.analysis.build_decision_atlas:_runs_of  (scripts/analysis/build_decision_atlas.py:117-128)
  117| def _runs_of(values: list[str]) -> list[tuple[int, int, str]]:
  118|     """Maximal contiguous [start, end, value] runs. Self-transitions do not break a run."""
  119|     out: list[tuple[int, int, str]] = []
  120|     if not values:
  121|         return out
  122|     start, cur = 0, values[0]
  123|     for i in range(1, len(values)):
  124|         if values[i] != cur:
  125|             out.append((start, i - 1, cur))
  126|             start, cur = i, values[i]
  127|     out.append((start, len(values) - 1, cur))
  128|     return out

### scripts.analysis.build_decision_atlas:build  (scripts/analysis/build_decision_atlas.py:239-377)
  239| def build(live: list[dict], bstruct: dict[int, dict], joined: list[dict],
  240|           corpus: list[dict]) -> dict[str, list[dict]]:
  241|     eng_states = [str(r.get("engine.crt_state")) for r in live]
  242|     runs = _runs_of(eng_states)
  243| 
  244|     # ── episodes: occupancy runs. Self-transitions do NOT open one. ──────────────────────
  245|     pos_to_episode: dict[int, str] = {}
  246|     episodes: list[dict] = []
  247|     for k, (a, b, state) in enumerate(runs):
  248|         eid = f"EP{k:04d}"
  249|         for i in range(a, b + 1):
  250|             pos_to_episode[i] = eid
  251|         seg_bars = [joined[i]["bar"] for i in range(a, b + 1)]
  252|         atr0 = (live[a].get("engine.live_context") or {}).get("live_atr")
  253|         move = seg_bars[-1]["close"] - seg_bars[0]["open"]
  254|         res_hits = [i for i in range(a, b + 1) if live[i].get("ontology_state") == state]
  255|         episodes.append({
  256|             "episode_id": eid,
  257|             "state": state,
  258|             "entry_pos": a,
  259|             "entry_ts": live[a]["timestamp"],
  260|             "exit_ts": live[b]["timestamp"],
  261|             "bars": b - a + 1,
  262|             "direction": (bstruct.get(live[a]["bar_index"]) or {}).get("crt_direction"),
  263|             "net_move": round(move, 4),
  264|             "net_atr": round(move / atr0, 4) if atr0 else None,
  265|             "right_censored": b == len(live) - 1,
  266|             "is_initial": a == 0,
  267|             "resolver_agree_bars": len(res_hits),
  268|             "resolver_first_agree_ts": live[min(res_hits)]["timestamp"] if res_hits else None,
  269|             "resolver_lag_bars": (min(res_hits) - a) if res_hits else None,
  270|         })
  271| 
  272|     # ── decisions ────────────────────────────────────────────────────────────────────────
  273|     decisions: list[dict] = []
  274|     prior_pos: Optional[int] = None
  275|     for pos, r in enumerate(live):
  276|         for ordinal, t in enumerate(r.get("engine.transitions") or []):
  277|             b = bstruct.get(r["bar_index"]) or {}
  278|             fam, klass = classify_reason(str(t.get("reason", "")))
  279|             direction = b.get("crt_direction")
  280|             if direction in ("NONE", "", None):
  281|                 direction = None
  282|             decisions.append({
  283|                 "decision_id": f"{r['run_id']}:{r['bar_index']}:{ordinal}",
  284|                 "run_id": r["run_id"],
  285|                 "ts": r["timestamp"],
  286|                 "bar_index": int(r["bar_index"]),
  287|                 "pos": pos,
  288|                 "from_state": t["from"],
  289|                 "to_state": t["to"],
  290|                 "reason_raw": str(t.get("reason", "")),
  291|                 "reason_family": fam,
  292|                 "decision_class": klass,
  293|                 "is_self_transition": t["from"] == t["to"],
  294|                 "direction": direction,
  295|                 "direction_source": "bar_structure.crt_direction" if direction else "unavailable",
  296|                 "episode_id": pos_to_episode.get(pos),
  297|                 "opens_episode": pos_to_episode.get(pos) != pos_to_episode.get(pos - 1)
  298|                                  if pos > 0 else False,
  299|                 "bars_to_prior_decision": (pos - prior_pos) if prior_pos is not None else None,
  300|                 # context, joined not recomputed
  301|                 "parent_crt_state": b.get("parent_crt_state"),
  302|                 "parent_bias": b.get("parent_bias"),
  303|                 "objective_status": b.get("objective_status"),
  304|                 "htf_state": b.get("htf_state"),
  305|                 "htf_candle_id": b.get("htf_candle_id"),
  306|                 "resolver_state": r.get("ontology_state"),
  307|                 "resolver_site": r.get("resolver.projected_site"),
  308|                 "agree": r.get("agree"),
  309|                 # Pass-through only, never recomputed. crt_construction_trace.py:51 emits
  310|                 # this "so a reader cannot mistake that feature-conditioned diagnostic for
  311|                 # a verdict on engine truth" -- dropping it here was the defect (F-069's
  312|                 # re-measurement showed both constructions moved; agree_scope is the field
  313|                 # that says which construction basis `agree` was computed under).
  314|                 "agree_scope": r.get("agree_scope"),
  315|             })
  316|             prior_pos = pos
  317| 
  318|     # ── excursions: one row per decision per horizon ─────────────────────────────────────
  319|     excursions: list[dict] = []
  320|     for d in decisions:
  321|         atr = (live[d["pos"]].get("engine.live_context") or {}).get("live_atr")
  322|         ci = joined[d["pos"]]["bar"]["index"]
  323|         for H in HORIZONS:
  324|             ex = excursion(corpus, ci, float(atr), H) if atr else None
  325|             row = {
  326|                 "decision_id": d["decision_id"], "horizon": H,
  327|                 "truncated": ex is None,
  328|                 "up_exc": None, "down_exc": None, "reach": None, "spans_gap": None,
  329|                 "fav_exc": None, "adv_exc": None, "fav_minus_adv": None,
  330|             }
  331|             if ex:
  332|                 up, dn = ex["up"], ex["down"]
  333|                 row.update({
  334|                     "up_exc": round(up, 4), "down_exc": round(dn, 4),
  335|                     "reach": round(max(up, dn), 4), "spans_gap": ex["spans_gap"],
  336|                 })
  337|                 # NULL unless a side is declared. Never default to the up-side: for a
  338|                 # termination into RANGE there is nothing for "favourable" to mean.
  339|                 if d["direction"] in ("LONG", "SHORT"):
  340|                     fav, adv = (up, dn) if d["direction"] == "LONG" else (dn, up)
  341|                     row.update({"fav_exc": round(fav, 4), "adv_exc": round(adv, 4),
  342|                                 "fav_minus_adv": round(fav - adv, 4)})
  343|             excursions.append(row)
  344| 
  345|     # ── envelope bars (the dwell grain) ──────────────────────────────────────────────────
  346|     bars: list[dict] = []
  347|     ep_entry = {e["episode_id"]: e["entry_pos"] for e in episodes}
  348|     for pos, r in enumerate(live):
  349|         b = bstruct.get(r["bar_index"]) or {}
  350|         j = joined[pos]["bar"]
  351|         eid = pos_to_episode.get(pos)
  352|         bars.append({
  353|             "run_id": r["run_id"], "ts": r["timestamp"], "bar_index": int(r["bar_index"]),
  354|             "engine_state": r.get("engine.crt_state"),
  355|             "resolver_state": r.get("ontology_state"),
  356|             "agree": r.get("agree"),
  357|             # Pass-through only -- see the transition_decision table above for why.
  358|             "agree_scope": r.get("agree_scope"),
  359|             "projected_site": r.get("resolver.projected_site"),
  360|             "live_atr": (r.get("engine.live_context") or {}).get("live_atr"),
  361|             "open": j["open"], "high": j["high"], "low": j["low"], "close": j["close"],
  362|             "episode_id": eid,
  363|             "bars_since_entry": pos - ep_entry[eid],
  364|             "crt_direction": b.get("crt_direction"),
  365|             "parent_crt_state": b.get("parent_crt_state"),
  366|             "parent_bias": b.get("parent_bias"),
  367|             "objective_status": b.get("objective_status"),
  368|             "htf_state": b.get("htf_state"),
  369|             "htf_candle_id": b.get("htf_candle_id"),
  370|         })
  371| 
  372|     for e in episodes:
  373|         e.pop("entry_pos", None)
  374|     for d in decisions:
  375|         d.pop("pos", None)
  376|     return {"transition_decision": decisions, "episode": episodes,
  377|             "envelope_bar": bars, "excursion": excursions}

### scripts.analysis.build_decision_atlas:classify_reason  (scripts/analysis/build_decision_atlas.py:100-114)
  100| def classify_reason(reason: str) -> tuple[str, str]:
  101|     """(reason_family, decision_class) from the engine's free-text reason.
  102| 
  103|     The reason strings embed live prices and indices, so they are matched on stable SUBSTRINGS
  104|     and never pinned as literals. An unmatched reason becomes `unclassified` rather than being
  105|     forced into a family -- a silently mis-filed decision is worse than a visible unknown.
  106|     """
  107|     r = (reason or "").lower()
  108|     for needle, family, klass in _REASON_FAMILIES:
  109|         if needle.lower() in r:
  110|             return family, klass
  111|     # Fall back to UNKNOWN, never MARKET. An unrecognised reason defaulting to MARKET would
  112|     # silently enter the default ranking as if it were a market decision -- which is exactly
  113|     # what happened to the 4 session-gap rows before they were classified above.
  114|     return "unclassified", "UNKNOWN"

### scripts.analysis.build_decision_atlas:write_parquet  (scripts/analysis/build_decision_atlas.py:380-391)
  380| def write_parquet(tables: dict[str, list[dict]], out_dir: Path) -> dict[str, str]:
  381|     import pyarrow as pa
  382|     import pyarrow.parquet as pq
  383| 
  384|     out_dir.mkdir(parents=True, exist_ok=True)
  385|     written = {}
  386|     for name, rows in tables.items():
  387|         tbl = pa.Table.from_pylist(rows)
  388|         path = out_dir / f"{name}.parquet"
  389|         pq.write_table(tbl, path, compression="zstd")
  390|         written[name] = str(path)
  391|     return written
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.corpus:load_live_rows  src/research/probes/corpus.py:26  `def load_live_rows(path: Path) -> list[dict]:`
- research.probes.corpus:join_and_verify  src/research/probes/corpus.py:36  `def join_and_verify(live: list[dict], corpus: list[dict]) -> tuple[list[dict], dict]:`  - Join envelope rows to corpus bars BY TIMESTAMP and verify the OHLC agrees.
- research.probes.governance:assert_no_claim_keys  src/research/probes/governance.py:9  `def assert_no_claim_keys(obj: Any, path: str = "") -> None:`  - A number that does not exist cannot be quoted. Enforce that mechanically.
- research.probes.excursion:excursion  src/research/probes/excursion.py:21  `def excursion(corpus: list[dict], i: int, atr: float, horizon: int) -> Optional[dict]:`  - Uncapped (up, down) excursion in ATR units over bars i+1 .. i+horizon.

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


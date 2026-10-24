EPIC-86 TIER D batch 12 (wave D1): 4 flows, ~1274 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0629 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0629 (tier D) - root scripts.training.phase5_calibration:TradeDataset.from_live_alerts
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeDataset.from_live_alerts -> TradeDataset.from_opportunities -> _mirror_short_vec -> TradeDataset.from_trade_records [i] -> TradeDataset._build -> build_gaussian_dataset -> TradeDataset.export [i] -> CalibrationResult.print_summary [i]
- Called from: scripts.training.phase5_calibration:TradeDataset.from_backtest_results, scripts.training.phase5_calibration:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.training.phase5_calibration:TradeDataset.from_live_alerts  (scripts/training/phase5_calibration.py:463-483)
  463|     def from_live_alerts(
  464|         cls,
  465|         path: "str | Path",
  466|         mirror_short: bool = True,
  467|     ) -> "TradeDataset":
  468|         """Load JSONL produced by scripts/research/ingest_live_outcomes.py.
  469| 
  470|         The ingest script's output schema is identical to opportunities.jsonl
  471|         (features dict + rr_achieved + direction + instrument), so this wrapper
  472|         delegates to ``from_opportunities`` and only retags the source for
  473|         downstream provenance tracking. Closes the feedback loop on live-
  474|         executed trades whose outcomes have been paired with their originating
  475|         alerts.
  476|         """
  477|         ds = cls.from_opportunities(path, mirror_short=mirror_short)
  478|         p = Path(path)
  479|         return cls(
  480|             trades=ds.trades, X=ds.X, y_rr=ds.y_rr,
  481|             source=f"live_alerts:{p.name}",
  482|             n_instruments=ds.n_instruments, instruments=ds.instruments,
  483|         )

### scripts.training.phase5_calibration:TradeDataset.from_opportunities  (scripts/training/phase5_calibration.py:382-460)
  382|     def from_opportunities(
  383|         cls,
  384|         path: str | Path,
  385|         mirror_short: bool = True,
  386|     ) -> "TradeDataset":
  387|         """Load Pipeline-B opportunity logs (unbiased ground-truth labels).
  388| 
  389|         Reads JSONL records produced by scripts/research/opportunity_scanner.py.
  390|         Each record contributes one training sample with the achieved RR as the
  391|         target. CRT is NOT consulted — this is the unbiased training path.
  392| 
  393|         mirror_short: when True (default), short records have directional features
  394|         negated/swapped so all training samples are in "long perspective". This
  395|         allows one model to serve both directions. The runtime must apply the same
  396|         mirroring when calling compute() for short trades.
  397|         """
  398|         from features.feature_pipeline import build_feature_vector
  399|         from features.feature_schema import CANONICAL_FEATURES, CANONICAL_FEATURE_ORDER
  400| 
  401|         p = Path(path)
  402|         if not p.exists():
  403|             raise FileNotFoundError(f"opportunities log not found: {p}")
  404| 
  405|         X: list[list[float]] = []
  406|         y_rr: list[float] = []
  407|         instruments: set[str] = set()
  408|         skipped = 0
  409|         skip_reasons: dict[str, int] = defaultdict(int)
  410|         n_mirrored = 0
  411|         with p.open("r", encoding="utf-8") as fh:
  412|             for line in fh:
  413|                 line = line.strip()
  414|                 if not line:
  415|                     continue
  416|                 try:
  417|                     rec = json.loads(line)
  418|                 except json.JSONDecodeError:
  419|                     skipped += 1
  420|                     skip_reasons["bad_json"] += 1
  421|                     continue
  422|                 feats = rec.get("features")
  423|                 if not isinstance(feats, dict):
  424|                     skipped += 1
  425|                     skip_reasons["no_features"] += 1
  426|                     continue
  427|                 missing = [k for k in CANONICAL_FEATURES if k not in feats]
  428|                 if missing:
  429|                     skipped += 1
  430|                     skip_reasons["missing_keys"] += 1
  431|                     continue
  432|                 try:
  433|                     vec = build_feature_vector(feats)
  434|                     rr  = float(rec.get("rr_achieved", 0.0))
  435|                 except (TypeError, ValueError):
  436|                     skipped += 1
  437|                     skip_reasons["bad_vector"] += 1
  438|                     continue
  439|                 if mirror_short and rec.get("direction") == "short":
  440|                     vec = _mirror_short_vec(vec, CANONICAL_FEATURE_ORDER)
  441|                     n_mirrored += 1
  442|                 X.append(vec)
  443|                 y_rr.append(rr)
  444|                 if rec.get("instrument"):
  445|                     instruments.add(str(rec["instrument"]))
  446| 
  447|         if len(X) < MIN_GAUSSIAN_SAMPLES:
  448|             raise ValueError(
  449|                 f"from_opportunities: only {len(X)} usable samples in {p} "
  450|                 f"(need >= {MIN_GAUSSIAN_SAMPLES}). Skipped={skipped} ({dict(skip_reasons)})"
  451|             )
  452| 
  453|         log.info(
  454|             "from_opportunities: %d samples from %s (skipped=%d, mirrored=%d, instruments=%s)",
  455|             len(X), p, skipped, n_mirrored, sorted(instruments),
  456|         )
  457|         return cls(
  458|             trades=[], X=X, y_rr=y_rr, source=f"opportunities:{p.name}",
  459|             n_instruments=len(instruments), instruments=sorted(instruments),
  460|         )

### scripts.training.phase5_calibration:_mirror_short_vec  (scripts/training/phase5_calibration.py:187-199)
  187| def _mirror_short_vec(vec: list[float], feature_order) -> list[float]:
  188|     """Return a mirrored copy of vec for a short record (long-perspective normalization)."""
  189|     idx_map = {name: i for i, name in enumerate(feature_order)}
  190|     result = list(vec)
  191|     for fname in _MIRROR_NEGATE_FEATURES:
  192|         idx = idx_map.get(fname)
  193|         if idx is not None:
  194|             result[idx] = -result[idx]
  195|     for fa, fb in _MIRROR_SWAP_PAIRS:
  196|         ia, ib = idx_map.get(fa), idx_map.get(fb)
  197|         if ia is not None and ib is not None:
  198|             result[ia], result[ib] = result[ib], result[ia]
  199|     return result

### scripts.training.phase5_calibration:TradeDataset.from_trade_records  (scripts/training/phase5_calibration.py:486-504)
  486|     def from_trade_records(
  487|         cls,
  488|         trade_records: list,
  489|         lambda_decay: float = LAMBDA_DECAY_DEFAULT,
  490|     ) -> "TradeDataset":
  491|         """
  492|         Build directly from in-memory TradeRecord dataclass objects.
  493|         Use when you have backtest results without the CSV round-trip.
  494|         """
  495|         if not trade_records:
  496|             raise ValueError("trade_records is empty")
  497|         dicts: list[dict] = []
  498|         instruments: set[str] = set()
  499|         for t in trade_records:
  500|             d = t.__dict__.copy() if hasattr(t, "__dict__") else dict(t)
  501|             instruments.add(str(d.get("instrument", "UNKNOWN")))
  502|             dicts.append(d)
  503|         log.info(f"from_trade_records: {len(dicts)} trades, instruments: {sorted(instruments)}")
  504|         return cls._build(dicts, "trade_records", sorted(instruments), lambda_decay)

### scripts.training.phase5_calibration:TradeDataset._build  (scripts/training/phase5_calibration.py:507-534)
  507|     def _build(
  508|         cls,
  509|         trade_dicts: list[dict],
  510|         source: str,
  511|         instruments: list[str],
  512|         lambda_decay: float,
  513|     ) -> "TradeDataset":
  514|         try:
  515|             X, y_rr = build_gaussian_dataset(trade_dicts, lambda_decay=lambda_decay)
  516|         except ValueError as e:
  517|             raise ValueError(
  518|                 f"Phase5 dataset build failed [{source}]: {e}\n"
  519|                 f"{len(trade_dicts)} raw trades loaded, "
  520|                 f"minimum required: {MIN_GAUSSIAN_SAMPLES}."
  521|             ) from e
  522| 
  523|         # Spot-check schema compliance
  524|         for i, x in enumerate(X[:5]):
  525|             validate_vector(x, GAUSSIAN_SCHEMA, f"phase5.TradeDataset._build[{i}]")
  526| 
  527|         log.info(
  528|             f"TradeDataset: {len(X)} samples x {GAUSSIAN_SCHEMA.n_features} features "
  529|             f"(schema={GAUSSIAN_SCHEMA.name} v{SCHEMA_VERSION})"
  530|         )
  531|         return cls(
  532|             trades=trade_dicts, X=X, y_rr=y_rr, source=source,
  533|             n_instruments=len(instruments), instruments=instruments,
  534|         )

### scripts.training.phase5_calibration:build_gaussian_dataset  (scripts/training/phase5_calibration.py:74-104)
   74| def build_gaussian_dataset(
   75|     trade_dicts: list[dict],
   76|     lambda_decay: float = LAMBDA_DECAY_DEFAULT,
   77| ) -> tuple[list[list[float]], list[float]]:
   78|     """
   79|     Build (X, y_rr) from a list of trade dicts.
   80|     Delegates feature extraction to dataset_builder.extract_feature_vector.
   81|     """
   82|     X: list[list[float]] = []
   83|     y_rr: list[float]    = []
   84|     skipped = 0
   85|     for t in trade_dicts:
   86|         try:
   87|             rr = float(t.get("pnl_rr_net", t.get("rr", "")))
   88|         except (TypeError, ValueError):
   89|             skipped += 1
   90|             continue
   91|         try:
   92|             vec = extract_feature_vector(t)
   93|         except Exception:
   94|             skipped += 1
   95|             continue
   96|         X.append(vec)
   97|         y_rr.append(rr)
   98| 
   99|     if len(X) < MIN_GAUSSIAN_SAMPLES:
  100|         raise ValueError(
  101|             f"build_gaussian_dataset: only {len(X)} valid trades "
  102|             f"(need >= {MIN_GAUSSIAN_SAMPLES}), skipped={skipped}"
  103|         )
  104|     return X, y_rr

### scripts.training.phase5_calibration:TradeDataset.export  (scripts/training/phase5_calibration.py:536-553)
  536|     def export(self, path: str = "models/phase5_dataset.json") -> Path:
  537|         out = Path(path)
  538|         out.parent.mkdir(parents=True, exist_ok=True)
  539|         out.write_text(json.dumps({
  540|             "schema_name":    GAUSSIAN_SCHEMA.name,
  541|             "schema_version": SCHEMA_VERSION,
  542|             "schema_checksum": GAUSSIAN_SCHEMA.checksum,
  543|             "feature_names":  list(GAUSSIAN_SCHEMA.feature_names),
  544|             "n_samples":      len(self.X),
  545|             "n_instruments":  self.n_instruments,
  546|             "instruments":    self.instruments,
  547|             "source":         self.source,
  548|             "exported_at":    time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  549|             "X":              self.X,
  550|             "y_rr":           self.y_rr,
  551|         }, indent=2))
  552|         log.info(f"Dataset exported -> {out}")
  553|         return out

### scripts.training.phase5_calibration:CalibrationResult.print_summary  (scripts/training/phase5_calibration.py:595-616)
  595|     def print_summary(self) -> None:
  596|         W = 66
  597|         print(f"\n{'=' * W}")
  598|         print(f"  PHASE-5 CALIBRATION RESULT  (schema: {self.schema_version})")
  599|         print(f"{'=' * W}")
  600|         print(f"  Dataset        : {self.n_samples} samples  |  {', '.join(self.instruments)}")
  601|         print(f"  train corr     : {self.train_metrics.get('corr_expected_rr', 0):+.4f}")
  602|         print(f"  train cal_err  : {self.train_metrics.get('calibration_error', 0):+.4f}")
  603|         print(f"  CV corr mean   : {self.cv_metrics.get('corr_mean', 0):+.4f}  "
  604|               f"std={self.cv_metrics.get('corr_std', 0):.4f}  "
  605|               f"stable={self.cv_metrics.get('stable', False)}")
  606|         if self.loo_metrics:
  607|             print(f"  LOO corr       : {self.loo_metrics.get('loo_corr', 0):+.4f}  "
  608|                   f"n={self.loo_metrics['n_loo']}")
  609|         print(f"  eval corr      : {self.eval_result.corr_expected_rr:+.4f}")
  610|         print(f"  eval cal_err   : {self.eval_result.calibration_error:+.4f}")
  611|         print(f"  mean pred/act  : {self.eval_result.mean_expected_rr:.4f} / {self.eval_result.mean_actual_rr:.4f}")
  612|         print(f"  class dist     : {self.eval_result.class_distribution}")
  613|         print(f"  Verdict        : {self.verdict}")
  614|         if self.model_path:
  615|             print(f"  Saved          : {self.model_path}")
  616|         print(f"{'=' * W}\n")
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:build_feature_vector  src/features/feature_pipeline.py:407  `def build_feature_vector(features: dict) -> list:`  - Convert a canonical feature dict to a deterministically-ordered list.
- features.feature_schema:validate_vector  src/features/feature_schema.py:549  `def validate_vector(vec, schema, label: str = "") -> bool:`  - Validate that a feature vector has the expected number of features.
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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


============================== PACKET D-0630 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0630 (tier D) - root scripts.training.phase5_calibration:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_tradenet_training -> verify_tradenet_model -> integrate_scorer [i]
- Called from: scripts.training.phase5_calibration:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.training.phase5_calibration:run_tradenet_training  (scripts/training/phase5_calibration.py:1004-1145)
 1004| def run_tradenet_training(
 1005|     dataset:     TradeDataset,
 1006|     version:     str,
 1007|     train_ratio: float = 0.70,
 1008|     epochs:      int   = 100,
 1009|     lr:          float = 0.001,
 1010|     instrument:  str   = "",
 1011|     run_id:      str   = "",
 1012| ) -> Optional[Path]:
 1013|     """
 1014|     Train TradeNet binary classifier on the same feature vectors as Gaussian.
 1015| 
 1016|     Binary labels: 1 = trade is a win (RR >= 1.0), 0 = loss.
 1017| 
 1018|     Steps:
 1019|     1. Split dataset (time-ordered, no shuffle)
 1020|     2. Train TradeNet via trainer.train()
 1021|     3. Evaluate on held-out test set
 1022|     4. Save model
 1023|     5. Verify save/load/inference round-trip
 1024| 
 1025|     Returns path to saved model, or None if training failed.
 1026|     """
 1027|     W = 66
 1028|     print(f"\n{'=' * W}")
 1029|     print(f"  TRADENET TRAINING  (schema: {SCHEMA_VERSION})")
 1030|     print(f"{'=' * W}")
 1031| 
 1032|     # Gap-6 fix: hard crash instead of silent skip — torch is mandatory for TradeNet.
 1033|     # torch 2.2.2+cpu is installed for Python 3.12 only.  If you see this error,
 1034|     # re-run the entire command with  py -3.12  instead of  python.
 1035|     try:
 1036|         import torch
 1037|     except ImportError:
 1038|         import sys as _sys
 1039|         _sys.stderr.write(
 1040|             "\n"
 1041|             "====================================================================\n"
 1042|             "  FATAL: torch not found in this Python environment\n"
 1043|             "\n"
 1044|             "  TradeNet training requires PyTorch (torch 2.2.2+cpu).\n"
 1045|             "  torch is installed for Python 3.12, NOT the current Python.\n"
 1046|             "\n"
 1047|             "  Fix -- re-run with py -3.12:\n"
 1048|             "    py -3.12 scripts/training/phase5_calibration.py \\\n"
 1049|             "        --opportunities <file> --version <ver> --train --tradenet\n"
 1050|             "\n"
 1051|             "  Verify torch: py -3.12 -c \"import torch; print(torch.__version__)\"\n"
 1052|             "====================================================================\n"
 1053|             "\n"
 1054|         )
 1055|         _sys.exit(1)
 1056| 
 1057|     X, y_rr = dataset.X, dataset.y_rr
 1058|     n       = len(X)
 1059| 
 1060|     # Binary labels: win = RR >= 1.0
 1061|     y_bin = [1 if r >= 1.0 else 0 for r in y_rr]
 1062| 
 1063|     # Time-ordered split
 1064|     n_train = int(n * train_ratio)
 1065|     n_test  = n - n_train
 1066| 
 1067|     if n_train < 50:
 1068|         print(f"  [SKIP] TradeNet: insufficient training samples ({n_train} < 50).")
 1069|         return None, {}
 1070| 
 1071|     X_train, y_train = X[:n_train], y_bin[:n_train]
 1072|     X_test,  y_test  = X[n_train:], y_bin[n_train:]
 1073| 
 1074|     print(f"  Samples: {n} total  |  {n_train} train  |  {n_test} test")
 1075|     print(f"  Win rate (train): {sum(y_train)/len(y_train):.2%}")
 1076| 
 1077|     # ── Normalise features (mirrors the Gaussian pipeline) ────────────────────
 1078|     # Raw features span vastly different scales:
 1079|     #   open/close/ema_*  ≈ 60000  vs  trend_bias/body_ratio  ≈ 1.0
 1080|     # Without scaling, large-magnitude gradients dominate and suppress indicator
 1081|     # signals, causing the model to collapse to the majority class (loss).
 1082|     from training.trainer import StandardScaler as TnScaler
 1083|     tn_scaler = TnScaler()
 1084|     tn_scaler.fit(X_train)                                  # fit on train only (no leakage)
 1085|     X_train_sc = tn_scaler.transform(X_train)
 1086|     X_test_sc  = tn_scaler.transform(X_test) if X_test else []
 1087|     print(f"  StandardScaler fit: {TRADENET_SCHEMA.n_features} features "
 1088|           f"(n_train={n_train})")
 1089| 
 1090|     # Train on SCALED data.
 1091|     # class_weight_auto=True (default) applies pos_weight = n_neg/n_pos per batch
 1092|     # to prevent majority-class (loss) collapse.
 1093|     try:
 1094|         print(f"  Training TradeNet for {epochs} epochs...")
 1095|         tn_model = train_tradenet(
 1096|             X_train_sc, y_train,
 1097|             epochs=epochs, lr=lr, batch_size=64, verbose=True,
 1098|         )
 1099|     except Exception as e:
 1100|         print(f"  [ERROR] TradeNet training failed: {e}")
 1101|         import traceback; traceback.print_exc()
 1102|         return None, {}
 1103| 
 1104|     # Evaluate on SCALED test set — Gap-2 fix: capture metrics dict for registry
 1105|     tn_metrics: dict = {}
 1106|     if n_test > 0:
 1107|         try:
 1108|             tn_eval = evaluate_tradenet(tn_model, X_test_sc, y_test)
 1109|             tn_eval.print(label="TradeNet test")
 1110|             print(f"  accuracy={tn_eval.accuracy:.4f}  composite={tn_eval.composite_score:.4f}")
 1111|             tn_metrics = {
 1112|                 "accuracy":        round(float(tn_eval.accuracy),        4),
 1113|                 "composite_score": round(float(tn_eval.composite_score), 4),
 1114|                 "n_train":         n_train,
 1115|                 "n_test":          n_test,
 1116|             }
 1117|         except Exception as e:
 1118|             print(f"  [WARN] TradeNet evaluation failed: {e}")
 1119| 
 1120|     # Save — Gap-1 fix: pass version= explicitly so registry key matches version string.
 1121|     # Also pass scaler= so make_neural_fn() can apply the same normalisation at
 1122|     # inference time (saves alongside .pth as tradenet_{version}_scaler.json).
 1123|     if instrument:
 1124|         model_filename = f"{instrument}/{run_id}/tradenet_{version}.pth"
 1125|     else:
 1126|         model_filename = f"tradenet_{version}.pth"
 1127|     try:
 1128|         model_path = save_tradenet_model(tn_model, model_filename,
 1129|                                          metrics=tn_metrics, version=version,
 1130|                                          scaler=tn_scaler,
 1131|                                          instrument=instrument or None,
 1132|                                          run_id=run_id or None)
 1133|         print(f"  TradeNet saved -> {model_path}")
 1134|     except Exception as e:
 1135|         print(f"  [ERROR] TradeNet save failed: {e}")
 1136|         return None, {}
 1137| 
 1138|     # Post-training verification (use scaled data for consistency)
 1139|     if n_test > 0:
 1140|         verify_tradenet_model(model_path, X_test_sc, y_test)
 1141|     else:
 1142|         verify_tradenet_model(model_path, X_train_sc[:20], y_train[:20])
 1143| 
 1144|     # Gap-3 fix: return (path, metrics) so caller can patch p5 report
 1145|     return model_path, tn_metrics

### scripts.training.phase5_calibration:verify_tradenet_model  (scripts/training/phase5_calibration.py:901-997)
  901| def verify_tradenet_model(
  902|     model_path: Path,
  903|     test_X:     list[list[float]],
  904|     test_y_bin: list[int],
  905| ) -> bool:
  906|     """
  907|     Load saved TradeNet model from disk and run inference on test set.
  908| 
  909|     Asserts:
  910|     - Model loads without error
  911|     - Predictions have correct shape (n_test,)
  912|     - All predicted probabilities are in [0, 1]
  913|     - Accuracy is computable
  914| 
  915|     Returns True if all checks pass.
  916|     """
  917|     W = 66
  918|     print(f"\n{'-' * W}")
  919|     print(f"  TRADENET POST-TRAINING VERIFICATION")
  920|     print(f"{'-' * W}")
  921| 
  922|     passed_all = True
  923| 
  924|     # 1. Try to load model
  925|     try:
  926|         import torch
  927|         loaded_model = load_tradenet_model(
  928|             str(model_path.relative_to(Path("models")))
  929|         )
  930|         _pass_fail("Load saved TradeNet model", True, f"{model_path}")
  931|     except ImportError:
  932|         _pass_fail("Load saved TradeNet model", False,
  933|                    "torch not installed — TradeNet verification skipped")
  934|         return True  # Not a failure if torch is absent
  935|     except Exception as e:
  936|         _pass_fail("Load saved TradeNet model", False, str(e))
  937|         return False
  938| 
  939|     # 2. Inference shape
  940|     try:
  941|         import torch
  942|         n_test = len(test_X)
  943|         X_t    = torch.tensor(test_X, dtype=torch.float32)
  944|         with torch.no_grad():
  945|             preds_raw = loaded_model(X_t).numpy().flatten().tolist()
  946|         shape_ok = len(preds_raw) == n_test
  947|         _pass_fail("Inference output shape", shape_ok,
  948|                    f"expected {n_test}, got {len(preds_raw)}")
  949|         if not shape_ok:
  950|             passed_all = False
  951|     except Exception as e:
  952|         _pass_fail("Inference output shape", False, str(e))
  953|         return False
  954| 
  955|     # 3. Value range [0, 1]
  956|     range_ok = all(0.0 <= p <= 1.0 for p in preds_raw)
  957|     _pass_fail("Predictions in [0, 1]", range_ok,
  958|                f"min={min(preds_raw):.4f} max={max(preds_raw):.4f}")
  959|     if not range_ok:
  960|         passed_all = False
  961| 
  962|     # 4. Accuracy check
  963|     try:
  964|         threshold   = 0.5
  965|         pred_labels = [1 if p >= threshold else 0 for p in preds_raw]
  966|         n           = len(pred_labels)
  967|         correct     = sum(pl == yl for pl, yl in zip(pred_labels, test_y_bin))
  968|         accuracy    = correct / n if n > 0 else 0.0
  969|         acc_ok      = math.isfinite(accuracy)
  970|         _pass_fail("Accuracy computable", acc_ok,
  971|                    f"accuracy={accuracy:.4f} on {n} test samples")
  972|         if not acc_ok:
  973|             passed_all = False
  974|     except Exception as e:
  975|         _pass_fail("Accuracy computable", False, str(e))
  976|         passed_all = False
  977| 
  978|     # 5. Feature dim check
  979|     try:
  980|         import torch
  981|         first_layer_in = list(loaded_model.parameters())[0].shape[1]
  982|         dim_ok = first_layer_in == TRADENET_SCHEMA.n_features
  983|         _pass_fail(
  984|             "Feature dimensions match schema",
  985|             dim_ok,
  986|             f"model={first_layer_in}, schema={TRADENET_SCHEMA.n_features}",
  987|         )
  988|         if not dim_ok:
  989|             passed_all = False
  990|     except Exception as e:
  991|         _pass_fail("Feature dimensions check", False, str(e))
  992|         passed_all = False
  993| 
  994|     print(f"{'-' * W}")
  995|     print(f"  TradeNet verification: {'ALL PASSED' if passed_all else 'SOME FAILED'}")
  996|     print(f"{'-' * W}\n")
  997|     return passed_all

### scripts.training.phase5_calibration:integrate_scorer  (scripts/training/phase5_calibration.py:1153-1287)
 1153| def integrate_scorer(result: CalibrationResult, base: str = ".", force: bool = False) -> bool:
 1154|     """Inject CRTCalibratedScorer into backtest_v2.py.
 1155|     Drop-in replacement for CRTGaussianScorer using full GAUSSIAN_SCHEMA.n_features-feature schema.
 1156|     Only runs if result.integration_approved or force=True.
 1157|     """
 1158|     if not result.integration_approved and not force:
 1159|         log.warning("integrate_scorer: blocked (integration_approved=False). Use --force.")
 1160|         return False
 1161| 
 1162|     model_d  = result.model.to_dict()
 1163|     scaler_d = result.scaler.to_dict()
 1164|     params   = {
 1165|         "schema_version":  SCHEMA_VERSION,
 1166|         "schema_checksum": GAUSSIAN_SCHEMA.checksum,
 1167|         "feature_names":   list(GAUSSIAN_SCHEMA.feature_names),
 1168|         "n_features":      GAUSSIAN_SCHEMA.n_features,
 1169|         "n_classes":       model_d["n_classes"],
 1170|         "class_priors":    model_d["class_priors"],
 1171|         "means":           model_d["means"],
 1172|         "vars":            model_d["vars"],
 1173|         "rr_weights":      [0.0, 0.5, 1.5, 2.5],
 1174|         "scaler_mean":     scaler_d["mean"],
 1175|         "scaler_std":      scaler_d["std"],
 1176|     }
 1177|     params_json = json.dumps(params, separators=(",", ":"))
 1178| 
 1179|     n_loo    = result.loo_metrics["n_loo"]    if result.loo_metrics else "n/a"
 1180|     loo_corr = result.loo_metrics["loo_corr"] if result.loo_metrics else "n/a"
 1181|     corr_str = f"{result.eval_result.corr_expected_rr:+.4f}"
 1182|     cv_mean  = f"{result.cv_metrics.get('corr_mean', 0):+.4f}"
 1183|     cv_std   = f"{result.cv_metrics.get('corr_std',  0):.4f}"
 1184|     cv_stab  = str(result.cv_metrics.get('stable', False))
 1185|     instrs   = ", ".join(result.instruments)
 1186| 
 1187|     # Build scorer block header and class body without nested triple-quotes
 1188|     hdr  = "\n\n"
 1189|     hdr += "# " + "-" * 65 + "\n"
 1190|     hdr += "# " + SCORER_BLOCK_MARKER + "\n"
 1191|     hdr += "# Schema  : " + SCHEMA_VERSION + " (checksum: " + GAUSSIAN_SCHEMA.checksum + ")\n"
 1192|     hdr += "# Samples : " + str(result.n_samples) + " (" + ", ".join(result.instruments) + ")\n"
 1193|     hdr += "# Corr    : " + corr_str + "\n"
 1194|     hdr += "# CV      : mean=" + cv_mean + " std=" + cv_std + " stable=" + cv_stab + "\n"
 1195|     hdr += "# LOO     : corr=" + str(loo_corr) + " n=" + str(n_loo) + "\n"
 1196|     hdr += "# Verdict : " + result.verdict + "\n"
 1197|     hdr += "# Generated by phase5_calibration.py v5 -- do not edit manually.\n"
 1198|     hdr += "# " + "-" * 65 + "\n"
 1199|     hdr += "\n_P5_PARAMS = " + params_json + "\n\n"
 1200| 
 1201|     cls  = "class " + SCORER_CLASS_NAME + ":\n"
 1202|     cls += "    # Phase-5 GaussianNB scorer (v5) -- drop-in for CRTGaussianScorer.\n"
 1203|     cls += f"    # Full {GAUSSIAN_SCHEMA.n_features}-feature GAUSSIAN_SCHEMA. No zero-filled features.\n"
 1204|     cls += "    # compute() accepts cached_features dict from CRTEngine.\n"
 1205|     cls += "\n"
 1206|     cls += "    def __init__(self):\n"
 1207|     cls += "        p = _P5_PARAMS\n"
 1208|     cls += "        self._n_features  = p['n_features']\n"
 1209|     cls += "        self._n_classes   = p['n_classes']\n"
 1210|     cls += "        self._priors      = p['class_priors']\n"
 1211|     cls += "        self._means       = p['means']\n"
 1212|     cls += "        self._vars        = p['vars']\n"
 1213|     cls += "        self._rr_weights  = p['rr_weights']\n"
 1214|     cls += "        self._scaler_mean = p['scaler_mean']\n"
 1215|     cls += "        self._scaler_std  = p['scaler_std']\n"
 1216|     cls += "\n"
 1217|     cls += "    def _scale(self, x):\n"
 1218|     cls += "        return [(x[i] - self._scaler_mean[i]) / self._scaler_std[i]\n"
 1219|     cls += "                for i in range(self._n_features)]\n"
 1220|     cls += "\n"
 1221|     cls += "    def _predict_proba(self, xs):\n"
 1222|     cls += "        import math as _m\n"
 1223|     cls += "        lp = []\n"
 1224|     cls += "        for c in range(self._n_classes):\n"
 1225|     cls += "            v = _m.log(self._priors[c] + 1e-300)\n"
 1226|     cls += "            for f in range(self._n_features):\n"
 1227|     cls += "                mu, va = self._means[c][f], self._vars[c][f]\n"
 1228|     cls += "                v -= 0.5 * _m.log(2 * _m.pi * va) + (xs[f] - mu) ** 2 / (2 * va)\n"
 1229|     cls += "            lp.append(v)\n"
 1230|     cls += "        mx = max(lp)\n"
 1231|     cls += "        ex = [_m.exp(v - mx) for v in lp]\n"
 1232|     cls += "        t  = sum(ex)\n"
 1233|     cls += "        return [e / t for e in ex]\n"
 1234|     cls += "\n"
 1235|     cls += "    def compute(self, features, candle_idx):\n"
 1236|     cls += "        if not features:\n"
 1237|     cls += "            return None\n"
 1238|     cls += "        try:\n"
 1239|     cls += "            from features.dataset_builder import build_feature_vector as _b\n"
 1240|     cls += "            x  = _b(features)\n"
 1241|     cls += "            p  = self._predict_proba(self._scale(x))\n"
 1242|     cls += "            er = sum(w * q for w, q in zip(self._rr_weights, p))\n"
 1243|     cls += "            sc = min(1.0, max(0.0, er / (max(self._rr_weights) or 1.0)))\n"
 1244|     cls += "            return {\n"
 1245|     cls += "                'score':       round(sc, 4),\n"
 1246|     cls += "                'p_win':       round(p[2] + p[3], 4),\n"
 1247|     cls += "                'p_loss':      round(p[0], 4),\n"
 1248|     cls += "                'p_weak':      round(p[1], 4),\n"
 1249|     cls += "                'p_mid':       round(p[2], 4),\n"
 1250|     cls += "                'p_strong':    round(p[3], 4),\n"
 1251|     cls += "                'expected_rr': round(er, 4),\n"
 1252|     cls += "            }\n"
 1253|     cls += "        except Exception:\n"
 1254|     cls += "            return None\n"
 1255|     cls += "\n"
 1256| 
 1257|     scorer_block = hdr + cls
 1258| 
 1259|     bt_path = Path(base) / "backtest_v2.py"
 1260|     if not bt_path.exists():
 1261|         log.error(f"backtest_v2.py not found at {bt_path}")
 1262|         return False
 1263| 
 1264|     src = bt_path.read_text(encoding="utf-8")
 1265| 
 1266|     if SCORER_BLOCK_MARKER in src:
 1267|         blk_start = src.rfind("\n\n# ---", 0, src.index(SCORER_BLOCK_MARKER))
 1268|         if blk_start == -1:
 1269|             blk_start = src.index(SCORER_BLOCK_MARKER) - 4
 1270|         cls_start = src.find(f"\nclass {SCORER_CLASS_NAME}", blk_start)
 1271|         cls_end   = src.find("\n\nclass ", cls_start + 1)
 1272|         if cls_end == -1:
 1273|             cls_end = len(src)
 1274|         src = src[:blk_start] + src[cls_end:]
 1275|         log.info("Removed previous CRTCalibratedScorer block")
 1276| 
 1277|     insert_at = src.find(f"\n{SCORER_INSERT_MARKER}")
 1278|     if insert_at == -1:
 1279|         log.error(f"'{{SCORER_INSERT_MARKER}}' not found in backtest_v2.py")
 1280|         return False
 1281| 
 1282|     bt_path.write_text(src[:insert_at] + scorer_block + src[insert_at:], encoding="utf-8")
 1283|     log.info(f"CRTCalibratedScorer injected (schema={SCHEMA_VERSION} corr={corr_str})")
 1284|     print(f"\n  CRTCalibratedScorer injected into backtest_v2.py")
 1285|     print(f"  Activate: replace CRTGaussianScorer() with CRTCalibratedScorer()")
 1286|     print(f"  in BacktestRunner.__init__")
 1287|     return True
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:StandardScaler.__init__  src/training/trainer.py:65  `def __init__(self) -> None:`
- training.trainer:train  src/training/trainer.py:716  `def train(`  - Train TradeNet on (X, y).
- training.evaluator:evaluate  src/training/evaluator.py:260  `def evaluate(`  - Evaluate a trained TradeNet on held-out validation data.
- training.trainer:save_model  src/training/trainer.py:802  `def save_model(`
- training.trainer:load_model  src/training/trainer.py:860  `def load_model(name: str):`
- scripts.training.phase5_calibration:_pass_fail  scripts/training/phase5_calibration.py:225  `def _pass_fail(label: str, passed: bool, detail: str = "") -> None:`  - Print a PASS/FAIL line with optional detail.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.print[3]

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


============================== PACKET D-0631#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0631#1/2 (tier D) - root scripts.training.phase5_calibration:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolve_subset_indices -> _parse_str_csv -> _parse_float_csv -> _make_rr_to_class -> generate_synthetic_dataset -> TradeDataset.load_cached -> TradeDataset.from_backtest_results
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.training.phase5_calibration:main  (scripts/training/phase5_calibration.py:1290-1694)  [WINDOW 1290-1639 of a 405-line function: names defined above line 1290 are out of view - list them under Need to see, do not guess]
 1290| def main() -> None:
 1291|     ap = argparse.ArgumentParser(
 1292|         description="CRT Phase-5 Recalibration v5 -- unified Gaussian + TradeNet validator"
 1293|     )
 1294|     src = ap.add_mutually_exclusive_group(required=False)
 1295|     src.add_argument("--csv",       metavar="DIR",  nargs="?", const=".",
 1296|                      help="Base dir with results subdirs (default mode; value unused — "
 1297|                           "use --results-dirs to control which dirs are scanned)")
 1298|     src.add_argument("--cached",    metavar="JSON", help="Cached phase5_dataset.json path")
 1299|     src.add_argument("--synthetic", action="store_true",
 1300|                      help="Generate synthetic data for CI/smoke tests (no real data needed)")
 1301|     src.add_argument("--opportunities", metavar="JSONL",
 1302|                      help="Pipeline-B unbiased opportunity log produced by "
 1303|                           "scripts/research/opportunity_scanner.py")
 1304| 
 1305|     ap.add_argument("--n-synthetic",   type=int,   default=500,
 1306|                     help="Number of synthetic samples to generate (default: 500)")
 1307|     ap.add_argument("--synthetic-seed", type=int,  default=42,
 1308|                     help="Random seed for synthetic data (default: 42)")
 1309|     ap.add_argument("--audit-only",    action="store_true")
 1310|     ap.add_argument("--train",         action="store_true")
 1311|     ap.add_argument("--gaussian",      action="store_true",
 1312|                     help="Train Gaussian NB model (use with --train; "
 1313|                          "mutually exclusive with --tradenet).")
 1314|     ap.add_argument("--tradenet",      action="store_true",
 1315|                     help="Train TradeNet binary classifier (use with --train; "
 1316|                          "mutually exclusive with --gaussian). "
 1317|                          "Runs standalone — does not require a prior --gaussian run "
 1318|                          "in the same session.")
 1319|     ap.add_argument("--integrate",     action="store_true",
 1320|                     help="DEPRECATED — models now load dynamically via "
 1321|                          "core.model_registry. Flag is accepted for backwards "
 1322|                          "compatibility but emits a warning and does nothing.")
 1323|     ap.add_argument("--promote",       action="store_true")
 1324|     ap.add_argument("--export",        action="store_true")
 1325|     ap.add_argument("--loo",           action="store_true")
 1326|     ap.add_argument("--force",         action="store_true")
 1327|     ap.add_argument("--base",          default=".")
 1328|     ap.add_argument("--train-ratio",   type=float, default=0.70)
 1329|     ap.add_argument("--version",       default="")
 1330|     ap.add_argument("--results-dirs",  nargs="+", default=DEFAULT_RESULTS_DIRS)
 1331|     ap.add_argument("--feature-subset", default="",
 1332|                     help="Comma-separated CANONICAL_FEATURE names to keep "
 1333|                          "(others zeroed). Used by LLM hypertuning loop.")
 1334|     ap.add_argument("--class-weights", default="",
 1335|                     help="Comma-separated priors override (length must match "
 1336|                          "n_classes). Used by LLM hypertuning loop.")
 1337|     ap.add_argument("--rr-buckets", default="",
 1338|                     help="Comma-separated rr upper-bound edges defining outcome "
 1339|                          "classes (default: 0.0,1.0,2.0). Used by LLM hypertuning loop.")
 1340|     ap.add_argument("--mirror-short-features", action="store_true", default=True,
 1341|                     help="When loading --opportunities, negate/swap directional features "
 1342|                          "on short records so all samples are in long perspective. "
 1343|                          "Prevents signal cancellation when both long+short are present.")
 1344|     ap.add_argument("--no-mirror-short-features", dest="mirror_short_features",
 1345|                     action="store_false",
 1346|                     help="Disable short-feature mirroring (use for direction-filtered logs).")
 1347|     ap.add_argument("--instrument", default="",
 1348|                     help="Instrument label (e.g. EURUSD, BTCUSDT). When provided, "
 1349|                          "the calibration report is written to "
 1350|                          "results/{instrument}/{run_id}/p5_calibration_{version}.json "
 1351|                          "and the gaussian registry entry gains 'instrument' and 'run_id' fields.")
 1352|     ap.add_argument("--run-id", "--run", dest="run_id", default=None,
 1353|                     help="Run ID for path scoping (e.g. 20260519_113806). "
 1354|                          "When given with --instrument and no --opportunities, "
 1355|                          "auto-resolves logs/{instrument}/{run_id}/opportunities.jsonl. "
 1356|                          "Default: read from JSONL run_header; auto-generate YYYYMMDD_HHMMSS if absent.")
 1357|     args = ap.parse_args()
 1358| 
 1359|     # ── Auto-resolve --opportunities from --instrument + --run-id ────────────
 1360|     if not args.opportunities and not args.synthetic and not args.cached and args.csv is None:
 1361|         if args.instrument and args.run_id:
 1362|             auto_path = Path("logs") / args.instrument / args.run_id / "opportunities.jsonl"
 1363|             if not auto_path.exists():
 1364|                 print(f"ERROR: auto-resolved opportunities not found: {auto_path}",
 1365|                       file=sys.stderr)
 1366|                 sys.exit(1)
 1367|             args.opportunities = str(auto_path)
 1368|             print(f"Auto-resolved opportunities: {auto_path}")
 1369| 
 1370|     # Default to csv mode when no source flag is given (--results-dirs already set)
 1371|     if not args.synthetic and not args.cached and not args.opportunities and args.csv is None:
 1372|         args.csv = "."   # value unused; triggers csv loading branch
 1373| 
 1374|     # --synthetic / --opportunities imply --train by default
 1375|     _train_explicit = args.train   # True when user passed --train explicitly
 1376|     if (args.synthetic or args.opportunities) and not args.audit_only:
 1377|         args.train = True
 1378|         # Auto-select Gaussian ONLY when --train was not explicit (implied mode).
 1379|         # When --train is explicit the user MUST specify --gaussian or --tradenet.
 1380|         if not _train_explicit and not args.gaussian and not args.tradenet:
 1381|             args.gaussian = True
 1382| 
 1383|     # ── Enforce --train requires exactly one of --gaussian / --tradenet ──────
 1384|     if args.train:
 1385|         if args.gaussian and args.tradenet:
 1386|             print(
 1387|                 "ERROR: --gaussian and --tradenet are mutually exclusive.\n"
 1388|                 "  Train Gaussian only:  ... --train --gaussian\n"
 1389|                 "  Train TradeNet only:  ... --train --tradenet",
 1390|                 file=sys.stderr,
 1391|             )
 1392|             sys.exit(1)
 1393|         if not args.gaussian and not args.tradenet:
 1394|             print(
 1395|                 "ERROR: --train requires exactly one model flag.\n"
 1396|                 "  Train Gaussian only:  ... --train --gaussian\n"
 1397|                 "  Train TradeNet only:  ... --train --tradenet",
 1398|                 file=sys.stderr,
 1399|             )
 1400|             sys.exit(1)
 1401| 
 1402|     if not (args.audit_only or args.train):
 1403|         args.audit_only = True
 1404| 
 1405|     # ── Resolve LLM-tunable hyperparameters ───────────────────────────────────
 1406|     feature_keep_idx: list[int] = []
 1407|     if args.feature_subset:
 1408|         try:
 1409|             feature_keep_idx = _resolve_subset_indices(_parse_str_csv(args.feature_subset))
 1410|             log.info("Feature subset active: %d/%d features kept",
 1411|                      len(feature_keep_idx), GAUSSIAN_SCHEMA.n_features)
 1412|         except ValueError as e:
 1413|             print(f"\n{e}")
 1414|             sys.exit(1)
 1415| 
 1416|     class_weights: list[float] = []
 1417|     if args.class_weights:
 1418|         class_weights = _parse_float_csv(args.class_weights)
 1419| 
 1420|     rr_buckets: list[float] = list(RR_BUCKET_DEFAULTS)
 1421|     if args.rr_buckets:
 1422|         rr_buckets = sorted(_parse_float_csv(args.rr_buckets))
 1423|         log.info("Custom rr buckets: %s", rr_buckets)
 1424|         # Override module-level rr_to_class so run_calibration's LOO-CV
 1425|         # class assignment honours the LLM-supplied buckets.
 1426|         globals()["rr_to_class"] = _make_rr_to_class(rr_buckets)
 1427| 
 1428|     # ── Upfront input validation ─────────────────────────────────────────────
 1429|     if args.opportunities:
 1430|         opp_path = Path(args.opportunities)
 1431|         if not opp_path.exists():
 1432|             print(f"\nERROR: --opportunities file not found: {opp_path}", file=sys.stderr)
 1433|             sys.exit(1)
 1434|         if opp_path.stat().st_size == 0:
 1435|             print(f"\nERROR: --opportunities file is empty: {opp_path}", file=sys.stderr)
 1436|             sys.exit(1)
 1437|     if args.cached:
 1438|         cached_path = Path(args.cached)
 1439|         if not cached_path.exists():
 1440|             print(f"\nERROR: --cached file not found: {cached_path}", file=sys.stderr)
 1441|             sys.exit(1)
 1442| 
 1443|     # ── Resolve run_id (inherited from JSONL run_header, or auto-generated) ───
 1444|     _run_id: str = args.run_id or ""
 1445|     if not _run_id and args.opportunities:
 1446|         try:
 1447|             with Path(args.opportunities).open("r", encoding="utf-8") as _fh:
 1448|                 _hdr = json.loads(_fh.readline().strip())
 1449|             if _hdr.get("type") == "run_header":
 1450|                 _run_id = _hdr.get("run_id", "")
 1451|         except Exception:
 1452|             pass
 1453|     if not _run_id:
 1454|         _run_id = time.strftime("%Y%m%d_%H%M%S")
 1455|     log.info("run_id: %s", _run_id)
 1456| 
 1457|     # ── Load / generate dataset ───────────────────────────────────────────────
 1458|     print("\nLoading phase5 dataset...")
 1459|     try:
 1460|         if args.synthetic:
 1461|             print(f"  [SYNTHETIC MODE] Generating {args.n_synthetic} synthetic samples "
 1462|                   f"(seed={args.synthetic_seed})")
 1463|             dataset = generate_synthetic_dataset(
 1464|                 n_samples=args.n_synthetic,
 1465|                 seed=args.synthetic_seed,
 1466|             )
 1467|         elif args.opportunities:
 1468|             dataset = TradeDataset.from_opportunities(
 1469|                 args.opportunities,
 1470|                 mirror_short=args.mirror_short_features,
 1471|             )
 1472|         elif args.cached:
 1473|             dataset = TradeDataset.load_cached(args.cached)
 1474|         else:
 1475|             dataset = TradeDataset.from_backtest_results(
 1476|                 args.results_dirs, base=args.base
 1477|             )
 1478|     except (FileNotFoundError, ValueError) as e:
 1479|         print(f"\n{e}")
 1480|         sys.exit(1)
 1481| 
 1482|     # Apply LLM-suggested feature subset mask (zero unselected dims)
 1483|     if feature_keep_idx:
 1484|         dataset.X = _apply_feature_mask(dataset.X, feature_keep_idx)
 1485| 
 1486|     print(f"  {len(dataset.X)} samples from {dataset.n_instruments} instruments "
 1487|           f"(source={dataset.source})\n")
 1488| 
 1489|     if args.export and not args.synthetic:
 1490|         dataset.export(Path(args.base) / "models" / "phase5_dataset.json")
 1491| 
 1492|     audit_report(dataset)
 1493| 
 1494|     if args.audit_only:
 1495|         return
 1496| 
 1497|     # ── Gaussian training ─────────────────────────────────────────────────────
 1498|     if args.train and args.gaussian:
 1499|         version = args.version or f"p5_{time.strftime('%Y%m%dT%H%M%S')}"
 1500|         try:
 1501|             result = run_calibration(
 1502|                 dataset, train_ratio=args.train_ratio,
 1503|                 run_loo=args.loo, version=version,
 1504|             )
 1505|         except Exception as e:
 1506|             print(f"\nCalibration failed: {e}")
 1507|             import traceback; traceback.print_exc()
 1508|             sys.exit(1)
 1509| 
 1510|         # Apply LLM-suggested class priors override (post-training, pre-save)
 1511|         if class_weights:
 1512|             try:
 1513|                 total = sum(class_weights)
 1514|                 if total <= 0:
 1515|                     raise ValueError("class_weights must sum to >0")
 1516|                 normalised = [w / total for w in class_weights]
 1517|                 if hasattr(result.model, "class_priors") and \
 1518|                         len(normalised) == len(result.model.class_priors):
 1519|                     log.info(
 1520|                         "Overriding class priors %s -> %s",
 1521|                         result.model.class_priors, normalised,
 1522|                     )
 1523|                     result.model.class_priors = normalised
 1524|                 else:
 1525|                     log.warning(
 1526|                         "class-weights length %d does not match model "
 1527|                         "(class_priors=%s); ignoring.",
 1528|                         len(normalised),
 1529|                         getattr(result.model, "class_priors", "n/a"),
 1530|                     )
 1531|             except Exception as exc:
 1532|                 log.warning("class-weights override failed: %s", exc)
 1533| 
 1534|         result.print_summary()
 1535| 
 1536|         # Save model
 1537|         model_path: Optional[Path] = None
 1538|         if result.eval_result.corr_expected_rr >= MIN_LOO_CORR_TO_SAVE or args.force:
 1539|             if args.instrument:
 1540|                 model_file = f"{args.instrument}/{_run_id}/gaussian_{version}.json"
 1541|             else:
 1542|                 model_file = f"gaussian_{version}.json"
 1543|             model_path = save_gaussian_model(
 1544|                 result.model, result.scaler,
 1545|                 metrics=result.train_metrics,
 1546|                 name=model_file,
 1547|                 feature_schema=list(GAUSSIAN_SCHEMA.feature_names),
 1548|             )
 1549|             result.model_path = model_path
 1550|             print(f"  Model saved -> {model_path}")
 1551|             print(f"OUTPUT:gaussian:{Path(model_path).resolve()}")
 1552| 
 1553|             # ── Post-training Gaussian verification ────────────────────────────
 1554|             n_total  = len(dataset.X)
 1555|             n_train  = int(n_total * args.train_ratio)
 1556|             test_X   = dataset.X[n_train:]   if n_train < n_total else dataset.X[:20]
 1557|             test_rr  = dataset.y_rr[n_train:] if n_train < n_total else dataset.y_rr[:20]
 1558| 
 1559|             gaussian_ok = verify_gaussian_model(model_path, test_X, test_rr)
 1560|             _pass_fail("Gaussian end-to-end pipeline", gaussian_ok)
 1561|         else:
 1562|             print(f"  Model NOT saved (corr={result.eval_result.corr_expected_rr:+.4f} "
 1563|                   f"< threshold {MIN_LOO_CORR_TO_SAVE}). Use --force to override.")
 1564| 
 1565|         # Save calibration report — run-scoped when --instrument is provided
 1566|         if args.instrument:
 1567|             report_path = (Path(args.base) / "results"
 1568|                            / args.instrument / _run_id / f"p5_calibration_{version}.json")
 1569|         else:
 1570|             report_path = Path(args.base) / "results" / f"p5_calibration_{version}.json"
 1571|         report_path.parent.mkdir(parents=True, exist_ok=True)
 1572|         report_path.write_text(json.dumps({
 1573|             "version": version, "schema_version": SCHEMA_VERSION,
 1574|             "n_features": GAUSSIAN_SCHEMA.n_features,
 1575|             "n_samples": result.n_samples, "instruments": result.instruments,
 1576|             "train_metrics": result.train_metrics, "cv_metrics": result.cv_metrics,
 1577|             "eval": {
 1578|                 "corr_expected_rr":   result.eval_result.corr_expected_rr,
 1579|                 "calibration_error":  result.eval_result.calibration_error,
 1580|                 "mean_expected_rr":   result.eval_result.mean_expected_rr,
 1581|                 "mean_actual_rr":     result.eval_result.mean_actual_rr,
 1582|                 "class_distribution": result.eval_result.class_distribution,
 1583|             },
 1584|             "loo_metrics": result.loo_metrics,
 1585|             "integration_approved": result.integration_approved,
 1586|             "verdict": result.verdict,
 1587|             "source": dataset.source,
 1588|         }, indent=2))
 1589|         print(f"  Report saved -> {report_path}")
 1590|         print(f"OUTPUT:report:{report_path.resolve()}")
 1591| 
 1592|         # ── GAP-1: Auto-register in gaussian_registry.json ──────────────────
 1593|         # register_gaussian() is idempotent when version already exists.
 1594|         # Fail-open: a registration error must never block --promote.
 1595|         if model_path is not None:
 1596|             try:
 1597|                 _reg_metrics = {
 1598|                     "corr_expected_rr":  result.eval_result.corr_expected_rr,
 1599|                     "calibration_error": result.eval_result.calibration_error,
 1600|                     "mean_expected_rr":  result.eval_result.mean_expected_rr,
 1601|                     "mean_actual_rr":    result.eval_result.mean_actual_rr,
 1602|                     "n_train":           result.n_samples,
 1603|                 }
 1604|                 register_gaussian(
 1605|                     version,
 1606|                     str(model_path),
 1607|                     list(GAUSSIAN_SCHEMA.feature_names),
 1608|                     _reg_metrics,
 1609|                     instrument=args.instrument or None,
 1610|                     run_id=_run_id or None,
 1611|                 )
 1612|                 log.info("GAP-1: Model auto-registered in gaussian_registry: %s", version)
 1613|                 print(f"  Model registered  -> gaussian_registry.json [{version}]")
 1614| 
 1615|                 # Gap-4 fix: auto-promote when no active Gaussian exists
 1616|                 # (mirrors the TradeNet auto-promote pattern in trainer.save_model)
 1617|                 try:
 1618|                     _promo_instrument = (args.instrument or "EURUSD")
 1619|                     if get_active_gaussian() is None:
 1620|                         promoted, reason = promote_gaussian(
 1621|                             version, instrument=_promo_instrument
 1622|                         )
 1623|                         log.info("Gaussian auto-promoted (no prior active version): %s", reason)
 1624|                         print(f"  Auto-promoted     -> {reason}")
 1625|                 except Exception as _auto_err:
 1626|                     log.warning("Gaussian auto-promotion check failed (non-fatal): %s", _auto_err)
 1627| 
 1628|             except Exception as _reg_err:
 1629|                 log.warning(
 1630|                     "GAP-1: register_gaussian() failed (non-fatal, promote separately): %s",
 1631|                     _reg_err,
 1632|                 )
 1633| 
 1634|         if args.integrate:
 1635|             log.warning(
 1636|                 "--integrate is DEPRECATED. Models load dynamically via "
 1637|                 "core.model_registry.load_active_gaussian_scorer(). "
 1638|                 "Use --promote to set the active version, or call "
 1639|                 "promote_gaussian() manually. Skipping source-file injection."
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.phase5_calibration:TradeDataset.from_opportunities  scripts/training/phase5_calibration.py:382  `def from_opportunities(`  - Load Pipeline-B opportunity logs (unbiased ground-truth labels).
- scripts.training.phase5_calibration:_apply_feature_mask  scripts/training/phase5_calibration.py:154  `def _apply_feature_mask(X: list[list[float]], keep_idx: list[int]) -> list[list[float]]:`  - Zero out features not in keep_idx. Preserves vector width so the trained
- scripts.training.phase5_calibration:audit_report  scripts/training/phase5_calibration.py:748  `def audit_report(dataset: TradeDataset) -> None:`
- scripts.training.phase5_calibration:run_calibration  scripts/training/phase5_calibration.py:623  `def run_calibration(`  - Full calibration pipeline.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- scripts.training.phase5_calibration:verify_gaussian_model  scripts/training/phase5_calibration.py:813  `def verify_gaussian_model(`  - Load saved Gaussian model from disk and run inference on test set.
- scripts.training.phase5_calibration:_pass_fail  scripts/training/phase5_calibration.py:225  `def _pass_fail(label: str, passed: bool, detail: str = "") -> None:`  - Print a PASS/FAIL line with optional detail.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- core.model_registry:get_active_gaussian  src/core/model_registry.py:1381  `def get_active_gaussian() -> Optional[str]:`
- core.model_registry:promote_gaussian  src/core/model_registry.py:1369  `def promote_gaussian(`
- scripts.training.phase5_calibration:run_tradenet_training  scripts/training/phase5_calibration.py:1004  `def run_tradenet_training(`  - Train TradeNet binary classifier on the same feature vectors as Gaussian.
- scripts.training.phase5_calibration:TradeDataset._build  scripts/training/phase5_calibration.py:507  `def _build(`
TRIVIAL (omitted, <= 4 lines): _parse_str_csv, _parse_float_csv

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.export[2], ?.print_summary[2], cls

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


============================== PACKET D-0631#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0631#2/2 (tier D) - root scripts.training.phase5_calibration:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolve_subset_indices -> _parse_str_csv -> _parse_float_csv -> _make_rr_to_class -> generate_synthetic_dataset -> TradeDataset.load_cached -> TradeDataset.from_backtest_results
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.training.phase5_calibration:main  (scripts/training/phase5_calibration.py:1290-1694)  [WINDOW 1610-1694 of a 405-line function: names defined above line 1610 are out of view - list them under Need to see, do not guess]
 1290| def main() -> None:
 1291|     ap = argparse.ArgumentParser(
 1292|         description="CRT Phase-5 Recalibration v5 -- unified Gaussian + TradeNet validator"
 1293|     )
 1294|     src = ap.add_mutually_exclusive_group(required=False)
 1295|     src.add_argument("--csv",       metavar="DIR",  nargs="?", const=".",
 1296|                      help="Base dir with results subdirs (default mode; value unused — "
  ...
 1610|                     run_id=_run_id or None,
 1611|                 )
 1612|                 log.info("GAP-1: Model auto-registered in gaussian_registry: %s", version)
 1613|                 print(f"  Model registered  -> gaussian_registry.json [{version}]")
 1614| 
 1615|                 # Gap-4 fix: auto-promote when no active Gaussian exists
 1616|                 # (mirrors the TradeNet auto-promote pattern in trainer.save_model)
 1617|                 try:
 1618|                     _promo_instrument = (args.instrument or "EURUSD")
 1619|                     if get_active_gaussian() is None:
 1620|                         promoted, reason = promote_gaussian(
 1621|                             version, instrument=_promo_instrument
 1622|                         )
 1623|                         log.info("Gaussian auto-promoted (no prior active version): %s", reason)
 1624|                         print(f"  Auto-promoted     -> {reason}")
 1625|                 except Exception as _auto_err:
 1626|                     log.warning("Gaussian auto-promotion check failed (non-fatal): %s", _auto_err)
 1627| 
 1628|             except Exception as _reg_err:
 1629|                 log.warning(
 1630|                     "GAP-1: register_gaussian() failed (non-fatal, promote separately): %s",
 1631|                     _reg_err,
 1632|                 )
 1633| 
 1634|         if args.integrate:
 1635|             log.warning(
 1636|                 "--integrate is DEPRECATED. Models load dynamically via "
 1637|                 "core.model_registry.load_active_gaussian_scorer(). "
 1638|                 "Use --promote to set the active version, or call "
 1639|                 "promote_gaussian() manually. Skipping source-file injection."
 1640|             )
 1641| 
 1642|         if args.promote and result.model_path:
 1643|             if result.integration_approved or args.force:
 1644|                 promoted, reason = promote_gaussian(version)
 1645|                 status = "promoted" if promoted else "blocked"
 1646|                 print(f"\n  Promotion {status}: {reason}")
 1647|             else:
 1648|                 print("\n  Promotion skipped (integration_approved=False). Use --force.")
 1649| 
 1650|     # ── TradeNet training ─────────────────────────────────────────────────────
 1651|     if args.train and args.tradenet:
 1652|         version = args.version or f"p5_{time.strftime('%Y%m%dT%H%M%S')}"
 1653|         # Gap-3 fix: unpack (path, metrics) tuple returned by run_tradenet_training
 1654|         tn_path, tn_metrics = run_tradenet_training(
 1655|             dataset,
 1656|             version=version,
 1657|             train_ratio=args.train_ratio,
 1658|             instrument=args.instrument or "",
 1659|             run_id=_run_id,
 1660|         )
 1661|         if tn_path:
 1662|             _pass_fail("TradeNet end-to-end pipeline", True, str(tn_path))
 1663|             # Resolve report_path for standalone TradeNet run.
 1664|             # When Gaussian was trained in a prior command the report already exists;
 1665|             # when it wasn't, patching is skipped gracefully (fail-open).
 1666|             if args.instrument:
 1667|                 _tn_report = (Path(args.base) / "results"
 1668|                               / args.instrument / _run_id / f"p5_calibration_{version}.json")
 1669|             else:
 1670|                 _tn_report = (Path(args.base) / "results"
 1671|                               / f"p5_calibration_{version}.json")
 1672|             try:
 1673|                 rdata = json.loads(_tn_report.read_text())
 1674|                 rdata["tradenet"] = {
 1675|                     "model_path": str(tn_path),
 1676|                     "version":    version,
 1677|                     "status":     "trained",
 1678|                     "metrics":    tn_metrics,
 1679|                 }
 1680|                 _tn_report.write_text(json.dumps(rdata, indent=2))
 1681|                 print(f"  Report updated with TradeNet section -> {_tn_report}")
 1682|             except Exception as _patch_err:
 1683|                 log.warning("Could not patch report with TradeNet section: %s", _patch_err)
 1684|         else:
 1685|             _pass_fail("TradeNet end-to-end pipeline", False,
 1686|                        "training failed or torch not available")
 1687| 
 1688|     # ── Final summary ─────────────────────────────────────────────────────────
 1689|     W = 66
 1690|     print(f"\n{'=' * W}")
 1691|     print(f"  PHASE-5 VALIDATION COMPLETE")
 1692|     print(f"  schema={SCHEMA_VERSION}  n_features={GAUSSIAN_SCHEMA.n_features}  "
 1693|           f"source={dataset.source}")
 1694|     print(f"{'=' * W}\n")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.phase5_calibration:TradeDataset.from_opportunities  scripts/training/phase5_calibration.py:382  `def from_opportunities(`  - Load Pipeline-B opportunity logs (unbiased ground-truth labels).
- scripts.training.phase5_calibration:_apply_feature_mask  scripts/training/phase5_calibration.py:154  `def _apply_feature_mask(X: list[list[float]], keep_idx: list[int]) -> list[list[float]]:`  - Zero out features not in keep_idx. Preserves vector width so the trained
- scripts.training.phase5_calibration:audit_report  scripts/training/phase5_calibration.py:748  `def audit_report(dataset: TradeDataset) -> None:`
- scripts.training.phase5_calibration:run_calibration  scripts/training/phase5_calibration.py:623  `def run_calibration(`  - Full calibration pipeline.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- scripts.training.phase5_calibration:verify_gaussian_model  scripts/training/phase5_calibration.py:813  `def verify_gaussian_model(`  - Load saved Gaussian model from disk and run inference on test set.
- scripts.training.phase5_calibration:_pass_fail  scripts/training/phase5_calibration.py:225  `def _pass_fail(label: str, passed: bool, detail: str = "") -> None:`  - Print a PASS/FAIL line with optional detail.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- core.model_registry:get_active_gaussian  src/core/model_registry.py:1381  `def get_active_gaussian() -> Optional[str]:`
- core.model_registry:promote_gaussian  src/core/model_registry.py:1369  `def promote_gaussian(`
- scripts.training.phase5_calibration:run_tradenet_training  scripts/training/phase5_calibration.py:1004  `def run_tradenet_training(`  - Train TradeNet binary classifier on the same feature vectors as Gaussian.
- scripts.training.phase5_calibration:TradeDataset._build  scripts/training/phase5_calibration.py:507  `def _build(`
TRIVIAL (omitted, <= 4 lines): _parse_str_csv, _parse_float_csv

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.export[2], ?.print_summary[2], cls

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


============================== PACKET D-0632 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0632 (tier D) - root scripts.training.show_xauusd_gaussian_promotion:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.show_xauusd_gaussian_promotion:main  (scripts/training/show_xauusd_gaussian_promotion.py:26-125)
   26| def main() -> int:
   27|     ap = argparse.ArgumentParser(description="Show XAUUSD Gaussian promotion status")
   28|     ap.add_argument(
   29|         "--version",
   30|         default=None,
   31|         help="Registry version key (default: __active__['XAUUSD'] or primary train version)",
   32|     )
   33|     ap.add_argument(
   34|         "--registry",
   35|         default="models/gaussian_registry.json",
   36|         help="Path to gaussian_registry.json",
   37|     )
   38|     args = ap.parse_args()
   39| 
   40|     reg_path = ROOT / args.registry
   41|     if not reg_path.exists():
   42|         print(f"ERROR: registry not found: {reg_path}")
   43|         return 2
   44| 
   45|     reg = json.loads(reg_path.read_text(encoding="utf-8"))
   46|     active_map = reg.get("__active__") or {}
   47|     if not isinstance(active_map, dict):
   48|         active_map = {}
   49| 
   50|     version = args.version or active_map.get("XAUUSD")
   51|     if not version:
   52|         # fall back to any XAUUSD entry with active=true
   53|         for k, v in reg.items():
   54|             if k == "__active__" or not isinstance(v, dict):
   55|                 continue
   56|             if v.get("instrument") == "XAUUSD" and v.get("active"):
   57|                 version = k
   58|                 break
   59|     if not version:
   60|         print("Promoted: No")
   61|         print("detail: no XAUUSD active pointer and no active XAUUSD entry")
   62|         return 1
   63| 
   64|     entry = reg.get(version)
   65|     if not isinstance(entry, dict):
   66|         print("Promoted: No")
   67|         print(f"detail: version {version!r} not in registry")
   68|         return 1
   69| 
   70|     pointer_ok = active_map.get("XAUUSD") == version
   71|     entry_active = bool(entry.get("active"))
   72|     model_file = entry.get("model_file")
   73|     model_exists = False
   74|     if model_file:
   75|         mf = Path(str(model_file).replace("\\", "/"))
   76|         if not mf.is_absolute():
   77|             mf = ROOT / mf
   78|         model_exists = mf.exists()
   79| 
   80|     promoted = pointer_ok and entry_active and model_exists
   81| 
   82|     # Optional LATEST manifest
   83|     latest = ROOT / "results" / "gaussian_xauusd_train" / "LATEST.json"
   84|     latest_promoted = None
   85|     if latest.exists():
   86|         try:
   87|             m = json.loads(latest.read_text(encoding="utf-8"))
   88|             latest_promoted = (m.get("artifact") or {}).get("promoted")
   89|         except Exception:
   90|             latest_promoted = None
   91| 
   92|     # Optional journal presence (primary tracked run)
   93|     journal = (
   94|         ROOT
   95|         / "results"
   96|         / "gaussian_xauusd_train"
   97|         / "gaussian_xauusd_train_20260722T194904Z"
   98|         / "bar_semantic_journal.jsonl"
   99|     )
  100|     journal_lines = 0
  101|     if journal.exists():
  102|         with journal.open("rb") as f:
  103|             journal_lines = sum(1 for _ in f)
  104| 
  105|     print("=" * 60)
  106|     print(f"Promoted: {'Yes' if promoted else 'No'}")
  107|     print("=" * 60)
  108|     print(f"version:              {version}")
  109|     print(f"instrument:           {entry.get('instrument')}")
  110|     print(f"registry entry.active:{entry_active}")
  111|     print(f"__active__['XAUUSD']: {active_map.get('XAUUSD')}")
  112|     print(f"pointer_matches:      {pointer_ok}")
  113|     print(f"model_file:           {model_file}")
  114|     print(f"model_exists:         {model_exists}")
  115|     print(f"corr_expected_rr:     {(entry.get('metrics') or {}).get('corr_expected_rr')}")
  116|     print(f"n_train:              {(entry.get('metrics') or {}).get('n_train')}")
  117|     print(f"LATEST.artifact.promoted: {latest_promoted}")
  118|     print(f"bar_semantic_journal: {journal if journal.exists() else 'missing'}")
  119|     if journal.exists():
  120|         print(f"journal_lines:        {journal_lines}")
  121|     print("=" * 60)
  122| 
  123|     # Machine-readable one-liner for scripts
  124|     print(json.dumps({"Promoted": "Yes" if promoted else "No", "version": version}))
  125|     return 0 if promoted else 1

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


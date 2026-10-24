EPIC-86 TIER D batch 13 (wave D1): 5 flows, ~1494 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0633 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0633 (tier D) - root scripts.training.train_bitnet:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_dataset -> train -> _forward -> _relu -> _sigmoid -> _mse_grad -> _update_registry
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_bitnet:main  (scripts/training/train_bitnet.py:270-330)
  270| def main() -> None:
  271|     parser = argparse.ArgumentParser(description="Train legacy 6-input BitNet model")
  272|     parser.add_argument("--csv", nargs="+",
  273|                         default=["data/EURUSD_M15.csv",
  274|                                  "data/GBPUSD_M15.csv",
  275|                                  "data/AUDUSD_M15.csv"])
  276|     parser.add_argument("--epochs",  type=int, default=300)
  277|     parser.add_argument("--lr",      type=float, default=0.001)
  278|     parser.add_argument("--version", default=None,
  279|                         help="Version label; auto-derived from timestamp if omitted")
  280|     parser.add_argument("--out",     default=None,
  281|                         help="Output path; defaults to models/bitnet/bitnet_{version}.json")
  282|     args = parser.parse_args()
  283| 
  284|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
  285|     version  = args.version or f"legacy_{ts}"
  286|     out_path = Path(args.out) if args.out else (_ROOT / "models" / "bitnet" / f"bitnet_{version}.json")
  287|     out_path.parent.mkdir(parents=True, exist_ok=True)
  288| 
  289|     print(f"\nBitNet Training — {IN_DIM}->{H1}->{H2}->{OUT}")
  290|     print(f"Version : {version}")
  291|     print(f"Output  : {out_path}")
  292|     print(f"CSVs    : {args.csv}")
  293| 
  294|     X, y = build_dataset(args.csv)
  295|     if not X:
  296|         print("ERROR: No training samples — check CSV paths.")
  297|         sys.exit(1)
  298| 
  299|     # Balance classes by oversampling wins to match loss count
  300|     wins   = [(xi, yi) for xi, yi in zip(X, y) if yi == 1.0]
  301|     losses = [(xi, yi) for xi, yi in zip(X, y) if yi == 0.0]
  302|     print(f"  Class split — wins: {len(wins)}, losses: {len(losses)}")
  303|     if wins and losses:
  304|         import random as _rnd
  305|         _rnd.seed(42)
  306|         if len(wins) < len(losses):
  307|             wins = [_rnd.choice(wins) for _ in range(len(losses))]
  308|         else:
  309|             losses = [_rnd.choice(losses) for _ in range(len(wins))]
  310|         balanced = wins + losses
  311|         _rnd.shuffle(balanced)
  312|         X = [b[0] for b in balanced]
  313|         y = [b[1] for b in balanced]
  314|         print(f"  Balanced dataset: {len(X)} samples (50/50)")
  315| 
  316|     # Normalize features
  317|     arr = np.array(X, dtype=np.float64)
  318|     means = arr.mean(axis=0)
  319|     stds  = arr.std(axis=0) + 1e-8
  320|     X_norm = ((arr - means) / stds).tolist()
  321| 
  322|     print(f"\nTraining ({args.epochs} epochs, lr={args.lr})...")
  323|     model = train(X_norm, y, epochs=args.epochs, lr=args.lr)
  324| 
  325|     out_path.write_text(json.dumps(model, indent=2))
  326|     print(f"\nSaved: {out_path}  ({len(X)} samples, {args.epochs} epochs)")
  327| 
  328|     model_file = str(out_path.relative_to(_ROOT)).replace("\\", "/")
  329|     _update_registry(version, model_file, model, args.csv)
  330|     print(f"Registered: {version} → {_REGISTRY_PATH}")

### scripts.training.train_bitnet:build_dataset  (scripts/training/train_bitnet.py:87-151)
   87| def build_dataset(csv_paths: list[str]) -> tuple[list[list[float]], list[float]]:
   88|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   89| 
   90|     X, y = [], []
   91|     for csv_path in csv_paths:
   92|         csv_path = guard_xauusd_csv_path(csv_path)
   93|         if not Path(csv_path).exists():
   94|             print(f"  [SKIP] {csv_path} not found")
   95|             continue
   96|         from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   97|         df = _corpus_load(csv_path, sequence_check=False).frame(parse_dates=["timestamp"])
   98|         if len(df) < WARMUP + MAX_FWD + 20:
   99|             continue
  100|         try:
  101|             pipe = FeaturePipeline(df)
  102|             feat_df, _ = pipe.run()
  103|         except Exception as exc:
  104|             print(f"  [SKIP] FeaturePipeline failed for {csv_path}: {exc}")
  105|             continue
  106| 
  107|         highs  = feat_df["high"].values
  108|         lows   = feat_df["low"].values
  109|         closes = feat_df["close"].values
  110|         atrs   = feat_df["atr"].values
  111|         n      = len(feat_df)
  112| 
  113|         for i in range(WARMUP, n - MAX_FWD):
  114|             row = feat_df.iloc[i]
  115|             atr = float(row.get("atr", 0.0))
  116|             if atr <= 0:
  117|                 continue
  118| 
  119|             # Only train on candles where sweep+retest pattern present
  120|             retest_depth = float(row.get("retest_depth", 0.0))
  121|             if retest_depth <= 0.05:
  122|                 continue
  123| 
  124|             feat = [
  125|                 float(row.get("body_ratio",          0.0)),
  126|                 float(row.get("retest_depth",         0.0)),
  127|                 float(row.get("disp_strength",        0.0)),
  128|                 atr,
  129|                 float(row.get("candles_since_sweep", 0.0)),
  130|                 float(bool(float(row.get("double_sweep", 0.0)) > 0.5)),
  131|             ]
  132| 
  133|             # Simulate: bullish CRT → check if next 40 bars go up TP=atr*2 or down SL=atr
  134|             close = closes[i]
  135|             tp = close + atr * 2.0
  136|             sl = close - atr * 1.0
  137|             label = None  # timeout → excluded (ambiguous gradient)
  138|             for j in range(i + 1, min(i + MAX_FWD + 1, n)):
  139|                 if highs[j] >= tp:
  140|                     label = 1.0; break
  141|                 if lows[j] <= sl:
  142|                     label = 0.0; break
  143| 
  144|             if label is None:
  145|                 continue  # drop timeouts — no clear win/loss signal
  146| 
  147|             X.append(feat)
  148|             y.append(label)
  149| 
  150|     print(f"  Dataset: {len(X)} samples from {len(csv_paths)} CSV(s)")
  151|     return X, y

### scripts.training.train_bitnet:train  (scripts/training/train_bitnet.py:156-240)
  156| def train(
  157|     X: list[list[float]],
  158|     y: list[float],
  159|     epochs: int = 100,
  160|     lr: float = 0.005,
  161|     seed: int = 42,
  162| ) -> dict:
  163|     if not X:
  164|         raise ValueError("Empty dataset — no training samples found.")
  165| 
  166|     rng = random.Random(seed)
  167|     nprng = np.random.RandomState(seed)
  168| 
  169|     # Xavier init
  170|     def _xavier(fan_in, fan_out):
  171|         lim = math.sqrt(6.0 / (fan_in + fan_out))
  172|         return [[rng.uniform(-lim, lim) for _ in range(fan_in)] for _ in range(fan_out)]
  173| 
  174|     w1 = _xavier(IN_DIM, H1); b1 = [0.0] * H1
  175|     w2 = _xavier(H1, H2);     b2 = [0.0] * H2
  176|     wo = _xavier(H2, OUT);    bo = [0.0] * OUT
  177| 
  178|     n = len(X)
  179|     indices = list(range(n))
  180|     best_loss = float("inf")
  181|     patience_count = 0
  182|     PATIENCE = 20  # stop if no improvement for 20 epochs
  183| 
  184|     for epoch in range(1, epochs + 1):
  185|         rng.shuffle(indices)
  186|         total_loss = 0.0
  187| 
  188|         for idx in indices:
  189|             xi, yi = X[idx], y[idx]
  190|             h1, h2, pred = _forward(xi, w1, b1, w2, b2, wo, bo)
  191|             loss = (pred - yi) ** 2
  192|             total_loss += loss
  193| 
  194|             # Output layer grad (BCE-style: d(sigmoid)/d(z) = pred*(1-pred))
  195|             d_out = _mse_grad(pred, yi) * pred * (1.0 - pred)
  196|             for j in range(H2):
  197|                 wo[0][j] -= lr * d_out * h2[j]
  198|             bo[0]     -= lr * d_out
  199| 
  200|             # H2 grad
  201|             d_h2 = [d_out * wo[0][j] * (1.0 if h2[j] > 0 else 0.0) for j in range(H2)]
  202|             for j in range(H2):
  203|                 for k in range(H1):
  204|                     w2[j][k] -= lr * d_h2[j] * h1[k]
  205|                 b2[j] -= lr * d_h2[j]
  206| 
  207|             # H1 grad
  208|             d_h1 = [
  209|                 sum(d_h2[j] * w2[j][k] for j in range(H2)) * (1.0 if h1[k] > 0 else 0.0)
  210|                 for k in range(H1)
  211|             ]
  212|             for k in range(H1):
  213|                 for m in range(IN_DIM):
  214|                     w1[k][m] -= lr * d_h1[k] * xi[m]
  215|                 b1[k] -= lr * d_h1[k]
  216| 
  217|         mse = total_loss / n
  218|         if epoch % 10 == 0 or epoch == 1:
  219|             print(f"  Epoch {epoch:3d}/{epochs}  MSE={mse:.4f}")
  220| 
  221|         # Early stopping
  222|         if mse < best_loss - 1e-5:
  223|             best_loss = mse
  224|             patience_count = 0
  225|         else:
  226|             patience_count += 1
  227|             if patience_count >= PATIENCE:
  228|                 print(f"  Early stop at epoch {epoch} (no improvement for {PATIENCE} epochs)")
  229|                 break
  230| 
  231|     return {
  232|         "schema":       "legacy_6input",
  233|         "architecture": f"{IN_DIM}->{H1}->{H2}->{OUT}",
  234|         "trained_on":   n,
  235|         "epochs":       epochs,
  236|         "feature_order": FEATURE_KEYS,
  237|         "layer1_w": w1, "layer1_b": b1,
  238|         "layer2_w": w2, "layer2_b": b2,
  239|         "out_w":    wo, "out_b":    bo,
  240|     }

### scripts.training.train_bitnet:_forward  (scripts/training/train_bitnet.py:71-78)
   71| def _forward(x: list[float], w1, b1, w2, b2, wo, bo) -> tuple[list, list, float]:
   72|     h1 = [_relu(sum(xi * wij for xi, wij in zip(x, row)) + bj)
   73|           for row, bj in zip(w1, b1)]
   74|     h2 = [_relu(sum(hi * wij for hi, wij in zip(h1, row)) + bj)
   75|           for row, bj in zip(w2, b2)]
   76|     raw = sum(hi * wij for hi, wij in zip(h2, wo[0])) + bo[0]
   77|     out = _sigmoid(raw)
   78|     return h1, h2, out

### scripts.training.train_bitnet:_update_registry  (scripts/training/train_bitnet.py:248-267)
  248| def _update_registry(version: str, model_file: str, model: dict, csv_paths: list[str]) -> None:
  249|     _REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
  250|     registry: dict = {}
  251|     if _REGISTRY_PATH.exists():
  252|         registry = json.loads(_REGISTRY_PATH.read_text())
  253|     # Mark all existing entries inactive before adding the new active one
  254|     for entry in registry.values():
  255|         entry["active"] = False
  256|     registry[version] = {
  257|         "version":       version,
  258|         "model_file":    model_file,
  259|         "schema":        model.get("schema", "legacy_6input"),
  260|         "architecture":  model.get("architecture"),
  261|         "feature_order": model.get("feature_order", []),
  262|         "trained_on":    model.get("trained_on", 0),
  263|         "trained_at":    datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  264|         "csv_paths":     csv_paths,
  265|         "active":        True,
  266|     }
  267|     _REGISTRY_PATH.write_text(json.dumps(registry, indent=2))
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _relu, _sigmoid, _mse_grad

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], _xavier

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


============================== PACKET D-0636#1/4 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0636#1/4 (tier D) - root scripts.training.train_gaussian_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_file -> build_training_units -> _cost_rr -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_gaussian_xauusd:main  (scripts/training/train_gaussian_xauusd.py:531-994)  [WINDOW 531-880 of a 464-line function: names defined above line 531 are out of view - list them under Need to see, do not guess]
  531| def main() -> int:
  532|     from data_ingestion.xauusd_phase1_candidate import (
  533|         PHASE1_SHA256,
  534|         PHASE1_STATUS,
  535|         guard_xauusd_csv_path,
  536|     )
  537|     from features.feature_pipeline import FeaturePipeline
  538|     from features.feature_schema import (
  539|         CANONICAL_FEATURE_DIM,
  540|         CANONICAL_FEATURE_ORDER,
  541|         FEATURE_ORDER_HASH,
  542|         GAUSSIAN_SCHEMA,
  543|         SCHEMA_HASH,
  544|         SCHEMA_V3_FEATURE_DIM,
  545|     )
  546|     from features.dataset_builder import rr_to_class
  547|     from training.trainer import (
  548|         train_gaussian,
  549|         cross_val_gaussian,
  550|         save_gaussian_model,
  551|         MIN_GAUSSIAN_SAMPLES,
  552|         load_gaussian_model,
  553|     )
  554|     from features.gaussian_schema_contract import extract_model_feature_vector
  555|     from training.bar_semantic_tracker import (
  556|         SCHEMA_VERSION as BAR_SEM_SCHEMA,
  557|         BarSemanticTracker,
  558|         Kind,
  559|         ReasonCode,
  560|     )
  561| 
  562|     run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  563|     version = f"xauusd_nb_{run_ts}"
  564|     run_id = f"gaussian_xauusd_train_{run_ts}"
  565| 
  566|     model_dir = ROOT / "models" / "XAUUSD" / run_ts
  567|     out_dir = ROOT / "results" / "gaussian_xauusd_train" / run_id
  568|     model_dir.mkdir(parents=True, exist_ok=True)
  569|     out_dir.mkdir(parents=True, exist_ok=True)
  570| 
  571|     journal_path = out_dir / "bar_semantic_journal.jsonl"
  572|     tracker = BarSemanticTracker(
  573|         run_id=run_id,
  574|         instrument=INSTRUMENT,
  575|         path=journal_path,
  576|         total_bars=0,  # set after corpus load
  577|         every_bar=False,  # interesting bars + heartbeats (LLM-dense, not 47k noise)
  578|         heartbeat_every=HEARTBEAT_EVERY,
  579|         phase="init",
  580|     ).open()
  581| 
  582|     # ── corpus ──────────────────────────────────────────────────────────
  583|     corpus = Path(guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", INSTRUMENT))
  584|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  585|     df = _corpus_load(corpus, sequence_check=False).frame()
  586|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  587|     corpus_sha = _sha256_file(corpus)
  588|     tracker.total_bars = len(df)
  589|     print(f"corpus rows={len(df)} {df.timestamp.iloc[0]} .. {df.timestamp.iloc[-1]}")
  590|     print(f"sha={corpus_sha[:16]}... status={PHASE1_STATUS}")
  591|     print(f"bar_semantic journal → {journal_path} (schema {BAR_SEM_SCHEMA})")
  592| 
  593|     end = df["timestamp"].max()
  594|     eval_start = end - pd.DateOffset(months=2)
  595|     print(f"eval window start (holdout)={eval_start} end={end}")
  596| 
  597|     # ── features ────────────────────────────────────────────────────────
  598|     tracker.set_phase("feature_pipeline")
  599|     print("FeaturePipeline on full corpus...")
  600|     pipe = FeaturePipeline(df)
  601|     enriched, vectors = pipe.run()
  602|     print(f"enriched={len(enriched)} vectors={vectors.shape}")
  603|     tracker.emit(
  604|         Kind.NOTE,
  605|         ReasonCode.OPERATOR_NOTE,
  606|         bar_index=-1,
  607|         timestamp=None,
  608|         extra={
  609|             "note": (
  610|                 f"FeaturePipeline complete: enriched={len(enriched)} "
  611|                 f"vectors={list(vectors.shape)} dim={CANONICAL_FEATURE_DIM}."
  612|             ),
  613|         },
  614|         force=True,
  615|     )
  616| 
  617|     feature_order = list(CANONICAL_FEATURE_ORDER)
  618|     assert len(feature_order) == CANONICAL_FEATURE_DIM
  619| 
  620|     # Production SL/TP mults
  621|     sl_mult = DEFAULT_SL_ATR_MULT
  622|     tp_mult = DEFAULT_TP_ATR_MULT
  623|     try:
  624|         from config_layer.production_config import get_prod_section
  625| 
  626|         crt = get_prod_section("crt_engine")
  627|         tp_mult = float(crt.get("tp1_atr_multiplier", tp_mult))
  628|         # atr_min_displacement is displacement threshold not SL; prefer 1.0 SL
  629|         sl_mult = 1.0
  630|         print(f"tp1_atr_multiplier={tp_mult} sl_atr_mult={sl_mult}")
  631|     except Exception as e:
  632|         print(f"config soft-fail: {e}")
  633| 
  634|     # ── build labeled units (train period only) ─────────────────────────
  635|     print("Building CRT-SWEEP + forward_walk labels (train period)...")
  636|     print(
  637|         f"[BAR_SEM] heartbeats every {HEARTBEAT_EVERY} bars; "
  638|         "interesting events (state change / sweep / label / skip) always logged"
  639|     )
  640|     try:
  641|         units, unit_meta = build_training_units(
  642|             df,
  643|             enriched,
  644|             feature_order,
  645|             train_end_ts=eval_start,
  646|             sl_atr_mult=sl_mult,
  647|             tp_atr_mult=tp_mult,
  648|             tracker=tracker,
  649|         )
  650|     except Exception:
  651|         tracker.close()
  652|         raise
  653|     print(f"units={len(units)} meta_skips={unit_meta.get('skips')}")
  654| 
  655|     if len(units) < MIN_GAUSSIAN_SAMPLES:
  656|         print(
  657|             f"WARNING: only {len(units)} units < MIN_GAUSSIAN_SAMPLES={MIN_GAUSSIAN_SAMPLES}"
  658|         )
  659|         tracker.emit(
  660|             Kind.NOTE,
  661|             ReasonCode.OPERATOR_NOTE,
  662|             bar_index=-1,
  663|             timestamp=None,
  664|             extra={
  665|                 "note": (
  666|                     f"Insufficient training units: {len(units)} < "
  667|                     f"{MIN_GAUSSIAN_SAMPLES}; skips={unit_meta.get('skips')}"
  668|                 ),
  669|             },
  670|             force=True,
  671|         )
  672|         tracker.close()
  673|         raise SystemExit(
  674|             f"Insufficient training units: {len(units)} < {MIN_GAUSSIAN_SAMPLES}. "
  675|             f"skips={unit_meta.get('skips')}"
  676|         )
  677| 
  678|     # Sort temporal
  679|     units.sort(key=lambda u: u["timestamp"])
  680|     X = [u["feature_vec"] for u in units]
  681|     y_rr = [float(u["y_rr"]) for u in units]
  682|     y_cls = [rr_to_class(r) for r in y_rr]
  683|     class_counts = Counter(y_cls)
  684| 
  685|     # Persist dataset
  686|     ds_path = model_dir / "train_dataset.jsonl"
  687|     with ds_path.open("w", encoding="utf-8") as f:
  688|         for u in units:
  689|             row = {k: v for k, v in u.items() if k != "feature_vec"}
  690|             row["feature_vec"] = u["feature_vec"]
  691|             f.write(json.dumps(row) + "\n")
  692| 
  693|     # ── train ───────────────────────────────────────────────────────────
  694|     tracker.set_phase("train_gaussian_nb")
  695|     print(f"train_gaussian n={len(X)} class_counts={dict(class_counts)}")
  696|     model, scaler, train_metrics = train_gaussian(X, y_rr, train_ratio=0.70)
  697|     cv_result = cross_val_gaussian(X, y_rr)
  698|     print(f"train_metrics={train_metrics}")
  699|     print(f"cv={ {k: cv_result.get(k) for k in ('stable','corr_mean','corr_std','n_folds') if k in cv_result or True} }")
  700| 
  701|     # ── save artifact ───────────────────────────────────────────────────
  702|     model_name = f"XAUUSD/{run_ts}/gaussian_{version}.json"
  703|     model_path = save_gaussian_model(
  704|         model,
  705|         scaler,
  706|         {
  707|             **train_metrics,
  708|             "cv_stable": cv_result.get("stable"),
  709|             "cv_corr_mean": cv_result.get("corr_mean"),
  710|             "cv_corr_std": cv_result.get("corr_std"),
  711|             "instrument": INSTRUMENT,
  712|             "entry_definition": unit_meta["entry_definition"],
  713|             "label_definition": unit_meta["label_definition"],
  714|             "n_units_total": len(units),
  715|             "class_counts": dict(class_counts),
  716|             "cost_bps": COST_BPS,
  717|             "exit_model": EXIT_MODEL,
  718|             "max_forward": MAX_FORWARD,
  719|             "sl_atr_mult": sl_mult,
  720|             "tp_atr_mult": tp_mult,
  721|             "holdout_eval_start": str(eval_start),
  722|             "canonical_note": (
  723|                 f"Trained on live CANONICAL dim={CANONICAL_FEATURE_DIM} (v4). "
  724|                 f"Pre-v4 '38' = SCHEMA_V3_FEATURE_DIM={SCHEMA_V3_FEATURE_DIM}."
  725|             ),
  726|         },
  727|         name=model_name,
  728|         feature_schema=list(feature_order),
  729|     )
  730|     # Ensure feature_schema_resolved path works on load (name-anchored)
  731|     print(f"saved model → {model_path}")
  732| 
  733|     # Register under gaussian_registry WITHOUT promote (append inactive entry)
  734|     registry_note = None
  735|     try:
  736|         from core.model_registry import register_gaussian
  737| 
  738|         register_gaussian(
  739|             version=version,
  740|             model_file=str(model_path).replace("\\", "/"),
  741|             feature_schema=list(feature_order),
  742|             metrics={
  743|                 **train_metrics,
  744|                 "instrument": INSTRUMENT,
  745|                 "n_units": len(units),
  746|             },
  747|             instrument=INSTRUMENT,
  748|         )
  749|         # Force active=false if register sets active
  750|         reg_path = ROOT / "models" / "gaussian_registry.json"
  751|         reg = json.loads(reg_path.read_text(encoding="utf-8"))
  752|         if version in reg and isinstance(reg[version], dict):
  753|             reg[version]["active"] = False
  754|             reg[version]["instrument"] = INSTRUMENT
  755|             reg[version]["note"] = (
  756|                 "XAUUSD research train; NOT promoted; removed_selector stays heuristic"
  757|             )
  758|             reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
  759|         registry_note = f"registered inactive version={version}"
  760|     except Exception as e:
  761|         registry_note = f"registry soft-fail: {type(e).__name__}: {e}"
  762|         print(registry_note)
  763| 
  764|     # ── evaluate on 2m window (every bar) ───────────────────────────────
  765|     tracker.set_phase("eval_2m_scores")
  766|     print("Evaluating on trailing 2m window (every bar)...")
  767|     # reload to exercise load path (save_gaussian_model may return a relative path
  768|     # already under models/ — never assume absolute for Path.relative_to).
  769|     mp = Path(model_path)
  770|     if mp.is_absolute():
  771|         try:
  772|             rel = str(mp.resolve().relative_to((ROOT / "models").resolve())).replace(
  773|                 "\\", "/"
  774|             )
  775|         except ValueError:
  776|             # Fall back: strip a leading models/ segment if present
  777|             s = str(mp).replace("\\", "/")
  778|             rel = s.split("/models/", 1)[-1] if "/models/" in s else s
  779|     else:
  780|         rel = str(mp).replace("\\", "/")
  781|         if rel.startswith("models/"):
  782|             rel = rel[len("models/") :]
  783|     model2, scaler2, meta2 = load_gaussian_model(rel)
  784|     resolved = list(meta2.get("feature_schema_resolved") or feature_order)
  785| 
  786|     enr_ts = pd.to_datetime(enriched["timestamp"])
  787|     enr_mask = (enr_ts >= eval_start) & (enr_ts <= end)
  788|     window_df = enriched.loc[enr_mask].reset_index(drop=True)
  789|     print(f"eval bars={len(window_df)} {window_df.timestamp.iloc[0]} .. {window_df.timestamp.iloc[-1]}")
  790| 
  791|     cols = [c for c in feature_order if c in window_df.columns]
  792|     records = window_df[cols].to_dict(orient="records")
  793|     timestamps = [str(t) for t in window_df["timestamp"].tolist()]
  794| 
  795|     scores = np.full(len(records), np.nan)
  796|     expected_rrs = np.full(len(records), np.nan)
  797|     confs = np.full(len(records), np.nan)
  798|     exceptions = 0
  799|     first_err = None
  800|     # Progress heartbeats during eval (reuse tracker heartbeat cadence)
  801|     eval_hb = max(HEARTBEAT_EVERY // 2, 100)
  802|     for i, feat in enumerate(records):
  803|         try:
  804|             vec = extract_model_feature_vector(feat, resolved)
  805|             if len(vec) != model2.n_features:
  806|                 exceptions += 1
  807|                 continue
  808|             scaled = scaler2.transform_one(vec)
  809|             err, conf, _probs = model2.predict_expected_rr(scaled)
  810|             sc = 1.0 / (1.0 + math.exp(-float(err)))
  811|             scores[i] = max(0.0, min(1.0, sc))
  812|             expected_rrs[i] = float(err)
  813|             confs[i] = float(conf)
  814|         except Exception as e:
  815|             exceptions += 1
  816|             if first_err is None:
  817|                 first_err = f"{type(e).__name__}: {e}"
  818|             tracker.emit(
  819|                 Kind.EVAL_SCORE,
  820|                 ReasonCode.SCORE_FAIL,
  821|                 bar_index=i,
  822|                 timestamp=timestamps[i] if i < len(timestamps) else None,
  823|                 extra={"error_type": type(e).__name__, "error_msg": str(e)[:200]},
  824|             )
  825|         if (i + 1) % eval_hb == 0 or (i + 1) == len(records):
  826|             tracker.emit(
  827|                 Kind.PROGRESS,
  828|                 ReasonCode.HEARTBEAT,
  829|                 bar_index=i,
  830|                 timestamp=timestamps[i] if i < len(timestamps) else None,
  831|                 extra={
  832|                     "note": f"eval progress {i+1}/{len(records)}",
  833|                     "n_streamed": i + 1,
  834|                     "total_bars": len(records),
  835|                 },
  836|                 force=True,
  837|             )
  838| 
  839|     scores_csv = out_dir / f"eval_scores_2m_{run_ts}.csv"
  840|     pd.DataFrame(
  841|         {
  842|             "timestamp": timestamps,
  843|             f"score_{version}": [
  844|                 None if not np.isfinite(x) else round(float(x), 6) for x in scores
  845|             ],
  846|             f"expected_rr_{version}": [
  847|                 None if not np.isfinite(x) else round(float(x), 6) for x in expected_rrs
  848|             ],
  849|             f"confidence_{version}": [
  850|                 None if not np.isfinite(x) else round(float(x), 6) for x in confs
  851|             ],
  852|         }
  853|     ).to_csv(scores_csv, index=False)
  854| 
  855|     # ── manifests ───────────────────────────────────────────────────────
  856|     train_manifest = {
  857|         "run_id": run_id,
  858|         "timestamp_utc": run_ts,
  859|         "version": version,
  860|         "task": "Train GaussianNB on frozen XAUUSD + eval trailing 2m",
  861|         "authority": (
  862|             "RESEARCH ARTIFACT ONLY — not promoted; removed_selector stays heuristic; "
  863|             "no economic claim"
  864|         ),
  865|         "instrument": INSTRUMENT,
  866|         "corpus": {
  867|             "path": str(corpus).replace("\\", "/"),
  868|             "sha256": corpus_sha,
  869|             "phase1_pin": PHASE1_SHA256,
  870|             "phase1_status": PHASE1_STATUS,
  871|             "rows": int(len(df)),
  872|             "range": [str(df.timestamp.iloc[0]), str(df.timestamp.iloc[-1])],
  873|         },
  874|         "feature_schema": {
  875|             "live_canonical_dim": CANONICAL_FEATURE_DIM,
  876|             "schema_v3_dim_historical_38": SCHEMA_V3_FEATURE_DIM,
  877|             "used_dim": len(feature_order),
  878|             "feature_order": feature_order,
  879|             "feature_order_hash": FEATURE_ORDER_HASH,
  880|             "schema_hash": SCHEMA_HASH,
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
- training.trainer:train_gaussian  src/training/trainer.py:295  `def train_gaussian(`  - Train a GaussianNBModel on the full dataset.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- training.bar_semantic_tracker:BarSemanticTracker.set_phase  src/training/bar_semantic_tracker.py:268  `def set_phase(self, phase: str) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.emit[11], ?.frame[2], ?.from_production[2], ?.push[6], ?.sha256[2], ?.stream[2], ?.summary[12], config_layer.config_builder.ConfigBuilder, research.contracts.Signal, training.bar_semantic_tracker.BarSemanticTracker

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


============================== PACKET D-0636#2/4 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0636#2/4 (tier D) - root scripts.training.train_gaussian_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_file -> build_training_units -> _cost_rr -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_gaussian_xauusd:main  (scripts/training/train_gaussian_xauusd.py:531-994)  [WINDOW 851-994 of a 464-line function: names defined above line 851 are out of view - list them under Need to see, do not guess]
  531| def main() -> int:
  532|     from data_ingestion.xauusd_phase1_candidate import (
  533|         PHASE1_SHA256,
  534|         PHASE1_STATUS,
  535|         guard_xauusd_csv_path,
  536|     )
  537|     from features.feature_pipeline import FeaturePipeline
  ...
  851|             ],
  852|         }
  853|     ).to_csv(scores_csv, index=False)
  854| 
  855|     # ── manifests ───────────────────────────────────────────────────────
  856|     train_manifest = {
  857|         "run_id": run_id,
  858|         "timestamp_utc": run_ts,
  859|         "version": version,
  860|         "task": "Train GaussianNB on frozen XAUUSD + eval trailing 2m",
  861|         "authority": (
  862|             "RESEARCH ARTIFACT ONLY — not promoted; removed_selector stays heuristic; "
  863|             "no economic claim"
  864|         ),
  865|         "instrument": INSTRUMENT,
  866|         "corpus": {
  867|             "path": str(corpus).replace("\\", "/"),
  868|             "sha256": corpus_sha,
  869|             "phase1_pin": PHASE1_SHA256,
  870|             "phase1_status": PHASE1_STATUS,
  871|             "rows": int(len(df)),
  872|             "range": [str(df.timestamp.iloc[0]), str(df.timestamp.iloc[-1])],
  873|         },
  874|         "feature_schema": {
  875|             "live_canonical_dim": CANONICAL_FEATURE_DIM,
  876|             "schema_v3_dim_historical_38": SCHEMA_V3_FEATURE_DIM,
  877|             "used_dim": len(feature_order),
  878|             "feature_order": feature_order,
  879|             "feature_order_hash": FEATURE_ORDER_HASH,
  880|             "schema_hash": SCHEMA_HASH,
  881|             "gaussian_schema_n_features": GAUSSIAN_SCHEMA.n_features,
  882|             "gaussian_schema_version": GAUSSIAN_SCHEMA.version,
  883|             "note": (
  884|                 "User wording 'canonical 38' maps to pre-v4 docs; this train uses "
  885|                 "current production canonical order (39-dim v4)."
  886|             ),
  887|         },
  888|         "labels": unit_meta,
  889|         "bar_semantic_journal": {
  890|             "schema_version": BAR_SEM_SCHEMA,
  891|             "path": str(journal_path).replace("\\", "/"),
  892|             "purpose": (
  893|                 "Per-bar semantic journal for operator progress + later LLM explanations. "
  894|                 "reason_code is authoritative; narrative is a deterministic template render."
  895|             ),
  896|             "every_bar": False,
  897|             "heartbeat_every": HEARTBEAT_EVERY,
  898|             "llm_contract": (
  899|                 "Explainer must ground claims in reason_code + payload; "
  900|                 "must not invent causes not present in the journal."
  901|             ),
  902|         },
  903|         "dataset": {
  904|             "n_units": len(units),
  905|             "class_counts": dict(class_counts),
  906|             "y_rr_stats": _stats(y_rr),
  907|             "dataset_path": str(ds_path).replace("\\", "/"),
  908|             "temporal_holdout_start": str(eval_start),
  909|         },
  910|         "training": {
  911|             "metrics": train_metrics,
  912|             "cv": {
  913|                 "stable": cv_result.get("stable"),
  914|                 "corr_mean": cv_result.get("corr_mean"),
  915|                 "corr_std": cv_result.get("corr_std"),
  916|                 "n_folds": cv_result.get("n_folds"),
  917|                 "fold_corrs": cv_result.get("fold_corrs"),
  918|             },
  919|             "min_gaussian_samples": MIN_GAUSSIAN_SAMPLES,
  920|         },
  921|         "artifact": {
  922|             "model_path": str(model_path).replace("\\", "/"),
  923|             "model_sha256": _sha256_file(Path(model_path)),
  924|             "n_features": model.n_features,
  925|             "registry_note": registry_note,
  926|             "promoted": False,
  927|             "active": False,
  928|         },
  929|         "evaluation_2m": {
  930|             "window_start": str(eval_start),
  931|             "window_end": str(end),
  932|             "n_bars": len(records),
  933|             "ts_first": timestamps[0] if timestamps else None,
  934|             "ts_last": timestamps[-1] if timestamps else None,
  935|             "exceptions": exceptions,
  936|             "first_error": first_err,
  937|             "score_stats": _stats(scores),
  938|             "expected_rr_stats": _stats(expected_rrs),
  939|             "confidence_stats": _stats(confs),
  940|             "scores_csv": str(scores_csv).replace("\\", "/"),
  941|             "named_export_file": (
  942|                 "data/XAUUSD_W2026-03-23-to-2026-05-21.csv  # same 2m window family"
  943|             ),
  944|         },
  945|         "paired_with": [
  946|             "results/gaussian_xauusd_2m/gaussian_xauusd_2m_LATEST.json",
  947|             "results/zonegate_xauusd_2m/zonegate_xauusd_2m_LATEST.json",
  948|             "results/rr_xauusd_2m/rr_xauusd_2m_LATEST.json",
  949|         ],
  950|         "interpretation_guardrails": [
  951|             "Not promoted; live removed_selector remains heuristic (F-060 path).",
  952|             "Entry universe = CRT SWEEP (spine TRADE_OPENED starved on XAUUSD).",
  953|             "Labels = forward_walk(intrabar_fixed)+12bps — governing research exit, "
  954|             "not F-022 stream rr_achieved.",
  955|             "No economic authority; descriptive train/eval only.",
  956|             f"Feature dim = {CANONICAL_FEATURE_DIM} (live v4), not historical 38.",
  957|             "Bar semantic journal is observational; LLM explainers must not invent "
  958|             "causes beyond reason_code + payload.",
  959|         ],
  960|     }
  961| 
  962|     journal_summary = tracker.close()
  963|     train_manifest["bar_semantic_journal"]["summary"] = journal_summary
  964| 
  965|     man_path = out_dir / f"train_eval_manifest_{run_ts}.json"
  966|     latest = ROOT / "results" / "gaussian_xauusd_train" / "LATEST.json"
  967|     latest.parent.mkdir(parents=True, exist_ok=True)
  968|     for p in (man_path, latest):
  969|         p.write_text(json.dumps(train_manifest, indent=2, default=str), encoding="utf-8")
  970| 
  971|     print("--- DONE ---")
  972|     print(f"model:    {model_path}")
  973|     print(f"dataset:  {ds_path}")
  974|     print(f"manifest: {man_path}")
  975|     print(f"scores:   {scores_csv}")
  976|     print(f"journal:  {journal_path}")
  977|     print(f"latest:   {latest}")
  978|     print(
  979|         json.dumps(
  980|             {
  981|                 "n_train_units": len(units),
  982|                 "class_counts": dict(class_counts),
  983|                 "train_metrics": train_metrics,
  984|                 "eval_score_stats": _stats(scores),
  985|                 "eval_exceptions": exceptions,
  986|                 "model_path": str(model_path),
  987|                 "bar_semantic_events": journal_summary.get("n_events"),
  988|                 "bar_semantic_rate": journal_summary.get("rate_bars_per_s"),
  989|             },
  990|             indent=2,
  991|             default=str,
  992|         )
  993|     )
  994|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
- training.trainer:train_gaussian  src/training/trainer.py:295  `def train_gaussian(`  - Train a GaussianNBModel on the full dataset.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- training.bar_semantic_tracker:BarSemanticTracker.set_phase  src/training/bar_semantic_tracker.py:268  `def set_phase(self, phase: str) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.emit[11], ?.frame[2], ?.from_production[2], ?.push[6], ?.sha256[2], ?.stream[2], ?.summary[12], config_layer.config_builder.ConfigBuilder, research.contracts.Signal, training.bar_semantic_tracker.BarSemanticTracker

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


============================== PACKET D-0636#3/4 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0636#3/4 (tier D) - root scripts.training.train_gaussian_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_file -> build_training_units -> _cost_rr -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_gaussian_xauusd:build_training_units  (scripts/training/train_gaussian_xauusd.py:142-528)  [WINDOW 142-491 of a 387-line function: names defined above line 142 are out of view - list them under Need to see, do not guess]
  142| def build_training_units(
  143|     df: pd.DataFrame,
  144|     enriched: pd.DataFrame,
  145|     feature_order: list[str],
  146|     *,
  147|     train_end_ts: pd.Timestamp,
  148|     sl_atr_mult: float,
  149|     tp_atr_mult: float,
  150|     tracker: Any = None,
  151| ) -> tuple[list[dict], dict]:
  152|     """CRT SWEEP → forward_walk labels with canonical features at entry bar.
  153| 
  154|     When ``tracker`` is a BarSemanticTracker, every interesting bar decision is
  155|     journaled with a stable reason_code + LLM narrative seed.
  156|     """
  157|     from config_layer.crt_engine_v2 import CRTEngine
  158|     from config_layer.config_builder import ConfigBuilder
  159|     from config_layer.production_config import get_prod_section
  160|     from runtime.backtest_v2 import HTFBuilder, CandleLoader
  161|     from research.contracts import Signal
  162|     from research.measurement.forward_walk import forward_walk
  163|     from training.bar_semantic_tracker import ReasonCode
  164| 
  165|     crt_cfg = ConfigBuilder().build(instrument=INSTRUMENT)
  166|     engine = CRTEngine.from_production(crt_cfg)
  167| 
  168|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
  169| 
  170|     corpus_path = guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", INSTRUMENT)
  171|     loader = CandleLoader(str(corpus_path), instrument=INSTRUMENT)
  172|     htf_n = 4
  173|     try:
  174|         htf_n = int(get_prod_section("backtest").get("htf_candles_per_range", 4))
  175|     except Exception:
  176|         pass
  177|     htf = HTFBuilder(candles_per_htf=htf_n, instrument=INSTRUMENT)
  178| 
  179|     # Map timestamp → enriched feature row index (after pipeline drop)
  180|     enr = enriched.copy()
  181|     enr["timestamp"] = pd.to_datetime(enr["timestamp"])
  182|     ts_to_enr = {pd.Timestamp(t): i for i, t in enumerate(enr["timestamp"])}
  183| 
  184|     # Pre-build bar list for forward_walk future slices
  185|     raw_ts = pd.to_datetime(df["timestamp"])
  186|     bars: list[Bar] = []
  187|     for i in range(len(df)):
  188|         bars.append(
  189|             Bar(
  190|                 index=i,
  191|                 timestamp=raw_ts.iloc[i].to_pydatetime()
  192|                 if hasattr(raw_ts.iloc[i], "to_pydatetime")
  193|                 else raw_ts.iloc[i],
  194|                 open=float(df.iloc[i]["open"]),
  195|                 high=float(df.iloc[i]["high"]),
  196|                 low=float(df.iloc[i]["low"]),
  197|                 close=float(df.iloc[i]["close"]),
  198|                 volume=float(df.iloc[i].get("volume", 0.0) or 0.0),
  199|             )
  200|         )
  201| 
  202|     units: list[dict] = []
  203|     skips: Counter = Counter()
  204|     event_counts: Counter = Counter()
  205| 
  206|     # Warmup / init CRT via HTF seeds when available
  207|     initialised = False
  208|     warmup_n = 30
  209|     try:
  210|         bc = get_prod_section("backtest")
  211|         warmup_n = int(bc.get("warmup_candles", 30))
  212|     except Exception:
  213|         pass
  214| 
  215|     if tracker is not None:
  216|         tracker.set_phase("label_build_crt_sweep")
  217|         tracker.total_bars = len(df)
  218| 
  219|     n_streamed = 0
  220|     prev_state = None
  221|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  222|     _bar_frame = BarFeatureFrame.from_csv(str(loader.filepath))
  223|     for candle in loader.stream():
  224|         n_streamed += 1
  225|         htf.push(candle)
  226| 
  227|         ts_raw = getattr(candle, "timestamp", None)
  228|         if ts_raw is None and isinstance(candle, dict):
  229|             ts_raw = candle.get("timestamp")
  230|         # Stream ordinal is the reliable progress index; candle.index is often unset/0.
  231|         bar_idx_guess = n_streamed - 1
  232|         _ci = getattr(candle, "index", None)
  233|         if _ci is not None:
  234|             try:
  235|                 _ci_i = int(_ci)
  236|                 if _ci_i > 0:
  237|                     bar_idx_guess = _ci_i
  238|             except (TypeError, ValueError):
  239|                 pass
  240| 
  241|         if n_streamed < warmup_n:
  242|             if tracker is not None:
  243|                 tracker.on_streamed_bar(
  244|                     bar_index=int(bar_idx_guess),
  245|                     timestamp=ts_raw,
  246|                     crt_state=None,
  247|                     crt_event=None,
  248|                     is_warmup=True,
  249|                     warmup_n=warmup_n,
  250|                 )
  251|             continue
  252|         if not initialised:
  253|             seeds = htf.seed_candles()
  254|             if seeds:
  255|                 try:
  256|                     engine.initialise_range(seeds, htf.current_htf_id, "UNKNOWN")
  257|                 except Exception:
  258|                     pass
  259|                 initialised = True
  260|             else:
  261|                 continue
  262| 
  263|         try:
  264|             out = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  265|         except Exception as exc:
  266|             skips["crt_exception"] += 1
  267|             if tracker is not None:
  268|                 tracker.on_crt_exception(
  269|                     bar_index=int(bar_idx_guess),
  270|                     timestamp=ts_raw,
  271|                     error=exc,
  272|                 )
  273|             continue
  274| 
  275|         st = getattr(getattr(engine, "state", None), "current_state", None)
  276|         st_name = getattr(st, "name", str(st) if st is not None else "")
  277|         if st_name:
  278|             event_counts[f"ST:{st_name}"] += 1
  279| 
  280|         # Prefer explicit SWEEP events from process_candle / nested events
  281|         events = []
  282|         crt_event_name = None
  283|         if isinstance(out, dict):
  284|             ev = out.get("event") or out.get("event_type") or out.get("status")
  285|             crt_event_name = str(ev) if ev is not None else None
  286|             if ev:
  287|                 events.append(out)
  288|             for e in out.get("events") or []:
  289|                 if isinstance(e, dict):
  290|                     events.append(e)
  291|             if ev:
  292|                 event_counts[f"EV:{ev}"] = event_counts.get(f"EV:{ev}", 0) + 1
  293| 
  294|         if tracker is not None:
  295|             tracker.on_streamed_bar(
  296|                 bar_index=int(bar_idx_guess),
  297|                 timestamp=ts_raw,
  298|                 crt_state=st_name or None,
  299|                 crt_event=crt_event_name,
  300|                 is_warmup=False,
  301|                 warmup_n=warmup_n,
  302|             )
  303| 
  304|         is_sweep = False
  305|         direction = None
  306|         for e in events:
  307|             ename = str(e.get("event") or e.get("event_type") or e.get("status") or "").upper()
  308|             if "SWEEP" in ename:
  309|                 is_sweep = True
  310|                 d = e.get("direction") or (e.get("metadata") or {}).get("direction")
  311|                 if d is not None:
  312|                     direction = str(d).lower()
  313| 
  314|         # State edge: first bar entering SWEEP
  315|         if not is_sweep and st_name == "SWEEP" and prev_state != "SWEEP":
  316|             is_sweep = True
  317|         prev_state = st_name
  318| 
  319|         if is_sweep and direction is None:
  320|             d = getattr(getattr(engine, "state", None), "direction", None)
  321|             if d is not None:
  322|                 direction = str(getattr(d, "name", d)).lower()
  323|             for attr in ("sweep_direction", "trade_direction", "bias"):
  324|                 if direction in ("long", "short"):
  325|                     break
  326|                 v = getattr(getattr(engine, "state", None), attr, None)
  327|                 if v is not None:
  328|                     direction = str(getattr(v, "name", v)).lower()
  329| 
  330|         if direction is not None:
  331|             if "long" in direction or direction in ("buy", "bull", "1"):
  332|                 direction = "long"
  333|             elif "short" in direction or direction in ("sell", "bear", "-1"):
  334|                 direction = "short"
  335| 
  336|         if not is_sweep:
  337|             continue
  338| 
  339|         # From here: SWEEP candidate path (always journal)
  340|         ts = pd.Timestamp(ts_raw)
  341|         if tracker is not None:
  342|             tracker.on_sweep_candidate(
  343|                 bar_index=int(bar_idx_guess),
  344|                 timestamp=ts,
  345|                 crt_state=st_name or None,
  346|                 direction=direction if direction in ("long", "short") else None,
  347|             )
  348| 
  349|         if direction not in ("long", "short"):
  350|             skips["no_direction"] += 1
  351|             if tracker is not None:
  352|                 tracker.on_label_skip(
  353|                     ReasonCode.NO_DIRECTION,
  354|                     bar_index=int(bar_idx_guess),
  355|                     timestamp=ts,
  356|                     crt_state=st_name or None,
  357|                 )
  358|             continue
  359| 
  360|         if ts >= train_end_ts:
  361|             skips["in_holdout_window"] += 1
  362|             if tracker is not None:
  363|                 tracker.on_label_skip(
  364|                     ReasonCode.IN_HOLDOUT_WINDOW,
  365|                     bar_index=int(bar_idx_guess),
  366|                     timestamp=ts,
  367|                     crt_state=st_name or None,
  368|                     direction=direction,
  369|                     extra={"holdout_start": str(train_end_ts)},
  370|                 )
  371|             continue
  372| 
  373|         idx = getattr(candle, "index", None)
  374|         if idx is None:
  375|             matches = np.where(raw_ts.values == np.datetime64(ts))[0]
  376|             if len(matches) == 0:
  377|                 matches = np.where(raw_ts.astype(str) == str(ts))[0]
  378|             if len(matches) == 0:
  379|                 skips["ts_not_in_raw"] += 1
  380|                 if tracker is not None:
  381|                     tracker.on_label_skip(
  382|                         ReasonCode.TS_NOT_IN_RAW,
  383|                         bar_index=int(bar_idx_guess),
  384|                         timestamp=ts,
  385|                         direction=direction,
  386|                     )
  387|                 continue
  388|             idx = int(matches[0])
  389|         else:
  390|             idx = int(idx)
  391| 
  392|         if idx < 0 or idx >= len(bars) - 2:
  393|             skips["idx_oob"] += 1
  394|             if tracker is not None:
  395|                 tracker.on_label_skip(
  396|                     ReasonCode.IDX_OOB,
  397|                     bar_index=idx,
  398|                     timestamp=ts,
  399|                     direction=direction,
  400|                 )
  401|             continue
  402| 
  403|         enr_i = ts_to_enr.get(ts)
  404|         if enr_i is None:
  405|             enr_i = ts_to_enr.get(pd.Timestamp(str(ts)))
  406|         if enr_i is None:
  407|             skips["no_features"] += 1
  408|             if tracker is not None:
  409|                 tracker.on_label_skip(
  410|                     ReasonCode.NO_FEATURES,
  411|                     bar_index=idx,
  412|                     timestamp=ts,
  413|                     direction=direction,
  414|                 )
  415|             continue
  416|         feat_row = enr.iloc[enr_i]
  417|         try:
  418|             feat = {k: float(feat_row[k]) for k in feature_order}
  419|         except Exception:
  420|             skips["feature_cast"] += 1
  421|             if tracker is not None:
  422|                 tracker.on_label_skip(
  423|                     ReasonCode.FEATURE_CAST_FAIL,
  424|                     bar_index=idx,
  425|                     timestamp=ts,
  426|                     direction=direction,
  427|                 )
  428|             continue
  429| 
  430|         atr = float(feat.get("atr", 0.0) or 0.0)
  431|         close = float(bars[idx].close)
  432|         atr_abs = atr * close if 0 < atr < 1.0 and close > 1.0 else atr
  433|         if atr_abs <= 0:
  434|             atr_abs = max(bars[idx].high - bars[idx].low, 1e-8)
  435| 
  436|         entry = close
  437|         sig = Signal(
  438|             instrument=INSTRUMENT,
  439|             timestamp=bars[idx].timestamp,
  440|             entry_index=idx,
  441|             direction=direction,
  442|             entry=entry,
  443|             sl_atr_mult=float(sl_atr_mult),
  444|             tp_atr_mult=float(tp_atr_mult),
  445|             atr=float(atr_abs),
  446|             meta={"source": "crt_sweep", "state": st_name},
  447|         )
  448|         future = bars[idx + 1 :]
  449|         try:
  450|             outcome = forward_walk(
  451|                 sig, future, max_forward=MAX_FORWARD, exit_model=EXIT_MODEL
  452|             )
  453|         except Exception as exc:
  454|             skips["forward_walk_fail"] += 1
  455|             if tracker is not None:
  456|                 tracker.on_label_skip(
  457|                     ReasonCode.FORWARD_WALK_FAIL,
  458|                     bar_index=idx,
  459|                     timestamp=ts,
  460|                     direction=direction,
  461|                     extra={
  462|                         "exit_model": EXIT_MODEL,
  463|                         "error_type": type(exc).__name__,
  464|                         "error_msg": str(exc)[:200],
  465|                     },
  466|                 )
  467|             continue
  468| 
  469|         rr_gross = float(
  470|             getattr(outcome, "rr_achieved", None)
  471|             or getattr(outcome, "rr", 0.0)
  472|             or 0.0
  473|         )
  474|         rr_net = _cost_rr(rr_gross, entry, atr_abs, sl_atr_mult)
  475|         vec = [float(feat[k]) for k in feature_order]
  476|         exit_reason = str(
  477|             getattr(outcome, "exit_reason", None)
  478|             or getattr(outcome, "reason", "")
  479|             or getattr(outcome, "outcome", "")
  480|         )
  481| 
  482|         units.append(
  483|             {
  484|                 "timestamp": str(ts),
  485|                 "bar_index": idx,
  486|                 "direction": direction,
  487|                 "entry": entry,
  488|                 "atr_abs": atr_abs,
  489|                 "sl_atr_mult": sl_atr_mult,
  490|                 "tp_atr_mult": tp_atr_mult,
  491|                 "rr_gross": rr_gross,
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
- training.trainer:train_gaussian  src/training/trainer.py:295  `def train_gaussian(`  - Train a GaussianNBModel on the full dataset.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- training.bar_semantic_tracker:BarSemanticTracker.set_phase  src/training/bar_semantic_tracker.py:268  `def set_phase(self, phase: str) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.emit[11], ?.frame[2], ?.from_production[2], ?.push[6], ?.sha256[2], ?.stream[2], ?.summary[12], config_layer.config_builder.ConfigBuilder, research.contracts.Signal, training.bar_semantic_tracker.BarSemanticTracker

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


============================== PACKET D-0636#4/4 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0636#4/4 (tier D) - root scripts.training.train_gaussian_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_file -> build_training_units -> _cost_rr -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_gaussian_xauusd:build_training_units  (scripts/training/train_gaussian_xauusd.py:142-528)  [WINDOW 462-528 of a 387-line function: names defined above line 462 are out of view - list them under Need to see, do not guess]
  142| def build_training_units(
  143|     df: pd.DataFrame,
  144|     enriched: pd.DataFrame,
  145|     feature_order: list[str],
  146|     *,
  147|     train_end_ts: pd.Timestamp,
  148|     sl_atr_mult: float,
  ...
  462|                         "exit_model": EXIT_MODEL,
  463|                         "error_type": type(exc).__name__,
  464|                         "error_msg": str(exc)[:200],
  465|                     },
  466|                 )
  467|             continue
  468| 
  469|         rr_gross = float(
  470|             getattr(outcome, "rr_achieved", None)
  471|             or getattr(outcome, "rr", 0.0)
  472|             or 0.0
  473|         )
  474|         rr_net = _cost_rr(rr_gross, entry, atr_abs, sl_atr_mult)
  475|         vec = [float(feat[k]) for k in feature_order]
  476|         exit_reason = str(
  477|             getattr(outcome, "exit_reason", None)
  478|             or getattr(outcome, "reason", "")
  479|             or getattr(outcome, "outcome", "")
  480|         )
  481| 
  482|         units.append(
  483|             {
  484|                 "timestamp": str(ts),
  485|                 "bar_index": idx,
  486|                 "direction": direction,
  487|                 "entry": entry,
  488|                 "atr_abs": atr_abs,
  489|                 "sl_atr_mult": sl_atr_mult,
  490|                 "tp_atr_mult": tp_atr_mult,
  491|                 "rr_gross": rr_gross,
  492|                 "rr_net": rr_net,
  493|                 "y_rr": rr_net,
  494|                 "exit_reason": exit_reason,
  495|                 "feature_vec": vec,
  496|             }
  497|         )
  498|         if tracker is not None:
  499|             tracker.on_label_accepted(
  500|                 bar_index=idx,
  501|                 timestamp=ts,
  502|                 crt_state=st_name or None,
  503|                 direction=direction,
  504|                 y_rr=rr_net,
  505|                 rr_gross=rr_gross,
  506|                 exit_reason=exit_reason,
  507|                 entry=entry,
  508|                 atr_abs=atr_abs,
  509|                 sl_atr_mult=sl_atr_mult,
  510|                 tp_atr_mult=tp_atr_mult,
  511|             )
  512| 
  513|     meta = {
  514|         "n_streamed": n_streamed,
  515|         "n_units": len(units),
  516|         "skips": dict(skips),
  517|         "event_counts_sample": dict(event_counts.most_common(30)),
  518|         "entry_definition": "CRT SWEEP detection (direction-bearing)",
  519|         "label_definition": (
  520|             f"forward_walk(exit_model={EXIT_MODEL!r}, max_forward={MAX_FORWARD}) "
  521|             f"then net cost_bps={COST_BPS} → y_rr"
  522|         ),
  523|         "sl_atr_mult": sl_atr_mult,
  524|         "tp_atr_mult": tp_atr_mult,
  525|         "train_end_ts": str(train_end_ts),
  526|         "bar_semantic": tracker.summary() if tracker is not None else None,
  527|     }
  528|     return units, meta
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
- training.trainer:train_gaussian  src/training/trainer.py:295  `def train_gaussian(`  - Train a GaussianNBModel on the full dataset.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- training.bar_semantic_tracker:BarSemanticTracker.set_phase  src/training/bar_semantic_tracker.py:268  `def set_phase(self, phase: str) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.emit[11], ?.frame[2], ?.from_production[2], ?.push[6], ?.sha256[2], ?.stream[2], ?.summary[12], config_layer.config_builder.ConfigBuilder, research.contracts.Signal, training.bar_semantic_tracker.BarSemanticTracker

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


============================== PACKET D-0637 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0637 (tier D) - root scripts.training.train_pipeline:_cli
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cli -> _real_tradenet_fn [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_pipeline:_cli  (scripts/training/train_pipeline.py:44-96)
   44| def _cli() -> None:
   45|     parser = argparse.ArgumentParser(
   46|         description="Tradelatest training pipeline CLI"
   47|     )
   48|     sub = parser.add_subparsers(dest="command")
   49| 
   50|     # ── tradenet subcommand ──────────────────────────────────────────────────
   51|     tn = sub.add_parser("tradenet", help="Run TradeNet binary training")
   52|     tn.add_argument("--data",   required=True, help="Path to training data JSON")
   53|     tn.add_argument("--output", default=None,  help="Path to save results JSON")
   54| 
   55|     # ── gaussian subcommand ──────────────────────────────────────────────────
   56|     gn = sub.add_parser("gaussian", help="Run Gaussian model update")
   57|     gn.add_argument(
   58|         "--logs", nargs="+", required=True,
   59|         help="One or more *_fusion.jsonl paths",
   60|     )
   61|     gn.add_argument("--version", required=True, help="Registry version key")
   62|     gn.add_argument(
   63|         "--no-promote", action="store_true",
   64|         help="Register but skip automatic promotion",
   65|     )
   66|     gn.add_argument(
   67|         "--force-promote", action="store_true",
   68|         help="Bypass regression guard in promote_gaussian()",
   69|     )
   70| 
   71|     args = parser.parse_args()
   72| 
   73|     logging.basicConfig(
   74|         level=logging.INFO,
   75|         format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
   76|     )
   77| 
   78|     if args.command == "tradenet":
   79|         result = run_training_pipeline(data_path=args.data, model_fn=_real_tradenet_fn,
   80|                                        output_path=args.output)
   81|         print(f"\nTradeNet pipeline complete. Valid records: "
   82|               f"{result.get('dataset_validation', {}).get('valid', '?')}")
   83| 
   84|     elif args.command == "gaussian":
   85|         result = run_gaussian_update(
   86|             log_paths     = args.logs,
   87|             version       = args.version,
   88|             promote       = not args.no_promote,
   89|             force_promote = args.force_promote,
   90|         )
   91|         print(f"\nGaussian update: approved={result['approved']} "
   92|               f"promoted={result['promoted']} verdict={result['verdict']}")
   93| 
   94|     else:
   95|         parser.print_help()
   96|         sys.exit(1)

### scripts.training.train_pipeline:_real_tradenet_fn  (scripts/training/train_pipeline.py:99-141)
   99| def _real_tradenet_fn(X: list, y: list) -> dict:
  100|     """
  101|     Gap-5 fix: real TradeNet model_fn wired to training.trainer.train().
  102| 
  103|     Requires torch (Python 3.12).  Fails hard with a clear error if torch is
  104|     not available so the caller knows to use  py -3.12  (see Gap-6 fix).
  105|     """
  106|     # ── torch pre-flight ─────────────────────────────────────────────────────
  107|     try:
  108|         import torch
  109|     except ImportError:
  110|         sys.exit(
  111|             "\n"
  112|             "====================================================================\n"
  113|             "  FATAL: torch not found in this Python environment\n"
  114|             "\n"
  115|             "  Re-run with:\n"
  116|             "    py -3.12 scripts/training/train_pipeline.py tradenet ...\n"
  117|             "====================================================================\n"
  118|         )
  119| 
  120|     # ── train ─────────────────────────────────────────────────────────────────
  121|     from training.trainer import train, save_model
  122|     model = train(X, y, verbose=True)
  123| 
  124|     # ── evaluate (quick binary accuracy on training set) ─────────────────────
  125|     import torch as _th
  126|     X_t = _th.tensor(X, dtype=_th.float32)
  127|     with _th.no_grad():
  128|         preds = model(X_t).squeeze(1).numpy()
  129|     preds_bin = (preds >= 0.5).astype(int)
  130|     y_arr     = [int(v) for v in y]
  131|     accuracy  = float(sum(p == t for p, t in zip(preds_bin, y_arr)) / len(y_arr))
  132| 
  133|     # ── save + register via trainer.save_model ───────────────────────────────
  134|     import time as _time
  135|     version = f"cli_{_time.strftime('%Y%m%dT%H%M%S')}"
  136|     metrics = {"accuracy": round(accuracy, 4), "n_train": len(X)}
  137|     save_model(model, f"tradenet_{version}.pth", metrics=metrics, version=version)
  138| 
  139|     log.info("_real_tradenet_fn: trained n=%d  accuracy=%.4f  version=%s",
  140|              len(X), accuracy, version)
  141|     return {"n_samples": len(X), "accuracy": round(accuracy, 4), "version": version}
STUBS (callees outside this flow - signature + first docstring line only)
- training.train_pipeline:run_training_pipeline  src/training/train_pipeline.py:153  `def run_training_pipeline(`  - Full TradeNet training pipeline.
- training.train_pipeline:run_gaussian_update  src/training/train_pipeline.py:224  `def run_gaussian_update(`  - Full Gaussian model update pipeline (8 steps).
- training.trainer:train  src/training/trainer.py:716  `def train(`  - Train TradeNet on (X, y).
- training.trainer:save_model  src/training/trainer.py:802  `def save_model(`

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


============================== PACKET D-0638 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0638 (tier D) - root scripts.training.train_rr_model:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_dataset_self_described
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_rr_model:main  (scripts/training/train_rr_model.py:103-247)
  103| def main() -> None:
  104|     ap = argparse.ArgumentParser(
  105|         description=(
  106|             "Train the RR Pattern Miner from a versioned RR dataset. "
  107|             "Saves a uniquely-versioned model file and registers it in rr_registry.json."
  108|         )
  109|     )
  110|     ap.add_argument(
  111|         "--dataset", default=None,
  112|         help="Path to rr_dataset_*.json (default: active version from rr_registry)",
  113|     )
  114|     ap.add_argument(
  115|         "--version", default=None,
  116|         help="Version key for rr_registry (auto-generates YYYYMM_v1 if omitted)",
  117|     )
  118|     ap.add_argument(
  119|         "--output", default=None,
  120|         help="Output model path (default: models/rr_model_{version}.json)",
  121|     )
  122|     ap.add_argument(
  123|         "--promote", action="store_true", default=False,
  124|         help="Set this version as active after training (also writes canonical rr_model.json)",
  125|     )
  126|     ap.add_argument(
  127|         "--zero-price-features", action="store_true", default=False,
  128|         help=(
  129|             "Zero absolute price/size features before training "
  130|             "(open, high, low, close, volume, ema_fast, ema_slow, "
  131|             "macd_line, macd_signal, body_size, wick_size — indices 0-4,7-8,16-17,26-27). "
  132|             "Removes price-level anchoring so the model generalises across price regimes."
  133|         ),
  134|     )
  135|     ap.add_argument(
  136|         "--instrument", default="",
  137|         help="Instrument label (e.g. ETHUSDT). When given with --run-id/--run and no "
  138|              "--dataset, auto-resolves models/{instrument}/{run_id}/rr_dataset.json.",
  139|     )
  140|     ap.add_argument(
  141|         "--run-id", "--run", dest="run_id", default=None,
  142|         help="Run ID (e.g. 20260519_113806). With --instrument auto-resolves both "
  143|              "input dataset and output model paths to the run-scoped directory.",
  144|     )
  145|     ap.add_argument(
  146|         "--legacy-38-dim", action="store_true", default=False,
  147|         help=(
  148|             "Load a legacy 38-dim dataset (macd_hist_raw excluded) by validating rows "
  149|             "against the file's OWN stored n_features instead of the live canonical dim. "
  150|             "Use with datasets from build_rr_dataset_from_clean_labels.py. The default "
  151|             "(unset) path is unchanged and still uses the strict shared load_dataset()."
  152|         ),
  153|     )
  154|     args = ap.parse_args()
  155| 
  156|     # ── Resolve dataset path ─────────────────────────────────────────────────
  157|     dataset_path = args.dataset
  158|     if not dataset_path:
  159|         if args.instrument and args.run_id:
  160|             # Run-scoped: pick canonical rr_dataset.json from the run directory
  161|             run_dir = Path("models") / args.instrument / args.run_id
  162|             auto_ds = run_dir / "rr_dataset.json"
  163|             if not auto_ds.exists():
  164|                 # Fallback: first versioned file in run dir
  165|                 candidates = sorted(run_dir.glob("rr_dataset_*.json"))
  166|                 if candidates:
  167|                     auto_ds = candidates[-1]
  168|                 else:
  169|                     raise SystemExit(
  170|                         f"No rr_dataset*.json found in {run_dir}. "
  171|                         f"Run build_rr_dataset.py first."
  172|                     )
  173|             dataset_path = str(auto_ds)
  174|             print(f"Auto-resolved dataset: {dataset_path}")
  175|         else:
  176|             entry = get_active_rr_entry()
  177|             if entry and entry.get("dataset_file"):
  178|                 dataset_path = entry["dataset_file"]
  179|             else:
  180|                 dataset_path = "models/rr_dataset.json"
  181|     print(f"Loading dataset: {dataset_path}")
  182| 
  183|     if args.legacy_38_dim:
  184|         # Opt-in: validate against the file's OWN stored n_features rather than the
  185|         # live canonical dim. Used for clean-label datasets built at the legacy
  186|         # 38-dim layout (macd_hist_raw deferred). Never reached by default.
  187|         X, y_rr, y_win = _load_dataset_self_described(dataset_path)
  188|     else:
  189|         X, y_rr, y_win = load_dataset(dataset_path)
  190|     n_samples  = len(X)
  191|     n_features = len(X[0]) if X else 0
  192|     print(f"  {n_samples} samples, {n_features} features")
  193| 
  194|     # ── Feature zeroing (price-level de-anchoring) ───────────────────────────
  195|     zero_indices: list = _PRICE_FEATURE_INDICES if args.zero_price_features else []
  196|     if zero_indices:
  197|         for row in X:
  198|             for idx in zero_indices:
  199|                 if idx < len(row):
  200|                     row[idx] = 0.0
  201|         print(f"  Zeroed {len(zero_indices)} price-level features at indices: {zero_indices}")
  202| 
  203|     # ── Train ────────────────────────────────────────────────────────────────
  204|     trainer = RRPatternTrainer()
  205|     state   = trainer.train(X, y_rr, y_win)
  206|     n_train = state.get("n_train", n_samples)
  207|     # Persist zero_indices in the model state so NanoInferenceEngine can apply
  208|     # the same mask at predict-time — zero_indices=[] means no masking (backward compat).
  209|     state["zero_indices"] = zero_indices
  210|     print(f"Training complete — n_train={n_train}")
  211| 
  212|     # ── Version + output path ────────────────────────────────────────────────
  213|     version = args.version or time.strftime("%Y%m_v1")
  214|     if args.output:
  215|         output = args.output
  216|     elif args.instrument and args.run_id:
  217|         # Run-scoped output alongside the dataset
  218|         output = str(Path("models") / args.instrument / args.run_id
  219|                      / f"rr_model_{version}.json")
  220|     else:
  221|         output = f"models/rr_model_{version}.json"
  222| 
  223|     Path(output).parent.mkdir(parents=True, exist_ok=True)
  224|     trainer.save(output)
  225|     print(f"Saved model -> {output}")
  226|     print(f"OUTPUT:rr_model:{Path(output).resolve()}")
  227| 
  228|     # ── Register ─────────────────────────────────────────────────────────────
  229|     metrics = {
  230|         "n_train":     n_train,
  231|         "ridge_alpha": state.get("ridge_alpha", 1.0),
  232|     }
  233|     # Instrument-scoped registry key prevents collision across instruments
  234|     reg_version = f"{version}_{args.instrument.lower()}" if args.instrument else version
  235|     register_rr_model(reg_version, output, metrics)
  236|     print(f"Registered in rr_registry: {reg_version}")
  237| 
  238|     # ── Promote ──────────────────────────────────────────────────────────────
  239|     if args.promote:
  240|         ok, reason = promote_rr(reg_version)
  241|         print(f"Promote: {reason}")
  242|         # Also write to canonical rr_model.json so engine_runner path still works
  243|         shutil.copy2(output, "models/rr_model.json")
  244|         print("Canonical models/rr_model.json updated")
  245|     else:
  246|         instr_flag = f" --instrument {args.instrument} --run-id {args.run_id}" if args.instrument else ""
  247|         print(f"To promote: python train_rr_model.py{instr_flag} --version {version} --promote")

### scripts.training.train_rr_model:_load_dataset_self_described  (scripts/training/train_rr_model.py:53-100)
   53| def _load_dataset_self_described(path: str) -> tuple[list, list, list]:
   54|     """Load an rr_dataset.json validating rows against its OWN stored n_features.
   55| 
   56|     Opt-in sibling of rr_dataset_builder.load_dataset() for legacy 38-dim clean-label
   57|     datasets. The shared loader pins width/hash to the live canonical schema (39);
   58|     this one trusts the file's self-declared width, so a documented-subset dataset
   59|     loads without mutating the shared production module. Still fails closed on a
   60|     missing/incoherent declaration or ragged rows.
   61|     """
   62|     p = Path(path)
   63|     if not p.exists():
   64|         raise SystemExit(f"dataset not found: {p}")
   65| 
   66|     payload = json.loads(p.read_text(encoding="utf-8"))
   67|     X = payload.get("X") or []
   68|     y_rr = payload.get("y_rr") or []
   69|     y_win = payload.get("y_win") or []
   70| 
   71|     declared = payload.get("n_features")
   72|     if not isinstance(declared, int) or declared <= 0:
   73|         raise SystemExit(
   74|             f"--legacy-38-dim: {p} has no usable 'n_features' declaration "
   75|             f"(got {declared!r}); refusing to guess the width."
   76|         )
   77| 
   78|     names = payload.get("feature_names") or []
   79|     if names and len(names) != declared:
   80|         raise SystemExit(
   81|             f"--legacy-38-dim: {p} declares n_features={declared} but carries "
   82|             f"{len(names)} feature_names — incoherent, refusing to load."
   83|         )
   84| 
   85|     if len(X) != len(y_rr) or len(X) != len(y_win):
   86|         raise SystemExit(
   87|             f"--legacy-38-dim: inconsistent lengths X={len(X)} "
   88|             f"y_rr={len(y_rr)} y_win={len(y_win)}"
   89|         )
   90| 
   91|     for i, vec in enumerate(X):
   92|         if not isinstance(vec, list) or len(vec) != declared:
   93|             raise SystemExit(
   94|                 f"--legacy-38-dim: row {i} width "
   95|                 f"{len(vec) if isinstance(vec, list) else type(vec).__name__} "
   96|                 f"!= declared n_features {declared}"
   97|             )
   98| 
   99|     print(f"  [legacy-38-dim] loaded self-described dataset: n_features={declared}")
  100|     return X, y_rr, y_win
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:get_active_rr_entry  src/core/model_registry.py:1451  `def get_active_rr_entry() -> Optional[dict]:`
- config_layer.rr.rr_dataset_builder:load_dataset  src/config_layer/rr/rr_dataset_builder.py:352  `def load_dataset(`  - Load and validate a previously saved RR dataset.
- config_layer.rr.rr_trained:RRPatternTrainer.__init__  src/config_layer/rr/rr_trained.py:191  `def __init__(`
- core.model_registry:register_rr_model  src/core/model_registry.py:1439  `def register_rr_model(version: str, model_file: str, metrics: dict) -> dict:`
- core.model_registry:promote_rr  src/core/model_registry.py:1443  `def promote_rr(version: str) -> tuple[bool, str]:`
- config_layer.rr.rr_trained:RRPatternTrainer.train  src/config_layer/rr/rr_trained.py:203  `def train(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7]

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


============================== PACKET D-0640 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0640 (tier D) - root scripts.training.train_trade_net_v2:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _auc -> _export_envelope [i] -> _layer_dict -> _head_dict
- Called from: scripts.training.train_trade_net_v2:_eval_metrics, scripts.training.train_trade_net_v2:main
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_trade_net_v2:_auc  (scripts/training/train_trade_net_v2.py:329-341)
  329| def _auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
  330|     """Stdlib AUC via Mann-Whitney U; returns 0.5 when one class is absent."""
  331|     y_true = np.asarray(y_true).astype(np.int8)
  332|     pos = y_score[y_true == 1]
  333|     neg = y_score[y_true == 0]
  334|     if len(pos) == 0 or len(neg) == 0:
  335|         return 0.5
  336|     order = np.argsort(np.concatenate([pos, neg]))
  337|     ranks = np.empty_like(order, dtype=np.float64)
  338|     ranks[order] = np.arange(1, len(order) + 1)
  339|     rank_pos = ranks[: len(pos)].sum()
  340|     u = rank_pos - len(pos) * (len(pos) + 1) / 2.0
  341|     return float(u / (len(pos) * len(neg)))

### scripts.training.train_trade_net_v2:_export_envelope  (scripts/training/train_trade_net_v2.py:358-417)
  358| def _export_envelope(
  359|     model,
  360|     mean: np.ndarray,
  361|     std: np.ndarray,
  362|     *,
  363|     instrument: str,
  364|     version: str,
  365|     metrics: dict,
  366|     n_total: int,
  367|     n_closed: int,
  368|     class_balance: dict,
  369|     output_path: Path,
  370| ) -> Path:
  371|     # Prefer schema FEATURE_ORDER_HASH when names == live order; else hash names.
  372|     feature_names = list(CANONICAL_FEATURES)
  373|     if feature_names == list(CANONICAL_FEATURES):
  374|         feature_order_hash = FEATURE_ORDER_HASH
  375|     else:
  376|         feature_order_hash = hashlib.sha256(
  377|             json.dumps(feature_names, sort_keys=False).encode()
  378|         ).hexdigest()[:16]
  379| 
  380|     envelope = {
  381|         "schema_version": SCHEMA_VERSION_V2,
  382|         "feature_dim": INPUT_DIM,
  383|         "feature_order_hash": feature_order_hash,
  384|         "feature_names": feature_names,
  385|         "trunk": [
  386|             _layer_dict(model.fc1),
  387|             {"type": "relu"},
  388|             _layer_dict(model.fc2),
  389|             {"type": "relu"},
  390|         ],
  391|         "heads": {
  392|             "p_tp1":         _head_dict(model.head_tp1),
  393|             "p_tp2":         _head_dict(model.head_tp2),
  394|             "p_survives_be": _head_dict(model.head_be),
  395|         },
  396|         "scaler": {
  397|             "mean": mean.astype(float).tolist(),
  398|             "std":  std.astype(float).tolist(),
  399|         },
  400|         "metadata": {
  401|             "version": version,
  402|             "instrument": instrument,
  403|             "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  404|             "n_samples_total": int(n_total),
  405|             "n_samples_closed": int(n_closed),
  406|             "class_balance": class_balance,
  407|             "metrics": metrics,
  408|             "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  409|             "schema": "v4.0",
  410|         },
  411|     }
  412|     output_path.parent.mkdir(parents=True, exist_ok=True)
  413|     tmp = output_path.with_suffix(".tmp")
  414|     tmp.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
  415|     tmp.replace(output_path)
  416|     log.info("envelope saved -> %s", output_path)
  417|     return output_path

### scripts.training.train_trade_net_v2:_layer_dict  (scripts/training/train_trade_net_v2.py:348-355)
  348| def _layer_dict(linear) -> dict:
  349|     return {
  350|         "type": "linear",
  351|         "in": int(linear.in_features),
  352|         "out": int(linear.out_features),
  353|         "weight": linear.weight.detach().cpu().numpy().tolist(),
  354|         "bias": linear.bias.detach().cpu().numpy().tolist(),
  355|     }
TRIVIAL (omitted, <= 4 lines): _head_dict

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


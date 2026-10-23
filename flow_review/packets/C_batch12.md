
============================== PACKET C-0199 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0199 (tier C) - root training.trainer:train
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): train -> save_model [i] -> load_model [i] -> load_tradenet_scaler [i] -> make_neural_fn [i]
- Called from: engines.tradenet_meta_engine:TradeNetMetaEngine._load, scripts.analysis.implementation_model_validation_xauusd:validate_tradenet, scripts.training.phase5_calibration:run_tradenet_training, scripts.training.phase5_calibration:verify_tradenet_model, scripts.training.train_pipeline:_real_tradenet_fn
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.trainer:train  (src/training/trainer.py:716-795)
  716| def train(
  717|     X: list[list[float]],
  718|     y: list[int],
  719|     epochs:    int   = 100,
  720|     lr:        float = 0.001,
  721|     batch_size: int  = 64,
  722|     verbose:   bool  = True,
  723|     class_weight_auto: bool = True,
  724| ):
  725|     """
  726|     Train TradeNet on (X, y).
  727| 
  728|     Parameters
  729|     ----------
  730|     X                 : feature vectors (list of lists, length N_FEATURES each)
  731|                         Should be SCALED (use StandardScaler before calling).
  732|     y                 : binary labels (1 = win, 0 = loss)
  733|     epochs            : training iterations over full dataset
  734|     lr                : Adam learning rate
  735|     batch_size        : mini-batch size; if <= 0 or > len(X), uses full batch
  736|     class_weight_auto : when True (default), automatically compute pos_weight
  737|                         = n_neg / n_pos and apply per-sample weighting to
  738|                         BCELoss. Prevents majority-class collapse on imbalanced
  739|                         datasets (typical forex/crypto win rate ~30-40%).
  740| 
  741|     Returns
  742|     -------
  743|     trained model (eval mode)
  744|     """
  745|     import torch
  746|     import torch.nn as nn
  747|     from torch.utils.data import DataLoader, TensorDataset
  748| 
  749|     model   = _build_model()
  750|     opt     = torch.optim.Adam(model.parameters(), lr=lr)
  751|     # Per-sample weighted BCELoss — weight tensor applied each forward pass.
  752|     # reduction='none' returns per-sample losses so we can scale by class weight.
  753|     loss_fn = nn.BCELoss(reduction='none')
  754| 
  755|     # Compute pos_weight to balance gradient contribution from minority class.
  756|     n_pos = max(1, sum(y))
  757|     n_neg = max(1, len(y) - n_pos)
  758|     pos_weight_val = float(n_neg) / float(n_pos) if class_weight_auto else 1.0
  759|     if verbose:
  760|         print(f"  Class balance: {n_pos} wins / {n_neg} losses  "
  761|               f"pos_weight={pos_weight_val:.3f}")
  762| 
  763|     X_t = torch.tensor(X, dtype=torch.float32)
  764|     y_t = torch.tensor(y, dtype=torch.float32).unsqueeze(1)
  765| 
  766|     dataset = TensorDataset(X_t, y_t)
  767|     bs      = batch_size if 0 < batch_size <= len(X) else len(X)
  768|     loader  = DataLoader(dataset, batch_size=bs, shuffle=True)
  769| 
  770|     model.train()
  771| 
  772|     for epoch in range(1, epochs + 1):
  773|         epoch_loss = 0.0
  774|         for xb, yb in loader:
  775|             pred     = model(xb)
  776|             raw_loss = loss_fn(pred, yb)          # shape [batch, 1]
  777|             # Win samples weighted by pos_weight_val; loss samples by 1.0
  778|             w        = torch.where(
  779|                 yb == 1,
  780|                 torch.full_like(yb, pos_weight_val),
  781|                 torch.ones_like(yb),
  782|             )
  783|             loss = (raw_loss * w).mean()
  784|             opt.zero_grad()
  785|             loss.backward()
  786|             opt.step()
  787|             epoch_loss += loss.item()
  788| 
  789|         if verbose and epoch % 20 == 0:
  790|             avg = epoch_loss / len(loader)
  791|             log.info(f"epoch {epoch:>4} / {epochs}  loss={avg:.4f}")
  792|             print(f"  epoch {epoch:>4}/{epochs}  loss={avg:.4f}")
  793| 
  794|     model.eval()
  795|     return model

### training.trainer:save_model  (src/training/trainer.py:802-857)
  802| def save_model(
  803|     model,
  804|     name: str,
  805|     metrics: dict | None = None,
  806|     version: str | None = None,
  807|     scaler: Optional["StandardScaler"] = None,
  808|     instrument: Optional[str] = None,
  809|     run_id: Optional[str] = None,
  810| ) -> Path:
  811|     import torch
  812|     path = MODELS_DIR / name
  813|     path.parent.mkdir(parents=True, exist_ok=True)
  814|     torch.save(model.state_dict(), path)
  815|     log.info("Model saved -> %s", path)
  816| 
  817|     # Persist the input scaler alongside the model so make_neural_fn() can
  818|     # apply the same normalisation at inference time.
  819|     if scaler is not None:
  820|         scaler_path = path.parent / f"{path.stem}_scaler.json"
  821|         # Include feature_order_hash so FeatureSchemaRegistry can detect schema
  822|         # drift at load time (Part 1).  Fail-open when feature_schema unavailable.
  823|         try:
  824|             from features.feature_schema import FEATURE_ORDER_HASH as _foh_tn
  825|         except Exception:
  826|             _foh_tn = ""
  827|         scaler_bundle = scaler.to_dict()
  828|         scaler_bundle["feature_order_hash"] = _foh_tn
  829|         scaler_path.write_text(json.dumps(scaler_bundle, indent=2))
  830|         log.info("TradeNet scaler saved -> %s", scaler_path)
  831| 
  832|     # ── Register in TradeNet versioned registry (fail-open) ──────────────────
  833|     try:
  834|         from core.model_registry import register_tradenet, promote_tradenet, get_active_tradenet
  835|         # Gap-1 fix: use explicit version when provided; fall back to filename parse
  836|         # only for legacy callers using the old "tradenet_p5_{timestamp}.pth" format.
  837|         if version is None:
  838|             stem   = Path(name).stem   # e.g. "tradenet_p5_20260406T005347"
  839|             parts  = stem.split("_")
  840|             # Old format has exactly 3 segments; take last (timestamp).
  841|             # New format (e.g. "tradenet_v5_tradenet_2026_05") has 5+ segments
  842|             # — the last token would be meaningless. Caller must pass version=.
  843|             version = parts[-1] if len(parts) == 3 else stem
  844|             log.warning(
  845|                 "save_model: version inferred from filename as %r — pass version= "
  846|                 "explicitly to avoid registry key collisions.", version
  847|             )
  848|         register_tradenet(version, str(path), metrics or {},
  849|                           instrument=instrument, run_id=run_id)
  850|         # Auto-promote if no active version exists
  851|         if get_active_tradenet() is None:
  852|             ok, reason = promote_tradenet(version)
  853|             log.info("TradeNet auto-promoted (first deployment): %s | %s", version, reason)
  854|     except Exception as _reg_err:
  855|         log.warning("TradeNet registry update failed (non-fatal): %s", _reg_err)
  856| 
  857|     return path

### training.trainer:load_model  (src/training/trainer.py:860-866)
  860| def load_model(name: str):
  861|     import torch
  862|     model = _build_model()
  863|     path  = MODELS_DIR / name
  864|     model.load_state_dict(torch.load(path, map_location="cpu"))
  865|     model.eval()
  866|     return model

### training.trainer:load_tradenet_scaler  (src/training/trainer.py:869-896)
  869| def load_tradenet_scaler(name: str) -> Optional[StandardScaler]:
  870|     """
  871|     Load the StandardScaler saved alongside a TradeNet model.
  872| 
  873|     Looks for  models/{stem}_scaler.json  next to the .pth file.
  874|     Returns None if no scaler file exists (backward-compatible: models
  875|     trained before this fix will return None and inference falls back to
  876|     raw unscaled features).
  877| 
  878|     Parameters
  879|     ----------
  880|     name : model filename, e.g. "tradenet_v5_tradenet_2026_05_eur.pth"
  881|     """
  882|     scaler_path = MODELS_DIR / f"{Path(name).stem}_scaler.json"
  883|     if not scaler_path.exists():
  884|         return None
  885|     data = json.loads(scaler_path.read_text())
  886| 
  887|     # Part 1 — FeatureSchemaRegistry: register stored hash at load time.
  888|     _stored_hash = data.get("feature_order_hash", "")
  889|     if _stored_hash:
  890|         try:
  891|             from features.feature_schema import FeatureSchemaRegistry
  892|             FeatureSchemaRegistry.register(name, _stored_hash)
  893|         except Exception:
  894|             pass   # fail-open
  895| 
  896|     return StandardScaler.from_dict(data)

### training.trainer:make_neural_fn  (src/training/trainer.py:903-941)
  903| def make_neural_fn(model, scaler: Optional[StandardScaler] = None):
  904|     """
  905|     Returns a callable(features: dict) -> float suitable for FusionEngine.neural_fn.
  906| 
  907|     Input  : cached_features dict (keys: retest_depth, body_ratio, ...)
  908|     Output : float probability in [0, 1]
  909| 
  910|     Parameters
  911|     ----------
  912|     model  : trained TradeNet (eval mode)
  913|     scaler : StandardScaler saved alongside the model, or None.
  914|              When provided, the feature vector is normalised before inference
  915|              — required for models trained with the post-fix scaling pipeline.
  916|              Old models trained without a scaler pass None (backward compat).
  917| 
  918|     Usage:
  919|       from trainer import load_model, load_tradenet_scaler, make_neural_fn
  920|       model  = load_model("tradenet_v5_x.pth")
  921|       scaler = load_tradenet_scaler("tradenet_v5_x.pth")   # None for old models
  922|       fn     = make_neural_fn(model, scaler=scaler)
  923|       fusion = FusionEngine(..., neural_fn=fn)
  924|     """
  925|     import torch
  926|     from features.dataset_builder import extract_feature_vector
  927| 
  928|     def _infer(features: dict) -> float:
  929|         try:
  930|             vec = extract_feature_vector(features)   # 35-dim canonical vector
  931|             if scaler is not None:
  932|                 vec = scaler.transform_one(vec)       # normalise (same scaler as training)
  933|             # Correct shape: [1, N_FEATURES] — unsqueeze(0) adds batch dim
  934|             x   = torch.tensor(vec, dtype=torch.float32).unsqueeze(0)
  935|             with torch.no_grad():
  936|                 return float(model(x).item())
  937|         except Exception as e:
  938|             log.warning(f"neural_fn inference failed: {e}. Returning 0.5.")
  939|             return 0.5
  940| 
  941|     return _infer
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:_build_model  src/training/trainer.py:689  `def _build_model():`  - Return a fresh TradeNet. Called lazily to avoid torch import at module load.
- config_layer.rr.rr_trained:RRPatternTrainer.train  src/config_layer/rr/rr_trained.py:203  `def train(`
- core.model_registry:register_tradenet  src/core/model_registry.py:1460  `def register_tradenet(version: str, model_file: str, metrics: dict,`
- core.model_registry:get_active_tradenet  src/core/model_registry.py:1479  `def get_active_tradenet(instrument: Optional[str] = None) -> Optional[str]:`
- core.model_registry:promote_tradenet  src/core/model_registry.py:1467  `def promote_tradenet(`
- training.trainer:StandardScaler.from_dict  src/training/trainer.py:101  `def from_dict(cls, d: dict) -> "StandardScaler":`
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.register[4], ?.save[7], ?.step[5]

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


============================== PACKET C-0200 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0200 (tier C) - root training.training_trigger:TrainingTrigger.__init__
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.training_trigger] (authority: src/training/training_trigger.py module docstring)
  - Programmatic gate asking "should we retrain now?" instead of a blind clock. Three independent gates, ALL must be open for should_trigger() to be True: enough new opportunity samples since last fire (n_min), drift gate open (integrity-event count over a window), and cooldown elapsed (wall-clock hours since last fire; first run opens). Marker file persists last_fired_ts / last_sample_count.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TrainingTrigger.__init__ -> TrainingTrigger.from_prod_config -> TrainingTriggerConfig.from_section -> TrainingTrigger.should_trigger [i] -> TrainingTrigger._cooldown_elapsed -> TrainingTrigger._drift_gate_open -> TrainingTrigger._ts_within_window
- Called from: engines.live_engine:_maybe_telegram_training_alert, runtime.backtest_v2:BacktestRunner.run

CODE (only these functions are under review; STUBS are context only)
### training.training_trigger:TrainingTrigger.from_prod_config  (src/training/training_trigger.py:124-136)
  124|     def from_prod_config(cls) -> "TrainingTrigger":
  125|         """Load config from production. A missing section fails closed."""
  126|         from config_layer.production_config import get_prod_section  # type: ignore
  127|         from config_layer.strict_config import ConfigKeyMissingError
  128|         try:
  129|             section = get_prod_section("training_trigger")
  130|         except Exception as exc:
  131|             raise ConfigKeyMissingError(
  132|                 ["training_trigger"],
  133|                 section="<root>",
  134|                 consumer="TrainingTrigger",
  135|             ) from exc
  136|         return cls(TrainingTriggerConfig.from_section(section))

### training.training_trigger:TrainingTriggerConfig.from_section  (src/training/training_trigger.py:94-109)
   94|     def from_section(cls, section: dict) -> "TrainingTriggerConfig":
   95|         from config_layer.strict_config import require_all
   96|         s = require_all(
   97|             section, _TRIGGER_KEYS,
   98|             section_name="training_trigger", consumer="TrainingTriggerConfig",
   99|         )
  100|         return cls(
  101|             min_new_samples       = int(s["min_new_samples"]),
  102|             drift_window_hours    = float(s["drift_window_hours"]),
  103|             drift_event_threshold = int(s["drift_event_threshold"]),
  104|             cooldown_hours        = float(s["cooldown_hours"]),
  105|             marker_path           = Path(s["marker_path"]),
  106|             opportunity_glob      = str(s["opportunity_glob"]),
  107|             integrity_log         = Path(s["integrity_log"]),
  108|             drift_event_kinds     = tuple(s["drift_event_kinds"]),
  109|         )

### training.training_trigger:TrainingTrigger.should_trigger  (src/training/training_trigger.py:140-151)
  140|     def should_trigger(self) -> bool:
  141|         """Return True iff all three gates open. Logs the gate-by-gate reasoning."""
  142|         cool = self._cooldown_elapsed(self.cfg.cooldown_hours)
  143|         samples_ok, sample_count, delta = self._has_enough_samples(self.cfg.min_new_samples)
  144|         drift_ok, drift_count = self._drift_gate_open()
  145|         decision = cool and samples_ok and drift_ok
  146|         _LOG.info(
  147|             "TrainingTrigger gates: cooldown=%s samples_ok=%s (count=%d, delta=%d) "
  148|             "drift_ok=%s (events=%d) → trigger=%s",
  149|             cool, samples_ok, sample_count, delta, drift_ok, drift_count, decision,
  150|         )
  151|         return decision

### training.training_trigger:TrainingTrigger._cooldown_elapsed  (src/training/training_trigger.py:220-227)
  220|     def _cooldown_elapsed(self, hours: float) -> bool:
  221|         """First-run case (no marker) returns True. Marker present returns
  222|         True iff (now - last_fired_ts) >= hours."""
  223|         marker = self._read_marker()
  224|         if not marker:
  225|             return True
  226|         last = float(marker.get("last_fired_ts", 0.0))
  227|         return (time.time() - last) >= (hours * 3600.0)

### training.training_trigger:TrainingTrigger._drift_gate_open  (src/training/training_trigger.py:189-218)
  189|     def _drift_gate_open(self) -> tuple[bool, int]:
  190|         """Returns (gate_open, count_in_window). Reads the integrity log
  191|         tail; counts events whose 'event' matches drift_event_kinds within
  192|         the last drift_window_hours."""
  193|         log_path = self.cfg.integrity_log
  194|         if not log_path.exists():
  195|             return False, 0
  196|         cutoff = time.time() - (self.cfg.drift_window_hours * 3600.0)
  197|         kinds  = set(self.cfg.drift_event_kinds)
  198|         count  = 0
  199|         try:
  200|             with log_path.open("r", encoding="utf-8") as fh:
  201|                 for line in fh:
  202|                     line = line.strip()
  203|                     if not line:
  204|                         continue
  205|                     try:
  206|                         rec = json.loads(line)
  207|                     except json.JSONDecodeError:
  208|                         continue
  209|                     if rec.get("event") not in kinds:
  210|                         continue
  211|                     ts_str = rec.get("ts", "")
  212|                     if not self._ts_within_window(ts_str, cutoff):
  213|                         continue
  214|                     count += 1
  215|         except OSError as exc:
  216|             _LOG.debug("_drift_gate_open: read failed — %s", exc)
  217|             return False, 0
  218|         return count >= self.cfg.drift_event_threshold, count

### training.training_trigger:TrainingTrigger._ts_within_window  (src/training/training_trigger.py:258-269)
  258|     def _ts_within_window(ts_str: str, cutoff_epoch: float) -> bool:
  259|         """Parse integrity_events ISO-Z timestamp; return True iff > cutoff.
  260|         Unparseable timestamps are treated as out-of-window (conservative)."""
  261|         if not ts_str:
  262|             return False
  263|         try:
  264|             # Format: "YYYY-mm-ddTHH:MM:SSZ" — strptime is enough for stdlib
  265|             t = time.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ")
  266|             epoch = time.mktime(t) - time.timezone  # treat Z as UTC
  267|             return epoch >= cutoff_epoch
  268|         except (ValueError, TypeError):
  269|             return False
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- training.training_trigger:TrainingTrigger._has_enough_samples  src/training/training_trigger.py:173  `def _has_enough_samples(self, n_min: int) -> tuple[bool, int, int]:`  - Returns (gate_open, current_total, delta_since_last_fire).
- training.training_trigger:TrainingTrigger._read_marker  src/training/training_trigger.py:231  `def _read_marker(self) -> dict:`
TRIVIAL (omitted, <= 4 lines): TrainingTrigger.__init__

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


============================== PACKET C-0201 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0201 (tier C) - root training.training_trigger:TrainingTrigger.mark_fired
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.training_trigger] (authority: src/training/training_trigger.py module docstring)
  - Programmatic gate asking "should we retrain now?" instead of a blind clock. Three independent gates, ALL must be open for should_trigger() to be True: enough new opportunity samples since last fire (n_min), drift gate open (integrity-event count over a window), and cooldown elapsed (wall-clock hours since last fire; first run opens). Marker file persists last_fired_ts / last_sample_count.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TrainingTrigger.mark_fired -> TrainingTrigger._has_enough_samples -> TrainingTrigger._read_marker -> TrainingTrigger._count_opportunity_lines
- Called from: engines.live_engine:_maybe_telegram_training_alert, runtime.backtest_v2:BacktestRunner.run, training.training_trigger:TrainingTrigger._cooldown_elapsed, training.training_trigger:TrainingTrigger.should_trigger

CODE (only these functions are under review; STUBS are context only)
### training.training_trigger:TrainingTrigger.mark_fired  (src/training/training_trigger.py:153-169)
  153|     def mark_fired(self) -> None:
  154|         """Persist {last_fired_ts, last_sample_count} so subsequent calls see
  155|         the correct cooldown + delta baseline. Failures are logged, not raised."""
  156|         try:
  157|             _, sample_count, _ = self._has_enough_samples(self.cfg.min_new_samples)
  158|             self.cfg.marker_path.parent.mkdir(parents=True, exist_ok=True)
  159|             self.cfg.marker_path.write_text(
  160|                 json.dumps({
  161|                     "last_fired_ts":     time.time(),
  162|                     "last_sample_count": sample_count,
  163|                 }, indent=2),
  164|                 encoding="utf-8",
  165|             )
  166|             _LOG.info("TrainingTrigger.mark_fired: marker updated at %s "
  167|                       "(sample_count=%d)", self.cfg.marker_path, sample_count)
  168|         except Exception as exc:  # noqa: BLE001
  169|             _LOG.warning("TrainingTrigger.mark_fired: failed to write marker — %s", exc)

### training.training_trigger:TrainingTrigger._has_enough_samples  (src/training/training_trigger.py:173-187)
  173|     def _has_enough_samples(self, n_min: int) -> tuple[bool, int, int]:
  174|         """Returns (gate_open, current_total, delta_since_last_fire).
  175| 
  176|         Counts opportunity-JSONL lines across the configured glob. Comparison
  177|         is total-since-baseline so backfilled logs count correctly. Returns
  178|         gate_closed on any disk error (bias to not triggering)."""
  179|         marker = self._read_marker()
  180|         baseline = int(marker.get("last_sample_count", 0)) if marker else 0
  181|         try:
  182|             total = self._count_opportunity_lines()
  183|         except Exception as exc:  # noqa: BLE001
  184|             _LOG.debug("_has_enough_samples: count failed — %s", exc)
  185|             return False, baseline, 0
  186|         delta = total - baseline
  187|         return delta >= n_min, total, delta

### training.training_trigger:TrainingTrigger._read_marker  (src/training/training_trigger.py:231-238)
  231|     def _read_marker(self) -> dict:
  232|         if not self.cfg.marker_path.exists():
  233|             return {}
  234|         try:
  235|             return json.loads(self.cfg.marker_path.read_text(encoding="utf-8")) or {}
  236|         except (OSError, json.JSONDecodeError) as exc:
  237|             _LOG.debug("_read_marker: failed — %s", exc)
  238|             return {}

### training.training_trigger:TrainingTrigger._count_opportunity_lines  (src/training/training_trigger.py:240-255)
  240|     def _count_opportunity_lines(self) -> int:
  241|         """Total non-blank lines across all matching JSONL files. Uses
  242|         Path.glob with the configured pattern (which supports ** via rglob
  243|         when the base is 'logs')."""
  244|         root = Path(".")
  245|         total = 0
  246|         # Path.glob honors ** segments natively in Python 3.10+.
  247|         for p in root.glob(self.cfg.opportunity_glob):
  248|             try:
  249|                 with p.open("r", encoding="utf-8") as fh:
  250|                     for line in fh:
  251|                         if line.strip():
  252|                             total += 1
  253|             except OSError:
  254|                 continue
  255|         return total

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


============================== PACKET C-0036 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0036 (tier C) - root bitnet._smoke_test:test_zone_validator
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): test_zone_validator -> test_gaussian_scoring [i] -> test_stability_checker [i] -> test_zone_gate [i] -> test_scoring_engine_api [i] -> test_train_pipeline_has_bitnet [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet._smoke_test:test_zone_validator  (src/bitnet/_smoke_test.py:5-17)
    5| def test_zone_validator():
    6|     from bitnet.zone_validator import ZoneValidator
    7|     ok, reason = ZoneValidator.check({'trade_count':150,'avg_rr':0.5,'max_drawdown':0.1,'winrate':0.55})
    8|     assert ok, f"Expected accept, got: {reason}"
    9|     print(f"  PASS ZoneValidator accept: {reason}")
   10| 
   11|     ok2, reason2 = ZoneValidator.check({'trade_count':50,'avg_rr':0.5,'max_drawdown':0.1,'winrate':0.55})
   12|     assert not ok2, "Expected reject for low trades"
   13|     print(f"  PASS ZoneValidator reject (low trades): {reason2}")
   14| 
   15|     ok3, reason3 = ZoneValidator.check({'trade_count':150,'avg_rr':0.1,'max_drawdown':0.1,'winrate':0.55})
   16|     assert not ok3, "Expected reject for low avg_rr"
   17|     print(f"  PASS ZoneValidator reject (low rr): {reason3}")

### bitnet._smoke_test:test_gaussian_scoring  (src/bitnet/_smoke_test.py:20-43)
   20| def test_gaussian_scoring():
   21|     from bitnet.zone_cosine_searcher import ZoneCandidate, compute_gaussian_score, compute_gaussian_score_from_candidate
   22| 
   23|     # Peak score at exact mu values
   24|     cand = ZoneCandidate(
   25|         mu={'depth':0.5,'body':0.6,'disp':2.0},
   26|         sigma={'depth':0.1,'body':0.1,'disp':0.4},
   27|         weights={'depth':0.4,'body':0.3,'disp':0.3},
   28|         threshold=0.7,
   29|     )
   30|     score = compute_gaussian_score_from_candidate([0.5, 0.6, 2.0, 0, 1, 0, 0, 0, 0, 0, 0], cand)
   31|     assert abs(score - 1.0) < 1e-6, f"Peak score expected 1.0, got {score}"
   32|     print(f"  PASS Gaussian peak score: {score:.6f}")
   33| 
   34|     # Score should drop away from mu
   35|     score_off = compute_gaussian_score_from_candidate([0.8, 0.3, 4.0, 0, 1, 0, 0, 0, 0, 0, 0], cand)
   36|     assert score_off < 0.5, f"Off-peak score should be < 0.5, got {score_off}"
   37|     print(f"  PASS Gaussian off-peak score: {score_off:.4f}")
   38| 
   39|     # Dict API
   40|     params = cand.to_dict()
   41|     s = compute_gaussian_score([0.5, 0.6, 2.0, 0, 1, 0, 0, 0, 0, 0, 0], params)
   42|     assert abs(s - 1.0) < 1e-6, f"Dict API peak expected 1.0, got {s}"
   43|     print(f"  PASS compute_gaussian_score dict API: {s:.6f}")

### bitnet._smoke_test:test_stability_checker  (src/bitnet/_smoke_test.py:69-87)
   69| def test_stability_checker():
   70|     import random
   71|     from bitnet.zone_cosine_searcher import ZoneCandidate
   72|     from bitnet.stability_checker import StabilityChecker
   73| 
   74|     rng = random.Random(7)
   75|     N = 150
   76|     X    = [[rng.uniform(0.3,0.8), rng.uniform(0.4,0.9), rng.uniform(1.0,3.0)] + [0]*8 for _ in range(N)]
   77|     y_rr = [rng.gauss(0.3, 0.8) for _ in range(N)]
   78|     y_win = [1 if r > 0 else 0 for r in y_rr]
   79| 
   80|     cand = ZoneCandidate(
   81|         mu={'depth':0.55,'body':0.65,'disp':2.0},
   82|         sigma={'depth':0.20,'body':0.20,'disp':0.60},
   83|         weights={'depth':0.4,'body':0.3,'disp':0.3},
   84|         threshold=0.4,
   85|     )
   86|     stable, score, splits = StabilityChecker.check(X, y_rr, y_win, cand)
   87|     print(f"  PASS StabilityChecker: stable={stable} score={score:.3f} splits={len(splits)}")

### bitnet._smoke_test:test_zone_gate  (src/bitnet/_smoke_test.py:90-106)
   90| def test_zone_gate():
   91|     from live_engine import BitNetZoneGate
   92| 
   93|     g = BitNetZoneGate.disabled()
   94|     r = g.check([0.5]*11)
   95|     assert r['allowed'] == True, "Disabled gate must allow all"
   96|     print(f"  PASS BitNetZoneGate disabled: allowed={r['allowed']} reason={r['reason']}")
   97| 
   98|     g2 = BitNetZoneGate(zone_path='models/zone_registry_nonexistent.json')
   99|     r2 = g2.check([0.5]*11)
  100|     # Fail-CLOSED: an unloadable registry blocks. This assertion previously read
  101|     # "Missing registry must fail-open" — that was never the behaviour (score 0.0
  102|     # fails the cluster threshold downstream); the name and the assertion had drifted
  103|     # from the code together.
  104|     assert r2['allowed'] == False, "Missing registry must fail-closed (blocks)"
  105|     assert r2['score'] == 0.0, "Missing registry must score 0.0"
  106|     print(f"  PASS BitNetZoneGate missing registry: allowed={r2['allowed']} reason={r2['reason']}")

### bitnet._smoke_test:test_scoring_engine_api  (src/bitnet/_smoke_test.py:109-119)
  109| def test_scoring_engine_api():
  110|     from engines.scoring_engine import compute_gaussian_score
  111|     params = {
  112|         'mu':      {'depth':0.5,'body':0.6,'disp':2.0},
  113|         'sigma':   {'depth':0.1,'body':0.1,'disp':0.4},
  114|         'weights': {'depth':0.4,'body':0.3,'disp':0.3},
  115|         'threshold': 0.7,
  116|     }
  117|     s = compute_gaussian_score([0.5, 0.6, 2.0, 0, 1, 0, 0, 0, 0, 0, 0], params)
  118|     assert abs(s - 1.0) < 1e-6, f"Expected 1.0, got {s}"
  119|     print(f"  PASS scoring_engine.compute_gaussian_score: {s:.6f}")

### bitnet._smoke_test:test_train_pipeline_has_bitnet  (src/bitnet/_smoke_test.py:122-127)
  122| def test_train_pipeline_has_bitnet():
  123|     import ast
  124|     src = open('train_pipeline.py', encoding='utf-8', errors='replace').read()
  125|     ast.parse(src)
  126|     assert 'def run_bitnet_search' in src
  127|     print("  PASS train_pipeline.py: run_bitnet_search defined, syntax OK")
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.zone_cosine_searcher:ZoneCandidate.__init__  src/bitnet/zone_cosine_searcher.py:55  `def __init__(`
- bitnet.zone_cosine_searcher:compute_gaussian_score_from_candidate  src/bitnet/zone_cosine_searcher.py:172  `def compute_gaussian_score_from_candidate(`  - Score a feature vector against a ZoneCandidate.
- engines.scoring_engine:compute_gaussian_score  src/engines/scoring_engine.py:64  `def compute_gaussian_score(features: list, params: dict) -> float:`  - Compute weighted Gaussian score from a feature vector and zone params.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.check[4], ?.disabled[2]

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


============================== PACKET C-0037 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0037 (tier C) - root bitnet._smoke_test:test_evaluate_subset
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): test_evaluate_subset -> ZoneCandidate.__init__ -> _evaluate_subset -> compute_gaussian_score_from_candidate
- Called from: bitnet._smoke_test:test_gaussian_scoring, bitnet._smoke_test:test_stability_checker, bitnet.forward_tester:ForwardTester.validate, bitnet.stability_checker:StabilityChecker.check

CODE (only these functions are under review; STUBS are context only)
### bitnet._smoke_test:test_evaluate_subset  (src/bitnet/_smoke_test.py:46-66)
   46| def test_evaluate_subset():
   47|     import random
   48|     from bitnet.zone_cosine_searcher import ZoneCandidate, _evaluate_subset
   49| 
   50|     rng = random.Random(99)
   51|     N = 200
   52|     X    = [[rng.uniform(0.3,0.8), rng.uniform(0.4,0.9), rng.uniform(1.0,3.0)] + [0]*8 for _ in range(N)]
   53|     y_rr = [rng.gauss(0.4, 0.8) for _ in range(N)]
   54|     y_win = [1 if r > 0 else 0 for r in y_rr]
   55| 
   56|     cand = ZoneCandidate(
   57|         mu={'depth':0.55,'body':0.65,'disp':2.0},
   58|         sigma={'depth':0.15,'body':0.15,'disp':0.5},
   59|         weights={'depth':0.4,'body':0.3,'disp':0.3},
   60|         threshold=0.5,
   61|     )
   62|     m = _evaluate_subset(X, y_rr, y_win, cand)
   63|     assert m['trade_count'] > 0, "Expected some trades to pass"
   64|     assert 0 <= m['winrate'] <= 1
   65|     assert 0 <= m['max_drawdown'] <= 1
   66|     print(f"  PASS _evaluate_subset: n={m['trade_count']} avg_rr={m['avg_rr']:.3f} wr={m['winrate']:.2f}")

### bitnet.zone_cosine_searcher:ZoneCandidate.__init__  (src/bitnet/zone_cosine_searcher.py:55-73)
   55|     def __init__(
   56|         self,
   57|         mu:        Dict[str, float],
   58|         sigma:     Dict[str, float],
   59|         weights:   Dict[str, float],
   60|         threshold: float = 0.7,
   61|         meta:      Optional[dict] = None,
   62|     ) -> None:
   63|         if set(mu) != set(sigma) or set(mu) != set(weights):
   64|             raise ValueError(
   65|                 "ZoneCandidate: mu, sigma, and weights must have identical keys. "
   66|                 f"Got mu={set(mu)}, sigma={set(sigma)}, weights={set(weights)}"
   67|             )
   68|         # Clamp sigma to avoid div-by-zero in Gaussian scoring
   69|         self.mu        = dict(mu)
   70|         self.sigma     = {k: max(v, 1e-9) for k, v in sigma.items()}
   71|         self.weights   = dict(weights)
   72|         self.threshold = float(threshold)
   73|         self.meta      = dict(meta) if meta else {}

### bitnet.zone_cosine_searcher:_evaluate_subset  (src/bitnet/zone_cosine_searcher.py:289-346)
  289| def _evaluate_subset(
  290|     X:         List[List[float]],
  291|     y_rr:      List[float],
  292|     y_win:     List[int],
  293|     candidate: ZoneCandidate,
  294| ) -> dict:
  295|     """
  296|     Evaluate a ZoneCandidate over a labelled feature subset.
  297| 
  298|     For each sample, score it against the candidate.  If score ≥ threshold,
  299|     the sample is counted as a "matched trade".
  300| 
  301|     Returns
  302|     -------
  303|     dict with keys:
  304|         trade_count  : int   — number of matched samples
  305|         avg_rr       : float — mean RR of matched trades (0.0 if none)
  306|         winrate      : float — fraction of matched trades with y_win == 1
  307|         max_drawdown : float — maximum peak-to-trough cumulative RR drawdown
  308|                                (0.0 if fewer than 2 matched trades)
  309|     """
  310|     matched_rr:  List[float] = []
  311|     matched_win: List[int]   = []
  312| 
  313|     for i, vec in enumerate(X):
  314|         score = compute_gaussian_score_from_candidate(vec, candidate)
  315|         if score >= candidate.threshold:
  316|             matched_rr.append(y_rr[i])
  317|             matched_win.append(y_win[i])
  318| 
  319|     n = len(matched_rr)
  320|     if n == 0:
  321|         return {"trade_count": 0, "avg_rr": 0.0, "winrate": 0.0, "max_drawdown": 0.0}
  322| 
  323|     avg_rr  = sum(matched_rr) / n
  324|     winrate = sum(matched_win) / n
  325| 
  326|     # Max drawdown on cumulative RR equity curve, clamped to [0, 1]
  327|     max_drawdown = 0.0
  328|     if n >= 2:
  329|         peak       = 0.0
  330|         cumulative = 0.0
  331|         for rr in matched_rr:
  332|             cumulative += rr
  333|             if cumulative > peak:
  334|                 peak = cumulative
  335|             if peak > 0:
  336|                 dd = (peak - cumulative) / peak
  337|                 if dd > max_drawdown:
  338|                     max_drawdown = dd
  339|         max_drawdown = min(1.0, max(0.0, max_drawdown))
  340| 
  341|     return {
  342|         "trade_count":  n,
  343|         "avg_rr":       round(avg_rr, 6),
  344|         "winrate":      round(winrate, 6),
  345|         "max_drawdown": round(max_drawdown, 6),
  346|     }

### bitnet.zone_cosine_searcher:compute_gaussian_score_from_candidate  (src/bitnet/zone_cosine_searcher.py:172-219)
  172| def compute_gaussian_score_from_candidate(
  173|     features:  List[float],
  174|     candidate: ZoneCandidate,
  175| ) -> float:
  176|     """
  177|     Score a feature vector against a ZoneCandidate.
  178| 
  179|     The score is a weighted product of per-feature Gaussian terms:
  180| 
  181|         g_k = exp( -0.5 * ((x_k - mu_k) / sigma_k)^2 )
  182|         score = sum(w_k * g_k) / sum(w_k)
  183| 
  184|     Returns
  185|     -------
  186|     float in [0, 1].  Returns 0.0 if weights sum to zero.
  187| 
  188|     Parameters
  189|     ----------
  190|     features  : list[float] — ordered feature vector; must have at least
  191|                 len(candidate.mu) elements (extra elements are ignored)
  192|     candidate : ZoneCandidate
  193|     """
  194|     keys    = list(candidate.mu.keys())
  195|     n_keys  = len(keys)
  196| 
  197|     if len(features) < n_keys:
  198|         raise ValueError(
  199|             f"compute_gaussian_score_from_candidate: features has {len(features)} "
  200|             f"elements but candidate needs {n_keys} (keys={keys})"
  201|         )
  202| 
  203|     total_weight = 0.0
  204|     weighted_sum = 0.0
  205| 
  206|     for i, key in enumerate(keys):
  207|         mu_k    = candidate.mu[key]
  208|         sigma_k = candidate.sigma[key]       # already clamped ≥ 1e-9
  209|         w_k     = candidate.weights[key]
  210| 
  211|         z        = (features[i] - mu_k) / sigma_k
  212|         gauss_k  = math.exp(-0.5 * z * z)
  213| 
  214|         weighted_sum  += w_k * gauss_k
  215|         total_weight  += w_k
  216| 
  217|     if total_weight == 0.0:
  218|         return 0.0
  219|     return min(1.0, max(0.0, weighted_sum / total_weight))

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


============================== PACKET C-0038 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0038 (tier C) - root bitnet.adapters:CrtGateAdapter.id
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CrtGateAdapter.id -> CrtGateAdapter.adapt [i] -> ResearchAdapter.__init__ [i] -> ResearchAdapter.id [i] -> ResearchAdapter.adapt [i] -> IdentityAdapter.__init__ [i] -> CrtGateAdapter.__init__ -> IdentityAdapter.id [i]
- Called from: bitnet.composition:load_legacy_composition

CODE (only these functions are under review; STUBS are context only)
### bitnet.adapters:CrtGateAdapter.adapt  (src/bitnet/adapters.py:39-60)
   39|     def adapt(
   40|         self,
   41|         heads: HeadOutputs,
   42|         context: Optional[Mapping[str, Any]] = None,
   43|     ) -> Prediction:
   44|         c = float(heads.confidence)
   45|         if c != c or c < 0.0 or c > 1.0:
   46|             # Soft clamp only for non-finite safety; legacy sigmoid is already [0,1]
   47|             if c != c:
   48|                 raise ValueError("CrtGateAdapter: confidence is NaN")
   49|             c = max(0.0, min(1.0, c))
   50|         return Prediction(
   51|             confidence=c,
   52|             schema_version=self._schema,
   53|             feature_dim=self._dim,
   54|             feature_order_hash=self._hash,
   55|             encoder_id=self._enc,
   56|             backbone_id=self._bb,
   57|             heads_id=self._hd,
   58|             adapter_id=self.id_,
   59|             heads={"confidence": c},
   60|         )

### bitnet.adapters:ResearchAdapter.__init__  (src/bitnet/adapters.py:68-83)
   68|     def __init__(
   69|         self,
   70|         *,
   71|         schema_version: str,
   72|         feature_dim: int,
   73|         feature_order_hash: str = "",
   74|         encoder_id: str = "",
   75|         backbone_id: str = "",
   76|         heads_id: str = "",
   77|     ):
   78|         self._schema = schema_version
   79|         self._dim = feature_dim
   80|         self._hash = feature_order_hash
   81|         self._enc = encoder_id
   82|         self._bb = backbone_id
   83|         self._hd = heads_id

### bitnet.adapters:ResearchAdapter.adapt  (src/bitnet/adapters.py:88-109)
   88|     def adapt(
   89|         self,
   90|         heads: HeadOutputs,
   91|         context: Optional[Mapping[str, Any]] = None,
   92|     ) -> Prediction:
   93|         hmap: Dict[str, float] = {"confidence": float(heads.confidence)}
   94|         if heads.win_probability is not None:
   95|             hmap["win_probability"] = float(heads.win_probability)
   96|         if heads.expected_rr is not None:
   97|             hmap["expected_rr"] = float(heads.expected_rr)
   98|         return Prediction(
   99|             confidence=float(heads.confidence),
  100|             schema_version=self._schema,
  101|             feature_dim=self._dim,
  102|             feature_order_hash=self._hash,
  103|             encoder_id=self._enc,
  104|             backbone_id=self._bb,
  105|             heads_id=self._hd,
  106|             adapter_id=self.id_,
  107|             heads=hmap,
  108|             embedding=list(heads.embedding) if heads.embedding is not None else None,
  109|         )

### bitnet.adapters:CrtGateAdapter.__init__  (src/bitnet/adapters.py:19-34)
   19|     def __init__(
   20|         self,
   21|         *,
   22|         schema_version: str,
   23|         feature_dim: int,
   24|         feature_order_hash: str = "",
   25|         encoder_id: str = "",
   26|         backbone_id: str = "",
   27|         heads_id: str = "",
   28|     ):
   29|         self._schema = schema_version
   30|         self._dim = feature_dim
   31|         self._hash = feature_order_hash
   32|         self._enc = encoder_id
   33|         self._bb = backbone_id
   34|         self._hd = heads_id
TRIVIAL (omitted, <= 4 lines): CrtGateAdapter.id, ResearchAdapter.id, IdentityAdapter.__init__, IdentityAdapter.id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.runtime_types.Prediction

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


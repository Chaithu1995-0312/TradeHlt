
============================== PACKET C-0193 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0193 (tier C) - root training.trade_net_v2:TradeNetV2.predict
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
  [training.trade_net_v2] (authority: src/training/trade_net_v2.py module docstring; F-005)
  - TradeNet v2: 3 independent sigmoid heads (p_tp1, p_tp2, p_survives_be); pure-numpy inference; composite tradenet_score = weighted blend consumed by FusionEngine.neural. BUILT but UNWIRED (F-005): the fusion neural slot is a permanent stub.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetV2.predict -> TradeNetV2._predict_v2 -> _relu -> _sigmoid -> TradeNetV2._predict_legacy -> StandardScaler.transform_one [i]
- Called from: engines.live_engine:LiveEngine.process, engines.ml_gaussian_engine:MLGaussianEngine.compute, research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.score_bar, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained, scripts.analysis.run_gaussian_xauusd_2m:main
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.trade_net_v2:TradeNetV2.predict  (src/training/trade_net_v2.py:345-370)
  345|     def predict(self, features: dict) -> Optional[dict]:
  346|         """Run forward pass.
  347| 
  348|         Returns
  349|         -------
  350|         dict | None
  351|             ``None`` when no model is available for this instrument (mode=missing).
  352|             For v2 envelopes: full dict with all probabilities and composite.
  353|             For legacy v1 .pth: composite is the single v1 sigmoid; head fields
  354|             are ``None``.
  355|         """
  356|         if self._mode == "missing":
  357|             return None
  358| 
  359|         try:
  360|             from features.dataset_builder import extract_feature_vector
  361|             vec = extract_feature_vector(features)
  362|         except Exception as exc:
  363|             log.warning("TradeNetV2: feature extraction failed — %s", exc)
  364|             return None
  365| 
  366|         if self._mode == "v2":
  367|             return self._predict_v2(vec)
  368|         if self._mode == "legacy_v1":
  369|             return self._predict_legacy(vec)
  370|         return None

### training.trade_net_v2:TradeNetV2._predict_v2  (src/training/trade_net_v2.py:372-399)
  372|     def _predict_v2(self, vec: list) -> dict:
  373|         x = np.asarray(vec, dtype=np.float32)
  374|         if self._scaler_mean is not None and self._scaler_std is not None:
  375|             x = (x - self._scaler_mean) / self._scaler_std
  376| 
  377|         # Trunk: linear -> relu -> linear -> relu  (two linears, relu after each)
  378|         h = x
  379|         for w, b in self._trunk:
  380|             h = _relu(h @ w.T + b)
  381| 
  382|         scores = {}
  383|         for hn in ("p_tp1", "p_tp2", "p_survives_be"):
  384|             w, b = self._heads[hn]
  385|             logit = float((h @ w.T + b).item()) if w.ndim == 2 else float(h @ w + b)
  386|             scores[hn] = _sigmoid(logit)
  387| 
  388|         composite = (
  389|             COMPOSITE_WEIGHTS[0] * scores["p_tp1"]
  390|             + COMPOSITE_WEIGHTS[1] * scores["p_tp2"]
  391|             + COMPOSITE_WEIGHTS[2] * scores["p_survives_be"]
  392|         )
  393|         return {
  394|             "tradenet_score": float(composite),
  395|             "p_tp1": float(scores["p_tp1"]),
  396|             "p_tp2": float(scores["p_tp2"]),
  397|             "p_survives_be": float(scores["p_survives_be"]),
  398|             "schema_version": SCHEMA_VERSION_V2,
  399|         }

### training.trade_net_v2:_sigmoid  (src/training/trade_net_v2.py:52-57)
   52| def _sigmoid(x: float) -> float:
   53|     if x >= 0:
   54|         z = math.exp(-x)
   55|         return 1.0 / (1.0 + z)
   56|     z = math.exp(x)
   57|     return z / (1.0 + z)

### training.trade_net_v2:TradeNetV2._predict_legacy  (src/training/trade_net_v2.py:401-428)
  401|     def _predict_legacy(self, vec: list) -> Optional[dict]:
  402|         n = self._v1_n_features
  403|         if not n or len(vec) != int(n):
  404|             # Longer vectors are not sliced. Shorter vectors are not scored
  405|             # as a neutral 0.5. Length mismatch is missing, same as no model.
  406|             log.error(
  407|                 "TradeNetV2 legacy: feature vector len=%d != model n_features=%s",
  408|                 len(vec), n,
  409|             )
  410|             return None
  411|         import torch
  412|         if self._v1_scaler is not None:
  413|             try:
  414|                 vec = self._v1_scaler.transform_one(vec)
  415|             except Exception:
  416|                 pass
  417|         try:
  418|             x = torch.tensor(vec, dtype=torch.float32).unsqueeze(0)
  419|             with torch.no_grad():
  420|                 score = float(self._v1_model(x).item())
  421|         except Exception as exc:
  422|             log.warning("TradeNetV2 legacy forward failed — %s", exc)
  423|             score = 0.5
  424|         return {
  425|             "tradenet_score": max(0.0, min(1.0, score)),
  426|             "p_tp1": None, "p_tp2": None, "p_survives_be": None,
  427|             "schema_version": "legacy_v1",
  428|         }
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
TRIVIAL (omitted, <= 4 lines): _relu, StandardScaler.transform_one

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


============================== PACKET C-0194 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0194 (tier C) - root training.trade_net_v2:make_neural_fn_v2
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
  [training.trade_net_v2] (authority: src/training/trade_net_v2.py module docstring; F-005)
  - TradeNet v2: 3 independent sigmoid heads (p_tp1, p_tp2, p_survives_be); pure-numpy inference; composite tradenet_score = weighted blend consumed by FusionEngine.neural. BUILT but UNWIRED (F-005): the fusion neural slot is a permanent stub.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): make_neural_fn_v2 -> TradeNetV2.__init__ -> TradeNetV2._resolve_and_load -> TradeNetV2._resolve_from_registry -> TradeNetV2._enter_missing_mode -> TradeNetV2._emit_event -> TradeNetV2._load_legacy_v1 -> _build_model
- Called from: research.model_runners.adapters.tradenet:TradeNetAdapter.__init__, scripts.analysis.implementation_model_validation_xauusd:validate_tradenet, training.trade_net_v2:TradeNetV2._load_v2_envelope, training.trainer:load_model, training.trainer:train
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.trade_net_v2:make_neural_fn_v2  (src/training/trade_net_v2.py:440-468)
  440| def make_neural_fn_v2(instrument: Optional[str] = None,
  441|                       model_path: Optional[str] = None):
  442|     """Wrapper for TradeNet v2 (3-head survival classifier) that preserves the
  443|     ``Callable[[dict], float] -> float`` interface FusionEngine.neural expects.
  444| 
  445|     Returns the composite ``0.4·p_tp1 + 0.4·p_tp2 + 0.2·p_survives_be`` for v2
  446|     envelopes; falls back to the single sigmoid for legacy v1 .pth via the
  447|     TradeNetV2 bridge. When no model is registered for the instrument, returns
  448|     ``None`` so FusionEngine renormalises remaining engines (lines 599-606).
  449| 
  450|     Parameters
  451|     ----------
  452|     instrument : per-instrument lookup via TradeNetRegistry.__active__[instrument]
  453|     model_path : explicit envelope path; overrides registry lookup
  454| 
  455|     Usage
  456|     -----
  457|         from training.trade_net_v2 import make_neural_fn_v2
  458|         fusion = FusionEngine(..., neural_fn=make_neural_fn_v2(instrument="ETHUSDT"))
  459|     """
  460|     tnv2 = TradeNetV2(model_path=model_path, instrument=instrument)
  461| 
  462|     def _infer_v2(features: dict):
  463|         result = tnv2.predict(features)
  464|         if result is None:
  465|             return None
  466|         return float(result["tradenet_score"])
  467| 
  468|     return _infer_v2

### training.trade_net_v2:TradeNetV2.__init__  (src/training/trade_net_v2.py:83-107)
   83|     def __init__(
   84|         self,
   85|         model_path: Optional[str | Path] = None,
   86|         *,
   87|         instrument: Optional[str] = None,
   88|     ) -> None:
   89|         self.instrument: Optional[str] = instrument
   90|         self.model_path: Optional[Path] = Path(model_path) if model_path else None
   91|         self.version: Optional[str] = None
   92|         self.schema_version: str = "unknown"
   93| 
   94|         # Mode: "v2" (numpy envelope), "legacy_v1" (.pth via torch), "missing"
   95|         self._mode: str = "missing"
   96|         # v2 weights
   97|         self._trunk: list[tuple[np.ndarray, np.ndarray]] = []
   98|         self._heads: dict[str, tuple[np.ndarray, np.ndarray]] = {}
   99|         self._scaler_mean: Optional[np.ndarray] = None
  100|         self._scaler_std: Optional[np.ndarray] = None
  101|         self._feature_names: Optional[list[str]] = None
  102|         # legacy v1
  103|         self._v1_model = None
  104|         self._v1_scaler = None
  105|         self._v1_n_features: int = 0
  106| 
  107|         self._resolve_and_load()

### training.trade_net_v2:TradeNetV2._resolve_and_load  (src/training/trade_net_v2.py:111-141)
  111|     def _resolve_and_load(self) -> None:
  112|         if self.model_path is None and self.instrument:
  113|             self._resolve_from_registry()
  114| 
  115|         if self.model_path is None or not self.model_path.exists():
  116|             self._enter_missing_mode()
  117|             return
  118| 
  119|         # Decide route by file shape — .pth is always legacy; JSON is inspected.
  120|         suffix = self.model_path.suffix.lower()
  121|         if suffix == ".pth":
  122|             self._load_legacy_v1()
  123|             return
  124| 
  125|         try:
  126|             envelope = json.loads(self.model_path.read_text(encoding="utf-8"))
  127|         except Exception as exc:
  128|             log.error("TradeNetV2: failed to read envelope %s — %s", self.model_path, exc)
  129|             self._enter_missing_mode()
  130|             return
  131| 
  132|         if envelope.get("schema_version") == SCHEMA_VERSION_V2:
  133|             self._load_v2_envelope(envelope)
  134|         else:
  135|             # JSON file but wrong / missing schema_version — treat as legacy attempt.
  136|             log.warning(
  137|                 "TradeNetV2: envelope %s has schema_version=%r (expected %r). "
  138|                 "Attempting legacy bridge.",
  139|                 self.model_path, envelope.get("schema_version"), SCHEMA_VERSION_V2,
  140|             )
  141|             self._load_legacy_v1()

### training.trade_net_v2:TradeNetV2._resolve_from_registry  (src/training/trade_net_v2.py:143-161)
  143|     def _resolve_from_registry(self) -> None:
  144|         try:
  145|             from core.model_registry import (
  146|                 get_active_tradenet_version,
  147|                 get_active_tradenet_entry,
  148|             )
  149|         except Exception as exc:
  150|             log.warning("TradeNetV2: cannot import model_registry — %s", exc)
  151|             return
  152|         version = get_active_tradenet_version(self.instrument or "")
  153|         if not version:
  154|             return
  155|         entry = get_active_tradenet_entry(self.instrument)
  156|         if not entry:
  157|             return
  158|         self.version = version
  159|         mf = entry.get("model_file")
  160|         if mf:
  161|             self.model_path = Path(mf)

### training.trade_net_v2:TradeNetV2._enter_missing_mode  (src/training/trade_net_v2.py:163-178)
  163|     def _enter_missing_mode(self) -> None:
  164|         self._mode = "missing"
  165|         self._emit_event(
  166|             "TRADENET_MISSING", "CRITICAL",
  167|             {
  168|                 "instrument": self.instrument,
  169|                 "model_path": str(self.model_path) if self.model_path else None,
  170|                 "note": "no v2 envelope and no legacy v1 .pth found for instrument; "
  171|                         "TradeNet will return None and FusionEngine will renormalize "
  172|                         "remaining engines.",
  173|             },
  174|         )
  175|         log.error(
  176|             "TradeNetV2: no model resolved for instrument=%r — predict() will return None.",
  177|             self.instrument,
  178|         )

### training.trade_net_v2:TradeNetV2._emit_event  (src/training/trade_net_v2.py:432-437)
  432|     def _emit_event(self, event: str, severity: str, payload: dict) -> None:
  433|         try:
  434|             from utils.integrity_events import emit_integrity_event
  435|             emit_integrity_event(event, severity, "trade_net_v2", payload)
  436|         except Exception:
  437|             pass

### training.trade_net_v2:TradeNetV2._load_legacy_v1  (src/training/trade_net_v2.py:279-341)
  279|     def _load_legacy_v1(self) -> None:
  280|         try:
  281|             import torch
  282|             from training.trainer import _build_model, load_tradenet_scaler
  283|         except Exception as exc:
  284|             log.error("TradeNetV2: torch unavailable for legacy load — %s", exc)
  285|             self._enter_missing_mode()
  286|             return
  287| 
  288|         try:
  289|             model = _build_model()
  290|             state = torch.load(self.model_path, map_location="cpu")
  291|             model.load_state_dict(state)
  292|             model.eval()
  293|         except Exception as exc:
  294|             log.error(
  295|                 "TradeNetV2: legacy .pth load failed path=%s — %s",
  296|                 self.model_path, exc,
  297|             )
  298|             self._enter_missing_mode()
  299|             return
  300| 
  301|         # Scaler is stored alongside as {stem}_scaler.json in the SAME directory
  302|         # as the .pth (not necessarily MODELS_DIR root). load_tradenet_scaler()
  303|         # expects a name relative to MODELS_DIR — fall back to direct read.
  304|         scaler_path = self.model_path.parent / f"{self.model_path.stem}_scaler.json"
  305|         scaler = None
  306|         if scaler_path.exists():
  307|             try:
  308|                 from training.trainer import StandardScaler
  309|                 scaler = StandardScaler.from_dict(json.loads(scaler_path.read_text()))
  310|             except Exception as exc:
  311|                 log.warning(
  312|                     "TradeNetV2: legacy scaler load failed path=%s — %s",
  313|                     scaler_path, exc,
  314|                 )
  315| 
  316|         # Infer n_features from first linear layer
  317|         try:
  318|             n_features = int(next(model.parameters()).shape[1])
  319|         except Exception:
  320|             n_features = 38
  321| 
  322|         self._v1_model = model
  323|         self._v1_scaler = scaler
  324|         self._v1_n_features = n_features
  325|         self._mode = "legacy_v1"
  326|         self.schema_version = "legacy_v1"
  327|         self._emit_event(
  328|             "TRADENET_LEGACY_LOAD", "CRITICAL",
  329|             {
  330|                 "instrument": self.instrument,
  331|                 "model_path": str(self.model_path),
  332|                 "n_features": n_features,
  333|                 "note": "loaded legacy v1 .pth under bridge; only tradenet_score is "
  334|                         "produced (p_tp1/p_tp2/p_survives_be = None). Train and "
  335|                         "promote a v2 envelope for this instrument to upgrade.",
  336|             },
  337|         )
  338|         log.warning(
  339|             "TradeNetV2: legacy v1 bridge active for instrument=%s path=%s",
  340|             self.instrument, self.model_path,
  341|         )

### training.trainer:_build_model  (src/training/trainer.py:689-709)
  689| def _build_model():
  690|     """Return a fresh TradeNet. Called lazily to avoid torch import at module load."""
  691|     import torch.nn as nn
  692| 
  693|     class TradeNet(nn.Module):
  694|         def __init__(self):
  695|             super().__init__()
  696|             self.net = nn.Sequential(
  697|                 nn.Linear(N_FEATURES, 32),
  698|                 nn.ReLU(),
  699|                 nn.Dropout(0.2),
  700|                 nn.Linear(32, 16),
  701|                 nn.ReLU(),
  702|                 nn.Linear(16, 1),
  703|                 nn.Sigmoid(),
  704|             )
  705| 
  706|         def forward(self, x):
  707|             return self.net(x)
  708| 
  709|     return TradeNet()
STUBS (callees outside this flow - signature + first docstring line only)
- training.trade_net_v2:TradeNetV2._load_v2_envelope  src/training/trade_net_v2.py:182  `def _load_v2_envelope(self, envelope: dict) -> None:`
- core.model_registry:get_active_tradenet_version  src/core/model_registry.py:1489  `def get_active_tradenet_version(instrument: str) -> Optional[str]:`
- core.model_registry:get_active_tradenet_entry  src/core/model_registry.py:1485  `def get_active_tradenet_entry(instrument: Optional[str] = None) -> Optional[dict]:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314]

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


============================== PACKET C-0195 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0195 (tier C) - root training.train_pipeline:run_training_pipeline
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.train_pipeline] (authority: src/training/train_pipeline.py module docstring; training-calibration.md)
  - run_training_pipeline: load -> validate_dataset -> prepare_vectors -> model_fn -> Phase-5 calibration gate -> save. run_gaussian_update: 8-step Gaussian update (validate logs -> build dataset -> train -> CV -> Phase-5 gate -> register -> promote). Business logic only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_training_pipeline -> load_training_data -> validate_training_dataset -> validate_training_record -> prepare_training_vectors
- Called from: scripts.training.train_pipeline:_cli

CODE (only these functions are under review; STUBS are context only)
### training.train_pipeline:run_training_pipeline  (src/training/train_pipeline.py:153-217)
  153| def run_training_pipeline(
  154|     data_path: str,
  155|     model_fn: Callable,
  156|     output_path: Optional[str] = None,
  157|     threshold: float = 0.5,
  158|     calibration_fn: Optional[Callable] = None,
  159| ) -> dict:
  160|     """
  161|     Full TradeNet training pipeline.
  162| 
  163|     Steps
  164|     -----
  165|     1. Load training data from JSON file.
  166|     2. Validate dataset (raises ValueError if below MIN_RECORDS_TO_TRAIN).
  167|     3. Prepare canonical feature vectors via extract_feature_vector.
  168|     4. Run model_fn(X, y) → results dict.
  169|     5. Phase-5 calibration gate (if calibration_fn provided).
  170|     6. Save results to output_path (if provided).
  171| 
  172|     Parameters
  173|     ----------
  174|     data_path      : path to training data JSON
  175|     model_fn       : callable(X, y) → dict with training results
  176|     output_path    : optional path to persist results JSON
  177|     threshold      : decision threshold (passed through to results)
  178|     calibration_fn : optional calibration_fn(X, y) → dict
  179|                      (from phase5_calibration.make_calibration_fn)
  180| 
  181|     Returns
  182|     -------
  183|     results dict including dataset_validation and (optionally) calibration keys.
  184|     """
  185|     records = load_training_data(data_path)
  186|     records, validation_report = validate_training_dataset(records)
  187|     X, y = prepare_training_vectors(records)
  188| 
  189|     log.info(
  190|         "Training on %d samples with %d features each",
  191|         len(X), len(X[0]) if X else 0,
  192|     )
  193| 
  194|     results = model_fn(X, y)
  195|     results["dataset_validation"] = validation_report
  196| 
  197|     if calibration_fn is not None:
  198|         log.info("Phase5Calibration: running post-training calibration gate…")
  199|         calibration_result = calibration_fn(X, y)
  200|         results["calibration"] = calibration_result
  201|         if not calibration_result.get("integration_approved", False):
  202|             raise RuntimeError(
  203|                 "Phase5Calibration gate FAILED — model not approved for registration. "
  204|                 f"Verdict: {calibration_result.get('verdict', 'unknown')}"
  205|             )
  206|         log.info("Phase5Calibration: %s", calibration_result.get("verdict", ""))
  207| 
  208|     if output_path:
  209|         os.makedirs(
  210|             os.path.dirname(output_path) if os.path.dirname(output_path) else ".",
  211|             exist_ok=True,
  212|         )
  213|         with open(output_path, "w") as f:
  214|             json.dump(results, f, indent=2)
  215|         log.info("Training results saved → %s", output_path)
  216| 
  217|     return results

### training.train_pipeline:load_training_data  (src/training/train_pipeline.py:57-65)
   57| def load_training_data(path: str) -> list:
   58|     """Load training records from a JSON file."""
   59|     if not os.path.exists(path):
   60|         raise FileNotFoundError(f"Training data not found: {path}")
   61|     with open(path, "r") as f:
   62|         data = json.load(f)
   63|     if not isinstance(data, list):
   64|         raise ValueError("Training data must be a list of records")
   65|     return data

### training.train_pipeline:validate_training_dataset  (src/training/train_pipeline.py:85-146)
   85| def validate_training_dataset(records: list) -> tuple:
   86|     """
   87|     Validate a binary-label training dataset; skip bad records; raise if below threshold.
   88| 
   89|     Returns (valid_records, report_dict).
   90|     """
   91|     from features.dataset_builder import extract_feature_vector
   92| 
   93|     report = {
   94|         "total":                len(records),
   95|         "valid":                0,
   96|         "skipped_bad_record":   0,
   97|         "skipped_bad_features": 0,
   98|         "warnings":             [],
   99|         "errors":               [],
  100|     }
  101|     valid_records = []
  102| 
  103|     for i, record in enumerate(records):
  104|         try:
  105|             validate_training_record(record)
  106|         except ValueError as exc:
  107|             report["skipped_bad_record"] += 1
  108|             report["warnings"].append(f"Record {i}: {exc}")
  109|             continue
  110|         try:
  111|             fv = record["features"]
  112|             if isinstance(fv, list):
  113|                 if len(fv) != CANONICAL_FEATURE_DIM:
  114|                     raise ValueError(f"Feature vector length {len(fv)} != {CANONICAL_FEATURE_DIM}")
  115|             else:
  116|                 extract_feature_vector(fv)
  117|         except (ValueError, TypeError, KeyError) as exc:
  118|             report["skipped_bad_features"] += 1
  119|             report["warnings"].append(f"Record {i}: bad feature vector — {exc}")
  120|             continue
  121|         valid_records.append(record)
  122| 
  123|     report["valid"] = len(valid_records)
  124| 
  125|     if report["valid"] < MIN_RECORDS_RECOMMEND:
  126|         msg = (
  127|             f"Only {report['valid']} valid records — "
  128|             f"recommend {MIN_RECORDS_RECOMMEND}+ for reliable training."
  129|         )
  130|         report["warnings"].append(msg)
  131|         log.warning("DatasetValidation: %s", msg)
  132| 
  133|     if report["valid"] < MIN_RECORDS_TO_TRAIN:
  134|         raise ValueError(
  135|             f"Dataset validation failed: {report['valid']} valid records, "
  136|             f"minimum required is {MIN_RECORDS_TO_TRAIN}. "
  137|             f"Skipped {report['skipped_bad_record']} bad records, "
  138|             f"{report['skipped_bad_features']} bad feature vectors."
  139|         )
  140| 
  141|     log.info(
  142|         "DatasetValidation passed: %d/%d valid (%d bad-record, %d bad-features skipped).",
  143|         report["valid"], report["total"],
  144|         report["skipped_bad_record"], report["skipped_bad_features"],
  145|     )
  146|     return valid_records, report

### training.train_pipeline:validate_training_record  (src/training/train_pipeline.py:46-54)
   46| def validate_training_record(record: dict) -> bool:
   47|     """Validate a single binary-label training record."""
   48|     if "features" not in record:
   49|         raise ValueError("Training record missing 'features' key")
   50|     if "label" not in record:
   51|         raise ValueError("Training record missing 'label' key")
   52|     if record["label"] not in (0, 1):
   53|         raise ValueError(f"Invalid label: {record['label']}. Must be 0 or 1.")
   54|     return True

### training.train_pipeline:prepare_training_vectors  (src/training/train_pipeline.py:68-82)
   68| def prepare_training_vectors(records: list) -> tuple:
   69|     """
   70|     Convert binary-label records to (X, y) using canonical extract_feature_vector.
   71| 
   72|     Raises ValueError / TypeError / AssertionError on malformed records.
   73|     """
   74|     from features.dataset_builder import extract_feature_vector
   75| 
   76|     X, y = [], []
   77|     for i, record in enumerate(records):
   78|         validate_training_record(record)
   79|         fv = record["features"]
   80|         X.append(fv if isinstance(fv, list) else extract_feature_vector(fv))
   81|         y.append(record["label"])
   82|     return X, y
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.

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


============================== PACKET C-0196 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0196 (tier C) - root training.train_pipeline:run_gaussian_update
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.train_pipeline] (authority: src/training/train_pipeline.py module docstring; training-calibration.md)
  - run_training_pipeline: load -> validate_dataset -> prepare_vectors -> model_fn -> Phase-5 calibration gate -> save. run_gaussian_update: 8-step Gaussian update (validate logs -> build dataset -> train -> CV -> Phase-5 gate -> register -> promote). Business logic only.
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_gaussian_update -> train_gaussian -> StandardScaler.__init__ -> GaussianNBModel.__init__ -> _pearson -> _calibration_error -> GaussianNBModel.predict_proba -> GaussianNBModel.predict_expected_rr [i]
- Called from: engines.live_engine:LiveEngine.process, engines.ml_gaussian_engine:MLGaussianEngine.compute, research.ic002_entry_evolution.evaluate_separation:_fit_predict_logistic, research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.score_bar, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.train_pipeline:run_gaussian_update  (src/training/train_pipeline.py:224-384)
  224| def run_gaussian_update(
  225|     log_paths: list,
  226|     version: str,
  227|     *,
  228|     promote: bool = True,
  229|     force_promote: bool = False,
  230|     model_name: Optional[str] = None,
  231|     save_dataset_path: Optional[str] = None,
  232| ) -> dict:
  233|     """
  234|     Full Gaussian model update pipeline (8 steps).
  235| 
  236|     Steps
  237|     -----
  238|     1. validate_logs(*log_paths)
  239|          Load + pair ENTRY/EXIT fusion log records; check feature integrity.
  240|     2. rr_dataset_builder.build_dataset(trades)
  241|          Align trades with FeaturePipeline; extract (X, y_rr, y_win).
  242|     3. trainer.train_gaussian(X, y_rr)
  243|          Fit GaussianNBModel + StandardScaler on 70% temporal split.
  244|     4. trainer.cross_val_gaussian(X, y_rr)
  245|          Stability gate: corr_std < 0.05 across expanding-window folds.
  246|     5. evaluator.evaluate_gaussian(model, scaler, X_val, y_val)
  247|          Corr + calibration on held-out 30%.
  248|     6. phase5_calibration gate
  249|          All 4 hard gates must pass (min_val_samples, min_corr,
  250|          max_cal_error, cv_stable).
  251|     7. model_registry.register_gaussian(version, model_file, schema, metrics)
  252|          Persist to models/gaussian_registry.json.
  253|     8. model_registry.promote_gaussian(version)  (if promote=True)
  254|          Promote only if new model does not regress by > max_regression vs active.
  255| 
  256|     Parameters
  257|     ----------
  258|     log_paths         : one or more paths to *_fusion.jsonl log files
  259|     version           : registry version key, e.g. "gaussian_v2_2026_04"
  260|     promote           : if False, register but skip promotion step
  261|     force_promote     : bypass regression guard in promote_gaussian()
  262|     model_name        : filename for saved model JSON (default: "{version}.json")
  263|     save_dataset_path : optional path to persist the built dataset JSON
  264| 
  265|     Returns
  266|     -------
  267|     dict with keys:
  268|       approved   : bool   — Phase-5 gate result
  269|       version    : str
  270|       promoted   : bool
  271|       metrics    : dict   (corr, cal_error, n_train, n_val, cv_*)
  272|       verdict    : str
  273|       gate_checks: dict
  274|     """
  275|     from features.dataset_validator import validate_logs
  276|     from training.trainer import train_gaussian, cross_val_gaussian, save_gaussian_model
  277|     from training.evaluator import evaluate_gaussian
  278|     from training.phase5_calibration import make_calibration_fn
  279|     from core.model_registry import register_gaussian, promote_gaussian
  280|     from features.feature_schema import GAUSSIAN_SCHEMA
  281| 
  282|     # ── Step 1: load + validate logs ─────────────────────────────────────────
  283|     log.info("run_gaussian_update[%s]: step 1/8 — validate_logs", version)
  284|     paired_records, val_report = validate_logs(*log_paths)
  285|     if not val_report.is_trainable:
  286|         raise ValueError(
  287|             f"run_gaussian_update: insufficient data — "
  288|             f"{val_report.valid_for_training} valid records "
  289|             f"(minimum {MIN_RECORDS_TO_TRAIN} needed). "
  290|             f"Check fusion logs: {log_paths}"
  291|         )
  292| 
  293|     # ── Step 2: build feature matrix ─────────────────────────────────────────
  294|     # paired_records already have feature_vec + outcome from validate_logs;
  295|     # bypass rr_dataset_builder.build_dataset (which expects raw OHLCV candles
  296|     # for FeaturePipeline) and extract directly.
  297|     log.info("run_gaussian_update[%s]: step 2/8 — build_dataset", version)
  298|     from config_layer.rr.rr_dataset_builder import validate_dataset_integrity
  299|     X     = [r["feature_vec"] for r in paired_records]
  300|     y_rr  = [float(r["outcome"].get("pnl_rr_net", 0.0)) for r in paired_records]
  301|     y_win = [int(bool(r["outcome"].get("win", False))) for r in paired_records]
  302|     validate_dataset_integrity(X, y_rr, y_win)
  303| 
  304|     if save_dataset_path:
  305|         from config_layer.rr.rr_dataset_builder import save_dataset
  306|         save_dataset(X, y_rr, y_win, path=save_dataset_path)
  307|         log.info("run_gaussian_update: dataset saved → %s", save_dataset_path)
  308| 
  309|     # ── Step 3: train ─────────────────────────────────────────────────────────
  310|     log.info("run_gaussian_update[%s]: step 3/8 — train_gaussian", version)
  311|     model, scaler, train_metrics = train_gaussian(X, y_rr)
  312| 
  313|     # ── Step 4: cross-val stability ───────────────────────────────────────────
  314|     log.info("run_gaussian_update[%s]: step 4/8 — cross_val_gaussian", version)
  315|     cv_result = cross_val_gaussian(X, y_rr)
  316|     if not cv_result.get("stable", False):
  317|         log.warning(
  318|             "run_gaussian_update[%s]: CV not stable (corr_std=%.4f). "
  319|             "Continuing — Phase-5 gate will reject if this persists.",
  320|             version, cv_result.get("corr_std", 1.0),
  321|         )
  322| 
  323|     # ── Step 5+6: Phase-5 calibration gate ────────────────────────────────────
  324|     log.info("run_gaussian_update[%s]: steps 5-6/8 — Phase-5 calibration gate", version)
  325|     cal_fn     = make_calibration_fn(model, scaler, label=version)
  326|     cal_result = cal_fn(X, y_rr)
  327| 
  328|     approved    = cal_result["integration_approved"]
  329|     verdict     = cal_result["verdict"]
  330|     merged_metrics = {**train_metrics, **cal_result["metrics"]}
  331| 
  332|     if not approved:
  333|         log.error(
  334|             "run_gaussian_update[%s]: Phase-5 REJECTED — %s", version, verdict
  335|         )
  336|         return {
  337|             "approved":  False,
  338|             "version":   version,
  339|             "promoted":  False,
  340|             "metrics":   merged_metrics,
  341|             "verdict":   verdict,
  342|             "gate_checks": cal_result["gate_checks"],
  343|         }
  344| 
  345|     # ── Step 7: register ──────────────────────────────────────────────────────
  346|     log.info("run_gaussian_update[%s]: step 7/8 — register_gaussian", version)
  347|     _model_name = model_name or f"{version}.json"
  348|     model_path  = save_gaussian_model(
  349|         model, scaler, merged_metrics,
  350|         name=_model_name,
  351|         feature_schema=list(GAUSSIAN_SCHEMA.feature_names),
  352|     )
  353|     register_gaussian(
  354|         version       = version,
  355|         model_file    = str(model_path),
  356|         feature_schema= list(GAUSSIAN_SCHEMA.feature_names),
  357|         metrics       = merged_metrics,
  358|     )
  359| 
  360|     # ── Step 8: promote ───────────────────────────────────────────────────────
  361|     promoted      = False
  362|     promote_reason = "promotion skipped (promote=False)"
  363|     if promote:
  364|         log.info("run_gaussian_update[%s]: step 8/8 — promote_gaussian", version)
  365|         from core.model_registry import _gaussian_registry
  366|         promoted, promote_reason = _gaussian_registry.promote_gaussian(
  367|             version, force=force_promote
  368|         )
  369|     else:
  370|         log.info("run_gaussian_update[%s]: step 8/8 skipped (promote=False)", version)
  371| 
  372|     log.info(
  373|         "run_gaussian_update[%s] COMPLETE | approved=%s promoted=%s | %s",
  374|         version, approved, promoted, promote_reason,
  375|     )
  376| 
  377|     return {
  378|         "approved":    approved,
  379|         "version":     version,
  380|         "promoted":    promoted,
  381|         "metrics":     merged_metrics,
  382|         "verdict":     verdict,
  383|         "gate_checks": cal_result["gate_checks"],
  384|     }

### training.trainer:train_gaussian  (src/training/trainer.py:295-367)
  295| def train_gaussian(
  296|     X:            list[list[float]],
  297|     y_rr:         list[float],
  298|     train_ratio:  float = 0.70,
  299| ) -> tuple[GaussianNBModel, StandardScaler, dict]:
  300|     """
  301|     Train a GaussianNBModel on the full dataset.
  302| 
  303|     Temporal split for in-sample metrics (no shuffle, no leakage).
  304| 
  305|     Parameters
  306|     ----------
  307|     X          : raw (unscaled) 11-feature vectors, time-ordered
  308|     y_rr       : raw pnl_rr_net values
  309|     train_ratio: fraction of X used for training scaler + model
  310| 
  311|     Returns
  312|     -------
  313|     (model, scaler, metrics_dict)
  314|       metrics_dict keys: corr_expected_rr, calibration_error, n_train, n_val
  315|     """
  316|     from features.dataset_builder import rr_to_class
  317| 
  318|     n = len(X)
  319|     if n < MIN_GAUSSIAN_SAMPLES:
  320|         raise ValueError(
  321|             f"train_gaussian: need >= {MIN_GAUSSIAN_SAMPLES} samples, got {n}"
  322|         )
  323| 
  324|     split_idx = max(1, int(n * train_ratio))
  325|     X_tr,  y_tr_rr  = X[:split_idx],  y_rr[:split_idx]
  326|     X_val, y_val_rr = X[split_idx:],  y_rr[split_idx:]
  327| 
  328|     y_cls_tr = [rr_to_class(r) for r in y_tr_rr]
  329| 
  330|     # Fit scaler on training data only
  331|     scaler = StandardScaler()
  332|     scaler.fit(X_tr)
  333| 
  334|     X_tr_sc  = scaler.transform(X_tr)
  335|     X_val_sc = scaler.transform(X_val) if X_val else []
  336| 
  337|     model = GaussianNBModel()
  338|     model.fit(X_tr_sc, y_cls_tr)
  339| 
  340|     # Metrics on val (or train if no val)
  341|     if X_val_sc:
  342|         pred_rr = [model.predict_expected_rr(x)[0] for x in X_val_sc]
  343|         y_cls_val = [rr_to_class(r) for r in y_val_rr]
  344|         corr    = _pearson(pred_rr, y_val_rr)
  345|         cal_err = _calibration_error(model, X_val_sc, y_cls_val)
  346|         n_val   = len(X_val)
  347|     else:
  348|         pred_rr = [model.predict_expected_rr(x)[0] for x in X_tr_sc]
  349|         y_cls_tr2 = [rr_to_class(r) for r in y_tr_rr]
  350|         corr    = _pearson(pred_rr, y_tr_rr)
  351|         cal_err = _calibration_error(model, X_tr_sc, y_cls_tr2)
  352|         n_val   = 0
  353| 
  354|     import time as _time
  355|     metrics = {
  356|         "corr_expected_rr":  round(corr,    4),
  357|         "calibration_error": round(cal_err, 4),
  358|         "n_train":           len(X_tr),
  359|         "n_val":             n_val,
  360|         "trained_at":        _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
  361|     }
  362| 
  363|     log.info(
  364|         f"train_gaussian | n_train={len(X_tr)} n_val={n_val} "
  365|         f"corr={corr:+.4f} cal_err={cal_err:.4f}"
  366|     )
  367|     return model, scaler, metrics

### training.trainer:GaussianNBModel.__init__  (src/training/trainer.py:132-137)
  132|     def __init__(self) -> None:
  133|         self.n_features:   int          = 0
  134|         self.class_priors: list[float]  = []
  135|         self.means:        list[list[float]] = []
  136|         self.vars:         list[list[float]] = []
  137|         self._fitted:      bool         = False

### training.trainer:_pearson  (src/training/trainer.py:264-273)
  264| def _pearson(xs: list[float], ys: list[float]) -> float:
  265|     """Pearson correlation between two lists."""
  266|     n = len(xs)
  267|     if n < 3:
  268|         return 0.0
  269|     mx, my = sum(xs) / n, sum(ys) / n
  270|     cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n
  271|     sx  = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
  272|     sy  = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
  273|     return cov / (sx * sy) if sx > 0 and sy > 0 else 0.0

### training.trainer:_calibration_error  (src/training/trainer.py:276-288)
  276| def _calibration_error(model: GaussianNBModel, X_scaled: list, y_cls: list) -> float:
  277|     """
  278|     |mean predicted P(win) - actual win rate|
  279|     win = class 2 or 3 (pnl_rr >= 1.0)
  280|     """
  281|     n = len(X_scaled)
  282|     if n == 0:
  283|         return 0.0
  284|     pred_p_win   = [sum(model.predict_proba(x)[2:]) for x in X_scaled]
  285|     actual_wins  = [1 if c >= 2 else 0 for c in y_cls]
  286|     mean_pred    = sum(pred_p_win)   / n
  287|     mean_actual  = sum(actual_wins)  / n
  288|     return abs(mean_pred - mean_actual)

### training.trainer:GaussianNBModel.predict_proba  (src/training/trainer.py:181-213)
  181|     def predict_proba(self, x: list[float]) -> list[float]:
  182|         """
  183|         Returns P(class | x) for all 4 classes.
  184| 
  185|         FIX 2: raises ValueError if len(x) != n_features.
  186|         """
  187|         if not self._fitted:
  188|             raise RuntimeError("GaussianNBModel must be fit() before predict_proba()")
  189|         # FIX 2: Hard schema validation — catches train/live feature mismatch immediately
  190|         if len(x) != self.n_features:
  191|             raise ValueError(
  192|                 f"GaussianNBModel.predict_proba: feature vector length {len(x)} "
  193|                 f"!= trained n_features {self.n_features}. "
  194|                 f"Use dataset_builder.build_feature_vector() for ALL inference calls."
  195|             )
  196|         log_posts = []
  197|         for c in range(self.N_CLASSES):
  198|             log_prior = math.log(self.class_priors[c] + 1e-300)
  199|             log_lik = 0.0
  200|             for f in range(self.n_features):
  201|                 mu  = self.means[c][f]
  202|                 var = self.vars[c][f]
  203|                 log_lik += (
  204|                     -0.5 * math.log(2 * math.pi * var)
  205|                     - ((x[f] - mu) ** 2) / (2 * var)
  206|                 )
  207|             log_posts.append(log_prior + log_lik)
  208| 
  209|         # Softmax for numerical stability
  210|         max_lp = max(log_posts)
  211|         exps   = [math.exp(lp - max_lp) for lp in log_posts]
  212|         total  = sum(exps)
  213|         return [e / total for e in exps]

### training.trainer:GaussianNBModel.predict_expected_rr  (src/training/trainer.py:215-236)
  215|     def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:
  216|         """
  217|         Returns (expected_rr, confidence, probabilities).
  218| 
  219|         expected_rr  : Σ P(class_i) × RR_weight_i
  220|         confidence   : max(probabilities) — certainty of dominant class
  221|         probabilities: [P(loss), P(small), P(mid), P(big)]
  222| 
  223|         Width contract (P0 2026-07-22): validate against **this model's**
  224|         ``n_features``, not ambient ``GAUSSIAN_SCHEMA`` (live schema may be
  225|         wider; name-anchored extract supplies the trained subset).
  226|         """
  227|         if len(x) != self.n_features:
  228|             raise ValueError(
  229|                 f"GaussianNBModel.predict_expected_rr: feature vector length {len(x)} "
  230|                 f"!= trained n_features {self.n_features}. "
  231|                 f"Use name-anchored extract (gaussian_schema_contract), not ambient truncate."
  232|             )
  233|         probs = self.predict_proba(x)
  234|         expected_rr = sum(p * w for p, w in zip(probs, _RR_WEIGHTS))
  235|         confidence  = max(probs)
  236|         return expected_rr, confidence, probs
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_validator:validate_logs  src/features/dataset_validator.py:108  `def validate_logs(`  - Load and validate one or more JSONL fusion log files.
- config_layer.rr.rr_dataset_builder:validate_dataset_integrity  src/config_layer/rr/rr_dataset_builder.py:214  `def validate_dataset_integrity(`  - Hard validation: dataset must be non-degenerate.
- config_layer.rr.rr_dataset_builder:save_dataset  src/config_layer/rr/rr_dataset_builder.py:330  `def save_dataset(`  - Persist dataset to JSON with schema metadata.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.phase5_calibration:make_calibration_fn  src/training/phase5_calibration.py:131  `def make_calibration_fn(`  - Bind a trained GaussianNBModel + StandardScaler into a calibration closure.
- training.trainer:save_gaussian_model  src/training/trainer.py:374  `def save_gaussian_model(`  - Save model + scaler + metadata as a single JSON bundle.
- core.model_registry:register_gaussian  src/core/model_registry.py:1362  `def register_gaussian(version: str, model_file: str, feature_schema: list, metrics: dict,`
- core.model_registry:GaussianModelRegistry.promote_gaussian  src/core/model_registry.py:479  `def promote_gaussian(`  - Promote a Gaussian version to active for a given instrument.
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
TRIVIAL (omitted, <= 4 lines): StandardScaler.__init__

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


============================== PACKET C-0197 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0197 (tier C) - root training.trainer:StandardScaler.fit
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StandardScaler.fit -> StandardScaler.transform [i] -> StandardScaler.to_dict [i] -> GaussianNBModel.fit [i] -> GaussianNBModel.to_dict [i] -> load_gaussian_model [i] -> GaussianNBModel.from_dict -> StandardScaler.from_dict
- Called from: engines.ml_gaussian_engine:MLGaussianEngine._load_model, research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.__init__, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained, scripts.analysis.run_gaussian_xauusd_2m:main, scripts.research.run_xau_metals_protocol_v1:score_candidates
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.trainer:StandardScaler.fit  (src/training/trainer.py:71-85)
   71|     def fit(self, X: list[list[float]]) -> "StandardScaler":
   72|         n = len(X)
   73|         if n == 0:
   74|             raise ValueError("StandardScaler.fit: empty dataset")
   75|         self.n_features = len(X[0])
   76|         self._mean = []
   77|         self._std  = []
   78|         for f in range(self.n_features):
   79|             vals = [X[i][f] for i in range(n)]
   80|             mu   = sum(vals) / n
   81|             std  = math.sqrt(sum((v - mu) ** 2 for v in vals) / n)
   82|             self._mean.append(mu)
   83|             self._std.append(std if std > 1e-8 else 1.0)  # avoid div/0
   84|         self._fitted = True
   85|         return self

### training.trainer:GaussianNBModel.fit  (src/training/trainer.py:139-179)
  139|     def fit(self, X: list[list[float]], y_cls: list[int]) -> "GaussianNBModel":
  140|         """
  141|         Train on scaled feature vectors and class labels.
  142| 
  143|         Parameters
  144|         ----------
  145|         X     : scaled feature vectors (from StandardScaler.transform)
  146|         y_cls : class labels 0–3 (from rr_to_class)
  147|         """
  148|         n = len(X)
  149|         if n == 0:
  150|             raise ValueError("GaussianNBModel.fit: empty dataset")
  151|         # PATCH v3: validate all training vectors against GAUSSIAN_SCHEMA before fitting
  152|         for i, x in enumerate(X):
  153|             validate_vector(x, GAUSSIAN_SCHEMA, label=f"trainer.GaussianNBModel.fit[{i}]")
  154|         self.n_features = len(X[0])
  155|         self.class_priors = []
  156|         self.means        = []
  157|         self.vars         = []
  158| 
  159|         for c in range(self.N_CLASSES):
  160|             rows_c = [X[i] for i in range(n) if y_cls[i] == c]
  161|             count  = len(rows_c)
  162|             prior  = count / n if n > 0 else 0.0
  163|             self.class_priors.append(prior)
  164| 
  165|             if count == 0:
  166|                 self.means.append([0.0] * self.n_features)
  167|                 self.vars.append([self.VAR_SMOOTHING] * self.n_features)
  168|                 continue
  169| 
  170|             mu  = [sum(row[f] for row in rows_c) / count for f in range(self.n_features)]
  171|             var = [
  172|                 sum((row[f] - mu[f]) ** 2 for row in rows_c) / count + self.VAR_SMOOTHING
  173|                 for f in range(self.n_features)
  174|             ]
  175|             self.means.append(mu)
  176|             self.vars.append(var)
  177| 
  178|         self._fitted = True
  179|         return self

### training.trainer:GaussianNBModel.to_dict  (src/training/trainer.py:238-247)
  238|     def to_dict(self) -> dict:
  239|         return {
  240|             "n_features":   self.n_features,
  241|             "n_classes":    self.N_CLASSES,
  242|             "var_smoothing": self.VAR_SMOOTHING,
  243|             "class_priors": self.class_priors,
  244|             "means":        self.means,
  245|             "vars":         self.vars,
  246|             "rr_weights":   _RR_WEIGHTS,
  247|         }

### training.trainer:load_gaussian_model  (src/training/trainer.py:434-574)
  434| def load_gaussian_model(
  435|     name: str,
  436| ) -> tuple[GaussianNBModel, StandardScaler, dict]:
  437|     """
  438|     Load a Gaussian model bundle from models/<name>.
  439| 
  440|     Schema contract (P0 2026-07-22 — ``features.gaussian_schema_contract``):
  441|       * saved ``feature_schema`` names must resolve to live canonical names
  442|         (exact match or ``SCHEMA_V3_ALIASES``: macd_hist→macd_hist_z,
  443|         wick_size→candle_range);
  444|       * resolved length must equal ``model.n_features``;
  445|       * unresolvable names raise ``GaussianSchemaError`` (fail-closed);
  446|       * inference must use the resolved name order — never ambient-vector
  447|         truncation (see ``MLGaussianEngine.compute``);
  448|       * after names resolve, ``semantic_contract`` must be MATCH under
  449|         ``features.semantic_equivalence``. Absent stamp, hash drift, an
  450|         alias used as proof, or an UNMAPPED definition raises
  451|         ``FeatureSemanticIncompatible``. Name resolution still raises
  452|         ``GaussianSchemaError`` first.
  453| 
  454|     Returns (model, scaler, metadata_dict) with meta keys:
  455|       feature_schema           — original saved names
  456|       feature_schema_resolved  — live names in trained order
  457|       schema_alignment         — exact | named_subset
  458|     """
  459|     from features.gaussian_schema_contract import (
  460|         GaussianSchemaError,
  461|         assert_model_schema_compatible,
  462|         schema_alignment_report,
  463|     )
  464| 
  465|     path = MODELS_DIR / name
  466|     if not path.exists():
  467|         raise FileNotFoundError(f"Gaussian model not found: {path}")
  468| 
  469|     bundle = json.loads(path.read_text())
  470| 
  471|     # Pre-resolve schema against live v4 (name-aligned; not ambient-list equality).
  472|     saved_schema = list(bundle.get("feature_schema") or [])
  473|     # Need model n_features for the width check — parse model first if schema present.
  474|     # Scaler gate still runs after so missing scaler stays the same error type.
  475|     model_probe = bundle.get("model") or {}
  476|     model_n = int(model_probe.get("n_features") or len(saved_schema) or 0)
  477| 
  478|     resolved_schema: list = []
  479|     if saved_schema:
  480|         try:
  481|             resolved_schema = assert_model_schema_compatible(
  482|                 saved_schema, model_n_features=model_n if model_n > 0 else len(saved_schema)
  483|             )
  484|         except GaussianSchemaError as exc:
  485|             # Preserve a readable multi-line error for operators / harnesses.
  486|             report = schema_alignment_report(saved_schema)
  487|             raise GaussianSchemaError(
  488|                 f"Feature schema contract failed for Gaussian model '{name}': {exc}\n"
  489|                 f"  Saved:    {saved_schema}\n"
  490|                 f"  Resolved: {report.get('resolved_order')}\n"
  491|                 f"  Missing:  {report.get('missing')}\n"
  492|                 f"  Renames:  {report.get('renames')}\n"
  493|                 f"  Remap aliases or retrain — refusing silent index truncation."
  494|             ) from exc
  495|     else:
  496|         raise GaussianSchemaError(
  497|             f"Gaussian model '{name}' has no feature_schema — refusing load under "
  498|             f"schema-v4 name-anchored contract (cannot prove alignment)."
  499|         )
  500| 
  501|     # Audit missing-scaler failures so they land in logs/integrity_events.jsonl
  502|     # rather than only as a stack trace. Preserves original exception type for
  503|     # missing-key vs explicit-None so existing callers see no behaviour change.
  504|     if bundle.get("scaler") is None:
  505|         try:
  506|             from utils.integrity_events import emit_integrity_event
  507|             emit_integrity_event(
  508|                 "GAUSSIAN_MISSING_SCALER", "ERROR", "trainer",
  509|                 {"model_path": str(path), "model_name": name,
  510|                  "note": "re-train with current trainer to produce a scaler"},
  511|             )
  512|         except Exception:
  513|             pass
  514|         if "scaler" not in bundle:
  515|             raise KeyError("scaler")
  516|         raise RuntimeError(
  517|             f"Gaussian model '{name}' has scaler=None. "
  518|             f"Re-train with the current trainer to produce a calibrated scaler. "
  519|             f"Refusing to load uncalibrated model."
  520|         )
  521| 
  522|     model  = GaussianNBModel.from_dict(bundle["model"])
  523|     scaler = StandardScaler.from_dict(bundle["scaler"])
  524|     # Re-assert against the real model object (authoritative n_features).
  525|     if len(resolved_schema) != int(model.n_features):
  526|         raise GaussianSchemaError(
  527|             f"Gaussian model '{name}': resolved schema length {len(resolved_schema)} "
  528|             f"!= model.n_features {model.n_features}."
  529|         )
  530| 
  531|     from features.feature_schema import CANONICAL_FEATURE_ORDER as _LIVE_ORDER
  532| 
  533|     meta   = bundle.get("metrics", {})
  534|     meta["feature_schema"] = saved_schema
  535|     meta["feature_schema_resolved"] = list(resolved_schema)
  536|     meta["schema_alignment"] = (
  537|         "exact" if list(resolved_schema) == list(_LIVE_ORDER) else "named_subset"
  538|     )
  539|     # Surface hash for callers (MLGaussianEngine registers under *version* id).
  540|     _stored_hash = bundle.get("feature_order_hash", "") or ""
  541|     if _stored_hash:
  542|         meta["feature_order_hash"] = _stored_hash
  543|     # Name-anchored contract is the alignment authority; hash equality to live
  544|     # FEATURE_ORDER_HASH is informational only for subset models.
  545|     meta["name_anchored"] = True
  546| 
  547|     # Semantic identity is a separate gate from name resolution. A resolved
  548|     # alias or a matching width is not a semantic contract. Refusal happens
  549|     # before the schema registry records this file as loaded.
  550|     from features.semantic_equivalence import require_artifact_compatible
  551|     require_artifact_compatible(
  552|         saved_schema,
  553|         bundle.get("semantic_contract"),
  554|         what=f"Gaussian model '{name}'",
  555|     )
  556| 
  557|     # Part 1 — FeatureSchemaRegistry: register stored hash so callers can
  558|     # detect schema drift at inference time via check_compatibility(name).
  559|     # NOTE: load path registers under model *file* name; EngineRunner also
  560|     # registers under the registry *version* id after load (see MLGaussianEngine).
  561|     # Under the name-anchored contract, MLGaussianEngine no longer treats a hash
  562|     # mismatch as a hard score-block when feature_schema_resolved is present.
  563|     if _stored_hash:
  564|         try:
  565|             from features.feature_schema import FeatureSchemaRegistry
  566|             FeatureSchemaRegistry.register(name, _stored_hash)
  567|         except Exception:
  568|             pass   # fail-open: registry unavailable doesn't break loading
  569| 
  570|     log.info(
  571|         "Gaussian model loaded ← %s (n_features=%d alignment=%s)",
  572|         path, model.n_features, meta.get("schema_alignment"),
  573|     )
  574|     return model, scaler, meta

### training.trainer:GaussianNBModel.from_dict  (src/training/trainer.py:250-257)
  250|     def from_dict(cls, d: dict) -> "GaussianNBModel":
  251|         m = cls()
  252|         m.n_features   = d["n_features"]
  253|         m.class_priors = d["class_priors"]
  254|         m.means        = d["means"]
  255|         m.vars         = d["vars"]
  256|         m._fitted      = True
  257|         return m

### training.trainer:StandardScaler.from_dict  (src/training/trainer.py:101-107)
  101|     def from_dict(cls, d: dict) -> "StandardScaler":
  102|         s = cls()
  103|         s._mean      = d["mean"]
  104|         s._std       = d["std"]
  105|         s.n_features = d["n_features"]
  106|         s._fitted    = True
  107|         return s
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- features.feature_schema:validate_vector  src/features/feature_schema.py:549  `def validate_vector(vec, schema, label: str = "") -> bool:`  - Validate that a feature vector has the expected number of features.
- features.gaussian_schema_contract:assert_model_schema_compatible  src/features/gaussian_schema_contract.py:104  `def assert_model_schema_compatible(`  - Load-time gate: resolved schema must match model width.
- features.gaussian_schema_contract:schema_alignment_report  src/features/gaussian_schema_contract.py:146  `def schema_alignment_report(`  - Diagnostic report for validation harnesses (never throws on soft fields).
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- features.semantic_equivalence:require_artifact_compatible  src/features/semantic_equivalence.py:633  `def require_artifact_compatible(`  - Fail closed unless the artifact binding status is MATCH.
TRIVIAL (omitted, <= 4 lines): StandardScaler.transform, StandardScaler.to_dict

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.register[4], cls, features.gaussian_schema_contract.GaussianSchemaError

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


============================== PACKET C-0198 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0198 (tier C) - root training.train_pipeline:run_gaussian_update
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trainer] (authority: src/training/trainer.py module docstring)
  - TradeNet (PyTorch, torch imported lazily) 6->32->16->1 sigmoid binary classifier; GaussianNBModel is pure-Python 4-class Gaussian NB for expected RR, saved/loaded as JSON; StandardScaler is the paired scaler.
  [training.phase5_calibration] (authority: src/training/phase5_calibration.py module docstring; training-calibration.md)
  - Post-training quality gate before registration, parameterised by the phase5_calibration config section; hard defaults apply when the section is absent (fail-open on missing config, fail-fast on gate failures).
  [training.evaluator] (authority: src/training/evaluator.py module docstring)
  - Model evaluation: accuracy, confidence buckets, score-outcome calibration. The selection composite weights high-confidence bucket win rates more than raw accuracy (you only trade when confidence is high). evaluate_gaussian evaluates a GaussianNBModel against raw paired data.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cross_val_gaussian -> make_calibration_fn [i] -> evaluate_gaussian -> _pearson -> _run_gates -> save_gaussian_model [i]
- Called from: scripts.training.phase5_calibration:main, scripts.training.phase5_calibration:run_calibration, scripts.training.train_gaussian_xauusd:main, training.train_pipeline:run_gaussian_update
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### training.trainer:cross_val_gaussian  (src/training/trainer.py:581-681)
  581| def cross_val_gaussian(
  582|     X:       list[list[float]],
  583|     y_rr:    list[float],
  584|     n_folds: int = 3,
  585| ) -> dict:
  586|     """
  587|     FIX 4: Time-series cross-validation for stable Gaussian evaluation.
  588| 
  589|     Uses forward-only expanding window (no shuffle, no leakage):
  590|       Fold 1: train[0:step]    val[step:2*step]
  591|       Fold 2: train[0:2*step]  val[2*step:3*step]
  592|       Fold 3: train[0:3*step]  val[3*step:4*step]
  593| 
  594|     Parameters
  595|     ----------
  596|     X       : raw unscaled feature vectors, length CANONICAL_FEATURE_DIM=35 (time-ordered)
  597|     y_rr    : raw pnl_rr_net values
  598|     n_folds : number of expanding window folds (default 3)
  599| 
  600|     Returns
  601|     -------
  602|     dict with:
  603|       corr_mean, corr_std, cal_mean, cal_std
  604|       stable    : True if corr_std < 0.05 (low variance)
  605|       fold_metrics : list of per-fold results
  606|     """
  607|     from features.dataset_builder import rr_to_class
  608| 
  609|     n = len(X)
  610|     if n < MIN_GAUSSIAN_SAMPLES:
  611|         raise ValueError(
  612|             f"cross_val_gaussian: need >= {MIN_GAUSSIAN_SAMPLES} samples, got {n}"
  613|         )
  614| 
  615|     fold_corrs   = []
  616|     fold_cals    = []
  617|     fold_metrics = []
  618| 
  619|     step = n // (n_folds + 1)
  620|     for fold in range(1, n_folds + 1):
  621|         train_end = fold * step
  622|         val_end   = min(n, train_end + step)
  623|         if train_end < 30 or val_end <= train_end + 10:
  624|             continue
  625| 
  626|         X_tr,  y_tr_rr  = X[:train_end],        y_rr[:train_end]
  627|         X_val, y_val_rr = X[train_end:val_end],  y_rr[train_end:val_end]
  628| 
  629|         y_cls_tr  = [rr_to_class(r) for r in y_tr_rr]
  630|         y_cls_val = [rr_to_class(r) for r in y_val_rr]
  631| 
  632|         scaler = StandardScaler()
  633|         scaler.fit(X_tr)
  634|         X_tr_sc  = scaler.transform(X_tr)
  635|         X_val_sc = scaler.transform(X_val)
  636| 
  637|         model = GaussianNBModel()
  638|         model.fit(X_tr_sc, y_cls_tr)
  639| 
  640|         pred_rr = [model.predict_expected_rr(x)[0] for x in X_val_sc]
  641|         corr    = _pearson(pred_rr, y_val_rr)
  642|         cal_err = _calibration_error(model, X_val_sc, y_cls_val)
  643| 
  644|         fold_corrs.append(corr)
  645|         fold_cals.append(cal_err)
  646|         fold_metrics.append({
  647|             "fold":      fold,
  648|             "n_train":   train_end,
  649|             "n_val":     val_end - train_end,
  650|             "corr":      round(corr,    4),
  651|             "cal_error": round(cal_err, 4),
  652|         })
  653| 
  654|     if not fold_corrs:
  655|         return {
  656|             "corr_mean": 0.0, "corr_std": 0.0,
  657|             "cal_mean":  1.0, "cal_std":  0.0,
  658|             "stable": False, "fold_metrics": [],
  659|         }
  660| 
  661|     corr_mean = sum(fold_corrs) / len(fold_corrs)
  662|     cal_mean  = sum(fold_cals)  / len(fold_cals)
  663|     corr_std  = math.sqrt(sum((c - corr_mean) ** 2 for c in fold_corrs) / len(fold_corrs))
  664|     cal_std   = math.sqrt(sum((c - cal_mean)  ** 2 for c in fold_cals)  / len(fold_cals))
  665|     stable    = corr_std < 0.05
  666| 
  667|     log.info(
  668|         f"cross_val_gaussian | {len(fold_corrs)} folds | "
  669|         f"corr={corr_mean:+.4f}±{corr_std:.4f} "
  670|         f"cal={cal_mean:.4f}±{cal_std:.4f} "
  671|         f"stable={stable}"
  672|     )
  673| 
  674|     return {
  675|         "corr_mean":    round(corr_mean, 4),
  676|         "corr_std":     round(corr_std,  4),
  677|         "cal_mean":     round(cal_mean,  4),
  678|         "cal_std":      round(cal_std,   4),
  679|         "stable":       stable,
  680|         "fold_metrics": fold_metrics,
  681|     }

### training.phase5_calibration:make_calibration_fn  (src/training/phase5_calibration.py:131-228)
  131| def make_calibration_fn(
  132|     model,
  133|     scaler,
  134|     *,
  135|     label: str = "gaussian",
  136| ) -> Callable[[list, list], dict]:
  137|     """
  138|     Bind a trained GaussianNBModel + StandardScaler into a calibration closure.
  139| 
  140|     The returned function matches the calibration_fn(X_raw, y_rr) -> dict
  141|     contract expected by train_pipeline.run_training_pipeline().
  142| 
  143|     Parameters
  144|     ----------
  145|     model  : GaussianNBModel — already trained
  146|     scaler : StandardScaler  — fitted on the same training split as model
  147|     label  : tag shown in log lines (default "gaussian")
  148| 
  149|     Returns
  150|     -------
  151|     calibration_fn : callable(X_raw, y_rr) -> dict
  152|         X_raw : list[list[float]] — raw (unscaled) feature vectors, time-ordered
  153|         y_rr  : list[float]       — actual pnl_rr_net values
  154| 
  155|         Return dict keys:
  156|           integration_approved : bool
  157|           verdict              : str  ("APPROVED" or "REJECTED — …")
  158|           metrics              : dict (corr_expected_rr, calibration_error,
  159|                                        n_train, n_val, cv_corr_mean, cv_corr_std)
  160|           gate_checks          : dict (gate_name → bool)
  161|     """
  162|     def calibration_fn(X_raw: list, y_rr: list) -> dict:
  163|         from training.evaluator import evaluate_gaussian
  164|         from training.trainer import cross_val_gaussian
  165| 
  166|         n     = len(X_raw)
  167|         split = max(1, int(n * (1.0 - _CFG.val_ratio)))
  168|         X_val = X_raw[split:]
  169|         y_val = y_rr[split:]
  170| 
  171|         # ── Temporal hold-out evaluation ─────────────────────────────────────
  172|         if len(X_val) < _CFG.min_val_samples:
  173|             log.warning(
  174|                 "Phase5[%s]: hold-out only %d rows (need >= %d) — "
  175|                 "gate 'min_val_samples' will FAIL",
  176|                 label, len(X_val), _CFG.min_val_samples,
  177|             )
  178| 
  179|         if X_val:
  180|             eval_result = evaluate_gaussian(model, scaler, X_val, y_val)
  181|             metrics: dict = {
  182|                 "corr_expected_rr":  eval_result.corr_expected_rr,
  183|                 "calibration_error": eval_result.calibration_error,
  184|                 "n_val":             eval_result.n_samples,
  185|                 "n_train":           split,
  186|             }
  187|         else:
  188|             metrics = {
  189|                 "corr_expected_rr":  0.0,
  190|                 "calibration_error": 1.0,
  191|                 "n_val":             0,
  192|                 "n_train":           split,
  193|             }
  194| 
  195|         # ── Cross-val stability gate ──────────────────────────────────────────
  196|         try:
  197|             cv      = cross_val_gaussian(X_raw, y_rr, n_folds=_CFG.cv_n_folds)
  198|             cv_stable               = cv.get("stable", False)
  199|             metrics["cv_corr_mean"] = cv.get("corr_mean", 0.0)
  200|             metrics["cv_corr_std"]  = cv.get("corr_std",  1.0)
  201|         except Exception as exc:
  202|             log.warning(
  203|                 "Phase5[%s]: cross_val_gaussian failed (%s) — cv_stable=False",
  204|                 label, exc,
  205|             )
  206|             cv_stable               = False
  207|             metrics["cv_corr_mean"] = 0.0
  208|             metrics["cv_corr_std"]  = 1.0
  209| 
  210|         approved, gate_checks, verdict = _run_gates(metrics, cv_stable)
  211| 
  212|         log.info(
  213|             "Phase5[%s] %s | corr=%+.4f cal=%.4f n_val=%d cv_stable=%s",
  214|             label, verdict,
  215|             metrics["corr_expected_rr"],
  216|             metrics["calibration_error"],
  217|             metrics["n_val"],
  218|             cv_stable,
  219|         )
  220| 
  221|         return {
  222|             "integration_approved": approved,
  223|             "verdict":              verdict,
  224|             "metrics":              metrics,
  225|             "gate_checks":          gate_checks,
  226|         }
  227| 
  228|     return calibration_fn

### training.evaluator:evaluate_gaussian  (src/training/evaluator.py:84-143)
   84| def evaluate_gaussian(
   85|     model,
   86|     scaler,
   87|     X: list[list[float]],
   88|     y_rr: list[float],
   89| ) -> GaussianEvalResult:
   90|     """
   91|     Evaluate a GaussianNBModel on (X_raw, y_rr_actual).
   92| 
   93|     Uses corr(expected_rr, pnl_rr) — FIX 5 from design review.
   94|     X must be RAW (unscaled) — function applies scaler internally.
   95| 
   96|     Parameters
   97|     ----------
   98|     model  : GaussianNBModel
   99|     scaler : StandardScaler (trained with model — same version)
  100|     X      : raw 11-feature vectors
  101|     y_rr   : actual pnl_rr_net values
  102| 
  103|     Returns
  104|     -------
  105|     GaussianEvalResult
  106|     """
  107|     n = len(X)
  108|     if n == 0:
  109|         return GaussianEvalResult(0, 0.0, 0.0, 0.0, 0.0, {})
  110| 
  111|     # Scale using saved scaler
  112|     X_scaled = scaler.transform(X)
  113| 
  114|     # Predict expected_rr for each sample
  115|     pred_rr = []
  116|     pred_p_win = []
  117|     for x in X_scaled:
  118|         exp_rr, conf, probs = model.predict_expected_rr(x)
  119|         pred_rr.append(exp_rr)
  120|         pred_p_win.append(sum(probs[2:]))  # P(class 2 or 3) = P(RR >= 1)
  121| 
  122|     # FIX 5: correlation against actual pnl_rr_net (not ema_momentum_kernel_score)
  123|     corr = _pearson(pred_rr, y_rr)
  124| 
  125|     # Calibration error: |mean predicted win rate - actual win rate|
  126|     actual_wins = [1 if r >= 1.0 else 0 for r in y_rr]
  127|     mean_pred_win   = sum(pred_p_win) / n
  128|     mean_actual_win = sum(actual_wins) / n
  129|     cal_error = abs(mean_pred_win - mean_actual_win)
  130| 
  131|     # Class distribution (from actual y)
  132|     from features.dataset_builder import rr_to_class
  133|     y_cls = [rr_to_class(r) for r in y_rr]
  134|     class_dist = {f"class_{c}": y_cls.count(c) for c in range(4)}
  135| 
  136|     return GaussianEvalResult(
  137|         n_samples         = n,
  138|         corr_expected_rr  = round(corr, 4),
  139|         calibration_error = round(cal_error, 4),
  140|         mean_expected_rr  = round(sum(pred_rr) / n, 4),
  141|         mean_actual_rr    = round(sum(y_rr) / n, 4),
  142|         class_distribution = class_dist,
  143|     )

### training.evaluator:_pearson  (src/training/evaluator.py:72-81)
   72| def _pearson(xs: list, ys: list) -> float:
   73|     """Pearson correlation between two lists."""
   74|     n = len(xs)
   75|     if n < 3:
   76|         return 0.0
   77|     mx, my = sum(xs) / n, sum(ys) / n
   78|     cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n
   79|     sx  = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
   80|     sy  = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
   81|     return cov / (sx * sy) if sx > 0 and sy > 0 else 0.0

### training.phase5_calibration:_run_gates  (src/training/phase5_calibration.py:95-124)
   95| def _run_gates(metrics: dict, cv_stable: bool) -> tuple[bool, dict, str]:
   96|     """
   97|     Apply all Phase-5 gate checks.
   98| 
   99|     Parameters
  100|     ----------
  101|     metrics   : dict with keys corr_expected_rr, calibration_error, n_val
  102|     cv_stable : bool — True when cross-val corr_std < cv_corr_std_max
  103| 
  104|     Returns
  105|     -------
  106|     (approved, gate_checks, verdict)
  107|       approved    : True only when ALL gates pass
  108|       gate_checks : dict mapping gate name → bool
  109|       verdict     : human-readable summary string
  110|     """
  111|     gate_checks: dict[str, bool] = {
  112|         "min_val_samples": metrics.get("n_val", 0)               >= _CFG.min_val_samples,
  113|         "min_corr":        metrics.get("corr_expected_rr", 0.0)  >= _CFG.min_corr,
  114|         "max_cal_error":   metrics.get("calibration_error", 1.0) <= _CFG.max_cal_error,
  115|         **( {"cv_stable": cv_stable} if _CFG.require_cv_stable else {} ),
  116|     }
  117|     approved = all(gate_checks.values())
  118|     failed   = [k for k, ok in gate_checks.items() if not ok]
  119|     verdict  = (
  120|         "APPROVED"
  121|         if approved
  122|         else f"REJECTED — failed gates: {', '.join(failed)}"
  123|     )
  124|     return approved, gate_checks, verdict

### training.trainer:save_gaussian_model  (src/training/trainer.py:374-431)
  374| def save_gaussian_model(
  375|     model:          GaussianNBModel,
  376|     scaler:         StandardScaler,
  377|     metrics:        dict,
  378|     name:           str = "gaussian_model.json",
  379|     feature_schema: list = None,
  380| ) -> Path:
  381|     """
  382|     Save model + scaler + metadata as a single JSON bundle.
  383|     NEVER overwrites — caller must use versioned names.
  384|     name may be a sub-path (e.g. "EURUSD/20260518_130248/gaussian_v6.json")
  385|     for run-scoped output; the parent directory is created automatically.
  386| 
  387|     Returns path to saved file.
  388|     """
  389|     path = MODELS_DIR / name
  390|     path.parent.mkdir(parents=True, exist_ok=True)
  391| 
  392|     # Import feature_order_hash for schema drift detection (Part 1 — FeatureSchemaRegistry).
  393|     # Fail-open: empty string when feature_schema not yet importable (e.g. early bootstrap).
  394|     try:
  395|         from features.feature_schema import FEATURE_ORDER_HASH as _foh
  396|     except Exception:
  397|         _foh = ""
  398| 
  399|     names = feature_schema or list(GAUSSIAN_SCHEMA.feature_names)
  400|     semantic_contract = None
  401|     try:
  402|         from features.semantic_equivalence import build_contract, evaluate_artifact_binding
  403|         contract = build_contract()
  404|         declared = {
  405|             "contract_id": contract["contract_id"],
  406|             "contract_version": contract["contract_version"],
  407|             "contract_hash": contract["contract_hash"],
  408|         }
  409|         binding = evaluate_artifact_binding(names, declared, contract=contract)
  410|         semantic_contract = {
  411|             **declared,
  412|             "binding_status": binding["status"],
  413|         }
  414|     except Exception as exc:
  415|         log.warning("Gaussian save: semantic contract stamp skipped — %s", exc)
  416|         semantic_contract = None
  417| 
  418|     bundle = {
  419|         "model":              model.to_dict(),
  420|         "scaler":             scaler.to_dict(),
  421|         "metrics":            metrics,
  422|         "feature_schema":     names,
  423|         "schema_name":        "gaussian",       # PATCH v3: explicit schema tag for safe loading
  424|         "schema_version":     GAUSSIAN_SCHEMA.version,  # PATCH v3: version check on load
  425|         "schema_checksum":    GAUSSIAN_SCHEMA.checksum,  # PATCH v3: tamper / drift detection
  426|         "feature_order_hash": _foh,             # Part 1: FeatureSchemaRegistry correlation key
  427|         "semantic_contract":  semantic_contract,
  428|     }
  429|     path.write_text(json.dumps(bundle, indent=2))
  430|     log.info(f"Gaussian model saved → {path}")
  431|     return path
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:rr_to_class  src/features/dataset_builder.py:168  `def rr_to_class(rr: float) -> int:`  - Map pnl_rr_net float to 4-class label used by GaussianNBModel.
- training.trainer:StandardScaler.__init__  src/training/trainer.py:65  `def __init__(self) -> None:`
- training.trainer:GaussianNBModel.__init__  src/training/trainer.py:132  `def __init__(self) -> None:`
- training.trainer:_pearson  src/training/trainer.py:264  `def _pearson(xs: list[float], ys: list[float]) -> float:`  - Pearson correlation between two lists.
- training.trainer:_calibration_error  src/training/trainer.py:276  `def _calibration_error(model: GaussianNBModel, X_scaled: list, y_cls: list) -> float:`  - |mean predicted P(win) - actual win rate|
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).
- features.semantic_equivalence:build_contract  src/features/semantic_equivalence.py:182  `def build_contract() -> dict:`  - Build the versioned contract from the ontology. Does not invent formulas.
- features.semantic_equivalence:evaluate_artifact_binding  src/features/semantic_equivalence.py:561  `def evaluate_artifact_binding(`  - Bind a serialized model to the contract.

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


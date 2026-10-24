
============================== PACKET A-0104 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0104 (tier A) - root core.model_registry:get_active_zone_gate
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_active_zone_gate -> get_active_zone_gate_entry [i] -> list_zone_gate_versions [i] -> register_rr_dataset [i] -> RRModelRegistry.register_dataset [i] -> register_rr_model [i] -> RRModelRegistry.register_model [i] -> promote_rr [i]
- Called from: scripts.data.build_rr_dataset:_register_dataset, scripts.training.train_rr_model:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:register_rr_dataset  (src/core/model_registry.py:1427-1436)
 1427| def register_rr_dataset(
 1428|     version: str,
 1429|     dataset_file: str,
 1430|     n_samples: int,
 1431|     n_features: int,
 1432|     instrument: Optional[str] = None,
 1433|     run_id: Optional[str] = None,
 1434| ) -> dict:
 1435|     return _rr_registry.register_dataset(version, dataset_file, n_samples, n_features,
 1436|                                           instrument=instrument, run_id=run_id)

### core.model_registry:RRModelRegistry.register_dataset  (src/core/model_registry.py:983-1015)
  983|     def register_dataset(
  984|         self,
  985|         version: str,
  986|         dataset_file: str,
  987|         n_samples: int,
  988|         n_features: int,
  989|         instrument: Optional[str] = None,
  990|         run_id: Optional[str] = None,
  991|     ) -> dict:
  992|         """Register or update a dataset-only entry (model may be trained later)."""
  993|         reg     = self._load()
  994|         existing = reg.get(version, {})
  995|         entry = {
  996|             "version":      version,
  997|             "dataset_file": dataset_file,
  998|             "model_file":   existing.get("model_file", None),
  999|             "model_exists": bool(existing.get("model_file")),
 1000|             "n_samples":    n_samples,
 1001|             "n_features":   n_features,
 1002|             "metrics":      existing.get("metrics", {}),
 1003|             "trained_at":   existing.get(
 1004|                 "trained_at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
 1005|             ),
 1006|             "active":       existing.get("active", False),
 1007|         }
 1008|         if instrument:
 1009|             entry["instrument"] = instrument
 1010|         if run_id:
 1011|             entry["run_id"] = run_id
 1012|         reg[version] = entry
 1013|         self._save(reg)
 1014|         log.info("RRRegistry | registered dataset %s (%d samples)", version, n_samples)
 1015|         return entry

### core.model_registry:RRModelRegistry.register_model  (src/core/model_registry.py:1017-1039)
 1017|     def register_model(
 1018|         self,
 1019|         version: str,
 1020|         model_file: str,
 1021|         metrics: dict,
 1022|     ) -> dict:
 1023|         """Update (or create) a registry entry with the trained model path + metrics."""
 1024|         reg = self._load()
 1025|         entry = reg.get(version, {
 1026|             "version":      version,
 1027|             "dataset_file": None,
 1028|             "n_samples":    0,
 1029|             "n_features":   35,
 1030|             "trained_at":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
 1031|             "active":       False,
 1032|         })
 1033|         entry["model_file"]   = model_file
 1034|         entry["model_exists"] = True
 1035|         entry["metrics"]      = metrics
 1036|         reg[version] = entry
 1037|         self._save(reg)
 1038|         log.info("RRRegistry | registered model %s", version)
 1039|         return entry
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:RRModelRegistry._load  src/core/model_registry.py:970  `def _load(self) -> dict:`
- core.model_registry:RRModelRegistry._save  src/core/model_registry.py:979  `def _save(self, reg: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): get_active_zone_gate, get_active_zone_gate_entry, list_zone_gate_versions, register_rr_model, promote_rr

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.get_active[4], ?.get_active_entry[3], ?.list_versions[5], ?.promote[3]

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


============================== PACKET A-0105 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0105 (tier A) - root core.model_registry:get_active_rr
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_active_rr -> get_active_rr_entry [i] -> list_rr_versions [i] -> register_tradenet [i] -> promote_tradenet [i] -> get_active_tradenet_entry [i] -> get_active_tradenet_version [i]
- Called from: scripts.data.build_rr_dataset:_register_dataset, scripts.training.train_rr_model:main, scripts.training.train_trade_net_v2:main, training.trade_net_v2:TradeNetV2._resolve_from_registry, training.trainer:save_model
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:promote_tradenet  (src/core/model_registry.py:1467-1476)
 1467| def promote_tradenet(
 1468|     version: str,
 1469|     *,
 1470|     instrument: Optional[str] = None,
 1471|     force: bool = False,
 1472|     max_regression: float = 0.01,
 1473| ) -> tuple[bool, str]:
 1474|     return _tradenet_registry.promote(
 1475|         version, instrument=instrument, force=force, max_regression=max_regression
 1476|     )
TRIVIAL (omitted, <= 4 lines): get_active_rr, get_active_rr_entry, list_rr_versions, register_tradenet, get_active_tradenet_entry, get_active_tradenet_version

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.get_active[4], ?.get_active_entry[3], ?.get_active_version[2], ?.list_versions[5], ?.promote[3], ?.register[4]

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


============================== PACKET A-0106 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0106 (tier A) - root core.model_registry:rollback_tradenet
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): rollback_tradenet -> TradeNetRegistry.rollback_tradenet [i] -> TradeNetRegistry.promote -> list_tradenet_versions [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:TradeNetRegistry.rollback_tradenet  (src/core/model_registry.py:1308-1323)
 1308|     def rollback_tradenet(self, instrument: str) -> tuple[bool, str]:
 1309|         reg = self._load()
 1310|         active_map = reg.get(_ACTIVE_MAP_KEY, {})
 1311|         current = active_map.get(instrument)
 1312|         if not current:
 1313|             return False, f"No active TradeNet version for instrument {instrument!r}"
 1314|         candidates = sorted(
 1315|             [k for k, v in reg.items()
 1316|              if not _is_meta_key(k) and isinstance(v, dict)
 1317|              and v.get("instrument") == instrument and k != current],
 1318|             key=lambda k: reg[k].get("trained_at", ""),
 1319|             reverse=True,
 1320|         )
 1321|         if not candidates:
 1322|             return False, "no_history"
 1323|         return self.promote(candidates[0], instrument=instrument, force=True)

### core.model_registry:TradeNetRegistry.promote  (src/core/model_registry.py:1170-1265)
 1170|     def promote(
 1171|         self,
 1172|         version: str,
 1173|         *,
 1174|         instrument: Optional[str] = None,
 1175|         force: bool = False,
 1176|         max_regression: float = 0.01,
 1177|     ) -> tuple[bool, str]:
 1178|         """
 1179|         Promote a TradeNet version to active for a given instrument.
 1180| 
 1181|         Primary metric for regression guard: ``metrics["auc_p_tp1"]`` (mirrors
 1182|         Gaussian's ``corr_expected_rr`` role). When the new entry has no
 1183|         ``auc_p_tp1`` field — legacy v1 entries store only generic ``metrics``
 1184|         — the regression guard is skipped silently and ``force`` semantics
 1185|         still apply.
 1186|         """
 1187|         lock_path = self.reg_path.with_suffix(".lock")
 1188|         with _PROMOTE_LOCK, _file_lock(lock_path):
 1189|             reg = self._load()
 1190|             if version not in reg:
 1191|                 return False, f"TradeNet version {version} not in registry"
 1192| 
 1193|             new_metrics = reg[version].get("metrics", {}) or {}
 1194|             new_auc = new_metrics.get("auc_p_tp1")
 1195| 
 1196|             if instrument is None:
 1197|                 instrument = reg[version].get("instrument")
 1198|                 if instrument:
 1199|                     try:
 1200|                         from utils.integrity_events import emit_integrity_event
 1201|                         emit_integrity_event(
 1202|                             "TRADENET_PROMOTE_INSTRUMENT_INFERRED", "INFO", "model_registry",
 1203|                             {"version": version, "instrument": instrument},
 1204|                         )
 1205|                     except Exception:
 1206|                         pass
 1207|             if not instrument:
 1208|                 instrument = "_default"
 1209|                 try:
 1210|                     from utils.integrity_events import emit_integrity_event
 1211|                     emit_integrity_event(
 1212|                         "TRADENET_PROMOTE_INSTRUMENT_MISSING", "WARNING", "model_registry",
 1213|                         {"version": version,
 1214|                          "note": "no instrument arg and entry has no 'instrument' field — "
 1215|                                  "promoted into '_default' bucket. Update caller to pass instrument=."},
 1216|                     )
 1217|                 except Exception:
 1218|                     pass
 1219| 
 1220|             active_map = reg.setdefault(_ACTIVE_MAP_KEY, {})
 1221|             current_active = active_map.get(instrument)
 1222|             if current_active is None:
 1223|                 for k, v in reg.items():
 1224|                     if _is_meta_key(k) or not isinstance(v, dict):
 1225|                         continue
 1226|                     if v.get("active") and v.get("instrument") == instrument:
 1227|                         current_active = k
 1228|                         break
 1229| 
 1230|             if current_active is None or current_active not in reg:
 1231|                 reg[version]["active"] = True
 1232|                 active_map[instrument] = version
 1233|                 reg[_ACTIVE_MAP_KEY] = active_map
 1234|                 self._save(reg)
 1235|                 reason = (
 1236|                     f"First TradeNet deployment for {instrument}: {version}"
 1237|                     + (f" (auc_p_tp1={new_auc:+.4f})" if new_auc is not None else "")
 1238|                 )
 1239|                 log.info(reason)
 1240|                 return True, reason
 1241| 
 1242|             cur_metrics = reg[current_active].get("metrics", {}) or {}
 1243|             cur_auc = cur_metrics.get("auc_p_tp1")
 1244| 
 1245|             if not force and new_auc is not None and cur_auc is not None:
 1246|                 if new_auc < cur_auc - max_regression:
 1247|                     reason = (
 1248|                         f"TradeNet promotion BLOCKED: {version} auc_p_tp1={new_auc:+.4f} "
 1249|                         f"< current {current_active} auc_p_tp1={cur_auc:+.4f} - {max_regression} "
 1250|                         f"(regression={cur_auc - new_auc:.4f}). Use force=True to override."
 1251|                     )
 1252|                     log.warning(reason)
 1253|                     return False, reason
 1254| 
 1255|             reg[current_active]["active"] = False
 1256|             reg[version]["active"] = True
 1257|             active_map[instrument] = version
 1258|             reg[_ACTIVE_MAP_KEY] = active_map
 1259|             self._save(reg)
 1260|             tag = ""
 1261|             if new_auc is not None and cur_auc is not None:
 1262|                 tag = f" (auc_p_tp1={new_auc:+.4f} over {cur_auc:+.4f})"
 1263|             reason = f"Promoted TradeNet {version} for {instrument}{tag} over {current_active}"
 1264|             log.info(reason)
 1265|             return True, reason
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:TradeNetRegistry._load  src/core/model_registry.py:1128  `def _load(self) -> dict:`
- core.model_registry:_is_meta_key  src/core/model_registry.py:344  `def _is_meta_key(k: str) -> bool:`
- core.model_registry:_file_lock  src/core/model_registry.py:51  `def _file_lock(lock_path: Path, timeout: float = 5.0):`  - Cross-process exclusive lock via O_CREAT|O_EXCL atomic file creation.
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- core.model_registry:TradeNetRegistry._save  src/core/model_registry.py:1138  `def _save(self, reg: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): rollback_tradenet, list_tradenet_versions

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.list_versions[5]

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


============================== PACKET A-0107 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0107 (tier A) - root core.regime_governor:UltronGovernor.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronGovernor.from_prod_config -> UltronGovernor.__init__ [i] -> UltronGovernor.evaluate [i] -> UltronGovernor._build -> UltronGovernor._log_decision -> UltronGovernor.reset [i] -> UltronGovernor.report [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.regime_governor:UltronGovernor.from_prod_config  (src/core/regime_governor.py:125-131)
  125|     def from_prod_config(cls) -> "UltronGovernor":
  126|         """Production constructor — fail-fast. Strict-reads the ``regime_governor``
  127|         section (no silent defaults); a missing section or key raises. This is the
  128|         config boundary; the BEHAVIORAL knobs below were formerly hardcoded class
  129|         constants."""
  130|         from config_layer.production_config import get_prod_section
  131|         return cls(config=get_prod_section("regime_governor"))

### core.regime_governor:UltronGovernor.__init__  (src/core/regime_governor.py:133-171)
  133|     def __init__(self, config: Optional[dict] = None) -> None:
  134|         self._log: logging.Logger = logging.getLogger("ULTRON_GATE")
  135| 
  136|         # BEHAVIORAL knobs. config=None → canonical class-constant defaults (unit-test /
  137|         # standalone path). config=dict (from from_prod_config) → STRICT read: every key
  138|         # must be present or we fail fast — no silent substitution.
  139|         def _req(key: str, default):
  140|             if config is None:
  141|                 return default
  142|             if key not in config:
  143|                 raise KeyError(
  144|                     f"Required config key '{key}' missing from 'regime_governor' section. "
  145|                     f"Add it to the production config (config-first doctrine: no silent defaults)."
  146|                 )
  147|             return config[key]
  148| 
  149|         self.MAX_TRADES_PER_BATCH = int(_req("max_trades_per_batch", UltronGovernor.MAX_TRADES_PER_BATCH))
  150|         self.REGIME_PENALTY = dict(_req("regime_penalty", UltronGovernor.REGIME_PENALTY))
  151|         self.REGIME_ACCEPT_PERCENTILE = dict(_req("regime_accept_percentile", UltronGovernor.REGIME_ACCEPT_PERCENTILE))
  152|         self.DIRECTION_PENALTY = float(_req("direction_penalty", UltronGovernor.DIRECTION_PENALTY))
  153|         self.FALLBACK_THRESHOLD = float(_req("fallback_threshold", UltronGovernor.FALLBACK_THRESHOLD))
  154|         self.WINDOW_MIN_SAMPLES = int(_req("window_min_samples", UltronGovernor.WINDOW_MIN_SAMPLES))
  155|         self.WINDOW_MAXLEN = int(_req("window_maxlen", UltronGovernor.WINDOW_MAXLEN))
  156| 
  157|         # Rolling score windows keyed by regime
  158|         self._windows: Dict[str, Deque[float]] = {
  159|             k: deque(maxlen=self.WINDOW_MAXLEN)
  160|             for k in ("trend", "range", "neutral")
  161|         }
  162| 
  163|         # Daily quota state
  164|         self._current_date: Optional[date] = None
  165|         self._daily_count:  int = 0
  166| 
  167|         # Lifetime statistics (for report())
  168|         self._total_evaluated: int = 0
  169|         self._total_passed:    int = 0
  170|         self._total_penalty:   int = 0
  171|         self._total_quota:     int = 0

### core.regime_governor:UltronGovernor.evaluate  (src/core/regime_governor.py:175-299)
  175|     def evaluate(
  176|         self,
  177|         regime:       str,
  178|         dual_results: dict,
  179|         cfg:          dict,
  180|         candle_date:  date,
  181|     ) -> dict:
  182|         """
  183|         Evaluate one signal through the three-layer governor.
  184| 
  185|         Parameters
  186|         ----------
  187|         regime       : "trend" | "range" | "neutral"
  188|         dual_results : {"breakout": {...}, "trap": {...}}
  189|         cfg          : dual_engine config dict (supplies neutral_min_score)
  190|         candle_date  : trading day date for daily quota boundary
  191| 
  192|         Returns
  193|         -------
  194|         gate_result dict, compatible with engine_runner.py downstream code:
  195|             allow          : bool
  196|             reason         : str  — engine reason or "ultron_penalty" / "ultron_quota"
  197|             reject_stage   : str  — "ultron_penalty" | "ultron_quota" | ""
  198|             selected       : dict | None   — winning engine dict
  199|             original_score : float         — raw engine score before penalty
  200|             adjusted_score : float         — score after penalty, clamped [0,1]
  201|             quota_rank     : int           — 1-based daily approval count (0 if filtered)
  202|         """
  203|         self._total_evaluated += 1
  204| 
  205|         # ── FIX 3: Date boundary reset ────────────────────────────────────────
  206|         if candle_date != self._current_date:
  207|             self._current_date = candle_date
  208|             self._daily_count  = 0
  209| 
  210|         breakout = dual_results.get("breakout", {})
  211|         trap     = dual_results.get("trap",     {})
  212| 
  213|         # ── Engine selection (existing regime rules preserved) ────────────────
  214|         if regime == "trend":
  215|             selected    = dict(breakout)
  216|             gate_reason = "regime_trend"
  217|             raw_score   = float(breakout.get("score", 0.0))
  218| 
  219|         elif regime == "range":
  220|             selected    = dict(trap)
  221|             gate_reason = "regime_range"
  222|             raw_score   = float(trap.get("score", 0.0))
  223| 
  224|         else:  # neutral
  225|             b_score = float(breakout.get("score", 0.0))
  226|             t_score = float(trap.get("score", 0.0))
  227|             b_dir   = int(breakout.get("direction", 0))
  228|             t_dir   = int(trap.get("direction", 0))
  229| 
  230|             # FIX 1: neutral_low_confidence → no hard reject.
  231|             # Pick the higher-scoring engine; the penalty + percentile gate
  232|             # will filter it if confidence is genuinely too low.
  233|             if b_score >= t_score:
  234|                 selected = {
  235|                     "engine":    "breakout",
  236|                     "score":     b_score,
  237|                     "direction": b_dir,
  238|                 }
  239|             else:
  240|                 selected = {
  241|                     "engine":    "trap",
  242|                     "score":     t_score,
  243|                     "direction": t_dir,
  244|                 }
  245|             raw_score   = max(b_score, t_score)
  246|             gate_reason = "regime_neutral_resolved"
  247| 
  248|         # ── FIX 1: Soft penalty (regime + direction) ──────────────────────────
  249|         direction = int((selected or {}).get("direction", 0))
  250|         base_pen  = self.REGIME_PENALTY.get(regime, 0.15)
  251|         dir_pen   = self.DIRECTION_PENALTY if direction == 0 else 0.0
  252|         total_pen = base_pen + dir_pen
  253|         adj_score = max(0.0, min(1.0, raw_score - total_pen))
  254| 
  255|         # ── FIX 2: Percentile gate ────────────────────────────────────────────
  256|         # Record BEFORE evaluating so this signal participates in future
  257|         # percentile calculations (deterministic, no look-ahead).
  258|         window = self._windows.get(regime, self._windows["neutral"])
  259|         window.append(adj_score)
  260|         n = len(window)
  261| 
  262|         if n < self.WINDOW_MIN_SAMPLES:
  263|             # Warmup: use flat fallback threshold
  264|             passes_gate = adj_score >= self.FALLBACK_THRESHOLD
  265|         else:
  266|             pct       = self.REGIME_ACCEPT_PERCENTILE.get(regime, 0.90)
  267|             idx       = min(int(pct * n), n - 1)
  268|             threshold = sorted(window)[idx]
  269|             passes_gate = adj_score >= threshold
  270| 
  271|         if not passes_gate:
  272|             self._total_penalty += 1
  273|             result = self._build(
  274|                 allow=False, reason="ultron_penalty",
  275|                 selected=selected, raw=raw_score, adj=adj_score, rank=0,
  276|             )
  277|             self._log_decision(result, regime, n)
  278|             return result
  279| 
  280|         # ── FIX 3: Daily quota cap ────────────────────────────────────────────
  281|         if self._daily_count >= self.MAX_TRADES_PER_BATCH:
  282|             self._total_quota += 1
  283|             result = self._build(
  284|                 allow=False, reason="ultron_quota",
  285|                 selected=selected, raw=raw_score, adj=adj_score, rank=0,
  286|             )
  287|             self._log_decision(result, regime, n)
  288|             return result
  289| 
  290|         # ── PASS ──────────────────────────────────────────────────────────────
  291|         self._daily_count  += 1
  292|         self._total_passed += 1
  293|         result = self._build(
  294|             allow=True, reason=gate_reason,
  295|             selected=selected, raw=raw_score, adj=adj_score,
  296|             rank=self._daily_count,
  297|         )
  298|         self._log_decision(result, regime, n)
  299|         return result

### core.regime_governor:UltronGovernor._build  (src/core/regime_governor.py:327-344)
  327|     def _build(
  328|         self,
  329|         allow:    bool,
  330|         reason:   str,
  331|         selected: Optional[dict],
  332|         raw:      float,
  333|         adj:      float,
  334|         rank:     int,
  335|     ) -> dict:
  336|         return {
  337|             "allow":          allow,
  338|             "reason":         reason,
  339|             "reject_stage":   "" if allow else reason,
  340|             "selected":       selected,
  341|             "original_score": raw,
  342|             "adjusted_score": adj,
  343|             "quota_rank":     rank,
  344|         }

### core.regime_governor:UltronGovernor._log_decision  (src/core/regime_governor.py:346-359)
  346|     def _log_decision(self, result: dict, regime: str, n_samples: int) -> None:
  347|         """FIX 5: Mandatory structured log on every evaluation."""
  348|         self._log.info(
  349|             "RegimeGov | regime=%s original_score=%.4f adjusted_score=%.4f "
  350|             "allow=%s reason=%r reject_stage=%r quota_rank=%d window_n=%d",
  351|             regime,
  352|             result["original_score"],
  353|             result["adjusted_score"],
  354|             result["allow"],
  355|             result["reason"],
  356|             result["reject_stage"],
  357|             result["quota_rank"],
  358|             n_samples,
  359|         )

### core.regime_governor:UltronGovernor.reset  (src/core/regime_governor.py:301-310)
  301|     def reset(self) -> None:
  302|         """Reset all state. Call between independent backtest runs."""
  303|         for w in self._windows.values():
  304|             w.clear()
  305|         self._current_date    = None
  306|         self._daily_count     = 0
  307|         self._total_evaluated = 0
  308|         self._total_passed    = 0
  309|         self._total_penalty   = 0
  310|         self._total_quota     = 0

### core.regime_governor:UltronGovernor.report  (src/core/regime_governor.py:312-323)
  312|     def report(self) -> str:
  313|         """One-line lifetime summary for logging."""
  314|         rate = (
  315|             self._total_passed / self._total_evaluated * 100
  316|             if self._total_evaluated else 0.0
  317|         )
  318|         return (
  319|             f"RegimeGovernor | evaluated={self._total_evaluated} "
  320|             f"passed={self._total_passed} ({rate:.1f}%) "
  321|             f"filtered_penalty={self._total_penalty} "
  322|             f"filtered_quota={self._total_quota}"
  323|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET A-0108 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0108 (tier A) - root core.signal_audit:SignalAuditRecorder.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SignalAuditRecorder.from_prod_config -> SignalAuditRecorder.__init__ [i] -> SignalAuditRecorder.record_risk [i] -> SignalAuditRecorder.finalize [i] -> SignalAuditRecorder.flush [i] -> SignalAuditRecorder.check_leak_rates [i] -> SignalAuditRecorder.summary [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.signal_audit:SignalAuditRecorder.from_prod_config  (src/core/signal_audit.py:50-76)
   50|     def from_prod_config(
   51|         cls,
   52|         debug_mode: bool = True,
   53|         log_path: str = DEFAULT_LOG_PATH,
   54|     ) -> "SignalAuditRecorder":
   55|         """Production constructor — fail-fast. Strict-reads the three leak-detection thresholds
   56|         from the ``signal_audit`` section; a missing section or key raises (§6.5 A1)."""
   57|         from config_layer.production_config import get_prod_section
   58|         section = get_prod_section("signal_audit")
   59|         if not isinstance(section, dict):
   60|             raise KeyError(
   61|                 "Required config section 'signal_audit' missing. Add it to the production "
   62|                 "config (config-first doctrine: no silent defaults)."
   63|             )
   64|         for key in cls._REQUIRED_KEYS:
   65|             if key not in section:
   66|                 raise KeyError(
   67|                     f"Required config key '{key}' missing from 'signal_audit' section. "
   68|                     f"Add it to the production config (config-first doctrine: no silent defaults)."
   69|                 )
   70|         return cls(
   71|             debug_mode=debug_mode,
   72|             log_path=log_path,
   73|             zone_pass_warn=float(section["zone_pass_warn"]),
   74|             fusion_pass_warn=float(section["fusion_pass_warn"]),
   75|             trade_rate_warn=float(section["trade_rate_warn"]),
   76|         )

### core.signal_audit:SignalAuditRecorder.__init__  (src/core/signal_audit.py:78-103)
   78|     def __init__(
   79|         self,
   80|         debug_mode: bool = True,
   81|         log_path: str = DEFAULT_LOG_PATH,
   82|         # Two-tier (mirrors AcceptanceController): these module-constant defaults are the TEST /
   83|         # programmatic seam. The live path supplies all three via from_prod_config (fail-fast).
   84|         zone_pass_warn: float = _ZONE_PASS_WARN,
   85|         fusion_pass_warn: float = _FUSION_PASS_WARN,
   86|         trade_rate_warn: float = _TRADE_RATE_WARN,
   87|     ) -> None:
   88|         self.debug_mode = debug_mode
   89|         self.log_path   = log_path
   90| 
   91|         self._zone_pass_warn   = float(zone_pass_warn)
   92|         self._fusion_pass_warn = float(fusion_pass_warn)
   93|         self._trade_rate_warn  = float(trade_rate_warn)
   94| 
   95|         # Per-bar accumulator (reset by start_bar)
   96|         self._current: dict[str, Any] = {}
   97| 
   98|         # Session-lifetime counters
   99|         self._total_bars:    int = 0
  100|         self._zone_passes:   int = 0
  101|         self._fusion_passes: int = 0
  102|         self._trade_count:   int = 0
  103|         self._flush_errors:  int = 0

### core.signal_audit:SignalAuditRecorder.record_risk  (src/core/signal_audit.py:163-170)
  163|     def record_risk(self, risk_result: dict) -> None:
  164|         if not self.debug_mode:
  165|             return
  166|         safe = risk_result or {}
  167|         self._current["risk"] = {
  168|             "decision":    str(safe.get("decision", "")),
  169|             "risk_reason": str(safe.get("risk_reason", "")),
  170|         }

### core.signal_audit:SignalAuditRecorder.finalize  (src/core/signal_audit.py:172-179)
  172|     def finalize(self, decision: str, reason: str) -> None:
  173|         if not self.debug_mode:
  174|             return
  175|         self._current["decision"] = str(decision)
  176|         self._current["reason"]   = str(reason)
  177|         self._total_bars += 1
  178|         if str(decision).lower() in ("execute", "approve"):
  179|             self._trade_count += 1

### core.signal_audit:SignalAuditRecorder.flush  (src/core/signal_audit.py:181-200)
  181|     def flush(self) -> None:
  182|         """Append current bar record to the JSONL file. Never raises."""
  183|         if not self.debug_mode:
  184|             return
  185|         if not self._current:
  186|             return
  187|         try:
  188|             os.makedirs(os.path.dirname(self.log_path) if os.path.dirname(self.log_path) else ".", exist_ok=True)
  189|             with open(self.log_path, "a", encoding="utf-8") as fh:
  190|                 fh.write(json.dumps(self._current) + "\n")
  191|         except OSError as exc:
  192|             self._flush_errors += 1
  193|             _COLLECTOR_LOG.warning(
  194|                 "signal_audit flush failed (error #%d): %s | record=%s",
  195|                 self._flush_errors,
  196|                 exc,
  197|                 json.dumps(self._current),
  198|             )
  199|         finally:
  200|             self._current = {}

### core.signal_audit:SignalAuditRecorder.check_leak_rates  (src/core/signal_audit.py:206-242)
  206|     def check_leak_rates(self) -> list[str]:
  207|         """
  208|         Compute session-wide pass/trade rates and return warning strings
  209|         for any rate that exceeds its threshold. Call at end of session.
  210|         """
  211|         if not self.debug_mode or self._total_bars == 0:
  212|             return []
  213| 
  214|         warnings: list[str] = []
  215|         n = self._total_bars
  216| 
  217|         zone_rate   = self._zone_passes   / n
  218|         fusion_rate = self._fusion_passes / n
  219|         trade_rate  = self._trade_count   / n
  220| 
  221|         if zone_rate > self._zone_pass_warn:
  222|             warnings.append(
  223|                 f"LEAK: zone passing {zone_rate:.1%} of bars "
  224|                 f"(threshold {self._zone_pass_warn:.0%}) — check ZoneGateEngine thresholds"
  225|             )
  226|         if fusion_rate > self._fusion_pass_warn:
  227|             warnings.append(
  228|                 f"LEAK: fusion passing {fusion_rate:.1%} of bars "
  229|                 f"(threshold {self._fusion_pass_warn:.0%}) — check FusionEngine calibration"
  230|             )
  231|         if trade_rate > self._trade_rate_warn:
  232|             warnings.append(
  233|                 f"LEAK: trade rate {trade_rate:.1%} of bars "
  234|                 f"(threshold {self._trade_rate_warn:.0%}) — acceptance rate too high"
  235|             )
  236| 
  237|         if self._flush_errors > 0:
  238|             warnings.append(
  239|                 f"AUDIT: {self._flush_errors} flush error(s) — check disk space / permissions on {self.log_path}"
  240|             )
  241| 
  242|         return warnings

### core.signal_audit:SignalAuditRecorder.summary  (src/core/signal_audit.py:248-260)
  248|     def summary(self) -> dict:
  249|         """Return session counters as a plain dict."""
  250|         n = max(self._total_bars, 1)
  251|         return {
  252|             "total_bars":    self._total_bars,
  253|             "zone_passes":   self._zone_passes,
  254|             "fusion_passes": self._fusion_passes,
  255|             "trade_count":   self._trade_count,
  256|             "zone_pass_rate":   round(self._zone_passes   / n, 4),
  257|             "fusion_pass_rate": round(self._fusion_passes / n, 4),
  258|             "trade_rate":       round(self._trade_count   / n, 4),
  259|             "flush_errors":  self._flush_errors,
  260|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET A-0109 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0109 (tier A) - root core.signal_belief_tracker:SignalBeliefTracker.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SignalBeliefTracker.from_prod_config -> SignalBeliefTracker.update [i] -> SignalBeliefTracker.reset [i] -> BeliefRegistry.get [i] -> SignalBeliefTracker.__init__ -> BeliefRegistry.__len__ [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.signal_belief_tracker:SignalBeliefTracker.from_prod_config  (src/core/signal_belief_tracker.py:83-101)
   83|     def from_prod_config(cls, base_config: dict | None = None) -> "SignalBeliefTracker":
   84|         """Production constructor — fail-fast. Strict-reads every knob from
   85|         ``engine_runner.signal_belief`` (nested, not top-level); a missing section or key raises.
   86| 
   87|         Reached only when the gate is enabled: EngineRunner checks ``_belief_enabled`` before
   88|         asking the registry for a tracker (engine_runner.py), and BeliefRegistry creates trackers
   89|         lazily — so this never raises for the 20 production configs that omit the section while
   90|         leaving the gate off.
   91|         """
   92|         from config_layer.production_config import get_prod_section
   93|         section = require_section(
   94|             get_prod_section("engine_runner"), "signal_belief", consumer="SignalBeliefTracker",
   95|         )
   96|         merged = dict(base_config or {})
   97|         merged.update(require_all(
   98|             section, cls._REQUIRED_KEYS,
   99|             section_name="engine_runner.signal_belief", consumer="SignalBeliefTracker",
  100|         ))
  101|         return cls(merged)

### core.signal_belief_tracker:SignalBeliefTracker.update  (src/core/signal_belief_tracker.py:117-172)
  117|     def update(self, fusion_score: float, direction: int) -> BeliefState:
  118|         """Update belief with one candle's post-fusion score.
  119| 
  120|         Parameters
  121|         ----------
  122|         fusion_score  Final fusion output in [0, 1].
  123|         direction     Consensus direction: 1=BUY, -1=SELL, 0=NEUTRAL.
  124|                       Derived from strategy_consensus_direction in context.
  125| 
  126|         Returns
  127|         -------
  128|         BeliefState with approved=True when the gate passes.
  129|         """
  130|         if direction == 0:
  131|             # Neutral candle: decay belief toward zero, reset streak.
  132|             self._belief = self._belief * self._decay
  133|             self._confirm_count = 0
  134|             self._last_direction = 0
  135|             return BeliefState(
  136|                 belief        = self._belief,
  137|                 direction     = 0,
  138|                 confirm_count = 0,
  139|                 approved      = False,
  140|                 reason        = "INSUFFICIENT",
  141|             )
  142| 
  143|         # Signed fusion signal: positive for BUY, negative for SELL.
  144|         fusion_signal = float(fusion_score) * direction
  145|         self._belief = self._decay * self._belief + (1.0 - self._decay) * fusion_signal
  146| 
  147|         # Track consecutive-candle confirmation streak.
  148|         if direction == self._last_direction:
  149|             self._confirm_count += 1
  150|         else:
  151|             # Direction flip: reset streak, start at 1.
  152|             self._confirm_count = 1
  153|         self._last_direction = direction
  154| 
  155|         # Gate decision.
  156|         high_conviction = abs(self._belief) >= self._high_conviction
  157|         confirmed       = self._confirm_count >= self._min_confirms
  158| 
  159|         if high_conviction:
  160|             reason = "HIGH_CONVICTION"
  161|         elif confirmed:
  162|             reason = "CONFIRMED"
  163|         else:
  164|             reason = "INSUFFICIENT"
  165| 
  166|         return BeliefState(
  167|             belief        = self._belief,
  168|             direction     = direction,
  169|             confirm_count = self._confirm_count,
  170|             approved      = high_conviction or confirmed,
  171|             reason        = reason,
  172|         )

### core.signal_belief_tracker:BeliefRegistry.get  (src/core/signal_belief_tracker.py:200-218)
  200|     def get(self, instrument: str, timeframe: str) -> SignalBeliefTracker:
  201|         """Return (or lazily create) the tracker for this instrument+timeframe pair.
  202| 
  203|         Fail-fast (EPIC-84 STORY-84.2): creating a tracker requires ``enabled`` plus every
  204|         behavioral knob in the section — a missing key raises ``ConfigKeyMissingError`` naming
  205|         it (no ``.get("enabled", False)`` literal, no class defaults). Validating here rather
  206|         than in ``__init__`` is deliberate — BacktestRunner wraps registry CONSTRUCTION in a
  207|         try/except that degrades to "belief gate DISABLED", so a constructor raise would be
  208|         swallowed into a fail-open. EngineRunner calls this only when its own
  209|         ``signal_belief.enabled`` is true, outside that guard, so the error is fatal.
  210|         """
  211|         key = f"{instrument}:{timeframe}"
  212|         if key not in self._trackers:
  213|             cfg = require_all(
  214|                 self._config, ("enabled",) + SignalBeliefTracker._REQUIRED_KEYS,
  215|                 section_name="engine_runner.signal_belief", consumer="BeliefRegistry",
  216|             )
  217|             self._trackers[key] = SignalBeliefTracker(cfg)
  218|         return self._trackers[key]

### core.signal_belief_tracker:SignalBeliefTracker.__init__  (src/core/signal_belief_tracker.py:103-115)
  103|     def __init__(self, config: dict) -> None:
  104|         # EPIC-84 STORY-84.2: one require_all, then index — no .get() literal fallbacks.
  105|         cfg = require_all(
  106|             config, self._REQUIRED_KEYS,
  107|             section_name="engine_runner.signal_belief", consumer="SignalBeliefTracker",
  108|         )
  109|         self._decay           = float(cfg["decay"])
  110|         self._high_conviction = float(cfg["high_conviction_threshold"])
  111|         self._min_confirms    = int(cfg["min_confirmations"])
  112| 
  113|         self._belief:        float = 0.0   # signed, range [-1, 1]
  114|         self._last_direction: int  = 0
  115|         self._confirm_count:  int  = 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): SignalBeliefTracker.reset, BeliefRegistry.__len__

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


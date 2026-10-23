
============================== PACKET C-0237 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0237 (tier C) - root utils.trade_logger:log_exit
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): log_exit -> TradeLogger.log_exit [i] -> log_rejection [i] -> TradeLogger.log_rejection [i] -> set_log_path [i] -> set_instrument [i]
- Called from: runtime.backtest_v2:BacktestRunner.run

CODE (only these functions are under review; STUBS are context only)
### utils.trade_logger:TradeLogger.log_exit  (src/utils/trade_logger.py:167-188)
  167|     def log_exit(
  168|         self,
  169|         trade_id:         str,
  170|         pnl_rr_net:       float,
  171|         exit_reason:      str,
  172|         duration_candles: int,
  173|         closed_at:        Optional[datetime] = None,
  174|     ) -> None:
  175|         """
  176|         Called after a trade closes (TP / SL / TIME_STOP).
  177|         Linked to ENTRY via trade_id.
  178|         """
  179|         record = {
  180|             "event":            "EXIT",
  181|             "trade_id":         trade_id,
  182|             "timestamp":        _now_iso(closed_at),
  183|             "exit_reason":      exit_reason,
  184|             "pnl_rr_net":       round(pnl_rr_net, 4),
  185|             "win":              pnl_rr_net > 0,
  186|             "duration_candles": duration_candles,
  187|         }
  188|         self._write(record)

### utils.trade_logger:TradeLogger.log_rejection  (src/utils/trade_logger.py:192-213)
  192|     def log_rejection(
  193|         self,
  194|         instrument:    str,
  195|         features:      dict,
  196|         fusion_result: "FusionResult",
  197|         reason:        str,
  198|         candle_idx:    int,
  199|     ) -> None:
  200|         """
  201|         Log rejected signals — critical for learning loop.
  202|         Rejections that later turn out to be profitable reveal gate weakness.
  203|         """
  204|         record = {
  205|             "event":      "REJECT",
  206|             "timestamp":  _now_iso(),
  207|             "instrument": instrument,
  208|             "candle_idx": candle_idx,
  209|             "reason":     reason,
  210|             "features":   _safe_features(features),
  211|             "fusion":     fusion_result.to_dict(),
  212|         }
  213|         self._write(record)

### utils.trade_logger:set_instrument  (src/utils/trade_logger.py:303-312)
  303| def set_instrument(instrument: str) -> None:
  304|     """Route the module-level singleton to a per-instrument log file.
  305|     Call once at startup before any trades are logged.
  306| 
  307|     Example:
  308|         set_instrument("BTCUSDT")  →  logs/fusion_trades_BTCUSDT.jsonl
  309|         set_instrument("EURUSD")   →  logs/fusion_trades_EURUSD.jsonl
  310|     """
  311|     global _default_logger
  312|     _default_logger = TradeLogger(instrument=instrument)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.trade_logger:_get_logger  src/utils/trade_logger.py:278  `def _get_logger() -> TradeLogger:`
- utils.trade_logger:_now_iso  src/utils/trade_logger.py:250  `def _now_iso(dt: Optional[datetime] = None) -> str:`
- utils.trade_logger:TradeLogger._write  src/utils/trade_logger.py:217  `def _write(self, record: dict) -> None:`
- utils.trade_logger:_safe_features  src/utils/trade_logger.py:256  `def _safe_features(features: dict) -> dict:`  - Round floats for compact storage; skip None values.
- utils.trade_logger:TradeLogger.__init__  src/utils/trade_logger.py:99  `def __init__(self, path: Path | str | None = None,`
TRIVIAL (omitted, <= 4 lines): log_exit, log_rejection, set_log_path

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


============================== PACKET C-0238 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0238 (tier C) - root utils.validation_contract:require_manifest
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): require_manifest -> assert_summary_matches_manifest [i] -> classify_run_status [i] -> load_intent_contract [i] -> validate_manifest_against_intent [i] -> summary_from_assertions [i]
- Called from: research.evidence.run_close_out:finalize_run

CODE (only these functions are under review; STUBS are context only)
### utils.validation_contract:require_manifest  (src/utils/validation_contract.py:30-37)
   30| def require_manifest(run_dir: Path | str) -> dict[str, Any]:
   31|     """Return the manifest for run_dir, or raise MissingManifestError. Anti-H1 gate for any code
   32|     path that is about to emit an economic/market claim."""
   33|     p = Path(run_dir) / "run_manifest.json"
   34|     if not p.exists():
   35|         raise MissingManifestError(
   36|             f"economic/market claim refused: no run_manifest.json in {run_dir} (anti-H1)")
   37|     return json.loads(p.read_text(encoding="utf-8"))

### utils.validation_contract:assert_summary_matches_manifest  (src/utils/validation_contract.py:40-49)
   40| def assert_summary_matches_manifest(summary: dict[str, Any], manifest: dict[str, Any]) -> None:
   41|     """Raise SummaryManifestMismatch if any load-bearing summary field ≠ manifest (anti-H2)."""
   42|     diffs = []
   43|     for k in _SUMMARY_MANIFEST_KEYS:
   44|         if k not in summary:
   45|             continue
   46|         if summary[k] != manifest.get(k):
   47|             diffs.append(f"{k}: summary={summary[k]!r} != manifest={manifest.get(k)!r}")
   48|     if diffs:
   49|         raise SummaryManifestMismatch("summary disagrees with manifest (H2): " + "; ".join(diffs))

### utils.validation_contract:classify_run_status  (src/utils/validation_contract.py:52-58)
   52| def classify_run_status(stdout: str, returncode: int, timed_out: bool = False) -> str:
   53|     """'OK' only on a non-empty stdout AND returncode 0 AND not timed out; else 'ERROR'.
   54| 
   55|     A timeout / empty stdout / non-zero exit NEVER defaults to success (anti-H3/AH-03)."""
   56|     if timed_out or returncode != 0 or not (stdout or "").strip():
   57|         return "ERROR"
   58|     return "OK"

### utils.validation_contract:validate_manifest_against_intent  (src/utils/validation_contract.py:65-88)
   65| def validate_manifest_against_intent(manifest: dict[str, Any],
   66|                                      intent: dict[str, Any]) -> list[str]:
   67|     """Return a list of violations where the manifest's actual path ≠ the intent contract (H3).
   68| 
   69|     Empty list == FLOW matches intent (necessary, not sufficient — human still reviews)."""
   70|     violations: list[str] = []
   71| 
   72|     def _cmp(field: str, intent_key: str | None = None) -> None:
   73|         ik = intent_key or field
   74|         if ik in intent and manifest.get(field) != intent[ik]:
   75|             violations.append(f"{field}: manifest={manifest.get(field)!r} != intent={intent[ik]!r}")
   76| 
   77|     _cmp("validation_lens")
   78|     _cmp("exit_model")
   79|     _cmp("cost_model_bps")
   80|     _cmp("label_source")
   81|     _cmp("instruments")
   82| 
   83|     # network / broker gating: intent says whether they are allowed.
   84|     if intent.get("allow_network") is False and manifest.get("network", "none") != "none":
   85|         violations.append(f"network={manifest.get('network')!r} but intent allow_network=false")
   86|     if intent.get("allow_broker") is False and manifest.get("dry_run") is not True:
   87|         violations.append("dry_run is not True but intent allow_broker=false")
   88|     return violations

### utils.validation_contract:summary_from_assertions  (src/utils/validation_contract.py:91-105)
   91| def summary_from_assertions(assertions: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
   92|     """Generate the canonical prose-facing summary FROM assertions + manifest (anti-H2/VP-05).
   93| 
   94|     Producers/agents should render summaries via this, never free-hand — so a summary structurally
   95|     cannot drift from what ran."""
   96|     return {
   97|         "run_id": manifest.get("run_id"),
   98|         "instruments": manifest.get("instruments"),
   99|         "validation_lens": manifest.get("validation_lens"),
  100|         "cost_model_bps": manifest.get("cost_model_bps"),
  101|         "label_source": manifest.get("label_source"),
  102|         "exit_model": manifest.get("exit_model"),
  103|         "validation_flow_review": manifest.get("validation_flow_review"),
  104|         "result": assertions,
  105|     }
TRIVIAL (omitted, <= 4 lines): load_intent_contract

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_cmp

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


============================== PACKET C-0239 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0239 (tier C) - root utils.zone_schema_migrator:migrate_zone_registry
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): migrate_zone_registry -> is_legacy_zone -> is_new_zone -> migrate_zone_list -> migrate_zone -> _validate_new_zone
- Called from: utils.zone_schema_migrator:validate_zone_schema

CODE (only these functions are under review; STUBS are context only)
### utils.zone_schema_migrator:migrate_zone_registry  (src/utils/zone_schema_migrator.py:187-246)
  187| def migrate_zone_registry(
  188|     registry_path: str,
  189|     backup: bool = True,
  190| ) -> dict:
  191|     """
  192|     Migrate a zone_registry.json file from legacy → new schema IN PLACE.
  193| 
  194|     Args:
  195|         registry_path: path to zone_registry.json
  196|         backup: if True, creates .bak copy before overwriting
  197| 
  198|     Returns:
  199|         Migrated registry dict (new schema)
  200| 
  201|     Raises:
  202|         FileNotFoundError: if registry_path does not exist
  203|         ZoneSchemaError: if any zone cannot be migrated
  204|     """
  205|     if not os.path.exists(registry_path):
  206|         raise FileNotFoundError(
  207|             f"migrate_zone_registry: registry not found at '{registry_path}'"
  208|         )
  209| 
  210|     with open(registry_path, "r", encoding="utf-8") as f:
  211|         raw = json.load(f)
  212| 
  213|     if "zones" not in raw or not isinstance(raw["zones"], list):
  214|         raise ZoneSchemaError(
  215|             f"migrate_zone_registry: expected top-level 'zones' list in {registry_path}"
  216|         )
  217| 
  218|     # Check if migration is needed
  219|     any_legacy = any(is_legacy_zone(z) for z in raw["zones"])
  220|     all_new = all(is_new_zone(z) for z in raw["zones"])
  221| 
  222|     if all_new and not any_legacy:
  223|         logger.info(
  224|             "migrate_zone_registry: '%s' already uses new schema — no migration needed.",
  225|             registry_path,
  226|         )
  227|         return raw
  228| 
  229|     if backup:
  230|         bak_path = registry_path + ".bak"
  231|         shutil.copy2(registry_path, bak_path)
  232|         logger.info("migrate_zone_registry: backup written to '%s'", bak_path)
  233| 
  234|     new_zones = migrate_zone_list(raw["zones"])
  235|     raw["zones"] = new_zones
  236|     raw["schema_version"] = "v2"
  237|     raw["migrated"] = True
  238| 
  239|     with open(registry_path, "w", encoding="utf-8") as f:
  240|         json.dump(raw, f, indent=2)
  241| 
  242|     logger.info(
  243|         "migrate_zone_registry: migrated %d zone(s) in '%s' to new schema.",
  244|         len(new_zones), registry_path,
  245|     )
  246|     return raw

### utils.zone_schema_migrator:migrate_zone_list  (src/utils/zone_schema_migrator.py:161-180)
  161| def migrate_zone_list(zones: List[dict]) -> List[dict]:
  162|     """
  163|     Migrate a list of zone dicts.
  164| 
  165|     Args:
  166|         zones: list of zone dicts (mixed legacy/new allowed)
  167| 
  168|     Returns:
  169|         list of zone dicts all in new schema
  170| 
  171|     Raises:
  172|         ZoneSchemaError: if any zone cannot be migrated
  173|     """
  174|     migrated = []
  175|     for i, zone in enumerate(zones):
  176|         try:
  177|             migrated.append(migrate_zone(zone))
  178|         except ZoneSchemaError as exc:
  179|             raise ZoneSchemaError(f"migrate_zone_list: zone[{i}] failed: {exc}") from exc
  180|     return migrated

### utils.zone_schema_migrator:migrate_zone  (src/utils/zone_schema_migrator.py:78-154)
   78| def migrate_zone(zone: dict) -> dict:
   79|     """
   80|     Migrate a single zone dict from legacy → new schema.
   81| 
   82|     Rules:
   83|       mu        = center
   84|       sigma     = radius
   85|       weights   = uniform vector of length len(mu), each = 1/len(mu)
   86|       threshold = min_score
   87| 
   88|     Args:
   89|         zone: a zone dict (may be legacy OR already-new schema)
   90| 
   91|     Returns:
   92|         zone dict in new schema (always — idempotent if already new)
   93| 
   94|     Raises:
   95|         ZoneSchemaError: if the zone is neither valid legacy nor valid new schema
   96|     """
   97|     if is_new_zone(zone):
   98|         # Already migrated — validate and return as-is
   99|         _validate_new_zone(zone)
  100|         return dict(zone)
  101| 
  102|     if not is_legacy_zone(zone):
  103|         raise ZoneSchemaError(
  104|             f"zone_schema_migrator: zone has unrecognised schema. "
  105|             f"Expected legacy keys {_LEGACY_INDICATOR_KEYS} or "
  106|             f"new keys {_NEW_REQUIRED_KEYS}. Got: {set(zone.keys())}"
  107|         )
  108| 
  109|     # ── Legacy → New migration ────────────────────────────────────────────────
  110|     center = zone.get("center")
  111|     radius = zone.get("radius")
  112|     min_score = zone.get("min_score")
  113| 
  114|     if center is None:
  115|         raise ZoneSchemaError("migrate_zone: legacy zone missing 'center' field")
  116|     if radius is None:
  117|         raise ZoneSchemaError("migrate_zone: legacy zone missing 'radius' field")
  118|     if min_score is None:
  119|         raise ZoneSchemaError("migrate_zone: legacy zone missing 'min_score' field")
  120| 
  121|     # Coerce to list if scalar
  122|     mu: List[float] = [float(center)] if not isinstance(center, list) else [float(v) for v in center]
  123|     sigma: List[float] = [float(radius)] if not isinstance(radius, list) else [float(v) for v in radius]
  124| 
  125|     if len(mu) != len(sigma):
  126|         raise ZoneSchemaError(
  127|             f"migrate_zone: center length ({len(mu)}) != radius length ({len(sigma)}). "
  128|             "Cannot determine uniform weights — zone data is inconsistent."
  129|         )
  130| 
  131|     n = len(mu)
  132|     weights: List[float] = [round(1.0 / n, 8)] * n if n > 0 else []
  133| 
  134|     threshold = float(min_score)
  135| 
  136|     new_zone: dict = {
  137|         "mu":        mu,
  138|         "sigma":     sigma,
  139|         "weights":   weights,
  140|         "threshold": threshold,
  141|     }
  142| 
  143|     # Preserve any extra fields (e.g. "weight" used as zone importance score)
  144|     preserved_extras = {
  145|         k: v for k, v in zone.items()
  146|         if k not in _LEGACY_INDICATOR_KEYS and k not in _NEW_REQUIRED_KEYS
  147|     }
  148|     new_zone.update(preserved_extras)
  149| 
  150|     logger.debug(
  151|         "migrate_zone: migrated legacy zone | mu=%s sigma=%s threshold=%.4f",
  152|         mu, sigma, threshold,
  153|     )
  154|     return new_zone

### utils.zone_schema_migrator:_validate_new_zone  (src/utils/zone_schema_migrator.py:253-288)
  253| def _validate_new_zone(zone: dict) -> None:
  254|     """
  255|     Strict validation of a zone in the new schema.
  256| 
  257|     Raises:
  258|         ZoneSchemaError: if any required field is missing or malformed
  259|     """
  260|     missing = _NEW_REQUIRED_KEYS - set(zone.keys())
  261|     if missing:
  262|         raise ZoneSchemaError(
  263|             f"_validate_new_zone: missing required keys: {sorted(missing)}"
  264|         )
  265| 
  266|     mu = zone["mu"]
  267|     sigma = zone["sigma"]
  268|     weights = zone["weights"]
  269|     threshold = zone["threshold"]
  270| 
  271|     if not isinstance(mu, list) or len(mu) == 0:
  272|         raise ZoneSchemaError("_validate_new_zone: 'mu' must be a non-empty list")
  273|     if not isinstance(sigma, list) or len(sigma) == 0:
  274|         raise ZoneSchemaError("_validate_new_zone: 'sigma' must be a non-empty list")
  275|     if not isinstance(weights, list) or len(weights) == 0:
  276|         raise ZoneSchemaError("_validate_new_zone: 'weights' must be a non-empty list")
  277|     if len(mu) != len(sigma) or len(mu) != len(weights):
  278|         raise ZoneSchemaError(
  279|             f"_validate_new_zone: mu/sigma/weights length mismatch: "
  280|             f"len(mu)={len(mu)}, len(sigma)={len(sigma)}, len(weights)={len(weights)}"
  281|         )
  282| 
  283|     try:
  284|         float(threshold)
  285|     except (TypeError, ValueError):
  286|         raise ZoneSchemaError(
  287|             f"_validate_new_zone: 'threshold' must be numeric, got {type(threshold).__name__}"
  288|         )
TRIVIAL (omitted, <= 4 lines): is_legacy_zone, is_new_zone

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


============================== PACKET C-0240 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0240 (tier C) - root utils.zone_schema_migrator:validate_zone_schema
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_zone_schema
- Called from: engines.feature_cluster_similarity:run_feature_cluster_similarity

CODE (only these functions are under review; STUBS are context only)
### utils.zone_schema_migrator:validate_zone_schema  (src/utils/zone_schema_migrator.py:291-312)
  291| def validate_zone_schema(registry: dict) -> None:
  292|     """
  293|     Validate an entire zone registry dict against the new schema.
  294| 
  295|     Args:
  296|         registry: loaded zone registry dict (must have 'zones' list)
  297| 
  298|     Raises:
  299|         ZoneSchemaError: if any zone fails new-schema validation
  300|     """
  301|     if "zones" not in registry or not isinstance(registry["zones"], list):
  302|         raise ZoneSchemaError(
  303|             "validate_zone_schema: registry must have a top-level 'zones' list"
  304|         )
  305| 
  306|     for i, zone in enumerate(registry["zones"]):
  307|         try:
  308|             _validate_new_zone(zone)
  309|         except ZoneSchemaError as exc:
  310|             raise ZoneSchemaError(
  311|                 f"validate_zone_schema: zone[{i}] invalid: {exc}"
  312|             ) from exc
STUBS (callees outside this flow - signature + first docstring line only)
- utils.zone_schema_migrator:_validate_new_zone  src/utils/zone_schema_migrator.py:253  `def _validate_new_zone(zone: dict) -> None:`  - Strict validation of a zone in the new schema.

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


============================== PACKET C-0028 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0028 (tier C) - root analytics.clustering:TradeClustering.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeClustering.__init__ -> TradeClustering.loss_rate_by_condition [i] -> TradeClustering.cluster_losses
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### analytics.clustering:TradeClustering.__init__  (src/analytics/clustering.py:27-37)
   27|     def __init__(
   28|         self,
   29|         zone_threshold: float = 0.55,
   30|         rr_threshold: float = 2.0,
   31|         confidence_threshold: float = 0.60,
   32|         min_cluster_size: int = _MIN_CLUSTER_SIZE,
   33|     ):
   34|         self.zone_threshold = zone_threshold
   35|         self.rr_threshold = rr_threshold
   36|         self.confidence_threshold = confidence_threshold
   37|         self.min_cluster_size = min_cluster_size

### analytics.clustering:TradeClustering.loss_rate_by_condition  (src/analytics/clustering.py:57-76)
   57|     def loss_rate_by_condition(self, trades: list) -> dict:
   58|         """Compute loss rate for each condition cluster."""
   59|         clusters = self.cluster_losses(trades)
   60|         result = {}
   61|         for condition, cluster_losses in clusters.items():
   62|             # Count all trades in same condition (not just losses)
   63|             if condition == "low_zone":
   64|                 all_in_condition = [t for t in trades if float(t.get("zone", 1.0)) < self.zone_threshold]
   65|             elif condition == "low_rr":
   66|                 all_in_condition = [t for t in trades if float(t.get("rr", 99.0)) < self.rr_threshold]
   67|             elif condition == "low_confidence":
   68|                 all_in_condition = [t for t in trades if float(t.get("confidence", 1.0)) < self.confidence_threshold]
   69|             elif condition == "ranging_regime":
   70|                 all_in_condition = [t for t in trades if t.get("regime") == "RANGING"]
   71|             else:
   72|                 all_in_condition = cluster_losses
   73| 
   74|             loss_rate = len(cluster_losses) / len(all_in_condition) if all_in_condition else 0.0
   75|             result[condition] = {"loss_rate": loss_rate, "loss_count": len(cluster_losses), "total": len(all_in_condition)}
   76|         return result

### analytics.clustering:TradeClustering.cluster_losses  (src/analytics/clustering.py:39-55)
   39|     def cluster_losses(self, trades: list) -> dict:
   40|         """Return dict of condition → list of losing trades matching that condition."""
   41|         losses = [t for t in trades if t.get("result") == "LOSS"]
   42|         if not losses:
   43|             return {}
   44| 
   45|         clusters = {
   46|             "low_zone": [t for t in losses if float(t.get("zone", 1.0)) < self.zone_threshold],
   47|             "low_rr": [t for t in losses if float(t.get("rr", 99.0)) < self.rr_threshold],
   48|             "low_confidence": [t for t in losses if float(t.get("confidence", 1.0)) < self.confidence_threshold],
   49|             "ranging_regime": [t for t in losses if t.get("regime") == "RANGING"],
   50|         }
   51| 
   52|         # Filter out small clusters (noise)
   53|         filtered = {k: v for k, v in clusters.items() if len(v) >= self.min_cluster_size}
   54|         log.info("TradeClustering: %d clusters from %d losses", len(filtered), len(losses))
   55|         return filtered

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


============================== PACKET C-0029 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0029 (tier C) - root analytics.metrics_oracle:recompute
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cagr -> return_to_max_dd [i] -> sharpe [i] -> recovery_factor [i] -> median [i] -> percentile -> avg_planned_rr [i] -> planned_rr
- Called from: analytics.metrics_oracle:recompute, scripts.research.qualify_interpreter:_delta_metrics

CODE (only these functions are under review; STUBS are context only)
### analytics.metrics_oracle:cagr  (src/analytics/metrics_oracle.py:111-116)
  111| def cagr(total_return: float, total_candles: int, bar_minutes: int = _BAR_MINUTES_M15) -> float:
  112|     """Span-aware CAGR: (1+ret)^(1/years) − 1, years from candle span."""
  113|     years = (total_candles * bar_minutes) / _MINUTES_PER_YEAR if total_candles > 0 else 0.0
  114|     if years > 0 and (1.0 + total_return) > 0:
  115|         return (1.0 + total_return) ** (1.0 / years) - 1.0
  116|     return 0.0

### analytics.metrics_oracle:sharpe  (src/analytics/metrics_oracle.py:136-147)
  136| def sharpe(rr: list[float]) -> float:
  137|     """Per-trade Sharpe = mean(R) / population_stdev(R). <2 trades or zero variance → 0.0.
  138| 
  139|     Mirrors governance/portfolio_validation.py:125-131 (population variance, ÷N, not
  140|     annualized) so the two independent implementations can be reconciled. Independent
  141|     code path — imports nothing from the production metrics modules."""
  142|     n = len(rr)
  143|     if n < 2:
  144|         return 0.0
  145|     mean = sum(rr) / n
  146|     var = sum((r - mean) ** 2 for r in rr) / n
  147|     return mean / (var ** 0.5) if var > 0 else 0.0

### analytics.metrics_oracle:recovery_factor  (src/analytics/metrics_oracle.py:150-158)
  150| def recovery_factor(rr: list[float]) -> float:
  151|     """R-space recovery factor = ΣR / max_drawdown_rr. Zero DD → 0.0.
  152| 
  153|     The classical recovery factor (net profit / max drawdown). The production path
  154|     exposes only the %-space MAR form (`return_to_max_dd`); this R-space form has no
  155|     production counterpart and exists for invariant coverage. Net-negative R over zero
  156|     DD is impossible (a losing run always draws down), so DD>0 whenever ΣR<0."""
  157|     dd = max_drawdown_rr(rr)
  158|     return (sum(rr) / dd) if dd > 0 else 0.0

### analytics.metrics_oracle:percentile  (src/analytics/metrics_oracle.py:226-241)
  226| def percentile(xs: list[float], p: float):
  227|     """Linear-interpolated percentile on the sorted sample (numpy-style):
  228|     position = p/100*(N-1), interpolate between the bracketing order statistics.
  229|     Empty → None. Independent of the production `_v2_percentile`."""
  230|     if not xs:
  231|         return None
  232|     ordered = sorted(xs)
  233|     n = len(ordered)
  234|     if n == 1:
  235|         return float(ordered[0])
  236|     pos = (p / 100.0) * (n - 1)
  237|     base = int(pos)               # floor
  238|     rem = pos - base
  239|     if base + 1 >= n:
  240|         return float(ordered[-1])
  241|     return float(ordered[base] * (1.0 - rem) + ordered[base + 1] * rem)
STUBS (callees outside this flow - signature + first docstring line only)
- analytics.metrics_oracle:max_drawdown_rr  src/analytics/metrics_oracle.py:81  `def max_drawdown_rr(rr: list[float]) -> float:`  - Peak-to-trough on the cumulative-R equity walk (absolute R, ≥ 0).
TRIVIAL (omitted, <= 4 lines): return_to_max_dd, median, avg_planned_rr, planned_rr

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


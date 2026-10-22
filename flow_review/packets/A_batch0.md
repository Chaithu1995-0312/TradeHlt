
============================== PACKET A-0001 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0001 (tier A) - root config_layer.config_builder:ConfigBuilder.build
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigBuilder.build -> ConfigBuilder._complete -> classify_market -> _load_router_cfg -> get_prod_section -> _get_registry_path -> _assert_registry_exists -> _leading_symbol_token
- Called from: agent.cli:_load_config, agent.findings_synthesizer:synthesize_finding, agent.groq_client:_load_cfg, agent.modes.pipeline_mode:_live_dry_run, analytics.sl_tp_comparator:SLTPComparator.from_prod_config
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with

CODE (only these functions are under review; STUBS are context only)
### config_layer.config_builder:ConfigBuilder.build  (src/config_layer/config_builder.py:77-126)
   77|     def build(
   78|         instrument: str,
   79|         overrides: Optional[dict] = None,
   80|         *,
   81|         stamp_mode: ConstructionMode = ConstructionMode.ROUTER_BASE,
   82|         stamp_version: Optional[str] = None,
   83|         stamp_note: str = "ConfigBuilder.build → market_router class profile ± overrides",
   84|     ) -> CRTConfig:
   85|         """
   86|         Build a validated, immutable CRTConfig from a COMPLETE declared field set.
   87| 
   88|         Parameters
   89|         ----------
   90|         instrument : str
   91|             Trading instrument symbol (e.g. "EURUSD", "BTCUSDT"). Must be declared in
   92|             market_router.symbol_map (UnknownInstrumentError otherwise).
   93|         overrides : dict
   94|             Every CRTConfig field (EPIC-84: no router base, no defaults). A missing field
   95|             raises ConfigKeyMissingError; an unknown key raises ValueError. To start from the
   96|             production config instead, use ConfigBuilder.from_production.
   97|         stamp_mode : ConstructionMode
   98|             P1 observe provenance (default ROUTER_BASE). Production loader passes
   99|             PRODUCTION_MERGED so there is no intermediate false ROUTER warning.
  100| 
  101|         Returns
  102|         -------
  103|         CRTConfig
  104|             Frozen, immutable config. Mutation attempts will raise FrozenInstanceError.
  105| 
  106|         Raises
  107|         ------
  108|         ValueError
  109|             If any override key is not a valid CRTConfig field name.
  110|         ConfigKeyMissingError
  111|             If any CRTConfig field is not declared.
  112|         """
  113|         fields = dict(overrides or {})
  114|         okeys: list[str] = list(fields.keys())
  115|         base = ConfigBuilder._complete(instrument, fields, "ConfigBuilder.build")
  116| 
  117|         # P1 observe stamp (see CRT_CONFIG_CONSTRUCTION_PROTOCOL.md)
  118|         stamp(
  119|             base,
  120|             stamp_mode,
  121|             instrument=instrument,
  122|             version=stamp_version,
  123|             override_keys=okeys,
  124|             note=stamp_note,
  125|         )
  126|         return base

### config_layer.config_builder:ConfigBuilder._complete  (src/config_layer/config_builder.py:64-74)
   64|     def _complete(instrument: str, fields: dict, consumer: str) -> CRTConfig:
   65|         """Fail closed: validate the instrument, require every CRTConfig field, construct."""
   66|         classify_market(instrument)          # unknown instrument -> UnknownInstrumentError
   67|         _validate_override_keys(fields)
   68|         missing = sorted(_ALLOWED_OVERRIDE_KEYS - set(fields))
   69|         if missing:
   70|             raise ConfigKeyMissingError(
   71|                 missing, section="CRTConfig", consumer=consumer,
   72|                 source=f"instrument={instrument}",
   73|             )
   74|         return CRTConfig(**fields)

### config_layer.market_router:classify_market  (src/config_layer/market_router.py:59-82)
   59| def classify_market(instrument: str) -> str:
   60|     """Return the market class (e.g. "FOREX" / "CRYPTO") for `instrument`.
   61| 
   62|     Raises UnknownInstrumentError if the instrument (or its leading symbol
   63|     token) is not declared in market_router.symbol_map.
   64|     """
   65|     cfg = _load_router_cfg()
   66|     symbol_map: Dict[str, str] = cfg["symbol_map"]
   67| 
   68|     token = str(instrument).strip().upper()
   69|     if token in symbol_map:
   70|         return symbol_map[token]
   71| 
   72|     base = _leading_symbol_token(instrument)
   73|     if base in symbol_map:
   74|         return symbol_map[base]
   75| 
   76|     raise UnknownInstrumentError(
   77|         f"classify_market: instrument {instrument!r} (token={token!r}, "
   78|         f"leading_symbol={base!r}) has no entry in market_router.symbol_map. "
   79|         f"Known symbols: {sorted(symbol_map)}. Add it to "
   80|         "configs/production/<ACTIVE_VERSION>.json market_router.symbol_map — "
   81|         "no safe default is applied (F-057)."
   82|     )

### config_layer.production_config:get_prod_section  (src/config_layer/production_config.py:490-526)
  490| def get_prod_section(section: str, version: Optional[str] = None) -> dict:
  491|     """
  492|     Return a raw dict section from the production config JSON.
  493| 
  494|     Used by subsystems (rr_trained, crt_gaussian_scorer, llama_gate, etc.)
  495|     to load their own config blocks without going through CRTConfig.
  496| 
  497|     Parameters
  498|     ----------
  499|     section : str
  500|         Top-level key in the JSON, e.g. 'rr_model', 'gaussian_scorer',
  501|         'tuner', 'portfolio', 'llama_gate', 'training'.
  502|     version : str | None
  503|         Config version. Defaults to PROD_VERSION.
  504| 
  505|     Returns
  506|     -------
  507|     dict
  508|         The section dict.
  509| 
  510|     Raises
  511|     ------
  512|     RuntimeError
  513|         If the registry file is missing or the section is absent.
  514|     """
  515|     v = version or PROD_VERSION
  516|     registry_path = _get_registry_path(v)
  517|     _assert_registry_exists(registry_path)
  518|     with open(registry_path, encoding="utf-8") as f:
  519|         data = json.load(f)
  520|     if section not in data:
  521|         raise RuntimeError(
  522|             f"Section '{section}' not found in production config {registry_path}.\n"
  523|             f"Available sections: {sorted(k for k in data if not k.startswith('_'))}\n"
  524|             f"Add the missing section to v1_multi_2026_03.json."
  525|         )
  526|     return data[section]

### config_layer.production_config:_assert_registry_exists  (src/config_layer/production_config.py:120-137)
  120| def _assert_registry_exists(path: Path) -> None:
  121|     """Fail fast if the registry file is missing — never run with engine defaults."""
  122|     if not path.exists():
  123|         available = sorted(path.parent.glob("*.json")) if path.parent.exists() else []
  124|         available_versions = [p.stem for p in available if not p.name.startswith("promotion_log")]
  125|         raise RuntimeError(
  126|             f"\n{'═'*60}\n"
  127|             f"  ❌ PRODUCTION CONFIG NOT FOUND\n\n"
  128|             f"  Expected: {path}\n\n"
  129|             f"  This is a hard stop. Never run with engine defaults in\n"
  130|             f"  execution mode — that bypasses all tuning and validation.\n\n"
  131|             f"  To fix:\n"
  132|             f"    1. Check that production_configs/ exists.\n"
  133|             f"    2. Run: python promotion_manager.py list\n"
  134|             f"    3. Update PROD_VERSION in production_config.py.\n\n"
  135|             f"  Available versions: {available_versions or 'none'}\n"
  136|             f"{'═'*60}\n"
  137|         )

### config_layer.market_router:_leading_symbol_token  (src/config_layer/market_router.py:48-56)
   48| def _leading_symbol_token(instrument: str) -> str:
   49|     """Return the symbol before the first underscore, uppercased.
   50| 
   51|     Filename-derived instrument hints carry the real symbol before the first
   52|     underscore (e.g. "XAUUSD_M15" -> "XAUUSD"). Returns the whole token
   53|     unchanged when there is no underscore.
   54|     """
   55|     token = str(instrument).strip().upper()
   56|     return token.split("_", 1)[0] if "_" in token else token
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_config_provenance:stamp  src/config_layer/crt_config_provenance.py:77  `def stamp(`  - Record provenance for a CRTConfig instance (observe-only).
- config_layer.config_builder:_validate_override_keys  src/config_layer/config_builder.py:252  `def _validate_override_keys(overrides: dict) -> None:`  - Raise ValueError if any key is not a known CRTConfig field.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _load_router_cfg, _get_registry_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.state_identity.CRTConfig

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


============================== PACKET A-0003 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0003 (tier A) - root config_layer.config_builder:ConfigBuilder.validate_divergence
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigBuilder.validate_divergence -> ConfigBuilder.from_production -> get_active_version -> load_prod_config_from_registry -> _verify_config_hash -> _compute_params_hash -> require_section -> _check_mapping
- Called from: agent.findings_synthesizer:synthesize_finding, agent.groq_client:_load_cfg, charts.chart_series:build_config_pin, charts.crt_overlay:resolve_states, charts.crt_overlay:run_spine_for_states
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with

CODE (only these functions are under review; STUBS are context only)
### config_layer.config_builder:ConfigBuilder.validate_divergence  (src/config_layer/config_builder.py:213-245)
  213|     def validate_divergence(
  214|         forex_instrument: str = "EURUSD",
  215|         crypto_instrument: str = "BTCUSDT",
  216|     ) -> dict:
  217|         """
  218|         Build configs for one FOREX and one CRYPTO instrument and return
  219|         a comparison dict. Used for validation / smoke-testing.
  220| 
  221|         Returns
  222|         -------
  223|         dict with keys: forex_cfg, crypto_cfg, divergence_fields
  224|             divergence_fields is a dict of field_name → (forex_val, crypto_val)
  225|             for every field that differs between the two configs.
  226|         """
  227|         forex_cfg  = ConfigBuilder.from_production(forex_instrument)
  228|         crypto_cfg = ConfigBuilder.from_production(crypto_instrument)
  229| 
  230|         forex_dict  = dataclasses.asdict(forex_cfg)
  231|         crypto_dict = dataclasses.asdict(crypto_cfg)
  232| 
  233|         divergence = {
  234|             k: (forex_dict[k], crypto_dict[k])
  235|             for k in forex_dict
  236|             if forex_dict[k] != crypto_dict[k]
  237|         }
  238| 
  239|         return {
  240|             "forex_instrument":  forex_instrument,
  241|             "crypto_instrument": crypto_instrument,
  242|             "forex_cfg":         forex_cfg,
  243|             "crypto_cfg":        crypto_cfg,
  244|             "divergence_fields": divergence,
  245|         }

### config_layer.config_builder:ConfigBuilder.from_production  (src/config_layer/config_builder.py:176-205)
  176|     def from_production(
  177|         instrument: str,
  178|         version: Optional[str] = None,
  179|         overrides: Optional[dict] = None,
  180|     ) -> CRTConfig:
  181|         """Production config for ``instrument`` (``version`` or ACTIVE_VERSION), with optional
  182|         declared overrides on top. The base is a declared config file, never code.
  183| 
  184|         Replaces the old bare ``ConfigBuilder.build(instrument)`` router-base path (EPIC-84).
  185|         """
  186|         from config_layer.production_config import (
  187|             get_active_version,
  188|             load_prod_config_from_registry,
  189|         )
  190| 
  191|         ver = version or get_active_version()
  192|         prod = load_prod_config_from_registry(ver, instrument)
  193|         if not overrides:
  194|             return prod
  195|         _validate_override_keys(overrides)
  196|         out = replace(prod, **overrides)
  197|         stamp(
  198|             out,
  199|             ConstructionMode.EXPLICIT,
  200|             instrument=instrument,
  201|             version=ver,
  202|             override_keys=list(overrides.keys()),
  203|             note="ConfigBuilder.from_production — production config ± declared overrides",
  204|         )
  205|         return out

### config_layer.production_config:get_active_version  (src/config_layer/production_config.py:61-80)
   61| def get_active_version() -> str:
   62|     """Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty."""
   63|     if not _ACTIVE_VERSION_FILE.exists():
   64|         raise RuntimeError(
   65|             "No active version pointer found at configs/production/ACTIVE_VERSION. "
   66|             "Run promotion_manager.py promote first."
   67|         )
   68|     try:
   69|         resolved = _ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
   70|     except OSError as exc:
   71|         raise RuntimeError(
   72|             f"Failed to read configs/production/ACTIVE_VERSION: {exc}"
   73|         ) from exc
   74|     if not resolved:
   75|         raise RuntimeError(
   76|             "configs/production/ACTIVE_VERSION is empty. "
   77|             "Run promotion_manager.py promote first."
   78|         )
   79|     _log.info("Active production config: %s", resolved)
   80|     return resolved

### config_layer.production_config:load_prod_config_from_registry  (src/config_layer/production_config.py:337-458)
  337| def load_prod_config_from_registry(
  338|     version: str,
  339|     instrument: str,
  340|     registry_dir: str = PRODUCTION_REGISTRY_DIR,
  341|     verify_hash: bool = True,
  342| ) -> CRTConfig:
  343|     """
  344|     Load a versioned config from the production registry and build a CRTConfig.
  345| 
  346|     Parameters
  347|     ----------
  348|     version : str
  349|         Version string, e.g. 'v1_multi_2026_03'.
  350|     instrument : str
  351|         Trading instrument.
  352|     registry_dir : str
  353|         Path to the production_configs/ folder.
  354|     verify_hash : bool
  355|         If True (default), verifies config_hash before building.
  356|         Set False only for debugging — never in production.
  357| 
  358|     Returns
  359|     -------
  360|     CRTConfig
  361|         Frozen config built from the stored params.
  362| 
  363|     Raises
  364|     ------
  365|     RuntimeError
  366|         If the registry file is missing.
  367|     RuntimeError
  368|         If config_hash verification fails.
  369|     """
  370|     registry_path = _get_registry_path(version, registry_dir)
  371|     _assert_registry_exists(registry_path)
  372| 
  373|     with open(registry_path, encoding="utf-8") as f:
  374|         data = json.load(f)
  375| 
  376|     if "params" not in data:
  377|         raise ConfigKeyMissingError(
  378|             ["params"], section="<root>", consumer="load_prod_config_from_registry",
  379|             version=version, source=str(registry_path),
  380|         )
  381|     params = data["params"]
  382|     if not params:
  383|         raise RuntimeError(
  384|             f"Production registry {registry_path} has no 'params' key.\n"
  385|             "This file may be corrupted. Re-run promotion_manager.py to rebuild."
  386|         )
  387| 
  388|     # ── Hash verification ──────────────────────────────────────────────────
  389|     if verify_hash:
  390|         stored_hash = data.get("config_hash")
  391|         if stored_hash:
  392|             _verify_config_hash(params, stored_hash)
  393|         else:
  394|             raise RuntimeError(
  395|                 f"Registry {registry_path} has no 'config_hash' field — "
  396|                 "refusing to load an unhashed config. "
  397|                 "Run promotion_manager.py to regenerate with hash."
  398|             )
  399| 
  400|     # ── Merge crt_engine section into overrides ────────────────────────────
  401|     # crt_engine.* fields map 1-to-1 with CRTConfig fields. params section
  402|     # wins over crt_engine defaults (tuned params take precedence).
  403|     # EPIC-84: no defaults, no fallbacks. Both sections are required, and every CRTConfig
  404|     # field must be declared (crt_engine / params / engine_runner) before the build, so a
  405|     # missing key fails closed here instead of silently taking the CRTConfig code value.
  406|     _where = dict(consumer="load_prod_config_from_registry", version=version,
  407|                   source=str(registry_path))
  408|     crt_engine = require_section(data, "crt_engine", **_where)
  409|     _er = require_section(data, "engine_runner", **_where)
  410|     _require_crt_complete(crt_engine, params, _er, **_where)
  411|     coerced = _coerce_crt_engine(crt_engine)
  412|     # `instrument_overrides` is a meta sub-dict (handled by
  413|     # resolve_instrument_overrides below from the raw crt_engine), NOT a
  414|     # CRTConfig field — strip it so ConfigBuilder key-validation doesn't reject.
  415|     coerced.pop("instrument_overrides", None)
  416|     # `breakout_disp_threshold_overrides` is a per-symbol meta map (O1, mandatory): resolved
  417|     # below into CRTConfig.breakout_disp_threshold, never a CRTConfig field itself.
  418|     coerced.pop("breakout_disp_threshold_overrides", None)
  419|     merged = {**coerced, **params}   # params (tuned) wins over crt_engine
  420|     merged["breakout_disp_threshold"] = resolve_breakout_disp_threshold(
  421|         crt_engine, instrument, params)
  422| 
  423|     # ── Resolve allowed_sessions (global + per-instrument override) ─────────
  424|     # JSON stores lowercase ("london", "new_york"); the engine wants canonical
  425|     # keys ("LONDON", "NEWYORK", "OFF_SESSION"). resolve_allowed_sessions is the
  426|     # single source of truth shared with ConfigValidator and the sweeps.
  427|     merged["allowed_sessions"] = resolve_allowed_sessions(_er, instrument)
  428| 
  429|     # ── Per-instrument CRT overrides (governed; applied LAST so they win) ────
  430|     # The ONLY supported place for instrument-scoped CRT param divergence.
  431|     # Merged after params/crt_engine/allowed_sessions so they are never
  432|     # silently overwritten (the failure mode of hardcoding in market_router).
  433|     _inst_over = resolve_instrument_overrides(crt_engine, instrument)
  434|     if _inst_over:
  435|         if ("breakout_disp_threshold" in _inst_over
  436|                 and float(_inst_over["breakout_disp_threshold"])
  437|                 != merged["breakout_disp_threshold"]):
  438|             raise ValueError(
  439|                 f"{registry_path}: breakout_disp_threshold for {instrument} is set by both "
  440|                 f"crt_engine.instrument_overrides ({_inst_over['breakout_disp_threshold']}) and "
  441|                 f"the resolved breakout_disp_threshold_overrides/global "
  442|                 f"({merged['breakout_disp_threshold']}). Declare it in one place (EPIC-84 O1)."
  443|             )
  444|         merged.update(_inst_over)
  445| 
  446|     from config_layer.crt_config_provenance import ConstructionMode
  447| 
  448|     # P1 observe: stamp PRODUCTION_MERGED directly (no intermediate ROUTER_BASE warning).
  449|     return ConfigBuilder.build(
  450|         instrument,
  451|         overrides=merged,
  452|         stamp_mode=ConstructionMode.PRODUCTION_MERGED,
  453|         stamp_version=version,
  454|         stamp_note=(
  455|             "load_prod_config_from_registry — crt_engine∪params (params win)"
  456|             "∪instrument_overrides"
  457|         ),
  458|     )

### config_layer.production_config:_verify_config_hash  (src/config_layer/production_config.py:96-109)
   96| def _verify_config_hash(params: dict, stored_hash: str) -> None:
   97|     """
   98|     Verify that params match the stored hash.
   99|     Raises RuntimeError if mismatch — indicates accidental edit or tampering.
  100|     """
  101|     computed = _compute_params_hash(params)
  102|     if computed != stored_hash:
  103|         raise RuntimeError(
  104|             f"Config integrity check FAILED.\n"
  105|             f"  Stored hash:   {stored_hash}\n"
  106|             f"  Computed hash: {computed}\n"
  107|             f"  The production registry file may have been manually edited.\n"
  108|             f"  Use promotion_manager.py to update configs safely."
  109|         )

### config_layer.strict_config:require_section  (src/config_layer/strict_config.py:130-145)
  130| def require_section(
  131|     cfg: Mapping,
  132|     name: str,
  133|     *,
  134|     consumer: str,
  135|     version: str | None = None,
  136|     source: str | None = None,
  137| ) -> Mapping:
  138|     """Return the nested section ``cfg[name]``; absent or non-mapping fails closed."""
  139|     top = _check_mapping(cfg, "<root>", consumer, version, source)
  140|     if name not in top:
  141|         raise ConfigKeyMissingError(
  142|             [name], section="<root>", consumer=consumer,
  143|             version=version, source=source,
  144|         )
  145|     return _check_mapping(top[name], name, consumer, version, source)

### config_layer.strict_config:_check_mapping  (src/config_layer/strict_config.py:75-87)
   75| def _check_mapping(section: Any, section_name: str, consumer: str,
   76|                    version: str | None, source: str | None) -> Mapping:
   77|     if isinstance(section, Mapping):
   78|         return section
   79|     if section is None:
   80|         raise ConfigKeyMissingError(
   81|             ["<section>"], section=section_name, consumer=consumer,
   82|             version=version, source=source,
   83|         )
   84|     raise TypeError(
   85|         f"config section '{section_name}' for {consumer} must be a mapping, "
   86|         f"got {type(section).__name__}"
   87|     )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.config_builder:_validate_override_keys  src/config_layer/config_builder.py:252  `def _validate_override_keys(overrides: dict) -> None:`  - Raise ValueError if any key is not a known CRTConfig field.
- config_layer.crt_config_provenance:stamp  src/config_layer/crt_config_provenance.py:77  `def stamp(`  - Record provenance for a CRTConfig instance (observe-only).
- config_layer.production_config:_get_registry_path  src/config_layer/production_config.py:116  `def _get_registry_path(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> Path:`
- config_layer.production_config:_assert_registry_exists  src/config_layer/production_config.py:120  `def _assert_registry_exists(path: Path) -> None:`  - Fail fast if the registry file is missing — never run with engine defaults.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:_require_crt_complete  src/config_layer/production_config.py:316  `def _require_crt_complete(crt_engine: dict, params: dict, engine_runner: dict, *,`  - Raise ConfigKeyMissingError naming every CRTConfig field not declared in its owning
- config_layer.production_config:_coerce_crt_engine  src/config_layer/production_config.py:461  `def _coerce_crt_engine(raw: dict) -> dict:`  - Coerce JSON-native types in the crt_engine section to the types expected
- config_layer.production_config:resolve_breakout_disp_threshold  src/config_layer/production_config.py:192  `def resolve_breakout_disp_threshold(`  - Resolve the per-symbol BREAKOUT displacement threshold.
- config_layer.production_config:resolve_allowed_sessions  src/config_layer/production_config.py:163  `def resolve_allowed_sessions(`  - Resolve the canonical allowed-session tuple for an instrument.
- config_layer.production_config:resolve_instrument_overrides  src/config_layer/production_config.py:228  `def resolve_instrument_overrides(`  - Resolve per-instrument CRTConfig field overrides.
TRIVIAL (omitted, <= 4 lines): _compute_params_hash

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.sha256[2]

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


============================== PACKET A-0004 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0004 (tier A) - root config_layer.config_builder:ConfigBuilder.build
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _validate_override_keys -> ConfigKeyMissingError.__init__ [i] -> stamp [i] -> _utc_now -> fingerprint
- Called from: agent.findings_synthesizer:synthesize_finding, agent.groq_client:GroqClient.__init__, agent.groq_client:_load_cfg, bitnet.bitnet_runner:BitNetRunner.__init__, config_layer.config_builder:ConfigBuilder._complete
KNOWN (already recorded - do NOT re-report these):
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with

CODE (only these functions are under review; STUBS are context only)
### config_layer.config_builder:_validate_override_keys  (src/config_layer/config_builder.py:252-259)
  252| def _validate_override_keys(overrides: dict) -> None:
  253|     """Raise ValueError if any key is not a known CRTConfig field."""
  254|     unknown = set(overrides.keys()) - _ALLOWED_OVERRIDE_KEYS
  255|     if unknown:
  256|         raise ValueError(
  257|             f"ConfigBuilder: unknown override key(s): {sorted(unknown)}. "
  258|             f"Valid keys: {sorted(_ALLOWED_OVERRIDE_KEYS)}"
  259|         )

### config_layer.strict_config:ConfigKeyMissingError.__init__  (src/config_layer/strict_config.py:45-59)
   45|     def __init__(
   46|         self,
   47|         missing: Iterable[str],
   48|         *,
   49|         section: str,
   50|         consumer: str,
   51|         version: str | None = None,
   52|         source: str | None = None,
   53|     ) -> None:
   54|         self.missing = tuple(missing)
   55|         self.section = section
   56|         self.consumer = consumer
   57|         self.version = version
   58|         self.source = source
   59|         super().__init__(self.missing)

### config_layer.crt_config_provenance:stamp  (src/config_layer/crt_config_provenance.py:77-126)
   77| def stamp(
   78|     cfg: CRTConfig,
   79|     mode: ConstructionMode,
   80|     *,
   81|     instrument: Optional[str] = None,
   82|     version: Optional[str] = None,
   83|     override_keys: Optional[list[str] | tuple[str, ...]] = None,
   84|     note: str = "",
   85|     log: bool = True,
   86| ) -> CRTConfigProvenance:
   87|     """Record provenance for a CRTConfig instance (observe-only)."""
   88|     prov = CRTConfigProvenance(
   89|         mode=mode,
   90|         instrument=instrument,
   91|         version=version,
   92|         override_keys=tuple(sorted(override_keys or ())),
   93|         stamped_utc=_utc_now(),
   94|         note=note,
   95|     )
   96|     with _lock:
   97|         _registry[id(cfg)] = prov
   98|         event = {
   99|             "event": "CRT_CONFIG_STAMP",
  100|             **prov.to_dict(),
  101|             "fingerprint": list(fingerprint(cfg)),
  102|         }
  103|         _observe_log.append(event)
  104|         if len(_observe_log) > _MAX_OBSERVE_EVENTS:
  105|             del _observe_log[: len(_observe_log) - _MAX_OBSERVE_EVENTS]
  106| 
  107|     if log:
  108|         level = logging.WARNING if mode == ConstructionMode.ROUTER_BASE else logging.DEBUG
  109|         logger.log(
  110|             level,
  111|             "CRTConfig stamped mode=%s instrument=%s version=%s overrides=%s fp=%s",
  112|             mode.value,
  113|             instrument,
  114|             version,
  115|             prov.override_keys,
  116|             fingerprint(cfg),
  117|         )
  118|         if mode == ConstructionMode.ROUTER_BASE:
  119|             logger.warning(
  120|                 "F-057 observe: ROUTER_BASE CRTConfig is NOT production-merged. "
  121|                 "For live-equivalent thresholds use load_prod_config_from_registry. "
  122|                 "instrument=%s fp=%s",
  123|                 instrument,
  124|                 fingerprint(cfg),
  125|             )
  126|     return prov

### config_layer.crt_config_provenance:fingerprint  (src/config_layer/crt_config_provenance.py:65-74)
   65| def fingerprint(cfg: CRTConfig) -> tuple:
   66|     """Stable threshold fingerprint for loader comparison (not full equality)."""
   67|     return (
   68|         float(cfg.body_ratio_min),
   69|         float(cfg.atr_multiplier_min),
   70|         float(cfg.expansion_atr_min_distance),
   71|         float(cfg.retest_depth_max),
   72|         float(cfg.retest_atr_depth_fraction),
   73|         float(cfg.atr_min_displacement),
   74|     )
TRIVIAL (omitted, <= 4 lines): _utc_now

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


============================== PACKET A-0005 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0005 (tier A) - root config_layer.config_validator:_load_validator_cfg
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_validator_cfg -> _validator_require [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### config_layer.config_validator:_load_validator_cfg  (src/config_layer/config_validator.py:49-64)
   49| def _load_validator_cfg() -> dict:
   50|     """Load config_validator section from production JSON. Raises if missing."""
   51|     try:
   52|         from config_layer.production_config import get_prod_section
   53|         cfg = get_prod_section("config_validator")
   54|         if not cfg:
   55|             raise RuntimeError(
   56|                 "config_validator section missing from production config JSON. "
   57|                 "Add it to configs/production/v1_multi_2026_03.json."
   58|             )
   59|         return cfg
   60|     except ImportError as exc:
   61|         raise RuntimeError(
   62|             f"Failed to import production_config: {exc}. "
   63|             "Cannot load config_validator settings."
   64|         ) from exc

### config_layer.config_validator:_validator_require  (src/config_layer/config_validator.py:67-74)
   67| def _validator_require(cfg: dict, key: str) -> object:
   68|     """Strict accessor for validator config — raises if key absent."""
   69|     if key not in cfg:
   70|         raise KeyError(
   71|             f"Required config key '{key}' missing from config_validator section. "
   72|             f"Add it to configs/production/v1_multi_2026_03.json."
   73|         )
   74|     return cfg[key]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET A-0006 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0006 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigValidator.validate_production -> get_prod_metadata -> ConfigValidator._reject -> ConfigValidator._discover_csvs -> ConfigValidator.validate -> _params_to_crt_config -> _run_instrument -> CandleLoader.__init__
- Called from: analytics.sl_tp_comparator:run_comparison_from_backtest, charts.chart_series:build_config_pin, charts.chart_series:load_base_candles, charts.crt_overlay:run_spine_for_states, data_ingestion.dataset_integrity:_active_config_hash
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### config_layer.config_validator:ConfigValidator.validate_production  (src/config_layer/config_validator.py:492-525)
  492|     def validate_production(
  493|         version: Optional[str] = None,
  494|         csv_paths: Optional[dict] = None,
  495|     ) -> dict:
  496|         """
  497|         Validate the currently-active production config.
  498|         Useful for regression checks after code changes.
  499| 
  500|         Parameters
  501|         ----------
  502|         version : str or None
  503|             Production version to load. Defaults to PROD_VERSION.
  504|         csv_paths : dict or None
  505|             Override instrument CSV paths. Falls back to data/ directory.
  506|         """
  507|         from config_layer.production_config import PROD_VERSION, get_prod_metadata
  508|         target_version = version or PROD_VERSION
  509|         meta = get_prod_metadata()
  510|         params = (meta or {}).get("params", {})
  511| 
  512|         if not params:
  513|             return ConfigValidator._reject(
  514|                 target_version, {},
  515|                 hard_failures=[f"No params found for version '{target_version}'."],
  516|             )
  517| 
  518|         if csv_paths is None:
  519|             csv_paths = ConfigValidator._discover_csvs()
  520| 
  521|         return ConfigValidator.validate(
  522|             params=params,
  523|             csv_paths=csv_paths,
  524|             config_id=f"prod_validation_{target_version}",
  525|         )

### config_layer.production_config:get_prod_metadata  (src/config_layer/production_config.py:305-313)
  305| def get_prod_metadata() -> dict:
  306|     """
  307|     Return the full production registry entry for the current version.
  308|     Includes params, validation_summary, hash, and notes.
  309|     """
  310|     registry_path = _get_registry_path(PROD_VERSION)
  311|     _assert_registry_exists(registry_path)
  312|     with open(registry_path, encoding="utf-8") as f:
  313|         return json.load(f)

### config_layer.config_validator:ConfigValidator._reject  (src/config_layer/config_validator.py:530-547)
  530|     def _reject(config_id: str, params: dict, hard_failures: list) -> dict:
  531|         """Return an immediate rejection report without running any backtests."""
  532|         print(f"\n  [REJECT] REJECTED ({config_id}): {hard_failures[0]}")
  533|         return {
  534|             "decision":           "REJECT",
  535|             "config_id":          config_id,
  536|             "validated_at":       datetime.now(timezone.utc).isoformat(),
  537|             "params":             params,
  538|             "metrics":            {
  539|                 "final_score": -999.0, "mean_score": -999.0,
  540|                 "consistency_penalty": 0.0,
  541|                 "total_trades": 0, "max_drawdown_across": 1.0,
  542|             },
  543|             "per_instrument":     {},
  544|             "instruments_tested": [],
  545|             "hard_failures":      hard_failures,
  546|             "warnings":           [],
  547|         }

### config_layer.config_validator:ConfigValidator._discover_csvs  (src/config_layer/config_validator.py:550-566)
  550|     def _discover_csvs(data_dir: str = "data") -> dict:
  551|         """Auto-discover instrument CSVs from a data directory."""
  552|         p = Path(data_dir)
  553|         if not p.exists():
  554|             return {}
  555|         csv_paths = {}
  556|         for csv_file in sorted(p.glob("*.csv")):
  557|             stem = csv_file.stem.upper()
  558|             # Infer instrument from filename (e.g. EURUSD_M15 -> EURUSD)
  559|             for inst in [
  560|                 "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "NZDUSD",
  561|                 "XAUUSD", "BTCUSDT", "ETHUSDT", "US30", "NAS100",
  562|             ]:
  563|                 if inst in stem:
  564|                     csv_paths[inst] = str(csv_file)
  565|                     break
  566|         return csv_paths

### config_layer.config_validator:ConfigValidator.validate  (src/config_layer/config_validator.py:348-489)
  348|     def validate(
  349|         params: dict,
  350|         csv_paths: dict,
  351|         config_id: str = "unnamed",
  352|         use_llm: bool = False,
  353|         warmup_candles: int = 30,
  354|         engine_runner: dict | None = None,
  355|     ) -> dict:
  356|         """
  357|         Validate a params dict against all provided instrument CSVs.
  358| 
  359|         Parameters
  360|         ----------
  361|         params : dict
  362|             CRTConfig-compatible parameter dict.
  363|         csv_paths : dict
  364|             {instrument_name: csv_file_path} mapping.
  365|         config_id : str
  366|             Human label for this validation run.
  367|         use_llm : bool
  368|             Reserved for future LLM gate integration (currently unused).
  369|         warmup_candles : int
  370|             Warmup candles for each backtest run.
  371| 
  372|         Returns
  373|         -------
  374|         dict
  375|             ValidationReport:
  376|             {
  377|               "decision":           "APPROVE" | "REJECT",
  378|               "config_id":          str,
  379|               "validated_at":       ISO timestamp,
  380|               "params":             dict,
  381|               "metrics":            {final_score, mean_score, ...},
  382|               "per_instrument":     {inst: {score, trades, ...}},
  383|               "instruments_tested": [str, ...],
  384|               "hard_failures":      [str, ...],
  385|               "warnings":           [str, ...],
  386|             }
  387|         """
  388|         if not csv_paths:
  389|             return ConfigValidator._reject(
  390|                 config_id, params,
  391|                 hard_failures=["No CSV paths provided -- nothing to validate."],
  392|             )
  393| 
  394|         # EPIC-84: the CRTConfig is built per instrument (candidate params on top of that
  395|         # instrument's production config) inside the loop below.
  396| 
  397|         W = 60
  398|         print(f"\n{'='*W}")
  399|         print(f"  CONFIG VALIDATOR -- {config_id}")
  400|         print(f"  Instruments: {list(csv_paths.keys())}")
  401|         print(f"{'='*W}")
  402| 
  403|         # -- Per-instrument backtest -----------------------------------
  404|         per_instrument: dict = {}
  405|         for inst, csv_path in csv_paths.items():
  406|             if not Path(csv_path).exists():
  407|                 return ConfigValidator._reject(
  408|                     config_id, params,
  409|                     hard_failures=[f"CSV not found for {inst}: {csv_path}"],
  410|                 )
  411| 
  412|             # Build CRTConfig: candidate params on top of this instrument's production config
  413|             # (unknown keys ignored; EPIC-84 -- no code defaults fill unnamed fields).
  414|             try:
  415|                 crt_config = _params_to_crt_config(params, inst)
  416|             except Exception as exc:
  417|                 return ConfigValidator._reject(
  418|                     config_id, params,
  419|                     hard_failures=[f"Failed to build CRTConfig from params for {inst}: {exc}"],
  420|                 )
  421| 
  422|             # Apply per-instrument session override so an ROI gain that comes
  423|             # from allowed_sessions_overrides is scored on the SAME set the live
  424|             # runtime uses (production_config is the single source of truth).
  425|             inst_cfg = crt_config
  426|             if engine_runner is not None:
  427|                 import dataclasses
  428|                 from config_layer.production_config import resolve_allowed_sessions
  429|                 _sessions = resolve_allowed_sessions(engine_runner, inst)
  430|                 if _sessions is not None:
  431|                     inst_cfg = dataclasses.replace(crt_config, allowed_sessions=_sessions)
  432| 
  433|             print(f"  Running {inst} ...")
  434|             try:
  435|                 result = _run_instrument(inst, csv_path, inst_cfg, warmup=warmup_candles)
  436|             except Exception as exc:
  437|                 return ConfigValidator._reject(
  438|                     config_id, params,
  439|                     hard_failures=[f"Backtest failed for {inst}: {exc}"],
  440|                 )
  441|             per_instrument[inst] = result
  442| 
  443|             status = "OK" if result["error"] is None else f"ERROR: {result['error']}"
  444|             print(
  445|                 f"    {inst}: score={result['score']:.4f}  trades={result['trades']}  "
  446|                 f"wr={result['win_rate']:.1%}  exp={result['expectancy_rr']:.3f}R  "
  447|                 f"dd={result['max_drawdown']:.1%}  [{status}]"
  448|             )
  449| 
  450|         # -- Aggregate ------------------------------------------------
  451|         metrics = _aggregate_metrics(per_instrument)
  452| 
  453|         # -- Quality gates --------------------------------------------
  454|         decision, hard_failures, warnings = _run_quality_gates(
  455|             per_instrument, metrics, params
  456|         )
  457| 
  458|         # -- Print summary --------------------------------------------
  459|         print(f"\n  Aggregate:")
  460|         print(f"    Final score:    {metrics['final_score']:.4f}")
  461|         print(f"    Mean score:     {metrics['mean_score']:.4f}")
  462|         print(f"    Consistency (-): {metrics['consistency_penalty']:.4f}")
  463|         print(f"    Total trades:    {metrics['total_trades']}")
  464|         print(f"    Max drawdown:    {metrics['max_drawdown_across']:.1%}")
  465| 
  466|         if warnings:
  467|             print(f"\n  Warnings ({len(warnings)}):")
  468|             for w in warnings:
  469|                 print(f"    [!] {w}")
  470|         if hard_failures:
  471|             print(f"\n  Hard failures ({len(hard_failures)}):")
  472|             for f_ in hard_failures:
  473|                 print(f"    [X] {f_}")
  474| 
  475|         icon = "[APPROVE]" if decision == "APPROVE" else "[REJECT]"
  476|         print(f"\n  {icon} Decision: {decision}")
  477|         print(f"{'='*W}\n")
  478| 
  479|         return {
  480|             "decision":           decision,
  481|             "config_id":          config_id,
  482|             "validated_at":       datetime.now(timezone.utc).isoformat(),
  483|             "params":             params,
  484|             "metrics":            metrics,
  485|             "per_instrument":     per_instrument,
  486|             "instruments_tested": list(csv_paths.keys()),
  487|             "hard_failures":      hard_failures,
  488|             "warnings":           warnings,
  489|         }

### config_layer.config_validator:_params_to_crt_config  (src/config_layer/config_validator.py:105-119)
  105| def _params_to_crt_config(params: dict, instrument: str):
  106|     """Candidate params ON TOP OF the production config for ``instrument``.
  107| 
  108|     EPIC-84 (no defaults): before, the fields a candidate did not name came from CRTConfig
  109|     code defaults. Now they come from the active production config -- the candidate is
  110|     judged against the declared config it would replace. Unknown keys are still ignored
  111|     (the params dict also carries non-CRT knobs); session_windows/conf_weights/sizing_bands
  112|     are never taken from a flat params dict.
  113|     """
  114|     from config_layer.config_builder import ConfigBuilder
  115|     from config_layer.state_identity import CRTConfig
  116|     known = {f.name for f in CRTConfig.__dataclass_fields__.values()
  117|              if f.name not in ("session_windows", "conf_weights", "sizing_bands")}
  118|     kwargs = {k: v for k, v in params.items() if k in known}
  119|     return ConfigBuilder.from_production(instrument, overrides=kwargs or None)

### config_layer.config_validator:_run_instrument  (src/config_layer/config_validator.py:147-189)
  147| def _run_instrument(
  148|     instrument: str,
  149|     csv_path: str,
  150|     crt_config,
  151|     warmup: int | None = None,
  152| ) -> dict:
  153|     """Run a single-instrument backtest and return a metrics dict. Raises on any failure."""
  154|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
  155|     cfg = BacktestConfig.from_prod_config(
  156|         instrument=instrument,
  157|         crt_config=crt_config,
  158|         pip_size=0.0001,
  159|         scorer_mode="calibrated",
  160|         allow_router_crt_config=False,
  161|         strategy_id="",
  162|     )
  163|     if warmup is not None:
  164|         cfg.warmup_candles = warmup
  165|     loader = CandleLoader(str(csv_path), instrument)
  166|     runner = BacktestRunner(cfg, csv_path=str(csv_path))
  167|     m = runner.run(loader.stream(), loader.count(), output_dir="results/validation_tmp")
  168| 
  169|     n_trades  = m.approved_trades
  170|     win_rate  = _safe(m.win_rate)
  171|     exp_rr    = _safe(m.avg_rr_net)
  172|     max_dd    = _safe(m.max_drawdown_pct)
  173|     total_pnl = _safe(m.total_pnl_rr_net)
  174|     total_ret = _safe(m.total_return_pct)
  175|     score     = _fitness_score(win_rate, exp_rr, n_trades, max_dd)
  176| 
  177|     return {
  178|         "score":         round(score, 4),
  179|         "trades":        n_trades,
  180|         "win_rate":      round(win_rate, 4),
  181|         "expectancy_rr": round(exp_rr, 4),
  182|         "max_drawdown":  round(max_dd, 4),
  183|         "total_pnl_rr":  round(total_pnl, 4),
  184|         # [trust-layer F6, 2026-06-10] Thread ROI out so _aggregate_metrics can surface
  185|         # total_return_pct_across (it read this key but it was never produced → dead 0.0).
  186|         # ROI stays additive/measure-only — never folded into final_score.
  187|         "total_return_pct": round(total_ret, 4),
  188|         "error":         None,
  189|     }

### runtime.backtest_v2:CandleLoader.__init__  (src/runtime/backtest_v2.py:998-1026)
  998|     def __init__(self, filepath: str, instrument: str = "UNKNOWN"):
  999|         # R3 Dataset Identity admission (CH-dataset-identity-r3-v1).
 1000|         # Bound XAUUSD M15: rewrite to Phase-1 candidate + hash/range (not APPROVED).
 1001|         # FORENSIC native HTF CSVs: reject. Unbound instruments: path passthrough.
 1002|         # CH-corpus-ssot (2026-10-08): admission AND content come from the corpus SSOT
 1003|         # (`corpus_store.load`) — the loader parses the SSOT's in-memory bytes, so the
 1004|         # dataset_id / sha256 a run reports describe exactly what stream() yields.
 1005|         from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
 1006|         try:
 1007|             admission = _load_corpus(filepath, instrument, sequence_check=False)
 1008|         except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
 1009|             raise DatasetIntegrityError(
 1010|                 f"corpus admission failed (R3 fail-closed): {exc}"
 1011|             ) from exc
 1012|         self.corpus     = admission
 1013|         guarded = admission.path
 1014|         self.filepath   = guarded
 1015|         self.instrument = instrument
 1016|         self.log        = logging.getLogger("CRT.CandleLoader")
 1017|         # ── Phase 3: clock provenance ───────────────────────────────────────────
 1018|         # CH-corpus-clock-contract-v1: the SSOT load above already required a configured,
 1019|         # declared clock for this corpus and normalized its timestamps to canonical UTC (once).
 1020|         # Gated at construction (the SSOT load raises ClockProvenanceError), so an undeclared
 1021|         # corpus fails here rather than lazily on first iteration.
 1022|         if admission.rewritten or guarded != str(filepath):
 1023|             self.log.info(
 1024|                 "R3 admitted %s -> %s (dataset_id=%s; NOT AUTHORITATIVE / NOT APPROVED)",
 1025|                 filepath, guarded, admission.dataset_id,
 1026|             )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:_get_registry_path  src/config_layer/production_config.py:116  `def _get_registry_path(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> Path:`
- config_layer.production_config:_assert_registry_exists  src/config_layer/production_config.py:120  `def _assert_registry_exists(path: Path) -> None:`  - Fail fast if the registry file is missing — never run with engine defaults.
- config_layer.production_config:resolve_allowed_sessions  src/config_layer/production_config.py:163  `def resolve_allowed_sessions(`  - Resolve the canonical allowed-session tuple for an instrument.
- config_layer.config_validator:_aggregate_metrics  src/config_layer/config_validator.py:192  `def _aggregate_metrics(per_instrument: dict) -> dict:`  - Compute cross-instrument aggregate from per-instrument results.
- config_layer.config_validator:_run_quality_gates  src/config_layer/config_validator.py:236  `def _run_quality_gates(`  - Apply quality gates.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.config_validator:_safe  src/config_layer/config_validator.py:94  `def _safe(v: Any, default: float = 0.0) -> float:`
- config_layer.config_validator:_fitness_score  src/config_layer/config_validator.py:122  `def _fitness_score(`  - Compute a [0, 1]-ish fitness score from backtest metrics.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.from_production[2], ?.stream[2], data_ingestion.ohlcv_schema.DatasetIntegrityError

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


============================== PACKET A-0007 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0007 (tier A) - root config_layer.crt_config_completeness:require_complete
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): require_complete
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_config_completeness:require_complete  (src/config_layer/crt_config_completeness.py:138-173)
  138| def require_complete(
  139|     crt_engine: dict, params: dict, *externally_owned_sections: dict, context: str = ""
  140| ) -> None:
  141|     """Raise ValueError naming every CRTConfig field that is not explicitly declared, in its
  142|     currently-correct location. `externally_owned_sections` are the real owning section(s) for
  143|     EXTERNALLY_OWNED_FIELDS (e.g. pass `engine_runner`); omit to skip that check (backward
  144|     compatible with callers that only care about the crt_engine/params surface). Read-only: takes
  145|     plain dicts, mutates nothing, calls nothing else. The loader uses the same `missing_*`
  146|     functions (and raises ConfigKeyMissingError instead of ValueError) -- see module docstring."""
  147|     missing_scalar = missing_scalar_fields(crt_engine, params)
  148|     missing_nonscalar = missing_nonscalar_fields(crt_engine)
  149|     missing_external = (
  150|         missing_externally_owned_fields(*externally_owned_sections)
  151|         if externally_owned_sections else frozenset()
  152|     )
  153|     if missing_scalar or missing_nonscalar or missing_external:
  154|         parts = []
  155|         if missing_scalar:
  156|             parts.append(
  157|                 f"{len(missing_scalar)} field(s) undeclared in crt_engine/params "
  158|                 f"(would silently use the CRTConfig code default): {sorted(missing_scalar)}"
  159|             )
  160|         if missing_nonscalar:
  161|             parts.append(
  162|                 f"{len(missing_nonscalar)} coercion-sensitive field(s) not declared via "
  163|                 f"crt_engine specifically: {sorted(missing_nonscalar)}"
  164|             )
  165|         if missing_external:
  166|             parts.append(
  167|                 f"{len(missing_external)} externally-owned field(s) not declared in their real "
  168|                 f"section: {sorted(missing_external)}"
  169|             )
  170|         raise ValueError(
  171|             f"CRTConfig completeness check failed{f' ({context})' if context else ''}: "
  172|             + "; ".join(parts)
  173|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_config_completeness:missing_scalar_fields  src/config_layer/crt_config_completeness.py:112  `def missing_scalar_fields(crt_engine: dict, params: dict) -> FrozenSet[str]:`  - Scalar-required fields declared in NEITHER `crt_engine` nor `params` -- these silently
- config_layer.crt_config_completeness:missing_nonscalar_fields  src/config_layer/crt_config_completeness.py:119  `def missing_nonscalar_fields(crt_engine: dict) -> FrozenSet[str]:`  - The 5 coercion-sensitive fields not declared via `crt_engine` -- declaring them via
- config_layer.crt_config_completeness:missing_externally_owned_fields  src/config_layer/crt_config_completeness.py:126  `def missing_externally_owned_fields(*sections: dict) -> FrozenSet[str]:`  - The externally-owned fields (currently just `allowed_sessions`) not declared in ANY of the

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


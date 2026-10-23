
============================== PACKET C-0131 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0131 (tier C) - root msip.disagreement:DisagreementRecord.to_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DisagreementRecord.to_dict -> emit_disagreement_jsonl [i]
- Called from: scripts.analysis.run_msip_shadow:main

CODE (only these functions are under review; STUBS are context only)
### msip.disagreement:DisagreementRecord.to_dict  (src/msip/disagreement.py:32-40)
   32|     def to_dict(self) -> dict[str, Any]:
   33|         return {
   34|             "class": self.class_id,
   35|             "symbol": self.symbol,
   36|             "timeframe": self.timeframe,
   37|             "bar_timestamp": self.bar_timestamp,
   38|             "bar_index": self.bar_index,
   39|             "detail": dict(self.detail),
   40|         }

### msip.disagreement:emit_disagreement_jsonl  (src/msip/disagreement.py:119-126)
  119| def emit_disagreement_jsonl(path: Path, records: list[DisagreementRecord]) -> None:
  120|     path = Path(path)
  121|     path.parent.mkdir(parents=True, exist_ok=True)
  122|     with path.open("a", encoding="utf-8", newline="\n") as fh:
  123|         for rec in records:
  124|             fh.write(
  125|                 json.dumps(rec.to_dict(), sort_keys=True, separators=(",", ":")) + "\n"
  126|             )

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


============================== PACKET C-0132 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0132 (tier C) - root msip.disagreement:classify_disagreements
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_disagreements -> MarketStateVector.has_how_labels [i]
- Called from: scripts.analysis.run_msip_shadow:main

CODE (only these functions are under review; STUBS are context only)
### msip.disagreement:classify_disagreements  (src/msip/disagreement.py:43-116)
   43| def classify_disagreements(
   44|     vector: MarketStateVector,
   45|     *,
   46|     crt_used_local_math: bool = False,
   47|     crt_state: str | None = None,
   48| ) -> list[DisagreementRecord]:
   49|     """Emit zero or more disagreement records for one bar (no CRT mutation)."""
   50|     out: list[DisagreementRecord] = []
   51|     dims = vector.dimensions
   52|     ts = vector.bar_timestamp
   53|     base = dict(
   54|         symbol=vector.symbol,
   55|         timeframe=vector.timeframe,
   56|         bar_timestamp=ts,
   57|         bar_index=vector.bar_index,
   58|     )
   59| 
   60|     # D-OBS-ABSENT: dimension null while CRT used related local math
   61|     if crt_used_local_math:
   62|         vol = dims.get("volatility_state") or {}
   63|         if vol.get("atr") is None:
   64|             out.append(
   65|                 DisagreementRecord(
   66|                     class_id="D-OBS-ABSENT",
   67|                     detail={"field": "atr", "reason": "null_while_crt_local_math"},
   68|                     **base,
   69|                 )
   70|             )
   71| 
   72|     # D-STRUCTURE-VS-SWEEP: pipeline liquidity_sweep present note vs lifecycle
   73|     structure = dims.get("structure_state") or {}
   74|     sweep = structure.get("liquidity_sweep")
   75|     if crt_state is not None and crt_state not in ("RANGE", None):
   76|         if sweep is None:
   77|             out.append(
   78|                 DisagreementRecord(
   79|                     class_id="D-STRUCTURE-VS-SWEEP",
   80|                     detail={
   81|                         "pipeline_liquidity_sweep": sweep,
   82|                         "crt_state": crt_state,
   83|                         "note": "join_only_not_identity",
   84|                     },
   85|                     **base,
   86|                 )
   87|             )
   88| 
   89|     # D-LIFECYCLE-ONLY: CRT private lifecycle with no continuous analogue
   90|     if crt_state in (
   91|         "SHADOW_PENDING",
   92|         "EXPANSION",
   93|         "RETEST",
   94|         "EXECUTION",
   95|         "RESOLUTION",
   96|         "EXPIRED",
   97|     ):
   98|         out.append(
   99|             DisagreementRecord(
  100|                 class_id="D-LIFECYCLE-ONLY",
  101|                 detail={"crt_state": crt_state, "expected": True},
  102|                 **base,
  103|             )
  104|         )
  105| 
  106|     # D-LABEL-POLICY: HOW labels present (informational — expected divergence class)
  107|     if vector.has_how_labels():
  108|         out.append(
  109|             DisagreementRecord(
  110|                 class_id="D-LABEL-POLICY",
  111|                 detail={"note": "how_labels_present_not_a_bug"},
  112|                 **base,
  113|             )
  114|         )
  115| 
  116|     return out

### msip.market_state_vector:MarketStateVector.has_how_labels  (src/msip/market_state_vector.py:176-181)
  176|     def has_how_labels(self) -> bool:
  177|         for payload in self.dimensions.values():
  178|             for k, v in payload.items():
  179|                 if k in HOW_LABEL_FIELDS and v is not None:
  180|                     return True
  181|         return False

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


============================== PACKET C-0133 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0133 (tier C) - root msip.interpretation_config:Disabled.__repr__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Disabled.__repr__ -> MsipShadowConfig.dimension_enabled [i] -> default_experimental_section [i]
- Called from: scripts.analysis.run_msip_shadow:main, scripts.research.run_h_msip_001:build_panel

CODE (only these functions are under review; STUBS are context only)
### msip.interpretation_config:default_experimental_section  (src/msip/interpretation_config.py:291-323)
  291| def default_experimental_section(
  292|     *,
  293|     config_id: str = "msip_shadow_experimental_v1",
  294|     with_how_labels: bool = False,
  295| ) -> dict[str, Any]:
  296|     """Build a minimal experimental msip_shadow section (not production CRT config)."""
  297|     dims: dict[str, Any] = {}
  298|     for name, sources in DEFAULT_DIMENSION_SOURCES.items():
  299|         entry: dict[str, Any] = {
  300|             "enabled": True,
  301|             "source_features": list(sources),
  302|         }
  303|         if with_how_labels and name in HOW_LABEL_SPEC and name != "structure_state":
  304|             # simple two-band on primary continuous twin
  305|             entry["label_bands"] = [
  306|                 {"label": "low", "lt": 0.5},
  307|                 {"label": "high"},
  308|             ]
  309|         dims[name] = entry
  310|     return {
  311|         "enabled": True,
  312|         "config_id": config_id,
  313|         "schema_version_required": SCHEMA_VERSION_PIN,
  314|         "dimensions": dims,
  315|         "comparison": {
  316|             "emit_disagreement_events": True,
  317|             "crt_phase_observation_enabled": True,
  318|         },
  319|         "output": {
  320|             "path_template": "results/msip_shadow/{run_id}/market_state.jsonl",
  321|             "include_provenance": True,
  322|         },
  323|     }
TRIVIAL (omitted, <= 4 lines): Disabled.__repr__, MsipShadowConfig.dimension_enabled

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


============================== PACKET C-0134 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0134 (tier C) - root msip.interpretation_config:load_msip_shadow_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_msip_shadow_config -> _require -> _parse_dimension -> _validate_label_bands -> config_section_sha256
- Called from: scripts.analysis.run_msip_shadow:main, scripts.research.run_h_msip_001:build_panel

CODE (only these functions are under review; STUBS are context only)
### msip.interpretation_config:load_msip_shadow_config  (src/msip/interpretation_config.py:229-288)
  229| def load_msip_shadow_config(prod_cfg: Mapping[str, Any]) -> MsipShadowConfig | Disabled:
  230|     """Load msip_shadow from a production-like config dict.
  231| 
  232|     Absent section → Disabled.
  233|     enabled false/missing → Disabled.
  234|     enabled true → fail-closed on required keys.
  235|     """
  236|     section = prod_cfg.get("msip_shadow")
  237|     if section is None:
  238|         return Disabled()
  239|     if not isinstance(section, dict):
  240|         raise TypeError("msip_shadow section must be an object")
  241|     if not bool(require(section, "enabled", section_name="msip", consumer="interpretation_config")):
  242|         return Disabled()
  243| 
  244|     config_id = str(_require(section, "config_id"))
  245|     schema_ver = str(_require(section, "schema_version_required"))
  246|     if schema_ver != SCHEMA_VERSION_PIN:
  247|         raise ValueError(
  248|             f"msip_shadow.schema_version_required={schema_ver!r} does not match "
  249|             f"pinned MARKET_STATE_VECTOR schema {SCHEMA_VERSION_PIN!r}"
  250|         )
  251|     dims_raw = _require(section, "dimensions")
  252|     if not isinstance(dims_raw, dict) or not dims_raw:
  253|         raise ValueError("msip_shadow.dimensions must be a non-empty object when enabled")
  254| 
  255|     dimensions: dict[str, DimensionHowConfig] = {}
  256|     for name, raw in dims_raw.items():
  257|         dimensions[str(name)] = _parse_dimension(str(name), raw)
  258| 
  259|     if not any(d.enabled for d in dimensions.values()):
  260|         raise ValueError("enabled:true requires at least one enabled dimension")
  261| 
  262|     comparison = require_section(section, "comparison", consumer="MsipShadowConfig")
  263|     output = require_section(section, "output", consumer="MsipShadowConfig")
  264| 
  265|     return MsipShadowConfig(
  266|         enabled=True,
  267|         config_id=config_id,
  268|         schema_version_required=schema_ver,
  269|         dimensions=dimensions,
  270|         emit_disagreement_events=bool(require(
  271|             comparison, "emit_disagreement_events",
  272|             section_name="msip_shadow.comparison", consumer="MsipShadowConfig",
  273|         )),
  274|         crt_phase_observation_enabled=bool(require(
  275|             comparison, "crt_phase_observation_enabled",
  276|             section_name="msip_shadow.comparison", consumer="MsipShadowConfig",
  277|         )),
  278|         output_path_template=str(require(
  279|             output, "path_template",
  280|             section_name="msip_shadow.output", consumer="MsipShadowConfig",
  281|         )),
  282|         include_provenance=bool(require(
  283|             output, "include_provenance",
  284|             section_name="msip_shadow.output", consumer="MsipShadowConfig",
  285|         )),
  286|         config_sha256=config_section_sha256(section),
  287|         raw_section=dict(section),
  288|     )

### msip.interpretation_config:_require  (src/msip/interpretation_config.py:145-151)
  145| def _require(cfg: Mapping[str, Any], key: str) -> Any:
  146|     if key not in cfg:
  147|         raise KeyError(
  148|             f"Required msip_shadow key '{key}' missing (fail-closed). "
  149|             "Add it to the msip_shadow section or set enabled:false."
  150|         )
  151|     return cfg[key]

### msip.interpretation_config:_parse_dimension  (src/msip/interpretation_config.py:182-221)
  182| def _parse_dimension(name: str, raw: Mapping[str, Any]) -> DimensionHowConfig:
  183|     if not isinstance(raw, dict):
  184|         raise TypeError(f"msip_shadow.dimensions.{name} must be an object")
  185|     enabled = bool(raw.get("enabled", True))
  186|     default_src = DEFAULT_DIMENSION_SOURCES.get(name, [])
  187|     src = raw.get("source_features", default_src)
  188|     if not isinstance(src, (list, tuple)):
  189|         raise TypeError(f"source_features for {name} must be a list")
  190|     sources = tuple(str(s) for s in src)
  191|     for s in sources:
  192|         if s in FORBIDDEN_CRT_LOCAL_SOURCE_NAMES:
  193|             raise ValueError(
  194|                 f"source_feature '{s}' is CRT-local and FORBIDDEN until parity audit "
  195|                 f"+ migration authority (dimension {name})"
  196|             )
  197|     bands_raw = raw.get("label_bands") or []
  198|     if not isinstance(bands_raw, list):
  199|         raise TypeError(f"label_bands for {name} must be a list")
  200|     # Overrides may only carry label_bands / enables — never re-encode WHAT
  201|     inst = raw.get("instrument_overrides") or {}
  202|     tf = raw.get("timeframe_overrides") or {}
  203|     if not isinstance(inst, dict) or not isinstance(tf, dict):
  204|         raise TypeError(f"overrides for {name} must be objects")
  205|     for omap_name, omap in (("instrument_overrides", inst), ("timeframe_overrides", tf)):
  206|         for k, v in omap.items():
  207|             if not isinstance(v, dict):
  208|                 raise TypeError(f"{omap_name}.{k} must be object")
  209|             illegal = set(v.keys()) - {"label_bands", "enabled"}
  210|             if illegal:
  211|                 raise ValueError(
  212|                     f"{omap_name}.{k} may only set label_bands/enabled (HOW); "
  213|                     f"illegal keys: {sorted(illegal)}"
  214|                 )
  215|     return DimensionHowConfig(
  216|         enabled=enabled,
  217|         source_features=sources,
  218|         label_bands=_validate_label_bands(list(bands_raw), name),
  219|         instrument_overrides=dict(inst),
  220|         timeframe_overrides=dict(tf),
  221|     )

### msip.interpretation_config:_validate_label_bands  (src/msip/interpretation_config.py:154-179)
  154| def _validate_label_bands(bands: list[Any], dim_name: str) -> tuple[dict[str, Any], ...]:
  155|     if not bands:
  156|         return ()
  157|     out: list[dict[str, Any]] = []
  158|     prev_lt: float | None = None
  159|     for i, band in enumerate(bands):
  160|         if not isinstance(band, dict) or "label" not in band:
  161|             raise ValueError(
  162|                 f"msip_shadow.dimensions.{dim_name}.label_bands[{i}] "
  163|                 "must be object with 'label'"
  164|             )
  165|         lt = band.get("lt", band.get("max"))
  166|         if lt is not None:
  167|             lt_f = float(lt)
  168|             if prev_lt is not None and lt_f < prev_lt:
  169|                 raise ValueError(
  170|                     f"msip_shadow.dimensions.{dim_name}.label_bands must be monotonic "
  171|                     f"(lt non-decreasing); got {lt_f} after {prev_lt}"
  172|                 )
  173|             if not (lt_f == lt_f):  # NaN
  174|                 raise ValueError(f"label_bands lt must be finite for {dim_name}")
  175|             prev_lt = lt_f
  176|             out.append({"label": str(band["label"]), "lt": lt_f})
  177|         else:
  178|             out.append({"label": str(band["label"]), "lt": None})
  179|     return tuple(out)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
TRIVIAL (omitted, <= 4 lines): config_section_sha256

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


============================== PACKET C-0135 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0135 (tier C) - root msip.isolation:scan_shadow_emit_modules
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): scan_shadow_emit_modules -> forbidden_calls_in_source
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### msip.isolation:scan_shadow_emit_modules  (src/msip/isolation.py:72-85)
   72| def scan_shadow_emit_modules(paths: Iterable[Path] | None = None) -> dict[str, list[str]]:
   73|     """Scan shadow package .py files for forbidden mutation calls."""
   74|     root = SHADOW_PACKAGE_ROOT
   75|     if paths is None:
   76|         paths = sorted(root.glob("*.py"))
   77|     findings: dict[str, list[str]] = {}
   78|     for path in paths:
   79|         if path.name == "isolation.py":
   80|             continue  # policy definitions only
   81|         text = path.read_text(encoding="utf-8")
   82|         hits = forbidden_calls_in_source(text)
   83|         if hits:
   84|             findings[str(path)] = hits
   85|     return findings

### msip.isolation:forbidden_calls_in_source  (src/msip/isolation.py:53-69)
   53| def forbidden_calls_in_source(source: str) -> list[str]:
   54|     """Return forbidden call-name substrings present in *source* text."""
   55|     hits: list[str] = []
   56|     for name in FORBIDDEN_CALL_NAMES:
   57|         # Match method-style calls: .try_sweep( or try_sweep(
   58|         if f".{name}(" in source or f"{name}(" in source:
   59|             # Allow comments mentioning the name
   60|             for line in source.splitlines():
   61|                 stripped = line.strip()
   62|                 if stripped.startswith("#"):
   63|                     continue
   64|                 if f".{name}(" in line or (
   65|                     f"{name}(" in line and f"def {name}" not in line
   66|                 ):
   67|                     hits.append(name)
   68|                     break
   69|     return sorted(set(hits))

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


============================== PACKET C-0136 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0136 (tier C) - root msip.market_state_vector:CrtPhaseObservation.to_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CrtPhaseObservation.to_dict -> MarketStateVector.__post_init__ [i] -> MarketStateVector.to_dict [i] -> _jsonable -> validate_field_authorities [i]
- Called from: msip.shadow_emitter:build_market_state

CODE (only these functions are under review; STUBS are context only)
### msip.market_state_vector:CrtPhaseObservation.to_dict  (src/msip/market_state_vector.py:84-89)
   84|     def to_dict(self) -> dict[str, Any]:
   85|         return {
   86|             "crt_state": self.crt_state,
   87|             "observed": self.observed,
   88|             "bar_index": self.bar_index,
   89|         }

### msip.market_state_vector:MarketStateVector.__post_init__  (src/msip/market_state_vector.py:139-152)
  139|     def __post_init__(self) -> None:
  140|         # Enforce hard flags even if caller passes wrong values
  141|         self.shadow_flags = {
  142|             "affects_crt": False,
  143|             "affects_execution": False,
  144|             "affects_events": False,
  145|         }
  146|         if self.schema_version != SCHEMA_VERSION:
  147|             raise ValueError(
  148|                 f"schema_version {self.schema_version!r} != pin {SCHEMA_VERSION!r}"
  149|             )
  150|         for flag in ("affects_crt", "affects_execution", "affects_events"):
  151|             if self.shadow_flags.get(flag) is not False:
  152|                 raise ValueError(f"shadow_flags.{flag} MUST_BE_FALSE")

### msip.market_state_vector:MarketStateVector.to_dict  (src/msip/market_state_vector.py:154-174)
  154|     def to_dict(self) -> dict[str, Any]:
  155|         dims_out: dict[str, Any] = {}
  156|         for dname, payload in self.dimensions.items():
  157|             dims_out[dname] = {
  158|                 k: _jsonable(v) for k, v in sorted(payload.items(), key=lambda x: x[0])
  159|             }
  160|         return {
  161|             "schema_version": self.schema_version,
  162|             "symbol": self.symbol,
  163|             "timeframe": self.timeframe,
  164|             "bar_timestamp": str(self.bar_timestamp),
  165|             "bar_index": self.bar_index,
  166|             "status": self.status,
  167|             "dimensions": dict(sorted(dims_out.items(), key=lambda x: x[0])),
  168|             "provenance": self.provenance,
  169|             "shadow_flags": {
  170|                 "affects_crt": False,
  171|                 "affects_execution": False,
  172|                 "affects_events": False,
  173|             },
  174|         }

### msip.market_state_vector:_jsonable  (src/msip/market_state_vector.py:92-113)
   92| def _jsonable(value: Any) -> Any:
   93|     if value is None:
   94|         return None
   95|     if isinstance(value, bool):
   96|         return value
   97|     if isinstance(value, int) and not isinstance(value, bool):
   98|         return int(value)
   99|     if isinstance(value, float):
  100|         if math.isnan(value) or math.isinf(value):
  101|             return None
  102|         return float(value)
  103|     if isinstance(value, str):
  104|         return value
  105|     # numpy scalars
  106|     try:
  107|         import numpy as np
  108| 
  109|         if isinstance(value, np.generic):
  110|             return _jsonable(value.item())
  111|     except Exception:
  112|         pass
  113|     return value

### msip.market_state_vector:validate_field_authorities  (src/msip/market_state_vector.py:184-195)
  184| def validate_field_authorities(dimensions: Mapping[str, Mapping[str, Any]]) -> list[str]:
  185|     """Return list of unknown field names (non-blocking warnings for extra keys)."""
  186|     unknown: list[str] = []
  187|     for dname, payload in dimensions.items():
  188|         known = FIELD_AUTHORITY.get(dname)
  189|         if known is None:
  190|             unknown.append(f"unknown_dimension:{dname}")
  191|             continue
  192|         for key in payload:
  193|             if key not in known and key not in ("confidence",):
  194|                 unknown.append(f"{dname}.{key}")
  195|     return unknown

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


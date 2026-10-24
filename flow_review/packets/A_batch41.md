
============================== PACKET A-0048 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0048 (tier A) - root config_layer.model_resolver:resolve_version
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): resolve_version -> _load_identity_doc -> _identity_execution_block -> _identity_selected_version -> _identity_selection_block
- Called from: config_layer.model_resolver:_identity_feature_schema_dim, config_layer.model_resolver:resolve_model, config_layer.production_bundle:load_production_bundle

CODE (only these functions are under review; STUBS are context only)
### config_layer.model_resolver:resolve_version  (src/config_layer/model_resolver.py:521-590)
  521| def resolve_version(
  522|     family: str,
  523|     version: str,
  524|     *,
  525|     instrument: Optional[str] = None,
  526|     repo_root: Path | None = None,
  527| ) -> ResolvedModel:
  528|     """Resolve an EXPLICIT version — including non-selected ones — for standalone scoring.
  529| 
  530|     Unlike `resolve_model` this does not consult `active_models.yaml` to CHOOSE anything;
  531|     identity parity is computed as an observation (`identity_parity` is True only when
  532|     the requested version happens to be the identity-selected one).
  533|     """
  534|     root = (repo_root or _REPO_ROOT).resolve()
  535|     fam = family.strip().lower()
  536|     if fam not in _REGISTRY_PATH:
  537|         raise ModelResolveError(
  538|             f"unknown model family {family!r}; expected one of {sorted(_REGISTRY_PATH)}"
  539|         )
  540| 
  541|     reg_path = _norm(_REGISTRY_PATH[fam], repo_root=root)
  542|     assert reg_path is not None
  543|     reg = _load_json(reg_path)
  544| 
  545|     reg_key = None
  546|     for key, entry in reg.items():
  547|         if _is_model_entry(key, entry) and str(entry.get("version") or key) == str(version):
  548|             reg_key = key
  549|             break
  550|     if reg_key is None:
  551|         raise ModelResolveError(
  552|             f"version {version!r} not found in {fam} registry {reg_path}; "
  553|             f"known: {[r.version for r in enumerate_versions(fam, repo_root=root)]}"
  554|         )
  555| 
  556|     entry = reg[reg_key]
  557|     artifact = _artifact_from_entry(reg, reg_key, repo_root=root)
  558| 
  559|     ident: dict = {}
  560|     try:
  561|         doc = _load_identity_doc(root)
  562|         blk = doc.get(_IDENTITY_YAML_KEY[fam]) or {}
  563|         if isinstance(blk, dict):
  564|             ident = blk.get("identity") or {}
  565|     except ModelResolveError:
  566|         ident = {}   # identity is observational here — never fatal
  567| 
  568|     ex = _identity_execution_block(ident) if ident else {}
  569|     id_ver = _identity_selected_version(ident, instrument=instrument) if ident else None
  570| 
  571|     return ResolvedModel(
  572|         family=fam,
  573|         version=str(version),
  574|         registry_path=reg_path,
  575|         artifact_path=artifact,
  576|         instrument=instrument or entry.get("instrument"),
  577|         spine_wired=bool(ex.get("runtime_enabled", ex.get("wired", False))),
  578|         uses_trained_checkpoint=bool(ex.get("uses_trained_checkpoint", False)),
  579|         feature_schema_dim=_declared_feature_dim(entry),
  580|         identity_parity=(id_ver is not None and str(id_ver) == str(version)),
  581|         how_path=None,
  582|         meta={
  583|             "registry_relative": str(_REGISTRY_PATH[fam]).replace("\\", "/"),
  584|             "yaml_key": _IDENTITY_YAML_KEY[fam],
  585|             "identity_present": bool(ident),
  586|             "registry_key": str(reg_key),
  587|             "explicit_version": True,
  588|             "authority": "NONE",
  589|         },
  590|     )

### config_layer.model_resolver:_load_identity_doc  (src/config_layer/model_resolver.py:102-111)
  102| def _load_identity_doc(repo_root: Path) -> dict:
  103|     path = repo_root / "active_models.yaml"
  104|     if not path.exists():
  105|         return {}
  106|     try:
  107|         import yaml  # local — tests already depend on PyYAML via active_models
  108|     except ImportError as exc:
  109|         raise ModelResolveError("PyYAML required to load active_models.yaml identity") from exc
  110|     doc = yaml.safe_load(path.read_text(encoding="utf-8"))
  111|     return doc if isinstance(doc, dict) else {}

### config_layer.model_resolver:_identity_execution_block  (src/config_layer/model_resolver.py:163-175)
  163| def _identity_execution_block(ident: dict) -> dict:
  164|     """v2.3 ``execution`` with v2.2 ``spine_binding`` fallback."""
  165|     ex = ident.get("execution")
  166|     if isinstance(ex, dict):
  167|         return ex
  168|     sb = ident.get("spine_binding")
  169|     if isinstance(sb, dict):
  170|         # map wired → runtime_enabled
  171|         out = dict(sb)
  172|         if "runtime_enabled" not in out and "wired" in out:
  173|             out["runtime_enabled"] = bool(out["wired"])
  174|         return out
  175|     return {}

### config_layer.model_resolver:_identity_selected_version  (src/config_layer/model_resolver.py:178-223)
  178| def _identity_selected_version(ident: dict, *, instrument: Optional[str]) -> Optional[str]:
  179|     """
  180|     Read selected version from identity (v2.3 selection / v2.2 active).
  181| 
  182|     Shapes:
  183|       selection: {version: "x", ...}
  184|       selection: {by_instrument: {ETHUSDT: {version: ...}}}
  185|       selection: {version: null}  → None
  186|       legacy active: same shapes or bare per-instrument map
  187|     """
  188|     sel = _identity_selection_block(ident)
  189|     if sel is None:
  190|         return None
  191|     if isinstance(sel, str):
  192|         return sel
  193|     if not isinstance(sel, dict):
  194|         return None
  195|     # explicit null version
  196|     if "version" in sel and sel["version"] is None and "by_instrument" not in sel:
  197|         return None
  198|     if "version" in sel and sel["version"] is not None:
  199|         return str(sel["version"])
  200|     by_inst = sel.get("by_instrument")
  201|     if isinstance(by_inst, dict):
  202|         if instrument and instrument in by_inst:
  203|             entry = by_inst[instrument]
  204|             if isinstance(entry, dict):
  205|                 v = entry.get("version")
  206|                 return str(v) if v is not None else None
  207|             return str(entry) if entry is not None else None
  208|         for _k, entry in sorted(by_inst.items()):
  209|             if isinstance(entry, dict) and entry.get("version"):
  210|                 return str(entry["version"])
  211|         return None
  212|     # v2.2 bare per-instrument map under active (keys look like instruments)
  213|     if "version" not in sel and all(isinstance(v, (dict, str)) for v in sel.values()):
  214|         if instrument and instrument in sel:
  215|             entry = sel[instrument]
  216|             if isinstance(entry, dict):
  217|                 v = entry.get("version")
  218|                 return str(v) if v is not None else None
  219|             return str(entry)
  220|         for _k, entry in sorted(sel.items()):
  221|             if isinstance(entry, dict) and entry.get("version"):
  222|                 return str(entry["version"])
  223|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.model_resolver:_norm  src/config_layer/model_resolver.py:81  `def _norm(p: Path | str | None, *, repo_root: Path) -> Optional[Path]:`
- config_layer.model_resolver:_load_json  src/config_layer/model_resolver.py:92  `def _load_json(path: Path) -> dict:`
- config_layer.model_resolver:_is_model_entry  src/config_layer/model_resolver.py:419  `def _is_model_entry(key: str, entry: Any) -> bool:`
- config_layer.model_resolver:enumerate_versions  src/config_layer/model_resolver.py:461  `def enumerate_versions(`  - All versions in a family's registry, sorted by version (deterministic).
- config_layer.model_resolver:_artifact_from_entry  src/config_layer/model_resolver.py:146  `def _artifact_from_entry(reg: dict, version: str, *, repo_root: Path) -> Optional[Path]:`
- config_layer.model_resolver:_declared_feature_dim  src/config_layer/model_resolver.py:427  `def _declared_feature_dim(entry: Mapping[str, Any]) -> Optional[int]:`  - Feature width the artifact was TRAINED against, however the family declares it.
TRIVIAL (omitted, <= 4 lines): _identity_selection_block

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


============================== PACKET A-0049 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0049 (tier A) - root config_layer.parent_crt:ParentCRTTrack.state
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCRTTrack.state -> ParentCRTTrack.range [i] -> ParentCRTTrack.sweep [i] -> ParentCRTTrack.bias [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### config_layer.parent_crt:ParentCRTTrack.bias  (src/config_layer/parent_crt.py:102-110)
  102|     def bias(self) -> Direction:
  103|         """The parent-CRT's directional bias for the M15 bridge (`process_candle`'s
  104|         `parent_state` keyword). NONE unless DISTRIBUTION_C3 has actually been reached — a
  105|         MANIPULATION_C2 sweep alone does not set a bias. A swept range is not a confirmed
  106|         narrative until the impulse away from it has also confirmed (F-074 at parent scale).
  107|         Distinct from Stage-3 ObjectiveStatus (htf_state.py)."""
  108|         if self._state == CRTState.DISTRIBUTION_C3 and self._sweep is not None:
  109|             return self._sweep.direction
  110|         return Direction.NONE
TRIVIAL (omitted, <= 4 lines): ParentCRTTrack.state, ParentCRTTrack.range, ParentCRTTrack.sweep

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


============================== PACKET A-0050 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0050 (tier A) - root config_layer.production_bundle:BundleMember.executes_checkpoint
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BundleMember.executes_checkpoint -> ProductionBundle.selected_version [i] -> ProductionBundle.executes [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.production_bundle:BundleMember.executes_checkpoint  (src/config_layer/production_bundle.py:107-118)
  107|     def executes_checkpoint(self) -> bool:
  108|         """True only when a selected checkpoint demonstrably reaches decisions.
  109| 
  110|         CONSERVATIVE ON CONFLICT: when the derived status disagrees with the declared
  111|         identity status the answer is unknown, so this returns False rather than
  112|         asserting execution we cannot confirm. Gaussian is the live example — the
  113|         registry has a selected artifact that loads successfully, but none of its
  114|         entries carry mu/sigma, so no learned parameter reaches the score (F-060).
  115|         A registry+config derivation cannot observe that; identity encodes it. Per
  116|         CLAUDE.md §6.2 rule 3 the conflict is surfaced, not silently resolved.
  117|         """
  118|         return self.execution_status == STATUS_SELECTED_AND_ENABLED and not self.contested
TRIVIAL (omitted, <= 4 lines): ProductionBundle.selected_version, ProductionBundle.executes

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


============================== PACKET A-0052 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0052 (tier A) - root config_layer.config_builder:ConfigBuilder.validate_divergence
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _require_crt_complete -> missing_scalar_fields -> scalar_required_fields -> all_crtconfig_fields -> missing_nonscalar_fields -> missing_externally_owned_fields -> _coerce_crt_engine [i] -> resolve_breakout_disp_threshold [i]
- Called from: config_layer.crt_config_completeness:require_complete, config_layer.execution_planner:planner_config_from_production, config_layer.production_config:load_prod_config_from_registry, config_layer.production_config:resolve_instrument_overrides, features.registry:validate_crt_threshold_refs
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess

CODE (only these functions are under review; STUBS are context only)
### config_layer.production_config:_require_crt_complete  (src/config_layer/production_config.py:316-334)
  316| def _require_crt_complete(crt_engine: dict, params: dict, engine_runner: dict, *,
  317|                           consumer: str, version: str, source: str) -> None:
  318|     """Raise ConfigKeyMissingError naming every CRTConfig field not declared in its owning
  319|     section (crt_engine / params / engine_runner). Reuses crt_config_completeness."""
  320|     from config_layer.crt_config_completeness import (
  321|         missing_externally_owned_fields,
  322|         missing_nonscalar_fields,
  323|         missing_scalar_fields,
  324|     )
  325| 
  326|     missing = sorted(
  327|         {f"crt_engine|params:{k}" for k in missing_scalar_fields(crt_engine, params)}
  328|         | {f"crt_engine:{k}" for k in missing_nonscalar_fields(crt_engine)}
  329|         | {f"engine_runner:{k}" for k in missing_externally_owned_fields(engine_runner)}
  330|     )
  331|     if missing:
  332|         raise ConfigKeyMissingError(
  333|             missing, section="CRTConfig", consumer=consumer, version=version, source=source,
  334|         )

### config_layer.crt_config_completeness:scalar_required_fields  (src/config_layer/crt_config_completeness.py:99-109)
   99| def scalar_required_fields() -> FrozenSet[str]:
  100|     """Fields that MUST be explicitly declared (in `crt_engine` or `params`) under this phase's
  101|     completeness rule -- every CRTConfig field except the 5 in
  102|     NONSCALAR_UNCOERCED_IN_PARAMS_FIELDS (must stay in `crt_engine` specifically, checked by
  103|     `missing_nonscalar_fields`) and the 1 in EXTERNALLY_OWNED_FIELDS (declared in a different
  104|     section entirely, checked by `missing_externally_owned_fields`) -- 53 - 5 - 1 = 47."""
  105|     return (
  106|         all_crtconfig_fields()
  107|         - NONSCALAR_UNCOERCED_IN_PARAMS_FIELDS
  108|         - frozenset(EXTERNALLY_OWNED_FIELDS)
  109|     )

### config_layer.crt_config_completeness:missing_externally_owned_fields  (src/config_layer/crt_config_completeness.py:126-135)
  126| def missing_externally_owned_fields(*sections: dict) -> FrozenSet[str]:
  127|     """The externally-owned fields (currently just `allowed_sessions`) not declared in ANY of the
  128|     given sections. Caller passes whichever real owning section(s) apply -- e.g.
  129|     `missing_externally_owned_fields(cfg.get("engine_runner", {}))`. Distinct from
  130|     `missing_scalar_fields`: checking crt_engine/params for these fields would always report them
  131|     missing even when correctly configured, since that is not where they live."""
  132|     declared: set[str] = set()
  133|     for section in sections:
  134|         declared |= set(section)
  135|     return frozenset(EXTERNALLY_OWNED_FIELDS) - declared

### config_layer.production_config:_coerce_crt_engine  (src/config_layer/production_config.py:461-487)
  461| def _coerce_crt_engine(raw: dict) -> dict:
  462|     """
  463|     Coerce JSON-native types in the crt_engine section to the types expected
  464|     by CRTConfig fields (tuples, datetime.time objects, etc.).
  465|     """
  466|     result = dict(raw)
  467| 
  468|     # conf_weights: JSON list → tuple (CRTConfig expects tuple)
  469|     if "conf_weights" in result and isinstance(result["conf_weights"], list):
  470|         result["conf_weights"] = tuple(result["conf_weights"])
  471| 
  472|     # sizing_bands: JSON list-of-lists → list[tuple]
  473|     if "sizing_bands" in result and isinstance(result["sizing_bands"], list):
  474|         result["sizing_bands"] = [
  475|             tuple(band) for band in result["sizing_bands"]
  476|         ]
  477| 
  478|     # session_windows: JSON {"NAME": ["HH:MM", "HH:MM"]} → {name: (time, time)}
  479|     if "session_windows" in result and isinstance(result["session_windows"], dict):
  480|         parsed = {}
  481|         for name, bounds in result["session_windows"].items():
  482|             h0, m0 = map(int, bounds[0].split(":"))
  483|             h1, m1 = map(int, bounds[1].split(":"))
  484|             parsed[name] = (dt_time(h0, m0), dt_time(h1, m1))
  485|         result["session_windows"] = parsed
  486| 
  487|     return result

### config_layer.production_config:resolve_breakout_disp_threshold  (src/config_layer/production_config.py:192-225)
  192| def resolve_breakout_disp_threshold(
  193|     crt_engine_cfg: Optional[dict], instrument: str, params: Optional[dict] = None
  194| ) -> float:
  195|     """
  196|     Resolve the per-symbol BREAKOUT displacement threshold.
  197| 
  198|     A per-instrument entry in `crt_engine.breakout_disp_threshold_overrides`
  199|     (case-insensitive) wins over the global `crt_engine.breakout_disp_threshold`.
  200|     Shared by the CRT engine and ExecutionPlanner so backtest and live can never
  201|     diverge on intent classification.
  202| 
  203|     EPIC-84 (no defaults; user decision O1 2026-09-28): BOTH keys are REQUIRED in crt_engine:
  204|     `breakout_disp_threshold_overrides` (a mapping, `{}` = no symbol differs) and the global
  205|     `breakout_disp_threshold`. Missing -> ConfigKeyMissingError (it used to return None so each
  206|     caller picked its own 1.5). The global value follows the loader's precedence: a `params`
  207|     entry wins over `crt_engine`. The loader writes this result into CRTConfig, so the CRT
  208|     engine and the ExecutionPlanner use the identical per-symbol value.
  209|     """
  210|     from config_layer.strict_config import ConfigKeyMissingError, require
  211| 
  212|     consumer = "resolve_breakout_disp_threshold"
  213|     if not isinstance(crt_engine_cfg, dict):
  214|         raise ConfigKeyMissingError(["<section>"], section="crt_engine", consumer=consumer)
  215|     overrides = require(crt_engine_cfg, "breakout_disp_threshold_overrides",
  216|                         section_name="crt_engine", consumer=consumer)
  217|     if not isinstance(overrides, dict):
  218|         raise TypeError("crt_engine.breakout_disp_threshold_overrides must be a mapping")
  219|     lut = {str(k).upper(): v for k, v in overrides.items()}
  220|     if str(instrument).upper() in lut:
  221|         return float(lut[str(instrument).upper()])
  222|     if isinstance(params, dict) and "breakout_disp_threshold" in params:
  223|         return float(params["breakout_disp_threshold"])
  224|     return float(require(crt_engine_cfg, "breakout_disp_threshold", section_name="crt_engine",
  225|                          consumer=consumer))
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): missing_scalar_fields, all_crtconfig_fields, missing_nonscalar_fields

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


============================== PACKET A-0055 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0055 (tier A) - root config_layer.crt_constructor:CRTConstructor.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_retest_geometry -> StateMachine._commit_retest [i] -> TelemetryCollector.on_expansion_retrace_check [i]
- Called from: config_layer.crt_engine_v2:CRTEngine._found_retest_from_resolver, config_layer.crt_engine_v2:StateMachine.try_expansion_to_retest, features.crt_state_resolver:CRTStateResolver._retest_entry_allowed
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.retest_geometry:evaluate_retest_geometry  (src/config_layer/retest_geometry.py:49-96)
   49| def evaluate_retest_geometry(
   50|     *,
   51|     is_long: bool,
   52|     close: float,
   53|     h_ref: float,
   54|     l_ref: float,
   55|     atr: float,
   56|     displacement_range: Optional[float],
   57|     displacement_atr: float,
   58|     retest_depth_max: float,
   59|     retest_atr_depth_fraction: float,
   60|     retest_min_depth_atr_fraction: float,
   61|     max_displacement_strength: float,
   62| ) -> RetestGeometry:
   63|     """Evaluate the EXPANSION->RETEST geometry. Checks run in the engine's order.
   64| 
   65|     ``atr`` drives the depth band; ``displacement_atr`` drives the FM-028 ratio. The engine passes
   66|     ``state.atr_abs`` for both (its only call site passes ``self.state.atr_abs`` as ``atr``), kept
   67|     as two arguments so the extraction cannot change which value feeds which check.
   68|     """
   69|     static_ceiling = retest_depth_max * (h_ref - l_ref)
   70|     atr_ceiling = retest_atr_depth_fraction * atr if atr > 0 else static_ceiling
   71|     adaptive_ceiling = max(static_ceiling, atr_ceiling)
   72|     depth_abs = (close - l_ref) if is_long else (h_ref - close)
   73|     min_depth = retest_min_depth_atr_fraction * atr if atr > 0 else 0.0
   74| 
   75|     ratio: Optional[float] = None
   76|     if displacement_range is not None and displacement_atr > 0:
   77|         ratio = _FM028(displacement_range, displacement_atr)
   78| 
   79|     if depth_abs < min_depth:
   80|         reason: Optional[str] = FAIL_DEPTH_BELOW_MIN
   81|     elif depth_abs > adaptive_ceiling:
   82|         reason = FAIL_DEPTH_ABOVE_CEILING
   83|     elif ratio is not None and ratio > max_displacement_strength:
   84|         reason = FAIL_OVEREXTENDED_DISPLACEMENT
   85|     else:
   86|         reason = None
   87| 
   88|     return RetestGeometry(
   89|         depth_abs=depth_abs,
   90|         min_depth=min_depth,
   91|         static_ceiling=static_ceiling,
   92|         atr_ceiling=atr_ceiling,
   93|         adaptive_ceiling=adaptive_ceiling,
   94|         displacement_atr_ratio=ratio,
   95|         failure_reason=reason,
   96|     )

### config_layer.crt_engine_v2:StateMachine._commit_retest  (src/config_layer/crt_engine_v2.py:1886-2003)
 1886|     def _commit_retest(
 1887|         self, state: EngineState, candle: Candle,
 1888|         ev_logger: Optional[EventLogger], *, reason: str, guard_operands: list,
 1889|     ) -> bool:
 1890|         """Commit a confirmed RETEST: inputs check, retest candle, cached_features, transition.
 1891| 
 1892|         Extracted verbatim from try_expansion_to_retest (STORY-83.11b). The engine path's
 1893|         behaviour is unchanged; the resolver-founding path calls it after installing the four
 1894|         handed-over objects.
 1895|         """
 1896|         _loc = "crt_engine_v2.StateMachine.try_expansion_to_retest"
 1897|         # ── [CACHE] Features at RETEST confirmation (CH-002 / F-050).
 1898|         # Canonical identities:
 1899|         #   displacement_retrace   FM-027 — cross-candle retrace (NOT pipeline FM-021 retest_depth)
 1900|         #   displacement_atr_ratio FM-028 — range/ATR multiple  (NOT pipeline FM-020 disp_strength)
 1901|         # Math owned by derived_math; emission keys match Formula Registry.
 1902|         disp = state.displacement_candle
 1903|         _atr = state.atr_abs
 1904|         # EPIC-84 (no fallbacks): the cache used to start as a zero-filled 3-key dict and stay
 1905|         # that way when an input was missing. A RETEST without its displacement candle, a
 1906|         # positive ATR, a non-doji displacement body, an active range or a sweep event is an
 1907|         # inconsistent state: reject the retest (fail closed for this setup) instead of caching
 1908|         # fabricated zeros / "UNKNOWN" / False.
 1909|         _missing = [
 1910|             n for n, ok in (
 1911|                 ("displacement_candle", disp is not None),
 1912|                 ("atr_abs>0", _atr > 0),
 1913|                 ("displacement_body>0", disp is not None and abs(disp.close - disp.open) > 0),
 1914|                 ("active_range", state.active_range is not None),
 1915|                 ("sweep_event", state.sweep_event is not None),
 1916|             ) if not ok
 1917|         ]
 1918|         # [EPIC-84 A3b] the intent keys the engine cannot compute itself come from this bar's
 1919|         # canonical features; absent -> the retest is rejected (user rule D7).
 1920|         _bf = state.bar_features
 1921|         _bf_missing = (
 1922|             ["bar_features"] if _bf is None else
 1923|             [k for k in ("sweep_detected", "candles_since_sweep", "momentum_score") if k not in _bf]
 1924|         )
 1925|         if _bf_missing:
 1926|             self.log.warning(f"Retest REJECTED: bar features missing {_bf_missing}")
 1927|             self._trace_guard(
 1928|                 guard_id="G_EXP_RET_BAR_FEATURES",
 1929|                 guard_name="retest_bar_features_present",
 1930|                 source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1931|                 result=False, operator="ALL_PRESENT",
 1932|                 operands=[{"name": "missing", "runtime_value": _bf_missing,
 1933|                            "source_class": "FEATURE_VECTOR", "source_name": "bar_features"}],
 1934|                 short_circuit_status="FAIL_RETURN",
 1935|                 failure_reason="bar_features_missing",
 1936|             )
 1937|             return False
 1938|         if _missing:
 1939|             self.log.warning(f"Retest REJECTED: cache inputs missing {_missing}")
 1940|             self._trace_guard(
 1941|                 guard_id="G_EXP_RET_CACHE_INPUTS",
 1942|                 guard_name="retest_cache_inputs_present",
 1943|                 source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1944|                 result=False, operator="ALL_PRESENT",
 1945|                 operands=[{"name": "missing", "runtime_value": _missing,
 1946|                            "source_class": "STATE_MEMORY", "source_name": "EngineState"}],
 1947|                 short_circuit_status="FAIL_RETURN",
 1948|                 failure_reason="cache_inputs_missing",
 1949|             )
 1950|             return False
 1951|         state.retest_candle       = candle
 1952|         state.retest_candle_index = state.current_candle_index  # [PATCH 6]
 1953|         # Phase-2: FM-027/FM-028 via FORMULA_REGISTRY (identity-preserving).
 1954|         _retrace = _FM_CRT[self._retrace_fm](
 1955|             retest_close=float(candle.close),
 1956|             disp_open=float(disp.open),
 1957|             disp_close=float(disp.close),
 1958|         )
 1959|         _disp_atr = _FM_CRT["FM-028"](
 1960|             candle_range=float(disp.wick_size),  # wick_size property == candle_range (FM-002)
 1961|             atr=float(_atr),
 1962|         )
 1963|         # session + double_confirmed stamped for downstream risk tiers without live state
 1964|         state.cached_features = {
 1965|             "displacement_retrace":   _retrace,
 1966|             "body_ratio":             disp.body_ratio,
 1967|             "displacement_atr_ratio": _disp_atr,
 1968|             "retest_index":           state.current_candle_index,
 1969|             "session":                state.active_range.session,
 1970|             "double_sweep":           state.sweep_event.double_confirmed,
 1971|             # [EPIC-84 A3b] canonical bar features of the RETEST bar (slots 20 / 35 / 12)
 1972|             "sweep_detected":         bool(_bf["sweep_detected"]),
 1973|             "candles_since_sweep":    int(_bf["candles_since_sweep"]),
 1974|             "momentum_score":         float(_bf["momentum_score"]),
 1975|         }
 1976|         assert "displacement_atr_ratio" in state.cached_features, "Missing FM-028: displacement_atr_ratio"
 1977|         assert "displacement_retrace" in state.cached_features, "Missing FM-027: displacement_retrace"
 1978|         assert "body_ratio" in state.cached_features, "Missing canonical: body_ratio"
 1979|         # Soft schema probe is advisory-only (partial dict ≠ CANONICAL_FEATURES).
 1980|         try:
 1981|             _ = (
 1982|                 float(state.cached_features["body_ratio"]),
 1983|                 float(state.cached_features["displacement_retrace"]),
 1984|                 float(state.cached_features["displacement_atr_ratio"]),
 1985|             )
 1986|         except Exception as _schema_err:
 1987|             self.log.debug(f"[FSUL] cached feature check skipped: {_schema_err}")
 1988|         print(
 1989|                 f"[CRT DEBUG] disp_open={disp.open:.5f} "
 1990|                 f"disp_close={disp.close:.5f} "
 1991|                 f"retest={candle.close:.5f} "
 1992|                 f"r={_retrace:.3f}"
 1993|             )
 1994| 
 1995|         self._trace_guard(
 1996|             guard_id="G_EXP_RET_PASS",
 1997|             guard_name="expansion_to_retest_all_pass",
 1998|             source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1999|             result=True, operator="ALL_PRIOR_GUARDS_PASS",
 2000|             operands=guard_operands,
 2001|             thresholds=[], short_circuit_status="NONE", failure_reason=None,
 2002|         )
 2003|         return self._transition(state, CRTState.RETEST, reason, candle, ev_logger)

### config_layer.crt_engine_v2:TelemetryCollector.on_expansion_retrace_check  (src/config_layer/crt_engine_v2.py:469-483)
  469|     def on_expansion_retrace_check(
  470|         self, candle_index: int, depth_abs: float, ceiling: float,
  471|         candle_ts: Optional[datetime] = None,   # Phase 3b RC1 — update last-seen timestamp
  472|     ) -> None:
  473|         """Called once per candle in try_expansion_to_retest(), before filtering."""
  474|         if not self._expansion_active:
  475|             return
  476|         if depth_abs > self._expansion_max_depth:
  477|             self._expansion_max_depth      = depth_abs
  478|             self._expansion_ceiling_at_max = ceiling
  479|             self._expansion_time_to_max    = candle_index - self._expansion_start_idx
  480|         # Phase 3b RC1: keep last-seen position current so RUN_END flush uses real episode end
  481|         self._last_expansion_seen_idx = candle_index
  482|         if candle_ts is not None:
  483|             self._last_expansion_seen_ts = candle_ts
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:StateMachine._trace_guard  src/config_layer/crt_engine_v2.py:1064  `def _trace_guard(self, **kwargs) -> None:`  - Observation-only; never alters control flow. No-op when hooks inactive.
- config_layer.crt_engine_v2:StateMachine._transition  src/config_layer/crt_engine_v2.py:1075  `def _transition(`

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


============================== PACKET A-0056 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0056 (tier A) - root config_layer.rr.rr_dataset_builder:build_dataset
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _safe_float -> validate_dataset_integrity [i] -> save_dataset [i] -> load_dataset [i]
- Called from: config_layer.rr.rr_dataset_builder:build_dataset, config_layer.rr.rr_dataset_builder:extract_target, scripts.data.build_rr_dataset:_build_from_opportunities, scripts.data.build_rr_dataset:_register_dataset, scripts.data.build_rr_dataset:main
KNOWN (already recorded - do NOT re-report these):
- F-045: The RR-model economic kill-test is INDETERMINATE — apparent OOS discrimination is measured against F-022-contaminated labels

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_dataset_builder:_safe_float  (src/config_layer/rr/rr_dataset_builder.py:54-62)
   54| def _safe_float(v: Any) -> Optional[float]:
   55|     """Return float(v) if valid and finite, else None."""
   56|     try:
   57|         f = float(v)
   58|         if f != f or f in (float("inf"), float("-inf")):
   59|             return None
   60|         return f
   61|     except (TypeError, ValueError):
   62|         return None

### config_layer.rr.rr_dataset_builder:validate_dataset_integrity  (src/config_layer/rr/rr_dataset_builder.py:214-258)
  214| def validate_dataset_integrity(
  215|     X: List[List[float]],
  216|     y_rr: List[float],
  217|     y_win: Optional[List[int]] = None,
  218| ) -> None:
  219|     """
  220|     Hard validation: dataset must be non-degenerate.
  221| 
  222|     Raises:
  223|         ValueError: if dataset is empty, all-zero RR, or single-class labels.
  224|     """
  225|     if not X:
  226|         raise ValueError("validate_dataset_integrity: empty dataset — no samples provided")
  227| 
  228|     if not y_rr:
  229|         raise ValueError("validate_dataset_integrity: empty RR target list")
  230| 
  231|     if len(X) != len(y_rr):
  232|         raise ValueError(
  233|             f"validate_dataset_integrity: X length {len(X)} != y_rr length {len(y_rr)}"
  234|         )
  235| 
  236|     if all(r == 0.0 for r in y_rr):
  237|         raise ValueError(
  238|             "validate_dataset_integrity: DEGENERATE DATASET — all RR values are zero. "
  239|             "Check that trade dicts contain rr_achieved, pnl_rr_net, or entry/sl/tp fields."
  240|         )
  241| 
  242|     unique_rr = set(round(r, 8) for r in y_rr)
  243|     if len(unique_rr) < 2:
  244|         raise ValueError(
  245|             "validate_dataset_integrity: degenerate dataset — all RR values are identical."
  246|         )
  247| 
  248|     if y_win is not None:
  249|         if len(X) != len(y_win):
  250|             raise ValueError(
  251|                 f"validate_dataset_integrity: X length {len(X)} != y_win length {len(y_win)}"
  252|             )
  253|         unique_win = set(y_win)
  254|         if len(unique_win) < 2:
  255|             raise ValueError(
  256|                 "validate_dataset_integrity: degenerate win labels — both classes (0 and 1) "
  257|                 "are required. Check outcome/win fields or RR sign distribution."
  258|             )

### config_layer.rr.rr_dataset_builder:save_dataset  (src/config_layer/rr/rr_dataset_builder.py:330-349)
  330| def save_dataset(
  331|     X: List[List[float]],
  332|     y_rr: List[float],
  333|     y_win: List[int],
  334|     path: str = "models/rr_dataset.json",
  335| ) -> None:
  336|     """Persist dataset to JSON with schema metadata."""
  337|     os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
  338|     payload = {
  339|         "n_samples":      len(X),
  340|         "n_features":     N_FEATURES,
  341|         "feature_names":  FEATURE_NAMES,
  342|         "schema_hash":    SCHEMA_HASH,          # canonical schema fingerprint
  343|         "X":              X,
  344|         "y_rr":           y_rr,
  345|         "y_win":          y_win,
  346|     }
  347|     with open(path, "w", encoding="utf-8") as f:
  348|         json.dump(payload, f, separators=(",", ":"))
  349|     logger.info("save_dataset: wrote %d samples to %s", len(X), path)

### config_layer.rr.rr_dataset_builder:load_dataset  (src/config_layer/rr/rr_dataset_builder.py:352-394)
  352| def load_dataset(
  353|     path: str = "models/rr_dataset.json",
  354| ) -> Tuple[List[List[float]], List[float], List[int]]:
  355|     """
  356|     Load and validate a previously saved RR dataset.
  357| 
  358|     Raises:
  359|         FileNotFoundError: if path does not exist
  360|         ValueError: on schema mismatch or inconsistent lengths
  361|     """
  362|     if not os.path.exists(path):
  363|         raise FileNotFoundError(f"load_dataset: file not found: {path}")
  364| 
  365|     with open(path, "r", encoding="utf-8") as f:
  366|         payload = json.load(f)
  367| 
  368|     # Schema hash check (optional — older files may not have it)
  369|     stored_hash = payload.get("schema_hash")
  370|     if stored_hash is not None and stored_hash != SCHEMA_HASH:
  371|         raise ValueError(
  372|             f"RR dataset schema hash mismatch: "
  373|             f"expected {SCHEMA_HASH}, got {stored_hash}. "
  374|             "Dataset was built with a different canonical schema."
  375|         )
  376| 
  377|     X     = payload.get("X")     or []
  378|     y_rr  = payload.get("y_rr")  or []
  379|     y_win = payload.get("y_win") or []
  380| 
  381|     if len(X) != len(y_rr) or len(X) != len(y_win):
  382|         raise ValueError(
  383|             "load_dataset: inconsistent lengths between X, y_rr, and y_win."
  384|         )
  385| 
  386|     for i, vec in enumerate(X):
  387|         if not isinstance(vec, list) or len(vec) != N_FEATURES:
  388|             raise ValueError(
  389|                 f"load_dataset: vector length mismatch at row {i}: "
  390|                 f"expected {N_FEATURES}, got "
  391|                 f"{len(vec) if isinstance(vec, list) else type(vec).__name__}."
  392|             )
  393| 
  394|     return X, y_rr, y_win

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



============================== PACKET A-0074 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0074 (tier A) - root config_layer.strict_config:ConfigKeyMissingError.__str__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigKeyMissingError.__str__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.strict_config:ConfigKeyMissingError.__str__  (src/config_layer/strict_config.py:61-72)
   61|     def __str__(self) -> str:
   62|         keys = ", ".join(f"{self.section}.{k}" for k in self.missing)
   63|         where = []
   64|         if self.version:
   65|             where.append(f"version={self.version}")
   66|         if self.source:
   67|             where.append(f"source={self.source}")
   68|         suffix = f" ({'; '.join(where)})" if where else ""
   69|         return (
   70|             f"missing required config key(s) [{keys}] for {self.consumer}{suffix}. "
   71|             f"No default applies: declare the key in the config."
   72|         )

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


============================== PACKET A-0075 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0075 (tier A) - root config_layer.config_builder:ConfigBuilder.validate_divergence
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): require -> resolve_allowed_sessions [i] -> _canon_session -> resolve_instrument_overrides [i]
- Called from: agent.agent_core:AgentCore.__init__, agent.cli:main, agent.findings_synthesizer:synthesize_finding, agent.groq_client:GroqClient._circuit_open, agent.groq_client:GroqClient._key_present
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess

CODE (only these functions are under review; STUBS are context only)
### config_layer.strict_config:require  (src/config_layer/strict_config.py:90-106)
   90| def require(
   91|     section: Mapping,
   92|     key: str,
   93|     *,
   94|     section_name: str,
   95|     consumer: str,
   96|     version: str | None = None,
   97|     source: str | None = None,
   98| ) -> Any:
   99|     """Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent."""
  100|     sec = _check_mapping(section, section_name, consumer, version, source)
  101|     if key not in sec:
  102|         raise ConfigKeyMissingError(
  103|             [key], section=section_name, consumer=consumer,
  104|             version=version, source=source,
  105|         )
  106|     return sec[key]

### config_layer.production_config:resolve_allowed_sessions  (src/config_layer/production_config.py:163-189)
  163| def resolve_allowed_sessions(
  164|     engine_runner_cfg: Optional[dict], instrument: str
  165| ) -> tuple[str, ...]:
  166|     """
  167|     Resolve the canonical allowed-session tuple for an instrument.
  168| 
  169|     A per-instrument entry in `engine_runner.allowed_sessions_overrides` (matched
  170|     case-insensitively) wins over the global `engine_runner.allowed_sessions`.
  171| 
  172|     EPIC-84 (no defaults): the section, the per-symbol map (`{}` = no symbol differs) and the
  173|     global list are all REQUIRED -- missing raises ConfigKeyMissingError (it used to return
  174|     None so the caller kept whatever sessions it already had).
  175|     """
  176|     from config_layer.strict_config import ConfigKeyMissingError, require
  177| 
  178|     consumer = "resolve_allowed_sessions"
  179|     if not isinstance(engine_runner_cfg, dict):
  180|         raise ConfigKeyMissingError(["<section>"], section="engine_runner", consumer=consumer)
  181|     overrides = require(engine_runner_cfg, "allowed_sessions_overrides",
  182|                         section_name="engine_runner", consumer=consumer)
  183|     if not isinstance(overrides, dict):
  184|         raise TypeError("engine_runner.allowed_sessions_overrides must be a mapping")
  185|     lut = {str(k).upper(): v for k, v in overrides.items()}
  186|     if str(instrument).upper() in lut:
  187|         return tuple(_canon_session(s) for s in lut[str(instrument).upper()])
  188|     return tuple(_canon_session(s) for s in require(
  189|         engine_runner_cfg, "allowed_sessions", section_name="engine_runner", consumer=consumer))

### config_layer.production_config:_canon_session  (src/config_layer/production_config.py:148-160)
  148| def _canon_session(raw: str) -> str:
  149|     """
  150|     Canonicalize a session label to the engine-facing form.
  151| 
  152|     The engine compares against `session_windows` keys ("LONDON"/"NEWYORK"/
  153|     "ASIA"/"OVERLAP") which strip underscores, BUT the off-session sentinel must
  154|     stay "OFF_SESSION" — "OFFSESSION" would never match and off-session trades
  155|     would be silently rejected.
  156|     """
  157|     s = str(raw).upper()
  158|     if s.replace("_", "") == "OFFSESSION":
  159|         return "OFF_SESSION"
  160|     return s.replace("_", "")

### config_layer.production_config:resolve_instrument_overrides  (src/config_layer/production_config.py:228-265)
  228| def resolve_instrument_overrides(
  229|     crt_engine_cfg: Optional[dict], instrument: str
  230| ) -> dict:
  231|     """
  232|     Resolve per-instrument CRTConfig field overrides.
  233| 
  234|     A per-instrument entry in `crt_engine.instrument_overrides` (matched
  235|     case-insensitively) supplies CRTConfig field values that win over the global
  236|     `params`/`crt_engine` config for that instrument ONLY. Keys are validated
  237|     against the CRTConfig schema (fail-fast on typos); values are coerced to
  238|     CRTConfig types (e.g. conf_weights list → tuple) via `_coerce_crt_engine`.
  239| 
  240|     EPIC-84 (no defaults): `crt_engine.instrument_overrides` is REQUIRED (`{}` = no symbol
  241|     differs); missing raises ConfigKeyMissingError. Returns {} only when the declared map has
  242|     no entry for this instrument.
  243| 
  244|     This is the governed per-instrument deployment vehicle — the SAME pattern as
  245|     `resolve_allowed_sessions`, and the ONLY supported place for instrument-scoped
  246|     CRT param divergence. Never hardcode per-instrument params in market_router.
  247|     """
  248|     from config_layer.strict_config import ConfigKeyMissingError, require
  249| 
  250|     consumer = "resolve_instrument_overrides"
  251|     if not isinstance(crt_engine_cfg, dict):
  252|         raise ConfigKeyMissingError(["<section>"], section="crt_engine", consumer=consumer)
  253|     overrides = require(crt_engine_cfg, "instrument_overrides",
  254|                         section_name="crt_engine", consumer=consumer)
  255|     if not isinstance(overrides, dict):
  256|         raise TypeError("crt_engine.instrument_overrides must be a mapping")
  257|     lut = {str(k).upper(): v for k, v in overrides.items()}
  258|     if str(instrument).upper() not in lut:
  259|         return {}
  260|     hit = lut[str(instrument).upper()]
  261|     if not isinstance(hit, dict):
  262|         raise TypeError(f"crt_engine.instrument_overrides[{instrument!r}] must be a mapping")
  263|     coerced = _coerce_crt_engine(hit)
  264|     _validate_override_keys(coerced)  # ValueError on unknown CRTConfig field
  265|     return coerced
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:_check_mapping  src/config_layer/strict_config.py:75  `def _check_mapping(section: Any, section_name: str, consumer: str,`
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:_coerce_crt_engine  src/config_layer/production_config.py:461  `def _coerce_crt_engine(raw: dict) -> dict:`  - Coerce JSON-native types in the crt_engine section to the types expected
- config_layer.config_builder:_validate_override_keys  src/config_layer/config_builder.py:252  `def _validate_override_keys(overrides: dict) -> None:`  - Raise ValueError if any key is not a known CRTConfig field.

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


============================== PACKET A-0095 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0095 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianModelRegistry._load -> _migrate_gaussian_registry -> _is_meta_key -> NoOpScorer.__init__ [i] -> GaussianScorer.from_json [i] -> BeliefRegistry.__init__ [i] -> StrategyOrchestrator.__init__ [i] -> StrategyOrchestrator._load_cfg
- Called from: core.model_registry:GaussianModelRegistry.get_active_version, core.model_registry:GaussianModelRegistry.list_gaussian, core.model_registry:GaussianModelRegistry.promote_gaussian, core.model_registry:GaussianModelRegistry.register_gaussian, core.model_registry:GaussianModelRegistry.rollback_gaussian
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:GaussianModelRegistry._load  (src/core/model_registry.py:419-427)
  419|     def _load(self) -> dict:
  420|         if not self.reg_path.exists():
  421|             return {}
  422|         try:
  423|             raw = json.loads(self.reg_path.read_text(encoding="utf-8"))
  424|             return _migrate_gaussian_registry(raw)
  425|         except Exception as e:
  426|             log.warning(f"Gaussian registry load failed: {e}")
  427|             return {}

### core.model_registry:_migrate_gaussian_registry  (src/core/model_registry.py:366-396)
  366| def _migrate_gaussian_registry(reg: dict) -> dict:
  367|     """One-time migration: populate __active__ map from entry-level active flags
  368|     when the map is absent. Idempotent — safe to call on every load."""
  369|     if not isinstance(reg, dict) or _ACTIVE_MAP_KEY in reg:
  370|         return reg
  371|     active_map: dict = {}
  372|     for k, v in reg.items():
  373|         if _is_meta_key(k) or not isinstance(v, dict):
  374|             continue
  375|         if v.get("active", False):
  376|             inst = v.get("instrument")
  377|             if inst:
  378|                 active_map[inst] = k
  379|             else:
  380|                 log.warning(
  381|                     "Gaussian migration: version %s is active but has no "
  382|                     "instrument field — skipping in __active__ map", k
  383|                 )
  384|     reg[_ACTIVE_MAP_KEY] = active_map
  385|     try:
  386|         from utils.integrity_events import emit_integrity_event
  387|         emit_integrity_event(
  388|             "GAUSSIAN_REGISTRY_MIGRATED", "INFO", "model_registry",
  389|             {
  390|                 "active_map": active_map,
  391|                 "n_versions": sum(1 for k in reg if not _is_meta_key(k)),
  392|             },
  393|         )
  394|     except Exception:
  395|         pass
  396|     return reg

### core.model_registry:GaussianScorer.from_json  (src/core/model_registry.py:751-760)
  751|     def from_json(cls, path: Path, version: Optional[str] = None) -> "GaussianScorer":
  752|         raw = json.loads(path.read_text(encoding="utf-8"))
  753|         # save_gaussian_model() writes nested {model:{...}, scaler:{mean,std}}
  754|         if "model" in raw and "scaler" in raw:
  755|             params = dict(raw["model"])
  756|             params["scaler_mean"] = raw["scaler"]["mean"]
  757|             params["scaler_std"] = raw["scaler"]["std"]
  758|         else:
  759|             params = raw  # legacy flat format
  760|         return cls(params, version=version)

### strategies.strategy_orchestrator:StrategyOrchestrator.__init__  (src/strategies/strategy_orchestrator.py:225-243)
  225|     def __init__(
  226|         self,
  227|         pair: str,
  228|         timeframe: str,
  229|         config: Optional[dict] = None,
  230|     ) -> None:
  231|         self.pair      = pair.upper().replace("/", "")
  232|         self.timeframe = timeframe.upper()
  233|         if config is None:
  234|             self._cfg = self._load_cfg()
  235|         else:
  236|             self._cfg = require_all(
  237|                 config, _ORCH_KEYS,
  238|                 section_name="strategy_orchestrator", consumer="StrategyOrchestrator",
  239|             )
  240|         self._strategies: Dict[str, BaseStrategy] = self._build_strategies()
  241| 
  242|         from config_layer.production_config import PROD_VERSION as _pv
  243|         logger.info("Production config version: %s", _pv)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- strategies.strategy_orchestrator:StrategyOrchestrator._build_strategies  src/strategies/strategy_orchestrator.py:388  `def _build_strategies(self) -> Dict[str, BaseStrategy]:`
- strategies.strategy_orchestrator:_load_orch_cfg  src/strategies/strategy_orchestrator.py:85  `def _load_orch_cfg() -> dict:`
TRIVIAL (omitted, <= 4 lines): _is_meta_key, NoOpScorer.__init__, BeliefRegistry.__init__, StrategyOrchestrator._load_cfg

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


============================== PACKET A-0141 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0141 (tier A) - root config_layer.crt_constructor:CRTConstructor.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): body_ratio -> candle_range -> body_size -> RangeDetector.detect_sweep [i] -> classify_sweep -> StateMachine._trace_guard [i] -> StateMachine.try_range_to_shadow_pending [i] -> StateMachine._transition
- Called from: config_layer.crt_constructor:CRTConstructor.step, config_layer.crt_engine_v2:Candle.body_size, config_layer.crt_engine_v2:StateMachine._commit_retest, config_layer.crt_engine_v2:StateMachine.try_displacement_to_expansion, config_layer.crt_engine_v2:StateMachine.try_execution_to_resolution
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
### features.candle_math:body_ratio  (src/features/candle_math.py:50-61)
   50| def body_ratio(open_: float, high: float, low: float, close: float) -> float:
   51|     """
   52|     Canonical body ratio: body_size / candle_range, bounded [0, 1].
   53| 
   54|     Returns 0.0 when the candle range is non-positive (degenerate flat bar), matching the
   55|     legacy guard in both the CRT `Candle` property and the batch pipeline.
   56| 
   57|     Identity: FEAT-BODY_TO_RANGE_RATIO / FORMULA-BODY-TO-RANGE (FM-010).
   58|     Distinct from body_to_total_wick_ratio (FEAT-BODY_TO_TOTAL_WICK_RATIO).
   59|     """
   60|     rng = candle_range(high, low)
   61|     return body_size(open_, close) / rng if rng > 0 else 0.0

### config_layer.crt_engine_v2:RangeDetector.detect_sweep  (src/config_layer/crt_engine_v2.py:972-1028)
  972|     def detect_sweep(
  973|         self,
  974|         candle: Candle,
  975|         active_range: Optional[Range],
  976|         prev_sweep: Optional[SweepEvent],
  977|         current_index: int,
  978|     ) -> Optional[SweepEvent]:
  979|         if active_range is None:
  980|             return None
  981|         swept_high = _swept_high(candle.high, candle.close, active_range.h_ref)
  982|         swept_low  = _swept_low(candle.low, candle.close, active_range.l_ref)
  983| 
  984|         if not swept_high and not swept_low:
  985|             return None
  986| 
  987|         direction = Direction.SHORT if swept_high else Direction.LONG
  988|         price = candle.high if swept_high else candle.low
  989| 
  990|         double_confirmed = (
  991|             prev_sweep is not None and
  992|             prev_sweep.direction != direction
  993|         )
  994| 
  995|         # [HANDOVER v3] Annotate the SweepEvent with its geometric archetype
  996|         # (TYPE-A/B/C/D) per Section 5.3 of Jarvis_CRT_Handover.docx. This is
  997|         # diagnostic metadata only — sweep detection above (range-boundary rule)
  998|         # is the production decision; downstream scoring ignores these fields.
  999|         full_range = max(candle.high - candle.low, 0.001)
 1000|         # T-15 / GD-006/007 (2026-07-20): diagnostic sweep-geometry fractions of
 1001|         # full_range. NOT FM-003/FM-004 (raw upper_wick/lower_wick) and NOT
 1002|         # FM-011/FM-012 (canonical upper_wick_ratio/lower_wick_ratio — those are
 1003|         # registered names that the ownership lint would re-flag). Local names
 1004|         # deliberately off the ontology. Behaviour-neutral rename.
 1005|         sweep_uw_frac = (candle.high - max(candle.open, candle.close)) / full_range
 1006|         sweep_lw_frac = (min(candle.open, candle.close) - candle.low) / full_range
 1007|         sweep_type, sweep_label = _classify_sweep_geometry(
 1008|             upper_wick=sweep_uw_frac,
 1009|             lower_wick=sweep_lw_frac,
 1010|             body_ratio=candle.body_ratio,
 1011|             bearish=(candle.close < candle.open),
 1012|         )
 1013| 
 1014|         event = SweepEvent(
 1015|             direction=direction,
 1016|             price=price,
 1017|             candle=candle,
 1018|             double_confirmed=double_confirmed,
 1019|             candle_index=current_index,   # [PATCH 2]
 1020|             sweep_type=sweep_type,        # [HANDOVER v3]
 1021|             sweep_label=sweep_label,      # [HANDOVER v3]
 1022|         )
 1023|         self.log.info(
 1024|             f"Sweep | Dir={direction.value} Price={price:.5f} "
 1025|             f"Double={double_confirmed} idx={current_index} "
 1026|             f"Type={sweep_type or '-'} Label={sweep_label or '-'}"
 1027|         )
 1028|         return event

### config_layer.crt_sweep_taxonomy:classify_sweep  (src/config_layer/crt_sweep_taxonomy.py:53-85)
   53| def classify_sweep(
   54|     upper_wick: float,
   55|     lower_wick: float,
   56|     body_ratio: float,
   57|     bearish: bool,
   58| ) -> Tuple[Optional[str], Optional[str]]:
   59|     """
   60|     Classify a candle's geometry per Section 5.3 of the handover doc.
   61| 
   62|     Parameters
   63|     ----------
   64|     upper_wick : float in [0, 1]
   65|         (high - max(open, close)) / full_range
   66|     lower_wick : float in [0, 1]
   67|         (min(open, close) - low) / full_range
   68|     body_ratio : float in [0, 1]
   69|         |close - open| / full_range
   70|     bearish    : bool
   71|         True if close < open
   72| 
   73|     Returns
   74|     -------
   75|     (sweep_type, sweep_label) : tuple of two Optional[str]
   76|         ('TYPE-A', 'PINBAR BEAR')   for upper<0.02, lower>0.35, body>0.40, bearish
   77|         ('TYPE-B', 'SHOOTING STAR') for upper>0.40, lower<0.12, body>0.30, bearish
   78|         ('TYPE-C', 'HAMMER')        for lower>0.40, upper<0.12, body>0.30, bullish
   79|         ('TYPE-D', 'PINBAR BULL')   for lower<0.02, upper>0.35, body>0.40, bullish
   80|         (None, None)                otherwise
   81|     """
   82|     for sweep_type, sweep_label, predicate in _SWEEP_RULES:
   83|         if predicate(upper_wick, lower_wick, body_ratio, bearish):
   84|             return sweep_type, sweep_label
   85|     return None, None

### config_layer.crt_engine_v2:StateMachine._trace_guard  (src/config_layer/crt_engine_v2.py:1064-1073)
 1064|     def _trace_guard(self, **kwargs) -> None:
 1065|         """Observation-only; never alters control flow. No-op when hooks inactive."""
 1066|         h = self.trace_hooks
 1067|         if h is None:
 1068|             return
 1069|         try:
 1070|             h.record_guard(**kwargs)
 1071|         except Exception:
 1072|             # Serialization/observer failure must not change engine behavior.
 1073|             pass

### config_layer.crt_engine_v2:StateMachine.try_range_to_shadow_pending  (src/config_layer/crt_engine_v2.py:1149-1160)
 1149|     def try_range_to_shadow_pending(
 1150|         self, state: EngineState, sweep: "SweepEvent",
 1151|         ev_logger: Optional[EventLogger] = None
 1152|     ) -> bool:
 1153|         """Transition RANGE→SHADOW_PENDING when a confirming sweep fires while pending memory is active."""
 1154|         state.sweep_event = sweep
 1155|         state.direction   = sweep.direction
 1156|         return self._transition(
 1157|             state, CRTState.SHADOW_PENDING,
 1158|             f"Shadow resume: confirming sweep @ {sweep.price:.5f} dir={sweep.direction.value}",
 1159|             sweep.candle, ev_logger,
 1160|         )

### config_layer.crt_engine_v2:StateMachine._transition  (src/config_layer/crt_engine_v2.py:1075-1133)
 1075|     def _transition(
 1076|         self, state: EngineState, target: CRTState,
 1077|         reason: str, candle: Optional[Candle] = None,
 1078|         ev_logger: Optional[EventLogger] = None,
 1079|     ) -> bool:
 1080|         allowed = self.valid_transitions.get(state.current_state, ())
 1081|         if target not in allowed:
 1082|             self.log.warning(
 1083|                 f"ILLEGAL {state.current_state.name} → {target.name} | {reason}"
 1084|             )
 1085|             return False
 1086| 
 1087|         self.log.info(f"STATE: {state.current_state.name} → {target.name} | {reason}")
 1088| 
 1089|         # [PATCH 4] Record in both legacy log and typed event log
 1090|         entry = {"from": state.current_state.name, "to": target.name, "reason": reason}
 1091|         state.transition_log.append(entry)
 1092| 
 1093|         if ev_logger and candle:
 1094|             ev_logger.record(
 1095|                 "STATE_TRANSITION", candle,
 1096|                 state_from=state.current_state.name,
 1097|                 state_to=target.name,
 1098|                 reason=reason,
 1099|                 # Enrich metadata so recent_transition_path() can reconstruct WHY each
 1100|                 # transition happened without any duplicate storage on EngineState.
 1101|                 # dict() copy of cached_features prevents reference aliasing —
 1102|                 # if the caller later mutates state.cached_features this snapshot stays stable.
 1103|                 metadata={
 1104|                     "sweep_type":    state.sweep_event.sweep_type if state.sweep_event else None,
 1105|                     # CH-002 / F-050: FM-028 identity (was mis-emitted as "disp_strength")
 1106|                     "displacement_atr_ratio": (
 1107|                         state.cached_features.get("displacement_atr_ratio")
 1108|                         if state.cached_features else None
 1109|                     ),
 1110|                     "atr":           state.atr_abs,
 1111|                     "features":      dict(state.cached_features) if state.cached_features else {},
 1112|                 },
 1113|             )
 1114| 
 1115|         state.current_state = target
 1116|         if target == CRTState.DISPLACEMENT and candle:
 1117|             state._displacement_entry_idx = candle.index
 1118|         if target == CRTState.EXPANSION and candle:          # Phase 3a/3b
 1119|             state._expansion_entry_idx = candle.index
 1120|             state._expansion_entry_ts  = candle.timestamp   # Phase 3b — for hour-based TTL
 1121|         if self.telemetry and candle:
 1122|             self.telemetry.on_state_entered(target.name, candle.index, candle_ts=candle.timestamp)
 1123|             if target == CRTState.RETEST and self.telemetry._expansion_active:
 1124|                 self.telemetry.on_expansion_ended(
 1125|                     candle.index, "QUALIFIED",
 1126|                     end_ts=candle.timestamp,                                       # Phase 3a
 1127|                     shadow_used=state._came_from_shadow,                           # Phase 3a
 1128|                     candidate_age_at_entry=(                                       # Phase 3a
 1129|                         state._expansion_entry_idx - state._displacement_entry_idx
 1130|                     ),
 1131|                     age_pct_of_threshold=0.0,   # QUALIFIED: no TTL expiry on this path
 1132|                 )
 1133|         return True
STUBS (callees outside this flow - signature + first docstring line only)
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- config_layer.crt_engine_v2:TelemetryCollector.on_state_entered  src/config_layer/crt_engine_v2.py:441  `def on_state_entered(`  - Called from StateMachine._transition() on every valid state entry.
- config_layer.crt_engine_v2:TelemetryCollector.on_expansion_ended  src/config_layer/crt_engine_v2.py:485  `def on_expansion_ended(`  - Emit per-episode EXPANSION_RETRACE_CHECK record when episode terminates.
TRIVIAL (omitted, <= 4 lines): candle_range, body_size

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3], ?.record_guard[2]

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


============================== PACKET A-0168 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0168 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeaturePipeline._validate_input -> required_warmup_rows [i] -> _require_bt_cfg [i] -> CRTCalibratedScorer.__init__ [i] -> load_active_gaussian_scorer -> get_active_gaussian -> GaussianModelRegistry.get_active_gaussian [i] -> GaussianModelRegistry.get_active_version
- Called from: core.model_registry:GaussianModelRegistry.print_gaussian_leaderboard, engines.ml_gaussian_engine:MLGaussianEngine._load_model, features.feature_pipeline:FeaturePipeline.__init__, runtime.backtest_v2:BacktestRunner.__init__, runtime.backtest_v2:BacktestRunner.run
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive

CODE (only these functions are under review; STUBS are context only)
### features.feature_pipeline:FeaturePipeline._validate_input  (src/features/feature_pipeline.py:494-506)
  494|     def _validate_input(self) -> None:
  495|         # Phase 1 — all six OHLCV columns must physically exist. No defaults,
  496|         # no auto-generated volume column.
  497|         require_ohlcv_columns(self.df.columns, source="FeaturePipeline")
  498| 
  499|         # Coerce numeric columns (unparseable cells become NaN, caught below).
  500|         for col in ["open", "high", "low", "close", "volume"]:
  501|             self.df[col] = pd.to_numeric(self.df[col], errors="coerce")
  502| 
  503|         # Phase 2 — value integrity: no NaN/non-numeric, volume >= 0, candles
  504|         # high/low-consistent. An all-zero (but numeric) volume column is valid
  505|         # data and is later handled by compute_volume_features()'s proxy.
  506|         validate_ohlcv_frame(self.df, source="FeaturePipeline")

### features.feature_pipeline:required_warmup_rows  (src/features/feature_pipeline.py:284-319)
  284| def required_warmup_rows(cfg: Optional[dict] = None) -> int:
  285|     """THE single source of truth for the canonical feature warmup (rows `finalize()` drops).
  286| 
  287|     `finalize()` drops every row carrying NaN in ANY column of ``CANONICAL_FEATURES``. Exactly one
  288|     canonical column sets that floor — ``trend_strength_z`` — through a four-stage rolling chain:
  289| 
  290|         ma_20          = close.rolling(ma_periods[0]).mean()      first valid @ ma_periods[0] - 1
  291|         ma_slope_20    = ma_20.diff()                             first valid @ ma_periods[0]
  292|         trend_strength_raw = ma_slope_20.rolling(trend_window).mean()  first valid @ + trend_window - 1
  293|         trend_strength_z   = .rolling(zscore_window).mean()/.std()     first valid @ + zscore_window - 1
  294| 
  295|     The first VALID index is therefore ``(ma_periods[0] - 1) + 1 + (trend_window - 1) +
  296|     (zscore_window - 1)``, and rows ``0..first_valid-1`` are dropped — so the DROP COUNT equals
  297|     that index:
  298| 
  299|     ⇒ ``ma_periods[0] + (trend_strength_window - 1) + (zscore_window - 1)``. On the active config
  300|     (20 / 10 / 50) that is **78**, matching the measured drop count at 3,949 / 47,275 / 50,169
  301|     rows. (Returning the first-valid *index* and the *count* of dropped rows are the same number
  302|     only because the drop is a prefix; `tests/test_feature_warmup_coupling.py` pins this against
  303|     the real pipeline so the identity cannot drift into an off-by-one.)
  304| 
  305|     NOT the longest NaN prefix in the frame — ``price_vs_ma50_z`` z-scores out to 98 and ``ma_200``
  306|     to 199 — but neither is canonical, so neither reaches this dropna. ``macd_hist_z`` clears at 49
  307|     because MACD uses ``ewm(adjust=False)`` (valid from row 0).
  308| 
  309|     **Why this function exists (T-16, 2026-07-23):** `backtest.warmup_candles` was an unrelated
  310|     literal (30) that had no mechanical relationship to this quantity, so bars 30..77 ran through
  311|     the CRT state machine with NO feature row behind them — a second, silent declaration of one
  312|     number (the F-018/F-056/F-057 split-brain class). `BacktestRunner` now resolves the true value
  313|     here and refuses to start when its configured warmup is shorter.
  314|     """
  315|     cfg = _resolve_feature_pipeline_cfg(cfg)
  316|     ma_fast = int(_require_fp_cfg(cfg, "ma_periods")[0])
  317|     trend_window = int(_require_fp_cfg(cfg, "trend_strength_window"))
  318|     zscore_window = int(_require_fp_cfg(cfg, "zscore_window"))
  319|     return ma_fast + (trend_window - 1) + (zscore_window - 1)

### runtime.backtest_v2:_require_bt_cfg  (src/runtime/backtest_v2.py:149-158)
  149| def _require_bt_cfg(cfg: dict, key: str, section: str) -> object:
  150|     """Strict CONFIG accessor — raises if absent (T-22, CLAUDE.md Section 6.5: no silent
  151|     config defaults). Sibling of core.engine_runner._cfg_require and the other per-module
  152|     `_require` helpers; kept local to match the repo's established per-module convention."""
  153|     if not isinstance(cfg, dict) or key not in cfg:
  154|         raise KeyError(
  155|             f"Required config key '{key}' missing from section '{section}'. "
  156|             "Add it to the active production config (no silent config defaults)."
  157|         )
  158|     return cfg[key]

### core.model_registry:load_active_gaussian_scorer  (src/core/model_registry.py:819-854)
  819| def load_active_gaussian_scorer(models_dir: Path = MODELS_DIR):
  820|     """Return the active gaussian scorer or a NoOpScorer fallback.
  821| 
  822|     Resolution order for the model file:
  823|       1. registry entry's `model_file` field (if present and exists)
  824|       2. convention: `models/gaussian_{version}.json`
  825|     """
  826|     version = get_active_gaussian()
  827|     if version is None:
  828|         return NoOpScorer("no active gaussian registered")
  829| 
  830|     reg = _gaussian_registry._load()
  831|     entry = reg.get(version, {})
  832|     candidate_path: Optional[Path] = None
  833| 
  834|     declared = entry.get("model_file")
  835|     if declared:
  836|         p = Path(declared)
  837|         if p.exists():
  838|             candidate_path = p
  839| 
  840|     if candidate_path is None:
  841|         p = models_dir / f"gaussian_{version}.json"
  842|         if p.exists():
  843|             candidate_path = p
  844| 
  845|     if candidate_path is None:
  846|         return NoOpScorer(f"active gaussian {version} not on disk")
  847| 
  848|     try:
  849|         scorer = GaussianScorer.from_json(candidate_path, version=version)
  850|         log.info("Active gaussian loaded: %s (%s)", version, candidate_path)
  851|         return scorer
  852|     except Exception as e:
  853|         log.warning("Gaussian load failed for %s (%s): %s", version, candidate_path, e)
  854|         return NoOpScorer(f"load failed: {e}")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:validate_ohlcv_frame  src/data_ingestion/ohlcv_schema.py:255  `def validate_ohlcv_frame(df, *, source: str = "Historical dataset") -> None:`  - Full value-integrity gate for a DataFrame. Assumes the six columns have
- features.feature_pipeline:_resolve_feature_pipeline_cfg  src/features/feature_pipeline.py:201  `def _resolve_feature_pipeline_cfg(cfg: Optional[dict]) -> dict:`  - Resolve the feature_pipeline config section, strict on every key.
- features.feature_pipeline:_require_fp_cfg  src/features/feature_pipeline.py:186  `def _require_fp_cfg(cfg: dict, key: str) -> object:`  - Strict accessor for the `feature_pipeline` config section.
- core.model_registry:NoOpScorer.__init__  src/core/model_registry.py:811  `def __init__(self, reason: str = "no active gaussian model") -> None:`
- core.model_registry:GaussianScorer.from_json  src/core/model_registry.py:751  `def from_json(cls, path: Path, version: Optional[str] = None) -> "GaussianScorer":`
- core.model_registry:GaussianModelRegistry._load  src/core/model_registry.py:419  `def _load(self) -> dict:`
TRIVIAL (omitted, <= 4 lines): CRTCalibratedScorer.__init__, get_active_gaussian, GaussianModelRegistry.get_active_gaussian, GaussianModelRegistry.get_active_version

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?._load[7]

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


============================== PACKET A-0183 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0183 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_calendar -> load_calendars -> _calendar_path -> calendar_name_for_instrument [i] -> FeatureMonitor.__init__ [i] -> _resolve_feature_pipeline_cfg [i] -> _require_fp_cfg -> _warn_once_if_superseded_basis
- Called from: features.feature_pipeline:FeaturePipeline.__init__, features.feature_pipeline:required_warmup_rows, features.feature_pipeline:resolve_double_sweep_window, features.feature_pipeline:resolve_sweep_semantics, features.feature_pipeline:resolve_swing_window
KNOWN (already recorded - do NOT re-report these):
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### features.market_calendar:get_calendar  (src/features/market_calendar.py:90-95)
   90| def get_calendar(name: str) -> CalendarSpec:
   91|     cals = load_calendars()
   92|     if name not in cals:
   93|         raise KeyError(f"market calendar {name!r} is not declared in {CALENDAR_RELPATH} "
   94|                        f"(declared: {sorted(cals)})")
   95|     return cals[name]

### features.market_calendar:load_calendars  (src/features/market_calendar.py:76-87)
   76| def load_calendars(path: Optional[str] = None) -> dict:
   77|     p = Path(path) if path else _calendar_path()
   78|     raw = json.loads(p.read_text(encoding="utf-8"))
   79|     out = {}
   80|     for name, spec in raw["calendars"].items():
   81|         missing = [k for k in ("timezone", "day_start") if not spec.get(k)]
   82|         if missing:
   83|             raise ValueError(f"{CALENDAR_RELPATH}: calendar {name!r} missing {missing}")
   84|         cs = CalendarSpec(str(name), str(spec["timezone"]), str(spec["day_start"]))
   85|         cs._def  # validates the IANA zone and HH:MM eagerly
   86|         out[str(name)] = cs
   87|     return out

### features.market_calendar:calendar_name_for_instrument  (src/features/market_calendar.py:98-104)
   98| def calendar_name_for_instrument(symbol: Optional[str]) -> str:
   99|     """Asset class -> calendar name, via the EXISTING classifier (no second suffix list)."""
  100|     from config_layer.production_config import get_prod_section
  101|     from data_ingestion.dataset_integrity import MarketType, classify_market
  102| 
  103|     market = classify_market(symbol, get_prod_section("dataset_integrity"))
  104|     return "crypto" if market is MarketType.CRYPTO else "fx_metals"

### features.feature_monitor:FeatureMonitor.__init__  (src/features/feature_monitor.py:74-88)
   74|     def __init__(
   75|         self,
   76|         window_size: int = 500,
   77|         soft_threshold: float = 2.5,
   78|         hard_threshold: float = 3.0,
   79|     ) -> None:
   80|         self.window_size = window_size
   81|         # Governed drift Z-thresholds (config: feature_monitor.soft_drift_z /
   82|         # hard_drift_z). Stored so detect_drift_severity() honors config rather than
   83|         # its own hardcoded defaults. Defaults here equal the historical literals.
   84|         self.soft_threshold = soft_threshold
   85|         self.hard_threshold = hard_threshold
   86|         self._buffer: deque[List[float]] = deque(maxlen=window_size)
   87|         self._n_drift_detected: int = 0
   88|         self._n_total: int = 0

### features.feature_pipeline:_resolve_feature_pipeline_cfg  (src/features/feature_pipeline.py:201-235)
  201| def _resolve_feature_pipeline_cfg(cfg: Optional[dict]) -> dict:
  202|     """Resolve the feature_pipeline config section, strict on every key.
  203| 
  204|     If *cfg* is None, load from the active production config via a function-local
  205|     import (established repo convention -- see agent/cli.py, findings_synthesizer.py,
  206|     groq_client.py -- avoids a module-level features<->config_layer import cycle;
  207|     config_layer.production_config itself imports no features.* module, but
  208|     config_layer.crt_engine_v2 / config_layer.rr.rr_dataset_builder DO import
  209|     features.*, so the reverse edge is deferred rather than risked).
  210|     """
  211|     if cfg is None:
  212|         from config_layer.production_config import get_prod_section
  213|         cfg = get_prod_section("feature_pipeline")
  214|     for key in _FP_CFG_KEYS:
  215|         _require_fp_cfg(cfg, key)
  216|     _basis = cfg["normalization_basis"]
  217|     if _basis not in _NORMALIZATION_BASES:
  218|         raise ValueError(
  219|             f"feature_pipeline.normalization_basis={_basis!r} is not one of "
  220|             f"{_NORMALIZATION_BASES}. An unrecognised value must NOT silently fall through to "
  221|             "the legacy arm -- it would emit a different feature identity than the config declares."
  222|         )
  223|     _warn_once_if_superseded_basis(_basis)
  224|     for _retired, _why in _RETIRED_FP_KEYS.items():
  225|         if _retired in cfg:
  226|             raise ValueError(
  227|                 f"feature_pipeline.{_retired} is RETIRED: {_why} Remove it from the config; a "
  228|                 "retired key must fail, not be silently reinterpreted (F-056).")
  229|     if cfg["sweep_semantics"] not in _SWEEP_SEMANTICS:
  230|         raise ValueError(
  231|             f"feature_pipeline.sweep_semantics={cfg['sweep_semantics']!r} is not one of "
  232|             f"{_SWEEP_SEMANTICS}. An unrecognised value must NOT silently fall through to the "
  233|             "legacy arm -- it would emit a different sweep identity than the config declares."
  234|         )
  235|     return cfg

### features.feature_pipeline:_require_fp_cfg  (src/features/feature_pipeline.py:186-198)
  186| def _require_fp_cfg(cfg: dict, key: str) -> object:
  187|     """Strict accessor for the `feature_pipeline` config section.
  188| 
  189|     No `.get(key, literal)` fallback -- a missing key is a config authoring error
  190|     (CLAUDE.md Section 6.5 hard rule), not a silent revert to the old hardcoded value.
  191|     """
  192|     if key not in cfg:
  193|         raise KeyError(
  194|             f"Required config key 'feature_pipeline.{key}' missing. "
  195|             "Add it to the active production config's 'feature_pipeline' section "
  196|             "(see configs/production/v2_multi_2026_04.json for the reference values)."
  197|         )
  198|     return cfg[key]

### features.feature_pipeline:_warn_once_if_superseded_basis  (src/features/feature_pipeline.py:172-183)
  172| def _warn_once_if_superseded_basis(basis: str) -> None:
  173|     global _C2_SUPERSEDED_BASIS_WARNED
  174|     if basis == "atr_relative" and not _C2_SUPERSEDED_BASIS_WARNED:
  175|         _C2_SUPERSEDED_BASIS_WARNED = True
  176|         logger.warning(
  177|             "feature_pipeline.normalization_basis='atr_relative': binding FM-022 ema_spread / "
  178|             "FM-023 momentum_score, both marked SUPERSEDED in the feature certification ledger "
  179|             "(superseded by FM-030/FM-031). Measured decision-surface cost on XAUUSD: "
  180|             "|ema_spread|>0.15 on 99.99 pct of bars, |tanh(momentum_score)|>0.999 on 99.81 pct "
  181|             "of bars (C2, extends F-061). This is the ACTIVE default and no config was changed "
  182|             "by this warning -- see market_ontology.yaml FM-022/FM-023 for the correction path."
  183|         )
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_integrity:classify_market  src/data_ingestion/dataset_integrity.py:142  `def classify_market(symbol: Optional[str], cfg: dict) -> MarketType:`  - Classify by symbol: a stablecoin-quoted pair (…USDT/USDC/BUSD) is 24x7
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): _calendar_path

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


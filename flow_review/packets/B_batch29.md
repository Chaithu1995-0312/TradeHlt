
============================== PACKET B-0262 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0262 (tier B) - root research.model_runners.adapters.crt_structure_rule_score:CrtScoreAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.crt_structure_rule_score] (authority: src/research/model_runners/adapters/crt_structure_rule_score.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Fusion CRT scorer adapter — engines.crt_engine.compute → compute_scores.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CrtScoreAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.crt_structure_rule_score:CrtScoreAdapter.score_bar  (src/research/model_runners/adapters/crt_structure_rule_score.py:43-71)
   43|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   44|         keys = (
   45|             "body_ratio",
   46|             "disp_strength",
   47|             "atr",
   48|             "retest_depth",
   49|             "double_sweep",
   50|             "candles_since_sweep",
   51|             "sweep_detected",
   52|         )
   53|         require_feature_keys(bar.features, keys)
   54|         feat = {
   55|             "body_ratio": float(bar.features["body_ratio"]),
   56|             "disp_strength": float(bar.features["disp_strength"]),
   57|             "atr": float(bar.features["atr"]),
   58|             "retest_depth": float(bar.features["retest_depth"]),
   59|             "double_sweep": float(bar.features["double_sweep"]),
   60|             "candles_since_sweep": float(bar.features["candles_since_sweep"]),
   61|             "sweep_detected": float(bar.features["sweep_detected"]),
   62|         }
   63|         trade_id = f"offline:{bar.bar_index}"
   64|         native = crt_compute(
   65|             trade_id,
   66|             feat,
   67|             context={"score_component_weights": self._weights},
   68|         )
   69|         if not isinstance(native, dict):
   70|             raise TypeError(f"crt_engine.compute must return dict, got {type(native)}")
   71|         return native
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.substrate:require_feature_keys  src/research/model_runners/substrate.py:161  `def require_feature_keys(`
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`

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


============================== PACKET B-0263 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0263 (tier B) - root research.model_runners.adapters.decision:DecisionAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.decision] (authority: src/research/model_runners/adapters/decision.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-4 approval adapter (A4) — fusion evidence -> DecisionEngine.evaluate.
  - Closes the largest observability hole in the harness: ``fusion_compute`` deliberately stops BEFORE Stage 4, so the actual approve/reject decision — the thing the whole spine exists to produce — had no offline surface.
  - Call shape is copied from the live spine (``core/engine_runner.py:1011-1050``):
  - p_win = gaussian engine score <- MIAR-flagged drift, see below feature_cluster_similarity = {valid: zone.passed, score: zone.score} fusion = {candle_polarity, weak_component: 1 - fusion.final_score} score = fusion final_score
  - TWO DECLARED DIVERGENCES from the live call (both recorded in artifact_info, neither silent):
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DecisionAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.decision:DecisionAdapter.score_bar  (src/research/model_runners/adapters/decision.py:107-161)
  107|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  108|         fused = self._fusion.score_bar(bar)
  109|         components = fused.get("component_native")
  110|         if not isinstance(components, dict):
  111|             raise RuntimeError(
  112|                 "fusion_compute did not return component_native; cannot build "
  113|                 "DecisionEngine inputs without inventing them"
  114|             )
  115| 
  116|         gaussian = components.get("ema_momentum_kernel")
  117|         if not isinstance(gaussian, dict) or "score" not in gaussian:
  118|             raise RuntimeError("ema_momentum_kernel component missing 'score' for p_win")
  119|         p_win = float(gaussian["score"])
  120| 
  121|         zone = components.get("feature_cluster_similarity")
  122|         if not isinstance(zone, dict) or "score" not in zone or "passed" not in zone:
  123|             raise RuntimeError(
  124|                 "feature_cluster_similarity component missing 'score'/'passed' for feature_cluster_similarity context"
  125|             )
  126|         zone_ctx = {"valid": bool(zone["passed"]), "score": float(zone["score"])}
  127| 
  128|         if "final_score" not in fused:
  129|             raise RuntimeError("fusion result missing 'final_score'")
  130|         final_score = float(fused["final_score"])
  131| 
  132|         rr = components.get("candle_commitment")
  133|         if not isinstance(rr, dict) or "score" not in rr:
  134|             raise RuntimeError("candle_commitment component missing 'score' for candle_polarity")
  135|         fusion_ctx = {
  136|             "candle_polarity": float(rr["score"]),  # audit only, not read by evaluate
  137|             "weak_component": max(0.0, 1.0 - final_score),
  138|         }
  139| 
  140|         result = self._engine.evaluate(
  141|             score=final_score,
  142|             p_win=p_win,
  143|             feature_cluster_similarity=zone_ctx,
  144|             fusion=fusion_ctx,
  145|             config=self._decision_cfg,
  146|         )
  147|         if not isinstance(result, dict):
  148|             raise TypeError(
  149|                 f"DecisionEngine.evaluate must return dict, got {type(result).__name__}"
  150|             )
  151| 
  152|         out = dict(result)
  153|         # Inputs echoed so a decision is reproducible from its own record.
  154|         out["input_final_score"] = final_score
  155|         out["input_p_win"] = p_win
  156|         out["input_zone_valid"] = zone_ctx["valid"]
  157|         out["input_zone_score"] = zone_ctx["score"]
  158|         out["input_weak_component"] = fusion_ctx["weak_component"]
  159|         out["p_win_source"] = "gaussian.score"
  160|         out["semantic"] = "stage4_approval_decision"
  161|         return out

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10], ?.score_bar[17]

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


============================== PACKET B-0264 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0264 (tier B) - root research.model_runners.adapters.dual_engine:_DualEngineAdapterBase.__init__
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.dual_engine] (authority: src/research/model_runners/adapters/dual_engine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-1 dual-engine adapters: regime / trap / breakout (A1-A3).
  - These three wrap the module-level functions in ``core.engine_runner`` (``detect_regime``, ``trap_engine``, ``breakout_engine``) that the live spine calls at :839 and :953-954. All three read ``engine_runner.dual_engine``.
  - STRICTNESS NOTE (deliberate divergence from the wrapped engines) --------------------------------------------------------------- The production functions read features with ``features.get(name)`` wrapped in ``_safe_float(..., 0.0)`` — a **missing feature silently becomes 0.0**, which would make an offline observation quietly wrong rather than loudly broken. These adapters therefore require their input keys STRICTLY before delegating. The engines' own config reads are already strict (``_cfg_require``).
  - This is observation only: the wrapped functions are called unmodified, so the numbers are the production numbers. Authority: research only (CLAUDE.md §6.5).
  [research.model_runners.require_config] (authority: src/research/model_runners/require_config.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Strict config accessors for model_runners — single source of truth only.
  - No soft-get. No defaults. Missing keys raise KeyError with a full path.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _DualEngineAdapterBase.__init__ -> require_section -> require_key
- Called from: research.model_runners.adapters.bitnet:BitNetAdapter.__init__, research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.__init__, research.model_runners.adapters.crt_structure_rule_score:CrtScoreAdapter.__init__, research.model_runners.adapters.decision:DecisionAdapter.__init__, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.dual_engine:_DualEngineAdapterBase.__init__  (src/research/model_runners/adapters/dual_engine.py:36-66)
   36|     def __init__(self, *, contract: ModelContract, prod_config: dict[str, Any]):
   37|         self.contract = contract
   38|         er = require_section(prod_config, "engine_runner")
   39|         dual = require_key(er, "dual_engine", path="engine_runner")
   40|         if not isinstance(dual, Mapping):
   41|             raise KeyError(
   42|                 "engine_runner.dual_engine must be a mapping, "
   43|                 f"got {type(dual).__name__}"
   44|             )
   45|         # Fail fast on every key the wrapped engine will require, at construction
   46|         # time rather than on the first bar.
   47|         for key in self.DUAL_KEYS:
   48|             require_key(dual, key, path="engine_runner.dual_engine")
   49|         self._dual_cfg = dict(dual)
   50| 
   51|         self.config_sections_read = ["engine_runner"]
   52|         self.config_keys_read = [
   53|             f"engine_runner.dual_engine.{k}" for k in self.DUAL_KEYS
   54|         ]
   55|         self.artifact_info = {
   56|             "path": None,
   57|             "serve": self.contract.entry_point,
   58|             "dual_engine_thresholds": {
   59|                 k: self._dual_cfg[k] for k in self.DUAL_KEYS
   60|             },
   61|             "strict_feature_keys": list(self.FEATURE_KEYS),
   62|             "note": (
   63|                 "adapter requires feature keys strictly; the wrapped engine "
   64|                 "itself would silently default a missing feature to 0.0"
   65|             ),
   66|         }

### research.model_runners.require_config:require_section  (src/research/model_runners/require_config.py:25-33)
   25| def require_section(config: Mapping[str, Any], section: str) -> Mapping[str, Any]:
   26|     """Return top-level production config section; must be a mapping."""
   27|     value = require_key(config, section, path="")
   28|     if not isinstance(value, Mapping):
   29|         raise KeyError(
   30|             f"production config section '{section}' must be a mapping, "
   31|             f"got {type(value).__name__}"
   32|         )
   33|     return value

### research.model_runners.require_config:require_key  (src/research/model_runners/require_config.py:13-22)
   13| def require_key(mapping: Mapping[str, Any], key: str, *, path: str) -> Any:
   14|     """Return mapping[key] or raise KeyError('missing production config: path.key')."""
   15|     if not isinstance(mapping, Mapping):
   16|         raise KeyError(
   17|             f"expected mapping at '{path}', got {type(mapping).__name__}"
   18|         )
   19|     if key not in mapping:
   20|         loc = f"{path}.{key}" if path else key
   21|         raise KeyError(f"missing production config: {loc}")
   22|     return mapping[key]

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


============================== PACKET B-0265 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0265 (tier B) - root research.model_runners.adapters.dual_engine:RegimeAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.dual_engine] (authority: src/research/model_runners/adapters/dual_engine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-1 dual-engine adapters: regime / trap / breakout (A1-A3).
  - These three wrap the module-level functions in ``core.engine_runner`` (``detect_regime``, ``trap_engine``, ``breakout_engine``) that the live spine calls at :839 and :953-954. All three read ``engine_runner.dual_engine``.
  - STRICTNESS NOTE (deliberate divergence from the wrapped engines) --------------------------------------------------------------- The production functions read features with ``features.get(name)`` wrapped in ``_safe_float(..., 0.0)`` — a **missing feature silently becomes 0.0**, which would make an offline observation quietly wrong rather than loudly broken. These adapters therefore require their input keys STRICTLY before delegating. The engines' own config reads are already strict (``_cfg_require``).
  - This is observation only: the wrapped functions are called unmodified, so the numbers are the production numbers. Authority: research only (CLAUDE.md §6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeAdapter.score_bar -> TrapAdapter.score_bar [i] -> BreakoutAdapter.score_bar [i] -> _flatten_meta -> _DualEngineAdapterBase._require [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.dual_engine:RegimeAdapter.score_bar  (src/research/model_runners/adapters/dual_engine.py:83-106)
   83|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   84|         feat = self._require(bar.features)
   85|         label = detect_regime(dict(bar.features), self._dual_cfg)
   86|         if not isinstance(label, str):
   87|             raise TypeError(
   88|                 f"detect_regime must return str, got {type(label).__name__}"
   89|             )
   90|         # No "score" key: a regime label is not a score (R6 contract rule —
   91|         # do not synthesise a numeric the model does not emit). The raw inputs
   92|         # and thresholds are emitted so degeneracy (F-061) is directly visible.
   93|         return {
   94|             "regime": label,
   95|             "ema_spread": feat["ema_spread"],
   96|             "momentum_score": feat["momentum_score"],
   97|             "volatility_ratio": feat["volatility_ratio"],
   98|             "trend_strength_threshold": float(
   99|                 self._dual_cfg["trend_strength_threshold"]
  100|             ),
  101|             "momentum_threshold": float(self._dual_cfg["momentum_threshold"]),
  102|             "range_volatility_threshold": float(
  103|                 self._dual_cfg["range_volatility_threshold"]
  104|             ),
  105|             "semantic": "regime_label",
  106|         }

### research.model_runners.adapters.dual_engine:TrapAdapter.score_bar  (src/research/model_runners/adapters/dual_engine.py:115-122)
  115|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  116|         self._require(bar.features)
  117|         native = trap_engine(dict(bar.features), self._dual_cfg)
  118|         if not isinstance(native, dict):
  119|             raise TypeError(
  120|                 f"trap_engine must return dict, got {type(native).__name__}"
  121|             )
  122|         return _flatten_meta(native)

### research.model_runners.adapters.dual_engine:BreakoutAdapter.score_bar  (src/research/model_runners/adapters/dual_engine.py:131-138)
  131|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  132|         self._require(bar.features)
  133|         native = breakout_engine(dict(bar.features), self._dual_cfg)
  134|         if not isinstance(native, dict):
  135|             raise TypeError(
  136|                 f"breakout_engine must return dict, got {type(native).__name__}"
  137|             )
  138|         return _flatten_meta(native)

### research.model_runners.adapters.dual_engine:_flatten_meta  (src/research/model_runners/adapters/dual_engine.py:141-153)
  141| def _flatten_meta(native: dict[str, Any]) -> dict[str, Any]:
  142|     """Lift the engines' nested ``meta`` dict to ``meta_*`` scalars for CSV.
  143| 
  144|     Pure reshaping of values the engine already returned — no new quantities.
  145|     """
  146|     out: dict[str, Any] = {}
  147|     for k, v in native.items():
  148|         if k == "meta" and isinstance(v, Mapping):
  149|             for mk, mv in v.items():
  150|                 out[f"meta_{mk}"] = mv
  151|         else:
  152|             out[k] = v
  153|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- core.engine_runner:detect_regime  src/core/engine_runner.py:204  `def detect_regime(features: dict, cfg: dict) -> str:`
- core.engine_runner:trap_engine  src/core/engine_runner.py:249  `def trap_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:breakout_engine  src/core/engine_runner.py:225  `def breakout_engine(features: dict, cfg: dict) -> dict:`
- research.model_runners.substrate:require_feature_keys  src/research/model_runners/substrate.py:161  `def require_feature_keys(`
TRIVIAL (omitted, <= 4 lines): _DualEngineAdapterBase._require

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


============================== PACKET B-0266 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0266 (tier B) - root research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.envelope_net] (authority: src/research/model_runners/adapters/envelope_net.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - EnvelopeNet offline adapter — requires --artifact (bundle dir or envelope_bundle.json).
  - Uses 38-dim LEGACY feature order (TN_ENV_CLEAN_L2 / ENV_OFFLINE_TRAIN_V1). Does not depend on production fusion flags.
  [research.model_runners.schema_resolver] (authority: src/research/model_runners/schema_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single live->trained feature-schema authority for model_runners (R1).
  - Problem this closes ------------------- Before this module three adapters each answered "which features was this model trained on, and in what order?" independently:
  - * ``rr_trained`` — a local ``_v3_order_from_v4()`` with hardcoded rename literals * ``envelope`` — ``research.clean_labels.builder.LEGACY_FEATURE_NAMES`` * ``nb_outcome_classifier`` — ``meta['feature_schema_resolved']`` via ``gaussian_schema_contract``
  - Two of those produce a **38-name** order that disagree on NAMING (``rr_trained`` renames ``macd_hist_z``->``macd_hist`` and ``candle_range``->``wick_size``; ``envelope`` keeps the live v4 names). Same dimension, different convention, no shared authority — so "which schema is this artifact?" was only answerable by opening and diffing JSON.
  - Contract -------- 1. A schema is identified by a stable ``schema_id`` (see ``SCHEMA_REGISTRY``) or is **declared by the artifact itself** (``resolve_declared``). 2. Every trained name resolves to a live canonical name. The alias table is ``features.feature_schema.SCHEMA_V3_ALIASES`` — the single alias authority. This module never defines its own rename literals. 3. Vectors are built **by name, in trained order** (never positional slicing of the ambient live vector, never zero-fill, never pad/truncate). 4. No defaults anywhere: an unknown ``schema_id``, an unresolvable trained name, a duplicate
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EnvelopeNetAdapter.score_bar -> ResolvedSchema.build_vector [i]
- Called from: research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.score_bar, research.model_runners.adapters.rr_trained:RRTrainedAdapter.score_bar
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.score_bar  (src/research/model_runners/adapters/envelope_net.py:68-79)
   68|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   69|         # Name-anchored trained order via the single schema authority (R1).
   70|         vec = self._schema.build_vector(bar.features)
   71|         preds = predict_heads(self._models, vec)
   72|         out = dict(preds)
   73|         # CONTRACT RULE (R6, enforced by tests/test_model_runners_contract_rules.py):
   74|         # an adapter must NOT synthesise a composite it was not trained to emit.
   75|         # EnvelopeNet has four independent heads and no composite head, so no
   76|         # "score" key is produced. Averaging them would be an invented quantity.
   77|         out["semantic"] = "envelope_heads_observe"
   78|         out["feature_dim"] = self._schema.dim
   79|         return out

### research.model_runners.schema_resolver:ResolvedSchema.build_vector  (src/research/model_runners/schema_resolver.py:163-182)
  163|     def build_vector(self, features: Mapping[str, float]) -> list[float]:
  164|         """Name-anchored extraction in trained order. Missing key raises."""
  165|         vec: list[float] = []
  166|         for live in self.live_names:
  167|             if live not in features:
  168|                 raise SchemaResolutionError(
  169|                     f"{self.schema_id}: live feature dict missing {live!r} "
  170|                     f"required by the trained order. No zero-fill."
  171|                 )
  172|             try:
  173|                 vec.append(float(features[live]))
  174|             except (TypeError, ValueError) as exc:
  175|                 raise SchemaResolutionError(
  176|                     f"{self.schema_id}: feature {live!r} not coercible to float: {exc}"
  177|                 ) from exc
  178|         if len(vec) != self.dim:
  179|             raise SchemaResolutionError(
  180|                 f"{self.schema_id}: built {len(vec)} values, expected {self.dim}"
  181|             )
  182|         return vec
STUBS (callees outside this flow - signature + first docstring line only)
- research.envelope_offline.shadow:predict_heads  src/research/envelope_offline/shadow.py:106  `def predict_heads(models: dict[str, Any], feature_vector: list[float] | np.ndarray) -> dict[str, float]:`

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


============================== PACKET B-0267 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0267 (tier B) - root research.model_runners.runner:run_model
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.bitnet] (authority: src/research/model_runners/adapters/bitnet.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BitNet hard-reject gate adapter (off-spine observe; does not flip use_bitnet).
  [research.model_runners.adapters.crt_state_machine] (authority: src/research/model_runners/adapters/crt_state_machine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Full CRTEngine state machine on sequential candles (not fusion crt_structure_rule_score).
  [research.model_runners.adapters.execution_plan] (authority: src/research/model_runners/adapters/execution_plan.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-5 execution-plan adapter (A5) — the full candle -> executable-trade chain.
  - RETRACTION NOTE (2026-07-29) --------------------------- This adapter was previously registered BLOCKED_BY_DESIGN on the reasoning that "ExecutionPlanner does not produce SL/TP/RR". That statement is true of ``ExecutionPlannerV1_2.plan()`` **in isolation**, but it described a COMPONENT and presented it as the PIPELINE. The composition that yields a complete executable trade lives in ``src/runtime/live_engine_hook.py`` ``process()``:
  - :860 trade_plan = planner.plan(engine_outputs, engine_input, trade_context) :891 _crt = compute_crt_levels(entry, direction, low, high, atr, ...) :902 trade_plan["stop_loss"] / ["take_profit_1"] / ["take_profit_2"] :914 trade_plan["rr_ratio"] = |TP1 - entry| / |entry - SL| <- TRUE geometric RR :919 trade_plan["rr_source"] = "sl_tp_geometry" :923 trade_plan["position_size_hint"] = (balance * risk_pct/100) / risk_dist
  - This adapter mirrors that exact order. The second original objection — "selected_direction requires RegimeGovernor, so this means re-implementing EngineRunner.run()" — was also overstated: the governor's *selection* step is a pure deterministic function of (regime, dual_results) with no state (``core/regime_governor.py:214-246``); only its ``allow`` decision uses the rolling-percentile / daily-quota machinery, which this adapter does not need.
  - DECLARED DIVERGENCES from the live path (all surfaced in ``artifact_info``; none silent) --------------------------------------------------------------------------------------- 1. ``account_balance`` is read from ``execution_planner.default_account_balance`` (a declared config constant), NOT from a live portfolio/broker balance. 2. ``UltronRiskGate`` is NOT invoked — this adapter stops at the trade plan, which is the object Ultron consumes. No approval is implied. 3. No MT5 / order placement of any kind. 4. RegimeGovernor's ``allow`` gate (percentile band + daily quota) is not applied; only it
  [research.model_runners.adapters.rr_trained] (authority: src/research/model_runners/adapters/rr_trained.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - OFF-spine trained RR (NanoInference rr_model.json) — observe-only.
  - Not the live fusion RR slot (that is candle polarity). F-038 rr_fusion disabled.
  - Schema handling (R1/A8): the trained order comes from ``research.model_runners.schema_resolver`` — the single live->trained authority — selected by the artifact's OWN declared ``feature_schema``. Both generations are supported (v3 38-dim ``canonical_38`` and v4 39-dim ``canonical_39``); an undeclared or unknown schema raises rather than assuming one.
  [research.model_runners.adapters.tradenet] (authority: src/research/model_runners/adapters/tradenet.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TradeNet v2 observe adapter (UNWIRED on spine; requires --artifact).
  [research.model_runners.schema_resolver] (authority: src/research/model_runners/schema_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single live->trained feature-schema authority for model_runners (R1).
  - Problem this closes ------------------- Before this module three adapters each answered "which features was this model trained on, and in what order?" independently:
  - * ``rr_trained`` — a local ``_v3_order_from_v4()`` with hardcoded rename literals * ``envelope`` — ``research.clean_labels.builder.LEGACY_FEATURE_NAMES`` * ``nb_outcome_classifier`` — ``meta['feature_schema_resolved']`` via ``gaussian_schema_contract``
  - Two of those produce a **38-name** order that disagree on NAMING (``rr_trained`` renames ``macd_hist_z``->``macd_hist`` and ``candle_range``->``wick_size``; ``envelope`` keeps the live v4 names). Same dimension, different convention, no shared authority — so "which schema is this artifact?" was only answerable by opening and diffing JSON.
  - Contract -------- 1. A schema is identified by a stable ``schema_id`` (see ``SCHEMA_REGISTRY``) or is **declared by the artifact itself** (``resolve_declared``). 2. Every trained name resolves to a live canonical name. The alias table is ``features.feature_schema.SCHEMA_V3_ALIASES`` — the single alias authority. This module never defines its own rename literals. 3. Vectors are built **by name, in trained order** (never positional slicing of the ambient live vector, never zero-fill, never pad/truncate). 4. No defaults anywhere: an unknown ``schema_id``, an unresolvable trained name, a duplicate
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionPlanAdapter.__init__ -> BitNetAdapter.__init__ [i] -> TradeNetAdapter.__init__ [i] -> RRTrainedAdapter.__init__ [i] -> resolve_named -> ResolvedSchema.assert_model_width [i] -> ResolvedSchema.to_manifest [i] -> CrtStateMachineAdapter.__init__ [i]
- Called from: research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.__init__, research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.__init__, research.model_runners.adapters:build_adapter
KNOWN (already recorded - do NOT re-report these):
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__  (src/research/model_runners/adapters/execution_plan.py:113-199)
  113|     def __init__(
  114|         self,
  115|         *,
  116|         contract: ModelContract,
  117|         prod_config: dict[str, Any],
  118|         instrument: str,
  119|         repo_root: Path,
  120|     ):
  121|         self.contract = contract
  122|         self._instrument = instrument
  123| 
  124|         ep = require_section(prod_config, "execution_planner")
  125|         self._balance = float(
  126|             require_key(ep, "default_account_balance", path="execution_planner")
  127|         )
  128|         self._risk_percent = float(
  129|             require_key(ep, "risk_percent", path="execution_planner")
  130|         )
  131|         require_key(ep, "precision_default", path="execution_planner")
  132| 
  133|         # GateIntelligence thresholds are merged into the planner config live
  134|         # (live_engine_hook :843-846) — mirror that, strictly.
  135|         require_section(prod_config, "gate_intelligence")
  136|         # EPIC-84: same assembler as the live hook (adds the CRT-resolved breakout threshold,
  137|         # which the planner used to take from its DEFAULT_CONFIG).
  138|         from config_layer.execution_planner import planner_config_from_production
  139|         self._planner_cfg: dict[str, Any] = planner_config_from_production(
  140|             prod_config, instrument)
  141|         self._planner = ExecutionPlannerV1_2(self._planner_cfg)
  142| 
  143|         crt = require_section(prod_config, "crt_engine")
  144|         self._sl_atr_buffer = float(
  145|             require_key(crt, "sl_atr_buffer", path="crt_engine")
  146|         )
  147|         self._crt_cfg = dict(crt)
  148| 
  149|         er = require_section(prod_config, "engine_runner")
  150|         dual = require_key(er, "dual_engine", path="engine_runner")
  151|         if not isinstance(dual, dict):
  152|             raise KeyError("engine_runner.dual_engine must be a mapping")
  153|         for key in _DUAL_KEYS:
  154|             require_key(dual, key, path="engine_runner.dual_engine")
  155|         self._dual_cfg = dict(dual)
  156| 
  157|         self._decision = DecisionAdapter(
  158|             contract=get_contract("decision"),
  159|             prod_config=prod_config,
  160|             instrument=instrument,
  161|             repo_root=repo_root,
  162|         )
  163| 
  164|         sections = sorted(
  165|             set(self._decision.config_sections_read)
  166|             | {"execution_planner", "gate_intelligence", "crt_engine", "engine_runner"}
  167|         )
  168|         self.config_sections_read = sections
  169|         self.config_keys_read = list(self._decision.config_keys_read) + [
  170|             "execution_planner.default_account_balance",
  171|             "execution_planner.risk_percent",
  172|             "execution_planner.precision_default",
  173|             "crt_engine.sl_atr_buffer",
  174|             "crt_engine.tp1_atr_multiplier(+per-intent)",
  175|             "crt_engine.tp2_atr_multiplier",
  176|         ] + [f"engine_runner.dual_engine.{k}" for k in _DUAL_KEYS]
  177| 
  178|         self.artifact_info = {
  179|             "path": None,
  180|             "serve": "config_layer.execution_planner.ExecutionPlannerV1_2.plan",
  181|             "mirrors": "src/runtime/live_engine_hook.py process() :860-926",
  182|             "account_balance_source": "execution_planner.default_account_balance",
  183|             "account_balance_value": self._balance,
  184|             "risk_percent": self._risk_percent,
  185|             "sl_atr_buffer": self._sl_atr_buffer,
  186|             "ultron_risk_gate_invoked": False,
  187|             "regime_governor_allow_gate_applied": False,
  188|             "direction_source": (
  189|                 "RegimeGovernor stateless selection rule reproduced "
  190|                 "(regime_governor.py:214-246); allow-gate NOT applied"
  191|             ),
  192|             "declared_divergences": [
  193|                 "balance is a config constant, not a live portfolio read",
  194|                 "UltronRiskGate not invoked (adapter stops at the trade plan)",
  195|                 "no MT5 / order placement",
  196|                 "RegimeGovernor percentile+quota allow-gate not applied",
  197|             ],
  198|             "spine_active": False,
  199|         }

### research.model_runners.adapters.bitnet:BitNetAdapter.__init__  (src/research/model_runners/adapters/bitnet.py:13-35)
   13|     def __init__(self, *, contract: ModelContract, prod_config: dict[str, Any]):
   14|         self.contract = contract
   15|         # bitnet_score loads composition/model.json via production façade — no CLI artifact.
   16|         # Document prod flag without mutating it.
   17|         from research.model_runners.require_config import require_section, require_key
   18| 
   19|         crt = require_section(prod_config, "crt_engine")
   20|         use_bitnet = require_key(crt, "use_bitnet", path="crt_engine")
   21|         thr = require_key(crt, "bitnet_main_threshold", path="crt_engine")
   22|         self._threshold = float(thr)
   23|         self._use_bitnet_prod = bool(use_bitnet)
   24|         self.config_sections_read = ["crt_engine"]
   25|         self.config_keys_read = [
   26|             "crt_engine.use_bitnet",
   27|             "crt_engine.bitnet_main_threshold",
   28|         ]
   29|         self.artifact_info = {
   30|             "path": "model.json",
   31|             "serve": "bitnet.bitnet_inference.bitnet_score",
   32|             "use_bitnet_prod": self._use_bitnet_prod,
   33|             "bitnet_main_threshold": self._threshold,
   34|             "note": "observe-only; does not enable production gate",
   35|         }

### research.model_runners.adapters.tradenet:TradeNetAdapter.__init__  (src/research/model_runners/adapters/tradenet.py:14-55)
   14|     def __init__(
   15|         self,
   16|         *,
   17|         contract: ModelContract,
   18|         prod_config: dict[str, Any],
   19|         artifact: Path,
   20|         instrument: str,
   21|     ):
   22|         self.contract = contract
   23|         _ = prod_config
   24|         if not artifact.is_file():
   25|             raise FileNotFoundError(f"TradeNet artifact missing: {artifact}")
   26|         # Fail closed on schema dim before TradeNetV2 silent missing-mode.
   27|         import json
   28| 
   29|         from features.feature_schema import CANONICAL_FEATURE_DIM
   30| 
   31|         envelope = json.loads(artifact.read_text(encoding="utf-8"))
   32|         if "feature_dim" not in envelope:
   33|             raise KeyError(f"TradeNet envelope missing feature_dim: {artifact}")
   34|         env_dim = int(envelope["feature_dim"])
   35|         if env_dim != CANONICAL_FEATURE_DIM:
   36|             raise RuntimeError(
   37|                 f"TradeNet schema_mismatch: envelope feature_dim={env_dim} != "
   38|                 f"CANONICAL_FEATURE_DIM={CANONICAL_FEATURE_DIM} ({artifact}). "
   39|                 "Refuse silent truncate/pad."
   40|             )
   41|         self._model = TradeNetV2(model_path=artifact, instrument=instrument)
   42|         if self._model._mode == "missing":
   43|             raise RuntimeError(
   44|                 f"TradeNetV2 failed to load artifact {artifact} "
   45|                 f"(mode=missing after dim check passed)."
   46|             )
   47|         self.config_sections_read = []
   48|         self.config_keys_read = []
   49|         self.artifact_info = {
   50|             "path": str(artifact),
   51|             "sha256": sha256_file(artifact),
   52|             "mode": self._model._mode,
   53|             "schema_version": self._model.schema_version,
   54|             "spine_active": False,
   55|         }

### research.model_runners.adapters.rr_trained:RRTrainedAdapter.__init__  (src/research/model_runners/adapters/rr_trained.py:113-175)
  113|     def __init__(
  114|         self,
  115|         *,
  116|         contract: ModelContract,
  117|         prod_config: dict[str, Any],
  118|         artifact: Path,
  119|     ):
  120|         self.contract = contract
  121|         er = require_section(prod_config, "engine_runner")
  122|         rr_fusion = require_key(er, "rr_fusion", path="engine_runner")
  123|         if not isinstance(rr_fusion, dict):
  124|             raise KeyError("engine_runner.rr_fusion must be a mapping")
  125|         enabled = require_key(rr_fusion, "enabled", path="engine_runner.rr_fusion")
  126|         model_path_cfg = require_key(
  127|             rr_fusion, "model_path", path="engine_runner.rr_fusion"
  128|         )
  129|         if not artifact.is_file():
  130|             raise FileNotFoundError(f"rr_trained artifact missing: {artifact}")
  131| 
  132|         # Artifact must declare its own schema — no assumed generation.
  133|         bundle = json.loads(artifact.read_text(encoding="utf-8"))
  134|         declared = bundle.get("feature_schema")
  135|         if not declared:
  136|             raise SchemaResolutionError(
  137|                 f"rr_trained artifact {artifact} does not declare 'feature_schema'. "
  138|                 f"Cannot infer the trained generation — refusing to guess. "
  139|                 f"Known: {sorted(_ARTIFACT_SCHEMA_TO_ID)}"
  140|             )
  141|         if not isinstance(declared, str):
  142|             raise SchemaResolutionError(
  143|                 f"rr_trained artifact 'feature_schema' must be a schema-name string, "
  144|                 f"got {type(declared).__name__}"
  145|             )
  146|         if declared not in _ARTIFACT_SCHEMA_TO_ID:
  147|             raise SchemaResolutionError(
  148|                 f"rr_trained artifact declares feature_schema={declared!r}, which "
  149|                 f"maps to no known trained schema. Known: "
  150|                 f"{sorted(_ARTIFACT_SCHEMA_TO_ID)}"
  151|             )
  152|         self._schema = resolve_named(_ARTIFACT_SCHEMA_TO_ID[declared])
  153| 
  154|         self._engine = NanoInferenceEngine.load(str(artifact))
  155|         model_n = int(getattr(self._engine, "n_features", len(self._engine.W)))
  156|         self._schema.assert_model_width(model_n)
  157| 
  158|         self.config_sections_read = ["engine_runner"]
  159|         self.config_keys_read = [
  160|             "engine_runner.rr_fusion.enabled",
  161|             "engine_runner.rr_fusion.model_path",
  162|         ]
  163|         self.artifact_info = {
  164|             "path": str(artifact),
  165|             "sha256": sha256_file(artifact),
  166|             "config_model_path": str(model_path_cfg),
  167|             "rr_fusion_enabled_prod": bool(enabled),
  168|             "model_n_features": model_n,
  169|             "artifact_declared_schema": declared,
  170|             "artifact_schema_version": bundle.get("schema_version"),
  171|             "zero_indices_count": len(self._engine.zero_indices or ()),
  172|             "effective_dof": model_n - len(self._engine.zero_indices or ()),
  173|             "spine_active": False,
  174|             **self._schema.to_manifest(),
  175|         }

### research.model_runners.schema_resolver:resolve_named  (src/research/model_runners/schema_resolver.py:281-288)
  281| def resolve_named(schema_id: str) -> ResolvedSchema:
  282|     """Return a fixed registered schema by id. Unknown id raises (no default)."""
  283|     if schema_id not in SCHEMA_REGISTRY:
  284|         known = ", ".join(sorted(SCHEMA_REGISTRY))
  285|         raise SchemaResolutionError(
  286|             f"unknown trained_schema_id={schema_id!r}. Known: {known}"
  287|         )
  288|     return SCHEMA_REGISTRY[schema_id]

### research.model_runners.schema_resolver:ResolvedSchema.assert_model_width  (src/research/model_runners/schema_resolver.py:184-191)
  184|     def assert_model_width(self, model_n_features: int) -> None:
  185|         """Fail closed when the artifact's width disagrees with this schema."""
  186|         if int(model_n_features) != self.dim:
  187|             raise SchemaResolutionError(
  188|                 f"{self.schema_id}: model n_features={model_n_features} != "
  189|                 f"schema dim={self.dim}. Refusing silent pad/truncate — the "
  190|                 f"artifact was trained on a different schema generation."
  191|             )

### research.model_runners.schema_resolver:ResolvedSchema.to_manifest  (src/research/model_runners/schema_resolver.py:193-200)
  193|     def to_manifest(self) -> dict:
  194|         """Machine-readable stamp for RunManifest.artifact (A8)."""
  195|         return {
  196|             "trained_schema_id": self.schema_id,
  197|             "trained_schema_source": self.source,
  198|             "trained_schema_dim": self.dim,
  199|             "trained_schema_renames": self.renames,
  200|         }

### research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.__init__  (src/research/model_runners/adapters/crt_state_machine.py:19-113)
   19|     def __init__(
   20|         self,
   21|         *,
   22|         contract: ModelContract,
   23|         prod_config: dict[str, Any],
   24|         instrument: str,
   25|         ohlcv_csv: Path,
   26|         emit: str,
   27|     ):
   28|         self.contract = contract
   29|         if emit not in ("events", "all"):
   30|             raise ValueError("--emit must be 'events' or 'all' for crt_state_machine")
   31|         self._emit = emit
   32| 
   33|         # Load CRTConfig from production overrides (avoid bare ConfigBuilder.build()).
   34|         require_section(prod_config, "crt_engine")
   35|         require_section(prod_config, "params")
   36|         # ConfigBuilder.from_existing or build with instrument + prod overrides.
   37|         # Use get_prod_config path via production_config if available.
   38|         from config_layer.production_config import load_prod_config_from_registry
   39|         from config_layer.production_config import get_active_version
   40| 
   41|         version = get_active_version()
   42|         # Prefer explicit version matching loaded JSON if stamped.
   43|         if "version" in prod_config:
   44|             version = str(prod_config["version"])
   45|         crt_cfg = load_prod_config_from_registry(version, instrument)
   46|         self._engine = CRTEngine.from_production(crt_cfg, version)
   47| 
   48|         # Seed range from first N candles of the CSV (engine requires initialise_range).
   49|         df = pd.read_csv(ohlcv_csv)
   50|         cols = {c.lower(): c for c in df.columns}
   51|         # minimal normalize
   52|         rename = {}
   53|         for want in ("timestamp", "open", "high", "low", "close", "volume"):
   54|             if want in cols:
   55|                 rename[cols[want]] = want
   56|         df = df.rename(columns=rename)
   57|         if "timestamp" not in df.columns:
   58|             raise ValueError("crt_state_machine seed CSV missing timestamp")
   59|         df["timestamp"] = pd.to_datetime(df["timestamp"])
   60| 
   61|         # R3: seed width is config-driven, not a magic number (§6.5 — behavioural
   62|         # constants live in config). Strict read; no default.
   63|         mr = require_section(prod_config, "model_runners")
   64|         csm = require_key(mr, "crt_state_machine", path="model_runners")
   65|         if not isinstance(csm, dict):
   66|             raise KeyError(
   67|                 "model_runners.crt_state_machine must be a mapping, "
   68|                 f"got {type(csm).__name__}"
   69|             )
   70|         seed_n = int(require_key(csm, "seed_bars", path="model_runners.crt_state_machine"))
   71|         if seed_n < 1:
   72|             raise ValueError(
   73|                 f"model_runners.crt_state_machine.seed_bars must be >= 1, got {seed_n}"
   74|             )
   75|         if len(df) < seed_n + 10:
   76|             raise RuntimeError(
   77|                 f"crt_state_machine needs >= {seed_n + 10} candles, have {len(df)}"
   78|             )
   79|         candles: list[Candle] = []
   80|         for i, row in df.iloc[:seed_n].iterrows():
   81|             candles.append(
   82|                 Candle(
   83|                     timestamp=pd.Timestamp(row["timestamp"]).to_pydatetime(),
   84|                     open=float(row["open"]),
   85|                     high=float(row["high"]),
   86|                     low=float(row["low"]),
   87|                     close=float(row["close"]),
   88|                     volume=float(row["volume"]),
   89|                     index=int(i),
   90|                 )
   91|             )
   92|         self._engine.initialise_range(candles, htf_candle_id="offline", session="LONDON")
   93|         self._bar_i = seed_n
   94|         self._seed_n = seed_n
   95| 
   96|         self.config_sections_read = ["crt_engine", "params", "model_runners"]
   97|         self.config_keys_read = [
   98|             "crt_engine.* via load_prod_config_from_registry",
   99|             "model_runners.crt_state_machine.seed_bars",
  100|         ]
  101|         self.artifact_info = {
  102|             "path": None,
  103|             "seed_bars": seed_n,
  104|             "emit": emit,
  105|             "instrument": instrument,
  106|             "config_version": version,
  107|         }
  108|         # R4: the former timestamp->row index (a SECOND full parse of the same CSV
  109|         # the runner's substrate already loaded) is removed. Ingestion order is the
  110|         # adapter's own contract (chronological, enforced below), so the engine's
  111|         # own monotonic counter is the single index authority — matching
  112|         # process_candle()'s "[PATCH 4] Auto-assign candle index" behaviour.
  113|         self._last_ts: str | None = None
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.require_config:require_section  src/research/model_runners/require_config.py:25  `def require_section(config: Mapping[str, Any], section: str) -> Mapping[str, Any]:`  - Return top-level production config section; must be a mapping.
- research.model_runners.require_config:require_key  src/research/model_runners/require_config.py:13  `def require_key(mapping: Mapping[str, Any], key: str, *, path: str) -> Any:`  - Return mapping[key] or raise KeyError('missing production config: path.key').
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- research.model_runners.adapters.decision:DecisionAdapter.__init__  src/research/model_runners/adapters/decision.py:55  `def __init__(`
- research.model_runners.contracts:get_contract  src/research/model_runners/contracts.py:547  `def get_contract(model_id: str) -> ModelContract:`
- training.trade_net_v2:TradeNetV2.__init__  src/training/trade_net_v2.py:83  `def __init__(`
- research.model_runners.require_config:sha256_file  src/research/model_runners/require_config.py:76  `def sha256_file(path: Path) -> str:`
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_production[2], config_layer.crt_engine_v2.Candle, research.model_runners.schema_resolver.SchemaResolutionError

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


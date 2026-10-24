
============================== PACKET B-0274 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0274 (tier B) - root research.model_runners.adapters.rr_polarity:RRPolarityAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.rr_polarity] (authority: src/research/model_runners/adapters/rr_polarity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Live CandleCommitment (candle polarity) adapter.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRPolarityAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.rr_polarity:RRPolarityAdapter.score_bar  (src/research/model_runners/adapters/rr_polarity.py:22-33)
   22|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   23|         require_feature_keys(bar.features, ("high", "low", "close"))
   24|         native = self._engine.compute(
   25|             {
   26|                 "high": float(bar.features["high"]),
   27|                 "low": float(bar.features["low"]),
   28|                 "close": float(bar.features["close"]),
   29|             }
   30|         )
   31|         if not isinstance(native, dict):
   32|             raise TypeError(f"CandleCommitment.compute must return dict, got {type(native)}")
   33|         return native
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.substrate:require_feature_keys  src/research/model_runners/substrate.py:161  `def require_feature_keys(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET B-0275 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0275 (tier B) - root research.model_runners.adapters.rr_trained:RRTrainedAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.rr_trained] (authority: src/research/model_runners/adapters/rr_trained.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - OFF-spine trained RR (NanoInference rr_model.json) — observe-only.
  - Not the live fusion RR slot (that is candle polarity). F-038 rr_fusion disabled.
  - Schema handling (R1/A8): the trained order comes from ``research.model_runners.schema_resolver`` — the single live->trained authority — selected by the artifact's OWN declared ``feature_schema``. Both generations are supported (v3 38-dim ``canonical_38`` and v4 39-dim ``canonical_39``); an undeclared or unknown schema raises rather than assuming one.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRTrainedAdapter.score_bar -> _raw_ml
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.rr_trained:_raw_ml  (src/research/model_runners/adapters/rr_trained.py:47-109)
   47| def _raw_ml(engine: NanoInferenceEngine, features: list[float]) -> dict[str, Any]:
   48|     """Model arithmetic without the confidence-gate bypass (observe raw outputs).
   49| 
   50|     F-044: the live gate is mis-scaled for its rank, so raw outputs are the
   51|     honest observation surface. zero_indices are forced to 0.0 in-place (the
   52|     same price-level de-anchoring applied at train time) but the vector keeps
   53|     full width — those slots still flow through every sum.
   54|     """
   55|     n = len(engine.W)
   56|     if len(features) != n:
   57|         raise ValueError(
   58|             f"rr_trained feature dim {len(features)} != model n_features {n}"
   59|         )
   60|     feats = list(features)
   61|     if engine.zero_indices:
   62|         for idx in engine.zero_indices:
   63|             if idx < n:
   64|                 feats[idx] = 0.0
   65|     X = [
   66|         (float(feats[i]) - engine.scale_mu[i]) / engine.scale_sigma[i]
   67|         for i in range(n)
   68|     ]
   69|     delta = [X[i] - engine.conf_mu[i] for i in range(n)]
   70|     d_sq = 0.0
   71|     for i in range(n):
   72|         row_dot = 0.0
   73|         Pi = engine.conf_P[i]
   74|         for j in range(n):
   75|             row_dot += Pi[j] * delta[j]
   76|         d_sq += delta[i] * row_dot
   77|     confidence = math.exp(-0.5 * min(d_sq, 1e6))
   78|     confidence = min(1.0, max(0.0, confidence))
   79|     expected_rr = sum(X[i] * engine.W[i] for i in range(n)) + engine.b
   80|     expected_rr = min(RR_SCORE_MAX, max(RR_SCORE_MIN, expected_rr))
   81|     ll_loss = 0.0
   82|     ll_win = 0.0
   83|     for i in range(n):
   84|         ll_loss += engine.gnb_C_loss[i] - 0.5 * engine.gnb_V_loss[i] * (
   85|             X[i] - engine.gnb_mu_loss[i]
   86|         ) ** 2
   87|         ll_win += engine.gnb_C_win[i] - 0.5 * engine.gnb_V_win[i] * (
   88|             X[i] - engine.gnb_mu_win[i]
   89|         ) ** 2
   90|     max_ll = ll_win if ll_win > ll_loss else ll_loss
   91|     exp_loss = math.exp(ll_loss - max_ll)
   92|     exp_win = math.exp(ll_win - max_ll)
   93|     p_win = exp_win / (exp_loss + exp_win)
   94|     ml_score = 1.0 / (1.0 + math.exp(-(expected_rr / 3.0)))
   95|     zi = engine.zero_indices
   96|     if zi is None:
   97|         raise RuntimeError("NanoInferenceEngine.zero_indices is None")
   98|     dof = n - len(zi)
   99|     return {
  100|         "score": float(ml_score),
  101|         "expected_rr_raw": float(expected_rr),
  102|         "p_win_raw": float(p_win),
  103|         "ml_score_raw": float(ml_score),
  104|         "confidence_raw": float(confidence),
  105|         "d_sq": float(d_sq),
  106|         "dof": int(dof),
  107|         "n_features": int(n),
  108|         "semantic": "rr_trained_nano_inference_raw",
  109|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.schema_resolver:ResolvedSchema.build_vector  src/research/model_runners/schema_resolver.py:163  `def build_vector(self, features: Mapping[str, float]) -> list[float]:`  - Name-anchored extraction in trained order. Missing key raises.
TRIVIAL (omitted, <= 4 lines): RRTrainedAdapter.score_bar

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


============================== PACKET B-0276 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0276 (tier B) - root research.model_runners.adapters.tradenet:TradeNetAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.tradenet] (authority: src/research/model_runners/adapters/tradenet.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TradeNet v2 observe adapter (UNWIRED on spine; requires --artifact).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.tradenet:TradeNetAdapter.score_bar  (src/research/model_runners/adapters/tradenet.py:57-68)
   57|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   58|         feat = {k: float(bar.features[k]) for k in bar.features}
   59|         pred = self._model.predict(feat)
   60|         if pred is None:
   61|             raise RuntimeError("TradeNetV2.predict returned None")
   62|         if not isinstance(pred, dict):
   63|             raise TypeError(f"TradeNetV2.predict must return dict, got {type(pred)}")
   64|         # Ensure primary score key for stats
   65|         out = dict(pred)
   66|         if "score" not in out and "tradenet_score" in out:
   67|             out["score"] = out["tradenet_score"]
   68|         return out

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


============================== PACKET B-0280 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0280 (tier B) - root research.model_runners.runner:run_model
- Intended behaviour (spec):
  [research.model_runners.contracts] (authority: src/research/model_runners/contracts.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model catalog — all audit models; phase marks implement status.
  - Phase 0 model-registry join (2026-09-23, design plan: docs/implementation_plan/dont-read-codebase-yet-lovely-clarke.md). MODEL_CATALOG is the hub — the only surface bound to code (entry_point / required_feature_keys / spine_active). Seven new fields join it to the other two declarative surfaces (docs/governance/miar_registry.json, active_models.yaml) via one semantic_id, so the same model can no longer carry three different names across three files with nothing checking they agree (the rr / candle_commitment / rr_model collision that motivated this). Verified by tests/test_model_registry_join.
  - This is a DATA-ONLY addition. No runner reads the seven new fields; runtime behaviour is unchanged. Declaring a semantic_id/authority here grants NO production authority — only measured ΔG001 does (CLAUDE.md §6.5 Authority Ladder). `authority` here mirrors what a model already does in production (spine_active + EXPECTED_ENGINES membership + any historical shadow measurement); it does not grant anything new.
  - Tier vocabulary (semantic_id prefix, distinct from feature-DAG L0-L6 and layer_trace L0-L9 — see the plan's "naming collision" section): M0 spine-family engine — a single scoring/state engine, wired or dormant M1 block specialist — Phase 3, not yet built (19-block ensemble) M2 state specialist — Phase 3, not yet built M3 temporal tracker — Phase 3, not yet built M4 arbiter / fusion — combines other models' votes into one decision M9 orchestration — runs the pipeline; not itself a vote
  - `authority` derivation rule (mechanical, not per-row judgment): FUSION_VOTE — model_id's engine is one of core.engine_runner.EXPECTED_ENGINES ({"crt","ema_momentum_kernel","feature_cluster_similarity","candle_commitment"}) — the four fusion-completeness votes. SPINE — spine_active=True but not an EXPECTED_ENGINES vote (runs live, not a fusion input/veto in its own right). SHADOW — spine_active=False but historically measured via a shadow A/B (bitnet, F-055). NONE — spine_active=False, no shadow measurement (dormant/experimental/dead). VETO — reserved; no current catalog row is a standalone har
  [research.model_runners.require_config] (authority: src/research/model_runners/require_config.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Strict config accessors for model_runners — single source of truth only.
  - No soft-get. No defaults. Missing keys raise KeyError with a full path.
  [research.model_runners.runner] (authority: src/research/model_runners/runner.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate substrate × adapter → artifacts (OBSERVATION_ONLY).
  [research.model_runners.substrate] (authority: src/research/model_runners/substrate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Historical OHLCV + FeaturePipeline substrate (one load path).
  - Warmup policy (invariant): FeaturePipeline runs on the full loaded CSV; scoring window is applied after enrichment.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_model -> get_contract -> load_production_json -> sha256_file -> build_feature_substrate -> load_ohlcv_csv -> _normalize_ohlcv_columns -> select_window
- Called from: research.model_runners.adapters.decision:DecisionAdapter.__init__, research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.__init__, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__, research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.__init__, research.model_runners.adapters.fusion_compute:FusionComputeAdapter.__init__
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.runner:run_model  (src/research/model_runners/runner.py:64-251)
   64| def run_model(req: RunRequest) -> RunResult:
   65|     contract = get_contract(req.model_id)
   66|     if not req.instrument:
   67|         raise ValueError("--instrument is required and must be non-empty")
   68| 
   69|     prod_config, config_path = load_production_json(
   70|         repo_root=req.repo_root, config_path=req.config_path
   71|     )
   72|     config_sha = sha256_file(config_path)
   73| 
   74|     # A7: error-rate gate. Strict read — model_runners.max_error_rate must exist.
   75|     mr_cfg = require_section(prod_config, "model_runners")
   76|     max_error_rate = float(require_key(mr_cfg, "max_error_rate", path="model_runners"))
   77|     if not 0.0 <= max_error_rate <= 1.0:
   78|         raise ValueError(
   79|             f"model_runners.max_error_rate must be in [0,1], got {max_error_rate}"
   80|         )
   81| 
   82|     csv_path = (
   83|         req.csv_path
   84|         if req.csv_path.is_absolute()
   85|         else (req.repo_root / req.csv_path)
   86|     )
   87|     if not csv_path.is_file():
   88|         raise FileNotFoundError(f"CSV not found: {csv_path}")
   89| 
   90|     substrate = build_feature_substrate(csv_path)
   91| 
   92|     start_ts = pd.Timestamp(req.start) if req.start is not None else None
   93|     end_ts = pd.Timestamp(req.end) if req.end is not None else None
   94|     if (req.start is None) ^ (req.end is None):
   95|         # Allow either bound alone; both optional. No hidden window.
   96|         pass
   97|     window_df = select_window(
   98|         substrate.enriched,
   99|         start=start_ts,
  100|         end=end_ts,
  101|         limit=req.limit,
  102|     )
  103|     if len(window_df) == 0:
  104|         raise RuntimeError(
  105|             "selected window has 0 bars after FeaturePipeline warmup/filter"
  106|         )
  107| 
  108|     art = req.artifact
  109|     if art is not None and not art.is_absolute():
  110|         art = req.repo_root / art
  111|     adapter = build_adapter(
  112|         req.model_id,
  113|         prod_config=prod_config,
  114|         instrument=req.instrument,
  115|         repo_root=req.repo_root,
  116|         artifact=art,
  117|         emit=req.emit,
  118|         ohlcv_csv=csv_path,
  119|     )
  120| 
  121|     records: list[RunRecord] = []
  122|     score_values: list[float] = []
  123|     n_ok = 0
  124|     n_error = 0
  125| 
  126|     for bar in iter_bar_contexts(window_df):
  127|         try:
  128|             native = adapter.score_bar(bar)
  129|             rec = RunRecord(
  130|                 schema=RECORD_SCHEMA,
  131|                 model_id=req.model_id,
  132|                 instrument=req.instrument,
  133|                 bar_index=bar.bar_index,
  134|                 timestamp=bar.timestamp,
  135|                 status="ok",
  136|                 native=native,
  137|                 error=None,
  138|             )
  139|             n_ok += 1
  140|             if "score" in native and isinstance(native["score"], (int, float)):
  141|                 score_values.append(float(native["score"]))
  142|         except Exception as exc:
  143|             rec = RunRecord(
  144|                 schema=RECORD_SCHEMA,
  145|                 model_id=req.model_id,
  146|                 instrument=req.instrument,
  147|                 bar_index=bar.bar_index,
  148|                 timestamp=bar.timestamp,
  149|                 status="error",
  150|                 native={},
  151|                 error=f"{type(exc).__name__}: {exc}",
  152|             )
  153|             n_error += 1
  154|         records.append(rec)
  155| 
  156|     formats = parse_formats(req.formats)
  157|     run_id = make_run_id()
  158|     run_dir = (
  159|         Path(req.out_dir)
  160|         / req.model_id
  161|         / req.instrument
  162|         / run_id
  163|     )
  164|     if not run_dir.is_absolute():
  165|         run_dir = req.repo_root / run_dir
  166|     run_dir.mkdir(parents=True, exist_ok=True)
  167| 
  168|     summary = {
  169|         "n_ok": n_ok,
  170|         "n_error": n_error,
  171|         "n_bars": len(records),
  172|         "score_stats": array_stats(score_values) if score_values else {"n": 0},
  173|     }
  174| 
  175|     manifest = RunManifest(
  176|         schema=MANIFEST_SCHEMA,
  177|         authority="research_only",
  178|         PRODUCTION_BEHAVIOR_CHANGED=False,
  179|         model_id=req.model_id,
  180|         instrument=req.instrument,
  181|         config_path=str(config_path),
  182|         config_sha256=config_sha,
  183|         csv_path=str(substrate.csv_path),
  184|         csv_sha256=substrate.csv_sha256,
  185|         window={
  186|             "start": req.start,
  187|             "end": req.end,
  188|             "limit": req.limit,
  189|             "n_loaded_rows": substrate.n_loaded_rows,
  190|             "n_enriched_rows": substrate.n_enriched_rows,
  191|             "n_bars_scored": len(records),
  192|         },
  193|         feature_schema=substrate.feature_schema,
  194|         artifact=adapter.artifact_info,
  195|         config_sections_read=list(adapter.config_sections_read),
  196|         config_keys_read=list(adapter.config_keys_read),
  197|         entry_point=contract.entry_point,
  198|         spine_active=contract.spine_active,
  199|         created_at=utc_now_iso(),
  200|         summary_stats=summary,
  201|         n_ok=n_ok,
  202|         n_error=n_error,
  203|         run_id=run_id,
  204|         out_dir=str(run_dir),
  205|         code_provenance=collect_code_provenance(req.repo_root),
  206|     )
  207| 
  208|     if "jsonl" in formats:
  209|         write_jsonl(run_dir / "scores.jsonl", records)
  210|     if "csv" in formats:
  211|         write_csv_from_records(run_dir / "scores.csv", records)
  212|     if "summary" in formats:
  213|         write_json(run_dir / "summary.json", summary)
  214|     if "manifest" in formats:
  215|         write_json(run_dir / "manifest.json", manifest.to_dict())
  216| 
  217|     latest_path = run_dir.parent / "LATEST.json"
  218|     write_json(
  219|         latest_path,
  220|         {
  221|             "run_id": run_id,
  222|             "run_dir": str(run_dir),
  223|             "model_id": req.model_id,
  224|             "instrument": req.instrument,
  225|             "created_at": manifest.created_at,
  226|         },
  227|     )
  228| 
  229|     # A7: fail loudly on a run whose artifacts would otherwise look legitimate.
  230|     # Artifacts are written FIRST so the failure is diagnosable, then the run is
  231|     # rejected — a manifest at n_ok=0 must never be mistaken for a clean run.
  232|     n_bars = len(records)
  233|     error_rate = (n_error / n_bars) if n_bars else 0.0
  234|     if error_rate > max_error_rate:
  235|         sample = next(
  236|             (r.error for r in records if r.status == "error" and r.error), "n/a"
  237|         )
  238|         raise RuntimeError(
  239|             f"model_runners error-rate gate FAILED for model_id={req.model_id!r}: "
  240|             f"{n_error}/{n_bars} bars errored (rate={error_rate:.4f}) exceeds "
  241|             f"model_runners.max_error_rate={max_error_rate}. "
  242|             f"Artifacts written to {run_dir} for diagnosis. First error: {sample}"
  243|         )
  244| 
  245|     return RunResult(
  246|         run_id=run_id,
  247|         run_dir=run_dir,
  248|         manifest_path=run_dir / "manifest.json",
  249|         n_ok=n_ok,
  250|         n_error=n_error,
  251|     )

### research.model_runners.require_config:load_production_json  (src/research/model_runners/require_config.py:36-73)
   36| def load_production_json(
   37|     *,
   38|     repo_root: Path,
   39|     config_path: Path | None,
   40| ) -> tuple[dict[str, Any], Path]:
   41|     """Load exactly one production config file.
   42| 
   43|     Resolution (one path only):
   44|       - if config_path is set → that file must exist
   45|       - else ACTIVE_VERSION pointer → configs/production/{version}.json must exist
   46| 
   47|     No merge with ENGINE_RUNNER_DEFAULTS. No third path.
   48|     """
   49|     if config_path is not None:
   50|         path = config_path if config_path.is_absolute() else (repo_root / config_path)
   51|         if not path.is_file():
   52|             raise FileNotFoundError(f"production config not found: {path}")
   53|     else:
   54|         pointer = repo_root / "configs" / "production" / "ACTIVE_VERSION"
   55|         if not pointer.is_file():
   56|             raise FileNotFoundError(
   57|                 f"ACTIVE_VERSION pointer missing: {pointer}. "
   58|                 "Pass --config-path explicitly or create the pointer."
   59|             )
   60|         version = pointer.read_text(encoding="utf-8").strip()
   61|         if not version:
   62|             raise RuntimeError(f"ACTIVE_VERSION is empty: {pointer}")
   63|         path = repo_root / "configs" / "production" / f"{version}.json"
   64|         if not path.is_file():
   65|             raise FileNotFoundError(
   66|                 f"production config for ACTIVE_VERSION={version!r} not found: {path}"
   67|             )
   68| 
   69|     raw = path.read_text(encoding="utf-8")
   70|     data = json.loads(raw)
   71|     if not isinstance(data, dict):
   72|         raise TypeError(f"production config root must be object: {path}")
   73|     return data, path.resolve()

### research.model_runners.require_config:sha256_file  (src/research/model_runners/require_config.py:76-81)
   76| def sha256_file(path: Path) -> str:
   77|     h = hashlib.sha256()
   78|     with path.open("rb") as fh:
   79|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   80|             h.update(chunk)
   81|     return h.hexdigest()

### research.model_runners.substrate:build_feature_substrate  (src/research/model_runners/substrate.py:94-115)
   94| def build_feature_substrate(csv_path: Path) -> FeatureSubstrate:
   95|     df, digest = load_ohlcv_csv(csv_path)
   96|     n_loaded = len(df)
   97|     pipe = FeaturePipeline(df)
   98|     enriched, _vectors = pipe.run()
   99|     if "timestamp" not in enriched.columns:
  100|         raise RuntimeError("FeaturePipeline output missing timestamp column")
  101|     enriched = enriched.copy()
  102|     enriched["timestamp"] = pd.to_datetime(enriched["timestamp"], utc=False)
  103|     return FeatureSubstrate(
  104|         csv_path=csv_path.resolve(),
  105|         csv_sha256=digest,
  106|         enriched=enriched,
  107|         feature_schema={
  108|             "dim": CANONICAL_FEATURE_DIM,
  109|             "SCHEMA_HASH": SCHEMA_HASH,
  110|             "FEATURE_ORDER_HASH": FEATURE_ORDER_HASH,
  111|             "canonical_features": list(CANONICAL_FEATURES),
  112|         },
  113|         n_loaded_rows=n_loaded,
  114|         n_enriched_rows=len(enriched),
  115|     )

### research.model_runners.substrate:load_ohlcv_csv  (src/research/model_runners/substrate.py:80-91)
   80| def load_ohlcv_csv(csv_path: Path) -> tuple[pd.DataFrame, str]:
   81|     if not csv_path.is_file():
   82|         raise FileNotFoundError(f"CSV not found: {csv_path}")
   83|     # CH-corpus-ssot (2026-10-08): digest and frame from the same authoritative corpus object.
   84|     from data_ingestion.corpus_store import load as _corpus_load
   85| 
   86|     _corpus = _corpus_load(csv_path, sequence_check=False)
   87|     digest = _corpus.sha256
   88|     df = _corpus.frame()
   89|     df = _normalize_ohlcv_columns(df)
   90|     df["timestamp"] = pd.to_datetime(df["timestamp"], utc=False)
   91|     return df, digest

### research.model_runners.substrate:_normalize_ohlcv_columns  (src/research/model_runners/substrate.py:45-77)
   45| def _normalize_ohlcv_columns(df: pd.DataFrame) -> pd.DataFrame:
   46|     """Map case-insensitive OHLCV names to canonical lowercase columns.
   47| 
   48|     Uses a single rename table derived from required names only.
   49|     Missing required columns → ValueError (no synthetic volume).
   50|     """
   51|     lower_map = {str(c).strip().lower(): c for c in df.columns}
   52|     rename: dict[str, str] = {}
   53|     for want in REQUIRED_OHLCV:
   54|         if want not in lower_map:
   55|             # common alias for timestamp
   56|             if want == "timestamp":
   57|                 for alt in ("time", "datetime", "date"):
   58|                     if alt in lower_map:
   59|                         rename[lower_map[alt]] = "timestamp"
   60|                         break
   61|                 else:
   62|                     raise ValueError(
   63|                         f"OHLCV CSV missing required column {want!r}; "
   64|                         f"have={list(df.columns)}"
   65|                     )
   66|             else:
   67|                 raise ValueError(
   68|                     f"OHLCV CSV missing required column {want!r}; "
   69|                     f"have={list(df.columns)}"
   70|                 )
   71|         else:
   72|             rename[lower_map[want]] = want
   73|     out = df.rename(columns=rename)
   74|     missing = [c for c in REQUIRED_OHLCV if c not in out.columns]
   75|     if missing:
   76|         raise ValueError(f"OHLCV CSV missing columns after normalize: {missing}")
   77|     return out

### research.model_runners.substrate:select_window  (src/research/model_runners/substrate.py:118-137)
  118| def select_window(
  119|     enriched: pd.DataFrame,
  120|     *,
  121|     start: pd.Timestamp | None,
  122|     end: pd.Timestamp | None,
  123|     limit: int | None,
  124| ) -> pd.DataFrame:
  125|     """Filter enriched frame. Omitting start/end means full post-warmup series."""
  126|     ts = pd.to_datetime(enriched["timestamp"])
  127|     mask = pd.Series(True, index=enriched.index)
  128|     if start is not None:
  129|         mask &= ts >= start
  130|     if end is not None:
  131|         mask &= ts <= end
  132|     window = enriched.loc[mask].reset_index(drop=True)
  133|     if limit is not None:
  134|         if limit < 1:
  135|             raise ValueError(f"--limit must be >= 1, got {limit}")
  136|         window = window.iloc[:limit].reset_index(drop=True)
  137|     return window
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.require_config:require_section  src/research/model_runners/require_config.py:25  `def require_section(config: Mapping[str, Any], section: str) -> Mapping[str, Any]:`  - Return top-level production config section; must be a mapping.
- research.model_runners.require_config:require_key  src/research/model_runners/require_config.py:13  `def require_key(mapping: Mapping[str, Any], key: str, *, path: str) -> Any:`  - Return mapping[key] or raise KeyError('missing production config: path.key').
- research.model_runners.adapters:build_adapter  src/research/model_runners/adapters/__init__.py:21  `def build_adapter(`
- research.model_runners.substrate:iter_bar_contexts  src/research/model_runners/substrate.py:140  `def iter_bar_contexts(window_df: pd.DataFrame) -> Iterator[BarContext]:`  - Yield BarContext for each enriched row (features via build_features).
- research.model_runners.envelope:parse_formats  src/research/model_runners/envelope.py:135  `def parse_formats(raw: str | None) -> tuple[str, ...]:`
- research.model_runners.envelope:make_run_id  src/research/model_runners/envelope.py:131  `def make_run_id() -> str:`
- research.model_runners.stats:array_stats  src/research/model_runners/stats.py:9  `def array_stats(values: Sequence[float]) -> dict[str, Any]:`
- research.model_runners.envelope:utc_now_iso  src/research/model_runners/envelope.py:127  `def utc_now_iso() -> str:`
- research.model_runners.envelope:collect_code_provenance  src/research/model_runners/envelope.py:67  `def collect_code_provenance(repo_root: Path) -> dict[str, Any]:`  - Best-effort git provenance for the manifest (A6).
- research.model_runners.envelope:write_jsonl  src/research/model_runners/envelope.py:157  `def write_jsonl(path: Path, records: Sequence[RunRecord]) -> None:`
- research.model_runners.envelope:write_csv_from_records  src/research/model_runners/envelope.py:165  `def write_csv_from_records(path: Path, records: Sequence[RunRecord]) -> None:`  - Flatten envelope + native fields; native keys prefixed native_.
- research.model_runners.envelope:write_json  src/research/model_runners/envelope.py:149  `def write_json(path: Path, payload: Mapping[str, Any]) -> None:`
TRIVIAL (omitted, <= 4 lines): get_contract

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.score_bar[17], ?.sha256[2], research.model_runners.envelope.RunManifest, research.model_runners.envelope.RunRecord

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


============================== PACKET B-0281 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0281 (tier B) - root research.model_runners.schema_resolver:ResolvedSchema.__post_init__
- Intended behaviour (spec):
  [research.model_runners.schema_resolver] (authority: src/research/model_runners/schema_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single live->trained feature-schema authority for model_runners (R1).
  - Problem this closes ------------------- Before this module three adapters each answered "which features was this model trained on, and in what order?" independently:
  - * ``rr_trained`` — a local ``_v3_order_from_v4()`` with hardcoded rename literals * ``envelope`` — ``research.clean_labels.builder.LEGACY_FEATURE_NAMES`` * ``nb_outcome_classifier`` — ``meta['feature_schema_resolved']`` via ``gaussian_schema_contract``
  - Two of those produce a **38-name** order that disagree on NAMING (``rr_trained`` renames ``macd_hist_z``->``macd_hist`` and ``candle_range``->``wick_size``; ``envelope`` keeps the live v4 names). Same dimension, different convention, no shared authority — so "which schema is this artifact?" was only answerable by opening and diffing JSON.
  - Contract -------- 1. A schema is identified by a stable ``schema_id`` (see ``SCHEMA_REGISTRY``) or is **declared by the artifact itself** (``resolve_declared``). 2. Every trained name resolves to a live canonical name. The alias table is ``features.feature_schema.SCHEMA_V3_ALIASES`` — the single alias authority. This module never defines its own rename literals. 3. Vectors are built **by name, in trained order** (never positional slicing of the ambient live vector, never zero-fill, never pad/truncate). 4. No defaults anywhere: an unknown ``schema_id``, an unresolvable trained name, a duplicate
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResolvedSchema.__post_init__ -> ResolvedSchema.dim [i] -> ResolvedSchema.renames [i] -> _build_canonical_39 [i] -> _build_canonical_39_v4 [i] -> _build_legacy_38_env [i] -> _build_canonical_38_v3 [i] -> _canonical_minus_v4_only
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.schema_resolver:ResolvedSchema.__post_init__  (src/research/model_runners/schema_resolver.py:130-148)
  130|     def __post_init__(self) -> None:
  131|         if len(self.trained_names) != len(self.live_names):
  132|             raise SchemaResolutionError(
  133|                 f"{self.schema_id}: trained/live length mismatch "
  134|                 f"{len(self.trained_names)} != {len(self.live_names)}"
  135|             )
  136|         if not self.trained_names:
  137|             raise SchemaResolutionError(f"{self.schema_id}: empty schema")
  138|         if len(set(self.live_names)) != len(self.live_names):
  139|             raise SchemaResolutionError(
  140|                 f"{self.schema_id}: trained names collapse onto duplicate live "
  141|                 f"names (a trained dimension would be silently dropped)"
  142|             )
  143|         unknown = [n for n in self.live_names if n not in CANONICAL_FEATURES]
  144|         if unknown:
  145|             raise SchemaResolutionError(
  146|                 f"{self.schema_id}: live name(s) absent from CANONICAL_FEATURES: "
  147|                 f"{unknown}"
  148|             )

### research.model_runners.schema_resolver:ResolvedSchema.renames  (src/research/model_runners/schema_resolver.py:155-161)
  155|     def renames(self) -> dict[str, str]:
  156|         """trained -> live for slots whose name changed (empty when none)."""
  157|         return {
  158|             t: l
  159|             for t, l in zip(self.trained_names, self.live_names)
  160|             if t != l
  161|         }

### research.model_runners.schema_resolver:_build_canonical_39  (src/research/model_runners/schema_resolver.py:203-210)
  203| def _build_canonical_39() -> ResolvedSchema:
  204|     names = tuple(CANONICAL_FEATURES)
  205|     return ResolvedSchema(
  206|         schema_id="canonical_39",
  207|         trained_names=names,
  208|         live_names=names,
  209|         source="registry",
  210|     )

### research.model_runners.schema_resolver:_build_canonical_39_v4  (src/research/model_runners/schema_resolver.py:213-236)
  213| def _build_canonical_39_v4() -> ResolvedSchema:
  214|     """The 39-dim v4 generation (MACD split retained; v5.0 distance/CoC excluded).
  215| 
  216|     Distinct from ``canonical_39``, which is freeze-pinned as the LIVE schema
  217|     (now 48-dim under CH-htfcrt-parent-candle-smc-v1, 2026-08-15). v4 (the
  218|     2026-07-28 training generation) = v3 + the MACD-histogram split; v5.0 later
  219|     appended the 9 order-block/FVG/breaker/PDR/EQH/CoC dimensions. An rr_trained
  220|     artifact declaring ``canonical_39`` is this 39-dim v4 generation, so it is
  221|     routed here (see rr_trained._ARTIFACT_SCHEMA_TO_ID).
  222|     """
  223|     result = [n for n in CANONICAL_FEATURES if n not in _V5_ONLY_FEATURES]
  224|     if len(result) != 39:
  225|         raise SchemaResolutionError(
  226|             f"_build_canonical_39_v4: expected 39 names after excluding the "
  227|             f"v5.0-only dims, got {len(result)} (live dim={CANONICAL_FEATURE_DIM}). "
  228|             f"Update schema_resolver."
  229|         )
  230|     names = tuple(result)
  231|     return ResolvedSchema(
  232|         schema_id="canonical_39_v4",
  233|         trained_names=names,
  234|         live_names=names,
  235|         source="registry",
  236|     )

### research.model_runners.schema_resolver:_build_legacy_38_env  (src/research/model_runners/schema_resolver.py:239-247)
  239| def _build_legacy_38_env() -> ResolvedSchema:
  240|     """Envelope / clean-labels convention: drop the v4-only feature, no renames."""
  241|     live = tuple(_canonical_minus_v4_only())
  242|     return ResolvedSchema(
  243|         schema_id="legacy_38_env",
  244|         trained_names=live,
  245|         live_names=live,
  246|         source="registry",
  247|     )

### research.model_runners.schema_resolver:_build_canonical_38_v3  (src/research/model_runners/schema_resolver.py:250-267)
  250| def _build_canonical_38_v3() -> ResolvedSchema:
  251|     """NanoInference / rr_trained convention: drop v4-only feature AND use v3 names."""
  252|     live = tuple(_canonical_minus_v4_only())
  253|     # Explicit branch, not `.get(n, n)`: this package bans soft-default lookups
  254|     # (tests/research/test_model_runners_contracts.py).
  255|     trained_list: list[str] = []
  256|     for n in live:
  257|         if n in _LIVE_TO_V3:
  258|             trained_list.append(_LIVE_TO_V3[n])
  259|         else:
  260|             trained_list.append(n)
  261|     trained = tuple(trained_list)
  262|     return ResolvedSchema(
  263|         schema_id="canonical_38_v3",
  264|         trained_names=trained,
  265|         live_names=live,
  266|         source="registry",
  267|     )

### research.model_runners.schema_resolver:_canonical_minus_v4_only  (src/research/model_runners/schema_resolver.py:86-113)
   86| def _canonical_minus_v4_only() -> list[str]:
   87|     """Live canonical order with every POST-v3 addition removed (v4's + v5's -> back to 38).
   88| 
   89|     Name kept for history (it originally removed only the v4 MACD-split feature); the function
   90|     now generalizes to "every feature generation newer than v3/legacy-38", which is what every
   91|     caller actually wants — a frozen 38-dim historical schema, not "minus exactly one name."
   92|     """
   93|     if _V4_ONLY_FEATURE not in CANONICAL_FEATURES:
   94|         raise SchemaResolutionError(
   95|             f"expected {_V4_ONLY_FEATURE!r} in CANONICAL_FEATURES; live schema "
   96|             f"changed (dim={CANONICAL_FEATURE_DIM}). Update schema_resolver."
   97|         )
   98|     missing_v5 = _V5_ONLY_FEATURES - set(CANONICAL_FEATURES)
   99|     if missing_v5:
  100|         raise SchemaResolutionError(
  101|             f"expected {sorted(missing_v5)} in CANONICAL_FEATURES; live schema "
  102|             f"changed (dim={CANONICAL_FEATURE_DIM}). Update schema_resolver."
  103|         )
  104|     exclude = {_V4_ONLY_FEATURE} | _V5_ONLY_FEATURES
  105|     result = [n for n in CANONICAL_FEATURES if n not in exclude]
  106|     if len(result) != 38:
  107|         raise SchemaResolutionError(
  108|             f"_canonical_minus_v4_only: expected 38 names after exclusion, got "
  109|             f"{len(result)} (dim={CANONICAL_FEATURE_DIM}, excluded={sorted(exclude)}). "
  110|             f"The live schema grew by a different amount than this function accounts for — "
  111|             f"update schema_resolver's exclusion set, do not silently accept a new dim."
  112|         )
  113|     return result
TRIVIAL (omitted, <= 4 lines): ResolvedSchema.dim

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


============================== PACKET B-0282 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0282 (tier B) - root research.model_runners.runner:run_model
- Intended behaviour (spec):
  [research.model_runners.envelope] (authority: src/research/model_runners/envelope.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Output envelope schemas for model_runners (single serialization authority).
  [research.model_runners.stats] (authority: src/research/model_runners/stats.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pure summary stats over collected numeric arrays (no fill / no imputation).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): array_stats -> utc_now_iso [i] -> collect_code_provenance [i] -> write_jsonl [i] -> write_csv_from_records [i] -> write_json [i]
- Called from: research.model_runners.runner:run_model

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.stats:array_stats  (src/research/model_runners/stats.py:9-27)
    9| def array_stats(values: Sequence[float]) -> dict[str, Any]:
   10|     a = np.asarray(list(values), dtype=np.float64)
   11|     finite = a[np.isfinite(a)]
   12|     if finite.size == 0:
   13|         return {
   14|             "n": int(a.size),
   15|             "n_finite": 0,
   16|             "n_non_finite": int(a.size),
   17|         }
   18|     return {
   19|         "n": int(a.size),
   20|         "n_finite": int(finite.size),
   21|         "n_non_finite": int(a.size - finite.size),
   22|         "mean": float(finite.mean()),
   23|         "std": float(finite.std()),
   24|         "min": float(finite.min()),
   25|         "max": float(finite.max()),
   26|         "p50": float(np.percentile(finite, 50)),
   27|     }

### research.model_runners.envelope:collect_code_provenance  (src/research/model_runners/envelope.py:67-124)
   67| def collect_code_provenance(repo_root: Path) -> dict[str, Any]:
   68|     """Best-effort git provenance for the manifest (A6).
   69| 
   70|     Never raises: provenance is metadata about the run, so a git failure must
   71|     not abort a scoring run. Failure is RECORDED (``available: false`` plus the
   72|     error) rather than silently omitted — an absent field and a failed lookup
   73|     must not look identical.
   74|     """
   75|     import subprocess
   76| 
   77|     def _git(*args: str) -> str | None:
   78|         try:
   79|             out = subprocess.run(
   80|                 ["git", *args],
   81|                 cwd=str(repo_root),
   82|                 capture_output=True,
   83|                 text=True,
   84|                 timeout=15,
   85|                 check=False,
   86|             )
   87|         except (OSError, subprocess.SubprocessError) as exc:
   88|             raise RuntimeError(str(exc)) from exc
   89|         if out.returncode != 0:
   90|             return None
   91|         return out.stdout.strip()
   92| 
   93|     try:
   94|         sha = _git("rev-parse", "HEAD")
   95|         branch = _git("rev-parse", "--abbrev-ref", "HEAD")
   96|         porcelain = _git("status", "--porcelain")
   97|         if sha is None:
   98|             return {
   99|                 "available": False,
  100|                 "error": "git rev-parse HEAD failed (not a repo?)",
  101|             }
  102|         if porcelain is None:
  103|             return {
  104|                 "available": False,
  105|                 "error": "git status --porcelain failed",
  106|                 "git_sha": sha,
  107|             }
  108|         lines = [l for l in porcelain.splitlines() if l.strip()]
  109|         untracked = [l for l in lines if l.startswith("??")]
  110|         tracked_dirty = [l for l in lines if not l.startswith("??")]
  111|         return {
  112|             "available": True,
  113|             "git_sha": sha,
  114|             "branch": branch,
  115|             "dirty": bool(tracked_dirty),
  116|             "tracked_modified_count": len(tracked_dirty),
  117|             "untracked_count": len(untracked),
  118|             "note": (
  119|                 "dirty/untracked>0 means this run is NOT reproducible from git_sha "
  120|                 "alone — the working tree differs from the commit"
  121|             ),
  122|         }
  123|     except Exception as exc:  # provenance must never abort a run
  124|         return {"available": False, "error": f"{type(exc).__name__}: {exc}"}

### research.model_runners.envelope:write_jsonl  (src/research/model_runners/envelope.py:157-162)
  157| def write_jsonl(path: Path, records: Sequence[RunRecord]) -> None:
  158|     path.parent.mkdir(parents=True, exist_ok=True)
  159|     with path.open("w", encoding="utf-8") as fh:
  160|         for rec in records:
  161|             fh.write(json.dumps(rec.to_dict(), sort_keys=True, default=str))
  162|             fh.write("\n")

### research.model_runners.envelope:write_csv_from_records  (src/research/model_runners/envelope.py:165-208)
  165| def write_csv_from_records(path: Path, records: Sequence[RunRecord]) -> None:
  166|     """Flatten envelope + native fields; native keys prefixed native_."""
  167|     import csv
  168| 
  169|     path.parent.mkdir(parents=True, exist_ok=True)
  170|     if not records:
  171|         path.write_text("", encoding="utf-8")
  172|         return
  173| 
  174|     native_keys: list[str] = []
  175|     seen: set[str] = set()
  176|     for rec in records:
  177|         for k in rec.native:
  178|             if k not in seen:
  179|                 seen.add(k)
  180|                 native_keys.append(k)
  181| 
  182|     fieldnames = [
  183|         "schema",
  184|         "model_id",
  185|         "instrument",
  186|         "bar_index",
  187|         "timestamp",
  188|         "status",
  189|         "error",
  190|         *[f"native_{k}" for k in native_keys],
  191|     ]
  192|     with path.open("w", encoding="utf-8", newline="") as fh:
  193|         w = csv.DictWriter(fh, fieldnames=fieldnames)
  194|         w.writeheader()
  195|         for rec in records:
  196|             row: dict[str, Any] = {
  197|                 "schema": rec.schema,
  198|                 "model_id": rec.model_id,
  199|                 "instrument": rec.instrument,
  200|                 "bar_index": rec.bar_index,
  201|                 "timestamp": rec.timestamp,
  202|                 "status": rec.status,
  203|                 "error": rec.error if rec.error is not None else "",
  204|             }
  205|             for k in native_keys:
  206|                 val = rec.native[k] if k in rec.native else ""
  207|                 row[f"native_{k}"] = val
  208|             w.writerow(row)

### research.model_runners.envelope:write_json  (src/research/model_runners/envelope.py:149-154)
  149| def write_json(path: Path, payload: Mapping[str, Any]) -> None:
  150|     path.parent.mkdir(parents=True, exist_ok=True)
  151|     path.write_text(
  152|         json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
  153|         encoding="utf-8",
  154|     )
TRIVIAL (omitted, <= 4 lines): utc_now_iso

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_git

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


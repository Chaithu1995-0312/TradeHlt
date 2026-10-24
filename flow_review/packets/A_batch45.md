
============================== PACKET A-0261 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0261 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BacktestRunner.__init__ -> assert_product_crt_config -> require_mode -> get_provenance -> _build_provenance_base -> StrategyRegistry.__init__ -> _model_version_string -> StrategyRegistry.resolve_for_instrument [i]
- Called from: agent.modes.pipeline_mode:_backtest_run, analytics.sl_tp_comparator:run_comparison_from_backtest, charts.crt_overlay:run_spine_for_states, config_layer.config_validator:_run_instrument, config_layer.crt_config_provenance:compare_surfaces
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:BacktestRunner.__init__  (src/runtime/backtest_v2.py:2388-2658)
 2388|     def __init__(self, bt_config: BacktestConfig, csv_path: str = None,
 2389|                  skip_features: bool = False, overrides: dict | None = None,
 2390|                  prebuilt_features: tuple | None = None):
 2391|         """
 2392|         skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
 2393|         bar features (sweep_detected / candles_since_sweep / momentum_score) at every RETEST,
 2394|         so a run without the feature frame would silently reject every retest. Tuner workers
 2395|         pass `prebuilt_features` instead (build once per CSV with `export_features()`).
 2396| 
 2397|         prebuilt_features — the tuple returned by another runner's `export_features()` for the
 2398|         SAME csv_path: (feature_vectors, feature_ts_to_idx, resolver_extra_arrays). The
 2399|         FeaturePipeline is param-invariant for a CSV, so tuners compute it once and reuse it.
 2400| 
 2401|         overrides — dict of CLI flags that were explicitly set (e.g. {"--threshold": "0.75"}).
 2402|                     Recorded in the per-run config dump for full auditability.
 2403|         """
 2404|         self.cfg      = bt_config
 2405|         self.log      = bt_log
 2406|         # F-057 fix (2026-07-29, target-strategy-architecture.md sec13 item1): a caller
 2407|         # that constructs BacktestConfig without an explicit crt_config used to fall back
 2408|         # to the bare router profile (ConfigBuilder.build — 5 hardcoded keys, no params/
 2409|         # crt_engine merge), silently diverging from the CLI path's governed
 2410|         # load_prod_config_from_registry(). That fallback is now the SAME governed loader,
 2411|         # so every programmatic caller (tuner workers, diagnostics, portfolio_validation,
 2412|         # research adapters) gets the identical CRTConfig the CLI would build for the same
 2413|         # instrument. instrument is required — no silent "EURUSD" default (F-057 sec14.A).
 2414|         if bt_config.crt_config is not None:
 2415|             self.crt_cfg = bt_config.crt_config
 2416|         else:
 2417|             if not bt_config.instrument or bt_config.instrument == "UNKNOWN":
 2418|                 raise ValueError(
 2419|                     "BacktestRunner: bt_config.crt_config is None and bt_config.instrument "
 2420|                     f"is unset ({bt_config.instrument!r}) — cannot resolve a governed CRTConfig. "
 2421|                     "Pass an explicit instrument or crt_config (F-057: no silent EURUSD default)."
 2422|                 )
 2423|             self.crt_cfg = load_prod_config_from_registry(PROD_VERSION, bt_config.instrument)
 2424| 
 2425|         # P2 F-057: product path refuses ROUTER_BASE / SCHEMA / UNKNOWN unless escape hatch.
 2426|         from config_layer.crt_config_provenance import assert_product_crt_config
 2427| 
 2428|         assert_product_crt_config(
 2429|             self.crt_cfg,
 2430|             context="BacktestRunner",
 2431|             allow_router_base=bool(
 2432|                 bt_config.allow_router_crt_config
 2433|             ),
 2434|         )
 2435| 
 2436|         # ── Ledger provenance base (§13 item8 / §9 — TradeProvenanceV1) ────────
 2437|         # Resolved once per run (strategy/model pins don't change mid-backtest).
 2438|         # Best-effort: a resolution failure degrades to None fields rather than
 2439|         # aborting the run — provenance is captured best-effort, never blocking
 2440|         # (see journal.trade_provenance_v1_0 module docstring).
 2441|         self._provenance_base = _build_provenance_base(bt_config.instrument, bt_config.strategy_id)
 2442| 
 2443|         # R3 Dataset Identity admission (fail-closed rewrite + hash/range for bound M15).
 2444|         if csv_path:
 2445|             try:
 2446|                 # CH-corpus-ssot (2026-10-08): the run's ONE corpus. Features, the candle
 2447|                 # stream, row counts, ranges and every sidecar hash derive from this object.
 2448|                 from data_ingestion.corpus_store import CorpusStoreError, load as _load_corpus
 2449|                 self.corpus = _load_corpus(csv_path, bt_config.instrument, sequence_check=False)
 2450|                 csv_path = self.corpus.path
 2451|             except (DatasetAdmissionError, Phase1CandidateError, CorpusStoreError) as exc:
 2452|                 raise DatasetIntegrityError(
 2453|                     f"corpus admission failed (R3 fail-closed): {exc}"
 2454|                 ) from exc
 2455|         else:
 2456|             self.corpus = None
 2457|         # CH-corpus-clock-contract-v1: candles/feature frames are canonical UTC; the MARKET
 2458|         # calendar (where the trading day starts) comes from the instrument, never the broker.
 2459|         if self.corpus is not None:
 2460|             self.calendar = self.corpus.calendar
 2461|         else:
 2462|             from features.market_calendar import UTC_CALENDAR
 2463|             self.calendar = UTC_CALENDAR     # programmatic no-CSV path: constructed UTC candles
 2464|         self.csv_path = csv_path
 2465|         self._overrides: dict = overrides or {}
 2466| 
 2467|         # Coin-level log init — creates logs/run_{RUN_ID}/{instrument}/ and
 2468|         # attaches FileHandlers to all flow loggers and engine loggers.
 2469|         # MUST run before FeaturePipeline so the very first log messages land
 2470|         # in the coin-scoped directory rather than being lost to console-only.
 2471|         from utils.logging_config import init_coin_logging, RUN_ID as _RUN_ID
 2472|         init_coin_logging(bt_config.instrument)
 2473|         from utils.sweep_trace_logger import SweepTraceLogger
 2474|         self._sweep_tracer = SweepTraceLogger(run_id=_RUN_ID, instrument=bt_config.instrument)
 2475| 
 2476|         self.feature_vectors = None
 2477|         self.feature_ts_to_idx: dict = {}  # timestamp → row-index in feature_vectors
 2478|         # T-16: recorded so the replay loop can tell "no features by construction" from
 2479|         # "features expected but absent" — only the latter is a contract failure.
 2480|         # TWO legitimate no-feature modes, both of which must keep zero-filling:
 2481|         #   * skip_features=True      — tuner workers that never read feature columns
 2482|         #   * no csv_path at all      — the programmatic BacktestRunner(cfg) path used by the
 2483|         #                               tuner / embedders / tests (F-057), which streams candles
 2484|         #                               from a caller-supplied iterator and never builds a frame
 2485|         # The __init__ warmup assert below is likewise scoped to the expected case, so the
 2486|         # replay-loop predicate must match it exactly or the two disagree.
 2487|         if skip_features:
 2488|             raise ValueError(
 2489|                 "BacktestRunner(skip_features=True) is refused (EPIC-84 A3b): the CRT engine needs "
 2490|                 "each bar's canonical features at RETEST. Build the frame once with "
 2491|                 "BacktestRunner(cfg, csv_path=...).export_features() and pass it as "
 2492|                 "prebuilt_features= to every trial."
 2493|             )
 2494|         self._features_expected = bool(self.csv_path)
 2495|         if prebuilt_features is not None:
 2496|             if not self.csv_path:
 2497|                 raise ValueError("prebuilt_features requires the csv_path it was built from")
 2498|             (self.feature_vectors, self.feature_ts_to_idx,
 2499|              self._resolver_extra_arrays) = prebuilt_features
 2500|         elif self.csv_path:
 2501|             try:
 2502|                 from features.feature_pipeline import FeaturePipeline
 2503|                 raw_df = self.corpus.frame()   # CH-corpus-ssot: same bytes as the candle stream
 2504|                 # Normalise headers so FeaturePipeline always sees lowercase names
 2505|                 raw_df.columns = [c.strip().lower() for c in raw_df.columns]
 2506|                 # Merge split date+time columns into a single "timestamp" column
 2507|                 if "timestamp" not in raw_df.columns:
 2508|                     if "date" in raw_df.columns and "time" in raw_df.columns:
 2509|                         raw_df["timestamp"] = (
 2510|                             raw_df["date"].astype(str) + " " + raw_df["time"].astype(str)
 2511|                         )
 2512|                     elif "date" in raw_df.columns:
 2513|                         raw_df["timestamp"] = raw_df["date"]
 2514|                 # Fail fast on a malformed source before any feature work.
 2515|                 # (FeaturePipeline re-runs full value validation internally.)
 2516|                 require_ohlcv_columns(raw_df.columns, source=f"Historical dataset {self.csv_path}")
 2517|                 _validate_gap_reset_vs_bar_size(self.cfg, raw_df["timestamp"])   # CH-timeframe-ssot-v1 G2
 2518|                 pipeline = FeaturePipeline(raw_df, calendar=self.calendar, timeframe=self.cfg.timeframe)   # G3 inside
 2519|                 enriched_df, self.feature_vectors = pipeline.run()
 2520|                 # CH-v4-dual-construction-crt-trace-2026-08-30: `CRTStateResolver.resolve()`
 2521|                 # requires 3 non-canonical, non-vector columns FeaturePipeline already computes
 2522|                 # and `enriched_df` already carries, but which `CANONICAL_FEATURES`/
 2523|                 # `self.feature_vectors` never included (they are not part of the 48-dim
 2524|                 # vector). Retained ADDITIVELY here — this does not touch `feature_vectors` or
 2525|                 # `feature_ts_to_idx`, the objects every parity-sensitive lookup (trade-open,
 2526|                 # `_bar_structure_choch_inputs`) already depends on. Absent gracefully: a
 2527|                 # missing column here degrades `_construction_trace_feature_dict` to None
 2528|                 # (recorded as NO_FEATURES) rather than fabricating a 0.0 the resolver's own
 2529|                 # supply-contract check exists specifically to forbid.
 2530|                 self._resolver_extra_arrays = {
 2531|                     c: (enriched_df[c].to_numpy() if c in enriched_df.columns else None)
 2532|                     for c in ("displacement_flag", "retest_flag", "rsi_state")
 2533|                 }
 2534|                 # Build O(1) timestamp → row-index lookup.
 2535|                 # This replaces the broken candle_idx integer lookup which suffered from:
 2536|                 #   (a) 1-based vs 0-based offset, and
 2537|                 #   (b) NaN-warmup rows dropped by finalize() shifting every index by ~50.
 2538|                 _ts_series = pd.to_datetime(enriched_df["timestamp"])
 2539|                 self.feature_ts_to_idx = {
 2540|                     ts.strftime("%Y-%m-%d %H:%M:%S"): i
 2541|                     for i, ts in enumerate(_ts_series)
 2542|                 }
 2543|                 _sample_keys = list(self.feature_ts_to_idx.keys())[:3]
 2544|                 bt_log.info(
 2545|                     "FeaturePipeline built: %d rows | first 3 ts keys: %s",
 2546|                     len(self.feature_ts_to_idx), _sample_keys,
 2547|                 )
 2548|                 # ── T-16: warmup coupling (closes the two-declarations split-brain) ──
 2549|                 # finalize() dropped `required_warmup_rows()` leading rows; any candle the
 2550|                 # replay loop processes before that index has NO feature row behind it. The
 2551|                 # loop's own skip is `cfg.warmup_candles`, which was an unrelated literal.
 2552|                 # Resolve the true value and refuse to start if the configured skip is shorter,
 2553|                 # rather than discovering it as a lookup miss 30 bars later.
 2554|                 from features.feature_pipeline import required_warmup_rows
 2555|                 _pipeline_warmup = required_warmup_rows()
 2556|                 if int(self.cfg.warmup_candles) < _pipeline_warmup:
 2557|                     raise FeatureAlignmentError(
 2558|                         f"backtest.warmup_candles={self.cfg.warmup_candles} is shorter than the "
 2559|                         f"feature pipeline's canonical warmup ({_pipeline_warmup} rows dropped by "
 2560|                         f"FeaturePipeline.finalize()). Candles "
 2561|                         f"{self.cfg.warmup_candles}..{_pipeline_warmup - 1} would run through the "
 2562|                         f"CRT state machine with no feature row behind them. The pipeline warmup is "
 2563|                         f"derived from feature_pipeline.ma_periods[0] + "
 2564|                         f"(trend_strength_window - 1) + (zscore_window - 1). Raise "
 2565|                         f"backtest.warmup_candles to >= {_pipeline_warmup}, or shorten those windows."
 2566|                     )
 2567|             except FeatureAlignmentError:
 2568|                 raise   # a governed contract failure — never repackaged as a generic RuntimeError
 2569|             except TimeframeGuardError:
 2570|                 raise   # CH-timeframe-ssot-v1: a governed timeframe contract failure, same rule
 2571|             except Exception as _fp_err:
 2572|                 raise RuntimeError(
 2573|                     f"FeaturePipeline init FAILED for {self.csv_path} — "
 2574|                     f"cannot run backtest with broken feature pipeline. "
 2575|                     f"Use skip_features=True only for tuner workers that do not need feature columns. "
 2576|                     f"Root cause: {_fp_err}"
 2577|                 ) from _fp_err
 2578| 
 2579|         # Phase 2: FeatureMonitor for drift detection in replay loop
 2580|         try:
 2581|             from features.feature_monitor import FeatureMonitor
 2582|             from config_layer.production_config import get_prod_section
 2583|             try:
 2584|                 _fm_cfg = get_prod_section("feature_monitor")
 2585|             except Exception:
 2586|                 _fm_cfg = {}
 2587|             # Governed drift thresholds (config: feature_monitor.soft_drift_z /
 2588|             # hard_drift_z); defaults equal the historical hardcoded literals.
 2589|             self._monitor = FeatureMonitor(
 2590|                 window_size=int(_require_bt_cfg(_fm_cfg, "window_size", "feature_monitor")),
 2591|                 soft_threshold=float(_require_bt_cfg(_fm_cfg, "soft_drift_z", "feature_monitor")),
 2592|                 hard_threshold=float(_require_bt_cfg(_fm_cfg, "hard_drift_z", "feature_monitor")),
 2593|             )
 2594|             self._monitor_available = True
 2595|         except Exception as _fm_err:
 2596|             bt_log.error(
 2597|                 "FeatureMonitor init FAILED — drift detection is DISABLED for this run. "
 2598|                 "Root cause: %s", _fm_err
 2599|             )
 2600|             self._monitor = None
 2601|             self._monitor_available = False
 2602| 
 2603|         # Phase-5 scorer gate — choose based on scorer_mode
 2604|         if bt_config.scorer_mode == "static":
 2605|             self._scorer = CRTGaussianScorer()
 2606|         else:
 2607|             self._scorer = CRTCalibratedScorer()
 2608| 
 2609|         # Fusion JSONL — one file per run, scoped under the coin log dir
 2610|         # _RUN_ID imported above alongside init_coin_logging
 2611|         from utils.trade_logger import TradeLogger as _TradeLogger
 2612|         _run_log_dir = Path("logs") / f"run_{_RUN_ID}" / bt_config.instrument
 2613|         _run_log_dir.mkdir(parents=True, exist_ok=True)
 2614|         self._trade_logger = _TradeLogger(_run_log_dir / f"{bt_config.instrument}_fusion.jsonl")
 2615| 
 2616|         # M1 Part 2 — per-episode LLM log (deterministic, read-only projection)
 2617|         from utils.episode_summarizer import EpisodeSummarizer as _EpisodeSummarizer
 2618|         self._episode_summarizer = _EpisodeSummarizer(
 2619|             instrument=bt_config.instrument, run_id=_RUN_ID
 2620|         )
 2621| 
 2622|         # Phase C — SignalBeliefTracker lifecycle container.
 2623|         # RuntimeContext owns the BeliefRegistry; EngineRunner only reads it.
 2624|         # Isolated per BacktestRunner instance — no module-global state.
 2625|         try:
 2626|             from core.signal_belief_tracker import RuntimeContext as _RuntimeContext, BeliefRegistry as _BeliefRegistry
 2627|             from config_layer.production_config import get_prod_section as _gps
 2628|             _belief_cfg = (_gps("engine_runner") or {}).get("signal_belief", {})
 2629|             self._runtime_ctx = _RuntimeContext(
 2630|                 belief_registry=_BeliefRegistry(_belief_cfg)
 2631|             )
 2632|         except Exception as _bel_err:
 2633|             bt_log.warning(
 2634|                 "BeliefRegistry init FAILED — belief gate DISABLED for this run. "
 2635|                 "Root cause: %s", _bel_err
 2636|             )
 2637|             self._runtime_ctx = None
 2638| 
 2639|         # ── StrategyOrchestrator (parallel entry families: S1-S10) ─────────────
 2640|         # Runs all 10 strategies per candle and produces consensus signal.
 2641|         # Consensus score is injected into EngineRunner context as
 2642|         # strategy_consensus_score, consumed by FusionEngine when
 2643|         # weight_strategy_consensus > 0 in production config.
 2644|         try:
 2645|             from strategies.strategy_orchestrator import StrategyOrchestrator
 2646|             self._orch = StrategyOrchestrator(
 2647|                 pair=bt_config.instrument,
 2648|                 timeframe="M15",
 2649|             )
 2650|             self._orch_available = True
 2651|             bt_log.info("StrategyOrchestrator initialised for %s", bt_config.instrument)
 2652|         except Exception as _orch_err:
 2653|             bt_log.warning(
 2654|                 "StrategyOrchestrator init FAILED — strategy consensus DISABLED "
 2655|                 "for this run. Root cause: %s", _orch_err
 2656|             )
 2657|             self._orch = None
 2658|             self._orch_available = False

### config_layer.crt_config_provenance:assert_product_crt_config  (src/config_layer/crt_config_provenance.py:194-209)
  194| def assert_product_crt_config(
  195|     cfg: CRTConfig,
  196|     *,
  197|     context: str,
  198|     allow_router_base: bool = False,
  199| ) -> ConstructionMode:
  200|     """P2 fail-closed for product entry points (BacktestRunner, etc.).
  201| 
  202|     Allows PRODUCTION_MERGED and EXPLICIT always.
  203|     Allows ROUTER_BASE only when allow_router_base=True (escape hatch).
  204|     Rejects SCHEMA and UNKNOWN always on product paths.
  205|     """
  206|     allowed: set[ConstructionMode] = set(PRODUCT_ADMISSIBLE_MODES)
  207|     if allow_router_base:
  208|         allowed.add(ConstructionMode.ROUTER_BASE)
  209|     return require_mode(cfg, allowed, context=context, fail_closed=True)

### config_layer.crt_config_provenance:require_mode  (src/config_layer/crt_config_provenance.py:163-191)
  163| def require_mode(
  164|     cfg: CRTConfig,
  165|     allowed: set[ConstructionMode] | frozenset[ConstructionMode],
  166|     *,
  167|     context: str = "",
  168|     fail_closed: bool,
  169| ) -> ConstructionMode:
  170|     """Check construction mode against *allowed*.
  171| 
  172|     * fail_closed=True: raise on mismatch (product paths).
  173|     * fail_closed=False: warn only (a caller-declared choice; EPIC-84 removed the
  174|       CRT_CONFIG_STRICT environment switch, so strictness never depends on the environment).
  175|     """
  176|     prov = get_provenance(cfg)
  177|     mode = prov.mode
  178|     if mode in allowed:
  179|         return mode
  180| 
  181|     msg = (
  182|         f"CRTConfig mode {mode.value} not in {[m.value for m in allowed]} "
  183|         f"context={context!r} instrument={prov.instrument!r}. "
  184|         f"Use load_prod_config_from_registry for PRODUCTION_MERGED, "
  185|         f"mark_explicit()/from_existing for EXPLICIT tests, or "
  186|         f"allow_router_crt_config=True only when ROUTER_BASE is intentional."
  187|     )
  188|     if fail_closed:
  189|         raise RuntimeError(f"F-057 product gate: {msg}")
  190|     logger.warning("F-057 observe (non-strict): %s", msg)
  191|     return mode

### config_layer.crt_config_provenance:get_provenance  (src/config_layer/crt_config_provenance.py:129-139)
  129| def get_provenance(cfg: CRTConfig) -> CRTConfigProvenance:
  130|     """Return provenance or UNKNOWN if never stamped (this process)."""
  131|     with _lock:
  132|         return _registry.get(
  133|             id(cfg),
  134|             CRTConfigProvenance(
  135|                 mode=ConstructionMode.UNKNOWN,
  136|                 stamped_utc="",
  137|                 note="no stamp in this process",
  138|             ),
  139|         )

### runtime.backtest_v2:_build_provenance_base  (src/runtime/backtest_v2.py:2330-2358)
 2330| def _build_provenance_base(instrument: str, strategy_id: str) -> dict:
 2331|     """Resolve the run-level provenance fields once (config version/hash, model
 2332|     pins, strategy id). Best-effort — never raises; a resolution failure just
 2333|     means those fields stay None on every trade this run opens."""
 2334|     from config_layer.production_config import get_prod_metadata
 2335| 
 2336|     base = {
 2337|         "config_version":    PROD_VERSION,
 2338|         "config_hash":       None,
 2339|         "promotion_version": PROD_VERSION,
 2340|         "model_version":     None,
 2341|         "strategy_id":       strategy_id or None,
 2342|     }
 2343|     try:
 2344|         meta = get_prod_metadata()
 2345|         base["config_hash"] = meta.get("config_hash")
 2346|     except Exception as _meta_exc:  # noqa: BLE001
 2347|         bt_log.debug("Provenance: get_prod_metadata failed: %s", _meta_exc)
 2348| 
 2349|     try:
 2350|         from strategies.strategy_registry import StrategyRegistry
 2351|         pkg = StrategyRegistry().resolve_for_instrument(instrument, name=(strategy_id or None))
 2352|         base["model_version"] = _model_version_string(pkg)
 2353|         if not strategy_id:
 2354|             base["strategy_id"] = pkg.name
 2355|     except Exception as _pkg_exc:  # noqa: BLE001
 2356|         bt_log.debug("Provenance: StrategyPackage resolution failed: %s", _pkg_exc)
 2357| 
 2358|     return base

### runtime.backtest_v2:_model_version_string  (src/runtime/backtest_v2.py:2321-2327)
 2321| def _model_version_string(pkg) -> str:
 2322|     """Compact single-string join of a StrategyPackage's model pins — fits
 2323|     TradeProvenanceV1.model_version (Optional[str]) without widening its schema."""
 2324|     if pkg is None:
 2325|         return ""
 2326|     parts = [f"{k}={v}" for k, v in pkg.model.items() if v is not None]
 2327|     return ";".join(parts)

### strategies.strategy_registry:StrategyRegistry.resolve_for_instrument  (src/strategies/strategy_registry.py:82-96)
   82|     def resolve_for_instrument(self, instrument: str, name: Optional[str] = None) -> StrategyPackage:
   83|         """Load the saved package for `instrument` if one exists; otherwise build
   84|         (but do not persist) a live projection of the ACTIVE config. This is the
   85|         call research harnesses / BacktestConfig should use — it never silently
   86|         invents thresholds, it either loads a named snapshot or projects the
   87|         current governed config."""
   88|         strategy_name = name or f"active_{instrument.lower()}"
   89|         for p in self.list_paths():
   90|             try:
   91|                 pkg = StrategyPackage.from_dict(json.loads(p.read_text(encoding="utf-8")))
   92|             except Exception:
   93|                 continue
   94|             if pkg.name == strategy_name:
   95|                 return pkg
   96|         return StrategyPackage.from_active_config(instrument, name=strategy_name)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- utils.logging_config:init_coin_logging  src/utils/logging_config.py:220  `def init_coin_logging(symbol: str) -> None:`  - Attach per-coin file handlers to all flow loggers and engine loggers.
- utils.sweep_trace_logger:SweepTraceLogger.__init__  src/utils/sweep_trace_logger.py:188  `def __init__(self, run_id: str, instrument: str) -> None:`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- runtime.backtest_v2:_validate_gap_reset_vs_bar_size  src/runtime/backtest_v2.py:4603  `def _validate_gap_reset_vs_bar_size(cfg: "BacktestConfig", timestamps) -> None:`  - CH-timeframe-ssot-v1 (G2): the session-gap reset fires when the gap between consecutive bars exceeds
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:required_warmup_rows  src/features/feature_pipeline.py:284  `def required_warmup_rows(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the canonical feature warmup (rows `finalize()` drops).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_monitor:FeatureMonitor.__init__  src/features/feature_monitor.py:74  `def __init__(`
- runtime.backtest_v2:_require_bt_cfg  src/runtime/backtest_v2.py:149  `def _require_bt_cfg(cfg: dict, key: str, section: str) -> object:`  - Strict CONFIG accessor — raises if absent (T-22, CLAUDE.md Section 6.5: no silent
- runtime.backtest_v2:CRTCalibratedScorer.__init__  src/runtime/backtest_v2.py:2296  `def __init__(self):`
TRIVIAL (omitted, <= 4 lines): StrategyRegistry.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], core.signal_belief_tracker.RuntimeContext, data_ingestion.ohlcv_schema.DatasetIntegrityError, data_ingestion.ohlcv_schema.FeatureAlignmentError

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


============================== PACKET A-0318 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0318 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_orch_cfg -> require_all -> StrategyOrchestrator._build_strategies [i] -> _safe -> _fitness_score [i] -> _clamp -> _aggregate_metrics [i] -> _run_quality_gates [i]
- Called from: agent.groq_client:GroqClient.__init__, agent.groq_client:_load_cfg, config_layer.config_validator:ConfigValidator.validate, config_layer.config_validator:_run_instrument, config_layer.execution_planner:ExecutionPlannerV1_2.__init__
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### strategies.strategy_orchestrator:_load_orch_cfg  (src/strategies/strategy_orchestrator.py:85-97)
   85| def _load_orch_cfg() -> dict:
   86|     try:
   87|         cfg = get_prod_section("strategy_orchestrator")
   88|     except RuntimeError as exc:
   89|         raise ConfigKeyMissingError(
   90|             ["strategy_orchestrator"],
   91|             section="<root>",
   92|             consumer="StrategyOrchestrator",
   93|         ) from exc
   94|     return require_all(
   95|         cfg, _ORCH_KEYS,
   96|         section_name="strategy_orchestrator", consumer="StrategyOrchestrator",
   97|     )

### config_layer.strict_config:require_all  (src/config_layer/strict_config.py:109-127)
  109| def require_all(
  110|     section: Mapping,
  111|     keys: Iterable[str],
  112|     *,
  113|     section_name: str,
  114|     consumer: str,
  115|     version: str | None = None,
  116|     source: str | None = None,
  117| ) -> dict[str, Any]:
  118|     """Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys."""
  119|     sec = _check_mapping(section, section_name, consumer, version, source)
  120|     wanted = list(keys)
  121|     absent = [k for k in wanted if k not in sec]
  122|     if absent:
  123|         raise ConfigKeyMissingError(
  124|             absent, section=section_name, consumer=consumer,
  125|             version=version, source=source,
  126|         )
  127|     return {k: sec[k] for k in wanted}

### strategies.strategy_orchestrator:StrategyOrchestrator._build_strategies  (src/strategies/strategy_orchestrator.py:388-402)
  388|     def _build_strategies(self) -> Dict[str, BaseStrategy]:
  389|         enabled: List[str] = list(self._cfg["enabled_strategies"])
  390|         strategies: Dict[str, BaseStrategy] = {}
  391|         for sid in enabled:
  392|             cls = _STRATEGY_CLASSES.get(sid)
  393|             if cls is None:
  394|                 logger.warning("Unknown strategy ID %s — skipped", sid)
  395|                 continue
  396|             try:
  397|                 strategies[sid] = cls(pair=self.pair, timeframe=self.timeframe)
  398|             except Exception as exc:
  399|                 logger.error("Failed to instantiate %s: %s", sid, exc)
  400|                 if not self._cfg["fail_open"]:
  401|                     raise
  402|         return strategies

### config_layer.config_validator:_fitness_score  (src/config_layer/config_validator.py:122-144)
  122| def _fitness_score(
  123|     win_rate: float,
  124|     expectancy_rr: float,
  125|     trade_count: int,
  126|     max_drawdown_pct: float,
  127|     weights: dict = _FITNESS_WEIGHTS,
  128|     count_target: int = _TRADE_COUNT_TARGET,
  129| ) -> float:
  130|     """
  131|     Compute a [0, 1]-ish fitness score from backtest metrics.
  132|     Lower drawdown is better. Higher expectancy, win_rate, trade_count -> better.
  133|     """
  134|     exp_norm   = _clamp((expectancy_rr + 2.0) / 4.0)      # [-2, +2] -> [0, 1]
  135|     wr_norm    = _clamp(win_rate)
  136|     count_norm = _clamp(trade_count / count_target)
  137|     dd_norm    = _clamp(1.0 - max_drawdown_pct)            # lower DD is better
  138| 
  139|     return (
  140|         weights.get("expectancy_rr",    0.5) * exp_norm
  141|         + weights.get("win_rate",       0.2) * wr_norm
  142|         + weights.get("trade_count_norm", 0.2) * count_norm
  143|         + weights.get("drawdown",       0.1) * dd_norm
  144|     )

### config_layer.config_validator:_aggregate_metrics  (src/config_layer/config_validator.py:192-233)
  192| def _aggregate_metrics(per_instrument: dict) -> dict:
  193|     """Compute cross-instrument aggregate from per-instrument results."""
  194|     valid = {k: v for k, v in per_instrument.items() if v.get("score", -999) > -999.0}
  195|     if not valid:
  196|         return {
  197|             "final_score":         -999.0,
  198|             "mean_score":          -999.0,
  199|             "consistency_penalty": 0.0,
  200|             "total_trades":        0,
  201|             "max_drawdown_across": 1.0,
  202|         }
  203| 
  204|     scores = [v["score"] for v in valid.values()]
  205|     mean_s = sum(scores) / len(scores)
  206| 
  207|     # Consistency penalty: std-dev of scores across instruments
  208|     if len(scores) > 1:
  209|         var = sum((s - mean_s) ** 2 for s in scores) / len(scores)
  210|         std = math.sqrt(var)
  211|     else:
  212|         std = 0.0
  213| 
  214|     # [trust-layer F5, 2026-06-10] HALF the cross-instrument score std-dev, used here as
  215|     # a penalty folded into final_score. Distinct from PromotionManager's `score_std_dev`
  216|     # (the FULL std, logged as telemetry) — different role, not a duplicate metric.
  217|     consistency_penalty = round(std * 0.5, 4)   # half std-dev as penalty
  218|     final_score         = round(max(0.0, mean_s - consistency_penalty), 4)
  219|     total_trades        = sum(v["trades"] for v in valid.values())
  220|     max_dd              = max(v["max_drawdown"] for v in valid.values())
  221| 
  222|     # ROI is additive/measure-only — surfaced here but NEVER folded into final_score.
  223|     roi_vals = [v["total_return_pct"] for v in valid.values() if "total_return_pct" in v]
  224|     total_return_pct_across = round(sum(roi_vals) / len(roi_vals), 4) if roi_vals else 0.0
  225| 
  226|     return {
  227|         "final_score":         final_score,
  228|         "mean_score":          round(mean_s, 4),
  229|         "consistency_penalty": consistency_penalty,
  230|         "total_trades":        total_trades,
  231|         "max_drawdown_across": round(max_dd, 4),
  232|         "total_return_pct_across": total_return_pct_across,
  233|     }

### config_layer.config_validator:_run_quality_gates  (src/config_layer/config_validator.py:236-332)
  236| def _run_quality_gates(
  237|     per_instrument: dict,
  238|     metrics: dict,
  239|     params: dict,
  240| ) -> tuple[str, list[str], list[str]]:
  241|     """
  242|     Apply quality gates.
  243| 
  244|     Returns
  245|     -------
  246|     (decision, hard_failures, warnings)
  247|       decision: "APPROVE" | "REJECT"
  248|       hard_failures: reasons for hard rejection
  249|       warnings: soft-gate warnings
  250|     """
  251|     hard_failures: list[str] = []
  252|     warnings:      list[str] = []
  253| 
  254|     # -- Hard gates --------------------------------------------------
  255|     for inst, res in per_instrument.items():
  256|         if res.get("error"):
  257|             hard_failures.append(f"{inst}: backtest error -- {res['error']}")
  258|             continue
  259| 
  260|         tc = res.get("trades", 0)
  261|         if tc < _GATE_MIN_TRADES_PER_INSTRUMENT:
  262|             hard_failures.append(
  263|                 f"{inst}: only {tc} trade(s) -- minimum is {_GATE_MIN_TRADES_PER_INSTRUMENT}."
  264|             )
  265| 
  266|         dd = res.get("max_drawdown", 1.0)
  267|         if dd > _GATE_MAX_DRAWDOWN_PCT:
  268|             hard_failures.append(
  269|                 f"{inst}: drawdown {dd:.1%} exceeds hard limit {_GATE_MAX_DRAWDOWN_PCT:.0%}."
  270|             )
  271| 
  272|     # Final score below APPROVE threshold
  273|     final = metrics.get("final_score", -999.0)
  274|     if final < _GATE_SCORE_THRESHOLD:
  275|         hard_failures.append(
  276|             f"Final fitness score {final:.4f} below approval threshold {_GATE_SCORE_THRESHOLD}."
  277|         )
  278| 
  279|     # -- Soft gates (warnings only) -----------------------------------
  280|     for inst, res in per_instrument.items():
  281|         if res.get("error"):
  282|             continue
  283|         wr  = res.get("win_rate", 0.0)
  284|         exp = res.get("expectancy_rr", 0.0)
  285|         tc  = res.get("trades", 0)
  286| 
  287|         if wr < _GATE_MIN_WIN_RATE:
  288|             warnings.append(f"{inst}: low win rate ({wr:.1%}).")
  289|         if exp < _GATE_MIN_EXPECTANCY:
  290|             warnings.append(f"{inst}: low expectancy ({exp:.3f}R).")
  291|         if tc < _TRADE_COUNT_TARGET:
  292|             warnings.append(
  293|                 f"{inst}: low trade count ({tc}) -- sample may be marginal."
  294|             )
  295| 
  296|     # Consistency warning
  297|     std_proxy = metrics.get("consistency_penalty", 0.0) * 2  # reverse penalty to std
  298|     if std_proxy > _GATE_MAX_SCORE_STD_DEV:
  299|         warnings.append(
  300|             f"High cross-instrument score variance (std~{std_proxy:.3f}). "
  301|             "Fitness may be instrument-specific, not general."
  302|         )
  303| 
  304|     # -- Goal Layer enforcement (DORMANT — only when goal.enforce=True) ------
  305|     # The Goal Layer is advisory-by-default; its report is emitted as backtest
  306|     # telemetry (see backtest_v2._attach_goal_report). Promotion only HARD-blocks
  307|     # on goal failure when the active config sets goal.enforce=True. Default
  308|     # enforce=False ⇒ this block is inert (zero behaviour change). config_validator
  309|     # has only the per-instrument subset of metrics, so trades_per_month / avg_rr
  310|     # report SKIP here (not counted as FAIL).
  311|     try:
  312|         from config_layer.goal_schema import load_goal_spec
  313|         from config_layer.goal_validator import GoalValidator
  314|         goal = load_goal_spec()
  315|         if goal.enabled and goal.enforce:
  316|             for inst, res in per_instrument.items():
  317|                 if res.get("error"):
  318|                     continue
  319|                 rpt = GoalValidator.evaluate({
  320|                     "win_rate":         _safe(res.get("win_rate")),
  321|                     "expectancy_r":     _safe(res.get("expectancy_rr")),
  322|                     "max_drawdown_pct": _safe(res.get("max_drawdown")),
  323|                 }, spec=goal)
  324|                 for fc in rpt.failed_criteria:
  325|                     hard_failures.append(f"{inst}: goal '{goal.goal_id}' FAIL -- {fc}")
  326|     except Exception as exc:
  327|         # Fail-OPEN on the enforcement path: a goal-load error must never silently
  328|         # REJECT a config. The advisory report still surfaces the gap in telemetry.
  329|         warnings.append(f"goal enforcement skipped (load error): {exc}")
  330| 
  331|     decision = "REJECT" if hard_failures else "APPROVE"
  332|     return decision, hard_failures, warnings
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:_check_mapping  src/config_layer/strict_config.py:75  `def _check_mapping(section: Any, section_name: str, consumer: str,`
- config_layer.goal_schema:load_goal_spec  src/config_layer/goal_schema.py:139  `def load_goal_spec(version: Optional[str] = None) -> GoalSpec:`  - Load the active `goal` spec. FAIL-SOFT: a missing section returns a
TRIVIAL (omitted, <= 4 lines): _safe, _clamp

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10], cls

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


============================== PACKET A-0322 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0322 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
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
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyRegistry.list_paths -> StrategyPackage.from_active_config [i] -> _resolve_model_pins -> _validate_gap_reset_vs_bar_size [i] -> modal_bar_minutes -> modal_gap_ns -> FeaturePipeline.__init__ [i] -> calendar_for_instrument
- Called from: bitnet.contract_c_trainer:build_dataset_from_csv, bitnet.population_label_audit:audit_csv, charts.chart_api:chart_payload, charts.resolver_overlay:build_and_cache, config_layer.rr.rr_dataset_builder:_build_canonical_features_df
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
### strategies.strategy_package:StrategyPackage.from_active_config  (src/strategies/strategy_package.py:69-116)
   69|     def from_active_config(
   70|         cls,
   71|         instrument: str,
   72|         name: Optional[str] = None,
   73|         version: Optional[str] = None,
   74|     ) -> "StrategyPackage":
   75|         """Project the ACTIVE production config + model registries into a
   76|         StrategyPackage for `instrument`. Raises if a required section is
   77|         missing (no silent default — CLAUDE.md §6.5).
   78|         """
   79|         meta = get_prod_metadata()
   80|         params = get_prod_section("params")
   81|         risk_cfg = get_prod_section("ultron_risk_gate")
   82|         planner_cfg = get_prod_section("execution_planner")
   83| 
   84|         thresholds = {
   85|             k: v for k, v in params.items()
   86|             if isinstance(v, (int, float)) and not isinstance(v, bool)
   87|         }
   88| 
   89|         model = _resolve_model_pins(instrument)
   90| 
   91|         risk = {
   92|             "max_risk_per_trade_pct": risk_cfg.get("max_risk_per_trade_pct"),
   93|             "max_portfolio_risk_pct": risk_cfg.get("max_portfolio_risk_pct"),
   94|             "max_trades_per_day":     risk_cfg.get("max_trades_per_day"),
   95|             "max_daily_loss_pct":     risk_cfg.get("max_daily_loss_pct"),
   96|             "min_rr_ratio":           risk_cfg.get("min_rr_ratio"),
   97|             "risk_percent":           planner_cfg.get("risk_percent"),
   98|         }
   99| 
  100|         provenance = {
  101|             "parent_config":       PROD_VERSION,
  102|             "config_hash":         meta.get("config_hash"),
  103|             "config_id":           meta.get("config_id"),
  104|             "promoted_at":         meta.get("promoted_at"),
  105|             "instrument":          instrument,
  106|         }
  107| 
  108|         return cls(
  109|             name=name or f"active_{instrument.lower()}",
  110|             version=version or PROD_VERSION,
  111|             features_used=tuple(CANONICAL_FEATURES),
  112|             thresholds=thresholds,
  113|             model=model,
  114|             risk=risk,
  115|             provenance=provenance,
  116|         )

### strategies.strategy_package:_resolve_model_pins  (src/strategies/strategy_package.py:119-138)
  119| def _resolve_model_pins(instrument: str) -> dict:
  120|     """Best-effort model-pin resolution — a registry lookup failure (e.g. no
  121|     active entry yet for this instrument/model family) degrades that single
  122|     pin to None rather than failing the whole package projection; this mirrors
  123|     the registries' own Optional[str] return contracts."""
  124|     from core import model_registry as _mr
  125| 
  126|     def _safe(fn, *args):
  127|         try:
  128|             return fn(*args)
  129|         except Exception:
  130|             return None
  131| 
  132|     return {
  133|         "gaussian_version":  _safe(_mr.get_active_version, instrument),
  134|         "zone_gate_version": _safe(_mr.get_active_zone_gate),
  135|         "rr_version":        _safe(_mr.get_active_rr),
  136|         "tradenet_version":  _safe(_mr.get_active_tradenet_version, instrument),
  137|         "bitnet":            None if not get_prod_section("crt_engine").get("use_bitnet") else "enabled",
  138|     }

### runtime.backtest_v2:_validate_gap_reset_vs_bar_size  (src/runtime/backtest_v2.py:4603-4616)
 4603| def _validate_gap_reset_vs_bar_size(cfg: "BacktestConfig", timestamps) -> None:
 4604|     """CH-timeframe-ssot-v1 (G2): the session-gap reset fires when the gap between consecutive bars exceeds
 4605|     `gap_reset_minutes`. If ONE bar is longer than that limit (e.g. 240-minute H4 bars against the 120-minute
 4606|     default), the detector fires on every bar and the engine resets continuously. Fail closed, naming the
 4607|     fix, instead of running a backtest whose state machine never survives a bar."""
 4608|     from features.calendar_periods import modal_bar_minutes
 4609| 
 4610|     bar = modal_bar_minutes(timestamps, min_share=0.5)
 4611|     if cfg.gap_reset_enabled and bar is not None and bar > cfg.gap_reset_minutes:
 4612|         raise TimeframeGuardError(
 4613|             f"G2 gap-reset mismatch: backtest.gap_reset_minutes={cfg.gap_reset_minutes} is shorter than one "
 4614|             f"{bar}-minute bar, so the gap detector would fire on every bar. Set gap_reset_minutes above the bar "
 4615|             f"size (a weekend/holiday gap is hours, so a few bars' worth is safe) or disable gap_reset_enabled."
 4616|         )

### features.calendar_periods:modal_gap_ns  (src/features/calendar_periods.py:71-89)
   71| def modal_gap_ns(timestamps, min_share: float = 0.0) -> "int | None":
   72|     """Most common positive gap between consecutive timestamps, in nanoseconds (the measured bar
   73|     interval; weekends and holidays are rare gaps and do not move the mode). None when fewer than
   74|     two timestamps or no positive gap, or when `min_share` > 0 and that gap is less than `min_share`
   75|     of all positive gaps (an irregular list of timestamps has no bar size to measure). Accepts
   76|     anything numpy reads as datetimes."""
   77|     import numpy as np  # local: this module otherwise imports no third-party code
   78| 
   79|     ts = np.asarray(timestamps, dtype="datetime64[ns]").astype(np.int64)
   80|     if len(ts) < 2:
   81|         return None
   82|     diffs = np.diff(ts)
   83|     pos = diffs[diffs > 0]
   84|     if len(pos) == 0:
   85|         return None
   86|     vals, counts = np.unique(pos, return_counts=True)
   87|     if min_share > 0 and counts.max() / len(pos) < min_share:
   88|         return None
   89|     return int(vals[np.argmax(counts)])

### features.feature_pipeline:FeaturePipeline.__init__  (src/features/feature_pipeline.py:443-489)
  443|     def __init__(
  444|         self,
  445|         df: pd.DataFrame,
  446|         monitor: Optional[FeatureMonitor] = None,
  447|         cfg: Optional[dict] = None,
  448|         calendar=None,
  449|         timeframe: str = "M15",
  450|     ):
  451|         # CH-timeframe-ssot-v1: every window below is a BAR COUNT tuned on M15, and the candle-pattern
  452|         # and indicator features describe ONE bar of the frame given. The declared timeframe must
  453|         # therefore equal the bar size actually measured in `df["timestamp"]`, else the features would
  454|         # silently describe a different candle than the caller thinks (fail closed).
  455|         from features.calendar_periods import BAR_MINUTES, modal_bar_minutes
  456|         if timeframe not in BAR_MINUTES:
  457|             raise ValueError(f"FeaturePipeline: unknown timeframe {timeframe!r}; expected one of {sorted(BAR_MINUTES)}")
  458|         # min_share: only a REGULAR series has a bar size to measure; an irregular list of timestamps is not checked
  459|         _measured = modal_bar_minutes(df["timestamp"], min_share=0.5) if "timestamp" in df.columns else None
  460|         if _measured is not None and _measured != BAR_MINUTES[timeframe]:
  461|             raise ValueError(
  462|                 f"FeaturePipeline: declared timeframe {timeframe!r} ({BAR_MINUTES[timeframe]} min) but the frame's "
  463|                 f"measured bar size is {_measured} min. Declare the real timeframe "
  464|                 f"(FeaturePipeline(df, timeframe=...)); do not run it on a frame of another bar size by accident."
  465|             )
  466|         if timeframe != "M15":
  467|             logger.warning(
  468|                 "FeaturePipeline on %s bars: indicator windows, swing/sweep lookbacks and warm-up are BAR COUNTS "
  469|                 "tuned on M15, so they span a different amount of time here.", timeframe)
  470|         self.timeframe = timeframe
  471|         # CH-corpus-clock-contract-v1: `df["timestamp"]` is canonical UTC. Day-of-week and the D1
  472|         # grid (PDH/PDL) are CALENDAR concepts: `calendar` (a features.market_calendar.CalendarSpec)
  473|         # is passed explicitly, else taken from the instrument the SSOT frame carries
  474|         # (`df.attrs["instrument"]`), else the UTC calendar (constructed frames).
  475|         if calendar is None:
  476|             from features.market_calendar import UTC_CALENDAR, calendar_for_instrument
  477|             _inst = df.attrs.get("instrument")
  478|             calendar = calendar_for_instrument(_inst) if _inst else UTC_CALENDAR
  479|         self.calendar = calendar
  480|         self.df = df.copy()
  481|         # Drift monitor: injected or created fresh (window_size=500 default).
  482|         # Pass an existing monitor to accumulate statistics across multiple run() calls.
  483|         self.monitor: FeatureMonitor = monitor if monitor is not None else FeatureMonitor()
  484|         # Indicator periods: optional injected cfg, else resolved from the active
  485|         # production config's 'feature_pipeline' section (CLAUDE.md Section 6.5
  486|         # exception, 2026-07-18). `cfg=None` means "resolve from canonical config",
  487|         # never "use a hardcoded fallback" -- resolution is strict, no silent defaults.
  488|         self._fp_cfg = _resolve_feature_pipeline_cfg(cfg)
  489|         self._validate_input()
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_monitor:FeatureMonitor.__init__  src/features/feature_monitor.py:74  `def __init__(`
- features.feature_pipeline:_resolve_feature_pipeline_cfg  src/features/feature_pipeline.py:201  `def _resolve_feature_pipeline_cfg(cfg: Optional[dict]) -> dict:`  - Resolve the feature_pipeline config section, strict on every key.
- features.feature_pipeline:FeaturePipeline._validate_input  src/features/feature_pipeline.py:494  `def _validate_input(self) -> None:`
- features.market_calendar:get_calendar  src/features/market_calendar.py:90  `def get_calendar(name: str) -> CalendarSpec:`
- features.market_calendar:calendar_name_for_instrument  src/features/market_calendar.py:98  `def calendar_name_for_instrument(symbol: Optional[str]) -> str:`  - Asset class -> calendar name, via the EXISTING classifier (no second suffix list).
TRIVIAL (omitted, <= 4 lines): StrategyRegistry.list_paths, modal_bar_minutes, calendar_for_instrument

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_safe, cls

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


============================== PACKET A-0216 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0216 (tier A) - root inout.alphavantage_candle_fetcher:_load_av_cfg
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_av_cfg -> AlphaVantageCandleFetcher.__init__ [i] -> AlphaVantageCandleFetcher.from_prod_config [i] -> AlphaVantageFetcherConfig.from_prod_config -> _require -> AlphaVantageFetcherConfig.from_section
- Called from: scripts.data.fetch_candles_alphavantage:main

CODE (only these functions are under review; STUBS are context only)
### inout.alphavantage_candle_fetcher:_load_av_cfg  (src/inout/alphavantage_candle_fetcher.py:74-88)
   74| def _load_av_cfg() -> dict:
   75|     """Load alphavantage_data section from production config. Raises if absent."""
   76|     try:
   77|         cfg = get_prod_section("alphavantage_data")
   78|     except ImportError as exc:
   79|         raise RuntimeError(
   80|             f"Failed to import production_config: {exc}. "
   81|             "Cannot load alphavantage_data settings."
   82|         ) from exc
   83|     if not cfg:
   84|         raise RuntimeError(
   85|             "alphavantage_data section missing from production config JSON. "
   86|             "Add it to configs/production/v1_multi_2026_03.json."
   87|         )
   88|     return cfg

### inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher.__init__  (src/inout/alphavantage_candle_fetcher.py:154-165)
  154|     def __init__(self, cfg: AlphaVantageFetcherConfig) -> None:
  155|         if cfg.interval not in self.SUPPORTED_INTERVALS:
  156|             raise ValueError(
  157|                 f"Unsupported interval '{cfg.interval}'. "
  158|                 f"Alpha Vantage FX_INTRADAY supports: {sorted(self.SUPPORTED_INTERVALS)}"
  159|             )
  160|         self._cfg = cfg
  161|         self._cfg.output_dir.mkdir(parents=True, exist_ok=True)
  162|         logger.info(
  163|             "AlphaVantageCandleFetcher ready | %s%s interval=%s out=%s",
  164|             cfg.from_symbol, cfg.to_symbol, cfg.interval, cfg.output_dir,
  165|         )

### inout.alphavantage_candle_fetcher:_require  (src/inout/alphavantage_candle_fetcher.py:63-71)
   63| def _require(cfg: dict, key: str) -> object:
   64|     """Strict accessor — raises KeyError with a helpful message if key is absent."""
   65|     if key not in cfg:
   66|         raise KeyError(
   67|             f"AlphaVantageCandleFetcher: required config key '{key}' missing from "
   68|             f"'alphavantage_data' section. Add it to "
   69|             f"configs/production/v1_multi_2026_03.json."
   70|         )
   71|     return cfg[key]

### inout.alphavantage_candle_fetcher:AlphaVantageFetcherConfig.from_section  (src/inout/alphavantage_candle_fetcher.py:113-124)
  113|     def from_section(cls, section: dict) -> "AlphaVantageFetcherConfig":
  114|         """Build config directly from the alphavantage_data section dict."""
  115|         return cls(
  116|             api_key=str(_require(section, "api_key")),
  117|             from_symbol=str(_require(section, "from_symbol")).upper(),
  118|             to_symbol=str(_require(section, "to_symbol")).upper(),
  119|             interval=str(_require(section, "interval")),
  120|             start_date=str(_require(section, "start_date")),
  121|             end_date=str(_require(section, "end_date")),
  122|             output_dir=Path(str(_require(section, "output_dir"))),
  123|             request_delay_s=float(_require(section, "request_delay_s")),
  124|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): AlphaVantageCandleFetcher.from_prod_config, AlphaVantageFetcherConfig.from_prod_config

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


============================== PACKET A-0217 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0217 (tier A) - root inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher.fetch
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AlphaVantageCandleFetcher.fetch -> AlphaVantageCandleFetcher._months_in_range -> AlphaVantageCandleFetcher._fetch_month -> AlphaVantageCandleFetcher._write_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher.fetch  (src/inout/alphavantage_candle_fetcher.py:172-225)
  172|     def fetch(self) -> Path:
  173|         """
  174|         Fetch all calendar months in [start_date, end_date), concatenate,
  175|         sort by timestamp, and write to a single CSV.
  176| 
  177|         Returns
  178|         -------
  179|         Path
  180|             Absolute path to the written CSV file.
  181| 
  182|         Raises
  183|         ------
  184|         RuntimeError
  185|             If no candles were returned across the entire date range.
  186|         """
  187|         months = self._months_in_range()
  188|         pair = f"{self._cfg.from_symbol}{self._cfg.to_symbol}"
  189|         logger.info(
  190|             "Fetching %s %s | %s -> %s (%d monthly request(s))",
  191|             pair, self._cfg.interval,
  192|             self._cfg.start_date, self._cfg.end_date, len(months),
  193|         )
  194| 
  195|         all_rows: List[dict] = []
  196|         for i, (year, month) in enumerate(months):
  197|             if i > 0:
  198|                 time.sleep(self._cfg.request_delay_s)
  199|             try:
  200|                 rows = self._fetch_month(year, month)
  201|                 logger.info("  %04d-%02d: %d candles", year, month, len(rows))
  202|                 all_rows.extend(rows)
  203|             except RuntimeError as exc:
  204|                 logger.warning("  %04d-%02d skipped: %s", year, month, exc)
  205| 
  206|         if not all_rows:
  207|             raise RuntimeError(
  208|                 f"No candles returned for {pair} on Alpha Vantage "
  209|                 f"({self._cfg.start_date} -> {self._cfg.end_date}). "
  210|                 "Check the pair symbols and API key."
  211|             )
  212| 
  213|         # Filter strictly to [start_date, end_date) in case AV returns adjacent months
  214|         start_dt = datetime.datetime.strptime(self._cfg.start_date, "%Y-%m-%d").replace(
  215|             tzinfo=datetime.timezone.utc
  216|         )
  217|         end_dt = datetime.datetime.strptime(self._cfg.end_date, "%Y-%m-%d").replace(
  218|             tzinfo=datetime.timezone.utc
  219|         )
  220|         all_rows = [r for r in all_rows if start_dt <= r["_dt"] < end_dt]
  221|         all_rows.sort(key=lambda r: r["_dt"])
  222| 
  223|         out_path = self._write_csv(all_rows, pair)
  224|         logger.info("Wrote %d candles -> %s", len(all_rows), out_path)
  225|         return out_path

### inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher._months_in_range  (src/inout/alphavantage_candle_fetcher.py:287-303)
  287|     def _months_in_range(self) -> List[Tuple[int, int]]:
  288|         """
  289|         Generate (year, month) tuples covering [start_date, end_date).
  290|         Includes the month containing start_date; excludes months after end_date.
  291|         """
  292|         start = datetime.datetime.strptime(self._cfg.start_date, "%Y-%m-%d")
  293|         end = datetime.datetime.strptime(self._cfg.end_date, "%Y-%m-%d")
  294|         result: List[Tuple[int, int]] = []
  295|         cur = datetime.datetime(start.year, start.month, 1)
  296|         while cur < end:
  297|             result.append((cur.year, cur.month))
  298|             # advance one month
  299|             if cur.month == 12:
  300|                 cur = datetime.datetime(cur.year + 1, 1, 1)
  301|             else:
  302|                 cur = datetime.datetime(cur.year, cur.month + 1, 1)
  303|         return result

### inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher._fetch_month  (src/inout/alphavantage_candle_fetcher.py:229-285)
  229|     def _fetch_month(self, year: int, month: int) -> List[dict]:
  230|         """
  231|         Fetch one calendar month of FX_INTRADAY candles from Alpha Vantage.
  232| 
  233|         Returns a list of row dicts with keys: _dt, timestamp, open, high,
  234|         low, close. Raises RuntimeError on API errors or empty responses.
  235|         """
  236|         params = {
  237|             "function": _AV_FUNCTION,
  238|             "from_symbol": self._cfg.from_symbol,
  239|             "to_symbol": self._cfg.to_symbol,
  240|             "interval": self._cfg.interval,
  241|             "outputsize": "full",
  242|             "month": f"{year:04d}-{month:02d}",
  243|             "apikey": self._cfg.api_key,
  244|         }
  245|         url = f"{_AV_BASE_URL}?{urllib.parse.urlencode(params)}"
  246|         logger.debug("GET %s", url.replace(self._cfg.api_key, "***"))
  247| 
  248|         try:
  249|             with urllib.request.urlopen(url, timeout=_REQUEST_TIMEOUT) as resp:
  250|                 raw = json.loads(resp.read().decode("utf-8"))
  251|         except urllib.error.URLError as exc:
  252|             raise RuntimeError(f"Network error fetching Alpha Vantage: {exc}") from exc
  253| 
  254|         # Alpha Vantage signals errors via top-level "Information" or "Error Message"
  255|         if "Error Message" in raw:
  256|             raise RuntimeError(f"Alpha Vantage API error: {raw['Error Message']}")
  257|         if "Information" in raw:
  258|             raise RuntimeError(f"Alpha Vantage rate limit or info: {raw['Information']}")
  259|         if "Note" in raw:
  260|             raise RuntimeError(f"Alpha Vantage note (likely rate limit): {raw['Note']}")
  261| 
  262|         series_key = f"Time Series FX ({self._cfg.interval})"
  263|         series: dict = raw.get(series_key, {})
  264|         if not series:
  265|             raise RuntimeError(
  266|                 f"No time series data in Alpha Vantage response for "
  267|                 f"{year:04d}-{month:02d}. Series key expected: '{series_key}'."
  268|             )
  269| 
  270|         rows: List[dict] = []
  271|         for ts_str, ohlc in series.items():
  272|             # AV timestamps are in US/Eastern by default; treat as UTC for forex
  273|             # (forex markets are 24h and AV's FX series uses UTC-aligned boundaries)
  274|             dt = datetime.datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S").replace(
  275|                 tzinfo=datetime.timezone.utc
  276|             )
  277|             rows.append({
  278|                 "_dt": dt,
  279|                 "timestamp": dt.strftime("%Y-%m-%d %H:%M:%S"),
  280|                 "open":  ohlc["1. open"],
  281|                 "high":  ohlc["2. high"],
  282|                 "low":   ohlc["3. low"],
  283|                 "close": ohlc["4. close"],
  284|             })
  285|         return rows

### inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher._write_csv  (src/inout/alphavantage_candle_fetcher.py:305-332)
  305|     def _write_csv(self, rows: List[dict], pair: str) -> Path:
  306|         """
  307|         Write sorted rows to a Tradelatest-compatible CSV.
  308| 
  309|         Columns: datetime (YYYY.MM.DD HH:MM), timestamp (YYYY-MM-DD HH:MM:SS),
  310|                  open, high, low, close, volume (always 0.0 — AV FX has no volume).
  311|         """
  312|         filename = f"{pair}_{self._cfg.interval}.csv"
  313|         out_path = self._cfg.output_dir / filename
  314| 
  315|         with open(out_path, "w", newline="", encoding="utf-8") as fh:
  316|             writer = csv.DictWriter(
  317|                 fh,
  318|                 fieldnames=["datetime", "timestamp", "open", "high", "low", "close", "volume"],
  319|             )
  320|             writer.writeheader()
  321|             for row in rows:
  322|                 writer.writerow({
  323|                     "datetime":  row["_dt"].strftime("%Y.%m.%d %H:%M"),
  324|                     "timestamp": row["timestamp"],
  325|                     "open":      row["open"],
  326|                     "high":      row["high"],
  327|                     "low":       row["low"],
  328|                     "close":     row["close"],
  329|                     "volume":    "0.0",
  330|                 })
  331| 
  332|         return out_path.resolve()
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`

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


============================== PACKET A-0218 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0218 (tier A) - root inout.hummingbot_candle_fetcher:_patch_bybit_params
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _patch_bybit_params -> _load_hb_cfg [i] -> HummingbotFetcherConfig.from_section [i] -> HummingbotCandleFetcher.__init__ [i] -> HummingbotCandleFetcher.from_prod_config [i] -> HummingbotFetcherConfig.from_prod_config -> _require -> _s_to_datetime_str [i]
- Called from: scripts.data.fetch_candles_hummingbot:main

CODE (only these functions are under review; STUBS are context only)
### inout.hummingbot_candle_fetcher:_patch_bybit_params  (src/inout/hummingbot_candle_fetcher.py:50-107)
   50| def _patch_bybit_params() -> None:
   51|     """
   52|     Fix Bybit v5 API param names in both spot and perpetual connectors.
   53| 
   54|     hummingbot sends 'startTime'/'endTime' but Bybit v5 requires 'start'/'end'.
   55|     Without this patch, the API ignores the date range and returns recent candles.
   56|     Applied once at module import; safe to call multiple times (idempotent).
   57|     """
   58|     try:
   59|         from hummingbot.data_feed.candles_feed.bybit_spot_candles import BybitSpotCandles          # type: ignore
   60|         from hummingbot.data_feed.candles_feed.bybit_spot_candles.constants import (               # type: ignore
   61|             INTERVALS as _SPOT_INTERVALS,
   62|             MAX_RESULTS_PER_CANDLESTICK_REST_REQUEST as _SPOT_MAX,
   63|         )
   64|         from hummingbot.data_feed.candles_feed.bybit_perpetual_candles import BybitPerpetualCandles # type: ignore
   65|         from hummingbot.data_feed.candles_feed.bybit_perpetual_candles.constants import (          # type: ignore
   66|             INTERVALS as _PERP_INTERVALS,
   67|             MAX_RESULTS_PER_CANDLESTICK_REST_REQUEST as _PERP_MAX,
   68|         )
   69|     except Exception as exc:
   70|         logger.debug("Bybit patch skipped (connector not available): %s", exc)
   71|         return
   72| 
   73|     def _spot_params(self, start_time=None, end_time=None, limit=None):
   74|         if limit is None:
   75|             limit = _SPOT_MAX
   76|         params = {
   77|             "category": "spot",
   78|             "symbol": self._ex_trading_pair,
   79|             "interval": _SPOT_INTERVALS[self.interval],
   80|             "limit": limit,
   81|         }
   82|         if start_time is not None or end_time is not None:
   83|             st = start_time if start_time is not None else (end_time - limit * self.interval_in_seconds)
   84|             et = end_time if end_time is not None else (start_time + limit * self.interval_in_seconds)
   85|             params["start"] = int(st) * 1000   # ms — Bybit v5 uses 'start', not 'startTime'
   86|             params["end"] = int(et) * 1000
   87|         return params
   88| 
   89|     def _perp_params(self, start_time=None, end_time=None, limit=None):
   90|         if limit is None:
   91|             limit = _PERP_MAX
   92|         params = {
   93|             "category": "linear",
   94|             "symbol": self._ex_trading_pair,
   95|             "interval": _PERP_INTERVALS[self.interval],
   96|             "limit": limit,
   97|         }
   98|         if start_time is not None or end_time is not None:
   99|             st = start_time if start_time is not None else (end_time - limit * self.interval_in_seconds)
  100|             et = end_time if end_time is not None else (start_time + limit * self.interval_in_seconds)
  101|             params["start"] = int(st) * 1000
  102|             params["end"] = int(et) * 1000
  103|         return params
  104| 
  105|     BybitSpotCandles._get_rest_candles_params = _spot_params       # type: ignore[method-assign]
  106|     BybitPerpetualCandles._get_rest_candles_params = _perp_params  # type: ignore[method-assign]
  107|     logger.debug("Bybit connector params patched (start/end instead of startTime/endTime)")

### inout.hummingbot_candle_fetcher:_load_hb_cfg  (src/inout/hummingbot_candle_fetcher.py:142-156)
  142| def _load_hb_cfg() -> dict:
  143|     """Load hummingbot_data section from production config. Raises if absent."""
  144|     try:
  145|         cfg = get_prod_section("hummingbot_data")
  146|     except ImportError as exc:
  147|         raise RuntimeError(
  148|             f"Failed to import production_config: {exc}. "
  149|             "Cannot load hummingbot_data settings."
  150|         ) from exc
  151|     if not cfg:
  152|         raise RuntimeError(
  153|             "hummingbot_data section missing from production config JSON. "
  154|             "Add it to configs/production/v1_multi_2026_03.json."
  155|         )
  156|     return cfg

### inout.hummingbot_candle_fetcher:HummingbotFetcherConfig.from_section  (src/inout/hummingbot_candle_fetcher.py:190-201)
  190|     def from_section(cls, section: dict) -> "HummingbotFetcherConfig":
  191|         """Build config directly from the hummingbot_data section dict."""
  192|         return cls(
  193|             exchange=str(_require(section, "exchange")),
  194|             trading_pair=str(_require(section, "trading_pair")),
  195|             interval=str(_require(section, "interval")),
  196|             start_date=str(_require(section, "start_date")),
  197|             end_date=str(_require(section, "end_date")),
  198|             output_dir=Path(str(_require(section, "output_dir"))),
  199|             instruments=list(_require(section, "instruments")),
  200|             max_records_per_request=int(_require(section, "max_records_per_request")),
  201|         )

### inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.__init__  (src/inout/hummingbot_candle_fetcher.py:227-244)
  227|     def __init__(self, cfg: HummingbotFetcherConfig) -> None:
  228|         if not _HB_AVAILABLE:
  229|             raise RuntimeError(
  230|                 "hummingbot package is required for HummingbotCandleFetcher. "
  231|                 "Install it with: pip install hummingbot  "
  232|                 "or: pip install -e '.[hummingbot]'"
  233|             )
  234|         if cfg.interval not in self.SUPPORTED_INTERVALS:
  235|             raise ValueError(
  236|                 f"Unsupported interval '{cfg.interval}'. "
  237|                 f"Choose from: {sorted(self.SUPPORTED_INTERVALS)}"
  238|             )
  239|         self._cfg = cfg
  240|         self._cfg.output_dir.mkdir(parents=True, exist_ok=True)
  241|         logger.info(
  242|             "HummingbotCandleFetcher ready | exchange=%s interval=%s out=%s",
  243|             cfg.exchange, cfg.interval, cfg.output_dir,
  244|         )

### inout.hummingbot_candle_fetcher:HummingbotFetcherConfig.from_prod_config  (src/inout/hummingbot_candle_fetcher.py:175-187)
  175|     def from_prod_config(cls, prod_cfg: dict) -> "HummingbotFetcherConfig":
  176|         """Build config from the top-level production JSON dict."""
  177|         s: dict = dict(_require(prod_cfg, "hummingbot_data"))
  178|         return cls(
  179|             exchange=str(_require(s, "exchange")),
  180|             trading_pair=str(_require(s, "trading_pair")),
  181|             interval=str(_require(s, "interval")),
  182|             start_date=str(_require(s, "start_date")),
  183|             end_date=str(_require(s, "end_date")),
  184|             output_dir=Path(str(_require(s, "output_dir"))),
  185|             instruments=list(_require(s, "instruments")),
  186|             max_records_per_request=int(_require(s, "max_records_per_request")),
  187|         )

### inout.hummingbot_candle_fetcher:_require  (src/inout/hummingbot_candle_fetcher.py:131-139)
  131| def _require(cfg: dict, key: str) -> object:
  132|     """Strict accessor — raises KeyError with a helpful message if key is absent."""
  133|     if key not in cfg:
  134|         raise KeyError(
  135|             f"HummingbotCandleFetcher: required config key '{key}' missing from "
  136|             f"'hummingbot_data' section. Add it to "
  137|             f"configs/production/v1_multi_2026_03.json."
  138|         )
  139|     return cfg[key]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): HummingbotCandleFetcher.from_prod_config, _s_to_datetime_str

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


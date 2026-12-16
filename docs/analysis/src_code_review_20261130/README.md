# src/ code review, 2026-11-30

Branch `semanticos_impl` against `origin/HEAD`. Read-only agent review; nothing was fixed.

125 findings: 92 important, 5 pre-existing, 28 nit. Full text per finding: `findings.json`.

**Research repair follow-up (30 November 2026):** The original 35 research findings have a separate source-repair and validation record in `HtmlArtifacts/research_audit_repairs_20261130.html` (CH-research-audit-repairs-20261130). Consult that record for current implementation and validation status. This review remains the historical pre-repair report; its line numbers and original verdicts are preserved, and historical results have not been rerun or certified.

**Status of claims.** `CONFIRMED` / `PLAUSIBLE` is the reviewing agent's own verdict. Treat each finding as a hypothesis until reproduced (CLAUDE.md 6.8). The "Re-checked" column marks the ones the main session checked. Line numbers are as of this review.

**Limits.** Slices R1, R2, R3, R6 and R8 hit the 12-finding cap, so lower-ranked findings may be missing. Several slices read only changed hunks of existing files; some files were not read (R1, R2).

| # | Severity | Verdict | Location | Finding | Re-checked |
|---|---|---|---|---|---|
| 1 | important | CONFIRMED | `src/agent/goal_loop.py:183` | Failed hygiene checks are reported as success |  |
| 2 | important | CONFIRMED | `src/agent/grok_agentic.py:219` | Ordinary words are extracted as instrument symbols |  |
| 3 | important | CONFIRMED | `src/agent/log_query.py:325` | log.query returns the oldest records, not newest |  |
| 4 | important | CONFIRMED | `src/agent/recipes/campaign_pipeline.py:20` | CampaignRunner's first step is always refused |  |
| 5 | important | CONFIRMED | `src/analytics/sl_tp_comparator.py:109` | Comparator pullback rule ignores trade direction |  |
| 6 | important | CONFIRMED | `src/analytics/sl_tp_comparator.py:138` | Legacy SL/TP use relative ATR in price units |  |
| 7 | important | CONFIRMED | `src/analytics/sl_tp_comparator.py:384` | Net CRT returns compared with gross legacy returns |  |
| 8 | important | CONFIRMED | `src/analytics/sl_tp_comparator.py:406` | Legacy simulation skips the first post-entry bar |  |
| 9 | important | CONFIRMED | `src/bitnet/contract_c_trainer.py:230` | BitNet labels use ATR/close as a price distance | source read |
| 10 | important | CONFIRMED | `src/charts/chart_api.py:521` | Trades and pins in the last higher-TF bar disappear |  |
| 11 | important | CONFIRMED | `src/charts/resolver_overlay.py:319` | Lifecycle track keeps closed or refused trades open |  |
| 12 | important | CONFIRMED | `src/config_layer/crt_engine_v2.py:2504` | BitNet gets sweep age instead of retest age |  |
| 13 | important | CONFIRMED | `src/config_layer/crt_gaussian_scorer.py:79` | CRTGaussianScorer() raises ImportError |  |
| 14 | important | CONFIRMED | `src/config_layer/execution_planner.py:353` | Ambiguous-sweep return is in the wrong function |  |
| 15 | important | CONFIRMED | `src/control_plane/dashboard_api.py:604` | Gaussian promote reports success but runtime ignores it |  |
| 16 | important | CONFIRMED | `src/control_plane/jobs.py:240` | Log monitors point at a log file no longer written |  |
| 17 | important | CONFIRMED | `src/control_plane/registry.py:432` | Dashboard backtests silently override active config | source read |
| 18 | important | CONFIRMED | `src/control_plane/registry.py:474` | live.inout_runner points to a removed module |  |
| 19 | important | CONFIRMED | `src/control_plane/registry.py:498` | Scanner and auto_train commands always fail |  |
| 20 | important | PLAUSIBLE | `src/control_plane/research_execution.py:498` | Failed job launch permanently spends the holdout |  |
| 21 | important | CONFIRMED | `src/control_plane/server.py:1646` | Wildcard CORS lets other websites drive control plane | preflight reproduced live; no POST sent |
| 22 | important | CONFIRMED | `src/control_plane/server.py:2005` | /ui_kits/ static route allows path traversal | reproduced live with a harmless file |
| 23 | important | CONFIRMED | `src/core/gate_intelligence.py:327` | legacy_relative basis now rejects every trade |  |
| 24 | important | CONFIRMED | `src/core/model_registry.py:640` | Gaussian loader looks only for EURUSD, gets none | source + registry JSON |
| 25 | important | CONFIRMED | `src/core/ultron_risk_gate_wrapper.py:120` | Regime risk scaling no longer changes live size | source read |
| 26 | important | PLAUSIBLE | `src/data_ingestion/corpus_store.py:207` | build() caches old corpus for a newer XAUUSD file |  |
| 27 | important | CONFIRMED | `src/data_ingestion/corpus_store.py:580` | Rows with extra field stay on broker time as UTC |  |
| 28 | important | PLAUSIBLE | `src/data_ingestion/dataset_integrity.py:387` | Future-bar check compares broker time with UTC |  |
| 29 | important | CONFIRMED | `src/data_ingestion/dataset_integrity.py:630` | Off-session rows hide missing candles |  |
| 30 | important | CONFIRMED | `src/data_ingestion/historical_fetcher.py:318` | Empty DB result never falls back to CSV |  |
| 31 | important | PLAUSIBLE | `src/data_ingestion/historical_fetcher.py:496` | MT5 server time is stored as UTC |  |
| 32 | important | CONFIRMED | `src/data_ingestion/historical_fetcher.py:561` | CSV fallback drops every space-separated timestamp |  |
| 33 | important | CONFIRMED | `src/engines/live_engine.py:421` | Hot reload keeps stale bypass flag and feature order |  |
| 34 | important | CONFIRMED | `src/engines/zone_cluster_score.py:68` | Zone reload schema error lets the bar pass the gate | source path read |
| 35 | important | CONFIRMED | `src/events/event_fabric.py:153` | Event timestamps are local time labelled UTC |  |
| 36 | important | CONFIRMED | `src/features/feature_pipeline.py:1033` | One flat bar aborts the whole feature build |  |
| 37 | important | CONFIRMED | `src/governance/measurement_result_log.py:291` | F-083 audit ignores the result line's own mt00 |  |
| 38 | important | CONFIRMED | `src/governance/portfolio_validation.py:338` | BacktestConfig lacks required construction_route |  |
| 39 | important | CONFIRMED | `src/governance/promotion_manager.py:108` | New required csv_paths breaks promote_v2.py |  |
| 40 | important | CONFIRMED | `src/governance/promotion_manager.py:522` | Promotion activates a config built on the old v1 base | source + base-config key diff (config keys only) |
| 41 | important | CONFIRMED | `src/governance/promotion_manager.py:695` | from-report re-validates only the CSVs it finds | source read |
| 42 | important | CONFIRMED | `src/governance/run_identity.py:131` | Empty records marked VERIFIED are allowed to join |  |
| 43 | important | CONFIRMED | `src/governance/semantic_objects.py:246` | Relative imports in __init__.py resolve one level high |  |
| 44 | important | CONFIRMED | `src/governance/strategy_backtest.py:234` | Bar touching both TP and SL is counted as a win | source read |
| 45 | important | CONFIRMED | `src/governance/strategy_backtest.py:259` | Governance max drawdown ignores losses from a peak | source read |
| 46 | important | CONFIRMED | `src/identity/certify.py:131` | Reused store can certify a new corpus from old rows |  |
| 47 | important | CONFIRMED | `src/identity/hashes.py:28` | SHA cache can return another buffer's digest |  |
| 48 | important | PLAUSIBLE | `src/inout/live_rail/binance_ws_adapter.py:129` | Spot bookTicker is dropped, so no ticks may be emitted |  |
| 49 | important | PLAUSIBLE | `src/live/mt5_bridge.py:299` | MT5 partial fill is reported as a failed order |  |
| 50 | important | CONFIRMED | `src/live/order_manager.py:128` | Late accepted order is rejected and can be resent |  |
| 51 | important | CONFIRMED | `src/llm_research/forward_tester.py:207` | Forward test crashes at the end on policy._source |  |
| 52 | important | CONFIRMED | `src/llm_research/pattern_extractor.py:163` | Every parsed LLM policy is replaced by fallback |  |
| 53 | important | CONFIRMED | `src/portfolio/correlation_engine.py:256` | Correlation pairs closes from different dates |  |
| 54 | important | CONFIRMED | `src/replay/replay_memory_engine.py:511` | v2_gaussian registry puts every record in cluster 0 |  |
| 55 | important | CONFIRMED | `src/research/clean_labels/builder.py:167` | _feature_vector never returns a vector; all rows dropped |  |
| 56 | important | CONFIRMED | `src/research/cli.py:117` | trades_per_month divides window trades by full-file span |  |
| 57 | important | CONFIRMED | `src/research/envelope_offline/train.py:105` | Spearman IC ignores ties, inflating head IC |  |
| 58 | important | CONFIRMED | `src/research/evidence/atlases.py:281` | state_value_surface crashes on a None e_time_to_mfe |  |
| 59 | important | CONFIRMED | `src/research/evidence/context_attribution.py:271` | Holdout split uses UTC times against a broker-time cutoff |  |
| 60 | important | CONFIRMED | `src/research/evidence/queries.py:461` | exit_research crashes when a path-label column is missing |  |
| 61 | important | CONFIRMED | `src/research/hypotheses/weekly_sweep_reversal.py:130` | TP overshoots the opposite weekly boundary |  |
| 62 | important | CONFIRMED | `src/research/measurement/trade_lifecycle_engine.py:184` | Scanner/oracle horizon mismatch crashes measure() |  |
| 63 | important | PLAUSIBLE | `src/research/measurement/walk_ledger.py:382` | Ledger stamp omits risk array; stale rows read as FRESH |  |
| 64 | important | CONFIRMED | `src/research/model_runners/adapters/crt_state_machine.py:49` | CRT seed bars use broker clock and skip a gap |  |
| 65 | important | CONFIRMED | `src/research/model_runners/adapters/execution_plan.py:324` | position_size_hint is INR / price distance, not lots |  |
| 66 | important | CONFIRMED | `src/research/mt5_cost_calibration.py:894` | Cost-prior verdict text inverted (conservative/generous) |  |
| 67 | important | CONFIRMED | `src/research/ohlcv_volume_semantics.py:428` | Test 2 matches UTC corpus rows to broker-time bars |  |
| 68 | important | CONFIRMED | `src/research/probes/excursion.py:54` | GAP_THRESHOLD undefined: NameError on every call |  |
| 69 | important | CONFIRMED | `src/research/probes/phase1_replay.py:72` | math not imported: tb_to_long_short NameError |  |
| 70 | important | CONFIRMED | `src/research/secondlow_v1/depth_metrics.py:42` | rolling_min_zscore uses the full current day (lookahead) |  |
| 71 | important | PLAUSIBLE | `src/research/strategy_execution.py:302` | Warmup-only strategy errors mark report INCOMPLETE |  |
| 72 | important | PLAUSIBLE | `src/research/study/input_selection.py:383` | Leave-one-window-out purge only covers rows before the test window |  |
| 73 | important | CONFIRMED | `src/research/sujan_crt/driver.py:69` | Wrong-side D1 target gets mirrored to the profit side |  |
| 74 | important | CONFIRMED | `src/research/sujan_manipulation/parquet_check.py:114` | Cross-check joins broker-time labels to UTC bars |  |
| 75 | important | CONFIRMED | `src/research/timeframe_build.py:59` | Window membership keeps HTF bar straddling window end |  |
| 76 | important | CONFIRMED | `src/runtime/backtest_v2.py:2278` | Opening-gap stop fill is skipped for the TP1 runner |  |
| 77 | important | CONFIRMED | `src/runtime/backtest_v2.py:5495` | Undefined _corpus_range crashes a zero-candle run | source search |
| 78 | important | CONFIRMED | `src/runtime/backtest_v2.py:6202` | CLI cost flags leave cost identity stale or do not apply |  |
| 79 | important | CONFIRMED | `src/runtime/live_rail_orchestrator.py:228` | Live rail hangs when the bar-building task fails |  |
| 80 | important | PLAUSIBLE | `src/runtime/live_rail_orchestrator.py:491` | Paper rail daily loss is gross, backtest gate is net |  |
| 81 | important | CONFIRMED | `src/semantics/execution/carry.py:83` | Triple swap is charged on the wrong night |  |
| 82 | important | CONFIRMED | `src/semantics/integration/checks.py:423` | C5/C6 model different entry and exit rules than the engine |  |
| 83 | important | CONFIRMED | `src/semantics/integration/observe.py:194` | Engine recorder patches the wrong module; run always fails |  |
| 84 | important | CONFIRMED | `src/strategies/strategy_orchestrator.py:373` | S11-S17 'zero weight' strategies vote at full weight | source + active config |
| 85 | important | CONFIRMED | `src/training/stage1_dataset_builder.py:345` | HIGH_VOLATILITY label is effectively unreachable |  |
| 86 | important | CONFIRMED | `src/uat/monte_carlo.py:167` | Too few trades reports the ruin gate as passed |  |
| 87 | important | CONFIRMED | `src/uat/safety_state.py:141` | Stale entry consumers permanently block resume |  |
| 88 | important | CONFIRMED | `src/utils/duckdb_query.py:171` | Read-only DuckDB guard can be bypassed three ways |  |
| 89 | important | CONFIRMED | `src/utils/parquet_store.py:276` | Mixed int/float dict children read back as strings |  |
| 90 | important | CONFIRMED | `src/utils/parquet_store.py:324` | JSON-column fallback sorts dict keys, reordering features |  |
| 91 | important | CONFIRMED | `src/utils/run_linkage.py:133` | Another run's logs get attached to any run_id |  |
| 92 | important | CONFIRMED | `src/validation_access/ladder.py:241` | Implementation rung passes on empty or failed evidence |  |
| 93 | pre_existing | CONFIRMED | `src/control_plane/jobs.py:275` | Stop on a queued run is silently ignored |  |
| 94 | pre_existing | CONFIRMED | `src/control_plane/registry.py:1200` | String 'false' enables boolean CLI flags |  |
| 95 | pre_existing | CONFIRMED | `src/governance/expansion_integration.py:241` | Expansion forward test always fails and rejects tiers |  |
| 96 | pre_existing | PLAUSIBLE | `src/governance/portfolio_validation.py:522` | Portfolio journal rebuild uses missing import and fields |  |
| 97 | pre_existing | PLAUSIBLE | `src/training/train_pipeline.py:311` | Temporal split can leak across multiple log files |  |
| 98 | nit | CONFIRMED | `src/config_layer/htf_state.py:107` | expansion_min_range_ratio has no effect |  |
| 99 | nit | CONFIRMED | `src/config_layer/model_resolver.py:126` | Unmapped instrument resolves another symbol's model |  |
| 100 | nit | CONFIRMED | `src/control_plane/context_report.py:331` | Missing API key raises instead of returning an error |  |
| 101 | nit | PLAUSIBLE | `src/control_plane/jobs.py:236` | Free-text instrument used as a directory path |  |
| 102 | nit | CONFIRMED | `src/control_plane/server.py:1641` | Operations token is written to requests.log |  |
| 103 | nit | CONFIRMED | `src/core/position_sizing.py:101` | Float floor drops a whole lot step |  |
| 104 | nit | PLAUSIBLE | `src/engines/tradenet_meta_engine.py:293` | Old TradeNet gets a misaligned truncated vector |  |
| 105 | nit | CONFIRMED | `src/features/crt_feature_builder.py:171` | Legacy macd_hist is required even with the new key |  |
| 106 | nit | PLAUSIBLE | `src/governance/identity_chain.py:151` | Empty telemetry reports the identity chain closed |  |
| 107 | nit | CONFIRMED | `src/governance/semantic_grounding.py:817` | Paths outside the repo ground as PROVEN |  |
| 108 | nit | PLAUSIBLE | `src/research/adapters/spine_signal_source.py:213` | Entry cache key ignores the pinned CSV window |  |
| 109 | nit | PLAUSIBLE | `src/research/candidate_comparison/barrier.py:71` | r_bounds assumes every WIN is +2R for all populations |  |
| 110 | nit | CONFIRMED | `src/research/cross_family_join.py:27` | Bar join silently misses naive vs aware timestamps |  |
| 111 | nit | CONFIRMED | `src/research/envelope_offline/train.py:185` | X/Y appended before entry_index check: arrays misalign |  |
| 112 | nit | CONFIRMED | `src/research/episodes/events.py:201` | SL_THREAT uses unsigned distance; closes past stop missed |  |
| 113 | nit | PLAUSIBLE | `src/research/measurement/mt00.py:498` | Out-of-path import scan is substring-based |  |
| 114 | nit | CONFIRMED | `src/research/mother_range/driver.py:86` | Holdout split has no embargo/purge despite manifest |  |
| 115 | nit | CONFIRMED | `src/research/passive_benchmark.py:79` | from_report rebuilds projected reports on M15 rows |  |
| 116 | nit | CONFIRMED | `src/research/study/sources.py:77` | Window limit lets in one extra day over max_window_months |  |
| 117 | nit | PLAUSIBLE | `src/research/sujan_manipulation/parent.py:518` | Parent timestamps drop timezone offset silently |  |
| 118 | nit | CONFIRMED | `src/research/visual_crt/controls.py:138` | Controls drop short-future rows the arm keeps |  |
| 119 | nit | CONFIRMED | `src/research/visual_crt/measure.py:58` | Zero-variance or n=1 arm reported as significant |  |
| 120 | nit | CONFIRMED | `src/research/zone_mapping/collect_trade_opened_features.py:476` | use_prod_crt_config flag has no effect |  |
| 121 | nit | CONFIRMED | `src/research/zone_mapping/gaussian_delta_gap_eval.py:399` | Baseline terciles are cut on OOS data, delta terciles on IS |  |
| 122 | nit | CONFIRMED | `src/runtime/backtest_v2.py:5972` | Batch runs stamp another instrument's cost hash |  |
| 123 | nit | PLAUSIBLE | `src/scanner/spine_adapter.py:94` | Missing or zero direction becomes BUY |  |
| 124 | nit | CONFIRMED | `src/uat/uat_runner.py:232` | UAT trade simulation always reports 100% accuracy |  |
| 125 | nit | CONFIRMED | `src/validation_access/ladder.py:417` | 'UNSEALED' contracts would count as sealed |  |

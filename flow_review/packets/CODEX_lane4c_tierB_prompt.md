You are Codex, TEST LANE 4c of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4b
(flow_review/packets/CODEX_lane4b_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible from the clone in this environment: just create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-155 research.band_validation.prepare_fm030_series: on the ACTIVE config (normalization_basis=atr_absolute) the
   pipeline's ema_spread is already FM-030, so the returned series must equal (ema_fast-ema_slow)/(atr_price) and NOT be
   divided by close again. Use a tiny synthetic OHLC frame (>= ~120 bars so FeaturePipeline survives warmup) or monkeypatch
   features.feature_pipeline.FeaturePipeline with a stub whose run() returns (df_with_ema_spread_and_atr_and_close, None);
   assert the function does not divide a value that the pipeline already normalized. (Contract: prepare_fm030_series docstring
   + F-114 activation 2026-10-07.)
 FRB-147 research.adapters.spine_signal_source.ProductionSpineSource._compute_entries: a run that closes zero trades (no
   {instrument}_trades.csv written) must return {} even if an OLDER {instrument}_trades.csv sits under the reused out_dir.
   Monkeypatch runtime.backtest_v2 (BacktestRunner.run no-op, CandleLoader stub) as needed; plant the old csv under
   out_root/'{instrument}__{version}'/run_old/.
 FRB-148 ProductionSpineSource._resolve_csv: with pattern '*_H1.csv' and spine.timeframe H1 but only BNBUSDT_M15.csv on
   disk, it must raise (not return the M15 file). Build the object with __new__ and stub _cfg/_spine_block.
 FRB-163 research.candle_state.encoder.CandleStateEncoder.encode: vol axis must use TRUE range (gap bar): 15 calm bars
   O100 H101 L100 C100 then O110 H110.5 L110.2 C110.4 with atr_period=14 -> vol == VOL_EXPANSION.
 FRB-164 CandleStateEncoder.encode: a zero-range bar (O=H=L=C=100) after 20 calm bars (H101 L100) has atr_ratio 0 with
   positive ATR -> vol == VOL_COMPRESSION (not NORMAL).
 FRB-171 scripts/research/build_clean_labels_tn_env.py: the entrypoint's BuildConfig(...) call (lines ~93-99) lacks the
   required max_forward and cost_bps. Test by running the script's main() (import it via importlib from the scripts path;
   monkeypatch load_candles/_iter_opportunities/build_dataset/write_dataset_artifacts to stubs) and assert it does not raise
   TypeError at BuildConfig construction.
 FRB-173 research.clean_labels.builder._feature_vector: a dict with every CANONICAL_FEATURES key (0.0) and a dict with the
   38 LEGACY_FEATURE_NAMES must project to a LEGACY_FEATURE_DIM-length list (not None).
 FRB-178 research.costs.ComponentCostModel.from_manifest: an inline "swap": {"status":"INSUFFICIENT_DATA",
   "swap_long_usd_per_oz":0.0,"swap_short_usd_per_oz":0.0} must leave swap_long_per_night/swap_short_per_night None (so
   cost_price(nights_held=1) raises UnmeasuredCostError). DORMANT (inline swap only) - say so.
 FRB-195 research.cross_sectional._evaluate / qualify: build series where an interpreter beats every non-market control and
   fails only against equal_weight_market (mean_net between them) and passes the other gates; the final verdict must be
   REDUNDANT, not REJECT at gate 4. Use the module's own helpers (_evaluate/_finalize or qualify on a tiny Panel) with a
   crafted series; cite the prereg (docs/research-readiness/program-5-cross-sectional-preregistration.md section 6). If the
   prereg's winning-control set is ambiguous say INSUFFICIENT EVIDENCE instead of manufacturing an xfail.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 9 rows.

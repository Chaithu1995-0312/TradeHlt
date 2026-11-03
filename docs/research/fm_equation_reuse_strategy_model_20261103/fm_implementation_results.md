# Documented FM semantic fixes — implementation results

Updated: 2026-11-03T20:29:03.971187+05:30

Implemented the authorized structural/caller/admission fixes. This changes behavior intentionally; historical output parity is not an acceptance condition.

**34 FM contracts revised; no new FM IDs. 11 code findings fixed; 4 evidence findings remain blocked.** 543 scoped checks passed; 1979 independent probe cases passed. No end-to-end semantic certificates or repository approval granted.

**Usage:** 197 established uses (137 strategy/state, including internal dependencies; 60 other execution/reporting/diagnostic consumers). 82 lack established use. This is not a verified global-unused count. The native quote admission boundary exists, but the complete terminal feed to request transport is not yet evidenced, so FM-262/263 are not newly counted used.

## Findings

| Finding | Disposition | Implementation and remaining evidence |
|---|---|---|
| CERT-01 | BLOCKED_EXTERNAL_EVIDENCE | Explicit server/native-field clock profiles, UTC/declared broker DST conversion, bounded validity, ambiguous-time refusal, raw/normalized/receipt retention and separate bar clock/completion guards implemented. Native MqlTick/MqlRates field mapping and historical interval evidence are not established by a broker timezone policy. No broker profile is auto-enabled. |
| CERT-02 | FIXED_CODE | BaseStrategy transports explicit causal index/window; S15 supplies its configured full admitted trailing window and retains gap resets.  |
| CERT-03 | FIXED_CODE | Canonical vector keys select current FM-090/091/092 identities; historical classify_value identities stay distinct. Resolver explicitly consumes FM-094 retest_flag_e01; supply profile and definition fingerprint are required.  |
| CERT-04 | FIXED_CODE | ATR declarations bind atr to close-relative FM-041 and atr*close to price-unit ATR. Scalar/pipeline callers retain that conversion; engine ATR is not relabelled as pipeline ATR.  |
| CERT-05 | FIXED_CODE | FM-159 uses configured volume_ma_window and unavailable invalid mean; FM-160 flat-bar position is unavailable. Neutral declaration fallbacks removed.  |
| CERT-06 | FIXED_CODE | FM-249 declares floor_to_step(min(raw,lot_max)), with minimum-lot refusal and explicit currency/contract units. Independent off-grid cap and budget boundaries verified.  |
| CERT-07 | FIXED_CODE | Exact sample z-score with ddof=1 and no epsilon; full finite window and positive variance required. FM-049 and FM-064 contracts revised; zero-variance windows remain unavailable.  |
| CERT-08 | FIXED_CODE | Complete structural score is required, omitted components/decay remain unavailable, override cannot mask missing components. Confirmation requires admitted components and positive adaptive ceiling.  |
| CERT-09 | FIXED_CODE | FM-189 and FM-234 read exact policy roles; FM-217/218 are separate cutoff roles. Actual gate/planner config inputs are validated against role domains. FM-197..200 default/linear-risk roles retired and injection refused. FM-227 stays retired.  |
| CERT-10 | BLOCKED_EXTERNAL_EVIDENCE | Native bars require their own clock/period/completion; zero real volume, absent Last and unverified provider-day/session coverage remain explicitly unavailable. Tick count is never substituted for trade quantity. Historical corpus feed/price/volume coverage, day reset and completion provenance are still required. Current terminal observations cannot establish old source history. |
| CERT-11 | BLOCKED_EXTERNAL_EVIDENCE | Native quote reader validates FM/revision/hash/origin, symbol/server, sequence, clock, synchronized receipt and decision freshness; live hook accepts that envelope and removes bare request Bid/Ask substitution. Exact S16 source targets carry current FM/revision/hash, source-price identity, instrument/timeframe and observation-time admission; stale/cross-profile/altered packets are refused. Complete producer-to-caller proof for every supported source/reference route remains required. MT5Bridge.get_measurements is not yet a verified live feed into the request path; two native FMs remain outside established-use totals. Config contract size is not native FM-291. No equality inferred from names or packet shape. |
| CERT-12 | BLOCKED_EXTERNAL_EVIDENCE | Existing fail-closed learned-artifact selection retained. Revised feature definitions invalidate stale semantic bindings; no training metadata or freeze hashes invented. Matching training/serving measurement snapshots, frozen chronology and selected artifact evidence are missing. No retraining, promotion or deployment performed. |
| CERT-13 | FIXED_CODE | Stale schema, unavailable ratio, NaN comparison, explicit calendar/window, active-identity and qualified state-supply fixtures corrected against declared semantics. New independent boundary cases added.  |
| CERT-14 | FIXED_CODE | Missing/partial score, absent policy, invalid warmup ATR/entry/stop reject build; no no-score/linear/default risk stamps. Resting construction computes a complete structural score without granting confirmation approval. Existing finite signal rejection, diagnostic zero distinction and ordered/unique gap admission verified. Account rules untouched.  |
| CERT-15 | FIXED_CODE | Malformed governance-script entrypoint repaired and complete source census reparsed without errors.  |

## Revised identities

| FM ID | Version | Current measurement contract |
|---|---|---|
| FM-020 | 1 → 2 | clip(body_size / (atr * close), <feature_pipeline.disp_strength_clip_low>, <feature_pipeline.disp_strength_clip_high>) if atr>0 and close>0 else nan  # defaults 0.0, 3.0 |
| FM-021 | 2 → 3 | If admitted legacy FM-061 flag is 0, emit known no-retest 0; if flag is 1, finite close-relative atr (FM-041)>0, close>0 and finite EMA, clip(abs(close-ema_fast)/(atr*close), configured bounds); otherwise unavailable |
| FM-095 | 3 → 4 | If admitted E01 FM-094 flag is 0, emit known no-retest 0; if flag is 1, finite close-relative atr (FM-041)>0, close>0 and finite EMA, clip(abs(close-ema_fast)/(atr*close), configured bounds); otherwise unavailable |
| FM-030 | 2 → 3 | (ema_fast - ema_slow) / (atr * close) if atr>0 and close>0 else nan   # emitted only when <feature_pipeline.normalization_basis> == 'atr_absolute'; the default 'atr_relative' selects FM-022 instead |
| FM-031 | 2 → 3 | close_delta / (atr * close) if atr>0 and close>0 else nan   # close_delta = close.diff(); emitted only when <feature_pipeline.normalization_basis> == 'atr_absolute'; the default 'atr_relative' selects FM-023 instead |
| FM-024 | 2 → 3 | (high-low)/(atr*close), with finite inputs, close-relative atr (FM-041)>0 and close>0; otherwise unavailable |
| FM-025 | 1 → 2 | min over levels of abs(close - level) / (atr * close), clipped >= 0; nan if atr*close<=0 or no finite level |
| FM-064 | 3 → 4 | (trend_strength_raw - rolling_mean(trend_strength_raw, feature_pipeline.zscore_window)) / rolling_sample_std(trend_strength_raw, feature_pipeline.zscore_window, ddof=1); full finite trailing window and std>0 required; no epsilon; otherwise unavailable |
| FM-242 | 1 → 2 | min(1,max(conf_floor,(1-weak_link_weight)*sum(w_i*f_i)+weak_link_weight*min(f_body,f_mom))); every component/dependency must be admitted finite and weights normalized; missing is unavailable, not floor |
| FM-249 | 1 → 2 | floor_to_lot_step(min((risk_capital_inr/usd_inr_rate)/price_risk_distance/contract_size,lot_max),lot_step); reject below lot_min; finite positive inputs and declared INR/USD/contract units required; no minimum-lot round-up |
| FM-156 | 1 → 2 | min(1, abs(displacement.close-displacement.open)/(policy(engine.confirmation.displacement_scale)*engine_price_atr)); finite complete displacement and positive admitted engine price ATR required; otherwise unavailable |
| FM-157 | 1 → 2 | clip((ema_fast_val-ema_slow_val)*direction_sign/engine_price_atr,0,1); finite EMA values, admitted direction and positive engine price ATR required; otherwise unavailable |
| FM-158 | 1 → 2 | exp(-square(abs(close-directional_range_edge)/max(static_ceiling,atr_ceiling))); finite positive adaptive ceiling and admitted range/side/close required; otherwise unavailable |
| FM-159 | 1 → 2 | (high-low)/rolling_mean(high-low, feature_pipeline.volume_ma_window) with full finite configured window and positive mean; otherwise unavailable |
| FM-160 | 1 → 2 | (close-low)/(high-low) for valid finite OHLC and high>low; otherwise unavailable |
| FM-164 | 2 → 3 | risk_engine.resolve_risk_pct(complete_valid_risk_score.final); require both score and risk policy and finite positive band; otherwise reject build. No linear map or no-score floor |
| FM-165 | 1 → 2 | Omitted construction risk_pct is unavailable (NaN internally), never a default economic risk fraction |
| FM-237 | 1 → 2 | Require admitted sweep, active range, displacement, retest and direction; compute all four finite [0,1] components, explicit retest-clock decay and normalized configured weights; otherwise reject, no partial score |
| FM-262 | 1 → 2 | tick.bid / SYMBOL_BID |
| FM-263 | 1 → 2 | tick.ask / SYMBOL_ASK |
| FM-280 | 1 → 2 | tick.time |
| FM-281 | 1 → 2 | tick.time_msc |
| FM-282 | 1 → 2 | tick.flags |
| FM-149 | 1 → 2 | Absolute high of the last candle in the caller's CLOSED D1 parent history; None when that history is empty. |
| FM-150 | 1 → 2 | Absolute low of the last candle in the caller's CLOSED D1 parent history; None when that history is empty. |
| FM-151 | 1 → 2 | Price of the EQH SwingPoint returned by find_equal_clusters(window, k, atr, tolerance_atr, max_swings); None when absent. Use that finder unchanged, including its most-recent-member selection and causal pivot confirmation. |
| FM-152 | 1 → 2 | Price of the EQL SwingPoint returned by find_equal_clusters(window, k, atr, tolerance_atr, max_swings); None when absent. Use that finder unchanged, including its most-recent-member selection and causal pivot confirmation. |
| FM-285 | 1 → 2 | tick.ask - tick.bid |
| FM-049 | 2 → 3 | macd_line - macd_signal |
| FM-142 | 1 → 2 | For kind in {order_block, fvg, breaker, mitigation_block, rejection_bull, rejection_bear}: {kind}_zone_side = +1 for a bullish (support) zone, -1 for a bearish (resistance) zone, 0 for none; {kind}_zone_high / {kind}_zone_low = the zone's edges in price (NaN when none). The zones are exactly the ones the SMC finders report for the *_distance / *_present slots on the same bar (same window of <feature_pipeline.smc_max_window> bars, same break events). |
| FM-197 | 1 → 2 | Retired construction/default/linear risk parameter; no current economic authority or runtime policy injection. Historical value retained only in prior contract revision. |
| FM-198 | 1 → 2 | Retired construction/default/linear risk parameter; no current economic authority or runtime policy injection. Historical value retained only in prior contract revision. |
| FM-199 | 1 → 2 | Retired construction/default/linear risk parameter; no current economic authority or runtime policy injection. Historical value retained only in prior contract revision. |
| FM-200 | 1 → 2 | Retired construction/default/linear risk parameter; no current economic authority or runtime policy injection. Historical value retained only in prior contract revision. |

## Verification and limits

[Scoped JUnit](fm_implementation_checks.xml), [test log](fm_implementation_checks.log), [unchanged-source binding](fm_implementation_test_binding.json), [1,979 independent cases](fm_implementation_independent_probes.json), and [source search manifest](fm_implementation_search_manifest.json) retain reproducible evidence. The original 279-FM review remains the dated preimplementation record; it is not relabelled as current-source evidence.

The exact z-score revision changes model input semantics, including FM-049 and FM-064. Existing learned artifacts need admitted matching training/serving snapshots before use. A passing formula check does not supply those snapshots.

Account configuration, limits, orders, selected models and model artifacts were not modified by this pass. Construction and governance checks remain separate from scoped runtime verification; their results are recorded with this implementation.

GPU search remains disabled/final phase. Profitable zone ratio remains pending discussion.

Current inventory/document governance: **74 passed, 2 failed**. Both failing checks concern the four unrelated root scripts `audit_artifacts.py`, `build_fm_vocab.py`, `scan_region.py` and `scan_vars.py`. The new FM-156 policy expression is explicitly adjudicated through the canonical override and family registries. These script failures are retained; no repository approval is granted. [Governance log](fm_implementation_governance.log).

# BTCUSDT H4: migrated Mode C research

## Observed result

The requested migrated H4 run completed. **366 evaluation bars, 84 prior context bars, one strict typed founding, zero legacy foundings, zero trades.** Both source and recipient rejected the candidate with inverted_sl_long.

- Window: **2026-08-09 00:00 UTC inclusive â†’ 2026-10-09 00:00 UTC exclusive**.
- [Static state-to-price walkthrough](../../results/research/mode_c_btcusdt_h4_20261018_201647/mode_c_trace.html).
- [Result, config and source fingerprints](../../results/research/mode_c_btcusdt_h4_20261018_201647/result.json).
- [Actual immutable handover](../../results/research/mode_c_btcusdt_h4_20261018_201647/typed_foundings.json).
- [Research script](../../scripts/research/mode_c_btcusdt_h4_study.py).

Run from the repository root:

    venv/Scripts/python.exe scripts/research/mode_c_btcusdt_h4_study.py --route typed_mode_c

The two completed manifests identify H4 in both the envelope and corpus provenance. Their existing artifact-seal consumer reports BOUND_VERIFIED, with production_eligible=false. Both source and replay trace streams contain 450 original observations in separate files; neither overwrites the other's evidence. Source fingerprints matched before and after the study. These are integrity observations, not production or economic certification.

## Where features and states come from

| Stage | Source authority | What happens |
|---|---|---|
| Bars and clock | data_ingestion.corpus_store.load; reviewed Binance clock registry | Actual H4 source bytes are normalized once to canonical UTC. A bounded verbatim cache inherits that reviewed parent clock. |
| Numeric features | features.feature_pipeline.FeaturePipeline(H4), existing feature schema/implementations | The canonical pipeline computes the numeric inputs. It drops 78 warmup rows, leaving 372 enriched rows, including all 366 evaluation bars. The same vectors feed source and replay. |
| Feature labels | configs/formulas/market_ontology.yaml via FeatureStateEncoder | Declared enumerated values become display labels. All evaluation bars are recorded in feature_states.jsonl. These labels do not replace numeric decision inputs. |
| State meanings and contracts | configs/formulas/crt_state_identity.yaml; active_models.yaml via StateContractLoader | Meanings, execution/parent distinctions and runtime contracts remain governed by existing authorities. |
| Shared construction | market_crt_states.yaml:construction_policy â†’ SharedCRTStateResolver â†’ engine-owned CRTConstructor(strict_founding_v1) | One engine-owned SetupContext advances through structure. The historical feature-only CRTStateResolver is not separately advanced by this route. |
| Typed handover | Actual source BEGIN_SOFT_CONF event and immutable SetupHandover | The packet freezes the range, original sweep/displacement/retest candles, config/selectors, cache and founding ATR. No packet is invented from an old display state. |
| Mode C admission | BacktestRunner.use_recorded_foundings â†’ bind_recorded_source â†’ TypedFoundingSchedule | Source run, corpus, policy and artifact hashes are checked. The recipient rechecks original candle equality, indices, ATR and execution config. Empty, mixed or legacy-only sources fail closed. |
| Execution prices | ExecutionEngine.build_trade and stop_price in crt_engine_v2.py | Candidate entry is the retest candle close. The configured stop anchor and ATR buffer produce SL. Wrong-side stops reject before TP calculation. Accepted trades proceed through ordinary engine exits and BacktestLedger. |

The runtime extension admits only explicit M15 or H4 research routes. H4 must have measured H4 cadence and matching corpus/instrument/timeframe/UTC identity. Full admitted-feed count and ordered feed equality remain enforced. The ordinary production/CLI route selection was not changed.

## Actual setup: states to entry, SL and TP

| UTC | Observed event |
|---|---|
| 2026-09-17 12:00 | Strict shared-native source locks RETEST and emits BEGIN_SOFT_CONF with handover 475d5af409835ef43b5b1590b1c3262d90cd15691b3d56e644dca35f9338c179. |
| 2026-09-17 12:00 | Mode C admits that same handover and enters normal soft confirmation. |
| 2026-09-17 16:00 | Source and recipient both emit TRADE_BUILD_REJECTED: inverted_sl_long. |

The original event records candidate **entry 76,780.01** and computed **SL 77,286.37442857142**. The LONG stop is above entry, so the existing guard rejects it. **TP1 and TP2 were not calculated.** No trade or target prices are fabricated.

For accepted setups, this profile uses fixed_r targets: build_trade derives trade intent from cached RETEST features and uses the configured TP1/TP2 multipliers on risk distance. The actual study never reached that branch.

Source and recipient engine summaries both report the following state counts, including the initialization context bar:

| State | Bars |
|---|---:|
| RANGE | 262 |
| SWEEP | 52 |
| DISPLACEMENT | 2 |
| EXPANSION | 49 |
| EXPIRED | 1 |
| RETEST | 1 |

The count is 367 because initialization is included in this engine summary. The HTML evaluation table filters to the requested 366 market bars. The equality above is an observation for this fixed run, not a general parity or complete migration claim.

## Fixed settings and data lineage

- Parent source: data/binance/btcusdt_2020_2026/BTCUSDT_H4.csv.
- Parent SHA-256: ea3ef9af495fd81536f205b5ccd8bf9814c1b005f2ea1dd273bcde84507a61d7.
- The 450-row source cache is rebuilt from exact parent byte rows; its SHA and parent identity are recorded in filtered_inputs/BTCUSDT_H4_window.parent.json.
- The existing clock lineage resolver records clock_id=binance_utc, provider=binance, broker=Binance, origin=inherited_parent. No clock is mocked and no human review is invented.
- Source dataset-id authority remains UNBOUND. File identity does not upgrade dataset approval.
- Local research clone of v2_htfcrt_2026_08: H4 child bars, six-bar count-based structural windows, separate calendar-true D1 parent context, 1920-minute gap threshold, 83 engine warmup bars plus initialization context.
- Other trading thresholds remain inherited. The source uses the engine decider with strict shared construction; the recipient uses the resolver decider with typed recorded input. Both use approval_bar_legacy.
- source_profile.json and replay_profile.json preserve the local profiles. Only their observation output directories differ between runs, keeping the sealed source trace intact.
- Runtime source changes by this task are limited to the opt-in route extension and integrity fixes. The production ACTIVE_VERSION and its configuration were not edited by this study.

## Integrity defects exposed and corrected

Two existing infrastructure defects became visible in a fresh real run:

1. callable_fingerprint used reference-sharing-sensitive marshal serialization. The unchanged _begin_confirmation method's digest changed after an event retained a string constant. This was reproduced directly: marshal versions 3/4 drifted; 0/1/2 did not. Explicit marshal v2 now gives stable code content hashes. Regression tests retain the actual confirmation event constant and also prove that a genuine code change changes the fingerprint. Default-value mutation and other drift checks remain tested.
2. bind_recorded_source hashed manifest/events JSON through the OHLCV corpus helper, incorrectly demanding clock admission for JSON files outside the synthetic test tree. It now uses the existing governance.run_identity.dataset_hash file authority. Regression coverage refuses any attempt to route source JSON through OHLCV clock admission.

The strict drift guard was retained and improved to identify changed file/method components. Neither defect was worked around by disabling validation.

## Limits and validation

- Indicator/swing lookbacks remain M15-tuned bar counts, now spanning H4 durations. This is a declared research profile, not calibrated H4 production behavior.
- No active Gaussian model is registered; the canonical NoOpScorer disables Gaussian gating.
- BTCUSDT has no verified sizing specification in this capital curve; inherited legacy ounce sizing is unsuitable for Binance account-return claims.
- No parameter tuning, live order, model promotion, commit or production promotion was performed.
- The selected pre-change typed/corpus/construction baseline passed 149 tests.
- Identity and artifact regressions passed 88 tests, including the new fingerprint test.
- Final route/research regressions passed 116 tests. All class-required test targets passed when executed by the final completion validator; global completion remains BLOCKED solely by unrelated undeclared shared-tree surfaces. Details are recorded in the completion manifest.
- An additional clock-contract suite exposed the existing source-clock-boundary failure in src/research/number_validation/data_layer.py, src/research/number_validation/experiment.py and tools/feature_audit/h4_loader.py. This task did not modify those files.
- The shared checkout has unrelated governed edits; global construction completion remains blocked independently of this research outcome.

Earlier directories preserve incomplete diagnostic attempts and the completed legacy comparison. The requested migrated result is only the directory linked above. Legacy diagnostic output remains reproducible with --route legacy_mode_c and is not substituted for this result.

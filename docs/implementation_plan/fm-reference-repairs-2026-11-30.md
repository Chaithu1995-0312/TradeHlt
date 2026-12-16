# FM reference repairs — 2026-11-30

User scope: fix or exclude FM-025, FM-077/099/254, W1 FM-079/080/256/257;
keep unavailable FM-325 excluded. Parent: lifecycle calibration research, still open.
Change: `CH-fm-reference-repairs-20261130`. The existing
[task artifact](../../HtmlArtifacts/fm_binding_comparison_20261130.html) remains the living status record.

## FM-025: declaration repair, no numeric change

Authority: `configs/formulas/market_ontology.yaml` → `derived_metrics.liquidity_distance`;
`src/features/feature_pipeline.py` → `FeaturePipeline.compute_liquidity_distance`;
`src/features/level_lifecycle.py` → `nearest_active_levels`.

The producer already implements the 2026-10-21 active-level correction recorded in its source.
The former declaration described latest swing prices and a forward-filled BOS reference.
Retaining that declaration would misidentify the current value. It is advanced from v2 to v3;
the distance arithmetic, vector key/index and pipeline values are unchanged.

At completed bar t:

1. Read the MKT-L01 book **after processing t−1**.
2. `ref_high` is its lowest ACTIVE upper swing price; `ref_low` is its highest ACTIVE lower price.
3. For each finite reference, measure `abs(close[t] − reference) / (atr_relative[t] * close[t])`.
4. Emit the minimum, clipped below at zero; unavailable when no reference or invalid denominator.

There is no BOS input. The publication delay is causal pivot confirmation, followed by one bar
of shift for pre-open reference state. A level swept/broken on t is still t's pre-open reference;
it is absent from t+1. An older surviving active level can replace a newer consumed one.
The registry scalar accepts already-selected references; scalar admission must respect this selection.
The definition fingerprint is recomputed through `features.registry.semantic_contracts.definition_hash`.
`active_models.yaml`'s descriptive row and source docstrings are synchronized; model activation is unchanged.
The decision-chain declarations for `volume_range_proxy_ratio` and `price_position` pin the whole
feature-pipeline file. Their file fingerprints are refreshed after the docstring correction using
`features.semantic_equivalence.decision_producer_snapshot`; both producer AST fingerprints are
asserted unchanged. Their formulas, versions and producer definitions are unchanged.

## FM-077 / FM-099 / FM-254: breaker confirmation timing

Authority: `src/features/smc/breaker.py` → `find_active_breaker`, reusing
`src/features/smc/order_block.py` → `_find_break_events` and `_origin_candle`.

Previously the violation scan began at `origin_pos + 1`, admitting an adverse close that preceded
the structural break which confirmed the order block. It now begins at `break_pos + 1`:

`origin → structural confirmation → later strict close-through → polarity flip → later retest retirement`.

For a bullish order block, violation is `close < zone.low`; for bearish, `close > zone.high`.
Equality does not violate. A subsequent overlap retires the flipped zone. Both directions share the rule.
The zone's origin identity is retained; the corrected admission time is not backdated to the origin.

All three FMs reuse the same finder. FM-077 is bounded signed distance using **price-unit ATR**;
FM-099 is presence; FM-254 is direct signed ATR distance. With no breaker, presence and bounded
distance are zero, while direct distance is unavailable. Invalid ATR is unavailable for a present
zone. Declarations advance to FM-077 v3, FM-099 v2, FM-254 v2; historic results require source/version
qualification and cannot silently be treated as corrected observations.

## W1 daily references: explicit research exclusion

Authority: `src/research/study/input_selection.py` → `input_unavailable_reason`, `_column_for`,
`tf_feature_frame`, `window_inputs`.

Weekly OHLC fed into a D1 parent builder cannot reconstruct prior-day extremes; it can instead
mislabel prior-week extremes as day levels. The research adapter therefore excludes FM-079/080/256/257
on W1 even if numeric columns exist. It preserves their admission on M15/H1/H4/D1.
This is **exclusion**, not a repair or certification of the underlying W1 pipeline's raw day columns.
No synthetic daily feed, previous-week substitution, or daily-value imputation is introduced.

The reason `D1_REFERENCE_UNAVAILABLE` is exposed in frame metadata and window reports, including
windows with no trade rows. `stack_search.window_frames` consumes the same admitted-column mapping.
Re-enabling these W1 inputs requires a separately supplied, clock-reviewed closed-D1 history with
explicit causal availability at the weekly decision time and integration tests for its join.

## FM-325: source admission remains closed

FM-325 requires same-bar quote spread in price units. The existing study has no reviewed source
for it. `QUOTE_SPREAD_NOT_ADMITTED` excludes it on every stack timeframe, even when its column
exists or contains finite values. M15 historical bar-spread FM-334 is a separate identity and
does not become quote-spread FM-325. The catalogue retains FM-325 for identity/history; it is
absent from measured research inputs.

## Evidence and limits

Tests: `tests/features/test_fm_reference_repairs.py`, the prior binding/comparison regressions,
`tests/test_smc_primitives.py` and `tests/test_smc_break_event_memo.py`: **88 passed**. These cover hand-constructed active-book
references, causal prefix stability, invalid ATR, pre-confirmation violations in both directions,
legitimate later violations and retests, strict edge equality, all timeframe exclusions, and
adapter/report admission even with populated excluded columns.

All 31 saved audit frames were checked for admission only: **102** bound inputs on M15/H1/H4/D1,
**98** on W1. Their stored feature values and study scores were not rebuilt. The previous 103 count
still counted the all-NaN FM-325 transport; it is now explicitly excluded.

The first broader check exposed a stale invalid-ATR expectation: the test expected zero where the
existing `signed_atr_distance` helper and FM-077's corrected declaration require NaN. The test is
aligned with that unavailable-value contract and now covers zero, negative, NaN and infinite ATR.
No helper arithmetic changed. The final combined check above is green.
Required construction checks and final shared-tree disposition are recorded in the completion manifest.
Whole-tree completion cannot absorb unrelated pre-existing governed edits as this change's work.

Next dependency: regenerate research features under corrected breaker semantics and these admission
rules, refit combinations and bind fresh execution/source contracts before profit-region comparisons.
Earlier frozen source fingerprints deliberately differ from repaired-source examples. No economic
edge, production/model revalidation, or GPU parity is established by these repairs.

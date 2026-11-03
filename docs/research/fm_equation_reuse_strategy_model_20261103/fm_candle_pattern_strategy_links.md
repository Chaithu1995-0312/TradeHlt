# Annotation FMs -> candle patterns -> strategy review links

03 Nov 2026. Design-only extension of the [state worksheet](fm_state_engine_link_review.md) and [equation workbook](fm_equation_finalization_workbook.md). Semantic meaning, units and causality govern reuse; source code records current behavior, not independent measurement truth. The 48 annotation candidates are not proven globally unused. No runtime/config/ontology/HTML change, new FM, trading approval or usage reclassification is made by this map.

## Intended chain

```text
admitted completed-bar OHLC + exact FM revision
  -> geometry / registered pattern observation
  -> same-source structure or zone context
  -> existing strategy review target
  -> caller's existing confirmation and execution boundary
```

Geometry ancestry, a contextual association, and a strategy decision dependency are different edge types. Only a resolved current dependency can enter the actual usage census. Proposed annotations remain proposed even when a strategy file exists.

## Concrete links

| FM family | Candle meaning / cards | Strategy review destination | Treatment |
| --- | --- | --- | --- |
| FM-003/004 -> FM-103/104 -> FM-105..111 | Wick lengths, ratios, pins, hammer/star/doji; cards 01,03..07 | S14 explicit wick-ratio reader; S9 pattern evidence FM-144; S13 pin/rejection consumer | Resolve ancestry and the current ratio revision. FM-011/012 historical variants stay separate. No claim that every child pattern depends on every listed parent. |
| FM-075..078 | Order block/FVG/breaker/mitigation proximity; cards 10..12 | S11 named distance/presence readers | Existing slot-read evidence needs identity disambiguation. Candle confirmation is an optional future variant, not already part of S11. |
| FM-252..255 | Direct zone proximity | S11 review variant | Prefer direct measurement for a newly defined raw-distance study. Bind the same zone/side/ATR and define its own thresholds. |
| FM-256..259 | PDH/PDL/EQH/EQL proximity; card 10 | S12 contextual review | Keep exact level ID and prior-day/session availability. Candle patterns do not turn a distance into a target price. |
| FM-260/261 | Direct rejection-zone distance; cards 03,04,10,12 | S13 contextual review | Pair side-specific pin/intensity observations with the same live confirmed-swing zone. Never backdate pivot publication. |
| FM-030/031 | Corrected spread/momentum context; cards 08,12 | S9/S15 normalization review; standalone EQ-01/EQ-03 draft | These describe context, not a candle pattern. Keep historical FM-022/023 out of current bindings. |
| FM-071/072/073 | Body-share and trailing volatility/momentum bands | S15 named encoder calls | Existing source explicitly names all three; resolve caller/name/producer instead of treating a shared callable as an unavoidable three-way ambiguity. Not yet recounted as certified FM paths. |
| FM-094/095 | E01 sweep-window + EMA proximity | Separate EMA/pullback design | Context only; not engine swept-edge RETEST or proof of a current strategy reader. |

S9 consumes completed-bar flags through FM-144 on the same bar. S14 arms on the pattern bar and uses FM-128 on the next contiguous confirming bar. S13 requires its live rejection zone and side-specific pin/intensity. These strategies must not be made temporally equal by attaching the same card. S15's body band is not trader commitment. S16 continues to require exact admitted prices, not inverse-tanh distance reconstruction.

## Equation and dependency injection contract

Use the registered pattern producers; do not implement a second hammer/star/engulfing rule from an image. Images are visual references, not measurement specifications. The [card index](../../reference/candle_theory/README.md) documents differences such as whole-candle illustrations versus body-only engulfing.

```text
R = H-L > 0; U = H-max(O,C); D = min(O,C)-L
u = U/R [current FM-103]; d = D/R [current FM-104]
W_t = d_(t-1) > u_(t-1)                 # existing EQ-02, not a hammer flag

context_join = same symbol/timeframe/price basis
               AND same referenced zone/level/event and side when applicable
               AND every required value valid and available_at <= decision_at

proposed_pattern_zone_variant = context_join
                               AND existing strategy's admitted context
                               AND explicitly chosen registered pattern
```

The last expression is a design template, not a finalized entry equation or an added gate. Specify pattern side, decision bar, setup expiry, confirmation route, zone source, denominator and thresholds before implementing a concrete variant. Do not attach all patterns with an arbitrary OR or add duplicate confidence bonuses. Direct, tanh and clipped inverse-tanh distances retain separate IDs and parameter units. A valid zero at an edge needs presence; it is not a missing-zone fill.

Bind each injected observation by FM ID/origin/version/definition hash, producer/profile, symbol/timeframe, source price basis, value/unit, bar/event/reference ID, selected side, validity/reason and source/event/available/receipt timestamps. Required missing/warmup inputs make the proposed consumer unavailable. Do not drop bars and reinterpret the preceding surviving row as contiguous. Preserve existing timing differences until a declared calendar profile resolves them.

## Holds and fallbacks discovered during review

FM-011/012/013/021/022/023/061, FM-130..139 and FM-159..163 are inactive in the current ontology snapshot; this pass does not reactivate them. FM-130..139 are lossy inverse reconstructions. FM-159 measures range expansion, not MT5 volume. FM-160's flat-bar 0.5, FM-159's otherwise-1 and FM-163's error/tiny-range returns cannot enter an admitted decision as observations. FM-161/162 use the close, not the body extreme, so they are not upper/lower wicks.

The current candle-pattern source also records compression_ratio=1 across gaps/undefined previous range and 0 for unavailable size-gated patterns/intensities. These are producer-readiness/fallback review items, not evidence of a real neutral observation. The morning-star docstring still claims a zero-range middle bar has body_ratio=0, but current scalar candle_math.body_ratio and the vectorized b_hat initialize that ratio as NaN/unavailable; the middle-bar comparison therefore fails. Preserve this documentation conflict for correction rather than treating the stale comment as an active numeric fallback. In the proposed admission layer, retain valid false/zero after valid inputs, but refuse invented neutral values and explicitly mark unavailable domains. Runtime removal or declaration revision remains part of the later authorized implementation pass; no historical parity is required. A flag's documented lack of an ATR gate (engulfing/inside bar) does not itself count as a fallback.

SEM-013's DISPLACEMENT:VolumeSpike:ANNOTATION_ONLY is a different research-only contract with an explicit unused gate. It is outside these 48 FMs; do not promote that annotation into a strategy permission.

## Complete 48-FM disposition

Every candidate is retained below, including held/excluded rows. Strategy destinations mean review targets, not newly implemented consumers.

| FM | Name | Disposition | Strategy review target |
| --- | --- | --- | --- |
| FM-003 | upper_wick | GEOMETRY_ANCESTRY_REVIEW | S9 | S13 | S14 |
| FM-004 | lower_wick | GEOMETRY_ANCESTRY_REVIEW | S9 | S13 | S14 |
| FM-005 | total_wick | DIAGNOSTIC_ONLY | No strategy gate proposed |
| FM-011 | upper_wick_ratio | HISTORICAL_VARIANT_HOLD | S14 |
| FM-012 | lower_wick_ratio | HISTORICAL_VARIANT_HOLD | S14 |
| FM-013 | body_to_total_wick_ratio | DIAGNOSTIC_ONLY | No strategy gate proposed |
| FM-021 | retest_depth | HISTORICAL_VARIANT_HOLD | No strategy gate proposed |
| FM-022 | ema_spread | HISTORICAL_VARIANT_HOLD | S9 | S15 |
| FM-023 | momentum_score | HISTORICAL_VARIANT_HOLD | S9 | S15 |
| FM-030 | ema_spread_atr | DIRECTION_CONTEXT_PROPOSAL | S9 | S15 |
| FM-031 | momentum_score_atr | DIRECTION_CONTEXT_PROPOSAL | S9 | S15 |
| FM-061 | retest_flag | HISTORICAL_VARIANT_HOLD | No strategy gate proposed |
| FM-071 | body_commitment | EXISTING_NAMED_CALL_REVIEW | S15 |
| FM-072 | atr_magnitude | EXISTING_NAMED_CALL_REVIEW | S15 |
| FM-073 | momentum_magnitude | EXISTING_NAMED_CALL_REVIEW | S15 |
| FM-075 | order_block_distance | EXISTING_SLOT_READER_REVIEW | S11 |
| FM-076 | fvg_distance | EXISTING_SLOT_READER_REVIEW | S11 |
| FM-077 | breaker_distance | EXISTING_SLOT_READER_REVIEW | S11 |
| FM-078 | mitigation_block_distance | EXISTING_SLOT_READER_REVIEW | S11 |
| FM-094 | retest_flag_e01 | EMA_CONTEXT_PROPOSAL | No strategy gate proposed |
| FM-095 | retest_depth_e01 | EMA_CONTEXT_PROPOSAL | No strategy gate proposed |
| FM-103 | upper_wick_ratio | EXISTING_SLOT_READER_REVIEW | S14 |
| FM-104 | lower_wick_ratio | EXISTING_SLOT_READER_REVIEW | S14 |
| FM-130 | order_block_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S11 |
| FM-131 | fvg_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S11 |
| FM-132 | breaker_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S11 |
| FM-133 | mitigation_block_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S11 |
| FM-134 | pdh_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S12 |
| FM-135 | pdl_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S12 |
| FM-136 | eqh_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S12 |
| FM-137 | eql_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S12 |
| FM-138 | rejection_bull_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S13 |
| FM-139 | rejection_bear_distance_raw_atr | LOSSY_HISTORICAL_HOLD | S13 |
| FM-159 | volume_range_proxy_ratio | EXCLUDED_FROM_PATTERN_DECISION | No strategy gate proposed |
| FM-160 | price_position | DIAGNOSTIC_ONLY | No strategy gate proposed |
| FM-161 | fraction_above_close | DIAGNOSTIC_ONLY | No strategy gate proposed |
| FM-162 | fraction_below_close | DIAGNOSTIC_ONLY | No strategy gate proposed |
| FM-163 | candle_polarity_score | EXCLUDED_FROM_PATTERN_DECISION | No strategy gate proposed |
| FM-252 | order_block_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S11 |
| FM-253 | fvg_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S11 |
| FM-254 | breaker_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S11 |
| FM-255 | mitigation_block_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S11 |
| FM-256 | pdh_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S12 |
| FM-257 | pdl_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S12 |
| FM-258 | eqh_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S12 |
| FM-259 | eql_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S12 |
| FM-260 | rejection_bull_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S13 |
| FM-261 | rejection_bear_distance_direct_atr | DIRECT_REFERENCE_CONTEXT_PROPOSAL | S13 |

- GEOMETRY_ANCESTRY_REVIEW: **2**
- DIAGNOSTIC_ONLY: **5**
- HISTORICAL_VARIANT_HOLD: **6**
- DIRECTION_CONTEXT_PROPOSAL: **2**
- EXISTING_NAMED_CALL_REVIEW: **3**
- EXISTING_SLOT_READER_REVIEW: **6**
- EMA_CONTEXT_PROPOSAL: **2**
- LOSSY_HISTORICAL_HOLD: **10**
- EXCLUDED_FROM_PATTERN_DECISION: **2**
- DIRECT_REFERENCE_CONTEXT_PROPOSAL: **10**

The [48-row CSV](fm_candle_pattern_strategy_links.csv) carries each definition, active status, exact role and blocker. The [JSON evidence](fm_candle_pattern_strategy_links.json) pins current ontology definitions, source file hashes and strategy line evidence. No market data or MT5 terminal measurement was taken in this design pass.

## Before implementation

1. Resolve current wick/zone/normalization identities and S15 named calls against the public registry; update the actual usage graph only with unique admitted evidence.
2. Review producer readiness/defaults, source publication and caller supply end-to-end. A mathematical association or source read alone does not certify semantic equality.
3. Select a concrete strategy variant and freeze its equation, timing, side and eligible sample; keep its control arm and trial family. No arbitrary numeric cutoffs or calibrated probabilities are introduced here.
4. Implement only after equation finalization. GPU parameter search remains the final phase; profitable zone ratio remains pending for later discussion.

Current inventory remains **279 FMs / 84 strategy-connected / 195 without a unique strategy path**. All 279 semantic-equality declarations remain UNVERIFIED. This document expands the review map; it does not establish repository-wide unused counts or economic validity.

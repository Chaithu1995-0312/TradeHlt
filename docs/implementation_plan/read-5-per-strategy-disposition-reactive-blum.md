# Plan — implement the §5 per-strategy dispositions (SB-01…SB-09) · rev 2

## Context

`docs/analysis/strategy-fm-policy-boundary-review-2026-10-27.md` §5 reviewed all 17 strategies and left
each with a disposition but implemented nothing. Six are confirmed defects (SB-01…06), three are
policy/identity gaps (SB-07…09). This plan turns each disposition into a change, in the review's §7
order, with the user's decisions (2026-10-27) and the rev-1 plan-review corrections applied.

| Item | User decision |
|---|---|
| SB-03 schedule | Strict config switch; prove `candidate` byte-identical, then **activate `every_bar`** |
| SB-06 S16 | **Exact typed level prices** in strategy context (registered first) |
| SB-05 S11 | **Temporal retest** (departure → touch → hold over bars) |
| SB-07 S8 | **Raw histogram direction** for the vote; magnitude stays a magnitude |
| SB-08 S5 / SB-09 S17 | No code; document intent; semantics stay **uncertified / pending** |

Strategy consensus has no G001 authority and none of this grants any (§6.5). **Scope claim:** these
corrections close the named SB items only — they do not make any strategy fully aligned. Versioned
records, explicit reasons and setup identities from the design doc stay a later stage, marked pending.

## Governance per wave (not only at close-out)

Before each wave: classify against `docs/governance/change_contracts.json`, write a
BUILD_IMPACT_MANIFEST (runtime / formula / context / active-config surfaces as applicable), get user
approval, then implement and `construction_protocol.py validate-completion <manifest>`. A blocking
UNKNOWN stops the wave.

## Preflight (blocking)

`backtest_v2.py`, `live_engine_hook.py`, `strategy_orchestrator.py`, `feature_pipeline.py` are already
modified by other sessions. `git diff --stat` them, identify the WIP owner, and wait for its commit or
work in a worktree from a clean base. Capture baselines: strategy suite (review: 149 pass / 1 fail)
and `check_governance_invariants.py --all` fail count.

## Wave 1 — live caller corrections (SB-01, SB-02)

**SB-01 (S1 named session).** Add strict `BaseStrategy._label(features, key) -> str` beside `_x`
(`src/strategies/base_strategy.py:338`): missing/None → `MissingStrategyInput`. S1
(`s01_crt_wrapper.py:108`) builds the trade id with it. Verify `crt_engine.compute` accepts the named
session; if not, encode an ordinal only at that call — never recast the strategy record.

**SB-02 (typed context on the live path).** Context travels **beside** canonical features:
- `features/strategy_context.py`: factor the per-value rule out of `context_for_row`; add
  `validate_context(ctx, bar_ts) -> dict` that (a) rejects keys not in `CONTEXT_COLUMNS`,
  (b) rejects any key that collides with a canonical feature name, (c) requires the context's bar
  timestamp == the request bar, (d) preserves **missing** (key `strategy_context` absent → no merge)
  versus **supplied-empty** (dict present, zone sides 0, prices omitted).
- `runtime/live_rail_feeder.py:_ensure_features` already holds `enriched`: emit
  `context_for_row(context_arrays(enriched, swing_window), -1)` plus its bar timestamp under one nested
  `strategy_context` key in `as_trade_data` (the existing same-close check already guards the join).
- `runtime/live_engine_hook.py` ~1124–1131: orchestrator input = `{**engine_input, **validate_context(...)}`;
  `engine_input` (EngineRunner/model path) unchanged. Backtest (`backtest_v2.py:4070`) routes through
  the same `validate_context`.

Tests: real `_build_ohlcv_and_auxiliary` → FeatureStore → orchestrator with session `"london"` and
`1.0`; feeder→hook probe: every context key reaches strategies, none reaches `engine_input`;
collision/unknown-key/wrong-bar rejected; missing vs supplied-empty distinguished; live vs backtest
context dict equal on a shared bar.

## Wave 2 — one observation per closed bar, both paths (SB-03)

- Strict `backtest.strategy_observation_schedule ∈ {candidate, every_bar}` (`_require_bt_cfg`, F-058
  pattern), in every config carrying `backtest` (non-`params`, hash-neutral).
- Shared observation helper (extract the `_feat_dict` build at `backtest_v2.py:4057-4079`). Cache key
  = **(instrument, timeframe, bar timestamp)**; a repeat key returns the cached `OrchestratorResult`
  and never advances strategy state again.
- Backtest `every_bar`: observe each closed candle with a feature row after the engine processes it,
  independent of candidate approval; the candidate path reads the cache. `candidate` keeps today's code.
- Live: the hook calls the same helper/cache, so a duplicate request for the same bar does not
  double-advance; a skipped bar is a gap.
- Gaps: S4 already checks contiguity; **fix S6** to require timestamp contiguity for its
  consecutive-MACD comparison (same `_contiguous` helper); S14/S15 state resets on a gap.
- Proofs on a **2-month XAUUSD slice on the 16-bar grid** (no full-corpus run): `candidate` ledger and
  events byte-identical; `every_bar` = exactly one advance per admitted bar incl. rejected candidates;
  duplicate-request and gap fixtures; no row index > current bar read; replay of the slice through the
  live hook path yields the same per-bar strategy observation sequence as backtest `every_bar`. Then
  set active config to `every_bar` and record the A/B diff (counts only, no G001).
- The silent `except Exception: pass` at `backtest_v2.py:4082` (F-105 class) is reported, not changed.

## Wave 3 — canonical quantities and identity (SB-04, SB-06, SB-05)

**SB-04 (S4).** Replace `s04_stat_arb.py:106-110` with `derived_math.ema_spread_atr(ema_fast, ema_slow, atr, close)`
(FM-030); NaN → `NO_TRADE("UNKNOWN")`; rename `z_score` → `spread_atr`. Policy (threshold, contraction,
contiguity, RSI/momentum steps) untouched. Parity test over a grid incl. warmup; adjudicate in the
feature-math lint ledger if pinned. FM-030 `active:false` vs `atr_absolute` config stays reported only.

**SB-06 (S16 exact targets).** Register first (ontology + registry, `validate_registry()==[]`) typed
level records: `{pdh,pdl,eqh,eql}_level` price + `_level_ts` (formation/availability bar time), produced
by the same finders that emit the distances (`feature_pipeline.py:1425-1431`, `features/smc/levels.py`),
NaN/absent when no level. Context columns only, not the vector. Rejection-block targets keep the
existing near-edge semantics of the distances (`features/smc/rejection.py:85`): **BUY targets the
bearish block's `low`, SELL targets the bullish block's `high`**, carried with zone identity (below).
S16 picks the nearest available level price ahead of close on the trend side; FM-129
`reward_risk_clears` unchanged. Missing price → candidate unavailable; no tanh fallback;
`atr_distance_from_tanh` untouched. Test: the saturated 20-ATR case targets 2700 exactly.

**SB-05 (S11 temporal retest).** Needs Waves 1–2. Zone identity first:
- Extend FM-142 context with `{kind}_zone_formed_ts` (absolute formation bar time from
  `Zone.formed_at_index`, `features/smc/_geometry.py:33`) and `{kind}_zone_id` = hash of
  (producer kind, side, formed_ts, instrument, timeframe). Price-only identity is not used.
- State machine per zone kind, keyed by `zone_id`, for direction d = trend with `zone_side == d`:
  1. **DEPARTED**: a bar closes beyond the favourable edge by ≥ `departure_atr` × ATR_price.
  2. **TOUCHED**: a later bar's interval overlaps the zone — `bar.low <= zone.high AND bar.high >= zone.low`.
  3. **HOLD → signal**: the touch bar or a later bar within `hold_bars` closes on the favourable side
     of the near edge. Touch and hold **may share a bar** (proposed; confirm).
  - **Invalidate/reset** on: close through the far edge, `zone_id` change (replacement), zone absent,
    timestamp gap, or `retest_lookback_bars` elapsed since departure.
- New strict keys under `strategy_engine.s11_zone_retest` (`departure_atr`, `hold_bars`,
  `retest_lookback_bars`); docstring states the sequence. Confirm the bracketed choices before coding.

## Wave 4 — policy items (SB-07, SB-08, SB-09, doc drift)

**SB-07 (S8).** Vote: `sign(macd_hist_raw)` (FM-049) replaces `macd_hist_z` in `_vote_signal`.
Magnitude: register `macd_hist_atr = macd_hist_raw / (atr*close)` first (new FM, inactive identity);
`_feature_score` (`s08_ml_ensemble.py:224`) uses `abs(tanh(macd_hist_atr / macd_atr_scale))` — still a
magnitude; a signed strength would be a separate policy change (not done). Calibration of
`macd_atr_scale`/thresholds uses chronological **development** data, checked on **validation**, policy
frozen, then a single run on an **untouched test** window — none of it the Wave-2 parity slice;
arithmetic unit fixtures stay separate. Per the design doc §8 research separation. BitNet packet unchanged.

**SB-08 / SB-09.** Doc-only: S5 zone proximity is supporting evidence (supplied-empty ≠ veto, unlike
S7); S17's active-level interval is a strategy construction, not MKT-Z01. Both rows stay
**uncertified / pending** in §5.

**Doc drift.** Replace "No authority: consensus weight is 0.0" headers (grep all strategies) with a
pointer to the regime-override weight audit.

## Wave 5 — close-out

- Fix the stale 47-vs-46 coverage assertion separately.
- Update review §5 + design doc §3 rows with scoped status (corrected item ≠ strategy aligned);
  topic doc `docs/topics/model-intent-and-feature-ownership.md`; new finding in
  `docs/current-findings.md` + CLAUDE.md truths index for SB-01…06; SESSION LOG.

## Critical files

`src/strategies/{base_strategy,s01_crt_wrapper,s04_stat_arb,s06_scalping,s08_ml_ensemble,s11_zone_retest,s16_structural_target}.py`,
`src/features/strategy_context.py`, `src/features/feature_pipeline.py`, `src/features/smc/{levels,rejection}.py`,
`src/runtime/{live_rail_feeder,live_engine_hook,backtest_v2}.py`, `configs/formulas/market_ontology.yaml`,
`configs/production/*.json`.

## Verification

1. Per wave: targeted pytest (strategies, orchestrator, strategy_context, live hook, feeder) vs baseline.
2. `check_governance_invariants.py --all` + `construction_protocol.py validate-completion` per manifest.
3. Re-run the review's probes (S1 london/1.0, live context split, S4 parity, S11 side + non-overlapping
   bar, S16 saturated target, S14 timing) — each shows the corrected behaviour.
4. Wave 2: byte-identical `candidate`; one advance per bar in backtest and live-replay; duplicate/gap fixtures.

## Open before coding

- Confirm S11 choices (touch+hold same bar, reset list) and new FM names (SB-06 levels, SB-07 `macd_hist_atr`).
- Owner of the dirty runtime files.

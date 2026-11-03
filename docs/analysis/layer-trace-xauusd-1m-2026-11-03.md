# Layer trace — XAUUSD M15, one month (2026-11-03)

Point-in-time analysis. Code wins on conflict. Artifacts: `results/layer_trace_month/2026-11-03/`
(`run1` = before fixes, `probe1` = observation probe, `run2` = after fixes).

## Run identity

| Item | Value |
|---|---|
| Corpus | `data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv`, 2,300 rows, sha256 `dcaf88a76b927d53…` |
| First / last bar | 2026-07-06 01:00 / 2026-08-07 23:45 (file clock); first traced bar 2026-07-06 17:30 UTC (78 warmup bars) |
| Config | `ACTIVE_VERSION` = `v2_htfcrt_2026_08`, params hash `7de09f62…` |
| Code | HEAD `33f00164`, tree dirty (99 files under `src/` already had uncommitted edits before this session) |
| Run ids | run1 `lt_20261103_171551_XAUUSD`, run2 `lt_20261103_172733_XAUUSD` |
| Result | 0 trades both runs |

## Funnel

| Step | Count | How they ended |
|---|---|---|
| SWEEP | 92 | 71 killed by the H4 clock flip, 21 displaced |
| DISPLACEMENT | 21 | 10 expanded; 5 retrace resets, 3 extension resets, 2 H4 flips, 1 weekend gap |
| EXPANSION | 10 | 0 retests: 4 extension, 2 retrace, 3 stop breached, 1 weekend gap |
| RETEST / trade | 0 | — |

## Layers, and the FMs each one consumed in this run

"Consumed" means the value reached a decision in this run, not only that it was computed.

| Layer | Module | Status this run | What it consumed, and what it meant here |
|---|---|---|---|
| L0 | `corpus_gate` + `ohlcv_schema` + `dataset_integrity` | PASS, 2,300 rows | Raw OHLCV. `dataset_id` still empty (known open). |
| L1 | `features.feature_pipeline` (schema 10.0, 79 slots) | PASS, built once | Computed every slot. **No slot reached a decision.** The CRT engine reads only `sweep_detected` (slot 20, FM-091 under `sweep_semantics=e01_lifecycle`), `candles_since_sweep` (slot 35, FM-093) and `momentum_score` (slot 12, FM-031 under `normalization_basis=atr_absolute`), and only on a RETEST bar. There were none. |
| L2 | feature states | no emitter | Not traced on this rail (known gap). |
| L3 | `config_layer.crt_engine_v2` | 2,222 bars | Engine-owned candle geometry, not pipeline slots (next table). |
| L4 | `runtime.parent_crt_feed` + `config_layer.htf_state` | 2,222 bars | H4 parent CRT: SP-001 sweep and SP-002 impulse at H4 scale, `classify_htf_state` (research catalogue FM-305), `resolve_objective`. 17 C3 confirmations: bias LONG 11 / SHORT 6. |
| L5–L6 | `EngineRunner` fusion gate, decision | not reached | They run only on `TRADE_OPENED`. |
| L7 | planner + `UltronRiskGate` | NOT_REACHED | `backtest_v2` does not import them (F-103). |
| L8–L9 | journal / outcome | not reached | No trade. |

### L3 detail: CRT engine inputs per transition (active values)

| Transition | Check | Quantity | Meaning here |
|---|---|---|---|
| RANGE→SWEEP | SP-001 `swept_high` / `swept_low` | M15 high/low vs the H4 range `h_ref`/`l_ref` | Wick through the range edge, close back inside |
| SWEEP→DISPLACEMENT | `body_ratio ≥ 0.65` | FM-010 body/candle_range | Strong-bodied bar |
| | `wick_size ≥ 1.0 × atr` | FM-002 candle_range vs engine ATR (SMA14 of FM-040 true range, price units) | Bar range at least one ATR |
| | directional impulse (F-074) | close vs sweep price | Close away from the swept side |
| DISPLACEMENT→EXPANSION | close beyond the displacement close, by ≥ 0.3 × ATR | engine ATR | Follow-through |
| EXPANSION→RETEST | `0.1·atr ≤ depth ≤ max(0.15·range, 0.3·atr)`, FM-028 ≤ 2.0 | depth = distance of the close from the swept edge | Price back near the swept edge |
| any → RANGE | 50% retrace reset, 1.618 extension reset | displacement body; sweep price | Failed or run-away setup |
| any → RANGE | H4 clock flip (EXPANSION/RETEST exempt), weekend gap > 120 min | HTF clock id; timestamps | New H4 window / session break |

## Semantic bugs fixed (decision-neutral)

run1 → run2 on the same slice: layer, bar, status and state are identical on all 4,447 trace
rows; the summary differs only in run id, timestamp and code hash; 4 RESET events changed index.

| # | Where | Bug | Fix |
|---|---|---|---|
| 1 | `crt_bar_driver.gap_reset` | The weekend-gap reset runs before `process_candle` stamps `candle.index`, so its telemetry and RESET event carried the loader row (920), while every other record uses the engine counter (858). The gap-ended expansion was reported as 187 bars when it was 125. | Stamp the engine's next index before the reset. The gap reason has no "HTF", so no shadow is created and no decision reads it. |
| 2 | L3 trace note | A gap that killed a live state was traced as `RANGE->RANGE` with an "HTF changed" reason (bar 920: an EXPANSION). | Note now ends `gap_reset_from=<state>`, using the existing `_trace_state_before`. |
| 3 | Telemetry `EXPANSION_RETRACE_CHECK` | `max_retrace_depth_abs` is the max distance from the swept edge, i.e. the least retraced point. `crt_funnel_diagnostic.py` read it as how close price came to qualifying. 1-bar episodes printed 0.0 for a check that never ran. Stop-breach and gap ends were `RESET_OTHER`. | Added `closest_depth_from_edge_abs`, `ceiling_at_closest`, `retest_checks`; old fields kept (name trap documented in code), `None` when no check ran; outcomes `STOP_BREACHED`, `EXPANSION_TTL_EXPIRED`, `BUILD_REJECTED`, `RESET_SESSION_GAP`. Diagnostic now uses the closest field. |
| 4 | L0 trace note | Read `self.total_candles` (does not exist) → `rows≈UNKNOWN`. | Uses the same row count as the trace header (2,300). |

After the fix, the closest any expansion came: 5.74 from the edge against a 4.26 ceiling
(2026-07-20 episode). Three 1-bar episodes were reset before any retest check ran.

## Retest reference switch (user decision 2026-11-03: pullback 0.3–0.7)

New strict key `setup.retest_reference` (declared in all 14 configs that have a `setup` section,
`swept_edge` everywhere, hash-neutral):

- `swept_edge` = the existing [PATCH 5] band near the swept edge (default, unchanged).
- `displacement_pullback` = the retest close's FM-096 signed retrace of the displacement body inside
  `execution_planner.pullback_retest_depth_min..max` (0.3–0.7, inclusive). This is the same band
  the planner uses to call an intent a pullback. FM-028 strength check kept, FM-096 NaN fails
  closed, and `retrace_semantics=signed_retrace` is required.
- Code: `config_layer/retest_geometry.py` (`evaluate_pullback_retest`) and
  `StateMachine._try_pullback_retest`. Tests: `tests/test_retest_reference.py`.
- Telemetry keeps the swept-edge distance in both modes. The CRTStateResolver still uses the
  swept-edge rule, so in pullback mode it can disagree with the engine (not switched).
- The 50% retrace reset still runs first, so under one H4 clock the reachable band is 0.3–0.5.

A/B on the same month (in-memory override of the active config, `ACTIVE_VERSION` untouched):

| Arm | Run id | Sweeps | Expansions | Retests | Trades |
|---|---|---|---|---|---|
| swept_edge (default) | `lt_20261103_181347` | 92 | 10 | 0 | 0, trace identical to run2 incl. notes |
| displacement_pullback | `lt_20261103_181701` | 96 | 10 | 2 | 0 |

The pullback arm frees state earlier, so it sees 4 more sweeps. Its two retests both died:

- 2026-07-16 15:15 UTC, retrace 0.391: rejected on the approval bar by the range-position filter
  ("Not in premium zone": a short must enter at or above the range middle). A displacement
  pullback can sit below the middle; a swept-edge retest never does. The two rules now interact.
- 2026-07-23 12:45 UTC, retrace 0.323: this LONG expansion was ~2 days old (kept alive through
  H4 flips). The approval bar fell to 4040.90, below the 4049.89 stop, so `inverted_sl_long`
  refused a trade that was already stopped out. Correct refusal.

n=2, one month: no claim either way.

### Second window (2026-11-04): 3.5 months, user kept the range-position filter

`data/mt5/XAUUSD_W2024-11-13-to-2025-02-25-r11536.csv` (6,559 bars, sha `a28b409a…`,
16-bar-grid aligned, clock declared). Artifacts: `results/layer_trace_month/2026-11-04/`.

| Arm | Sweeps | Expansions | Retests | What ended each retest | Trades |
|---|---|---|---|---|---|
| swept_edge | 233 | 26 | 1 | sizing refused (`ZERO_OR_INVALID_RISK_BAND`) | 0 |
| pullback | 234 | 27 | 5 | 2 premium + 1 discount filter, 1 off-session, 1 sizing refused | 0 |
| swept_edge + band from 0.30 | — | — | 1 | opened 2024-12-31 16:00 SHORT, STOPPED | 1 (−1.08R) |
| pullback + band from 0.30 | — | — | 5 | 3 zone, 1 session; the 2025-02-25 LONG opened, then refused by the fusion gate's risk check (`ultron_gate:regime_range_no_direction`) | 0 |

**New blocker, not from this session's changes: approval vs sizing.** The soft-confirmation gate
approves from `crt_engine.tier_2_threshold = 0.30`. The lowest `crt_engine.sizing_bands` entry
starts at 0.55. HEAD gave a score below every band a 0.5% floor; the uncommitted tree (work that
predates this session) refuses it instead (`crt_engine_v2.py` build: `ZERO_OR_INVALID_RISK_BAND`).
Every approved score on this window was 0.32–0.47, so under the current tree no approved retest
can be sized. The "+ band" rows declare the old floor explicitly as `[0.30, 0.005]`, in memory
only, to show what HEAD's behaviour would book. In an earlier session this slice booked 2 trades
on older code; it now books 1 even with the band, a difference not traced here.

**Resolved 2026-11-04 (user: "follow account C").** `ExecutionEngine.build_trade` now takes
`risk_pct` from the selected account (`core.position_sizing.AccountRules`, SL_max / K =
0.10 × 0.15 = 1.5% for account C). That is the same authority the backtest journal already sizes
with. The score band no longer sets or refuses the risk. A missing score or policy is still
refused (`RISK_SCORE_OR_POLICY_UNAVAILABLE`), and an invalid account fraction is refused as
`ACCOUNT_RISK_INVALID`. Rerun, no overrides except the retest mode:

| Arm | Trades | Detail |
|---|---|---|
| swept_edge | 1 | 2024-12-31 16:00 SHORT, 0.35 lot, STOPPED, −1.08R / −₹7,368 net, inside C's $90 = ₹7,560 all-in stop |
| pullback | 0 | the 2025-02-25 LONG is refused at the fusion gate (`ultron_gate:regime_range_no_direction`) |

Identical to the in-memory band runs above. `crt_engine.sizing_bands` / `resolve_risk_pct` now
only feed a log line.

Also seen: 4 of the 5 pullback retests have a retrace inside 0.3–0.7, yet the planner labels
them `breakout`, not `pullback`. Its pullback intent also needs
`pullback_max_candles_since_sweep ≤ 5`. That is consistent with its own rule, not a defect.

## Open — needs a decision (not changed)

1. **Retest band vs 50% retrace reset** (pre-switch observation, still true for `swept_edge`). On all 10 expansions, a close inside the retest band
   needs a retrace of 0.58–2.01 of the displacement body; the same-clock reset fires at 0.50. So a
   retest can only happen after an H4 flip, when EXPANSION is exempt from every reset. In 6 of 10
   the band lies past the displacement open, which FM-096 itself defines as a failed
   setup (> 1). The intent layer expects 0.3–0.7 (`pullback_retest_depth_min/max`). Three
   declared meanings disagree (§6.2 `TruthConflict`). One month, n=10: an observation, no claim.
2. **Inert parent thresholds.** `parent_crt.htf_state.expansion_min_range_ratio` (1.2) and
   `accumulation_max_range_ratio` (0.7) do not change `classify_htf_state`'s output (50,000
   random pairs: 0 changes; `distribution_min_range_ratio` changed 8,918).
3. **Parent bias arrives late.** C3 is confirmed only when the H4 bar closes; 10 of 17 times
   its objective was already ACHIEVED at that moment.
4. **Pullback vs range-position filter.** In pullback mode the premium/discount check at
   approval can veto entries a swept-edge retest would never reach. Keep it, or measure it
   against the displacement instead of the range middle?
5. **Old expansions.** H4-flip protection lets an expansion live up to 495 bars; the second
   pullback retest came ~2 days after its expansion started.
6. **Pre-existing test reds**, from uncommitted work that predates this session:
   `test_displacement_origin_kill.py` / `test_backtest_admission_trace.py` (16, build now
   rejects `RISK_SCORE_OR_POLICY_UNAVAILABLE`), `test_timeframe_guards.py` (2, fixture has no
   `timeframe`), FM-027/FM-096 certification tests (4, `derived_math` zero body now NaN), and
   35 in the wider CRT retest-path set (same classes plus 16 `PermissionError: '.'` in replay
   runner tests). None of the failure output mentions the code changed here.

Also fixed while here: the constructor's EXPANSION_EXPIRED event read the farthest point as
"max retrace" and computed `ceiling − depth`. It now uses the closest approach and the distance
outside the band `[min_depth, ceiling]`. `tests/flow_review/test_fr_019.py` was updated, since
it pinned the old formula.

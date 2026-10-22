# Multi-timeframe number validation — design (W1 → M1, down to the RR layer)

| Field | Value |
|---|---|
| Status | **DESIGN — not sealed, nothing run.** Code only after the user confirms. |
| Date | 2026-10-14 |
| Ordered by | User ("validate multiple numbers, recheck feature schema values, compute and record; weekly bar to minute bar; GPU later; invent an equation") |
| Extends | [Program 12 timeframe ladder](preregistration-program-12-timeframe-ladder.md) (`src/research/timeframe_ladder/`), and does not replace it |
| Authority | Research only. No config, feature-code or production change (CLAUDE.md §6.5). |
| Instrument | XAUUSD |

## 1. Why

Every H4 study on 2026-10-14 (the Codex RR grid, the long-only holdout, candle-range tuning and the daily trend filter) ended the same way. The rule's result equalled the "trade every bar on the same side" control, so the result was gold's drift and not information. Meanwhile, the numbers inside those rules were conventions that nobody had derived: ATR period 14, stop buffer 0.2 × ATR, target 1.5R, SMA 50 and EMA 9/21. The only measured numbers are the costs (spread 0.09, slip 0.09, commission 0.08; F-082, and slip rests on n = 7).

This design checks every feature number on every timeframe. It then replaces the all-bars control with a formula that needs no fitting.

## 2. Layers

```
L0 Bars      W1 · D1 · H4 · H1 · M15 · M5 · M1
L1 Features  all schema features recomputed per timeframe, each against an independent recompute
L2 Numbers   the assumed settings as a frozen grid
L3 RR walk   every bar × side × stop/target setting -> net R      (GPU)
L4 Record    parquet + manifest (corpus sha, declaration sha) + HTML report
```

| Layer | Content | Check that must pass first |
|---|---|---|
| L0 | Build every timeframe from the finest base, using one aggregation authority (`features.parent_candle.ParentCandleBuilder` / `research.resample`) on the market calendar (fx_metals day = 17:00 New York, F-120). | Built H1/H4 equal MT5's own H1/H4 bar for bar (H4 already 3,095/3,095). |
| L1 | `FeaturePipeline` on each timeframe, passing the calendar explicitly. Each feature is compared against an independent recompute (the `tools/feature_audit` trunk method), plus a unit check, a range check and the cross-timeframe scaling law of §3.1. | Group verdicts (§5) are known for every slot, not just 58 of 79. |
| L2 | Grid (example): ATR period {7, 14, 21} × stop buffer {0.1, 0.2, 0.5} ATR × target {1, 1.5, 2, 3} R × trend average {20, 50, 100}. Frozen with a sha256 before the run. | Declaration logged before any result. |
| L3 | Vectorized walk in torch (CPU now, `cuda` by changing the device). Same geometry as `tools/h4_long_holdout/replica.py`: SL first on the same bar, a gap through the stop fills at the open, funding. | Trade-for-trade parity with the CPU replica and with the 2026-10-03 `multi_tp_walk` golden matrix, before any GPU number is used. |
| L4 | `results/number_validation/<run>/` parquet + manifest + report page. | Manifest sha matches the inputs. |

## 3. Equations

### 3.1 Volatility time-scaling

  σ(T) = σ(base) · T^H

σ(T) is the typical move over T base bars, and H is measured on gold. H = 0.5 is a random walk, H > 0.5 means moves continue and H < 0.5 means they revert. This equation links the timeframes. For example, it says what a 0.2 × ATR buffer on H4 corresponds to on M15 or M1. It also gives L1 a check: an ATR feature that breaks the measured law on one timeframe is suspect.

### 3.2 Drift-adjusted barrier null (the "no information" baseline)

Price with drift μ and variance σ² per bar starts at 0, with the stop at distance a and the target at distance b:

  ν = 2μ / σ²
  P(target first) = (1 − e^{νa}) / (e^{−νb} − e^{νa})
  E_null(m) = P · m − (1 − P) − cost_R,  with b = m · a

- **Sanity check:** as μ → 0, P = a / (a + b) = 1 / (1 + m). At 1.5R that is 40% before costs.
- **Use:** the value a rule adds = measured E − E_null(m, μ, σ), with μ and σ estimated only from bars before the signal.
- **Why:** it removes gold's drift by formula, so no all-bars control has to be traded and no holdout months are spent fitting it.
- **Origin:** the formula is the standard Brownian first-passage (gambler's ruin) result. What is new here is its use as the registered null.

Both equations are registered as ontology nodes (CLAUDE.md §6.6) **before** any code computes them.

## 4. Data inventory (verified 2026-10-14)

| Timeframe | On disk | Note |
|---|---|---|
| M1 | no | Needs a strict MT5 fetch. MT5 M1 depth is likely about a year (UNVERIFIED). |
| M5 | `data/mt5/XAUUSD_M5.csv`, 52,199 rows from 2025-10-06 | about 1 year |
| M15 | `data/mt5/XAUUSD_M15.csv`, 47,275 rows, 2024-05-22..2026-05-21 | base corpus |
| H1, H4 | yes | H4 equals the M15 buckets |
| D1, W1 | no | Built in L0. W1 has about 104 bars over 2 years, so it is context only and too few for statistics. |
| Unseen | Codex validation window 2027-01-07..03-31 | the only untouched window; every other month to 2026-10-06 has been looked at |

Compute: no GPU on this machine (no `nvidia-smi`, `torch.cuda.is_available()` False). The user will share GPU details later. torch keeps the L3 code device-agnostic.

## 5. First L1 slice: H4 formula health by group (2026-10-14)

From `results/divergence_h4.json` (3,017 H4 bars, 59 formulas; 58 schema slots + the CRT resolver), with the contamination verdicts checked against source. Classes: **ALIGNED** (equals the independent recompute; alternatives change 0 decisions) · **DEFINITION OPEN** (faithful to its registered formula; a common alternative changes decisions; the user's choice) · **CONTAMINATED** (the value does not mean what its name or contract says) · **CLEANED** (was contaminated, fixed by a recorded decision).

| Group | Verdict | Evidence |
|---|---|---|
| ohlcv | ALIGNED | 0/3,017 trunk diffs; H4 = M15 buckets 3,095/3,095 |
| trend | ALIGNED | ema_spread 2,525 float32 gaps (max 2.6e-05 ATR, 0 sign changes) |
| momentum | DEFINITION OPEN | Wilder RSI: 30/70 zone differs on 588 bars (user: research, record both); momentum Wilder: 57 |
| volatility | DEFINITION OPEN, high impact | Wilder ATR: 711 decision changes, regime 462 bars (15%); ATR sets the RR stop |
| volume | CONTAMINATED (data) | volume = MT5 tick count, not traded volume (F-099); the spike threshold is also open (26% fire rate vs 11% / 1%) |
| session | CLEANED | hour wrong on 100% and session on 67% before the clock decision (F-120); bar-majority label open (176) |
| structure | DEFINITION OPEN, severe | swing-sequence HH/LL differs on 49% / 38% of bars |
| displacement | ALIGNED + open | retest measured to the swept level: 768 bars (25%) |
| liquidity | CONTAMINATED (meaning) | `feature_pipeline.py:1205-1227` measures distance to the last swing high/low and the last BOS level even after they are swept or closed through. That conflicts with the MKT-E01 active-level contract the sweep features follow (F-112). The trunk's nearest level is already dead on 2,097 of 3,017 bars (70%). The 0.7 cut-off is read only by a sidecar (`market_state_cluster_engine.py:224`, F-012); its decision impact elsewhere is not measured. |
| smc | DEFINITION OPEN + a contamination trap | PDH/PDL are correct on SSOT frames (`corpus_store.py:625` sets the instrument). A frame built by `pd.read_csv` falls back to UTC days without a warning (`feature_pipeline.py:475-478`): pdh differs on 59% of bars, with 481 side flips. `backtest_v2.py:2665` passes the calendar explicitly; how many of the 103 other `FeaturePipeline(` callers pass untagged frames is UNVERIFIED. `smc_max_window` = 100 is labelled a performance bound (config `_comment_smc_max_window`) but decides which zones exist (300 changes 1,199 presence values). OB / FVG / CHoCH definitions open (461 / 343 / 179). |
| rejection | DEFINITION OPEN | Downgraded from the preliminary "contaminated": the window (251) follows `smc_max_window`. The registered invalidation ends a block on the first trade into its wick (`smc/rejection.py:46,53`), so "price inside a block" is almost never true (64 vs 344 bars). That is a definition choice. |
| candle (added 2026-10-15) | ALIGNED + one open data point | body_size / candle_range / body_ratio equal the float64 recompute and the engine's `candle_math` path on 3,017/3,017 bars. float32 body_ratio puts 0 bars on the wrong side of 0.5 / 0.6 / 0.65; the one float32-vs-float64 disagreement (2025-02-04 18:00, exact ratio 0.5) is float64's error. The size slots are in dollars: median H4 range $11.14 → $39.31 (×3.53) from the first to the last 6 months, against ×1.01 when divided by ATR. Their only model consumer, ZoneGate, was fit on another market (open/close mu ≈ 732). |
| crt | ALIGNED but near-constant | the resolver on H4: RANGE 3,011 / SWEEP 6 (built for M15) |

**Not covered (18 of 79 schema slots; body_size / candle_range / body_ratio added 2026-10-15):** upper/lower_wick_ratio, pin_lower/upper, hammer, shooting_star, doji_material, dragonfly/gravestone doji, engulfing_bull/bear, inside_bar, compression_ratio, rejection_intensity_signed/lower/upper, engulfing_strength, morning_star. Seven of them (hammer, shooting_star, doji_material, engulfing ×2, inside_bar, morning_star) have only the one-month card comparison in the report's Candle Images section. The other 11 have no check at all. None of the 18 reaches a model or an active decision: every model vector removes them (`_V5_ONLY_FEATURES`), strategy S2's reader votes with weight 0.0, and `confirmation_state.py` has no importer. This is the first L1 gap to close.

## 6. Order of work (after confirmation)

1. L0 on the CPU: build D1/W1, fetch M1 (user approval for the fetch), run parity against the MT5 H1/H4 files.
2. L1 on the CPU: close the 21-slot gap on H4, then run every timeframe.
3. Register both equations, freeze the L2 grid, build the L3 torch walk and prove parity on the CPU.
4. Move L3 to the user's GPU; check parity again on the device.
5. Any setting that beats E_null on history is tested once, on the 2027-01-07..03-31 window.

L2 (threshold catalog) and L3 (GPU walk, backend contract, trade-trace output) are specified in [`semantic_decision_chain_design.md`](semantic_decision_chain_design.md) (2026-10-18).

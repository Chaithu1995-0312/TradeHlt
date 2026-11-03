# S15 BUY targets and repeated FM sequences — 2026-10-28

## Index

1. [Verified discussion](#verified-discussion)
2. [Correct BUY ranking](#correct-buy-ranking)
3. [Current FM evaluation sequence](#current-fm-evaluation-sequence)
4. [What repeats](#what-repeats)
5. [Measured repeated sequences](#measured-repeated-sequences)
6. [Next research decisions](#next-research-decisions)
7. [Evidence and validation](#evidence-and-validation)

## Verified discussion

Scope: the 136 BUY signals from the existing 240-row XAUUSD M15 S15 reconstruction. This continues the user's pasted discussion; it does not measure other strategies or executed trades.

| Claim | Result | Evidence / correction |
|---|---|---|
| 136 BUY / 104 SELL | CONFIRMED | All 240 original rows counted and checked against the instrumented replay. |
| Signal #159 has largest BUY target distance, about 43.29 | CONFIRMED | All 136 BUYs sorted at full precision. |
| The pasted top-five list is the five largest BUY targets | REFUTED | Correct top five are #159, #158, #157, #27 and #160. |
| The pasted timestamps match the delivered workbook | REFUTED | #159 is 2026-07-30 01:15 IST; #156 is 2026-07-30 00:15; #217 is 2026-08-05 19:30; #229 is 2026-08-06 07:30. |
| All BUYs have about 2:1 R:R | CONFIRMED | Every BUY checked, not sampled; min 1.99999999999994, max 2.00000000000005. |
| A larger target distance means a more profitable / higher expected-reward trade | UNVERIFIABLE | Only target geometry is known. Expected reward requires probabilities and costs; realized profit requires fills, sizing and exits. |
| Repeated BUY signals prove distinct new setups | UNVERIFIABLE | No setup identity is captured. Persistence and repetition can be measured; independent setup identity cannot. |

The pasted dates and ranking are stale relative to the local delivered extraction. The original workbook and HTML remain unchanged. Use [the new interactive report](../artifacts/2026-10-28_s15-buy-fm-sequencing.html) for filtering and all 136 BUYs.

## Correct BUY ranking

Rank by **target distance = TP − entry**, in quoted XAUUSD price units. All 136 BUYs have essentially 2R targets, so a wider target also means a proportionally wider stop. This is primarily an ATR-distance ranking under this configuration, not a ranking of trade quality or profit. With a fixed risk budget, position sizing may shrink as the stop widens, subject to lot rules; price distance alone does not rank account-currency reward.

| Rank | Signal # | Bar start IST | Entry | SL | TP | Target distance | Stop distance |
|---|---|---|---|---|---|---|---|
| 1 | 159 | 2026-07-30 01:15 | 4044.73000 | 4023.08571 | 4088.01857 | 43.28857 | 21.64429 |
| 2 | 158 | 2026-07-30 01:00 | 4069.34000 | 4048.97143 | 4110.07714 | 40.73714 | 20.36857 |
| 3 | 157 | 2026-07-30 00:45 | 4084.01000 | 4064.71857 | 4122.59286 | 38.58286 | 19.29143 |
| 4 | 27 | 2026-07-14 21:00 | 4074.20000 | 4055.32286 | 4111.95429 | 37.75429 | 18.87714 |
| 5 | 160 | 2026-07-30 04:15 | 4088.57000 | 4070.59857 | 4124.51286 | 35.94286 | 17.97143 |
| 6 | 156 | 2026-07-30 00:15 | 4106.76000 | 4090.19429 | 4139.89143 | 33.13143 | 16.56571 |
| 7 | 221 | 2026-08-05 21:15 | 4232.83000 | 4216.96286 | 4264.56429 | 31.73429 | 15.86714 |
| 8 | 176 | 2026-07-30 20:30 | 4085.58000 | 4070.22000 | 4116.30000 | 30.72000 | 15.36000 |
| 9 | 222 | 2026-08-05 21:45 | 4241.44000 | 4226.15500 | 4272.01000 | 30.57000 | 15.28500 |
| 10 | 220 | 2026-08-05 20:30 | 4258.03000 | 4242.82643 | 4288.43714 | 30.40714 | 15.20357 |

For #159, entry = 4044.73, stop distance = 21.64428632, target distance = 43.28857263. Its signal-bar interval is **2026-07-30 01:15–01:30 IST** (2026-07-29 19:45–20:00 UTC). Intervals are bar labels, not trade holding periods. The bar-close-dependent calculation cannot be assumed available at the bar's opening time.

## Current FM evaluation sequence

Active config: `v2_htfcrt_2026_08`, `normalization_basis=atr_absolute`. Consequently the emitted names `ema_spread` / `momentum_score` bind to **FM-030 / FM-031** in this source snapshot, not the legacy FM-022 / FM-023 formulas. The saved experiment uses a process-local `every_bar` schedule; the active production setting remains `candidate`.

| Order | FM inputs / derived state | Current evaluation |
|---|---|---|
| 1 · Price and history | close [FM-088] + atr [FM-041] → price ATR [FM-074] | Positive close and price ATR; update two 200-observation windows. Declared closures may be crossed; missing trading bars reset S15 history. |
| 2 · Body band | body_ratio [FM-010] → body_commitment [FM-071] | Require code ≥ 1. Ontology edges 0.33 / 0.70; this measures body size, not candle direction. |
| 3 · Momentum band | momentum_score [FM-031] → momentum_magnitude [FM-073] | Rank absolute momentum among the latest 200 trading observations, including current. Require code ≥ 1; percentile edges 0.33 / 0.66. Sign is discarded. |
| 4 · ATR band | atr [FM-041] → atr_magnitude [FM-072] | Rank close-relative ATR in its own latest 200 observations; code ≥ 1. FM-072 is not FM-050 absolute-ATR volatility_regime. |
| 5 · Market state | sideways [FM-123], volume [FM-089] | Require sideways = 0 and volume > 0. sideways = 0 also exists before both swing sides are known; it alone does not certify a complete trend. |
| 6 · BUY alignment | higher_low [FM-121]; macd_line [FM-047], macd_signal [FM-048], macd_hist_raw [FM-049]; ema_spread [FM-030] | Require HL > 0, line > signal, raw histogram > 0, spread > 0. SELL uses lower_high [FM-122] and the inverse signs. A fresh pivot or crossover is not required. |
| 7 · Confidence | volume_spike [FM-063] + configuration | min(base_confidence + spike_step × volume_spike, 1): 0.55 or 0.65 here, with minimum 0.55. This is a policy score, not a calibrated win probability. |
| 8 · Suggested levels | price ATR [FM-074] + configuration-owned stop / RR policy | BUY: entry = close; SL = close − 1 × price ATR; TP = close + 2 × price ATR. Shared sizing may reject a result. No fill is inferred. |

This is **code evaluation order and data dependency**, not a required time-ordered market-event sequence. The three bands are all computed before their combined veto. Structure, MACD and EMA conditions are then read from the same bar. There is no S15 requirement that “new higher low → later MACD crossover → later entry” occur in that order. Only the rolling histories have explicit observation memory here. Source implementation: [S15](../../src/strategies/s15_structure_momentum.py), [shared helper](../../src/strategies/base_strategy.py), [magnitude encoder](../../src/features/magnitude_states.py).

Policy-owned parameters: `base_confidence=0.55`, `spike_step=0.1`, `min_confidence=0.55`, `band_window=200`, `min_body_band=min_momentum_band=min_atr_band=1`, `sl_atr_mult=1.0`, `tp_rr_ratio=2.0`. These are not FM identities. Ontology band definitions remain distinct from the strategy's minimum acceptable band.

Named feature/state values remain rule inputs. Nothing here projects, changes, or compares trained model-vector dimensions. This is not the Gaussian zone model or vector pattern similarity.

## What repeats

- **Exact logical overlap:** FM-049 raw histogram is FM-047 minus FM-048. For coherent finite inputs, line > signal and histogram > 0 express the same bullish relation; the SELL inverses overlap too. Observed predicate disagreements: **0/2038**. Keeping both can act as consistency checking, but is not two independent confirmations. No runtime change is made.
- **Persistent structure:** FM-121 stays set until a subsequent swing-low confirmation changes its comparison. It is not a one-bar “new higher low” event. FM-122 behaves analogously for SELL. The same structural state can therefore support many eligible bars.
- **Repeated measurements with different roles:** FM-041 feeds relative-ATR ranking (FM-072), price ATR (FM-074), and the denominator behind FM-030/031. FM-010 → FM-071 and FM-031 → FM-073 are input-to-state transformations, not independent evidence. Shared ancestry does not make these different calculations interchangeable.
- **Related, not identical:** EMA separation and MACD share price/EMA ancestry but are not algebraically identical filters. No independence or predictive value is established. Volume presence (FM-089) is an eligibility test; FM-063 adjusts confidence.
- **Magnitude is directionless:** FM-071 uses body size and FM-073 uses absolute one-bar momentum. **56/136 BUY signals have negative one-bar momentum** in this replay. That is compatible with the current persistent-structure / trend-alignment rule and does not by itself prove a defect.
- **No strategy-level new-event latch:** `compute` can return another BUY while its conditions remain true. Once-per-bar observation suppresses duplicate work on one timestamp; it does not identify distinct setups across timestamps. Position admission, fills and exits are separate downstream questions.

FM registration is not Semantic OS concept certification. Grounding `feature_pipeline:higher_low` and `feature_pipeline:macd_hist_raw` returned **UNKNOWN / unmapped**. The FM formulas and source behavior above are verified; accepted v2 market-concept bindings are not claimed. The old S15 module header's blanket “consensus weight is 0.0” is not used as evidence of effective runtime contribution.

## Measured repeated sequences

Replayed the same admitted 2116-row corpus and recorded **2038 unique S15 evaluations**. All 240 signal directions, timestamps and entry/SL/TP triples match the previous extraction exactly; saved aggregate fingerprint also matches. Source/config/corpus hashes matched the original snapshot and remained stable during capture.

| First disposition in code order | Observations |
|---|---|
| 200-bar history not ready | 199 |
| Magnitude band veto | 1094 |
| Sideways / absent volume veto | 335 |
| No unique directional alignment | 170 |
| BUY | 136 |
| SELL | 104 |

### Repeated BUY signatures

Signature = **B**ody-band / **M**omentum-band / **A**TR-band / **V**olume-spike. Band codes are 0 low, 1 medium, 2 high; V is 0 or 1. Every BUY already passes the fixed BUY predicate skeleton. Counting only accepted BUYs is selection-conditioned and cannot estimate a signature's success rate or edge.

| Signature | BUY count | Share of BUYs |
|---|---|---|
| B1/M1/A2/V0 | 25 | 18.4% |
| B1/M1/A1/V0 | 18 | 13.2% |
| B2/M2/A2/V0 | 17 | 12.5% |
| B1/M2/A2/V1 | 16 | 11.8% |
| B2/M2/A2/V1 | 12 | 8.8% |
| B1/M2/A2/V0 | 9 | 6.6% |
| B1/M1/A2/V1 | 8 | 5.9% |
| B2/M1/A2/V0 | 8 | 5.9% |
| B1/M2/A1/V1 | 7 | 5.1% |
| B1/M2/A1/V0 | 5 | 3.7% |
| B2/M2/A1/V1 | 5 | 3.7% |
| B2/M2/A1/V0 | 4 | 2.9% |
| B2/M1/A1/V0 | 2 | 1.5% |

There are **13 distinct accepted band signatures**. Exact duplicate vectors across the 12 captured numeric inputs: **0**. Repeated categories therefore must not be described as identical full numeric feature rows or identical model vectors.

### Consecutive BUY runs

Definition: maximal runs of actionable BUYs on **strictly adjacent 15-minute bar labels**. A NO_TRADE, SELL, or wall-clock gap ends a run. Scheduled closures are deliberately not joined in this descriptive grouping, even though S15's 200-bar history can cross them. These are descriptive run IDs, not setup or trade identities.

**136 BUY bars → 72 runs; 34 runs contain at least two BUYs. 64 BUY bars follow another BUY in the same run; longest run = 7 bars.** Of those adjacent BUY pairs, **18** retain exactly the same B/M/A/V signature.

| Run | BUY bars | Signal numbers | First bar IST | Last bar end IST |
|---|---|---|---|---|
| 23 | 7 | 81, 82, 83, 84, 85, 86, 87 | 2026-07-21 10:00 | 2026-07-21 11:45 |
| 10 | 5 | 39, 40, 41, 42, 43 | 2026-07-15 18:00 | 2026-07-15 19:15 |
| 68 | 5 | 224, 225, 226, 227, 228 | 2026-08-06 06:00 | 2026-08-06 07:15 |
| 14 | 4 | 58, 59, 60, 61 | 2026-07-17 11:30 | 2026-07-17 12:30 |
| 32 | 4 | 128, 129, 130, 131 | 2026-07-24 15:00 | 2026-07-24 16:00 |
| 39 | 4 | 153, 154, 155, 156 | 2026-07-29 23:30 | 2026-07-30 00:30 |
| 43 | 4 | 167, 168, 169, 170 | 2026-07-30 15:30 | 2026-07-30 16:30 |
| 63 | 4 | 216, 217, 218, 219 | 2026-08-05 19:15 | 2026-08-05 20:15 |
| 8 | 3 | 24, 25, 26 | 2026-07-14 18:45 | 2026-07-14 19:30 |
| 19 | 3 | 70, 71, 72 | 2026-07-20 14:45 | 2026-07-20 15:30 |

Top transitions below are only between two actionable BUYs on adjacent M15 observations, with no omitted NO_TRADE between them. They are observed category transitions, not prescribed event order.

| Previous signature | Next signature | Adjacent-pair count |
|---|---|---|
| B1/M2/A2/V1 | B1/M2/A2/V1 | 6 |
| B1/M1/A1/V0 | B1/M1/A1/V0 | 5 |
| B1/M2/A2/V1 | B2/M2/A2/V1 | 4 |
| B1/M1/A2/V0 | B1/M1/A2/V0 | 4 |
| B1/M2/A2/V0 | B2/M2/A2/V0 | 3 |
| B1/M1/A2/V1 | B1/M1/A2/V1 | 2 |
| B1/M1/A2/V1 | B1/M2/A2/V1 | 2 |
| B2/M2/A2/V1 | B1/M1/A2/V0 | 2 |
| B1/M1/A2/V0 | B1/M2/A2/V0 | 2 |
| B2/M2/A2/V0 | B1/M2/A2/V0 | 2 |

### All 136 BUY signals

| Reward rank | Signal # | Bar start IST | Entry | SL | TP | Target distance | Signature | Run |
|---|---|---|---|---|---|---|---|---|
| 76 | 1 | 2026-07-10 23:15 | 4100.81000 | 4091.92714 | 4118.57571 | 17.76571 | B1/M1/A2/V0 | 1 |
| 122 | 12 | 2026-07-13 15:15 | 4068.38000 | 4061.71786 | 4081.70429 | 13.32429 | B2/M2/A1/V0 | 2 |
| 132 | 13 | 2026-07-13 15:45 | 4065.12000 | 4058.79357 | 4077.77286 | 12.65286 | B1/M1/A1/V0 | 3 |
| 54 | 19 | 2026-07-14 07:30 | 4016.72000 | 4007.08643 | 4035.98714 | 19.26714 | B1/M2/A2/V0 | 4 |
| 49 | 20 | 2026-07-14 08:00 | 4010.94000 | 4000.90929 | 4031.00143 | 20.06143 | B2/M2/A2/V0 | 5 |
| 48 | 21 | 2026-07-14 08:45 | 4018.07000 | 4008.00214 | 4038.20571 | 20.13571 | B1/M1/A2/V0 | 6 |
| 71 | 22 | 2026-07-14 09:00 | 4015.43000 | 4006.49857 | 4033.29286 | 17.86286 | B1/M1/A1/V0 | 6 |
| 109 | 23 | 2026-07-14 10:00 | 4020.68000 | 4013.40571 | 4035.22857 | 14.54857 | B1/M2/A1/V0 | 7 |
| 20 | 24 | 2026-07-14 18:45 | 4081.70000 | 4067.99143 | 4109.11714 | 27.41714 | B1/M1/A2/V1 | 8 |
| 18 | 25 | 2026-07-14 19:00 | 4087.61000 | 4073.36786 | 4116.09429 | 28.48429 | B1/M1/A2/V1 | 8 |
| 13 | 26 | 2026-07-14 19:15 | 4076.70000 | 4061.82500 | 4106.45000 | 29.75000 | B2/M2/A2/V1 | 8 |
| 4 | 27 | 2026-07-14 21:00 | 4074.20000 | 4055.32286 | 4111.95429 | 37.75429 | B1/M2/A2/V0 | 9 |
| 110 | 39 | 2026-07-15 18:00 | 4063.18000 | 4056.02929 | 4077.48143 | 14.30143 | B2/M2/A1/V1 | 10 |
| 106 | 40 | 2026-07-15 18:15 | 4067.82000 | 4060.33286 | 4082.79429 | 14.97429 | B1/M2/A1/V1 | 10 |
| 97 | 41 | 2026-07-15 18:30 | 4061.76000 | 4053.68500 | 4077.91000 | 16.15000 | B1/M2/A2/V1 | 10 |
| 81 | 42 | 2026-07-15 18:45 | 4055.81000 | 4047.14786 | 4073.13429 | 17.32429 | B1/M2/A2/V1 | 10 |
| 80 | 43 | 2026-07-15 19:00 | 4061.27000 | 4052.58571 | 4078.63857 | 17.36857 | B2/M2/A2/V1 | 10 |
| 77 | 44 | 2026-07-15 19:30 | 4064.34000 | 4055.47214 | 4082.07571 | 17.73571 | B1/M1/A2/V1 | 11 |
| 61 | 45 | 2026-07-15 19:45 | 4058.50000 | 4049.18071 | 4077.13857 | 18.63857 | B1/M2/A2/V1 | 11 |
| 52 | 46 | 2026-07-15 20:15 | 4060.69000 | 4050.95357 | 4080.16286 | 19.47286 | B1/M1/A2/V1 | 12 |
| 121 | 57 | 2026-07-17 07:15 | 3983.20000 | 3976.43857 | 3996.72286 | 13.52286 | B1/M2/A1/V1 | 13 |
| 72 | 58 | 2026-07-17 11:30 | 3999.65000 | 3990.73071 | 4017.48857 | 17.83857 | B2/M2/A2/V1 | 14 |
| 67 | 59 | 2026-07-17 11:45 | 4003.85000 | 3994.75857 | 4022.03286 | 18.18286 | B1/M1/A2/V0 | 14 |
| 73 | 60 | 2026-07-17 12:00 | 3996.30000 | 3987.38357 | 4014.13286 | 17.83286 | B1/M2/A2/V0 | 14 |
| 99 | 61 | 2026-07-17 12:15 | 3999.46000 | 3991.58071 | 4015.21857 | 15.75857 | B1/M1/A1/V0 | 14 |
| 78 | 64 | 2026-07-20 07:30 | 4006.29000 | 3997.54714 | 4023.77572 | 17.48572 | B1/M1/A2/V0 | 15 |
| 64 | 65 | 2026-07-20 08:00 | 4014.87000 | 4005.66857 | 4033.27286 | 18.40286 | B2/M2/A2/V0 | 16 |
| 50 | 66 | 2026-07-20 08:15 | 4021.98000 | 4011.97357 | 4041.99286 | 20.01286 | B1/M2/A2/V0 | 16 |
| 58 | 67 | 2026-07-20 09:00 | 4027.23000 | 4017.74429 | 4046.20143 | 18.97143 | B1/M1/A2/V0 | 17 |
| 69 | 68 | 2026-07-20 09:15 | 4024.14000 | 4015.13714 | 4042.14571 | 18.00571 | B1/M1/A2/V0 | 17 |
| 131 | 69 | 2026-07-20 14:15 | 4019.04000 | 4012.61571 | 4031.88857 | 12.84857 | B1/M1/A1/V0 | 18 |
| 129 | 70 | 2026-07-20 14:45 | 4016.45000 | 4009.99714 | 4029.35571 | 12.90571 | B1/M1/A1/V0 | 19 |
| 128 | 71 | 2026-07-20 15:00 | 4019.19000 | 4012.65571 | 4032.25857 | 13.06857 | B1/M1/A1/V0 | 19 |
| 127 | 72 | 2026-07-20 15:15 | 4021.21000 | 4014.66000 | 4034.31000 | 13.10000 | B1/M1/A1/V0 | 19 |
| 130 | 73 | 2026-07-20 17:00 | 4032.58000 | 4026.13500 | 4045.47000 | 12.89000 | B1/M2/A1/V1 | 20 |
| 101 | 76 | 2026-07-21 07:45 | 4028.85000 | 4021.16786 | 4044.21429 | 15.36429 | B1/M2/A1/V0 | 21 |
| 93 | 77 | 2026-07-21 08:00 | 4035.76000 | 4027.56071 | 4052.15857 | 16.39857 | B1/M2/A2/V1 | 21 |
| 70 | 78 | 2026-07-21 08:45 | 4047.51000 | 4038.52571 | 4065.47857 | 17.96857 | B1/M2/A2/V0 | 22 |
| 75 | 79 | 2026-07-21 09:00 | 4042.01000 | 4033.11071 | 4059.80857 | 17.79857 | B2/M2/A2/V0 | 22 |
| 86 | 80 | 2026-07-21 09:15 | 4046.96000 | 4038.42429 | 4064.03143 | 17.07143 | B2/M2/A2/V0 | 22 |
| 105 | 81 | 2026-07-21 10:00 | 4047.19000 | 4039.66857 | 4062.23286 | 15.04286 | B2/M1/A1/V0 | 23 |
| 111 | 82 | 2026-07-21 10:15 | 4049.69000 | 4042.54786 | 4063.97429 | 14.28429 | B1/M1/A1/V0 | 23 |
| 117 | 83 | 2026-07-21 10:30 | 4051.61000 | 4044.63571 | 4065.55857 | 13.94857 | B1/M1/A1/V0 | 23 |
| 114 | 84 | 2026-07-21 10:45 | 4054.46000 | 4047.38071 | 4068.61857 | 14.15857 | B1/M1/A1/V0 | 23 |
| 102 | 85 | 2026-07-21 11:00 | 4066.03000 | 4058.40429 | 4081.28143 | 15.25143 | B2/M2/A1/V1 | 23 |
| 104 | 86 | 2026-07-21 11:15 | 4061.62000 | 4054.08500 | 4076.69000 | 15.07000 | B1/M2/A1/V0 | 23 |
| 112 | 87 | 2026-07-21 11:30 | 4071.47000 | 4064.35357 | 4085.70286 | 14.23286 | B2/M2/A1/V1 | 23 |
| 107 | 88 | 2026-07-21 12:00 | 4077.27000 | 4069.93714 | 4091.93571 | 14.66571 | B1/M2/A1/V1 | 24 |
| 119 | 89 | 2026-07-21 12:30 | 4072.22000 | 4065.40571 | 4085.84857 | 13.62857 | B2/M2/A1/V0 | 25 |
| 120 | 90 | 2026-07-21 12:45 | 4069.67000 | 4062.88571 | 4083.23857 | 13.56857 | B1/M1/A1/V0 | 25 |
| 90 | 96 | 2026-07-21 21:45 | 4075.74000 | 4067.44000 | 4092.34000 | 16.60000 | B1/M1/A2/V0 | 26 |
| 94 | 97 | 2026-07-21 22:00 | 4072.08000 | 4063.88643 | 4088.46714 | 16.38714 | B2/M1/A2/V0 | 26 |
| 126 | 98 | 2026-07-21 22:45 | 4072.28000 | 4065.71500 | 4085.41000 | 13.13000 | B1/M1/A1/V0 | 27 |
| 82 | 99 | 2026-07-22 09:15 | 4130.96000 | 4122.32571 | 4148.22857 | 17.26857 | B1/M1/A2/V0 | 28 |
| 96 | 100 | 2026-07-22 09:30 | 4127.02000 | 4118.94000 | 4143.18000 | 16.16000 | B2/M1/A2/V0 | 28 |
| 42 | 108 | 2026-07-22 21:00 | 4160.01000 | 4149.24071 | 4181.54857 | 21.53857 | B1/M1/A2/V0 | 29 |
| 46 | 109 | 2026-07-22 21:30 | 4154.55000 | 4144.07643 | 4175.49714 | 20.94714 | B2/M1/A2/V0 | 30 |
| 56 | 110 | 2026-07-22 21:45 | 4149.24000 | 4139.67786 | 4168.36429 | 19.12429 | B1/M1/A2/V0 | 30 |
| 116 | 126 | 2026-07-24 14:15 | 4057.57000 | 4050.49357 | 4071.72286 | 14.15286 | B1/M1/A1/V0 | 31 |
| 115 | 127 | 2026-07-24 14:30 | 4054.18000 | 4047.10286 | 4068.33429 | 14.15429 | B1/M1/A1/V0 | 31 |
| 125 | 128 | 2026-07-24 15:00 | 4055.68000 | 4049.09786 | 4068.84429 | 13.16429 | B1/M1/A1/V0 | 32 |
| 133 | 129 | 2026-07-24 15:15 | 4059.88000 | 4053.61071 | 4072.41857 | 12.53857 | B2/M2/A1/V0 | 32 |
| 134 | 130 | 2026-07-24 15:30 | 4058.24000 | 4051.98500 | 4070.75000 | 12.51000 | B1/M1/A1/V0 | 32 |
| 135 | 131 | 2026-07-24 15:45 | 4062.01000 | 4055.82786 | 4074.37429 | 12.36429 | B1/M2/A1/V0 | 32 |
| 53 | 132 | 2026-07-24 22:00 | 4067.75000 | 4058.07500 | 4087.10000 | 19.35000 | B2/M2/A2/V0 | 33 |
| 100 | 134 | 2026-07-27 04:00 | 4091.24000 | 4083.45714 | 4106.80571 | 15.56571 | B1/M2/A2/V0 | 34 |
| 103 | 135 | 2026-07-27 04:30 | 4084.87000 | 4077.25500 | 4100.10000 | 15.23000 | B2/M2/A2/V0 | 35 |
| 39 | 136 | 2026-07-27 06:00 | 4099.86000 | 4088.95714 | 4121.66571 | 21.80571 | B1/M1/A2/V1 | 36 |
| 34 | 137 | 2026-07-27 06:30 | 4107.18000 | 4095.19786 | 4131.14429 | 23.96429 | B1/M1/A2/V1 | 37 |
| 26 | 138 | 2026-07-27 06:45 | 4099.97000 | 4087.41000 | 4125.09000 | 25.12000 | B1/M2/A2/V1 | 37 |
| 136 | 143 | 2026-07-28 01:15 | 4083.47000 | 4077.53000 | 4095.35000 | 11.88000 | B1/M2/A1/V0 | 38 |
| 30 | 153 | 2026-07-29 23:30 | 4081.13000 | 4068.92857 | 4105.53286 | 24.40286 | B2/M2/A2/V1 | 39 |
| 24 | 154 | 2026-07-29 23:45 | 4067.74000 | 4054.64214 | 4093.93571 | 26.19571 | B1/M2/A2/V1 | 39 |
| 11 | 155 | 2026-07-30 00:00 | 4083.45000 | 4068.33143 | 4113.68714 | 30.23714 | B1/M2/A2/V1 | 39 |
| 6 | 156 | 2026-07-30 00:15 | 4106.76000 | 4090.19429 | 4139.89143 | 33.13143 | B2/M2/A2/V1 | 39 |
| 3 | 157 | 2026-07-30 00:45 | 4084.01000 | 4064.71857 | 4122.59286 | 38.58286 | B1/M2/A2/V1 | 40 |
| 2 | 158 | 2026-07-30 01:00 | 4069.34000 | 4048.97143 | 4110.07714 | 40.73714 | B1/M2/A2/V1 | 40 |
| 1 | 159 | 2026-07-30 01:15 | 4044.73000 | 4023.08571 | 4088.01857 | 43.28857 | B2/M2/A2/V0 | 40 |
| 5 | 160 | 2026-07-30 04:15 | 4088.57000 | 4070.59857 | 4124.51286 | 35.94286 | B1/M1/A2/V0 | 41 |
| 47 | 166 | 2026-07-30 14:30 | 4065.97000 | 4055.51429 | 4086.88143 | 20.91143 | B1/M1/A2/V0 | 42 |
| 41 | 167 | 2026-07-30 15:30 | 4068.37000 | 4057.55143 | 4090.00714 | 21.63714 | B1/M1/A2/V0 | 43 |
| 37 | 168 | 2026-07-30 15:45 | 4076.46000 | 4065.37429 | 4098.63143 | 22.17143 | B2/M2/A2/V0 | 43 |
| 43 | 169 | 2026-07-30 16:00 | 4081.24000 | 4070.51429 | 4102.69143 | 21.45143 | B1/M1/A2/V0 | 43 |
| 45 | 170 | 2026-07-30 16:15 | 4078.13000 | 4067.63714 | 4099.11571 | 20.98571 | B1/M1/A2/V0 | 43 |
| 55 | 171 | 2026-07-30 19:00 | 4088.97000 | 4079.37000 | 4108.17000 | 19.20000 | B1/M2/A2/V1 | 44 |
| 40 | 172 | 2026-07-30 19:15 | 4112.52000 | 4101.68429 | 4134.19143 | 21.67143 | B2/M2/A2/V1 | 44 |
| 31 | 173 | 2026-07-30 19:30 | 4098.22000 | 4086.02500 | 4122.61000 | 24.39000 | B1/M2/A2/V1 | 44 |
| 21 | 174 | 2026-07-30 20:00 | 4110.82000 | 4097.24643 | 4137.96714 | 27.14714 | B2/M2/A2/V0 | 45 |
| 17 | 175 | 2026-07-30 20:15 | 4100.11000 | 4085.74429 | 4128.84143 | 28.73143 | B1/M2/A2/V0 | 45 |
| 8 | 176 | 2026-07-30 20:30 | 4085.58000 | 4070.22000 | 4116.30000 | 30.72000 | B2/M2/A2/V0 | 45 |
| 91 | 182 | 2026-08-03 05:00 | 4069.59000 | 4061.33143 | 4086.10714 | 16.51714 | B1/M1/A1/V0 | 46 |
| 88 | 183 | 2026-08-03 05:15 | 4075.04000 | 4066.55214 | 4092.01571 | 16.97571 | B2/M2/A1/V1 | 46 |
| 66 | 184 | 2026-08-03 05:45 | 4064.28000 | 4055.12071 | 4082.59857 | 18.31857 | B1/M2/A1/V1 | 47 |
| 124 | 186 | 2026-08-03 10:00 | 4070.58000 | 4063.95714 | 4083.82571 | 13.24571 | B2/M1/A1/V0 | 48 |
| 123 | 187 | 2026-08-03 10:15 | 4063.93000 | 4057.29286 | 4077.20429 | 13.27429 | B2/M2/A1/V0 | 48 |
| 27 | 192 | 2026-08-04 19:30 | 4090.17000 | 4077.70071 | 4115.10857 | 24.93857 | B2/M1/A2/V0 | 49 |
| 25 | 193 | 2026-08-04 19:45 | 4083.89000 | 4071.19786 | 4109.27429 | 25.38429 | B1/M1/A2/V0 | 49 |
| 23 | 194 | 2026-08-04 20:15 | 4083.65000 | 4070.40429 | 4110.14143 | 26.49143 | B1/M1/A2/V0 | 50 |
| 28 | 195 | 2026-08-04 20:45 | 4078.52000 | 4066.11786 | 4103.32429 | 24.80429 | B1/M1/A2/V0 | 51 |
| 32 | 196 | 2026-08-04 21:00 | 4084.10000 | 4072.01286 | 4108.27428 | 24.17428 | B1/M1/A2/V0 | 51 |
| 35 | 197 | 2026-08-04 21:15 | 4087.37000 | 4075.51429 | 4111.08143 | 23.71143 | B1/M1/A2/V0 | 51 |
| 83 | 198 | 2026-08-04 22:15 | 4093.40000 | 4084.78143 | 4110.63714 | 17.23714 | B2/M1/A2/V0 | 52 |
| 87 | 199 | 2026-08-04 22:30 | 4100.06000 | 4091.56786 | 4117.04429 | 16.98429 | B1/M2/A2/V0 | 52 |
| 95 | 200 | 2026-08-04 22:45 | 4094.78000 | 4086.68143 | 4110.97714 | 16.19714 | B2/M2/A2/V0 | 52 |
| 118 | 201 | 2026-08-05 07:00 | 4093.08000 | 4086.19000 | 4106.86000 | 13.78000 | B1/M2/A1/V1 | 53 |
| 108 | 202 | 2026-08-05 07:15 | 4101.43000 | 4094.14214 | 4116.00571 | 14.57571 | B2/M2/A2/V0 | 53 |
| 74 | 203 | 2026-08-05 08:00 | 4128.24000 | 4119.33071 | 4146.05857 | 17.81857 | B2/M2/A2/V1 | 54 |
| 60 | 204 | 2026-08-05 08:30 | 4135.84000 | 4126.47929 | 4154.56143 | 18.72143 | B2/M2/A2/V1 | 55 |
| 57 | 205 | 2026-08-05 08:45 | 4130.47000 | 4120.94286 | 4149.52428 | 19.05428 | B2/M1/A2/V0 | 55 |
| 51 | 206 | 2026-08-05 09:30 | 4138.60000 | 4128.85714 | 4158.08571 | 19.48571 | B2/M2/A2/V0 | 56 |
| 62 | 207 | 2026-08-05 10:00 | 4134.60000 | 4125.29786 | 4153.20429 | 18.60429 | B2/M1/A2/V0 | 57 |
| 92 | 208 | 2026-08-05 10:45 | 4139.65000 | 4131.42571 | 4156.09857 | 16.44857 | B1/M1/A2/V0 | 58 |
| 65 | 209 | 2026-08-05 11:00 | 4157.49000 | 4148.30571 | 4175.85857 | 18.36857 | B2/M2/A2/V1 | 58 |
| 89 | 210 | 2026-08-05 11:30 | 4173.27000 | 4164.81000 | 4190.19000 | 16.92000 | B2/M2/A2/V1 | 59 |
| 85 | 211 | 2026-08-05 11:45 | 4168.79000 | 4160.21571 | 4185.93857 | 17.14857 | B1/M1/A2/V0 | 59 |
| 79 | 212 | 2026-08-05 12:00 | 4175.76000 | 4167.04071 | 4193.19857 | 17.43857 | B1/M2/A2/V0 | 59 |
| 59 | 213 | 2026-08-05 12:30 | 4166.36000 | 4156.96857 | 4185.14286 | 18.78286 | B2/M2/A2/V0 | 60 |
| 68 | 214 | 2026-08-05 13:00 | 4166.69000 | 4157.66714 | 4184.73571 | 18.04571 | B1/M1/A2/V0 | 61 |
| 38 | 215 | 2026-08-05 18:45 | 4197.08000 | 4186.04786 | 4219.14428 | 22.06428 | B2/M2/A2/V0 | 62 |
| 33 | 216 | 2026-08-05 19:15 | 4206.17000 | 4194.18500 | 4230.14000 | 23.97000 | B1/M2/A2/V1 | 63 |
| 19 | 217 | 2026-08-05 19:30 | 4229.58000 | 4215.64429 | 4257.45143 | 27.87143 | B2/M2/A2/V1 | 63 |
| 16 | 218 | 2026-08-05 19:45 | 4236.95000 | 4222.55429 | 4265.74143 | 28.79143 | B1/M1/A2/V1 | 63 |
| 14 | 219 | 2026-08-05 20:00 | 4243.26000 | 4228.55143 | 4272.67714 | 29.41714 | B1/M1/A2/V1 | 63 |
| 10 | 220 | 2026-08-05 20:30 | 4258.03000 | 4242.82643 | 4288.43714 | 30.40714 | B2/M2/A2/V1 | 64 |
| 7 | 221 | 2026-08-05 21:15 | 4232.83000 | 4216.96286 | 4264.56429 | 31.73429 | B2/M2/A2/V0 | 65 |
| 9 | 222 | 2026-08-05 21:45 | 4241.44000 | 4226.15500 | 4272.01000 | 30.57000 | B2/M1/A2/V0 | 66 |
| 113 | 223 | 2026-08-06 05:30 | 4270.80000 | 4263.70929 | 4284.98143 | 14.18143 | B1/M2/A1/V1 | 67 |
| 84 | 224 | 2026-08-06 06:00 | 4286.50000 | 4277.91286 | 4303.67428 | 17.17428 | B2/M2/A1/V1 | 68 |
| 63 | 225 | 2026-08-06 06:15 | 4294.75000 | 4285.44929 | 4313.35143 | 18.60143 | B1/M2/A2/V1 | 68 |
| 44 | 226 | 2026-08-06 06:30 | 4284.78000 | 4274.18714 | 4305.96571 | 21.18571 | B1/M2/A2/V1 | 68 |
| 36 | 227 | 2026-08-06 06:45 | 4276.14000 | 4264.75143 | 4298.91714 | 22.77714 | B1/M2/A2/V1 | 68 |
| 29 | 228 | 2026-08-06 07:00 | 4287.78000 | 4275.48643 | 4312.36714 | 24.58714 | B1/M2/A2/V1 | 68 |
| 15 | 229 | 2026-08-06 07:30 | 4295.19000 | 4280.73000 | 4324.11000 | 28.92000 | B1/M1/A2/V0 | 69 |
| 12 | 230 | 2026-08-06 08:00 | 4285.74000 | 4270.72857 | 4315.76286 | 30.02286 | B1/M1/A2/V0 | 70 |
| 98 | 236 | 2026-08-06 15:30 | 4269.57000 | 4261.59143 | 4285.52714 | 15.95714 | B1/M1/A1/V0 | 71 |
| 22 | 238 | 2026-08-06 20:30 | 4263.79000 | 4250.21714 | 4290.93571 | 27.14571 | B2/M2/A2/V0 | 72 |

## Next research decisions

1. **Preserve baseline.** Keep this repeated-state S15 implementation as the control; do not silently turn persistent states into events.
2. **Define a candidate episode separately.** Agree whether a new entry opportunity means a new causal swing confirmation, a false→true transition of the complete BUY gate, or another explicit re-arm rule. Specify source identity, availability, invalidation and re-entry policy. A repeated band signature is insufficient identity.
3. **Separate descriptive cohorts from edge tests.** Compare current repeated bars, first qualified bar of a declared episode, and a deliberately specified confirmation sequence. Use all eligible observations and non-trigger controls, not only these selected BUYs. Log gate transitions, source swing IDs/times, band history/reset reasons and downstream admission so repetition can be attributed.
4. **Add outcome measurement under a declared contract.** Existing historical prices are available locally, but no outcome walk was run here. Before comparing profitability, fix entry timing (next executable quote/bar after availability), bid/ask basis, spread/slippage/fees, stop/target gap fills, same-bar double-hit ordering, timeout and overlapping-position policy. Report unresolved/censored paths and do chronological evaluation. Do not assume entry at the bar open merely because that labels the signal row.
5. **Evaluate contribution before changing policy.** Test removing the duplicate MACD sign condition as a controlled candidate with schema-consistency checks; test genuinely different filters only with a stated hypothesis. Do not interpret shared FM reuse as proof of repeated independent confirmation. Changing band minima, weights, thresholds or de-duplication is a separate policy change.

No winner, win rate, expected profit, net P&L, independent-setup count or live/replay parity is established here. Economic measurement contract: **UNKNOWN / not instantiated for this descriptive analysis**. Review disposition: **TEST / CONTRACT GAP** for profit attribution and setup sequencing; verified signal geometry and repeat counts are delivered.

## Evidence and validation

- [Original signal workbook](../artifacts/2026-10-28_s15-actionable-signals.xlsx), [original signal HTML](../artifacts/2026-10-28_s15-actionable-signals.html), [original extraction JSON](s15-signal-extraction-2026-10-28.json).
- [New machine evidence](s15-buy-fm-sequencing-2026-10-28.json): all S15 observations, ranked BUY rows, run definitions, funnel, signatures and source hashes.
- Canonical authorities: [market ontology](../../configs/formulas/market_ontology.yaml), [pipeline](../../src/features/feature_pipeline.py), [swing state implementation](../../src/features/structure_sequence.py), [active config](../../configs/production/v2_htfcrt_2026_08.json).
- Source/config/corpus hashes checked against the earlier reconstruction before replay; after-replay drift = none. Aggregate fingerprint `2648f43ac9609f7a86f376aefaf2c8569a5a438d8036575634f92b4dbc5fdbe4` matches the original. The original audit did not store per-strategy geometry or feature rows; this remains a matched reconstruction, not recovery of archived original feature rows.
- Required documentation baseline: **16 passed, 1 failed** (pre-existing citation drift in active-models, entry/exit map and scoring-engines docs). Construction completion is recorded separately; shared checkout runtime/config changes prevent a global documentation-only completion claim. Scoped artifact checks do not certify the repository globally.
- Artifact validation: all 240 workbook price triples and UTC/IST labels checked directly against extraction JSON; ranking, run totals, signature totals and links verified. Report JavaScript executed in a local non-browser test context: 136 initial rows, reward sorting, signature/run filters, date search and empty results passed. Browser visual preview was **NOT RUN**: the browser tool rejected the local `file:` URL protocol; no alternate browser route was attempted.

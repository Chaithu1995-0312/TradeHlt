# S15 BUY — the FM chain written as OHLC equations — 2026-10-28

Continues [S15 BUY targets and repeated FM sequences](s15-buy-fm-sequencing-2026-10-28.md) (same
corpus, same 2,038 evaluations, same 136 BUYs). That note listed which FMs repeat. This one writes
each S15 input as an equation in Open / High / Low / Close, checks every equation against the logged
values, and measures which conditions actually decide a BUY.

Scope: XAUUSD M15, `data/XAUUSD_mt5_1month.csv` (2,116 bars, `sha256:478b0751…`, admitted
identity-only, the backtest level), active config `v2_htfcrt_2026_08`
(`normalization_basis=atr_absolute`). Descriptive only. No outcome walk, no profit claim, no code or
config change.

## 1. Every S15 input reduces to four OHLC objects

Write ΔCₜ = Cₜ − Cₜ₋₁ (one-bar close change).

| Object | Equation | FMs built on it |
|---|---|---|
| **Range** | TRₜ = max(Hₜ−Lₜ, \|Hₜ−Cₜ₋₁\|, \|Lₜ−Cₜ₋₁\|) ; Aₜ = (1/14)·Σ₀¹³ TRₜ₋ₖ | FM-040 TR, FM-074 A (price ATR), FM-041 atr = A/C, FM-072 atr band |
| **Close-change kernels** | Fₜ = Σₖ h(k)·ΔCₜ₋ₖ (a weighted sum of past close changes) | FM-030 ema_spread, FM-031 momentum_score, FM-047/048/049 MACD |
| **Body** | Bₜ = \|Cₜ−Oₜ\| / (Hₜ−Lₜ) | FM-010 body_ratio, FM-071 body band |
| **Swing order statistics** | swing low at t−2 when Lₜ₋₂ = min(Lₜ₋₄…Lₜ) (published 2 bars late); HL = last swing low > previous swing low | FM-046, FM-121 higher_low, FM-122 lower_high, FM-123 sideways |

Open is used once (body). High and Low are used by range, body and swings. Close is in everything.

## 2. The kernel equations (the main join)

An EMA's gap to price is a sum of past changes: Cₜ − EMAₙ(C)ₜ = Σₖ (1−α)ᵏ⁺¹·ΔCₜ₋ₖ, with α = 2/(n+1).
Subtracting two of these gives every trend input S15 reads:

| Input | Kernel h(k) on ΔCₜ₋ₖ | Σh | Shape |
|---|---|---|---|
| EMA9 − EMA21 (sign of ema_spread) | h_D(k) = (20/22)ᵏ⁺¹ − (8/10)ᵏ⁺¹ | (21−9)/2 = **6** | all weights positive, peak at lag 6 |
| MACD line = EMA12 − EMA26 | h_M(k) = (25/27)ᵏ⁺¹ − (11/13)ᵏ⁺¹ | (26−12)/2 = **7** | all positive, peak at lag 8 |
| MACD hist = M − EMA9(M) | h_H(k) = response of H to one unit ΔC k bars ago | **0** | positive for lags 0–13, negative from lag 14 |
| momentum_score | h(0) = 1, else 0, divided by A | 1 | the current bar only |

Then ema_spread = (EMA9−EMA21)/A and momentum_score = ΔCₜ/A. Because A > 0, **the ATR divides out of
every sign test**: S15's trend conditions are signs of plain close-change kernels.

Reading the shapes:
- h_D and h_M are near copies (cosine similarity **0.980**). Both say "recent closes have risen on a
  weighted average".
- h_H sums to zero. A steady climb at constant speed gives H → 0. H > 0 means the last ~13 bars rose
  faster than the 14+ bars before them: **acceleration**, a different question from trend.
- macd_line > macd_signal is the same inequality as H > 0, by definition (FM-049 = FM-047 − FM-048).

### Verified

| Check | Result |
|---|---|
| Each FM rebuilt from OHLC vs logged value, 2,038 bars | atr, momentum, MACD line/signal/hist, body: max relative error ≤ 1.1e-7 (float32 storage). ema_spread: max 1.2% at a near-zero value (−0.0011), 0 sign disagreements (the float32 EMA cancellation already recorded in F-053) |
| Kernel sums Σh reproduce EMA9−EMA21, MACD line, MACD hist | max abs error ≤ 5.3e-12, sign agreement 100% |
| line > signal vs hist > 0 | 0 disagreements |
| Stop = A, target = 2A, entry = close, all 136 BUYs | max error 1.4e-6 (target), 0.0 (entry) |

## 3. The whole BUY gate as one OHLC expression

With the active config (all three band minima = 1, min_confidence = base_confidence = 0.55, so the
confidence test always passes):

```
BUYₜ = 1[ HLₜ = 1 ] · 1[ sidewaysₜ = 0 ] · 1[ Vₜ > 0 ]
     · 1[ Bₜ in the medium band or above ]                 # |C−O| vs (H−L), ontology edge 0.33
     · 1[ rank₂₀₀( |ΔCₜ| / Aₜ ) in the middle third or above ]
     · 1[ rank₂₀₀( Aₜ / Cₜ ) in the middle third or above ]
     · 1[ Σ h_D(k)·ΔCₜ₋ₖ > 0 ]                            # trend
     · 1[ Σ h_H(k)·ΔCₜ₋ₖ > 0 ]                            # acceleration (written twice in code)

Entry = Cₜ,  SL = Cₜ − Aₜ,  TP = Cₜ + 2·Aₜ
```

The band terms use the direction-free |ΔC| and B. That is why 56 of the 136 BUYs have a falling
current close: no term reads the sign of ΔCₜ alone.

## 4. Which repeated pieces are real repetition

| Repeat | What the equations show | Measured on the 2,038 bars |
|---|---|---|
| line > signal and hist > 0 | Same inequality | 0 disagreements |
| ema_spread vs MACD line | Near-same kernel, but S15 tests line vs signal, not line > 0, so this pair is not double-counted | corr 0.972, signs agree 92.8% |
| ema_spread vs MACD hist | Different kernels (trend vs acceleration) | corr 0.417, signs agree 62.3% |
| ema_spread vs momentum_score | Lag-0 weight is only 1.8% of h_D | signs agree 51.5% (coin-flip) |
| A in four places | One object: the band ranks it, the levels scale by it, the two normalised features divide by it (and lose it again in the sign tests) | — |
| HL = 1 with sideways = 0 | With HL = 1, LH must be 0 for sideways to be 0 once both swing pairs exist | HL=1 ∧ S=0 on 593 bars, LH=1 on 0 of them |

### Which condition decides a BUY

228 bars passed history, all three bands, sideways = 0, volume > 0 and HL = 1. Of those:

| Condition | Bars passing |
|---|---|
| trend > 0 (h_D) | 187 |
| acceleration > 0 (h_H) | 155 |
| both | **136** = every BUY |

Acceleration removes 51 of the 187 trend-positive bars; trend removes 19 of the 155
acceleration-positive bars. The two tests overlap but each still binds. The duplicate MACD inequality
binds never.

## 5. The pasted "biggest profit" list is an ATR list

Target distance = TP − Entry = 2·Aₜ = (1/7)·Σ of the last 14 true ranges. Spearman correlation between
target distance and A over all 136 BUYs: **1.000**. So ranking by "potential profit" ranks by recent
range width.

#157, #158 and #159 (the top three) are adjacent bars and all include the same single true range of
**43.45** at 2026-07-29 18:00 UTC (23:30 IST); that one bar is 14–16% of each window's sum. #27's
window includes a 73.48 bar at 2026-07-14 12:30 UTC that is 28% of its sum.

With fixed-risk sizing (lots = risk money / A), every BUY that reaches TP pays the same 2× the risk
money, before lot rounding. The money difference between a wide and a narrow setup is cost per R:
cost_R = cost_price / A (the F-087 relation), which is smaller when A is larger. Whether these BUYs reached
TP: see section 7.

## 6. Designing a new equation from these parts — discussion

Every S15 input is a function of O, H, L, C (plus tick volume for eligibility). A new equation can
only re-weight these same four objects; it cannot add information the bars do not hold. What the
equations do allow:

1. **Remove the duplicate.** Keep one of line > signal / hist > 0. Same decisions, by algebra.
2. **One continuous score instead of an AND of signs.** For example
   z = (a·Σh_D·ΔC + b·Σh_H·ΔC) / A. This turns two yes/no tests into one dial, but a and b are new
   policy weights with no measured value yet.
3. **Ask the direction question directly.** If "BUY" should mean "the current bar is also rising",
   add ΔCₜ > 0. Today the bands use |ΔC| and 56/136 BUYs fail that test. This is a design choice, not
   a defect.
4. **Do not add EMA vs MACD line both as > 0 tests.** Their kernels are 98% the same, so the second
   adds almost nothing.

Any of these changes S15's behaviour. Each is a separate authorised turn with an outcome contract
(entry timing, costs, same-bar ordering, controls), per CLAUDE.md §6.5. Nothing is changed here.

## 7. Outcomes under `multi_tp_walk` (added same day)

All 240 replay signals walked through `research.oracle.multi_tp_walk` (SEM-017, the production
trade object, F-088). Entry = signal-bar close, walk starts on the next bar.

- **Exit object (user choice): production split.** TP1 = entry + 1R (half closed), stop trails
  half-way to TP1, runner to TP2 = entry + 2R (active config: `tp1_atr_multiplier` 1.0,
  `tp2_atr_multiplier` 2.0, `partial_tp_fraction` 0.5). With S15's stop at 1×ATR, 1R = ATR.
  Comparison object: S15 as written (one 2R target, no partial, no trail).
- **Two fill arms**, as in `research.state_entry.walk`: **close_only** (primary; stops and targets
  fire only on a bar close, stop fills at that close) and **sl_first** (real high/low, stop checked
  first on a bar touching both).
- **Cost:** `xau_measured_cost_model()` (F-082), about 0.035R per trade at these stop widths.
- **Repeats (user choice): both.** All signals with a run-clustered bootstrap CI, and the first
  signal of each run.
- **Control:** every one of the 2,038 evaluated bars entered in the same direction with the same
  ATR geometry.

Net R per trade, horizon 40 bars (10 hours), 95% CI:

| Set | n | close_only (primary) | sl_first (reference) |
|---|---|---|---|
| BUY, all | 135 | **−0.240** [−0.535, +0.051] | +0.045 [−0.194, +0.280] |
| BUY, first of run | 71 | −0.258 [−0.558, +0.046] | +0.069 [−0.171, +0.326] |
| BUY with ΔC > 0 (design option 3) | 80 | −0.181 [−0.545, +0.179] | +0.139 [−0.169, +0.441] |
| Every bar long (control) | 1,998 | −0.323 [−0.383, −0.262] | −0.058 [−0.104, −0.013] |
| SELL, all | 101 | **−0.540** [−0.821, −0.236] | −0.159 [−0.373, +0.056] |
| SELL, first of run | 46 | −0.453 [−0.848, −0.064] | −0.064 [−0.341, +0.216] |
| Every bar short (control) | 1,998 | −0.327 [−0.395, −0.259] | −0.051 [−0.096, −0.005] |

S15 as written (single 2R target), same horizon: BUY all −0.125 / +0.069, BUY first of run
+0.015 / +0.176, SELL all −0.580 / −0.283 (close_only / sl_first). Horizons 16 and 96 bars give
the same ordering (JSON).

What this says:

1. **No BUY set has a CI that clears zero** on either arm. BUY sits about +0.08R above the
   every-bar-long control on the primary arm, well inside the noise.
2. **SELL is negative**, and worse than its own control on the primary arm (CI below zero).
3. **The fill assumption moves results more than the signal does.** close_only vs sl_first shifts
   every set by 0.27–0.39R; the BUY-vs-control gap is about 0.08–0.10R. Same pattern as F-087.
4. **Repeats do not change the answer** for the production split (all vs first-of-run within
   0.03R). On the single-2R object first-of-run looks better, but its CI is about ±0.38R.
5. **Design option 3 (require ΔC > 0)** has a better point estimate on both arms, n = 80, CIs
   overlapping the current BUYs almost completely. Not evidence for adopting it.
6. Costs are small here (≈0.035R) because the stops are wide; they are not what drives these numbers.

Scope: one month (2026-07-07 → 08-06), one instrument, 135 BUYs in 72 runs. Under-powered for any
claim. In-sample, no separate holdout, no measurement contract sealed, no G001. No finding is
registered from this.

## 8. Full corpus: two years of S15 signals (added same day)

**Replay.** S15 replayed directly over `data/mt5/XAUUSD_M15.csv` (dataset
`XAUUSD_MT5_PHASE1_20260521`, 47,275 bars, 2024-05-21 → 2026-05-21): FeaturePipeline over the
admitted corpus, then `S15StructureMomentum.compute` on every feature row in order, with the same
inputs `backtest_v2._strategy_inputs` gives S15. No backtest was run, so no run logs. Parity first:
on the one-month file this direct replay reproduces all 240 recorded signals with identical
timestamps, directions and levels (max difference 0.0). Full corpus: **2,840 BUY, 2,708 SELL**,
41,649 NO_TRADE.

**Holdout fixed before results:** first 70% of the time span in-sample (to 2025-10-14 21:07 UTC),
last 30% holdout. Same walk as section 7 (production split, close_only primary, sl_first
reference, F-082 cost, run-clustered CIs). Control = every bar from row 300, same direction.
The July–August 2026 month of section 7 lies after this corpus ends, so it is a third,
later period.

Net R per trade, 40-bar horizon:

| Set | In-sample n | close_only | sl_first | Holdout n | close_only | sl_first |
|---|---|---|---|---|---|---|
| BUY, all | 2,138 | −0.260 [−0.342, −0.178] | −0.074 [−0.126, −0.022] | 693 | −0.145 [−0.291, −0.005] | +0.004 [−0.093, +0.105] |
| BUY, first of run | 1,081 | −0.221 [−0.304, −0.137] | −0.064 | 363 | −0.160 [−0.303, −0.020] | +0.035 [−0.074, +0.143] |
| BUY with ΔC > 0 | 1,244 | −0.298 [−0.388, −0.207] | −0.099 | 400 | −0.161 [−0.329, −0.001] | +0.006 |
| Every bar long | 32,866 | **−0.213** | −0.055 | 14,069 | **−0.224** | −0.040 |
| SELL, all | 1,839 | −0.400 [−0.480, −0.319] | −0.161 | 868 | −0.252 [−0.369, −0.138] | −0.019 [−0.105, +0.066] |
| Every bar short | 32,866 | **−0.423** | −0.166 | 14,069 | **−0.264** | −0.042 |

What two years say:

1. **Every S15 set loses on the main fill rule, in both periods.** No close_only CI clears zero;
   most sit entirely below it.
2. **S15 does not pick better bars than blind entry, consistently.** BUY minus every-bar-long is
   −0.05R in-sample, +0.08R in the holdout, +0.08R in the July–August month. The sign flips, and
   each gap is inside the noise. SELL tracks its control (−0.40 vs −0.42; −0.25 vs −0.26).
3. **On the optimistic sl_first rule the holdout is about zero** (BUY +0.004, SELL −0.019), while
   blind entry is −0.04. In-sample it is negative. Not a stable positive anywhere.
4. **Design option 3 (require ΔC > 0) is worse in-sample** (−0.298 vs −0.260) and the same in the
   holdout. It is not supported.
5. **First-of-run is a little better in-sample** (−0.221 vs −0.260) and the same in the holdout.
   Repeats are not what makes S15 lose.
6. **Costs were larger in 2024–25** (≈0.083R vs ≈0.031R in the holdout) because gold's price and
   ATR were lower, so stops were tighter relative to fixed dollar costs. Gross R is still negative
   on close_only in both periods.
7. Horizons 16 and 96 bars give the same picture (JSON).

Reading: across two years and a later month, S15 signals on XAUUSD M15 under the production exit
object show no edge, and no consistent advantage over entering on every bar. This is an
exploratory measurement without a sealed measurement contract (mt00/mt01 not run); it is not
registered as a finding. Working tree had uncommitted `src/` changes from other sessions; the
month parity (240/240 exact) shows S15's behaviour on that file is unchanged from the recorded run.

## 9. Linking the gate equation to `forward_walk` (added same day)

Section 3 ends with S15's levels: Entry = Cₜ, SL = Cₜ − Aₜ, TP = Cₜ + 2Aₜ. These are exactly
`forward_walk`'s geometry ([forward_walk.py](../../src/research/measurement/forward_walk.py)) with
`entry = Cₜ`, `atr = Aₜ`, `sl_atr_mult = 1`, `tp_atr_mult = 2`. So the outcome is also an equation in
OHLC, over the N = 40 bars after the signal bar t.

**The walk as an equation (long; short mirrors H↔L and signs):**

```
SL = Cₜ − Aₜ          TP = Cₜ + 2·Aₜ                     k = 1 … N  (bars after t)

τ_S = min{ k : L(t+k) ≤ SL }      first bar that reaches the stop   (∞ if none)
τ_T = min{ k : H(t+k) ≥ TP }      first bar that reaches the target (∞ if none)

R = −1                       if τ_S ≤ τ_T and τ_S ≤ N     # same bar touches both → stop
R = +2                       if τ_T < τ_S
R = (C(t+N) − Cₜ) / Aₜ       if neither                    # timeout, marked to last close
```

Two switches change one line each:
- **Gap fill** (`AdverseFill(model_gaps=True)`): the stop line becomes
  R = (min(O(t+τ_S), SL) − Cₜ) / Aₜ — a bar that opens past the stop fills at its open.
- **Close trigger** (`exit_model="close_only"`): L and H are replaced by C in τ_S and τ_T. The fill
  stays at the level (−1 or +2). This is **not** the close-only rule of sections 7–8, which filled
  at the close; here a close far past the stop still books −1, so it is the optimistic bound.

**Joined to the gate:** every S15 trade is

```
Rₜ = BUYₜ( O,H,L,C up to t ) · W( O,H,L,C over t+1 … t+N ; Cₜ, Aₜ )
```

and its average splits into three counts:

```
E[R | BUY] = 2·P(target first) − 1·P(stop first) + P(timeout)·E[timeout R]
```

With timeouts rare (1–3%), the trade breaks even gross when the target comes first in about
**1 of 3** trades. Everything else in this note is a question about that one probability. Since
the gate ignores Aₜ (section 2) and the walk measures in Aₜ, the whole chain depends only on the
shape of the price path, not on gold's price level.

**Verified:** the equation was computed with numpy on every full-corpus signal and every control
bar, and compared with `forward_walk` called one trade at a time.

| Set | n | Max difference, wick / gap / close |
|---|---|---|
| BUY | 2,831 | 0.00005 / 0.00005 / 0.00005 |
| SELL | 2,707 | 0.00005 / 0.00005 / 0.00005 |
| Every bar long / short | 46,935 each | 0.00005 / 0.00005 / 0.00005 |

0.00005 is `forward_walk` rounding R to 4 decimals. A first version of the equation divided by Aₜ
before comparing and missed 3 of 93,870 control bars whose low, high or close sat exactly on a
level to the cent. The equation now compares prices, as the kernel does.

**The three counts on the full corpus** (gross R, no cost; wick rule, SL first; 40 bars; same
split as section 8):

| Set | Period | n | P(target first) | P(stop first) | P(timeout) | Mean R |
|---|---|---|---|---|---|---|
| BUY | in-sample | 2,138 | 0.326 | 0.648 | 0.025 | +0.017 |
| Every bar long | in-sample | 32,866 | 0.349 | 0.629 | 0.022 | +0.081 |
| BUY | holdout | 693 | 0.364 | 0.623 | 0.013 | +0.110 |
| Every bar long | holdout | 14,069 | 0.325 | 0.663 | 0.012 | −0.006 |
| SELL | in-sample | 1,839 | 0.281 | 0.691 | 0.029 | −0.123 |
| Every bar short | in-sample | 32,866 | 0.295 | 0.687 | 0.018 | −0.089 |
| SELL | holdout | 868 | 0.338 | 0.656 | 0.007 | +0.021 |
| Every bar short | holdout | 14,069 | 0.330 | 0.662 | 0.008 | +0.002 |

Gap fills change the average stop from −1.000 to −1.004…−1.014R: small on M15 gold. The close
trigger adds +0.06 to +0.14R to every set by booking stops at −1 after closes that went further.

Reading:
1. **Everything hangs on P(target first) against 1/3.** The BUY set sits at 0.326 in-sample and
   0.364 in the holdout; blind long entry sits at 0.349 and 0.325. S15 is below blind entry in one
   period and above it in the other. That is the same sign flip as section 8, now seen in the one
   number that decides the trade.
2. **Gross R is near zero; cost decides the sign.** Section 8's run also walked this single-2R
   object (`multi_tp_walk`, partial 0, SL first) and its gross means match this table in every
   cell to 3 decimals. Its net figures (F-082 cost): BUY −0.065 in-sample / +0.079 holdout, every
   bar long −0.019 / −0.041; SELL −0.202 / −0.007, every bar short −0.190 / −0.032. One positive
   693-trade window after a negative in-sample, no sealed contract: not an edge claim.
3. **This is the single-2R object, not production's trade.** Production closes half at 1R and
   trails (F-088), which section 8 measured with `multi_tp_walk`. The single-target equation is
   the simplest exact link; the split object adds a TP1 first-passage time τ₁ and a moved stop
   after it, same construction.

## 10. Linking the trade equation to the accounts (added same day)

The account rules are read from the active config (`v2_htfcrt_2026_08` → `capital_management`,
`instrument_specs.XAUUSD`, `ultron_risk_gate`) through the code that enforces them
([position_sizing.py](../../src/core/position_sizing.py): `AccountRules`, `size_trade_lots`,
`evaluate_net_target`). Nothing is re-implemented except the day loop.

**The account equation, joined to section 9's R:**

```
K       = account capital                        A: 10,00,000   B: 1,00,000
I       = 0.10 · K        (invested per trade)   A:  1,00,000   B:    10,000
SL_max  = 0.30 · I = 0.03·K (lost at the stop)   A:    30,000   B:     3,000

lots_t  = floor_0.01( SL_max / (u · 100 · A_t) )      u = 84 INR/USD, 100 oz per lot
          reject if lots_t < 0.01

net target (TP2):  (2·A_t − 0.26) · 100 · lots_t · u · (1 − 0.312)  ≥  0.30 · I

INR_t   = (R_t · A_t − c_exit) · 100 · lots_t · u      c_exit = 0.35 $/oz stop, 0.26 target/timeout
        = R_t · f_t · SL_max − cost_t,                 f_t = lots_t·100·A_t·u / SL_max ≤ 1
```

So each trade moves the account by **R × (up to 3% of capital)**, minus costs. f_t < 1 is what the
0.01-lot floor takes away. On account B a stop of $13 gives 0.02 lots, f = 0.73, and the net target
fails. On account A the floor costs almost nothing.

Two books, both with the rules above:
- **Every signal:** each signal that passes sizing and the net target, counted on its own
  (positions overlap, so this is not tradeable as is).
- **Account:** one trade open at a time (`max_portfolio_risk_pct` 5% allows only one 3% trade),
  at most 10 trades a day, and no new trade once the day has lost 9% of K (UTC calendar day).

Rejections: account B refuses 357 of 5,538 signals at the net target (lot flooring); account A
refuses none. No signal was too small for 0.01 lots.

**Account book, before tax** (each period starts again from K):

| Account | Trades | Period | n | Total ₹ | Max drawdown ₹ | Lowest equity ₹ | Hits zero |
|---|---|---|---|---|---|---|---|
| B 1,00,000 | BUY + SELL (as S15 emits) | 2 years | 1,768 | −3,50,939 | 4,30,230 | −3,22,678 | **2024-07-24**, trade 149 |
| B | BUY only | 2 years | 900 | +65,894 | 1,01,889 | 20,169 | no (fell 80%) |
| B | BUY only | holdout | 226 | +45,957 | 45,139 | 1,02,302 | no |
| B | BUY + SELL | holdout | 492 | +49,825 | 67,596 | 78,086 | no |
| A 10,00,000 | BUY + SELL | 2 years | 1,800 | −44,78,745 | 50,19,599 | −39,39,468 | **2024-07-24**, trade 148 |
| A | BUY only | 2 years | 890 | +3,04,939 | 10,91,806 | 1,36,839 | no (fell 86%) |
| A | BUY only | holdout | 224 | +2,43,625 | 5,06,649 | 10,27,558 | no |

Reading:
1. **S15 as it runs (both directions) empties either account in about two months** (May–July
   2024). SELLs lose about −0.25R a trade in-sample; at 3% of capital per R and ~75 trades a month
   that is far faster than the 9% daily stop can protect.
2. **BUY-only survives the two years but falls 80–86% on the way.** Its end result (+66% on B)
   comes from the holdout window, the same one window section 9 flagged. With the money rules
   applied, the in-sample drawdown alone would end the account in practice.
3. **The account rules only scale R.** Sizing to a fixed 3% stop makes ₹ ≈ 3% K × R, so every
   R-level conclusion carries over; the money rules cannot turn a −R book positive. The net-target
   rule removes 6% of B's trades and does not change the sign.
4. **The daily stop resets every day, so it cannot stop a slow bleed.** One trade open at a time
   gives about 3 trades a trading day (~75 a month), under the cap of 10.

Not modelled: the monthly drawdown stop (`max_monthly_drawdown_inr`, declared but not applied here),
margin and leverage (0.03–0.08 lots of gold is ~$12–19k notional, far above B's ₹10,000 "investment", so
the 10% rule cannot mean notional here; how it applies to gold is UNVERIFIED), compounding (stop
money stays 3% of the starting K), yearly tax (31.2% applies only to a positive year). Sizing uses
starting capital, so "hits zero" means the losses passed K; a broker would stop the account sooner.

## 11. Entry, SL and TP set m bars after the signal (added same day)

Sections 9–10 put entry, stop and target on the signal bar t. They need not be. The general form
lets the trade start m bars later:

```
m = 0 :  E = C(t),      a = A(t),       walk bars t+1 … t+N        (sections 9–10)
m ≥ 1 :  E = O(t+m),    a = A(t+m−1),   walk bars t+m … t+m+N−1

SL = E − a      TP = E + 2a                                        (long; short mirrors)
τ_S = first bar in the walk with L ≤ SL,   τ_T = first bar with H ≥ TP
R = −1 if τ_S ≤ τ_T ;  +2 if τ_T < τ_S ;  (C(last) − E)/a if neither

Rₜ,ₘ = BUYₜ · W( bars t+m … t+m+N−1 ; O(t+m), A(t+m−1) )
₹ₜ,ₘ ≈ Rₜ,ₘ × 3% of K − cost                                       (section 10, unchanged)
```

At m ≥ 1 the fill is the open of bar t+m, so that bar's own high and low come after the fill and
count. The ATR is the last one known before the fill (A(t+m−1)), so nothing uses a bar that has
not closed. N = 40 bars from the entry in every case.

**Checked:** for m = 0…8 the equation equals `forward_walk` (entry_index = t+m−1, bars from t+m) on
every signal, max difference 0.00005 (its 4-decimal rounding). The stop distance S15 logs matches
the OHLC ATR on all 5,548 signals to 6e-8 relative (float32 storage).

**Net R per trade** (F-082 cost, wick rule, SL first; same split; 95% bootstrap, not
run-clustered, so too narrow):

| m (bars later) | BUY in-sample | BUY holdout | SELL in-sample | SELL holdout |
|---|---|---|---|---|
| 0 (signal close) | −0.065 | +0.079 | −0.202 | −0.007 |
| 1 (next open) | −0.062 | +0.080 | −0.202 | −0.003 |
| 2 | −0.061 | +0.013 | −0.180 | +0.021 |
| 3 | −0.067 | +0.073 | −0.168 | +0.009 |
| 4 | −0.066 | +0.020 | −0.190 | +0.023 |
| 5 | −0.047 | +0.018 | −0.186 | +0.053 |
| 6 | −0.012 | −0.029 | −0.173 | +0.089 |
| 7 | −0.010 | +0.020 | −0.189 | +0.049 |
| 8 | −0.008 | +0.086 | −0.206 | +0.008 |
| Every bar, next open | −0.018 | −0.042 | −0.190 | −0.028 |

(n = 2,138 / 693 BUY and 1,839 / 868 SELL at every m; controls 32,866 / 14,068.)

Reading:
1. **No delay makes S15 profitable in both periods.** Every BUY in-sample cell is negative, every
   SELL in-sample cell is −0.17 to −0.21R. No m has a positive net CI in both periods.
2. **Waiting turns S15 into blind entry.** BUY in-sample moves from −0.065 (m = 0) to −0.01
   (m = 6–8), i.e. towards the every-bar long control (−0.018): the further from the signal, the
   less the signal matters. SELL in-sample sits on its control (−0.19) at every m.
3. **The holdout jumps ±0.06R between neighbouring m** (BUY +0.080, +0.013, +0.073, +0.020…),
   which is noise, not a delay effect. Picking the best of nine delays would be fitting that noise.
4. **The account result carries over.** ₹ ≈ R × 3% K, and SELL stays near −0.2R in-sample at
   every m, so taking both directions would still drain either account in 2024 (expected from the
   R table; the account book was not re-run per m — UNMEASURED).

Other ways to use the next n bars, not measured here: keep the signal-bar levels (C(t) ± A(t)) and
enter only if price comes back to them within n bars (a limit entry); or set the stop from the low
of the bars before entry instead of from ATR. Each is a new entry rule and needs its own test.

## 12. Bar span as a parameter: 1m, 15m, 1h, 4h, 1 day, 1 week (added same day)

Every object in sections 1–11 is counted in bars. Let Δ be the bar span. Bars of span Δ are built
from the M15 bytes by `research.resample` (the repo's one merging authority, on the corpus market
calendar), so all spans come from the same data:

```
O,H,L,C of span Δ :  O = first M15 open in the bucket, H = max high, L = min low, C = last close
TR_Δ, A_Δ          :  as section 1, over the last 14 bars of span Δ      (price ATR grows with Δ)
kernels, bands     :  as sections 2–3, in bars of Δ (EMA9 on H1 = 9 hours; on D1 = 9 days)
BUY_Δ(t)           :  section 3's gate on span-Δ bars, incl. its 200-bar band history
Entry, SL, TP      :  C(t), C(t) − A_Δ(t), C(t) + 2·A_Δ(t)
walk               :  section 9 over N = 40 bars of Δ   (40 × Δ of clock time)

R_Δ(t)  = BUY_Δ(t) · W_Δ( bars t+1 … t+40 ; C(t), A_Δ(t) )
lots_Δ  = floor_0.01( SL_max / (84 · 100 · A_Δ(t)) )      → refused when A_Δ > SL_max / (84 · 100 · 0.01)
₹_Δ(t)  ≈ R_Δ(t) × 3% of K − cost,   cost_R = cost_price / A_Δ   (falls as Δ grows)
```

The account limit in the lots line is direct: a 1-ATR stop is affordable at 0.01 lot only while
A_Δ ≤ $35.71 on account B (₹3,000) and ≤ $357.14 on account A (₹30,000).

**What each span can do, full corpus:**

| Span | Bars | Median A_Δ | A can size | B can size | S15 status |
|---|---|---|---|---|---|
| 1m | — | — | — | — | **no data**: no XAUUSD 1-minute file in the repo (finest on disk is M5) |
| 15m | 47,275 | $4.58 | 100% | 99.2% | runs (2,840 BUY / 2,708 SELL) |
| 1h | 11,827 | $9.11 | 100% | 96.4% | runs (574 BUY / 439 SELL) |
| 4h | 3,094 | $18.35 | 100% | 77.5% | **0 signals**, see below |
| 1 day | 515 | $46.51 | 100% | 24.9% | **0 signals**, see below |
| 1 week | 104 | $125.01 | 93.4% | **0%** | **cannot run**: `FeaturePipeline` refuses W1 ("unknown timeframe") |

**Why 4h and 1 day give no S15 signal (source-checked, not fixed):** S15 needs 200 consecutive
trading bars for its percentile bands and restarts the window whenever
`BaseStrategy._contiguous(..., across_closures=True)` says two bars are not adjacent
([base_strategy.py:225](../../src/strategies/base_strategy.py)). On the bars `research.resample`
builds, it accepts 99.8% of H1 pairs (longest run 1,447) but only 83% of H4 pairs — every H4 bar
whose span includes the daily close (label 17:00 UTC → next 21:00) is rejected — longest run 6 —
and 0% of D1 pairs (longest run 1). The window never reaches 200, so S15 is NO_TRADE on every H4 and
D1 bar. This is a contract gap between the strategy's adjacency test and the HTF grid; classifying
or changing it is a separate decision. The pipeline also warns that its indicator windows are bar
counts tuned on M15.

**Net R per trade** (F-082 cost, no swap — XAUUSD overnight swap is not measured, so H4/D1 holds of
1–11 nights are under-charged; same split; bootstrap not run-clustered):

| Span | Set | In-sample n | Net R | Holdout n | Net R | Cost R |
|---|---|---|---|---|---|---|
| 15m | BUY | 2,138 | −0.065 | 693 | +0.079 | 0.08 / 0.03 |
| 15m | every bar long | 32,866 | −0.019 | 14,069 | −0.041 | |
| 15m | SELL | 1,839 | −0.202 | 868 | −0.007 | |
| 15m | every bar short | 32,866 | −0.190 | 14,069 | −0.032 | |
| 1h | BUY | 409 | **+0.246** [+0.113, +0.393] | 162 | +0.020 [−0.202, +0.243] | 0.04 / 0.02 |
| 1h | every bar long | 8,283 | +0.116 | 3,490 | +0.017 | |
| 1h | SELL | 322 | −0.047 [−0.187, +0.130] | 114 | **+0.316** [+0.037, +0.592] | |
| 1h | every bar short | 8,283 | −0.175 | 3,490 | −0.001 | |
| 4h | every bar long | 2,158 | +0.274 | 882 | +0.138 | 0.02 / 0.01 |
| 4h | every bar short | 2,158 | −0.212 | 882 | −0.131 | |
| 1 day | every bar long | 349 | +0.745 | 112 | +0.658 | 0.007 / 0.003 |
| 1 day | every bar short | 349 | −0.633 | 112 | −0.468 | |

The 15m rows reproduce section 9 exactly (same code path, same numbers).

Reading:
1. **Cost shrinks with the bar span** (0.08R → 0.04 → 0.02 → 0.007 in-sample) because the dollar
   cost is fixed while A_Δ grows. That is the one mechanical gain from a bigger span.
2. **Blind long grows with the span because gold rose.** Every-bar long is +0.12R on 1h, +0.27R on
   4h, +0.75R on 1 day; every-bar short mirrors it. That is the 2024–26 gold trend, not a
   signal. Any strategy must be judged against these.
3. **1h is the only span where S15 beats blind entry in more than one cell.** BUY +0.246 vs
   +0.116 in-sample (holdout: +0.020 vs +0.017, no gain); SELL −0.047 vs −0.175 in-sample and
   +0.316 vs −0.001 in the holdout (n = 114). Three of four cells are above control, one is equal.
   This is one span picked after looking at five, with small, unclustered holdout samples. It is a
   lead for a sealed test, not an edge.
4. **The accounts limit the span.** Account B can size 96% of 1h stops but only 25% of daily and
   none of weekly; account A can size all but 7% of weekly. A strategy on a long span needs account A
   or a stop smaller than 1 ATR.
5. **1 minute needs data first.** None exists in the repo.

## 13. Band window = one week of bars, not 200 (added same day, code changed)

User decision: the band look-back is a duration — one week — converted to bars of the span:

```
w_Δ = band_window_minutes / BAR_MINUTES[Δ]      band_window_minutes = 10080 (7 × 24 × 60)
     15m → 672    1h → 168    4h → 42    1 day → 7    1 week → no fixed bar size (raises)
band_k(t) = percentile of x(t) among the last w_Δ consecutive trading bars, x ∈ {atr, |momentum_score|}
```

Changed: `src/strategies/s15_structure_momentum.py` (`_band_bars`; strict key
`band_window_minutes`, a non-whole number of bars raises), the five live configs carrying S15
(`"band_window": 200` → `"band_window_minutes": 10080`; archived configs left as recorded; S15 is not
in `params`, so the config hash is unchanged — verified on `v2_htfcrt_2026_08`), and the unit-test
config (5 bars = 75 minutes). Sections 7–12 were measured with the old 200-bar window.

Note on 1h: the request listed 96 for 1h. One calendar week of 1h bars is 168; 96 is one day of 15m
bars. The code uses the single rule above (168); a different per-span count would need a table.

Re-run (same corpus, walk, cost and split as section 12):

| Span | Set | In-sample n | In-sample net R | Holdout n | Holdout net R |
|---|---|---|---|---|---|
| 15m | BUY | 1,739 | −0.071 [−0.130, −0.003] | 556 | −0.061 [−0.171, +0.052] |
| 15m | every bar long | 32,866 | −0.019 | 14,069 | −0.041 |
| 15m | SELL | 1,457 | −0.171 [−0.241, −0.101] | 687 | +0.027 [−0.076, +0.137] |
| 15m | every bar short | 32,866 | −0.190 | 14,069 | −0.032 |
| 1h | BUY | 441 | **+0.207** [+0.084, +0.350] | 155 | +0.067 [−0.165, +0.300] |
| 1h | every bar long | 8,283 | +0.116 | 3,490 | +0.017 |
| 1h | SELL | 337 | −0.056 [−0.208, +0.104] | 113 | **+0.301** [+0.048, +0.555] |
| 1h | every bar short | 8,283 | −0.175 | 3,490 | −0.001 |
| 4h / 1 day | S15 | 0 signals | | | |

Reading:
1. **15m:** the longer window cuts signals 5,548 → 4,448; BUY still loses to blind long in-sample;
   no cell changes its verdict. No edge.
2. **1h:** all four cells are now above blind entry (was 3 of 4). Still a lead picked after
   looking at five spans with small holdout samples — not an edge, needs a sealed test.
3. **4h and 1 day are still silent.** The window is now 42 and 7 bars, but `_contiguous` still
   restarts it at the bar that spans the daily close (4h runs never exceed 6 bars; daily pairs
   never pass). Separate fix, not made.
4. **1 week** still cannot run: `FeaturePipeline` refuses W1, and a weekly bar has no fixed size.

## 14. Next-bar rule fixed for 4h and daily bars (added same day, code changed)

Cause: `CalendarSpec.next_expected_bar` (`src/features/market_calendar.py`) dropped any bar whose
OPEN instant falls in a declared closure. The 4h and daily bars of the fx_metals grid open at wall
00:00, inside the daily break (wall 00:00–01:00), yet trade from 01:00. So every such bar counted
as a gap and S15's window restarted.

New rule: the next expected bar is the next wall-grid bar whose interval holds any trading time:

```
next(t) = first w ∈ {wall(t) + Δ, wall(t) + 2Δ, …} with [w, w + Δ) ⊄ closures
```

For 15m bars the closures end on the 15-minute grid, so the result is the same as before (15m S15
numbers reproduce section 13 exactly). New tests: `tests/test_market_calendar_closures.py` (6
expected cases for H1/H4/D1, 3 gaps that stay gaps); that file and `tests/test_strategy_gap_state.py`,
`tests/test_timeframe_guards.py` pass. The one failing test in `tests/test_strategies_s11_s15.py`
(slot census: `macd_hist_raw` now read by S1–S10) is other sessions' uncommitted strategy work.

Adjacency on the real corpus, after the fix: 1h 99.8% of pairs (longest run 1,447 bars), 4h 99.8%
(was 83%, longest run 930, was 6), daily 98.8% (was 0%, longest run 178). The pairs still refused are
holidays (Christmas, New Year, Good Friday, 4 July, US holiday early closes) — gaps by the contract.

Re-run (one-week window, same walk, cost and split):

| Span | Set | In-sample n | In-sample net R | Holdout n | Holdout net R |
|---|---|---|---|---|---|
| 4h | BUY | 150 | +0.260 [+0.019, +0.481] | 22 | +0.490 [−0.192, +1.036] |
| 4h | every bar long | 2,158 | +0.274 | 882 | +0.138 |
| 4h | SELL | 88 | −0.139 [−0.407, +0.174] | 0 | — |
| 4h | every bar short | 2,158 | −0.212 | 882 | −0.131 |
| 1 day | BUY | 16 | +0.866 [+0.115, +1.616] | 0 | — |
| 1 day | every bar long | 349 | +0.745 | 112 | +0.658 |
| 1 day | SELL | 0 | — | 0 | — |

Reading:
1. **4h BUY ≈ blind long in-sample** (+0.260 vs +0.274). In the holdout it is higher, but on 22
   trades with a CI from −0.19 to +1.04 — no evidence either way.
2. **4h SELL beats blind short in-sample** (−0.139 vs −0.212) but still loses money, and there is no
   holdout SELL at all.
3. **Daily has 16 trades, all BUY, all in-sample.** +0.866 vs +0.745 for blind long — gold drift
   plus noise; nothing to judge.
4. Swap is still not charged; 4h holds average 1.2–1.6 nights and daily 8 nights, so these numbers
   are flattered.
5. Overall: no span shows S15 earning more than holding gold does, except the post-hoc 1h lead.

## Evidence

- Next-bar fix: [s15-bar-span-adjacency-fix-2026-10-28.json](s15-bar-span-adjacency-fix-2026-10-28.json),
  adjacency script copy [s15-bar-span-adjacency-fix-2026-10-28.contiguity.script.txt](s15-bar-span-adjacency-fix-2026-10-28.contiguity.script.txt);
  walk script = the week-window script below.

- Week window: [s15-bar-span-week-window-2026-10-28.json](s15-bar-span-week-window-2026-10-28.json),
  script copy [s15-bar-span-week-window-2026-10-28.script.txt](s15-bar-span-week-window-2026-10-28.script.txt).

- Bar spans: [s15-bar-span-2026-10-28.json](s15-bar-span-2026-10-28.json), script copies
  [walk](s15-bar-span-2026-10-28.script.txt), [adjacency check](s15-bar-span-contiguity-2026-10-28.script.txt),
  [ATR / sizing](s15-bar-span-sizing-2026-10-28.script.txt).
- Delayed entry: [s15-delayed-entry-2026-10-28.json](s15-delayed-entry-2026-10-28.json), script copy
  [s15-delayed-entry-2026-10-28.script.txt](s15-delayed-entry-2026-10-28.script.txt).
- Account pricing: [s15-account-equation-2026-10-28.json](s15-account-equation-2026-10-28.json),
  script copy [s15-account-equation-2026-10-28.script.txt](s15-account-equation-2026-10-28.script.txt).
- Equation vs `forward_walk`: [s15-forward-walk-equation-2026-10-28.json](s15-forward-walk-equation-2026-10-28.json),
  script copy [s15-forward-walk-equation-2026-10-28.script.txt](s15-forward-walk-equation-2026-10-28.script.txt).

- Full corpus: signals [s15-full-corpus-signals-2026-10-28.json](s15-full-corpus-signals-2026-10-28.json),
  walk [s15-full-corpus-walk-2026-10-28.json](s15-full-corpus-walk-2026-10-28.json), script copies
  [direct replay](s15-direct-replay-2026-10-28.script.txt) and
  [walk](s15-full-corpus-walk-2026-10-28.script.txt).
- Outcome walk: [s15-multi-tp-walk-2026-10-28.json](s15-multi-tp-walk-2026-10-28.json), script copy
  [s15-multi-tp-walk-2026-10-28.script.txt](s15-multi-tp-walk-2026-10-28.script.txt).
- Measurements: [s15-ohlc-equations-2026-10-28.json](s15-ohlc-equations-2026-10-28.json).
- Script (copy, not registered; ran from the session scratchpad): [s15-ohlc-equations-2026-10-28.script.txt](s15-ohlc-equations-2026-10-28.script.txt).
- Inputs: [prior evaluations JSON](s15-buy-fm-sequencing-2026-10-28.json), formulas from
  [market_ontology.yaml](../../configs/formulas/market_ontology.yaml), strategy
  [s15_structure_momentum.py](../../src/strategies/s15_structure_momentum.py).
- Not measured: live fills, account-currency profit, other strategies, other instruments, the swing equation
  rebuilt from OHLC (FM-121/122/123 values were taken as logged).

# Sujan Equation — SEM-031 Nested Veto Chain

**Status:** Research only (SEM-031). Not production. Not G001. Identity with Sujan-as-narrated is NOT established (F-095).
**Code:** `src/research/sujan_crt/` (vetoes.py, geometry.py, score.py, driver.py)
**Spec:** `docs/research/sujan_veto_chain_object.md`
**Accepted reading:** `.grok/SUJAN_ACCEPTED.md`
**Identity lock:** `docs/governance/SUJAN_CRT_IDENTITY_EXTRACTION_SYSTEM.md`
**Measurement:** `P-SUJAN-02` sealed `MC-SUJAN-XAUUSD-M15-V1` → REJECT (F-095), holdout R4 n=80, gross −0.021R, net −0.140R

---

## 1. What Sujan's Equation Is

Sujan's equation is **not a single arithmetic formula.** It is a **nested veto chain** — a conjunction of 10 conditions (vetoes), all of which must pass for a trade to be admitted. The admission gate is **R4** (the full nested conjunction). A 100-point scorecard (SEM-023) exists but is **diagnostic only** and never gates admission.

> One-sentence reading (from `.grok/SUJAN_ACCEPTED.md`):
> > Anticipate the unfinished higher-timeframe objective. Confirm activation on the lower TF. Enter only from accumulation at an HTF location after raid-and-reclaim + displacement + structure shift + return. Do not chase a candle that has already expanded. If remaining path to the named objective is under 5× invalidation distance, you are late.

---

## 2. The 10-Condition Veto Chain

Evaluated on **closed M15 bars only**. In-progress calendar parents are dropped.

| # | Condition | Equation / Rule | Fail → |
|---|-----------|-----------------|---------|
| 1 | **MN + W bias** | Last closed MN1 and W1 share the same non-none body bias | Reject |
| 2 | **Daily job** | Last closed D1 shares that bias (the named Daily objective) | Reject |
| 3 | **Do not chase** | `classify_htf_state` on last 2 closed W1 + last 2 closed D1. If **both** current W1 and current D1 are `EXPANSION` → reject | Reject |
| 4 | **Location** | Entry (return close) within `location_tolerance_atr × atr[i]` of a last-closed MN1/W1/D1/H4 high, low, or midpoint formed before entry bar | Reject |
| 5 | **Sweep (SP-001)** | Prior closed parent high (→ short) or low (→ long) is purged. Deepest pierce wins. | Reject |
| 6 | **Displacement (SP-002)** | First later bar within `max_sweep_age_bars` that moves away from the swept side | Reject |
| 7 | **Return / Entry** | First later bar within `max_return_age_bars` whose range overlaps the displacement bar. Entry = that bar's close. Same-bar return illegal. | Reject |
| 8 | **Stop** | Long: `min(sweep_price, displacement.low)`; Short: `max(sweep_price, displacement.high)` | — |
| 9 | **Target** | Long: last closed D1 high; Short: last closed D1 low | — |
| 10 | **RR floor** | `RR = |target − entry| / |entry − stop| ≥ rr_floor`. Fail closed if stop distance is 0. | Reject |

---

## 3. The R-Rung Ladder

The funnel produces rungs R0–R4. **Only R4 is admitted.**

| Rung | Conditions | Admitted? |
|------|------------|-----------|
| R0 | sweep + displacement + return detected | No |
| R1 | R0 + location_ok | No |
| R2 | R1 + daily_ok + not_chase | No |
| R3 | R2 + mn_ok (MN1 + W1 bias) | No |
| R4 | R3 + rr_ok (RR ≥ floor) | **YES** |

`detect_veto_chain_entries()` returns only R4 candidates. `detect_funnel_entries()` returns all rungs R0–R4.

---

## 4. VetoParams (all fields explicitly required — no silent defaults)

| Field | MC-SUJAN Value | Role |
|-------|---------------|------|
| `expansion_min_range_ratio` | 1.2 | HTFState expansion cut |
| `accumulation_max_range_ratio` | 0.7 | HTFState accumulation cut |
| `distribution_min_range_ratio` | 1.0 | HTFState distribution cut |
| `location_tolerance_atr` | 2.0 | SEM-024 band in ATR multiples |
| `rr_floor` | 5.0 | SEM-025 floor (lateness, not quality) |
| `max_sweep_age_bars` | 20 | Displacement must print within N bars after sweep |
| `max_return_age_bars` | 20 | Return must print within N bars after displacement |

---

## 5. SEM-023 Alignment Score (Diagnostic Only — Never Gates)

A 100-point weighted rubric computed **after** admission, stored on the candidate, ignored by the gate:

| Component | Weight |
|-----------|--------|
| monthly_aligned | 15 |
| weekly_aligned | 15 |
| daily_objective_clear | 20 |
| htf_location | 15 |
| liquidity_sweep | 10 |
| rejection_block | 10 |
| displacement | 10 |
| bos_choch | 5 |
| **Total** | **100** |

An unevaluable component returns `None` (undefined), never a silent 0.

---

## 6. Reward-to-Risk Equation

```
RR = |target − entry| / |entry − stop|
```

- Floor ≥ 5 (rr_floor)
- **Lateness filter**, not a quality filter — same logic as registered SEM-025
- Fail closed if `risk = |entry − stop| ≤ 0`

---

## 7. Size Hint (Diagnostic, Not Admission)

- `full` if current H4 `HTFState` is `ACCUMULATION`
- `half` otherwise

---

## 8. Companion Module: Sujan Manipulation (SEM-033)

Separate package at `src/research/sujan_manipulation/` — **detection only**, no entry/target/stop/outcome:

- **Manipulation** = a later candle that (1) purges the parent range high OR low, AND (2) closes back **fully inside** the parent range (`range_low < close < range_high`)
- Uses SP-001 `swept_high`/`swept_low` from `structure.predicates` (never re-derived locally)
- 5-state machine: `IDLE → BULK_FOUND → WAIT_FOR_MANIPULATION → MANIPULATION_DETECTED → ALERT`

---

## 9. Important Caveats

1. **Not identity-certified Sujan.** `.grok/SUJAN_ACCEPTED.md` explicitly states: *"This freeze is a steelman of that conversation, not identity-certified Sujan."* Identity of the Sujan noun remains **UNRESOLVED**.
2. **Not production.** Not G001, no spine, no ACTIVE_VERSION config. Research only.
3. **P-SUJAN-02 sealed and ran:** MC-SUJAN-XAUUSD-M15-V1 → **REJECT** (F-095).
4. Geometry frozen before measurement — do not retune after seeing results.
5. H4 may look opposite the last H4 impulse (Grade B pullback). H4 bias is **not** in vetoes 1–2.

---

## 10. FM Equation Reuse Status

**Status as of 2026-11-03:** every rung R0–R4 now has a catalogue entry. R0–R1 use FM-298–304. R2–R4 use FM-305–315: the HTF state classifier, the direction-bound bias checks, the not-chase rule, the Sujan thresholds and the rung assembly. These entries were rewritten to match the frozen code on 2026-11-03. None of them has passed producer certification yet (see 10.3).

### 10.1 Reusable FMs (already registered, cited directly)

| Sujan component | FM | Note |
|-----------------|-----|------|
| Sweep (SP-001) — parent high/low purge | FM-299 `sweep_detected_sp001` | Parent-range purge, deepest-pierce-wins. **Not** FM-090/091 — those sweep `swing_pivot(k)` levels, a different notion. SP-001's `swept_high`/`swept_low` in `structure.predicates` is the code-side source. |
| Location band ATR basis | FM-074 `atr_absolute` | **Must** be FM-074, not FM-041 — the tolerance band and entry price are in price units |
| Target — long | FM-149 `pdh_level` | Last closed D1 high |
| Target — short | FM-150 `pdl_level` | Last closed D1 low |
| RR floor bracket | FM-129 `reward_risk_bracket` | Tests `abs(target−entry)/abs(entry−stop) ≥ required multiple`; the multiple is FM-311 `threshold__sujan__rr_floor` |
| Bias per bar | FM-298 `body_bias` | Per bar only; the MN1/W1/D1 checks against the trade direction are FM-306 |

### 10.2 FMs added for Sujan (FM-298–304)

The following were appended to the catalogue to represent Sujan's measurable components:

| FM | Slot | Sujan condition |
|----|------|-----------------|
| FM-298 | `body_bias` | Basis for #1, #2 (per bar) |
| FM-299 | `sweep_detected_sp001` | #5 (SP-001 parent-level purge, deepest-pierce-wins) |
| FM-300 | `displacement_detected` | #6 (SP-002 directional impulse within `max_sweep_age_bars`) |
| FM-301 | `return_detected` | #7 (range overlap with displacement, same-bar illegal, within `max_return_age_bars`) |
| FM-302 | `structural_stop` | #8 (`min(sweep, disp.low)` long / `max(sweep, disp.high)` short; NaN on zero risk) |
| FM-303 | `rr_ratio` | #10 (raw ratio; NaN when risk ≤ 0) |
| FM-304 | `location_admitted` | #4 (SEM-024 band, must bind to FM-074 ATR) |

### 10.3 FMs added for R2–R4 (FM-305–315) and what is still open

| FM | Slot | Sujan condition |
|----|------|-----------------|
| FM-305 | `htf_state` | Parent posture REVERSAL / EXPANSION / DISTRIBUTION / ACCUMULATION (`classify_htf_state`, `src/config_layer/htf_state.py`) |
| FM-306 | `bias_agreement_mn_w_d` | #1 `mn_ok` (MN1 and W1 bias = trade direction), #2 `daily_ok` (D1 bias = trade direction) |
| FM-307–313 | `threshold__sujan__*` | The seven `VetoParams` values |
| FM-314 | `veto_chain_admitted` | Rung assembly R0–R4; admitted only at R4 |
| FM-315 | `not_chase` | #3 (reject only when W1 and D1 are both EXPANSION) |

Things the code does that a reader might not expect. The FMs record them and the code is not changed (§9 caveat 4):

- `htf_state` has no NEUTRAL state. Any close beyond the previous parent's range is EXPANSION, or REVERSAL when it breaks on the side opposite the previous body. Only `distribution_min_range_ratio` (FM-309) changes the output; FM-307 and FM-308 have no effect.
- `not_chase` passes when the W1 or D1 state is unavailable (fewer than two closed parents).
- Setups that never complete, and candidates with no closed D1, no computable RR or zero ATR, are dropped without a record. There is no NO_SETUP or UNAVAILABLE count. A reject reason can be derived for recorded candidates only (LOCATION, DAILY, CHASE, MN, RR).

Still open:

- FM-298–315 exist only in this research catalogue (`docs/research/fm_equation_reuse_strategy_model_20261103/`). They are not in `configs/formulas/market_ontology.yaml`, whose highest ID is FM-297.
- Producer conformance is `PENDING_CURRENT_PRODUCER_REVIEW` on FM-305–315 and `NOT_YET_VERIFIED` on FM-298–304. No independent test reproduces the entries against the code yet.
- The binding notes in 10.5.

SEM-023 score components (`htf_location`, `bos_choch`, `rejection_block`) are diagnostic only — never gate R4 admission — and are lower priority.

### 10.4 Naming collision — resolved

**FM-299 renamed to `sweep_detected_sp001`** to avoid collision with FM-059 `sweep_detected` (registered, v1, `liquidity_sweep != 0` over `prev(last_swing_*_price)`). The `_sp001` suffix mirrors the `_e01` convention already used at FM-091.

FM-090 `liquidity_sweep_e01` / FM-091 `sweep_detected_e01` are **not** reused for Sujan sweep — they sweep `swing_pivot(k)` levels (confirmed local pivots), whereas Sujan §2 #5 sweeps prior closed **parent** highs/lows (MN1/W1/D1/H4 range boundaries). Different predicate; FM-090/091 belong only as disambiguation here.

Similarly, **FM-300 `displacement_detected`** reads against the pre-existing **FM-069 `displacement_flag`** (`body_size > range × 0.6`). Distinct slots; FM-069 is a legacy body-ratio flag, not the SP-002 impulse predicate.

### 10.5 Binding fixes required on existing FMs

- **FM-304** must state `atr[i] = FM-074 (atr_absolute)`. As written, "atr" is ambiguous between FM-041 (close-relative) and FM-074 (price units); the band and the entry price are both in price units, so FM-041 would silently mis-scale the tolerance. The code actually passes `research.indicators.atr` (`driver.py::_atr_series`). That is in price units, like FM-074, but it is not identical: it uses the available history before 14 bars exist, where FM-074 has no value.
- **FM-303** must bind target to **FM-149** (long) / **FM-150** (short). Sujan §2 #9 names these as "last closed D1 high/low"; the current wording leaves the source implicit.

### 10.6 Consequence for measurement

The sealed run `P-SUJAN-02` (MC-SUJAN-XAUUSD-M15-V1 → REJECT, F-095; holdout R4 n=80, gross −0.021R, net −0.140R) was executed against the code in `src/research/sujan_crt/`, not against the FM catalogue. Until the open items in 10.3 and 10.5 are closed, the *result* is not re-derivable from FM primitives alone. This is a documentation/registration gap, not a re-measurement trigger: geometry is frozen (§9 caveat 4) and the REJECT stands. The gaps should be closed to make the R2–R4 rungs auditable — **not** to retune and re-run.

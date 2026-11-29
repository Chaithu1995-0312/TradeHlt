# DC-FM-GPU-02 — GPU plan v2 (supersedes the 3 Nov / 6 Nov GPU design)

| Field | Value |
|---|---|
| **ID** | DC-FM-GPU-02 |
| **Status** | draft (placed in the repo 26 Nov 2026, 19:13 IST; not frozen; not staged or committed) |
| **Domain** | trading-infra / research compute |
| **Repo path** | `multi_llm/design_cards/draft/DC-FM-GPU-02.md` |
| **Companion** | [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) (BitNet role, pins, tree-fix list, D-A / D-B) |
| **Sources** | `C:\Users\Hi\bitnet_services\docs\gpu_plan_v2.md` (box mirror SHA-256 `ecb8ff4bc070a4d60c0363b8d22fa661c0af0634b60fcb804c81eb53175afae8`, matches the PC original); G0 decided 25 Nov 2026 10:14 IST; `kaggle_out/g2_f138_v1/SUMMARY.md` / `PREREG.md`; Jarvis / sir roles 26 Nov 2026; F-142 working-tree findings 26 Nov 2026 19:09 IST |
| **Supersedes** | `docs/research/fm_equation_reuse_strategy_model_20261103/fm_gpu_threshold_design.md` (3 Nov 2026, documentation only). Companions of that pack (`fm_gpu_final_phase.json`, `fm_gpu_field_ownership.csv`) are historical; they were not banner-edited because they are machine-readable. Story 85-6 (6 Nov) remains the Tradelatest GPU *backend* implementation, not this plan. |
| **Frozen** | no (the G0 metric itself was frozen 25 Nov 2026; this card's text is a draft placement) |
| **Tradelatest at this revision** | branch `semanticos_impl`, HEAD `70216ad83790b20989bbe786079a5fa5dfd3976a` (25 Nov 2026 10:10 IST) |
| **Authority** | Research never decides production policy. No live wiring at any gate. CLAUDE.md §6.5. |

This card brings the approved 25 Nov GPU plan v2, plus the 26 Nov roles and the current parked status, into Tradelatest. Values are taken from `gpu_plan_v2.md` unless a later dated source is named. Speed-up figures in §8 are **T4 estimates**, not measured CUDA results.

## Intention

Replace the 3 Nov assumption that "GPU is the final phase after the reviews; the profitable-zone ratio is pending" with a fail-closed, gated plan whose metric is already frozen, whose G2 lead has failed, and whose GPU phase is parked until a new pre-registered lead passes G2.

## Bridge

- 3 Nov fm_gpu design pack ↔ this card (superseding plan).
- [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) ↔ this card (shared G0 metric, roles, pins, open decisions).
- Story 85-6 (`src/research/gpu/`) ↔ this card (backend status: CPU-proven only).

## 1. What is outdated

| Earlier assumption (3 Nov / 6 Nov) | State on 25–26 Nov 2026 |
|---|---|
| "GPU is the final phase after the reviews; the profitable-zone ratio is pending" (`fm_gpu_threshold_design.md`, user direction 3 Nov 2026; `fm_gpu_final_phase.json` status `PENDING_FINAL_PHASE; DOCUMENTATION_ONLY`) | The reviews moved on. G0 froze the metric on 25 Nov 2026 10:14 IST. The research so far has **no candidate to tune**. The GPU phase is **parked**. |
| A threshold/parameter sweep around the EMA-recovery proposal will find the profitable zone | **F-136:** 21,102 tests, 0 survivors; no single input separates good CRT entries from bad. **F-137:** combined inputs don't rank CRT entries either; on every-bar entries the inputs only track volatility, cost and period drift. **F-138:** CRT entries are too rare on D1/H4/W1 to test there; two train-only leads failed G2 on 25 Nov (BH p 0.68, 4/7 windows; see [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) §2.1). |
| CRT works in principle | **BitNet CRT v1** (repo ParentCRTTrack, 24 variants): no edge after correction. **htf_stack v1/v2** (728 Track A + 3,640 Track B candidates on 7 train windows): 0 BH survivors raw, 0 after detrending. **F-141** (V3 staged, window split): stage 1 passes nothing (and, as later corrected, tested 0 W1 contexts). **F-142** (V4, W1 present in every window, 26 Nov): grid track A 16,891 tested / 0 survivors, track B 1,216,874 tested / 0 confirmed; staged stage 1 0 pass (A 1,428 tests including 618 W1, B 1,896 including 856 W1). No strategy; holdout unspent. |
| GPU backend = exit-parity prototype, CPU-only parity, CUDA unverified | Still true on the Tradelatest side (`gpu_plan_v2.md` §1, 25 Nov). Story 85-6 (`src/research/gpu/`, 6 Nov) is a CPU-proven engine-batch / barrier path (G1 CPU parity recorded as 32,102 outcomes, max difference 0, in the earlier L-F check); CUDA / CuPy results were not verified on the machine that ran that check, and this session did not re-run it. The Kaggle **7.35×** figure was **not rechecked** (`docs/architecture/execution_state_equation.md`, GPU-plan fact row 18). `gpu_plan_v2.md` itself does not quote 7.35×. On the BitNet-services side, a Kaggle T4 path was reported to work (Phase 2a about 4.5 min); that is not a Tradelatest Story 85-6 CUDA verification. |

The 3 Nov design also left most of the 13 GPU fields as `GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING`, including fields G0 later fixed (entry delay, ATR period, volume window). That field split is superseded by §3 below.

## 2. G0 frozen profitable-zone metric (25 Nov 2026 10:14 IST)

A candidate is in the profitable zone only if **all** of these hold on the train windows (`gpu_plan_v2.md` §1a, §2.5, G0 block):

1. **Edge:** detrended net R per trade > 0, with n ≥ 100 (one at a time), passing BH at q 0.10 inside the pre-registered family. Detrended means net R after costs minus the mean net R of all entries with the same trigger timeframe, direction, exit geometry and window.
2. **Stability:** detrended net R > 0 in at least 5 of the 7 train windows (a long-only rule must beat the long-only baseline).
3. **Payout:** net-of-fee payout per challenge > 0, where net-of-fee payout = Σ payouts after the **3.5% fee** − **$59.99 × challenges started** (every restart; the **refundable credit is ignored**), using the strict Account D simulator (one trade at a time, $90 stop, $270 day stop). It must also be **> 0 in the Monte Carlo median** of §2.6 (block bootstrap of trading days, block = 5 firm days).
4. **Zone ratio:** the share of a candidate's ±1-step grid neighbours that also meet rules 1 and 3 is **≥ 0.6**.
5. **DSR > 0.95**, and BH survives (`gpu_plan_v2.md` §2.5; also in the G0 header and the G2 `PREREG.md`).

The ranking objective, among candidates that pass the edge, stability and zone rules, is the net-of-fee payout per challenge.

**G1 (T4 parity) runs only after a CPU lead passes G2.** Stop rule §2.10: if G2 produces no lead, do not "search harder"; G1 and G3 are not justified. That is the current state.

## 3. The 13 GPU fields, and the 52-FM threshold classification

### 3.1 Field split (G0-approved, `gpu_plan_v2.md` §2.2)

**Searched** (once a G2 lead exists):

| Field | Search rule |
|---|---|
| `minimum_ema_spread_atr`, `minimum_recovery_momentum_atr`, `minimum_body_ratio`, `minimum_volume_ratio` | 5–7 quantile-based levels each (train-only quantiles) |
| `stop_atr_multiple` | {1.0, 1.25, 1.5, 2.0}, staying ≥ FM-234 spread safety and ≤ the $90 stop budget |
| `target_reward_risk` | {1.5, 2, 2.5, 3} |
| `max_holding_completed_bars` | {8, 16, 32, 96} (wall-clock per timeframe) |
| `ema_fast_span`, `ema_slow_span` | Only for the single best base; `ema_fast < ema_slow`; coarse grid fast 5–21, slow 13–89; features rebuilt per pair |
| `model.proposal.selection_threshold` | {0.50 … 0.70, step 0.05}, **only when a trained model exists** |

**Fixed:**

| Field | Fixed value |
|---|---|
| `max_entry_delay_bars` | 1 (already `FIXED_EXECUTION_CONTRACT`) |
| `atr_period` | 14 for now |
| `volume_ma_window` | 20 |

### 3.2 The 52 threshold FMs (FM-184..235)

From `gpu_plan_v2.md` §2.3, which follows the 3 Nov classification in `fm_gpu_threshold_design.md`:

| Class | IDs | Count | Search? |
|---|---|---|---|
| Safety / account-risk / admission, never searched | FM-197..200 (account risk), FM-234 (stop vs spread safety), FM-235 (bar-interval admission) | 6 | Never |
| Legacy, never searched as new-model thresholds | FM-217, FM-218 | 2 | Never |
| Telemetry (9 diagnostics + retired FM-227) | FM-224..233 | 10 | Never |
| CRT-engine review candidates | FM-184..196 engine, FM-201..216 gate, FM-219..223 planner | 34 | **Only if a CRT lead passes G2**, and only inside the CRT engine chain, within the coupled constraints below |

Coupled constraints, if that later search is ever opened (`gpu_plan_v2.md` §2.3): weights in each score sum to 1 (FM-187+188, 201+203, 204+206, 207/208, 209+211, 212+214); lower < upper (FM-191 < 193, FM-221 < 223); scales > 0; never reuse a threshold id across objects (FM-190 ≠ FM-220; FM-191/193 ≠ FM-221/223; FM-210 ≠ the FM-062 filter).

G0 approved **not** searching the 34 now.

## 4. Budget and multiple-testing family

`gpu_plan_v2.md` §2.4–§2.5:

- First GPU family (G3), per track, per base candidate: 4 filter thresholds × 6 levels (= 6⁴ = 1,296) × stop 4 × target 4 × horizon 4 ≈ **83k points**.
- At most **3** base candidates (from G2), so ≤ about 250k points. The EMA-span axis is only for the single best base (~30 valid pairs).
- **Hard cap:** 10⁶ evaluated points per study.
- **Every point counts** in the BH / DSR multiple-testing family, including infeasible ones. BH q 0.10 per pre-registered family (track × study). Coarse first; refine only around zones that pass the neighbour-share rule.

## 5. The GPU's core value: the whole-tree rotation null

Agreed 26 Nov 2026 (sir / Jarvis) and recorded in [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) §5. This extends `gpu_plan_v2.md` §3–§4, which had described G3 as a threshold/exit sweep around ≤ 3 G2 leads.

When — and only when — a new pre-registered lead has passed G2, the GPU runs the **combination search together with the whole-tree rotation null**, **re-running all stages' search and selection in every replicate**. That is what makes searching many combinations honest. The current CPU tree rule (htf-stack §11.1) is 200 rotations, threshold = the 10% quantile of the null's smallest positive-mean stage-3 p; the GPU plan inherits "200+" as that floor, not a licence to shrink it.

The GPU does not create edge, pick a winner, or promote a candidate. It does not run while the phase is parked. The CPU tree's pre-run fixes (companion card §6) **landed 26 Nov 2026** (uncommitted) and are covered by a synthetic null-calibration test; the GPU port must reproduce the same rotation floor, mask and float64 rules.

## 6. BitNet on the GPU, then the shadow scorer

- **D-A DECIDED 26 Nov 2026 (sir): retrain BitNet in every null replicate.** So each GPU null replicate includes the BitNet fit (×200 rotations at the current floor), which belongs to the G3 budget and stays parked behind G2. Trade-offs recorded in [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) §7.
- **Training sweep** (`gpu_plan_v2.md` §2.8), when that work is in scope: BitLinear (ternary-weight) classifier; 5 seeds × sparsity targets {0, 25, 50, 75%} × 2 learning rates = 40 trainings per fold; walk-forward train on windows 1..k, test on k+1 (6 folds) → **5×4×2×6 = 240** runs. Baseline: LightGBM GPU (`device_type="gpu"`) on the same folds. **BitNet must beat it on AUC and on the frozen zone metric** to matter. Phase 2a reference only (not a pass): BitLinear AUC 0.527 vs LightGBM 0.559. Report the seed spread; a gain smaller than the seed spread is noise. Float32 or mixed precision is allowed for BitNet *training*, not for evaluation (`gpu_plan_v2.md` §2.9 item 5).
- **After a pass** of the frozen metric and the later gates: BitNet is the live scorer in **shadow mode on the PC CPU**, retrained monthly and drift-monitored. The engine at `:8711` stays ABSTAIN, `automated_orders_allowed=false`, until a separate owner decision. Pins: [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) §4.

## 7. The LLM role

The LLM proposes and pre-registers trees, reviews code for leaks, and explains signals. It **never picks winners after seeing data**. A post-hoc idea is a new branch and requires a null rerun and a new pre-registration. The LLM is not a ranking authority. Same text as the companion card §5(d).

## 8. Parity gates (before any GPU number counts)

`gpu_plan_v2.md` §2.9:

1. **Label parity:** GPU masked-mean / walk outputs equal the CPU **float64** `forward_walk`, element by element, on 10,000 random (bar, direction, stop, target, horizon) tuples. Exact for outcome class and exit index; ≤ 1e-9 for R.
2. **Payout parity:** the GPU path engine equals `payout/sim.py` **exactly** (outcome, payout count and amounts to the cent) on 1,000 sampled paths.
3. **Statistics parity:** BH, t and bootstrap match the CPU (scipy) to **1e-12**, with fixed seeds.
4. **Device record:** GPU model, driver, CUDA, torch version, dtype and kernel list go in every manifest. CPU execution is never reported as GPU. **No silent CPU fallback** (same rule as `fm_gpu_final_phase.json`).
5. **Precision:** float64 for all money and R; float32 or mixed only for BitNet training, not for evaluation.

## 9. Gates G0–G4, and GPU-hours

From `gpu_plan_v2.md` §4 and the quota note in §3. Hours below are the plan's figures.

| Gate | What | Done when | GPU-hours (plan) |
|---|---|---|---|
| **G0** Metric — **DECIDED 25 Nov** | Approve the §2 metric, the §3 field split, and "34 thresholds not searched now" | Written approval (done) | documentation only |
| **G1** GPU / T4 parity | Parity gates §8 items 1–3 on frozen labels; device record | All parity checks pass; manifest saved | **~0.3 GPU-h** (plan also estimates ~1–1.5% usage) |
| **G2** Lead generation (CPU) | New *inputs*, pre-registered; currently the F-138 leads have failed | ≥ 1 candidate meets the frozen metric on train, before any sweep | CPU, no GPU-h |
| **G3** GPU sweep | §4 budget around ≤ 3 leads; Monte Carlo; BitNet + LightGBM §6 | A zone passes neighbour share and DSR > 0.95 | part of the G1–G3 total |
| **G4** Holdout once | The single chosen candidate, once, on its reserved holdout | Pre-registered pass rule met or not, reported either way | ~0.5–1% usage in the plan's table |

**G1–G3 together ≈ 3 GPU-h, about 10% of the ~30 GPU-h weekly Kaggle quota** (T4/P100; `gpu_plan_v2.md` §3). The plan's breakdown: parity ≈ 0.3 h, sweep ≈ 0.5 h, Monte Carlo ≈ 0.2 h, BitNet ≈ 2 h.

G1 and G3 are **not justified** until a new G2 lead exists. Current gate: G2 failed; GPU parked.

## 10. Honest note: signal is the bottleneck, not compute

`gpu_plan_v2.md` §3: the GPU **cannot create edge**. Every study so far (F-136..138, CRT v1, htf_stack v1/v2, and now F-141 / F-142) ran on the CPU and found nothing that survives correction. A bigger search on the same inputs raises the false-positive count; BH/DSR exist to stop that. A large GPU sweep only pays off once a lead already exists.

The timing table in `gpu_plan_v2.md` §3 gives **T4 estimates** (for example: a 250k-point sweep ~10–25 min on T4 vs ~4–6 h CPU extrapolated; payout Monte Carlo ~2–5 min vs ~2–3 h; BitNet 240 trainings ~1–2 h vs ~8–12 h). Those T4 columns are **estimates**, not measured CUDA timings on the Story 85-6 backend, and the 7.35× Kaggle figure was not rechecked. They must be labelled as estimates whenever they are repeated.

## 11. Holdouts (fixed by sir 25 Nov, `gpu_plan_v2.md` §2.7)

- **Train:** 7 windows 2024-11-21..2026-08-19 (dates reconstructed in the plan; repo dates were not found in committed files at the time). Walks are cut at 2026-08-20. F-142 used this chronology with the V4 contract; the holdout was not read.
- **Track A (CRT):** fresh forward holdout from 2026-11-21. It is usable at about **2027-02-20** (at least 3 months). Opened once.
- **Track B:** **2026-08-21..2026-11-20**, opened once, never seen so far by Track B.
- Both holdouts remain sealed. F-138 leads would compete for the same one-shot holdout only if pre-registered before it is opened; they did not pass G2.

## 12. Stop rules (`gpu_plan_v2.md` §2.10)

- Stop the study if G2 produces no pre-registered lead. Do not "search harder".
- Stop a sweep if more than 5% of points fail parity, or if the family grows past the pre-registered size.
- Stop if the usage budget for the gate is reached; report partial results.
- Never relax FM-197..200 or FM-234/235, the $90 stop, the $270 day stop, or one-trade-at-a-time to improve payout.

## Out of scope

- Staging or committing this card, or editing machine-readable 3 Nov companions.
- Starting a Kaggle or CUDA run, opening a holdout, or unparking G1/G3.
- Closing D-A or D-B.
- Any live-order path.

## Open questions

- D-A and D-B decided 26 Nov 2026 (retrain every replicate; V4); recorded on [`DC-BITNET-ROLE-GPU-01`](DC-BITNET-ROLE-GPU-01.md) §7.

## Change log

| Date (IST) | Source | Change |
|---|---|---|
| 25 Nov 2026, 10:14 IST | sir approved G0 defaults in `gpu_plan_v2.md` | Metric, field split, "34 not searched", G1 after G2, F-138-first, $59.99 per restart. That document lives outside the repo. |
| 25 Nov 2026 | G2 F-138 CPU study | Both leads fail; GPU phase parked. |
| 26 Nov 2026, 19:13 IST | sir instruction to place the GPU plan in Tradelatest, post-Claude implementation | First in-repo draft of this card, checked against `gpu_plan_v2.md`. Adds 26 Nov roles (whole-tree null, D-A open, shadow scorer, LLM), F-142 as a further no-edge result, and the 7.35× "not rechecked" citation from `execution_state_equation.md`. |

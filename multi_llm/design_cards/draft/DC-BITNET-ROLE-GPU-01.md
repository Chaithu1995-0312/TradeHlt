# DC-BITNET-ROLE-GPU-01 — BitNet role, frozen G0 metric, and GPU / tree-null boundary

| Field | Value |
|---|---|
| **ID** | DC-BITNET-ROLE-GPU-01 |
| **Status** | draft (placed in the repo 26 Nov 2026, 19:13 IST; not frozen; not staged or committed) |
| **Domain** | trading-infra / research boundary |
| **Repo path** | `multi_llm/design_cards/draft/DC-BITNET-ROLE-GPU-01.md` |
| **Companion** | [`DC-FM-GPU-02`](DC-FM-GPU-02.md) (GPU plan v2, supersedes the 3 Nov fm_gpu design) |
| **Sources** | Jarvis handoff, sir instruction, 26 Nov 2026 IST; post-Claude implementation update 26 Nov 2026 19:13 IST; `C:\Users\Hi\bitnet_services\docs\gpu_plan_v2.md` (G0 decided 25 Nov 2026 10:14 IST); `kaggle_out/g2_f138_v1/SUMMARY.md` and `PREREG.md`; working-tree `stack_staged_tree.py` and htf-stack design §11; `docs/current-findings.md` F-142 (unstaged, 26 Nov 2026 19:09 IST) |
| **Frozen** | no |
| **Tradelatest at this revision** | branch `semanticos_impl`, HEAD `70216ad83790b20989bbe786079a5fa5dfd3976a` (25 Nov 2026 10:10 IST). No commit after that HEAD. Written into this working tree only. |
| **Runtime pin** | `c7c510545f65aa26481a972034afed883d3cfae2` (`c7c51054`) — independent of current HEAD |
| **Authority** | Research never decides production policy. This card grants no live-order path and no authority to un-ABSTAIN the engine. CLAUDE.md §6.5. |

This card is longer than the usual one-screen design-card rule because it freezes a metric, records a failed G2, states roles, and lists required fixes before a run. It is still one decision unit: what BitNet is allowed to be, and under which gates, after 25–26 Nov 2026.

## Intention

A single, owner-reviewable record of:

- the G0 profitable-zone metric already approved on 25 Nov 2026;
- the G2 result that parks the GPU phase;
- the 26 Nov F-142 V4 re-run (grid and window-split staged search), which still finds no strategy;
- the look-ahead input ban;
- the runtime pins and shadow-only engine;
- the 26 Nov roles for GPU, BitNet, the live (shadow) scorer, and the LLM;
- the required fixes to `stack_staged_tree.py` before it runs, with **current status** (they have not landed);
- the two decisions that remain open for sir (D-A, D-B).

## Why a new card, not an edit of an existing BitNet doc

No committed Tradelatest document owned this material when the card was drafted. The GPU plan now also enters the repo as [`DC-FM-GPU-02`](DC-FM-GPU-02.md). The existing BitNet docs answer different questions and are left unchanged except for one cross-link at the top of the July specification:

| Path | What it is | Git (at draft) | Last commit (IST) | Why it is not the target |
|---|---|---|---|---|
| `docs/architecture/bitnet-design-specification.md` | Closest "BitNet Design Specification": a **PROPOSED** (29 Jul 2026, not accepted) move of BitNet from a six-feature CRT-embedded gate to an L3 evidence consumer / safety veto. `use_bitnet` remains false. | was clean; now has a one-line pointer to this card | `86968441`, 9 Aug 2026 10:18 IST | Different decision (spine placement and inputs). This spec remains PROPOSED. |
| `docs/governance/bitnet_qualification_protocol.md` | `BN_QUAL_V1` gate ladder for that evidence-consumer redesign. Status: OPEN at GATE-0. | clean | same `86968441`, 9 Aug 2026 10:18 IST | Governs a different proposed redesign. |
| `docs/governance/bitnet_lineage_audit.md` | Implementation truth / lineage. | clean | same `86968441`, 9 Aug 2026 10:18 IST | Audit, not a role/metric decision. |
| `docs/topics/bitnet-gate.md` | Living topic note (created 5 Jun, updated 21 Jul 2026). | clean | `9b1b5ede`, 9 Aug 2026 10:15 IST | Topic index, not the decision record. |
| `docs/implementation_plan/bitnet-cpp-specification-v1-2026-07-21.md` | BitNet.cpp platform spec; RUNTIME FROZEN; not authorised for production. | clean | `86968441`, 9 Aug 2026 10:18 IST | Implementation/platform, not G0/G2. |
| `docs/implementation_plan/make-bitnet-trained-as-abstract-shell.md` | Shadow-diagnostic-first enablement plan. | clean | `86968441`, 9 Aug 2026 10:18 IST | Older enablement framing. |
| `docs/plans/bitnet-is-the-active-adaptive-ritchie.md` | Adaptive-threshold plan; **FROZEN** 3 Jun 2026 (F-004). | clean | `b3149927`, 24 Jun 2026 23:15 IST | Explicitly not active work. |
| `configs/experimental/spec/bitnet_spec.md` | Early trading-system spec. | clean | `5897209f`, 30 Apr 2026 11:25 IST | Superseded experimental spec. |

Related, but not a BitNet design doc: `docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md` (§11 is the tree; the file is **modified, unstaged**). `src/research/study/stack_staged_tree.py` is **untracked**.

## Bridge

- [`DC-FM-GPU-02`](DC-FM-GPU-02.md) (the GPU plan in-repo) ↔ this card (BitNet role, pins, tree-fix list, open decisions).
- Combination / tree search (`stack_staged_tree`, htf-stack §11) ↔ GPU null replicates, once a G2 lead exists and the pre-run fixes land.
- BitNet as a learned stage inside that tree ↔ later shadow scoring on the PC CPU.
- LLM drafting / leak review ↔ pre-registration and null reruns (the LLM does not pick winners after seeing data).

## Decision

The calls already made, and the two that remain open, are recorded below. Placing this card in the repo does not freeze it, does not run the tree, and does not unpark the GPU phase.

---

## 1. G0 (decided 25 Nov 2026 10:14 IST) — frozen profitable-zone metric

Source: `gpu_plan_v2.md` G0 block and §1a / §2.5 / §5, now also [`DC-FM-GPU-02`](DC-FM-GPU-02.md). Sir approved all six G0 defaults.

A candidate is in the profitable zone only if **all** of the following hold on the train windows:

| Clause | Frozen rule |
|---|---|
| Sample | n ≥ 100 trades (one at a time) |
| Edge | detrended net R > 0, and it passes BH at q 0.10 inside its pre-registered family |
| Stability | detrended net R > 0 in at least 5 of the 7 train windows |
| Payout | net-of-fee payout per challenge > 0, with **$59.99 charged per challenge started (every restart)**; the refundable credit is ignored. The same must hold for the Monte Carlo median (§2.6). The 3.5% payout fee, the strict Account D simulator, one trade at a time, a $90 stop and a $270 day stop are part of this clause. |
| Zone | neighbour share ≥ 0.6 (share of ±1-step grid neighbours that also meet the edge and payout rules) |
| Deflated Sharpe | DSR > 0.95 |

Notes, kept because they are in the frozen text, not as new thresholds:

- Detrended net R = net R after costs minus the mean net R of all entries with the same trigger timeframe, direction, exit geometry and window.
- The G0 header and `PREREG.md` list DSR with the metric. In `gpu_plan_v2.md` the four numbered §1a rules do not include DSR; §2.5 states "Admit only if DSR > 0.95 **and** BH survives." The requirement is frozen either way.
- A long-only rule must beat the long-only baseline (symmetry clause in §1a rule 2).

**The 34 CRT-engine review thresholds are not searched** (`gpu_plan_v2.md` §2.3). Revisit only if a CRT candidate later passes G2.

**G1 (T4 parity) runs only after a CPU lead passes G2.** If G2 produces no lead, G1 and G3 are not justified (stop rule §2.10).

## 2. Current status (updated 26 Nov 2026 19:13 IST)

### 2.1 G2 remains failed; the GPU phase stays parked

Source: `kaggle_out/g2_f138_v1/SUMMARY.md` (25 Nov, box CPU; SHA-256 `7aed284d3f73074a775ce14ca4ede585603453687e2f9684601c22f44f7e20c7`; PC original matches). No newer G2 or Kaggle output was found under `C:\Users\Hi\bitnet_services\` (latest files there 25 Nov 2026 10:26 IST).

Both F-138 leads **FAIL G2**. Shared failing clauses: BH p = 0.68; positive detrended net R in 4 of 7 windows (need ≥ 5/7); neighbour share and DSR also miss the bars (lead a: neighbour 0/8, DSR 0.001; lead b: neighbour 1/8 = 0.125, DSR 0.108). They are not identical on payout: lead a is net-of-fee −$3.16 (35 challenges) and MC median −$44.58; lead b is +$627.83 (4 challenges) and MC median +$402.11. Lead b's payout is described in the summary as the train-period uptrend, not a selectable edge. Run 1 is void (look-ahead).

**Under stop rule §2.10, the GPU phase stays parked** until a new pre-registered lead passes G2. F-142 does not unpark it. Holdouts remain sealed.

### 2.2 What Claude completed (26 Nov 2026) — F-142, not the tree fixes

Recorded in the unstaged working-tree `docs/current-findings.md` (mtime 26 Nov 2026 19:09 IST) and `assistant_project.md` (mtime 19:10 IST). **No new git commit:** HEAD is still `70216ad8` (25 Nov 2026 10:10 IST). Other worktrees were not touched for this write.

F-142: with W1 present in every train window (stack contract `MC-STATEENTRY-STACK-XAUUSD-V4`), the **grid and the window-split staged search still find no strategy**. Figures below are copied from that findings block; they were not recomputed here.

- **Why V4.** In the V3 frames W1 was `NO_SWEEP_IN_HISTORY` in train windows 1–3 (D1 in window 4), so F-141's stage 1 tested 0 W1 contexts. Cause measured: in the corpus from 2024-05-22 the first weekly sweep is the week of 2025-08-24. With broker M15 from 2023-05-01 a 78-week W1 lead-in gives W1 features on every weekly bar of all 7 windows (52 weeks still fails window 3); D1 needed a 26-week lead-in for window 4.
- **Corpus / clock (owner-approved, 26 Nov).** Fetcher splits spans MT5 refuses in one call into 365-day pieces; new corpus `data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv` (84,390 rows; sha256 recorded in findings as `af115c901c8c…`); clock declared; 11 US holiday / early-close dates (2023-05-29 … 2024-03-29) and 2 XAUUSD broker gaps (2023-08-15, 2023-08-24) added to `dataset_integrity.session_calendar` in the active config; strict gate APPROVE; `LEAD_IN_WEEKS` W1 26→78, D1 0→26. V3 freeze kept and superseded.
- **Freeze.** `results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V4/train_freeze.json` exists (mtime 26 Nov 2026 18:17 IST). Family 195, 0 survivors. Holdout 2026-08-21..2026-11-20 reserved, not read.
- **Grid** `results/studies/stack_search/20261126T125506Z-9f91ef` (dir mtime 18:30 IST): track A 16,891 tested, 0 survivors; track B 1,216,874 tested, 344 BH survivors (6 positive, 6 meet the window rule), 0 confirmed.
- **Staged (F-141's window-split rule, 200-rotation null)** `results/studies/stack_staged/20261126T130034Z-b2dfe2` (dir mtime 18:31 IST): stage 1 track A 1,428 tests (W1 618), threshold 3.24e-3, best positive p 0.047; track B 1,896 tests (W1 856), threshold 1.41e-3, best positive p 0.0087; best positive W1 context p 0.024; 0 pass, so setup and trigger are not tested.
- **Limits recorded in F-142.** CRT engine founds 0 W1 sweeps in every window, so W1 has 0 entry units (context only); the rotation-step and day-floor notes of F-141 still apply; one horizon; train only; holdout unspent. No G001, no authority.
- **Tests recorded by that session (not re-run here):** production_configs split-brain + data_ingestion 118 passed; strict gate APPROVE 84,390 rows.

The same session left the staged-tree design (§11 / report section 12) **untouched**, waiting on these V4 frames.

### 2.3 Correction (26 Nov 19:50 IST): the tree WAS run before the fixes (F-143), and the fixes have now landed

This card said NOT RUN at 19:13 IST. In fact another session ran the tree on V4 at 19:13 IST (`results/studies/stack_staged_tree/20261126T134303Z-a02edd`, recorded as F-143: 0 pass) on the pre-fix null. The §6 fixes landed afterwards (uncommitted), and the tree, the staged search and the grid were re-run under them — see the F-142 / F-143 addenda in `docs/current-findings.md`.

#### Original text (19:13 IST, superseded)

See §6. No tree run output was found. The four (plus parent-module) pre-run fixes requested in the 26 Nov review are **NOT DONE** on this working tree.

## 3. Banned inputs (look-ahead)

Source: `PREREG.md` Amendment 1 (written before run 2). Unchanged.

These must never be model or tree inputs:

- `swing_*_centered_batch` (example columns: `swing_high_centered_batch`, `swing_low_centered_batch`) — pivot uses `rolling(center=True)`, i.e. future bars;
- `volatility_regime_global_batch` — whole-sample rank;
- `*_research_view`.

The amendment's operational rule is slightly broader than the three name patterns: **drop every input whose name contains `centered`, `batch`, or `research_view`**. Production swing/structure columns that the snapshot binds to the causal-delayed pivot (shifted by k) stay in. A primary detrended mean > +0.25R at the pre-registered horizons is a "suspect leak" flag: report it, do not admit it, until it is traced.

## 4. Runtime pins

Unchanged. Sources: `pin_manifest.json` (created 24 Nov 2026 04:31 IST), `bitnet_services/README.md`, `gpu_plan_v2.md` §2.1.

| Pin | Value |
|---|---|
| Tradelatest snapshot | `c7c510545f65aa26481a972034afed883d3cfae2` (short `c7c51054` / `c7c510545f65`) |
| Monitor | `127.0.0.1:8712` — sync HEAD vs pin; DRIFT / UNREACHABLE / NOT_PINNED forces ABSTAIN |
| Payout simulator | `127.0.0.1:8713` — Account D, Phase 1 parity with snapshot `core.firm_rules` |
| Engine | `127.0.0.1:8711` — **ABSTAIN** (reason `UNTRAINED` until a model is trained), shadow only, no order path |
| `automated_orders_allowed` | `false` (in the pinned Account D / production config). The pin's own note records this as the user's choice for this setup, not a firm-rule claim. |

Current Tradelatest HEAD (`70216ad8` on `semanticos_impl`) is **not** this pin. Services must keep using the pinned snapshot. Drift on a pinned file is fail-closed (ABSTAIN), not a silent upgrade to HEAD.

## 5. Roles (agreed 26 Nov 2026, sir instruction / Jarvis handoff)

Unchanged as roles. F-142 does not alter them. See also [`DC-FM-GPU-02`](DC-FM-GPU-02.md).

**(a) GPU.** The GPU runs the combination search together with the whole-tree rotation null, **re-running all stages in every replicate**. It does not create edge, pick a winner, or promote a candidate. It does not run while the GPU phase is parked (no G2 lead).

**(b) BitNet** is a learned stage inside the tree. How it is trained relative to the null is **OPEN** — see decision D-A. BitNet does not set production policy and does not search the 34 CRT-engine thresholds.

**(c) After a candidate passes the frozen metric and the later gates (G1/G3/G4 as applicable), BitNet becomes the live scorer in shadow mode on the PC CPU.** It retrains monthly and is drift-monitored. "Live scorer" here means shadow / advisory only: the engine path stays ABSTAIN with `automated_orders_allowed=false` until a separate, explicit owner decision changes that pin. Passing research does not flip the engine by itself.

**(d) The LLM** proposes and pre-registers trees, reviews code for leaks, and explains signals. It **never picks winners after seeing data**. Any post-hoc idea is a new branch and requires a null rerun (and a new pre-registration). The LLM is not a ranking authority.

## 6. Required fixes before `stack_staged_tree.py` runs — status after Claude's session

Line references were re-checked on the PC working tree (`D:\Tradelatest`, `semanticos_impl`, HEAD `70216ad8`) at 19:11 IST on 26 Nov 2026. There is **no commit hash** for these fixes: they are not in any commit, and the working-tree lines are unchanged from the 18:28 IST draft. The tree files remain **untracked** (`src/research/study/stack_staged_tree.py` mtime 26 Nov 17:41 IST; tests 17:42 IST). `src/research/study/stack_staged.py` is modified from HEAD but its mtime is 25 Nov 12:18 IST and still contains the pre-fix code.

This session did **not** re-run the tree tests.

| # | Required change | Status | Evidence |
|---|---|---|---|
| 1 | Track A minimum rotation offset must be **at least 5 days of wall-clock time**, not 1 CRT row. | **DONE 26 Nov 19:38 IST** (uncommitted): `stack_staged.min_row_shift` + `rotation_shifts` draw k in [k_min, m − k_min]; too-short pools recorded as `rotation_infeasible`. Track B also folded into [k_min, n − k_min] (a 25-day shift on a 25-day window wrapped to 0 before — found by the new test). Was: | `src/research/study/stack_staged.py:57` is still `out[("A", T, k, d)] = rng.integers(1, m, rotations) if m > 1 else np.zeros(rotations, int)`. Track B already draws `SHIFT_DAYS = (5, 25)` at lines 39 and 53–54. (Not `scripts/research/stack_staged.py`, whose lines 56–57 only read `frames_report.json`.) No commit. |
| 2 | Track B should use **about 75 M15 bars per calendar day**, not 96. | **DONE** (uncommitted): `BARS_PER_DAY` removed; `stack_staged.bars_per_day` measures bars per UTC day with bars, per window, recorded in the run summary. Was: | `src/research/study/stack_staged.py:42` is still `BARS_PER_DAY = {"M15": 96, "H1": 24}`. The ~75 (also recorded in F-141 as about 74–76) figure is in the htf-stack design §10.2 / F-141 wording correction. No commit. |
| 3 | Replace `nan_to_num` with a **validity mask** and **float64**, including the parent module at `:141` / `:150`. | **DONE** (uncommitted): validity mask + float64 in `stack_staged._eval` / `_block`, `stack_staged_tree._Rows` / `_tree` / final pass, and (owner choice) the `stack_search` grid and `_cluster_test`. Was: | `src/research/study/stack_staged_tree.py:62` is still `self.x = np.nan_to_num(cd["x"].to_numpy(float)).astype(np.float32)`. Same pattern still at `stack_staged.py:141` and `:150`. No commit. |
| 4 | **Assert that `entry_kind` is known at `entry_ts`.** | **DONE** (uncommitted): `stack_search.walk_rows_frame` raises `StackSearchError` when a row's event time ≠ its entry bar time. It holds by construction today (`extract.py` emits each kind at its own event's bar); the check makes it mechanical. It does not detect a clock offset shared by events and bars. Was: | No such assert exists. The tree still reads `cd["entry_kind"]` at `stack_staged_tree.py:60-61` and uses it as the stage-3 mask. Canonical extract name remains `REJECTED_AT_CONFIRMATION` (`extract.py:28`). No commit. |
| 5 | Add a **null calibration test**: noise should pass about 10% of the time (`NULL_ALPHA = 0.10`). | **DONE** (uncommitted): `tests/research/test_stack_null_calibration.py`, 100 noise replicates × 40 rotations: tree 7/100, staged stage-1 track A 10/100, track B 11/100 (measured 26 Nov). Was: | `tests/research/test_stack_staged_tree.py` (89 lines, mtime 26 Nov 17:42 IST) still has only the original three tests (planted edge passes; no edge gives no final pass; W1 gap recorded). There is no noise-pass-rate test. Earlier session recorded those 3 tests passing in 0.9 s when the tree was first written; that is not a calibration result, and the tests were not re-run here. |

Until these land, the tree remains IMPLEMENTED; NOT RUN, even though V4 frames and a train freeze now exist (F-142).

## 7. Open decisions (sir)

**DECIDED 26 Nov 2026 (sir, in the Claude session):** D-A = **retrain BitNet in every null replicate**; D-B = **V4 frames**. D-A implements nothing yet: the tree has no learned stage, and a per-replicate BitNet fit is GPU-scale work, parked behind G2. The text below is kept as the record of the trade-offs.

| ID | Decision | Status | Neutral trade-offs / updated facts |
|---|---|---|---|
| **D-A** | BitNet training vs the null: **retrain in every null replicate**, or **train once on a separate window split**. | **DECIDED: retrain every replicate** | *Retrain every replicate:* the null includes the fitting procedure, so training and stage selection are charged together. That is the stricter reading of "re-running all stages in every replicate" once BitNet is a learned stage. Cost is much higher (a train per rotation, 200 rotations in the current rule). Unstable fits make the null noisier. *Train once on a separate split:* cheaper, and training data can be kept off the windows the tree tests. The null then does not include training variance; a model that overfits its own split can still look stable under a frozen scorer. The split itself must be pre-registered and must not leak into the tree windows. |
| **D-B** | **V4 frames** vs **V3 frames with the W1 gap** (htf-stack design §11.2) for the **tree** run. | **DECIDED: V4** | *Updated facts (F-142), not a decision:* V4 is no longer blocked on a clock declaration or a missing train freeze. The V4 freeze and frames exist; the grid and the window-split staged search have already been run on them and passed nothing (see §2.2). The tree itself has still not been run on V4 or on V3. The pre-run fixes in §6 are still required before either run. Waiting for V4 is now a choice about which frames the tree uses, not a wait for the contract to exist. Running the tree on V3 would still start with the recorded W1 gap in windows 1–3; F-142 already answers the grid/staged question on V4, including W1 context. |

No default is assumed. Either choice, once made, is pre-registered before the tree run.

## Out of scope

- Staging or committing this card, or any other repo file.
- Implementing the five fixes, starting a tree run, opening a holdout, or starting a GPU/Kaggle job.
- Changing `automated_orders_allowed`, un-ABSTAINing `:8711`, or giving research a production-policy role.
- Rewriting the July BitNet architecture / qualification / cpp documents (one cross-link only).
- Searching the 34 CRT-engine thresholds.
- Ranking or promoting a candidate after seeing data.
- Closing D-A or D-B.

## Open questions

- D-A and D-B, table above (the only owner decisions this card waits on).

## Change log

| Date (IST) | Source | Change |
|---|---|---|
| 26 Nov 2026, 18:28 IST | Jarvis handoff, sir instruction | First draft of this card (box only). Records G0, the frozen metric, the F-138 G2 failure and parked GPU phase, the look-ahead ban, runtime pins, the 26 Nov roles, required pre-run fixes, and open decisions D-A and D-B. |
| 26 Nov 2026, 19:13 IST | post-Claude implementation | Status update after inspecting `D:\Tradelatest` (branch `semanticos_impl`, HEAD still `70216ad8`). Claude's completed work is F-142 (V4 corpus/clock/freeze, grid and window-split staged re-run, still no strategy), not the tree pre-run fixes. All five fix rows marked **NOT DONE** with working-tree file:line evidence; no commit hash. D-A and D-B remain OPEN; D-B facts updated because V4 is now available. GPU phase still parked. Card placed at `multi_llm/design_cards/draft/DC-BITNET-ROLE-GPU-01.md`. Companion GPU plan: `DC-FM-GPU-02`. |

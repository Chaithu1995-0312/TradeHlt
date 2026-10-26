reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below are supported by file reading; runtime reproduction and impact on existing artifacts are **UNVERIFIED**.

## PACKET B-0241#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/build_all.py:379` | Reuses checkpoints based on their arm/N/verdict or flags/representation fields, without checking their input identity. A fully cached N bypasses `load_batch` altogether. | Resume only work belonging to the same input dataset and arm role; reject or recompute incompatible checkpoints. | Build into directory O from dataset A, then call `build_all(ic002_dir=B, out_dir=O, resume=True)`. Old results are reused even if B contains different trajectories. | Med | 100 | Record input hashes and role in each completed unit and validate them before reuse. |

**Need to see**
- Resolved by reading: imports/constants and helpers above line 309, including `_planned_units`, `_arm_complete`, `_c_complete`, `_load_arm`, `_load_c`, and checkpoint/status writers.
- Resolved by reading: function tail at lines 659–672.
- **Snapshot drift:** packet line 607 reads `G4_T`, whereas `run_arm_t` returns `G4`. That supplied snapshot would print `None` for Arm T’s G4. The current repository reads `G4` correctly at that location; this is a **STALE / LEGACY ARTIFACT**, not an outstanding current-source defect.
- Whether existing checkpoints actually mix input identities is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0241#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/build_all.py:641` | Pins only `trajectories_N*.npz`. The accompanying metadata JSONL, which supplies timestamps, trade IDs, entry indices and outcomes, is omitted. | Identify all inputs that determine the reported results and assignments. | Keep the NPZ unchanged but change metadata timestamps or outcomes. The chronological split or reported outcome statistics can change while `ic002_pins` remains identical. | Med | 100 | Pin both the NPZ and its metadata JSONL for each N, and retain the identities associated with computed units. |

**Need to see**
- Resolved by reading: definitions of `lines`, `planned`, `prog`, `program_verdict`, `report`, and default paths in the preceding function window.
- Resolved by reading: `load_batch` at `src/research/ic002_entry_evolution/io_util.py:115`; it reads both files.
- Historical artifact reproducibility is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0242

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/build_all.py:118` | Publishes valid `shapes.json` before writing assignments. `_arm_complete` accepts that JSON without checking assignment existence or completeness, including for non-INSUFFICIENT results. | Treat an arm as complete only after all required artifacts have been successfully committed. | Terminate the process after `shapes.json` is written but halfway through `assignment.jsonl`. Resume skips the arm and leaves truncated assignments. | Med | 100 | Write artifacts through temporary files and publish a completion marker last; validate required assignments before skipping an arm. |

**Need to see**
- Resolved by reading: `_arm_complete` at `build_all.py:60`, whose docstring describes assignments as optional for INSUFFICIENT but whose implementation never checks assignments.
- Resolved by reading: `_pam`, `_silhouette_precomputed`, DTW helpers, frozen constants, and the trajectory loader.
- Actual interrupted artifacts on disk are **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0243

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/continuum.py:71` | Determines `DISCRETE_HINT` from a silhouette rounded to four decimals, while `CONTINUUM_NOTE` uses a Boolean computed from the unrounded silhouette. | Apply both threshold decisions to the same unrounded values. The preregistration separates silhouette `< 0.05` from `>= 0.05`. | Both representations have cumulative variance ≥ 0.50 and maximum silhouette `0.04999`. Both continuum predicates pass, but the reported silhouette rounds to `0.05`, also enabling `DISCRETE_HINT`. | Med | 100 | Preserve raw values or explicit threshold predicates for decisions; round only presentation fields. |
| 2 | `src/research/ic003b_sequence_geometry/continuum.py:24` | Runs `StandardScaler.fit_transform` before checking for insufficient dimensions or samples. Empty input raises before the intended diagnostic return. | Detect empty input before fitting and return an explicit insufficient-data diagnostic. | `run_arm_c(np.empty((0, 60)), np.empty((0, 105)))`. | Med | 99 | Check the input shape before scaling or PCA. |

**Need to see**
- Resolved by reading: `schema.py`, which sets `CONTINUUM_MAX_SIL = 0.05`.
- Resolved by reading: the IC-003B experiment definition, which states the continuum/discrete threshold conditions.
- Resolved by reading: installed scikit-learn source; its scaler validation requires at least one sample.
- Both example executions remain **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0244

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | **no findings** established against the declared heuristic formulas. | — | — | — | — | — |

**Need to see**
- Resolved by reading: `CONV`, scalar helpers, broker-clock functions, and the K23 preregistration.
- **DOCUMENTATION GAP / TruthConflict:** preregistration §3 explicitly defines heuristic #8 medians over all emitted bars; §5 also says they are fitted on discovery only. The implementation follows the explicit all-bars formula. This contradiction does not establish an implementation defect.
- **DOCUMENTATION GAP / TruthConflict:** the preregistration promises outputs in `[0,1]`, but its exact #13 formula can produce negative values when `bb_position` lies outside `[0,1]`. The feature pipeline computes that position without clipping (`src/features/feature_pipeline.py:670`), and the heuristic implements the declared formula. The intended resolution needs a contract decision.
- Values in the frozen K23 matrix, and whether either ambiguity affected its results, are **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0245

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/k23_table/table.py:62` | Calls `np.quantile` even when a continuous heuristic has no finite discovery observations. There is no insufficient-data branch. | Handle a heuristic with no usable discovery observations explicitly, preserving the remaining review table and recording the limitation. | All discovery values of `h17` are NaN, or the discovery mask is empty. The quantile input is empty. | Med | 99 | Check the finite discovery population before computing quantiles and emit an insufficient-data diagnostic. |
| 2 | `src/research/k23_table/table.py:205` | Indexes the eligible-cell ordering even when it is empty. With fewer than five eligible cells, it also repeats selected cells. | Handle zero eligible cells explicitly and select distinct cells up to the number available. | `disc_df["eligible"]` is entirely false: `order` is empty, but the default five picks still index it. With one eligible cell, the same cell is tested five times per delta. | Med | 100 | Return an explicit unavailable/failed gate result when eligibility is empty; otherwise cap selection at `min(n_cells, len(order))`. |

**Need to see**
- Resolved by reading: heuristic column definitions, discovery/holdout tables, `_boot`, and the preregistered eligibility floors.
- Caller behavior for empty populations and interpretation of gate results is **UNVERIFIED**; no run was performed.
- The exact NumPy exception for an empty quantile input is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

## PACKET B-0246

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/k23_table/table.py:90` | Unconditionally takes the maximum block ID. An empty partition has no maximum, so bootstrap construction fails before insufficiency can be represented. | Handle an empty partition explicitly and let the table report insufficient data. | For `split_masks(100)`, discovery ends at 70 and holdout starts at 166, leaving no holdout bars. Passing those holdout positions into `Partition` reaches `bi.max()` on an empty array. | Med | 100 | Detect empty bars before block construction and propagate a structured insufficient-partition result through table generation. |

**Need to see**
- Resolved by reading: `_block_ids`, `episode_ids`, `split_masks`, and holdout tier requirements.
- An external caller guarantee that partitions are always nonempty is **UNVERIFIED**.
- Runtime reproduction is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

---
📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of T-grok-314, B_batch27  
Decision/Output: Reviewed all seven packets; reported source-supported findings, snapshot drift, and contract gaps.  
Belief Update / ROI / Goal: Goal: reliable review. Belief: input identity and boundary handling need attention. Action: return findings for separate implementation authorization.  
Open Questions: Runtime effects and historical artifact impact remain UNVERIFIED.  
Next Step: Review findings; no repository log was written under the read-only instruction.  
---

STATUS: DONE

checked: 2026-10-26

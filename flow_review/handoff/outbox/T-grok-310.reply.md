reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below are established by source inspection; execution results and occurrence in existing research artifacts remain **UNVERIFIED**. KNOWN items are excluded.

## PACKET B-0214

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/visual_crt_prior.py:87 | Passes unknown trend bias into `_agree`. `_tb_sign(None)` returns `None`, but `_agree("long", None)` returns `False`, admitting the observation into the disagree cell. | Enforce the frozen object's requirement that PRIMARY observations have trend bias in `{+1, −1}`. | A detected long entry joins a label with finite MFE and missing `features.trend_bias`. It becomes a disagreement observation rather than being excluded. | Med | 100 | Exclude unknown bias before agreement classification; make `_agree` return `None` for unknown bias. |
| 2 | src/research/evidence/visual_crt_prior.py:48 | Accepts NaN/infinite outcomes through `_as_float_y` and subsequently retains them in unit rows. `_arm_cells` excludes only `None`, so non-finite values count toward cell sizes and enter means. | Enforce the frozen unit's finite `y_mfe_r` requirement and admit only finite observations into outcome statistics. | A joined entry has `y_mfe_r="NaN"` and valid trend bias. It counts toward the gate's sample threshold and contaminates its mean. | Med | 100 | Validate finiteness before admitting PRIMARY rows; validate time labels separately for the T gate. |

The eligibility requirements are explicit in `docs/research/visual_crt_prior_object.md`. Supporting behavior was checked in `magnitude_prior.py:34`, `magnitude_prior.py:46`, `queries.py:78`, and `visual_crt_prior.py:123`.

**Need to see**

- Whether the actual clean-label population contains missing bias or non-finite outcomes, and which recorded results they affect: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: CONFIRMED DEFECT**

## PACKET B-0215

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/exit_grid.py:102; src/research/exit_grid.py:149 | Stores cells using the original numeric representation, while incumbent lookup uses floating-point constants. `_cell_key(1, 2)` is `"1x2"`; the incumbent lookup requests `"1.0x2.0"`. | Recognize numerically identical SL/TP geometry as the same cell so incumbent comparison remains available. | Sweep and pool with `sl_grid=(1,)`, `tp_grid=(2,)`, and measurable entries. The incumbent geometry exists, but `verdict` reports its expectancy and `max_recoverable_E` as `None`. | Med | 100 | Normalize numeric cell keys consistently when writing and looking up cells. |

`_cell_key` was inspected at `exit_grid.py:108`. The CLI preserves JSON grid element types; its default configuration currently uses floating-point values, so this example does not establish a failure in the default run.

**Need to see**

- Whether any existing run used integer-valued grid axes: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: CONFIRMED DEFECT**

## PACKET B-0216

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

For available finite inputs, the four calculations match the formulas stated in the packet. `min_achievable_cost` was also inspected.

**Need to see**

- The intended classification for absent or invalid evidence. For example, `ceilings([], {}, widest_sl=3.0, bps=12.0)` follows the source path to null quantities and `"ENGINEERING"`. The supplied contract does not establish whether this should instead reject input or return an unknown regime. Its correctness is **UNVERIFIED**; it is not reported as a confirmed defect.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: INSUFFICIENT EVIDENCE**

## PACKET B-0217

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/experiment_spec.py:96; src/research/experiment_spec.py:196 | Constructs `versions` as an ordinary mutable dictionary and reads its current contents during canonicalization. Frozen dataclasses do not freeze that dictionary. | Preserve the declared immutable execution specification, including nested model selection and its provenance identity. | Construct an explicit spec with `versions={"rr": ("v1",)}`, record its hash, then assign `spec.model_selection.versions["rr"] = ("v2",)`. The same spec now canonicalizes and hashes differently. Clearing the dictionary also bypasses the construction-time non-empty check. | Med | 100 | Snapshot versions into an immutable mapping with immutable values during construction, covering both direct and dictionary construction. |

The immutability contract appears in the module and `ExperimentSpec` docstrings. The existing immutability test only attempts assignment to `experiment_id`; it does not exercise nested mutation. Test execution is **UNVERIFIED**.

**Need to see**

- Whether callers mutate model selections after construction and whether recorded provenance has been affected: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: CONFIRMED DEFECT**

## PACKET B-0218

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/forensics.py:80; src/research/forensics.py:85; src/research/forensics.py:129 | Classifies the loss mechanism using unrounded net R, then derives sequence wins/losses from net R rounded to six decimals. A small positive result can therefore be both a `"winner"` and a sequence loss. | Use a consistent win/loss decision across forensic attribution and sequence statistics. | Gross R `1.2`, entry approximately `999.9996666667`, risk distance `1`, and 12 bps cost produce net R approximately `0.0000004`. `_classify` returns `"winner"`, stored net R becomes `0.0`, and sequence processing increments the loss streak. | Med | 99 | Preserve full-precision net R for decisions, or calculate one shared result classification before display rounding. |

The arithmetic path was checked against `CostModel.net_rr` and `cost_r`. The same stored rounded values feed result grouping and clustering.

**Need to see**

- Whether existing records contain results close enough to zero to trigger the inconsistency: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: CONFIRMED DEFECT**

## PACKET B-0219

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/forensics.py:243 | Documents a nearest-rank percentile but calculates a linearly interpolated percentile using `(n−1) × p/100`. | Establish and document the intended percentile estimator consistently. The supplied evidence does not establish that the numerical implementation should change. | `_pctl([1.0, 10.0], 50)` calculates `5.5`; the documented nearest-rank estimator selects `1.0`. Timing percentiles can consequently describe fractional bars. | Low | 100 | If interpolation is intended, correct the docstring. If nearest-rank is required, implement that estimator and review affected outputs. |

**Need to see**

- An authoritative estimator requirement beyond the conflicting docstring and implementation. Which estimator is intended remains **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues reported.

**Disposition: DOCUMENTATION GAP**

---

📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of B_batch23  
Decision/Output: Reviewed all six packets; returned findings and evidence limits without file changes or execution.  
Belief Update / ROI / Goal: Goal: identify source-supported contract violations. Action: investigate reported cases in a separately authorized implementation task.  
Open Questions: Artifact prevalence and undefined policy choices remain UNVERIFIED.  
Next Step: Adjudicate findings before remediation.

STATUS: DONE
checked: 2026-10-26

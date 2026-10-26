reviewer: codex (read-only fallback while Grok balance was exhausted)

Static review only: no files were changed and no tests or scripts were run. Findings below are supported by source reads; runtime reproduction and occurrence in recorded research runs are **UNVERIFIED**.

## PACKET B-0234

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No demonstrated semantic defect for the caller’s binary-label inputs. | — | — | — | — | — |

**Need to see:** None. Caller and `TrajectoryBatch` context were read. Runtime behavior remains **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET B-0235

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic002_entry_evolution/evaluate_separation.py:187` | Fits models before checking OOS sufficiency at line 216. Only a completely empty batch is guarded; empty splits and single-class IS data reach scaler/logistic fitting and raise. | Return a structured insufficient-data result before fitting when splits cannot support evaluation or IS has fewer than two classes. | One trajectory; or 2,000 trajectories whose IS labels are all zero. The function cannot reach its intended verdict handling. | Med | 100 | Validate split sizes and IS class diversity immediately after splitting. |
| 2 | `src/research/ic002_entry_evolution/evaluate_separation.py:131` | Uses ordinary `KFold(shuffle=False)` for the documented internal time-ordered selection. Earlier validation folds are trained using later IS observations. | Preserve chronology within tuning folds if selection is intended to simulate forward evaluation. | With 90 chronological IS rows and alternating labels, the first fold trains on rows 30–89 and validates on rows 0–29. | Med | 100 | Use expanding-window time splits and retain the class-diversity guards. This is internal look-ahead; the outer OOS partition remains separate. |
| 3 | `src/research/ic002_entry_evolution/io_util.py:134` | Takes labels and entry indices from JSONL while taking features from NPZ, without checking them against the NPZ’s saved labels/indices or validating row alignment. | Reject inconsistent batch components before pairing features with outcomes. | A metadata file from another batch has the same row count but reversed entry order; evaluation silently associates feature rows with different labels and timestamps. | Med | 100 | Validate row counts, shapes, and metadata labels/entry indices against the arrays saved in NPZ. Add a shared batch identity for stronger pairing. |

**Need to see:** None for these findings. `save_batch`, `TrajectoryBatch`, and the installed `KFold` implementation were read. Whether existing artifacts contain misalignment is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET B-0237

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No demonstrated semantic defect in the Markdown renderer or chunked SHA-256 calculation. | — | — | — | — | — |

**Need to see:** None. Imports and caller result shapes were inspected. The inferred call-chain edges are not evidence that `_write_library_md` invokes `sha256_file`. Generated output and digest correctness were not executed and remain **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET B-0238

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003_shapes/build_library.py:224` | Gates G3 using the median OOS centroid distance, while publishing the result as `mean_z_per_shape`. A minority of very distant OOS members can disappear from this statistic. | Apply the preregistered OOS **mean** centroid-distance requirement. The requirement appears in `h-ic003-shape-library-preregistration.md:160`. | For a shape with IS center-distance location 1 and scale 1, OOS distances comprising 60 values of 1 and 40 values of 101 yield median z=0, but mean z=40. | Med | 99 | Compute the specified mean-distance statistic. Preserve the existing median statistic separately as a diagnostic if useful. |
| 2 | `src/research/ic003_shapes/build_library.py:170` | Calls silhouette scoring after `_select_k` returns a default k even when every candidate produced only one distinct label. The final scorer then raises instead of returning a failed library verdict. | Handle degenerate geometry as a structured failure. | At least 100 trajectories whose flattened paths are identical, including paths made identical by nonfinite-to-zero sanitization. | Med | 100 | Return a no-valid-clustering result from `_select_k`; validate label counts before final silhouette scoring, including subsampled labels. |
| 3 | `src/research/ic003_shapes/build_library.py:115` | Unconditionally loads the batch. Missing artifacts raise and terminate the entire multi-N build. | Produce `INSUFFICIENT` for missing IC-002 artifacts, as specified in `h-ic003-shape-library-preregistration.md:168`, and allow other horizons to be reviewed. | N=4 artifacts exist, but `trajectories_N16.npz` or its metadata file is missing. | Med | 100 | Check both required batch files and return a reasoned `INSUFFICIENT` result for missing inputs. Keep corrupt-input errors explicit. |

**Need to see:** None for these findings. The preregistration, source, and installed silhouette label-count guard were read. Recorded verdict impact and example execution are **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET B-0239

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/cluster_euclid.py:176` | Calculates `z_mean` using the **median** OOS distance. It therefore evaluates a median shift rather than the required mean z. | Use the OOS mean z with the specified robust IS location/scale. `h-ic003b-sequence-geometry-preregistration.md:143` explicitly requires mean z ≤2 per shape. | IS location 1 and scale 1; 60 OOS distances equal 1 and 40 equal 101. Current z=0; mean z=40. | Med | 100 | Average the OOS standardized distances, or equivalently standardize their mean using the fixed IS location/scale. |
| 2 | `src/research/ic003b_sequence_geometry/cluster_euclid.py:140` | Calls silhouette scoring without validating the final label count, although `_select_k` falls back to its initial k when every candidate collapses to one label. | Return a structured geometry failure when no valid clustering exists. | `X` has 100 identical rows with matching metadata lengths. The IS-size guard passes, but silhouette scoring receives one distinct label. | Med | 100 | Propagate a no-valid-k result and guard the final full/subsampled silhouette label count. |

**Need to see:** None for these findings. `nearest` is defined locally and was inspected. The `path_summary_matrix` docstring’s “per dim” ordering wording differs from its statistic-block layout; no inspected caller established that this causes incorrect behavior, so it is not reported as a bug. Runtime reproduction is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET B-0240

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic003b_sequence_geometry/build_all.py:251` | Declares an S/T unit completed using `_arm_complete`, which checks only identifying fields and a verdict in `shapes.json`. It does not require completed assignments. The writer saves `shapes.json` before writing assignments. | Distinguish a fully persisted unit from work interrupted between its artifact writes. | The process is killed after a valid non-`INSUFFICIENT` `shapes.json` is written but before `assignment.jsonl` is complete. Inventory marks the unit completed, and resume skips rebuilding it. | Med | 100 | Publish a completion marker after all artifacts finish, and require it during inventory/resume. Validate required assignment completeness; exempt genuinely `INSUFFICIENT` units. |
| 2 | `src/research/ic003b_sequence_geometry/build_all.py:280` | Writes fixed claims that N=16 DTW is unfinished, with a fixed remaining ETA at line 285, regardless of the inventory or requested horizons. The ETA is written even when a custom note is supplied. | Derive factual pause metadata from pending units, or leave it unspecified. | `primary_N=(4,)`, `diagnostic_N=()`, with all requested units complete; the checkpoint still claims unfinished N=16 DTW and 3–4 hours remaining. | Low | 100 | Generate notes from `pending`; omit unsupported duration estimates and claims about a particular horizon. |

**Need to see:** None for these findings. Completion predicates, artifact write order, checkpoint writers, and resume decisions were read. An actual interrupted-write reproduction and any affected existing checkpoint are **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

---

📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of batch26  
Decision/Output: Reviewed all six packets; delivered findings in this response. No files changed; no tests or scripts run.  
Belief Update / ROI / Goal: Source inspection identified evaluation guards, temporal tuning, mean-versus-median gates, and checkpoint completeness as review concerns.  
Open Questions: Runtime reproduction and impact on recorded artifacts remain UNVERIFIED.  
Next Step: Adjudicate findings before any separately authorized implementation.

STATUS: DONE

checked: 2026-10-26

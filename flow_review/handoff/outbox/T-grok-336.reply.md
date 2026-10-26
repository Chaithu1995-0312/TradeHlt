reviewer: codex (read-only fallback while Grok balance was exhausted)

Review completed by file reading and search only. No files were changed; no tests or scripts were run. Examples below are static counterexamples; runtime reproduction is **UNVERIFIED**.

## PACKET B-0403

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/zone_mapping/rare_zone_context_filter_eval.py:420–424 | Renders calibration only for K=5 and only for ALL, RANGE and SWEEP. Other computed horizons and residual contexts disappear from Markdown. | Report the requested calibration horizons and contexts, or explicitly identify the report as a restricted selection. | Evaluate with `K_values=(3,)`: calibration exists in `by_K["3"]`, but Markdown contains an empty K=5 calibration section. An EXPANSION context at K=5 is also omitted. | Med | 99 | Iterate over available horizons and contexts, with headings matching the selected data. |

**Need to see:** None for this finding; the evaluator and CLI confirm configurable horizons.

**High-issue pytest tests:** None required; no High findings.

## PACKET B-0404

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/zone_mapping/rare_zone_context_filter_eval.py:259–262 | Requires both false-positive counts to be positive before applying a zero-cell correction. Consequently, zero-FP comparisons return no odds ratio. It also adds 0.5 when every cell is positive, changing the ordinary odds ratio unnecessarily. | Apply the stated Haldane–Anscombe correction when a contingency cell is zero; otherwise calculate the ordinary odds ratio. | SWEEP `(TP=2, FP=0)`, RANGE `(TP=1, FP=1)` returns `None`, although correction makes the ratio finite. With `(2,1)` versus `(1,2)`, it returns approximately 2.778 instead of the uncorrected 4. | Med | 99 | Check that both contexts have observations, then conditionally correct zero cells. |
| 2 | src/research/zone_mapping/rare_zone_context_filter_eval.py:175–182 | Uses zero-based boundary indices with inclusive comparisons, shifting observations into the lower buckets. Even three distinct scores leave the high tercile empty. | Form approximately equal thirds for distinct scores and define a tie policy. | Scores `[0.1, 0.2, 0.3]` produce bucket counts `(2,1,0)` instead of `(1,1,1)`. | Med | 99 | Use rank-based partitioning or quantile boundaries with consistent indexing and comparison rules. |

**Need to see:**

- The intended policy for signals whose forward K-bar window extends beyond the available stream. The implementation counts unmatched signals as false alarms; whether terminal observations should instead be censored is **UNVERIFIED**.
- No additional code is needed for `_mean`; its local implementation is present.

**High-issue pytest tests:** None required; no High findings.

## PACKET B-0405

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/zone_mapping/rare_zone_detection_eval.py:425–430 | Converts unavailable random-baseline means and standard deviations into numeric zeros, presenting missing measurements as measured results. | Preserve unavailable statistics as unavailable, or reject an evaluation with no baseline trials. | An evaluation with `n_random_trials=0` supplies `precision_mean=None`, `recall_mean=None` and corresponding standard deviations `None`; Markdown prints `0.000±0.000`. | Med | 100 | Format `None` as `—` and retain the trial count. Validate trial counts upstream as appropriate. |

**Need to see:** None. Reading `evaluate_all_detectors` confirms that zero trials can produce this input.

**High-issue pytest tests:** None required; no High findings.

## PACKET B-0406

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/zone_mapping/rare_zone_detection_eval.py:177 | Reports the upper middle lead time as the median for even-sized samples. | Calculate the conventional sample median, averaging the two middle values for an even sample. | Signals at indices 1 and 10, DISPLACEMENT starts at 2 and 13, and K=3 produce leads `[1,3]`. Reported median is 3; conventional median is 2. | Med | 99 | Use a conventional median calculation or explicitly name and document an upper-median convention. |
| 2 | src/research/zone_mapping/rare_zone_detection_eval.py:334–339 | Substitutes zero for missing random-baseline means when calculating precision and recall deltas. | Leave comparisons unavailable when the baseline was not measured, or reject invalid trial counts. | With `n_random_trials=0` and rare precision/recall both 1, baseline means are `None`, but both deltas become 1. | Med | 100 | Require a positive trial count or propagate `None` into baseline-dependent comparisons. |

**Need to see:**

- The terminal-window censoring policy described under B-0404; its intended treatment remains **UNVERIFIED**.
- No additional code is needed for the unresolved `_mean`; the local helper is visible.

**High-issue pytest tests:** None required; no High findings.

## PACKET B-0407

**No findings.** No additional semantic discrepancy was identified in `fa_char_to_markdown` for the report structure produced by its caller.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

**Need to see:** None for the formatter’s inspected input contract. Runtime rendering remains **UNVERIFIED**.

**High-issue pytest tests:** None required; no High findings.

## PACKET B-0408

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/zone_mapping/rare_zone_fa_characterization.py:124–125 | Adds `EXPANSION_AFTER_DISP` whenever both states occur anywhere in the path, without checking their order. | Require an EXPANSION occurrence after a DISPLACEMENT occurrence before asserting that temporal relationship. | Path `["EXPANSION", "RANGE", "SWEEP", "DISPLACEMENT"]` receives `EXPANSION_AFTER_DISP`, although its only expansion precedes displacement. | Med | 99 | Check ordered occurrences, or rename the tag to express co-occurrence. |
| 2 | src/research/zone_mapping/rare_zone_fa_characterization.py:150–152, 215–224 | Unconditionally adds the evolution tag `REACHED_DISPLACEMENT` for a TP, even when its displacement lies outside the requested follow window. No relationship between K and follow is validated. | Keep detection-horizon evidence separate from follow-window evolution, or require `follow >= K`. | Rare entry at t=1, `K=5`, `follow=1`, RANGE at t=1–2 and DISPLACEMENT starting at t=5: the extracted path contains only RANGE, but its primary evolution becomes `REACHED_DISPLACEMENT`. | Med | 98 | Preserve `TP_DISPLACEMENT_IN_K` as detection metadata; derive evolution tags from the observed path, or validate the horizon relationship. |

**Need to see:**

- The intended treatment of shortened follow windows at stream end. `extract_crt_path` explicitly caps the path, but aggregates do not distinguish complete and shortened observations. Whether exclusion or censoring is required is **UNVERIFIED**.
- No additional code is needed for `_agg`; its local implementation is present.

**High-issue pytest tests:** None required; no High findings.

---
📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of B_batch49  
Decision/Output: Reviewed all six packets; findings and unresolved policies reported above.  
Belief Update / ROI / Goal: Static review identified calibration, statistical reporting and evolution-tag inconsistencies; execution remains UNVERIFIED.  
Open Questions: Terminal detection and follow-window censoring policies.  
Next Step: Adjudicate findings before any separately authorized implementation.  
---

STATUS: DONE

checked: 2026-10-26

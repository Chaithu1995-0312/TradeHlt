reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were edited, created, or deleted; no tests or scripts were run. Findings below follow from source inspection. Runtime reproduction and effects on recorded results are **UNVERIFIED**.

## PACKET B-0347

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/state_entry/evaluate.py:142 | Silently drops a template when the randomly drawn bar has nonpositive ATR, then compares the mean of the remaining controls against the entire cell. This can change the declared direction/hour/stop-distance matching. | Preserve the matched population, or mark a draw incomplete rather than comparing different populations. | Two templates from different hours; the first hour’s selected bar has ATR=0, while the second produces a valid control. The seed is judged using only the second template. | Med | 98 | Build eligible positive-ATR pools before sampling; require one valid control outcome per template, otherwise mark the seed unavailable. |

**Need to see:** None for the finding. Frequency and effect on existing measurements are **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

## PACKET B-0348

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/structural_asymmetry.py:49 | Converts invalid ATR to NaN, but subsequent `max`/`min` operations retain their initial zeros and barrier comparisons remain false. Undefined geometry becomes an apparently valid zero-excursion, no-hit observation. | Reject invalid ATR or explicitly represent the measurement as invalid and exclude it from aggregation. | `entry=100`, `direction="long"`, `atr=0`, future bar high=110 and low=90 returns zero excursions and no hits. | Med | 99 | Require finite, positive ATR before measuring; validate finite entry and price inputs as well. |
| 2 | src/research/structural_asymmetry.py:57 | Measures whatever forward bars exist, then returns values for every requested horizon without marking incomplete horizons. | Distinguish incomplete windows from fully observed horizon measurements. | `horizons=(1,16)` with one forward bar returns the one-bar excursion under both horizon keys and treats the barrier window as observed. | Med | 99 | Reject insufficient windows or track horizon-specific availability and censoring; aggregate only observations eligible for each horizon. |

The second case is reachable through the inspected callers: `_measure_events` and `_measure_idx_dir` in `scripts/research/phase_e_structural_asymmetry.py` accept any nonempty forward slice, while random-control eligibility requires a full window.

**Need to see:** The intended estimand for `aggregate()["first_hit"][...]["ci_halfwidth"]`. It uses decided observations, whereas the adjacent probabilities use the whole population. Whether conditional-hit precision is the intended power diagnostic is **UNVERIFIED**; this is a documentation gap rather than a confirmed additional bug.

**Pytest per High issue:** None; no High issues identified.

## PACKET B-0349

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/structural_asymmetry.py:148 | Allows a NaN observed statistic into the permutation loop. Every comparison against NaN is false, so it returns the smallest possible Monte Carlo p-value for an undefined comparison. | Reject nonfinite statistics or return an explicitly invalid result without a significance-bearing p-value. | Excursion comparison with one test `PathMeasure` containing `mfe_r[16]=NaN`, finite control values, and 999 permutations returns observed delta NaN and p=0.001. | Med | 99 | Validate the observed and permuted statistics as finite before counting exceedances; reject invalid measurements. |

**Need to see:** None for the finding. Whether existing callers supply nonfinite measures in recorded runs is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

## PACKET B-0350

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/sujan_crt/driver.py:149 | Admits an entry with only 95 forward bars for a 96-bar horizon. The same boundary error appears in random-control eligibility at line 178. The inspected walker accepts that shortened window. | Enforce the sealed contract’s exclusion of candidates without the complete forward window. | With 200 bars indexed 0–199, entry index 104 passes because `104+96=200`, but only indices 105–199 remain. | Med | 100 | Require `entry_index + HORIZON_BARS < n_bars` consistently for candidates and controls. |
| 2 | src/research/sujan_crt/vetoes.py:105 | Deduplicates solely by entry index, discarding an opposite-direction candidate at the same bar. | Collapse duplicates by bar **and direction**, as declared in the sealed instance’s `population.exclusion_rule`. | A long setup and a short setup both return at index 100. Whichever sweep is processed first suppresses the other direction. | Med | 100 | Store and check `(ret.index, sweep.direction)` in `seen_entries`. |
| 3 | src/research/sujan_crt/vetoes.py:118 | Accepts positive absolute RR without checking that the stop and objective lie on the correct sides of entry. The inspected `_signal` and forward walker then reconstruct direction-relative levels, potentially walking different prices from those recorded. | Preserve the declared structural stop and Daily objective; reject geometry that cannot represent the declared directional trade. | Long entry=110, stop=109, Daily target=100 gives RR=10. If the other vetoes pass, the walker uses TP=120 while the ledger records target=100. | Med | 99 | Validate directional stop/target ordering before admission and verify reconstructed walk levels equal the candidate’s levels. |

These are separate implementation discrepancies, not repetitions of the packet’s KNOWN economic findings.

**Need to see:** None for these findings. Their occurrence and effect in the recorded Sujan measurement are **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

## PACKET B-0351

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** A chronological-order guarantee for the returns passed to `_lag1_corr`. The inspected caller preserves funnel iteration order, which follows sweep order; return indices can occur in a different order. The ordering concern originates outside this packet’s reviewed functions. Its effect on recorded effective sample sizes is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

## PACKET B-0352

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/sujan_crt/geometry.py:41 | Uses inequality checks that accept NaN as a valid threshold. Positive infinity is also accepted. These values can silently disable or bypass downstream comparisons. | Reject nonfinite thresholds before applying the declared numeric bounds. | Otherwise valid parameters with `location_tolerance_atr=float("nan")` construct successfully; downstream location comparisons all fail. | Med | 100 | Require finite numeric values, then enforce the existing bounds. |
| 2 | src/research/sujan_crt/geometry.py:51 | Checks only the lower bound of age parameters, allowing fractional values that downstream code uses as `range` endpoints. | Require integer bar counts of at least one. | `max_sweep_age_bars=1.5` constructs successfully; with enough remaining bars, `detect_displacement` passes a fractional endpoint to `range` and raises `TypeError`. | Med | 100 | Validate both age fields as integers, excluding booleans, before checking their minimum. |

**Need to see:** None for these findings. Exposure through external parameter-loading paths is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues identified.

STATUS: DONE

checked: 2026-10-26

reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed; no tests or scripts were run. Findings below are verified by source reading. Runtime reproduction and occurrence in existing datasets remain **UNVERIFIED**.

## PACKET B-0385

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. The acceptance predicates match the frozen protocol’s total and train/OOS size requirements. The sensitivity helper reads the registered grid.

**High-issue pytest tests:** None.

## PACKET B-0386

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_label_audit.py:152–175` | Returns `VERIFIED` when cluster sizes and rounded label statistics match. Different memberships can have identical statistics, so this does not prove membership identity as claimed. | Distinguish statistical agreement from proof of identical members. | Historical memberships are `[[0,1],[2,3,4]]`; reconstructed memberships are `[[0,2],[1,3,4]]`. All five original labels are `SL_HIT`, with RR `-1`. Sizes and statistics match despite changed members. | Med | 100 | Require historical member identities/hashes for identity verification; otherwise report statistical agreement with identity unverified. |
| 2 | `src/research/zone_label_audit.py:250–264` | Removes skipped honest outcomes, then compares the surviving subset’s SL rate against the stored rate for the entire original zone. Sampling differences can therefore appear as label contamination. | Compare original and rederived labels on the same members, or withhold the contamination comparison when coverage is incomplete. | A 100-member zone originally contains 50 SL and 50 TP outcomes. All SL members lack matching candles; the remaining 50 TP outcomes rederive identically. Reported SL delta becomes `-0.5` although no retained label changed. | Med | 100 | Carry original labels alongside honest outcomes and recompute the comparison baseline on the retained indices; report coverage separately. |

**Need to see:**

- Historical member identities or hashes are needed to establish actual membership identity; it remains **UNVERIFIED**.
- The effect of skips on existing audit reports is **UNVERIFIED**. The driver permits skips and passes the resulting list into `audit_zones`.
- `Signal` and `forward_walk` were read to resolve the packet’s dependency questions.

**High-issue pytest tests:** None.

## PACKET B-0387

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_label_audit.py:279–297` | Copies `membership_status` into the result without using it to constrain the verdict. Unverified membership can still produce `HONEST_EDGE`, `HONEST_NO_EDGE`, or `CONTAMINATED`. | Withhold conclusions requiring identical membership until that prerequisite is established. | A sufficient positive audit with `ci_low=0.1`, unchanged SL rate, positive stored mean, and `membership_status="PARTIALLY_VERIFIED"` produces `HONEST_EDGE`. | Med | 100 | Gate classification on verified membership; return an inconclusive membership result otherwise. |
| 2 | `src/research/zone_label_audit.py:279–294` | Falls through to `HONEST_NO_EDGE` when there are no powered zones, including an empty audit list. | Preserve insufficient evidence instead of issuing a substantive honesty/no-edge conclusion. | `classify_verdict([], "VERIFIED")`, or audits where every zone has fewer than `MIN_N` observations. | Med | 98 | Return an insufficient/inconclusive overall verdict when `powered` is empty. |
| 3 | `src/research/zone_label_audit.py:280` | Checks SL contamination only among sufficient zones, although the declared contamination rule says **any zone** with absolute SL delta greater than `0.10`. | Apply the declared contamination rule independently of the expectancy sufficiency filter. | One audit has `n=29`, `sufficiency="INSUFFICIENT"`, stored SL rate `1.0`, honest SL rate `0.0`, and delta `-1.0`. It is ignored and the result becomes `HONEST_NO_EDGE`. | Med | 99 | Separate contamination eligibility from expectancy eligibility. If a contamination sample floor is intended, declare it explicitly in the protocol. |

**Need to see:** No additional source is required for these findings. The driver halts only on `FAILED` membership, so `PARTIALLY_VERIFIED` reaches this classifier. Existing-report impact is **UNVERIFIED**.

**High-issue pytest tests:** None.

## PACKET B-0388

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/boundary_hypothesis_eval.py:429–433` | Converts missing positive/negative means into `0.0000` in Markdown. An absent comparison group is presented as measured zero geometry. | Preserve undefined means as unavailable. | At least 50 labels, all with state `RANGE`, and no DISPLACEMENT starts. The ALL positive margin and score means are `None`, but Markdown prints zero. | Low | 100 | Resolve compatibility aliases using explicit `None` checks and render missing values through `_fmt`. |
| 2 | `src/research/zone_mapping/boundary_hypothesis_eval.py:495` | Labels top-20% results as DISPLACEMENT **state** hit rates for every context. RANGE/SWEEP results actually measure a DISPLACEMENT **start within the next K bars**. | Identify the outcome measured for each context. | A sufficient SWEEP subset has positive forward-start hit rates despite containing no contemporaneous DISPLACEMENT states. Its top-20% heading describes a different target. | Low | 100 | Build the heading from the context’s `positive_definition` and forward horizon. |

**Need to see:** None. `evaluate_boundary_hypothesis` confirms both the missing-group values and the context-dependent positive definitions. Actual generated-report occurrence is **UNVERIFIED**.

**High-issue pytest tests:** None.

## PACKET B-0389

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/crt_zone_crosstab.py:81,97–100,133–154` | Disables sequence validation, processes rows in file order, and builds timestamp dictionaries that retain the last duplicate. Out-of-order rows can drive CRT backward in time; duplicate timestamps can attach a later row’s features to an earlier candle. | Establish ordered, unique timestamps before feature construction and CRT replay. | A clock-admitted corpus contains two different OHLCV rows with the same timestamp after warmup. Both candles resolve to the final duplicate’s feature row. | Med | 99 | Enable corpus sequence validation before building the pipeline and timestamp maps; reject duplicate or out-of-order timestamps. |

**Need to see:**

- `corpus_store.frame`, `FeaturePipeline` validation, `BarFeatureFrame`, `HTFBuilder`, and CRT construction/processing were read.
- Whether existing corpora contain offending sequences, and their resulting label differences, are **UNVERIFIED**.
- Numerical parity with a production replay is **UNVERIFIED** without execution.

**High-issue pytest tests:** None.

## PACKET B-0390

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/zone_mapping/build_corpus_zone_map.py:61,98–99` | Maps the corpus returned by admission, but records the requested path and independently hashes that requested file. Admission can rewrite the request to another artifact, leaving missing or incorrect provenance. | Record the identity and hash of the admitted corpus actually mapped. | Admission resolves requested path `R` to canonical artifact `C`, while `R` does not exist. Mapping uses `C`, but metadata records `R` and an empty `csv_sha256`. | Med | 100 | Retain the admitted corpus object and use its `path`, `sha256`, and identity; record `requested_path` separately. |
| 2 | `src/research/zone_mapping/build_corpus_zone_map.py:61,94–95` | Disables sequence validation before passing labels to a census that requires chronological order. Dwell lengths and transition probabilities can describe file ordering rather than chronological dynamics. | Validate sequence integrity before computing features and chronological census metrics. | An otherwise valid M15 corpus has adjacent timestamped rows swapped after warmup. Mapping and transitions follow the swapped order. | Med | 99 | Enable corpus sequence validation and reject duplicate/out-of-order timestamps before mapping. |

**Need to see:**

- Admission rewriting and retained corpus identity were confirmed in `corpus_store.load` and `dataset_registry.admit_csv_path`.
- The supplied examples’ occurrence in existing artifacts and their numerical effects are **UNVERIFIED**.

**High-issue pytest tests:** None.

STATUS: DONE

checked: 2026-10-26

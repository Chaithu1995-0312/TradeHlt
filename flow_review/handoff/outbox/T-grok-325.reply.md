reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed, and no tests or scripts were run. Findings follow from source inspection; runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET B-0334

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. The inspected `Hypothesis` protocol and registry support instance registration, class decoration, duplicate-name rejection, and behavior-independent handling.

High-issue pytest tests: None required.

## PACKET B-0335

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — | — |

Need to see: None for the supplied resampled-candle contract. CSV round-trip behavior across actual loader executions is **UNVERIFIED**.

High-issue pytest tests: None required.

## PACKET B-0336

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/runner.py:125–128 | Hashes only the concrete class’s source. If source retrieval fails, silently hashes its type representation, which contains no implementation content. | Ensure implementation changes affecting detection invalidate the recorded hypothesis identity, or explicitly report incomplete provenance. | Change `research.indicators.atr`, which `ExpansionBreakout.detect()` calls, without changing the class text: the hypothesis hash remains unchanged. Likewise, two source-unavailable implementations with the same module/class identity receive the same fallback hash. | Med | 98 | Include declared implementation dependencies in the fingerprint; fail explicitly or record unavailable provenance when source cannot be obtained. |

Need to see:

- The inspected `ResearchConfig.sha256()` and `EdgeAggregator.aggregate()` resolve the packet’s unresolved methods.
- Whether downstream evidence validation independently fingerprints hypothesis dependencies is **UNVERIFIED**. Such protection would limit downstream impact but would not change this helper’s incomplete fingerprint.

High-issue pytest tests: None required.

## PACKET B-0338

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/secondlow_v1/depth_metrics.py:39–43, 52–60 | Computes the full current trading day’s low and maps its z-score back to every intraday timestamp. Later bars can therefore change `rolling_min_zscore` returned for an earlier purge. | A metric represented as being measured at purge time should use information available by that time, or be explicitly identified as retrospective. | After at least 50 trading days, evaluate a morning purge whose day later makes a substantially lower low. Adding that afternoon bar changes the morning purge’s z-score, although its observed history is unchanged. | Med | 99 | Use completed prior-day statistics with the observed purge/current low, or compute from data truncated at the purge. If retrospective analysis is intended, declare that timing contract explicitly. |

Need to see:

- A timing contract explicitly permitting end-of-day information in this purge-time descriptor. The module describes these metrics as descriptive, but does not establish that permission.
- An authoritative definition of `regime_normalized_depth_atr`. The division at lines 67–68 is visible, but whether that formula matches the intended normalization is **UNVERIFIED**; no formula defect is asserted.

High-issue pytest tests: None required.

## PACKET B-0339

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/secondlow_v1/detector.py:153–159 | Accepts eight subsequent rows when only the first row is checked for the expected M15 timestamp. Internal gaps can extend the supposedly strict post window beyond two hours. | Validate all eight timestamps against the consecutive M15 grid before accepting the strict window. | Purge at 10:00; subsequent rows at 10:15, 10:30, 11:00, 11:15, 11:30, 11:45, 12:00, 12:15. The missing 10:45 bar is accepted, and displacement is measured at +135 minutes. | Med | 99 | Compare the entire post-window index with the eight expected timestamps; reject incomplete or irregular windows. |
| 2 | src/research/secondlow_v1/detector.py:184–186 | Uses eight preceding rows as the basis for `pre_2h_return_atr`, without checking elapsed time or requiring a full two-hour history. | Ensure a value labeled as a two-hour return uses the declared two-hour interval, with explicit handling of gaps or insufficient history. | A Monday opening purge can use Friday’s close from eight rows earlier, labeling a weekend-spanning move as a two-hour return. | Med | 98 | Validate the preceding M15 grid and two-hour endpoint, or mark the descriptor unavailable when its required history is missing. |

Need to see:

- Whether “two-hour” is intentionally defined as eight observed bars regardless of elapsed time. That alternative contract is **UNVERIFIED**.
- The inspected `AdmittedCorpus.frame()` and `sha256` declaration resolve the packet’s unresolved corpus members. Actual corpus hashes and regression counts remain **UNVERIFIED**.

High-issue pytest tests: None required.

## PACKET B-0340

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — | — |

Need to see:

- An input-validity contract for non-finite measurements and thresholds. Comparisons with NaN evaluate false, so two NaN measurements reach `BASELINE`; the supplied specification does not establish whether such inputs are supported or how they should be classified. Treat this as a documentation gap, not a confirmed defect.

High-issue pytest tests: None required.

STATUS: DONE

checked: 2026-10-26

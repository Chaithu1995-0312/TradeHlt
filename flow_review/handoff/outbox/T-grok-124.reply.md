reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0024

Read-only review: no files changed, tests run, or scripts executed. Findings below are based on source inspection; runtime reproduction is **UNVERIFIED**. Line numbers refer to packet snapshots unless current-source lines are specified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_gaussian_scorer.py:71` (current: 77) | Accepts negative or non-finite `decay_lambda` without validation. Negative decay makes the time component grow and can push the score above 1. | Require finite, nonnegative decay so elapsed time cannot increase the score. | Construct with `decay_lambda=-1`; score features at their Gaussian means with 100 elapsed bars. | Med | 99 | Validate the resolved constructor value and raise `ValueError` for negative or non-finite values. |

**Need to see:** None for this finding. Its production reachability is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET A-0025

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_gaussian_scorer.py:125-139,163-175` (current: 131-145,169-181) | NaN bypasses the retest and displacement comparisons, propagates through scoring, and returns an advisory result with NaN score/probability and no rejection reason. | Reject invalid numeric inputs or fail explicitly before producing a scoring result. | Otherwise valid features with `displacement_retrace=float("nan")`, `retest_index=10`, and `current_index=10`. | Med | 99 | Check required numeric inputs with `math.isfinite` before filtering and aggregation. |
| 2 | `src/config_layer/crt_gaussian_scorer.py:116-122` (current: 122-128) | Despite the stated fallback, missing `retest_index` uses index zero whenever the current index is positive, ignoring supplied `candles_since_sweep`. Decay then depends on absolute dataset position. | Use the declared elapsed-age fallback when the retest index is unavailable, or explicitly require the index. | `current_index=1000`, no `retest_index`, `candles_since_sweep=2`, and `decay_lambda=0.1`: computes age 1000 instead of the stated fallback age 2. | Med | 95 | Branch on the presence of `retest_index`; otherwise consume the explicit fallback age or raise. |

The packet’s literal aggregation weights and silent defaults for missing scoring features are stale relative to current source. Current code uses configured weights and explicit feature access; those snapshot discrepancies are not reported as remaining defects.

**Need to see:** Whether any active caller supplies missing retest indices or non-finite features is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET A-0026

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Source inspection confirms that `Candle.wick_size` supplies the full candle range, so passing it to `displacement_atr_ratio` is consistent. The fallback also selects the retracement implementation through `retrace_fm_for`, matching the engine cache’s selection mechanism. The KNOWN formula-identity issues are not re-reported.

**Need to see:** Upstream guarantees for finite, positive `state.atr_abs` and valid candle geometry throughout fallback extraction. Those guarantees and fallback reachability are **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET A-0027

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_identity_schema.py:355-358` (current: 404-407) | Treats any non-null value as the required epistemic block. Scalars such as `false` satisfy the check. | Require an actual epistemic mapping when knowledge status requires a block. | An otherwise valid state with `knowledge_status="UNKNOWN"` and `epistemic=False`. | Med | 98 | Validate that the block is a mapping; validate its required contents against the governing schema. |
| 2 | `src/config_layer/crt_identity_schema.py:580-585` (current: 631-636) | Requires engine-constructor fields but never rejects additional keys at that mapping level. Unknown configuration keys pass silently. | Reject unknown keys under the packet’s strict configuration contract. | An otherwise valid engine constructor with an added `unexpected_behavior_knob: true`. | Med | 99 | Apply `_reject_unknown_keys` to the engine-constructor mapping using its declared allowed fields. |

The current constructor collection rejects unknown constructor names; that packet-snapshot gap is not reported as a remaining defect.

**Need to see:** The required internal schema for an epistemic block; its precise field requirements are **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET A-0028

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_identity_schema.py:541-552` (current: 592-603) | Checks only immediate values for null. A nested null can survive in a manifest marked `determined=true`, and hashing that manifest does not reject it. | Enforce the function’s stated invariant: a determined manifest contains no null anywhere. | In an otherwise valid resolver manifest, set `construction.enabled_links=[None]`, retain `determined=true`, and update `constructor_id` using `derive_constructor_id`. | Med | 99 | Validate field types and list elements, including recursive null detection where nested structures are permitted. |
| 2 | `src/config_layer/crt_identity_schema.py:648-653` (current: 699-704) | Requires resolver-constructor fields without rejecting unknown keys at that level. | Reject unknown constructor keys under the strict configuration contract. | An otherwise valid resolver constructor with an added `unexpected_behavior_knob: true`. | Med | 99 | Apply `_reject_unknown_keys` to the resolver-constructor mapping using its allowed fields. |

**Need to see:** None for these findings. The unresolved `?.sha256[2]` is resolved by reading the module: it imports `hashlib` and calls `hashlib.sha256`. Hash execution remains **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

## PACKET A-0029

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_identity_schema.py:208-218,722-732` (current: 257-267,927-937) | Checks selected identity-header fields and a forbidden-key list, but never rejects other unknown keys directly inside `identity`. Validation returns those keys unchanged. | Reject unknown identity keys under the packet’s strict configuration contract. | An otherwise valid identity document with `identity.unexpected_behavior_knob=true`. | Med | 99 | Define a revision-aware allowed identity field set and reject keys outside it. |

The packet’s version check is stale: current source uses `type(version) is int` and supported declaration revisions. Boolean-version acceptance is therefore not reported as a remaining defect.

**Need to see:** None for the finding. Full-document execution and all test outcomes are **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues identified.

STATUS: DONE
checked: 2026-10-26

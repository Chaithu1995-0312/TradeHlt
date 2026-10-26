reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were edited, created, or deleted; no tests or scripts were run. Findings below are supported by source inspection. Runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET B-0365

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No findings | — | — | — | — | — |

Need to see: None remaining. Read `ParentMonitor.step` and `detect_manipulation`; they retain the parent, record transitions, return to waiting after alerts, and exclude bars at or before the parent index.

High-issue pytest tests: None required.

## PACKET B-0366

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/synthetic/ontology.py:89-98` | NaN fails both threshold comparisons and becomes `"neutral"` or `"moderate"`. An invalid score can therefore satisfy an expected band. | Reject non-finite scores before band classification. | `score_band("crt", float("nan"))` returns `"neutral"`; RR NaN returns `"moderate"`. Execution **UNVERIFIED**. | Med | 100 | Check `math.isfinite(value)` and raise a validation error or return an explicit invalid result that cannot pass binding. |

Need to see: None remaining. The threshold inclusivity matches `engine_signature_bands` in `configs/research/market_story_ontology.yaml`. `_crt_names` reads the authoritative enum.

High-issue pytest tests: None required.

## PACKET B-0367

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/synthetic/ontology.py:175` | Substitutes `0.0` for an absent produced engine score, allowing missing evidence to pass a low/weak expectation. | Require a produced score for every expected engine and fail L5 when one is absent. | `expected_engine_signature={"crt": "low"}`, `produced_engine_scores={}` produces an L5 pass with the configured bands. Execution **UNVERIFIED**. | Med | 100 | Check membership explicitly and record a missing-score failure instead of supplying zero. |
| 2 | `src/research/synthetic/ontology.py:186-190` | A NaN achieved RR bypasses the TP RR-floor rejection because the comparison is false; positive infinity also passes. | Require finite achieved RR before accepting the TP floor. | Expected and produced outcome `"TP_HIT"`, floor `1.0`, achieved RR `float("nan")`: L6 passes. Execution **UNVERIFIED**. | Med | 100 | Validate finiteness before comparing achieved RR with the floor; record invalid RR as an L6 failure. |

Need to see: None remaining. The band classifier’s NaN issue is reported separately in B-0366.

High-issue pytest tests: None required.

## PACKET B-0368

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/synthetic/story_builder.py:122-124` | Always calculates the Gaussian formula. The real `EmaMomentumKernel.compute` instead returns the configured neutral score when both EMAs are equal and momentum is zero (`src/engines/ema_momentum_kernel.py:388-392`). Thus a legitimate neutral contract produces a false intended-versus-produced mismatch. | Include the engine’s neutral-input branch in the intended-score calculation. | Contract with `ema_fast=ema_slow=100.0`, `momentum_score=0.0`, `gauss_mu=0.0`, `gauss_sigma=1.0`: intended Gaussian is `1.0`; the real engine selects the neutral score, configured as `0.5` in `configs/production/v2_htfcrt_2026_08.json:495-497`. Execution **UNVERIFIED**. | Med | 99 | Mirror the neutral-input condition and obtain its expected score from the canonical convention. Preserve an independent calculation for other inputs. |

Need to see: None remaining. Read the CRT wrapper, canonical scoring function, CandleCommitment implementation, and Gaussian compute implementation to resolve the relevant `.compute` calls.

High-issue pytest tests: None required.

## PACKET B-0369

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No findings | — | — | — | — | — |

Need to see: None remaining. Read the `ALL_STORIES` aggregation; `stories_by_id` retains each supplied story and explicitly rejects duplicate IDs.

High-issue pytest tests: None required.

## PACKET B-0370

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No findings | — | — | — | — | — |

Need to see: None remaining. Read `_span`, `_find`, `_union`, and `n_clusters`; the implementation joins equal sweep indices and inclusive overlapping windows transitively, then assigns IDs in first-seen order.

High-issue pytest tests: None required.

STATUS: DONE

checked: 2026-10-26

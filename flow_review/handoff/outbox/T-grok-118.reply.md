reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below follow from source inspection; runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET A-0179

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No confirmed semantic discrepancy found. | — | — | — | — | — |

Need to see: None. Read `StepResult.sides`, `_publish_swings`, `active_prices`, and the strict sweep predicates to resolve the relevant dependencies.

High-issue pytest tests: None required.

## PACKET A-0180

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/magnitude_states.py:146–165` | Checks the number of states and non-vector registration, but does not check that their declared values match the zero-based bin codes subsequently emitted. | Reject magnitude declarations whose state-value domain differs from `0..n_bins-1`, or explicitly translate bin indices into declared values. | Supply an ontology with body-commitment state values `1,2,3` instead of `0,1,2`, keeping two edges. Construction succeeds; body ratio `0.5` produces code `1`, which maps to `LowCommitment` instead of `MediumCommitment`. | Med | 99 | Validate the state-value domain against the generated codes, including the supplied state encoder’s mapping. |

Need to see: None for this finding. `FeatureStateEncoder.__init__` accepts distinct integer state values, and `classify_value` uses those values directly. Occurrence with the current canonical ontology is **not established**; its inspected declarations use `0,1,2`.

High-issue pytest tests: None required.

## PACKET A-0181

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/magnitude_states.py:69–78` | Returns the bin as soon as an edge exceeds the value, before validating the remaining edges. Malformed bands can therefore produce ordinary classifications. | Validate all edges for finiteness and non-decreasing order before returning a bin. | `bin_ordered(0.1, (0.7, 0.3))` returns `0` despite descending edges. `bin_ordered(0.1, (0.3, float("nan")))` also returns `0`. | Med | 100 | Separate complete edge validation from bin selection; preferably validate bands during encoder construction as well. |

Need to see:

- No unresolved dependency for the finding; `FeatureStateEncoder.classify_value` was inspected.
- For causal interpretation of episode-reconstruction output, the caller needs separate review. `scripts/research/xauusd_episode_semantic_reconstruction.py:320–326,696,725` constructs and passes full-corpus percentile context. The encoder ranks the supplied series without time information. Whether that retrospective output is subsequently represented as point-in-time evidence is **UNVERIFIED**. The inspected `build_bar_matrix.py:440–448` caller supplies trailing slices.

High-issue pytest tests: None required.

## PACKET A-0184

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No confirmed semantic discrepancy found in the reviewed rendering and serialization functions. | — | — | — | — | — |

Need to see: None.

High-issue pytest tests: None required.

## PACKET A-0185

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No confirmed semantic discrepancy found against the inspected context contract. | — | — | — | — | — |

Need to see: None. The encoder’s `classify` and `spec`, the builder’s required/allowed sets, and `ContextDimension.to_flat` were inspected. The module explicitly defines completeness around vector-bound states, so absent optional states alone were not treated as a defect.

High-issue pytest tests: None required.

## PACKET A-0186

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/market_reality_contract.py:105–114` | Accepts any falsy capability value, although its validation message specifies all-`False` capability flags. | Require every capability value to be exactly Boolean `False`, consistent with the strict enabled checks. | In an otherwise valid contract, set `may_emit_trade_decision: null`, `0`, or `""`. The loader accepts it as denied instead of rejecting the malformed flag. | Low | 100 | Reject values for which `value is not False`. |

Need to see: None for this finding. The canonical capability declarations inspected contain Boolean `false`; acceptance of malformed alternatives is a validation gap, not evidence of an active authority grant.

High-issue pytest tests: None required. KNOWN F-076 was not re-reported.

---

📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: T-grok-118 / A_batch32 read-only semantic review  
Decision/Output: Reviewed all six packets; reported three validation defects.  
Belief Update / ROI / Goal: Source inspection supports the findings; runtime reproduction remains UNVERIFIED.  
Open Questions: Whether retrospective full-corpus classifications are used as point-in-time evidence.  
Next Step: Executor may reproduce the reported cases in a separately authorized execution session.  
---

STATUS: DONE
checked: 2026-10-26

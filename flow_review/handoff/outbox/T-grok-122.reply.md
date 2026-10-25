reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0207

Read-only review. No files were changed and no tests or scripts were run. Findings below are supported by source reading; execution results and production impact are **UNVERIFIED**.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | [semantic_equivalence.py:396](D:/Tradelatest/src/features/semantic_equivalence.py:396) | An explicit `concept_id` bypasses alias resolution, leaves `alias_used=False`, and checks conflicts only against directly named slots. An alias can therefore bypass the reviewed-transformation requirement or claim a different concept without an ambiguity verdict. | Preserve alias identity checks regardless of whether a concept ID is supplied. A declaration alone must not establish alias equivalence. | With a fully specified contract, call `check_consumer("wick_size", concept_id="FM-002", implementation=<copied candle_range behavior>, evidence=<source citation>)`, without a transformation. It can return `MATCH`; the alias-only route returns `UNVERIFIED`. Declaring `FM-010` similarly bypasses the alias target conflict. | Med | 97 | Resolve the surface and alias target before processing the declaration; retain `alias_used` and check the declared ID against the alias target. |

Classification: **CONFIRMED DEFECT** — violates the checker’s explicit requirement that copied alias definitions remain unverified without a reviewed transformation.

**Need to see:** None for this finding. Whether current callers exercise this bypass is **UNVERIFIED**.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0208

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | [semantic_equivalence.py:201](D:/Tradelatest/src/features/semantic_equivalence.py:201) | On a duplicate concept ID, marks only the later definition ambiguous. The original definition remains in `by_id` and can retain a `UNIQUE` vector binding or appear as an unambiguous adjacent concept. | Treat the duplicated identity as ambiguous for every claimant, or reject construction. Traversal order must not select an authoritative definition. | Two ontology entries have the same ID, different formulas, and different vector keys. The first slot retains the original ID and `binding="UNIQUE"`; only the second gets `concept_id="AMBIGUOUS"`. | Med | 99 | Collect all claimants by ID before constructing slots, then mark every affected definition ambiguous or fail explicitly. |

Classification: **CONFIRMED DEFECT** — duplicate identity detection leaves one conflicting claimant authoritative.

**Need to see:** None for this finding. The presence of such duplicates in the current ontology is **UNVERIFIED**; this finding concerns the collision-handling branch.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0209

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The feature classifier’s half-open hour windows and the trading filter’s inclusive time windows are explicitly documented as separate contracts. Their difference is **INTENTIONAL SEMANTIC SEPARATION**.

**Need to see:** None. `resolve_feature_windows` and the module’s precedence contract were read. Runtime behavior remains **UNVERIFIED**.

**High-issue pytest tests:** None.

## PACKET A-0210

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | [feature_pipeline.py:828](D:/Tradelatest/src/features/feature_pipeline.py:828), [feature_pipeline.py:875](D:/Tradelatest/src/features/feature_pipeline.py:875) — packet lines 796/843 | Raises when independently computed swing-high/swing-low or higher-high/lower-low flag series are identical. Valid market data can produce identical series, especially all-zero flags. | Accept valid observations even when different predicates happen to produce equal outputs. Equality does not prove a column-reference error. | A long, strictly rising OHLC sequence with `swing_window >= 1` has no centered local extrema: both swing flag series are all zero, so the first assertion raises. Flat data also triggers it. | Med | 100 | Remove data-dependent equality assertions; detect column-reference regressions through targeted fixtures or structural checks. |
| 2 | [session_classifier.py:210](D:/Tradelatest/src/features/session_classifier.py:210) | Reads session windows from a mutable module-global config holder. The pipeline sets and clears that holder around each call, allowing concurrent instances to use another instance’s config or defaults. | Resolve windows from the calling pipeline’s own config independently of other instances. | A sets config A; B sets config B; A classifies using B. Alternatively, B clears the holder before A resolves it, causing A to use defaults. | Med | 99 | Pass config or resolved windows directly to the series classifier. |
| 3 | [session_classifier.py:211](D:/Tradelatest/src/features/session_classifier.py:211) | Converts hours to `int16` and classifies without the scalar function’s `[0, 23]` validation. Invalid hours silently become ordinary session values. | Preserve scalar/vector validation parity and reject out-of-range hours before narrowing their dtype. | `classify_session_feature_series([-1, 24])` produces `CLOSED` values, whereas scalar classification raises for either hour. | Low | 100 | Validate range and missing values before conversion, using a shared scalar/vector input policy. |

Classification: **CONFIRMED DEFECT** for the three behaviors above. Actual concurrent pipeline use is **UNVERIFIED**; the shared-state interleaving is established by reading the setter, classifier, and pipeline caller.

The packet’s swing excerpt is stale relative to the checkout: current code uses strict extrema. That change does not remove the equality-assertion defect.

**Need to see:**

- Deployment or orchestration evidence to establish whether concurrent session classification occurs.
- Execution evidence for the examples; no tests were run.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0211

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings in the current source | — | — | — | — | — |

**STALE / LEGACY ARTIFACT:** The packet’s `collect_causal_swings` excerpt accepts tied extrema with `== max/min`. Current [\_geometry.py:96](D:/Tradelatest/src/features/smc/_geometry.py:96) and [\_geometry.py:100](D:/Tradelatest/src/features/smc/_geometry.py:100) use strict comparisons against neighboring bars. The excerpt’s tie behavior is therefore not reported as a current defect.

The pipeline also explicitly converts close-relative ATR to price-unit ATR before calling these SMC helpers; no ATR-unit mismatch was established here.

**Need to see:** None for the reviewed current behavior. Test outcomes remain **UNVERIFIED**.

**High-issue pytest tests:** None.

## PACKET A-0212

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | [breaker.py:54](D:/Tradelatest/src/features/smc/breaker.py:54) | Searches for an order-block violation starting at `origin_pos + 1`, including bars before the confirming structural break. A pre-formation move can create a breaker immediately when the OB first becomes confirmed. | Search strictly after `break_pos`, as required by the function’s contract: the violation must occur after the OB’s confirming break. | With `k=1`, use consecutive OHLC bars `(9,12,8,11)`, `(11,13,9,10)`, `(7,8,6,7.5)`, `(14,16,14,15)`. Bar 3 confirms a bullish break above the swing high at bar 1. The scan incorrectly treats bar 2’s close below the origin low as an OB violation and returns a bearish breaker, although no post-confirmation bar exists. | Med | 99 | Start the violation scan at `break_pos + 1`; evaluate retests only after that valid violation. |

Classification: **CONFIRMED DEFECT** — violates the documented requirement that breaker formation follow the original order block’s confirming break.

**Need to see:** None for this finding. The shared break-event detector, origin finder, zone type, and mitigation predicate were read. Execution of the example remains **UNVERIFIED**.

**High-issue pytest tests:** None; no High-severity findings.

STATUS: DONE
checked: 2026-10-26

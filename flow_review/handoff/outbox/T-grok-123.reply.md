reviewer: codex (read-only fallback while Grok balance was exhausted)

Review performed using file reading and search only. No files were changed; no tests or scripts were run. Execution results and production impact are **UNVERIFIED**. Locations below refer to packet excerpts unless identified as current source.

## PACKET A-0213

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/smc/order_block.py:46-51` | Emits another break event on every close beyond the same swing. A later event can recreate an already mitigated OB because mitigation is scanned only after that event. | Emit a structural break when the structural position changes, preserving subsequent mitigation. | Swing high 10; first close 11 creates an OB; next close 12 remains above 10 while its wick touches that OB. The second event makes the touched OB appear active again. | Med | 100 | Track the previous structural position and emit on transitions. **Already changed in current source**, lines 49–60. |
| 2 | `src/features/smc/_geometry.py:70-73` | Accepts tied extremes; backward scanning selects the latest eligible tied candidate, contradicting the documented strict/earliest convention. | Apply the declared pivot policy consistently. Current source declares strict extrema, excluding ties. | With `k=1`, highs `[1, 2, 2, 1]` select the second 2 in the excerpt. Strict extrema should yield no swing high. | Med | 100 | Compare against neighbors excluding the candidate, using strict inequalities. **Already changed in current source**, lines 71–76. |

Need to see: None remaining for these findings. Caller inspection confirms SMC distances receive price-unit ATR at `src/features/feature_pipeline.py:1369`.

High-issue pytest tests: None required; no High issues.

## PACKET A-0214

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Reading `raw_distance.py` establishes that clipping and the finite saturation cap are intentional, and NaN is explicitly preserved.

High-issue pytest tests: None required.

## PACKET A-0215

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/smc/rejection.py:46,53` | Kills a rejection block when a later wick reaches its near edge, even without a close beyond its far edge. | Under the current source’s declared rejection-block contract, retain the block until a close violates the far edge. | Bearish block spans `[10,12]`; a later bar has high 11 and close 9. The excerpt removes it despite no close above 12. Bullish behavior is symmetric. | Med | 100 | Remove the near-edge wick-touch invalidation. **Already changed in current source**, lines 49 and 56. |
| 2 | `src/features/smc/rejection.py:42,49` | Treats equal highs/lows as swing origins. | Require strict extrema under the current declared pivot contract. | `k=1`, highs `[11,12,12,11]`, with upper wicks on both 12-high candles: the excerpt can create a bearish block from a tied high. | Med | 100 | Compare the candidate strictly against the other candles. **Already changed in current source**, lines 44–45 and 52. |

Need to see:

- The excerpt’s `contiguous_mask` measures its interval over the whole supplied frame. Prefix invariance for irregular frames remains **UNVERIFIED**; establishing whether accepted inputs can change historical pattern outputs requires further input-contract evidence or execution.

High-issue pytest tests: None required; no High issues.

## PACKET A-0015

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None blocking. The constructor’s separate sweep-age-expiry handler explains why a failed displacement candidate need not itself reset the state. Invalid-state reachability and runtime transition outcomes remain **UNVERIFIED**; they are not reported as defects.

High-issue pytest tests: None required.

## PACKET A-0017

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_engine_v2.py:2433` | Returns three values on BitNet rejection, while its signature and other branches return two. This remains present at current source line 2475. | Return the declared `(approved, reason)` pair consistently. | Required cached features exist and `bitnet_main_score < bitnet_main_threshold`; `approved, reason = risk.approve(state)` then receives three values. | Med | 100 | Return `False, RejectReason.LOW_SCORE` from this branch. |

Need to see:

- A caller exercising binary `approve` in the deployed path. Its contract mismatch is established by reading; a production crash is **UNVERIFIED**.
- Execution evidence for the rejection branch. No test was run.

High-issue pytest tests: None required; no High issues. Severity is limited to Med because production reachability was not established.

## PACKET A-0019

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_engine_v2.py:3144` | Uses `version or get_active_version()`, silently replacing an explicitly supplied empty version with ACTIVE_VERSION. The expression remains at current source line 3203. | Default only when `version is None`; reject an explicitly invalid version. | `CRTEngine.from_production(config, version="")` selects the active version instead of rejecting the empty identifier. | Low | 99 | Resolve with an explicit `is None` check and validate nonempty version strings. |

Need to see: None remaining for this finding. `Setup.from_prod_config` was read and uses required-key accessors. Actual configuration loading and hash validation remain **UNVERIFIED** because execution was prohibited.

High-issue pytest tests: None required.

STATUS: DONE
checked: 2026-10-26

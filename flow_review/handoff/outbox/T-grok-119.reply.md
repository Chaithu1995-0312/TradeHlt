reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed, and no tests or scripts were run. Examples below are derived from source inspection; runtime reproduction is **UNVERIFIED**.

## PACKET A-0188

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/market_shape.py:120–127 | Accepts an empty allowed-state list: validation finds no invalid elements and stores `()`. The resulting predicate can never match. | Reject empty state alternatives at load, consistent with the declared strict-validation contract against silently dead predicates. | `projection: [Liquidity]` with shape `A`, `when: {liquidity_sweep: []}`. | Med | 99 | Require each allowed-state value to be a non-empty list of declared states. |

Need to see: None for this finding.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0189

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see:

- **TruthConflict / DOCUMENTATION GAP:** `src/features/market_shape.py:22–23` and `175–176` say projected drift prevents every named match. The loop at `178–181` permits matches when drift affects a feature outside the matching predicate. `tests/test_market_shape.py:169–188` explicitly allows that behavior, including `DoubleSweepTrap` with drifted `liquidity_sweep`. Consequently, surveys can count such bars under named labels. The intended policy needs adjudication; whether implementation should change is **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0190

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/model_evidence.py:276–280, 380–382 | Silently excludes a model section when its entire `runtime` block is missing or malformed, bypassing mandatory binding validation. Other valid models allow construction to continue. | Reject malformed model declarations instead of making them disappear; the module contract at lines 43–44 requires missing bindings to cause a load error. | Load the registry document, remove `crt.runtime`, then construct `ModelEvidenceBuilder(document)`. CRT is skipped rather than producing a binding error. | Med | 96 | Identify model candidates independently of binding validity, then explicitly validate the required runtime mapping and fields. |

Need to see: None for this finding. The example’s runtime outcome is **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0192

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/model_evidence.py:312–315, 354–365 | Interprets any shape name containing `BUY` as LONG and `SELL` as SHORT, then uses that interpretation to assign SUPPORTS/CONTRADICTS. | Avoid inferring market direction from the side of liquidity swept. The declared `BuySideLiquidityGrab` is bearish-leaning, and `SellSideLiquidityGrab` is bullish-leaning. Without an authoritative directional mapping, retain UNKNOWN. | A quality producer explicitly emits `direction: LONG`; story contains only `shape_name: BuySideLiquidityGrab`. The code assigns SUPPORTS using the `BUY` substring. | Med | 99 | Compare explicit normalized direction fields; resolve shape direction through a declared mapping, otherwise return UNKNOWN. |

Need to see:

- An authoritative shape-to-direction mapping before assigning a definite relationship from a liquidity-grab name. The opposite leanings are documented in `configs/formulas/market_shapes.yaml:47–57`; a categorical direction contract is **UNVERIFIED**.
- Whether current producers exercise this path is **UNVERIFIED**. The defect is established for the API input above by reading the implementation.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0193

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None for the stated chronological-input contract. Runtime aggregation and timezone behavior remain **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0194

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Source inspection confirms the property returns the latest history entry or `None`, without exposing the current accumulator. Runtime behavior remains **UNVERIFIED**.

High-issue pytest tests: None; no High issues identified.

STATUS: DONE
checked: 2026-10-26

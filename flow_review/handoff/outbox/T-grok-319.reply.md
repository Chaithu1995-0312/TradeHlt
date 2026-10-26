reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0283

Verified by source reading only. No files were changed; no tests or scripts were run. Examples below are static counterexamples, not executed reproductions. Effects on recorded measurements remain **UNVERIFIED**.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/mother_range/driver.py:77-86` | Walks every admitted entry and assigns train/holdout solely by entry timestamp. Neither embargo nor horizon purge is applied. A train trade can also suppress holdout entries through `open_until`. | Honor the sealed contract’s 96-bar embargo and purge train entries whose 40-bar horizon overlaps holdout. | An entry one bar before `holdout_start`, remaining open for 40 bars, is retained as train and can suppress entries after holdout starts. | Med | 100 | Apply the declared split admission rules before measurement and suppression; derive split metadata from the applied rules. |
| 2 | `src/research/mother_range/driver.py:72,82-90` | Applies ordinary stop slippage in `AdverseFill`, then subtracts it again through `_XAU_COST.net_rr(..., exit_kind="SL_HIT")`. | Charge the same stop-fill drift once. | Entry 100, risk 1, intrabar stop 99: the walk fills at 98.91, giving −1.09R. The cost model subtracts another 0.09R stop slippage in addition to the other costs. | Med | 99 | Preserve adverse fill pricing and omit the already-realized stop slippage from the subsequent cost deduction. |

Source checks: the split requirements are in `configs/research/measurement_contracts/instances/MC-MRANGE-XAUUSD-M15-V1.json:99`. The duplicate charge is established by `src/research/measurement/forward_walk.py:55-77` and `src/research/costs.py:261-279,381-396`.

**Need to see**

- **TruthConflict:** `docs/research/mother_range_trade_object.md` specifies positive **gross** mean for success, while the sealed JSON contract specifies positive **net** expectancy. The implementation follows the JSON contract. Resolve the documentation conflict before changing that gate.
- Actual changes to ledger counts, suppression, net means, or verdicts are **UNVERIFIED** without execution.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **CONFIRMED DEFECT**

## PACKET B-0284

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/mother_range/driver.py:182-190` | Writes `embargo_bars=96` and `purge_horizon=40` unconditionally, although `run()` does not apply either rule. | Report the split actually applied; distinguish declared requirements from executed controls. | A report containing a train entry immediately before holdout still produces a manifest advertising the embargo and purge. | Med | 100 | Pass actual split-admission metadata into `write_report`; explicitly identify unapplied controls. |

This is the reporting consequence of B-0283 finding 1, rather than a separate split algorithm defect.

**Need to see**

- Whether existing report artifacts contain affected boundary entries is **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **CONFIRMED DEFECT**

## PACKET B-0285

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/mc_kit/stats.py:69-78`; `src/research/evidence/mother_range_prior.py:122-128` | Drops `None` labels but admits NaN and infinity. NaN contrasts pass the `None` checks; `_sign(NaN)` returns 0, allowing two invalid contrasts to produce `DIAGNOSTIC_PASS`. | Enforce the frozen object’s finite-label population and reject undefined contrasts before comparing signs. | Train and holdout each have 30 agreeing NaN labels and 30 disagreeing finite labels. Both contrasts become NaN; both signs become 0, satisfying sign equality. | Med | 99 | Exclude or explicitly reject non-finite labels before counting cells; require finite contrasts in `verdict`. |

The finite-label requirement appears in `docs/research/mother_range_prior_object.md`. The caller’s `_as_float_y` (`src/research/evidence/queries.py:78`) converts values with `float()` without rejecting non-finite results. `_sign` (`src/research/evidence/magnitude_prior.py:168`) returns 0 when neither comparison succeeds.

**Need to see**

- Whether the actual input population contains non-finite labels is **UNVERIFIED**.
- Historical byte parity and current test outcomes are **UNVERIFIED**; comments describing previous parity runs are not fresh execution evidence.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **CONFIRMED DEFECT**

## PACKET B-0286

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The shown offset conversion, quote filtering, spread calculation, and hourly aggregation are consistent with their stated local contracts. Skipping empty/`None` tick chunks is explicitly documented behavior.

**Need to see**

- **UNVERIFIED:** MT5 `copy_ticks_range` endpoint inclusion. Adjacent chunk queries share a boundary, and returned ticks are neither filtered to the documented half-open interval nor deduplicated. Establish the API’s boundary behavior before classifying this as a defect.
- **UNVERIFIED:** Whether MT5 distinguishes retrieval errors from empty market intervals through `last_error()`, and whether that distinction must invalidate a partially populated measurement.
- Terminal offset accuracy and live results are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **INSUFFICIENT EVIDENCE**

## PACKET B-0287

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/mt5_cost_calibration.py:401-424` | Divides observed commission by twice the entry volume without establishing that both sides of that volume are present in the history window. | Normalize by observed chargeable volume, or restrict the calculation to demonstrably complete round trips. | A still-open one-lot entry with commission −4 produces −2 per lot per side, although the observed leg was charged −4. Partial closes similarly distort the estimate. | Med | 100 | Validate position/window completeness before using the round-trip denominator, or use an explicitly defined observed-leg estimator. |
| 2 | `src/research/mt5_cost_calibration.py:420,449-463` | Returns `MEASURED` whenever a nonzero position commission exists, even if no usable per-lot sample was produced. `compute_c_per_side` subsequently requires a missing `p50`. | Mark an empty normalized sample as unavailable and propagate that status. | An exit-only history window has nonzero commission but no `DEAL_ENTRY_IN` volume. Both statistics dictionaries become `{"n": 0}`, yet status is `MEASURED`; composition then fails on missing `p50`. | Med | 100 | Require nonempty, valid normalized statistics before assigning `MEASURED`; otherwise return an explanatory unavailable status. |

The second failure path is visible in `compute_c_per_side` at lines 690-710: the false `MEASURED` status bypasses the unavailable-component branch.

**Need to see**

- **UNVERIFIED:** Commission currency semantics for non-USD accounts. The extractor labels results USD without checking account currency, but a currency-conversion defect requires confirming the broker/API field units.
- **UNVERIFIED:** The currency represented by `SYMBOL_SWAP_MODE_CURRENCY_SYMBOL`. Checking deposit currency alone does not establish the raw field’s denomination.
- Broker-specific separate commission records and resulting calibration changes are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **CONFIRMED DEFECT**

## PACKET B-0288

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/mt5_cost_calibration.py:894-896` | Calls the prior “TOO CONSERVATIVE” when measured costs are higher, and “TOO GENEROUS” when measured costs are lower. | Describe underestimated costs as optimistic/generous and overestimated costs as conservative. | Measured `c_per_side=0.40` implies round-trip cost 0.80 versus prior 0.40, but the summary calls the lower prior conservative. | Med | 100 | Reverse the labels or state directly that the prior underestimates/overestimates measured costs. |
| 2 | `src/research/mt5_cost_calibration.py:775-788` | With an empty `by_order_type`, writes a CSV with no defined columns or status records, discarding the result’s explicit unavailable status. | Preserve the status-bearing output schema when no slippage was measured. | The CLI’s `--skip-history` path constructs `SlippageResult(by_order_type={}, stop_status=INSUFFICIENT_DATA)`. The writer emits no order-type/status rows. | Low | 100 | Emit the four expected order classes with unavailable statuses and null values, or another explicit status-bearing empty representation. |

The empty-map input is constructed in `scripts/research/xauusd_mt5_cost_calibration.py` under `--skip-history`; its serialized byte representation remains **UNVERIFIED** because nothing was executed.

**Need to see**

- **UNVERIFIED:** The external ZONE-X specification’s quoted ATR constants and programme thresholds. They were not independently established from the local implementation.
- Generated report formatting and downstream CSV-reader behavior are **UNVERIFIED**.

**High-issue pytest tests:** None required; no High issues reported.

Classification: **CONFIRMED DEFECT**

STATUS: DONE

checked: 2026-10-26

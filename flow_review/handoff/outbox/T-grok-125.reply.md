reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed and no tests or scripts were run. Findings below are verified by source inspection; runtime behavior and test outcomes remain **UNVERIFIED**.

## PACKET A-0030

**No findings.**

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No demonstrated semantic violation. | — | — | — | — | — |

The properties and constructor keywords use the same `self.setup` storage. The captured `_n=name` preserves each field’s identity. The real consumer declares `setup` with `default_factory=SetupContext` at `src/config_layer/crt_engine_v2.py:276`.

**Need to see:** None for the stated delegation contract.

**High-issue pytest tests:** None required.

**Disposition: INSUFFICIENT EVIDENCE** of a defect.

## PACKET A-0031

**No findings.**

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No demonstrated semantic violation. | — | — | — | — | — | — |

`wick_bonus` matches its documented four-type mapping and factor. The replay consumer passes normalized wick fractions from `candle_geometry`, consistently with the taxonomy’s documented inputs. Neither reviewed function reads production configuration.

**Need to see:**

- The original handover document’s Tables 3 and 9 to independently verify the source’s claimed fidelity. That fidelity is **UNVERIFIED**.

**High-issue pytest tests:** None required.

**Disposition: INSUFFICIENT EVIDENCE** of a defect.

## PACKET A-0035

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/goal_schema.py:146` | Converts every `RuntimeError` during import or section retrieval into a disabled goal, logging that the section is absent. Registry absence also raises `RuntimeError` (`production_config.py:125`), and missing/empty active pointers raise it during module initialization. | Preserve the documented compatibility fallback for an absent **goal section**, while propagating failures to resolve or load the production configuration. | `load_goal_spec(version="nonexistent_version")` returns a disabled spec when the registry is missing. | Med | 99 | Distinguish missing-section errors from registry/pointer failures; catch only the former. |
| 2 | `src/config_layer/goal_schema.py:153` | Treats any falsy section as absent, bypassing mandatory-key validation. | Reject a present but malformed section, as promised at lines 140–142. | A registry containing `"goal": {}` produces a disabled spec instead of a configuration error. | Med | 100 | Separate section absence from value validation; pass present values through explicit object/schema validation. |
| 3 | `src/config_layer/goal_schema.py:70` | Accepts any nonempty range object, even when it contains only unknown bound names. Every requested bound can consequently become `None`. | Reject unknown bound keys rather than silently discarding a declared constraint. | An otherwise valid section containing `"avg_rr": {"minimum": 2.0}` loads with `avg_rr_min=None`; the RR constraint disappears. | Med | 99 | Validate the allowed bound names for each range and reject unsupported keys. |

**Contract distinction:** Missing-section fallback is explicitly documented in `goal_schema.py:17` and represented by `tests/test_goal_schema.py:74`. It is therefore not independently reported as a defect. The packet’s blanket fail-fast summary omits this compatibility contract. The findings concern broader fallback and malformed-present inputs.

**Need to see:**

- Runtime reproduction and regression-test results: **UNVERIFIED**.
- Whether any deployed caller encounters these malformed inputs: **UNVERIFIED**. No current production impact is claimed.

**High-issue pytest tests:** None required; all findings are Med.

**Disposition: CONFIRMED DEFECT** against the scoped fallback and malformed-configuration contracts.

## PACKET A-0036

**No findings.**

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No demonstrated semantic violation. | — | — | — | — | — | — |

The comparisons and gap signs match their documented meanings. Missing metrics produce `SKIP`; undeclared bounds produce no row. A fully skipped report returning `PASS` is explicitly documented in `GoalReport`, rather than an inferred enforcement requirement. `failed_criteria` selects only rows whose status is `FAIL`.

**Need to see:** None for these contracts. Execution outcomes remain **UNVERIFIED**.

**High-issue pytest tests:** None required.

**Disposition: INTENTIONAL SEMANTIC SEPARATION** between missing measurements and failed criteria.

## PACKET A-0037

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/htf_state.py:68` | Uses rejection comparisons that all evaluate false for NaN, allowing a NaN threshold despite the stated positive-value and ordering constraints. | Reject NaN before accepting the thresholds. | `HTFStateThresholds(1.2, 0.7, float("nan"))` passes construction. Distribution comparisons against that threshold subsequently cannot succeed. | Med | 100 | Explicitly reject NaN, or require finite numeric thresholds before checking positivity and ordering. |

This identifies a constructor validation defect; it does **not** establish that NaN reaches the trading engine. F-078 is not re-reported.

**Need to see:**

- Production reachability of non-finite threshold values: **UNVERIFIED**.
- Runtime reproduction: **UNVERIFIED**.

**High-issue pytest tests:** None required; the finding is Med.

**Disposition: CONFIRMED DEFECT** against the constructor’s threshold constraints.

## PACKET A-0038

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/insight_reporter.py:173` | Derives trade metrics only when the entire metrics dictionary is empty. Any supplied metric suppresses derivation of all missing metrics. | Honor the documented fallback for `win_rate` and `net_rr` when those individual values are absent from `metrics`. | `trades=[{"decision":"EXECUTE","pnl_rr_net":2.0}]`, `metrics={"n_trades":1}` reports win rate and net RR as `N/A`. | Med | 100 | Derive supported trade metrics and fill only missing metric keys, preserving explicitly supplied values. |
| 2 | `src/config_layer/insight_reporter.py:183` | Supplies `max_drawdown=0.0` unconditionally in the trade-derived summary. The narrative presents this as measured drawdown. | Report drawdown as unavailable unless it can be computed with an established equity and unit convention. | An executed losing trade, such as `{"decision":"EXECUTE","pnl_rr_net":-1.0}`, still produces a reported drawdown of zero. | Med | 99 | Use `None`/`N/A`, or compute drawdown from appropriately defined equity data. |
| 3 | `src/config_layer/insight_reporter.py:219` | Accepts the documented `EvalResult` input but substitutes zeros for Gaussian-specific fields that the dataclass does not contain. This fabricates correlation, calibration error and RR statistics. | Report the actual metrics available on `EvalResult`, and mark unavailable statistics as unavailable. | `EvalResult(n_samples=10, accuracy=0.8, precision=0.8, recall=0.8, bucket_stats={}, composite_score=0.7)` yields correlation and calibration error of zero. Its actual fields are defined at `src/training/evaluator.py:217`. | Med | 100 | Dispatch by result schema and use an appropriate narrative context; do not substitute numeric measurements for missing fields. |

**Need to see:**

- An explicit session-level win definition before judging the `>=1.0R` threshold. Whether this should count all positive returns is **UNVERIFIED**; it is not reported as a defect.
- A contract for reconfiguring an existing `get_reporter` singleton before treating ignored subsequent constructor options as a defect.
- Runtime reproduction and narrative output: **UNVERIFIED**.

**High-issue pytest tests:** None required; all findings are Med.

**Disposition: CONFIRMED DEFECT** against the documented reporting and input contracts.

---

📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of A_batch39  
Decision/Output: Reviewed all six packets; reported source-supported findings and verification limits.  
Belief Update / ROI / Goal: Goal: distinguish demonstrated contract violations from unsupported concerns. Action: return review for separate implementation consideration.  
Open Questions: Runtime reproduction and test outcomes remain UNVERIFIED.  
Next Step: Review findings; no changes authorized or performed.  
Log persistence: Omitted under the explicit prohibition on file writes.

STATUS: DONE
checked: 2026-10-26

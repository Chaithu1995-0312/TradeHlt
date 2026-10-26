reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed; no tests or scripts were run. Findings below are based on source inspection. Runtime incidence and proposed test results are **UNVERIFIED**.

## PACKET B-0341

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/secondlow_v1/regime_metrics.py:45,56–59 | Converts an unavailable p70 threshold into `False`, then returns a valid-looking regime row because the threshold is omitted from validation. | Distinguish an unavailable percentile descriptor from a measured value below the threshold. | 100 finite, varying OHLC bars; `purge_pos=99`. ATR200 has its required 100 observations, but ATR14 has only 94 valid observations, fewer than the percentile window’s required 100. The returned p70 flag is nevertheless `False`. | Med | 100 | Require a finite p70 threshold before returning the row, or represent this descriptor as unavailable. |

**Need to see**

- An authoritative Parkinson normalization definition. The supplied spec does not establish its coefficient; normalization correctness remains **UNVERIFIED**.

**High-issue pytest tests:** None required.

**Classification:** CONFIRMED DEFECT.

## PACKET B-0342

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/selection_effect.py:67–85 | Allows non-finite observations into the pooled statistic. With a NaN observation, `obs` becomes NaN, every permutation comparison is false, and the function returns the smallest possible permutation p-value. | Reject undefined observations or return an explicitly undefined test result; an undefined effect must not produce apparent significance. | `groups=[([float("nan")], [0.0])]`, `n_permutations=999`, `seed=1` produces a NaN effect with `p=0.001`. | Med | 100 | Validate that all observations are finite before calculating the effect or permutations. |

**Need to see**

- Whether non-finite outcomes occur in harvested data is **UNVERIFIED**. The inspected `_harvest` caller does not explicitly validate the resulting net-RR.
- `seed_for` resolves to `hashlib.sha256`; no unresolved hashing dependency remains.

**High-issue pytest tests:** None required.

**Classification:** DEFENSE-IN-DEPTH OPPORTUNITY.

## PACKET B-0343

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/shape_statistics.py:250–255,146–164 | Appends non-finite forward-path measurements and counts them toward `n`. NaN forward returns contaminate the mean while contributing `False` to `pct_positive`; the cell can still have `insufficient=False`. | Require valid forward measurements before treating an observation as a measured sample. Invalid paths should fail explicitly or receive a counted exclusion. | A valid signal bar whose horizon-end raw close is NaN. With enough other observations, the cell reaches `min_samples`, reports a NaN mean, and includes the invalid observation in the positive-return denominator. | Med | 99 | Validate the raw values required for each horizon before appending its triple. Reject invalid input or count invalid-path exclusions separately. |

`FeaturePipeline.finalize()` sanitizes its own frame, but this function calculates outcomes from `work`’s raw arrays. Pipeline cleanup therefore does not establish forward-path validity.

**Need to see**

- Occurrence of invalid forward prices in an actual survey corpus is **UNVERIFIED**.
- End-to-end pipeline behavior for the example is **UNVERIFIED**; no execution was performed.

**High-issue pytest tests:** None required.

**Classification:** CONFIRMED DEFECT.

## PACKET B-0344

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/state_entry/evaluate.py:193–200 | Checks negative training mean and BH failure before checking holdout sample sufficiency. | Make the documented verdict precedence agree with the implementation. The module’s displayed ladder places insufficient holdout support in the first verdict category. | Train has 30 negative observations; holdout has none. The code returns `NEGATIVE`, although the first documented category includes `holdout n < 30`. | Low | 98 | Clarify that training failures precede holdout sufficiency, or change the ordering if insufficient support is intended to take precedence. |

The inspected `test_verdict_ladder_negative_and_insufficient` expects `NEGATIVE` for a training-negative cell without holdout observations. This supports treating the discrepancy as documentation drift, rather than changing verdict behavior during review. Test execution remains **UNVERIFIED**.

**Need to see:** None for this documentation discrepancy.

**High-issue pytest tests:** None required.

**Classification:** DOCUMENTATION GAP.

## PACKET B-0345

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/state_entry/extract.py:173–198 | Starts setups only from events whose name contains `SWEEP`. A transition into `SHADOW_PENDING` therefore reuses the previous setup, or is dropped when no previous setup exists. Subsequent shadow transitions can inherit stale direction, sweep/displacement anchors, and duplicate suppression. | Recognize the engine’s actual shadow setup boundary and establish its own context; if the telemetry cannot establish that context, explicitly reject it rather than attaching it to another setup. | An ordinary setup begins at row 0, followed by a new shadow confirmation at row 2 emitting `STATE_TRANSITION(state_to="SHADOW_PENDING")` without a separate sweep event. Its unit is assigned `setup_sweep_row=0`. | High | 99 | Align extraction with shadow telemetry. Emit a complete founding event, or consume an explicit shadow founding transition carrying the necessary direction and anchor identities. |

**Source verification:** `crt_constructor.py:289–294` calls `try_range_to_shadow_pending` on the shadow founding path without recording the ordinary `SWEEP` event. `crt_engine_v2.py:1188–1199` sets the new sweep and direction, then emits a state transition. `_transition` at lines 1132–1151 does not supply those identities to the extractor.

**Need to see**

- Frequency and affected measurements in actual event artifacts are **UNVERIFIED**.
- Recovering the restored displacement anchor also needs sufficient telemetry: `try_shadow_pending_to_expansion` restores prior displacement context without emitting a new `DISPLACEMENT` transition.

**Proposed pytest for High issue — not created or run; failure is predicted by source inspection:**

```python
def test_shadow_foundation_does_not_reuse_previous_setup():
    from datetime import datetime, timedelta
    from research.state_entry.extract import (
        Bar, ENTER_SHADOW_PENDING, extract_units,
    )

    start = datetime(2026, 1, 5)
    bars = [
        Bar(start + timedelta(minutes=15 * i), 100, 101, 99, 100, i)
        for i in range(4)
    ]
    events = [
        {
            "event": "SWEEP",
            "timestamp": bars[0].timestamp.isoformat(),
            "direction": "LONG",
        },
        {
            "event": "STATE_TRANSITION",
            "timestamp": bars[2].timestamp.isoformat(),
            "state_from": "RANGE",
            "state_to": "SHADOW_PENDING",
            "metadata": {"atr": 1.0},
        },
    ]

    units, _ = extract_units(events, bars)
    shadow_units = [
        u for u in units if u.entry_kind == ENTER_SHADOW_PENDING
    ]

    # Correct reconstruction or explicit exclusion is acceptable;
    # attribution to the preceding setup is not.
    assert all(u.setup_sweep_row != 0 for u in shadow_units)
```

**Classification:** CONFIRMED DEFECT.

## PACKET B-0346

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The inspected measurement contract explicitly declares gap modeling for both exit arms and preservation of engine levels for the legacy structural arm. Those differences are intentional. The upstream engine rejects inverted stops when building trades; the legacy branch’s lack of a repeated guard does not establish a defect on the inspected producer path.

**Need to see**

- Actual event/config provenance and numerical parity with a recorded backtest remain **UNVERIFIED**.
- The driver supplies a component cost model accepting `exit_kind` and `direction`; the unresolved `cost_r` call is resolved for that caller.

**High-issue pytest tests:** None required.

**Classification:** INSUFFICIENT EVIDENCE for an additional defect.

---
📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of B_batch39  
Decision/Output: Reviewed all six packets; findings and limitations reported above.  
Belief Update / ROI / Goal: Source inspection identified a shadow setup extraction mismatch and unavailable-value handling risks.  
Open Questions: Runtime incidence, parity, and proposed test execution remain UNVERIFIED.  
Next Step: Review findings before separately authorizing implementation.  
---
STATUS: DONE

checked: 2026-10-26

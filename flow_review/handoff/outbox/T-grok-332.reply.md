reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed and no tests or repository scripts were run. Findings below are supported by source inspection; runtime reproduction and proposed test failures are **UNVERIFIED**.

## PACKET B-0378

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/timeframe_ladder/run.py:454 | Selects event and trade files independently by modification time across every descendant directory, without checking run identity. `execute_timeframe` then treats these as its current run. | Read both artifacts from the completed current run; missing current artifacts must not select historical ones. | Reuse an output directory containing an older trade-producing run. The new run produces no trades, so its writer emits no trades CSV; `_read_artifacts` selects the old trades, potentially alongside new events. | High | 99 | Obtain explicit current-run artifact paths from the runner and verify matching run identities. Treat absent current artifacts explicitly. |

Additional source evidence: `src/runtime/backtest_v2.py:2247` returns without writing an events file when events are empty; the trades writer also conditionally emits its artifact. Recursive historical fallback can therefore affect successful empty runs.

**Need to see**

- Actual affected output directories and run identities to establish whether recorded results were contaminated: **UNVERIFIED**.

**Proposed pytest for High issue 1 — not created or executed; failure UNVERIFIED**

```python
def test_ladder_rejects_artifacts_from_different_runs(tmp_path):
    import pytest
    from research.timeframe_ladder.run import _read_artifacts

    (tmp_path / "XAUUSD_events.jsonl").write_text(
        '{"run_id":"new","event":"TRADE_OPENED","metadata":{"id":"1"}}\n',
        encoding="utf-8",
    )
    (tmp_path / "XAUUSD_trades.csv").write_text(
        "run_id,trade_id\nold,1\n", encoding="utf-8"
    )

    with pytest.raises(ValueError):
        _read_artifacts(tmp_path)
```

## PACKET B-0379

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- None for the supplied functions.

**Pytest tests per High issue:** None; no High issues.

## PACKET B-0380

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/visual_crt/controls.py:137 | `_resolve` rejects every entry lacking a complete 40-bar future window. `long_only_control` silently drops those entries. The arm driver accepts a nonempty shorter future window. | Resolve the long control at every arm entry using the same available future window and exit basis. | An arm entry five bars before corpus end resolves on its next bar; its corresponding long control is dropped before any walk. Even original LONG rows no longer reproduce their arm rows as promised. | Med | 99 | Allow the same truncated future window as `run_arm`, or enforce identical eligibility for both populations under the contract. |
| 2 | src/research/visual_crt/controls.py:233 | Excludes the last eligible random-entry index and silently caps the draw below the requested count. | Include every eligible index and preserve the declared sample size, or explicitly report that size matching is impossible. | With 61 bars, index 20 has exactly 40 future bars, but `hi == lo` returns no controls. With 62 bars and two requested rows, only index 20 is sampled although indices 20 and 21 are eligible. | Med | 100 | Use an exclusive upper bound of `len(bars) - HORIZON_BARS`; validate capacity rather than silently reducing the draw. |

Source cross-check: `src/research/visual_crt/driver.py` accepts entries whenever `future` is nonempty. The V2 contract explicitly requires the random control to have the same count as its arm.

**Need to see**

- Recorded ledgers to quantify omitted tail entries or reduced control counts in existing measurements: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues.

## PACKET B-0381

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/visual_crt/measure.py:279 | Reads `sm["counts"]` unconditionally, but `single_holdout_chronologic([])` returns no `counts` field. An empty arm aborts the measurement before final evidence artifacts are written. | Register an empty arm as INSUFFICIENT and complete reporting for both arms. | `run_arm` returns `[]` for either arm; accessing `sm["counts"]` raises `KeyError`. | Med | 100 | Give empty split manifests the complete result schema, including zero counts. |
| 2 | src/research/visual_crt/measure.py:58 | For one observation, assigns zero standard error and a point interval. `_stats([1.0])` consequently reports `excludes_zero=True`, which the verdict loop interprets as gross-positive evidence despite insufficient power. | Represent singleton uncertainty as unavailable and preserve an INSUFFICIENT interpretation. | One trade with gross R `1.0` yields `ci975=[1.0,1.0]`, `excludes_zero=True`, and `GROSS_POSITIVE_INVESTIGATE`. One negative trade is described as significantly negative. | Med | 100 | Require sufficient observations before publishing inferential intervals or significance verdicts; handle insufficient power explicitly. |

The V2 contract expressly identifies `n=0` and `n<30` as reportable results and describes insufficient populations as neither harmful nor evidence against the object.

**Need to see**

- None to establish these code paths. Their occurrence in recorded runs is **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues.

## PACKET B-0383

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/evidence/visual_crt_prior.py:105 | Converts the 96-bar embargo and 40-bar label horizon into fixed wall-clock durations. It does not inspect entry indices or label endpoints. | Enforce the declared bar embargo and purge every training label whose actual 40-bar horizon overlaps holdout. | A training entry is more than 24 wall-clock hours before holdout, but a market closure leaves fewer than 40 observed bars between them. Its label reaches holdout, yet the entry remains in training. | Med | 98 | Compute the holdout boundary in the admitted bar sequence and purge using actual label endpoints or forward-bar indices. |

Source cross-check: `docs/research/visual_crt_prior_object.md` specifies an embargo of 96 bars and purging training entries whose 40-bar horizon overlaps holdout. Rows already carry `entry_index`.

**Need to see**

- The admitted timestamps and label endpoints around the fixed holdout boundary to determine whether this affected the recorded study: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues.

## PACKET B-0384

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/xau_metals_protocol.py:100 | Ignores the required `sl_atr_mult` argument and substitutes the protocol multiplier without checking agreement. This can silently price costs against a different risk denominator from the supplied gross R. | Enforce the frozen protocol geometry by rejecting mismatched caller geometry, or make the risk denominator explicit and consistently applied. | Caller supplies `sl_atr_mult=2`, `atr_abs=1`, `gross_rr=1`; protocol multiplier is 1 and round-trip cost is 0.40. The function returns 0.60 despite the caller’s risk denominator implying 0.80. | Med | 99 | Validate that the argument equals the protocol value; reject mismatches rather than silently overriding them. |
| 2 | src/research/xau_metals_protocol.py:123 | Counts nonfinite scores toward the minimum sample size and passes them into percentile calculation without validation. | Reject invalid training scores or apply an explicitly declared exclusion policy before fitting thresholds. | Nine finite scores plus one NaN satisfy `a.size >= 10`, but percentile thresholds become NaN, undermining subsequent top/bottom membership comparisons. | Med | 99 | Require finite scores and apply the minimum count after any authorized exclusions. |

**Need to see**

- Whether any caller supplies mismatched geometry or nonfinite scores in recorded runs: **UNVERIFIED**.
- No additional code is needed to establish the missing validation.

**Pytest tests per High issue:** None; no High issues.

STATUS: DONE

checked: 2026-10-26

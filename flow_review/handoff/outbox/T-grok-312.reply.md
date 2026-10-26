reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings are based on source inspection; runtime reproduction and proposed test results are **UNVERIFIED**.

## PACKET B-0227

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

**Need to see:** None outstanding. Read `research.indicators` and `research.contracts.Signal` to resolve the supplied dependencies.

**High-issue pytest tests:** None.

## PACKET B-0229

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

**Need to see:** None outstanding for the reviewed functions. Read `_ensure_source`, `ProductionSpineSource.entries`, trade parsing, ATR calculation, and `Signal`. Actual backtest equivalence and byte-exact floating-point round trips remain **UNVERIFIED**.

**High-issue pytest tests:** None.

## PACKET B-0230

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

**Need to see:** None outstanding. Read `CandleStateEncoder.__init__`, `RegimeLabeler`, the weekly sweep configuration, and the driver's constructor call.

**High-issue pytest tests:** None.

## PACKET B-0231

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/hypotheses/weekly_sweep_reversal.py:130` | Sets reward distance to the entire accumulation-range width, measured from the sweep bar's close. | Target the opposite range boundary, as specified by the module and research configuration. | Range `[99, 101]`; high sweep closes at `100.5`, producing a short. Reward distance becomes `2`, so TP is `98.5`; the opposite boundary is `99`. Symmetrically, a low sweep closing at `99.5` targets `101.5` instead of `101`. This changes measured exits and reward/risk. | High | 100 | For shorts use `entry - wr.l_ref`; for longs use `wr.h_ref - entry`. Reject nonpositive reward distance, then divide by ATR. |

**Need to see:** None outstanding. `research.measurement.forward_walk.signal_geometry` confirms that the target is calculated from entry plus/minus `tp_atr_mult * atr`.

**Proposed pytest test — not created or run; result UNVERIFIED:**

```python
def test_weekly_high_sweep_targets_opposite_boundary():
    from datetime import datetime
    from types import SimpleNamespace as NS

    import pytest

    from research.hypotheses.weekly_sweep_reversal import WeeklySweepReversal
    from research.measurement.forward_walk import signal_geometry

    bars = [
        NS(timestamp=datetime(2024, 1, 1), index=0,
           open=100.0, high=101.0, low=99.0, close=100.0),
        NS(timestamp=datetime(2024, 1, 2), index=1,
           open=100.0, high=101.0, low=99.0, close=100.0),
        NS(timestamp=datetime(2024, 1, 3), index=2,
           open=100.0, high=101.5, low=100.0, close=100.5),
    ]
    hypothesis = WeeklySweepReversal(
        min_accumulation_bars=2,
        max_intraweek_gap_minutes=None,
        encoder=NS(encode=lambda window: NS(direction="DOJI")),
        regime_labeler=NS(label_at=lambda window, index: "N"),
    )

    signals = hypothesis.detect(bars, {}, {"instrument": "TEST"})
    assert len(signals) == 1
    assert signals[0].direction == "short"
    assert signal_geometry(signals[0])[3] == pytest.approx(99.0)
```

Source tracing predicts the final assertion receives `98.5`.

## PACKET B-0232

No findings in the supplied functions.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

**Need to see:** None outstanding. Read `TrajectoryBatch`, `build_for_N`, and pipeline finalization to check the normal producer path. The frozen feature-list mismatch is reported under B-0233, where feature selection occurs.

**High-issue pytest tests:** None.

## PACKET B-0233

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/ic002_entry_evolution/build_trajectories.py:187`, `:199`, `:205` | Checks, records, and builds with `TRAJECTORY_FEATURE_IDS`, whose last element is `candles_since_sweep` (`schema.py:25`). Loading the preregistration does not validate that list. | Use the frozen experiment's feature list, whose last element is `candles_since_retest` (experiment-definition JSON:66), or stop on disagreement. | A frame containing `candles_since_sweep` passes validation and produces a different experiment. A frame containing every preregistered feature but lacking `candles_since_sweep` is rejected. | High | 100 | Validate the ordered feature list against preregistration before building; reconcile the implementation through an explicitly authorized contract decision. |
| 2 | `src/research/ic002_entry_evolution/io_util.py:73` | Keeps a row with null feature values whenever `engine_crt_score` is non-null; even with a null engine score, a non-null body ratio bypasses exclusion. | Enforce the preregistered exclusion of warmup-null feature rows independently of engine-score availability. | An entry with a valid index, `engine_crt_score=0.5`, and all feature snapshot values null is appended. If its index exists in the rebuilt frame, `build_for_N` can include it despite the population exclusion. | Med | 98 | Validate the required feature snapshot fields explicitly and exclude ineligible entries before trajectory construction. |
| 3 | `src/research/ic002_entry_evolution/build_trajectories.py:108` | Applies forward-history eligibility separately for each N, allowing different entry populations across batches. | Apply the preregistered eligibility rule `entry_index + max(N) < len(series)` to the shared population before slicing batches. | With 100 source bars and entry index `90`, the N=4 and N=8 batches include the entry while N=16 excludes it. The preregistration's maximum-N eligibility excludes it from all batches. | Med | 99 | Filter entries once using the largest requested horizon and required contiguous source indices, then build each N from that population. |

**Need to see:** None outstanding for these source discrepancies. The feature-list conflict is between the frozen JSON/human preregistration and implementation; historical run contamination and the number of affected entries are **UNVERIFIED**.

**Proposed pytest test for High issue 1 — not created or run; result UNVERIFIED:**

```python
def test_ic002_feature_ids_match_frozen_experiment():
    from research.ic002_entry_evolution.io_util import load_prereg
    from research.ic002_entry_evolution.schema import TRAJECTORY_FEATURE_IDS

    expected = tuple(load_prereg()["trajectory"]["feature_ids"])
    assert TRAJECTORY_FEATURE_IDS == expected
```

Source inspection predicts a mismatch at the final feature: `candles_since_sweep` versus `candles_since_retest`. The existing `tests/research/test_ic002_entry_evolution.py::test_prereg_matches_schema_constants` also contains this comparison; its execution status is **UNVERIFIED**.

STATUS: DONE

checked: 2026-10-26

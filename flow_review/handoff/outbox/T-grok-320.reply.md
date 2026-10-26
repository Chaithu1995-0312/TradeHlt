reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed and no tests or scripts were run. Runtime behavior and proposed test outcomes remain **UNVERIFIED**; findings below follow from source inspection.

## PACKET B-0289

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_open_close_label.py:234–282 | Compares bars across snapshots without checking their symbols. Different instruments at the same timestamp can satisfy the mutation requirement. | Require both snapshots to describe the same instrument before interpreting differences as mutation of one bar. | A: XAUUSD at 12:07, bar timestamp 12:00. B: EURUSD at 12:16, bar timestamp 12:00. Different prices produce `OPEN`. | Med | 99 | Reject symbol mismatches with an explicit insufficient-evidence reason. |
| 2 | src/research/ohlcv_open_close_label.py:215–218 | A live snapshot with NaN skew passes the staleness guard because comparison with NaN is false. Deserialization accepts `"NaN"` through `float()`. | Require a finite measured skew for live evidence. | An otherwise qualifying live pair with `wall_clock_skew_seconds="NaN"` can receive an OPEN/CLOSE verdict. | Med | 100 | Reject nonfinite skew before applying the threshold. |
| 3 | src/research/ohlcv_open_close_label.py:121–130 | Caches the artifact digest by pathname alone. Subsequent verification can reuse a digest after the file changes or disappears. The decorator is present in repository source but omitted from the packet excerpt. | Bind each verification to the current artifact contents. | Verify the admitted CSV, replace its contents at the same path, then verify again within the same process. The earlier digest remains cached. | Med | 100 | Remove the cache or invalidate it using reliable file identity and change information. |

Need to see: None for these findings.

High-issue pytest tests: None; no High findings.

## PACKET B-0290

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_open_close_label.py:491–492, 498–499 | Leaves snapshot-read and report-write failures uncaught. These escape `main()` instead of following the documented exit-code contract. | Preregistration §9.5 specifies exit code 2 for capture/IO failures. | `score --a missing.json --b existing.json`, or an output destination that cannot be written. | Med | 99 | Catch filesystem failures around input/output operations and return 2 with a diagnostic. |

Need to see:

- **DOCUMENTATION GAP / TruthConflict:** The module says synthetic scoring never flips G-06, but preregistration §9.2 explicitly derives its tri-state from the verdict alone. `_finalize()` follows that table, and `tests/test_ohlcv_open_close_label.py:75–87` explicitly expects a synthetic OPEN to grant G-06. Section 9.3 separately withholds executable proof. Clarification is needed on whether G-06 fields are hypothetical classification or governance eligibility; the conflicting wording alone does not establish a code defect.
- `_iso` was resolved by reading the nested helper at source lines 324–327.

High-issue pytest tests: None; no High findings.

## PACKET B-0291

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_tick_attribution.py:395, 423–428 | Allows discovery and holdout from the same capture to produce `ATTRIBUTED`. It records `independent_captures=False` afterward without changing the outcome. | Preregistration §4 requires a separate holdout capture with a different `fetched_at`; otherwise confirmation remains pending. | Pass the same live snapshot as both arguments, with exactly one surviving candidate. | High | 100 | Validate capture independence before using holdout data to confirm attribution. |
| 2 | src/research/ohlcv_tick_attribution.py:410–411, 423–428 | Scores V2 without checking whether holdout bars overlap discovery. Different fetch times can even yield `independent_captures=True` while reusing every discovery bar. | Preregistration §8.3 requires a different capture and **no bar shared with discovery**. | Two captures one minute apart contain the same three bars; C9 matches all three. The report emits `ATTRIBUTED_V2`. | High | 100 | Check normalized bar identities for overlap before V2 scoring; withhold confirmation when overlap exists. |
| 3 | src/research/ohlcv_tick_attribution.py:388–391, 396–420 | Returns immediately on stale input, omitting candidate tables and fields emitted on other paths. | Preserve the declared report shape and the preregistered candidate-by-bar evidence table regardless of outcome. | A stale discovery snapshot containing populated candidate counts returns only base metadata, outcome and reason. | Med | 99 | Initialize the complete report shape and preserve available evidence tables before returning an insufficient outcome. |
| 4 | src/research/ohlcv_probe_report.py:53–62 | Caches the admitted-artifact digest solely by pathname, allowing stale binding results within a process. | Verify the artifact currently present. | Hash the CSV, change or delete it, then build another report in the same process. | Med | 100 | Remove or correctly invalidate the digest cache. |
| 5 | src/research/ohlcv_probe_report.py:104–107 | Accepts NaN skew as passing the live-feed staleness check. | Reject a nonfinite measurement as insufficient evidence. | A live discovery snapshot with NaN skew reaches attribution scoring. | Med | 100 | Require finite skew before comparing its magnitude. |

Need to see: None for these findings. `ProbeSnapshot` and its defaults were inspected.

Proposed pytest regressions for the two High findings follow. These are response text only: **not created or run; execution UNVERIFIED**.

```python
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from research.ohlcv_probe_report import ProbeSnapshot, SOURCE_LIVE
from research.ohlcv_tick_attribution import (
    FROZEN_CANDIDATE_IDS,
    OUTCOME_ATTRIBUTED_V2,
    OUTCOME_PENDING_HOLDOUT,
    V2_CANDIDATE_ID,
    build_report,
)


def _discovery():
    start = datetime(2026, 9, 2, 12, tzinfo=timezone.utc)
    bars = []
    for i in range(3):
        counts = {cid: 11 for cid in FROZEN_CANDIDATE_IDS}
        counts["C0_len"] = 10
        counts[V2_CANDIDATE_ID] = 10
        bars.append({
            "T": (start + timedelta(minutes=15 * i)).isoformat(),
            "tick_volume": 10,
            "candidates": counts,
        })
    return ProbeSnapshot(
        fetched_at=start + timedelta(minutes=65),
        symbol="XAUUSD",
        source=SOURCE_LIVE,
        wall_clock_skew_seconds=0.0,
        payload={"bars": bars},
    )


def test_same_capture_cannot_confirm_v1():
    disc = _discovery()
    report = build_report(disc, disc, verify_admitted=False)
    assert report["outcome"] == OUTCOME_PENDING_HOLDOUT
    assert report["winner"] is None


def test_v2_cannot_confirm_on_discovery_bars():
    disc = _discovery()
    hold = replace(
        disc,
        fetched_at=disc.fetched_at + timedelta(minutes=1),
    )
    report = build_report(disc, hold, verify_admitted=False)
    assert report["v2_outcome"] != OUTCOME_ATTRIBUTED_V2
```

Source inspection predicts that the first test encounters `ATTRIBUTED`, and the second encounters `ATTRIBUTED_V2`.

## PACKET B-0293

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. The omitted candidate helpers were inspected. Counting the first quote in `_price_changed()` matches the explicit fixture expectation in `test_c3_counts_only_price_changing_ticks`; no contrary first-tick convention was established.

High-issue pytest tests: None.

## PACKET B-0294

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_tick_attribution.py:227, 241–245 | Uses list length as the number of holdout bars, allowing duplicate records to satisfy the three-bar minimum. | Require three distinct holdout bars before issuing `ATTRIBUTED_V2`. | Supply three copies of one record with the same actual bar timestamp and matching C9 count. It reports three holdout bars and attribution. | Med | 98 | Reject duplicate normalized bar identities, or count distinct validated bars toward the minimum. |

Need to see: None. Discovery-overlap enforcement belongs to `build_report()` and is reported under B-0291.

High-issue pytest tests: None; no High findings.

## PACKET B-0295

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_tick_attribution.py:447–451, 466–469 | Capture writes an intentional failure artifact containing only `ok` and `error`. The attribution command passes that artifact directly to `snap_from_dict()`, which requires `fetched_at` and raises `KeyError`. | Recognize capture-failure artifacts and report insufficient evidence through a defined failure path. | Feed `{"ok": false, "error": "clock=unavailable"}` from a failed capture to `attribute --discovery`. | Med | 100 | Inspect `ok` before deserialization for both discovery and holdout; emit a structured insufficient report with the capture error. |

Need to see: None. `ProbeError`, `ProbeSnapshot`, serialization and scoring helpers were inspected.

High-issue pytest tests: None; no High findings.

STATUS: DONE

checked: 2026-10-26

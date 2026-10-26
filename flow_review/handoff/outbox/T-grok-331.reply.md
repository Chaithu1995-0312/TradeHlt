reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed for all six packets. No files were changed, and no tests or scripts were run. Findings below are supported by source inspection; runtime reproduction and proposed test outcomes are **UNVERIFIED**.

## PACKET B-0372

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None.

High-issue pytest tests: None.

## PACKET B-0373

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — | — |

Need to see: None. The directional sample-size defect belongs to B-0377, where the caller computes the directional intervals.

High-issue pytest tests: None.

## PACKET B-0374

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — | — |

Need to see: None. The inspected CSV loader rejects duplicate or non-increasing timestamps, and the resampler documents its trailing-bucket omission.

High-issue pytest tests: None.

## PACKET B-0375

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/timeframe_ladder/run.py:59` | Always reports `DECLARED_PARENT_PATH`, although the hash, size and candle metadata come from the supplied `path`. This misattributes file provenance and prevents the downstream path comparison from detecting an alternate input path. | Report the actual file read, using a consistent path representation for downstream validation. | `parent_file_identity(Path("alternate/parent.csv"))` reports `data/XAUUSD_M15.csv`. A byte-identical copy also passes the downstream hash/window checks under that incorrect path. | Med | 100 | Derive the reported path from the supplied path; normalize actual and declared paths consistently in `assert_declared_parent`. |

Need to see: None. The loader, timestamp parser, `Candle` definition and downstream identity check were inspected.

High-issue pytest tests: None.

## PACKET B-0376

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — | — |

Need to see: None. The upstream path misattribution is reported once under B-0375.

High-issue pytest tests: None.

## PACKET B-0377

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/timeframe_ladder/run.py:349–352,366–369,384–388` | Checks only the pooled cluster count, then computes directional confidence bounds for any nonempty side. A single profitable SHORT cluster produces a degenerate positive SHORT interval and can help produce `CONTINUE`. | Apply the power floor to each directional assessment. Preregistration §8 requires SHORT n ≥ 30; §14.1 makes n the cluster count and requires separate LONG/SHORT assessments. An underpowered side must remain insufficient. | Thirty independent LONG clusters and one independent SHORT cluster, all with `net_r=1`, `passive_r=0`; constant candle closes make random-control means zero. Both directional bounds become positive and the pooled verdict is `CONTINUE`, despite only one SHORT cluster. | High | 98 | Count clusters separately for LONG and SHORT. Carry directional sufficiency into the report/verdict and prevent `CONTINUE` or directional-beta conclusions based on an underpowered side. |

Need to see: None. `assign_clusters`, `verdict`, passive/random controls and preregistration §§8 and 14.1 were inspected.

Proposed pytest for High issue 1 — **not run; failure on current code is UNVERIFIED by execution**:

```python
def test_underpowered_short_side_cannot_continue():
    from types import SimpleNamespace
    from research.timeframe_ladder.run import assemble_report, funnel_counts

    rows = [
        {
            "entry_idx": 3 * i,
            "exit_idx": 3 * i + 1,
            "sweep_idx": 3 * i,
            "direction": "long" if i < 30 else "short",
            "holding": 1,
            "risk": 1.0,
            "net_r": 1.0,
            "passive_r": 0.0,
        }
        for i in range(31)
    ]
    walk = {
        "rows": rows,
        "n_journal": 31,
        "n_floored": 0,
        "n_atr_unpublished": 0,
        "n_price_fallback": 0,
        "n_walk_failed": 0,
        "n_diagnostic_failed": 0,
        "notes": [],
    }
    report = assemble_report(
        timeframe="H1",
        parent={
            "path": "synthetic.csv",
            "n": 94,
            "first": "synthetic-start",
            "last": "synthetic-end",
            "sha256": "synthetic",
        },
        projected_n=94,
        funnel=funnel_counts([], 31),
        walk=walk,
        candles=[SimpleNamespace(close=100.0) for _ in range(94)],
    )

    assert report["n_clusters"] == 31
    assert report["verdict"] != "CONTINUE"
```

STATUS: DONE

checked: 2026-10-26

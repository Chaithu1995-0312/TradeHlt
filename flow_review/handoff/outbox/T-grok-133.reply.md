reviewer: codex (read-only fallback while Grok balance was exhausted)

Review completed using file reading and search only. No files were changed; no tests or scripts were run. Findings describe source-visible behavior. Runtime reproduction and proposed test results are **UNVERIFIED**.

## PACKET A-0226

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/live_rail/ohlcv_replay_port.py:59–63 | Checks required header presence but accepts duplicate headers. `DictReader` silently keeps the last value for a repeated name. | Reject ambiguous OHLCV headers before reading rows. | Header `timestamp,open,high,low,close,volume,volume`, followed by a row ending `100,0`: the original volume is silently replaced by zero. | Med | 100 | Call the existing `require_unique_ohlcv_headers` on `reader.fieldnames` before parsing rows. |
| 2 | src/inout/live_rail/ohlcv_replay_port.py:78–87 | Appends a row before checking `limit`; zero and negative limits therefore return one row. | Reject nonpositive limits explicitly, or enforce the cap before appending. | A valid corpus with `limit=0` produces one injected bar despite the CLI describing this as a row cap. | Low | 100 | Validate that a supplied limit is positive before opening the corpus. |

**Need to see:** None for these findings. `ClosedBar.validate()` and `validate_ohlcv_row()` were read; numeric candle validation is performed on the bar-injection path.

**High-issue pytest tests:** None required.

## PACKET A-0227

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/live_rail/ohlcv_replay_port.py:143–160, 208–221 | Expands source prices without validating their OHLC relationship. Aggregation can silently repair an invalid source candle. The supplied round-trip assertion is never invoked by the runtime replay path. | Reject invalid source OHLCV and enforce source-versus-produced fidelity during replay. | Source `open=100, high=99, low=98, close=100, volume=10` yields individually valid ticks; BarBuilder rebuilds `high=100`, which passes candle validation. | Med | 100 | Validate each source row before expansion and wire `assert_round_trip` into the replay consumer before accepting reconstructed bars. |
| 2 | src/inout/live_rail/ohlcv_replay_port.py:151–152 | Subtracts a fixed `0.05` from every synthetic price, making valid low-price candles impossible to replay. | Produce positive synthetic quotes for every supported positive source price. | A valid flat candle priced at `0.04` produces `bid=-0.01` and fails tick validation. | Med | 100 | Use an explicit instrument-aware synthetic spread policy that preserves positive bids. |

The fidelity finding was checked against `BarBuilder.on_tick()`, `LiveRailOrchestrator.run_until_exhausted()`, and source searches for `assert_round_trip` and `expected_bars`. The runtime contains no invocation of the assertion.

**Need to see:** A declared replay price-domain restriction, if replay is intentionally limited to instruments whose prices always exceed `0.05`. No such restriction was found in the inspected replay configuration.

**High-issue pytest tests:** None required.

## PACKET A-0228

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/live_rail/tickdb_adapter.py:71–74 | Computes the requested replay delay, then caps every delay at one second, accelerating longer gaps independently of `speed_mult`. | Preserve the requested replay timing when a positive speed multiplier is supplied. | Consecutive ticks 60 seconds apart with `speed_mult=1` request only a one-second sleep. | Med | 98 | Sleep for the computed duration, or use interruptible chunks whose total equals that duration. |

**Need to see:**

- An explicit contract authorizing the one-second timing cap; none appears in the inspected adapter or configuration.
- A contract for sequence continuity across records with missing `seq`. The current code resets `last_seq` to `None`, so `1, None, 100` passes. Whether mixed sequenced/unsequenced input must be rejected is **UNVERIFIED**.

The nonfinite-number validation defect is reported under A-0229, where its implementation is under review.

**High-issue pytest tests:** None required.

## PACKET A-0229

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/live_rail/types.py:73–78 | Relies on ordering comparisons, which do not reject NaN. Also accepts positive infinity in `ask`, `last`, and `size` under otherwise valid inputs. | Reject nonfinite prices and sizes at the normalized tick boundary. | `bid=100, ask=101, last=NaN, size=1` passes validation; so does a tick with finite prices and `size=Infinity`. | High | 100 | Require `math.isfinite` for `bid`, `ask`, `last`, and `size` before checking positivity, spread ordering, and size sign. |

**Need to see:** None for this finding. Later candle validation does reject nonfinite OHLCV, but it does not make the tick validator fail closed.

**Proposed pytest test — not created or executed; failure is UNVERIFIED:**

```python
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from inout.live_rail.types import ClockBasis, NormalizedTick, VenueName


@pytest.mark.parametrize(
    "field,value",
    [
        ("bid", float("nan")),
        ("ask", float("nan")),
        ("last", float("nan")),
        ("size", float("nan")),
        ("ask", float("inf")),
        ("last", float("inf")),
        ("size", float("inf")),
    ],
)
def test_normalized_tick_rejects_nonfinite_numbers(field, value):
    tick = NormalizedTick(
        ts=datetime(2026, 1, 2, tzinfo=timezone.utc),
        symbol="XAUUSD",
        bid=100.0,
        ask=101.0,
        last=100.5,
        size=1.0,
        seq=1,
        clock_basis=ClockBasis.BROKER_LOCAL,
        venue=VenueName.TICKDB,
        raw_kind="replay",
    )
    with pytest.raises(ValueError):
        replace(tick, **{field: value}).validate()
```

## PACKET A-0230

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/mt5_candle_fetcher.py:179–211 | Checks whether the raw API result is empty, but does not check whether the subsequent `[start,end)` filter removes every row. It can then overwrite the output with a header-only CSV and return success. | Reject an empty effective fetch before opening the output file. | A nonempty API response contains only a bar exactly at `end_dt`; line 190 excludes it, leaving `uniq=[]`. | Med | 100 | Check that `uniq` is nonempty after filtering and before `_write_csv`. Preserve an existing output when the effective result is empty. |

The supplied-result behavior follows directly from the filter and writer. Whether a particular terminal produces this boundary-only response is **UNVERIFIED**.

**Need to see:** The MT5 symbol-name matching contract to determine whether uppercasing broker-specific names in `from_section()` is safe. This was not treated as a confirmed defect.

**High-issue pytest tests:** None required.

## PACKET A-0231

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/mt5_candle_fetcher.py:240–246 | Stops probing after the first empty window, assuming a deeper window cannot contain data. | Continue probing deeper windows when a shorter window is empty, unless an explicit API failure requires aborting. | An inactive symbol has no bars in the last 30 days but has bars 40 days ago. The 30-day probe is empty, so the 60-day probe is never attempted. | Med | 98 | Distinguish API errors from empty results and continue the declared depth search for empty windows. |
| 2 | src/inout/mt5_candle_fetcher.py:271–280 | Converts `symbols_get() is None` into an empty successful discovery result, despite the adjacent comment identifying `None` as a terminal failure. | Surface symbol-enumeration failure separately from a successful empty result. | Initialization succeeds, but `symbols_get()` returns `None`; `discover_symbols(["CRYPTO"])` returns `[]`, silently omitting discovery from the caller’s work. | Med | 100 | Store the result, raise with `mt5.last_error()` when it is `None`, and iterate normally over an empty tuple. |

**Need to see:**

- Terminal evidence for the inactive-symbol probe scenario; actual broker reproduction is **UNVERIFIED**.
- The acquisition contract for excluding an unfinished current candle. `fetch_recent()` retains every returned row, but terminal inclusion behavior and the required closure policy remain **UNVERIFIED**.

**High-issue pytest tests:** None required.

---

📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of A_batch47  
Decision/Output: Reviewed all six packets; returned findings and one proposed regression test.  
Belief Update / ROI / Goal: Source inspection identified integrity and failure-reporting gaps requiring implementation review.  
Open Questions: Runtime reproduction and test results remain UNVERIFIED.  
Next Step: Authorized implementation and targeted verification. Log persistence omitted under the explicit no-write instruction.

STATUS: DONE
checked: 2026-10-26

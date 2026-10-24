I'll read the handoff and follow it exactly, using only file reads and search. No edits and no commands.The packet file is in. I’ll read the functions and constants each finding depends on, and check for a KNOWN list so those items are not repeated.## PACKET B-0002

Reviewed `src/data_ingestion/clock_detector.py` (lines match the packet). No `KNOWN` list in this packet. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/clock_detector.py:343-345` | With `t2.status == NO_REFERENCE` and `t3.opens_at_utc_midnight`, `_verdict` returns `LOOKS_UTC` at `low`. The flag is the file clock's modal first bar equal to `00:00`. | A midnight open in the file's own labels is consistent-with evidence only. The verdict token should stay `INCONCLUSIVE` until a declared-UTC reference exists. The module docstring records that a within-file day boundary absorbs the offset. | One series, no `reference`, every session's first bar at `00:00` (a fixed UTC+2 feed whose file labels local midnight as `00:00`). Result: `LOOKS_UTC` / `low`. | Med | 86 | Return `VERDICT_INCONCLUSIVE` on the no-reference branch. Keep the `00:00` fact in `reasoning`. |
| 2 | `src/data_ingestion/clock_detector.py:359-361`, `396-398` | The correlation cap reads only `t1.min_regime_correlation`. When T1 is `INSUFFICIENT`, that key is absent, `weak` is false, and a T2 shift with `abs(shift) < 0.10` returns `LOOKS_UTC` at `medium`. T2's own `correlation` is printed and then ignored. | A shift taken from a flat profile peak stays below a named clock. The same floor `_MIN_CORR_HIGH` (0.60) should bind the T2 correlation on this fall-through. | T2 `status=OK`, `shift_hours=0.0`, `correlation=0.05`, `days=30`; T1 `status=INSUFFICIENT`. Result: `LOOKS_UTC` / `medium`. | Med | 88 | If `t2["correlation"] < _MIN_CORR_HIGH`, return `INCONCLUSIVE` / `low`. |
| 3 | `src/data_ingestion/clock_detector.py:384-387` | If T1 says the feed observes DST and T4's `calendar` is anything other than `AMERICA_NEW_YORK` or `EUROPE` (`AMBIGUOUS` or `INSUFFICIENT`), the verdict is `LOOKS_MT5_SERVER_NY_DST` at `medium`. | An unresolved NY-vs-EU test should stay `INCONCLUSIVE`. `AMBIGUOUS` means the mismatch window was measured and the two calendars were within `_STEP_TOL` (0.25h). | T1 step `+1.0` (`DST`); T4 `status=OK`, `calendar=AMBIGUOUS` (`distance_to_ny_summer` and `distance_to_eu_winter` both `0.4`). Result: `LOOKS_MT5_SERVER_NY_DST` / `medium`. | Med | 84 | Return `VERDICT_INCONCLUSIVE` unless `calendar == AMERICA_NEW_YORK`. Keep a named NY token for the NY branch only. |
| 4 | `src/data_ingestion/clock_detector.py:161-168` | The second return value is `empty` (NaN bins before `fillna`). The docstring names that slot `bins_filled`. | The returned count should be the empty-bin count under that name, so a caller cannot publish it as bins measured. | 96 bins, 4 empty (the documented 00:00 hour). Return is `(profile, 4)`. | Low | 93 | Return `empty` under the name `empty_bins`. |

Need to see:
- None for these five functions. `_eu_is_dst_on_date` (`clock_detector.py:96-99`) and `_ny_is_dst_on_date` (`broker_clock.py:61-72`) match the T4 premise that a US/EU mismatch day is NY-on and EU-off.
- Execution: UNVERIFIED. This session did not run Python or pytest.

## PACKET B-0003

Reviewed `clock_detector.py` and `ohlcv_schema.py`. `resolve_ohlcv_headers` maps alias `time` and `date` onto `timestamp` (`ohlcv_schema.py:96`). `OHLCV_DATE_FORMATS` includes day-first `%d/%m/%Y %H:%M` (`ohlcv_schema.py:174-179`). `parse_ohlcv_timestamp` raises on a miss (`ohlcv_schema.py:182-191`). No `KNOWN` list. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/clock_detector.py:119-129` | `resolve_ohlcv_headers` treats a `time` or `date` column as the timestamp, so `"timestamp" in resolved` is true and the date+time concatenation never runs. A split file is loaded as the time-of-day column alone. | A split `date` + `time` pair should be concatenated, which is what `resolve_ohlcv_column_indices` already does (`ohlcv_schema.py:153-166`). | Headers `date,time,open,high,low,close,volume` and a row `02/01/2024,00:15,1,2,0.5,1.5,10`. The frame's timestamp is the string `00:15`, and every bar collapses onto one inferred date. T1/T3/T4 then run on that single day. | High | 95 | Call `resolve_ohlcv_column_indices` (or skip the `time`/`date` aliases when both columns exist) and concatenate before `to_datetime`. |
| 2 | `src/data_ingestion/clock_detector.py:133-136` | `pd.to_datetime(..., errors="coerce")` then `dropna` deletes unparseable timestamps and continues. No `format` and no `dayfirst=True`, so this path does not use `parse_ohlcv_timestamp` / `OHLCV_DATE_FORMATS`. `rows_inspected` counts only survivors. | An unparseable timestamp is a schema violation and must fail fast. Ambiguous numeric dates follow the day-first format in `OHLCV_DATE_FORMATS`. | File with `32-15-2025 00:15` plus a later valid row: the bad row disappears and `detect_clock` still returns a verdict. A combined value `02/01/2024 00:15` is read month-first (2 Feb) by pandas' default. | High | 90 | Parse with `parse_ohlcv_timestamp`. Raise `ValueError` on the first failure. Day-first claim for `02/01/2024` is UNVERIFIED by execution; the call has no format and `dayfirst` is left at the library default. |
| 3 | `src/data_ingestion/clock_detector.py:197-200` | `_MIN_DAYS_SUBSET` (20) is applied only to the candidate's unique dates after the mask. The reference side is not counted. | Both sides of the overlap need at least 20 days. A one-day reference profile can still return `status=OK` and feed T1/T2. | Candidate has 30 masked days; reference has 1 day in that mask. `days` is 30, the reference profile is that single day, and a shift is emitted. | Med | 82 | Set `days` from the intersection of the two date sets and threshold that. |
| 4 | `src/data_ingestion/clock_detector.py:222-223` | On the OK path the empty-bin count is stored as `filled_bins_candidate` / `filled_bins_reference`. The INSUFFICIENT path (`206-207`) stores the same number as `empty_bins_*`. | The OK-path keys should be the empty-bin count. A reviewer reading `filled_bins: 4` on a 96-bin profile treats a dense profile as 4 measured bins. | XAUUSD-style day, 4 empty bins of 96, profiles succeed. Evidence says `filled_bins_candidate: 4`. | Med | 94 | Rename the OK-path keys to `empty_bins_candidate` and `empty_bins_reference`. |
| 5 | `src/data_ingestion/clock_detector.py:132-137` | After the presence check, rows are not passed through `validate_ohlcv_row`. Negative ranges from `high < low` enter the z-scored profile. Phase-3 is skipped on purpose (`clock_detector.py:51-52`). Phase-2 is skipped as well. | Integrity failures should fail fast before a shift is computed. The Phase-3 bypass is the documented raw read. | One bar with `high=1`, `low=2` in an otherwise normal file. That bin's mean range moves and can move `best_shift`. | Low | 80 | Run `validate_ohlcv_row` per row, or `validate_ohlcv_frame` after the rename. |

Need to see:
- None. The scan/review caller builds `reference` with `load_raw_ohlcv` (`scripts/governance/review_ohlcv_clocks.py:70-77`), so the reference has the same timestamp parser as the candidate.
- Execution: UNVERIFIED.

### Tests (High)

```python
def test_load_raw_combines_split_date_and_time(tmp_path):
    p = tmp_path / "split.csv"
    p.write_text(
        "date,time,open,high,low,close,volume\n"
        "02/01/2024,00:15,1,2,0.5,1.5,10\n"
        "02/01/2024,00:30,1,2,0.5,1.5,11\n"
    )
    df = load_raw_ohlcv(p)
    assert str(df["timestamp"].iloc[0]) == "2024-01-02 00:15:00"
    assert df["timestamp"].dt.normalize().nunique() == 1
    assert df["timestamp"].iloc[0].day == 2  # day-first


def test_load_raw_rejects_unparseable_timestamp(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text(
        "timestamp,open,high,low,close,volume\n"
        "32-15-2025,1,2,0.5,1.5,10\n"
        "2024-01-02 00:15:00,1,2,0.5,1.5,10\n"
    )
    with pytest.raises(ValueError):
        load_raw_ohlcv(p)
```

Both fail on the current function: the first never concatenates `date`+`time`; the second drops the bad row and returns the remaining one. Not executed.

## PACKET B-0023

Source of `historical_fetcher.py` is 4 lines below the packet paste. Behavior below is the file. The packet's `interval_sec * 1.5` is `_FT["fetch_gap_tolerance"]` at `historical_fetcher.py:379`. The active config `v2_htfcrt_2026_08` sets that key to `1.5`, so the threshold matches the paste. No `KNOWN` list. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/historical_fetcher.py:318-320` | If `psycopg2` imports, `load` returns `_load_from_db` even when that list is empty. CSV runs only after an exception. `detect_gaps` then sees `len(rows) < 2` and returns `[]`. The docstring at `309` says the fallback includes an empty DB result. | An empty DB result should fall through to `{pair}_{timeframe}.csv`, per the module priority chain. | DB is up, `EURUSD/M15` has 0 rows, `data/EURUSD_M15.csv` has a gapped series. `detect_gaps` returns `[]`. | High | 95 | If `_load_from_db` returns `[]`, call `_load_from_csv`. |
| 2 | `src/data_ingestion/historical_fetcher.py:534-537`, `559-567`, `570-579` | `_parse_csv_ts` tries six hard-coded header names, parses with `_parse_date` (`%Y-%m-%d`, `%Y-%m-%dT%H:%M:%S`, `%Y-%m-%dT%H:%M:%SZ`), and on failure the row is `continue`d. Canonical forms in `OHLCV_DATE_FORMATS` (`2024-01-02 00:15:00`, `2024.01.02 00:15`, `02/01/2024 00:15`) miss every format. Header `Timestamp` / `Open Time` passes `resolve_ohlcv_headers` and then matches none of the `row.get` names. A file of unparsed rows becomes `[]`, and `detect_gaps` returns `[]`. `%Z` matching a trailing `Z` was not executed. | Timestamps should go through `parse_ohlcv_timestamp` on the resolved timestamp header. An unparseable value should raise. | CSV header `timestamp` and cells `2024-01-02 00:15:00`, three M15 bars with one missing slot. `load` returns `[]`. `detect_gaps` returns `[]`. | High | 93 | Resolve the timestamp header, call `parse_ohlcv_timestamp`, raise on `ValueError`. |
| 3 | `src/data_ingestion/historical_fetcher.py:547` | `_load_from_csv` returns rows in file order. `load`'s docstring says ascending `ts`. `detect_gaps` (`377-379`) treats a negative delta as "no gap". | Sort by `ts` before return, and reject duplicate timestamps. | Two swapped M15 rows: deltas are `-900` then `1800`. The real neighbor gap is invisible; the `1800` delta is reported. | Med | 90 | `rows.sort(key=lambda r: r.ts)` before return. Raise on equal timestamps. |
| 4 | `src/data_ingestion/historical_fetcher.py:446`, `538` | The end bound is exclusive at UTC midnight of the date string. `ts >= start` and `ts < end`. `--end 2024-01-02` keeps nothing from 2 Jan. `start == end` matches nothing. | The CLI help is `YYYY-MM-DD` with no exclusive-end statement. A date-only end should include that calendar day, or the help and the return value should state the half-open bound. | `load("EURUSD","M15","2024-01-01","2024-01-01")` on a file of that day's bars returns `[]`. | Med | 92 | Parse a date-only end as the next midnight, and document the bound. |

Need to see:
- Packet paste vs file: gap multiplier is config-backed (`fetch_gap_tolerance=1.5` in `configs/production/v2_htfcrt_2026_08.json`). Same numeric threshold.
- `execute_values` rowcount is outside this packet.
- Weekend gaps longer than `1.5` intervals match the written "larger than the candle interval" rule. Left as specified.
- Execution: UNVERIFIED. The `%Z` vs literal `Z` claim was not run.

### Tests (High)

```python
def test_load_uses_csv_when_db_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(hf, "_PSYCOPG2_AVAILABLE", True)
    monkeypatch.setattr(hf, "require_reviewed_clock", lambda path: None)
    monkeypatch.setattr(HistoricalFetcher, "_load_from_db", lambda self, *a, **k: [])
    csv_path = tmp_path / "EURUSD_M15.csv"
    csv_path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2024-01-02T00:00:00,1,2,0.5,1.5,10\n"
        "2024-01-02T00:15:00,1,2,0.5,1.5,10\n"
        "2024-01-02T00:30:00,1,2,0.5,1.5,10\n"
    )
    fetcher = HistoricalFetcher()
    fetcher._csv_dir = tmp_path
    rows = fetcher.load("EURUSD", "M15", "2024-01-02", "2024-01-03")
    assert len(rows) == 3


def test_parse_csv_ts_accepts_canonical_space_format():
    ts = _parse_csv_ts({"timestamp": "2024-01-02 00:15:00"})
    assert ts == datetime(2024, 1, 2, 0, 15, tzinfo=timezone.utc)
```

Current `load` returns the empty DB list. Current `_parse_csv_ts` returns `None` for a space-separated timestamp. Not executed.

## PACKET B-0024

Same file, same +4 line shift through `fetch_and_store`, then +7 at `_main` because `_tf_to_seconds` is longer in the file than in the paste. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/historical_fetcher.py:417-418` | `_insert_rows` returns `0` when `psycopg2` is absent. `fetch_and_store` adds that `0` and `_main` prints `0 rows inserted` and returns `0`. Fetched MT5/CSV rows are discarded. | A missing driver should raise. The process exit should be non-zero when nothing was stored. | `psycopg2` missing, MT5 returns 100 bars. CLI output is `EURUSD M15: 0 rows inserted`, exit `0`. | High | 95 | Raise `RuntimeError` in `_insert_rows` when the driver is missing and `rows` is non-empty. `_main` should return non-zero when a pair stores nothing after a non-empty fetch. |
| 2 | `src/data_ingestion/historical_fetcher.py:264-272` | Stored coverage is `MIN(ts)`..`MAX(ts)`. Only the prefix before `stored_start` and the suffix after `stored_end` are fetched. A hole inside that span is left in place. `detect_gaps` is not called. | The missing range includes interior holes. The edge-only comment describes the current behavior; the module priority chain says the missing range is what gets fetched. | DB holds 1 Jan and 31 Jan and nothing between. `fetch_and_store(..., "2024-01-01", "2024-02-01")` fetches only `(31 Jan, 1 Feb)`. 2–30 Jan stay empty. | Med | 78 | Intersect `detect_gaps` with the requested window and fetch those intervals too. |
| 3 | `src/data_ingestion/historical_fetcher.py:494-502` | MT5 rates are inserted with no `validate_ohlcv_row`. The CSV path of the same class rejects `high < low` and `volume < 0`. | Bars that fail the schema should not be written. | MT5 bar `high=1`, `low=2`, `tick_volume=10`. It is inserted. The same numbers in the CSV fallback raise `ValueError`. | Med | 88 | Call `validate_ohlcv_row` inside the comprehension, and skip the batch on failure by raising. |
| 4 | `src/data_ingestion/historical_fetcher.py:411-413` | A SELECT failure in `_stored_range` is logged and returned as `(None, None)`, which `fetch_and_store` treats as an empty table and refetches the whole request. | A query failure should surface. An empty table is a different state from an unread table. | SELECT times out, the table already holds the range, INSERT is allowed. The function refetches the entire window and relies on `ON CONFLICT DO NOTHING`. | Low | 90 | Re-raise after the warning, or return a third state the caller cannot treat as empty. |
| 5 | `src/data_ingestion/historical_fetcher.py:487-490` | `mt5.shutdown()` runs only after a normal `copy_rates_range` return. An exception leaves the terminal session open. | `shutdown` belongs in `finally`. | `copy_rates_range` raises. `initialize` has succeeded and `shutdown` is not called. | Low | 90 | `try` / `finally: mt5.shutdown()`. |
| 6 | `src/data_ingestion/historical_fetcher.py:275-277` | The "already have" log prints the requested `start` and `end`. | The log should print `stored_start` and `stored_end`. | Stored span is 2020–2026, request is 2024-01-01..2024-02-01. The log says the stored span is that January. | Low | 92 | Format `stored_start` and `stored_end`. |
| 7 | `src/data_ingestion/historical_fetcher.py:607-612` | `--pair` is `required=True`. `--all-pairs` help says it ignores `--pair`. Omitting `--pair` is an argparse error, so the all-pairs path cannot be started alone. | `--pair` should be optional when `--all-pairs` is set. | `argv = ["--all-pairs", "--timeframe", "M15", "--start", "2024-01-01", "--end", "2024-02-01"]` exits in `parse_args`. | Low | 95 | `required=False` and raise in `_main` when both `--pair` is missing and `--all-pairs` is false. |

The half-open end bound is the same defect as B-0023 row 4 (`historical_fetcher.py:259-260` calls `_parse_date`, and the fetch uses that pair as `[start, end)`).

Need to see:
- `psycopg2.extras.execute_values` `cursor.rowcount` under `ON CONFLICT DO NOTHING` was not executed. Not asserted.
- MT5 `time` stamped with `timezone.utc` (`496`) was not re-litigated against F-066 here.
- Execution: UNVERIFIED.

### Tests (High)

```python
def test_insert_rows_raises_when_driver_missing(monkeypatch):
    monkeypatch.setattr(hf, "_PSYCOPG2_AVAILABLE", False)
    fetcher = HistoricalFetcher.__new__(HistoricalFetcher)
    row = OHLCVRow(
        datetime(2024, 1, 2, tzinfo=timezone.utc),
        "EURUSD", "M15", 1, 2, 0.5, 1.5, 10,
    )
    with pytest.raises(RuntimeError):
        fetcher._insert_rows([row])
```

Current function returns `0`. Not executed.

## PACKET B-0026

`validate_ohlcv_row` matches the packet (`ohlcv_schema.py:283-309`). Call sites read: `CandleLoader.stream` coerces with `float()` before the call (`backtest_v2.py:1162`); `_load_from_csv` does the same (`historical_fetcher.py:541-545`); `ClosedBar.validate` passes `Candle` fields through (`live_rail/types.py:96-98`). `Candle` is a dataclass with `float` annotations and no coercion (`crt_engine_v2.py:122-129`).

`_tf_to_seconds` in the packet returns `900` for an unknown timeframe. The file raises `ValueError` (`historical_fetcher.py:582-591`). That silent default is not a live defect.

No `KNOWN` list. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/ohlcv_schema.py:299-303` | NaN/Inf are rejected only when `isinstance(val, float)` is true. A NumPy floating scalar takes the later comparisons. Those comparisons are false for NaN, so the row returns normally. The same path accepts NumPy `+inf` as a price. | NaN and Inf in open/high/low/close/volume should raise `ValueError` for every real numeric type the callers can pass, including a `Candle` field that holds a NumPy scalar. | `validate_ohlcv_row(np.float64("nan"), 1.2, 0.9, 1.1, 10.0)` returns `None`. Python `float("nan")` raises. `isinstance(np.float64, float)` was not executed in this session. | Low | 72 | Test `None` or `not math.isfinite(float(val))` inside the loop, and let a conversion failure raise `ValueError`. |

Need to see:
- Whether `BarBuilder` ever stores a NumPy scalar on `Candle`. The `ClosedBar` call site itself does not coerce.
- Packet-vs-file drift on `_tf_to_seconds` described above. Live unknown timeframes raise.
- Execution: UNVERIFIED.

## PACKET B-0022

`_load_ingestion_cfg` is at `historical_fetcher.py:87-94` (packet lines are 4 behind). `get_prod_section` raises when the section key is absent (`production_config.py:521-524`). `ACTIVE_VERSION` is `v2_htfcrt_2026_08`, and that file contains `data_ingestion` (`v2_htfcrt_2026_08.json:1282`). `__repr__` and `__enter__` / `__exit__` (`194-196` closes the connection) have no semantic defect. No `KNOWN` list. Nothing was executed.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/data_ingestion/historical_fetcher.py:341-342` | `pairs or _PAIRS` and `timeframes or _TIMEFRAMES` treat `[]` as missing. The call loads every configured pair and timeframe. | An empty list should load nothing. `None` should keep the config default. | `load_pairs(pairs=[])` loads `EURUSD`, `GBPUSD`, `USDJPY`, `USDCHF`, `AUDUSD`, `USDCAD`, `NZDUSD` (`v2_htfcrt_2026_08.json:1286-1293`). | Med | 95 | Use `if pairs is None: pairs = _PAIRS`. Same for timeframes. |
| 2 | `src/data_ingestion/historical_fetcher.py:329-330` | Default `end` is `"2025-01-01"`. Combined with the exclusive end bound, a caller who omits dates loads nothing from 2025-01-01 onward. Today in this session is 2026-10-24. | Defaults that bound a query should come from the caller or from config, and a silent end date in the past drops the live tail. | `load_pairs(pairs=["EURUSD"], timeframes=["M15"])` queries `ts < 2025-01-01`. Bars from 2025 and 2026 are outside the query. | Med | 90 | Remove the date defaults and require `start` and `end`. |
| 3 | `src/data_ingestion/historical_fetcher.py:90-93` | The empty-section error tells the operator to edit `configs/production/v1_multi_2026_03.json`. The running version file is `configs/production/v2_htfcrt_2026_08.json`. This branch runs when the section is an empty dict; a missing key is already raised by `get_prod_section`. | The message should name the active version path. | `"data_ingestion": {}` in the active file raises `RuntimeError` pointing at `v1_multi_2026_03.json`. | Low | 92 | Use the path from `get_active_version()` / `ACTIVE_VERSION` in the message. |

Need to see:
- None. Config pairs and the active version were read from disk.
- Execution: UNVERIFIED.

STATUS: DONE
checked: 2026-10-24

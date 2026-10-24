I'll read the handoff and follow it exactly: file reads and search only, no edits and no commands.The packet is six semantic reviews. I'll check the cited source around the suspicious branches before I write findings.## PACKET B-0015

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/dataset_integrity.py:546-551` | Canonical-root check is `r.lower() in {path part}`. Active root is the single component `"data"` (`v2_htfcrt_2026_08` `dataset_integrity.canonical_data_roots`). Any directory named `data` matches. A multi-segment root such as `data/mt5` matches nothing, because no single part equals `data/mt5`. | The file must live under the configured canonical root (a prefix of the repo-relative path). | `C:\other\backup\data\BTCUSDT_M15.csv` passes the root check. `data/mt5` as a root rejects `data/mt5/BTCUSDT_M15.csv`. | Med | 95 | Compare a resolved relative path’s prefix to each root, not a path-part set membership. |
| 2 | `src/data_ingestion/dataset_integrity.py:552-556` | `pattern` is only pasted into the error string. The gate passes whenever `_parse_symbol_tf` returns two non-empty pieces (one underscore in the stem). Suffix is not required to be `.csv`. `BTCUSDT_M15.csv.bak` has stem `BTCUSDT_M15.csv`, so it parses as symbol `BTCUSDT_M15`, tf `csv`, and passes. | Filename must match `{symbol}_{timeframe}.csv`. | `data\BTCUSDT_M15.txt` and `data\BTCUSDT_M15.csv.bak` produce no pattern failure. | Med | 95 | Require `.csv` (case-insensitive) and a known timeframe token; apply `path_pattern` or drop the unused argument. |
| 3 | `src/data_ingestion/dataset_integrity.py:171-172` | Aware `from`/`to` values lose `tzinfo` with no conversion. Wall time is then compared as naive UTC. Active `known_gaps` entries are naive, so today’s config does not hit this. | An offset ISO instant must be converted to naive UTC before the compare. | `from: 2024-06-01T00:00:00+03:00` accepts 00:00 UTC, three hours earlier than the stated instant. | Low | 90 | `astimezone(UTC)` then strip `tzinfo`. Reject the row if it is aware and the offset cannot be applied. |
| 4 | `src/data_ingestion/dataset_integrity.py:147-149` | The symbol is uppercased. Suffixes are not. Active suffixes are `USDT`/`USDC`/`BUSD`, so the live config classifies correctly. | Suffix match must be case-insensitive, same as the symbol. | Suffix `usdt` classifies `BTCUSDT` as `WEEKDAY`, so weekend slots count as missing. | Low | 92 | `suf = str(suf).upper()` before `endswith`. |

Need to see:
- none. `_SC_KEYS`, active `canonical_data_roots`, `path_pattern`, `crypto_quote_suffixes`, and `known_gaps` were read. Runtime of the path examples was not executed (UNVERIFIED).

No High issues.

## PACKET B-0016

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/dataset_integrity.py:583-588` | `resolve_ohlcv_headers` maps alias `time` (and `date`) onto `timestamp` (`ohlcv_schema.py:96`). `use_split` is true only when `ts_idx is None`. A real `date`+`time` header therefore binds `timestamp` to the `time` column and never concatenates. `00:15` matches none of `OHLCV_DATE_FORMATS`, so the row raises `ValueError`. | A split date+time pair must be concatenated and parsed as one timestamp (`"<date> <time>"`). `resolve_ohlcv_column_indices` already implements that and is not used here. | Header `date,time,open,high,low,close,volume` and row `2024-01-02,00:15,1,1,1,1,1`. Parse input is `00:15`, not `2024-01-02 00:15`. | Med | 93 | Drive the streamer from `resolve_ohlcv_column_indices` and concatenate only when the result has `date` and `time`. |
| 2 | `src/data_ingestion/dataset_integrity.py:579-580` | An empty file raises `StopIteration` on the header read and the generator returns. `require_ohlcv_columns` is not called. | A file with no header is a missing-column presence failure and must raise `ValueError`. | Zero-byte CSV, clock already reviewed. The generator yields nothing and does not raise. | Med | 95 | On `StopIteration`, raise `ValueError` that the header row is missing. |
| 3 | `src/data_ingestion/dataset_integrity.py:604-609` | A short data row indexes `row[ts_idx]` / `row[o_i]` and raises `IndexError`. The docstring promises `ValueError` for a missing cell. `validate_dataset` only catches `ValueError` and `OSError` (`dataset_integrity.py:402`). | A short row is a schema failure: raise `ValueError` (or catch `IndexError` at the gate) so the result is a structured REJECT. | Header of 6 names and a data line `2024-01-02 00:00,1,1`. `IndexError` leaves the gate. | Med | 94 | Wrap the index/float in `try`, raise `ValueError` with the line number. |
| 4 | `src/data_ingestion/clock_contract.py:146` | A bad `server_midnight_local` makes `_parse_hhmm` raise `ValueError`. Every other clocks-table failure raises `ClockProvenanceError`. | A clocks-table failure must be `ClockProvenanceError`, which callers of `load_clocks` / `resolve_clock` already treat as a provenance refusal. | `server_midnight_local: "25:99"`. Callers that catch only `ClockProvenanceError` see a raw `ValueError`. Still fail-closed. | Low | 92 | Catch `ValueError` from `_parse_hhmm` and re-raise `ClockProvenanceError`. |

Need to see:
- none. Alias order, `OHLCV_DATE_FORMATS`, `ClockDef.shift` / `is_identity`, and the in-process declaration comment were read.
- In-process declarations (`clock_registry.py:256-265`) skip the on-disk SHA and synthesize `user_reviewed=True`. That branch is an intentional call-site hatch, not a TTY or env hatch. The comment’s claim that a floor test bans `src/` callers was not re-run (UNVERIFIED). Not a finding.

No High issues.

## PACKET B-0017

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/dataset_integrity.py:629-631` | `missing = max(expected - rows, 0)` subtracts every parsed row, including bars on non-tradable slots. `expected` counts only tradable grid slots. Extra weekend bars cancel missing tradable bars in `missing_pct`. Per-gap `largest_gap_candles` still sees a hole, but active limits are `max_single_gap_candles=100` and `max_gap_span_minutes=1440` (96 M15 bars). A smaller hole whose only hard trigger is `missing_pct > 0.02` is cleared by the extras. | `rows` in that subtraction must be the count of bars that fall on tradable slots. Non-tradable extras must not reduce `missing`. | M15 span with `expected=1000`, 30 missing Monday bars (one gap: 30 is not `> 100`, span `450` is not `> 1440`, `missing_pct=0.03>0.02`), plus 30 Saturday bars inside the same span. `missing_pct` becomes 0 and the gap stays under both single-gap limits. Arithmetic not executed (UNVERIFIED). | Med | 86 | Count `tradable_rows` with `_is_tradable` and set `missing = max(expected - tradable_rows, 0)`. |
| 2 | `src/data_ingestion/dataset_integrity.py:241-244` | Inclusive mode uses `stop = end + step` and `while t < stop`. When `(end - start)` is not a multiple of `step`, one grid point strictly after `end` is counted. Phase-aligned endpoints (the D-1 case) do not hit this. | Count grid points in `[start, end]` only: `while t <= end`. | `start=10:00`, `end=10:20`, `bar_minutes=15`. Points inside the interval: `10:00`, `10:15`. The loop also counts `10:30`. | Low | 95 | `while t <= end` for inclusive; keep the exclusive branch as `start < t < end`. |
| 3 | `src/data_ingestion/dataset_integrity.py:240-247` | `bar_minutes <= 0` builds a zero or negative `timedelta`. Zero never advances `t`, so the loop does not terminate. `validate_dataset` skips the call when `bar_minutes <= 0`. Direct callers have no guard. | Reject a non-positive step before the loop. | `_count_tradable_slots(t0, t0+hour, 0, WEEKDAY, sc)`. | Low | 90 | `if bar_minutes <= 0: raise ValueError`. |
| 4 | `src/data_ingestion/dataset_integrity.py:413-416` (call site of `statistics.mode` in `validate_dataset`, same rule this gap math depends on) | On a tie, `statistics.mode` (Python ≥3.8) returns the first most-common value. Two deltas with the same count therefore pass or fail `modal != bar_minutes` according to which value appears first. Not executed (UNVERIFIED). | A tie for the modal delta must be a hard failure, or an explicit documented rule. A silent first-seen pick changes the REJECT decision. | `deltas = [30, 15, 15, 30]`, `bar_minutes=15`. Both counts are 2. First-seen mode is 30, so the timeframe check fails. The reversed list passes. | Low | 78 | On a multimodal result, append a hard failure `no unique modal delta`. |
| 5 | `src/data_ingestion/dataset_integrity.py:685-686` | `OSError` while hashing returns `""`. The report can still be `APPROVE` with `file_hash=""`. | A fingerprint hash failure must be visible as a failure, not an empty digest. | Hash open fails after the CSV was read (file removed or locked). Decision stays `APPROVE`, `file_hash=""`. | Low | 90 | Re-raise, or set the hash to `None` and add a hard failure. |
| 6 | `src/data_ingestion/dataset_integrity.py:696` and `:705` | Any exception from config metadata or `SCHEMA_HASH` becomes `None`. These fields do not affect the decision. | A metadata read failure should be recorded as a warning, not look like “no hash configured”. | `get_prod_metadata()` raises. Report `config_hash` is `None` and the dataset still approves. | Low | 88 | Log and store an explicit error string. Keep the decision independent. |

Need to see:
- none. Active thresholds `0.02` / `100` / `1440`, session hours `22` / `21` / break `{21}`, and the `statistics.mode` tie rule were read. The missing-pct mask example and the mode tie were not executed (UNVERIFIED).

No High issues.

## PACKET B-0018

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/corpus_gate.py:172-173` and `:343-362` | `_plausibility` returns no hard failure when `n == 0`, so D-1 (`len(phases) == 1`) never runs. `admit_corpus` then keeps the sequence decision. A reviewed header-only file whose sequence report is `APPROVE` (zero timestamps, `missing_pct` forced to 0) is returned as `APPROVE` and does not raise when `enforce=True`. | Lattice phase is HARD: zero timestamps is not exactly one phase. The admission seam must REJECT an empty candle set. | `data/FOO_M30.csv` with only a header, instrument `FOO`, clock record reviewed and SHA-matched, `enforce_path_consistency` on (`data` is a path part). Identity is unbound passthrough. Sequence finds no timestamps. Plausibility returns `hard=[]`. Result decision `APPROVE`. Not executed (UNVERIFIED). | High | 93 | If `n == 0`, append a D-1 hard failure `0 timestamps, expected exactly 1 phase`. |
| 2 | `src/data_ingestion/corpus_gate.py:156` | D-1 phase is `int(ts.timestamp()) % period` on a naive datetime. `datetime.timestamp()` interprets naive values as the host local zone. A DST offset change that is not a multiple of `period` splits one wall-clock lattice into two phases and hard-rejects. A one-hour DST step does not split M15 or H1 (`3600 % 900 == 0`, `3600 % 3600 == 0`). It does split H4 (`3600 % 14400 != 0`) and D1. | Phase must be the wall-clock second-of-bar, independent of the host zone. | H4 stamps at `00:00`, `04:00`, `08:00`, `12:00` across a US spring-forward, process zone `America/New_York`. `len(phases) == 2`, D-1 REJECT. Same file on a UTC host passes. Not executed (UNVERIFIED). | Med | 82 | `phase = (ts.hour * 3600 + ts.minute * 60 + ts.second) % period`. |
| 3 | `src/data_ingestion/dataset_integrity.py:711` | The fingerprint path is `{symbol}_{tf}.json` only. Two different files with the same stem share one slot. The `admit_corpus` note already describes this collision. The spec still says one report per file. | The report name must identify the file (path hash or full relative path), not only symbol and timeframe. | `data/mt5/XAUUSD_M15.csv` and `data/XAUUSD_M15.csv` both write `reports/dataset_integrity/XAUUSD_M15.json`. The later write replaces the earlier report. | Med | 96 | Include a short hash of the normalized path in the filename. |
| 4 | `src/data_ingestion/corpus_gate.py:198` | `gap_p99_tr` uses index `int(0.99 * n)`, which for `n=100` is `99`, the maximum. The D-4 threshold reads `gap_max_tr`, not this index. | The stored p99 must be the 99th percentile, not the max, whenever a caller later thresholds it. | 100 gaps. Index 99 is the largest gap, so `gap_p99_tr == gap_max_tr`. | Low | 90 | Use `ceil(0.99 * n) - 1` (clamp at 0). |
| 5 | `src/data_ingestion/dataset_integrity.py:716-717` | `OSError` on the fingerprint write is logged and swallowed. Admission can still return `APPROVE` with no report on disk. | A requested fingerprint that cannot be written must fail the call, or the returned report must record that the write did not happen. | Read-only `reports/dataset_integrity`. `validate_dataset(..., write_report=True)` approves and logs a warning. | Low | 88 | Re-raise `OSError` when `write_report` is true, or add a hard failure `fingerprint not written`. |

`to_utc_scalar` matches the stated rule. `ClockDef.shift` is `(24h - server_midnight_local) % 24h`, and `local = ts - shift`. `is_identity` is UTC and shift 0. `normalize_view` is the double-normalization guard. No finding on that function.

Need to see:
- none. `ClockDef.shift`, `normalize_view`, and `admit_corpus`’s use of the sequence decision were read. The header-only admission and the H4 DST split were not executed (UNVERIFIED).

```python
def test_zero_row_plausibility_is_hard_lattice(monkeypatch, tmp_path):
    """FAILS on current code: n==0 returns hard=[]."""
    from data_ingestion import corpus_gate as cg

    monkeypatch.setattr(cg, "_stream_candles", lambda path: iter(()))
    path = tmp_path / "FOO_M30.csv"
    path.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
    _metrics, hard, _warnings = cg._plausibility(path, 15, {})
    assert any("D-1" in msg or "phase" in msg for msg in hard)
```

## PACKET B-0020

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/dataset_registry.py:75` | The non-absolute fallback does `Path.as_posix().lstrip("./")`. `lstrip` strips every leading `.` and `/`, so a `../` prefix disappears. Step 1 of `admit_csv_path` then compares that string to the canonical relative path. | Strip a real `./` prefix only, or `resolve()` and then `relative_to(repo_root)`. A path outside the repo must not become a canonical key. | Request `../data/mt5/XAUUSD_M15.csv`. The key becomes `data/mt5/XAUUSD_M15.csv` and matches the Phase-1 canonical artifact. Admission returns the repo file, not the path that was requested. Not executed (UNVERIFIED). | Med | 92 | If `relative_to` fails, do not rewrite the key. Reject with `DatasetAdmissionError`. |
| 2 | `src/data_ingestion/xauusd_phase1_candidate.py:234-243` | If the path is non-empty and is not an M15 request, the function raises only when the instrument does not start with `XAU`. Otherwise it still verifies and returns `PHASE1_PHYSICAL_PATH`. The docstring says a non-M15 request raises. The only in-repo caller is `guard_xauusd_csv_path`, which returns earlier when `is_xauusd_m15_request` is false, so today’s admission path does not call this branch. | A non-M15 path must raise `Phase1CandidateError` here. The empty-path plus instrument `XAUUSD` shortcut can stay. | `resolve_xauusd_m15_csv("data/XAUUSD_H4.csv", instrument="XAUUSD")` returns the M15 Phase-1 path. | Med | 95 | Raise whenever `filepath` is non-empty and `is_xauusd_m15_request` is false. Do not special-case `startswith("XAU")`. |
| 3 | `src/data_ingestion/xauusd_phase1_candidate.py:207-208` | With instrument `XAUUSD` or `GOLD`, any filename that contains `M15` returns true before the `_H1`/`_H4` exclusion. `admit_csv_path` then rewrites that request to the Phase-1 file, and `_is_forensic_request` is not reached. | `M15` in a name that also has a native HTF token is not an M15 load. Those requests stay on the forensic reject path. | `is_xauusd_m15_request("data/XAUUSD_H4_vs_M15.csv", "XAUUSD")` is true. Admission rewrites to the frozen M15 file. | Med | 94 | Require the timeframe token to be a final `_M15` segment. Run the HTF-token exclusion first. |

Hash check: `_verify_artifact_hash` compares against `xauusd_phase1_candidate._sha256_file`, which returns a bare digest. Bound records store a bare digest (`XAUUSD_MT5_PHASE1_20260521` matches `PHASE1_SHA256`). No prefix mismatch.

Need to see:
- none. Callers of `resolve_xauusd_m15_csv` are only `guard_xauusd_csv_path`. Dataset `sha256` fields were read. The `lstrip` admission was not executed (UNVERIFIED).

No High issues.

## PACKET B-0027

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|-----------|--------------------|-------------------|------------------------------|-------------------------|----------------|---------------|
| 1 | `src/data_ingestion/dataset_registry.py:312-317` | A blank instrument is replaced with `rec["symbol"]`. Every bound record is `XAUUSD`, so a blank instrument is treated as XAUUSD. `_NATIVE_TF_TOKENS` includes `_M1` (`dataset_registry.py:37`). `"_M1" in "BTCUSDT_M15.CSV"` is true. `is_xauusd_m15_request` is false for that name when instrument is blank, so the function returns true and `admit_csv_path` raises `DatasetAdmissionError` (FORENSIC). | `_M15` is the canonical timeframe, not native M1. A blank instrument must not inherit the bound symbol. Token checks must be segment matches, not substrings. | `admit_csv_path("data/BTCUSDT_M15.csv")` with the default `instrument=""`. Rejected as an XAUUSD forensic HTF file. The same call with `instrument="BTCUSDT"` passes the symbol check and is unbound passthrough. Not executed (UNVERIFIED). | High | 90 | Match tokens on stem segments (`_M15` must not satisfy `_M1`). If instrument is blank, take the symbol from the filename, and do not substitute `rec["symbol"]`. |
| 2 | `src/data_ingestion/dataset_integrity.py:444-447` and `:458-463` | When `first_ts` is missing (`n == 0`), the gap block is skipped, `missing_pct` is set to `0.0`, and an empty `hard` list becomes decision `APPROVE`. `raise_on_fail=True` does not raise. A reviewed header-only file is a sequence pass. `admit_corpus` then adds no D-1 failure (PACKET B-0018). | Zero candles is a hard sequence failure. `missing_pct=0` means “no missing bars in a real span”, not “no bars”. | Reviewed header-only `data/FOO_M30.csv`, instrument `FOO` (not forensic: symbol differs from `XAUUSD`, name has no `_M1` substring). `validate_dataset` returns `decision=APPROVE`, `rows=0`, `missing_pct=0.0`. Not executed (UNVERIFIED). | High | 93 | If `n == 0` after a clean read, append a hard failure `no data rows` and REJECT. |
| 3 | `src/data_ingestion/dataset_integrity.py:402-405` | The stream loop catches `ValueError` and `OSError` only. A short row raises `IndexError` from `_stream_candles` (PACKET B-0016) and skips the report, the fingerprint, and `DatasetIntegrityError`. | A short row must become `hard_failures` and, when `raise_on_fail` is set, `DatasetIntegrityError`. | Data line shorter than the header index. `validate_dataset` raises `IndexError`. | Med | 94 | Catch `IndexError` in that handler (and raise `ValueError` at the indexer). |
| 4 | `src/data_ingestion/xauusd_phase1_candidate.py:143` | The row scan parses `line.split(",")[0]` and lets `parse_ohlcv_timestamp` raise `ValueError`, which is not `Phase1CandidateError`. Hash mismatch still fails closed first. A parser-only mismatch on bytes that already matched the hash surfaces as `ValueError`. | Any verify failure, including an unparseable first field, must be `Phase1CandidateError`. | A hash-matching file whose first field is quoted (`"2024-01-01 00:00"`) or uses a non-comma delimiter. `verify_phase1_frozen_candidate` raises `ValueError`. | Low | 80 | Wrap the scan in `except ValueError` and raise `Phase1CandidateError`. |

`parse_ohlcv_timestamp` tries `%d/%m/%Y %H:%M` and has no `%m/%d/%Y`. Day-first slash dates match the spec. No finding there.

`OHLCV_DATE_FORMATS` order and the three bound `symbol: XAUUSD` records were read. `_NATIVE_TF_TOKENS` was read.

Need to see:
- none. The two High cases were not executed (UNVERIFIED).

```python
def test_blank_instrument_m15_is_not_xauusd_forensic():
    """FAILS on current code: _M1 matches _M15 and blank instrument becomes XAUUSD."""
    from pathlib import Path
    from data_ingestion.dataset_registry import _is_forensic_request

    rec = {"symbol": "XAUUSD", "forensic_paths": []}
    assert _is_forensic_request("data/BTCUSDT_M15.csv", "", rec, Path(".")) is False


def test_header_only_dataset_is_reject(tmp_path, monkeypatch):
    """FAILS on current code: n==0 is decision APPROVE and missing_pct 0."""
    from data_ingestion.dataset_integrity import validate_dataset

    path = tmp_path / "data" / "FOO_M30.csv"
    path.parent.mkdir()
    path.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
    # Clock gate is outside this assertion. Patch _stream_candles to yield nothing
    # after a successful header, which is what a reviewed header-only file does.
    import data_ingestion.dataset_integrity as di
    monkeypatch.setattr(di, "_stream_candles", lambda p: iter(()))
    report = validate_dataset(str(path), instrument="FOO", raise_on_fail=False)
    assert report["decision"] == "REJECT"
    assert report["rows"] == 0
```

STATUS: DONE
checked: 2026-10-24

I'll read the handoff and follow it exactly, without editing any file.The handoff asks for a semantic review of every packet in `A_batch7.md`. I'll read that file and follow each packet's instructions, then print the full reply.The packet file is complete. I'll check the source behind the suspicious spots before writing findings.## PACKET A-0268

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/bar_structure_snapshot.py:174-177` | `from_prod_config` catches every `RuntimeError` from `get_prod_section` and returns `None`. `get_prod_section` / `_assert_registry_exists` raise `RuntimeError` both when the section is absent and when the config file itself is missing (`production_config.py:120-125`, `:520-524`). | Return `None` only for an absent `bar_structure_snapshot` section. A missing config file stays the hard stop `_assert_registry_exists` already raises. | `SnapshotConfig.from_prod_config(version="no_such_config")` returns `None`. Callers treat that as "snapshot off" and emit nothing. | Med | 90 | Catch only the absent-section `RuntimeError`. Let a missing-file `RuntimeError` propagate. |
| 2 | `src/runtime/bar_structure_snapshot.py:178`, `:207`, `:211` | `enabled`, `emit_on_warmup_bars`, and `memoize_break_events` go through `bool()`. The string `"false"` and the integer `1` become `True`. The three live-trace switches in the same function reject a non-bool (`:198-200`). | Every boolean switch in this section is a JSON boolean. A non-bool fails fast with `TypeError`, same as `per_run_dir` / `include_features` / `write_parquet`. | Section `{"enabled": "false", ...}` loads with `enabled=True` and the snapshot writes. `{"emit_on_warmup_bars": "false"}` emits warmup rows. | Low | 88 | Use the same `isinstance(..., bool)` check already used for the live-trace switches. |
| 3 | `src/runtime/bar_structure_snapshot.py:784-793` | A non-null `bos` or `tb` is passed to `change_of_character`. `NaN == 0` and `NaN > 0` are both false, so the function returns `0.0` (`choch.py:27-31`). The record stores `choch_basis="PIPELINE_FM057_FM054"` and `choch_value=0.0`. | A NaN pipeline column stays on the unavailable path: `choch_value` null and `choch_basis="UNAVAILABLE_NO_PIPELINE_COLUMNS"`. | `bos=float("nan")`, `tb=1.0` writes `choch_value=0.0`, `choch_basis="PIPELINE_FM057_FM054"`, `break_of_structure=NaN`. | Low | 86 | Treat NaN like missing: `if bos is None or tb is None or math.isnan(bos) or math.isnan(tb)`. |

Need to see:
- none. `get_prod_section` and `change_of_character` were read.

## PACKET A-0269

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/bar_structure_snapshot.py:277` and `:684-726` | `age_bars` is `bar_index - zone.formed_at_index`. `bar_index` is the walk occupancy index (`backtest_v2.py:3723`, `candle_idx - 1`). `formed_at_index` is `candle.index` (`fvg.py:34`, `order_block.py:88`). `process_candle` overwrites `candle.index` with the engine counter before `emit` (`crt_engine_v2.py:3904-3905`). Warmup and INIT bars are stored by `emit_warmup` with the loader index (`corpus_store.py:435`) and are never restamped. On `v2_htfcrt_2026_08`, `warmup_candles` is 78, so the first READY bar is occupancy 78 while the engine stamp is `len(initialise_range seed)`. `find_active_fvg` then resolves `formed_at_index` with `next(p for p, b in enumerate(bars) if b.index == zone.formed_at_index)` (`fvg.py:50`), which hits the earlier loader-index candle. | `formed_at_index` and `age_bars` use the same occupancy clock as `bar_index`, so age is the number of snapshot bars since the formation candle and is comparable to `smc_window_len` (module docstring, lines 77-79). Each candle index in the SMC window is unique. | Seed length 16: first READY bar is occupancy 78 and is stamped `index=16`. A zone whose middle candle is that bar, read on the next bar, gets `age_bars = 79 - 16 = 63` instead of 1. The warmup candle at occupancy 16 still has `index=16` and is inside `smc_max_window=100`, so the finder binds the zone to that warmup candle and can mark it mitigated. | High | 86 | Stamp the snapshot window with the occupancy index (or a copy of the candle) before any engine restamp, and compute age from those indexes. |
| 2 | `src/runtime/bar_structure_snapshot.py:675-678` and `:734-737` | While `len(window) < 3`, `_level_block(empty=True)` forces `prev_day=None` and PDH/PDL distances `0.0`. `_advance_window` has already pushed the same candle into the D1 builder (`:444`). A period change on that push appends a closed D1 parent (`parent_candle.py:93-97`). The record still says `pdh_present=false` and `pdh_distance=0.0`, which this module defines as "no structure" (module docstring lines 69-71). | PDH/PDL follow `_d1.parent_history` on every bar. The `len < 3` branch applies only to swing families that need three bars. | Bar 0 Monday 23:45, bar 1 Tuesday 00:00 (or the instrument's D1 boundary). Bar 1 closes a D1 parent and the record says `pdh_present=false`, `pdh_distance=0.0`. Bar 2 (`len==3`) then shows the parent. | Low | 84 | Call `_level_block(empty=False)` whenever `_d1.parent_history` is non-empty. Keep the zero distances only when that history is empty. |

Need to see:
- none for the two rows above. `CRTBarDriver.advance`, `CRTEngine.process_candle`, `corpus_store` index assignment, and `ParentCandleBuilder.push` were read.
- `?.push[6]` from the call graph is `ParentCandleBuilder.push` via `_advance_window`. Resolved.

```python
def test_zone_age_uses_occupancy_index_when_engine_restamps_candle_index(tmp_path):
    """FAILS on current code. Warmup candles keep loader indexes. Live candles
    are restamped the way CRTEngine.process_candle does. A bullish FVG whose
    middle bar is one occupancy step back must report age_bars == 1 and stay
    present. Current code subtracts the engine index and the finder's first
    index match is the warmup candle, so the zone is mitigated and age is null.
    """
    t0 = datetime(2026, 1, 5, 10, 0)
    ohlc = [
        (100, 101, 99, 100),  # 0 warmup
        (100, 101, 99, 100),  # 1 warmup
        (100, 101, 99, 100),  # 2 warmup
        (100, 100, 99, 99),   # 3 live, restamped engine index 0
        (100, 110, 98, 109),  # 4 live middle, engine index 1
        (104, 108, 102, 106), # 5 live; bars[3].high 100 < bars[5].low 102
    ]
    em = _emitter(tmp_path)
    st = _FakeEngineState()
    for i, (o, h, lo, c) in enumerate(ohlc):
        candle = Candle(
            timestamp=t0 + timedelta(minutes=15 * i),
            open=o, high=h, low=lo, close=c, volume=1.0, index=i,
        )
        if i < 3:
            em.emit_warmup(candle, i)
        else:
            candle.index = i - 3  # process_candle stamp, lags occupancy by 3
            em.emit(
                candle=candle, bar_index=i, engine_state=st,
                result={"action": "NONE", "candle_index": candle.index},
                prev_state="RANGE", curr_state="RANGE",
                htf_candle_id="XAUUSD-HTF-000001", parent_feed=None,
            )
    rec = json.loads(em.path.read_text(encoding="utf-8").splitlines()[-1])
    assert rec["fvg_present"] is True
    assert rec["fvg_age_bars"] == 1
```

## PACKET A-0270

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/bar_structure_snapshot.py:808-811` | `flush` appends every buffered record, then clears `_buffer` only after the `with` block finishes. An `OSError` on a later line leaves the earlier lines on disk and the whole buffer in memory. | A failed flush leaves the file and the buffer describing the same suffix. A retry appends only records that are not already in the file. | Buffer has two records. The first `write` succeeds and the second raises `OSError`. The next `flush`/`close` appends both records again. The JSONL has the first record twice. | Med | 84 | Write to a temp file and replace, or clear only the prefix that was successfully written, and delete a partial trailing line before retry. |
| 2 | `src/runtime/bar_structure_snapshot.py:821-830` | When `write_parquet` is true and `parquet_available()` is false, `close` sets `status="finished"` and leaves `parquet` at its initial `None` (`:377`). The `except` path records `{"error": ...}`. The unavailable path records nothing. | A finished manifest says the projection was skipped because pyarrow is absent, in the same `parquet` object the error path uses. | `write_parquet=True`, pyarrow not installed, `_rows > 0`. After `close()`, manifest `status` is `finished` and `parquet` is `null`. | Low | 92 | Set `self._manifest["parquet"] = {"skipped": "pyarrow_unavailable"}` when `parquet_available()` is false. |

Need to see:
- none. `_write_manifest` and the manifest's initial `parquet: None` were read.

## PACKET A-0271

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/baseline_capture.py:111-112`, `:124-125`, `:190` | `build_manifest` catches every `Exception` from `get_prod_metadata` and `load_production_bundle`, and catches `StackVersionError` from `compute_stack_version`, storing `{"_error": ...}`. `main` writes `manifest.json` and returns `0`. `compute_stack_version` (`stack_version.py:136-138`) raises `StackVersionError` when the config, ontology, or identity file cannot be read, because a hash over a partial stack is worse than no hash. The spec for this flow is fail-fast on a missing or unknown config key (`RuntimeError` / `ValueError`), with no silent default. | A missing production config, ontology, or identity file aborts the capture. `main` returns non-zero and does not write a manifest that looks like a finished pin. | Delete `configs/production/<ACTIVE_VERSION>.json` or monkeypatch `compute_stack_version` to raise `StackVersionError("cannot read production config")`. `build_manifest` returns a dict whose `stack_version` is `{"_error": ...}` and `main` returns `0`. | High | 90 | Let `StackVersionError` and config-load failures propagate. `main` returns non-zero when the manifest contains an `_error`. |
| 2 | `src/config_layer/production_bundle.py:145-151` and `:208-213` | `_config_enable_flag` returns `None` when a path key is missing or the leaf is not a `bool` (`1`, `0`, `"false"`). `load_production_bundle` then sets `effective_enabled = runtime_enabled` and appends a divergence only when `config_enabled is not None`. For `bitnet` and `rr_fusion` the governing key is `_CONFIG_ENABLE_KEY`. An invalid or missing value is recorded as "no governing key" and the identity flag is copied. | A governing key that is missing or not a JSON boolean fails fast (`RuntimeError` / `ValueError` / `TypeError`). The identity `runtime_enabled` flag is used only for families that have no entry in `_CONFIG_ENABLE_KEY`. | Config `crt_engine.use_bitnet = "false"` (or `0`) with identity `runtime_enabled=true`. `config_enabled` is `None`, `execution_status` stays `selected_and_enabled`, and `divergences` has no `use_bitnet` line. | Med | 92 | If `key_path` is set and the leaf is absent or not a `bool`, raise. Keep `None` only for families with no governing key. |

Need to see:
- `?.sha256[2]` was the two `_sha256_file` helpers (`baseline_capture.py:46-53` and `stack_version.py:69-76`). They are the same algorithm. No separate finding.
- `derive_execution_status` matches its four-way contract. No finding.

```python
def test_build_manifest_propagates_stack_version_error(monkeypatch, tmp_path):
    """FAILS on current code. compute_stack_version's StackVersionError is
    stored as stack_version['_error'] and build_manifest returns normally.
    """
    import runtime.baseline_capture as bc

    def boom(**kwargs):
        raise bc.StackVersionError("cannot read production config")

    monkeypatch.setattr(bc, "compute_stack_version", boom)
    with pytest.raises(bc.StackVersionError):
        bc.build_manifest(tmp_path, "t")
```

## PACKET A-0272

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/crt_bar_driver.py:186-192` | `check` assigns `self._last_ts = candle.timestamp` before building `reason`. Both `strftime` calls therefore format the current bar. `gap_mins` was computed from the previous timestamp, so the boolean is right and the interval text shows a zero-width span. `CRTBarDriver.gap_reset` passes that string to `reset_to_range`. | The reason shows the previous bar, then the current bar: the same pair used to compute `gap_mins`. | Last bar `2026-01-02 21:00`, current `2026-01-05 00:15`, `gap_minutes=120`. Returns `(True, "Session gap detected: 3075min > 120min (2026-01-05 00:15 → 2026-01-05 00:15)")`. | Med | 96 | Format the reason from the previous timestamp, then assign `_last_ts = candle.timestamp`. |
| 2 | `src/runtime/crt_bar_driver.py:103` | On a calendar boundary the id is `f"{instrument}-HTFCAL-{self._cal_key.isoformat()}"`. `period_key` returns a `datetime` for H1/H4/D1 and a `tuple[int, int]` for W1/MN1 (`calendar_periods.py:118-124`, `:159-162`). A tuple has no `isoformat`. `ParentCandleBuilder.push` turns the same key into a timestamp with `period_start` (`parent_candle.py:94-95`). | The closed-window id is built from `period_start(self._cal_key, self._calendar_rule, self._calendar)`, which accepts both key shapes. | `HTFBuilder(4, "XAUUSD", clock_basis="calendar", calendar_rule="W1")`, push a Monday candle, then a candle eight days later. `AttributeError: 'tuple' object has no attribute 'isoformat'`. The window does not close. | Med | 93 | `start = period_start(self._cal_key, self._calendar_rule, self._calendar)` and use `start.isoformat()` in the id. |
| 3 | `src/runtime/crt_bar_driver.py:178-186` | A negative gap (current timestamp before `_last_ts`) fails `gap_mins > self.gap_minutes`, and `_last_ts` still moves to the earlier timestamp. The next in-order bar is measured from that earlier timestamp. | A backwards timestamp is reported and does not become the new baseline. The following bar is still compared with the last in-order timestamp. | Bars at 10:00, then 07:00, then 10:15, with `gap_minutes=120`. The 07:00 bar returns `(False, "")` and sets the baseline to 07:00. The 10:15 bar is `195min > 120` and returns a gap reset. | Low | 88 | If `gap_mins < 0`, return `(True, reason)` or leave `_last_ts` unchanged and return a distinct out-of-order reason. |

Need to see:
- `broker_static` session windows versus the clock of `candle.timestamp` after the corpus UTC normalization. `SessionLabeler.__call__` (`:228-231`) compares `ts.time()` to `crt_engine.session_windows` with no conversion. The active windows are same-day (`07:00-10:00`, `13:00-16:00`, `00:00-03:00`), so the overnight `start <= t <= end` hole does not apply to them. Whether those clock times are UTC or broker-local is outside this packet.

## PACKET A-0273

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see:
- none. `GapDetector.__init__` is `(gap_minutes, enabled=True)`, and `CRTBarDriver.__init__` passes `(gap_reset_minutes, gap_reset_enabled)` in that order. `htf_pos=0` is the pre-bar value; `advance` sets it to 1 on the first id change.

STATUS: DONE
checked: 2026-10-24

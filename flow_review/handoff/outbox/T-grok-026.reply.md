I'll read the handoff and follow it exactly, using only file reads and search.The handoff points at one packet file with several reviews. I'll read that next and stay read-only.Six packets, all with an unknown spec. I'll read the source those packets cite and a prior reply so the format matches.The packet bodies match the source so far. Next I’ll check callers and the spots that look like real logic bugs.## PACKET C-0215

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/utils/episode_summarizer.py:166 | `on_state_transition` appends the edge, and on `to_state == "RANGE"` it calls `_flush_episode` then `_reset_episode` before returning. `on_trade_closed` (line 200) only stores exit, reason, and `pnl_rr_net`. It does not check `_in_episode` and does not write. `_start_episode` (line 233) sets `_in_episode` and the start timestamp and leaves the trade fields as they are. `BacktestRunner.run` notifies the transition at backtest_v2.py:3703, then calls `on_trade_closed` at 4382, 4447, or 4509. `CRTEngine.process_candle` (crt_engine_v2.py:3973-3988) moves EXECUTION to RESOLUTION and then RANGE in the same return as `TRADE_STOPPED` / `TRADE_TP2` / `TRADE_TP1` / `TRADE_TIMEOUT`. The episode that held the trade is written with entry filled, `pnl_rr_net` null, and outcome `NO_SIGNAL`. The late close sits on the reset object. `flush` (line 225) writes only while `_in_episode` is true, so a run that stays in RANGE drops that pnl. A later episode keeps it, because the next `_start_episode` does not clear it. | The close, the rejection, and the drift flag for the episode that just returned to RANGE are on that episode's record. Outcome is `TRADE_WIN` or `TRADE_LOSS` when `pnl_rr_net` is present. | `RANGE→EXECUTION`, `on_trade_opened(...)`, `EXECUTION→RANGE`, then `on_trade_closed("t1", 1.5, "TP2", ts)`. The one JSONL row has `outcome` `NO_SIGNAL` and `pnl_rr_net` null. A later `RANGE→SWEEP` then `SWEEP→RANGE` writes `outcome` `TRADE_WIN` and `pnl_rr_net` 1.5 on the next episode. Not executed. | High | 94 | Flush after the bar's trade and reject handlers, or have `on_trade_closed` amend the episode just closed when `_in_episode` is false. Clear trade fields in `_start_episode`. |
| 2 | src/utils/episode_summarizer.py:163 | Each call appends one `from→to` string. The docstring at line 151 says this is called for every CRT state change. The caller sends the candle's net `prev_state→curr_state` (backtest_v2.py:3700-3705). A trade-close candle has already stepped EXECUTION→RESOLUTION→RANGE inside `process_candle`. | `state_path` contains each hop, including RESOLUTION. | One close candle whose engine log is EXECUTION→RESOLUTION and RESOLUTION→RANGE. The record stores `EXECUTION→RANGE` only. Not executed. | Med | 90 | Pass `transition_log` entries for that candle into `on_state_transition`, one hop at a time, and flush only after the last hop and the close handler. |
| 3 | src/utils/episode_summarizer.py:355 | `_KEY_FEATURE_NAMES` is documented as a subset of `CANONICAL_FEATURES`. The trade feature dict is that vector (`backtest_v2.py:1284`, passed at 4325). Vector keys include `retest_depth`, `body_ratio`, `disp_strength`, and `volume_ratio`. They do not include `atr_ratio`, `session_volatility`, `htf_trend_score`, `rr_ratio`, `entry_quality`, or `zone_strength` (`zone_strength` exists only on the legacy `FEATURE_SCHEMA` dict at feature_schema.py:31). `_extract_key_features` skips those keys. | Every name in the allowlist is a key the caller actually supplies, or the allowlist matches the vector. | A canonical feature dict with `body_ratio=0.7` and no `entry_quality`. The record's `key_features` omits `entry_quality` on every trade. Not executed. | Low | 88 | Drop the six names, or map them onto the live vector keys before rounding. |

Need to see:
- Packet line numbers match `src/utils/episode_summarizer.py`.
- KNOWN F-077 is a different object (Romeo/Sujan 4H versus this M15 episode). It is not re-reported.
- `GAP_RESET_CLOSE` (backtest_v2.py:3655-3677) closes the journal trade and does not call `on_trade_closed`. That episode is the same `NO_SIGNAL` shape when the following reset reaches RANGE. Filed with row 1 as a caller hole.
- `on_rejected` at backtest_v2.py:3938 and later runs after the transition notify, so a same-bar `reset_to_range` plus reject (crt_engine_v2.py:3734, action `TRADE_BUILD_REJECTED`) parks the reason on the next episode. Same ordering as row 1.
- `on_trade_closed` ignores `trade_id` (line 194, `ARG002`). With one open trade the id adds nothing until row 1 is fixed.
- `_extract_key_features` swallows `TypeError` and `ValueError` (line 374). A non-numeric allowlisted value is omitted. SPEC for this module is UNKNOWN, so a hard fail versus a skip is a DOCUMENTATION GAP. Not filed.
- Row 1 was traced from source order. It was not executed.

```python
def test_close_after_range_return_is_on_that_episode(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    import json
    from utils import episode_summarizer as mod

    log = tmp_path / "llm_episodes.jsonl"
    monkeypatch.setattr(mod, "LLM_EPISODES_LOG", log)
    monkeypatch.setattr(mod, "_ENVELOPE_OK", False)
    ep = mod.EpisodeSummarizer("XAUUSD", "run1")
    t0 = datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)
    t1 = datetime(2024, 1, 1, 13, 0, tzinfo=timezone.utc)
    ep.on_state_transition("RANGE", "EXECUTION", t0, 0)
    ep.on_trade_opened("t1", 2000.0, 1990.0, 2020.0, "LONG", t0, {"body_ratio": 0.7})
    ep.on_state_transition("EXECUTION", "RANGE", t1, 1)
    ep.on_trade_closed("t1", 1.5, "TP2", t1)
    ep.flush()
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1
    assert rows[0]["outcome"] == "TRADE_WIN"
    assert rows[0]["pnl_rr_net"] == 1.5
    assert rows[0]["trade_id"] == "t1"
```

UNVERIFIED: pytest was not run.

## PACKET C-0216

no findings

Need to see:
- Packet line numbers match the source (`_reset_episode` at 316).
- `on_governance_flag` (source 214-217) appends a non-empty new flag. It does not call `_reset_episode`. The inferred edge is absent. `callers.json` lists no callers. Unreachable, so not filed.
- `_reset_episode` clears every episode-local field `__init__` sets. It leaves `_episode_n`, `_instrument`, and `_run_id` in place. That matches the per-run counter at line 114.
- KNOWN F-077 is not re-reported.

No High issues.

## PACKET C-0217

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/utils/episode_summarizer.py:258 | `pnl_rr_net` is stored through `_r4` (4 decimal places). `win` and `_compute_outcome` (line 273) test the raw value with `> 0`. | `win` and `outcome` use the same rounded value that is written, or the record keeps the raw pnl beside them. | `pnl_rr_net=0.00001`. The row has `pnl_rr_net` 0.0, `win` true, and `outcome` `TRADE_WIN`. Not executed. | Low | 95 | Set `shown = _r4(self._pnl_rr_net)` and derive `win` and the trade outcome from `shown`. |
| 2 | src/utils/episode_summarizer.py:290 | `json.dumps(record)` uses the default `allow_nan=True`. A NaN pnl fails the `> 0` test, so outcome is `TRADE_LOSS` and `win` is false, and the line contains the token `NaN`. | A non-finite pnl is rejected or written as null, and the outcome is not `TRADE_LOSS`. | `on_trade_closed` with `pnl_rr_net=float("nan")` while the episode is still open, then `flush`. The JSONL line is not strict JSON, and `outcome` is `TRADE_LOSS`. Not executed. | Low | 86 | Refuse non-finite pnl in `on_trade_closed`, or pass `allow_nan=False` and skip the trade outcome. |
| 3 | src/utils/episode_summarizer.py:300 | The flat row uses candle timestamps. `_emit_enveloped` passes that row to `make_event_envelope` (event_fabric.py:149-152), which stamps a new `uuid` hex and `time.strftime` wall clock. The module header (episode_summarizer.py:13-14) says the same CSV and seed produce byte-identical output. | The flat row and the enveloped sidecar are both a pure function of the episode fields. | Two flushes of the same episode write equal flat lines and unequal `.enveloped.jsonl` lines. Not executed. | Low | 92 | Stamp the envelope with `end_candle_ts` and a hash of the flat row. SPEC for this sidecar is otherwise UNKNOWN, so this is the determinism sentence in the module header. |

Need to see:
- Packet line numbers match the source.
- `flush` (line 225) writes only when `_in_episode` is true. A close that arrives after `_reset_episode` is never repaired here. That loss is row 1 of C-0215.
- `flush`'s docstring says an open episode is written as `RESET`. `_compute_outcome` returns `RESET` only when pnl is missing, rejections are empty, the path has no `EXPIRED` substring, and `end_candle_ts` is still null (line 279). A priced open episode becomes `TRADE_WIN` or `TRADE_LOSS`. The branch comment matches the code. SPEC is UNKNOWN, so the broader docstring is a DOCUMENTATION GAP. Not filed.
- `_write` logs and continues on any exception (line 291), then still calls `_emit_enveloped`, and `_flush_episode` still increments `_episode_n` (line 268). The module header calls writes fail-open. Not filed.
- `Path("logs/llm_episodes.jsonl").with_suffix(".enveloped.jsonl")` is `logs/llm_episodes.enveloped.jsonl`. Not filed.
- KNOWN F-077 is not re-reported.
- Rows 1-3 were read from source. They were not executed.

No High issues.

## PACKET C-0218

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/utils/isolated_config_root.py:132 | The child is given `PYTHONIOENCODING=utf-8`. `subprocess.run(..., capture_output=True, text=True)` decodes the pipes with the parent locale and strict errors. On a cp1252 parent, UTF-8 bytes that include 0x81, 0x8D, 0x8F, 0x90, or 0x9D raise `UnicodeDecodeError` before the return code is read. Other non-ASCII bytes become a different character string in the `RuntimeError`. | The pipes are decoded as UTF-8. A non-zero exit raises `RuntimeError` with the child's stderr. | A backtest whose stderr contains U+0101 (`ā`, UTF-8 `C4 81`) exits 1. `run_backtest` raises `UnicodeDecodeError`. The exit code and the log tail are lost. Not executed. | Med | 82 | Pass `encoding="utf-8"` and `errors="replace"` on `subprocess.run`. |
| 2 | src/utils/isolated_config_root.py:102 | `mutate_config` edits the copied config. The helper writes `json.dumps` and does not recompute `config_hash`. `load_prod_config_from_registry` hashes `params` and raises `RuntimeError` on a mismatch (production_config.py:96-108 and 390-392). | A callback that changes `params` leaves a hash that matches the new params, or `build_config_root` refreshes `config_hash` after the callback. | A callback sets `cfg["params"]["x"] = 1` and leaves `config_hash`. `run_backtest` fails in the child with `Config integrity check FAILED`. Not executed. | Low | 90 | After `mutate_config`, set `cfg["config_hash"]` from the same canonical params hash the loader uses. `emit_bar_structure_snapshots._enable` edits a non-params section, so its hash still matches. `crt_declare_all_knobs_parity._mutate_declare_all` already rewrites the hash. |

Need to see:
- Packet line numbers match `src/utils/isolated_config_root.py`.
- `ACTIVE_VERSION` is a relative path (`production_config.py:56-69`) and `get_active_version` strips the newline. The child cwd is `root` (isolated_config_root.py:136). No `chdir` in `backtest_v2.py` or `production_config.py`. The pointer write at line 98 is the version the child reads. Not executed.
- `run_backtest` returns the lexicographic last directory matching `run_*_{instrument}*`. `_folder_stem` (backtest_v2.py:2073-2095) is `run_<UTC>_<INSTR>` plus an optional range and config suffix, and `lazy_folder=True` creates one directory at `finalize_folder`. A fresh `results/` tree has one match. A second match that sorts later would be returned instead. Not filed; current callers use an empty temp root.
- Junctions for `data`, `models`, `src`, and `scripts` are writable. Whether this backtest opens `models/` or `data/` for write was not verified. Existence of `models/` on disk was not verified (no shell).
- SPEC for this module is UNKNOWN.

No High issues.

## PACKET C-0219

no findings

Need to see:
- Packet lines match `log_signal_from_result` at llm_logger.py:252.
- `StrategyResult` (strategy_result.py:60-78) has `ts`, `signal`, `strategy_id`, `confidence`, `regime`, `entry`, `sl`, `tp`, `sl_inr`, `tp_inr`, `roi_min`, `roi_max`, and `score`. The mapper copies those. `score` is stored under the signal field `fusion_score`. `SignalRecord` has no `pair`, `timeframe`, or `intent` slot, so those fields have nowhere to go. SPEC is UNKNOWN, so that subset is a DOCUMENTATION GAP. Not filed.
- `callers.json` and a repo search show no caller. Unreachable is not a defect.
- `log_signal` (line 222) is outside this packet. It `float()`-casts the mapped numbers.

No High issues.

## PACKET C-0220

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/utils/llm_logger.py:503 | `export` always calls `auto_detect_anomalies`, and `flag_anomaly` (line 375) appends the message with no dedup. `open_items` dedups `oi_ref` (line 376). `_main` calls `export` (line 606) and, when `--print` is set, `print_for_llm` calls `export` again (line 524) with `path=None`. The file from the first call keeps one copy. Stdout prints two. | A second `export` on the same records leaves `anomalies` unchanged. `--print` and `--export` describe the same anomaly list. | Area 1, one signal with `confidence=0.99`. `export()` then `export()` yields two identical `Signal #1: confidence=0.99 > 0.95` lines. `_main(["--area", "1", "--print"])` prints that pair. Not executed. | High | 97 | Clear the auto-detected slice at the start of `auto_detect_anomalies`, or skip `export` inside `print_for_llm` when `_main` already finalised. |
| 2 | src/utils/llm_logger.py:394 | A pip distance flags only when `0 < sl_pips < 1`. `_approx_sl_pips` returns 0 when `entry <= 0` or when `entry == sl`. | A stop at the entry, or a non-positive entry, is the misconfiguration anomaly. | `entry=1.10`, `sl=1.10`. `sl_pips` is 0. `auto_detect_anomalies` adds no SL line. `entry=0`, `sl=1` also adds none. Not executed. | Med | 96 | Flag `sl_pips <= 0` as well as `sl_pips < _MIN_SL_PIPS`. |
| 3 | src/utils/llm_logger.py:577 | The multiplier is 100 when `entry > 10`, else 10000. The comment limits that rule to JPY near 100-160 and other FX near 0.6-2.0. `ts` is unused. XAUUSD around 2650 and BTC take the JPY multiplier. | The pip size follows the pair (`self._payload.pair` or `ts`), and a price above 10 that is not JPY does not use 100. | `entry=2650`, `sl=2649.995`. `diff * 100 = 0.5`, which is under 1, so the signal is flagged as a sub-pip stop. Not executed. | Med | 84 | Pass the pair into `_approx_sl_pips` and use a per-instrument pip size. Keep the magnitude rule for FX only. |
| 4 | src/utils/llm_logger.py:472 | Area 5 summary sets `runs_per_strategy` to the literal 1000. `MonteCarloRecord` stores `input_trades` and has no run-count field. | The summary reads the count from the logged records. | One `MonteCarloRecord` with `input_trades=50`. `export` summary says `runs_per_strategy` 1000. Not executed. | Med | 93 | Store the run count on the record and summarise that field. |
| 5 | src/utils/llm_logger.py:435 | `sim_win_rate` is `tp_hits / max(tp_hits + sl_hits, 1)`. Outcomes other than `TP_HIT` and `SL_HIT` are outside the denominator. | The rate's denominator is every logged signal, or the field name says it is TP among TP+SL only. | One `TP_HIT` and nine signals with `outcome` null. `sim_win_rate` is 1.0. Not executed. | Low | 90 | Divide by `len(self._signals)`, or rename the field to a TP-versus-SL rate. |
| 6 | src/utils/llm_logger.py:458 | `strategies_passed` counts `status == "APPROVED"` only. `strategies_failed` is the rest. `ScorecardRecord.status` is documented as `APPROVED`, `WARN`, or `REJECTED` (line 127). | `WARN` is neither passed nor failed, or the failed count is `REJECTED` only. | One card with `status="WARN"`. Summary is `strategies_passed` 0 and `strategies_failed` 1. Not executed. | Low | 86 | Count `WARN` in its own field. |
| 7 | src/utils/llm_logger.py:521 | The docstring says a long signal list becomes `signals[0:5]` plus `signal_stats`. The code writes `signals_sample` and `signals_omitted` and does not write `signal_stats`. | The compact payload includes the stats object the docstring names. | Six signals and `print_for_llm()`. The JSON has `signals_sample` and no `signal_stats`. Not executed. | Low | 95 | Add `signal_stats` from `build_summary`, or change the docstring to the keys that are written. |

Need to see:
- Packet line numbers match the source. The packet omits `@staticmethod` on `_approx_sl_pips` (line 570). The call at line 393 passes three numbers and matches that decorator. There is no missing-`self` crash.
- `mean` is `statistics.mean`, imported at line 40. `export` is called from `_main` (line 606) and from `print_for_llm` (line 524). The unresolved `?.export[2]` edge has no third `src/` caller in this file.
- `print_for_llm` samples an equity band longer than 10 points at a stride of 50 and appends the last point again (line 543). When the last index is a multiple of 50 the endpoint appears twice. Low, same family as row 7, not given its own row.
- Area 6 summary (line 477) keeps the last kill event only. The data list still has every event. SPEC is UNKNOWN for whether the summary is latest-only. Not filed.
- Area 3 sets `alerts_received` equal to `alerts_triggered` (line 451). SPEC is UNKNOWN. Not filed.
- `_OVERFIT_WIN_RATE`, `_OVERFIT_PF`, and `_MAX_RUIN_PROB` are applied in `log_scorecard` and `log_monte_carlo`, which are outside this packet. `auto_detect_anomalies` does not repeat those thresholds. Not filed.
- Rows above were read from source. They were not executed.

```python
def test_second_export_does_not_duplicate_anomalies():
    from utils.llm_logger import LLMStructuredLogger

    logger = LLMStructuredLogger(uat_area=1, phase="UAT", pair="EURUSD", timeframe="M15")
    logger.log_signal(
        {
            "ts": "2024-01-01T00:00:00Z",
            "signal": "BUY",
            "strategies": ["S1"],
            "confidence": 0.99,
            "regime": "TRENDING",
            "entry": 1.10,
            "sl": 1.09,
            "tp": 1.12,
            "sl_inr": 100.0,
            "tp_inr": 200.0,
            "roi_min": 1.0,
            "roi_max": 2.0,
            "fusion_score": 0.5,
        },
        outcome="TP_HIT",
    )
    logger.export()
    logger.export()
    overfit = [a for a in logger._payload.anomalies if "confidence=0.99" in a]
    assert len(overfit) == 1
```

UNVERIFIED: pytest was not run. The reply file was not written; this session was read-only.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl

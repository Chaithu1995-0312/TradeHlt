I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is a semantic review of six flows. I'll read the cited functions and the helpers they depend on, and I won't run anything.## PACKET C-0120

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/interpreters/reference.py:109-116` and `src/research/indicators.py:33-36` | The fast/slow guard compares the raw arguments, then stores `int(...)`. `fast_period=0` (or any non-positive int below `slow_period`) is accepted. `sma` then does `list(window)[-period:]`. For `period=0`, `-0` is `0`, so the slice is the whole window. For a negative period the slice drops a prefix instead of taking the last N bars. | Reject `fast_period < 1` before use, and average exactly `fast_period` trailing closes. | `MovingAverageCrossInterpreter(fast_period=0, slow_period=2)` on five rising closes. The "fast SMA" is the mean of all five closes, the slow SMA is the mean of the last two, and a cross can fire. | Med | 92 | Raise `ValueError` unless `1 <= fast_period < slow_period` after `int`. |
| 2 | `src/interpreters/reference.py:134-135` and `:164-165` | A bar with no cross returns immediately and leaves `_last_explain` unchanged. `explain()` keeps describing the previous cross. | `explain()` should describe the latest `_observe`. On a silent bar that is "no cross". | A cross on bar 30, then a non-cross on bar 31. `explain()` still reports the bar-30 cross. | Low | 86 | On the silent return, set `_last_explain` back to "no cross". |

`NullInterpreter._observe` returns `[], 0.0`. `ConstantDirectionInterpreter._observe` matches its own cadence and unit-ATR comments. Empty windows are rejected in `BaseInterpreter.observe` before `_observe`.

Need to see: none. Read `atr`, `sma`, `BaseInterpreter.observe`, `Candle.index`, and `qualify_interpreter.py` (it assigns `c.index = i`). Those calls were not executed.

## PACKET C-0121

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/interpreters/regime_observer.py:227-235` | Terciles are the 33.3/66.7 percentiles of every positive ATR in the whole caller window. `tercile_window` only flips confidence from 0.5 to 1.0 once `len(atrs)` is at least that long. A last ATR `<= 0` is labeled `"C"` whenever any earlier ATR is positive. `RegimeLabeler.label_series` (`:83-92`) labels only the last `tercile_window` ATR values, includes zeros in that slice, and leaves `av <= 0` as `None`. | The observer's last-bar regime should be the same label `label_series` would emit, with `None` reported as `UNKNOWN`. Confidence 1.0 should mean that trailing tercile was used. | `tercile_window=4`, positive ATR series `[1]*20 + [5]*4`. `label_series` at the last bar sees four 5s and, because `av <= lo`, returns `"C"`. `_observe` percentiles all 24 positive values; the 66.7 cut stays on the 1s, so `5` is `"E"` at confidence 1.0. A final ATR of 0 becomes `"C"` while `label_series` returns `None`. | Med | 86 | Call `self._labeler.label_series(bars)[-1]` and map `None` to `regime="UNKNOWN"` with confidence 0. |

This is the classifier mismatch inside `RegimeObserver`. It does not restate F-030 or F-043.

Need to see: none. `label_series`, the module docstring ("three objects, one logic"), and the observer docstring were read. Not executed.

## PACKET C-0122

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/interpreters/regime_observer.py:88-92` | The unlabeled guard is `av <= 0` or no positive value in the window. A NaN ATR fails `av <= 0` (`NaN <= 0` is false). If any other bar in the window is `> 0`, both tercile comparisons fail and the bar is labeled `"E"`. | A non-finite ATR should stay unlabeled, same as the other degenerate branch. | A full `tercile_window` whose current ATR is NaN and whose earlier ATRs are positive. The label becomes `"E"` and can enter the Markov count matrix. | Low | 72 | Treat non-finite `av` or any non-finite sample in the window as unlabeled. |

The transition count, `w_markov` cap, uniform `1/3` empty rows, and `P^h` projection match the class docstring (`tau+1 <= t`, argmax). No lookahead issue is added here. F-030 and F-043 are not restated.

Need to see: whether `np.percentile` raises on NaN was not executed. The `<=` branch on a NaN `av` is the language comparison and does not depend on that.

## PACKET C-0202

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/kill_switch.py:211-217` and `:170-174` | `_save_state` logs `OSError` and returns. `reset` then logs "manually reset" anyway. A trip that cannot be written leaves the process tripped and the file clear; the next process loads the clear file. `write_text` is also a direct truncate, so a torn write is the corrupt-file path in C-0204. | A failed persist of a trip should stay fail-closed across restart. `reset` should not report success when the write failed. | Daily limit 100. In-memory state `tripped=True`. `Path.write_text` raises `OSError`. `_save_state` returns. A new `KillSwitch` on that path loads `tripped=False`. | High | 90 | Write via temp file plus replace. On `OSError`, re-raise or force `tripped=True` and surface the failure to `reset`. |
| 2 | `src/uat/kill_switch.py:176-187` | `status_dict` indexes `tripped`, `trip_reason`, `trip_ts`, both loss fields, `current_day`, and `current_week` with no default. | A state object that reached memory should already contain the full default schema, or `status_dict` should fail closed as tripped. | State file `{}`. `is_tripped` uses `.get` and returns false. `status_dict()` raises `KeyError`. | Med | 90 | Merge loaded JSON onto `_default_state()` and reject non-numeric loss fields. |

`reset` clearing the flag while keeping the loss accumulators matches its docstring.

Need to see: none. `register_trade`, `is_tripped`, and `_load_state` were read. The reload test below was not executed.

```python
def test_persist_failure_reloads_still_tripped(tmp_path, monkeypatch):
    from pathlib import Path
    from uat.kill_switch import KillSwitch
    p = tmp_path / "ks.json"
    ks = KillSwitch(100.0, 1000.0, p)
    ks._state["tripped"] = True
    ks._state["trip_reason"] = "daily"

    def fail(self, *args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", fail)
    ks._save_state()
    ks2 = KillSwitch(100.0, 1000.0, p)
    assert ks2.is_tripped() is True  # current code loads a fresh clear switch
```

## PACKET C-0203

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/monte_carlo.py:160-175` and `:248` | When `len(trades) < MIN_TRADES` (10), the result is `status="INSUFFICIENT_DATA"`, `p_ruin=0.0`, and `p_ruin_pass=True`. `LLMStructuredLogger.build_summary` (`src/utils/llm_logger.py:469`) sets area-5 `all_passed` from `p_ruin_pass` alone, and `auto_detect_anomalies` (`:406`) flags only `not p_ruin_pass`. | An unrun ruin test should not take the pass bit. `p_ruin_pass` should be false while status is `INSUFFICIENT_DATA`. | Two trades, `n_simulations=100`. Result status is `INSUFFICIENT_DATA` and `p_ruin_pass` is true, so area 5 summarizes `all_passed=True`. | High | 88 | Set `p_ruin_pass=False` on the insufficient-data return. Gate the summary on `status == "PASSED"`. |
| 2 | `src/uat/monte_carlo.py:218-241` | Curves stored under `p05` / `p50` / `p95` are the simulations whose loop index is `int(n_simulations * 0.05/0.50/0.95)`, in that append order. Scalar `pct5_equity_inr` / `pct95_equity_inr` are taken from the sorted equity list. `curve[::step]` also drops the last point whenever `len(curve)` is not a multiple of the step. | `p05` / `p50` / `p95` should be the equity paths at those order statistics, including the terminal equity. | `n_simulations=1000`, seed 42, mixed PnL. `equity_percentiles["p05"]` is simulation 50's path, not the path whose final equity is `sorted_eq[50]`. | Med | 93 | Rank simulations by final equity, then sample indices 5/50/95 of that order. Append `curve[-1]` after the stride. |
| 3 | `src/uat/monte_carlo.py:208-214` | The inner loop `break`s on ruin. `final_equities`, `max_dd`, and `worst_streak` then describe the prefix up to the ruin trade. Later resampled PnLs are omitted. | The recorded final equity should be the equity after the whole resampled sequence, with ruin still counted if the path touched the threshold. | Capital 100_000, `ruin_threshold_pct=0.5` (ruin at 50_000). A resample that draws `-60_000` then `+1_000_000` stores final equity 40_000 and never applies the win. | Med | 74 | Record ruin when `equity <= ruin_threshold_inr`, and keep walking the resample for the equity, drawdown, and streak stats. |
| 4 | `src/uat/monte_carlo.py:261-263` | The log formats the fraction `p_ruin` with `%.1f%%`. `0.05` renders as `0.1%`. `run_area_5` multiplies by 100 before the same format. | The log should show the percent, `5.0%` for `p_ruin=0.05`. | A book with `p_ruin=0.05` logs `p_ruin=0.1%`. | Low | 95 | Pass `p_ruin * 100` into that format, or use `{:.1%}`. |
| 5 | `src/uat/monte_carlo.py:186-228` | After the trade-count check, `p_ruin = ruin_count / self.n_simulations` with no check that `n_simulations > 0`. | `n_simulations < 1` should fail closed before the loop. | 10 trades and `n_simulations=0`. The loop is empty and the division raises `ZeroDivisionError`. | Low | 90 | Reject `n_simulations < 1` in `__init__`. |

`ruin_threshold_inr = initial_capital_inr * (1.0 - ruin_threshold_pct)` matches the class docstring and the active config value `0.5` (`configs/production/v2_htfcrt_2026_08.json` `uat.monte_carlo`, `ACTIVE_VERSION` read as `v2_htfcrt_2026_08`). `random.choices` matches the class line that says sampling with replacement.

Need to see: none. `build_summary` and the active `uat.monte_carlo` block were read. The test below was not executed.

```python
def test_insufficient_sample_is_not_a_ruin_pass():
    from uat.monte_carlo import MonteCarloEngine, TradeOutcome
    engine = MonteCarloEngine(100, 100_000.0, 0.50, 42)
    result = engine.run(
        [TradeOutcome(pnl_inr=100.0), TradeOutcome(pnl_inr=-50.0)],
        strategy_id="S1",
    )
    assert result.status == "INSUFFICIENT_DATA"
    assert result.p_ruin_pass is False  # current code sets True
```

## PACKET C-0204

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/kill_switch.py:203-209` and `:220-228` | Invalid JSON or an `OSError` on read logs "resetting" and returns `_default_state()`: `tripped=False` and both loss accumulators 0. A valid JSON object is returned as-is, with no merge onto that default. | An unreadable kill-switch file should fail closed (stay tripped) until an operator reset that successfully persists. A partial object should be merged onto the default schema. | State file contents `{`. `KillSwitch(...)` comes back with `is_tripped()` false and zero losses. | High | 88 | On decode/read failure set `tripped=True` and a reason such as `state_unreadable`. Merge dict keys onto `_default_state()`. |
| 2 | `src/uat/kill_switch.py:46-54` via `_default_state` at `:227-228` | The class docstring calls `current_week` the current ISO week. `_ISO_WEEK` is `"%Y-W%W"`. `%W` is Monday week-of-year with week 0 before the first Monday, and `%Y` is the calendar year. `register_trade` (`:129-131`) zeros `weekly_loss_inr` when that string changes. `_today` is `date.today()` (local calendar). `trip_ts` is `datetime.now(timezone.utc)`. | Week identity should be ISO (`%G-W%V`). The loss day and the trip timestamp should use one declared clock. | A local Friday that is still the previous UTC day, or a calendar-year boundary inside one Monday-Sunday week: the `%Y-W%W` string changes and the weekly loss counter resets. Exact strings were not executed. | Med | 88 | Format the week with `%G-W%V`. Drive `_today` and `_this_week` from the same UTC or configured market clock as `trip_ts`. |
| 3 | `src/uat/uat_runner.py:116-127` | `__init__` builds `self._ks` from `daily_loss_limit_inr` / `weekly_loss_limit_inr` / `state_file` (active config 9000 / 25000 / `logs/kill_switch_state.json`). No method in this module reads `self._ks`. | The configured switch should be the switch the runner consults, or it should not be constructed. | Construct `UATRunner` with the active `uat` section. The object loaded from the live state path is unused. Area 6 later builds other switches with hardcoded 1000 / 25000. | Low | 90 | Drop the unused construction, or point area 6 at `self._ks` limits without the live state file. |

`MonteCarloEngine.__init__` applies `ruin_threshold_pct` as a fraction. Active `uat.monte_carlo.ruin_threshold_pct` is `0.5`, which is a 50% drawdown. `StrategyOrchestrator` with `config=None` loads its own production section. That path is consistent with the active `uat` section, which has no `strategy_orchestrator` key.

Need to see: host timezone was not read, so the size of the local-versus-UTC day split is unverified. The two clocks are in the source.

```python
def test_unreadable_state_file_fails_closed(tmp_path):
    from uat.kill_switch import KillSwitch
    p = tmp_path / "kill_switch_state.json"
    p.write_text("{", encoding="utf-8")
    ks = KillSwitch(1000.0, 5000.0, p)
    assert ks.is_tripped() is True  # current code returns a clear default switch
```

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-033 semantic review of C_batch30 (read-only)
Decision/Output: Reviewed C-0120, C-0121, C-0122, C-0202, C-0203, C-0204 from source. High: Monte Carlo insufficient-data pass bit; kill-switch persist/load fail-open. Reply printed only — this turn forbids file writes, so the outbox file was not updated and the failing tests were not executed.
Belief Update / ROI / Goal: Goal: keep UAT safety gates from reading a skipped test or a lost trip as permission to trade. Belief: the area-5 pass bit and the kill-switch state file both fail open on the unread/unwritable path. Knowledge ROI: high for those two gates; the interpreter items are research-path only. Action: leave remediation for an authorized edit turn.
Open Questions: Host timezone for the kill-switch day bucket. numpy percentile behavior on NaN (not executed).
Next Step: None in this session. An implementer can pick up the two High tests.
---
STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl

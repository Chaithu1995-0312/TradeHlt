Commit SHA: NONE — Git could not create `.git/index.lock`: Permission denied.

§3 reply block

| Row | Result | Test nodeid | Raw result |
|---|---|---|---|
| FR-053 | CONFIRMED | `tests/flow_review/test_fr_053.py::test_journal_spread_is_adverse_for_long_and_short` | FAIL: SHORT fills 100.5/97.5, net 2.0R; LONG control passes. |
| FR-041 | CONFIRMED | `tests/flow_review/test_fr_041.py::test_missing_executing_checkpoint_fails_closed` | FAIL: did not raise `StackVersionError`. |
| FR-054 | CONFIRMED | `tests/flow_review/test_fr_054.py::test_below_minimum_lot_is_not_counted_as_closed_trade` | FAIL: zero-size order counted as one winning trade, +1R. |
| FR-055 | CONFIRMED | `tests/flow_review/test_fr_055.py::test_h4_roi_uses_four_hour_bar_duration` | FAIL: 0.0625 years instead of 1.0. |
| FR-057 | FALSE ALARM | `tests/flow_review/.tmp_t003/test_fr_057.py::test_runner_emitters_receive_h4` | PASS: both constructor spies receive H4. |
| FR-037 | CONFIRMED | `tests/flow_review/test_fr_037.py::test_gap_reason_reports_previous_to_current_timestamp` | FAIL: reason repeats current timestamp. |
| FR-058 | CONFIRMED | `tests/flow_review/test_fr_058.py::test_trailing_blank_line_count_matches_yielded_rows` | FAIL: count 2, yielded 1. |
| FR-059 | FALSE ALARM | `tests/flow_review/.tmp_t003/test_fr_059.py::test_empty_file_raises_named_ingestion_error` | PASS: named `DatasetIntegrityError` for empty corpus. |

The six confirmed tests have strict FR-specific xfail markers: **6 failed with `--runxfail`; 6 xfailed normally**. Passing probes were excluded from the attempted commit.

FR-053: `BacktestRunner.run` computes `spread_half = candle.close * self.cfg.simulated_spread_pct / 2` at `backtest_v2.py:3681` and passes it to the journal.

FR-055: `_roi_block` has no timeframe/config argument; duration comes from `_BT_TELEMETRY["bar_minutes"]`, independently of `cfg.timeframe`.

Construction floor: 139 setup errors, including session-log `PermissionError`. No source/config edits or writes to `D:/Tradelatest`.

STATUS: BLOCKED - tests verified, but read-only .git prevents staging and committing
checked: 2026-10-24 tracker imported test_fr_{037,041,053,054,055,058} into D tree; --runxfail: 6 failed for the stated reasons, normal: 6 xfailed. FR-057 and FR-059 probes (clone .tmp_t003) re-run: 2 passed (FALSE ALARM candidates, not imported).

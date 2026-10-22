# EPIC-86 calibration pilot - RESULT (2026-10-22)

Reviewer: Grok (had read access to the clean checkout `C:\Tradelatest-wt-fr86-base`, commit `75ef95ed`; reported no files edited).
Packets were rendered WITHOUT the KNOWN list.

| Pilot | Planted (already-recorded) defect | Found? | Grok row |
|---|---|---|---|
| PILOT-1 `A-0311` | S5 `str(volatility_regime)` vs `"TRENDING"` on an int8 tercile (F-116) | YES | #2, High, 96%, correct lines 131-135 |
| PILOT-2 `A-0312` | S6 `macd_hist_z` vs `macd_hist_min=2e-05` (F-116) | YES | #1, High, 90%, correct lines |
| PILOT-3 `A-0263#3` | post-commit engine gate fails open (F-102); silent swallows (F-105) | YES | #1 High 96% (F-102); #5/#6 (F-105 class) |

**Recall 3 / 3 -> PASS** (bar was >= 2 of 3, right file:line). Prompt is NOT tightened; Wave 1 may proceed.

## Cross-check of Grok's other rows (Claude, source-read at 75ef95ed) - see `flow_review/bugs.jsonl`

13 rows: 3 rediscoveries of known defects (FR-001, FR-005, FR-008), 5 CONFIRMED new or newly-scoped (FR-002, FR-004, FR-006, FR-009, FR-010), 2 confirmed-but-known-class (FR-011 documented fail-open, FR-012 unsure), 3 UNSURE (FR-003, FR-007, FR-013).

Most valuable new finds (each read in source; NO test run yet, so none is a confirmed bug by the EPIC-86 rule):
- **FR-002** S5 reads `swing_high`/`swing_low` as prices; the canonical columns are int8 0/1 flags (`feature_pipeline.py:822-823`), so on the `backtest_v2` orchestrator path S5's range is <= 1 and it can never trade. `strategy_backtest.py:307-308` remaps prices into those keys on the other path only.
- **FR-009** `backtest_v2.py:3846` overwrites the orchestrator dict's `atr` with the absolute ATR; strategies then multiply by close again (`_atr_price`). Value of `atr_abs` not executed.
- **FR-010** `_strat_consensus_dir` is assigned and never read.

## Calibration notes (honest limits)
- n = 3, planted defects were all F-116/F-102/F-105-shaped, so this measures recall on "consumer-contract" and "fail-open" classes, not on arithmetic or off-by-one bugs.
- Grok's proposed pytest for PILOT-3 High #1 is a source-text grep (`"_engine_vetoed = True" in handler`), not a behavioural test. Codex must replace such tests with behavioural ones; the Codex lane rules already require "no mocks of the code under test".
- Grok's example inputs sometimes patch `_get_lot_size`/`_calc_*` on the strategy; acceptable for isolating the defect, but the Codex test must still call the real `compute`.
- Grok pasted a SESSION LOG entry that was not written anywhere; it carried no repo authority and was ignored.

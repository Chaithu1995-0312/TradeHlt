# EPIC-87 implementation — entry/stop/target by timeframe under Account C

| Field | Value |
|---|---|
| Status | **IN PROGRESS.** Built and tested: STORY-87.3 (corpus join) and STORY-87.1 (bar-time record, research route), both committed in `74f3ff54`; STORY-87.4 (timeframe in the holdout key), §2.3, not yet committed. Nothing measured. |
| Date | 2026-11-06 |
| Design | [`docs/research/multi_timeframe_number_validation_design.md`](../research/multi_timeframe_number_validation_design.md) §7 |
| Queue | `multi_llm/build_queue.jsonl`, EPIC-87 (STORY-87.1 … 87.10) |
| Authority | Research only. No production config, no `ACTIVE_VERSION`, no engine change (CLAUDE.md §6.5). The whole repository is a research-only trading tool (user, 2026-11-06). |
| Owners | Claude: 87.1, 87.3, 87.4, 87.5, 87.7, 87.8. Codex: 87.2, 87.6, 87.9, 87.10. |

---

## 1. What this program is for

The user wants to know, on gold, **which entry, stop and target work on which timeframe** (M5 to W1) under the
**Account C** limits. Every trade's evidence must be recorded, and risk-management rules are read off the results.
Two rules shape how the code is built:

- **Test design over coverage percentage.** The worst defect here is one that quietly changes a measured R, a bar
  time, a cost or a size. Every new test must fail when one line of the code it covers is deliberately broken.
- **Every flow records the bars it calculated on.** A trade must say which bar the decision used, which bar it filled
  on and which bar it exited on (F-110 found entries priced one bar stale).

## 2. Built so far

### 2.1 STORY-87.3 — one XAUUSD M15 corpus to 2026-10-06

**Code.** `src/data_ingestion/corpus_join.py` (new):

| Function | Does |
|---|---|
| `plan_join(parents, instrument, timeframe)` | Admits each parent through `corpus_store.load` (identity + configured clock). Requires one shared `clock_id`, one header and strictly increasing timestamps. Inside any range two parents both cover, every bar must exist in both and be byte-identical, or the join is refused. Returns the joined rows in memory; writes nothing. |
| `write_join(plan, out)` | Writes the CSV and `<out>.join_manifest.json`. Never overwrites either. |
| `declare_joined_clock(out, manifest, reviewed_by=…)` | Adds one record to `configs/data_provenance/ohlcv_clock_registry.json`: the parents' clock, an attributable reviewer, and a note naming the parents. Refuses if the bytes changed since the join or a record already exists. |
| `verify_joined(out, manifest)` | Full sequence-checked admission of the joined file. Its sha256, row count and clock must equal the manifest. |

Parents are admitted at identity level because the dated parent name
(`XAUUSD_M15_2026-04-20_to_2026-10-06.csv`) fails `validate_dataset`'s filename-symbol check. The parser reads the
symbol as `XAUUSD_M15_2026-04-20_to`. The joined file has a plain `XAUUSD_M15.csv` name, and it passes the full check.

**Run (2026-11-06).**

| | Value |
|---|---|
| Parent 1 | `data/mt5/XAUUSD_M15.csv`: 47,275 rows, sha256 `4d73f5ce…`, broker time 2024-05-22 01:00 → 2026-05-21 23:45 |
| Parent 2 | `data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv`: 11,148 rows, sha256 `494e045b…`, 2026-04-20 01:00 → 2026-10-06 19:45 |
| Overlap | 2026-04-20 01:00 → 2026-05-21 23:45 broker time: **2,208 bars, all byte-identical** (OHLC and volume) |
| Output | `data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv`: **56,215 rows**, sha256 `878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94`, clock `mt5_icmarkets_xau` |
| Full admission | `validate_dataset` APPROVE with warnings: 601 intra-session gaps, 0 missing candles, largest 12 candles |
| Clock record | One new record (13 lines), reviewer `user-authorized-2026-11-06 (chat: holdout window A …)` |

The CSV and its manifest are local data under the gitignored `data/` tree. The clock record is tracked. Running
`plan_join` again on the same parents rebuilds the same bytes (pinned by `test_real_xauusd_join_matches_the_recorded_counts`).

**Windows on the joined corpus (canonical UTC).** Bar counts were measured on the joined file.

| Role | First bar | Last bar | Bars |
|---|---|---|---|
| Train / exploration | 2024-05-21 22:00 | 2026-07-03 16:45 | 50,077 |
| **Holdout** | **2026-07-05 22:00** | **2026-10-06 16:45** | **6,138** |

2026-07-05 22:00 UTC (Sunday) is the first bar of the 2026-07-06 trading day: the broker clock reads 2026-07-06 01:00.
The holdout was already touched by the H1 PDL-sweep rule, the H4 lower-wick rule and the Program 12 one-month slice
(2026-07-07..08-06). Those rules may not be re-tested on it, and every holdout report must say so. The window is
sealed with the measurement contract in STORY-87.7.

### 2.2 STORY-87.1 — bar-time record on the research route

**Scope.** The research route worker `src/research/strategy_execution.py`, which runs EPIC-87. `src/runtime/backtest_v2.py`
is **not** changed: another session holds uncommitted edits in it (see §5).

| Output | Record |
|---|---|
| Each trade | `bar_time`: `timeframe`, `clock_id`, `decision_bar`, `fill_bar` (same bar, `fill_at: decision_bar_close`, since the route supports only bar-close entries) and `exit_bar`. Each bar carries `position`, `bar_open_utc` and `bar_close_utc`. |
| Each account refusal | `bar_time.decision_bar` for the refused bar |
| Report | `bar_time` with `first_evaluated_bar` / `last_evaluated_bar`; `evaluation` also gains `timeframe`, `clock_id` and `last_bar_close_utc` |
| Scanner attribution detail | `bar_time.decision_bar` / `exit_bar` on the corpus bar the detection matched |

- `bar_times(timestamp, timeframe)` takes the bar width from the one bar-size table, `features.calendar_periods.BAR_MINUTES`.
- A timeframe without a width (W1, MN1) is refused, not guessed. STORY-87.4 adds the calendar-based close.
- **Fail-closed guards:**
  - A booked trade whose `opened_at`, `closed_at` or `candle_close` disagrees with its record refuses the whole report.
  - A refusal stamped with a different bar than its position is refused the same way.
- `scanner_attribution` now takes `timeframe` explicitly, like `execute_frame`.

### 2.3 STORY-87.4 — one holdout per timeframe; the route reads M5 and the joined corpus

**Why.** The one-shot key was (instrument, direction, strategy). A holdout of S2 on M15 would therefore have spent
S2's holdout on H1, H4 and D1 too, and an M15 exploration would have counted as research on every timeframe.
A strategy on another timeframe reads different bars, so it is a different trial.

**Code** (`src/control_plane/research_execution.py`):

| Change | Behaviour |
|---|---|
| `trial_key(request, timeframe)` | sha256 of instrument, direction, strategy and timeframe. The timeframe is required and must be in `TIMEFRAMES`; there is no default. FM labels are still one trial. |
| `legacy_trial_key(request)` | The pre-2026-11-06 key. A holdout claimed under it covers every timeframe, so it refuses a holdout on any timeframe. No such claim exists today. |
| `_touches(item, request, timeframe)` | Only explorations on the same timeframe count as earlier research. A ledger plan without a recorded timeframe counts for every timeframe. All 9 saved plans record M15. |
| `require_holdout_window` | Recomputes the key from the plan's request and `source.timeframe`, and refuses a plan whose stored key differs. Messages name the timeframe. |
| `TIMEFRAMES = ('M5', 'M15', 'H1', 'H4', 'D1')` | M5 added. The corpus filename pattern and `_source_run` read this one tuple instead of two literal copies. W1/MN1 stay out: they have no fixed bar width (`bar_times` refuses them), and no W1 corpus exists until STORY-87.2. |

**Evidence.** The route lists the joined corpus:
- `data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv`, M15, clock `mt5_icmarkets_xau`, 2024-05-21 → 2026-10-06 UTC.
- `corpus:<that path>@2026-07-05..2026-10-06` resolves to exactly the holdout bars, 2026-07-05 22:00 → 2026-10-06 16:45 UTC.

M5 (`data/mt5/XAUUSD_M5.csv`) is listed but still cannot execute: its clock record has no `clock_id`, so admission
refuses it until the user declares one.

**Rule text updated** wherever it appears:
- `configs/research/hypothesis_research_policy.json` (exploration and holdout `_comment`);
- the dashboard help text in `ui_kits/crt_dashboard/assets/dashboard.js` and `researchRecords.jsx`;
- `ui_kits/crt_dashboard/README.md`.

The policy values are unchanged.

## 3. Tests

| File | Tests | What each would catch |
|---|---|---|
| `tests/test_corpus_join.py` (new) | 8 | A lost, duplicated or reordered row. A changed line ending. One differing overlap bar. A bar missing from one parent inside the overlap. Mixed or missing clocks. Mismatched headers or unordered parents. An overwrite. Admitted bytes or clock differing from the manifest. An unattributed or stale clock declaration. A drift in the real join's counts (skipped where the local data is absent). |
| `tests/test_bar_time_record.py` (new) | 6 | A record shifted by one bar. A wrong exit bar. A hard-coded 15-minute width. A guessed W1 width. A report window that cannot be traced to bars. A refusal without its bar. A booking stamped with another bar. |
| `tests/test_research_execution.py`, STORY-87.4 | +7 (39 total) | An M15 exploration blocking an H1 holdout. An H1 touch being ignored. A key without a timeframe. An old plan with no timeframe being ignored. The key change re-opening a holdout claimed under the old key. A claim on one timeframe blocking another. A forged key. M5 or a subfolder corpus missing from the route. Also a real-data check that the route lists the joined corpus and resolves the exact holdout bars (skipped where the local data is absent). The existing holdout test and ledger helper now carry a timeframe. A W1 file is shown to be excluded from the route. |
| `tests/test_research_execution.py` (3 tests edited) | 32 total at STORY-87.1 | The worker test's fake corpus now has a clock; it checks that `clock_id`, `timeframe` and `last_bar_close_utc` reach the report. The scanner test checks the detection's bar record. Two scanner calls pass `timeframe`. |

**Planted-break check: 9 of 9 caught.** Each break was a single changed line, run against the named test.

| Module | Break | Result |
|---|---|---|
| corpus_join | overlap row comparison disabled | caught |
| corpus_join | missing-bar check disabled | caught |
| corpus_join | clock check loosened | caught |
| corpus_join | ordering check disabled | caught |
| strategy_execution | decision bar taken from the next bar | caught |
| strategy_execution | exit bar taken from the previous bar | caught |
| strategy_execution | width fixed at 15 minutes | caught |
| strategy_execution | booking-disagreement guard removed | caught (`DID NOT RAISE`) |
| strategy_execution | scanner exit bar = decision bar | caught |

A control run with no break planted passed.

**STORY-87.4 planted breaks: 6 of 6 caught**, all in memory only, against a control that passes:
- the key ignores the timeframe;
- every same-strategy touch counts on every timeframe;
- a plan without a timeframe is ignored;
- the legacy-claim check is removed;
- the forged-key check is removed;
- M5 is dropped from `TIMEFRAMES`.

Related runs after STORY-87.4:
- `test_research_execution` + `test_bar_time_record` + `test_dashboard_operations`: 69 passed, 1 failed (the stale paper daily-limit test below);
- `test_equation_chain`, which calls `research_corpora`: 6 passed.

- The first seven breaks were written to disk and restored.
- One write hit `Errno 22`. That was most likely the coverage run reading the file. The planted width break was then
  reverted by hand, and the file was checked line by line.
- The last two breaks were planted in memory only.

**Related runs.** `test_corpus_join` + `test_bar_time_record` + `test_research_execution` + `test_ohlcv_clock_provenance` +
`test_dashboard_operations` + the corpus-store and clock tests: **154 passed, 2 failed.** Both failures predate this work:

- `test_corpus_clock_contract.py::test_E_no_source_clock_conversion_outside_the_boundary` flags
  `src/charts/recorded_run_evidence.py` and `src/research/mt5_demo.py`. Both were last committed 2026-11-04 (`d8c5f39e`)
  and are not touched here.
- `test_dashboard_operations.py::test_paper_daily_limit_uses_isolated_risk_state` expects a ₹4,000 loss to trip a 1%
  daily limit. The active account is now C (₹5,04,000), where 1% is ₹5,040. The test is stale after the 2026-11-02
  account change; it does not touch the changed code.

## 4. Remaining work, in dependency order

| Story | Owner | Blocked by | Note |
|---|---|---|---|
| 87.1 rest | Claude | other session's `backtest_v2.py` edits | Same record on the backtest ledger, once that file is free |
| 87.4 | Claude | — | **Done** (§2.3). W1/MN1 calendar widths move to after 87.2, which builds the W1 corpus. |
| 87.2 | Codex | M5 clock (user) | `data/mt5/XAUUSD_M5.csv` has no `clock_id`; only the user can declare one |
| 87.5 | Claude | — | Account C daily-loss and open-risk caps on a running balance; refusal reason per constraint |
| 87.6 | Codex | 87.1, 87.5 | Per-trade evidence via `research.trade_trace` |
| 87.7 | Claude | 87.2, 87.3, 87.5 | Freeze the grid, controls and verdict rule; seal the `MC-*` contract and the §2.1 windows |
| 87.8 | Claude | 87.4, 87.6, 87.7 | Slices first, then one holdout shot per (instrument, direction, strategy, timeframe) |
| 87.9 | Codex | 87.8 | Risk report, information only |
| 87.10 | Codex | 87.1, 87.5 | Cross-review with the planted-break rule; per-package coverage |

## 5. Cautions

- **Concurrent sessions.**
  - `src/runtime/backtest_v2.py` has another session's uncommitted edits (46+/8−). This work does not touch it.
  - A Codex full-suite coverage run started 2026-11-06 01:25 and imported these modules before they changed. Its
    coverage numbers for `strategy_execution.py` and `test_research_execution.py` describe the earlier code.
- **Commits.**
  - STORY-87.1 and 87.3 are in `74f3ff54`, committed 2026-11-06 with `--no-verify` by user decision. The floor's only
    red was the known decision-chain check.
  - STORY-87.4 is not committed yet. Its changes are in:
    - `src/control_plane/research_execution.py`
    - `tests/test_research_execution.py`
    - `configs/research/hypothesis_research_policy.json`
    - the three `ui_kits/crt_dashboard/` files
    - this doc
    - the design doc
    - `multi_llm/build_queue.jsonl`
- **Existing plans.** `configs/` is part of the plan's source hashes, so the policy-comment edit changes the source
  hash. The 9 saved route plans have already run, so nothing is lost. A plan prepared before this change and launched
  after it would be refused as "source changed", which is the existing fail-closed behaviour.
- **No measurement has run.** No result exists to read, so no finding is registered.

## 6. Reproduce

```text
venv\Scripts\python.exe -m pytest -q tests/test_corpus_join.py tests/test_bar_time_record.py tests/test_research_execution.py
```

```python
from data_ingestion.corpus_join import plan_join
plan = plan_join(["data/mt5/XAUUSD_M15.csv", "data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv"], "XAUUSD", "M15")
assert plan.sha256 == "878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94"
```

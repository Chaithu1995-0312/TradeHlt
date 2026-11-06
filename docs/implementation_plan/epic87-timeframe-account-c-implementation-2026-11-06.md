# EPIC-87 implementation — entry/stop/target by timeframe under Account C

| Field | Value |
|---|---|
| Status | **IN PROGRESS — build complete up to the sealing gate; nothing measured.** Committed: STORY-87.1 and 87.3 (`74f3ff54`), 87.4 (`fb57c955`). Built and tested, not committed: 87.5 Account C caps (§2.4), 87.2 higher-timeframe projections (§2.5), 87.6 evidence rows and 87.9 risk summary (§2.6). Pre-registration drafted, unsealed ([link](../research/preregistration-epic87-timeframe-account-c.md)); it needs the user's decisions and the controls (STORY-87.11) first. |
| Date | 2026-11-06 |
| Design | [`docs/research/multi_timeframe_number_validation_design.md`](../research/multi_timeframe_number_validation_design.md) §7 |
| Queue | `multi_llm/build_queue.jsonl`, EPIC-87 (STORY-87.1 … 87.10) |
| Authority | Research only. No production config, no `ACTIVE_VERSION`, no engine change (CLAUDE.md §6.5). The whole repository is a research-only trading tool (user, 2026-11-06). |
| Owners | Claude, all stories: the user ended parallel sessions on 2026-11-06. (The queue's original Codex assignments for 87.2, 87.6, 87.9 and 87.10 are superseded.) |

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

### 2.4 STORY-87.5 — Account C daily-loss and open-risk caps at admission

**Code** (`src/research/strategy_execution.py`): `make_journal` records `journal.account_limits` — account id, capital,
`max_daily_loss_pct`, `max_portfolio_risk_pct`, the per-trade risk percent and the day/loss bases — read through
`AccountRules.gate_limit`, the authority `UltronRiskGate` already uses. Nothing is copied. `account_gate()` is called
before a trade is booked and follows UltronRiskGate's order and comparisons:

| Check | Refuses when | Reason recorded |
|---|---|---|
| Daily loss (UltronRiskGate check 4) | booked pre-tax losses of earlier trades closed the same UTC day (wins do not offset) are **≥** the cap, as a percent of capital | `daily_loss_limit` |
| Next-trade loss look-ahead (study only, user decision 2026-11-06) | booked losses + this trade's full-stop budget (`trade_risk_pct`) is **>** the daily cap | `next_trade_loss_limit` |
| Exposure (check 5) | open risk + this trade's risk is **>** the portfolio cap | `over_exposure` |

A refusal goes through the journal's own rejection record, so it carries its bar (§2.2) and the values the gate measured.
Every admission attempt, admitted or refused, stores `{daily_loss_pct, open_risk_pct, gate}`. The report gains
`refusals_by_reason` and `account_limits`.

**Measured with the real Account C config (synthetic gold stop, real journal):** a full stop books **1.38%** of capital
pre-tax. After three stops the day is at 4.14% (< 4.5%), the gate admits a fourth, and the day ends at **5.52%**. That is
above FundedNext's 5% daily limit, which the config comment says no code enforces; the same comment's "3 full losses = $270"
assumes the gate stops at three. This is `UltronRiskGate`'s own semantics (it refuses once the loss has *reached* the cap), so
it is not changed in the gate. The risk summary counts the days it happens (`days_booked_over_cap`).

**Decided 2026-11-06 ("Next trade possible loss") and built:** the study turns on `next_trade_loss_lookahead`
(`make_journal(..., next_trade_loss_lookahead=True)`, passed only by `execute_request`; default off for paper, equation chain
and benchmark callers). The check sits between checks 4 and 5. With Account C numbers (cap 4.5%, budget 1.5%, stop 1.38%)
a day admits at most 3 stops and ends at 4.14%. The budget is an upper bound on a booked stop; a gap through the stop can
still exceed it, and `days_booked_over_cap` counts those. Each attempt also stores `potential_loss_pct`.

### 2.5 STORY-87.2 — H1/H4/D1 as in-memory projections of the M15 corpus

**Design correction.** The first build wrote stored H1/H4/D1/W1 files. The dataset registry refused them
(`FORENSIC / NOT_ADMITTED`: CORPUS_AUTHORITY §3 says a higher timeframe is a projection, never a second corpus). Those four
clock records were reverted, and the files are kept under `results/epic87/timeframe_build_rejected_2026-11-06/`. The route
now projects in memory.

**Code.** `src/research/timeframe_build.py`: `project_frame` runs `features.parent_candle.ParentCandleBuilder` direct from M15
on the market calendar, drops the trailing bucket (the producer never emits it) and the leading one (no earlier bar proves
it complete), and returns canonical UTC with a `first_bar` column. `projection_identity` records (corpus identity, rule,
parent sha256, producer, derivation, calendar). `native_parity` is the F-080 comparison against a native broker file.
`window_membership` puts a projected bar in a window only if **all** its M15 children are in it.

**Why membership is by children.** Measured on the real holdout: by label alone, the H4 bar labelled 2026-07-05 21:00 UTC
(the Sunday-night opening stub) and the whole first D1 bar — the 6 July trading day — fell outside the window, because the
market day opens at 21:00 UTC in summer and the first M15 bar is 22:00. By children: H4 **400** bars from 2026-07-05 21:00, D1
**66** bars from 2026-07-05 21:00, H1 1,534, M15 6,138. A bar that straddles the start is excluded so no pre-window data leaks in.

**Route wiring.** A request may name a `timeframe`; absent means the source file's own. `projection_for` accepts only an M15
source, records the projection in the plan, and refuses a source whose bytes changed. `plan_timeframe` makes the trial key and
the ledger use the evaluated timeframe. The worker projects before computing features and refuses a projection whose parent
bytes, producer or calendar differ from the plan.

**Parity (real corpus).** H4 3,093 / 3,093 and H1 11,826 / 11,826 bars equal MT5's own, 0 mismatches. Projected counts:
H1 14,063 · H4 3,678 · D1 612 · W1 123.

**Not done.** W1 is not offered by the route (123 bars; no fixed bar width for `bar_times`). M5 cannot load until the user
declares its clock.

### 2.6 STORY-87.6 and 87.9 — evidence rows and the risk summary

**Code.** `src/research/route_evidence.py`. After every account-booked study the worker writes `evidence.jsonl` beside
`report.json` (atomically, before the report, so a failure leaves no report). One row per trade and per refusal:
- **Trial and provenance:** instrument, direction, strategy, FM, timeframe, method, validation, report status, clock, projection
  identity, corpus sha256, config version and sha256.
- **Bars:** decision, fill and exit bars with their open and close times.
- **Prices:** entry, the strategy's stop, the booked stop (and whether the risk floor widened it), TP2, size.
- **Money:** gross and net R, after-tax R, INR before and after tax, tax, cost pips, nights held and carry status.
- **Account:** what the gate measured and decided, and the limits in force.

A quantity the report does not hold, or a non-finite one, is `null` and named in `missing`; it is never zero. The scanner
method books no trades and writes no evidence file.

`risk_summary(rows)` groups by (instrument, direction, strategy, timeframe) and reports: refusals by reason; the refusals by
the account gate; days stopped by the daily cap; the largest daily loss booked against the cap; **days booked over the cap**;
the longest losing streak (a flat trade breaks a streak); stops widened by the risk floor; and the stop distance as a share of
price. It states `economic_claims_allowed: false` and proposes no rule.

### 2.7 STORY-87.11 — matched controls on every study

`src/research/route_controls.py` reuses Program 12's `timeframe_ladder.controls` (`random_seeds` = 20261005 + i for 100
seeds, `random_entry_means`, `passive_drift_r`, `percentile_rank`); nothing is re-implemented. `execute_frame` adds
`report['controls']`, and `route_evidence` writes it as one `controls` row and into each risk-summary group.

| Part | Definition |
|---|---|
| Strategy side | mean net R of the cell's trades; mean passive drift over the same entries and exit bars; the difference |
| Random-entry | 100 seeds; each gives every trade a random start bar inside the evaluated window, same holding, same R unit, same direction; reports mean, 5th/95th percentile and the cell's percentile among the seed means |
| Every-bar same-side | the cell's side entered on every evaluated bar at the cell's median holding length and median stop share of price; mean R |
| Basis | close-to-close, no stop, no target, no cost. The cell's figure is net, so the comparison is conservative against it |
| Window | draws never come from before the first evaluated bar, so a holdout control reads no training bar |
| Missing | no trades → `NO_TRADES`; window shorter than the holding length or a trade without a usable stop → `UNAVAILABLE` with the reason; never a zero |

How the controls gate a PASS is a proposal in the pre-registration §7 and waits for the user's review. The route's own
holdout verdict is unchanged.

**Not done.** The page that shows these (STORY-87.6/87.9 "results page") and the adapter into `research.trade_trace`, whose
reader takes backtest run directories, not route reports.

## 3. Tests

| File | Tests | What each would catch |
|---|---|---|
| `tests/test_corpus_join.py` (new) | 8 | A lost, duplicated or reordered row. A changed line ending. One differing overlap bar. A bar missing from one parent inside the overlap. Mixed or missing clocks. Mismatched headers or unordered parents. An overwrite. Admitted bytes or clock differing from the manifest. An unattributed or stale clock declaration. A drift in the real join's counts (skipped where the local data is absent). |
| `tests/test_bar_time_record.py` (new) | 6 | A record shifted by one bar. A wrong exit bar. A hard-coded 15-minute width. A guessed W1 width. A report window that cannot be traced to bars. A refusal without its bar. A booking stamped with another bar. |
| `tests/test_account_limits.py` (new) | 5 | Limits copied instead of read from the active account; no daily limit; `>` instead of UltronRiskGate's `>=`; a limit that never resets at UTC midnight; wins offsetting losses; a later trade's loss counting; no exposure check; the gate not running. |
| `tests/test_timeframe_build.py` (new) | 8 | A local re-aggregation or cascade; the leading partial bucket kept; bucketing on the raw UTC hour; a mid-week W1; unknown rules; a projection that cannot be traced to its parent; a parity check that cannot fail; window membership by label (drops the first trading day) or one that lets a straddling bar in. |
| `tests/test_route_projection.py` (new) | 8 | A projection recorded for the file's own timeframe or from a non-M15 source; a holdout fixed on M15 bars while H1 is evaluated; the trial key or ledger reading the file's timeframe; the worker computing features on the wrong bars; a changed parent accepted; the worker choosing bars by label; no evidence file, or one written for a scanner report. |
| `tests/test_route_controls.py` (new) | 11 | A no-trade cell scored as zero; wrong R unit, holding or side; draws from before the evaluated window; percentile counting ties or using the wrong figure; a band that is the extremes; one seed; a short window raising instead of saying so; controls missing from the report, evidence file or summary; a summary group lost for a zero-trade cell. |
| `tests/test_account_limits.py` look-ahead (3 added) | 3 | The look-ahead on for other callers or off for the study; `>=` for `>`; a win offsetting losses; not reset at the UTC day; not recorded in the report. |
| `tests/test_route_evidence.py` (new) | 9 | NaN reaching JSON; a missing quantity as zero; a widened stop unflagged; refusals that do not name the limit or what the gate measured; malformed rows; a half-written or stale evidence file; a streak counted across a win or a flat trade; a summary that mixes timeframes or hides which constraint bound; days over the cap miscounted. |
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

**STORY-87.5 to 87.9 planted breaks** (all in memory, each group against a passing control):
- account limits: 7 of 7 caught;
- projection and window code: 5 of 5;
- route wiring in `research_execution.py`: 6 of 6;
- worker wiring in `strategy_execution.py`: 3 of 3 plus the evidence hook 2 of 2;
- evidence and risk summary: 12 of 12.

Three breaks **survived** on the first pass and each exposed a missing test, now added: the worker choosing bars by label, a flat trade counted as a loss in a streak, and the evidence hook running for a scanner report.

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

## 4. Remaining work

| Story | State | What is left |
|---|---|---|
| 87.1 | in progress | The same record on the `backtest_v2.py` ledger, once another session's uncommitted edits there are resolved |
| 87.2 | in progress | M5 stays out (user, 2026-11-06: only data the MT5 terminal shared; its M5 ends 2026-07-02, before the holdout, and has no clock). W1: not offered by the route |
| 87.3 | done | Corpus identity and holdout window sealed in the contract (2026-11-06) |
| 87.4, 87.5 | done | — |
| 87.6, 87.9 | in progress | Evidence rows and risk summary are built; the results page and the `trade_trace` adapter are not |
| 87.7 | done | **Sealed 2026-11-06** (user: "Yes, seal"): `MC-TFRAME-ACCTC-XAUUSD-V1`, frozen code `d264ea54`, pre-registration §11. mt00/mt01 UNRUN, `economic_claims_allowed` false |
| 87.8 | pending | Unblocked. Plans are prepared **after** the sealing commit (the contract is under `configs/`, which the route hashes); exploration on train slices first, then one holdout shot per advancing trial |
| 87.10 | in progress | Planted-break check done for all new tests; per-package coverage waits for the baseline run, which has not produced a result |
| **87.11** | done | Random-entry (100 seeds) and every-bar same-side controls in the route; 11 tests, 19 planted breaks caught; gating rule accepted and sealed in the contract |

## 5. Cautions

- **Concurrent sessions.**
  - `src/runtime/backtest_v2.py` has another session's uncommitted edits (46+/8−). This work does not touch it.
  - A Codex full-suite coverage run started 2026-11-06 01:25 and imported these modules before they changed. Its
    coverage numbers for `strategy_execution.py` and `test_research_execution.py` describe the earlier code.
- **Commits.**
  - STORY-87.1 and 87.3 are in `74f3ff54`, committed 2026-11-06 with `--no-verify` by user decision. The floor's only
    red was the known decision-chain check.
  - STORY-87.4 is in `fb57c955` (same decision).
  - STORY-87.5, 87.2, 87.6 and 87.9 are **not committed**. Their files:
    - `src/research/strategy_execution.py`, `src/control_plane/research_execution.py`, `src/data_ingestion/corpus_join.py`
    - new: `src/research/timeframe_build.py`, `src/research/route_evidence.py`
    - new tests: `test_account_limits`, `test_timeframe_build`, `test_route_projection`, `test_route_evidence`; `test_research_execution` edited
    - the pre-registration draft, this doc, the design doc, `multi_llm/build_queue.jsonl`
- **Existing plans.** `configs/` is part of the plan's source hashes, so the policy-comment edit changes the source
  hash. The 9 saved route plans have already run, so nothing is lost. A plan prepared before this change and launched
  after it would be refused as "source changed", which is the existing fail-closed behaviour.
- **No measurement has run.** The plan is sealed, but no exploration run, holdout claim or result exists, so no finding is registered.

## 6. Reproduce

```text
venv\Scripts\python.exe -m pytest -q tests/test_corpus_join.py tests/test_bar_time_record.py tests/test_research_execution.py
```

```python
from data_ingestion.corpus_join import plan_join
plan = plan_join(["data/mt5/XAUUSD_M15.csv", "data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv"], "XAUUSD", "M15")
assert plan.sha256 == "878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94"
```

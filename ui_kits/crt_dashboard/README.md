# CRT Operations Dashboard

The default is **Legacy (original)**, preserving each kit's original colors.
Use **Appearance** at the bottom right to select Legacy, Infra Slate, Developer Blue,
Technical Cyan or Light. Each color field offers named choices such as Cloud
white, Ocean blue and Charcoal, alongside a picker and optional hex entry.
Dropdowns stay synchronized with presets, custom entry and saved colors. The page previews
changes immediately; Apply saves them in this browser, while Cancel or Escape
restores the applied theme. Reset to Default previews Legacy until Apply.
Shared colors and controls live in `ui_kits/shared/theme.css` and `appearance.js`.
Contrast feedback covers primary/muted text on canvas/cards and primary buttons;
it does not certify every chart, status badge or alpha-composited background.
Preferences are shared across kits on the same browser origin; different ports
and standalone files may have separate storage.

Verify theme helpers with `node --test tests/frontend/shared/appearance.test.cjs`.
Run all offline frontend files with `node tests/frontend/run.cjs` from the repository
root; see `tests/frontend/README.md` for browser prerequisites and coverage scope.

The landing screen is **Client Workspace**. Select a supported service and question,
choose a saved run, inspect method coverage, compare runs and export a scope/evidence
JSON. Availability is not a passed research test. Calendar buckets are not retrained
walk-forward studies; a trade bootstrap does not establish holdout or multiple-testing
validity. Pending experiments open structured evidence-readiness screens. These
check run/direction attribution and source hashes, report missing records and export
reviewed audits; they do not execute or certify the experiment.

The Strategy / FM hypothesis builder uses current active-config identities, explicit
registered-callable dependencies and conservative source bindings. Draft choices are
saved in this browser; review acknowledgement is renewed after reopening. Historical
run performance is not attributed to a newly defined strategy/FM hypothesis.

The repeatable browser smoke suite is `tests/frontend/crt_dashboard/client-workspace.smoke.js`
(relative to the repository root). Invoke it
through Playwright MCP's `browser_run_code_unsafe` with that file's absolute path.
It checks service selection, run comparison, export semantics and 390px controls.
It fails if inspection sends a write request. This verifies UI behavior, not strategy
validity. The suite requires saved XAUUSD runs; a second run is needed for comparison.

Build the browser assets after editing JSX:

```powershell
node ui_kits/crt_dashboard/build.cjs
node ui_kits/crt_dashboard/build.cjs --check
```

The compiler is bundled locally. The browser loads `assets/dashboard.js` and does
not compile JSX. The JSX files listed in `build.cjs` are the editable sources.

Start the backend from the repository root:

```powershell
venv/Scripts/python.exe -m control_plane.server --host 127.0.0.1 --port 8787
```

Open `http://127.0.0.1:8787/ui_kits/crt_dashboard/`, or use the existing
static server at `http://127.0.0.1:8000/crt_dashboard/`. API requests target the
local backend on port 8787.

Select an instrument and saved run. Executive, Trades, Replay and Intelligence
use that run's records. Trades supports filtering, CSV export, recorded entry/exit
details, rejection counts, session summaries and the existing candle overlays.

Saved runs are discovered recursively under `results/`, including deeply nested
research backtests. Nested run IDs retain their full results-relative path;
BTCUSDT and BTCUSD remain separate instruments. Linked folders are not followed.
`results/archive/` is never listed, and the results-relative run ids in
`results/archive/hidden_runs.json` stay on disk but are hidden (2026-11-01: the 15
top-level runs moved to `results/archive/runs_2026-11-01/`; the 344 nested research runs
stay in place because findings cite their paths). Remove an id from that file to list it again.
Replay supports actual recorded candles, date selection, stepping, playback and
JSON export. Research lists scanner records with server-side pagination and filters.

System reports observed disk space, source-file metadata and kill-switch evidence.
A missing or invalid kill-switch artifact means unknown; an API response or file
timestamp does not establish live-feed health. Runtime and Intelligence display
bounded recorded-event samples with source paths, observation times and omitted-record
indicators. Transition counts are descriptive, not causal estimates or forecasts.

Model evidence panels read registry ancestry and existing drift/configuration-promotion
audits. Missing ancestry, feature PSI or matched shadow-execution results are never
substituted with example values. Registry comparisons compare recorded metadata.

Historical Batch (sidebar **Admin / Historical Run**) submits the existing backend
backtest launcher sequentially. It opens without a saved run, since it creates new ones;
the dashboard's run list refreshes when a batch job succeeds. Each selected instrument shows
its M15 data range and whether the chosen UTC period is covered; quick periods (last month,
3 or 6 months, all data) end on the last bar the selected instruments share. An instrument
whose data file is refused (for example an unreviewed clock) blocks the launch with the
reason. A notice appears when the backend on localhost:8787 is not answering.
**Recent backtest jobs** lists `backtest.v2` jobs from `/runs` with period, status and
duration; **Log** shows the last 64 KB of a job's combined log
(`/runs/<id>/logs?tail_bytes=N`; backends without that parameter return whole logs).
backtest_v2 refused BTCUSDT on 2026-11-01 (its ledger could not price a fraction-of-price fee).
Keep the page open for later submissions. Stopping the remaining submissions or leaving the page
does not kill a job already accepted by the backend. Failed or uncertain submissions stop
the remaining batch. Browser verification uses intercepted launch requests and does
not start real trading or backtests.

Read-only endpoints added for these views:

- `/api/system_health?instrument=XAUUSD`
- `/api/run_evidence?instrument=XAUUSD&run_id=...&limit=50`
- `/api/model_evidence`
- `/api/job_status?job_id=...`

Event limits are enforced by the existing control-plane limit configuration.
Event tails have bounded byte reads and omit incomplete trailing JSONL writes.
Job-status polling returns lifecycle fields without scanning artifact lists.

The Strategy / FM hypothesis builder launches and monitors research from the UI
(2026-11-01). Pick a method, review the hypothesis, check readiness, then run:

- **Exploration** (`account_backtest`): books the unchanged strategy with the current
  account rules on any source window (at most 20,000 evaluated bars, plus a declared
  5,000-bar warmup). Every launch is recorded as research on that instrument,
  direction and strategy.

Every method reads either the selected saved run (it must carry a bound corpus
manifest) or a **date window from reviewed market data**: any clock-reviewed file named
exactly `<INSTRUMENT>_<M5|M15|H1|H4|D1>.csv` under `data/` (any subfolder), loaded through the corpus SSOT
in UTC (`/api/research_corpora`). Dates are UTC and the end date is inclusive.
- **Holdout** (`holdout`): one shot per instrument, direction, strategy and timeframe,
  whatever the FM (timeframe added 2026-11-06; an older claim covers every timeframe). The evaluated bars are fixed at preflight and must start after everything
  this route already researched for that key. Pass rule (trade count plus a positive
  bootstrap lower bound on mean net R) is pre-registered in
  `configs/research/hypothesis_research_policy.json` and embedded in the plan. The
  route only knows its own ledger, not studies run elsewhere in the repository.
- **Scanner attribution** (`scanner_results`): re-walks the instrument's recorded
  scanner detections through the canonical exit (stored outcomes are ignored), after
  resolving the scanner clock from the data, and splits them by whether the strategy
  agreed on that bar. Unsized R, not account bookings.

Instruments are the exact keys of the active config's `instrument_specs`. A `SPOT`
contract (BTCUSDT) is LONG-only with notional capped at the per-trade investment; its
fee is a fraction of price, priced by `execution.primitives.costs` from each caller's reference price
(strategies, UltronRiskGate, live sizing hint, min-net-target; backtest_v2's ledger still
refuses it). The BTCUSDT contract was confirmed by the user on 2026-11-01
(fees, spread and slippage are accepted placeholders, not measured fills); the Binance
BTCUSDT M15/H1 files were declared on clock `binance_utc` after an exact bar match with the
reviewed 2020–2026 copies. **Research history and monitor** lists every
launch with live job state and opens any result. Failed jobs can be retried only after
a confirmed process exit; uncertain submissions require job-history reconciliation.
The earlier pre-2025 pilot review is recorded under
`docs/governance/research-execution-claude-review-20261101.md`.

The condition-policy area shows the selected strategy's source rule description,
active configuration settings and inspectable `compute` implementation. This is
current-source evidence, not the configuration of a selected historical run.
Choose **Create new FM rules** to draft up to 12 additional conditions, all required.
Each condition uses an available source-bound FM, a fixed comparison and a finite
numeric value. Drafts persist in this browser separately by instrument and direction;
changing strategy clears its draft conditions. Review and export include the conditions.
Custom rules are **untested drafts**: they do not change production or run through the
configured-strategy executor. Callable inputs, output types and units still need an
execution adapter and validation before these conditions can be tested.

### Operations (2026-11-01)

The **Operations** control is available without a saved run. It exposes global
entry safety, forward paper sessions, bounded agent tasks and completed-research
comparisons without relying on native saved-run visibility. Legacy appearance
remains the default.

- **Safety:** Halt new entries is immediate; resuming requires review of the
  current revision and is refused for active automatic loss latches or missing
  worker acknowledgements. An existing valid legacy state is preserved/migrated;
  absent state requires explicit initialization. Corrupt state blocks entry.
  Halting does not flatten positions, stop research or block protective exits.
  `NO_WORKERS_CONFIRMED`/`UNCONFIRMED` never means every worker is stopped. An
  idle or stale external worker must acknowledge the new revision before resume.
- **Paper trading:** the initial supported profile is BTCUSDT M15 LONG, using
  Binance public market-data-only GET endpoints, up to 1,000 recent bars (the
  incomplete current bar is excluded) and five-second polling. Feed age, cadence
  and history limits are declared in `configs/research/dashboard_operations.json`;
  approval binds its hash as well as the account configuration. The isolated
  registered strategy uses canonical Ultron admission and the research account
  journal, retaining notional, stop, loss, trade-count and minimum-profit rules.
  Paper loss/risk latches are session-local and cannot trip funded-account losses.
  Signals from newly completed bars can fill only on a later fresh observed
  price. Exits use observed prices and the canonical SL/TP kernel; excursions
  between polls are not observed. This is simulated execution, not a calibrated
  fill model or full Fusion-stack paper certification. Costs retain their declared
  provenance; incomplete carry makes liquidation equity unavailable. Stop entries
  continues management of an open simulated position. An interrupted session
  requires explicit recovery with the same configuration; no silent restart or
  automatic funded routing occurs. Snapshots and raw market events/ledgers live
  under `results/paper_sessions/`.
- **Agent tasks:** inspect a saved run, inspect rejections, prepare registered
  research choices or inspect paper sessions. Each task uses a deterministic plan,
  registered read-only tools, the existing agent executor and an audit trail.
  Task artifacts live in `logs/dashboard_agent_tasks/`; interruptions are visible
  and tasks do not silently rerun. These tasks cannot place orders, promote,
  alter account policy or resume entry safety.
- **Comparison:** new account research reports include FM-153, a budgeted LONG
  buy-and-hold reference for the exact evaluated window. Existing compatible
  research results expose **Calculate comparison**. Corpus/config mismatches
  are refused. Initial capital, notional budget, residual cash, costs and tax
  basis travel with the result. Percentage-point differences require complete
  matching net bases. Passive gross mark-to-market and booked strategy cash
  appear in separately labelled charts; they are different path bases. An old
  R-only backtest cannot acquire invented account equity through this feature.

Operations mutations require the localhost origin and a process-local capability
returned by the operations status endpoint. Restarting the server revokes it.
The public feed contract follows the [Binance market-data-only endpoint documentation](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md).

Local verification: 110 targeted operations/research/API checks and 95 existing
risk/paper integration checks passed. Browser checks cover real read-only tool
dispatch, model-bound review controls, mocked safety/start actions, comparison
charts/export and mobile layout. A one-shot public-data warmup admitted 999 closed
bars into a temporary account with no orders. No background paper session or live
halt was started for testing. The repository-wide completion gate remains blocked
by unrelated shared-tree config/lineage/census/runtime-boundary issues (195 checks
passed, five failed); this is not a production-certification claim.

### MT5 demo terminal

Open **Operations → MT5 demo** to connect to the terminal already logged in on this
computer. Only SDK-verified DEMO accounts are accepted. The first connection binds
the account/server fingerprint; changing the terminal account blocks the adapter.
Balance, equity, positions, pending orders and seven days of deals come from MT5,
in its account currency. Tool-owned tickets are labelled separately from other
terminal activity. A monitoring failure leaves a visible stale-data warning.

Manual orders require direction, broker lots, SL and TP, then a short-lived review.
Canonical account/risk/cost checks and MT5 order_check run again before submission.
Global halt blocks entry; native broker SL/TP protection continues. Receipts are
durable before sending, and uncertain sends block further entry until reconciled;
the tool does not retry an order automatically. This is manual full-position SL/TP
execution, separate from the Binance strategy simulation.

`configs/research/mt5_demo.json` declares the terminal, execution policy and explicit
`server/symbol` contract bindings (`spec_key` must equal the exact symbol; `source`
identifies its evidence). The user selected a separate margin-based BTCUSD demo
profile on 2026-11-01, preserving active account risk/target limits. Its exact
ICMarketsSC-Demo contract facts come from the terminal; production configuration
and Binance BTCUSDT are unchanged. The proposed manual test is BUY 0.01 lot,
SL 77,400, TP 84,000, with a $10 margin ceiling; load/check/review before sending.
Buffers are labelled DEMO_ASSUMPTION, never measured fills. Only the explicitly
opted-in, verified demo adapter can price that status; default cost/risk consumers
reject it. Native broker costs replace estimates in monitoring. The declared
ICMarkets server clock normalizes timestamps through the canonical clock contract;
there is no hardcoded seasonal offset. Tests use a simulated SDK; no acceptance
order is implied.

### Trading Playground (2026-11-02)

Open **Trading Playground** from the sidebar without selecting a saved run. The
existing hypothesis builder below it launches date-window exploration and separate
holdout studies. Select a completed report above to inspect entry evidence:

- Entry-hour buckets use UTC signal availability at candle close and include every
  booked winning, losing and flat trade with a finite result. Small samples remain
  explicit; timing buckets are descriptive, not validated time filters.
- FM ranges compare winning with losing/flat entries. Exact snapshots come from
  TradeRecord.features, joined through the selected registry identities. Missing
  outputs are unavailable. Changed source/configuration prevents current FM relabelling.
- **Check latest closed bar** and the optional page-local watch replay the configured
  strategy on the existing public BTCUSDT M15 LONG feed. Other report scopes retain
  historical evidence. Feed history differs from a recovered historical strategy
  state, which is disclosed.
- A recurrence displays indicative entry/stop/target, current FMs, observation times,
  evidence status and an expiry. Review acknowledgement enables JSON export while
  the signal is fresh. Source/configuration changes, gaps, unfinished candles and
  stale quotes are refused. No order or paper session is started.

A passing complete holdout validates the unchanged strategy under that study's
conditions; it does not validate the displayed FM ranges, UTC-hour selection or
future profitability. Position sizing and account/broker approval remain separate.

Checks: `tests/test_strategy_playground.py`, the dashboard Node tests and
`tests/frontend/crt_dashboard/strategy-playground.smoke.cjs`. The smoke test uses
explicit illustrative fixtures and an installed Playwright/Edge; it verifies UI
behavior, including 390px layout and expiry, without market or account actions.

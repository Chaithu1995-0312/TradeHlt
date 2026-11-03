# Backtest Lab — wire to real run data + real "Run Backtest"

## Context
`ui_kits/crt_dashboard/page5_backtests.jsx` looks live but mostly isn't:
- It ignores the run picked in the top bar (e.g. `2026-09-16 10:19 · 3 trades · -1.69R`).
  Equity comes from the instrument's *latest* run; `backtestHistory` is the Gaussian
  `p5_calibration_*.json` list (wrong object entirely).
- Drawdown, Monthly Returns, Session bars and Regime table read `window.DRAWDOWN /
  MONTHLY_RETURNS / SESSION_PNL / REGIME_PERF` — static mock data. That is why the
  heatmap shows 2020–2025 cells for a run with 3 trades in 2024-11 and 2025-02.
- Strategy / Model Set / Period / Mode are hardcoded; **Run Backtest does nothing**.
- Walk Forward slices the equity array into 6 fake "years"; Monte Carlo is a normal
  approximation; Parameters are literal strings ("v5 (35 features)", "EURUSD").

Goal: every number on the page comes from the selected instrument + run + period, and
Run Backtest launches a real `backtest_v2` job. User decisions (2026-10-29): launch real
backtests; keep the labels "Strategy" and "Model Set", wire them to real values.

## What the controls mean (wired behind the existing labels)
| Control | Source | Effect |
|---|---|---|
| Strategy | distinct `config_version` across this instrument's run summaries, plus `ACTIVE_VERSION` | filters the run list; only `ACTIVE_VERSION` is launchable (`backtest_v2` ignores `--config`, `backtest_v2.py:5270`) — other versions are shown "view only" |
| Model Set | `--scorer {static, calibrated}` | launch arg; shown per run from the run's config dump when recorded, else "not recorded" |
| Period | date range, default = selected run's walked range | **view**: filters that run's trades; **launch**: cuts a corpus slice |
| Mode | Standard / Walk Forward | Walk Forward = per-window table (year, or quarter if span < 2y) |
| Run selector | existing top-bar run dropdown (`/api/runs`) | the page now follows it |

## Backend — `src/control_plane/dashboard_api.py` + routes in `server.py`
Reuse `_resolve_run`, `_iter_run_dirs`, `_read_json`, `_safe_float`,
`_session_bucket_ui`, `_volatility_regime_label` (all already in `dashboard_api.py`).

1. `GET /api/backtest_lab/options?instrument=` → `backtest_lab_options_payload`
   - `strategies`: [{config_version, n_runs, launchable}] ; `active_version`
   - `model_sets`: ["calibrated", "static"] (default from the registry ArgSpec)
   - `corpus`: {path, first_ts, last_ts, rows} for the instrument's canonical M15 file
     (via `data_ingestion.corpus_store.load`, the Corpus SSOT)
2. `GET /api/backtest_lab?instrument=&run_id=&start=&end=` → `backtest_lab_payload`
   computed from `<INSTR>_trades.csv` + `<INSTR>_summary.json`, period-filtered:
   - `run`: run_id, config_version, walked range, total_candles, scorer (or null)
   - `kpis`: total R net, win rate, profit factor, max DD (R, from the per-trade
     equity), CAGR (from `capital_after` over the period), per-trade Sharpe
     (mean/std of R; null when n < 2). Unfiltered runs also echo the summary's own
     values so the two can be checked against each other.
   - `equity`: per-trade points [{ts, cum_r}] (not per date); `drawdown` derived from it
   - `monthly`: [{year, cells[12]}] from the filtered trades (not the mock)
   - `trades`: id, opened_at, closed_at, direction, entry_fill, exit_fill, sl, tp1,
     tp2, pnl_rr_net, exit_reason, session, regime label, duration_candles
   - `breakdowns`: by session, by direction, by exit_reason, by volatility regime
     (trades / win rate / PF / sum R); streaks; avg win / avg loss
   - `walk_forward`: per-window rows (trades, R, win rate, PF, cum R at end) —
     labelled "windows of one run", not a re-fitted walk-forward
   - `monte_carlo`: bootstrap of trade R, 1000 paths, fixed seed (deterministic) →
     percentiles of final R and of max DD; `insufficient: true` when n < 30
   - `funnel`: `state_distribution` / `rejection_reasons` from the summary
   - `parameters`: the run's recorded config dump if present in the run dir,
     else the `params` block of `configs/production/<config_version>.json`,
     flagged with which source was used
   - Unknown run / foreign run_id → `{ok:false, error}` (fail closed, like `executive_payload`)
3. `POST /api/backtest_lab/run` {instrument, start, end, scorer} → launch
   - refuse unless the strategy is `ACTIVE_VERSION`; refuse empty/inverted periods
   - cut a slice of the canonical corpus, **start aligned down to the
     `htf_candles_per_range` grid** (lesson in `select_window.py` docstring: an
     unaligned slice opened 0 of 2 expected trades). Reuse
     `semantics/integration/select_window.write_slice` — add an optional `symbol`
     arg (default `"XAUUSD"`, byte-identical for current callers) so the
     `<SYM>_W<from>-to-<to>.csv` name works for any instrument and is not matched by
     the corpus-gate `*_M15*` path rewrite. Slices go to `data/slices/`.
   - start the job through the existing `JobManager.create_run("backtest.v2", …)`
     (same path as `POST /runs`); add a `scorer` choice `ArgSpec` to the
     `backtest.v2` CommandSpec in `registry.py`
   - return the job snapshot; UI polls the existing `GET /runs/<job_id>`
   - warn in the response when the period is longer than 6 months (full runs write
     ~431 MB of logs and have filled D: before)

## Frontend — `ui_kits/crt_dashboard/`
- `apiClient.js`: `fetchBacktestLabOptions`, `fetchBacktestLab`, `launchBacktest`,
  `fetchJob` (POST helper alongside the existing `explainModel` pattern).
- `page5_backtests.jsx`: page fetches its own payload on
  (instrument, run, period) change; drop every `window.*` mock read; KPIs, charts,
  tabs bind to the payload; equity x-axis labels from real dates; empty / error /
  "insufficient sample" states shown plainly. Reuse `LineChart`, `DrawdownChart`,
  `Heatmap`, `VerticalBars`, `Kpi`, `StatusPill` from `charts.jsx` / `shared.jsx`.
  New: a "Funnel" block on Overview (state counts) and exit-reason/regime tables in Stats.
- Run Backtest: confirm dialog (instrument, strategy, scorer, period, estimated
  bars) → POST → status chip (queued/running/done/failed) polling the job → on done,
  refresh `/api/runs` and select the new run.
- `app.jsx`: pass `setSelectedRun` and a `refreshRuns` callback into the page
  (runs list is currently fetched only on instrument change).

## Out of scope (reported, not touched)
- 2-5 min control-plane startup (`jobs.py:137` parses all 4,842 JSONs under `results/`).
- Running non-active config versions (needs `ACTIVE_VERSION` change — gated decision).

## Verification
1. `pytest tests/test_backtest_lab_api.py -v` (new; tmp results dir with a fake run,
   same fixture style as `tests/test_dashboard_run_scope.py`): KPIs vs hand-computed
   values, period filter, foreign run_id fails closed, MC determinism, grid-aligned
   slice start, launch refuses non-active strategy.
2. `pytest tests/test_dashboard_run_scope.py tests/test_control_plane_api.py
   tests/test_control_plane_registry.py -q` — no regressions.
3. `python scripts/maintenance/check_governance_invariants.py --all` — compare against
   the baseline red count captured before changes.
4. Browser: restart `control-plane`, open Backtests, pick XAUUSD run
   `run_20260916_101942_XAUUSD` → KPIs must match its summary (3 trades, −1.6923R,
   WR 33.3%, PF 0.2659, max DD 2.3052R); heatmap shows only 2024-11 / 2025-02.
   Launch a 2-month XAUUSD slice → job finishes → new run auto-selected.
5. SESSION LOG entry in `assistant_project.md` (commit hook requires it for `src/**`).

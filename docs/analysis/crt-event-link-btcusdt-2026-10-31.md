# CRT decision events linked to TP2-only multi_tp_walk — 2026-10-31

Point-in-time study. User: "change to BTCUSDT… if you can't link in 1 month you can't in the whole
corpus… it's about linking our CRT setup with multi_tp_walk… bring equations, fix, implement."

- Module: `src/research/state_entry/event_link.py` (+ `tests/research/test_crt_event_link.py`, 7 pass).
- Runner: `userinvestigation/crt_link/run_link.py`; window builder `userinvestigation/crt_link/make_window.py`.
- Results: `userinvestigation/crt_link/results_20261031/` (report.json + linked_events.csv per window).
- Logs: `logs/archive/crt_event_link_20261031.zip` (verified, originals removed).

## 1. Equations (all read from the engine; none re-derived)

| Symbol | Definition | Source |
|---|---|---|
| d | +1 LONG / −1 SHORT | `EngineState.direction` |
| E | close of the event bar | candidate entry; EXECUTION row = the engine's approval-bar entry |
| SL | stop `build_trade` would place on that bar | `ExecutionEngine.stop_price` (sl_anchor=displacement: disp low − 0.2·ATR / disp high + 0.2·ATR) |
| r | \|E − SL\| | |
| TP2 | E + d · tp2_atr_multiplier · r | `CRTConfig.tp2_atr_multiplier` (2.0, fixed_r) |
| walk | `multi_tp_walk(…, partial_fraction=0, trail_fraction=None)` | TP2 final, TP1 not an event, SL-first on same-bar ties |

Capture: `event_link.capture_transitions` wraps `StateMachine._transition` and
`CRTEngine.process_candle` for the run only (originals called, state only read, restored after).
At SWEEP `stop_price` returns None (no displacement candle): those rows are kept as
`NO_ENGINE_STOP` and not walked — no stop formula is invented (this replaces the sweep-wick
proposal, which would have been a second copy of an engine formula).

## 2. Alignment gaps found and fixed

1. **Zero trades in a month** (BTCUSDT Sep: 133 sweeps → 0 retests) → link at every decision event.
2. **`state_entry_walk` copies the stop formula** (`research/state_entry/walk.py:106-109`) → the new
   link calls `stop_price`.
3. **`state_entry_walk` walks a pre-TP2-final trade** (reads `execution_planner.partial_tp_fraction=0.5`
   + trail 0.5 although `partial_tp_breakeven_enabled=false`) → the link walks TP2 only.
4. **Close-only primary arm** → the link walks real high/low, SL-first.
5. **XAUUSD-bound contract** → instrument is a parameter.
   `state_entry_walk` itself was NOT edited: it backs the sealed MC-STATEENTRY-XAUUSD-M15-V1 result,
   and changing it would silently change that recorded measurement. It stays as the record of the old
   trade object; the new link is the current one.
6. **Ledger `pnl_rr_raw` mixes bases** — raw price move ÷ fill-based risk (`risk_denominator_id
   entry_fill_to_sl__v1`), so a clean stop-out books −0.9249 not −1. The parity check re-expresses the
   same raw move on raw risk (−0.99987 vs walk −1.000; pip rounding). Ledger NOT changed (reported).
7. **BTCUSDT has no `instrument_specs`** → active config cannot run it (measured cost basis needs
   `round_trip_cost`). Run under `v2_htfcrt_btcusd_shadow_2026_10` (simulated cost, net check off) via
   `config_scope.registry_version`; ACTIVE_VERSION untouched. Gross R only.

Window: `data/binance/W2026-08-26_to_2026-09-30/BTCUSDT_M15.csv`, a verbatim slice of the reviewed
parent `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` with a sha-bound `.parent.json` (clock
inherited, clock_registry §13). Walks run on the parent, so trades can finish after the window end.

## 3. Parity (gold window `data/mt5/W2024-11-22_to_2025-01-24/XAUUSD_M15.csv`, one real trade)

CRT-0001 SHORT: EXECUTION row entry 2625.25 / SL 2627.4063 / TP2 2620.9374 = TRADE_OPENED levels;
walk −1.000R SL in 5 bars, exit 17:15 = engine close event 17:15; ledger −0.99987R on raw risk.
**match = true.** The RETEST row one bar earlier (close 2625.72) walked +2R in 2 bars: the
confirmation delay moved entry and TP2 and turned this setup from a win into a loss (one case).

## 4. Linked outcomes (gross R, in-sample, diagnostic only — 2R break-even = 33.3% TP2 hits)

| Window | Step | Events | Walked | TP2 | Stop | Timeout | Mean R |
|---|---|---|---|---|---|---|---|
| BTCUSDT Sep 2026 | SWEEP | 116 | 0 (no engine stop) | | | | |
| | DISPLACEMENT | 40 | 40 | 11 | 29 | 0 | −0.175 |
| | EXPANSION | 13 | 13 | 4 | 9 | 0 | −0.077 |
| Gold Nov 2024–Jan 2025 | SWEEP | 148 | 0 | | | | |
| | DISPLACEMENT | 39 | 39 | 14 | 24 | 1 | +0.117 |
| | EXPANSION | 18 | 18 | 6 | 11 | 1 | +0.073 |
| | RETEST | 1 | 1 | 1 | 0 | 0 | +2.0 |
| | EXECUTION | 1 | 1 | 0 | 1 | 0 | −1.0 |

Counts are tiny and overlapping (several events per setup); nothing here is an edge claim.

## 5. Six months of BTCUSDT (user: "Scale to 6 months")

Monthly windows Apr–Sep 2026 (`data/binance/W2026-03-26_to_2026-04-30` … `W2026-08-26_to_2026-09-30`,
each 500 warmup bars + one evaluated month, `.parent.json` to the reviewed parent). Each window starts
the engine fresh, so a setup in progress at a month boundary is not carried over.
Results: `userinvestigation/crt_link/results_20261031/btcusdt_6m/` (+ `aggregate.py`).
Logs: `logs/archive/crt_event_link_6m_20261031.zip`.

**Alignment fix 8 — structural exits.** The six-month run had one real trade (Aug 5, SHORT). The
barrier walk said −1.00R at 15:00; the engine closed it `STOPPED_STRUCTURAL` at 14:45 for −0.295R.
The barrier walk cannot see the engine's structural/TTL exits, so each row is now also walked through
the engine's own position service (`multi_tp_walk(..., crt_policy=CRTExitPolicy(engine, ...))`, the
F-125 path; entry ATR and displacement open from the snapshot). `crt_policy` requires the kernel's
canonical `trail_fraction` default; with `tp1_partial` off the engine never trails. Parity after the fix:

| Trade | Engine walk | Ledger (raw risk) | Exit | Match |
|---|---|---|---|---|
| BTC 2026-08-05 SHORT | −0.2948R | −0.2950R | STOPPED_STRUCTURAL 14:45 both | yes |
| Gold 2024-12-31 SHORT | −1.000R | −0.9999R | STOPPED 17:15 both | yes |

Pooled six months, engine walk (gross R; events overlap within a setup, SE for scale only):

| Step | Linked | TP2 rate | Engine mean R | SE | Engine exits |
|---|---|---|---|---|---|
| SWEEP | 602 | — | not walked (no engine stop) | | |
| DISPLACEMENT | 157 | 32.5% | −0.007 | 0.112 | TP2 51 · stop 85 · structural 21 |
| EXPANSION | 64 | 35.9% | +0.089 | 0.180 | TP2 23 · stop 36 · structural 5 |
| RETEST | 4 | 2/4 | +0.671 | 0.780 | |
| EXECUTION | 1 | 0/1 | −0.295 | — | the one real trade |

By month, DISPLACEMENT engine mean R: Apr +0.26, May +0.35, Jun −0.34, Jul +0.21, Aug −0.24, Sep −0.16.
Long vs short DISPLACEMENT: +0.149 vs −0.169 (SE ≈ 0.16 each) — not separated, and no drift control
was run. No step is distinguishable from zero; this is a description of six months, not an edge.

## 6. Narrowing by structural FM ids (user: "Use structural FM narrow")

Script `userinvestigation/crt_link/structural_narrow.py`; output
`userinvestigation/crt_link/results_20261031/btcusdt_6m/structural_narrow.json`. Rule fixed in the
script header before any outcome was read:
- population: linked DISPLACEMENT events with an engine-walk R (n=157);
- FM set: ontology knowledge_class **Structural** ids with a per-bar value — FM-091 sweep_detected,
  FM-090 liquidity_sweep, FM-057 break_of_structure, FM-045/046 swing high/low, FM-055 higher_high,
  FM-056 lower_low, FM-121 higher_low, FM-122 lower_high, FM-123 sideways, FM-054 trend_bias,
  FM-052 session (FM-051 hour left out) → 30 binary conditions, signed ones read against the trade;
- pick the ONE best train condition (Apr–Jun, n_train ≥ 15), test once on Jul–Sep; PASS needs test
  mean > 0 and test n ≥ 30.

| | n | mean R | TP2 rate |
|---|---|---|---|
| All DISPLACEMENT, Apr–Jun (train) | 63 | +0.111 | 36.5% |
| All DISPLACEMENT, Jul–Sep (test) | 94 | −0.086 | 29.8% |
| **Selected: session = ASIA (0)**, train | 20 | +0.526 | 50.0% |
| **Selected: session = ASIA (0)**, test | 24 | **−0.099** | 29.2% |

**Verdict: INSUFFICIENT** (test n 24 < 30), and the sign flipped. The four best train conditions
(ASIA +0.53, no BOS +0.39, no higher-high +0.34, sideways +0.31) are all negative on Jul–Sep
(−0.10, −0.10, −0.19, −0.36) — the train ranking carried no information forward. Gross R only.
Jul–Sep 2026 BTCUSDT is now spent for this population; do not re-select on it.

## 7. Side effect

Running `scripts/analysis/feature_math_lint.py` (NEW 0) rewrote the tracked
`docs/research-readiness/feature-math-lint-report.{json,md}` with today's counts; left as is.

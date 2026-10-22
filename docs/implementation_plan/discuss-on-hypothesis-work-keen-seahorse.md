# BTC cost calibration + stop/target fit, H4, entry features

## Context
The 32 hindsight BTC longs showed that a fixed 1-ATR stop / 2-ATR target / 16-bar M15 trade loses even on
"perfect" entries: most moves are ~1 ATR (too short for the target), the rest dip >1 ATR first (stop too
tight). The flat 12 bps cost is ~0.54R per M15 trade, i.e. half a stop, but that cost is a placeholder
because BTCUSD CFD costs were never measured. User decisions (2026-10-15): measure the cost, then run all
three studies (fit, H4, features) on Binance BTCUSDT 2020–2026 AND the MT5 BTCUSD pool, never mixed.

## Part A — measure BTCUSD CFD cost (reuse the XAUUSD F-082 tooling)
Existing: `src/research/mt5_cost_calibration.py` (read-only; spread by hour from ticks, commission and
STOP slippage from deal history, swap + contract size from `symbol_info`; every number carries a status,
never a silent 0) + CLI `scripts/research/xauusd_mt5_cost_calibration.py` (`--symbol`) +
`ComponentCostModel.from_manifest` in `src/research/costs.py` (fails closed unless spread, commission and
stop slippage are all MEASURED).

1. **Read-only run (me):** `xauusd_mt5_cost_calibration.py --symbol BTCUSD --out-dir results/research/btcusd_mt5_cost_calibration`.
   Measures spread and swap now and reads `trade_contract_size`, which settles the "1 lot = 1 BTC"
   assumption. Commission and stop slippage will be INSUFFICIENT_DATA (no BTCUSD fills on the account).
2. **Allow BTCUSD in the demo seeder (me, one line):** add `"BTCUSD"` to `SYMBOL_ALLOWLIST` in
   `scripts/research/xauusd_mt5_cost_seed_stops.py`; all safety layers unchanged (L1 demo re-check before
   every order, account-hash pin, lot ≤ 0.10, order cap, cleanup).
3. **Demo fills (you run it):** I will not place orders, even on demo. You run the seeder with
   `--symbol BTCUSD --confirm --account-hash <fp>` (I give the exact command), or place a few BTCUSD
   stop orders by hand in MT5.
4. **Re-read (me):** rerun the calibration with `--skip-ticks`. If all three components are MEASURED, build
   `ComponentCostModel.from_manifest(..., instrument="BTCUSD")`; note n of stop fills (gold had n=7).
   If not, studies report gross + spread-only cost and name the missing parts UNMEASURED.

## Part B — studies (pre-registered, two corpora run separately)
New package `src/research/btc_exit_fit/` + thin CLI `scripts/research/btc_exit_fit.py`, SITS-registered.
Corpora via `corpus_store.load`: Binance `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` (primary) and
the MT5 pool `data/research/btc_mt5_pool_20261014/BTCUSD_M15.csv` (sanity check only, frozen cells,
no selection). A declaration JSON (grid, split, pass bar, control) is written and hashed BEFORE any
result, like `tools/h4_long_holdout/`. Binance split: train 2020-01..2024-12, holdout 2025-01..2026-10.

- **B1 Fit (M15, every bar):** reuse `research.oracle.exit_sweep.sweep_cell` (same entries in every
  cell, passive same-direction control, block bootstrap by horizon). Grid: stop {0.5,1,1.5,2,3} ATR ×
  target {1,1.5,2,3} R × horizon {16,48,96} bars × long/short. Also the move-size distribution
  (MFE/MAE in ATR over each horizon) so the "what the market offers" picture is explicit. Report gross,
  cost-in-R, net, and vs passive.
- **B2 H4:** same grid on H4 candles built from M15 by `research.resample` on the corpus calendar; entry
  at the next M15 open after the H4 close; walked on M15 with `research.bar_pipeline.fixed_rr` rules
  (open-gap first, SL-first, no timeout, unresolved kept). Same control.
- **B3 Features:** fix the best geometry on TRAIN only (B1/B2), then compare canonical features at entry
  for winners vs losers (AUC + same sign in both train halves, `tools/xau_chart/zone_study.auc`
  method), BH-FDR over features; only the top few survivors get one holdout check. The 32 hindsight
  longs are shown as a descriptive overlay, never as evidence.

Out of scope: the other agent's files in `tools/btc_chart/` (month cards, H4 CSVs) are not touched.

## Verification
- Part A: calibration statuses printed per component; `test_component_cost_model.py` +
  `test_cost_model_parity.py` stay green; manifest committed to results with its sha.
- Part B: new `tests/research/test_btc_exit_fit.py` (synthetic fixtures: control identical across
  cells, H4 entry waits for completion, grid cell count, declaration written before results);
  `exit_sweep` reuse checked by reproducing one XAUUSD cell from F-087's recorded output.
- Governance floor `check_governance_invariants.py --all`: still the 7 pre-existing failures, none new.
- Results only become a finding (docs/current-findings.md) after you approve, per §6.2.

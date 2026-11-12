# S10 Trap forward-only pre-registration (second entry family)

Registered 2026-11-13, before any forward bar exists. Point-in-time record (not a living doc). Research authority only: a pass earns shadow measurement, never production weight (CLAUDE.md §6.5). No sealed `MC-*` contract exists for this (mt00/mt01 unrun); this is a pre-declaration, not an admissible measurement contract.

## Why

CRT on XAUUSD M15 supplies about 0.7 trades a month; the goal is at least 20 (G001) and FundedNext phases need several trading days. In-sample, CRT + S10 Trap gives about 37 trades a month at +0.048R net, with the whole gain on a post-hoc SHORT side (LONG −0.265R, SHORT +0.309R). Throughput is not the missing piece; edge is. This registers one honest test of S10 on bars it has not seen.

## Frozen before the test

| Item | Value |
|---|---|
| Strategy | `S10TrapStrategy` (`src/strategies/s10_trap_strategy.py`), signals BUY and SELL both |
| Parameters | active-config `strategy_engine.s10_trap` of `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`; canonical JSON (sorted keys, compact) sha256 `6602a3344916703111818402c6f61f88260a77b72ea41e01cd9412c2fa8ca607` |
| Replay script | `docs/analysis/s10-forward-replay-2026-11-13.script.txt`, sha256 `704fc6332860bab85bad40cb33f1d19bb1788d4cd30992d5be7b8ccd7cf7e9db`; run from the repo root as `python docs/analysis/s10-forward-replay-2026-11-13.script.txt <csv> <crt_trades.csv> <out.json> 2026-11-07T00:00:00` |
| Forward start | signals at or after 2026-11-07T00:00:00 UTC. The corpus used so far (`data/mt5/W2026-08-07_to_2026-11-07_IST/XAUUSD_M15.csv`, sha256 `69cc596f…`) ends 2026-11-06 21:45 UTC, so it holds **no** forward bar |
| Forward data | must be admitted through `corpus_store.load` with a declared clock; it is never mixed with, or substituted for, the Aug 7 to Nov 6 bars |
| Walk | `forward_walk`, `intrabar_fixed`, 96-bar horizon, stop = 1 ATR, target 2R, one position at a time |
| Cost | measured round trip: 0.35 USD/oz on a stop exit, 0.26 on a target exit; net R = gross R − cost / risk; USD = net R × $90 |
| Account | `configs/research/accounts/account_d_stellar_2step_6k.json` (ASSUMED account; Phase 1 target $480, 5 trading days, daily cap $270). Secondary read only |

## Declared decision rule (one evaluation, no peeking)

1. Evaluate **once**, when the forward set holds at least **100** closed S10 trades (one at a time). At about 36 a month that is roughly 3 months of data. No interim looks, no re-runs after seeing a result, no change to any frozen item.
2. Primary metric: mean net R over **all** S10 trades, both sides pooled. **PASS** only if the 95% bootstrap lower bound is above 0 **and** the mean is at least +0.20R (G001's `expectancy_r.min`). Otherwise **FAIL**.
3. Side results (LONG, SHORT) are reported but never used to select a side. A SHORT-only claim from this data is not permitted.
4. FAIL means S10 is closed as a second family on this evidence (no retune of its parameters). PASS means shadow measurement with a sealed contract next, not production.
5. Account D trial replay (`firm_rules.replay_trials`) is reported for context only and does not gate.

## What the test can and cannot see

- With a 35% win rate and 2R wins, the per-trade standard deviation is about 1.4R, so at n = 100 the 95% interval is roughly ±0.28R. It can only separate an edge of about +0.3R or more from zero. A real edge of +0.1R would most likely read FAIL; that limit is accepted in advance.
- Net R uses the $90 stop-budget scaling, not lot-floored sizing.
- Not tested here: lower timeframes, other instruments, or any other entry family.

## Not used as evidence (recorded so it cannot leak back)

- Aug 7 to Nov 6, 2026: S10 n = 121 signals, 108 one-at-a-time trades, +0.014R net; CRT + S10 +0.048R. In-sample.
- Smoke run only (script check, not a result): signals from Oct 15 to Nov 6, 24 trades, win rate 16.7%, −0.55R net. The recent weeks look far worse than the three-month average, which is itself a warning about stability.
- The 11-07 diagnostic already found the SELL lift post-hoc and September-only.

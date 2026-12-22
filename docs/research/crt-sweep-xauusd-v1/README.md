# E-CRT-SWEEP-XAUUSD-V1 — CRT setups taken only while the engine is in SWEEP

Preregistered 2026-12-22 at the owner's request. **PREREGISTERED / FORWARD UNRUN.** Research only; no production change.

**Hypothesis.** Textbook H4 CRT setups on XAUUSD (rules in `specification.json`, code in `crt_sweep_rule.py`) have positive
mean net R when taken only while TradeHlt's CRT engine is in SWEEP on the entry bar.

**Why.** On the full 2023-05..2026-11 file all 284 such setups average -0.03 R net, but the 97 taken while the engine was in SWEEP
average +0.41 R net (t 1.89), similar in both halves of the history (`development_result.json`). That split was found by looking
at this history, so it is a lead, not evidence. Only data after 2026-11-20 can test it.

**Forward test.** Trades from 2026-11-21. At 20 trades: stop if mean net R <= -0.20. At 40 trades (or 2027-12-31):
SUPPORTED only if a one-sided t-test of mean net R > 0 gives p <= 0.05 and the Account D firm_legal replay beats its zero-edge
twin. Fewer than 30 trades by 2027-12-31 = INSUFFICIENT. At about 27 qualifying trades a year, the decision is likely in 2028.

**How to update** (from the TradeHlt root, with the latest MT5 export covering 2023-05-01 to now):

    PYTHONPATH=src python docs/research/crt-sweep-xauusd-v1/engine_trace.py data/<dir>/XAUUSD_M15.csv out/bars.jsonl
    python docs/research/crt-sweep-xauusd-v1/crt_sweep_rule.py data/<dir>/XAUUSD_M15.csv out/bars.jsonl out/forward.json --from 2026-11-21

The engine must be the pinned commit and active version in `specification.json`; a different engine is a different experiment.
`freeze.json` holds the SHA-256 of every file here.

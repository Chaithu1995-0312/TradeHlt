# F-148 proofs — live-scan leads (Asia-range first break, PDL sweep-reclaim)

Owner 2026-11-29: "Analuse patterns in live charts" → "validate Leads" → bug audit → "Register F-148".

Read-only research scripts, run from the repo root with `venv/Scripts/python.exe docs/analysis/live_leads_f148_20261129/<script>.py`. Each `.log` is that script's stdout from the archived copy, re-run 2026-11-29 (results identical to the scratchpad runs).

- `live_scan.py` — descriptive scan of live XAUUSD bars after the holdout (entries ≥ 2026-11-21 UTC), fetched from MT5 (ICMarketsSC-Demo) and converted with `clock_contract.to_utc_series` (clock `mt5_icmarkets_xau`). Needs MT5 running; a later re-run sees more live bars. Archived copy differs from the scratch one in one line: the print of the last 4 W1 bars is removed, because 3 of them were holdout weeks (disclosed in the session log).
- `leads_test.py` — the one-shot pre-registered test (rules in `assistant_project.md`, SESSION LOG 2026-11-29 "PRE-REGISTRATION … validate the two live-scan leads"), corpus `data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv` (sha256 `af115c90…`), entries 2023-08-01..2023-10-31.
- `leads_audit.py` — bug audit of `leads_test.py`: clock offset, raw-vs-frame OHLC, market-day hand checks from the raw CSV, independent L1 recomputation, L2 re-find, sign-flip null. Archived copy reads `leads_test.py` next to itself (the scratch copy used the scratchpad path).
- The holdout 2026-08-21..2026-11-20 is not used by any computation; the corpus file is read whole into memory.

## sha256
- `live_scan.py` · sha256 `c79e181e9ceed03fc875d20d2f66a622a3d5d2e42009c962819c52daa235530f`
- `live_scan.log` · sha256 `1f7d45cbf695bc0c6ea51403d1f17a4c10c65e5576478ef4a3107703e82f1b4a`
- `leads_test.py` · sha256 `efd5a7115323e97daa94322f75921bba23a90e69e6a8500f3d1d949ce90c9134`
- `leads_test.log` · sha256 `40d7dd6890b0f7a796900008146180b03fc674f51a80ff7b7921498b7291b447`
- `leads_audit.py` · sha256 `ae42c77d6575208f5175fd340e9f3981e75509fb12ef47fd7ccaaa1b5e9e6d1a`
- `leads_audit.log` · sha256 `828067e80121fb6a0e6cf05674b8ce9a66b4bcdef543c08abc4392905153cae1`

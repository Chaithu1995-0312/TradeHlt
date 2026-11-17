# Retired walk copies (2026-11-18)

Pre-edit copies (byte-identical to git HEAD at the time) of three files that each carried
their own bar-by-bar stop/target loop. Their walks now call the one walk authority,
`src/research/measurement/forward_walk.py` (`walk_prices`, `level_touches`). The live files
keep their names, inputs and outputs. Hashes: `MANIFEST.csv`.

| Copy here | Live file | What moved |
|---|---|---|
| `src/replay/timing_reconstructor.py` | same path | `simulate_with_timing` trailing walk -> `walk_prices(exit_model="trailing")`; `time_to_*` -> `level_touches` up to the exit bar, the losing-stop same-bar rule kept |
| `scripts/research/opportunity_scanner.py` | same path | `_simulate` trailing walk -> `walk_prices(exit_model="trailing")` |
| `scripts/research/zone_x_o4_gap_study.py` | same path | stop/target loop in `first_passage_stop_events` -> `walk_prices` with `AdverseFill(model_gaps=True)` |

Parity, new vs these copies, XAUUSD M15 2024-05-22..2026-05-21 (47,275 bars): 94,428
`simulate_with_timing` trades, 94,428 `_simulate` trades and 39,445 ZONE-X stop events, 0
differences. Kept for replay; do not import.

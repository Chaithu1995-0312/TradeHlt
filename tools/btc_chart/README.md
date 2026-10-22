# BTCUSD bar-features chart

The BTCUSD twin of `tools/xau_chart` (XAUUSD page <https://claude.ai/artifact/Vjb2nDRmoebsxfswGwen7W>).
Published page: <https://claude.ai/artifact/ATxQE1xJHTHNG7hYT1D9TT>.

Same sections as the gold page: M5…D1 chart, the canonical features per bar, D1_AMD state shading, SMC zone
boxes, hindsight oracle trades, the profitable-zone study, the forward decile test and the "right now"
read. Observation tooling only. It has no production authority and makes no economic claim.

## Rebuild (repo root, `venv` interpreter)

```bash
venv/Scripts/python.exe tools/btc_chart/build_btc.py --days 10
venv/Scripts/python.exe tools/btc_chart/render_btc.py
```

Then publish `btc_bar_features.html` to the same artifact URL.

## How it differs from the gold page

- Data comes from the MT5 BTCUSD pool on disk (`data/research/btc_mt5_pool_20261014`), loaded through the
  corpus SSOT. There is no live MT5 fetch, and timestamps are UTC.
- The chart window is the last `--days` of the pool. The "full" studies use the whole pool (about 60 days)
  where gold uses its 2-year file.
- **Cost is 0, so every R and $ figure is gross.** BTCUSD CFD costs are unmeasured, and the XAUUSD
  calibration is not reused.
- One lot is taken as 1 BTC. This is not verified from the terminal.
- AMD states come from `amd_btc.py`: the gold C2 rules, with the Asia pool set to the live config's
  ASIA session (00:00–09:00 UTC) instead of gold's 06:00.
- The other helpers (`smc_zone_prices`, `zone_study`) and the page template come from
  `tools/xau_chart`, unchanged. `render_btc.py` swaps the gold wording and stops if a phrase it expects is
  missing from the template.

## One-month cards page (separate from the chart above)

```bash
venv/Scripts/python.exe tools/btc_chart/build_month.py
```

Writes `btc_month_summary.json`, `docs/artifacts/2026-10-15_cards-vs-btc-page.html`,
`btc_month_longs_every_bar.csv` (entry, TP, SL on every month bar that can finish 16 bars),
and `btc_month_longs_linked.csv` (each hindsight long joined to the every-bar TP and SL
on the same entry time). Spot OHLC is Binance BTCUSDT. The flat 12 bps ruler is used on
that page. The chart rebuild above stays on its own gross book.

## H4 long join

```bash
venv/Scripts/python.exe tools/btc_chart/join_h4.py
```

Same two long books on `data/binance/btcusdt_2020_2026/BTCUSDT_H4.csv` for
2026-09-08 00:00 through 2026-10-08 20:00 UTC. Writes
`btc_h4_longs_every_bar.csv`, `btc_h4_longs_linked.csv`, and
`docs/artifacts/2026-10-15_btc-h4-long-join.html`. The horizon is 16 H4 bars.

## Run selector (2026-10-19)

The renderer now updates both btc_bar_features.html and the root BTCUSD Bar Features.html.
The Run selector sits beside the heading and replaces the complete view on selection.
The existing MT5 BTCUSD M15 snapshot is labelled as a snapshot, without an invented engine run ID.
Completed migrated H4 studies under results/research/mode_c_btcusdt_h4_*/result.json supply
actual source/replay run IDs after manifest, corpus and artifact-seal validation.
Those views show their own recorded candles, feature inputs, state transitions and execution
decisions; snapshot hindsight overlays are not carried into engine runs. The heading changes
to BTCUSDT for those Binance runs. Payloads are embedded, so local-file JSON fetch is unnecessary.
Selection persists locally and can be linked with #run=<encoded-run-id>.
No backtest is performed by this renderer. H4 overlays call the existing AMD/SMC observation helpers, with recorded-profile and candle/feature checks described below.

## H4 run overlays (2026-10-19)

Both recorded H4 views include D1 AMD shading, six SMC zone toggles, All, and an active-at-selected-bar/history filter. AMD calls the existing BTC C2 helper on complete Binance M15 candles (20 prior UTC days); H4 shading is the M15 state observed at the H4 close, never the state known at its open. Canonical calendar resampling verifies all evaluation H4 OHLC against those M15 children, including a complete final bucket emitted by the existing canonical reducer. The source M15 hash and observation timing are embedded in provenance.

Zones use the exact bounded H4 source and SHA-checked saved source profile. OB/FVG/breaker/mitigation use the existing helper's canonical SMC producers; rejection blocks use features.smc.rejection (FM-124..127) instead of the older helper's local wick calculation. Every displayed zone is checked against the run's stored canonical presence/distance features before publishing. D1 AMD remains an observation overlay, distinct from engine setup states. All layers become available at candle close and never modify engine evidence or trade decisions. Root and generated HTML remain identical; the original MT5 snapshot is preserved.

## Numbered trade price guides (2026-10-19)

Recorded H4 views draw dotted Entry (blue), SL (red), TP1 and TP2 (green) from TRADE_OPENED event values, numbered T1, T2, etc. Rejected candidates have a separate stable R1, R2 sequence and show only their recorded entry/computed SL; no TP is inferred. The rejection table and event marker use the same R number. Trades and rejected candidates have independent show/hide controls; Focus selects a number and zooms around its decision bar. Short guide length is for label readability, not trade duration. Nearby labels are separated vertically without moving the dotted price levels. The current study contains R1 and zero executed trades. Future trade TP drawing is exercised with an explicitly synthetic test fixture only; generated run evidence is unchanged.

The price-guide view now also traces formation from the recorded typed handover: numbered Range, Sweep, Displacement, Expansion, Retest and decision candles, dotted range boundaries, and a brown structural-anchor-to-SL link. The detail table shows exact recorded stage times/prices and the decision-bar live engine ATR from the construction trace (not relative feature ATR). Focus includes the earliest formation candle; a sole trade/candidate is focused automatically. The formation layer has its own switch. Missing handovers are labelled unavailable instead of reconstructing undocumented stages. Dotted stage links represent setup relationships, not an interpolated market path.

## Latest confirmation-close run (2026-10-19)

The selector also discovers h4_confirmation_close_*/result.json. A verified source
from an empty-source-refused study is shown under its actual run ID; no replay
option is fabricated. Entry mode, stop-guard setting and replay status are shown
above the chart. Historical hash links retain their original run evidence.
Current latest: run_20261019_132120 (confirmation close, guard on, replay refused).


## AMD and hypothetical analysis (2026-10-19)

H4 views add S# setup paths from sealed engine transitions, including stop-guard
cancellations and expiries even when no trade opened. Stage markers use recorded
candle closes; the table gives each observation's close time, AMD and reset reason.
Sweep reference bounds come from recorded guard operands and start at the sweep;
a cancellation guard is read from its reset reason at cancellation, rounded by
the source to five decimals. Missing historical anchors are not reconstructed.

H# is a separate, explicitly hypothetical layer from the frozen historical
cpu_lifecycle_alignment_btcusdt_h4_20261019_v2/all_bar_reference.csv.
The renderer verifies CSV/report hashes, exact corpus, entry closes and the full
40-bar horizon. It reads entry, initial SL, TP1, TP2 and gross outcomes verbatim.
No new walk runs. The ending candle is obtained from saved duration; no exit
fill price or runner-stop path is invented. This older barrier reference does
not implement the aligned CRT structural-exit policy. Its 652 overlapping labels
are not actual trades or a portfolio; costs and net outcomes remain unknown.

Select S# to inspect a recorded path, or H# and Long/Short to inspect saved
counterfactual levels through the ending candle. Use selected candle picks the
current crosshair candle's saved label; the last 40 bars have none. Independent
switches hide S# and H# without changing actual T#/R# decisions. The AMD table
counts saved outcomes by observed entry-close AMD and direction, keeping unavailable
AMD separate. Future outcomes are analysis labels, never an AMD entry signal.
The original snapshot and historical run links remain unchanged.


The H4 hypothetical view now defaults to Accumulation + Long (163 saved labels).
An AMD selector restores other cohorts or all states. Matching entry arrows carry
stable H# numbers; only the selected label gets dotted price guides. The matching
cohort table lists all saved levels/outcomes and its H# buttons focus that label.
The hypothetical switch hides both entry arrows and dotted levels. These are
view filters, not a new strategy run or production setting.

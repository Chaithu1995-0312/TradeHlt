# Existing-code feature ranges around profitable zones

Measured on the admitted 2,300-row XAUUSD July6-Aug7 corpus. Outcomes are the original exposed July16-Aug7 BASE fixed1.5R labels; no new exits or altered targets were replayed. There are 222 labels, not 222 independent trades.

The existing H4 bullish prior-bar breakout is the larger positive LONG cohort here: 9 wins/4 losses among 13 settled candidates, plus 2 unresolved. H8 bullish sweep/reclaim has 3 wins from 3 candidates, too few for selection. These are research candidates, not a validated strategy or authority to deploy.

## All pinned candle intervals and coverage

| Interval | Observed closed bars | Full48 vectors | Original entry contexts with full48 |
|---|---:|---:|---:|
|M15|2300|2222|222/222|
|H1|574|496|222/222|
|H4|124|46|124/222|
|H8|49|0|0/222|
|D1|24|0|0/222|
|W1|4|0|0/222|
|MN1|1|0|0/222|

H1/H4 require complete M15 child timestamps; incomplete hour buckets are excluded. H8 reuses the prior research-only pairing of two adjacent complete H4 candles. Daily/weekly/monthly retain observed calendar buckets, with partial-leading/missing-market-hours warnings. Trailing unclosed parents are dropped. Monthly context does not exist until August 1; 156 label/context records are unavailable. Missing vectors are not filled with zero.

The pinned parent builder supports H1,H4,D1,W1,MN1. M15 is the source interval; H8 is the existing research extension. No M1/M5 data or registered M30/H2/H12 aggregation was fabricated. This study does not claim outcomes for entries native to the other intervals.

## Existing strategy arms, unchanged

| Frame | Direction | Existing arm | Wins / settled | Unresolved | Mean saved netR |
|---|---|---|---:|---:|---:|
|H4|LONG|BREAKOUT|9/13|2|0.707|
|H4|LONG|SWEEP_RECLAIM|7/14|0|0.226|
|H4|SHORT|BREAKOUT|2/13|0|-0.609|
|H4|SHORT|SWEEP_RECLAIM|1/7|0|-0.635|
|H8|LONG|BREAKOUT|2/3|0|0.650|
|H8|LONG|SWEEP_RECLAIM|3/3|0|1.486|
|H8|SHORT|BREAKOUT|1/4|0|-0.369|
|H8|SHORT|SWEEP_RECLAIM|0/0|0|—|

The prior-bar definitions already exist in the recorded [method](evidence/htf-range-discovery-2026-10-14/method.txt): LONG breakout requires an adjacent preceding parent, close above its high and close above open; SHORT uses close below its low and below open. Sweep/reclaim calls the existing swept_low/swept_high predicates against that preceding parent and requires a candle in the intended direction. These are not the S3 swing-breakout or S10 swing-trap identities.

The existing LONG trade linkage is next available M15 opening quote, modeled Ask entry plus entry slippage, signal-candle low minus0.2 higher-frame ATR14 stop, and the existing1.5 ordinary-netR target. SHORT uses Bid entry, Ask-side stop above signal high plus the same ATR buffer. Entry/stop/target and account models are unchanged. The declared3R/5R grid remains NOT_RUN.

Candidate records overlap. The two unresolved H4 breakout entries block a complete-cohort superiority claim. A LONG-only sequential book has not been rerun; filtering saved fills would miss the changed occupancy of later signals.

## Winning and losing feature ranges

Every measured feature has count,min,q10,q25,median,q75,q90,max and winner/loser overlap in [feature-ranges.json](evidence/all-frame-feature-decode-2026-10-14/feature-ranges.json). Each row names both the original signal frame and the entry-time context frame. Partial H4-vector coverage must not be mistaken for all H4 signals.

For the complete original higher-frame geometry population, these are descriptive medians:

| Signal group | Outcome | n | Body/range | Lower wick/range | Upper wick/range | ATR14 USD/oz |
|---|---|---:|---:|---:|---:|---:|
|H4 LONG|WIN|33|0.370|0.243|0.299|33.279|
|H4 LONG|LOSS|46|0.462|0.257|0.316|33.196|
|H4 SHORT|WIN|26|0.412|0.272|0.288|32.899|
|H4 SHORT|LOSS|54|0.455|0.237|0.300|33.740|
|H8 LONG|WIN|15|0.337|0.216|0.418|56.971|
|H8 LONG|LOSS|14|0.395|0.102|0.324|51.027|
|H8 SHORT|WIN|4|0.293|0.077|0.502|50.426|
|H8 SHORT|LOSS|25|0.360|0.205|0.349|53.626|

The new full48 extraction adds useful context without inventing a cutoff. At the H8 LONG entries, the last closed H1 winner/loser medians were RSI55.249/40.243, retest depth0.403/0.063, and bars since sweep3/8.5; median trend bias was+1/-1. Winner H8 lower-wick ratios ranged broadly: q10=.0249,median=.2162,q90=.4538; loser q10=.0079,median=.1016,q90=.3781. The overlap prevents treating the winner median as an entry threshold. No conjunction or threshold was optimized.

## Decode the code, including its gaps

All 10 strategy modules were called chronologically with unchanged production parameters and native canonical-only dictionaries. Signals are context coincidences with original labels; native strategy SL/TP differ and were not replayed. [strategy-decode.json](evidence/all-frame-feature-decode-2026-10-14/strategy-decode.json) records parameters, every detected feature read/default, missing canonical inputs, output counts and errors. [strategy-matches.json](evidence/all-frame-feature-decode-2026-10-14/strategy-matches.json) publishes all 288 cohort/match records, including zero counts.

| Module | M15 BUY | M15 SELL | M15 NO_TRADE | M15 errors |
|---|---:|---:|---:|---:|
|S1|0|0|2222|0|
|S2|0|0|2222|0|
|S3|0|0|2222|0|
|S4|548|549|0|1125|
|S5|0|0|2222|0|
|S6|143|123|1698|258|
|S7|0|0|2222|0|
|S8|489|499|257|977|
|S9|158|174|1552|338|
|S10|7|0|2205|10|

S3 converts numeric trend_bias to text and compares it with bullish/bearish/neutral; the canonical producer emits signed numbers. Its observed output was NO_TRADE on every measured row. S2 needs BB columns and flags absent from the canonical-only input. S1 also applies text trend tests; S7 additionally requires zone_strength, absent from the canonical-only input. Zero outputs here do not establish behavior under a different integrated input adapter.

S3/S10 read the close-relative atr slot and use it directly in price-level stop expressions. BaseStrategy rounds lots to nearest two decimals; observed validation errors include cash risk above its own cap. This is a different sizing path from the reviewed account A/B floor-to-step lifecycle. No error was silently repaired, no external model/zone output was invented, and these native outputs cannot be advertised as tested strategy profits.

## Lookback windows and schema versions

The pinned config uses ATR/RSI14, EMA9/21, MA20/50/200, trend mean10, z-score50, retest10, double-sweep5, range20, SMC100 and swing half-window2. A pivot uses a five-bar neighborhood with a two-bar confirmation delay. Full canonical warmup is 78 bars. Counts apply in each input interval; calendar gaps lengthen elapsed time. ATR14 represents nominal3.5h/14h/56h/112h on M15/H1/H4/H8 respectively. Retest10 represents2.5h/10h/40h/80h. Volatility ranking uses a causal200-bar maximum window with early min-period behavior, not an additional200-bar vector warmup.

The active pinned normalization remains atr_relative and session_timestamp_basis remains broker_local. Momentum/EMA-spread magnitudes therefore retain their legacy scaling, and session values are not presented as corrected UTC or profitability filters. Semantic grounding, FM mappings, formulas and absence conventions for all 48 slots are in [schema-decoder.json](evidence/all-frame-feature-decode-2026-10-14/schema-decoder.json). UNKNOWN/unmapped meaning remains unresolved.

The separate shared checkout declares schema9.0 with 79 slots and uncommitted source edits. Its [static inventory](evidence/all-frame-feature-decode-2026-10-14/shared-schema-inventory.json) decodes all 79 declarations and source hashes. The 31 added vector slots cover SMC presence, wick/pattern/rejection measurements, morning star and swing-sequence observations. They were not emitted/calculated as schema9.0 in this study; old-slot semantic parity is not established. Standalone wick geometry above comes from the pinned registry. This is the explicit gap before claiming whole-current-schema coverage.

## Validation and next decision

24 source pins and the corpus hash checked before and after calculation. All 1,554 context joins satisfy availability<=entry. Six independent-prefix reruns matched all 48 columns at declared tolerances. All10 modules and all seven intervals are recorded; missing macro vectors and native errors remain visible. The original RR freeze is unchanged.

The codebase-backed research candidate to investigate first is the existing H4 LONG prior-bar breakout, with H8 LONG sweep/reclaim retained as a small-sample secondary candidate. No SHORT arm here justifies forced alternating SHORT/LONG trades. Before a strategy selection, resolve the current-schema/input-unit gaps and execute the separately frozen oracle validation/grid; fresh forward validation remains unrun.

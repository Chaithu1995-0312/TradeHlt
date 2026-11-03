# Current BTCUSDT H4 strategies and saved winning stretches

Window 2024-10-09 00:00:00 to 2026-10-09 00:00:00 exclusive; 4380 H4 evaluation bars; 47 original hindsight-zone entry bars. Current account B; no contract or sizing substitution.

| Strategy | Status | Sizing attempts / rejected | Signals | Full-period win rate | Zone trades | Zone win rate | Errors |
|---|---|---:|---:|---:|---:|---:|---:|
| S1 S01CRTWrapper | SIZING_BLOCKED | 255 / 255 | 0 | N/A | 0 | N/A | 0 |
| S2 S02MeanReversion | SIZING_BLOCKED | 1 / 1 | 0 | N/A | 0 | N/A | 0 |
| S3 S03Breakout | SIZING_BLOCKED | 460 / 460 | 0 | N/A | 0 | N/A | 0 |
| S4 S04StatArb | SIZING_BLOCKED | 36 / 36 | 0 | N/A | 0 | N/A | 0 |
| S5 S05Grid | SIZING_BLOCKED | 739 / 739 | 0 | N/A | 0 | N/A | 0 |
| S6 S06Scalping | MISSING_SPREAD | 0 / 0 | 0 | N/A | 0 | N/A | 0 |
| S7 S07NewsSentiment | MISSING_SPREAD | 0 / 0 | 0 | N/A | 0 | N/A | 0 |
| S8 S08MLEnsemble | SIZING_BLOCKED | 2704 / 2704 | 0 | N/A | 0 | N/A | 0 |
| S9 S09PatternRecog | SIZING_BLOCKED | 1129 / 1129 | 0 | N/A | 0 | N/A | 0 |
| S10 S10TrapStrategy | SIZING_BLOCKED | 75 / 75 | 0 | N/A | 0 | N/A | 0 |
| S11 S11ZoneRetest | SIZING_BLOCKED | 650 / 650 | 0 | N/A | 0 | N/A | 0 |
| S12 S12LiquidityMagnet | SIZING_BLOCKED | 1318 / 1318 | 0 | N/A | 0 | N/A | 0 |
| S13 S13RejectionBlock | SIZING_BLOCKED | 72 / 72 | 0 | N/A | 0 | N/A | 0 |
| S14 S14SchemaPatterns | SIZING_BLOCKED | 291 / 291 | 0 | N/A | 0 | N/A | 0 |
| S15 S15StructureMomentum | SIZING_BLOCKED | 579 / 579 | 0 | N/A | 0 | N/A | 0 |
| S16 S16StructuralTarget | SIZING_BLOCKED | 59 / 59 | 0 | N/A | 0 | N/A | 0 |
| S17 S17ActiveRange | SIZING_BLOCKED | 29 / 29 | 0 | N/A | 0 | N/A | 0 |

## Limits
- Actual current account B restrictions, including the existing FX pip fallback for missing BTCUSDT specification; no sizing override.
- All enabled strategies advance once per H4 bar; warm-up precedes evaluation. Current feature config, not the historical research profile.
- Original ten winning-stretch intervals (47 entry bars) are hindsight labels; in-zone win rates are descriptive only.
- Missing historical bid/ask/news/full CRT transition traces are not fabricated; individual refusals and exceptions are retained.
- Strategy-native SL/target, full exit, stop-first, 40 bars; gross outcomes only, no BTC fee/tax/account-equity claim.
- No-signal strategies have N/A win rates, never 0%. No parameter search or production changes.

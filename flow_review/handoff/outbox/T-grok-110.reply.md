I'll read the handoff and follow it exactly, using only file reads and search. No edits and no commands.The packet file has seven reviews. I'll check the reply format and the feature vocabulary those strategies read, still only by reading and search.The packet excerpts and the current strategy files disagree. I'll read the live functions and the feature keys they consume.Reply file not written. This session cannot edit files or run code. Findings are from the packet text and from file reads. The packet excerpts for S04, S07, S09, and S10 are older than the files; the tables cite the files. Anything that needed a run is marked unverified.

## PACKET A-0310

no findings

Need to see:
- The packet paste still divides `ema_fast - ema_slow` by the close-relative `atr`, still applies `trend_filter` on the string `trend_bias`, and still defaults `rsi_14` with `.get`. The file divides by `atr_px` (`src/strategies/s04_stat_arb.py:101-110`), drops that filter, and reads `rsi_14` through `_x` (`:119`). `rsi_14` is the canonical vector key (`configs/formulas/market_ontology.yaml:2967`). Stops use `_atr_price`.
- The trailing comment on `:101` still says the z-score keeps the relative `atr`. The division on `:110` uses the price-unit ATR. Behaviour follows `:107-110` and the module docstring. Left off the table.
- Active config is `v2_htfcrt_2026_08` (`configs/production/ACTIVE_VERSION`). `spread_atr_entry` is `1.5` (`v2_htfcrt_2026_08.json`, S04 block). No command was run.

## PACKET A-0313

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/s07_news_sentiment.py:183 | When `trend_strength_z > 0`, `score = min(zone_prox * trend_strength_z, 1.0)`. Otherwise `score = zone_prox`. `trend_strength_z` is the FM-064 rolling z-score (`market_ontology.yaml:3251-3298`), so a negative value is a weak or reversing slope. The orchestrator averages this score into the consensus score (`strategy_orchestrator.py:352-379`). | A negative slope z should not outrank a small positive slope z. The score should stay in `[0, 1]` and rise with trend strength. | `zone_prox=0.8`, `trend_strength_z=-1` gives score `0.8`. `trend_strength_z=0.5` gives score `0.4`. | Med | 92 | Use `min(zone_prox * max(trend_strength_z, 0.0), 1.0)`, or another clamp that treats `z <= 0` as no trend confirmation. |
| 2 | src/strategies/s07_news_sentiment.py:132 and :153-154 | `bos = self._bos(features) != 0`, then any non-zero value adds `bos_step` (`0.10` on the active config). FM-057 `break_of_structure` is `+1 / -1 / 0` (`market_ontology.yaml:3993`). A bearish break adds the same confidence as a bullish break. | The bonus should require the break sign to match the signal: `+1` for BUY, `-1` for SELL. | BUY with `break_of_structure=-1`. Confidence gains `0.10`. | Low | 86 | Add the step only when `self._bos(features)` equals `1` for BUY or `-1` for SELL. |

Need to see:
- The packet paste still reads string `trend_bias`, `zone_strength`, and `break_of_structure` as a boolean via `.get`. The file uses `_trend`, `zone_proximity` (FM-145), and `_bos`. Stops use `_atr_price` (`:163`). `volatility_ratio` is the bar range over price ATR (`feature_pipeline.py:1009-1013`) against `news_volatility_ratio=2.0`. That scale matches.
- A missing `spread_pct` returns NO_TRADE (`:110-112`). The canonical vector does not emit that name. The file states an unknown quote is a no-trade. Left off the table.
- Active S07 `base_confidence` and `min_confidence` are both `0.55` (`v2_htfcrt_2026_08.json:1518-1525`), so the BOS bonus changes confidence and does not create the trade by itself. Numeric score comparison was not executed.

## PACKET A-0314

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/s08_ml_ensemble.py:217-224 | `macd_hist` is `macd_hist_z` (FM-053, a rolling z-score, `market_ontology.yaml:3211-3217`). The score is `abs(tanh(macd_hist_z / (atr * macd_atr_scale)))`. `atr` is the close-relative slot (`feature_pipeline.py:992-996`). Active `macd_atr_scale` is `0.1` and `macd_weight` is `0.2` (`v2_htfcrt_2026_08.json:1538-1549`). The divisor is about `0.001` times price, so any ordinary z-score saturates `tanh` at 1. The comment on `:223` describes a raw histogram that is small relative to ATR. | A z-score should be scaled as a z-score. `macd_weight` should not be a constant `0.2` on every bar with a non-trivial histogram z. | `atr=0.002`, `macd_hist_z=0.05`, `macd_atr_scale=0.1`, `macd_weight=1`, other weights `0`. Score is `tanh(250) = 1`. A z-score scale is about `tanh(0.05) ≈ 0.05`. With the live weights that pinned `0.2` lifts a `0.30` remainder from `0.30` to `0.50`, across `min_score=0.45`. | High | 90 | Score `min(abs(macd_hist_z) / k, 1)` or `abs(tanh(macd_hist_z))`. To keep the raw-histogram formula, read `macd_hist_raw` and divide by `_atr_price`. |

Need to see:
- Stops use `atr_px` (`:123`, `:166-171`). RSI, momentum, volume, and trend weights were read; they sum to `1.0` with the MACD weight. The RSI vote (`rsi < rsi_vote_buy` counts as BUY) is the rule written in the module docstring. Left off the table.
- `bitnet_score` receives the canonical relative `atr` (`:133-140`). `apply_crt_serve_aliases` copies `atr_abs` only when `atr` is absent (`src/bitnet/encoders.py:165-166`). The 6-input training scale inside the model artifact was not opened. Unverified.
- The `except Exception` path is the module's stated fail-open. Left off the table. The saturation value was not executed; it follows from `tanh`.

High test (fails on the current scorer because the result is about `1.0`):

```python
def test_s8_macd_zscore_does_not_saturate_against_relative_atr():
    from strategies.s08_ml_ensemble import S08MLEnsemble

    cfg = {
        "min_score": 0.45, "sl_atr_mult": 1.5, "tp_rr_ratio": 2.0,
        "min_confidence": 0.58, "bitnet_weight": 0.4, "feature_weight": 0.6,
        "rsi_weight": 0.0, "momentum_weight": 0.0, "macd_weight": 1.0,
        "volume_weight": 0.0, "trend_weight": 0.0, "conf_base": 0.5,
        "conf_scale": 0.5, "volume_score_scale": 2.0, "macd_atr_scale": 0.1,
        "rsi_vote_buy": 45.0, "rsi_vote_sell": 55.0,
    }
    strategy = S08MLEnsemble("XAUUSD", "M15", config=cfg)
    features = {
        "rsi_14": 50.0, "momentum_score": 0.0, "macd_hist_z": 0.05,
        "volume_ratio": 1.0, "trend_strength_z": 0.0,
    }
    score = strategy._feature_score(features, 0.002, cfg)
    assert score < 0.5
```

## PACKET A-0315

no findings

Need to see:
- The packet paste still keeps a 3-candle buffer and re-detects engulfing, marubozu, hammer, and shooting star from raw OHLC, and it defaults `pattern_score`. Those functions are absent from `src/strategies/s09_pattern_recog.py`. The file scores canonical flags through `pattern_evidence_score` (`:102-112`). `LONG_ARM` / `SHORT_ARM` are reversal patterns (`src/features/confirmation_state.py:17-18`), and the result intent is `REVERSAL`. Stops use `_atr_price` (`:136`).
- The class docstring still describes the deleted buffer (`:66-68`). The module docstring matches `compute`. Left off the table.
- Active pattern weights are in `[0, 1]` (`v2_htfcrt_2026_08.json:1316-1326`). No command was run.

## PACKET A-0316

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/s10_trap_strategy.py:177-185 | The comment says the stop is placed beyond the sweep spike. The stop is `close ± atr_px * sl_atr_mult`. Active `sl_atr_mult` is `1.0` (`v2_htfcrt_2026_08.json:1382`). The candle high and the swing price are not inputs to the stop. | A bull-trap stop should sit beyond the spike that took the level. A bear-trap stop should sit beyond the swept low. | SELL, `close=100`, spike high `112`, `atr_px=2`. Stop is `102`, inside the spike. | Med | 85 | For SELL use `max(high, swing_high) + buffer`. For BUY use `min(low, swing_low) - buffer`. |
| 2 | src/strategies/s10_trap_strategy.py:118 and :160-161 | `liquidity_sweep` is the signed FM-058 slot (`+1` buy-side, `-1` sell-side, `market_ontology.yaml:4033-4046`). `bool(liquidity_sweep)` is true for both signs. Active `base_confidence=0.55`, `liquidity_sweep_step=0.15`, `min_confidence=0.6` (`v2_htfcrt_2026_08.json:1384-1387`). The opposite-side sweep alone clears the gate. Active `sweep_semantics` is `e01_lifecycle` (`:1129`). | The bonus should require the sweep sign that matches the trap: `+1` for a bull-trap SELL, `-1` for a bear-trap BUY. | `sweep_detected=1`, `higher_high=1`, `close=100`, `last_swing_high_price=110`, `liquidity_sweep=-1`, `disp_strength=0.2`, `double_sweep=0`, `volume_ratio=1`, `body_ratio=0.6`, `candles_since_sweep=0`. Confidence is `0.70` and the result is SELL. A same-sign rule leaves confidence at `0.55` and returns NO_TRADE. | Med | 80 | Add `liquidity_sweep_step` only when the sign matches `signal`. |
| 3 | src/strategies/s10_trap_strategy.py:128-129 and :148-152 | `higher_high` is `high > previous last_swing_high_price` (`feature_pipeline.py:866-870`). The close test uses the current `last_swing_high_price`, which changes on the bar a new swing is published. | The close test should use the same reference the flag used, the previous published swing price. | Previous swing high `100`. This bar publishes `last_swing_high_price=130`, `high=101`, `close=102`. `higher_high` is true and `102 < 130`, so the function emits SELL while the close accepted above the pierced level. | Med | 80 | Compare `close` with the shifted reference, the same series `higher_high` and `lower_low` use. |

Need to see:
- The packet paste reads `swing_high` / `swing_low` with default `0`. Those names are the 0/1 pivot flags. The file reads `last_swing_high_price` and `last_swing_low_price` (`:125-129`) and returns NO_TRADE when they are absent. `body_ratio` is in `[0, 1]` and `reversal_body_ratio` is `0.5`. `disp_strength` is clipped to `[0, 3]` (FM-020); the score caps it at `1`. Stops use `_atr_price` for the distance unit. The placement finding is the spike reference, which is separate from that unit.
- When both `higher_high` and `lower_low` match, the `if / elif` keeps SELL. The module lists both patterns and does not define a tie. Left off the table.
- The three examples were not executed.

## PACKET A-0317

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/strategy_intent.py:111-113 | `is_valid` returns true when `ttl == 0`, for every `candles_elapsed`. The field comment says `ttl` is the number of candles before the hypothesis expires (`:84` and `:97`). | A `ttl` of `0` should be expired, or the sentinel should be documented as "does not expire" and kept off the numeric countdown. | `StrategyIntent(..., ttl=0)` then `is_valid(5)` is true. | Low | 64 | Treat `ttl <= 0` as expired, or document and test `0` as no expiry. |

Need to see:
- `is_violated` returns false when the field is missing, the value is not numeric, or `op` is outside the five operators (`:46-59`). The unknown-operator branch is commented as a closed set. The only builder rule uses field `close` (`intent_builder.py:127-134`). `close` is a canonical vector key (`market_ontology.yaml:505`). No caller of `check_invalidation` was found under `src/`. Left off the table.
- `evidence` runs the factory on every access (`:106-109`). The builder factory formats a captured list (`intent_builder.py:166-168`), so a second call returns the same lines. Left off the table.
- `to_dict` writes the fields it documents. This packet's three spec bullets cover stop distance, lot flooring, and producer vocabulary. Those paths are absent from these functions. `ttl` behaviour was not executed.

STATUS: DONE
checked: 2026-10-24

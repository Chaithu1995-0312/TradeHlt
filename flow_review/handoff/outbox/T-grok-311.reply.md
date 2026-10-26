reviewer: codex (read-only fallback while Grok balance was exhausted)

Review basis: file reading and search only. No files were changed; no tests or scripts were run. Runtime reproduction and test outcomes are **UNVERIFIED**. Examples below are derived from source.

## PACKET B-0220

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/forensics.py:190-192` | Labels every close-only TP / intrabar SL outcome pair as `same_bar_sl_tp_count`, without checking whether both levels were touched on the same bar. | Distinguish horizon-wide outcome reversals from actual same-bar SL/TP collisions. | Long entry 100, SL 99, TP 102: first future bar H=101, L=98, C=100; next H=103, L=100, C=102.5. Intrabar stops on the first bar; close-only takes profit on the second. The counter increments although neither bar touches both levels. | Med | 100 | Rename this statistic to describe outcome reversal, or collect explicit same-bar collision evidence. Preserve historical field compatibility explicitly. |
| 2 | `src/research/forensics.py:392` | Stamps `cfg.exit_model` into provenance even though the forensic collector explicitly measures its governing outcomes with `"intrabar_fixed"`. | Stamp the model that actually generated the governing measurements; identify the close-only counterfactual separately. | `cfg.exit_model="trailing"` with records returned by `collect_records()`. The report declares trailing exit geometry for fixed-stop measurements. | Med | 100 | Pass `"intrabar_fixed"` as measured exit geometry, or reject incompatible configuration before collection/reporting. |

**Need to see**

- None for these findings. Read `collect_records()`, `_classify()`, `ResearchConfig.sha256()`, `provenance_block()`, `truth_standard_block()`, and `forward_walk()`.
- `_classify()` already documents that its historical `same_bar_conflict` category is not a same-bar collision population; the separate report counter still carries the misleading meaning.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0221

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The reconstructed fields cover the values consumed by `goal_report_for_edge()`. The serialized pooled and per-instrument structures match `run_result_to_dict()`. Missing observation duration preserves the documented trades-per-month SKIP behavior.

**Need to see**

- None. Read `EdgeReport`, `run_result_to_dict()`, `goal_report_for_edge()`, its metric mapping, and `GoalValidator`.
- Executed attachment results remain **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0222

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/hypotheses/compression_box_straddle.py:87` | Rounds box edges to six decimals before placing them in `Signal.meta`. `forward_walk_oco()` uses those metadata values as actual trigger and fill prices. | Preserve executable box geometry at input precision; round only display telemetry. | A valid box high of `1.0000004` becomes `1.000000`. A future bar with high `1.0000002` and low above the box low triggers a long fill despite never reaching the actual box high. | Med | 100 | Store unrounded `box_high` and `box_low` for execution. Add separate rounded display fields if needed. |

**Need to see**

- None for this finding. Read `Signal` and `forward_walk_oco()` in `src/research/measurement/forward_walk.py:254`; the latter reads metadata edges directly for touch detection and entry pricing.
- Occurrence in recorded Program-9 datasets is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0223

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/hypotheses/compression_breakout.py:58-71` | Recomputes a rolling box on every call and checks only whether the immediately preceding bar is COMPRESSION. A breakout bar can itself remain COMPRESSION, permitting another entry on the next breakout. | Honor the stated FIRST-break restriction for a compression setup, with an explicit setup/reset definition. | Twenty bars H=101/L=99/C=100, then six H=100.15/L=99.85/C=100. Append A: H=100.6/L=99.9/C=100.5, then B: H=100.9/L=100.4/C=100.8. With defaults, A remains COMPRESSION under the encoder’s range/ATR threshold. Both A and B pass detection, although A already broke the compression range. | Med | 95 | Derive a stable compression setup and whether its first break has already occurred from past/current history; suppress subsequent entries until the declared reset condition. Preserve detector purity. |

**Need to see**

- An authoritative reset definition if “FIRST” is intended to permit successive breaks of newly rolled boxes. The module docstring does not define that exception.
- Read `CandleStateEncoder.encode()`, its compression threshold, `atr()`, and existing compression-breakout tests. Runtime reproduction of the example is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0224

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/hypotheses/expansion_breakout.py:37` | Requires `lookback + 2` bars, although the range calculation consumes `lookback` prior bars plus the current bar. | Evaluate once the required prior range and a computable ATR are available. | Default lookback 5 with six bars: five O=100/H=101/L=99/C=100 bars, then O=100/H=103/L=100/C=102.5. The last bar is bullish, closes above the prior range, has body ratio above 0.5, and ATR is positive; detection returns early. | Low | 99 | Require `lookback + 1` bars, retaining the ATR guard. Declare any additional warmup requirement explicitly if intentional. |

**Need to see**

- None for the arithmetic mismatch. Read `atr()`; it explicitly permits shorter available history rather than requiring a full ATR period.
- Runtime reproduction is **UNVERIFIED**.

**Pytest tests for High issues:** None; no High issues reported.

## PACKET B-0226

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---| 
| 1 | `src/research/hypotheses/market_shape_hypothesis.py:65` | Looks up a direction using only instrument and numeric index. The default source indexes a separately loaded full corpus, while the runner’s windowed corpus path assigns indices relative to the returned slice. | Ensure source indices identify the same bars as the detector’s input stream, or fail closed on incompatible corpus/index identity. | A windowed read starts at full-corpus position 1000. Its local index 100 represents full-corpus bar 1100, but the default source supplies the direction for full-corpus bar 100. That direction is attached to bar 1100’s timestamp and entry. | Med | 100 | Build the source from the runner’s exact corpus slice/index mapping, or use verified stable bar identity and reject mismatches. |
| 2 | `src/research/hypotheses/market_shape_hypothesis.py:69-71` | Replaces a nonpositive ATR with the arbitrary price distance `1.0`. The runner overwrites SL/TP multiples, but does not overwrite ATR. | Avoid inventing executable volatility geometry when ATR is unavailable or zero. | An injected source supplies a direction for a flat-price window with ATR zero. Detection emits a signal with ATR 1.0; configured multiples then produce fabricated stop/target distances. | Med | 100 | Return no signal or raise an explicit invalid-geometry error when ATR is nonpositive. |

**Need to see**

- None for these findings. Read `ShapeSignalSource`, `HypothesisRunner._load_candles()`, `run_instrument()`, and `corpus_store.py:430-435`, which enumerates sliced candles from zero.
- Observed impact on existing research artifacts is **UNVERIFIED**. Existing PIT tests were read, not executed.

**Pytest tests for High issues:** None; no High issues reported.

STATUS: DONE

checked: 2026-10-26

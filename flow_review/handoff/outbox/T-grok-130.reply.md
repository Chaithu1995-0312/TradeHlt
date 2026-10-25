reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed; no tests or scripts were run. Findings below are based on source reads. Runtime reproduction, production impact, and proposed test outcomes are **UNVERIFIED**. Source line numbers reflect the current checkout.

## PACKET A-0074

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | `src/config_layer/strict_config.py:61` | no findings | — | — | — | — | — |

Need to see: None. The constructor materializes `missing` as a tuple, and `__str__` formats the supplied diagnostic fields consistently.

High-issue pytest tests: None.

## PACKET A-0075

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/production_config.py:186–189` | Returns a matching instrument override before requiring the global `allowed_sessions` key. A missing global key therefore passes for overridden instruments. | Require the global list before choosing an override, as the function’s explicit contract requires both keys. | `resolve_allowed_sessions({"allowed_sessions_overrides": {"XAUUSD": ["london"]}}, "XAUUSD")` returns `("LONDON",)` despite the missing required global key. | Med | 100 | Read the global list with `require` before the override branch; then select the appropriate list. |

Need to see: None for this finding. Whether another validation layer rejects this configuration before calling the resolver is **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET A-0095

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:422–427` | Converts every registry read/parse failure into `{}`. `register_gaussian` subsequently treats that result as an empty registry and saves a replacement, potentially discarding existing history and active pointers. | Distinguish an absent registry from an existing registry that cannot be read or decoded; refuse mutation after a failed load. | An existing registry temporarily raises a read error; `register_gaussian` receives `{}` and proceeds to replace the registry with its new entry. | High | 99 | Propagate load failures for existing files, with the registry path in the error. Return `{}` only for intentional first-time initialization. |

Supporting reads: `register_gaussian` at lines 443–479 and `_save_atomic` at lines 86–95 establish the replacement path. Actual data loss is **UNVERIFIED**.

Need to see: The packet supplies strategy-specific requirements but primarily registry code. A corrected registry specification is needed for a complete intent review; the reported issue follows the registry class’s stated preservation contract.

Proposed pytest test for High issue 1 — **not created or run; outcome UNVERIFIED**. By inspection, the current implementation returns `{}` rather than raising:

```python
import pytest
from core.model_registry import GaussianModelRegistry


def test_existing_registry_read_failure_is_not_empty_registry():
    class UnreadableRegistry:
        def exists(self):
            return True

        def read_text(self, *, encoding):
            raise PermissionError("temporary registry read failure")

    registry = object.__new__(GaussianModelRegistry)
    registry.reg_path = UnreadableRegistry()

    with pytest.raises((OSError, RuntimeError)):
        registry._load()
```

## PACKET A-0141

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_engine_v2.py:1038–1049` | Divides diagnostic wick lengths by at least `0.001`, while `body_ratio` uses the actual candle range. Small valid candles therefore supply inconsistent geometry fractions to `classify_sweep`. | Normalize all three geometry quantities against the actual positive candle range. | Sweeping candle: O=`1.00004`, H=`1.00010`, L=`0.99999`, C=`1.00000`, `h_ref=1.00008`. Actual fractions satisfy TYPE-B: upper≈0.545, lower≈0.091, body≈0.364. The floored denominator supplies upper≈0.060, so classification returns no type. | Low | 99 | Use the canonical candle range and handle non-positive ranges explicitly instead of flooring valid price ranges. |

Need to see: None for the arithmetic mismatch. This affects diagnostic metadata; a trading-decision effect is **UNVERIFIED** and is not asserted.

High-issue pytest tests: None.

## PACKET A-0168

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/feature_pipeline.py:327–331` | Calculates canonical warmup using only the trend/z-score chain. Other configurable canonical indicators can require more rows. | Account for every canonical producer that can determine the leading NaN prefix, or explicitly reject unsupported window combinations. | A complete configuration with `ma_periods[0]=20`, `trend_strength_window=10`, `zscore_window=50`, and `rsi_period=200` returns 78. RSI remains NaN through index 199, so canonical rows cannot survive before index 200. | Med | 99 | Include the other configurable canonical warmup dependencies, including RSI and ATR, in the calculation and validate their window constraints. |

Supporting reads: RSI rolling calculations at lines 640–644; canonical RSI binding in `market_ontology.yaml`; canonical `dropna` at line 1482. The backtest compares its configured warmup against this helper at lines 2659–2662.

Need to see: None for the underestimation. An executed pipeline comparison and resulting backtest behavior are **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET A-0183

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/market_calendar.py:84–85` | Accesses `cs._def` as purported eager validation. That property only constructs a `ClockDef`; construction validates neither the timezone nor `day_start`. Invalid definitions are returned and cached. | Validate the IANA zone and time during calendar loading, as the loader explicitly intends. | A calendar definition containing `timezone="No/Such_Zone"` and `day_start="25:00"` passes the presence checks and is returned by `load_calendars`. | Low | 100 | Explicitly evaluate the constructed definition’s `zone` and `shift`, or use a shared validating constructor. |

Supporting read: `ClockDef` in `src/data_ingestion/clock_contract.py` defers validation to its `zone` and `shift` properties.

Need to see: None for the missing eager validation. Later failure timing and production exposure are **UNVERIFIED**.

High-issue pytest tests: None.

STATUS: DONE
checked: 2026-10-26

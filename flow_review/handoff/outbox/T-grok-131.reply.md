reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed; no tests or scripts were run. Citations below refer to current repository source. Proposed tests are **UNVERIFIED**, supplied as text only.

## PACKET A-0261

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/runtime/backtest_v2.py:2700 | Catches missing/invalid FeatureMonitor configuration and continues with monitoring disabled. This also bypasses the drift veto consumed at line 3963. | Propagate invalid required configuration instead of disabling a configured behavioral gate. | Remove `feature_monitor.soft_drift_z` while `drift_regime_pause_enabled=true`; initialization continues without the monitor. | Med | 100 | Let config errors propagate; distinguish explicitly optional monitoring from required drift enforcement. |
| 2 | src/runtime/backtest_v2.py:2757 | Swallows every orchestrator construction failure, including errors deliberately raised when `strategy_orchestrator.fail_open=false`. | Honor the configured failure policy through the caller boundary. | A strategy constructor raises with `fail_open=false`; `_build_strategies` rethrows, but the runner continues with consensus disabled. | Med | 100 | Re-raise configuration and fail-closed construction errors; degrade only when explicitly authorized by config. |

**Need to see**

- None for these findings.
- The packet’s hardcoded `timeframe="M15"` is stale: current source passes `self.cfg.timeframe` at line 2753.
- Runtime reproduction and downstream performance effects: **UNVERIFIED**.

**Pytest tests for High issues:** None; no High findings.

## PACKET A-0318

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/strategy_orchestrator.py:408 | Skips unknown configured strategy IDs even when `fail_open=false`. | Reject an invalid enabled-strategy declaration under the strict failure policy. | `enabled_strategies=["S_DOES_NOT_EXIST"]`, `fail_open=false` produces an empty strategy set without raising. | Med | 100 | Validate IDs before construction and raise for unknown IDs. |
| 2 | src/config_layer/config_validator.py:273,280 | Uses comparisons that do not reject NaN: both `NaN > limit` and `NaN < threshold` are false. | Reject non-finite required validation metrics before deciding approval. | Adequate trades, disabled goals, and either NaN drawdown or NaN final score can return `APPROVE`. | High | 100 | Require finite values and valid metric ranges before evaluating thresholds. |
| 3 | src/config_layer/config_validator.py:332 | Converts goal loading/evaluation exceptions into warnings, allowing approval even after an explicitly enforced goal cannot be evaluated. | Fail closed when enabled enforcement fails to evaluate. | `goal.enabled=true`, `goal.enforce=true`, and `GoalValidator.evaluate` raises; otherwise passing metrics still yield `APPROVE`. | High | 100 | Separate optional advisory failures from enforcement failures; reject or propagate the latter. |

**Need to see**

- None for the listed control-flow defects.
- NaN production frequency and actual enforcement failures: **UNVERIFIED**.
- The packet’s literal fitness-weight fallbacks are stale: current `_fitness_score` uses indexed weight reads at lines 146–149.
- Active config currently has `goal.enforce=false`; finding 3 concerns the supported enforced configuration.

**Proposed pytest tests — UNVERIFIED, not run**

High issue 2:

```python
import pytest
from types import SimpleNamespace

@pytest.mark.parametrize("bad_metric", ["max_drawdown", "final_score"])
def test_quality_gates_reject_nan(monkeypatch, bad_metric):
    import config_layer.config_validator as cv
    import config_layer.goal_schema as gs

    monkeypatch.setattr(
        gs, "load_goal_spec",
        lambda: SimpleNamespace(enabled=False, enforce=False),
    )
    result = {
        "error": None,
        "trades": max(cv._TRADE_COUNT_TARGET,
                      cv._GATE_MIN_TRADES_PER_INSTRUMENT),
        "max_drawdown": 0.0,
        "win_rate": 1.0,
        "expectancy_rr": 2.0,
    }
    metrics = {
        "final_score": cv._GATE_SCORE_THRESHOLD + 1.0,
        "consistency_penalty": 0.0,
    }
    if bad_metric == "max_drawdown":
        result[bad_metric] = float("nan")
    else:
        metrics[bad_metric] = float("nan")

    decision, _, _ = cv._run_quality_gates({"XAUUSD": result}, metrics, {})
    assert decision == "REJECT"
```

High issue 3:

```python
def test_enforced_goal_evaluation_error_rejects(monkeypatch):
    from types import SimpleNamespace
    import config_layer.config_validator as cv
    import config_layer.goal_schema as gs
    import config_layer.goal_validator as gv

    monkeypatch.setattr(
        gs, "load_goal_spec",
        lambda: SimpleNamespace(enabled=True, enforce=True, goal_id="test"),
    )

    def broken_evaluation(*args, **kwargs):
        raise RuntimeError("goal evaluation failed")

    monkeypatch.setattr(
        gv.GoalValidator, "evaluate", staticmethod(broken_evaluation)
    )
    result = {
        "error": None,
        "trades": max(cv._TRADE_COUNT_TARGET,
                      cv._GATE_MIN_TRADES_PER_INSTRUMENT),
        "max_drawdown": 0.0,
        "win_rate": 1.0,
        "expectancy_rr": 2.0,
    }
    metrics = {
        "final_score": cv._GATE_SCORE_THRESHOLD + 1.0,
        "consistency_penalty": 0.0,
    }

    decision, _, _ = cv._run_quality_gates({"XAUUSD": result}, metrics, {})
    assert decision == "REJECT"
```

## PACKET A-0322

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/strategy_package.py:92–97 | Projects missing risk/planner keys into `None` using `.get`, returning an apparently constructed package. | Reject missing required behavioral fields instead of emitting an incomplete active-config projection. | An existing `execution_planner` section without `risk_percent` produces `risk["risk_percent"]=None`. | Med | 98 | Strictly require the projected risk fields; explicitly declare any genuinely optional fields. |

**Need to see**

- Downstream consequences of incomplete package risk fields: **UNVERIFIED**; this finding is limited to missing-key acceptance.
- No additional findings established in the timeframe or modal-gap functions.
- Model-pin lookup failures are explicitly documented as best-effort; they are not reported as defects.

**Pytest tests for High issues:** None; no High findings.

## PACKET A-0216

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- Provider acceptance of configured credentials, symbols, dates, and delays: **UNVERIFIED**.
- The source identifies this component as a historical CSV fetcher. The packet supplies no verified live-bar connection requiring a FeatureStore call inside these constructors.

**Pytest tests for High issues:** None.

## PACKET A-0217

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/inout/alphavantage_candle_fetcher.py:203 | Skips failed monthly requests and returns a normal success path if another month returned rows. | Make incomplete requested coverage explicit or fail the fetch. | January succeeds and February raises a rate-limit error; the returned CSV silently lacks February except for a log warning. | Med | 100 | Fail on missing months, or return a structured partial-result status identifying gaps. |
| 2 | src/inout/alphavantage_candle_fetcher.py:220–223 | Checks emptiness before range filtering, then writes successfully even if filtering removes every row. | Reject an empty requested-range result before writing a successful output. | Requested January; provider returns only February rows. Filtering leaves zero rows and a header-only CSV is returned. | Med | 100 | Repeat the empty-result check after filtering. |
| 3 | src/inout/alphavantage_candle_fetcher.py:274–275 | Labels timestamps UTC without reading response timezone metadata or converting their source timezone. | Convert timestamps from the declared source timezone into UTC; reject unsupported or ambiguous timezone information. | A response declaring `US/Eastern` with `2026-07-01 12:00:00` becomes `12:00 UTC` instead of `16:00 UTC`. | High | 100 | Parse the response timezone, localize timestamps, then convert to UTC before filtering and serialization. |

**Need to see**

- Actual provider support for historical `month` requests and its current returned timezone: **UNVERIFIED**. No network requests were made.
- Finding 3 establishes behavior for an explicitly non-UTC response; it does not assert that current provider responses use that timezone.
- The supplied live-rail spec does not establish that this historical fetcher itself processes live bars.

**Proposed pytest test for High issue 3 — UNVERIFIED, not run**

```python
def test_fetch_month_converts_declared_timezone(monkeypatch):
    import datetime
    import io
    import json
    from types import SimpleNamespace
    import inout.alphavantage_candle_fetcher as av

    payload = {
        "Meta Data": {"6. Time Zone": "US/Eastern"},
        "Time Series FX (15min)": {
            "2026-07-01 12:00:00": {
                "1. open": "1.1",
                "2. high": "1.2",
                "3. low": "1.0",
                "4. close": "1.1",
            }
        },
    }
    monkeypatch.setattr(
        av.urllib.request, "urlopen",
        lambda *args, **kwargs: io.BytesIO(json.dumps(payload).encode()),
    )
    fetcher = object.__new__(av.AlphaVantageCandleFetcher)
    fetcher._cfg = SimpleNamespace(
        from_symbol="EUR", to_symbol="USD",
        interval="15min", api_key="test",
    )

    rows = fetcher._fetch_month(2026, 7)
    assert rows[0]["_dt"] == datetime.datetime(
        2026, 7, 1, 16, tzinfo=datetime.timezone.utc
    )
```

## PACKET A-0218

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- Hummingbot connector implementations and historical pagination consumers to verify timestamp units, endpoint inclusivity, limits, and patched method compatibility: **UNVERIFIED**.
- Bybit endpoint behavior with the constructed parameters: **UNVERIFIED**.
- No verified live-bar path was established for these historical-fetcher functions.

**Pytest tests for High issues:** None.

STATUS: DONE
checked: 2026-10-26

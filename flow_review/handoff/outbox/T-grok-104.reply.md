I will read the handoff and follow it with file reads and search only. No edits and no commands.The packet file continues past the first six reviews. I will read the rest before judging any flow.The six packets are A-0110, A-0111, A-0112, A-0113, A-0114, and A-0119. I am checking the surrounding source where a verdict depends on callers or units.The six packets are A-0110, A-0111, A-0112, A-0113, A-0114, and A-0119. Findings below are from the pasted functions plus the callers and config those functions name. Nothing was executed, and no file was written.

## PACKET A-0110

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/types.py:118` | `assert_approve_before_order` raises `SpineContractError` unless `gate_result["decision"]` is the exact string `APPROVE`. `GateResult` in the same file (`types.py:95`) documents that token. `UltronRiskGate.evaluate` returns `approve` (`ultron_risk_gate.py:540` and the disabled path at `:275`). A grep of `src/` shows this helper has no caller. `live/order_manager.py:83` accepts the gate by comparing `str(decision).lower()` to `approve`. | A guard whose error text says it sits in front of `MT5Bridge.place_order` and checks an UltronRiskGate result must accept the decision token that gate actually returns. | `assert_approve_before_order({"decision": "approve", "final_position_size": 0.01})` raises, so a gate-approved order is treated as unapproved. | High | 93 | Compare with `.lower() == "approve"` (the same fold `order_manager.submit` already uses), and change the `GateResult` comment to `approve` / `reject`. |

Need to see:
- None. The gate return and the order-manager check were read.

Pytest (High 1) — would fail on the current helper; not executed:

```python
def test_assert_approve_accepts_ultron_token():
    from core.types import assert_approve_before_order
    assert_approve_before_order({"decision": "approve", "final_position_size": 0.01})
```

## PACKET A-0111

no findings

`to_ultron_dict` (`ultron_live_adapter.py:42-50`) emits the five portfolio keys `evaluate` requires, in percent units, and maps `positions` (a `dict[str, LivePosition]`) to `{symbol: True}`. That matches Check 2.5, which treats a truthy map entry as an open symbol. `open_positions` is forwarded as stored; `register_fill` / `register_close` keep it equal to `len(positions)`.

Need to see:
- None.

## PACKET A-0112

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/ultron_risk_gate.py:216-230` and `:288` | `reset_kill_switch` clears `_kill_switch_tripped` and then calls `_save_ks_state`, which swallows every exception (`:213-214`) and still logs that the operator reset the switch. `evaluate` blocks only on the memory flag (`:288`). `is_tripped` (`:216-218`) ORs that flag with a fresh disk read. After a failed save the memory flag is false and the file still says `tripped: true`, so `evaluate` approves and `is_tripped` / `preflight` stay blocked. The load path’s fail-open (`:192-199`, corrupt file returns false) is the behaviour that docstring states, so it is not a second defect. | A reset that claims to clear the persisted switch must leave memory and disk agreeing, and must not log success when the write failed. `evaluate` and `is_tripped` must see the same flag. | Kill-switch file is `{"tripped": true}` and the directory is not writable. `reset_kill_switch()` logs the reset. The next `evaluate` does not return `kill_switch_active`. `is_tripped()` is still true. | Med | 88 | Have `_save_ks_state` report failure to the caller. If the write fails, put the memory flag back to the last loaded value and do not log a successful reset. |

Need to see:
- None. `is_tripped` is the three-line function the packet omitted as trivial; its body is what makes the split visible.

## PACKET A-0113

The pasted Check 5 (`risk_percent` capped by `max_risk_per_trade_pct`, budget = `balance * allowed_risk / 100`) is not what the file does. On disk (`ultron_risk_gate.py:381-430`) a missing `AccountRules` rejects, and the budget is `account_rules.max_sl_inr`. Active config `v2_htfcrt_2026_08` sets `per_trade_investment_pct` 0.1 and `max_sl_fraction_of_trade` 0.3, so `max_sl_fraction_of_capital` is 0.03 and the exposure figure is 3.0 percent (`position_sizing.py:301-303`). That matches the account-rules comment in the config. It is not reported again as F-111.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/ultron_risk_gate.py:324-340`, `:361-362`, `:399` | Comparisons are bare `<` / `>=` / `>`. There is no `math.isfinite` in this module. `missing_keys` (`strict_config.py:150-154`) only tests key presence, and the in-function comment at `:434` says so. `daily_loss_pct` of NaN fails `NaN >= limit`, so Check 4 does not trip and a later valid trade can be approved. `rr_ratio` of NaN fails `NaN < min_rr`, so the RR floor does not reject. `rr_ratio` of `None` raises `TypeError` from `float(None)` with no handler, so the caller does not get a reject dict. Same class for `entry_price` / `stop_loss` of `None`. `math.floor(NaN)` inside `floor_to_lot_step` was not executed here. | A non-finite or null risk, loss, or price field returns a structured `reject` and leaves the kill switch tripped when the loss figure is unusable. The gate does not raise out of `evaluate`. | Portfolio `daily_loss_pct=float("nan")` with an otherwise approvable trade: Check 4 does not return `kill_switch`. Trade `rr_ratio=None` with the key present: `TypeError` before any reject dict. | High | 90 | At the start of the numeric checks, reject unless every required number is finite. Treat NaN daily loss as `kill_switch`. |
| 2 | `src/core/ultron_risk_gate.py:491-494` | A `position_size_hint` that `float()` cannot parse is set to `None` and then ignored. The trade is approved at the full `size_trade_lots` result. The comment above this block says a hint may only reduce size. | A present hint that is not a positive lot quantity rejects (`position_size_zero` or a named malformed-hint reason). It does not disappear. | `position_size_hint="1O"` (letter O). `float` fails, the hint is dropped, `final_position_size` is the full budget size. | Med | 92 | On `TypeError` / `ValueError`, `return self._reject(..., "position_size_hint_malformed", ...)`. |
| 3 | `src/core/ultron_risk_gate.py:347-348` | After the symbol is non-empty, `portfolio_state.get("positions", {})` is used as a mapping. A present `None` or a `list` does not get the default `{}`. `.get` then raises `AttributeError`, which `evaluate` does not catch. | A non-mapping `positions` value rejects with a named reason. | `positions=None`, or `positions=["XAUUSD"]`, with `symbol="XAUUSD"`. | Med | 93 | If `positions` is not a `Mapping`, reject. Keep the “key absent means skip” behaviour. |
| 4 | `src/core/ultron_risk_gate.py:463-471` and `position_sizing.py:97-98` | `size_trade_lots` states that positive `lot_step`, `contract_size`, and `usd_inr_rate` are the caller’s guards. `evaluate` rejects a zero stop distance and a missing spec, then divides by `lot_step` with no guard. `lot_step` of `0` raises `ZeroDivisionError` from `floor_to_lot_step`. | A non-positive spec number rejects with the spec key named. | `instrument_specs["XAUUSD"]["lot_step"] = 0` with the other four keys present. | Med | 88 | Reject when `lot_step`, `contract_size`, or `usd_inr_rate` is not finite and `> 0`, before `size_trade_lots`. |

`expires_at` absent or null skips the TTL check. The file’s own self-review (`:586`) records that as the edge case, and `expires_at` is not in `_REQUIRED_TRADE_KEYS` (`:120-124`). The planner writes an aware ISO timestamp (`execution_planner.py:297-329`). That skip is the stated behaviour.

Need to see:
- `evaluate_net_target` (Check 8, `ultron_risk_gate.py:513-536`) was not read. NaN `take_profit_2` behaviour there is unverified.

Pytest (High 1) — would fail on the current gate for a fixture that otherwise approves; not executed:

```python
def test_nan_daily_loss_trips_kill_switch(gate, good_trade, portfolio):
    portfolio = {**portfolio, "daily_loss_pct": float("nan")}
    result = gate.evaluate(good_trade, portfolio)
    assert result["decision"] == "reject"
    assert result["risk_reason"] == "kill_switch"
```

## PACKET A-0114

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/ultron_risk_gate_wrapper.py:120-128` and `src/core/ultron_risk_gate.py:381-430` | The wrapper multiplies `trade_copy["risk_percent"]` by the regime factor (`trend` 1.0, `range` 0.8, `neutral` 0.6, `uncertain` 0.5 in `v2_htfcrt_2026_08`) and then calls `evaluate`. The gate’s sizing path never reads `trade["risk_percent"]`. The live hook says the same field is a report field and sets the budget from `AccountRules.max_sl_inr` (`live_engine_hook.py:1275-1291`). `detect_regime` only returns `trend` / `range` / `neutral` (`engine_runner.py:206-224`). An unknown regime name uses factor `1.0` (`wrapper.py:120`), and with the gate ignoring the field that factor also changes nothing. | The regime factor changes the risk budget the gate sizes from, which is the role the wrapper module states. | The same trade evaluated with `regime="trend"` and `regime="uncertain"` returns the same `final_position_size`. | High | 92 | Apply the factor to `AccountRules.max_sl_inr` (or to `allowed_risk`) inside the gate, and reject an unknown regime instead of leaving the budget unchanged. |
| 2 | `src/core/ultron_risk_gate_wrapper.py:125-126` | If `risk_percent` is present and `float()` raises, `self._gate.evaluate` is never called. The method docstring says step 4 is an unconditional delegate. | A non-numeric `risk_percent` still reaches the gate, which rejects it. | `{"risk_percent": "abc", ...}` raises `ValueError` in the wrapper. | Med | 95 | Drop the `float()` here, or catch it and pass the original trade through so the gate’s reject path runs. |

Need to see:
- `?.evaluate[10]` from the packet is `UltronRiskGate.evaluate`, read in full.

Pytest (High 1) — would fail while the gate sizes from `max_sl_inr`; not executed:

```python
def test_uncertain_regime_reduces_lots(wrapper, trade, portfolio):
    full = wrapper.evaluate(trade, portfolio, regime="trend")
    cut = wrapper.evaluate(trade, portfolio, regime="uncertain")
    assert cut["decision"] == "approve" and full["decision"] == "approve"
    assert cut["final_position_size"] < full["final_position_size"]
```

## PACKET A-0119

`EngineRunner.run` itself is not in the paste. The zone path it calls was read: `engine_runner.py:698` → `score_zone_cluster` → `run_feature_cluster_similarity`. Active config `v2_htfcrt_2026_08`: `feature_cluster_similarity_mode` is `hard`, `execution_mode` is `normal`, zone `debug_mode` is false, cluster threshold is `0.25`, `score_conventions.neutral_score` is `0.5`. F-041 and F-052 are not repeated. The `(0.35, 0.25, 0.20, 0.20)` default is still on `compute_scores` (`scoring_engine.py:46`); `crt_engine.compute` still refuses a missing weight vector and still maps any exception to `score` 0.0, which is the F-052 shape.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/engines/zone_cluster_score.py:68-70` and `src/engines/feature_cluster_similarity.py:280-282` | Any exception inside `feature_cluster_similarity.check` is caught and replaced with `neutral_score()` (0.5 on the active config). `run_feature_cluster_similarity` then sets `passed = score >= threshold` with threshold `0.25`. `0.5 >= 0.25` is true, so a broken zone check passes the hard gate. This function is outside the paste; it is the body `EngineRunner` calls for this flow. The registry-schema `passed=True` branch at `feature_cluster_similarity.py:264-276` is not on that path: `score_zone_cluster` does not pass `zone_registry`. | A scoring exception on the hard zone gate returns `passed=False`. | `BitNetZoneGate.check` raises `RuntimeError`. The cluster result has `score == 0.5` and `passed is True`. | High | 90 | Return a score below the threshold (or skip `model_fn` and use the existing extraction-error block path) when `check` raises. |
| 2 | `src/engines/feature_cluster_similarity.py:205` | `keys = list(feature_order) if feature_order else CANONICAL_KEYS`. A supplied empty list is falsy, so the function scores the full canonical order. The docstring says a supplied order is authoritative, and a mis-aligned vector is a mis-score. The length check at `:216-217` compares the vector to `len(keys)` after that fallback, so it cannot fire for this case. | `feature_order=[]` raises `ValueError` the same way a missing required name does. | `feature_order=[]` with a full feature dict returns a `CANONICAL_KEYS`-length vector and does not raise. | Med | 92 | Use `if feature_order is None` for the legacy fallback. Reject an empty list. |
| 3 | `src/engines/feature_cluster_similarity.py:114-118` | `_compute_soft_zone_score` clamps with `max(0.0, min(1.0, Z))`. A NaN distance makes `Z` NaN. In CPython, `min(1.0, nan)` keeps `1.0` because `nan < 1.0` is false, so the clamp becomes `1.0`. That Python result was not executed in this session. `EngineRunner` calls this helper with no weights only when mode is `soft` (`engine_runner.py:713-716`). Active mode is `hard`, so this path is off. | A non-finite distance, freshness, or strength returns a low score (or raises), and stays inside `[0, 1]` for finite inputs. | `{"zone_distance": float("nan")}` returns `1.0` (execution of the clamp unverified). | Med | 75 | If any input is non-finite, return `0.0` before the `exp`. |
| 4 | `src/engines/crt_engine.py:67-71` | The score is computed from `features["disp_strength"]` (`:45`). The audit line records `features.get("displacement")`, a different key. | The audit `in` object records the value that entered `compute_scores`. | Features `disp_strength=2.0` and no `displacement` key: the log shows `displacement` null while the score uses `2.0`. | Low | 95 | Log `disp_strength` under that name. |

Need to see:
- `EngineRunner.run` from its entry through fusion was not reviewed line by line. Only the zone call, `detect_regime`, and the soft-score branch were read.
- The NaN clamp result in finding 3 is unverified by execution.

Pytest (High 1) — would fail on the current fallback; not executed. The feature dict must be complete so `_extract_vector` does not take the block path first:

```python
def test_zone_check_exception_blocks(canonical_features):
    class Boom:
        feature_order = None
        def check(self, vector):
            raise RuntimeError("zone model down")
    out = score_zone_cluster(
        canonical_features, Boom(),
        feature_cluster_similarity_cluster_threshold=0.25,
        cluster_min_n=2, cluster_spread_max=0.15,
    )
    assert out["passed"] is False
```

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Flow review A_batch18 (A-0110, A-0111, A-0112, A-0113, A-0114, A-0119), read-only
Decision/Output: Printed the six packet replies. High items: approve-token guard rejects `approve`; NaN/null numerics fail open or raise inside UltronRiskGate; regime factor no longer reaches lot size; zone check exceptions pass at neutral 0.5 against threshold 0.25. No commands run. Reply file and session log were not written.
Belief Update / ROI / Goal: Goal: keep risk checks from approving on bad inputs. Belief: regime_factors and the Ultron wrapper currently do not change size, because sizing reads AccountRules. Knowledge ROI: high. Action: treat that scaler as inert until a gated change applies the factor to max_sl_inr.
Open Questions: evaluate_net_target NaN behaviour unread; NaN soft-score clamp not executed.
Next Step: None in this turn. The user forbade edits.
---

STATUS: DONE
checked: 2026-10-24

I'll read the handoff and follow it exactly, using only file reads and search.The packet is a semantic review of six flows. I'll read the cited source and any KNOWN list so the reply stays inside what the code actually does.## PACKET C-0125

Packet line numbers are behind the file by the `llm_research_params` block. Citations are the current file. Active config `v2_htfcrt_2026_08` stores `policy_default_factor` 1.0, the same number the packet shows as a literal. No command was run. Call-shape findings are from source reads.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/llm_research/forward_tester.py:144-145 | `engine_fires` is true only when `engine.run` returns `event == "TRADE_OPENED"`. `EngineRunner.run` returns `decision_result` (`decision` is `"execute"`, `"REJECT"`, or `"HOLD"`). `src/core/engine_runner.py` and `DecisionResult.to_dict` contain no `event` key. Baseline and hybrid stay at 0 engine trades on every return path. | Treat `decision == "execute"` as the engine fire. | `run()` returns `{"decision": "execute", "selected_direction": 1, "confidence": 0.8}`. `baseline.trades` stays 0. | High | 96 | Compare `engine_result.get("decision", "").lower() == "execute"`. |
| 2 | src/llm_research/forward_tester.py:154-159 and :250-256 | On a fire, `planner.plan` is called with one dict. `ExecutionPlannerV1_2.plan` requires `(engine_result, features, context)`. `TypeError` is swallowed and `pnl` becomes 0.0. The planner return has no `expected_pnl` (none in `execution_planner.py`). `_record_trade` counts `pnl > 0` as a win and every other value, including 0, as a loss. | Call `plan` with the three arguments it requires, and book the planner field that actually carries outcome. A planner failure must not become a closed loss. | Policy action `TRADE`. `plan(one_dict)` raises. Report stores `policy.trades == 1`, `losses == 1`, `total_pnl == 0.0`. | High | 97 | Pass `(engine_result, features, context)`. Stop reading `expected_pnl`. Let the exception fail the run, or skip the row without incrementing `losses`. |
| 3 | src/llm_research/forward_tester.py:207 | The return reads `policy._source`. `PolicyEngine.__init__` / `from_policy` never set `_source` (`policy_builder.py:26-39`). `ExtractedPolicy.source` is dropped at construction. The return raises `AttributeError` after the loop. | Copy `ExtractedPolicy.source` onto the engine and read that attribute. | `PolicyEngine.from_policy(policy)` with `source="llm"`, then `run_forward_test`. | High | 96 | Set `self._source = policy.source` in `from_policy` and pass it into `__init__`. |
| 4 | src/llm_research/forward_tester.py:184-185 vs :29 and :198-199 | On the policy branch, every row whose action is not `TRADE` increments `filtered_by_policy`. `ModeResult` says that field is trades blocked by policy. The hybrid branch increments only when the engine fired and the policy did not. | Increment the policy counter only for rows that were otherwise trades and were blocked. | 3 numeric forward rows, 1 policy `TRADE`. `filtered_by_policy` becomes 2. | Med | 94 | Use the hybrid predicate for the policy counter. |
| 5 | src/llm_research/forward_tester.py:164-167 | `max_drawdown` updates only after `peak > 0`. A book that never goes positive keeps `max_drawdown` 0 while `total_pnl` is negative. | Draw down from the high-water mark, including a book that stays below 0. | PnL sequence `-1, -1` once finding 2 is fixed: `max_drawdown` stays 0, `total_pnl` is `-2`. | Med | 92 | Track absolute peak-to-trough (`peak - total_pnl`) with the peak allowed to start at 0, and define the ratio only when the peak is positive. |
| 6 | src/llm_research/forward_tester.py:237-239 | `_read_csv` logs `FileNotFoundError` and returns `[]`. The caller then builds a zeroed report. | A missing CSV must fail the forward test. | `data_csv` path `no_such.csv`. Result is `train_rows == 0`, `forward_rows == 0`, and no exception from the loader. | Med | 95 | Re-raise `FileNotFoundError`. |
| 7 | src/llm_research/forward_tester.py:102 | The docstring says `config` is the production config for `BacktestRunner`. The function constructs `EngineRunner` and `ExecutionPlannerV1_2` and never calls `BacktestRunner`. SPEC UNKNOWN, so this mismatch is a DOCUMENTATION GAP. | The docstring should name `EngineRunner` and `ExecutionPlannerV1_2`. | Any call. The report is not a `BacktestRunner` ledger. | Low | 90 | Replace the docstring sentence. |

Need to see: none remaining for these findings. `?.evaluate` is `PolicyEngine.evaluate` (`policy_builder.py:41-85`); it returns `action`, `tier`, and `factor`. Execution of `run_forward_test` is UNVERIFIED.

```python
def test_execute_decision_counts_as_baseline_trade(tmp_path, monkeypatch):
    csv_path = tmp_path / "XAUUSD_M15.csv"
    csv_path.write_text("close,fusion_score\n1900,0.8\n", encoding="utf-8")

    class FakeEngine:
        def __init__(self, config):
            pass
        def run(self, features, context, actual_pnl=None):
            return {"decision": "execute", "selected_direction": 1, "confidence": 0.8}

    class FakePlanner:
        def __init__(self, config):
            pass
        def plan(self, engine_result, features, context):
            return {"expected_pnl": 1.5}

    monkeypatch.setattr("src.core.engine_runner.EngineRunner", FakeEngine)
    monkeypatch.setattr("src.config_layer.execution_planner.ExecutionPlannerV1_2", FakePlanner)
    monkeypatch.setattr(
        "src.config_layer.execution_planner.planner_config_from_production",
        lambda *a, **k: {},
    )
    monkeypatch.setattr(
        "src.config_layer.market_router._leading_symbol_token", lambda s: "XAUUSD"
    )

    class Policy:
        _source = "test"
        def evaluate(self, features):
            return {"action": "BLOCK", "tier": "TIER_3", "factor": 1.0}

    from src.llm_research.forward_tester import run_forward_test
    report = run_forward_test(str(csv_path), {}, Policy(), forward_csv=str(csv_path))
    assert report.baseline.trades == 1


def test_policy_trade_books_planner_pnl(tmp_path, monkeypatch):
    csv_path = tmp_path / "XAUUSD_M15.csv"
    csv_path.write_text("close,fusion_score,rr\n1900,0.8,2.0\n", encoding="utf-8")

    class FakeEngine:
        def __init__(self, config):
            pass
        def run(self, features, context, actual_pnl=None):
            return {"decision": "reject"}

    class FakePlanner:
        def __init__(self, config):
            pass
        def plan(self, engine_result, features, context):
            return {"expected_pnl": 2.0}

    monkeypatch.setattr("src.core.engine_runner.EngineRunner", FakeEngine)
    monkeypatch.setattr("src.config_layer.execution_planner.ExecutionPlannerV1_2", FakePlanner)
    monkeypatch.setattr(
        "src.config_layer.execution_planner.planner_config_from_production",
        lambda *a, **k: {},
    )
    monkeypatch.setattr(
        "src.config_layer.market_router._leading_symbol_token", lambda s: "XAUUSD"
    )

    class Policy:
        _source = "test"
        def evaluate(self, features):
            return {"action": "TRADE", "tier": "TIER_1", "factor": 1.0}

    from src.llm_research.forward_tester import run_forward_test
    report = run_forward_test(str(csv_path), {}, Policy(), forward_csv=str(csv_path))
    assert report.policy.total_pnl == 2.0
    assert report.policy.wins == 1


def test_policy_engine_source_reaches_the_report(tmp_path, monkeypatch):
    csv_path = tmp_path / "XAUUSD_M15.csv"
    csv_path.write_text("close\n", encoding="utf-8")

    class FakeEngine:
        def __init__(self, config):
            pass
        def run(self, features, context, actual_pnl=None):
            return {"decision": "reject"}

    class FakePlanner:
        def __init__(self, config):
            pass
        def plan(self, engine_result, features, context):
            return {"expected_pnl": 0.0}

    monkeypatch.setattr("src.core.engine_runner.EngineRunner", FakeEngine)
    monkeypatch.setattr("src.config_layer.execution_planner.ExecutionPlannerV1_2", FakePlanner)
    monkeypatch.setattr(
        "src.config_layer.execution_planner.planner_config_from_production",
        lambda *a, **k: {},
    )
    monkeypatch.setattr(
        "src.config_layer.market_router._leading_symbol_token", lambda s: "XAUUSD"
    )
    from src.llm_research.pattern_extractor import ExtractedPolicy
    from src.llm_research.policy_builder import PolicyEngine
    from src.llm_research.forward_tester import run_forward_test
    engine = PolicyEngine.from_policy(ExtractedPolicy(
        rules=[], filters=[], boosters=[], weights={},
        confidence_formula="0.5", tier_rules={},
        source="llm", trade_count_analyzed=0,
    ))
    report = run_forward_test(str(csv_path), {}, engine, forward_csv=str(csv_path))
    assert report.policy_source == "llm"
```

## PACKET C-0126

Same line shift as C-0125. `extract_max_tokens` 1024 and `extract_temperature` 0.1 match the packet literals. No command was run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/llm_research/pattern_extractor.py:163-171 and :64 and :85-92 | `_parse_policy` builds `ExtractedPolicy` without `trade_count_analyzed`. That field is required and has no default. Construction raises `TypeError`. `extract_patterns` catches `Exception` and returns `_fallback_policy`. A well-formed LLM JSON body never comes back with `source="llm"`. | A parsed LLM body must return `source="llm"`, with `trade_count_analyzed` set from the loaded row count. | `resp = '{"rules":[],"filters":[],"boosters":[],"weights":{},"confidence_formula":"0.5","tier_rules":{}}'`. `_parse_policy(resp)` raises `TypeError`. | High | 97 | Pass `trade_count_analyzed` into `_parse_policy`, or default the dataclass field. Catch LLM and JSON failures only. |
| 2 | src/llm_research/pattern_extractor.py:174-201 | The docstring says the fallback uses threshold rules observed in the data. Rules, filters, tier strings, and `confidence_formula` are fixed literals. `trades` is used only as `len(trades)`. | Thresholds should be computed from the loaded sample, or the docstring should stop saying they were observed. | `[]` and a 500-row winner file produce the same rules, filters, and formula. | Med | 96 | Derive the cutoffs from `_summarize_trades`, or change the docstring to say the fallback is a fixed policy. |
| 3 | src/llm_research/pattern_extractor.py:133-138 | Win/loss splits and `avg` call `float` with no guard. `""`, `"n/a"`, and non-finite tokens raise, or (`"nan"`) sit in neither list because `nan > 0` and `nan <= 0` are both false. `json.dumps` then rejects a non-finite average. The caller labels all of this as an LLM failure and falls back. | Bad outcome cells should be dropped or rejected with a data error. Finite rows should keep `win_count + loss_count == total_trades`. | One row `{"pnl_rr_net": ""}` or `{"pnl_rr_net": "nan", "fusion_score": "1"}`. | Med | 93 | Guard `float` per cell. Split only finite pnl. Raise a data error distinct from LLM failure. |
| 4 | src/llm_research/pattern_extractor.py:158-162 | `re.search(r'\{.*\}', resp, re.DOTALL)` takes the span from the first `{` to the last `}`. Trailing prose that contains a brace makes `json.loads` fail, and the caller falls back. | Parse one balanced JSON object. | `'{"rules":[],"filters":[],"boosters":[],"weights":{},"confidence_formula":"","tier_rules":{}} see {note}'` | Med | 90 | Scan for a balanced `{...}` and `json.loads` that slice. |
| 5 | src/llm_research/pattern_extractor.py:105-107 | A missing trades file is logged and returned as `[]`. Extraction continues and can return a fallback policy with `trade_count_analyzed == 0`. | A missing file must fail extraction. | `trades_csv="missing.csv"`. | Med | 94 | Re-raise `FileNotFoundError`. |
| 6 | src/llm_research/pattern_extractor.py:193 vs :192 | `confidence_formula` is a fixed string. `weights` is a copy of `fallback_weights`. On `v2_htfcrt_2026_08` the two match (0.4 / 0.35 / 0.25). A later edit of the config weights leaves the formula unchanged. `from_policy` does not read `weights`. DOCUMENTATION GAP on which field is authoritative. | One expression should own both the weights and the formula. | Change `fallback_weights["rr"]` to 0.5. The formula still says `0.25 * rr`. | Low | 88 | Build the formula from `fallback_weights`. |

Need to see: none. `?.search` is `re.search` inside `_parse_policy`. `llm_chat` was read (`llm_inference_client.py:185`); it returns `str` and `""` on backend failure, which `_llm_extract` already turns into `RuntimeError`. Execution is UNVERIFIED.

```python
def test_parse_policy_accepts_a_json_body():
    from src.llm_research.pattern_extractor import _parse_policy
    resp = (
        '{"rules": [], "filters": [], "boosters": [], "weights": {},'
        ' "confidence_formula": "0.5", "tier_rules": {}}'
    )
    policy = _parse_policy(resp)
    assert policy.source == "llm"
    assert policy.trade_count_analyzed == 0
```

## PACKET C-0127

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/llm_research/pattern_extractor.py:204-208 | `open(path, "w")` uses the process locale encoding. On this Windows host that is typically cp1252. `json.dump` of a policy string outside that set raises `UnicodeEncodeError` and the freeze file is left incomplete. Locale encoding was not executed, so the host default is UNVERIFIED. | Write UTF-8 so the frozen JSON round-trips every code point the LLM returned. | A rule containing U+2014 EM DASH. | Low | 70 | `open(path, "w", encoding="utf-8")`, and the same on `load_policy`. |

Need to see: none. `load_policy` (`pattern_extractor.py:212-216`) does `ExtractedPolicy(**json.load(...))`. The dumped `__dict__` has the same fields as the dataclass, so a UTF-8 file of JSON-native values round-trips. `save_policy` does not call `load_policy`. The inferred edge is a round-trip, not a call. Execution is UNVERIFIED.

No High issues.

## PACKET C-0128

Packet literals 0.5 / 0.75 / 0.55 / 1.5 / 1.0 are `llm_research_params` on `v2_htfcrt_2026_08` (`neutral_confidence`, `tier1_confidence`, `tier2_confidence`, `factor_cap`, `policy_default_factor`). Citations are the current file. No command was run.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/llm_research/policy_builder.py:33-39 and :26-30 | `from_policy` copies filters, boosters, tier rules, and the formula. It drops `ExtractedPolicy.source`. The engine has no `_source`. `run_forward_test` reads `policy._source`. | Keep `source` on the engine. | `from_policy` of a policy with `source="llm"`, then read `engine._source`. | High | 96 | Add a `source` argument and set `self._source`. |
| 2 | src/llm_research/policy_builder.py:94-98 | `_compute_confidence` replaces feature names in dict order, shortest key included. A shorter key that is a substring of a formula token corrupts the expression. The `except` returns `neutral_confidence` (0.5 on the active config). `_eval_condition` already sorts keys longest-first. | Replace longest key first, and fail visibly when the expression is no longer numeric. | Formula `"0.4 * fusion_score"`, features `{"score": 0.0, "fusion_score": 0.5}`. Replacement yields `"0.4 * fusion_0.0"`, eval fails, confidence becomes 0.5. The numeric result is 0.2. | High | 94 | Sort keys by length descending, as `_eval_condition` does. Re-raise after a bad substitution. |
| 3 | src/llm_research/policy_builder.py:96 and :136 | Both evaluators `eval` the formula or condition after substitution. The comments call this a sandboxed numeric formula. Any leftover Python expression runs. | Allow only numeric constants and the named features. | Formula `"(8).bit_length()"`. Current result is `1.0` (4 clamped into `[0, 1]`). | High | 96 | Evaluate an AST limited to constants, names, and arithmetic. Reject calls and attributes. |
| 4 | src/llm_research/policy_builder.py:100-116 | `_classify_tier` reads `TIER_1` and `TIER_2` only. If both conditions are false, confidence `>= tier1_confidence` (0.75) still returns `TIER_1`. `TIER_3: "everything else"` is never read. `_eval_condition` treats `"everything else"` as false. `evaluate` then returns action `TRADE`. The extractor prompt says tier 3 means skip. | When tier rules exist, a row that misses tier 1 and tier 2 is tier 3 and `BLOCK`. | `fusion_score=0.5`, `feature_cluster_similarity=0.4`, `rr=3.0`, fallback tier strings, formula `0.4 * fusion_score + 0.35 * feature_cluster_similarity + 0.25 * rr`. Confidence clamps to 1.0. Result is `TIER_1` / `TRADE`. | High | 90 | If `TIER_1` or `TIER_2` is non-empty and both miss, return `TIER_3`. Apply the confidence fallback only when those rules are absent. |
| 5 | src/llm_research/policy_builder.py:57-58 and :132-138 | A filter condition that fails to parse makes `_eval_condition` return false. `evaluate` treats that as "filter did not match" and can still `TRADE`. The docstring calls false the safe default. For a `BLOCK` filter that default lets the row through. | A broken block condition should block, or the evaluate call should fail. | Filter `{"condition": "fusion_score > 0.5 AND", "action": "BLOCK"}` with features that would otherwise be tier 1. | Med | 88 | Return a distinct parse-failure from `_eval_condition`. On a filter, `evaluate` returns `BLOCK`. |

Need to see: none. The unresolved `cls` is the `from_policy` classmethod. Execution is UNVERIFIED.

```python
def test_from_policy_keeps_source():
    from src.llm_research.pattern_extractor import ExtractedPolicy
    from src.llm_research.policy_builder import PolicyEngine
    policy = ExtractedPolicy(
        rules=[], filters=[], boosters=[], weights={},
        confidence_formula="0.5", tier_rules={},
        source="llm", trade_count_analyzed=3,
    )
    engine = PolicyEngine.from_policy(policy)
    assert engine._source == "llm"


def test_confidence_replaces_the_longer_feature_name():
    from src.llm_research.policy_builder import PolicyEngine
    engine = PolicyEngine([], [], {}, "0.4 * fusion_score")
    assert engine._compute_confidence({"score": 0.0, "fusion_score": 0.5}) == 0.2


def test_confidence_formula_does_not_run_calls():
    from src.llm_research.policy_builder import PolicyEngine
    engine = PolicyEngine([], [], {}, "(8).bit_length()")
    try:
        value = engine._compute_confidence({})
    except ValueError:
        return
    raise AssertionError(f"call expression returned {value}")


def test_missed_tier_rules_stay_tier3():
    from src.llm_research.policy_builder import PolicyEngine
    engine = PolicyEngine(
        filters=[],
        boosters=[],
        tier_rules={
            "TIER_1": "fusion_score > 0.70 AND feature_cluster_similarity > 0.65",
            "TIER_2": "fusion_score > 0.55 AND feature_cluster_similarity > 0.50",
            "TIER_3": "everything else",
        },
        confidence_formula="0.4 * fusion_score + 0.35 * feature_cluster_similarity + 0.25 * rr",
    )
    decision = engine.evaluate({
        "fusion_score": 0.5,
        "feature_cluster_similarity": 0.4,
        "rr": 3.0,
    })
    assert decision["tier"] == "TIER_3"
    assert decision["action"] == "BLOCK"
```

## PACKET C-0175

File lines match the packet. No command was run. `nan < threshold` is the language comparison; that comparison was not executed here.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/scanner/ranker.py:66-72 and :48 and :60 | The comment says RR is clipped to `[0, 1]` and that this keeps the score in `[0, 1]`. The code applies only `min(rr / rr_normalizer, 1.0)`. A negative RR stays negative. Confidence and zone are not clipped. Default weights are 0.5, 0.3, and 0.2. | Clamp RR into `[0, 1]` before weighting, and clamp the score into `[0, 1]` if that is the contract. | `{"confidence": 0.0, "rr": -3.0, "zone": 0.0}` → `rr_norm == -1.0`, score `-0.3`. | Med | 97 | `rr_norm = min(max(rr / self.rr_normalizer, 0.0), 1.0)`. |
| 2 | src/scanner/ranker.py:62-64 and :94 | `float(...)` on `confidence`, `rr`, or `zone` raises on a non-numeric value. `rank` has no handler, so one bad signal aborts the batch. | Skip or reject that signal and continue the rest. | `{"symbol": "XAUUSD", "confidence": "n/a", "rr": 2, "zone": 0.5}` raises `ValueError`. | Med | 96 | Catch `TypeError` / `ValueError` per signal, log it, and `continue`. |
| 3 | src/scanner/ranker.py:95 | A NaN score is not `< threshold`, because the comparison is false. `rank` keeps the signal and sorts it with the finite scores. | Drop a non-finite score. | `{"confidence": float("nan"), "rr": 0.0, "zone": 0.0}` with the default threshold 0.60. The row stays in the result. | Med | 90 | `if not math.isfinite(s) or s < threshold: continue`. |
| 4 | src/scanner/ranker.py:4 | The module header writes `score = confidence × w_conf + rr × w_rr + zone × w_zone`. `score_signal` weights `rr / rr_normalizer`, not raw `rr`. DOCUMENTATION GAP. | The header should show the normalised RR term. | `rr=3`, `rr_normalizer=3` contributes `1.0 * rr_weight`, not `3 * rr_weight`. | Low | 95 | Update the header formula to use `rr_norm`. |

Need to see: none. Execution is UNVERIFIED.

No High issues.

## PACKET C-0176

no findings

`MultiSymbolScanner.__init__` (`src/scanner/scanner.py:39-49`) stores `universe`, `engine_runner`, `data_fetcher`, and `filter_action`. The default `"BUY"` matches the class docstring's action set `BUY` / `SELL` / `NO_SIGNAL`. No formula, edge branch, or error path sits in this function.

Need to see: none. `scan` is outside this packet.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl

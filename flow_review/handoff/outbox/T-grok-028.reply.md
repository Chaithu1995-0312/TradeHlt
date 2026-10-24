I will read the handoff and follow it exactly, using only file reads and search.The packet file may continue past C-0236. I will locate every packet banner and any KNOWN lists before reviewing the code.Six packets, C-0229 through C-0236. I will read the functions and the constants they depend on so findings stay inside the given code.Review is file-read only. Nothing was executed, and no file was written. Runtime behavior below is unverified. The packet has no KNOWN list. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`.

## PACKET C-0229

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/pattern_hasher.py:35-43` and `:66-68` | The code map has seven names. `SHADOW_PENDING` and `EXPIRED` are legal `CRTState` targets (`state_identity.py:7-8`). `state_to` is `target.name` (`crt_engine_v2.py:1136`) and `recent_transition_path` copies that string (`crt_engine_v2.py:4455`). Encode takes the first character. `S` and `E` are already `SWEEP` and `EXPANSION`. Decode (`:80`) returns those two names. | Each execution-timeframe state has its own code, and decode returns the state that was encoded. | `encode_crt_path` on `to_state` `SHADOW_PENDING` then `EXPIRED` yields `["S","E"]`. Decode yields `["SWEEP","EXPANSION"]`. Not executed. | High | 92 | Add non-colliding codes for `SHADOW_PENDING` and `EXPIRED`. Keep the first-character fallback only when that character is absent from the map. |
| 2 | `src/utils/pattern_hasher.py:104` and `:122` | The docstring says `features` is a subset of `CANONICAL_FEATURES` and that `regime` separates `TRENDING` from `RANGING`. The hash reads `_regime`. The ontology slot is `volatility_regime` (`market_ontology.yaml:3406`), values 0, 1, and 2 (`:3390-3400`). `TradeJournal.on_trade_opened` builds `features` only from `CANONICAL_FEATURES` (`backtest_v2.py:1284`). The three `compute_pattern_hash` call sites pass that dict (`backtest_v2.py:3670`, `:4369`, `:4434`). | A canonical feature dict with two different `volatility_regime` values produces two hashes. | `{**canonical, "volatility_regime": 0}` and the same dict with `volatility_regime` 2 hash equal, both with regime `UNKNOWN`. Not executed. Import of `CANONICAL_FEATURES` was not run. | High | 90 | Read `volatility_regime` and define how 0, 1, and 2 enter the fingerprint. Bump `pattern_schema` when the key changes. |
| 3 | `src/utils/pattern_hasher.py:113` | `sweep_type or features.get(...)` treats `""` the same as `None`. The docstring says the fallback runs when the argument is `None`. | `sweep_type=""` stays `""` and leaves `features["sweep_type"]` unused. | `compute_pattern_hash({"sweep_type": "TYPE-A"}, sweep_type="")` hashes as `TYPE-A`. Not executed. | Low | 95 | Test `sweep_type is None` before reading the feature. |
| 4 | `src/utils/pattern_hasher.py:116-118` | A present `None` is passed to `float()`. The missing-key default is used only when the key is absent. | A present `None` uses the same numeric default as a missing key. | `compute_pattern_hash({"body_ratio": None})` raises `TypeError`. Not executed. | Low | 96 | Skip `None` before `float()`. |

Need to see: none. `CANONICAL_FEATURES` membership was read from `feature_schema.py:109-142` and the ontology `vector_key`s. The module was not imported.

```python
def test_legal_crt_states_round_trip_without_aliasing():
    from utils.pattern_hasher import decode_crt_path, encode_crt_path

    class T:
        def __init__(self, to_state):
            self.to_state = to_state

    codes = encode_crt_path([T("SHADOW_PENDING"), T("EXPIRED")])
    assert decode_crt_path(codes) == ["SHADOW_PENDING", "EXPIRED"]
    assert "S" not in codes and "E" not in codes
```

This fails on current code: decode returns `["SWEEP", "EXPANSION"]`. Not executed.

```python
def test_canonical_volatility_regime_changes_pattern_hash():
    from features.feature_schema import CANONICAL_FEATURES
    from utils.pattern_hasher import compute_pattern_hash

    assert "volatility_regime" in CANONICAL_FEATURES
    base = {name: 0.0 for name in CANONICAL_FEATURES}
    other = dict(base)
    other["volatility_regime"] = 2
    assert compute_pattern_hash(base) != compute_pattern_hash(other)
```

This fails on current code: both hashes read `_regime` and get `UNKNOWN`. Not executed.

## PACKET C-0232

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/run_id_last_ran.py:56-73` | A map file that is not valid JSON, or whose top-level value is not a dict, sets `data` to `{}` and then writes that object plus the new record. Every other `run_id` in the map is dropped. The history file is left as it was. | A parse failure leaves the existing map untouched and returns `None`. | Write `{"keep-me": {"run_id": "keep-me", "ran_count": 1}}`, replace the file text with `{`, then `record_run_last_ran("new", when="2026-01-02T00:00:00Z")`. `get_run_last_ran("keep-me")` is `None`. Not executed. | High | 94 | On parse failure, return `None` before `write_text`. | 
| 2 | `src/utils/run_id_last_ran.py:64-71` | `first_ran_at` stays at the previous value once it is non-empty. `started_at` is replaced whenever the new call passes one. The comment says the stored start is the earliest. | `started_at` remains the earlier of the stored value and the new value. A later call that supplies an earlier `started_at` corrects `first_ran_at` when the stored first time is only the old finish stamp. | Call one: `when="2026-10-24T02:00:00Z"` and no `started_at`. Call two: `started_at="2026-10-24T01:00:00Z"`. Stored `first_ran_at` stays `02:00` and `started_at` becomes `01:00`. Not executed. | Med | 92 | Compare the timestamps and keep the minimum for both fields. |
| 3 | `src/utils/run_id_last_ran.py:44-50` and `:72` | The new record replaces the whole map entry. A call that omits `source`, `instrument`, or `artifact_path` stores `None` for that field. | An upsert of `last_ran_at` keeps the previous identity fields when the new call leaves them blank. | `record_run_last_ran("r", instrument="XAUUSD")` then `record_run_last_ran("r", when="2026-10-24T00:00:00Z")`. The stored `instrument` is `None`. Not executed. | Med | 90 | Copy `source`, `instrument`, and `artifact_path` from `prev` when the new value is `None`. |
| 4 | `src/utils/run_id_last_ran.py:73-78` | The map is written, then the history append runs. An exception from the append returns `None` after the map already contains the incremented `ran_count`. | A failure returns `None` only when the map is unchanged, or the return names the map write that succeeded. | Point `_HIST_PATH` at a directory, call `record_run_last_ran("r")`, observe `None`, call it again, observe `ran_count` 2. Not executed. | Med | 88 | Append the history line first, or roll the map write back when the append raises. |
| 5 | `src/utils/run_id_last_ran.py:86-91` | `get_run_last_ran` reads the map with no `_LOCK`. A reader that overlaps `write_text` can see a partial file, hit the `except`, and return `None` for a `run_id` that is present. | Readers take the same lock as the writer. | Overlap a `write_text` with `get_run_last_ran`. The get returns `None` for an existing id. The interleaving was not executed. | Low | 72 | Hold `_LOCK` around the read. |

Need to see: none. Callers `backtest_v2.py:4605` and `opportunity_scanner.py:277` pass `instrument` on the calls that were read. The wipe in row 3 is the omitted-argument path.

```python
def test_corrupt_map_is_not_replaced(isolated_index):
    from utils import run_id_last_ran as mod
    mod.record_run_last_ran("keep-me", when="2026-01-01T00:00:00Z", instrument="XAUUSD")
    (isolated_index / "run_id_last_ran.json").write_text("{", encoding="utf-8")
    assert mod.record_run_last_ran("new", when="2026-01-02T00:00:00Z") is None
    text = (isolated_index / "run_id_last_ran.json").read_text(encoding="utf-8")
    assert "keep-me" in text
```

This fails on current code: the function writes a new map that contains `new` and omits `keep-me`. Not executed.

## PACKET C-0233

The packet shows `_git(..., timeout=5)` at its lines 49-54. The file on disk uses `_TO["git_probe_s"]` at `run_manifest.py:56`. Findings cite the file.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/run_manifest.py:8-9` and `:101` | The module says a claim without provenance raises. The check treats a field as present when the key exists and the value is not `None`. `""`, `[]`, and the git sentinel `"unknown"` all pass. | `command`, `argv`, `validation_lens`, `exit_model`, `label_source`, `instruments`, `timeframe`, `data_source`, and `intended_work_item_id` fail closed when they are empty. `cost_model_bps=0` and `dry_run=False` still pass. | `build_manifest(command="", argv=[], validation_lens="", exit_model="", cost_model_bps="", label_source="", instruments=[], timeframe="", data_source="", intended_work_item_id="")` returns a manifest. Not executed. | Med | 86 | Reject empty strings and empty containers for those caller fields. Keep the `is None` test for numeric zero and `False`. |
| 2 | `src/utils/run_manifest.py:132-140` | `sha256` in the return is the digest recomputed from the parsed files. The stored `RUN_SHA256.txt` text is used only for `hash_ok`. A missing hash file yields `hash_ok` false and a fresh digest of whatever is on disk. | The return includes the stored digest and the recomputed digest as separate fields. | Delete `RUN_SHA256.txt` after `write_run`. `read_run` returns `hash_ok` false and `sha256` equal to a new `run_sha256(...)` of the remaining files. Not executed. | Low | 93 | Return `stored_sha256` beside the recomputed value. |
| 3 | `src/utils/run_manifest.py:129-131` | A missing `assertions.json` raises `FileNotFoundError` from `Path.read_text`. The docstring says that exception means the manifest is missing. | A missing assertions file raises an error that names `assertions.json`. | `read_run` on a directory that contains only `run_manifest.json`. Not executed. | Low | 95 | Check the assertions path and raise `FileNotFoundError` with that name. |

Need to see: the runtime value of `subprocess_timeouts.git_probe_s` for `v2_htfcrt_2026_08`. The key was not opened in that JSON file. `_git` returning `"unknown"` on exception is the comment at `run_manifest.py:58`. `active_version_and_hash` copies the JSON field `config_hash` (`:74`) and does not recompute the params hash.

No High issues.

## PACKET C-0234

`SweepTraceLogger.__init__` is the four-line initializer at `sweep_trace_logger.py:193-197`. It stores `run_id`, `instrument`, and two nulls.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/sweep_trace_logger.py:353-361` | `close` catches every `Exception` from `flush` or `close`, discards it, and sets `_fh` to `None`. The docstring says the call flushes and closes the file. `_emit_enveloped` logs its failure (`:350-351`). `close` does not. | A failed flush leaves `_fh` in place and the exception is logged. The handle becomes `None` only after `close` returns. | A handle whose `flush` raises `OSError`. After `close()`, `_fh` is `None` and no log line is written. Not executed. | Low | 90 | Log the error. Assign `_fh = None` only after `close()` returns. |

Need to see: none. `_emit_enveloped` documents the swallowed error (`:337`). `emit` already flushes each line (`:332`) before `close`.

No High issues.

## PACKET C-0235

The packet shows literal thresholds. The file reads `sweep_trace_params` through `_SW` (`sweep_trace_logger.py:38`). `configs/production/v2_htfcrt_2026_08.json:281-292` holds `neutral_quality` 0.5, bucket cuts 0.1 / 0.3 / 0.8, band cuts 0.3 / 0.5 / 0.7 / 0.85, penalty 0.05 with cap 0.5, and `expired_confidence_factor` 0.5. `tunables()` was not imported, so the live dict is unverified.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/sweep_trace_logger.py:58` and `:157-172` | The counter can mark 14 slots: 8 numerics, decision, two state strings, `expired`, and 2 implied cross flags. `_TRACE_REQUIRED_FIELDS` is 16. A fully filled `emit` therefore has `missing` 2, score 14/16, and penalty `2 * fallback_penalty_per_missing`. With the JSON value 0.05 that penalty is 0.10 and `meta_confidence` is 0.90. `emit` drops the third return (`:238`). | A call that supplies every field the counter knows yields score 1 and penalty 0. | `emit` with finite OHLC, `penetration_atr=0.4`, `decision="SWEEP_HIGH"`, both states set, `expired=False`. `fallback_penalty` is 0.10. Not executed. | Med | 93 | Set the required count to the number of slots the counter marks, or count the two missing slots. |
| 2 | `src/utils/sweep_trace_logger.py:163` | `decision` in `("NONE", "")` adds nothing to `present`. The expiry caller passes `decision="NONE"` as its label (`crt_constructor.py:441`) and the record stores that string (`sweep_trace_logger.py:300`). | The label `NONE` counts as present. An empty string stays missing. | The expiry `emit` in `crt_constructor.py:429-444` scores 13/16 and pays a third 0.05. Not executed. | Med | 91 | Count every non-empty `decision`, including `NONE`. |
| 3 | `src/utils/sweep_trace_logger.py:70-85` | The prose says the close retreated back inside the swept range. The formula is `(high-close)/(high-low)` or `(close-low)/(high-low)` on the candle. `range_high` and `range_low` are not arguments. A close that remains outside the swept level still returns a positive score. | The score is 0 when the close has not re-entered the swept side of `range_high` / `range_low`. | `cross_high=True`, range high 100, candle high 110, low 90, close 105. The result is 0.25 while the close is outside the range. Not executed. | Med | 84 | Pass the range bounds into `_close_rejection` and measure the close against the swept level. |
| 4 | `src/utils/sweep_trace_logger.py:109-117` | Each bucket test is `<`. A NaN fails every test and returns `EXTREME`. | A NaN penetration returns a non-intensity bucket. | `_sweep_quality_bucket(float("nan"))` returns `EXTREME`. Not executed. | Med | 95 | Return `WEAK` when the argument is not a finite number. |
| 5 | `src/utils/sweep_trace_logger.py:80-82` | When `cross_high` and `cross_low` are both true, the high branch returns and the low branch does not run. | A two-sided cross has a defined rule for which side is scored, and the record shows that side. | `cross_high=True`, `cross_low=True`, close equal to the low. The score uses `(high-close)/span`. Not executed. | Low | 88 | Score the side the caller selected, or store both sides. |
| 6 | `src/utils/sweep_trace_logger.py:169-171` and `:238` | `penetration_atr <= 0` appends `atr_missing` to a list `emit` discards. The numeric 0 stays in the present-count (`:162` says zero is present), so the penalty does not move. The module header (`:17`) says the fallback penalty increments for a missing ATR. The record's `unknowns` list does record `no_atr_available` (`:280-281`). | A non-positive ATR increases `fallback_penalty`, or the header stops saying that it does. | `penetration_atr=0` with every other field filled. `fallback_penalty` stays at the row-1 floor of 0.10. Not executed. | Low | 90 | Add the ATR gap to `fb` inside `_data_completeness`, or change the header sentence. |

Need to see: none for the counter. `atr_abs` at the caller (`crt_constructor.py:320` and `:428`) was read as a divisor. Whether that value is price-unit ATR on every engine path was not measured in this pass.

No High issues.

## PACKET C-0236

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/trade_logger.py:217-223` | `_write` logs any exception from the flat append and then always calls `_emit_enveloped`. The envelope docstring (`:227-229`) says the flat file is the source of truth. A failed flat write can still append the same record to `logs/trade_lifecycle.jsonl`. | The envelope append runs only after the flat append returns. | `TradeLogger(path=directory).log_entry(...)` with a directory path. The flat write logs an error and the lifecycle file gains an `ENTRY` line. Not executed. | Med | 93 | Return before `_emit_enveloped` when the flat write raises. |
| 2 | `src/utils/trade_logger.py:256-268` and `:219-220` | Every non-`None` value goes through `float()`. `True` becomes `1.0` and `False` becomes `0.0`. A NaN stays NaN. `json.dumps` writes the token `NaN`. | Booleans stay booleans. A NaN is stored as `null` or omitted, and the line is strict JSON. | `log_entry(..., features={"double_sweep": True, "disp_strength": float("nan")})`. The line contains `1.0` and `NaN`. Not executed. | Med | 90 | Convert with `isinstance(v, bool)` first. Use `allow_nan=False` and write `null` for non-finite floats. |
| 3 | `src/utils/trade_logger.py:235` | The envelope `instrument` is `record.get("instrument", "")`. `log_entry` sets `instrument`. `log_exit` (`:179-187`) builds a record with no `instrument` key, so an exit envelope stores `""`. | An exit envelope carries the instrument of the matching entry. | `log_exit("t1", 1.0, "TP2", 4)` writes an envelope whose `instrument` is `""`. Not executed. | Low | 94 | Pass `instrument` into `log_exit` and copy it onto the record. |

Need to see: none. The only `log_entry` call site read is `backtest_v2.py:4299-4316`. It passes `regime=""`. That empty regime is the caller's argument. `risk_pct` on the engine path is the fraction around 0.005 (`crt_engine_v2.py:2783-2789`), and `log_entry` stores that number.

No High issues.

STATUS: DONE
---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Semantic review of flow packets C-0229 and C-0232 through C-0236.
Decision/Output: Printed the six packet reviews. No repo file was edited and no command was run. High items: CRT path codes alias SHADOW_PENDING and EXPIRED, pattern hash reads `_regime` off the canonical vector, and a corrupt last-ran map is replaced.
Belief Update / ROI / Goal: Goal: keep review claims tied to source. Belief: those three behaviors are in the current files. Knowledge ROI: high. Action: persist this reply to `flow_review/handoff/outbox/T-grok-028.reply.md` when a later turn is allowed to write.
Open Questions: `tunables()` return values and every example were not executed.
Next Step: Write the reply file, then run the three High tests.
---

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl

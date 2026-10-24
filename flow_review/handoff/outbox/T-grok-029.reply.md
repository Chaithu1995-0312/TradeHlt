I'll read the handoff and follow it exactly: file reads and search only, no edits and no commands.The batch has six packets. I'll read the functions they point at, plus any caller or helper needed to judge a real mismatch.Runtime execution is unverified. No file was edited. Findings are from the packet text plus the source lines it cites.

## PACKET C-0237

The inferred chain `log_exit → log_rejection` is not in the source. `TradeLogger.log_exit` only builds an EXIT record and calls `_write`. `log_rejection` has no caller outside its own module wrapper. `BacktestRunner.run` calls `log_exit` at `backtest_v2.py:4374`, `:4439`, and `:4501`.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/trade_logger.py:184` | Stores `round(pnl_rr_net, 4)` and sets `win` from the unrounded value (`pnl_rr_net > 0`). | The stored R and `win` must agree. A row whose stored R is `0.0` must not be a win. | `pnl_rr_net=0.00004`. The JSONL line has `"pnl_rr_net": 0.0` and `"win": true`. | Low | 95 | Set `win` from the rounded value, or do not round before the comparison. |

`_write` (`trade_logger.py:217-222`) logs and swallows any write error, then still returns. The envelope path documents that fail-open (`:228-229`). That matches a logger that must not abort the run. Not a defect.

`_now_iso` (`:250-253`) writes a naive `closed_at` with no offset and uses aware UTC only when `closed_at` is omitted. Candle timestamps from `parse_ohlcv_timestamp` are naive (`ohlcv_schema.py:188`). The logger does not relabel them.

DOCUMENTATION GAP: the module usage at `trade_logger.py:57-58` calls `log_exit(trade_id, trade_record)`. The signature is `(trade_id, pnl_rr_net, exit_reason, duration_candles, closed_at=None)`. `log_index_writer.write_trade_index` says it is called from `TradeLogger.log_exit` (`log_index_writer.py:112`). `log_exit` has no instrument or run id and does not call it. `write_trade_index` has no callers.

Need to see: none.

No High issues.

## PACKET C-0238

`_cmp` is the nested function at `validation_contract.py:72`. These functions do not call each other. `classify_run_status` matches its docstring and `tests/harness/test_anti_hallucination.py:46-51`. `assert_summary_matches_manifest` skips a load-bearing key that the summary omits (`:44-45`). The testing plan (`docs/research-readiness/edge-research-platform-testing-plan.md:151-152`) says the helper fails when instrument, lens, or cost in the summary differ from the manifest. Omission is not a stated difference. Not a defect.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/validation_contract.py:84` | If `allow_network` is `False` and the manifest has no `network` key, `manifest.get("network", "none")` treats the run as `none` and records no violation. The next line fails closed: a missing `dry_run` is a violation when `allow_broker` is `False` (`:86`). | A missing `network` must not count as `none` when network is forbidden. Same rule as `dry_run`. | `validate_manifest_against_intent({}, {"allow_network": False})` returns `[]`. | Med | 82 | Compare `manifest.get("network")` with no default, so a missing key is a violation. |
| 2 | `src/utils/validation_contract.py:37` | `require_manifest` returns `json.loads(...)` with no check that the value is an object. The return type is `dict`. A present file of any JSON value satisfies the anti-H1 gate. | Refuse a file that is not a manifest object. | `run_manifest.json` containing `null` or `[]`. The call returns that value and does not raise `MissingManifestError`. | Med | 84 | After the parse, raise `MissingManifestError` unless the value is a `dict`. |

`load_intent_contract` (`:61-62`) is the omitted four-line helper. It is `json.loads` of the file text and does not check the shape.

Need to see: none.

No High issues.

## PACKET C-0239

`is_legacy_zone` is true if any of `center`, `radius`, `min_score` is present (`zone_schema_migrator.py:64-66`). `is_new_zone` is true if `mu`, `sigma`, `weights`, and `threshold` are all present (`:69-71`). `_validate_new_zone` requires non-empty equal-length lists (`:271-280`). The legacy arm of `migrate_zone` does not call it.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/zone_schema_migrator.py:131` | `center=[]` and `radius=[]` pass the `is None` checks. `n == 0` yields `mu`, `sigma`, and `weights` as `[]`. No `ZoneSchemaError`. `migrate_zone_registry` then writes that zone, sets `schema_version` to `"v2"`, and sets `migrated` true (`:234-240`). | Reject a legacy zone that cannot become a non-empty new zone. `_validate_new_zone` already calls an empty `mu` invalid. | `migrate_zone({"center": [], "radius": [], "min_score": 0.5})` returns `{"mu": [], "sigma": [], "weights": [], "threshold": 0.5}`. | High | 93 | Call `_validate_new_zone` on the built zone and let that error propagate. |
| 2 | `src/utils/zone_schema_migrator.py:222` | If every zone has the four new keys, and none has a legacy key, the file is returned and not validated. | An already-new registry must still pass `_validate_new_zone`, or the docstring's `ZoneSchemaError` claim is false. | `{"zones": [{"mu": [], "sigma": [], "weights": [], "threshold": 1}]}`. The call returns that dict and does not raise. | Med | 90 | Run `_validate_new_zone` on every zone before the early return. |
| 3 | `src/utils/zone_schema_migrator.py:97` | A zone that has both the four new keys and any legacy key is treated as already new and returned unchanged. `migrate_zone_registry` still sees `any_legacy`, rewrites the file, and replaces `registry_path + ".bak"` (`:229-231`). | Do not mark a contradictory zone migrated, and do not replace the original `.bak` with the already-rewritten file. | `{"mu": [9], "sigma": [9], "weights": [1], "threshold": 0.9, "center": [1], "radius": [0.2], "min_score": 0.4}`. Result keeps `mu == [9]`. A second file migrate overwrites the first `.bak`. | Med | 84 | If both detectors are true, raise, or strip the legacy keys and then validate. Take the backup only before the first successful rewrite. |
| 4 | `src/utils/zone_schema_migrator.py:122` | A tuple `center`, a `None` element, or a non-dict zone raises `TypeError`, `ValueError`, or `AttributeError`. `migrate_zone_list` only rewraps `ZoneSchemaError` (`:178-179`). | Those inputs are zones that cannot be migrated. The declared failure is `ZoneSchemaError`. | `{"center": (1.0, 2.0), "radius": (0.1, 0.1), "min_score": 0.5}` raises `TypeError` from `float((1.0, 2.0))`. | Med | 93 | Coerce `tuple` and other sequences, and catch conversion errors into `ZoneSchemaError`. Reject a non-dict before `.keys()`. |
| 5 | `src/utils/zone_schema_migrator.py:132` | Each weight is `round(1/n, 8)`. For `n=3` the three weights sum to `0.99999999`. The module header calls the map lossless and each weight `1/len(mu)`. | Use exact `1/n`, or set the last weight to `1 - sum(others)`, so a uniform vector still sums to 1. | `center=[0, 0, 0]`, `radius=[1, 1, 1]`, `min_score=0.5`. `sum(weights) != 1`. | Low | 86 | Drop the round, or repair the last component. |

Need to see: none. `is_legacy_zone`, `is_new_zone`, and `_NEW_REQUIRED_KEYS` were read.

High test (fails on current code):

```python
def test_empty_legacy_vectors_are_rejected():
    from utils.zone_schema_migrator import ZoneSchemaError, migrate_zone
    with pytest.raises(ZoneSchemaError):
        migrate_zone({"center": [], "radius": [], "min_score": 0.5})
```

## PACKET C-0240

`validate_zone_schema` raises `ZoneSchemaError` when `zones` is missing or an element fails `_validate_new_zone`. That is the function's own contract.

The only production caller that passes `zone_registry` is not on the engine path. `score_zone_cluster` (`zone_cluster_score.py:72`) calls `run_feature_cluster_similarity` with the default `zone_registry=None`, so the validation block is skipped. The one caller that passes a registry is `tests/Claude/test_L_schema_artifact_staleness.py:137-153`, which locks the fail-open: a bad registry returns `passed=True`, `score=0.5`, `valid=True`. That policy is stated at `feature_cluster_similarity.py:264-269` and pinned by the test. Not a defect in `validate_zone_schema`.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/zone_schema_migrator.py:271` | `_validate_new_zone` checks that `mu`, `sigma`, and `weights` are non-empty lists of equal length. It does not require the elements to be finite numbers. `float()` is applied only to `threshold` (`:283-288`). The docstring says a malformed field raises. | Reject a non-numeric or non-finite element. | `{"zones": [{"mu": ["x"], "sigma": [1], "weights": [1], "threshold": 0.5}]}`. `validate_zone_schema` returns `None`. | Med | 90 | `float()` each element and require `math.isfinite`. |
| 2 | `src/utils/zone_schema_migrator.py:306` | A zone that is not a dict hits `zone.keys()` inside `_validate_new_zone` and raises `AttributeError`. The wrapper only rewrites `ZoneSchemaError`. | Raise `ZoneSchemaError` for a non-dict element. | `{"zones": [None]}` raises `AttributeError`. | Low | 92 | If `not isinstance(zone, dict)`, raise `ZoneSchemaError` before the element check. |

Need to see: none.

No High issues.

## PACKET C-0028

No findings.

The packet body uses the literals `1.0`, `99.0`, and `1.0` for a missing `zone`, `rr`, and `confidence`. Source `clustering.py:51-53` and `:69-71` reads `replay_params.cluster_missing_zone`, `cluster_missing_rr`, and `cluster_missing_confidence`. `ACTIVE_VERSION` is `v2_htfcrt_2026_08`. That config's `replay_params` holds `1.0`, `99.0`, and `1.0` (`v2_htfcrt_2026_08.json:247-249`). With that config the predicates match the packet. `result == "LOSS"` matches `journal/schema.py` (`"WIN" | "LOSS" | "BREAKEVEN"`). The loss-rate numerator is the loss cluster, and the denominator repeats the same predicate over every trade, so the rate stays in `[0, 1]` for the four conditions this class emits. A non-numeric `zone` raises `ValueError` or `TypeError`. The function does not promise to skip a bad row.

Need to see: none. Runtime execution is unverified.

No High issues.

## PACKET C-0029

No findings.

`cagr` matches `BacktestMetrics._roi_block` (`backtest_v2.py:1893-1898`), including the `0.0` result when the span is not positive or `1 + total_return <= 0`. The year length is `365 * 24 * 60` on both sides. `sharpe` matches `PortfolioAnalytics.aggregate` (`portfolio_validation.py:141-147`): population variance, divide by `n`, not annualized, `0.0` when `n < 2` or variance is not positive. `recovery_factor` follows its own docstring: `0.0` when `max_drawdown_rr` is `0`. `percentile` is the same linear rank as `_v2_percentile` (`backtest_v2.py:1699-1709`) for `p` in `[0, 100]`. `qualify_interpreter._delta_metrics` calls `percentile` only at `50`.

A NaN in the R list makes `sharpe` return `0.0` because `var > 0` is false. The sidecar formula does the same. The oracle's stated job is that mirror.

Need to see: none. Runtime execution is unverified.

No High issues.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl

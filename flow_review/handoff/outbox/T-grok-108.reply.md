I will read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is six semantic reviews. I will read the functions each packet names and only the callers needed to judge behaviour.Reply file not written. This session cannot edit files or run code. Findings are from the packet text and from file reads. Packet line numbers are the ones printed in the packet. Anything that needed a run is marked unverified.

## PACKET A-0134

no findings

Need to see:
- `SystemState.pause`, `resume`, and `stop` are omitted as trivial. On disk they only set `paused` or `running` (`src/execution/loop.py:26-36`). They do not call each other or `ExecutionLoop.__init__`. The inferred chain is a call-graph artifact.
- No caller of `pause` was found by search. F-013 already records that this loop is orphaned. Not re-reported.

## PACKET A-0135

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/execution/loop.py:144-148 and src/portfolio/allocator.py:67-81 | A filled signal is appended to `state.positions`. `allocate` sizes from `ExposureTracker.total_risk()` and `positions()`. `PortfolioAllocator.open_position` is the tracker write (`allocator.py:117-119`). `_process_signal` never calls it, and the signal dict has no `trade_id`. `replay_allocator` does call `open_position` after `ALLOCATE` (`src/portfolio/replay.py:130-132`). Later signals in the same tick, and later ticks, still see the pre-loop book. | Each fill this loop treats as opened should be registered on that allocator before the next `allocate`, including the post-reduce risk. | `max_portfolio_risk=0.01`, `base_risk=0.008`, `max_per_trade=0.008`, empty tracker, two symbols in one `top_k`. Both return risk `0.008`. Combined `0.016`. | High | 88 | After a signal is accepted, call `allocator.open_position` with a `trade_id`, `symbol`, and the risk actually used. |
| 2 | src/execution/loop.py:196-207 | Only `SKIP` and `TIMEOUT_SKIP` return before execution. `REDUCE` scales `signal["risk"]`. Any other `action`, including a missing one, falls through. `trade_executor` is then called with the original `allocation` dict, whose `risk` is still the pre-reduce size. The file at line 203 multiplies `decision["factor"]` directly. The packet's `.get("factor", 0.5)` is gone there. The split between `signal["risk"]` and `allocation["risk"]` is the same. | An unrecognised action should skip. The size passed into the executor should be the reduced risk. | Override returns `{}` or `{"action": "HOLD"}`. Or `{"action": "REDUCE", "factor": 0.5}` with `allocation["risk"]=0.005`, and the executor sizes from its third argument. | Med | 90 | Treat an action outside `EXECUTE` / `REDUCE` as skip. Pass the scaled risk into the executor. |
| 3 | src/execution/loop.py:190-191 | `alert_manager.send` can reject the payload. `AlertManager` requires `symbol`, `action`, `confidence`, `rr`, and `risk` (`src/execution/alert_manager.py:25-74`) and returns `sent: False`. The loop discards that return and continues into override and execution. | A rejected alert should stop that signal the same way an allocator `REJECT` does. | `{"symbol": "EURUSD"}` after `allocate` returns `ALLOCATE`. `send` reports the missing `action`, `confidence`, and `rr`. The signal is still returned as executed. | Med | 92 | If `send` returns `sent: False`, return `None`. |
| 4 | src/execution/loop.py:117-122 and 144-148 | Any exception in the tick is logged and the loop continues. Signals already appended to `state.positions` stay there. The local list inside `_process_tick` is discarded, so `run`'s return value omits them. | A failed tick should not leave `state.positions` ahead of the returned book. | Two signals. The first returns. The second `trade_executor` raises. `state.positions` has the first signal. The list `run` returns does not. | Med | 86 | Append to `state.positions` only after the tick returns, or roll back rows added during the failed tick. |

Need to see:
- `?.scan`, `?.rank`, `?.classify`, and `?.send` were resolved far enough to judge `send`. Scanner and ranker bodies were not reviewed. No production `trade_executor` exists. Tests pass a `MagicMock` (`tests/test_execution_loop.py:183`).
- `risk_gate is None` and `override_handler is None` both skip those steps and still log `EXECUTED`. The class text calls Ultron the final authority (`loop.py:49-53`). The constructor types both as optional. Not filed. F-013 and F-073 are not re-reported.
- Paused ticks increment `tick` and still stop at `max_ticks`. `test_loop_paused_skips_processing` locks that. Not filed.
- `ConfigRouter.select_profile` returns a profile name. `__init__` raises if `DEFAULT` is absent (`config_router.py:78-81`). The executor receives that string as `config`.
- Runtime of the two-signal cap case: unverified (no command was run).

High test (fails on the current loop because both signals keep `0.008`):

```python
def test_loop_second_fill_counts_against_portfolio_cap():
    from execution.loop import ExecutionLoop
    from portfolio.allocator import PortfolioAllocator
    from portfolio.capital_policy import CapitalPolicy
    from portfolio.exposure_tracker import ExposureTracker

    policy = CapitalPolicy(
        max_portfolio_risk=0.01, max_per_trade=0.008, base_risk=0.008,
        high_exposure_threshold=1.0, high_correlation_threshold=1.0,
        confidence_boost_threshold=1.0,
    )
    alloc = PortfolioAllocator(
        exposure_tracker=ExposureTracker(),
        correlation_engine=type("C", (), {
            "max_correlation_with_existing": lambda self, symbol, existing: 0.0,
        })(),
        capital_policy=policy,
    )
    signals = [{"symbol": "AAA", "confidence": 0.5}, {"symbol": "BBB", "confidence": 0.5}]
    scanner = type("S", (), {"scan": lambda self: signals})()
    ranker = type("R", (), {"rank": lambda self, xs: xs})()
    pool = type("P", (), {"top_k": lambda self, xs, k=3: xs})()
    regime = type("G", (), {"classify": lambda self, s: "TRENDING"})()
    router = type("U", (), {"select_profile": lambda self, r: "SAFE"})()
    loop = ExecutionLoop(
        scanner, ranker, pool, regime, router, alloc,
        risk_gate=lambda s: {"allow": True}, max_ticks=1,
    )
    executed = loop.run()
    assert sum(s["risk"] for s in executed) <= 0.01 + 1e-12
```

## PACKET A-0136

no findings

Need to see:
- `timeout` and `reduce_factor` are stored with no range check. The effects are in packet A-0241 (`wait_for_decision`). Not filed again here.
- `input_fn or input` only replaces a missing callable. No falsy callable is used by the shown callers.

## PACKET A-0240

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/portfolio/correlation_engine.py:113-136 | `sym1 == sym2` is case-sensitive and runs before `.upper()`. The matrix stores only pairs with `i < j` (`_compute_matrix` 252-258), so a same-name pair is absent. The fallback then sees equal 3-letter prefixes and returns `_HIGH_CORR` (`0.8`). | The same instrument should return `1.0` after case folding. | `correlation("btcusdt", "BTCUSDT")`. | Med | 92 | Uppercase both names before the equality check, and return `1.0` when the folded names match. |
| 2 | src/portfolio/correlation_engine.py:255-256 | Overlap is `min(len)` on the tail of each close array. Rows are not joined on timestamp. `HistoricalFetcher.load` documents ascending `ts` (`historical_fetcher.py:311`). A weekend in one series and not the other shifts the paired dates. | Pair closes on the same date, then run Pearson on that overlap. | FX daily closes with no Saturday, crypto daily closes with Saturday, both ending Monday. Index `-2` is Friday against Sunday. | Med | 78 | Inner-join on the bar date, then call `_pearson` on the aligned tails. |
| 3 | src/portfolio/correlation_engine.py:233-239 and 257-258 | A non-finite close makes `mean` and `std` non-finite. `denom < 1e-10` is false for NaN, so `_pearson` returns NaN. NaN is stored because it is not `None`. `max_correlation > high_correlation_threshold` is false for NaN, so `compute_risk` skips the haircut. Numeric result unverified (no command was run). | A non-finite Pearson result should be `None` and take the logged fallback. | One close in either window is NaN. | Med | 84 | If `r` is not finite, return `None`. |
| 4 | src/portfolio/correlation_engine.py:211-221 | Freshness is `now - rows[-1].ts > max_staleness_days`. Active `portfolio.correlation.max_staleness_days` is `3` (`configs/production/v2_htfcrt_2026_08.json:910`). A Friday 00:00 UTC daily bar is older than 3 days on Monday afternoon, so `_load_closes` returns `None` and every pair falls through to the heuristic. The bar timestamp convention was not executed. | A normal weekend gap should stay inside the rolling path. | Newest bar `2026-10-23T00:00:00Z`, `end_dt` `2026-10-26T12:00:00Z`. | Med | 62 | Compare staleness to the last session close the calendar allows, or set the bound above a weekend plus one session. |
| 5 | src/portfolio/correlation_engine.py:111-112 | An empty name returns `0.0` before the heuristic. Any other unknown pair returns `_LOW_CORR` (`0.2`). | An unnamed symbol should use the same floor as an unknown pair. | `correlation("", "EURUSD")` returns `0.0`. `SignalPool._top_k_deduplicated` passes `symbol=""` when the key is missing (`signal_pool.py:73-76`). | Low | 95 | Fold empty names into the fallback instead of returning `0.0`. |

Need to see:
- Active `data_ingestion.pairs` is seven FX names (`v2_htfcrt_2026_08.json:1286-1294`). `inout.scanner.allowed_symbols` adds `BTCUSDT` and `ETHUSDT` (`:1155-1158`). `XAUUSD` is in neither list, so a gold pair never enters the rolling matrix and always uses the heuristic. That matches the documented fallback. Not filed.
- `lookback_days` is `20` and `min_observations` is `10` (`:907-909`). The row slice is long enough for `_pearson` when the fetch itself passed `min_obs`. Not filed.
- `_pearson` with population `np.std` (`ddof=0`) and divisor `len(a)` is the ordinary Pearson ratio. Not filed.
- Weekend staleness and the NaN comparison were not executed.

## PACKET A-0241

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/execution/override_handler.py:74-87 | The deadline is checked only before `_input_fn`. The default `input` blocks until a line arrives. A line that arrives after the deadline is still mapped through `_ACTIONS` and returned. | A read that outlives `timeout` should return `TIMEOUT_SKIP`, and a late `y` should not execute. | `timeout=1`, `_input_fn` sleeps 1.5s and returns `"y"`. The call waits out the sleep and returns `EXECUTE`. | High | 93 | Bound the read itself. After it returns, if `time.time() >= deadline`, return `TIMEOUT_SKIP`. |
| 2 | src/portfolio/capital_policy.py:96 | `signal.get("confidence", 0.0)` turns a missing key into `0.0`. A present `None` or a non-number is passed to `float(...)`, which raises. `allocate` does not catch that. `ExecutionLoop.run` then drops the whole tick. | A missing or non-numeric confidence should take one explicit path, with no boost and no exception. | `allocate({"symbol": "EURUSD", "confidence": None})`. | Med | 92 | Boost only when the value is a finite number in `[0, 1]`. Otherwise leave `base_risk` unchanged. |
| 3 | src/execution/override_handler.py:85 | `REDUCE` returns `self.reduce_factor` with no bounds. The loop multiplies that into `signal["risk"]` after the allocator cap. | `REDUCE` should scale risk by a factor in `(0, 1]`. | `OverrideHandler(reduce_factor=2)` and the operator answers `r`. Approved risk doubles. `reduce_factor=-1` flips the sign. | Med | 90 | Reject a `reduce_factor` outside `(0, 1]` in the constructor. |
| 4 | src/execution/override_handler.py:62-65 | A signal with no `symbol` returns `{"action": "TIMEOUT_SKIP", "factor": 1.0}` without waiting. The log text describes a skip. | The action token should be the skip token. The timeout token should mean the deadline fired. | `wait_for_decision({})`. | Low | 95 | Return `SKIP` for a missing symbol. |

Need to see:
- The prefix rule in `_heuristic_correlation` (`:272-273`) is documented as a preserved fallback. Collisions such as two unrelated names that share three letters were not given a spec, so they are not filed.
- `compute_risk` applies the confidence boost after the haircuts and then caps at `max_per_trade`. With the constructor defaults, `0.6 * 1.3` stays below `base_risk`. Not filed.
- The timeout test below was not executed.

High test (fails on the current handler because the late `y` becomes `EXECUTE`):

```python
def test_override_timeout_rejects_a_late_yes():
    import time
    from execution.override_handler import OverrideHandler

    def late(_prompt):
        time.sleep(1.5)
        return "y"

    started = time.time()
    out = OverrideHandler(timeout=1, input_fn=late).wait_for_decision({"symbol": "EURUSD"})
    assert out["action"] == "TIMEOUT_SKIP"
    assert time.time() - started < 1.3
```

## PACKET A-0303

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/strategies/base_strategy.py:46-51 in the packet (file 87-93) | A missing `capital_management` section raises `RuntimeError` and names `configs/production/v1_multi_2026_03.json`. `get_prod_section` reads the active file. `configs/production/ACTIVE_VERSION` is `v2_htfcrt_2026_08`. | The error should name the active config the loader actually reads. | Active file with `capital_management` removed. | Low | 95 | Name `ACTIVE_VERSION` in the message, or omit the filename. |
| 2 | src/strategies/base_strategy.py:120 in the packet (file 165) | The abstract `compute` docstring says the feature dict is 35-dim. `src/features/feature_schema.py:335-340` says schema `9.0` and 79 canonical names. | The contract should name the current canonical vector. | A caller that trusts the docstring and rejects a 79-key dict. | Low | 90 | Point the docstring at `CANONICAL_FEATURES` / schema 9.0. |
| 3 | src/strategies/base_strategy.py:179-188 in the packet (file 255-264) | `_calc_roi` returns `round((abs(tp - entry) * fill_fraction / entry) * 100, 2)`. The method docstring calls that a percentage of capital deployed. `capital_inr`, lot size, and margin are not inputs. `StrategyResult` documents the field as an ROI percent (`strategy_result.py:53-54`). | The docstring should match the price-move percent the function returns. | `entry=2650`, `tp=2676.5`, `fill_fraction=1` returns `1.0` for any account size. | Low | 86 | Describe the result as the percent price move, scaled by `fill_fraction`. |

Need to see:
- Stop construction is outside the listed functions. S01 through S09 call `_atr_price` before they turn ATR into a price distance (S01 at `s01_crt_wrapper.py:138`). Not filed against this packet.
- Active `instrument_specs.XAUUSD` has `contract_size`, `lot_step`, `lot_min`, and `lot_max` (`v2_htfcrt_2026_08.json:1266-1270`), which are `INSTRUMENT_SPEC_KEYS`. `__init__` then keeps a spec. `pip_value_per_lot` has no `XAUUSD` key (`:1232-1240`), so `_resolve_pip_value` would return `unknown_pair_pip_value` (`10.0`) on the legacy branch. That branch is the one `_get_lot_size` uses when `_spec` is `None` (file 190-200). `has_instrument_spec` was not executed.
- S01 passes its strategy section into `BaseStrategy.__init__` (`s01_crt_wrapper.py:84`). That object is stored on `self._cfg`. No method in `base_strategy.py` reads `self._cfg` afterward. Pip value, account capital, and the INR rate come from the import-time globals (file 108-117). Not filed, because pointing pip resolution at that dict would feed S01's strategy keys into the capital table.
- `_calc_roi` was not executed.

STATUS: DONE
checked: 2026-10-24

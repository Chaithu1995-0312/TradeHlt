reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0245

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** An authoritative selection contract would be needed to judge whether substring matching and selecting the first lexicographically sorted filename are inappropriate. Both behaviors are explicit in the supplied implementation; a requirement to select the newest or exclude archived files is **UNVERIFIED**.

**Pytest tests for High issues:** None.

## PACKET A-0247

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** An authoritative initialization contract would be needed to judge the initial `TRANSITIONAL_CHAOS` state and startup cooldown. Their being intentional or defective is **UNVERIFIED**.

**Source freshness:** The supplied constructor is stale relative to current source. Current `src/regime/market_state_cluster_engine.py:113–124` accepts optional constructor overrides and a `params` mapping, with configuration supplying omitted values. The packet’s constructor was reviewed as supplied.

**Pytest tests for High issues:** None.

## PACKET A-0248

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/regime/market_state_cluster_engine.py:208–256` (packet); module documentation at current line 23 | Without cluster statistics, substitutes neutral statistics and still scores every regime. Structural features can therefore select a regime other than `TRANSITIONAL_CHAOS`, with confidence zero. | **DOCUMENTATION GAP:** Establish whether missing statistics require `TRANSITIONAL_CHAOS` or permit structural classification. The module promises the former; the method documentation describes the latter. | With `cooldown_bars=0`, `cluster_stats=None`, and the complete feature mapping below, the packet formulas select `VOLATILE_REVERSAL`: score `0.825`, versus chaos `0.61`. This contradicts the module-level guarantee. | Med | 100% for the source contradiction; intended policy UNVERIFIED | Resolve the contract conflict, then align the documentation and implementation with the established policy. |

Example feature mapping, derived by reading the packet:

```text
volatility_ratio=2.5, sweep_detected=1, double_sweep=1,
break_of_structure=0, disp_strength=0, liquidity_distance=5,
liquidity_pressure_score=0.2, volume_spike=1, atr=0.001,
candles_since_sweep=0
```

**Need to see:** The authoritative missing-statistics policy. Current source retains the neutral-statistics scoring structure, but externalizes scoring parameters; the packet’s numerical example is not a verified execution against current configuration.

**Pytest tests for High issues:** None.

**Disposition:** DOCUMENTATION GAP.

## PACKET A-0249

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/regime/regime_classifier.py:79–91` | Increments the counter only when the raw classification differs from the retained regime; resets it whenever they agree. Consequently, stable elapsed candles do not consume the stated cooldown. | **DOCUMENTATION GAP:** Establish whether the rule is elapsed candles between switches, as the module/class documentation states, or consecutive disagreement calls, as implemented. | With `cooldown_candles=3`, classify `{"atr":0.3,"trend_score":0.4}` ten times, then `{"atr":0.3,"trend_score":0.85}`. The final call still returns `RANGING`, despite more than three elapsed candles since initialization. | Med | 100% for counter behavior; intended policy UNVERIFIED | Specify the temporal rule. If elapsed time is intended, advance the counter on each successful classification; otherwise document the disagreement requirement. |

**Need to see:** An authoritative cooldown contract. The existing tests cover repeated disagreement, which does not distinguish these policies. Their execution results are **UNVERIFIED**.

**Pytest tests for High issues:** None. The KNOWN S5/S6 item is not re-reported.

**Disposition:** DOCUMENTATION GAP.

## PACKET A-0238

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None for the supplied removal behavior. Reading the omitted `PortfolioAllocator.close_position` confirms that it delegates removal and declares a `None` return. Discarding the removed position therefore does not establish a return-contract violation.

**Pytest tests for High issues:** None.

## PACKET A-0242

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** An authoritative admission contract would be needed to judge missing, negative, or nonfinite risk values. The supplied functions explicitly implement replacement by `trade_id` and aggregation by symbol; duplicate replacement alone is not a defect.

**Scope:** Although the packet names `replay_allocator` as its root, its reviewable code consists of the listed `ExposureTracker` methods. No separate replay implementation finding is asserted.

**Pytest tests for High issues:** None.

All six packets were reviewed using file reading and search only. No files were changed, and no tests or scripts were run. Runtime outcomes, test results, and script-based semantic grounding remain **UNVERIFIED**.

STATUS: DONE
checked: 2026-10-26

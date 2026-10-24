I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file is longer than the first read. I'll continue from where it stopped and review each packet in order.Six packets are in scope. I'll read the cited source around each function so the review stays on logic, not on the packet excerpt alone.## PACKET B-0310

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. Causality (`multi_tp_walk.py:335-355` passes completed-bar `mfe` / `bars_elapsed` before reading the current bar; `same_bar_update` is the separate band arm) and ATR unit (`exit_geometry_scan.py:289` passes `atr_abs`; `RatchetATR` compares that to price-unit `mfe`) were read in source. `tighten_only` (`stop_policy.py:89-97`) is the central clamp the spec names.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0311

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. The twelve `default_policy_grid()` names are unique. `production` is added by `stage_sweep` beside this list (`exit_geometry_scan.py:296-298`), matching the comment at `stop_policy.py:243-245`.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0312

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. `forward_walk` (`forward_walk.py:208-236`, default `adverse_fill=None`) sets `time_to_tp` on the same bar as an `SL_HIT` and fills a fixed stop at `-1R`, which matches `detect_p1` and `EXPECTED_SL_RR`. `duration = i + 1` matches `census_entry`'s `j = duration_candles - 1`. `net_rr` (`exit_grid.py:41-54`) walks the same entry filter and the same `forward_walk` call; the census stays gross on purpose.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0313

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/path/ambiguity_census.py:240-250` | Every instrument cell is added into `tot_sig`, `tot_p1`, and `swings`. `instruments_powered` is only a counter. `max_bias_R = rate * mean(swings)` still includes cells with `power != "POWERED"`. `stop_gate` (`:281-286`) then verdicts on that number. | Frozen rule (function docstring `:225-226`, file comment `:67-68`, pre-registration E-001 item 2): `n_p1 < 30` cells are reported and excluded from the pooled bias claim. With no powered cell, `max_bias_R` is null and the gate is `INSUFFICIENT`. `ambiguity_rate` stays the all-instrument total (`test_pooling_uses_totals_not_mean_of_rates` locks `1/201`). | One instrument, `n_signals=100`, `n_p1=20`, `mean_r_swing=3.0`, `power="INSUFFICIENT"`. Code sets `max_bias_R=0.6` and `stop_gate` returns `PROCEED_TO_0B` (threshold `0.05`). | High | 90 | Build `max_bias_R` only from `power=="POWERED"` cells. If none have a swing, store `None`. |
| 2 | `src/research/path/ambiguity_census.py:242-250` | `mean_r_swing` is the unweighted mean of per-instrument means. `max_bias_R` multiplies the signal-weighted rate by that unweighted mean. | Frozen metric: `max_bias_R = ambiguity_rate × mean(per_event_r_swing)`. Pooled, that mean is `sum(n_p1 * mean_i) / sum(n_p1)` over the cells that enter the claim. | POWERED `BIG`: `n_signals=2000`, `n_p1=1000`, `mean_r_swing=0.5`. POWERED `SMALL`: `n_signals=10000`, `n_p1=30`, `mean_r_swing=3.0`. Event-weighted bias `= 590/12000 = 0.0491667` (`CLOSE_PROGRAM`). Code bias `= (1030/12000) * 1.75 = 0.150208` (`PROCEED_TO_0B`). | High | 88 | Weight each instrument mean by `n_p1` before multiplying by the powered rate. |
| 3 | `src/research/path/ambiguity_census.py:377` and `:390` | Pending scan uses `candles[i+1 : i+1+max_forward]`, then `future[:entry_ttl]`. The pending window is `min(max_forward, entry_ttl)`. | `forward_walk_oco` (`forward_walk.py:305-327`) scans `entry_ttl` bars of the future it is given. `max_forward` applies only to the post-fill walk (`:358`). The comment at `ambiguity_census.py:386` says this re-scan matches that pending phase. | `max_forward=5`, `entry_ttl=12`, first edge touch on future index `7`. Kernel: fill. Census: that bar is outside the slice, so the straddle is counted `n_ttl_expired` and cannot become P2 or P3. | Med | 86 | Slice the pending scan to `entry_ttl` bars from `i+1`, and apply `max_forward` only after the fill, as the kernel does. |

Need to see: none. `scripts/research/path_ambiguity_census.py:main` calls `pool_census`, `stop_gate`, and `overlap_census`. It does not call `oco_census`. `overlap_census` (`:319-357`) keeps P1 and `same_bar_conflict` as separate counters.

Runtime: UNVERIFIED (no interpreter run). The two pool examples are direct arithmetic on the source formula.

```python
def test_pooled_bias_excludes_insufficient_cells():
    per = {"SMALL": {"1.0x2.0": {
        "n_signals": 100, "n_p1": 20, "mean_r_swing": 3.0,
        "power": "INSUFFICIENT", "max_bias_R": 0.6,
    }}}
    cell = pool_census(per, [1.0], [2.0])["1.0x2.0"]
    assert cell["ambiguity_rate"] == pytest.approx(0.2, abs=1e-6)
    assert cell["max_bias_R"] is None
    assert stop_gate({"1.0x2.0": cell})["verdict"] == "INSUFFICIENT"


def test_pooled_mean_swing_is_event_weighted_across_powered_cells():
    per = {
        "BIG": {"1.0x2.0": {"n_signals": 2000, "n_p1": 1000,
                            "mean_r_swing": 0.5, "power": "POWERED"}},
        "SMALL": {"1.0x2.0": {"n_signals": 10000, "n_p1": 30,
                              "mean_r_swing": 3.0, "power": "POWERED"}},
    }
    cell = pool_census(per, [1.0], [2.0])["1.0x2.0"]
    weighted = (1000 * 0.5 + 30 * 3.0) / 1030
    rate = 1030 / 12000
    assert cell["mean_r_swing"] == pytest.approx(round(weighted, 6))
    assert cell["max_bias_R"] == pytest.approx(round(rate * weighted, 6))
    assert cell["max_bias_R"] < 0.05
```

## PACKET B-0248

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. `sign` matches the shared `>` / `<` / `0` / `None` classifier (`stats.py:98-106` and `_orig_sign` in `tests/research/test_mc_kit.py:162-169`).

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0247

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/k23_table/table.py:239` | Each shuffle appends `(dd["bh"] & (dd["S1_lo"] > 0)).sum()`. The returned `mean_bh_passes`, `share_zero`, and `max` are counts of that conjunction. | Pre-registration §8.2 and the docstring at `:223`: count BH passes (`bh` true at `q=0.05`). `S1_lo` is the minimum of the two schemes' 2.5th percentiles (`:141`); `S1_p` is the maximum of the two tail probabilities (`:146`) and is what `bh_pass` sees (`discovery_table:175`). Those two reductions diverge, so a BH reject can have `S1_lo <= 0`. | One eligible cell. Scheme A: 2.5th percentile `0.20`, tail `p≈0.0105`. Scheme B: 2.5th percentile `-0.05`, tail `p≈0.0305`. Then `S1_lo=-0.05`, `S1_p≈0.0305`, `bh` is true, and this line records `0`. The frozen halt rule sees `1` BH pass. Under-counting makes `mean_bh_passes <= 0.05 * n_eligible` and `share_zero >= 0.95` easier to satisfy, so the halt does not fire. | High | 86 | Count `int(dd["bh"].sum())`. Keep `S1_lo > 0` on the INFORMATION tier (`assign_tiers:190`), which is a different count. |

Need to see: none. A repo search finds no caller of `permutation_gate` outside its definition. The frozen halt threshold is in `docs/implementation_plan/k23-table-preregistration-2026-09-25.md` §8.2, not in this function. `_boot`'s reported CI is the lower of the two 2.5th percentiles and its reported `p` is the larger of the two tails (`:141-146`), which matches §6.

Runtime: UNVERIFIED (no interpreter run). The scheme-A/scheme-B split follows the source reductions and was not executed.

```python
def test_permutation_gate_counts_bh_passes(monkeypatch):
    import research.k23_table.table as tbl
    state = np.array([0, 0, 1, 1])
    bars = np.arange(4)
    part = tbl.Partition(bars, state, code=0)
    y = {"long": np.zeros(4), "short": np.zeros(4)}
    valid = {"long": np.ones(4, dtype=bool), "short": np.ones(4, dtype=bool)}
    cells = [{"h": 1, "bin": "a", "dir": "long", "mask": np.ones(4, dtype=bool)}]
    monkeypatch.setattr(
        tbl, "discovery_table",
        lambda *a, **k: pd.DataFrame({"bh": [True], "S1_lo": [-0.05]}),
    )
    out = tbl.permutation_gate(part, cells, y, valid, state, n_perm=1)
    assert out["mean_bh_passes"] == 1.0
    assert out["max"] == 1
    assert out["share_zero"] == 0.0
```

STATUS: DONE
checked: 2026-10-24

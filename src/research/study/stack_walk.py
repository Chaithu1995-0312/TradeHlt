"""stack_walk: engine events of every stack timeframe walked as entries (layer L3).

For each of W1 D1 H4 H1 M15 the engine's events (`stack_engine.run_engine`) become `EntryUnit`s
(`research.state_entry.extract`), are walked with the production two-target kernel and the measured
cost model (`research.state_entry.walk`, `execution.primitives.costs`) and are evaluated per timeframe
(`research.state_entry.evaluate`). Nothing is re-implemented: this module only wires the per-timeframe
bars and events into those functions and writes the run's outputs.

Contract: the new stack contract id is a DRAFT placeholder (owner names and seals it). Until it is sealed
the outputs are descriptive only (`economic_claims_allowed: false`). The 70/30 split, N_MIN 30 and BH q 0.10
are the sealed M15 contract's. Horizons (V2, owner 2026-11-24 "Both"): the sealed M15 horizons as the same
wall-clock span in each timeframe's bars (`horizons_for`); V1 counted them in each timeframe's own bars,
which put D1's 480 at 480 days. Two choices were
CONFIRMED by the owner 2026-11-23 (still part of the unsealed draft contract): the embargo is the M15 contract's 1-day gap in each timeframe's bars
(`embargo_bars_for`), and the BH family is ONE family pooled across all five timeframes, so a cell is
corrected for every test in the stack, not only its own timeframe's. Horizons longer than a short series
are dropped and counted. Every drop is counted (extract counts, walk drops); none is silent.

Outputs under `<run>/entry_walk/`: `rows.csv` (all timeframes, `timeframe` column), `metrics.json`
(per-timeframe evaluate result), `population_fingerprint.json`.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from research.study.timeframe_stack import STACK

CONTRACT_ID_DRAFT = "MC-STATEENTRY-STACK-XAUUSD-V4"       # placeholder: owner names and seals it
OUT_DIR = "entry_walk"
ENGINES_FILE = "engines.json"                              # {tf: bars_path, events_path}: read by stack_pooled

# The stack contract's exit object (audit 2026-11-25 C1/C2/M2, owner "fix research walker" 2026-11-26).
# The stack contract is an unsealed DRAFT, so it declares its own basis; the SEALED MC-STATEENTRY-XAUUSD-
# M15-V1 keeps `walk.PRIMARY_ARM` (close_only) and its own geometry/cost (scripts/research/state_entry_walk.py).
#   arm       sl_first: a resting broker stop, real high/low, stop first on a spanning bar, an opening gap
#             fills at the open (the close_only arm let a stop fill past -1R at a close: -9.84R seen)
#   target    TP2 only: the TP1 partial is read through `core.position_sizing.tp1_fraction_from_execution_
#             planner`, which is 0 when the partial is off (it is off in every config, `require_tp2_final`)
#   cost      the ACTIVE config's measured cost block, overnight swap included (`cost_model`), charged per
#             rollover crossed (`walk.swap_nights`, the backtest ledger's rule)
STACK_ARM = "sl_first"


def geometry(version: str | None = None):
    """The production trade geometry from the ACTIVE config, or from ``version`` when given (as
    `scripts/research/state_entry_walk.py`), with the TP1 share the ledger uses (0 when the partial is
    off: TP2 is the only target)."""
    from config_layer.production_config import get_prod_section
    from core.position_sizing import require_tp2_final, tp1_fraction_from_execution_planner
    from research.state_entry.walk import Geometry

    crt = get_prod_section("crt_engine", version=version)
    planner = get_prod_section("execution_planner", version=version)
    require_tp2_final(planner, consumer="research.study.stack_walk.geometry")
    return Geometry(
        sl_atr_buffer=float(crt["sl_atr_buffer"]),
        tp1_mult=float(crt["tp1_atr_multiplier"]),
        tp2_mult=float(crt["tp2_atr_multiplier"]),
        fixed_sl_atr_mult=float(get_prod_section("sl_tp_comparison", version=version)["legacy_sl_atr_mult"]),
        partial_fraction=tp1_fraction_from_execution_planner(planner, consumer="research.study.stack_walk.geometry"))


def cost_model(instrument: str = "XAUUSD", version: str | None = None):
    """The ACTIVE config's (or ``version``'s) measured round-trip cost block for ``instrument`` (swap
    included), strict."""
    from config_layer.production_config import get_prod_section
    from execution.primitives.costs import ComponentCostModel

    block = get_prod_section("instrument_specs", version=version)[instrument]["round_trip_cost"]
    return ComponentCostModel.from_spec_block(block, instrument=instrument)


def calendar(instrument: str = "XAUUSD"):
    from features.market_calendar import calendar_for_instrument
    return calendar_for_instrument(instrument)


def embargo_bars_for(tf: str) -> int:
    """The sealed M15 embargo (96 bars = 1 day) as the same wall-clock gap in `tf` bars, at least 1:
    M15 96, H1 24, H4 6, D1 1, W1 1. A bar-count embargo would put D1's gap at 96 days and W1's at
    ~1.8 years, past the end of a 3-month window (2026-11-23 review, issue 1)."""
    import math

    from data_ingestion.dataset_integrity import _TF_MINUTES
    from research.state_entry.evaluate import EMBARGO_BARS

    gap_minutes = EMBARGO_BARS * _TF_MINUTES["M15"]
    return max(1, math.ceil(gap_minutes / _TF_MINUTES[tf]))


def horizons_for(tf: str) -> tuple[int, ...]:
    """The sealed M15 horizons (4..480 M15 bars = 1 h .. 5 days) as the same wall-clock span in `tf` bars,
    rounded up, at least 1, duplicates merged (V2, owner 2026-11-24): M15 4 8 16 40 96 192 480;
    H1 1 2 4 10 24 48 120; H4 1 3 6 12 30; D1 1 2 5; W1 1. The rule is `embargo_bars_for`'s."""
    import math

    from data_ingestion.dataset_integrity import _TF_MINUTES
    from research.state_entry.walk import HORIZONS

    return tuple(sorted({max(1, math.ceil(h * _TF_MINUTES["M15"] / _TF_MINUTES[tf])) for h in HORIZONS}))


def extend_with(tf: str, candles: list, forward: list) -> list:
    """`candles` followed by the `forward` candles after its last bar (V2: a train entry walks on into later
    train bars). Every forward candle at a timestamp `candles` also holds must agree on OHLC, except the
    FIRST bar of either series: `research.resample` keeps a leading partial bucket and drops only the
    trailing one, so a series' first higher-timeframe bar can be partial (W1's own bars start 26 weeks
    earlier than the joined M15, so the forward series' first week is partial there). A partial first
    forward bar is never appended. Disagreement raises; nothing is mixed silently."""
    if not candles:                               # no own bar, no entry to walk
        return []
    if not forward:
        return list(candles)
    by = {c.timestamp: c for c in forward[1:]}
    for c in candles[1:]:
        f = by.get(c.timestamp)
        if f is not None and (f.open, f.high, f.low, f.close) != (c.open, c.high, c.low, c.close):
            raise ValueError(f"stack_walk: {tf} bar {c.timestamp} differs between the window and the forward bars")
    last = candles[-1].timestamp
    if forward[0].timestamp > last:
        raise ValueError(f"stack_walk: {tf} forward bars start after the window's last bar (a gap)")
    return list(candles) + [c for c in forward if c.timestamp > last]


def walk_timeframe(tf: str, bars_path, events_path, instrument: str, g, cost, *, forward: list | None = None,
                   cost_rules=None):
    """One timeframe: bars + engine events -> (rows, bars, units, extract counts, walk drops).
    `forward` (V2 pooled train only): candles of this timeframe after the window, see `extend_with`;
    the returned bars then include them, and entry rows still index the window's own bars.
    `cost_rules` (`research.study.cost_rules.CostRules.for_version`): the version's research cost rules,
    passed to `walk_all`; None = the version declares none."""
    from research.state_entry.extract import bars_from_candles, extract_units, load_events
    from research.state_entry.walk import walk_all
    from runtime.backtest_v2 import CandleLoader

    candles = list(CandleLoader(str(bars_path), instrument, timeframe=tf).stream())
    if forward:
        candles = extend_with(tf, candles, forward)
    bars = bars_from_candles(candles)
    if events_path is None:                       # NO_SWEEP_IN_HISTORY: engine not run, nothing to extract
        return [], bars, [], {"no_sweep_in_history": 1}, {}
    units, ext_counts = extract_units(load_events(Path(events_path)), bars)
    rows, drops = walk_all(units, bars, g, cost, horizons=horizons_for(tf), calendar=calendar(instrument),
                           cost_rules=cost_rules)
    for r in rows:
        r["timeframe"] = tf
    return rows, bars, units, ext_counts, drops


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def walk_stack(run_dir: Path, engines: dict, instrument: str, version: str | None = None) -> dict:
    """Walk and evaluate every timeframe in `engines` ({tf: stack_engine.run_engine result}).
    Raises when a timeframe of STACK is missing (no partial stack). Returns a small summary.
    `version` (None = ACTIVE): the config version whose geometry, cost block and research cost rules
    (`research_cost_rules`, optional) the walk uses."""
    if instrument != "XAUUSD":
        raise ValueError(f"stack_walk: the measured cost model is XAUUSD only, got {instrument!r}")
    missing = [tf for tf in STACK if tf not in engines]
    if missing:
        raise ValueError(f"stack_walk: no engine result for {missing}; a partial stack is never walked")
    from config_layer.production_config import get_active_version
    from research.evidence.context_attribution import benjamini_hochberg
    from research.state_entry.evaluate import BH_Q, evaluate, train_family

    from research.study.cost_rules import CostRules

    g, cost, cal = geometry(version), cost_model(instrument, version), calendar(instrument)
    rules = CostRules.for_version(version)
    all_rows: list[dict] = []
    per_tf: dict[str, tuple] = {}
    finger: dict[str, dict] = {}
    pooled: dict[tuple, float] = {}
    for tf in STACK:
        res = engines[tf]
        rows, bars, units, ext_counts, drops = walk_timeframe(tf, res["bars_path"], res["events_path"],
                                                              instrument, g, cost, cost_rules=rules)
        all_rows.extend(rows)
        emb = embargo_bars_for(tf)
        per_tf[tf] = (rows, bars, emb)
        pooled.update({(tf, *k): p for k, p in train_family(rows, len(bars), embargo_bars=emb,
                                                             arm=STACK_ARM).items()})
        finger[tf] = {"status": res.get("status", "OK"), "bars": len(bars), "bars_sha256": _sha(Path(res["bars_path"])),
                      "events_sha256": _sha(Path(res["events_path"])) if res["events_path"] else None,
                      "n_units": len(units),
                      "embargo_bars": emb, "horizons": list(horizons_for(tf)),
                      "extract_counts": ext_counts, "walk_drops": drops,
                      "n_rows": len(rows)}
    survive = benjamini_hochberg(pooled, q=BH_Q)                 # ONE family across all five timeframes
    metrics: dict[str, dict] = {}
    for tf in STACK:
        rows, bars, emb = per_tf[tf]
        mine = {k[1:]: v for k, v in survive.items() if k[0] == tf}
        metrics[tf] = evaluate(rows, bars, g, cost, embargo_bars=emb, survive=mine,
                               family_scope=f"stack_pooled:{len(pooled)}", arm=STACK_ARM, calendar=cal)
    out = Path(run_dir) / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    if all_rows:
        with open(out / "rows.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
            w.writeheader()
            w.writerows(all_rows)
    else:
        (out / "rows.csv").write_text("", encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    (out / ENGINES_FILE).write_text(json.dumps({tf: {"bars_path": engines[tf]["bars_path"],
                                                     "events_path": engines[tf]["events_path"],
                                                     "status": engines[tf].get("status", "OK")} for tf in STACK},
                                               indent=2), encoding="utf-8")
    (out / "population_fingerprint.json").write_text(json.dumps({
        "contract_id_draft": CONTRACT_ID_DRAFT, "economic_claims_allowed": False,
        "bh_family": {"scope": "pooled_across_stack", "size": len(pooled), "q": BH_Q,
                      "survivors": sum(1 for v in survive.values() if v)},
        "active_version": get_active_version(), "walked_version": version or get_active_version(),
        "research_cost_rules": rules.__dict__ if rules is not None else None,
        "geometry": g.__dict__, "arm": STACK_ARM,
        "swap": "charged per rollover (walk.swap_nights)",
        "cost_model": cost.provenance(),                       # ComponentCostModel; no fallback
        "timeframes": finger}, indent=2, default=str), encoding="utf-8")
    return {"contract_id_draft": CONTRACT_ID_DRAFT, "rows": len(all_rows),
            "units": {tf: finger[tf]["n_units"] for tf in STACK},
            "verdicts": {tf: metrics[tf]["verdict_counts"] for tf in STACK},
            "files": [f"{OUT_DIR}/rows.csv", f"{OUT_DIR}/metrics.json", f"{OUT_DIR}/population_fingerprint.json",
                      f"{OUT_DIR}/{ENGINES_FILE}"]}

"""stack_pooled: option-B train/holdout contract for the five-timeframe stack (owner ruling 2026-11-23).

Rule (owner-approved layout, 2026-11-23 chat "Approved both"):
- TRAIN: several back-to-back study windows, each at most 3 months, each run through the whole stack
  (`scripts/research/timeframe_stack.py`). Their entry rows are POOLED per timeframe; only rows whose entry
  bar lies inside the window's declared start..end count, so the warmup bars a window pulls back never
  count twice. Train cells (entry_kind x direction x geometry x horizon, per timeframe) with n >= N_MIN form
  ONE BH family (q 0.10) across all five timeframes. The train result is FROZEN: rows hash, family, survivors.
- GAP: the holdout window starts at least one full calendar day after the last train window ends.
  V2 (owner 2026-11-24, "Both"): a train entry walks on past its window's end into the LATER TRAIN bars
  (`forward_candles`: the train runs' M15 bars joined, identical where they overlap, projected by the one
  merging authority `research.resample`), cut at the day before the holdout start (`train_cutoff`), so no
  train outcome reaches into the holdout. V1 walked each row only on its own window's bars. Each row
  records `walk_end_ts` (the last bar its horizon spans) so a cross-validation can purge rows whose
  outcome overlaps a held-out window. Horizons are wall-clock (`stack_walk.horizons_for`).
- HOLDOUT: one later window, reserved at freeze time, run ONCE (one claim file per contract, created
  exclusively; a second holdout run is refused). Verdicts follow `evaluate_split` on the frozen train rows,
  the frozen survivors and the holdout rows; the random-entry control draws from the holdout window only.
Constants (N_MIN 30, q 0.10, horizons, controls) are the sealed M15 contract's (`research.state_entry`).
Information only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from research.study.timeframe_stack import STACK

# V2 (2026-11-24): wall-clock horizons + train walks into later train bars. V1's freeze stays where it is,
# unclaimed and superseded; this id cannot claim it.
# V3 (2026-11-26, owner "Re-run it"): the audit-fixed exit basis (`stack_walk.STACK_ARM` resting stop, TP2
# only, config cost with overnight swap). V2's freeze likewise stays, unclaimed and superseded.
# V4 (2026-11-26, owner "Yes, do the fix"): W1 lead-in 78 weeks + D1 lead-in 26 weeks
# (`timeframe_stack.LEAD_IN_WEEKS`) on the corpus data/mt5/XAUUSD_M15_spread_20261126 (from 2023-05-01), so
# W1 and D1 have feature rows in every train window. V3's freeze stays, unclaimed and superseded.
CONTRACT_ID = "MC-STATEENTRY-STACK-XAUUSD-V4"
CLAIM_ROOT = Path("results/studies/stack_pooled_claims")
FREEZE_NAME = "train_freeze.json"
CLAIM_NAME = "holdout_claim.json"
MIN_GAP_DAYS = 2              # holdout start - last train end >= 2 calendar dates = one full day between


class PooledContractError(ValueError):
    """A train/holdout step that would break the option-B rule. Nothing is written."""


def _utc(ts) -> datetime:
    ts = ts if isinstance(ts, datetime) else datetime.fromisoformat(str(ts))
    return ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)


def _in_window(rows: list, bars, start: date, end: date) -> list:
    """Rows whose entry bar is inside [start, end] (UTC dates, inclusive)."""
    return [r for r in rows if start <= _utc(bars[r["entry_row"]].timestamp).date() <= end]


def _rows_sha(per_tf: dict) -> str:
    blob = json.dumps({tf: sorted(per_tf[tf], key=lambda r: json.dumps(r, sort_keys=True, default=str))
                       for tf in STACK}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def train_cutoff(holdout_start: date) -> date:
    """The last UTC date a train walk may reach: the day before the holdout starts."""
    return holdout_start - timedelta(days=1)


def forward_candles(engines_files: list, instrument: str, cutoff: date) -> dict:
    """{tf: candles} of the whole train span: every run's recorded M15 bars joined by timestamp (they must
    agree where windows overlap, and consecutive runs must overlap, so there is no gap), cut at `cutoff`
    (UTC date, inclusive), then projected to each higher timeframe by `research.resample` with the
    instrument's calendar (the projection `timeframe_stack` used; the trailing partial bucket is dropped)."""
    from features.market_calendar import calendar_for_instrument
    from research.resample import resample
    from runtime.backtest_v2 import CandleLoader

    m15: dict = {}
    spans = []
    for f in engines_files:
        eng = json.loads(Path(f).read_text(encoding="utf-8"))
        cs = list(CandleLoader(str(eng["M15"]["bars_path"]), instrument, timeframe="M15").stream())
        for c in cs:
            o = m15.get(c.timestamp)
            if o is not None and (o.open, o.high, o.low, o.close) != (c.open, c.high, c.low, c.close):
                raise PooledContractError(f"train runs disagree on the M15 bar {c.timestamp}")
            m15[c.timestamp] = c
        spans.append((cs[0].timestamp, cs[-1].timestamp))
    spans.sort()
    for (_, a_end), (b_start, _) in zip(spans, spans[1:]):
        if b_start > a_end:
            raise PooledContractError(f"train M15 bars have a gap between {a_end} and {b_start}")
    series = [m15[t] for t in sorted(m15) if _utc(t).date() <= cutoff]
    cal = calendar_for_instrument(instrument)
    return {tf: (series if tf == "M15" else resample(series, tf, cal)) for tf in STACK}


def load_window_rows(engines_file: Path, start: date, end: date, instrument: str, *,
                     forward: dict | None = None, version: str | None = None) -> dict:
    """{tf: (rows inside the window, bars)} rebuilt from a stack run's recorded bars + events (deterministic).
    `forward` ({tf: candles}, `forward_candles`) lets the walk run on past the window end; bars then include
    those later bars. Every row gets `walk_end_ts`, the last bar its horizon spans. `version` (None = ACTIVE):
    the config version whose geometry, cost block and optional `research_cost_rules` the walk uses."""
    from research.study.cost_rules import CostRules
    from research.study.stack_walk import cost_model, geometry, walk_timeframe

    eng = json.loads(Path(engines_file).read_text(encoding="utf-8"))
    missing = [tf for tf in STACK if tf not in eng]
    if missing:
        raise PooledContractError(f"{engines_file}: no engine record for {missing}")
    g, cost, rules = geometry(version), cost_model(instrument, version), CostRules.for_version(version)
    out = {}
    for tf in STACK:
        try:
            rows, bars, *_ = walk_timeframe(tf, eng[tf]["bars_path"], eng[tf]["events_path"], instrument, g, cost,
                                            forward=(forward or {}).get(tf), cost_rules=rules)
        except ValueError as exc:
            raise PooledContractError(str(exc)) from exc
        rows = _in_window(rows, bars, start, end)
        for r in rows:
            r["walk_end_ts"] = str(bars[r["entry_row"] + r["horizon"]].timestamp)
        out[tf] = (rows, bars)
    return out


def _train_runs(run_dirs: list) -> list:
    runs = []
    for d in run_dirs:
        d = Path(d)
        m = json.loads((d / "study_manifest.json").read_text(encoding="utf-8"))
        if m["status"] != "COMPLETED" or m["study"]["study_id"] != "timeframe_stack":
            raise PooledContractError(f"{d}: not a COMPLETED timeframe_stack run")
        w = m["source"]["window"]
        runs.append({"dir": d, "run_id": m["run_id"], "start": date.fromisoformat(w["start"]),
                     "end": date.fromisoformat(w["end"]), "corpus_sha256": m["source"]["sha256"],
                     "active_version": m["provenance"].get("ACTIVE_VERSION")})
    runs.sort(key=lambda r: r["start"])
    for a, b in zip(runs, runs[1:]):
        if b["start"] <= a["end"]:
            raise PooledContractError(f"train windows overlap: {a['start']}..{a['end']} and {b['start']}..{b['end']}")
    for key in ("corpus_sha256", "active_version"):
        if len({r[key] for r in runs}) != 1:
            raise PooledContractError(f"train runs differ in {key}: {sorted({str(r[key]) for r in runs})}")
    return runs


def _pooled_train(runs: list, instrument: str, holdout_start: date) -> dict:
    files = [Path(r["dir"]) / "entry_walk" / "engines.json" for r in runs]
    forward = forward_candles(files, instrument, train_cutoff(holdout_start))
    pooled = {tf: [] for tf in STACK}
    for r, f in zip(runs, files):
        for tf, (rows, _bars) in load_window_rows(f, r["start"], r["end"], instrument, forward=forward).items():
            for row in rows:
                row["window"] = f"{r['start']}..{r['end']}"
            pooled[tf].extend(rows)
    return pooled


def _family(pooled: dict) -> dict:
    """{(tf, *cell): p} across the stack: every stack-arm (`stack_walk.STACK_ARM`) train cell with n >= N_MIN
    (as `evaluate`)."""
    from research.state_entry.evaluate import N_MIN, cell_key, summarize
    from research.study.stack_walk import STACK_ARM

    fam = {}
    for tf in STACK:
        by: dict = {}
        for r in pooled[tf]:
            if r["arm"] == STACK_ARM:
                by.setdefault(cell_key(r), []).append(r["y_net"])
        fam.update({(tf, *k): summarize(ys)["p_one_sided"] for k, ys in by.items() if len(ys) >= N_MIN})
    return fam


def claim_dir(root: Path | None = None) -> Path:
    return Path(root or CLAIM_ROOT) / CONTRACT_ID


def freeze_train(run_dirs: list, holdout_start: date, holdout_end: date, instrument: str, *,
                 claim_root: Path | None = None) -> dict:
    """Pool the train windows, run the stack-wide BH on train, reserve the holdout window, write the freeze."""
    from research.evidence.context_attribution import benjamini_hochberg
    from research.state_entry.evaluate import BH_Q, evaluate_split
    from research.study.stack_walk import STACK_ARM

    if instrument != "XAUUSD":
        raise PooledContractError("the measured cost model is XAUUSD only")
    cdir = claim_dir(claim_root)
    if (cdir / FREEZE_NAME).exists() or (cdir / CLAIM_NAME).exists():
        raise PooledContractError(f"{cdir}: this contract is already frozen; a freeze is never rewritten "
                                  f"(move the folder to an archive to start a new contract version)")
    runs = _train_runs(run_dirs)
    if (holdout_start - runs[-1]["end"]).days < MIN_GAP_DAYS:
        raise PooledContractError(f"holdout {holdout_start} must start at least one full day after the last "
                                  f"train window ends ({runs[-1]['end']})")
    if holdout_end < holdout_start:
        raise PooledContractError("holdout window ends before it starts")
    from research.study.stack_walk import horizons_for

    pooled = _pooled_train(runs, instrument, holdout_start)
    fam = _family(pooled)
    survive = benjamini_hochberg(fam, q=BH_Q)
    metrics = {}
    for tf in STACK:
        mine = {k[1:]: v for k, v in survive.items() if k[0] == tf}
        metrics[tf] = evaluate_split(pooled[tf], [], [], None, None, hold_start=0,
                                     manifest={"train_windows": [f"{r['start']}..{r['end']}" for r in runs]},
                                     survive=mine, family_scope=f"stack_pooled_train:{len(fam)}", arm=STACK_ARM)
    freeze = {
        "contract_id": CONTRACT_ID, "phase": "TRAIN_FROZEN", "instrument": instrument,
        "frozen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rule": "option B: pooled train windows, one stack-wide BH family, one later holdout window run once",
        "walk_rule": {"horizons": {tf: list(horizons_for(tf)) for tf in STACK},
                      "horizon_rule": "sealed M15 horizons as wall-clock spans, ceil to each timeframe's bars, merged",
                      "train_forward": "train rows walk on into later train bars (M15 joined, research.resample)",
                      "train_cutoff_utc_date": str(train_cutoff(holdout_start))},
        "train_runs": [{"run_id": r["run_id"], "dir": r["dir"].as_posix(), "start": str(r["start"]),
                        "end": str(r["end"])} for r in runs],
        "corpus_sha256": runs[0]["corpus_sha256"], "active_version": runs[0]["active_version"],
        "holdout_window": {"start": str(holdout_start), "end": str(holdout_end)},
        "train_rows": {tf: len(pooled[tf]) for tf in STACK}, "train_rows_sha256": _rows_sha(pooled),
        "family_size": len(fam), "bh_q": BH_Q,
        "survivors": [list(k) for k, v in sorted(survive.items(), key=lambda kv: str(kv[0])) if v],
        "family": [[*map(str, k), p] for k, p in sorted(fam.items(), key=lambda kv: str(kv[0]))],
        "train_verdicts": {tf: metrics[tf]["verdict_counts"] for tf in STACK},
    }
    cdir.mkdir(parents=True, exist_ok=True)
    with (cdir / FREEZE_NAME).open("x", encoding="utf-8") as fh:
        json.dump(freeze, fh, indent=2, default=str)
    return {"freeze": freeze, "metrics": metrics, "path": cdir / FREEZE_NAME}


def claim_holdout(window_start: date, window_end: date, run_id: str, *, claim_root: Path | None = None) -> dict:
    """The one-shot claim, taken BEFORE the holdout window is run. Refuses a second claim or a different window."""
    cdir = claim_dir(claim_root)
    if not (cdir / FREEZE_NAME).exists():
        raise PooledContractError(f"{cdir}: no train freeze; the holdout cannot run before training is frozen")
    freeze = json.loads((cdir / FREEZE_NAME).read_text(encoding="utf-8"))
    reserved = freeze["holdout_window"]
    if (str(window_start), str(window_end)) != (reserved["start"], reserved["end"]):
        raise PooledContractError(f"holdout window {window_start}..{window_end} is not the reserved "
                                  f"{reserved['start']}..{reserved['end']}")
    claim = {"contract_id": CONTRACT_ID, "run_id": run_id, "window": reserved,
             "claimed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "freeze_sha256": hashlib.sha256((cdir / FREEZE_NAME).read_bytes()).hexdigest()}
    try:
        with (cdir / CLAIM_NAME).open("x", encoding="utf-8") as fh:
            json.dump(claim, fh, indent=2)
    except FileExistsError:
        owner = json.loads((cdir / CLAIM_NAME).read_text(encoding="utf-8"))
        raise PooledContractError(f"holdout already spent for {CONTRACT_ID} (run {owner.get('run_id')})") from None
    return {"freeze": freeze, "claim": claim}


def evaluate_holdout(freeze: dict, engines_file: Path, instrument: str) -> dict:
    """Frozen train rows (re-derived, hash checked) + holdout rows -> verdicts with the frozen survivors."""
    from research.state_entry.evaluate import evaluate_split
    from research.study.stack_walk import STACK_ARM, calendar, cost_model, geometry

    runs = [{"dir": Path(r["dir"]), "run_id": r["run_id"], "start": date.fromisoformat(r["start"]),
             "end": date.fromisoformat(r["end"])} for r in freeze["train_runs"]]
    pooled = _pooled_train(runs, instrument, date.fromisoformat(freeze["holdout_window"]["start"]))
    if _rows_sha(pooled) != freeze["train_rows_sha256"]:
        raise PooledContractError("train rows no longer match the freeze; nothing is evaluated")
    fam = _family(pooled)
    surv = {tuple(k) for k in freeze["survivors"]}
    hs, he = (date.fromisoformat(freeze["holdout_window"][k]) for k in ("start", "end"))
    hold = load_window_rows(engines_file, hs, he, instrument)
    g, cost = geometry(), cost_model(instrument)
    metrics = {}
    for tf in STACK:
        rows, bars = hold[tf]
        start_idx = next((i for i, b in enumerate(bars) if _utc(b.timestamp).date() >= hs), len(bars))
        mine = {k[1:]: (k in surv) for k in fam if k[0] == tf}
        metrics[tf] = evaluate_split(pooled[tf], rows, bars, g, cost, hold_start=start_idx,
                                     manifest={"holdout_window": freeze["holdout_window"], "holdout_start_row": start_idx},
                                     survive=mine, family_scope=f"stack_pooled_train:{len(fam)}", arm=STACK_ARM,
                                     calendar=calendar(instrument))
    return {"metrics": metrics, "holdout_rows": {tf: len(hold[tf][0]) for tf in STACK},
            "verdicts": {tf: metrics[tf]["verdict_counts"] for tf in STACK}}

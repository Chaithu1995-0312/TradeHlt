"""stack_pooled: option-B train/holdout contract for the five-timeframe stack (owner ruling 2026-11-23).

Rule (owner-approved layout, 2026-11-23 chat "Approved both"):
- TRAIN: several back-to-back study windows, each at most 3 months, each run through the whole stack
  (`scripts/research/timeframe_stack.py`). Their entry rows are POOLED per timeframe; only rows whose entry
  bar lies inside the window's declared start..end count, so the warmup bars a window pulls back never
  count twice. Train cells (entry_kind x direction x geometry x horizon, per timeframe) with n >= N_MIN form
  ONE BH family (q 0.10) across all five timeframes. The train result is FROZEN: rows hash, family, survivors.
- GAP: the holdout window starts at least one full calendar day after the last train window ends, and every
  train row is walked only on its own window's bars (the window file ends at the window end), so no train
  outcome reaches into the holdout.
- HOLDOUT: one later window, reserved at freeze time, run ONCE (one claim file per contract, created
  exclusively; a second holdout run is refused). Verdicts follow `evaluate_split` on the frozen train rows,
  the frozen survivors and the holdout rows; the random-entry control draws from the holdout window only.
Constants (N_MIN 30, q 0.10, horizons, controls) are the sealed M15 contract's (`research.state_entry`).
Information only; no production authority (CLAUDE.md 6.5).
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

from research.study.timeframe_stack import STACK

CONTRACT_ID = "MC-STATEENTRY-STACK-XAUUSD-V1"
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


def load_window_rows(engines_file: Path, start: date, end: date, instrument: str) -> dict:
    """{tf: (rows inside the window, bars)} rebuilt from a stack run's recorded bars + events (deterministic)."""
    from execution.primitives.costs import xau_measured_cost_model
    from research.study.stack_walk import geometry, walk_timeframe

    eng = json.loads(Path(engines_file).read_text(encoding="utf-8"))
    missing = [tf for tf in STACK if tf not in eng]
    if missing:
        raise PooledContractError(f"{engines_file}: no engine record for {missing}")
    g, cost = geometry(), xau_measured_cost_model()
    out = {}
    for tf in STACK:
        rows, bars, *_ = walk_timeframe(tf, eng[tf]["bars_path"], eng[tf]["events_path"], instrument, g, cost)
        out[tf] = (_in_window(rows, bars, start, end), bars)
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


def _pooled_train(runs: list, instrument: str) -> dict:
    pooled = {tf: [] for tf in STACK}
    for r in runs:
        for tf, (rows, _bars) in load_window_rows(r["dir"] / "entry_walk" / "engines.json",
                                                   r["start"], r["end"], instrument).items():
            for row in rows:
                row["window"] = f"{r['start']}..{r['end']}"
            pooled[tf].extend(rows)
    return pooled


def _family(pooled: dict) -> dict:
    """{(tf, *cell): p} across the stack: every PRIMARY-arm train cell with n >= N_MIN (as `evaluate`)."""
    from research.state_entry.evaluate import N_MIN, PRIMARY_ARM, cell_key, summarize

    fam = {}
    for tf in STACK:
        by: dict = {}
        for r in pooled[tf]:
            if r["arm"] == PRIMARY_ARM:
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
    pooled = _pooled_train(runs, instrument)
    fam = _family(pooled)
    survive = benjamini_hochberg(fam, q=BH_Q)
    metrics = {}
    for tf in STACK:
        mine = {k[1:]: v for k, v in survive.items() if k[0] == tf}
        metrics[tf] = evaluate_split(pooled[tf], [], [], None, None, hold_start=0,
                                     manifest={"train_windows": [f"{r['start']}..{r['end']}" for r in runs]},
                                     survive=mine, family_scope=f"stack_pooled_train:{len(fam)}")
    freeze = {
        "contract_id": CONTRACT_ID, "phase": "TRAIN_FROZEN", "instrument": instrument,
        "frozen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rule": "option B: pooled train windows, one stack-wide BH family, one later holdout window run once",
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
    from research.study.stack_walk import geometry
    from execution.primitives.costs import xau_measured_cost_model

    runs = [{"dir": Path(r["dir"]), "run_id": r["run_id"], "start": date.fromisoformat(r["start"]),
             "end": date.fromisoformat(r["end"])} for r in freeze["train_runs"]]
    pooled = _pooled_train(runs, instrument)
    if _rows_sha(pooled) != freeze["train_rows_sha256"]:
        raise PooledContractError("train rows no longer match the freeze; nothing is evaluated")
    fam = _family(pooled)
    surv = {tuple(k) for k in freeze["survivors"]}
    hs, he = (date.fromisoformat(freeze["holdout_window"][k]) for k in ("start", "end"))
    hold = load_window_rows(engines_file, hs, he, instrument)
    g, cost = geometry(), xau_measured_cost_model()
    metrics = {}
    for tf in STACK:
        rows, bars = hold[tf]
        start_idx = next((i for i, b in enumerate(bars) if _utc(b.timestamp).date() >= hs), len(bars))
        mine = {k[1:]: (k in surv) for k in fam if k[0] == tf}
        metrics[tf] = evaluate_split(pooled[tf], rows, bars, g, cost, hold_start=start_idx,
                                     manifest={"holdout_window": freeze["holdout_window"], "holdout_start_row": start_idx},
                                     survive=mine, family_scope=f"stack_pooled_train:{len(fam)}")
    return {"metrics": metrics, "holdout_rows": {tf: len(hold[tf][0]) for tf in STACK},
            "verdicts": {tf: metrics[tf]["verdict_counts"] for tf in STACK}}

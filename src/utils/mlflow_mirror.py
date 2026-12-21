"""
mlflow_mirror.py — optional MLflow copy of auto-tuner checkpoints, so tuning runs can be compared.

The tuner's checkpoint JSON (`results/tuner/checkpoint*.json`, a list of `TunerResult.to_dict()`
records written by `scripts/training/auto_tuner*.py`) stays the SYSTEM OF RECORD. This module only
READS a checkpoint and writes a derived, disposable copy into an MLflow tracking store: one parent
run per checkpoint, one child run per trial. Nothing here writes back to the checkpoint, the
production config, the promotion log or any decision path, and no promotion ever reads MLflow.

Why a projection and not a tuner dependency: TradeHlt is file-backed (CLAUDE.md §1, §4 — no mutable
database). MLflow's default store here is SQLite, so it is treated exactly like the Parquet
projections in `utils.parquet_store`: rebuildable from files at any time, safe to delete, never an
input. `mlflow` sits behind a lazy import guard (conventions.md 3.2); absent, `mirror_checkpoint`
returns status UNAVAILABLE and the tuner's own files are unaffected.

Identity: a parent run is keyed by the sha256 of the checkpoint bytes (`tradehlt.source_sha256`).
Mirroring the same bytes twice is a no-op (ALREADY_MIRRORED); a checkpoint that grew (more trials,
later checkpoint) is a new parent, so successive checkpoints of one session can be compared too. A
parent left incomplete by a crash (`tradehlt.mirror_complete` != "true") is deleted and redone.

Public API
----------
mirror_checkpoint(path, *, tracking_uri=None, experiment=DEFAULT_EXPERIMENT, label=None) -> MirrorResult
load_trials(path) -> list[dict]
default_tracking_uri() -> str
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Optional

logger = logging.getLogger("mlflow_mirror")

DEFAULT_EXPERIMENT = "tradehlt-tuner"
DEFAULT_STORE_DIR = Path("results") / "mlflow"   # gitignored (results/*), like every run output
MIRROR_VERSION = "1"
INVALID_SCORE = -999.0   # the tuners' own "trial failed / no CSV" sentinel (TunerResult.score)

MIRRORED = "MIRRORED"
ALREADY_MIRRORED = "ALREADY_MIRRORED"
UNAVAILABLE = "UNAVAILABLE"

_TAG = "tradehlt."
_PARAM_MAX = 6000   # MLflow's param value length limit
_BATCH = 900        # below MLflow's 1000-entry log_batch limit


class MirrorError(RuntimeError):
    """The checkpoint is not a list of trial records; nothing was written to MLflow."""


@dataclass(frozen=True)
class MirrorResult:
    status: str
    source_path: str
    source_sha256: str
    tracking_uri: str
    experiment: str
    parent_run_id: Optional[str] = None
    trials: int = 0
    valid_trials: int = 0
    best_score: Optional[float] = None
    best_iteration: Optional[int] = None
    reason: str = ""


def default_tracking_uri() -> str:
    """MLFLOW_TRACKING_URI when the operator set one, else a SQLite file under results/mlflow/."""
    env = os.environ.get("MLFLOW_TRACKING_URI")
    if env:
        return env
    return "sqlite:///" + (DEFAULT_STORE_DIR / "mlflow.db").resolve().as_posix()


def _import_mlflow():
    try:
        import mlflow  # noqa: F401  (heavy; imported only when a mirror is requested)
        from mlflow.entities import Metric, Param, RunTag
        from mlflow.tracking import MlflowClient
        return MlflowClient, Metric, Param, RunTag, None
    except Exception as exc:  # noqa: BLE001 - absence is a supported state
        return None, None, None, None, exc


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_trials(path: str | os.PathLike) -> list[dict]:
    """The checkpoint's trial records, validated just enough to mirror them."""
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MirrorError(f"{p}: not readable as JSON ({exc})") from exc
    if not isinstance(data, list):
        raise MirrorError(f"{p}: expected a JSON list of TunerResult records, got {type(data).__name__}")
    for i, rec in enumerate(data):
        if not isinstance(rec, dict) or "params" not in rec or "score" not in rec:
            raise MirrorError(f"{p}: record {i} is not a TunerResult (needs 'params' and 'score')")
    return data


def _number(v: Any) -> Optional[float]:
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)) and math.isfinite(v):
        return float(v)
    return None


def _flatten_numbers(d: Any, prefix: str = "") -> Iterator[tuple[str, float]]:
    """Numeric leaves of nested dicts as 'a/b/c' keys; strings, lists and non-finite values skipped."""
    if not isinstance(d, dict):
        return
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _flatten_numbers(v, key + "/")
        else:
            n = _number(v)
            if n is not None:
                yield key, n


def _param_value(v: Any) -> str:
    s = v if isinstance(v, str) else json.dumps(v, sort_keys=True, default=str)
    return s[:_PARAM_MAX]


def _is_valid(rec: dict) -> bool:
    n = _number(rec.get("score"))
    return n is not None and n > INVALID_SCORE


def _trial_metrics(rec: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    if _is_valid(rec):
        out["score"] = float(rec["score"])
    else:
        out["invalid"] = 1.0
    for key in ("consistency_penalty", "elapsed_s"):
        n = _number(rec.get(key))
        if n is not None:
            out[key] = n
    for k, n in _flatten_numbers(rec.get("metrics") or {}):
        out[f"metrics/{k}"] = n
    for inst, res in (rec.get("instrument_results") or {}).items():
        if not isinstance(res, dict):
            continue
        s = _number(res.get("score"))
        if s is not None and s > INVALID_SCORE:
            out[f"{inst}/score"] = s
        for k, n in _flatten_numbers(res.get("metrics") or {}):
            out[f"{inst}/{k}"] = n
    return out


def _log_batches(client, run_id: str, *, metrics=(), params=(), tags=()) -> None:
    metrics, params, tags = list(metrics), list(params), list(tags)
    while metrics or params or tags:
        n_m = min(len(metrics), _BATCH)
        n_p = min(len(params), 100, _BATCH - n_m)      # MLflow caps params at 100 per batch
        n_t = min(len(tags), _BATCH - n_m - n_p)
        client.log_batch(run_id, metrics=metrics[:n_m], params=params[:n_p], tags=tags[:n_t])
        metrics, params, tags = metrics[n_m:], params[n_p:], tags[n_t:]


def _existing_parent(client, experiment_id: str, sha: str):
    runs = client.search_runs(
        [experiment_id],
        filter_string=f"tags.`{_TAG}source_sha256` = '{sha}' and tags.`{_TAG}role` = 'parent'",
        max_results=10,
    )
    complete = [r for r in runs if r.data.tags.get(f"{_TAG}mirror_complete") == "true"]
    return (complete[0] if complete else None), [r for r in runs if r not in complete]


def _delete_partial(client, experiment_id: str, run) -> None:
    children = client.search_runs(
        [experiment_id], filter_string=f"tags.`mlflow.parentRunId` = '{run.info.run_id}'",
        max_results=50000,
    )
    for child in children:
        client.delete_run(child.info.run_id)
    client.delete_run(run.info.run_id)


def mirror_checkpoint(
    path: str | os.PathLike,
    *,
    tracking_uri: Optional[str] = None,
    experiment: str = DEFAULT_EXPERIMENT,
    label: Optional[str] = None,
) -> MirrorResult:
    """Copy one tuner checkpoint into MLflow: a parent run + one child run per trial.

    Raises MirrorError for a checkpoint that is not a list of trial records. Returns status
    UNAVAILABLE (and writes nothing) when mlflow is not installed."""
    src = Path(path)
    trials = load_trials(src)
    sha = _sha256(src)
    uri = tracking_uri or default_tracking_uri()
    base = dict(source_path=str(src), source_sha256=sha, tracking_uri=uri, experiment=experiment)

    MlflowClient, Metric, Param, RunTag, err = _import_mlflow()
    if MlflowClient is None:
        return MirrorResult(status=UNAVAILABLE, reason=f"mlflow not importable: {err}. "
                            "Install it with `pip install tradelatest[mlflow]`.", **base)

    if uri.startswith("sqlite:///"):
        Path(uri[len("sqlite:///"):]).parent.mkdir(parents=True, exist_ok=True)
    client = MlflowClient(tracking_uri=uri)
    exp = client.get_experiment_by_name(experiment)
    experiment_id = exp.experiment_id if exp else client.create_experiment(experiment)

    valid = [t for t in trials if _is_valid(t)]
    best = max(valid, key=lambda t: float(t["score"])) if valid else None
    summary = dict(
        trials=len(trials), valid_trials=len(valid),
        best_score=float(best["score"]) if best else None,
        best_iteration=best.get("iteration") if best else None,
    )

    done, partial = _existing_parent(client, experiment_id, sha)
    if done is not None:
        return MirrorResult(status=ALREADY_MIRRORED, parent_run_id=done.info.run_id, **summary, **base)
    for run in partial:
        logger.info("[mlflow_mirror] deleting incomplete mirror %s of %s", run.info.run_id, src)
        _delete_partial(client, experiment_id, run)

    instruments = sorted({str(t.get("instrument", "")) for t in trials if t.get("instrument")})
    parent_tags = {
        f"{_TAG}role": "parent",
        f"{_TAG}source_path": str(src),
        f"{_TAG}source_sha256": sha,
        f"{_TAG}source_mtime": str(src.stat().st_mtime_ns),
        f"{_TAG}mirror_version": MIRROR_VERSION,
        f"{_TAG}instruments": ",".join(instruments),
        f"{_TAG}authority": "none (derived copy of the checkpoint; never read by promotion)",
    }
    parent = client.create_run(
        experiment_id, run_name=label or f"{src.stem}-{sha[:8]}", tags=parent_tags)
    pid = parent.info.run_id
    ts = int(src.stat().st_mtime * 1000)

    for step, rec in enumerate(trials):
        it = rec.get("iteration", step)
        phase = str(rec.get("phase", ""))
        child = client.create_run(
            experiment_id,
            run_name=f"iter-{it}-{phase}" if phase else f"iter-{it}",
            tags={"mlflow.parentRunId": pid, f"{_TAG}role": "trial",
                  f"{_TAG}source_sha256": sha, f"{_TAG}iteration": str(it),
                  f"{_TAG}phase": phase, f"{_TAG}instrument": str(rec.get("instrument", "")),
                  f"{_TAG}valid": str(_is_valid(rec)).lower()},
        )
        _log_batches(
            client, child.info.run_id,
            metrics=[Metric(k, v, ts, 0) for k, v in _trial_metrics(rec).items()],
            params=[Param(k, _param_value(v)) for k, v in sorted((rec.get("params") or {}).items())],
        )
        client.set_terminated(child.info.run_id, "FINISHED" if _is_valid(rec) else "FAILED")
        # parent curve: score by trial order, so a session's progress reads as one chart
        if _is_valid(rec):
            client.log_metric(pid, "trial_score", float(rec["score"]), ts, step)

    parent_metrics = {k: float(v) for k, v in summary.items() if v is not None}
    _log_batches(
        client, pid,
        metrics=[Metric(k, v, ts, 0) for k, v in parent_metrics.items()],
        params=[Param(f"best.{k}", _param_value(v))
                for k, v in sorted(((best or {}).get("params") or {}).items())],
        tags=[RunTag(f"{_TAG}mirror_complete", "true")],
    )
    client.set_terminated(pid, "FINISHED")
    logger.info("[mlflow_mirror] %s -> %s run %s (%d trials)", src, uri, pid, len(trials))
    return MirrorResult(status=MIRRORED, parent_run_id=pid, **summary, **base)

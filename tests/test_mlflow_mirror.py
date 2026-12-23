"""Floors for `utils.mlflow_mirror` — the MLflow copy of auto-tuner checkpoints.

Pins: one parent + one child per trial; invalid (-999) trials are FAILED children with no score;
same bytes mirrored twice is a no-op; a grown checkpoint is a new parent; a crash-left partial
parent is replaced; the checkpoint itself is never modified; a missing framework stops the import.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from utils import mlflow_mirror as mm, required_frameworks  # noqa: E402


def _trial(i, score, phase="random"):
    return {
        "iteration": i, "phase": phase, "instrument": "MULTI", "score": score,
        "consistency_penalty": 0.05, "elapsed_s": 1.5,
        "params": {"body_ratio_min": 0.6 + i / 100, "tp2_atr_multiplier": 2.0},
        "metrics": {"trades": 20 + i, "win_rate": 0.4, "note": "text is skipped"},
        "instrument_results": {
            "XAUUSD": {"score": score, "metrics": {"trades": 12, "expectancy_r": 0.1}},
            "GBPUSD": {"score": -999.0, "metrics": {"error": "csv_not_found"}},
        },
        "config_snapshot": {"XAUUSD": {"session_start": "07:00:00"}},
    }


@pytest.fixture()
def checkpoint(tmp_path):
    p = tmp_path / "checkpoint_multi.json"
    p.write_text(json.dumps([_trial(1, 0.31), _trial(2, -999.0), _trial(3, 0.52, "neighbourhood")]))
    return p


@pytest.fixture()
def uri(tmp_path):
    return "sqlite:///" + (tmp_path / "mlflow.db").as_posix()


def _client(uri):
    from mlflow.tracking import MlflowClient
    return MlflowClient(tracking_uri=uri)


def _runs(uri, role):
    c = _client(uri)
    exp = c.get_experiment_by_name(mm.DEFAULT_EXPERIMENT)
    return c.search_runs([exp.experiment_id], filter_string=f"tags.`tradehlt.role` = '{role}'")


def test_parent_and_one_child_per_trial(checkpoint, uri):
    before = checkpoint.read_bytes()
    r = mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    assert r.status == mm.MIRRORED
    assert (r.trials, r.valid_trials, r.best_score, r.best_iteration) == (3, 2, 0.52, 3)
    assert checkpoint.read_bytes() == before  # the record is never touched

    parents, trials = _runs(uri, "parent"), _runs(uri, "trial")
    assert len(parents) == 1 and len(trials) == 3
    p = parents[0]
    assert p.data.tags["tradehlt.mirror_complete"] == "true"
    assert p.data.metrics["best_score"] == 0.52
    assert p.data.params["best.body_ratio_min"] == "0.63"
    assert {t.data.tags["mlflow.parentRunId"] for t in trials} == {p.info.run_id}

    by_iter = {t.data.tags["tradehlt.iteration"]: t for t in trials}
    good = by_iter["1"]
    assert good.data.metrics["score"] == 0.31
    assert good.data.metrics["metrics/trades"] == 21
    assert good.data.metrics["XAUUSD/expectancy_r"] == 0.1
    assert "GBPUSD/score" not in good.data.metrics       # -999 sentinel never charted
    assert "metrics/note" not in good.data.metrics       # strings are not metrics
    assert good.data.params["tp2_atr_multiplier"] == "2.0"
    assert good.info.status == "FINISHED"
    bad = by_iter["2"]
    assert "score" not in bad.data.metrics and bad.data.metrics["invalid"] == 1.0
    assert bad.info.status == "FAILED"


def test_same_bytes_twice_is_a_noop(checkpoint, uri):
    first = mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    again = mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    assert again.status == mm.ALREADY_MIRRORED
    assert again.parent_run_id == first.parent_run_id
    assert len(_runs(uri, "parent")) == 1


def test_grown_checkpoint_is_a_new_parent(checkpoint, uri):
    mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    data = json.loads(checkpoint.read_text())
    checkpoint.write_text(json.dumps(data + [_trial(4, 0.7)]))
    r = mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    assert r.status == mm.MIRRORED and r.best_score == 0.7
    assert len(_runs(uri, "parent")) == 2


def test_partial_mirror_is_replaced(checkpoint, uri, monkeypatch):
    real = mm._log_batches
    calls = {"n": 0}

    def crash_on_parent_commit(client, run_id, **kw):
        if kw.get("tags"):
            raise RuntimeError("simulated crash before the parent is marked complete")
        calls["n"] += 1
        real(client, run_id, **kw)

    monkeypatch.setattr(mm, "_log_batches", crash_on_parent_commit)
    with pytest.raises(RuntimeError):
        mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    monkeypatch.setattr(mm, "_log_batches", real)

    r = mm.mirror_checkpoint(checkpoint, tracking_uri=uri)
    assert r.status == mm.MIRRORED
    parents = _runs(uri, "parent")
    assert [p.info.run_id for p in parents] == [r.parent_run_id]
    assert len(_runs(uri, "trial")) == 3


def test_single_instrument_checkpoint_shape(tmp_path, uri):
    # scripts/training/auto_tuner.py TunerResult.to_dict: no instrument_results / consistency_penalty
    p = tmp_path / "checkpoint.json"
    p.write_text(json.dumps([{"iteration": 1, "phase": "random", "instrument": "XAUUSD",
                              "score": 0.2, "params": {"sl_atr_buffer": 0.3},
                              "metrics": {"trades": 15}, "elapsed_s": 2.0}]))
    r = mm.mirror_checkpoint(p, tracking_uri=uri)
    assert r.status == mm.MIRRORED and r.best_score == 0.2
    (trial,) = _runs(uri, "trial")
    assert trial.data.metrics == {"score": 0.2, "elapsed_s": 2.0, "metrics/trades": 15.0}
    assert trial.data.tags["tradehlt.instrument"] == "XAUUSD"


def test_not_a_trial_list_raises(tmp_path, uri):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"best": 1}))
    with pytest.raises(mm.MirrorError):
        mm.mirror_checkpoint(p, tracking_uri=uri)
    p.write_text(json.dumps([{"iteration": 1}]))
    with pytest.raises(mm.MirrorError, match="TunerResult"):
        mm.mirror_checkpoint(p, tracking_uri=uri)


@pytest.mark.parametrize("module, package", required_frameworks.REQUIRED.items())
def test_a_missing_framework_stops_the_import(monkeypatch, module, package):
    real = required_frameworks.installed
    monkeypatch.setattr(required_frameworks, "installed", lambda name: name != module and real(name))
    with pytest.raises(required_frameworks.MissingFrameworks, match=f"{package}.*pip install -e"):
        importlib.reload(mm)


def test_cli_mirrors_and_reports(checkpoint, uri, capsys):
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts" / "training"))
    try:
        import mlflow_mirror_tuner as cli
    finally:
        sys.path.remove(str(root / "scripts" / "training"))
    assert cli.main([str(checkpoint), "--tracking-uri", uri]) == 0
    out = capsys.readouterr().out
    assert "[MIRRORED]" in out and "3 trials, 2 valid" in out
    assert cli.main([str(checkpoint), "--tracking-uri", uri]) == 0
    assert "[ALREADY_MIRRORED]" in capsys.readouterr().out

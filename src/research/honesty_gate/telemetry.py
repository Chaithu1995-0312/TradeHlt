"""telemetry.py — OpenTelemetry spans for each step and an MLflow copy of the finished run.

Both are optional and neither can change a result: without the packages the run is the same and only the
timings or the comparison table are missing. Spans stay in this process (private provider, no exporter
to a network) and are saved next to the evidence.
"""
from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from utils.mlflow_mirror import default_tracking_uri

logger = logging.getLogger("honesty_gate")

EXPERIMENT = "tradehlt-honesty-gate"


class _NoSpan:
    def set_attribute(self, key, value) -> None:
        pass


class Tracer:
    def __init__(self):
        try:
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import SimpleSpanProcessor
            from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        except ImportError:
            self._exporter = self._tracer = None
            return
        self._exporter = InMemorySpanExporter()
        provider = TracerProvider(shutdown_on_exit=False)
        provider.add_span_processor(SimpleSpanProcessor(self._exporter))
        self._tracer = provider.get_tracer("research.honesty_gate")

    @contextmanager
    def span(self, name: str, **attributes):
        if self._tracer is None:
            yield _NoSpan()
            return
        with self._tracer.start_as_current_span(name, attributes=attributes) as span:
            yield span

    def export(self) -> list[dict]:
        if self._exporter is None:
            return []
        return [json.loads(s.to_json()) for s in self._exporter.get_finished_spans()]

    def seconds(self) -> dict[str, float]:
        """Seconds per span name, summed when a name repeats."""
        out: dict[str, float] = {}
        for s in self._exporter.get_finished_spans() if self._exporter else ():
            out[s.name] = out.get(s.name, 0.0) + (s.end_time - s.start_time) / 1e9
        return out


@dataclass(frozen=True)
class MlflowResult:
    status: str                     # LOGGED | UNAVAILABLE | FAILED | OFF
    run_id: Optional[str] = None
    tracking_uri: Optional[str] = None
    reason: str = ""


def _numbers(**values) -> dict[str, float]:
    return {k: float(v) for k, v in values.items() if v is not None}


def log_to_mlflow(evidence, verdict, tracer: Tracer, out_dir: Path, *, tracking_uri: Optional[str] = None) -> MlflowResult:
    """One parent run per hypothesis and one child run per fold, so folds and hypotheses compare as tables."""
    os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")     # no usage reports to the MLflow project
    try:
        from mlflow.tracking import MlflowClient
    except ImportError as exc:
        return MlflowResult("UNAVAILABLE", reason=f"{exc}; pip install tradelatest[honesty_gate]")
    uri = tracking_uri or default_tracking_uri()
    files = None                    # a database store would otherwise put its files in ./mlruns
    try:
        if uri.startswith("sqlite:///"):
            folder = Path(uri[len("sqlite:///"):]).resolve().parent
            folder.mkdir(parents=True, exist_ok=True)
            files = (folder / "artifacts" / EXPERIMENT).as_uri()
        client = MlflowClient(tracking_uri=uri)
        found = client.get_experiment_by_name(EXPERIMENT)
        experiment = found.experiment_id if found else client.create_experiment(EXPERIMENT, artifact_location=files)
        return MlflowResult("LOGGED", _write(client, experiment, evidence, verdict, tracer, out_dir), uri)
    except Exception as exc:  # noqa: BLE001 - the evidence is already on disk; a tracking fault must not lose the run
        logger.warning("MLflow copy failed: %s", exc)
        return MlflowResult("FAILED", tracking_uri=uri, reason=str(exc))


def _write(client, experiment: str, ev, verdict, tracer: Tracer, out_dir: Path) -> str:
    inp, out = ev.input, ev.output
    parent = client.create_run(experiment, run_name=f"walkforward-{inp.strategy_id}", tags={
        "verdict": verdict.status, "evidence_kind": verdict.evidence_kind,
        "authority": "none (copy of evidence.json; nothing reads it back)"}).info.run_id
    params = {
        "strategy_id": inp.strategy_id, "timeframe": inp.timeframe, "entry_offset": inp.entry_offset,
        "input_id": inp.fingerprint, "cost_model_id": inp.costs.fingerprint, "session_id": inp.session.fingerprint,
        "session_filter": inp.session.model_dump_json(), "candidate_rules": ev.candidate_rules,
        "rules_tried_total": inp.search.rules_tried_total, "corpus_sha256": ev.corpus_sha256,
        "code_sha256": ev.code_sha256, **{f"cost.{k}": v for k, v in inp.costs.model_dump().items()}}
    for k, v in params.items():
        client.log_param(parent, k, v)
    metrics = _numbers(rules_tried_total=inp.search.rules_tried_total, unfinished_trades=ev.unfinished_trades,
                       lookahead_checks=ev.lookahead_checks,
                       **{f"seconds/{k}": v for k, v in tracer.seconds().items()})
    is_folds = [f for f in ev.folds if f.is_mean_r is not None]
    if is_folds:
        metrics["is_mean_r"] = sum(f.is_mean_r for f in is_folds) / len(is_folds)
    if out is not None:
        s = out.significance
        # Fold results of a fixed rule on data it was chosen on are not called out-of-sample anywhere.
        name = "fold_mean_r" if verdict.evidence_kind == "IN_SAMPLE" else "oos_mean_r"
        metrics.update(_numbers(**{name: out.mean_r}, optimistic_mean_r=out.optimistic_mean_r, trades=out.n_trades,
                                ci_low=s.ci_low, ci_high=s.ci_high, ttest_p=s.ttest_p,
                                deflated_sharpe=s.deflated_sharpe, rules_counted=s.rules_counted,
                                breakeven_slippage_bps=out.breakeven_slippage_bps,
                                ambiguous_bar_count=out.ambiguous_bar_count,
                                risk_constancy_std=out.risk_constancy_std))
    for k, v in metrics.items():
        client.log_metric(parent, k, v)
    for f in ev.folds:
        child = client.create_run(experiment, run_name=f"fold-{f.fold}", tags={
            "mlflow.parentRunId": parent, "picked": str(f.picked), "test_from": f.test_from.isoformat(),
            "test_to": f.test_to.isoformat()}).info.run_id
        for k, v in _numbers(is_mean_r=f.is_mean_r, is_trades=f.is_trades, test_mean_r=f.oos_mean_r,
                             test_trades=f.oos_trades).items():
            client.log_metric(child, k, v)
            if k.startswith("test_"):
                client.log_metric(parent, f"fold_{k}", v, step=f.fold)
        client.set_terminated(child)
    for name in ("evidence.json", "verdict.json", "spans.json"):
        client.log_artifact(parent, str(Path(out_dir) / name))
    client.set_terminated(parent)
    return parent

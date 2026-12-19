"""Opt-in local OpenTelemetry traces and MLflow run metadata.

Only allowlisted metadata enters telemetry. Immutable research records remain the
authority; tracking failures never trigger a repeated research/model operation.
"""
from pathlib import Path
from contextlib import redirect_stdout
from importlib.metadata import version
import json
import math
import os
import re
import sys
import tempfile
import time

from .loop import save_once

STAGES = ("prepare", "model", "dispatch", "freeze", "measure", "reflect", "publish")
TOOL_NAMES = ("inspect_dataset", "search_research", "read_history", "inspect_features",
              "propose_experiment", "propose_feature_experiment", "stop")
STATUSES = ("h4_described", "measured", "stopped", "step_limit", "ai_evaluated", "retrieval_evaluated")
SHA = re.compile(r"[0-9a-f]{64}")
RUN_ID = re.compile(r"[0-9a-f]{32}")
AI_METRICS = ("id_context_precision", "id_context_recall", "tool_exact_match",
              "reflection_faithfulness", "reference_context_agreement")
RETRIEVAL_METHODS = ("legacy", "tfidf", "semantic", "hybrid")


def load_frameworks():
    # No hosted endpoints, autologging, global tracer provider or OTLP exporter.
    os.environ.update(MLFLOW_DISABLE_TELEMETRY="true", DO_NOT_TRACK="true",
                      MLFLOW_ENABLE_OTLP_EXPORTER="false", MLFLOW_ALLOW_FILE_STORE="true",
                      MLFLOW_ENABLE_ASYNC_LOGGING="false",
                      MLFLOW_ENABLE_ASYNC_TRACE_LOGGING="false")
    try:
        from opentelemetry import trace
        from opentelemetry.context import Context
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON
        from mlflow import MlflowClient
    except ImportError:
        raise ValueError("Observability requires pip install './tradehlt_research[observability]'") from None
    return dict(trace=trace, context=Context, resource=Resource, provider=TracerProvider,
                processor=SimpleSpanProcessor, exporter=InMemorySpanExporter,
                sampler=ALWAYS_ON, client=MlflowClient,
                versions={n:version(n) for n in ("opentelemetry-sdk", "mlflow")})


def local_store(repo):
    root = Path(repo).absolute()
    folder = root / "results" / "local_research_observability"
    # Honor the repository's file-backed architecture; no mutable database.
    for path in (root, *root.parents, root/"results", folder, folder/"traces",
                 folder/"artifacts", folder/"mlruns", folder/"summaries", folder/"progress"):
        if path.is_symlink():
            raise ValueError("Refusing symlinked observability storage")
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("traces", "artifacts", "mlruns", "summaries", "progress"):
        target = folder/name
        target.mkdir(exist_ok=True)
        # MLflow may follow nested paths while enumerating runs.
        for parent, dirs, files in os.walk(target, followlinks=False):
            if any((Path(parent)/n).is_symlink() for n in dirs+files):
                raise ValueError("Refusing symlinked observability record")
    return folder, (folder/"mlruns").as_uri(), (folder/"artifacts").as_uri()


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def metric_summary(command, result):
    """Never log arbitrary result keys or financial measurements."""
    values = {}
    if command in ("ai-eval","h4-week"):
        for key in AI_METRICS:
            row = result.get("aggregate", {}).get(key, {})
            for field in ("mean", "scored", "total"):
                val = row.get(field)
                if number(val):
                    values[f"{key}.{field}"] = val
    if command == "retrieval-eval":
        for method in RETRIEVAL_METHODS:
            row = result.get("aggregate", {}).get(method, {})
            for field in ("mean_recall", "mrr", "no_answer_abstention_rate"):
                val = row.get(field)
                if number(val):
                    values[f"{method}.{field}"] = val
        if number(result.get("count")):
            values["benchmark_cases"] = result["count"]
    if command=="h4-week":
        for method in RETRIEVAL_METHODS:
            row = result.get("retrieval",{}).get("date_lookup_top1",{}).get(method,{})
            for key in ("mean_recall","mrr"):
                if number(row.get(key)):
                    values[f"date_lookup.{method}.{key}"] = row[key]
    return values


def safe_params(command, params):
    allowed = {"orchestrator": ("python", "langgraph"), "retrieval": ("tfidf", "semantic", "hybrid"),
               "judge_local": (True, False)}
    output = {"command":command}
    for key, options in allowed.items():
        if key in params and params[key] in options:
            output[key] = str(params[key])
    for key in ("max_steps", "min_group", "top_k"):
        if type(params.get(key)) is int:
            output[key] = str(params[key])
    return output


class TraceRun:
    def __init__(self, fw):
        self.fw = fw
        self.provider = fw["provider"](resource=fw["resource"]({"service.name":"tradehlt-research"}),
                                      sampler=fw["sampler"], shutdown_on_exit=False)
        self.exporter = fw["exporter"]()
        self.provider.add_span_processor(fw["processor"](self.exporter))
        self.tracer = self.provider.get_tracer("tradehlt_research.observability")
        self.parent = None
        self.on_progress = None
        self.last_progress = 0.0

    def progress(self, force=False):
        # Progress is a disposable view, not a research record. Throttle writes;
        # a tracking failure must never change the operation's outcome.
        if self.on_progress is None or not hasattr(self,"trace_id"):
            return
        now = time.monotonic()
        if not force and now-self.last_progress < 1:
            return
        self.last_progress = now
        try:
            payload, metrics = self.report()
            self.on_progress(payload,metrics)
        except Exception:
            self.on_progress = None

    def error(self, span):
        span.set_status(self.fw["trace"].Status(self.fw["trace"].StatusCode.ERROR))

    def span(self, name, *, root=False, stage=False):
        # An explicit root context prevents inherited baggage or external trace parents;
        # each graph node is a child of the run even if it executes in another thread.
        options = {"record_exception":False, "set_status_on_exception":False}
        if root:
            options["context"] = self.fw["context"]()
        elif stage:
            options["context"] = self.parent
        return self.tracer.start_as_current_span(name, **options)

    def call(self, name, fn, *args, **kwargs):
        try:
            with self.span(name) as span:
                try:
                    value = fn(*args, **kwargs)
                    if name == "retrieval.search":
                        span.set_attribute("retrieval.hit_count", len(value))
                    return value
                except BaseException:
                    self.error(span)
                    raise
        finally:
            self.progress()

    def stage(self, name, fn, state):
        try:
            with self.span("stage."+name, stage=True) as span:
                try:
                    result = fn(state)
                    if name == "dispatch":
                        calls = result.get("calls", [])
                        if calls and "error" in calls[-1]:
                            span.set_attribute("tool.rejected", True)
                            self.error(span)
                        else:
                            tool = (calls[-1].get("tool") if calls else
                                ("propose_feature_experiment" if "design" in result.get("hypothesis",{}) else "propose_experiment")
                                if result.get("route") == "freeze" else "stop" if result.get("route") == "end" else None)
                            if tool in TOOL_NAMES:
                                span.set_attribute("tool.name", tool)
                    if name == "reflect" and result.get("reflection",{}).get("status") == "unavailable":
                        span.set_attribute("reflection.unavailable", True)
                        self.error(span)
                    return result
                except BaseException:
                    self.error(span)
                    raise
        finally:
            self.progress()

    def execute(self, command, operation):
        with self.span("tradehlt."+command, root=True) as span:
            self.parent = self.fw["trace"].set_span_in_context(span, self.fw["context"]())
            self.trace_id = f"{span.get_span_context().trace_id:032x}"
            self.progress(force=True)
            try:
                result = operation(self)
                status = result.get("status")
                if status in STATUSES:
                    span.set_attribute("run.outcome", status)
                if status == "step_limit":
                    self.error(span)
                return result
            except BaseException:
                self.error(span)
                raise

    def report(self):
        spans = self.exporter.get_finished_spans()
        metrics = {"spans":len(spans), "llm_calls":0, "llm_duration_ms":0.,
                   "retrieval_calls":0, "retrieval_duration_ms":0.,
                   "retrieved_hits":0, "rejected_tool_turns":0, "error_spans":0}
        for span in spans:
            ms = (span.end_time-span.start_time)/1_000_000
            if span.name.startswith("tradehlt."):
                metrics["duration_ms"] = ms
            elif span.name in ("llm.proposal", "llm.reflection", "llm.judge"):
                metrics["llm_calls"] += 1
                metrics["llm_duration_ms"] += ms
            elif span.name == "retrieval.search":
                metrics["retrieval_calls"] += 1
                metrics["retrieval_duration_ms"] += ms
                metrics["retrieved_hits"] += (span.attributes or {}).get("retrieval.hit_count",0)
            if (span.attributes or {}).get("tool.rejected"):
                metrics["rejected_tool_turns"] += 1
            if span.status.status_code == self.fw["trace"].StatusCode.ERROR:
                metrics["error_spans"] += 1
        return {"trace_id":self.trace_id, "spans":[json.loads(s.to_json()) for s in spans]}, metrics

    def close(self):
        self.provider.shutdown()


class ObservedStages:
    """Only the seven shared workflow functions are wrapped; other properties delegate."""
    def __init__(self, stages, observer):
        self.stages, self.observer = stages, observer

    def __getattr__(self, name):
        fn = getattr(self.stages, name)
        if name in STAGES:
            return lambda state: self.observer.stage(name, fn, state)
        return fn


class Tracking:
    """Explicit local MLflow client; never writes raw data or model artifacts."""
    def __init__(self, root, fw):
        self.folder, uri, artifacts = local_store(root)
        self.client = fw["client"](tracking_uri=uri,registry_uri=uri)
        name = "tradehlt-local-observability"
        exp = self.client.get_experiment_by_name(name)
        if exp is None:
            try:
                exp_id = self.client.create_experiment(name, artifact_location=artifacts)
            except Exception:
                # A concurrent creator can win; do not switch to a remote store.
                exp = self.client.get_experiment_by_name(name)
                if exp is None:
                    raise
                exp_id = exp.experiment_id
            exp = self.client.get_experiment(exp_id)
        if exp.artifact_location != artifacts or exp.lifecycle_stage != "active":
            raise ValueError("Expected active local MLflow experiment with the configured artifact location")
        self.exp_id = exp.experiment_id

    def start(self, command, params):
        run = self.client.create_run(self.exp_id, tags={"tradehlt.scope":"agent_observability_only"})
        run_id = run.info.run_id
        if not RUN_ID.fullmatch(run_id):
            raise ValueError("Invalid MLflow run ID")
        try:
            for key,value in safe_params(command,params).items():
                self.client.log_param(run_id,key,value,synchronous=True)
        except BaseException:
            self.client.set_terminated(run_id,status="FAILED")
            raise
        return run_id

    def progress(self, run_id, command, params, payload, metrics):
        target = self.folder/"progress"/(run_id+".json")
        data = {"state":"running","command":command,"trace_id":payload["trace_id"],
                "metrics":metrics,"params":safe_params(command,params),
                "trace":{**payload,"spans":payload["spans"][-300:]}}
        # Replace only the local derived progress view. Final records use save_once.
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False,mode="w",encoding="utf-8") as fp:
            name = fp.name
            try:
                json.dump(data,fp,allow_nan=False)
            except BaseException:
                fp.close()
                os.unlink(name)
                raise
        try:
            os.replace(name,target)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def finish(self, run_id, command, trace, result, metadata, failed, params):
        payload, metrics = trace.report()
        save_once(self.folder/"traces"/(run_id+".json"), payload)
        self.client.log_param(run_id,"trace_id",payload["trace_id"],synchronous=True)
        for key,value in trace.fw["versions"].items():
            self.client.log_param(run_id,key,value,synchronous=True)
        for key in ("plan_sha256","benchmark_sha256"):
            value = result.get(key)
            if isinstance(value,str) and SHA.fullmatch(value):
                self.client.log_param(run_id,key,value,synchronous=True)
        config_hash = metadata.get("config_sha256")
        if isinstance(config_hash,str) and SHA.fullmatch(config_hash):
            self.client.log_param(run_id,"model_config_sha256",config_hash,synchronous=True)
        versions = result.get("frameworks", {}) if command in ("ai-eval","h4-week") else {}
        for name in ("ragas", "deepeval"):
            value = versions.get(name)
            if isinstance(value,str) and re.fullmatch(r"[0-9][A-Za-z0-9.+-]{0,59}",value):
                self.client.log_param(run_id,name,value,synchronous=True)
        status = result.get("status")
        if status in STATUSES:
            self.client.set_tag(run_id,"tradehlt.outcome",status,synchronous=True)
        for key,value in {**metrics, **metric_summary(command,result)}.items():
            self.client.log_metric(run_id,key,value,synchronous=True)
        self.client.set_terminated(run_id,status="FAILED" if failed else "FINISHED")
        from .monitor_data import evaluation_projection
        summary = {"state":"failed" if failed else "finished","command":command,
                   "outcome":status if status in STATUSES else None,"trace_id":payload["trace_id"],
                   "metrics":metrics,"params":safe_params(command,params),"frameworks":trace.fw["versions"]}
        for key in ("plan_sha256","benchmark_sha256"):
            value = result.get(key)
            if isinstance(value,str) and SHA.fullmatch(value):
                summary[key] = value
        if isinstance(config_hash,str) and SHA.fullmatch(config_hash):
            summary["model_config_sha256"] = config_hash
        if command=="h4-week" and not failed:
            self_summary = result.get("evaluation",{})
            if self_summary.get("status")=="ai_evaluated":
                summary["evaluation"] = evaluation_projection("ai-eval",self_summary)
        if command in ("ai-eval","retrieval-eval") and not failed:
            summary["evaluation"] = evaluation_projection(command,result)
            summary["frameworks"] = {**summary["frameworks"],**{k:v for k,v in versions.items()
                                     if k in ("ragas","deepeval") and isinstance(v,str)
                                     and re.fullmatch(r"[0-9][A-Za-z0-9.+-]{0,59}",v)}}
        save_once(self.folder/"summaries"/(run_id+".json"),summary)
        return {"status":"recorded", "run_id":run_id, "trace_id":payload["trace_id"],
                "trace_file":str(self.folder/"traces"/(run_id+".json")), "metrics":metrics}


def observed(root, command, params, operation, metadata=None, *, frameworks=None):
    """An optional, separate run around one operation. Never retry an operation."""
    if command not in ("research","ai-eval","retrieval-eval","h4-week"):
        raise ValueError("Unsupported observed command")
    with redirect_stdout(sys.stderr):
        fw = frameworks or load_frameworks()
    try:
        with redirect_stdout(sys.stderr):
            tracking = Tracking(root,fw)
            trace = TraceRun(fw)
            try:
                run_id = tracking.start(command,params)
            except BaseException:
                trace.close()
                raise
    except Exception as error:
        raise ValueError(f"Observability preflight failed ({type(error).__name__}); no operation executed") from None
    trace.run_id = run_id
    trace.on_progress = lambda payload,metrics: tracking.progress(run_id,command,params,payload,metrics)
    result, failed = {}, True
    try:
        result = trace.execute(command,operation)
        failed = False
    finally:
        try:
            with redirect_stdout(sys.stderr):
                record = tracking.finish(run_id,command,trace,result,metadata or {},failed,params)
        except Exception as error:
            # Preserve published records and the original exception; make failed tracking explicit.
            record = {"status":"unavailable", "run_id":run_id, "reason":type(error).__name__}
            try:
                tracking.client.set_terminated(run_id,status="FAILED")
            except Exception:
                pass
            print(f"Observability persistence failed for {run_id}; research operation was not retried.",file=sys.stderr)
        finally:
            try:
                trace.close()
            except Exception:
                print("Observability shutdown failed; operation was not retried.",file=sys.stderr)
    return {**result, "observability":record}

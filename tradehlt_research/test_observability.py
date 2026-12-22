"""Tests of local tracking contracts plus opt-in real framework integration."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from . import observability as obs
from .admission import receipt
from .agent import research_cycle
from .evidence import digest

HAS_OBSERVABILITY = (importlib.util.find_spec("opentelemetry") is not None
                     and importlib.util.find_spec("mlflow") is not None)
if HAS_OBSERVABILITY:
    HAS_OBSERVABILITY = importlib.util.find_spec("opentelemetry.sdk") is not None


class Span:
    """A fixture for our SDK boundary, not a replacement OTel implementation."""
    def __init__(self,name):
        self.name = name
        self.attributes = {}
        self.status = SimpleNamespace(status_code="UNSET")
        self.start_time,self.end_time = 0,1_000_000

    def get_span_context(self):
        return SimpleNamespace(trace_id=123)

    def set_status(self,status):
        self.status = status

    def set_attribute(self,key,value):
        self.attributes[key] = value

    def to_json(self):
        return json.dumps({"name":self.name,"attributes":self.attributes,"status":self.status.status_code})


def fixture_frameworks():
    spans, options = [], []
    @contextmanager
    def start(name,**kwargs):
        options.append((name,kwargs))
        span = Span(name)
        try:
            yield span
        finally:
            spans.append(span)
    tracer = Mock()
    tracer.start_as_current_span.side_effect = start
    provider = Mock()
    provider.get_tracer.return_value = tracer
    exporter = Mock()
    exporter.get_finished_spans.side_effect = lambda:tuple(spans)
    client = Mock()
    client.get_experiment_by_name.return_value = None
    client.create_experiment.return_value = "1"
    def experiment(_):
        return SimpleNamespace(experiment_id="1", lifecycle_stage="active",
                               artifact_location=client.create_experiment.call_args.kwargs["artifact_location"])
    client.get_experiment.side_effect = experiment
    client.create_run.return_value = SimpleNamespace(info=SimpleNamespace(run_id="a"*32))
    trace = SimpleNamespace(Status=lambda code:SimpleNamespace(status_code=code),
                            StatusCode=SimpleNamespace(ERROR="ERROR"),
                            set_span_in_context=lambda span,ctx: ("root",span))
    fw = dict(trace=trace, context=lambda:"empty", resource=Mock(), provider=Mock(return_value=provider),
              processor=Mock(), exporter=Mock(return_value=exporter), sampler="always",
              client=Mock(return_value=client), versions={"fixture":"not-real-frameworks"})
    return fw,client,options


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/"synthetic.csv"
        with self.source.open("w",newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(["trade_id","instrument","direction","pnl_rr_net"])
            for i in range(8):
                writer.writerow([i,"SYNTHETIC","LONG" if i%2 else "SHORT",i%2])
        self.review = self.root/"review.json"
        self.review.write_text(json.dumps({"schema_version":1,"dataset_id":"RAW-TEST",
            "role":"discovery","sha256":digest(self.source.read_bytes()),
            "path":str(self.source),"reviewed_by":"fixture","review_note":"synthetic"}))
        self.approval = receipt(self.source,self.review)
        self.proposal = json.dumps({"tool":"propose_experiment","args":{"field":"direction",
            "left":"LONG","right":"SHORT","stratum":None,"prediction":"higher","reason":"secret-text",
            "confounder":"Fixture generator","evidence_ids":[]}})
        self.reflection = '{"interpretation":"private reflection","limitation":"Synthetic","next_question":"Independent review"}'

    def cycle(self,model,folder="out",observer=None):
        return research_cycle(self.source,self.root/folder,"private context",model,{},2,self.approval,
                              focus="private query", recheck=lambda:receipt(self.source,self.review),observer=observer)

    def test_shared_stage_trace_and_counts_with_no_payloads(self):
        fw,client,options = fixture_frameworks()
        replies = ['{"tool":"shell","args":{}}',
                   '{"tool":"search_research","args":{"query":"private query","limit":2}}',
                   self.proposal,self.reflection]
        model = Mock(side_effect=replies)
        baseline = self.cycle(Mock(side_effect=replies),folder="baseline")
        result = obs.observed(self.root,"research",{"orchestrator":"python","focus":"private query"},
                              lambda observer:self.cycle(model,observer=observer),frameworks=fw)
        self.assertEqual(result["measurement"],baseline["measurement"])
        self.assertEqual(model.call_count,4)
        record = result["observability"]
        self.assertEqual(record["status"],"recorded")
        self.assertEqual(record["metrics"]["llm_calls"],4)
        self.assertEqual(record["metrics"]["retrieval_calls"],2)
        self.assertEqual(record["metrics"]["rejected_tool_turns"],1)
        trace = Path(record["trace_file"]).read_text()
        for secret in ("private query","private context","private reflection","secret-text","SYNTHETIC"):
            self.assertNotIn(secret,trace)
            self.assertNotIn(secret,str(client.method_calls))
        self.assertTrue(all(not kw["record_exception"] and not kw["set_status_on_exception"] for _,kw in options))
        stages = [kw["context"] for name,kw in options if name.startswith("stage.")]
        self.assertTrue(all(ctx[0]=="root" for ctx in stages))
        self.assertTrue(fw["client"].call_args.kwargs["tracking_uri"].startswith("file:"))
        client.set_terminated.assert_called_once_with("a"*32,status="FINISHED")

    def test_failed_operation_recorded_once_and_original_error_preserved(self):
        fw,client,_ = fixture_frameworks()
        operation = Mock(side_effect=ValueError("private failure"))
        with self.assertRaisesRegex(ValueError,"private failure"):
            obs.observed(self.root,"research",{},operation,frameworks=fw)
        operation.assert_called_once()
        client.set_terminated.assert_called_once_with("a"*32,status="FAILED")
        self.assertNotIn("private failure",(self.root/"results/local_research_observability/traces"/("a"*32+".json")).read_text())

    def test_persistence_failure_does_not_repeat_operation(self):
        fw,client,_ = fixture_frameworks()
        client.log_metric.side_effect = OSError("disk error")
        operation = Mock(return_value={"status":"measured","measurement":{"value":123}})
        with redirect_stderr(io.StringIO()):
            result = obs.observed(self.root,"research",{},operation,frameworks=fw)
        operation.assert_called_once()
        self.assertEqual(result["measurement"],{"value":123})
        self.assertEqual(result["observability"]["status"],"unavailable")
        client.set_terminated.assert_called_with("a"*32,status="FAILED")

    def test_preflight_failure_before_operation(self):
        fw,client,_ = fixture_frameworks()
        client.get_experiment_by_name.return_value = SimpleNamespace(artifact_location="https://remote.invalid/",
                                        lifecycle_stage="active",experiment_id="1")
        operation = Mock()
        with self.assertRaisesRegex(ValueError,"preflight failed"):
            obs.observed(self.root,"research",{},operation,frameworks=fw)
        operation.assert_not_called()
        client.create_run.assert_not_called()

    def test_symlinked_output_rejected(self):
        folder = self.root/"results"
        folder.mkdir()
        (folder/"local_research_observability").symlink_to(self.root/"other",target_is_directory=True)
        with self.assertRaisesRegex(ValueError,"symlinked"):
            obs.local_store(self.root)

    def test_eval_metric_allowlist_excludes_unknowns_and_missing(self):
        result = {"aggregate":{"id_context_recall":{"mean":.5,"scored":1,"total":2,"secret":20},
                               "reflection_faithfulness":{"mean":None,"scored":0,"total":2},
                               "arbitrary_metric":{"mean":1.0}}, "measurement":{"pnl":50}}
        actual = obs.metric_summary("ai-eval",result)
        self.assertEqual(actual,{"id_context_recall.mean":.5,"id_context_recall.scored":1,
                                "id_context_recall.total":2,"reflection_faithfulness.scored":0,
                                "reflection_faithfulness.total":2})
        self.assertEqual(obs.metric_summary("research",result),{})

    def test_cli_opt_in_preflight_and_default(self):
        from .__main__ import main, run_observed
        from argparse import Namespace
        operation = Mock(return_value={"status":"measured"})
        with patch.object(obs,"observed") as track:
            run_observed(Namespace(observe=False),operation)
            track.assert_not_called()
        operation.assert_called_once_with(None)
        with patch("sys.argv",["agent","demo","--observe"]),redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            self.assertEqual(main(),1)

    @unittest.skipUnless(HAS_OBSERVABILITY,"optional OpenTelemetry SDK and MLflow not installed")
    def test_real_local_trace_and_mlflow_readback(self):
        result = obs.observed(self.root,"research",{"orchestrator":"python"},
                    lambda observer:self.cycle(Mock(side_effect=[self.proposal,self.reflection]),observer=observer))
        tracked = result["observability"]
        self.assertEqual(tracked["status"],"recorded")
        from mlflow import MlflowClient
        folder,uri,_ = obs.local_store(self.root)
        run = MlflowClient(tracking_uri=uri).get_run(tracked["run_id"])
        self.assertEqual(run.info.status,"FINISHED")
        self.assertEqual(run.data.metrics["llm_calls"],2.)
        self.assertEqual(run.data.params["plan_sha256"],result["plan_sha256"])
        trace = json.loads(Path(tracked["trace_file"]).read_text())
        self.assertEqual(trace["trace_id"],tracked["trace_id"])
        root = next(s for s in trace["spans"] if s["name"]=="tradehlt.research")
        self.assertIsNone(root["parent_id"])
        self.assertTrue(all(s["context"]["trace_id"]==root["context"]["trace_id"] for s in trace["spans"]))
        self.assertNotIn("private reflection",json.dumps(trace))

if __name__ == "__main__":
    unittest.main()

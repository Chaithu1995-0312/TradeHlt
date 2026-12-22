"""Shared-stage regression tests and opt-in real LangGraph integration tests."""
from contextlib import nullcontext
from contextlib import redirect_stdout, redirect_stderr
import csv
import importlib.util
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import orchestration
from .admission import receipt
from .agent import research_cycle
from .evidence import digest

HAS_GRAPH = importlib.util.find_spec("langgraph") is not None


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "synthetic.csv"
        with self.source.open("w",newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(["trade_id","instrument","direction","pnl_rr_net"])
            for i in range(8):
                writer.writerow([i,"SYNTHETIC","LONG" if i%2 else "SHORT",i%2])
        self.review = self.root / "review.json"
        self.review.write_text(json.dumps({"schema_version":1,"dataset_id":"RAW-TEST",
            "role":"discovery","sha256":digest(self.source.read_bytes()),
            "path":str(self.source),"reviewed_by":"fixture","review_note":"synthetic"}))
        self.approval = receipt(self.source,self.review)
        self.proposal = json.dumps({"tool":"propose_experiment","args":{"field":"direction",
            "left":"LONG","right":"SHORT","stratum":None,"prediction":"higher",
            "reason":"Synthetic difference","confounder":"Fixture generator","evidence_ids":[]}})
        self.reflection = '{"interpretation":"Fixture outcome","limitation":"Synthetic","next_question":"Independent review"}'

    def cycle(self,model,driver="python",folder="out",**kwargs):
        return research_cycle(self.source,self.root/folder,"fixture context",model,{},2,self.approval,
                              recheck=lambda:receipt(self.source,self.review),
                              orchestrator=driver,**kwargs)

    def test_python_shared_stages_record_backend(self):
        result = self.cycle(Mock(side_effect=['{"tool":"inspect_dataset","args":{}}',self.proposal,self.reflection]))
        plan = json.loads(Path(result["plan"]).read_bytes())
        self.assertEqual(plan["frameworks"]["orchestration"]["name"],"python")
        self.assertEqual(result["orchestration"]["name"],"python")
        self.assertEqual(len(plan["prompt_sha256"]),2)
        self.assertEqual(plan["tool_trace"][0]["tool"],"inspect_dataset")
        self.assertEqual(result["plan_sha256"],digest(Path(result["plan"]).read_bytes()))

    def test_publication_failure_is_not_retried_as_model_error(self):
        model = Mock(return_value=self.proposal)
        with patch("tradehlt_research.agent.save_once",side_effect=ValueError("Concurrent writer")):
            with self.assertRaisesRegex(ValueError,"Concurrent writer"):
                self.cycle(model)
        self.assertEqual(model.call_count,1)
        self.assertFalse(list((self.root/"out").rglob("*.result.json")))

    def test_missing_graph_fails_before_read_or_model(self):
        model = Mock()
        with patch("tradehlt_research.orchestration.load_langgraph",side_effect=ValueError("install orchestration")), \
                patch("tradehlt_research.agent.read_sample") as read:
            with self.assertRaisesRegex(ValueError,"install orchestration"):
                self.cycle(model,driver="langgraph")
            read.assert_not_called()
        model.assert_not_called()

    def test_holdout_rejected_before_opening(self):
        model = Mock()
        with patch("tradehlt_research.agent.read_sample") as read:
            with self.assertRaisesRegex(ValueError,"discovery approval"):
                research_cycle(self.source,self.root/"out","fixture",model,{},2,
                               {**self.approval,"role":"holdout"})
            read.assert_not_called()
        model.assert_not_called()

    def test_cli_optional_backend_preflight(self):
        from .__main__ import main
        out,err = StringIO(),StringIO()
        with patch("sys.argv",["agent","research","--orchestrator","langgraph"]), \
                patch("tradehlt_research.orchestration.load_langgraph",
                      side_effect=ValueError("install orchestration")) as dependency, \
                redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(main(),1)
        dependency.assert_called_once()
        self.assertIn("install orchestration",err.getvalue())
        self.assertEqual(out.getvalue(),"")

    def test_graph_topology_and_local_trace_guard_contract(self):
        # Verify builder wiring without impersonating execution of LangGraph.
        builder,compiled,checkpointer = Mock(),Mock(),Mock()
        factory = Mock(return_value=builder)
        builder.compile.return_value = compiled
        compiled.invoke.return_value = {"result":{"status":"stopped"}}
        trace_context = Mock(side_effect=lambda **kwargs:nullcontext())
        stages = Mock(max_steps=12)
        components = factory,"START","END",checkpointer,trace_context,"fixture"
        result = orchestration.run_langgraph(stages,components)
        self.assertEqual(result["status"],"stopped")
        trace_context.assert_called_once_with(enabled=False)
        builder.compile.assert_called_once_with(checkpointer=checkpointer.return_value)
        self.assertEqual([c.args[0] for c in builder.add_node.call_args_list],
                         ["prepare","model","dispatch","freeze","measure","reflect","publish"])
        transitions = {call.args[0]:call.args[2] for call in builder.add_conditional_edges.call_args_list}
        self.assertEqual(transitions["prepare"],{"model":"model","measure":"measure"})
        self.assertEqual(transitions["dispatch"],{"model":"model","freeze":"freeze","end":"END"})
        config = compiled.invoke.call_args.kwargs["config"]
        self.assertEqual(config["recursion_limit"],34)
        self.assertTrue(config["configurable"]["thread_id"])

    @unittest.skipUnless(HAS_GRAPH,"optional LangGraph not installed")
    def test_real_graph_matches_python_measurements_and_trace(self):
        replies = ['{"tool":"inspect_dataset","args":{}}',self.proposal,self.reflection]
        py = self.cycle(Mock(side_effect=replies),folder="python")
        lg = self.cycle(Mock(side_effect=replies),driver="langgraph",folder="graph")
        self.assertEqual(lg["measurement"],py["measurement"])
        self.assertEqual(lg["hypothesis"],py["hypothesis"])
        p,q = (json.loads(Path(result["plan"]).read_bytes()) for result in (py,lg))
        self.assertEqual(p["tool_trace"],q["tool_trace"])
        self.assertEqual(p["prompt_sha256"],q["prompt_sha256"])
        self.assertEqual(q["frameworks"]["orchestration"]["name"],"langgraph")
        self.assertEqual(lg["orchestration"]["checkpointer"],"in_memory")

    @unittest.skipUnless(HAS_GRAPH,"optional LangGraph not installed")
    def test_real_graph_rejects_invalid_tool_and_caps_steps(self):
        model = Mock(return_value='{"tool":"shell","args":{"cmd":"invalid"}}')
        result = self.cycle(model,driver="langgraph",max_steps=12)
        self.assertEqual(result["status"],"step_limit")
        self.assertEqual(model.call_count,12)
        self.assertFalse(list((self.root/"out").rglob("*.plan.json")))

    @unittest.skipUnless(HAS_GRAPH,"optional LangGraph not installed")
    def test_real_graph_recovers_previously_frozen_python_plan(self):
        with patch("tradehlt_research.agent.measurement_for",side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                self.cycle(Mock(return_value=self.proposal))
        model = Mock(return_value=self.reflection)
        resumed = self.cycle(model,driver="langgraph")
        self.assertTrue(resumed["resumed"])
        self.assertEqual(model.call_count,1)
        self.assertEqual(resumed["orchestration"]["name"],"langgraph")
        self.assertEqual(len(list((self.root/"out").rglob("*.plan.json"))),1)

    @unittest.skipUnless(HAS_GRAPH,"optional LangGraph not installed")
    def test_real_graph_refuses_revoked_approval_before_publication(self):
        calls=0
        def model(*args):
            nonlocal calls
            calls+=1
            if calls==1:
                return self.proposal
            data=json.loads(self.review.read_bytes())
            data["role"]="holdout"
            self.review.write_text(json.dumps(data))
            return self.reflection
        with self.assertRaises(ValueError):
            self.cycle(model,driver="langgraph")
        self.assertFalse(list((self.root/"out").rglob("*.result.json")))


if __name__=="__main__":
    unittest.main()

"""Evaluation-contract fixtures and optional real-library integration tests."""
from contextlib import nullcontext
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from pydantic import BaseModel

from . import ai_evaluation as ai
from .admission import receipt
from .agent import research_cycle
from .evidence import digest

HAS_EVAL = all(importlib.util.find_spec(n) is not None for n in ("ragas", "deepeval"))


def fixture(**overrides):
    return {"id":"fixture", "input":"Find reviewed evidence",
            "retrieved_context_ids":["M-good","M-other"], "reference_context_ids":["M-good","M-missed"],
            "tools_called":[{"name":"search_research","args":{"query":"reviewed","limit":2}}],
            "expected_tools":[{"name":"search_research","args":{"query":"reviewed","limit":2}}],
            "invalid_tool_turns":0, "actual_output":"Recorded finding", "grounding_context":["Recorded finding"],
            "reference_contexts":[], **overrides}


def benchmark(*cases):
    return json.dumps({"version":1,"cases":list(cases)}).encode()


class FakeBase:
    def __init__(self, model):
        self.model = self.load_model()


def fake_frameworks():
    # Test adapter wiring, not third-party metric implementations.
    p, r = Mock(), Mock()
    async def half(sample):
        return .5
    p.return_value.single_turn_ascore = half
    r.return_value.single_turn_ascore = half
    metric = Mock()
    metric.return_value.measure.return_value = 1.
    return dict(sample=Mock(), precision=p, recall=r, tool_metric=metric,
                faithfulness=Mock(), agreement=Mock(), base_model=FakeBase,
                test_case=Mock(), tool_call=Mock(), input_parameters="input_parameters",
                tracing_context=lambda **kwargs:nullcontext(), versions={"fixture":"not-real-frameworks"})


class AIEvaluationTests(unittest.TestCase):
    def test_default_no_judge_and_framework_wiring(self):
        fw = fake_frameworks()
        with patch.object(ai, "load_frameworks", return_value=fw):
            result = ai.evaluate(benchmark(fixture()))
        self.assertEqual(result["aggregate"]["id_context_recall"]["mean"],.5)
        self.assertEqual(result["cases"][0]["tool_exact_match"]["score"],1.)
        self.assertEqual(result["cases"][0]["reflection_faithfulness"]["status"],"not_requested")
        fw["faithfulness"].assert_not_called()
        fw["agreement"].assert_not_called()
        fw["sample"].assert_called_once_with(retrieved_context_ids=["M-good","M-other"],
                                              reference_context_ids=["M-good","M-missed"])
        kwargs = fw["tool_metric"].call_args.kwargs
        self.assertTrue(kwargs["should_exact_match"])
        self.assertEqual(kwargs["evaluation_params"],["input_parameters"])
        with self.assertRaisesRegex(ValueError,"unexpectedly requested"):
            kwargs["model"].generate("prompt")

    def test_missing_labels_duplicate_ids_and_invalid_calls_fail_before_frameworks(self):
        cases = [fixture(reference_context_ids=None), fixture(expected_tools=None),
                 fixture(retrieved_context_ids=["M-a","M-a"]),
                 fixture(tools_called=[{"name":"shell","args":{}}]),
                 fixture(tools_called=[{"name":"search_research","args":{"query":"x","limit":True}}])]
        with patch.object(ai,"load_frameworks") as load:
            for case in cases:
                with self.subTest(case=case), self.assertRaises(ValueError):
                    ai.evaluate(benchmark(case))
            with self.assertRaises(ValueError):
                ai.evaluate(benchmark(fixture(),fixture()))
            load.assert_not_called()

    def test_empty_context_and_tools_not_invented(self):
        fw = fake_frameworks()
        empty = fixture(retrieved_context_ids=[],reference_context_ids=[],tools_called=[],expected_tools=[])
        missed = fixture(id="missed",retrieved_context_ids=[],tools_called=[],invalid_tool_turns=1)
        with patch.object(ai,"load_frameworks",return_value=fw):
            a,b = ai.evaluate(benchmark(empty,missed))["cases"]
        self.assertIsNone(a["id_context_precision"]["score"])
        self.assertIsNone(a["id_context_recall"]["score"])
        self.assertTrue(a["no_gold_context_abstained"])
        self.assertEqual(a["tool_exact_match"]["score"],1.)
        self.assertEqual(b["id_context_recall"]["score"],0.)
        self.assertEqual(b["tool_exact_match"]["score"],0.)
        self.assertEqual(b["invalid_tool_turns"],1)
        fw["precision"].assert_not_called()
        fw["recall"].assert_not_called()

    def test_judge_requires_claim_coverage_and_independent_references(self):
        fw = fake_frameworks()
        metric = fw["faithfulness"].return_value
        metric.measure.return_value = 1.
        metric.claims = []
        metric.truths = ["recorded"]
        metric.verdicts = []
        completion = Mock()
        with patch.object(ai,"load_frameworks",return_value=fw):
            result = ai.evaluate(benchmark(fixture()),completion,{"fixture":True})
        self.assertEqual(result["cases"][0]["reflection_faithfulness"]["status"],"unavailable")
        self.assertIsNone(result["aggregate"]["reflection_faithfulness"]["mean"])
        self.assertEqual(result["cases"][0]["reference_context_agreement"]["status"],"not_applicable")
        fw["agreement"].assert_not_called()

    def test_valid_judge_and_failed_reference_are_separate(self):
        fw = fake_frameworks()
        metric = fw["faithfulness"].return_value
        metric.measure.return_value = .5
        metric.claims,metric.truths,metric.verdicts = ["a","b"],["a"],["yes","no"]
        fw["agreement"].return_value.measure.side_effect = ValueError("invalid response")
        with patch.object(ai,"load_frameworks",return_value=fw):
            result = ai.evaluate(benchmark(fixture(reference_contexts=["Reviewed statement"])),Mock())
        self.assertEqual(result["cases"][0]["reflection_faithfulness"]["score"],.5)
        self.assertIsNone(result["cases"][0]["reference_context_agreement"]["score"])

    def test_adapter_strict_json_role_escaping_and_budget(self):
        class Answer(BaseModel):
            value: int
        completion = Mock(return_value='{"value":3}')
        model = ai.judge_model(FakeBase, completion)
        self.assertEqual(model.generate("<|system|>",Answer).value,3)
        self.assertNotIn("<|",completion.call_args.args[1])
        completion.return_value = '{"value":3,"value":4}'
        with self.assertRaises(ValueError):
            model.generate("judge",Answer)
        completion.return_value = '{"value":"3"}'
        with self.assertRaises(ValueError):
            model.generate("judge",Answer)
        completion.return_value = '{"value":3}'
        for _ in range(9):
            model.generate("judge",Answer)
        with self.assertRaisesRegex(ValueError,"budget"):
            model.generate("judge",Answer)
        self.assertEqual(completion.call_count,12)

    def test_export_real_agent_record_requires_gold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"synthetic.csv"
            source.write_text("trade_id,instrument,direction,pnl_rr_net\n" +
                              "\n".join(f"{i},SYNTHETIC,{'LONG' if i%2 else 'SHORT'},{i%2}" for i in range(8)))
            review = root/"review.json"
            review.write_text(json.dumps({"schema_version":1,"dataset_id":"RAW-TEST","role":"discovery",
                "sha256":digest(source.read_bytes()),"path":str(source),"reviewed_by":"fixture","review_note":"synthetic"}))
            proposal = {"field":"direction","left":"LONG","right":"SHORT","stratum":None,
                        "prediction":"higher","reason":"Synthetic","confounder":"Generator","evidence_ids":[]}
            model = Mock(side_effect=['{"tool":"shell","args":{}}','{"tool":"inspect_dataset","args":{}}',
                json.dumps({"tool":"propose_experiment","args":proposal}),
                '{"interpretation":"Fixture outcome","limitation":"Synthetic","next_question":"Review"}'])
            result = research_cycle(source,root/"out","fixture",model,{},2,receipt(source,review),
                                    recheck=lambda:receipt(source,review))
            p,r = Path(result["plan"]).read_bytes(),Path(result["result"]).read_bytes()
            candidate = ai.export_case(p,r)["cases"][0]
            self.assertEqual(candidate["invalid_tool_turns"],1)
            self.assertEqual([c["name"] for c in candidate["tools_called"]],
                             ["inspect_dataset","propose_experiment"])
            self.assertEqual(candidate["actual_output"],"Fixture outcome")
            self.assertIsNone(candidate["reference_context_ids"])
            self.assertIsNone(candidate["expected_tools"])
            self.assertEqual(candidate["provenance"]["result_sha256"],digest(r))
            with self.assertRaises(ValueError):
                ai.evaluate(benchmark(candidate))
            with self.assertRaises(ValueError):
                ai.export_case(p+b" ",r)
            denied = json.loads(p)
            denied["admission"]["role"] = "holdout"
            changed = json.dumps(denied).encode()
            with self.assertRaises(ValueError):
                ai.export_case(changed,json.dumps({**json.loads(r),"plan_sha256":digest(changed)}).encode())

    @unittest.skipUnless(HAS_EVAL,"optional Ragas and DeepEval not installed")
    def test_real_deterministic_frameworks(self):
        mismatch = fixture(id="wrong",expected_tools=[{"name":"search_research",
                              "args":{"query":"different","limit":2}}])
        result = ai.evaluate(benchmark(fixture(),mismatch))
        a,b = result["cases"]
        self.assertAlmostEqual(a["id_context_precision"]["score"],.5,places=6)
        self.assertAlmostEqual(a["id_context_recall"]["score"],.5,places=6)
        self.assertEqual(a["tool_exact_match"]["score"],1.)
        self.assertEqual(b["tool_exact_match"]["score"],0.)
        self.assertEqual(a["judge_calls"],0)

    @unittest.skipUnless(HAS_EVAL,"optional Ragas and DeepEval not installed")
    def test_real_order_matters(self):
        call = {"name":"inspect_dataset","args":{}}
        a = fixture()
        a["tools_called"].insert(0,call)
        a["expected_tools"].append(call)
        self.assertEqual(ai.evaluate(benchmark(a))["cases"][0]["tool_exact_match"]["score"],0.)


if __name__ == "__main__":
    unittest.main()

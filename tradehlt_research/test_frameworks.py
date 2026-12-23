"""Framework integration tests; all documents and gold labels are synthetic."""
import json
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import contracts
from .evidence import digest
from .memory import Memory
from .retrieval_eval import evaluate


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "notes.md"
        self.path.write_text(
            "# Synthetic research notes\n"
            "AN-031 volatility compression was reviewed for selection bias.\n"
            "AN-032 cross-market information used gold and silver quotes.\n"
            "AN-033 selective prediction compared a no-trade policy.\n"
            "AN-034 tick execution measured spread and latency.\n"
            "Unrelated weather and bicycle maintenance.\n", encoding="utf-8")
        self.sha = digest(self.path.read_bytes())
        self.memory = Memory.load([self.path])

    def test_pydantic_strict_tool_schema(self):
        enabled = ("inspect_dataset","search_research","stop")
        self.assertEqual(contracts.tool_call('{"tool":"search_research","args":{"query":"spread","limit":2}}',enabled),
                         ("search_research",{"query":"spread","limit":2}))
        for raw in (
            '{"tool":"search_research","args":{"query":"spread","limit":"2"}}',
            '{"tool":"search_research","args":{"query":"spread","limit":true}}',
            '{"tool":"search_research","args":{"query":"spread","limit":6}}',
            '{"tool":"inspect_dataset","args":{"extra":null}}',
            '{"tool":"inspect_features","args":{}}',
            '{"tool":"stop","tool":"inspect_dataset","args":{}}',
            '{"tool":"stop","args":{"reason":"   "}}',
            '{"tool":"stop","args":{"reason":NaN}}',
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                contracts.tool_call(raw,enabled)
        schema = contracts.tool_schemas(enabled)
        self.assertFalse(schema["search_research"]["additionalProperties"])
        self.assertEqual(schema["search_research"]["properties"]["limit"]["maximum"],5)

    def test_exact_ids_and_unknown_query(self):
        self.assertEqual(self.memory.search("AN-034",1)[0]["line"],5)
        self.assertEqual(self.memory.search("selective prediction",1)[0]["line"],4)
        self.assertEqual(self.memory.search("completelyunknownword"),[])
        self.assertEqual(self.memory.backend["name"],"sklearn_tfidf_cosine")
        self.assertEqual(self.memory.search("spread"),self.memory.search("spread"))

    def test_labeled_retrieval_comparison(self):
        questions = [("AN-031",2),("cross-market silver",3),
                     ("selective prediction no-trade",4),("spread latency",5),
                     ("bicycle maintenance",6)]
        raw = json.dumps({"version":1,"cases":[{"query":q,"relevant":[{"sha256":self.sha,"line":line}]}
                                              for q,line in questions]})
        result = evaluate(self.memory,raw,k=1)
        self.assertEqual(result["count"],5)
        self.assertEqual(result["aggregate"]["tfidf"]["mean_recall"],1.)
        self.assertGreaterEqual(result["aggregate"]["tfidf"]["mrr"],result["aggregate"]["legacy"]["mrr"])
        with self.assertRaisesRegex(ValueError,"Gold labels"):
            evaluate(self.memory,raw.replace(self.sha,"0"*64),k=1)

    def test_zero_tokens(self):
        path = self.path.with_name("empty.txt")
        path.write_text("-?\n!!\n",encoding="utf-8")
        self.assertEqual(Memory.load([path]).search("spread"),[])

    def test_cli_retrieval_only(self):
        from .__main__ import main
        from .test_semantic import save_bow_model
        benchmark = self.path.with_name("benchmark.json")
        benchmark.write_text(json.dumps({"version":1,"cases":[{"query":"AN-034",
                             "relevant":[{"sha256":self.sha,"line":5}]}]}),encoding="utf-8")
        model = save_bow_model(self.path.with_name("bow"),["AN-031","AN-032","AN-033","AN-034","research","bicycle"])
        for args in (["memory-search","--focus","AN-034"],
                     ["retrieval-eval","--benchmark",str(benchmark)]):
            out, err = StringIO(), StringIO()
            with patch("sys.argv",["agent",*args,"--memory",str(self.path),"--top-k","1",
                                    "--repo",str(self.path.parent),"--embedding-model",str(model)]), \
                    redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main(),0,err.getvalue())
            value = json.loads(out.getvalue())
            self.assertEqual(value["backend"]["name"],"hybrid_rrf")
            if args[0]=="memory-search":
                self.assertEqual(value["hits"][0]["line"],5)
            else:
                self.assertEqual(value["aggregate"]["tfidf"]["mrr"],1.)


if __name__ == "__main__":
    unittest.main()

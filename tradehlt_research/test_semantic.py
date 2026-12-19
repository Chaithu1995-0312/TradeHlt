"""Semantic adapter contract tests; real-library smokes are separately gated."""
import importlib.util
import json
import os
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from .memory import Memory, reciprocal_rank_fusion
from .retrieval_eval import evaluate
from .semantic import model_identity


class FixtureModel:
    """Fake normalized vectors to exercise wiring, NOT a trained embedder."""
    def __init__(self,*args,**kwargs):
        pass

    def encode(self,texts,**kwargs):
        rows = []
        for text in texts:
            if any(word in text.lower() for word in ("compression","squeeze","volatility")):
                rows.append([1.,0.,0.])
            elif any(word in text.lower() for word in ("spread","liquidity","execution")):
                rows.append([0.,1.,0.])
            else:
                rows.append([0.,0.,1.])
        return np.array(rows)


class FixtureCollection:
    def __init__(self):
        self.rows = {}
        self.add_arguments = []

    def add(self,**kwargs):
        self.add_arguments.append(kwargs)
        self.rows.update(zip(kwargs["ids"],kwargs["embeddings"]))

    def count(self):
        return len(self.rows)

    def query(self,query_embeddings,n_results,include):
        q = query_embeddings[0]
        ranking = sorted(((cid,1.-float(np.dot(q,v))) for cid,v in self.rows.items()),
                         key=lambda row:(row[1],row[0]))[:n_results]
        return {"ids":[[cid for cid,_ in ranking]],"distances":[[d for _,d in ranking]]}


class SemanticTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.model_path = self.root / "local-model"
        self.model_path.mkdir()
        (self.model_path / "modules.json").write_text("[]",encoding="utf-8")
        (self.model_path / "fixture.bin").write_bytes(b"fixture only")
        self.note = self.root / "notes.md"
        self.note.write_text("Volatility compression study AN-031.\n"
                             "Spread and execution study AN-034.\n",encoding="utf-8")
        (self.root / "unselected.md").write_text("Private unselected record.",encoding="utf-8")
        self.collection = FixtureCollection()
        self.client = Mock()
        self.client.create_collection.return_value = self.collection
        self.chroma = Mock()
        self.chroma.EphemeralClient.return_value = self.client
        self.factory = Mock(side_effect=FixtureModel)
        self.settings = Mock(side_effect=lambda **kw:kw)

    def load_fixture(self,method="hybrid"):
        with patch("tradehlt_research.semantic.local_libraries",return_value=(self.factory,self.chroma,self.settings)), \
                patch("tradehlt_research.semantic.version",return_value="fixture"):
            memory = Memory.load([self.note],method=method,embedding_model=self.model_path)
        self.addCleanup(memory.close)
        return memory

    def test_local_only_vector_scope_and_query(self):
        memory = self.load_fixture()
        self.factory.assert_called_once_with(str(self.model_path),device="cpu",local_files_only=True,trust_remote_code=False)
        self.settings.assert_called_once_with(anonymized_telemetry=False)
        options = self.client.create_collection.call_args.kwargs
        self.assertIsNone(options["embedding_function"])
        self.assertEqual(options["configuration"],{"hnsw":{"space":"cosine"}})
        self.assertEqual(len(memory.entries),2)
        self.assertEqual(set(self.collection.rows),{e["id"] for e in memory.entries})
        self.assertTrue(all(set(args)=={"ids","embeddings"} for args in self.collection.add_arguments))
        result = memory.compare("squeeze",1)
        self.assertEqual(result["tfidf"],[])
        self.assertEqual(result["semantic"][0]["line"],1)
        self.assertEqual(result["hybrid"][0]["line"],1)
        self.assertEqual(memory.backend["method"],"hybrid")
        self.assertEqual(memory.backend["semantic"]["dimension"],3)
        self.assertEqual(memory.backend["semantic"]["model_tree_sha256"],model_identity(self.model_path)[1]["model_tree_sha256"])
        memory.close()
        self.client.delete_collection.assert_called_once_with(options["name"])

    def test_all_methods_report_and_no_answer(self):
        memory = self.load_fixture()
        sha = memory.sources[0]["sha256"]
        cases = [{"query":"squeeze","relevant":[{"sha256":sha,"line":1}]},
                 {"query":"spread","relevant":[{"sha256":sha,"line":2}]},
                 {"query":"unrelated unknown","relevant":[]}]
        report = evaluate(memory,json.dumps({"version":1,"cases":cases}),k=1)
        self.assertEqual(set(report["aggregate"]),{"legacy","tfidf","semantic","hybrid"})
        self.assertEqual(report["answerable_count"],2)
        self.assertEqual(report["no_answer_count"],1)
        self.assertEqual(report["aggregate"]["tfidf"]["mean_recall"],.5)
        self.assertEqual(report["aggregate"]["semantic"]["mean_recall"],1.)
        self.assertEqual(report["aggregate"]["tfidf"]["no_answer_abstention_rate"],1.)
        self.assertEqual(report["aggregate"]["semantic"]["no_answer_abstention_rate"],0.)
        # This is a scripted integration fixture, not measured embedding quality.

    def test_invalid_dense_output_rejected(self):
        memory = self.load_fixture("semantic")
        with patch.object(self.collection,"query",return_value={"ids":[["unreviewed"]],"distances":[[0.]]}):
            with self.assertRaises(ValueError):
                memory.search("squeeze",1)
        with patch.object(memory.semantic_index.model,"encode",return_value=np.array([[np.nan,0.,1.]])):
            with self.assertRaisesRegex(ValueError,"Invalid embedding"):
                memory.search("squeeze",1)

    def test_require_explicit_model_and_dependencies(self):
        with self.assertRaises(ValueError):
            Memory.load([self.note],method="semantic")
        with self.assertRaises(ValueError):
            Memory.load([self.note],embedding_model=self.model_path)
        with patch("tradehlt_research.semantic.local_libraries",side_effect=ValueError("Semantic retrieval requires dependencies")):
            with self.assertRaisesRegex(ValueError,"requires dependencies"):
                Memory.load([self.note],method="hybrid",embedding_model=self.model_path)
        with self.assertRaises(ValueError):
            Memory.load([self.note],method="hybrid",embedding_model=self.root)

    def test_model_fingerprint_changes(self):
        before = model_identity(self.model_path)[1]["model_tree_sha256"]
        (self.model_path / "fixture.bin").write_bytes(b"changed")
        after = model_identity(self.model_path)[1]["model_tree_sha256"]
        self.assertNotEqual(before,after)

    def test_rrf_consensus_and_determinism(self):
        a,b,c = ({"id":x} for x in ("a","b","c"))
        results = reciprocal_rank_fusion([a,b],[c,b],3)
        self.assertEqual([item["id"] for item in results],["b","a","c"])
        self.assertEqual(len({item["id"] for item in results}),3)

    def test_cli_hybrid_cleans_collection(self):
        from .__main__ import main
        out,err = StringIO(),StringIO()
        argv = ["agent","memory-search","--memory",str(self.note),"--focus","squeeze",
                "--retrieval","hybrid","--embedding-model",str(self.model_path),"--top-k","1"]
        with patch("sys.argv",argv),patch("tradehlt_research.semantic.local_libraries",
                return_value=(self.factory,self.chroma,self.settings)), \
                patch("tradehlt_research.semantic.version",return_value="fixture"), \
                redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(main(),0,err.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["hits"][0]["line"],1)
        self.client.delete_collection.assert_called_once()

    @unittest.skipUnless(importlib.util.find_spec("chromadb"),"optional ChromaDB not installed")
    def test_real_chroma_with_fixture_vectors(self):
        import chromadb
        from chromadb.config import Settings
        with patch("tradehlt_research.semantic.local_libraries",return_value=(FixtureModel,chromadb,Settings)), \
                patch("tradehlt_research.semantic.version",return_value="fixture"):
            memory = Memory.load([self.note],method="hybrid",embedding_model=self.model_path)
        try:
            self.assertEqual(memory.compare("squeeze",1)["semantic"][0]["line"],1)
        finally:
            memory.close()

    @unittest.skipUnless(os.environ.get("TRADEHLT_TEST_EMBEDDING_MODEL") and
                         importlib.util.find_spec("sentence_transformers") and
                         importlib.util.find_spec("chromadb"), "real local embedding model and semantic extra required")
    def test_real_local_embedding_and_chroma(self):
        memory = Memory.load([self.note],method="hybrid",embedding_model=os.environ["TRADEHLT_TEST_EMBEDDING_MODEL"])
        try:
            rows = memory.compare("volatility compression",2)
            self.assertEqual(set(rows),{"tfidf","semantic","hybrid"})
            self.assertEqual({item["id"] for item in rows["semantic"]},{item["id"] for item in memory.entries})
            self.assertGreater(memory.backend["semantic"]["dimension"],0)
        finally:
            memory.close()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers") and
                         importlib.util.find_spec("chromadb"),"optional semantic libraries not installed")
    def test_real_libraries_with_saved_bow_fixture(self):
        # A real library round trip with no network model or pretrained weights.
        # This verifies the APIs, not dense-model semantic quality.
        from sentence_transformers import SentenceTransformer, models
        folder = self.root / "bow-fixture"
        model = SentenceTransformer(modules=[models.BoW(
            vocab=["volatility","compression","spread","execution","study"])],device="cpu")
        model.save(str(folder))
        memory = Memory.load([self.note],method="hybrid",embedding_model=folder)
        try:
            self.assertEqual(memory.compare("volatility compression",1)["semantic"][0]["line"],1)
            self.assertEqual(memory.backend["semantic"]["dimension"],5)
        finally:
            memory.close()


if __name__ == "__main__":
    unittest.main()

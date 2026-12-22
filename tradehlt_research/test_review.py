"""Hold-out check, human decision log and the Ollama option. All data is synthetic."""
import io
import json
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from . import loop, review
from .__main__ import main
from .admission import receipt
from .evidence import digest
from .model import complete, ollama_spec

ANSWER = json.dumps({"choice": 1, "prediction": "higher", "reason": "Trend days favour longs",
                     "confounder": "Most longs fell in one month"})


def trades(prefix, longs, shorts):
    rows = ["trade_id,instrument,direction,session,pnl_rr_net"]
    for i, r in enumerate(longs):
        rows.append(f"{prefix}L{i},XAUUSD,LONG,{'LONDON' if i % 2 else 'NY'},{r}")
    for i, r in enumerate(shorts):
        rows.append(f"{prefix}S{i},XAUUSD,SHORT,{'LONDON' if i % 2 else 'NY'},{r}")
    return "\n".join(rows) + "\n"


STRONG = trades("D", [1.5 if i % 4 else -1 for i in range(40)], [-1 if i % 4 else 1 for i in range(40)])
HOLD_GOOD = trades("H", [1.2 if i % 5 else -1 for i in range(40)], [-1 if i % 5 else 0.8 for i in range(40)])
HOLD_FLAT = trades("H", [1 if i % 2 else -1 for i in range(40)], [-1 if i % 2 else 1 for i in range(40)])


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.discovery = self.write("discovery.csv", STRONG)
        self.admission = receipt(self.discovery, self.manifest("disc.json", "discovery.csv", "discovery"), self.root)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def manifest(self, name, target, role):
        doc = {"schema_version": 1, "dataset_id": target.split(".")[0], "role": role,
               "sha256": digest((self.root / target).read_bytes()), "reviewed_by": "operator",
               "review_note": "synthetic", "path": target}
        return self.write(name, json.dumps(doc))

    def measured(self):
        out = self.root / "results/local_research/reviewed-v3/discovery"
        result = loop.cycle(self.discovery, out, "instructions", lambda s, t: ANSWER, {"provider": "test"},
                            20, admission=self.admission)
        self.assertEqual(result["measurement"]["outcome"], "direction_matched")
        return Path(result["plan"])

    def holdout(self, text, plan):
        source = self.write("holdout.csv", text)
        return review.holdout_check(self.root, plan, source, self.manifest("hold.json", "holdout.csv", "holdout"))

    def test_admit_after_passed_holdout_and_chain(self):
        plan = self.measured()
        check = self.holdout(HOLD_GOOD, plan)
        self.assertTrue(check["passed"])
        self.assertLessEqual(check["zero_edge_baseline"]["p_value"], 0.05)
        record = review.decide(self.root, plan, "admit", "Replicated on hold-out", "chaithanya")
        self.assertEqual(record["kind"], "HYPOTHESIS_ADMITTED")
        self.assertIsNone(record["prev_sha256"])
        self.assertIn("grants no trading authority", record["next_gate"])
        with self.assertRaisesRegex(ValueError, "already has a decision"):
            review.decide(self.root, plan, "reject", "Changed my mind", "chaithanya")
        logged = review.log(self.root)
        self.assertEqual((logged["status"], logged["admitted"], logged["rejected"]), ("chain_intact", 1, 0))

    def test_holdout_is_deterministic_and_written_once(self):
        plan = self.measured()
        first = self.holdout(HOLD_GOOD, plan)
        with self.assertRaisesRegex(ValueError, "already saved"):
            self.holdout(HOLD_GOOD, plan)
        settings = review.policy()
        again = review.null_p_value(review.read_sample(self.root / "holdout.csv"),
                                    review.comparison(review.parse(plan.read_bytes())), 20, settings)
        self.assertEqual(again, first["zero_edge_baseline"]["p_value"])

    def test_flat_holdout_blocks_admit_but_reject_is_logged(self):
        plan = self.measured()
        check = self.holdout(HOLD_FLAT, plan)
        self.assertFalse(check["passed"])
        with self.assertRaisesRegex(ValueError, "passed hold-out"):
            review.decide(self.root, plan, "admit", "Looks good", "chaithanya")
        record = review.decide(self.root, plan, "reject", "Did not replicate", "chaithanya")
        self.assertEqual(record["kind"], "HYPOTHESIS_REJECTED")
        self.assertIsNotNone(record["holdout_sha256"])

    def test_admit_without_holdout_refused_reject_allowed(self):
        plan = self.measured()
        with self.assertRaisesRegex(ValueError, "run holdout-check first"):
            review.decide(self.root, plan, "admit", "Trust me", "chaithanya")
        self.assertIsNone(review.decide(self.root, plan, "reject", "Not worth testing", "chaithanya")["holdout_sha256"])

    def test_holdout_must_be_separate_reviewed_data(self):
        plan = self.measured()
        with self.assertRaisesRegex(ValueError, "is the discovery file"):
            self.holdout(STRONG, plan)
        with self.assertRaisesRegex(ValueError, "shares 80 trade IDs"):
            self.holdout(HOLD_GOOD.replace(",H", ",D").replace("\nH", "\nD"), plan)
        source = self.write("holdout2.csv", HOLD_GOOD)
        with self.assertRaisesRegex(ValueError, "reviewed holdout data"):
            review.holdout_check(self.root, plan, source, self.manifest("h2.json", "holdout2.csv", "discovery"))
        with self.assertRaisesRegex(ValueError, "explicit operator-reviewed receipt"):
            review.holdout_check(self.root, plan, source, None)

    def test_edited_plan_or_log_is_refused(self):
        plan = self.measured()
        self.holdout(HOLD_GOOD, plan)
        review.decide(self.root, plan, "admit", "Replicated", "chaithanya")
        path = self.root / review.policy()["decision_log"]
        path.write_bytes(path.read_bytes().replace(b"Replicated", b"Replicatex"))
        with self.assertRaisesRegex(ValueError, "line 1 was edited"):
            review.log(self.root)
        plan.write_bytes(plan.read_bytes().replace(b"Trend", b"Range"))
        with self.assertRaisesRegex(ValueError, "plan changed"):
            review.decide(self.root, plan, "reject", "x", "y")

    def test_cli_review_commands(self):
        plan = self.measured()
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.argv", ["x", "review", "--repo", str(self.root), "--plan", str(plan),
                                "--decision", "reject", "--reason", "Weak", "--reviewer", "op"]), \
                redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(), 0)
        self.assertEqual(json.loads(out.getvalue())["kind"], "HYPOTHESIS_REJECTED")
        with patch("sys.argv", ["x", "review", "--repo", str(self.root), "--plan", str(plan)]), \
                redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(main(), 1)
        self.assertIn("--decision, --reason and --reviewer", err.getvalue())


class OllamaTests(unittest.TestCase):
    GATE = {"chat_temperature": 0.1, "chat_max_tokens": 64, "chat_stop_sequences": ["</s>"]}

    def test_spec_is_loopback_only(self):
        self.assertEqual(ollama_spec("http://localhost:11434", "qwen2.5:7b-instruct")["host"], "127.0.0.1")
        for url in ("http://10.0.0.5:11434", "https://127.0.0.1:11434", "http://u:p@127.0.0.1:1", "http://127.0.0.1:1/x"):
            with self.assertRaises(ValueError):
                ollama_spec(url, "qwen2.5:7b-instruct")
        with self.assertRaises(ValueError):
            ollama_spec("http://127.0.0.1:11434", "bad model; rm")

    def test_chat_call_uses_active_sampling(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["path"] = self.path
                seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                body = json.dumps({"message": {"role": "assistant", "content": " {\"ok\":1} "}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        spec = ollama_spec(f"http://127.0.0.1:{server.server_port}", "qwen2.5:7b-instruct")
        self.assertEqual(complete(self.GATE, "sys", "task", 5, spec), '{"ok":1}')
        self.assertEqual(seen["path"], "/api/chat")
        self.assertEqual(seen["body"]["format"], "json")
        self.assertFalse(seen["body"]["stream"])
        self.assertEqual(seen["body"]["options"], {"temperature": 0.1, "num_predict": 64, "stop": ["</s>"]})
        self.assertEqual([m["role"] for m in seen["body"]["messages"]], ["system", "user"])

    def test_cli_needs_explicit_backend(self):
        err = io.StringIO()
        with patch("sys.argv", ["x", "demo", "--ollama-model", "qwen2.5:7b-instruct"]), \
                redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(main(), 1)
        self.assertIn("need --llm ollama", err.getvalue())
        with patch("sys.argv", ["x", "demo", "--llm", "ollama"]), \
                redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(main(), 1)
        self.assertIn("needs --ollama-model", err.getvalue())


if __name__ == "__main__":
    unittest.main()

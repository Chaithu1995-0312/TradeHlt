"""Standard-library tests. All evidence and inference responses are synthetic."""
import io
import json
import tempfile
import threading
import unittest
from contextlib import redirect_stdout, redirect_stderr
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import Mock, patch

from . import loop
from .__main__ import main
from .evidence import read_sample
from .model import local_completion

HEADER = "trade_id,instrument,direction,session,pnl_rr_net\n"
CSV = HEADER + "a,XAUUSD,LONG,Asia,1\nb,XAUUSD,SHORT,Asia,-1\nc,XAUUSD,LONG,US,2\nd,XAUUSD,SHORT,US,0\n"
ANSWER = json.dumps({"choice": 1, "prediction": "higher", "reason": "Possible drift",
                     "confounder": "Selection bias"})


class ResearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "results/local_research"
        self.source = self.root / "XAUUSD_trades.csv"
        self.source.write_text(CSV)
        self.model = Mock(return_value=ANSWER)

    def step(self, minimum=2):
        return loop.cycle(self.source, self.out, "default instructions", self.model,
                          {"provider": "test"}, minimum, "AN-031", "compare sessions")

    def test_values_and_memory(self):
        first = self.step()
        self.assertEqual(first["measurement"]["left_minus_right_r"], 2.0)
        self.assertEqual(first["measurement"]["outcome"], "direction_matched")
        system, task = self.model.call_args.args
        self.assertIn("default instructions", system)
        self.assertIn("AN-031", task)
        self.assertNotIn("pnl_rr_net", task)
        second = self.step()
        self.assertEqual(second["hypothesis"]["pair"], ["session", "ASIA", "US"])
        self.assertEqual(second["measurement"]["outcome"], "direction_not_matched")
        self.assertIn("direction_matched", self.model.call_args.args[1])
        self.assertEqual(self.step()["status"], "exhausted")
        self.assertEqual(self.model.call_count, 2)
        self.assertEqual(self.source.read_text(), CSV)

    def test_too_small(self):
        self.assertEqual(self.step(30)["measurement"]["outcome"], "insufficient_sample")

    def test_report(self):
        path = self.root / "report.json"
        report = {"execution_id": "a"*64, "selection": {"instrument": "XAUUSD",
                  "method": "account_backtest"}, "status": "COMPLETED", "validation":"EXPLORATORY_NOT_HOLDOUT", "statistics": {"trades": 2},
                  "trades": [{"trade_id": "A", "direction": "long", "pnl_rr_net": -1},
                             {"trade_id": "B", "direction": "short", "pnl_rr_net": 1}]}
        path.write_text(json.dumps(report))
        self.assertEqual(read_sample(path).source["trades"], 2)
        for bad in ({"status": "INCOMPLETE_CARRY_COSTS"}, {"validation":"HOLDOUT_ONE_SHOT"}, {"statistics": {"trades": 3}},
                    {"selection": {"method": "holdout"}}, {"selection": {"method": "scanner_results"}}):
            path.write_text(json.dumps({**report, **bad}))
            with self.assertRaises(ValueError):
                read_sample(path)

    def test_invalid_input_never_calls_model(self):
        for text in (HEADER, CSV.replace("b,XAU", "a,XAU"), CSV.replace(",-1", ",NaN"),
                     CSV.replace("XAUUSD", "BTC", 1), CSV.replace(",-1", ","),
                     CSV.replace(",-1", ",Infinity")):
            self.source.write_text(text)
            with self.assertRaises(ValueError):
                self.step()
        self.model.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_no_arbitrary_action(self):
        for invalid in ("invalid", '{"choice":1,"choice":1}', ANSWER.replace("1", "true"),
                        ANSWER.replace("1", "999"), ANSWER.replace("higher", "maybe"),
                        ANSWER[:-1] + ', "command": "untrusted"}'):
            self.model.return_value = invalid
            with self.assertRaises(ValueError):
                self.step()
        self.assertFalse(self.out.exists())

    def test_one_retry(self):
        self.model.side_effect = ["sorry", ANSWER]
        self.assertEqual(self.step()["status"], "measured")
        self.assertEqual(self.model.call_count, 2)

    def test_crash_after_freeze(self):
        with patch.object(loop, "measure", side_effect=RuntimeError("interrupt")):
            with self.assertRaises(RuntimeError):
                self.step()
        resumed = self.step(100)
        self.assertTrue(resumed["resumed"])
        self.assertEqual(resumed["measurement"]["outcome"], "direction_matched")
        self.assertEqual(self.model.call_count, 1)

    def test_source_change_stops_run(self):
        def modify(*args):
            self.source.write_text(CSV + "e,XAUUSD,LONG,US,3\n")
            return ANSWER
        self.model.side_effect = modify
        with self.assertRaisesRegex(ValueError, "Evidence changed"):
            self.step()
        self.assertFalse(list(self.out.rglob("*.result.json")))

    def test_no_overwrite_or_silent_tampering(self):
        record = self.step()
        path = Path(record["result"])
        with self.assertRaises(ValueError):
            loop.save_once(path, {})
        data = json.loads(path.read_bytes())
        data["measurement"]["observed"] = "bad"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "reproduce"):
            self.step()

    def test_corrupted_plan(self):
        path = Path(self.step()["plan"])
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "plan has changed"):
            self.step()

    def test_external_url_refused(self):
        for url in ("https://example.org", "http://localhost.example.org", "http://localhost@external"):
            with self.assertRaises(ValueError):
                local_completion({"server_url": url}, "", "", 1)

    def cli(self, *args):
        if "--admission" not in args:
            from .evidence import digest
            receipt = self.root / "inspect-receipt.json"
            receipt.write_text(json.dumps({"schema_version":1,"dataset_id":"fixture","role":"discovery",
                 "sha256":digest(self.source.read_bytes()),"path":str(self.source),"reviewed_by":"fixture","review_note":"synthetic"}))
            args = (*args,"--admission",str(receipt))
        output = io.StringIO()
        error = io.StringIO()
        with patch("sys.argv", ["agent", *args, "--repo", str(self.root), "--source", str(self.source)]):
            with redirect_stdout(output), redirect_stderr(error):
                self.assertEqual(main(), 0, error.getvalue())
        return json.loads(output.getvalue())

    def test_inspect_offline(self):
        self.assertEqual(self.cli("inspect")["remaining"], 2)
        self.assertFalse(self.out.exists())

    def test_configured_local_protocol(self):
        calls = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"content": ANSWER}).encode())

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                cfg = self.root / "configs/production"
                cfg.mkdir(parents=True)
                (cfg / "ACTIVE_VERSION").write_text("test")
                (cfg / "test.json").write_text(json.dumps({"llama_gate": {
                    "server_url": f"http://127.0.0.1:{server.server_port}/completion",
                    "chat_temperature": 0, "chat_max_tokens": 512, "chat_stop_sequences": ["</s>"]}}))
                (self.root / "CONTEXT.md").write_text("Private local context")
                with patch.dict("os.environ", {"TRADEHLT_CONTEXT": ""}):
                    from .evidence import digest
                    admission = self.root / "admission.json"
                    admission.write_text(json.dumps({"schema_version":1,"dataset_id":"fixture","role":"discovery",
                        "sha256":digest(self.source.read_bytes()),"path":str(self.source),"reviewed_by":"fixture","review_note":"synthetic"}))
                    steps = self.cli("run", "--admission", str(admission), "--cycles", "3")
                self.assertEqual([r["status"] for r in steps], ["measured", "measured", "exhausted"])
                self.assertEqual(len(calls), 2)
                self.assertEqual(calls[0][0], "/completion")
                self.assertIn("Private local context", calls[0][1]["prompt"])
                self.assertEqual(calls[0][1]["n_predict"], 512)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()

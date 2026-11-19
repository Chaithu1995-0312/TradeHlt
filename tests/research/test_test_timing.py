"""Per-test-class timing ledger (src/research/study/test_timing.py). Hand-written JUnit, no pytest run."""
from __future__ import annotations

import json

from research.study.test_timing import merge_into_ledger, slow_ids, summarize_junit

CFG = {"test_timing": {"slow_class_seconds": 5.0, "ledger_path": "unused"}}
JUNIT = """<?xml version="1.0"?><testsuites><testsuite name="pytest" tests="5">
<testcase classname="tests.research.test_a.TestFast" name="t1" time="0.5"/>
<testcase classname="tests.research.test_a.TestFast" name="t2" time="0.25"><failure message="x"/></testcase>
<testcase classname="tests.research.test_a.TestSlow" name="t3" time="6.0"/>
<testcase classname="tests.research.test_a" name="test_module_fn" time="1.0"><skipped/></testcase>
<testcase classname="tests.test_b" name="test_other" time="0.1"/>
</testsuite></testsuites>"""


def _xml(tmp_path, text=JUNIT):
    p = tmp_path / "j.xml"
    p.write_text(text, encoding="utf-8")
    return p


class TestSummarize:
    def test_groups_by_file_and_class(self, tmp_path):
        rows = {r["id"]: r for r in summarize_junit(_xml(tmp_path))}
        assert set(rows) == {"tests/research/test_a.py::TestFast", "tests/research/test_a.py::TestSlow",
                             "tests/research/test_a.py", "tests/test_b.py"}
        fast = rows["tests/research/test_a.py::TestFast"]
        assert fast["seconds"] == 0.75 and fast["tests"] == 2 and fast["failed"] == 1
        assert rows["tests/research/test_a.py"]["skipped"] == 1


class TestLedger:
    def test_flags_slow_groups_at_threshold(self, tmp_path):
        ledger = merge_into_ledger(summarize_junit(_xml(tmp_path)), ledger_path=tmp_path / "l.json", cfg=CFG)
        slow = {r["id"] for r in ledger["rows"] if r["slow"]}
        assert slow == {"tests/research/test_a.py::TestSlow"}
        assert slow_ids(tmp_path / "l.json", cfg=CFG) == ["tests/research/test_a.py::TestSlow"]

    def test_remeasuring_a_file_replaces_only_its_rows(self, tmp_path):
        led = tmp_path / "l.json"
        merge_into_ledger(summarize_junit(_xml(tmp_path)), ledger_path=led, cfg=CFG)
        again = '<testsuite><testcase classname="tests.test_b" name="test_other" time="9.0"/></testsuite>'
        ledger = merge_into_ledger(summarize_junit(_xml(tmp_path, again)), ledger_path=led, cfg=CFG)
        rows = {r["id"]: r for r in ledger["rows"]}
        assert rows["tests/test_b.py"]["seconds"] == 9.0 and rows["tests/test_b.py"]["slow"] is True
        assert "tests/research/test_a.py::TestSlow" in rows
        assert json.loads(led.read_text(encoding="utf-8"))["schema"] == "test_class_timings.v1"

    def test_missing_ledger_lists_nothing(self, tmp_path):
        assert slow_ids(tmp_path / "none.json", cfg=CFG) == []

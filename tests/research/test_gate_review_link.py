"""The honesty gate's verdicts in the review step and in the research agent (tradehlt_research)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("sklearn")

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT, Path(__file__).parent):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from test_honesty_gate import go, jump_family, planted, counted_candles  # noqa: E402,F401
from tradehlt_research import contracts, review, test_review, tools  # noqa: E402
from tradehlt_research.agent import research_cycle  # noqa: E402

ON_RECORD = ROOT / "docs" / "research" / "honesty-gate" / "runs"


@pytest.fixture
def desk():
    """A measured plan on synthetic trades, from the review step's own test."""
    case = test_review.ReviewTests()
    case.setUp()
    yield case
    case.doCleanups()


def passing(tmp_path, **changes):
    return go(tmp_path, planted(), jump_family, search=dict(rules_tried_total=2), **changes).path


def test_the_two_gold_runs_are_separate_entries(tmp_path):
    fixed = review.gate_run(tmp_path, ON_RECORD / "frozen_rule.evidence.json")
    search = review.gate_run(tmp_path, ON_RECORD / "full_search.evidence.json")
    assert (fixed["status"], fixed["evidence_kind"], fixed["trades"], round(fixed["mean_r"], 3)) == (
        "IN_SAMPLE", "IN_SAMPLE", 236, 0.328)
    assert (search["status"], search["evidence_kind"], search["trades"], round(search["mean_r"], 3)) == (
        "FAIL", "NESTED", 356, 0.024)
    assert fixed["corpus_sha256"] == search["corpus_sha256"] and fixed["input_id"] != search["input_id"]
    assert search["prev_sha256"] == fixed["record_sha256"]
    again = review.gate_run(tmp_path, ON_RECORD / "frozen_rule.evidence.json")
    assert again == fixed and review.log(tmp_path)["gate_runs"] == 2


def test_edited_evidence_is_recorded_as_a_failure(tmp_path):
    path = passing(tmp_path)
    data = json.loads(path.read_text())
    data["output"]["significance"]["deflated_sharpe"] = 0.999
    path.write_text(json.dumps(data))
    line = review.gate_run(tmp_path, path)
    assert line["status"] == "FAIL" and any("does not match" in r for r in line["reasons"])


def test_a_failed_gate_blocks_admission_but_not_rejection(desk):
    plan = desk.measured()
    desk.holdout(test_review.HOLD_GOOD, plan)
    failed = ON_RECORD / "full_search.evidence.json"
    with pytest.raises(ValueError, match="honesty gate says FAIL"):
        review.decide(desk.root, plan, "admit", "Looks good", "op", failed)
    record = review.decide(desk.root, plan, "reject", "Gate failed", "op", failed)
    assert record["honesty_gate"]["status"] == "FAIL"
    logged = review.log(desk.root)
    assert (logged["gate_runs"], logged["admitted"], logged["rejected"]) == (1, 0, 1)


def test_a_passing_gate_does_not_replace_the_holdout_check(desk, tmp_path):
    plan, evidence = desk.measured(), passing(tmp_path)
    with pytest.raises(ValueError, match="run holdout-check first"):
        review.decide(desk.root, plan, "admit", "Gate passed", "op", evidence)
    desk.holdout(test_review.HOLD_FLAT, plan)
    with pytest.raises(ValueError, match="passed hold-out"):
        review.decide(desk.root, plan, "admit", "Gate passed", "op", evidence)


def test_admission_records_the_gate_or_its_absence(desk, tmp_path):
    plan = desk.measured()
    desk.holdout(test_review.HOLD_GOOD, plan)
    record = review.decide(desk.root, plan, "admit", "Replicated", "op", passing(tmp_path))
    gate = review.log(desk.root)["records"][0]
    assert record["honesty_gate"]["status"] == "PASS"
    assert record["honesty_gate"]["record_sha256"] == gate["record_sha256"] == record["prev_sha256"]


def test_evidence_for_another_instrument_is_refused(desk, tmp_path):
    plan = desk.measured()
    with pytest.raises(ValueError, match="another instrument"):
        review.decide(desk.root, plan, "reject", "x", "op", passing(tmp_path, instrument="EURUSD"))


def test_the_agent_reads_verdicts_and_nothing_else_from_the_log(desk):
    plan = desk.measured()
    desk.holdout(test_review.HOLD_GOOD, plan)
    review.decide(desk.root, plan, "admit", "Replicated", "op")
    for name in ("frozen_rule", "full_search"):
        review.gate_run(desk.root, ON_RECORD / f"{name}.evidence.json")
    verdicts = review.gate_verdicts(desk.root)
    assert [v["status"] for v in verdicts] == ["IN_SAMPLE", "FAIL"]
    assert all(set(v) == {"id", *review.VERDICT_FIELDS} for v in verdicts)

    seen = []

    def model(system, task):
        seen.append(json.loads(task))
        return ('{"tool":"read_gate_verdicts","args":{}}' if len(seen) == 1 else
                '{"tool":"run_backtest","args":{}}' if len(seen) == 2 else
                '{"tool":"stop","args":{"reason":"Both runs failed the gate"}}')

    result = research_cycle(desk.discovery, desk.root / "out", "context", model, {"provider": "test"}, 20,
                            desk.admission, gate_verdicts=verdicts)
    assert result["status"] == "stopped"
    assert seen[1]["last_tool_replies"][0]["result"] == verdicts
    assert seen[2]["last_tool_replies"][-1]["error"] == "Tool is not enabled"


def test_the_agent_has_no_tool_that_runs_a_backtest():
    assert set(tools.CATALOG) == {"inspect_dataset", "search_research", "read_history", "read_gate_verdicts",
                                  "propose_experiment", "stop"}
    assert set(contracts.tool_schemas(tools.CATALOG)["read_gate_verdicts"].get("properties", {})) == set()


def test_every_run_from_the_command_line_is_recorded(tmp_path, monkeypatch, capsys):
    from research.honesty_gate import __main__ as cli

    monkeypatch.setattr(cli, "load_candles", lambda path, inp: (planted(), "synthetic", "0" * 64))
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "sqlite:///" + (tmp_path / "mlflow.db").as_posix())
    source = tmp_path / "input.json"
    source.write_text(json.dumps(json.loads(passing(tmp_path).read_text())["input"]))
    assert cli.main(["run", str(source), "test_honesty_gate:jump_family", "x.csv", str(tmp_path / "out")]) == 0
    assert "in the review log" in capsys.readouterr().out
    assert review.log(tmp_path)["gate_runs"] == 1

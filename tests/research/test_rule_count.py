"""The number of rules tried is counted: a run with a wrong total is refused, and a miscounted one cannot pass."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("sklearn")

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT, Path(__file__).parent):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from test_honesty_gate import (  # noqa: E402,F401
    go, jump_family, make_input, noise_family, planted, random_walk, counted_candles,
)
from research.honesty_gate import __main__ as cli  # noqa: E402
from research.honesty_gate.contracts import BacktestInput  # noqa: E402
from research.honesty_gate.engine import Signals  # noqa: E402
from research.honesty_gate.walk_forward import rule_fingerprint  # noqa: E402
from tradehlt_research import review, rule_count  # noqa: E402

GOLD = "af115c901c8cb22ba987cedf0956a2ad7e09f87c61c7e289004ccb45182b684e"
RUNS = ROOT / "docs" / "research" / "honesty-gate" / "runs"
REAL_COUNTS = ROOT / "configs" / "research" / "rules_tried.json"


def renamed_family(candles, names=None):
    return {f"new name {k}": v for k, v in jump_family(candles, names and [n[9:] for n in names]).items()}


def total(root):
    return {t["data_set"]: t["rules_tried_total"] for t in rule_count.totals(root)}


@pytest.fixture
def command(tmp_path, monkeypatch, capsys):
    """Runs the gate from the command line on made-up candles; returns (exit code, output)."""
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "sqlite:///" + (tmp_path / "mlflow.db").as_posix())
    calls = iter(range(100))

    def call(family, declared, *extra, sha="0" * 64, candles=random_walk):
        monkeypatch.setattr(cli, "load_candles", lambda path, inp: (candles(), "synthetic", sha))
        source = tmp_path / "input.json"
        source.write_text(json.dumps(make_input(search=dict(rules_tried_total=declared))))
        call.out = tmp_path / f"out{next(calls)}"
        module = "test_rule_count" if family == "renamed_family" else "test_honesty_gate"
        code = cli.main(["run", str(source), f"{module}:{family}", "x.csv", str(call.out), *extra])
        text = capsys.readouterr()
        return code, text.out + text.err
    return call


def test_the_total_grows_with_each_run_and_a_low_one_is_refused(command, tmp_path):
    assert command("noise_family", 8)[0] == 0
    code, text = command("jump_family", 2)
    assert code == 2 and "Set it to 10" in text and not command.out.exists()
    assert total(tmp_path)["synthetic"] == 8, "a refused run is not counted"
    assert command("jump_family", 10)[0] == 0
    assert total(tmp_path)["synthetic"] == 10


def test_the_same_rules_are_not_counted_twice(command, tmp_path):
    for family in ("jump_family", "jump_family", "renamed_family"):
        assert command(family, 2)[0] == 0
    assert total(tmp_path)["synthetic"] == 2
    log = review.log(tmp_path)
    assert (log["gate_runs"], log["rule_counts"]) == (2, 2), "identical runs share one line"


def test_a_high_total_needs_a_reason_and_then_stays(command, tmp_path):
    code, text = command("jump_family", 7)
    assert code == 2 and "5 tries made elsewhere" in text
    assert command("jump_family", 7, "--extra-tries", "five in a notebook")[0] == 0
    assert total(tmp_path)["synthetic"] == 7
    assert command("noise_family", 8)[0] == 2 and command("noise_family", 15)[0] == 0


def test_rules_count_even_if_the_run_then_crashes(command, tmp_path, monkeypatch):
    import research.honesty_gate.walk_forward as wf

    def crash(*a, **k):
        raise RuntimeError("stopped")
    with monkeypatch.context() as m:
        m.setattr(wf, "summarise", crash)
        with pytest.raises(RuntimeError):
            command("jump_family", 2)
    assert total(tmp_path)["synthetic"] == 2
    assert command("jump_family", 2)[0] == 0, "running it again is not a new try"
    assert total(tmp_path)["synthetic"] == 2


def test_an_unlisted_candle_file_is_refused(command, tmp_path):
    code, text = command("jump_family", 2, sha="1" * 64)
    assert code == 2 and "no starting count" in text and not review.log(tmp_path)["records"]


def test_a_new_export_of_the_same_candles_continues_the_count(command, tmp_path):
    assert command("noise_family", 8)[0] == 0
    doc = json.loads(rule_count.STARTING_COUNTS.read_text())
    doc["data_sets"][-1]["files"].append({"sha256": "1" * 64})
    rule_count.STARTING_COUNTS.write_text(json.dumps(doc))
    assert command("jump_family", 2, sha="1" * 64)[0] == 2
    assert command("jump_family", 10, sha="1" * 64)[0] == 0


@pytest.mark.parametrize("change, message", [
    (dict(separate_because=""), "already has a count"),
    (dict(files=[{"sha256": GOLD}]), "listed twice"),
    (dict(source=" "), "where the starting count comes from"),
    (dict(rules_tried_before_counting=-1), "whole number"),
])
def test_the_starting_counts_cannot_restart_quietly(change, message):
    doc = json.loads(rule_count.STARTING_COUNTS.read_text())
    doc["data_sets"][-1].update(change)
    rule_count.STARTING_COUNTS.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match=message):
        rule_count.data_sets()


def test_a_passing_run_from_elsewhere_with_a_low_total_does_not_pass(tmp_path):
    first = go(tmp_path, random_walk(), noise_family, name="a", search=dict(rules_tried_total=8)).path
    assert review.gate_run(tmp_path, first)["count_status"] == "COUNTED_AFTERWARDS"
    result = go(tmp_path, planted(), jump_family, name="b", search=dict(rules_tried_total=2))
    assert result.verdict.status == "PASS"
    assert cli.main(["check", str(result.path)]) == 1
    line = review.gate_run(tmp_path, result.path)
    assert (line["status"], line["judged_status"]) == ("FAIL", "PASS") and "at least 10 are needed" in line["reasons"][-1]
    assert total(tmp_path)["synthetic"] == 10, "its rules were tried, so they count"
    assert review.gate_run(tmp_path, result.path) == line and total(tmp_path)["synthetic"] == 10


def test_log_lines_from_before_counting_are_counted_in_full(tmp_path):
    path = go(tmp_path, random_walk(), noise_family, search=dict(rules_tried_total=8)).path
    line = review.gate_run(tmp_path, path)
    old = {k: v for k, v in line.items() if k not in ("count_status", "count_problem", "rules_added", "judged_status",
                                                      "prev_sha256", "record_sha256")}
    log = review.log_path(tmp_path)
    log.unlink()
    review.append(log, [], old)
    assert total(tmp_path)["synthetic"] == 8


def test_gold_starts_at_4205_and_the_runs_in_it_do_not_count_again(tmp_path):
    before = total(tmp_path)["XAUUSD M15, 2023 to 2026"]
    for name, status in (("frozen_rule", "IN_SAMPLE"), ("full_search", "FAIL")):
        line = review.gate_run(tmp_path, RUNS / f"{name}.evidence.json")
        assert (line["status"], line["count_status"], line["count_problem"]) == (status, "IN_STARTING_COUNT", None)
    assert before == total(tmp_path)["XAUUSD M15, 2023 to 2026"] == 4205


def test_the_file_in_git_is_valid(monkeypatch):
    monkeypatch.setattr(rule_count, "STARTING_COUNTS", REAL_COUNTS)
    gold = rule_count.data_set(GOLD)
    assert len(gold["runs_included"]) == 13 and "CRT" in gold["not_included"]


def test_the_fingerprint_is_what_a_rule_trades():
    inp = BacktestInput(**make_input())
    side, stop = np.array([0, 1, -1]), np.array([5.0, 5.0, 5.0])
    same = rule_fingerprint(Signals(side, stop, 2.0), inp)
    assert rule_fingerprint(Signals(side.astype(float), np.array([9.0, 5.0, 5.0]), 2), inp) == same
    longer = BacktestInput(**make_input(session=dict(max_hold_candles=7)))
    for other, given in ((Signals(-side, stop, 2.0), inp), (Signals(side, stop * 2, 2.0), inp),
                         (Signals(side, stop, 3.0), inp), (Signals(side, stop, 2.0), longer)):
        assert rule_fingerprint(other, given) != same
